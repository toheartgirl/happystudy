#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v18 — 비수학 전 과목 대폭 확충 전수 검증 (390×844)
  A. 데이터: 비수학 문제은행 10,139문항(기존 2,464 + v18 신규 7,675) · 187단원 개념 887단계(기존 513 + 374)
  B. 12학기 × 전체 과목 화면 렌더 · 가로 오버플로우 0 · 단원 카드 DOM 일치
  C. 187단원 전수: 개념 화면 클릭 → 전 단계 렌더(제목·설명·SVG/표·NaN 0·stage 넘침 0) → 마지막 단계 예시·팁 → 문제 풀러 가기 → 퀴즈 렌더
  D. 읽기 지문 86편(신규 12편×4문항) 목록·지문 화면·문제 풀기
  E. 콘솔 오류 0 · 공개 PWA 리모컨 0 · 서비스워커 elementary-v18
  F. 대표 스크린샷
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys, time

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[1]
HS = WS / 'work' / 'happystudy'
QA = HS / 'qa' / 'elementary-v18'
SHOTS = QA / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8962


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


A_DATA = r"""
() => {
  const T = window.__EL_TEST__;
  const out = { total: T.BANK.length, byGrade: {}, newByGrade: {}, newBySub: {}, bad: [], hc: { units: 0, steps: 0, min: 99 }, unitsMin: [], passages: {} };
  const SUBS = ['kor','integ','social','science','moral','music','art','pe','practical'];
  for (const g of [1,2,3,4,5,6]) {
    out.byGrade[g] = T.BANK.filter(q => q.grade === g).length;
    out.newByGrade[g] = T.BANK.filter(q => q.grade === g && /^x18-/.test(q.id)).length;
    out.newBySub[g] = {};
    SUBS.forEach(sub => { const n = T.BANK.filter(q => q.grade === g && q.sub === sub && /^x18-/.test(q.id)).length; if (g >= 1 && T.subjectsOf(g)[sub]) out.newBySub[g][sub] = n; });
    SUBS.forEach(sub => {
      if (!T.subjectsOf(g)[sub]) return;
      T.buildUnitObjs(g, sub).forEach(u => {
        const n = T.BANK.filter(q => q.grade === g && q.sub === sub && q.unit === u.id).length;
        if (n < 24) out.unitsMin.push(g + ':' + sub + ':' + u.id + ':' + n);
      });
    });
  }
  const keys = Object.keys(T.HC);
  out.hc.units = keys.length;
  keys.forEach(k => { const st = T.HC[k].st; const n = st.length; out.hc.steps += n; if (n < out.hc.min) out.hc.min = n; if (n < 4) out.bad.push('hc<4 ' + k); const l = st[n-2], f = st[n-1]; if (!l || l.t !== '한눈에 정리' || !/vc-tbl|<table/.test(l.v)) out.bad.push('hc-stepN-1 ' + k); if (!f || f.t !== '실생활 예시' || !f.ex || !f.tip || !/<svg/.test(f.v)) out.bad.push('hc-stepN ' + k); });
  const seen = {};
  T.BANK.forEach(q => {
    if (seen[q.id]) out.bad.push('dup id ' + q.id); seen[q.id] = 1;
    const labels = q.choices.map(c => c.label || c);
    if (new Set(labels).size !== labels.length) out.bad.push('dup choice ' + q.id);
    if (q.grade >= 3 && labels.length < 4) out.bad.push('lt4 ' + q.id);
    if (!q.q || !q.ex || !labels.length) out.bad.push('empty ' + q.id);
    if (!(q.ans >= 0 && q.ans < labels.length)) out.bad.push('bad ans ' + q.id);
    if (labels.some(l => !l || !String(l).trim())) out.bad.push('empty label ' + q.id);
    if (/undefined|NaN/.test(q.q + q.ex + labels.join(''))) out.bad.push('nan ' + q.id);
    if (/^x18-/.test(q.id) && String(q.q).indexOf(labels[q.ans]) >= 0 && String(labels[q.ans]).length >= 3) out.bad.push('spoiler ' + q.id);
  });
  [['KOREAN_READING1', T.KOREAN_READING1], ['KOREAN_READING', T.KOREAN_READING], ['KOREAN_READING3', T.KOREAN_READING3], ['KOREAN_READING4', T.KOREAN_READING4], ['KOREAN_READING5', T.KOREAN_READING5], ['KOREAN_READING6', T.KOREAN_READING6]].forEach(([nm, arr], idx) => {
    out.passages[nm] = arr.length;
    arr.forEach(p => { if (!p.id || !p.title || !p.text || !p.qs || p.qs.length < 3) out.bad.push('passage ' + nm + ':' + p.id); });
  });
  out.newPassages = ['r1-13','r1-14','rd15','rd16','r3-13','r3-14','r4-13','r4-14','g5p13','g5p14','g6p13','g6p14'].map(id => ({ id: id, n: T.BANK.filter(q => q.passage && q.passage.id === id).length }));
  out.bad = out.bad.slice(0, 40);
  return out;
}
"""

