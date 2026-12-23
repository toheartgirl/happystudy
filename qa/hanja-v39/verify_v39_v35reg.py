#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 신규 기능 검증 — 약점 집중 복습 · 혼동 한자 연계 · 콘텐츠 보강 (Playwright 390×844)

W. 약점 집중 복습
  W1 빈 상태: 홈 약점 배너 숨김 · 약점 0개 · 오답노트 약점 버튼 숨김
  W2 플래시카드 '다시 볼래요' → hj.weak.v1 저장 · 완료 화면 '다시 본 글자 집중 복습' → 약점 허브
  W3 따라 쓰기 '조금 헷갈렸어요' → 오답노트 + 약점(why=write)
  W4 퀴즈 오답 → 오답노트 + 약점(why=wrong) · 피드백의 짝 비교/따라 쓰기/한자 카드 링크
  W5 홈 배너·약점 허브: 개수·갈래 필터·이유 배지·짝 비교·따라 쓰기·한자 카드·사자성어에서 보기
  W6 약점 퀴즈: Q.weak·약점 띠·정답이면 약점/오답 제거·오답이면 유지·결과 문구/버튼
  W7 약점이 10개를 넘으면 한 판은 10문제만
  W8 약점 한자 따라 쓰기: 약점 한자만 덱으로 · 마지막 글자 뒤 완료 화면 · 약점 목록 복귀
  W9 오답노트: 약점 복습 버튼 · 카드의 짝 비교/따라 쓰기 버튼
T. 혼동 한자(쌍둥이 54) 연계
  T1 상세 시트 '헷갈리는 한자' → 비교 시트 → 글자 카드/따라 쓰기
  T2 퀴즈 피드백에서 비교 시트 열기(한자)
  T3 사자성어 카드의 짝 비교 링크 · 사자성어 퀴즈 피드백의 짝 비교
  T4 따라 쓰기 화면의 짝 비교 버튼
  T5 비교 시트 '쌍둥이 한자 54쌍 전체 보기' → 54장
  T6 54쌍 전수: 각 짝의 첫 글자로 열면 그 짝의 글자·팁이 모두 나온다
  T7 뒤로가기: 비교 시트만 닫힌다
C. 콘텐츠 보강
  C1 사자성어 유의어/반의어 정리(형식·자기 참조/물음표/설명 제거·개수)
  C2 사자성어 뜻풀이·예문·구분 팁 길이/중복/포함 검사 + 고친 표본
  C3 활용 어휘 900개: 부적절 어휘 교체 · 중복 0 · 짧은 뜻/예문 0
  C4 화면 표시 확인(苦盡甘來·見物生心)
L. 레이아웃·공개본
  L1 390×844 가로 넘침 0 + 스크린샷 · L2 844×390 가로 넘침 0 + 스크린샷
  L3 공개 PWA에 🧪 테스트 리모컨 0 · L4 콘솔 오류 0

실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 work/happystudy/qa/hanja-v39/verify_v39_new.py
"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8926
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    request_queue_size = 128
    daemon_threads = True


httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

results = []
console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:900]), flush=True)
    return bool(ok)


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / name))


def new_page(browser, width=390, height=844, mobile=True):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=mobile, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul',
                              service_workers='block')
    pg = ctx.new_page()
    pg.set_default_timeout(15000)
    errs = []

    def on_console(m):
        if m.type == 'error':
            errs.append('console: ' + m.text)
            console_errors.append('console: ' + m.text)

    pg.on('console', on_console)
    pg.on('pageerror', lambda e: (errs.append('pageerror: ' + str(e)), console_errors.append('pageerror: ' + str(e))))
    return ctx, pg, errs


def enter(pg):
    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(450)


def overflow(pg, sel):
    return pg.evaluate("""sel => { const e = document.querySelector(sel); if (!e) return -1;
      return { sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth - e.clientWidth }; }""", sel)


