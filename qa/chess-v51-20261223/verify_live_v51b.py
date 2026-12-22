#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 라이브 전용 확인 — 배포본에서 v51 변경(핵심 원리·왜 라벨·P302 교체·조사·대비)이 실제로 보이는지."""
import sys, json, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, launch, new_ctx, sq

QA = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223')
BASE = 'https://toheartgirl.github.io/happystudy/cat-chess/index.html'
RES = []


def chk(n, c, e=''):
    RES.append({'name': n, 'ok': bool(c), 'extra': str(e)[:400]})
    print(('PASS ' if c else 'FAIL ') + n + ('   ' + str(e)[:200] if e != '' else ''))


def tap_sq(pg, s, wait=150):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    br, args = launch(pw)
    ctx, pg = new_ctx(br, NO_SW, 390, 844)
    pg.set_default_timeout(40000)
    errs = []
    pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    ok = False
    for i in range(4):
        try:
            pg.goto(BASE + '?cb=%d' % (i + 1), wait_until='load', timeout=40000); ok = True; break
        except Exception:
            pg.wait_for_timeout(1500)
    if not ok: raise SystemExit('live goto failed')
    pg.wait_for_timeout(700)
    ver = pg.evaluate("() => window.__ccAcad && __ccAcad.ver")
    chk('LV1 라이브 __ccAcad.ver = v51', ver == 'v51', ver)
    va = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return {ok: v.ok, counts: v.counts, mastersOk: v.masters.ok}; }")
    chk('LV2 라이브 verifyAll: 212 + 명국 5선 + v51 P302', va['ok'] and va['counts'] == {'lessons': 12, 'steps': 55, 'puzzles': 200, 'total': 212} and va['mastersOk'], va)
    pg.evaluate("() => setLang('ko')")
    pg.click('#titlePlay'); pg.wait_for_timeout(300)
    pg.click('#homeAcademy'); pg.wait_for_timeout(400)
    sub = pg.inner_text('#acadSub')
    chk('LV3 허브 부제: 기초 레슨 12 · 전술 퍼즐 200 · 명국 5선', sub == '기초 레슨 12 · 전술 퍼즐 200 · 명국 5선', sub)
    ink = pg.evaluate("() => getComputedStyle(document.getElementById('academy')).getPropertyValue('--ink-3').trim()")
    chk('LV4 교실 --ink-3 #5F6184 (대비 4.5:1+)', ink.upper() == '#5F6184', ink)
    pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(200)
    pg.click('.acadcard.cat[data-cat="1"]'); pg.wait_for_timeout(300)
    pg.click('.acadlist .row[data-puzzle="P201"]'); pg.wait_for_timeout(400)
    tap_sq(pg, 'e4'); tap_sq(pg, 'g5')
    msg = pg.inner_text('#acadMsg')
    chk('LV5 라이브 P201 오답: 📐 핵심 원리(포크) 한 줄 표시', '핵심 원리' in msg and '포크는 내 말 하나가' in msg, msg.replace('\n', ' / ')[:90])
    pg.screenshot(path=str(SHOTS / 'live-v51b-01-principle.png'))
    tap_sq(pg, 'e4'); tap_sq(pg, 'f6'); pg.wait_for_timeout(350)
    msg = pg.inner_text('#acadMsg')
    chk('LV6 라이브 P201 정답: "왜 이 수가 정답일까요?" 라벨 + whyKo', '왜 이 수가 정답일까요?' in msg and '나이트가 f6으로 뛰면' in msg, msg.replace('\n', ' / ')[:90])
    pg.screenshot(path=str(SHOTS / 'live-v51b-02-solved.png'))
    pg.evaluate("() => __ccAcad.back()"); pg.wait_for_timeout(200)
    pg.evaluate("() => __ccAcad.back()"); pg.wait_for_timeout(200)
    pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(150)
    pg.click('.acadcard.cat[data-cat="2"]'); pg.wait_for_timeout(250)
    pg.click('.acadlist .row[data-puzzle="P302"]'); pg.wait_for_timeout(350)
    tap_sq(pg, 'c1'); tap_sq(pg, 'b2'); pg.wait_for_timeout(300)
    msg = pg.inner_text('#acadMsg')
    chk('LV7 라이브 P302 새 비숍 스큐어: Bb2+ 정답 · "b2-c3-d4 대각선으로 킹을 체크"', 'Bb2+는 b2-c3-d4 대각선으로 킹을 체크' in msg and 'king' not in msg, msg.replace('\n', ' / ')[:100])
    pg.screenshot(path=str(SHOTS / 'live-v51b-03-P302.png'))
    body = pg.inner_text('body')
    chk('LV8 라이브 화면 "먼지" 0', '먼지' not in body)
    chk('LV9 라이브 콘솔·페이지 오류 0', not errs, errs[:3])
    ctx.close(); br.close()

ok = sum(1 for r in RES if r['ok'])
json.dump(RES, open(QA / 'results-live-v51b.json', 'w'), ensure_ascii=False, indent=1)
print('\n==== live-v51b: %d/%d PASS ====' % (ok, len(RES)))
