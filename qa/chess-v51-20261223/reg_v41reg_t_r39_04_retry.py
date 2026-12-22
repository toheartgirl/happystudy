#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 R39-04 — 배움 교실 2수 메이트에서 첫 수 직후 '다시'/뒤로가기를 눌렀을 때
이전 judge 의 지연 응수 타이머(620ms)가 새 판을 움직이지 않는지."""
import sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq, tap_sel

PORT = 10114
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r39-04')

BOARD_JS = """() => [...document.querySelectorAll('#acadBoard .sq')].map(s => {
  const pc = s.querySelector('.pc'); if (!pc || pc.style.display === 'none') return null;
  return (pc.classList.contains('b') ? 'b' : 'w') + pc.getAttribute('data-t'); })"""

STATE_JS = """() => { const s=__ccAcad.state(); const box=document.getElementById('acadMsg');
  return {s:s, msg:box ? box.textContent : '', nextDisabled:document.getElementById('acadNextBtn').disabled,
          solvedList:Object.keys(JSON.parse(localStorage.getItem('catchess_academy_v1')||'{}'))}; }"""


def tap_acad(pg, sqn, wait=80):
    i = sq(sqn)
    b = pg.eval_on_selector('#acadBoard [data-i="%d"]' % i,
                            "e => { const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    pg.touchscreen.tap(b['x'], b['y']); pg.wait_for_timeout(wait)


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        pg.evaluate("() => { setLang('ko'); localStorage.removeItem('catchess_academy_v1'); __ccAcad.open(); }"); pg.wait_for_timeout(400)

        # 기준: P512 초기 국면
        pg.evaluate("() => __ccAcad.startPuzzle(4, 11)"); pg.wait_for_timeout(350)
        init_board = pg.evaluate(BOARD_JS)
        init_state = pg.evaluate(STATE_JS)
        R.chk('P512 초기: phase ask · 백 차례 · 초기 안내', init_state['s']['phase'] == 'ask' and init_state['s']['turn'] == 'w' and '가장 좋은 수' in init_state['msg'], init_state['s'])
        pg.screenshot(path=str(SHOTS / 'r3904-initial.png'))

        # 1) 수 둔 뒤 60~600ms 안에 '다시' → 1.2초 기다려도 초기 국면 그대로
        for gap, delay in ((120, 60), (110, 137), (110, 300), (110, 500), (110, 590)):
            pg.evaluate("() => __ccAcad.startPuzzle(4, 11)"); pg.wait_for_timeout(300)
            tap_acad(pg, 'd2', wait=gap); tap_acad(pg, 'd8', wait=delay)
            mid = pg.evaluate(STATE_JS)
            # '다시' 터치
            tap_sel(pg, '#acadRetryBtn', wait=40)
            pg.wait_for_timeout(1250)
            st = pg.evaluate(STATE_JS)
            bd = pg.evaluate(BOARD_JS)
            R.chk('다시(간격 %dms+%dms): 지연 응수 무시 — 초기 국면·안내·phase ask' % (gap, delay),
                  bd == init_board and st['s']['phase'] == 'ask' and st['s']['turn'] == 'w' and st['msg'] == init_state['msg'] and st['nextDisabled'] and not st['solvedList'],
                  (st['s'], st['msg'][:60], [i for i, v in enumerate(bd) if v != init_board[i]][:6]))
            if gap == 110 and delay == 137:
                pg.screenshot(path=str(SHOTS / 'r3904-after-retry.png'))

        # 2) '다시' 직전 상태가 reply(응수 대기)였던 경우
        pg.evaluate("() => __ccAcad.startPuzzle(4, 11)"); pg.wait_for_timeout(300)
        tap_acad(pg, 'd2', wait=110); tap_acad(pg, 'd8', wait=60)
        one = pg.evaluate(STATE_JS)
        R.chk('첫 수 직후 phase=reply (지연 응수 예약됨)', one['s']['phase'] == 'reply', one['s'])
        tap_sel(pg, '#acadRetryBtn', wait=40)
        pg.wait_for_timeout(1100)
        st = pg.evaluate(STATE_JS); bd = pg.evaluate(BOARD_JS)
        R.chk("phase='reply' 중 '다시' → 예약 취소 · 1.1초 뒤에도 초기 국면", bd == init_board and st['s']['phase'] == 'ask' and st['msg'] == init_state['msg'], (st['s'], st['msg'][:50]))

        # 3) 첫 수 직후 '목록으로'(뒤로가기) → 1.2초 뒤 재진입해도 초기 국면
        pg.evaluate("() => __ccAcad.startPuzzle(4, 11)"); pg.wait_for_timeout(300)
        tap_acad(pg, 'd2', wait=110); tap_acad(pg, 'd8', wait=90)
        tap_sel(pg, '#acadPlayBack', wait=60)
        pg.wait_for_timeout(1200)
        v_after = pg.evaluate("() => __ccAcad.state().view")
        R.chk('첫 수 직후 목록으로 이동 → view=cat 유지', v_after == 'cat', v_after)
        pg.evaluate("() => __ccAcad.startPuzzle(4, 11)"); pg.wait_for_timeout(300)
        st = pg.evaluate(STATE_JS); bd = pg.evaluate(BOARD_JS)
        R.chk('목록을 거쳐 다시 들어가면 초기 국면·안내', bd == init_board and st['s']['phase'] == 'ask' and st['msg'] == init_state['msg'], (st['s'], st['msg'][:50]))

        # 4) 다른 퍼즐(P507 Ra8+) · 수를 둔 뒤 아주 빨리 다시(같은 타이머 규칙)
        pg.evaluate("() => __ccAcad.startPuzzle(4, 6)"); pg.wait_for_timeout(300)
        p507_init = pg.evaluate(BOARD_JS)
        tap_acad(pg, 'a1', wait=110); tap_acad(pg, 'a8', wait=100)
        tap_sel(pg, '#acadRetryBtn', wait=40)
        pg.wait_for_timeout(1150)
        st = pg.evaluate(STATE_JS); bd = pg.evaluate(BOARD_JS)
        R.chk('P507 Ra8+ 직후 다시 → 흑 응수 없이 초기 국면 (기물 재배치 정확)',
              bd == p507_init and st['s']['item'] == 'P507' and st['s']['phase'] == 'ask', (st['s'], st['msg'][:50]))

        # 5) 레슨 자동 넘김 취소도 여전히 동작(회귀): 정답 뒤 곧바로 다른 문제로 가면 안 넘어감
        pg.evaluate("() => __ccAcad.startLesson(0)"); pg.wait_for_timeout(300)
        tap_acad(pg, 'e2', wait=100); tap_acad(pg, 'e4', wait=120)
        done = pg.evaluate(STATE_JS)
        R.chk('레슨 L01 정답 처리', done['s']['phase'] == 'done', done['s'])
        tap_sel(pg, '#acadPlayBack', wait=60)
        pg.wait_for_timeout(1700)
        st = pg.evaluate(STATE_JS)
        R.chk('레슨 정답 뒤 곧바로 나가도 자동 넘김 없음', st['s']['view'] == 'hub', st['s'])

        # 6) 정상 흐름: 다시 누르지 않으면 620ms 뒤 응수가 나오고 메이트로 마무리
        pg.evaluate("() => __ccAcad.startPuzzle(4, 11)"); pg.wait_for_timeout(300)
        tap_acad(pg, 'd2', wait=110); tap_acad(pg, 'd8', wait=900)
        st = pg.evaluate(STATE_JS)
        R.chk('정상 흐름: 620ms 뒤 흑 응수(Nxd8) · phase=mate', st['s']['phase'] == 'mate' and '메이트로 끝내요' in st['msg'], (st['s'], st['msg'][:60]))
        tap_acad(pg, 'd1', wait=110); tap_acad(pg, 'd8', wait=350)
        st = pg.evaluate(STATE_JS)
        R.chk('정상 흐름: Rxd8# 로 정답', st['s']['phase'] == 'done' and 'Rxd8#로 끝이에요' in st['msg'], (st['s'], st['msg'][:120]))
        pg.screenshot(path=str(SHOTS / 'r3904-normal-done.png'))

        R.chk('R39-04 페이지 오류 0', not errs, errs[:2])
        ctx.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
