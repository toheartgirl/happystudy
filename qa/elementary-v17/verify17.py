#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v17 — 통합 전수 검증 (390×844)

  v17 = 초1~초3(g1~g3) + 초4~초6(g4~g6) 수학 개념 애니메이션 대폭 확충 병렬 작업 통합 (71단원 891단계).
  A. 데이터: 71단원 891단계 (초1 132 · 초2 145 · 초3 153 · 초4 156 · 초5 153 · 초6 152) · 단원별 11~14단계 · hero 스포일러 0 · 전 단계 원리·참여형 검사
  A4. v16 33단계(m3-7·m3-8·m4-3) 보존 확인 (원리·스포일러 0 마커)
             모든 단계 hero/lines 3/ask(정답 1개)/tip/전용 SVG(g1v~g6v)/모션/ok 마커/viewBox 340×190
  B. 전수 616단계: 렌더 · **실제 렌더 bbox 기준** viewBox 넘침 0 · **실제 렌더 bbox 기준** 글자 겹침 0
             · 모션(애니메이션) > 0 · 390×844 세로 스크롤 0(정답 전/후) · .ok 정답 전 숨김·정답 후 표시
  C. 참여형: 오답 → wrong·bad, 정답 → solved·정답 피드백, 다시 보기 초기화 (6개 학년)
  D. 12학기(1-1~6-2): 학기 선택 12카드 · 홈(학기 라벨·과목 카드·footNote) · 과목 화면 단원 필터링
             · 오늘의 10문제 데이터/UI (현재 학기 단원·지문만) · 학기 전환 토글·저장(el:v2:sem)
             · 국어 읽기 지문 학기 분배(6/7편)·읽기 바로 풀기 학기 지문만 · 딥링크 학기 자동 전환
  F. 단원 → 개념 → 문제 연결 UX (5-1 m5-1/m5-2, 5-2 개념 hero m5-7, 초1 1-1 국어 g1jamo)
  G. 공개 PWA: 🧪 리모컨 0 · 12학기 선택·과목 필터 · m5-2 개념 → 퀴즈 → 개념 복귀 · 학기 토글
             · SW elementary-v16 · 캐시 · 오프라인 열림
  H. 콘솔 오류 0
  I. 미니앱·PWA 파일 v17(초1~초6 확충 빌더·원리 시각화 빌더·학년 카드 위계·sw elementary-v17) 포함
  K. 사용자 지적 건(초2 네 자리 수 1000이 7개 → 7000): 7상자·정답 전 ?·정답 후 7000 공개 · 스크린샷 v17-g2-thousand7.png

  ※ v14의 overlaps 검사 버그 수정: getBBox(로컬 좌표) 비교 대신 getBoundingClientRect(실제 렌더 bbox,
     CSS transform 반영)을 viewBox 좌표로 환산해 python/JS에서 실제 교차를 계산한다.
     (clip-path로 잘려 보이는 요소·자식은 렌더 bbox가 잘리므로 넘침 계산에서 제외)
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys, time

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[1]
HS = WS / 'work' / 'happystudy'
QA = HS / 'qa' / 'elementary-v17'
SHOTS = QA / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8961

G1 = ['m1g-%d' % i for i in range(1, 12)]
G2 = ['m1-1', 'm1-2', 'm1-3', 'm1-4', 'm1-5', 'm1-6', 'm2-1', 'm2-2', 'm2-3', 'm2-4', 'm2-5', 'm2-6']
G3 = ['m3-%d' % i for i in range(1, 13)]
G4 = ['m4-%d' % i for i in range(1, 13)]
G5 = ['m5-%d' % i for i in range(1, 13)]
G6 = ['m6-%d' % i for i in range(1, 13)]
GRADE_UNITS = {1: G1, 2: G2, 3: G3, 4: G4, 5: G5, 6: G6}
GRADE_LABEL = {1: '초1', 2: '초2', 3: '초3', 4: '초4', 5: '초5', 6: '초6'}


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
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:1500]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)


