#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v50 — 14단원 × 4단계 문제·보기·해설·오답 라벨 전수 감사.

v49 감사 항목(중복 보기·정답 유일성·음수/0/비정수 오답·원인 라벨/해설 누락·숫자 일치)에 더해
v50 은 다음을 독립적으로 검산한다.
  · 정답 정확성: 토큰 식을 독립 유리수 계산기로 다시 계산해 생성기 정답과 100% 대조
    (add/sub/mix/mul/div/mdiv/paren/frac/dec/eq, pat 은 수열 규칙을 독립 판별)
  · 도형·비율·응용: 해설 속 등식(a×b=c 형태)을 독립 재계산해 모두 참인지 검산
  · 한국어 조사: 숫자 바로 뒤 조사(을/를·이/가·은/는·으로/로·과/와)를 한글 읽기 받침으로 검산
  · 오답 라벨-값 정합성: "한 칸 옆으로"(b×(q±1)), "×10/÷10", "더/덜", "곱하는 수 하나 더/덜",
    "나누지 않고 뺐어요"(a−b), "몫 십의 자리 ±10", "곱한 수를 하나 더했어요"(A±1) 등
"""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50-1')
PORT = int(os.environ.get('PORT', '9003'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
N = int(os.environ.get('N', '500'))
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

JS = r"""
async (N) => {
  const txt = await (await fetch('./index.html')).text();
  const i0 = txt.indexOf('var PG=(function(){');
  const i1 = txt.indexOf('\n})();\n\n/* ================================================================\n   사운드', i0);
  const PG = (new Function('esc', 'isKR', 'return ' + txt.slice(i0 + 4, i1 + 5)))(
    (s) => String(s).replace(/[&<>]/g, c => c === '&' ? '&amp;' : (c === '<' ? '&lt;' : '&gt;')), () => true);

  /* ---------- 독립 유리수 계산기 ---------- */
  const R2 = (n, d) => { d = d == null ? 1 : d; if (d < 0) { n = -n; d = -d; } const g = (a, b) => { a = Math.abs(a); b = Math.abs(b); while (b) { const t = a % b; a = b; b = t; } return a || 1; }; const k = g(n, d); return { n: n / k, d: d / k }; };
  const eqR = (a, b) => a.n * b.d === b.n * a.d;
  const addR = (a, b) => R2(a.n * b.d + b.n * a.d, a.d * b.d);
  const subR = (a, b) => R2(a.n * b.d - b.n * a.d, a.d * b.d);
  const mulR = (a, b) => R2(a.n * b.n, a.d * b.d);
  const divR = (a, b) => R2(a.n * b.d, a.d * b.n);
  const numR = (s) => { s = String(s); if (s.indexOf('.') >= 0) { const p = s.split('.'); return R2(parseInt(p[0] + p[1], 10), Math.pow(10, p[1].length)); } return R2(parseInt(s, 10), 1); };
  function evalToks(tokens, x) {
    const out = [], ops = [];
    const prec = (o) => (o === '+' || o === '−' || o === '-') ? 1 : (o === '×' || o === '÷') ? 2 : 0;
    const apply = () => { const o = ops.pop(); const b = out.pop(), a = out.pop(); out.push(o === '+' ? addR(a, b) : o === '×' ? mulR(a, b) : o === '÷' ? divR(a, b) : subR(a, b)); };
    for (const t of tokens) {
      if (t.k === 'f') out.push(R2(t.n, t.d));
      else if (t.k === 'n') out.push(numR(t.v));
      else if (t.k === 's' && t.v === '□') out.push(R2(x == null ? 0 : x, 1));
      else if (t.k === 's' && (t.v === '=' || t.v === '?')) continue;
      else if (t.k === 's') {
        const o = t.v;
        if (o === '(') ops.push(o);
        else if (o === ')') { while (ops.length && ops[ops.length - 1] !== '(') apply(); ops.pop(); }
        else { while (ops.length && ops[ops.length - 1] !== '(' && prec(ops[ops.length - 1]) >= prec(o)) apply(); ops.push(o); }
      }
    }
    while (ops.length) apply();
    return out[0];
  }
  const ARITH = { add: 1, sub: 1, mix: 1, mul: 1, div: 1, mdiv: 1, paren: 1, frac: 1, dec: 1 };

  /* ---------- 수열 규칙 독립 판별 ---------- */
  function patNext(a) {
    const [p, q, r, s] = a, res = [];
    const d1 = q - p, d2 = r - q, d3 = s - r;
    if (d1 === d2 && d2 === d3) res.push(['등차', s + d1]);
    if (p > 0 && q % p === 0 && r % q === 0 && s % r === 0 && q / p === r / q && r / q === s / r) res.push(['등비', s * (q / p)]);
    if (r === p + q && s === q + r) res.push(['피보나치', r + s]);
    if (q === p * 2 + 1 && r === q * 2 + 1 && s === r * 2 + 1) res.push(['×2+1', s * 2 + 1]);
    if (p * 3 === q && q * 3 === r && r * 3 === s) res.push(['×3', s * 3]);
    const sq0 = Math.round(Math.sqrt(p)), sq1 = Math.round(Math.sqrt(q)), sq2 = Math.round(Math.sqrt(r)), sq3 = Math.round(Math.sqrt(s));
    if (sq0 * sq0 === p && sq1 * sq1 === q && sq2 * sq2 === r && sq3 * sq3 === s && sq1 === sq0 + 1 && sq2 === sq1 + 1 && sq3 === sq2 + 1) res.push(['제곱수', (sq3 + 1) * (sq3 + 1)]);
    for (let k = 1; k < 40; k++) if (p === k * (k + 1) && q === (k + 1) * (k + 2) && r === (k + 2) * (k + 3) && s === (k + 3) * (k + 4)) res.push(['연속곱', (k + 4) * (k + 5)]);
    if (d1 > 0 && d2 < 0 && d1 === d3) res.push(['번갈아', s + d2]);
    if (d2 - d1 === d3 - d2 && d1 < d2 && d2 < d3) res.push(['증가차', s + (d3 + (d3 - d2))]);
    return res.map(x => x[1]);
  }

  /* ---------- 도형·비율·응용 해설 등식 독립 검산 ---------- */
  function whyEqCheck(why) {
    const bad = [];
    const re = /(-?\d+(?:\.\d+)?)(?:\s*([+−×÷\-])\s*(-?\d+(?:\.\d+)?))+\s*=\s*(-?\d+(?:\.\d+)?)/g;
    let m;
    while ((m = re.exec(why))) {
      const seg = m[0];
      const parts = seg.split('=');
      const lhs = parts[0].trim(), rhs = parseFloat(parts[1]);
      // 토큰화 후 좌→우 평가(문제 해설은 왼쪽부터 명시된 단계식)
      const tm = lhs.match(/-?\d+(?:\.\d+)?|[+−×÷\-]/g);
      if (!tm || tm.length < 3) continue;
      let i = 0;
      const getN = () => parseFloat(tm[i++]);
      let acc = getN();
      while (i < tm.length) { const op = tm[i++]; const b = getN(); if (isNaN(b)) break; acc = op === '+' ? acc + b : op === '−' || op === '-' ? acc - b : op === '×' ? acc * b : acc / b; }
      if (Math.abs(acc - rhs) > 1e-6 * Math.max(1, Math.abs(rhs)) && Math.abs(acc - rhs) > 0.011) bad.push(seg + ' (=' + acc + ')');
    }
    return bad;
  }

  /* ---------- 한국어 조사 검산 (숫자 바로 뒤 조사) ---------- */
  function josaClass(s) {
    const m = String(s).match(/(\d)(?:\.\d+)?$/);
    if (!m) return null;
    const d = +m[1];
    if (d === 2 || d === 4 || d === 5 || d === 9) return 'none';   // 이·사·오·구
    if (d === 1 || d === 7 || d === 8) return 'rieul';              // 일·칠·팔
    return 'cons';                                                  // 십·백·천·만·영·삼·육
  }
  function josaExpected(cls, j) {
    switch (j) {
      case '을': case '를': return cls === 'none' ? '를' : '을';
      case '이': case '가': return cls === 'none' ? '가' : '이';
      case '은': case '는': return cls === 'none' ? '는' : '은';
      case '으로': case '로': return cls === 'none' || cls === 'rieul' ? '로' : '으로';
      case '과': case '와': return cls === 'none' ? '와' : '과';
    }
    return null;
  }
  function josaBadText(s, out, where, kind, lv) {
    const re = /(\d+(?:\.\d+)?)(을|를|이|가|은|는|으로|로|과|와)(?=[\s.,!?)\]'"%~]|$)/g;
    let m;
    while ((m = re.exec(s))) {
      const cls = josaClass(m[1]); if (!cls) continue;
      const want = josaExpected(cls, m[2]);
      if (want !== m[2]) { out.push({ where, kind, lv, got: m[0], should: m[1] + want, text: s.slice(Math.max(0, m.index - 18), m.index + m[0].length + 12) }); const jk = where + ':' + m[2] + '→' + want + ' (' + kind + ')'; josaCats[jk] = (josaCats[jk] || 0) + 1; }
    }
  }

  function tokText(tokens) {
    return tokens.map(t => t.k === 'f' ? t.n + '/' + t.d : t.k === 'w' ? t.ko : String(t.v)).join(' ');
  }

  const kinds = PG.KINDS.map(k => k.id), levels = PG.LEVELS.map(l => l.id);
  const T = { tot: 0, dupC: 0, missAns: 0, negWrong: 0, zeroWrong: 0, badChoice: 0, choiceNotInt: 0, misMissing: 0, misGeneric: 0, misTotal: 0,
    whyEmpty: 0, whyNumBad: 0, ansNeg: 0, ansNonInt: 0, decDigitsBad: 0,
    mathMismatch: 0, mathChecked: 0, patMismatch: 0, shapeEqBad: 0, shapeEqChecked: 0,
    josaBad: 0, labelBad: 0, strayVar: 0, whyHangulInEn: 0, enPlaceS: 0 };
  const samples = [];
  const P = (tag, kind, lv, detail) => { if (samples.length < 200) samples.push({ tag, kind, lv, detail: String(detail).slice(0, 200) }); };
  const misHist = {};
  const labelCats = {}, josaCats = {};
  const josaSamples = [];
  const labelSamples = [];
  const mathSamples = [];

  const GENERIC = /정답과 헷갈리는 값을 골랐어요|받아올림·받아내림을 빠뜨렸거나|계산을 하나 잘못했어요 \(정답과 1 차이\)/;

  /* 오답 라벨-값 정합성 규칙 */
  function labelCheck(kind, lv, p, c, v, A, m, toks, nums) {
    const k = m.ko, out = [];
    const near = (x, y, eps) => Math.abs(x - y) <= (eps == null ? 1e-6 : eps);
    // 덧셈/뺄셈/혼합/곱셈/나눗셈 토큰 수
    const ar = nums || [];
    if (/한 칸 옆으로 봤어요 \((\d+)×(\d+)=(\d+)\)/.test(k)) { const mm = k.match(/\((\d+)×(\d+)=(\d+)\)/); const a = +mm[1], b = +mm[2], pr = +mm[3]; if (a * b !== pr) out.push('오구구단 산식 ' + k); if (Math.abs(v - b) > 1e-9) out.push('한 칸 옆 = ' + v + '≠' + b + ' :: ' + k); }
    if (/두 칸 옆으로 봤어요/.test(k) && ar.length >= 2) { const b = ar[1], q = A; if (!(near(v, q + 2) || near(v, q - 2))) out.push('두 칸 옆 값 ' + v + ' vs A=' + A); }
    if (/소수점을 오른쪽으로 한 자리 더 옮겼어요|소수점을 한 자리 더 옮겼어요 \(×10\)/.test(k) && !near(v, A * 10)) out.push('×10 값 ' + v + ' A=' + A + ' :: ' + k);
    if (/소수점을 왼쪽으로 한 자리 옮겼어요|소수점을 한 자리 덜 옮겼어요 \(÷10\)/.test(k) && !near(v, A / 10, 1e-9)) out.push('÷10 값 ' + v + ' A=' + A + ' :: ' + k);
    if (/오른쪽으로 두 자리 더 옮겼어요/.test(k) && !near(v, A * 100, 1e-6)) out.push('×100 값 ' + v + ' A=' + A);
    if (/왼쪽으로 두 자리 옮겼어요/.test(k) && !near(v, A / 100, 1e-9)) out.push('÷100 값 ' + v + ' A=' + A);
    if (/한 자리 더 옮겼어요/.test(k) && !/×10/.test(k) && !near(v, A * 10)) out.push('한자리더 값 ' + v + ' A=' + A);
    if (/한 자리 덜 옮겼어요/.test(k) && !/÷10/.test(k) && !near(v, A / 10, 1e-9)) out.push('한자리덜 값 ' + v + ' A=' + A);
    if (/곱하는 수를 하나 더 곱했어요 \((\d+) 대신 (\d+)\)/.test(k) && ar.length >= 2) { const mm = k.match(/\((\d+) 대신 (\d+)\)/); if (ar[0] * +mm[2] !== v) out.push('하나더곱 ' + ar[0] + '×' + mm[2] + '≠' + v); }
    if (/곱하는 수를 하나 덜 곱했어요 \((\d+) 대신 (\d+)\)/.test(k) && ar.length >= 2) { const mm = k.match(/\((\d+) 대신 (\d+)\)/); if (ar[0] * +mm[2] !== v) out.push('하나덜곱 ' + ar[0] + '×' + mm[2] + '≠' + v); }
    if ((kind === 'div' || kind === 'mdiv') && /나누지 않고 뺐어요/.test(k) && ar.length >= 2 && !near(v, ar[0] - ar[1])) out.push('나눗뺄셈 ' + ar[0] + '−' + ar[1] + '≠' + v);
    if ((kind === 'div' || kind === 'mdiv') && /나누는 수를 답으로 썼어요/.test(k) && ar.length >= 2 && !near(v, ar[1])) out.push('나누는수 ' + v + '≠' + ar[1]);
    if (/몫의 십의 자리를 하나 더 잡았어요/.test(k) && !near(v, A + 10)) out.push('몫+10 ' + v + ' A=' + A);
    if (/몫의 십의 자리를 하나 덜 잡았어요/.test(k) && !near(v, A - 10)) out.push('몫-10 ' + v + ' A=' + A);
    if (/곱한 수를 하나 더했어요/.test(k) && !near(v, A + 1)) out.push('비 +1 ' + v + ' A=' + A);
    const NOUNIT = /자리를 하나 (더|덜)|자리를 하나 (더|덜) 잡|변을 하나 (더|덜)|봉지를 하나|모둠을 하나|조각을 하나|컵을 하나|한 변을 하나|시간을 하나|한 명이 하나|나왔어요|받았어요|소수 첫째|소수 둘째/;
    const arithKind = ['add','sub','mix','mul','div','mdiv','frac','dec','eq','pat'].includes(kind);
    if (arithKind && !NOUNIT.test(k)) {
      if (/하나 덜 뺐어요|1만큼 덜 뺐어요/.test(k) && !near(v, A + 1)) out.push('덜뺌 +1 ' + v + ' A=' + A + ' :: ' + k);
      if (/하나 더 뺐어요|1만큼 더 뺐어요/.test(k) && !near(v, A - 1)) out.push('더뺌 -1 ' + v + ' A=' + A + ' :: ' + k);
      if (/하나 덜 세었어요|하나 덜 더했어요/.test(k) && !near(v, A - 1)) out.push('덜함 -1 ' + v + ' A=' + A + ' :: ' + k);
      if (/하나 더 세었어요|하나 더 더했어요/.test(k) && !near(v, A + 1)) out.push('더함 +1 ' + v + ' A=' + A + ' :: ' + k);
      if (/1만큼 덜 더했어요|1만큼 덜 세었어요/.test(k) && !near(v, A - 1)) out.push('1덜함 -1 ' + v + ' A=' + A);
      if (/1만큼 더 더했어요|1만큼 더 세었어요/.test(k) && !near(v, A + 1)) out.push('1더함 +1 ' + v + ' A=' + A);
    }
    if (/소수 첫째 자리를 하나 덜 뺐어요/.test(k)) { if (!near(v, A + 0.1, 1e-9)) out.push('소수+0.1 ' + v + ' A=' + A + ' :: ' + k); }
    else if (/소수 첫째 자리를 하나 더 뺐어요/.test(k)) { if (!near(v, A - 0.1, 1e-9)) out.push('소수-0.1 ' + v + ' A=' + A + ' :: ' + k); }
    else if (/소수 첫째 자리.*하나 덜/.test(k)) { if (!near(v, A - 0.1, 1e-9)) out.push('소수-0.1 ' + v + ' A=' + A + ' :: ' + k); }
    else if (/소수 첫째 자리.*하나 더/.test(k)) { if (!near(v, A + 0.1, 1e-9)) out.push('소수+0.1 ' + v + ' A=' + A + ' :: ' + k); }
    if (/소수 둘째 자리.*하나 덜/.test(k) && !near(v, A - 0.01, 1e-9)) out.push('소수-0.01 ' + v + ' A=' + A);
    if (/소수 둘째 자리.*하나 더/.test(k) && !near(v, A + 0.01, 1e-9)) out.push('소수+0.01 ' + v + ' A=' + A);
    if (/십의 자리를 하나 더 세었어요/.test(k) && !near(v, A + 10)) out.push('십+10 ' + v + ' A=' + A + ' :: ' + k);
    if (/십의 자리를 하나 더 뺐어요/.test(k) && !near(v, A - 10)) out.push('십-10 ' + v + ' A=' + A + ' :: ' + k);
    if (/십의 자리를 하나 덜 (세었|뺐)어요/.test(k) && !(/덜 뺐/.test(k) ? near(v, A + 10) : near(v, A - 10))) out.push('십±10 ' + v + ' A=' + A + ' :: ' + k);
    if (/백의 자리에서 10을 빌려 내림한 뒤 백을 하나 더 뺐어요|백의 자리를 하나 더 뺐어요/.test(k) && !near(v, A - 100)) out.push('백-100 ' + v + ' A=' + A);
    if (/백의 자리에서 받아내림하지 않았어요|천의 자리에서 받아내림하지 않았어요/.test(k) && !(v > A)) out.push('내림누락인데 작다 ' + v + ' A=' + A + ' :: ' + k);
    if (/일의 자리에서 1만큼 덜 뺐어요/.test(k) && !near(v, A + 1)) out.push('일덜뺌 +1 ' + v + ' A=' + A);
    if (/받아올림한 10을 더하지 않았어요|받아올림 누락|받아올림한 수를 더하지 않았어요/.test(k) && !(v < A)) out.push('받아올림 누락인데 크다 ' + v + ' A=' + A + ' :: ' + k);
    if (/받아올림한 10을 두 번 더했어요/.test(k) && !(v > A)) out.push('올림 두번인데 작다 ' + v + ' A=' + A);
    if (/백의 자리 받아올림을 빠뜨렸어요/.test(k) && !(v < A)) out.push('백올림 누락인데 크다 ' + v + ' A=' + A);
    if (/받아내림.*하지 않았어요|받아내림을 하지 않았어요/.test(k) && !(v > A)) out.push('받아내림 누락인데 작다 ' + v + ' A=' + A + ' :: ' + k);
    if (/기준량에서 뺀 수를 썼어요/.test(k) && ar.length >= 1 && !near(v, ar[0] - A)) out.push('기준량- ' + ar[0] + '−' + A + '≠' + v);
    if (/100%에서 뺀 반대쪽|100%에서 빼서 반대쪽|100에서 뺀 수를 썼어요/.test(k) && !near(v, 100 - A)) out.push('100-A ' + v + ' A=' + A);
    if (/약분을 하지 않았어요/.test(k) && p.frac && !near(v, A)) out.push('약분 ' + v + ' A=' + A);
    if (/(^|[ (])[a-zA-Z](를|가|도|은|는)( |$)|÷[a-zA-Z]를|×[a-zA-Z]를/.test(k)) out.push('변수명 노출 ' + k);
    return out;
  }

  for (const kind of kinds) for (const lv of levels) {
    for (let n = 0; n < N; n++) {
      const p = PG.make(kind, lv), A = p.ans.n / p.ans.d;
      T.tot++;
      const chv = p.choices.map(c => c.n / c.d);
      if (!p.choices || p.choices.length !== 3) { T.badChoice++; P('choices-len', kind, lv, chv); continue; }
      for (let i = 0; i < 3; i++) for (let j = i + 1; j < 3; j++) if (PG.eq(p.choices[i], p.choices[j])) { T.dupC++; P('dup-choice', kind, lv, PG.ratText(p.choices[i])); }
      let hits = 0; for (const c of p.choices) if (PG.eq(c, p.ans)) hits++;
      if (hits !== 1) { T.missAns++; P('hits', kind, lv, tokText(p.tokens)); }
      if (A < 0) { T.ansNeg++; P('ans-neg', kind, lv, tokText(p.tokens)); }
      if (!p.frac && !p.dec && Math.abs(A - Math.round(A)) > 1e-9) { T.ansNonInt++; P('ans-nonint', kind, lv, tokText(p.tokens)); }
      if (p.dec && p.ans.d > 100) T.decDigitsBad++;

      /* 1) 독립 정답 검산 */
      let mathOk = true;
      if (ARITH[kind]) {
        T.mathChecked++;
        const r = evalToks(p.tokens, null), ans = p.ans.dec ? R2(p.ans.n, p.ans.d) : R2(p.ans.n, p.ans.d);
        if (!r || !eqR(r, ans)) { mathOk = false; T.mathMismatch++; P('math-mismatch', kind, lv, tokText(p.tokens) + ' = ' + PG.ratText(p.ans) + ' eval=' + (r ? r.n + '/' + r.d : 'null')); }
      } else if (kind === 'eq') {
        T.mathChecked++;
        const eqi = p.tokens.findIndex(t => t.k === 's' && t.v === '=');
        const L = p.tokens.slice(0, eqi), Rr = p.tokens.slice(eqi + 1).filter(t => !(t.k === 's' && t.v === '?'));
        let sols = [];
        for (let x = 0; x <= 5000; x++) { try { if (eqR(evalToks(L, x), evalToks(Rr, x))) sols.push(x); } catch (e) {} if (sols.length > 1) break; }
        if (sols.length !== 1 || sols[0] !== p.ans.n) { mathOk = false; T.mathMismatch++; P('eq-mismatch', kind, lv, tokText(p.tokens) + ' ans=' + PG.ratText(p.ans) + ' sols=' + sols); }
      } else if (kind === 'pat') {
        T.mathChecked++;
        const arr = p.tokens.filter(t => t.k === 'n').map(t => parseFloat(t.v));
        const nx = patNext(arr);
        if (!nx.some(v => v === p.ans.n)) { mathOk = false; T.patMismatch++; P('pat-mismatch', kind, lv, arr.join(',') + ' ans=' + PG.ratText(p.ans) + ' rules=' + nx.join('|')); }
      } else {
        T.shapeEqChecked++;
        const badEq = whyEqCheck(p.why);
        if (badEq.length) { T.shapeEqBad++; P('why-eq-bad', kind, lv, tokText(p.tokens) + ' | ' + badEq.join('; ') + ' | ' + p.why); }
      }

      /* 2) 보기·오답·라벨 */
      for (let i = 0; i < 3; i++) {
        if (PG.eq(p.choices[i], p.ans)) continue;
        const v = chv[i];
        if (v < 0) { T.negWrong++; P('wrong-neg', kind, lv, PG.ratText(p.choices[i])); }
        if (Math.abs(v) < 1e-9) { T.zeroWrong++; P('wrong-zero', kind, lv, 'ans ' + PG.ratText(p.ans)); }
        if (!p.frac && !p.dec && Math.abs(v - Math.round(v)) > 1e-9) { T.choiceNotInt++; P('choice-nonint', kind, lv, PG.ratText(p.choices[i])); }
        const m = p.mis ? p.mis[i] : null; T.misTotal++;
        if (!m || !m.ko || !m.en) { T.misMissing++; P('mis-missing', kind, lv, PG.ratText(p.choices[i])); }
        else {
          misHist[m.ko] = (misHist[m.ko] || 0) + 1;
          if (GENERIC.test(m.ko)) { T.misGeneric++; P('mis-generic', kind, lv, m.ko + ' | ' + tokText(p.tokens)); }
          josaBadText(m.ko, josaSamples, 'mis', kind, lv);
          const lb = labelCheck(kind, lv, p, p.choices[i], v, A, m, p.tokens, (p.nums && p.nums.length ? p.nums : p.tokens.filter(t => t.k === 'n').map(t => parseFloat(t.v))));
          if (lb.length) { T.labelBad += lb.length; const lk = (kind + ':' + lb[0].split(' ')[0] + '|' + m.ko.replace(/[0-9]+/g, '#').slice(0, 34)); labelCats[lk] = (labelCats[lk] || 0) + 1; if (labelSamples.length < 1500) labelSamples.push({ kind, lv, q: tokText(p.tokens), ans: PG.ratText(p.ans), choice: PG.ratText(p.choices[i]), label: m.ko, bad: lb }); }
        }
      }
      for (let i = 0; i < 3; i++) { const c = p.choices[i], v = c.n / c.d; if (Math.abs(v) > Math.abs(A) * 3 + 50) P('huge-gap', kind, lv, PG.ratText(p.ans) + ' vs ' + PG.ratText(c)); }

      /* 3) 해설 */
      const why = p.why || '', whyEn = p.whyEn || '';
      if (!why || !whyEn) { T.whyEmpty++; P('why-empty', kind, lv, tokText(p.tokens)); }
      else {
        if (!/[가-힣]/.test(why)) { T.whyNumBad++; P('why-ko', kind, lv, why); }
        if (/[가-힣]/.test(whyEn)) { T.whyHangulInEn++; P('why-en-ko', kind, lv, whyEn); }
        if (/NaN|undefined|Infinity/.test(why + whyEn)) { T.whyNumBad++; P('why-nan', kind, lv, why); }
        if (p.frac || p.dec) { if (why.indexOf(PG.ratText(p.ans)) < 0) { T.whyNumBad++; P('why-no-ans', kind, lv, why + ' || ans=' + PG.ratText(p.ans)); } }
        else if (why.indexOf(String(p.ans.n)) < 0) { T.whyNumBad++; P('why-no-ans', kind, lv, why + ' || ans=' + p.ans.n); }
        if (/place\(s\)/.test(whyEn)) T.enPlaceS++;
        josaBadText(why, josaSamples, 'why', kind, lv);
        // 문제 토큰의 문장제/단위 텍스트 조사
        for (const t of p.tokens) if (t.k === 'w') josaBadText(t.ko, josaSamples, 'wt', kind, lv);
        // how many math equations in why are wrong (shape/ratio/app already counted via shapeEqBad)
      }
    }
  }
  T.josaBad = josaSamples.length;
  const checks = {
    'total>=14000(14×4×250+)': T.tot >= 14000,
    'choices-3/well-formed': T.badChoice === 0,
    'no-duplicate-choices': T.dupC === 0,
    'one-exact-answer': T.missAns === 0,
    'no-negative-wrong': T.negWrong === 0,
    'no-zero-wrong': T.zeroWrong === 0,
    'integer-only-choices': T.choiceNotInt === 0,
    'no-negative-answer': T.ansNeg === 0,
    'integer-answer-nonfrac': T.ansNonInt === 0,
    'dec-2dp-max': T.decDigitsBad === 0,
    'mis-label-ko+en-present': T.misMissing === 0,
    'mis-specific(no-generic-fallback)': T.misGeneric === 0,
    'mis-label-value-consistent': T.labelBad === 0,
    'why-ko+en-present': T.whyEmpty === 0,
    'why-number-consistent': T.whyNumBad === 0,
    'why-en-no-korean': T.whyHangulInEn === 0,
    'independent-math-100%': T.mathMismatch === 0 && T.patMismatch === 0,
    'why-equations-true(shape/ratio/app)': T.shapeEqBad === 0,
    'korean-josa-after-number': T.josaBad === 0
  };
  return { totals: T, checks, samples, josaSamples: josaSamples.slice(0, 80), labelCats, josaCats, labelSamples, misHistTop: Object.entries(misHist).sort((a, b) => b[1] - a[1]).slice(0, 40),
           version: (typeof MG_VER !== 'undefined') ? MG_VER : null };
}
"""

def main():
    srv = start_server()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
        t0 = time.time()
        res = pg.evaluate(JS, N)
        res['elapsed_s'] = round(time.time() - t0, 1)
        res['console'] = logs[:10]
        tag = os.environ.get('TAG', 'before')
        (ROOT / ('audit_v50full_%s.json' % tag)).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        print('version', res.get('version'), 'elapsed', res['elapsed_s'], 's')
        T = res['totals']
        print('TOTALS', json.dumps(T, ensure_ascii=False))
        cks = res['checks']
        print('AUDIT CHECKS: %d/%d PASS' % (sum(1 for v in cks.values() if v), len(cks)))
        for k, v in cks.items(): print(('  PASS ' if v else '  FAIL ') + k)
        seen = {}
        for s in res['samples']:
            seen[s['tag']] = seen.get(s['tag'], 0) + 1
            if seen[s['tag']] <= 6:
                print('  [%s] %s/%s %s' % (s['tag'], s['kind'], s['lv'], str(s['detail'])[:170]))
        print('LABEL CATS:')
        for kk, vv in sorted(res.get('labelCats', {}).items(), key=lambda x: -x[1])[:25]: print('  %5d %s' % (vv, kk))
        print('JOSA CATS:', sorted(res.get('josaCats', {}).items(), key=lambda x: -x[1])[:15])
        if res['josaSamples']:
            print('JOSA BAD (%d):' % len(res['josaSamples']))
            for j in res['josaSamples'][:25]: print('  ', j['where'], j['kind'], j['lv'], j['got'], '→', j['should'], '|', j['text'])
        if res['labelSamples']:
            print('LABEL BAD (%d):' % len(res['labelSamples']))
            for l in res['labelSamples'][:25]: print('  ', l['kind'], l['lv'], l['q'], '| ans', l['ans'], '| choice', l['choice'], '|', l['label'][:50], '|', l['bad'][:2])
        if logs: print('console:', logs[:5])
        b.close()
    if srv: srv.shutdown()

if __name__ == '__main__':
    main()
