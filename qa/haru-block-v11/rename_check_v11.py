# -*- coding: utf-8 -*-
"""잔소리 스케줄러 이름 변경 검증 — 로컬 HTTP + Playwright (390x844, 320x568)"""
import functools, http.server, socketserver, threading, pathlib, os, warnings, json, time
warnings.filterwarnings('ignore')
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path('/workspace/work')
HERE = pathlib.Path('/workspace/work/happystudy/qa/haru-block-v11')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ)
ENV['LD_LIBRARY_PATH'] = '/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu'
URL = 'http://127.0.0.1:8991/happystudy/haru-block/'
HUB = 'http://127.0.0.1:8991/happystudy/'
TITLE = '잔소리 스케줄러: 자기주도시간표·타임타이머·목소리알람'

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

class Srv(socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64

def serve(port=8991, directory=str(ROOT)):
    handler = functools.partial(Quiet, directory=directory)
    httpd = Srv(('127.0.0.1', port), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True); t.start()
    return httpd

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + ((' — ' + str(detail)[:300]) if detail else ''))

def launch(pw):
    last = None
    for _ in range(7):
        try:
            return pw.chromium.launch(headless=True, args=['--disable-dev-shm-usage'], env=ENV)
        except Exception as e:
            last = e; time.sleep(1)
    raise last

httpd = serve()
with sync_playwright() as pw:
    br = launch(pw)
    for (w, h) in [(390, 844), (320, 568)]:
        tag = f'{w}x{h}'
        errors = []
        ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2,
                             locale='ko-KR', timezone_id='Asia/Seoul', color_scheme='light')
        pg = ctx.new_page()
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(URL, wait_until='load', timeout=30000)
        pg.wait_for_timeout(3500)

        ok(f'[{tag}] document.title', pg.title() == TITLE, pg.title())
        boot = pg.eval_on_selector('#boot', 'el => el ? el.textContent.trim() : null') if pg.query_selector('#boot') else None
        if pg.query_selector('#boot'):
            ok(f'[{tag}] boot text', '잔소리 스케줄러' in boot, boot)
        brand = pg.eval_on_selector('.sched-brand b', 'el => el ? el.textContent : null') if pg.query_selector('.sched-brand b') else None
        ok(f'[{tag}] header brand = 잔소리 스케줄러', brand == '잔소리 스케줄러', brand)
        body_text = pg.eval_on_selector('body', 'el => el.innerText')
        ok(f'[{tag}] 본문에 하루 블록 잔존 0', '하루 블록' not in body_text and 'Haru Block' not in body_text,
           [l for l in body_text.split('\n') if '하루 블록' in l or 'Haru Block' in l][:3])
        # overflow checks
        geom = pg.evaluate('''() => {
          const de = document.documentElement;
          const br = document.querySelector('.sched-brand');
          const b = document.querySelector('.sched-brand b');
          const sm = document.querySelector('.sched-brand small');
          const head = document.querySelector('.sched-head');
          const rc = document.getElementById('ruleChip');
          const r = (el) => el ? el.getBoundingClientRect() : null;
          return {
            innerW: window.innerWidth,
            scrollW: de.scrollWidth, bodyScrollW: document.body.scrollWidth,
            brand: r(br), b: r(b), small: r(sm), head: r(head), chip: r(rc),
            bClipped: b ? b.scrollWidth > b.clientWidth + 1 : null,
            brandClipped: br ? br.scrollWidth > br.clientWidth + 1 : null,
          };
        }''')
        ok(f'[{tag}] 페이지 가로 오버플로 0', geom['scrollW'] <= geom['innerW'] and geom['bodyScrollW'] <= geom['innerW'],
           f"innerW={geom['innerW']} scrollW={geom['scrollW']} bodyScrollW={geom['bodyScrollW']}")
        ok(f'[{tag}] 브랜드 텍스트 잘림 없음', geom['bClipped'] is False and geom['brandClipped'] is False, geom)
        if geom['brand'] and geom['chip'] and geom['head']:
            no_overlap = geom['chip']['left'] >= geom['brand']['right'] - 0.5 or geom['chip']['top'] >= geom['brand']['bottom'] - 0.5
            inside = geom['brand']['left'] >= geom['head']['left'] - 0.5 and geom['chip']['right'] <= geom['head']['right'] + 0.5
            ok(f'[{tag}] 브랜드·규칙칩 겹침/헤더 이탈 없음', no_overlap and inside,
               f"brand={geom['brand']} chip={geom['chip']} head={geom['head']}")
        # line wrap: brand single line height
        if geom['b']:
            ok(f'[{tag}] 브랜드 한 줄 유지', geom['b']['height'] < 34, f"h={geom['b']['height']}")
        shot = SHOTS / f'rename-v11-{tag}.png'
        pg.evaluate('window.scrollTo(0, 0)')
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(shot))
        el = pg.query_selector('.sched-head')
        if el:
            el.screenshot(path=str(SHOTS / f'rename-v11-{tag}-brand.png'))
        ok(f'[{tag}] 콘솔 오류 0', len(errors) == 0, errors[:5])
        # manifest + SW
        man = pg.evaluate('''async () => { const r = await fetch('manifest.webmanifest'); return r.json(); }''')
        ok(f'[{tag}] manifest name/short_name', man.get('name') == TITLE and man.get('short_name') == '잔소리 스케줄러',
           (man.get('name'), man.get('short_name')))
        keys = pg.evaluate('''async () => { try { return await caches.keys(); } catch (e) { return [String(e)]; } }''')
        sw_ok = any('haru-block-v11' in k for k in keys)
        ok(f'[{tag}] SW 캐시 haru-block-v11', sw_ok, keys)
        ctx.close()

    # 허브 페이지 확인
    errors = []
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(HUB, wait_until='load', timeout=30000)
    pg.wait_for_timeout(2500)
    txt = pg.inner_text('body')
    ok('[hub] 카드에 잔소리 스케줄러 노출', '잔소리 스케줄러' in txt, '')
    ok('[hub] 본문 하루 블록 잔존 0', '하루 블록' not in txt and 'Haru Block' not in txt, '')
    ok('[hub] 카드 링크 haru-block/ 유지', pg.eval_on_selector('a.card[href="./haru-block/"]', 'e=>!!e') is True)
    ok('[hub] 콘솔 오류 0', len(errors) == 0, errors[:5])
    pg.screenshot(path=str(SHOTS / 'rename-v11-hub-390x844.png'))
    ctx.close()
    br.close()
httpd.shutdown()

p = sum(1 for r in results if r['pass'])
print(f'\n== {p}/{len(results)} PASS ==')
json.dump(results, open(HERE / 'results-rename.json', 'w'), ensure_ascii=False, indent=1)
