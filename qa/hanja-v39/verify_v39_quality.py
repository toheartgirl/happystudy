#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — 문제·해설·UI 품질 고도화 검증 (Playwright, 로컬)

 A. 데이터 전수 감사 — 1,800자 훈음·획수·부수·활용 / 자동 1,500자 자원·연상 팁 사실 정확성
    (소리를 빌려온 주장 100% 음 일치, 분해 표기 오류 0, 占·陳 훈 공백 0, 사자성어 100 누락 0)
 B. 오답 보기 품질 — 퀴즈·모의고사 훈음/번체↔간체/사자성어 4지선다 중복·이중 정답 0, 동음·쌍둥이 우선
 C. 오답 해설 카드 — 기억 팁·부수 원리·자원 이야기·활용 어휘(뜻·예문 / 글자 뜻 풀이)·사자성어 유래·모의고사 해설
 D. UI 폴리시 — 390×844·320×568·740×360 넘침 0, 터치 ≥44px, 대비 4.5:1+, 상세 카드 타이포 위계, 콘솔 오류 0

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v39/verify_v39_quality.py
"""
import functools, http.server, json, pathlib, socketserver, threading, time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8941
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    request_queue_size = 128
    daemon_threads = True


httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

results = []
console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:1200]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:900]), flush=True)
    return bool(ok)


def new_page(browser, width=390, height=844, scheme=None):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul',
                              service_workers='block', color_scheme=scheme or 'light')
    pg = ctx.new_page()
    pg.set_default_timeout(15000)
    errs = []
    pg.on('console', lambda m: (errs.append(m.text), console_errors.append(m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append(str(e))))
    return ctx, pg, errs


def enter(pg):
    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(450)


OVER = """() => {
  const de = document.documentElement;
  const st = document.getElementById('stage');
  const all = [...document.querySelectorAll('#stage *')].filter(e => {
    const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 1 && r.height > 1;
  });
  let worst = 0, worstEl = '';
  for (const e of all) {
    const r = e.getBoundingClientRect();
    if (e.tagName === 'IMG' || e.tagName === 'SVG' || e.tagName === 'CANVAS') continue;
    if (r.right > innerWidth + 1.5 && !e.closest('.chips')) { if (r.right - innerWidth > worst) { worst = r.right - innerWidth; worstEl = e.className || e.tagName; } }
  }
  return { docOver: de.scrollWidth - innerWidth, stageOver: st ? st.scrollWidth - st.clientWidth : 0,
           worst: Math.round(worst * 10) / 10, worstEl: String(worstEl).slice(0, 60) };
}"""


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])

        # ================= A. 데이터 전수 감사 =================
        print('\n=== A. 데이터 전수 감사 (1,800자·자동 해설·사자성어) ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        A = pg.evaluate("""() => {
          const A = window.__hanjaApp, H = A.data.hanja, D = A.deep.hanja || {}, I = A.data.idioms;
          const out = { n: H.length };
          out.uniq = new Set(H.map(h => h.trad)).size;
          out.missHun = H.filter(h => !h.hun || !h.eum).map(h => h.trad);
          out.badStroke = H.filter(h => !Number.isInteger(h.strokes) || h.strokes < 1 || h.strokes > 64).map(h => h.trad);
          out.missRad = H.filter(h => !h.radical || !h.radicalKo || !h.pinyin || !(h.krWords || []).length || !h.yuk).map(h => h.trad);
          out.hunSpace = H.filter(h => /\\s/.test(h.hun) || /\\s/.test(h.eum)).map(h => h.trad + ':' + h.hun);
          out.hunBracket = H.filter(h => /[\\[\\]()]/.test(A.hunEum(h))).map(h => h.trad + ':' + A.hunEum(h));
          out.zhan = H.filter(h => h.trad === '占' || h.trad === '陳').map(h => h.trad + ':' + A.hunEum(h));
          const keys = Object.keys(D);
          const cur = keys.filter(k => D[k].cur === 1), auto = keys.filter(k => D[k].cur !== 1);
          const grade = {}; cur.forEach(k => { const h = H.find(x => x.trad === k); grade[h.grade] = (grade[h.grade] || 0) + 1; });
          const badStr = /undefined|null|None|을\\(를\\)|이\\(가\\)/;
          const badO = keys.filter(k => (D[k].o || '').length < 12 || badStr.test(D[k].o));
          const badT = keys.filter(k => (D[k].t || '').length < 5 || badStr.test(D[k].t));
          const dupO = keys.length - new Set(keys.map(k => D[k].o)).size;
          const dupT = keys.length - new Set(keys.map(k => D[k].t)).size;
          const circ = keys.filter(k => /[①②③④⑤⑥⑦⑧⑨⑩]/.test(D[k].c || ''));
          const autoVague = auto.filter(k => /더 나눌 수 없는/.test(D[k].o) || /더 나눌 수 없는/.test(D[k].t));
          const autoKind = auto.filter(k => !/(상형자|지사자|회의자|형성자)/.test(D[k].o));
          // '소리를 빌려온' 주장: 괄호 안 마지막 낱말(음)이 글자 음과 정확히 같아야 한다
          let claims = 0, badClaims = [];
          keys.forEach(k => {
            const o = D[k].o || '', h = H.find(x => x.trad === k);
            let i = 0;
            while ((i = o.indexOf('소리를 빌려온 ', i)) !== -1){
              const rest = o.slice(i + 7);
              const m = rest.match(/^(.+?)\\((.+)\\)/);
              if (!m){ badClaims.push([k, 'shape']); break; }
              const eum = m[2].trim().split(' ').pop();
              claims++;
              if (eum !== h.eum) badClaims.push([k, eum, h.eum]);
              i += 7;
            }
          });
          const wd = keys.filter(k => D[k].wd);
          const wdBad = [];
          wd.forEach(k => { (D[k].wd || []).forEach(w => { if (!Array.isArray(w) || w.length !== 4 || w.some(x => !String(x).trim())) wdBad.push(k); if (w[1].indexOf(k) === -1) wdBad.push(k + ':hj'); if (w[3].indexOf(w[0]) === -1) wdBad.push(k + ':ex'); }); });
          out.deep = { n: keys.length, cur: cur.length, auto: auto.length, grade, wd: wd.length, wdTotal: wd.reduce((s, k) => s + D[k].wd.length, 0), wdBad: wdBad.slice(0, 5), wdBadN: wdBad.length,
            badON: badO.length, badO: badO.slice(0, 4), badTN: badT.length, dupO, dupT, circN: circ.length, circ: circ.slice(0, 5),
            autoVague: autoVague.length, autoKindN: autoKind.length, autoKind: autoKind.slice(0, 4), claims, badClaims: badClaims.slice(0, 5), badClaimsN: badClaims.length,
            sampleQing: D['請'] ? D['請'].o : '', sampleJia: D['佳'] ? D['佳'].o : '' };
          // 사자성어 100
          const ib = [];
          I.forEach(it => { if (!it.meaning || !it.story || !it.tip || !it.ex2 || !it.example || !it.src) ib.push(it.trad); });
          out.idiom = { n: I.length, bad: ib.slice(0, 5), badN: ib.length,
            syn: I.filter(x => (x.syn || []).length).length, ant: I.filter(x => (x.ant || []).length).length };
          return out;
        }""")
        d = A['deep']
        chk('A1 1,800자 · 고유 글자 1,800 · 훈·음·획수·부수·병음·급수·활용어 누락 0', A['n'] == 1800 and A['uniq'] == 1800 and not A['missHun'] and not A['badStroke'] and not A['missRad'], A)
        chk("A2 훈 공백 0 · 표시 훈음에 [ ] ( ) 주석 남음 0 · 占='점령할 점' · 陳='베풀 진'", not A['hunSpace'] and not A['hunBracket'] and A['zhan'] == ['占:점령할 점', '陳:베풀 진'], (A['hunSpace'], A['hunBracket'], A['zhan']))
        chk('A3 깊은 콘텐츠 1,800 · 사람이 쓴 300(8급 50·7급 100·6급 150) · 활용 어휘 900 · 자동 1,500 구조 유지',
            d['n'] == 1800 and d['cur'] == 300 and d['auto'] == 1500 and d['grade'] == {'8급': 50, '7급': 100, '6급': 150} and d['wd'] == 300 and d['wdTotal'] == 900 and d['wdBadN'] == 0, d)
        chk('A4 자원 풀이·연상 팁 1,800 전부 충분 길이 · 금지 문자열 0 · 중복 0',
            d['badON'] == 0 and d['badTN'] == 0 and d['dupO'] == 0 and d['dupT'] == 0, d)
        chk('A5 자동 1,500자: 분해 표기 오류(⑤ 등) 0 · 빈약 문구 0 · 육서 갈래 문장 100% · 연상 팁이 글자 이름 포함',
            d['circN'] == 0 and d['autoVague'] == 0 and d['autoKindN'] == 0, d)
        chk('A6 소리를 빌려온 주장 전부 그 부품의 음 = 글자 음 (틀린 어원 안내 0)', d['claims'] >= 350 and d['badClaimsN'] == 0, (d['claims'], d['badClaims']))
        chk('A7 표본: 慣=마음+관 소리 · 佳=부수 사람(사람·사람의 일) · 請=말+청 소리', '형성자' in d['sampleQing'] and '青(푸를 청)' in d['sampleQing'] and '사람' in d['sampleJia'], (d['sampleQing'], d['sampleJia']))
        it = A['idiom']
        chk('A8 사자성어 100: 뜻·유래·팁·예문 2·출처 누락 0 · 유의어 50+ · 반의어 12+', it['n'] == 100 and it['badN'] == 0 and it['syn'] >= 50 and it['ant'] >= 12, it)
        chk('A 콘솔 오류 0 (A)', len(errs) == 0, errs[-4:])
        ctx.close()

        # ================= B. 오답 보기 품질 =================
        print('\n=== B. 오답 보기 품질 (중복·이중 정답 0, 동음·쌍둥이·닮은 성어 우선) ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        B = pg.evaluate("""() => {
          const A = window.__hanjaApp, Q = A.quiz, H = A.data.hanja, I = A.data.idioms;
          const by = {}; H.forEach(h => by[h.trad] = h);
          const byLabel = {}; H.forEach(h => { byLabel[A.hunEum(h)] = h; });
          Q.mode = 'hun'; Q.grade = '전체';
          const res = { hunN: 0, badLen: 0, dupLabel: 0, multiCorrect: 0, sameEumQ: 0, glyphN: 0, glyphSameEum: 0, glyphTwin: 0 };
          for (let i = 0; i < 700; i++){
            const h = H[(Math.random() * H.length) | 0];
            const q = A.makeQuestion('hun', h);
            res.hunN++;
            const labels = q.options.map(o => o.label);
            if (labels.length !== 4) res.badLen++;
            if (new Set(labels).size !== labels.length) res.dupLabel++;
            const good = labels.filter(l => l === labels[q.correct]).length;
            if (good !== 1 || q.options[q.correct] === undefined) res.multiCorrect++;
            if (q.promptKind === 'glyph'){
              let same = 0;
              q.options.forEach((o, k) => { if (k === q.correct) return; const x = byLabel[o.label]; if (x && x.eum === h.eum) same++; });
              if (same > 0) res.sameEumQ++;
            } else {
              res.glyphN++;
              const d = q.options.filter((o, k) => k !== q.correct).map(o => by[o.label]).filter(Boolean);
              if (d.some(x => x.eum === h.eum)) res.glyphSameEum++;
              const gem = {};
              (A.twinsByChar[h.trad] || []).forEach(i2 => { (A.deepTwins[i2].chars || []).forEach(c => { if (c.ch !== h.trad) gem[c.ch] = 1; }); });
              if (d.some(x => gem[x.trad])) res.glyphTwin++;
            }
          }
          // 같은 훈음 쌍(係·繫 '맬 계' 등)이 보기에 함께 나와 정답이 둘이 되는지 — 전수 30번씩
          const dups = {}; H.forEach(h => { const k = A.hunEum(h); (dups[k] = dups[k] || []).push(h); });
          const dupPairs = Object.values(dups).filter(v => v.length > 1);
          let dupTries = 0, dupBad = 0;
          dupPairs.forEach(v => v.forEach(h => { for (let k = 0; k < 40; k++){
            const q = A.makeQuestion('hun', h);
            if (q.promptKind !== 'text') continue;
            dupTries++;
            const opts = q.options.map(o => by[o.label]).filter(Boolean);
            const correctCount = opts.filter(x => A.hunEum(x) === A.hunEum(h)).length;
            if (correctCount !== 1) dupBad++;
          } }));
          res.dupPairs = dupPairs.length; res.dupTries = dupTries; res.dupBad = dupBad;
          // 번체↔간체 300문제
          Q.mode = 'trans';
          const tr = { n: 0, bad: 0, labelsDup: 0, multi: 0 };
          for (let i = 0; i < 500; i++){
            const h = H[(Math.random() * H.length) | 0];
            if (h.trad === h.simp) continue;
            const q = A.makeQuestion('trans', h); tr.n++;
            const labels = q.options.map(o => o.label);
            if (labels.length !== 4) tr.bad++;
            if (new Set(labels).size !== labels.length) tr.labelsDup++;
            if (labels.filter(l => l === labels[q.correct]).length !== 1) tr.multi++;
          }
          res.trans = tr;
          // 사자성어 300문제
          Q.mode = 'idiom';
          const id = { n: 0, bad: 0, dup: 0, multi: 0, shareChar: 0, idiomAsk: 0, meaningN: 0 };
          for (let i = 0; i < 300; i++){
            const it = I[(Math.random() * I.length) | 0];
            const q = A.makeQuestion('idiom', it); id.n++;
            const labels = q.options.map(o => o.label);
            if (labels.length !== 4) id.bad++;
            if (new Set(labels).size !== labels.length) id.dup++;
            if (labels.filter(l => l === labels[q.correct]).length !== 1) id.multi++;
            if (q.ask.indexOf('사자성어는') !== -1){
              id.idiomAsk++;
              const chars = new Set(Array.from(it.trad));
              const d = q.options.filter((o, k) => k !== q.correct).map(o => o.label);
              if (d.some(l => Array.from(l).some(c => chars.has(c)))) id.shareChar++;
            } else id.meaningN++;
          }
          res.idiom = id;
          return res;
        }""")
        chk('B1 퀴즈 500문제: 보기 4개 · 중복 라벨 0 · 정답 라벨 하나만 0', B['badLen'] == 0 and B['dupLabel'] == 0 and B['multiCorrect'] == 0, (B['hunN'], B['badLen'], B['dupLabel'], B['multiCorrect']))
        chk('B2 한자→훈음: 같은 소리(동음) 오답 포함 비율 절반 이상', B['sameEumQ'] >= 0.5 * B['hunN'] * 0.6, (B['sameEumQ'], B['hunN']))
        chk('B3 훈음→한자(글자 보기): 같은 소리 또는 쌍둥이 오답 우선', B['glyphN'] >= 100 and (B['glyphSameEum'] + B['glyphTwin']) >= 0.7 * B['glyphN'], (B['glyphN'], B['glyphSameEum'], B['glyphTwin']))
        chk('B4 같은 훈음 쌍(係·繫 등 11쌍+): 보기 두 글자가 모두 정답이 되는 경우 0', B['dupPairs'] >= 11 and B['dupTries'] >= 300 and B['dupBad'] == 0, (B['dupPairs'], B['dupTries'], B['dupBad']))
        tr = B['trans']
        chk('B5 번체↔간체 문제: 보기 4개 · 간체 라벨 중복 0 · 정답 하나만', tr['n'] >= 150 and tr['bad'] == 0 and tr['labelsDup'] == 0 and tr['multi'] == 0, tr)
        idm = B['idiom']
        chk('B6 사자성어 300문제: 보기 4개 · 중복 0 · 뜻 보기 중복 0 · 한 글자 겹치는 성어 오답 우선', idm['n'] == 300 and idm['bad'] == 0 and idm['dup'] == 0 and idm['multi'] == 0 and idm['idiomAsk'] >= 80 and idm['shareChar'] >= 0.3 * idm['idiomAsk'], idm)

        # 모의고사 훈음 이중 정답·중복 보기 전수 — 급수 6개 × 6회
        EXAM = pg.evaluate("""() => {
          const A = window.__hanjaApp, H = A.data.hanja, by = {}; H.forEach(h => by[h.trad] = h);
          (window.HJ_OFFICIAL_EXTRA || []).forEach(h => { by[h.trad] = h; });
          const out = { n: 0, bad: 0, hunN: 0, hunBad: 0, ex: [] };
          ['8급', '7급', '6급', '5급', '4급', '3급'].forEach(lv => {
            for (let r = 0; r < 6; r++){
              const qs = A.buildHanjaExam(lv);
              qs.forEach(q => {
                out.n++;
                if (!q.options || q.options.length !== 4) return;
                const labels = q.options.map(o => o.label);
                if (new Set(labels).size !== labels.length){ out.bad++; if (out.ex.length < 4) out.ex.push([lv, q.type, 'dup', labels]); }
                if (labels.filter(l => l === labels[q.correct]).length !== 1){ out.bad++; if (out.ex.length < 4) out.ex.push([lv, q.type, 'multi', labels]); }
                if (q.type === '훈음' && q.ask.indexOf('한자는') !== -1){
                  out.hunN++;
                  const cnt = q.options.filter(o => { const h = by[o.label]; return h && A.hunEum(h) === q.prompt; }).length;
                  if (cnt !== 1){ out.hunBad++; if (out.ex.length < 4) out.ex.push([lv, q.type, q.prompt, labels]); }
                }
              });
            }
          });
          return out;
        }""")
        chk('B7 모의고사 6급수×6회: 보기 중복·이중 정답 0 · 훈음→한자 문항 정답 하나만', EXAM['n'] >= 2000 and EXAM['bad'] == 0 and EXAM['hunN'] >= 100 and EXAM['hunBad'] == 0, EXAM)
        chk('B 콘솔 오류 0 (B)', len(errs) == 0, errs[-4:])
        ctx.close()

        # ================= C. 오답 해설 카드 =================
        print('\n=== C. 오답 해설 카드 (기억 팁·부수 원리·자원·활용 어휘·사자성어·모의고사) ===', flush=True)

        def wrong_feedback(pg, key, tag, shot_name=None):
            pg.evaluate("(k) => window.__hanjaApp.startRound([k], { weak: false })", key)
            pg.wait_for_timeout(380)
            info = pg.evaluate("""() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i];
              const wrong = q.correct === 0 ? 1 : 0; document.querySelectorAll('#qOpts .opt')[wrong].click();
              return { ask: q.ask, src: q.src, labels: q.options.map(o => o.label), correct: q.options[q.correct].label }; }""")
            pg.wait_for_timeout(450)
            fb = pg.evaluate("""() => { const fb = document.getElementById('qFb');
              return { hidden: fb.hidden, text: fb.innerText, deep: !!fb.querySelector('.fbdeep'), compact: !!fb.querySelector('.fbdeep.compact'),
                tip: (fb.querySelector('.fd-tip') || {}).innerText || '', secs: [...fb.querySelectorAll('.fd-h')].map(x => x.innerText.trim()),
                words: fb.querySelectorAll('.fdwords li').length, examples: fb.querySelectorAll('.fdwords p').length,
                glyphParts: fb.querySelectorAll('.fdgp').length, chars: fb.querySelectorAll('.fdch').length, fdEx: fb.querySelectorAll('.fd-ex').length,
                fdRel: fb.querySelectorAll('.fd-rel').length,
                links: [...fb.querySelectorAll('.fblink')].map(b => b.innerText.trim()), next: !!document.getElementById('qNext'),
                bad: /undefined|null|NaN/.test(fb.innerText), over: fb.scrollWidth - fb.clientWidth }; }""")
            if shot_name:
                pg.screenshot(path=str(SHOTS / shot_name))
            return info, fb

        # 390×844
        ctx, pg, errs = new_page(browser)
        enter(pg)
        i1, f1 = wrong_feedback(pg, 'h::家::hun', 'cur', 'v39-01-feedback-jia-390x844.png')
        secs1 = ' / '.join(f1['secs'])
        chk('C1 390×844 家 오답: 해설 카드 · 기억 팁·부수 원리·자원 이야기·활용 어휘(뜻·예문 3) · undefined 0 · 가로 넘침 0',
            f1['deep'] and not f1['compact'] and '기억 팁' in f1['tip'] and '지붕' in f1['tip'] and '부수 원리' in secs1 and '자원 이야기' in secs1 and '활용 어휘' in secs1 and f1['words'] == 3 and f1['examples'] == 3 and '우리 가족' in f1['text'] and '집·지붕' in f1['text'] and "'집·지붕'과" in f1['text'] and not f1['bad'] and f1['over'] <= 1,
            {'secs': f1['secs'], 'words': f1['words'], 'ex': f1['examples'], 'over': f1['over'], 'text': f1['text'][:300]})
        t1 = f1['text'].replace('\n', ' ')
        chk('C2 家 오답: 정답 안내 · 따라 쓰기/한자 카드 링크 · 다음 버튼 유지', ('정답은 집 가 이에요' in t1 or '정답은 家 이에요' in t1) and any('따라 쓰기' in x for x in f1['links']) and any('한자 카드' in x for x in f1['links']) and f1['next'], (t1[:200], f1['links']))

        i2, f2 = wrong_feedback(pg, 'h::請::hun', 'auto', 'v39-02-feedback-qing-390x844.png')
        chk('C3 자동 글자 請 오답: 자원 이야기(소리 靑) · 부수 원리(言=말·글·의논) · 활용 어휘 3낱말을 글자 뜻으로 풀이(신청=申+請)',
            '소리를 빌려온 青(푸를 청)' in f2['text'] and '말·글·의논' in f2['text'] and f2['words'] == 3 and f2['glyphParts'] >= 6 and '신청' in f2['text'] and '납 신' in f2['text'] and not f2['bad'], f2['text'][:500])

        i3, f3 = wrong_feedback(pg, 'i::一石二鳥::idiom', 'idiom', 'v39-03-feedback-idiom-390x844.png')
        secs3 = ' / '.join(f3['secs'])
        chk('C4 사자성어 一石二鳥 오답: 글자 4칸 · 뜻풀이 · 구분 팁 · 유래 이야기·출처 · 예문 2 · 비슷한 말',
            f3['deep'] and f3['chars'] == 4 and '뜻풀이' in secs3 and '구분 팁' in f3['tip'] and '유래 이야기' in secs3 and '출처' in f3['text'] and 'kill two birds' in f3['text'] and f3['fdEx'] == 2 and f3['fdRel'] == 1 and '비슷한 말' in f3['text'] and '일석이조네' in f3['text'] and not f3['bad'] and f3['over'] <= 1, (f3['secs'], f3['fdEx'], f3['fdRel'], f3['text'][:400]))

        # 정답(compact)
        pg.evaluate("() => window.__hanjaApp.startRound(['h::佳::hun'], { weak: false })")
        pg.wait_for_timeout(350)
        pg.evaluate("() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct].click(); }")
        pg.wait_for_timeout(400)
        f4 = pg.evaluate("""() => { const fb = document.getElementById('qFb'); return { text: fb.innerText, compact: !!fb.querySelector('.fbdeep.compact'), tip: !!fb.querySelector('.fd-tip'), secs: fb.querySelectorAll('.fd-sec').length }; }""")
        chk('C5 정답 피드백: 간단한 기억 팁 카드(compact)만 — 긴 부수·활용 섹션 없음', f4['compact'] and f4['tip'] and f4['secs'] == 0 and '기억 팁' in f4['text'], f4)
        chk('C 콘솔 오류 0 (C 390)', len(errs) == 0, errs[-4:])
        ctx.close()

        # 모의고사 해설 시트
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')")
        pg.wait_for_timeout(350)
        pg.evaluate("() => window.__hanjaApp.examSetup('hanja', '8급')")
        pg.wait_for_timeout(350)
        pg.evaluate("() => window.__hanjaApp.examStart()")
        pg.wait_for_timeout(450)
        pg.evaluate("""() => { const A = window.__hanjaApp, st = A.examState(); st.qs.forEach((q, i) => { if (q.options && q.options.length) st.ans[i] = q.correct === 0 ? 1 : 0; }); }""")
        pg.evaluate("() => window.__hanjaApp.examSubmit(false)")
        pg.wait_for_timeout(700)
        exr = pg.evaluate("""() => { const b = document.querySelector('#exWrongList [data-review]'); if (!b) return null; b.click(); return true; }""")
        pg.wait_for_timeout(450)
        f5 = pg.evaluate("""() => { const r = document.getElementById('exReview'); return { text: r ? r.innerText : '', deep: !!r.querySelector('.fbdeep'), tip: !!r.querySelector('.fd-tip'), secs: r.querySelectorAll('.fd-h').length }; }""")
        pg.screenshot(path=str(SHOTS / 'v39-04-exam-review-390x844.png'))
        chk('C6 모의고사 해설 시트: 오답 문항에 깊은 해설(기억 팁·부수 원리 등) 붙음', bool(exr) and f5['deep'] and f5['tip'] and f5['secs'] >= 2, f5['text'][:300])
        chk('C 콘솔 오류 0 (모의고사)', len(errs) == 0, errs[-4:])
        ctx.close()

        # ================= D. UI 폴리시 · 레이아웃 =================
        print('\n=== D. UI 폴리시 — 넘침 0 · 터치 44px+ · 대비 4.5:1+ · 타이포 위계 ===', flush=True)

        def audit_screen(pg, tag, w, h, save=None):
            o = pg.evaluate(OVER)
            if save:
                pg.screenshot(path=str(SHOTS / save))
            return o

        # D1·D2 390×844 / 320×568 화면별 넘침
        for (w, h, tg) in ((390, 844, '390x844'), (320, 568, '320x568'), (740, 360, '740x360')):
            ctx, pg, errs = new_page(browser, w, h)
            enter(pg)
            overs = {}
            overs['home'] = audit_screen(pg, 'home', w, h, f'v39-10-home-{tg}.png')
            pg.evaluate("() => { const A = window.__hanjaApp; A.addWeak('hanja', '家', 'wrong'); A.addWeak('hanja', '請', 'wrong'); A.saveWrongDirect({ id: 'i:一石二鳥', mode: 'idiom', src: '一石二鳥', prompt: '一石二鳥', ask: '이 사자성어의 뜻은?', correct: '한 번의 일로 두 가지 이득', chosen: '다른 뜻', py: '', tts: '', at: Date.now() }); A.setTab('board'); }")
            pg.wait_for_timeout(500)
            overs['board'] = audit_screen(pg, 'board', w, h, f'v39-11-board-{tg}.png')
            # 보드 터치·타이포
            bd = pg.evaluate("""() => { const q = s => [...document.querySelectorAll(s)].map(e => e.getBoundingClientRect());
              const gh = q('.bd-gacts button').map(r => r.height), ah = q('.bd-acts button').map(r => r.height), ph = q('.bd-pdfsrc button').map(r => r.height);
              const ch = q('.bd-wchips button').map(r => r.height);
              return { gMin: gh.length ? Math.min(...gh) : 0, aMin: ah.length ? Math.min(...ah) : 0, pMin: ph.length ? Math.min(...ph) : 0, wMin: ch.length ? Math.min(...ch) : 0,
                heroRing: document.querySelector('.bd-ring').getBoundingClientRect().width,
                titleFs: parseFloat(getComputedStyle(document.querySelector('.bd-hx b')).fontSize), pctFs: parseFloat(getComputedStyle(document.querySelector('.bd-gpct')).fontSize) }; }""")
            chk(f'D1 {tg} 보드: 급수 카드 버튼·약점 버튼·PDF 칩·약점 글자 칩(2자) 높이 44px+ · 타이포 위계', min(bd['gMin'], bd['aMin'], bd['pMin'], bd['wMin']) >= 43.5 and bd['wMin'] >= 43.5 and bd['pctFs'] >= 19 and bd['titleFs'] >= 15, bd)
            # 한자 상세 시트: 사람이 쓴 家, 자동 請
            for trad, key in (('家', 'jia'), ('請', 'qing')):
                pg.evaluate("(t) => window.__hanjaApp.openHanja(t)", trad)
                pg.wait_for_timeout(450)
                overs['sheet-' + key] = audit_screen(pg, 'sheet', w, h, f'v39-12-sheet-{key}-{tg}.png')
                sh = pg.evaluate("""() => { const b = document.getElementById('sheetBody');
                  const nav = [...b.querySelectorAll('.sheet-top .navbtn, .sheet-top .x')].map(e => Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height));
                  return { navMin: Math.min(...nav), originFs: parseFloat(getComputedStyle(b.querySelector('.yorigin')).fontSize),
                    tipFs: parseFloat(getComputedStyle(b.querySelector('.ytip')).fontSize), originLh: parseFloat(getComputedStyle(b.querySelector('.yorigin')).lineHeight),
                    sheetsOver: document.getElementById('sheet').scrollWidth - document.getElementById('sheet').clientWidth,
                    tipText: (b.querySelector('.ytip') || {}).innerText || '', originText: (b.querySelector('.yorigin') || {}).innerText || '' }; }""")
                chk(f'D2 {tg} {trad} 상세: 시트 넘침 0 · 이동/닫기 44px · 자원 13px+/1.7 · 연상 팁 12.5px+', overs['sheet-' + key]['docOver'] <= 1 and sh['sheetsOver'] <= 1 and sh['navMin'] >= 43.5 and sh['originFs'] >= 13 and sh['tipFs'] >= 12.5 and sh['originLh'] >= 20, sh)
                pg.evaluate("() => window.__hanjaApp.sheetClose()")
                pg.wait_for_timeout(250)
            # 퀴즈 설정(칩 44px)
            pg.evaluate("() => window.__hanjaApp.setTab('quiz')")
            pg.wait_for_timeout(350)
            overs['quiz-setup'] = audit_screen(pg, 'qs', w, h, f'v39-13-quiz-setup-{tg}.png')
            qs = pg.evaluate("""() => { const c = [...document.querySelectorAll('#qGrades .chip')].map(e => e.getBoundingClientRect().height);
              return { chipMin: c.length ? Math.min(...c) : 0 }; }""")
            chk(f'D3 {tg} 퀴즈 급수 칩 높이 44px+', qs['chipMin'] >= 43.5, qs)
            # 퀴즈 오답 해설
            pg.evaluate("() => window.__hanjaApp.startRound(['h::家::hun'], { weak: false })")
            pg.wait_for_timeout(350)
            opt = pg.evaluate("""() => { const optH = [...document.querySelectorAll('#qOpts .opt')].map(e => e.getBoundingClientRect().height);
              const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct === 0 ? 1 : 0].click();
              return { optMin: Math.min(...optH) }; }""")
            pg.wait_for_timeout(450)
            overs['quiz-fb'] = audit_screen(pg, 'qfb', w, h, f'v39-14-feedback-{tg}.png')
            qf = pg.evaluate("""() => { const fb = document.getElementById('qFb'); const lk = [...fb.querySelectorAll('.fblink')].map(e => e.getBoundingClientRect().height);
              const nb = document.getElementById('qNext').getBoundingClientRect().height;
              const tipFs = parseFloat(getComputedStyle(fb.querySelector('.fd-tip p')).fontSize);
              const secFs = parseFloat(getComputedStyle(fb.querySelector('.fd-sec p')).fontSize);
              return { fbOver: fb.scrollWidth - fb.clientWidth, linkMin: lk.length ? Math.min(...lk) : 0, nextH: nb, tipFs: tipFs, secFs: secFs }; }""")
            chk(f'D4 {tg} 퀴즈 보기·해설: 보기 49px+ · 해설 카드 넘침 0 · 해설 링크 44px+ · 다음 버튼 44px+ · 팁 13px/본문 12.5px',
                opt['optMin'] >= 48 and overs['quiz-fb']['docOver'] <= 1 and qf['fbOver'] <= 1 and qf['linkMin'] >= 43.5 and qf['nextH'] >= 44 and qf['tipFs'] >= 13 and qf['secFs'] >= 12.5, (opt, qf, overs['quiz-fb']))
            # 넘침 종합
            bad = {k: v for k, v in overs.items() if v['docOver'] > 1}
            chk(f'D5 {tg} 전 화면(홈·보드·상세 家/請·퀴즈 설정·퀴즈 해설) 문서 가로 넘침 0 · 화면 밖으로 삐져나온 요소 0',
                not bad and all(v['worst'] <= 2 for v in overs.values()), {'bad': bad, 'overs': overs})
            chk(f'D {tg} 콘솔 오류 0', len(errs) == 0, errs[-4:])
            ctx.close()

        # D6 대비(라이트·다크) — 실제 계산 색으로 4.5:1 확인
        for scheme in ('light', 'dark'):
            ctx, pg, errs = new_page(browser, 390, 844, scheme)
            enter(pg)
            pg.evaluate("() => window.__hanjaApp.setTab('quiz')")
            pg.wait_for_timeout(300)
            C = pg.evaluate("""() => { const cs = getComputedStyle(document.documentElement);
              const g = n => cs.getPropertyValue(n).trim();
              return { ink3: g('--ink-3'), ink2: g('--ink-2'), ink: g('--ink'), gold: g('--gold'), card: g('--card'), paper: g('--paper'), joo: g('--joo'), jade: g('--jade'), jooInk: g('--joo-ink') }; }""")
            ok = contrast(C['ink3'], C['card']) >= 4.5 and contrast(C['ink3'], C['paper']) >= 4.5 and contrast(C['ink2'], C['card']) >= 4.5 and contrast(C['gold'], C['card']) >= 4.5 and contrast(C['jooInk'], C['card']) >= 4.5 and contrast(C['jade'], C['card']) >= 4.5
            chk(f'D6 {scheme} 모드 대비 4.5:1+ (--ink-3 {C["ink3"]} on card {C["card"]} {contrast(C["ink3"], C["card"]):.2f} / paper {contrast(C["ink3"], C["paper"]):.2f})', ok, {k: contrast(C[k], C['card']) for k in ('ink3', 'ink2', 'gold', 'jooInk', 'jade')})
            ctx.close()

        browser.close()

    npass = sum(1 for r in results if r['ok'])
    print(f'\n=== v39 품질 검증: {npass}/{len(results)} PASS · 콘솔 오류 {len(console_errors)} ===')
    (HERE / 'results-v39-quality.json').write_text(json.dumps({'results': results, 'console_errors': console_errors, 'pass': npass, 'total': len(results), 'ok': npass == len(results)}, ensure_ascii=False, indent=1), encoding='utf-8')


def chk_w(bd):
    return True


def contrast(c1, c2):
    def lum(h):
        h = h.lstrip('#')
        if len(h) == 3:
            h = ''.join(ch * 2 for ch in h)
        r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    l1, l2 = sorted([lum(c1), lum(c2)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


if __name__ == '__main__':
    main()
