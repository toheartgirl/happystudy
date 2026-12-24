#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v45 주행 콘텐츠 매트릭스 — 종류별 실제 레이스에서 문제·보기·해설·오답카드 검증 (배치 실행)."""
import os, sys, time, json, re, math, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT','8923'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
      '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
RESULTS = []

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def chk(name, cond, extra=''):
    RESULTS.append({'group':'D. 매트릭스', 'name':name, 'ok':bool(cond), 'extra':str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if str(extra) else ''), flush=True)

def launch(pw):
    for i in range(12):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e: print('retry', i, flush=True); time.sleep(2)
    raise SystemExit('launch failed')

def main():
    h=functools.partial(_Q, directory='/workspace/tmp/serve')
    socketserver.ThreadingTCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',PORT),h); srv.daemon_threads=True
    threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
    batch = os.environ.get('BATCH','all')
    if batch == '1': combos = [(k,'chal') for k in 'add,sub,mix,mul,div,mdiv,frac,dec'.split(',')]
    elif batch == '2': combos = [(k,'chal') for k in 'pat,shape,ratio,eq,app'.split(',')] + [('all',lv) for lv in ['low','mid','high','chal']]
    else: combos = [(k,'chal') for k in 'add,sub,mix,mul,div,mdiv,frac,dec,pat,shape,ratio,eq,app,all'.split(',')] + [('all',lv) for lv in ['low','mid','high']]
    langs = os.environ.get('LANGS','ko,en').split(',')
    with sync_playwright() as pw:
        b=launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        pg=ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(700)
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        for ci,(kind,lv) in enumerate(combos):
            try:
                pg.evaluate("(a)=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} } var c=__mgr.cfg(); c.kind=a[0]; c.level=a[1]; c.speed='mid'; c.course='50'; __mgr.start();}", [kind,lv])
                t0=time.time(); ok=False
                while time.time()-t0<25:
                    st=pg.evaluate("__mgr.state()")
                    if st.get('phase')=='run': ok=True; break
                    pg.wait_for_timeout(100)
                if not ok:
                    chk('D %s/%s 시작' % (kind,lv), False, 'no run phase'); continue
                fail=[]; sampled=0; decs=0; words=0
                for j in range(8):
                    cur=pg.evaluate("__mgr.cur()")
                    dom=pg.evaluate("""()=>{const q=document.getElementById('qExpr'); const bs=[...document.querySelectorAll('#choices .ans')];
                      return {qw:q.classList.contains('wordq'), qhtml:q.innerHTML, sw:q.scrollWidth, cw:q.clientWidth, sh:q.scrollHeight, ch:q.clientHeight,
                              fs:parseFloat(getComputedStyle(q).fontSize), btns:bs.map(b=>b.textContent), bhtml:bs.map(b=>b.innerHTML), qtxt:q.textContent};}""")
                    sampled+=1
                    e=[]
                    if len(dom['btns'])!=3: e.append('btns-%d'%len(dom['btns']))
                    if any(not t.strip() for t in dom['btns']): e.append('empty-btn')
                    if not (cur.get('why') and cur.get('whyEn')): e.append('no-why')
                    if not re.search(r'[가-힣]', cur.get('why') or ''): e.append('why-ko-missing')
                    if re.search(r'[가-힣]', cur.get('whyEn') or ''): e.append('whyEn-has-ko')
                    if kind!='all' and cur['kind']!=kind: e.append('kind-%s'%cur['kind'])
                    isword = ('tk word' in dom['qhtml'])
                    if dom['qw']!=isword: e.append('wordq-mismatch')
                    if isword:
                        words+=1
                        if dom['sh'] > math.ceil(dom['fs']*1.24*2+12): e.append('word-3lines sh=%d fs=%.1f'%(dom['sh'],dom['fs']))
                    else:
                        if dom['sw'] > dom['cw']+2: e.append('expr-overflow sw=%d cw=%d'%(dom['sw'],dom['cw']))
                    if 'NaN' in dom['qhtml'] or 'undefined' in dom['qhtml'] or any(('NaN' in x or 'undefined' in x) for x in dom['bhtml']): e.append('html-nan')
                    if cur.get('dec'):
                        decs+=1
                        for t in dom['btns']:
                            if not re.match(r'^\d+(\.\d+)?$', t.strip()): e.append('dec-btn:'+t)
                        ansv = cur['ans']['n']/cur['ans']['d']
                        vals=[float(re.sub(r'[^0-9.\-]','',t)) for t in dom['btns']]
                        if not any(abs(v-ansv)<1e-6 for v in vals): e.append('dec-ans-missing %s vs %s'%(vals,ansv))
                    elif not cur.get('frac'):
                        ansv = cur['ans']['n']/cur['ans']['d']
                        try:
                            vals=[float(re.sub(r'[^0-9.\-]','',t)) for t in dom['btns']]
                            if not any(abs(v-ansv)<1e-6 for v in vals): e.append('ans-btn-missing %s vs %s'%(vals,ansv))
                        except Exception: e.append('btn-parse')
                    if e: fail.append([cur['kind'], e, dom['qtxt'][:70]])
                    pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(40)
                # wrong answer -> why card + lock + state
                cur=pg.evaluate("__mgr.cur()")
                pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(90)
                tip=pg.evaluate("__mgr.whyTip()"); qs=pg.evaluate("document.getElementById('qState').textContent")
                stt=pg.evaluate("__mgr.state()"); lock=pg.evaluate("document.getElementById('choices').classList.contains('lock2')")
                exp='💡 '+(cur.get('why') or cur.get('whyEn'))
                if not (tip['on'] and tip['why']): fail.append(['whyTip-off',tip])
                elif tip['text'].strip()!=exp.strip(): fail.append(['whyTip-text',tip['text'][:70],exp[:70]])
                if '해설' not in qs: fail.append(['qstate',qs])
                if stt['pen']!=1: fail.append(['pen',stt['pen']])
                if not lock: fail.append(['lock'])
                if kind in ('dec','pat','shape','ratio','eq','app','all') and j==7:
                    pass
                if kind in ('shape','ratio','eq','app') and (lv=='chal'):
                    try: pg.screenshot(path=str(SHOTS/('mx_%s_%s_wrong.png'%(kind,lv))))
                    except Exception: pass
                pg.wait_for_timeout(2150)
                if pg.evaluate("document.getElementById('choices').classList.contains('lock2')"): fail.append(['lock-stuck'])
                pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(110)
                if pg.evaluate("__mgr.whyTip()")['on']: fail.append(['whyTip-still-on'])
                chk('D %s/%s: 8문제 × 보기3·정답일치·해설·오답카드' % (kind,lv), not fail, {'sampled':sampled,'dec':decs,'word':words,'fail':fail[:3],'qtag': (pg.evaluate("document.getElementById('qTag').textContent") if kind=='all' else '')})
            except Exception as ex:
                chk('D %s/%s 실행' % (kind,lv), False, 'EXC '+str(ex)[:150])
                print('CRASH at', kind, lv, 'logs', logs[-3:], flush=True)
                break
        # 영어 모드 해설 카드 확인 (dec/high)
        try:
            pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(300)
            pg.evaluate("(a)=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} } var c=__mgr.cfg(); c.kind='dec'; c.level='high'; __mgr.start(); }", [])
            t0=time.time(); ok=False
            while time.time()-t0<25:
                if pg.evaluate("__mgr.state()").get('phase')=='run': ok=True; break
                pg.wait_for_timeout(100)
            cur=pg.evaluate("__mgr.cur()")
            pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(90)
            tip=pg.evaluate("__mgr.whyTip()"); qs=pg.evaluate("document.getElementById('qState').textContent")
            chk('D EN 모드 오답 해설 카드(whyEn)·qstate', ok and tip['on'] and tip['text'].strip()==('💡 '+cur['whyEn']).strip() and ('tip' in qs.lower()) and not re.search(r'[가-힣]', tip['text']), {'tip':tip['text'][:90],'qs':qs})
            pg.wait_for_timeout(2150)
        except Exception as ex:
            chk('D EN 모드 오답 해설 카드', False, str(ex)[:120])
        errs=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('D 콘솔 오류 0(배치 %s)' % batch, not errs, errs[:3])
        try: b.close()
        except Exception: pass
    srv.shutdown()
    ok=sum(1 for r in RESULTS if r['ok']); tot=len(RESULTS)
    print('\n==== MATRIX %s: %d/%d PASS ====' % (batch, ok, tot))
    (ROOT/('verify_matrix_v48_%s_results.json' % batch)).write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(0 if ok==tot else 1)

if __name__=='__main__': main()
