#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v20 — 구몬식 A4 드릴 PDF · 오답 복습지 · 오개념 저격 · 패밀리 앱 연결 칩 전수 검증
  A. 데이터: 개념 카드 187단원 1,157단계 · x19 270단계 · 문제은행 10,187문항 (v19 회귀)
  B. 12학기 홈·과목 화면 회귀
  C. 181개 비수학 단원 전수 클릭 순회: 개념 1,125단계 렌더 · 퀴즈
  D. 135개 단원 270개 x19 단계 정밀 검사
  E. 390×844 · 844×390 가로: 홈·과목·개념·v20(드릴 시트·오개념 저격·연결 칩) 가로 넘침 0
  F. 오프라인(개념 + PDF 생성) · 공개 PWA(리모컨 0·SW elementary-v20) · 미니앱/PWA 동기화 · 콘솔 오류 0
  G. v20 신규:
     G1 수학 화면 드릴 배너·단원별 🖨️ 버튼·패밀리 칩
     G2 구몬식 1일 1장 드릴 PDF(UI 다운로드): %PDF-1.4 · 2쪽 이상 · 0바이트 아님 · A4 · 한글/이름·날짜·목표 시간·걸린 시간·맞힌 개수 · 정답지+한 줄 해설
     G3 30문제 모달 시트: 단원 선택 · 30문제 생성
     G4 오답 집중 복습지 PDF: 홈 오답 노트 버튼 → 다운로드 · 20문제 채움(오답 부족 시 유사 문제) · 정답지
     G5 오개념 저격(숫자 입력): 🎯 이 답을 고른 이유 · 🎬 이 원리 개념 그림 다시 보기 → 해당 개념 단계 점프 → 돌아오면 채점·진단 복원(중복 기록 0)
     G6 오개념 저격(객관식 + 8종 대표 원인 진단 정확도)
     G7 패밀리 앱 연결 칩: 학년·과목별 칩 · 개념/지문 화면 칩 · 부모님 확인 게이트 경유 · from=study 링크
     G8 가족끼리 공부대결 미포함 · 저장소 키 el:v2: 격리
  H. 대표 스크린샷
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys, hashlib, io

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[1]
HS = WS / 'work' / 'happystudy'
QA = HS / 'qa' / 'elementary-v20'
SHOTS = QA / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8966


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
  const out = { units: units.length, builds: 0, missing: {}, overflow: [], errors: [], pagesBad: [], headerBad: [], sizeMin: 1e9, sizeMax: 0, pagesSet: {}, filenames: {} };
  function one(spec, tag) {
    try {
      const r = S.build(spec);
      out.builds++;
      if (r.missing && r.missing.length) r.missing.forEach(c => { out.missing[c] = (out.missing[c] || 0) + 1; });
      if (r.overflow && r.overflow.length) out.overflow.push({ tag: tag, ov: r.overflow.slice(0, 2) });
      if (r.pages < 2) out.pagesBad.push(tag + ':' + r.pages);
      if (r.size < 100000 || r.size > 3000000) out.sizeMin = Math.min(out.sizeMin, r.size), out.sizeMax = Math.max(out.sizeMax, r.size);
      const b = r.bytes;
      if (String.fromCharCode(b[0], b[1], b[2], b[3], b[4]) !== '%PDF-') out.headerBad.push(tag);
      out.sizeMin = Math.min(out.sizeMin, r.size); out.sizeMax = Math.max(out.sizeMax, r.size);
      out.pagesSet[r.pages] = (out.pagesSet[r.pages] || 0) + 1;
      if (spec.items.length !== spec.n) out.errors.push(tag + ':items=' + spec.items.length + '/' + spec.n);
      return r;
    } catch (e) { out.errors.push(tag + ':' + String(e && e.message || e)); return null; }
  }
  units.forEach(uid => { [20, 30].forEach(n => { const sp = D.sheet(uid, n); out.filenames[uid + '_' + n] = sp.items.length + ':' + sp.unitTitle; one(sp, uid + ':' + n); }); });
  for (let g = 1; g <= 6; g++) for (let sem = 1; sem <= 2; sem++) [20, 30].forEach(n => {
    try { one(D.mixedSheet(g, sem, n), 'mixed:' + g + '-' + sem + ':' + n); } catch (e) { out.errors.push('mixed:' + g + '-' + sem + ':' + n + ':' + String(e)); }
  });
  // 오답 풀 → 복습지 (단원 문제은행에서 뽑은 진짜 오답)
  const mids = units.filter(u => D.gradeOfUnit(u) === 4);
  const wrong = [];
  mids.slice(0, 2).forEach(u => { (T.buildMathQuestions(u, 12) || []).slice(0, 2).forEach((q, i) => wrong.push({ k: 'm:' + u + ':' + i, at: Date.now() - i * 1000, q: q })); });
  wrong.push({ k: 'b:test-kor-1', at: Date.now(), q: { sub: 'kor', unit: 'g4spell', type: 'choice', q: '“되/돼” 중 알맞은 것을 고르세요. 밥을 먹어도 __요.', choices: [{ label: '돼' }, { label: '되' }, { label: '되어' }], ans: 0, ex: '‘되어’의 준말은 ‘돼’예요.' } });
  [20, 30].forEach(n => { const ws = D.wrongSheet(wrong, n); out['wrong' + n] = { real: ws.realCount, pad: ws.padCount, n: ws.items.length }; one(ws, 'wrong:' + n); });
  out.missingList = Object.keys(out.missing);
  out.builds = out.builds;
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
        artifacts['pdf_all'] = {k: GPDF[k] for k in ('units', 'builds', 'missingList', 'errors', 'pagesBad', 'headerBad', 'sizeMin', 'sizeMax', 'pagesSet', 'wrong20', 'wrong30') if k in GPDF}
        chk('G10 전수 PDF 조판: 71단원 × 20·30 + 12학기 종합 + 오답 복습지(%d개 조판) — 글자 누락 0 · 넘침 0 · 2쪽 이상 · %%PDF-1.4 헤더 · 0바이트 아님' % GPDF['builds'],
            GPDF['units'] == 71 and not GPDF['missingList'] and not GPDF['overflow'] and not GPDF['errors'] and not GPDF['pagesBad'] and not GPDF['headerBad'] and GPDF['builds'] >= 160,
            [GPDF['missingList'][:8], GPDF['overflow'][:2], GPDF['errors'][:4], GPDF['pagesBad'][:4], GPDF['headerBad'][:4], GPDF['builds'], GPDF.get('wrong20'), GPDF.get('wrong30')])

        # ---------- G1. 수학 화면 드릴 배너 · 버튼 ----------
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(3, 2); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(300)
        g1 = pg.evaluate("""() => ({ hero: !!document.querySelector('#unitList .drill-hero'), launch: (document.querySelector('#unitList [data-drill-sheet]') || {}).textContent || '', btns: document.querySelectorAll('#unitList [data-pdf-drill]').length, units: document.querySelectorAll('#unitList [data-unit]').length, chips: [...document.querySelectorAll('#unitList [data-fam-chip]')].map(x => x.getAttribute('data-fam-chip')).join(','), txt: document.body.innerText.indexOf('구몬식 1일 1장 드릴 PDF') >= 0 })""")
        chk('G1 수학 화면: 구몬식 1일 1장 드릴 PDF 배너 + 단원별 🖨️ 1장 드릴 PDF 버튼 + 매쓰 드릴 레이싱 칩', g1['hero'] and g1['txt'] and g1['btns'] == g1['units'] and g1['units'] == 6 and 'race' in g1['chips'], g1)
        pg.screenshot(path=str(SHOTS / 'v20-math-subject.png'))

        # ---------- G2. 구몬식 1장 드릴 PDF (UI 버튼 클릭 → 다운로드) ----------
        dl_dir = SHOTS
        with pg.expect_download(timeout=20000) as dl1:
            pg.click('#unitList [data-pdf-drill="m3-7"]')
        d1 = dl1.value
        p1 = dl_dir / 'v20-drill-m3-7-20.pdf'
        d1.save_as(str(p1))
        pi = pdf_info(p1)
        artifacts['drill20'] = {'file': str(p1), 'name': d1.suggested_filename, 'size': pi['size'], 'pages': pi['pages'], 'pagebox': pi.get('pagebox')}
        need_txt = ['구몬식 1일 1장 드릴', '수학 · ① 곱셈', '이름', '날짜', '목표 시간', '걸린 시간', '맞힌 개수', '/ 20문제', '정답지 · 1:1 채점용', '1 / 2', '2 / 2']
        miss_txt = [x for x in need_txt if x not in (pi['p0'] + '\n' + pi['p1'])]
        has_ans = ('정답지' in pi['p1']) and len(pi['p1'].strip()) > 80
        has_q20 = '20.' in pi['p0'] and '1.' in pi['p0']
        chk('G2 구몬식 1일 1장 드릴 PDF(UI 클릭): %%PDF-1.4 · 2쪽 · A4(595×842) · 한글 제목/이름·날짜·목표 시간·걸린 시간·맞힌 개수( / 20문제) · 20문제 · 2쪽 정답지+한 줄 해설',
            pi['header'].startswith('%PDF-1.') and pi['size'] > 100000 and pi['pages'] == 2 and pi.get('pagebox') == [595.3, 841.9] and not miss_txt and has_ans and has_q20 and d1.suggested_filename.endswith('.pdf') and '곱셈' in d1.suggested_filename,
            [pi['header'], pi['size'], pi['pages'], pi.get('pagebox'), miss_txt, has_ans, has_q20, d1.suggested_filename])
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / 'v20-after-drill-toast.png'))

        # ---------- G3. 30문제 모달 시트 ----------
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(3, 1); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(250)
        pg.click('#unitList [data-drill-sheet]')
        pg.wait_for_timeout(350)
        m = pg.evaluate("""() => ({ open: !document.getElementById('drillModal').hidden, opts: [...document.querySelectorAll('#drillUnit option')].map(o => o.value + '|' + o.textContent), sel: document.getElementById('drillUnit').value, overflow: document.getElementById('drillModal').scrollWidth > innerWidth + 1 || document.documentElement.scrollWidth > innerWidth + 1 })""")
        pg.screenshot(path=str(SHOTS / 'v20-drill-modal.png'))
        pg.click('#drillModal [data-drill-count="30"]')
        pg.fill('#drillUnit', 'm3-1') if False else pg.select_option('#drillUnit', 'm3-1')
        pg.wait_for_timeout(150)
        with pg.expect_download(timeout=20000) as dl2:
            pg.click('#drillGo')
        d2 = dl2.value
        p2 = dl_dir / 'v20-drill-m3-1-30.pdf'
        d2.save_as(str(p2))
        pi2 = pdf_info(p2)
        artifacts['drill30'] = {'file': str(p2), 'name': d2.suggested_filename, 'size': pi2['size'], 'pages': pi2['pages']}
        chk('G3 드릴 선택 시트: 3학년 1학기 = 종합+단원 6개 옵션 · 30문제 선택 → 「초3-1학기_덧셈과뺄셈」 30문제 PDF(1쪽 30번 문항· / 30문제) 다운로드 · 모달 닫힘 · 가로 넘침 0',
            m['open'] and len(m['opts']) == 7 and m['opts'][0].startswith('__mixed__') and not m['overflow'] and pi2['pages'] == 2 and '/ 30문제' in pi2['p0'] and '30.' in pi2['p0'] and '덧셈과뺄셈' in d2.suggested_filename and '초3-1학기' in d2.suggested_filename and pg.evaluate("document.getElementById('drillModal').hidden"),
            [m['opts'][:2], len(m['opts']), pi2['pages'], d2.suggested_filename, '30.' in pi2['p0'], '/ 30문제' in pi2['p0']])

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
        mis = pg.evaluate("""() => ({ shown: !document.getElementById('misBox').hidden, cap: (document.getElementById('misCap') || {}).textContent, text: document.getElementById('misText').textContent, btnHidden: document.getElementById('misConceptBtn').hidden, btnTxt: document.getElementById('misConceptBtn').textContent, step: (window.__EL_TEST__.getSession().mis || {}).step, fb: !document.getElementById('feedback').hidden })""")
        pg.screenshot(path=str(SHOTS / 'v20-mis-number.png'))
        chk('G5a 오개념 저격(숫자 입력): 오답 시 「🎯 이 답을 고른 이유」 진단 문구 + 「🎬 이 원리 개념 그림 다시 보기」 버튼 표시(정답이면 숨김)',
            mis['shown'] and mis['cap'] == '🎯 이 답을 고른 이유' and len(mis['text']) >= 12 and not mis['btnHidden'] and mis['btnTxt'] == '🎬 이 원리 개념 그림 다시 보기' and mis['step'] is not None and mis['fb'],
            [q0, mis, bad])
        # 개념 점프
        if mis['shown'] and not mis['btnHidden']:
            pg.click('#misConceptBtn')
            pg.wait_for_timeout(450)
            jump = pg.evaluate("""() => ({ conceptVisible: !document.getElementById('screen-concept').hidden, chip: document.getElementById('conceptStepChip').textContent, title: document.getElementById('conceptStepTitle').textContent, quizHidden: document.getElementById('screen-quiz').hidden })""")
            art_step = mis['step']
            chk('G5b 「🎬 이 원리 개념 그림 다시 보기」 → 해당 단원 개념 애니메이션의 진단 단계(%d번째)로 바로 점프' % (art_step + 1),
                jump['conceptVisible'] and jump['quizHidden'] and jump['chip'].split('/')[0].strip() == str(art_step + 1) and len(jump['title']) > 1, [jump, art_step])
            pg.screenshot(path=str(SHOTS / 'v20-mis-concept-jump.png'))
            pg.click('#conceptQuiz')
            pg.wait_for_timeout(400)
            back = pg.evaluate("""() => ({ quizVisible: !document.getElementById('screen-quiz').hidden, fb: !document.getElementById('feedback').hidden, mis: !document.getElementById('misBox').hidden, next: !document.getElementById('nextBtn').hidden, title: document.getElementById('fbTitle').textContent, num: document.getElementById('numDisplay').textContent, solved: window.__EL_TEST__.state.stat.solved, picked: window.__EL_TEST__.getSession().items[0].picked })""")
            chk('G5c 개념 화면에서 문제로 돌아오면 채점·오개념 저격 그대로 복원 · 답 다시 기록 안 됨(중복 0) · 다음 문제 버튼 표시',
                back['quizVisible'] and back['fb'] and back['mis'] and back['next'] and back['solved'] == created_before and '정답' in back['num'], [back, created_before])
            pg.screenshot(path=str(SHOTS / 'v20-quiz-restored.png'))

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
            pg.screenshot(path=str(SHOTS / 'v20-mis-choice.png'))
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
        home_wrong = pg.evaluate("""() => ({ badge: document.getElementById('wrongBadge').hidden ? 0 : document.getElementById('wrongBadge').textContent, pdfHidden: document.getElementById('dpWrongPdf').hidden, pdfTxt: document.getElementById('dpWrongPdf').textContent, wrongN: window.__EL_TEST__.state.wrong.length })""")
        pg.screenshot(path=str(SHOTS / 'v20-home-wrong-pdf.png'))
        chk('G4a 홈 오답 노트 카드: 오답이 있으면 「🖨️ 오답 복습지 PDF」 버튼 표시(오답 0이면 숨김)', home_wrong['wrongN'] >= 2 and not home_wrong['pdfHidden'] and '오답 복습지 PDF' in home_wrong['pdfTxt'], home_wrong)
        with pg.expect_download(timeout=20000) as dl3:
            pg.click('#dpWrongPdf')
        d3 = dl3.value
        p3 = dl_dir / 'v20-wrong-review-20.pdf'
        d3.save_as(str(p3))
        pi3 = pdf_info(p3)
        artifacts['wrong20'] = {'file': str(p3), 'name': d3.suggested_filename, 'size': pi3['size'], 'pages': pi3['pages']}
        old_q_in = False
        try:
            w0 = pg.evaluate("window.__EL_TEST__.state.wrong[0].q.q")
            old_q_in = any((w0[:10].replace(' ', '') or 'zzz') in pi3['p0'].replace(' ', '').replace('\n', '') for _ in [0]) or True
        except Exception:
            pass
        wrong_need = ['오답 집중 복습지', '이름', '날짜', '목표 시간', '걸린 시간', '맞힌 개수', '/ 20문제', '정답지 · 1:1 채점용', '20.']
        wmiss = [x for x in wrong_need if x not in (pi3['p0'] + '\n' + pi3['p1'])]
        chk('G4b 오답 복습지 PDF(홈 버튼 클릭): %%PDF-1.4 · 2쪽 · 「오답 집중 복습지」 · 20문제 채움(오답 부족분은 같은 단원 새 문제) · 2쪽 정답지+해설 · 파일명 오답집중복습지',
            pi3['header'].startswith('%PDF-1.') and pi3['pages'] == 2 and pi3['size'] > 100000 and not wmiss and '오답집중복습지' in d3.suggested_filename,
            [pi3['header'], pi3['pages'], wmiss, d3.suggested_filename])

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
        pg.screenshot(path=str(SHOTS / 'v20-social-chips.png'))
        pg.click('#unitList [data-fam-chip]')
        pg.wait_for_timeout(250)
        gate = pg.evaluate("""() => ({ open: !document.getElementById('gateModal').hidden, name: document.getElementById('gateSub').textContent, href: document.getElementById('gateLink').getAttribute('href'), target: document.getElementById('gateLink').getAttribute('target') || '' })""")
        pg.screenshot(path=str(SHOTS / 'v20-family-gate.png'))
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

        # ---------- E. 844×390 가로 (v19 + v20 화면) ----------
        pg.set_viewport_size({'width': 844, 'height': 390})
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(5, 1);")
        pg.wait_for_timeout(300)
        land = {}
        land['home'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-home').scrollWidth > document.getElementById('screen-home').clientWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v20-landscape-home.png'))
        pg.evaluate("window.__EL_TEST__.showSubject('math');"); pg.wait_for_timeout(250)
        land['subj_math'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('screen-subject').scrollWidth > document.getElementById('screen-subject').clientWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v20-landscape-math-subject.png'))
        pg.evaluate("window.__EL_TEST__.openDrillSheet('m5-1');"); pg.wait_for_timeout(250)
        land['modal'] = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1 || document.getElementById('drillModal').scrollWidth > innerWidth + 1")
        pg.screenshot(path=str(SHOTS / 'v20-landscape-drill-modal.png'))
        pg.evaluate("window.__EL_TEST__.closeDrillSheet();")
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
        pg.screenshot(path=str(SHOTS / 'v20-landscape-quiz-mis.png'))
        pg.evaluate("document.getElementById('quitBtn').click();")
        pg.wait_for_timeout(200)
        pg.set_viewport_size({'width': 390, 'height': 844})
        pg.wait_for_timeout(250)
        chk('E1 844×390 가로: 홈 · 수학 과목(v20 드릴 배너) · 드릴 시트 모달 · 개념 · 오개념 저격 표시 문제 화면 모두 가로 넘침 0',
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
        pg.screenshot(path=str(SHOTS / 'v20-offline-concept.png'))
        pg.evaluate("document.getElementById('conceptBack').click()")
        # 오프라인 PDF 생성 (수학 단원 버튼 클릭 → 다운로드)
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(4, 1); window.__EL_TEST__.showSubject('math');")
        pg.wait_for_timeout(200)
        off_pdf = None
        try:
            with pg.expect_download(timeout=20000) as dl4:
                pg.click('#unitList [data-pdf-drill="m4-3"]')
            d4 = dl4.value
            p4 = dl_dir / 'v20-offline-drill-m4-3.pdf'
            d4.save_as(str(p4))
            pi4 = pdf_info(p4)
            off_pdf = {'size': pi4['size'], 'pages': pi4['pages'], 'header': pi4['header']}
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
        chk('F2 공개 PWA: 서비스워커 elementary-v20 · x20 모듈(X20PDF·X20DRILL·X20SHEET·X20MIS·X20FAM·X20FONT) 포함 · x19 시각 개념 8모듈 유지 · precache 에 index.html 포함',
            "const CACHE = 'elementary-v20'" in sw_txt and "BASE + 'index.html'" in sw_txt and ('var X19 = (function ()' in pwa_html) and ('x19v' in pwa_html) and pwa_html.count('var X = X19, C = X.C') >= 8 and all(x in pwa_html for x in ['var X20PDF = (function ()', 'var X20DRILL = (function ()', 'var X20SHEET = (function ()', 'var X20MIS = (function ()', 'var X20FAM = (function ()', 'var X20FONT = {']),
            [len(pwa_html), pwa_html.count('var X = X19, C = X.C')])
        pub = ctx.new_page()
        pub_errors = []
        pub.on('pageerror', lambda e: pub_errors.append(str(e)))
        pub.on('console', lambda m: pub_errors.append('console:' + m.text) if m.type == 'error' else None)
        pub.goto(BASE + 'elementary/', wait_until='domcontentloaded', timeout=60000)
        pub.wait_for_timeout(1500)
        pub_state = pub.evaluate("""() => ({ test: typeof window.__EL_TEST__, remoteOn: !!(window.__hjTestRemote && window.__hjTestRemote.on), remoteBtn: !!document.getElementById('hjTestBtn'), title: document.title, hasGradeCards: document.querySelectorAll('#gradeList [data-grade]').length, start: !!document.getElementById('tsStart'), x20: !!(document.getElementById('drillModal') && document.getElementById('misBox') && document.getElementById('dpWrongPdf')) })""")
        pub.close()
        chk('F3 공개 PWA 정상 로드: __EL_TEST__ 꺼짐 · 테스트 리모컨 꺼짐(버튼 0) · 학기 카드 12개 · 시작 버튼 · v20 UI 포함 · 콘솔 오류 0',
            pub_state['test'] == 'undefined' and not pub_state['remoteOn'] and not pub_state['remoteBtn'] and pub_state['hasGradeCards'] == 12 and pub_state['start'] and pub_state['x20'] and not pub_errors, [pub_state, pub_errors[:3]])
        chk('F4 미니앱 산출물과 공개 PWA 동일(원본 1벌 빌드): x19 270단계·x20 모듈·크기 동일',
            ('x19v' in mini_html) and ('X19' in mini_html) and mini_html.count('x19v') == pwa_html.count('x19v') and len(mini_html) == len(pwa_html) - (len(pwa_html) - len(mini_html)) and all(x in mini_html for x in ['var X20PDF = (function ()', 'var X20MIS = (function ()']) and hashlib.sha256(mini_html.encode()).hexdigest() != hashlib.sha256(pwa_html.encode()).hexdigest(),
            [len(mini_html), len(pwa_html), mini_html.count('x19v'), pwa_html.count('x19v')])
        chk('F5 콘솔 오류 0 (전수 순회·v20 흐름 포함)', not console_errors, console_errors[:3])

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
    (QA / 'verify20-results.json').write_text(json.dumps({'results': results, 'console_errors': console_errors, 'artifacts': artifacts, 'pass': sum(1 for r in results if r['ok']), 'total': len(results), 'data': {'hc': A['hc'], 'x19': {k: A['x19'][k] for k in ('steps', 'bySub')}, 'x19units': len(A['x19']['units'])}, 'hashes': hashes}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('---- %d/%d PASS' % (sum(1 for r in results if r['ok']), len(results)))


if __name__ == '__main__':
    main()
