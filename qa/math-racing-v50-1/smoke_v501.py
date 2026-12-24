#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v50.1 — 응용(app) 도전(free) 플레이 스모크.
첫 게이트가 할인 문제인 판을 찾을 때까지(최대 40판) 무한연습 응용·도전 판을 시작해
새 1단계 할인 문제(정가 P원, D% 할인하면 얼마)를 띄우고, 오답을 눌러 해설·오답 라벨까지 확인한 뒤
390×844(dpr2) 스크린샷을 downloads/mr-v501-discount-390.png 로 저장한다."""
import os, json, time, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50-1')
SHOT = Path('/workspace/downloads/mr-v501-discount-390.png')
PORT = int(os.environ.get('PORT', '9021'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)

def wait_phase(pg, ph, timeout=15):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("__mgr.state().phase") == ph: return True
        pg.wait_for_timeout(100)
    return False

with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); logs = []
    pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
    pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
    pg.evaluate("__mgr.setCourse('free')"); pg.wait_for_timeout(200)

    found = None; tries = 0
    for tries in range(1, 41):
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("__mgr.home()"); pg.wait_for_timeout(350)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='app'; c.level='chal'; c.speed='mid'; c.course='free'; __mgr.start(); }")
        ok = wait_phase(pg, 'run', 15)
        pg.wait_for_timeout(420)
        cur = pg.evaluate("__mgr.cur()")
        if ok and cur:
            import re
            txt = re.sub(r'<[^>]+>', '', cur['expr'])
            if '할인' in txt:
                found = cur; break
        pg.evaluate("try{__mgr.home();}catch(e){}"); pg.wait_for_timeout(250)
    assert found, 'no discount gate in 40 tries'

    qtext = found['expr']
    ans = found['ansText']; choices = found['choicesText']; mis = found['mis']
    # 오답 하나(가능하면 '할인액만' 라벨이 붙은 보기)를 눌러 해설·라벨까지 보여 준다
    target = None
    for i, m in enumerate(mis or []):
        if m and '할인액' in (m.get('ko') or ''): target = i; break
    if target is None:
        for i, m in enumerate(mis or []):
            if m: target = i; break
    if target is not None:
        pg.evaluate("(i)=>__mgr.wrongAt(i)", target)
        pg.wait_for_timeout(450)
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOT))
    shot_state = pg.evaluate("""()=>{ const g=document.getElementById('gateTip'), q=document.getElementById('qBanner'), a=document.getElementById('ansPanel');
      const R=e=>{const r=e.getBoundingClientRect(); return {t:Math.round(r.top), b:Math.round(r.bottom), l:Math.round(r.left), r:Math.round(r.right)};};
      const gr=g.getBoundingClientRect(), ar=a.getBoundingClientRect();
      return { tipShown:getComputedStyle(g).display!=='none', tip:(g.innerText||'').replace(/\\s+/g,' ').slice(0,260), q:(q.innerText||'').replace(/\\s+/g,' ').slice(0,160), ans:(a.innerText||'').replace(/\\s+/g,' ').slice(0,120), tipOverlapPx: Math.max(0, Math.round(Math.min(gr.bottom,ar.bottom)-Math.max(gr.top,ar.top))), docW:document.documentElement.scrollWidth, iw:innerWidth, ver:__mgr.version() }; }""")
    st = pg.evaluate("__mgr.state()")
    out = {'tries': tries, 'question': qtext, 'ansText': ans, 'choicesText': choices, 'mis': mis,
           'why': found.get('why'), 'whyEn': found.get('whyEn'), 'clickedWrongIndex': target,
           'tip': shot_state, 'state': {k: st.get(k) for k in ['screen','phase','gate','course','speedMode','combo','wrongs','pen']},
           'shot': str(SHOT), 'shot_size': os.path.getsize(SHOT)}
    (ROOT / 'smoke_v501.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1)[:2500])
    print('console errors:', [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l])
    b.close()
srv.shutdown()
