#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 기준선(v50.1) 화면 캡처 — 스타디움 주행 · 차고."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v51')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8931'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
      '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

def wait_phase(pg, ph, timeout=25):
    t0=time.time()
    while time.time()-t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

def main():
    tag = sys.argv[1] if len(sys.argv)>1 else 'base'
    srv = serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        # garage
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(SHOTS / ('%s_garage_390.png' % tag)))
        print('garage shot', flush=True)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        # race
        pg.evaluate("""()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }""")
        ok = wait_phase(pg,'run',25); print('run', ok, flush=True)
        sc = pg.evaluate("__mgr.scenes()")
        print('scenes', len(sc), 'last', sc[-1], flush=True)
        # stadium = last scene
        st = sc[-1]
        pg.evaluate("(s)=>{ __mgr.jumpTo(s.a+30); }", st)
        pg.wait_for_timeout(1200)
        print(pg.evaluate("__mgr.state()")['scene'], pg.evaluate("__lastDraw"), flush=True)
        pg.screenshot(path=str(SHOTS / ('%s_play_stadium_390.png' % tag)))
        # 320 and landscape
        print('logs', logs[-5:], flush=True)
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
