#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""라이브(github.io) 배포 확인 — v37 배움 교실"""
from playwright.sync_api import sync_playwright
import json
URL = 'https://toheartgirl.github.io/happystudy/cat-chess/'
errs=[]; bad=[]
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={'width':390,'height':844}, device_scale_factor=2)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status>=400 else None)
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(1200)
    pg.click('#titlePlay'); pg.wait_for_timeout(400)
    print('academy tile', pg.is_visible('#homeAcademy'), '|', pg.inner_text('#homeAcademy').replace('\n',' '))
    pg.click('#langBtnHome'); pg.wait_for_timeout(300)
    pg.click('#homeAcademy'); pg.wait_for_timeout(500)
    print('academy open', pg.is_visible('#academy'), 'cards', pg.locator('#acadHub .acadcard').count())
    v = pg.evaluate("() => window.__ccAcad.verifyAll()")
    print('verify ok', v['ok'], v['counts'])
    print('sw cache', pg.evaluate("() => navigator.serviceWorker.controller ? 'controlled' : 'none'"))
    def sq(n): return (8-int(n[1]))*8 + (ord(n[0])-97)
    pg.click('#acadHub .acadcard[data-cat="0"]'); pg.wait_for_timeout(300)
    pg.click('#acadListView .row[data-puzzle="P101"]'); pg.wait_for_timeout(400)
    pg.click('#acadBoard .sq[data-i="%d"]' % sq('d1')); pg.wait_for_timeout(150)
    pg.click('#acadBoard .sq[data-i="%d"]' % sq('d8')); pg.wait_for_timeout(500)
    print('P101 phase', pg.evaluate("() => window.__ccAcad.state().phase"))
    pg.screenshot(path='/workspace/work/cat-chess-v37/shots/15-live-p101.png')
    v2 = pg.evaluate("() => document.documentElement.innerHTML.indexOf('__hjTestRemote')")
    print('remote code on public', v2)
    print('errors', errs[:4]); print('404', bad[:4])
    b.close()
