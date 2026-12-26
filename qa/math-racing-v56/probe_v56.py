#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v56 시각 프로브 — 오류 확인 + HD 스프린트 4장면(벚꽃·네온·데이라이트·은하) 실주행 스크린샷."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v56')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
OUT = Path('/workspace/tmp/v56prev'); OUT.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9396'))
SUBDIR = os.environ.get('MR_SUBDIR','math-racing')
BASE = 'http://127.0.0.1:%d/happystudy/%s/' % (PORT, SUBDIR)
TAGP = os.environ.get('MR_TAG','')
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');}catch(e){}"

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def wait_phase(pg, ph, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase') == ph: return True
        pg.wait_for_timeout(100)
    return False

def main():
    srv = serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs = []; bad = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:260]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 else None)
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1400)
        print('screen', pg.evaluate("document.body.getAttribute('data-screen')"))
        pg.screenshot(path=str(OUT / ('title%s.png' % TAGP)))
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(900)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        pg.screenshot(path=str(OUT / 'home.png'))
        print('home hd', json.dumps(pg.evaluate("__mgr.hd()"), ensure_ascii=False)[:400])
        for _ in range(50):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy']) >= 35 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        print('hd loaded', len(hd['rdy']), all(hd['rdy'].values()))
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT / ('home_hd%s.png' % TAGP)))
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(OUT / 'garage_hd.png'))
        print('garage hd', json.dumps(pg.evaluate("__mgr.hd()"), ensure_ascii=False)[:400])
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)

        def start_race():
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
            return wait_phase(pg, 'run', 25)
        def to_seg(seg):
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg)
            pg.wait_for_timeout(700)
        targets = [('사쿠라 스프링 그랑프리','sakura'), ('네온 시티 그랑프리','neon'), ('챔피언 스타디움','daylight'), ('은하 아레나','galaxy'), ('알프스 스노우 서킷','alpine')]
        res = {}
        for nm, tag in targets:
            ok = start_race()
            sc = pg.evaluate("__mgr.scenes()")
            hit = [s for s in sc if s['name'] == nm]
            if not hit:
                print('miss', nm); pg.evaluate("__mgr.home()"); pg.wait_for_timeout(300); continue
            seg = hit[-1]['a'] + 26
            to_seg(seg)
            pg.evaluate("()=>{ if(__mgr.hdVars){ var m=__mgr.modes().mid.seg; __mgr.hdVars({speed:m*0.9, sky:24, x:0.55}); } }")
            pg.wait_for_timeout(220)
            ld = pg.evaluate("window.__lastDraw"); v = pg.evaluate("window.__hdView"); hd = pg.evaluate("__mgr.hd()")
            pg.screenshot(path=str(OUT / ('play_%s%s.png' % (tag, TAGP))))
            res[tag] = {'seg': seg, 'scene': ld.get('scene'), 'hd': ld.get('hd'), 'view': v, 'crisp': hd.get('crisp')}
            print(tag, json.dumps(res[tag], ensure_ascii=False)[:500])
            pg.evaluate("__mgr.home()"); pg.wait_for_timeout(350)
        print('bad', bad[:8])
        print('errs', [l for l in logs if 'PAGEERROR' in l or l.startswith('error')][:8])
        (OUT / 'probe.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
