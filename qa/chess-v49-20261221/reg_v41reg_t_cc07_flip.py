#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 CC-07 — 저장한 판 방향(fl)이 '이어서 두기'에서도 유지되는지.

한 화면 2인에서 선공 선택(아래쪽 선공/후공) × 판 방향 두 가지를 조합해
'수를 두고 → 설정에서 판 뒤집기 → 브라우저 뒤로가기 → 홈 → 새로고침 → 이어서 두기' 뒤
a1 칸의 실제 x 좌표·flip 값·설정 표시를 대조한다. (fl 이 없는 예전 저장본은 선후공 기본 방향)
"""
import json, sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq, tap_sel, tap_board

PORT = 10115
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('cc07')

SNAP = """() => { const a1=document.querySelector('#board [data-i="56"]').getBoundingClientRect();
  const h1=document.querySelector('#board [data-i="63"]').getBoundingClientRect();
  let saved=null; try{ saved=JSON.parse(localStorage.getItem('catchess_state')||'null'); }catch(e){}
  return {screen:screen, flip:__diag().flip, a1x:+a1.x.toFixed(1), h1x:+h1.x.toFixed(1),
          setTxt:document.getElementById('setFlip').textContent, moves:moveLog ? moveLog.length : 0,
          savedFl: saved ? saved.fl : 'none', flOn: saved ? ('fl' in saved) : false, mode:mode, myColor:__diag().myColor}; }"""


def flow(pw, br, first, toggle, label):
    ctx, pg = new_ctx(br, NO_SW, 390, 844)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
    pg.evaluate("() => { localStorage.clear(); localStorage.setItem('catchess_lang','ko'); setLang('ko'); }")
    pg.evaluate("(f) => { FIRST['2p'] = f; }", first)
    pg.evaluate("() => quickStart('2p')"); pg.wait_for_timeout(450)
    s0 = pg.evaluate(SNAP)
    R.chk('%s 시작: myColor=%s · flip=%s' % (label, 'w' if first == 'me' else 'b', 'true' if first == 'opp' else 'false'),
          s0['myColor'] == ('w' if first == 'me' else 'b') and s0['flip'] == (first == 'opp'), s0)
    # 수 한 수: 선공(백)이 e2–e4
    tap_board(pg, 'e2', wait=200)
    if s0['flip']:
        # 뒤집힌 판에서도 같은 칸(e2)은 좌표가 달라 터치 위치를 계산해 누른다
        pass
    tap_board(pg, 'e4', wait=300)
    m1 = pg.evaluate("() => ({n:moveLog.length, turn:st.turn})")
    R.chk('%s 수 두기(e2–e4) 성공' % label, m1['n'] == 1 and m1['turn'] == 'b', m1)
    # 설정 → 판 뒤집기 → 닫기(뒤로가기)
    pg.click('#settingsBtn'); pg.wait_for_timeout(250)
    pg.click('#setFlip'); pg.wait_for_timeout(250)
    pg.go_back(); pg.wait_for_timeout(400)
    s1 = pg.evaluate(SNAP)
    R.chk('%s 설정 닫기(뒤로가기) 뒤: 게임 화면 · flip=%s' % (label, not s0['flip']),
          s1['screen'] == 'game' and s1['flip'] == (not s0['flip']) and pg.evaluate("() => document.getElementById('setOvl').hidden"), s1)
    # 홈으로 (두 번째 뒤로가기)
    pg.go_back(); pg.wait_for_timeout(450)
    ok_home = pg.evaluate("() => screen")
    if ok_home != 'home':
        if pg.evaluate("() => !document.getElementById('leaveOvl').hidden"):
            pg.click('#leaveYes'); pg.wait_for_timeout(400)
    s2 = pg.evaluate(SNAP)
    R.chk('%s 홈 복귀' % label, s2['screen'] == 'home', s2['screen'])
    # 새로고침 → 이어서 두기
    pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(650)
    pg.click('#titlePlay'); pg.wait_for_timeout(300)
    shown = pg.evaluate("() => !document.getElementById('homeResume').hidden")
    R.chk('%s 홈에 이어서 두기 버튼 있음' % label, shown)
    pg.click('#homeResume'); pg.wait_for_timeout(500)
    s3 = pg.evaluate(SNAP)
    R.chk('%s 이어두기: flipped=%s 방향 유지 · a1 x=%.1f(h1 x=%.1f)' % (label, not s0['flip'], s3['a1x'], s3['h1x']),
          s3['screen'] == 'game' and s3['flip'] == (not s0['flip']) and s3['a1x'] == (s1['a1x']) and s3['a1x'] != s0['a1x'], (s0['a1x'], s1['a1x'], s3['a1x'], s3['flip']))
    R.chk('%s 이어두기: 수순 유지 · 설정 표시 일치' % label,
          s3['moves'] == 1 and s3['setTxt'] == s1['setTxt'] and s3['savedFl'] == (1 if (not s0['flip']) else 0), (s3['moves'], s3['setTxt'], s3['savedFl']))
    # 설정을 다시 열어 표시 확인
    pg.click('#settingsBtn'); pg.wait_for_timeout(250)
    v = pg.evaluate("() => ({flip:__diag().flip, v:document.getElementById('flipV').textContent})")
    pg.click('#setClose'); pg.wait_for_timeout(200)
    R.chk('%s 설정을 다시 열어도 방향 표시 일치' % label, v['flip'] == (not s0['flip']) and v['v'] == ('켜짐' if (not s0['flip']) else '꺼짐'), v)
    pg.screenshot(path=str(SHOTS / ('cc07-%s-resumed.png' % label)))
    R.chk('%s 페이지 오류 0' % label, not errs, errs[:2])
    ctx.close()


def legacy_no_fl(pw, br):
    """fl 값이 없는 이전 저장본은 선후공 기본 방향(myColor=b → 뒤집힘, w → 원래 방향)."""
    for first, want in (('opp', True), ('me', False)):
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        pg.evaluate("() => { localStorage.clear(); localStorage.setItem('catchess_lang','ko'); setLang('ko'); }")
        pg.evaluate("(f) => { FIRST['2p'] = f; }", first)
        pg.evaluate("() => quickStart('2p')"); pg.wait_for_timeout(400)
        tap_board(pg, 'e2', wait=200); tap_board(pg, 'e4', wait=300)
        pg.evaluate("() => goHome()"); pg.wait_for_timeout(400)
        # fl 항목을 지워 예전 저장본으로 만든다
        has = pg.evaluate("() => { const s=JSON.parse(localStorage.getItem('catchess_state')); delete s.fl; localStorage.setItem('catchess_state', JSON.stringify(s)); return true; }")
        pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.click('#homeResume'); pg.wait_for_timeout(500)
        s = pg.evaluate(SNAP)
        R.chk('fl 없는 예전 저장본(myColor=%s): 선후공 기본 방향 flip=%s' % ('b' if first == 'opp' else 'w', want), has and s['flip'] == want and s['screen'] == 'game', s)
        ctx.close()


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        flow(pw, br, 'me', True, '아래쪽선공→뒤집음')
        flow(pw, br, 'opp', True, '후공→원래방향')
        legacy_no_fl(pw, br)
        br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
