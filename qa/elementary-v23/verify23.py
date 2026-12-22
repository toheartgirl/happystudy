#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v23 — 정복률 보드(학년·학기·과목) · 약점 PDF 연결(전 과목 1장 드릴) · 오답→개념 연결 보강 전수 검증
  A. 데이터(v20 회귀 + v21 보강): 개념 카드 187단원 1,157단계 · x19 270단계 · 문제은행 10,187문항 · 짧은 해설 보강 · 단원 핵심 개념 180단원
  B. 12학기 홈·과목 화면 회귀
  C. 181개 비수학 단원 전수 클릭 순회: 개념 1,125단계 렌더 · 퀴즈
  D. 135개 단원 270개 x19 단계 정밀 검사
  E. 390×844 · 844×390 가로: 홈·과목·개념·드릴 시트·PDF 완성 창·약점 결과 패널 가로 넘침 0
  F. 오프라인(개념 + PDF 생성·다운로드) · 공개 PWA(리모컨 0·SW elementary-v23) · 미니앱/PWA 동기화 · 콘솔 오류 0
  G. v20 회귀 + v21: 구몬식 드릴 PDF·오답 복습지 PDF(핵심 개념 상자·오답 핵심 팁) · 오개념 저격 · 패밀리 칩
  W. v21 회귀: 약점 개념 바로 복습(수학·비수학 오답 피드백 · 결과 유형 묶기 · 이 유형만 다시 풀기 · 개념 그림 바로 열기 · 오답 노트 유형 집계)
  V. v22 신규: 정복률 보드(전 학년 252단원 집계 · 학년/학기 12칸 · 과목별 펼침 · 단원 바로 학습/드릴 PDF/약점 다시 풀기 · 약점 모아보기 · 다른 학년 이동) · 전 과목 1장 드릴 PDF · 오답 피드백·결과 틀린 문제의 개념·PDF 바로 연결
  H. 대표 스크린샷
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys, hashlib, io

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[3]
HS = WS / 'work' / 'happystudy'
QA = HS / 'qa' / 'elementary-v23'
SHOTS = QA / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8994


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, path):
        q = urllib.parse.urlsplit(path).path
        if q.startswith('/happystudy/'):
            return str(HS / q[len('/happystudy/'):])
        if q == '/happystudy':
            return str(HS)
        return str(HS / q.lstrip('/'))


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


httpd = Srv(('127.0.0.1', PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright

try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

BASE = f'http://127.0.0.1:{PORT}/happystudy/'
results, console_errors = [], []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)


A_DATA = r"""
() => {
  const T = window.__EL_TEST__;
  const out = { total: T.BANK.length, hc: { units: 0, steps: 0, min: 99, nonRead: 0 }, x19: { steps: 0, units: {}, bySub: {}, bad: [], sample: [] }, bad: [] };
  const keys = Object.keys(T.HC);
  out.hc.units = keys.length;
  const READ = { 'g1:g1read': 1, 'g2:read': 1, 'g3:g3read': 1, 'g4:g4read': 1, 'g5:g5read': 1, 'g6:g6read': 1 };
  keys.forEach(k => {
    const st = T.HC[k].st, n = st.length;
    out.hc.steps += n; if (!READ[k]) out.hc.nonRead += n; if (n < out.hc.min) out.hc.min = n;
    const l = st[n - 2], f = st[n - 1];
    if (!l || l.t !== '한눈에 정리' || !/vc-tbl|<table/.test(l.v)) out.bad.push('hc-stepN-1 ' + k);
    if (!f || f.t !== '실생활 예시' || !f.ex || !f.tip || !/<svg/.test(f.v)) out.bad.push('hc-stepN ' + k);
    const xi = []; st.forEach((s, i) => { if (s.x19) xi.push(i); });
    if (xi.length) {
      out.x19.units[k] = xi.length;
      if (xi.length !== 2) out.x19.bad.push('count ' + k + ':' + xi.length);
      if (xi[xi.length - 1] !== n - 3) out.x19.bad.push('pos ' + k + ':' + xi.join(',') + '/' + n);
      xi.forEach(i => {
        const s = st[i];
        out.x19.steps++;
        const uid = k.split(':')[1], subKey = uid.split(':')[0];
        const sub = /^sci/.test(subKey) ? 'science' : /^soc/.test(subKey) ? 'social' : /^mus/.test(subKey) ? 'music' : /^art/.test(subKey) ? 'art' : /^pe/.test(subKey) ? 'pe' : /^pra/.test(subKey) ? 'practical' : 'kor';
        out.x19.bySub[sub] = (out.x19.bySub[sub] || 0) + 1;
        if (!s.t || !s.s || s.s.length < 12) out.x19.bad.push('text ' + k + ':' + i);
        if (!s.v || !/<svg/.test(s.v) || !/x19v/.test(s.v)) out.x19.bad.push('svg ' + k + ':' + i);
        if (!/c-caption/.test(s.v)) out.x19.bad.push('cap ' + k + ':' + i);
        if (/undefined|NaN/.test(s.t + s.s + s.v.replace(/NaN/g, ''))) out.x19.bad.push('nan ' + k + ':' + i);
        const div = document.createElement('div'); div.innerHTML = s.v;
        const txt = div.textContent || '';
        if (/#[0-9A-Fa-f]{3,6}\b/.test(txt)) out.x19.bad.push('hex ' + k + ':' + i + ':' + txt.match(/#[0-9A-Fa-f]{3,6}\b/)[0]);
        if (/undefined|NaN|null/.test(txt)) out.x19.bad.push('txtnan ' + k + ':' + i);
        if (s.s.length > 95) out.x19.bad.push('long ' + k + ':' + i + ':' + s.s.length);
        if (s.t.length > 26) out.x19.bad.push('longt ' + k + ':' + i + ':' + s.t.length);
      });
    }
    if (n < 5) out.bad.push('hc<5 ' + k + ':' + n);
  });
  T.BANK.forEach(q => {
    const labels = q.choices.map(c => c.label || c);
    if (!q.q || !q.ex || !labels.length) out.bad.push('empty ' + q.id);
    if (/undefined|NaN/.test(q.q + q.ex + labels.join(''))) out.bad.push('nan ' + q.id);
  });
  out.x19.bad = out.x19.bad.slice(0, 40);
  out.bad = out.bad.slice(0, 40);
  return out;
}
"""

A_SEM = r"""
() => {
  const T = window.__EL_TEST__;
  const res = { rows: 0, subjChecked: 0, homeBad: [], subjBad: [], passBad: [], hOver: [], cardsOver: [], pdfBtns: {}, mathUnitsG: {} };
  for (let g = 1; g <= 6; g++) for (let s = 1; s <= 2; s++) {
    const label = g + '학년 ' + s + '학기';
    T.state.hasGrade = true; T.chooseGrade(g, s); res.rows++;
    if (document.getElementById('gradeChip').textContent !== label + ' ▾') res.homeBad.push(g + '-' + s + ':chip');
    const keys = T.subjectKeysOf(g);
    if (document.querySelectorAll('#homeSubjects [data-subject]').length !== keys.length) res.homeBad.push(g + '-' + s + ':cardN');
    if (document.documentElement.scrollWidth > innerWidth + 1) res.hOver.push(g + '-' + s + ':home');
    keys.forEach(sub => {
      res.subjChecked++;
      T.showSubject(sub);
      const exp = T.unitsForSem(g, sub, s);
      const nonPass = exp.filter(u => u.type !== 'passages').map(u => u.id).sort();
      const nPass = exp.filter(u => u.type === 'passages').length;
      const domU = [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit')).sort();
      const domPass = document.querySelectorAll('#unitList [data-open-passages]').length;
      const prob = [];
      if (JSON.stringify(domU) !== JSON.stringify(nonPass)) prob.push('units');
      if (domPass !== nPass) prob.push('pass');
      if (/undefined|NaN/.test(document.getElementById('unitList').textContent)) prob.push('nan');
      if (document.documentElement.scrollWidth > innerWidth + 1) prob.push('docW');
      document.querySelectorAll('#unitList .unit-card').forEach(c => { if (c.scrollWidth > c.clientWidth + 1) res.cardsOver.push(g + '-' + s + ':' + sub); });
      if (sub === 'math') {
        // v20: 수학 단원마다 🖨️ 1장 드릴 PDF 보조 버튼 + 드릴 배너
        const pdfN = document.querySelectorAll('#unitList [data-pdf-drill]').length;
        res.pdfBtns[g + '-' + s] = pdfN;
        res.mathUnitsG[g + '-' + s] = nonPass.length;
        if (pdfN !== nonPass.length) prob.push('pdfBtnN:' + pdfN + '/' + nonPass.length);
        if (!document.querySelector('#unitList .drill-hero [data-drill-sheet]')) prob.push('drillHero');
        if (!document.querySelector('#unitList [data-fam-chip="race"]')) prob.push('raceChip');
      }
      if (prob.length) res.subjBad.push(g + '-' + s + ':' + sub + ':' + prob.join(','));
    });
  }
  return res;
}
"""

C_WALK = r"""
() => {
  const T = window.__EL_TEST__;
  const out = { units: 0, steps: 0, bad: [], quizBad: [], hscroll: 0 };
  const SUBS = ['kor','integ','social','science','moral','music','art','pe','practical'];
  for (let g = 1; g <= 6; g++) {
    T.state.hasGrade = true; T.chooseGrade(g, 1);
    SUBS.forEach(sub => {
      if (!T.subjectsOf(g)[sub]) return;
      T.buildUnitObjs(g, sub).forEach(u => {
        if (u.type === 'passages') return;
        const sem = u.sem || 1;
        T.chooseGrade(g, sem); T.showSubject(sub);
        const el = document.querySelector('#unitList [data-unit="' + u.id + '"]');
        if (!el) { out.bad.push(g + ':' + u.id + ':no-card'); return; }
        el.click();
        const hc = T.HC['g' + g + ':' + u.id];
        if (!hc) { out.bad.push(g + ':' + u.id + ':no-hc'); return; }
        out.units++;
        for (let i = 0; i < hc.st.length; i++) {
          out.steps++;
          const stage = document.getElementById('conceptStage');
          const title = document.getElementById('conceptStepTitle').textContent;
          const say = document.getElementById('conceptSay').textContent;
          if (!title || !say) out.bad.push(g + ':' + u.id + ':' + i + ':empty-text');
          if (!stage.querySelector('svg,.vc-tbl')) out.bad.push(g + ':' + u.id + ':' + i + ':no-visual');
          if (/undefined|NaN/.test(title + say + stage.textContent)) out.bad.push(g + ':' + u.id + ':' + i + ':nan');
          if (stage.scrollHeight > stage.clientHeight + 1) out.bad.push(g + ':' + u.id + ':' + i + ':stage-v');
          if (stage.scrollWidth > stage.clientWidth + 1) out.bad.push(g + ':' + u.id + ':' + i + ':stage-h');
          if (document.documentElement.scrollWidth > innerWidth + 1) out.bad.push(g + ':' + u.id + ':' + i + ':doc-h');
          if (document.getElementById('screen-concept').scrollWidth > document.getElementById('screen-concept').clientWidth + 1) out.hscroll++;
          if (i === hc.st.length - 1) {
            if (document.getElementById('conceptEx').hidden) out.bad.push(g + ':' + u.id + ':last-no-ex');
            if (document.getElementById('conceptTip').hidden) out.bad.push(g + ':' + u.id + ':last-no-tip');
            if (document.getElementById('conceptNext').disabled !== true) out.bad.push(g + ':' + u.id + ':last-next');
          }
          if (i < hc.st.length - 1) document.getElementById('conceptNext').click();
        }
        document.getElementById('conceptQuiz').click();
        const qvis = !document.getElementById('screen-quiz').hidden;
        const qt = document.getElementById('qText').textContent;
        const opts = document.querySelectorAll('#choices [data-choice], #choices button, #choices .choice').length;
        if (!qvis || !qt || opts < 2) out.quizBad.push(g + ':' + u.id);
      });
    });
  }
  return out;
}
"""

D_X19 = r"""
() => {
  const T = window.__EL_TEST__;
  const out = { steps: 0, units: 0, bad: [], overflow: [], overlap: [], anim0: 0, capBad: 0 };
  const keys = Object.keys(T.HC);
  for (const k of keys) {
    const hc = T.HC[k]; const xs = []; hc.st.forEach((s, i) => { if (s.x19) xs.push(i); });
    if (!xs.length) continue;
    out.units++;
    const g = parseInt(k[1], 10), uid = k.split(':')[1];
    T.state.hasGrade = true; T.chooseGrade(g, 1); T.openConcept(uid, { grade: g });
    let cur = parseInt(document.getElementById('conceptStepChip').textContent, 10) - 1;
    for (const idx of xs) {
      let guard = 0;
      while (cur < idx && guard++ < 60) { document.getElementById('conceptNext').click(); cur = parseInt(document.getElementById('conceptStepChip').textContent, 10) - 1; }
      out.steps++;
      const stage = document.getElementById('conceptStage');
      const svg = stage.querySelector('svg');
      if (!svg) { out.bad.push(k + ':' + idx + ':no-svg'); continue; }
      if (svg.getAttribute('viewBox') !== '0 0 320 210') out.bad.push(k + ':' + idx + ':vb:' + svg.getAttribute('viewBox'));
      if (!stage.querySelector('.c-caption')) out.capBad++;
      document.getAnimations().forEach(a => { try { a.finish(); } catch(e) {} });
      const vb = svg.viewBox.baseVal, sr = svg.getBoundingClientRect(), sc = sr.width / vb.width;
      const R = el => { const r = el.getBoundingClientRect(); return { x: (r.left - sr.left) / sc, y: (r.top - sr.top) / sc, w: r.width / sc, h: r.height / sc }; };
      const eff = el => { let op = 1, e = el; while (e && e !== svg) { op *= parseFloat(getComputedStyle(e).opacity || '1'); e = e.parentElement; } return op; };
      const texts = [];
      svg.querySelectorAll('text').forEach(t => {
        const r = R(t), op = eff(t);
        texts.push({ t: t.textContent.slice(0, 24), x: r.x, y: r.y, w: r.w, h: r.h, op });
        if (op > 0.05 && !t.closest('[clip-path]')) {
          const ex = Math.max(-r.x, r.x + r.w - vb.width), ey = Math.max(-r.y, r.y + r.h - vb.height);
          if (ex > 0.5 || ey > 0.5) out.overflow.push([k + ':' + idx, t.textContent.slice(0, 14), +ex.toFixed(1), +ey.toFixed(1)]);
        }
      });
      svg.querySelectorAll('rect,circle,polygon,path,line,ellipse').forEach(el => {
        if (el.closest('defs,clipPath,mask,pattern,marker,[clip-path]')) return;
        if (eff(el) < 0.05) return;
        const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return;
        const r = R(el); if (Math.abs(r.w) < 0.05 && Math.abs(r.h) < 0.05) return;
        const ex = Math.max(-r.x, r.x + r.w - vb.width), ey = Math.max(-r.y, r.y + r.h - vb.height);
        if (ex > 0.5 || ey > 0.5) out.overflow.push([k + ':' + idx + ':' + el.tagName, '', +ex.toFixed(1), +ey.toFixed(1)]);
      });
      for (let a = 0; a < texts.length; a++) for (let b = a + 1; b < texts.length; b++) {
        const A = texts[a], B = texts[b];
        if (A.op < 0.05 || B.op < 0.05 || A.w <= .1 || A.h <= .1 || B.w <= .1 || B.h <= .1) continue;
        const ix = Math.min(A.x + A.w, B.x + B.w) - Math.max(A.x, B.x), iy = Math.min(A.y + A.h, B.y + B.h) - Math.max(A.y, B.y);
        if (ix > 1.5 && iy > 1.5) out.overlap.push([k + ':' + idx, A.t, B.t, +ix.toFixed(1), +iy.toFixed(1)]);
      }
      if (document.getAnimations().length < 1) out.anim0++;
    }
    document.getElementById('conceptBack').click();
  }
  out.overflow = out.overflow.slice(0, 30); out.overlap = out.overlap.slice(0, 30); out.bad = out.bad.slice(0, 30);
  return out;
}
"""

# ---------- v20 전수 PDF 검증 (브라우저 안에서 71단원 × 20/30 + 종합 + 오답 복습지) ----------
G_PDF_ALL = r"""
() => {
  const T = window.__EL_TEST__, P = T.X20PDF, S = T.X20SHEET, D = T.X20DRILL;
  P.resetMissing();
  const units = Object.keys(D.units);
  const out = { units: units.length, builds: 0, missing: {}, overflow: [], errors: [], pageBad: [], headerBad: [], sizeMin: 1e9, sizeMax: 0, pagesSet: {}, coreTipBad: 0, tipBad: 0 };
  let tipCount = 0, totalItems = 0;
  function one(spec, tag) {
    try {
      const r = S.build(spec);
      out.builds++;
      if (r.missing && r.missing.length) r.missing.forEach(c => { out.missing[c] = (out.missing[c] || 0) + 1; });
      if (r.overflow && r.overflow.length) out.overflow.push({ tag: tag, ov: r.overflow.slice(0, 2) });
      if (r.pages < 2 || r.pages > 4) out.pageBad.push(tag + ':' + r.pages);
      if (r.size < 100000 || r.size > 3000000) out.errors.push(tag + ':size=' + r.size);
      out.sizeMin = Math.min(out.sizeMin, r.size); out.sizeMax = Math.max(out.sizeMax, r.size);
      const b = r.bytes;
      if (String.fromCharCode(b[0], b[1], b[2], b[3], b[4]) !== '%PDF-') out.headerBad.push(tag);
      out.pagesSet[r.pages] = (out.pagesSet[r.pages] || 0) + 1;
      if (spec.items.length !== spec.n) out.errors.push(tag + ':items=' + spec.items.length + '/' + spec.n);
      if (r.qPages < 1 || r.aPages < 1) out.errors.push(tag + ':qpos=' + r.qPages + '/' + r.aPages);
      if (!spec.coreTip) out.coreTipBad++;
      spec.items.forEach(it => { totalItems++; if (it.tip) tipCount++; });
      if (spec.kind === 'wrong' && spec.items.some(it => !it.tip)) out.tipBad++;
      return r;
    } catch (e) { out.errors.push(tag + ':' + String(e && e.message || e)); return null; }
  }
  units.forEach(uid => { [20, 30].forEach(n => { one(D.sheet(uid, n), uid + ':' + n); }); });
  for (let g = 1; g <= 6; g++) for (let sem = 1; sem <= 2; sem++) [20, 30].forEach(n => {
    try { one(D.mixedSheet(g, sem, n), 'mixed:' + g + '-' + sem + ':' + n); } catch (e) { out.errors.push('mixed:' + g + '-' + sem + ':' + n + ':' + String(e)); }
  });
  const mids = units.filter(u => D.gradeOfUnit(u) === 4);
  const wrong = [];
  mids.slice(0, 2).forEach(u => { (T.buildMathQuestions(u, 12) || []).slice(0, 2).forEach((q, i) => wrong.push({ k: 'm:' + u + ':' + i, at: Date.now() - i * 1000, q: q, pick: String(Number(q.ans) + 10), misText: '받아내림을 하지 않고 윗자리 숫자를 그대로 내렸어요. 자리마다 받아내림을 확인해요.', misStep: 2 })); });
  const kq = T.BANK.filter(q => q.sub === 'kor' && q.unit === 'g4spell' && !q.passage && !q.visual && q.type === 'choice').slice(0, 3);
  kq.forEach((q, i) => wrong.push({ k: 'b:' + q.id, at: Date.now() - 100000 - i * 1000, q: q, pick: '보기' }));
  [20, 30].forEach(n => { const ws = D.wrongSheet(wrong, n); const r = one(ws, 'wrong:' + n); out['wrong' + n] = { real: ws.realCount, pad: ws.padCount, n: ws.items.length, pages: r ? r.pages : 0, tips: ws.items.filter(it => it.tip).length }; });
  /* 비수학만 있는 오답 → 복습지 채우기도 같은 단원(문제은행)에서 (v20의 학년 기본 수학 채우기 버그 수정 확인) */
  const wsK = D.wrongSheet(kq.map((q, i) => ({ k: 'b:' + q.id, at: Date.now() - i, q: q, pick: '보기' })), 20);
  one(wsK, 'wrong:nonmath');
  const poolTxt = {}; T.BANK.filter(q => q.unit === 'g4spell' && !q.passage).forEach(q => { poolTxt[(q.q || '').replace(/\s+/g, ' ').trim().slice(0, 30)] = 1; });
  out.nonmathPad = { real: wsK.realCount, pad: wsK.padCount, n: wsK.items.length, korOnly: wsK.items.every(it => { const qt = String(it.q || '').replace(/\s+/g, ' ').trim().slice(0, 30); return !!poolTxt[qt]; }), tips: wsK.items.filter(it => it.tip).length, coreTip: wsK.coreTip };
  out.missingList = Object.keys(out.missing);
  out.tipCoverage = { total: totalItems, tips: tipCount };
  return out;
}
"""

MIS_CASES = r"""
() => {
  const M = window.__EL_TEST__.X20MIS;
  const cases = [
    ['m1-3', '27 + 15 = ?', '32', '42', '받아올림'],
    ['m1-3', '62 - 27 = ?', '45', '35', '받아내림'],
    ['m5-1', '2 + 9 × 8의 값을 구하세요.', '88', '74', '먼저'],
    ['m4-7', '3/5 + 1/5의 값을 구하세요.', '4/10', '4/5', '분모끼리'],
    ['m5-8', '2/3 × 3/4의 값을 구하세요.', '6/7', '1/2', '분모'],
    ['m6-1', '1/3 ÷ 2/8의 값을 구하세요.', '2/24', '4/3', '뒤집'],
    ['m5-10', '0.1 × 0.3의 값을 구하세요.', '0.3', '0.03', '소수점'],
    ['m2-4', '4시간은 몇 분일까요?', '400', '240', '60분'],
    ['m1-4', '4m는 몇 cm일까요?', '40', '400', '100cm'],
    ['m5-6', '밑변이 6cm, 높이가 8cm인 삼각형의 넓이는 몇 cm²일까요?', '48', '24', '2'],
    ['m5-12', '6, 4, 8의 평균은 얼마일까요?', '18', '6', '개수'],
    ['m4-7', '14/3을 대분수로 바르게 나타낸 것은 무엇인가요?', '3 2/4', '4 2/3', '대분수'],
    ['m5-4', '24/36을 약분한 것으로 알맞은 것은?', '8/12', '2/3', '약분'],
    ['m6-11', '반지름이 5cm인 원의 넓이는 몇 cm²일까요? (원주율 3.14)', '31.4', '78.5', '원주'],
  ];
  const out = [];
  cases.forEach(c => {
    let d = null, step = -1, stitle = '';
    try { d = M.diagnose({ unit: c[0], sub: 'math', q: c[1] }, c[2], c[3]); } catch (e) { d = { text: 'ERR ' + e }; }
    if (d) {
      step = M.stepFor(c[0], d.kw);
      const mc = window.__EL_TEST__.MATH_CONCEPTS[c[0]];
      stitle = mc && mc.steps[step] ? mc.steps[step].t : '';
    }
    out.push({ unit: c[0], q: c[1].slice(0, 22), text: d ? d.text : null, kw: d ? d.kw : null, step: step, stitle: stitle, want: c[4], ok: !!(d && d.text && d.text.indexOf(c[4]) >= 0), generic: !!(d && d.text && d.text.indexOf('한 군데가 어긋났어요') >= 0) });
  });
  // 정답이면 null이어야 한다
  const nul = [M.diagnose({ unit: 'm1-3', sub: 'math', q: '27 + 15 = ?' }, '42', '42'), M.diagnose({ unit: 'm4-7', sub: 'math', q: '3/5 + 1/5 = ?' }, '4/5', '4/5'), M.diagnose({ unit: 'm5-12', sub: 'math', q: '6, 4, 8의 평균은 얼마일까요?' }, '6', '6')];
  return { cases: out, nullOnCorrect: nul.every(x => x === null) };
}
"""

G_FAM = r"""
() => {
  const T = window.__EL_TEST__;
  const out = { byGrade: {}, bad: [], concept: {}, passages: 0, anchors: 0 };
  const BAD_HREF = h => !(typeof h === 'string' && h.indexOf('https://toheartgirl.github.io/happystudy/') === 0 && h.indexOf('from=study') >= 0);
  for (let g = 1; g <= 6; g++) {
    T.state.hasGrade = true; T.chooseGrade(g, 1);
    const subs = T.subjectsOf(g);
    ['kor', 'math', 'social', 'science'].forEach(sub => {
      if (!subs[sub]) return;
      T.chooseGrade(g, 1); T.showSubject(sub);
      const chips = [...document.querySelectorAll('#unitList [data-fam-chip]')];
      const ids = chips.map(x => x.getAttribute('data-fam-chip'));
      out.byGrade[g + ':' + sub] = ids.join(',');
      chips.forEach(x => {
        if (x.tagName !== 'BUTTON') out.anchors++;
        const href = x.getAttribute('data-fam-href');
        if (BAD_HREF(href)) out.bad.push('href ' + g + ':' + sub + ':' + href);
        if (!x.getAttribute('data-fam-name')) out.bad.push('name ' + g + ':' + sub);
      });
      if (sub === 'math' && ids.indexOf('race') < 0) out.bad.push('math-race ' + g);
      if (sub === 'kor' && (ids.indexOf('hanja') < 0 || ids.indexOf('write') < 0)) out.bad.push('kor ' + g + ':' + ids.join(','));
      if (g >= 5 && sub === 'kor' && ids.indexOf('mk') < 0) out.bad.push('kor-mk ' + g);
      if (sub === 'social' && ids.indexOf('history') < 0) out.bad.push('social-history ' + g);
    });
    // 지문(국어 독해) 화면 칩
    T.chooseGrade(g, 1);
    if (subs.kor && T.passagesForSem(g, 1).length) {
      T.showSubject('kor');
      const btn = document.querySelector('#unitList [data-open-passages]');
      if (btn) { btn.click(); out.passages++; if (!document.querySelector('#passageList [data-fam-chip]')) out.bad.push('passage-chips ' + g); if (T.passagesBack) T.passagesBack.click(); else document.getElementById('passagesBack').click(); }
    }
  }
  // 개념 화면 칩 (비수학 카드 + 수학 애니메이션)
  T.chooseGrade(5, 1); T.showSubject('social');
  const su = T.buildUnitObjs(5, 'social').find(u => u.type !== 'passages' && (T.HC['g5:' + u.id] || T.hcOf(5, u.id)));
  if (su) { T.openConcept(su.id, { grade: 5, subject: 'social' }); out.concept.social = (document.getElementById('conceptFam') && !document.getElementById('conceptFam').hidden) ? [...document.querySelectorAll('#conceptFam [data-fam-chip]')].map(x => x.getAttribute('data-fam-chip')).join(',') : 'none'; document.getElementById('conceptBack').click(); }
  T.openConcept('m3-7', { grade: 3 });
  out.concept.math = (document.getElementById('conceptFam') && !document.getElementById('conceptFam').hidden) ? [...document.querySelectorAll('#conceptFam [data-fam-chip]')].map(x => x.getAttribute('data-fam-chip')).join(',') : 'none';
  document.getElementById('conceptBack').click();
  out.anchors = out.anchors;
  return out;
}
"""

# ---------- v20 UI 흐름 (다운로드 캡처는 파이썬에서) ----------


def pdf_info(path):
    raw = pathlib.Path(path).read_bytes()
    info = {'exists': pathlib.Path(path).exists(), 'size': len(raw), 'header': raw[:8].decode('latin1'), 'tail': raw[-6:].decode('latin1'), 'pages': 0, 'p0': '', 'p1': '', 'all': ''}
    if fitz is not None and raw[:5] == b'%PDF-':
        d = fitz.open(str(path))
        info['pages'] = len(d)
        info['p0'] = d[0].get_text()
        info['p1'] = d[1].get_text() if len(d) > 1 else ''
        info['all'] = '\n'.join(pg.get_text() for pg in d)
        pg0 = d[0].rect
        info['pagebox'] = [round(pg0.width, 1), round(pg0.height, 1)]
        d.close()
    return info



def ans_item(pg, correct=True, wrong_delta=100):
    """현재 문제를 UI로 답한다 (숫자 키패드 클릭 / 객관식 보기 클릭)."""
    qi = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; return { type: it.src.type, ans: it.ans, picked: it.picked }; }""")
    if qi is None or qi.get('picked') is not None:
        return qi
    if qi['type'] == 'number':
        if correct:
            ans = str(qi['ans'])
        else:
            ans = str(int(qi['ans']) + wrong_delta) if str(qi['ans']).lstrip('-').isdigit() else '99999'
        for chx in ans:
            pg.click('#keypad .numkey[data-key="%s"]' % chx)
        pg.click('#keypad .numkey[data-key="ok"]')
    else:
        if correct:
            pg.evaluate("(a) => document.querySelectorAll('#choices .choice')[a].click()", qi['ans'])
        else:
            pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; const wp = it.opts.findIndex((_, i) => i !== it.ans); document.querySelectorAll('#choices .choice')[wp].click(); }""")
    pg.wait_for_timeout(180)
    return qi


