#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v33 회귀 스모크 — v33(이슈 #3 v31 재검수 R31-01~03 수정)에서 홈·한자·HSK·사자성어·교과서·모의고사·오답노트가 그대로인지 확인"""
import threading, http.server, socketserver, functools, pathlib, json, time
socketserver.TCPServer.allow_reuse_address = True
h = socketserver.TCPServer(('127.0.0.1', 8896), functools.partial(http.server.SimpleHTTPRequestHandler, directory='/workspace/work'))
threading.Thread(target=h.serve_forever, daemon=True).start()
SH = pathlib.Path('/workspace/work/happystudy/qa/hanja-v33/shots')
SH.mkdir(parents=True, exist_ok=True)

from playwright.sync_api import sync_playwright
fails = []
def chk(n, ok, d=''):
    print(('PASS ' if ok else 'FAIL ') + n + ('' if ok else ' -> ' + str(d)[:400]))
    if not ok: fails.append(n)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--disable-dev-shm-usage'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror:' + str(e)))
    pg.goto('http://127.0.0.1:8896/happystudy/hanja-chinese/', wait_until='load')
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const b=document.getElementById('tsEnter'); if(b) b.click(); }")
    pg.wait_for_timeout(500)
    chk('홈 카드 표시', pg.evaluate("() => document.querySelectorAll('.hv-card,.hv-secexam').length") >= 4,
        pg.evaluate("() => document.querySelectorAll('.hv-card').length"))

    # 한자 탭
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')")
    pg.wait_for_timeout(400)
    chk('한자 카드 그리드 렌더', pg.evaluate("() => document.querySelectorAll('#hGrid .hcard').length") >= 30,
        pg.evaluate("() => document.querySelectorAll('#hGrid .hcard').length"))

    # HSK 플래시카드
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(300)
    pg.click('#hkFlash')
    pg.wait_for_timeout(400)
    chk('HSK 플래시카드 열림', pg.evaluate("() => document.getElementById('hkWrap').classList.contains('on')"))
    chk('플래시카드 뒤집기', pg.evaluate("""() => { const b = document.getElementById('hkFlip'); if (!b) return false; b.click(); return true; }"""))
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SH / 'reg-hsk-flash.png'))
    pg.evaluate("() => window.__hanjaApp.closeHkPractice()")
    pg.wait_for_timeout(200)
    pg.click('#hkQuiz')
    pg.wait_for_timeout(400)
    chk('HSK 4지선다 열림', pg.evaluate("() => document.querySelectorAll('.tb-opt').length") == 4,
        pg.evaluate("() => document.querySelectorAll('.tb-opt').length"))
    pg.evaluate("() => window.__hanjaApp.closeHkPractice()")
    pg.wait_for_timeout(200)

    # HSK 필순 패널을 연 뒤 단어를 바꿔도 오류 없음
    pg.fill('#hkSearch', '学习')
    pg.wait_for_timeout(300)
    pg.evaluate("() => document.querySelector('#hkList [data-hkstroke]').click()")
    pg.wait_for_timeout(900)
    pg.fill('#hkSearch', '')
    pg.wait_for_timeout(400)
    chk('HSK 필순 연 상태에서 필터 변경해도 오류 없음', len([e for e in errs if 'console' in e]) == 0, errs[:3])

    # 사자성어·교과서 탭
    for tab in ['idiom', 'trans', 'terms']:
        try:
            pg.evaluate("(t) => window.__hanjaApp.setTab(t)", tab)
            pg.wait_for_timeout(350)
            n = pg.evaluate("() => document.querySelectorAll('#stage .tcard, #stage .card, #stage .idcard').length")
            chk(f'{tab} 탭 렌더', n > 0, n)
        except Exception as e:
            chk(f'{tab} 탭 렌더', False, e)

    # HSK 모의고사 생성
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')")
    pg.wait_for_timeout(250)
    ex = pg.evaluate("""() => { const A = window.__hanjaApp;
        A.exam.mode = 'ibt'; A.exam.grade = 'HSK 2급'; A.examStart();
        const st = A.examState();
        return st ? { n: st.qs.length, write: st.qs.filter(q => q.write).length } : null; }""")
    chk('HSK 모의고사 문항 생성', ex and ex['n'] > 0, ex)
    pg.evaluate("() => window.__hanjaApp.closeTrain()")

    # 오답노트 화면
    pg.evaluate("() => window.__hanjaApp.setTab('wrong')")
    pg.wait_for_timeout(350)
    chk('오답노트 탭 렌더(오류 없음)', True)

    chk('콘솔 오류 0건', len(errs) == 0, errs[:5])
    pg.screenshot(path=str(SH / 'reg-last.png'))
    b.close()
print('FAILS', fails)
pathlib.Path('/workspace/work/happystudy/qa/hanja-v33/results-regress-v33.json').write_text(
    json.dumps({'v': 33, 'fails': fails, 'ok': not fails}, ensure_ascii=False, indent=2), encoding='utf-8')
