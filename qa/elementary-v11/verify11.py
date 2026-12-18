#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v11 — 초2 수학 12단원 개념 애니메이션·설명 전면 재설계 검증 (390×844)

  A. 데이터: 12단원 v11 · 단원마다 6~12단계(총 94단계) · 매 단계 hero/lines 3/ask(정답 1개)/tip/SVG
              나머지 59단원은 기존 v10 형식 그대로(4~5단계, s/ex/tip) — 호환 회귀
  B. 12단원 × 전 단계: 렌더 · SVG viewBox 밖 넘침 0 · 보이는 글자 겹침 0 · 애니메이션 > 0
              · 390×844 세로 스크롤 0 · 참여형: 오답 → wrong, 정답 → solved+스테이지 이어 움직임
  C. 오답/정답 피드백 · 단계 이동 · 다시 보기 초기화 · 참여형 버튼 터치
  D. 대표 스크린샷 (m1-3 받아올림/받아내림, m2-2 곱셈구구, m2-4 시계, m1-4 자)
  E. 나머지 학년(1·3·4·5·6) 기존 개념 화면 회귀 (렌더 + 기존 설명 상자)
  F. 콘솔 오류 0 · 공개 PWA 테스트 리모컨 0 · 서비스워커 elementary-v11 · 오프라인 열림
  G. 피클 미니앱 파일(v11 포함) · 라이브 해시 일치
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys, hashlib

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[1]
HS = WS / 'work' / 'happystudy'
PORT = 8912
SHOTS = HERE / 'shots'
SHOTS.mkdir(exist_ok=True)

G2 = ['m1-1', 'm1-2', 'm1-3', 'm1-4', 'm1-5', 'm1-6', 'm2-1', 'm2-2', 'm2-3', 'm2-4', 'm2-5', 'm2-6']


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

BASE = f'http://127.0.0.1:{PORT}/happystudy/'
results, console_errors = [], []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:400]))


