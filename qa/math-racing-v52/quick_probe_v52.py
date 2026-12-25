#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v52 빠른 점검 — 로드/버전/HD 키/차고 12종/스퍼트 8장면/고양이 카트 스킨."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v52')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9181'))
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
    srv = serve()
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; bad=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:220]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        out['ver'] = pg.evaluate("__mgr.version()")
        for _ in range(30):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=26 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        out['hd'] = {'on':hd['on'], 'L':hd['L'], 'keys':len(hd['rdy']), 'bad':[k for k,v in hd['rdy'].items() if v is not True]}
        out['presets'] = pg.evaluate("__mgr.presetCount ? __mgr.presetCount() : __mgr.biomes().length")
        out['biomes_tail'] = pg.evaluate("__mgr.biomes().slice(-8).map(b=>b.label)")
        out['garage_cars'] = pg.evaluate("__mgr.garage().cars.map(c=>c.id+':'+c.unlocked+':'+c.colors+'/'+c.colorsMax)")
        # 차고 카드
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
        out['cards'] = pg.evaluate("""()=>{ const cc=document.getElementById('carChips'); return {cls:cc.className, n:cc.children.length,
            imgs:[...cc.querySelectorAll('.hdThumbImg')].map(i=>({src:i.getAttribute('src'), nw:i.naturalWidth})),
            labels:[...cc.querySelectorAll('.carLb')].map(e=>e.textContent.trim())}; }""")
        out['cards']['imgs_ok'] = sum(1 for i in out['cards']['imgs'] if i['nw']>0)
        out['cards']['imgs'] = [i['src'] for i in out['cards']['imgs']]
        for idx in (0,1,2):
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(600)
            h = pg.evaluate("__mgr.hd()")
            im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
            out['cat%d'%idx] = {'hero':h['hero'], 'src':im['src'], 'nw':im['nw'], 'disp':im['disp'], 'note':h['note'], 'badge':h['badge']}
            pg.screenshot(path=str(SHOTS/('probe_cat%d_garage_390.png'%idx)))
        # 차고 열고 닫은 뒤 주행
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        pg.evaluate("__mgr.setSkin('catf1','pink')"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        out['run'] = wait_phase(pg,'run',25)
        sc = pg.evaluate("__mgr.scenes()")
        out['scenes_tail'] = [s['name'] for s in sc[-9:]]
        out['scenes_n'] = len(sc)
        # 각 스타디움 장면에서 lastDraw 확인
        res = {}
        for nm in ['알프스 스노우 서킷','사쿠라 스프링 그랑프리','사막 스타디움','노을 스타디움','네온 시티 그랑프리','밤 스타디움','불꽃 스타디움','챔피언 스타디움']:
            hit = [s for s in sc if s['name']==nm]
            if not hit: res[nm] = 'MISSING'; continue
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", hit[-1]['a']+24); pg.wait_for_timeout(500)
            ld = pg.evaluate("window.__lastDraw"); hdd = pg.evaluate("__mgr.hd()")
            res[nm] = {'scene':(ld or {}).get('scene'), 'hd':(ld or {}).get('hd'), 'drawn':hdd['drawn'], 'spr':hdd['spr'], 'band':hdd.get('band'), 'edgeBot':hdd.get('edgeBot')}
            pg.screenshot(path=str(SHOTS/('probe_%s_390.png'%nm.replace(' ',''))))
        out['stadium'] = res
        out['errs'] = [l for l in logs if 'PAGEERROR' in l or l.startswith('error')]
        out['bad'] = bad[:5]
        b.close()
    srv.shutdown()
    (ROOT/'quick_probe_v52.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1)[:6000])

if __name__ == '__main__':
    main()
