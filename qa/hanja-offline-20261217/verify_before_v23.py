#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""수정 전(v23 서비스워커) 재현 — P1-OFFLINE 결함 확인용 (before 대조군)

B1 신규 설치 · 쿼터 1.5MB: catch로 실패를 삼켜 install이 성공하고 반쪽 캐시가 활성화되는지
B2 업데이트 · 저장공간 부족: activate가 구버전 캐시를 먼저 지운 뒤 부분 프리캐시만 남는지
   (v22 서비스워커 = 같은 v23 코드에서 캐시 이름만 v22로 바꾼 사본)
"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
SERVE = pathlib.Path('/workspace/work/hanja-sw-test/root')
OLD_SW = pathlib.Path('/workspace/work/backup/hanja-sw-v23-20261217/sw.js')
TMP = pathlib.Path('/workspace/work/hanja-sw-test')
TMP.mkdir(parents=True, exist_ok=True)
SW22 = TMP / '_old-v22-sw.js'
NEWSW = TMP / '_new-sw.js'
NEWSW.write_bytes((APP / 'sw.js').read_bytes())   # 지금 공개본(v24) 스냅숏 — 끝나고 되돌린다
SW22.write_text(OLD_SW.read_text(encoding='utf-8').replace('hanja-chinese-v23', 'hanja-chinese-v22'), encoding='utf-8')
OUT = HERE / 'shots'
PORT = 8893
ORIGIN = f'http://127.0.0.1:{PORT}'
BASE = ORIGIN + '/happystudy/hanja-chinese/'
RES = []


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        try:
            self.send_header('Cache-Control', 'no-store')
        except Exception:
            pass
        super().end_headers()


