#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""피클 미니앱 사본(mini-apps/cat-chess/index.html) v48 스모크 — 공개본 + 🧪 두 블록 구조 보존 확인.
   + v46 가로 740×360 공부대전 · v47 친구 대전 가로 대사 2열 그리드가 미니앱 사본에서도 동일하게 동작하는지 확인."""
import json, threading, http.server, socketserver, functools, pathlib

ROOT = pathlib.Path('/workspace')
OUT = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223/results-mini-v51.json')
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


httpd = Srv(('127.0.0.1', 10128), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:200] if extra != '' else ''))


NO_SW = "try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}"

src = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html').read_text(encoding='utf-8')
mini = pathlib.Path('/workspace/mini-apps/cat-chess/index.html').read_text(encoding='utf-8')
chk('M1 공개본 🧪 0건 · 미니앱 🧪 5건(두 블록)', src.count('🧪') == 0 and mini.count('🧪') == 5, (src.count('🧪'), mini.count('🧪')))
chk('M2 미니앱에 v47·v46·v45·v44 수정 반영', all(k in mini for k in [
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
    'availW2', 'availH2', 'var land = false;', 'L45-01',
    # v47 (친구 대전 가로 대사·이모티콘 2열 그리드 + 말풍선 자리)
    'id="emoteTip"', 'seatTipSync', 'grid-template-columns:repeat(2,minmax(0,1fr))', 'bubble them up',
    # v48 (냥코치 전술·엔드게임 코칭 심화 + 전술 퍼즐 힌트 2단계 + CC-08 키보드)
    'STUDY_SCEN', 'sFork', 'sLineTactics', 'sCheckKind', 'sOpeningCheck', 'sRookHint', 'sPromoHint', 'sOpeningHint',
    'acadscnbtn', 'hintStage', 'onBoardKey', 'onAcadBoardKey', 'acadKbSync', 'function sqIdx',
    # v51 (🏆 명국 따라 두기 + 📋 기보 복사)
    '"masters"', 'acadMaster', 'masterOnCell', 'masterApplyScripted', 'masterPromoPick', 'acadmpbtn',
    'endCopyPgn', 'sanFromState', 'gamePgnText', 'pgnMovesText', '__ccPgn',
    # v51 (해설·문제·UI 고도화)
    'prins', 'princip', 'whybody', '왜 이 수가 정답일까요?', '명국 5선', '7q/8/8/8/3k4/8/8/2B3K1', 'function pieceNameKo', "ver: 'v51'"]))
chk('M2b 미니앱 사본에 SW 전용 코드 없음(공개 index 그대로)', 'ESSENTIAL' not in mini and 'healCache' not in mini)
chk('M3 미니앱에 v40 · v39 기능 보존', 'NET_INVITE' in mini and 'catchess_coach_v1' in mini and 'v38:PAWN-CSS' in mini)
sw = pathlib.Path('/workspace/work/happystudy/cat-chess/sw.js').read_text(encoding='utf-8')
chk('M4 sw.js 캐시 cat-chess-v51', "cat-chess-v51" in sw and "cat-chess-v48" not in sw and "cat-chess-v46" not in sw and "cat-chess-v43" not in sw and "cat-chess-v45" not in sw)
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
    pg.goto('http://127.0.0.1:10128/mini-apps/cat-chess/index.html', wait_until='load'); pg.wait_for_timeout(700)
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
    chk('M11b 미니앱 사본 v51 표식(__ccAcad.ver)', pg.evaluate("() => __ccAcad.ver") == 'v51', pg.evaluate("() => __ccAcad.ver"))
    pg.evaluate("() => { setLang('ko'); document.getElementById('titlePlay').click(); }"); pg.wait_for_timeout(300)
    pg.click('#homeAcademy'); pg.wait_for_timeout(350)
    chk('M12 미니앱 사본 v45 공부대전 카드·코치 함수', pg.is_visible('#acadStudy') and '공부대전' in pg.inner_text('#acadStudy')
        and pg.evaluate("() => typeof __ccCoach.studyEval === 'function' && typeof __ccCoach.studyHint === 'function' && typeof __ccCoach.studyAfterAI === 'function'"))
    scn = pg.eval_on_selector_all('#acadHub .acadscnbtn', 'e => e.map(x => x.getAttribute("data-scn"))')
    pg.click('#acadHub .acadscnbtn[data-scn="opening"]'); pg.wait_for_timeout(400)
    st1 = pg.evaluate("() => __ccAcad.state().study")
    pg.click('#acadPlayBack'); pg.wait_for_timeout(350)
    pg.evaluate("() => { __ccAcad.startPuzzle(0, 0); }"); pg.wait_for_timeout(320)
    pg.click('#acadHintBtn'); pg.wait_for_timeout(200)
    h1 = pg.inner_text('#acadMsg')
    pg.click('#acadHintBtn'); pg.wait_for_timeout(220)
    h2 = pg.inner_text('#acadMsg')
    stars = pg.locator('#acadBoard .sq .acadsq-star:visible').count()
    chk('M12b 미니앱 사본 v48: 상황별 연습 칩 3개 · 오프닝 시나리오 시작 · 퍼즐 힌트 1→2단계(별 1)',
        scn == ['opening', 'rook', 'promo'] and st1 and st1.get('scen') == 'opening' and '힌트 1단계' in h1 and '힌트 2단계' in h2 and stars == 1,
        (scn, st1, h1[:30].replace('\n', ' '), h2[:30].replace('\n', ' '), stars))
    # v51: 미니앱 사본 — 🏆 명국 따라 두기 · 📋 기보 복사
    pg.evaluate("() => { __ccAcad.back(); }"); pg.wait_for_timeout(250)
    pg.evaluate("() => { __ccAcad.back(); }"); pg.wait_for_timeout(250)
    vm = pg.evaluate("() => { const m = __ccAcad.verifyMasters(); return { ok: m.ok, n: m.games.length }; }")
    chk('M12c 미니앱 사본 v51: 허브 명국 카드 · verifyMasters 5/5',
        pg.is_visible('#acadMaster') and '명국 따라 두기' in pg.inner_text('#acadMaster') and vm['ok'] and vm['n'] == 5,
        (pg.inner_text('#acadMaster').replace('\n', ' | ')[:80], vm))
    pg.click('#acadMaster'); pg.wait_for_timeout(300)
    rows = pg.eval_on_selector_all('#acadListView .row', 'e => e.map(x => x.getAttribute("data-master"))')
    pg.click('#acadListView .row[data-master="M02"]'); pg.wait_for_timeout(350)
    for _ in range(10):
        if pg.evaluate("() => __ccAcad.state().master.pending"): break
        pg.click('#acadNextBtn'); pg.wait_for_timeout(70)
    def _mtap(n):
        pg.click('#acadBoard .sq[data-i="%d"]' % ((8 - int(n[1])) * 8 + (ord(n[0]) - 97))); pg.wait_for_timeout(110)
    _mtap('d1'); _mtap('h5'); pg.wait_for_timeout(120)
    pg.click('#acadNextBtn'); pg.wait_for_timeout(120)
    _mtap('h5'); _mtap('f7'); pg.wait_for_timeout(180)
    mst = pg.evaluate("() => __ccAcad.state().master")
    chk('M12d 미니앱 사본 v51: M02 핵심 수 2개(3.Qh5·4.Qxf7#) 직접 두고 완주 · 완주 저장',
        rows == ['M01', 'M02', 'M03', 'M04', 'M05'] and mst['atEnd'] and mst['done'] and '명국 완주' in pg.inner_text('#acadMsg')
        and pg.evaluate("() => !!JSON.parse(localStorage.getItem('catchess_master_v1') || '{}').M02"), (rows, mst))
    chk('M12e 미니앱 사본 v51: 결과 창 기보 복사 버튼·PGN 빌더 존재 · 공개본 🧪 0 유지',
        pg.evaluate("() => !!document.getElementById('endCopyPgn') && typeof __ccPgn.build === 'function' && typeof __ccPgn.san === 'function'")
        and pathlib.Path('/workspace/work/happystudy/cat-chess/index.html').read_text(encoding='utf-8').count('🧪') == 0)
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
    pg2.goto('http://127.0.0.1:10128/mini-apps/cat-chess/index.html', wait_until='load'); pg2.wait_for_timeout(600)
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
    pg2.screenshot(path='/workspace/work/cat-chess-v51/shots/v46-mini-740x360-study.png')
    # v51: 미니앱 사본 740×360 명국 화면
    pg2.evaluate("() => { __ccAcad.back(); }"); pg2.wait_for_timeout(250)
    pg2.evaluate("() => document.getElementById('acadMaster').click()"); pg2.wait_for_timeout(300)
    pg2.click('#acadListView .row[data-master="M01"]'); pg2.wait_for_timeout(350)
    for _ in range(30):
        if pg2.evaluate("() => __ccAcad.state().master.pending"): break
        pg2.click('#acadNextBtn'); pg2.wait_for_timeout(60)
    mm = pg2.evaluate("""() => {
      const de = document.documentElement; const R = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,r:r.right,b:r.bottom}; };
      const sqs = [...document.querySelectorAll('#acadBoard .sq')].map(e => e.getBoundingClientRect());
      return { docH: de.scrollHeight, docW: de.scrollWidth, vw: innerWidth, vh: innerHeight,
        sqVis: sqs.filter(q => q.left >= -0.5 && q.top >= -0.5 && q.right <= innerWidth+0.5 && q.bottom <= innerHeight+0.5).length,
        board: R('#acadBoard'), box: R('#acadBox'), msg: R('#acadMsg'), acts: R('.acadacts'), pend: __ccAcad.state().master.pending };
    }""")
    chk('M14b 미니앱 사본 740×360 명국 핵심 수 화면: 스크롤 0 · 판 280px · 64칸 전부 · 안내/버튼 화면 안',
        mm['docH'] <= 360 and mm['docW'] <= 740 and round(mm['board']['w']) == 280 and mm['sqVis'] == 64 and mm['pend']
        and mm['box']['b'] <= 360 and mm['msg']['y'] >= 50 and mm['msg']['b'] <= 360 and mm['acts']['b'] <= 360, mm)
    pg2.screenshot(path='/workspace/work/cat-chess-v51/shots/v51-mini-740x360-master.png')
    chk('M14 미니앱 사본 740×360 콘솔 오류 0', len(e2) == 0, e2[:3])
    ctx2.close()

    # v47: 미니앱 사본 가로 740×360 친구 대전 (공개본과 같은 2열 대사 그리드 + 말풍선 자리)
    import json as _json, urllib.parse as _up
    calls = []
    def _api(route):
        req = route.request
        path = _up.urlparse(req.url).path.split('/cat-chess/')[-1]
        try:
            body = _json.loads(req.post_data) if req.post_data else {}
        except Exception:
            body = {}
        calls.append((req.method, path, body))
        room = {'code': '4821', 'status': 'playing', 'breeds': {'w': 'dust', 'b': 'calico'}, 'hostSide': 'w', 'turn': 'w',
                'moves': [], 'result': None, 'players': {'w': True, 'b': True}, 'side': 'w', 'chat': [], 'updated': 0, 'gid': 'mini-v47-gid', 'gen': 0, 'timer': 0, 't0': 0}
        if path == 'api/ping':
            route.fulfill(status=200, content_type='application/json', body=_json.dumps({'ok': True, 'rooms': True}))
        elif path in ('api/room/create', 'api/room/join'):
            route.fulfill(status=200, content_type='application/json', body=_json.dumps({'ok': True, 'code': '4821', 'side': 'w', 'room': room}))
        else:
            route.fulfill(status=200, content_type='application/json', body=_json.dumps({'ok': True, 'room': room}))
    ctx3 = br.new_context(viewport={'width': 740, 'height': 360}, device_scale_factor=1, has_touch=True, is_mobile=True)
    pg3 = ctx3.new_page(); pg3.add_init_script('window.__PICKLE_MINIAPP__ = true;\n' + NO_SW)
    pg3.route('**/cat-chess/api/**', _api)
    e3 = []
    pg3.on('pageerror', lambda e: e3.append(str(e)))
    pg3.on('console', lambda m: e3.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg3.goto('http://127.0.0.1:10128/mini-apps/cat-chess/index.html', wait_until='load'); pg3.wait_for_timeout(700)
    pg3.evaluate("() => setLang('ko')"); pg3.wait_for_timeout(200)
    pg3.click('#titlePlay'); pg3.wait_for_timeout(300)
    pg3.click('#homeNet'); pg3.wait_for_timeout(600)
    pg3.wait_for_function("() => NET.checked === true && NET.available === true", timeout=8000)
    pg3.wait_for_function("() => document.getElementById('netStart').hidden === false", timeout=4000)
    pg3.click('#netCreate'); pg3.wait_for_function("() => screen === 'game' && !!NET.code", timeout=8000)
    pg3.wait_for_timeout(700)
    mm = pg3.evaluate("""() => {
      const de=document.documentElement; const sr=document.getElementById('emoteStrip').getBoundingClientRect();
      const chips=[...document.querySelectorAll('#emoteStrip button')].map(b=>{const r=b.getBoundingClientRect(); const sp=b.querySelector('span');
        return {id:b.getAttribute('data-emote'), text:sp.textContent, x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), fs:parseFloat(getComputedStyle(sp).fontSize), pos:getComputedStyle(sp).position,
          clip:sp.scrollHeight>sp.clientHeight+1||sp.scrollWidth>sp.clientWidth+1, full: r.top>=sr.top-0.5&&r.bottom<=sr.bottom+0.5&&r.left>=sr.left-0.5&&r.right<=sr.right+0.5&&r.bottom<=innerHeight+0.5};});
      const tip=document.getElementById('emoteTip');
      return {docH:de.scrollHeight, docW:de.scrollWidth, vw:innerWidth, vh:innerHeight, boardW:document.getElementById('board').getBoundingClientRect().width,
        tipVis: tip.offsetHeight>0, tipText:tip.textContent.trim(), stripSW:document.getElementById('emoteStrip').scrollWidth, stripCW:document.getElementById('emoteStrip').clientWidth,
        emoteVis: document.getElementById('emoteBar').offsetHeight>0, chips};
    }""")
    xs = sorted(set(round(c['x']) for c in mm['chips']))
    full = [c for c in mm['chips'] if c['full']]
    chk('M15 미니앱 사본 740×360 친구 대전: 대사 27개 2열 그리드 · 스크롤 없이 8개 · 가로 스크롤 0 · 힌트 줄 · 힌트 줄 문구 · 판 280px · 문서 스크롤 0',
        mm['emoteVis'] and mm['tipVis'] and mm['tipText'] == '💬 누르면 냥이 말풍선이 떠요' and len(mm['chips']) == 27 and len(xs) == 2 and len(full) >= 8
        and all(not c['clip'] and c['pos'] == 'static' and c['fs'] >= 8.5 and len(c['text']) >= 2 for c in mm['chips'])
        and mm['stripSW'] <= mm['stripCW'] + 1 and round(mm['boardW']) == 280 and mm['docH'] <= 360 and mm['docW'] <= 740,
        (len(full), xs, mm['boardW'], mm['docH'], mm['stripSW'], mm['stripCW'], mm['tipText']))
    b0 = mm['chips'][0]
    pg3.touchscreen.tap(b0['x'] + b0['w'] / 2, b0['y'] + b0['h'] / 2); pg3.wait_for_timeout(600)
    mb = pg3.evaluate("""() => { const e=document.getElementById('bubbleMe'); const r=e.getBoundingClientRect(); const t=document.getElementById('emoteTip').getBoundingClientRect();
      return {hidden:e.hidden, cls:e.className, text:document.getElementById('bubbleMeTx').textContent, y:+r.y.toFixed(1), b:+r.bottom.toFixed(1), ty:+t.y.toFixed(1), tb:+t.bottom.toFixed(1), quiet:document.getElementById('emoteTip').classList.contains('quiet')}; }""")
    says = [c for c in calls if c[1] == 'api/room/say']
    chk('M16 미니앱 사본: 칩 터치 → stamp hi 전송 + 말풍선이 힌트 줄 안(안녕! 반가워 냥 · quiet)',
        len(says) >= 1 and says[-1][2].get('k') == 'stamp' and says[-1][2].get('v') == 'hi' and (not mb['hidden']) and 'lane' in mb['cls']
        and mb['text'] == '안녕! 반가워 냥' and mb['y'] >= mb['ty'] - 3.5 and mb['b'] <= mb['tb'] + 3.5 and mb['quiet'], (says[-1] if says else None, mb))
    if pg3.evaluate("() => !!(window.__hjTestRemote && window.__hjTestRemote.actions)"):
        print('tester remote actions (미니앱 사본 가로):', pg3.evaluate("() => window.__hjTestRemote.actions.length"))
    pg3.screenshot(path='/workspace/work/cat-chess-v51/shots/v47-mini-740x360-friend.png')
    chk('M17 미니앱 사본 740×360 친구 대전 콘솔 오류 0', len(e3) == 0, e3[:3])
    ctx3.close()
    br.close()


ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
json.dump(RES, open(OUT, 'w'), ensure_ascii=False, indent=1)
