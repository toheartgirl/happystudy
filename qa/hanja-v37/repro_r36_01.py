#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v37 — R36-01 재현/검증: 저장 실패 안내(오류 상자)와 중복 하단 토스트가 버튼을 가리는지 확인
   320×568 · 390×844 두 화면에서 저장 실패 직후(토스트가 떠 있을 수 있는 시점) 측정한다.
실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v37/repro_r36_01.py [tag]
"""
import functools, http.server, json, pathlib, socketserver, sys, threading
HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'; SHOTS.mkdir(exist_ok=True)
TAG = sys.argv[1] if len(sys.argv) > 1 else 'prefix'
PORT = 8931
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True; daemon_threads = True
httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright

MEASURE = """() => {
  const r = el => { if (!el) return null; const b = el.getBoundingClientRect();
    return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), top: Math.round(b.top), bottom: Math.round(b.bottom)}; };
  const toast = document.querySelector('#toast');
  const box = document.querySelector('#exSaveFailBox');
  const btns = box ? [...box.querySelectorAll('.btns button')] : [];
  const vis = el => { if (!el) return false; const cs = getComputedStyle(el); const b = el.getBoundingClientRect();
    return cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05 && b.width > 0 && b.height > 0; };
  const tOn = !!(toast && toast.classList.contains('on') && parseFloat(getComputedStyle(toast).opacity) > 0.05);
  const tr = toast ? toast.getBoundingClientRect() : null;
  const bt = btns.map(b => {
    const bb = b.getBoundingClientRect(); const cx = bb.x + bb.width / 2, cy = bb.y + bb.height / 2;
    const hit = document.elementFromPoint(cx, cy);
    const hitL = document.elementFromPoint(bb.x + 6, bb.y + bb.height / 2);
    const hitR = document.elementFromPoint(bb.right - 6, bb.y + bb.height / 2);
    const overlapToast = tOn && tr ? !(tr.right <= bb.left || tr.left >= bb.right || tr.bottom <= bb.top || tr.top >= bb.bottom) : false;
    const inView = bb.top >= 0 && bb.bottom <= innerHeight && bb.left >= 0 && bb.right <= innerWidth;
    return {id: b.id, text: b.innerText.trim(), rect: r(b), inView, hitSelf: !!hit && (hit === b || b.contains(hit)),
      hitL: !!hitL && (hitL === b || b.contains(hitL)), hitR: !!hitR && (hitR === b || b.contains(hitR)),
      hitTag: hit ? (hit.id || hit.className || hit.tagName) : null, overlapToast};
  });
  return {ver: window.__hanjaApp && window.__hanjaApp.appVersion, vw: innerWidth, vh: innerHeight,
    box: box ? {rect: r(box), text: box.innerText.replace(/\\s+/g, ' ').trim()} : null,
    toast: {on: tOn, text: toast ? toast.innerText : '', opacity: toast ? getComputedStyle(toast).opacity : null, rect: r(toast)},
    tmpToastClass: toast ? toast.className : null,
    btns: bt,
    bodyScroll: {top: document.scrollingElement.scrollTop, sh: document.scrollingElement.scrollHeight, ch: document.scrollingElement.clientHeight}};
}"""

def new_page(browser, width, height):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')
    pg = ctx.new_page(); pg.set_default_timeout(15000)
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    return ctx, pg, errs

def enter(pg):
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(450)

def tap(pg, *sels):
    for s in sels:
        pg.locator(s).first.tap(); pg.wait_for_timeout(160)

def fill_space(pg, margin=0):
    r = pg.evaluate("""margin => {
      let k='qa37_ephemeral_capacity', s=localStorage;
      if (s.getItem(k)!==null) throw Error('key already present');
      let initial=Object.keys(s).reduce((n,key)=>n+key.length+s[key].length,0);
      let hi=5*1024*1024, n=hi-initial-k.length;
      let test=x=>{try{s.setItem(k,'x'.repeat(x));return true}catch(e){if(e.name!=='QuotaExceededError')throw e;return false}};
      if(!test(n)||test(n+1)){ let lo=0; while(lo+1<hi){let mid=Math.floor((lo+hi)/2); if(test(mid))lo=mid; else hi=mid;} n=lo; }
      const limit=!test(n+1), ok=test(n-margin); s.removeItem(k); if(ok) s.setItem(k,'x'.repeat(n-margin));
      return {initial,n,limit,margin,ok};
    }""", margin)
    assert r['ok'] and r['limit'], r
    return r

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])
    out = {}
    for (w, h) in ((390, 844), (320, 568)):
        ctx, pg, errs = new_page(browser, w, h); enter(pg)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(180)
        tap(pg, '[data-extab="hsk"]', '[data-exmode="ibt"]', '[data-exlv="3"]', '[data-exprac="real"]', '#exGo'); pg.wait_for_timeout(300)
        tap(pg, '[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext')
        lim = fill_space(pg, 240)
        tap(pg, '#exYes'); pg.wait_for_timeout(300)
        m1 = pg.evaluate(MEASURE)
        pg.screenshot(path=str(SHOTS / f'r36-01-{TAG}-{w}x{h}-t300ms.png'))
        pg.wait_for_timeout(1200)
        m2 = pg.evaluate(MEASURE)
        pg.screenshot(path=str(SHOTS / f'r36-01-{TAG}-{w}x{h}-t1500ms.png'))
        out[f'{w}x{h}'] = {'limit': lim, 't300': m1, 't1500': m2, 'errors': errs[:5]}
        print(f'\n=== {w}x{h} ===')
        print(' t300  toast.on=', m1['toast']['on'], 'toast.rect=', m1['toast']['rect'])
        for b in m1['btns']:
            print('  btn', b['id'], repr(b['text']), 'inView', b['inView'], 'hitSelf', b['hitSelf'], 'overlapToast', b['overlapToast'], 'rect', b['rect'])
        print(' box.rect=', m1['box'] and m1['box']['rect'])
        print(' t1500 toast.on=', m2['toast']['on'])
        for b in m2['btns']:
            print('  btn', b['id'], repr(b['text']), 'inView', b['inView'], 'hitSelf', b['hitSelf'], 'hitL', b['hitL'], 'hitR', b['hitR'], 'rect', b['rect'], 'hitTag', b['hitTag'])
        print(' errors', errs[:3])
        ctx.close()
    (HERE / f'repro-{TAG}.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    browser.close()
print('\nDONE', TAG)