socketserver.ThreadingTCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(H, directory=str(SERVE)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

JS_CACHE = """async (name) => {
  try {
    const c = await caches.open(name); const ks = await c.keys(); let bytes = 0;
    for (const r of ks) { const h = await c.match(r); if (h) { const b = await h.clone().blob(); bytes += b.size; } }
    return { n: ks.length, bytes: bytes, urls: ks.map(k => k.url.split('hanja-chinese/')[1]).sort() };
  } catch (e) { return { n: -1, bytes: 0, urls: [], err: String(e) }; }
}"""
JS_REG = """async () => {
  const out = { active: null, waiting: null, installing: null, controller: !!navigator.serviceWorker.controller };
  try { const reg = await navigator.serviceWorker.getRegistration(); if (!reg) return out;
    out.active = reg.active ? reg.active.state : null; out.waiting = reg.waiting ? reg.waiting.state : null;
    out.installing = reg.installing ? reg.installing.state : null; } catch (e) { out.err = String(e); }
  return out;
}"""
JS_STORE = """() => ({
  learned: Object.keys(localStorage).filter(k => k.indexOf('hj.learned.') === 0).length,
  stars: Object.keys(localStorage).filter(k => k.indexOf('hj.star.') === 0).length,
  wrong: (() => { try { const v = JSON.parse(localStorage.getItem('hj.wrong') || '[]'); return Array.isArray(v) ? v.length : -1; } catch (e) { return -1; } })(),
  daily: localStorage.getItem('hj.daily.2026-12-17'), total: localStorage.length
})"""


def enter(pg):
    try:
        pg.evaluate("() => { const b = document.querySelector('#tsEnter'); if (b) b.click(); }")
        pg.wait_for_timeout(300)
        pg.evaluate("() => { const t = document.querySelector('[data-tab=\"hanja\"]'); if (t) t.click(); }")
        pg.wait_for_timeout(600)
        return pg.evaluate("() => document.querySelectorAll('.hcard').length")
    except Exception as e:
        return -1


def add(name, obj):
    obj['check'] = name
    RES.append(obj)
    print(name, json.dumps(obj, ensure_ascii=False)[:400], flush=True)


with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ---- B1 ----
    (APP / 'sw.js').write_bytes(OLD_SW.read_bytes())
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    cdp = ctx.new_cdp_session(pg)
    cdp.send('Storage.overrideQuotaForOrigin', {'origin': ORIGIN, 'quotaSize': 1500000})
    pg.goto(BASE, wait_until='load', timeout=90000)
    pg.wait_for_timeout(7000)
    b1 = {'cache': pg.evaluate(JS_CACHE, 'hanja-chinese-v23'), 'reg': pg.evaluate(JS_REG),
          'keys': pg.evaluate("async () => await caches.keys()")}
    b1['online_cards'] = enter(pg)
    ctx.set_offline(True)
    try:
        pg.reload(wait_until='load', timeout=60000)
        pg.wait_for_timeout(1500)
        b1['offline_cards'] = enter(pg)
    except Exception as e:
        b1['offline_reload'] = '실패: ' + str(e).split('\n')[0][:160]
    b1['errors'] = errs[-6:]
    pg.screenshot(path=str(OUT / 'B1-before-quota-offline.png'))
    add('B1 수정 전 · 신규 1.5MB 쿼터', b1)
    ctx.close()

    # ---- B2 ----
    (APP / 'sw.js').write_bytes(SW22.read_bytes())
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    cdp = ctx.new_cdp_session(pg)
    cdp.send('Storage.overrideQuotaForOrigin', {'origin': ORIGIN, 'quotaSize': 64 * 1024 * 1024})
    pg.goto(BASE, wait_until='load', timeout=90000)
    t = time.time()
    v22 = {}
    while time.time() - t < 60:
        v22 = pg.evaluate(JS_CACHE, 'hanja-chinese-v22')
        if v22.get('n') == 21:
            break
        time.sleep(0.4)
    pg.evaluate("""() => {
      const l = (window.HJ_HANJA || []);
      for (let i = 0; i < 7 && i < l.length; i++) localStorage.setItem('hj.learned.' + l[i].trad, '1');
      for (let i = 0; i < 3 && i < l.length; i++) localStorage.setItem('hj.star.' + l[i].trad, '1');
      localStorage.setItem('hj.wrong', JSON.stringify([{id:'w:a',at:111},{id:'w:b',at:111}]));
      localStorage.setItem('hj.daily.2026-12-17', JSON.stringify({sh:2,key:'2026-12-17'}));
    }""")
    before = pg.evaluate(JS_STORE)
    est = pg.evaluate("async () => await navigator.storage.estimate()")
    tight = (est.get('usage') or 0) + 1000000
    cdp.send('Storage.overrideQuotaForOrigin', {'origin': ORIGIN, 'quotaSize': tight})
    (APP / 'sw.js').write_bytes(OLD_SW.read_bytes())
    pg.reload(wait_until='load')
    pg.wait_for_timeout(9000)
    b2 = {'v22_before': v22.get('n'), 'keys': pg.evaluate("async () => await caches.keys()"),
          'v23': pg.evaluate(JS_CACHE, 'hanja-chinese-v23'), 'reg': pg.evaluate(JS_REG),
          'store_before': before, 'store_after': pg.evaluate(JS_STORE), 'usage': est.get('usage'), 'quota': tight}
    ctx.set_offline(True)
    try:
        pg.reload(wait_until='load', timeout=60000)
        pg.wait_for_timeout(1500)
        b2['offline_cards'] = enter(pg)
    except Exception as e:
        b2['offline_reload'] = '실패: ' + str(e).split('\n')[0][:160]
    b2['errors'] = errs[-8:]
    pg.screenshot(path=str(OUT / 'B2-before-update-offline.png'))
    add('B2 수정 전 · 저장공간 부족 업데이트', b2)
    ctx.close()
    b.close()

# 공개본 sw.js 는 v24 로 되돌려 둔다
(APP / 'sw.js').write_bytes(NEWSW.read_bytes())
(HERE / 'before-v23.json').write_text(json.dumps(RES, ensure_ascii=False, indent=1), encoding='utf-8')
print('written before-v23.json')
