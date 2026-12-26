#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
PORT=9391
BASE='http://127.0.0.1:%d/happystudy/math-racing/'%PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.ThreadingTCPServer.allow_reuse_address=True
srv=socketserver.ThreadingTCPServer(('127.0.0.1',PORT),functools.partial(_Q,directory='/workspace/tmp/serve'))
srv.daemon_threads=True; threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
with sync_playwright() as pw:
    b=pw.chromium.launch(args=ARGS)
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='ko-KR')
    pg=ctx.new_page(); logs=[]; bad=[]
    pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
    pg.on('response', lambda r: bad.append((r.status,r.url[-70:])) if r.status>=400 else None)
    pg.add_init_script("try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');}catch(e){}")
    pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
    if pg.evaluate("document.body.getAttribute('data-screen')")!='home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
    print('version', pg.evaluate("__mgr.version()"))
    for _ in range(50):
        hd=pg.evaluate("__mgr.hd()")
        if len(hd['rdy'])>=35 and all(hd['rdy'].values()): break
        pg.wait_for_timeout(200)
    print('hd', {k:hd[k] for k in ('on','ok','L')}, 'keys', len(hd['rdy']), 'allTrue', all(hd['rdy'].values()), 'bad', [k for k,v in hd['rdy'].items() if v is not True])
    # 108 preset mapping
    mp=pg.evaluate("()=>__mgr.hdBgMap().map(m=>({n:m.n,name:m.name,fam:m.fam,pal:m.pal,w:m.weather,bg:m.bg,ok:m.valid}))")
    print('presets', len(mp), 'allMapped', all(m['ok'] for m in mp))
    from collections import Counter
    print(Counter(m['bg'] for m in mp))
    for m in mp:
        print(f"{m['n']:3} {m['fam']:7} {m['pal']:7} {m['w']:7} -> {m['bg']:15} {m['name']}")
    print('logs', logs[:5]); print('bad', bad[:5])
    b.close()
srv.shutdown()