def answer_all(pg, correct=True, max_n=15):
    """지금 세션을 끝까지 풀어 결과 화면까지 간다."""
    for _ in range(max_n):
        if pg.evaluate("!document.getElementById('screen-result').hidden"):
            break
        ans_item(pg, correct=correct)
        vis = pg.evaluate("(() => { const b = document.getElementById('nextBtn'); return !!(b && !b.hidden); })()")
        if vis:
            pg.click('#nextBtn')
            pg.wait_for_timeout(200)
    pg.wait_for_timeout(300)


def main():
    artifacts = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--single-process', '--no-zygote'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', accept_downloads=True)
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: console_errors.append(str(e)))
        pg.on('console', lambda m: console_errors.append('console:' + m.text) if m.type == 'error' else None)
        pg.goto(BASE + 'elementary/?eldebug=1', wait_until='domcontentloaded', timeout=60000)
        pg.wait_for_timeout(2200)
        if pg.is_visible('#tsStart'): pg.click('#tsStart'); pg.wait_for_timeout(300)

        # A. 데이터
        A = pg.evaluate(A_DATA)
        chk('A1 개념 카드 187단원 1,157단계(v18 887 + v19 270) · 전 단원 5단계 이상 · 마지막 2단계(한눈에 정리·실생활 예시) 불변',
            A['hc']['units'] == 187 and A['hc']['steps'] == 1157 and A['hc']['min'] >= 5 and not A['bad'], [A['hc'], A['bad'][:6]])
        chk('A2 v19 신규 270단계 = 135개 비수학 단원 × 2단계 · 과목별 과학 66 · 사회 52 · 국어 40 · 음악 32 · 미술 32 · 체육 32 · 실과 16',
            A['x19']['steps'] == 270 and len(A['x19']['units']) == 135 and
            A['x19']['bySub'] == {'science': 66, 'social': 52, 'kor': 40, 'music': 32, 'art': 32, 'pe': 32, 'practical': 16},
            [A['x19']['steps'], len(A['x19']['units']), A['x19']['bySub']])
        chk('A3 x19 단계 구조: 단원마다 마지막 2단계 앞에 정확히 2단계 · 제목/설명/320×210 SVG/캡션 · 색상코드·NaN·undefined 누출 0',
            not A['x19']['bad'], A['x19']['bad'][:8])
        chk('A4 문제은행 10,187문항 무결성 유지', A['total'] == 10187 and not A['bad'], [A['total'], A['bad'][:5]])
        A5 = pg.evaluate("""() => {
          const T = window.__EL_TEST__, B = T.X21BOOST;
          let short20 = 0, short18 = 0, min = 999; T.BANK.forEach(q => { const l = (q.ex || '').length; if (l < 20) short20++; if (l < 18) short18++; if (l < min) min = l; });
          let boosted = 0;
          T.BANK.forEach(q => { const m = /^[‘']+([^’']+)[’']+에 대한 설명으로 알맞은 것은\\?$/.exec(String(q.q || '').trim()); if (m && B.TERM_EX[m[1]] && (q.ex || '').length >= 26) boosted++; });
          let coreMiss = [], coreN = 0;
          for (let g = 1; g <= 6; g++) {
            T['MATH_UNITS' + (g === 2 ? '' : g)].forEach(u => { coreN++; if (!B.coreFor(g, u.id)) coreMiss.push(g + ':' + u.id); });
            T.buildUnitObjs(g, 'kor').forEach(u => { if (u.type === 'passages') return; coreN++; if (!B.coreFor(g, u.id)) coreMiss.push(g + ':' + u.id); });
            ['social', 'science'].forEach(sub => { if (T.subjectsOf(g)[sub]) T.buildUnitObjs(g, sub).forEach(u => { coreN++; if (!B.coreFor(g, u.id)) coreMiss.push(g + ':' + u.id); }); });
            if (T.subjectsOf(g).integ) T.buildUnitObjs(g, 'integ').forEach(u => { if (u.type === 'passages') return; coreN++; if (!B.coreFor(g, u.id)) coreMiss.push(g + ':' + u.id); });
          }
          /* 대표 용어 문제: 보강 문장이 실제로 붙었는지 */
          const sampleIds = ['x18-3-g3vocab-011', 'x18-3-soc2-001', 'x18-4-sci42-016', 'x18-5-sci52-016', 'x18-6-g6vocab-019', 'x18-2-integjayeon-001'];
          const samples = sampleIds.map(id => { const q = T.byId[id]; return q ? { id: id, len: (q.ex || '').length, ex: q.ex } : { id: id, missing: true }; });
          return { short20: short20, short18: short18, min: min, boosted: boosted, termKeys: Object.keys(B.TERM_EX).length, unitCores: Object.keys(B.UNIT_CORE).length, coreN: coreN, coreMiss: coreMiss.slice(0, 10), coreMissN: coreMiss.length, samples: samples };
        }""")
        artifacts['boost'] = A5
        # ---------- v23 데이터 감사 (N1~N6) ----------
        N1 = pg.evaluate("""() => {
          const T = window.__EL_TEST__, B = T.BANK, U = T.X23UP;
          const out = { total: B.length, missing: 0, le2: 0, dupChoice: 0, badAns: 0, badTok: 0, nested: 0, short20: 0, noTip: 0, x18: 0, x18Hint: 0, x18Min: 999, josaResid: 0 };
          const hintRe = /낱말과 그 뜻을 한 짝으로|낱말의 뜻을 먼저 떠올린 뒤|낱말과 뜻을 하나씩 맞춰 보면|낱말과 뜻을 짝지어 기억해 두면/;
          B.forEach(q => {
            const ch = (q.choices || []).map(c => String(c && c.label != null ? c.label : c));
            const ex = String(q.ex || '');
            if (!q.q || !ex) out.missing++;
            if (ch.length < 3) out.le2++;
            if (new Set(ch).size !== ch.length) out.dupChoice++;
            if (typeof q.ans !== 'number' || q.ans < 0 || q.ans >= ch.length) out.badAns++;
            const blob = q.q + ' ' + ch.join(' ') + ' ' + ex;
            if (/undefined|NaN|null/.test(blob)) out.badTok++;
            if (blob.indexOf('\\u2018\\u2018') >= 0 || blob.indexOf('\\u2019\\u2019') >= 0) out.nested++;
            if (ex.length < 20) out.short20++;
            if (!q.tip) out.noTip++;
            if (String(q.id).indexOf('x18-') === 0) {
              out.x18++;
              if (hintRe.test(ex)) out.x18Hint++;
              if (ex.length < out.x18Min) out.x18Min = ex.length;
            }
            if (U.fixJosa(q.q) !== q.q || U.fixJosa(ex) !== ex) out.josaResid++;
          });
          return out;
        }""")
        artifacts['audit_bank'] = N1
        chk('N1 문제은행 전수 감사(v23): 10,187문항 — 빈 문제·해설 0 · 2보기 이하 0 · 보기 중복 0 · 정답 인덱스 이상 0 · undefined/NaN 0 · 따옴표 겹침 0 · 해설 20자 미만 0 · 한 줄 팁 누락 0 · 숫자/따옴표 조사 오류 잔여 0',
            N1['total'] == 10187 and N1['missing'] == 0 and N1['le2'] == 0 and N1['dupChoice'] == 0 and N1['badAns'] == 0 and N1['badTok'] == 0 and N1['nested'] == 0 and N1['short20'] == 0 and N1['noTip'] == 0 and N1['josaResid'] == 0,
            N1)
        chk('N2 x18 비수학 문제은행 해설 보강: 7,675문항 모두 「뜻 확인 + 풀이 힌트」 문장(유형별 힌트 100%%) · 최소 해설 %d자(55자 이상)' % N1['x18Min'],
            N1['x18'] == 7675 and N1['x18Hint'] == 7675 and N1['x18Min'] >= 55, [N1['x18'], N1['x18Hint'], N1['x18Min']])

        N3 = pg.evaluate("""() => {
          const U = window.__EL_TEST__.X23UP;
          const cases = [
            ['5이에요', '5예요'], ['38를 빼요', '38을 빼요'], ['4백만를 나타내요', '4백만을 나타내요'],
            ['700개이에요', '700개예요'], ['69장예요', '69장이에요'], ['19으로 써요', '19로 써요'],
            ['11는', '11은'], ['46와 20를', '46과 20을'], ['‘목소리’이에요', '‘목소리’예요'],
            ['‘자음’이에요', '‘자음’이에요'], ['3와 6/8', '3과 6/8'], ['22/5과 21/5이에요', '22/5와 21/5이에요'],
            ['5이 나타내는 값', '5가 나타내는 값'], ['10이 2개', '10이 2개'], ['8으로 나누면', '8로 나누면']
          ];
          const bad = []; cases.forEach(c => { const got = U.fixJosa(c[0]); if (got !== c[1]) bad.push([c[0], got, c[1]]); if (U.fixJosa(got) !== got) bad.push(['idem', c[0], got]); });
          return { n: cases.length, bad: bad.slice(0, 6) };
        }""")
        artifacts['audit_josa'] = N3
        chk('N3 조사 정비 함수 단위 검사: 숫자·따옴표·분수·단위(개/장)·큰 수(백만)·으로/로(ㄹ 받침) 15개 규칙 + 멱등성 통과', not N3['bad'], N3)

        N4 = pg.evaluate("""() => {
          const T = window.__EL_TEST__, U = T.X23UP;
          const all = [].concat(T.MATH_UNITS1, T.MATH_UNITS, T.MATH_UNITS3, T.MATH_UNITS4, T.MATH_UNITS5, T.MATH_UNITS6);
          const seen = {}; let n = 0, josa = 0, dupCh = 0, noEx = 0, bad = [];
          all.forEach(u => { if (!u || seen[u.id]) return; seen[u.id] = 1;
            for (let k = 0; k < 14; k++) {
              let qs = []; try { qs = T.buildMathQuestions(u.id, 2) || []; } catch (e) { qs = []; }
              qs.forEach(q => {
                n++;
                const ch = (q.choices || []).map(c => String(c && c.label != null ? c.label : ''));
                const ex = String(q.ex || '');
                if (!ex) noEx++;
                if (ch.length && new Set(ch).size !== ch.length) dupCh++;
                if (U.fixJosa(q.q) !== q.q || U.fixJosa(ex) !== ex || ch.some(c => U.fixJosa(c) !== c)) { josa++; if (bad.length < 5) bad.push(q.q.slice(0, 40)); }
              });
            }
          });
          return { units: Object.keys(seen).length, n: n, josa: josa, dupCh: dupCh, noEx: noEx, bad: bad };
        }""")
        artifacts['audit_math'] = N4
        chk('N4 수학 문제 생성기 71단원 × 14문항 = %d문항 샘플 감사: 숫자·따옴표 조사 오류 0 · 보기 중복 0 · 빈 해설 0' % N4['n'],
            N4['units'] == 71 and N4['n'] == 1988 and N4['josa'] == 0 and N4['dupCh'] == 0 and N4['noEx'] == 0, N4)

        N5 = pg.evaluate("""() => {
          const T = window.__EL_TEST__, U = T.X23UP;
          const us = Object.keys(T.X20DRILL.units);
          let items = 0, josa = 0, strCh = 0, dupCh = 0, ph = 0, arrEx = 0, emptyQ = 0, tChoice = 0;
          us.forEach(u => {
            const sh = T.X20DRILL.sheet(u, 20);
            sh.items.forEach(it => {
              items++;
              if (it.k !== 't') return;
              const ch = it.ch || [];
              if (typeof ch === 'string') strCh++;
              else if (ch.length) { tChoice++; if (new Set(ch).size !== ch.length) dupCh++; }
              if (Array.isArray(it.ex)) arrEx++;
              if (it.q) { if (U.fixJosa(it.q) !== it.q) josa++; } else emptyQ++;
              if (Array.isArray(ch)) ch.forEach(c => { if (typeof c === 'string' && U.fixJosa(c) !== c) josa++; });
              if (typeof it.ex === 'string' && U.fixJosa(it.ex) !== it.ex) josa++;
              if (JSON.stringify(it).indexOf('을(를)') >= 0) ph++;
            });
          });
          return { units: us.length, items: items, josa: josa, strCh: strCh, dupCh: dupCh, ph: ph, arrEx: arrEx, emptyQ: emptyQ, tChoice: tChoice };
        }""")
        artifacts['audit_drill'] = N5
        chk('N5 수학 드릴 71단원 × 20문제 = %d문항 감사: 보기/해설 뒤바뀜 0 · 보기 중복 0 · 빈 문제 0 · 자리표시자(을(를)) 0 · 숫자 조사 오류 0 · 선택형 보기 %d문항 정상 배열' % (N5['items'], N5['tChoice']),
            N5['units'] == 71 and N5['items'] == 1420 and N5['josa'] == 0 and N5['strCh'] == 0 and N5['dupCh'] == 0 and N5['ph'] == 0 and N5['arrEx'] == 0 and N5['emptyQ'] == 0 and N5['tChoice'] > 0, N5)

        N6 = pg.evaluate("""() => {
          const T = window.__EL_TEST__, B = T.BANK;
          const pick1 = (re) => B.find(q => String(q.id).indexOf('x18-') === 0 && re.test(q.q));
          const t1 = pick1(/^.+에 대한 설명으로 알맞은 것은\\?$/), t2 = pick1(/^.+에 해당하는 것은\\?$/), t3 = pick1(/^.+의 낱말과 뜻이 바르게 짝지어진 것은\\?$/), t4 = pick1(/^.+의 뜻을 바르게 연결한 것은\\?$/);
          return {
            t1: t1 ? t1.ex : '', t2: t2 ? t2.ex : '', t3: t3 ? t3.ex : '', t4: t4 ? t4.ex : '',
            tip: t1 ? t1.tip : '', term: T.byId['x18-3-g3vocab-011'] ? T.byId['x18-3-g3vocab-011'].ex : ''
          };
        }""")
        artifacts['audit_x18sample'] = N6
        chk('N6 x18 해설 유형별 확인: T1 「…의 뜻은 …예요」+힌트 · T2 「…에 해당하는 말은 …」+힌트 · T3/T4 힌트 · 기존 용어 보강 문장(TERM_EX)도 유지 · 한 줄 팁 존재',
            ('의 뜻은' in N6['t1'] and '낱말과 그 뜻을 한 짝으로' in N6['t1'] and '에 해당하는 말은' in N6['t2'] and '낱말의 뜻을 먼저 떠올린 뒤' in N6['t2']
             and '하나씩 맞춰 보면' in N6['t3'] and '짝지어 기억해 두면' in N6['t4'] and len(N6['term']) >= 90 and len(N6['tip']) > 3),
            {k: str(v)[:80] for k, v in N6.items()})
        chk('A5 v21+v23 해설·핵심 개념 보강: 짧은 해설(20자 미만) 307→%d개(용어 %d개에 한 문장 보강, 보강 적용 %d문항) · 180개 수학·국어·사회·과학·통합 단원 핵심 개념 문장 누락 0 · 대표 6문항 모두 26자 이상' % (A5['short20'], A5['termKeys'], A5['boosted']),
            A5['short20'] == 0 and A5['short18'] == 0 and A5['boosted'] >= 290 and A5['termKeys'] == 179 and A5['unitCores'] == 109 and A5['coreMissN'] == 0 and A5['coreN'] == 180 and all(('missing' not in x) and x['len'] >= 26 for x in A5['samples']),
            [A5['short20'], A5['short18'], A5['boosted'], A5['termKeys'], A5['unitCores'], A5['coreN'], A5['coreMiss'], [x for x in A5['samples'] if x.get('len', 0) < 26][:3]])

        # B. 12학기 회귀 (+ v20 수학 드릴 버튼·배너·칩)
        B = pg.evaluate(A_SEM)
        chk('B1 12학기 홈·과목 화면 회귀: 학기 라벨/과목 카드/단원 목록 일치 · 가로 넘침 0',
            B['rows'] == 12 and not B['homeBad'] and not B['subjBad'] and not B['hOver'] and not B['cardsOver'],
            [B['homeBad'][:4], B['subjBad'][:4], B['hOver'][:4], B['cardsOver'][:4]])
        chk('B2 수학 과목 화면(v20): 12학기 모두 드릴 배너 + 단원 수만큼 🖨️ 1장 드릴 PDF 보조 버튼 + 매쓰 레이싱 칩',
            len(B['pdfBtns']) == 12 and all(B['pdfBtns'][k] == B['mathUnitsG'][k] and B['pdfBtns'][k] >= 5 for k in B['pdfBtns']),
            [B['pdfBtns'], B['mathUnitsG']])

        # C. 181단원 전수 순회
        C = pg.evaluate(C_WALK)
        chk('C1 181개 비수학 단원 전수 클릭 순회: 개념 1,125단계(v18 855 + v19 270) 렌더 · 제목/설명/시각자료 · NaN 0 · stage 넘침 0',
            C['units'] == 181 and C['steps'] == A['hc']['nonRead'] and C['steps'] == 1125 and not C['bad'] and C['hscroll'] == 0,
            [C['units'], C['steps'], A['hc']['nonRead'], C['bad'][:8], C['hscroll']])
        chk('C2 전 단원 마지막 단계 예시·팁 표시 · 문제 풀러 가기 → 퀴즈 렌더', not C['quizBad'], C['quizBad'][:6])

        # D. x19 270단계 정밀 검사
        D = pg.evaluate(D_X19)
        chk('D1 135개 단원 270개 x19 단계 정밀: viewBox 0 0 320 210 · 캡션 · 실제 렌더 bbox 넘침 0 · 글자 겹침 0',
            D['steps'] == 270 and D['units'] == 135 and not D['bad'] and not D['overflow'] and not D['overlap'] and D['capBad'] == 0,
            [D['steps'], D['units'], D['bad'][:5], D['overflow'][:5], D['overlap'][:5], D['capBad']])
        chk('D2 모든 x19 단계에 애니메이션 모션 존재', D['anim0'] == 0, D['anim0'])

        # G10. 전수 PDF 생성 검증 (브라우저 안) — 화면 상태 초기화 후
        GPDF = pg.evaluate(G_PDF_ALL)
        artifacts['pdf_all'] = {k: GPDF[k] for k in ('units', 'builds', 'missingList', 'errors', 'pageBad', 'headerBad', 'sizeMin', 'sizeMax', 'pagesSet', 'wrong20', 'wrong30', 'nonmathPad', 'tipCoverage', 'coreTipBad', 'tipBad') if k in GPDF}
        chk('G10 v21 전수 PDF 조판: 71단원 × 20·30 + 12학기 종합 + 오답 복습지(%d개 조판) — 글자 누락 0 · 넘침 0 · 2~4쪽 · 모든 학습지 「핵심 개념」 상자 · 오답지 핵심 팁 100%% · 비수학 오답지 패딩 같은 단원 · %%PDF-1.4' % GPDF['builds'],
            GPDF['units'] == 71 and not GPDF['missingList'] and not GPDF['overflow'] and not GPDF['errors'] and not GPDF['pageBad'] and not GPDF['headerBad'] and GPDF['builds'] >= 160 and GPDF['coreTipBad'] == 0 and GPDF['tipBad'] == 0 and GPDF['nonmathPad']['korOnly'] and GPDF['nonmathPad']['tips'] == 20 and GPDF['wrong20']['tips'] == 20 and GPDF['wrong30']['tips'] == 30 and GPDF['pagesSet'].get('2', 0) >= 164 and GPDF['pagesSet'].get('2', 0) + GPDF['pagesSet'].get('3', 0) + GPDF['pagesSet'].get('4', 0) == 169,
            [GPDF['missingList'][:8], GPDF['overflow'][:2], GPDF['errors'][:4], GPDF['pageBad'][:4], GPDF['headerBad'][:4], GPDF['builds'], GPDF.get('wrong20'), GPDF.get('wrong30'), GPDF.get('pagesSet'), GPDF.get('nonmathPad'), GPDF.get('coreTipBad'), GPDF.get('tipBad')])

        # ---------- G1. 수학 화면 드릴 배너 · 버튼 ----------
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(3, 2); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(300)
        g1 = pg.evaluate("""() => ({ hero: !!document.querySelector('#unitList .drill-hero'), launch: (document.querySelector('#unitList [data-drill-sheet]') || {}).textContent || '', btns: document.querySelectorAll('#unitList [data-pdf-drill]').length, units: document.querySelectorAll('#unitList [data-unit]').length, chips: [...document.querySelectorAll('#unitList [data-fam-chip]')].map(x => x.getAttribute('data-fam-chip')).join(','), txt: document.body.innerText.indexOf('구몬식 1일 1장 드릴 PDF') >= 0 })""")
        chk('G1 수학 화면: 구몬식 1일 1장 드릴 PDF 배너 + 단원별 🖨️ 1장 드릴 PDF 버튼 + 매쓰 드릴 레이싱 칩', g1['hero'] and g1['txt'] and g1['btns'] == g1['units'] and g1['units'] == 6 and 'race' in g1['chips'], g1)
        pg.screenshot(path=str(SHOTS / 'v23-math-subject.png'))

        # ---------- G2. v21 구몬식 1장 드릴 PDF: 완성 창 → 다운로드 ----------
        dl_dir = SHOTS
        pg.click('#unitList [data-pdf-drill="m3-7"]')
        pg.wait_for_timeout(500)
        done1 = pg.evaluate("""() => ({ open: !document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').textContent, meta: document.getElementById('pdfDoneMeta').textContent, note: document.getElementById('pdfDoneNote').textContent, shareHidden: document.getElementById('pdfShareBtn').hidden, saveTxt: document.getElementById('pdfSaveBtn').textContent, overflow: document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('pdfDoneModal').scrollWidth > innerWidth + 1, drillHidden: document.getElementById('drillModal').hidden })""")
        pg.screenshot(path=str(SHOTS / 'v23-pdf-done-modal.png'))
        with pg.expect_download(timeout=20000) as dl1:
            pg.click('#pdfSaveBtn')
        d1 = dl1.value
        p1 = dl_dir / 'v23-drill-m3-7-20.pdf'
        d1.save_as(str(p1))
        pi = pdf_info(p1)
        artifacts['drill20'] = {'file': str(p1), 'name': d1.suggested_filename, 'size': pi['size'], 'pages': pi['pages'], 'pagebox': pi.get('pagebox'), 'meta': done1.get('meta')}
        need_txt = ['구몬식 1일 1장 드릴', '수학 · ① 곱셈', '이름', '날짜', '목표 시간', '걸린 시간', '맞힌 개수', '/ 20문제', '정답지 · 1:1 채점용', '1 / 2', '2 / 2', '이 단원 핵심 개념', '4개씩']
        miss_txt = [x for x in need_txt if x not in (pi['p0'] + '\n' + pi['p1'])]
        has_ans = ('정답지' in pi['p1']) and len(pi['p1'].strip()) > 80
        has_q20 = '20.' in pi['p0'] and '1.' in pi['p0']
        chk('G2 v21 구몬식 1일 1장 드릴 PDF: 단원 버튼 → PDF 완성 창(파일명·A4·모두 2쪽(문제지 1쪽+정답지 1쪽)·20문제·KB·가로 넘침 0) → 다운로드 → %%PDF-1.4 · 2쪽 · A4(595×842) · 한글 칸 · 20문제 · 정답지 「이 단원 핵심 개념」 상자+한 줄 해설',
            done1['open'] and done1['drillHidden'] and done1['name'].endswith('.pdf') and '모두 2쪽' in done1['meta'] and '문제지 1쪽 + 정답지 1쪽' in done1['meta'] and '20문제' in done1['meta'] and 'KB' in done1['meta'] and done1['saveTxt'] == '📥 PDF 다운로드' and not done1['overflow'] and ('핵심 해설' in done1['note']) and
            pi['header'].startswith('%PDF-1.') and pi['size'] > 100000 and pi['pages'] == 2 and pi.get('pagebox') == [595.3, 841.9] and not miss_txt and has_ans and has_q20 and d1.suggested_filename.endswith('.pdf') and '곱셈' in d1.suggested_filename,
            [done1, pi['header'], pi['size'], pi['pages'], pi.get('pagebox'), miss_txt, has_ans, has_q20, d1.suggested_filename])
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(200)
        done_closed = pg.evaluate("document.getElementById('pdfDoneModal').hidden")
        chk('G2b PDF 완성 창: 「📥 PDF 다운로드」 실제 파일 저장 · 닫기 → 닫힘 · 드릴 시트는 이미 닫혀 한 번에 한 창', done_closed and done1['drillHidden'], [done_closed, done1['drillHidden']])

        # ---------- G3. 30문제 모달 시트 → PDF 완성 창 ----------
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(3, 1); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(250)
        pg.click('#unitList [data-drill-sheet]')
        pg.wait_for_timeout(350)
        m = pg.evaluate("""() => ({ open: !document.getElementById('drillModal').hidden, opts: [...document.querySelectorAll('#drillUnit option')].map(o => o.value + '|' + o.textContent), sel: document.getElementById('drillUnit').value, overflow: document.getElementById('drillModal').scrollWidth > innerWidth + 1 || document.documentElement.scrollWidth > innerWidth + 1, note: document.getElementById('drillNote').textContent })""")
        pg.screenshot(path=str(SHOTS / 'v23-drill-modal.png'))
        pg.click('#drillModal [data-drill-count="30"]')
        pg.select_option('#drillUnit', 'm3-1')
        pg.wait_for_timeout(150)
        pg.click('#drillGo')
        pg.wait_for_timeout(500)
        done2 = pg.evaluate("""() => ({ doneOpen: !document.getElementById('pdfDoneModal').hidden, drillHidden: document.getElementById('drillModal').hidden, meta: document.getElementById('pdfDoneMeta').textContent, name: document.getElementById('pdfDoneName').textContent, overflow: document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('pdfDoneModal').scrollWidth > innerWidth + 1 })""")
        pg.screenshot(path=str(SHOTS / 'v23-pdf-done-modal-30.png'))
        with pg.expect_download(timeout=20000) as dl2:
            pg.click('#pdfSaveBtn')
        d2 = dl2.value
        p2 = dl_dir / 'v23-drill-m3-1-30.pdf'
        d2.save_as(str(p2))
        pi2 = pdf_info(p2)
        artifacts['drill30'] = {'file': str(p2), 'name': d2.suggested_filename, 'size': pi2['size'], 'pages': pi2['pages'], 'meta': done2.get('meta')}
        chk('G3 드릴 선택 시트: 3학년 1학기 = 종합+단원 6개 옵션 · 30문제 선택 → 「초3-1학기_덧셈과뺄셈」 30문제 PDF(1쪽 30번 문항· / 30문제·정답지 「이 단원 핵심 개념」) · 완성 창 「모두 2쪽 · 30문제」 · 선택 시트 닫힘 · 가로 넘침 0',
            m['open'] and len(m['opts']) == 7 and m['opts'][0].startswith('__mixed__') and not m['overflow'] and ('공유' in m['note']) and
            done2['doneOpen'] and done2['drillHidden'] and not done2['overflow'] and '30문제' in done2['meta'] and '모두 2쪽' in done2['meta'] and
            pi2['pages'] == 2 and '/ 30문제' in pi2['p0'] and '30.' in pi2['p0'] and '이 단원 핵심 개념' in pi2['p1'] and '덧셈과뺄셈' in d2.suggested_filename and '초3-1학기' in d2.suggested_filename,
            [m['opts'][:2], len(m['opts']), m['note'], done2, pi2['pages'], d2.suggested_filename, '30.' in pi2['p0'], '/ 30문제' in pi2['p0']])
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(150)

        # ---------- G5. 오개념 저격(숫자 입력) + 개념 점프 + 복원 ----------
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(3, 2); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(200)
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.startSession({ kind: 'unit', subject: 'math', unitId: 'm3-7' }); }""")
        pg.wait_for_timeout(300)
        q0 = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[0]; return { type: it.src.type, q: it.src.q, ans: it.ans, picked: it.picked, quizPdf: !document.getElementById('quizPdfBtn').hidden, chip: document.getElementById('quizCount').textContent }; }""")
        # 첫 문제가 객관식이면 숫자 입력 단원(m3-1)으로 바꾼다
        if q0['type'] != 'number':
            pg.evaluate("""() => { const T = window.__EL_TEST__; T.startSession({ kind: 'unit', subject: 'math', unitId: 'm3-1' }); }""")
            pg.wait_for_timeout(300)
            q0 = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[0]; return { type: it.src.type, q: it.src.q, ans: it.ans, picked: it.picked, quizPdf: !document.getElementById('quizPdfBtn').hidden, chip: document.getElementById('quizCount').textContent }; }""")
        bad = str(int(q0['ans']) + 100) if str(q0['ans']).lstrip('-').isdigit() else '99999'
        for chx in bad:
            pg.click('#keypad .numkey[data-key="%s"]' % chx)
        pg.click('#keypad .numkey[data-key="ok"]')
        pg.wait_for_timeout(350)
        created_before = pg.evaluate("window.__EL_TEST__.state.stat.solved")
        mis = pg.evaluate("""() => ({ shown: !document.getElementById('misBox').hidden, cap: (document.getElementById('misCap') || {}).textContent, text: document.getElementById('misText').textContent, btnHidden: document.getElementById('misConceptBtn').hidden, btnTxt: document.getElementById('misConceptBtn').textContent, pdfHidden: document.getElementById('misPdfBtn').hidden, pdfTxt: document.getElementById('misPdfBtn').textContent, step: (window.__EL_TEST__.getSession().mis || {}).step, fb: !document.getElementById('feedback').hidden })""")
        pg.screenshot(path=str(SHOTS / 'v23-mis-number.png'))
        chk('G5a 오개념 저격(숫자 입력): 오답 시 「🎯 이 답을 고른 이유」 진단 문구 + 「🎬 이 원리 개념 그림 다시 보기」 버튼 표시(정답이면 숨김)',
            mis['shown'] and mis['cap'] == '🎯 이 답을 고른 이유' and len(mis['text']) >= 12 and not mis['btnHidden'] and mis['btnTxt'] == '🎬 이 원리 개념 그림 다시 보기' and not mis['pdfHidden'] and '1장 드릴 PDF' in mis['pdfTxt'] and mis['step'] is not None and mis['fb'],
            [q0, mis, bad])
        # 개념 점프
        if mis['shown'] and not mis['btnHidden']:
            pg.click('#misConceptBtn')
            pg.wait_for_timeout(450)
            jump = pg.evaluate("""() => ({ conceptVisible: !document.getElementById('screen-concept').hidden, chip: document.getElementById('conceptStepChip').textContent, title: document.getElementById('conceptStepTitle').textContent, quizHidden: document.getElementById('screen-quiz').hidden })""")
            art_step = mis['step']
            chk('G5b 「🎬 이 원리 개념 그림 다시 보기」 → 해당 단원 개념 애니메이션의 진단 단계(%d번째)로 바로 점프' % (art_step + 1),
                jump['conceptVisible'] and jump['quizHidden'] and jump['chip'].split('/')[0].strip() == str(art_step + 1) and len(jump['title']) > 1, [jump, art_step])
            pg.screenshot(path=str(SHOTS / 'v23-mis-concept-jump.png'))
            pg.click('#conceptQuiz')
            pg.wait_for_timeout(400)
            back = pg.evaluate("""() => ({ quizVisible: !document.getElementById('screen-quiz').hidden, fb: !document.getElementById('feedback').hidden, mis: !document.getElementById('misBox').hidden, next: !document.getElementById('nextBtn').hidden, title: document.getElementById('fbTitle').textContent, num: document.getElementById('numDisplay').textContent, solved: window.__EL_TEST__.state.stat.solved, picked: window.__EL_TEST__.getSession().items[0].picked })""")
            chk('G5c 개념 화면에서 문제로 돌아오면 채점·오개념 저격 그대로 복원 · 답 다시 기록 안 됨(중복 0) · 다음 문제 버튼 표시',
                back['quizVisible'] and back['fb'] and back['mis'] and back['next'] and back['solved'] == created_before and '정답' in back['num'], [back, created_before])
            pg.screenshot(path=str(SHOTS / 'v23-quiz-restored.png'))

        # ---------- G6. 오개념 저격: 객관식 UI + 14개 대표 원인 정확도 ----------
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.state.hasGrade = true; T.chooseGrade(4, 2); T.showSubject('math'); }""")
        pg.wait_for_timeout(200)
        # 객관식 문제가 나오는 단원을 골라 오답 클릭
        is_choice = False
        for cand in ['m4-7', 'm3-6', 'm4-9', 'm4-8', 'm5-4', 'm1-2']:
            pg.evaluate("(u) => { const T = window.__EL_TEST__; T.startSession({ kind: 'unit', subject: 'math', unitId: u }); }", cand)
            pg.wait_for_timeout(280)
            is_choice = pg.evaluate("window.__EL_TEST__.getSession().items[0].src.type !== 'number'")
            if is_choice:
                break
        if is_choice:
            pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[0]; const wp = it.opts.findIndex((_, i) => i !== it.ans); document.querySelectorAll('#choices .choice')[wp].click(); }""")
            pg.wait_for_timeout(350)
            mc = pg.evaluate("""() => ({ shown: !document.getElementById('misBox').hidden, text: document.getElementById('misText').textContent, btn: !document.getElementById('misConceptBtn').hidden, unit: window.__EL_TEST__.getSession().items[0].src.unit, q: window.__EL_TEST__.getSession().items[0].src.q.slice(0, 28) })""")
            pg.screenshot(path=str(SHOTS / 'v23-mis-choice.png'))
        else:
            mc = {'shown': False, 'text': 'no choice q', 'btn': False}
        chk('G6a 오개념 저격(객관식): 오답 보기를 고르면 그 보기가 어떤 흔한 실수인지 진단 + 개념 버튼 표시', mc['shown'] and len(mc['text']) >= 12 and mc['btn'], mc)

        MC = pg.evaluate(MIS_CASES)
        artifacts['mis_cases'] = MC
        okN = sum(1 for c in MC['cases'] if c['ok'])
        genN = sum(1 for c in MC['cases'] if c['generic'])
        chk('G6b 대표 오개념 14종 1:1 진단: 받아올림·받아내림 누락 · 연산 순서 · 분모끼리 더하기 · 분수 곱/나눗셈 · 소수점 이동 · 시간/길이 단위 · 넓이 ÷2 · 평균 · 약분 · 대분수 · 원주↔넓이 (%d/14 정확 · 일반 문구 %d)' % (okN, genN),
            okN >= 12 and genN <= 2 and MC['nullOnCorrect'], [(c['unit'], c['want'], c['text'][:34] if c['text'] else None, c['ok']) for c in MC['cases'] if not c['ok']] + [['nullOnCorrect', MC['nullOnCorrect']]])
        # 개념 단계 연결이 대부분 1단계 이상으로 매핑되는지
        mapped = sum(1 for c in MC['cases'] if c['step'] is not None and c['step'] >= 0)
        chk('G6c 진단 → 개념 애니메이션 단계 매핑: 14종 모두 단계 인덱스 산출(제목 존재)', mapped == 14, [(c['unit'], c['step'], c['stitle']) for c in MC['cases']])

        # ---------- G4. 오답 집중 복습지 PDF (오답 노트 흐름) ----------
        # 오답 노트에 실제 오답이 있도록: 위에서 틀린 문제들이 state.wrong 에 쌓였다
        pg.evaluate("window.__EL_TEST__.chooseGrade(3, 2); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(200)
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.startSession({ kind: 'unit', subject: 'math', unitId: 'm3-7' }); }""")
        pg.wait_for_timeout(250)
        # 2문제 더 일부러 틀리기
        for k in range(2):
            qi = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; return { type: it.src.type, ans: it.ans, n: it.opts ? it.opts.length : 0 }; }""")
            if qi['type'] == 'number':
                bb = str(int(qi['ans']) + 10) if str(qi['ans']).lstrip('-').isdigit() else '99999'
                for chx in bb:
                    pg.click('#keypad .numkey[data-key="%s"]' % chx)
                pg.click('#keypad .numkey[data-key="ok"]')
            else:
                pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; const wp = it.opts.findIndex((_, i) => i !== it.ans); document.querySelectorAll('#choices .choice')[wp].click(); }""")
            pg.wait_for_timeout(250)
            if k == 0:
                pg.click('#nextBtn'); pg.wait_for_timeout(200)
        pg.evaluate("window.__EL_TEST__.chooseGrade(3, 2);")
        pg.wait_for_timeout(250)
        # 홈 오답 카드 버튼
        home_wrong = pg.evaluate("""() => ({ badge: document.getElementById('wrongBadge').hidden ? 0 : document.getElementById('wrongBadge').textContent, pdfHidden: document.getElementById('dpWrongPdf').hidden, pdfTxt: document.getElementById('dpWrongPdf').textContent, wrongN: window.__EL_TEST__.state.wrong.length, subTxt: document.getElementById('wrongSub').textContent })""")
        pg.screenshot(path=str(SHOTS / 'v23-home-wrong-pdf.png'))
        chk('G4a 홈 오답 노트 카드: 「틀린 N개 · 유형 M개」 유형 집계 표시 · 오답이 있으면 「🖨️ 오답 복습지 PDF」 버튼 표시(오답 0이면 숨김)',
            home_wrong['wrongN'] >= 2 and not home_wrong['pdfHidden'] and '오답 복습지 PDF' in home_wrong['pdfTxt'] and '유형 ' in home_wrong['subTxt'] and '틀린 ' in home_wrong['subTxt'], home_wrong)
        pg.click('#dpWrongPdf')
        pg.wait_for_timeout(500)
        done3 = pg.evaluate("""() => ({ open: !document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').textContent, meta: document.getElementById('pdfDoneMeta').textContent, note: document.getElementById('pdfDoneNote').textContent, overflow: document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('pdfDoneModal').scrollWidth > innerWidth + 1 })""")
        pg.screenshot(path=str(SHOTS / 'v23-pdf-done-wrong.png'))
        with pg.expect_download(timeout=20000) as dl3:
            pg.click('#pdfSaveBtn')
        d3 = dl3.value
        p3 = dl_dir / 'v23-wrong-review-20.pdf'
        d3.save_as(str(p3))
        pi3 = pdf_info(p3)
        artifacts['wrong20'] = {'file': str(p3), 'name': d3.suggested_filename, 'size': pi3['size'], 'pages': pi3['pages'], 'meta': done3.get('meta')}
        wrong_need = ['오답 집중 복습지', '이름', '날짜', '목표 시간', '걸린 시간', '맞힌 개수', '/ 20문제', '정답지 · 1:1 채점용', '20.', '오답 핵심 팁', '핵심 개념']
        all3n = (pi3['p0'] + pi3['p1'] + pi3['all']).replace(' ', '').replace('\n', '')
        wmiss = [x for x in wrong_need if x.replace(' ', '') not in all3n]
        chk('G4b 오답 복습지 PDF(홈 버튼 → 완성 창 → 다운로드): %%PDF-1.4 · 2쪽 · 「오답 집중 복습지」 · 20문제(오답 부족분은 같은 단원 새 문제) · 정답지 「오답 핵심 팁」·「핵심 개념」 상자 · 완성 창 「모두 2쪽 · 20문제」 · 파일명 오답집중복습지',
            done3['open'] and not done3['overflow'] and '20문제' in done3['meta'] and ('오답 집중 복습지' in done3['note']) and
            pi3['header'].startswith('%PDF-1.') and pi3['pages'] == 2 and pi3['size'] > 100000 and not wmiss and '오답집중복습지' in d3.suggested_filename and ('오답핵심팁' in all3n) and ('핵심개념' in all3n),
            [done3, pi3['header'], pi3['pages'], wmiss, d3.suggested_filename])
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(150)

        # ---------- G7. 패밀리 앱 연결 칩 ----------
        FAM = pg.evaluate(G_FAM)
        artifacts['fam'] = FAM
        expect_map = {}
        bad_fam = list(FAM['bad']) + (['anchors'] if FAM['anchors'] else [])
        for k, v in FAM['byGrade'].items():
            g, sub = k.split(':'); g = int(g)
            ids = [x for x in v.split(',') if x]
            if sub == 'math' and 'race' not in ids: bad_fam.append(k + ':race')
            if sub == 'kor' and ('hanja' not in ids or 'write' not in ids): bad_fam.append(k + ':kor')
            if sub == 'kor' and g >= 5 and 'mk' not in ids: bad_fam.append(k + ':mk')
            if sub == 'kor' and g < 5 and 'mk' in ids: bad_fam.append(k + ':mk-early')
            if sub == 'social' and 'history' not in ids: bad_fam.append(k + ':hist')
            if sub == 'science' and 'hanja' not in ids: bad_fam.append(k + ':hanja')
        chk('G7a 학년·과목별 패밀리 연결 칩: 수학→매쓰 레이싱(+초1~2 한자) · 국어→한자 아지트·한글 맞춤법(+초5~6 중학·고1 국어) · 사회→역사 아지트·한자 아지트 · 과학→한자 아지트 · 모두 from=study 링크 · 버튼(게이트 경유, 직접 링크 0)',
            not bad_fam and len(FAM['byGrade']) >= 20, [bad_fam[:10], FAM['byGrade']])
        chk('G7b 개념 화면·지문 화면에도 연결 칩: 사회 개념 카드→역사/한자 등 · 수학 개념→매쓰 레이싱 · 국어 지문 목록→칩',
            FAM['concept'].get('math') and 'race' in FAM['concept'].get('math', '') and FAM['concept'].get('social', 'none') != 'none' and FAM['passages'] >= 5 and not any('passage' in x for x in bad_fam),
            [FAM['concept'], FAM['passages'], [x for x in bad_fam if 'passage' in x][:3]])
        # 게이트 클릭 실측
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(5, 2); window.__EL_TEST__.showSubject('social');")
        pg.wait_for_timeout(250)
        chip0 = pg.evaluate("""() => { const c = document.querySelector('#unitList [data-fam-chip]'); return { id: c.getAttribute('data-fam-chip'), name: c.getAttribute('data-fam-name'), href: c.getAttribute('data-fam-href') }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-social-chips.png'))
        pg.click('#unitList [data-fam-chip]')
        pg.wait_for_timeout(250)
        gate = pg.evaluate("""() => ({ open: !document.getElementById('gateModal').hidden, name: document.getElementById('gateSub').textContent, href: document.getElementById('gateLink').getAttribute('href'), target: document.getElementById('gateLink').getAttribute('target') || '' })""")
        pg.screenshot(path=str(SHOTS / 'v23-family-gate.png'))
        pg.click('#gateCancel')
        pg.wait_for_timeout(150)
        chk('G7c 연결 칩 클릭 → 기존 부모님 확인 게이트(곱셈 문제) 열림 · 이동 링크 = 칩의 from=study 주소 · 닫기 동작',
            gate['open'] and chip0['name'] in gate['name'] and gate['href'] == chip0['href'] and not pg.evaluate("!document.getElementById('gateModal').hidden"), [chip0, gate])

        # ---------- G8. 가족끼리 공부대결 미포함 · 저장소 키 격리 ----------
        html_text = (HS / 'elementary' / 'index.html').read_text(encoding='utf-8')
        mini_text = (WS / 'mini-apps' / 'grade2-study' / 'index.html').read_text(encoding='utf-8')
        keys_now = pg.evaluate("Object.keys(localStorage)")
        bad_keys = [k for k in keys_now if not (k.startswith('el:v2:') or k == 'hj.envProbe')]
        chk('G8 가족끼리 공부대결 기능 없음(본문에 ‘공부대결’·‘가족 대결’ 없음) · localStorage 키 el:v2: 격리 유지',
            ('공부대결' not in html_text) and ('공부대결' not in mini_text) and ('가족 대결' not in html_text) and not bad_keys and any(k.startswith('el:v2:') for k in keys_now),
            [bad_keys[:6], keys_now[:8]])

        # ---------- W. v21 약점 개념 바로 복습 ----------
        # W0: v21 모듈·DOM 준비 확인
        w0 = pg.evaluate("""() => { const T = window.__EL_TEST__; return { boost: typeof T.X21BOOST, weak: typeof T.X21WEAK, weakPanel: !!document.getElementById('weakPanel'), pdfDone: !!document.getElementById('pdfDoneModal'), pdfSave: !!document.getElementById('pdfSaveBtn'), fallback: typeof T.fallbackTip, buildWeak: typeof T.buildWeakQueue }; }""")
        chk('W0 v21 모듈·UI 준비: X21BOOST·X21WEAK·약점 패널·PDF 완성 창·약점 큐 빌더 로드', all(v not in (None, 'undefined', False) for v in w0.values()), w0)

        # W1. 수학 단원 완료 → 약점 패널 → 개념 그림 점프 → 이 유형만 다시 풀기
        pg.evaluate("""() => { const T = window.__EL_TEST__; try { localStorage.removeItem(T.K.wrong + '6'); localStorage.removeItem(T.K.stat + '6'); } catch (e) {} T.state.hasGrade = true; T.chooseGrade(6, 1); T.showSubject('math'); T.startSession({ kind: 'unit', subject: 'math', unitId: 'm6-1' }); }""")
        pg.wait_for_timeout(300)
        for k in range(2):
            ans_item(pg, correct=False)
            if k == 0:
                pg.click('#nextBtn'); pg.wait_for_timeout(200)
        W1pre = pg.evaluate("""() => { const T = window.__EL_TEST__; const w = T.state.wrong[0] || {}; return { wrongN: T.state.wrong.length, pick: w.pick || '', misText: w.misText || '', misStep: w.misStep }; }""")
        answer_all(pg, correct=True)
        W1 = pg.evaluate("""() => { const T = window.__EL_TEST__; const g = T.getWeakUi().groups; return { res: !document.getElementById('screen-result').hidden, hidden: document.getElementById('weakPanel').hidden, sub: document.getElementById('weakSub').textContent, groups: g.map(x => ({ u: x.unitId, s: x.subject, c: x.count, step: x.step, st: x.stepTitle, title: x.title })), rows: document.querySelectorAll('#weakList .weak-row').length, btns: [...document.querySelectorAll('#weakList .weak-row button')].map(b => b.textContent), weakPdf: document.querySelectorAll('#weakList [data-weak-pdf]').length, reviewBtns: document.querySelectorAll('#wrongReviewList .review-concept').length, wrongN: T.state.wrong.length, reviewShown: !document.getElementById('wrongReview').hidden, reviewItems: document.querySelectorAll('#wrongReviewList .review-item').length }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-result-weak-math.png'))
        chk('W1a 수학 단원 완료 결과: 「약점 개념 바로 복습」 패널 — 틀린 문제를 1개 유형(m6-1)으로 묶어 「🔥 이 유형만 다시 풀기」+「🎬 개념 그림 보기」+「🖨️ 드릴 PDF」 버튼 · 개념 단계 연결 · 틀린 문제마다 「🎬 개념 다시 보기」 버튼 · 오답 노트에 고른 답·오개념 진단 저장',
            W1['res'] and not W1['hidden'] and W1['rows'] == 1 and W1['groups'][0]['u'] == 'm6-1' and W1['groups'][0]['s'] == 'math' and W1['groups'][0]['c'] >= 2 and W1['groups'][0]['step'] is not None and len(W1['groups'][0]['st']) > 1 and any('이 유형만 다시 풀기' in b for b in W1['btns']) and any('🎬 개념 그림 보기' in b for b in W1['btns']) and any('드릴 PDF' in b for b in W1['btns']) and W1['weakPdf'] == 1 and W1['reviewShown'] and W1['reviewItems'] >= 2 and W1['reviewBtns'] == W1['reviewItems'] and W1['wrongN'] >= 1 and W1pre['wrongN'] >= 2 and W1pre['misText'] and W1pre['pick'],
            [W1, W1pre])
        # 가로(844×390) 약점 결과 패널 넘침 0
        pg.set_viewport_size({'width': 844, 'height': 390}); pg.wait_for_timeout(250)
        land_weak = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-result').scrollWidth > document.getElementById('screen-result').clientWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v23-landscape-result-weak.png'))
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(250)
        # W1b 결과에서 개념 그림 바로 열기 → 오개념 단계 → 결과 복귀
        pg.click('#weakList [data-weak-concept]'); pg.wait_for_timeout(500)
        W1b = pg.evaluate("""() => ({ vis: !document.getElementById('screen-concept').hidden, chip: document.getElementById('conceptStepChip').textContent.trim(), title: document.getElementById('conceptStepTitle').textContent, btn: document.getElementById('conceptQuiz').textContent, resHidden: document.getElementById('screen-result').hidden })""")
        pg.screenshot(path=str(SHOTS / 'v23-result-concept-jump.png'))
        pg.click('#conceptQuiz'); pg.wait_for_timeout(400)
        W1b2 = pg.evaluate("""() => ({ res: !document.getElementById('screen-result').hidden, weak: !document.getElementById('weakPanel').hidden, rows: document.querySelectorAll('#weakList .weak-row').length })""")
        chk('W1b 결과 「🎬 개념 그림 보기」 → 오개념 진단 단계(m6-1 %d번째)로 바로 점프 · 버튼 「← 결과로 돌아가기」 → 결과 화면 그대로 복귀 · 가로 결과 패널 넘침 0' % (W1['groups'][0]['step'] + 1),
            W1b['vis'] and W1b['resHidden'] and W1b['chip'].split('/')[0].strip() == str(W1['groups'][0]['step'] + 1) and '결과로 돌아가기' in W1b['btn'] and W1b2['res'] and W1b2['weak'] and W1b2['rows'] == 1 and not land_weak, [W1b, W1b2, land_weak])
        # W1c 「이 유형만 다시 풀기」 → 같은 단원 오답 + 같은 단원 새 문제
        wrong_txts = pg.evaluate("""() => window.__EL_TEST__.state.wrong.filter(w => (w.q && w.q.unit === 'm6-1')).map(w => w.q.q)""")
        pg.click('#weakList [data-weak-retry]'); pg.wait_for_timeout(400)
        W1c = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); return { kind: s.kind, mode: document.getElementById('quizMode').textContent, n: s.items.length, units: [...new Set(s.items.map(i => i.src.unit))], qs: s.items.map(i => i.src.q), qvis: !document.getElementById('screen-quiz').hidden, overflow: document.documentElement.scrollWidth > innerWidth + 1 }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-weak-quiz.png'))
        hit_wrong = sum(1 for wq in wrong_txts if wq in W1c['qs'])
        chk('W1c 「🔥 이 유형만 다시 풀기」 → 「약점 복습」 세션: 전부 m6-1 한 단원 · 틀린 문제 %d/%d개 포함 + 모자란 만큼 같은 단원 새 문제로 5문제 구성 · 제목 「약점 복습 · ① 분수의 나눗셈」 · 가로 넘침 0' % (hit_wrong, len(wrong_txts)),
            W1c['kind'] == 'weak' and W1c['mode'].startswith('약점 복습') and '분수의 나눗셈' in W1c['mode'] and W1c['qvis'] and not W1c['overflow'] and W1c['units'] == ['m6-1'] and W1c['n'] == 5 and hit_wrong == len(wrong_txts) and len(wrong_txts) >= 2, [W1c['kind'], W1c['mode'], W1c['n'], W1c['units'], hit_wrong, len(wrong_txts)])
        # W1d 약점 세션에서 모두 맞히면 오답이 지워지고 결과 약점 패널이 사라진다
        answer_all(pg, correct=True)
        W1d = pg.evaluate("""() => ({ res: !document.getElementById('screen-result').hidden, kind: window.__EL_TEST__.getSession() ? window.__EL_TEST__.getSession().kind : '', weakHidden: document.getElementById('weakPanel').hidden, wrongN: window.__EL_TEST__.state.wrong.filter(w => w.q && w.q.unit === 'm6-1').length, score: document.getElementById('scoreText').textContent })""")
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.chooseGrade(6, 1); }""")
        pg.wait_for_timeout(300)
        W1d2 = pg.evaluate("""() => ({ home: !document.getElementById('screen-home').hidden, sub: document.getElementById('wrongSub').textContent, pdfHidden: document.getElementById('dpWrongPdf').hidden, badgeHidden: document.getElementById('wrongBadge').hidden })""")
        chk('W1d 약점 복습에서 모두 맞히면 오답 노트 m6-1 오답 0개로 지워짐 · 결과 약점 패널 숨김 · 홈 오답 카드 「틀린 문제 없음」·PDF 버튼 숨김',
            W1d['res'] and W1d['kind'] == 'weak' and W1d['weakHidden'] and W1d['wrongN'] == 0 and W1d['score'].strip().startswith('5 / 5') and W1d2['home'] and W1d2['sub'] == '틀린 문제 없음' and W1d2['pdfHidden'] and W1d2['badgeHidden'], [W1d, W1d2])

        # W2. 비수학(국어 맞춤법) 오답 → 핵심 개념 상자 → 개념 그림 카드 → 복원 → 결과 약점 패널
        pg.evaluate("""() => { const T = window.__EL_TEST__; try { localStorage.removeItem(T.K.wrong + '4'); localStorage.removeItem(T.K.stat + '4'); } catch (e) {} T.state.hasGrade = true; T.chooseGrade(4, 1); T.showSubject('kor'); T.startSession({ kind: 'unit', subject: 'kor', unitId: 'g4spell' }); }""")
        pg.wait_for_timeout(300)
        ans_item(pg, correct=False)
        pg.wait_for_timeout(250)
        W2a = pg.evaluate("""() => { const T = window.__EL_TEST__; return { shown: !document.getElementById('misBox').hidden, cap: document.getElementById('misCap').textContent, text: document.getElementById('misText').textContent, btn: document.getElementById('misConceptBtn').textContent, btnHidden: document.getElementById('misConceptBtn').hidden, pdfHidden: document.getElementById('misPdfBtn').hidden, pdfTxt: document.getElementById('misPdfBtn').textContent, btnsCls: document.getElementById('misBtns').className, want: T.X21BOOST.coreFor(4, 'g4spell'), ex: document.getElementById('fbEx').textContent, solved: T.state.stat.solved, stored: (T.state.wrong[0] || {}), q: T.getSession().items[T.getSession().idx].src.q }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-nonmath-core-box.png'))
        chk('W2a 비수학(국어 맞춤법) 오답: 「📖 이 문제의 핵심 개념」 상자 — g4spell 단원 핵심 개념 한 줄 표시 + 「📖 관련 개념 그림 바로 보기」·「🖨️ 이 단원 1장 드릴 PDF」 버튼 나란히 · 오답 노트에 고른 답·핵심 개념 저장',
            W2a['shown'] and W2a['cap'] == '📖 이 문제의 핵심 개념' and W2a['text'] == W2a['want'] and len(W2a['text']) >= 20 and not W2a['btnHidden'] and W2a['btn'] == '📖 관련 개념 그림 바로 보기' and not W2a['pdfHidden'] and '1장 드릴 PDF' in W2a['pdfTxt'] and W2a['btnsCls'] == 'mis-btns' and W2a['stored'].get('misText') == W2a['want'] and bool(W2a['stored'].get('pick')) and W2a['ex'],
            [W2a['shown'], W2a['cap'], W2a['text'], W2a['want'], W2a['btn'], W2a['btnHidden'], W2a['stored'].get('misText'), W2a['stored'].get('pick')])
        pg.click('#misConceptBtn'); pg.wait_for_timeout(500)
        W2b = pg.evaluate("""() => ({ vis: !document.getElementById('screen-concept').hidden, kicker: document.getElementById('conceptKicker').textContent, chip: document.getElementById('conceptStepChip').textContent.trim(), title: document.getElementById('conceptStepTitle').textContent, btn: document.getElementById('conceptQuiz').textContent, svg: !!document.querySelector('#conceptStage svg, #conceptStage .vc-tbl'), quizHidden: document.getElementById('screen-quiz').hidden, overflow: document.documentElement.scrollWidth > innerWidth + 1 })""")
        pg.screenshot(path=str(SHOTS / 'v23-nonmath-concept-card.png'))
        pg.click('#conceptQuiz'); pg.wait_for_timeout(400)
        W2b2 = pg.evaluate("""() => { const T = window.__EL_TEST__; return { quiz: !document.getElementById('screen-quiz').hidden, mis: !document.getElementById('misBox').hidden, cap: document.getElementById('misCap').textContent, text: document.getElementById('misText').textContent, solved: T.state.stat.solved, picked: T.getSession().items[0].picked }; }""")
        chk('W2b 「📖 관련 개념 그림 바로 보기」 → g4spell 개념 그림 카드(그림 카드 · 관련 단계)로 바로 열기 · 「← 문제로 돌아가기」 → 채점·핵심 개념 상자 복원 · 답 중복 기록 0 · 가로 넘침 0',
            W2b['vis'] and W2b['quizHidden'] and not W2b['overflow'] and '그림 카드' in W2b['kicker'] and W2b['svg'] and len(W2b['title']) > 1 and W2b['chip'].split('/')[0].strip().isdigit() and '문제로 돌아가기' in W2b['btn'] and W2b2['quiz'] and W2b2['mis'] and W2b2['cap'] == '📖 이 문제의 핵심 개념' and W2b2['text'] == W2a['want'] and W2b2['solved'] == W2a['solved'] and W2b2['picked'] is not None,
            [W2b, W2b2, W2a['solved']])
        # 나머지 맞은 것으로 → 결과 약점 패널
        answer_all(pg, correct=True)
        W2c = pg.evaluate("""() => { const T = window.__EL_TEST__; const g = T.getWeakUi().groups; return { res: !document.getElementById('screen-result').hidden, hidden: document.getElementById('weakPanel').hidden, groups: g.map(x => ({ u: x.unitId, s: x.subject, c: x.count, step: x.step, st: x.stepTitle })), btns: [...document.querySelectorAll('#weakList .weak-row button')].map(b => b.textContent), signal: T.X21BOOST.cardStepFor(4, 'g4spell', T.getSession().wrongItems[0].src.q) }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-result-weak-kor.png'))
        chk('W2c 비수학 단원 완료 결과: 약점 패널에 「국어 · 맞춤법」 유형 1문제 · 개념 단계 제목(%s) · 「🔥 이 유형만 다시 풀기」+「📖 개념 그림 보기」 버튼' % W2c['groups'][0]['st'],
            W2c['res'] and not W2c['hidden'] and len(W2c['groups']) == 1 and W2c['groups'][0]['u'] == 'g4spell' and W2c['groups'][0]['s'] == 'kor' and W2c['groups'][0]['c'] == 1 and len(W2c['groups'][0]['st']) > 1 and any('📖 개념 그림 보기' in b for b in W2c['btns']) and any('이 유형만 다시 풀기' in b for b in W2c['btns']),
            W2c)
        pg.click('#weakList [data-weak-concept]'); pg.wait_for_timeout(500)
        W2d = pg.evaluate("""() => ({ vis: !document.getElementById('screen-concept').hidden, kicker: document.getElementById('conceptKicker').textContent, btn: document.getElementById('conceptQuiz').textContent, chip: document.getElementById('conceptStepChip').textContent.trim(), title: document.getElementById('conceptStepTitle').textContent })""")
        pg.click('#conceptQuiz'); pg.wait_for_timeout(350)
        W2d2 = pg.evaluate("""() => ({ res: !document.getElementById('screen-result').hidden, weak: !document.getElementById('weakPanel').hidden })""")
        chk('W2d 결과의 「📖 개념 그림 보기」 → 해당 단계(%s)의 개념 그림 카드 바로 열기 · 「← 결과로 돌아가기」 → 결과 복귀' % W2d['title'],
            W2d['vis'] and '그림 카드' in W2d['kicker'] and '결과로 돌아가기' in W2d['btn'] and W2d['chip'].split('/')[0].strip() == str(W2c['groups'][0]['step'] + 1) and W2d2['res'] and W2d2['weak'], [W2d, W2d2, W2c['groups'][0]['step']])
        # 결과에서 「이 유형만 다시 풀기」(비수학)
        pg.click('#weakList [data-weak-retry]'); pg.wait_for_timeout(400)
        W2e = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); return { kind: s.kind, mode: document.getElementById('quizMode').textContent, n: s.items.length, units: [...new Set(s.items.map(i => i.src.unit))], subs: [...new Set(s.items.map(i => i.src.sub))], hasPassage: s.items.some(i => !!i.src.passage) }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-weak-quiz-kor.png'))
        chk('W2e 비수학 「🔥 이 유형만 다시 풀기」 → g4spell 한 단원만 5문제(오답+같은 단원 새 문제) 「약점 복습 · 맞춤법」 세션',
            W2e['kind'] == 'weak' and W2e['mode'].startswith('약점 복습') and '맞춤법' in W2e['mode'] and W2e['units'] == ['g4spell'] and W2e['subs'] == ['kor'] and W2e['n'] == 5 and not W2e['hasPassage'], W2e)
        pg.click('#quitBtn'); pg.wait_for_timeout(250)

        # W3. 오답 노트(섞인 여러 단원) → 결과 유형별 묶기 → 홈 카드 유형 집계
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.chooseGrade(4, 1); T.showSubject('math'); T.startSession({ kind: 'unit', subject: 'math', unitId: 'm4-3' }); }""")
        pg.wait_for_timeout(300)
        ans_item(pg, correct=False)
        pg.click('#quitBtn'); pg.wait_for_timeout(200)
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.showSubject('kor'); T.startSession({ kind: 'unit', subject: 'kor', unitId: 'g4vocab' }); }""")
        pg.wait_for_timeout(300)
        ans_item(pg, correct=False)
        pg.click('#quitBtn'); pg.wait_for_timeout(200)
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.chooseGrade(4, 1); }""")
        pg.wait_for_timeout(300)
        W3a = pg.evaluate("""() => ({ home: !document.getElementById('screen-home').hidden, sub: document.getElementById('wrongSub').textContent, badge: document.getElementById('wrongBadge').textContent, pdfHidden: document.getElementById('dpWrongPdf').hidden, wrongN: window.__EL_TEST__.state.wrong.length })""")
        pg.screenshot(path=str(SHOTS / 'v23-home-wrong-weaktypes.png'))
        chk('W3a 홈 오답 노트 카드: 여러 단원 오답이 쌓이면 「틀린 %s개 · 유형 3개」 유형 집계 표시 · 오답 복습지 버튼 유지' % W3a['wrongN'],
            W3a['home'] and W3a['wrongN'] == 3 and '유형 3개' in W3a['sub'] and ('틀린 3개' in W3a['sub']) and not W3a['pdfHidden'] and W3a['badge'] == '3', W3a)
        pg.click('#dpWrong'); pg.wait_for_timeout(400)
        W3b = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); return { kind: s.kind, mode: document.getElementById('quizMode').textContent, n: s.items.length, units: s.items.map(i => i.src.unit) }; }""")
        answer_all(pg, correct=False)
        W3c = pg.evaluate("""() => { const T = window.__EL_TEST__; const g = T.getWeakUi().groups; return { res: !document.getElementById('screen-result').hidden, hidden: document.getElementById('weakPanel').hidden, rows: document.querySelectorAll('#weakList .weak-row').length, units: g.map(x => x.unitId).sort(), titles: g.map(x => x.title), btns: document.querySelectorAll('#weakList .weak-row button').length, weakPdf: document.querySelectorAll('#weakList [data-weak-pdf]').length, reviewBtns: document.querySelectorAll('#wrongReviewList .review-concept').length, wrongN: T.state.wrong.length, reviewItems: document.querySelectorAll('#wrongReviewList .review-item').length }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-result-weak-wrongnote.png'))
        chk('W3b 오답 노트(섞인 3단원) → 다시 틀리면 결과 「약점 개념 바로 복습」이 3개 유형(맞춤법·어휘·곱셈과 나눗셈)으로 묶고 유형마다 다시 풀기·개념 그림·드릴 PDF 버튼(9개)과 틀린 문제마다 개념 버튼 표시 · 오답 노트 3개 유지 · 틀린 문제 목록 유지',
            W3b['kind'] == 'wrong' and W3b['mode'] == '오답 노트' and W3b['n'] == 3 and W3c['res'] and not W3c['hidden'] and W3c['rows'] == 3 and W3c['units'] == ['g4spell', 'g4vocab', 'm4-3'] and W3c['btns'] == 9 and W3c['weakPdf'] == 3 and W3c['wrongN'] == 3 and W3c['reviewItems'] == 3 and W3c['reviewBtns'] == 3,
            [W3b, W3c])
        # W3d 유형 묶음에서 첫 유형만 다시 풀기
        first_u = pg.evaluate("window.__EL_TEST__.getWeakUi().groups[0].unitId")
        pg.click('#weakList [data-weak-retry]'); pg.wait_for_timeout(400)
        W3d = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); return { kind: s.kind, n: s.items.length, units: [...new Set(s.items.map(i => i.src.unit))], mode: document.getElementById('quizMode').textContent }; }""")
        chk('W3d 오답 노트 결과의 유형(%s) 「🔥 이 유형만 다시 풀기」 → 그 단원만 약점 복습 세션' % first_u,
            W3d['kind'] == 'weak' and W3d['units'] == [first_u] and W3d['n'] >= 5 and W3d['mode'].startswith('약점 복습'), W3d)

        # W4. 비수학 개념 카드 관련 단계 찾기 정확도 (5개 대표 문항)
        W4 = pg.evaluate("""() => {
          const T = window.__EL_TEST__;
          const cases = [
            [1, 'g1jamo', '받침이 있는 낱말을 고르세요.', '받침'],
            [3, 'g3vocab', '높임말을 바르게 쓴 것은 무엇인가요?', '높임'],
            [3, 'soc:2', '과거에 대한 설명으로 알맞은 것은?', '과거'],
            [4, 'sci4:5', '물이 수증기로 바뀌는 것을 무엇이라고 할까요?', '증발'],
            [5, 'soc5:6', '고조선은 어떤 나라인가요?', '고조선'],
          ];
          const out = cases.map(c => {
            const step = T.X21BOOST.cardStepFor(c[0], c[1], c[2]);
            const hc = T.hcOf(c[0], c[1]);
            const st = hc && hc.st[step] ? (hc.st[step].t + ' ' + hc.st[step].s) : '';
            return { g: c[0], uid: c[1], step: step, title: hc && hc.st[step] ? hc.st[step].t : '', want: c[3], hit: st.indexOf(c[3]) >= 0 };
          });
          return out;
        }""")
        W4ok = sum(1 for c in W4 if c['hit'])
        chk('W4 비수학 문항→개념 그림 카드 관련 단계 찾기: 대표 5문항 중 %d/5이 해당 낱말이 있는 단계로 연결(받침·높임·과거·증발·고조선)' % W4ok, W4ok >= 4, W4)

        # W5. 약점 복습 흐름 스크린샷용 결과 화면으로 복귀 정리
        pg.evaluate("""() => { const T = window.__EL_TEST__; if (T.getSession()) { document.getElementById('quitBtn').click(); } }""")
        pg.wait_for_timeout(200)

        # ========== V. v22 정복률 보드 · 전 과목 1장 드릴 PDF · 오답→개념 연결 ==========
        # V0: v22 모듈·DOM 준비
        v0 = pg.evaluate("""() => { const T = window.__EL_TEST__; return { board: typeof T.X22BOARD, showBoard: typeof T.showBoard, getUi: typeof T.getBoardUi, drill: typeof T.makeUnitDrill, canDrill: typeof T.canDrillUnit, screen: !!document.getElementById('screen-board'), homeCard: !!document.getElementById('homeBoard'), misPdf: !!document.getElementById('misPdfBtn'), covers: typeof T.X20PDF.covers, unitSheet: typeof T.X20DRILL.unitSheet, body: !!document.getElementById('boardBody') }; }""")
        chk('V0 v22 모듈·UI 준비: X22BOARD·정복률 보드 화면·홈 보드 카드·오답 PDF 버튼·X20PDF.covers·X20DRILL.unitSheet 로드', all(v not in (None, 'undefined', False) for v in v0.values()), v0)

        # VSEED. 저장소 초기화 후 정해진 기록 심기 (2학년 1학기: 수학 1 정복·1 학습 중·국어 1·통합 1 약점 / 3학년 1학기: 수학 1 정복·국어 1 약점)
        VSEED = pg.evaluate("""() => {
          const T = window.__EL_TEST__;
          for (let g = 1; g <= 6; g++) { try { localStorage.removeItem(T.K.stat + g); localStorage.removeItem(T.K.wrong + g); } catch (e) {} }
          const u = (g, sub, sem) => T.unitsForSem(g, sub, sem).filter(x => x.type !== 'passages').map(x => x.id);
          const ids = { g2k: u(2, 'kor', 1), g2m: u(2, 'math', 1), g2i: u(2, 'integ', 1), g3k: u(3, 'kor', 1), g3m: u(3, 'math', 1), g4k: u(4, 'kor', 1) };
          const nm = (g, sub, id) => { const x = T.buildUnitObjs(g, sub).find(z => z.id === id); return x ? ((x.num ? x.num + ' ' : '') + x.name) : id; };
          const qFor = (unit) => T.BANK.find(q => q.unit === unit && !q.passage) || null;
          const q2i = qFor(ids.g2i[0]);
          const q3k = qFor(ids.g3k[0]);
          const stat2 = { solved: 25, correct: 21, streak: 0, lastDate: '', today: { date: '', n: 0 }, units: {} };
          stat2.units[ids.g2m[0]] = { solved: 12, correct: 11 };
          stat2.units[ids.g2m[1]] = { solved: 4, correct: 3 };
          stat2.units[ids.g2k[0]] = { solved: 3, correct: 1 };
          stat2.units[ids.g2i[0]] = { solved: 6, correct: 6 };
          const wrong2 = [ { k: 'b:' + q2i.id, at: 1000 } ];
          const stat3 = { solved: 20, correct: 18, streak: 0, lastDate: '', today: { date: '', n: 0 }, units: {} };
          stat3.units[ids.g3m[1]] = { solved: 10, correct: 9 };
          const wrong3 = [ { k: 'b:' + q3k.id, at: 2000 } ];
          localStorage.setItem(T.K.stat + '2', JSON.stringify(stat2));
          localStorage.setItem(T.K.wrong + '2', JSON.stringify(wrong2));
          localStorage.setItem(T.K.stat + '3', JSON.stringify(stat3));
          localStorage.setItem(T.K.wrong + '3', JSON.stringify(wrong3));
          T.chooseGrade(2, 1);
          return { ids: ids, q2i: q2i.id, q3k: q3k.id,
            names: { g2k0: nm(2, 'kor', ids.g2k[0]), g2m0: nm(2, 'math', ids.g2m[0]), g2m1: nm(2, 'math', ids.g2m[1]), g2i0: nm(2, 'integ', ids.g2i[0]), g3k0: nm(3, 'kor', ids.g3k[0]), g3m0: nm(3, 'math', ids.g3m[0]), g4k0: nm(4, 'kor', ids.g4k[0]) } };
        }""")
        VIDS = VSEED['ids']; VN = VSEED['names']
        VEXP = pg.evaluate("""(ids) => { const T = window.__EL_TEST__; const s = T.X22BOARD.summarize(); const f = s.units.filter(u => u.status === 'weak').map(u => u.unitId);
          return { totals: s.totals, weak: f, totalUnits: s.units.length, cat: T.X22BOARD.catalog().length, g2s1: (s.grades[2] || {}).sems ? s.grades[2].sems[1] : null, g3s1: s.grades[3].sems[1], tags: T.X22BOARD.catalog().filter(u => u.grade === 2 && u.sem === 1).length }; }""", VIDS)

        # V1. 홈 정복률 보드 진입 카드 + 보드 첫 화면 (전체 요약 · 12칸 · 과목 · 약점 모아보기)
        V1 = pg.evaluate("""() => { const T = window.__EL_TEST__; return { home: !document.getElementById('screen-home').hidden, hero: !!document.getElementById('homeBoard'), heroB: (document.querySelector('#homeBoard .bh-tx b') || {}).textContent || '', heroSub: document.getElementById('homeBoardSub').textContent, heroPct: document.getElementById('homeBoardPct').textContent, info: T.X22BOARD.homeSummary() }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-home-board-card.png'))
        chk('V1a 홈 「정복률 보드」 진입 카드: 전 학년 252단원 정복 2 · 약점 3 · 정복률 0.8% 요약 표시',
            V1['home'] and V1['hero'] and V1['heroB'] == '정복률 보드' and '정복 2/252단원' in V1['heroSub'] and '약점 3단원' in V1['heroSub'] and V1['heroPct'] == '0.8%' and V1['info']['total'] == 252 and V1['info']['done'] == 2 and V1['info']['weak'] == 3 and V1['info']['learning'] == 1,
            [V1, VEXP['totals']])
        chk('V1b 정복률 집계 정확도: 전 학년 252단원 = 정복 2 · 학습 중 1 · 약점 3 · 시작 전 246 · 약점 단원 = 2학년 국어/통합 · 3학년 국어 3단원',
            VEXP['totalUnits'] == 252 and VEXP['cat'] == 252 and VEXP['totals']['done'] == 2 and VEXP['totals']['learning'] == 1 and VEXP['totals']['weak'] == 3 and VEXP['totals']['new'] == 246 and sorted(VEXP['weak']) == sorted([VIDS['g2k'][0], VIDS['g2i'][0], VIDS['g3k'][0]]) and VEXP['g2s1']['total'] == VEXP['tags'] and VEXP['g2s1']['done'] == 1 and VEXP['g2s1']['learning'] == 1 and VEXP['g2s1']['weak'] == 2,
            [VEXP['totals'], VEXP['weak'], VEXP['g2s1'], VEXP['tags']])
        pg.click('#homeBoard'); pg.wait_for_timeout(500)
        V2 = pg.evaluate("""() => ({ board: !document.getElementById('screen-board').hidden, homeHidden: document.getElementById('screen-home').hidden,
          ring: document.querySelector('.bd-ring b').textContent, sumT: document.querySelector('.bd-sum-t').textContent.replace(/\\s+/g, ' ').trim(),
          legend: [...document.querySelectorAll('.bd-legend .bd-st')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
          sems: document.querySelectorAll('.bd-sem').length,
          tile21: document.querySelector('.bd-sem[data-board-grade="2"][data-board-sem="1"]').textContent.replace(/\\s+/g, ' ').trim(),
          tile21on: document.querySelector('.bd-sem[data-board-grade="2"][data-board-sem="1"]').getAttribute('aria-pressed'),
          tile31: document.querySelector('.bd-sem[data-board-grade="3"][data-board-sem="1"]').textContent.replace(/\\s+/g, ' ').trim(),
          subs: document.querySelectorAll('.bd-sub').length,
          gradeTitle: document.getElementById('boardGradeTitle').textContent.replace(/\\s+/g, ' ').trim(),
          weakRows: document.querySelectorAll('.bd-weaks .bd-wrow').length,
          weakTitle: (document.getElementById('boardWeakTitle') || {}).textContent.replace(/\\s+/g, ' ').trim(),
          bodyTxt: document.getElementById('boardBody').textContent,
          over: document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-board').scrollWidth > document.getElementById('screen-board').clientWidth + 1 })""")
        pg.screenshot(path=str(SHOTS / 'v23-board-overview.png'))
        chk('V1c 보드 첫 화면: 전체 정복률 0.8% 고리 · 「전 학년 252단원 중 2단원 정복」 · 상태 4종(정복 2·학습 중 1·약점 3·시작 전 246) · 학년/학기 12칸(2-1 선택 7.7%·정복 1/13·🎯2) · 2학년 1학기 과목 3개 · 전 학년 약점 3단원 모아보기 · 가로 넘침 0',
            V2['board'] and V2['homeHidden'] and V2['ring'] == '0.8%' and V2['sumT'] == '전 학년 252단원 중 2단원 정복' and V2['legend'] == ['🏆 정복 2', '📘 학습 중 1', '🎯 약점 3', '⬜ 시작 전 246'] and V2['sems'] == 12 and V2['tile21on'] == 'true' and '2학년 1학기' in V2['tile21'] and '정복 1/13' in V2['tile21'] and '🎯 2' in V2['tile21'] and '7.7%' in V2['tile21'] and '3학년 1학기' in V2['tile31'] and '정복 1/23' in V2['tile31'] and V2['subs'] == 3 and '2학년 1학기 과목별' in V2['gradeTitle'] and V2['weakRows'] == 3 and '전 학년 3단원' in V2['weakTitle'] and 'undefined' not in V2['bodyTxt'] and 'NaN' not in V2['bodyTxt'] and not V2['over'],
            [V2['ring'], V2['sumT'], V2['legend'], V2['sems'], V2['tile21'], V2['tile31'], V2['subs'], V2['gradeTitle'], V2['weakRows'], V2['weakTitle'], V2['over']])

        # V2. 과목 펼침 → 단원 카드 상태·진행률·버튼(바로 학습/1장 드릴 PDF/약점 다시 풀기)
        pg.click('[data-board-sub="math"]'); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('[data-board-sub=\"math\"]').scrollIntoView({ block: 'start' })"); pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v23-board-math-units.png'))
        V3 = pg.evaluate("""(ids) => { const T = window.__EL_TEST__; const cards = [...document.querySelectorAll('.bd-units .bd-unit')];
          const info = (uid) => { const c = document.querySelector('.bd-unit[data-bd-unit="' + uid + '"]'); if (!c) return null; const a = c.querySelector('.bd-act'); return { txt: c.querySelector('.bd-card').textContent.replace(/\\s+/g, ' ').trim(), pdf: !!c.querySelector('[data-board-pdf]'), weak: !!c.querySelector('[data-board-weak]'), cardH: Math.round(c.querySelector('.bd-card').getBoundingClientRect().height), actH: Math.round(a.getBoundingClientRect().height) }; };
          return { openSub: T.getBoardUi().openSub, units: cards.length, pdfs: document.querySelectorAll('.bd-units [data-board-pdf]').length, weaks: document.querySelectorAll('.bd-units [data-board-weak]').length, m0: info(ids.g2m[0]), m1: info(ids.g2m[1]), cardW: Math.round((cards[0] || { getBoundingClientRect: () => ({ width: 0 }) }).getBoundingClientRect().width), over: document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-board').scrollWidth > document.getElementById('screen-board').clientWidth + 1 }; }""", VIDS)
        chk('V2a 수학 과목 펼침: 2학년 1학기 수학 6단원 카드 = 「🏆 정복 · 푼 문제 12+ · 정답률 92%」 / 「📘 학습 중 · 푼 문제 4/10 · 정답률 75%」 · 카드마다 「🖨️ 1장 드릴 PDF」(높이 44px+) · 약점 단원만 「🔥 약점 다시 풀기」 · 2열 배치 가로 넘침 0',
            V3['openSub'] == 'math' and V3['units'] == len(VIDS['g2m']) and V3['units'] == 6 and V3['pdfs'] == 6 and V3['weaks'] == 0 and V3['m0'] and '🏆 정복' in V3['m0']['txt'] and '푼 문제 12+' in V3['m0']['txt'] and '정답률 92%' in V3['m0']['txt'] and V3['m0']['pdf'] and not V3['m0']['weak'] and V3['m1'] and '📘 학습 중' in V3['m1']['txt'] and '4/10' in V3['m1']['txt'] and '정답률 75%' in V3['m1']['txt'] and V3['m0']['actH'] >= 43 and V3['m1']['actH'] >= 43 and not V3['over'],
            [V3['openSub'], V3['units'], V3['pdfs'], V3['weaks'], V3['m0'], V3['m1'], V3['over']])
        pg.click('[data-board-sub="kor"]'); pg.wait_for_timeout(300)
        V3b = pg.evaluate("""(ids) => { const T = window.__EL_TEST__; const c = document.querySelector('.bd-unit[data-bd-unit="' + ids.g2k[0] + '"]'); return { openSub: T.getBoardUi().openSub, units: document.querySelectorAll('.bd-units .bd-unit').length, weak: document.querySelectorAll('.bd-units [data-board-weak]').length, txt: c ? c.querySelector('.bd-card').textContent.replace(/\\s+/g, ' ').trim() : '', wbtn: c && c.querySelector('[data-board-weak]') ? c.querySelector('[data-board-weak]').textContent : '', wbtnH: c && c.querySelector('[data-board-weak]') ? Math.round(c.querySelector('[data-board-weak]').getBoundingClientRect().height) : 0 }; }""", VIDS)
        pg.evaluate("document.querySelector('[data-board-sub=\"kor\"]').scrollIntoView({ block: 'start' })"); pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v23-board-kor-weak.png'))
        chk('V2b 국어 과목 펼침(수학은 접힘): 약점 단원 카드 = 「🎯 약점 · 3/10 · 정답률 33%」 + 「🔥 약점 다시 풀기」 버튼(44px+) · 단원 수 일치',
            V3b['openSub'] == 'kor' and V3b['units'] == len(VIDS['g2k']) and V3b['weak'] == 1 and '🎯 약점' in V3b['txt'] and '3/10' in V3b['txt'] and '정답률 33%' in V3b['txt'] and '약점 다시 풀기' in V3b['wbtn'] and V3b['wbtnH'] >= 43,
            [V3b, len(VIDS['g2k'])])

        # V3. 보드 → 바로 학습(개념) → 보드 복귀(선택·펼침 유지) → 문제 풀기(결과·뒤로가기 보드) 흐름
        pg.evaluate("document.getElementById('screen-board').scrollTop = 520"); pg.wait_for_timeout(120)
        V4a = pg.evaluate("""(ids) => { document.querySelector('.bd-units [data-board-learn="' + ids.g2k[0] + '"]').click(); return true; }""", VIDS)
        pg.wait_for_timeout(500)
        V4 = pg.evaluate("""() => ({ vis: !document.getElementById('screen-concept').hidden, mode: document.getElementById('conceptMode').textContent, btn: document.getElementById('conceptQuiz').textContent, kicker: document.getElementById('conceptKicker').textContent, title: document.getElementById('conceptStepTitle').textContent })""")
        pg.screenshot(path=str(SHOTS / 'v23-board-learn-concept.png'))
        pg.click('#conceptBack'); pg.wait_for_timeout(400)
        V4b = pg.evaluate("""() => { const T = window.__EL_TEST__; const ui = T.getBoardUi(); return { vis: !document.getElementById('screen-board').hidden, g: ui.grade, s: ui.sem, openSub: ui.openSub, scroll: document.getElementById('screen-board').scrollTop, units: document.querySelectorAll('.bd-units .bd-unit').length }; }""")
        chk('V3a 보드 단원 카드 탭 → 바로 학습: 「%s」 개념 그림 카드 열림(그림 카드 · 관련 단원) · 뒤로가기 → 보드 복귀(2학년 1학기 · 국어 펼침 유지 · 스크롤 %d 그대로)' % (VN['g2k0'], V4b['scroll']),
            V4['vis'] and '개념 한눈에 보기' in V4['mode'] and VN['g2k0'] in V4['mode'] and V4['kicker'].startswith('그림 카드') and '문제 풀러 가기' in V4['btn'] and len(V4['title']) > 1 and V4b['vis'] and V4b['g'] == 2 and V4b['s'] == 1 and V4b['openSub'] == 'kor' and V4b['scroll'] > 300 and V4b['units'] == len(VIDS['g2k']),
            [V4, V4b])
        pg.evaluate("""(ids) => { document.querySelector('.bd-units [data-board-learn="' + ids.g2k[0] + '"]').click(); }""", VIDS)
        pg.wait_for_timeout(450)
        pg.click('#conceptQuiz'); pg.wait_for_timeout(450)
        V5 = pg.evaluate("""(ids) => { const T = window.__EL_TEST__; const s = T.getSession(); return { vis: !document.getElementById('screen-quiz').hidden, kind: s.kind, parent: s.parent, unit: s.unitId, n: s.items.length, mode: document.getElementById('quizMode').textContent, target: ids.g2k[0] }; }""", VIDS)
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(400)
        V5b = pg.evaluate("(() => ({ vis: !document.getElementById('screen-board').hidden, sub: !document.getElementById('screen-subject').hidden }))()")
        chk('V3b 보드 개념 화면 「문제 풀러 가기」 → 이 단원 문제 10개(부모=보드) · 그만 풀고 돌아가기 → 단원 목록이 아니라 보드 복귀',
            V5['vis'] and V5['kind'] == 'unit' and V5['parent'] == 'board' and V5['unit'] == V5['target'] and V5['n'] == 10 and V5b['vis'] and not V5b['sub'], [V5, V5b])
        # 수학 단원: 개념 애니메이션 → 문제 → 모두 맞힘 → 결과(「정복률 보드로」) → 보드
        pg.click('[data-board-sub="math"]'); pg.wait_for_timeout(300)
        pg.evaluate("""(ids) => { document.querySelector('.bd-units [data-board-learn="' + ids.g2m[0] + '"]').click(); }""", VIDS)
        pg.wait_for_timeout(450)
        V6 = pg.evaluate("""() => ({ vis: !document.getElementById('screen-concept').hidden, mode: document.getElementById('conceptMode').textContent, kicker: document.getElementById('conceptKicker').textContent, svg: !!document.querySelector('#conceptStage svg') })""")
        pg.click('#conceptQuiz'); pg.wait_for_timeout(400)
        answer_all(pg, correct=True)
        V6b = pg.evaluate("""() => ({ res: !document.getElementById('screen-result').hidden, homeBtn: document.getElementById('homeBtn').textContent, score: document.getElementById('scoreText').textContent })""")
        pg.click('#homeBtn'); pg.wait_for_timeout(450)
        V6c = pg.evaluate("""() => { const T = window.__EL_TEST__; const ui = T.getBoardUi(); const s = T.X22BOARD.summarize(); const u = s.units.find(x => x.id === 'IDS_M0'); return { vis: !document.getElementById('screen-board').hidden, g: ui.grade, s: ui.sem, openSub: ui.openSub, solved: (T.state.stat.units['IDS_M0'] || {}).solved || 0 }; }""".replace("'IDS_M0'", "'" + VIDS['g2m'][0] + "'"))
        chk('V3c 보드 → 수학 개념 애니메이션(실제 SVG) → 문제 10개 모두 정답 → 결과 버튼 「정복률 보드로」 → 보드 복귀(풀이 기록 반영: %d문제)' % V6c['solved'],
            V6['vis'] and '개념 애니메이션' in V6['mode'] and V6['kicker'].startswith('개념 ') and V6['svg'] and V6b['res'] and V6b['homeBtn'] == '정복률 보드로' and V6b['score'].strip().startswith('10 / 10') and V6c['vis'] and V6c['g'] == 2 and V6c['s'] == 1 and V6c['solved'] >= 22,
            [V6, V6b, V6c])
        # 결과 화면: 틀린 문제마다 개념 점프 + 약점 패널 3버튼(다시 풀기·개념·드릴 PDF)
        pg.evaluate("window.__EL_TEST__.chooseGrade(4, 1); window.__EL_TEST__.showSubject('kor'); window.__EL_TEST__.startSession({ kind: 'unit', subject: 'kor', unitId: 'g4spell' });")
        pg.wait_for_timeout(300)
        ans_item(pg, correct=False)
        pg.wait_for_timeout(250)
        V7a = pg.evaluate("""() => ({ cap: document.getElementById('misCap').textContent, conceptHidden: document.getElementById('misConceptBtn').hidden, pdfHidden: document.getElementById('misPdfBtn').hidden, btnsCls: document.getElementById('misBtns').className })""")
        pg.click('#misPdfBtn'); pg.wait_for_timeout(600)
        V7b = pg.evaluate("""() => ({ open: !document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').textContent, note: document.getElementById('pdfDoneNote').textContent, meta: document.getElementById('pdfDoneMeta').textContent })""")
        pg.screenshot(path=str(SHOTS / 'v23-kor-mis-pdf.png'))
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(200)
        answer_all(pg, correct=True)
        V7c = pg.evaluate("""() => ({ res: !document.getElementById('screen-result').hidden, reviewItems: document.querySelectorAll('#wrongReviewList .review-item').length, reviewBtns: document.querySelectorAll('#wrongReviewList .review-concept').length, reviewTxt: (document.querySelector('#wrongReviewList .review-concept') || {}).textContent || '', weakBtns: [...document.querySelectorAll('#weakList .weak-row button')].map(b => b.textContent), weakPdf: document.querySelectorAll('#weakList [data-weak-pdf]').length })""")
        chk('V4a 국어(맞춤법) 오답 피드백 상자: 「📖 이 문제의 핵심 개념」 + 개념 버튼·「🖨️ 이 단원 1장 드릴 PDF」 나란히 → 누르면 국어 문제은행 1장 드릴 완성 창(문제은행 문구)',
            V7a['cap'] == '📖 이 문제의 핵심 개념' and not V7a['conceptHidden'] and not V7a['pdfHidden'] and V7a['btnsCls'] == 'mis-btns' and V7b['open'] and V7b['name'].endswith('.pdf') and '국어' in V7b['name'] and '드릴' in V7b['name'] and '문제은행에서 고른 1장 드릴' in V7b['note'] and '20문제' in V7b['meta'],
            [V7a, V7b])
        pg.click('#wrongReviewList .review-concept'); pg.wait_for_timeout(450)
        V7d = pg.evaluate("""() => ({ vis: !document.getElementById('screen-concept').hidden, kicker: document.getElementById('conceptKicker').textContent, btn: document.getElementById('conceptQuiz').textContent, title: document.getElementById('conceptStepTitle').textContent })""")
        pg.click('#conceptQuiz'); pg.wait_for_timeout(350)
        V7e = pg.evaluate("""() => ({ res: !document.getElementById('screen-result').hidden, reviewItems: document.querySelectorAll('#wrongReviewList .review-item').length, weakPanel: !document.getElementById('weakPanel').hidden })""")
        chk('V4b 결과 「이번에 틀린 문제」 각 항목의 「📖 개념 카드 보기」 → 그 단원 개념 그림 카드(관련 단계)로 바로 점프 · 「← 결과로 돌아가기」 → 결과 화면 그대로 복귀',
            V7c['res'] and V7c['reviewItems'] >= 1 and V7c['reviewBtns'] == V7c['reviewItems'] and '개념 카드 보기' in V7c['reviewTxt'] and V7d['vis'] and '그림 카드' in V7d['kicker'] and '결과로 돌아가기' in V7d['btn'] and len(V7d['title']) > 1 and V7e['res'] and V7e['reviewItems'] == V7c['reviewItems'] and V7e['weakPanel'],
            [V7c, V7d, V7e])
        chk('V4c 결과 약점 패널 버튼 3종: 「🔥 이 유형만 다시 풀기」+「📖 개념 그림 보기」+「🖨️ 드릴 PDF」 (유형마다)',
            len(V7c['weakBtns']) >= 3 and any('이 유형만 다시 풀기' in b for b in V7c['weakBtns']) and any('개념 그림 보기' in b for b in V7c['weakBtns']) and any('드릴 PDF' in b for b in V7c['weakBtns']) and V7c['weakPdf'] >= 1,
            V7c['weakBtns'])
        pg.click('#weakList [data-weak-pdf]'); pg.wait_for_timeout(600)
        V7f = pg.evaluate("""() => ({ open: !document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').textContent, meta: document.getElementById('pdfDoneMeta').textContent })""")
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(150)
        chk('V4d 결과 약점 패널 「🖨️ 드릴 PDF」 → 그 단원(국어 · 맞춤법) 1장 드릴 완성 창', V7f['open'] and '국어' in V7f['name'] and '맞춤법' in V7f['name'].replace(' ', '') and '20문제' in V7f['meta'], V7f)
        pg.click('#homeBtn'); pg.wait_for_timeout(300)
        # V4 확인용 4학년 기록은 지우고, 심어 둔 2학년 1학기 기록으로 되돌린다
        pg.evaluate("""() => { const T = window.__EL_TEST__; try { localStorage.removeItem(T.K.stat + '4'); localStorage.removeItem(T.K.wrong + '4'); } catch (e) {} T.chooseGrade(2, 1); }""")
        pg.wait_for_timeout(300)

        # V5. 학년 이동 · 전 학년 약점 모아보기 · 다른 학년 단원 약점 다시 풀기
        pg.evaluate("window.__EL_TEST__.showBoard(true);"); pg.wait_for_timeout(350)
        pg.click('[data-board-grade="3"][data-board-sem="1"]'); pg.wait_for_timeout(350)
        V8a = pg.evaluate("""(ids) => { const T = window.__EL_TEST__; const ui = T.getBoardUi(); return { g: ui.grade, s: ui.sem, openSub: ui.openSub, title: document.getElementById('boardGradeTitle').textContent.replace(/\\s+/g, ' ').trim(), subs: document.querySelectorAll('.bd-sub').length, wantSubs: T.subjectKeysOf(3).filter(k => T.unitsForSem(3, k, 1).length > 0).length, weakRows: document.querySelectorAll('.bd-weaks .bd-wrow').length }; }""", VIDS)
        pg.click('[data-board-sub="kor"]'); pg.wait_for_timeout(300)
        V8b = pg.evaluate("""(ids) => { const c = document.querySelector('.bd-unit[data-bd-unit="' + ids.g3k[0] + '"]'); return { txt: c ? c.querySelector('.bd-card').textContent.replace(/\\s+/g, ' ').trim() : '', weak: document.querySelectorAll('.bd-units [data-board-weak]').length, wrowTags: [...document.querySelectorAll('.bd-weaks .bd-wtag')].map(x => x.textContent), wrows: document.querySelectorAll('.bd-weaks .bd-wrow').length }; }""", VIDS)
        pg.evaluate("document.getElementById('screen-board').scrollTop = 0"); pg.wait_for_timeout(120)
        pg.screenshot(path=str(SHOTS / 'v23-board-grade3.png'))
        pg.evaluate("document.querySelector('.bd-weaks').scrollIntoView({ block: 'start' })"); pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v23-board-weak-list.png'))
        chk('V5a 학기 칸 「3학년 1학기」 → 그 학기 과목(%d개)으로 전환 · 국어 펼침에서 약점 단원 「🎯 약점 · 틀린 1개」 표시 · 전 학년 약점 모아보기 3단원(2학년 1학기 2 + 3학년 1학기 1)' % V8a['wantSubs'],
            V8a['g'] == 3 and V8a['s'] == 1 and V8a['openSub'] == '' and '3학년 1학기 과목별' in V8a['title'] and V8a['subs'] == V8a['wantSubs'] and V8a['weakRows'] == 3 and V8b['weak'] == 1 and '🎯 약점' in V8b['txt'] and '틀린 1개' in V8b['txt'] and V8b['wrows'] == 3 and any('3학년 1학기' in t for t in V8b['wrowTags']) and any('2학년 1학기' in t for t in V8b['wrowTags']),
            [V8a, V8b])
        # 약점 모아보기에서 3학년 국어 단원 개념 보기 → 학년이 3학년으로 바뀜
        pg.evaluate("""(ids) => { document.querySelector('.bd-weaks [data-board-learn="' + ids.g3k[0] + '"]').click(); }""", VIDS)
        pg.wait_for_timeout(500)
        V8c = pg.evaluate("""() => { const T = window.__EL_TEST__; return { vis: !document.getElementById('screen-concept').hidden, grade: T.state.grade, sem: T.state.sem, chip: document.getElementById('gradeChip').textContent, mode: document.getElementById('conceptMode').textContent }; }""")
        pg.click('#conceptBack'); pg.wait_for_timeout(400)
        V8d = pg.evaluate("""() => { const T = window.__EL_TEST__; const ui = T.getBoardUi(); return { vis: !document.getElementById('screen-board').hidden, g: ui.grade, s: ui.sem, openSub: ui.openSub }; }""")
        chk('V5b 약점 모아보기 「📖 개념」 → 그 단원 개념 카드로 바로 이동하면서 공부방 학년도 3학년 1학기로 전환(홈 학년 칩 갱신) · 뒤로가기 → 보드(3학년 1학기) 복귀',
            V8c['vis'] and V8c['grade'] == 3 and V8c['sem'] == 1 and V8c['chip'] == '3학년 1학기 ▾' and VN['g3k0'] in V8c['mode'] and V8d['vis'] and V8d['g'] == 3 and V8d['s'] == 1,
            [V8c, V8d])
        pg.evaluate("""(ids) => { document.querySelector('.bd-weaks [data-board-weak="' + ids.g3k[0] + '"]').click(); }""", VIDS)
        pg.wait_for_timeout(450)
        V8e = pg.evaluate("""(ids) => { const T = window.__EL_TEST__; const s = T.getSession(); return { vis: !document.getElementById('screen-quiz').hidden, kind: s.kind, parent: s.parent, n: s.items.length, units: [...new Set(s.items.map(i => i.src.unit))], mode: document.getElementById('quizMode').textContent, target: ids.g3k[0] }; }""", VIDS)
        pg.screenshot(path=str(SHOTS / 'v23-board-weak-quiz.png'))
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(400)
        V8f = pg.evaluate("(() => ({ vis: !document.getElementById('screen-board').hidden, g: window.__EL_TEST__.getBoardUi().grade, s: window.__EL_TEST__.getBoardUi().sem }))()")
        chk('V5c 약점 모아보기 「🔥 다시 풀기」 → 그 단원만 약점 복습 세션(부모=보드 · 「약점 복습 · %s」) · 그만 풀고 돌아가기 → 보드 복귀' % VN['g3k0'],
            V8e['vis'] and V8e['kind'] == 'weak' and V8e['parent'] == 'board' and V8e['units'] == [V8e['target']] and V8e['n'] >= 5 and V8e['mode'].startswith('약점 복습') and VN['g3k0'] in V8e['mode'] and V8f['vis'] and V8f['g'] == 3 and V8f['s'] == 1,
            [V8e, V8f])

        # V6. 보드에서 수학·비수학 1장 드릴 PDF 실제 다운로드
        # 6-1) 수학: 3학년 1학기 수학 단원
        pg.click('[data-board-sub="math"]'); pg.wait_for_timeout(300)
        pg.evaluate("""(ids) => { document.querySelector('.bd-units [data-board-pdf="' + ids.g3m[0] + '"]').click(); }""", VIDS)
        pg.wait_for_timeout(650)
        V9a = pg.evaluate("""() => ({ open: !document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').textContent, meta: document.getElementById('pdfDoneMeta').textContent, note: document.getElementById('pdfDoneNote').textContent, over: document.documentElement.scrollWidth > innerWidth + 1 })""")
        pg.screenshot(path=str(SHOTS / 'v23-board-pdf-done-math.png'))
        with pg.expect_download(timeout=20000) as dlv1:
            pg.click('#pdfSaveBtn')
        dv1 = dlv1.value
        pv1 = dl_dir / 'v23-board-drill-math-g3.pdf'
        dv1.save_as(str(pv1))
        piv1 = pdf_info(pv1)
        nv1 = lambda s: ''.join(str(s).split())
        nm3 = VN['g3m0']
        chk('V6a 보드 수학 단원 「🖨️ 1장 드릴 PDF」 → 완성 창(A4·2쪽·20문제) → 다운로드: %%PDF · A4(595×842) · 2쪽 · 「수학 · %s」 · 「이 단원 핵심 개념」 · 20문제' % nm3,
            V9a['open'] and not V9a['over'] and V9a['name'].endswith('.pdf') and '1일1장드릴' in V9a['name'] and '초3-1학기' in V9a['name'] and '20문제' in V9a['meta'] and '모두 2쪽' in V9a['meta'] and '핵심 해설' in V9a['note'] and piv1['header'].startswith('%PDF-1.') and piv1['pages'] == 2 and piv1.get('pagebox') == [595.3, 841.9] and '수학·' in nv1(piv1['p0']) and '/20문제' in nv1(piv1['p0']) and '이단원핵심개념' in nv1(piv1['p1']) and '정답지·1:1채점용' in nv1(piv1['p1']),
            [V9a, piv1['header'], piv1['pages'], piv1.get('pagebox'), nm3])
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(200)
        # 6-2) 비수학: 2학년 1학기 국어 단원
        pg.click('[data-board-grade="2"][data-board-sem="1"]'); pg.wait_for_timeout(300)
        pg.click('[data-board-sub="kor"]'); pg.wait_for_timeout(300)
        pg.evaluate("""(ids) => { document.querySelector('.bd-units [data-board-pdf="' + ids.g2k[0] + '"]').click(); }""", VIDS)
        pg.wait_for_timeout(650)
        V9b = pg.evaluate("""() => ({ open: !document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').textContent, meta: document.getElementById('pdfDoneMeta').textContent, note: document.getElementById('pdfDoneNote').textContent, over: document.documentElement.scrollWidth > innerWidth + 1 })""")
        pg.screenshot(path=str(SHOTS / 'v23-board-pdf-done-kor.png'))
        with pg.expect_download(timeout=20000) as dlv2:
            pg.click('#pdfSaveBtn')
        dv2 = dlv2.value
        pv2 = dl_dir / 'v23-board-drill-kor-g2.pdf'
        dv2.save_as(str(pv2))
        piv2 = pdf_info(pv2)
        nmk = VN['g2k0']
        lastpg = nv1(piv2['all'])
        chk('V6b 보드 비수학(국어) 단원 「🖨️ 1장 드릴 PDF」 → 완성 창(문제은행 문구) → 다운로드: %%PDF · A4 · 2~4쪽 · 「국어 · %s」 · 문제 20개 + 「이 단원 핵심 개념」·핵심 개념 팁 · 글자 누락 0' % nmk,
            V9b['open'] and not V9b['over'] and V9b['name'].endswith('.pdf') and '국어_' in V9b['name'].replace(' ', '') and '20문제' in V9b['meta'] and '문제은행에서 고른 1장 드릴' in V9b['note'] and piv2['header'].startswith('%PDF-1.') and 2 <= piv2['pages'] <= 4 and piv2.get('pagebox') == [595.3, 841.9] and '초등공부방·구몬식1일1장드릴' in nv1(piv2['p0']) and '국어·' in nv1(piv2['p0']) and '/20문제' in nv1(piv2['p0']) and '단원문제은행' in nv1(piv2['p0']) and '20.' in piv2['p0'] and '이단원핵심개념' in lastpg and '핵심개념·' in lastpg,
            [V9b, piv2['header'], piv2['pages'], piv2.get('pagebox'), nmk])
        pg.click('#pdfDoneClose'); pg.wait_for_timeout(200)
        # 6-3) 전 비수학 단원(181단원) × 20문제 (+ 9단원마다 30문제) 조판 전수 점검
        V10 = pg.evaluate("""() => {
          const T = window.__EL_TEST__, D = T.X20DRILL, S = T.X20SHEET;
          const seen = {}, list = [];
          for (let g = 1; g <= 6; g++) T.subjectKeysOf(g).forEach(sub => { if (sub === 'math') return; T.buildUnitObjs(g, sub).forEach(u => { if (u.type === 'passages') return; const k = g + '|' + sub + '|' + u.id; if (!seen[k]) { seen[k] = 1; list.push({ g, sub, id: u.id }); } }); });
          const out = { n: list.length, builds: 0, missing: {}, overflow: 0, bad: [], pages: {}, tipBad: 0, coreBad: 0, sample30: 0 };
          list.forEach((x, xi) => {
            [20].concat(xi % 9 === 0 ? [30] : []).forEach(n => {
              try {
                const sp = D.unitSheet(x.g, x.sub, x.id, n);
                if (sp.items.length !== n) out.bad.push('items:' + x.sub + ':' + x.id + ':' + n + '=' + sp.items.length);
                if (!sp.coreTip) out.coreBad++;
                if (sp.items.some(it => !it.tip)) out.tipBad++;
                const r = S.build(sp);
                out.builds++;
                if (n === 30) out.sample30++;
                if (r.missing && r.missing.length) r.missing.forEach(c => { out.missing[c] = (out.missing[c] || 0) + 1; });
                if (r.overflow && r.overflow.length) out.overflow++;
                out.pages[r.pages] = (out.pages[r.pages] || 0) + 1;
                if (r.pages < 2 || r.pages > 4) out.bad.push('pages:' + x.g + ':' + x.sub + ':' + x.id + ':' + n + '=' + r.pages);
                if (r.size < 80000) out.bad.push('size:' + x.g + ':' + x.sub + ':' + x.id + ':' + n + '=' + r.size);
                if (!r.subjectName || r.title.indexOf(' · ') < 0) out.bad.push('title:' + x.sub + ':' + r.title);
              } catch (e) { out.bad.push('err:' + x.sub + ':' + x.id + ':' + String(e && e.message)); }
            });
          });
          out.missingList = Object.keys(out.missing).slice(0, 20);
          out.bad = out.bad.slice(0, 20);
          return out;
        }""")
        artifacts['v22_nonmath_pdf'] = V10
        chk('V6c 전 비수학 181단원 1장 드릴 전수 조판 %d회(20문제 + 30문제 %d회): 글자 누락 0 · 넘침 0 · 2~4쪽 · 문제 수 일치 · 정답지 「이 단원 핵심 개념」·핵심 개념 팁 100%% · 80KB+' % (V10['builds'], V10['sample30']),
            V10['n'] == 181 and V10['builds'] == 181 + V10['sample30'] and V10['sample30'] >= 20 and not V10['missingList'] and V10['overflow'] == 0 and not V10['bad'] and V10['tipBad'] == 0 and V10['coreBad'] == 0 and all(int(k) in (2, 3, 4) for k in V10['pages'].keys()),
            [V10['n'], V10['builds'], V10['sample30'], V10['missingList'], V10['overflow'], V10['bad'], V10['tipBad'], V10['coreBad'], V10['pages']])

        # V7. 기록이 없는 빈 상태 + 어두운 모드 + 가로(844×390) 보드
        pg.evaluate("""() => { const T = window.__EL_TEST__; for (let g = 1; g <= 6; g++) { try { localStorage.removeItem(T.K.stat + g); localStorage.removeItem(T.K.wrong + g); } catch (e) {} } T.chooseGrade(2, 1); T.showBoard(true); }""")
        pg.wait_for_timeout(400)
        V11 = pg.evaluate("""() => { const T = window.__EL_TEST__; const txt = document.getElementById('boardBody').textContent; return { ring: document.querySelector('.bd-ring b').textContent, sumT: document.querySelector('.bd-sum-t').textContent.replace(/\\s+/g, ' ').trim(), legend: [...document.querySelectorAll('.bd-legend .bd-st')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()), weakRows: document.querySelectorAll('.bd-weaks .bd-wrow').length, weakTitle: !!document.getElementById('boardWeakTitle'), tilePcts: [...document.querySelectorAll('.bd-sem-p')].map(x => x.textContent), subTxt: [...document.querySelectorAll('.bd-sub-pct b')].map(x => x.textContent), home: T.X22BOARD.homeSummary(), nan: /undefined|NaN/.test(txt) }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-board-empty.png'))
        chk('V7a 기록이 없는 빈 상태: 전체 0% · 「전 학년 252단원 중 0단원 정복」 · 정복 0·학습 중 0·약점 0·시작 전 252 · 학기 칸·과목 모두 0% · 약점 모아보기 숨김 · undefined/NaN 0',
            V11['ring'] == '0%' and V11['sumT'] == '전 학년 252단원 중 0단원 정복' and V11['legend'] == ['🏆 정복 0', '📘 학습 중 0', '🎯 약점 0', '⬜ 시작 전 252'] and V11['weakRows'] == 0 and not V11['weakTitle'] and all(x == '0%' for x in V11['tilePcts']) and len(V11['tilePcts']) == 12 and all(x == '0%' for x in V11['subTxt']) and V11['home']['text'].startswith('정복 0/252단원') and not V11['nan'],
            [V11])
        pg.emulate_media(color_scheme='dark'); pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / 'v23-board-dark.png'))
        V11b = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-board').scrollWidth > document.getElementById('screen-board').clientWidth + 1")
        pg.emulate_media(color_scheme='light'); pg.wait_for_timeout(150)
        pg.set_viewport_size({'width': 844, 'height': 390}); pg.wait_for_timeout(250)
        pg.evaluate("window.__EL_TEST__.showBoard(true);"); pg.wait_for_timeout(350)
        pg.screenshot(path=str(SHOTS / 'v23-landscape-board.png'))
        V11c = pg.evaluate("""() => { document.querySelector('[data-board-sub="math"]').click(); return true; }""")
        pg.wait_for_timeout(300)
        V11d = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-board').scrollWidth > document.getElementById('screen-board').clientWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v23-landscape-board-math.png'))
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(250)
        chk('V7b 어두운 모드(390×844) · 가로(844×390) 보드(요약·학기 칸·과목 펼침 단원 카드) 가로 넘침 0', not V11b and not V11d, [V11b, V11d])

        # ========== N7~N13. v23: 원리·한 줄 팁 해설 · 결과 오답 해설 · 퀴즈 머리말 · 터치 44px · 320/740 화면 ==========
        pg.evaluate("""() => { const T = window.__EL_TEST__; try { for (let g = 1; g <= 6; g++) { localStorage.removeItem(T.K.stat + g); localStorage.removeItem(T.K.wrong + g); } } catch (e) {} T.state.hasGrade = true; T.chooseGrade(2, 1); T.showSubject('kor'); T.startSession({ kind: 'unit', subject: 'kor', unitId: 'word' }); }""")
        pg.wait_for_timeout(350)
        ans_item(pg, correct=True); pg.wait_for_timeout(150)
        N7ok = pg.evaluate("""() => { const T = window.__EL_TEST__; const s = T.getSession(); const it = s.items[s.idx]; const ex = T.X23UP.extraFor(it.src); return { why: document.getElementById('fbWhyText').textContent, whyH: document.getElementById('fbWhy').hidden, tip: document.getElementById('fbTipText').textContent, tipH: document.getElementById('fbTip').hidden, wantWhy: ex.why, wantTip: ex.tip, exTxt: document.getElementById('fbEx').textContent, misH: document.getElementById('misBox').hidden }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-feedback-principle-tip-ok.png'), full_page=True)
        chk('N7a 정답 피드백(v23): 해설 아래 「🔎 이 단원의 원리」= 단원 핵심 문장 · 「💡 한 줄 팁」= 단원 한 줄 팁 표시 · 오개념 상자 숨김',
            (not N7ok['whyH']) and N7ok['why'] == N7ok['wantWhy'] and len(N7ok['why']) >= 12 and (not N7ok['tipH']) and N7ok['tip'] == N7ok['wantTip'] and len(N7ok['tip']) >= 8 and bool(N7ok['exTxt']) and N7ok['misH'], N7ok)
        pg.click('#nextBtn'); pg.wait_for_timeout(250)
        ans_item(pg, correct=False); pg.wait_for_timeout(200)
        N7no = pg.evaluate("""() => { const T = window.__EL_TEST__; const s = T.getSession(); const it = s.items[s.idx]; const label = String(it.opts[it.ans].label); return { title: document.getElementById('fbTitle').textContent, wantTitle: '아쉬워요. 정답은 ‘' + label + '’' + T.X23UP.eeyo(label) + '.', misH: document.getElementById('misBox').hidden, mis: document.getElementById('misText').textContent, cap: document.getElementById('misCap').textContent, whyH: document.getElementById('fbWhy').hidden, why: document.getElementById('fbWhyText').textContent, tip: document.getElementById('fbTipText').textContent, tipH: document.getElementById('fbTip').hidden, core: T.X21BOOST.coreFor(2, 'word') }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-feedback-wrong-tip.png'), full_page=True)
        chk('N7b 오답(비수학) 피드백(v23): 정답 문구 조사 바름 · 「📖 이 문제의 핵심 개념」= 원리 문장(같은 말을 두 번 쓰지 않아 원리 줄 숨김) · 한 줄 팁 표시',
            N7no['title'] == N7no['wantTitle'] and (not N7no['misH']) and N7no['mis'] == N7no['core'] and N7no['whyH'] and (not N7no['tipH']) and N7no['tip'].strip() != '', N7no)
        answer_all(pg, correct=True)
        N7c = pg.evaluate("""() => { const T = window.__EL_TEST__; const items = [...document.querySelectorAll('#wrongReviewList .review-item')]; return { res: !document.getElementById('screen-result').hidden, n: items.length, ex: items.map(x => (x.querySelector('.review-ex') || {}).textContent || ''), tip: items.map(x => (x.querySelector('.review-tip') || {}).textContent || ''), first: (T.getSession().wrongItems[0] ? String(T.getSession().wrongItems[0].src.ex || '') : '') }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-result-review-explain.png'), full_page=True)
        chk('N7c 결과 「이번에 틀린 문제」 해설: 틀린 문제 카드에 해설 첫 문장(.review-ex) + 「💡 한 줄 팁」(.review-tip) 표시',
            N7c['res'] and N7c['n'] == 1 and len(N7c['ex'][0]) >= 10 and ('💡' in N7c['tip'][0]) and len(N7c['tip'][0]) >= 8 and N7c['ex'][0] in N7c['first'], N7c)

        # N8. 수학 오답 피드백 — 정답 문구 조사 · 진단 + 원리 + 한 줄 팁
        pg.evaluate("""() => { const T = window.__EL_TEST__; try { for (let g = 1; g <= 6; g++) { localStorage.removeItem(T.K.stat + g); localStorage.removeItem(T.K.wrong + g); } } catch (e) {} T.state.hasGrade = true; T.chooseGrade(2, 1); T.startSession({ kind: 'unit', subject: 'math', unitId: 'm2-1' }); }""")
        pg.wait_for_timeout(350)
        ans_item(pg, correct=False); pg.wait_for_timeout(200)
        N8 = pg.evaluate("""() => { const T = window.__EL_TEST__; const s = T.getSession(); const it = s.items[s.idx]; const ex = T.X23UP.extraFor(it.src); const lab = it.src.type === 'number' ? String(it.ans) : String(it.opts[it.ans].label); const want = '아쉬워요. 정답은 ' + (it.src.type === 'number' ? lab : '‘' + lab + '’') + T.X23UP.eeyo(lab) + '.'; return { type: it.src.type, title: document.getElementById('fbTitle').textContent, want: want, why: document.getElementById('fbWhyText').textContent, whyH: document.getElementById('fbWhy').hidden, wantWhy: ex.why, tip: document.getElementById('fbTipText').textContent, tipH: document.getElementById('fbTip').hidden, wantTip: ex.tip, exTxt: document.getElementById('fbEx').textContent, misH: document.getElementById('misBox').hidden, mis: document.getElementById('misText').textContent }; }""")
        pg.screenshot(path=str(SHOTS / 'v23-feedback-math-why-tip.png'), full_page=True)
        chk('N8 수학 오답 피드백(v23): 정답 문구 조사 바름 · 「🎯 이 답을 고른 이유」 진단과 「🔎 이 단원의 원리」(개념 첫 장면 핵심 문장) + 「💡 한 줄 팁」을 함께 표시 · 해설 비어 있지 않음',
            N8['title'] == N8['want'] and (not N8['misH']) and bool(N8['mis']) and N8['mis'] != N8['why'] and (not N8['whyH']) and N8['why'] == N8['wantWhy'] and len(N8['why']) >= 6 and (not N8['tipH']) and N8['tip'] == N8['wantTip'] and bool(N8['exTxt']), N8)
        answer_all(pg, correct=True)
        N8b = pg.evaluate("""() => { const items = [...document.querySelectorAll('#wrongReviewList .review-item')]; return { res: !document.getElementById('screen-result').hidden, n: items.length, ex: (items[0] && items[0].querySelector('.review-ex') ? items[0].querySelector('.review-ex').textContent : ''), tip: (items[0] && items[0].querySelector('.review-tip') ? items[0].querySelector('.review-tip').textContent : '') }; }""")
        chk('N8b 수학 결과 「이번에 틀린 문제」에도 해설 첫 문장 + 한 줄 팁 표시', N8b['res'] and N8b['n'] == 1 and len(N8b['ex']) >= 8 and ('💡' in N8b['tip']), N8b)

        # N9. 퀴즈 머리말 두 줄 구조 — 제목이 390·320 모두 잘리지 않는다
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.startSession({ kind: 'unit', subject: 'math', unitId: 'm2-1' }); }""")
        pg.wait_for_timeout(300)
        HEAD_JS = """() => { const m = document.getElementById('quizMode'); const tb = document.getElementById('quizTools'); const h = (el) => el ? Math.round(el.getBoundingClientRect().height) : 0; return { mode: m.textContent, cw: m.clientWidth, sw: m.scrollWidth, tools: !tb.hidden, cb: h(document.getElementById('quizConceptBtn')), pb: h(document.getElementById('quizPdfBtn')), qb: h(document.getElementById('quitBtn')), tbnt: h(document.getElementById('ttsBtn')) }; }"""
        H390 = pg.evaluate(HEAD_JS)
        pg.screenshot(path=str(SHOTS / 'v23-quiz-header-390.png'))
        pg.set_viewport_size({'width': 320, 'height': 568}); pg.wait_for_timeout(200)
        pg.evaluate("""() => { const T = window.__EL_TEST__; T.startSession({ kind: 'unit', subject: 'math', unitId: 'm2-1' }); }""")
        pg.wait_for_timeout(300)
        H320 = pg.evaluate(HEAD_JS)
        pg.screenshot(path=str(SHOTS / 'v23-quiz-header-320.png'))
        chk('N9 퀴즈 머리말(v23): 「수학 · ① 네 자리 수」가 390·320 모두 잘리지 않고 전체 표시(cw=sw) · 개념 보기·드릴 PDF는 진행 막대 옆 보조 줄 · 버튼 높이 44px+',
            H390['mode'] == '수학 · ① 네 자리 수' and H390['cw'] >= H390['sw'] and H390['tools'] and H390['cb'] >= 43 and H390['pb'] >= 43 and H390['qb'] >= 43 and H390['tbnt'] >= 43
            and H320['cw'] >= H320['sw'] and H320['tools'] and H320['cb'] >= 43 and H320['pb'] >= 43 and H320['qb'] >= 43 and H320['tbnt'] >= 43,
            [H390, H320])

        # N10. 320×568 — 터치 영역 44px 미만 0 · 가로 넘침 0
        SMALL_JS = """() => { const out = []; document.querySelectorAll('button').forEach(b => { const r = b.getBoundingClientRect(); if (!r.width || !r.height) return; const st = getComputedStyle(b); if (st.visibility === 'hidden' || st.display === 'none') return; if (b.closest('[hidden]')) return; if (r.height < 44 - 0.5) out.push([b.id || String(b.className) || b.tagName, Math.round(r.width), Math.round(r.height)]); }); return out; }"""
        OVER_JS = "() => document.documentElement.scrollWidth > innerWidth + 1"
        T320 = {}
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1);"); pg.wait_for_timeout(250)
        T320['homeSmall'] = pg.evaluate(SMALL_JS); T320['homeOver'] = pg.evaluate(OVER_JS)
        pg.screenshot(path=str(SHOTS / 'v23-320-home.png'))
        pg.evaluate("window.__EL_TEST__.showSubject('kor');"); pg.wait_for_timeout(200)
        T320['subjSmall'] = pg.evaluate(SMALL_JS); T320['subjOver'] = pg.evaluate(OVER_JS)
        pg.screenshot(path=str(SHOTS / 'v23-320-subject.png'))
        pg.evaluate("window.__EL_TEST__.showBoard(true);"); pg.wait_for_timeout(250)
        T320['boardSmall'] = pg.evaluate(SMALL_JS); T320['boardOver'] = pg.evaluate(OVER_JS)
        pg.evaluate("""() => { const b = document.querySelector('[data-board-sub="math"]'); if (b) b.click(); }"""); pg.wait_for_timeout(200)
        T320['boardOpenSmall'] = pg.evaluate(SMALL_JS); T320['boardOpenOver'] = pg.evaluate(OVER_JS)
        pg.screenshot(path=str(SHOTS / 'v23-320-board-math.png'))
        pg.evaluate("window.__EL_TEST__.startSession({ kind: 'unit', subject: 'math', unitId: 'm2-1' });"); pg.wait_for_timeout(250)
        T320['quizSmall'] = pg.evaluate(SMALL_JS); T320['quizOver'] = pg.evaluate(OVER_JS)
        ans_item(pg, correct=False); pg.wait_for_timeout(200)
        T320['fbSmall'] = pg.evaluate(SMALL_JS); T320['fbOver'] = pg.evaluate(OVER_JS)
        pg.screenshot(path=str(SHOTS / 'v23-320-quiz-feedback.png'), full_page=True)
        answer_all(pg, correct=True)
        T320['resSmall'] = pg.evaluate(SMALL_JS); T320['resOver'] = pg.evaluate(OVER_JS)
        pg.screenshot(path=str(SHOTS / 'v23-320-result.png'), full_page=True)
        smallN320 = sum(len(T320[k]) for k in T320 if k.endswith('Small'))
        overN320 = sum(1 for k in T320 if k.endswith('Over') and T320[k])
        artifacts['t320'] = {k: T320[k] for k in T320 if k.endswith('Small')}
        chk('N10 320×568: 홈·과목·보드(펼침)·퀴즈·피드백·결과 — 터치 버튼 높이 44px 미만 0개 · 가로 넘침 0',
            smallN320 == 0 and overN320 == 0, {k: T320[k] for k in T320 if (T320[k] if k.endswith('Over') else len(T320[k]))})

        # N11. 740×360 가로 — 가로 넘침 0
        pg.set_viewport_size({'width': 740, 'height': 360}); pg.wait_for_timeout(200)
        T740 = {}
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(2, 1);"); pg.wait_for_timeout(200)
        T740['home'] = pg.evaluate(OVER_JS)
        pg.evaluate("window.__EL_TEST__.showSubject('kor');"); pg.wait_for_timeout(200)
        T740['subj'] = pg.evaluate(OVER_JS)
        pg.evaluate("window.__EL_TEST__.showBoard(true);"); pg.wait_for_timeout(250)
        T740['board'] = pg.evaluate(OVER_JS)
        pg.evaluate("""() => { const b = document.querySelector('[data-board-sub="math"]'); if (b) b.click(); }"""); pg.wait_for_timeout(200)
        T740['boardOpen'] = pg.evaluate(OVER_JS)
        pg.screenshot(path=str(SHOTS / 'v23-740-board-math.png'))
        pg.evaluate("window.__EL_TEST__.startSession({ kind: 'unit', subject: 'math', unitId: 'm2-1' });"); pg.wait_for_timeout(250)
        T740['quiz'] = pg.evaluate(OVER_JS)
        ans_item(pg, correct=False); pg.wait_for_timeout(200)
        T740['fb'] = pg.evaluate(OVER_JS)
        pg.screenshot(path=str(SHOTS / 'v23-740-quiz-feedback.png'), full_page=True)
        answer_all(pg, correct=True)
        T740['res'] = pg.evaluate(OVER_JS)
        chk('N11 740×360 가로: 홈·과목·보드·보드 펼침·퀴즈·피드백·결과 가로 넘침 0', not any(T740.values()), T740)

        # N12. 보드 가독성: 보조 글자 대비 4.5:1 이상 · 글자 크기 위계
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(200)
        pg.evaluate("window.__EL_TEST__.chooseGrade(2, 1); window.__EL_TEST__.showBoard(true);"); pg.wait_for_timeout(250)
        pg.evaluate("""() => { const b = document.querySelector('[data-board-sub="math"]'); if (b) b.click(); }"""); pg.wait_for_timeout(250)
        N12 = pg.evaluate("""() => {
          const rgb = (s) => { const m = String(s).match(/[0-9.]+/g); return m ? m.slice(0, 3).map(Number) : [255, 255, 255]; };
          const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
          const ratio = (fg, bg) => { const a = lum(rgb(fg)), b = lum(rgb(bg)); const hi = Math.max(a, b), lo = Math.min(a, b); return Math.round((hi + 0.05) / (lo + 0.05) * 100) / 100; };
          const bgOf = (el) => { let n = el; while (n) { const c = getComputedStyle(n).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; n = n.parentElement; } return 'rgb(255, 255, 255)'; };
          const sels = ['.bd-card-m', '.bd-card-n', '.bd-note', '.bd-sub-tx > i', '.bd-kind', '.bd-sem-m', '.bd-gsum-t'];
          const out = {};
          sels.forEach(sel => { const el = document.querySelector(sel); if (!el) { out[sel] = null; return; } const cs = getComputedStyle(el); out[sel] = { size: Math.round(parseFloat(cs.fontSize) * 10) / 10, ratio: ratio(cs.color, bgOf(el)) }; });
          return out;
        }""")
        pg.screenshot(path=str(SHOTS / 'v23-board-readability.png'))
        def _ok_item(v, minsize):
            return bool(v) and v['ratio'] >= 4.5 and v['size'] >= minsize
        n12ok = (_ok_item(N12.get('.bd-card-m'), 11) and _ok_item(N12.get('.bd-card-n'), 14) and _ok_item(N12.get('.bd-note'), 11)
                 and _ok_item(N12.get('.bd-sub-tx > i'), 10.5) and _ok_item(N12.get('.bd-kind'), 10) and _ok_item(N12.get('.bd-sem-m'), 11) and _ok_item(N12.get('.bd-gsum-t'), 11))
        chk('N12 정복률 보드 가독성(v23): 카드 보조 글자·과목 보조·안내 문구 대비 4.5:1 이상 · 크기 위계(단원 이름 14px+ · 보조 11px+ · 각주 11px+)', n12ok, N12)

        # N13. v23 모듈·UI 포함(공개 PWA · 미니앱 동일)
        pwa_txt13 = (HS / 'elementary' / 'index.html').read_text(encoding='utf-8')
        mini_txt13 = (WS / 'mini-apps' / 'grade2-study' / 'index.html').read_text(encoding='utf-8')
        sw_txt13 = (HS / 'elementary' / 'sw.js').read_text(encoding='utf-8')
        need13 = ['var X23UP = (function ()', 'id="fbWhy"', 'id="fbTip"', 'id="quizTools"', '.fb-principle{', '.fb-tip{', 'fixJosa', 'enrichX18']
        chk('N13 v23 모듈·UI 포함: 공개 PWA·미니앱 모두 X23UP·원리/한 줄 팁 상자(fbWhy·fbTip)·퀴즈 보조 줄(quizTools)·v23 스타일 · SW elementary-v23',
            all(x in pwa_txt13 for x in need13) and all(x in mini_txt13 for x in need13) and "const CACHE = 'elementary-v23'" in sw_txt13 and "BASE + 'index.html'" in sw_txt13,
            [x for x in need13 if x not in pwa_txt13])

        # ---------- E. 844×390 가로 (v19 + v21 + v22 화면) ----------

        pg.set_viewport_size({'width': 844, 'height': 390})
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(5, 1);")
        pg.wait_for_timeout(300)
        land = {}
        land['home'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-home').scrollWidth > document.getElementById('screen-home').clientWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v23-landscape-home.png'))
        pg.evaluate("window.__EL_TEST__.showSubject('math');"); pg.wait_for_timeout(250)
        land['subj_math'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-subject').scrollWidth > document.getElementById('screen-subject').clientWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v23-landscape-math-subject.png'))
        pg.evaluate("window.__EL_TEST__.openDrillSheet('m5-1');"); pg.wait_for_timeout(250)
        land['modal'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('drillModal').scrollWidth > innerWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v23-landscape-drill-modal.png'))
        pg.evaluate("window.__EL_TEST__.closeDrillSheet();")
        pg.evaluate("window.__EL_TEST__.makeDrill('m5-1', 20);"); pg.wait_for_timeout(450)
        land['pdf_done'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('pdfDoneModal').scrollWidth > innerWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v23-landscape-pdf-done.png'))
        pg.evaluate("document.getElementById('pdfDoneClose').click();")
        pg.evaluate("window.__EL_TEST__.openConcept('sci5:1', { grade: 5 });"); pg.wait_for_timeout(200)
        land['concept_x19'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-concept').scrollWidth > document.getElementById('screen-concept').clientWidth + 1")
        pg.evaluate("document.getElementById('conceptBack').click()")
        pg.evaluate("window.__EL_TEST__.startSession({ kind: 'unit', subject: 'math', unitId: 'm5-1' });"); pg.wait_for_timeout(250)
        # 오답 하나 내서 오개념 상자까지 그려진 가로 화면
        qi = pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; return { type: it.src.type, ans: it.ans }; }""")
        if qi['type'] == 'number':
            bb = str(int(qi['ans']) + 10) if str(qi['ans']).lstrip('-').isdigit() else '99999'
            for chx in bb:
                pg.click('#keypad .numkey[data-key="%s"]' % chx)
            pg.click('#keypad .numkey[data-key="ok"]')
        else:
            pg.evaluate("""() => { const s = window.__EL_TEST__.getSession(); const it = s.items[s.idx]; const wp = it.opts.findIndex((_, i) => i !== it.ans); document.querySelectorAll('#choices .choice')[wp].click(); }""")
        pg.wait_for_timeout(350)
        land['quiz_mis'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-quiz').scrollWidth > document.getElementById('screen-quiz').clientWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v23-landscape-quiz-mis.png'))
        pg.evaluate("document.getElementById('quitBtn').click();")
        pg.wait_for_timeout(200)
        pg.set_viewport_size({'width': 390, 'height': 844})
        pg.wait_for_timeout(250)
        chk('E1 844×390 가로: 홈 · 수학 과목 · 드릴 시트 모달 · PDF 완성 창 · 개념 · 오개념 저격 표시 문제 화면 모두 가로 넘침 0',
            not any(land.values()), land)

        # 390×844 v20 화면 가로 넘침 점검 (수학 과목 / 모달 / 오개념 / 결과)
        over390 = pg.evaluate("""() => ({ doc: document.documentElement.scrollWidth > innerWidth + 1 })""")
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(5, 1); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(200)
        over390['mathSubj'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-subject').scrollWidth > document.getElementById('screen-subject').clientWidth + 1")
        pg.click('#unitList [data-drill-sheet]'); pg.wait_for_timeout(250)
        over390['modal'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('drillModal').scrollWidth > innerWidth + 1 || (() => { const c = document.querySelector('.sheet-card'); return c.getBoundingClientRect().width > innerWidth + 1; })()")
        pg.evaluate("window.__EL_TEST__.closeDrillSheet();")
        chk('E2 390×844 세로: 수학 과목(v20 카드 2버튼·칩) · 드릴 시트 모달 가로 넘침 0', not over390['doc'] and not over390['mathSubj'] and not over390['modal'], over390)

        # ---------- F0. 오프라인: 개념 + PDF ----------
        ctx.set_offline(True)
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(4, 1); window.__EL_TEST__.showSubject('science');")
        pg.wait_for_timeout(150)
        pg.evaluate("""() => { const T = window.__EL_TEST__; const u = T.buildUnitObjs(4, 'science').find(x => x.id === 'sci4:6'); T.chooseGrade(4, u.sem || 1); T.showSubject('science'); }""")
        pg.wait_for_timeout(120)
        pg.evaluate("document.querySelector('#unitList [data-unit=\"sci4:6\"]').click()")
        pg.wait_for_timeout(200)
        off_ok = pg.evaluate("""() => {
          let n = parseInt(document.getElementById('conceptStepChip').textContent, 10) - 1, g = 0;
          while (n < 3 && g++ < 20) { document.getElementById('conceptNext').click(); n = parseInt(document.getElementById('conceptStepChip').textContent, 10) - 1; }
          const stage = document.getElementById('conceptStage');
          return { title: document.getElementById('conceptStepTitle').textContent, svg: !!stage.querySelector('svg'), w: stage.scrollWidth <= stage.clientWidth + 1 };
        }""")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / 'v23-offline-concept.png'))
        pg.evaluate("document.getElementById('conceptBack').click()")
        # 오프라인 PDF 생성 (수학 단원 버튼 클릭 → 다운로드)
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(4, 1); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(200)
        off_pdf = None
        try:
            pg.click('#unitList [data-pdf-drill="m4-3"]')
            pg.wait_for_timeout(450)
            off_done = pg.evaluate("!document.getElementById('pdfDoneModal').hidden && document.getElementById('pdfDoneMeta').textContent")
            with pg.expect_download(timeout=20000) as dl4:
                pg.click('#pdfSaveBtn')
            d4 = dl4.value
            p4 = dl_dir / 'v23-offline-drill-m4-3.pdf'
            d4.save_as(str(p4))
            pi4 = pdf_info(p4)
            off_pdf = {'size': pi4['size'], 'pages': pi4['pages'], 'header': pi4['header'], 'done': off_done}
            pg.click('#pdfDoneClose')
        except Exception as e:
            off_pdf = {'err': str(e)[:200]}
        ctx.set_offline(False)
        chk('F1 오프라인: 비수학 개념(x19) 렌더 유지 + 오프라인 상태에서 구몬식 1장 드릴 PDF 생성·다운로드 성공(외부 전송 0)',
            off_ok['svg'] and off_ok['w'] and bool(off_ok['title']) and off_pdf and off_pdf.get('pages') == 2 and off_pdf.get('size', 0) > 100000 and off_pdf.get('header', '').startswith('%PDF-'),
            [off_ok, off_pdf])

        # ---------- F1. 공개 PWA · 미니앱 ----------
        pwa_html = (HS / 'elementary' / 'index.html').read_text(encoding='utf-8')
        sw_txt = (HS / 'elementary' / 'sw.js').read_text(encoding='utf-8')
        mini_html = (WS / 'mini-apps' / 'grade2-study' / 'index.html').read_text(encoding='utf-8')
        chk('F2 공개 PWA: 서비스워커 elementary-v23 · x20 모듈 + v21 모듈(X21BOOST·X21WEAK·약점 패널·PDF 완성 창) + v22 모듈(X22BOARD·정복률 보드·홈 보드 카드·드릴 PDF 버튼) 포함 · x19 시각 개념 8모듈 유지 · precache 에 index.html 포함',
            "const CACHE = 'elementary-v23'" in sw_txt and "BASE + 'index.html'" in sw_txt and ('var X19 = (function ()' in pwa_html) and ('x19v' in pwa_html) and pwa_html.count('var X = X19, C = X.C') >= 8 and all(x in pwa_html for x in ['var X20PDF = (function ()', 'var X20DRILL = (function ()', 'var X20SHEET = (function ()', 'var X20MIS = (function ()', 'var X20FAM = (function ()', 'var X20FONT = {', 'var X21BOOST = (function ()', 'var X21WEAK = (function ()', 'id="weakPanel"', 'id="pdfDoneModal"', 'var X22BOARD = (function ()', 'id="screen-board"', 'id="homeBoard"', 'id="misPdfBtn"', 'data-board-pdf']),
            [len(pwa_html), pwa_html.count('var X = X19, C = X.C'), "const CACHE = 'elementary-v23'" in sw_txt])
        pub = ctx.new_page()
        pub_errors = []
        pub.on('pageerror', lambda e: pub_errors.append(str(e)))
        pub.on('console', lambda m: pub_errors.append('console:' + m.text) if m.type == 'error' else None)
        pub.goto(BASE + 'elementary/', wait_until='domcontentloaded', timeout=60000)
        pub.wait_for_timeout(1500)
        pub_state = pub.evaluate("""() => ({ test: typeof window.__EL_TEST__, remoteOn: !!(window.__hjTestRemote && window.__hjTestRemote.on), remoteBtn: !!document.getElementById('hjTestBtn'), title: document.title, hasGradeCards: document.querySelectorAll('#gradeList [data-grade]').length, start: !!document.getElementById('tsStart'), x20: !!(document.getElementById('drillModal') && document.getElementById('misBox') && document.getElementById('dpWrongPdf')), x21: !!(document.getElementById('weakPanel') && document.getElementById('pdfDoneModal') && document.getElementById('pdfSaveBtn') && document.getElementById('weakList')), x22: !!(document.getElementById('screen-board') && document.getElementById('homeBoard') && document.getElementById('boardBody') && document.getElementById('misPdfBtn')) })""")
        pub.close()
        chk('F3 공개 PWA 정상 로드: __EL_TEST__ 꺼짐 · 테스트 리모컨 꺼짐(버튼 0) · 학기 카드 12개 · 시작 버튼 · v20·v21·v22 UI 포함 · 콘솔 오류 0',
            pub_state['test'] == 'undefined' and not pub_state['remoteOn'] and not pub_state['remoteBtn'] and pub_state['hasGradeCards'] == 12 and pub_state['start'] and pub_state['x20'] and pub_state['x21'] and pub_state['x22'] and not pub_errors, [pub_state, pub_errors[:3]])
        chk('F4 미니앱 산출물과 공개 PWA 동일(원본 1벌 빌드): x19 270단계·x20·v21·v22 모듈·정복률 보드·드릴 PDF 버튼 동일',
            ('x19v' in mini_html) and ('X19' in mini_html) and mini_html.count('x19v') == pwa_html.count('x19v') and len(mini_html) != len(pwa_html) and all(x in mini_html for x in ['var X20PDF = (function ()', 'var X20MIS = (function ()', 'var X21BOOST = (function ()', 'var X21WEAK = (function ()', 'id="weakPanel"', 'id="pdfDoneModal"', 'var X22BOARD = (function ()', 'id="screen-board"', 'id="homeBoard"']) and all(x in pwa_html for x in ['var X21BOOST = (function ()', 'var X21WEAK = (function ()', 'var X22BOARD = (function ()', 'id="weakPanel"', 'id="pdfDoneModal"', 'id="screen-board"']) and mini_html.count('data-board-pdf') == pwa_html.count('data-board-pdf') and mini_html.count('bd-unit') == pwa_html.count('bd-unit'),
            [len(mini_html), len(pwa_html), mini_html.count('x19v'), pwa_html.count('x19v')])
        chk('F5 콘솔 오류 0 (전수 순회·v20 회귀·v21 약점 복습 흐름 포함)', not console_errors, console_errors[:3])

        b.close()

    # 해시 기록
    hashes = {
        'pwa_sha256': hashlib.sha256((HS / 'elementary' / 'index.html').read_bytes()).hexdigest(),
        'pwa_bytes': (HS / 'elementary' / 'index.html').stat().st_size,
        'sw_sha256': hashlib.sha256((HS / 'elementary' / 'sw.js').read_bytes()).hexdigest(),
        'mini_sha256': hashlib.sha256((WS / 'mini-apps' / 'grade2-study' / 'index.html').read_bytes()).hexdigest(),
        'mini_bytes': (WS / 'mini-apps' / 'grade2-study' / 'index.html').stat().st_size,
    }
    artifacts['hashes'] = hashes
    (QA / 'verify23-results.json').write_text(json.dumps({'results': results, 'console_errors': console_errors, 'artifacts': artifacts, 'pass': sum(1 for r in results if r['ok']), 'total': len(results), 'data': {'hc': A['hc'], 'x19': {k: A['x19'][k] for k in ('steps', 'bySub')}, 'x19units': len(A['x19']['units']), 'boost': A5}, 'hashes': hashes}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('---- %d/%d PASS' % (sum(1 for r in results if r['ok']), len(results)))


if __name__ == '__main__':
    main()
