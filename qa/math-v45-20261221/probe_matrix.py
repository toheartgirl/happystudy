#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, re, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/happystudy/qa/math-v45-20261221'); SHOTS=ROOT/'shots'
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
def launch(pw):
    for i in range(12):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e: print('retry',i); time.sleep(2)
    raise SystemExit('no launch')
def main():
    h=functools.partial(_Q,directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address=True
    srv=socketserver.ThreadingTCPServer(('127.0.0.1',8902),h); srv.daemon_threads=True
    threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.3)
    kinds = os.environ.get('KINDS','add,sub,mix,mul,div,mdiv,frac,dec,pat,shape,ratio,eq,app,all').split(',')
    with sync_playwright() as pw:
        b=launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg=ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto('http://127.0.0.1:8902/happystudy/math-racing/', wait_until='load', timeout=60000)
        pg.wait_for_timeout(700)
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
        pg.evaluate("__mgr.lang('ko')")
        for ci,kind in enumerate(kinds):
            lv='chal'
            try:
                print(f'[{ci}] {kind}/{lv} -> home+start', flush=True)
                pg.evaluate("(a)=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} } var c=__mgr.cfg(); c.kind=a[0]; c.level=a[1]; c.speed='mid'; c.course='50'; __mgr.start();}", [kind,lv])
                t0=time.time(); ok=False
                while time.time()-t0<25:
                    st=pg.evaluate("__mgr.state()")
                    if st.get('phase')=='run': ok=True; break
                    pg.wait_for_timeout(100)
                print('   run?', ok, round(time.time()-t0,1), 'cur', pg.evaluate("__mgr.cur()")['kind'], flush=True)
                for j in range(8):
                    cur=pg.evaluate("__mgr.cur()")
                    dom=pg.evaluate("""()=>{const q=document.getElementById('qExpr'); const bs=[...document.querySelectorAll('#choices .ans')]; return {qw:q.classList.contains('wordq'), sh:q.scrollHeight, fs:parseFloat(getComputedStyle(q).fontSize), sw:q.scrollWidth, cw:q.clientWidth, btns:bs.map(b=>b.textContent)};}""")
                    pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(40)
                print('   8 sampled ok; wrong...', flush=True)
                cur=pg.evaluate("__mgr.cur()")
                pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(80)
                tip=pg.evaluate("__mgr.whyTip()")
                pg.wait_for_timeout(2100)
                pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(100)
                print('   wrong/why ok:', tip['on'], tip['why'], '|', (cur['why'][:50] if cur.get('why') else ''), flush=True)
            except Exception as e:
                print('   CRASH/EXC at', kind, str(e)[:200], flush=True)
                print('   logs tail:', logs[-5:])
                break
        print('done. errors:', [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:5], 'total logs', len(logs))
        try: b.close()
        except Exception: pass
    srv.shutdown()
main()
