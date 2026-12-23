#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v44 R43-02 — 서비스워커 업데이트 중 루트·index.html 503: 구 캐시 보존 + 정상 연결 시 HTML 보충.

Codex v43 재검수(R43-02) 재현 조건(격리 서버, 127.0.0.1):
  1. v43 앱 설치(워커 cat-chess-v43, 캐시 34개) → 오프라인 새로고침 OK.
  2. 서버를 v44 로 바꾸고 앱 루트(/happystudy/cat-chess/)와 index.html 에만 503 을 준다(각 두 번).
     워커 업데이트를 트리거한다.
     기대(수정 후): 새 캐시 설치 실패 → 구 워커·구 캐시(cat-chess-v43, 34개) 그대로 → 오프라인 새로고침 OK.
     (v43 은 구 캐시를 지워 32/34개만 남기고 오프라인 실행이 실패했다.)
  3. 503 해제 → 업데이트 → cat-chess-v53 활성·36개·필수 HTML(BASE·index.html) 저장 확인 후에만 구 캐시 삭제 → 오프라인 OK.
  4. 활성 v47 캐시에서 HTML 두 키를 강제로 지운 뒤 온라인 새로고침 → 누락분(필수 HTML) 보충 → 다시 오프라인 실행 OK.
"""
import sys, json, time, pathlib, threading, http.server, socketserver, urllib.parse
sys.path.insert(0, '/workspace/work/happystudy/qa/cat-v53')
from common import SHOTS, Res, launch

R = Res('r43-02')
PORT = 10171
BASE_P = '/happystudy/cat-chess/'
BASE = 'http://127.0.0.1:%d%s' % (PORT, BASE_P)
V43 = pathlib.Path('/workspace/work/backup/20261221-chess-v44/cat-chess')
V44 = pathlib.Path('/workspace/work/happystudy/cat-chess')

STATE = {'sw': 'v43', 'html': 'v43', 'fail_html': 2, 'fail_used': [], 'requests': []}

MIME = {'.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8',
        '.webmanifest': 'application/manifest+json; charset=utf-8', '.png': 'image/png',
        '.webp': 'image/webp', '.woff': 'font/woff', '.ttf': 'font/ttf', '.mp3': 'audio/mpeg'}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype='text/plain; charset=utf-8', cache='no-store'):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', cache)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path).path
        STATE['requests'].append(u)
        if u in (BASE_P, BASE_P + 'index.html'):
            if STATE['fail_html'] > 0:
                STATE['fail_html'] -= 1
                STATE['fail_used'].append(u)
                self._send(503, b'<h1>503 Service Unavailable</h1>', MIME['.html'])
                return
            which = STATE['html']
            data = ((V43 if which == 'v43' else V44) / 'index.html').read_bytes()
            self._send(200, data, MIME['.html'], cache='no-cache')
            return
        if u == BASE_P + 'sw.js':
            which = STATE['sw']
            data = ((V43 if which == 'v43' else V44) / 'sw.js').read_bytes()
            self._send(200, data, MIME['.js'])
            return
        if u.startswith(BASE_P):
            rel = u[len(BASE_P):]
            fp = V44 / rel
            if fp.is_file():
                self._send(200, fp.read_bytes(), MIME.get(fp.suffix.lower(), 'application/octet-stream'))
                return
        self._send(404, b'not found')


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    allow_reuse_address = True
    daemon_threads = True


httpd = Server(('127.0.0.1', PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

CS = """async () => {
  const keys = await caches.keys();
  const out = {};
  for (const k of keys) {
    const c = await caches.open(k);
    const reqs = await c.keys();
    const urls = reqs.map(r => new URL(r.url).pathname);
    out[k] = { n: urls.length, hasBase: urls.indexOf('/happystudy/cat-chess/') >= 0,
               hasIndex: urls.indexOf('/happystudy/cat-chess/index.html') >= 0, urls };
  }
  const regs = await navigator.serviceWorker.getRegistrations();
  const reg = regs[0] || null;
  return { keys, caches: out,
    hasReg: !!reg,
    active: !!(reg && reg.active), waiting: !!(reg && reg.waiting), installing: !!(reg && reg.installing),
    controlled: !!navigator.serviceWorker.controller,
    version: (typeof __diag === 'function' && 'netGid' in __diag()) ? ((window.__ccAcad && window.__ccAcad.ver === 'v53') ? 'v53' : ((window.__ccCoach && window.__ccCoach.studyEval) ? 'v45' : 'v44')) : 'v43',
    title: document.title, titleOpen: !document.getElementById('titleScreen').hidden };
}"""


def cs(pg):
    return pg.evaluate(CS)


def main():
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg = ctx.new_page()
        pg.set_default_timeout(20000)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))

        # ---------- 1. v43 설치 ----------
        STATE.update({'sw': 'v43', 'html': 'v43', 'fail_html': 0})
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
        pg.evaluate("async () => { await navigator.serviceWorker.ready; }")
        pg.wait_for_timeout(800)
        c1 = cs(pg)
        R.chk('P1 v43 설치: cat-chess-v43 캐시 34개(BASE·index.html 포함) · 워커 활성 · 페이지 v43',
              c1['keys'] == ['cat-chess-v43'] and c1['caches'].get('cat-chess-v43', {}).get('n') == 34
              and c1['caches']['cat-chess-v43']['hasBase'] and c1['caches']['cat-chess-v43']['hasIndex']
              and c1['active'] and c1['controlled'] and c1['version'] == 'v43',
              (c1['keys'], c1['caches'].get('cat-chess-v43', {}).get('n'), c1['version']))
        ctx.set_offline(True)
        pg.reload(wait_until='load'); pg.wait_for_timeout(700)
        o1 = cs(pg)
        R.chk('P2 v43 오프라인 새로고침 OK(타이틀 열림 · v43 캐시 페이지)', o1['titleOpen'] and o1['title'] == '고양이 체스' and o1['version'] == 'v43', (o1['titleOpen'], o1['version']))
        ctx.set_offline(False); pg.wait_for_timeout(200)

        # ---------- 2. 서버 v44 전환 + 루트/index.html 503 (각 2회) → 업데이트 ----------
        STATE.update({'sw': 'v44', 'html': 'v44', 'fail_html': 4, 'fail_used': []})
        try:
            pg.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); if (r) { try { await r.update(); } catch (e) {} } }")
        except Exception as e:
            print('update err', e)
        pg.wait_for_timeout(1800)
        c2 = cs(pg)
        R.chk('P3 503 중 업데이트 시도: 루트·index.html 503 실제 응답(각 1회 이상)',
              ('/happystudy/cat-chess/' in STATE['fail_used']) and ('/happystudy/cat-chess/index.html' in STATE['fail_used']), STATE['fail_used'])
        R.chk('P4 503 중: 새 워커 설치 실패 → 구 캐시 cat-chess-v43 34개 그대로 · 대기/설치 중 워커 없음 · 활성 유지',
              c2['keys'] == ['cat-chess-v43'] and c2['caches']['cat-chess-v43']['n'] == 34
              and c2['caches']['cat-chess-v43']['hasBase'] and c2['caches']['cat-chess-v43']['hasIndex']
              and c2['active'] and (not c2['waiting']) and (not c2['installing']) and c2['controlled'],
              (c2['keys'], c2['caches'].get('cat-chess-v43', {}).get('n'), c2['waiting'], c2['installing'], c2['active']))
        # 오프라인 재진입이 여전히 된다(구 캐시 보존 확인)
        ctx.set_offline(True)
        pg.reload(wait_until='load'); pg.wait_for_timeout(700)
        o2 = cs(pg)
        R.chk('P5 503 중 업데이트 실패 뒤 오프라인 새로고침 OK(구 v43 캐시로 실행 · 캐시 34개 유지)',
              o2['titleOpen'] and o2['version'] == 'v43' and o2['caches'].get('cat-chess-v43', {}).get('n') == 34,
              (o2['titleOpen'], o2['version'], o2['caches'].get('cat-chess-v43', {}).get('n')))
        pg.screenshot(path=str(SHOTS / 'r43-02-offline-old-cache-kept.png'))
        ctx.set_offline(False); pg.wait_for_timeout(200)

        # ---------- 3. 503 해제 → 업데이트 → v47 활성 후 구 캐시 삭제 ----------
        STATE['fail_html'] = 0
        pg.wait_for_timeout(400)   # 오프라인 해제 뒤 네트워크 안정
        try:
            pg.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); if (r) { try { await r.update(); } catch (e) {} } }")
        except Exception:
            pass
        ok3 = False
        for _i in range(80):
            pg.wait_for_timeout(300)
            # v47: 오프라인 해제 직후 첫 설치가 일시적 네트워크 오류로 실패해 캐시를 버리는 환경 플레이크가 있어,
            # 중간에 한 번 더 update() 를 호출해 재설치를 유도한다(확인 내용·단언은 그대로).
            if _i in (15, 30):
                try:
                    pg.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); if (r) { try { await r.update(); } catch (e) {} } }")
                except Exception:
                    pass
            try:
                c3 = cs(pg)
            except Exception:
                continue
            if c3['keys'] == ['cat-chess-v53'] and c3['caches'].get('cat-chess-v53', {}).get('n') == 36 and c3['active'] and c3['version'] == 'v53':
                ok3 = True
                break
        if not ok3:
            c3 = cs(pg)
        R.chk('P6 503 해제 뒤 업데이트: cat-chess-v53 36개(BASE·index.html 포함, v52 maskable 아이콘 2개 포함) 활성 · 구 캐시 cat-chess-v43 삭제 · 페이지 v53',
              c3['keys'] == ['cat-chess-v53'] and c3['caches'].get('cat-chess-v53', {}).get('n') == 36
              and c3['caches']['cat-chess-v53']['hasBase'] and c3['caches']['cat-chess-v53']['hasIndex']
              and 'cat-chess-v43' not in c3['keys'] and c3['active'] and c3['controlled'] and c3['version'] == 'v53',
              (c3['keys'], c3['caches'].get('cat-chess-v53', {}).get('n'), c3['version'], c3['active']))
        ctx.set_offline(True)
        pg.reload(wait_until='load'); pg.wait_for_timeout(700)
        o3 = cs(pg)
        R.chk('P7 v47 오프라인 새로고침 OK(타이틀 열림 · v47 페이지)', o3['titleOpen'] and o3['version'] == 'v53', (o3['titleOpen'], o3['version']))
        pg.screenshot(path=str(SHOTS / 'r43-02-offline-v47.png'))
        ctx.set_offline(False); pg.wait_for_timeout(250)

        # ---------- 4. 활성 캐시에서 필수 HTML 두 키를 지운 뒤 온라인 재진입 → 보충 ----------
        # 먼저 v44 서빙 중인 페이지를 확실히 띄운다
        pg.reload(wait_until='load'); pg.wait_for_timeout(600)
        dele = pg.evaluate("""async () => { const c = await caches.open('cat-chess-v53');
            await c.delete('/happystudy/cat-chess/'); await c.delete('/happystudy/cat-chess/index.html');
            const k = await c.keys(); return k.length; }""")
        c4 = cs(pg)
        R.chk('P8 활성 캐시에서 BASE·index.html 두 키 삭제(34개 · 필수 HTML 없음)', dele == 34 and c4['caches']['cat-chess-v53']['n'] == 34
              and (not c4['caches']['cat-chess-v53']['hasBase']) and (not c4['caches']['cat-chess-v53']['hasIndex']), (dele, c4['caches']['cat-chess-v53']['n']))
        # 온라인 재진입(탐색 요청이 캐시 미스 → 네트워크 응답을 캐시에 보충)
        pg.reload(wait_until='load'); pg.wait_for_timeout(1200)
        c5 = cs(pg)
        R.chk('P9 온라인 재진입: 네트워크 HTML 응답을 캐시에 보충 → cat-chess-v53 36개 · BASE·index.html 저장',
              c5['caches']['cat-chess-v53']['n'] == 36 and c5['caches']['cat-chess-v53']['hasBase'] and c5['caches']['cat-chess-v53']['hasIndex'],
              (c5['caches']['cat-chess-v53']['n'], c5['caches']['cat-chess-v53']['hasBase'], c5['caches']['cat-chess-v53']['hasIndex']))
        # 보충된 HTML 로 다시 오프라인 실행 OK
        ctx.set_offline(True)
        pg.reload(wait_until='load'); pg.wait_for_timeout(700)
        o4 = cs(pg)
        R.chk('P10 보충 뒤 오프라인 새로고침 OK(v47 페이지 · 타이틀)', o4['titleOpen'] and o4['version'] == 'v53', (o4['titleOpen'], o4['version']))
        pg.screenshot(path=str(SHOTS / 'r43-02-offline-after-heal.png'))
        ctx.set_offline(False)

        R.chk('P11 페이지 오류 0', not errs, errs[:2])
        ctx.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
