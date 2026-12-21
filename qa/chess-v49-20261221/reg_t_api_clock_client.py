#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v42 R41-01 — 피클 미니앱(api) 경로에서도 서버 스냅샷(room.clk)으로 양쪽 시계가 맞춰지는지.

실제 app.py 규칙(방 만들기 timer 3 → 참가 시 clk {180,180,t0} → 착수마다 clk {w,b,t0,ply})을
그대로 흉내 낸 api 목 서버를 두고, 두 화면이 api 전송으로 대전한다.
"""
import json, sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res

PORT = 10149
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('api-clock-client')

SNAP = """() => { const d=__diag(); return {screen:screen, timer:d.timer, cw:+d.clockW.toFixed(3), cb:+d.clockB.toFixed(3),
  netTimer:NET.clock?NET.clock.tm:null, snap:d.netSnap, moves:NET.movesApplied, turn:st.turn, seat:NET.seat, over:over,
  meT:document.getElementById('clkMe').textContent, opT:document.getElementById('clkOpp').textContent }; }"""


def api_route(state):
    def handler(route):
        req = route.request
        path = req.url.split('/cat-chess/')[-1].split('?')[0]
        try:
            body = json.loads(req.post_data) if req.post_data else {}
        except Exception:
            body = {}
        state['calls'].append((req.method, path, body))
        room = state['room']
        who = (req.headers or {}).get('x-user', '') or ''

        def side_for(w):
            hs = room.get('hostSide', 'w')
            if w == 'host':
                return hs
            if w == 'guest':
                return 'b' if hs == 'w' else 'w'
            return hs

        def pub(w):
            r = dict(room)
            r['side'] = side_for(w)
            return r

        def send(obj, status=200):
            route.fulfill(status=status, content_type='application/json', body=json.dumps(obj))

        def start_clock(timer):
            tm = timer if timer in ('none', '3', '5', '10') else 'none'
            sec = 0 if tm == 'none' else int(tm) * 60
            now = int(time.time() * 1000)
            room['timer'] = tm
            room['t0'] = now
            room['clk'] = {'tm': tm, 'w': sec, 'b': sec, 't0': now, 'ply': 0}

        def advance(mover):
            clk = room.get('clk')
            if not clk or clk.get('tm') == 'none':
                return
            now = int(time.time() * 1000)
            el = max(0.0, (now - clk['t0']) / 1000.0)
            w, b = clk['w'], clk['b']
            if mover == 'w':
                w = max(0.0, w - el)
            else:
                b = max(0.0, b - el)
            room['clk'] = {'tm': clk['tm'], 'w': round(w, 3), 'b': round(b, 3), 't0': now, 'ply': len(room['moves'])}

        if path == 'api/ping':
            return send({'ok': True, 'rooms': True})
        if path == 'api/room/create':
            room['status'] = 'waiting'
            room['moves'] = []
            room['result'] = None
            room['hostSide'] = body.get('hostSide', 'w')
            room['timer'] = body.get('timer', 'none')
            room['t0'] = None
            room['clk'] = None
            return send({'ok': True, 'code': room['code'], 'side': side_for(who), 'room': pub(who)})
        if path == 'api/room/join':
            if room['code'] == str(body.get('code')) and room['status'] == 'waiting':
                room['status'] = 'playing'
                start_clock(room.get('timer'))
                return send({'ok': True, 'side': side_for(who), 'room': pub(who)})
            return send({'ok': False, 'error': 'not_found'}, 404)
        if path == 'api/room/move':
            turn = 'w' if len(room['moves']) % 2 == 0 else 'b'
            room['moves'].append({'f': body.get('from'), 't': body.get('to'), 'p': body.get('promo')})
            advance(turn)
            return send({'ok': True, 'room': pub(who)})
        if path == 'api/room/finish':
            room['status'] = 'over'
            room['result'] = {'kind': body.get('result'), 'winner': body.get('winner')}
            return send({'ok': True, 'room': pub(who)})
        if path == 'api/room/rematch':
            room['hostSide'] = 'b' if room['hostSide'] == 'w' else 'w'
            room['moves'] = []
            room['result'] = None
            room['status'] = 'playing'
            room['timer'] = body.get('timer', room.get('timer', 'none'))
            room['t0'] = int(time.time() * 1000)
            start_clock(room['timer'])
            return send({'ok': True, 'side': side_for(who), 'room': pub(who)})
        if path.startswith('api/room/'):
            return send({'ok': True, 'room': pub(who)})
        return send({'ok': False}, 404)
    return handler


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        state = {'calls': [], 'room': {'code': '4821', 'status': 'waiting', 'moves': [], 'result': None,
                                       'timer': 'none', 't0': None, 'clk': None, 'hostSide': 'w',
                                       'breeds': {'w': 'dust', 'b': 'calico'}}}

        def mk(who):
            ctx, pg = new_ctx(br, "window.__PICKLE_MINIAPP__=true;" + NO_SW, 390, 844,
                              routes=[('**/cat-chess/api/**', api_route(state))])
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
        guest.evaluate("() => openSetupFor('friend')"); guest.wait_for_timeout(300)
        guest.fill('#netCode', '4821'); guest.click('#netJoin'); guest.wait_for_timeout(500)
        for i in range(25):
            host.wait_for_timeout(300)
            if host.evaluate("() => NET.room && NET.room.status === 'playing' && NET.clock && NET.clock.tm === '3'"):
                break
        hs, gs = host.evaluate(SNAP), guest.evaluate(SNAP)
        R.chk('F1 api 시작: 양쪽 3분 · 170~180초 · 같은 차례', hs['screen'] == 'game' and gs['screen'] == 'game' and hs['timer'] == '3' and gs['timer'] == '3' and 170 <= hs['cw'] <= 180 and 170 <= gs['cw'] <= 180 and hs['turn'] == gs['turn'] == 'w', (hs['cw'], gs['cw']))
        R.chk('F2 api 시작 직후 차이 1초 이내', abs(hs['cw'] - gs['cw']) <= 1.0 and abs(hs['cb'] - gs['cb']) <= 1.0, (hs['cw'], gs['cw']))

        # 방장(백) e2e4 → 서버 clk 응답 · 손님은 폴링으로 받아 적용
        host.evaluate("() => { const lm=legalMoves(st).filter(m=>m.from===52&&m.to===36); commitMove(lm[0]); }")
        host.wait_for_timeout(700)
        mvcall = [c for c in state['calls'] if c[1] == 'api/room/move']
        R.chk('F3 착수: 서버가 새 스냅샷(clk ply 1) 확정', len(mvcall) == 1 and state['room']['clk'] and state['room']['clk']['ply'] == 1 and state['room']['clk']['tm'] == '3', state['room'].get('clk'))
        h1 = host.evaluate(SNAP)
        R.chk('F4 방장 화면: 응답 clk 적용(ply 1 · snap.ply 1 · 검은 차례)', h1['moves'] == 1 and h1['turn'] == 'b' and h1['snap'] and h1['snap']['ply'] == 1, h1)
        for i in range(20):
            guest.wait_for_timeout(300)
            if guest.evaluate("() => NET.movesApplied === 1 && __diag().netSnap && __diag().netSnap.ply === 1"):
                break
        g1 = guest.evaluate(SNAP); h1 = host.evaluate(SNAP)
        R.chk('F5 손님: 폴링으로 착수+스냅샷 적용 · 양쪽 시계 차이 1초 이내',
              g1['moves'] == 1 and g1['turn'] == 'b' and g1['snap'] and g1['snap']['ply'] == 1 and abs(h1['cw'] - g1['cw']) <= 1.0 and abs(h1['cb'] - g1['cb']) <= 1.0,
              (h1['cw'], g1['cw'], h1['cb'], g1['cb']))
        R.chk('F6 검은 시계가 흐름(180 아래) · 흰 시계는 멈춤', h1['cb'] < 180 and g1['cb'] < 180 and abs(h1['cw'] - g1['cw']) <= 1.0, (h1['cb'], g1['cb'], h1['cw'], g1['cw']))
        cw_before, cb_before = h1['cw'], h1['cb']
        time.sleep(2.2)
        h2 = host.evaluate(SNAP); g2 = guest.evaluate(SNAP)
        R.chk('F7 2.2초 뒤에도 양쪽 차이 1초 이내 · 검은 시계만 2초 가까이 감소',
              abs(h2['cw'] - g2['cw']) <= 1.0 and abs(h2['cb'] - g2['cb']) <= 1.0 and (cb_before - h2['cb']) > 1.8 and abs(h2['cw'] - cw_before) < 0.5,
              (h2['cw'], g2['cw'], h2['cb'], g2['cb']))
        R.chk('F8 api 흐름 페이지 오류 0', not eh and not eg, (eh[:1], eg[:1]))
        host.screenshot(path=str(SHOTS / 'r41-01-api-host.png'))
        guest.screenshot(path=str(SHOTS / 'r41-01-api-guest.png'))
        ctxh.close(); ctxg.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
