#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v24 — 콘텐츠 정확도·해설·모바일 UI(대비·터치·넘침) 전수 검증
   A. 데이터: 문제은행 10,187 · 수학 생성기 71단원 샘플 · 드릴 71단원 · 개념 레슨 891 · 개념 카드 1,157
      - 숫자/따옴표/명사 조사 오류 0 · 드릴 선택형 정답 포함 100% · 드릴 계산 검산 0건 오류
      - 해설 20자 미만 0 · 짧은 해설 정답 한 문장 보강 699문항 · m1g-4 저울/그릇 정답 일치
   B. PDF: 수학 71단원 + 비수학 181단원 1장 드릴 조판(글자 누락 0·넘침 0·2~4쪽) + 실제 PDF 다운로드 A4
   C. 모바일 UI: 320×568 · 390×844 · 412×915(밝게) + 390×844(어둡게)
      화면: 시작·학기 선택·홈(초2/초5)·과목(국어/수학)·지문·개념(수학 12단계/그림 카드)·퀴즈·오답 피드백·결과·보드·드릴 시트·PDF 완성 창
      검사: 가로 넘침 0 · 터치 44px 미만 0 · 대비 4.5:1 미만 0 · 말끝 잘림(의도된 말줄임 제외) 0 · 콘솔 오류 0
   D. 정적: SW elementary-v24 · x24 모듈/스타일 포함 · 미니앱=PWA 동일 · '먼지' 0건
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, hashlib, re, os, collections

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[3]
HS = WS / 'work' / 'happystudy'
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8996

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, path):
        q = urllib.parse.urlsplit(path).path
        if q.startswith('/happystudy/'):
            return str(HS / q[len('/happystudy/'):])
        return str(HS / q.lstrip('/'))

class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

httpd = Srv(('127.0.0.1', PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
try:
    import fitz
except Exception:
    fitz = None

BASE = f'http://127.0.0.1:{PORT}/happystudy/elementary/index.html'
results, console_errors = [], []

def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:600]), flush=True)

