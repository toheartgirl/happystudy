# -*- coding: utf-8 -*-
"""미리보기 렌더러 — 내가 만든 획 데이터와 네이버 필순 자료를 나란히 PNG 로 뽑는다.

usage: python3 render.py out.png char [char ...]
"""
import sys, os, json, asyncio
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v28/_src')
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v27/_src')
import nav
from krlib import load_recs, rec_to_km, xform_path

OUT = '/workspace/work/happystudy/qa/hanja-v28/shots'

def svg_nav(ch, w=1024):
    items = nav.parse_svg(nav.svg_path(ord(ch)))[1]
    parts = []
    for i, it in enumerate(items):
        d = it['d'] if 'd' in it else None
    # re-parse raw d
    import re
    s = open(nav.svg_path(ord(ch)), encoding='utf-8').read()
    import xml.etree.ElementTree as ET
    root = ET.fromstring(re.sub(r'<script[^>]*/>', '', s))
    ps = [p for p in root.iter(nav.NS + 'path') if p.get('type') in ('normal', 'radical')]
    ps.sort(key=lambda p: int(re.search(r'--d:(\d+)ms', p.get('style') or '--d:0ms').group(1)))
    for i, p in enumerate(ps, 1):
        parts.append(f'<path d="{p.get("d")}" fill="none" stroke="#1a1a1a" stroke-width="64" stroke-linecap="round" stroke-linejoin="round" opacity="{0.25 + 0.75*i/len(ps):.2f}"/>')
    return ('<svg viewBox="0 0 1024 1024" width="%d" height="%d"><rect width="1024" height="1024" fill="#fff"/>'
            '<g transform="scale(1,-1) translate(12,-830)">%s</g></svg>') % (w, w, ''.join(parts))

def svg_mine(ch, strokes=None, w=1024):
    if strokes is None:
        recs = load_recs()
        r = None
        for k in ('kr', 'jp', 'cn', 'tw'):
            if (ch, k) in recs:
                r = recs[(ch, k)]; break
        if r is None:
            return '<svg viewBox="0 0 1024 1024" width="%d" height="%d"><rect width="1024" height="1024" fill="#fff"/></svg>' % (w, w)
        S, M, T = rec_to_km(r)
        paths = S
    else:
        paths = strokes
    ps = ''.join(f'<path d="{d}" fill="#1a1a1a"/>' for d in paths)
    return ('<svg viewBox="0 0 1024 1024" width="%d" height="%d"><rect width="1024" height="1024" fill="#fff"/>'
            '<g transform="translate(0,900) scale(1,-1)">%s</g></svg>') % (w, w, ps)

def page(cells):
    rows = ''.join(f'<div class="c"><div class="t">{t}</div>{s}</div>' for t, s in cells)
    return f'''<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#fff;font-family:sans-serif;display:flex;flex-wrap:wrap;gap:6px;padding:6px}}
.c{{border:1px solid #ddd;border-radius:8px;padding:4px;display:flex;flex-direction:column;align-items:center}}
.t{{font-size:13px;color:#555}}
</style>{rows}'''

async def shoot(chars, out_path, cell=300, mine=None):
    from playwright.async_api import async_playwright
    cells = []
    for ch in chars:
        cells.append((f'{ch} 네이버 필순(한국)', svg_nav(ch, cell)))
        cells.append((f'{ch} 현재 kr 자료', svg_mine(ch, (mine or {}).get(ch), cell)))
    html = page(cells)
    tmp = '/tmp/preview.html'
    open(tmp, 'w', encoding='utf-8').write(html)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 640, 'height': 400})
        await pg.goto('file://' + tmp)
        await pg.wait_for_timeout(300)
        el = await pg.query_selector('body')
        await el.screenshot(path=out_path)
        await b.close()
    print('saved', out_path)

if __name__ == '__main__':
    import sys
    out = sys.argv[1]; chars = sys.argv[2:]
    asyncio.run(shoot(chars, out, mine=None))
