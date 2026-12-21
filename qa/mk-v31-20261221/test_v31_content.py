#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v31 — 콘텐츠(v30 회귀) 보강 검증(1,050문항 해설·STUDY 46·GLOSSARY 112·관용 표현 50문항·further)
+ 허브 4탭/검색/확인문제/용어시트 + 신규 문항 풀이 흐름 + 390×844 / 844×390 + 오프라인 + 콘솔 오류 0.
로컬 서버: /workspace/work 루트를 127.0.0.1:8892 에서 직접 띄운다. 라이브: MK_URL 환경변수.
"""
import json, os, sys, time, traceback, threading, functools, http.server, socketserver, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE

ROOT = Path('/workspace/work/happystudy/qa/mk-v31-20261221')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8892/happystudy/middle-korean/')
LETTERS = '①②③④⑤'
RESULTS = []
CUR = {'group': ''}
V29 = json.loads((ROOT / 'full_v29.json').read_text(encoding='utf-8'))
OLD_IDS = set(q['id'] for a in V29['areas'] for g in a['groups'] for q in g['questions'])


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
    pg.wait_for_timeout(350)
    if pg.evaluate("document.body.classList.contains('ts-on')"):
        pg.evaluate("document.getElementById('tsStart').click()")
        pg.wait_for_timeout(180)


def eclick(pg, sel, wait=150):
    pg.evaluate("(s)=>{const e=document.querySelector(s); if(e) e.click();}", sel)
    if wait:
        pg.wait_for_timeout(wait)


def tap(pg, sel, wait=120):
    pg.locator(sel).first.click()
    if wait:
        pg.wait_for_timeout(wait)


def keys_map(pg):
    return pg.evaluate("""() => {
      const m = {};
      for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) {
        m[q.id] = { a: q.a, len: q.choices.length, choices: q.choices, why: q.why, note: q.note, grade: q.grade, area: ar.id,
                    tag: q.tag, q: q.q, group: g.subject || (g.passage && g.passage.title) || '', gi: g.gi };
      }
      return m;
    }""")


# ================================================================ 1. 데이터 검증
def group_data(pg):
    CUR['group'] = 'data'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    d = pg.evaluate("""() => {
      const all = [];
      const areas = AREAS.map(a => { let n=0; a.groups.forEach(g => g.questions.forEach(q => { n++; all.push({id:q.id, a:q.a, len:q.choices.length, q:q.q, choices:q.choices, why:q.why||'', note:q.note||'', grade:q.grade, area:a.id, tag:q.tag, group:g.subject||(g.passage&&g.passage.title)||''}); })); return [a.id, a.name, a.sub, a.groups.length, n]; });
      const lit = AREAS.find(a=>a.id==='literature'), rd = AREAS.find(a=>a.id==='reading');
      const st = STUDY.map(s => ({id:s.id, cat:s.cat, title:s.title, sub:s.sub, body:s.body||'', eg:!!s.eg, check:s.check||null}));
      const gl = GLOSSARY.map(g => ({t:g.t, cat:g.cat, easy:g.easy||'', ex:g.ex||'', tip:g.tip||'', rel:g.rel||[]}));
      const ul = [];
      all.forEach(q => { const m = q.q.match(/<span class="ul">([^<]*)<\\/span>/g) || []; m.forEach(x => ul.push([q.id, x.replace(/<[^>]+>/g,'')])); });
      return {
        areas, total: all.length, all,
        study: st, gloss: gl, ul,
        litFurther: lit.groups.map((g,i) => [i, g.passage && g.passage.further ? (g.passage.further.points||[]).length : 0, g.passage ? (g.passage.further && g.passage.further.title) : '']),
        rdPts: rd.groups.map((g,i) => [i, g.passage.further ? (g.passage.further.points||[]).length : 0, g.passage.further && g.passage.further.points ? g.passage.further.points.slice(-1)[0] : '']),
        vocabLast: AREAS.find(a=>a.id==='vocab').groups.slice(-4).map(g => [g.subject, g.grade, g.questions.length, g.questions[0].id, g.questions.slice(-1)[0].id]),
        dom: { tsMeta: document.getElementById('tsMeta').textContent, areaCount: document.getElementById('areaCount').textContent,
               hubMeta: document.getElementById('hubMeta').textContent, hubCardMeta: document.getElementById('hubCardMeta').textContent,
               statSolved: document.getElementById('statSolved').textContent.replace(/\\s+/g,''), subVocab: document.getElementById('subVocab').textContent }
      };
    }""")
    km = {q['id']: q for q in d['all']}
    chk('data: total 1050 questions', d['total'] == 1050, d['total'])
    amap = {a[0]: a[4] for a in d['areas']}
    chk('data: area counts 241/238/285/286', amap == {'reading': 241, 'literature': 238, 'grammar': 285, 'vocab': 286}, amap)
    chk('data: all 1000 v29 ids preserved', OLD_IDS.issubset(set(km.keys())), len(OLD_IDS - set(km.keys())))
    new_ids = sorted(k for k in km if k.startswith('iv'))
    chk('data: 50 new vocab ids iv01..iv50', new_ids == ['iv%02d' % i for i in range(1, 51)], len(new_ids))
    chk('data: no duplicate question ids', len(km) == d['total'], (len(km), d['total']))
    bad_len = [q['id'] for q in d['all'] if len(q['why']) < 45 or len(q['note']) < 45]
    chk('data: every why/note >= 45 chars (1050)', not bad_len, bad_len[:10])
    bad_chr = [q['id'] for q in d['all'] if any(c in q['note'] for c in ('<', '>', '|')) or (q['id'] not in ('g09', 'g30') and any(c in q['why'] for c in ('<', '>', '|')))]
    chk('data: no HTML/pipe chars in why/note (g09·g30 보존 span 예외)', not bad_chr, bad_chr[:10])
    miss = []
    for q in d['all']:
        for i in range(q['len']):
            if i != q['a'] and LETTERS[i] not in q['note']:
                miss.append((q['id'], LETTERS[i]))
    chk('data: every note names every wrong choice ①~⑤', not miss, miss[:10])
    from collections import Counter
    dist = Counter(q['a'] for q in d['all'])
    chk('data: answer spread (①<260, ②③④>180, ⑤>60)', dist[0] < 260 and all(dist[i] > 180 for i in range(4)) and dist[4] > 60, dict(sorted(dist.items())))
    chk('data: 4-choice ① < 150', sum(1 for q in d['all'] if q['len'] == 4 and q['a'] == 0) < 150, sum(1 for q in d['all'] if q['len'] == 4 and q['a'] == 0))
    byg = {}
    for q in d['all']:
        byg.setdefault(q['grade'], Counter())[q['a']] += 1
    chk('data: per-grade spread < 0.36', all(max(c.values()) / sum(c.values()) < 0.36 for c in byg.values()), {g: round(max(c.values()) / sum(c.values()), 3) for g, c in byg.items()})
    # 문항별 why 80자 이상 비율 등 품질 지표
    long_note = sum(1 for q in d['all'] if len(q['note']) >= 60)
    avg_note = sum(len(q['note']) for q in d['all']) // len(d['all'])
    chk('data: notes >= 60 chars (900+) & avg >= 80', long_note >= 900 and avg_note >= 80, (long_note, avg_note))
    # 보존 문자열 (v29 회귀 조건)
    chk('preserve: v15 why/note', '났다' in km['v15']['why'] and '나았다' in km['v15']['why'] and '나다' in km['v15']['why'] and '낫다' in km['v15']['why'] and '병이 생겼다' in km['v15']['note'] and '회복' in km['v15']['note'])
    g09txt = re.sub(r'<[^>]+>', '', km['g09']['why']).replace('  ', ' ')
    chk('preserve: g09 why', '<span class="ul">빨간</span>' in km['g09']['why'] and '"빨간"은' in g09txt and '빨간은' not in g09txt, g09txt[:80])
    chk('preserve: g30 why exact', km['g30']['why'] == '이 문장에서 "좋다"의 주어는 "<span class="ul">날씨가</span>"입니다. 오늘은 서술어가 언제인지를 알려 주는 부사어다.')
    chk('preserve: original question stems untouched (v01/v15/h1l01)', '한 노인의 말이 달아났다가' in km['v01']['q'] and '아픈 몸이 회복되어' in km['v15']['q'] and '윗글의 갈래로' in km['h1l01']['q'])
    # STUDY
    st = d['study']
    chk('study: 46 cards', len(st) == 46, len(st))
    chk('study: unique ids, required fields', len(set(s['id'] for s in st)) == 46 and all(s['id'] and s['cat'] in ('grammar', 'literature', 'reading', 'vocab') and s['title'] and s['sub'] and s['body'] and s['eg'] for s in st))
    chk('study: every check has 3 opts & valid answer & why', all(s['check'] and len(s['check']['opts']) == 3 and 0 <= s['check']['a'] < 3 and s['check']['why'] and s['check']['q'] for s in st))
    sc = Counter(s['cat'] for s in st)
    chk('study: cats grammar16 literature13 reading10 vocab7', sc == {'grammar': 16, 'literature': 13, 'reading': 10, 'vocab': 7}, dict(sc))
    s43 = [s for s in st if s['id'] == 's43'][0]
    s44 = [s for s in st if s['id'] == 's44'][0]
    s45 = [s for s in st if s['id'] == 's45'][0]
    def rows(b):
        return len(re.findall(r'<tr><td>', b))
    chk('study: 관용구/속담/사자성어 40선 tables have 40 rows', rows(s43['body']) == 40 and rows(s44['body']) == 40 and rows(s45['body']) == 40, (rows(s43['body']), rows(s44['body']), rows(s45['body'])))
    # GLOSSARY
    gl = d['gloss']
    terms = [g['t'] for g in gl]
    chk('glossary: 112 terms, unique', len(gl) == 112 and len(set(terms)) == 112, len(gl))
    gc = Counter(g['cat'] for g in gl)
    chk('glossary: cats 문법45 문학31 독해12 어휘24', gc == {'문법': 45, '문학': 31, '독해': 12, '어휘': 24}, dict(gc))
    v29terms = set(g['t'] for g in V29['glossary'])
    chk('glossary: all fields present & new-entry rel resolves', all(g['t'] and g['easy'] and g['ex'] and g['tip'] for g in gl) and all(r in terms for g in gl if g['t'] not in v29terms for r in g['rel']))
    # further
    lit_missing = [x for x in d['litFurther'] if x[0] != 13 and x[1] < 3]
    chk('literature: all 60 passage groups have further >= 3 points (group 13 고전 갈래 overview 제외)', len(d['litFurther']) == 61 and not lit_missing, lit_missing)
    chk('literature: G34~41 further titles', all(any(t in d['litFurther'][i][2] for t in ['가시리', '서경별곡', '서동요', '제망매가', '상춘곡', '심청전', '박씨전', '이화우']) for i in range(34, 42)))
    rd_bad = [x for x in d['rdPts'] if x[1] != 4 or not x[2].startswith('독해 포인트:')]
    chk('reading: all 60 passages have 4th point 독해 포인트', len(d['rdPts']) == 60 and not rd_bad, rd_bad[:3])
    # 관용 표현 신규 그룹
    vl = d['vocabLast']
    chk('vocab: 4 new groups appended at end', len(vl) == 4 and '관용구' in vl[0][0] and '속담' in vl[1][0] and '사자성어' in vl[2][0] and '관용 표현' in vl[3][0], vl)
    chk('vocab: new group ranges 12/12/13/13 = 50', [v[2] for v in vl] == [12, 12, 13, 13] and vl[0][3] == 'iv01' and vl[3][4] == 'iv50', vl)
    chk('vocab: new questions are 4-choice with full why/note', all(km['iv%02d' % i]['len'] == 4 and len(km['iv%02d' % i]['why']) >= 45 and len(km['iv%02d' % i]['note']) >= 45 for i in range(1, 51)))
    # 스포일러 감사: 밑줄 친 대상 표현이 용어 사전 항목이면 안 된다
    tset = set(terms)
    spoiled = [x for x in d['ul'] if x[1] in tset]
    chk('spoiler: no underlined target in any question is a glossary headword', not spoiled, spoiled[:10])
    new_terms = set(terms) - set(g['t'] for g in V29['glossary'])
    new_in_choice = [(q['id'], t) for q in d['all'] for t in new_terms if t in q['choices']]
    new_q_bad = [x for x in new_in_choice if x[0].startswith('iv')]
    chk('spoiler: new 관용 표현 questions do not carry a glossary headword as a choice', not new_q_bad, new_q_bad[:10])
    gl_ans_new = [(q['id'], g['t']) for q in d['all'] if q['id'].startswith('iv') for g in gl if g['t'] == q['choices'][q['a']]]
    chk('spoiler: no iv question correct choice equals a glossary headword', not gl_ans_new, gl_ans_new[:10])
    # v29 기준선: 장르·표현법 용어(은유법 등)는 이미 선택지에 등장(기존 동작 유지) — 개수만 기록
    gl_ans_all = [(q['id'], g['t']) for q in d['all'] for g in gl if g['t'] == q['choices'][q['a']]]
    chk('spoiler baseline: existing concept-term choices unchanged in kind (v29 문학 용어 등)', all(x[0] in OLD_IDS for x in gl_ans_all), len(gl_ans_all))
    # 홈/타이틀 정적 문구
    dom = d['dom']
    vsub = pg.evaluate("() => AREAS.find(a=>a.id==='vocab').sub")
    chk('dom: static counts updated', dom['tsMeta'] == '1050문항 · 용어 112개 · 개념 카드 46장' and dom['areaCount'] == '4개 영역 · 1050문항' and dom['hubCardMeta'] == '용어 112 · 카드 46' and dom['hubMeta'] == '문법 · 문학 · 독해 · 어휘' and dom['statSolved'] == '0/1050' and '관용 표현' in vsub, (dom, vsub))
    shot(pg, 'v31-home-390')
    chk('no errors in data group', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ================================================================ 2. 허브 4탭
def group_hub(b, ctx, pg):
    CUR['group'] = 'hub'
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    pg.evaluate("document.getElementById('hubCard').click()"); pg.wait_for_timeout(400)
    chk('hub: 4 tabs present', pg.evaluate("() => document.querySelectorAll('#hubTabs button').length") == 4 and pg.evaluate("document.querySelector('#hubTabs button[data-cat=\"vocab\"]').textContent.trim()") == '어휘 표현')
    geo = pg.evaluate("""() => { const t=document.getElementById('hubTabs'); return {sw:t.scrollWidth, cw:t.clientWidth, ds:document.documentElement.scrollWidth, iw:innerWidth}; }""")
    chk('hub 390: tab bar fits without horizontal scroll & no page overflow', geo['sw'] <= geo['cw'] + 1 and geo['ds'] <= geo['iw'], geo)
    exp = [('grammar', 16, 45), ('literature', 13, 31), ('reading', 10, 12), ('vocab', 7, 24)]
    for cat, nc, ng in exp:
        eclick(pg, '#hubTabs button[data-cat="%s"]' % cat, 300)
        got = pg.evaluate("""() => ({cards:document.querySelectorAll('#hubBody .scard').length, gl:document.querySelectorAll('#hubBody .gl-item').length, lead:(document.querySelector('#hubBody .hub-lead')||{}).textContent||''})""")
        chk('hub tab %s: %d cards / %d terms' % (cat, nc, ng), got['cards'] == nc and got['gl'] == ng and len(got['lead']) > 10, got)
    # 어휘 탭: 40선 표 렌더 & 확인 문제 상호작용
    titles = pg.evaluate("() => Array.from(document.querySelectorAll('#hubBody .scard h3')).map(h=>h.textContent)")
    chk('hub vocab: cards include 관용구/속담/사자성어 40선 & 표기 카드', any('관용구 40선' in t for t in titles) and any('속담 40선' in t for t in titles) and any('사자성어 40선' in t for t in titles) and any('틀리기 쉬운' in t for t in titles), titles)
    chk('hub vocab: 40-row table actually rendered in DOM', pg.evaluate("() => Array.from(document.querySelectorAll('#hubBody .scard')).some(c => c.querySelectorAll('.tbl tbody tr').length === 40)"))
    # 확인 문제: 오답 클릭 → 피드백, 잠금 / 새 카드 정답 클릭
    fb1 = pg.evaluate("""() => { const box=document.querySelector('#hubBody .chk'); const s=STUDY.find(x=>x.id===box.getAttribute('data-chk'));
        const wrong=(s.check.a+1)%3; box.querySelectorAll('.chk-opt')[wrong].click();
        const fb=box.querySelector('.chk-fb'); return {locked:box.classList.contains('locked'), hidden:fb.hidden, text:fb.textContent, okCls:box.querySelectorAll('.chk-opt')[s.check.a].classList.contains('ok'), badCls:box.querySelectorAll('.chk-opt')[wrong].classList.contains('no')}; }""")
    chk('hub: wrong check click → locked, marks ok/no, shows 다시 볼까요', fb1['locked'] and not fb1['hidden'] and '다시 볼까요?' in fb1['text'] and fb1['okCls'] and fb1['badCls'], fb1)
    fb2 = pg.evaluate("""() => { const boxes=Array.from(document.querySelectorAll('#hubBody .chk')); const box=boxes.find(x=>!x.classList.contains('locked')); const s=STUDY.find(x=>x.id===box.getAttribute('data-chk'));
        box.querySelectorAll('.chk-opt')[s.check.a].click(); const fb=box.querySelector('.chk-fb'); return {text:fb.textContent, hidden:fb.hidden}; }""")
    chk('hub: correct check click → 맞았습니다 + why', not fb2['hidden'] and fb2['text'].startswith('맞았습니다.') and len(fb2['text']) > 20, fb2)
    # 용어 시트
    pg.evaluate("""() => { const b=Array.from(document.querySelectorAll('#hubBody .gl-item')).find(x=>x.getAttribute('data-term')==='관용구'); b.click(); }""")
    pg.wait_for_timeout(200)
    sh = pg.evaluate("""() => ({hidden: document.getElementById('termSheet').hidden, term: document.getElementById('sheetTerm').textContent, cat: document.getElementById('sheetCat').textContent, easy: document.getElementById('sheetEasy').textContent, rel: document.getElementById('sheetRel').textContent, overflow: document.documentElement.scrollWidth <= innerWidth})""")
    chk('hub: term sheet opens for 관용구 (cat 어휘, easy, rel)', not sh['hidden'] and sh['term'] == '관용구' and sh['cat'] == '어휘' and len(sh['easy']) > 10 and '속담' in sh['rel'] and sh['overflow'], sh)
    shot(pg, 'v31-hub-vocab-390')
    pg.evaluate("document.getElementById('sheetClose').click()"); pg.wait_for_timeout(150)
    # 검색
    def search(txt):
        pg.evaluate("(v)=>{ const s=document.getElementById('hubSearch'); s.value=v; s.dispatchEvent(new Event('input',{bubbles:true})); }", txt)
        pg.wait_for_timeout(300)
    search('관용구')
    sr = pg.evaluate("""() => ({cnt: document.querySelectorAll('#hubBody .gl-item').length, count: (document.querySelector('#hubBody .gl-count')||{}).textContent||''})""")
    chk('hub: search 관용구 hits terms', sr['cnt'] >= 3 and '검색 결과' in sr['count'], sr)
    search('사자성어')
    sr2 = pg.evaluate("() => document.querySelectorAll('#hubBody .gl-item').length")
    chk('hub: search 사자성어 hits terms', sr2 >= 3, sr2)
    pg.evaluate("document.getElementById('hubClear').click()"); pg.wait_for_timeout(150)
    chk('hub: clear restores vocab tab', pg.evaluate("() => document.querySelectorAll('#hubBody .scard').length") == 7)
    # 스크롤 후에도 가로 넘침 없음
    pg.evaluate("window.scrollTo(0, document.body.scrollHeight/2)"); pg.wait_for_timeout(150)
    chk('hub 390: no horizontal overflow after scroll', pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    chk('hub: no console errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ================================================================ 3. 신규 문항·새 further 풀이 흐름
def group_flow(b, ctx, pg):
    CUR['group'] = 'flow'
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    km = keys_map(pg)
    inew = km['iv01']
    # 어휘 영역 picker → 신규 관용구 단원 (index 45)
    eclick(pg, '[data-act="area"][data-arg="vocab"]', 400)
    chk('flow: vocab picker lists 49 units incl. new 4', pg.evaluate("() => document.querySelectorAll('#pickBody [data-gi]').length") == 49, pg.evaluate("() => document.querySelectorAll('#pickBody [data-gi]').length"))
    labels = pg.evaluate("() => Array.from(document.querySelectorAll('#pickBody [data-gi]')).slice(-4).map(b=>b.textContent)")
    chk('flow: last 4 units are 관용구/속담/사자성어/관용 표현', all(k in ''.join(labels) for k in ('관용구', '속담', '사자성어', '관용 표현')), labels)
    eclick(pg, '#pickBody [data-gi="45"]', 450)
    chk('flow: new group session started', visible(pg, '#quiz') and pg.locator('#qText').inner_text() != '', pg.locator('#qPos').inner_text() if visible(pg, '#qPos') else '')
    # 현재 문항 id 확인: 화면 문항 텍스트로 iv 문항 찾기
    seen_ids = []
    target = None
    for step in range(12):
        qtext = pg.evaluate("document.getElementById('qText').innerText")
        hit = [k for k in ('iv%02d' % i for i in range(1, 13)) if km[k]['q'].replace('<span class="ul">', '').replace('</span>', '').split('—')[0][:30] in qtext or km[k]['q'].split('—')[-1].strip()[:24] in qtext]
        if hit:
            target = hit[0]
            break
        eclick(pg, '#choices .choice', 150)
        if visible(pg, '#nextBtn'):
            eclick(pg, '#nextBtn', 250)
        else:
            break
    chk('flow: reached a new 관용구 question in the session', target is not None, target)
    if target:
        q = km[target]
        eclick(pg, '#choices .choice:nth-child(%d)' % (q['a'] + 1), 250)
        fb = pg.evaluate("""() => ({why: document.getElementById('fbWhy').innerText, note: document.getElementById('fbNote').innerText, verdict: document.getElementById('verdict').innerText})""")
        chk('flow: new question feedback shows detailed why & note', fb['why'].strip() == q['why'].strip() and fb['note'].strip() == q['note'].strip() and len(fb['note']) > 60 and '정답입니다' in fb['verdict'], fb['note'][:80])
    # 한 문제 이상 풀고 새로고침 → 홈 진도 n/1050
    pg.reload(); pg.wait_for_timeout(800); enter(pg)
    chk('flow: home progress counts answered new question (/1050)', pg.locator('#statSolved').inner_text().replace('\n', '').endswith('/1050') and pg.locator('#statSolved').inner_text().replace('\n', '') != '0/1050', pg.locator('#statSolved').inner_text().replace('\n', ''))
    seen = pg.evaluate("() => { try { return Object.keys(JSON.parse(localStorage.getItem('mid_kor_seen_ids')||'{}')); } catch(e) { return []; } }")
    chk('flow: seen ids include the answered new iv question', any(x.startswith('iv') for x in seen), seen)
    # 문학 가시리(그룹 34) further 노출 확인
    pg = attach(ctx.new_page())
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    km = keys_map(pg)
    eclick(pg, '[data-act="area"][data-arg="literature"]', 400)
    eclick(pg, '#pickBody [data-pv="all"]', 250)
    eclick(pg, '#pickBody [data-gi="34"]', 450)
    qids = pg.evaluate("() => { const k=Object.keys(window); return null; }")
    first = km['h1l01']
    eclick(pg, '#choices .choice:nth-child(%d)' % (first['a'] + 1), 300)
    fu = pg.evaluate("""() => { const d=document.querySelector('#fbMore details.further'); if(!d) return null; return {title:(d.querySelector('.f-title')||{}).textContent||'', pts:d.querySelectorAll('.f-list li').length, chips:d.querySelectorAll('.f-chip').length, open:d.open}; }""")
    chk('flow: 문학 가시리(34) 배경지식 further now shown with 3 points', fu is not None and '가시리' in fu['title'] and fu['pts'] == 3 and fu['chips'] >= 2, fu)
    chk('flow: no console errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ================================================================ 4. 가로 844×390 · 오프라인
def group_land(b, ctx, pg):
    CUR['group'] = 'landscape'
    pg.set_viewport_size({'width': 844, 'height': 390})
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    chk('844x390 home: no horizontal overflow', pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), pg.evaluate("[document.documentElement.scrollWidth, innerWidth]"))
    pg.evaluate("document.getElementById('hubCard').click()"); pg.wait_for_timeout(350)
    eclick(pg, '#hubTabs button[data-cat="vocab"]', 350)
    geo = pg.evaluate("""() => { const t=document.getElementById('hubTabs'); return {sw:document.documentElement.scrollWidth, iw:innerWidth, tsw:t.scrollWidth, tcw:t.clientWidth, cards:document.querySelectorAll('#hubBody .scard').length, overlap:(()=>{ const head=document.querySelector('#hub .qtop').getBoundingClientRect(), tabs=t.getBoundingClientRect(); return tabs.top < head.bottom - 1; })() }; }""")
    chk('844x390 hub vocab: fits, cards render, no overlap with header', geo['sw'] <= geo['iw'] and geo['tsw'] <= geo['tcw'] + 1 and geo['cards'] == 7 and not geo['overlap'], geo)
    shot(pg, 'v31-hub-vocab-844x390')
    chk('844x390: no console errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    pg.set_viewport_size({'width': 390, 'height': 844})


def group_offline(b, ctx, pg):
    CUR['group'] = 'offline'
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    pg.evaluate("navigator.serviceWorker.ready.then(()=>true)"); pg.wait_for_timeout(1200)
    if not pg.evaluate("!!navigator.serviceWorker.controller"):
        pg.reload(); pg.wait_for_timeout(900); enter(pg)
    keys = pg.evaluate("caches.keys()")
    chk('offline: cache middle-korean-v31 active, old v30 removed', 'middle-korean-v31' in keys and 'middle-korean-v30' not in keys, keys)
    cached = pg.evaluate("caches.open('middle-korean-v31').then(c=>c.keys()).then(ks=>ks.map(k=>k.url))")
    chk('offline: v31 cache holds index.html', any(x.endswith('/index.html') for x in cached), cached)
    ctx.set_offline(True)
    resp = pg.reload(timeout=30000); pg.wait_for_timeout(800); enter(pg)
    chk('offline: reload serves title/home from cache', resp.status == 200 and pg.evaluate("document.title.indexOf('중학 국어') > -1 && !!document.getElementById('tsStart')"), resp.status)
    chk('offline: 1050 count & vocab 4-tab available offline', '1050' in pg.locator('#areaCount').inner_text() and pg.evaluate("document.querySelectorAll('#hubTabs button').length") == 4, pg.locator('#areaCount').inner_text())
    ctx.set_offline(False)
    chk('offline: no console errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


def fresh(b, w, h):
    ctx = b.new_context(viewport={'width': w, 'height': h}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=(w < 600), has_touch=(w < 600))
    pg = ctx.new_page()
    pg.goto('about:blank')
    return ctx, pg


GROUPS = [('data', group_data), ('hub', group_hub), ('flow', group_flow), ('landscape', group_land), ('offline', group_offline)]


def main():
    want = sys.argv[1:] or [g[0] for g in GROUPS]
    start_local_server()
    with sync_playwright() as pw:
        for gname, fn in GROUPS:
            if gname not in want:
                continue
            ok_done = False
            for attempt in range(1, 6):
                before = len(RESULTS)
                CUR['group'] = gname
                try:
                    b, ctx0, pg0 = launch(pw, ARGS_SINGLE)
                    attach(pg0)
                    if gname in ('data',):
                        fn(pg0)
                    else:
                        fn(b, ctx0, pg0)
                    b.close()
                    ok_done = True
                    break
                except Exception as e:
                    print('GROUP %s attempt %d crashed: %s' % (gname, attempt, str(e)[:220]), flush=True)
                    del RESULTS[before:]
                    try:
                        b.close()
                    except Exception:
                        pass
                    time.sleep(2)
            if not ok_done:
                chk(gname + ' completed', False, 'browser crashed repeatedly')
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v31content.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)


if __name__ == '__main__':
    main()
