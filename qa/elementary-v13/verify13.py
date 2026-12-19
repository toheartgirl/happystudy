#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v13 — 초1·초4 수학 개념 애니메이션·설명 전면 재설계 + 단원→개념→문제 흐름 검증 (390×844)

  A. 데이터: 초1 11단원 v13 · 8~10단계 · 초4 12단원 v13 · 8~10단계 · 매 단계 hero/lines 3/ask(정답 1개)/tip/SVG
              초2 v11 94단계 · 초3 v12 109단계 유지 · 나머지 5·6학년 24단원 111단계 v10 유지
  B. 초1·초4 전 단계: 렌더 · SVG viewBox 넘침 0 · 보이는 글자 겹침 0 · 애니메이션 > 0
              · 390×844 세로 스크롤 0(정답 후 포함) · 오답 → wrong, 정답 → solved+스테이지 이어 움직임
  C. 오답/정답 피드백 · 단계 이동 · 다시 보기 초기화 · 참여형 버튼 터치
  D. 초2 v11 12단원 94단계 · 초3 v12 12단원 109단계 회귀
  E. 5·6학년 24단원 111단계 기존 v10 개념 화면 회귀
  F. UX 흐름: 단원 카드 클릭 → 개념 화면 먼저 열림 / 보조 ✏️ 바로 문제 풀기 → 퀴즈 직행
              / 개념 → 🎉 문제 풀러 가기(마지막 단계 강조) → 퀴즈 / 퀴즈 상단 🎬 개념 보기 → 개념 → ← 문제로 돌아가기
              / 개념 없는 단원은 카드 클릭 시 바로 퀴즈 / 개념 카드(비수학)도 카드 클릭 시 개념 한눈에 먼저
  G. 공개 PWA 🧪 리모컨 0 · SW elementary-v13 · 캐시 · 오프라인 · PWA에서 위 흐름
  H. 피클 미니앱·라이브 파일 v13 포함
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys, time

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[1]
HS = WS / 'work' / 'happystudy'
PORT = 8931
SHOTS = HERE / 'shots'
SHOTS.mkdir(exist_ok=True)

