#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 라이브 — 이슈 #4 재검수 해설 5건 + 추가 2건이 실제 배포본 화면에 반영됐는지 확인."""
import sys, re, json, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, launch, new_ctx, Res, sq

BASE = 'https://toheartgirl.github.io/happystudy/cat-chess/index.html'
R = Res('live-fixes-v51')
SHOTS.mkdir(parents=True, exist_ok=True)


def tap(pg, s, wait=130):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def mst(pg):
    return pg.evaluate("() => __ccAcad.state().master")


def msg(pg):
    return pg.inner_text('#acadMsg')


def next_to_pending(pg, limit=45):
    for _ in range(limit):
        s = mst(pg)
        if s['pending'] or s['atEnd']:
            return s
        pg.click('#acadNextBtn'); pg.wait_for_timeout(60)
    return mst(pg)


def step_next(pg, n):
    for _ in range(n):
        pg.click('#acadNextBtn'); pg.wait_for_timeout(70)


def open_master(pg, mid):
    if pg.is_visible('#acadPlayView'):
        pg.click('#acadPlayBack'); pg.wait_for_timeout(220)
    pg.click('#acadListView .row[data-master="%s"]' % mid); pg.wait_for_timeout(320)


INIT = "try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}"

with __import__('playwright.sync_api', fromlist=['sync_playwright']).sync_playwright() as pw:
    br, _ = launch(pw)
    ctx, pg = new_ctx(br, INIT, 390, 844)
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(150)
    R.chk('LV0 라이브 ver v51 · 🧪 0', pg.evaluate("() => __ccAcad.ver") == 'v51' and pg.evaluate("() => document.documentElement.outerHTML.indexOf('🧪') < 0"),
          pg.evaluate("() => __ccAcad.ver"))
    pg.click('#titlePlay'); pg.wait_for_timeout(280); pg.click('#homeAcademy'); pg.wait_for_timeout(350)
    pg.click('#acadMaster'); pg.wait_for_timeout(300)

    open_master(pg, 'M01')
    step_next(pg, 4); m = msg(pg)
    R.chk('LV1 오페라 4/33: f8 비숍 막힘 · c8 길 열림 3...Bg4', 'f8 비숍의 길을 막아요' in m and 'c8 비숍의 길은 열려' in m and '3...Bg4' in m, m[:120])
    pg.screenshot(path=str(SHOTS / 'live-01-v51-opera-04.png'))
    step_next(pg, 8); m = msg(pg)
    R.chk('LV2 오페라 12/33: f3 퀸 경로 막아 f7 간접 방어', 'f3 퀸이 f7을 노리는 길을 막아요' in m and '간접적으로 지켜요' in m, m[:120])
    next_to_pending(pg); tap(pg, 'e1'); tap(pg, 'c1', 200)
    step_next(pg, 2); m = msg(pg)
    R.chk('LV3 오페라 25/33: 룩·퀸·나이트 되잡기', '룩뿐 아니라 퀸이나 나이트로도 d7을 되잡을 수 있어요' in m, m[:130])
    step_next(pg, 3); m = msg(pg)
    R.chk('LV4 오페라 28/33: d7 룩 대각선 수비', 'e6로 와서 d7 룩을 대각선으로 지켜요' in m, m[:120])

    open_master(pg, 'M05')
    next_to_pending(pg); tap(pg, 'c7'); tap(pg, 'c8', 180)
    pg.click('.acadmpbtn[data-promo="r"]'); pg.wait_for_timeout(220); m = msg(pg)
    R.chk('LV5 사베드라 11/13: ...Rc4+! 체크 → 7.Qxc4 순간 스테일메이트 명시 · Ra8#',
          '...Rc4+!로 체크하고' in m and '7.Qxc4로 받는 순간 스테일메이트(무승부)' in m and 'Ra8#' in m, m[:160])
    pg.screenshot(path=str(SHOTS / 'live-02-v51-saavedra-11.png'))

    open_master(pg, 'M02'); next_to_pending(pg); tap(pg, 'd1'); tap(pg, 'h5', 180); step_next(pg, 1); m = msg(pg)
    R.chk('LV6 M02 6/7: 3...Nf6 h5 퀸 공격일 뿐 f7은 지켜지지 않음', 'h5의 퀸을 공격하지만, f7은 지켜지지 않아요' in m, m[:130])
    open_master(pg, 'M04'); step_next(pg, 7); m = msg(pg)
    R.chk('LV7 M04 7/13: 레갈은 나이트를', '레갈은 나이트를 하나 더 전개해요' in m and '모피' not in m, m[:110])
    R.chk('LV8 라이브 화면 먼지 0', '먼지' not in pg.inner_text('body'))
    R.chk('LV9 라이브 콘솔·페이지 오류 0', not errs, errs[:2])
    ctx.close(); br.close()

ok, tot = R.dump()
sys.exit(0 if ok == tot else 1)
