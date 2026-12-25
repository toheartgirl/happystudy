#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v54 보조 탐침 — 안드로이드 뒤로가기(플레이어 닫기 · 피트 인트로 건너뛰기) · tester.html v54 로드."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v54')
PORT = int(os.environ.get('PORT', '9311'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = ['--single-process', '--no-zygote', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu',
        '--js-flags=--single-threaded', '--mute-audio', '--enable-unsafe-swiftshader',
        '--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def main():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        pg.add_init_script("try{localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','1');localStorage.setItem('cfg.pitTheme','pit-holo');}catch(e){}")
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        # 뒤로가기: 시트 → 플레이어 → 뒤로가기 닫기 → 시트 → 뒤로가기 닫기
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.querySelector('#thList .vCard[data-id=\"pit-white\"] .vOpen').click()"); pg.wait_for_timeout(900)
        s1 = pg.evaluate("({pl:__mgr.player().open, th:__mgr.theatre().open})")
        pg.go_back(); pg.wait_for_timeout(600)
        s2 = pg.evaluate("({pl:__mgr.player().open, th:__mgr.theatre().open, scr:document.body.getAttribute('data-screen')})")
        pg.go_back(); pg.wait_for_timeout(600)
        s3 = pg.evaluate("({pl:__mgr.player().open, th:__mgr.theatre().open, scr:document.body.getAttribute('data-screen')})")
        out['back_player'] = {'open1': s1, 'afterBack1': s2, 'afterBack2': s3}
        # 뒤로가기: 피트 스톱 인트로 → 건너뛰고 카운트다운
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        pg.wait_for_timeout(700)
        i1 = pg.evaluate("({on:__mgr.pitIntro().on, ph:__mgr.state().phase})")
        pg.go_back(); pg.wait_for_timeout(500)
        i2 = pg.evaluate("({on:__mgr.pitIntro().on, ph:__mgr.state().phase})")
        out['back_pitintro'] = {'before': i1, 'after': i2}
        out['logs'] = [l for l in logs if 'PAGEERROR' in l or l.startswith('error')]
        b.close()
        # tester.html
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs2 = []
        pg.on('console', lambda m: logs2.append(m.type + ': ' + m.text[:200]))
        pg.on('pageerror', lambda e: logs2.append('PAGEERROR: ' + str(e)[:300]))
        pg.goto(BASE + 'tester.html', wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        tv = pg.evaluate("({ver:__mgr.version(), tester:!!window.__TESTER, n:__mgr.videoCount()})")
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(800)
        tt = pg.evaluate("__mgr.theatre()")
        pg.evaluate("document.querySelector('#thList .vCard[data-id=\"pit-holo\"] .vOpen').click()"); pg.wait_for_timeout(1500)
        tp = pg.evaluate("__mgr.player()")
        out['tester'] = {'info': tv, 'theatreOpen': tt['open'], 'cards': tt['count'], 'player': {k: tp[k] for k in ('id', 'open', 'readyState', 'paused')}, 'logs': [l for l in logs2 if 'PAGEERROR' in l or l.startswith('error')]}
        b.close()
    srv.shutdown()
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
