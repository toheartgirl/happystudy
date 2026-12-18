#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v26 라이브(toheartgirl.github.io) 배포 확인 — v26 표기·sw 캐시·필순 출처 문구·飮 설명·오프라인·리모컨 0건"""
import pathlib, json, time
SH = pathlib.Path('/workspace/work/happystudy/qa/hanja-v26/shots')
SH.mkdir(parents=True, exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/?v=26'

from playwright.sync_api import sync_playwright
out = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    for attempt in range(8):
        pg.goto(LIVE, wait_until='load')
        pg.wait_for_timeout(800)
        v = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
        out['version'] = v
        if v == 'v26':
            break
        print('아직', v, '— 20초 뒤 다시')
        time.sleep(20)
    out['remote'] = pg.evaluate("() => typeof window.__hjTestRemote")
    # 서비스워커 v26 캐시
    out['sw'] = None
    for _ in range(30):
        out['sw'] = pg.evaluate("""async () => {
            try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v26');
              const ks = (await c.keys()).map(x => x.url);
              const idx = await c.match('/happystudy/hanja-chinese/index.html');
              const html = idx ? await idx.text() : '';
              return { active: !!(r && r.active), n: ks.length, ver: (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null };
            } catch (e) { return { err: String(e) }; } }""")
        if out['sw'] and out['sw'].get('n') == 20:
            break
        time.sleep(1.5)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)
    # 日 — 열기 전/후 필순 출처
    pg.evaluate("() => window.__hanjaApp.openHanja('日')")
    pg.wait_for_timeout(350)
    out['il_before'] = pg.evaluate("""() => { const l = document.querySelector('#soBlock .so-lead');
        const b = document.getElementById('soOpen');
        return { lead: l ? l.innerText.replace(/\\s+/g, ' ') : '', btn: b ? b.innerText.replace(/\\s+/g, ' ') : '' }; }""")
    pg.click('#soOpen')
    pg.wait_for_timeout(1200)
    out['il_note'] = pg.evaluate("() => { const n = document.querySelector('#soPanel .so-note'); return n ? n.innerText.replace(/\\s+/g, ' ') : ''; }")
    pg.screenshot(path=str(SH / 'live-01-sheet-il.png'))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    # 飮 — 부품 설명
    pg.evaluate("() => window.__hanjaApp.openHanja('飮')")
    pg.wait_for_timeout(350)
    pg.click('#soOpen')
    pg.wait_for_timeout(1200)
    out['yin'] = pg.evaluate("""() => { const p = document.getElementById('soPanel'); const c = p.querySelector('.so-cmp');
        return { cells: c ? [...c.querySelectorAll('.cmp-cell')].map(x => x.innerText.replace(/\\s+/g, ' ').trim()) : [],
                 note: c ? c.querySelector('.cmp-note').innerText.replace(/\\s+/g, ' ') : '',
                 n: p.querySelectorAll('.so-stroke').length }; }""")
    pg.screenshot(path=str(SH / 'live-02-sheet-yin.png'))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    # HSK 饮料 — 같은 설명
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(400)
    pg.fill('#hkSearch', '饮料')
    pg.wait_for_timeout(400)
    pg.evaluate("() => { const b = document.querySelector('#hkList [data-hkstroke]'); b.click(); }")
    pg.wait_for_timeout(1600)
    out['drink'] = pg.evaluate("""() => { const a = document.querySelector('#hkList .hkso .so-anim'); const c = a && a.querySelector('.so-cmp');
        return { n: a ? a.querySelectorAll('.so-stroke').length : 0,
                 cells: c ? [...c.querySelectorAll('.cmp-cell')].map(x => x.innerText.replace(/\\s+/g, ' ').trim()) : [],
                 note: c ? c.querySelector('.cmp-note').innerText.replace(/\\s+/g, ' ') : '' }; }""")
    pg.screenshot(path=str(SH / 'live-03-hsk-drink.png'))
    # 오프라인
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(900)
    out['offline'] = pg.evaluate("() => ({ ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null, cards: document.querySelectorAll('.hcard').length, hanja: (window.HJ_HANJA || []).length })")
    pg.screenshot(path=str(SH / 'live-04-offline.png'))
    ctx.set_offline(False)
    out['errors'] = errs[:5]
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=2))
pathlib.Path('/workspace/work/happystudy/qa/hanja-v26/results-live-v26.json').write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
