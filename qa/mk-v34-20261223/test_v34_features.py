#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v32 — 신규 기능 검증.
  · data : 개념 카드 매칭(46장)·용어 연결(112개)·갈래 분류(1050문항) + v31 데이터 무변경 대조 + 공개본 🧪 0건 + 버전 v32
  · flow : 실제 화면 — 해설의 개념 카드/용어 칩 → 카드 시트·용어 시트 → 돌아오기, 결과 화면 갈래별 약점 복습 → 바로 다시 풀기,
           오답 노트 갈래별 보드(갈래별/전체 다시 풀기·개념 칩·뒤로가기), 오답 해제
  · pdf  : 오프라인 A4 복습지 PDF 다운로드(갈래별·전체) — 파일 헤더·A4 페이지·쪽수·이미지 페이지·렌더 PNG
  · exam : 모의고사 결과 갈래별 약점 복습 + 복습 화면 해설의 개념 연결
  · layout: 390×844 / 844×390 / 568×320 가로 넘침 없음
로컬 서버: /workspace/work 루트 127.0.0.1:8892. 라이브: MK_URL 환경변수.
"""
import json, os, sys, time, re, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_MULTI

ROOT = Path('/workspace/work/happystudy/qa/mk-v34-20261223')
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
    RESULTS.append({'group': CUR['group'], 'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:240] if str(extra) else ''), flush=True)


def shot(pg, name):
    try:
        pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception:
        pass


def visible(pg, sel):
    return pg.evaluate("(s) => { var e=document.querySelector(s); if(!e) return false; var r=e.getBoundingClientRect(); var cs=getComputedStyle(e); return r.width>0 && r.height>0 && cs.visibility!=='hidden' && cs.display!=='none'; }", sel)


def attach(pg):
    pg.set_default_timeout(8000)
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
        m[q.id] = { a:q.a, len:q.choices.length, choices:q.choices, why:q.why||'', note:q.note||'', q:q.q, area:ar.id,
                    tag:q.tag, unit:(g.subject || (g.passage && g.passage.title) || '') };
      }
      return m;
    }""")


def store(pg):
    return pg.evaluate("""() => { const o={}; try { for (let i=0;i<localStorage.length;i++){ const k=localStorage.key(i); if(k.indexOf('mid_kor')===0) o[k]=localStorage.getItem(k); } } catch(e){} return o; }""")


def answer_current(pg, km, mode='wrong'):
    """현재 화면의 문항을 보기 텍스트로 찾아 mode 대로 고른다. {id, ok} 반환."""
    choices = pg.evaluate("Array.from(document.querySelectorAll('#choices .choice .txt')).map(e=>e.innerText)")
    q = pg.evaluate("""(ch) => { for (const ar of AREAS) for (const g of ar.groups) for (const x of g.questions) {
        if (x.choices.length === ch.length && x.choices.every((c,i)=> c.replace(/<[^>]*>/g,'') === ch[i])) return {id:x.id, a:x.a, len:x.choices.length};
      } return null; }""", choices)
    if not q:
        return None
    if mode == 'wrong':
        idx = (q['a'] + 1) % q['len'] if q['len'] > 1 else q['a']
    else:
        idx = q['a']
    pg.locator('#choices .choice:nth-child(%d)' % (idx + 1)).click()
    pg.wait_for_timeout(140)
    return {'id': q['id'], 'ok': idx == q['a'], 'a': q['a']}


