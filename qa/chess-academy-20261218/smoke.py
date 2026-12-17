#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, threading, http.server, socketserver, functools, pathlib, sys
ROOT = pathlib.Path('/workspace/work/happystudy')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8851), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
errs = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width':390,'height':844}, device_scale_factor=2)
    pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
    pg.on('console', lambda m: errs.append(('console.'+m.type, m.text)) if m.type in ('error','warning') else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    pg.goto('http://127.0.0.1:8851/cat-chess/index.html', wait_until='load')
    pg.wait_for_timeout(600)
    print('title visible', pg.is_visible('#titleScreen'))
    pg.click('#titlePlay')
    pg.wait_for_timeout(300)
    print('home visible', pg.is_visible('#home'), 'acad tile', pg.is_visible('#homeAcademy'))
    pg.screenshot(path='shots/smoke-home.png')
    pg.click('#homeAcademy')
    pg.wait_for_timeout(400)
    print('academy', pg.is_visible('#academy'), 'hub cards', pg.locator('#acadHub .acadcard').count())
    pg.screenshot(path='shots/smoke-hub.png')
    info = pg.evaluate("""() => { const A = window.__ccAcad; const v = A.verifyAll();
      return {ok: v.ok, counts: v.counts, badL: v.lessons.filter(x=>!x.ok), badP: v.puzzles.filter(x=>!x.legal||!x.goalOk||x.alts<1), alts: v.puzzles.map(x=>x.alts)} }""")
    print('verify ok', info['ok'], info['counts'])
    print('bad lessons', info['badL'])
    print('bad puzzles', info['badP'])
    from collections import Counter
    print('alts dist', Counter(info['alts']))
    print('errors', errs[:10])
    b.close()
