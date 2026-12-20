#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v44 R43-01 — 판 식별자(gid)로 이전 판의 늦은 수·종료 패킷이 새 판에 섞이지 않는다.

Codex v43 재검수(R43-01) 재현 조건(PeerJS 로컬 중계 스텁, 두 화면):
  A. 무착수 시간패 → 손님 종료 패킷만 보류 → 방장 새 게임 → 보류한 이전 판 종료 패킷 전달.
     v43: 방장 새 판이 0반수에서 즉시 시간패 종료, 손님의 e4 가 방장에 반영되지 않았다.
  B. 지난 판의 흑 e5 이동을 보류 → 그 사이 판 종료·방장 새 게임 → 보류한 흑 e5 전달.
     v43: 새 판 첫 수로 흑 e5 가 들어가 판이 잘못 종료됐다.
  C. 손님이 '새 게임'을 청한 재대국(rematchReq)도 새 gid 를 쓴다.
  D. 현재 판에서도 gid·차례(by)·반수(ply)가 맞지 않는 수/종료 패킷, 중복 수는 버린다.
"""
import sys, time, json
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v44-20261221')
from common import SHOTS, Res
import t_r42_01_timeout as T

R = Res('r43-01')
E = """() => { const d=__diag();
  return { over:over, moves:d.netMoves, applied:NET.movesApplied, turn:st.turn, seat:seat,
    gid:d.netGid, cw:+d.clockW.toFixed(3), cb:+d.clockB.toFixed(3),
    e4: st.b[36]?st.b[36].c+st.b[36].t:'', e5: st.b[28]?st.b[28].c+st.b[28].t:'',
    e7: st.b[12]?st.b[12].c+st.b[12].t:'', e2: st.b[52]?st.b[52].c+st.b[52].t:'',
    endResult: END?END.result:null, endWinner: END?END.winner:null,
    endOpen: !document.getElementById('endOvl').hidden, screen:screen,
    board: (function(){ var b=[]; for (var i=0;i<64;i++){ if(st.b[i]) b.push(i+':'+st.b[i].c+st.b[i].t); } return b.join(','); })() }; }"""


def st(pg):
    return pg.evaluate(E)


def release(P, tag_from, typ):
    """보류 중인 pending 메시지 중 sender·type 이 맞는 것을 지금 전달되게 푼다."""
    n = 0
    for i, (due, dst, m) in enumerate(P.pending):
        if m.get('t') == typ and ((tag_from == 'G' and dst == 'H') or (tag_from == 'H' and dst == 'G')):
            P.pending[i] = (time.time() - 1, dst, m)
            n += 1
    return n


def run_A(br):
    P = T.Pair(br)
    P.setup('3', 'me', 'none')
    gid1 = P.host.evaluate("() => NET.gid")
    R.chk('A0 연결: 양쪽이 같은 판 식별자(gid1) 공유', bool(gid1) and gid1 == P.guest.evaluate("() => NET.gid"), gid1)
    # 무착수 시간패 — 손님→방장 종료 패킷만 보류
    P.delay_fin['G'] = 9999
    P.set_remaining('cw', 0.6)
    P.pump(1.2)
    hs, gs = st(P.host), st(P.guest)
    R.chk('A1 무착수 시간패: 양쪽 종료(timeout · 흑 승) · 손님 종료 패킷은 보류 중',
          hs['over'] and gs['over'] and hs['endResult'] == 'timeout' and gs['endResult'] == 'timeout' and hs['endWinner'] == 'b' and gs['endWinner'] == 'b'
          and any(d == 'H' and m.get('t') == 'finish' for (_, d, m) in P.pending),
          (hs['over'], gs['over'], hs['endWinner'], gs['endWinner'], len(P.pending)))
    # 방장 새 게임
    P.host.evaluate("() => newGame()")
    P.pump(0.5)
    hr, gr = st(P.host), st(P.guest)
    gid2h, gid2g = hr['gid'], gr['gid']
    R.chk('A2 방장 새 게임: 양쪽 새 판 시작(방장 흑·손님 백) · 0반수 · over False · 새 gid2 공유',
          (not hr['over']) and (not gr['over']) and hr['moves'] == 0 and gr['moves'] == 0 and hr['seat'] == 'b' and gr['seat'] == 'w'
          and hr['turn'] == 'w' and gr['turn'] == 'w' and bool(gid2h) and gid2h == gid2g and gid2h != gid1 and not hr['endOpen'] and not gr['endOpen'],
          (hr['over'], gr['over'], hr['moves'], gr['moves'], hr['seat'], gr['seat'], gid1, gid2h, gid2g))
    # 보류했던 이전 판 손님 종료 패킷 전달
    nrel = release(P, 'G', 'finish')
    P.pump(0.5)
    hr, gr = st(P.host), st(P.guest)
    R.chk('A3 이전 판 종료 패킷 도착: 방장 새 판이 즉시 종료되지 않는다 (over False · 0반수 · 결과창 닫힘 · gid2 유지)',
          nrel >= 1 and (not hr['over']) and hr['moves'] == 0 and not hr['endOpen'] and (hr['gid'] == gid2h) and hr['turn'] == 'w',
          (nrel, hr['over'], hr['moves'], hr['endOpen'], hr['turn']))
    R.chk('A4 손님도 새 판 유지(over False · 0반수)', (not gr['over']) and gr['moves'] == 0, (gr['over'], gr['moves']))
    # 새 판에서 손님(백) e4 → 방장에 정상 반영
    P.play('e2e4')
    hr, gr = st(P.host), st(P.guest)
    R.chk('A5 새 판 정상 첫 수 e4: 양쪽 1반수 · e4 백 폰 · 흑(방장) 차례 · 대국 계속 · 보드 일치',
          hr['moves'] == 1 and gr['moves'] == 1 and hr['applied'] == 1 and gr['applied'] == 1 and hr['e4'] == 'wp' and gr['e4'] == 'wp'
          and hr['turn'] == 'b' and gr['turn'] == 'b' and (not hr['over']) and (not gr['over']) and hr['board'] == gr['board']
          and 170 <= hr['cw'] <= 180 and hr['cw'] == gr['cw'],
          (hr['moves'], gr['moves'], hr['e4'], hr['turn'], hr['over'], hr['cw'], gr['cw']))
    P.host.screenshot(path=str(SHOTS / 'r43-01-A-nextgame-host.png'))
    P.guest.screenshot(path=str(SHOTS / 'r43-01-A-nextgame-guest.png'))

    # D. 현재 판 검증: 중복 수·지난 gid 수·차례/반수 불일치 수는 적용 전에 버린다
    cur_board = hr['board']
    # D1 중복 수: 손님이 보낸 e4 메시지를 그대로 한 번 더 전달
    e4msg = None
    for x in P.log:
        m = x.get('m') or {}
        if x.get('from') == 'G' and m.get('t') == 'move' and m.get('gid') == gid2h and m.get('ply') == 0:
            e4msg = m
    P._deliver('H', dict(e4msg)) if e4msg else None
    P.pump(0.25)
    h2 = st(P.host)
    R.chk('D1 현재 판에서 중복된 수(같은 ply 0 e4 재전송)는 무시: 1반수 그대로 · 보드 불변',
          e4msg is not None and h2['moves'] == 1 and h2['applied'] == 1 and h2['board'] == cur_board and h2['turn'] == 'b',
          (e4msg is not None, h2['moves'], h2['applied'], h2['turn']))
    # D2 지난 gid 의 수(이전 판 흑 e5) 전달
    P._deliver('H', {'t': 'move', 'gid': gid1, 'by': 'b', 'from': 12, 'to': 28, 'promo': None, 'ply': 1, 'snap': None})
    P.pump(0.25)
    h3 = st(P.host)
    R.chk('D2 지난 gid 의 흑 e5 도착: 버림 — 방장 새 판 1반수·e5 빔·e7 흑 폰·보드 불변·계속',
          h3['moves'] == 1 and h3['e5'] == '' and h3['e7'] == 'bp' and h3['board'] == cur_board and h3['turn'] == 'b' and (not h3['over']),
          (h3['moves'], h3['e5'], h3['e7'], h3['over']))
    # D3 현재 gid 라도 차례(by) 불일치
    P._deliver('H', {'t': 'move', 'gid': gid2h, 'by': 'w', 'from': 12, 'to': 28, 'promo': None, 'ply': 1, 'snap': None})
    # D4 현재 gid 라도 반수(ply) 불일치
    P._deliver('H', {'t': 'move', 'gid': gid2h, 'by': 'b', 'from': 12, 'to': 28, 'promo': None, 'ply': 5, 'snap': None})
    P.pump(0.25)
    h4 = st(P.host)
    R.chk('D3·D4 현재 gid 여도 차례(by) 또는 반수(ply)가 맞지 않는 수는 버림: 1반수·보드 불변·계속',
          h4['moves'] == 1 and h4['board'] == cur_board and h4['turn'] == 'b' and (not h4['over']), (h4['moves'], h4['turn'], h4['over']))
    # D5 지난 gid 종료 패킷을 손님·방장에 각각 전달
    P._deliver('H', {'t': 'finish', 'gid': gid1, 'result': 'timeout', 'winner': 'b', 'ply': 0, 'moves': [], 'snap': None, 'tf': 1, 'host': False})
    P._deliver('G', {'t': 'finish', 'gid': gid1, 'result': 'timeout', 'winner': 'b', 'ply': 0, 'moves': [], 'snap': None, 'tf': 1, 'host': True})
    P.pump(0.25)
    h5, g5 = st(P.host), st(P.guest)
    R.chk('D5 지난 gid 종료 패킷은 양쪽 모두 무시: 계속 대국(over False · 1반수)',
          (not h5['over']) and (not g5['over']) and h5['moves'] == 1 and g5['moves'] == 1, (h5['over'], g5['over'], h5['moves'], g5['moves']))
    # D6 현재 gid·차례·반수가 맞는 정상 수 e5 는 적용
    P.play('e7e5')
    h6, g6 = st(P.host), st(P.guest)
    R.chk('D6 현재 gid·차례·반수가 맞는 정상 흑 e5 는 반영: 양쪽 2반수 · 보드 일치 · 계속',
          h6['moves'] == 2 and g6['moves'] == 2 and h6['e5'] == 'bp' and g6['e5'] == 'bp' and h6['board'] == g6['board'] and h6['turn'] == 'w' and (not h6['over']),
          (h6['moves'], g6['moves'], h6['e5'], h6['turn'], h6['over']))
    P.host.screenshot(path=str(SHOTS / 'r43-01-A-after-e5-host.png'))
    R.chk('A-error 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def run_B(br):
    """지난 판의 흑 e5 이동이 보류된 사이 판이 끝나고 방장이 새 게임을 시작 → 늦은 e5 가 새 판에 들어가지 않는다."""
    P = T.Pair(br)
    P.setup('3', 'me', 'none')
    gid1 = P.host.evaluate("() => NET.gid")
    P.play('e2e4')
    P.delay['G'] = 9999                       # 손님(흑) 이동 보류
    P.play_local('G', 'e7e5')                 # 손님 화면에만 e5
    g1 = st(P.guest)
    R.chk('B0 손님 화면엔 e5(2반수) · 방장은 아직 1반수(e4)', g1['moves'] == 2 and g1['e5'] == 'bp' and st(P.host)['moves'] == 1, (g1['moves'], st(P.host)['moves']))
    # 방장(백) 기권 → 판 종료(흑 승) · 손님도 확정 판(1반수 e4)으로 수렴
    P.host.evaluate("() => endGame('resign', true)")
    P.pump(0.5)
    h1, g1 = st(P.host), st(P.guest)
    R.chk('B1 방장 기권: 양쪽 종료(resign · 흑 승) · 확정 판 1반수(e4 만, e5 없음)',
          h1['over'] and g1['over'] and h1['endResult'] == 'resign' and g1['endResult'] == 'resign' and h1['endWinner'] == 'b' and g1['endWinner'] == 'b'
          and h1['moves'] == 1 and g1['moves'] == 1 and g1['e5'] == '' and g1['e7'] == 'bp',
          (h1['over'], g1['over'], h1['moves'], g1['moves'], g1['e5']))
    # 방장 새 게임
    P.host.evaluate("() => newGame()")
    P.pump(0.5)
    h2, g2 = st(P.host), st(P.guest)
    gid2 = h2['gid']
    R.chk('B2 방장 새 게임: 양쪽 새 판(방장 흑·손님 백) · 0반수 · 새 gid2',
          (not h2['over']) and (not g2['over']) and h2['moves'] == 0 and g2['moves'] == 0 and h2['seat'] == 'b' and g2['seat'] == 'w'
          and h2['turn'] == 'w' and bool(gid2) and gid2 == g2['gid'] and gid2 != gid1, (h2['gid'], g2['gid'], gid1, h2['seat'], g2['seat']))
    fresh = h2['board']
    # 보류했던 지난 판의 흑 e5 전달
    nrel = release(P, 'G', 'move')
    P.pump(0.5)
    h3, g3 = st(P.host), st(P.guest)
    R.chk('B3 지난 판의 흑 e5 도착: 새 판에 적용되지 않는다 (방장 0반수 · e7 흑 폰 · e5 빔 · over False · 보드 그대로)',
          nrel >= 1 and h3['moves'] == 0 and h3['applied'] == 0 and h3['e7'] == 'bp' and h3['e5'] == '' and h3['board'] == fresh and (not h3['over']) and h3['turn'] == 'w',
          (nrel, h3['moves'], h3['e7'], h3['e5'], h3['over'], h3['turn']))
    R.chk('B4 손님 새 판도 0반수 · 계속', g3['moves'] == 0 and (not g3['over']), (g3['moves'], g3['over']))
    # 새 판 정상 첫 수: 손님(백) e4 → 방장(흑) e5
    P.delay['G'] = 0.0
    P.play('e2e4')
    h4, g4 = st(P.host), st(P.guest)
    R.chk('B5 새 판 정상 첫 수 e4: 양쪽 1반수 · 보드 일치 · 계속', h4['moves'] == 1 and g4['moves'] == 1 and h4['e4'] == 'wp' and h4['e5'] == '' and h4['board'] == g4['board'] and (not h4['over']),
          (h4['moves'], g4['moves'], h4['e4'], h4['over']))
    P.play('e7e5')
    h5, g5 = st(P.host), st(P.guest)
    R.chk('B6 새 판 흑 e5 정상 반영: 양쪽 2반수 · e5 흑 폰 · 계속', h5['moves'] == 2 and g5['moves'] == 2 and h5['e5'] == 'bp' and g5['e5'] == 'bp' and h5['board'] == g5['board'] and (not h5['over']),
          (h5['moves'], g5['moves'], h5['e5'], h5['over']))
    P.host.screenshot(path=str(SHOTS / 'r43-01-B-newgame-host.png'))
    P.guest.screenshot(path=str(SHOTS / 'r43-01-B-newgame-guest.png'))
    R.chk('B-error 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def run_C(br):
    """손님이 '새 게임'을 청한 재대국(rematchReq)도 새 gid, 이전 gid 종료 패킷 무시."""
    P = T.Pair(br)
    P.setup('3', 'me', 'none')
    gid1 = P.host.evaluate("() => NET.gid")
    P.play('e2e4')
    P.host.evaluate("() => endGame('resign', true)")
    P.pump(0.4)
    # 종료 후 손님이 새 게임 요청
    P.guest.evaluate("() => newGame()")
    P.pump(0.6)
    h1, g1 = st(P.host), st(P.guest)
    gid2 = h1['gid']
    R.chk('C1 손님 새 게임 요청(rematchReq): 방장이 새 판 시작 · 방장 흑/손님 백 · 0반수 · 새 gid2 공유',
          (not h1['over']) and (not g1['over']) and h1['moves'] == 0 and g1['moves'] == 0 and h1['seat'] == 'b' and g1['seat'] == 'w'
          and bool(gid2) and gid2 == g1['gid'] and gid2 != gid1, (h1['gid'], g1['gid'], gid1, h1['seat'], g1['seat'], h1['over'], g1['over']))
    # 지난 gid 종료 패킷을 양쪽에 전달해도 무시
    P._deliver('H', {'t': 'finish', 'gid': gid1, 'result': 'resign', 'winner': 'b', 'ply': 1, 'moves': [[52, 36, None]], 'snap': None, 'tf': 1, 'host': False})
    P._deliver('G', {'t': 'finish', 'gid': gid1, 'result': 'resign', 'winner': 'b', 'ply': 1, 'moves': [[52, 36, None]], 'snap': None, 'tf': 1, 'host': True})
    P.pump(0.3)
    h2, g2 = st(P.host), st(P.guest)
    R.chk('C2 지난 gid 종료 패킷 무시: 양쪽 0반수 · 계속', (not h2['over']) and (not g2['over']) and h2['moves'] == 0 and g2['moves'] == 0, (h2['over'], g2['over'], h2['moves'], g2['moves']))
    P.play('e2e4')
    h3, g3 = st(P.host), st(P.guest)
    R.chk('C3 새 판 e4 정상 반영: 양쪽 1반수 · 계속', h3['moves'] == 1 and g3['moves'] == 1 and h3['e4'] == 'wp' and (not h3['over']) and (not g3['over']), (h3['moves'], g3['moves'], h3['over']))
    R.chk('C-error 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def main():
    T.serve(T.PORT)
    from playwright.sync_api import sync_playwright
    for fn in (run_A, run_B, run_C):
        with sync_playwright() as pw:
            br, args = T.launch(pw)
            print('launch args', args, fn.__name__)
            fn(br)
            br.close()
        time.sleep(1.0)
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
