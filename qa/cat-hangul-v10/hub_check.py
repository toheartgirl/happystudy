#!/usr/bin/env python3
import http.server, socketserver, threading, functools, sys
from playwright.sync_api import sync_playwright
ROOT='/workspace/work'; PORT=8773
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
H=functools.partial(Quiet, directory=ROOT)
class Q(socketserver.ThreadingTCPServer): allow_reuse_address=True
srv=Q(('127.0.0.1',PORT),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2)
    pg=ctx.new_page()
    pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'http://127.0.0.1:{PORT}/happystudy/', wait_until='load'); pg.wait_for_timeout(500)
    print('cards', pg.locator('.card').count())
    cards = pg.locator('.card em').all_inner_texts()
    for c in cards: print(' -', c[:110])
    w=pg.evaluate('document.documentElement.scrollWidth'); iw=pg.evaluate('window.innerWidth')
    print('overflow', w, iw)
    pg.screenshot(path='/workspace/work/happystudy/qa/cat-hangul-v10/shots/hub-v18.png', full_page=True)
    print('errors', errs[:3])
    b.close()
srv.shutdown()
