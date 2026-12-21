#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v43 R42-01 — 피클 미니앱(api) 경로 브라우저 검증: 실제 app.py 를 Playwright 라우트 → Flask test_client 로 연결.

  A. 백(방장) e2e4 가 서버 수신 시각에 이미 만료: 서버가 거절·시간패 확정 → 방장 화면 되돌림 · 손님도 같은 최종 판
  B. 흑(손님) e7e5 가 서버 수신 시각에 이미 만료: 서버가 거절·시간패 확정 → 손님 화면 되돌림 · 양쪽 같은 최종 판
  C. 화면 시계가 0이 돼도 클라이언트가 스스로 끝내지 않고 서버 GET 을 불러 서버 확정으로 종료
  D. 손님 기기 시계 +45초 오차 → 응답의 서버 시각(now) 보정으로 양쪽 시계 일치
"""
import json, os, sys, time, tempfile
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

TMP = tempfile.mkdtemp(prefix='catchess-v43-api-br-')
os.environ['DATA_DIR'] = TMP
sys.path.insert(0, '/workspace/mini-apps/cat-chess')
import app as appmod   # noqa: E402
appmod.app.config['TESTING'] = True

PORT = 10167
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r42-01-api-client')

SKEW_STUB = r"""
(function(){
  var _now = Date.now.bind(Date);
  window.__skew = 0;
  Date.now = function(){ return _now() + (window.__skew || 0); };
})();
"""

STATE = """() => { const d=__diag(); const b=[];
  for (let i=0;i<64;i++){ const p=st.b[i]; if(p) b.push(i+':'+p.c+p.t); }
  const cm=document.getElementById('clkMe'), co=document.getElementById('clkOpp');
  return { screen:screen, timer:d.timer, cw:+d.clockW.toFixed(3), cb:+d.clockB.toFixed(3),
    meT:cm.hidden?null:cm.textContent, opT:co.hidden?null:co.textContent,
    seat:seat, isHost:NET.isHost, snap:d.netSnap, moves:d.netMoves, movesApplied:NET.movesApplied,
    turn:st.turn, board:b.join(','), over:over,
    endResult: END ? END.result : null, endWinner: END ? END.winner : null,
    endText: document.getElementById('endText').textContent,
    endOpen: !document.getElementById('endOvl').hidden,
    counted: d.countedGame, wins: localStorage.getItem('catchess_wins'), losses: localStorage.getItem('catchess_losses'),
    e2: st.b[52] ? st.b[52].c + st.b[52].t : '', e4: st.b[36] ? st.b[36].c + st.b[36].t : '',
    e7: st.b[12] ? st.b[12].c + st.b[12].t : '', e5: st.b[28] ? st.b[28].c + st.b[28].t : '',
    netOffset: d.netOffset, roomStatus: NET.room ? NET.room.status : null, msg:document.getElementById('netMessage') ? '' : '' }; }"""


class ApiState:
    def __init__(self):
        self.calls = []
        self.before = None      # hook(method, path) called just before forwarding to Flask
        self.code = None
        self.pretend_until = 0  # 이 시각까지 GET api/room/<code> 는 서버에 묻지 않고 저장된(아직 playing) 방을 그대로 돌려준다

    def route(self):
        st = self

        def handler(route):
            req = route.request
            path = req.url.split('/cat-chess/')[-1].split('?')[0]
            method = req.method
            who = (req.headers or {}).get('x-user', '') or ''
            body = req.post_data
            st.calls.append({'m': method, 'p': path, 'who': who, 'at': time.time()})
            if st.before:
                st.before(method, path)
            if method == 'GET' and st.pretend_until and time.time() < st.pretend_until and st.code and path == 'api/room/' + st.code:
                room = appmod.load_room(st.code)
                route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'room': appmod.public(room, who)}))
                return
            tc = appmod.app.test_client()
            hdr = {'X-User': who} if who else {}
            if method == 'GET':
                r = tc.get('/' + path, headers=hdr)
            else:
                r = tc.post('/' + path, data=(body or '{}'), content_type='application/json', headers=hdr)
            route.fulfill(status=r.status_code, content_type='application/json', body=r.get_data(as_text=True))
        return handler


def room_of(code):
    return appmod.load_room(code)


def force_clk(code, w, b, age_ms, ply):
    room = appmod.load_room(code)
    room['clk'] = {'tm': room.get('timer', '3'), 'w': w, 'b': b, 't0': int(time.time() * 1000) - age_ms, 'ply': ply}
    appmod.save_room(room)


def same_final(tag, hs, gs, ply):
    R.chk('%s: 양쪽 보드 일치 · %d반수 · 같은 차례/결과/승자' % (tag, ply),
          hs['board'] == gs['board'] and hs['moves'] == gs['moves'] == ply and hs['movesApplied'] == gs['movesApplied'] == ply and hs['turn'] == gs['turn'] == ('w' if ply % 2 == 0 else 'b'),
          (hs['moves'], gs['moves'], hs['turn'], gs['turn']))
    R.chk('%s: 양쪽 종료 결과 일치 (%s · 승자 %s)' % (tag, hs['endResult'], hs['endWinner']),
          hs['over'] and gs['over'] and hs['endResult'] == gs['endResult'] == 'timeout' and hs['endWinner'] == gs['endWinner'],
          (hs['over'], gs['over'], hs['endResult'], gs['endResult'], hs['endWinner'], gs['endWinner']))
    R.chk('%s: 양쪽 잔여 시간 완전 일치 (Δw=%.3f Δb=%.3f · 흰 %.3f/%.3f 검 %.3f/%.3f)' % (tag, abs(hs['cw'] - gs['cw']), abs(hs['cb'] - gs['cb']), hs['cw'], gs['cw'], hs['cb'], gs['cb']),
          abs(hs['cw'] - gs['cw']) <= 0.001 and abs(hs['cb'] - gs['cb']) <= 0.001, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        st_api = ApiState()

        def mk(who):
            ctx, pg = new_ctx(br, SKEW_STUB + "window.__PICKLE_MINIAPP__=true;" + NO_SW, 390, 844, routes=[('**/cat-chess/api/**', st_api.route())])
            ctx.set_extra_http_headers({'X-User': who})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.set_default_timeout(20000)
            pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
            pg.evaluate("() => setLang('ko')")
            return ctx, pg, errs

        ctxh, host, eh = mk('host')
        ctxg, guest, eg = mk('guest')
        host.evaluate("() => openSetupFor('friend')"); host.wait_for_timeout(300)
        host.evaluate("() => { FIRST.friend='me'; setTimerPick('3'); }"); host.wait_for_timeout(150)
        host.click('#netCreate'); host.wait_for_timeout(500)
        code = host.evaluate("() => NET.code")
        st_api.code = code
        guest.evaluate("() => openSetupFor('friend')"); guest.wait_for_timeout(300)
        guest.fill('#netCode', code); guest.click('#netJoin'); guest.wait_for_timeout(500)
        for i in range(25):
            host.wait_for_timeout(300)
            if host.evaluate("() => NET.room && NET.room.status === 'playing' && NET.clock && NET.clock.tm === '3'") and \
               guest.evaluate("() => NET.room && NET.room.status === 'playing' && NET.clock && NET.clock.tm === '3' && NET.movesApplied === 0"):
                break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        R.chk('0 api 시작: 양쪽 3분·170~180초·흰 차례·같은 시계',
              hs['screen'] == 'game' and gs['screen'] == 'game' and hs['timer'] == '3' and gs['timer'] == '3' and 170 <= hs['cw'] <= 180 and 170 <= gs['cw'] <= 180 and hs['turn'] == gs['turn'] == 'w'
              and abs(hs['cw'] - gs['cw']) <= 0.3,
              (hs['cw'], gs['cw'], hs['turn']))

        # ---------- A. 백(방장)의 e4 가 서버 수신 시각에 이미 만료 ----------
        force_clk(code, 2.2, 180, 0, 0)
        for i in range(12):
            host.wait_for_timeout(250)
            if host.evaluate("() => __diag().clockW < 2.0") and guest.evaluate("() => __diag().clockW < 2.0"):
                break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        R.chk('A1 서버 스냅샷 반영: 양쪽 백 잔여 2초 미만 · 아직 진행 중', (not hs['over']) and (not gs['over']) and 0 < hs['cw'] < 2.0 and 0 < gs['cw'] < 2.0,
              (hs['over'], gs['over'], hs['cw'], gs['cw']))

        fired = {'n': 0}

        def expire_on_move(method, path):
            if method == 'POST' and path == 'api/room/move' and fired['n'] == 0:
                fired['n'] += 1
                force_clk(code, 0.2, 180, 2500, 0)   # 서버가 이 요청을 받는 시점에 이미 백 만료
        st_api.before = expire_on_move
        host.evaluate("() => { const lm = legalMoves(st).filter(m => m.from === 52 && m.to === 36); commitMove(lm[0]); }")
        host.wait_for_timeout(700)
        hs = host.evaluate(STATE)
        R.chk('A2 만료 뒤 도착한 백 e4: 서버가 거절 → 방장 화면 즉시 확정 판으로 되돌림(0반수 · e2 폰 · 백 0초 · 흑 180초 · 승자 흑)',
              fired['n'] == 1 and hs['over'] and hs['endResult'] == 'timeout' and hs['endWinner'] == 'b' and hs['moves'] == 0 and hs['movesApplied'] == 0 and hs['e2'] == 'wp' and hs['e4'] == '' and hs['cw'] == 0 and hs['cb'] == 180,
              (fired['n'], hs['over'], hs['endResult'], hs['endWinner'], hs['moves'], hs['e2'], hs['e4'], hs['cw'], hs['cb']))
        st_api.before = None
        for i in range(20):
            guest.wait_for_timeout(300)
            if guest.evaluate("() => over"): break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        same_final('A3 손님 폴링 뒤', hs, gs, 0)
        R.chk('A4 최종 판: 양쪽 백 0초 · 흑 180초 · e2 폰 · e4 빔 · 안내 문구 색별 구분',
              hs['cw'] == 0 and gs['cw'] == 0 and hs['cb'] == 180 and gs['cb'] == 180 and hs['e2'] == 'wp' and gs['e2'] == 'wp' and hs['e4'] == '' and gs['e4'] == ''
              and '내 시간이 먼저' in hs['endText'] and '상대 시간이 먼저' in gs['endText'],
              (hs['endText'], gs['endText']))
        R.chk('A5 친구 대전 전적 미기록', hs['counted'] is False and gs['counted'] is False and hs['wins'] is None and gs['losses'] is None, (hs['counted'], hs['wins'], gs['losses']))
        room = room_of(code)
        R.chk('A6 서버 방 확정 상태: over · timeout b · moves [] · clk {w 0, b 180, ply 0}',
              room['status'] == 'over' and room['result'] == {'kind': 'timeout', 'winner': 'b'} and room['moves'] == [] and room['clk']['w'] == 0 and room['clk']['b'] == 180 and room['clk']['ply'] == 0,
              (room.get('result'), room.get('moves'), room.get('clk')))
        host.screenshot(path=str(SHOTS / 'r42-01-api-A-host.png'))
        guest.screenshot(path=str(SHOTS / 'r42-01-api-A-guest.png'))

        # ---------- B. 재대국 → 흑(손님)의 e5 가 서버 수신 시각에 이미 만료 ----------
        host.evaluate("() => newGame()")
        for i in range(20):
            host.wait_for_timeout(300)
            if host.evaluate("() => NET.room && NET.room.status === 'playing' && !over && NET.movesApplied === 0") and \
               guest.evaluate("() => NET.room && NET.room.status === 'playing' && !over && NET.movesApplied === 0 && seat === 'w'"):
                break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        R.chk('B0 재대국: 선후공 교체(방장 흑·손님 백) · 0반수 · 양쪽 3분 · 진행 중',
              hs['seat'] == 'b' and gs['seat'] == 'w' and hs['moves'] == 0 and gs['moves'] == 0 and (not hs['over']) and (not gs['over']) and hs['timer'] == '3' and 170 <= hs['cw'] <= 180 and abs(hs['cw'] - gs['cw']) <= 0.3,
              (hs['seat'], gs['seat'], hs['cw'], gs['cw']))
        # 손님(백) e4 정상 수락
        guest.evaluate("() => { const lm = legalMoves(st).filter(m => m.from === 52 && m.to === 36); commitMove(lm[0]); }")
        guest.wait_for_timeout(700)
        for i in range(12):
            host.wait_for_timeout(250)
            if host.evaluate("() => NET.movesApplied === 1"): break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        R.chk('B1 재대국 판 백 e4 정상 반영: 양쪽 1반수 · 흑 차례', hs['moves'] == 1 and gs['moves'] == 1 and hs['turn'] == 'b' and gs['turn'] == 'b' and hs['e4'] == 'wp' and gs['e4'] == 'wp', (hs['moves'], gs['moves'], hs['turn']))
        room = room_of(code)
        wyes = room['clk']['w']
        force_clk(code, wyes, 5.0, 0, 1)
        for i in range(12):
            host.wait_for_timeout(250)
            if host.evaluate("() => __diag().clockB < 4.6") and guest.evaluate("() => __diag().clockB < 4.6"):
                break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        R.chk('B2 서버 스냅샷 반영: 양쪽 흑 잔여 4.6초 미만 · 아직 진행 중', (not hs['over']) and (not gs['over']) and 0 < hs['cb'] < 4.6 and 0 < gs['cb'] < 4.6, (hs['over'], gs['over'], hs['cb'], gs['cb']))
        fired2 = {'n': 0}

        def expire_on_move2(method, path):
            if method == 'POST' and path == 'api/room/move' and fired2['n'] == 0:
                fired2['n'] += 1
                if (appmod.load_room(code).get('status') or '') == 'playing':
                    force_clk(code, wyes, 0.2, 2500, 1)
        st_api.before = expire_on_move2
        guest.evaluate("() => { const lm = legalMoves(st).filter(m => m.from === 12 && m.to === 28); commitMove(lm[0]); }")
        guest.wait_for_timeout(700)
        gs = guest.evaluate(STATE)
        R.chk('B3 만료 뒤 도착한 흑 e5: 서버가 거절 → 손님 화면 되돌림(1반수 · e7 폰 · e5 빔 · 흑 0초 · 승자 백)',
              fired2['n'] == 1 and gs['over'] and gs['endResult'] == 'timeout' and gs['endWinner'] == 'w' and gs['moves'] == 1 and gs['movesApplied'] == 1 and gs['e7'] == 'bp' and gs['e5'] == '' and gs['cb'] == 0 and gs['e4'] == 'wp',
              (fired2['n'], gs['over'], gs['endResult'], gs['endWinner'], gs['moves'], gs['e7'], gs['e5'], gs['cb']))
        st_api.before = None
        for i in range(20):
            host.wait_for_timeout(300)
            if host.evaluate("() => over"): break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        same_final('B4 방장 폴링 뒤', hs, gs, 1)
        R.chk('B5 최종 판: 양쪽 흑 0초 · 백 스냅샷 잔여 · e4 만 · e7 검 폰 · 승자 백', hs['cb'] == 0 and gs['cb'] == 0 and hs['cw'] == gs['cw'] and wyes - 0.01 <= hs['cw'] <= wyes + 0.01 and hs['e4'] == 'wp' and gs['e4'] == 'wp' and hs['e7'] == 'bp' and hs['e5'] == '' and hs['endWinner'] == gs['endWinner'] == 'w',
              (hs['cw'], gs['cw'], hs['cb'], gs['cb'], hs['e5']))
        room = room_of(code)
        R.chk('B6 서버 방 확정: over · timeout w · moves [e2e4] · clk {b 0, ply 1}',
              room['status'] == 'over' and room['result'] == {'kind': 'timeout', 'winner': 'w'} and len(room['moves']) == 1 and room['clk']['b'] == 0 and room['clk']['ply'] == 1,
              (room.get('result'), room.get('moves'), room.get('clk')))
        host.screenshot(path=str(SHOTS / 'r42-01-api-B-host.png'))
        guest.screenshot(path=str(SHOTS / 'r42-01-api-B-guest.png'))

        # ---------- C. 화면 시계가 0이 돼도 클라이언트가 스스로 끝내지 않고 서버 확인을 기다린다 ----------
        host.evaluate("() => newGame()")
        for i in range(20):
            host.wait_for_timeout(300)
            if host.evaluate("() => NET.room && NET.room.status === 'playing' && !over && NET.movesApplied === 0 && seat === 'w'") and \
               guest.evaluate("() => NET.room && NET.room.status === 'playing' && !over && NET.movesApplied === 0"):
                break
        t_force = time.time()
        st_api.pretend_until = time.time() + 30   # 이 동안 GET 은 서버에 묻지 않고 '아직 playing' 인 저장 방을 그대로 준다
        force_clk(code, 0.6, 180, 0, 0)
        host.wait_for_timeout(1600)
        h = host.evaluate("() => ({cw: __diag().clockW, cb: __diag().clockB, over: over, msg: document.getElementById('endText').textContent, endOpen: !document.getElementById('endOvl').hidden})")
        g = guest.evaluate("() => ({cw: __diag().clockW, over: over})")
        gets_pretend = [c for c in st_api.calls if c['m'] == 'GET' and c['p'] == 'api/room/' + code and c['at'] >= t_force]
        R.chk('C1 화면 시계가 0이 돼도 클라이언트가 스스로 시간패를 확정하지 않음(서버가 아직 playing 이면 진행 중 유지 · 백 0초 표시)',
              h['over'] is False and g['over'] is False and h['cw'] <= 0.001 and h['endOpen'] is False and len(gets_pretend) >= 1,
              (h, g['over'], len(gets_pretend)))
        st_api.pretend_until = 0   # 이제 진짜 서버에 물으면 서버 시각 기준 만료돼 시간패 확정
        for i in range(24):
            guest.wait_for_timeout(250)
            if host.evaluate("() => over") and guest.evaluate("() => over"):
                break
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        R.chk('C2 서버 확정 뒤: 양쪽 over · timeout · 승자 흑 · 백 0초 · 0반수',
              hs['over'] and gs['over'] and hs['endResult'] == gs['endResult'] == 'timeout' and hs['endWinner'] == gs['endWinner'] == 'b' and hs['cw'] == 0 and gs['cw'] == 0 and hs['moves'] == 0 and gs['moves'] == 0,
              (hs['over'], hs['cw'], hs['endResult'], hs['endWinner'], gs['over'], gs['cw']))
        room = room_of(code)
        R.chk('C3 서버 방 확정: over · timeout b · clk {w 0, b 180, ply 0}',
              room['status'] == 'over' and room['result'] == {'kind': 'timeout', 'winner': 'b'} and room['clk']['w'] == 0 and room['clk']['b'] == 180 and room['clk']['ply'] == 0,
              (room.get('result'), room.get('clk')))
        same_final('C4 서버 확정 뒤', hs, gs, 0)

        # ---------- D. 손님 기기 시계 +45초 오차 → 응답의 서버 시각(now) 보정 ----------
        host.evaluate("() => newGame()")
        for i in range(20):
            host.wait_for_timeout(300)
            if host.evaluate("() => NET.room && NET.room.status === 'playing' && !over && NET.movesApplied === 0") and \
               guest.evaluate("() => NET.room && NET.room.status === 'playing' && !over && NET.movesApplied === 0"):
                break
        guest.evaluate("() => { window.__skew = 45000; }")
        host.wait_for_timeout(1900)   # 손님 폴링(1.5초) 한 번 지나면 서버 now 로 보정
        hs, gs = host.evaluate(STATE), guest.evaluate(STATE)
        R.chk('D1 손님 기기 시계 +45초 오차 보정: NET.clockOffset ≈ -45000 (±500) · 진행 중 유지',
              (not gs['over']) and -45500 <= gs['netOffset'] <= -44500, (gs['netOffset'], gs['over']))
        R.chk('D2 보정 뒤 손님 표시 시계가 방장과 1초 이내 일치(+45초 오차로 시간패가 나지 않음)',
              abs(hs['cw'] - gs['cw']) <= 0.6 and abs(hs['cb'] - gs['cb']) <= 0.6 and abs(hs['cw'] - gs['cw']) < 5,
              (hs['cw'], gs['cw'], hs['cb'], gs['cb'], hs['msg'], gs['msg']))
        guest.screenshot(path=str(SHOTS / 'r42-01-api-D-guest-skew.png'))

        R.chk('E1 페이지 오류 0', not eh and not eg, (eh[:1], eg[:1]))
        ctxh.close(); ctxg.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
