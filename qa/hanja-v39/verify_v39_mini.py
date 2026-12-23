#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — 피클 미니앱 사본(mini-apps/hanja-chinese/index.html, 테스트 리모컨 포함) R36-01 스모크
   390×844 · 320×568에서 저장 공간 부족(여유 240자) 제출 실패 → 오류 상자 두 버튼이 가림 없이 읽히고 토스트 없음.
실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v39/verify_v39_mini.py
"""
import functools, http.server, json, pathlib, socketserver, threading, time
HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'; SHOTS.mkdir(exist_ok=True)
PORT = 8933
BASE = f'http://127.0.0.1:{PORT}/mini-apps/hanja-chinese/index.html'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    request_queue_size = 128; daemon_threads = True
httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
results = []; console_errors = []
def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:800]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:600]), flush=True)
def tap(pg, *sels):
    for s in sels:
        pg.locator(s).first.tap(); pg.wait_for_timeout(160)
MEASURE = """() => {
  const box = document.querySelector('#exSaveFailBox');
  const toast = document.querySelector('#toast');
  const tOn = !!(toast && (toast.classList.contains('on') || parseFloat(getComputedStyle(toast).opacity) > 0.05));
  const btns = box ? [...box.querySelectorAll('.btns button')] : [];
  const bt = btns.map(b => { const bb = b.getBoundingClientRect();
    const hit = document.elementFromPoint(bb.x + bb.width / 2, bb.y + bb.height / 2);
    return {text: b.innerText.trim(), top: Math.round(bb.top), bottom: Math.round(bb.bottom), left: Math.round(bb.left), right: Math.round(bb.right),
      inView: bb.top >= -0.5 && bb.bottom <= innerHeight + 0.5 && bb.left >= 0 && bb.right <= innerWidth,
      hitSelf: !!(hit && (hit === b || b.contains(hit))), textFit: b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 1}; });
  const br = box ? box.getBoundingClientRect() : null;
  return {ver: window.__hanjaApp && window.__hanjaApp.appVersion, remote: typeof window.__hjTestRemote,
    box: box ? {text: box.innerText.replace(/\\s+/g, ' ').trim(), top: Math.round(br.top), bottom: Math.round(br.bottom)} : null,
    toastOn: tOn, btns: bt, vh: innerHeight};
}"""
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])
    for (w, h) in ((390, 844), (320, 568)):
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')
        pg = ctx.new_page(); pg.set_default_timeout(15000); errs = []
        pg.on('console', lambda m: (errs.append(m.text), console_errors.append(m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append(str(e))))
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(800)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(450)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(180)
        tap(pg, '[data-extab="hsk"]', '[data-exmode="ibt"]', '[data-exlv="3"]', '[data-exprac="real"]', '#exGo'); pg.wait_for_timeout(300)
        tap(pg, '[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext')
        pg.evaluate("""() => { let k='qa37m_ephemeral_capacity', s=localStorage;
          let initial=Object.keys(s).reduce((n,key)=>n+key.length+s[key].length,0), hi=5*1024*1024, n=hi-initial-k.length;
          let test=x=>{try{s.setItem(k,'x'.repeat(x));return true}catch(e){return false}};
          if(!test(n)||test(n+1)){ let lo=0; while(lo+1<hi){let mid=Math.floor((lo+hi)/2); if(test(mid))lo=mid; else hi=mid;} n=lo; }
          s.removeItem(k); s.setItem(k,'x'.repeat(n-240)); }""")
        tap(pg, '#exYes'); pg.wait_for_timeout(250)
        m = pg.evaluate(MEASURE)
        pg.screenshot(path=str(SHOTS / f'v39-mini-R36-01-{w}x{h}-fail.png'))
        chk(f'미니앱 {w}×{h}: v39 · 🧪 테스트 리모컨 유지 · 오류 상자 표시 · 토스트 없음',
            m['ver'] == 'v39' and m['remote'] != 'undefined' and bool(m['box']) and '결과를 저장하지 못했어요' in m['box']['text'] and not m['toastOn'], m)
        chk(f'미니앱 {w}×{h}: 두 버튼(다시 제출/계속 풀기) 화면 안 · 글자 잘림 0 · 가림 0',
            [b['text'] for b in m['btns']] == ['다시 제출', '계속 풀기'] and all(b['inView'] and b['textFit'] and b['hitSelf'] for b in m['btns']),
            m['btns'])
        chk(f'미니앱 {w}×{h}: 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()
    browser.close()
npass = sum(1 for r in results if r['ok'])
print(f'\n=== 미니앱 R36-01: {npass}/{len(results)} PASS · 콘솔 오류 {len(console_errors)} ===')
(HERE / 'results-v39-mini.json').write_text(json.dumps({'results': results, 'console_errors': console_errors, 'pass': npass, 'total': len(results)}, ensure_ascii=False, indent=1), encoding='utf-8')
httpd.shutdown()
