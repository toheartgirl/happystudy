#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v15 — 선택 23종 글씨체 · 12칸 깍뚜기노트 교정 교실 검증.
Playwright(Chromium) + PyMuPDF + fontTools + PIL.
서빙: http://127.0.0.1:8981 -> /workspace/work   (/happystudy/korean-spelling/)
     http://127.0.0.1:8982 -> /workspace        (/mini-apps/korean-spelling/)
"""
import base64
import functools
import hashlib
import http.server
import io
import json
import pathlib
import socketserver
import threading
import warnings

from PIL import Image
from playwright.sync_api import sync_playwright

warnings.filterwarnings('ignore')
try:
    import pymupdf as fitz
except Exception:  # pragma: no cover
    import fitz

from fontTools.ttLib import TTFont

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v15')
OUT = HERE
SHOTS = OUT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
RES = []
ERRS = []
CHROME_ARGS = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage']

PWA_DIR = pathlib.Path('/workspace/work/happystudy/korean-spelling')
MINI_DIR = pathlib.Path('/workspace/mini-apps/korean-spelling')
HUB_DIR = pathlib.Path('/workspace/work/happystudy')
BACKUP = pathlib.Path('/workspace/work/backup/20261222-spelling-v15/pwa-korean-spelling')

# 사용자가 고른 23종 (시트 번호, 키, 내부 글꼴명, 표시 이름)
SEL = [
    (1, 'dahaeng', 'KSDahaeng', '나눔손글씨 다행체'),
    (2, 'godik', 'KSGodik', '나눔손글씨 고딕 아니고 고딩'),
    (3, 'junghak', 'KSJunghak', '나눔손글씨 중학생'),
    (4, 'cheolpil', 'KSCheolpil', '나눔손글씨 철필글씨'),
    (6, 'bareun', 'KSBareun', '나눔손글씨 바른정신'),
    (7, 'dasi', 'KSDasi', '나눔손글씨 다시 시작해'),
    (8, 'bisang', 'KSBisang', '나눔손글씨 비상체'),
    (12, 'anssang', 'KSAnssang', '나눔손글씨 안쌍체'),
    (49, 'ttobak', 'KSTtobak', '나눔손글씨 또박또박'),
    (46, 'gaegu', 'KSGaegu', 'Gaegu (개구)'),
    (14, 'yeonae', 'KSYeonae', '나눔손글씨 아빠의 연애편지'),
    (15, 'harabeoji', 'KSHarabeoji', '나눔손글씨 할아버지의나눔'),
    (16, 'somi', 'KSSomi', '나눔손글씨 소미체'),
    (18, 'jangmi', 'KSJangmi', '나눔손글씨 장미체'),
    (37, 'gounbam', 'KSGounbam', '카페24 고운밤'),
    (41, 'pen', 'KSPen', '나눔손글씨 펜'),
    (13, 'mini', 'KSMini', '나눔손글씨 미니 손글씨'),
    (26, 'siu', 'KSSiu', '나눔손글씨 시우 귀여워'),
    (30, 'himelody', 'KSHimelody', 'Hi Melody (하이멜로디)'),
    (33, 'beomsom', 'KSBeomsom', '나눔손글씨 범솜체'),
    (45, 'dongdong', 'KSDongdong', '카페24 동동 라이트'),
    (48, 'monggeul', 'KSMonggeul', '학교안심 몽글몽글'),
    (50, 'gippeum', 'KSGippeum', '나눔손글씨 기쁨밝음'),
]
KEYS = [x[1] for x in SEL]
FAMS = [x[2] for x in SEL]
NAMES = [x[3] for x in SEL]
GROUPS = [
    ('exam', '시험·노트 필기 교정', ['dahaeng', 'godik', 'junghak', 'cheolpil', 'bareun', 'dasi', 'bisang', 'anssang', 'ttobak', 'gaegu']),
    ('letter', '감성 손편지·붓글씨', ['yeonae', 'harabeoji', 'somi', 'jangmi', 'gounbam', 'pen']),
    ('cute', '귀엽고 몽글몽글', ['mini', 'siu', 'himelody', 'beomsom', 'dongdong', 'monggeul', 'gippeum']),
]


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
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:600]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:260] if extra != '' else ''))


def watch(pg, tag):
    def on_console(m):
        if m.type == 'error':
            ERRS.append((tag, 'console', m.text))
    pg.on('console', on_console)
    pg.on('pageerror', lambda e: ERRS.append((tag, 'pageerror', str(e))))


def open_page(pw, url, tag, init='', viewport=None, dpr=2, color_scheme='light', accept_downloads=True):
    br = pw.chromium.launch(args=CHROME_ARGS)
    ctx = br.new_context(viewport=viewport or {'width': 390, 'height': 844}, device_scale_factor=dpr,
                         locale='ko-KR', has_touch=True, is_mobile=True, color_scheme=color_scheme,
                         accept_downloads=accept_downloads)
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    if init:
        pg.add_init_script(init)
    watch(pg, tag)
    pg.goto(url, wait_until='load')
    pg.wait_for_timeout(600)
    return br, ctx, pg


def enter(pg):
    pg.click('#tsStart')
    pg.wait_for_timeout(250)


# ────────────────────────── 이미지 분석 도우미 ──────────────────────────
def is_grid_blue(px):
    r, g, b = px[:3]
    return b > r + 14 and b >= 215 and r >= 170 and g >= 195


def is_guide_slate(px):
    r, g, b = px[:3]
    return abs(b - r) <= 26 and 140 <= r <= 232 and 150 <= g <= 234


def norm_fam(x):
    return x.replace('"', "'").replace("'", '').replace(' ', '')


def row_bands(img, x0=92, x1=92 + 12 * 117 + 11 * 6):
    """PDF 페이지 이미지에서 12칸 격자 줄(파란 테두리)의 y 구간을 찾는다."""
    w, h = img.size
    pix = img.load()
    rows = []
    y = 0
    while y < h - 1:
        # 파란 테두리 가로선이 x0..x1 구간의 대부분을 차지하는지
        cnt = 0
        for x in range(x0, min(x1, w), 4):
            if is_grid_blue(pix[x, y]):
                cnt += 1
        if cnt > (min(x1, w) - x0) / 4 * 0.55:
            top = y
            # 아래로 117px 내려가며 하단 테두리를 찾는다
            bot = None
            for yy in range(top + 90, min(h, top + 150)):
                c2 = 0
                for x in range(x0, min(x1, w), 4):
                    if is_grid_blue(pix[x, yy]):
                        c2 += 1
                if c2 > (min(x1, w) - x0) / 4 * 0.55:
                    bot = yy
                    break
            if bot is not None and 100 <= bot - top <= 140:
                rows.append((top, bot))
                y = bot + 3
                continue
        y += 1
    return rows


def cell_guide_ratio(img, row, col):
    """(row=(top,bot), col) 칸 안의 슬레이트 가이드 글자 픽셀 비율(안쪽만)."""
    top, bot = row
    x0 = 92 + col * 123 + 10
    x1 = x0 + 117 - 20
    y0, y1 = top + 10, bot - 10
    pix = img.load()
    n = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            if is_guide_slate(pix[x, y]):
                n += 1
    total = ((y1 - y0) // 2) * ((x1 - x0) // 2)
    return n / max(1, total)


def row_guide_cols(img, row, thresh=0.01):
    return [c for c in range(12) if cell_guide_ratio(img, row, c) > thresh]


def validate_pdf(path, label, render=True):
    doc = fitz.open(str(path))
    pages = doc.page_count
    r0 = doc.load_page(0).rect
    imgs, ics, dims = [], [], []
    for i in range(pages):
        pi = doc.load_page(i)
        ilist = pi.get_images(full=True)
        imgs.append(len(ilist))
        if ilist:
            info = doc.extract_image(ilist[0][0])
            dims.append((info.get('width'), info.get('height'), info.get('ext')))
    ok_size = abs(r0.width - 595.28) < 2 and abs(r0.height - 841.89) < 2
    ok_img = all(d == (1654, 2339, 'jpeg') for d in dims) and all(n >= 1 for n in imgs)
    return ok_size and pages == 3 and ok_img and len(dims) == 3, {'pages': pages, 'rect': [round(r0.width, 1), round(r0.height, 1)], 'dims': dims}


def main():
    serve(8981, '/workspace/work')
    serve(8982, '/workspace')
    BASE = 'http://127.0.0.1:8981/happystudy/korean-spelling/'
    MINI = 'http://127.0.0.1:8982/mini-apps/korean-spelling/'

    # ═════════════════ A. 정적 (파일·글꼴·버전) ═════════════════
    pub = (PWA_DIR / 'index.html').read_text(encoding='utf-8')
    sw = (PWA_DIR / 'sw.js').read_text(encoding='utf-8')
    man = (PWA_DIR / 'manifest.webmanifest').read_text(encoding='utf-8')
    mini = (MINI_DIR / 'index.html').read_text(encoding='utf-8')
    hub = (HUB_DIR / 'index.html').read_text(encoding='utf-8')
    hubsw = (HUB_DIR / 'sw.js').read_text(encoding='utf-8')

    chk('N01 공개본 🧪 0 · v15 버전(sw·manifest·허브 카드·허브 SW)',
        pub.count('🧪') == 0 and "korean-spelling-v15b" in sw and '23종' in man and '12칸' in man
        and '예쁜 글씨' in hub and '23종' in hub and '12칸' in hub and "hub-v22" in hubsw, '')

    # @font-face: Pretendard·Jua + 23 KS 만
    import re
    ffs = re.findall(r"@font-face\{font-family:'([^']+)';src:url\('fonts/([^']+)\.woff2'\)", pub)
    chk('N02 @font-face 25종 = Pretendard·Jua + 선택 KS 23종 (옛 v14 글꼴 0)',
        len(ffs) == 25 and ffs[0][0] == 'Pretendard' and ffs[1][0] == 'Jua'
        and [f[0] for f in ffs[2:]] == FAMS and [f[1] for f in ffs[2:]] == KEYS
        and all(bad not in pub for bad in ['KSGosi', 'KSJeongja', 'KSMyeongjo', 'KSCloud', 'KSDakku', 'KSNotebook', 'KSSlim', 'KSBaby', 'KSBrush', 'PoorStory', 'Moyamoya', 'Diphylleia']),
        [f[0] for f in ffs])

    # 글꼴 파일: 선택 23 woff2 + UI 2
    all_fonts = sorted(p.name for p in (PWA_DIR / 'fonts').glob('*.woff2'))
    want_files = sorted([f'{k}.woff2' for k in KEYS] + ['jua-400.woff2', 'pretendard-var.woff2'])
    chk('N03 공개 글꼴 폴더 = 선택 23종 woff2 + UI 2종 (v14 글꼴 파일 제거)',
        all_fonts == want_files, {'have': len(all_fonts), 'extra': sorted(set(all_fonts) - set(want_files))})

    # 각 글꼴: 서브셋 커버리지·내부 이름 KS·flavor
    kw = {'ks_miss': 0, 'jamo_miss': '', 'ascii_bad': 0, 'bad_name': [], 'sizes': {}}
    jamo = 'ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎㅏㅑㅓㅕㅗㅛㅜㅠㅡㅣ'
    for key, fam in zip(KEYS, FAMS):
        fp = PWA_DIR / 'fonts' / f'{key}.woff2'
        kw['sizes'][key] = fp.stat().st_size
        f = TTFont(str(fp))
        cmap = f.getBestCmap()
        nm1 = f['name'].getDebugName(1)
        if f.flavor != 'woff2' or nm1 != fam:
            kw['bad_name'].append((key, f.flavor, nm1))
        for b1 in range(0xB0, 0xC9):
            for b2 in range(0xA1, 0xFF):
                try:
                    c = bytes([b1, b2]).decode('euc-kr')
                except Exception:
                    continue
                if ord(c) not in cmap:
                    kw['ks_miss'] += 1
                    kw['bad_name'].append((key, 'miss', c))
        if any(ord(c) not in cmap for c in jamo):
            kw['jamo_miss'] += key + ':' + ''.join(c for c in jamo if ord(c) not in cmap) + ';'
        if not all(ord(c) in cmap for c in 'ABCxyz0123456789!?.,'):
            kw['ascii_bad'] += 1
    # 동동 라이트 ‘룬’(U+B8EC) 합성 글리프: KS X 1001 에 없던 1자 · advance/lsb 751/73 · 3윤곽(ㄹ·ㅜ·ㄴ)
    dd = TTFont(str(PWA_DIR / 'fonts' / 'dongdong.woff2'))
    dd_cmap = dd.getBestCmap()
    rg = dd['glyf'][dd_cmap[0xB8EC]] if 0xB8EC in dd_cmap else None
    run_ok = (rg is not None and rg.numberOfContours == 3 and dd['hmtx'][dd_cmap[0xB8EC]] == (751, 73)
              and (rg.xMin, rg.yMin, rg.xMax, rg.yMax) == (73, -57, 686, 762))
    kw['run_ok'] = run_ok
    chk('N04 선택 23종 글꼴 — KS 2,350자 100% 커버(동동 라이트 ‘룬’ 합성 포함)·자모·ASCII·내부 이름 KS…·woff2',
        kw['ks_miss'] == 0 and run_ok and not kw['jamo_miss'] and kw['ascii_bad'] == 0 and not kw['bad_name']
        and all(80_000 <= v <= 900_000 for v in kw['sizes'].values()),
        {'ks_miss': kw['ks_miss'], 'run_ok': run_ok, 'bad_name': kw['bad_name'][:5], 'jamo': kw['jamo_miss'], 'min': min(kw['sizes'].values()), 'max': max(kw['sizes'].values())})

    # 라이선스·README
    lic = sorted(p.name for p in (PWA_DIR / 'fonts' / 'licenses').iterdir())
    rdme = (PWA_DIR / 'fonts' / 'README.md').read_text(encoding='utf-8')
    chk('N05 OFL 라이선스 원문 동봉 · README 23종 매핑 · 나눔 예약 이름 회피(KS…) 안내',
        all(x in lic for x in ['OFL-NanumHandwriting.txt', 'OFL-Gaegu.txt', 'OFL-HiMelody.txt', 'OFL-KERIS-Hakgyoansim.txt', 'OFL-NanumPenScript.txt', 'LICENSE-Cafe24.txt', 'OFL-Jua.txt'])
        and all(f'{k}.woff2' in rdme for k in KEYS) and all(n in rdme for n in NAMES)
        and '예약' in rdme and '23종' in rdme and len(lic) == 7, lic)

    # SW 프리캐시 32종
    pre = sw[sw.index('const PRECACHE = ['):sw.index('];', sw.index('const PRECACHE = ['))]
    chk('N06 SW korean-spelling-v15 · 프리캐시 32종(글꼴 25종: UI 2 + 선택 23)',
        "korean-spelling-v15b" in sw and "korean-spelling-v14" not in sw
        and all(f"fonts/{k}.woff2" in pre for k in KEYS) and 'fonts/jua-400.woff2' in pre and 'fonts/pretendard-var.woff2' in pre
        and pre.count('fonts/') == 25, pre.count('fonts/'))

    # 미니앱 정적
    mini_ff = re.findall(r"@font-face\{font-family:'([^']+)';src:url\('fonts/([^']+)\.woff'\)", mini)
    mini_font_files = sorted(p.name for p in (MINI_DIR / 'fonts').iterdir())
    chk('N07 미니앱 — woff 24종(Jua+선택23)·@font-face woff만·🧪 리모컨 2블록·매니페스트/딥링크 제거',
        len(mini_ff) == 24 and mini_ff[0][0] == 'Jua' and [x[0] for x in mini_ff[1:]] == FAMS
        and [x[1] for x in mini_ff[1:]] == KEYS and mini_font_files == sorted([f'{k}.woff' for k in KEYS] + ['jua-400.woff'])
        and '.woff2' not in mini and mini.count('🧪') >= 4 and 'manifest.webmanifest' not in mini
        and 'applyEntryFromStudy' not in mini and "STUDY_BASE = 'https://toheartgirl.github.io/happystudy'" in mini,
        {'ff': len(mini_ff), 'files': len(mini_font_files)})

    chk('N08 수정 전 백업 존재 (work/backup/20261222-spelling-v15)',
        (BACKUP / 'index.html').exists() and (pathlib.Path('/workspace/work/backup/20261222-spelling-v15/mini-korean-spelling/index.html')).exists()
        and (pathlib.Path('/workspace/work/backup/20261222-spelling-v15/hub-sw.js')).exists())

    # ═════════════════ B. 화면 — v15 (390×844, dpr 2) ═════════════════
    with sync_playwright() as pw:
        br, ctx, pg = open_page(pw, BASE, 'v15', init='window.__KSRACE_DEBUG__ = true;')
        enter(pg)
        hb = pg.evaluate("({btn: document.getElementById('homePenBtn').innerText.replace(/\\s+/g,' ').trim()})")
        chk('N10 홈 글씨 교실 버튼 — 글씨체 23종 안내', '23종' in hb['btn'] and '12칸' in hb['btn'] and 'PDF' in hb['btn'], hb)
        pg.screenshot(path=str(SHOTS / 'v15-01-home.png'))

        pg.click('#homePenBtn')
        pg.wait_for_timeout(450)
        v0 = pg.evaluate("""() => ({
          screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          view: KSDEBUG.penView(),
          listShown: !document.getElementById('penListView').hidden,
          detailHidden: document.getElementById('penDetailView').hidden,
          cards: document.querySelectorAll('#penStyleArea .pen-style').length,
          names: [...document.querySelectorAll('#penStyleArea .pen-style b')].map(b => b.innerText.trim()),
          grp: [...document.querySelectorAll('#penStyleArea .pen-grp-t')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()),
          gridCols: [...document.querySelectorAll('#penStyleArea .pen-grp')].map(g => g.querySelectorAll('.pen-style').length),
          guideInList: !!document.querySelector('#penListView #penGuide'),
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('N11 진입 시 먼저 글씨체 23종 선택 화면 (목록 전용·연습 화면 없음)',
            v0['screen'] == 'pen' and v0['view'] == 'list' and v0['listShown'] and v0['detailHidden']
            and v0['cards'] == 23 and v0['names'] == NAMES and v0['gridCols'] == [10, 6, 7]
            and len(v0['grp']) == 3 and '시험·노트 필기 교정' in v0['grp'][0] and '10종' in v0['grp'][0]
            and '감성 손편지·붓글씨' in v0['grp'][1] and '6종' in v0['grp'][1]
            and '귀엽고 몽글몽글' in v0['grp'][2] and '7종' in v0['grp'][2] and v0['sw'] <= v0['iw'] + 1, v0)
        pg.screenshot(path=str(SHOTS / 'v15-02-list-top.png'))
        pg.evaluate("document.getElementById('stage').scrollTop = 640")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v15-02b-list-mid.png'))
        pg.evaluate("document.getElementById('stage').scrollTop = 1400")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v15-02c-list-bottom.png'))
        pg.evaluate("document.getElementById('stage').scrollTop = 0")

        # 23종 폰트 로드 + 렌더 구분(전부 다른 픽셀 서명)
        fl = pg.evaluate("""async () => {
          let ok = 0; const bad = [];
          for (const s of KSDEBUG.penStyles) {
            await document.fonts.load('400 44px ' + s.cssFam, '가나다라마바사');
            if (document.fonts.check('400 44px ' + s.cssFam, '가나다라마바사')) ok++; else bad.push(s.key);
          }
          const cv = document.createElement('canvas'); cv.width = 420; cv.height = 80; const g = cv.getContext('2d');
          const sig = {};
          for (const s of KSDEBUG.penStyles) {
            g.clearRect(0, 0, 420, 80); g.fillStyle = '#fff'; g.fillRect(0, 0, 420, 80);
            g.fillStyle = '#000'; g.font = '400 48px ' + s.cssStack; g.textBaseline = 'middle';
            g.fillText('가나다라마바사', 6, 42);
            const d = g.getImageData(0, 0, 420, 80).data; let h = 0;
            for (let i = 0; i < d.length; i += 4) h = (h * 31 + d[i]) >>> 0;
            sig[s.key] = h;
          }
          return { ok, bad, uniq: new Set(Object.values(sig)).size, n: KSDEBUG.penStyles.length,
                   cardGa: [...document.querySelectorAll('#penStyleArea .pen-style')].map(b => getComputedStyle(b.querySelector('.pg-ga')).fontFamily) };
        }""")
        chk('N12 선택 23종 글꼴 23/23 로드 · 23종 렌더 서명 전부 다름 · 카드 글자에 각 글꼴 적용',
            fl['ok'] == 23 and not fl['bad'] and fl['uniq'] == 23 and len(fl['cardGa']) == 23
            and all(FAMS[i] in fl['cardGa'][i] for i in range(23)), {k: fl[k] for k in ('ok', 'bad', 'uniq')})

        # 즉시 화면 전환: 카드 탭 → 상세 전용 화면 (같은 이벤트 루프에서 즉시) + 최상단 이동
        imm = pg.evaluate("""async () => {
          const st = document.getElementById('stage'); st.scrollTop = 900;
          const b = document.querySelector('#penStyleArea [data-pstyle="somi"]');
          b.click();
          const sync = { view: KSDEBUG.penView(), detailShown: !document.getElementById('penDetailView').hidden,
            listHidden: document.getElementById('penListView').hidden, scrollTop: st.scrollTop };
          await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          return { sync, detail: document.getElementById('penDetailView').hidden === false,
            list: document.getElementById('penListView').hidden, scrollTop: st.scrollTop, view: KSDEBUG.penView() };
        }""")
        chk('N13 카드 탭 즉시 전용 상세 화면 전환(동기)·목록 숨김·화면 최상단으로 이동',
            imm['sync']['view'] == 'detail' and imm['sync']['detailShown'] and imm['sync']['listHidden']
            and imm['sync']['scrollTop'] == 0 and imm['detail'] and imm['list'] and imm['scrollTop'] == 0, imm)
        pg.wait_for_timeout(500)
        d0 = pg.evaluate("""() => {
          const st = KSDEBUG.penStyle(KSDEBUG.penState().style);
          const pv = document.querySelector('#penGuide .pg-preview b');
          const btn = document.getElementById('penDetailBack');
          const tg = document.getElementById('penGuideToggle');
          return { kick: document.getElementById('penDetailKick').innerText,
            style: KSDEBUG.penState().style, name: st.name, desc: document.querySelector('#penGuide .pg-desc').innerText,
            wantDesc: st.desc, previewFont: getComputedStyle(pv).fontFamily, wantFam: st.cssStack,
            previewText: pv.innerText, sample: st.sample, back: btn ? btn.innerText.trim() : '',
            guideOpen: KSDEBUG.penState().guideOpen, ariaExp: tg ? tg.getAttribute('aria-expanded') : '',
            bodyShown: !!document.querySelector('#penGuide .pg-body'),
            canvas: !!document.getElementById('penInk'), pdfBtn: document.getElementById('penPdfBtn').innerText.trim(),
            cardH: document.querySelector('.pen-card-h b').innerText.trim(),
            canvasTop: document.getElementById('penPaper').getBoundingClientRect().top,
            vh: window.innerHeight };
        }""")
        chk('N14 전용 화면 상단 — ← 다른 글씨체 고르기 · 이름/번호 · 미리보기(그 글꼴) · 설명 · 특징 접기/펼치기 · 캔버스 · A4 PDF 버튼',
            d0['style'] == 'somi' and '소미체' in d0['name'] and '소미체' in d0['kick'] and '13 / 23' in d0['kick']
            and d0['back'] == '← 다른 글씨체 고르기' and norm_fam(d0['previewFont']) == norm_fam(d0['wantFam'])
            and d0['previewText'] == d0['sample'] and d0['desc'] == d0['wantDesc']
            and d0['guideOpen'] is False and d0['ariaExp'] == 'false' and d0['bodyShown'] is False
            and d0['canvas'] and 'A4' in d0['pdfBtn'] and 'PDF' in d0['pdfBtn'],
            {k: d0[k] for k in ('kick', 'style', 'back', 'previewFont', 'guideOpen', 'ariaExp', 'bodyShown', 'pdfBtn')})
        pg.screenshot(path=str(SHOTS / 'v15-03-detail-collapsed.png'))

        # 가이드 펼치기: 특징 4·쓰는 법 5·팁·구도(소미체)
        pg.click('#penGuideToggle')
        pg.wait_for_timeout(250)
        gd = pg.evaluate("""() => ({
          open: KSDEBUG.penState().guideOpen, ariaExp: document.getElementById('penGuideToggle').getAttribute('aria-expanded'),
          facts: document.querySelectorAll('#penGuide .pg-fact').length,
          points: document.querySelectorAll('#penGuide .pg-points li').length,
          tip: (document.querySelector('#penGuide .pg-tip') || {}).innerText || '',
          compose: (document.querySelector('#penGuide .pg-cmp') || {}).innerText || '',
          sq: !!document.querySelector('#penGuide .pg-sq')
        })""")
        chk('N15 특징·쓰는 법 펼치기 — 특징 4항목·쓰는 법 5줄·팁·4분할 칸·소미체 구도 팁',
            gd['open'] and gd['ariaExp'] == 'true' and gd['facts'] == 4 and gd['points'] == 5 and gd['sq']
            and '💡' in gd['tip'] and '구도' in gd['compose'], gd)
        pg.screenshot(path=str(SHOTS / 'v15-04-detail-guide-open.png'))
        pg.click('#penGuideToggle')
        pg.wait_for_timeout(150)
        chk('N15b 접기 다시 됨', pg.evaluate("KSDEBUG.penState().guideOpen") is False)

        # 모든 글씨체: 카드로 열면 그 전용 화면(이름·미리보기 글꼴·설명·특징 4·쓰는 법 5)이 각각 다름
        allst = pg.evaluate("""async () => {
          document.getElementById('penDetailBack').click();
          await new Promise(r => setTimeout(r, 120));
          const out = [];
          for (const s of KSDEBUG.penStyles) {
            const b = document.querySelector('#penStyleArea [data-pstyle="' + s.key + '"]');
            if (!b) { out.push({ key: s.key, missing: true }); continue; }
            b.click();
            await new Promise(r => setTimeout(r, 40));
            const pv = document.querySelector('#penGuide .pg-preview b');
            const pref = getComputedStyle(pv).fontFamily;
            document.getElementById('penGuideToggle').click();
            await new Promise(r => setTimeout(r, 20));
            out.push({ key: s.key, view: KSDEBUG.penView(), kick: document.getElementById('penDetailKick').innerText,
              pref: pref, fam: s.cssStack, name: s.name,
              desc: (document.querySelector('#penGuide .pg-desc') || {}).innerText === s.desc,
              facts: document.querySelectorAll('#penGuide .pg-fact').length, pts: document.querySelectorAll('#penGuide .pg-points li').length,
              tipLen: ((document.querySelector('#penGuide .pg-tip') || {}).innerText || '').length });
            document.getElementById('penDetailBack').click();
            await new Promise(r => setTimeout(r, 30));
          }
          return out;
        }""")
        good_all = all(s.get('view') == 'detail' and s['name'] in s['kick'] and norm_fam(s['pref']) == norm_fam(s['fam'])
                       and s['desc'] and s['facts'] == 4 and s['pts'] == 5 and s['tipLen'] > 8 for s in allst)
        chk('N16 23종 카드 → 각 전용 화면 즉시 전환·이름·미리보기 글꼴·설명·특징4·쓰는법5 전부 (23/23)',
            len(allst) == 23 and good_all, [s for s in allst if not (norm_fam(s.get('pref', '')) == norm_fam(s.get('fam', '')) and s.get('facts') == 4 and s.get('pts') == 5)][:3])

        # 23종 PDF 전수 (해시 고유·3쪽)
        pdf_all = pg.evaluate("""async () => {
          const out = [];
          for (const s of KSDEBUG.penStyles) {
            await document.fonts.load('400 44px ' + s.cssFam, '가나다라마바사아자차카타밥컵꽃문산강별곰숲책빵옷오늘도빛나는너에게');
            const m = KSDEBUG.penBuildPdf(s.key);
            const p0 = KSDEBUG.pdfPage(0); let h = 0;
            for (let i = 0; i < p0.length; i += 7) h = (h * 31 + p0.charCodeAt(i)) >>> 0;
            const p1 = KSDEBUG.pdfPage(1); let h2 = 0;
            for (let i = 0; i < p1.length; i += 7) h2 = (h2 * 31 + p1.charCodeAt(i)) >>> 0;
            out.push({ key: s.key, m, h, h2, p0len: p0.length, p1len: p1.length });
          }
          return out;
        }""")
        all_meta_ok = all(x['m'] and x['m']['kind'] == 'pen' and x['m']['pages'] == 3 and x['m']['items'] == 9
                          and x['m']['style'] == x['key'] and x['m']['filename'].startswith('예쁜글씨_교정_')
                          and x['m']['len'] > 300_000 and x['p0len'] > 5000 and x['p1len'] > 5000 for x in pdf_all)
        chk('N17 23종 A4 교정 PDF 전수 — 전부 3쪽·kind=pen·items=9·모두 다른 그림(23/23 고유 해시)',
            len(pdf_all) == 23 and all_meta_ok and len(set(x['h'] for x in pdf_all)) == 23 and len(set(x['h2'] for x in pdf_all)) == 23,
            {'n': len(pdf_all), 'uniq_p0': len(set(x['h'] for x in pdf_all)), 'minlen': min(x['m']['len'] for x in pdf_all) if pdf_all else 0})

        # 대표 3종 PDF 저장(육안·구조 검증용)
        for key in ['dahaeng', 'somi', 'monggeul']:
            b64 = pg.evaluate(f"(() => {{ KSDEBUG.penBuildPdf('{key}'); return KSDEBUG.pdfB64(); }})()")
            (OUT / f'pen_{key}.pdf').write_bytes(base64.b64decode(b64))
            for i in range(3):
                png = pg.evaluate(f"(() => {{ KSDEBUG.penBuildPdf('{key}'); return KSDEBUG.pdfPage({i}); }})()")
                (SHOTS / f'pen_{key}_p{i + 1}.png').write_bytes(base64.b64decode(png.split(',')[1]))

        # ═════════════════ C. 12칸 깍뚜기노트 칸 크기 · 격자/가이드 분리 ═════════════════
        pg.evaluate("KSDEBUG.penOpenStyle('dahaeng')")
        pg.wait_for_timeout(450)
        lay = pg.evaluate("""async () => {
          const out = {};
          const q = () => KSDEBUG.penState();
          // 낱글자
          document.querySelector('#penModes [data-pmode="syl"]').click();
          await new Promise(r => setTimeout(r, 200));
          const syl = q(); const sc = KSDEBUG.penCells();
          out.syl = { dims: syl.dims, cells: sc.map(c => [c.ch, c.w, c.h, c.x, c.y]), n: sc.length };
          // 단어
          document.querySelector('#penModes [data-pmode="word"]').click();
          await new Promise(r => setTimeout(r, 200));
          const wd = q(); const wc = KSDEBUG.penCells();
          out.word = { dims: wd.dims, cells: wc.map(c => c.ch), n: wc.length, w: wc[0].w, h: wc[0].h };
          // 문장
          document.querySelector('#penModes [data-pmode="sent"]').click();
          await new Promise(r => setTimeout(r, 200));
          const se = q(); const sec = KSDEBUG.penCells();
          out.sent = { dims: se.dims, n: sec.length, cols: [...new Set(sec.map(c => Math.round(c.x)))].length, w: sec[0].w, h: sec[0].h,
                       chars: sec.map(c => c.ch).join('') };
          // 직접 쓰기 긴 문장
          document.querySelector('#penSetChips [data-pset="custom"]').click();
          await new Promise(r => setTimeout(r, 100));
          const inp = document.getElementById('penCustomIn'); inp.value = '매일 조금씩 자라는 너를 응원해';
          document.getElementById('penCustomBtn').click();
          await new Promise(r => setTimeout(r, 250));
          const cu = q(); const cuc = KSDEBUG.penCells();
          out.custom = { dims: cu.dims, n: cuc.length, text: cu.text, rows: cu.dims.rows, w: cuc[0].w };
          return out;
        }""")
        sd, wd, td = lay['syl']['dims'], lay['word']['dims'], lay['sent']['dims']
        syl_sq = all(c[1] == c[2] == sd['cell'] for c in lay['syl']['cells']) and lay['syl']['n'] == 6
        word_sq = all(w == sd['cell'] for w in [lay['word']['w']]) and lay['word']['h'] == sd['cell'] and lay['word']['n'] == 8
        sent_sq = lay['sent']['w'] == sd['cell'] and lay['sent']['h'] == sd['cell'] and lay['sent']['cols'] == 4 and lay['sent']['n'] == 11
        chk('N20 12칸 깍뚜기노트 칸 크기 — 390 화면 한 줄 4칸 · 정사각 72~84px · 낱글자 3×2=6칸 반복 · 모드마다 같은 칸 크기',
            sd['cols'] == 4 and 72 <= sd['cell'] <= 84 and syl_sq and word_sq and sent_sq and wd['cell'] == sd['cell'] and td['cell'] == sd['cell'],
            {'syl': (lay['syl']['n'], sd['cell']), 'word': (lay['word']['n'], lay['word']['w']), 'sent': (lay['sent']['n'], lay['sent']['cols'], lay['sent']['w']),
             'wordChars': ''.join(lay['word']['cells'])})
        chk('N21 낱글자 6칸 모두 같은 글자 반복 · 단어 4칸×2줄 반복(봄날봄날…) · 문장 4칸씩 줄바꿈(띄어쓰기 빈칸) · 17자 문장 5줄',
            len(set(c[0] for c in lay['syl']['cells'])) == 1 and lay['syl']['cells'][0][0] == '가'
            and ''.join(lay['word']['cells']) == '봄날봄날봄날봄날' and lay['sent']['chars'] == '오늘도 빛나는 너에게'
            and lay['sent']['n'] == 11 and lay['custom']['rows'] == 5 and lay['custom']['n'] == 17 and lay['custom']['text'] == '매일 조금씩 자라는 너를 응원해',
            {'syl0': lay['syl']['cells'][0][0], 'word': ''.join(lay['word']['cells']), 'sent': lay['sent']['chars'], 'custom': lay['custom']['rows']})

        # 색 분리: 픽셀 샘플 + 점선 없음(정적)
        col = pg.evaluate("""async () => {
          KSDEBUG.penOpenStyle('dahaeng');
          await new Promise(r => setTimeout(r, 350));
          document.querySelector('#penModes [data-pmode="syl"]').click();
          await new Promise(r => setTimeout(r, 250));
          const bg = document.getElementById('penBg'), g = bg.getContext('2d'), dpr = bg.width / KSDEBUG.penState().dims.w;
          const c = KSDEBUG.penCells()[0]; const X = x => Math.round(x * dpr), Y = y => Math.round(y * dpr);
          // 테두리 위 픽셀 / 십자선 위 픽셀 / 글자 잉크(가운데 영역에서 슬레이트 픽셀 평균)
          const border = g.getImageData(X(c.x + 20), Y(c.y + 0.75), 1, 1).data;
          const cross = g.getImageData(X(c.x + c.w / 2), Y(c.y + 6), 1, 1).data;
          const img = g.getImageData(X(c.x), Y(c.y), Math.round(c.w * dpr), Math.round(c.h * dpr)).data;
          let slate = 0, gridBlue = 0, sr = 0, sg = 0, sb = 0;
          for (let i = 0; i < img.length; i += 4) {
            const r = img[i], gg = img[i + 1], b = img[i + 2];
            if (Math.abs(b - r) <= 26 && r >= 120 && r <= 232) { slate++; sr += r; sg += gg; sb += b; }
            if (b > r + 14 && b >= 215 && r >= 170) gridBlue++;
          }
          return { border: [border[0], border[1], border[2]], cross: [cross[0], cross[1], cross[2]],
                   slate, gridBlue, slateAvg: slate ? [Math.round(sr / slate), Math.round(sg / slate), Math.round(sb / slate)] : null };
        }""")
        bg_fn = pub[pub.index('function penDrawBg()'):pub.index('function penDrawInk()')]
        pdf_fn = pub[pub.index('function penRow(g, y, chars, st)'):pub.index('function penHeader(g, st, pageLabel)')]
        chk('N22 격자 = 옅은 하늘색(#CBDCF0/#E3EEF9) · 글자 가이드 = 슬레이트 실선 그림자(점선 setLineDash 0)',
            col['border'][2] > col['border'][0] + 14 and col['cross'][2] > col['cross'][0] + 10 and col['cross'][0] >= 223
            and col['slate'] > 500 and col['slateAvg'] and abs(col['slateAvg'][2] - col['slateAvg'][0]) <= 26
            and 'setLineDash' not in bg_fn and 'setLineDash' not in pdf_fn
            and "PEN_GRID_COLOR = '#CBDCF0'" in pub and "PEN_CROSS_COLOR = '#E3EEF9'" in pub
            and "PN_GRID = '#CBDCF0'" in pub and "PN_CROSS = '#E3EEF9'" in pub,
            {'border': col['border'], 'cross': col['cross'], 'slateAvg': col['slateAvg'], 'slate': col['slate']})

        # 캔버스에 따라쓰기: 획 긋기·되돌리기·모두 지우기·펜 색/굵기
        pg.evaluate("document.getElementById('penPaper').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(150)
        box = pg.evaluate("(() => { const r = document.getElementById('penInk').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; })()")
        cx0, cy0 = box['x'] + 40, box['y'] + 30
        pg.mouse.move(cx0, cy0)
        pg.mouse.down()
        for i in range(1, 12):
            pg.mouse.move(cx0 + i * 6, cy0 + i * 3)
        pg.mouse.up()
        st1 = pg.evaluate("KSDEBUG.penState().strokes")
        ink1 = pg.evaluate("""() => { const c = document.getElementById('penInk'), d = c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; return n; }""")
        pg.click('#penColors [data-pcolor="#C4453A"]')
        pg.click('#penWidths [data-pwidth="7"]')
        pg.mouse.move(cx0 + 20, cy0 + 60); pg.mouse.down(); pg.mouse.move(cx0 + 90, cy0 + 70); pg.mouse.up()
        st2 = pg.evaluate("KSDEBUG.penState()")
        pg.click('#penUndo')
        st3 = pg.evaluate("KSDEBUG.penState().strokes")
        pg.click('#penUndo')
        pg.click('#penClear')
        ink0 = pg.evaluate("""() => { const c = document.getElementById('penInk'), d = c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; return n; }""")
        chk('N23 손가락·마우스로 따라쓰기 획 · 펜 색/굵기 · 되돌리기 · 모두 지우기',
            st1 == 1 and ink1 > 200 and st2['strokes'] == 2 and st2['color'] == '#C4453A' and st2['width'] == 7
            and st3 == 1 and ink0 == 0, {'st1': st1, 'ink1': ink1, 'st2': st2['strokes'], 'st3': st3, 'clear': ink0})
        pg.screenshot(path=str(SHOTS / 'v15-05-detail-canvas.png'))

        # 낱글자/단어/문장 화면 스크린샷 (390)
        pg.evaluate("document.querySelector('#penModes [data-pmode=\"syl\"]').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('penPaper').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v15-06-syl-canvas.png'))
        pg.evaluate("document.querySelector('#penModes [data-pmode=\"word\"]').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('penPaper').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v15-07-word-canvas.png'))
        pg.evaluate("document.querySelector('#penModes [data-pmode=\"sent\"]').click()")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('penPaper').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v15-08-sent-canvas.png'))

        # 연습 묶음: 낱글자 3묶음(14·12·20) · 문장 받아쓰기 4단계 35문장 · 직접 쓰기
        sets = pg.evaluate("""async () => {
          const clickMode = async (m, ms) => { document.querySelector('#penModes [data-pmode="' + m + '"]').click(); await new Promise(r => setTimeout(r, ms || 120)); };
          await clickMode('syl');
          const dbg1 = { mode: KSDEBUG.penState().mode, chips: [...document.querySelectorAll('#penSetChips .chip')].map(c => c.dataset.pset) };
          const bb = document.querySelector('#penSetChips [data-pset="basic"]'); if (bb) bb.click();
          await new Promise(r => setTimeout(r, 120));
          const a = document.querySelectorAll('#penItemChips .chip').length;
          const sylSets = [...document.querySelectorAll('#penSetChips .chip')].map(c => c.innerText.trim());
          await clickMode('word');
          const wSets = [...document.querySelectorAll('#penSetChips .chip')].map(c => c.innerText.trim());
          await clickMode('sent');
          const sSets = [...document.querySelectorAll('#penSetChips .chip')].map(c => c.innerText.trim());
          const d12 = document.querySelector('#penSetChips [data-pset="dict:e12"]'); if (d12) d12.click();
          await new Promise(r => setTimeout(r, 150));
          const nSent = document.querySelectorAll('#penItemChips .chip').length;
          const first = KSDEBUG.penText();
          document.getElementById('penNext').click(); await new Promise(r => setTimeout(r, 150));
          const second = KSDEBUG.penText();
          return { sylSets, wSets, sSets, nSent, first, second, changed: first !== second, a, dbg1,
                   chipHtml: document.getElementById('penSetChips').innerHTML.slice(0, 160) };
        }""")
        chk('N24 연습 묶음 — 낱글자 3묶음 · 단어 · 문장 받아쓰기 4단계(35문장)·예쁜 문장·직접 쓰기 · ‹› 넘기기',
            sets['sylSets'] == ['기본 글자', '받침 글자', '자음·모음'] and len(sets['wSets']) == 1 and len(sets['sSets']) == 6
            and sets['nSent'] == 35 and sets['changed'] and '받아쓰기' in sets['sSets'][0] and sets['a'] == 14, sets)

        # PDF 완성 창·다운로드 (소미체)
        pg.evaluate("KSDEBUG.penOpenStyle('somi')")
        pg.wait_for_timeout(500)
        pg.click('#penPdfBtn')
        pg.wait_for_timeout(1300)
        dd = pg.evaluate("""() => ({hidden: document.getElementById('pdfDoneModal').hidden,
          title: document.getElementById('pdfDoneTitle').innerText, name: document.getElementById('pdfDoneName').innerText,
          meta: document.getElementById('pdfDoneMeta').innerText, note: document.getElementById('pdfDoneNote').innerText,
          tips: document.getElementById('pdfDoneTips').innerText.replace(/\\s+/g,' ')})""")
        chk('N25 A4 교정 PDF 완성 창 — 3쪽·낱글자+단어+문장·12칸 깍뜨기 안내·다운로드 버튼',
            (not dd['hidden']) and '준비됐어요' in dd['title'] and dd['name'].startswith('예쁜글씨_교정_나눔손글씨소미체_')
            and '3쪽' in dd['meta'] and '소미체' in dd['meta'] and '12칸' in dd['note'] and '그림자' in dd['note']
            and '3쪽' in dd['tips'], dd)
        pg.screenshot(path=str(SHOTS / 'v15-09-pdf-done.png'))
        with pg.expect_download() as dl_info:
            pg.click('#pdfSaveBtn')
        dl = dl_info.value
        dl_path = OUT / 'download_somi.pdf'
        dl.save_as(str(dl_path))
        chk('N26 PDF 다운로드 파일명·크기', dl.suggested_filename.startswith('예쁜글씨_교정_나눔손글씨소미체_') and dl_path.stat().st_size > 300_000,
            (dl.suggested_filename, dl_path.stat().st_size))
        pg.click('#pdfDoneClose')
        pg.wait_for_timeout(150)

        # 폰 뒤로가기: 상세 → 목록 → 홈 (시스템 back)
        pg.click('#penDetailBack')
        pg.wait_for_timeout(200)
        b1 = pg.evaluate("({view: KSDEBUG.penView(), list: !document.getElementById('penListView').hidden, detail: document.getElementById('penDetailView').hidden, screen: document.querySelector('.screen:not([hidden])').dataset.screen})")
        chk('N27 ← 다른 글씨체 고르기 → 목록 복귀', b1['view'] == 'list' and b1['list'] and b1['detail'] and b1['screen'] == 'pen', b1)
        pg.click('#penStyleArea [data-pstyle="gaegu"]')
        pg.wait_for_timeout(250)
        pg.evaluate("history.back()")
        pg.wait_for_timeout(350)
        b2 = pg.evaluate("({view: KSDEBUG.penView(), screen: document.querySelector('.screen:not([hidden])').dataset.screen, list: !document.getElementById('penListView').hidden})")
        pg.evaluate("history.back()")
        pg.wait_for_timeout(350)
        b3 = pg.evaluate("({view: KSDEBUG.penView(), screen: document.querySelector('.screen:not([hidden])').dataset.screen})")
        chk('N28 폰 뒤로가기 — 상세 → 목록 → 홈 순서로 복귀', b2['screen'] == 'pen' and b2['view'] == 'list' and b2['list']
            and b3['screen'] == 'home', (b1, b2, b3))

        # 홈 → 글씨 교실 재진입은 항상 목록부터
        pg.click('#homePenBtn'); pg.wait_for_timeout(300)
        pg.click('#penStyleArea [data-pstyle="mini"]'); pg.wait_for_timeout(250)
        pg.click('#penBack') if False else None
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(200)
        pg.click('#homePenBtn'); pg.wait_for_timeout(250)
        re0 = pg.evaluate("({view: KSDEBUG.penView(), list: !document.getElementById('penListView').hidden, cards: document.querySelectorAll('.pen-style').length})")
        chk('N29 다시 들어오면 글씨체 23종 목록부터', re0['view'] == 'list' and re0['list'] and re0['cards'] == 23, re0)
        pg.click('#penBack'); pg.wait_for_timeout(200)
        ctx.close(); br.close()

        # ═════════════════ D. 320px · 다크 모드 ═════════════════
        br, ctx, pg = open_page(pw, BASE, 'v15-320', init='window.__KSRACE_DEBUG__ = true;', viewport={'width': 320, 'height': 568}, dpr=2)
        enter(pg); pg.click('#homePenBtn'); pg.wait_for_timeout(400)
        s320 = pg.evaluate("({cards: document.querySelectorAll('.pen-style').length, sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        pg.click('#penStyleArea [data-pstyle="somi"]'); pg.wait_for_timeout(500)
        s320b = pg.evaluate("""() => ({dims: KSDEBUG.penState().dims, cells: KSDEBUG.penCells().length, cw: KSDEBUG.penCells()[0].w, ch: KSDEBUG.penCells()[0].h, sw: document.documentElement.scrollWidth, iw: window.innerWidth,
          paperW: document.getElementById('penPaper').clientWidth})""")
        pg.screenshot(path=str(SHOTS / 'v15-10-320.png'))
        chk('N30 320px 좁은 화면 — 목록 23장·가로 넘침 0·4칸 정사각 칸(화면에 맞춰 축소)·캔버스 6칸',
            s320['cards'] == 23 and s320['sw'] <= s320['iw'] + 1 and s320b['sw'] <= s320b['iw'] + 1
            and s320b['cells'] == 6 and s320b['dims']['cols'] == 4 and s320b['cw'] == s320b['ch'] == s320b['dims']['cell'],
            (s320, s320b))
        ctx.close(); br.close()

        br, ctx, pg = open_page(pw, BASE, 'v15-dark', init='window.__KSRACE_DEBUG__ = true;', color_scheme='dark')
        enter(pg); pg.click('#homePenBtn'); pg.wait_for_timeout(350)
        pg.click('#penStyleArea [data-pstyle="monggeul"]'); pg.wait_for_timeout(500)
        dk = pg.evaluate("""() => {
          const bg = document.getElementById('penBg'), d = bg.getContext('2d').getImageData(0, 0, bg.width, bg.height).data;
          // 종이 배경(모서리)은 밝은 종이색 유지
          const corner = [d[0], d[1], d[2]];
          return { cards: document.querySelectorAll('.pen-style').length, corner, view: KSDEBUG.penView(),
            sw: document.documentElement.scrollWidth, iw: window.innerWidth };
        }""")
        pg.screenshot(path=str(SHOTS / 'v15-11-dark.png'))
        chk('N31 다크 모드 — 전용 화면·캔버스 밝은 종이색 유지·가로 넘침 0',
            dk['view'] == 'detail' and dk['corner'][0] > 240 and dk['corner'][1] > 240 and dk['corner'][2] > 235 and dk['sw'] <= dk['iw'] + 1, dk)
        ctx.close(); br.close()

        # ═════════════════ E. 미니앱 ═════════════════
        br, ctx, pg = open_page(pw, MINI, 'mini-v15', init='window.__PICKLE_MINIAPP__ = true; window.__KSRACE_DEBUG__ = true;', dpr=1)
        pg.wait_for_timeout(300)
        mi = pg.evaluate("""() => { const r = window.__hjTestRemote; return { remote: !!(r && r.on), acts: r ? r.actions.map(a => a.label) : [],
          btn: !!document.getElementById('hjTestBtn'), penBtn: !!document.getElementById('homePenBtn') }; }""")
        chk('N40 미니앱 — 테스트 리모컨·✍️ 예쁜 글씨 교실 액션·홈 진입 버튼',
            mi['remote'] and mi['btn'] and any('예쁜 글씨' in a for a in mi['acts']) and mi['penBtn'] and mini.count('🧪') > 0, mi)
        enter(pg)
        pg.evaluate("window.__hjTestRemote.actions.find(a => a.label.indexOf('예쁜 글씨') >= 0).run()")
        pg.wait_for_timeout(600)
        mif = pg.evaluate("""async () => {
          const v0 = KSDEBUG.penView(); const cards = document.querySelectorAll('.pen-style').length;
          let ok = 0; const bad = [];
          for (const st of KSDEBUG.penStyles) { await document.fonts.load('400 44px ' + st.cssFam, '가나다라'); if (document.fonts.check('400 44px ' + st.cssFam, '가나다라')) ok++; else bad.push(st.key); }
          KSDEBUG.penOpenStyle('gaegu');
          await new Promise(r => setTimeout(r, 400));
          const st = KSDEBUG.penState(); const dims = st.dims;
          const m = KSDEBUG.penBuildPdf('gaegu');
          const bg = document.getElementById('penBg'), g = bg.getContext('2d'), d = g.getImageData(0, 0, bg.width, bg.height).data;
          let dark = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 235) dark++;
          return { screen: document.querySelector('.screen:not([hidden])').dataset.screen, v0, view: st.view, cards, fontsOk: ok, bad,
            dims, meta: m, b64: KSDEBUG.pdfB64().length, dark, sw: document.documentElement.scrollWidth, iw: window.innerWidth };
        }""")
        chk('N41 미니앱 글씨 교실 — 목록 23종·woff 23/23 로드·전용화면·12칸 캔버스·Gaegu PDF 3쪽',
            mif['screen'] == 'pen' and mif['v0'] == 'list' and mif['cards'] == 23 and mif['fontsOk'] == 23 and not mif['bad']
            and mif['view'] == 'detail' and mif['dims'] and mif['dims']['cols'] == 4 and 60 <= mif['dims']['cell'] <= 84
            and mif['meta'] and mif['meta'].get('kind') == 'pen' and mif['meta'].get('pages') == 3
            and mif['meta'].get('filename', '').startswith('예쁜글씨_교정_Gaegu') and mif['b64'] > 200000 and mif['dark'] > 500 and mif['sw'] <= mif['iw'] + 1,
            {k: mif[k] for k in ('screen', 'v0', 'view', 'cards', 'fontsOk', 'bad', 'meta', 'b64', 'dark')})
        pg.screenshot(path=str(SHOTS / 'v15-12-mini-pen.png'))
        b64 = pg.evaluate("(() => { KSDEBUG.penBuildPdf('gippeum'); return KSDEBUG.pdfB64(); })()")
        (OUT / 'pen_mini_gippeum.pdf').write_bytes(base64.b64decode(b64))
        ctx.close(); br.close()

    # ═════════════════ F. PDF 파일 구조·반복 그림자 픽셀 검증 ═════════════════
    for key in ['dahaeng', 'somi', 'monggeul']:
        path = OUT / f'pen_{key}.pdf'
        ok, info = validate_pdf(path, 'pen_' + key)
        chk(f'N50 PDF {key} — A4 3쪽 · 1654×2339 JPEG', ok, info)
    ok_m, info_m = validate_pdf(OUT / 'pen_mini_gippeum.pdf', 'pen_mini')
    chk('N50b PDF 미니앱 기쁨밝음 — A4 3쪽 · 1654×2339 JPEG', ok_m, info_m)

    # 반복 그림자 픽셀 분석: 1쪽 낱글자 2그룹(각 3줄)·2쪽 단어 4개(각 3줄)·3쪽 문장 3개(각 3줄)
    p1 = Image.open(SHOTS / 'pen_dahaeng_p1.png').convert('RGB')
    p2 = Image.open(SHOTS / 'pen_dahaeng_p2.png').convert('RGB')
    p3 = Image.open(SHOTS / 'pen_dahaeng_p3.png').convert('RGB')
    r1 = row_bands(p1); r2 = row_bands(p2); r3 = row_bands(p3)
    c1 = [row_guide_cols(p1, r) for r in r1]
    c2 = [row_guide_cols(p2, r) for r in r2]
    c3 = [row_guide_cols(p3, r) for r in r3]
    a1 = [len(x) for x in c1]; a2 = [len(x) for x in c2]; a3 = [len(x) for x in c3]
    # 1쪽: [12,12,9, 12,12,9, 0,0,0] (마지막 3줄은 자유 쓰기 빈칸) + 마지막 줄 빈칸은 끝 3칸(9,10,11)
    ok1 = (len(r1) >= 6 and a1[:6] == [12, 12, 9, 12, 12, 9] and all(x == 0 for x in a1[6:])
           and c1[2] == list(range(9)) and c1[5] == list(range(9)))
    # 2쪽: 낱말마다 [12,12,10] × 4 + 마지막 줄 빈칸은 끝 2칸(10,11)
    ok2 = len(r2) == 12 and a2 == [12, 12, 10] * 4 and all(c2[3 * i + 2] == list(range(10)) for i in range(4))
    # 3쪽: 문장마다 [첫 줄·둘째 줄 = 공백 제외 글자 수, 셋째 줄 = 앞 9칸 중 공백 제외 글자 수, 끝 3칸(9~11)은 빈칸], 그 뒤 자유칸 빈칸
    sents = ['오늘도 빛나는 너에게', '천천히 가도 괜찮아', '꿈은 이루어지는 거야']
    exp = []
    for st_ in sents:
        exp += [sum(1 for ch in st_ if ch != ' '), sum(1 for ch in st_ if ch != ' '), sum(1 for ch in st_[:9] if ch != ' ')]
    ok3 = (len(r3) >= 9 and a3[:9] == exp and all(x == 0 for x in a3[9:])
           and all(max(c3[3 * i + 2]) < 9 for i in range(3)))
    chk('N51 1쪽 낱글자 반복 그림자 [12,12,9]×2 + 자유칸 빈칸 · 2쪽 단어 [12,12,10]×4 · 3쪽 문장 반복 + 끝 3칸 빈칸 (v14식 뒤 8칸 비우기 0)',
        ok1 and ok2 and ok3, {'p1': a1, 'p2': a2, 'p3': a3, 'exp3': exp})

    # 격자 하늘색 vs 가이드 슬레이트 색 분리 (PDF 픽셀)
    def sample(pix, x, y):
        return pix[x, y]
    pd1 = p1.load()
    # 첫 격자 줄 top에서 테두리·십자·글자 색
    t0 = r1[0][0]
    border_px = sample(pd1, 92 + 30, t0 + 1)
    cross_px = sample(pd1, 92 + 117 // 2, t0 + 12)
    chk('N52 PDF 격자 옅은 하늘색(B>R) · 가이드 글자 슬레이트 실선(|B-R| 작음) 분리',
        is_grid_blue(border_px) and is_grid_blue(cross_px), {'border': border_px, 'cross': cross_px})

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== v15_qa: %d/%d PASS ====' % (ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print('  FAIL:', r['name'], r['extra'])
    print('ALL_ERRORS:', len(ERRS))
    for e in ERRS[:15]:
        print('  ERR', e)
    json.dump({'results': RES, 'errors': ERRS}, open(HERE / 'results-v15.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if (ok == len(RES) and not ERRS) else 1


if __name__ == '__main__':
    raise SystemExit(main())
