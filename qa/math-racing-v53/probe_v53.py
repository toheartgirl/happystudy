#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v53 1차 점검 — 로드/키 35/스퍼트 11연전 + HD 경기장 11종 스크린샷(세로 390 band)."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v53')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9311'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"

SPRINT = ['알프스 스노우 서킷','사쿠라 스프링 그랑프리','산호 해안 그랑프리','정글 유적 서킷','사막 스타디움','노을 스타디움',
          '네온 시티 그랑프리','화산 야간 그랑프리','밤 스타디움','은하 아레나','불꽃 스타디움','챔피언 스타디움']
BG = {'알프스 스노우 서킷':'alpine-snow-gp','사쿠라 스프링 그랑프리':'sakura-spring-gp','산호 해안 그랑프리':'coral-coast-gp',
      '정글 유적 서킷':'jungle-ruin-gp','사막 스타디움':'desert-stadium','노을 스타디움':'sunset-gp','네온 시티 그랑프리':'neon-city-gp',
      '화산 야간 그랑프리':'volcano-night-gp','밤 스타디움':'rain-night-gp','은하 아레나':'galaxy-arena-gp','불꽃 스타디움':'rain-night-gp',
      '챔피언 스타디움':'daylight-gp'}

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
    bw, bh = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) >= 3 else (390, 844)
    tag = sys.argv[3] if len(sys.argv) >= 4 else '390'
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; bad=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        out['ver'] = pg.evaluate("__mgr.version()")
        out['presets'] = pg.evaluate("__mgr.presetCount()")
        hd=None
        for _ in range(40):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=35 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        out['hd'] = {'on':hd['on'],'L':hd['L'],'keys':len(hd['rdy']),'bad':[k for k,v in hd['rdy'].items() if v is not True]}
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        out['run'] = wait_phase(pg,'run',25)
        sc = pg.evaluate("__mgr.scenes()")
        out['tail'] = [s['name'] for s in sc[-13:]]
        res = {}
        for nm in SPRINT:
            hit = [s for s in sc if s['name']==nm]
            if not hit: res[nm]='MISSING'; continue
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", hit[-1]['a']+24); pg.wait_for_timeout(800)
            ld = pg.evaluate("window.__lastDraw"); hdd = pg.evaluate("__mgr.hd()")
            res[nm] = {'a':(ld or {}).get('hd'),'band':hdd.get('band'),'ground':hdd.get('ground'),'cut':hdd.get('cut'),'hY':hdd.get('hY'),'spr':hdd.get('spr')}
            pg.screenshot(path=str(SHOTS/('v53_%s_%s.png'%(BG[nm], tag))))
        out['stadium'] = res
        out['errs'] = [l for l in logs if 'PAGEERROR' in l or l.startswith('error')]
        out['bad'] = bad[:5]
        b.close()
    srv.shutdown()
    (ROOT/('probe_v53_%s.json'%tag)).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1)[:5000])

if __name__ == '__main__':
    main()
