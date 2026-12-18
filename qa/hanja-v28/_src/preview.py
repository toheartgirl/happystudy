# -*- coding: utf-8 -*-
import sys, asyncio
sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v27/_src')
sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v28/_src')
import nav, render
from krlib import load_recs, load_json_after
import v28chars

BASE='/workspace/work/happystudy/hanja-chinese/'
HANJA=load_json_after(BASE+'data-hanja.js','window.HJ_HANJA=')
recs=load_recs(); pool=v28chars.Pool(recs,HANJA)
out=v28chars.build(recs,HANJA,pool)

async def main():
    chars=sys.argv[2:]
    cells=[]
    for c in chars:
        S,M,C,T,meta=out[c]
        cells.append((f'{c} 네이버 필순', render.svg_nav(c, 520)))
        cells.append((f'{c} v28 ({len(S)}획)', render.svg_mine(c, S, 520)))
    html=render.page(cells)
    open('/tmp/prev2.html','w',encoding='utf-8').write(html)
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':1090,'height':400})
        await pg.goto('file:///tmp/prev2.html'); await pg.wait_for_timeout(300)
        el=await pg.query_selector('body'); await el.screenshot(path=sys.argv[1])
        await b.close()
    print('saved',sys.argv[1])
asyncio.run(main())
