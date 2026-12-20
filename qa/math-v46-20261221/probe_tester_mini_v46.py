#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v46 tester.html / 피클 미니앱 index 검증 — selfTest(오개념 진단 포함)·PDF 생성·🧪 리모컨 보존·콘솔 오류 0."""
import os, sys, time, json, base64, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/happystudy/qa/math-v46-20261221'); SHOTS = ROOT / 'shots'
PORT = int(os.environ.get('PORT', '8929'))
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
        '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def launch(pw):
    for i in range(40):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e: print('launch retry', i, str(e)[:60], flush=True); time.sleep(3)
    raise SystemExit('launch failed')

def run_one(b, url, tag):
    out = {'tag': tag}
    ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); logs = []
    pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
    pg.goto(url, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    out['tester_global'] = pg.evaluate("typeof window.__TESTER")
    out['mgr'] = pg.evaluate("typeof window.__mgr")
    if pg.evaluate("!document.body.getAttribute('data-screen') || document.body.getAttribute('data-screen')!=='home'"):
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
    pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
    st = pg.evaluate("__mgr.test(40)")
    out['selfTest'] = {k: st[k] for k in ['total','fails','whys','mis']}
    out['misSample'] = st.get('misSamples', [])[:2]
    out['tester_btn'] = pg.evaluate("(document.documentElement.innerHTML.match(/🧪/g)||[]).length")
    r = pg.evaluate("()=>__mgr.pdfBuild('drill','frac','mid')")
    raw = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
    out['pdf'] = {'len': len(raw), 'hdr': raw[:8].decode('latin1'), 'pages': r['pages'], 'filename': r['filename']}
    # wrong + diagnosis in race
    pg.evaluate("()=>{var c=__mgr.cfg(); c.kind='dec'; c.level='high'; c.speed='mid'; c.course='50'; __mgr.start();}")
    t0 = time.time(); ok = False
    while time.time() - t0 < 25:
        if pg.evaluate("__mgr.state()").get('phase') == 'run': ok = True; break
        pg.wait_for_timeout(100)
    out['run'] = ok
    pg.wait_for_timeout(250)
    cur = pg.evaluate("__mgr.cur()")
    wi = next((i for i, m in enumerate(cur['mis']) if m), -1)
    if wi >= 0:
        pg.evaluate("(i)=>__mgr.wrongAt(i)", wi); pg.wait_for_timeout(140)
        tip = pg.evaluate("__mgr.whyTip()")
        out['tip'] = {'text': tip['text'][:70], 'mis': tip['mis'][:90], 'misOn': tip['misOn']}
    pg.screenshot(path=str(SHOTS / ('v46_%s_race.png' % tag)))
    out['errors'] = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:4]
    ctx.close()
    return out

def main():
    h = functools.partial(_Q, directory='/workspace'); socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), h); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
    res = []
    targets = [('http://127.0.0.1:%d/work/happystudy/math-racing/tester.html' % PORT, 'tester'),
               ('http://127.0.0.1:%d/mini-apps/math-gate-race/index.html' % PORT, 'mini')]
    for url, tag in targets:
        for attempt in range(8):
            try:
                with sync_playwright() as pw:
                    b = launch(pw)
                    res.append(run_one(b, url, tag))
                    b.close()
                (ROOT / 'tester_mini_v46_results.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
                break
            except Exception as ex:
                print('retry target', tag, attempt, str(ex)[:100], flush=True); time.sleep(3)
    srv.shutdown()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    (ROOT / 'tester_mini_v46_results.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    ok = all(r['mgr'] == 'object' and r['selfTest']['fails'] == 0 and r['selfTest']['mis'] == r['selfTest']['total'] * 2 and r['pdf']['hdr'] == '%PDF-1.4' and r['pdf']['pages'] == 2 and ((r['tag'] == 'tester' and r['tester_global'] == 'object') or (r['tag'] == 'mini' and r['tester_btn'] > 0)) and r['run'] and r.get('tip', {}).get('misOn') and r['errors'] == [] for r in res)
    print('TESTER_MINI_OK' if ok else 'TESTER_MINI_FAIL')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
