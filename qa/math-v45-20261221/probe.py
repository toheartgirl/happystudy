#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v45-20261221')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    h = functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', 8895), h)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    time.sleep(0.4)
    return s

def main():
    srv = start_server()
    url = os.environ.get('URL', 'http://127.0.0.1:8895/happystudy/math-racing/')
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page()
        logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        pg.goto(url, wait_until='load', timeout=30000)
        pg.wait_for_timeout(1200)
        pg.screenshot(path=str(SHOTS / '01_title.png'))
        # enter
        try:
            pg.locator('#tsEnter').click(timeout=4000)
        except Exception as e:
            print('tsEnter click fail', e)
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(SHOTS / '02_home.png'))
        print('home visible?', pg.evaluate("document.getElementById('home').classList.contains('on')"))
        print('CAR3D', pg.evaluate("typeof CAR3D!=='undefined' ? {ok:CAR3D.ok,why:CAR3D.why,bake:CAR3D.bake} : null"))
        print('S3D', pg.evaluate("typeof S3D!=='undefined' ? {ok:S3D.ok,why:S3D.why} : null"))
        print('SHOW', pg.evaluate("typeof SHOW!=='undefined' ? {W:SHOW.W,H:SHOW.H,dpr:SHOW.dpr,yaw:SHOW.yaw} : null"))
        # garage
        try:
            pg.locator('#garageBtn').click(timeout=3000)
            pg.wait_for_timeout(1200)
            pg.screenshot(path=str(SHOTS / '03_garage.png'))
            pg.locator('#garageClose').click(timeout=3000)
            pg.wait_for_timeout(400)
        except Exception as e:
            print('garage fail', e)
        # start race
        try:
            pg.locator('#startBtn').click(timeout=3000)
        except Exception as e:
            print('start fail', e)
        for i in range(6):
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(SHOTS / ('04_race_%d.png' % i)))
        print('phase', pg.evaluate("typeof S!=='undefined' ? S.phase : null"))
        print('--logs--')
        for l in logs[:40]: print(l)
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
