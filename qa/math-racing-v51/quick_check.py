#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 빠른 로드 확인 — 콘솔 오류·HD 로더 상태."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v51')
PORT = int(os.environ.get('PORT', '8931'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
      '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

def main():
    url = sys.argv[1] if len(sys.argv)>1 else BASE
    srv = serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; bad=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-80:])) if r.status>=400 else None)
        pg.goto(url, wait_until='load', timeout=60000); pg.wait_for_timeout(1500)
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(1500)
        print('version', pg.evaluate("__mgr.version()"), flush=True)
        print('hd', json.dumps(pg.evaluate("__mgr.hd()"), ensure_ascii=False)[:900], flush=True)
        print('logs', [l for l in logs if 'PAGEERROR' in l or l.startswith('error')][:6], flush=True)
        print('bad responses', bad[:10], flush=True)
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
