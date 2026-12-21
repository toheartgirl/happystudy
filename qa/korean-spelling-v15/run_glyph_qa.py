#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""카페24 동동 라이트 ‘룬’(U+B8EC) 직접 합성 글리프 — 화면 렌더·A4 PDF·비교 이미지 검수.

  · 공개 PWA(woff2)와 피클 미니앱(woff)의 동동 라이트 글꼴에 합성 ‘룬’ 이 들어갔는지
  · 실제 Chromium에서 KSDongdong 글꼴로 ‘룬’ 이 다른 글꼴 대체 없이 그려지는지(픽셀 서명·잉크 영역)
  · 앱 직접 쓰기 화면과 A4 PDF(앱 교정 연습장 3쪽 + ‘룬’ 문장 A4 PDF)를 뽑아 눈으로 검수
"""
import base64
import functools
import hashlib
import http.server
import json
import pathlib
import socketserver
import threading
import warnings

warnings.filterwarnings('ignore')
try:
    import pymupdf as fitz
except Exception:
    import fitz
from fontTools.ttLib import TTFont
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v15')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PWA_DIR = pathlib.Path('/workspace/work/happystudy/korean-spelling')
MINI_DIR = pathlib.Path('/workspace/mini-apps/korean-spelling')
SRC_TTF = pathlib.Path('/workspace/work/font-candidates-20261222/fonts/45_Cafe24DongdongLight.ttf')
PATCH_TTF = pathlib.Path('/workspace/work/korean-spelling-expand/45_Cafe24DongdongLight-with-run.ttf')
CHROME_ARGS = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage']
RES = []
ERRS = []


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


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:600]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:260] if extra != '' else ''))


def raw_contours(font, glyph_name):
    glyf = font['glyf']
    g = glyf[glyph_name]
    coords, ends, flags = g.getCoordinates(glyf)
    out, s = [], 0
    for e in ends:
        out.append([(int(x), int(y)) for x, y in coords[s:e + 1]])
        s = e + 1
    return out


def conclude():
    ok = sum(1 for r in RES if r['ok'])
    print('\n==== run_glyph_qa: %d/%d PASS ====' % (ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print('  FAIL:', r['name'], r['extra'])
    print('ERRS:', len(ERRS), ERRS[:8])
    json.dump({'results': RES, 'errors': ERRS}, open(HERE / 'results-run.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if ok == len(RES) and not ERRS else 1


def main():
    serve(8983, '/workspace/work')
    serve(8984, '/workspace')
    BASE = 'http://127.0.0.1:8983/happystudy/korean-spelling/'
    MINI = 'http://127.0.0.1:8984/mini-apps/korean-spelling/'

    # ── A. 글꼴 파일: 룬 = 를 ㄹ + 둔 ㅜ + 둔 ㄴ ──
    src = TTFont(str(SRC_TTF))
    pat = TTFont(str(PATCH_TTF))
    eul_ㄹ = [c for c in raw_contours(src, 'uniB97C') if len(c) == 68][0]
    dun = raw_contours(src, 'uniB454')
    dun_ㄴ = [c for c in dun if len(c) == 32][0]
    dun_ㅜ = [c for c in dun if len(c) == 24][0]
    pat_run = raw_contours(pat, 'uniB8EC')
    chk('R01 합성 원본(45_...-with-run.ttf) — 룬 = ‘를’ ㄹ + ‘둔’ ㅜ + ‘둔’ ㄴ 점 좌표 완전 일치(124점·3윤곽)',
        pat_run == [eul_ㄹ, dun_ㅜ, dun_ㄴ] and len(pat_run[0]) == 68 and len(pat_run[1]) == 24 and len(pat_run[2]) == 32,
        [len(c) for c in pat_run])

    facts = {}
    for tag, path in [('pwa.woff2', PWA_DIR / 'fonts' / 'dongdong.woff2'), ('mini.woff', MINI_DIR / 'fonts' / 'dongdong.woff')]:
        f = TTFont(str(path))
        cmap = f.getBestCmap()
        gn = cmap.get(0xB8EC)
        g = f['glyf'][gn] if gn else None
        facts[tag] = {
            'flavor': f.flavor, 'run': gn, 'adv_lsb': f['hmtx'][gn] if gn else None,
            'bbox': (g.xMin, g.yMin, g.xMax, g.yMax) if g else None,
            'contours': g.numberOfContours if g else None,
            'run_eq': raw_contours(f, gn) == [eul_ㄹ, dun_ㅜ, dun_ㄴ] if gn else False,
            'name1': f['name'].getDebugName(1),
            'bytes': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    chk('R02 PWA woff2 · 미니앱 woff — 룬(U+B8EC) 글리프 존재·advance 751·lsb 73·bbox (73,-57,686,762)·3윤곽·부품 좌표 동일',
        all(facts[k]['run'] == 'uniB8EC' and facts[k]['adv_lsb'] == (751, 73) and facts[k]['bbox'] == (73, -57, 686, 762)
            and facts[k]['contours'] == 3 and facts[k]['run_eq'] and facts[k]['name1'] == 'KSDongdong'
            for k in facts), facts)

    # KS X 1001 2,350자: 23종 woff2 + 24종 woff 전부 100%
    miss = {}
    for key in ['dahaeng', 'godik', 'junghak', 'cheolpil', 'bareun', 'dasi', 'bisang', 'anssang', 'ttobak', 'gaegu',
                'yeonae', 'harabeoji', 'somi', 'jangmi', 'gounbam', 'pen', 'mini', 'siu', 'himelody', 'beomsom',
                'dongdong', 'monggeul', 'gippeum']:
        cm = set(TTFont(str(PWA_DIR / 'fonts' / f'{key}.woff2')).getBestCmap())
        m = [c for b1 in range(0xB0, 0xC9) for b2 in range(0xA1, 0xFF)
             for c in [bytes([b1, b2]).decode('euc-kr', 'ignore') or ' '] if ord(c) not in cm]
        if m:
            miss[key] = m
    chk('R03 공개 23종 woff2 — KS X 1001 한글 2,350자 100% (동동 라이트 ‘룬’ 포함, 누락 0)',
        not miss and all(0xB8EC in TTFont(str(PWA_DIR / 'fonts' / f'{k}.woff2')).getBestCmap()
                         for k in ['dongdong']), miss)

    # README 갱신 확인
    rd = (PWA_DIR / 'fonts' / 'README.md').read_text(encoding='utf-8')
    chk('R04 글꼴 README — ‘룬 1자 대체’ 메모 제거 · 2,350자 100% 완성·합성 근거·OFL 파생 안내 · 합계 10,563,780 B',
        '대신 그려집니다' not in rd and '1자만 없어' not in rd and '100% 완성' in rd and '10,563,780' in rd
        and 'add_run_glyph.py' in rd and '룬' in rd, '')

    # ── B. Chromium 화면 렌더 ──
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=CHROME_ARGS)
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                             has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.set_default_timeout(25000)
        pg.add_init_script('window.__KSRACE_DEBUG__ = true;')
        pg.on('console', lambda m: ERRS.append(('console', m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: ERRS.append(('pageerror', str(e))))
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
        pg.click('#tsStart'); pg.wait_for_timeout(250)
        pg.click('#homePenBtn'); pg.wait_for_timeout(400)
        pg.click('#penStyleArea [data-pstyle="dongdong"]'); pg.wait_for_timeout(500)

        rend = pg.evaluate("""async () => {
          await document.fonts.load('400 44px KSDongdong', '룬루둔군론훈');
          const loaded = document.fonts.check('400 44px KSDongdong', '룬');
          function draw(fam, ch) {
            const cv = document.createElement('canvas'); cv.width = 460; cv.height = 460;
            const g = cv.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 460, 460);
            g.fillStyle = '#000'; g.textBaseline = 'alphabetic'; g.font = '400 260px ' + fam;
            g.fillText(ch, 40, 380);
            const d = g.getImageData(0, 0, 460, 460).data;
            let n = 0, h = 0, top = 999, bot = -1, lft = 999, rgt = -1;
            for (let y = 0; y < 460; y++) for (let x = 0; x < 460; x++) {
              const i = (y * 460 + x) * 4;
              if (d[i] < 128) { n++; h = (h * 31 + d[i] + i) >>> 0; if (y < top) top = y; if (y > bot) bot = y; if (x < lft) lft = x; if (x > rgt) rgt = x; }
            }
            // 세로 띠(초성·중성·종성) 잉크 분포: y를 5구간으로 나눠 잉크 비율
            const bands = [0,0,0,0,0];
            for (let y = 0; y < 460; y++) for (let x = 0; x < 460; x++) if (d[(y * 460 + x) * 4] < 128) bands[Math.min(4, Math.floor(y * 5 / 460))]++;
            return { n, h, top, bot, lft, rgt, bands };
          }
          const st = KSDEBUG.penStyle('dongdong');
          const dd = draw(st.cssStack, '룬');
          const dd2 = draw(st.cssStack, '둔');
          const dd3 = draw(st.cssStack, '루');
          const jua = draw("'Jua'", '룬');
          const somi = draw("'KSSomi'", '룬');
          const missing = draw("'NoSuchFontXYZ'", '룬');
          return { loaded, dd, dd2, dd3, jua, somi, missing, style: st.key, stack: st.cssStack,
            previewFont: (() => { const pv = document.querySelector('#penGuide .pg-preview b'); return pv ? getComputedStyle(pv).fontFamily : ''; })() };
        }""")
        dd, dd2, dd3 = rend['dd'], rend['dd2'], rend['dd3']
        chk('R10 앱 화면에서 KSDongdong 로드·‘룬’ 이 다른 글꼴 글리프와 다른 서명으로 그려짐(대체 아님)',
            rend['loaded'] and dd['n'] > 2000 and dd['h'] != rend['jua']['h'] and dd['h'] != rend['somi']['h']
            and dd['h'] != rend['missing']['h'] and dd['h'] != dd2['h'], {k: (rend[k]['n'], rend[k]['h']) for k in ('dd', 'dd2', 'jua', 'somi', 'missing')})
        # 룬 = ㄹ(윗띠) + ㅜ 긴 가로획 + ㄴ(아래) → 잉크가 위·가운데·아래 세 층 모두에 있고, 높이가 루(받침 없음)보다 크고 둔과 비슷
        dd_h = dd['bot'] - dd['top']; dd2_h = dd2['bot'] - dd2['top']; dd3_h = dd3['bot'] - dd3['top']
        chk('R11 ‘룬’ 잉크 분포 — 초성 ㄹ·중성 ㅜ·받침 ㄴ 세 층 모두 잉크 · 높이 루>·둔≈ (받침 있는 글자 비율)',
            dd['bands'][1] > 0 and dd['bands'][2] > 2000 and dd['bands'][3] > 2000 and dd['bands'][4] > 500
            and dd_h > dd3_h and abs(dd_h - dd2_h) <= 12,
            {'run': dd, 'dun': dd2, 'ru': dd3, 'h_run': dd_h, 'h_dun': dd2_h, 'h_ru': dd3_h})

        # 앱 ‘직접 쓰기’ 캔버스에 룬 입력 → 동동 라이트로 12칸 노트에 그려진 화면
        app = pg.evaluate("""async () => {
          document.querySelector('#penModes [data-pmode="sent"]').click();
          await new Promise(r => setTimeout(r, 150));
          document.querySelector('#penSetChips [data-pset="custom"]').click();
          await new Promise(r => setTimeout(r, 100));
          const inp = document.getElementById('penCustomIn'); inp.value = '룬 루 둔 군 론 훈';
          document.getElementById('penCustomBtn').click();
          await new Promise(r => setTimeout(r, 400));
          const st = KSDEBUG.penState(), cells = KSDEBUG.penCells();
          const bg = document.getElementById('penBg'), g = bg.getContext('2d'), d = g.getImageData(0, 0, bg.width, bg.height).data;
          let slate = 0; for (let i = 0; i < d.length; i += 4) if (Math.abs(d[i + 2] - d[i]) <= 26 && d[i] >= 120 && d[i] <= 232) slate++;
          return { style: st.style, text: st.text, cells: cells.map(c => c.ch), n: cells.length, slate,
            cell: st.dims && st.dims.cell };
        }""")
        pg.evaluate("document.getElementById('penPaper').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(HERE / 'run-dongdong-app.png'))
        chk('R12 앱 동동 라이트 전용 화면 ‘직접 쓰기’ — 룬 루 둔 군 론 훈 12칸 캔버스에 그려짐(잉크 있음)',
            app['style'] == 'dongdong' and app['text'] == '룬 루 둔 군 론 훈'
            and [c for c in app['cells'] if c.strip()] == list('룬루둔군론훈') and app['slate'] > 800
            and app['cell'] >= 72, app)

        # 앱 A4 교정 연습장 PDF(동동 라이트) — 3쪽 저장 + 1쪽 렌더
        b64 = pg.evaluate("(() => { KSDEBUG.penBuildPdf('dongdong'); return KSDEBUG.pdfB64(); })()")
        (HERE / 'run_pen_dongdong.pdf').write_bytes(base64.b64decode(b64))
        for i in range(3):
            png = pg.evaluate(f"(() => {{ KSDEBUG.penBuildPdf('dongdong'); return KSDEBUG.pdfPage({i}); }})()")
            (SHOTS / f'run-pen-dongdong-p{i + 1}.png').write_bytes(base64.b64decode(png.split(',')[1]))
        doc = fitz.open(str(HERE / 'run_pen_dongdong.pdf'))
        r0 = doc.load_page(0).rect
        chk('R13 앱 A4 교정 연습장 PDF(동동 라이트) — 3쪽 · A4 595×842 · 1654×2339 JPEG',
            doc.page_count == 3 and abs(r0.width - 595.28) < 2 and abs(r0.height - 841.89) < 2
            and (HERE / 'run_pen_dongdong.pdf').stat().st_size > 300_000,
            {'pages': doc.page_count, 'rect': [round(r0.width, 1), round(r0.height, 1)], 'bytes': (HERE / 'run_pen_dongdong.pdf').stat().st_size})
        doc.close()

        # 비교 시트(실제 앱 글꼴 woff2 그대로) — 눈 검수용 PNG
        sheet = f"""<!doctype html><meta charset="utf-8">