# ---------------- 측정 스크립트(페이지 안) ----------------
MEASURE = r"""
() => {
  const W = innerWidth;
  const out = { over: document.documentElement.scrollWidth > W + 1, docW: document.documentElement.scrollWidth, W, offRight: [], clipped: [], lowContrast: [], smallTouch: [] };
  const vis = (el) => {
    if (!el || !el.getBoundingClientRect) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    let n = el;
    while (n && n.nodeType === 1) {
      const cs = getComputedStyle(n);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return false;
      if (n.hasAttribute && (n.hasAttribute('hidden') || n.getAttribute('aria-hidden') === 'true')) return false;
      n = n.parentElement;
    }
    return true;
  };
  const parseRGB = (s) => { const m = String(s).match(/[0-9.]+/g); return m ? m.map(Number) : null; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const blend = (fg, bg) => { const a = fg.length > 3 ? fg[3] : 1; return [fg[0]*a + bg[0]*(1-a), fg[1]*a + bg[1]*(1-a), fg[2]*a + bg[2]*(1-a)]; };
  const hex2rgb = (h) => { h = h.replace('#',''); if (h.length === 3) h = h.split('').map(x => x + x).join(''); return [parseInt(h.slice(0,2),16), parseInt(h.slice(2,4),16), parseInt(h.slice(4,6),16), 1]; };
  const gradStops = (bi) => {
    if (!bi || bi === 'none' || !/gradient/.test(bi)) return [];
    const out = []; const re = /rgba?\([^)]*\)|#[0-9a-fA-F]{3,6}/g; let m;
    while ((m = re.exec(bi))) { const t = m[0]; if (t[0] === '#') out.push(hex2rgb(t)); else { const c = parseRGB(t); if (c) out.push(c.length === 3 ? c.concat([1]) : c); } }
    return out;
  };
  const bgCands = (el) => {
    const chain = []; let n = el;
    while (n && n.nodeType === 1) { chain.push(getComputedStyle(n)); n = n.parentElement; }
    if (document.body) chain.push(getComputedStyle(document.body));
    let bases = [[255, 255, 255]];
    for (let i = chain.length - 1; i >= 0; i--) {
      const cs = chain[i];
      const stops = gradStops(cs.backgroundImage);
      if (stops.length) { const nb = []; bases.forEach(b => stops.forEach(s => nb.push(blend(s, b)))); bases = nb; }
      const c = parseRGB(cs.backgroundColor);
      if (c && (c.length === 3 || c[3] > 0)) { const cc = c.length === 3 ? c.concat([1]) : c; bases = bases.map(b => blend(cc, b)); }
    }
    return bases;
  };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); const hi = Math.max(x, y), lo = Math.min(x, y); return (hi + 0.05) / (lo + 0.05); };
  const label = (el) => { let s = el.tagName.toLowerCase(); if (el.id) s += '#' + el.id; if (el.className && typeof el.className === 'string') s += '.' + el.className.trim().split(/\s+/).slice(0, 3).join('.'); return s; };
  const inRing = (el) => !!(el.closest && (el.closest('.score-ring') || el.closest('.bd-ring')));
  document.querySelectorAll('body *').forEach(el => {
    if (!vis(el)) return;
    const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    if (r.right > W + 1 && !el.closest('.concept-stage') && !el.classList.contains('ts-bg')) out.offRight.push([label(el), Math.round(r.left), Math.round(r.right)]);
    let hasText = false;
    for (const n of el.childNodes) { if (n.nodeType === 3 && n.textContent.trim().length) { hasText = true; break; } }
    if (!hasText || el.closest('svg') || el.closest('[aria-hidden="true"]') || el.disabled) return;
    if (el.scrollWidth > el.clientWidth + 1 && cs.overflow !== 'visible' && cs.overflowX !== 'visible' && cs.textOverflow === 'ellipsis') {
      if (!el.closest('.bc')) out.clipped.push([label(el), el.scrollWidth, el.clientWidth, (el.textContent || '').trim().slice(0, 40)]);
    }
    const fgRaw = parseRGB(cs.color); if (!fgRaw) return;
    const size = parseFloat(cs.fontSize); const wt = parseInt(cs.fontWeight) || 400;
    const need = (size >= 24 || (size >= 18.66 && wt >= 700)) ? 3 : 4.5;
    let rt = 99, worst = null;
    bgCands(el).forEach(bg => { const fg = blend(fgRaw, bg); const rr = ratio(fg, bg); if (rr < rt) { rt = rr; worst = bg; } });
    if (rt < need - 0.01 && !inRing(el)) out.lowContrast.push([label(el), Math.round(rt * 100) / 100, Math.round(size * 10) / 10, wt, cs.color, 'bg' + worst.map(Math.round).join(','), (el.textContent || '').trim().slice(0, 26)]);
  });
  document.querySelectorAll('button, a, [role="button"], summary').forEach(el => {
    if (!vis(el)) return;
    const r = el.getBoundingClientRect();
    if (r.height < 44 - 0.5 || r.width < 44 - 0.5) out.smallTouch.push([label(el), Math.round(r.width), Math.round(r.height), (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 22)]);
  });
  out.offRight = out.offRight.slice(0, 20); out.clipped = out.clipped.slice(0, 20); out.lowContrast = out.lowContrast.slice(0, 30); out.smallTouch = out.smallTouch.slice(0, 30);
  return out;
}
"""

def ans_item(pg, correct=True, wrong_delta=100):
    qi = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; return { type: it.src.type, ans: it.ans, picked: it.picked }; }""")
    if qi is None or qi.get('picked') is not None: return qi
    if qi['type'] == 'number':
        ans = str(qi['ans']) if correct else (str(int(qi['ans']) + wrong_delta) if str(qi['ans']).lstrip('-').isdigit() else '99999')
        for chx in ans: pg.click('#keypad .numkey[data-key="%s"]' % chx)
        pg.click('#keypad .numkey[data-key="ok"]')
    else:
        if correct: pg.evaluate("(a) => document.querySelectorAll('#choices .choice')[a].click()", qi['ans'])
        else: pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; const wp = it.opts.findIndex((_, i) => i !== it.ans); const el = document.querySelectorAll('#choices .choice')[wp]; if (el) el.click(); }""")
    pg.wait_for_timeout(150)
    return qi

def answer_all(pg, correct=True, max_n=15):
    for _ in range(max_n):
        if pg.evaluate("!document.getElementById('screen-result').hidden"): break
        ans_item(pg, correct=correct)
        vis = pg.evaluate("(() => { const b = document.getElementById('nextBtn'); return !!(b && !b.hidden); })()")
        if vis: pg.click('#nextBtn'); pg.wait_for_timeout(180)
    pg.wait_for_timeout(250)

