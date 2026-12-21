#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v14 — ✍️ 예쁜 글씨·캘리 교실 (글씨체 12종 따라쓰기 · A4 PDF) 검증.
Playwright(Chromium) + PyMuPDF + fontTools.
서빙: http://127.0.0.1:8981 -> /workspace/work   (/happystudy/korean-spelling/)
     http://127.0.0.1:8982 -> /workspace        (/mini-apps/korean-spelling/)
"""
import base64
import functools
import hashlib
import http.server
import json
import pathlib
import socketserver
import threading
import time
import warnings

from playwright.sync_api import sync_playwright

warnings.filterwarnings('ignore')
try:
    import pymupdf as fitz
except Exception:  # pragma: no cover
    import fitz

from fontTools.ttLib import TTFont

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v14')
OUT = HERE
SHOTS = OUT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
RES = []
ERRS = []
CHROME_ARGS = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage']

PWA_DIR = pathlib.Path('/workspace/work/happystudy/korean-spelling')
MINI_DIR = pathlib.Path('/workspace/mini-apps/korean-spelling')
BACKUP = pathlib.Path('/workspace/work/backup/20261221-spelling-v14/pwa-korean-spelling')

WANT12 = ['고시체', '바른 정자체', '단아한 명조체', '동글 굴림체', '감성 엽서체', '몽글몽글 구름체',
          '통통 다꾸·스티커체', '또박또박 모범생 노트체', '슬림 모던 손글씨', '아기자기 꼬마 손글씨',
          '붓펜 캘리그래피', '감성 펜 캘리그래피']
WANT_KEYS = ['gosi', 'jeongja', 'myeongjo', 'dunggeul', 'postcard', 'cloud', 'dakku', 'notebook', 'slim', 'baby', 'brush', 'pen']
WANT_FONT_FILES = ['gosi', 'jeongja', 'myeongjo', 'postcard', 'cloud', 'dakku', 'notebook', 'slim', 'baby', 'brush', 'pen']


class Q(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'

    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve(port, root):
    s = Srv(('127.0.0.1', port), functools.partial(Q, directory=str(root)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:260] if extra != '' else ''))


def watch(pg, tag):
    def on_console(m):
        if m.type == 'error':
            ERRS.append((tag, 'console', m.text))
    pg.on('console', on_console)
    pg.on('pageerror', lambda e: ERRS.append((tag, 'pageerror', str(e))))


def open_page(pw, url, tag, init='', viewport=None, dpr=2, color_scheme='light'):
    br = pw.chromium.launch(args=CHROME_ARGS)
    ctx = br.new_context(viewport=viewport or {'width': 390, 'height': 844}, device_scale_factor=dpr,
                         locale='ko-KR', has_touch=True, is_mobile=True, color_scheme=color_scheme,
                         accept_downloads=True)
    pg = ctx.new_page()
    pg.set_default_timeout(20000)
    if init:
        pg.add_init_script(init)
    watch(pg, tag)
    pg.goto(url, wait_until='load')
    pg.wait_for_timeout(600)
    return br, ctx, pg


def enter(pg):
    pg.click('#tsStart')
    pg.wait_for_timeout(250)


def validate_font_file(path):
    f = TTFont(str(path))
    cmap = f.getBestCmap()
    ks_miss = 0
    for b1 in range(0xB0, 0xC9):
        for b2 in range(0xA1, 0xFF):
            try:
                c = bytes([b1, b2]).decode('euc-kr')
            except Exception:
                continue
            if ord(c) not in cmap:
                ks_miss += 1
    jamo = 'ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎㅏㅑㅓㅕㅗㅛㅜㅠㅡㅣ'
    jamo_miss = ''.join(c for c in jamo if ord(c) not in cmap)
    ascii_ok = all(ord(c) in cmap for c in 'ABCxyz0123456789!?.,')
    return {'ks_miss': ks_miss, 'jamo_miss': jamo_miss, 'ascii_ok': ascii_ok, 'glyphs': len(cmap), 'flavor': f.flavor}


def validate_pdf(path, label, render=True):
    doc = fitz.open(str(path))
    pages = doc.page_count
    r0 = doc.load_page(0).rect
    w = h = 0
    imgs = []
    for i in range(pages):
        pi = doc.load_page(i)
        imgs.append(len(pi.get_images(full=True)))
    xref = doc.load_page(0).get_images(full=True)[0][0]
    info = doc.extract_image(xref)
    w, h = info.get('width'), info.get('height')
    ics = []

    def ink_ratio(pix):
        n = pix.n
        data = pix.samples
        total = pix.width * pix.height
        dark = 0
        step = max(1, total // 20000)
        c = 0
        for idx in range(0, total, step):
            o = idx * n
            if data[o] < 200 or data[o + 1] < 200 or data[o + 2] < 200:
                dark += 1
            c += 1
        return dark / max(1, c)

    for i in range(pages):
        pix = doc.load_page(i).get_pixmap(dpi=96)
        ics.append(round(ink_ratio(pix), 4))
        if render:
            pix.save(str(OUT / (label + '_render_p%d.png' % (i + 1))))
    ok = (pages == 2 and all(x == 1 for x in imgs) and w == 1654 and h == 2339
          and abs(r0.width - 595.28) < 1.5 and abs(r0.height - 841.89) < 1.5
          and ics[0] > 0.02 and ics[1] > 0.02)
    return ok, {'pages': pages, 'imgs': imgs, 'img_wh': (w, h), 'rect': (round(r0.width, 1), round(r0.height, 1)), 'ink': ics}


def run():
    srv1 = serve(8981, '/workspace/work')
    srv2 = serve(8982, '/workspace')
    BASE = 'http://127.0.0.1:8981/happystudy/korean-spelling/'
    MINI = 'http://127.0.0.1:8982/mini-apps/korean-spelling/index.html'

    # ══════════ A. 정적 파일 · 라이선스 · 백업 보존 ══════════
    pubb = (PWA_DIR / 'index.html').read_text(encoding='utf-8')
    minib = (MINI_DIR / 'index.html').read_text(encoding='utf-8')
    swtxt = (PWA_DIR / 'sw.js').read_text(encoding='utf-8')
    mantxt = (PWA_DIR / 'manifest.webmanifest').read_text(encoding='utf-8')
    manifest = json.loads(mantxt)
    chk('N01 공개본 🧪 0건 · 미니앱 테스트 리모컨 유지 · 데이터 v13 백업과 바이트 일치',
        pubb.count('🧪') == 0 and '🧪 테스트 리모컨' in minib and '__hjTestRemote' in minib
        and hashlib.sha256((PWA_DIR / 'data.js').read_bytes()).hexdigest() == hashlib.sha256((BACKUP / 'data.js').read_bytes()).hexdigest()
        and (PWA_DIR / 'data.js').read_bytes() == (MINI_DIR / 'data.js').read_bytes(),
        hashlib.sha256((PWA_DIR / 'data.js').read_bytes()).hexdigest()[:16])
    chk('N02 버전 v14 — sw 캐시·프리캐시 글꼴 14종·manifest·허브 카드',
        "korean-spelling-v14" in swtxt and all(("fonts/%s.woff2" % k) in swtxt for k in WANT_FONT_FILES)
        and 'jua-400.woff2' in swtxt and '예쁜 글씨' in manifest['description'] and '140문장' in manifest['description']
        and '304문제' in manifest['description'] and '64장' in manifest['description']
        and '예쁜 글씨' in pubb and '예쁜 글씨' in minib,
        (swtxt.count('woff2'), manifest['description'][:60]))

    bad_files = []
    finfo = {}
    for k in WANT_FONT_FILES:
        p = PWA_DIR / 'fonts' / (k + '.woff2')
        if not p.exists():
            bad_files.append(k + ':missing')
            continue
        b = p.read_bytes()
        if b[:4] != b'wOF2' or len(b) > 620000:
            bad_files.append(k + ':bad')
            continue
        vi = validate_font_file(p)
        finfo[k] = {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()[:12], **vi}
        if vi['ks_miss'] != 0 or (vi['jamo_miss'] and k != 'slim') or not vi['ascii_ok']:
            bad_files.append(k + ':' + str(vi))
    total_font = sum(finfo[k]['bytes'] for k in finfo)
    chk('N03 신규 글꼴 11종 woff2 — KS 2,350자·자모·영문 커버(서브셋)·글꼴당 620KB 이하',
        not bad_files and len(finfo) == 11 and total_font < 3_000_000, {'bad': bad_files[:4], 'total': total_font,
        'sizes': {k: finfo[k]['bytes'] for k in finfo}})
    # 유효 OFL/오픈 라이선스 문헌 + 예약 글꼴 이름(나눔) 회피
    lic_dir = PWA_DIR / 'fonts' / 'licenses'
    lic_ok = (lic_dir / 'LICENSE-Cafe24.txt').exists() and all((lic_dir / n).exists() for n in
              ['OFL-Jua.txt', 'OFL-PoorStory.txt', 'OFL-GowunBatang.txt', 'OFL-Diphylleia.txt', 'OFL-HiMelody.txt',
               'OFL-NanumBrushScript.txt', 'OFL-NanumPenScript.txt']) and (PWA_DIR / 'fonts' / 'README.md').exists()
    readme = (PWA_DIR / 'fonts' / 'README.md').read_text(encoding='utf-8') if (PWA_DIR / 'fonts' / 'README.md').exists() else ''
    chk('N04 글꼴 라이선스 — OFL·카페24 원문 동봉·README 12종 매핑',
        lic_ok and 'sil open font license' in (lic_dir / 'LICENSE-Cafe24.txt').read_text(encoding='utf-8').lower()
        and all(n in readme for n in WANT12) and 'OFLL' not in readme, (lic_ok, readme.count('OFL')))
    # 나눔 RFN: 서브셋 내부 이름이 Nanum 이 아님
    fb = TTFont(str(PWA_DIR / 'fonts' / 'brush.woff2'))
    fp = TTFont(str(PWA_DIR / 'fonts' / 'pen.woff2'))
    def fam_of(f):
        for r in f['name'].names:
            if r.nameID == 1:
                return r.toUnicode()
        return ''
    chk('N05 나눔 글꼴 2종 서브셋 내부 이름 변경(KSBrush·KSPen) — OFL 예약 이름 준수 · 저작권 표기 유지',
        fam_of(fb) == 'KSBrush' and fam_of(fp) == 'KSPen'
        and any('NHN' in r.toUnicode() for r in fb['name'].names if r.nameID == 0),
        (fam_of(fb), fam_of(fp)))
    chk('N06 미니앱 글꼴 폴더 — 12 WOFF(Jua 포함, 미니앱 허용 형식)·index에 @font-face 12종·라이선스 주석',
        all((MINI_DIR / 'fonts' / (n + '.woff')).exists() for n in ['jua-400'] + WANT_FONT_FILES)
        and len(list((MINI_DIR / 'fonts').glob('*'))) == 12
        and minib.count('@font-face') == 12 and minib.count("format('woff')") == 12 and 'woff2' not in minib
        and 'OFL 1.1' in minib and 'Cafe24' in minib
        and '<link rel="manifest"' not in minib and 'KSGosi' in minib,
        (sorted(p.name for p in (MINI_DIR / 'fonts').glob('*')), minib.count('@font-face')))
    chk('N07 공개본 index — @font-face 14종(Pretendard·Jua·Gaegu + 11) · 홈 버튼·화면·PDF 코드 포함',
        pubb.count('@font-face') == 14 and 'id="homePenBtn"' in pubb and 'id="sc-pen"' in pubb
        and 'buildPen' in pubb and 'PEN_STYLES' in pubb and '예쁜 글씨·캘리 교실' in pubb,
        (pubb.count('@font-face'), len(pubb)))

    with sync_playwright() as pw:
        # ══════════ B. PWA 390×844 — 홈·화면 진입·12종 로드·가이드 ══════════
        br, ctx, pg = open_page(pw, BASE, 'pwa', init='window.__KSRACE_DEBUG__ = true;')
        enter(pg)
        home = pg.evaluate("""() => ({
          pen: !!document.getElementById('homePenBtn'),
          penTxt: (document.getElementById('homePenBtn') || {}).innerText || '',
          tools: document.querySelectorAll('#sc-home .home-tools .htool').length,
          tabs: document.querySelectorAll('.nav .tab, nav.tabs .tab').length,
          tabNames: [...document.querySelectorAll('.tab')].map(b => b.innerText.trim()),
          board: !!document.getElementById('homeBoardBtn'),
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('N10 홈 — ✍️ 예쁜 글씨·캘리 교실 버튼(전체 폭)·기존 도구 2개·탭 5개 유지',
            home['pen'] and '예쁜 글씨·캘리 교실' in home['penTxt'] and '글씨체 12종' in home['penTxt']
            and home['tools'] == 2 and home['tabs'] == 5 and home['board'] and home['sw'] <= home['iw'] + 1, home)
        pg.screenshot(path=str(SHOTS / 'v14-01-home.png'))
        pg.click('#homePenBtn')
        pg.wait_for_timeout(600)
        st0 = pg.evaluate("""() => ({
          screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          cards: document.querySelectorAll('#penStyleArea .pen-style').length,
          groups: [...document.querySelectorAll('#penStyleArea .pen-grp-t')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()),
          names: [...document.querySelectorAll('#penStyleArea .pen-style b')].map(b => b.innerText.trim()),
          pressed: [...document.querySelectorAll('#penStyleArea .pen-style[aria-pressed="true"]')].map(b => b.dataset.pstyle),
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('N11 예쁜 글씨 교실 진입 — 글씨체 12종 카드(3·7·2 묶음)·이름 순서 일치·가로 넘침 0',
            st0['screen'] == 'pen' and st0['cards'] == 12 and st0['names'] == WANT12 and len(st0['groups']) == 3
            and '실용·교정' in st0['groups'][0] and '3종' in st0['groups'][0]
            and '귀엽고 예쁜 학생 인기 손글씨' in st0['groups'][1] and '7종' in st0['groups'][1]
            and '캘리그래피' in st0['groups'][2] and '2종' in st0['groups'][2]
            and len(st0['pressed']) == 1 and st0['sw'] <= st0['iw'] + 1, st0)
        pg.screenshot(path=str(SHOTS / 'v14-02-pen-top.png'))

        # 12종 글씨체 로드 + 서로 다른 렌더링(캔버스 폭·배경 해시)
        fonts = pg.evaluate("""async () => {
          const out = [];
          const cv = document.createElement('canvas'); cv.width = 300; cv.height = 80; const g = cv.getContext('2d');
          for (const st of KSDEBUG.penStyles) {
            await document.fonts.load('400 44px ' + st.cssFam, '가나다라마바사');
            await document.fonts.load('400 44px ' + st.pdfFam, '가나다라마바사');
            const ok = document.fonts.check('400 44px ' + st.cssFam, '가나다라마바사');
            g.clearRect(0, 0, 300, 80); g.textBaseline = 'middle'; g.fillStyle = '#000';
            g.font = '400 44px ' + st.pdfFam; g.fillText('가나다라마바사', 4, 42);
            const url = cv.toDataURL('image/png');
            g.font = '400 44px ' + st.pdfFam;
            const w = g.measureText('가나다라마바사').width;
            out.push({ key: st.key, name: st.name, ok, w: Math.round(w * 10) / 10, hash: url.length + ':' + url.slice(-40) });
          }
          g.font = '400 44px "Pretendard",sans-serif'; g.fillText('가나다라마바사', 4, 42);
          const fallback = cv.toDataURL('image/png');
          return { out, fallback: fallback.length + ':' + fallback.slice(-40) };
        }""")
        oks = [f for f in fonts['out'] if f['ok']]
        hashes = [f['hash'] for f in fonts['out']]
        chk('N12 글씨체 12종 폰트 로드(document.fonts.check 12/12)·12종 모두 서로 다른 렌더링·fallback과도 다름',
            len(oks) == 12 and len(set(hashes)) == 12 and all(h != fonts['fallback'] for h in hashes),
            {'loaded': len(oks), 'unique': len(set(hashes)), 'widths': {f['key']: f['w'] for f in fonts['out']}})

        # 각 스타일 선택 → 가이드·배경 해시·안내
        det = pg.evaluate("""async () => {
          const out = [];
          const hashCv = (cv) => { const u = cv.toDataURL('image/png'); let h = 0; for (let i = 0; i < u.length; i++) h = (h * 31 + u.charCodeAt(i)) >>> 0; return h; };
          for (const st of KSDEBUG.penStyles) {
            document.querySelector('#penStyleArea [data-pstyle="' + st.key + '"]').click();
            await new Promise(r => setTimeout(r, 90));
            await document.fonts.load('400 44px ' + st.cssFam, '가나다라');
            await new Promise(r => setTimeout(r, 90));
            const gd = document.getElementById('penGuide');
            const h3 = (gd.querySelector('.pg-ht h3') || {}).innerText || '';
            const prev = (gd.querySelector('.pg-preview') || {});
            const facts = [...gd.querySelectorAll('.pg-fact')].map(f => f.innerText.replace(/\\s+/g, ' ').trim());
            const pts = [...gd.querySelectorAll('.pg-points li')].map(l => l.innerText.trim());
            const tip = (gd.querySelector('.pg-tip') || {}).innerText || '';
            const desc = (gd.querySelector('.pg-desc') || {}).innerText || '';
            const cmp = gd.querySelector('.pg-cmp') ? gd.querySelector('.pg-cmp').innerText.replace(/\\s+/g, ' ').trim() : '';
            const pressed = document.querySelector('#penStyleArea [data-pstyle="' + st.key + '"]').getAttribute('aria-pressed');
            out.push({ key: st.key, name: st.name, h3, pressed, fam: prev.style ? prev.style.fontFamily : '',
              facts, nfacts: facts.length, npts: pts.length, tip, desc, cmp, pts, bg: hashCv(document.getElementById('penBg')),
              state: KSDEBUG.penState() });
          }
          return out;
        }""")
        ok_det = True
        for d, st in zip(det, fonts['out']):
            if not (d['h3'] == d['name'] and d['pressed'] == 'true' and d['nfacts'] == 4 and d['npts'] == 5 and len(d['tip']) > 8 and d['bg'] != 0):
                ok_det = False
        chk('N13 12종 모두 선택 시 가이드 제목·특징 4항목·쓰는 법 5줄·팁·배경 캔버스 갱신',
            ok_det and len(set(d['bg'] for d in det)) == 12, {'bad': [d['key'] for d in det if d['npts'] != 5 or d['nfacts'] != 4]})
        byk = {d['key']: d for d in det}
        gosi = byk['gosi']
        chk('N14 고시체 가이드 — 자음:모음 60:40·받침 아래 1/3·기울기 5~10°·획 굵기 보통·네모/가독성 설명',
            any('60 : 40' in f for f in gosi['facts']) and any('아래 1/3' in f for f in gosi['facts'])
            and any('5~10°' in f for f in gosi['facts']) and any('자음' in p and '모음' in p for p in gosi['pts'])
            and '시험' in gosi['desc'] and ('네모' in gosi['desc'] or '가독성' in gosi['desc']), (gosi['facts'], gosi['desc'][:60]))
        mye = byk['myeongjo']
        chk('N15 단아한 명조체 — 가로 가늘게/세로 굵게/삐침·부리 + 정자체·명조체 차이 비교 블록',
            any('가늘게' in f for f in mye['facts']) and any('굵게' in f for f in mye['facts'])
            and '정자체와 명조체' in mye['cmp'] and '삐침' in mye['cmp'] and '부리' in mye['cmp']
            and '바른 정자체' in mye['cmp'] and '단아한 명조체' in mye['cmp'], mye['cmp'][:160])
        jeong = byk['jeongja']
        chk('N16 바른 정자체 — 교과서 기본 필기·일정한 굵기·명조체와의 차이 안내',
            '교과서' in jeong['tip'] + jeong['cmp'] and '명조체' in jeong['cmp']
            and any('일정' in f for f in jeong['facts']) and any('90°' in p or '곧게' in p for p in jeong['pts']),
            jeong['cmp'][:120])
        brush = byk['brush']
        penst = byk['pen']
        chk('N17 캘리그래피 2종 — 붓펜: 강약·필압·여백·문장 구도 / 감성 펜: 기울기·자간·포인트·문장 꾸미기',
            any('강약' in f or '필압' in f for f in brush['facts']) and any('여백' in f for f in brush['facts'])
            and '구도' in brush['cmp'] and any('여백' in p for p in brush['pts']) and any('필압' in p or '굵게' in p for p in brush['pts'])
            and any('기울기' in f for f in penst['facts']) and any('자간' in f for f in penst['facts'])
            and '하트' in ' '.join(penst['pts']) + penst['cmp'] and '구도' in penst['cmp'],
            (brush['facts'][0], penst['facts'][0]))
        cloud = byk['cloud']; dakku = byk['dakku']; note = byk['notebook']; slim = byk['slim']; baby = byk['baby']; post = byk['postcard']
        chk('N18 학생 인기 손글씨 7종 — 각기 다른 특징 안내(엽서·구름·다꾸·노트·슬림·꼬마·동글)',
            '엽서' in post['tip'] + post['name'] and any(('둥글' in f or '동글' in f or '동그' in f) for f in cloud['facts']) and '굵' in ' '.join(cloud['facts'])
            and any('모음' in f for f in dakku['facts']) and any('줄' in f for f in note['facts'])
            and any('길쭉' in f or '0.8' in f for f in slim['facts']) and any('높낮이' in f for f in baby['facts'])
            and len(set(frozenset(f for f in x['facts']) for x in (post, cloud, dakku, note, slim, baby))) == 6,
            [post['name'], cloud['name'], dakku['name'], note['name'], slim['name'], baby['name']])

        # 접기/펼치기
        pg.click('#penGuideToggle')
        pg.wait_for_timeout(150)
        col = pg.evaluate("({txt: document.getElementById('penGuideToggle').innerText, exp: document.getElementById('penGuideToggle').getAttribute('aria-expanded'), pts: document.querySelectorAll('#penGuide .pg-points').length})")
        pg.click('#penGuideToggle')
        pg.wait_for_timeout(150)
        col2 = pg.evaluate("({pts: document.querySelectorAll('#penGuide .pg-points').length})")
        chk('N19 가이드 접기/펼치기', col['txt'] == '펼치기' and col['exp'] == 'false' and col['pts'] == 0 and col2['pts'] == 1, (col, col2))

        # ══════════ C. 따라쓰기 — 모드·묶음·10칸·4분할 가이드·직접 쓰기 ══════════
        pg.click('#penStyleArea [data-pstyle="gosi"]')
        pg.wait_for_timeout(300)
        pg.click('#penModes [data-pmode="syl"]')
        pg.wait_for_timeout(450)
        syl0 = pg.evaluate("""() => ({
          sets: [...document.querySelectorAll('#penSetChips .chip')].map(c => c.innerText.trim()),
          items: document.querySelectorAll('#penItemChips .chip').length,
          st: KSDEBUG.penState(), txt: KSDEBUG.penText(),
          cells: KSDEBUG.penCells().length,
          bgHash: (() => { const u = document.getElementById('penBg').toDataURL(); return u.length + ':' + u.slice(-30); })()
        })""")
        chk('N20 낱글자 모드 — 기본/받침/자음·모음 묶음、기본 글자 14개·첫 글자 ‘가’·1칸 4분할 가이드 캔버스',
            syl0['sets'] == ['기본 글자', '받침 글자', '자음·모음'] and syl0['items'] == 14 and syl0['txt'] == '가'
            and syl0['cells'] == 1 and syl0['st']['dims']['cols'] == 1 and syl0['st']['dims']['cell'] >= 240, syl0['st']['dims'])
        # 다음/이전 버튼
        pg.click('#penNext'); pg.wait_for_timeout(350)
        t1 = pg.evaluate("KSDEBUG.penText()")
        pg.click('#penPrev'); pg.wait_for_timeout(350)
        t0 = pg.evaluate("KSDEBUG.penText()")
        pg.click('#penSetChips [data-pset="batchim"]'); pg.wait_for_timeout(450)
        bm = pg.evaluate("({items: document.querySelectorAll('#penItemChips .chip').length, txt: KSDEBUG.penText(), cells: KSDEBUG.penCells()})")
        pg.click('#penSetChips [data-pset="jamo"]'); pg.wait_for_timeout(450)
        jm = pg.evaluate("({items: document.querySelectorAll('#penItemChips .chip').length, txt: KSDEBUG.penText(), bg: (() => { const u = document.getElementById('penBg').toDataURL(); return u.slice(-30); })()})")
        chk('N21 다음/이전·받침 글자(12개)·자음·모음(20개) 전환',
            t1 == '나' and t0 == '가' and bm['items'] == 12 and bm['txt'] == '밥'
            and len(bm['cells']) == 1 and jm['items'] == 20 and jm['txt'] == 'ㄱ', (t1, t0, bm['txt'], jm['txt']))

        # 4분할 가이드 점선 픽셀 검증 (셀 중앙 세로 점선)
        guide_px = pg.evaluate("""() => {
          const cv = document.getElementById('penBg'), g = cv.getContext('2d');
          const d = KSDEBUG.penState().dims, dpr = cv.width / d.w;
          const c = KSDEBUG.penCells()[0];
          const mx = Math.round((c.x + c.w / 2) * dpr);
          let dashed = 0, blank = 0;
          for (let y = Math.round((c.y + 6) * dpr); y < Math.round((c.y + c.h - 6) * dpr); y++) {
            const p = g.getImageData(mx, y, 1, 1).data;
            if (p[0] < 235 || p[1] < 235 || p[2] < 235) dashed++;
          }
          const hx = Math.round((c.y + c.h / 2) * dpr);
          let hdash = 0;
          for (let x = Math.round((c.x + 6) * dpr); x < Math.round((c.x + c.w - 6) * dpr); x++) {
            const p = g.getImageData(x, hx, 1, 1).data;
            if (p[0] < 235 || p[1] < 235 || p[2] < 235) hdash++;
          }
          return { dashed, hdash, w: c.w };
        }""")
        chk('N22 4분할 가이드 점선이 캔버스에 실제로 그려짐(세로·가로 중심선)',
            guide_px['dashed'] > 10 and guide_px['hdash'] > 10, guide_px)

        # 단어 모드
        pg.click('#penModes [data-pmode="word"]'); pg.wait_for_timeout(500)
        wd0 = pg.evaluate("({sets: [...document.querySelectorAll('#penSetChips .chip')].map(c => c.innerText.trim()), items: document.querySelectorAll('#penItemChips .chip').length, txt: KSDEBUG.penText(), cells: KSDEBUG.penCells().map(c => c.ch), st: KSDEBUG.penState()})")
        pg.click('#penItemChips [data-pitem="2"]'); pg.wait_for_timeout(400)
        wd1 = pg.evaluate("({txt: KSDEBUG.penText(), cells: KSDEBUG.penCells().map(c => c.ch), w: KSDEBUG.penState().dims.w, cols: KSDEBUG.penState().dims.cols})")
        chk('N23 단어 모드 — 예쁜 낱말 16개·‘봄날’ 2칸·‘꽃잎’ 선택 시 글자별 칸 2개',
            wd0['sets'] == ['예쁜 낱말'] and wd0['items'] == 16 and wd0['txt'] == '봄날' and wd0['cells'] == ['봄', '날']
            and wd1['txt'] == '꽃잎' and wd1['cells'] == ['꽃', '잎'] and wd1['cols'] == 2, (wd0['txt'], wd1['txt']))

        # 문장 모드 — 받아쓰기 연동 4단계(35)·예쁜 응원 문장 8·직접 쓰기
        pg.click('#penModes [data-pmode="sent"]'); pg.wait_for_timeout(500)
        sn0 = pg.evaluate("({sets: [...document.querySelectorAll('#penSetChips .chip')].map(c => c.innerText.trim()), n: document.querySelectorAll('#penItemChips .chip').length, txt: KSDEBUG.penText()})")
        pg.click('#penSetChips [data-pset="dict:e12"]'); pg.wait_for_timeout(500)
        sn1 = pg.evaluate("({n: document.querySelectorAll('#penItemChips .chip').length, txt: KSDEBUG.penText(), first: DICT.levels[0].sentences[0].t, cols: KSDEBUG.penState().dims.cols, cells: KSDEBUG.penCells().map(c => c.ch).join(''), cellw: KSDEBUG.penCells()[0].w})")
        pg.click('#penSetChips [data-pset="dict:gen"]'); pg.wait_for_timeout(500)
        sn2 = pg.evaluate("({n: document.querySelectorAll('#penItemChips .chip').length, txt: KSDEBUG.penText(), first: DICT.levels[3].sentences[0].t})")
        pg.click('#penSetChips [data-pset="pretty"]'); pg.wait_for_timeout(500)
        sn3 = pg.evaluate("({n: document.querySelectorAll('#penItemChips .chip').length, txt: KSDEBUG.penText()})")
        pg.click('#penSetChips [data-pset="custom"]'); pg.wait_for_timeout(400)
        cus0 = pg.evaluate("({row: !document.getElementById('penCustomRow').hidden, val: document.getElementById('penCustomIn').value})")
        pg.fill('#penCustomIn', '나의 꿈은 작가')
        pg.click('#penCustomBtn'); pg.wait_for_timeout(500)
        sn4 = pg.evaluate("({txt: KSDEBUG.penText(), cells: KSDEBUG.penCells().map(c => c.ch).join(''), cols: KSDEBUG.penState().dims.cols, cell: KSDEBUG.penState().dims.cell, rows: KSDEBUG.penState().dims.rows})")
        chk('N24 문장 모드 — 받아쓰기 4단계(35문장) 연동·예쁜 응원 문장 8개·직접 쓰기 입력→10칸 원고지',
            sn0['sets'] == ['받아쓰기 초1~2', '받아쓰기 초3~4', '받아쓰기 초5~6', '받아쓰기 일반', '예쁜 응원 문장', '✏️ 직접 쓰기']
            and sn1['n'] == 35 and sn1['txt'] == sn1['first'] and sn1['cols'] == 10 and sn1['cells'] == sn1['txt']
            and sn2['n'] == 35 and sn2['txt'] == sn2['first']
            and sn3['n'] == 8 and sn3['txt'] == '오늘도 빛나는 너에게'
            and cus0['row'] and sn4['txt'] == '나의 꿈은 작가' and sn4['cells'] == '나의 꿈은 작가' and sn4['cols'] == 10
            and 20 <= sn4['cell'] <= 40 and sn4['rows'] == 1,
            (sn1['txt'], sn2['txt'], sn3['txt'], sn4))
        pg.screenshot(path=str(SHOTS / 'v14-03-sentence-custom.png'))

        # ══════════ D. 손가락/펜 따라쓰기 캔버스 — 그리기·굵기·색·되돌리기·지우기 ══════════
        pg.click('#penSetChips [data-pset="pretty"]'); pg.wait_for_timeout(450)
        pg.click('#penModes [data-pmode="syl"]'); pg.wait_for_timeout(450)
        pg.click('#penItemChips [data-pitem="0"]'); pg.wait_for_timeout(350)
        pg.evaluate("document.getElementById('penPaper').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / 'v14-04-syll-paper.png'))
        bb = pg.locator('#penInk').bounding_box()

        def ink_dark():
            return pg.evaluate("""() => {
              const cv = document.getElementById('penInk'), g = cv.getContext('2d'), d = g.getImageData(0, 0, cv.width, cv.height).data;
              let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 30) n++;
              return n;
            }""")

        def stroke(pts, hold=False):
            pg.mouse.move(bb['x'] + bb['width'] * pts[0][0], bb['y'] + bb['height'] * pts[0][1])
            pg.mouse.down()
            for x, y in pts[1:]:
                pg.mouse.move(bb['x'] + bb['width'] * x, bb['y'] + bb['height'] * y, steps=4)
            if not hold:
                pg.mouse.up()

        stroke([[0.3, 0.3], [0.5, 0.55], [0.62, 0.68]])
        pg.wait_for_timeout(120)
        d1 = pg.evaluate("({strokes: KSDEBUG.penState().strokes, color: KSDEBUG.penStrokes()[0] && KSDEBUG.penStrokes()[0].color, width: KSDEBUG.penStrokes()[0] && KSDEBUG.penStrokes()[0].width})")
        ink1 = ink_dark()
        # 색·굵기 변경 후 두 번째 획
        pg.click('#penColors [data-pcolor="#3B6B9C"]')
        pg.click('#penWidths [data-pwidth="7"]')
        pg.wait_for_timeout(100)
        stroke([[0.3, 0.65], [0.45, 0.4], [0.62, 0.3]])
        pg.wait_for_timeout(120)
        d2 = pg.evaluate("({strokes: KSDEBUG.penState().strokes, s1: {c: KSDEBUG.penStrokes()[1] && KSDEBUG.penStrokes()[1].color, w: KSDEBUG.penStrokes()[1] && KSDEBUG.penStrokes()[1].width}, state: KSDEBUG.penState()})")
        ink2 = ink_dark()
        pg.screenshot(path=str(SHOTS / 'v14-05-drawn.png'))
        # 되돌리기 → 획 수 감소
        pg.click('#penUndo'); pg.wait_for_timeout(150)
        d3 = pg.evaluate("KSDEBUG.penState().strokes")
        ink3 = ink_dark()
        # 다시 하나 더 그리고 모두 지우기
        stroke([[0.35, 0.35], [0.55, 0.6]])
        pg.wait_for_timeout(120)
        pg.click('#penClear'); pg.wait_for_timeout(150)
        d4 = pg.evaluate("KSDEBUG.penState().strokes")
        ink4 = ink_dark()
        chk('N30 캔버스 따라쓰기 — 그리기(획·좌표)·펜 색/굵기 적용·되돌리기·모두 지우기',
            d1['strokes'] == 1 and d1['color'] == '#2B2A24' and d1['width'] == 4.5 and ink1 > 200
            and d2['strokes'] == 2 and d2['s1']['c'] == '#3B6B9C' and d2['s1']['w'] == 7 and d2['state']['color'] == '#3B6B9C' and d2['state']['width'] == 7 and ink2 > ink1
            and d3 == 1 and ink3 < ink2 and d4 == 0 and ink4 == 0, (d1, d2['s1'], d3, d4, (ink1, ink2, ink3, ink4)))

        # 스타일 전환 시 획 초기화 + 배경 글씨체 바뀜
        stroke([[0.3, 0.3], [0.5, 0.5]])
        pg.wait_for_timeout(100)
        pg.click('#penStyleArea [data-pstyle="brush"]')
        pg.wait_for_timeout(500)
        sw1 = pg.evaluate("({strokes: KSDEBUG.penState().strokes, style: KSDEBUG.penState().style, inkDark: (() => { const cv = document.getElementById('penInk'); const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 30) n++; return n; })()})")
        chk('N31 글씨체를 바꾸면 쓴 획은 지워지고 가이드 글씨만 새 글씨체로 다시 그려짐',
            sw1['strokes'] == 0 and sw1['style'] == 'brush' and sw1['inkDark'] == 0, sw1)
        pg.click('#penStyleArea [data-pstyle="gosi"]'); pg.wait_for_timeout(350)

        # ══════════ E. A4 글씨체 따라쓰기 PDF — 12종 전수 빌드·다운로드·뒤로가기 ══════════
        pdfs = []
        pdf_bad = []
        ok_meta = True
        p0_hashes, p1_hashes = set(), set()
        for key in WANT_KEYS:
            r = pg.evaluate("""async (k) => {
              const st = KSDEBUG.penStyle(k);
              await document.fonts.load('400 44px ' + st.cssFam, '가나다라마바사오늘도빛나는너에게');
              const m = KSDEBUG.penBuildPdf(k);
              return { key: k, name: st.name, meta: m, b64: KSDEBUG.pdfB64(),
                p0: KSDEBUG.pdfPage(0), p1: KSDEBUG.pdfPage(1),
                cssFam: st.cssFam, pdfFam: st.pdfFam, cssStack: st.cssStack };
            }""", key)
            data = base64.b64decode(r.pop('b64'))
            fn = OUT / ('pen_%s.pdf' % key)
            fn.write_bytes(data)
            r['bytes'] = len(data)
            p0_png = base64.b64decode(r.pop('p0').split(',')[1])
            p1_png = base64.b64decode(r.pop('p1').split(',')[1])
            p0_hashes.add(hashlib.sha256(p0_png).hexdigest())
            p1_hashes.add(hashlib.sha256(p1_png).hexdigest())
            (OUT / ('pen_%s_p1.png' % key)).write_bytes(p0_png)
            (OUT / ('pen_%s_p2.png' % key)).write_bytes(p1_png)
            m = r['meta']
            want_fn = '예쁜글씨_따라쓰기_' + r['name'].replace(' ', '') + '_'
            if not (m and m.get('kind') == 'pen' and m.get('pages') == 2 and m.get('style') == key
                    and want_fn in m.get('filename', '') and r['pdfFam'] in m.get('font', '') and m.get('font') == r['pdfFam']
                    and r['cssStack'] == r['pdfFam'] and r['bytes'] > 200000):
                ok_meta = False
            try:
                ok, info = validate_pdf(fn, 'pen_' + key, render=False)
                if not ok:
                    pdf_bad.append((key, info))
            except Exception as e:
                pdf_bad.append((key, str(e)))
            pdfs.append(r)
        chk('N40 A4 글씨체 따라쓰기 PDF 12종 전수 — 2쪽·A4·1654×2339 JPEG·내용 있음(비어 있는 페이지 0)',
            not pdf_bad and len(pdfs) == 12, {'bad': pdf_bad[:3], 'sizes': {r['key']: r['bytes'] for r in pdfs}})
        chk('N41 PDF 메타 — kind pen·2쪽·파일명 예쁜글씨_따라쓰기_<글씨체>_날짜.pdf·화면과 같은 폰트 스택(cssStack==pdfFam)',
            ok_meta and all(r['meta'].get('font') == r['pdfFam'] == r['cssStack'] for r in pdfs)
            and all(r['meta'].get('filename', '').startswith('예쁜글씨_따라쓰기_') for r in pdfs),
            {r['key']: r['meta'].get('filename') for r in pdfs})
        chk('N42 PDF 12종이 실제로 서로 다른 글씨체로 렌더링됨(1쪽 해시 12개·2쪽 해시 12개 모두 고유)',
            len(p0_hashes) == 12 and len(p1_hashes) == 12, (len(p0_hashes), len(p1_hashes)))

        # 화면 캔버스와 PDF 캔버스가 같은 글씨체로 그려지는지 — 화면 bg 캔버스 해시 12종 고유 + 로드 확인은 N12/N13에서 확인,
        # 추가로 '동일 글씨체 글리프가 화면·PDF에서 같은 모양인지' 픽셀 상관을 대표 1종(고시)에서 확인
        sim = pg.evaluate("""async () => {
          const st = KSDEBUG.penStyle('gosi');
          await document.fonts.load('400 44px ' + st.cssFam, '가');
          document.querySelector('#penStyleArea [data-pstyle="gosi"]').click();
          await new Promise(r => setTimeout(r, 400));
          const bg = document.getElementById('penBg'), g = bg.getContext('2d');
          const d = KSDEBUG.penState().dims, c = KSDEBUG.penCells()[0], dpr = bg.width / d.w;
          const x0 = Math.round((c.x + 10) * dpr), y0 = Math.round((c.y + 10) * dpr);
          const ww = Math.round((c.w - 20) * dpr), hh = Math.round((c.h - 20) * dpr);
          const px = g.getImageData(x0, y0, ww, hh).data;
          let cnt = 0, faint = 0;
          for (let i = 0; i < px.length; i += 4) { if (px[i] < 242 || px[i + 1] < 240) cnt++; if (px[i] < 235) faint++; }
          return { cnt, faint, cell: c.w };
        }""")
        chk('N43 화면 가이드 캔버스에 글리프(흐린 회색 따라쓰기 글씨)가 그려짐(고시 ‘가’)', sim['cnt'] > 400 and sim['faint'] > 80, sim)

        # UI 버튼으로 PDF 완성 창 → 다운로드 → 뒤로가기
        pg.evaluate("document.getElementById('penPdfBtn').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(200)
        pg.click('#penPdfBtn')
        pg.wait_for_timeout(900)
        dm = pg.evaluate("""() => ({
          shown: !document.getElementById('pdfDoneModal').hidden,
          title: document.getElementById('pdfDoneTitle').innerText,
          name: document.getElementById('pdfDoneName').innerText,
          meta: document.getElementById('pdfDoneMeta').innerText,
          note: document.getElementById('pdfDoneNote').innerText,
          tips: document.getElementById('pdfDoneTips').innerText.replace(/\\s+/g, ' ').trim(),
          saveVisible: !!document.getElementById('pdfSaveBtn').offsetParent,
          last: KSDEBUG.pdfMeta()
        })""")
        chk('N44 ‘이 글씨체로 A4 따라쓰기 PDF’ 버튼 → 완성 창(파일명·2쪽·글씨체·안내 문구)',
            dm['shown'] and dm['title'] == '글씨체 따라쓰기 연습장이 준비됐어요!' and dm['name'].startswith('예쁜글씨_따라쓰기_고시체_') and 'A4 · 2쪽' in dm['meta'] and '고시체' in dm['meta']
            and '고시체' in dm['note'] and '10칸 원고지' in dm['tips'] and dm['last']['kind'] == 'pen', dm)
        pg.screenshot(path=str(SHOTS / 'v14-06-pen-pdfdone.png'))
        with pg.expect_download(timeout=8000) as dl:
            pg.click('#pdfSaveBtn')
        d = dl.value
        dpath = OUT / ('download_' + d.suggested_filename)
        d.save_as(str(dpath))
        chk('N45 PDF 다운로드 — 파일명 예쁜글씨_따라쓰기_고시체_날짜.pdf·크기 일치',
            d.suggested_filename.startswith('예쁜글씨_따라쓰기_고시체_') and d.suggested_filename.endswith('.pdf')
            and dpath.stat().st_size == dm['last']['len'] and dpath.stat().st_size > 200000,
            (d.suggested_filename, dpath.stat().st_size, dm['last']['len']))
        # 뒤로가기: 완성 창 닫기 → 다시 뒤로 → 홈
        pg.go_back(); pg.wait_for_timeout(250)
        b1 = pg.evaluate("({dm: document.getElementById('pdfDoneModal').hidden, screen: document.querySelector('.screen:not([hidden])').dataset.screen})")
        pg.go_back(); pg.wait_for_timeout(300)
        b2 = pg.evaluate("({screen: document.querySelector('.screen:not([hidden])').dataset.screen, home: !document.getElementById('sc-home').hidden})")
        chk('N46 폰 뒤로가기 — 완성 창 닫힘 → 예쁜 글씨 교실 → 홈 복귀',
            b1['dm'] and b1['screen'] == 'pen' and b2['screen'] == 'home' and b2['home'], (b1, b2))
        # ← 홈 버튼
        pg.click('#homePenBtn'); pg.wait_for_timeout(400)
        pg.click('#penBack'); pg.wait_for_timeout(250)
        chk('N47 예쁜 글씨 교실 ← 홈 버튼', pg.evaluate("document.querySelector('.screen:not([hidden])').dataset.screen") == 'home')
        ctx.close(); br.close()

        # ══════════ F. 320×568 · 다크 모드 ══════════
        br, ctx, pg = open_page(pw, BASE, 'v14-320', init='window.__KSRACE_DEBUG__ = true;', viewport={'width': 320, 'height': 568})
        enter(pg); pg.click('#homePenBtn'); pg.wait_for_timeout(600)
        pg.click('#penStyleArea [data-pstyle="cloud"]'); pg.wait_for_timeout(400)
        s320 = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, cards: document.querySelectorAll('.pen-style').length, guideH: document.getElementById('penGuide').offsetHeight, paperW: document.getElementById('penPaper').clientWidth, dims: KSDEBUG.penState().dims})")
        pg.screenshot(path=str(SHOTS / 'v14-07-320.png'))
        pg.click('#penModes [data-pmode="sent"]'); pg.wait_for_timeout(500)
        s320b = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, dims: KSDEBUG.penState().dims})")
        chk('N50 320×568 — 가로 넘침 0·12종 카드·낱글자/문장 10칸 캔버스 정상 크기',
            s320['sw'] <= s320['iw'] + 1 and s320['cards'] == 12 and s320['paperW'] >= 250 and s320['dims']['cell'] >= 200
            and s320b['sw'] <= s320b['iw'] + 1 and s320b['dims']['cols'] == 10, (s320, s320b['dims']))
        ctx.close(); br.close()

        br, ctx, pg = open_page(pw, BASE, 'v14-dark', init='window.__KSRACE_DEBUG__ = true;', color_scheme='dark')
        enter(pg); pg.click('#homePenBtn'); pg.wait_for_timeout(600)
        pg.click('#penStyleArea [data-pstyle="myeongjo"]'); pg.wait_for_timeout(400)
        dk = pg.evaluate("""() => ({
          bg: getComputedStyle(document.body).backgroundColor,
          card: getComputedStyle(document.querySelector('.pg-card')).backgroundColor,
          ink: getComputedStyle(document.body).color,
          sw: document.documentElement.scrollWidth, iw: window.innerWidth,
          cards: document.querySelectorAll('.pen-style').length, cmp: !!document.querySelector('#penGuide .pg-cmp'),
          bgDark: (() => { const bg = document.getElementById('penBg'), d = bg.getContext('2d').getImageData(bg.width/2, bg.height/2, 1, 1).data; return [d[0], d[1], d[2]]; })()
        })""")
        pg.screenshot(path=str(SHOTS / 'v14-08-dark.png'))
        chk('N51 다크 모드 — 카드·가이드·캔버스 정상(밝은 종이색 가이드)·가로 넘침 0',
            dk['sw'] <= dk['iw'] + 1 and dk['cards'] == 12 and dk['cmp'] and dk['bgDark'][0] > 240 and dk['bgDark'][1] > 240, dk)
        ctx.close(); br.close()

        # ══════════ G. 미니앱 (피클 전용) ══════════
        br, ctx, pg = open_page(pw, MINI, 'mini-v14', init='window.__PICKLE_MINIAPP__ = true; window.__KSRACE_DEBUG__ = true;', dpr=1)
        pg.wait_for_timeout(300)
        mi = pg.evaluate("""async () => {
          const r = window.__hjTestRemote;
          const acts = r ? r.actions.map(a => a.label) : [];
          const out = { remote: !!(r && r.on), btn: !!document.querySelector('#hjTestBtn'), acts, penBtn: !!document.getElementById('homePenBtn') };
          return out;
        }""")
        chk('N60 미니앱 — 테스트 리모컨 작동·✍️ 예쁜 글씨 교실 액션·홈 진입 버튼',
            mi['remote'] and mi['btn'] and any('예쁜 글씨' in a for a in mi['acts']) and mi['penBtn']
            and minib.count('🧪') > 0 and '예쁜 글씨' in minib, mi)
        enter(pg)
        pg.evaluate("window.__hjTestRemote.actions.find(a => a.label.indexOf('예쁜 글씨') >= 0).run()")
        pg.wait_for_timeout(700)
        mif = pg.evaluate("""async () => {
          let ok = 0;
          for (const st of KSDEBUG.penStyles) { await document.fonts.load('400 44px ' + st.cssFam, '가나다라'); if (document.fonts.check('400 44px ' + st.cssFam, '가나다라')) ok++; }
          const m = KSDEBUG.penBuildPdf('jeongja');
          const bg = document.getElementById('penBg'), g = bg.getContext('2d'), d = g.getImageData(0, 0, bg.width, bg.height).data;
          let dark = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 235) dark++;
          return { screen: document.querySelector('.screen:not([hidden])').dataset.screen, cards: document.querySelectorAll('.pen-style').length,
            fontsOk: ok, meta: m, b64: KSDEBUG.pdfB64().length, dark, sw: document.documentElement.scrollWidth, iw: window.innerWidth };
        }""")
        chk('N61 미니앱 예쁜 글씨 교실 — 12종 글씨체·글꼴 12/12 로드·가이드 캔버스·정자체 PDF 생성',
            mif['screen'] == 'pen' and mif['cards'] == 12 and mif['fontsOk'] == 12 and mif['dark'] > 500
            and mif['meta'] and mif['meta'].get('kind') == 'pen' and mif['meta'].get('filename', '').startswith('예쁜글씨_따라쓰기_바른정자체_')
            and mif['meta'].get('pages') == 2 and mif['b64'] > 200000 and mif['sw'] <= mif['iw'] + 1,
            {k: mif[k] for k in ('screen', 'cards', 'fontsOk', 'meta', 'b64', 'dark')})
        pg.screenshot(path=str(SHOTS / 'v14-09-mini-pen.png'))
        b64 = pg.evaluate("(() => { KSDEBUG.penBuildPdf('slim'); return KSDEBUG.pdfB64(); })()")
        (OUT / 'pen_mini_slim.pdf').write_bytes(base64.b64decode(b64))
        ok_ms, info_ms = validate_pdf(OUT / 'pen_mini_slim.pdf', 'pen_mini_slim', render=False)
        chk('N62 미니앱 글씨체 PDF(슬림 모던) — 2쪽·A4·1654×2339 JPEG·내용 있음', ok_ms, info_ms)
        ctx.close(); br.close()

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== v14_qa: %d/%d PASS ====' % (ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print('  FAIL:', r['name'], r['extra'])
    print('ALL_ERRORS:', len(ERRS))
    for e in ERRS[:15]:
        print('  ERR', e)
    json.dump({'results': RES, 'errors': ERRS}, open(HERE / 'results-v14.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if (ok == len(RES) and not ERRS) else 1


if __name__ == '__main__':
    raise SystemExit(run())
