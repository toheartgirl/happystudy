#!/usr/bin/env python3
import sys
from playwright.sync_api import sync_playwright
URL='https://toheartgirl.github.io/happystudy/cat-hangul/'
errors=[]; fails=[]
def ck(n,c,d=''):
    print(('PASS ' if c else 'FAIL ')+n+('' if c else ' — '+str(d)))
    if not c: fails.append(n)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844})
    pg=ctx.new_page()
    pg.on('console', lambda m: errors.append(('console',m.type,m.text)) if m.type=='error' else None)
    pg.on('pageerror', lambda e: errors.append(('pageerror',str(e))))
    r=pg.goto(URL, wait_until='load', timeout=45000)
    pg.wait_for_timeout(800)
    ck('live HTTP 200', r.status==200, r.status)
    ck('live v9 copy (40 jamo)', '40 jamo' in pg.inner_text('.sp-sub'), pg.inner_text('.sp-sub')[:60])
    pg.click('#spStart'); pg.wait_for_timeout(600)
    ck('live home 6 cards', pg.locator('.bento .bcard').count()==6)
    sw=pg.evaluate("""async()=>{ try{ await navigator.serviceWorker.ready; for(let i=0;i<30;i++){const k=await caches.keys(); if(k.indexOf('cat-hangul-v9')>=0) return k; await new Promise(r=>setTimeout(r,200));} return await caches.keys(); }catch(e){return String(e)} }""")
    ck('live SW cache cat-hangul-v9', isinstance(sw,list) and 'cat-hangul-v9' in sw, sw)
    pg.click('.tabbar button[data-tab="blocks"]'); pg.wait_for_timeout(250)
    pg.click('#bSet button[data-set="3"]'); pg.wait_for_timeout(200)
    ck('live blocks set3 28 finals', pg.locator('#chipsFin .chip').count()==28)
    pg.click('.tabbar button[data-tab="learn"]'); pg.wait_for_timeout(250)
    ck('live words 175', pg.locator('#wordList .wcard').count()==175, pg.locator('#wordList .wcard').count())
    pg.click('#learnSeg button[data-sub="sents"]'); pg.wait_for_timeout(150)
    ck('live sentences 48', pg.locator('#sentList .scard').count()==48)
    pg.click('#learnSeg button[data-sub="stories"]'); pg.wait_for_timeout(150)
    ck('live stories 5', pg.locator('#storyList .storycard').count()==5)
    pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(200)
    ck('live quiz stages 4', pg.locator('#qStages .stagecard').count()==4)
    ck('live zero console errors', len(errors)==0, errors[:4])
    b.close()
sys.exit(0 if not fails else 1)
