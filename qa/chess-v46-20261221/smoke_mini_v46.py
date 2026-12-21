#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""피클 미니앱 사본(mini-apps/cat-chess/index.html) v46 스모크 — 공개본 + 🧪 두 블록 구조 보존 확인.
   + v46 가로 740×360 공부대전 레이아웃이 미니앱 사본에서도 동일하게 동작하는지 확인."""
import json, threading, http.server, socketserver, functools, pathlib

ROOT = pathlib.Path('/workspace')
OUT = pathlib.Path('/workspace/work/happystudy/qa/chess-v46-20261221/results-mini-v46.json')
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


httpd = Srv(('127.0.0.1', 8928), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:200] if extra != '' else ''))


NO_SW = "try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}"

src = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html').read_text(encoding='utf-8')
mini = pathlib.Path('/workspace/mini-apps/cat-chess/index.html').read_text(encoding='utf-8')
chk('M1 공개본 🧪 0건 · 미니앱 🧪 5건(두 블록)', src.count('🧪') == 0 and mini.count('🧪') == 5, (src.count('🧪'), mini.count('🧪')))
chk('M2 미니앱에 v46·v45·v44 수정 반영', all(k in mini for k in [
    'netReceiveFinish', 'netBuildFinish', 'netRebuildFromList', 'netFinalSnap', 'netAskServerTimeout', 'netSyncServerClock',
    'function netFindLegal', 'netMoves', 'fz', 'id="netShare"', 'function netShareRoom', 'function netHasApiBackend',
    'function netApplyClock', 'function netSnapApply', 'function netSnapAfterMove', 'flipPref', 'NET.snap', 'R41-02',
    'oppLockNeed', 'A.replyTok', 'newGameId',
    # v44 (R43-01~04)
    'function netNewGid', 'NET.gid', "gid: NET.gid || ''", 'by: mover', 'NET.gen',
    '시간 초과로 끝났어요', '복기 중이에요 · 기물은 움직이지 않아요', 'if (over){ renderClocks(); return; }',
    # v45 (전술 퍼즐 200 · 레슨 55스텝 · 공부대전)
    '공부대전', '냥코치 무한 훈수 모드', 'Study Match', 'Cat Coach Unlimited Hints', 'studyEval', 'studyAfterAI', 'studyHint',
    'STUDY_START_FEN', 'acadStudy', 'acadlv', '수비수 제거', '디스커버드 체크',
    # v46 (L45-01: 배움 교실·공부대전 가로 레이아웃)
    'main.acad.is-play .acadplay{display:contents}', 'main.acad.is-play .acadboxwrap{grid-column:1; grid-row:1 / span 5',
    'availW2', 'availH2', "ver: 'v46'", 'var land = false;', 'L45-01']))
chk('M2b 미니앱 사본에 SW 전용 코드 없음(공개 index 그대로)', 'ESSENTIAL' not in mini and 'healCache' not in mini)
chk('M3 미니앱에 v40 · v39 기능 보존', 'NET_INVITE' in mini and 'catchess_coach_v1' in mini and 'v38:PAWN-CSS' in mini)
sw = pathlib.Path('/workspace/work/happystudy/cat-chess/sw.js').read_text(encoding='utf-8')
chk('M4 sw.js 캐시 cat-chess-v46', "cat-chess-v46" in sw and "cat-chess-v43" not in sw and "cat-chess-v45" not in sw)
apppy = pathlib.Path('/workspace/mini-apps/cat-chess/app.py').read_text(encoding='utf-8')
chk('M4b app.py 백엔드 보존 + gid·gen', 'def finalize_timeout' in apppy and '"gid"' in apppy and '"gen"' in apppy and 'stale_game' in apppy)

with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page(); pg.add_init_script(NO_SW)
    errs = []; bad = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto('http://127.0.0.1:8928/mini-apps/cat-chess/index.html', wait_until='load'); pg.wait_for_timeout(700)
    chk('M5 미니앱 사본 부팅 · 콘솔 오류 0 · 404 0', pg.is_visible('#titleScreen') and not errs and not bad, (errs[:2], bad[:2]))
    chk('M6 #netShare 버튼 · 공유 함수 존재', pg.evaluate("() => !!document.getElementById('netShare') && typeof netShareRoom === 'function' && typeof netShareUrl === 'function'"))
    url = pg.evaluate("() => netShareUrl('4821')")
    chk('M7 미니앱 사본 공유 URL 형식 ?room=4821', url.endswith('?room=4821'), url)
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(200)
    t = pg.evaluate("() => netShareText('4821')")
    chk('M8 미니앱 사본 공유 문구(ko): 방 코드 + 링크', '방 코드: 4821' in t and url in t, t.replace('\n', ' / ')[:140])
    chk('M9 미니앱 사본 netRoomFromUrl 없음(파라미터 없음)', pg.evaluate("() => netRoomFromUrl()") == '')
    chk('M10 미니앱 사본 v44 함수·진단값 존재', pg.evaluate("() => typeof netNewGid === 'function' && 'netGid' in __diag() && 'netGen' in __diag() && typeof netReceiveFinish === 'function'"))
    va = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return { ok: v.ok, counts: v.counts }; }")
    chk('M11 미니앱 사본 v45 verifyAll: 퍼즐 200 · 스텝 55 · 합계 212', va['ok'] and va['counts'] == {'lessons': 12, 'steps': 55, 'puzzles': 200, 'total': 212}, va)
    chk('M11b 미니앱 사본 v46 표식(__ccAcad.ver)', pg.evaluate("() => __ccAcad.ver") == 'v46', pg.evaluate("() => __ccAcad.ver"))
    pg.evaluate("() => { setLang('ko'); document.getElementById('titlePlay').click(); }"); pg.wait_for_timeout(300)
    pg.click('#homeAcademy'); pg.wait_for_timeout(350)
    chk('M12 미니앱 사본 v45 공부대전 카드·코치 함수', pg.is_visible('#acadStudy') and '공부대전' in pg.inner_text('#acadStudy')
        and pg.evaluate("() => typeof __ccCoach.studyEval === 'function' && typeof __ccCoach.studyHint === 'function' && typeof __ccCoach.studyAfterAI === 'function'"))
    if pg.evaluate("() => !!(window.__hjTestRemote && window.__hjTestRemote.actions)"):
        n = pg.evaluate("() => window.__hjTestRemote.actions.length")
        print('tester remote actions (미니앱 사본):', n)
    ctx.close()

    # v46: 미니앱 사본 가로 740×360 공부대전
    ctx2 = br.new_context(viewport={'width': 740, 'height': 360}, device_scale_factor=1, has_touch=True, is_mobile=True)
    pg2 = ctx2.new_page(); pg2.add_init_script(NO_SW)
    e2 = []
    pg2.on('pageerror', lambda e: e2.append(str(e)))
    pg2.on('console', lambda m: e2.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg2.goto('http://127.0.0.1:8928/mini-apps/cat-chess/index.html', wait_until='load'); pg2.wait_for_timeout(600)
    pg2.evaluate("() => setLang('ko')")
    pg2.click('#titlePlay'); pg2.wait_for_timeout(300)
    pg2.click('#homeAcademy'); pg2.wait_for_timeout(350)
    pg2.click('#acadStudy'); pg2.wait_for_timeout(450)
    m = pg2.evaluate("""() => {
      const de = document.documentElement; const R = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,r:r.right,b:r.bottom}; };
      const sqs = [...document.querySelectorAll('#acadBoard .sq')].map(e => e.getBoundingClientRect());
      return { docH: de.scrollHeight, docW: de.scrollWidth, vw: innerWidth, vh: innerHeight,
        sqVis: sqs.filter(q => q.left >= -0.5 && q.top >= -0.5 && q.right <= innerWidth+0.5 && q.bottom <= innerHeight+0.5).length,
        board: R('#acadBoard'), box: R('#acadBox'), msg: R('#acadMsg'), acts: R('.acadacts'), dots: R('#acadDots') };
    }""")
    chk('M13 미니앱 사본 740×360 공부대전: 스크롤 0 · 판 280px · 64칸 전부 · 안내/버튼 화면 안',
        m['docH'] <= 360 and m['docW'] <= 740 and round(m['board']['w']) == 280 and m['sqVis'] == 64
        and m['box']['b'] <= 360 and m['msg']['y'] >= 50 and m['msg']['b'] <= 360 and m['acts']['b'] <= 360 and m['dots']['b'] <= 360,
        m)
    pg2.screenshot(path='/workspace/work/cat-chess-v46/shots/v46-mini-740x360-study.png')
    chk('M14 미니앱 사본 740×360 콘솔 오류 0', len(e2) == 0, e2[:3])
    ctx2.close()
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
json.dump(RES, open(OUT, 'w'), ensure_ascii=False, indent=1)
