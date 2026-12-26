#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v57')
SHOTS = ROOT / 'garage'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9459'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');localStorage.setItem('mgr_lang','ko');}catch(e){}"
CARS=['cat','catf1','catbubble','truck','suv','sedan','coupe','sports','race','muscle','ship','goldf1']
COLS=['pink','red','orange','amber','lime','mint','cyan','violet','pearl','midnight']
KO={'pink':'핑크','red':'레드','orange':'오렌지','amber':'앰버','lime':'라임','mint':'민트','cyan':'시안','violet':'바이올렛','pearl':'펄 화이트','midnight':'미드나잇'}

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def pick_color(pg, col):
    pg.evaluate("""(ko)=>{ var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf(ko)>=0); if(b) b.click(); return b?b.getAttribute('aria-label'):null; }""", KO[col])
    pg.wait_for_timeout(450)

def main():
    serve()
    out={}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; bad=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-80:])) if r.status>=400 else None)
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
        for _ in range(50):
            hd=pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=35 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900)
        # every car x every color
        for ci,cid in enumerate(CARS):
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", ci); pg.wait_for_timeout(450)
            for col in COLS:
                pick_color(pg, col)
                st=pg.evaluate("(()=>{var h=__mgr.hd(); var pr=__mgr.hdHeroProbe('%s','%s'); return {car:__mgr.cfg().car, col:__mgr.cfg().color, hero:h.hero, mode:h.heroMode, data:h.heroData, src:h.heroSrc.slice(0,60), stat:pr.stat, livery:pr.livery, isLivery:pr.isLivery, dataP:pr.data};})()" % (cid, col))
                out['%s|%s'%(cid,col)]=st
            if cid in ('truck','suv','sedan','sports','race','cat'):
                pick_color(pg,'orange' if cid=='truck' else ('pink' if cid=='suv' else 'cyan'))
                pg.screenshot(path=str(SHOTS/('garage_%s.png'%cid)))
        # explicit shots: truck+orange in garage and home
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[3].click()"); pg.wait_for_timeout(400)
        pick_color(pg,'orange'); pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS/'garage_truck_orange_390.png'))
        g=pg.evaluate("__mgr.hd()"); print('truck orange garage:', {k:g.get(k) for k in ('hero','heroMode','heroData','heroSrc','note','heroTxt')})
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(600)
        pg.screenshot(path=str(SHOTS/'home_truck_orange_390.png'))
        h=pg.evaluate("__mgr.hd()"); print('truck orange home:', {k:h.get(k) for k in ('homeHero','homeMode','heroData','heroSrc','homeTxt')})
        # toggle 360 then back
        pg.evaluate("document.getElementById('hdHomeToggle').click()"); pg.wait_for_timeout(600)
        h2=pg.evaluate("__mgr.hd()"); print('after toggle 360:', {k:h2.get(k) for k in ('homeHero','homeMode','homeTxt')})
        pg.evaluate("document.getElementById('hdHomeToggle').click()"); pg.wait_for_timeout(600)
        h3=pg.evaluate("__mgr.hd()"); print('after toggle back:', {k:h3.get(k) for k in ('homeHero','homeMode','homeTxt')})
        # switch color while in 360 stays 360
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(500)
        pick_color(pg,'cyan'); g2=pg.evaluate("__mgr.hd()"); print('360 + pick cyan stays:', {k:g2.get(k) for k in ('hero','heroMode','heroTxt')})
        pick_color(pg,'orange'); pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS/'garage_truck_orange_360.png'))
        (ROOT/'garage_v57.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
        errs=[l for l in logs if 'PAGEERROR' in l or l.startswith('error')]
        print('ERRS', errs[:5]); print('BAD', bad[:5])
        b.close()

if __name__=='__main__':
    main()
