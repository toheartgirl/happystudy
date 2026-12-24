#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 최종 대표 스크린샷 → /workspace/downloads/ (390×844 · 320×568 · 가로 740×360)."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v51')
DL = Path('/workspace/downloads'); DL.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8931'))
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

def open_page(pw, bw, bh, query=''):
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); logs=[]; bad=[]
    pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
    pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
    pg.add_init_script(SEED)
    pg.goto(BASE+query, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
    return b, pg, logs, bad

def jump_scene(pg, name, plus=24):
    sc = pg.evaluate("__mgr.scenes()")
    hit = [s for s in sc if s['name']==name]
    if not hit: return False
    pg.evaluate("(s)=>{ __mgr.jumpTo(s.a+%d); }" % plus, hit[-1])
    return True

def play_shot(pw, bw, bh, car, color, scene, out, freeze=True, query=''):
    b, pg, logs, bad = open_page(pw, bw, bh, query)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
    pg.evaluate("(a)=>{ __mgr.setSkin(a[0],a[1]); }", [car,color]); pg.wait_for_timeout(250)
    pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
    ok = wait_phase(pg,'run',25)
    hit = jump_scene(pg, scene, 24)
    pg.wait_for_timeout(1000)
    if freeze: pg.evaluate("__mgr.freeze(true)")
    pg.wait_for_timeout(350)
    st = pg.evaluate("__mgr.state()"); ld = pg.evaluate("window.__lastDraw") 
    pg.screenshot(path=str(out))
    info = {'ok':ok,'hit':hit,'scene':st.get('scene'),'hd':(ld or {}).get('hd'),'spr':pg.evaluate("__mgr.hd().spr"),
            'errs':[l for l in logs if 'PAGEERROR' in l or l.startswith('error')],'bad':bad[:3]}
    b.close()
    return info

def main():
    srv = serve()
    out = {}
    with sync_playwright() as pw:
        # 390 garage
        b, pg, logs, bad = open_page(pw, 390, 844)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(DL/'mr-v51-garage-390.png'))
        out['garage390'] = {'hero': pg.evaluate("__mgr.hd().hero"), 'src': pg.evaluate("__mgr.hd().heroSrc"), 'note': pg.evaluate("__mgr.hd().note"),
                            'errs':[l for l in logs if 'PAGEERROR' in l or l.startswith('error')], 'bad':bad[:3]}
        b.close()
        # 390 play 3 required + fireworks + fallback
        out['daylight-sports-390'] = play_shot(pw, 390, 844, 'sports', 'red', '챔피언 스타디움', DL/'mr-v51-play-daylight-sports-390.png')
        out['sunset-race-390'] = play_shot(pw, 390, 844, 'race', 'cyan', '노을 스타디움', DL/'mr-v51-play-sunset-race-390.png')
        out['rain-goldf1-390'] = play_shot(pw, 390, 844, 'goldf1', 'amber', '밤 스타디움', DL/'mr-v51-play-rain-goldf1-390.png')
        out['fireworks-goldf1-390'] = play_shot(pw, 390, 844, 'goldf1', 'amber', '불꽃 스타디움', DL/'mr-v51-play-fireworks-goldf1-390.png')
        out['hd0-fallback-390'] = play_shot(pw, 390, 844, 'sports', 'red', '챔피언 스타디움', DL/'mr-v51-hd0-fallback-390.png', query='?hd=0')
        # 320
        b, pg, logs, bad = open_page(pw, 320, 568)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(DL/'mr-v51-garage-320.png'))
        out['garage320'] = {'note': pg.evaluate("__mgr.hd().note"), 'errs':[l for l in logs if 'PAGEERROR' in l or l.startswith('error')], 'bad':bad[:3]}
        b.close()
        out['daylight-sports-320'] = play_shot(pw, 320, 568, 'sports', 'red', '챔피언 스타디움', DL/'mr-v51-play-daylight-sports-320.png')
        out['sunset-race-320'] = play_shot(pw, 320, 568, 'race', 'cyan', '노을 스타디움', DL/'mr-v51-play-sunset-race-320.png')
        # landscape 740x360
        b, pg, logs, bad = open_page(pw, 740, 360)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(900)
        pg.screenshot(path=str(DL/'mr-v51-garage-land.png'))
        out['garageLand'] = {'errs':[l for l in logs if 'PAGEERROR' in l or l.startswith('error')], 'bad':bad[:3]}
        b.close()
        out['daylight-sports-land'] = play_shot(pw, 740, 360, 'sports', 'red', '챔피언 스타디움', DL/'mr-v51-play-daylight-sports-land.png')
        out['sunset-race-land'] = play_shot(pw, 740, 360, 'race', 'cyan', '노을 스타디움', DL/'mr-v51-play-sunset-race-land.png')
        out['rain-goldf1-land'] = play_shot(pw, 740, 360, 'goldf1', 'amber', '밤 스타디움', DL/'mr-v51-play-rain-goldf1-land.png')
    srv.shutdown()
    (ROOT/'final_shots_v51.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1)[:3000])

if __name__ == '__main__':
    main()
