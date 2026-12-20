#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v45-20261221')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def launch(pw):
    for i in range(10):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e: print('retry', i); time.sleep(2)
    raise SystemExit('launch failed')

def run_case(pg, kind, level, lang, tag, first=False):
    url='http://127.0.0.1:8899/happystudy/math-racing/'
    if first:
        pg.goto(url, wait_until='load', timeout=60000)
        pg.wait_for_timeout(500)
    pg.evaluate("""(a)=>{ localStorage.setItem('cfg.kind',a[0]); localStorage.setItem('cfg.level',a[1]); localStorage.setItem('mgr_lang',a[2]); localStorage.setItem('cfg.speed','mid'); localStorage.setItem('cfg.course','50'); }""", [kind, level, lang])
    pg.goto(url, wait_until='load', timeout=60000)
    pg.wait_for_timeout(700)
    pg.evaluate("document.getElementById('tsEnter').click()")
    pg.wait_for_timeout(700)
    pg.evaluate("document.getElementById('startBtn').click()")
    # wait for run phase
    for _ in range(40):
        st = pg.evaluate("__mgr.state()")
        if st.get('phase') == 'run': break
        pg.wait_for_timeout(150)
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / (tag + '_q.png')))
    cur = pg.evaluate("__mgr.cur()")
    cls = pg.evaluate("document.getElementById('qExpr').className")
    geom = pg.evaluate("""()=>{var ex=document.getElementById('qExpr'); var b=document.getElementById('qBanner').getBoundingClientRect(); var r=ex.getBoundingClientRect(); return {sw:ex.scrollWidth,cw:ex.clientWidth,sh:ex.scrollHeight,ch:ex.clientHeight, bannerH:Math.round(b.height), bannerBottom:Math.round(b.bottom), exH:Math.round(r.height)};}""")
    print(tag, 'cur.kind', cur['kind'], 'expr:', cur['expr'][:160].replace('\n',' '), '| why:', (cur['why'] if lang=='ko' else cur['whyEn'])[:90], '| cls', cls, geom)
    # wrong answer
    pg.evaluate("__mgr.answerWrong()")
    pg.wait_for_timeout(250)
    tip = pg.evaluate("__mgr.whyTip()")
    qstate = pg.evaluate("document.getElementById('qState').textContent")
    lock = pg.evaluate("document.getElementById('choices').classList.contains('lock2')")
    pg.screenshot(path=str(SHOTS / (tag + '_wrong.png')))
    print(tag, 'wrong tip:', json.dumps(tip, ensure_ascii=False)[:200], '| qState:', qstate, '| lock', lock, '| pen', pg.evaluate("__mgr.state()")['pen'])
    # wait lock to clear
    pg.wait_for_timeout(2200)
    lock2 = pg.evaluate("document.getElementById('choices').classList.contains('lock2')")
    pg.evaluate("__mgr.answerCorrect()")
    pg.wait_for_timeout(350)
    tip2 = pg.evaluate("__mgr.whyTip()")
    st = pg.evaluate("__mgr.state()")
    print(tag, 'lock after 2.2s', lock2, '| after correct: tip on', tip2['on'], '| combo', st['combo'], '| qIdx', st['qIdx'])
    # finish and check review
    pg.evaluate("__mgr.finishNow()")
    pg.wait_for_timeout(2500)
    scr = pg.evaluate("document.body.getAttribute('data-screen')")
    pg.evaluate("document.getElementById('revToggle').click()")
    pg.wait_for_timeout(200)
    rev = pg.evaluate("__mgr.review()")
    pg.screenshot(path=str(SHOTS / (tag + '_result.png')))
    card = pg.evaluate("""()=>{var c=document.querySelector('.rcard').getBoundingClientRect(); var a=document.getElementById('ansPanel'); return {cardH:Math.round(c.height), top:Math.round(c.top), bottom:Math.round(c.bottom), vh:innerHeight};}""")
    print(tag, 'screen', scr, '| review', json.dumps(rev, ensure_ascii=False)[:240], '| card', card)
    return cur, tip

def main():
    h=functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',8899),h); srv.daemon_threads=True
    threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
    with sync_playwright() as pw:
        b=launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        pg=ctx.new_page()
        logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        cases=[('shape','chal','ko','30_shape_chal_ko'),('dec','high','ko','31_dec_high_ko'),('app','mid','en','32_app_mid_en'),('eq','low','ko','33_eq_low_ko')]
        for ii,c in enumerate(cases):
            try:
                run_case(pg, *c, first=(ii==0))
            except Exception as e:
                print('CASE FAIL', c, str(e)[:300])
        errs=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        print('errors', errs[:10], 'total logs', len(logs))
        b.close()
    srv.shutdown()

if __name__=='__main__': main()
