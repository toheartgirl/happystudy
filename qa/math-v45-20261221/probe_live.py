#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""라이브(toheartgirl.github.io) v45 확인 — 해시 일치 후 실제 동작·SW·오프라인."""
import os, sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path('/workspace/work/happystudy/qa/math-v45-20261221'); SHOTS=ROOT/'shots'
URL='https://toheartgirl.github.io/happystudy/math-racing/'
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
RES=[]
def chk(n,c,e=''):
    RES.append((n,bool(c))); print(('PASS ' if c else 'FAIL ')+n+(' | '+str(e)[:240] if str(e) else ''), flush=True)
def launch(pw):
    for i in range(10):
        try: return pw.chromium.launch(args=ARGS)
        except Exception: time.sleep(2)
    raise SystemExit('no launch')
def main():
    with sync_playwright() as pw:
        b=launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        pg=ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto(URL, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
        chk('라이브 로드 + __mgr', pg.evaluate("typeof __mgr==='object'"))
        chk('라이브 문제 14종×4단계', len(pg.evaluate("__mgr.catalog()")['kinds'])==14 and [l['id'] for l in pg.evaluate("__mgr.catalog()")['levels']]==['low','mid','high','chal'])
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        r=pg.evaluate("__mgr.test(60)")
        chk('라이브 selfTest 60×56=3,360 실패 0', r['total']==3360 and r['fails']==0, {k:r[k] for k in ['total','fails','whys','decs','words']})
        pg.evaluate("__mgr.spinYaw(-0.62)"); pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS/'live_home_ko.png'))
        # SW
        sw=pg.evaluate("()=>navigator.serviceWorker.ready.then(r=>({active:!!r.active}))")
        pg.wait_for_timeout(1500)
        ck=pg.evaluate("async()=>await caches.keys()")
        cinfo=pg.evaluate("""async()=>{const c=await caches.open('math-racing-v45'); const ks=await c.keys(); return {n:ks.length, idx:ks.some(r=>r.url.endsWith('/math-racing/index.html')), man:ks.some(r=>r.url.endsWith('manifest.webmanifest')), three:ks.some(r=>r.url.endsWith('three.min.js'))};}""")
        chk('라이브 SW v45 캐시 활성', sw.get('active') and 'math-racing-v45' in ck, ck)
        chk('라이브 프리캐시 29개(index·manifest·three·fonts)', cinfo['n']>=29 and cinfo['idx'] and cinfo['man'] and cinfo['three'], cinfo)
        # race with shape/chal
        pg.evaluate("(a)=>{var c=__mgr.cfg(); c.kind='shape'; c.level='chal'; c.speed='mid'; c.course='50'; __mgr.start();}", [])
        t0=time.time(); ok=False
        while time.time()-t0<25:
            if pg.evaluate("__mgr.state()").get('phase')=='run': ok=True; break
            pg.wait_for_timeout(100)
        pg.wait_for_timeout(300)
        cur=pg.evaluate("__mgr.cur()")
        chk('라이브 주행 시작(shape/chal) + 문장 문제', ok and cur['kind']=='shape' and pg.evaluate("document.getElementById('qExpr').classList.contains('wordq')"), cur['expr'][:80])
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(150)
        tip=pg.evaluate("__mgr.whyTip()")
        chk('라이브 오답 해설 카드', tip['on'] and tip['why'] and tip['text'].strip()==('💡 '+cur['why']).strip(), tip['text'][:90])
        pg.screenshot(path=str(SHOTS/'live_race_shape_wrong.png'))
        # offline reload on live SW
        ctx.set_offline(True)
        try:
            pg.reload(wait_until='load', timeout=30000); pg.wait_for_timeout(900)
            chk('라이브 오프라인 새로고침 → 앱 로드', pg.evaluate("typeof __mgr==='object'"))
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
            chk('라이브 오프라인 입장 → 홈', pg.evaluate("document.body.getAttribute('data-screen')")=='home')
        except Exception as e:
            chk('라이브 오프라인 새로고침', False, str(e)[:120])
        ctx.set_offline(False)
        errs=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('라이브 콘솔 오류 0', not errs, errs[:4])
        b.close()
    ok=sum(1 for n,c in RES if c); print('\n==== LIVE %d/%d PASS ====' % (ok, len(RES)))
    (ROOT/'verify_live_results.json').write_text(json.dumps([{'name':n,'ok':c} for n,c in RES], ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(0 if ok==len(RES) else 1)
main()
