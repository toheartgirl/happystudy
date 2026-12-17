#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""미니앱 사본(피클 전용) 스모크 — 서비스워커 없이 열리는지, 🧪 리모컨 분기가 그대로인지"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading

HERE = pathlib.Path(__file__).resolve().parent
MINI = pathlib.Path('/workspace/mini-apps/hanja-chinese')
PORT = 8892


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.ThreadingTCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(H, directory=str(MINI)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

out = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='load', timeout=90000)
    pg.wait_for_timeout(1200)
    out['no_sw'] = pg.evaluate("() => !!navigator.serviceWorker.controller || !!(navigator.serviceWorker.getRegistration && false)")
    out['title'] = pg.evaluate("() => !!document.querySelector('#titleScreen')")
    pg.evaluate("() => { const b = document.querySelector('#tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(400)
    pg.evaluate("() => document.querySelector('[data-tab=\"hanja\"]').click()")
    pg.wait_for_timeout(600)
    out['cards'] = pg.evaluate("() => document.querySelectorAll('.hcard').length")
    out['ver'] = pg.evaluate("() => (window.__hanjaApp && window.__hanjaApp.appVersion) || null")
    out['test_btn_off'] = pg.evaluate("() => !document.querySelector('#hjTestBtn')")
    out['remote_flag'] = pg.evaluate("() => !!(window.__hjTestRemote && window.__hjTestRemote.on)")
    out['manifest_link'] = pg.evaluate("() => !!document.querySelector('link[rel=\"manifest\"]')")
    out['notice_src'] = 'swOfflineNotice' in pg.content()
    pg.screenshot(path=str(HERE / 'shots' / 'mini-app-smoke.png'))
    out['errors'] = errs
    b.close()

ok = (out['cards'] == 1800 and out['ver'] == 'v24' and not errs and out['test_btn_off']
      and not out['remote_flag'] and not out['manifest_link'] and out['title'])
out['pass'] = ok
(HERE / 'results-miniapp-smoke.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(out, ensure_ascii=False, indent=1))
print('MINI SMOKE', 'PASS' if ok else 'FAIL')
