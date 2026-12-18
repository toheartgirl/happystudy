# -*- coding: utf-8 -*-
"""획 단계 검수 시트 — 글자 하나의 1획, 2획, … 마지막 획을 한 장에 담는다.
   (내가 만든 kr 자료 · 네이버 사전 필순 나란히)"""
import sys, os, asyncio, html
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v27/_src')
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v28/_src')
import nav

OUTDIR = '/workspace/work/happystudy/qa/hanja-v28/shots'

def svg_mine_steps(S, M, upto, cell, uid):
    ps = []
    for i, d in enumerate(S):
        if i < upto - 1:
            ps.append(f'<path d="{d}" fill="#4a4a4a"/>')
        elif i == upto - 1:
            ps.append(f'<path d="{d}" fill="#e0263c"/>')
    return (f'<svg viewBox="0 0 1024 1024" width="{cell}" height="{cell}">'
            f'<rect width="1024" height="1024" fill="#fff"/>'
            f'<g transform="translate(0,900) scale(1,-1)">{"".join(ps)}</g></svg>')

def svg_nav_steps(ch, upto, cell, uid):
    items = nav.parse_svg(nav.svg_path(ord(ch)))[1]
    # 원본 path 문자열이 필요하므로 파일을 다시 읽어 순서대로 정렬
    import re, xml.etree.ElementTree as ET
    s = open(nav.svg_path(ord(ch)), encoding='utf-8').read()
    root = ET.fromstring(re.sub(r'<script[^>]*/>', '', s))
    ps = [p for p in root.iter(nav.NS + 'path') if p.get('type') in ('normal', 'radical')]
    ps.sort(key=lambda p: int(re.search(r'--d:(\d+)ms', p.get('style') or '--d:0ms').group(1)))
    out = []
    for i, p in enumerate(ps):
        if i < upto - 1:
            out.append(f'<path d="{p.get("d")}" fill="none" stroke="#4a4a4a" stroke-width="72" stroke-linecap="round" stroke-linejoin="round"/>')
        elif i == upto - 1:
            out.append(f'<path d="{p.get("d")}" fill="none" stroke="#e0263c" stroke-width="72" stroke-linecap="round" stroke-linejoin="round"/>')
    return (f'<svg viewBox="0 0 1024 1024" width="{cell}" height="{cell}">'
            f'<rect width="1024" height="1024" fill="#fff"/>'
            f'<g transform="scale(1,-1) translate(12,-830)">{"".join(out)}</g></svg>')

def build_html(ch, S, M, cell=170, per_row=6):
    n = len(S)
    nvn = len(nav.parse_svg(nav.svg_path(ord(ch)))[1])
    rows = []
    rows.append(f'<div class="hd"><b>{html.escape(ch)}</b> — 내가 만든 한국 획순 {n}획 '
                f'(사전 필순 대조 {nvn}획)</div>')
    for k in range(1, n + 1):
        cls = 'cell'
        label = f'{k}획' + ('' if k < n else ' (완성)')
        num = f'<span class="num">{k}</span>'
        rows.append(f'<div class="{cls}"><div class="lbl">{label}</div>'
                    f'<div class="pair">{svg_mine_steps(S, M, k, cell, "m")}'
                    f'{svg_nav_steps(ch, min(k, nvn), cell, "n")}</div></div>')
    return f'''<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#fff;font-family:-apple-system,"Noto Sans KR",sans-serif;padding:8px}}
.hd{{font-size:16px;margin:2px 0 8px}}
.grid{{display:flex;flex-wrap:wrap;gap:6px}}
.cell{{border:1px solid #d7d7d7;border-radius:8px;padding:3px;display:flex;flex-direction:column;align-items:center}}
.lbl{{font-size:12px;color:#555}}
.pair{{display:flex;gap:2px}}
</style><div class="grid">{''.join(rows)}</div>'''

async def shot(ch, S, M, path, cell=170):
    from playwright.async_api import async_playwright
    h = build_html(ch, S, M, cell)
    tmp = f'/tmp/sheet_{ord(ch):04X}.html'
    open(tmp, 'w', encoding='utf-8').write(h)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1160, 'height': 900})
        await pg.goto('file://' + tmp)
        await pg.wait_for_timeout(250)
        el = await pg.query_selector('body')
        await el.screenshot(path=path)
        await b.close()
    return path


def svg_each(S, cell=150):
    cells=[]
    for i,d in enumerate(S,1):
        cells.append(f'<div class="cell"><div class="lbl">{i}</div><svg viewBox="0 0 1024 1024" width="{cell}" height="{cell}"><rect width="1024" height="1024" fill="#fff"/><g transform="translate(0,900) scale(1,-1)"><path d="{d}" fill="#111"/></g></svg></div>')
    return f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;font-family:sans-serif}} .cell{{display:inline-block;border:1px solid #ccc;margin:2px;text-align:center;font-size:12px}}</style>'+''.join(cells)

async def shot_each(S, path, cell=150):
    from playwright.async_api import async_playwright
    open('/tmp/each.html','w',encoding='utf-8').write(svg_each(S,cell))
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':1000,'height':700})
        await pg.goto('file:///tmp/each.html'); await pg.wait_for_timeout(200)
        el=await pg.query_selector('body'); await el.screenshot(path=path)
        await b.close()
    return path
