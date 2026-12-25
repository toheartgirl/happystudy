#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v52 이음새 재점검 — 390×844·320×568·740×360 에서 daylight-gp(챔피언)·sakura-spring-gp 화면 캡처."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v52')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9182'))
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

def shot(pw, bw, bh, car, color, scene, out, query=''):
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); errs=[]
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.add_init_script(SEED)
    pg.goto(BASE+query, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
    pg.evaluate("(a)=>__mgr.setSkin(a[0],a[1])", [car,color]); pg.wait_for_timeout(200)
    pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
    wait_phase(pg,'run',25)
    sc = pg.evaluate("__mgr.scenes()")
    hit = [s for s in sc if s['name']==scene]
    pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", hit[-1]['a']+24 if hit else 0)
    pg.wait_for_timeout(700)
    ld = pg.evaluate("window.__lastDraw"); hdd = pg.evaluate("__mgr.hd()")
    pg.screenshot(path=str(out))
    b.close()
    return {'scene':(ld or {}).get('scene'), 'hd':(ld or {}).get('hd'), 'band':hdd.get('band'), 'edgeBot':hdd.get('edgeBot'), 'errs':errs}

def main():
    srv = serve(); out = {}
    with sync_playwright() as pw:
        out['daylight_390'] = shot(pw, 390, 844, 'sports', 'red', '챔피언 스타디움', SHOTS/'seam_v52_daylight_390.png')
        out['daylight_320'] = shot(pw, 320, 568, 'sports', 'red', '챔피언 스타디움', SHOTS/'seam_v52_daylight_320.png')
        out['daylight_land'] = shot(pw, 740, 360, 'sports', 'red', '챔피언 스타디움', SHOTS/'seam_v52_daylight_land.png')
        out['sakura_390'] = shot(pw, 390, 844, 'catf1', 'pink', '사쿠라 스프링 그랑프리', SHOTS/'seam_v52_sakura_390.png')
        out['sakura_320'] = shot(pw, 320, 568, 'catf1', 'pink', '사쿠라 스프링 그랑프리', SHOTS/'seam_v52_sakura_320.png')
        out['sakura_land'] = shot(pw, 740, 360, 'catf1', 'pink', '사쿠라 스프링 그랑프리', SHOTS/'seam_v52_sakura_land.png')
    srv.shutdown()
    (ROOT/'probe_seam_v52.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
