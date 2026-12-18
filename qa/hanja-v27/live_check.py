#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v27 라이브(toheartgirl.github.io) 배포 확인 — v27 표기 · sw v27 캐시 22건 · 이중 획순(한국 기본/중국 기본) · 오프라인 · 리모컨 0건 · 파일 해시"""
import pathlib, json, time, hashlib, urllib.request
SH = pathlib.Path('/workspace/work/happystudy/qa/hanja-v27/shots')
SH.mkdir(parents=True, exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
LOCAL = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
out = {}
# 1) 정적 파일 해시 일치 (라이브 ↔ 로컬)
hashes = {}
for name in ['index.html', 'sw.js', 'data-strokes.js', 'data-strokes-kr.js', 'data-stroke-info.js']:
    try:
        with urllib.request.urlopen(LIVE + name + '?v=27', timeout=30) as r:
            live_b = r.read()
        loc_b = (LOCAL / name).read_bytes()
        hashes[name] = {'live': len(live_b), 'local': len(loc_b), 'same': hashlib.sha256(live_b).hexdigest() == hashlib.sha256(loc_b).hexdigest(),
                        'sha256': hashlib.sha256(live_b).hexdigest()[:16]}
    except Exception as e:
        hashes[name] = {'err': str(e)}
out['hashes'] = hashes

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    for attempt in range(8):
        pg.goto(LIVE + '?v=27', wait_until='load')
        pg.wait_for_timeout(800)
        v = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
        out['version'] = v
        if v == 'v27':
            break
        print('아직', v, '— 10초 뒤 다시')
        time.sleep(10)
    out['remote'] = pg.evaluate("() => typeof window.__hjTestRemote")
    out['sw'] = None
    for _ in range(30):
        out['sw'] = pg.evaluate("""async () => {
            try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v27');
              const ks = (await c.keys()).map(x => x.url);
              const idx = await c.match('/happystudy/hanja-chinese/index.html');
              const html = idx ? await idx.text() : '';
              return { active: !!(r && r.active), n: ks.length, ver: (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null,
                       kr: ks.some(u => u.endsWith('data-strokes-kr.js')), info: ks.some(u => u.endsWith('data-stroke-info.js')) };
            } catch (e) { return { err: String(e) }; } }""")
        if out['sw'] and out['sw'].get('n') == 22:
            break
        time.sleep(1.5)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)

    def panel(root='#soPanel'):
        return pg.evaluate("""(root) => { const p = document.querySelector(root); const a = p && p.querySelector('.so-anim');
            if (!a) return null;
            return { ch: a.getAttribute('data-ch'), lang: a.getAttribute('data-lang'), n: p.querySelectorAll('.so-stroke').length,
                     lead: (p.querySelector('.so-lead') || {}).innerText.replace(/\\s+/g, ' ').trim(),
                     badge: (p.querySelector('.so-diff-b') || {}).innerText.trim(),
                     note: p.querySelector('.so-diff-n') ? p.querySelector('.so-diff-n').innerText.replace(/\\s+/g, ' ') : '',
                     paths0: [...p.querySelectorAll('.so-stroke')].map(e => e.getAttribute('d')).join('|').length }; }""", root)

    # 草 — 열기 전/후 + 탭 전환
    pg.evaluate("() => window.__hanjaApp.openHanja('草')")
    pg.wait_for_timeout(350)
    out['cao_before'] = pg.evaluate("""() => ({ lead: document.querySelector('#soBlock .so-lead').innerText.replace(/\\s+/g, ' ').trim(),
        badge: document.querySelector('#soBlock .so-diff-b').innerText.trim(), btn: document.getElementById('soOpen').innerText.replace(/\\s+/g, ' ').trim() })""")
    pg.click('#soOpen'); pg.wait_for_timeout(1400)
    out['cao_kr'] = panel()
    pg.screenshot(path=str(SH / 'live-01-cao-kr.png'))
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(900)
    out['cao_cn'] = panel()
    pg.screenshot(path=str(SH / 'live-02-cao-cn.png'))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")

    # 必 — 획순만 다름
    pg.evaluate("() => window.__hanjaApp.openHanja('必')"); pg.wait_for_timeout(350)
    pg.click('#soOpen'); pg.wait_for_timeout(1200)
    out['bi_kr'] = panel()
    pg.screenshot(path=str(SH / 'live-03-bi-kr.png'))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")

    # 飮 — 39자
    pg.evaluate("() => window.__hanjaApp.openHanja('飮')"); pg.wait_for_timeout(350)
    pg.click('#soOpen'); pg.wait_for_timeout(1200)
    out['eum_kr'] = panel()
    pg.screenshot(path=str(SH / 'live-04-eum-kr.png'))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")

    # HSK 饮料 — 기본 중국 → 한국 전환
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(400)
    pg.fill('#hkSearch', '饮料'); pg.wait_for_timeout(400)
    pg.evaluate("() => document.querySelector('#hkList [data-hkstroke]').click()")
    pg.wait_for_timeout(1600)
    out['drink_cn'] = panel('#hkList .hkso-body')
    pg.screenshot(path=str(SH / 'live-05-hsk-drink-cn.png'))
    pg.click('#hkList .hkso-body .so-tab[data-solang="kr"]'); pg.wait_for_timeout(1000)
    out['drink_kr'] = panel('#hkList .hkso-body')
    pg.screenshot(path=str(SH / 'live-06-hsk-drink-kr.png'))

    # 오프라인
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(900)
    out['offline'] = pg.evaluate("() => ({ ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null, hanja: (window.HJ_HANJA || []).length })")
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(500)
    pg.evaluate("() => window.__hanjaApp.openHanja('草')"); pg.wait_for_timeout(250)
    pg.click('#soOpen'); pg.wait_for_timeout(1200)
    out['offline_cao_kr'] = panel()
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(800)
    out['offline_cao_cn'] = panel()
    pg.screenshot(path=str(SH / 'live-07-offline-cao.png'))
    ctx.set_offline(False)
    out['errors'] = errs[:5]
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=2))
pathlib.Path('/workspace/work/happystudy/qa/hanja-v27/results-live-v27.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
