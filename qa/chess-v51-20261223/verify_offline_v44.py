#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v44 오프라인 검증 — 서비스워커 캐시로 비행기모드에서도 열리는지"""
import json, threading, http.server, socketserver, functools, pathlib

ROOT = pathlib.Path('/workspace/work')   # 서비스워커 BASE '/happystudy/cat-chess/' 와 같은 경로로 서빙
SHOTS = pathlib.Path('/workspace/work/cat-chess-v51/shots')
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 10126), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:10126/happystudy/cat-chess/index.html'


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:200] if extra != '' else ''))


with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.set_default_timeout(15000)
    errs = []
    pg.on('console', lambda m: errs.append((m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))

    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(800)
    # 서비스워커 등록·활성화 대기
    reg = pg.evaluate("""async () => {
      if (!('serviceWorker' in navigator)) return 'no-sw';
      const r = await navigator.serviceWorker.ready;
      return r.active ? r.active.state : 'no-active';
    }""")
    chk('O1 서비스워커 활성화', reg == 'activated', reg)
    keys = pg.evaluate("async () => await caches.keys()")
    chk('O2 cat-chess-v51 캐시 생성', 'cat-chess-v51' in keys, keys)
    # 핵심 파일이 실제로 캐시에 있는지
    cached = pg.evaluate("""async () => {
      const c = await caches.open('cat-chess-v51');
      const list = await c.keys();
      const urls = list.map(r => new URL(r.url).pathname);
      return {n: urls.length, index: urls.some(u => u.endsWith('/cat-chess/index.html')),
              sw: urls.some(u => u.endsWith('/cat-chess/sw.js'))};
    }""")
    chk('O3 index·부속 파일 프리캐시', cached['index'] and cached['n'] >= 25, cached)

    # 오프라인 전환 → 새로고침
    ctx.set_offline(True)
    pg.reload(wait_until='load'); pg.wait_for_timeout(900)
    off = pg.evaluate("""() => ({
      title: document.title,
      ttl: !document.getElementById('titleScreen').hidden,
      coach: !!(window.__ccCoach),
      online: navigator.onLine
    })""")
    chk('O4 오프라인 새로고침 후 앱 열림', off['title'] == '고양이 체스' and off['ttl'] and off['coach'] and off['online'] is False, off)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
    pg.click('#titlePlay'); pg.wait_for_timeout(400)
    chk('O5 오프라인 홈 진입', pg.evaluate("() => screen") == 'home')
    chk('O6 오프라인 스승님 타일', pg.is_visible('#homeCoach'))
    pg.evaluate("() => __ccCoach.open()"); pg.wait_for_timeout(350)
    chk('O7 오프라인 리포트 열림', pg.is_visible('#coachOvl'))
    pg.screenshot(path=str(SHOTS / '16-coach-offline.png'), full_page=True)
    pg.evaluate("() => __ccCoach.close()")
    # 오프라인 대국 한 판 + 분석
    pg.evaluate("() => { window.scheduleAI = function(){}; quickStart('ai'); }"); pg.wait_for_timeout(400)
    pg.evaluate("""() => {
      const S=(n)=>(8-parseInt(n[1],10))*8+(n.charCodeAt(0)-97);
      for (const m of ['e2e4','e7e5','d1h5','b8c6','h5f3','d7d6','f3f7','e8f7']) {
        const lm = legalMoves(st).filter(x=>x.from===S(m.slice(0,2))&&x.to===S(m.slice(2,4)));
        if (lm.length) commitMove(lm[0]);
      }
      endGame('resign', true);
    }""")
    pg.wait_for_timeout(1000)
    st = pg.evaluate("() => __ccCoach.state()")
    chk('O8 오프라인 대국 분석 동작', st['last'] and st['last']['ok'] and len(st['last']['blunders']) >= 1, st['last'])
    real = [e for e in errs if 'Failed to load resource' not in e[1] and 'favicon' not in e[1] and 'net::ERR_INTERNET_DISCONNECTED' not in e[1]]
    chk('O9 오프라인 콘솔 오류 0', not real, real[:3])

    ctx.set_offline(False)
    ctx.close()
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
for r in RES:
    if not r['ok']:
        print('  FAIL:', r['name'], r['extra'])
json.dump(RES, open('/workspace/work/happystudy/qa/chess-v51-20261223/results-offline-v44.json', 'w'), ensure_ascii=False, indent=1)
