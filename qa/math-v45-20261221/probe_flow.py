#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/happystudy/qa/math-v45-20261221'); SHOTS=ROOT/'shots'
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
def launch(pw):
    for i in range(10):
        try: return pw.chromium.launch(args=ARGS)
        except Exception: time.sleep(2)
    raise SystemExit('no launch')
def main():
    h=functools.partial(_Q,directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',8900),h); srv.daemon_threads=True
    threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
    with sync_playwright() as pw:
        b=launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg=ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto('http://127.0.0.1:8900/happystudy/math-racing/', wait_until='load', timeout=60000)
        pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('tsEnter').click()")
        pg.wait_for_timeout(600)
        # set cfg & start
        def start_combo(kind, level):
            pg.evaluate("(a)=>{var c=__mgr.cfg(); c.kind=a[0]; c.level=a[1]; c.speed='mid'; c.course='50'; __mgr.start();}", [kind, level])
            t0=time.time()
            for _ in range(80):
                st=pg.evaluate("__mgr.state()")
                if st.get('phase')=='run': return time.time()-t0
                pg.wait_for_timeout(100)
            return -1
        dt=start_combo('eq','low'); print('start1 sec', round(dt,2), 'cur', pg.evaluate("__mgr.cur()")['expr'][:200])
        # sample by answering
        for i in range(3):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(60)
            print('next', i, pg.evaluate("__mgr.cur()")['expr'][:160])
        # start another combo while in race
        dt=start_combo('app','chal'); print('start2 sec', round(dt,2), 'cur', pg.evaluate("__mgr.cur()")['expr'][:200], 'cls', pg.evaluate("document.getElementById('qExpr').className"))
        pg.screenshot(path=str(SHOTS/'40_app_chal_eqwrapped.png'))
        # finishNow & poll
        pg.evaluate("__mgr.finishNow()")
        t0=time.time(); scr=''
        while time.time()-t0<25:
            scr=pg.evaluate("document.body.getAttribute('data-screen')")
            if scr=='result': break
            pg.wait_for_timeout(300)
        print('finish -> screen', scr, 'after', round(time.time()-t0,2),'s')
        print('state', json.dumps(pg.evaluate("__mgr.state()"))[:200])
        pg.screenshot(path=str(SHOTS/'41_result.png'))
        print('review', json.dumps(pg.evaluate("__mgr.review()"))[:200])
        print('errors', [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:5], 'logs', len(logs))
        b.close()
    srv.shutdown()
main()
