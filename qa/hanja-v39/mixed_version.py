#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — R32-05 혼합 버전(구 탭 v31/v33 + 신 탭 v39) 답안 격리·보존 검증 (Playwright, 로컬 HTTP 서버)
   T1 단일 탭 v33→v39 업그레이드: 구 키(v2)의 답안·병음 초안·빈칸이 새 키로 옮겨지고 오프라인에서도 복원
   T2 v31 탭을 연 채 v39 탭 B가 3번 답 추가 → 6.5초 뒤 v31 주기 저장이 구 키를 v1로 덮어써도 새 키 4답 유지,
      v31 탭을 새로고침(v39)하면 4/70 으로 이어 풀기(3번 답 보존)
   T3 v31 탭을 연 채 v39 탭 B가 제출 → 기록 1건, v31 탭 새로고침 뒤 이어 풀기 없음
   T4 v33 탭을 연 채 v39 탭 B가 답 추가 → v33 주기 저장에도 새 키 3답 유지, v33 탭 새로고침 뒤 3/70 복원
   준비: mkdir -p $V34_ROOTS/v31 $V34_ROOTS/v33 && git -C work/happystudy archive 3daf47b hanja-chinese | tar -x -C $V34_ROOTS/v31 --strip-components=1
        git -C work/happystudy archive c0900ab hanja-chinese | tar -x -C $V34_ROOTS/v33 --strip-components=1
   실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v39/mixed_version.py
