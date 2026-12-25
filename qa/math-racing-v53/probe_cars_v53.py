#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v53 후면 스프라이트 12종 확인 — 고양이 3종·세단·배(신규 5종) + 기존 7종 표본."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v53')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9321'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def wait_phase(pg, ph, timeout=25):
    t0=time.time()
    while time.time()-t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

def main():
    srv = serve(); out = {}
    cases = [('cat','pink','daylight'),('catf1','pink','daylight'),('catbubble','cyan','daylight'),
             ('sedan','pearl','daylight'),('ship','violet','daylight'),('ship','pearl','daylight'),
             ('cat','red','sakura'),('catf1','pink','sakura'),('catbubble','cyan','sakura'),('ship','violet','sakura'),('sedan','midnight','sakura')]
    with sync_playwright() as pw:
        for car, color, scene in cases:
            b = pw.chromium.launch(args=ARGS)
            ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            pg = ctx.new_page(); errs=[]
            pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
            pg.add_init_script(SEED)
            pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
            if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
                pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
            pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(120)
            pg.evaluate("(a)=>__mgr.setSkin(a[0],a[1])", [car,color]); pg.wait_for_timeout(200)
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
            wait_phase(pg,'run',25)
            sc = pg.evaluate("__mgr.scenes()")
            nm = '챔피언 스타디움' if scene=='daylight' else '사쿠라 스프링 그랑프리'
            hit = [s for s in sc if s['name']==nm][-1]
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", hit['a']+24); pg.wait_for_timeout(800)
            hdd = pg.evaluate("__mgr.hd()"); c3 = pg.evaluate("__mgr.car3d()")
            key = '%s-%s-%s' % (car, color, scene)
            pg.screenshot(path=str(SHOTS/('v53_car_%s.png' % key)))
            out[key] = {'spr':hdd.get('spr'), 'bake':c3.get('bake'), 'errs':errs}
            b.close()
    srv.shutdown()
    (ROOT/'probe_cars_v53.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])

if __name__ == '__main__':
    main()