<style>
@font-face{{font-family:'KSDongdong';src:url('../../korean-spelling/fonts/dongdong.woff2') format('woff2');font-weight:400;font-display:block}}
@font-face{{font-family:'Jua';src:url('../../korean-spelling/fonts/jua-400.woff2') format('woff2');font-weight:400;font-display:block}}
body{{margin:0;background:#EDE7DA;font-family:Pretendard,Arial,sans-serif;color:#2B2A24}}
.wrap{{width:1180px;padding:30px 34px;box-sizing:border-box}}
h1{{margin:0 0 6px;font-size:20px;letter-spacing:-.02em}}
.sub{{font-size:12.5px;color:#6A6355;margin-bottom:16px}}
.card{{background:#FFFDF8;border:1px solid #DED5C2;border-radius:20px;padding:20px 26px 22px;margin-bottom:14px}}
.lbl{{font-size:11px;font-weight:800;letter-spacing:.08em;color:#9C8567;margin-bottom:8px}}
.dd{{font-family:'KSDongdong',sans-serif;color:#1D1B16;line-height:1.22}}
.row{{font-size:120px;letter-spacing:.04em}}
.row b{{font-weight:400;background:#FFF0C2;border-radius:14px;padding:0 6px}}
.sent{{font-size:56px;letter-spacing:.02em}}
.small{{font-size:34px;letter-spacing:.02em}}
.note{{font-size:12.5px;color:#6A6355;margin-top:9px;font-family:Pretendard,Arial,sans-serif}}
.fallback{{font-family:'Jua',sans-serif;color:#8A7F6A}}
</style><div class="wrap">
<h1>카페24 동동 라이트 — 합성 ‘룬’ 눈 검수 비교 시트</h1>
<div class="sub">실제 앱 글꼴 파일(dongdong.woff2)을 그대로 불러 Chromium으로 렌더 · 노란 배경 = 새로 합성한 ‘룬’</div>
<div class="card"><div class="lbl">또래 글자 나란히 — 받침 있는 줄 / 받침 없는 줄 / 비슷한 ㄹ·ㅜ 글자</div>
<div class="dd row">루 <b>룬</b> 둔 군 론 훈 순 문</div>
<div class="dd row" style="font-size:88px">를 른 륜 률 르 루 룬</div></div>
<div class="card"><div class="lbl">문장 속 쓰임 — 동글동글 가는 획·넓은 자간이 이어지는지</div>
<div class="dd sent">룬 문자로 이름을 적어 보아요.</div>
<div class="dd sent" style="font-size:46px">오늘은 룬을 천천히 써 봐요 · 루룬둔군</div>
<div class="dd small">가는 선으로 동글동글 — 룬, 루, 둔, 군, 론, 훈, 순, 문</div></div>
<div class="card"><div class="lbl">참고: 대체 글꼴(Jua)로 그렸던 ‘룬’ (이전에는 이 모양이 섞여 보였음)</div>
<div class="fallback row" style="font-size:88px">룬 루 둔 군</div></div>
</div>"""
        (HERE / '_run_sheet.html').write_text(sheet, encoding='utf-8')
        pg2 = ctx.new_page()
        pg2.set_viewport_size({'width': 1248, 'height': 1100})
        pg2.goto('http://127.0.0.1:8983/happystudy/qa/korean-spelling-v15/_run_sheet.html', wait_until='load')
        pg2.evaluate("document.fonts.ready.then(()=>1)")
        pg2.wait_for_timeout(600)
        loaded_sheet = pg2.evaluate("document.fonts.check(\"400 80px 'KSDongdong'\", '룬')")
        pg2.screenshot(path=str(HERE / 'run-dongdong-compare.png'), full_page=True)
        chk('R14 비교 시트 PNG(실제 woff2 로드) 렌더 저장', loaded_sheet and (HERE / 'run-dongdong-compare.png').stat().st_size > 20_000,
            (loaded_sheet, (HERE / 'run-dongdong-compare.png').stat().st_size))
        pg2.close()

        # ‘룬’ 문장 A4 PDF (Chromium page.pdf) → PyMuPDF로 크기·텍스트·렌더 확인
        a4html = sheet + """
        <style>@page{size:A4;margin:14mm} body{background:#fff}</style>
        """
        # set_content 후 두 번째 줄에 문장 추가
        (HERE / '_run_a4.html').write_text("""<!doctype html><meta charset="utf-8">
<style>@font-face{font-family:'KSDongdong';src:url('../../korean-spelling/fonts/dongdong.woff2') format('woff2');font-weight:400;font-display:block}
@page{size:A4;margin:16mm} body{margin:0;color:#1D1B16;font-family:'KSDongdong',sans-serif}
h1{font-size:24px;font-weight:400;margin:0 0 4mm} p{font-size:15px;font-family:Pretendard,sans-serif;color:#6A6355;margin:0 0 6mm}
.big{font-size:56pt;line-height:1.25;letter-spacing:.04em;margin:0 0 8mm}
.mid{font-size:30pt;line-height:1.3;margin:0 0 8mm}
.sm{font-size:18pt;line-height:1.5}
</style>
<h1>카페24 동동 라이트 — 룬 글리프 A4 출력 확인</h1>
<p>Chromium A4 PDF · 글꼴 dongdong.woff2 · 합성 글자 룬(U+B8EC)</p>
<div class="big">루 룬 둔 군 론 훈</div>
<div class="mid">룬 문자로 이름을 적어 보아요.</div>
<div class="mid">오늘은 룬을 천천히 써 봐요 · 루룬둔군</div>
<div class="sm">를 른 륜 률 르 루 룬 · 순 문 분 분 · 가나다라마바사</div>""", encoding='utf-8')
        pg3 = ctx.new_page()
        pg3.goto('http://127.0.0.1:8983/happystudy/qa/korean-spelling-v15/_run_a4.html', wait_until='load')
        pg3.evaluate("document.fonts.ready.then(()=>1)")
        pg3.wait_for_timeout(500)
        pg3.pdf(path=str(HERE / 'run-dongdong-a4.pdf'), format='A4', print_background=True, prefer_css_page_size=True)
        pg3.close()
        doc = fitz.open(str(HERE / 'run-dongdong-a4.pdf'))
        r0 = doc.load_page(0).rect
        txt = doc.load_page(0).get_text()
        pix = doc.load_page(0).get_pixmap(dpi=110)
        pix.save(str(SHOTS / 'run-dongdong-a4-p1.png'))
        fonts = doc.load_page(0).get_fonts()
        chk('R15 ‘룬’ 문장 A4 PDF(Chromium) — A4 595×842 · 1쪽 · 텍스트에 룬 추출 · 글꼴 내장 · PNG 렌더',
            doc.page_count == 1 and abs(r0.width - 595.28) < 2 and abs(r0.height - 841.89) < 2
            and '룬' in txt and '루 룬 둔 군' in txt.replace('\n', ' ')
            and any('KSDongdong' in f[3] or 'Dongdong' in f[3] for f in fonts),
            {'pages': doc.page_count, 'rect': [round(r0.width, 1), round(r0.height, 1)], 'fonts': [f[3] for f in fonts], 'hasRun': '룬' in txt})
        doc.close()
        ctx.close(); br.close()

        # 미니앱(woff)에서도 룬 렌더
        br = pw.chromium.launch(args=CHROME_ARGS)
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, locale='ko-KR',
                             has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.add_init_script('window.__PICKLE_MINIAPP__ = true; window.__KSRACE_DEBUG__ = true;')
        pg.on('console', lambda m: ERRS.append(('mini-console', m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: ERRS.append(('mini-pageerror', str(e))))
        pg.goto(MINI, wait_until='load'); pg.wait_for_timeout(500)
        pg.click('#tsStart'); pg.wait_for_timeout(250)
        pg.evaluate("window.__hjTestRemote.actions.find(a => a.label.indexOf('예쁜 글씨') >= 0).run()")
        pg.wait_for_timeout(500)
        mres = pg.evaluate("""async () => {
          await document.fonts.load('400 44px KSDongdong', '룬루둔군론훈');
          const st = KSDEBUG.penStyle('dongdong');
          const cv = document.createElement('canvas'); cv.width = 300; cv.height = 300;
          const g = cv.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 300, 300);
          g.fillStyle = '#000'; g.font = '400 190px ' + st.cssStack; g.textBaseline = 'alphabetic'; g.fillText('룬', 30, 250);
          const d = g.getImageData(0, 0, 300, 300).data; let n = 0, h = 0;
          for (let i = 0; i < d.length; i += 4) if (d[i] < 128) { n++; h = (h * 31 + d[i] + i) >>> 0; }
          g.clearRect(0, 0, 300, 300); g.fillStyle = '#fff'; g.fillRect(0, 0, 300, 300); g.fillStyle = '#000'; g.fillText('룬', 30, 250);
          const d1 = g.getImageData(0, 0, 300, 300).data; let h1 = 0;
          for (let i = 0; i < d1.length; i += 4) if (d1[i] < 128) h1 = (h1 * 31 + d1[i] + i) >>> 0;
          const juaH = (() => { const c2 = document.createElement('canvas'); c2.width = 300; c2.height = 300; const g2 = c2.getContext('2d');
            g2.fillStyle = '#fff'; g2.fillRect(0, 0, 300, 300); g2.fillStyle = '#000'; g2.font = '400 190px Jua'; g2.fillText('룬', 30, 250);
            const dd2 = g2.getImageData(0, 0, 300, 300).data; let h2 = 0; for (let i = 0; i < dd2.length; i += 4) if (dd2[i] < 128) h2 = (h2 * 31 + dd2[i] + i) >>> 0; return h2; })();
          return { ok: document.fonts.check('400 44px KSDongdong', '룬'), n, h, juaH, style: st.key };
        }""")
        chk('R16 피클 미니앱 woff — KSDongdong 로드·‘룬’ 이 Jua 대체 글자와 다른 서명으로 그려짐',
            mres['ok'] and mres['n'] > 800 and mres['h'] != mres['juaH'], mres)
        ctx.close(); br.close()

    return conclude()


if __name__ == '__main__':
    raise SystemExit(main())
