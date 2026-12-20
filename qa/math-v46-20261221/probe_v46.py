#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v46 1차 스모크 — 로드·selfTest·오개념 진단·PDF 생성(드릴/오답) 확인."""
import os, sys, time, json, base64, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v46-20261221')
PORT = int(os.environ.get('PORT', '8911'))
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
        '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def main():
    h = functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), h); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.goto('http://127.0.0.1:%d/happystudy/math-racing/' % PORT, wait_until='load', timeout=60000)
        pg.wait_for_timeout(900)
        print('mgr?', pg.evaluate("typeof window.__mgr"))
        if pg.evaluate("typeof window.__mgr") != 'object':
            print('LOGS', logs[:20]); b.close(); srv.shutdown(); sys.exit(1)
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        print('fonts ready:', pg.evaluate("document.fonts.status"), 'check:', pg.evaluate("document.fonts.check('700 44px Pretendard')"))
        r = pg.evaluate("__mgr.test(20)")
        print('selfTest:', json.dumps({k: r[k] for k in ['total','fails','whys','decs','words','mis']}, ensure_ascii=False))
        print('fails sample:', json.dumps(r['sample'][:6], ensure_ascii=False))
        print('mis samples:')
        for x in r.get('misSamples', []): print('   ', x)
        for kind in ['add','sub','mix','mul','div','frac','dec','pat','shape','ratio','eq','app']:
            ss = pg.evaluate("(a)=>__mgr.misSample(a[0],'high',2)", [kind])
            print('---', kind)
            for row in ss:
                print('   ', row['expr'][:70], '| ans', row['ans'], '| choices', row['choices'], '| mis', [ (m.get('ko') or '✓')[:40] for m in row['mis'] ])
        # PDF drill
        t0 = time.time()
        meta = pg.evaluate("()=>__mgr.pdfBuild('drill','dec','mid')")
        print('drill build:', meta, 'in %.2fs' % (time.time() - t0))
        b64 = pg.evaluate("__mgr.pdfB64()")
        (ROOT / 'probe_drill_dec_mid.pdf').write_bytes(base64.b64decode(b64))
        for i in range(2):
            du = pg.evaluate("(i)=>__mgr.pdfPage(i)", i)
            (ROOT / ('probe_drill_p%d.jpg' % (i+1))).write_bytes(base64.b64decode(du.split(',')[1]))
        meta2 = pg.evaluate("()=>__mgr.pdfBuild('drill','frac','high')")
        print('drill frac build:', meta2)
        for i in range(2):
            du = pg.evaluate("(i)=>__mgr.pdfPage(i)", i)
            (ROOT / ('probe_frac_p%d.jpg' % (i+1))).write_bytes(base64.b64decode(du.split(',')[1]))
        meta3 = pg.evaluate("()=>__mgr.pdfBuild('drill','app','chal')")
        print('drill app build:', meta3)
        for i in range(2):
            du = pg.evaluate("(i)=>__mgr.pdfPage(i)", i)
            (ROOT / ('probe_app_p%d.jpg' % (i+1))).write_bytes(base64.b64decode(du.split(',')[1]))
        errs = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        print('errors:', errs[:8], '| logs', len(logs))
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
