#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v45-20261221')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server(port=8896):
    h = functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', port), h)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return s

def main():
    srv = start_server()
    url = 'http://127.0.0.1:8896/happystudy/math-racing/'
    with sync_playwright() as pw:
        ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
        b=None
        for _i in range(8):
            try:
                b = pw.chromium.launch(args=ARGS); break
            except Exception as e:
                print('launch retry', _i, str(e)[:120]); time.sleep(3)
        if b is None: raise SystemExit('launch failed')
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:400]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:500]))
        pg.goto(url, wait_until='load', timeout=60000)
        pg.wait_for_timeout(1200)
        try:
            pg.evaluate("document.getElementById('tsEnter').click()")
            pg.wait_for_timeout(300)
        except Exception as e:
            print('enter fail', e)
        pg.wait_for_timeout(1500)
        print('mgr?', pg.evaluate("typeof window.__mgr"))
        # freeze yaw and screenshot showroom
        pg.evaluate("__mgr.spinYaw(-0.62)")
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS / '10_home_after.png'))
        # run selfTest
        t0=time.time()
        res = pg.evaluate("__mgr.test(60)")
        print('selfTest 60:', json.dumps(res, ensure_ascii=False)[:1500], 'in', round(time.time()-t0,1),'s')
        # catalogue
        print('catalog:', pg.evaluate("JSON.stringify(__mgr.catalog())")[:1200])
        # sample matrix
        cat = pg.evaluate("__mgr.catalog()")
        for k in cat['kinds']:
            row=[]
            for lv in cat['levels']:
                s = pg.evaluate("(a)=>__mgr.sampleOne(a[0],a[1])", [k['id'], lv['id']])
                row.append(lv['id']+':'+s['expr'][:120]+' => '+str(s['ansv'])+' | why='+ (s['why'] or '')[:70])
            print(k['id'], '\n   ' + '\n   '.join(row))
        print('--console errors--')
        for l in logs:
            if 'error' in l.lower() or 'PAGEERROR' in l: print(l)
        print('total logs', len(logs))
        b.close()
    srv.shutdown()

if __name__=='__main__':
    main()