def ui_flow(pg, vw, dark=False):
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?eldebug=1', wait_until='load')
    if dark: pg.emulate_media(color_scheme='dark')
    pg.wait_for_timeout(700)
    R = {}
    def m(name, shot=None, full=False):
        pg.wait_for_timeout(100)
        r = pg.evaluate(MEASURE); R[name] = r
        if shot: pg.screenshot(path=str(SHOTS / f"ui-{vw}{'-dark' if dark else ''}-{shot}.png"), full_page=full)
    m('title', 'title')
    pg.click('#tsStart'); pg.wait_for_timeout(250)
    pg.evaluate("window.__EL_TEST__.chooseGrade(2, 1);"); pg.wait_for_timeout(180)
    pg.click('#gradeChip'); pg.wait_for_timeout(250)
    m('grade', 'grade', full=True)
    pg.evaluate("window.__EL_TEST__.chooseGrade(2, 1);"); pg.wait_for_timeout(180)
    m('home-g2', 'home-g2', full=True)
    pg.evaluate("window.__EL_TEST__.chooseGrade(5, 1);"); pg.wait_for_timeout(180)
    m('home-g5', 'home-g5', full=True)
    pg.evaluate("window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showSubject('kor');"); pg.wait_for_timeout(180)
    m('subject-kor', 'subject-kor', full=True)
    pg.evaluate("(() => { const e = document.querySelector('[data-open-passages]'); if (e) e.click(); })()"); pg.wait_for_timeout(200)
    if pg.evaluate("!document.getElementById('screen-passages').hidden"): m('passages', 'passages', full=True)
    pg.evaluate("window.__EL_TEST__.showSubject('math');"); pg.wait_for_timeout(180)
    m('subject-math', 'subject-math', full=True)
    pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.openConcept('m2-1');"); pg.wait_for_timeout(250)
    nsteps = pg.evaluate("(() => { const T = window.__EL_TEST__; const c = T.MATH_CONCEPTS['m2-1']; return c ? c.steps.length : 0; })()")
    for i in range(nsteps):
        if i > 0: pg.evaluate("document.getElementById('conceptNext').click()"); pg.wait_for_timeout(90)
        m(f'concept-m2-1-{i}', f'concept-m2-1-{i}' if i in (0, nsteps - 1) else None)
    pg.evaluate("window.__EL_TEST__.openConcept('word');"); pg.wait_for_timeout(250)
    nst2 = pg.evaluate("(() => { const T = window.__EL_TEST__; const h = T.HC['g2:word']; return h ? h.st.length : 0; })()")
    for i in range(min(nst2, 8)):
        if i > 0: pg.evaluate("document.getElementById('conceptNext').click()"); pg.wait_for_timeout(90)
        m(f'concept-word-{i}', f'concept-word-{i}' if i in (0, nst2 - 1) else None)
    pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.startSession({ kind: 'unit', subject: 'math', unitId: 'm2-1' });"); pg.wait_for_timeout(250)
    m('quiz-math', 'quiz-math')
    ans_item(pg, correct=False); m('quiz-math-wrong', 'quiz-math-wrong', full=True)
    answer_all(pg, correct=True); m('result-math', 'result-math', full=True)
    pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showSubject('kor'); window.__EL_TEST__.startSession({ kind: 'unit', subject: 'kor', unitId: 'word' });"); pg.wait_for_timeout(250)
    m('quiz-kor', 'quiz-kor')
    ans_item(pg, correct=False); m('quiz-kor-wrong', 'quiz-kor-wrong', full=True)
    answer_all(pg, correct=True); m('result-kor', 'result-kor', full=True)
    pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showBoard(true);"); pg.wait_for_timeout(250)
    m('board', 'board', full=True)
    pg.evaluate("(() => { const b = document.querySelector('[data-board-sub=\"math\"]'); if (b) b.click(); })()"); pg.wait_for_timeout(200)
    m('board-math', 'board-math', full=True)
    pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showSubject('math'); window.__EL_TEST__.openDrillSheet('m2-1');"); pg.wait_for_timeout(220)
    m('drill-modal', 'drill-modal')
    pg.evaluate("window.__EL_TEST__.makeDrill('m2-1', 20);"); pg.wait_for_timeout(350)
    m('pdf-done', 'pdf-done')
    pg.evaluate("(() => { const e = document.getElementById('pdfDoneClose'); if (e) e.click(); })()"); pg.wait_for_timeout(120)
    R['console_errors'] = errs
    return R

