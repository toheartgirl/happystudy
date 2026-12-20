#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v46 라이브(GitHub Pages) 스모크: 로드·selfTest·오진단 카드·PDF 생성·SW v46·오프라인."""
import os, sys, time, json, base64
from pathlib import Path
from playwright.sync_api import sync_playwright
import verify_v46_new as V
BASE='https://toheartgirl.github.io/happystudy/math-racing/'
def main():
    with sync_playwright() as pw:
        b=V.launch(pw)
        ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg=ctx.new_page(); logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:250]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        V.enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(200)
        res={}
        st=pg.evaluate("__mgr.test(20)")
        res['selfTest']={k:st[k] for k in ['total','fails','whys','mis']}
        ms=pg.evaluate("__mgr.misSample('frac','high',3)")
        res['fracMis']=[[m.get('ko') for m in r['mis'] if not m.get('ok')] for r in ms][:2]
        ok=V.start_combo(pg,'dec','high'); pg.wait_for_timeout(280)
        cur=pg.evaluate("__mgr.cur()"); wi=next((i for i,m in enumerate(cur['mis']) if m),-1)
        pg.evaluate("(i)=>__mgr.wrongAt(i)", wi); pg.wait_for_timeout(140)
        tip=pg.evaluate("__mgr.whyTip()"); res['tip']={'text':tip['text'][:60],'mis':tip['mis'][:90],'misOn':tip['misOn']}
        pg.wait_for_timeout(2200); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(400)
        meta=pg.evaluate("()=>__mgr.pdfBuild('drill','add','mid')")
        raw=base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
        (V.PDFDIR/'live_drill_add_mid.pdf').write_bytes(raw)
        res['pdf']={'len':len(raw),'hdr':raw[:8].decode('latin1'),'pages':meta['pages'],'filename':meta['filename']}
        res['pdfValid']=V.validate_pdf(V.PDFDIR/'live_drill_add_mid.pdf')
        sw=pg.evaluate("()=>navigator.serviceWorker.ready.then(r=>({active:!!r.active, scope:r.scope}))")
        pg.wait_for_timeout(1500)
        ck=pg.evaluate("async()=>await caches.keys()")
        res['sw']=sw; res['caches']=ck
        res['errors']=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:4]
        print(json.dumps({k:res[k] for k in ['selfTest','fracMis','tip','pdf','sw','caches','errors']}, ensure_ascii=False)[:1200])
        okall=(res['selfTest']['fails']==0 and res['selfTest']['mis']==res['selfTest']['total']*2 and res['tip']['misOn'] and res['pdf']['hdr']=='%PDF-1.4' and res['pdf']['pages']==2 and res['pdfValid']['pages']==2 and res['pdfValid']['a4'] and res['pdfValid']['imgs'][0].get('w')==1654 and res['caches']==['math-racing-v46'] and res['errors']==[])
        (V.ROOT/'verify_live_v46_results.json').write_text(json.dumps({'ok':okall,'res':res}, ensure_ascii=False, indent=1), encoding='utf-8')
        print('LIVE_V46_OK' if okall else 'LIVE_V46_FAIL')
        b.close()
    sys.exit(0 if okall else 1)
if __name__=='__main__': main()
