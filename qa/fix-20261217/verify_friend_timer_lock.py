#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 — 친구 대전 중 시간 변경 잠금 (cat-chess-v34) 실측

  현정님 결정: "체스 친구대전 중에는 시간 변경 못하게 해"
    - 친구 대전 대국 중: 설정 창의 시간 버튼 disabled + 잠금 안내, setTimerPick 가드
    - 친구 대전 시작 전(준비 화면)에는 시간 선택 유지
    - AI 대전 · 2인 대전은 기존처럼 대국 중 3→5분 변경 · 양측 시계 리셋

  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 verify_friend_timer_lock.py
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
httpd = socketserver.TCPServer(('127.0.0.1', 8851), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

URL = 'http://127.0.0.1:8851/cat-chess/index.html'

STATE = r"""() => {
  const g = (id) => document.getElementById(id);
  const o = (id) => g(id) || {};
  const secs = (t) => { const m = String(t || '').match(/(\d+):(\d+)/); return m ? (+m[1]) * 60 + (+m[2]) : null; };
  const pills = Array.from(document.querySelectorAll('#setTimers .pill')).map(b => ({
    tm: b.getAttribute('data-tm2'), disabled: !!b.disabled, aria: b.getAttribute('aria-disabled'),
    cls: b.className, text: b.textContent
  }));
  const lock = g('setTimerLock');
  return {
    screen: (typeof screen !== 'undefined') ? screen : null,
    inGame: (typeof inGame !== 'undefined') ? inGame : null,
    mode: (typeof mode !== 'undefined') ? mode : null,
    lang: (typeof lang !== 'undefined') ? lang : null,
    over: (typeof over !== 'undefined') ? over : null,
    timerPick: (typeof timerPick !== 'undefined') ? timerPick : null,
    clockHold: (typeof clockHold !== 'undefined') ? clockHold : null,
    clock: { w: (typeof clock !== 'undefined') ? clock.w : null, b: (typeof clock !== 'undefined') ? clock.b : null },
    histLen: (typeof hist !== 'undefined') ? hist.length : null,
    setVisible: !o('setOvl').hidden,
    gameHidden: o('game').hidden,
    clkMe: o('clkMe').textContent, clkOpp: o('clkOpp').textContent,
    clkMeSecs: secs(o('clkMe').textContent), clkOppSecs: secs(o('clkOpp').textContent),
    clkMeHidden: !!o('clkMe').hidden, clkOppHidden: !!o('clkOpp').hidden,
    pills: pills,
    pillDisabledCount: pills.filter(p => p.disabled).length,
    timersBoxClass: o('setTimers').className,
    timersRowClass: o('setTimersRow').className,
    lockHidden: lock ? !!lock.hidden : null,
    lockText: lock ? lock.textContent : null,
    endVisible: !o('endOvl').hidden,
    netCode: (typeof NET !== 'undefined') ? NET.code : null,
    netRoomStatus: (typeof NET !== 'undefined' && NET.room) ? NET.room.status : null,
    END: (typeof END !== 'undefined' && END) ? { result: END.result, winner: END.winner } : null,
    setupTimerDisabled: Array.from(document.querySelectorAll('#timers .pill')).map(b => !!b.disabled),
  };
}"""


def newpage(browser, mock_net=False):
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
    pre = state(pg)
    pg.click('#netCreate')
    pg.wait_for_function("() => (typeof NET !== 'undefined') && NET.code !== null", timeout=6000)
    pg.wait_for_timeout(1900)   # 첫 폴링으로 room status 'playing'
    return pre


def run_case(fn, browser, R, mock_net):
    ctx, pg, errs, netlog = newpage(browser, mock_net=mock_net)
    try:
        fn(pg, R, netlog)
    except Exception as e:
        R('%s 실행 오류' % fn.__name__, False, '%s\n%s' % (e, traceback.format_exc()[-900:]))
    finally:
        ctx.close()
    return errs


# ── 1. 친구 대전 중: 설정 잠금 + 클릭/직접 호출 차단 + POST 0건 ──────────────
def f1_friend_locked(pg, R, netlog):
    pre = friend_host(pg, tm='3')
    pg.wait_for_timeout(800)
    pg.evaluate("() => { try { setLang('ko'); } catch (e) {} }")
    pg.wait_for_timeout(300)
    s0 = state(pg)
    base = len(netlog)
    pg.click('#settingsBtn'); pg.wait_for_timeout(160)
    sOpen = state(pg)
    # 1) 실제 포인터 클릭 시도 (disabled라 클릭이 막힘) — Playwright force + JS dispatch 둘 다
    pg.click('#setTimers .pill[data-tm2="5"]', force=True); pg.wait_for_timeout(160)
    sClick = state(pg)
    # 2) JS로 click 이벤트 강제 발생
    pg.evaluate("() => { const b=document.querySelector('#setTimers .pill[data-tm2=\"5\"]'); b.dispatchEvent(new MouseEvent('click',{bubbles:true})); }")
    pg.wait_for_timeout(160)
    sEvent = state(pg)
    # 3) 처리 함수 직접 호출
    pg.evaluate("() => { try { setTimerPick('5'); } catch(e) {} }")
    pg.wait_for_timeout(120)
    sDirect = state(pg)
    # 'none'으로도 시도
    pg.evaluate("() => { try { setTimerPick('none'); } catch(e) {} }")
    pg.wait_for_timeout(120)
    sDirect2 = state(pg)
    shot = SHOTS / 'after-F1-friend-settings-locked.png'
    pg.screenshot(path=str(shot))
    # 닫고 시계가 계속 흐르는지
    pg.click('#setClose'); pg.wait_for_timeout(1400)
    sAfter = state(pg)
    posted = [x for x in netlog[base:] if x[0] == 'POST' and '/api/room/' in x[1]]
    finish_posted = [x for x in posted if 'finish' in x[1]]

    p5 = [p for p in sOpen['pills'] if p['tm'] == '5'][0]
    ok = (pre['timerPick'] == '3' and pre['setupTimerDisabled'] == [False, False, False, False]
          and s0['mode'] == 'friend' and s0['inGame'] and s0['timerPick'] == '3'
          and sOpen['setVisible'] and sOpen['pillDisabledCount'] == 4
          and all(p['aria'] == 'true' for p in sOpen['pills'])
          and 'locked' in sOpen['timersBoxClass'] and 'locked' in sOpen['timersRowClass']
          and sOpen['lockHidden'] is False and '친구 대전 중에는 시간을 바꿀 수 없어요' in (sOpen['lockText'] or '')
          and p5['cls'] == 'pill'  # 5분은 active 아님(3분이 active)
          and [p for p in sOpen['pills'] if p['tm'] == '3'][0]['cls'].endswith(' active')
          and sClick['timerPick'] == '3' and sEvent['timerPick'] == '3'
          and sDirect['timerPick'] == '3' and sDirect2['timerPick'] == '3'
          # v35(2026-12-17 '공정성' 결정): 친구 대전 중에는 설정을 열어도 시계가 계속 흐른다
          and sOpen['clockHold'] is False
          and sDirect['clock']['w'] < sOpen['clock']['w'] - 0.2
          and sAfter['over'] is False and sAfter['endVisible'] is False
          and sAfter['clkMeSecs'] is not None and sAfter['clkMeSecs'] < (sOpen['clkMeSecs'] or 0) + 1
          and sAfter['clkMeSecs'] <= (sOpen['clkMeSecs'] or 0)
          and not finish_posted and len(posted) == 0)
    R('F1 친구 대전 중 설정: 시간 버튼 4개 disabled·잠금 안내·잠금 스타일, 클릭/이벤트/setTimerPick 직접 호출 모두 차단, 방 API POST 0건, 열어 둔 동안 시계 계속(v35)·닫은 뒤 시계 계속',
      ok,
      {'preSetup': {'tm': pre['timerPick'], 'setupTimerDisabled': pre['setupTimerDisabled']},
       'game': {'mode': s0['mode'], 'inGame': s0['inGame'], 'tm': s0['timerPick'], 'room': s0['netRoomStatus'],
                'clk': [s0['clkMe'], s0['clkOpp']]},
       'settingsOpen': {'tm': sOpen['timerPick'], 'pills': sOpen['pills'], 'boxClass': sOpen['timersBoxClass'],
                        'rowClass': sOpen['timersRowClass'], 'lockHidden': sOpen['lockHidden'], 'lockText': sOpen['lockText'],
                        'clockHold': sOpen['clockHold'], 'clock': sOpen['clock'], 'clk': [sOpen['clkMe'], sOpen['clkOpp']]},
       'afterClick': {'tm': sClick['timerPick'], 'clock': sClick['clock'], 'clk': [sClick['clkMe'], sClick['clkOpp']]},
       'afterClickEvent': {'tm': sEvent['timerPick'], 'clock': sEvent['clock']},
       'afterDirect5': {'tm': sDirect['timerPick'], 'clock': sDirect['clock'], 'clk': [sDirect['clkMe'], sDirect['clkOpp']]},
       'afterDirectNone': {'tm': sDirect2['timerPick'], 'clock': sDirect2['clock']},
       'afterClose1.4s': {'tm': sAfter['timerPick'], 'clk': [sAfter['clkMe'], sAfter['clkOpp']], 'over': sAfter['over'],
                          'endVisible': sAfter['endVisible']},
       'roomPosts': posted, 'finishPosted': bool(finish_posted), 'screenshot': str(shot)})


# ── 2. 친구 대전(시간 없음) 중 5분 시도 차단 ──────────────────────────────
def f2_friend_none_locked(pg, R, netlog):
    friend_host(pg, tm='none')
    pg.wait_for_timeout(700)
    s0 = state(pg)
    base = len(netlog)
    pg.click('#settingsBtn'); pg.wait_for_timeout(150)
    sOpen = state(pg)
    pg.click('#setTimers .pill[data-tm2="5"]', force=True); pg.wait_for_timeout(120)
    pg.evaluate("() => { try { setTimerPick('5'); } catch(e) {} }"); pg.wait_for_timeout(120)
    sCh = state(pg)
    pg.click('#setClose'); pg.wait_for_timeout(1300)
    s1 = state(pg)
    posted = [x for x in netlog[base:] if x[0] == 'POST' and '/api/room/' in x[1]]
    ok = (s0['timerPick'] == 'none' and s0['clkMeHidden'] and s0['clkOppHidden']
          and sOpen['pillDisabledCount'] == 4 and sOpen['lockHidden'] is False
          and sCh['timerPick'] == 'none' and sCh['clock'] == {'w': 0, 'b': 0}
          and s1['over'] is False and s1['endVisible'] is False and s1['END'] is None
          and len(posted) == 0)
    R('F2 친구 대전(시간 없음) 중 설정에서 5분 선택 시도: 차단·시계 0 유지·시간패 없음·방 API POST 0건',
      ok,
      {'before': {'tm': s0['timerPick'], 'clkHidden': [s0['clkMeHidden'], s0['clkOppHidden']]},
       'open': {'pillDisabledCount': sOpen['pillDisabledCount'], 'lockHidden': sOpen['lockHidden']},
       'afterAttempt': {'tm': sCh['timerPick'], 'clock': sCh['clock'], 'clk': [sCh['clkMe'], sCh['clkOpp']]},
       'afterClose': {'over': s1['over'], 'endVisible': s1['endVisible'], 'END': s1['END']},
       'roomPosts': posted})
    pg.screenshot(path=str(SHOTS / 'after-F2-friend-none-locked.png'))


# ── 3. 친구 대전 시작 전(준비 화면) 시간 선택은 유지 ──────────────────────
def f3_friend_prestart(pg, R, netlog):
    to_home(pg)
    pg.click('#homeNet'); pg.wait_for_timeout(250)
    try:
        pg.wait_for_function("() => (typeof NET !== 'undefined') && NET.available === true", timeout=5000)
    except Exception:
        pass
    sBefore = state(pg)
    pg.click('#timers .pill[data-tm="5"]'); pg.wait_for_timeout(120)
    sPick = state(pg)
    pg.click('#netCreate')
    pg.wait_for_function("() => (typeof NET !== 'undefined') && NET.code !== null", timeout=6000)
    pg.wait_for_timeout(1900)
    sGame = state(pg)
    pg.click('#settingsBtn'); pg.wait_for_timeout(160)
    sOpen = state(pg)
    ok = (sBefore['setupTimerDisabled'] == [False, False, False, False] and sBefore['timerPick'] == 'none'
          and sPick['timerPick'] == '5'
          and sGame['mode'] == 'friend' and sGame['inGame'] and sGame['timerPick'] == '5'
          and sOpen['pillDisabledCount'] == 4 and sOpen['lockHidden'] is False
          and [p for p in sOpen['pills'] if p['tm'] == '5'][0]['cls'].endswith(' active')
          and (sOpen['clkMeSecs'] or 0) >= 295)
    R('F3 친구 대전 시작 전 준비 화면: 시간 5분 선택 가능 → 방 만들고 대국 중 설정은 잠김(5분 active 유지)',
      ok,
      {'setupBefore': {'tm': sBefore['timerPick'], 'disabled': sBefore['setupTimerDisabled']},
       'setupAfterPick': {'tm': sPick['timerPick']},
       'game': {'tm': sGame['timerPick'], 'mode': sGame['mode'], 'clk': [sGame['clkMe'], sGame['clkOpp']]},
       'settingsOpen': {'pillDisabledCount': sOpen['pillDisabledCount'], 'lockHidden': sOpen['lockHidden'],
                        'pills': sOpen['pills'], 'clk': [sOpen['clkMe'], sOpen['clkOpp']]}})
    pg.screenshot(path=str(SHOTS / 'after-F3-friend-prestart-5min.png'))


# ── 4. AI 대전: 기존처럼 3→5분 변경·양측 리셋 ───────────────────────────
def f4_ai_regression(pg, R, netlog):
    start_ai(pg, diff='easy', first='me', tm='3')
    move(pg, 52, 36)
    pg.wait_for_function("() => hist.length >= 2", timeout=5000)
    pg.wait_for_timeout(150)
    s0 = state(pg)
    pg.click('#settingsBtn'); pg.wait_for_timeout(160)
    sOpen = state(pg)
    pg.click('#setTimers .pill[data-tm2="5"]'); pg.wait_for_timeout(160)
    sCh = state(pg)
    pg.click('#setClose'); pg.wait_for_timeout(900)
    s1 = state(pg)
    ok = (s0['mode'] == 'ai' and s0['timerPick'] == '3'
          and sOpen['pillDisabledCount'] == 0 and sOpen['lockHidden'] is True
          and 'locked' not in sOpen['timersBoxClass'] and all(p['aria'] == 'false' for p in sOpen['pills'])
          and sCh['timerPick'] == '5' and (sCh['clkMeSecs'] or 0) >= 299 and (sCh['clkOppSecs'] or 0) >= 299
          and [p for p in sCh['pills'] if p['tm'] == '5'][0]['cls'].endswith(' active')
          and s1['timerPick'] == '5' and s1['over'] is False
          and (s1['clkMeSecs'] or 0) <= 300 and (s1['clkMeSecs'] or 0) >= 295)
    R('F4 AI 대전 중 설정: 잠금 없음(버튼 활성) · 3→5분 변경 · 양측 05:00 리셋 · 닫은 뒤 감소',
      ok,
      {'start': {'tm': s0['timerPick'], 'clk': [s0['clkMe'], s0['clkOpp']]},
       'open': {'pillDisabledCount': sOpen['pillDisabledCount'], 'lockHidden': sOpen['lockHidden'], 'boxClass': sOpen['timersBoxClass']},
       'afterChange': {'tm': sCh['timerPick'], 'clk': [sCh['clkMe'], sCh['clkOpp']], 'clock': sCh['clock']},
       'afterClose': {'tm': s1['timerPick'], 'clk': [s1['clkMe'], s1['clkOpp']], 'over': s1['over']}})
    pg.screenshot(path=str(SHOTS / 'after-F4-ai-5min.png'))


# ── 5. 한 화면 2인: 기존처럼 3→5분 변경·양측 리셋 ───────────────────────
def f5_2p_regression(pg, R, netlog):
    start_2p(pg, tm='3')
    move(pg, 52, 36); move(pg, 12, 28)
    s0 = state(pg)
    pg.click('#settingsBtn'); pg.wait_for_timeout(160)
    sOpen = state(pg)
    pg.click('#setTimers .pill[data-tm2="5"]'); pg.wait_for_timeout(160)
    sCh = state(pg)
    pg.click('#setClose'); pg.wait_for_timeout(900)
    s1 = state(pg)
    ok = (s0['mode'] == '2p' and s0['timerPick'] == '3' and s0['histLen'] == 2
          and sOpen['pillDisabledCount'] == 0 and sOpen['lockHidden'] is True
          and sCh['timerPick'] == '5' and (sCh['clkMeSecs'] or 0) >= 299 and (sCh['clkOppSecs'] or 0) >= 299
          and s1['timerPick'] == '5' and s1['over'] is False and s1['histLen'] == 2
          and (s1['clkMeSecs'] or 0) <= 300 and (s1['clkMeSecs'] or 0) >= 295
          and (s1['clkOppSecs'] or 0) <= 300 and (s1['clkOppSecs'] or 0) >= 295)
    R('F5 한 화면 2인 대국 중 설정: 잠금 없음 · 3→5분 변경 · 양측 05:00 리셋 · 닫은 뒤 감소 · 수순 유지',
      ok,
      {'start': {'tm': s0['timerPick'], 'clk': [s0['clkMe'], s0['clkOpp']], 'hist': s0['histLen']},
       'open': {'pillDisabledCount': sOpen['pillDisabledCount'], 'lockHidden': sOpen['lockHidden']},
       'afterChange': {'tm': sCh['timerPick'], 'clk': [sCh['clkMe'], sCh['clkOpp']], 'clock': sCh['clock']},
       'afterClose': {'tm': s1['timerPick'], 'clk': [s1['clkMe'], s1['clkOpp']], 'over': s1['over'], 'hist': s1['histLen']}})
    pg.screenshot(path=str(SHOTS / 'after-F5-2p-5min.png'))


# ── 6. 영어 모드: 잠금 안내 문구 번역 ─────────────────────────────────────
def f6_english_note(pg, R, netlog):
    friend_host(pg, tm='3')
    pg.wait_for_timeout(700)
    pg.evaluate("() => { try { setLang('en'); } catch (e) {} }")
    pg.wait_for_timeout(300)
    pg.click('#settingsBtn'); pg.wait_for_timeout(200)
    sEn = state(pg)
    pg.screenshot(path=str(SHOTS / 'after-F6-friend-locked-en.png'))
    pg.evaluate("() => { try { setLang('ko'); } catch (e) {} }")
    pg.wait_for_timeout(250)
    sKo = state(pg)
    ok = (sEn['lockHidden'] is False and sEn['lockText'] == "🔒 You can't change the time during a Friend Battle"
          and 'pills locked' == sEn['timersBoxClass']
          and sKo['lockHidden'] is False and '친구 대전 중에는 시간을 바꿀 수 없어요' in (sKo['lockText'] or ''))
    R('F6 친구 대전 중 설정 잠금 안내 문구: 영어 모드 번역 · 한국어 복귀 모두 정상',
      ok, {'en': {'lockText': sEn['lockText'], 'boxClass': sEn['timersBoxClass'], 'pillDisabledCount': sEn['pillDisabledCount']},
           'ko': {'lockText': sKo['lockText']}})


results, errors_all = [], []


def R(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name)


with sync_playwright() as p:
    browser = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    for fn, mock in ((f1_friend_locked, True), (f2_friend_none_locked, True), (f3_friend_prestart, True),
                     (f4_ai_regression, False), (f5_2p_regression, False), (f6_english_note, True)):
        errors_all += run_case(fn, browser, R, mock)
    browser.close()

out = {'build': 'cat-chess-v34 (work/happystudy main + local patch)', 'results': results, 'errors': errors_all,
       'passed': sum(1 for r in results if r['ok']), 'total': len(results)}
(HERE / 'results-friend-timer-lock.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('\n%d/%d PASS · 콘솔·페이지 오류 %d건' % (out['passed'], out['total'], len(errors_all)))
for e in errors_all[:5]:
    print('ERR', e)
