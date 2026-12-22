#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v15 — v13 회귀(약점 복습·처방·A4 받아쓰기 PDF) + 유형별 정복률 보드 + 외래어 40문항 + 오답 낱말 반복 쓰기 PDF 검증 (Playwright + PyMuPDF).
서빙: http://127.0.0.1:8977 -> /workspace/work   (/happystudy/korean-spelling/)
     http://127.0.0.1:8978 -> /workspace        (/mini-apps/korean-spelling/)
"""
import base64
import functools
import http.server
import json
import pathlib
import socketserver
import threading
import time
import warnings

from playwright.sync_api import sync_playwright

warnings.filterwarnings('ignore')
try:
    import pymupdf as fitz
except Exception:  # pragma: no cover
    import fitz

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v16')
OUT = HERE
SHOTS = OUT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
RES = []
ERRS = []
CHROME_ARGS = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage']


class Q(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(self, *a):
        pass


class Srv(socketserver.TCPServer):
    allow_reuse_address = True
    request_queue_size = 64


def serve(port, root):
    s = Srv(('127.0.0.1', port), functools.partial(Q, directory=str(root)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:240] if extra != '' else ''))


def watch(pg, tag):
    def on_console(m):
        if m.type == 'error':
            ERRS.append((tag, 'console', m.text))
    pg.on('console', on_console)
    pg.on('pageerror', lambda e: ERRS.append((tag, 'pageerror', str(e))))


def open_page(pw, url, tag, init='', viewport=None, dpr=1, accept_downloads=True, tries=5):
    last = None
    for _ in range(tries):
        br = None
        try:
            br = pw.chromium.launch(args=CHROME_ARGS)
            ctx = br.new_context(viewport=viewport or {'width': 390, 'height': 844}, device_scale_factor=dpr,
                                 locale='ko-KR', has_touch=True, is_mobile=True, accept_downloads=accept_downloads)
            if init:
                pg = ctx.new_page()
                pg.add_init_script(init)
            else:
                pg = ctx.new_page()
            pg.set_default_timeout(20000)
            watch(pg, tag)
            pg.goto(url, wait_until='load')
            pg.wait_for_timeout(700)
            return br, ctx, pg
        except Exception as e:
            last = e
            try:
                if br:
                    br.close()
            except Exception:
                pass
            time.sleep(4)
    raise last


MATCH_JS = r"""() => {
  const el = document.querySelector('#quizBody .qtext'); if(!el) return {n:0};
  const qt = el.innerText.replace(/\s+/g, ' ').trim();
  const opts = [...document.querySelectorAll('#quizBody .opt')].map(o => o.innerText.trim());
  const c = QUIZ.items.filter(it => it.prompt.replace(/___/g, '＿＿').replace(/\s+/g, ' ').trim() === qt && JSON.stringify(it.options) === JSON.stringify(opts));
  return {n: c.length, id: c.length ? c[0].id : null, a: c.length ? c[0].a : null, rule: c.length ? c[0].rule : null};
}"""


def match(pg):
    return pg.evaluate(MATCH_JS)


def answer(pg, correct=True):
    m = match(pg)
    if m['n'] != 1:
        return m
    idx = m['a'] if correct else (1 - m['a'])
    pg.click('#quizBody .opt[data-opt="%d"]' % idx)
    pg.wait_for_timeout(50)
    return m


def run():
    srv1 = serve(8977, '/workspace/work')
    srv2 = serve(8978, '/workspace')
    BASE = 'http://127.0.0.1:8977/happystudy/korean-spelling/'
    MINI = 'http://127.0.0.1:8978/mini-apps/korean-spelling/index.html'

    with sync_playwright() as pw:
        # ══════════ 1. 공개 PWA 로컬 (390×844) ══════════
        br, ctx, pg = open_page(pw, BASE, 'pwa', init='window.__KSRACE_DEBUG__ = true;')
        pg.wait_for_timeout(300)
        info = pg.evaluate("""() => ({
          lv: DICT.levels.map(l => l.key + ':' + l.sentences.length), q: QUIZ.items.length, r: RULES.length,
          meta: document.querySelector('meta[name=description]').content,
          remote: !!document.querySelector('#hjTestBtn'),
          sw: null
        })""")
        chk('V01 기존 콘텐츠 140/304/64 보존·공개본 리모컨 0', info['lv'] == ['e12:35', 'e34:35', 'e56:35', 'gen:35']
            and info['q'] == 304 and info['r'] == 64 and '약점 집중 복습' in info['meta'] and 'A4' in info['meta'] and '정복률 보드' in info['meta'] and '오답 낱말' in info['meta'] and not info['remote'], info)

        swtxt = pathlib.Path('/workspace/work/happystudy/korean-spelling/sw.js').read_text(encoding='utf-8')
        mantxt = pathlib.Path('/workspace/work/happystudy/korean-spelling/manifest.webmanifest').read_text(encoding='utf-8')
        hubtxt = pathlib.Path('/workspace/work/happystudy/index.html').read_text(encoding='utf-8')
        hubsw = pathlib.Path('/workspace/work/happystudy/sw.js').read_text(encoding='utf-8')
        pubb = pathlib.Path('/workspace/work/happystudy/korean-spelling/index.html').read_text(encoding='utf-8')
        minib = pathlib.Path('/workspace/mini-apps/korean-spelling/index.html').read_text(encoding='utf-8')
        chk('V02 버전 v15(sw·manifest·허브 카드·허브 SW)와 공개본 🧪 0',
            "korean-spelling-v16" in swtxt and '304문제' in mantxt and '정복률 보드' in mantxt and '오답 낱말' in mantxt and '예쁜 글씨' in mantxt and '23종' in mantxt and '12칸' in mantxt
            and '정복률 보드' in hubtxt and '오답 낱말' in hubtxt and '304문제' in hubtxt and '예쁜 글씨' in hubtxt and '23종' in hubtxt and "hub-v23" in hubsw
            and pubb.count('🧪') == 0 and '🧪 테스트 리모컨' in minib and 'KSPDF' in minib and 'buildRepeat' in minib and 'BOARD_AREAS' in minib, swtxt[:0])

        rx = pg.evaluate("""() => {
          const all = QUIZ.items.map(q => ({id: q.id, rx: KSDEBUG.prescribeQuiz(q, q.options[(q.a + 1) % q.options.length])}));
          const bad = all.filter(x => !x.rx || x.rx.length < 5).map(x => x.id);
          const max = Math.max(...all.map(x => x.rx.length));
          const pick = id => all.find(x => x.id === id).rx;
          const byId = {}; all.forEach(x => byId[x.id] = x.rx);
          return {bad: bad.slice(0, 8), nbad: bad.length, max: max,
            s01: byId.q01, s03: byId.q03, s09: byId.q09, s15: byId.q15, s21: byId.q21, s27: byId.q27,
            s31: byId.q31, s34: byId.q34, s41: byId.q41, s46: byId.q46, s61: byId.q61, s141: byId.q141, s181: byId.q181,
            s185: byId.q185, s225: byId.q225, s229: byId.q229, s242: byId.q242};
        }""")
        chk('V03 퀴즈 304문항 전수 맞춤법 처방 한 줄 생성(빈값 0)', rx['nbad'] == 0 and rx['max'] < 180, (rx['nbad'], rx['max']))
        chk('V04 처방 팩트 — 되·돼 / 안·않 / 로서·로써 / 던·든 / 띄어쓰기',
            '되어’의 준말' in rx['s01'] and '‘하’' in rx['s03'] and '‘아니’의 준말' in rx['s09'] and '아니하-’' in rx['s15']
            and '자격' in rx['s21'] and '수단' in rx['s27'] and '과거' in rx['s31'] and '고를' in rx['s34'] and '띄어쓰기' in rx['s41'], (rx['s01'], rx['s21'], rx['s31'], rx['s41']))
        chk('V05 처방 팩트 — 헷갈리는 어휘 / 히·이 / 관용구 / 붙여·띄어 방향',
            '금새' in rx['s61'] and '금세' in rx['s61'] and '-히' in rx['s141'] and 'ㅅ·ㅂ' in rx['s185']
            and '한 단어' not in rx['s225'] and '유비무환' in rx['s225']
            and '붙여' in rx['s229'] and '붙여' in rx['s46'] and '띄어' in rx['s242'], (rx['s46'], rx['s229'], rx['s242']))
        drx = pg.evaluate("""() => ({
          a: KSDEBUG.prescribeDict('아기가 바긋 우섯어요', '아기가 방긋 웃었어요.', 'tip'),
          b: KSDEBUG.prescribeDict('아기가방긋웃었어요', '아기가 방긋 웃었어요.', 'tip'),
          c: KSDEBUG.prescribeDict('꽃이 활짝 피여요', '꽃이 활짝 피었어요.', 'tip')
        })""")
        chk('V06 받아쓰기 처방 — 글자 교정·띄어쓰기·받침', '→' in drx['a'] and '띄어쓰기' in drx['b'] and '‘여’ → ‘었' in drx['c'], drx)

        pg.click('#tsStart')
        pg.wait_for_timeout(300)
        home = pg.evaluate("""() => ({
          tools: [...document.querySelectorAll('#sc-home .home-tools .htool')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()),
          sub: document.getElementById('homeWeakSub').innerText,
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('V07 홈 도구 — 약점 집중 복습·종이 받아쓰기 버튼', len(home['tools']) == 2 and '약점 집중 복습' in home['tools'][0] and '종이 받아쓰기' in home['tools'][1]
            and home['sub'] == '틀린 문제 모아 다시' and home['sw'] <= home['iw'] + 1, home)
        pg.screenshot(path=str(SHOTS / '00-home-tools.png'))

        # 홈 약점 버튼(오답 없음) → 오답노트 탭
        pg.click('#homeWeakBtn')
        pg.wait_for_timeout(120)
        v08 = pg.evaluate("({screen: document.querySelector('.screen:not([hidden])').dataset.screen, empty: !!document.querySelector('#wrongList .empty'), wpHidden: document.getElementById('weakPanel').hidden})")
        chk('V08 홈 약점 버튼 → 오답노트(빈 상태)', v08['screen'] == 'wrong' and v08['empty'] and v08['wpHidden'], v08)

        # ── 퀴즈: 일반 2오답 → 처방·약점 집중 복습 ──
        pg.click('.tab[data-tab="quiz"]')
        pg.wait_for_timeout(100)
        pg.click('#quizChips .chip[data-qcat="idiom"]')
        pg.wait_for_timeout(100)
        wrong_ids = []
        m = answer(pg, False)
        wrong_ids.append(m['id'])
        rx1 = pg.evaluate("""() => ({
          feed: (document.querySelector('.feed') || {}).innerText || '',
          rx: (document.querySelector('#quizBody .rxline') || {}).innerText || '',
          rule: (document.querySelector('#quizBody .feed') || {}).innerText || ''
        })""")
        chk('V09 퀴즈 오답 → 🩺 처방 한 줄 + 기존 해설 유지', '처방' in rx1['rx'] and m['rule'] in rx1['feed'] and '정답은' in rx1['feed'], rx1['rx'][:100])
        pg.screenshot(path=str(SHOTS / '01-quiz-rx.png'))
        pg.click('#qNext')
        pg.wait_for_timeout(50)
        for k in range(9):
            if k == 1:
                m2 = answer(pg, False)
                wrong_ids.append(m2['id'])
            else:
                answer(pg, True)
            if k < 8:
                pg.click('#qNext')
                pg.wait_for_timeout(45)
        pg.click('#qNext')
        pg.wait_for_timeout(120)
        sc = pg.evaluate("""() => ({title: (document.querySelector('.score-t') || {}).innerText || '',
          stamp: document.querySelector('.stamp') ? document.querySelector('.stamp').innerText.replace(/\\s+/g, '') : '',
          weakBtn: (document.querySelector('#qWeakRetry') || {}).innerText || ''})""")
        chk('V10 퀴즈 결과 → 「틀린 2문제만 다시 풀기」 약점 버튼', sc['stamp'] == '8/10' and sc['title'] == '사자성어·관용구 10문제'
            and '약점 집중 복습' in sc['weakBtn'] and '틀린 2문제만' in sc['weakBtn'], sc)
        pg.screenshot(path=str(SHOTS / '02-quiz-scorecard-weak.png'))
        pg.click('#qWeakRetry')
        pg.wait_for_timeout(120)
        wk0 = pg.evaluate("""() => ({top: (document.querySelector('#quizBody .weaktop') || {}).innerText || '',
          idx: (document.querySelector('.qidx') || {}).innerText || '',
          pressed: [...document.querySelectorAll('#quizChips .chip[aria-pressed="true"]')].map(c => c.innerText),
          wrongKeys: Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:quiz:') === 0).length})""")
        wm1 = match(pg)
        chk('V11 약점 집중 복습 시작 — 틀린 2문제만 · 1/2', '약점 집중 복습' in wk0['top'] and '1 / 2' in wk0['idx']
            and wm1['id'] in wrong_ids and wk0['wrongKeys'] == 2, (wk0, wm1))
        pg.screenshot(path=str(SHOTS / '03-weak-quiz.png'))
        answer(pg, True)
        pg.wait_for_timeout(50)
        pg.click('#qNext')
        pg.wait_for_timeout(60)
        wm2 = match(pg)
        left1 = pg.evaluate("Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:quiz:') === 0)")
        answer(pg, False)
        pg.wait_for_timeout(50)
        pg.click('#qNext')
        pg.wait_for_timeout(120)
        avg = pg.evaluate("""() => ({
          title: (document.querySelector('.score-t') || {}).innerText || '',
          stamp: document.querySelector('.stamp') ? document.querySelector('.stamp').innerText.replace(/\\s+/g, '') : '',
          weakBtn: (document.querySelector('#qWeakRetry') || {}).innerText || '',
          tries: JSON.parse(localStorage.getItem('ks:wrong:quiz:' + %s) || '{}').tries || 0
        })""" % json.dumps(wm2['id']))
        chk('V12 약점 복습 — 맞힌 문제는 오답노트에서 제거 · 틀린 문제는 다시 저장(tries 2)',
            left1 == ['ks:wrong:quiz:' + wm2['id']] or len(left1) == 1, left1)
        chk('V13 약점 복습 결과 — 1/2 완료·틀린 1개 한 번 더', avg['title'] == '🎯 약점 집중 복습 완료' and avg['stamp'] == '1/2'
            and '틀린 1개 한 번 더' in avg['weakBtn'] and avg['tries'] == 2, avg)
        pg.click('#qWeakRetry')
        pg.wait_for_timeout(100)
        answer(pg, True)
        pg.click('#qNext')
        pg.wait_for_timeout(100)
        fin = pg.evaluate("""() => ({
          title: (document.querySelector('.score-t') || {}).innerText || '',
          msg: (document.querySelector('.score-s') || {}).innerText || '',
          stamp: document.querySelector('.stamp') ? document.querySelector('.stamp').innerText.replace(/\\s+/g, '') : '',
          again: (document.querySelector('#qAgain') || {}).innerText || '',
          wrongKeys: Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:quiz:') === 0).length
        })""")
        chk('V14 약점 모두 정복 — 1/1·오답 제거·메시지', fin['stamp'] == '1/1' and '모두 맞혔어요' in fin['msg'] and fin['wrongKeys'] == 0
            and fin['again'] == '약점 다시 모으기', fin)
        pg.click('#qAgain')
        pg.wait_for_timeout(100)
        chk('V15 약점 다시 모으기(남은 약점 0 → 전체 새 판)', pg.inner_text('.qidx') == '1 / 10'
            and pg.evaluate("!document.querySelector('#quizBody .weaktop')"))

        # ── 받아쓰기 오답 → 처방·약점 버튼 ──
        pg.click('.tab[data-tab="dictation"]')
        pg.wait_for_timeout(100)
        pg.click('#levelChips .chip[data-level="0"]')
        pg.wait_for_timeout(80)
        pg.fill('#dictInput', '아기가 바긋 우섯어요')
        pg.click('#btnCheck')
        pg.wait_for_timeout(100)
        dr1 = pg.evaluate("""() => ({
          rx: (document.querySelector('#dictResult .rxline') || {}).innerText || '',
          btn: (document.querySelector('#dictWeakStart') || {}).innerText || '',
          tip: (document.querySelector('#dictResult .tip') || {}).innerText || ''
        })""")
        chk('V16 받아쓰기 오답 → 처방 한 줄·약점 복습 버튼', '처방' in dr1['rx'] and '→' in dr1['rx'] and '약점 집중 복습' in dr1['btn'] and '1문장' in dr1['btn'] and dr1['tip'], dr1['rx'][:90])
        pg.screenshot(path=str(SHOTS / '04-dict-rx.png'))
        pg.click('#sentGrid button[data-si="1"]')
        pg.wait_for_timeout(80)
        pg.fill('#dictInput', '꽃이 활짝 피여요')
        pg.click('#btnCheck')
        pg.wait_for_timeout(100)
        dr2 = pg.evaluate("({rx: (document.querySelector('#dictResult .rxline')||{}).innerText||'', btn: (document.querySelector('#dictWeakStart')||{}).innerText||''})")
        chk('V17 받아쓰기 오답 2 — 처방·2문장 약점 버튼', '‘여’ → ‘었' in dr2['rx'] and '2문장' in dr2['btn'], dr2)

        # ── 오답노트 약점 패널 ──
        pg.click('.tab[data-tab="quiz"]')
        pg.wait_for_timeout(80)
        pg.click('#quizChips .chip[data-qcat="dwa"]')
        pg.wait_for_timeout(80)
        qa = answer(pg, False)
        pg.click('#qNext')
        pg.wait_for_timeout(50)
        qb = answer(pg, False)
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(120)
        wp = pg.evaluate("""() => ({
          hidden: document.getElementById('weakPanel').hidden,
          text: document.getElementById('weakPanel').innerText.replace(/\\s+/g, ' ').trim(),
          qbtn: !!document.querySelector('#weakQuizBtn'), dbtn: !!document.querySelector('#weakDictBtn'), pbtn: !!document.querySelector('#weakPdfBtn'),
          cards: document.querySelectorAll('#wrongList .wcard').length,
          wrx: document.querySelectorAll('#wrongList .wrx').length,
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('V18 오답노트 약점 패널 — 퀴즈 2·받아쓰기 2 요약 + 버튼 3개 + 카드 전부 처방',
            (not wp['hidden']) and '퀴즈 2' in wp['text'] and '받아쓰기 2' in wp['text'] and '되·돼 / 안·않 2' in wp['text']
            and wp['qbtn'] and wp['dbtn'] and wp['pbtn'] and wp['cards'] == 4 and wp['wrx'] == 4 and wp['sw'] <= wp['iw'] + 1, wp)
        pg.screenshot(path=str(SHOTS / '05-wrong-weak-panel.png'))

        # 받아쓰기 약점 다시 쓰기
        pg.click('#weakDictBtn')
        pg.wait_for_timeout(150)
        wb0 = pg.evaluate("""() => ({
          screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          bar: document.getElementById('weakBar').innerText.replace(/\\s+/g, ' ').trim(),
          barHidden: document.getElementById('weakBar').hidden,
          no: document.getElementById('dictNo').innerText,
          cur: (document.querySelector('#sentGrid button.cur') || {}).getAttribute ? document.querySelector('#sentGrid button.cur').getAttribute('data-si') : null,
          next: document.getElementById('btnNext').innerText
        })""")
        chk('V19 받아쓰기 약점 집중 복습 시작 — 약점 바 1/2·맞힘 0', wb0['screen'] == 'dictation' and not wb0['barHidden']
            and '1 / 2' in wb0['bar'] and '맞힘 0' in wb0['bar'] and wb0['cur'] in ('0', '1'), wb0)
        pg.screenshot(path=str(SHOTS / '06-weak-dict.png'))
        # 현재 약점 문장 정답 입력
        ans1 = pg.evaluate("DICT.levels[0].sentences[Number(document.querySelector('#sentGrid button.cur').getAttribute('data-si'))].t")
        pg.fill('#dictInput', ans1)
        pg.click('#btnCheck')
        pg.wait_for_timeout(100)
        wb1 = pg.evaluate("""() => ({
          bar: document.getElementById('weakBar').innerText.replace(/\\s+/g, ' ').trim(),
          next: document.getElementById('btnNext').innerText,
          dictWrong: Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:dict:') === 0).length,
          rx: (document.querySelector('#dictResult .result-head') || {}).innerText || ''
        })""")
        chk('V20 약점 받아쓰기 정답 → 오답 제거·맞힘 1', '맞힘 1' in wb1['bar'] and wb1['dictWrong'] == 1 and wb1['next'] == '다음 약점 문장 ›', wb1)
        pg.click('#btnNext')
        pg.wait_for_timeout(100)
        ans2 = pg.evaluate("DICT.levels[0].sentences[Number(document.querySelector('#sentGrid button.cur').getAttribute('data-si'))].t")
        pg.fill('#dictInput', ans2)
        pg.click('#btnCheck')
        pg.wait_for_timeout(100)
        wb2 = pg.evaluate("""() => ({
          bar: document.getElementById('weakBar').innerText.replace(/\\s+/g, ' ').trim(),
          next: document.getElementById('btnNext').innerText,
          dictWrong: Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:dict:') === 0).length
        })""")
        chk('V21 약점 받아쓰기 2/2 정답 → 끝내기 버튼·오답 0', '맞힘 2' in wb2['bar'] and wb2['next'] == '약점 복습 끝내기' and wb2['dictWrong'] == 0, wb2)
        pg.click('#btnNext')
        pg.wait_for_timeout(120)
        wb3 = pg.evaluate("({hidden: document.getElementById('weakBar').hidden, toast: document.getElementById('toast').innerText})")
        chk('V22 약점 받아쓰기 모두 통과 → 약점 바 닫힘·토스트', wb3['hidden'] and '모두 통과' in wb3['toast'], wb3)

        # 오답노트로 돌아가 약점 퀴즈 시작
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(120)
        wp2 = pg.evaluate("({hasD: !!document.querySelector('#weakDictBtn'), hasP: !!document.querySelector('#weakPdfBtn'), hasQ: !!document.querySelector('#weakQuizBtn'), text: document.getElementById('weakPanel').innerText.replace(/\\s+/g, ' ').trim()})")
        chk('V23 약점 패널 갱신 — 받아쓰기 약점 정복 후 퀴즈 버튼만', wp2['hasQ'] and not wp2['hasD'] and not wp2['hasP'] and '퀴즈 2' in wp2['text'], wp2)
        pg.click('#weakQuizBtn')
        pg.wait_for_timeout(120)
        wq = pg.evaluate("""() => ({screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          top: (document.querySelector('#quizBody .weaktop') || {}).innerText || '',
          idx: (document.querySelector('.qidx') || {}).innerText || ''})""")
        chk('V24 오답노트 「퀴즈 약점 다시 풀기」 → 약점 라운드 2문제', wq['screen'] == 'quiz' and '약점 집중 복습' in wq['top'] and wq['idx'] == '1 / 2', wq)

        # ── PDF: 단계별 + 약점 문장 ──
        # 약점 받아쓰기 PDF용으로 기초 2·3·4번 문장 오답 3건 저장(내용은 실제 문장)
        pg.evaluate("""() => {
          const s = DICT.levels[0].sentences;
          [2, 3, 4].forEach((i, k) => {
            const it = s[i];
            localStorage.setItem('ks:wrong:dict:e12:' + i, JSON.stringify({
              type: 'dict', level: 'e12', idx: i, t: it.t, mine: '바르지 않은 답 ' + k,
              tip: it.tip, at: Date.now() + 100 + k, tries: 1
            }));
          });
        }""")
        pg.click('.tab[data-tab="home"]')
        pg.wait_for_timeout(100)
        pg.click('#homePdfBtn')
        pg.wait_for_timeout(200)
        pm0 = pg.evaluate("""() => ({
          hidden: document.getElementById('pdfModal').hidden,
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => [c.dataset.pdfLevel, c.innerText.trim(), c.getAttribute('aria-pressed')]),
          note: document.getElementById('pdfNote').innerText,
          title: document.getElementById('pdfTitle').innerText,
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('V25 PDF 선택 창 — 단계 4종(+약점) · 현재 단계 기본 선택', not pm0['hidden'] and [o[0] for o in pm0['opts']][:4] == ['e12', 'e34', 'e56', 'gen']
            and any(o[0] == 'weak' and '약점 문장 3' in o[1] for o in pm0['opts']) and '초1~2 기초' in pm0['note'] and pm0['sw'] <= pm0['iw'] + 1, pm0)
        pg.screenshot(path=str(SHOTS / '07-pdf-modal.png'))
        # e34 선택 → 빌드 → 다운로드
        pg.click('#pdfLevelOpts .chip[data-pdf-level="e34"]')
        pg.wait_for_timeout(80)
        note_e34 = pg.inner_text('#pdfNote')
        chk('V26 단계 칩 선택 → 안내 문구 갱신', '초3~4 실력' in note_e34 and '5문장' in note_e34, note_e34)
        pg.click('#pdfGo')
        pg.wait_for_timeout(900)
        done = pg.evaluate("""() => ({
          doneHidden: document.getElementById('pdfDoneModal').hidden,
          modalHidden: document.getElementById('pdfModal').hidden,
          name: document.getElementById('pdfDoneName').innerText,
          meta: document.getElementById('pdfDoneMeta').innerText,
          note: document.getElementById('pdfDoneNote').innerText,
          shareHidden: document.getElementById('pdfShareBtn').hidden,
          save: !!document.getElementById('pdfSaveBtn')
        })""")
        meta_e34 = pg.evaluate("KSDEBUG.pdfMeta()")
        chk('V27 PDF 완성 창 — 파일명·2쪽·5문장·KB·다운로드', (not done['doneHidden']) and done['modalHidden']
            and done['name'].startswith('받아쓰기_연습지_초3~4실력_') and done['name'].endswith('.pdf')
            and '2쪽' in done['meta'] and '5문장' in done['meta'] and 'KB' in done['meta'] and done['save']
            and meta_e34['pages'] == 2 and meta_e34['items'] == 5 and meta_e34['len'] > 150000, (done, meta_e34))
        pg.screenshot(path=str(SHOTS / '08-pdf-done.png'))
        with pg.expect_download() as dl:
            pg.click('#pdfSaveBtn')
        d = dl.value
        e34_path = OUT / 'worksheet_e34.pdf'
        d.save_as(str(e34_path))
        chk('V28 PDF 다운로드 이벤트 — 파일명·크기 일치', d.suggested_filename == meta_e34['filename'] and e34_path.stat().st_size == meta_e34['len'],
            (d.suggested_filename, e34_path.stat().st_size, meta_e34['len']))
        # 뒤로가기로 완성 창 닫기
        pg.go_back()
        pg.wait_for_timeout(300)
        back_ok = pg.evaluate("({doneHidden: document.getElementById('pdfDoneModal').hidden, screen: document.querySelector('.screen:not([hidden])').dataset.screen})")
        chk('V29 폰 뒤로가기 → PDF 완성 창 닫힘', back_ok['doneHidden'] and back_ok['screen'] == 'home', back_ok)

        # 약점 문장 PDF
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(100)
        pg.click('#weakPdfBtn')
        pg.wait_for_timeout(150)
        pmw = pg.evaluate("""() => ({
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => [c.dataset.pdfLevel, c.innerText.trim(), c.getAttribute('aria-pressed')]),
          note: document.getElementById('pdfNote').innerText
        })""")
        chk('V30 약점 받아쓰기 PDF — 약점 문장 3 선택·내 답/처방 안내', any(o[0] == 'weak' and o[2] == 'true' for o in pmw['opts'])
            and '약점 문장 3개' in pmw['note'] and '처방' in pmw['note'], pmw)
        pg.click('#pdfGo')
        pg.wait_for_timeout(700)
        meta_w = pg.evaluate("KSDEBUG.pdfMeta()")
        chk('V31 약점 받아쓰기 PDF 빌드 — 2쪽·3문장·약점 파일명', meta_w['pages'] == 2 and meta_w['items'] == 3 and meta_w['level'] == 'weak'
            and meta_w['filename'].startswith('받아쓰기_연습지_약점문장_'), meta_w)
        (OUT / 'worksheet_weak.pdf').write_bytes(base64.b64decode(pg.evaluate("KSDEBUG.pdfB64()")))
        for i in (0, 1):
            png = pg.evaluate("i=>KSDEBUG.pdfPage(i)", i)
            (OUT / ('worksheet_weak_p%d.png' % (i + 1))).write_bytes(base64.b64decode(png.split(',')[1]))
        pg.click('#pdfDoneClose')
        pg.wait_for_timeout(100)

        # 단계 4종 전수 빌드
        alllv = pg.evaluate("""() => {
          const out = {};
          for (const k of ['e12', 'e34', 'e56', 'gen']) {
            const m = KSDEBUG.pdfBuild(k);
            out[k] = m ? {pages: m.pages, items: m.items, len: m.len, filename: m.filename, b64: KSDEBUG.pdfB64().length, p0: KSDEBUG.pdfPage(0).length, p1: KSDEBUG.pdfPage(1).length} : null;
          }
          return out;
        }""")
        ok_all = all(alllv[k] and alllv[k]['pages'] == 2 and alllv[k]['items'] == 5 and alllv[k]['b64'] > 100000
                     and alllv[k]['p0'] > 20000 and alllv[k]['p1'] > 20000 for k in ['e12', 'e34', 'e56', 'gen'])
        chk('V32 A4 받아쓰기 PDF 4단계 전수 빌드(2쪽·5문장·비어 있지 않음)', ok_all, {k: {kk: alllv[k][kk] for kk in ('pages', 'items', 'len')} for k in alllv})

        # 390 레이아웃: PDF 모달 열림 상태 포함
        pg.click('.tab[data-tab="home"]')
        pg.wait_for_timeout(80)
        pg.click('#homePdfBtn')
        pg.wait_for_timeout(100)
        ov1 = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, cardW: document.querySelector('#pdfModal .sheet-card').getBoundingClientRect().width, modalHidden: document.getElementById('pdfModal').hidden})")
        pg.click('#pdfCancel')
        pg.wait_for_timeout(80)
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(80)
        ov2 = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        chk('V33 390×844 — 새 UI·PDF 모달 가로 넘침 0', ov1['sw'] <= ov1['iw'] + 1 and ov1['cardW'] <= ov1['iw'] + 1 and not ov1['modalHidden'] and ov2['sw'] <= ov2['iw'] + 1, (ov1, ov2))
        ctx.close()
        br.close()

        # ══════════ 2. 320×568 소형 ══════════
        br, ctx, pg = open_page(pw, BASE, 'pwa-320', init='window.__KSRACE_DEBUG__ = true;',
                                viewport={'width': 320, 'height': 568})
        pg.click('#tsStart')
        pg.wait_for_timeout(200)
        small = pg.evaluate("""() => ({home: {sw: document.documentElement.scrollWidth, iw: window.innerWidth}})
        """)
        pg.click('#homePdfBtn')
        pg.wait_for_timeout(120)
        small['modal'] = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, cardW: document.querySelector('#pdfModal .sheet-card').getBoundingClientRect().width})")
        pg.screenshot(path=str(SHOTS / '09-pdf-modal-320.png'))
        pg.click('#pdfCancel')
        pg.wait_for_timeout(80)
        pg.evaluate("""() => { localStorage.setItem('ks:wrong:quiz:q01', JSON.stringify({type:'quiz', id:'q01', cat:'dwa', prompt:'그렇게 하면 안 ___.', options:['되','돼'], a:1, rule:'x', chosenTxt:'되', rightTxt:'돼', at:Date.now()})); }""")
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(120)
        small['wrong'] = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        pg.screenshot(path=str(SHOTS / '10-wrong-weak-320.png'))
        chk('V34 320×568 — 홈·PDF 모달·약점 패널 가로 넘침 0', all(v['sw'] <= v['iw'] + 1 for v in small.values()) and small['modal']['cardW'] <= small['modal']['iw'] + 1, small)
        ctx.close()
        br.close()

        # ══════════ 3. 미니앱 (피클 전용 리모컨·v12 동작) ══════════
        br, ctx, pg = open_page(pw, MINI, 'mini', init='window.__PICKLE_MINIAPP__ = true; window.__KSRACE_DEBUG__ = true;', dpr=1)
        mini0 = pg.evaluate("""() => ({remote: !!document.querySelector('#hjTestBtn'), v12: !!(window.KSDEBUG && typeof window.KSDEBUG.pdfBuild === 'function'),
          weakPanel: !!document.getElementById('weakPanel'), pdfModal: !!document.getElementById('pdfModal'), sw: document.documentElement.scrollWidth, iw: window.innerWidth})""")
        chk('V35 미니앱 — v12 코드·테스트 리모컨·약점 패널·PDF 모달 존재', mini0['remote'] and mini0['v12'] and mini0['weakPanel'] and mini0['pdfModal'], mini0)
        pg.click('#hjTestBtn')
        pg.wait_for_timeout(120)
        pg.evaluate("[...document.querySelectorAll('#hjTestPanel button')].find(b => b.innerText.indexOf('오답 5건') >= 0).click()")
        pg.wait_for_timeout(250)
        m1 = pg.evaluate("""() => ({cards: document.querySelectorAll('#wrongList .wcard').length, wrx: document.querySelectorAll('#wrongList .wrx').length,
          weakHidden: document.getElementById('weakPanel').hidden, weakText: document.getElementById('weakPanel').innerText.replace(/\\s+/g, ' ').trim(),
          qbtn: (document.querySelector('#weakQuizBtn') || {}).innerText || '', badge: document.getElementById('tabWrongN').innerText})""")
        chk('V36 미니앱 — 오답 5건 채우기 → 약점 패널·처방 5개', m1['cards'] == 5 and m1['wrx'] == 5 and not m1['weakHidden'] and '퀴즈 5' in m1['weakText'] and '5' in m1['qbtn'] and m1['badge'] == '5', m1)
        pg.screenshot(path=str(SHOTS / '11-mini-wrong-weak.png'))
        pg.click('#weakQuizBtn')
        pg.wait_for_timeout(150)
        m2 = pg.evaluate("({top: (document.querySelector('#quizBody .weaktop')||{}).innerText||'', idx: (document.querySelector('.qidx')||{}).innerText||'', screen: document.querySelector('.screen:not([hidden])').dataset.screen})")
        mm = match(pg)
        ans = answer(pg, True)
        m3 = pg.evaluate("Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:quiz:') === 0).length")
        chk('V37 미니앱 — 약점 퀴즈 시작·정답 → 오답 4건', m2['screen'] == 'quiz' and '약점 집중 복습' in m2['top'] and m2['idx'] == '1 / 5' and ans['n'] == 1 and m3 == 4, (m2, m3))
        # 미니앱 PDF 빌드 (이름 지정 폰트)
        mp = pg.evaluate("""() => { try { const m = KSDEBUG.pdfBuild('e12'); return m ? {pages: m.pages, items: m.items, len: m.len, filename: m.filename, b64: KSDEBUG.pdfB64().length, p0: KSDEBUG.pdfPage(0).length} : null; } catch(e) { return {err: String(e)}; } }""")
        (OUT / 'worksheet_mini_e12.pdf').write_bytes(base64.b64decode(pg.evaluate("KSDEBUG.pdfB64()")))
        for i in (0, 1):
            png = pg.evaluate("i=>KSDEBUG.pdfPage(i)", i)
            (OUT / ('worksheet_mini_p%d.png' % (i + 1))).write_bytes(base64.b64decode(png.split(',')[1]))
        chk('V38 미니앱 — A4 PDF 빌드(2쪽·5문장) 성공', mp and mp.get('pages') == 2 and mp.get('items') == 5 and mp.get('len', 0) > 150000 and mp.get('b64', 0) > 100000, mp and {k: mp[k] for k in ('pages', 'items', 'len', 'b64', 'p0')})
        ctx.close()
        br.close()

        # ══════════ 5. v13: 유형별 정복률 보드 · 외래어 40문항 · 오답 낱말 반복 쓰기 PDF ══════════
        # (a) v12 백업(원본 264문항·140문장·64장)과 비교 + 외래어 40문항 정적 검사
        br, ctx, pg_b = open_page(pw, 'http://127.0.0.1:8977/backup/20261221-spelling-v13/pwa-korean-spelling/', 'backup-v12')
        backup = pg_b.evaluate("() => ({items: QUIZ.items, dict: DICT, rules: RULES})")
        ctx.close(); br.close()
        chk('W00 v12 백업 데이터 로드(264·140·64)', len(backup['items']) == 264 and len(backup['rules']) == 64
            and sum(len(l['sentences']) for l in backup['dict']['levels']) == 140, len(backup['items']))

        br, ctx, pg = open_page(pw, BASE, 'v13', init='window.__KSRACE_DEBUG__ = true;')
        pg.wait_for_timeout(200)
        d0 = pg.evaluate("""(bk) => {
          const cur = JSON.parse(JSON.stringify(QUIZ.items.slice(0, 264)));
          const loan = QUIZ.items.filter(q => q.cat === 'loan');
          const bad = loan.filter(q => q.prompt.indexOf('___') < 0 || q.options.length !== 2 || q.a < 0 || q.a > 1 || q.id < 'q265' || q.id > 'q304' || !q.rule);
          const dup = loan.filter(q => q.options[0] === q.options[1]);
          const ids = new Set(QUIZ.items.map(q => q.id));
          const allowPrompt = ['q35','q65','q66','q83','q162','q297'];
          const allowRule = ['q09','q65','q66','q99','q102','q114','q162','q193','q201','q297'];
          const allowOpts = ['q65','q66','q99','q162','q297'];
          const badPrompt = [], badRule = [], badOpts = [], badAns = [];
          for (let i = 0; i < 264; i++) {
            const a = bk.items[i], b = cur[i];
            if (a.id !== b.id) badPrompt.push(a.id + ':id');
            if (a.prompt !== b.prompt && allowPrompt.indexOf(a.id) < 0) badPrompt.push(a.id);
            if (a.rule !== b.rule && allowRule.indexOf(a.id) < 0) badRule.push(a.id);
            const aset = a.options.slice().sort().join('|'), bset = b.options.slice().sort().join('|');
            if (aset !== bset && allowOpts.indexOf(a.id) < 0) badOpts.push(a.id);
            if (a.options[a.a] !== b.options[b.a] && allowOpts.indexOf(a.id) < 0) badAns.push(a.id);
          }
          const dictDiff = [];
          DICT.levels.forEach((lv, li) => lv.sentences.forEach((s, i) => {
            const o = bk.dict.levels[li].sentences[i];
            if (s.t !== o.t || s.tag !== o.tag || s.tip !== o.tip) dictDiff.push(lv.key + ':' + i);
          }));
          const deep = QUIZ.items.filter(q => q.conf && q.why && q.tip && q.ex && q.ex.length >= 2 && q.ex.every(x => /^[○✕]/.test(x)));
          const ansPos = [0, 0]; QUIZ.items.forEach(q => ansPos[q.a]++);
          return {sameRules: JSON.stringify(RULES) === JSON.stringify(bk.rules),
            badPrompt, badRule, badOpts, badAns, dictDiff, deep: deep.length, ansPos,
            total: QUIZ.items.length, loan: loan.length, bad: bad.length, dup: dup.length, ids: ids.size,
            cats: QUIZ.cats.map(c => c.key + ':' + c.name),
            lastIds: loan.map(q => q.id).filter((x, i) => i === 0 || i === 39)};
        }""", backup)
        chk('W01 v12 원본 보존(감사 교정 12문항·DICT 4팁만 변경) + 외래어 40문항 + 304문항 심화 해설 보유·정답 위치 균형',
            d0['sameRules'] and not d0['badPrompt'] and not d0['badRule'] and not d0['badOpts'] and not d0['badAns']
            and d0['dictDiff'] == ['e12:6', 'e12:10', 'e12:12', 'e34:29']
            and d0['deep'] == 304 and d0['ansPos'] == [152, 152] and d0['total'] == 304 and d0['loan'] == 40
            and d0['bad'] == 0 and d0['dup'] == 0 and d0['ids'] == 304 and d0['cats'][-1] == 'loan:외래어 표기'
            and d0['lastIds'] == ['q265', 'q304'], d0)
        lrx = pg.evaluate("""() => {
          const loan = QUIZ.items.filter(q => q.cat === 'loan');
          const bad = [], all = {};
          loan.forEach(q => {
            const w = (q.a + 1) % 2;
            const r = KSDEBUG.prescribeQuiz(q, q.options[w]);
            all[q.id] = r;
            if (!r || r.length < 8 || r.length > 170 || r.indexOf(q.options[q.a]) < 0) bad.push(q.id);
          });
          return {bad: bad.slice(0, 6), nbad: bad.length, n: loan.length,
            max: Math.max.apply(null, Object.keys(all).map(k => all[k].length)),
            q265: all.q265, q267: all.q267, q277: all.q277, q283: all.q283, q302: all.q302, q303: all.q303, q304: all.q304};
        }""")
        chk('W02 외래어 40문항 전수 처방 한 줄 — 정답 표기 포함·빈값 0',
            lrx['n'] == 40 and lrx['nbad'] == 0 and lrx['max'] < 170, (lrx['nbad'], lrx['max'], lrx['bad']))
        chk('W03 외래어 처방 팩트 — 케이크·액세서리·카페(제4항)·슈퍼마켓(받침)·애플리케이션·시디·레저',
            '케익' in lrx['q265'] and '케이크' in lrx['q265'] and '엑세서리' in lrx['q267']
            and '제4항' in lrx['q277'] and '까페' in lrx['q277'] and '받침' in lrx['q283']
            and '애플리케이션' in lrx['q302'] and '어플리케이션' in lrx['q302'] and '제4항' in lrx['q303'] and '레져' in lrx['q304'],
            (lrx['q265'][:70], lrx['q277'][:70], lrx['q304'][:70]))

        # (b) 홈 보드 버튼 + 빈 보드
        pg.click('#tsStart')
        pg.wait_for_timeout(250)
        h0 = pg.evaluate("""() => ({
          tools: document.querySelectorAll('#sc-home .home-tools .htool').length,
          old: [...document.querySelectorAll('#sc-home .home-tools .htool')].map(b => b.innerText.replace(/\\s+/g, ' ').trim()),
          board: !!document.getElementById('homeBoardBtn'),
          bsub: document.getElementById('homeBoardSub').innerText,
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('W04 홈 — v12 도구 2개 유지 + 유형별 정복률 보드 버튼(안내 한 줄)',
            h0['tools'] == 2 and '약점 집중 복습' in h0['old'][0] and '종이 받아쓰기' in h0['old'][1]
            and h0['board'] and h0['bsub'] == '맞춤법·띄어쓰기·외래어·받아쓰기 누적 정답률' and h0['sw'] <= h0['iw'] + 1, h0)
        pg.screenshot(path=str(SHOTS / '20-home-board.png'))
        pg.click('#homeBoardBtn')
        pg.wait_for_timeout(250)
        b0 = pg.evaluate("""() => {
          const cards = [...document.querySelectorAll('#boardList .bcard')];
          return {screen: document.querySelector('.screen:not([hidden])').dataset.screen,
            title: document.querySelector('.board-title').innerText,
            sum: document.getElementById('boardSum').innerText.replace(/\\s+/g, ' '),
            areas: cards.map(c => c.getAttribute('data-area')),
            masters: cards.map(c => c.querySelector('.bmaster').innerText),
            stats: cards.map(c => c.querySelector('.bcard-stat').innerText.replace(/\\s+/g, ' ')),
            subs: cards.map(c => c.querySelectorAll('.bsub').length),
            weakRows: document.querySelectorAll('.bsub.weak').length,
            acts: cards.map(c => [...c.querySelectorAll('.bact')].map(x => x.innerText.trim())),
            names: cards.map(c => c.querySelector('.bcard-tt b').innerText),
            sw: document.documentElement.scrollWidth, iw: window.innerWidth};
        }""")
        chk('W05 빈 정복률 보드 — 4영역(맞춤법·띄어쓰기·외래어·받아쓰기)·시작 전·약점 집중 복습/오답 쓰기 PDF',
            b0['screen'] == 'board' and b0['title'] == '유형별 정복률 보드'
            and b0['areas'] == ['grammar', 'space', 'loan', 'dict'] and b0['names'] == ['맞춤법', '띄어쓰기', '외래어', '받아쓰기']
            and b0['masters'] == ['시작 전', '시작 전', '시작 전', '시작 전']
            and b0['subs'] == [5, 1, 1, 4] and b0['weakRows'] == 0
            and all('아직 0문제' in x for x in b0['stats']) and '누적 푼 문제 0문제' in b0['sum'] and '—' in b0['sum']
            and all(len(a) == 2 and '약점 집중 복습' in a[0] and '오답 쓰기 PDF' in a[1] for a in b0['acts'])
            and b0['sw'] <= b0['iw'] + 1, b0)
        pg.screenshot(path=str(SHOTS / '21-board-empty.png'))
        pg.click('#boardList .bcard[data-area="loan"] [data-area-pdf]')
        pg.wait_for_timeout(150)
        e1 = pg.evaluate("({toast: document.getElementById('toast').innerText, modalHidden: document.getElementById('pdfModal').hidden})")
        chk('W06 오답 없는 영역 「오답 쓰기 PDF」 → 안내 토스트·창은 안 열림', e1['modalHidden'] and '틀린 낱말이 없어요' in e1['toast'], e1)
        pg.click('#boardPdfAll')
        pg.wait_for_timeout(120)
        e2 = pg.evaluate("({toast: document.getElementById('toast').innerText, modalHidden: document.getElementById('pdfModal').hidden})")
        chk('W07 오답 0개 전체 오답 PDF → 안내 토스트', e2['modalHidden'] and '담긴 오답이 없어요' in e2['toast'], e2)

        # (c) 보드에서 바로 복습 — 기록 없음 → 첫 갈래 10문제
        pg.click('#boardList .bcard[data-area="grammar"] [data-area-focus]')
        pg.wait_for_timeout(250)
        f0 = pg.evaluate("""() => ({screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          idx: (document.querySelector('.qidx') || {}).innerText || '', cat: (document.querySelector('#quizBody .qcat') || {}).innerText || '',
          pressed: [...document.querySelectorAll('#quizChips .chip[aria-pressed="true"]')].map(c => c.innerText),
          weakTop: !!document.querySelector('#quizBody .weaktop'), total: document.querySelectorAll('#quizBody .opt').length})""")
        chk('W08 보드 「약점 집중 복습」(기록 없음) → 첫 갈래 되·돼/안·않 10문제 시작',
            f0['screen'] == 'quiz' and f0['idx'] == '1 / 10' and f0['cat'] == '되·돼 / 안·않'
            and f0['pressed'] == ['되·돼 / 안·않'] and not f0['weakTop'] and f0['total'] == 2, f0)

        # (d) 학습 이력 만들기: 되·돼 8/10 · 띄어쓰기 5/10 · 외래어 9/10 · 받아쓰기 e12 2/3 · e34 1/1
        def run_round(pattern):
            ids = []
            for k, ok in enumerate(pattern):
                m = answer(pg, ok)
                if not ok:
                    ids.append(m['id'])
                if k < len(pattern) - 1:
                    pg.click('#qNext'); pg.wait_for_timeout(35)
            pg.click('#qNext'); pg.wait_for_timeout(120)
            return ids
        dwa_wrong = run_round([True, True, True, False, True, True, False, True, True, True])
        st1 = pg.evaluate("KSDEBUG.statGet('cat', 'dwa')")
        chk('W09 되·돼 8/10 풀이 → 누적 통계 10문제·8정답',
            st1 == {'n': 10, 'ok': 8} and len(dwa_wrong) == 2, (st1, dwa_wrong))
        pg.click('#quizChips .chip[data-qcat="space"]'); pg.wait_for_timeout(120)
        space_wrong = run_round([True, False, True, False, True, False, True, False, False, True])
        pg.click('#quizChips .chip[data-qcat="loan"]'); pg.wait_for_timeout(120)
        loan_wrong = run_round([True, True, True, True, False, True, True, True, True, True])
        st2 = pg.evaluate("({space: KSDEBUG.statGet('cat', 'space'), loan: KSDEBUG.statGet('cat', 'loan')})")
        chk('W10 띄어쓰기 5/10 · 외래어 9/10 → 누적 통계 반영', st2['space'] == {'n': 10, 'ok': 5} and st2['loan'] == {'n': 10, 'ok': 9}, st2)

        pg.click('.tab[data-tab="dictation"]'); pg.wait_for_timeout(150)
        pg.click('#levelChips .chip[data-level="0"]'); pg.wait_for_timeout(80)
        pg.click('#sentGrid button[data-si="0"]'); pg.wait_for_timeout(80)
        pg.fill('#dictInput', '아기가 바긋 우섯어요'); pg.click('#btnCheck'); pg.wait_for_timeout(100)
        for si in (1, 2):
            pg.click('#sentGrid button[data-si="%d"]' % si); pg.wait_for_timeout(80)
            ans_txt = pg.evaluate("DICT.levels[0].sentences[%d].t" % si)
            pg.fill('#dictInput', ans_txt); pg.click('#btnCheck'); pg.wait_for_timeout(80)
        pg.click('#levelChips .chip[data-level="1"]'); pg.wait_for_timeout(80)
        pg.click('#sentGrid button[data-si="0"]'); pg.wait_for_timeout(80)
        ans34 = pg.evaluate("DICT.levels[1].sentences[0].t")
        pg.fill('#dictInput', ans34); pg.click('#btnCheck'); pg.wait_for_timeout(80)
        st3 = pg.evaluate("({e12: KSDEBUG.statGet('dict', 'e12'), e34: KSDEBUG.statGet('dict', 'e34'), tag: KSDEBUG.statGet('dtag', '연음'), wrong: Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:dict:') === 0).length})")
        chk('W11 받아쓰기 e12 2/3 · e34 1/1 → 레벨·태그 통계·오답 1건', st3['e12'] == {'n': 3, 'ok': 2} and st3['e34'] == {'n': 1, 'ok': 1}
            and st3['tag']['n'] >= 1 and st3['wrong'] == 1, st3)

        # (e) 보드 — 누적 정답률·약점 유형·상태 배지
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(100)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(250)
        b1 = pg.evaluate("""() => {
          const card = k => document.querySelector('#boardList .bcard[data-area="' + k + '"]');
          const info = k => ({
            pct: card(k).querySelector('.bcard-stat').innerText.replace(/\\s+/g, ' '),
            master: card(k).querySelector('.bmaster').innerText,
            weak: card(k).querySelector('.bcard-weak').innerText.replace(/\\s+/g, ' '),
            barW: card(k).querySelector('.bbar i').style.width,
            subs: [...card(k).querySelectorAll('.bsub')].map(s => [s.querySelector('.bsub-n').innerText.replace(/\\s+/g, ' '), s.querySelector('.bsub-v').innerText, s.classList.contains('weak')]),
            pdf: card(k).querySelector('[data-area-pdf]').innerText.trim()
          });
          return {sum: document.getElementById('boardSum').innerText.replace(/\\s+/g, ' '),
            grammar: info('grammar'), space: info('space'), loan: info('loan'), dict: info('dict'),
            summary: KSDEBUG.boardSummary(), weakRows: document.querySelectorAll('.bsub.weak').length,
            sw: document.documentElement.scrollWidth, iw: window.innerWidth};
        }""")
        chk('W12 보드 요약 — 누적 34문제·정답률 74%·약점 유형 2개',
            b1['summary'] == {'n': 34, 'ok': 25, 'pct': 74, 'weakN': 2} and '34문제' in b1['sum'] and '74%' in b1['sum'] and '2개' in b1['sum'], (b1['sum'], b1['summary']))
        chk('W13 맞춤법 80% 학습 중 · 띄어쓰기 50% 약점 · 외래어 90% 정복 · 받아쓰기 75% 학습 중',
            '80%' in b1['grammar']['pct'] and '누적 8/10문제' in b1['grammar']['pct'] and b1['grammar']['master'] == '학습 중'
            and '50%' in b1['space']['pct'] and '누적 5/10문제' in b1['space']['pct'] and b1['space']['master'] == '약점'
            and '90%' in b1['loan']['pct'] and '누적 9/10문제' in b1['loan']['pct'] and b1['loan']['master'] == '정복'
            and '75%' in b1['dict']['pct'] and '누적 3/4문제' in b1['dict']['pct'] and b1['dict']['master'] == '학습 중',
            (b1['grammar']['pct'], b1['space']['pct'], b1['loan']['pct'], b1['dict']['pct']))
        chk('W14 약점 유형 — 되·돼 80%(오답2)·띄어쓰기 50%(오답5)·외래어 90%(오답1)·초1~2 67%(오답1)+약점 태그',
            '되·돼 / 안·않' in b1['grammar']['weak'] and '80%' in b1['grammar']['weak'] and '오답 2' in b1['grammar']['weak']
            and '띄어쓰기' in b1['space']['weak'] and '50%' in b1['space']['weak'] and '오답 5' in b1['space']['weak']
            and '외래어 표기' in b1['loan']['weak'] and '90%' in b1['loan']['weak'] and '오답 1' in b1['loan']['weak']
            and '초1~2 기초' in b1['dict']['weak'] and '67%' in b1['dict']['weak'] and '약점 받아쓰기 유형' in b1['dict']['weak'],
            (b1['grammar']['weak'], b1['space']['weak'], b1['dict']['weak']))
        chk('W15 약점 행 표시 — 띄어쓰기 행·초1~2 행에 약점 배지(2개)·오답 수·막대 폭',
            b1['weakRows'] == 2 and b1['space']['subs'][0][2] and '오답 5' in b1['space']['subs'][0][1]
            and b1['dict']['subs'][0][2] and '오답 1' in b1['dict']['subs'][0][1] and not b1['loan']['subs'][0][2]
            and b1['space']['barW'] == '50%' and b1['loan']['barW'] == '90%'
            and b1['grammar']['pdf'] == '🖨️ 오답 쓰기 PDF (2)' and b1['space']['pdf'] == '🖨️ 오답 쓰기 PDF (5)'
            and b1['loan']['pdf'] == '🖨️ 오답 쓰기 PDF (1)' and b1['dict']['pdf'] == '🖨️ 오답 쓰기 PDF (1)'
            and b1['sw'] <= b1['iw'] + 1, (b1['weakRows'], b1['space']['subs'][0], b1['dict']['subs'][0], b1['loan']['pdf']))
        pg.screenshot(path=str(SHOTS / '22-board-data.png'))
        pg.screenshot(path=str(SHOTS / '23-board-data-full.png'), full_page=True)

        # (f) 유형 행 탭 → 그 갈래 약점만 다시 풀기 / 보드 영역 집중 복습
        pg.click('#boardList .bcard[data-area="space"] .bsub')
        pg.wait_for_timeout(200)
        w1 = pg.evaluate("""() => ({screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          top: (document.querySelector('#quizBody .weaktop') || {}).innerText || '', idx: (document.querySelector('.qidx') || {}).innerText || ''})""")
        wm = match(pg)
        chk('W16 띄어쓰기 유형 행 탭 → 오답 5문제만 약점 집중 복습', w1['screen'] == 'quiz' and '약점 집중 복습' in w1['top'] and w1['idx'] == '1 / 5' and wm.get('n') == 1, (w1, wm.get('id')))
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(100)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(200)
        pg.click('#boardList .bcard[data-area="grammar"] [data-area-focus]')
        pg.wait_for_timeout(200)
        w2 = pg.evaluate("""() => ({screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          top: (document.querySelector('#quizBody .weaktop') || {}).innerText || '', idx: (document.querySelector('.qidx') || {}).innerText || ''})""")
        chk('W17 맞춤법 영역 「약점 집중 복습」 → 틀린 되·돼 2문제만', w2['screen'] == 'quiz' and '약점 집중 복습' in w2['top'] and w2['idx'] == '1 / 2', w2)

        # (g) 영역 PDF — 외래어 오답 1낱말 반복 쓰기
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(100)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(200)
        pg.click('#boardList .bcard[data-area="loan"] [data-area-pdf]')
        pg.wait_for_timeout(200)
        pm = pg.evaluate("""() => ({
          hidden: document.getElementById('pdfModal').hidden,
          title: document.getElementById('pdfTitle').innerText,
          kicker: document.getElementById('pdfKicker').innerText,
          type: [...document.querySelectorAll('#pdfTypeOpts .chip')].map(c => [c.dataset.pdfType, c.innerText.trim(), c.getAttribute('aria-pressed')]),
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => [c.dataset.pdfLevel, c.innerText.trim(), c.getAttribute('aria-pressed')]),
          note: document.getElementById('pdfNote').innerText,
          go: document.getElementById('pdfGo').innerText, sw: document.documentElement.scrollWidth, iw: window.innerWidth,
          counts: {all: KSDEBUG.repeatCount('all'), grammar: KSDEBUG.repeatCount('grammar'), space: KSDEBUG.repeatCount('space'), loan: KSDEBUG.repeatCount('loan'), dict: KSDEBUG.repeatCount('dict')}
        })""")
        chk('W18 보드 외래어 「오답 쓰기 PDF」 → 반복 쓰기 종류 선택·외래어 1 선택·영역 안내',
            (not pm['hidden']) and pm['title'] == '오답 낱말 반복 쓰기 PDF' and '오답 낱말 반복 쓰기' in pm['kicker']
            and any(t[0] == 'repeat' and t[2] == 'true' for t in pm['type']) and any(t[0] == 'dict' and t[2] == 'false' for t in pm['type'])
            and [o[0] for o in pm['opts']] == ['all', 'grammar', 'space', 'loan', 'dict']
            and pm['counts']['grammar'] == 2 and pm['counts']['loan'] == 1 and pm['counts']['dict'] == 1
            and 1 <= pm['counts']['space'] <= 5 and 1 <= pm['counts']['all'] <= 8
            and pm['opts'][0][1] == '🗂 전체 오답 ' + str(pm['counts']['all'])
            and pm['opts'][1][1] == '맞춤법 2' and pm['opts'][2][1] == '띄어쓰기 ' + str(pm['counts']['space'])
            and pm['opts'][3][1] == '외래어 1' and pm['opts'][3][2] == 'true' and pm['opts'][4][1] == '받아쓰기 1'
            and '외래어' in pm['note'] and '1개' in pm['note'] and '10칸 원고지' in pm['note'] and '반복 쓰기 PDF' in pm['go']
            and pm['sw'] <= pm['iw'] + 1, pm)
        pg.screenshot(path=str(SHOTS / '24-repeat-modal.png'))
        pg.click('#pdfGo')
        pg.wait_for_timeout(900)
        dn = pg.evaluate("""() => ({done: document.getElementById('pdfDoneModal').hidden, modal: document.getElementById('pdfModal').hidden,
          name: document.getElementById('pdfDoneName').innerText, meta: document.getElementById('pdfDoneMeta').innerText,
          note: document.getElementById('pdfDoneNote').innerText, tips: document.getElementById('pdfDoneTips').innerText,
          save: !!document.getElementById('pdfSaveBtn'), shareHidden: document.getElementById('pdfShareBtn').hidden})""")
        meta_loan = pg.evaluate('KSDEBUG.pdfMeta()')
        loan_txt = pg.evaluate("KSDEBUG.repeatTexts('loan')")
        loan_ans = pg.evaluate("QUIZ.items.find(q => q.id === %s).options[QUIZ.items.find(q => q.id === %s).a]" % (json.dumps(loan_wrong[0]), json.dumps(loan_wrong[0])))
        chk('W19 외래어 반복 쓰기 PDF 완성 창 — 파일명·2쪽·1낱말·반복 쓰기 안내',
            (not dn['done']) and dn['modal'] and dn['name'].startswith('오답낱말_반복쓰기_외래어_') and dn['name'].endswith('.pdf')
            and '2쪽' in dn['meta'] and '1낱말' in dn['meta'] and 'KB' in dn['meta']
            and '두 번 더 반복' in dn['note'] and '내 답·처방·해설' in dn['tips'] and dn['save']
            and meta_loan['kind'] == 'repeat' and meta_loan['items'] == 1 and meta_loan['pages'] == 2 and meta_loan['len'] > 120000
            and loan_txt == [loan_ans], (dn, meta_loan, loan_txt, loan_ans))
        pg.screenshot(path=str(SHOTS / '25-repeat-done.png'))
        with pg.expect_download() as dl:
            pg.click('#pdfSaveBtn')
        dloan = dl.value
        loan_pdf = OUT / 'repeat_loan.pdf'
        dloan.save_as(str(loan_pdf))
        chk('W20 외래어 반복 쓰기 PDF 다운로드 — 파일명·크기 일치', dloan.suggested_filename == meta_loan['filename']
            and loan_pdf.stat().st_size == meta_loan['len'], (dloan.suggested_filename, loan_pdf.stat().st_size, meta_loan['len']))
        pg.go_back()
        pg.wait_for_timeout(300)
        bk1 = pg.evaluate("({done: document.getElementById('pdfDoneModal').hidden, screen: document.querySelector('.screen:not([hidden])').dataset.screen})")
        chk('W21 폰 뒤로가기 → 반복 쓰기 PDF 완성 창 닫힘(보드 유지)', bk1['done'] and bk1['screen'] == 'board', bk1)

        # (h) PDF 종류 전환 (받아쓰기 연습지 ↔ 오답 낱말 반복 쓰기)
        pg.click('#boardBack'); pg.wait_for_timeout(150)
        pg.click('#homePdfBtn'); pg.wait_for_timeout(200)
        t0 = pg.evaluate("""() => ({title: document.getElementById('pdfTitle').innerText,
          type: [...document.querySelectorAll('#pdfTypeOpts .chip')].map(c => [c.dataset.pdfType, c.getAttribute('aria-pressed')]),
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => [c.dataset.pdfLevel, c.getAttribute('aria-pressed')])})""")
        pg.click('#pdfTypeOpts .chip[data-pdf-type="repeat"]'); pg.wait_for_timeout(120)
        t1 = pg.evaluate("""() => ({title: document.getElementById('pdfTitle').innerText, lab: document.getElementById('pdfLevelLab').innerText,
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => c.dataset.pdfLevel),
          go: document.getElementById('pdfGo').innerText})""")
        pg.click('#pdfTypeOpts .chip[data-pdf-type="dict"]'); pg.wait_for_timeout(120)
        t2 = pg.evaluate("""() => ({title: document.getElementById('pdfTitle').innerText,
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => c.dataset.pdfLevel),
          go: document.getElementById('pdfGo').innerText})""")
        chk('W22 PDF 선택 창 종류 전환 — 받아쓰기 연습지(기본) ↔ 오답 낱말 반복 쓰기',
            t0['title'] == '10칸 받아쓰기 연습지 PDF' and [o[0] for o in t0['opts']] == ['e12', 'e34', 'e56', 'gen', 'weak']
            and t1['title'] == '오답 낱말 반복 쓰기 PDF' and t1['lab'] == '연습할 영역'
            and t1['opts'] == ['all', 'grammar', 'space', 'loan', 'dict'] and '반복 쓰기' in t1['go']
            and t2['title'] == '10칸 받아쓰기 연습지 PDF' and t2['opts'] == ['e12', 'e34', 'e56', 'gen', 'weak'], (t0, t1, t2))
        pg.click('#pdfCancel'); pg.wait_for_timeout(100)

        # (i) 전체 오답 반복 쓰기 PDF (최대 8낱말·원고지 줄 맞춤) + 받아쓰기 영역
        mall = pg.evaluate("KSDEBUG.pdfBuildRepeat('all')")
        all_txt = pg.evaluate("KSDEBUG.repeatTexts('all')")
        (OUT / 'repeat_all.pdf').write_bytes(base64.b64decode(pg.evaluate('KSDEBUG.pdfB64()')))
        for i in (0, 1):
            png = pg.evaluate('i=>KSDEBUG.pdfPage(i)', i)
            (OUT / ('repeat_all_p%d.png' % (i + 1))).write_bytes(base64.b64decode(png.split(',')[1]))
        md = pg.evaluate("KSDEBUG.pdfBuildRepeat('dict')")
        dict_txt = pg.evaluate("KSDEBUG.repeatTexts('dict')")
        (OUT / 'repeat_dict.pdf').write_bytes(base64.b64decode(pg.evaluate('KSDEBUG.pdfB64()')))
        for i in (0, 1):
            png = pg.evaluate('i=>KSDEBUG.pdfPage(i)', i)
            (OUT / ('repeat_dict_p%d.png' % (i + 1))).write_bytes(base64.b64decode(png.split(',')[1]))
        chk('W23 전체 오답 반복 쓰기 PDF — 원고지에 맞춘 낱말(5~8)·2쪽·파일명 / 받아쓰기 영역 1문장',
            mall and mall['kind'] == 'repeat' and 5 <= mall['items'] <= 8 and mall['pages'] == 2 and mall['level'] == 'all'
            and mall['filename'].startswith('오답낱말_반복쓰기_전체오답_') and len(all_txt) == mall['items']
            and loan_ans in all_txt and md and md['items'] == 1 and md['level'] == 'dict'
            and md['filename'].startswith('오답낱말_반복쓰기_받아쓰기_') and dict_txt == ['아기가 방긋 웃었어요.'], (mall, md, all_txt, dict_txt))

        # (j) 받아쓰기 영역 집중 복습 → 약점 받아쓰기
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(200)
        pg.click('#boardList .bcard[data-area="dict"] [data-area-focus]')
        pg.wait_for_timeout(200)
        dweak = pg.evaluate("""() => ({screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          barHidden: document.getElementById('weakBar').hidden, bar: document.getElementById('weakBar').innerText.replace(/\\s+/g, ' ').trim()})""")
        chk('W24 받아쓰기 영역 「약점 집중 복습」 → 틀린 문장 약점 받아쓰기 시작', dweak['screen'] == 'dictation' and not dweak['barHidden'] and '1 / 1' in dweak['bar'], dweak)
        pg.click('#weakEndBtn'); pg.wait_for_timeout(120)

        # (k) 보드 화면에서 폰 뒤로가기 → 홈
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(100)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(200)
        pg.go_back(); pg.wait_for_timeout(300)
        nb = pg.evaluate("({screen: document.querySelector('.screen:not([hidden])').dataset.screen, tab: document.querySelector('.tab[aria-selected=\"true\"]').getAttribute('data-tab')})")
        chk('W25 보드에서 폰 뒤로가기 → 홈', nb['screen'] == 'home' and nb['tab'] == 'home', nb)

        # (l) 오답노트 약점 패널에서 보드 열기
        pg.click('.tab[data-tab="wrong"]'); pg.wait_for_timeout(150)
        wpb = pg.evaluate("!!document.getElementById('weakBoardBtn')")
        if wpb:
            pg.click('#weakBoardBtn'); pg.wait_for_timeout(200)
        sb = pg.evaluate("document.querySelector('.screen:not([hidden])').dataset.screen")
        chk('W26 오답노트 약점 패널 「정복률 보드 보기」 → 보드', wpb and sb == 'board', (wpb, sb))
        pg.screenshot(path=str(SHOTS / '26-board-after-wrong.png'))
        ctx.close(); br.close()

        # ══════════ 6. v13 소형(320)·다크 모드·레이싱 통계 ══════════
        br, ctx, pg = open_page(pw, BASE, 'v13-320', init='window.__KSRACE_DEBUG__ = true;', viewport={'width': 320, 'height': 568})
        pg.click('#tsStart'); pg.wait_for_timeout(200)
        # 레이싱 한 게이트 정답 → 통계 반영
        pg.evaluate("KSRACE.launch('loan')")
        pg.wait_for_timeout(400)
        rq = None
        for _ in range(40):
            st = pg.evaluate("({phase: KSRACE.state.phase, id: KSRACE.state.qItem && KSRACE.state.qItem.id, a: KSRACE.state.qItem && KSRACE.state.qItem.a, cat: KSRACE.state.qItem && KSRACE.state.qItem.cat})")
            if st['phase'] == 'ask' and st.get('id'):
                rq = st
                break
            pg.wait_for_timeout(200)
        if rq:
            pg.click('#raceOpts .ropt[data-o="%d"]' % rq['a'])
            pg.wait_for_timeout(300)
        rst = pg.evaluate("KSDEBUG.statGet('cat', 'loan')")
        pg.click('#raceExit'); pg.wait_for_timeout(200)
        chk('W27 스피드 레이싱 정답도 누적 정답률에 반영(외래어 1/1)', rq is not None and rq['cat'] == 'loan' and rst == {'n': 1, 'ok': 1}, (rq, rst))
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(200)
        s320 = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, board: document.querySelector('.screen:not([hidden])').dataset.screen, cards: document.querySelectorAll('#boardList .bcard').length})")
        pg.screenshot(path=str(SHOTS / '27-board-320.png'))
        chk('W28 320×568 — 보드 가로 넘침 0', s320['board'] == 'board' and s320['cards'] == 4 and s320['sw'] <= s320['iw'] + 1, s320)
        ctx.close(); br.close()

        br, ctx, pg = open_page(pw, BASE, 'v13-dark', init='window.__KSRACE_DEBUG__ = true;')
        pg.emulate_media(color_scheme='dark')
        pg.wait_for_timeout(200)
        pg.click('#tsStart'); pg.wait_for_timeout(200)
        pg.evaluate("""() => {
          const it = QUIZ.items.find(q => q.cat === 'loan');
          KSDEBUG.addWrongDbg({ type: 'quiz', id: it.id, cat: it.cat, prompt: it.prompt, options: it.options, a: it.a, rule: it.rule,
            chosenTxt: it.options[(it.a + 1) % 2], rightTxt: it.options[it.a] });
          KSDEBUG.statBump('cat', 'loan', false); KSDEBUG.statBump('cat', 'dwa', true); KSDEBUG.statBump('dict', 'e12', true);
          KSDEBUG.paintHomeDbg();
        }""")
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(250)
        dk = pg.evaluate("""() => ({bg: getComputedStyle(document.body).backgroundColor, sw: document.documentElement.scrollWidth, iw: window.innerWidth,
          cards: document.querySelectorAll('#boardList .bcard').length, weakRows: document.querySelectorAll('.bsub.weak').length})""")
        pg.screenshot(path=str(SHOTS / '28-board-dark.png'))
        chk('W29 다크 모드 보드 — 4영역·약점 표시·가로 넘침 0', dk['cards'] == 4 and dk['weakRows'] == 1 and dk['sw'] <= dk['iw'] + 1, dk)
        pg.click('#boardList .bcard[data-area="loan"] [data-area-pdf]'); pg.wait_for_timeout(150)
        pg.click('#pdfGo'); pg.wait_for_timeout(800)
        dk2 = pg.evaluate("({done: document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').innerText})")
        pg.screenshot(path=str(SHOTS / '29-repeat-done-dark.png'))
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(100)
        ctx.close(); br.close()

        # ══════════ 7. 미니앱 v13 (피클 전용 리모컨·보드·반복 쓰기 PDF) ══════════
        br, ctx, pg = open_page(pw, MINI, 'mini-v13', init='window.__PICKLE_MINIAPP__ = true; window.__KSRACE_DEBUG__ = true;', dpr=1)
        mi0 = pg.evaluate("""() => ({remote: !!document.querySelector('#hjTestBtn'), boardBtn: !!document.getElementById('homeBoardBtn'),
          loan: QUIZ.items.filter(q => q.cat === 'loan').length, total: QUIZ.items.length, v13: !!(window.KSDEBUG && typeof window.KSDEBUG.pdfBuildRepeat === 'function'),
          repeat: !!(window.KSDEBUG && typeof window.KSDEBUG.pdfBuildRepeat === 'function'), sw: document.documentElement.scrollWidth, iw: window.innerWidth})""")
        chk('W30 미니앱 v13 — 외래어 40(304)·보드 버튼·buildRepeat·테스트 리모컨 존재',
            mi0['remote'] and mi0['boardBtn'] and mi0['loan'] == 40 and mi0['total'] == 304 and mi0['v13'] and mi0['repeat'] and mi0['sw'] <= mi0['iw'] + 1, mi0)
        pg.click('#hjTestBtn'); pg.wait_for_timeout(120)
        pg.evaluate("[...document.querySelectorAll('#hjTestPanel button')].find(b => b.innerText.indexOf('기록 초기화') >= 0).click()")
        pg.wait_for_timeout(700)
        pg.click('#tsStart'); pg.wait_for_timeout(200)
        pg.click('.tab[data-tab="quiz"]'); pg.wait_for_timeout(150)
        pg.click('#quizChips .chip[data-qcat="loan"]'); pg.wait_for_timeout(150)
        mq = match(pg)
        ans_m = answer(pg, False)   # 오답 1건
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(120)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(250)
        mb0 = pg.evaluate("""() => ({screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          loan: document.querySelector('#boardList .bcard[data-area="loan"]').innerText.replace(/\\s+/g, ' '),
          sum: document.getElementById('boardSum').innerText.replace(/\\s+/g, ' '),
          sw: document.documentElement.scrollWidth, iw: window.innerWidth})""")
        chk('W31 미니앱 — 외래어 퀴즈 오답 → 보드 누적 0/1·오답 1', mb0['screen'] == 'board' and '누적 0/1문제' in mb0['loan']
            and '오답 1' in mb0['loan'] and '1문제' in mb0['sum'] and mb0['sw'] <= mb0['iw'] + 1, (mb0['sum'], mb0['loan'][:120]))
        pg.screenshot(path=str(SHOTS / '30-mini-board.png'))
        pg.click('#boardList .bcard[data-area="loan"] [data-area-pdf]'); pg.wait_for_timeout(200)
        mm = pg.evaluate("""() => ({hidden: document.getElementById('pdfModal').hidden, title: document.getElementById('pdfTitle').innerText,
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => [c.dataset.pdfLevel, c.getAttribute('aria-pressed')])})""")
        pg.click('#pdfGo'); pg.wait_for_timeout(900)
        md1 = pg.evaluate("({done: document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').innerText, meta: document.getElementById('pdfDoneMeta').innerText})")
        meta_m = pg.evaluate("KSDEBUG.pdfMeta()")
        (OUT / 'repeat_mini_loan.pdf').write_bytes(base64.b64decode(pg.evaluate("KSDEBUG.pdfB64()")))
        for i in (0, 1):
            png = pg.evaluate('i=>KSDEBUG.pdfPage(i)', i)
            (OUT / ('repeat_mini_loan_p%d.png' % (i + 1))).write_bytes(base64.b64decode(png.split(',')[1]))
        chk('W32 미니앱 — 보드 → 외래어 오답 쓰기 PDF 빌드·완성 창(2쪽·1낱말)',
            (not mm['hidden']) and mm['title'] == '오답 낱말 반복 쓰기 PDF' and any(o[0] == 'loan' and o[1] == 'true' for o in mm['opts'])
            and (not md1['done']) and md1['name'].startswith('오답낱말_반복쓰기_외래어_') and '2쪽' in md1['meta'] and '1낱말' in md1['meta']
            and meta_m and meta_m['kind'] == 'repeat' and meta_m['items'] == 1, (mm, md1, meta_m))
        ctx.close(); br.close()


    # ══════════ 4. 생성된 PDF 검증 (PyMuPDF) ══════════
    def validate_pdf(path, label, expect_items=None):
        doc = fitz.open(str(path))
        pages = doc.page_count
        p0 = doc.load_page(0)
        r0 = p0.rect
        imgs = []
        for i in range(pages):
            pi = doc.load_page(i)
            ilist = pi.get_images(full=True)
            imgs.append(len(ilist))
        w = h = 0
        if pages:
            xref = doc.load_page(0).get_images(full=True)[0][0]
            info = doc.extract_image(xref)
            w, h = info.get('width'), info.get('height')
        pix0 = doc.load_page(0).get_pixmap(dpi=96)
        pix1 = doc.load_page(1).get_pixmap(dpi=96) if pages > 1 else None
        png0 = OUT / (label + '_render_p1.png')
        pix0.save(str(png0))
        if pix1:
            pix1.save(str(OUT / (label + '_render_p2.png')))
        # 빈 페이지 아님: 어두운 픽셀 비율
        def ink_ratio(pix):
            n = pix.n
            data = pix.samples
            total = pix.width * pix.height
            dark = 0
            step = max(1, total // 20000)
            c = 0
            for idx in range(0, total, step):
                o = idx * n
                if data[o] < 200 or data[o + 1] < 200 or data[o + 2] < 200:
                    dark += 1
                c += 1
            return dark / max(1, c)
        ir0 = ink_ratio(pix0)
        ir1 = ink_ratio(pix1) if pix1 else 0
        ok = (pages == 2 and len(imgs) == 2 and all(x == 1 for x in imgs) and w == 1654 and h == 2339
              and abs(r0.width - 595.28) < 1.5 and abs(r0.height - 841.89) < 1.5
              and ir0 > 0.02 and ir1 > 0.02 and (expect_items is None or True))
        return ok, {'pages': pages, 'imgs': imgs, 'img_wh': (w, h), 'rect': (round(r0.width, 1), round(r0.height, 1)), 'ink': (round(ir0, 4), round(ir1, 4))}

    ok_e34, info_e34 = validate_pdf(OUT / 'worksheet_e34.pdf', 'e34')
    chk('V39 다운로드 PDF(e34) — 2쪽·A4·1654×2339 JPEG 2장·내용 있음', ok_e34, info_e34)
    ok_w, info_w = validate_pdf(OUT / 'worksheet_weak.pdf', 'weak')
    chk('V40 약점 PDF — 2쪽·A4·내용 있음', ok_w, info_w)
    ok_m, info_m = validate_pdf(OUT / 'worksheet_mini_e12.pdf', 'mini')
    chk('V41 미니앱 PDF — 2쪽·A4·내용 있음', ok_m, info_m)

    # ══════════ 8. v13 반복 쓰기 PDF 파일 검증 (PyMuPDF) ══════════
    def validate_pdf_v13(path, label):
        doc = fitz.open(str(path))
        pages = doc.page_count
        r0 = doc.load_page(0).rect
        w = h = 0
        imgs = []
        for i in range(pages):
            pi = doc.load_page(i)
            ilist = pi.get_images(full=True)
            imgs.append(len(ilist))
        xref = doc.load_page(0).get_images(full=True)[0][0]
        info = doc.extract_image(xref)
        w, h = info.get('width'), info.get('height')
        pix0 = doc.load_page(0).get_pixmap(dpi=96)
        pix1 = doc.load_page(1).get_pixmap(dpi=96) if pages > 1 else None
        pix0.save(str(OUT / (label + '_render_p1.png')))
        if pix1:
            pix1.save(str(OUT / (label + '_render_p2.png')))

        def ink_ratio(pix):
            n = pix.n
            data = pix.samples
            total = pix.width * pix.height
            dark = 0
            step = max(1, total // 20000)
            c = 0
            for idx in range(0, total, step):
                o = idx * n
                if data[o] < 200 or data[o + 1] < 200 or data[o + 2] < 200:
                    dark += 1
                c += 1
            return dark / max(1, c)
        ir0 = ink_ratio(pix0)
        ir1 = ink_ratio(pix1) if pix1 else 0
        ok = (pages == 2 and len(imgs) == 2 and all(x == 1 for x in imgs) and w == 1654 and h == 2339
              and abs(r0.width - 595.28) < 1.5 and abs(r0.height - 841.89) < 1.5 and ir0 > 0.02 and ir1 > 0.02)
        return ok, {'pages': pages, 'imgs': imgs, 'img_wh': (w, h), 'rect': (round(r0.width, 1), round(r0.height, 1)), 'ink': (round(ir0, 4), round(ir1, 4))}

    ok_rl, info_rl = validate_pdf_v13(OUT / 'repeat_loan.pdf', 'repeat_loan')
    chk('W33 외래어 반복 쓰기 PDF 파일 — 2쪽·A4·1654×2339 JPEG 2장·내용 있음', ok_rl, info_rl)
    ok_ra, info_ra = validate_pdf_v13(OUT / 'repeat_all.pdf', 'repeat_all')
    chk('W34 전체 오답 반복 쓰기 PDF 파일 — 2쪽·A4·내용 있음', ok_ra, info_ra)
    ok_rd, info_rd = validate_pdf_v13(OUT / 'repeat_dict.pdf', 'repeat_dict')
    chk('W35 받아쓰기 반복 쓰기 PDF 파일 — 2쪽·A4·내용 있음', ok_rd, info_rd)
    ok_rm, info_rm = validate_pdf_v13(OUT / 'repeat_mini_loan.pdf', 'repeat_mini')
    chk('W36 미니앱 반복 쓰기 PDF 파일 — 2쪽·A4·내용 있음', ok_rm, info_rm)

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== v13_regress: %d/%d PASS ====' % (ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print('  FAIL:', r['name'], r['extra'])
    print('ALL_ERRORS:', len(ERRS))
    for e in ERRS[:15]:
        print('  ERR', e)
    json.dump({'results': RES, 'errors': ERRS}, open(HERE / 'results-v13regress.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if (ok == len(RES) and not ERRS) else 1


if __name__ == '__main__':
    raise SystemExit(run())
