#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v44 R43-04 — 시간패 후 '이 판 계속 보기' 복기 화면: 종료·복기 안내가 차례 안내보다 우선.

Codex v43 재검수(R43-04): 시간패 후 '이 판 계속 보기'에서 기물을 눌러 이동은 차단되지만
'내 차례예요 / 냥이를 눌러 이동하세요' 문구가 남았다.
기대(수정 후): 종료·복기 안내가 먼저 표시되고(차례 안내·'눌러 이동' 없음), 눌러도 이동하지 않는다.
"""
import sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import SHOTS, Res, tap_board
import t_r42_01_timeout as T

R = Res('r43-04')
E = """() => ({ over:over, moves:NET.movesApplied, sel:sel, selMoves:selMoves.length, turn:st.turn,
  e2: st.b[52]?st.b[52].c+st.b[52].t:'', e4: st.b[36]?st.b[36].c+st.b[36].t:'',
  endResult: END?END.result:null, endOpen: !document.getElementById('endOvl').hidden,
  hud1: document.getElementById('st1').textContent, hud2: document.getElementById('st2').textContent,
  hudCls: document.getElementById('hud').className,
  signed: !document.getElementById('signMe') || true })"""


def main():
    T.serve(T.PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = T.launch(pw)
        print('launch args', args)
        P = T.Pair(br)
        P.setup('3', 'me', 'none')
        P.set_remaining('cw', 0.6)
        P.pump(1.2)
        hs = P.host.evaluate(E); gs = P.guest.evaluate(E)
        R.chk('H0 무착수 시간패: 양쪽 종료(timeout · 흑 승)', hs['over'] and gs['over'] and hs['endResult'] == 'timeout' and gs['endResult'] == 'timeout', (hs['endResult'], gs['endResult']))
        R.chk('H1 결과창이 열려 있는 동안: 방장(백·진 쪽) HUD 는 종료·복기 안내',
              '시간 초과로 끝났어요' in hs['hud1'] and '복기 중이에요' in hs['hud2'], (hs['hud1'], hs['hud2']))
        # '이 판 계속 보기' → 결과창 닫기
        for pg in (P.host, P.guest):
            pg.evaluate("() => { const e=document.getElementById('endClose'); if (e) e.click(); }")
        P.pump(0.3)
        hs = P.host.evaluate(E); gs = P.guest.evaluate(E)
        R.chk('H2 이 판 계속 보기: 양쪽 결과창 닫힘 · 여전히 종료 상태',
              (not hs['endOpen']) and (not gs['endOpen']) and hs['over'] and gs['over'], (hs['endOpen'], gs['endOpen'], hs['over'], gs['over']))
        for tag, x in (('방장', hs), ('손님', gs)):
            R.chk('H3 %s HUD: 시간 초과 종료 안내 우선 · 차례 안내(내 차례예요/친구 차례/눌러 이동) 없음' % tag,
                  x['hud1'] == '시간 초과로 끝났어요' and x['hud2'] == '복기 중이에요 · 기물은 움직이지 않아요'
                  and '내 차례예요' not in x['hud1'] and '친구 차례' not in x['hud1'] and '냥이를 눌러' not in x['hud2'] and '눌러 이동' not in x['hud2'],
                  (x['hud1'], x['hud2']))
        # 기물을 눌러도 이동하지 않는다
        for tag, pg in (('방장', P.host), ('손님', P.guest)):
            tap_board(pg, 'e2'); tap_board(pg, 'e4')
            x = pg.evaluate(E)
            R.chk('H4 %s 복기 중 e2→e4 탭: 선택·이동 없음 · 보드 그대로(e2 폰) · 대국 계속 종료 상태 · 안내 유지' % tag,
                  x['sel'] == -1 and x['selMoves'] == 0 and x['moves'] == 0 and x['e2'] == 'wp' and x['e4'] == '' and x['over']
                  and x['hud1'] == '시간 초과로 끝났어요' and x['hud2'] == '복기 중이에요 · 기물은 움직이지 않아요',
                  (x['sel'], x['selMoves'], x['moves'], x['e2'], x['e4'], x['hud1'], x['hud2']))
        P.host.screenshot(path=str(SHOTS / 'r43-04-review-host.png'))
        P.guest.screenshot(path=str(SHOTS / 'r43-04-review-guest.png'))
        # 영어 전환에서도 종료·복기 안내
        P.host.evaluate("() => setLang('en')"); P.pump(0.3)
        he = P.host.evaluate(E)
        R.chk('H5 영어 전환: HUD "Time out — game over" / "Review mode · pieces cannot move now"',
              he['hud1'] == 'Time out — game over' and he['hud2'] == 'Review mode · pieces cannot move now', (he['hud1'], he['hud2']))
        P.host.evaluate("() => setLang('ko')"); P.pump(0.2)
        R.chk('H6 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
        P.close()
        br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