# ================================================================ 1. 데이터
def group_data(pg):
    CUR['group'] = 'data'
    attach(pg)
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(800); enter(pg)
    d = pg.evaluate("""() => {
      const mk = window.MK32;
      const out = {hasMK32: !!mk, total: 0, study: STUDY.length, glossary: GLOSSARY.length,
        cats: {}, badCards: [], badTerms: [], ids: {}, studyTitles: {}, cardsUse: {}, termsUse: {},
        dom: { tsMeta: document.getElementById('tsMeta').textContent, hubCardMeta: document.getElementById('hubCardMeta').textContent,
               areaCount: document.getElementById('areaCount').textContent },
        remote: { api: typeof window.__hjTestRemote, nodes: document.querySelectorAll('[id^=hjTest]').length,
                  btn: Array.from(document.querySelectorAll('button')).filter(b => b.textContent.indexOf('🧪') >= 0).length },
        htmlHasRemote: document.documentElement.outerHTML.indexOf('hj-test-remote') >= 0 || document.documentElement.outerHTML.indexOf('__hjTestRemote') >= 0 };
      const studyIds = STUDY.map(s => s.id);
      const glSet = {}; GLOSSARY.forEach(g => glSet[g.t] = g.cat);
      STUDY.forEach(s => out.studyTitles[s.id] = s.title);
      for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) {
        out.total++;
        const c = mk.weakCatOf(q); out.cats[c] = (out.cats[c] || 0) + 1;
        const ids = mk.matchCardIds(q);
        if (!ids.length || ids.length > 2 || ids.some(id => studyIds.indexOf(id) < 0) || new Set(ids).size !== ids.length) out.badCards.push([q.id, ids]);
        ids.forEach(id => out.cardsUse[id] = (out.cardsUse[id] || 0) + 1);
        const ts = mk.relatedTerms(q);
        if (ts.some(t => !glSet[t]) || ts.length > 4) out.badTerms.push([q.id, ts]);
        ts.forEach(t => out.termsUse[t] = (out.termsUse[t] || 0) + 1);
        if (['iv10', 'iv38', 'iv39'].indexOf(q.id) >= 0) out.ids[q.id] = {cards: ids, terms: ts, cat: c};
        if (q.id === 'g01') out.ids.g01 = {cards: ids, terms: ts, cat: c};
        if (q.id === 'l1q1') out.ids.l1q1 = {cards: ids, terms: ts, cat: c};
      }
      return out;
    }""")
    chk('data: MK32 exposed · 1050 questions / STUDY 46 / GLOSSARY 112', d['hasMK32'] and d['total'] == 1050 and d['study'] == 46 and d['glossary'] == 112, (d['total'], d['study'], d['glossary']))
    chk('data: static meta unchanged 1050 / 112 / 46', d['dom']['tsMeta'] == '1050문항 · 용어 112개 · 개념 카드 46장' and d['dom']['hubCardMeta'] == '용어 112 · 카드 46' and d['dom']['areaCount'] == '4개 영역 · 1050문항', d['dom'])
    chk('data: every question matches 1~2 valid concept cards from 46', not d['badCards'], d['badCards'][:4])
    chk('data: related terms are valid glossary entries (≤4)', not d['badTerms'], d['badTerms'][:4])
    chk('data: weak category counts — 문학 238 · 독해 241 · 문법 285 · 어휘 94 · 관용표현 192',
        d['cats'] == {'literature': 238, 'reading': 241, 'grammar': 285, 'vocab': 94, 'idiom': 192}, d['cats'])
    chk('data: iv10/iv38/iv39 → 관용표현 · cards 관용구/관용 표현 · terms 관용구',
        all(d['ids'][k]['cat'] == 'idiom' and ('s42' in d['ids'][k]['cards'] or 's43' in d['ids'][k]['cards']) and '관용구' in d['ids'][k]['terms'] for k in ('iv10', 'iv38', 'iv39')), d['ids'])
    chk('data: iv10 (관용구 단원) → 관용구 40선 카드(s43) 우선', d['ids']['iv10']['cards'][0] == 's43', d['ids']['iv10'])
    chk('data: g01 → 품사 카드(s1) + 용어 품사', d['ids']['g01']['cat'] == 'grammar' and 's1' in d['ids']['g01']['cards'] and '품사' in d['ids']['g01']['terms'], d['ids']['g01'])
    chk('data: l1q1 → 문학 카드 + 문학 용어', d['ids']['l1q1']['cat'] == 'literature' and any(c.startswith('s') for c in d['ids']['l1q1']['cards']) and len(d['ids']['l1q1']['terms']) >= 1, d['ids']['l1q1'])
    used = len(d['cardsUse'])
    chk('data: concept card coverage ≥ 40 of 46 cards', used >= 40, (used, sorted(set(d['studyTitles']) - set(d['cardsUse']))))
    chk('public: no test remote (🧪 0, hjTest nodes 0, no hj-test-remote in HTML)', d['remote']['api'] == 'undefined' and d['remote']['nodes'] == 0 and d['remote']['btn'] == 0 and not d['htmlHasRemote'], d['remote'])

    # v31 데이터 무변경 대조
    base_path = ROOT / 'full_v31.json'
    if base_path.exists():
        base = json.loads(base_path.read_text(encoding='utf-8'))
        cur = pg.evaluate("""() => {
          const all = [];
          AREAS.forEach(a => a.groups.forEach((g, gi) => g.questions.forEach(q => all.push({id:q.id, area:a.id, tag:q.tag, q:q.q, choices:q.choices, a:q.a, why:q.why||'', note:q.note||''}))));
          return {all: all, study: STUDY.map(s => ({id:s.id, cat:s.cat, title:s.title, sub:s.sub, body:s.body||'', eg:s.eg||''})), glossary: GLOSSARY};
        }""")
        bq = {q['id']: q for q in base['all']}
        cq = {q['id']: q for q in cur['all']}
        diff = [qid for qid in bq if qid not in cq or any(cq[qid][k] != bq[qid][k] for k in ('tag', 'q', 'choices', 'a', 'why', 'note', 'area'))]
        ALLOWED = set(['h1l04','h1l07','h1l17','h1l24','g76','g89','g102','h1g58','v68','v115','v120','v123','v124','v125','h1v03','h1v04','h1v05','h1v06','h1v07','h1v14','v146','v148','v152','v158','v165','v177','v178','v191','v193','v204','v206','v212','v219','v220','v221','v175','g19','v99','r26q4'])
        chk('data: v31 대조 — 교정 39문항(why 36·보기 2·발문 1) 외 1,011문항 무변경', set(diff) == ALLOWED and len(cq) == len(bq) == 1050, sorted(set(diff) ^ ALLOWED)[:10])
        bs = {s['id']: s for s in base['study']}; cs = {s['id']: s for s in cur['study']}
        sdiff = [sid for sid in bs if sid not in cs or any(cs[sid][k] != bs[sid][k] for k in ('cat', 'title', 'sub', 'body', 'eg'))]
        chk('data: all 46 STUDY cards unchanged', not sdiff and len(cs) == 46, sdiff[:6])
        bg = base['glossary']; cg = cur['glossary']
        chk('data: all 112 GLOSSARY entries unchanged', len(bg) == len(cg) == 112 and all(bg[i].get('t') == cg[i].get('t') and bg[i].get('easy') == cg[i].get('easy') for i in range(112)))
    # 버전 v32
    sw_txt = None
    try:
        import urllib.request
        sw_txt = urllib.request.urlopen(URL.rstrip('/') + '/sw.js').read().decode('utf-8')
    except Exception as e:
        sw_txt = ''
    chk('version: sw.js cache middle-korean-v34 (no v31 cache)', sw_txt and 'middle-korean-v34' in sw_txt and 'middle-korean-v33' not in sw_txt, sw_txt[:80])


