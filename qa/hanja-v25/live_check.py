#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v25 라이브(toheartgirl.github.io) 배포 확인 — v25 표기·대조 안내·HSK 필순·리모컨 0건"""
import pathlib, json, time
SH = pathlib.Path('/workspace/work/hanja-strokes/qa/hanja-v25/shots')
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/?v=25'

from playwright.sync_api import sync_playwright
out = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs, reqs = [], []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    for attempt in range(6):
        pg.goto(LIVE, wait_until='load')
        pg.wait_for_timeout(700)
        v = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
        out['version'] = v
        if v == 'v25':
            break
        print('아직', v, '— 20초 뒤 다시')
        time.sleep(20)
    out['remote'] = pg.evaluate("() => typeof window.__hjTestRemote")
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)
    pg.evaluate("() => window.__hanjaApp.openHanja('鬪')")
    pg.wait_for_timeout(350)
    out['lead'] = pg.evaluate("() => { const l = document.querySelector('#soBlock .so-lead'); return l ? l.innerText.replace(/\\s+/g, ' ') : ''; }")
    pg.click('#soOpen')
    pg.wait_for_timeout(1200)
    out['sheet'] = pg.evaluate("""() => { const p = document.getElementById('soPanel'); const c = p.querySelector('.so-cmp');
        return { cells: c ? [...c.querySelectorAll('.cmp-cell')].map(x => x.innerText.replace(/\\s+/g, ' ').trim()) : [],
                 warn: c ? c.querySelector('.cmp-warn').innerText.replace(/\\s+/g, ' ') : '',
                 n: p.querySelectorAll('.so-stroke').length }; }""")
    pg.screenshot(path=str(SH / 'live-01-sheet-dou.png'))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(400)
    pg.fill('#hkSearch', '学习')
    pg.wait_for_timeout(400)
    pg.evaluate("() => { const b = document.querySelector('#hkList [data-hkstroke]'); b.click(); }")
    pg.wait_for_timeout(1500)
    out['hsk'] = pg.evaluate("""() => { const a = document.querySelector('#hkList .hkso .so-anim'); const c = a && a.querySelector('.so-cmp');
        return { n: a ? a.querySelectorAll('.so-stroke').length : 0,
                 cells: c ? [...c.querySelectorAll('.cmp-cell')].map(x => x.innerText.replace(/\\s+/g, ' ').trim()) : [],
                 warn: c ? c.querySelector('.cmp-warn').innerText.replace(/\\s+/g, ' ') : '' }; }""")
    pg.screenshot(path=str(SH / 'live-02-hsk-study.png'))
    out['errors'] = errs[:5]
    out['file_size'] = pg.evaluate("() => 0")
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=2))
