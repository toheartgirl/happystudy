#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 tester.html · 피클 미니앱 index 검증 — 버전 v51·selfTest 0실패·🧪 리모컨 보존·2단계 할인 문자열 0·
응용 할인 문제 1단계 확인·HD 에셋 35키 로드·콘솔 오류 0."""
import os, json, time, functools, http.server, socketserver, threading, re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v53')
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve(port, directory):
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', port), functools.partial(_Q, directory=directory))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.25); return s

def run(b, url, tag):
    out = {'tag': tag, 'url': url}
    ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); logs = []; bad = []
    pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
    pg.on('response', lambda r: bad.append((r.status, r.url[-60:])) if r.status >= 400 else None)
    pg.goto(url, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    out['tester_global'] = pg.evaluate("typeof window.__TESTER")
    out['mgr'] = pg.evaluate("typeof window.__mgr")
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
    out['version'] = pg.evaluate("__mgr.version()")
    out['emoji_count'] = pg.evaluate("(document.documentElement.innerHTML.match(/🧪/g)||[]).length")
    out['html_has_2step'] = pg.evaluate("/한 번 더 할인|2차 할인|another 10%/.test(document.documentElement.innerHTML)")
    out['html_munji'] = pg.evaluate("/먼지|munji/i.test(document.documentElement.innerHTML)")
    # HD 로더 (상대경로 hd/... 가 tester·미니앱 폴더에서 그대로 열리는지)
    for _ in range(25):
        hd = pg.evaluate("__mgr.hd()")
        if len(hd['rdy']) >= 35 and all(hd['rdy'].values()): break
        pg.wait_for_timeout(200)
    out['hd'] = {'on': hd['on'], 'ok': hd['ok'], 'L': hd['L'], 'loaded': sum(1 for v in hd['rdy'].values() if v is True), 'keys': len(hd['rdy']), 'allTrue': len(hd["rdy"])==35 and all(hd['rdy'].values())}
    st = pg.evaluate("__mgr.test(50)")
    out['selfTest'] = {k: st[k] for k in ['total','fails','mis'] if k in st}
    # 응용·도전 무한연습을 시작해 첫 게이트 문제가 1단계 할인인 판을 찾는다(최대 40판)
    pg.evaluate("__mgr.setCourse('free')"); pg.wait_for_timeout(150)
    found = None
    for tries in range(1, 41):
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("__mgr.home()"); pg.wait_for_timeout(300)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='app'; c.level='chal'; c.speed='mid'; c.course='free'; __mgr.start(); }")
        t0 = time.time()
        while time.time() - t0 < 15 and pg.evaluate("__mgr.state().phase") != 'run': pg.wait_for_timeout(100)
        pg.wait_for_timeout(350)
        cur = pg.evaluate("__mgr.cur()")
        if cur:
            txt = re.sub(r'<[^>]+>', '', cur['expr'])
            if '할인' in txt:
                found = {'tries': tries, 'q': txt, 'ans': cur['ansText'], 'choices': cur['choicesText'],
                         'mis': [m['ko'] if m else None for m in cur['mis']], 'why': cur['why'], 'whyEn': cur['whyEn']}
                break
        pg.evaluate("try{__mgr.home();}catch(e){}"); pg.wait_for_timeout(200)
    out['discountQuestion'] = found
    out['errors'] = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:4]
    out['bad'] = bad[:4]
    ctx.close(); return out

res = []
s1 = serve(9095, '/workspace/tmp/serve')
with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    res.append(run(b, 'http://127.0.0.1:9095/happystudy/math-racing/tester.html', 'tester'))
    b.close()
s1.shutdown()
s2 = serve(9096, '/workspace')
with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    res.append(run(b, 'http://127.0.0.1:9096/mini-apps/math-gate-race/index.html', 'mini'))
    b.close()
s2.shutdown()
(ROOT / 'smoke_tester_mini_v53.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(res, ensure_ascii=False, indent=1)[:3000])
ok = all(r['mgr']=='object' and r['version']=='v53' and r['selfTest'].get('fails')==0 and (not r['html_has_2step']) and (not r['html_munji']) and r['discountQuestion'] and r['errors']==[] and r['bad']==[]
         and r['hd']['on'] and r['hd']['allTrue'] and
         ((r['tag']=='tester' and r['tester_global']=='object' and r['emoji_count']==0) or (r['tag']=='mini' and r['emoji_count']==4)) for r in res)
print('SMOKE_TESTER_MINI_V53_OK' if ok else 'SMOKE_TESTER_MINI_V53_FAIL')
