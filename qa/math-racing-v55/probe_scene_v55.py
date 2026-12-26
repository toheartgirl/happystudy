#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v55 시각 프로브 — (1) 차고 오리지널 9대 히어로 (2) 벚꽃 흩날리는 빌딩숲 HD 장면 (3) 터널 프리셋 HD 장면 (4) 일반 비경기장 장면."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v55')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 9392
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');}catch(e){}"

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def wait_phase(pg, ph, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase') == ph: return True
        pg.wait_for_timeout(100)
    return False

def main():
    srv = serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs = []; bad = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status >= 400 else None)
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        for _ in range(50):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy']) >= 35 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        print('hd loaded', len(hd['rdy']), all(hd['rdy'].values()))
        # 1) 차고 히어로 9대
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
        for _ in range(30):
            if pg.evaluate("[...document.querySelectorAll('#carChips .hdThumbImg')].every(i=>i.complete&&i.naturalWidth>0)"): break
            pg.wait_for_timeout(150)
        heroes = []
        for idx in range(3, 12):
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(450)
            h = pg.evaluate("__mgr.hd()")
            im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
            nm = pg.evaluate("document.getElementById('carName').textContent")
            heroes.append((idx, nm, im['src'], im['nw'], im['disp'], h['note']))
            if idx == 3: pg.screenshot(path=str(SHOTS / 'v55_garage_truck.png'))
            if idx == 8: pg.screenshot(path=str(SHOTS / 'v55_garage_sports.png'))
            if idx == 11: pg.screenshot(path=str(SHOTS / 'v55_garage_goldf1.png'))
        for h in heroes: print('hero', h)
        pg.screenshot(path=str(SHOTS / 'v55_garage_last.png'))
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)

        # 2) 레이스 시작 → 장면 목록
        def start_race():
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
            ok = wait_phase(pg, 'run', 25)
            return ok
        def to_seg(seg):
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg)
            pg.wait_for_timeout(650)
        def find_and_shoot(target_name, tag, tries=60, pred=None):
            for tr in range(tries):
                start_race()
                sc = pg.evaluate("__mgr.scenes()")
                hit = [s for s in sc if (s['name'] == target_name if pred is None else pred(s))]
                if hit:
                    seg = hit[0]['a'] + 26
                    to_seg(seg)
                    ld = pg.evaluate("window.__lastDraw")
                    hdd = pg.evaluate("__mgr.hd()")
                    diag = pg.evaluate("(s)=>__mgr.diag(s)", seg)
                    pg.screenshot(path=str(SHOTS / ('v55_%s.png' % tag)))
                    return {'try': tr + 1, 'scene': hit[0]['name'], 'seg': seg, 'lastDraw': ld, 'hd': {k: hdd[k] for k in ('drawn','info','hY','cut','ground','spr')}, 'diag': diag, 'scenes': [s['name'] for s in sc]}
                pg.evaluate("__mgr.home()"); pg.wait_for_timeout(400)
            return None
        res = {}
        res['sakura_city'] = find_and_shoot('벚꽃 흩날리는 빌딩숲', 'sakura_city')
        print('sakura_city:', json.dumps(res['sakura_city'], ensure_ascii=False)[:600] if res['sakura_city'] else None)
        if res['sakura_city']:
            to_seg(res['sakura_city']['seg'])
            pg.screenshot(path='/workspace/downloads/mr-v55-sakura-city-fix-390.png')
        # 터널 패밀리 장면
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(400)
        res['tunnel'] = find_and_shoot(None, 'tunnel_scene', tries=80, pred=lambda s: s['fam'] == 'tunnel')
        print('tunnel:', json.dumps(res['tunnel'], ensure_ascii=False)[:600] if res['tunnel'] else None)
        # 일반 비경기장 장면 (첫 장면)
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(400)
        res['first'] = find_and_shoot(None, 'first_scene', tries=5, pred=lambda s: s['fam'] not in ('stadium',))
        print('first:', json.dumps(res['first'], ensure_ascii=False)[:500] if res['first'] else None)
        print('bad', bad[:5]); print('errs', [l for l in logs if 'PAGEERROR' in l or l.startswith('error')][:5])
        (ROOT / 'probe_scene_v55.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
