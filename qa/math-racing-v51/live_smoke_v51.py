#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 라이브 스모크 — 공개 PWA(GitHub Pages)에서 v51·HD 로더·차고 쇼룸·HD 경기장 주행·콘솔 오류 0 확인."""
import os, sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v51')
DL = Path('/workspace/downloads')
BASE = 'https://toheartgirl.github.io/happystudy/math-racing/'
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"

def wait_phase(pg, ph, timeout=25):
    t0=time.time()
    while time.time()-t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

def main():
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; bad=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:220]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
        pg.on('requestfailed', lambda r: bad.append(('FAILED', r.url[-70:], str(r.failure)[:60])))
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=90000); pg.wait_for_timeout(1200)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(800)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        out['version'] = pg.evaluate("__mgr.version()")
        for _ in range(25):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=15 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(250)
        out['hd'] = {'on':hd['on'], 'L':hd['L'], 'keys':len(hd['rdy']), 'allTrue': len(hd['rdy'])==15 and all(hd['rdy'].values())}
        # 차고
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(900)
        h = pg.evaluate("__mgr.hd()")
        im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src'), nw:i.naturalWidth};})()")
        out['garage'] = {'hero':h['hero'], 'src':im['src'], 'nw':im['nw'], 'note':h['note'], 'badge':h['badge']}
        pg.screenshot(path=str(DL/'mr-v51-live-garage-390.png'))
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        # 주행 — 챔피언 스타디움(주간) 스포츠 레드
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        out['run'] = wait_phase(pg,'run',30)
        sc = pg.evaluate("__mgr.scenes()")
        out['tail'] = [s['name'] for s in sc[-4:]]
        chp = [s for s in sc if s['name']=='챔피언 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeRun(s); __mgr.freeze(true); }", chp['a']+24); pg.wait_for_timeout(900)
        ld = pg.evaluate("window.__lastDraw")
        out['champion'] = {'scene':(ld or {}).get('scene'), 'hd':(ld or {}).get('hd'), 'spr':pg.evaluate("__mgr.hd().spr")}
        pg.screenshot(path=str(DL/'mr-v51-live-play-daylight-390.png'))
        # 노을 스타디움
        sn = [s for s in sc if s['name']=='노을 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", sn['a']+24); pg.wait_for_timeout(800)
        ld2 = pg.evaluate("window.__lastDraw")
        out['sunset'] = {'scene':(ld2 or {}).get('scene'), 'hd':(ld2 or {}).get('hd')}
        pg.screenshot(path=str(DL/'mr-v51-live-play-sunset-390.png'))
        out['errors'] = [l for l in logs if 'PAGEERROR' in l or l.startswith('error')][:5]
        out['bad'] = bad[:5]
        b.close()
    (ROOT/'live_smoke_v51.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    ok = out['version']=='v51' and out['hd']['allTrue'] and out['garage']['hero'] and out['garage']['nw']>0 and out['run'] and out['champion']['hd'] and out['sunset']['hd'] and out['errors']==[] and out['bad']==[]
    print('LIVE_SMOKE_V51_OK' if ok else 'LIVE_SMOKE_V51_FAIL')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
