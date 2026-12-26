#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get('PORT', '9458'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def main():
    serve()
    with sync_playwright() as pw:
        for bw,bh in [(320,568),(390,844),(412,915),(740,360)]:
            b = pw.chromium.launch(args=ARGS)
            ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            pg = ctx.new_page(); logs=[]
            pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
            pg.add_init_script("try{localStorage.setItem('cfg.pitIntro','0');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('mgr_lang','ko');localStorage.setItem('stat.racesFinished','120');}catch(e){}")
            pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
            r=pg.evaluate("""()=>{const h=document.getElementById('home'); const g=id=>{const e=document.getElementById(id); const r=e.getBoundingClientRect(); return [Math.round(r.top),Math.round(r.bottom),Math.round(r.height),Math.round(r.width)];};
              return {sh:h.scrollHeight,ch:h.clientHeight,dh:document.documentElement.scrollHeight,ih:innerHeight,pit:g('pitBtn'),prac:g('pracBtn'),sec:g('boardBtn')};}""")
            print(bw,bh,r)
            b.close()

if __name__=='__main__':
    main()
