#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v39 피클 미니앱 사본 R38 스모크 — 390×844: 對 상세 글자 구성·苦盡甘來 오답 해설 · 🧪 리모컨 유지 · 콘솔 오류 0"""
import functools, http.server, socketserver, threading
PORT = 8945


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
OUT = '/workspace/work/happystudy/qa/hanja-v39/shots/'
RARE_FN = ("const isRare = (s) => { for (const ch of String(s == null ? '' : s)) { const cp = ch.codePointAt(0); "
           "if (cp >= 0x20000 || (cp >= 0x3400 && cp <= 0x4DBF) || (cp >= 0x2F800 && cp <= 0x2FA1F) || (cp >= 0x2FF0 && cp <= 0x2FFF)) return true; } return false; };")

with sync_playwright() as p:
    b = p.chromium.launch(args=['--disable-dev-shm-usage'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')
    pg = ctx.new_page(); errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(800)
    pg.evaluate("()=>{const b=document.getElementById('tsEnter'); if(b) b.click();}"); pg.wait_for_timeout(450)
    ver = pg.evaluate("() => ({ v: window.__hanjaApp.appVersion, remote: typeof window.__hjTestRemote })")
    print('ver/remote:', ver)
    pg.evaluate("()=>window.__hanjaApp.openHanja('對')"); pg.wait_for_timeout(450)
    d = pg.evaluate("""() => { """ + RARE_FN + """
      const s = document.getElementById('sheetBody');
      const t = s.innerText;
      return { comp: (s.querySelector('.ycomp') || {}).innerText || '', rare: isRare(t), bad: /undefined|null/.test(t) || t.indexOf('\\uFFFD') !== -1 }; }""")
    print('dui:', d)
    pg.screenshot(path=OUT + 'v39-mini-dui-390x844.png')
    pg.evaluate("()=>window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(200)
    pg.evaluate("()=>window.__hanjaApp.startRound(['i::苦盡甘來::idiom'],{weak:false})"); pg.wait_for_timeout(400)
    pg.evaluate("()=>{const Q=window.__hanjaApp.quiz,q=Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct===0?1:0].click();}"); pg.wait_for_timeout(450)
    fb = pg.evaluate("""()=>{const fb=document.getElementById('qFb'); return {tip:(fb.querySelector('.fd-tip')||{}).innerText||'', story:(fb.querySelector('.fd-story')||{}).innerText||'', deep:!!fb.querySelector('.fbdeep'), over:fb.scrollWidth-fb.clientWidth};}""")
    print('kujin:', fb)
    pg.screenshot(path=OUT + 'v39-mini-kujin-390x844.png')
    print('errs', errs[:3])
    ok = (ver['v'] == 'v39' and ver['remote'] in ('object', 'function') and '业과 羊(양 양)이 위아래로 합쳐진 부분' in d['comp'] and not d['rare'] and not d['bad']
          and '쓴 것이 다하면 단 것이 온다' in fb['tip'] and '쓴다' not in fb['tip'] and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in fb['story'] and fb['over'] <= 1 and not errs)
    print('MINI R38 SMOKE:', 'PASS' if ok else 'FAIL')
    b.close()
