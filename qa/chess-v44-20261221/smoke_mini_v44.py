#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""피클 미니앱 사본(mini-apps/cat-chess/index.html) v44 스모크 — 공개본 + 🧪 두 블록 구조 보존 확인."""
import json, threading, http.server, socketserver, functools, pathlib

ROOT = pathlib.Path('/workspace')
OUT = pathlib.Path('/workspace/work/happystudy/qa/chess-v44-20261221/results-mini-v44.json')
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
chk('M2 미니앱에 v44 수정·v43·v42·v41·v40 반영', all(k in mini for k in [
    'netReceiveFinish', 'netBuildFinish', 'netRebuildFromList', 'netFinalSnap', 'netAskServerTimeout', 'netSyncServerClock',
    'function netFindLegal', 'netMoves', 'fz', 'id="netShare"', 'function netShareRoom', 'function netHasApiBackend',
    'function netApplyClock', 'function netSnapApply', 'function netSnapAfterMove', 'flipPref', 'NET.snap', 'R41-02',
    'oppLockNeed', 'A.replyTok', 'newGameId',
    # v44 (R43-01~04)
    'function netNewGid', 'NET.gid', "gid: NET.gid || ''", 'by: mover', 'NET.gen',
    '시간 초과로 끝났어요', '복기 중이에요 · 기물은 움직이지 않아요', 'if (over){ renderClocks(); return; }']))
chk('M2b 미니앱 사본에 SW 전용 코드 없음(공개 index 그대로)', 'ESSENTIAL' not in mini and 'healCache' not in mini)
chk('M3 미니앱에 v40 · v39 기능 보존', 'NET_INVITE' in mini and 'catchess_coach_v1' in mini and 'v38:PAWN-CSS' in mini)
sw = pathlib.Path('/workspace/work/happystudy/cat-chess/sw.js').read_text(encoding='utf-8')
chk('M4 sw.js 캐시 cat-chess-v44', "cat-chess-v44" in sw and "cat-chess-v43" not in sw)
apppy = pathlib.Path('/workspace/mini-apps/cat-chess/app.py').read_text(encoding='utf-8')
chk('M4b app.py 백엔드 보존 + gid·gen', 'def finalize_timeout' in apppy and '"gid"' in apppy and '"gen"' in apppy and 'stale_game' in apppy)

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
    url = pg.evaluate("() => netShareUrl('4821')")
    chk('M7 미니앱 사본 공유 URL 형식 ?room=4821', url.endswith('?room=4821'), url)
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(200)
    t = pg.evaluate("() => netShareText('4821')")
    chk('M8 미니앱 사본 공유 문구(ko): 방 코드 + 링크', '방 코드: 4821' in t and url in t, t.replace('\n', ' / ')[:140])
    chk('M9 미니앱 사본 netRoomFromUrl 없음(파라미터 없음)', pg.evaluate("() => netRoomFromUrl()") == '')
    chk('M10 미니앱 사본 v44 함수·진단값 존재', pg.evaluate("() => typeof netNewGid === 'function' && 'netGid' in __diag() && 'netGen' in __diag() && typeof netReceiveFinish === 'function'"))
    if pg.evaluate("() => !!(window.__hjTestRemote && window.__hjTestRemote.actions)"):
        n = pg.evaluate("() => window.__hjTestRemote.actions.length")
        print('tester remote actions (공개모드 off):', n)
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
json.dump(RES, open(OUT, 'w'), ensure_ascii=False, indent=1)