"""
import functools, http.server, socketserver, threading, json, time, hashlib, pathlib, mimetypes, traceback
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

import os
ROOTS = pathlib.Path(os.environ.get('V36_ROOTS', '/workspace/work/hanja-v39-qa/roots'))   # git archive 3daf47b(v31)·c0900ab(v33)의 hanja-chinese/
OURS = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
BASE_PATH = '/happystudy/hanja-chinese/'
roots = [None]
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        path = urlsplit(self.path).path
        if not path.startswith(BASE_PATH): return self.send_error(404)
        name = path[len(BASE_PATH):] or 'index.html'
        root = roots[0]
        f = root / name
        if not f.exists() or not f.is_file(): return self.send_error(404)
        buf = f.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
        self.send_header('Content-Length', str(len(buf)))
        self.send_header('Cache-Control','no-cache')
        self.end_headers()
        try: self.wfile.write(buf)
        except OSError: pass
class S(socketserver.ThreadingTCPServer):
    allow_reuse_address=True; daemon_threads=True; request_queue_size=128
srv = S(('127.0.0.1', 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_address[1]}{BASE_PATH}'
OUT = pathlib.Path(__file__).resolve().parent
res = {}
def log(*a): print(*a, flush=True)
def check(name, ok, detail=''):
    res[name] = {'ok': bool(ok), 'detail': str(detail)[:500]}
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' :: ' + str(detail)[:400]), flush=True)
    return bool(ok)

def start(p):
    b = p.get_by_text('시작하기', exact=True).first
    if b.is_visible(): b.tap(); p.wait_for_timeout(450)
def tap(p, *sels):
    for s in sels:
        p.locator(s).first.tap(); p.wait_for_timeout(150)
def enter_exam(p, lv='3'):
    p.evaluate("() => window.__hanjaApp.openTrain('exam')"); p.wait_for_timeout(180)
    tap(p, '[data-extab="hsk"]', '[data-exmode="ibt"]', f'[data-exlv="{lv}"]', '[data-exprac="real"]', '#exGo'); p.wait_for_timeout(280)
def measure(p):
    return p.evaluate("""()=>{const A=window.__hanjaApp,e=A.examState();
      return {ver:A.appVersion,i:e?e.i:-1,ans:e?e.ans.slice(0,4).map(x=>x&&x.pick):[],done:e?e.ans.filter(x=>x&&x.done).length:-1,
        draft:e&&e.draft&&e.draft[60],typed:e&&e.typed&&e.typed[60],val:document.querySelector('#exPyIn')?document.querySelector('#exPyIn').value:null,
        prompts:e?e.qs.map(q=>q.prompt).join('|'):''};}""")
def stores(p):
    return p.evaluate("""()=>{const g=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}};
      const n=g('hj.exam2.pending.v3'), o=g('hj.exam2.pending'), h=g('hj.exam2.hist')||[], d=g('hj.exam2.done')||{};
      return {new: n&&{v:n.v,rev:n.rev,sub:n.submitted,i:n.i,done:n.ans?n.ans.filter(a=>a&&a.done).length:0,attemptId:n.attemptId,ans:n.ans?n.ans.slice(0,4).map(a=>a&&a.pick):[]},
              old: o&&{v:o.v,rev:o.rev,sub:o.submitted,i:o.i,done:o.ans?o.ans.filter(a=>a&&a.done).length:0,cleared:o.cleared},
              hist:h.length,histLast:h[0]&&h[0].label,doneIds:Object.keys(d).length,
              caches:null};}""")
def caches_keys(p):
    return p.evaluate("async()=>{const ks=await caches.keys();const out={};for(const k of ks){out[k]=(await(await caches.open(k)).keys()).length}return out;}")
def open_page(ctx, errs):
    p = ctx.new_page(); p.set_default_timeout(12000)
    p.on('console', lambda m: errs.append(('console',m.text)) if m.type=='error' else None)
    p.on('pageerror', lambda e: errs.append(('page',str(e))))
    return p

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--disable-dev-shm-usage'])
    try:
        # ---------- T1: v33 -> v39 single tab upgrade ----------
        log('\n=== T1 v33->v39 single tab upgrade ===')
        roots[0] = ROOTS/'v33'
        ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        errs=[]; p = open_page(ctx, errs)
        p.goto(URL, wait_until='load', timeout=60000)
        p.wait_for_function('!!navigator.serviceWorker.controller', timeout=60000)
        p.wait_for_timeout(700); start(p)
        check('T1 initial v33', p.evaluate('window.__hanjaApp.appVersion')=='v33', caches_keys(p))
        enter_exam(p)
        tap(p, '[data-xo="1"]', '#exNext', '[data-xo="2"]', '#exOmr', '[data-jump="60"]')
        p.locator('#exPyIn').fill('xuéxí'); p.wait_for_timeout(200)
        tap(p, '[data-word="学习"]')
        p.locator('#exPyIn').fill('jīdàn'); p.wait_for_timeout(750)
        orig = measure(p)
        # switch server to v39 (use ours)
        roots[0] = OURS
        p.evaluate("async()=>{const r=await navigator.serviceWorker.ready; await r.update();}")
        p.locator('#swVerBar button:has-text("새로고침")').wait_for(timeout=30000)
        p.wait_for_timeout(500)
        bar = p.locator('#swVerBar').inner_text()
        check('T1 v39 notice bar on v33 tab, still v33', '새 버전이 준비됐어요' in bar and p.evaluate('window.__hanjaApp.appVersion')=='v33', bar)
        with p.expect_navigation(timeout=30000):
            tap(p, '#swVerBar button:has-text("새로고침")')
        p.wait_for_timeout(800); start(p)
        check('T1 after reload v39', p.evaluate('window.__hanjaApp.appVersion')=='v39', p.evaluate('window.__hanjaApp.appVersion'))
        ck = caches_keys(p)
        check('T1 cache v39 49 entries only', ck == {'hanja-chinese-v39':49}, ck)
        p.evaluate("() => window.__hanjaApp.openTrain('exam')"); p.wait_for_timeout(200)
        tap(p, '[data-extab="hsk"]', '[data-exlv="3"]')
        card = p.locator('#exResume').inner_text() if p.locator('#exResume').count() else ''
        check('T1 resume card shows 3/70', '이어 풀 답안이 있어요' in card and '3/70' in card, card)
        tap(p, '#exResumeGo'); p.wait_for_timeout(400)
        cur = measure(p)
        check('T1 resume restores i=60, answers, draft', cur['i']==60 and cur['ans']==orig['ans'] and cur['draft']=='jīdàn' and cur['val']=='jīdàn' and cur['prompts']==orig['prompts'], cur)
        st = stores(p)
        check('T1 new key v3 + mirror old key', bool(st['new']) and st['new']['v']==3 and bool(st['new']['attemptId']) and bool(st['old']) and st['old']['rev']==st['new']['rev'], st)
        # offline reload
        ctx.set_offline(True)
        r = p.reload(wait_until='load', timeout=30000); p.wait_for_timeout(800); start(p)
        check('T1 offline reload served v39', r.status==200 and p.evaluate('window.__hanjaApp.appVersion')=='v39', r.status)
        ctx.set_offline(False)
        check('T1 console errors 0', len(errs)==0, errs[:3])
        ctx.close()

        # ---------- T2: mixed v31 tab + v39 tab (R32-05) ----------
        log('\n=== T2 mixed v31->v39 ===')
        roots[0] = ROOTS/'v31'
        ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        errs=[]; A = open_page(ctx, errs)
        A.goto(URL, wait_until='load', timeout=60000)
        A.wait_for_function('!!navigator.serviceWorker.controller', timeout=60000)
        A.wait_for_timeout(700); start(A)
        check('T2 initial v31 cache', A.evaluate('window.__hanjaApp.appVersion')=='v31', caches_keys(A))
        enter_exam(A)
        tap(A, '[data-xo="1"]', '#exNext', '[data-xo="2"]', '#exOmr', '[data-jump="60"]')
        A.locator('#exPyIn').fill('xuéxí'); A.wait_for_timeout(200)
        tap(A, '[data-word="学习"]')
        A.locator('#exPyIn').fill('jīdàn'); A.wait_for_timeout(750)
        orig = measure(A)
        # switch server to v39 ; A gets new SW
        roots[0] = OURS
        A.evaluate("async()=>{const r=await navigator.serviceWorker.ready; await r.update();}")
        A.locator('#swVerBar button:has-text("새로고침")').wait_for(timeout=30000)
        A.wait_for_timeout(400)
        check('T2 v31 A still old while v39 worker active', A.evaluate('window.__hanjaApp.appVersion')=='v31', A.evaluate('window.__hanjaApp.appVersion'))
        # open B on v39
        B = open_page(ctx, errs)
        B.goto(URL, wait_until='load', timeout=60000); B.wait_for_timeout(800); start(B)
        check('T2 B is v39', B.evaluate('window.__hanjaApp.appVersion')=='v39', B.evaluate('window.__hanjaApp.appVersion'))
        B.evaluate("() => window.__hanjaApp.openTrain('exam')"); B.wait_for_timeout(200)
        tap(B, '[data-extab="hsk"]', '[data-exlv="3"]')
        cardB = B.locator('#exResume').inner_text() if B.locator('#exResume').count() else ''
        check('T2 B sees legacy resume 3/70', '이어 풀 답안이 있어요' in cardB and '3/70' in cardB, cardB)
        tap(B, '#exResumeGo'); B.wait_for_timeout(450)
        stB0 = stores(B)
        check('T2 B migrated into new key v3', bool(stB0['new']) and stB0['new']['v']==3 and stB0['new']['done']==3 and bool(stB0['new']['attemptId']), stB0)
        tap(B, '#exOmr', '[data-jump="2"]', '[data-xo="1"]'); B.wait_for_timeout(400)
        mB = measure(B); stB1 = stores(B)
        check('T2 B has four answers i=2', mB['done']==4 and mB['i']==2 and stB1['new']['done']==4 and stB1['new']['i']==2, {'mB':mB,'new':stB1['new']})
        # keep A (v31) open >6s so its 5s timer overwrites legacy key
        A.wait_for_timeout(6500)
        st_mid = stores(B)
        old_v = st_mid['old']['v'] if st_mid['old'] else None
        check('T2 A periodic save overwrote legacy key (v1) but new key intact (4 answers, i=2)',
              old_v==1 and st_mid['new']['done']==4 and st_mid['new']['i']==2 and mB['done']==4,
              {'old':st_mid['old'],'new':st_mid['new']})
        # B still functional: state intact
        mB2 = measure(B)
        check('T2 B state unchanged after A save', mB2['done']==4 and mB2['i']==2, mB2)
        B.close(); A.wait_for_timeout(300)
        # A taps reload (v31 saves v1 then reloads to v39)
        with A.expect_navigation(timeout=30000):
            tap(A, '#swVerBar button:has-text("새로고침")')
        A.wait_for_timeout(800); start(A)
        check('T2 A now v39', A.evaluate('window.__hanjaApp.appVersion')=='v39', A.evaluate('window.__hanjaApp.appVersion'))
        A.evaluate("() => window.__hanjaApp.openTrain('exam')"); A.wait_for_timeout(200)
        tap(A, '[data-extab="hsk"]', '[data-exlv="3"]')
        cardA = A.locator('#exResume').inner_text() if A.locator('#exResume').count() else ''
        check('T2 A resume card 4/70 (B answer preserved)', '이어 풀 답안이 있어요' in cardA and '4/70' in cardA, cardA)
        tap(A, '#exResumeGo'); A.wait_for_timeout(450)
        mA = measure(A); stA = stores(A)
        check('T2 A resumed: 4 answers, i=2, same prompts as B', mA['done']==4 and mA['i']==2 and mA['ans'][:3]==[1,2,1] and mA['prompts']==orig['prompts'], mA)
        check('T2 A mirror old key current', stA['old']['rev']==stA['new']['rev'] and stA['old']['v']==3 and stA['old']['done']==4, stA)
        check('T2 console errors 0', len(errs)==0, errs[:3])
        ctx.close()

        # ---------- T3: mixed v31 duplicate submit ----------
        log('\n=== T3 mixed v31->v39 duplicate submit ===')
        roots[0] = ROOTS/'v31'
        ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        errs=[]; A = open_page(ctx, errs)
        A.goto(URL, wait_until='load', timeout=60000)
        A.wait_for_function('!!navigator.serviceWorker.controller', timeout=60000)
        A.wait_for_timeout(700); start(A)
        enter_exam(A)
        tap(A, '[data-xo="1"]', '#exNext', '[data-xo="2"]')
        A.wait_for_timeout(300)
        roots[0] = OURS
        A.evaluate("async()=>{const r=await navigator.serviceWorker.ready; await r.update();}")
        A.locator('#swVerBar button:has-text("새로고침")').wait_for(timeout=30000)
        B = open_page(ctx, errs)
        B.goto(URL, wait_until='load', timeout=60000); B.wait_for_timeout(800); start(B)
        B.evaluate("() => window.__hanjaApp.openTrain('exam')"); B.wait_for_timeout(200)
        tap(B, '[data-extab="hsk"]', '[data-exlv="3"]', '#exResumeGo'); B.wait_for_timeout(450)
        tap(B, '#exOmr', '[data-jump="2"]', '[data-xo="1"]')
        B.wait_for_timeout(300)
        tap(B, '#exOmr', '[data-jump="69"]', '#exNext', '#exYes'); B.wait_for_timeout(600)
        stB = stores(B)
        check('T3 B submit: hist 1, submitted, done 1', stB['hist']==1 and stB['new']['sub'] is True and stB['doneIds']==1, stB)
        B.close(); A.wait_for_timeout(300)
        with A.expect_navigation(timeout=30000):
            tap(A, '#swVerBar button:has-text("새로고침")')
        A.wait_for_timeout(800); start(A)
        A.evaluate("() => window.__hanjaApp.openTrain('exam')"); A.wait_for_timeout(200)
        tap(A, '[data-extab="hsk"]', '[data-exlv="3"]')
        has_resume = A.locator('#exResume').count()>0 and A.locator('#exResume').is_visible()
        stA = stores(A)
        check('T3 A after reload: no resume, hist still 1', (not has_resume) and stA['hist']==1 and stA['doneIds']==1, stA)
        check('T3 console errors 0', len(errs)==0, errs[:3])
        ctx.close()

        # ---------- T4: mixed v33->v39 ----------
        log('\n=== T4 mixed v33->v39 ===')
        roots[0] = ROOTS/'v33'
        ctx = b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        errs=[]; A = open_page(ctx, errs)
        A.goto(URL, wait_until='load', timeout=60000)
        A.wait_for_function('!!navigator.serviceWorker.controller', timeout=60000)
        A.wait_for_timeout(700); start(A)
        enter_exam(A)
        tap(A, '[data-xo="2"]', '#exNext', '[data-xo="1"]'); A.wait_for_timeout(300)
        roots[0] = OURS
        A.evaluate("async()=>{const r=await navigator.serviceWorker.ready; await r.update();}")
        A.locator('#swVerBar button:has-text("새로고침")').wait_for(timeout=30000)
        B = open_page(ctx, errs)
        B.goto(URL, wait_until='load', timeout=60000); B.wait_for_timeout(800); start(B)
        B.evaluate("() => window.__hanjaApp.openTrain('exam')"); B.wait_for_timeout(200)
        tap(B, '[data-extab="hsk"]', '[data-exlv="3"]')
        cardB = B.locator('#exResume').inner_text() if B.locator('#exResume').count() else ''
        check('T4 B v39 sees v33 pending', '이어 풀 답안이 있어요' in cardB and '2/70' in cardB, cardB)
        tap(B, '#exResumeGo'); B.wait_for_timeout(400)
        tap(B, '#exNext', '[data-xo="0"]'); B.wait_for_timeout(400)   # answer #3
        mB = measure(B)
        check('T4 B has 3 answers i=2', mB['done']==3 and mB['i']==2, mB)
        A.wait_for_timeout(6500)   # v33 tab periodic save; rev guard/mirror should keep new key
        stM = stores(B)
        check('T4 v33 A save did not damage new key (3 answers, i=2)', stM['new']['done']==3 and stM['new']['i']==2, stM)
        B.close(); A.wait_for_timeout(300)
        with A.expect_navigation(timeout=30000):
            tap(A, '#swVerBar button:has-text("새로고침")')
        A.wait_for_timeout(800); start(A)
        A.evaluate("() => window.__hanjaApp.openTrain('exam')"); A.wait_for_timeout(200)
        tap(A, '[data-extab="hsk"]', '[data-exlv="3"]')
        cardA = A.locator('#exResume').inner_text() if A.locator('#exResume').count() else ''
        check('T4 A v39 resume card 3/70', '이어 풀 답안이 있어요' in cardA and '3/70' in cardA, cardA)
        tap(A, '#exResumeGo'); A.wait_for_timeout(400)
        mA = measure(A)
        check('T4 A resumed: 3 answers i=2 picks [2,1,0]', mA['done']==3 and mA['i']==2 and mA['ans'][:3]==[2,1,0], mA)
        check('T4 console errors 0', len(errs)==0, errs[:3])
        ctx.close()
    except Exception:
        traceback.print_exc(); res['_exception'] = traceback.format_exc()[-1500:]
    finally:
        (OUT/'results-v39-mixed.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
        b.close(); srv.shutdown(); srv.server_close()
