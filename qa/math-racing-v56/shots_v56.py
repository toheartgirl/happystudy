#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v56 대표 스크린샷 — downloads/mr-v56-*.png (운동 3프레임 합본 · 벚꽃/네온/데이라이트/은하/알프스 실주행 · 차고 360 색 변경 · 타이틀 · 홈 HD 화보)."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v56')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
DL = Path('/workspace/downloads'); DL.mkdir(parents=True, exist_ok=True)
OUT = Path('/workspace/tmp/v56final'); OUT.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9461'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
BASE55 = 'http://127.0.0.1:%d/happystudy/qa/math-racing-v56/v55base/' % PORT
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');}catch(e){}"

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def wait_phase(pg, ph, timeout=25):
    t0=time.time()
    while time.time()-t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

def open_page(pw, base=BASE):
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); logs=[]
    pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
    pg.add_init_script(SEED)
    pg.goto(base, wait_until='load', timeout=60000); pg.wait_for_timeout(1400)
    return b, pg, logs

def load_hd(pg):
    for _ in range(50):
        hd = pg.evaluate("__mgr.hd()")
        if len(hd['rdy'])>=35 and all(hd['rdy'].values()): return hd
        pg.wait_for_timeout(200)
    return hd

def main():
    srv = serve()
    with sync_playwright() as pw:
        # ---------- v56
        b, pg, logs = open_page(pw)
        pg.screenshot(path=str(DL/'mr-v56-title-screen-390.png'))
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(900)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        load_hd(pg); pg.wait_for_timeout(500)
        pg.screenshot(path=str(DL/'mr-v56-home-hd-390.png'))
        # 차고: SUV → 핑크 색상 칩 → 즉시 360° 3D
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900)
        for _ in range(30):
            if pg.evaluate("[...document.querySelectorAll('#carChips .hdThumbImg')].every(i=>i.complete&&i.naturalWidth>0)"): break
            pg.wait_for_timeout(150)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[4].click()"); pg.wait_for_timeout(700)
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('핑크')>=0); if(b) b.click(); }""")
        pg.wait_for_timeout(1100)
        pg.screenshot(path=str(DL/'mr-v56-garage-color-360.png'))
        # 복귀(고양이·핑크)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[0].click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(400)

        # 주행 샷
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg, 'run', 25)
        sc = pg.evaluate("__mgr.scenes()")
        cruise = pg.evaluate("__mgr.modes().mid.seg")
        def to_seg(seg, speed, sky, x):
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg)
            pg.evaluate("(o)=>{ __mgr.hdVars(o); }", {'speed':speed, 'sky':sky, 'x':x})
            pg.wait_for_timeout(500)
            pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(1))))")
        frames = {}
        for nm, tag, sky, x in [('사쿠라 스프링 그랑프리','sakura',14.0,0.5), ('네온 시티 그랑프리','neon',-8.0,-0.6), ('챔피언 스타디움','daylight',4.0,0.35),
                                 ('은하 아레나','galaxy',-12.0,0.4), ('알프스 스노우 서킷','alpine',10.0,-0.4), ('노을 스타디움','sunset',-6.0,0.5),
                                 ('화산 야간 그랑프리','volcano',8.0,-0.5), ('산호 해안 그랑프리','coral',-4.0,0.4)]:
            hit = [s for s in sc if s['name']==nm][-1]
            seg = hit['a']+26
            to_seg(seg, cruise*0.92, sky, x)
            p = OUT/('play_%s.png' % tag)
            pg.screenshot(path=str(p)); frames[tag]=p
        # 대표 4장 + extras
        for tag, dst in [('sakura','mr-v56-sakura-crisp-390.png'), ('neon','mr-v56-play-neon-390.png'), ('daylight','mr-v56-play-daylight-390.png'),
                         ('galaxy','mr-v56-play-galaxy-390.png'), ('alpine','mr-v56-play-alpine-390.png'), ('volcano','mr-v56-play-volcano-390.png'),
                         ('coral','mr-v56-play-coral-390.png'), ('sunset','mr-v56-play-sunset-390.png')]:
            Image.open(frames[tag]).save(DL/dst)
        # 3프레임 합본 (벚꽃: pos 0 → +200 → +500) — 토글 P.sky 고정, 속도 0.92 크루즈
        sak = [s for s in sc if s['name']=='사쿠라 스프링 그랑프리'][-1]; segS = sak['a']+26; z0 = segS*200
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", segS)
        pg.evaluate("(o)=>{ __mgr.hdVars(o); }", {'speed':cruise*0.92,'sky':10.0,'x':0.4})
        pg.wait_for_timeout(500)
        fr=[]
        for k, dz in enumerate([0, 200, 500]):
            pg.evaluate("(z)=>{ __mgr.hdVars({z:z}); }", z0+dz); pg.wait_for_timeout(300)
            pg.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(1))))")
            p = OUT/('motion_%d.png' % k); pg.screenshot(path=str(p)); fr.append((p, dz))
        ims=[Image.open(p).convert('RGB') for p,_ in fr]
        w,h=ims[0].size; cw=520; ch=int(h*cw/w)
        sheet=Image.new('RGB',(cw*3+16*4, ch+58),(12,10,20)); d=ImageDraw.Draw(sheet)
        for i,(im,(p,dz)) in enumerate(zip(ims,fr)):
            x=16+i*(cw+16); sheet.paste(im.resize((cw,ch)),(x,44))
            d.text((x+4,12), 'frame %d  ·  pos +%d m' % (i+1, dz), fill=(180,240,255))
            d.rectangle([x-1,43,x+cw,44+ch], outline=(80,220,255))
        sheet.save(DL/'mr-v56-motion-3frames.png')
        # v55 vs v56 비교 (벚꽃 같은 지점)
        b55, pg55, logs55 = open_page(pw, base=BASE55)
        load_hd(pg55)
        pg55.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg55,'run',25)
        sc55 = pg55.evaluate("__mgr.scenes()"); sak55=[s for s in sc55 if s['name']=='사쿠라 스프링 그랑프리'][-1]
        pg55.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", sak55['a']+26); pg55.wait_for_timeout(600)
        p55 = OUT/'sakura_v55.png'; pg55.screenshot(path=str(p55)); b55.close()
        imA=Image.open(p55).convert('RGB'); imB=Image.open(frames['sakura']).convert('RGB')
        w2,h2=imA.size; cw2=430; ch2=int(h2*cw2/w2)
        sheet=Image.new('RGB',(cw2*2+24, ch2+56),(12,10,20)); d=ImageDraw.Draw(sheet)
        sheet.paste(imA.resize((cw2,ch2)),(8,44)); sheet.paste(imB.resize((cw2,ch2)),(cw2+16,44))
        d.text((12,12),'v55  —  ground blurred, panorama static (road only moves)', fill=(255,170,170))
        d.text((cw2+20,12),'v56  —  crisp ground bands + F1 props + panorama parallax', fill=(170,245,255))
        sheet.save(DL/'mr-v56-before-after-sakura.png')
        print('errs', [l for l in logs if 'PAGEERROR' in l or l.startswith('error')][:5])
        b.close()
    srv.shutdown()
    print('shots done')

if __name__ == '__main__':
    main()
