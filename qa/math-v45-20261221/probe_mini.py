#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path('/workspace/work/happystudy/qa/math-v45-20261221'); SHOTS=ROOT/'shots'
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
def launch(pw):
    for i in range(10):
        try: return pw.chromium.launch(args=ARGS)
        except Exception: time.sleep(2)
    raise SystemExit('no launch')
def main():
    h=functools.partial(_Q,directory='/workspace')
    socketserver.ThreadingTCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',8906),h); srv.daemon_threads=True
    threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
    with sync_playwright() as pw:
        b=launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg=ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto('http://127.0.0.1:8906/mini-apps/math-gate-race/index.html', wait_until='load', timeout=60000)
        pg.wait_for_timeout(900)
        print('mgr?', pg.evaluate("typeof window.__mgr"), 'kinds', len(pg.evaluate("__mgr.catalog()")['kinds']), 'levels', [l['id'] for l in pg.evaluate("__mgr.catalog()")['levels']])
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        r=pg.evaluate("__mgr.test(40)")
        print('mini selfTest', json.dumps({k:r[k] for k in ['total','fails','whys','decs','words']}))
        pg.evaluate("__mgr.spinYaw(-0.62)"); pg.wait_for_timeout(400)
        pg.screenshot(path=str(SHOTS/'60_mini_home.png'))
        pg.evaluate("(a)=>{var c=__mgr.cfg(); c.kind='app'; c.level='chal'; c.speed='mid'; c.course='50'; __mgr.start();}", [])
        t0=time.time()
        while time.time()-t0<25:
            if pg.evaluate("__mgr.state()").get('phase')=='run': break
            pg.wait_for_timeout(100)
        pg.wait_for_timeout(300)
        cur=pg.evaluate("__mgr.cur()")
        print('cur', cur['kind'], cur['expr'][:100], '| cls', pg.evaluate("document.getElementById('qExpr').className"))
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(120)
        print('tip', pg.evaluate("__mgr.whyTip()")['text'][:90])
        pg.screenshot(path=str(SHOTS/'61_mini_race_wrong.png'))
        errs=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        print('errors', errs[:5], 'logs', len(logs))
        b.close()
    srv.shutdown()
main()
