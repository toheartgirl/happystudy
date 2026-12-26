#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v39.1 피클 미니앱 사본 스모크 — 390×844: 來·從·坐 상세 从(좇을 종) · 苦盡甘來 상세/퀴즈 래(來) · 🧪 리모컨 유지 · 좆 0 · 콘솔 오류 0"""
import functools, http.server, socketserver, threading
PORT = 8965


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright  # noqa: E402
BASE = f'http://127.0.0.1:{PORT}/mini-apps/hanja-chinese/index.html'
OUT = '/workspace/downloads/'

with sync_playwright() as p:
    b = p.chromium.launch(args=['--disable-dev-shm-usage'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')
    pg = ctx.new_page(); pg.set_default_timeout(20000); errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(800)
    pg.evaluate("()=>{const b=document.getElementById('tsEnter'); if(b) b.click();}"); pg.wait_for_timeout(450)
    ver = pg.evaluate("() => ({ v: window.__hanjaApp.appVersion, remote: typeof window.__hjTestRemote, bad: document.documentElement.outerHTML.indexOf('좆') })")
    print('ver/remote:', ver)
    dets = {}
    for ch in ['來', '從', '坐']:
        pg.evaluate("(c)=>window.__hanjaApp.openHanja(c)", ch); pg.wait_for_timeout(420)
        dets[ch] = pg.evaluate("""() => { const s = document.getElementById('sheetBody'); const t = s.innerText;
          const q = (sel) => (s.querySelector(sel) || {}).innerText || '';
          return { comp: q('.ycomp'), origin: q('.yorigin'), tip: q('.ytip'), bad: t.indexOf('좆') !== -1 || /undefined|null/.test(t) }; }""")
        if ch == '來':
            pg.screenshot(path=OUT + 'hanja-v391-mini-lai-390x844.png')
        pg.evaluate("()=>window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(180)
    print('dets:', {k: (v['comp'][:40], v['bad']) for k, v in dets.items()})
    pg.evaluate("()=>window.__hanjaApp.setTab('idiom')"); pg.wait_for_timeout(500)
    idm = pg.evaluate("""() => { const c = [...document.querySelectorAll('#iList .icard')].find((x) => ((x.querySelector('.igas .t') || {}).innerText || '').trim() === '苦盡甘來');
      if (!c) return null; c.scrollIntoView({ block: 'center' }); const t = (c.querySelector('.itip') || {}).innerText || ''; return { tip: t, bad: c.innerText.indexOf('내(來)') !== -1 }; }""")
    print('kujin detail tip:', idm)
    pg.evaluate("()=>window.__hanjaApp.setTab('quiz')"); pg.wait_for_timeout(250)
    pg.evaluate("()=>window.__hanjaApp.startRound(['i::苦盡甘來::idiom'],{weak:false})"); pg.wait_for_timeout(400)
    pg.evaluate("()=>{const Q=window.__hanjaApp.quiz,q=Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct===0?1:0].click();}"); pg.wait_for_timeout(450)
    fb = pg.evaluate("""()=>{const fb=document.getElementById('qFb'); return {tip:(fb.querySelector('.fd-tip')||{}).innerText||'', story:(fb.querySelector('.fd-story')||{}).innerText||'', over:fb.scrollWidth-fb.clientWidth};}""")
    print('kujin quiz:', fb)
    pg.screenshot(path=OUT + 'hanja-v391-mini-kujin-390x844.png')
    print('errs', errs[:3])
    ok = (ver['v'] == 'v39.1' and ver['remote'] in ('object', 'function') and ver['bad'] == -1
          and all('从(좇을 종)' in d['comp'] and not d['bad'] for d in dets.values())
          and '从(좇을 종)' in dets['從']['origin'] and '从(좇을 종)' in dets['從']['tip']
          and '从(좇을 종)' in dets['坐']['origin'] and '从(좇을 종)' in dets['坐']['tip']
          and idm and '래(來)' in idm['tip'] and '내(來)' not in idm['tip'] and not idm['bad']
          and '래(來)' in fb['tip'] and '내(來)' not in fb['tip'] and '쓴 것이 다하면 단 것이 온다' in fb['tip'] and fb['over'] <= 1 and not errs)
    print('MINI v39.1 SMOKE:', 'PASS' if ok else 'FAIL')
    b.close()
