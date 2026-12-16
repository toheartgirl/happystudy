#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 Issue #4 검증 — P1-1 · P1-2 · P1-3 · P2-4 + 회귀(체크메이트·캐슬링·무르기)

  Playwright Chromium · 390×844 모바일 · 로컬 정적 서버

  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 qa/fix-20261216/verify_cat_chess.py [--out=results.json] [--shots=shots] [--prefix=after]
"""
import os, sys, json, pathlib, threading, http.server, socketserver, functools, traceback

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get('VERIFY_ROOT', str(HERE.parents[1])))   # 기본: work/happystudy
PORT = int(os.environ.get('VERIFY_PORT', '8822'))
URL = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT

OUT = HERE / 'results-cat-chess.json'
SHOTS = HERE / 'shots'
PREFIX = 'after'
for a in sys.argv[1:]:
    if a.startswith('--out='): OUT = HERE / a.split('=', 1)[1]
    if a.startswith('--shots='): SHOTS = HERE / a.split('=', 1)[1]
    if a.startswith('--prefix='): PREFIX = a.split('=', 1)[1]
SHOTS.mkdir(parents=True, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

results, errors = [], []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:600]))


STATE = """() => {
  const g = (id) => document.getElementById(id);
  const o = (id) => g(id) || {};
  const secs = (t) => { const m = String(t || '').match(/(\\d+):(\\d+)/); return m ? (+m[1]) * 60 + (+m[2]) : null; };
  return {
    screen: (typeof screen !== 'undefined') ? screen : null,
    inGame: (typeof inGame !== 'undefined') ? inGame : null,
    mode: (typeof mode !== 'undefined') ? mode : null,
    over: (typeof over !== 'undefined') ? over : null,
    thinking: (typeof thinking !== 'undefined') ? thinking : null,
    myColor: (typeof myColor !== 'undefined') ? myColor : null,
    timerPick: (typeof timerPick !== 'undefined') ? timerPick : null,
    clock: { w: (typeof clock !== 'undefined') ? clock.w : null, b: (typeof clock !== 'undefined') ? clock.b : null },
    turn: (typeof st !== 'undefined') ? st.turn : null,
    histLen: (typeof hist !== 'undefined') ? hist.length : null,
    overVisible: !o('endOvl').hidden,
    setVisible: !o('setOvl').hidden,
    homeResumeHidden: o('homeResume').hidden,
    resumeHidden: o('resumeBtn').hidden,
    gameHidden: o('game').hidden,
    homeHidden: o('home').hidden,
    setupHidden: o('setup').hidden,
    clkMe: o('clkMe').textContent, clkOpp: o('clkOpp').textContent,
    clkMeSecs: secs(o('clkMe').textContent), clkOppSecs: secs(o('clkOpp').textContent),
    clkMeHidden: o('clkMe').hidden, clkOppHidden: o('clkOpp').hidden,
    losses: localStorage.getItem('catchess_losses'),
    wins: localStorage.getItem('catchess_wins'),
    draws: localStorage.getItem('catchess_draws'),
    first_ai: localStorage.getItem('catchess_first_ai'),
    timerSaved: localStorage.getItem('catchess_timer'),
    saved: localStorage.getItem('catchess_state'),
    END: (typeof END !== 'undefined' && END) ? { result: END.result, winner: END.winner, count: END.count } : null,
    hasSaved: (typeof hasSavedGame === 'function') ? hasSavedGame() : null,
    cast: (typeof st !== 'undefined') ? { wK: st.cast.wK, wQ: st.cast.wQ, bK: st.cast.bK, bQ: st.cast.bQ } : null,
    p62: (typeof st !== 'undefined' && st.b[62]) ? st.b[62].t + st.b[62].c : null,
    p61: (typeof st !== 'undefined' && st.b[61]) ? st.b[61].t + st.b[61].c : null,
  };
}"""


def newpage(browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', service_workers='block')
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(500)
    pg.evaluate("() => { try { localStorage.clear(); } catch (e) {} }")
    pg.reload(wait_until='load'); pg.wait_for_timeout(600)
    return ctx, pg


def to_home(pg):
    if not pg.evaluate("() => document.getElementById('titleScreen').hidden"):
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
    elif pg.evaluate("() => document.getElementById('home').hidden"):
        pg.evaluate("() => { try { goHome(); } catch (e) {} }"); pg.wait_for_timeout(250)
    if not pg.evaluate("() => document.getElementById('home').hidden"):
        return
    pg.evaluate("() => { try { goHome(); } catch (e) {} }"); pg.wait_for_timeout(250)


def state(pg):
    return pg.evaluate(STATE)


def move(pg, frm, to):
    pg.click('#board .sq[data-i="%d"]' % frm); pg.wait_for_timeout(70)
    pg.click('#board .sq[data-i="%d"]' % to); pg.wait_for_timeout(140)


def start_ai(pg, diff='easy', first='opp'):
    to_home(pg)
    pg.click('#homePick'); pg.wait_for_timeout(200)
    pg.click('.segbtn[data-mode="ai"]'); pg.wait_for_timeout(120)
    pg.click('#diffs .pill[data-diff="%s"]' % diff); pg.wait_for_timeout(80)
    pg.click('#firsts .pill[data-first="%s"]' % first); pg.wait_for_timeout(80)
    pg.click('#startBtn'); pg.wait_for_timeout(200)


def start_2p(pg, tm=None):
    to_home(pg)
    pg.click('#homePick'); pg.wait_for_timeout(200)
    pg.click('.segbtn[data-mode="2p"]'); pg.wait_for_timeout(120)
    if tm is not None:
        pg.click('#timers .pill[data-tm="%s"]' % tm); pg.wait_for_timeout(80)
    pg.click('#startBtn'); pg.wait_for_timeout(200)


with sync_playwright() as p:
    browser = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])

    # ══ P1-1: AI 선공 선택 → 기권 → 새 게임 → AI가 다시 선공해야 한다 ══════════════
    def p1_1():
        ctx, pg = newpage(browser)
        try:
            start_ai(pg, diff='easy', first='opp')
            pg.wait_for_function("() => hist.length >= 1", timeout=5000)
            pg.wait_for_timeout(120)
            s1 = state(pg)
            pg.click('#resignBtn'); pg.wait_for_timeout(300)
            s2 = state(pg)
            pg.click('#endNew'); pg.wait_for_timeout(120)
            try:
                pg.wait_for_function("() => hist.length >= 1", timeout=3500)
            except Exception:
                pass
            pg.wait_for_timeout(200)
            s3 = state(pg)
            ok = (s1['first_ai'] == 'opp' and s1['histLen'] >= 1 and s1['turn'] == 'b'
                  and s2['overVisible'] and s3['over'] is False and s3['histLen'] >= 1
                  and s3['turn'] == s3['myColor'] and not s3['overVisible'])
            chk('P1-1 AI 선공 → 기권 → 새 게임: AI가 다시 선공수를 둔다',
                ok, {'start': {'hist': s1['histLen'], 'turn': s1['turn'], 'my': s1['myColor']},
                     'endVisible': s2['overVisible'],
                     'afterNew': {'hist': s3['histLen'], 'turn': s3['turn'], 'my': s3['myColor'],
                                  'over': s3['over'], 'thinking': s3['thinking'], 'endVisible': s3['overVisible']}})
            pg.screenshot(path=str(SHOTS / ('%s-p1-1-ai-first-newgame.png' % PREFIX)))
        finally:
            ctx.close()

    # ══ P1-2: 2인 대국 중 설정에서 3분 선택 → 닫기 → 즉시 00:00 시간패 없음 ════════
    def p1_2():
        ctx, pg = newpage(browser)
        try:
            start_2p(pg, tm=None)
            move(pg, 52, 36)   # e2-e4
            move(pg, 12, 28)   # e7-e5
            s0 = state(pg)
            pg.click('#settingsBtn'); pg.wait_for_timeout(150)
            sOpen = state(pg)
            pg.click('#setTimers .pill[data-tm2="3"]'); pg.wait_for_timeout(120)
            pg.click('#setClose'); pg.wait_for_timeout(800)
            s1 = state(pg)
            ok = (s0['histLen'] == 2 and s0['timerPick'] == 'none' and sOpen['setVisible']
                  and s1['over'] is False and not s1['overVisible']
                  and s1['timerPick'] == '3' and s1['timerSaved'] == '3'
                  and not s1['clkMeHidden'] and not s1['clkOppHidden']
                  and s1['clkMeSecs'] is not None and s1['clkMeSecs'] >= 175
                  and s1['clkOppSecs'] is not None and s1['clkOppSecs'] >= 175
                  and s1['clock']['w'] >= 175 and s1['clock']['b'] >= 175)
            chk('P1-2 2인 대국 중 시간 없음→3분 변경·닫기: 즉시 시간패 없이 양측 3분으로 계속',
                ok, {'before': {'hist': s0['histLen'], 'tm': s0['timerPick'], 'clock': s0['clock']},
                     'after': {'over': s1['over'], 'endVisible': s1['overVisible'], 'tm': s1['timerPick'],
                               'clkMe': s1['clkMe'], 'clkOpp': s1['clkOpp'], 'clock': s1['clock']}})
            pg.screenshot(path=str(SHOTS / ('%s-p1-2-timer-3min.png' % PREFIX)))
            if s1['over']:
                results.append({'name': 'P1-2 대국 중 3분→5분 변경: 양측 5분으로 초기화·계속', 'ok': False, 'detail': '게임이 이미 시간패로 끝나 진행 불가'})
                results.append({'name': 'P1-2 대국 중 없음 선택: 시계 숨김·시간패 없음', 'ok': False, 'detail': '게임이 이미 시간패로 끝나 진행 불가'})
                return
            # 대국 중 3분 → 5분 변경도 양측 초기화되어 적용되는지
            pg.click('#settingsBtn'); pg.wait_for_timeout(120)
            pg.click('#setTimers .pill[data-tm2="5"]'); pg.wait_for_timeout(100)
            pg.click('#setClose'); pg.wait_for_timeout(300)
            s2 = state(pg)
            chk('P1-2 대국 중 3분→5분 변경: 양측 5분으로 초기화·계속',
                s2['over'] is False and not s2['overVisible'] and s2['timerPick'] == '5'
                and s2['clkMeSecs'] >= 295 and s2['clkOppSecs'] >= 295, s2)
            # 대국 중 5분 → 없음: 시계 숨김·시간패 없음
            pg.click('#settingsBtn'); pg.wait_for_timeout(120)
            pg.click('#setTimers .pill[data-tm2="none"]'); pg.wait_for_timeout(100)
            pg.click('#setClose'); pg.wait_for_timeout(300)
            s3 = state(pg)
            chk('P1-2 대국 중 없음 선택: 시계 숨김·시간패 없음',
                s3['over'] is False and not s3['overVisible'] and s3['timerPick'] == 'none'
                and s3['clkMeHidden'] and s3['clkOppHidden'], s3)
        finally:
            ctx.close()

    # ══ P1-3: AI 기권 → 홈 → 새로고침 → 이어서 두기 → 기권 시 패배 중복 증가 없음 ═══
    def p1_3():
        ctx, pg = newpage(browser)
        try:
            start_ai(pg, diff='easy', first='me')
            move(pg, 52, 36)   # e2-e4
            pg.wait_for_function("() => hist.length >= 2", timeout=4000)
            pg.wait_for_timeout(120)
            pg.click('#resignBtn'); pg.wait_for_timeout(320)
            sEnd = state(pg)
            pg.click('#endSetup'); pg.wait_for_timeout(320)   # 홈으로
            sHome = state(pg)
            pg.reload(wait_until='load'); pg.wait_for_timeout(600)
            to_home(pg); pg.wait_for_timeout(200)
            sReload = state(pg)
            pg.screenshot(path=str(SHOTS / ('%s-p1-3-home-after-reload.png' % PREFIX)))
            resumed = False
            if not sReload['homeResumeHidden'] and not sReload['resumeHidden']:
                # 이어서 두기가 보이면 눌러서 다시 기권 (버그 재현 경로)
                if not sReload['homeHidden'] and not sReload['homeResumeHidden']:
                    pg.click('#homeResume')
                else:
                    pg.click('#resumeBtn')
                pg.wait_for_timeout(350)
                resumed = True
                pg.click('#resignBtn'); pg.wait_for_timeout(320)
            else:
                pg.evaluate("() => { try { resumeGame(); } catch (e) {} }")
                pg.wait_for_timeout(250)
            sAfter = state(pg)
            ok = (sEnd['losses'] == '1' and sHome['losses'] == '1'
                  and sReload['homeResumeHidden'] is True and sReload['hasSaved'] is False
                  and sReload['losses'] == '1'
                  and sAfter['losses'] == '1' and sAfter['homeHidden'] is False
                  and sAfter['gameHidden'] is True)
            chk('P1-3 기권→홈→새로고침: 이어서 두기 숨김·다시 기권해도 패배 1 유지',
                ok, {'end': {'losses': sEnd['losses'], 'endVisible': sEnd['overVisible']},
                     'home': {'losses': sHome['losses'], 'resumeHidden': sHome['homeResumeHidden'], 'saved': (sHome['saved'] or '')[-80:]},
                     'reload': {'resumeHidden': sReload['homeResumeHidden'], 'hasSaved': sReload['hasSaved'], 'losses': sReload['losses']},
                     'resumed': resumed, 'after': {'losses': sAfter['losses'], 'homeHidden': sAfter['homeHidden'], 'gameHidden': sAfter['gameHidden']}})
            pg.screenshot(path=str(SHOTS / ('%s-p1-3-final.png' % PREFIX)))
        finally:
            ctx.close()

    # ══ P2-4: 2인 3분 대국 중 흑 2:52에 새로고침 → 이어서 두기: 시간 유지 ═══════════
    def p2_4():
        ctx, pg = newpage(browser)
        try:
            start_2p(pg, tm='3')
            move(pg, 52, 36)   # e2-e4 → 흑 차례, 흑 시계가 흐른다
            try:
                pg.wait_for_function("() => document.getElementById('clkOpp').textContent === '02:52'", timeout=15000)
            except Exception:
                pass
            sBefore = state(pg)
            pg.screenshot(path=str(SHOTS / ('%s-p2-4-before-reload.png' % PREFIX)))
            pg.reload(wait_until='load'); pg.wait_for_timeout(600)
            to_home(pg); pg.wait_for_timeout(200)
            sHome = state(pg)
            if not sHome['homeResumeHidden']:
                pg.click('#homeResume')
            else:
                pg.click('#homePick'); pg.wait_for_timeout(200)
                pg.click('#resumeBtn')
            pg.wait_for_timeout(360)
            sAfter = state(pg)
            ok = (sBefore['clkOppSecs'] == 172 and sHome['homeResumeHidden'] is False
                  and sAfter['screen'] == 'game' and sAfter['timerPick'] == '3'
                  and sAfter['over'] is False and sAfter['histLen'] == 1
                  and sAfter['clkOppSecs'] is not None
                  and 171 <= sAfter['clkOppSecs'] <= sBefore['clkOppSecs']
                  and sAfter['clock']['b'] <= 173.0)
            chk('P2-4 3분 대국 흑 02:52 새로고침→이어서 두기: 남은 시간 유지(증가 없음)',
                ok, {'before': {'clkMe': sBefore['clkMe'], 'clkOpp': sBefore['clkOpp'], 'clock': sBefore['clock']},
                     'home': {'resumeHidden': sHome['homeResumeHidden']},
                     'after': {'clkMe': sAfter['clkMe'], 'clkOpp': sAfter['clkOpp'], 'clock': sAfter['clock'],
                               'hist': sAfter['histLen'], 'tm': sAfter['timerPick'], 'over': sAfter['over']}})
            pg.screenshot(path=str(SHOTS / ('%s-p2-4-after-resume.png' % PREFIX)))
        finally:
            ctx.close()

    # ══ 회귀: 대국 중 설정을 뒤로가기로 닫아도 시계·게임이 계속되는지 ═════════════
    def reg_settings_back():
        ctx, pg = newpage(browser)
        try:
            start_2p(pg, tm='3')
            move(pg, 52, 36)   # e2-e4 → 흑 차례
            pg.click('#settingsBtn'); pg.wait_for_timeout(200)
            s0 = state(pg)
            pg.evaluate("() => { try { __navBack(); } catch (e) {} }")
            pg.wait_for_timeout(1300)
            s1 = state(pg)
            ok = (s0['setVisible'] is True and s1['setVisible'] is False
                  and s1['over'] is False and not s1['overVisible']
                  and s1['clkOppSecs'] is not None and s1['clkOppSecs'] < 180)
            chk('회귀 대국 중 설정 뒤로가기 닫기: 시계 멈춘 채 남지 않고 계속 흐름', ok,
                {'open': {'setVisible': s0['setVisible'], 'clkOpp': s0['clkOpp']},
                 'after': {'setVisible': s1['setVisible'], 'over': s1['over'], 'clkOpp': s1['clkOpp']}})
        finally:
            ctx.close()

    # ══ 회귀: 체크메이트 ═════════════════════════════════════════════
    def reg_mate():
        ctx, pg = newpage(browser)
        try:
            to_home(pg)
            pg.click('#home2p'); pg.wait_for_timeout(250)
            move(pg, 53, 45)   # f2-f3
            move(pg, 12, 28)   # e7-e5
            move(pg, 54, 38)   # g2-g4
            move(pg, 3, 39)    # d8-h4 #
            s = state(pg)
            ok = (s['over'] is True and s['overVisible'] and s['END'] and s['END']['result'] == 'mate'
                  and s['END']['winner'] == 'b')
            chk('회귀 체크메이트: foolish mate → mate·결과창·흑 승', ok, {'END': s['END'], 'over': s['over'], 'overVisible': s['overVisible']})
            pg.screenshot(path=str(SHOTS / ('%s-reg-mate.png' % PREFIX)))
        finally:
            ctx.close()

    # ══ 회귀: 캐슬링 ════════════════════════════════════════════════
    def reg_castle():
        ctx, pg = newpage(browser)
        try:
            to_home(pg)
            pg.click('#home2p'); pg.wait_for_timeout(250)
            move(pg, 52, 36)   # e2-e4
            move(pg, 12, 28)   # e7-e5
            move(pg, 62, 45)   # g1-f3
            move(pg, 1, 18)    # b8-c6
            move(pg, 61, 34)   # f1-c4
            move(pg, 11, 19)   # d7-d6
            move(pg, 60, 62)   # e1-g1 O-O
            s = state(pg)
            ok = (s['histLen'] == 7 and s['p62'] == 'kw' and s['p61'] == 'rw'
                  and s['cast']['wK'] is False and s['over'] is False)
            chk('회귀 캐슬링: e1-g1 → 킹 g1·룩 f1·wK 권리 소멸', ok, {'hist': s['histLen'], 'p61': s['p61'], 'p62': s['p62'], 'cast': s['cast']})
        finally:
            ctx.close()

    # ══ 회귀: 무르기 (AI 대전 · 2인) ═════════════════════════════════
    def reg_undo():
        ctx, pg = newpage(browser)
        try:
            start_ai(pg, diff='easy', first='me')
            move(pg, 52, 36)
            pg.wait_for_function("() => hist.length >= 2", timeout=4000)
            pg.wait_for_timeout(100)
            s1 = state(pg)
            pg.click('#undoBtn'); pg.wait_for_timeout(260)
            s2 = state(pg)
            ok1 = s1['histLen'] == 2 and s2['histLen'] == 0 and s2['turn'] == 'w' and s2['over'] is False
            chk('회귀 무르기(AI): 내 수+AI 수 → 원래 국면·내 차례', ok1, {'before': s1['histLen'], 'after': s2['histLen'], 'turn': s2['turn']})
            # 2인 무르기
            start_2p(pg, tm=None)
            move(pg, 52, 36); move(pg, 12, 28)
            s3 = state(pg)
            pg.click('#undoBtn'); pg.wait_for_timeout(220)
            s4 = state(pg)
            ok2 = s3['histLen'] == 2 and s4['histLen'] == 1 and s4['turn'] == 'b' and s4['over'] is False
            chk('회귀 무르기(2인): 흑 수 되돌림·흑 차례', ok2, {'before': s3['histLen'], 'after': s4['histLen'], 'turn': s4['turn']})
        finally:
            ctx.close()

    for fn in (p1_1, p1_2, p1_3, p2_4, reg_settings_back, reg_mate, reg_castle, reg_undo):
        try:
            fn()
        except Exception as e:
            chk(fn.__name__ + ' 실행 오류', False, '%s\n%s' % (e, traceback.format_exc()[-500:]))

    chk('콘솔·페이지 오류 0건', len(errors) == 0, errors[:5])
    browser.close()

passed = sum(1 for r in results if r['ok'])
OUT.write_text(json.dumps({'passed': passed, 'total': len(results), 'errors': errors, 'results': results},
                          ensure_ascii=False, indent=2), encoding='utf-8')
print('\n%d/%d PASS -> %s' % (passed, len(results), OUT))
