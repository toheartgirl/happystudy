#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, json, functools, http.server, socketserver, threading, time
from playwright.sync_api import sync_playwright
PORT=9023
BASE='http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--mute-audio','--enable-unsafe-swiftshader']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.ThreadingTCPServer.allow_reuse_address=True
s=socketserver.ThreadingTCPServer(('127.0.0.1',PORT),functools.partial(_Q,directory='/workspace/tmp/serve'))
s.daemon_threads=True; threading.Thread(target=s.serve_forever,daemon=True).start(); time.sleep(0.3)
JS=r"""
() => {
  const R = el => { const r = el.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom), Math.round(r.height)]; };
  const lb = document.querySelector('.lobby'); const home = document.getElementById('home');
  const cs = getComputedStyle(lb), ch = getComputedStyle(home);
  const kids = [...lb.children].map(e => ({ tag: e.tagName.toLowerCase(), id: e.id || '', cls: (e.className||'').toString().slice(0,22), r: R(e) }));
  return { vh: innerHeight, vw: innerWidth, homeOverflow: ch.overflowY, homeH: R(home), lobbyH: R(lb), lobbyScroll: lb.scrollHeight, lobbyClient: lb.clientHeight, justify: cs.justifyContent, gap: cs.gap, pad: cs.paddingTop + '/' + cs.paddingBottom, kids };
}
"""
with sync_playwright() as pw:
    for bw,bh in [(320,568),(390,844),(412,915),(740,360)]:
        b=pw.chromium.launch(args=ARGS)
        ctx=b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=1, is_mobile=True, has_touch=True, locale='ko-KR')
        pg=ctx.new_page(); pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(700)
        if pg.evaluate("document.body.getAttribute('data-screen')")!='home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(400)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        res=pg.evaluate(JS)
        print('\n==', bw, bh, 'lobby', res['lobbyH'], 'scroll', res['lobbyScroll'], 'client', res['lobbyClient'], 'justify', res['justify'], 'gap', res['gap'], 'pad', res['pad'], 'homeOverflow', res['homeOverflow'])
        for k in res['kids']:
            print('   %-8s %-20s %-14s %s' % (k['tag'], k['cls'], k['id'], k['r']))
        b.close()
