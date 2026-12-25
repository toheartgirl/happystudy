#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v52 최종 대표 스크린샷 → /workspace/downloads/ (390×844 · 320×568 · 가로 740×360)."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v52')
DL = Path('/workspace/downloads'); DL.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8932'))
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

def play_shot(pw, bw, bh, car, color, scene, out, query=''):
    b, pg, logs, bad = open_page(pw, bw, bh, query)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
    pg.evaluate("(a)=>{ __mgr.setSkin(a[0],a[1]); }", [car,color]); pg.wait_for_timeout(250)
    pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
    ok = wait_phase(pg,'run',25)
    hit = jump_scene(pg, scene, 24)
    pg.wait_for_timeout(1000)
    pg.evaluate("__mgr.freeze(true)")
    pg.wait_for_timeout(350)
    st = pg.evaluate("__mgr.state()"); ld = pg.evaluate("window.__lastDraw")
    pg.screenshot(path=str(out))
    info = {'ok':ok,'hit':hit,'scene':st.get('scene'),'hd':(ld or {}).get('hd'),'spr':pg.evaluate("__mgr.hd().spr"),
            'errs':[l for l in logs if 'PAGEERROR' in l or l.startswith('error')],'bad':bad[:3]}
    b.close()
    return info

def garage_shot(pw, bw, bh, out, pick_idx=1, scroll=False):
    b, pg, logs, bad = open_page(pw, bw, bh)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
    pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
    pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", pick_idx); pg.wait_for_timeout(900)
    if scroll:
        pg.evaluate("document.querySelector('#garageSheet .shBody').scrollTop = 99999"); pg.wait_for_timeout(500)
    pg.screenshot(path=str(out))
    info = {'hero': pg.evaluate("__mgr.hd().hero"), 'src': pg.evaluate("__mgr.hd().heroSrc"), 'note': pg.evaluate("__mgr.hd().note"),
            'errs':[l for l in logs if 'PAGEERROR' in l or l.startswith('error')], 'bad':bad[:3]}
    b.close()
    return info

def main():
    srv = serve()
    out = {}
    with sync_playwright() as pw:
        out['garage-cat3-390'] = garage_shot(pw, 390, 844, DL/'mr-v52-garage-cat3-390.png', 1)
        out['garage-bottom-390'] = garage_shot(pw, 390, 844, DL/'mr-v52-garage-bottom-390.png', 11, scroll=True)
        out['garage-cat3-320'] = garage_shot(pw, 320, 568, DL/'mr-v52-garage-cat3-320.png', 2)
        out['garage-cat3-land'] = garage_shot(pw, 740, 360, DL/'mr-v52-garage-cat3-land.png', 0)
        out['daylight-seam-390'] = play_shot(pw, 390, 844, 'sports', 'red', '챔피언 스타디움', DL/'mr-v52-play-daylight-seam-390.png')
        out['daylight-seam-320'] = play_shot(pw, 320, 568, 'sports', 'red', '챔피언 스타디움', DL/'mr-v52-play-daylight-seam-320.png')
        out['daylight-seam-land'] = play_shot(pw, 740, 360, 'sports', 'red', '챔피언 스타디움', DL/'mr-v52-play-daylight-seam-land.png')
        out['sakura-catf1-390'] = play_shot(pw, 390, 844, 'catf1', 'pink', '사쿠라 스프링 그랑프리', DL/'mr-v52-play-sakura-catf1-390.png')
        out['alpine-catf1-390'] = play_shot(pw, 390, 844, 'catf1', 'pink', '알프스 스노우 서킷', DL/'mr-v52-play-alpine-catf1-390.png')
        out['desert-catbubble-390'] = play_shot(pw, 390, 844, 'catbubble', 'cyan', '사막 스타디움', DL/'mr-v52-play-desert-catbubble-390.png')
        out['neon-cat-390'] = play_shot(pw, 390, 844, 'cat', 'pink', '네온 시티 그랑프리', DL/'mr-v52-play-neon-cat-390.png')
        out['rear-truck-390'] = play_shot(pw, 390, 844, 'truck', 'midnight', '챔피언 스타디움', DL/'mr-v52-play-rear-truck-390.png')
        out['rear-muscle-390'] = play_shot(pw, 390, 844, 'muscle', 'lime', '챔피언 스타디움', DL/'mr-v52-play-rear-muscle-390.png')
        out['rear-suv-390'] = play_shot(pw, 390, 844, 'suv', 'mint', '챔피언 스타디움', DL/'mr-v52-play-rear-suv-390.png')
        out['rear-coupe-390'] = play_shot(pw, 390, 844, 'coupe', 'red', '챔피언 스타디움', DL/'mr-v52-play-rear-coupe-390.png')
        out['hd0-fallback-390'] = play_shot(pw, 390, 844, 'sports', 'red', '챔피언 스타디움', DL/'mr-v52-hd0-fallback-390.png', query='?hd=0')
    srv.shutdown()
    (ROOT/'final_shots_v52.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1)[:3500])

if __name__ == '__main__':
    main()
