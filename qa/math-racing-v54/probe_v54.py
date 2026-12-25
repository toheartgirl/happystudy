#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v54 빠른 탐침 — v54 로드 · 콘솔 오류 · 극장 시트 · 포스터 12장 · 플레이어 재생 · 피트 스톱 인트로."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v54')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9301'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = ['--single-process', '--no-zygote', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
        '--js-flags=--single-threaded', '--mute-audio', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

def main():
    srv = serve()
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs = []; bad = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-60:])) if r.status >= 400 else None)
        pg.add_init_script("try{localStorage.setItem('mdr_tut_seen','1');}catch(e){}")
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        out['ver'] = pg.evaluate("__mgr.version()")
        out['videos'] = pg.evaluate("__mgr.videoCount()")
        out['homeBtn'] = pg.evaluate("""()=>{ const b=document.getElementById('theatreBtn'); if(!b) return null; const r=b.getBoundingClientRect(); return {t:Math.round(r.top),l:Math.round(r.left),w:Math.round(r.width),h:Math.round(r.height),txt:b.innerText.replace(/\\s+/g,' ')}; }""")
        pg.screenshot(path=str(SHOTS / 'probe_home.png'))
        # 극장 열기
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(900)
        th = pg.evaluate("__mgr.theatre()")
        out['theatre_pit'] = {k: th[k] for k in ('open', 'tab', 'count', 'now', 'nowShown', 'sub', 'mini')}
        out['theatre_pit_cards'] = [(c['id'], c['name'], c['dur'], c['form'], c['ans'], c['imgOk'], c['imgNw'], c['pick'], c['pickOn']) for c in th['cards']]
        pg.screenshot(path=str(SHOTS / 'probe_theatre_pit.png'))
        pg.evaluate("document.getElementById('thTabTrack').click()"); pg.wait_for_timeout(900)
        th2 = pg.evaluate("__mgr.theatre()")
        out['theatre_track'] = {k: th2[k] for k in ('open', 'tab', 'count', 'nowShown')}
        out['theatre_track_cards'] = [(c['id'], c['name'], c['dur'], c['form'], c['ans'], c['imgOk']) for c in th2['cards']]
        pg.screenshot(path=str(SHOTS / 'probe_theatre_track.png'))
        # 플레이어
        pg.evaluate("document.querySelector('#thList .vCard .vOpen').click()"); pg.wait_for_timeout(2500)
        pl = pg.evaluate("__mgr.player()")
        out['player'] = pl
        pg.screenshot(path=str(SHOTS / 'probe_player.png'))
        pg.evaluate("__mgr.toggleVideoSound()"); pg.wait_for_timeout(200)
        out['sound_off'] = pg.evaluate("__mgr.player()")['muted']
        pg.evaluate("__mgr.toggleVideoSound()"); pg.wait_for_timeout(200)
        out['sound_on'] = pg.evaluate("__mgr.player()")['muted']
        nid = pg.evaluate("__mgr.nextVideo()"); pg.wait_for_timeout(2000)
        out['next'] = (nid, pg.evaluate("__mgr.player()")['title'], pg.evaluate("__mgr.player()")['readyState'])
        pg.evaluate("__mgr.closeVideo()"); pg.wait_for_timeout(300)
        out['closed'] = pg.evaluate("__mgr.player()")['open']
        # 피트 테마 선택
        pg.evaluate("__mgr.pickPit('pit-holo')"); pg.wait_for_timeout(200)
        out['pick'] = pg.evaluate("__mgr.pitTheme()")
        pg.evaluate("document.getElementById('theatreClose').click()"); pg.wait_for_timeout(300)
        # 피트 스톱 인트로
        pg.evaluate("__mgr.start()"); pg.wait_for_timeout(500)
        out['pit_after_500ms'] = pg.evaluate("__mgr.pitIntro()")
        pg.screenshot(path=str(SHOTS / 'probe_pitintro.png'))
        pg.wait_for_timeout(1500)
        out['pit_after_2000ms'] = pg.evaluate("__mgr.pitIntro()")
        pg.evaluate("__mgr.skipPit()"); pg.wait_for_timeout(300)
        out['after_skip'] = (pg.evaluate("__mgr.state()")['phase'], pg.evaluate("__mgr.pitIntro()")['on'])
        pg.wait_for_timeout(2500)
        out['after_skip_2'] = pg.evaluate("__mgr.state()")['phase']
        out['logs'] = [l for l in logs if l.startswith('error') or 'PAGEERROR' in l]
        out['bad'] = bad
        b.close()
    srv.shutdown()
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
