#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v11 — 로컬 UI 전수 검증 (Playwright).
서빙: http://127.0.0.1:8971 -> /workspace/work  (/happystudy/korean-spelling/)
     http://127.0.0.1:8972 -> /workspace       (/mini-apps/korean-spelling/)
"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v14')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
RES = []
ALL_ERRORS = []

CHROME_ARGS = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage']


class Q(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve(port, root):
    s = Srv(('127.0.0.1', port), functools.partial(Q, directory=str(root)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:220] if extra != '' else ''))


def watch(pg, tag):
    def on_console(m):
        if m.type == 'error':
            ALL_ERRORS.append((tag, 'console', m.text))
    pg.on('console', on_console)
    pg.on('pageerror', lambda e: ALL_ERRORS.append((tag, 'pageerror', str(e))))


MATCH_JS = r"""() => {
  const el = document.querySelector('#quizBody .qtext');
  const qt = el ? el.innerText : '';
  const optEls = [...document.querySelectorAll('#quizBody .opt')];
  const opts = optEls.map(o => o.innerText.trim());
  const qn = qt.replace(/\s+/g, ' ').trim();
  const cands = QUIZ.items.filter(it => {
    const face = it.prompt.replace(/___/g, '＿＿').replace(/\s+/g, ' ').trim();
    return face === qn && JSON.stringify(it.options) === JSON.stringify(opts);
  });
  return {n: cands.length, id: cands.length === 1 ? cands[0].id : null,
          a: cands.length === 1 ? cands[0].a : null, cat: cands.length === 1 ? cands[0].cat : null,
          rule: cands.length === 1 ? cands[0].rule : null, prompt: cands.length === 1 ? cands[0].prompt : null,
          qt: qt, opts: opts};
}"""


def match_item(pg):
    return pg.evaluate(MATCH_JS)


def answer_current(pg, want_correct=True):
    """현재 퀴즈 문항을 읽어 정답/오답 보기를 클릭하고 해당 item 을 돌려준다."""
    m = match_item(pg)
    if m['n'] != 1:
        return m
    idx = m['a'] if want_correct else (1 - m['a'])
    pg.click('#quizBody .opt[data-opt="%d"]' % idx)
    pg.wait_for_timeout(30)
    m['clicked'] = idx
    m['correct'] = want_correct
    return m


