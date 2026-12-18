import sys, json, re, gzip, base64, pathlib, asyncio
sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v27/_src'); sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v28/_src')
import render
from krlib import load_D
s=pathlib.Path('/workspace/work/happystudy/hanja-chinese/data-strokes-kr.js').read_text(encoding='utf-8')
KR=json.loads(gzip.decompress(base64.b64decode(re.search(r'HJ_STROKES_KR_GZ="([^"]+)"',s).group(1))))
DD=load_D()['d']
chars=sys.argv[2:]
cells=[]
for c in chars:
    ent = KR['d'].get(c) or DD.get(c)
    cells.append((f'{c} 네이버', render.svg_nav(c,330)))
    cells.append((f'{c} v28 ({len(ent[0])}획)', render.svg_mine(c, ent[0],330)))
pathlib.Path('/workspace/work/happystudy/qa/hanja-v28/logs/cmp2.html').write_text(render.page(cells),encoding='utf-8')
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':700,'height':400})
        await pg.goto('file:///workspace/work/happystudy/qa/hanja-v28/logs/cmp2.html'); await pg.wait_for_timeout(200)
        el=await pg.query_selector('body'); await el.screenshot(path=sys.argv[1])
        await b.close()
asyncio.run(main()); print('ok')