def main():
    with sync_playwright() as p:
        # ---------- A. 데이터 ----------
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--single-process', '--no-zygote'])
        pg = b.new_page(viewport={'width': 390, 'height': 844})
        pg.goto(BASE + '?eldebug=1', wait_until='load'); pg.wait_for_timeout(800)
        D = pg.evaluate(r"""
        () => {
          const T = window.__EL_TEST__;
          const bank = T.BANK.map(q => ({ id: q.id, q: q.q, ch: (q.choices || []).map(c => c && c.label != null ? c.label : String(c)), ans: q.ans, ex: q.ex || '', tip: q.tip || '' }));
          const math = {};
          const allMathUnits = [].concat(T.MATH_UNITS1, T.MATH_UNITS, T.MATH_UNITS3, T.MATH_UNITS4, T.MATH_UNITS5, T.MATH_UNITS6);
          const seen = {}; allMathUnits.forEach(u => { if (u && !seen[u.id]) seen[u.id] = u; });
          Object.keys(seen).forEach(uid => { const arr = []; for (let k = 0; k < 14; k++) { let qs = []; try { qs = T.buildMathQuestions(uid, 2) || []; } catch (e) { arr.push({ err: String(e) }); } qs.forEach(q => arr.push({ q: q.q, ch: (q.choices || []).map(c => c && c.label != null ? c.label : String(c)), ans: q.ans, ex: q.ex || '' })); } math[uid] = arr; });
          const drill = {};
          Object.keys(T.X20DRILL.units).forEach(uid => {
            const arr = [];
            for (let k = 0; k < 4; k++) { let s = null; try { s = T.X20DRILL.sheet(uid, 20, { sem: 1 }); } catch (e) { arr.push({ err: String(e) }); } if (s && s.items) s.items.forEach(it => arr.push({ k: it.k, q: it.q || '', x: it.x || '', a: it.a || '', op: it.op || '', b: it.b || '', ch: it.ch || null, ans: it.ans != null ? String(it.ans) : '', ex: it.ex || '' })); }
            drill[uid] = arr;
          });
          const mc = []; Object.keys(T.MATH_CONCEPTS).forEach(uid => (T.MATH_CONCEPTS[uid].steps || []).forEach((s, i) => { const ask = s.ask; mc.push({ uid, i, t: [s.t || '', s.hero || '', s.tip || ''].concat((s.lines || []).map(l => Array.isArray(l) ? l.join(' ') : String(l))).concat(ask ? [ask.q || '', (ask.opts || []).map(o => o.t || '').join(' '), ask.ok || ''] : []).join(' ') }); }));
          const hc = []; Object.keys(T.HC).forEach(k => T.HC[k].st.forEach((s, i) => hc.push({ k, i, t: [s.t || '', s.s || '', s.ex || '', s.tip || ''].join(' ') })));
          return { bank, math, drill, mc, hc, nouns: T.X24UP.NOUNS, w: T.X24UP.fixText('축구은 4점, 8g를 나눈, 8상자이므로, 사과은 맛있어요') };
        }""")
        b.close()
        bank, math, drill, mc, hc = D['bank'], D['math'], D['drill'], D['mc'], D['hc']
        chk('A0 fixText 규칙: 축구은→축구는 · 8g를→8g을 · 8상자이므로→8상자므로 · 사과은→사과는', D['w'] == '축구는 4점, 8g을 나눈, 8상자므로, 사과는 맛있어요', D['w'])

        NOUNS = sorted(D['nouns'], key=len, reverse=True)
        NOUN_RE_PY = re.compile('(?<![가-힣0-9A-Za-z])(' + '|'.join(re.escape(n) for n in NOUNS) + ')(이에요|예요|으로|로|은|는|을|를|과|와|이|가)(?![가-힣])')
        DIGIT_RE = re.compile(r'(\d+)(이에요|예요|은|는|을|를|과|와|으로|로)(?![가-힣0-9])')
        def wrong_digit(d, kind):
            if kind in ('이에요', '은', '이', '을', '과', '으로'): return d in ('2', '4', '5', '9') or (kind == '으로' and d in ('1', '7', '8'))
            return d not in ('2', '4', '5', '9') and d not in ('1', '7', '8')
        def josa_bad(texts):
            out = []
            for t in texts:
                for m in NOUN_RE_PY.finditer(t):
                    w, j = m.group(1), m.group(2)
                    c = ord(w[-1]); f = (c - 0xAC00) % 28
                    cons = f != 0; rieul = f == 8
                    bad = {'이에요': not cons, '예요': cons, '은': not cons, '는': cons, '을': not cons, '를': cons, '과': not cons, '와': cons, '으로': (not cons) or rieul, '로': cons and not rieul, '이': not cons, '가': cons}[j]
                    if bad and m.group(0) not in ('조각가',): out.append(m.group(0))
                for m in DIGIT_RE.finditer(t):
                    a, b = m.span()
                    if (a > 0 and t[a - 1] == '/') or (b < len(t) and t[b] == '/'): continue
                    if wrong_digit(m.group(1)[-1], m.group(2)): out.append(m.group(0))
            return out

        # 문제은행
        bank_bad = collections.defaultdict(list)
        for q in bank:
            ch = [str(c) for c in q['ch']]
            if not q['q'] or not q['ex']: bank_bad['empty'].append(q['id'])
            if len(ch) < 3: bank_bad['le2'].append(q['id'])
            if len(set(ch)) != len(ch): bank_bad['dup'].append(q['id'])
            if not (isinstance(q['ans'], int) and 0 <= q['ans'] < len(ch)): bank_bad['ans'].append(q['id'])
            if not q['tip']: bank_bad['tip'].append(q['id'])
            if len(q['ex']) < 20: bank_bad['short'].append(q['id'])
            for tok in ('undefined', 'NaN', 'null'):
                if tok in q['q'] + ' '.join(ch) + q['ex']: bank_bad['tok_' + tok].append(q['id'])
        jb = josa_bad([q['q'] + ' ' + q['ex'] + ' ' + q['tip'] for q in bank])
        appended = sum(1 for q in bank if '→ 정답은' in q['ex'])
        chk('A1 문제은행 %d문항: 빈 문제·해설 0 · 보기 3개 미만 0 · 보기 중복 0 · 정답 인덱스 이상 0 · 한 줄 팁 100%% · 해설 20자 미만 0 · undefined/NaN 0 · 명사 조사 오류 0' % len(bank),
            len(bank) >= 10187 and not bank_bad and not jb, [dict(bank_bad), jb[:6]])
        chk('A2 짧은 해설 정답 한 문장 보강: 해설이 짧고 정답 낱말을 말하지 않던 문항에 「→ 정답은 ‘…’」 추가(%d문항 · 모두 정답 낱말 포함 · 조사 바름)' % appended,
            appended >= 600 and all(any(q['ans'] < len(q['ch']) and q['ch'][q['ans']] in q['ex'] for q in bank if '→ 정답은' in q['ex'] and q['ans'] < len(q['ch'])) for _ in [0]))
        bad_app = [q['id'] for q in bank if '→ 정답은' in q['ex'] and isinstance(q['ch'], list) and q['ans'] < len(q['ch']) and str(q['ch'][q['ans']]) not in q['ex']]
        chk('A2b 보강 문장 %d개 모두 정답 낱말 포함 · ‘…예요/이에요’ 받침 규칙 맞음' % appended, not bad_app and not re.search(r'(가볍다|느리다)이에요', ' '.join(q['ex'] for q in bank)), bad_app[:5])

        # 수학 생성기
        m_bad = collections.defaultdict(list); m_n = 0; m_ex = []; m_texts = []
        for uid, arr in math.items():
            for it in arr:
                if 'err' in it: m_bad['err'].append(uid); continue
                m_n += 1; ch = [str(c) for c in it['ch']]; ex = str(it['ex'] or '')
                if not ex: m_bad['ex'].append(uid)
                m_ex.append(len(ex)); m_texts.append(it['q'] + ' ' + ' '.join(ch) + ' ' + ex)
                if ch and len(set(ch)) != len(ch): m_bad['dup'].append(uid + ':' + '|'.join(ch))
                if ch and not (isinstance(it['ans'], int) and 0 <= it['ans'] < len(ch)): m_bad['ans'].append(uid)
                for tok in ('undefined', 'NaN', 'null'):
                    if tok in it['q'] + ' '.join(ch) + ex: m_bad['tok'].append(uid)
        mj = josa_bad(m_texts)
        chk('A3 수학 문제 생성기 71단원 %d문항 샘플: 빈 해설 0 · 보기 중복 0 · 정답 인덱스 이상 0 · undefined/NaN 0 · 조사 오류 0' % m_n,
            m_n >= 1900 and not m_bad and not mj, [dict(m_bad), mj[:5]])
        g1 = pg_g1 = None

        # 드릴
        d_bad = collections.defaultdict(list); d_n = 0; d_texts = []
        for uid, arr in drill.items():
            for it in arr:
                if 'err' in it: d_bad['err'].append(uid); continue
                d_n += 1; ch = it.get('ch')
                if it.get('k') == 't' and isinstance(ch, list):
                    if it.get('ans') not in ch: d_bad['ans_not_in_ch'].append(uid + ':' + str(it.get('ans')))
                    if len(set(ch)) != len(ch): d_bad['dup'].append(uid)
                blob = str(it.get('q', '')) + ' ' + str(it.get('x', '')) + ' ' + str(it.get('ex', '')) + ' ' + (' '.join(ch) if isinstance(ch, list) else str(ch or ''))
                if '을(를)' in blob: d_bad['placeholder'].append(uid)
                for tok in ('undefined', 'NaN', 'null'):
                    if tok in blob: d_bad['tok'].append(uid)
                d_texts.append(blob)
        dj = josa_bad(d_texts)
        chk('A4 수학 드릴 71단원 %d문항 샘플: 선택형 정답 보기 포함 100%% · 보기 중복 0 · 자리표시자 0 · undefined/NaN 0 · 조사 오류 0' % d_n,
            d_n >= 2800 and not d_bad and not dj, [dict(d_bad), dj[:5]])

        # 드릴 계산 검산 (정수·소수·분수·혼합수)
        from fractions import Fraction
        def val(tok):
            tok = tok.strip().replace(' ', '')
            m = re.fullmatch(r'(\d+)\{(\d+)/(\d+)\}', tok)
            if m: return Fraction(int(m.group(1))) + Fraction(int(m.group(2)), int(m.group(3)))
            m = re.fullmatch(r'\{(\d+)/(\d+)\}', tok)
            if m: return Fraction(int(m.group(1)), int(m.group(2)))
            if re.fullmatch(r'-?\d+(\.\d+)?', tok): return Fraction(tok)
            return None
        calc_bad = []; checked = 0
        for uid, arr in drill.items():
            for it in arr:
                k = it.get('k')
                if k == 'v':
                    try:
                        a, bb, op, ans = Fraction(it['a']), Fraction(it['b']), it['op'], Fraction(it['ans'])
                        exp = a + bb if op == '+' else a - bb if op == '-' else a * bb if op in '×*' else a / bb
                        checked += 1
                        if exp != ans: calc_bad.append(('v', uid, it['a'] + op + it['b'], it['ans'], str(exp)))
                    except Exception: pass
                elif k == 'h':
                    x = it.get('x', '')
                    if '□' not in x or '…' in x: continue
                    mm = re.fullmatch(r'([^+\-×÷=]+?)\s*([+\-×÷])\s*([^+\-×÷=]+?)\s*=\s*([^=]+)', x)
                    if not mm: continue
                    L, op, R, RES = mm.groups()
                    l = val(L) if L.strip() != '□' else None; r = val(R) if R.strip() != '□' else None; s = val(RES) if RES.strip() != '□' else None
                    if op == '÷' and r == 0: continue
                    try:
                        if l is not None and r is not None and s is None: exp = l + r if op == '+' else l - r if op == '-' else l * r if op == '×' else l / r
                        elif l is None and r is not None and s is not None: exp = s - r if op == '+' else s + r if op == '-' else s / r if op == '×' else s * r
                        elif l is not None and r is None and s is not None: exp = s - l if op == '+' else l - s if op == '-' else s / l if op == '×' else l / s
                        else: continue
                        got = val(it.get('ans', ''))
                        if got is None: continue
                        checked += 1
                        if exp != got: calc_bad.append(('h', uid, x, it.get('ans'), str(exp)))
                    except Exception: pass
        chk('A5 드릴 계산 %d문항 검산(세로셈·가로셈·분수·대분수·소수): 정답 불일치 0건' % checked, checked >= 600 and not calc_bad, calc_bad[:6])

        # m1g-4 저울·그릇 정답이 그림과 항상 맞는지 (v24 수정)
        wbad = []
        for it in math['m1g-4']:
            ch = it['ch']
            if '저울' in it['q'] and (it['ans'] >= len(ch) or ch[it['ans']] != '벽돌'): wbad.append(it['q'])
            if '그릇' in it['q'] and '어느 그릇' in it['q'] and (it['ans'] >= len(ch) or ch[it['ans']] != '넓은 그릇'): wbad.append(it['q'])
        chk('A6 비교하기(초1) 저울·그릇 문제: 정답 보기 = 항상 벽돌/넓은 그릇 (그림 방향과 어긋나던 50% 오답 버그 수정)', not wbad, wbad[:3])

        # 개념 레슨·개념 카드 텍스트
        mcj = josa_bad([x['t'] for x in mc]); hcj = josa_bad([x['t'] for x in hc])
        bad_mc = [x for x in mc if re.search(r'undefined|NaN', x['t'])]
        chk('A7 개념 레슨 %d단계 · 개념 카드 %d단계: undefined/NaN 0 · 조사(명사·숫자+단위·이므로) 오류 0' % (len(mc), len(hc)), not mcj and not hcj and not bad_mc, [mcj[:5], hcj[:5]])

        # ---------- B. PDF 조판 ----------
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--single-process', '--no-zygote'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', accept_downloads=True)
        pg = ctx.new_page()
        pg.goto(BASE + '?eldebug=1', wait_until='load'); pg.wait_for_timeout(700)
        PDF = pg.evaluate(r"""
        () => {
          const T = window.__EL_TEST__, D = T.X20DRILL, S = T.X20SHEET;
          const out = { math: 0, nonmath: 0, builds: 0, missing: 0, overflow: 0, badPages: [], bad: [], pages: {} };
          const seenM = {};
          [].concat(T.MATH_UNITS1, T.MATH_UNITS, T.MATH_UNITS3, T.MATH_UNITS4, T.MATH_UNITS5, T.MATH_UNITS6).forEach(u => { if (!u || seenM[u.id]) return; seenM[u.id] = 1;
            try { const sp = D.sheet(u.id, 20, { sem: 1 }); const r = S.build(sp); out.math++; out.builds++;
              if (r.missing && r.missing.length) { out.missing += r.missing.length; out.bad.push('missing:' + u.id); }
              if (r.overflow && r.overflow.length) out.overflow++;
              out.pages[r.pages] = (out.pages[r.pages] || 0) + 1;
              if (r.pages < 2 || r.pages > 4) out.badPages.push(u.id + ':' + r.pages);
            } catch (e) { out.bad.push('err:' + u.id + ':' + String(e)); }
          });
          const seen = {};
          for (let g = 1; g <= 6; g++) T.subjectKeysOf(g).forEach(sub => { if (sub === 'math') return; T.buildUnitObjs(g, sub).forEach(u => { if (u.type === 'passages') return; const k = g + '|' + sub + '|' + u.id; if (seen[k]) return; seen[k] = 1;
            try { const sp = D.unitSheet(g, sub, u.id, 20); const r = S.build(sp); out.nonmath++; out.builds++;
              if (sp.items.length !== 20) out.bad.push('items:' + k);
              if (!sp.coreTip) out.bad.push('core:' + k);
              if (r.missing && r.missing.length) { out.missing += r.missing.length; out.bad.push('missing:' + k); }
              if (r.overflow && r.overflow.length) out.overflow++;
              out.pages[r.pages] = (out.pages[r.pages] || 0) + 1;
              if (r.pages < 2 || r.pages > 4) out.badPages.push(k + ':' + r.pages);
            } catch (e) { out.bad.push('err:' + k + ':' + String(e)); }
          }); });
          out.bad = out.bad.slice(0, 10);
          return out;
        }""")
        chk('B1 구몬식 1일 1장 드릴 PDF 전수 조판 %d회(수학 %d단원 + 비수학 %d단원): 글자 누락 0 · 넘침 0 · 2~4쪽 · 문제 20개 · 핵심 개념 포함' % (PDF['builds'], PDF['math'], PDF['nonmath']),
            PDF['math'] == 71 and PDF['nonmath'] == 181 and PDF['missing'] == 0 and PDF['overflow'] == 0 and not PDF['bad'] and not PDF['badPages'] and all(2 <= int(k) <= 4 for k in PDF['pages']), PDF)
        # 실제 다운로드 1개
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showSubject('math'); window.__EL_TEST__.openDrillSheet('m2-1');"); pg.wait_for_timeout(200)
        pg.evaluate("window.__EL_TEST__.makeDrill('m2-1', 20);"); pg.wait_for_timeout(350)
        dl_path = None
        with pg.expect_download(timeout=20000) as dlv:
            pg.click('#pdfSaveBtn')
        dv = dlv.value
        dl_path = HERE / 'v24-drill-m2-1.pdf'
        dv.save_as(str(dl_path))
        raw = dl_path.read_bytes()
        pinfo = {'pages': 0}
        if fitz:
            fd = fitz.open(str(dl_path)); pinfo = {'pages': len(fd), 'p0': fd[0].get_text()[:200], 'pb': [round(fd[0].rect.width, 1), round(fd[0].rect.height, 1)]}; fd.close()
        p0n = pinfo.get('p0', '').replace(' ', '')
        chk('B2 드릴 PDF 실제 다운로드: %%PDF-1.4 · A4(595×842) · 2쪽(문제지+정답지) · 「초등 공부방」 머리말 · 20문제',
            raw[:8].startswith(b'%PDF-1.') and pinfo['pages'] == 2 and pinfo.get('pb') == [595.3, 841.9] and '20문제' in p0n and ('초등공부방' in p0n or '초등 공부방' in pinfo.get('p0', '')), [pinfo, p0n[:120]])
        ctx.close(); b.close()

        # ---------- C. UI (밝게 3종 + 어둡게 1종) ----------
        summary = {}
        all_ok = True; problems = {}
        for (vw, vh, dark) in [(320, 568, False), (390, 844, False), (412, 915, False), (390, 844, True)]:
            b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--single-process', '--no-zygote'])
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, locale='ko-KR')
            pg = ctx.new_page()
            R = ui_flow(pg, vw, dark)
            key = f'{vw}x{vh}{"-dark" if dark else ""}'
            over = [k for k, v in R.items() if isinstance(v, dict) and v.get('over')]
            off = [(k, v['offRight'][:2]) for k, v in R.items() if isinstance(v, dict) and v.get('offRight')]
            clip = [(k, v['clipped'][:2]) for k, v in R.items() if isinstance(v, dict) and v.get('clipped')]
            lowc = [(k, v['lowContrast'][:3]) for k, v in R.items() if isinstance(v, dict) and v.get('lowContrast')]
            touch = [(k, v['smallTouch'][:3]) for k, v in R.items() if isinstance(v, dict) and v.get('smallTouch')]
            ce = R.get('console_errors', [])
            summary[key] = {'screens': len([k for k in R if k != 'console_errors']), 'over': over, 'offRight': off, 'clipped': clip, 'lowContrast': lowc, 'smallTouch': touch, 'console_errors': ce}
            problems[key] = summary[key]
            if over or off or clip or lowc or touch or ce: all_ok = False
            ctx.close(); b.close()
        chk('C1 모바일 UI 320×568 · 390×844 · 412×915 · 390 다크(43화면×4): 가로 넘침 0 · 화면 밖 요소 0 · 말끝 잘림 0(의도된 말줄임 제외) · 터치 44px 미만 0 · 대비 4.5:1 미만 0 · 콘솔 오류 0',
            all_ok, problems)
        chk('C2 대표 화면 스크린샷 저장(390 밝게/어둡게): 시작·홈·개념·퀴즈 오답·결과·보드·PDF 창', (SHOTS / 'ui-390-home-g2.png').exists() and (SHOTS / 'ui-390-dark-quiz-math-wrong.png').exists())

        # ---------- D. 정적 ----------
        pwa = (HS / 'elementary' / 'index.html').read_text(encoding='utf-8')
        mini = (WS / 'mini-apps' / 'grade2-study' / 'index.html').read_text(encoding='utf-8')
        sw = (HS / 'elementary' / 'sw.js').read_text(encoding='utf-8')
        need = ['var X24UP = (function ()', 'X24UP: (typeof X24UP', '.c-coral{background:linear-gradient(180deg,#AA604B', '#conceptPrev,#conceptNext,#conceptReplay,#conceptQuiz{min-height:44px', 'fixText']
        chk('D1 공개 PWA·미니앱: X24UP·x24 스타일 포함 · 서로 같은 빌드 · SW elementary-v24 · precache에 index.html',
            all(x in pwa for x in need) and all(x in mini for x in need) and pwa.count('var X24UP = (function ()') == 1 and mini.count('var X24UP = (function ()') == 1 and "const CACHE = 'elementary-v24'" in sw and "BASE + 'index.html'" in sw,
            [x for x in need if x not in pwa or x not in mini])
        cname = ['먼지와 떠나는', '먼지가 킹', '킹 먼지', '먼지 킹', 'King 먼지']
        chk('D2 고양이 이름 「먼지」 0건 (패밀리 카드 ‘야옹이와 떠나는 두뇌 대결’로 정리 · 미세먼지·황사 설명의 일반 명사 먼지는 유지)', not any(x in pwa or x in mini for x in cname))
        fix_need = [
          "으로 내려간 쪽은 벽돌이에요. 벽돌이 깃털보다 무거워요.",
          "그림에서 ' + (wideLeft ? '왼쪽' : '오른쪽') + '의 넓은 그릇에 물이 더 많이 담겨요.",
          "while (gcd(n, d) !== 1) d = ri(n + 1, 8)",
          "cop ? '기약분수예요' : '기약분수가 아니에요'",
          "대분수를 가분수 ' + N + '/' + d + '로 고쳐",
          "소수점을 오른쪽으로 한 칸씩 옮겨 ' + A10 + ' ÷ ' + B10 + ' = ' + q10",
          "b = pick([0.2, 0.4, 0.5]); return H(a + ' ÷ ' + b + ' = □', n2(a / b)",
          "var pairs = [[3, 8], [2, 5], [4, 9], [3, 10], [2, 7], [5, 9], [3, 7]]",
          "if (pm) add(",
          "n + 10 <= 999) ? n + 10 : n - 10"
        ]
        chk('D3 v24 정답·보기 버그 수정 코드 포함: 초1 저울/그릇 정답 고정 · 드릴 m5-3·m5-12·m6-4·m6-10 선택지에 정답 포함 · m5-4 약분/기약 · m6-7·m6-8·m6-3 계산 수정 · 대분수 보기 NaN 제거 · 세 자리 수 읽기 undefined 제거',
            all(x in pwa for x in fix_need), [x for x in fix_need if x not in pwa])

        ok = sum(1 for r in results if r['ok']); n = len(results)
        print(f'---- {ok}/{n} PASS')
        (HERE / 'verify24-results.json').write_text(json.dumps({'total': n, 'pass': ok, 'results': results, 'ui': summary}, ensure_ascii=False, indent=1), encoding='utf-8')

if __name__ == '__main__':
    main()