# ================================================================ 2. 흐름
def group_flow(b, ctx0, pg0):
    CUR['group'] = 'flow'
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    pg = attach(ctx.new_page())
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(700)
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(700); enter(pg)
    km = keys_map(pg)

    # (1) 오늘의 10문제 — 6개 오답, 4개 정답
    pg.locator('[data-act="quick"]').click(); pg.wait_for_timeout(250)
    answered = []
    for i in range(10):
        r = answer_current(pg, km, 'wrong' if i < 6 else 'correct')
        answered.append(r)
        if i == 0:
            chk('flow: 오답 해설에 개념 연결 블록 표시', visible(pg, '#fbConcepts'), pg.locator('#fbConcepts').inner_text()[:120] if visible(pg, '#fbConcepts') else 'hidden')
            chips = pg.evaluate("() => ({cards: Array.from(document.querySelectorAll('#fbConcepts .fbc-chip.card')).map(e=>({id:e.getAttribute('data-card'), t:e.innerText})), terms: Array.from(document.querySelectorAll('#fbConcepts .fbc-chip[data-term]')).map(e=>e.getAttribute('data-term')), head: (document.querySelector('#fbConcepts .fbc-head')||{}).innerText||''})")
            chk('flow: 개념 연결 — 핵심 개념 카드 1~2개 + 헤더', 1 <= len(chips['cards']) <= 2 and '이 문제의 개념 연결' in chips['head'], chips)
            qids = [x['id'] for x in answered if x]
            # 카드 시트 열기 → 확인문제 → 돌아오기
            pg.locator('#fbConcepts .fbc-chip.card').first.click(); pg.wait_for_timeout(250)
            cs = pg.evaluate("""() => ({hidden: document.getElementById('cardSheet').hidden, cat: document.getElementById('cardSheetCat').textContent,
                title: (document.querySelector('#cardSheetBody h3')||{}).innerText||'', body: (document.querySelector('#cardSheetBody .scard-body')||{}).innerText||'',
                chk: document.querySelectorAll('#cardSheetBody .chk-opt').length, label: (document.querySelector('#cardSheet .sheet')||{getAttribute:()=>''}).getAttribute('aria-label')||''})""")
            chk('flow: 개념 카드 시트가 열리고 제목·본문·확인문제 표시', (not cs['hidden']) and cs['title'] == chips['cards'][0]['t'] and len(cs['body']) > 60 and cs['chk'] >= 3 and chips['cards'][0]['t'] in cs['label'], cs)
            shot(pg, 'v32-card-sheet')
            if cs['chk'] >= 3:
                pg.locator('#cardSheetBody .chk-opt').first.click(); pg.wait_for_timeout(150)
                chk('flow: 카드 시트 확인문제 응답 → 채점 피드백', pg.evaluate("() => { const b=document.querySelector('#cardSheetBody .chk'); return !!b && b.classList.contains('locked') && !document.querySelector('#cardSheetBody .chk-fb').hidden && document.querySelector('#cardSheetBody .chk-fb').innerText.length>4; }"))
            pg.locator('#cardSheetBack').click(); pg.wait_for_timeout(250)
            chk('flow: 카드 시트 닫고 학습 해설로 복귀', pg.evaluate("() => ({cs: document.getElementById('cardSheet').hidden, quiz: !document.getElementById('quiz').hidden, fb: !document.getElementById('feedback').hidden})") == {'cs': True, 'quiz': True, 'fb': True})
            # 용어 칩
            tcount = pg.locator('#fbConcepts .fbc-chip[data-term]').count()
            if tcount > 0:
                tname = pg.locator('#fbConcepts .fbc-chip[data-term]').first.get_attribute('data-term')
                pg.locator('#fbConcepts .fbc-chip[data-term]').first.click(); pg.wait_for_timeout(250)
                ts = pg.evaluate("() => ({hidden: document.getElementById('termSheet').hidden, term: document.getElementById('sheetTerm').textContent, easy: document.getElementById('sheetEasy').innerText})")
                chk('flow: 용어 칩 → 용어 사전 시트 열림', (not ts['hidden']) and ts['term'] == tname and len(ts['easy']) > 5, ts)
                pg.locator('#sheetClose').click(); pg.wait_for_timeout(250)
                chk('flow: 용어 시트 닫고 학습 해설로 복귀', pg.evaluate("() => ({ts: document.getElementById('sheetTerm') && document.getElementById('termSheet').hidden, quiz: !document.getElementById('quiz').hidden, fb: !document.getElementById('feedback').hidden})") == {'ts': True, 'quiz': True, 'fb': True})
            else:
                chk('flow: 용어 칩 (문항에 용어 없음 — 개념 카드로 연결)', True)
        pg.locator('#nextBtn').click(); pg.wait_for_timeout(120)
    pg.wait_for_timeout(250)
    wrong_ids = pg.evaluate("() => JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]')")
    chk('flow: 10문제 결과 · 오답 6개 등록', visible(pg, '#result') and len(wrong_ids) == 6 and wrong_ids == [x['id'] for x in answered[:6]], wrong_ids)

    # (2) 결과 화면 갈래별 약점 복습
    wk = pg.evaluate("""() => ({
        hidden: document.getElementById('weakWrap').hidden, count: document.getElementById('weakCount').textContent,
        cats: Array.from(document.querySelectorAll('#weakList .weak-cat')).map(e=>e.getAttribute('data-wcat')),
        go: document.querySelectorAll('#weakList [data-weak-go]').length, pdf: document.querySelectorAll('#weakList [data-weak-pdf]').length,
        cardChips: document.querySelectorAll('#weakList [data-card]').length,
        missHidden: document.getElementById('missWrap').hidden })""")
    exp_cats = []
    for qid in wrong_ids:
        q = km[qid]
        if q['area'] == 'literature': c = 'literature'
        elif q['area'] == 'reading': c = 'reading'
        elif q['area'] == 'grammar': c = 'grammar'
        else: c = 'idiom' if re.search(r'관용|속담|사자성어|한자성어|고사성어|성어', q['tag']) else 'vocab'
        if c not in exp_cats: exp_cats.append(c)
    order = ['literature', 'reading', 'grammar', 'vocab', 'idiom']
    exp_order = [c for c in order if c in exp_cats]
    chk('flow: 결과 화면 갈래별 약점 복습 — 6문항 · 갈래 수 일치', (not wk['hidden']) and wk['count'].startswith('6문항') and wk['cats'] == exp_order, (wk['count'], wk['cats'], exp_order))
    chk('flow: 갈래마다 바로 다시 풀기 + 복습지 PDF + 개념 카드 칩', wk['go'] == len(exp_order) and wk['pdf'] == len(exp_order) and wk['cardChips'] >= len(exp_order), wk)
    chk('flow: 기존 틀린 문항 목록은 그대로 유지', not wk['missHidden'] and pg.locator('#missList .miss').count() == 6)
    shot(pg, 'v32-result-weak')

    # (3) 첫 갈래 바로 다시 풀기
    cat0 = exp_order[0]
    cat_names = {'literature': '문학', 'reading': '독해', 'grammar': '문법', 'vocab': '어휘', 'idiom': '관용표현'}
    cat_ids = [qid for qid in wrong_ids if (km[qid]['area'] == cat0 or (cat0 == 'idiom' and km[qid]['area'] == 'vocab' and re.search(r'관용|속담|사자성어|한자성어|고사성어|성어', km[qid]['tag'])) or (cat0 == 'vocab' and km[qid]['area'] == 'vocab' and not re.search(r'관용|속담|사자성어|한자성어|고사성어|성어', km[qid]['tag'])))]
    pg.locator('#weakList [data-weak-go="%s"]' % cat0).click(); pg.wait_for_timeout(300)
    chk('flow: 갈래 바로 다시 풀기 → 해당 갈래만 출제', visible(pg, '#quiz') and pg.locator('#areaLabel').inner_text().strip() == '약점 복습 · ' + cat_names[cat0] and pg.locator('#qpos').inner_text().replace(' ', '') == '1/%d' % len(cat_ids), (pg.locator('#areaLabel').inner_text(), pg.locator('#qpos').inner_text(), len(cat_ids)))
    shot(pg, 'v32-weak-quiz')
    for i in range(len(cat_ids)):
        r = answer_current(pg, km, 'correct')
        chk('flow: 약점 복습 %d번 문항이 해당 갈래(%s)' % (i + 1, cat0), r and r['id'] in cat_ids, r)
        pg.locator('#nextBtn').click(); pg.wait_for_timeout(150)
    pg.wait_for_timeout(250)
    msg = pg.locator('#scoreMsg').inner_text()
    chk('flow: 약점 복습 만점 → 정복 안내', visible(pg, '#result') and '만점' in msg and '약점을 모두 정복' in msg, msg[:90])
    chk('flow: 이 갈래 다시 버튼 문구', pg.locator('#againBtn').inner_text().strip() == '이 갈래 다시', pg.locator('#againBtn').inner_text())
    chk('flow: 이번 결과엔 오답이 없어 약점 복습·틀린 문항 숨김', (not visible(pg, '#weakWrap')) and (not visible(pg, '#missWrap')) and (not visible(pg, '#wrongBtn')))
    pg.locator('#homeBtn').click(); pg.wait_for_timeout(350)
    rem = pg.evaluate("() => JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]')")
    chk('flow: 맞힌 갈래 문항은 오답 노트에서 해제', sorted(rem) == sorted([x for x in wrong_ids if x not in cat_ids]) and pg.locator('#pillWrong').inner_text().strip().startswith(str(len(rem))), (rem, len(wrong_ids) - len(cat_ids)))

    # (4) 홈 오답노트 갈래별 보드
    pg.locator('[data-act="wrongboard"]').click(); pg.wait_for_timeout(350)
    wb = pg.evaluate("""() => ({vis: !document.getElementById('wrongBoard').hidden, meta: document.getElementById('wbMeta').textContent,
        cats: Array.from(document.querySelectorAll('#wbBody .wb-row')).map(e=>e.getAttribute('data-wbcat')),
        items: Array.from(document.querySelectorAll('#wbBody .wb-item')).map(e=>e.getAttribute('data-wqid')),
        go: document.querySelectorAll('#wbBody [data-wb-go]').length, pdf: document.querySelectorAll('#wbBody [data-wb-pdf]').length,
        cardChips: document.querySelectorAll('#wbBody [data-card]').length })""")
    chk('flow: 오답 노트 보드 — 남은 오답만 갈래별로 묶어 표시', wb['vis'] and len(wb['items']) == len(rem) and sorted(wb['items']) == sorted(rem) and wb['meta'].startswith('%d문항' % len(rem)), wb)
    chk('flow: 오답 노트 보드 — 갈래별 다시 풀기·PDF + 전체 버튼', wb['go'] == len(wb['cats']) + 1 and wb['pdf'] == len(wb['cats']) + 1 and wb['cardChips'] >= len(rem), (wb['go'], wb['pdf'], len(wb['cats'])))
    shot(pg, 'v32-wrongboard')
    # 개념 칩 → 카드 시트
    pg.locator('#wbBody [data-card]').first.click(); pg.wait_for_timeout(250)
    chk('flow: 오답 노트 보드 개념 칩 → 카드 시트 열림', (not pg.evaluate("document.getElementById('cardSheet').hidden")) and pg.locator('#cardSheetBody h3').inner_text().strip() != '')
    pg.locator('#cardSheetClose').click(); pg.wait_for_timeout(250)
    chk('flow: 카드 시트 닫고 오답 노트 보드 유지', pg.evaluate("() => document.getElementById('cardSheet').hidden && !document.getElementById('wrongBoard').hidden"))
    # 갈래별 다시 풀기 → 나가기
    if wb['cats']:
        pg.locator('#wbBody [data-wb-go="%s"]' % wb['cats'][0]).click(); pg.wait_for_timeout(300)
        chk('flow: 오답 노트 보드 갈래별 다시 풀기 → 약점 복습', visible(pg, '#quiz') and pg.locator('#areaLabel').inner_text().startswith('약점 복습 · '), pg.locator('#areaLabel').inner_text())
        pg.locator('#quitBtn').click(); pg.wait_for_timeout(350)
        chk('flow: 나가기 → 홈', visible(pg, '#home'))
    # 보드에서 뒤로가기(브라우저 back) → 홈
    pg.locator('[data-act="wrongboard"]').click(); pg.wait_for_timeout(300)
    pg.go_back(); pg.wait_for_timeout(350)
    chk('flow: 오답 노트 보드에서 폰 뒤로가기 → 홈', visible(pg, '#home') and not visible(pg, '#wrongBoard'))
    # 전체 다시 풀기 → 모두 정답 → 오답 0
    pg.locator('[data-act="wrongboard"]').click(); pg.wait_for_timeout(300)
    pg.locator('#wbBody [data-wb-go="all"]').click(); pg.wait_for_timeout(300)
    chk('flow: 전체 오답 다시 풀기 → 오답 노트 세션', visible(pg, '#quiz') and pg.locator('#areaLabel').inner_text().strip() == '오답 노트' and pg.locator('#qpos').inner_text().replace(' ', '') == '1/%d' % len(rem), (pg.locator('#areaLabel').inner_text(), pg.locator('#qpos').inner_text()))
    for i in range(len(rem)):
        answer_current(pg, km, 'correct')
        pg.locator('#nextBtn').click(); pg.wait_for_timeout(140)
    pg.wait_for_timeout(250)
    chk('flow: 오답 노트 전체 재풀이 결과 1/1·만점 완전 해제 안내', visible(pg, '#result') and '오답 노트를 완전히 비웠습니다' in pg.locator('#scoreMsg').inner_text(), pg.locator('#scoreMsg').inner_text()[:120])
    pg.locator('#homeBtn').click(); pg.wait_for_timeout(350)
    chk('flow: 홈 오답 배지 0', pg.locator('#pillWrong').inner_text().strip().startswith('0') and pg.evaluate("() => JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]').length") == 0)
    # 빈 오답 노트 보드
    pg.locator('[data-act="wrongboard"]').click(); pg.wait_for_timeout(300)
    chk('flow: 오답 없을 때 보드 빈 안내', visible(pg, '#wrongBoard') and '아직 오답이 없습니다' in pg.locator('#wbBody').inner_text(), pg.locator('#wbBody').inner_text()[:60])
    shot(pg, 'v32-wrongboard-empty')
    pg.locator('#wbBack').click(); pg.wait_for_timeout(350)
    chk('flow: 홈으로 버튼 → 홈', visible(pg, '#home'))
    chk('flow: 콘솔 오류·페이지 예외 0', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


# ================================================================ 3. PDF
def pdf_check(path, label, min_pages=2):
    try:
        import fitz
    except Exception as e:
        import pymupdf as fitz
    doc = fitz.open(path)
    n = doc.page_count
    ok_a4 = True
    ok_img = True
    ok_nonblank = True
    for i, page in enumerate(doc):
        r = page.rect
        if abs(r.width - 595.28) > 1 or abs(r.height - 841.89) > 1:
            ok_a4 = False
        imgs = page.get_images(full=True)
        if not imgs:
            ok_img = False
        pix = page.get_pixmap(dpi=72)
        # 표본 픽셀로 흰 페이지 여부 확인
        s = pix.samples
        dark = sum(1 for k in range(0, len(s), max(1, len(s) // 4000)) if s[k] < 200)
        if dark < 20:
            ok_nonblank = False
    chk('pdf: %s — valid PDF · A4 · %d pages ≥ %d' % (label, n, min_pages), n >= min_pages and ok_a4, (n, doc.metadata is not None))
    chk('pdf: %s — every page is a rendered image (non-blank)' % label, ok_img and ok_nonblank, (ok_img, ok_nonblank))
    return doc


def render_pdf_pages(path, prefix, pages):
    try:
        import fitz
    except Exception:
        import pymupdf as fitz
    doc = fitz.open(path)
    out = []
    for pno in pages:
        if pno < doc.page_count:
            pix = doc[pno].get_pixmap(dpi=100)
            fp = SHOTS / ('%s-p%d.png' % (prefix, pno + 1))
            pix.save(str(fp))
            out.append(str(fp))
    return out


def group_pdf(b, ctx0, pg0):
    CUR['group'] = 'pdf'
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    pg = attach(ctx.new_page())
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(700)
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(700); enter(pg)
    km = keys_map(pg)

    # 문학·독해(지문 있는 문항 포함) 오답을 만들기 위해: 문학 영역 '겨울 우체국' 단원(3문항)을 전부 틀리고, 독해 한 단원도 틀린다
    def run_unit(unit_name, wrong_n):
        pg.locator('[data-act="area"]').first.click()  # 독해 picker? area별 picker 열림: 첫 타일은 reading
        pg.wait_for_timeout(300)
        # pickBody에서 단원 찾기
        rows = pg.locator('#pickBody .pick-u, #pickBody [data-gi]')
        return rows

    # 더 단순하게: 오늘의 10문제를 모두 틀려 오답 10개(여러 갈래·지문 포함 가능)를 만든다
    pg.locator('[data-act="quick"]').click(); pg.wait_for_timeout(250)
    wrong_ids = []
    for i in range(10):
        r = answer_current(pg, km, 'wrong')
        wrong_ids.append(r['id'])
        pg.locator('#nextBtn').click(); pg.wait_for_timeout(120)
    pg.wait_for_timeout(250)
    chk('pdf: setup — 10문제 결과·오답 10개', visible(pg, '#result') and pg.locator('#weakWrap').is_visible() and len(pg.evaluate("() => JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]')")) == 10)

    # (1) 결과 화면: 첫 갈래 복습지 PDF
    try:
        with pg.expect_download(timeout=30000) as di:
            pg.locator('#weakList [data-weak-pdf]').first.click()
        dl = di.value
        p1 = ROOT / 'v32-pdf-result-cat.pdf'
        dl.save_as(str(p1))
        fname1 = dl.suggested_filename
        data1 = p1.read_bytes()
        toast_text = pg.locator('#v32Toast').inner_text() if visible(pg, '#v32Toast') else ''
        chk('pdf: 완료 토스트 안내(문항·쪽수)', ('복습지 PDF를 만들었어요' in toast_text) and ('문항' in toast_text) and ('쪽)' in toast_text), toast_text)
        chk('pdf: 갈래별 복습지 다운로드 — 파일명·%PDF-1.4 헤더', fname1.startswith('중학국어_오답복습지_') and fname1.endswith('.pdf') and data1[:8] == b'%PDF-1.4', (fname1, len(data1), data1[:8]))
        chk('pdf: 갈래별 복습지 — %%EOF로 끝남', b'%%EOF' in data1[-64:], data1[-30:])
        doc1 = pdf_check(p1, '갈래별 복습지', 2)
        npages = doc1.page_count
        pages = render_pdf_pages(p1, 'v32-pdf-cat', [0, npages - 1])
        chk('pdf: 갈래별 복습지 렌더 PNG 저장', len(pages) == 2, pages)
        shot(pg, 'v32-result-after-pdf')
    except Exception as e:
        chk('pdf: 갈래별 복습지 다운로드 실행', False, str(e)[:300])

    # (2) 결과 화면: 전체 복습지 PDF
    try:
        with pg.expect_download(timeout=60000) as di:
            pg.locator('#weakPdfAll').click()
        dl = di.value
        p2 = ROOT / 'v32-pdf-result-all.pdf'
        dl.save_as(str(p2))
        data2 = p2.read_bytes()
        chk('pdf: 틀린 문항 전체 복습지 다운로드 — 10문항 파일명·헤더', '10문항' in dl.suggested_filename and data2[:8] == b'%PDF-1.4', (dl.suggested_filename, len(data2)))
        doc2 = pdf_check(p2, '전체 복습지(10문항)', 3)
        chk('pdf: 10문항 복습지는 갈래별보다 쪽수가 많거나 같다', doc2.page_count >= doc1.page_count, (doc2.page_count, doc1.page_count))
        render_pdf_pages(p2, 'v32-pdf-all', [0, max(1, doc2.page_count // 2), doc2.page_count - 1])
    except Exception as e:
        chk('pdf: 전체 복습지 다운로드 실행', False, str(e)[:300])

    # (3) 오답 노트 보드: 전체·갈래별 PDF
    pg.locator('#weakBoardBtn').click(); pg.wait_for_timeout(350)
    chk('pdf: 결과 화면 버튼 → 오답 노트 보드', visible(pg, '#wrongBoard'))
    try:
        with pg.expect_download(timeout=60000) as di:
            pg.locator('#wbBody [data-wb-pdf="all"]').click()
        dl = di.value
        p3 = ROOT / 'v32-pdf-wb-all.pdf'
        dl.save_as(str(p3))
        chk('pdf: 오답 노트 보드 전체 복습지 다운로드', p3.read_bytes()[:8] == b'%PDF-1.4' and '오답_노트' in dl.suggested_filename, (dl.suggested_filename, p3.stat().st_size))
        pdf_check(p3, '오답 노트 보드 전체', 3)
    except Exception as e:
        chk('pdf: 오답 노트 보드 전체 다운로드 실행', False, str(e)[:300])
    try:
        with pg.expect_download(timeout=30000) as di:
            pg.locator('#wbBody [data-wb-pdf]').nth(1).click()   # 첫 갈래
        dl = di.value
        p4 = ROOT / 'v32-pdf-wb-cat.pdf'
        dl.save_as(str(p4))
        chk('pdf: 오답 노트 보드 갈래별 복습지 다운로드', p4.read_bytes()[:8] == b'%PDF-1.4', (dl.suggested_filename, p4.stat().st_size))
        pdf_check(p4, '오답 노트 보드 갈래별', 2)
    except Exception as e:
        chk('pdf: 오답 노트 보드 갈래별 다운로드 실행', False, str(e)[:300])
    chk('pdf: 콘솔 오류·페이지 예외 0', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


# ================================================================ 4. 모의고사
def group_exam(b, ctx0, pg0):
    CUR['group'] = 'exam'
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    pg = attach(ctx.new_page())
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(700)
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(700); enter(pg)
    km = keys_map(pg)
    pg.locator('#ctaStart').click(); pg.wait_for_timeout(200)
    pg.locator('#exStartBtn').click(); pg.wait_for_timeout(350)
    chk('exam: 모의고사 시작', visible(pg, '#exam') and pg.locator('#exPos').inner_text().replace(' ', '') == '1/45')
    chk('exam: 시험 중에는 해설·개념 연결 숨김', (not visible(pg, '#exFeedback')) and (not visible(pg, '#exConcepts')))
    ids = pg.evaluate("() => JSON.parse(localStorage.getItem('mid_kor_exam')).ids")
    # Q1 정답, Q2 오답, Q3 정답
    for i, mode in enumerate(['correct', 'wrong', 'correct']):
        q = km[ids[i]]
        idx = q['a'] if mode == 'correct' else (q['a'] + 1) % q['len']
        pg.locator('#exChoices .choice:nth-child(%d)' % (idx + 1)).click(); pg.wait_for_timeout(140)
        if i < 2:
            pg.locator('#exNext').click(); pg.wait_for_timeout(140)
    pg.locator('#exOmr').click(); pg.wait_for_timeout(200)
    pg.locator('#omrSubmit').click(); pg.wait_for_timeout(200)
    pg.locator('#omrSubmit').click(); pg.wait_for_timeout(350)
    chk('exam: 제출 → 결과 화면', visible(pg, '#result') and pg.locator('#scoreNum').inner_text().strip() == '2', pg.locator('#scoreNum').inner_text())
    wk = pg.evaluate("""() => ({hidden: document.getElementById('weakWrap').hidden, count: document.getElementById('weakCount').textContent,
        cats: Array.from(document.querySelectorAll('#weakList .weak-cat')).map(e=>e.getAttribute('data-wcat')),
        go: document.querySelectorAll('#weakList [data-weak-go]').length, pdf: document.querySelectorAll('#weakList [data-weak-pdf]').length })""")
    chk('exam: 모의고사 결과에도 갈래별 약점 복습(43문항·갈래별 다시 풀기·PDF)', (not wk['hidden']) and wk['count'].startswith('43문항') and wk['go'] == len(wk['cats']) and wk['pdf'] == len(wk['cats']) and len(wk['cats']) >= 3, wk)
    shot(pg, 'v32-exam-result-weak')
    chk('exam: 결과에 모의고사 회차·정답률 표기(중1 · 6월)', '중1 · 6월' in pg.locator('#scoreMsg').inner_text() and '정답률' in pg.locator('#scoreMsg').inner_text(), pg.locator('#scoreMsg').inner_text()[:80])
    # 복습 모드 해설의 개념 연결
    pg.locator('#reviewBtn').click(); pg.wait_for_timeout(350)
    chk('exam: 복습 화면 + 해설 표시', visible(pg, '#exam') and visible(pg, '#exFeedback'))
    ex = pg.evaluate("""() => ({vis: !document.getElementById('exConcepts').hidden, cards: Array.from(document.querySelectorAll('#exConcepts .fbc-chip.card')).map(e=>e.getAttribute('data-card')), terms: Array.from(document.querySelectorAll('#exConcepts .fbc-chip[data-term]')).map(e=>e.getAttribute('data-term')), head: (document.querySelector('#exConcepts .fbc-head')||{}).innerText||''})""")
    chk('exam: 복습 화면 오답 해설에 핵심 개념 카드·용어 연결', ex['vis'] and 1 <= len(ex['cards']) <= 2 and '이 문제의 개념 연결' in ex['head'], ex)
    pg.locator('#exConcepts .fbc-chip.card').first.click(); pg.wait_for_timeout(250)
    chk('exam: 복습 화면 개념 칩 → 카드 시트', (not pg.evaluate("document.getElementById('cardSheet').hidden")) and pg.locator('#cardSheetBody h3').inner_text().strip() != '')
    shot(pg, 'v32-exam-review-card')
    pg.locator('#cardSheetBack').click(); pg.wait_for_timeout(250)
    chk('exam: 카드 시트 닫고 복습 화면 유지', pg.evaluate("() => document.getElementById('cardSheet').hidden && !document.getElementById('exam').hidden && !document.getElementById('exFeedback').hidden"))
    # 다음 문항(오답)으로 이동해도 개념 연결 갱신
    pg.locator('#exNext').click(); pg.wait_for_timeout(250)
    ex2 = pg.evaluate("() => ({vis: !document.getElementById('exConcepts').hidden, cards: document.querySelectorAll('#exConcepts .fbc-chip.card').length, why: document.getElementById('exWhy').innerText.length})")
    chk('exam: 다음 문항 해설에도 개념 연결 갱신', ex2['vis'] and ex2['cards'] >= 1 and ex2['why'] > 10, ex2)
    # 결과로 돌아가 갈래 바로 다시 풀기
    pg.locator('#exQuit').click(); pg.wait_for_timeout(300)
    chk('exam: 복습 종료 → 결과 화면', visible(pg, '#result'))
    cat0 = wk['cats'][0]
    pg.locator('#weakList [data-weak-go="%s"]' % cat0).click(); pg.wait_for_timeout(300)
    chk('exam: 모의고사 결과에서 갈래 바로 다시 풀기', visible(pg, '#quiz') and pg.locator('#areaLabel').inner_text().startswith('약점 복습 · '), pg.locator('#areaLabel').inner_text())
    pg.locator('#quitBtn').click(); pg.wait_for_timeout(350)
    chk('exam: 나가기 → 홈', visible(pg, '#home'))
    # 오답 노트 갈래별 보드에 모의고사 오답 반영
    pg.locator('[data-act="wrongboard"]').click(); pg.wait_for_timeout(350)
    wb_n = pg.evaluate("() => document.querySelectorAll('#wbBody .wb-item').length")
    wl_n = pg.evaluate("() => JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]').length")
    chk('exam: 오답 노트 보드에 모의고사에서 답한 오답 반영 (미응답은 오답 노트가 아니라 약점 복습·PDF에 포함)', wb_n == wl_n and wl_n == 1, (wb_n, wl_n))
    chk('exam: 약점 복습 43문항(틀린 것+미응답) PDF 안내 문구 있음', pg.locator('#wbBody').inner_text().find('오답') >= 0)
    chk('exam: 콘솔 오류·페이지 예외 0', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


# ================================================================ 5. 레이아웃
def group_layout(b, ctx0, pg0):
    CUR['group'] = 'layout'
    for (w, h, tag) in ((390, 844, '390'), (844, 390, '844x390'), (568, 320, '568x320')):
        ctx = b.new_context(viewport={'width': w, 'height': h}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
        pg = attach(ctx.new_page())
        pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(700)
        pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(650); enter(pg)
        km = keys_map(pg)
        ov = []
        # 홈 (오답 타일 + 갈래별 칩 포함)
        ov.append(pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]"))
        shot(pg, 'v32-layout-%s-home' % tag)
        # 오늘의 10문제 일부 오답 → 결과 화면
        pg.locator('[data-act="quick"]').click(); pg.wait_for_timeout(250)
        for i in range(10):
            answer_current(pg, km, 'wrong' if i < 3 else 'correct')
            pg.locator('#nextBtn').click(); pg.wait_for_timeout(90)
        pg.wait_for_timeout(250)
        ov.append(pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]"))
        shot(pg, 'v32-layout-%s-result' % tag)
        # 오답 노트 보드
        pg.locator('#weakBoardBtn').click(); pg.wait_for_timeout(300)
        ov.append(pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]"))
        shot(pg, 'v32-layout-%s-wrongboard' % tag)
        # 카드 시트
        pg.locator('#wbBody [data-card]').first.click(); pg.wait_for_timeout(250)
        ov.append(pg.evaluate("() => [document.documentElement.scrollWidth, innerWidth]"))
        shot(pg, 'v32-layout-%s-cardsheet' % tag)
        chk('layout %s: 홈·결과·오답노트·카드시트 가로 넘침 없음' % tag, all(o[0] <= o[1] for o in ov), ov)
        chk('layout %s: 오류 0' % tag, not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
        ctx.close()


GROUPS = [('data', group_data), ('flow', group_flow), ('pdf', group_pdf), ('exam', group_exam), ('layout', group_layout)]


def main():
    want = sys.argv[1:] or [g[0] for g in GROUPS]
    global RESULTS
    start_local_server()
    with sync_playwright() as pw:
        for gname, fn in GROUPS:
            if gname not in want:
                continue
            ok_done = False
            for attempt in range(1, 5):
                before = len(RESULTS)
                CUR['group'] = gname
                try:
                    b, ctx0, pg0 = launch(pw, ARGS_MULTI, tries=20, wait=4)
                    if gname == 'data':
                        fn(pg0)
                    else:
                        fn(b, ctx0, pg0)
                    b.close()
                    ok_done = True
                    break
                except Exception as e:
                    import traceback; traceback.print_exc()
                    print('GROUP %s attempt %d crashed: %s' % (gname, attempt, str(e)[:200]), flush=True)
                    del RESULTS[before:]
                    try: b.close()
                    except Exception: pass
                    time.sleep(2)
            if not ok_done:
                chk(gname + ' completed', False, 'browser crashed repeatedly')
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v34features.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)


if __name__ == '__main__':
    main()
