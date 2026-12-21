#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v43 부팅 스모크 — index.html 스크립트 오류 0 · 타이틀 표시 · v43 함수 존재."""
import sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import serve, launch, new_ctx, NO_SW

PORT = 10161
serve(PORT)
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    br, args = launch(pw)
    print('launch args', args)
    ctx, pg = new_ctx(br, NO_SW, 390, 844)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
    pg.goto('http://127.0.0.1:%d/cat-chess/index.html' % PORT, wait_until='load', timeout=30000)
    pg.wait_for_timeout(900)
    vis = pg.evaluate("() => ({title: !document.getElementById('titleScreen').hidden, diag: Object.keys(__diag()).length})")
    fns = pg.evaluate("() => ['netReceiveFinish','netBuildFinish','netRebuildFromList','netFinalSnap','netAskServerTimeout','netSyncServerClock'].map(n => typeof window[n])")
    print('vis', vis, 'fns', fns, 'errs', errs[:3])
    br.close()
print('SMOKE', 'PASS' if vis['title'] and not errs and all(f == 'function' for f in fns) else 'FAIL')