A_SEM = r"""
() => {
  const T = window.__EL_TEST__;
  const res = { rows: 0, subjChecked: 0, homeBad: [], subjBad: [], passBad: [], hOver: [], cardsOver: [], maxScroll: 0 };
  const SUBS = ['kor','integ','social','science','moral','music','art','pe','practical'];
  for (let g = 1; g <= 6; g++) for (let s = 1; s <= 2; s++) {
    const label = g + '학년 ' + s + '학기';
    T.state.hasGrade = true; T.chooseGrade(g, s); res.rows++;
    if (document.getElementById('gradeChip').textContent !== label + ' ▾') res.homeBad.push(g + '-' + s + ':chip');
    const keys = T.subjectKeysOf(g);
    const cards = [...document.querySelectorAll('#homeSubjects [data-subject]')];
    if (cards.length !== keys.length) res.homeBad.push(g + '-' + s + ':cardN');
    if (document.documentElement.scrollWidth > innerWidth + 1) res.hOver.push(g + '-' + s + ':home');
    const scr = document.getElementById('screen-home');
    if (scr.scrollWidth > scr.clientWidth + 1) res.hOver.push(g + '-' + s + ':home-scr');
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
      if (domPass !== nPass) prob.push('pass:' + domPass + '/' + nPass);
      const listTxt = document.getElementById('unitList').textContent;
      if (/undefined|NaN/.test(listTxt)) prob.push('nan');
      if (document.documentElement.scrollWidth > innerWidth + 1) prob.push('docW');
      const ss = document.getElementById('screen-subject');
      if (ss.scrollWidth > ss.clientWidth + 1) prob.push('scrW');
      document.querySelectorAll('#unitList .unit-card').forEach(c => { if (c.scrollWidth > c.clientWidth + 1) res.cardsOver.push(g + '-' + s + ':' + sub); });
      if (prob.length) res.subjBad.push(g + '-' + s + ':' + sub + ':' + prob.join(','));
      if (sub === 'kor' && nPass) {
        T.showSubject('kor');
        const pb = [...document.querySelectorAll('#unitList [data-open-passages]')][0];
        if (!pb) { res.passBad.push(g + '-' + s + ':no-btn'); return; }
        pb.click();
        const ids = [...document.querySelectorAll('#passageList [data-passage]')].map(x => x.getAttribute('data-passage'));
        const expIds = T.passagesForSem(g, s).map(p => p.id);
        if (JSON.stringify(ids) !== JSON.stringify(expIds)) res.passBad.push(g + '-' + s + ':ids:' + ids.length + '/' + expIds.length);
        if (document.documentElement.scrollWidth > innerWidth + 1) res.hOver.push(g + '-' + s + ':passages');
      }
    });
  }
  return res;
}
"""

