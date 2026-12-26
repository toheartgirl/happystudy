#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v56 오프라인 확인 — SW(math-racing-v57) 프리캐시 64개(HD M 23 + 후면 12 포함) 적재 → 오프라인 재로드 → v56·HD 35키·경기장 렌더."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v57')
SHOTS = ROOT / 'shots'
PORT = int(os.environ.get('PORT', '9292'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.tutSeen','1');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"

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
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; perr=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: perr.append(str(e)[:300]))
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        # SW 준비 + 프리캐시 완료 대기
        sw_info = pg.evaluate("""async () => {
            const reg = await navigator.serviceWorker.ready;
            for (let i=0;i<80;i++){
                const keys = await caches.keys();
                if (keys.indexOf('math-racing-v57')>=0){
                    const c = await caches.open('math-racing-v57');
                    const reqs = await c.keys();
                    if (reqs.length >= 64) return {sw: !!reg.active, cache: 'math-racing-v57', entries: reqs.length, urls: reqs.map(r=>r.url.split('/math-racing/').pop()).filter(u=>u.indexOf('hd/')===0)};
                }
                await new Promise(r=>setTimeout(r, 250));
            }
            const keys = await caches.keys();
            const c = await caches.open('math-racing-v57'); const reqs = await c.keys();
            return {sw: !!reg.active, cache: keys, entries: reqs.length, urls: reqs.map(r=>r.url.split('/math-racing/').pop()).filter(u=>u.indexOf('hd/')===0)};
        }""")
        out['service_worker'] = sw_info.get('cache') if isinstance(sw_info.get('cache'), str) else 'missing'
        out['cache_entries_total'] = sw_info.get('entries')
        out['hd_precached'] = len(sw_info.get('urls') or [])
        out['hd_list'] = sorted(sw_info.get('urls') or [])
        # 오프라인 전환 후 재로드
        ctx.set_offline(True)
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        ver = pg.evaluate("__mgr.version()")
        for _ in range(30):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=35 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        out['offline_reload'] = {'ver': ver, 'hd': hd['on'], 'rdy': sum(1 for v in hd['rdy'].values() if v is True)}
        # 오프라인 주행 → 챔피언 스타디움
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        sc = pg.evaluate("__mgr.scenes()")
        out['offline_sprint_tail'] = [s['name'] for s in sc[-4:]]
        chp = [s for s in sc if s['name']=='챔피언 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", chp['a']+24); pg.wait_for_timeout(800)
        ld = pg.evaluate("window.__lastDraw")
        out['offline_stadium_lastDraw'] = {'scene': (ld or {}).get('scene'), 'hd': (ld or {}).get('hd')}
        pg.screenshot(path=str(SHOTS/'v57_offline_stadium.png'))
        out['pageerrors'] = perr
        out['shot'] = 'shots/v57_offline_stadium.png'
        b.close()
    srv.shutdown()
    (ROOT/'offline_check_v57.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    ok = out['service_worker']=='math-racing-v57' and out['cache_entries_total']>=64 and out['hd_precached']==35 and out['offline_reload'].get('ver')=='v57' and out['offline_reload']['rdy']==35 and (out['offline_stadium_lastDraw'].get('hd') or {}).get('a')=='daylight-gp' and out['pageerrors']==[]
    print('OFFLINE_V55_OK' if ok else 'OFFLINE_V53_FAIL')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