JS = r"""
window.__v = {
  finishAll() {
    document.getAnimations().forEach(a => {
      try {
        const tm = a.effect ? a.effect.getComputedTiming() : null;
        if (tm && tm.endTime !== Infinity && tm.endTime !== undefined) a.finish();
        else if (tm) a.currentTime = (tm.delay || 0) + 500;
      } catch (e) {}
    });
  },
  effOpacity(el, stop) {
    let op = 1, e = el;
    while (e && e !== stop) { op *= parseFloat(getComputedStyle(e).opacity || '1'); e = e.parentElement; }
    return op;
  },
  inspect() {
    this.finishAll();
    const stage = document.getElementById('conceptStage');
    const svg = stage.querySelector('svg');
    if (!svg) return { err: 'no-svg' };
    const vb = svg.viewBox.baseVal;
    const out = { texts: [], overflow: [], anims: 0 };
    const sr = svg.getBoundingClientRect();
    out.svgBox = [Math.round(sr.left), Math.round(sr.top), Math.round(sr.width), Math.round(sr.height)];
    svg.querySelectorAll('text').forEach(t => {
      const b = t.getBBox();
      const op = this.effOpacity(t, svg);
      out.texts.push({ t: t.textContent.slice(0, 22), x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1), op: +op.toFixed(2) });
      if (b.x < -1 || b.y < -1 || b.x + b.width > vb.width + 1 || b.y + b.height > vb.height + 1) out.overflow.push({ t: t.textContent.slice(0, 20), x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1) });
    });
    svg.querySelectorAll('rect,circle,polygon,path,line').forEach(el => {
      try {
        const b = el.getBBox();
        if (!b.width && !b.height) return;
        const op = this.effOpacity(el, svg);
        if (op < 0.05) return;
        if (b.x < -1 || b.y < -1 || b.x + b.width > vb.width + 1 || b.y + b.height > vb.height + 1) out.overflow.push({ sh: el.tagName, x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1) });
      } catch (e) {}
    });
    out.anims = document.getAnimations().length;
    const scr = document.getElementById('screen-concept');
    out.scr = { ch: scr.clientHeight, sh: scr.scrollHeight };
    out.docW = document.documentElement.scrollWidth; out.innerW = window.innerWidth;
    out.solved = stage.classList.contains('solved');
    out.stageCls = stage.className;
    out.chip = document.getElementById('conceptStepChip').textContent;
    out.title = document.getElementById('conceptStepTitle').textContent;
    out.hero = document.getElementById('c11Hero').textContent;
    out.lines = [...document.querySelectorAll('#c11Steps .c11-step')].map(x => x.textContent);
    out.q = document.getElementById('c11Q').textContent;
    out.opts = [...document.querySelectorAll('#c11Opts .c11-opt')].map(b => ({ t: b.textContent, cls: b.className }));
    const fb = document.getElementById('c11Fb');
    out.fb = fb.hidden ? '' : fb.textContent; out.fbCls = fb.className;
    out.tip = document.getElementById('c11Tip').hidden ? '' : document.getElementById('c11TipTx').textContent;
    out.legacyHidden = document.getElementById('conceptSay').hidden && document.getElementById('conceptEx').hidden && document.getElementById('conceptTip').hidden;
    out.dots = document.querySelectorAll('#conceptDots span').length;
    out.nextDis = document.getElementById('conceptNext').disabled;
    out.prevDis = document.getElementById('conceptPrev').disabled;
    out.quizBtn = document.getElementById('conceptQuiz').textContent;
    out.box11Hidden = document.getElementById('concept11').hidden;
    const q = (id) => document.getElementById(id);
    out.actB = Math.round(document.querySelector('.concept-actions').getBoundingClientRect().bottom);
    out.vh = window.innerHeight;
    return out;
  },
  overlaps(info) {
    const ts = info.texts || [], res = [];
    for (let a = 0; a < ts.length; a++) for (let b = a + 1; b < ts.length; b++) {
      const A = ts[a], B = ts[b];
      if (A.op < 0.05 || B.op < 0.05) continue;
      const ix = Math.min(A.x + A.w, B.x + B.w) - Math.max(A.x, B.x);
      const iy = Math.min(A.y + A.h, B.y + B.h) - Math.max(A.y, B.y);
      if (ix > 1.5 && iy > 1.5) res.push([A.t, B.t, +ix.toFixed(1), +iy.toFixed(1)]);
    }
    return res;
  },
  clickWrong() {
    const opts = [...document.querySelectorAll('#c11Opts .c11-opt')];
    const T = window.__EL_TEST__;
    const step = T.MATH_CONCEPTS[window.__curUid].steps[window.__curIdx];
    const wi = step.ask.opts.findIndex(o => !o.ok);
    if (wi < 0) return { err: 'no-wrong' };
    opts[wi].click();
    const stage = document.getElementById('conceptStage');
    const fb = document.getElementById('c11Fb');
    const r = { wrongCls: opts[wi].className, solved: stage.classList.contains('solved'), fb: fb.textContent, fbCls: fb.className, fbHidden: fb.hidden };
    this.finishAll();
    r.stageOpacityOk = getComputedStyle(stage.querySelector('.ok') || stage).opacity;
    return r;
  },
  clickRight() {
    const opts = [...document.querySelectorAll('#c11Opts .c11-opt')];
    const T = window.__EL_TEST__;
    const step = T.MATH_CONCEPTS[window.__curUid].steps[window.__curIdx];
    const oi = step.ask.opts.findIndex(o => o.ok);
    opts[oi].click();
    const stage = document.getElementById('conceptStage');
    const fb = document.getElementById('c11Fb');
    this.finishAll();
    const okEls = [...stage.querySelectorAll('.ok')];
    const visOk = okEls.filter(e => this.effOpacity(e, stage) > 0.5).length;
    const r = { rightCls: opts[oi].className, solved: stage.classList.contains('solved'), fb: fb.textContent, fbCls: fb.className, okCount: okEls.length, visOk };
    // 정답 후 다른 보기(오답)를 눌러도 무시되는지
    const wj = step.ask.opts.findIndex(o => !o.ok);
    if (wj >= 0) { const before = fb.textContent; opts[wj].click(); r.ignoreAfter = fb.textContent === before; }
    return r;
  }
};
"""


