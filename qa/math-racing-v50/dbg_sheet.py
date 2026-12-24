#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, json, functools, http.server, socketserver, threading, time
from playwright.sync_api import sync_playwright
PORT=9025
BASE='http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--mute-audio','--enable-unsafe-swiftshader']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.ThreadingTCPServer.allow_reuse_address=True
s=socketserver.ThreadingTCPServer(('127.0.0.1',PORT),functools.partial(_Q,directory='/workspace/tmp/serve'))
s.daemon_threads=True; threading.Thread(target=s.serve_forever,daemon=True).start(); time.sleep(0.3)
JS=r"""
() => {
  const R = el => { if(!el) return null; const r = el.getBoundingClientRect(); return {t:Math.round(r.top),b:Math.round(r.bottom),h:Math.round(r.height),l:Math.round(r.left),r:Math.round(r.right)}; };
  const sh = document.getElementById('reviewSheet'), card = sh.querySelector('.sheetCard'), body = sh.querySelector('.shBody');
  const cs = getComputedStyle(card), bs = getComputedStyle(body);
  return { vh: innerHeight, sh: R(sh), card: R(card), body: R(body), cardMaxH: cs.maxHeight, cardAnim: cs.animationName, bodyScrollH: body.scrollHeight, bodyClientH: body.clientHeight, bodyOvY: bs.overflowY, bodyMinH: bs.minHeight };
}
"""
with sync_playwright() as pw:
    for bw,bh in [(320,568),(390,844),(412,915),(740,360)]:
        b=pw.chromium.launch(args=ARGS)
        ctx=b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=1, is_mobile=True, has_touch=True, locale='ko-KR')
        pg=ctx.new_page(); pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(700)
        if pg.evaluate("document.body.getAttribute('data-screen')")!='home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(400)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(1200)
        print(bw,bh, json.dumps(pg.evaluate(JS), ensure_ascii=False))
        b.close()
