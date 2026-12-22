#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v37 — R36-01 라이브(공개 PWA) 검증: 390×844 · 320×568 저장 실패 직후 오류 상자 두 버튼 즉시 읽힘·토스트 없음
   L1 두 화면 수동 제출 실패(여유 240자) · L2 두 화면 자동(시간 만료) 제출 실패
실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v37/live_r36.py
"""
import json, pathlib, time
HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'; SHOTS.mkdir(exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
from playwright.sync_api import sync_playwright
results = []; console_errors = []
def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)
def tap(pg, *sels):
    for s in sels:
        pg.locator(s).first.tap(); pg.wait_for_timeout(160)
MEASURE = """() => {
  const r = el => { const b = el.getBoundingClientRect(); return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), top: Math.round(b.top), bottom: Math.round(b.bottom), right: Math.round(b.right)}; };
  const toast = document.querySelector('#toast');
  const tOn = !!(toast && (toast.classList.contains('on') || parseFloat(getComputedStyle(toast).opacity) > 0.05));
  const tr = toast ? toast.getBoundingClientRect() : null;
  const box = document.querySelector('#exSaveFailBox');
  const btns = box ? [...box.querySelectorAll('.btns button')] : [];
  const bt = btns.map(b => { const bb = b.getBoundingClientRect(); const cx = bb.x + bb.width / 2, cy = bb.y + bb.height / 2;
    const pts = [[cx, cy], [bb.x + 5, cy], [bb.right - 5, cy], [cx, bb.y + 5], [cx, bb.bottom - 5]];
    const hits = pts.map(p => { const el = document.elementFromPoint(p[0], p[1]); return !!(el && (el === b || b.contains(el))); });
    const overlapToast = !!(tOn && tr && !(tr.right <= bb.left || tr.left >= bb.right || tr.bottom <= bb.top || tr.top >= bb.bottom));
    const inView = bb.top >= -0.5 && bb.bottom <= innerHeight + 0.5 && bb.left >= -0.5 && bb.right <= innerWidth + 0.5;
    return {text: b.innerText.trim(), rect: r(b), inView, hitsAll: hits.every(Boolean), overlapToast,
      textFit: b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 1,
      visible: getComputedStyle(b).display !== 'none' && parseFloat(getComputedStyle(b).opacity) > 0.05}; });
  let overlapText = false;
  if (tOn && tr && box) for (const el of box.querySelectorAll('b, p')) { const bb = el.getBoundingClientRect();
    if (!(tr.right <= bb.left || tr.left >= bb.right || tr.bottom <= bb.top || tr.top >= bb.bottom)) overlapText = true; }
  const br = box ? box.getBoundingClientRect() : null;
  return {ver: window.__hanjaApp && window.__hanjaApp.appVersion, vw: innerWidth, vh: innerHeight, toastOn: tOn, toastText: toast ? toast.innerText : '',
    box: box ? {rect: r(box), inView: br.top >= -0.5 && br.bottom <= innerHeight + 0.5, text: box.innerText.replace(/\\s+/g, ' ').trim()} : null,
    overlapText, btns: bt, remote: typeof window.__hjTestRemote};
}"""
def poll_no_toast(pg, ms=900, step=60):
    n = 0; on = 0; t0 = time.time()
    while (time.time() - t0) * 1000 < ms:
        v = pg.evaluate("() => { const t = document.querySelector('#toast'); if (!t) return false; const cs = getComputedStyle(t); return t.classList.contains('on') || parseFloat(cs.opacity) > 0.05; }")
        n += 1
        if v: on += 1
        pg.wait_for_timeout(step)
    return {'samples': n, 'onSamples': on}
def fill_space(pg, margin):
    r = pg.evaluate("""margin => { let k='qa37live_capacity', s=localStorage;
      let initial=Object.keys(s).reduce((n,key)=>n+key.length+s[key].length,0), hi=5*1024*1024, n=hi-initial-k.length;
      let test=x=>{try{s.setItem(k,'x'.repeat(x));return true}catch(e){if(e.name!=='QuotaExceededError')throw e;return false}};
      if(!test(n)||test(n+1)){ let lo=0; while(lo+1<hi){let mid=Math.floor((lo+hi)/2); if(test(mid))lo=mid; else hi=mid;} n=lo; }
      const limit=!test(n+1), ok=test(n-margin); s.removeItem(k); if(ok) s.setItem(k,'x'.repeat(n-margin)); return {n, limit, ok}; }""", margin)
    assert r['ok'] and r['limit'], r
    return r
def check_buttons(tag, m, exp):
    bt = m['btns']
    chk(f'{tag}: 저장 실패 안내 상자 · 화면 안 완전 표시', bool(m['box']) and '결과를 저장하지 못했어요' in m['box']['text'] and m['box']['inView'], m['box'])
    chk(f'{tag}: 두 버튼 문구 즉시 읽힘({" / ".join(exp)}) · 화면 안 · 잘림 0',
        [b['text'] for b in bt] == exp and all(b['inView'] and b['textFit'] and b['visible'] for b in bt), [{'t': b['text'], 'inView': b['inView'], 'textFit': b['textFit'], 'rect': b['rect']} for b in bt])
    chk(f'{tag}: 두 버튼 가림 없음(토스트·오버레이 0)', all((not b['overlapToast']) and b['hitsAll'] for b in bt) and not m['overlapText'] and not m['toastOn'],
        {'toastOn': m['toastOn'], 'overlapToast': [b['overlapToast'] for b in bt], 'hits': [b['hitsAll'] for b in bt], 'overlapText': m['overlapText']})

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])
    for (w, h) in ((390, 844), (320, 568)):
        ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page(); pg.set_default_timeout(20000); errs = []
        pg.on('console', lambda m: (errs.append(m.text), console_errors.append(m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append(str(e))))
        pg.goto(LIVE + '?r36=1', wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(450)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(180)
        tap(pg, '[data-extab="hsk"]', '[data-exmode="ibt"]', '[data-exlv="3"]', '[data-exprac="real"]', '#exGo'); pg.wait_for_timeout(300)
        tap(pg, '[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext')
        # L1 수동 제출 실패
        fill_space(pg, 240)
        tap(pg, '#exYes'); pg.wait_for_timeout(250)
        m = pg.evaluate(MEASURE)
        poll = poll_no_toast(pg, 800)
        pg.screenshot(path=str(SHOTS / f'live-v37-R36-01-{w}x{h}-fail.png'))
        chk(f'L1 라이브 {w}×{h}: v37 · 공개본 🧪 0', m['ver'] == 'v37' and m['remote'] == 'undefined', {'ver': m['ver'], 'remote': m['remote']})
        check_buttons(f'L1 라이브 {w}×{h}', m, ['다시 제출', '계속 풀기'])
        chk(f'L1 라이브 {w}×{h}: 실패 직후 800ms 토스트 한 번도 없음', poll['onSamples'] == 0, poll)
        pg.evaluate("localStorage.removeItem('qa37live_capacity')")
        # L2 자동(시간 만료) 제출 실패 — 같은 탭에서 공간을 다시 채우고 자동 제출
        pg.reload(wait_until='load'); pg.wait_for_timeout(800)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(400)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(200)
        tap(pg, '[data-extab="hsk"]', '[data-exlv="3"]')
        if pg.locator('#exResumeGo').count():
            tap(pg, '#exResumeGo'); pg.wait_for_timeout(350)   # 실패로 남은 답안 이어 풀기
        else:
            tap(pg, '[data-exmode="ibt"]', '[data-exprac="real"]', '#exGo'); pg.wait_for_timeout(300)
            tap(pg, '[data-xo="1"]', '#exNext')
        fill_space(pg, 240)
        pg.evaluate("() => window.__hanjaApp.examSubmit(true)"); pg.wait_for_timeout(80)
        m2 = pg.evaluate(MEASURE)
        pg.screenshot(path=str(SHOTS / f'live-v37-R36-01-{w}x{h}-auto-fail.png'))
        check_buttons(f'L2 라이브 {w}×{h} 자동', m2, ['다시 제출', '모의고사로 돌아가기'])
        chk(f'L1·L2 라이브 {w}×{h}: 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()
    browser.close()
npass = sum(1 for r in results if r['ok'])
print(f'\n=== 라이브 R36-01: {npass}/{len(results)} PASS · 콘솔 오류 {len(console_errors)} ===')
(HERE / 'results-live-r36.json').write_text(json.dumps({'results': results, 'console_errors': console_errors, 'pass': npass, 'total': len(results)}, ensure_ascii=False, indent=1), encoding='utf-8')
