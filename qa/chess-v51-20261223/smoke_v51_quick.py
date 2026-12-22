#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 빠른 스모크 — 부팅·verifyAll·세 크기 스크린샷·콘솔 오류."""
import sys, json
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, serve, launch, new_ctx, sq

PORT = 10152
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        for (w, h, tag) in [(390, 844, '390'), (320, 568, '320'), (740, 360, '740')]:
            ctx, pg = new_ctx(br, NO_SW, w, h)
            errs = []
            pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(500)
            pg.evaluate("() => setLang('ko')")
            va = pg.evaluate("() => { const v = window.__ccAcad.verifyAll(); return {ok: v.ok, counts: v.counts, bad: v.puzzles.filter(p=>!p.goalOk||p.alts<1||!p.legal).map(p=>p.id), mastersOk: v.masters.ok}; }")
            pg.click('#titlePlay'); pg.wait_for_timeout(250)
            pg.click('#homeAcademy'); pg.wait_for_timeout(350)
            ov = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight})")
            pg.screenshot(path=str(SHOTS / ('q51-hub-%s.png' % tag)), full_page=False)
            pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(200)
            pg.click('.acadcard.cat[data-cat="1"]'); pg.wait_for_timeout(250)
            pg.screenshot(path=str(SHOTS / ('q51-catlist-%s.png' % tag)))
            pg.click('.acadlist .row'); pg.wait_for_timeout(350)
            pg.screenshot(path=str(SHOTS / ('q51-puzzle-%s.png' % tag)))
            # wrong move: e4 -> f2
            pg.click('#acadBoard .sq[data-i="%d"]' % sq('e4')); pg.wait_for_timeout(120)
            pg.click('#acadBoard .sq[data-i="%d"]' % sq('g5')); pg.wait_for_timeout(220)
            pg.screenshot(path=str(SHOTS / ('q51-puzzle-fail-%s.png' % tag)))
            ov2 = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight})")
            pg.click('#acadBoard .sq[data-i="%d"]' % sq('e4')); pg.wait_for_timeout(120)
            pg.click('#acadBoard .sq[data-i="%d"]' % sq('f6')); pg.wait_for_timeout(300)
            pg.screenshot(path=str(SHOTS / ('q51-puzzle-solved-%s.png' % tag)))
            ov3 = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight, msg: document.getElementById('acadMsg').innerText})")
            print(tag, 'verifyAll', va['ok'], va['counts'], va['bad'], 'masters', va['mastersOk'], '| errs', errs)
            print('   overflow hub', ov, 'fail', ov2, 'solved', ov3['sw'], ov3['sh'], ov3['ch'], '|', ov3['msg'].replace('\n', ' / ')[:90])
            ctx.close()
        br.close()


if __name__ == '__main__':
    main()