def run():
    srv1 = serve(8971, '/workspace/work')
    srv2 = serve(8972, '/workspace')

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=CHROME_ARGS)

        # ══════════ 1. 390×844 (세로) PWA ══════════
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                             locale='ko-KR', has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.set_default_timeout(15000)
        pg.add_init_script('window.__KSRACE_DEBUG__ = true;')
        watch(pg, 'pwa-portrait')
        pg.goto('http://127.0.0.1:8971/happystudy/korean-spelling/', wait_until='load')
        pg.wait_for_timeout(600)

        counts = pg.evaluate("""() => ({
          lv: DICT.levels.map(l => [l.key, l.name, l.short, l.sentences.length]),
          q: QUIZ.items.length,
          cats: QUIZ.cats.map(c => [c.key, c.name, c.key === 'all' ? QUIZ.items.length : QUIZ.items.filter(q => q.cat === c.key).length]),
          r: RULES.length,
          desc: document.querySelector('meta[name=description]').content,
          manifest: document.querySelector('link[rel=manifest]') ? document.querySelector('link[rel=manifest]').getAttribute('href') : null
        })""")
        chk('P01 받아쓰기 4단계 × 35문장 = 140', counts['lv'] == [['e12', '초1~2 기초', '기초', 35], ['e34', '초3~4 실력', '실력', 35], ['e56', '초5~6 심화', '심화', 35], ['gen', '중학·일반 실전', '실전', 35]], counts['lv'])
        chk('P02 퀴즈 304문항 · 7갈래(+전체, v13 외래어 40 포함)', counts['q'] == 304 and counts['cats'] == [['all', '전체', 304], ['dwa', '되·돼 / 안·않', 36], ['ro', '로서·로써 / 던·든', 36], ['space', '띄어쓰기', 44], ['vocab', '헷갈리는 어휘', 64], ['spell', '소리와 표기', 44], ['idiom', '사자성어·관용구', 40], ['loan', '외래어 표기', 40]], counts['cats'])
        chk('P03 공식집 64장', counts['r'] == 64, counts['r'])
        chk('P04 메타 설명 갱신', '140문장' in counts['desc'] and '304문제' in counts['desc'] and '64장' in counts['desc'], counts['desc'])

        # 시작 화면
        chk('P05 시작 화면 문구', pg.inner_text('.ts-badge') == '✍️ 받아쓰기 공책 · 초등~일반' and pg.inner_text('.ts-meta') == '받아쓰기 140문장 · 퀴즈 304문제 · 공식집 64장',
            (pg.inner_text('.ts-badge'), pg.inner_text('.ts-meta')))
        chk('P06 상단 슬롯 문구', pg.inner_text('.slot-r') == '140문장 · 304문제', pg.inner_text('.slot-r'))
        pg.screenshot(path=str(SHOTS / '01-title.png'))
        pg.click('#tsStart')
        pg.wait_for_timeout(300)

        home = pg.evaluate("""() => ({
          pill: document.querySelector('#hpDict').innerText.replace(/\\s+/g, ''),
          cta: document.querySelector('#homeCtaN').innerText,
          wms: [...document.querySelectorAll('#sc-home .bento .wm')].map(e => e.innerText),
          cnt: document.querySelector('#sc-home .bento .cnt').innerText,
          qsub: document.querySelector('[data-home-go="quiz"] .ct i').innerText,
          rsub: document.querySelector('[data-home-go="rules"] .ct i').innerText,
          dsub: document.querySelector('[data-home-go="dictation"] .ct i').innerText,
          screen: document.querySelector('.screen:not([hidden])').dataset.screen
        })""")
        chk('P07 홈 진입·기록/타일 숫자', home['screen'] == 'home' and home['pill'] == '0/140' and home['cta'] == '0 / 140'
            and home['wms'] == ['140', '20', '304', '64', '오'] and home['cnt'] == '140문장'
            and home['qsub'] == '304문항 · 7갈래' and home['rsub'] == '64장 규칙 정리' and '초등~일반' in home['dsub'], home)
        pg.screenshot(path=str(SHOTS / '02-home.png'))

        # 홈 타일 4개 이동 확인
        tile_ok = True
        for go, scr, mode in [('dictation', 'dictation', None), ('quiz', 'quiz', 'normal'), ('rules', 'rules', None), ('wrong', 'wrong', None)]:
            pg.click('.tab[data-tab="home"]')
            pg.wait_for_timeout(80)
            pg.click('#sc-home [data-home-go="%s"]' % go)
            pg.wait_for_timeout(90)
            got = pg.evaluate("document.querySelector('.screen:not([hidden])').dataset.screen")
            if got != scr:
                tile_ok = False
            if mode:
                pressed = pg.get_attribute('#quizModes .msw[data-mode="normal"]', 'aria-pressed')
                if pressed != 'true':
                    tile_ok = False
        chk('P08 홈 타일 → 각 화면 이동', tile_ok)
        # 레이싱 타일은 레이스 모드 시작 카드
        pg.click('.tab[data-tab="home"]')
        pg.wait_for_timeout(80)
        pg.click('#sc-home [data-home-go="race"]')
        pg.wait_for_timeout(100)
        chk('P09 홈 레이싱 타일 → 스피드 레이싱 시작 카드', pg.is_visible('#quizBody .rstart')
            and pg.get_attribute('#quizModes .msw[data-mode="race"]', 'aria-pressed') == 'true')

        # ── 받아쓰기 ──
        pg.click('.tab[data-tab="dictation"]')
        pg.wait_for_timeout(150)
        chips = pg.evaluate("[...document.querySelectorAll('#levelChips .chip')].map(c => c.innerText)")
        chk('P10 받아쓰기 단계 칩 4개', chips == ['초1~2 기초', '초3~4 실력', '초5~6 심화', '중학·일반 실전'], chips)
        map_ok = True
        hrefs = {}
        for i, lv in enumerate(['e12', 'e34', 'e56', 'gen']):
            pg.click('#levelChips .chip[data-level="%d"]' % i)
            pg.wait_for_timeout(80)
            cnt = pg.inner_text('#dictCount')
            grid = pg.evaluate("document.querySelectorAll('#sentGrid button').length")
            href = pg.get_attribute('#dictStudy', 'href')
            hrefs[lv] = href
            exp_g = {'e12': '2', 'e34': '4', 'e56': '6', 'gen': '6'}[lv]
            if cnt != '1 / 35' or grid != 35 or ('g=' + exp_g) not in href:
                map_ok = False
        chk('P11 단계별 35문장·문장 고르기 35칸·공부방 학년 연동(g)', map_ok, hrefs)
        pg.screenshot(path=str(SHOTS / '03-dictation-gen.png'))

        # e12 첫 문장 오답
        pg.click('#levelChips .chip[data-level="0"]')
        pg.wait_for_timeout(100)
        pg.fill('#dictInput', '아기가 바긋 우섯어요')
        pg.click('#btnCheck')
        pg.wait_for_timeout(150)
        wrong1 = pg.evaluate("""() => ({
          no: !!document.querySelector('#dictResult .result.no'),
          bad: document.querySelectorAll('#dictResult .dtext .bad').length,
          wavy: document.querySelectorAll('#dictResult .dtext .wavy').length,
          tip: (document.querySelector('#dictResult .tip') || {}).innerText || '',
          badge: document.querySelector('#tabWrongN').innerText,
          hidden: document.querySelector('#tabWrongN').hidden,
          key: localStorage.getItem('ks:wrong:dict:e12:0')
        })""")
        chk('P12 받아쓰기 오답 → 글자 교정·오답노트 저장', wrong1['no'] and wrong1['bad'] >= 2 and wrong1['tip'] and wrong1['badge'] == '1' and not wrong1['hidden'] and wrong1['key'], wrong1)
        pg.screenshot(path=str(SHOTS / '04-dict-wrong.png'))

        # 같은 문장 정답
        pg.fill('#dictInput', '아기가 방긋 웃었어요')
        pg.click('#btnCheck')
        pg.wait_for_timeout(150)
        ok1 = pg.evaluate("""() => ({
          ok: !!document.querySelector('#dictResult .result.ok'),
          done: document.querySelectorAll('#sentGrid button.done').length,
          meter: document.querySelector('#dictMeter').style.width,
          badgeHidden: document.querySelector('#tabWrongN').hidden,
          key: localStorage.getItem('ks:wrong:dict:e12:0')
        })""")
        chk('P13 받아쓰기 정답 → 맞힘 표시·오답노트 제거', ok1['ok'] and ok1['done'] == 1 and ok1['meter'] != '0%' and ok1['badgeHidden'] and ok1['key'] is None, ok1)
        # 2번 문장 일부러 오답 (오답노트 검증용)
        pg.click('#sentGrid button[data-si="1"]')
        pg.wait_for_timeout(100)
        pg.fill('#dictInput', '꽃이 활짝 피여요.')
        pg.click('#btnCheck')
        pg.wait_for_timeout(120)
        chk('P14 2번 문장 오답 저장', pg.evaluate("!!localStorage.getItem('ks:wrong:dict:e12:1') && document.querySelector('#tabWrongN').innerText === '1'"))
        # 힌트 2단계 + 배속 + 듣기 + 다음
        pg.click('#btnHint')
        h1 = pg.evaluate("({t: document.querySelector('#dictHint').innerText, b: document.querySelector('#btnHint').innerText})")
        pg.click('#btnHint')
        h2 = pg.evaluate("({t: document.querySelector('#dictHint').innerText, b: document.querySelector('#btnHint').innerText})")
        pg.click('#btnHint')
        h3 = pg.evaluate("({t: document.querySelector('#dictHint').innerText, b: document.querySelector('#btnHint').innerText})")
        chk('P15 힌트 3단계(첫소리 → 정답 → 닫기)', '○' in h1['t'] and h1['b'] == '정답 보기' and '꽃이 활짝 피었어요.' in h2['t'] and h2['b'] == '힌트 닫기' and h3['t'].strip() == '' and h3['b'] == '힌트 보기', (h1['b'], h2['b'], h3['b']))
        pg.click('#btnSlow')
        slow_on = pg.evaluate("({p: document.querySelector('#btnSlow').getAttribute('aria-pressed'), t: document.querySelector('#btnSlow').innerText})")
        pg.click('#btnSlow')
        slow_off = pg.evaluate("({p: document.querySelector('#btnSlow').getAttribute('aria-pressed'), t: document.querySelector('#btnSlow').innerText})")
        chk('P16 천천히(0.7배속) 토글', slow_on['p'] == 'true' and '0.7배속' in slow_on['t'] and slow_off['p'] == 'false' and slow_off['t'] == '🐢 천천히', (slow_on, slow_off))
        pg.click('#btnSpeak')
        pg.wait_for_timeout(1700)
        pg.click('#btnNext')
        pg.wait_for_timeout(100)
        chk('P17 듣기 무오류·다음 문장', pg.inner_text('#dictNo') == '3' and pg.inner_text('#dictCount') == '3 / 35', pg.inner_text('#dictCount'))
        pg.screenshot(path=str(SHOTS / '05-dictation.png'))

        # ── 맞춤법 퀴즈: 갈래별 시작 ──
        pg.click('.tab[data-tab="quiz"]')
        pg.wait_for_timeout(120)
        pg.click('#quizModes .msw[data-mode="normal"]')
        pg.wait_for_timeout(80)
        qchips = pg.evaluate("[...document.querySelectorAll('#quizChips .chip')].map(c => [c.dataset.qcat, c.innerText])")
        chk('P18 퀴즈 갈래 칩 8개(v13 외래어 표기 포함)', [c[1] for c in qchips] == ['전체', '되·돼 / 안·않', '로서·로써 / 던·든', '띄어쓰기', '헷갈리는 어휘', '소리와 표기', '사자성어·관용구', '외래어 표기'], qchips)
        cats_ok = True
        cat_info = []
        for key, name in qchips:
            pg.click('#quizChips .chip[data-qcat="%s"]' % key)
            pg.wait_for_timeout(90)
            m = match_item(pg)
            info = pg.evaluate("({idx: document.querySelector('.qidx').innerText, cat: document.querySelector('.qcat').innerText, opts: document.querySelectorAll('#quizBody .opt').length})")
            cat_info.append((key, info['idx'], info['cat'], m['n'], m['id'], m['cat']))
            valid_cat = (m['cat'] == key) if key != 'all' else (m['cat'] in [c[0] for c in qchips if c[0] != 'all'])
            exp_cat_name = name if key != 'all' else next(c[1] for c in qchips if c[0] == m['cat'])
            if info['idx'] != '1 / 10' or info['cat'] != exp_cat_name or info['opts'] != 2 or m['n'] != 1 or not valid_cat:
                cats_ok = False
        chk('P19 갈래별 일반 퀴즈 10문제 시작·문항 정상 매칭', cats_ok, cat_info)

        # idiom: 1문제 오답 + 9문제 정답 → 결과 9/10
        pg.click('#quizChips .chip[data-qcat="idiom"]')
        pg.wait_for_timeout(100)
        m0 = answer_current(pg, want_correct=False)
        feed_bad = pg.evaluate("({cls: (document.querySelector('.feed')||{}).className||'', txt: (document.querySelector('.feed')||{}).innerText||'', wrong: document.querySelectorAll('#quizBody .opt.wrong').length, correct: document.querySelectorAll('#quizBody .opt.correct').length, filled: document.querySelector('.qtext').innerText})")
        chk('P20 퀴즈 오답 → 정답 표시·한 줄 해설', m0['n'] == 1 and 'bad' in feed_bad['cls'] and '정답은' in feed_bad['txt'] and m0['rule'] in feed_bad['txt'] and feed_bad['wrong'] == 1 and feed_bad['correct'] == 1 and '＿＿' not in feed_bad['filled'], feed_bad)
        pg.screenshot(path=str(SHOTS / '06-quiz-wrong.png'))
        pg.click('#qNext')
        pg.wait_for_timeout(80)
        good_ok = True
        last_feed = ''
        for k in range(9):
            m = answer_current(pg, want_correct=True)
            if m['n'] != 1:
                good_ok = False
                break
            st = pg.evaluate("({good: !!document.querySelector('.feed.good'), txt: (document.querySelector('.feed')||{}).innerText||'', corr: document.querySelectorAll('#quizBody .opt.correct').length, filled: document.querySelector('.qtext').innerText})")
            last_feed = st['txt']
            if not st['good'] or '정답' not in st['txt'] or m['rule'] not in st['txt'] or st['corr'] != 1 or '＿＿' in st['filled']:
                good_ok = False
            if k < 8:
                pg.click('#qNext')
                pg.wait_for_timeout(70)
        chk('P21 퀴즈 정답 → 피드백·해설 9문제 연속', good_ok, last_feed[:120])
        pg.click('#qNext')
        pg.wait_for_timeout(120)
        score = pg.evaluate("({card: !!document.querySelector('.scorecard'), stamp: document.querySelector('.stamp') ? document.querySelector('.stamp').innerText.replace(/\\s+/g,'') : '', title: (document.querySelector('.score-t')||{}).innerText||'', msg: (document.querySelector('.score-s')||{}).innerText||'', study: (document.querySelector('#quizStudy')||{}).getAttribute ? document.querySelector('#quizStudy').getAttribute('href') : null})")
        chk('P22 퀴즈 결과 화면 9/10 · 공부방 링크', score['card'] and score['stamp'] == '9/10' and score['title'] == '사자성어·관용구 10문제' and score['study'] and 'elementary/?from=dictation' in score['study'], score)
        pg.screenshot(path=str(SHOTS / '07-quiz-result.png'))

        # 다른 갈래(spell) 시작 확인 + 오답노트용 1문제 오답
        pg.click('#qAgain')
        pg.wait_for_timeout(100)
        pg.click('#quizChips .chip[data-qcat="spell"]')
        pg.wait_for_timeout(100)
        ms = match_item(pg)
        chk('P23 소리와 표기 갈래 시작', ms['n'] == 1 and ms['cat'] == 'spell' and pg.inner_text('.qcat') == '소리와 표기', ms)
        answer_current(pg, want_correct=False)

        # ── 공식집 ──
        pg.click('.tab[data-tab="rules"]')
        pg.wait_for_timeout(150)
        rinfo = pg.evaluate("""() => ({
          n: document.querySelectorAll('#ruleList .rule').length,
          count: document.querySelector('#ruleCount').innerText,
          firstTitle: document.querySelector('#ruleList .rule .rtitle b').innerText,
          lastTitle: [...document.querySelectorAll('#ruleList .rule .rtitle b')].pop().innerText
        })""")
        exp_search = pg.evaluate("RULES.filter(r => [r.title, r.line, r.tag].concat(r.good, r.bad).join(' ').toLowerCase().indexOf('띄어쓰기') !== -1).length")
        pg.fill('#ruleSearch', '띄어쓰기')
        pg.wait_for_timeout(120)
        rsearch = pg.evaluate("({n: document.querySelectorAll('#ruleList .rule').length, count: document.querySelector('#ruleCount').innerText})")
        pg.fill('#ruleSearch', '안절부절')
        pg.wait_for_timeout(120)
        rsearch2 = pg.evaluate("({n: document.querySelectorAll('#ruleList .rule').length, txt: document.querySelector('#ruleList').innerText.slice(0,120)})")
        pg.fill('#ruleSearch', '없는검색어zzz')
        pg.wait_for_timeout(120)
        rempty = pg.evaluate("({empty: !!document.querySelector('#ruleList .empty'), count: document.querySelector('#ruleCount').innerText})")
        pg.fill('#ruleSearch', '')
        pg.wait_for_timeout(120)
        pg.click('#ruleList .rule summary')
        pg.wait_for_timeout(80)
        ropen = pg.evaluate("({open: document.querySelector('#ruleList .rule').open, g: document.querySelectorAll('#ruleList .rule[open] .ex .g').length, b: document.querySelectorAll('#ruleList .rule[open] .ex .b').length})")
        pg.screenshot(path=str(SHOTS / '08-rules.png'))
        chk('P24 공식집 64장·첫/끝 규칙', rinfo['n'] == 64 and rinfo['count'] == '64개 규칙' and rinfo['firstTitle'] == '되 vs 돼' and rinfo['lastTitle'].startswith('속담·관용구 ②'), rinfo)
        chk('P25 공식집 검색(띄어쓰기/안절부절/없음/초기화)과 펼치기', rsearch['n'] == exp_search and rsearch['n'] >= 8 and ('찾음' in rsearch['count']) and rsearch2['n'] == 1 and '안절부절못하다' in rsearch2['txt'] and rempty['empty'] and ropen['open'] and ropen['g'] >= 1 and ropen['b'] >= 1, (rsearch, rsearch2['n'], rempty, ropen))

        # ── 오답노트 ──
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(150)
        wnote = pg.evaluate("""() => ({
          cards: document.querySelectorAll('#wrongList .wcard').length,
          count: document.querySelector('#wrongCount').innerText,
          badges: [...document.querySelectorAll('#wrongList .wbadge')].map(e => e.innerText),
          rules: [...document.querySelectorAll('#wrongList .wrule')].map(e => e.innerText),
          mines: [...document.querySelectorAll('#wrongList .wans .mine')].map(e => e.innerText),
          rights: [...document.querySelectorAll('#wrongList .wans .right')].map(e => e.innerText),
          tools: !!document.querySelector('#wrongClear')
        })""")
        chk('P26 오답노트 카드 3건(받아쓰기 1+퀴즈 2)·내답/정답/해설', wnote['cards'] == 3 and '3개' in wnote['count']
            and any('받아쓰기' in b for b in wnote['badges']) and any('맞춤법 퀴즈' in b for b in wnote['badges'])
            and all(r.startswith('💡') for r in wnote['rules']) and wnote['tools'], wnote)
        pg.screenshot(path=str(SHOTS / '09-wrongnote.png'))
        # 한 건 지우기
        pg.click('#wrongList .wdel')
        pg.wait_for_timeout(100)
        after_del = pg.evaluate("({cards: document.querySelectorAll('#wrongList .wcard').length, count: document.querySelector('#wrongCount').innerText})")
        chk('P27 오답노트 한 건 삭제', after_del['cards'] == 2 and '2개' in after_del['count'], after_del)
        # 전체 지우기 확인창 취소 → 다시 지우기
        pg.click('#wrongClear')
        pg.wait_for_timeout(80)
        pg.click('#wrongNo')
        pg.wait_for_timeout(80)
        c1 = pg.evaluate("document.querySelectorAll('#wrongList .wcard').length")
        pg.click('#wrongClear')
        pg.wait_for_timeout(80)
        pg.click('#wrongYes')
        pg.wait_for_timeout(120)
        c2 = pg.evaluate("({cards: document.querySelectorAll('#wrongList .wcard').length, empty: !!document.querySelector('#wrongList .empty'), badgeHidden: document.querySelector('#tabWrongN').hidden})")
        chk('P28 오답노트 전체 지우기(취소/확인)', c1 == 2 and c2['cards'] == 0 and c2['empty'] and c2['badgeHidden'], (c1, c2))

        # 오답노트 → 다시 풀기(퀴즈)
        pg.click('.tab[data-tab="quiz"]')
        pg.wait_for_timeout(100)
        pg.click('#quizChips .chip[data-qcat="vocab"]')
        pg.wait_for_timeout(90)
        mq = answer_current(pg, want_correct=False)
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(120)
        retry_attr = pg.get_attribute('#wrongList [data-retry]', 'data-retry')
        pg.click('#wrongList [data-retry]')
        pg.wait_for_timeout(150)
        rscreen = pg.evaluate("({screen: document.querySelector('.screen:not([hidden])').dataset.screen, cat: (document.querySelector('.qcat')||{}).innerText||'', idx: (document.querySelector('.qidx')||{}).innerText||''})")
        mr = answer_current(pg, want_correct=True)
        pg.click('#qNext')
        pg.wait_for_timeout(100)
        rres = pg.evaluate("({title: (document.querySelector('.score-t')||{}).innerText||'', stamp: document.querySelector('.stamp') ? document.querySelector('.stamp').innerText.replace(/\\s+/g,'') : ''})")
        chk('P29 오답노트 다시 풀기(퀴즈 단일 문항)', retry_attr == ('ks:wrong:quiz:' + mq['id']) and rscreen['screen'] == 'quiz' and rscreen['idx'] == '1 / 1' and mr['n'] == 1 and mr['id'] == mq['id'] and rres['title'] == '한 문제 다시 풀기 완료' and rres['stamp'] == '1/1', (retry_attr, rscreen, rres))

        # 오답노트 → 다시 풀기(받아쓰기)
        pg.click('.tab[data-tab="dictation"]')
        pg.wait_for_timeout(90)
        pg.click('#levelChips .chip[data-level="0"]')
        pg.wait_for_timeout(80)
        pg.click('#sentGrid button[data-si="2"]')
        pg.wait_for_timeout(80)
        pg.fill('#dictInput', '틀린 답')
        pg.click('#btnCheck')
        pg.wait_for_timeout(100)
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(120)
        dkey = pg.evaluate("Object.keys(localStorage).filter(k => k.indexOf('ks:wrong:dict:') === 0)[0]")
        pg.click('#wrongList .wcard:has(.wbadge.dict) [data-retry]')
        pg.wait_for_timeout(150)
        dretry = pg.evaluate("({screen: document.querySelector('.screen:not([hidden])').dataset.screen, no: document.querySelector('#dictNo').innerText, idx: document.querySelector('#sentGrid button.cur') ? document.querySelector('#sentGrid button.cur').getAttribute('data-si') : null})")
        chk('P30 오답노트 다시 풀기(받아쓰기 문장)', dkey and dretry['screen'] == 'dictation' and dretry['no'] == '3' and dretry['idx'] == '2', (dkey, dretry))

        # ── 스피드 레이싱 (새 갈래 포함) ──
        pg.click('.tab[data-tab="home"]')
        pg.wait_for_timeout(80)
        pg.click('#sc-home [data-home-go="race"]')
        pg.wait_for_timeout(120)
        rs0 = pg.evaluate("({pool: [...document.querySelectorAll('#quizBody .rs-box b')].map(e => e.innerText), start: !!document.querySelector('#quizBody .rstart')})")
        pg.click('#quizChips .chip[data-qcat="idiom"]')
        pg.wait_for_timeout(100)
        rs1 = pg.evaluate("({pool: [...document.querySelectorAll('#quizBody .rs-box b')].map(e => e.innerText)})")
        pg.click('#btnRaceGo')
        pg.wait_for_selector('#raceOverlay.on', timeout=5000)
        pg.wait_for_selector('#racePanel.on', timeout=14000)
        pg.wait_for_timeout(150)
        race0 = pg.evaluate("() => { const R = window.KSRACE ? window.KSRACE.state : null; return R ? {cat: R.cat, gi: R.gi, phase: R.phase, id: R.qItem && R.qItem.id, a: R.qItem && R.qItem.a, opts: R.qItem && R.qItem.options, n: document.querySelectorAll('#raceOpts .ropt').length} : {no: true}; }")
        if race0.get('id'):
            pg.click('#raceOpts .ropt[data-o="%d"]' % race0['a'])
            pg.wait_for_timeout(600)
        race1 = pg.evaluate("() => { const R = window.KSRACE ? window.KSRACE.state : null; return R ? {correct: R.correct, wrong: R.wrong, phase: R.phase, prog: document.querySelector('#raceProg').innerText} : {no: true}; }")
        pg.screenshot(path=str(SHOTS / '10-race.png'))
        pg.click('#raceExit')
        pg.wait_for_timeout(150)
        race2 = pg.evaluate("({overlay: document.querySelector('#raceOverlay').classList.contains('on'), start: !!document.querySelector('#quizBody .rstart'), mode: document.querySelector('#quizModes .msw[data-mode=\"race\"]').getAttribute('aria-pressed')})")
        chk('P31 스피드 레이싱 시작 카드(전체 304·관용구 40문제)', rs0['start'] and rs0['pool'] == ['—', '304문제'] and rs1['pool'] == ['—', '40문제'], (rs0, rs1))
        chk('P32 레이싱 출발 → 게이트 문항 정답 처리 → 나가기', race0.get('cat') == 'idiom' and race0.get('n') == 2 and race1.get('correct') == 1 and race1.get('wrong') == 0 and not race2['overlay'] and race2['start'] and race2['mode'] == 'true', (race0, race1, race2))

        # ── 390×844 각 화면 가로 넘침·스크린샷 ──
        over = {}
        for tab in ['home', 'dictation', 'quiz', 'rules', 'wrong']:
            pg.click('.tab[data-tab="%s"]' % tab)
            pg.wait_for_timeout(100)
            if tab == 'quiz':
                pg.click('#quizModes .msw[data-mode="normal"]')
                pg.wait_for_timeout(80)
            over[tab] = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, bw: document.body.scrollWidth, vis: document.querySelector('.screen:not([hidden])').dataset.screen})")
            pg.screenshot(path=str(SHOTS / ('11-portrait-%s.png' % tab)), full_page=False)
        chk('P33 390×844 전 화면 가로 넘침 0', all(v['sw'] <= v['iw'] + 1 and v['bw'] <= v['iw'] + 1 and v['vis'] == k for k, v in over.items()), over)

        ctx.close()

        # ══════════ 2. 가로(844×390)·소형(320×568) ══════════
        ctx2 = br.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2,
                              locale='ko-KR', has_touch=True, is_mobile=True)
        pg2 = ctx2.new_page()
        pg2.set_default_timeout(15000)
        watch(pg2, 'pwa-landscape')
        pg2.goto('http://127.0.0.1:8971/happystudy/korean-spelling/', wait_until='load')
        pg2.wait_for_timeout(500)
        ls0 = pg2.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, ts: !document.getElementById('titleScreen').classList.contains('gone')})")
        pg2.screenshot(path=str(SHOTS / '12-landscape-title.png'))
        pg2.click('#tsStart')
        pg2.wait_for_timeout(250)
        land = {}
        for tab in ['home', 'dictation', 'quiz', 'rules', 'wrong']:
            pg2.click('.tab[data-tab="%s"]' % tab)
            pg2.wait_for_timeout(120)
            land[tab] = pg2.evaluate("""() => {
              const tb = document.querySelector('.tabs').getBoundingClientRect();
              const screen = document.querySelector('.screen:not([hidden])');
              return {sw: document.documentElement.scrollWidth, iw: window.innerWidth, bw: document.body.scrollWidth,
                      vis: screen.dataset.screen, tabTop: Math.round(tb.top), tabBottom: Math.round(tb.bottom), ih: window.innerHeight,
                      tabsIn: tb.bottom <= window.innerHeight + 1 && tb.top >= 0};
            }""")
            if tab in ('home', 'quiz', 'dictation'):
                pg2.screenshot(path=str(SHOTS / ('13-landscape-%s.png' % tab)))
        # 가로에서 퀴즈 한 문제 풀기
        pg2.click('.tab[data-tab="quiz"]')
        pg2.wait_for_timeout(120)
        pg2.click('#quizModes .msw[data-mode="normal"]')
        pg2.wait_for_timeout(100)
        lm = answer_current(pg2, want_correct=True)
        chk('P34 가로 844×390 — 모든 화면 넘침 0·탭바 화면 안', ls0['sw'] <= ls0['iw'] + 1 and all(v['sw'] <= v['iw'] + 1 and v['bw'] <= v['iw'] + 1 and v['tabsIn'] and v['vis'] == k for k, v in land.items()), land)
        chk('P35 가로에서 퀴즈 풀이 정상', lm['n'] == 1 and pg2.evaluate("!!document.querySelector('.feed.good')"), lm.get('id'))
        ctx2.close()

        ctx3 = br.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2,
                              locale='ko-KR', has_touch=True, is_mobile=True)
        pg3 = ctx3.new_page()
        pg3.set_default_timeout(15000)
        watch(pg3, 'pwa-320')
        pg3.goto('http://127.0.0.1:8971/happystudy/korean-spelling/', wait_until='load')
        pg3.wait_for_timeout(500)
        pg3.click('#tsStart')
        pg3.wait_for_timeout(250)
        small = {}
        for tab in ['home', 'dictation', 'quiz', 'rules']:
            pg3.click('.tab[data-tab="%s"]' % tab)
            pg3.wait_for_timeout(100)
            small[tab] = pg3.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth, bw: document.body.scrollWidth})")
        pg3.screenshot(path=str(SHOTS / '14-small-home.png'))
        chk('P36 320×568 소형 화면 가로 넘침 0', all(v['sw'] <= v['iw'] + 1 and v['bw'] <= v['iw'] + 1 for v in small.values()), small)
        ctx3.close()

        # ══════════ 3. 미니앱 (피클 전용 리모컨 포함) ══════════
        ctx4 = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              locale='ko-KR', has_touch=True, is_mobile=True)
        pg4 = ctx4.new_page()
        pg4.set_default_timeout(15000)
        pg4.add_init_script('window.__PICKLE_MINIAPP__ = true;')
        watch(pg4, 'mini-app')
        pg4.goto('http://127.0.0.1:8972/mini-apps/korean-spelling/index.html', wait_until='load')
        pg4.wait_for_timeout(600)
        mini0 = pg4.evaluate("""() => ({
          lv: DICT.levels.map(l => l.key + ':' + l.sentences.length),
          q: QUIZ.items.length, r: RULES.length,
          remoteBtn: !!document.querySelector('#hjTestBtn'),
          studyBase: document.querySelector('#dictStudy').getAttribute('href')
        })""")
        chk('P37 미니앱 데이터 140/304/64·테스트 리모컨 표시', mini0['lv'] == ['e12:35', 'e34:35', 'e56:35', 'gen:35'] and mini0['q'] == 304 and mini0['r'] == 64 and mini0['remoteBtn'], mini0)
        pg4.click('#hjTestBtn')
        pg4.wait_for_timeout(150)
        panel_btns = pg4.evaluate("[...document.querySelectorAll('#hjTestPanel button')].map(b => b.innerText)")
        chk('P38 미니앱 테스트 리모컨 패널 동작 목록', any('오답 5건' in b for b in panel_btns) and any('받아쓰기 5문장' in b for b in panel_btns), panel_btns[:5])
        # 오답 5건 채우기
        pg4.evaluate("[...document.querySelectorAll('#hjTestPanel button')].find(b => b.innerText.indexOf('오답 5건') >= 0).click()")
        pg4.wait_for_timeout(200)
        act1 = pg4.evaluate("({cards: document.querySelectorAll('#wrongList .wcard').length, screen: document.querySelector('.screen:not([hidden])').dataset.screen, badge: document.querySelector('#tabWrongN').innerText})")
        chk('P39 미니앱 리모컨 — 오답 5건 채우기', act1['cards'] == 5 and act1['screen'] == 'wrong' and act1['badge'] == '5', act1)
        # 기록 초기화
        pg4.click('#hjTestBtn')
        pg4.wait_for_timeout(100)
        pg4.evaluate("[...document.querySelectorAll('#hjTestPanel button')].find(b => b.innerText.indexOf('기록 초기화') >= 0).click()")
        pg4.wait_for_timeout(700)
        act2 = pg4.evaluate("({wrong: Object.keys(localStorage).filter(k => k.indexOf('ks:') === 0).length, title: !!document.getElementById('titleScreen')})")
        chk('P40 미니앱 리모컨 — 기록 초기화', act2['wrong'] == 0, act2)
        # 미니앱 공부방 링크 절대 URL
        pg4.click('#tsStart')
        pg4.wait_for_timeout(200)
        pg4.click('.tab[data-tab="dictation"]')
        pg4.wait_for_timeout(120)
        chk('P41 미니앱 공부방 연동 링크 절대 URL', mini0['studyBase'].startswith('https://toheartgirl.github.io/happystudy/elementary/?from=dictation'), mini0['studyBase'])
        pg4.screenshot(path=str(SHOTS / '15-mini-home.png'))
        ctx4.close()

        # ══════════ 4. 허브 카드 ══════════
        ctx5 = br.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR')
        pg5 = ctx5.new_page()
        watch(pg5, 'hub')
        pg5.goto('http://127.0.0.1:8971/happystudy/', wait_until='load')
        pg5.wait_for_timeout(400)
        hub = pg5.evaluate("""() => {
          const a = document.querySelector('a[href="./korean-spelling/"]');
          return a ? {em: a.querySelector('em').innerText, strong: a.querySelector('strong').innerText} : null;
        }""")
        chk('P42 허브 카드 문구 갱신', hub and '140문장' in hub['em'] and '304문제' in hub['em'] and '64장' in hub['em'], hub)
        ctx5.close()

        br.close()

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== main_qa: %d/%d PASS ====' % (ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print('  FAIL:', r['name'], r['extra'])
    print('ALL_ERRORS:', len(ALL_ERRORS))
    for e in ALL_ERRORS[:20]:
        print('  ERR', e)
    json.dump({'results': RES, 'errors': ALL_ERRORS}, open(HERE / 'results-main.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if (ok == len(RES) and not ALL_ERRORS) else 1


if __name__ == '__main__':
    raise SystemExit(run())
