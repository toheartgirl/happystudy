import json, pathlib
from playwright.sync_api import sync_playwright
LIVE='https://toheartgirl.github.io/happystudy/hanja-chinese/'
out=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--disable-dev-shm-usage'])
    for w,h,tag in ((390,844,'390x844'),(844,390,'844x390')):
        ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=(w==390),has_touch=True,locale='ko-KR')
        pg=ctx.new_page(); errs=[]
        pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(LIVE+'?v=34lay', wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        pg.evaluate("()=>{const b=document.getElementById('tsEnter'); if(b) b.click();}"); pg.wait_for_timeout(450)
        rows=[]
        for name,fn in [('home',"()=>window.__hanjaApp.setTab('home')"),('idiom',"()=>{window.__hanjaApp.setTab('idiom'); window.scrollTo(0,0);}"),('exam',"()=>{window.__hanjaApp.openTrain('exam'); window.__hanjaApp.exam.lv='3'; window.__hanjaApp.exam.tab='hsk'; window.__hanjaApp.openTrain('exam');}")]:
            pg.evaluate("()=>"+fn); pg.wait_for_timeout(500)
            ov=pg.evaluate("()=>({sw:document.documentElement.scrollWidth, iw:innerWidth, bw:document.body.scrollWidth})")
            rows.append((name,ov)); pg.evaluate("()=>window.__hanjaApp.closeTrain&&window.__hanjaApp.closeTrain()")
        pg.screenshot(path=f'/workspace/work/happystudy/qa/hanja-v34/shots/live-v34-layout-{tag}-exam.png')
        out.append({'vp':tag,'rows':rows,'errs':errs})
        print(tag, rows, 'errs', errs[:3])
        ctx.close()
    b.close()
pathlib.Path('/workspace/work/happystudy/qa/hanja-v34/logs/live-v34-layout.log').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8')
