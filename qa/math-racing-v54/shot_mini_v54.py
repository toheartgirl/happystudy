#!/usr/bin/env python3
import os, time, functools, http.server, socketserver, threading
from playwright.sync_api import sync_playwright
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.ThreadingTCPServer.allow_reuse_address=True
s=socketserver.ThreadingTCPServer(('127.0.0.1',9097),functools.partial(_Q,directory='/workspace'))
s.daemon_threads=True; threading.Thread(target=s.serve_forever,daemon=True).start(); time.sleep(0.3)
with sync_playwright() as pw:
    b=pw.chromium.launch(args=ARGS)
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,locale='ko-KR')
    pg=ctx.new_page()
    pg.goto('http://127.0.0.1:9097/mini-apps/math-gate-race/index.html',wait_until='load',timeout=60000); pg.wait_for_timeout(1000)
    if pg.evaluate("document.body.getAttribute('data-screen')")!='home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
    pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(900)
    pg.screenshot(path='/workspace/downloads/mr-v54-mini-theatre-pit-390.png')
    pg.evaluate("document.querySelector('#thList .vCard[data-id=\"pit-holo\"] .vOpen').click()"); pg.wait_for_timeout(500)
    pg.screenshot(path='/workspace/downloads/mr-v54-mini-theatre-note-390.png')
    pg.evaluate("document.getElementById('thTabTrack').click()"); pg.wait_for_timeout(700)
    pg.evaluate("document.getElementById('theatreSheet').querySelector('.shBody').scrollTop=280"); pg.wait_for_timeout(300)
    pg.screenshot(path='/workspace/downloads/mr-v54-mini-theatre-track-390.png')
    b.close()
s.shutdown(); print('shots ok')