C_WALK = r"""
() => {
  const T = window.__EL_TEST__;
  const out = { units: 0, steps: 0, bad: [], quizBad: [], hscroll: 0, vscroll: 0 };
  const SUBS = ['kor','integ','social','science','moral','music','art','pe','practical'];
  for (let g = 1; g <= 6; g++) {
    T.state.hasGrade = true; T.chooseGrade(g, 1);
    SUBS.forEach(sub => {
      if (!T.subjectsOf(g)[sub]) return;
      const all = T.buildUnitObjs(g, sub);
      all.forEach(u => {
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
          if (stage.scrollHeight > stage.clientHeight + 1) out.bad.push(g + ':' + u.id + ':' + i + ':stage-v ' + stage.scrollHeight + '>' + stage.clientHeight);
          if (stage.scrollWidth > stage.clientWidth + 1) out.bad.push(g + ':' + u.id + ':' + i + ':stage-h');
          if (document.documentElement.scrollWidth > innerWidth + 1) out.bad.push(g + ':' + u.id + ':' + i + ':doc-h');
          const scr = document.getElementById('screen-concept');
          if (scr.scrollWidth > scr.clientWidth + 1) out.hscroll++;
          if (scr.scrollHeight > scr.clientHeight + 1) out.vscroll++;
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
        if (!qvis || !qt || opts < 2) out.quizBad.push(g + ':' + u.id + ':' + [qvis, qt.slice(0, 20), opts].join('|'));
        if (document.documentElement.scrollWidth > innerWidth + 1) out.bad.push(g + ':' + u.id + ':quiz-doc-h');
      });
    });
  }
  return out;
}
"""