JS = r"""
window.__v = {
  finishAll() {
    document.getAnimations().forEach(a => {
      try {
        const tm = a.effect ? a.effect.getComputedTiming() : null;
        if (!tm) return;
        if (tm.endTime !== Infinity && tm.endTime !== undefined) a.finish();
        else { const dur = (typeof tm.duration === 'number') ? tm.duration : 1000; a.currentTime = (tm.delay || 0) + dur * 0.5; }
      } catch (e) {}
    });
  },
  effOpacity(el, stop) {
    let op = 1, e = el;
    while (e && e !== stop) { op *= parseFloat(getComputedStyle(e).opacity || '1'); e = e.parentElement; }
    return op;
  },
  /* 실제 렌더 bbox 기반 글자 겹침: viewBox 단위로 환산한 getBoundingClientRect 교차를 계산 */
  overlaps(ts, T) {
    const res = [];
    for (let a = 0; a < ts.length; a++) for (let b = a + 1; b < ts.length; b++) {
      const A = ts[a], B = ts[b];
      if (A.op < 0.05 || B.op < 0.05) continue;
      if (A.w <= 0.1 || A.h <= 0.1 || B.w <= 0.1 || B.h <= 0.1) continue;
      const ix = Math.min(A.x + A.w, B.x + B.w) - Math.max(A.x, B.x);
      const iy = Math.min(A.y + A.h, B.y + B.h) - Math.max(A.y, B.y);
      if (ix > T && iy > T) res.push([A.t, B.t, +ix.toFixed(1), +iy.toFixed(1)]);
    }
    return res;
  },
  inspect() {
    this.finishAll();
    const stage = document.getElementById('conceptStage');
    const svg = stage.querySelector('svg');
    if (!svg) return { err: 'no-svg' };
    const vb = svg.viewBox.baseVal;
    const sr = svg.getBoundingClientRect();
    const scale = sr.width / vb.width;
    const R = el => { const r = el.getBoundingClientRect(); return { x: (r.left - sr.left) / scale, y: (r.top - sr.top) / scale, w: r.width / scale, h: r.height / scale }; };
    const out = { texts: [], overflow: [], anims: 0, okPre: 0, okCount: 0 };
    svg.querySelectorAll('text').forEach(t => {
      const r = R(t), op = this.effOpacity(t, svg);
      const rec = { t: t.textContent.slice(0, 24), x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.w.toFixed(1), h: +r.h.toFixed(1), op: +op.toFixed(2) };
      out.texts.push(rec);
      if (op > 0.05 && !t.closest('[clip-path]')) {
        const ex = Math.max(-r.x, r.x + r.w - vb.width), ey = Math.max(-r.y, r.y + r.h - vb.height);
        if (ex > 0.5 || ey > 0.5) out.overflow.push({ tag: 'text', t: rec.t, ex: +ex.toFixed(1), ey: +ey.toFixed(1) });
      }
    });
    svg.querySelectorAll('rect,circle,polygon,path,line,ellipse,image,use').forEach(el => {
      if (el.closest('defs,clipPath,mask,symbol,pattern,marker,[clip-path]')) return;
      if (this.effOpacity(el, svg) < 0.05) return;
      const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return;
      const r = R(el); if (Math.abs(r.w) < 0.05 && Math.abs(r.h) < 0.05) return;
      const ex = Math.max(-r.x, r.x + r.w - vb.width), ey = Math.max(-r.y, r.y + r.h - vb.height);
      if (ex > 0.5 || ey > 0.5) out.overflow.push({ tag: el.tagName, cls: (el.getAttribute('class') || '').slice(0, 24), ex: +ex.toFixed(1), ey: +ey.toFixed(1) });
    });
    out.anims = document.getAnimations().length;
    const scr = document.getElementById('screen-concept');
    out.scr = { ch: scr.clientHeight, sh: scr.scrollHeight };
    out.docW = document.documentElement.scrollWidth; out.innerW = window.innerWidth;
    out.solved = stage.classList.contains('solved');
    out.stageCls = stage.className;
    out.ov = this.overlaps(out.texts, 1.5);
    out.okCount = stage.querySelectorAll('.ok').length;
    stage.querySelectorAll('.ok').forEach(e => { if (this.effOpacity(e, stage) > 0.05) out.okPre++; });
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
  clickWrong() {
    const opts = [...document.querySelectorAll('#c11Opts .c11-opt')];
    const T = window.__EL_TEST__;
    const step = T.MATH_CONCEPTS[window.__curUid].steps[window.__curIdx];
    const wi = step.ask.opts.findIndex(o => !o.ok);
    if (wi < 0) return { err: 'no-wrong' };
    opts[wi].click();
    const stage = document.getElementById('conceptStage'); const fb = document.getElementById('c11Fb');
    return { wrongCls: opts[wi].className, solved: stage.classList.contains('solved'), fb: fb.textContent, fbCls: fb.className, fbHidden: fb.hidden };
  },
  clickRight() {
    const opts = [...document.querySelectorAll('#c11Opts .c11-opt')];
    const T = window.__EL_TEST__;
    const step = T.MATH_CONCEPTS[window.__curUid].steps[window.__curIdx];
    const oi = step.ask.opts.findIndex(o => o.ok);
    opts[oi].click();
    const stage = document.getElementById('conceptStage'); const fb = document.getElementById('c11Fb');
    this.finishAll();
    const okEls = [...stage.querySelectorAll('.ok')];
    const visOk = okEls.filter(e => this.effOpacity(e, stage) > 0.5 && e.getBoundingClientRect().width > 0).length;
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


def walk_interactive(pg, units, counts, grade, reps=None, capture=False):
    """전 단계 렌더 + 오답/정답 + 다시보기 + 실제 bbox 넘침/겹침/스크롤. returns (bad, inter_bad, nsteps, maxscroll)"""
    bad, inter_bad, nsteps, max_scroll = [], [], 0, 0
    for uid in units:
        pg.evaluate("window.__curUid=%s; window.__EL_TEST__.openConcept(%s,{grade:%d,subject:'math'})" % (json.dumps(uid), json.dumps(uid), grade))
        pg.wait_for_timeout(45)
        n = counts[uid]
        if pg.evaluate("window.__t = [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id); window.__t") != ['screen-concept']:
            bad.append((uid, 'no-open')); continue
        pg.evaluate("window.__curIdx=0")
        for i in range(n):
            q = pg.evaluate("window.__v.inspect()")
            nsteps += 1
            if q.get('err'):
                bad.append((uid, i, q['err'])); continue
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
            ov = q.get('ov') or []
            if ov: bad.append((uid, i, 'overlap-q', ov[:2]))
            if q['anims'] <= 0: bad.append((uid, i, 'no-anim-pre', q['anims']))
            if q['solved']: bad.append((uid, i, 'solved-too-early'))
            if q['okCount'] == 0: bad.append((uid, i, 'no-ok-el'))
            if q['okPre'] > 0: bad.append((uid, i, 'ok-visible-pre', q['okPre']))
            wr = pg.evaluate("window.__v.clickWrong()")
            if wr.get('solved') or 'wrong' not in wr.get('wrongCls', '') or not wr.get('fb') or 'bad' not in wr.get('fbCls', '') or wr.get('fbHidden'):
                inter_bad.append((uid, i, 'wrong', wr))
            rt = pg.evaluate("window.__v.clickRight()")
            a = pg.evaluate("window.__v.inspect()")
            ov2 = a.get('ov') or []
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
                pg.wait_for_timeout(40)
                pg.screenshot(path=str(SHOTS / (reps[(uid, i)] + '.png')))
            if i < n - 1:
                pg.evaluate("window.__curIdx=%d" % (i + 1))
                pg.evaluate("document.getElementById('conceptNext').click()")
                pg.wait_for_timeout(12)
            else:
                if not a['nextDis'] or '문제 풀러 가기' not in a['quizBtn']: bad.append((uid, i, 'last-btn', a['nextDis'], a['quizBtn']))
        # 다시 보기 → 마지막 단계 초기화 확인
        pg.evaluate("document.getElementById('conceptReplay').click()")
        pg.wait_for_timeout(30)
        rp = pg.evaluate("""(() => ({ solved: document.getElementById('conceptStage').classList.contains('solved'),
            wrong: document.querySelectorAll('#c11Opts .wrong').length, fbShown: !document.getElementById('c11Fb').hidden,
            okVis: [...document.querySelectorAll('#conceptStage .ok')].filter(e => window.__v.effOpacity(e, document.getElementById('conceptStage')) > 0.05).length }))()""")
        if rp['solved'] or rp['wrong'] or rp['fbShown'] or rp['okVis']: inter_bad.append((uid, 'replay-reset', rp))
        pg.evaluate("document.getElementById('conceptBack').click()")
        pg.wait_for_timeout(15)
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
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.state.sound='off'; window.__EL_TEST__.chooseGrade(1,1)")
        pg.wait_for_timeout(150)

        # ============ A. 데이터 ============
        data = pg.evaluate("""(() => {
          const T = window.__EL_TEST__, MC = T.MATH_CONCEPTS;
          const keys = Object.keys(MC);
          const gmap = k => k.startsWith('m1g-') ? 1 : (k.startsWith('m1-') || k.startsWith('m2-')) ? 2 : k.startsWith('m3-') ? 3 : k.startsWith('m4-') ? 4 : k.startsWith('m5-') ? 5 : 6;
          const out = { total: keys.length, perGrade: {}, unitsPerGrade: {}, kf: {}, bad: [] };
          const motionRe = /(a-(pop|fade|draw|move|grow|drop|rise|slide|spin|bounce|pulse)|ok-[a-z]+|x-[a-z]+|o-[a-z]+|g\\d_[a-z]+|animation:)/;
          keys.forEach(k => {
            const g = gmap(k), u = MC[k];
            out.perGrade[g] = (out.perGrade[g] || 0) + u.steps.length;
            out.unitsPerGrade[g] = (out.unitsPerGrade[g] || 0) + 1;
            if (!u.steps || !u.steps.length) { out.bad.push(k + ':nosteps'); return; }
            u.steps.forEach((s, i) => {
              const tag = k + '[' + i + ']';
              if (!s.t || s.t.length < 4) out.bad.push(tag + ':t');
              if (!s.hero || s.hero.length < 6 || s.hero.length > 60) out.bad.push(tag + ':hero');
              if (!Array.isArray(s.lines) || s.lines.length !== 3) out.bad.push(tag + ':lines');
              else s.lines.forEach(l => { if (!l[0] || l[0].length > 40) out.bad.push(tag + ':line'); if (l[1] && l[1].length > 40) out.bad.push(tag + ':sub'); });
              if (!s.ask || !s.ask.q || s.ask.q.length > 60) out.bad.push(tag + ':q');
              const oks = s.ask ? s.ask.opts.filter(o => o.ok).length : 0;
              if (!s.ask || s.ask.opts.length < 2 || s.ask.opts.length > 3 || oks !== 1) out.bad.push(tag + ':opts');
              if (s.ask) s.ask.opts.forEach(o => { if (!o.ok && !o.why) out.bad.push(tag + ':why'); if (!o.t || o.t.length > 26) out.bad.push(tag + ':optt'); });
              if (!s.ask.ok || s.ask.ok.length > 48) out.bad.push(tag + ':okfb');
              if (!s.tip || s.tip.length < 8 || s.tip.length > 60) out.bad.push(tag + ':tip');
              if (!s.v || s.v.indexOf('<svg') < 0 || s.v.indexOf('g' + g + 'v') < 0) out.bad.push(tag + ':vmarker');
              if (s.v && !motionRe.test(s.v)) out.bad.push(tag + ':nomotion');
              if (s.v && (s.v.indexOf('NaN') >= 0 || s.v.indexOf('undefined') >= 0)) out.bad.push(tag + ':NaN');
              if (s.v && s.v.indexOf('viewBox="0 0 340 190"') < 0) out.bad.push(tag + ':viewBox');
              if (s.v && !/class="[^"]*\\bok\\b/.test(s.v)) out.bad.push(tag + ':nook');
              if (s.v && /@keyframes g\\d_/.test(s.v)) out.kf[g] = (out.kf[g] || 0) + 1; else out.bad.push(tag + ':nokf');
            });
          });
          return out;
        })()""")
        pg_counts = {g: data['perGrade'].get(str(g), 0) for g in range(1, 7)}
        total_steps = sum(pg_counts.values())
        expected = {1: 132, 2: 145, 3: 153, 4: 156, 5: 153, 6: 152}
        chk('A1 수학 개념 71단원 유지 · 모든 단계 hero/①②③/참여형(정답 1개)/팁/전용 SVG(g1v~g6v)/모션/ok/viewBox',
            data['total'] == 71 and not data['bad'], [data['total'], data['bad'][:8]])
        chk('A2 초1~초6 891단계 구성: 초1 132 · 초2 145 · 초3 153 · 초4 156 · 초5 153 · 초6 152 (단원 11·12·12·12·12·12)',
            pg_counts == expected and total_steps == 891 and {g: data['unitsPerGrade'].get(str(g), 0) for g in range(1, 7)} == {1: 11, 2: 12, 3: 12, 4: 12, 5: 12, 6: 12},
            [pg_counts, total_steps, data['unitsPerGrade']])
        chk('A3 실물 고퀄리티 업그레이드: 891단계 전부 학년별 SVG 키프레임(g1_~g6_) 보유',
            all(data['kf'].get(str(g), 0) == expected[g] for g in range(1, 7)), data['kf'])

        # A4. v16 33단계(초3·초4 곱셈·나눗셈 기초 원리) + 학년 카드 위계
        v16 = pg.evaluate("""(() => {
          const MC = window.__EL_TEST__.MATH_CONCEPTS;
          const targets = { 'm3-7': 11, 'm3-8': 11, 'm4-3': 11 };
          const titles = {
            'm3-7': ['곱셈의 뜻', '213 × 3', '324 × 3', '478 × 6', '30 × 20', '40 × 50', '23 × 14', '24 × 12 — 두 줄', '45 × 23 — 둘째', '45 × 23 — 세로셈', '12 × 24'],
            'm3-8': ['48 ÷ 4 — 접시', '52 ÷ 4 — 남은', '13 ÷ 4', '17 ÷ 5', '검산식', '48 ÷ 4 — 세로셈', '52 ÷ 4 — 세로셈', '47 ÷ 5 — 세로셈', '369 ÷ 3', '425 ÷ 5', '437 ÷ 3'],
            'm4-3': ['213 × 20', '213 × 12 — 넓이', '213 × 12 — 두 줄', '324 × 23', '312 × 21', '624 ÷ 26 — 몇십', '624 ÷ 26 — 세로셈', '735 ÷ 34', '검산', '24개씩 12상자', '정리']
          };
          const out = { counts: {}, bad: [], spoils: [], steps: 0, okOpts: 0 };
          Object.keys(targets).forEach(k => {
            const st = MC[k].steps; out.counts[k] = st.length;
            if (st.length !== targets[k]) out.bad.push(k + ':count:' + st.length);
            st.forEach((s, i) => {
              out.steps++;
              if (titles[k][i] && s.t.indexOf(titles[k][i]) < 0) out.bad.push(k + '[' + i + ']:title:' + s.t);
              if (s.v.indexOf('viewBox="0 0 340 190"') < 0) out.bad.push(k + '[' + i + ']:vb');
              const hero = s.hero.replace(/<[^>]+>/g, '').replace(/ /g, '');
              const okOpt = s.ask.opts.filter(o => o.ok)[0];
              out.okOpts++;
              const ot = okOpt.t.replace(/ /g, '');
              if (ot.length >= 2 && hero.indexOf(ot) >= 0) out.spoils.push(k + '[' + i + ']:hero=' + hero + ' / ok=' + ot);
              // 정답 선택지 수 2~3, 정답 1개, 모든 단계 참여형
              if (s.ask.opts.length < 2 || s.ask.opts.length > 3 || s.ask.opts.filter(o => o.ok).length !== 1) out.bad.push(k + '[' + i + ']:opts');
            });
          });
          return out;
        })()""")
        chk('A4 (v16 보존) 33단계(초3 m3-7 11 · m3-8 11 · 초4 m4-3 11): 단계 순서(묶음→자릿값→받아올림→넓이→두 줄 띠→세로셈) · hero 정답 스포일러 0',
            v16['counts'] == {'m3-7': 11, 'm3-8': 11, 'm4-3': 11} and v16['steps'] == 33 and not v16['bad'] and not v16['spoils'],
            [v16['counts'], v16['bad'][:6], v16['spoils'][:4]])
        v16m = pg.evaluate("""(() => {
          const MC = window.__EL_TEST__.MATH_CONCEPTS;
          const need = {
            'm3-7:0': ['4개씩 3묶음', '4 × 3 = 12'], 'm3-7:1': ['100', '200×3=600'], 'm3-7:2': ['10막대 1개', '올림 1'],
            'm3-7:3': ['받아올림이 두 번', '478 × 6 = 2868'], 'm3-7:4': ['10 × 10 = 100', '6판 = 600'], 'm3-7:5': ['4 × 5 = 20판', '2000'],
            'm3-7:6': ['20×10', '23 × 14 = 322'], 'm3-7:7': ['24 × 10 = 240', '48 + 240 = 288'], 'm3-7:8': ['45 × 20 = 900', '90은 900'],
            'm3-7:9': ['45 × 20 = 900', '45 × 23 = 1035'], 'm3-7:10': ['24 × 12 = 12 × 24 = 288', '90°'],
            'm3-8:0': ['10막대 4개', '48 ÷ 4 = 12'], 'm3-8:1': ['낱개 10개', '52 ÷ 4 = 13'], 'm3-8:2': ['남은 1개', '13 ÷ 4 = 3 … 1'],
            'm3-8:3': ['더 묶을 수 없어요', '17 ÷ 5 = 3 … 2'], 'm3-8:4': ['나누는 수 × 몫 + 나머지', '4 × 3 + 1 = 13'],
            'm3-8:5': ['48 ÷ 4 = 12', '십의 자리'], 'm3-8:6': ['52 ÷ 4 = 13', '12 ÷ 4 = 3'], 'm3-8:7': ['47 ÷ 5 = 9 … 2', '5 × 9 + 2 = 47'],
            'm3-8:8': ['369 ÷ 3 = 123', '3 × 123 = 369'], 'm3-8:9': ['425 ÷ 5 = 85', '42 ÷ 5 = 8 … 2'], 'm3-8:10': ['437 ÷ 3 = 145 … 2', '3 × 145 + 2 = 437'],
            'm4-3:0': ['213 × 2', '213 × 2 = 426 → × 10 → 4260'], 'm4-3:1': ['200×10', '213 × 12 = 2556'], 'm4-3:2': ['213 × 10 = 2130', '426 + 2130 = 2556'],
            'm4-3:3': ['324 × 20 = 6480', '324 × 23 = 7452'], 'm4-3:4': ['300 × 20 = 6000', '6552'], 'm4-3:5': ['62 ÷ 26 = 2 … 10', '624 ÷ 26 = 24'],
            'm4-3:6': ['62 ÷ 26 = 2 … 10', '624 ÷ 26 = 24'], 'm4-3:7': ['735 ÷ 34 = 21 … 21', '34 × 21 + 21 = 735'], 'm4-3:8': ['= 735', '34 × 21 = 714'],
            'm4-3:9': ['24 × 10 = 240', '288개'], 'm4-3:10': ['두 줄로 나눠', '나누는 수보다 작아야']
          };
          const miss = [];
          Object.keys(need).forEach(k => { const p = k.split(':'); const vv = MC[p[0]].steps[+p[1]].v; need[k].forEach(tx => { if (vv.indexOf(tx) < 0) miss.push(k + ':' + tx); }); });
          return miss;
        })()""")
        chk('A4b (v16 보존) 원리 시각화 마커 33단계 전부: 묶음·동전·10막대 변신·100판 격자·네 조각·두 줄 띠↔세로셈·접시 나눔·쪼개기·나머지·검산·세로셈',
            not v16m, v16m[:8])

        # A5. v17 전 단계(891) hero 정답 스포일러 0 · 단원별 11~14단계
        a5 = pg.evaluate("""(() => {
          const MC = window.__EL_TEST__.MATH_CONCEPTS;
          const keys = Object.keys(MC);
          const out = { units: keys.length, min: 99, max: 0, unitBad: [], spoils: [], steps: 0 };
          keys.forEach(k => {
            const st = MC[k].steps, n = st.length;
            out.min = Math.min(out.min, n); out.max = Math.max(out.max, n);
            if (n < 11 || n > 14) out.unitBad.push(k + ':' + n);
            st.forEach((s, i) => {
              out.steps++;
              const hero = s.hero.replace(/<[^>]+>/g, '').replace(/ /g, '');
              const okOpt = s.ask.opts.filter(o => o.ok)[0];
              const ot = okOpt.t.replace(/ /g, '');
              if (ot.length >= 2 && hero.indexOf(ot) >= 0) out.spoils.push(k + '[' + i + ']:hero=' + hero + ' / ok=' + ot);
            });
          });
          return out;
        })()""")
        chk('A5 v17 891단계 전부 hero 정답 스포일러 0 · 단원별 11~14단계(최소 %d·최대 %d) · 이상 단원 0' % (a5['min'], a5['max']),
            a5['steps'] == 891 and a5['units'] == 71 and not a5['spoils'] and not a5['unitBad'] and a5['min'] >= 11 and a5['max'] <= 14,
            [a5['steps'], a5['spoils'][:5], a5['unitBad'][:5], a5['min'], a5['max']])

        # A6. v17 학년별 확충 마커 데이터 확인
        a6 = pg.evaluate("""(() => {
          const MC = window.__EL_TEST__.MATH_CONCEPTS;
          const marks = { 'm1g-1': ['g1v'], 'm1-1': ['g2v'], 'm2-1': ['g2v', '1000이 7개 → 7000'], 'm3-1': ['g3v'], 'm4-1': ['g4v'], 'm5-1': ['g5v'], 'm6-1': ['g6v'] };
          const bad = [];
          Object.keys(marks).forEach(k => marks[k].forEach(m => {
            const all = MC[k].steps.map(s => s.v).join('|');
            if (all.indexOf(m) < 0) bad.push(k + ':' + m);
          }));
          const n = k => MC[k].steps.length;
          return { bad, totals: [n('m1g-1'), n('m2-1'), n('m3-1'), n('m4-1'), n('m5-1'), n('m6-1')] };
        })()""")
        chk('A6 v17 학년별 확충 데이터 마커: m2-1 네 자리 수 첫 단계가 1000이 7개 → 7000 (thousandCount(7)) · g1v~g6v 유지',
            not a6['bad'] and a6['totals'] == [13, 12, 13, 13, 13, 13], a6)

        # ============ B/C. 전 학년 전 단계 전수 ============
        reps = {
            (1, 'm1g-1', 0): 'v17-g1-m1g-1-count', (1, 'm1g-5', 0): 'v17-g1-m1g-5-add',
            (2, 'm2-1', 0): 'v17-g2-thousand7', (2, 'm1-1', 0): 'v17-g2-m1-1-hundred', (2, 'm2-2', 0): 'v17-g2-m2-2-gugu',
            (3, 'm3-1', 0): 'v17-g3-m3-1-add', (3, 'm3-4', 0): 'v17-g3-m3-4-mul', (3, 'm3-7', 0): 'v17-g3-m3-7-mulmeaning',
            (4, 'm4-1', 0): 'v17-g4-m4-1-bignum', (4, 'm4-4', 0): 'v17-g4-m4-4-move', (4, 'm4-8', 0): 'v17-g4-m4-8-triangle',
            (5, 'm5-1', 0): 'v17-g5-m5-1-mix', (5, 'm5-2', 0): 'v17-g5-m5-2-factor', (5, 'm5-8', 0): 'v17-g5-m5-8-fracmul',
            (6, 'm6-1', 0): 'v17-g6-m6-1-fracdiv', (6, 'm6-11', 0): 'v17-g6-m6-11-circle', (6, 'm6-12', 0): 'v17-g6-m6-12-cyl'
        }
        grade_reps = {}
        for (g, uid, idx), name in reps.items():
            grade_reps.setdefault(g, {})[(uid, idx)] = name
        all_bad, all_inter = {}, {}
        for g in range(1, 7):
            pg.evaluate("window.__EL_TEST__.chooseGrade(%d, 1)" % g); pg.wait_for_timeout(60)
            counts = pg.evaluate("(() => { const MC = window.__EL_TEST__.MATH_CONCEPTS; const o = {}; %s.forEach(k => { o[k] = MC[k].steps.length; }); return o; })()" % json.dumps(GRADE_UNITS[g]))
            bad, inter, n, ms = walk_interactive(pg, GRADE_UNITS[g], counts, g, grade_reps.get(g), capture=True)
            all_bad[g] = (n, bad, ms); all_inter[g] = inter
            chk('B%d %s 전 단원 %d단계 렌더 · 실제 bbox viewBox 넘침 0 · 실제 bbox 글자 겹침 0 · 모션>0 · ok 정답 전 숨김/정답 후 표시'
                % (g, GRADE_LABEL[g], n), n == expected[g] and not bad, [n, bad[:6]])
            chk('B%d-%s 390×844 한 화면(세로 스크롤 0, 정답 후 포함) · 하단 버튼 화면 안' % (g, GRADE_LABEL[g]), ms <= 0, ms)
            chk('C%d %s 참여형: 오답→wrong·bad, 정답→solved·정답 피드백, 다시 보기 초기화' % (g, GRADE_LABEL[g]), not inter, inter[:5])

        # ============ D. 12학기 (1-1 ~ 6-2) ============
        gl = pg.evaluate("""(() => {
          const T = window.__EL_TEST__;
          T.state.hasGrade = true; T.chooseGrade(1, 1);
          document.getElementById('gradeChip').click();
          const cards = [...document.querySelectorAll('#gradeList [data-grade][data-sem]')];
          const out = { n: cards.length, list: [], problems: [], screen: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','), cur: null };
          cards.forEach(c => {
            const g = +c.getAttribute('data-grade'), s = +c.getAttribute('data-sem');
            const ov = T.semOverview(g, s), txt = c.textContent.replace(/\\s+/g, ' ').trim();
            out.list.push(g + '-' + s);
            if (!txt.includes(g + '학년') || !txt.includes(s + '학기') || !txt.includes(ov.subjects + '과목 · ' + ov.units + '단원')) out.problems.push(g + '-' + s + ':' + txt);
            if (c.disabled) out.problems.push('disabled ' + g + '-' + s);
          });
          const cur = document.querySelector('#gradeList [aria-current="true"]');
          out.cur = cur ? cur.getAttribute('data-grade') + '-' + cur.getAttribute('data-sem') : null;
          return out;
        })()""")
        expected_order = ','.join('%d-%d' % (g, s) for g in range(1, 7) for s in (1, 2))
        chk('D1 학기 선택 화면: 1학년 1학기 ~ 6학년 2학기 12개 카드(data-grade+data-sem) · 과목/단원 요약 · 현재 학기 강조',
            gl['n'] == 12 and ','.join(gl['list']) == expected_order and gl['screen'] == 'screen-grade' and gl['cur'] == '1-1' and not gl['problems'],
            gl['problems'][:5] + [gl['n'], gl['cur'], gl['screen']])
        pg.screenshot(path=str(SHOTS / 'v17-sem-grade-select.png'))

        typo = pg.evaluate("""(() => {
          const cards = [...document.querySelectorAll('#gradeList [data-grade][data-sem]')];
          const out = { bad: [], tops: [], sems: [] };
          cards.forEach(c => {
            const top = c.querySelector('.gs-top'), sem = c.querySelector('strong');
            if (!top || !sem) { out.bad.push('missing'); return; }
            const tf = parseFloat(getComputedStyle(top).fontSize), sf = parseFloat(getComputedStyle(sem).fontSize);
            out.tops.push(tf); out.sems.push(sf);
            const rt = top.getBoundingClientRect(), rs = sem.getBoundingClientRect();
            if (tf < 22) out.bad.push('top-small:' + tf);
            if (sf < 12 || sf > 15) out.bad.push('sem-size:' + sf);
            if (tf <= sf) out.bad.push('not-larger:' + tf + '/' + sf);
            if (!(rs.top >= rt.bottom - 1)) out.bad.push('layout:' + Math.round(rt.bottom) + '/' + Math.round(rs.top));
            if (c.scrollWidth > c.clientWidth + 1) out.bad.push('overflow');
            if (top.textContent.indexOf('학년') < 0 || sem.textContent.indexOf('학기') < 0) out.bad.push('text');
          });
          return out;
        })()""")
        chk('D1b 학기 선택 카드 글자 위계: 학년 22px 이상 큼직한 제목(27px) · 학기 13px 작은 칩 · 카드 넘침 0',
            len(typo['tops']) == 12 and not typo['bad'] and min(typo['tops']) >= 22 and max(typo['sems']) <= 15, typo)
        pg.screenshot(path=str(SHOTS / 'v17-sem-grade-select.png'))

        sem = pg.evaluate("""(() => {
          const T = window.__EL_TEST__;
          const res = { rows: 0, subjChecked: 0, homeBad: [], subjBad: [] };
          for (let g = 1; g <= 6; g++) for (let s = 1; s <= 2; s++) {
            const label = g + '학년 ' + s + '학기';
            T.state.hasGrade = true; T.chooseGrade(g, s); res.rows++;
            const chip = document.getElementById('gradeChip').textContent, title = document.getElementById('homeSubTitle').textContent, cta = document.getElementById('ctaNum').textContent;
            if (chip !== label + ' ▾' || title !== label + ' 교과' || cta !== label) res.homeBad.push(g + '-' + s + ':labels:' + [chip, title, cta].join('|'));
            const foot = document.getElementById('footNote').textContent;
            if (foot.indexOf(label + ' · ') !== 0) res.homeBad.push(g + '-' + s + ':foot:' + foot.slice(0, 40));
            const segs = [...document.querySelectorAll('#screen-home [data-sem-pick]')].map(x => x.getAttribute('data-sem-pick') + ':' + x.getAttribute('aria-pressed')).join(',');
            if (segs !== (s === 1 ? '1:true,2:false' : '1:false,2:true')) res.homeBad.push(g + '-' + s + ':segs:' + segs);
            const keys = T.subjectKeysOf(g);
            const cards = [...document.querySelectorAll('#homeSubjects [data-subject]')];
            if (cards.length !== keys.length) res.homeBad.push(g + '-' + s + ':cardN:' + cards.length + '/' + keys.length);
            cards.forEach(c => {
              const sub = c.getAttribute('data-subject'); const units = T.unitsForSem(g, sub, s); const meta = (c.querySelector('i') || {}).textContent || '';
              const head = s + '학기 ' + units.length + (sub === 'integ' ? '주제' : '단원');
              if (meta.indexOf(head) !== 0) res.homeBad.push(g + '-' + s + ':' + sub + ':meta:' + meta.slice(0, 30));
            });
            keys.forEach(sub => {
              res.subjChecked++; T.showSubject(sub);
              const exp = T.unitsForSem(g, sub, s);
              const nonPass = exp.filter(u => u.type !== 'passages').map(u => u.id).sort();
              const nPass = exp.filter(u => u.type === 'passages').length;
              const domU = [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit')).sort();
              const domPass = document.querySelectorAll('#unitList [data-open-passages]').length;
              const cardsN = document.querySelectorAll('#unitList .unit-card').length;
              const badge = document.getElementById('subjectSemBadge').textContent;
              const subTxt = document.getElementById('subjectSub').textContent;
              const listTxt = document.getElementById('unitList').textContent;
              const docW = document.documentElement.scrollWidth, iw = window.innerWidth;
              const prob = [];
              if (JSON.stringify(domU) !== JSON.stringify(nonPass)) prob.push('units');
              if (domPass !== nPass) prob.push('pass:' + domPass + '/' + nPass);
              if (cardsN !== exp.length) prob.push('cards:' + cardsN + '/' + exp.length);
              if (badge !== label) prob.push('badge:' + badge);
              if (subTxt.indexOf(s + '학기') < 0) prob.push('subtxt:' + subTxt.slice(0, 26));
              if (subTxt.indexOf(exp.length + (sub === 'integ' ? '주제' : '단원')) < 0) prob.push('subtxtN:' + subTxt.slice(0, 26));
              if (/undefined|NaN/.test(listTxt) || /undefined|NaN/.test(subTxt)) prob.push('nan');
              if (docW > iw + 0.5) prob.push('docW:' + docW + '/' + iw);
              if (prob.length) res.subjBad.push(g + '-' + s + ':' + sub + ':' + prob.join(','));
            });
          }
          return res;
        })()""")
        chk('D2 12학기 홈: 학기 라벨(칩·제목·CTA·footNote)·학기 세그먼트·과목 카드 수와 "○학기 N단원/주제" 메타 일치',
            sem['rows'] == 12 and not sem['homeBad'], sem['homeBad'][:8])
        chk('D3 12학기 × 전체 %d개 과목 화면: 그 학기 단원만 표시(DOM=unitsForSem) · 학기 배지/설명 · 넘침·NaN 0'
            % sem['subjChecked'], sem['subjChecked'] > 0 and not sem['subjBad'], sem['subjBad'][:8])

        mixdata = pg.evaluate("""(() => {
          const T = window.__EL_TEST__;
          const out = { rows: 0, bad: [], perSem: [] };
          const SUB = ['kor', 'math', 'integ', 'social', 'science', 'moral', 'music', 'art', 'pe', 'practical'];
          for (let g = 1; g <= 6; g++) for (let s = 1; s <= 2; s++) {
            out.rows++;
            T.state.hasGrade = true; T.chooseGrade(g, s);
            const allowed = {};
            SUB.forEach(sub => { if (T.subjectsOf(g)[sub]) allowed[sub] = T.unitsForSem(g, sub, s).map(u => u.id); });
            const passIds = {}; T.passagesForSem(g, s).forEach(p => { passIds[p.id] = 1; });
            const kp = T.semPool(g, 'kor', s);
            kp.forEach(q => { if (q.passage && !passIds[q.passage.id]) out.bad.push(g + '-' + s + ':semPool 지문 누수 ' + q.passage.id); });
            const kb = T.semBankCount(g, 'kor', s);
            if (kb !== kp.length) out.bad.push(g + '-' + s + ':semBankCount ' + kb + '/' + kp.length);
            for (let r = 0; r < 3; r++) {
              const mix = T.buildMixed();
              if (mix.length !== 10) out.bad.push(g + '-' + s + ':len' + mix.length);
              mix.forEach(q => {
                if ((allowed[q.sub] || []).indexOf(q.unit) < 0) out.bad.push(g + '-' + s + ':다른 학기 문항 ' + q.sub + ':' + q.unit);
                if (q.passage && !passIds[q.passage.id]) out.bad.push(g + '-' + s + ':다른 학기 지문 ' + q.passage.id);
              });
            }
            out.perSem.push(g + '-' + s + ':' + kb);
          }
          return out;
        })()""")
        chk('D4 12학기 오늘의 10문제 데이터: 매번 10문항 · 현재 학기 단원만 · 읽기 지문도 학기 절반만 · semBankCount=semPool',
            mixdata['rows'] == 12 and not mixdata['bad'], mixdata['bad'][:8])

        # D5 오늘의 10문제 UI (12학기 각각 CTA 클릭 → 퀴즈 1/10)
        mixbad = []
        for g in range(1, 7):
            for s in (1, 2):
                pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(%d,%d)" % (g, s)); pg.wait_for_timeout(30)
                pg.click('#ctaMixed'); pg.wait_for_timeout(120)
                r = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','),
                    mode: document.getElementById('quizMode').textContent, cnt: document.getElementById('quizCount').textContent,
                    q: document.getElementById('qText').textContent, choices: document.querySelectorAll('#choices .choice').length,
                    passHid: document.getElementById('qPassage').hidden, pass: document.getElementById('passageTitle').textContent,
                    cbtnHid: document.getElementById('quizConceptBtn').hidden }))()""")
                if not (r['scr'] == 'screen-quiz' and r['mode'] == '오늘의 10문제' and r['cnt'] == '1 / 10' and len(r['q']) > 1 and (r['choices'] >= 2 or not pg.evaluate("document.getElementById('numPadWrap').hidden")) and r['cbtnHid']):
                    mixbad.append((g, s, r))
                if not r['passHid']:
                    titles = pg.evaluate("window.__EL_TEST__.passagesForSem(%d,%d).map(p => p.title)" % (g, s))
                    if not any(t in r['pass'] for t in titles): mixbad.append((g, s, 'passage', r['pass']))
                if g == 1 and s == 1:
                    pg.screenshot(path=str(SHOTS / 'v17-sem-mixed-1-1.png'))
                pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(60)
                if pg.evaluate("[...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(',')") != 'screen-home':
                    mixbad.append((g, s, 'no-home-after-quit'))
        chk('D5 12학기 오늘의 10문제 UI: 홈 CTA 클릭 → "오늘의 10문제" 1 / 10 (개념 버튼 숨김, 지문이면 현재 학기 지문)',
            not mixbad, mixbad[:5])

        # D6 학기 전환 토글 + 저장
        tog = pg.evaluate("""(() => {
          const T = window.__EL_TEST__; const out = {};
          T.state.hasGrade = true; T.chooseGrade(5, 1); T.showSubject('math');
          out.u1 = [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit'));
          document.querySelector('#screen-subject [data-sem-pick="2"]').click();
          out.b2 = document.getElementById('subjectSemBadge').textContent;
          out.u2 = [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit'));
          out.sem2 = T.state.sem; out.ls2 = localStorage.getItem('el:v2:sem');
          document.querySelector('#screen-subject [data-sem-pick="1"]').click();
          out.b1 = document.getElementById('subjectSemBadge').textContent;
          out.u1b = [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit'));
          T.state.hasGrade = true; T.chooseGrade(5, 1);
          document.querySelector('#screen-home [data-sem-pick="2"]').click();
          out.hchip = document.getElementById('gradeChip').textContent; out.htitle = document.getElementById('homeSubTitle').textContent; out.lsHome = localStorage.getItem('el:v2:sem');
          const card = document.querySelector('#homeSubjects [data-subject="math"] i').textContent;
          out.hmeta = card.slice(0, 7);
          T.chooseGrade(5, 1);
          out.endLs = localStorage.getItem('el:v2:sem');
          return out;
        })()""")
        chk('D6 학기 전환 토글: 5-1 수학(m5-1~6) → 2학기(m5-7~12) 즉시 교체 · 배지·el:v2:sem 저장 · 홈 토글도 5학년 2학기로 전환',
            tog['u1'] == ['m5-1', 'm5-2', 'm5-3', 'm5-4', 'm5-5', 'm5-6'] and tog['u2'] == ['m5-7', 'm5-8', 'm5-9', 'm5-10', 'm5-11', 'm5-12'] and tog['b2'] == '5학년 2학기' and tog['sem2'] == 2 and tog['ls2'] == '2' and tog['b1'] == '5학년 1학기' and tog['u1b'] == tog['u1'] and tog['hchip'] == '5학년 2학기 ▾' and tog['htitle'] == '5학년 2학기 교과' and tog['lsHome'] == '2' and tog['hmeta'] == '2학기 6단원' and tog['endLs'] == '1', tog)

        # D7 국어 읽기 지문 학기 분배 + 단원 목록/지문 목록
        passrep = []
        for g in range(1, 7):
            for s in (1, 2):
                pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(%d,%d); window.__EL_TEST__.showSubject('kor')" % (g, s)); pg.wait_for_timeout(40)
                pg.click('#unitList [data-open-passages]'); pg.wait_for_timeout(80)
                r = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','),
                    n: document.querySelectorAll('#passageList [data-passage]').length,
                    titles: [...document.querySelectorAll('#passageList .pc-tx b')].map(x => x.textContent),
                    pt: document.getElementById('passagesTitle').textContent, badge: document.getElementById('passagesSemBadge').textContent }))()""")
                exp = pg.evaluate("window.__EL_TEST__.passagesForSem(%d,%d).map(p => p.title)" % (g, s))
                if r['scr'] != 'screen-passages' or r['n'] != len(exp) or r['titles'] != exp or r['badge'] != ('%d학년 %d학기' % (g, s)) or ('지문 %d편' % len(exp)) not in r['pt']:
                    passrep.append((g, s, r, exp))
                pg.click('#passagesBack'); pg.wait_for_timeout(30)
        chk('D7 국어 읽기 지문 목록: 12학기 각각 학기 절반(6편·2학년 7편)만 표시 · 제목 일치 · 학기 배지',
            not passrep, passrep[:3])

        # D7b 읽기 단원 ✏️ 바로 문제 풀기 → 그 학기 지문만 (1-1, 1-2, 10문항 전부)
        rdrep = []
        for s in (1, 2):
            pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1,%d); window.__EL_TEST__.showSubject('kor')" % s); pg.wait_for_timeout(60)
            titles = pg.evaluate("window.__EL_TEST__.passagesForSem(1,%d).map(p => p.title)" % s)
            pg.click('#unitList [data-quiz-direct="g1read"]'); pg.wait_for_timeout(120)
            for i in range(10):
                t = pg.evaluate("({pt: document.getElementById('passageTitle').textContent, hid: document.getElementById('qPassage').hidden, cnt: document.getElementById('quizCount').textContent})")
                if t['hid'] or not any(tt in t['pt'] for tt in titles): rdrep.append((s, i, t))
                pg.evaluate("(() => { const c = document.querySelector('#choices .choice'); if (c) c.click(); else { const k = document.querySelector('#keypad .numkey'); if (k) k.click(); } })()")
                pg.wait_for_timeout(90)
                pg.evaluate("(() => { const nb = document.getElementById('nextBtn'); if (nb && !nb.hidden) nb.click(); })()")
                pg.wait_for_timeout(90)
            scr = pg.evaluate("[...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(',')")
            if scr != 'screen-result': rdrep.append((s, 'end', scr))
            pg.evaluate("document.getElementById('homeBtn').click()"); pg.wait_for_timeout(120)
        chk('D7b 읽기 단원 ✏️ 바로 문제 풀기: 1-1·1-2 각 10문항 전부 그 학기 지문만 (다른 학기 지문 0)',
            not rdrep, rdrep[:5])

        # D8 딥링크 학기 자동 전환
        pgd = None
        for attempt in range(5):
            try:
                pgd = new_page(ctx)
                pgd.goto(BASE + 'elementary/?eldebug=1&from=racing&g=5&subj=math&unit=m5-8&concept=1&back=1', wait_until='domcontentloaded', timeout=40000)
                pgd.wait_for_timeout(700); break
            except Exception as ex:
                print('deeplink retry', attempt, str(ex)[:60], flush=True); pgd = None
        m58n = pg.evaluate("window.__EL_TEST__.MATH_CONCEPTS['m5-8'].steps.length")
        dl = pgd.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','),
            sem: window.__EL_TEST__.state.sem, grade: window.__EL_TEST__.state.grade, mode: document.getElementById('conceptMode').textContent,
            chip: document.getElementById('conceptStepChip').textContent, back: document.getElementById('linkBack').textContent, backHidden: document.getElementById('linkBack').hidden }))()""")
        chk('D8 패밀리 딥링크: ?g=5&subj=math&unit=m5-8&concept=1 → 5학년 2학기로 자동 전환 후 ② 분수의 곱셈 개념 열림 (복귀 줄)',
            dl['scr'] == 'screen-concept' and dl['sem'] == 2 and dl['grade'] == 5 and '분수의 곱셈' in dl['mode'] and dl['chip'] == ('1 / %d' % m58n) and not dl['backHidden'] and '매쓰 레이싱' in dl['back'], [dl, m58n])
        pgd.close()

        # ============ F. UX 흐름 (단원 → 개념 → 문제 → 개념) ============
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(5,1); window.__EL_TEST__.showSubject('math')")
        pg.wait_for_timeout(200)
        subj = pg.evaluate("""(() => ({
            cards: document.querySelectorAll('#unitList [data-unit]').length,
            direct: document.querySelectorAll('#unitList [data-quiz-direct]').length,
            firstDirect: (document.querySelector('#unitList [data-quiz-direct]') || {}).textContent || '',
            cellHasCard: !!document.querySelector('.unit-cell [data-unit="m5-1"]'),
            miniConcept: document.querySelectorAll('#unitList .concept-mini[data-concept]').length,
            heroBtn: (document.querySelector('#unitList .concept-hero [data-concept]') || { getAttribute: () => null }).getAttribute('data-concept'),
            heroTxt: (document.querySelector('#unitList .concept-hero') || {}).textContent || '',
            hasM57: !!document.querySelector('#unitList [data-unit="m5-7"]')
        }))()""")
        chk('F1 5학년 1학기 수학 단원 목록: 그 학기 6단원(m5-1~6, m5-7 없음) + 보조 ✏️ 바로 문제 풀기 6 + 개념 hero(▶ 개념 애니메이션)',
            subj['cards'] == 6 and subj['direct'] == 6 and '바로 문제 풀기' in subj['firstDirect'] and subj['cellHasCard'] and not subj['miniConcept'] and subj['heroBtn'] == 'm5-1' and '5학년 1학기 6단원' in subj['heroTxt'] and not subj['hasM57'], subj)
        pg.screenshot(path=str(SHOTS / 'v17-ux-subject-5-1-math.png'))
        pg.click('.unit-cell [data-unit="m5-1"]'); pg.wait_for_timeout(320)
        m51n = pg.evaluate("window.__EL_TEST__.MATH_CONCEPTS['m5-1'].steps.length")
        opened = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id),
            mode: document.getElementById('conceptMode').textContent, hero: document.getElementById('c11Hero').textContent,
            title: document.getElementById('conceptStepTitle').textContent, chip: document.getElementById('conceptStepChip').textContent }))()""")
        chk('F2 단원 카드 클릭 → 퀴즈가 아니라 개념 애니메이션 화면이 먼저 열림 (m5-1)',
            opened['scr'] == ['screen-concept'] and '개념 애니메이션' in opened['mode'] and '자연수의 혼합 계산' in opened['mode'] and opened['chip'] == ('1 / %d' % m51n) and len(opened['hero']) > 4, [opened, m51n])
        for _ in range(m51n - 1):
            pg.evaluate("document.getElementById('conceptNext').click()"); pg.wait_for_timeout(30)
        last = pg.evaluate("""(() => ({ nextDis: document.getElementById('conceptNext').disabled, nextTxt: document.getElementById('conceptNext').textContent,
            quizTxt: document.getElementById('conceptQuiz').textContent, pulse: document.getElementById('conceptQuiz').classList.contains('pulse'),
            lastCls: document.getElementById('conceptQuiz').classList.contains('last') }))()""")
        chk('F3 개념 마지막 단계: 다음 단계 대신 완료 강조 + 🎉 문제 풀러 가기 버튼(눈에 띄게 pulse)',
            last['nextDis'] and '완료' in last['nextTxt'] and '문제 풀러 가기' in last['quizTxt'] and last['pulse'] and last['lastCls'], last)
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / 'v17-ux-concept-last.png'))
        pg.click('#conceptQuiz'); pg.wait_for_timeout(320)
        quiz = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id),
            mode: document.getElementById('quizMode').textContent, count: document.getElementById('quizCount').textContent,
            conceptBtnHidden: document.getElementById('quizConceptBtn').hidden, conceptBtnTxt: document.getElementById('quizConceptBtn').textContent,
            conceptBtnVis: (() => { const r = document.getElementById('quizConceptBtn').getBoundingClientRect(); const cs = getComputedStyle(document.getElementById('quizConceptBtn')); return r.width > 40 && r.height >= 24 && cs.display !== 'none' && parseFloat(cs.opacity) > 0.5; })(),
            qText: document.getElementById('qText').textContent }))()""")
        chk('F4 문제 풀러 가기 → 해당 단원(m5-1) 퀴즈 시작 + 상단 🎬 개념 보기 버튼 보임',
            quiz['scr'] == ['screen-quiz'] and '자연수의 혼합 계산' in quiz['mode'] and quiz['count'] == '1 / 10' and not quiz['conceptBtnHidden'] and quiz['conceptBtnTxt'] == '🎬 개념 보기' and quiz['conceptBtnVis'] and len(quiz['qText']) > 3, quiz)
        pg.screenshot(path=str(SHOTS / 'v17-ux-quiz-conceptbtn.png'))
        q_before = quiz['qText']; cnt_before = quiz['count']
        pg.click('#quizConceptBtn'); pg.wait_for_timeout(320)
        backc = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id),
            quizTxt: document.getElementById('conceptQuiz').textContent, pulse: document.getElementById('conceptQuiz').classList.contains('pulse'),
            title: document.getElementById('conceptStepTitle').textContent }))()""")
        chk('F5 퀴즈 상단 🎬 개념 보기 → 개념 화면 열림 + 버튼이 ← 문제로 돌아가기로 바뀜',
            backc['scr'] == ['screen-concept'] and '문제로 돌아가기' in backc['quizTxt'] and backc['pulse'], backc)
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / 'v17-ux-concept-backtoquiz.png'))
        pg.click('#conceptQuiz'); pg.wait_for_timeout(280)
        ret = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id),
            qText: document.getElementById('qText').textContent, count: document.getElementById('quizCount').textContent }))()""")
        chk('F6 ← 문제로 돌아가기 → 같은 문제로 퀴즈 복귀 (처음부터 다시 시작하지 않음)',
            ret['scr'] == ['screen-quiz'] and ret['qText'] == q_before and ret['count'] == cnt_before, [ret, q_before, cnt_before])
        pg.click('#quizConceptBtn'); pg.wait_for_timeout(280)
        pg.click('#conceptBack'); pg.wait_for_timeout(280)
        backq = pg.evaluate("[...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(',')")
        chk('F7 퀴즈→개념→뒤로가기(conceptBack)도 퀴즈로 복귀', backq == 'screen-quiz', backq)
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(280)
        st = pg.evaluate("[...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(',')")
        if st != 'screen-subject' and st != 'screen-home':
            pg.evaluate("if (typeof goHome === 'function') goHome()")
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(5,1); window.__EL_TEST__.showSubject('math')")
        pg.wait_for_timeout(180)
        pg.click('#unitList [data-quiz-direct="m5-2"]'); pg.wait_for_timeout(300)
        dq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id),
            mode: document.getElementById('quizMode').textContent, count: document.getElementById('quizCount').textContent }))()""")
        chk('F8 보조 ✏️ 바로 문제 풀기 버튼 → 개념 건너뛰고 해당 단원(m5-2) 퀴즈 직행',
            dq['scr'] == ['screen-quiz'] and '약수와 배수' in dq['mode'] and dq['count'] == '1 / 10', dq)
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(200)

        # F9 5-2 개념 hero 버튼 (학기별 첫 개념 단원 m5-7)
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(5,2); window.__EL_TEST__.showSubject('math')")
        pg.wait_for_timeout(180)
        h52 = pg.evaluate("({badge: document.getElementById('subjectSemBadge').textContent, launch: (document.querySelector('#unitList .concept-hero [data-concept]') || {getAttribute:()=>null}).getAttribute('data-concept'), units: [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit'))})")
        pg.click('#unitList .concept-hero [data-concept]'); pg.wait_for_timeout(280)
        c52 = pg.evaluate("({scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','), mode: document.getElementById('conceptMode').textContent, chip: document.getElementById('conceptStepChip').textContent})")
        chk('F9 5학년 2학기 수학: 6단원(m5-7~12) · 개념 hero ▶ 클릭 → 이번 학기 첫 개념(m5-7 수의 범위와 어림하기) 열림',
            h52['badge'] == '5학년 2학기' and h52['units'] == ['m5-7', 'm5-8', 'm5-9', 'm5-10', 'm5-11', 'm5-12'] and h52['launch'] == 'm5-7' and c52['scr'] == 'screen-concept' and '수의 범위와 어림하기' in c52['mode'] and c52['chip'].startswith('1 / '), [h52, c52])
        pg.evaluate("document.getElementById('conceptBack').click()"); pg.wait_for_timeout(120)

        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1,1); window.__EL_TEST__.showSubject('kor')")
        pg.wait_for_timeout(200)
        pick = pg.evaluate("""(() => {
            const cells = [...document.querySelectorAll('#unitList .unit-cell')];
            for (const c of cells) {
              const u = c.querySelector('[data-unit]'), d = c.querySelector('[data-quiz-direct]');
              if (u && d && d.getAttribute('data-quiz-direct') === u.getAttribute('data-unit')) return { id: u.getAttribute('data-unit'), sub: 'kor', g: 1, sem: 1, directTxt: d.textContent };
            }
            return null;
        })()""")
        chk('F10 초1 1학기 국어 개념 카드 단원(%s) 목록: 단원 카드 + 보조 ✏️ 바로 문제 풀기 버튼' % (pick['id'] if pick else '?'), bool(pick) and '바로 문제 풀기' in pick['directTxt'], pick)
        pg.click('#unitList [data-unit="%s"]' % pick['id']); pg.wait_for_timeout(300)
        cq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','),
            mode: document.getElementById('conceptMode').textContent }))()""")
        chk('F11 개념 카드가 있는 비수학 단원(초1 1학기 국어/%s)도 카드 클릭 시 개념 한눈에 화면이 먼저 열림' % pick['id'],
            cq['scr'] == 'screen-concept' and '개념 한눈에' in cq['mode'], cq)
        pg.click('#conceptQuiz'); pg.wait_for_timeout(320)
        ccq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','),
            btn: document.getElementById('quizConceptBtn').textContent, hidden: document.getElementById('quizConceptBtn').hidden }))()""")
        chk('F12 개념 한눈에 → 문제 풀러 가기 → 퀴즈, 상단 버튼은 📖 개념 보기',
            ccq['scr'] == 'screen-quiz' and ccq['btn'] == '📖 개념 보기' and not ccq['hidden'], ccq)
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(200)
        hckey = 'g1:' + pick['id']
        pg.evaluate("window.__savedCard = window.__EL_TEST__.HC[%s]; delete window.__EL_TEST__.HC[%s]; window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(1,1); window.__EL_TEST__.showSubject('kor')" % (json.dumps(hckey), json.dumps(hckey)))
        pg.wait_for_timeout(180)
        after_nc = pg.evaluate("({card: !!document.querySelector('#unitList [data-unit=\\\"%s\\\"]'), direct: document.querySelectorAll('#unitList [data-quiz-direct=\\\"%s\\\"]').length, cell: !!document.querySelector('#unitList [data-unit=\\\"%s\\\"]').closest('.unit-cell')})" % (pick['id'], pick['id'], pick['id']))
        pg.click('#unitList [data-unit="%s"]' % pick['id']); pg.wait_for_timeout(280)
        nq = pg.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','),
            mode: document.getElementById('quizMode').textContent }))()""")
        chk('F13 개념이 없는 단원은 단원 카드 클릭 시 기존처럼 바로 퀴즈 (보조 버튼·개념 없음)',
            after_nc['card'] and after_nc['direct'] == 0 and not after_nc['cell'] and nq['scr'] == 'screen-quiz' and len(nq['mode']) > 1, [after_nc, nq])
        pg.evaluate("window.__EL_TEST__.HC[%s] = window.__savedCard" % json.dumps(hckey))
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(150)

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
        remote = pg2.evaluate("({btn: !!document.getElementById('hjTestBtn') || !!document.getElementById('hjTestPanel'), hook: typeof window.__EL_TEST__ !== 'undefined', panel: document.querySelectorAll('[id^=\\\"hjTest\\\"]').length})")
        chk('G1 공개 PWA 🧪 리모컨 0건', (not remote['btn']) and (not remote['hook']) and remote['panel'] == 0, remote)
        if pg2.is_visible('#tsStart'):
            pg2.click('#tsStart'); pg2.wait_for_timeout(350)
        scr2 = pg2.evaluate("[...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id)")
        if scr2 != ['screen-grade'] and pg2.is_visible('#gradeChip'):
            pg2.click('#gradeChip'); pg2.wait_for_timeout(320)
        pwa_gl = pg2.evaluate("({n: document.querySelectorAll('#gradeList [data-grade][data-sem]').length, first: (document.querySelector('#gradeList [data-grade][data-sem]') || {}).textContent || ''})")
        chk('G2 공개 PWA: 학기 선택 화면에 12학기 카드(data-grade+data-sem)', pwa_gl['n'] == 12 and '1학년' in pwa_gl['first'] and '1학기' in pwa_gl['first'], pwa_gl)
        pg2.click('#gradeList [data-grade="5"][data-sem="1"]'); pg2.wait_for_timeout(300)
        ph = pg2.evaluate("({scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','), chip: document.getElementById('gradeChip').textContent, title: document.getElementById('homeSubTitle').textContent, math: (document.querySelector('#homeSubjects [data-subject=\\\"math\\\"] i') || {}).textContent || ''})")
        chk('G3 공개 PWA: 5학년 1학기 카드 클릭 → 홈 5학년 1학기 · 수학 카드 "1학기 6단원"',
            ph['scr'] == 'screen-home' and ph['chip'] == '5학년 1학기 ▾' and ph['title'] == '5학년 1학기 교과' and ph['math'].startswith('1학기 6단원'), ph)
        pg2.click('#homeSubjects [data-subject="math"]'); pg2.wait_for_timeout(300)
        psub = pg2.evaluate("({badge: document.getElementById('subjectSemBadge').textContent, units: [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit')), hero: !!document.querySelector('#unitList .concept-hero')})")
        chk('G4 공개 PWA: 5학년 1학기 수학 단원 목록 6단원(m5-1~6)만 · 학기 배지',
            psub['badge'] == '5학년 1학기' and psub['units'] == ['m5-1', 'm5-2', 'm5-3', 'm5-4', 'm5-5', 'm5-6'] and psub['hero'], psub)
        pg2.click('#unitList [data-unit="m5-2"]'); pg2.wait_for_timeout(350)
        pub = pg2.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id),
            mode: document.getElementById('conceptMode').textContent, chip: document.getElementById('conceptStepChip').textContent,
            hero: document.getElementById('c11Hero').textContent, q: document.getElementById('c11Q').textContent,
            opts: document.querySelectorAll('#c11Opts .c11-opt').length, stageSvg: !!document.querySelector('#conceptStage svg.g5v') }))()""")
        chk('G5 공개 PWA: m5-2 단원 카드 클릭 → 고퀄 개념 애니메이션(m5-2) 먼저 열림 (svg.g5v · 3보기)',
            pub['scr'] == ['screen-concept'] and '약수와 배수' in pub['mode'] and pub['chip'] == '1 / 14' and len(pub['hero']) > 4 and pub['opts'] == 3 and pub['stageSvg'], pub)
        pg2.screenshot(path=str(SHOTS / 'v17-live-route-g5.png'))
        pg2.evaluate("document.getElementById('conceptQuiz').click()"); pg2.wait_for_timeout(350)
        pq = pg2.evaluate("""(() => ({ scr: [...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(','),
            mode: document.getElementById('quizMode').textContent, btn: document.getElementById('quizConceptBtn').textContent,
            hidden: document.getElementById('quizConceptBtn').hidden }))()""")
        chk('G6 공개 PWA: 문제 풀러 가기 → m5-2 퀴즈 · 상단 🎬 개념 보기', pq['scr'] == 'screen-quiz' and '약수와 배수' in pq['mode'] and pq['btn'] == '🎬 개념 보기' and not pq['hidden'], pq)
        pg2.evaluate("document.getElementById('quizConceptBtn').click()"); pg2.wait_for_timeout(320)
        pb = pg2.evaluate("document.getElementById('conceptQuiz').textContent")
        chk('G7 공개 PWA: 퀴즈 → 🎬 개념 보기 → ← 문제로 돌아가기 표시', '문제로 돌아가기' in pb, pb)
        pg2.evaluate("document.getElementById('conceptBack').click()"); pg2.wait_for_timeout(250)
        pg2.evaluate("document.getElementById('quitBtn').click()"); pg2.wait_for_timeout(250)
        pg2.click('#screen-subject [data-sem-pick="2"]'); pg2.wait_for_timeout(280)
        ptog = pg2.evaluate("({badge: document.getElementById('subjectSemBadge').textContent, units: [...document.querySelectorAll('#unitList [data-unit]')].map(x => x.getAttribute('data-unit'))})")
        if pg2.evaluate("[...document.querySelectorAll('.screen')].filter(s => !s.hidden).map(s => s.id).join(',')") != 'screen-subject':
            ptog = {'badge': '?', 'units': []}
        chk('G8 공개 PWA: 과목 화면 학기 토글 2학기 → 5학년 2학기 · m5-7~12로 교체',
            ptog['badge'] == '5학년 2학기' and ptog['units'] == ['m5-7', 'm5-8', 'm5-9', 'm5-10', 'm5-11', 'm5-12'], ptog)
        pg2.click('#screen-subject [data-sem-pick="1"]'); pg2.wait_for_timeout(200)
        pg2.evaluate("navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready)")
        pg2.wait_for_timeout(2400)
        pg2.reload(wait_until='domcontentloaded')
        pg2.wait_for_timeout(900)
        ctrl = pg2.evaluate("!!navigator.serviceWorker.controller")
        keys = pg2.evaluate("async () => (await caches.keys()).join(',')")
        chk('G9 서비스워커 제어 · 캐시 elementary-v17 (v16·v15 없음)', ctrl and 'elementary-v17' in str(keys) and 'elementary-v16' not in str(keys) and 'elementary-v15' not in str(keys), [ctrl, keys])
        cached = pg2.evaluate("caches.open('elementary-v17').then(c=>c.keys()).then(a=>a.map(r=>new URL(r.url).pathname))")
        chk('G10 캐시에 index·표지·글꼴', any(x.endswith('/elementary/index.html') for x in cached) and any(x.endswith('study-cover.webp') for x in cached) and any(x.endswith('pretendard-var.woff2') for x in cached), cached)
        ctx.set_offline(True)
        try:
            pg2.reload(wait_until='domcontentloaded', timeout=30000)
            pg2.wait_for_timeout(900)
            ok = pg2.is_visible('#titleScreen') and '초등 공부방' in pg2.inner_text('#titleScreen')
            chk('G11 오프라인에서 앱 열림 (제목 화면)', ok, '')
        except Exception as e:
            chk('G11 오프라인에서 앱 열림 (제목 화면)', False, str(e)[:200])
        ctx.set_offline(False)

        # ============ K. 사용자 지적 건 — 초2 네 자리 수 '1000이 7개 → 7000' (7상자) ============
        pg.evaluate("window.__EL_TEST__.state.hasGrade=true; window.__EL_TEST__.chooseGrade(2,2)")
        pg.wait_for_timeout(120)
        pg.evaluate("window.__curUid='m2-1'; window.__EL_TEST__.openConcept('m2-1',{grade:2,subject:'math'}); window.__curIdx=0")
        pg.wait_for_timeout(250)
        pg.evaluate("window.__v.finishAll()")
        pg.wait_for_timeout(150)
        KSNAP = """(() => {
          const stage = document.getElementById('conceptStage');
          const svg = stage.querySelector('svg');
          const texts = [...svg.querySelectorAll('text')];
          const vis = t => { let op = 1, e = t; while (e && e !== svg) { op *= parseFloat(getComputedStyle(e).opacity || '1'); e = e.parentElement; } return op > 0.05; };
          const lab = texts.filter(t => t.getAttribute('y') === '104' && /^\\d000$/.test(t.textContent.trim()));
          const visLab = lab.filter(vis).map(t => t.textContent.trim());
          const visAll = texts.filter(vis).map(t => t.textContent.trim());
          const icons = texts.filter(t => t.textContent.trim() === '1000' && t.getAttribute('y') !== '104').length;
          return { chip: document.getElementById('conceptStepChip').textContent, title: document.getElementById('conceptStepTitle').textContent,
                   mode: document.getElementById('conceptMode').textContent, q: document.getElementById('c11Q').textContent,
                   labelAll: lab.map(t => t.textContent.trim()), visLab: visLab, icons: icons,
                   has7000: visAll.some(v => v.indexOf('7000') >= 0), hasQmark: visAll.indexOf('?') >= 0,
                   solved: stage.classList.contains('solved'),
                   fb: document.getElementById('c11Fb').hidden ? '' : document.getElementById('c11Fb').textContent, fbCls: document.getElementById('c11Fb').className };
        })()"""
        kpre = pg.evaluate(KSNAP)
        pg.wait_for_timeout(350)
        pg.screenshot(path=str(SHOTS / 'v17-g2-thousand7-pre.png'))
        pg.evaluate("window.__v.clickWrong()"); pg.wait_for_timeout(80)
        kw = pg.evaluate("(() => ({ fb: document.getElementById('c11Fb').className, solved: document.getElementById('conceptStage').classList.contains('solved') }))()")
        pg.evaluate("window.__v.clickRight()"); pg.wait_for_timeout(80)
        pg.evaluate("window.__v.finishAll()"); pg.wait_for_timeout(350)
        kpost = pg.evaluate(KSNAP)
        pg.screenshot(path=str(SHOTS / 'v17-g2-thousand7.png'))
        pg.screenshot(path=str(SHOTS / 'v17-g2-thousand7-ok.png'))
        chk('K1 초2 네 자리 수 1/12 (1000이 몇 개일까요?): 정답 전 7상자 라벨 1000~6000(6개)+? 숨김값 · 7000 미노출 · 오답→bad · 정답 후 7상자 라벨 1000~7000(7개) 전부 표시 · 7000 공개',
            kpre['title'].startswith('1000이 몇 개일까요') and '네 자리 수' in kpre['mode'] and kpre['chip'] == '1 / 12'
            and kpre['labelAll'] == ['1000', '2000', '3000', '4000', '5000', '6000', '7000'] and kpre['visLab'] == ['1000', '2000', '3000', '4000', '5000', '6000']
            and kpre['has7000'] is False and (not kpre['solved']) and (not kw['solved']) and 'bad' in kw['fb']
            and kpost['solved'] and kpost['visLab'] == ['1000', '2000', '3000', '4000', '5000', '6000', '7000'] and kpost['has7000']
            and kpost['fbCls'].endswith('ok') and '7000' in kpost['fb'] and kpre['icons'] == 7 and kpost['icons'] == 7,
            [kpre, kw, kpost])
        kunit = pg.evaluate("({name: window.__EL_TEST__.MATH_CONCEPTS['m2-1'].name, n: window.__EL_TEST__.MATH_CONCEPTS['m2-1'].steps.length, t0: window.__EL_TEST__.MATH_CONCEPTS['m2-1'].steps[0].ask.ok, o0: window.__EL_TEST__.MATH_CONCEPTS['m2-1'].steps[0].ask.opts.map(o => o.t)})")
        chk('K2 초2 네 자리 수 단원명·12단계·첫 단계 정답 "7000"·보기 3개(700/7000/1700)',
            kunit['name'] == '네 자리 수' and kunit['n'] == 12 and '7000' in kunit['t0'] and kunit['o0'] == ['700', '7000', '1700'], kunit)
        pg.evaluate("document.getElementById('conceptBack').click()"); pg.wait_for_timeout(80)
        pg.evaluate("window.__EL_TEST__.chooseGrade(1,1)"); pg.wait_for_timeout(60)

        # ============ H. 콘솔 오류 ============
        errs = [e for e in console_errors if 'favicon' not in e]
        chk('H1 콘솔 오류 0건', len(errs) == 0, errs[:4])

        # ============ I. 미니앱 · 라이브 파일 ============
        mini_p = WS / 'mini-apps' / 'grade2-study' / 'index.html'
        live_p = HS / 'elementary' / 'index.html'
        sw_p = HS / 'elementary' / 'sw.js'
        mini = mini_p.read_text(encoding='utf-8'); live = live_p.read_text(encoding='utf-8'); sw = sw_p.read_text(encoding='utf-8')
        dist_mini = (HERE / 'dist' / 'elementary-mini.html').read_text(encoding='utf-8')
        dist_pwa = (HERE / 'dist' / 'elementary-pwa.html').read_text(encoding='utf-8')
        chk('I1 빌드 산출물 일치: dist 미니=PWA 배포본 · mini·live 동일 v17 · sw 캐시 elementary-v17(v16 없음)',
            mini == dist_mini and live == dist_pwa and 'elementary-v17' in sw and 'elementary-v16' not in sw and 'elementary-v15' not in sw and 'manifest.webmanifest' in live and 'manifest.webmanifest' not in mini and 'navigator.serviceWorker' in live and 'navigator.serviceWorker' not in mini,
            [len(mini), len(live), len(sw)])
        markers = ['@keyframes g1_to', '@keyframes g2_', '@keyframes g3_steam', '@keyframes g4_', '@keyframes g3_brk', 'function mulMeaning', 'function mulPlaceCoins', 'function mulCarryOnes', 'function mulCarryTwice', 'function mulTensGridHundred', 'function mulTensGrid40x50', 'function mulArea4', 'function mulBands', 'function mulApply4523', 'function mulRotate', 'function div48by4Share', 'function div52by4Share', 'function divRemainPlates', 'function divRemainGroups', 'function divCheckFormula', 'function div48by4Vert', 'function div52by4Vert', 'function div47by5Vert', 'function divVert3', 'function mulTens4', 'function mulArea3x2', 'function mulBands4', 'function mulApply2', 'function mulEstimate4', 'function div624Principle', 'function div624Steps', 'function div735Remainder', 'function divCheck4', 'function storyMul4', 'var G1A', 'var G6A', 'function thousandCount', 'function recap3', 'function mixWhy', 'function circleR', 'function triAngleTear', 'function rangeMeaning', 'function ptA', 'function fracDivNatWhy', 'function numSeqGap', 'function joinParts']
        missing = [m for m in markers if m not in mini or m not in live]
        chk('I2 미니앱·PWA 모두 v17 확충 빌더(초1~초6 신규 빌더) + v16 원리 시각화 빌더(초3 m3-7·m3-8 19 + 초4 m4-3 10 함수) 포함', not missing, missing)
        fixes = ['gs-semrow', 'strong.gs-sem', 'font-size:27px', "cls: 'g2-hide'", 'class="gs-top"']
        missing2 = [m for m in fixes if m not in mini or m not in live]
        chk('I3 학년 카드 위계 CSS·JS(학년 27px·학기 13px 칩)·g2-hide(정답 전 숨김)가 미니앱·PWA 빌드에 모두 포함', not missing2, missing2)
        browser.close()

    passed = len([r for r in results if r['ok']])
    print(f'TOTAL {len(results)} PASS {passed} FAIL {len(results) - passed}')
    print('console_errors', len(console_errors), console_errors[:3])
    payload = {'version': 'v17', 'total': len(results), 'passed': passed, 'results': results, 'console_errors': console_errors}
    txt = json.dumps(payload, ensure_ascii=False, indent=2)
    (HERE / 'verify17-results.json').write_text(txt, encoding='utf-8')
    QA.mkdir(parents=True, exist_ok=True)
    (QA / 'verify17-results.json').write_text(txt, encoding='utf-8')
    print('RESULT', 'PASS' if passed == len(results) else 'FAIL')
    return 0 if passed == len(results) else 1


if __name__ == '__main__':
    sys.exit(run())
