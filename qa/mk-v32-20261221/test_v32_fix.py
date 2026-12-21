#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v32 — 이슈 #6 Codex v31 재검수 R30-01·02·03(관용 표현 iv10·iv38·iv39) 수정 검증.

- data: iv10·iv38·iv39 수정 데이터(발문·보기·해설·오답 정리), 추가 사전 대조 수정(iv48·iv40·v191·s43·s46),
        50문항 품질 규칙, 공개본 🧪 0건
- flow: iv10·iv38·iv39 를 실제 화면에서 풀이(오답 선택 → 해설 · 오답 노트 등록 → 새로고침 → 오답 복습에서 수정된 문항·정답 해설 → 오답 해제)
로컬 서버: /workspace/work 루트를 127.0.0.1:8892 에서 직접 띄운다. 라이브: MK_URL 환경변수.
"""
import json, os, sys, time, re, threading, functools, http.server, socketserver, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE, ARGS_MULTI

ROOT = Path('/workspace/work/happystudy/qa/mk-v32-20261221')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8892/happystudy/middle-korean/')
LETTERS = '①②③④⑤'
RESULTS = []
CUR = {'group': ''}


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_local_server():
    if os.environ.get('MK_URL'):
        return None
    handler = functools.partial(_QuietHandler, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8892), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.4)
    return srv


def chk(name, cond, extra=''):
    RESULTS.append({'group': CUR['group'], 'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:240] if str(extra) else ''), flush=True)


def shot(pg, name):
    try:
        pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception:
        pass


def visible(pg, sel):
    return pg.evaluate("(s) => { var e=document.querySelector(s); if(!e) return false; var r=e.getBoundingClientRect(); var cs=getComputedStyle(e); return r.width>0 && r.height>0 && cs.visibility!=='hidden' && cs.display!=='none'; }", sel)


def attach(pg):
    pg.set_default_timeout(6000)
    pg._errs = []
    pg._cons = []
    pg.on('pageerror', lambda e: pg._errs.append(str(e)))
    pg.on('console', lambda m: pg._cons.append(m.text) if m.type == 'error' else None)
    return pg


def enter(pg):
    pg.wait_for_timeout(300)
    if pg.evaluate("document.body.classList.contains('ts-on')"):
        pg.evaluate("document.getElementById('tsStart').click()")
        pg.wait_for_timeout(180)


def clean_tags(s):
    return re.sub(r'<[^>]*>', '', s or '')


def keys_map(pg):
    return pg.evaluate("""() => {
      const m = {};
      for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) {
        m[q.id] = { a:q.a, choices:q.choices, why:q.why||'', note:q.note||'', q:q.q, grade:q.grade, level:q.level, tag:q.tag, group:g.subject||'' };
      }
      return m;
    }""")


# ================================================================ 1. 데이터
def group_data(pg):
    CUR['group'] = 'data'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    d = pg.evaluate("""() => {
      const all = [];
      AREAS.forEach(a => a.groups.forEach(g => g.questions.forEach(q => all.push({id:q.id, a:q.a, len:q.choices.length, q:q.q, choices:q.choices, why:q.why||'', note:q.note||'', grade:q.grade, area:a.id}))));
      const st = {}; STUDY.forEach(s => { st[s.id] = {id:s.id, cat:s.cat, title:s.title, body:s.body||'', eg:s.eg||'', check:s.check||null}; });
      const gl = GLOSSARY.map(g => ({t:g.t, cat:g.cat}));
      const vocabLast = AREAS.find(a=>a.id==='vocab').groups.slice(-4).map(g => [g.subject, g.questions.map(q => q.id)]);
      return { all, st, gl, vocabLast, total: all.length,
        dom: { tsMeta: document.getElementById('tsMeta').textContent, areaCount: document.getElementById('areaCount').textContent,
               hubCardMeta: document.getElementById('hubCardMeta').textContent, statSolved: document.getElementById('statSolved').textContent.replace(/\\s+/g,'') },
        remote: { api: typeof window.__hjTestRemote, nodes: document.querySelectorAll('[id^=hjTest]').length,
                  btn: Array.from(document.querySelectorAll('button')).filter(b => b.textContent.indexOf('🧪') >= 0 || b.id === 'hjTestBtn').length } };
    }""")
    km = {q['id']: q for q in d['all']}
    chk('data: total 1050 · vocab 4 new groups 12/12/13/13', d['total'] == 1050 and [len(g[1]) for g in d['vocabLast']] == [12, 12, 13, 13]
        and d['vocabLast'][0][1][0] == 'iv01' and d['vocabLast'][3][1][-1] == 'iv50', d['vocabLast'])
    chk('data: static counts 1050 / 112 / 46', d['dom']['tsMeta'] == '1050문항 · 용어 112개 · 개념 카드 46장' and d['dom']['areaCount'] == '4개 영역 · 1050문항'
        and d['dom']['hubCardMeta'] == '용어 112 · 카드 46' and d['dom']['statSolved'] == '0/1050', d['dom'])

    # ---- R30-01 · iv10 ----
    q = km['iv10']
    chk('iv10: 발문이 손이 거칠어로 수정 (손이 매워 제거)',
        '<span class="ul">손이 거칠어</span>' in q['q'] and '손이 매워' not in q['q'] and '형의 물건을 자주 가져갔다' in q['q'], q['q'])
    chk('iv10: 보기 재대조 — ② 손버릇이 좋지 않아 남의 물건을 잘 가져갔다, 정답 ② 유지',
        q['choices'] == ['손이 차가워 물건을 잘 잡지 못했다', '손버릇이 좋지 않아 남의 물건을 잘 가져갔다', '손이 커서 물건을 많이 들 수 있었다', '손이 아파 일을 하지 못했다'] and q['a'] == 1 and len(q['choices']) == 4)
    chk('iv10: why 사전 뜻(도둑질 같은 나쁜 손버릇 · 손이 맵다와 구별)',
        '도둑질 같은 나쁜 손버릇' in q['why'] and "'손이 거칠다'" in q['why'] and "'손이 맵다'" in q['why'] and '야무지다' in q['why']
        and '슬쩍 가지는 버릇' not in q['why'] and len(q['why']) >= 45, q['why'])
    chk('iv10: note ①③④ 설명 + 손이 맵다/손이 거칠다 구별', all(x in q['note'] for x in ('①', '③', '④')) and '손이 거칠다' in q['note'] and len(q['note']) >= 45, q['note'])

    # ---- R30-03 · iv38 ----
    q = km['iv38']
    chk('iv38: 보기 ③을 명백히 틀린 귀를 기울었다로 교체 (조사 생략형 귀 기울였다·귀 기울였다 없음)',
        q['choices'] == ['그의 말에 귀를 기울였다', '그의 말에 귀를 기울히였다', '그의 말에 귀를 기울었다', '그의 말에 귀를 기울게 했다'] and q['a'] == 0
        and not any('귀 기울였다' in c for c in q['choices']), q['choices'])
    chk('iv38: why 사전 귀(를) 기울이다 조사 생략 가능 안내', "'귀(를) 기울이다'" in q['why'] and '생략' in q['why'] and '기울였다' in q['why'] and len(q['why']) >= 45, q['why'])
    chk('iv38: note ②③④ 설명 (③은 기울다 활용형 기울었다)', all(x in q['note'] for x in ('②', '③', '④')) and '기울다' in q['note'] and "빠뜨렸" not in q['note'], q['note'])

    # ---- R30-02 · iv39 ----
    q = km['iv39']
    chk('iv39: 보기 ①을 명백히 틀린 목이 메였다로 교체 (목메어 없음)',
        q['choices'] == ['그 소식에 목이 메였다 말을 잇지 못했다', '그 소식에 목이 메어 말을 잇지 못했다', '그 소식에 목이 매어 말을 잇지 못했다', '그 소식에 목을 메어 말을 잇지 못했다']
        and q['a'] == 1 and not any('목메어' in c for c in q['choices']), q['choices'])
    chk('iv39: why 목이 메다·목메다 모두 바름 + 메었다 활용', '목메다' in q['why'] and '모두 바른' in q['why'] and '메었다' in q['why'] and '매다' in q['why'] and len(q['why']) >= 45, q['why'])
    chk('iv39: note ①③④ 설명 (①은 메였다 활용 오류)', all(x in q['note'] for x in ('①', '③', '④')) and '메었다' in q['note'] and '띄어 쓰지 않은 잘못' not in q['note'], q['note'])

    # ---- 추가 사전 대조 ----
    chk('extra: v191 note 손이 맵다 뜻 수정', '때리면 몹시 아프거나' in km['v191']['note'] and '손버릇이 좋지 않음' not in km['v191']['note'], km['v191']['note'])
    chk('extra: iv40 why 졸이다 뜻풀이 사전 기준', '속을 태우다시피 초조해하다' in km['iv40']['why'] and '설레게' not in km['iv40']['why'], km['iv40']['why'])
    q = km['iv48']
    chk('extra: iv48 손에 꼽을 → 손꼽을 · why 손꼽다',
        '<span class="ul">손꼽을</span>' in q['q'] and '손에 꼽' not in q['q'] and "'손꼽다'" in q['why'] and q['a'] == 2, (q['q'], q['why']))

    # ---- 50문항 품질 규칙 (v31 규칙 유지) ----
    bad_len, bad_chr, miss, dup, bad_len50 = [], [], [], [], []
    for i in range(1, 51):
        q = km['iv%02d' % i]
        if len(q['why']) < 45 or len(q['note']) < 45:
            bad_len.append(q['id'])
        if any(c in q['why'] or c in q['note'] for c in ('<', '>', '|')):
            bad_chr.append(q['id'])
        for j in range(len(q['choices'])):
            if j != q['a'] and LETTERS[j] not in q['note']:
                miss.append((q['id'], LETTERS[j]))
        if len(set(q['choices'])) != len(q['choices']) or len(q['choices']) != 4:
            dup.append(q['id'])
        if q['q'].count('손이 매워') or any('손이 매워' in c for c in q['choices']):
            bad_len50.append(q['id'])
        if any('목메어' in c for c in q['choices']) or any('귀 기울였다' in c for c in q['choices']):
            bad_len50.append(q['id'])
    chk('iv01~50: why/note >= 45자 · HTML/파이프 없음 · 오답 원문자 포함 · 4지선다 중복 없음', not (bad_len or bad_chr or miss or dup), (bad_len, bad_chr, miss[:3], dup))
    chk('iv01~50: 수정 전 오개념 보기(손이 매워·목메어·귀 기울였다) 잔존 0', not bad_len50, bad_len50)

    # ---- STUDY / GLOSSARY ----
    st = d['st']
    s43 = st['s43']['body']
    chk('study s43: 관용구 40선 40행 유지', len(re.findall(r'<tr><td>', s43)) == 40, len(re.findall(r'<tr><td>', s43)))
    chk('study s43: 손이 맵다 뜻 수정 · 귀가 무겁다→입이 무겁다 · 손에 꼽다→손꼽다',
        '<tr><td>손이 맵다</td><td>때리는 힘이 세거나 일이 빈틈없이 야무지다</td></tr>' in s43
        and '귀가 무겁다' not in s43 and '<tr><td>입이 무겁다</td><td>말을 함부로 옮기지 않는다</td></tr>' in s43
        and '손에 꼽다' not in s43 and '<tr><td>손꼽다</td><td>수가 적어 손가락으로 헤아릴 정도다</td></tr>' in s43)
    s46 = st['s46']
    chk('study s46: 귀를 기울이다 행 — 귀(를) 기울이다 조사 생략 가능 안내',
        '<tr><td>귀를 기울이다</td><td>귀를 기울히였다 / 귀를 기울었다</td><td>‘귀(를) 기울이다’ 조사 생략 가능, ‘기울이-’ 활용</td></tr>' in s46['body']
        and '귀 기울이다 / 기울히였다' not in s46['body'])
    chk('study s46: 목이 메다 행 — 목메다도 같은 말로 안내',
        '<tr><td>목이 메다</td><td>목이 매다 / 목을 메다</td><td>‘메다’는 막힘(‘목메다’도 같은 말), ‘매다’는 묶음</td></tr>' in s46['body']
        and '목메다 / 목이 매다' not in s46['body'])
    chk('study s46: eg·확인문제 why 사전 뜻 반영',
        '귀를 기울였다' in s46['eg'] and '귀 기울였다' in s46['eg'] and '모두 바른' in s46['eg'] and '조사가 빠진 잘못' not in s46['eg']
        and '속을 태우다시피 초조해하다' in s46['check']['why'] and '설레게' not in s46['check']['why'], (s46['eg'], s46['check']['why']))
    chk('glossary: 112개 유지', len(d['gl']) == 112 and len(set(g['t'] for g in d['gl'])) == 112, len(d['gl']))

    # ---- 공개본 🧪 0건 ----
    src = ''
    try:
        src = urllib.request.urlopen(URL, timeout=15).read().decode('utf-8', 'replace')
    except Exception as e:
        src = 'FETCHERR ' + str(e)
    chk('public: 공개본 HTML·화면에 테스트 리모컨(🧪) 0건',
        ('hj-test-remote' not in src) and ('__hjTestRemote' not in src) and ('hjTest' not in src)
        and d['remote']['api'] == 'undefined' and d['remote']['nodes'] == 0 and d['remote']['btn'] == 0,
        (d['remote'], src.count('hj-test-remote'), src.count('🧪')))
    shot(pg, 'v32-home-390')
    chk('no errors in data group', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ================================================================ 2. 실제 풀이 · 오답 복습
CASES = [
    # id, group index, position (1-based in group), wrong choice index (0-based), label
    ('iv10', '45', 10, 0, 'iv10'),
    ('iv38', '48', 1, 1, 'iv38'),
    ('iv39', '48', 2, 0, 'iv39'),
]


def run_case(pg, qid, gi, pos, wrong_idx, label):
    pg.evaluate("() => { try{localStorage.clear(); sessionStorage.clear();}catch(e){} }")
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    km = keys_map(pg)
    q = km[qid]
    eclick = lambda s, w=120: (pg.evaluate("(s)=>{const e=document.querySelector(s); if(e) e.click();}", s), pg.wait_for_timeout(w))

    eclick('[data-act="area"][data-arg="vocab"]', 400)
    chk(label + ': vocab picker 49단원', pg.evaluate("() => document.querySelectorAll('#pickBody [data-gi]').length") == 49)
    eclick('#pickBody [data-gi="%s"]' % gi, 450)
    chk(label + ': 단원 시작 quiz 표시', visible(pg, '#quiz'))

    # 앞 문항은 정답으로 넘어가 목표 문항에 도달 (단원 순서 = vocab 그룹 45~48 = iv01~iv50 순)
    group_ids = pg.evaluate("(gi) => { const vg = AREAS.find(a=>a.id==='vocab'); const g = vg.groups.slice(-4)[parseInt(gi,10)-45]; return g.questions.map(q=>q.id); }", gi)
    reached = False
    for step in range(15):
        cur_pos = pg.locator('#qpos').inner_text().strip()
        n_now = int(cur_pos.split('/')[0].strip())
        if n_now == pos:
            reached = True
            break
        cur_id = group_ids[n_now - 1]
        pg.evaluate("document.querySelector('#choices .choice:nth-child(%d)').click()" % (km[cur_id]['a'] + 1)); pg.wait_for_timeout(110)
        eclick('#nextBtn', 150)
    chk(label + ': 목표 문항 도달 (%d번째)' % pos, reached, pg.locator('#qpos').inner_text())

    dom = pg.evaluate("""() => ({ qText: document.getElementById('qText').innerText,
        choices: Array.from(document.querySelectorAll('#choices .choice .txt')).map(e => e.textContent) })""")
    expect_q_plain = clean_tags(q['q'])
    chk(label + ': 화면 발문·보기 4개가 데이터와 일치', dom['qText'].strip() == expect_q_plain.strip() and dom['choices'] == q['choices'], (dom['qText'][:70], dom['choices']))
    if qid == 'iv10':
        chk('iv10 화면: 손이 거칠어 표시 · 손이 매워 없음', '손이 거칠어' in dom['qText'] and '손이 매워' not in dom['qText'])
    if qid == 'iv38':
        chk('iv38 화면: ③이 귀를 기울었다 · 귀 기울였다 보기 없음', dom['choices'][2] == '그의 말에 귀를 기울었다' and not any('귀 기울였다' in c for c in dom['choices']))
    if qid == 'iv39':
        chk('iv39 화면: ①이 목이 메였다 · 목메어 보기 없음', dom['choices'][0] == '그 소식에 목이 메였다 말을 잇지 못했다' and not any('목메어' in c for c in dom['choices']))
    shot(pg, 'v32-%s-prompt' % label)

    # 오답 선택 → 해설
    pg.evaluate("document.querySelector('#choices .choice:nth-child(%d)').click()" % (wrong_idx + 1)); pg.wait_for_timeout(220)
    fb = pg.evaluate("""() => ({ verdict: document.getElementById('verdict').innerText, why: document.getElementById('fbWhy').innerText,
        note: document.getElementById('fbNote').innerText, okIdx: Array.from(document.querySelectorAll('#choices .choice')).findIndex(e=>e.classList.contains('correct')),
        noIdx: Array.from(document.querySelectorAll('#choices .choice')).findIndex(e=>e.classList.contains('wrong')) })""")
    chk(label + ': 오답 선택 → 오답 판정 · 정답 위치 표시', '오답' in fb['verdict'] and fb['okIdx'] == q['a'] and fb['noIdx'] == wrong_idx and ('정답 ' + LETTERS[q['a']]) in fb['verdict'], fb['verdict'])
    chk(label + ': 오답 선택 → 화면 정답 근거·오답 정리가 수정 데이터와 일치', fb['why'].strip() == clean_tags(q['why']).strip() and fb['note'].strip() == clean_tags(q['note']).strip(), (fb['why'][:60], fb['note'][:60]))
    shot(pg, 'v32-%s-wrong-feedback' % label)
    wrong_store = pg.evaluate("() => { try { return JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]'); } catch(e) { return []; } }")
    chk(label + ': 오답 노트에 등록됨', wrong_store == [qid], wrong_store)

    # 홈으로 → 새로고침 → 오답 노트 다시 풀기
    eclick('#quitBtn', 350)
    chk(label + ': 나가기 → 홈 표시', visible(pg, '#home'))
    pg.reload(); pg.wait_for_timeout(800); enter(pg)
    chk(label + ': 재접속 후 오답 배지 1', pg.locator('#pillWrong').inner_text().strip().startswith('1'), pg.locator('#pillWrong').inner_text())
    eclick('[data-act="wrong"]', 350)
    chk(label + ': 오답 복습 시작', visible(pg, '#quiz') and pg.locator('#qpos').inner_text().strip().startswith('1 / 1'), pg.locator('#qpos').inner_text())
    dom2 = pg.evaluate("""() => ({ qText: document.getElementById('qText').innerText,
        choices: Array.from(document.querySelectorAll('#choices .choice .txt')).map(e => e.textContent) })""")
    chk(label + ': 오답 복습 화면에 수정된 발문·보기', dom2['qText'].strip() == expect_q_plain.strip() and dom2['choices'] == q['choices'], (dom2['qText'][:70], dom2['choices']))
    shot(pg, 'v32-%s-review-prompt' % label)
    pg.evaluate("document.querySelector('#choices .choice:nth-child(%d)').click()" % (q['a'] + 1)); pg.wait_for_timeout(220)
    fb2 = pg.evaluate("""() => ({ verdict: document.getElementById('verdict').innerText, why: document.getElementById('fbWhy').innerText,
        note: document.getElementById('fbNote').innerText })""")
    chk(label + ': 오답 복습 정답 → 정답 판정 · 수정 해설 일치', '정답' in fb2['verdict'] and fb2['why'].strip() == clean_tags(q['why']).strip() and fb2['note'].strip() == clean_tags(q['note']).strip(), fb2['verdict'])
    shot(pg, 'v32-%s-review-correct' % label)
    eclick('#nextBtn', 300)
    chk(label + ': 오답 복습 결과 화면 1 / 1', visible(pg, '#result') and pg.locator('#scoreNum').inner_text().strip() == '1' and '1' in pg.locator('#scoreTotal').inner_text(), (pg.locator('#scoreNum').inner_text(), pg.locator('#scoreTotal').inner_text()))
    eclick('#homeBtn', 300)
    wrong_after = pg.evaluate("() => { try { return JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]'); } catch(e) { return []; } }")
    chk(label + ': 복습 후 오답 해제 · 배지 0', wrong_after == [] and pg.locator('#pillWrong').inner_text().strip().startswith('0'), (wrong_after, pg.locator('#pillWrong').inner_text()))
    chk(label + ': 오류 0건', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


def group_flow(pg):
    CUR['group'] = 'flow'
    for qid, gi, pos, widx, label in CASES:
        run_case(pg, qid, gi, pos, widx, label)


def fresh(b, w, h):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=(w < 600), has_touch=(w < 600))
    pg = ctx.new_page()
    pg.goto('about:blank')
    return ctx, pg


def main():
    want = sys.argv[1:] or ['data', 'flow']
    args = ARGS_MULTI if os.environ.get('MK_ARGS') == 'multi' else ARGS_SINGLE   # multi: 스크린샷 캡처 가능
    start_local_server()
    with sync_playwright() as pw:
        for gname in want:
            ok_done = False
            for attempt in range(1, 5):
                before = len(RESULTS)
                CUR['group'] = gname
                b = None
                try:
                    b, ctx0, pg0 = launch(pw, args)
                    attach(pg0)
                    if gname == 'data':
                        pg0.goto(URL); pg0.wait_for_timeout(500)
                        group_data(pg0)
                    else:
                        group_flow(pg0)
                    b.close()
                    ok_done = True
                    break
                except Exception as e:
                    print('GROUP %s attempt %d crashed: %s' % (gname, attempt, str(e)[:220]), flush=True)
                    del RESULTS[before:]
                    try:
                        if b: b.close()
                    except Exception:
                        pass
                    time.sleep(2)
            if not ok_done:
                chk(gname + ' completed', False, 'browser crashed repeatedly')
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v32fix.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)


if __name__ == '__main__':
    main()