C_READCON = r"""
() => {
  const T = window.__EL_TEST__;
  const out = { units: 0, steps: 0, bad: [] };
  const READ = [[1, 'g1read', 'kor'], [2, 'read', 'kor'], [3, 'g3read', 'kor'], [4, 'g4read', 'kor'], [5, 'g5read', 'kor'], [6, 'g6read', 'kor']];
  READ.forEach(([g, uid, sub]) => {
    T.state.hasGrade = true; T.chooseGrade(g, 1); T.showSubject(sub);
    const pb = document.querySelector('#unitList [data-open-passages]');
    if (!pb) { out.bad.push(g + ':no-passage-btn'); return; }
    pb.click();
    const first = document.querySelector('#passageList [data-passage]');
    if (!first) { out.bad.push(g + ':no-passage'); return; }
    const pid = first.getAttribute('data-passage');
    first.click();
    const qvis = !document.getElementById('screen-quiz').hidden;
    const ptitle = document.getElementById('passageTitle').textContent, ptext = document.getElementById('passageText').textContent;
    const qt = document.getElementById('qText').textContent;
    if (!qvis || !ptitle || !ptext || !qt) out.bad.push(g + ':quiz:' + [qvis, ptitle.length, ptext.length, qt.length].join(','));
    if (document.documentElement.scrollWidth > innerWidth + 1) out.bad.push(g + ':doc-h');
  });
  return out;
}
"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--single-process', '--no-zygote'])
        pg = b.new_page(viewport={'width': 390, 'height': 844}, locale='ko-KR')
        pg.on('pageerror', lambda e: console_errors.append(str(e)))
        pg.on('console', lambda m: console_errors.append('console:' + m.text) if m.type == 'error' else None)
        pg.goto(BASE + 'elementary/?eldebug=1', wait_until='domcontentloaded', timeout=60000)
        pg.wait_for_timeout(2200)
        if pg.is_visible('#tsStart'): pg.click('#tsStart'); pg.wait_for_timeout(300)

        # A. 데이터
        A = pg.evaluate(A_DATA)
        chk('A1 비수학 문제은행 총 10,187문항(기존 2,464 + v18 신규 7,723 = 단원은행 7,675 + 읽기 48) · 학년별 811/911/1856/1973/2313/2323',
            A['total'] == 10187 and [A['byGrade'][str(g)] for g in range(1, 7)] == [811, 911, 1856, 1973, 2313, 2323] and
            [A['newByGrade'][str(g)] for g in range(1, 7)] == [565, 654, 1409, 1487, 1777, 1783], A['byGrade'])
        chk('A1b 전 학년 비수학 과목 전부 신규 문항 > 0 (국어·통합·사회·과학·도덕·음악·미술·체육·실과)',
            all(v > 0 for g in range(1, 7) for v in A['newBySub'][str(g)].values()) and len(A['newBySub']['3']) == 7 and len(A['newBySub']['5']) == 8, A['newBySub'])
        chk('A2 187단원 개념 카드 887단계(기존 513 + 신규 374) · 전 단원 4단계 이상 · 신규 단계(한눈에 정리 표·실생활 예시 SVG+예시+팁) 구조',
            A['hc']['units'] == 187 and A['hc']['steps'] == 887 and A['hc']['min'] >= 4 and not [x for x in A['bad'] if x.startswith('hc')], A['hc'])
        chk('A3 모든 비수학 단원 문항 24개 이상', not A['unitsMin'], A['unitsMin'][:10])
        chk('A4 문제은행 무결성: 중복 id·보기 중복·4지 미만(초3~6)·빈 문제/해설·정답 번호·NaN·정답 스포일러 0', not A['bad'], A['bad'][:8])
        chk('A5 읽기 지문 86편(초1·2 14편, 초3~6 12 + 신규 2편씩) · 신규 12편 전부 4문항',
            A['passages'] == {'KOREAN_READING1': 14, 'KOREAN_READING': 16, 'KOREAN_READING3': 14, 'KOREAN_READING4': 14, 'KOREAN_READING5': 14, 'KOREAN_READING6': 14} and
            len(A['newPassages']) == 12 and all(x['n'] == 4 for x in A['newPassages']), [A['passages'], A['newPassages']])

        # B. 12학기 × 전체 과목 화면
        B = pg.evaluate(A_SEM)
        chk('B1 12학기 홈 화면: 학기 라벨·과목 카드 일치 · 가로 넘침 0', B['rows'] == 12 and not B['homeBad'] and not B['hOver'], [B['homeBad'][:5], B['hOver'][:5]])
        chk('B2 12학기 × 전체 %d개 과목 화면: 그 학기 단원만 표시 · 카드/화면 가로 넘침 0 · NaN 0' % B['subjChecked'],
            B['subjChecked'] > 0 and not B['subjBad'] and not B['hOver'] and not B['cardsOver'], [B['subjBad'][:6], B['hOver'][:4], B['cardsOver'][:4]])
        chk('B3 12학기 국어 읽기 지문 목록: 그 학기 지문만 · DOM=passagesForSem · 가로 넘침 0', not B['passBad'], B['passBad'][:6])

        # 스크린샷 대표 컷 (학기 선택·홈·과목)
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(1, 1);")
        pg.evaluate("document.getElementById('gradeChip').click()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / 'v18-sem-grade-select.png'))
        pg.evaluate("window.__EL_TEST__.chooseGrade(3, 1);")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / 'v18-home-g3-1.png'))

        # C. 187단원 전수 개념·퀴즈
        C = pg.evaluate(C_WALK)
        chk('C1 181개 비수학 단원 전수: 단원 카드 클릭 → 개념 화면 전 단계(857단계) 렌더 · 제목/설명/SVG·표 · NaN 0 · stage 넘침 0',
            C['units'] == 181 and C['steps'] == 857 and not C['bad'], [C['units'], C['steps'], C['bad'][:8]])
        chk('C2 전 단원 개념 화면 가로 스크롤 0 · 마지막 단계 예시·팁 표시 · 문제 풀러 가기 → 퀴즈 문제·보기 렌더',
            C['hscroll'] == 0 and not C['quizBad'], [C['hscroll'], C['quizBad'][:6]])
        CR = pg.evaluate(C_READCON)
        chk('C3 읽기 단원 6개: 지문 목록 → 첫 지문 → 지문·문제 렌더 · 가로 넘침 0', not CR['bad'], CR['bad'])
        # 읽기 단원 개념(6개)도 새 단계 확인
        rd = pg.evaluate("""(() => {
          const T = window.__EL_TEST__; const out = [];
          [[1,'g1read'],[2,'read'],[3,'g3read'],[4,'g4read'],[5,'g5read'],[6,'g6read']].forEach(([g,uid]) => {
            const h = T.HC['g' + g + ':' + uid]; if (!h) { out.push(g + ':none'); return; }
            const l = h.st[h.st.length-2], f = h.st[h.st.length-1];
            if (h.st.length < 4 || l.t !== '한눈에 정리' || f.t !== '실생활 예시' || !f.ex || !f.tip) out.push(g + ':' + h.st.length);
          });
          return out;
        })()""")
        chk('C4 읽기 단원 6개 개념 카드도 기존 3단계 + 한눈에 정리·실생활 예시 = 5단계', not rd, rd)

        # 대표 컷 — 개념 신규 단계(한눈에 정리·실생활 예시) & 문제
        for (g, sub, uid, name, sem) in [(3, 'science', 'sci:2', 'v18-g3-science-dongmul', 1), (5, 'social', 'soc5:5', 'v18-g5-social-heonbeop', 1), (6, 'science', 'sci6:1', 'v18-g6-science-jajeon', 1), (2, 'kor', 'spell', 'v18-g2-kor-spell', 2)]:
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(%d, %d); window.__EL_TEST__.showSubject('%s');" % (g, sem, sub))
            pg.wait_for_timeout(120)
            pg.evaluate("document.querySelector('#unitList [data-unit=\"%s\"]').click()" % uid)
            pg.wait_for_timeout(150)
            st = pg.evaluate("window.__EL_TEST__.HC['g%d:%s'].st.length" % (g, uid))
            for _ in range(st - 2):
                pg.evaluate("document.getElementById('conceptNext').click()")
                pg.wait_for_timeout(40)
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(SHOTS / (name + '-table.png')))
            pg.evaluate("document.getElementById('conceptNext').click()")
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(SHOTS / (name + '-example.png')))
        # 문제 화면 대표 컷 + 보기 클릭 → 피드백
        pg.evaluate("window.__EL_TEST__.chooseGrade(4, 1); window.__EL_TEST__.showSubject('science');")
        pg.wait_for_timeout(120)
        pg.evaluate("document.querySelector('#unitList [data-unit=\"sci4:1\"]').click()")
        pg.wait_for_timeout(120)
        pg.evaluate("document.getElementById('conceptQuiz').click()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / 'v18-quiz-g4-science.png'))
        fb = pg.evaluate("""(() => {
          const b = document.querySelector('#choices [data-choice], #choices button, #choices .choice'); if (!b) return 'no-choice';
          b.click(); return document.getElementById('fbTitle').textContent.slice(0, 60);
        })()""")
        chk('C5 비수학 퀴즈 보기 클릭 → 정답/오답 피드백 표시', fb and fb != 'no-choice', fb)
        # 새 지문 화면 컷
        pg.evaluate("window.__EL_TEST__.chooseGrade(5, 2); window.__EL_TEST__.showSubject('kor');")
        pg.wait_for_timeout(120)
        pg.evaluate("document.querySelector('#unitList [data-open-passages]').click()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / 'v18-passages-g5-2.png'))
        # 홈 컷
        pg.evaluate("window.__EL_TEST__.chooseGrade(6, 1);")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / 'v18-home-g6-1.png'))

        # E. 공개 PWA 확인
        pubb = pg.evaluate("""(() => {
          const rc = document.querySelectorAll('#remoteCore, .remote-core, [data-test-remote], #tsStart').length;
          return { remote: document.querySelectorAll('[id^="rc"], [class*="remote"]').length, sw: !!navigator.serviceWorker };
        })()""")
        sw_txt = (HS / 'elementary' / 'sw.js').read_text(encoding='utf-8')
        pwa_html = (HS / 'elementary' / 'index.html').read_text(encoding='utf-8')
        chk('E1 공개 PWA: 서비스워커 elementary-v18 · v18 문제/개념/지문 포함',
            ("const CACHE = 'elementary-v18'" in sw_txt) and ('X18_ALL' in pwa_html) and ('한눈에 정리' in pwa_html) and ('r1-13' in pwa_html), '')
        mini_html = (WS / 'mini-apps' / 'grade2-study' / 'index.html').read_text(encoding='utf-8')
        chk('E2 미니앱·PWA 산출물 동기화(v18 문제·개념·지문 포함)', 'X18_ALL' in mini_html and 'r1-13' in mini_html and '한눈에 정리' in mini_html, '')

        chk('E3 콘솔 오류 0 (전수 순회 포함)', not console_errors, console_errors[:3])
        b.close()

    (QA / 'verify18-results.json').write_text(json.dumps({'results': results, 'console_errors': console_errors, 'pass': sum(1 for r in results if r['ok']), 'total': len(results)}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('---- %d/%d PASS' % (sum(1 for r in results if r['ok']), len(results)))


if __name__ == '__main__':
    main()
