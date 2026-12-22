# -*- coding: utf-8 -*-
"""v34 대표 스크린샷 (ARGS_MULTI — single-process 모드는 captureScreenshot 불가)."""
import sys, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, '/workspace/work/happystudy/qa/mk-v34-20261223')
from browser_helper import sync_playwright, launch, ARGS_MULTI
OUT = Path('/workspace/work/happystudy/qa/mk-v34-20261223/shots')
URL = 'http://127.0.0.1:8892/happystudy/middle-korean/'
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8892), h)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)
def jc(pg, sel): pg.evaluate("(s)=>{const e=document.querySelector(s); if(e) e.click();}", sel)
def shot(pg, name): pg.screenshot(path=str(OUT / (name + '.png')))
with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(700)
    pg.click('#tsStart'); pg.wait_for_timeout(450)
    shot(pg, 'v34-01-home-390')
    jc(pg, '[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(450)
    shot(pg, 'v34-02-picker-reading-390')
    jc(pg, '#pickBody [data-gi="0"]'); pg.wait_for_timeout(550)
    shot(pg, 'v34-03-quiz-390')
    jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(550)
    pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
    shot(pg, 'v34-04-feedback-tip-390')
    # 정답 문항의 그램마(보기 밑줄 교정) 화면: g19 진입은 문법 픽커에서
    # 오답 노트 보드
    jc(pg, '#quitBtn'); pg.wait_for_timeout(450)
    pg.evaluate("() => MK32.openWrongBoard()"); pg.wait_for_timeout(500)
    shot(pg, 'v34-05-wrongboard-390')
    jc(pg, '#wbBack'); pg.wait_for_timeout(400)
    # 320
    pg.set_viewport_size({'width': 320, 'height': 568})
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(650); jc(pg, '#tsStart'); pg.wait_for_timeout(400)
    jc(pg, '[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(400)
    shot(pg, 'v34-06-picker-reading-320')
    jc(pg, '#pickBody [data-gi="0"]'); pg.wait_for_timeout(500)
    jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
    shot(pg, 'v34-07-feedback-tip-320')
    # 740x360 가로
    pg.set_viewport_size({'width': 740, 'height': 360})
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(650); jc(pg, '#tsStart'); pg.wait_for_timeout(400)
    jc(pg, '[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(400)
    jc(pg, '#pickBody [data-gi="0"]'); pg.wait_for_timeout(500)
    jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
    shot(pg, 'v34-08-feedback-tip-740x360')
    # 다크
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.emulate_media(color_scheme='dark')
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(650); jc(pg, '#tsStart'); pg.wait_for_timeout(400)
    jc(pg, '[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(400)
    jc(pg, '#pickBody [data-gi="0"]'); pg.wait_for_timeout(500)
    jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
    shot(pg, 'v34-09-feedback-tip-dark-390')
    pg.emulate_media(color_scheme='light')
    # 문법 보기 밑줄 교정(g19) 확인: 문법 픽커 → 1단계 첫 단원(g19 포함) 대신 g19가 있는 단원 gi 0(품사)에는 g01~g05
    # g19는 gi 3(높임법과 문법 요소)에 있음
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(650); jc(pg, '#tsStart'); pg.wait_for_timeout(400)
    jc(pg, '[data-act="area"][data-arg="grammar"]'); pg.wait_for_timeout(450)
    jc(pg, '#pickBody .pick-tabs button[data-pv="all"]'); pg.wait_for_timeout(350)
    jc(pg, '#pickBody [data-gi="3"]'); pg.wait_for_timeout(500)
    # g19까지 다음 버튼으로 이동
    for i in range(5):
        cur = pg.evaluate("() => document.getElementById('qText').innerText.slice(0,30)")
        if '밑줄 친 말을 높임' in cur: break
        jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(250); jc(pg, '#nextBtn'); pg.wait_for_timeout(300)
    pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(250)
    shot(pg, 'v34-10-g19-underline-390')
    print('errs', errs)
    b.close()
