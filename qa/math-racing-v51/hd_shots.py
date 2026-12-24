#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 HD 통합 화면 캡처 — 차고 · HD 경기장 3종 주행 · 뷰포트별 · 폴백."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v51')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8931'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
      '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

def wait_phase(pg, ph, timeout=25):
    t0=time.time()
    while time.time()-t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

SEED = """
(function(){
  try{
    var LV=['stat.racesFinished','120']; localStorage.setItem(LV[0],LV[1]);
    localStorage.setItem('stat.totalSolved','2000'); localStorage.setItem('stat.bestCombo','80'); localStorage.setItem('stat.perfectRuns','5');
    localStorage.setItem('mdr_tut_seen','1');
  }catch(e){}
})();
"""

def open_page(pw, bw, bh, query=''):
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); logs=[]; bad=[]
    pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
    pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
    pg.add_init_script(SEED)
    pg.goto(BASE+query, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(800)
    return b, ctx, pg, logs, bad

def jump_scene(pg, name, plus=20):
    sc = pg.evaluate("__mgr.scenes()")
    hit = None
    for s in sc:
        if s['name']==name: hit = s
    if not hit: return False
    pg.evaluate("(s)=>{ __mgr.jumpTo(s.a+%d); }" % plus, hit)
    return True

def main():
    srv = serve()
    with sync_playwright() as pw:
        # ---------- 390 garage
        b, ctx, pg, logs, bad = open_page(pw, 390, 844)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(SHOTS/'v51_garage_cat_390.png'))
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(SHOTS/'v51_garage_sports_390.png'))
        print('garage hd:', json.dumps(pg.evaluate("__mgr.hd()"), ensure_ascii=False)[:400], flush=True)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[6].click()"); pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS/'v51_garage_race_390.png'))
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[9].click()"); pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS/'v51_garage_goldf1_390.png'))
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[0].click()"); pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS/'v51_garage_cat2_390.png'))
        print('logs', logs[-4:], 'bad', bad[:5], flush=True)
        b.close()

        # ---------- 390 play each stadium
        for (car,color,scene,tag) in [('sports','red','챔피언 스타디움','daylight-sports'),
                                      ('race','cyan','노을 스타디움','sunset-race'),
                                      ('goldf1','amber','밤 스타디움','rain-goldf1'),
                                      ('goldf1','amber','불꽃 스타디움','fireworks-goldf1'),
                                      ('sports','orange','챔피언 스타디움','daylight-sports-orange')]:
            b, ctx, pg, logs, bad = open_page(pw, 390, 844)
            pg.evaluate("(a)=>{ __mgr.setSkin(a[0],a[1]); }", [car,color]); pg.wait_for_timeout(300)
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
            ok = wait_phase(pg,'run',25)
            sc = pg.evaluate("__mgr.scenes()")
            names = [s['name'] for s in sc[-5:]]
            hit = jump_scene(pg, scene, 24)
            pg.wait_for_timeout(1300)
            st = pg.evaluate("__mgr.state()"); ld = pg.evaluate("window.__lastDraw")
            print(tag, 'run',ok,'jump',hit,'names',names,'scene',st.get('scene'),'hd', (ld or {}).get('hd'), flush=True)
            pg.screenshot(path=str(SHOTS/('v51_play_%s_390.png' % tag)))
            errs=[l for l in logs if 'PAGEERROR' in l or l.startswith('error')]
            if errs or bad: print('  ERR', errs[:3], bad[:3], flush=True)
            b.close()

        # ---------- 320 garage + play; 740x360 garage + play
        for (bw,bh,tag) in [(320,568,'p320'),(740,360,'land')]:
            b, ctx, pg, logs, bad = open_page(pw, bw, bh)
            pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
            pg.screenshot(path=str(SHOTS/('v51_garage_%s.png' % tag)))
            pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(600)
            pg.screenshot(path=str(SHOTS/('v51_garage_sports_%s.png' % tag)))
            pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
            wait_phase(pg,'run',25)
            jump_scene(pg, '챔피언 스타디움', 24); pg.wait_for_timeout(1200)
            pg.screenshot(path=str(SHOTS/('v51_play_daylight_%s.png' % tag)))
            jump_scene(pg, '노을 스타디움', 24); pg.wait_for_timeout(1200)
            pg.screenshot(path=str(SHOTS/('v51_play_sunset_%s.png' % tag)))
            print(tag, 'hd', pg.evaluate("__mgr.hd().rdy") and 'ok', 'bad', bad[:3], flush=True)
            b.close()

        # ---------- ?hd=0 fallback
        b, ctx, pg, logs, bad = open_page(pw, 390, 844, '?hd=0')
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
        pg.screenshot(path=str(SHOTS/'v51_hd0_garage_390.png'))
        print('hd0 hd:', pg.evaluate("__mgr.hd().on"), flush=True)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25); jump_scene(pg, '챔피언 스타디움', 24); pg.wait_for_timeout(1000)
        pg.screenshot(path=str(SHOTS/'v51_hd0_play_stadium_390.png'))
        print('hd0 state', pg.evaluate("__mgr.state()")['scene'], (pg.evaluate("window.__lastDraw") or {}).get('hd'), flush=True)
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
