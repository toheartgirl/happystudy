#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v31 — 이슈 #6 Codex v29 재검수 R28-01~06 + 저장 실패(여유 0/95/6000·2탭) + 가로 568×320 검증.
로컬 서버: 이 스크립트가 /workspace/work 를 루트로 127.0.0.1:8892 에서 직접 띄운다.
"""
import json, os, sys, time, traceback, threading, functools, http.server, socketserver, re, hashlib, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE

ROOT = Path('/workspace/work/happystudy/qa/mk-v33-20261223')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8892/happystudy/middle-korean/')
LETTERS = '①②③④⑤'
RESULTS = []
CUR = {'group': ''}
BACKUP = Path('/workspace/work/backup/20261223-middle-korean-v33')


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
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:260] if str(extra) else ''), flush=True)


def shot(pg, name):
    try:
        pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception:
        pass


def attach(pg):
    errs, cons = [], []
    pg.set_default_timeout(8000)
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cons.append(m.text[:240]) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg._errs = errs
    pg._cons = cons
    return pg


def fresh_ctx(b, width=390, height=844, mobile=True, clock=False, init_script=None):
    ctx = b.new_context(viewport={'width': width, 'height': height}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=mobile, has_touch=mobile)
    if init_script:
        ctx.add_init_script(init_script)
    pg = attach(ctx.new_page())
    if clock:
        pg.clock.install()
    return ctx, pg


def enter(pg):
    pg.wait_for_timeout(350)
    if pg.evaluate("document.body.classList.contains('ts-on')"):
        pg.locator('#tsStart').click()
        pg.wait_for_timeout(150)


def tap(pg, sel, wait=120):
    pg.locator(sel).first.click()
    if wait:
        pg.wait_for_timeout(wait)


def visible(pg, sel):
    try:
        return pg.locator(sel).first.is_visible()
    except Exception:
        return False


def keys_map(pg):
    return pg.evaluate("""() => {
      const m = {};
      for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) {
        m[q.id] = { a: q.a, len: q.choices.length, q: q.q, why: q.why, note: q.note, area: ar.id };
      }
      return m;
    }""")


def store(pg):
    return pg.evaluate("""() => Object.fromEntries(Object.entries(localStorage).map(([k,v])=>{ try{return [k, JSON.parse(v)];}catch(e){ return [k, v]; } }))""")


def goto_app(pg, url=None):
    pg.goto(url or URL, wait_until='load')
    pg.wait_for_timeout(550)
    enter(pg)


def start_exam(pg, gi, rnd):
    enter(pg)
    tap(pg, '#ctaStart')
    tap(pg, '[data-eg="%d"]' % gi)
    tap(pg, '[data-er="%s"]' % rnd)
    tap(pg, '#exStartBtn')
    pg.wait_for_timeout(200)


def answer_ex(pg, km, qid, good=True):
    a = km[qid]['a'] if good else (km[qid]['a'] + 1) % km[qid]['len']
    tap(pg, '#exChoices .choice:nth-child(%d) .num' % (a + 1), 140)


def qa_fill(pg, margin):
    r = pg.evaluate("""margin=>{
      let k='qa28_ephemeral_capacity', s=localStorage;
      if(s.getItem(k)!==null) throw Error('key already present');
      let initial=Object.keys(s).reduce((n,key)=>n+key.length+s[key].length,0);
      let hi=5*1024*1024, n=hi-initial-k.length;
      let test=x=>{try{s.setItem(k,'x'.repeat(x));return true}catch(e){if(e.name!=='QuotaExceededError') throw e; return false}};
      if(!test(n)||test(n+1)){
        let lo=0;
        while(lo+1<hi){let mid=Math.floor((lo+hi)/2); if(test(mid))lo=mid; else hi=mid;}
        n=lo;
      }
      const limit=!test(n+1), ok=test(n-margin);
      return {initial,n,limit,margin,ok};
    }""", margin)
    return r


def qa_release(pg):
    pg.evaluate("localStorage.removeItem('qa28_ephemeral_capacity')")


def info(pg):
    d = store(pg); e = d.get('mid_kor_exam'); last = d.get('mid_kor_exam_last', {})
    x = {'in_progress': [e.get('startedAt'), e.get('round'), e['answers'][:5]] if e else None,
         'pending': bool(e.get('pendingSubmit')) if e else None,
         'journal': bool(e.get('journal')) if e else None,
         'last': [last.get(k) for k in ('key', 'label', 'correct', 'auto', 'gradedAt')],
         'ledger': len(d.get('mid_kor_exam_graded', {})),
         'exam_stats': (d.get('mid_kor_stats', {}) or {}).get('exam'),
         'wrong': len(d.get('mid_kor_wrong_list', [])),
         'notice': visible(pg, '#examNoticeView'),
         'score': pg.locator('#scoreNum').inner_text() if visible(pg, '#scoreNum') else None}
    x['counters'] = {k: v for k, v in d.items() if k in ['mid_kor_total_attempts', 'mid_kor_total_solved', 'mid_kor_streak', 'mid_kor_seen_base', 'mid_kor_total_correct']}
    x['seen'] = len(d.get('mid_kor_seen_ids', {}))
    return x


def score_tuple(x):
    c = x['counters']
    return [x['last'][2], x['ledger'], x['seen'], x['wrong'], c.get('mid_kor_total_attempts'), c.get('mid_kor_total_correct')]


# ================================================================ R28-01 · R28-03 · 데이터
def group_r2801_data(b, ctx0, pg0):
    CUR['group'] = 'R28-01/03'
    ctx, pg = fresh_ctx(b)
    goto_app(pg)
    km = keys_map(pg)
    # (1) 데이터: v15 발문에 회복 상황 명시, 단일 정답 ④, 해설이 ③·④ 뜻 차이를 설명
    v15 = km['v15']
    chk('R28-01 v15 prompt states recovery situation', ('회복' in v15['q']) and ('건강' in v15['q']) and ('병이 났다' not in v15['q']), v15['q'])
    chk('R28-01 v15 single answer is ④ 나았다', v15['a'] == 3 and v15['len'] == 4, (v15['a'], v15['len']))
    chk('R28-01 v15 why explains 났다 vs 나았다', ("'났다'" in v15['why'] or '났다' in v15['why']) and ('나았다' in v15['why']) and ('나다' in v15['why']) and ('낫다' in v15['why']), v15['why'][:160])
    chk('R28-01 v15 note clarifies 났다 is illness onset', ('병이 생겼다' in v15['note']) and ('회복' in v15['note']), v15['note'][:120])
    # 목록·객체 단일성 (단원·시험·복습이 같은 문항 객체를 쓴다)
    single = pg.evaluate("""() => {
      const occ = [];
      for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) if (q.id==='v15') occ.push(q);
      return { count: occ.length, q: occ[0] && occ[0].q, why: occ[0] && occ[0].why, a: occ[0] && occ[0].a };
    }""")
    chk('R28-01 v15 appears once in bank (single object for unit/exam/review)', single['count'] == 1 and '회복' in single['q'] and single['a'] == 3, single)
    # (2) 단원 UI: 어휘·한자성어 → 헷갈리는 어휘와 맞춤법 7번째(v15)
    tap(pg, '[data-arg="vocab"]'); pg.wait_for_timeout(350)
    # 전체 난이도
    if visible(pg, '[data-pv="all"]'):
        tap(pg, '[data-pv="all"]'); pg.wait_for_timeout(200)
    gi = pg.evaluate("""() => {
      const ar = AREAS.find(a=>a.id==='vocab');
      for (let i=0;i<ar.groups.length;i++){ const g=ar.groups[i]; if ((g.subject||'').indexOf('헷갈리는 어휘와 맞춤법') > -1) return i; }
      return -1;
    }""")
    chk('R28-01 vocab unit found', gi >= 0, gi)
    tap(pg, '#pickBody [data-gi="%d"]' % gi); pg.wait_for_timeout(350)
    # 7번째 문제까지 진행: 앞 6개 맞힘
    qids = list(km.keys())[:0]
    cur_ids = pg.evaluate("""(gi) => { const ar=AREAS.find(a=>a.id==='vocab'); return ar.groups[gi].questions.map(q=>q.id); }""", gi)
    chk('R28-01 unit has 7 questions ending v15', len(cur_ids) == 7 and cur_ids[-1] == 'v15', cur_ids)
    for i, qid in enumerate(cur_ids[:-1]):
        tap(pg, '#choices .choice:nth-child(%d) .num' % (km[qid]['a'] + 1), 160)
        tap(pg, '#nextBtn', 160)
    prompt_ui = pg.locator('#qText').inner_text()
    chk('R28-01 unit shows v15 prompt with recovery condition', '회복' in prompt_ui and '건강' in prompt_ui and ('아픈 몸' in prompt_ui), prompt_ui)
    shot(pg, 'r2801-v15-question')
    # ③ '병이 났다' → 회복 상황이므로 오답 처리 (명시된 발문 아래에서 모호하지 않음)
    tap(pg, '#choices .choice:nth-child(3) .num', 220)
    chk('R28-01 choosing ③ under recovery prompt is wrong', '오답' in pg.locator('#verdict').inner_text(), pg.locator('#verdict').inner_text())
    chk('R28-01 feedback explains ③ vs ④', '났다' in pg.locator('#fbWhy').inner_text() and '나았다' in pg.locator('#fbWhy').inner_text(), pg.locator('#fbWhy').inner_text()[:120])
    shot(pg, 'r2801-v15-wrong')
    tap(pg, '#nextBtn', 220)
    chk('R28-01 unit score 6/7 and v15 is the only wrong', pg.locator('#scoreNum').inner_text().strip() == '6' and store(pg).get('mid_kor_wrong_list') == ['v15'], (pg.locator('#scoreNum').inner_text(), store(pg).get('mid_kor_wrong_list')))
    # (3) 복습(오답 노트) UI: 같은 발문, ④로 정답
    tap(pg, '#homeBtn', 350)
    tap(pg, '[data-act="wrong"]', 350)
    note_prompt = pg.locator('#qText').inner_text()
    chk('R28-01 wrong-note review shows same recovery prompt', '회복' in note_prompt and '아픈 몸' in note_prompt, note_prompt)
    tap(pg, '#choices .choice:nth-child(4) .num', 220)
    chk('R28-01 ④ 나았다 is correct in review', '정답' in pg.locator('#verdict').inner_text(), pg.locator('#verdict').inner_text())
    tap(pg, '#nextBtn', 220)
    chk('R28-01 review 1/1 clears wrong note', pg.locator('#scoreNum').inner_text().strip() == '1' and len(store(pg).get('mid_kor_wrong_list', [])) == 0, (pg.locator('#scoreNum').inner_text(), store(pg).get('mid_kor_wrong_list')))
    shot(pg, 'r2801-v15-review-done')
    # (4) R28-03 g30 해설 조사 경계 + g09 같은 유형
    g30 = km['g30']; g09 = km['g09']
    chk('R28-03 g30 why no 날씨가이므로 and has clear boundary', ('날씨가이므로' not in g30['why']) and ('"날씨가"입니다' in re.sub(r'<[^>]+>', '', g30['why'])) and ('<span class="ul">날씨가</span>' in g30['why']), g30['why'])
    chk('R28-03 g09 why no 빨간은 and has clear boundary', ('빨간은' not in re.sub(r'<[^>]+>', '', g09['why'])) and ('"빨간"은' in re.sub(r'<[^>]+>', '', g09['why'])) and ('<span class="ul">빨간</span>' in g09['why']), g09['why'])
    # 단원 UI에서 g30 해설 직접 확인
    tap(pg, '#homeBtn', 350)
    tap(pg, '[data-arg="grammar"]'); pg.wait_for_timeout(350)
    if visible(pg, '[data-pv="all"]'):
        tap(pg, '[data-pv="all"]'); pg.wait_for_timeout(200)
    gi30 = pg.evaluate("""() => { const ar=AREAS.find(a=>a.id==='grammar'); for(let i=0;i<ar.groups.length;i++){ const g=ar.groups[i]; if(g.questions.some(q=>q.id==='g30')) return i; } return -1; }""")
    tap(pg, '#pickBody [data-gi="%d"]' % gi30); pg.wait_for_timeout(350)
    ids30 = pg.evaluate("""(gi)=>{ const ar=AREAS.find(a=>a.id==='grammar'); return ar.groups[gi].questions.map(q=>q.id); }""", gi30)
    target = ids30.index('g30')
    for i in range(target):
        qid = ids30[i]
        tap(pg, '#choices .choice:nth-child(%d) .num' % (km[qid]['a'] + 1), 130)
        tap(pg, '#nextBtn', 130)
    tap(pg, '#choices .choice:nth-child(%d) .num' % (km['g30']['a'] + 1), 220)
    why_ui = re.sub(r'\s+', ' ', pg.locator('#fbWhy').inner_text()).strip()
    chk('R28-03 g30 UI explanation shows clear quote boundary', why_ui == '이 문장에서 "좋다"의 주어는 "날씨가"입니다. 오늘은 서술어가 언제인지를 알려 주는 부사어다.', why_ui)
    chk('R28-03 g30 UI keeps .ul emphasis on 날씨가', pg.evaluate("(() => { var u=document.querySelector('#fbWhy .ul'); return !!u && u.textContent.trim()==='날씨가'; })()"))
    shot(pg, 'r2803-g30-explanation')
    chk('R28-01/03 no errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


# ================================================================ R28-02
def group_r2802(b, ctx0, pg0):
    CUR['group'] = 'R28-02'
    ctx, pg = fresh_ctx(b)
    goto_app(pg)
    km = keys_map(pg)

    def do_unit(area_id, group_name, wrong_id):
        if visible(pg, '#homeBtn'):
            tap(pg, '#homeBtn', 300)
        tap(pg, '[data-arg="%s"]' % area_id); pg.wait_for_timeout(300)
        if visible(pg, '[data-pv="all"]'):
            tap(pg, '[data-pv="all"]'); pg.wait_for_timeout(150)
        gi = pg.evaluate("""(a) => { const ar=AREAS.find(x=>x.id===a[0]); for(let i=0;i<ar.groups.length;i++){ if((ar.groups[i].subject||'')===a[1]) return i; } return -1; }""", [area_id, group_name])
        tap(pg, '#pickBody [data-gi="%d"]' % gi); pg.wait_for_timeout(300)
        ids = pg.evaluate("""(a)=>{ const ar=AREAS.find(x=>x.id===a[0]); const g=ar.groups[a[2]]; return g.questions.map(q=>q.id); }""", [area_id, group_name, gi])
        for qid in ids:
            good = qid != wrong_id
            a = km[qid]['a'] if good else (km[qid]['a'] + 1) % km[qid]['len']
            tap(pg, '#choices .choice:nth-child(%d) .num' % (a + 1), 130)
            tap(pg, '#nextBtn', 130)
        return ids

    # 1) 품사 g01만 틀림 → 4/5, wrong [g01]
    ids0 = do_unit('grammar', '품사', 'g01')
    chk('R28-02 setup 품사 has g01', 'g01' in ids0, ids0)
    chk('R28-02 unit1 result 4/5 wrong [g01]', pg.locator('#scoreNum').inner_text().strip() == '4' and store(pg).get('mid_kor_wrong_list') == ['g01'], (pg.locator('#scoreNum').inner_text(), store(pg).get('mid_kor_wrong_list')))
    # 2) 문장 성분 g06만 틀림 → 4/5, wrong [g01, g06]
    ids1 = do_unit('grammar', '문장 성분', 'g06')
    chk('R28-02 unit2 has g06', 'g06' in ids1, ids1)
    chk('R28-02 unit2 result 4/5 wrong [g01,g06]', pg.locator('#scoreNum').inner_text().strip() == '4' and store(pg).get('mid_kor_wrong_list') == ['g01', 'g06'], (pg.locator('#scoreNum').inner_text(), store(pg).get('mid_kor_wrong_list')))
    # 3) 결과 화면 '틀린 문제 다시' → 이번 단원 오답 g06만 다시 풀기(1/1)
    tap(pg, '#wrongBtn', 300)
    chk('R28-02 partial wrong review starts with 1 question (g06)', pg.locator('#qpos').inner_text().replace(' ', '') == '1/1' and pg.locator('#qText').inner_text().startswith('다음 문장에서 밑줄 친 부분의 문장 성분은?'), pg.locator('#qpos').inner_text())
    tap(pg, '#choices .choice:nth-child(%d) .num' % (km['g06']['a'] + 1), 200)
    tap(pg, '#nextBtn', 220)
    msg = pg.locator('#scoreMsg').inner_text()
    chk('R28-02 partial 1/1 does NOT claim wrong note fully emptied', ('완전히 비웠' not in msg) and ('1문항' in msg or '남아' in msg), msg)
    chk('R28-02 partial result still 1/1 but g01 remains in storage', pg.locator('#scoreNum').inner_text().strip() == '1' and store(pg).get('mid_kor_wrong_list') == ['g01'], (pg.locator('#scoreNum').inner_text(), store(pg).get('mid_kor_wrong_list')))
    shot(pg, 'r2802-partial-result')
    # 4) 홈으로 → 재접속에도 g01 남음
    tap(pg, '#homeBtn', 350)
    pg.reload(); pg.wait_for_timeout(600); enter(pg); pg.wait_for_timeout(250)
    chk('R28-02 after reload g01 still remains (wrong 1)', store(pg).get('mid_kor_wrong_list') == ['g01'] and pg.locator('#pillWrong').inner_text().strip().startswith('1'), (store(pg).get('mid_kor_wrong_list'), pg.locator('#pillWrong').inner_text()))
    shot(pg, 'r2802-partial-home')
    # 5) 이제 오답 노트 전체(1/1) 맞히면 '완전히 비웠습니다'
    tap(pg, '[data-act="wrong"]', 300)
    tap(pg, '#choices .choice:nth-child(%d) .num' % (km['g01']['a'] + 1), 200)
    tap(pg, '#nextBtn', 220)
    msg2 = pg.locator('#scoreMsg').inner_text()
    chk('R28-02 full clear (wrong 0) shows 완전히 비웠습니다', ('오답 노트를 완전히 비웠습니다' in msg2) and len(store(pg).get('mid_kor_wrong_list', [])) == 0, msg2)
    shot(pg, 'r2802-full-clear')
    chk('R28-02 no errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


# ================================================================ 할당량 테스트 (R28-05·06)
def prepare_three_answers(pg, km):
    # startone + 2 answers: ids[0] correct, ids[1] wrong, ids[2] correct
    tap(pg, '#ctaStart', 150)
    tap(pg, '#exStartBtn', 250)
    first = store(pg)['mid_kor_exam']
    ids = first['ids']
    answer_ex(pg, km, ids[0], True)
    tap(pg, '#exNext', 120)
    answer_ex(pg, km, ids[1], False)
    tap(pg, '#exNext', 120)
    answer_ex(pg, km, ids[2], True)
    pg.wait_for_timeout(120)
    return first


def do_reload(pg):
    pg.reload(timeout=30000)
    pg.wait_for_timeout(620)
    enter(pg)


def quota_case(b, mode, margin, two_tab=False):
    tag = '%s-%d%s' % (mode, margin, '-2tab' if two_tab else '')
    ctx, pg = fresh_ctx(b, clock=(mode == 'auto'))
    goto_app(pg)
    km = keys_map(pg)
    first = prepare_three_answers(pg, km)
    ids = first['ids']
    raw_before = store(pg)['mid_kor_exam']
    chk('quota %s setup 3 answers saved' % tag, raw_before['answers'][:3] == [km[ids[0]]['a'], (km[ids[1]]['a'] + 1) % km[ids[1]]['len'], km[ids[2]]['a']], raw_before['answers'][:3])
    pb = None
    if two_tab:
        pb = attach(ctx.new_page())
        pb.goto(URL, wait_until='load'); pb.wait_for_timeout(550); enter(pb)
        tap(pb, '#ctaStart', 180)
        chk('quota %s B sees resume 3/45' % tag, visible(pb, '#exResumeGo') and '3/45' in pb.locator('#exResumeMeta').inner_text(), pb.locator('#exResumeMeta').inner_text() if visible(pb, '#exResumeMeta') else '')
        tap(pb, '#exResumeGo', 300)
        chk('quota %s B on same Q4 (3 answered)' % tag, pb.locator('#exPos').inner_text().replace(' ', '') == '4/45', pb.locator('#exPos').inner_text())
    if mode == 'auto':
        tap(pg, '#exQuit', 450)
    else:
        tap(pg, '#exOmr', 160)
        tap(pg, '#omrSubmit', 200)
    fr = qa_fill(pg, margin)
    chk('quota %s storage filled to margin %d' % (tag, margin), fr['ok'] and fr['limit'], fr)
    if mode == 'auto':
        target = first['startedAt'] + 4801100
        gap = target - pg.evaluate('Date.now()')
        if gap > 0:
            pg.clock.fast_forward(gap)
        do_reload(pg)
    else:
        tap(pg, '#omrSubmit', 500)
    x1 = info(pg)
    if margin >= 6000:
        chk('quota %s control saves immediately (last 2, ledger 1, exam cleared)' % tag, x1['last'][2] == 2 and x1['ledger'] == 1 and x1['seen'] == 3 and x1['wrong'] == 1 and x1['in_progress'] is None, x1)
    elif mode == 'manual':
        chk('quota %s manual at limit shows score 2 with save-failure warning, in-progress kept pending' % tag,
            x1['score'] == '2' and ('저장 공간이 부족해' in pg.locator('#scoreMsg').inner_text()) and x1['pending'] is True and x1['ledger'] == 0 and x1['last'][2] is None and x1['in_progress'] is not None, x1)
        shot(pg, 'quota-%s-at-limit' % tag)
    else:
        chk('quota %s auto at limit writes nothing partial; answers stay intact' % tag,
            x1['ledger'] == 0 and x1['last'][2] is None and x1['seen'] == 0 and x1['in_progress'] is not None and x1['pending'] is False and x1['journal'] is False, x1)
        shot(pg, 'quota-%s-auto-home-limit' % tag)
    if mode == 'manual' and visible(pg, '#homeBtn'):
        tap(pg, '#homeBtn', 450)
        if two_tab and margin < 6000:
            pb.wait_for_timeout(350)
            chk('quota %s other tab is locked when pending submit appears' % tag, pb.locator('#exChoices').evaluate("e=>e.classList.contains('locked')") or visible(pb, '#exBanner'), visible(pb, '#exBanner'))
    qa_release(pg)
    do_reload(pg)
    x2 = info(pg)
    do_reload(pg)
    x3 = info(pg)
    want = [2, 1, 3, 1, 3, 2]
    chk('quota %s after release reload1 credited once, exam cleared' % tag, score_tuple(x2) == want and x2['in_progress'] is None, (score_tuple(x2), x2['pending'], x2['journal']))
    chk('quota %s after release reload2 still same (no double count)' % tag, score_tuple(x3) == want, score_tuple(x3))
    if mode != 'auto' and (not two_tab) and margin < 6000:
        chk('quota %s recovered manual notice offers saved result' % tag, x3['notice'] is True, x3['notice'])
    shot(pg, 'quota-%s-released' % tag)
    if pb is not None:
        pb.wait_for_timeout(300)
        pb.reload(); pb.wait_for_timeout(600); enter(pb)
        xb1 = info(pb)
        pb.reload(); pb.wait_for_timeout(600); enter(pb)
        xb2 = info(pb)
        chk('quota %s B tab reload x2 same counters (dup 0)' % tag, score_tuple(xb1) == want and score_tuple(xb2) == want, (score_tuple(xb1), score_tuple(xb2)))
        chk('quota %s B tab produced no extra ledger/last' % tag, len(store(pb).get('mid_kor_exam_graded', {})) == 1 and store(pb).get('mid_kor_exam') is None, store(pb).get('mid_kor_exam_graded'))
        chk('quota %s no errors in B' % tag, not pb._errs and not pb._cons, (pb._errs[:2], pb._cons[:2]))
        pb.close()
    chk('quota %s no errors' % tag, not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


def auto_twotab_case(b, margin):
    tag = 'auto-%d-2tab' % margin
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    pg = attach(ctx.new_page()); pg.clock.install()
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(550); enter(pg)
    km = keys_map(pg)
    first = prepare_three_answers(pg, km)
    tap(pg, '#exQuit', 400)
    pb = attach(ctx.new_page()); pb.clock.install()
    pb.goto(URL, wait_until='load'); pb.wait_for_timeout(550); enter(pb)
    tap(pb, '#ctaStart', 180); tap(pb, '#exResumeGo', 300)
    chk('quota %s B resumed same exam at Q4' % tag, pb.locator('#exPos').inner_text().replace(' ', '') == '4/45', pb.locator('#exPos').inner_text())
    fr = qa_fill(pg, margin)
    chk('quota %s storage filled to margin %d' % (tag, margin), fr['ok'] and fr['limit'], fr)
    target = first['startedAt'] + 4801100
    for p in (pg, pb):
        gap = target - p.evaluate('Date.now()')
        if gap > 0:
            p.clock.fast_forward(gap)
    # both tabs reload near-simultaneously after expiry; navigator.locks + ledger must grade once
    pg.reload(timeout=30000); pb.reload(timeout=30000)
    pg.wait_for_timeout(1100); enter(pg); enter(pb)
    xa = info(pg)
    xb = info(pb)
    if margin >= 6000:
        chk('quota %s after concurrent auto reload: graded once in shared storage' % tag, xa['ledger'] == 1 and xa['last'][2] == 2 and xa['in_progress'] is None, xa)
    else:
        chk('quota %s at capacity concurrent auto reload keeps answers, no partial grading' % tag, xa['ledger'] == 0 and xa['last'][2] is None and xa['in_progress'] is not None, xa)
    qa_release(pg)
    for p in (pg, pb):
        p.reload(timeout=30000); p.wait_for_timeout(550); enter(p)
        p.reload(timeout=30000); p.wait_for_timeout(450); enter(p)
    want = [2, 1, 3, 1, 3, 2]
    ya = info(pg); yb = info(pb)
    chk('quota %s two tabs reload x2 each: credited exactly once' % tag, score_tuple(ya) == want and score_tuple(yb) == want, (score_tuple(ya), score_tuple(yb)))
    shot(pg, 'quota-%s-released' % tag)
    chk('quota %s no errors A/B' % tag, not pg._errs and not pg._cons and not pb._errs and not pb._cons, (pg._errs[:2], pb._errs[:2], pg._cons[:2], pb._cons[:2]))
    ctx.close()


def group_quota(b, ctx0, pg0):
    CUR['group'] = 'R28-05/06'
    for mode in ('manual', 'auto'):
        for margin in (0, 95, 6000):
            quota_case(b, mode, margin, two_tab=False)
    for margin in (0, 95, 6000):
        quota_case(b, 'manual', margin, two_tab=True)
    for margin in (0, 95, 6000):
        auto_twotab_case(b, margin)


# ================================================================ 부분 저장 실패 복구
def group_partial(b, ctx0, pg0):
    CUR['group'] = 'R28-06-partial'
    init = """
      (function(){
        try {
          if (sessionStorage.getItem('qa_partial_patched')) return;
          var orig = Storage.prototype.setItem;
          var thrown = false;
          Storage.prototype.setItem = function(k, v){
            if (!thrown && k === 'mid_kor_exam_graded') {
              thrown = true;
              sessionStorage.setItem('qa_partial_patched', '1');
              throw new DOMException('quota test', 'QuotaExceededError');
            }
            return orig.call(this, k, v);
          };
        } catch(e) {}
      })();
    """
    ctx, pg = fresh_ctx(b, clock=True, init_script=init)
    goto_app(pg)
    km = keys_map(pg)
    first = prepare_three_answers(pg, km)
    tap(pg, '#exQuit', 400)
    target = first['startedAt'] + 4801100
    gap = target - pg.evaluate('Date.now()')
    if gap > 0:
        pg.clock.fast_forward(gap)
    do_reload(pg)
    pg.wait_for_timeout(350)
    x1 = info(pg)
    chk('partial: failure mid-commit leaves journal + progress written, ledger/result missing', x1['journal'] is True and x1['pending'] is True and x1['ledger'] == 0 and x1['last'][2] is None and x1['seen'] == 3, x1)
    chk('partial: saved exam not deleted after partial save', x1['in_progress'] is not None)
    shot(pg, 'partial-journal-state')
    do_reload(pg)
    x2 = info(pg)
    want = [2, 1, 3, 1, 3, 2]
    chk('partial: next reload recovers absolute target without double count', score_tuple(x2) == want and x2['in_progress'] is None, score_tuple(x2))
    do_reload(pg)
    x3 = info(pg)
    chk('partial: reload again still same once', score_tuple(x3) == want, score_tuple(x3))
    chk('partial: no errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


# ================================================================ R28-04 SW 503 업데이트
class _VersionHandler(http.server.BaseHTTPRequestHandler):
    mode = 'old'
    fail_index = 0
    log_lines = []

    def log_message(self, *a):
        pass

    def _file(self, path):
        base = BACKUP if (self.mode == 'old' and path in ('/happystudy/middle-korean/index.html', '/happystudy/middle-korean/sw.js')) else Path('/workspace/work/happystudy/middle-korean')
        rel = path[len('/happystudy/middle-korean/'):]
        if rel == '':
            rel = 'index.html'
        fp = Path(base) / rel
        return fp

    def do_GET(self):
        path = self.path.split('?')[0]
        if not path.startswith('/happystudy/middle-korean/'):
            self.send_response(404); self.end_headers(); return
        norm = '/happystudy/middle-korean/' + path[len('/happystudy/middle-korean/'):].lstrip('/')
        if self.mode == 'new' and norm == '/happystudy/middle-korean/index.html' and _VersionHandler.fail_index > 0:
            _VersionHandler.fail_index -= 1
            _VersionHandler.log_lines.append('503 index.html')
            self.send_response(503)
            self.send_header('Content-Type', 'text/plain; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(b'temporary 503')
            return
        fp = self._file(norm)
        if not fp.exists():
            # favicon etc
            self.send_response(404); self.end_headers(); return
        data = fp.read_bytes()
        ctype = 'application/octet-stream'
        if fp.suffix == '.html': ctype = 'text/html; charset=utf-8'
        elif fp.suffix == '.js': ctype = 'application/javascript; charset=utf-8'
        elif fp.suffix == '.webmanifest': ctype = 'application/manifest+json; charset=utf-8'
        elif fp.suffix == '.webp': ctype = 'image/webp'
        elif fp.suffix == '.png': ctype = 'image/png'
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(data)


def group_r2804(b, ctx0, pg0):
    CUR['group'] = 'R28-04'
    _VersionHandler.mode = 'old'; _VersionHandler.fail_index = 0; _VersionHandler.log_lines = []
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8896), _VersionHandler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.3)
    u = 'http://127.0.0.1:8896/happystudy/middle-korean/'
    ctx, pg = fresh_ctx(b)
    pg.goto(u, wait_until='load'); pg.wait_for_timeout(700); enter(pg)
    # old sw ready & controlling
    pg.evaluate("navigator.serviceWorker.ready.then(()=>true)")
    pg.wait_for_timeout(900)
    if not pg.evaluate("!!navigator.serviceWorker.controller"):
        pg.reload(); pg.wait_for_timeout(800); enter(pg)
    keys0 = pg.evaluate("caches.keys()")
    chk('R28-04 setup: v31 SW controls & v31 cache has index', 'middle-korean-v32' in keys0 and 'middle-korean-v33' not in keys0, keys0)
    km = keys_map(pg)
    first = prepare_three_answers(pg, km)
    raw_before = store(pg)['mid_kor_exam']
    tap(pg, '#exQuit', 350)
    chk('R28-04 setup: 3 answers saved before update', store(pg)['mid_kor_exam']['answers'][:3] == raw_before['answers'][:3])
    # switch server to v32 with two 503s for index.html (install + activate)
    _VersionHandler.mode = 'new'
    _VersionHandler.fail_index = 2
    pg.evaluate("window.__swChanged=false; navigator.serviceWorker.addEventListener('controllerchange', ()=>{ window.__swChanged=true; });")
    pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update())")
    deadline = time.time() + 15
    while time.time() < deadline:
        keys = pg.evaluate("caches.keys()")
        if 'middle-korean-v33' in keys and _VersionHandler.fail_index == 0 and pg.evaluate("window.__swChanged===true"):
            break
        pg.wait_for_timeout(250)
    pg.wait_for_timeout(500)
    chk('R28-04 both index.html fetches got 503 during install+activate', _VersionHandler.fail_index == 0 and _VersionHandler.log_lines.count('503 index.html') == 2, (_VersionHandler.fail_index, _VersionHandler.log_lines))
    keys1 = pg.evaluate("caches.keys()")
    chk('R28-04 v32 cache exists without index.html but old v31 cache is NOT deleted', 'middle-korean-v33' in keys1 and 'middle-korean-v32' in keys1, keys1)
    cached30 = pg.evaluate("caches.open('middle-korean-v33').then(c=>c.keys()).then(ks=>ks.map(k=>k.url))")
    chk('R28-04 v32 cache missing index.html (503) has other files', not any(x.endswith('/index.html') for x in cached30) and len(cached30) >= 1, cached30)
    shot(pg, 'r2804-after-failed-update')
    # offline reload with no online revisit -> must open from old cache or root(BASE) HTML
    ctx.set_offline(True)
    resp = pg.reload(timeout=30000); pg.wait_for_timeout(750); enter(pg)
    title_ok = pg.evaluate("document.title.indexOf('중학 국어') > -1 && !!document.getElementById('tsStart')")
    chk('R28-04 offline reload opens immediately via fallback (previous cache / root HTML)', resp.status == 200 and title_ok, (resp.status, resp.from_service_worker, pg.title()))
    chk('R28-04 saved exam answers & start kept through failed update', (store(pg).get('mid_kor_exam') or {}).get('answers', [])[:3] == raw_before['answers'][:3] and (store(pg).get('mid_kor_exam') or {}).get('startedAt') == first['startedAt'], store(pg).get('mid_kor_exam'))
    tap(pg, '#ctaStart', 200)
    chk('R28-04 resume panel still shows 3/45', visible(pg, '#exResumeGo') and '3/45' in pg.locator('#exResumeMeta').inner_text(), pg.locator('#exResumeMeta').inner_text() if visible(pg, '#exResumeMeta') else '')
    tap(pg, '#exResumeGo', 300)
    chk('R28-04 resumed at Q4 with timer running', pg.locator('#exPos').inner_text().replace(' ', '') == '4/45' and pg.locator('#exTimer').inner_text().strip() != '00:00', (pg.locator('#exPos').inner_text(), pg.locator('#exTimer').inner_text()))
    shot(pg, 'r2804-offline-opened')
    ctx.set_offline(False)
    # online revisit heals: index stored in v32, old v31 cache cleaned
    pg.reload(timeout=30000); pg.wait_for_timeout(900); enter(pg)
    keys2 = pg.evaluate("caches.keys()")
    cached2 = pg.evaluate("caches.open('middle-korean-v33').then(c=>c.keys()).then(ks=>ks.map(k=>k.url))")
    chk('R28-04 online revisit stores index.html in v32 and cleans old v31 cache', 'middle-korean-v33' in keys2 and 'middle-korean-v32' not in keys2 and any(x.endswith('/index.html') for x in cached2), (keys2, cached2))
    ctx.set_offline(True)
    resp2 = pg.reload(timeout=30000); pg.wait_for_timeout(700); enter(pg)
    chk('R28-04 offline reload works after recovery', resp2.status == 200 and pg.evaluate("document.title.indexOf('중학 국어') > -1 && !!document.getElementById('tsStart')"), (resp2.status, pg.title()))
    ctx.set_offline(False)
    chk('R28-04 no errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()
    srv.shutdown(); srv.server_close()


# ================================================================ 가로 568×320
def group_landscape(b, ctx0, pg0):
    CUR['group'] = 'landscape'
    ctx, pg = fresh_ctx(b, width=568, height=320, mobile=True)
    goto_app(pg)
    start_exam(pg, 3, '11월')
    for i in range(45):
        if visible(pg, '#exPassage') and pg.locator('#exPBody').inner_text().strip():
            break
        tap(pg, '#exNext', 30)
    chk('landscape 568x320 reached passage question', visible(pg, '#exPassage') and pg.locator('#exPBody').inner_text().strip() != '', pg.locator('#exPos').inner_text())
    geo = pg.evaluate("""() => {
      const pb=document.querySelector('#exPBody'); const foot=document.querySelector('#exam .efoot');
      const p=pb.querySelector('p')||pb; const r=document.createRange(); r.selectNodeContents(p);
      const rects=Array.from(r.getClientRects()).filter(x=>x.width>0 && x.height>0);
      const fr=foot.getBoundingClientRect(), pbr=pb.getBoundingClientRect(), pass=document.querySelector('#exPassage').getBoundingClientRect();
      return {vh:innerHeight, scrollY:scrollY, sw:document.documentElement.scrollWidth, iw:innerWidth,
        passageTop:pass.top, pbodyTop:pbr.top, firstLineTop:rects[0]&&rects[0].top, firstLineBottom:rects[0]&&rects[0].bottom,
        footTop:fr.top, firstLineVisible: !!(rects[0] && rects[0].top >= 0 && rects[0].bottom <= fr.top + 1 && rects[0].bottom <= innerHeight)};
    }""")
    chk('landscape 568x320 first line of passage visible without scroll above footer', geo['scrollY'] == 0 and geo['firstLineVisible'] and geo['firstLineBottom'] <= geo['footTop'] - 2 and geo['pbodyTop'] < geo['footTop'], geo)
    chk('landscape 568x320 no horizontal overflow', geo['sw'] <= geo['iw'], (geo['sw'], geo['iw']))
    shot(pg, 'landscape-568x320-v32')
    chk('landscape no errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


GROUPS = [('r2801', group_r2801_data), ('r2802', group_r2802), ('quota', group_quota),
          ('partial', group_partial), ('r2804', group_r2804), ('landscape', group_landscape)]


def main():
    want = sys.argv[1:] or [g[0] for g in GROUPS]
    global RESULTS
    start_local_server()
    with sync_playwright() as pw:
        b, ctx0, pg0 = launch(pw)
        for gname, fn in GROUPS:
            if gname not in want:
                continue
            CUR['group'] = gname
            try:
                fn(b, ctx0, pg0)
            except Exception as e:
                print('GROUP %s crashed: %s' % (gname, str(e)[:300]), flush=True)
                traceback.print_exc()
                chk(gname + ' completed', False, str(e)[:200])
        b.close()
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v33new.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)


if __name__ == '__main__':
    main()
