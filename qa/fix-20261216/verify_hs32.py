#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HS-32 검증 — 한자 아지트 exSubmit 오답 유지 (회차당 20건 · 전체 60건)

  단위 검사: mergeWrongForExam (19/20/21건 경계 · 중복 표제어 · 60건 상한)
  브라우저 재현: HSK 3급 IBT 실제 시험을 풀고 제출 → 오답노트 확인 (390×844)

  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 qa/fix-20261216/verify_hs32.py [--out=results.json] [--shots=shots] [--prefix=after]
"""
import os, sys, json, pathlib, threading, http.server, socketserver, functools, traceback

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get('VERIFY_ROOT', str(HERE.parents[1])))   # 기본: work/happystudy
PORT = int(os.environ.get('VERIFY_PORT', '8821'))
URL = 'http://127.0.0.1:%d/hanja-chinese/index.html' % PORT

OUT = HERE / 'results-hs32.json'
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
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:500]))


def enter(pg):
    try:
        if pg.query_selector('#tsEnter') and not pg.evaluate("() => document.getElementById('titleScreen').hidden"):
            pg.click('#tsEnter'); pg.wait_for_timeout(500)
    except Exception:
        pass


def newpage(browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR')
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    pg.goto(URL, wait_until='load'); pg.wait_for_timeout(320)
    pg.evaluate("() => { try { localStorage.clear(); } catch (e) {} }")
    pg.reload(wait_until='load'); pg.wait_for_timeout(320)
    enter(pg)
    return ctx, pg


def open_hsk3_ibt(pg):
    pg.evaluate("""() => {
      const A = window.__hanjaApp;
      A.exam.tab = 'hsk'; A.exam.lv = '3'; A.exam.mode = 'ibt'; A.exam.practice = false;
      A.openTrain('exam');
    }""")
    pg.wait_for_timeout(160)
    pg.click('#exGo'); pg.wait_for_timeout(260)


# ── 실전 제출 도우미: 모든 문항 정답 + 앞쪽 MC 문항 N개만 오답으로 ──────────────
PREP = """(wrongN) => {
  const A = window.__hanjaApp, s = A.examState();
  s.qs.forEach((q, i) => {
    if (q.arrange) s.ans[i] = { done: true, picked: q.arrange.answer.slice() };
    else if (q.pywrite) {
      const k = q.options.findIndex((o) => o.label === q.pywrite.word);
      s.ans[i] = { done: true, label: q.pywrite.word, pick: k < 0 ? 0 : k };
    } else s.ans[i] = { done: true, pick: q.correct };
  });
  const wrongIdx = [];
  for (let i = 0; i < s.qs.length && wrongIdx.length < wrongN; i++) {
    const q = s.qs[i];
    if (q.arrange || q.pywrite || q.write) continue;
    s.ans[i] = { done: true, pick: (q.correct + 1) % q.options.length };
    wrongIdx.push(i);
  }
  const items = wrongIdx.map((i) => {
    const q = s.qs[i], w = q.word || '';
    return { i, word: w, id: 'ex:hsk:' + w, mean: q.mean || '' };
  });
  /* 같은 회차에 같은 단어가 두 번 나오지 않는지 확인용 */
  return items;
}"""

SEED = """(seed) => {
  const A = window.__hanjaApp, now = Date.now();
  seed.reverse().forEach((x) => A.saveWrongDirect({
    id: x.id, mode: 'hsk', sub: 'word', src: x.word,
    prompt: x.word + '  (기존)', ask: '다음 단어의 뜻은?', correct: x.mean || '뜻',
    chosen: 'OLD', py: '', tts: x.word, at: 111, review: 1
  }));
  return A.wrongList().map((x) => ({ id: x.id, at: x.at, chosen: x.chosen }));
}"""

STORE_IDS = """() => {
  try { return JSON.parse(localStorage.getItem('hj.wrong') || '[]').map((x) => ({ id: x.id, src: x.src, at: x.at, chosen: x.chosen })); }
  catch (e) { return []; }
}"""


def dup_ids(items):
    seen, d = set(), []
    for x in items:
        if x['id'] in seen: d.append(x['id'])
        seen.add(x['id'])
    return d


# ── 단위 검사 (실제 함수에 직접) ────────────────────────────────────────────
UNIT_JS = """() => {
  const f = window.__hanjaApp && window.__hanjaApp.mergeWrongForExam;
  if (typeof f !== 'function') return { missing: true };
  const mk = (id, at) => ({ id: id, mode: 'hsk', src: id, at: at });
  const run = (add, existing, mr, ma) => {
    const r = f(add, existing, mr, ma);
    const seen = {}, dups = [];
    r.list.forEach((x) => { if (seen[x.id]) dups.push(x.id); seen[x.id] = 1; });
    return { keepIds: r.keep.map((x) => x.id), listIds: r.list.map((x) => x.id),
             ids: r.list.map((x) => x.id), ats: r.list.map((x) => x.at),
             saved: r.saved, dups: dups, len: r.list.length };
  };
  const existing = [mk('w21', 111), mk('w28', 111), mk('x1', 111), mk('x2', 111), mk('x3', 111)];
  const out = {};
  // 19건 (기존 w21과 같은 표제어 포함 → 새 항목으로 교체, 중복 없음)
  out.n19 = run(Array.from({length: 19}, (_, k) => mk(k === 0 ? 'w21' : 'n' + k, 222)), existing);
  // 20건
  out.n20 = run(Array.from({length: 20}, (_, k) => mk(k === 5 ? 'w21' : 'm' + k, 222)), existing);
  // 21건 — 21번째가 기존 w21과 같은 표제어 → keep(앞 20)에 없으므로 기존 w21 유지
  out.n21 = run(Array.from({length: 21}, (_, k) => mk(k === 20 ? 'w21' : 'p' + k, 222)), existing);
  // 한 회차 중복 표제어 — 같은 id가 여러 번 → 한 번만, 최대 20개
  const dupAdd = [mk('a', 222), mk('a', 222), mk('b', 222), mk('b', 222)];
  for (let k = 0; k < 25; k++) dupAdd.push(mk('q' + k, 222));
  out.dup = run(dupAdd, existing);
  // 전체 60건 상한 — 기존 55건 + 새 20건(기존 5건과 겹침) → 60건 유지
  const old55 = [];
  for (let k = 0; k < 55; k++) old55.push(mk('old' + k, 111));
  const new20 = [];
  for (let k = 0; k < 20; k++) new20.push(mk(k === 0 ? 'old0' : 'new' + k, 222));
  out.cap = run(new20, old55);
  return out;
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx, pg = newpage(browser)

    try:
        u = pg.evaluate(UNIT_JS)
        if u.get('missing'):
            chk('단위: mergeWrongForExam 노출', False, 'window.__hanjaApp.mergeWrongForExam 없음')
        else:
            n19, n20, n21 = u['n19'], u['n20'], u['n21']
            chk('단위 19건: keep 19 · 기존 w21 교체 · w28 보존 · 중복 0',
                n19['saved'] == 19 and len(n19['keepIds']) == 19 and n19['len'] == 23
                and n19['ids'].count('w21') == 1 and n19['ids'].count('w28') == 1
                and n19['ats'][n19['ids'].index('w21')] == 222 and not n19['dups'], n19)
            chk('단위 20건: keep 20 · 기존 w21 교체 · w28 보존 · 중복 0',
                n20['saved'] == 20 and len(n20['keepIds']) == 20 and n20['len'] == 24
                and n20['ids'].count('w21') == 1 and n20['ids'].count('w28') == 1
                and n20['ats'][n20['ids'].index('w21')] == 222 and not n20['dups'], n20)
            chk('단위 21건: keep 20 · 21번째 w21은 기존 항목 그대로 보존(중복 0)',
                n21['saved'] == 20 and len(n21['keepIds']) == 20 and n21['len'] == 25
                and n21['ids'].count('w21') == 1 and n21['ats'][n21['ids'].index('w21')] == 111
                and n21['ids'].count('w28') == 1 and not n21['dups']
                and all(k not in n21['keepIds'] for k in ['w21', 'w28']), n21)
            d = u['dup']
            chk('단위 중복 표제어: 같은 id는 한 번만 · keep 20 이하 · 목록 중복 0',
                d['saved'] == len(d['keepIds']) <= 20 and not d['dups']
                and d['keepIds'].count('a') == 1 and d['keepIds'].count('b') == 1, d)
            c = u['cap']
            chk('단위 60건 상한: 60건 유지 · 새 항목 앞쪽 · 중복 0 · 오래된 기록부터 밀림',
                c['len'] == 60 and not c['dups'] and c['ids'] == ['old0'] + ['new%d' % k for k in range(1, 20)] + ['old%d' % k for k in range(1, 41)]
                and c['ats'][0] == 222 and c['ids'].count('old0') == 1
                and 'old40' in c['ids'] and 'old41' not in c['ids'], c)
    except Exception as e:
        chk('단위 검사 실행', False, '%s\n%s' % (e, traceback.format_exc()[-400:]))

    # ── 브라우저 재현: HSK 3급 IBT 실제 제출 ────────────────────────────────
    def browser_case(wrong_n, label):
        ctx2, pg2 = newpage(browser)
        try:
            open_hsk3_ibt(pg2)
            items = pg2.evaluate(PREP, wrong_n)
            if len(items) < wrong_n:
                chk('%s: 문항 준비' % label, False, items)
                return
            # 기존 오답노트: 이번 회차에서 다시 틀리지 않을 단어(w28 역할) + 마지막 오답 단어(w21 역할)
            seed_last = items[-1]
            wrong_words = [x['word'] for x in items]
            others = pg2.evaluate("""(ws) => {
              const s = window.__hanjaApp.examState();
              const it = s.qs.find((q) => !q.arrange && q.word && ws.indexOf(q.word) < 0);
              return it ? { word: it.word, id: 'ex:hsk:' + it.word, mean: it.mean || '' } : null;
            }""", wrong_words)
            seed_ok = bool(others and seed_last['word'])
            ctx_seed = []
            if others: ctx_seed.append(others)
            if seed_last['word']: ctx_seed.append(seed_last)
            seeded = pg2.evaluate(SEED, ctx_seed) if ctx_seed else []
            pg2.evaluate("() => window.__hanjaApp.examSubmit(false)")
            pg2.wait_for_timeout(420)
            stored = pg2.evaluate(STORE_IDS)
            ids = [x['id'] for x in stored]
            new_keep = items[:20]
            keep_ids = [x['id'] for x in new_keep]
            expect_new = min(wrong_n, 20)
            if seed_ok:
                exp_len = expect_new + 2 - (1 if wrong_n <= 20 and seed_last['id'] in keep_ids else 0)
                if wrong_n <= 20:
                    # w21 역할은 keep에 들어가므로 기존 항목이 새 항목으로 교체된다
                    exp_len = expect_new + 1
                    ok_last = (ids.count(seed_last['id']) == 1 and
                               [x for x in stored if x['id'] == seed_last['id']][0]['at'] != 111)
                else:
                    # 21건: w21 역할은 keep 밖 → 기존 항목(at 111) 그대로 남아야 한다
                    exp_len = expect_new + 2
                    ok_last = (ids.count(seed_last['id']) == 1 and
                               [x for x in stored if x['id'] == seed_last['id']][0]['at'] == 111)
                ok = (len(stored) == exp_len and not dup_ids(stored)
                      and all(k in ids for k in keep_ids) and ok_last
                      and ids.count(others['id']) == 1
                      and all(x['chosen'] != 'OLD' for x in stored if x['id'] in keep_ids))
                detail = {'wrongN': wrong_n, 'stored': len(stored), 'expect': exp_len,
                          'dup': dup_ids(stored), 'seed_last': seed_last['id'],
                          'last_entry': [x for x in stored if x['id'] == seed_last['id']],
                          'keep_first_last': [keep_ids[0], keep_ids[-1]], 'others': others['id']}
                chk('%s: 실제 시험 제출 후 기존 오답 보존·새 오답 %d건 저장·중복 0' % (label, expect_new), ok, detail)
            else:
                chk('%s: 시드 단어 준비' % label, False, seed_last)
            if wrong_n == 21:
                pg2.screenshot(path=str(SHOTS / ('%s-hs32-result.png' % PREFIX)))
                pg2.evaluate("() => { const A = window.__hanjaApp; A.closeTrain(); A.setTab('wrong'); }")
                pg2.wait_for_timeout(300)
                pg2.screenshot(path=str(SHOTS / ('%s-hs32-wrongnote.png' % PREFIX)))
                summary = pg2.evaluate("() => ({ stat: (document.querySelector('#wStat')||{}).textContent, rows: document.querySelectorAll('#wList .witem').length })")
                results.append({'name': 'HS-32 오답노트 화면', 'ok': True, 'detail': summary})
        finally:
            ctx2.close()

    try:
        browser_case(19, 'HS-32 19건')
        browser_case(20, 'HS-32 20건')
        browser_case(21, 'HS-32 21건')
    except Exception as e:
        chk('브라우저 재현 실행', False, '%s\n%s' % (e, traceback.format_exc()[-500:]))

    chk('콘솔 오류 0건', len(errors) == 0, errors[:5])
    browser.close()

passed = sum(1 for r in results if r['ok'])
OUT.write_text(json.dumps({'passed': passed, 'total': len(results), 'errors': errors, 'results': results},
                          ensure_ascii=False, indent=2), encoding='utf-8')
print('\n%d/%d PASS -> %s' % (passed, len(results), OUT))
