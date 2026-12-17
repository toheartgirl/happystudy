#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v37 — 🎓 배움 교실 실사용 검증 (390×844, SW 차단)"""
import json, threading, http.server, socketserver, functools, pathlib, sys
ROOT = pathlib.Path('/workspace/work/happystudy')
SHOTS = pathlib.Path(__file__).resolve().parent / 'shots'
SHOTS.mkdir(exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8852), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright

RES = []
def chk(name, cond, extra=''):
    RES.append((name, bool(cond), extra))
    print(('PASS ' if cond else 'FAIL ') + name + ('  ' + str(extra) if extra else ''))

def sq(name):
    return (8 - int(name[1])) * 8 + (ord(name[0]) - 97)

errs = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
    pg.on('console', lambda m: errs.append((m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    bad404 = []
    pg.on('response', lambda r: bad404.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto('http://127.0.0.1:8852/cat-chess/index.html', wait_until='load')
    pg.wait_for_timeout(500)
    pg.click('#titlePlay'); pg.wait_for_timeout(250)

    # 한국어로 전환
    pg.click('#langBtnHome'); pg.wait_for_timeout(300)
    ko = pg.evaluate("() => lang")
    chk('언어 KO 전환', ko == 'ko', ko)
    tile = pg.inner_text('#homeAcademy')
    chk('홈 타일 한글', '체스 배움 교실' in tile, tile.replace('\n', ' '))
    pg.screenshot(path=str(SHOTS / '01-home-ko.png'))

    pg.click('#homeAcademy'); pg.wait_for_timeout(350)
    chk('교실 열림', pg.is_visible('#academy'))
    chk('허브 카드 17개(레슨12+갈래5)', pg.locator('#adacHub, #acadHub .acadcard').count() >= 17)
    hub_txt = pg.inner_text('#acadHub')
    chk('허브 한글', '기물과 규칙' in hub_txt, hub_txt[:60].replace('\n',' '))
    pg.screenshot(path=str(SHOTS / '02-academy-hub-ko.png'))

    def click_move(mv):
        pg.click('#acadBoard .sq[data-i="%d"]' % sq(mv[:2]))
        pg.wait_for_timeout(110)
        pg.click('#acadBoard .sq[data-i="%d"]' % sq(mv[2:4]))
        pg.wait_for_timeout(240)

    # ── 레슨 1: 폰 (2단계) ──
    pg.click('#acadHub .acadcard[data-lesson="L01"]'); pg.wait_for_timeout(350)
    chk('레슨1 열림', pg.evaluate("() => window.__ccAcad.state().item") == 'L01')
    pg.screenshot(path=str(SHOTS / '03-lesson1-step1.png'))
    click_move('e2e4')
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('레슨1-1 폰 전진 정답', st['phase'] == 'done', st)
    pg.screenshot(path=str(SHOTS / '04-lesson1-solved.png'))
    pg.click('#acadNextBtn'); pg.wait_for_timeout(320)
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('레슨1-2 단계 이동', st['step'] == 1, st)
    click_move('d4e5')
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('레슨1-2 대각선 잡기 정답', st['phase'] == 'done', st)
    solved = pg.evaluate("() => JSON.parse(localStorage.getItem('catchess_academy_v1')||'{}')")
    chk('레슨1 도장 저장', 'L01' in solved, list(solved.keys()))
    pg.click('#acadNextBtn'); pg.wait_for_timeout(300)
    chk('완료 후 허브 복귀', pg.is_visible('#acadHub') and not pg.is_visible('#acadPlayView'))

    # ── 레슨 오답 되돌리기 ──
    pg.click('#acadHub .acadcard[data-lesson="L03"]'); pg.wait_for_timeout(320)
    click_move('c1b2')       # 목표는 h6
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('오답이면 되돌아감', st['phase'] == 'ask' and st['tries'] >= 1, st)
    msg = pg.inner_text('#acadMsg')
    chk('오답 안내 문구', '다시' in msg or '목표' in msg, msg[:50].replace('\n',' '))
    pg.click('#acadHintBtn'); pg.wait_for_timeout(200)
    chk('힌트 표시', '💡' in pg.inner_text('#acadMsg'))
    pg.screenshot(path=str(SHOTS / '05-lesson-hint-wrong.png'))
    pg.click('#acadRetryBtn'); pg.wait_for_timeout(250)
    click_move('c1h6')
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('힌트 뒤 정답', st['phase'] == 'done', st)
    pg.click('#acadPlayBack'); pg.wait_for_timeout(250)
    pg.click('#acadBack'); pg.wait_for_timeout(300)
    chk('교실 닫고 홈', pg.is_visible('#home') and not pg.is_visible('#academy'))

    # ── 퍼즐: 갈래 1 → 첫 문제 (백랭크) ──
    pg.click('#homeAcademy'); pg.wait_for_timeout(300)
    pg.click('#acadHub .acadcard[data-cat="0"]'); pg.wait_for_timeout(300)
    chk('갈래 목록 12문제', pg.locator('#acadListView .row').count() == 12)
    pg.screenshot(path=str(SHOTS / '06-list-mate1.png'))
    pg.click('#acadListView .row[data-puzzle="P101"]'); pg.wait_for_timeout(320)
    pg.screenshot(path=str(SHOTS / '07-puzzle-P101.png'))
    click_move('d1d8')
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('P101 백랭크 메이트 정답', st['phase'] == 'done', st)
    why = pg.inner_text('#acadMsg')
    chk('정답 해설 표시', '폰' in why or '8번' in why, why[:60].replace('\n',' '))
    pg.screenshot(path=str(SHOTS / '08-puzzle-P101-solved.png'))
    pg.click('#acadNextBtn'); pg.wait_for_timeout(300)
    chk('다음 문제로', pg.evaluate("() => window.__ccAcad.state().item") == 'P102')

    # ── 포크 퍼즐 (갈래 2, P201) ──
    pg.click('#acadPlayBack'); pg.wait_for_timeout(250)
    pg.click('#acadBack'); pg.wait_for_timeout(200)
    pg.click('#homeAcademy'); pg.wait_for_timeout(250)
    pg.click('#acadHub .acadcard[data-cat="1"]'); pg.wait_for_timeout(250)
    pg.click('#acadListView .row[data-puzzle="P201"]'); pg.wait_for_timeout(300)
    click_move('e4f6')
    chk('P201 나이트 포크 정답', pg.evaluate("() => window.__ccAcad.state().phase") == 'done')

    # ── 2수 메이트 (갈래 5, P505): 1수 → 자동 응수 → 2수째 ──
    pg.click('#acadPlayBack'); pg.wait_for_timeout(200)
    pg.click('#acadBack'); pg.wait_for_timeout(200)
    pg.click('#homeAcademy'); pg.wait_for_timeout(250)
    pg.click('#acadHub .acadcard[data-cat="4"]'); pg.wait_for_timeout(250)
    pg.click('#acadListView .row[data-puzzle="P505"]'); pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / '09-mate2-start.png'))
    click_move('d5g8')
    pg.wait_for_timeout(900)      # 자동 응수 대기
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('2수메이트 1수 뒤 자동 응수', st['phase'] == 'mate', st)
    pg.screenshot(path=str(SHOTS / '10-mate2-after-reply.png'))
    click_move('h6f7')
    st = pg.evaluate("() => window.__ccAcad.state()")
    chk('2수메이트 2수째 마무리', st['phase'] == 'done', st)
    pg.screenshot(path=str(SHOTS / '11-mate2-solved.png'))

    # ── 뒤로가기 버튼 (폰 히스토리) ──
    pg.go_back(); pg.wait_for_timeout(300)
    chk('폰 뒤로: 목록으로', pg.is_visible('#acadListView'))
    pg.go_back(); pg.wait_for_timeout(300)
    chk('폰 뒤로: 허브', pg.is_visible('#acadHub') and pg.is_visible('#academy'))
    pg.go_back(); pg.wait_for_timeout(300)
    chk('폰 뒤로: 홈', pg.is_visible('#home') and not pg.is_visible('#academy'))

    # ── 영어 전환 확인 ──
    pg.click('#homeAcademy'); pg.wait_for_timeout(250)
    pg.click('#langBtnAcad'); pg.wait_for_timeout(300)
    en = pg.evaluate("() => lang")
    chk('교실에서 EN 전환', en == 'en', en)
    chk('허브 영어', 'Course 1' in pg.inner_text('#acadHub'))
    pg.screenshot(path=str(SHOTS / '12-hub-en.png'))
    pg.click('#langBtnAcad'); pg.wait_for_timeout(250)
    chk('다시 KO', pg.evaluate("() => lang") == 'ko')

    # ── 진행 저장 확인 (새로고침) ──
    prog = pg.evaluate("() => JSON.parse(localStorage.getItem('catchess_academy_v1')||'{}')")
    pg.reload(wait_until='load'); pg.wait_for_timeout(500)
    pg.click('#titlePlay'); pg.wait_for_timeout(250)
    pg.click('#homeAcademy'); pg.wait_for_timeout(300)
    n = pg.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('catchess_academy_v1')||'{}')).length")
    chk('새로고침 뒤 진행 유지', n == len(prog) and n >= 3, (n, list(prog.keys())))

    # ── 기존 기능 회귀: AI 대국 한 판 ──
    pg.click('#acadBack'); pg.wait_for_timeout(250)
    pg.click('#homeAi'); pg.wait_for_timeout(700)
    chk('AI 대국 바로 시작', pg.is_visible('#game'))
    pg.click('#board .sq[data-i="%d"]' % sq('e2')); pg.wait_for_timeout(150)
    pg.click('#board .sq[data-i="%d"]' % sq('e4')); pg.wait_for_timeout(1200)
    mv = pg.evaluate("() => (typeof hist !== 'undefined') ? hist.length : -1")
    chk('AI 대국 착수 동작', mv >= 1, mv)
    pg.screenshot(path=str(SHOTS / '13-ai-game.png'))
    pg.click('#homeBtn'); pg.wait_for_timeout(250)
    if pg.is_visible('#leaveOvl'):
        pg.click('#leaveYes'); pg.wait_for_timeout(350)
    pg.click('#homePick'); pg.wait_for_timeout(300)
    chk('설정 화면 열림', pg.is_visible('#setup'))
    pg.click('#startBtn'); pg.wait_for_timeout(600)
    chk('설정에서 대국 시작', pg.is_visible('#game'))
    pg.click('#homeBtn'); pg.wait_for_timeout(250)
    if pg.is_visible('#leaveOvl'):
        pg.click('#leaveYes'); pg.wait_for_timeout(350)
    # 냥이 도감 · 룰
    pg.click('#homeDex'); pg.wait_for_timeout(350)
    chk('냥이 도감 열림', pg.is_visible('#legendOvl'))
    pg.click('#legendClose'); pg.wait_for_timeout(300)
    chk('도감 닫힘', not pg.is_visible('#legendOvl'))
    # 2인 대전
    pg.click('#home2p'); pg.wait_for_timeout(600)
    chk('2인 대전 시작', pg.is_visible('#game') and pg.evaluate("() => mode") == '2p')
    pg.click('#homeBtn'); pg.wait_for_timeout(250)
    if pg.is_visible('#leaveOvl'):
        pg.click('#leaveYes'); pg.wait_for_timeout(350)

    # ── 리모컨 코드 0건 (공개본) ──
    rc = pg.evaluate("() => document.body.innerHTML.indexOf('__hjTestRemote')")
    chk('공개본 리모컨 0건', rc < 0, rc)
    # 레이아웃 넘침
    ov = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    chk('가로 넘침 없음(홈)', ov <= 0, ov)

    chk('콘솔 오류 없음', len(errs) == 0, errs[:4])
    print('404s:', bad404[:8])
    chk('리소스 404 없음', len(bad404) == 0, bad404[:4])
    b.close()

ok = sum(1 for r in RES if r[1])
print('\n=== %d / %d PASS ===' % (ok, len(RES)))
json.dump([{'name': n, 'ok': o, 'extra': str(e)} for n, o, e in RES], open('results-e2e.json', 'w'), ensure_ascii=False, indent=1)
sys.exit(0 if ok == len(RES) else 1)
