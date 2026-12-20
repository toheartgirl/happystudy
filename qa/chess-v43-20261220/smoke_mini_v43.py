#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""피클 미니앱 사본(mini-apps/cat-chess/index.html) v40 스모크 — 공개본 + 🧪 두 블록 구조 보존 확인."""
import json, threading, http.server, socketserver, functools, pathlib

ROOT = pathlib.Path('/workspace')
OUT = pathlib.Path('/workspace/work/happystudy/qa/chess-v43-20261220/results-mini-v43.json')
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8927), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:200] if extra != '' else ''))


src = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html').read_text(encoding='utf-8')
mini = pathlib.Path('/workspace/mini-apps/cat-chess/index.html').read_text(encoding='utf-8')
chk('M1 공개본 🧪 0건 · 미니앱 🧪 5건(두 블록)', src.count('🧪') == 0 and mini.count('🧪') == 5, (src.count('🧪'), mini.count('🧪')))
chk('M2 미니앱에 v43 수정·v42·v41·v40 반영', all(k in mini for k in ['netReceiveFinish', 'netBuildFinish', 'netRebuildFromList', 'netFinalSnap', 'netAskServerTimeout', 'netSyncServerClock', 'function netFindLegal', 'netMoves', 'fz', 'id="netShare"', 'function netShareRoom', 'function netHasApiBackend', 'function netApplyClock', 'function netSnapApply', 'function netSnapAfterMove', 'flipPref', 'NET.snap', 'R41-02', 'oppLockNeed', 'A.replyTok', 'newGameId']))
chk('M3 미니앱에 v40 · v39 기능 보존', 'NET_INVITE' in mini and 'catchess_coach_v1' in mini and 'v38:PAWN-CSS' in mini)
sw = pathlib.Path('/workspace/work/happystudy/cat-chess/sw.js').read_text(encoding='utf-8')
chk('M4 sw.js 캐시 cat-chess-v43', "cat-chess-v43" in sw and "cat-chess-v39" not in sw)

with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
    errs = []; bad = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto('http://127.0.0.1:8927/mini-apps/cat-chess/index.html', wait_until='load'); pg.wait_for_timeout(700)
    chk('M5 미니앱 사본 부팅 · 콘솔 오류 0 · 404 0', pg.is_visible('#titleScreen') and not errs and not bad, (errs[:2], bad[:2]))
    chk('M6 #netShare 버튼 · 공유 함수 존재', pg.evaluate("() => !!document.getElementById('netShare') && typeof netShareRoom === 'function' && typeof netShareUrl === 'function'"))
    # 공유 문구 단위 확인 (미니앱 사본)
    url = pg.evaluate("() => netShareUrl('4821')")
    chk('M7 미니앱 사본 공유 URL 형식 ?room=4821', url.endswith('?room=4821'), url)
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(200)
    t = pg.evaluate("() => netShareText('4821')")
    chk('M8 미니앱 사본 공유 문구(ko): 방 코드 + 링크', '방 코드: 4821' in t and url in t, t.replace('\n', ' / ')[:140])
    # ?room 자동 채움 단위 확인 (probe 전: netRoomFromUrl)
    chk('M9 미니앱 사본 netRoomFromUrl 없음(파라미터 없음)', pg.evaluate("() => netRoomFromUrl()") == '')
    if pg.evaluate("() => !!(window.__hjTestRemote && window.__hjTestRemote.actions)"):
        n = pg.evaluate("() => window.__hjTestRemote.actions.length")
        print('tester remote actions (공개모드 off):', n)
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
json.dump(RES, open(OUT, 'w'), ensure_ascii=False, indent=1)
