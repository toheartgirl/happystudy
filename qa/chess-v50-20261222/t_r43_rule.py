#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v44 판정 원칙 검증 — 만료 뒤 도착한 수 vs 더 이른 종료 시각(tf).

판정 원칙(코드 netBuildFinish·netReceiveFinish 주석과 동일):
  1) 만료(시간패)가 확정된 뒤 도착한 수는 보드에 적용하지 않는다(판을 계속하는 수).
  2) 이미 끝난 판에 다른 종료 패킷이 도착하면 확정 시각 tf(방장 기준 시계)가 더 이른 쪽이 최종 판이다(같으면 방장).
  3) 따라서 만료 뒤 도착한 수가 '판을 끝내는 수'(체크메이트)이고 그 종료 패킷의 tf 가 만료 확정 시각보다
     이르면(수 자체가 만료 전에 둔 것) 그 더 이른 종료가 채택된다.

재현(Codex v43 matelate 기록 조건):
  f3 e5 g4 뒤 흑(손님) 잔여 약 1.2초 — 흑이 Qh4# 를 두고 착수·종료 패킷을 4초 보류.
  → 방장(백)이 흑 시간패를 먼저 확정(시간승). 4초 뒤 도착한 Qh4# 종료 패킷의 tf 가 더 이르므로
     양쪽 모두 흑 승(메이트)·4반수·퀸 h4 로 수렴해야 한다.
"""
import sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import SHOTS, Res
import t_r42_01_timeout as T

R = Res('r43-rule')
E = """() => { const d=__diag();
  return { over:over, moves:d.netMoves, turn:st.turn, gid:d.netGid,
    cw:+d.clockW.toFixed(3), cb:+d.clockB.toFixed(3),
    h4: st.b[39]?st.b[39].c+st.b[39].t:'', d8: st.b[3]?st.b[3].c+st.b[3].t:'',
    board:(function(){ var b=[]; for (var i=0;i<64;i++){ if(st.b[i]) b.push(i+':'+st.b[i].c+st.b[i].t); } return b.join(','); })(),
    endResult: END?END.result:null, endWinner: END?END.winner:null,
    endOpen: !document.getElementById('endOvl').hidden }; }"""


def main():
    T.serve(T.PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = T.launch(pw)
        print('launch args', args)
        P = T.Pair(br)
        P.setup('3', 'me', 'none')
        P.play('f2f3'); P.play('e7e5'); P.play('g2g4')
        # 흑(손님) 잔여 약 1.2초로 옮긴다
        P.set_remaining('cb', 1.25); P.pump(0.25)
        g0 = P.guest.evaluate(E); h0 = P.host.evaluate(E)
        R.chk('M0 3반수 뒤 흑 잔여 약 1.0~1.3초 · 양쪽 흑 차례', g0['moves'] == 3 and h0['moves'] == 3 and h0['turn'] == 'b' and 0.7 <= h0['cb'] <= 1.4,
              (h0['cb'], g0['cb'], h0['turn']))
        P.delay['G'] = 4.2
        P.delay_fin['G'] = 4.2
        t_mate = time.time()
        P.play_local('G', 'd8h4')        # 손님: 메이트를 두고 패킷은 4.2초 보류
        gm = P.guest.evaluate(E)
        R.chk('M1 손님 화면: Qh4# 메이트 즉시 인식(4반수 · 퀸 h4 · mate · 흑 승)',
              gm['over'] and gm['moves'] == 4 and gm['h4'] == 'bq' and gm['endResult'] == 'mate' and gm['endWinner'] == 'b',
              (gm['over'], gm['moves'], gm['h4'], gm['endResult'], gm['endWinner']))
        # 약 1.2초 뒤 방장: 흑 시간패 확정(메이트 패킷은 아직 도착 전)
        P.pump(1.7)
        hm = P.host.evaluate(E); gg = P.guest.evaluate(E)
        R.chk('M2 방장이 먼저 흑 시간패를 확정: 방장 over · timeout · 승자 백 · 3반수 (아직 메이트 패킷 도착 전)',
              hm['over'] and hm['endResult'] == 'timeout' and hm['endWinner'] == 'w' and hm['moves'] == 3 and hm['h4'] == '',
              (hm['over'], hm['endResult'], hm['endWinner'], hm['moves'], hm['h4']))
        R.chk('M3 손님은 여전히 메이트(흑 승) — 방장의 늦은 tf 시간패 패킷을 채택하지 않는다(더 이른 tf 우선)',
              gg['over'] and gg['endResult'] == 'mate' and gg['endWinner'] == 'b' and gg['moves'] == 4, (gg['endResult'], gg['endWinner'], gg['moves']))
        # 4.2초 뒤 보류했던 Qh4# 착수·종료 패킷이 방장에 도착
        P.pump(max(0.2, 4.5 - (time.time() - t_mate)))
        he = P.host.evaluate(E); ge = P.guest.evaluate(E)
        R.chk('M4 더 이른 tf 의 메이트 종료 패킷 채택: 방장도 흑 승(메이트) · 4반수 · 퀸 h4 · d8 빔',
              he['over'] and he['endResult'] == 'mate' and he['endWinner'] == 'b' and he['moves'] == 4 and he['h4'] == 'bq' and he['d8'] == '',
              (he['over'], he['endResult'], he['endWinner'], he['moves'], he['h4'], he['d8']))
        R.chk('M5 양쪽 최종 판 완전 일치(보드·결과·승자·반수·퀸 h4) · 잔여 시간 Δ≤0.001',
              he['board'] == ge['board'] and he['endResult'] == ge['endResult'] == 'mate' and he['endWinner'] == ge['endWinner'] == 'b'
              and he['moves'] == ge['moves'] == 4 and abs(he['cw'] - ge['cw']) <= 0.001 and abs(he['cb'] - ge['cb']) <= 0.001,
              (he['cw'], ge['cw'], he['cb'], ge['cb']))
        # 보낸 쪽(손님)이 늦은 시간패 패킷을 받아 흔들리지 않았는지 한 번 더
        R.chk('M6 손님 최종 판: 메이트 흑 승 · 4반수 그대로', ge['endResult'] == 'mate' and ge['endWinner'] == 'b' and ge['moves'] == 4, (ge['endResult'], ge['endWinner']))
        P.host.screenshot(path=str(SHOTS / 'r43-rule-matelate-host.png'))
        P.guest.screenshot(path=str(SHOTS / 'r43-rule-matelate-guest.png'))
        R.chk('M7 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
        P.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