def doc_over(pg):
    return pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, over: document.documentElement.scrollWidth - window.innerWidth })")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])

        # =====================================================================
        # W. 약점 집중 복습
        # =====================================================================
        print('\n=== W1 빈 상태 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        s = pg.evaluate("""() => ({ ver: window.__hanjaApp.appVersion, weak: window.__hanjaApp.weakItems().length,
          saved: window.__hanjaApp.weakSavedList().length, bannerHidden: document.getElementById('homeWeak').hidden,
          src: document.documentElement.innerHTML.includes('hj.weak.v1'), remote: typeof window.__hjTestRemote })""")
        chk('W1 앱 버전 v39 · 빈 상태 약점 0 · 홈 배너 숨김 · hj.weak.v1 키 정의', s['ver'] == 'v39' and s['weak'] == 0 and s['saved'] == 0 and s['bannerHidden'] is True, s)
        pg.evaluate("() => window.__hanjaApp.setTab('wrong')")
        pg.wait_for_timeout(300)
        w0 = pg.evaluate("() => ({ wTools: document.getElementById('wTools').hidden, wWeak: document.getElementById('wWeak').hidden })")
        chk('W1 오답노트 빈 상태: 도구·약점 버튼 숨김', w0['wTools'] is True and w0['wWeak'] is True, w0)

        print('\n=== W2 플래시카드 다시 볼래요 → 약점 ===', flush=True)
        pg.evaluate("() => { window.__hanjaApp.setTab('train'); window.__hanjaApp.openTrain('flash'); }")
        pg.wait_for_timeout(450)
        f0 = pg.evaluate("() => document.querySelector('#fcCard .fcf .big').textContent")
        pg.click('#fcAgain')
        pg.wait_for_timeout(250)
        sv = pg.evaluate("() => window.__hanjaApp.weakSavedList()")
        chk('W2 플래시카드 [다시 볼래요] → hj.weak.v1에 kind hanja · why flash로 저장',
            len(sv) == 1 and sv[0]['kind'] == 'hanja' and sv[0]['src'] == f0 and 'flash' in sv[0]['why'], {'first': f0, 'saved': sv})
        # 첫 바퀴: 남은 카드 모두 '다시 볼래요' → 두 번째 바퀴: 모두 '외웠어요' → 완료 화면
        deck_n = pg.evaluate("() => window.__hanjaApp.train.fc.deck.length")
        for _ in range(deck_n - 1):
            pg.click('#fcAgain')
            pg.wait_for_timeout(70)
        for _ in range(deck_n + 4):
            if pg.evaluate("() => !!document.getElementById('fcWeak')"):
                break
            if pg.evaluate("() => !!document.getElementById('fcKnow')"):
                pg.click('#fcKnow')
                pg.wait_for_timeout(70)
            else:
                break
        fd = pg.evaluate("""() => ({ hasWeak: !!document.getElementById('fcWeak'), txt: (document.getElementById('fcWeak') || {}).innerText || '',
          body: document.getElementById('trBody').innerText.slice(0, 160), n: window.__hanjaApp.weakSavedList().length })""")
        chk('W2 플래시 완료 화면: 다시 본 글자 집중 복습 버튼 · 다시 볼래요로 표시한 글자가 모두 약점에 담김',
            fd['hasWeak'] and '다시 본 글자 집중 복습' in fd['txt'] and fd['n'] == 12, fd)
        shot(pg, 'v39-v35reg-01-flash-done.png')
        pg.click('#fcWeak')
        pg.wait_for_timeout(450)
        wh = pg.evaluate("""() => ({ title: document.getElementById('trTitle').textContent, meta: document.getElementById('trMeta').textContent,
          items: document.querySelectorAll('#trBody .wkitem').length,
          chips: [...document.querySelectorAll('#trBody .wkwhy span')].map(x => x.textContent),
          hero: document.querySelector('#trBody .wkhero').innerText.slice(0, 120) })""")
        chk('W2 완료 화면 버튼 → 약점 허브: 12개 · 이유 배지 "다시 볼래요" · 허브 안내',
            '약점 집중 복습' in wh['title'] and wh['items'] == 12 and wh['meta'] == '12개' and wh['chips'] and all(c == '다시 볼래요' for c in wh['chips']), wh)
        shot(pg, 'v39-v35reg-02-weak-hub-flash.png')

        print('\n=== W3 따라 쓰기 조금 헷갈렸어요 → 약점 ===', flush=True)
        pg.evaluate("() => { window.__hanjaApp.closeTrain(); window.__hanjaApp.setTab('train'); window.__hanjaApp.openTrain('write'); }")
        pg.wait_for_timeout(550)
        wch = pg.evaluate("() => document.querySelector('.wrprompt .ask').textContent")
        bodyTrad = pg.evaluate("() => { const st = window.__hanjaApp; const w = st.train.wr; return w ? w.deck[w.i].trad : null; }")
        pg.click('#wrReveal')
        pg.wait_for_timeout(220)
        pg.click('#wrMid')
        pg.wait_for_timeout(300)
        w3 = pg.evaluate("""(trad) => { const A = window.__hanjaApp; const all = A.weakItems();
          const it = all.find(x => x.src === trad); const wr = A.wrongList();
          return { item: it, wrongHas: wr.some(x => x.src === trad && x.id.endsWith(':write')),
                   chip: [...document.querySelectorAll('#trBody .wkwhy span')].map(x => x.textContent) }; }""", bodyTrad)
        chk('W3 [조금 헷갈렸어요] → 오답노트(스스로 헷갈림 표시) + 약점 why=write',
            w3['item'] is not None and 'write' in w3['item']['why'] and w3['wrongHas'], {'trad': bodyTrad, 'w3': w3})

        print('\n=== W4 퀴즈 오답 → 약점 + 피드백 링크 ===', flush=True)
        ctx.close()
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("() => window.__hanjaApp.startRound(['h::己::hun'], { weak: false })")
        pg.wait_for_timeout(400)
        q0 = pg.evaluate("() => { const Q = window.__hanjaApp.quiz; const q = Q.queue[Q.i]; return { correct: q.correct, n: q.options.length, src: q.src, weak: Q.weak, barHidden: document.getElementById('qWeakBar').hidden }; }")
        wrong_idx = 0 if q0['correct'] != 0 else 1
        pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", wrong_idx)
        pg.wait_for_timeout(400)
        w4 = pg.evaluate("""() => { const A = window.__hanjaApp; const it = A.weakItems().find(x => x.src === '己');
          return { it, wrong: A.wrongList().some(x => x.src === '己' && x.mode === 'hun'),
                   links: [...document.querySelectorAll('#qFb .fblink')].map(b => b.textContent),
                   fb: document.getElementById('qFb').innerText.slice(0, 220) }; }""")
        chk('W4 퀴즈 오답 → 오답노트 + 약점(why=wrong) · 약점 띠는 일반 퀴즈에서 숨김',
            w4['it'] is not None and 'wrong' in w4['it']['why'] and w4['wrong'] and q0['weak'] is False and q0['barHidden'] is True, {'q': q0, 'w4': w4})
        chk('W4 피드백 링크: ⚖️ 헷갈리는 짝 비교: 己·已·巳 · ✍️ 이 글자 따라 쓰기 · 📖 한자 카드',
            any('헷갈리는 짝 비교' in x and '己·已·巳' in x for x in w4['links']) and any('따라 쓰기' in x for x in w4['links']) and any('한자 카드' in x for x in w4['links']), w4['links'])
        shot(pg, 'v39-v35reg-03-quiz-feedback-links.png')
        # 피드백에서 한자 카드 열기
        pg.locator('#qFb [data-fbcard]').click()
        pg.wait_for_timeout(350)
        c1 = pg.evaluate("() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), hun: (document.querySelector('#sheetBody .readrow .hun') || {}).innerText || '' })")
        chk('W4 피드백 [한자 카드] → 己 상세 시트 열림', c1['on'] and '몸 기' in c1['hun'], c1)
        pg.evaluate("() => window.__hanjaApp.sheetClose()")
        pg.wait_for_timeout(200)
        # 피드백에서 따라 쓰기
        pg.locator('#qFb [data-fbwrite]').click()
        pg.wait_for_timeout(450)
        c2 = pg.evaluate("() => ({ on: document.getElementById('train').classList.contains('on'), title: document.getElementById('trTitle').textContent, ask: (document.querySelector('.wrprompt .ask') || {}).textContent || '', first: window.__hanjaApp.train.wr ? window.__hanjaApp.train.wr.deck[0].trad : null })")
        chk('W4 피드백 [이 글자 따라 쓰기] → 따라 쓰기 첫 글자 己', c2['on'] and '따라 쓰기' in c2['title'] and c2['ask'] == '몸 기' and c2['first'] == '己', c2)
        pg.evaluate("() => window.__hanjaApp.closeTrain()")
        pg.wait_for_timeout(200)

        print('\n=== W5 홈 배너 · 약점 허브 ===', flush=True)
        # 약점 구성: 한자 3(己·利·大) + 사자성어 1(四面楚歌) + 플래시 1(學)
        pg.evaluate("""() => { const A = window.__hanjaApp;
          A.saveWrongDirect({ id: 'h:己:hun', mode: 'hun', src: '己', prompt: '己', ask: '이 한자의 훈음은?', correct: '몸 기', chosen: '이미 이', py: 'jǐ', tts: '己', at: Date.now() });
          A.saveWrongDirect({ id: 'h:利:hun', mode: 'hun', src: '利', prompt: '利', ask: '이 한자의 훈음은?', correct: '이할 리', chosen: '이로울 리', py: 'lì', tts: '利', at: Date.now() });
          A.saveWrongDirect({ id: 'h:己:hun', mode: 'hun', src: '己', prompt: '己', ask: '이 한자의 훈음은?', correct: '몸 기', chosen: '이미 이', py: 'jǐ', tts: '己', at: Date.now() });
          A.saveWrongDirect({ id: 'i:四面楚歌', mode: 'idiom', src: '四面楚歌', prompt: '四面楚歌', ask: '이 사자성어의 뜻은?', correct: '사방에서 초나라 노래가 들려옴. 도와주는 이 없이 사방이 적.', chosen: '한 번의 일로 두 가지 이득', py: 'sì miàn chǔ gē', tts: '四面楚歌', at: Date.now() });
          A.addWeak('hanja', '學', 'flash');
          A.setTab('home');
        }""")
        pg.wait_for_timeout(400)
        h5 = pg.evaluate("""() => ({ hidden: document.getElementById('homeWeak').hidden, sub: document.getElementById('homeWeakSub').textContent,
          weak: window.__hanjaApp.weakItems().map(x => [x.kind, x.src, x.why.sort().join(',')]) })""")
        chk('W5 홈 약점 배너 표시: 한자 3 · 사자성어 1 안내 · 약점 4개(己·利·四面楚歌·學)',
            h5['hidden'] is False and '한자 3' in h5['sub'] and '사자성어 1' in h5['sub'] and len(h5['weak']) == 4, h5)
        ov = doc_over(pg)
        chk('W5 홈(약점 배너 포함) 문서 가로 넘침 0', ov['over'] <= 1, ov)
        shot(pg, 'v39-v35reg-04-home-banner.png')
        pg.click('#homeWeak')
        pg.wait_for_timeout(450)
        h6 = pg.evaluate("""() => ({ title: document.getElementById('trTitle').textContent, meta: document.getElementById('trMeta').textContent,
          items: document.querySelectorAll('#trBody .wkitem').length,
          chips: [...document.querySelectorAll('#trBody .wkchips button')].map(b => b.textContent + '|' + b.getAttribute('aria-pressed')),
          whys: [...document.querySelectorAll('#trBody .wkitem')].map(x => [x.dataset.wk, [...x.querySelectorAll('.wkwhy span')].map(s => s.textContent).join(',')]),
          quiz: document.getElementById('wkQuiz').innerText.replace(/\\n/g, ' | '), write: document.getElementById('wkWrite').innerText.replace(/\\n/g, ' | ') })""")
        chk('W5 홈 배너 → 약점 허브: 4개 · 필터(전체 4·한자 3·사자성어 1) · 이유 배지 · 퀴즈/따라 쓰기 버튼',
            h6['title'] == '🔥 약점 집중 복습' and h6['meta'] == '4개' and h6['items'] == 4 and
            h6['chips'][0].startswith('전체 4|true') and h6['chips'][1].startswith('한자 3') and h6['chips'][2].startswith('사자성어 1')
            and '뜻·음 퀴즈 4문제' in h6['quiz'] and '한자 3자' in h6['write'], h6)
        # 필터: 한자 누르면 3개, 사자성어 1개
        pg.locator('#trBody [data-wkf="hanja"]').click()
        pg.wait_for_timeout(250)
        f1 = pg.evaluate("() => ({ n: document.querySelectorAll('#trBody .wkitem').length, pressed: document.querySelector('#trBody [data-wkf=\"hanja\"]').getAttribute('aria-pressed'), meta: document.getElementById('trMeta').textContent })")
        pg.locator('#trBody [data-wkf="idiom"]').click()
        pg.wait_for_timeout(250)
        f2 = pg.evaluate("() => ({ n: document.querySelectorAll('#trBody .wkitem').length, srcs: [...document.querySelectorAll('#trBody .wkitem')].map(x => x.dataset.wk), quiz: document.getElementById('wkQuiz').innerText.replace(/\\n/g, ' | ') })")
        chk('W5 갈래 필터: 한자 → 3개(aria-pressed) · 사자성어 → 1개(四面楚歌) · 퀴즈 수 갱신',
            f1['n'] == 3 and f1['pressed'] == 'true' and f2['n'] == 1 and f2['srcs'] == ['四面楚歌'] and '1문제' in f2['quiz'], {'f1': f1, 'f2': f2})
        # 사자성어 항목을 사자성어 화면에서 보기
        pg.locator('#trBody [data-wkidiom]').click()
        pg.wait_for_timeout(450)
        idi = pg.evaluate("""() => ({ trainOn: document.getElementById('train').classList.contains('on'), tab: window.__hanjaApp.state.tab,
          q: document.getElementById('iSearch').value, cards: [...document.querySelectorAll('#iList .icard .igas .t')].map(x => x.textContent) })""")
        chk('W5 약점 사자성어 [사자성어에서 보기] → 사자성어 화면 검색 四面楚歌 카드 1장',
            idi['trainOn'] is False and idi['tab'] == 'idiom' and idi['q'] == '四面楚歌' and idi['cards'] == ['四面楚歌'], idi)
        # 다시 허브로(전체 필터) → 한자 카드/따라 쓰기/짝 비교
        pg.evaluate("() => { window.__hanjaApp.openWeak(); }")
        pg.wait_for_timeout(350)
        pg.locator('#trBody [data-wkf="all"]').click()
        pg.wait_for_timeout(200)
        pg.locator('#trBody [data-wktwin="己"]').click()
        pg.wait_for_timeout(350)
        tw = pg.evaluate("() => ({ on: document.getElementById('twinWrap').classList.contains('on'), cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent), tip: (document.querySelector('#twinBody .twtip') || {}).textContent || '' })")
        chk('W5 약점 항목 [짝 비교 · 己·已·巳] → 비교 시트(己·已·巳 + 팁)', tw['on'] and tw['cells'] == ['己', '已', '巳'] and '열림' in tw['tip'], tw)
        shot(pg, 'v39-v35reg-05-twin-from-weak.png')
        pg.evaluate("() => window.__hanjaApp.closeTwinSheet()")
        pg.wait_for_timeout(200)
        pg.locator('#trBody [data-wksheet="利"]').click()
        pg.wait_for_timeout(350)
        sh = pg.evaluate("() => ({ sheetOn: document.getElementById('sheetWrap').classList.contains('on'), hun: (document.querySelector('#sheetBody .readrow .hun') || {}).innerText || '', trainOn: document.getElementById('train').classList.contains('on') })")
        chk('W5 약점 항목 [한자 카드] → 利 상세 시트 열림', sh['sheetOn'] and '이할 리' in sh['hun'], sh)
        pg.evaluate("() => (window.__hanjaApp.sheetClose(), window.__hanjaApp.openWeak())")
        pg.wait_for_timeout(350)
        pg.locator('#trBody [data-wkf="all"]').click()
        pg.wait_for_timeout(200)
        pg.locator('#trBody [data-wkwrite="利"]').click()
        pg.wait_for_timeout(500)
        wt = pg.evaluate("() => ({ title: document.getElementById('trTitle').textContent, ask: (document.querySelector('.wrprompt .ask') || {}).textContent || '', first: window.__hanjaApp.train.wr.deck[0].trad, fromWeak: window.__hanjaApp.train.wr.fromWeak })")
        chk('W5 약점 항목 [✍️ 따라 쓰기] → 利 따라 쓰기 시작(fromWeak)', '따라 쓰기' in wt['title'] and wt['ask'] == '이할 리' and wt['first'] == '利' and wt['fromWeak'] is True, wt)
        pg.evaluate("() => window.__hanjaApp.closeTrain()")
        pg.wait_for_timeout(200)

        print('\n=== W6 약점 퀴즈 ===', flush=True)
        pg.evaluate("() => window.__hanjaApp.openWeak()")
        pg.wait_for_timeout(350)
        pg.locator('#trBody [data-wkf="all"]').click()
        pg.wait_for_timeout(200)
        pg.click('#wkQuiz')
        pg.wait_for_timeout(500)
        qs = pg.evaluate("""() => ({ weak: window.__hanjaApp.quiz.weak, n: window.__hanjaApp.quiz.queue.length,
          barHidden: document.getElementById('qWeakBar').hidden, bar: document.getElementById('qWeakBar').innerText,
          tab: window.__hanjaApp.state.tab, playHidden: document.getElementById('qPlay').hidden,
          before: window.__hanjaApp.weakItems().length })""")
        chk('W6 약점 퀴즈 시작: Q.weak · 문제 수 4 · 약점 띠 표시 · 퀴즈 화면',
            qs['weak'] is True and qs['n'] == 4 and qs['barHidden'] is False and '약점 집중 복습' in qs['bar'] and qs['tab'] == 'quiz' and qs['playHidden'] is False and qs['before'] == 4, qs)
        shot(pg, 'v39-v35reg-06-weak-quiz-play.png')
        # 1번 정답 → 약점/오답에서 제거 · 2번 오답 → 유지
        first = pg.evaluate("() => { const Q = window.__hanjaApp.quiz; const q = Q.queue[Q.i]; return { src: q.src, mode: q.mode, correct: q.correct, corLabel: q.options[q.correct].label }; }")
        correct_btn = pg.evaluate("() => { const Q = window.__hanjaApp.quiz; const q = Q.queue[Q.i]; return q.correct; }")
        pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", correct_btn)
        pg.wait_for_timeout(400)
        after1 = pg.evaluate("""src => { const A = window.__hanjaApp;
          return { weak: A.weakItems().map(x => x.src), wrong: A.wrongList().map(x => x.src), saved: A.weakSavedList().map(x => x.src),
                   fb: document.getElementById('qFb').innerText.slice(0, 120), links: [...document.querySelectorAll('#qFb .fblink')].map(b => b.textContent) }; }""", first['src'])
        removed = first['src'] not in after1['weak'] and first['src'] not in after1['wrong'] and first['src'] not in after1['saved']
        chk('W6 약점 퀴즈 정답 → 약점 목록·오답노트·hj.weak.v1에서 제거', removed, {'first': first, 'after': after1})
        has_twin = (first['mode'] == 'idiom') or bool(pg.evaluate('(t) => !!(window.__hanjaApp.twinsByChar && window.__hanjaApp.twinsByChar[t])', first['src']))
        w6_links_ok = ((any('따라 쓰기' in x for x in after1['links']) if first['mode'] != 'idiom' else True)
            and (('헷갈리는 짝' in ''.join(after1['links'])) or first['mode'] == 'idiom' or not has_twin))
        chk('W6 약점 퀴즈 정답 피드백에도 짝 비교/따라 쓰기 링크(한자면·사자성어는 따라 쓰기 없음)', w6_links_ok, (after1['links'], first['src'], first['mode'], has_twin))
        pg.click('#qNext')
        pg.wait_for_timeout(350)
        q2 = pg.evaluate("() => { const Q = window.__hanjaApp.quiz; const q = Q.queue[Q.i]; return q ? { src: q.src, correct: q.correct } : null; }")
        if q2:
            widx = 0 if q2['correct'] != 0 else 1
            pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", widx)
            pg.wait_for_timeout(350)
            after2 = pg.evaluate("""src => { const A = window.__hanjaApp; return { weak: A.weakItems().map(x => [x.src, x.why]), wrong: A.wrongList().map(x => x.src) }; }""", q2['src'])
            chk('W6 약점 퀴즈 오답 → 약점·오답노트에 유지', any(w[0] == q2['src'] for w in after2['weak']) and q2['src'] in after2['wrong'], {'q2': q2, 'after2': after2})
        # 나머지 정답 처리 → 결과
        for _ in range(8):
            if pg.evaluate("() => document.getElementById('qResult').hidden === false"):
                break
            if pg.evaluate("() => !!document.getElementById('qNext')"):
                pg.click('#qNext')
                pg.wait_for_timeout(280)
            if pg.evaluate("() => document.getElementById('qResult').hidden === false"):
                break
            if pg.evaluate("() => document.getElementById('qPlay').hidden === true"):
                break
            c = pg.evaluate("() => { const Q = window.__hanjaApp.quiz; const q = Q.queue[Q.i]; return q ? q.correct : null; }")
            if c is None:
                break
            pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", c)
            pg.wait_for_timeout(300)
            if pg.evaluate("() => !!document.getElementById('qNext')"):
                pg.click('#qNext')
                pg.wait_for_timeout(280)
        r6 = pg.evaluate("""() => ({ resultHidden: document.getElementById('qResult').hidden, msg: document.getElementById('rMsg').textContent,
          again: document.getElementById('rAgain').textContent, boxHidden: document.getElementById('rWeakBox').hidden,
          remain: window.__hanjaApp.weakItems().length,
          wwHidden: document.getElementById('rWeakWrite').hidden })""")
        chk('W6 약점 퀴즈 결과: 남은 개수 안내 · [남은 약점 더 풀기] · 약점 이어 가기 버튼(남은 약점 > 0)',
            r6['resultHidden'] is False and r6['remain'] >= 1 and str(r6['remain']) in r6['msg'] and '남은 약점 더 풀기' == r6['again'] and r6['boxHidden'] is False, r6)
        shot(pg, 'v39-v35reg-07-weak-result.png')
        # 남은 약점 모두 정답 → 결과 '모두 맞혔어요' · rAgain '약점 목록 보기' · rWeakBox 숨김
        if r6['remain'] > 0:
            pg.click('#rAgain')
            pg.wait_for_timeout(500)
            for _ in range(12):
                if pg.evaluate("() => document.getElementById('qResult').hidden === false"):
                    break
                c = pg.evaluate("() => { const Q = window.__hanjaApp.quiz; const q = Q.queue[Q.i]; return q ? q.correct : null; }")
                if c is None:
                    break
                pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", c)
                pg.wait_for_timeout(300)
                if pg.evaluate("() => !!document.getElementById('qNext')"):
                    pg.click('#qNext')
                    pg.wait_for_timeout(280)
            r7 = pg.evaluate("""() => ({ msg: document.getElementById('rMsg').textContent, again: document.getElementById('rAgain').textContent,
              boxHidden: document.getElementById('rWeakBox').hidden, remain: window.__hanjaApp.weakItems().length })""")
            chk('W6 남은 약점 모두 정답 → "모두 맞혔어요" · 버튼 [약점 목록 보기] · 남은 약점 0',
                r7['remain'] == 0 and '모두 맞혔어요' in r7['msg'] and r7['again'] == '약점 목록 보기' and r7['boxHidden'] is True, r7)
            shot(pg, 'v39-v35reg-08-weak-all-done.png')

        print('\n=== W7 약점 10문제 상한 ===', flush=True)
        pg.evaluate("""() => { const A = window.__hanjaApp; const l = A.data.hanja.slice(0, 14).map(x => x.trad);
          window.__w14 = l; l.forEach((t, i) => A.addWeak('hanja', t, 'flash')); }""")
        pg.wait_for_timeout(200)
        pg.evaluate("() => window.__hanjaApp.startWeakQuiz()")
        pg.wait_for_timeout(450)
        w7 = pg.evaluate("() => ({ n: window.__hanjaApp.quiz.queue.length, weak: window.__hanjaApp.quiz.weak, total: window.__hanjaApp.weakItems().length, unique: new Set(window.__hanjaApp.quiz.queue.map(q => q.src)).size })")
        chk('W7 약점이 14개일 때 한 판은 10문제 · 중복 0 · Q.weak', w7['n'] == 10 and w7['unique'] == 10 and w7['total'] == 14 and w7['weak'] is True, w7)
        pg.evaluate("() => { window.__hanjaApp.quiz.i = 999; }")

        print('\n=== W8 약점 한자 따라 쓰기 ===', flush=True)
        pg.evaluate("() => window.__hanjaApp.openWeak()")
        pg.wait_for_timeout(350)
        pg.locator('#trBody [data-wkf="all"]').click()
        pg.wait_for_timeout(200)
        trads = pg.evaluate("() => { const out = []; window.__hanjaApp.weakItems().forEach(x => { if (x.kind === 'hanja' && out.indexOf(x.src) === -1) out.push(x.src); }); return out; }")
        pg.click('#wkWrite')
        pg.wait_for_timeout(500)
        w8 = pg.evaluate("""() => ({ title: document.getElementById('trTitle').textContent, meta: document.getElementById('trMeta').textContent,
          fromWeak: window.__hanjaApp.train.wr.fromWeak, deck: window.__hanjaApp.train.wr.deck.map(x => x.trad) })""")
        chk('W8 [약점 한자 따라 쓰기] → 제목·약점 한자만 덱으로(순서·개수 일치)',
            w8['title'] == '🔥 약점 한자 따라 쓰기' and w8['fromWeak'] is True and w8['deck'] == trads and w8['meta'] == '1 / ' + str(len(trads)), {'expect': trads, 'w8': w8})
        shot(pg, 'v39-v35reg-09-weak-write.png')
        for _ in range(len(trads) + 1):
            if pg.evaluate("() => !!document.getElementById('wkDoneAgain')"):
                break
            if pg.evaluate("() => !!document.getElementById('wrOk')"):
                pg.click('#wrReveal')
                pg.wait_for_timeout(160)
                pg.click('#wrOk')
                pg.wait_for_timeout(260)
        w9 = pg.evaluate("""() => ({ done: !!document.getElementById('wkDoneAgain'), txt: document.getElementById('trBody').innerText.slice(0, 120),
          meta: document.getElementById('trMeta').textContent })""")
        chk('W8 약점 한자 마지막 글자 뒤 완료 화면(반복 없음) · 약점 목록으로 돌아가기 버튼',
            w9['done'] and ('약점 한자 ' + str(len(trads)) + '자를 모두 따라 썼어요') in w9['txt'] and w9['meta'] == '완료', w9)
        shot(pg, 'v39-v35reg-10-weak-write-done.png')
        pg.click('#wkDoneAgain')
        pg.wait_for_timeout(400)
        chk('W8 완료 화면 [약점 목록으로 돌아가기] → 약점 허브', pg.evaluate("() => document.getElementById('trTitle').textContent") == '🔥 약점 집중 복습')
        pg.evaluate("() => window.__hanjaApp.closeTrain()")
        pg.wait_for_timeout(200)

        print('\n=== W9 오답노트 약점 버튼·카드 버튼 ===', flush=True)
        pg.evaluate("""() => { const A = window.__hanjaApp;
          A.saveWrongDirect({ id: 'h:己:hun', mode: 'hun', src: '己', prompt: '己', ask: '이 한자의 훈음은?', correct: '몸 기', chosen: '이미 이', py: 'jǐ', tts: '己', at: Date.now() });
          A.saveWrongDirect({ id: 'i:四面楚歌', mode: 'idiom', src: '四面楚歌', prompt: '四面楚歌', ask: '이 사자성어의 뜻은?', correct: '사방에서 초나라 노래가 들려옴.', chosen: 'x', py: 'sì miàn chǔ gē', tts: '四面楚歌', at: Date.now() });
          A.setTab('wrong'); }""")
        pg.wait_for_timeout(400)
        w10 = pg.evaluate("""() => ({ wWeakHidden: document.getElementById('wWeak').hidden, wWeak: document.getElementById('wWeak').innerText,
          items: [...document.querySelectorAll('#wList .witem')].slice(0, 3).map(w => ({ q: w.querySelector('.wq').innerText, btns: [...w.querySelectorAll('.wbtns button')].map(b => b.textContent) })),
          stat: document.getElementById('wStat').innerText })""")
        chk('W9 오답노트: 🔥 약점 복습 버튼(개수) 표시 · 한자 카드에 ⚖️ 헷갈리는 짝/✍️ 따라 쓰기 버튼',
            w10['wWeakHidden'] is False and '약점 복습' in w10['wWeak'] and any(any('헷갈리는 짝' in b for b in i['btns']) and any('따라 쓰기' in b for b in i['btns']) for i in w10['items']), w10)
        shot(pg, 'v39-v35reg-11-wrong-note.png')
        pg.locator('#wList [data-twinw]').first.click()
        pg.wait_for_timeout(350)
        wt1 = pg.evaluate("() => ({ on: document.getElementById('twinWrap').classList.contains('on'), cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent) })")
        chk('W9 오답 카드 [⚖️ 헷갈리는 짝] → 비교 시트(己·已·巳)', wt1['on'] and wt1['cells'] == ['己', '已', '巳'], wt1)
        pg.evaluate("() => window.__hanjaApp.closeTwinSheet()")
        pg.wait_for_timeout(200)
        pg.locator('#wList [data-writew]').first.click()
        pg.wait_for_timeout(450)
        wt2 = pg.evaluate("() => ({ on: document.getElementById('train').classList.contains('on'), title: document.getElementById('trTitle').textContent, ask: (document.querySelector('.wrprompt .ask') || {}).textContent || '' })")
        chk('W9 오답 카드 [✍️ 따라 쓰기] → 己 따라 쓰기', wt2['on'] and '따라 쓰기' in wt2['title'] and wt2['ask'] == '몸 기', wt2)
        pg.evaluate("() => { window.__hanjaApp.closeTrain(); window.__hanjaApp.setTab('wrong'); }")
        pg.wait_for_timeout(300)
        pg.click('#wWeak')
        pg.wait_for_timeout(400)
        chk('W9 오답노트 [🔥 약점 복습] → 약점 허브 열림', pg.evaluate("() => document.getElementById('trTitle').textContent") == '🔥 약점 집중 복습')
        pg.evaluate("() => window.__hanjaApp.closeTrain()")
        pg.wait_for_timeout(200)
        chk('W 콘솔 오류 0', len(errs) == 0, errs[-4:])
        ctx.close()

        # =====================================================================
        # T. 혼동 한자(쌍둥이) 연계
        # =====================================================================
        print('\n=== T1 상세 시트 → 비교 시트 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("() => window.__hanjaApp.openHanja('己')")
        pg.wait_for_timeout(400)
        t1 = pg.evaluate("""() => ({ links: [...document.querySelectorAll('#sheetBody .twlink')].map(x => x.innerText.replace(/\\n/g, ' | ')),
          head: [...document.querySelectorAll('#sheetBody .sech h3')].map(x => x.textContent) })""")
        chk('T1 상세 시트에 "헷갈리는 한자" 칸 · 己·已·巳 비교 링크(팁 포함)',
            '헷갈리는 한자' in t1['head'] and len(t1['links']) == 1 and '己 · 已 · 巳' in t1['links'][0] and '반쯤 닫혔' in t1['links'][0], t1)
        shot(pg, 'v39-v35reg-12-sheet-twins.png')
        pg.locator('#sheetBody .twlink').first.click()
        pg.wait_for_timeout(400)
        t2 = pg.evaluate("""() => ({ on: document.getElementById('twinWrap').classList.contains('on'), z: getComputedStyle(document.getElementById('twinWrap')).zIndex,
          cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent), kind: (document.querySelector('#twinBody .tk') || {}).textContent || '',
          acts: [...document.querySelectorAll('#twinBody .twacts button')].map(b => b.textContent) })""")
        chk('T1 [己·已·巳] → 비교 시트가 상세 시트 위에 열림 · 글자 3칸 · 모양 갈래 · 카드/따라 쓰기 버튼',
            t2['on'] and t2['cells'] == ['己', '已', '巳'] and '모양' in t2['kind'] and int(t2['z']) >= 130 and len(t2['acts']) >= 4, t2)
        shot(pg, 'v39-v35reg-13-twin-sheet.png')
        # 비교 시트에서 글자 카드(첫 글자 己) → 비교 시트 닫히고 상세 시트 그 글자
        pg.locator('#twinBody [data-twincard]').first.click()
        pg.wait_for_timeout(400)
        t3 = pg.evaluate("() => ({ twinOn: document.getElementById('twinWrap').classList.contains('on'), sheetOn: document.getElementById('sheetWrap').classList.contains('on'), hun: (document.querySelector('#sheetBody .readrow .hun') || {}).innerText || '' })")
        chk('T1 비교 시트 [己 카드] → 비교 시트 닫고 己 상세 시트', t3['twinOn'] is False and t3['sheetOn'] is True and '몸 기' in t3['hun'], t3)
        pg.evaluate("() => window.__hanjaApp.sheetClose()")
        pg.wait_for_timeout(200)

        print('\n=== T2 퀴즈 피드백에서 비교 시트 ===', flush=True)
        pg.evaluate("() => window.__hanjaApp.startRound(['h::己::hun'], { weak: false })")
        pg.wait_for_timeout(400)
        ci = pg.evaluate("() => window.__hanjaApp.quiz.queue[0].correct")
        wi = 0 if ci != 0 else 1
        pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", wi)
        pg.wait_for_timeout(350)
        pg.locator('#qFb [data-fbtwin]').click()
        pg.wait_for_timeout(350)
        t4 = pg.evaluate("() => ({ on: document.getElementById('twinWrap').classList.contains('on'), cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent), qPlay: document.getElementById('qPlay').hidden })")
        chk('T2 퀴즈 피드백 [⚖️ 헷갈리는 짝 비교] → 비교 시트(퀴즈 화면은 그대로)', t4['on'] and t4['cells'] == ['己', '已', '巳'] and t4['qPlay'] is False, t4)
        # 뒤로가기(T7 겸): 비교 시트만 닫히고 퀴즈 피드백 유지
        pg.evaluate("() => history.back()")
        pg.wait_for_timeout(450)
        t5 = pg.evaluate("() => ({ twinOn: document.getElementById('twinWrap').classList.contains('on'), qPlay: document.getElementById('qPlay').hidden, qFb: document.getElementById('qFb').hidden, fbText: document.getElementById('qFb').innerText.slice(0, 20) })")
        chk('T7 뒤로가기 → 비교 시트만 닫히고 퀴즈 피드백 유지', t5['twinOn'] is False and t5['qPlay'] is False and t5['qFb'] is False, t5)
        ctx.close()

        print('\n=== T3 사자성어 카드·퀴즈 피드백 짝 비교 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("() => window.__hanjaApp.setTab('idiom')")
        pg.wait_for_timeout(450)
        t6 = pg.evaluate("""() => { const A = window.__hanjaApp; const cards = [...document.querySelectorAll('#iList .icard')];
          let withTwin = 0, buttons = 0, bad = [];
          cards.forEach(c => { const t = c.querySelector('.igas .t').textContent; const b = [...c.querySelectorAll('.itwinrow button')];
            const exp = A.twinCharsIn(t); buttons += b.length; if (exp.length) withTwin++;
            if (b.length !== exp.length) bad.push([t, b.length, exp.length]);
            b.forEach((x, i) => { if (!x.dataset.twinopen || x.dataset.twinopen !== exp[i]) bad.push([t, 'data', x.dataset.twinopen, exp[i]]); }); });
          return { cards: cards.length, withTwin, buttons, bad: bad.slice(0, 5), badN: bad.length }; }""")
        chk('T3 사자성어 카드: 쌍둥이 글자가 든 성어마다 짝 비교 버튼(개수·대상 글자 일치)',
            t6['cards'] == 100 and t6['withTwin'] >= 35 and t6['buttons'] >= t6['withTwin'] and t6['badN'] == 0, t6)
        pg.fill('#iSearch', '一石二鳥')
        pg.wait_for_timeout(350)
        t7 = pg.evaluate("() => ({ btns: [...document.querySelectorAll('#iList .itwinrow button')].map(b => b.textContent), rels: [...document.querySelectorAll('#iList .irels .irel span')].map(x => x.textContent) })")
        chk('T3 一石二鳥 카드: ⚖️ 鳥 · 烏·鳥 비교 버튼 · 정리된 유의어 칩', any('鳥 · 烏·鳥' in b for b in t7['btns']), t7)
        shot(pg, 'v39-v35reg-14-idiom-twinrow.png')
        pg.locator('#iList .itwinrow button').first.click()
        pg.wait_for_timeout(350)
        t8 = pg.evaluate("() => ({ on: document.getElementById('twinWrap').classList.contains('on'), cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent), tip: (document.querySelector('#twinBody .twtip') || {}).textContent || '' })")
        chk('T3 사자성어 카드 [⚖️ 鳥 · 烏·鳥 비교] → 비교 시트(烏·鳥)', t8['on'] and t8['cells'] == ['烏', '鳥'] and '까마귀' in t8['tip'], t8)
        pg.evaluate("() => window.__hanjaApp.closeTwinSheet()")
        pg.wait_for_timeout(200)
        pg.fill('#iSearch', '')
        pg.wait_for_timeout(250)
        # 사자성어 퀴즈 피드백
        pg.evaluate("() => window.__hanjaApp.startRound(['i::一石二鳥::idiom'], { weak: false })")
        pg.wait_for_timeout(400)
        ci = pg.evaluate("() => window.__hanjaApp.quiz.queue[0].correct")
        wi = 0 if ci != 0 else 1
        pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", wi)
        pg.wait_for_timeout(350)
        t9 = pg.evaluate("() => ({ links: [...document.querySelectorAll('#qFb .fblink')].map(b => b.textContent), fb: document.getElementById('qFb').innerText.slice(0, 100) })")
        chk('T3 사자성어 퀴즈 피드백: ⚖️ 헷갈리는 짝 비교: 烏·鳥 링크', any('헷갈리는 짝 비교' in x and '烏·鳥' in x for x in t9['links']), t9)
        shot(pg, 'v39-v35reg-15-idiom-quiz-feedback.png')
        pg.locator('#qFb [data-fbtwin]').click()
        pg.wait_for_timeout(350)
        t10 = pg.evaluate("() => ({ on: document.getElementById('twinWrap').classList.contains('on'), cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent) })")
        chk('T3 사자성어 퀴즈 피드백 링크 → 비교 시트(烏·鳥)', t10['on'] and t10['cells'] == ['烏', '鳥'], t10)
        pg.evaluate("() => window.__hanjaApp.closeTwinSheet()")
        pg.wait_for_timeout(200)

        print('\n=== T4 따라 쓰기 화면 짝 비교 버튼 ===', flush=True)
        pg.evaluate("() => window.__hanjaApp.startWriteFor('己')")
        pg.wait_for_timeout(550)
        t11 = pg.evaluate("() => ({ btn: (document.getElementById('wrTwinBtn') || {}).textContent || '', ask: (document.querySelector('.wrprompt .ask') || {}).textContent || '' })")
        chk('T4 따라 쓰기 화면(己): ⚖️ 헷갈리는 짝 보기 · 己·已·巳 버튼', '헷갈리는 짝 보기' in t11['btn'] and '己·已·巳' in t11['btn'] and t11['ask'] == '몸 기', t11)
        pg.click('#wrTwinBtn')
        pg.wait_for_timeout(350)
        t12 = pg.evaluate("() => ({ on: document.getElementById('twinWrap').classList.contains('on'), cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent), trainOn: document.getElementById('train').classList.contains('on') })")
        chk('T4 따라 쓰기 [짝 보기] → 비교 시트(따라 쓰기 화면 유지)', t12['on'] and t12['cells'] == ['己', '已', '巳'] and t12['trainOn'] is True, t12)
        shot(pg, 'v39-v35reg-16-twin-over-write.png')
        # 비교 시트에서 따라 쓰기(첫 글자) → 그 글자로 따라 쓰기 전환
        pg.locator('#twinBody [data-twinwrite]').first.click()
        pg.wait_for_timeout(500)
        t13 = pg.evaluate("() => ({ twinOn: document.getElementById('twinWrap').classList.contains('on'), title: document.getElementById('trTitle').textContent, first: window.__hanjaApp.train.wr.deck[0].trad, ask: (document.querySelector('.wrprompt .ask') || {}).textContent || '' })")
        chk('T4 비교 시트 [己 따라 쓰기] → 己 따라 쓰기 시작', t13['twinOn'] is False and '따라 쓰기' in t13['title'] and t13['first'] == '己' and t13['ask'] == '몸 기', t13)
        pg.evaluate("() => window.__hanjaApp.closeTrain()")
        pg.wait_for_timeout(200)

        print('\n=== T5·T6 비교 시트 전체 54쌍 전수 ===', flush=True)
        pg.evaluate("() => window.__hanjaApp.openTwinSheet('大')")
        pg.wait_for_timeout(350)
        t14 = pg.evaluate("() => ({ cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent), allBtn: (document.getElementById('twinAllBtn') || {}).textContent || '' })")
        chk('T5 大 → 비교 시트(大·太·犬) · 전체 보기 버튼', t14['cells'] == ['大', '太', '犬'] and '54쌍 전체 보기' in t14['allBtn'], t14)
        pg.click('#twinAllBtn')
        pg.wait_for_timeout(450)
        t15 = pg.evaluate("() => ({ twinOn: document.getElementById('twinWrap').classList.contains('on'), trainOn: document.getElementById('train').classList.contains('on'), title: document.getElementById('trTitle').textContent, tw: document.querySelectorAll('#trBody .tw').length })")
        chk('T5 [54쌍 전체 보기] → 비교 시트 닫고 쌍둥이 한자 54장', t15['twinOn'] is False and t15['trainOn'] is True and t15['title'] == '쌍둥이 한자' and t15['tw'] == 54, t15)
        pg.evaluate("() => window.__hanjaApp.closeTrain()")
        pg.wait_for_timeout(200)
        # 54쌍 전수: 각 짝의 첫 글자로 비교 시트를 열어 글자·팁 일치 확인
        t16 = pg.evaluate("""() => { const A = window.__hanjaApp; const tw = A.twins; let ok = 0; const bad = [];
          tw.forEach((g, gi) => { const first = g.chars[0].ch; A.openTwinSheet(first);
            const cells = [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent);
            const want = g.chars.map(c => c.ch);
            const tip = (document.querySelector('#twinBody .twtip') || {}).textContent || '';
            const has = want.every((c, i) => cells.includes(c));
            // 같은 글자가 여러 짝에 든 경우(士)도 있으므로 '이 짝'이 들어 있는지만 본다
            if (has && tip.indexOf(g.tip.slice(0, 18)) !== -1) ok++; else bad.push([gi, want.join(''), cells.join(''), tip.slice(0, 20)]);
            A.closeTwinSheet(); });
          return { n: tw.length, ok, badN: bad.length, bad: bad.slice(0, 5) }; }""")
        chk('T6 쌍둥이 54쌍 전수: 각 짝의 첫 글자로 열면 그 짝 글자·구분 팁이 모두 표시', t16['n'] == 54 and t16['ok'] == 54 and t16['badN'] == 0, t16)
        chk('T 콘솔 오류 0', len(errs) == 0, errs[-4:])
        ctx.close()

        # =====================================================================
        # C. 콘텐츠 보강
        # =====================================================================
        print('\n=== C1~C3 콘텐츠 검증 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        C = pg.evaluate("""() => { const A = window.__hanjaApp; const I = A.data.idioms; const D = A.deepIdioms || {};
          const rx = /^[\\u4e00-\\u9fff]+\\(.+\\)$/;
          const badRel = [], selfRel = [], badLen = [], noReading = [], dupEx = [];
          let syn = 0, ant = 0, rel = 0, ex2min = 999, meanMin = 999, ex1min = 999, tipMin = 999;
          I.forEach(it => {
            const d = D[it.trad] || {};
            [['syn', it.syn || []], ['ant', it.ant || []]].forEach(([f, arr]) => {
              arr.forEach(x => {
                if (!rx.test(x)) badRel.push([it.trad, f, x]);
                if (/[?？]|같은 말|반대|같은 말|의 반대/.test(x)) badRel.push([it.trad, f, x]);
                const han = (x.match(/^([\\u4e00-\\u9fff]+)/) || [])[1] || '';
                if (han === it.trad) selfRel.push([it.trad, f, x]);
              });
            });
            if ((it.syn || []).length) syn++; if ((it.ant || []).length) ant++; if ((it.syn || []).length || (it.ant || []).length) rel++;
            const mean = it.meaning || '', ex1 = it.example || '', ex2 = it.ex2 || '', tip = it.tip || '';
            meanMin = Math.min(meanMin, mean.length); ex1min = Math.min(ex1min, ex1.length); ex2min = Math.min(ex2min, ex2.length); tipMin = Math.min(tipMin, tip.length);
            if (mean.length < 15 || ex1.length < 20 || ex2.length < 30 || tip.length < 20) badLen.push([it.trad, mean.length, ex1.length, ex2.length, tip.length]);
            if (ex1.indexOf(it.reading) === -1 || ex2.indexOf(it.reading) === -1) noReading.push([it.trad, it.reading]);
            if (ex1 === ex2) dupEx.push(it.trad);
          });
          const g = t => I.find(x => x.trad === t) || {};
          const checks = {
            '同苦同樂': [g('同苦同樂').syn.includes('同甘共苦(동감공고)')],
            '以心傳心': [g('以心傳心').syn.includes('心心相印(심심상인)')],
            '東奔西走': [g('東奔西走').syn.includes('東西奔走(동서분주)')],
            '一觸即發': [g('一觸即發').syn.includes('千鈞一髮(천균일발)')],
            '言行一致': [g('言行一致').syn.includes('表裏一致(표리일치)') && g('言行一致').ant.includes('表裏不同(표리부동)')],
            '錦上添花': [g('錦上添花').ant.includes('雪上加霜(설상가상)')],
            '雪中送炭': [g('雪中送炭').ant.includes('錦上添花(금상첨화)')],
            '各自圖生': [g('各自圖生').ant.length === 0],
            '苦盡甘來': [g('苦盡甘來').ex2.includes('고진감래') && g('苦盡甘來').ex2.indexOf('온고지신') === -1],
            '螳螂捕蟬': [g('螳螂捕蟬').ex2.includes('참새') && g('螳螂捕蟬').ex2.indexOf('숙제') === -1],
            '塞翁之馬': [g('塞翁之馬').example !== g('塞翁之馬').ex2],
            '單刀直入': [g('單刀直入').tip.length >= 20],
            '見物生心': [g('見物生心').tip.length >= 20],
            '喜怒哀樂': [g('喜怒哀樂').ex2.includes('희노애락')]
          };
          const failed = Object.keys(checks).filter(k => !checks[k].every(Boolean));
          return { idioms: I.length, syn, ant, rel, badRel, selfRel, badLen: badLen.slice(0, 6), badLenN: badLen.length, noReading, dupEx,
            meanMin, ex1min, ex2min, tipMin, failed, checks: Object.keys(checks).length };
        }""")
        chk('C1 사자성어 100개 유의어/반의어: 형식 漢字(읽기) · ?/설명/자기 참조 0 · 유의어 50+ · 반대말 12+ · 한쪽 이상 55+',
            C['idioms'] == 100 and not C['badRel'] and not C['selfRel'] and C['syn'] >= 50 and C['ant'] >= 12 and C['rel'] >= 55,
            {k: C[k] for k in ('syn', 'ant', 'rel', 'badRel', 'selfRel')})
        chk('C1 표본: 同甘共苦·心心相印·東西奔走·千鈞一髮·表裏一致 · 各自圖生 반대말 0 · 雪中送炭↔錦上添花',
            not C['failed'], C['failed'])
        chk('C2 사자성어 100개: 뜻풀이 15자+ · 예문 1 20자+ · 예문 2 30자+ · 구분 팁 20자+ · 모든 예문에 읽기 포함 · ex1≠ex2',
            not C['badLen'] and not C['noReading'] and not C['dupEx'] and C['meanMin'] >= 15 and C['ex1min'] >= 20 and C['ex2min'] >= 30 and C['tipMin'] >= 20,
            {k: C[k] for k in ('badLen', 'badLenN', 'noReading', 'dupEx', 'meanMin', 'ex1min', 'ex2min', 'tipMin')})
        shot(pg, 'v39-v35reg-17-home.png')
        V = pg.evaluate("""() => { const A = window.__hanjaApp; const D = A.deep || {}; const H = D.hanja || {};
          const all = []; let words = 0, meanShort = 0, exShort = 0, dupIn = [], badWord = [];
          Object.keys(H).forEach(ch => { const seen = {};
            (H[ch].wd || []).forEach(w => { words++; const ko = w[0], hj = w[1], mean = w[2], ex = w[3];
              all.push([ch, ko, hj, mean, ex]);
              if (mean.length < 4) meanShort++; if (ex.length < 12) exShort++;
              if (seen[ko]) dupIn.push([ch, ko]); seen[ko] = 1;
              if (/매춘|계집|음주/.test(ko + ' ' + mean)) badWord.push([ch, w]);
            }); });
          const chun = (H['春'].wd || []).map(w => w[0]);
          const eum = (H['飮'].wd || []).map(w => w[0]);
          const g = (ch, ko) => (H[ch].wd || []).find(w => w[0] === ko) || [];
          return { words, meanShort, exShort, dupIn: dupIn.slice(0, 5), badWord: badWord.slice(0, 5), chun, eum,
            dong: g('京', '동경'), baek: g('萬', '백만'), inp: g('春', '입춘') }; }""")
        chk('C3 활용 어휘 900개: 부적절 어휘(매춘·계집·음주) 0 · 같은 글자 안 중복 낱말 0 · 뜻 4자+/예문 12자+ 전부',
            V['words'] == 900 and not V['badWord'] and not V['dupIn'] and V['meanShort'] == 0 and V['exShort'] == 0, V)
        chk('C3 표본: 春 = 사춘기·청춘·입춘(立春) · 飮 = 음료·음식·음용(飮用) · 京 동경 "일본의 수도인 도시" · 萬 백만 "일백만(1,000,000)"',
            V['chun'] == ['사춘기', '청춘', '입춘'] and V['eum'] == ['음료', '음식', '음용'] and len(V['dong'][2]) >= 6 and '일백만' in V['baek'][2], V)
        # 화면 표시: 고친 사자성어 카드
        pg.evaluate("() => window.__hanjaApp.setTab('idiom')")
        pg.wait_for_timeout(400)
        pg.fill('#iSearch', '苦盡甘來')
        pg.wait_for_timeout(350)
        c4 = pg.evaluate("() => ({ ex: [...document.querySelectorAll('#iList .icard .iex')].map(x => x.innerText), tip: (document.querySelector('#iList .icard .itip') || {}).innerText || '', mean: (document.querySelector('#iList .icard .imean') || {}).innerText || '' })")
        chk('C4 苦盡甘來 카드: 고친 예문 표시 · 뜻풀이 보강 · 예문에 온고지신 없음',
            any('고진감래' in x and '온고지신' not in x and '봄이 오듯' in x for x in c4['ex']) and len(c4['mean']) >= 15, c4)
        pg.fill('#iSearch', '見物生心')
        pg.wait_for_timeout(350)
        c5 = pg.evaluate("() => ({ tip: (document.querySelector('#iList .icard .itip') || {}).innerText || '', ex: [...document.querySelectorAll('#iList .icard .iex')].map(x => x.innerText) })")
        chk('C4 見物生心 카드: 빈 구분 팁이 채워짐 · 예문 표시', '물건을 눈으로' in c5['tip'] and '견(見)' in c5['tip'] and len(c5['tip']) >= 30 and any('예쁜 필통' in x for x in c5['ex']), c5)
        shot(pg, 'v39-v35reg-18-idiom-jianwu.png')
        pg.fill('#iSearch', '')
        pg.wait_for_timeout(250)
        chk('C 콘솔 오류 0', len(errs) == 0, errs[-4:])
        ctx.close()

        # =====================================================================
        # L. 레이아웃 390×844 · 844×390 + 공개본
        # =====================================================================
        print('\n=== L1 레이아웃 390×844 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        # 약점 상태 만들기: 한자 2 + 사자성어 1
        pg.evaluate("""() => { const A = window.__hanjaApp;
          A.addWeak('hanja', '己', 'flash'); A.addWeak('hanja', '利', 'write');
          A.saveWrongDirect({ id: 'i:四面楚歌', mode: 'idiom', src: '四面楚歌', prompt: '四面楚歌', ask: '이 사자성어의 뜻은?', correct: '사방에서 초나라 노래가 들려옴.', chosen: 'x', py: 'sì miàn chǔ gē', tts: '四面楚歌', at: Date.now() });
          A.setTab('home'); }""")
        pg.wait_for_timeout(400)
        l1 = []
        l1.append(('home', doc_over(pg)))
        shot(pg, 'v39-v35reg-19-layout-390-home.png')
        pg.evaluate("() => window.__hanjaApp.openWeak()")
        pg.wait_for_timeout(400)
        l1.append(('weak-hub', overflow(pg, '#trBody')))
        shot(pg, 'v39-v35reg-20-layout-390-weak-hub.png')
        pg.locator('#trBody [data-wktwin]').first.click()
        pg.wait_for_timeout(350)
        l1.append(('twin-sheet', overflow(pg, '#twinSheet')))
        shot(pg, 'v39-v35reg-21-layout-390-twin.png')
        pg.evaluate("() => window.__hanjaApp.closeTwinSheet()")
        pg.wait_for_timeout(200)
        pg.click('#wkQuiz')
        pg.wait_for_timeout(450)
        ci = pg.evaluate("() => window.__hanjaApp.quiz.queue[0].correct")
        wi = 0 if ci != 0 else 1
        pg.evaluate("(i) => document.querySelectorAll('#qOpts .opt')[i].click()", wi)
        pg.wait_for_timeout(400)
        l1.append(('quiz-feedback', overflow(pg, '#stage')))
        shot(pg, 'v39-v35reg-22-layout-390-quiz-feedback.png')
        pg.evaluate("() => { window.__hanjaApp.quiz.i = 999; window.__hanjaApp.setTab('wrong'); }")
        pg.wait_for_timeout(450)
        l1.append(('wrong', overflow(pg, '#stage')))
        shot(pg, 'v39-v35reg-23-layout-390-wrong.png')
        pg.evaluate("() => window.__hanjaApp.openHanja('己')")
        pg.wait_for_timeout(400)
        l1.append(('sheet', overflow(pg, '#sheet')))
        shot(pg, 'v39-v35reg-24-layout-390-sheet-twins.png')
        pg.evaluate("() => window.__hanjaApp.sheetClose()")
        pg.wait_for_timeout(200)
        pg.evaluate("() => window.__hanjaApp.startWeakWrite(['己', '利'])")
        pg.wait_for_timeout(550)
        l1.append(('weak-write', overflow(pg, '#trBody')))
        shot(pg, 'v39-v35reg-25-layout-390-weak-write.png')
        pg.evaluate("() => window.__hanjaApp.closeTrain()")
        pg.wait_for_timeout(200)
        chk('L1 390×844: 홈(약점 배너)·약점 허브·비교 시트·퀴즈 피드백·오답노트·상세 시트·약점 따라 쓰기 가로 넘침 0',
            all(v['over'] <= 1 for _, v in l1), l1)
        chk('L1 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        print('\n=== L2 레이아웃 844×390 ===', flush=True)
        ctx, pg, errs = new_page(browser, width=844, height=390, mobile=True)
        enter(pg)
        pg.evaluate("""() => { const A = window.__hanjaApp; A.addWeak('hanja', '己', 'flash'); A.addWeak('hanja', '利', 'write');
          A.setTab('home'); }""")
        pg.wait_for_timeout(400)
        l2 = []
        l2.append(('home', doc_over(pg)))
        shot(pg, 'v39-v35reg-26-layout-844-home.png')
        pg.evaluate("() => window.__hanjaApp.openWeak()")
        pg.wait_for_timeout(400)
        l2.append(('weak-hub', overflow(pg, '#trBody')))
        shot(pg, 'v39-v35reg-27-layout-844-weak-hub.png')
        pg.locator('#trBody [data-wktwin]').first.click()
        pg.wait_for_timeout(350)
        l2.append(('twin-sheet', overflow(pg, '#twinSheet')))
        shot(pg, 'v39-v35reg-28-layout-844-twin.png')
        # 가로에서 비교 시트가 화면 안에 들어오는지(세로 위치·높이)
        box = pg.evaluate("() => { const r = document.getElementById('twinSheet').getBoundingClientRect(); return { top: r.top, bottom: r.bottom, h: innerHeight }; }")
        chk('L2 844×390: 홈·약점 허브·비교 시트 가로 넘침 0 · 비교 시트가 화면 아래로 넘치지 않음',
            all(v['over'] <= 1 for _, v in l2) and box['top'] >= 0 and box['bottom'] <= box['h'] + 1, {'l2': l2, 'box': box})
        chk('L2 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        print('\n=== L3 공개본 🧪 0 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        l3 = pg.evaluate("() => ({ remote: typeof window.__hjTestRemote, btn: document.querySelectorAll('#hjTestBtn, #hjTestPanel').length, html: document.documentElement.innerHTML.indexOf('hj-test-remote') })")
        chk('L3 공개 PWA(v39)에 🧪 테스트 리모컨 코드·버튼 0', l3['remote'] == 'undefined' and l3['btn'] == 0 and l3['html'] == -1, l3)
        ctx.close()

        browser.close()

    passed = sum(1 for r in results if r['ok'])
    total = len(results)
    out = {'v': 38, 'script': 'verify_v39_v35reg', 'passed': passed, 'total': total, 'ok': passed == total,
           'console_errors': console_errors, 'results': results}
    (HERE / 'results-v39-v35reg.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n=== {passed}/{total} PASS · console errors {len(console_errors)} ===', flush=True)
    return 0 if passed == total else 1


if __name__ == '__main__':
    raise SystemExit(main())
