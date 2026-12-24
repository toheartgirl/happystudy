#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v24 — 모바일 UI 전수 감사 (320×568 · 390×844 · 412×915)
   화면: 시작 · 학기 선택 · 홈(초2/초5) · 과목(국어/수학) · 지문 · 개념(수학 전 단계/비수학) · 퀴즈·오답 피드백 · 결과 · 보드 · 드릴 시트 · PDF 완성 창
   측정: 가로 넘침 · 글자 잘림 · 대비 4.5:1 미만 · 터치 44px 미만 · 요소가 화면 밖으로 나감
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parent.parent
HS = WS / 'work' / 'happystudy'
OUT = HERE / 'ui24'
OUT.mkdir(exist_ok=True)
PORT = 8975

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

MEASURE = r"""
() => {
  const W = innerWidth;
  const out = { over: document.documentElement.scrollWidth > W + 1, docW: document.documentElement.scrollWidth, W,
                offRight: [], clipped: [], lowContrast: [], smallTouch: [] };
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
    if (!bi || bi === 'none') return [];
    const out = [];
    const re = /rgba?\([^)]*\)|#[0-9a-fA-F]{3,6}/g; let m;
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
  const label = (el) => {
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id;
    if (el.className && typeof el.className === 'string') s += '.' + el.className.trim().split(/\s+/).slice(0, 3).join('.');
    return s;
  };
  const all = document.querySelectorAll('body *');
  const seenOff = {};
  all.forEach(el => {
    if (!vis(el)) return;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    // 화면 밖 오른쪽
    if (r.right > W + 1 && el.closest('.concept-stage') === null) {
      const key = label(el);
      if (!seenOff[key]) { seenOff[key] = 1; out.offRight.push([key, Math.round(r.left), Math.round(r.right), Math.round(r.width)]); }
    }
    // 직접 글자 노드가 있는 요소만 글자 검사
    let hasText = false;
    for (const n of el.childNodes) { if (n.nodeType === 3 && n.textContent.trim().length) { hasText = true; break; } }
    if (!hasText) return;
    if (el.closest('svg')) return;
    if (el.closest('[aria-hidden="true"]')) return;
    if (el.disabled) return;
    // 잘림
    if (el.scrollWidth > el.clientWidth + 1 && cs.overflow !== 'visible' && cs.overflowX !== 'visible' && cs.textOverflow === 'ellipsis') {
      out.clipped.push([label(el), el.scrollWidth, el.clientWidth, (el.textContent || '').trim().slice(0, 40)]);
    }
    // 대비
    const fgRaw = parseRGB(cs.color); if (!fgRaw) return;
    const cands = bgCands(el);
    const size = parseFloat(cs.fontSize); const wt = parseInt(cs.fontWeight) || 400;
    const large = size >= 24 || (size >= 18.66 && wt >= 700);
    const need = large ? 3 : 4.5;
    let rt = 99, worst = null;
    cands.forEach(bg => { const fg = blend(fgRaw, bg); const r = ratio(fg, bg); if (r < rt) { rt = r; worst = bg; } });
    if (rt < need - 0.01) {
      out.lowContrast.push([label(el), Math.round(rt * 100) / 100, Math.round(size * 10) / 10, wt, cs.color, 'bg' + worst.map(Math.round).join(','), (el.textContent || '').trim().slice(0, 30)]);
    }
  });
  // 터치
  document.querySelectorAll('button, a, [role="button"], summary, select, input[type="checkbox"], input[type="radio"]').forEach(el => {
    if (!vis(el)) return;
    const r = el.getBoundingClientRect();
    if (r.height < 44 - 0.5 || r.width < 44 - 0.5) out.smallTouch.push([label(el), Math.round(r.width), Math.round(r.height), (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 24)]);
  });
  out.offRight = out.offRight.slice(0, 20); out.clipped = out.clipped.slice(0, 20); out.lowContrast = out.lowContrast.slice(0, 40); out.smallTouch = out.smallTouch.slice(0, 30);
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
    pg.wait_for_timeout(180)
    return qi

def answer_all(pg, correct=True, max_n=15):
    for _ in range(max_n):
        if pg.evaluate("!document.getElementById('screen-result').hidden"): break
        ans_item(pg, correct=correct)
        vis = pg.evaluate("(() => { const b = document.getElementById('nextBtn'); return !!(b && !b.hidden); })()")
        if vis: pg.click('#nextBtn'); pg.wait_for_timeout(200)
    pg.wait_for_timeout(300)

def main():
    viewports = [(320, 568), (390, 844), (412, 915)]
    import os
    if os.environ.get('VPS'):
        viewports = [tuple(int(x) for x in v.split('x')) for v in os.environ['VPS'].split(',')]
    report = {}
    with sync_playwright() as p:
        for (vw, vh) in viewports:
            b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--single-process', '--no-zygote'])
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, locale='ko-KR', accept_downloads=True)
            pg = ctx.new_page()
            errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(f'http://127.0.0.1:{PORT}/happystudy/elementary/index.html?eldebug=1', wait_until='load')
            if os.environ.get('DARK'):
                pg.emulate_media(color_scheme='dark')
            pg.wait_for_timeout(700)
            R = {}
            def m(name, shot=None, full=False):
                pg.wait_for_timeout(120)
                r = pg.evaluate(MEASURE)
                R[name] = r
                if shot: pg.screenshot(path=str(OUT / f'{vw}-{shot}.png'), full_page=full)
                flags = []
                if r['over']: flags.append(f"OVER dW={r['docW']}")
                if r['offRight']: flags.append(f"offRight={len(r['offRight'])}")
                if r['clipped']: flags.append(f"clipped={len(r['clipped'])}")
                if r['lowContrast']: flags.append(f"contrast={len(r['lowContrast'])}")
                if r['smallTouch']: flags.append(f"touch={len(r['smallTouch'])}")
                print(f'[{vw}] {name}: ' + (', '.join(flags) if flags else 'clean'), flush=True)
            m('title', 'title')
            # 학기 선택
            pg.click('#tsStart'); pg.wait_for_timeout(300)
            pg.evaluate("window.__EL_TEST__.chooseGrade(2, 1);"); pg.wait_for_timeout(200)
            pg.click('#gradeChip'); pg.wait_for_timeout(300)
            m('grade', 'grade', full=True)
            # 홈 초2 1학기
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1);")
            pg.wait_for_timeout(250)
            m('home-g2', 'home-g2', full=True)
            pg.evaluate("window.__EL_TEST__.chooseGrade(5, 1);"); pg.wait_for_timeout(250)
            m('home-g5', 'home-g5', full=True)
            # 과목
            pg.evaluate("window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showSubject('kor');"); pg.wait_for_timeout(250)
            m('subject-kor', 'subject-kor', full=True)
            pg.evaluate("window.__EL_TEST__.showSubject('math');"); pg.wait_for_timeout(250)
            m('subject-math', 'subject-math', full=True)
            # 지문
            pg.evaluate("window.__EL_TEST__.showSubject('kor');"); pg.wait_for_timeout(200)
            pg.evaluate("(() => { const e = document.querySelector('[data-open-passages]'); if (e) e.click(); })()"); pg.wait_for_timeout(250)
            if pg.evaluate("!document.getElementById('screen-passages').hidden"): m('passages', 'passages', full=True)
            # 개념 — 수학 m2-1 전 단계
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.openConcept('m2-1');"); pg.wait_for_timeout(300)
            nsteps = pg.evaluate("(() => { const T = window.__EL_TEST__; const c = T.MATH_CONCEPTS['m2-1']; return c ? c.steps.length : 0; })()")
            for i in range(nsteps):
                if i > 0:
                    pg.evaluate("document.getElementById('conceptNext').click()"); pg.wait_for_timeout(120)
                m(f'concept-m2-1-{i}', f'concept-m2-1-{i}' if i in (0, 1, nsteps - 1) else None)
            # 개념 — 비수학 (초2 국어 단어)
            pg.evaluate("window.__EL_TEST__.openConcept('word');"); pg.wait_for_timeout(300)
            nst2 = pg.evaluate("(() => { const T = window.__EL_TEST__; const h = T.HC['g2:word']; return h ? h.st.length : 0; })()")
            for i in range(min(nst2, 8)):
                if i > 0: pg.evaluate("document.getElementById('conceptNext').click()"); pg.wait_for_timeout(120)
                m(f'concept-word-{i}', f'concept-word-{i}' if i in (0, nst2 - 1) else None)
            # 퀴즈 수학 + 오답 피드백
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.startSession({ kind: 'unit', subject: 'math', unitId: 'm2-1' });"); pg.wait_for_timeout(300)
            m('quiz-math', 'quiz-math')
            ans_item(pg, correct=False)
            m('quiz-math-wrong', 'quiz-math-wrong', full=True)
            answer_all(pg, correct=True)
            m('result-math', 'result-math', full=True)
            # 퀴즈 국어 + 오답
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showSubject('kor'); window.__EL_TEST__.startSession({ kind: 'unit', subject: 'kor', unitId: 'word' });"); pg.wait_for_timeout(300)
            m('quiz-kor', 'quiz-kor')
            ans_item(pg, correct=False)
            m('quiz-kor-wrong', 'quiz-kor-wrong', full=True)
            answer_all(pg, correct=True)
            m('result-kor', 'result-kor', full=True)
            # 보드
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showBoard(true);"); pg.wait_for_timeout(300)
            m('board', 'board', full=True)
            pg.evaluate("(() => { const b = document.querySelector('[data-board-sub=\"math\"]'); if (b) b.click(); })()"); pg.wait_for_timeout(250)
            m('board-math', 'board-math', full=True)
            # 드릴 시트 · PDF 완성 창
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showSubject('math'); window.__EL_TEST__.openDrillSheet('m2-1');"); pg.wait_for_timeout(250)
            m('drill-modal', 'drill-modal')
            pg.evaluate("window.__EL_TEST__.makeDrill('m2-1', 20);"); pg.wait_for_timeout(400)
            m('pdf-done', 'pdf-done')
            pg.evaluate("(() => { const e = document.getElementById('pdfDoneClose'); if (e) e.click(); })()"); pg.wait_for_timeout(150)
            R['console_errors'] = errs
            print(f'[{vw}] console errors: {len(errs)}', errs[:3], flush=True)
            report[f'{vw}x{vh}'] = R
            (OUT / (('ui24-dark-' if os.environ.get('DARK') else 'ui24-') + f'{vw}.json')).write_text(json.dumps(R, ensure_ascii=False), encoding='utf-8')
            ctx.close(); b.close()

if __name__ == '__main__':
    main()
