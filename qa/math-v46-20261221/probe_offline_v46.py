#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path('/workspace/work/happystudy/qa/math-v46-20261221')
PORT=int(os.environ.get('PORT','8926'))
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
h=functools.partial(Q,directory='/workspace/work'); socketserver.ThreadingTCPServer.allow_reuse_address=True
srv=socketserver.ThreadingTCPServer(('127.0.0.1',PORT),h); srv.daemon_threads=True
threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
BASE='http://127.0.0.1:%d/happystudy/math-racing/'%PORT
with sync_playwright() as pw:
    b=None
    for _i in range(45):
        try:
            b=pw.chromium.launch(args=ARGS); break
        except Exception as _e:
            print('launch retry', _i, str(_e)[:80], flush=True); time.sleep(3)
    if b is None: raise SystemExit('launch failed')
    ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
    pg=ctx.new_page(); logs=[]
    pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
    pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(700)
    pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
    sw=pg.evaluate("()=>navigator.serviceWorker.ready.then(r=>({scope:r.scope, active:!!r.active}))")
    pg.wait_for_timeout(1200)
    ck=pg.evaluate("async()=>await caches.keys()")
    print('SW', sw, ck)
    cinfo=pg.evaluate("async()=>{const c=await caches.open('math-racing-v46'); const ks=await c.keys(); return {n:ks.length, hasIndex:ks.some(r=>r.url.endsWith('/math-racing/index.html')), hasThree:ks.some(r=>r.url.endsWith('three.min.js')), hasFont:ks.some(r=>r.url.indexOf('fonts/')>=0)};}")
    print('cache', cinfo)
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=30000); pg.wait_for_timeout(900)
    print('offline loaded mgr?', pg.evaluate("typeof window.__mgr"))
    pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
    print('screen', pg.evaluate("document.body.getAttribute('data-screen')"))
    pg.evaluate("()=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} } var c=__mgr.cfg(); c.kind='dec'; c.level='high'; c.speed='mid'; c.course='50'; __mgr.start(); }")
    t0=time.time(); ok=False
    while time.time()-t0<25:
        if pg.evaluate("__mgr.state()").get('phase')=='run': ok=True; break
        pg.wait_for_timeout(100)
    print('offline run?', ok, 'cur', pg.evaluate("__mgr.cur()")['expr'][:80] if ok else None)
    # offline PDF build
    meta=pg.evaluate("()=>__mgr.pdfBuild('drill','frac','high')")
    print('offline pdf', meta)
    b64=pg.evaluate("__mgr.pdfB64()")
    import base64
    raw=base64.b64decode(b64)
    print('offline pdf bytes', len(raw), raw[:8])
    print('errors', [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:5])
    b.close()
srv.shutdown()
