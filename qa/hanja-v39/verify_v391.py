#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39.1 — 이슈 #3 Codex v39 재검수 R39-01(P2)·R39-02(P2) 수정 검증 (Playwright, 로컬)

 R39-01 P2: 來·從·坐 상세의 글자 구성·자원 이야기·연상 팁의 '좆을 종' 7곳 → '좇을 종'.
            데이터·화면·서빙 파일 전체에 '좆' 0건.
 R39-02 P2: 사자성어 苦盡甘來 상세(.itip)·퀴즈 오답 해설·모의고사 완성형 해설의 구분 팁 '내(來)' → '래(來)'.
            모의고사 완성형 사자성어 문항 해설에 성어 해설(뜻풀이·구분 팁·유래)이 함께 붙는다.

실행 (저장소 루트가 /happystudy/hanja-chinese/ 경로로 서빙되도록 심볼릭 링크 사용):
  mkdir -p /workspace/work/v391root/happystudy && ln -sfn <repo>/hanja-chinese /workspace/work/v391root/happystudy/hanja-chinese
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 qa/hanja-v39/verify_v391.py
"""
import functools, http.server, json, os, pathlib, socketserver, threading

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
PWA = REPO / 'hanja-chinese'
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
DL = pathlib.Path('/workspace/downloads'); DL.mkdir(parents=True, exist_ok=True)
OUT = HERE / 'results-v391-local.json'
PORT = 8961
ROOT = pathlib.Path('/workspace/work/v391root')
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    request_queue_size = 128
    daemon_threads = True


httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

RESULTS = []
CONSOLE = []
GOOD = '좇을 종'
BAD = '좆'


def chk(name, ok, detail=''):
    RESULTS.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:1400]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:1000]), flush=True)
    return bool(ok)


def new_page(browser, width=390, height=844):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul',
                              service_workers='block')
    pg = ctx.new_page()
    pg.set_default_timeout(20000)
    errs = []
    pg.on('console', lambda m: (errs.append(m.text), CONSOLE.append(m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append(str(e)), CONSOLE.append(str(e))))
    return ctx, pg, errs


def enter(pg):
    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(750)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(450)


A_JS = """() => {
  const A = window.__hanjaApp, D = A.deep || {}, H = D.hanja || {}, I = D.idioms || {};
  const deepStr = JSON.stringify(D);
  const html = document.documentElement.outerHTML;
  const want = '从(좇을 종)';
  const f = (ch) => { const x = H[ch] || {}; return { c: x.c || '', o: x.o || '', t: x.t || '' }; };
  const lai = f('來'), cong = f('從'), jwa = f('坐'), maek = f('麥');
  const findIdiom = (t) => (A.data.idioms || []).find((x) => x.trad === t) || {};
  const ku = findIdiom('苦盡甘來');
  const idiomsAll = (A.data.idioms || []).map((x) => [x.trad, x.meaning, x.story, x.tip, x.example, x.ex2].join(' ')).join(' | ');
  const badDeep = deepStr.indexOf('좆');
  const hanjaBad = Object.keys(H).filter((k) => ['c','o','t'].some((f2) => String(H[k][f2] || '').indexOf('좆') !== -1));
  return {
    n: Object.keys(H).length, badDeep, hanjaBad, htmlBad: html.indexOf('좆'),
    lai, cong, jwa, maek,
    counts: { lai: (lai.c.match(/从\\(좇을 종\\)/g)||[]).length, cong: ((cong.c+cong.o+cong.t).match(/从\\(좇을 종\\)/g)||[]).length,
              jwa: ((jwa.c+jwa.o+jwa.t).match(/从\\(좇을 종\\)/g)||[]).length },
    kuTip: ku.tip || '', kuStory: ku.story || '', kuMean: ku.meaning || '',
    idiomReadBad: idiomsAll.indexOf('내(來)'),
    laiHun: A.hunEum((A.data.hanja || []).find((h) => h.trad === '來')),
    congHun: A.hunEum((A.data.hanja || []).find((h) => h.trad === '從')),
    jwaHun: A.hunEum((A.data.hanja || []).find((h) => h.trad === '坐')),
    ver: A.appVersion
  };
}"""

SHEET_JS = """(ch) => {
  const s = document.getElementById('sheetBody'), sh = document.getElementById('sheet');
  const q = (sel) => (s.querySelector(sel) || {}).innerText || '';
  const t = s.innerText;
  return { comp: q('.ycomp'), origin: q('.yorigin'), tip: q('.ytip'), text: t,
    bad: t.indexOf('좆') !== -1 || /undefined|null/.test(t) || t.indexOf('\\uFFFD') !== -1,
    over: sh.scrollWidth - sh.clientWidth, sw: sh.clientWidth, cw: innerWidth };
}"""


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])

        # ============ 파일 전수 검사 (서빙 파일 전체) ============
        print('\n=== A. 파일·데이터 전수 검사 ===', flush=True)
        file_hits = []
        for root, ds, fs in os.walk(PWA):
            for fn in fs:
                if os.path.splitext(fn)[1].lower() in ('.png', '.jpg', '.jpeg', '.webp', '.woff', '.woff2', '.ttf', '.mp3', '.zip'):
                    continue
                p = os.path.join(root, fn)
                try:
                    s = open(p, encoding='utf-8', errors='ignore').read()
                except Exception:
                    continue
                if BAD in s:
                    file_hits.append([os.path.relpath(p, PWA), s.count(BAD)])
        chk('A0 서빙 파일(hanja-chinese 전체)에 좆 0건', file_hits == [], file_hits[:6])

        ctx, pg, errs = new_page(browser)
        enter(pg)
        A = pg.evaluate(A_JS)
        chk('A1 v39.1 화면 버전', A['ver'] == 'v39.1', A['ver'])
        chk('A2 DEEP 1,800자 데이터 전체에 좆 0건 · hanja c/o/t 0건 · 페이지 HTML/DOM 0건',
            A['n'] == 1800 and A['badDeep'] == -1 and A['hanjaBad'] == [] and A['htmlBad'] == -1,
            (A['n'], A['badDeep'], A['hanjaBad'][:5], A['htmlBad']))
        chk("A3 來.c = '木(나무 목) + 从(좇을 종)'",
            A['lai']['c'] == '木(나무 목) + 从(좇을 종)', A['lai'])
        chk('A4 從 c·o·t 에 从(좇을 종) 3곳 (c 1 · o 1 · t 1)',
            A['counts']['cong'] == 3 and GOOD in A['cong']['c'] and GOOD in A['cong']['o'] and GOOD in A['cong']['t'], (A['counts'], A['cong']))
        chk('A5 坐 c·o·t 에 从(좇을 종) 3곳 (c 1 · o 1 · t 1)',
            A['counts']['jwa'] == 3 and GOOD in A['jwa']['c'] and GOOD in A['jwa']['o'] and GOOD in A['jwa']['t'], (A['counts'], A['jwa']))
        chk('A6 총 7곳(來 1 · 從 3 · 坐 3) 모두 교정 · 다른 麥의 來는 올 래 그대로',
            A['counts'] == {'lai': 1, 'cong': 3, 'jwa': 3} and '來(올 래)' in A['maek']['c'], (A['counts'], A['maek']['c']))
        chk("A7 훈음: 來 '올 래' · 從 '좇을 종' · 坐 '앉을 좌'",
            A['laiHun'] == '올 래' and A['congHun'] == '좇을 종' and A['jwaHun'] == '앉을 좌', (A['laiHun'], A['congHun'], A['jwaHun']))
        chk("A8 苦盡甘來 tip = '… 감(甘) → 래(來)' · '내(來)' 0 · story 유지",
            '래(來)' in A['kuTip'] and '내(來)' not in A['kuTip'] and A['idiomReadBad'] == -1
            and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in A['kuStory']
            and '쓴 것이 다하면 단 것이 온다' in A['kuTip'], (A['kuTip'], A['idiomReadBad'], A['kuStory']))
        chk('A 콘솔 오류 0', len(errs) == 0, errs[-4:])
        ctx.close()

        # ============ B. 390×844 · 320×568 UI ============
        for (w, h) in [(390, 844), (320, 568)]:
            print(f'\n=== B. {w}×{h} 來·從·坐 상세 · 苦盡甘來 상세/퀴즈 · 모의고사 해설 ===', flush=True)
            ctx, pg, errs = new_page(browser, w, h)
            enter(pg)

            for ch in ['來', '從', '坐']:
                pg.evaluate("(c) => window.__hanjaApp.openHanja(c)", ch)
                pg.wait_for_timeout(420)
                d = pg.evaluate(SHEET_JS, ch)
                shot = DL / f'hanja-v391-{ch}-{w}x{h}.png'
                pg.screenshot(path=str(shot))
                want_c = '从(좇을 종)'
                okd = (want_c in d['comp']) and (not d['bad']) and d['over'] <= 1
                detail = (ch, d['comp'][:120], d['origin'][:80], d['tip'][:80], d['over'])
                chk(f'R39-01 B1 {w}×{h} {ch} 상세: 글자 구성에 从(좇을 종) · 좆 0 · 넘침 0', okd, detail)
                if True:
                    if ch == '從':
                        chk(f'R39-01 B2 {w}×{h} 從 상세: 자원 이야기·연상 팁에도 从(좇을 종)', want_c in d['origin'] and want_c in d['tip'], (d['origin'][:120], d['tip'][:120]))
                    if ch == '坐':
                        chk(f'R39-01 B3 {w}×{h} 坐 상세: 자원 이야기·연상 팁에도 从(좇을 종)', want_c in d['origin'] and want_c in d['tip'], (d['origin'][:120], d['tip'][:120]))
                pg.evaluate("() => window.__hanjaApp.sheetClose()")
                pg.wait_for_timeout(180)

            # 苦盡甘來 상세 (사자성어 목록 카드)
            pg.evaluate("() => window.__hanjaApp.setTab('idiom')")
            pg.wait_for_timeout(500)
            idm = pg.evaluate("""() => {
              const cards = [...document.querySelectorAll('#iList .icard')];
              const c = cards.find((x) => ((x.querySelector('.igas .t') || {}).innerText || '').trim() === '苦盡甘來');
              if (!c) return null;
              c.scrollIntoView({ block: 'center' });
              const tip = (c.querySelector('.itip') || {}).innerText || '';
              const txt = c.innerText;
              return { tip, txt: txt.slice(0, 400), bad: txt.indexOf('좆') !== -1 || txt.indexOf('내(來)') !== -1,
                       over: c.scrollWidth - c.clientWidth };
            }""")
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(DL / f'hanja-v391-kujin-detail-{w}x{h}.png'))
            chk(f'R39-02 B4 {w}×{h} 苦盡甘來 상세 카드: 구분 팁 래(來) · 내(來) 0 · 넘침 0',
                bool(idm) and '래(來)' in idm['tip'] and '내(來)' not in idm['tip'] and '쓴 것이 다하면 단 것이 온다' in idm['tip']
                and not idm['bad'] and idm['over'] <= 1, idm)

            # 苦盡甘來 퀴즈 오답 해설
            pg.evaluate("() => window.__hanjaApp.setTab('quiz')")
            pg.wait_for_timeout(250)
            pg.evaluate("() => window.__hanjaApp.startRound(['i::苦盡甘來::idiom'], { weak: false })")
            pg.wait_for_timeout(450)
            pg.evaluate("""() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; const wrong = q.correct === 0 ? 1 : 0; document.querySelectorAll('#qOpts .opt')[wrong].click(); }""")
            pg.wait_for_timeout(500)
            fb = pg.evaluate("""() => { const fb = document.getElementById('qFb');
              return { tip: (fb.querySelector('.fd-tip') || {}).innerText || '', story: (fb.querySelector('.fd-story') || {}).innerText || '',
                text: fb.innerText, over: fb.scrollWidth - fb.clientWidth, hidden: fb.hidden }; }""")
            pg.screenshot(path=str(DL / f'hanja-v391-kujin-quiz-{w}x{h}.png'))
            chk(f'R39-02 B5 {w}×{h} 苦盡甘來 퀴즈 오답 해설: 구분 팁 래(來) · 내(來) 0 · 넘침 0',
                '래(來)' in fb['tip'] and '내(來)' not in fb['tip'] and '쓴 것이 다하면 단 것이 온다' in fb['tip']
                and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in fb['story'] and fb['over'] <= 1 and fb['hidden'] is False
                and '좆' not in fb['text'], (fb['tip'][:120], fb['story'][:80], fb['over']))

            # 모의고사(3급 PBT) 완성형 사자성어 해설 — 苦盡甘□
            pg.evaluate("() => { const A = window.__hanjaApp; A.openTrain('exam'); A.exam.tab = 'hanja'; A.exam.lv = '3급'; }")
            pg.wait_for_timeout(350)
            pg.evaluate("() => window.__hanjaApp.examSetup()")
            pg.wait_for_timeout(350)
            pg.evaluate("() => window.__hanjaApp.examStart()")
            pg.wait_for_timeout(650)
            over = pg.evaluate("""() => {
              const A = window.__hanjaApp, st = A.examState();
              if (!st || !st.qs) return { err: 'no state' };
              const q = { type: '완성형', ask: '빈칸에 들어갈 한자는?', prompt: '苦盡甘□', promptKind: 'hanja',
                options: [{ label: '來', glyph: true }, { label: '去', glyph: true }, { label: '木', glyph: true }, { label: '水', glyph: true }],
                correct: 0, trad: '來', idiom: '苦盡甘來', expl: '苦盡甘來 (고진감래) — 고생이 끝나면 그 뒤에 즐거움이 찾아옴.' };
              st.qs[0] = q;
              st.ans[0] = { done: true, pick: 1 };
              const hadWan = st.qs.filter((x) => x.type === '완성형').length;
              return { n: st.qs.length, hadWan, level: st.level, mode: st.mode };
            }""")
            pg.evaluate("() => window.__hanjaApp.examSubmit(false)")
            pg.wait_for_timeout(800)
            hdr = pg.evaluate("() => document.getElementById('trBody').innerText.slice(0, 60)")
            clicked = pg.evaluate("""() => {
              const btns = [...document.querySelectorAll('#exWrongList [data-review]')];
              const b = btns.find((x) => x.innerText.indexOf('苦盡甘來') !== -1) || btns[0];
              if (!b) return { ok: false, n: btns.length, list: document.body.innerText.slice(0, 200) };
              b.click();
              return { ok: true, n: btns.length, label: b.innerText.slice(0, 80) };
            }""")
            pg.wait_for_timeout(600)
            rev = pg.evaluate("""() => {
              const r = document.getElementById('exReview');
              if (!r) return { err: 'no review' };
              const hanja = r.querySelector('.fbdeep[data-fbdeep="來"]');
              const idiom = r.querySelector('.fbdeep[data-fbdeep="苦盡甘來"]');
              const tip = idiom ? ((idiom.querySelector('.fd-tip') || {}).innerText || '') : '';
              const story = idiom ? ((idiom.querySelector('.fd-story') || {}).innerText || '') : '';
              return { text: r.innerText, hanja: !!hanja, idiom: !!idiom, tip, story,
                bad: r.innerText.indexOf('좆') !== -1 || r.innerText.indexOf('내(來)') !== -1,
                over: r.scrollWidth - r.clientWidth, cards: r.querySelectorAll('.fbdeep').length };
            }""")
            pg.screenshot(path=str(DL / f'hanja-v391-exam-review-{w}x{h}.png'))
            pg.evaluate("() => { const el = document.querySelector('#exReview .fbdeep[data-fbdeep=\"苦盡甘來\"]'); if (el) el.scrollIntoView({ block: 'center' }); }")
            pg.wait_for_timeout(350)
            pg.screenshot(path=str(DL / f'hanja-v391-exam-review-idiom-{w}x{h}.png'))
            chk(f'R39-02 B6 {w}×{h} 모의고사 3급 완성형 苦盡甘□ 해설: 來 카드 + 苦盡甘來 성어 카드(구분 팁 래(來)·유래) · 넘침 0',
                clicked.get('ok') and rev.get('hanja') and rev.get('idiom') and '래(來)' in rev.get('tip', '')
                and '내(來)' not in rev.get('tip', '') and '쓴 것이 다하면 단 것이 온다' in rev.get('tip', '')
                and '고생 끝에' in rev.get('story', '') and rev.get('bad') is False and rev.get('over', 99) <= 1,
                {'hdr': hdr, 'click': clicked, 'hanja': rev.get('hanja'), 'idiom': rev.get('idiom'), 'tip': rev.get('tip', '')[:160],
                 'story': rev.get('story', '')[:90], 'bad': rev.get('bad'), 'over': rev.get('over'), 'cards': rev.get('cards')})
            chk(f'B {w}×{h} 콘솔 오류 0', len(errs) == 0, errs[-4:])
            ctx.close()

        browser.close()

    passed = sum(1 for r in RESULTS if r['ok'])
    total = len(RESULTS)
    summary = {'script': 'verify_v391', 'passed': passed, 'total': total, 'ok': passed == total,
               'console_errors': CONSOLE[:20], 'results': RESULTS}
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n=== v39.1 local {passed}/{total} PASS ===')
    print('saved', OUT)


if __name__ == '__main__':
    main()
