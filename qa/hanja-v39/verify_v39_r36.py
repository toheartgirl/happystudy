#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — 이슈 #3 Codex v36 재검수 R36-01 P3 검증 (Playwright, 로컬)
   R36-01: 제출 저장 실패 안내 상자(#exSaveFailBox)가 보이면 중복 하단 알림(토스트)을 생략하고,
   320×568 · 390×844 화면에서 저장 실패 직후 두 버튼 문구를 가림 없이 즉시 읽을 수 있어야 한다.
   S1 390×844 · 320×568 — 여유 240자 제출 실패: 오류 상자·토스트 없음·두 버튼(다시 제출/계속 풀기) 완전 표시·가림 0
      · 직후 900ms 동안 토스트가 한 번도 뜨지 않음 · 공간 확보 뒤 [다시 제출] 탭 → 제출 성공(이력 1·오답 20)
   S2 auto(시간 만료) 제출 실패 — 두 버튼(다시 제출/모의고사로 돌아가기) 완전 표시·토스트 없음
   S3 직전에 뜬 토스트('답안을 담았어요...')가 남아 있는 채 제출 실패 — 그 토스트도 즉시 내려 버튼을 가리지 않음
   S4 오류 상자를 못 띄우는 경우(#exSheet 없음)에는 토스트로 알림(폴백)
   S5 다른 탭이 최신 답안을 가진 탭에서 제출(차단 안내 상자) — 같은 원칙으로 상자가 보이면 토스트 생략
실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v39/verify_v39_r36.py
"""
import functools, http.server, json, pathlib, socketserver, threading, time
HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'; SHOTS.mkdir(exist_ok=True)
PORT = 8944
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    request_queue_size = 128; daemon_threads = True
httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
results = []; console_errors = []
def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)
    return bool(ok)
def new_page(browser, width=390, height=844, sw='block'):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', service_workers=sw)
    pg = ctx.new_page(); pg.set_default_timeout(15000)
    errs = []
    pg.on('console', lambda m: (errs.append(m.text), console_errors.append(m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append(str(e))))
    return ctx, pg, errs
def enter(pg):
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(450)
def tap(pg, *sels):
    for s in sels:
        pg.locator(s).first.tap(); pg.wait_for_timeout(160)
def start_exam(pg, lv='3'):
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(180)
    tap(pg, '[data-extab="hsk"]', '[data-exmode="ibt"]', f'[data-exlv="{lv}"]', '[data-exprac="real"]', '#exGo'); pg.wait_for_timeout(300)
def fill_space(pg, margin=0):
    r = pg.evaluate("""margin => {
      let k='qa37r36_ephemeral_capacity', s=localStorage;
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
def release_space(pg):
    pg.evaluate("localStorage.removeItem('qa37r36_ephemeral_capacity')")

# 버튼·토스트·상자 상태를 한 번에 잰다. visibleTexts: 버튼 글자가 실제로 보이는지(잘림·줄바꿈 넘침 포함)
MEASURE = """() => {
  const r = el => { const b = el.getBoundingClientRect(); return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), top: Math.round(b.top), bottom: Math.round(b.bottom), right: Math.round(b.right)}; };
  const toast = document.querySelector('#toast');
  const tcs = toast ? getComputedStyle(toast) : null;
  const tOn = !!(toast && (toast.classList.contains('on') || parseFloat(tcs.opacity) > 0.05));
  const tr = toast ? toast.getBoundingClientRect() : null;
  const box = document.querySelector('#exSaveFailBox') || document.querySelector('#exSheet .exsheetbox');
  const boxId = box ? (box.id || 'exsheetbox') : null;
  const btns = box ? [...box.querySelectorAll('.btns button')] : [];
  const bt = btns.map(b => {
    const bb = b.getBoundingClientRect(); const cx = bb.x + bb.width / 2, cy = bb.y + bb.height / 2;
    const pts = [[cx, cy], [bb.x + 5, cy], [bb.right - 5, cy], [cx, bb.y + 5], [cx, bb.bottom - 5]];
    const hits = pts.map(p => { const el = document.elementFromPoint(p[0], p[1]); return !!(el && (el === b || b.contains(el))); });
    const overlapToast = !!(tOn && tr && !(tr.right <= bb.left || tr.left >= bb.right || tr.bottom <= bb.top || tr.top >= bb.bottom));
    const inView = bb.top >= -0.5 && bb.bottom <= innerHeight + 0.5 && bb.left >= -0.5 && bb.right <= innerWidth + 0.5;
    const cs = getComputedStyle(b);
    const textFit = b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 1;
    return {id: b.id, text: b.innerText.trim(), rect: r(b), inView, hitsAll: hits.every(Boolean), hits, overlapToast,
      textFit, sw: b.scrollWidth, cw: b.clientWidth, sh: b.scrollHeight, ch: b.clientHeight,
      fontSize: cs.fontSize, visible: cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05};
  });
  let overlapText = false;
  if (tOn && tr && box) for (const el of box.querySelectorAll('b, p')) {
    const bb = el.getBoundingClientRect();
    if (!(tr.right <= bb.left || tr.left >= bb.right || tr.bottom <= bb.top || tr.top >= bb.bottom)) overlapText = true;
  }
  const br = box ? box.getBoundingClientRect() : null;
  return {ver: window.__hanjaApp && window.__hanjaApp.appVersion, vw: innerWidth, vh: innerHeight,
    toastOn: tOn, toastText: toast ? toast.innerText : '', toastRect: tr ? r(toast) : null,
    toastOpacity: tcs ? tcs.opacity : null,
    box: box ? {id: boxId, rect: r(box), top: Math.round(br.top), bottom: Math.round(br.bottom), inView: br.top >= -0.5 && br.bottom <= innerHeight + 0.5,
      text: box.innerText.replace(/\\s+/g, ' ').trim()} : null,
    overlapText, btns: bt,
    saveBar: !!document.querySelector('#exSaveBar')};
}"""

def poll_no_toast(pg, ms=900, step=60):
    """제출 직후 ms 동안 토스트가 한 번도 'on'이 아니었는지 표본 수집."""
    n = 0; on = 0; t0 = time.time()
    while (time.time() - t0) * 1000 < ms:
        v = pg.evaluate("() => { const t = document.querySelector('#toast'); if (!t) return false; const cs = getComputedStyle(t); return t.classList.contains('on') || parseFloat(cs.opacity) > 0.05; }")
        n += 1
        if v: on += 1
        pg.wait_for_timeout(step)
    return {'samples': n, 'onSamples': on}

def check_buttons_clear(tag, m, exp_texts):
    bt = m['btns']
    ok_n = len(bt) == 2 and [b['text'] for b in bt] == exp_texts
    ok_view = all(b['inView'] for b in bt)
    ok_hit = all(b['hitsAll'] for b in bt)
    ok_overlap = all(not b['overlapToast'] for b in bt) and not m['overlapText']
    ok_fit = all(b['textFit'] and b['visible'] for b in bt)
    ok_toast = (not m['toastOn'])
    ok_box = bool(m['box']) and m['box']['inView']
    chk(f'{tag}: 오류 상자가 화면 안에 완전히 보임', ok_box, m['box'])
    chk(f'{tag}: 두 버튼 문구 즉시 읽힘({ " / ".join(exp_texts) }) · 화면 안 · 글자 잘림 0', ok_n and ok_view and ok_fit,
        [{'text': b['text'], 'inView': b['inView'], 'textFit': b['textFit'], 'sw': b['sw'], 'cw': b['cw'], 'sh': b['sh'], 'ch': b['ch']} for b in bt])
    chk(f'{tag}: 두 버튼 위에 다른 요소(토스트·오버레이)가 덮지 않음', ok_overlap and ok_hit,
        {'overlapToast': [b['overlapToast'] for b in bt], 'hits': [b['hits'] for b in bt], 'overlapText': m['overlapText'], 'toastOn': m['toastOn']})
    chk(f'{tag}: 중복 하단 알림(토스트) 없음(opacity {m["toastOpacity"]})', ok_toast, {'toastOn': m['toastOn'], 'text': m['toastText'][:80]})

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])

    # ================= S1 390×844 · 320×568 수동 제출 실패 =================
    for (w, h) in ((390, 844), (320, 568)):
        print(f'\n=== S1 {w}×{h} 저장 공간 부족(여유 240자) 제출 실패 ===', flush=True)
        ctx, pg, errs = new_page(browser, w, h); enter(pg); start_exam(pg)
        tap(pg, '[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext')
        lim = fill_space(pg, 240)
        tap(pg, '#exYes')
        m0 = pg.evaluate(MEASURE)
        poll = poll_no_toast(pg, 900)
        pg.screenshot(path=str(SHOTS / f'v39-R36-01-{w}x{h}-fail.png'))
        m1 = pg.evaluate(MEASURE)
        chk(f'S1 {w}×{h}: 제출 미확정 · 저장 실패 안내 상자(#exSaveFailBox) 표시',
            bool(m1['box']) and m1['box']['id'] == 'exSaveFailBox' and '결과를 저장하지 못했어요' in m1['box']['text'] and '공간' in m1['box']['text'],
            {'box': m1['box'], 'ver': m1['ver']})
        check_buttons_clear(f'S1 {w}×{h}', m0, ['다시 제출', '계속 풀기'])
        chk(f'S1 {w}×{h}: 실패 직후 900ms 동안 토스트가 한 번도 뜨지 않음', poll['onSamples'] == 0, poll)
        chk(f'S1 {w}×{h}: 900ms 뒤에도 상자·두 버튼 그대로 · 토스트 없음', m1['box'] and m1['box']['id'] == 'exSaveFailBox' and not m1['toastOn'] and len(m1['btns']) == 2, m1['box'])
        st = pg.evaluate("""() => { const g=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}};
            const n=g('hj.exam2.pending.v3'), d=g('hj.exam2.done')||{}, h=g('hj.exam2.hist')||[], wr=g('hj.wrong')||[];
            return {sub:n&&n.submitted, doneN:Object.keys(d).length, hist:h.length, wrong:wr.length}; }""")
        chk(f'S1 {w}×{h}: 실패 시 제출 확정/이력/오답 0 유지', st['sub'] is False and st['doneN'] == 0 and st['hist'] == 0 and st['wrong'] == 0, st)
        # 공간 확보 후 [다시 제출] 탭 → 성공
        release_space(pg)
        tap(pg, '#exRetrySubmit'); pg.wait_for_timeout(600)
        st2 = pg.evaluate("""() => { const g=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}};
            const n=g('hj.exam2.pending.v3'), d=g('hj.exam2.done')||{}, h=g('hj.exam2.hist')||[], wr=g('hj.wrong')||[];
            return {sub:n&&n.submitted, doneN:Object.keys(d).length, hist:h.length, wrong:wr.length, box:!!document.querySelector('#exSaveFailBox')}; }""")
        pg.screenshot(path=str(SHOTS / f'v39-R36-01-{w}x{h}-retry-ok.png'))
        chk(f'S1 {w}×{h}: 공간 확보 뒤 [다시 제출] 탭 → 제출 성공(이력 1·done 1·오답 20·상자 사라짐)',
            st2['sub'] is True and st2['hist'] == 1 and st2['doneN'] == 1 and st2['wrong'] == 20 and st2['box'] is False, st2)
        chk(f'S1 {w}×{h}: 콘솔 오류 0', len(errs) == 0, errs[-3:]); ctx.close()

    # ================= S2 auto(시간 만료) 제출 실패 =================
    for (w, h) in ((390, 844), (320, 568)):
        print(f'\n=== S2 {w}×{h} 자동(시간 만료) 제출 실패 ===', flush=True)
        ctx, pg, errs = new_page(browser, w, h); enter(pg); start_exam(pg)
        tap(pg, '[data-xo="1"]', '#exNext')
        fill_space(pg, 240)
        pg.evaluate("() => window.__hanjaApp.examSubmit(true)")
        pg.wait_for_timeout(60)
        m0 = pg.evaluate(MEASURE)
        poll = poll_no_toast(pg, 800)
        pg.screenshot(path=str(SHOTS / f'v39-R36-01-{w}x{h}-auto-fail.png'))
        m1 = pg.evaluate(MEASURE)
        chk(f'S2 {w}×{h}: 자동 제출 실패 안내 상자(#exSaveFailBox) 표시', bool(m1['box']) and m1['box']['id'] == 'exSaveFailBox', m1['box'])
        check_buttons_clear(f'S2 {w}×{h}', m0, ['다시 제출', '모의고사로 돌아가기'])
        chk(f'S2 {w}×{h}: 자동 실패 뒤 800ms 동안 토스트 없음', poll['onSamples'] == 0, poll)
        chk(f'S2 {w}×{h}: 콘솔 오류 0', len(errs) == 0, errs[-3:]); ctx.close()

    # ================= S3 직전 토스트가 남은 채 제출 실패 =================
    print('\n=== S3 직전 토스트(답안을 담았어요) → 즉시 제출 실패 ===', flush=True)
    ctx, pg, errs = new_page(browser, 390, 844); enter(pg); start_exam(pg)
    tap(pg, '[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext')
    # 어순 배열 문항: 단어 하나 누르고 [이대로 답하기] → 토스트가 뜬다
    pg.locator('#exArrPool [data-pick="0"]').first.tap(); pg.wait_for_timeout(120)
    pg.locator('#exArrDone').tap(); pg.wait_for_timeout(120)
    pre = pg.evaluate("() => { const t = document.querySelector('#toast'); return {on: !!t && t.classList.contains('on'), text: t ? t.innerText : ''}; }")
    chk('S3 준비: [이대로 답하기] 뒤 토스트가 실제로 떠 있음(같은 흐름 재현)', pre['on'] and '답안을 담았어요' in pre['text'], pre)
    fill_space(pg, 240)
    tap(pg, '#exNext'); tap(pg, '#exYes')
    m0 = pg.evaluate(MEASURE)
    pg.screenshot(path=str(SHOTS / 'v39-R36-01-390x844-prior-toast.png'))
    poll = poll_no_toast(pg, 500)
    chk('S3: 제출 실패 직후 남아 있던 토스트도 즉시 내려짐(토스트 없음)', (not m0['toastOn']) and poll['onSamples'] == 0, {'toastOn': m0['toastOn'], 'text': m0['toastText'][:60], 'poll': poll})
    check_buttons_clear('S3', m0, ['다시 제출', '계속 풀기'])
    chk('S3: 콘솔 오류 0', len(errs) == 0, errs[-3:]); ctx.close()

    # ================= S4 상자를 못 띄우면 토스트로 알림(폴백) =================
    print('\n=== S4 #exSheet 없음 → 토스트 폴백 ===', flush=True)
    ctx, pg, errs = new_page(browser, 390, 844); enter(pg); start_exam(pg)
    tap(pg, '[data-xo="1"]', '#exNext')
    fill_space(pg, 240)
    pg.evaluate("() => { const b = document.querySelector('#exSheet'); if (b) b.remove(); window.__hanjaApp.examSubmit(false); }")
    pg.wait_for_timeout(120)
    f0 = pg.evaluate("() => { const t = document.querySelector('#toast'); return {on: !!t && t.classList.contains('on'), text: t ? t.innerText : '', opacity: t ? getComputedStyle(t).opacity : null}; }")
    pg.screenshot(path=str(SHOTS / 'v39-R36-01-390x844-fallback-toast.png'))
    chk('S4: 오류 상자를 못 띄운 경우에만 토스트로 안내(저장 공간 부족 문구)', f0['on'] and '저장 공간이 부족해' in f0['text'], f0)
    chk('S4: 콘솔 오류 0', len(errs) == 0, errs[-3:]); ctx.close()

    # ================= S5 차단 안내 상자(다른 탭 최신 답안) — 상자가 보이면 토스트 생략 =================
    print('\n=== S5 다른 탭 최신 답안 차단 안내 상자 ===', flush=True)
    ctx, pgA, errsA = new_page(browser, 390, 844); enter(pgA); start_exam(pgA)
    tap(pgA, '[data-xo="2"]', '#exNext')
    pgB = ctx.new_page(); errsB = []
    pgB.set_default_timeout(15000)
    pgB.on('console', lambda m: errsB.append(m.text) if m.type == 'error' else None)
    pgB.on('pageerror', lambda e: errsB.append(str(e)))
    pgB.goto(BASE, wait_until='load'); pgB.wait_for_timeout(700)
    pgB.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pgB.wait_for_timeout(400)
    pgB.evaluate("() => window.__hanjaApp.openTrain('exam')"); pgB.wait_for_timeout(200)
    tap(pgB, '[data-extab="hsk"]', '[data-exlv="3"]', '#exResumeGo'); pgB.wait_for_timeout(350)
    tap(pgB, '[data-xo="0"]', '#exNext', '[data-xo="1"]'); pgB.wait_for_timeout(500)
    pgA.wait_for_timeout(500)
    # A는 stale — 제출 시도
    tap(pgA, '#exOmr', '[data-jump="69"]', '#exNext', '#exYes'); pgA.wait_for_timeout(200)
    a = pgA.evaluate(MEASURE)
    pgA.screenshot(path=str(SHOTS / 'v39-R36-01-390x844-blocked-box.png'))
    chk('S5: A 제출 시도 → 차단 안내 상자(이미 제출/바뀐 시험) 표시 · 같은 원칙으로 토스트 생략',
        bool(a['box']) and ('바뀐 시험이에요' in a['box']['text'] or '이미 제출한 시험이에요' in a['box']['text']) and not a['toastOn'] and len(a['btns']) == 1,
        {'box': a['box'], 'toastOn': a['toastOn']})
    chk('S5: 차단 상자 버튼 문구 읽힘 · 토스트 덮임 없음', len(a['btns']) == 1 and a['btns'][0]['inView'] and not a['btns'][0]['overlapToast'] and a['btns'][0]['hitsAll'], a['btns'])
    chk('S5: 콘솔 오류 0 (A/B)', len(errsA) == 0 and len(errsB) == 0, (errsA[-2:], errsB[-2:])); ctx.close()

    browser.close()

npass = sum(1 for r in results if r['ok'])
print(f'\n=== R36-01 요약: {npass}/{len(results)} PASS · 콘솔 오류 {len(console_errors)} ===')
(HERE / 'results-v39-r36.json').write_text(json.dumps({'results': results, 'console_errors': console_errors, 'pass': npass, 'total': len(results)}, ensure_ascii=False, indent=1), encoding='utf-8')
httpd.shutdown()
