#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 — ChatGPT 추가 회귀 검수 3건 실측 (Issue #4 후속)

  A. P1-2/P2-4: 2인 대국 중 3분→5분 변경 직후(착수 없이) 새로고침 / 홈 이동 → 이어서 두기: 5분 유지?
  B. P1-3: AI 종료 후 무르기 가능 여부 → 무르기·홈·새로고침·재종료 시 losses 중복 카운트?
  C. 친구 대전 중 설정 열기/닫기에서 clockHold·resetClocks 경로 (수정 전/후 비교, 사실만)

  서빙:
    after  = work/happystudy (qa/fix-20261216 08f8b42)
    before = work/qa-3items-20261217/before-root (f2e0659 cat-chess/index.html)

  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 verify_followup.py
"""
import os, sys, json, pathlib, threading, http.server, socketserver, functools, traceback, re

HERE = pathlib.Path(__file__).resolve().parent
AFTER_ROOT = pathlib.Path('/workspace/work/happystudy')
BEFORE_ROOT = HERE / 'before-root'
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True


def serve(root, port):
    httpd = socketserver.TCPServer(('127.0.0.1', port), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


serve(AFTER_ROOT, 8841)
if BEFORE_ROOT.exists():
    serve(BEFORE_ROOT, 8842)

from playwright.sync_api import sync_playwright

STATE = r"""() => {
  const g = (id) => document.getElementById(id);
  const o = (id) => g(id) || {};
  const secs = (t) => { const m = String(t || '').match(/(\d+):(\d+)/); return m ? (+m[1]) * 60 + (+m[2]) : null; };
  let savedRaw = null, savedObj = null;
  try { savedRaw = localStorage.getItem('catchess_state'); savedObj = savedRaw ? JSON.parse(savedRaw) : null; } catch (e) {}
  return {
    screen: (typeof screen !== 'undefined') ? screen : null,
    inGame: (typeof inGame !== 'undefined') ? inGame : null,
    mode: (typeof mode !== 'undefined') ? mode : null,
    over: (typeof over !== 'undefined') ? over : null,
    timerPick: (typeof timerPick !== 'undefined') ? timerPick : null,
    clockHold: (typeof clockHold !== 'undefined') ? clockHold : null,
    countedGame: (typeof countedGame !== 'undefined') ? countedGame : null,
    clock: { w: (typeof clock !== 'undefined') ? clock.w : null, b: (typeof clock !== 'undefined') ? clock.b : null },
    turn: (typeof st !== 'undefined') ? st.turn : null,
    myColor: (typeof meColor === 'function') ? meColor() : null,
    histLen: (typeof hist !== 'undefined') ? hist.length : null,
    endVisible: !o('endOvl').hidden,
    setVisible: !o('setOvl').hidden,
    undoDisabled: !!o('undoBtn').disabled,
    homeResumeHidden: o('homeResume').hidden,
    resumeBtnHidden: o('resumeBtn').hidden,
    gameHidden: o('game').hidden,
    homeHidden: o('home').hidden,
    clkMe: o('clkMe').textContent, clkOpp: o('clkOpp').textContent,
    clkMeSecs: secs(o('clkMe').textContent), clkOppSecs: secs(o('clkOpp').textContent),
    clkMeHidden: o('clkMe').hidden, clkOppHidden: o('clkOpp').hidden,
    losses: localStorage.getItem('catchess_losses'),
    wins: localStorage.getItem('catchess_wins'),
    draws: localStorage.getItem('catchess_draws'),
    savedRaw: savedRaw,
    saved: savedObj ? { md: savedObj.md, tm: savedObj.tm, cw: savedObj.cw, cb: savedObj.cb, ov: savedObj.ov,
                        hist: (savedObj.hist || []).length, keys: Object.keys(savedObj) } : null,
    netCode: (typeof NET !== 'undefined') ? NET.code : null,
    netSeat: (typeof NET !== 'undefined') ? NET.seat : null,
    netRoomStatus: (typeof NET !== 'undefined' && NET.room) ? NET.room.status : null,
    END: (typeof END !== 'undefined' && END) ? { result: END.result, winner: END.winner, count: END.count } : null,
    hasSaved: (typeof hasSavedGame === 'function') ? hasSavedGame() : null,
    titleHidden: o('titleScreen').hidden,
  };
}"""


def newpage(browser, url, mock_net=False):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', service_workers='block')
    pg = ctx.new_page()
    errors, netlog = [], []

    def on_console(m):
        if m.type == 'error':
            errors.append(m.text)
    pg.on('console', on_console)
    pg.on('pageerror', lambda e: errors.append('pageerror: %s' % e))

    if mock_net:
        def handler(route, request):
            u = request.url
            raw = u.split('?')[0]
            i = raw.find('/api/')
            if i < 0:
                return route.continue_()
            p = raw[i:]
            netlog.append((request.method, p))
            if p.startswith('/api/ping'):
                body = {'ok': True}
            elif p.startswith('/api/room/create'):
                body = {'ok': True, 'code': '1234', 'side': 'w'}
            elif p.startswith('/api/room/join'):
                body = {'ok': True, 'code': '1234', 'side': 'b'}
            elif p.startswith('/api/room/'):
                body = {'ok': True, 'room': {'code': '1234', 'status': 'playing', 'side': 'w',
                                             'hostSide': 'w', 'moves': [], 'chat': []}}
            else:
                body = {'ok': True}
            route.fulfill(status=200, content_type='application/json', body=json.dumps(body))

        pg.route('**/api/**', handler)

    pg.goto(url, wait_until='load')
    pg.wait_for_timeout(500)
    pg.evaluate("() => { try { localStorage.clear(); } catch (e) {} }")
    pg.reload(wait_until='load')
    pg.wait_for_timeout(600)
    return ctx, pg, errors, netlog


def state(pg):
    return pg.evaluate(STATE)


def to_home(pg):
    if not pg.evaluate("() => document.getElementById('titleScreen').hidden"):
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
    for _ in range(3):
        if not pg.evaluate("() => document.getElementById('home').hidden"):
            return
        pg.evaluate("() => { try { goHome(); } catch (e) {} }"); pg.wait_for_timeout(220)


def move(pg, frm, to):
    pg.click('#board .sq[data-i="%d"]' % frm); pg.wait_for_timeout(70)
    pg.click('#board .sq[data-i="%d"]' % to); pg.wait_for_timeout(150)


def start_2p(pg, tm=None):
    to_home(pg)
    pg.click('#homePick'); pg.wait_for_timeout(200)
    pg.click('.segbtn[data-mode="2p"]'); pg.wait_for_timeout(120)
    if tm is not None:
        pg.click('#timers .pill[data-tm="%s"]' % tm); pg.wait_for_timeout(90)
    pg.click('#startBtn'); pg.wait_for_timeout(220)


def start_ai(pg, diff='easy', first='me'):
    to_home(pg)
    pg.click('#homePick'); pg.wait_for_timeout(200)
    pg.click('.segbtn[data-mode="ai"]'); pg.wait_for_timeout(120)
    pg.click('#diffs .pill[data-diff="%s"]' % diff); pg.wait_for_timeout(90)
    pg.click('#firsts .pill[data-first="%s"]' % first); pg.wait_for_timeout(90)
    pg.click('#startBtn'); pg.wait_for_timeout(220)


def friend_host(pg, tm='3'):
    to_home(pg)
    pg.click('#homeNet'); pg.wait_for_timeout(250)
    try:
        pg.wait_for_function("() => (typeof NET !== 'undefined') && NET.available === true", timeout=5000)
    except Exception:
        pass
    if tm is not None:
        pg.click('#timers .pill[data-tm="%s"]' % tm); pg.wait_for_timeout(100)
    pg.click('#netCreate')          # 친구 모드에서는 대국 시작 버튼(.cta)이 숨고 '방 만들기'가 시작 경로
    pg.wait_for_function("() => (typeof NET !== 'undefined') && NET.code !== null", timeout=6000)
    pg.wait_for_timeout(1900)   # 첫 폴링으로 room status 'playing'
    return pg


def resume_from_home(pg):
    """새로고침/홈 뒤 이어서 두기 (홈이 보이면 homeResume, 아니면 setup의 resumeBtn)"""
    to_home(pg); pg.wait_for_timeout(200)
    s = state(pg)
    if not s['homeResumeHidden']:
        pg.click('#homeResume'); pg.wait_for_timeout(340); return 'homeResume'
    pg.click('#homePick'); pg.wait_for_timeout(220)
    pg.click('#resumeBtn'); pg.wait_for_timeout(340); return 'resumeBtn'


# ════════════════════════════════════════════════════════════════════════
# A. P1-2 / P2-4 — 대국 중 3분→5분 변경 직후 새로고침 / 홈 이동
# ════════════════════════════════════════════════════════════════════════
def a_1_reload_with_settings_open(pg, R, label):
    start_2p(pg, tm='3')
    move(pg, 52, 36); move(pg, 12, 28)
    s0 = state(pg)
    pg.click('#settingsBtn'); pg.wait_for_timeout(160)
    pg.click('#setTimers .pill[data-tm2="5"]'); pg.wait_for_timeout(160)
    s1 = state(pg)
    pg.reload(wait_until='load'); pg.wait_for_timeout(700)
    to_home(pg); pg.wait_for_timeout(200)
    s2 = state(pg)
    how = resume_from_home(pg)
    s3 = state(pg)
    ok = (s0['timerPick'] == '3' and s0['histLen'] == 2
          and s1['timerPick'] == '5' and s1['setVisible'] and s1['clockHold'] is True
          and s1['clkMeSecs'] is not None and s1['clkMeSecs'] >= 299
          and s2['homeResumeHidden'] is False
          and s3['screen'] == 'game' and s3['timerPick'] == '5' and s3['over'] is False
          and s3['histLen'] == 2
          and s3['clkMeSecs'] is not None and s3['clkMeSecs'] >= 296
          and s3['clkOppSecs'] is not None and s3['clkOppSecs'] >= 296)
    R('A1 [수정 후] 2인 3분 대국 중 설정에서 5분 변경 → 설정 연 채 즉시 새로고침 → 이어서 두기: 5분 유지',
      ok, {'start': {'tm': s0['timerPick'], 'hist': s0['histLen']},
           'afterChange': {'tm': s1['timerPick'], 'clockHold': s1['clockHold'], 'clk': [s1['clkMe'], s1['clkOpp']],
                           'saved': s1['saved']},
           'afterReload': {'resumeHidden': s2['homeResumeHidden'], 'hasSaved': s2['hasSaved'], 'saved': s2['saved']},
           'resumeVia': how,
           'afterResume': {'tm': s3['timerPick'], 'clk': [s3['clkMe'], s3['clkOpp']], 'over': s3['over'],
                           'endVisible': s3['endVisible'], 'hist': s3['histLen']}})
    pg.screenshot(path=str(SHOTS / ('%s-A1-resume-5min.png' % label)))
    return s3


def a_2_reload_after_close(pg, R, label):
    start_2p(pg, tm='3')
    move(pg, 52, 36); move(pg, 12, 28)
    pg.click('#settingsBtn'); pg.wait_for_timeout(150)
    pg.click('#setTimers .pill[data-tm2="5"]'); pg.wait_for_timeout(150)
    pg.click('#setClose'); pg.wait_for_timeout(120)
    s1 = state(pg)
    pg.reload(wait_until='load'); pg.wait_for_timeout(700)   # 착수 없이 곧바로 새로고침
    to_home(pg); pg.wait_for_timeout(200)
    s2 = state(pg)
    how = resume_from_home(pg)
    s3 = state(pg)
    ok = (s1['timerPick'] == '5' and s1['clockHold'] is False and not s1['setVisible']
          and s2['homeResumeHidden'] is False
          and s3['screen'] == 'game' and s3['timerPick'] == '5' and s3['over'] is False
          and s3['clkMeSecs'] is not None and s3['clkMeSecs'] >= 295
          and s3['clkOppSecs'] is not None and s3['clkOppSecs'] >= 295)
    R('A2 [수정 후] 2인 3분 대국 중 5분 변경·닫기 → 착수 없이 즉시 새로고침 → 이어서 두기: 5분 유지',
      ok, {'afterChange': {'tm': s1['timerPick'], 'clockHold': s1['clockHold'], 'clk': [s1['clkMe'], s1['clkOpp']],
                           'saved': s1['saved']},
           'afterReload': {'resumeHidden': s2['homeResumeHidden'], 'saved': s2['saved']},
           'resumeVia': how,
           'afterResume': {'tm': s3['timerPick'], 'clk': [s3['clkMe'], s3['clkOpp']], 'over': s3['over'],
                           'endVisible': s3['endVisible'], 'hist': s3['histLen']}})
    pg.screenshot(path=str(SHOTS / ('%s-A2-resume-5min.png' % label)))
    return s3


def a_3_home_then_resume(pg, R, label):
    start_2p(pg, tm='3')
    move(pg, 52, 36); move(pg, 12, 28)
    pg.click('#settingsBtn'); pg.wait_for_timeout(150)
    pg.click('#setTimers .pill[data-tm2="5"]'); pg.wait_for_timeout(150)
    pg.click('#setClose'); pg.wait_for_timeout(120)
    s1 = state(pg)
    pg.evaluate("() => { try { __navBack(); } catch (e) {} }"); pg.wait_for_timeout(320)  # 홈으로
    s2 = state(pg)
    how = resume_from_home(pg)
    s3 = state(pg)
    ok = (s1['timerPick'] == '5'
          and s2['screen'] == 'home' and s2['homeResumeHidden'] is False
          and s2['saved'] and s2['saved']['tm'] == '5' and s2['saved']['ov'] == 0
          and (s2['saved']['cw'] or 0) >= 299 and (s2['saved']['cb'] or 0) >= 299
          and s3['screen'] == 'game' and s3['timerPick'] == '5' and s3['over'] is False
          and s3['clkMeSecs'] is not None and s3['clkMeSecs'] >= 297
          and s3['clkOppSecs'] is not None and s3['clkOppSecs'] >= 297)
    R('A3 [수정 후] 2인 3분 대국 중 5분 변경 → 홈 이동 → 이어서 두기: 5분 유지',
      ok, {'afterChange': {'tm': s1['timerPick'], 'clk': [s1['clkMe'], s1['clkOpp']]},
           'home': {'resumeHidden': s2['homeResumeHidden'], 'saved': s2['saved']},
           'resumeVia': how,
           'afterResume': {'tm': s3['timerPick'], 'clk': [s3['clkMe'], s3['clkOpp']], 'over': s3['over'],
                           'hist': s3['histLen']}})
    pg.screenshot(path=str(SHOTS / ('%s-A3-home-5min.png' % label)))
    return s3


# ════════════════════════════════════════════════════════════════════════
# B. P1-3 — AI 종료 후 무르기 · 전적 중복
# ════════════════════════════════════════════════════════════════════════
def b_1_resign_undo(pg, R, label):
    start_ai(pg, diff='easy', first='me')
    move(pg, 52, 36)
    pg.wait_for_function("() => hist.length >= 2", timeout=5000)
    pg.wait_for_timeout(150)
    sPre = state(pg)
    pg.click('#resignBtn'); pg.wait_for_timeout(340)
    sEnd = state(pg)
    pg.click('#endClose'); pg.wait_for_timeout(200)      # '이 판 계속 보기'
    sShown = state(pg)
    undo_ok_before = pg.evaluate("() => !document.getElementById('undoBtn').disabled")
    pg.click('#undoBtn'); pg.wait_for_timeout(340)
    sUndo = state(pg)
    R('B1 [수정 후] AI 대전 기권 종료 후 "이 판 계속 보기" → 무르기 가능 여부',
      (sEnd['over'] is True and sEnd['endVisible'] and sEnd['losses'] == '1'
       and sShown['endVisible'] is False and sShown['screen'] == 'game'
       and undo_ok_before is True and sUndo['over'] is False and sUndo['endVisible'] is False
       and sUndo['histLen'] < sPre['histLen']),
      {'pre': {'hist': sPre['histLen']}, 'end': {'losses': sEnd['losses'], 'END': sEnd['END']},
       'shown': {'screen': sShown['screen'], 'undoDisabled': undo_ok_before},
       'undo': {'over': sUndo['over'], 'hist': sUndo['histLen'], 'turn': sUndo['turn'],
                'countedGame': sUndo['countedGame'], 'losses': sUndo['losses'], 'saved': sUndo['saved']}})
    pg.screenshot(path=str(SHOTS / ('%s-B1-undo-after-resign.png' % label)))
    return sUndo


def b_2_duplicate(pg, R, label):
    start_ai(pg, diff='easy', first='me')
    move(pg, 52, 36)                       # e2-e4
    pg.wait_for_function("() => hist.length >= 2", timeout=5000)
    move(pg, 51, 35)                       # d2-d4
    pg.wait_for_function("() => hist.length >= 4", timeout=5000)
    pg.wait_for_timeout(150)
    pg.click('#resignBtn'); pg.wait_for_timeout(340)
    sEnd = state(pg)
    pg.click('#endClose'); pg.wait_for_timeout(150)
    pg.click('#undoBtn'); pg.wait_for_timeout(320)
    sUndo = state(pg)
    pg.evaluate("() => { try { __navBack(); } catch (e) {} }"); pg.wait_for_timeout(320)
    sHome = state(pg)
    pg.reload(wait_until='load'); pg.wait_for_timeout(700)
    to_home(pg); pg.wait_for_timeout(200)
    sReload = state(pg)
    how = resume_from_home(pg) if not sReload['homeResumeHidden'] else 'none'
    sResumed = state(pg)
    pg.click('#resignBtn'); pg.wait_for_timeout(340)
    sEnd2 = state(pg)
    dup = (sEnd2['losses'] != sEnd['losses'])
    R('B2 [수정 후] 기권 종료 → 무르기 → 홈 → 새로고침 → 이어서 두기 → 재기권: losses 중복 증가 여부',
      dup is False,
      {'end1': {'losses': sEnd['losses'], 'END': sEnd['END']},
       'undo': {'losses': sUndo['losses'], 'over': sUndo['over'], 'hist': sUndo['histLen'],
                'countedGame': sUndo['countedGame'], 'saved': sUndo['saved']},
       'home': {'saved': sHome['saved'], 'resumeHidden': sHome['homeResumeHidden']},
       'reload': {'resumeHidden': sReload['homeResumeHidden'], 'hasSaved': sReload['hasSaved'],
                  'saved': sReload['saved']},
       'resumeVia': how,
       'resumed': {'mode': sResumed['mode'], 'hist': sResumed['histLen'], 'over': sResumed['over'],
                   'countedGame': sResumed['countedGame'], 'turn': sResumed['turn'], 'myColor': sResumed['myColor']},
       'end2': {'losses': sEnd2['losses'], 'hist': sEnd2['histLen'], 'END': sEnd2['END']},
       'firstLosses': sEnd['losses'], 'secondLosses': sEnd2['losses']})
    pg.screenshot(path=str(SHOTS / ('%s-B2-duplicate.png' % label)))
    return {'dup': dup, 'first': sEnd['losses'], 'second': sEnd2['losses']}


def b_3_mate_undo(pg, R, label):
    # 2인으로 fool's mate 국면을 만든 뒤 AI 차례로 넘겨 실제 AI가 체크메이트를 두게 한다
    to_home(pg)
    pg.click('#home2p'); pg.wait_for_timeout(300)
    move(pg, 53, 45)   # f2-f3
    move(pg, 12, 28)   # e7-e5
    move(pg, 54, 38)   # g2-g4
    pg.evaluate("() => { mode='ai'; myColor='w'; flip=false; diff='hard'; scheduleAI(); }")
    try:
        pg.wait_for_function("() => (typeof END !== 'undefined') && END && END.result === 'mate'", timeout=9000)
    except Exception:
        pass
    pg.wait_for_timeout(300)
    sEnd = state(pg)
    pg.click('#endClose'); pg.wait_for_timeout(180)
    sShown = state(pg)
    undo_ok = pg.evaluate("() => !document.getElementById('undoBtn').disabled")
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    sUndo = state(pg)
    pg.evaluate("() => { try { __navBack(); } catch (e) {} }"); pg.wait_for_timeout(320)
    sHome = state(pg)
    pg.reload(wait_until='load'); pg.wait_for_timeout(700)
    to_home(pg); pg.wait_for_timeout(200)
    sReload = state(pg)
    how = resume_from_home(pg) if not sReload['homeResumeHidden'] else 'none'
    sResumed = state(pg)
    # 같은 체크메이트를 한 번 더
    move(pg, 54, 38) if sResumed['turn'] == 'w' and sResumed['histLen'] == 2 else None
    pg.evaluate("() => { try { if (mode==='ai' && st.turn===opColor()) scheduleAI(); } catch (e) {} }")
    try:
        pg.wait_for_function("() => (typeof END !== 'undefined') && END && END.result === 'mate'", timeout=9000)
    except Exception:
        pass
    pg.wait_for_timeout(300)
    sEnd2 = state(pg)
    dup = (sEnd2['losses'] != sEnd['losses'])
    R('B3 [수정 후] 체크메이트 종료 후 "이 판 계속 보기" → 무르기 가능 여부',
      bool(sEnd['END'] and sEnd['END']['result'] == 'mate' and sEnd['endVisible'] and undo_ok
           and sUndo['over'] is False and sUndo['histLen'] < 4),
      {'end1': {'losses': sEnd['losses'], 'END': sEnd['END'], 'endVisible': sEnd['endVisible']},
       'shown': {'screen': sShown['screen'], 'undoDisabled': not undo_ok},
       'undo': {'over': sUndo['over'], 'hist': sUndo['histLen'], 'turn': sUndo['turn'], 'losses': sUndo['losses'],
                'countedGame': sUndo['countedGame'], 'saved': sUndo['saved']},
       'home': {'resumeHidden': sHome['homeResumeHidden'], 'saved': sHome['saved']},
       'reload': {'resumeHidden': sReload['homeResumeHidden'], 'hasSaved': sReload['hasSaved']},
       'resumeVia': how,
       'resumed': {'hist': sResumed['histLen'], 'turn': sResumed['turn'], 'countedGame': sResumed['countedGame']},
       'end2': {'losses': sEnd2['losses'], 'END': sEnd2['END']},
       'firstLosses': sEnd['losses'], 'secondLosses': sEnd2['losses']})
    R('B3b [수정 후] 체크메이트 종료 → 무르기 → 홈 → 새로고침 → 같은 체크메이트 재종료: losses 중복 여부',
      dup is False,
      {'firstLosses': sEnd['losses'], 'secondLosses': sEnd2['losses'],
       'end1': sEnd['END'], 'end2': sEnd2['END'], 'resumeVia': how, 'reloadSaved': sReload['saved'],
       'homeSaved': sHome['saved']})
    pg.screenshot(path=str(SHOTS / ('%s-B3-mate-undo.png' % label)))
    return {'dup': dup, 'first': sEnd['losses'], 'second': sEnd2['losses']}


# ════════════════════════════════════════════════════════════════════════
# C. 친구 대전 — 설정 열기·닫기에서 clockHold / resetClocks 경로
# ════════════════════════════════════════════════════════════════════════
def c_1_settings_pause(pg, R, label, netlog, build):
    friend_host(pg, tm='3')
    pg.wait_for_timeout(900)
    s0 = state(pg)
    base = len(netlog)
    pg.click('#settingsBtn'); pg.wait_for_timeout(120)
    sOpen = state(pg)
    pg.wait_for_timeout(1500)
    sHold = state(pg)
    during = netlog[base:]
    n_open = len([x for x in during if x[0] == 'POST'])
    n_get = len([x for x in during if x[0] == 'GET'])
    pg.click('#setClose'); pg.wait_for_timeout(1500)
    sResume = state(pg)
    paused = (sOpen['clockHold'] is True and sHold['clock'] == sOpen['clock'])
    if build == '수정 후':
        # v35(2026-12-17 공정성) — 친구 대전 중에는 설정을 열어도 시계가 멈추지 않고 계속 흐른다
        ok1 = (sOpen['clockHold'] is False and sHold['clockHold'] is False
               and ((sHold['clock']['w'] or 0) <= (sOpen['clock']['w'] or 0) - 1.0)
               and sResume['clockHold'] is False and sResume['over'] is False
               and (sResume['clock']['w'] or 0) < (sHold['clock']['w'] or 0))
    else:
        ok1 = (sOpen['clockHold'] is False and sHold['clock'] != sOpen['clock'])
    R('C1 [%s] 친구 대전 중 설정 열기: clockHold로 지역 시계가 멈추는가' % build, ok1,
      {'game': {'mode': s0['mode'], 'room': s0['netRoomStatus'], 'tm': s0['timerPick'],
                'clock': s0['clock'], 'clk': [s0['clkMe'], s0['clkOpp']]},
       'open': {'clockHold': sOpen['clockHold'], 'clock': sOpen['clock'], 'setVisible': sOpen['setVisible']},
       'after1.5s': {'clockHold': sHold['clockHold'], 'clock': sHold['clock'], 'clk': [sHold['clkMe'], sHold['clkOpp']],
                     'sameAsOpen': sHold['clock'] == sOpen['clock']},
       'requestsWhileOpen': {'post': n_open, 'get': n_get, 'sample': during[:6]},
       'afterClose': {'clockHold': sResume['clockHold'], 'clock': sResume['clock'],
                      'clk': [sResume['clkMe'], sResume['clkOpp']], 'over': sResume['over'],
                      'endVisible': sResume['endVisible']}})
    pg.screenshot(path=str(SHOTS / ('%s-C1-friend-settings-%s.png' % (label, build.replace(' ', '')))))
    return {'paused': paused, 'open': sOpen, 'hold': sHold, 'resume': sResume, 'postOpen': n_open}


def c_2_timer_change(pg, R, label, netlog, build, from_tm='3', to_tm='5'):
    friend_host(pg, tm=from_tm)
    pg.wait_for_timeout(900)
    s0 = state(pg)
    base = len(netlog)
    pg.click('#settingsBtn'); pg.wait_for_timeout(120)
    pg.click('#setTimers .pill[data-tm2="%s"]' % to_tm, force=True); pg.wait_for_timeout(160)
    sCh = state(pg)
    pg.click('#setClose'); pg.wait_for_timeout(600)
    s1 = state(pg)
    posted = [x for x in netlog[base:] if '/api/room/' in x[1] and x[0] == 'POST']
    finish_posted = [x for x in posted if 'finish' in x[1]]
    reset = (sCh['timerPick'] == to_tm and (sCh['clkMeSecs'] or 0) >= 295 and (sCh['clkOppSecs'] or 0) >= 295
             and s1['over'] is False and (s1['clkMeSecs'] or 0) >= 294 and not finish_posted)
    if build == '수정 후':
        # v34 이후 친구 대전 중 시간 변경은 잠긴다 — 버튼 비활성·timerPick 유지·시계 리셋 없음·finish 0
        ok = (sCh['timerPick'] == from_tm and s1['timerPick'] == from_tm
              and not finish_posted and (sCh['clock']['w'] or 0) <= (s0['clock']['w'] or 999)
              and abs((sCh['clock']['b'] or 0) - (s0['clock']['b'] or 0)) <= 0.05
              and s1['over'] is False)
    else:
        ok = (sCh['timerPick'] == to_tm and abs(sCh['clock']['w'] - s0['clock']['w']) <= 1.0
              and abs(sCh['clock']['b'] - s0['clock']['b']) <= 1.0
              and (sCh['clkMeSecs'] or 0) < 190 and not finish_posted)
    R('C2 [%s] 친구 대전 중 %s분→%s분 변경: 잠금 여부·양측 시계 초기화 여부·친구에게 알리는 요청 여부' % (build, from_tm, to_tm),
      ok,
      {'before': {'tm': s0['timerPick'], 'clock': s0['clock'], 'clk': [s0['clkMe'], s0['clkOpp']],
                  'room': s0['netRoomStatus']},
       'afterChange': {'tm': sCh['timerPick'], 'clock': sCh['clock'], 'clk': [sCh['clkMe'], sCh['clkOpp']]},
       'afterClose': {'clock': s1['clock'], 'clk': [s1['clkMe'], s1['clkOpp']], 'over': s1['over'],
                      'endVisible': s1['endVisible'], 'END': s1['END']},
       'postsToRoom': posted, 'finishPosted': bool(finish_posted)})
    pg.screenshot(path=str(SHOTS / ('%s-C2-friend-timer-%s.png' % (label, build.replace(' ', '')))))
    return {'reset': reset, 'change': sCh, 'after': s1, 'finish': bool(finish_posted), 'posted': posted}


def c_3_back_close(pg, R, label, netlog, build):
    friend_host(pg, tm='3')
    pg.wait_for_timeout(800)
    pg.click('#settingsBtn'); pg.wait_for_timeout(150)
    sOpen = state(pg)
    pg.evaluate("() => { try { __navBack(); } catch (e) {} }"); pg.wait_for_timeout(1400)
    sBack = state(pg)
    pg.evaluate("() => { try { __navBack(); } catch (e) {} }"); pg.wait_for_timeout(400)   # 홈으로
    sHome = state(pg)
    ok = (sOpen['setVisible'] and sBack['setVisible'] is False and sBack['over'] is False
          and (sBack['clockHold'] is False) and (sBack['clkMeSecs'] or 0) < (sOpen['clkMeSecs'] or 0)
          and sHome['screen'] == 'home' and sHome['clockHold'] is False and sHome['netCode'] is None)
    R('C3 [%s] 친구 대전 중 설정을 뒤로가기로 닫기 → 시계 재개 · 홈 이동 시 clockHold 해제·방 나가기' % build,
      ok,
      {'open': {'clockHold': sOpen['clockHold'], 'clk': [sOpen['clkMe'], sOpen['clkOpp']]},
       'back': {'setVisible': sBack['setVisible'], 'clockHold': sBack['clockHold'], 'clk': [sBack['clkMe'], sBack['clkOpp']],
                'over': sBack['over']},
       'home': {'screen': sHome['screen'], 'clockHold': sHome['clockHold'], 'netCode': sHome['netCode']}})
    pg.screenshot(path=str(SHOTS / ('%s-C3-friend-back-%s.png' % (label, build.replace(' ', '')))))
    return sBack


def c_4_none_to_timer(pg, R, label, netlog, build):
    friend_host(pg, tm='none')
    pg.wait_for_timeout(900)
    s0 = state(pg)
    base = len(netlog)
    pg.click('#settingsBtn'); pg.wait_for_timeout(130)
    pg.click('#setTimers .pill[data-tm2="5"]', force=True); pg.wait_for_timeout(150)
    sCh = state(pg)
    pg.click('#setClose'); pg.wait_for_timeout(1200)
    s1 = state(pg)
    posted = [x for x in netlog[base:] if '/api/room/' in x[1] and x[0] == 'POST']
    if build == '수정 후':
        # v34 이후 친구 대전 중 시간 변경은 잠긴다 — '없음' 유지·시계 0/0·시간패 없음
        ok = (s0['timerPick'] == 'none' and s0['clkMeHidden'] and s0['clkOppHidden']
              and sCh['timerPick'] == 'none' and sCh['clock'] == {'w': 0, 'b': 0}
              and s1['over'] is False and not s1['endVisible'] and s1['END'] is None
              and not [x for x in posted if 'finish' in x[1]])
    else:
        ok = (sCh['clock'] == {'w': 0, 'b': 0} and s1['over'] is True and bool([x for x in posted if 'finish' in x[1]]))
    R('C4 [%s] 친구 대전(시간 없음) 중 설정에서 5분 선택: 잠금 유지(차단) vs 시계 초기화·즉시 시간패' % build,
      ok,
      {'before': {'tm': s0['timerPick'], 'clock': s0['clock'], 'clkHidden': [s0['clkMeHidden'], s0['clkOppHidden']]},
       'afterChange': {'tm': sCh['timerPick'], 'clock': sCh['clock'], 'clk': [sCh['clkMe'], sCh['clkOpp']],
                       'over': sCh['over'], 'END': sCh['END']},
       'after1.2s': {'over': s1['over'], 'endVisible': s1['endVisible'], 'END': s1['END'],
                     'clk': [s1['clkMe'], s1['clkOpp']]},
       'postsToRoom': posted})
    pg.screenshot(path=str(SHOTS / ('%s-C4-friend-none-%s.png' % (label, build.replace(' ', '')))))
    return {'change': sCh, 'after': s1, 'posted': posted}


# ════════════════════════════════════════════════════════════════════════
def run_build(browser, build, url):
    results, errors_all = [], []

    def R(name, ok, detail=''):
        results.append({'name': name, 'ok': bool(ok), 'detail': detail})
        print(('PASS ' if ok else 'FAIL ') + name)

    def guard(fn, *a, **k):
        try:
            fn(*a, **k)
        except Exception as e:
            R('%s 실행 오류' % fn.__name__, False, '%s\n%s' % (e, traceback.format_exc()[-700:]))

    if build == '수정 후':
        for fn in (a_1_reload_with_settings_open, a_2_reload_after_close, a_3_home_then_resume,
                   b_1_resign_undo, b_2_duplicate, b_3_mate_undo):
            ctx, pg, errs, netlog = newpage(browser, url)
            try:
                guard(fn, pg, R, 'after')
            finally:
                errors_all += errs
                ctx.close()

    for fn in (c_1_settings_pause,):
        ctx, pg, errs, netlog = newpage(browser, url, mock_net=True)
        try:
            guard(fn, pg, R, 'after' if build == '수정 후' else 'before', netlog, build)
        finally:
            errors_all += errs
            ctx.close()

    for fn in (c_2_timer_change, c_4_none_to_timer, c_3_back_close):
        ctx, pg, errs, netlog = newpage(browser, url, mock_net=True)
        try:
            guard(fn, pg, R, 'after' if build == '수정 후' else 'before', netlog, build)
        finally:
            errors_all += errs
            ctx.close()

    return results, errors_all


out = {'after': {}, 'before': {}}
with sync_playwright() as p:
    browser = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for build, url, key in (('수정 후', 'http://127.0.0.1:8841/cat-chess/index.html', 'after'),):
        res, errs = run_build(browser, build, url)
        out[key] = {'build': build, 'results': res, 'errors': errs,
                    'passed': sum(1 for r in res if r['ok']), 'total': len(res)}
    if BEFORE_ROOT.exists():
        res, errs = run_build(browser, '수정 전', 'http://127.0.0.1:8842/cat-chess/index.html')
        out['before'] = {'build': '수정 전', 'results': res, 'errors': errs,
                         'passed': sum(1 for r in res if r['ok']), 'total': len(res)}
    else:
        out['before'] = {'build': '수정 전(비교용 스냅숏 없음)', 'results': [], 'errors': [], 'passed': 0, 'total': 0}
    browser.close()

path = HERE / 'results-followup.json'
path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('\n수정 후 %d/%d · 수정 전 %d/%d -> %s' % (out['after']['passed'], out['after']['total'],
                                                 out['before']['passed'], out['before']['total'], path))