def new_page(ctx, errors=True):
    pg = ctx.new_page()
    if errors:
        pg.on('console', lambda m: console_errors.append('console: ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: console_errors.append('pageerror: ' + str(e)))
    return pg


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage'])
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg = new_page(ctx)
        pg.goto(BASE + 'elementary/?eldebug=1', wait_until='domcontentloaded', timeout=40000)
        pg.wait_for_timeout(700)
        pg.evaluate(JS)
        if pg.is_visible('#tsStart'):
            pg.click('#tsStart'); pg.wait_for_timeout(300)
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.state.sound='off'; window.__EL_TEST__.chooseGrade(2)")
        pg.wait_for_timeout(150)

        # ============ A. 데이터 ============
        data = pg.evaluate("""(() => {
          const T = window.__EL_TEST__, MC = T.MATH_CONCEPTS;
          const keys = Object.keys(MC);
          const g2 = ['m1-1','m1-2','m1-3','m1-4','m1-5','m1-6','m2-1','m2-2','m2-3','m2-4','m2-5','m2-6'];
          const out = { total: keys.length, g2: {}, otherBad: [], otherSteps: 0, otherUnits: 0, g2bad: [] };
          g2.forEach(k => {
            const u = MC[k]; if (!u) { out.g2bad.push(k + ':missing'); return; }
            out.g2[k] = { n: u.steps.length, v11: !!u.v11, name: u.name };
            if (!u.v11) out.g2bad.push(k + ':no-v11');
            if (u.steps.length < 6) out.g2bad.push(k + ':steps' + u.steps.length);
            u.steps.forEach((s, i) => {
              const tag = k + '[' + i + ']';
              if (!s.t || s.t.length < 4) out.g2bad.push(tag + ':t');
              if (!s.hero || s.hero.length < 6 || s.hero.length > 60) out.g2bad.push(tag + ':hero' + (s.hero ? s.hero.length : 0));
              if (!Array.isArray(s.lines) || s.lines.length !== 3) out.g2bad.push(tag + ':lines');
              else s.lines.forEach(l => { if (!l[0] || l[0].length > 34) out.g2bad.push(tag + ':line' + l[0].length); });
              if (!s.ask || !s.ask.q || s.ask.q.length > 60) out.g2bad.push(tag + ':q');
              const oks = s.ask ? s.ask.opts.filter(o => o.ok).length : 0;
              if (!s.ask || s.ask.opts.length < 2 || s.ask.opts.length > 3 || oks !== 1) out.g2bad.push(tag + ':opts' + (s.ask ? s.ask.opts.length + '/' + oks : ''));
              if (s.ask) s.ask.opts.forEach(o => { if (!o.ok && !o.why) out.g2bad.push(tag + ':why'); });
              if (!s.ask.ok || s.ask.ok.length > 48) out.g2bad.push(tag + ':okfb' + (s.ask.ok ? s.ask.ok.length : 0));
              if (!s.tip || s.tip.length < 8 || s.tip.length > 60) out.g2bad.push(tag + ':tip' + (s.tip ? s.tip.length : 0));
              if (!s.v || s.v.indexOf('<svg') < 0 || s.v.indexOf('g2v') < 0) out.g2bad.push(tag + ':v');
              if (s.v && !/(a-pop|a-fade|a-draw|a-move|a-grow|a-cut|a-walk|ok-[a-z]+|g2-auto)/.test(s.v)) out.g2bad.push(tag + ':no-motion');
              if (s.v && /data-count/.test(s.v)) out.g2bad.push(tag + ':counter?');
            });
          });
          keys.forEach(k => {
            if (g2.indexOf(k) >= 0) return;
            out.otherUnits++;
            const u = MC[k];
            out.otherSteps += u.steps.length;
            if (u.steps.length < 4 || u.steps.length > 5) out.otherBad.push(k + ':steps' + u.steps.length);
            u.steps.forEach((s, i) => {
              if (!s.s || s.s.length < 60 || !s.ex || s.ex.length < 15 || !s.tip || s.tip.length < 20) out.otherBad.push(k + '[' + i + ']:fmt');
              if (s.hero) out.otherBad.push(k + '[' + i + ']:v11-leak');
            });
          });
          return out;
        })()""")
        chk('A1 수학 개념 71단원 유지 (초2 12단원 v11 적용)', data['total'] == 71 and not data['g2bad'], [data['total'], data['g2bad'][:5]])
        tot = sum(v['n'] for v in data['g2'].values())
        chk('A2 초2 12단원 = 6~12단계 총 94단계 · 매 단계 hero/①②③/참여형/팁/SVG 모션', tot == 94 and all(v['n'] >= 6 for v in data['g2'].values()) and all(v['v11'] for v in data['g2'].values()), [(k, v['n']) for k, v in data['g2'].items()])
        chk('A3 나머지 59단원 v10 형식 그대로 (265단계 · s/ex/tip)', data['otherUnits'] == 59 and data['otherSteps'] == 265 and not data['otherBad'], [data['otherUnits'], data['otherSteps'], data['otherBad'][:5]])

        # ============ B/C. 초2 12단원 전 단계 렌더 · 겹침 · 참여형 ============
        bad, inter_bad, nsteps, max_scroll = [], [], 0, 0
        reps = {('m1-3', 0): 'v11-m1-3-addcarry', ('m1-3', 5): 'v11-m1-3-subborrow', ('m1-3', 7): 'v11-m1-3-zeroborrow',
                ('m2-2', 1): 'v11-m2-2-gugu4', ('m2-2', 9): 'v11-m2-2-nine', ('m2-4', 2): 'v11-m2-4-clock5',
                ('m2-4', 6): 'v11-m2-4-after', ('m1-4', 0): 'v11-m1-4-ruler', ('m1-2', 2): 'v11-m1-2-rect',
                ('m1-1', 2): 'v11-m1-1-place', ('m1-6', 0): 'v11-m1-6-mul3', ('m2-6', 0): 'v11-m2-6-seq', ('m2-5', 2): 'v11-m2-5-bar', ('m1-5', 0): 'v11-m1-5-class'}
        for uid in G2:
            pg.evaluate("window.__curUid=%s; window.__EL_TEST__.openConcept(%s,{grade:2,subject:'math'})" % (json.dumps(uid), json.dumps(uid)))
            pg.wait_for_timeout(160)
            n = data['g2'][uid]['n']
            if pg.evaluate("window.__t = [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id); window.__t") != ['screen-concept']:
                bad.append((uid, 'no-open')); continue
            for i in range(n):
                pg.evaluate("window.__curIdx=%d" % i)
                pg.wait_for_timeout(90)
                q = pg.evaluate("window.__v.inspect()")
                nsteps += 1
                if q.get('err'): bad.append((uid, i, q['err'])); continue
                if '%d / %d' % (i + 1, n) not in q['chip']: bad.append((uid, i, 'chip', q['chip']))
                if q['dots'] != n: bad.append((uid, i, 'dots', q['dots'], n))
                if q['box11Hidden'] or not q['legacyHidden']: bad.append((uid, i, 'box', q['box11Hidden'], q['legacyHidden']))
                if len(q['lines']) != 3 or len(q['hero']) < 4 or not q['q'] or len(q['opts']) < 2 or not q['tip']: bad.append((uid, i, 'text-missing'))
                if q['docW'] > q['innerW'] + 0.5: bad.append((uid, i, 'docwidth', q['docW'], q['innerW']))
                sc = q['scr']['sh'] - q['scr']['ch']
                max_scroll = max(max_scroll, sc)
                if sc > 0: bad.append((uid, i, 'scroll', sc))
                if q['actB'] > q['vh'] + 0.5: bad.append((uid, i, 'actB', q['actB'], q['vh']))
                if q['overflow']: bad.append((uid, i, 'overflow', q['overflow'][:2]))
                ov = pg.evaluate("(i)=>window.__v.overlaps(i)", q)
                if ov: bad.append((uid, i, 'overlap-q', ov[:2]))
                if q['anims'] <= 0: bad.append((uid, i, 'no-anim-pre'))
                if q['solved']: bad.append((uid, i, 'solved-too-early'))
                # 오답 → 정답
                wr = pg.evaluate("window.__v.clickWrong()")
                if wr.get('solved') or 'wrong' not in wr.get('wrongCls', '') or not wr.get('fb') or 'bad' not in wr.get('fbCls', '') or wr.get('fbHidden'):
                    inter_bad.append((uid, i, 'wrong', wr))
                rt = pg.evaluate("window.__v.clickRight()")
                a = pg.evaluate("window.__v.inspect()")
                ov2 = pg.evaluate("(i)=>window.__v.overlaps(i)", a)
                if ov2: bad.append((uid, i, 'overlap-a', ov2[:2]))
                if a['overflow']: bad.append((uid, i, 'overflow-a', a['overflow'][:2]))
                if a['anims'] <= 0: bad.append((uid, i, 'no-anim-post'))
                if not rt.get('solved') or 'right' not in rt.get('rightCls', '') or 'ok' not in rt.get('fbCls', '') or not rt.get('fb'):
                    inter_bad.append((uid, i, 'right', rt))
                if rt.get('okCount', 0) > 0 and rt.get('visOk', 0) < 1: inter_bad.append((uid, i, 'ok-hidden', rt.get('okCount'), rt.get('visOk')))
                if rt.get('ignoreAfter') is False: inter_bad.append((uid, i, 'not-ignore-after'))
                if (uid, i) in reps:
                    pg.screenshot(path=str(SHOTS / (reps[(uid, i)] + '.png')))
                if i < n - 1:
                    pg.evaluate("document.getElementById('conceptNext').click()")
                    pg.wait_for_timeout(70)
                else:
                    if not a['nextDis'] or '문제 풀러 가기' not in a['quizBtn']: bad.append((uid, i, 'last-btn', a['nextDis'], a['quizBtn']))
            # 다시 보기 초기화 확인 (마지막 단계에서 정답 후)
            pg.evaluate("document.getElementById('conceptReplay').click()")
            pg.wait_for_timeout(90)
            rp = pg.evaluate("window.__v.inspect()")
            if rp['solved'] or 'wrong' in ' '.join(o['cls'] for o in rp['opts']) or rp['fb']:
                inter_bad.append((uid, 'replay-reset'))
            pg.evaluate("document.getElementById('conceptBack').click()")
            pg.wait_for_timeout(70)
        chk('B1 초2 12단원 %d단계 렌더 · SVG 넘침 0 · 글자 겹침 0 · 애니메이션 > 0' % nsteps, nsteps == 94 and not bad, bad[:6])
        chk('B2 390×844 한 화면(세로 스크롤 0) · 하단 버튼 화면 안', max_scroll <= 0, max_scroll)
        chk('C1 참여형: 오답→wrong·bad 피드백, 정답→solved·스테이지 이어 움직임·정답 피드백, 다시 보기 초기화', not inter_bad, inter_bad[:5])

        # ============ E. 나머지 학년 전 단계 회귀 (265단계) ============
        other = pg.evaluate("""(() => Object.keys(window.__EL_TEST__.MATH_CONCEPTS).filter(k => !/^m[12]-/.test(k)))()""")
        reg_bad, reg_steps = [], 0
        for uid in other:
            g = 1 if uid.startswith('m1g') else int(uid[1])
            pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(%d); window.__EL_TEST__.openConcept(%s,{grade:%d,subject:'math'})" % (g, json.dumps(uid), g))
            pg.wait_for_timeout(70)
            n = pg.evaluate("window.__EL_TEST__.MATH_CONCEPTS[%s].steps.length" % json.dumps(uid))
            for i in range(n):
                r = pg.evaluate("""(() => { const st=document.getElementById('conceptStage');
                  const say=document.getElementById('conceptSay'), ex=document.getElementById('conceptEx'), tip=document.getElementById('conceptTip');
                  const b=(e)=>{ if(!e || e.hidden) return null; const r=e.getBoundingClientRect(); return r.left>=-0.5 && r.right<=window.innerWidth+0.5; };
                  return { content: st.innerHTML.length, say: !say.hidden && say.textContent.length >= 60 && b(say),
                    ex: !ex.hidden && b(ex), tip: !tip.hidden && b(tip), h11: document.getElementById('concept11').hidden,
                    cls: st.className, title: document.getElementById('conceptStepTitle').textContent,
                    docW: document.documentElement.scrollWidth, innerW: window.innerWidth,
                    chip: document.getElementById('conceptStepChip').textContent }; })()""")
                reg_steps += 1
                if not (r['content'] >= 80 and r['say'] and r['ex'] and r['tip'] and r['h11'] and 'g2' not in r['cls'] and r['title'] and r['docW'] <= r['innerW'] + 0.5 and r['chip'].startswith('%d / ' % (i + 1))):
                    reg_bad.append((uid, i, r))
                if i < n - 1:
                    pg.evaluate("document.getElementById('conceptNext').click()")
                    pg.wait_for_timeout(35)
            pg.evaluate("document.getElementById('conceptBack').click()")
            pg.wait_for_timeout(30)
        chk('E1 1·3·4·5·6학년 59단원 %d단계 기존 v10 개념 화면 회귀 (설명·예시·팁 상자 그대로)' % reg_steps, reg_steps == 265 and not reg_bad, reg_bad[:4])

        # ============ F. 공개 PWA · 리모컨 0 · SW · 오프라인 ============
        pg2 = new_page(ctx)
        pg2.goto(BASE + 'elementary/', wait_until='domcontentloaded', timeout=40000)
        pg2.wait_for_timeout(700)
        remote = pg2.evaluate("({btn: !!document.getElementById('hjTestBtn') || !!document.getElementById('hjTestPanel'), hook: typeof window.__EL_TEST__ !== 'undefined', panel: document.querySelectorAll('[id^=\"hjTest\"]').length})")
        chk('F1 공개 PWA 🧪 리모컨 0건', (not remote['btn']) and (not remote['hook']) and remote['panel'] == 0, remote)
        # 공개 UI 경로로 초2 개념 열기
        if pg2.is_visible('#tsStart'):
            pg2.click('#tsStart'); pg2.wait_for_timeout(350)
        scr2 = pg2.evaluate("[...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id)")
        if scr2 != ['screen-grade'] and pg2.is_visible('#gradeChip'):
            pg2.click('#gradeChip'); pg2.wait_for_timeout(350)
        if pg2.evaluate("[...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id)") == ['screen-grade']:
            pg2.click('[data-grade="2"]'); pg2.wait_for_timeout(350)
        pg2.click('[data-subject="math"]'); pg2.wait_for_timeout(350)
        pg2.click('.concept-mini[data-concept="m2-2"]'); pg2.wait_for_timeout(450)
        pub = pg2.evaluate("""(() => ({ mode: document.getElementById('conceptMode').textContent, chip: document.getElementById('conceptStepChip').textContent,
            hero: document.getElementById('c11Hero').textContent, q: document.getElementById('c11Q').textContent,
            opts: document.querySelectorAll('#c11Opts .c11-opt').length, stageSvg: !!document.querySelector('#conceptStage svg.g2v') }))()""")
        chk('F2 공개 PWA에서 초2 수학 → 개념 애니메이션 v11 열림', '곱셈구구' in pub['mode'] and pub['chip'] == '1 / 12' and len(pub['hero']) > 4 and pub['opts'] == 3 and pub['stageSvg'], pub)
        pg2.screenshot(path=str(SHOTS / 'v11-live-route-g2.png'))
        pg2.evaluate("navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready)")
        pg2.wait_for_timeout(2400)
        pg2.reload(wait_until='domcontentloaded')
        pg2.wait_for_timeout(800)
        ctrl = pg2.evaluate("!!navigator.serviceWorker.controller")
        keys = pg2.evaluate("async () => (await caches.keys()).join(',')")
        chk('F3 서비스워커 제어 · 캐시 elementary-v11', ctrl and 'elementary-v11' in str(keys), [ctrl, keys])
        cached = pg2.evaluate("caches.open('elementary-v11').then(c=>c.keys()).then(a=>a.map(r=>new URL(r.url).pathname))")
        chk('F4 캐시에 index·표지·글꼴', any(x.endswith('/elementary/index.html') for x in cached) and any(x.endswith('study-cover.webp') for x in cached) and any(x.endswith('pretendard-var.woff2') for x in cached), cached)
        ctx.set_offline(True)
        try:
            pg2.reload(wait_until='domcontentloaded', timeout=30000)
            pg2.wait_for_timeout(900)
            ok = pg2.is_visible('#titleScreen') and '초등 공부방' in pg2.inner_text('#titleScreen')
            chk('F5 오프라인에서 앱 열림', ok, '')
        except Exception as e:
            chk('F5 오프라인에서 앱 열림', False, str(e)[:200])
        ctx.set_offline(False)

        # ============ D/E 콘솔 오류 ============
        errs = [e for e in console_errors if 'favicon' not in e]
        chk('D1 콘솔 오류 0건', len(errs) == 0, errs[:4])

        # ============ G. 미니앱 · 라이브 파일 ============
        mini = (WS / 'mini-apps' / 'grade2-study' / 'index.html').read_text(encoding='utf-8')
        live = (HS / 'elementary' / 'index.html').read_text(encoding='utf-8')
        sw = (HS / 'elementary' / 'sw.js').read_text(encoding='utf-8')
        chk('G1 피클 미니앱·PWA 파일 v11 포함 + sw elementary-v11', ('function guguRow' in mini and 'id="concept11"' in mini and 'function guguRow' in live and 'id="concept11"' in live and 'elementary-v11' in sw), [len(mini), len(live)])
        chk('G2 미니앱·PWA 모두 v11 레슨 12단원(94단계) 포함', all(x in mini and x in live for x in ['m1-3', 'm2-2', 'function guguRow', 'function subZeroBorrow', 'function shapeRiddle', 'function clockFive']), [len(mini), len(live)])
        browser.close()

    passed = len([r for r in results if r['ok']])
    print(f'TOTAL {len(results)} PASS {passed} FAIL {len(results) - passed}')
    print('console_errors', len(console_errors), console_errors[:3])
    (HERE / 'verify11-results.json').write_text(json.dumps({'total': len(results), 'passed': passed, 'results': results, 'console_errors': console_errors}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('RESULT', 'PASS' if passed == len(results) else 'FAIL')
    return 0 if passed == len(results) else 1


if __name__ == '__main__':
    sys.exit(run())
