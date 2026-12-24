#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 상호작용 확인 — 360°/HD 쇼룸 토글 · 설정 '고전 3D' · 320 설정 시트 넘침."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v51')
SHOTS = ROOT / 'shots'
PORT = int(os.environ.get('PORT', '8931'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"

def main():
    srv = serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(900)
        pg.evaluate("__mgr.lang('ko')")
        if pg.evaluate("document.body.getAttribute('data-screen')")!='home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        # settings sheet
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(600)
        pg.screenshot(path=str(SHOTS/'v51_settings_390.png'))
        print('gfxSeg text:', pg.evaluate("[...document.querySelectorAll('#gfxSeg button')].map(b=>b.textContent+':'+b.getAttribute('aria-pressed'))"), flush=True)
        pg.evaluate("document.getElementById('soundClose').click()"); pg.wait_for_timeout(300)
        # garage: sports
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(800)
        h1 = pg.evaluate("__mgr.hd()")
        print('hero on:', h1['hero'], h1['heroSrc'], h1['badge'], flush=True)
        pg.screenshot(path=str(SHOTS/'v51_toggle_hero.png'))
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(700)
        h2 = pg.evaluate("__mgr.hd()")
        print('after toggle:', h2['hero'], h2['view'], 'canvas vis:', pg.evaluate("getComputedStyle(document.getElementById('gcv2')).visibility"), flush=True)
        pg.screenshot(path=str(SHOTS/'v51_toggle_360.png'))
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(700)
        h3 = pg.evaluate("__mgr.hd()")
        print('toggle back:', h3['hero'], flush=True)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        # classic 3D via settings
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('#gfxSeg button[data-h=\"off\"]').click()"); pg.wait_for_timeout(500)
        print('after classic: hd.on=', pg.evaluate("__mgr.hd().on"), 'cfg.hd=', pg.evaluate("__mgr.cfg().hd"), 'ls=', pg.evaluate("localStorage.getItem('cfg.hd')"), flush=True)
        pg.screenshot(path=str(SHOTS/'v51_settings_classic_390.png'))
        pg.evaluate("document.getElementById('soundClose').click()"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS/'v51_garage_classic_390.png'))
        print('classic garage hd:', json.dumps({k:v for k,v in pg.evaluate("__mgr.hd()").items() if k in ('on','hero','badge','note')}, ensure_ascii=False), 'hdCards:', pg.evaluate("document.getElementById('carChips').className"), flush=True)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(200)
        # back on
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('#gfxSeg button[data-h=\"on\"]').click()"); pg.wait_for_timeout(500)
        print('back hd on:', pg.evaluate("__mgr.hd().on"), pg.evaluate("localStorage.getItem('cfg.hd')"), flush=True)
        errs=[l for l in logs if 'PAGEERROR' in l or l.startswith('error')]
        print('errors', errs[:5], flush=True)
        b.close()

        # 320 settings overflow (en + ko)
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':320,'height':568}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(900)
        if pg.evaluate("document.body.getAttribute('data-screen')")!='home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS/'v51_settings_320.png'))
        m = pg.evaluate("""()=>{
          const seg=document.getElementById('gfxSeg'); const r=seg.getBoundingClientRect();
          const lab=document.getElementById('gfxLab').getBoundingClientRect();
          const card=document.querySelector('#soundSheet .sheetCard').getBoundingClientRect();
          const row=seg.closest('.togRow').getBoundingClientRect();
          return {docW:document.documentElement.scrollWidth, iw:innerWidth, segR:Math.round(r.right), segW:Math.round(r.width), labR:Math.round(lab.right), rowR:Math.round(row.right), cardR:Math.round(card.right), cardW:Math.round(card.width), rowW:Math.round(row.width), rowH:Math.round(row.height)};
        }""")
        print('320 ko settings:', m, flush=True)
        pg.evaluate("document.getElementById('soundClose').click()"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS/'v51_garage_320_sports.png'))
        m2 = pg.evaluate("""()=>{ const cc=document.getElementById('carChips'); const cards=[...cc.children];
           return {docW:document.documentElement.scrollWidth, iw:innerWidth, ccW:Math.round(cc.getBoundingClientRect().width), ccSW:cc.scrollWidth,
                   cardW:Math.round(cards[0].getBoundingClientRect().width), cardH:Math.round(cards[0].getBoundingClientRect().height),
                   labelOverflow: cards.filter(c=>{const l=c.querySelector('.carLb'); return l && l.scrollWidth > l.clientWidth+1;}).length,
                   minH: Math.min(...cards.map(c=>Math.round(c.getBoundingClientRect().height))) }; }""")
        print('320 ko garage:', m2, flush=True)
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