G1 = ['m1g-%d' % i for i in range(1, 12)]
G4 = ['m4-%d' % i for i in range(1, 13)]
G3 = ['m3-%d' % i for i in range(1, 13)]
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
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:500]), flush=True)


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
      out.texts.push({ t: t.textContent.slice(0, 24), x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1), op: +op.toFixed(2) });
      if (b.x < -1 || b.y < -1 || b.x + b.width > vb.width + 1 || b.y + b.height > vb.height + 1) out.overflow.push({ tag: 'text', t: t.textContent.slice(0, 20), x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1) });
    });
    svg.querySelectorAll('rect,circle,polygon,path,line,ellipse').forEach(el => {
      try {
        const b = el.getBBox();
        if (!b.width && !b.height) return;
        if (this.effOpacity(el, svg) < 0.05) return;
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
    out.nextTxt = document.getElementById('conceptNext').textContent;
    out.quizBtn = document.getElementById('conceptQuiz').textContent;
    out.quizPulse = document.getElementById('conceptQuiz').classList.contains('pulse');
    out.box11Hidden = document.getElementById('concept11').hidden;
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
    return { wrongCls: opts[wi].className, solved: stage.classList.contains('solved'), fb: fb.textContent, fbCls: fb.className, fbHidden: fb.hidden };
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


def walk_interactive(pg, units, counts, grade, label, reps=None, capture=False):
    """전 단계 렌더 + 오답/정답 + 다시보기 + 넘침/겹침/스크롤. returns (bad, inter_bad, nsteps, maxscroll)"""
    bad, inter_bad, nsteps, max_scroll = [], [], 0, 0
    for uid in units:
        pg.evaluate("window.__curUid=%s; window.__EL_TEST__.openConcept(%s,{grade:%d,subject:'math'})" % (json.dumps(uid), json.dumps(uid), grade))
        pg.wait_for_timeout(140)
        n = counts[uid]
        if pg.evaluate("window.__t = [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id); window.__t") != ['screen-concept']:
            bad.append((uid, 'no-open')); continue
        for i in range(n):
            pg.evaluate("window.__curIdx=%d" % i)
            pg.wait_for_timeout(70)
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
            ov = pg.evaluate("(info)=>window.__v.overlaps(info)", q)
            if ov: bad.append((uid, i, 'overlap-q', ov[:2]))
            if q['anims'] <= 0: bad.append((uid, i, 'no-anim-pre'))
            if q['solved']: bad.append((uid, i, 'solved-too-early'))
            wr = pg.evaluate("window.__v.clickWrong()")
            if wr.get('solved') or 'wrong' not in wr.get('wrongCls', '') or not wr.get('fb') or 'bad' not in wr.get('fbCls', '') or wr.get('fbHidden'):
                inter_bad.append((uid, i, 'wrong', wr))
            rt = pg.evaluate("window.__v.clickRight()")
            a = pg.evaluate("window.__v.inspect()")
            ov2 = pg.evaluate("(info)=>window.__v.overlaps(info)", a)
            sc2 = a['scr']['sh'] - a['scr']['ch']
            max_scroll = max(max_scroll, sc2)
            if sc2 > 0: bad.append((uid, i, 'scroll-a', sc2))
            if ov2: bad.append((uid, i, 'overlap-a', ov2[:2]))
            if a['overflow']: bad.append((uid, i, 'overflow-a', a['overflow'][:2]))
            if a['anims'] <= 0: bad.append((uid, i, 'no-anim-post'))
            if not rt.get('solved') or 'right' not in rt.get('rightCls', '') or 'ok' not in rt.get('fbCls', '') or not rt.get('fb'):
                inter_bad.append((uid, i, 'right', rt))
            if rt.get('okCount', 0) > 0 and rt.get('visOk', 0) < 1: inter_bad.append((uid, i, 'ok-hidden', rt.get('okCount'), rt.get('visOk')))
            if rt.get('ignoreAfter') is False: inter_bad.append((uid, i, 'not-ignore-after'))
            if capture and reps and (uid, i) in reps:
                pg.wait_for_timeout(80)
                pg.screenshot(path=str(SHOTS / (reps[(uid, i)] + '.png')))
            if i < n - 1:
                pg.evaluate("document.getElementById('conceptNext').click()")
                pg.wait_for_timeout(45)
            else:
                if not a['nextDis'] or '문제 풀러 가기' not in a['quizBtn']: bad.append((uid, i, 'last-btn', a['nextDis'], a['quizBtn']))
        pg.evaluate("document.getElementById('conceptReplay').click()")
        pg.wait_for_timeout(70)
        rp = pg.evaluate("window.__v.inspect()")
        if rp['solved'] or 'wrong' in ' '.join(o['cls'] for o in rp['opts']) or rp['fb']:
            inter_bad.append((uid, 'replay-reset'))
        pg.evaluate("document.getElementById('conceptBack').click()")
        pg.wait_for_timeout(55)
    return bad, inter_bad, nsteps, max_scroll


def run():
    with sync_playwright() as pw:
        browser = None; ctx = None; pg = None
        for attempt in range(8):
            try:
                browser = pw.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--single-process', '--no-zygote'])
                ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
                pg = new_page(ctx)
                pg.goto(BASE + 'elementary/?eldebug=1', wait_until='domcontentloaded', timeout=40000)
                pg.wait_for_timeout(700)
                break
            except Exception as ex:
                print('launch retry', attempt, str(ex)[:80], flush=True)
                try: browser.close()
                except Exception: pass
                ctx = None; pg = None
                time.sleep(3)
        if pg is None:
            raise SystemExit('browser launch failed')
        pg.evaluate(JS)
        if pg.is_visible('#tsStart'):
            pg.click('#tsStart'); pg.wait_for_timeout(300)
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.state.sound='off'; window.__EL_TEST__.chooseGrade(1)")
        pg.wait_for_timeout(150)

        # ============ A. 데이터 ============
        data = pg.evaluate("""(() => {
          const T = window.__EL_TEST__, MC = T.MATH_CONCEPTS;
          const keys = Object.keys(MC);
          const g1 = ['m1g-1','m1g-2','m1g-3','m1g-4','m1g-5','m1g-6','m1g-7','m1g-8','m1g-9','m1g-10','m1g-11'];
          const g4 = ['m4-1','m4-2','m4-3','m4-4','m4-5','m4-6','m4-7','m4-8','m4-9','m4-10','m4-11','m4-12'];
          const g3 = ['m3-1','m3-2','m3-3','m3-4','m3-5','m3-6','m3-7','m3-8','m3-9','m3-10','m3-11','m3-12'];
          const g2 = ['m1-1','m1-2','m1-3','m1-4','m1-5','m1-6','m2-1','m2-2','m2-3','m2-4','m2-5','m2-6'];
          const out = { total: keys.length, g1: {}, g4: {}, g3: {}, g2: {}, otherUnits: 0, otherSteps: 0, bad: [], g2bad: [], g3bad: [], otherBad: [] };
          function vUnit(k, u, bag) {
            bag[k] = { n: u.steps.length, v13: !!u.v13, name: u.name };
            if (!u.v13) out.bad.push(k + ':no-v13');
            if (u.steps.length < 8 || u.steps.length > 10) out.bad.push(k + ':steps' + u.steps.length);
            u.steps.forEach((s, i) => {
              const tag = k + '[' + i + ']';
              if (!s.t || s.t.length < 4) out.bad.push(tag + ':t');
              if (!s.hero || s.hero.length < 6 || s.hero.length > 60) out.bad.push(tag + ':hero' + (s.hero ? s.hero.length : 0));
              if (!Array.isArray(s.lines) || s.lines.length !== 3) out.bad.push(tag + ':lines');
              else s.lines.forEach(l => { if (!l[0] || l[0].length > 34) out.bad.push(tag + ':line' + (l[0] ? l[0].length : 0)); if (l[1] && l[1].length > 34) out.bad.push(tag + ':sub' + l[1].length); });
              if (!s.ask || !s.ask.q || s.ask.q.length > 60) out.bad.push(tag + ':q' + (s.ask && s.ask.q ? s.ask.q.length : 0));
              const oks = s.ask ? s.ask.opts.filter(o => o.ok).length : 0;
              if (!s.ask || s.ask.opts.length < 2 || s.ask.opts.length > 3 || oks !== 1) out.bad.push(tag + ':opts' + (s.ask ? s.ask.opts.length + '/' + oks : ''));
              if (s.ask) s.ask.opts.forEach(o => { if (!o.ok && !o.why) out.bad.push(tag + ':why'); if (!o.t || o.t.length > 26) out.bad.push(tag + ':optt' + (o.t ? o.t.length : 0)); });
              if (!s.ask.ok || s.ask.ok.length > 48) out.bad.push(tag + ':okfb' + (s.ask.ok ? s.ask.ok.length : 0));
              if (!s.tip || s.tip.length < 8 || s.tip.length > 60) out.bad.push(tag + ':tip' + (s.tip ? s.tip.length : 0));
              if (!s.v || s.v.indexOf('<svg') < 0 || s.v.indexOf('g2v') < 0) out.bad.push(tag + ':v');
              if (s.v && !/(a-pop|a-fade|a-draw|a-move|a-grow|ok-[a-z]+|g2-auto|g2-bar|g2-roll)/.test(s.v)) out.bad.push(tag + ':no-motion');
              if (!s.v || !/(g1v|g4v)/.test(s.v)) out.bad.push(tag + ':marker');
            });
          }
          g1.forEach(k => { const u = MC[k]; if (!u) { out.bad.push(k + ':missing'); return; } vUnit(k, u, out.g1); });
          g4.forEach(k => { const u = MC[k]; if (!u) { out.bad.push(k + ':missing'); return; } vUnit(k, u, out.g4); });
          g3.forEach(k => { const u = MC[k]; if (!u) { out.g3bad.push(k + ':missing'); return; } out.g3[k] = { n: u.steps.length, v12: !!u.v12 }; if (!u.v12) out.g3bad.push(k + ':no-v12'); });
          g2.forEach(k => { const u = MC[k]; if (!u) { out.g2bad.push(k + ':missing'); return; } out.g2[k] = { n: u.steps.length, v11: !!u.v11 }; if (!u.v11 || u.steps.length < 6) out.g2bad.push(k + ':' + u.steps.length); });
          keys.forEach(k => {
            if (g1.indexOf(k) >= 0 || g4.indexOf(k) >= 0 || g3.indexOf(k) >= 0 || g2.indexOf(k) >= 0) return;
            out.otherUnits++;
            const u = MC[k]; out.otherSteps += u.steps.length;
            if (u.steps.length < 4 || u.steps.length > 5) out.otherBad.push(k + ':steps' + u.steps.length);
            u.steps.forEach((s, i) => {
              if (!s.s || s.s.length < 60 || !s.ex || s.ex.length < 15 || !s.tip || s.tip.length < 20) out.otherBad.push(k + '[' + i + ']:fmt');
              if (s.hero) out.otherBad.push(k + '[' + i + ']:v13-leak');
            });
          });
          return out;
        })()""")
        g1_counts = {k: v['n'] for k, v in data['g1'].items()}
        g4_counts = {k: v['n'] for k, v in data['g4'].items()}
        g2_counts = {k: v['n'] for k, v in data['g2'].items()}
        g3_counts = {k: v['n'] for k, v in data['g3'].items()}
        tot1, tot4 = sum(g1_counts.values()), sum(g4_counts.values())
        chk('A1 수학 개념 71단원 유지 · 초1 11단원(v13) + 초4 12단원(v13) 적용 · 매 단계 hero/①②③/참여형/팁/전용 SVG 모션',
            data['total'] == 71 and len(data['g1']) == 11 and len(data['g4']) == 12 and not data['bad'], [data['total'], data['bad'][:6]])
        chk('A2 초1 11단원 = %d단계 · 초4 12단원 = %d단계 (단원당 8~10단계)' % (tot1, tot4),
            tot1 == 91 and tot4 == 109 and all(8 <= v['n'] <= 10 for v in data['g1'].values()) and all(8 <= v['n'] <= 10 for v in data['g4'].values()),
            [(k, v['n']) for k, v in data['g1'].items()] + [(k, v['n']) for k, v in data['g4'].items()])
        chk('A3 초2 v11 12단원 94단계 유지', sum(g2_counts.values()) == 94 and not data['g2bad'], data['g2bad'][:5])
        chk('A4 초3 v12 12단원 109단계 유지', sum(g3_counts.values()) == 109 and not data['g3bad'], data['g3bad'][:5])
        chk('A5 나머지 5·6학년 24단원 %d단계 v10 형식 그대로 (s/ex/tip)' % data['otherSteps'],
            data['otherUnits'] == 24 and data['otherSteps'] == 111 and not data['otherBad'], [data['otherUnits'], data['otherSteps'], data['otherBad'][:5]])

        # ============ B/C. 초1 전 단계 ============
        reps1 = {
            ('m1g-1', 0): 'v13-m1g-1-count', ('m1g-2', 1): 'v13-m1g-2-box', ('m1g-3', 0): 'v13-m1g-3-add', ('m1g-4', 1): 'v13-m1g-4-weight',
            ('m1g-5', 0): 'v13-m1g-5-bundle', ('m1g-6', 2): 'v13-m1g-6-99to100', ('m1g-7', 2): 'v13-m1g-7-addcol', ('m1g-8', 6): 'v13-m1g-8-clock30',
            ('m1g-9', 2): 'v13-m1g-9-maketen', ('m1g-10', 0): 'v13-m1g-10-pattern', ('m1g-11', 0): 'v13-m1g-11-carryten'
        }
        pg.evaluate("window.__EL_TEST__.chooseGrade(1)"); pg.wait_for_timeout(80)
        bad1, inter1, n1, ms1 = walk_interactive(pg, G1, g1_counts, 1, 'g1', reps1, capture=True)
        chk('B1 초1 11단원 %d단계 렌더 · SVG 넘침 0 · 글자 겹침 0 · 애니메이션 > 0' % tot1, n1 == tot1 and not bad1, bad1[:6])
        chk('B2 초1 390×844 한 화면(세로 스크롤 0, 정답 후 포함) · 하단 버튼 화면 안', ms1 <= 0, ms1)
        chk('C1 초1 참여형: 오답→wrong·bad, 정답→solved·정답 피드백, 다시 보기 초기화', not inter1, inter1[:5])

        # ============ B/C. 초4 전 단계 ============
        reps4 = {
            ('m4-1', 1): 'v13-m4-1-place', ('m4-1', 3): 'v13-m4-1-read', ('m4-2', 1): 'v13-m4-2-protractor', ('m4-2', 5): 'v13-m4-2-trimissing',
            ('m4-3', 1): 'v13-m4-3-mul3x2', ('m4-3', 5): 'v13-m4-3-divsteps', ('m4-4', 0): 'v13-m4-4-slide', ('m4-4', 2): 'v13-m4-4-flip',
            ('m4-5', 0): 'v13-m4-5-bar', ('m4-6', 4): 'v13-m4-6-calcrue', ('m4-7', 0): 'v13-m4-7-fracadd', ('m4-7', 7): 'v13-m4-7-mixedcarry',
            ('m4-8', 5): 'v13-m4-8-trimissing', ('m4-9', 4): 'v13-m4-9-decadd', ('m4-9', 7): 'v13-m4-9-decborrow', ('m4-10', 5): 'v13-m4-10-rhombus',
            ('m4-11', 3): 'v13-m4-11-line', ('m4-12', 6): 'v13-m4-12-polyangle'
        }
        pg.evaluate("window.__EL_TEST__.chooseGrade(4)"); pg.wait_for_timeout(80)
        bad4, inter4, n4, ms4 = walk_interactive(pg, G4, g4_counts, 4, 'g4', reps4, capture=True)
        chk('B3 초4 12단원 %d단계 렌더 · SVG 넘침 0 · 글자 겹침 0 · 애니메이션 > 0' % tot4, n4 == tot4 and not bad4, bad4[:6])
        chk('B4 초4 390×844 한 화면(세로 스크롤 0, 정답 후 포함) · 하단 버튼 화면 안', ms4 <= 0, ms4)
        chk('C2 초4 참여형: 오답→wrong·bad, 정답→solved·정답 피드백, 다시 보기 초기화', not inter4, inter4[:5])

        # ============ D. 초2·초3 회귀 ============
        pg.evaluate("window.__EL_TEST__.chooseGrade(2)"); pg.wait_for_timeout(80)
        bad2, inter2, n2, ms2 = walk_interactive(pg, G2, g2_counts, 2, 'g2')
        chk('D1 초2 v11 12단원 94단계 회귀 (렌더·넘침·겹침·스크롤·참여형)', n2 == 94 and not bad2 and not inter2 and ms2 <= 0, [n2, bad2[:3], inter2[:2], ms2])
        pg.evaluate("window.__EL_TEST__.chooseGrade(3)"); pg.wait_for_timeout(80)
        bad3, inter3, n3, ms3 = walk_interactive(pg, G3, g3_counts, 3, 'g3')
        chk('D2 초3 v12 12단원 109단계 회귀 (렌더·넘침·겹침·스크롤·참여형)', n3 == 109 and not bad3 and not inter3 and ms3 <= 0, [n3, bad3[:3], inter3[:2], ms3])

        # ============ E. 5·6학년 v10 회귀 ============
        other_ids = pg.evaluate("(() => Object.keys(window.__EL_TEST__.MATH_CONCEPTS).filter(k => !/^m[1234]-/.test(k) && !/^m1g-/.test(k)))()")
        reg_bad, reg_steps = [], 0
        for uid in other_ids:
            g = int(uid[1])
            pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(%d); window.__EL_TEST__.openConcept(%s,{grade:%d,subject:'math'})" % (g, json.dumps(uid), g))
            pg.wait_for_timeout(65)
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
                    pg.wait_for_timeout(30)
            pg.evaluate("document.getElementById('conceptBack').click()")
            pg.wait_for_timeout(25)
        chk('E1 5·6학년 24단원 %d단계 기존 v10 개념 화면 회귀 (설명·예시·팁 상자 그대로)' % reg_steps, reg_steps == 111 and not reg_bad, [reg_steps, reg_bad[:4]])

        # ============ F. UX 흐름 (단원 카드 → 개념 → 문제 → 개념) ============
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1); window.__EL_TEST__.showSubject('math')")
        pg.wait_for_timeout(200)
        subj = pg.evaluate("""(() => ({
            cards: document.querySelectorAll('#unitList [data-unit]').length,
            direct: document.querySelectorAll('#unitList [data-quiz-direct]').length,
            firstDirect: (document.querySelector('#unitList [data-quiz-direct]')||{}).textContent || '',
            directId: (document.querySelector('#unitList [data-quiz-direct]')||{getAttribute:()=>null}).getAttribute('data-quiz-direct'),
            cellHasCard: !!document.querySelector('.unit-cell [data-unit="m1g-1"]'),
            miniConcept: document.querySelectorAll('#unitList .concept-mini[data-concept]').length
        }))()""")
        chk('F1 초1 수학 단원 목록: 11개 단원 카드 + 보조 ✏️ 바로 문제 풀기 버튼(개념 버튼 자리 교체)',
            subj['cards'] == 11 and subj['direct'] == 11 and '바로 문제 풀기' in subj['firstDirect'] and subj['cellHasCard'] and subj['miniConcept'] == 0, subj)
        pg.screenshot(path=str(SHOTS / 'v13-ux-subject-unitcard.png'))
        pg.click('.unit-cell [data-unit="m1g-1"]'); pg.wait_for_timeout(350)
        opened = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id),
            mode: document.getElementById('conceptMode').textContent, hero: document.getElementById('c11Hero').textContent,
            title: document.getElementById('conceptStepTitle').textContent, chip: document.getElementById('conceptStepChip').textContent }))()""")
        chk('F2 단원 카드 클릭 → 퀴즈가 아니라 개념 애니메이션 화면이 먼저 열림 (m1g-1)',
            opened['scr'] == ['screen-concept'] and '개념 애니메이션' in opened['mode'] and '9까지의 수' in opened['mode'] and opened['chip'] == '1 / 8' and len(opened['hero']) > 4, opened)
        # 마지막 단계 강조
        for _ in range(7):
            pg.evaluate("document.getElementById('conceptNext').click()"); pg.wait_for_timeout(40)
        last = pg.evaluate("""(() => ({ nextDis: document.getElementById('conceptNext').disabled, nextTxt: document.getElementById('conceptNext').textContent,
            quizTxt: document.getElementById('conceptQuiz').textContent, pulse: document.getElementById('conceptQuiz').classList.contains('pulse'),
            lastCls: document.getElementById('conceptQuiz').classList.contains('last') }))()""")
        chk('F3 개념 마지막 단계: 다음 단계 대신 완료 강조 + 🎉 문제 풀러 가기 버튼(눈에 띄게 pulse)',
            last['nextDis'] and '완료' in last['nextTxt'] and '문제 풀러 가기' in last['quizTxt'] and last['pulse'] and last['lastCls'], last)
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(SHOTS / 'v13-ux-concept-last.png'))
        pg.click('#conceptQuiz'); pg.wait_for_timeout(400)
        quiz = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id),
            mode: document.getElementById('quizMode').textContent, count: document.getElementById('quizCount').textContent,
            conceptBtnHidden: document.getElementById('quizConceptBtn').hidden, conceptBtnTxt: document.getElementById('quizConceptBtn').textContent,
            conceptBtnVis: (()=>{const r=document.getElementById('quizConceptBtn').getBoundingClientRect(); const cs=getComputedStyle(document.getElementById('quizConceptBtn')); return r.width>40 && r.height>=24 && cs.display!=='none' && parseFloat(cs.opacity)>0.5;})(),
            qText: document.getElementById('qText').textContent }))()""")
        chk('F4 문제 풀러 가기 → 해당 단원(m1g-1) 퀴즈 시작 + 상단 🎬 개념 보기 버튼 보임',
            quiz['scr'] == ['screen-quiz'] and '9까지의 수' in quiz['mode'] and quiz['count'] == '1 / 10' and not quiz['conceptBtnHidden'] and quiz['conceptBtnTxt'] == '🎬 개념 보기' and quiz['conceptBtnVis'] and len(quiz['qText']) > 3, quiz)
        pg.screenshot(path=str(SHOTS / 'v13-ux-quiz-conceptbtn.png'))
        q_before = quiz['qText']; cnt_before = quiz['count']
        pg.click('#quizConceptBtn'); pg.wait_for_timeout(350)
        backc = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id),
            quizTxt: document.getElementById('conceptQuiz').textContent, pulse: document.getElementById('conceptQuiz').classList.contains('pulse'),
            title: document.getElementById('conceptStepTitle').textContent }))()""")
        chk('F5 퀴즈 상단 🎬 개념 보기 → 개념 화면 열림 + 버튼이 ← 문제로 돌아가기로 바뀜',
            backc['scr'] == ['screen-concept'] and '문제로 돌아가기' in backc['quizTxt'] and backc['pulse'], backc)
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(SHOTS / 'v13-ux-concept-backtoquiz.png'))
        pg.click('#conceptQuiz'); pg.wait_for_timeout(300)
        ret = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id),
            qText: document.getElementById('qText').textContent, count: document.getElementById('quizCount').textContent }))()""")
        chk('F6 ← 문제로 돌아가기 → 같은 문제로 퀴즈 복귀 (처음부터 다시 시작하지 않음)',
            ret['scr'] == ['screen-quiz'] and ret['qText'] == q_before and ret['count'] == cnt_before, [ret, q_before, cnt_before])
        # 퀴즈에서 개념으로 갔다가 개념 뒤로가기(conceptBack) → 퀴즈 복귀
        pg.click('#quizConceptBtn'); pg.wait_for_timeout(300)
        pg.click('#conceptBack'); pg.wait_for_timeout(300)
        backq = pg.evaluate("[...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id).join(',')")
        chk('F7 퀴즈→개념→뒤로가기(conceptBack)도 퀴즈로 복귀', backq == 'screen-quiz', backq)
        # 개념에서 나와 단원 목록으로
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(300)
        st = pg.evaluate("[...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id).join(',')")
        if st != 'screen-subject' and st != 'screen-home':
            pg.evaluate("if (typeof goHome === 'function') goHome()")
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1); window.__EL_TEST__.showSubject('math')")
        pg.wait_for_timeout(200)
        # 보조 ✏️ 바로 문제 풀기 → 퀴즈 직행
        pg.click('#unitList [data-quiz-direct="m1g-2"]'); pg.wait_for_timeout(350)
        dq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id),
            mode: document.getElementById('quizMode').textContent, count: document.getElementById('quizCount').textContent }))()""")
        chk('F8 보조 ✏️ 바로 문제 풀기 버튼 → 개념 건너뛰고 해당 단원(m1g-2) 퀴즈 직행',
            dq['scr'] == ['screen-quiz'] and '여러 가지 모양' in dq['mode'] and dq['count'] == '1 / 10', dq)
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(250)
        pg.evaluate("if (!document.getElementById('screen-subject') || document.getElementById('screen-subject').hidden) { window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1); window.__EL_TEST__.showSubject('math'); }")
        pg.wait_for_timeout(150)
        # 개념 카드(비수학) 단원은 카드 클릭 시 개념 한눈에 먼저 / 개념이 없는 단원(현재 UI엔 없음)은 HC 카드를 잠시 뺐을 때 바로 퀴즈인지 검증
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1); window.__EL_TEST__.showSubject('kor')")
        pg.wait_for_timeout(250)
        pick = pg.evaluate("""(() => {
            const cells = [...document.querySelectorAll('#unitList .unit-cell')];
            for (const c of cells) {
              const u = c.querySelector('[data-unit]'), d = c.querySelector('[data-quiz-direct]');
              if (u && d && d.getAttribute('data-quiz-direct') === u.getAttribute('data-unit')) return { id: u.getAttribute('data-unit'), sub: 'kor', g: 1, directTxt: d.textContent };
            }
            return null;
        })()""")
        chk('F9 비수학 개념 카드 단원(초1 국어/%s) 목록: 단원 카드 + 보조 ✏️ 바로 문제 풀기 버튼' % (pick['id'] if pick else '?'), bool(pick) and '바로 문제 풀기' in pick['directTxt'], pick)
        pg.click('#unitList [data-unit="%s"]' % pick['id']); pg.wait_for_timeout(320)
        cq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id).join(','),
            mode: document.getElementById('conceptMode').textContent }))()""")
        chk('F10 개념 카드가 있는 비수학 단원(초1 국어/%s)도 카드 클릭 시 개념 한눈에 화면이 먼저 열림' % pick['id'],
            cq['scr'] == 'screen-concept' and '개념 한눈에' in cq['mode'], cq)
        # 개념 카드 화면에서 문제 풀러 가기 → 퀴즈 + 📖 개념 보기
        pg.click('#conceptQuiz'); pg.wait_for_timeout(380)
        ccq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id).join(','),
            btn: document.getElementById('quizConceptBtn').textContent, hidden: document.getElementById('quizConceptBtn').hidden }))()""")
        chk('F11 개념 한눈에 → 문제 풀러 가기 → 퀴즈, 상단 버튼은 📖 개념 보기',
            ccq['scr'] == 'screen-quiz' and ccq['btn'] == '📖 개념 보기' and not ccq['hidden'], ccq)
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(220)
        # 개념이 없는 단원 분기: HC 카드를 잠시 빼면 보조 버튼 없이 카드 클릭 시 바로 퀴즈로
        hckey = 'g1:' + pick['id']
        pg.evaluate("window.__savedCard = window.__EL_TEST__.HC[%s]; delete window.__EL_TEST__.HC[%s]; window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1); window.__EL_TEST__.showSubject('kor')" % (json.dumps(hckey), json.dumps(hckey)))
        pg.wait_for_timeout(220)
        after_nc = pg.evaluate("({card: !!document.querySelector('#unitList [data-unit=\"%s\"]'), direct: document.querySelectorAll('#unitList [data-quiz-direct=\"%s\"]').length, cell: !!document.querySelector('#unitList [data-unit=\"%s\"]').closest('.unit-cell')})" % (pick['id'], pick['id'], pick['id']))
        pg.click('#unitList [data-unit="%s"]' % pick['id']); pg.wait_for_timeout(320)
        nq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id).join(','),
            mode: document.getElementById('quizMode').textContent }))()""")
        chk('F12 개념이 없는 단원은 단원 카드 클릭 시 기존처럼 바로 퀴즈 (보조 버튼·개념 없음)',
            after_nc['card'] and after_nc['direct'] == 0 and not after_nc['cell'] and nq['scr'] == 'screen-quiz' and len(nq['mode']) > 1, [after_nc, nq])
        pg.evaluate("window.__EL_TEST__.HC[%s] = window.__savedCard" % json.dumps(hckey))
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(200)

        # ============ G. 공개 PWA · 리모컨 0 · SW · 오프라인 ============
        pg2 = None
        for attempt in range(6):
            try:
                pg2 = new_page(ctx)
                pg2.goto(BASE + 'elementary/', wait_until='domcontentloaded', timeout=40000)
                pg2.wait_for_timeout(700)
                break
            except Exception as ex:
                print('pwa page retry', attempt, str(ex)[:80], flush=True); pg2 = None; time.sleep(2)
        remote = pg2.evaluate("({btn: !!document.getElementById('hjTestBtn') || !!document.getElementById('hjTestPanel'), hook: typeof window.__EL_TEST__ !== 'undefined', panel: document.querySelectorAll('[id^=\\\\\\\"hjTest\\\\\\\"]').length})")
        chk('G1 공개 PWA 🧪 리모컨 0건', (not remote['btn']) and (not remote['hook']) and remote['panel'] == 0, remote)
        if pg2.is_visible('#tsStart'):
            pg2.click('#tsStart'); pg2.wait_for_timeout(350)
        scr2 = pg2.evaluate("[...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id)")
        if scr2 != ['screen-grade'] and pg2.is_visible('#gradeChip'):
            pg2.click('#gradeChip'); pg2.wait_for_timeout(350)
        if pg2.evaluate("[...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id)") == ['screen-grade']:
            pg2.click('[data-grade="4"]'); pg2.wait_for_timeout(350)
        pg2.click('[data-subject="math"]'); pg2.wait_for_timeout(350)
        pg2.click('#unitList [data-unit="m4-2"]'); pg2.wait_for_timeout(450)
        pub = pg2.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id),
            mode: document.getElementById('conceptMode').textContent, chip: document.getElementById('conceptStepChip').textContent,
            hero: document.getElementById('c11Hero').textContent, q: document.getElementById('c11Q').textContent,
            opts: document.querySelectorAll('#c11Opts .c11-opt').length, stageSvg: !!document.querySelector('#conceptStage svg.g4v') }))()""")
        chk('G2 공개 PWA: 초4 수학 단원 카드 클릭 → 개념 애니메이션 v13(m4-2)이 먼저 열림',
            pub['scr'] == ['screen-concept'] and '각도' in pub['mode'] and pub['chip'] == '1 / 9' and len(pub['hero']) > 4 and pub['opts'] == 3 and pub['stageSvg'], pub)
        pg2.screenshot(path=str(SHOTS / 'v13-live-route-g4.png'))
        pg2.evaluate("document.getElementById('conceptQuiz').click()"); pg2.wait_for_timeout(400)
        pq = pg2.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id).join(','),
            mode: document.getElementById('quizMode').textContent, btn: document.getElementById('quizConceptBtn').textContent,
            hidden: document.getElementById('quizConceptBtn').hidden }))()""")
        chk('G3 공개 PWA: 문제 풀러 가기 → m4-2 퀴즈 · 상단 🎬 개념 보기', pq['scr'] == 'screen-quiz' and '각도' in pq['mode'] and pq['btn'] == '🎬 개념 보기' and not pq['hidden'], pq)
        pg2.evaluate("document.getElementById('quizConceptBtn').click()"); pg2.wait_for_timeout(350)
        pb = pg2.evaluate("document.getElementById('conceptQuiz').textContent")
        chk('G4 공개 PWA: 퀴즈 → 🎬 개념 보기 → ← 문제로 돌아가기 표시', '문제로 돌아가기' in pb, pb)
        pg2.evaluate("navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready)")
        pg2.wait_for_timeout(2400)
        pg2.reload(wait_until='domcontentloaded')
        pg2.wait_for_timeout(900)
        ctrl = pg2.evaluate("!!navigator.serviceWorker.controller")
        keys = pg2.evaluate("async () => (await caches.keys()).join(',')")
        chk('G5 서비스워커 제어 · 캐시 elementary-v13', ctrl and 'elementary-v13' in str(keys), [ctrl, keys])
        cached = pg2.evaluate("caches.open('elementary-v13').then(c=>c.keys()).then(a=>a.map(r=>new URL(r.url).pathname))")
        chk('G6 캐시에 index·표지·글꼴', any(x.endswith('/elementary/index.html') for x in cached) and any(x.endswith('study-cover.webp') for x in cached) and any(x.endswith('pretendard-var.woff2') for x in cached), cached)
        ctx.set_offline(True)
        try:
            pg2.reload(wait_until='domcontentloaded', timeout=30000)
            pg2.wait_for_timeout(900)
            ok = pg2.is_visible('#titleScreen') and '초등 공부방' in pg2.inner_text('#titleScreen')
            chk('G7 오프라인에서 앱 열림', ok, '')
        except Exception as e:
            chk('G7 오프라인에서 앱 열림', False, str(e)[:200])
        ctx.set_offline(False)

        # ============ 콘솔 오류 ============
        errs = [e for e in console_errors if 'favicon' not in e]
        chk('H1 콘솔 오류 0건', len(errs) == 0, errs[:4])

        # ============ I. 미니앱 · 라이브 파일 ============
        mini = (WS / 'mini-apps' / 'grade2-study' / 'index.html').read_text(encoding='utf-8')
        live = (HS / 'elementary' / 'index.html').read_text(encoding='utf-8')
        sw = (HS / 'elementary' / 'sw.js').read_text(encoding='utf-8')
        chk('I1 피클 미니앱·PWA 파일 v13 포함 + sw elementary-v13',
            ('var G1A' in mini and 'var G4A' in mini and 'v13: true' in mini and 'var G1A' in live and 'var G4A' in live and 'v13: true' in live and 'elementary-v13' in sw and 'id="concept11"' in mini and 'id="concept11"' in live and 'data-quiz-direct' in mini and 'data-quiz-direct' in live),
            [len(mini), len(live)])
        keys_txt = ['function countRow', 'function carryTen', 'function borrowTen', 'function makeTenAdd', 'function clockShow', 'function solidInfo',
                    'function placeVal6', 'function angleMeasure', 'function mul3x2', 'function divSteps', 'function slideMove', 'function barChart',
                    'function fracOp', 'function mixedAdd', 'function colDec', 'function polyAngleSum', 'function tenTimes', 'function quadClassify']
        chk('I2 미니앱·PWA 모두 초1·초4 23단원(200단계) 레슨·애니메이션 포함', all(x in mini and x in live for x in keys_txt), [len(mini), len(live)])
        browser.close()

    passed = len([r for r in results if r['ok']])
    print(f'TOTAL {len(results)} PASS {passed} FAIL {len(results) - passed}')
    print('console_errors', len(console_errors), console_errors[:3])
    (HERE / 'verify13-results.json').write_text(json.dumps({'total': len(results), 'passed': passed, 'results': results, 'console_errors': console_errors}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('RESULT', 'PASS' if passed == len(results) else 'FAIL')
    return 0 if passed == len(results) else 1


if __name__ == '__main__':
    sys.exit(run())
