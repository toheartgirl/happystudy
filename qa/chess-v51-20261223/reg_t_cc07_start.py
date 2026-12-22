#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v42 CC-07 — 대국 시작 전에 고른 '판 뒤집기' 방향이 newGame 에서도 유지되는지 (4조합 + 기본값).

각 조합을 새 프로필(저장소 비움)에서 실제 화면 터치로:
  대진 선택 → 2인 → 선공(내 선공/상대 선공) → 판 뒤집기(명시적으로 켜짐/꺼짐) → 대국 시작
  → 시작 전 선택 표시 · 실제 a1/h1 위치 · 설정 표시 · 저장 fl · 새로고침 뒤 이어두기까지 일치.
명시적으로 고르지 않은 기본값(내 선공=꺼짐, 상대 선공=켜짐)도 함께 확인한다.
"""
import json, sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, tap_board

PORT = 10145
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('cc07-start')

SNAP = """() => { const a1=document.querySelector('#board [data-i="56"]').getBoundingClientRect();
  const h1=document.querySelector('#board [data-i="63"]').getBoundingClientRect();
  let saved=null; try{ saved=JSON.parse(localStorage.getItem('catchess_state')||'null'); }catch(e){}
  return {screen:screen, flip:__diag().flip, flipPref:__diag().flipPref, myColor:__diag().myColor,
          a1x:+a1.x.toFixed(1), h1x:+h1.x.toFixed(1), setTxt:document.getElementById('setFlip').textContent,
          flipV:document.getElementById('flipV').textContent, savedFl: saved ? saved.fl : 'none',
          mode:mode, lsFlip: localStorage.getItem('catchess_flip') }; }"""


def combo(pw, br, first, want_flip, glow, label, prep_toggle=True):
    ctx, pg = new_ctx(br, NO_SW, 390, 844)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
    pg.evaluate("() => localStorage.clear()")
    pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(600)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(250)          # EN → KO (초기 EN)
    if pg.evaluate("() => lang") != 'ko':
        pg.click('#langBtnTitle'); pg.wait_for_timeout(250)
    pg.click('#titlePlay'); pg.wait_for_timeout(350)             # 타이틀 → 홈
    pg.click('#homePick'); pg.wait_for_timeout(350)              # 홈 → 대진 선택(설정)
    pg.click('.segbtn[data-mode="2p"]'); pg.wait_for_timeout(250)
    pg.click('#firsts .pill[data-first="%s"]' % first); pg.wait_for_timeout(200)

    # 판 뒤집기: 명시적 선택 조합은 원하는 상태까지 실제 버튼을 누른다.
    # 기본값 조합은 토글을 전혀 누르지 않는다.
    if prep_toggle:
        if pg.evaluate("() => flip") == want_flip:
            pg.click('#flipBtn'); pg.wait_for_timeout(180)
        clicks = 0
        while pg.evaluate("() => flip") != want_flip:
            pg.click('#flipBtn'); pg.wait_for_timeout(180)
            clicks += 1
            if clicks > 3:
                break
        R.chk('%s 명시적 선택 저장 catchess_flip=%s' % (label, '1' if want_flip else '0'),
              pg.evaluate("() => localStorage.getItem('catchess_flip')") == ('1' if want_flip else '0'),
              pg.evaluate("() => localStorage.getItem('catchess_flip')"))
    else:
        R.chk('%s 기본값: catchess_flip 저장 없음(명시적 선택 아님)' % label,
              pg.evaluate("() => localStorage.getItem('catchess_flip')") is None,
              pg.evaluate("() => localStorage.getItem('catchess_flip')"))

    pre_flip = want_flip if prep_toggle else False
    pre = pg.evaluate(SNAP)
    R.chk('%s 시작 전 표시: 판 뒤집기 %s · 선공 %s' % (label, '켜짐' if pre_flip else '꺼짐', '내 선공' if first == 'me' else '상대 선공'),
          pre['screen'] == 'setup' and pre['flip'] == pre_flip and pre['flipV'] == ('켜짐' if pre_flip else '꺼짐')
          and pre['flipPref'] == ((1 if want_flip else 0) if prep_toggle else None), pre)
    pg.click('#startBtn'); pg.wait_for_timeout(500)
    g0 = pg.evaluate(SNAP)
    mycol = 'w' if first == 'me' else 'b'
    start_flip = want_flip if prep_toggle else (mycol == 'b')
    R.chk('%s 시작: 내 색 %s · 판 방향 flip=%s' % (label, mycol, start_flip),
          g0['screen'] == 'game' and g0['myColor'] == mycol and g0['flip'] == start_flip, g0)
    R.chk('%s 시작: 실제 a1/h1 위치가 방향과 일치(flipped=%s)' % (label, start_flip),
          (g0['a1x'] > g0['h1x']) == start_flip and g0['a1x'] != g0['h1x'], (g0['a1x'], g0['h1x']))
    pg.click('#settingsBtn'); pg.wait_for_timeout(300)
    st = pg.evaluate(SNAP)
    R.chk('%s 설정 표시: "%s"' % (label, st['setTxt']),
          st['setTxt'] == ('판 뒤집기 · 켜짐' if start_flip else '판 뒤집기 · 꺼짐'), st['setTxt'])
    pg.click('#setClose'); pg.wait_for_timeout(200)
    pg.screenshot(path=str(SHOTS / ('cc07-start-%s.png' % glow)))
    R.chk('%s 저장 fl=%d' % (label, 1 if start_flip else 0), g0['savedFl'] == (1 if start_flip else 0), g0['savedFl'])

    # 이어두기 버튼이 뜨려면 한 수는 둬야 한다 — 선공(흰) e2–e4
    tap_board(pg, 'e2', wait=220); tap_board(pg, 'e4', wait=300)
    m1 = pg.evaluate("() => ({n:moveLog.length, turn:st.turn, flip:__diag().flip, fl:(JSON.parse(localStorage.getItem('catchess_state')||'null')||{}).fl})")
    R.chk('%s 착수 뒤에도 방향 유지(fl=%d)' % (label, 1 if start_flip else 0),
          m1['n'] == 1 and m1['turn'] == 'b' and m1['flip'] == start_flip and m1['fl'] == (1 if start_flip else 0), m1)

    # 새로고침 → 홈 → 이어서 두기: 같은 방향·같은 a1 위치·설정 표시 유지
    pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(650)
    pg.click('#titlePlay'); pg.wait_for_timeout(350)
    shown = pg.evaluate("() => !document.getElementById('homeResume').hidden")
    pg.click('#homeResume'); pg.wait_for_timeout(550)
    rs = pg.evaluate(SNAP)
    R.chk('%s 이어두기: 방향 유지 flip=%s · a1 x=%.1f · 설정 "%s"' % (label, start_flip, rs['a1x'], rs['setTxt']),
          shown and rs['screen'] == 'game' and rs['flip'] == start_flip and rs['a1x'] == g0['a1x'] and
          rs['setTxt'] == ('판 뒤집기 · 켜짐' if start_flip else '판 뒤집기 · 꺼짐'), rs)

    # 끝내고 '새 게임'으로 다시 시작해도 명시적 선택은 유지 / 기본값은 선후공 자동
    pg.evaluate("() => endGame('resign', true)"); pg.wait_for_timeout(400)
    pg.click('#endNew'); pg.wait_for_timeout(500)
    nxt = pg.evaluate(SNAP)
    if prep_toggle:
        R.chk('%s 새 게임에서도 명시적 선택 유지 flip=%s' % (label, want_flip),
              nxt['screen'] == 'game' and nxt['flip'] == want_flip and nxt['myColor'] == mycol, nxt)
    else:
        R.chk('%s 새 게임: 명시적 선택이 없으면 선후공 기본 방향 flip=%s' % (label, mycol == 'b'),
              nxt['screen'] == 'game' and nxt['flip'] == (mycol == 'b'), nxt)
    R.chk('%s 페이지 오류 0' % label, not errs, errs[:2])
    ctx.close()


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        # 4조합 — 명시적 선택
        combo(pw, br, 'me', True, 'me-on', '① 내 선공 + 켜짐(명시)')
        combo(pw, br, 'opp', False, 'opp-off', '② 상대 선공 + 꺼짐(명시)')
        combo(pw, br, 'me', False, 'me-off', '③ 내 선공 + 꺼짐(명시)')
        combo(pw, br, 'opp', True, 'opp-on', '④ 상대 선공 + 켜짐(명시)')
        # 기본값(토글 안 함)
        combo(pw, br, 'me', False, 'me-default', '⑤ 내 선공 + 기본', prep_toggle=False)
        combo(pw, br, 'opp', True, 'opp-default', '⑥ 상대 선공 + 기본', prep_toggle=False)
        br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
