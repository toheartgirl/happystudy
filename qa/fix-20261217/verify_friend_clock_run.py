#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 — 친구 대전 중 시계 정지 차단 (cat-chess-v35) 실측

  현정님 확정: "친구대전중 정지 안된다고 했자나 그럼 당연히 설정 열때도 안되어야지 공정성!"
    - 친구 대전 대국 중: 설정·도감·룰 창을 열어도 내 시계가 계속 흐른다 (clockHold 차단)
    - 창을 닫을 때 clockLast 재설정으로 시간이 깎이거나 튀지 않는다
    - 창을 연 채 0초가 되면 시간패가 나고, 열려 있던 창은 닫혀 결과 화면을 가리지 않는다
    - AI 대전 · 한 화면 2인 대전은 기존 clockHold(창 보는 동안 시계 멈춤) 유지

  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \\
    python3 verify_friend_clock_run.py
"""
import json, pathlib, threading, http.server, socketserver, functools, traceback

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path('/workspace/work/happystudy')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8852), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

URL = 'http://127.0.0.1:8852/cat-chess/index.html'

STATE = r"""() => {
  const g = (id) => document.getElementById(id);
  const o = (id) => g(id) || {};
  const secs = (t) => { const m = String(t || '').match(/(\d+):(\d+)/); return m ? (+m[1]) * 60 + (+m[2]) : null; };
  const cw = (typeof clock !== 'undefined') ? clock.w : null;
  const cb = (typeof clock !== 'undefined') ? clock.b : null;
  return {
    screen: (typeof screen !== 'undefined') ? screen : null,
    inGame: (typeof inGame !== 'undefined') ? inGame : null,
    mode: (typeof mode !== 'undefined') ? mode : null,
    over: (typeof over !== 'undefined') ? over : null,
    lang: (typeof lang !== 'undefined') ? lang : null,
    timerPick: (typeof timerPick !== 'undefined') ? timerPick : null,
    clockHold: (typeof clockHold !== 'undefined') ? clockHold : null,
    clock: { w: cw, b: cb },
    myClock: (typeof meColor === 'function' && typeof clock !== 'undefined') ? clock[meColor()] : null,
    opClock: (typeof opColor === 'function' && typeof clock !== 'undefined') ? clock[opColor()] : null,
    turn: (typeof st !== 'undefined' && st) ? st.turn : null,
    histLen: (typeof hist !== 'undefined') ? hist.length : null,
    setVisible: !o('setOvl').hidden,
    legendVisible: !o('legendOvl').hidden,
    endVisible: !o('endOvl').hidden,
    gameHidden: o('game').hidden,
    clkMe: o('clkMe').textContent, clkOpp: o('clkOpp').textContent,
    clkMeSecs: secs(o('clkMe').textContent), clkOppSecs: secs(o('clkOpp').textContent),
    clkMeHidden: !!o('clkMe').hidden,
    pillDisabledCount: Array.from(document.querySelectorAll('#setTimers .pill')).filter(b => !!b.disabled).length,
    lockHidden: o('setTimerLock') ? !!o('setTimerLock').hidden : null,
    lockText: o('setTimerLock') ? o('setTimerLock').textContent : null,
    END: (typeof END !== 'undefined' && END) ? { result: END.result, winner: END.winner } : null,
    netCode: (typeof NET !== 'undefined') ? NET.code : null,
  };
}
"""


def newpage(browser, mock_net=False):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', service_workers='block')
    pg = ctx.new_page()
    errors, netlog = [], []

    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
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

    pg.goto(URL, wait_until='load')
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


def start_2p(pg, tm='3'):
    to_home(pg)
    pg.click('#homePick'); pg.wait_for_timeout(200)
    pg.click('.segbtn[data-mode="2p"]'); pg.wait_for_timeout(120)
    pg.click('#timers .pill[data-tm="%s"]' % tm); pg.wait_for_timeout(90)
    pg.click('#startBtn'); pg.wait_for_timeout(220)


def start_ai(pg, diff='easy', first='me', tm='3'):
    to_home(pg)
    pg.click('#homePick'); pg.wait_for_timeout(200)
    pg.click('.segbtn[data-mode="ai"]'); pg.wait_for_timeout(120)
    pg.click('#diffs .pill[data-diff="%s"]' % diff); pg.wait_for_timeout(90)
    pg.click('#firsts .pill[data-first="%s"]' % first); pg.wait_for_timeout(90)
    pg.click('#timers .pill[data-tm="%s"]' % tm); pg.wait_for_timeout(90)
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
    pg.click('#netCreate')
    pg.wait_for_function("() => (typeof NET !== 'undefined') && NET.code !== null", timeout=6000)
    pg.wait_for_timeout(1900)   # 첫 폴링으로 room status 'playing'
    pg.evaluate("() => { try { setLang('ko'); } catch (e) {} }")
    pg.wait_for_timeout(200)


def run_case(fn, browser, R, mock_net):
    ctx, pg, errs, netlog = newpage(browser, mock_net=mock_net)
    try:
        fn(pg, R, netlog)
    except Exception as e:
        R('%s 실행 오류' % fn.__name__, False, '%s\n%s' % (e, traceback.format_exc()[-900:]))
    finally:
        ctx.close()
    return errs


# ── 1. 친구 대전 중 설정 5초: 시계 계속 · 닫을 때 튐 없음 ─────────────────
def v1_friend_settings_clock_runs(pg, R, netlog):
    friend_host(pg, tm='3')
    s0 = state(pg)
    pg.click('#settingsBtn'); pg.wait_for_timeout(200)
    sOpen = state(pg)
    pg.wait_for_timeout(5000)
    sHeld = state(pg)
    shot = SHOTS / 'after-V1-friend-settings-clock-running.png'
    pg.screenshot(path=str(shot))
    pg.click('#setClose'); pg.wait_for_timeout(250)
    sClose = state(pg)
    drop_open = (sOpen['myClock'] if sOpen['myClock'] is not None else 0) - (sHeld['myClock'] or 0)
    jump = abs((sHeld['myClock'] or 0) - (sClose['myClock'] if sClose['myClock'] is not None else 0))
    ok = (s0['mode'] == 'friend' and s0['inGame'] and s0['timerPick'] == '3'
          and sOpen['setVisible'] and sOpen['clockHold'] is False
          and sHeld['setVisible'] and sHeld['clockHold'] is False
          and sHeld['over'] is False and sHeld['endVisible'] is False
          and 4.0 <= drop_open <= 5.9
          and sHeld['clkMeSecs'] is not None and sOpen['clkMeSecs'] is not None
          and sHeld['clkMeSecs'] <= sOpen['clkMeSecs'] - 4
          and jump < 0.7
          and sClose['setVisible'] is False and sClose['clockHold'] is False
          and sClose['over'] is False)
    R('V1 친구 대전(3분) 중 설정 5초 열어 둠: clockHold false 유지 · 내 시계 4.0~5.9초 감소 · 화면 시계도 갱신 · 닫을 때 튐(<0.7초) 없음',
      ok,
      {'game': {'mode': s0['mode'], 'tm': s0['timerPick'], 'clk': [s0['clkMe'], s0['clkOpp']]},
       'open': {'clockHold': sOpen['clockHold'], 'myClock': sOpen['myClock'], 'clkMe': sOpen['clkMe'],
                'lockHidden': sOpen['lockHidden'], 'pillDisabledCount': sOpen['pillDisabledCount']},
       'held5s': {'clockHold': sHeld['clockHold'], 'myClock': sHeld['myClock'], 'clkMe': sHeld['clkMe'],
                  'over': sHeld['over'], 'drop': round(drop_open, 2)},
       'afterClose': {'myClock': sClose['myClock'], 'clkMe': sClose['clkMe'], 'jump': round(jump, 2),
                      'setVisible': sClose['setVisible']},
       'screenshot': str(shot)})


# ── 2. 친구 대전 중 도감 5초: 시계 계속 ──────────────────────────────────
def v2_friend_legend_clock_runs(pg, R, netlog):
    friend_host(pg, tm='3')
    pg.click('#ruleBtn'); pg.wait_for_timeout(200)   # 대국 중 상단 📖 = 냥이 도감(openLegend)
    sOpen = state(pg)
    pg.wait_for_timeout(5000)
    sHeld = state(pg)
    pg.screenshot(path=str(SHOTS / 'after-V2-friend-legend-clock-running.png'))
    pg.click('#legendClose'); pg.wait_for_timeout(220)
    sClose = state(pg)
    drop = (sOpen['myClock'] or 0) - (sHeld['myClock'] or 0)
    jump = abs((sHeld['myClock'] or 0) - (sClose['myClock'] or 0))
    ok = (sOpen['legendVisible'] and sOpen['clockHold'] is False
          and sHeld['legendVisible'] and sHeld['clockHold'] is False
          and sHeld['over'] is False and 4.0 <= drop <= 5.9
          and sHeld['clkMeSecs'] <= (sOpen['clkMeSecs'] or 0) - 4
          and jump < 0.7 and sClose['legendVisible'] is False and sClose['over'] is False)
    R('V2 친구 대전(3분) 중 도감 5초 열어 둠: clockHold false · 내 시계 4.0~5.9초 감소 · 닫을 때 튐 없음',
      ok,
      {'open': {'clockHold': sOpen['clockHold'], 'myClock': sOpen['myClock'], 'clkMe': sOpen['clkMe']},
       'held5s': {'clockHold': sHeld['clockHold'], 'myClock': sHeld['myClock'], 'clkMe': sHeld['clkMe'],
                  'drop': round(drop, 2)},
       'afterClose': {'myClock': sClose['myClock'], 'jump': round(jump, 2)}})


# ── 3. 친구 대전 중 룰 창(openLegendRules) 4초: 시계 계속 ─────────────────
def v3_friend_rules_clock_runs(pg, R, netlog):
    friend_host(pg, tm='3')
    pg.evaluate("() => { try { openLegendRules(); } catch (e) {} }")
    pg.wait_for_timeout(200)
    sOpen = state(pg)
    pg.wait_for_timeout(4000)
    sHeld = state(pg)
    pg.evaluate("() => { try { document.getElementById('legendClose').click(); } catch (e) {} }")
    pg.wait_for_timeout(220)
    sClose = state(pg)
    drop = (sOpen['myClock'] or 0) - (sHeld['myClock'] or 0)
    jump = abs((sHeld['myClock'] or 0) - (sClose['myClock'] or 0))
    ok = (sOpen['legendVisible'] and sOpen['clockHold'] is False
          and sHeld['legendVisible'] and sHeld['clockHold'] is False and sHeld['over'] is False
          and 3.0 <= drop <= 4.9 and jump < 0.7
          and sClose['legendVisible'] is False)
    R('V3 친구 대전(3분) 중 규칙 창 4초 열어 둠: clockHold false · 내 시계 3.0~4.9초 감소 · 닫을 때 튐 없음',
      ok,
      {'open': {'clockHold': sOpen['clockHold'], 'myClock': sOpen['myClock'], 'clkMe': sOpen['clkMe']},
       'held4s': {'clockHold': sHeld['clockHold'], 'myClock': sHeld['myClock'], 'clkMe': sHeld['clkMe'],
                  'drop': round(drop, 2)},
       'afterClose': {'myClock': sClose['myClock'], 'jump': round(jump, 2)}})


# ── 4. 친구 대전 중 설정 열고 폰 뒤로가기: 창 닫힘 + 시계 계속 ────────────
def v4_friend_back_button(pg, R, netlog):
    friend_host(pg, tm='3')
    pg.click('#settingsBtn'); pg.wait_for_timeout(500)
    sOpen = state(pg)
    navDepth = pg.evaluate("() => (history.state && history.state.pnav) || 0")
    pg.go_back(); pg.wait_for_timeout(400)
    alive = True
    try:
        sBack = state(pg)
    except Exception:
        alive = False
        sBack = None
    if not alive:
        R('V4 친구 대전 중 설정 + 폰 뒤로가기: 페이지가 앱 밖으로 나가 버림', False, {'navDepth': navDepth})
        return
    pg.wait_for_timeout(800)
    sAfter = state(pg)
    drop = (sOpen['myClock'] or 0) - (sAfter['myClock'] or 0)
    ok = (sOpen['setVisible'] and navDepth >= 1
          and sBack['setVisible'] is False and sBack['clockHold'] is False
          and sAfter['over'] is False and sAfter['endVisible'] is False
          and 1.0 <= drop <= 2.5 and abs((sBack['myClock'] or 0) - (sAfter['myClock'] or 0)) <= 1.2)
    R('V4 친구 대전 중 설정 열고 폰 뒤로가기: 설정 창만 닫히고 앱 유지 · clockHold false · 시계 계속 · 시간패 없음',
      ok,
      {'open': {'setVisible': sOpen['setVisible'], 'myClock': sOpen['myClock'], 'navDepth': navDepth},
       'afterBack': {'setVisible': sBack['setVisible'], 'clockHold': sBack['clockHold'], 'myClock': sBack['myClock']},
       'after0.8s': {'myClock': sAfter['myClock'], 'over': sAfter['over'], 'drop': round(drop, 2)}})


# ── 5. 친구 대전 중 설정을 연 채 0초: 시간패 + 창 자동 닫힘 ───────────────
def v5_friend_timeout_while_modal(pg, R, netlog):
    friend_host(pg, tm='3')
    pg.evaluate("() => { try { clock[meColor()] = 2.2; clockLast = nowMs(); renderClocks(); } catch (e) {} }")
    pg.wait_for_timeout(200)
    base = len(netlog)
    pg.click('#settingsBtn'); pg.wait_for_timeout(300)
    sOpen = state(pg)
    pg.wait_for_timeout(3400)
    sEnd = state(pg)
    pg.screenshot(path=str(SHOTS / 'after-V5-friend-timeout-while-settings.png'))
    finish = [x for x in netlog[base:] if x[0] == 'POST' and 'finish' in x[1]]
    ok = (sOpen['setVisible'] and sOpen['clockHold'] is False and (sOpen['myClock'] or 0) <= 3
          and sEnd['over'] is True and sEnd['END'] and sEnd['END']['result'] == 'timeout'
          and sEnd['endVisible'] is True and sEnd['setVisible'] is False
          and sEnd['clockHold'] is False and sEnd['myClock'] == 0
          and len(finish) == 1)
    R('V5 친구 대전 중 설정을 연 채 0초 도달: 시계가 흐른 채 시간패 · 결과 창 표시 · 열려 있던 설정창 자동 닫힘 · finish POST 1건',
      ok,
      {'settingsOpen': {'setVisible': sOpen['setVisible'], 'myClock': sOpen['myClock'], 'clkMe': sOpen['clkMe']},
       'afterTimeout': {'over': sEnd['over'], 'END': sEnd['END'], 'endVisible': sEnd['endVisible'],
                        'setVisible': sEnd['setVisible'], 'clkMe': sEnd['clkMe'], 'clockHold': sEnd['clockHold']},
       'finishPosts': finish})


# ── 6. AI 대전 회귀: 창 보는 동안 시계 멈춤 유지 ─────────────────────────
def v6_ai_hold_regression(pg, R, netlog):
    start_ai(pg, diff='easy', first='me', tm='3')
    move(pg, 52, 36)
    pg.wait_for_function("() => hist.length >= 2", timeout=6000)
    pg.wait_for_timeout(300)
    s0 = state(pg)
    pg.click('#settingsBtn'); pg.wait_for_timeout(200)
    sOpen = state(pg)
    pg.wait_for_timeout(3000)
    sHeld = state(pg)
    pg.click('#setClose'); pg.wait_for_timeout(1300)
    sClose = state(pg)
    frozen = abs((sOpen['myClock'] or 0) - (sHeld['myClock'] or 0))
    resumed = (sHeld['myClock'] or 0) - (sClose['myClock'] or 0)
    jump = abs((sOpen['myClock'] or 0) - (sHeld['myClock'] or 0))
    ok = (s0['mode'] == 'ai' and sOpen['setVisible'] and sOpen['clockHold'] is True
          and sHeld['clockHold'] is True and frozen <= 0.05
          and sHeld['clkMeSecs'] == sOpen['clkMeSecs']
          and sClose['clockHold'] is False and 1.0 <= resumed <= 2.0
          and jump <= 0.05 and sClose['over'] is False)
    R('V6 AI 대전 회귀: 설정 여는 동안 clockHold true · 3초간 시계 정지(변화 ≤0.05초) · 닫으면 이어서 감소',
      ok,
      {'open': {'clockHold': sOpen['clockHold'], 'myClock': sOpen['myClock'], 'clkMe': sOpen['clkMe']},
       'held3s': {'clockHold': sHeld['clockHold'], 'myClock': sHeld['myClock'], 'clkMe': sHeld['clkMe'],
                  'frozen': round(frozen, 3)},
       'afterClose': {'clockHold': sClose['clockHold'], 'myClock': sClose['myClock'], 'resumed': round(resumed, 2)}})


# ── 7. 한 화면 2인 회귀: 창 보는 동안 시계 멈춤 유지 ─────────────────────
def v7_2p_hold_regression(pg, R, netlog):
    start_2p(pg, tm='3')
    move(pg, 52, 36); move(pg, 12, 28)
    pg.wait_for_timeout(200)
    s0 = state(pg)
    pg.click('#ruleBtn'); pg.wait_for_timeout(200)
    sOpen = state(pg)
    pg.wait_for_timeout(3000)
    sHeld = state(pg)
    pg.click('#legendClose'); pg.wait_for_timeout(1200)
    sClose = state(pg)
    frozen = abs((sOpen['myClock'] or 0) - (sHeld['myClock'] or 0))
    resumed = (sHeld['myClock'] or 0) - (sClose['myClock'] or 0)
    ok = (s0['mode'] == '2p' and s0['histLen'] == 2 and sOpen['legendVisible']
          and sOpen['clockHold'] is True and sHeld['clockHold'] is True and frozen <= 0.05
          and sHeld['clkMeSecs'] == sOpen['clkMeSecs']
          and sClose['clockHold'] is False and 0.9 <= resumed <= 2.0
          and sClose['over'] is False and sClose['histLen'] == 2)
    R('V7 한 화면 2인 회귀: 도감 여는 동안 clockHold true · 3초간 시계 정지 · 닫으면 이어서 감소 · 수순 유지',
      ok,
      {'start': {'mode': s0['mode'], 'hist': s0['histLen'], 'clk': [s0['clkMe'], s0['clkOpp']]},
       'open': {'clockHold': sOpen['clockHold'], 'myClock': sOpen['myClock'], 'clkMe': sOpen['clkMe']},
       'held3s': {'clockHold': sHeld['clockHold'], 'myClock': sHeld['myClock'], 'frozen': round(frozen, 3)},
       'afterClose': {'clockHold': sClose['clockHold'], 'myClock': sClose['myClock'], 'resumed': round(resumed, 2),
                      'hist': sClose['histLen'], 'over': sClose['over']}})


# ── 8. 친구 대전(시간 없음) 중 설정: 잠금 유지 · 시계 없음 · 시간패 없음 ──
def v8_friend_no_timer(pg, R, netlog):
    friend_host(pg, tm='none')
    s0 = state(pg)
    pg.click('#settingsBtn'); pg.wait_for_timeout(2500)
    sOpen = state(pg)
    pg.click('#setClose'); pg.wait_for_timeout(700)
    s1 = state(pg)
    ok = (s0['mode'] == 'friend' and s0['timerPick'] == 'none' and s0['clkMeHidden']
          and sOpen['setVisible'] and sOpen['clockHold'] is False
          and sOpen['pillDisabledCount'] == 4 and sOpen['lockHidden'] is False
          and '시간을 바꿀 수 없어요' in (sOpen['lockText'] or '')
          and sOpen['clock'] == {'w': 0, 'b': 0}
          and s1['over'] is False and s1['endVisible'] is False and s1['END'] is None)
    R('V8 친구 대전(시간 없음) 중 설정 2.5초: clockHold false · 시간 버튼 4개 잠김 안내 유지 · 시계 0/0 · 시간패 없음',
      ok,
      {'before': {'tm': s0['timerPick'], 'clkHidden': s0['clkMeHidden']},
       'open': {'clockHold': sOpen['clockHold'], 'pillDisabledCount': sOpen['pillDisabledCount'],
                'lockHidden': sOpen['lockHidden'], 'lockText': sOpen['lockText'], 'clock': sOpen['clock']},
       'afterClose': {'over': s1['over'], 'endVisible': s1['endVisible'], 'END': s1['END']}})


results, errors_all = [], []


def R(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name)


with sync_playwright() as p:
    browser = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for fn, mock in ((v1_friend_settings_clock_runs, True), (v2_friend_legend_clock_runs, True),
                     (v3_friend_rules_clock_runs, True), (v4_friend_back_button, True),
                     (v5_friend_timeout_while_modal, True), (v6_ai_hold_regression, False),
                     (v7_2p_hold_regression, False), (v8_friend_no_timer, True)):
        errors_all += run_case(fn, browser, R, mock)
    browser.close()

out = {'build': 'cat-chess-v35 (work/happystudy main + local patch)', 'results': results,
       'errors': errors_all, 'passed': sum(1 for r in results if r['ok']), 'total': len(results)}
(HERE / 'results-friend-clock-run.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('\n%d/%d PASS · 콘솔·페이지 오류 %d건' % (out['passed'], out['total'], len(errors_all)))
for e in errors_all[:5]:
    print('ERR', e)
