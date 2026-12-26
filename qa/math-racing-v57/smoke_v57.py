#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v57')
SHOTS = ROOT / 'smoke'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9457'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');localStorage.setItem('mgr_lang','ko');}catch(e){}"

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def main():
    serve()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; bad=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-80:])) if r.status>=400 else None)
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=60000)
        pg.wait_for_timeout(2500)
        print('title video:', json.dumps(pg.evaluate("__mgr.tsVideo()"), ensure_ascii=False))
        pg.screenshot(path=str(SHOTS/'title.png'))
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(800)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        print('home6:', pg.evaluate("""()=>{const g=id=>{const e=document.getElementById(id); if(!e) return null; const r=e.getBoundingClientRect(); return {t:Math.round(r.top),b:Math.round(r.bottom),h:Math.round(r.height),w:Math.round(r.width),txt:e.innerText.replace(/\\s+/g,' ')};}; return {vl:g('pitBtn'), vr:g('pracBtn'), th:g('theatreBtn'), home:(()=>{const h=document.getElementById('home'); return {sh:h.scrollHeight,ch:h.clientHeight,sw:h.scrollWidth,cw:h.clientWidth};})()};}"""))
        pg.screenshot(path=str(SHOTS/'home.png'))
        # pit
        pg.evaluate("document.getElementById('pitBtn').click()"); pg.wait_for_timeout(1200)
        p=pg.evaluate("__mgr.pit()"); print('pit open:', {k:p[k] for k in ('on','stage','theme','title','step','expr','gauge','gaugeTxt','stages','poster','posterOk','vidSrc','vidPaused')}, 'themes', [t['txt'] for t in p['themes']], 'choices', [c['txt'] for c in p['choices']])
        pg.screenshot(path=str(SHOTS/'pit_1.png'))
        # wrong first
        w=pg.evaluate("__mgr.pitWrong()"); pg.wait_for_timeout(400)
        p=pg.evaluate("__mgr.pit()"); print('pit wrong:', w, p['toast'][:120], 'wrongs', p['wrongs'])
        pg.screenshot(path=str(SHOTS/'pit_wrong.png'))
        for i in range(4):
            pg.wait_for_timeout(350)
            ok=pg.evaluate("__mgr.pitCorrect()"); pg.wait_for_timeout(1100)
            p=pg.evaluate("__mgr.pit()"); print('pit correct', i, ok, 'stage', p['stage'], 'gauge', p['gauge'], 'doneOn', p['doneOn'], 'toast', p['toast'][:40])
            if i==1: pg.screenshot(path=str(SHOTS/'pit_2.png'))
        p=pg.evaluate("__mgr.pit()"); print('pit done:', {k:p[k] for k in ('doneOn','doneT','doneTime','doneBest','doneMeta','best')})
        pg.screenshot(path=str(SHOTS/'pit_done.png'))
        print('storage:', pg.evaluate("__mgr.v57()"))
        pg.evaluate("document.getElementById('pitClose').click()"); pg.wait_for_timeout(400)
        print('pit closed:', pg.evaluate("__mgr.pit().on"))
        # prac sheet
        pg.evaluate("document.getElementById('pracBtn').click()"); pg.wait_for_timeout(900)
        ps=pg.evaluate("__mgr.pracSheet()"); print('prac sheet:', {k:ps[k] for k in ('open','title','now','count','mini')}, [(c['id'],c['name'],c['imgOk']) for c in ps['cards']])
        pg.screenshot(path=str(SHOTS/'prac_sheet.png'))
        # preview video
        pg.evaluate("document.querySelector('#pracList .vPrev').click()"); pg.wait_for_timeout(1800)
        pl=pg.evaluate("__mgr.player()"); print('player:', {k:pl[k] for k in ('open','id','src','readyState','paused','cur')})
        pg.evaluate("document.getElementById('vpClose').click()"); pg.wait_for_timeout(300)
        # start sakura
        print('start:', pg.evaluate("__mgr.pracStart('track-sakura')"))
        t0=time.time()
        while time.time()-t0<25 and pg.evaluate("__mgr.state().phase")!='run': pg.wait_for_timeout(100)
        pg.wait_for_timeout(700)
        pr=pg.evaluate("__mgr.prac()"); st=pg.evaluate("__mgr.state()")
        print('prac run:', {k:pr[k] for k in ('on','track','bg','name','endShown','endTxt','timeLab','timeTxt','gateTxt','scene','lap','hdView','bgOverride')}, 'phase', st['phase'], 'course', st['course'])
        print('hd:', pg.evaluate("(()=>{var h=__mgr.hd(); return {drawn:h.drawn, info:h.info, view:h.view, crisp:h.crisp};})()"))
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(SHOTS/'prac_run.png'))
        # wrong answer → toast
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(500)
        print('toast1:', json.dumps(pg.evaluate("__mgr.pracToast()"), ensure_ascii=False)[:400])
        pg.wait_for_timeout(600)
        print('toast2:', json.dumps(pg.evaluate("__mgr.pracToast()"), ensure_ascii=False)[:500])
        pg.screenshot(path=str(SHOTS/'prac_toast.png'))
        c=pg.evaluate("__mgr.cur()"); print('cur:', c['expr'], c['ansText'], 'why:', (c['why'] or c['whyEn'])[:80])
        # correct after lock 2s
        pg.wait_for_timeout(2200); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(600)
        print('after correct:', pg.evaluate("__mgr.state()")['passed'], pg.evaluate("__mgr.prac().toastOn"))
        # end practice
        pg.evaluate("document.getElementById('pracEnd').click()"); pg.wait_for_timeout(600)
        print('after end:', pg.evaluate("__mgr.state().screen"), pg.evaluate("__mgr.prac().on"), 'body class', pg.evaluate("document.body.className"))
        errs=[l for l in logs if 'PAGEERROR' in l or l.startswith('error')]
        print('ERRS', errs[:6]); print('BAD', bad[:8])
        b.close()

if __name__=='__main__':
    main()
