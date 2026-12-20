#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v45-20261221')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def launch(pw):
    b=None
    for i in range(10):
        try: b=pw.chromium.launch(args=ARGS); return b
        except Exception as e: print('retry',i); time.sleep(2)
    raise SystemExit('launch failed')

def main():
    h=functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',8898),h); srv.daemon_threads=True
    threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
    with sync_playwright() as pw:
        b=launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        pg=ctx.new_page()
        logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.goto('http://127.0.0.1:8898/happystudy/math-racing/', wait_until='load', timeout=60000)
        pg.wait_for_timeout(900)
        pg.evaluate("document.getElementById('tsEnter').click()")
        pg.wait_for_timeout(900)
        pg.evaluate("__mgr.lang('ko')")
        pg.wait_for_timeout(400)
        pg.evaluate("__mgr.spinYaw(-0.62)")
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(SHOTS/'20_home_ko.png'))
        print('home scrollW/clientW/overflow', pg.evaluate("[document.documentElement.scrollWidth, innerWidth, document.getElementById('home').scrollWidth]"))
        # setup sheet
        pg.evaluate("document.getElementById('setupChip').click()")
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS/'21_setup_ko.png'))
        info = pg.evaluate("""()=>({kindChips:[...document.querySelectorAll('#kindChips .chip')].map(e=>e.textContent),
            levelChips:[...document.querySelectorAll('#levelChips .chip')].map(e=>e.textContent),
            sheetScroll: document.querySelector('#setupSheet .shBody').scrollHeight,
            sheetClient: document.querySelector('#setupSheet .shBody').clientHeight})""")
        print('setup info', json.dumps(info, ensure_ascii=False))
        # click 도형 + 도전
        pg.evaluate("""()=>{var ks=[...document.querySelectorAll('#kindChips .chip')]; ks.find(e=>e.textContent==='도형').click(); var ls=[...document.querySelectorAll('#levelChips .chip')]; ls.find(e=>e.textContent==='도전').click();}""")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS/'22_setup_chosen_ko.png'))
        pg.evaluate("document.getElementById('setupClose').click()")
        pg.wait_for_timeout(300)
        # English home
        pg.evaluate("__mgr.lang('en')")
        pg.wait_for_timeout(300)
        pg.evaluate("__mgr.spinYaw(-0.62)")
        pg.screenshot(path=str(SHOTS/'23_home_en.png'))
        pg.evaluate("document.getElementById('setupChip').click()")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS/'24_setup_en.png'))
        print('en chips', pg.evaluate("[...document.querySelectorAll('#kindChips .chip')].map(e=>e.textContent).join('|')"))
        print('en levels', pg.evaluate("[...document.querySelectorAll('#levelChips .chip')].map(e=>e.textContent).join('|')"))
        pg.evaluate("document.getElementById('setupClose').click()")
        # console errors
        errs=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        print('errors:', errs[:10], 'total logs', len(logs))
        b.close()
    srv.shutdown()

if __name__=='__main__': main()
