#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39.1 — 이슈 #3 R39-01·R39-02 라이브(공개 PWA) 검증
   라이브 해시 일치 · SW hanja-chinese-v39.1(프리캐시 49건) · 구캐시 0 · 390×844·320×568 화면 · 콘솔 오류 0
실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v39/live_v391.py
"""
import hashlib, json, pathlib, time, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
PWA = REPO / 'hanja-chinese'
SHOTS = HERE / 'shots'; SHOTS.mkdir(exist_ok=True)
DL = pathlib.Path('/workspace/downloads'); DL.mkdir(exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
from playwright.sync_api import sync_playwright

results = []; console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:1200]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:900]), flush=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    # 1) 라이브 해시 = 로컬 해시
    lh = {}
    for f in ['index.html', 'sw.js', 'data-deep.js', 'data-hanja.js', 'data-rest.js', 'data-stroke-info.js']:
        loc = sha((PWA / f).read_bytes())
        req = urllib.request.Request(LIVE + f + '?v=391', headers={'Cache-Control': 'no-cache'})
        liv = sha(urllib.request.urlopen(req, timeout=30).read())
        lh[f] = {'local': loc[:16], 'live': liv[:16], 'ok': loc == liv}
    chk('라이브 해시 = 로컬 해시 6파일 (index·sw·data-deep·data-hanja·data-rest·data-stroke-info)',
        all(v['ok'] for v in lh.values()), lh)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])
        for (w, h) in ((390, 844), (320, 568)):
            ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                      locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page(); pg.set_default_timeout(30000); errs = []
            pg.on('console', lambda m: (errs.append(m.text), console_errors.append(m.text)) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append(str(e))))
            pg.goto(LIVE + '?v391=1', wait_until='load', timeout=60000); pg.wait_for_timeout(900)
            pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(500)

            # 데이터 전수 + SW 캐시
            D = pg.evaluate("""async () => {
              const A = window.__hanjaApp, D = A.deep || {}, H = D.hanja || {};
              const f = (ch) => { const x = H[ch] || {}; return { c: x.c || '', o: x.o || '', t: x.t || '' }; };
              let sw = null;
              try {
                const r = await navigator.serviceWorker.ready;
                const c = await caches.open('hanja-chinese-v39.1');
                const urls = (await c.keys()).map((x) => x.url);
                const ks = await caches.keys();
                const swr = await fetch('./sw.js', { cache: 'no-store' }).then((x) => x.text());
                const m = swr.match(/const CACHE = '([^']+)'/);
                sw = { keys: ks, n: urls.length, cache: m && m[1], deep: urls.some((u) => u.includes('data-deep.js')),
                       old: ks.filter((k) => k.includes('hanja-chinese-') && k !== 'hanja-chinese-v39.1'),
                       active: !!(r && r.active) };
              } catch (e) { sw = { err: String(e) }; }
              const html = document.documentElement.outerHTML;
              return { ver: A.appVersion, deepBad: JSON.stringify(D).indexOf('좆'), htmlBad: html.indexOf('좆'),
                lai: f('來'), cong: f('從'), jwa: f('坐'),
                kuTip: ((A.data.idioms || []).find((x) => x.trad === '苦盡甘來') || {}).tip || '', sw };
            }""")
            chk(f'라이브 {w}×{h} 화면 v39.1 · DEEP·DOM 좆 0건', D['ver'] == 'v39.1' and D['deepBad'] == -1 and D['htmlBad'] == -1, (D['ver'], D['deepBad'], D['htmlBad']))
            chk(f'라이브 {w}×{h} 來.c·從 c/o/t·坐 c/o/t 모두 从(좇을 종)',
                D['lai']['c'] == '木(나무 목) + 从(좇을 종)' and '从(좇을 종)' in D['cong']['c'] and '从(좇을 종)' in D['cong']['o']
                and '从(좇을 종)' in D['cong']['t'] and '从(좇을 종)' in D['jwa']['c'] and '从(좇을 종)' in D['jwa']['o'] and '从(좇을 종)' in D['jwa']['t'],
                (D['lai']['c'], D['cong'], D['jwa']))
            chk(f'라이브 {w}×{h} 苦盡甘來 tip 래(來) · 내(來) 0', '래(來)' in D['kuTip'] and '내(來)' not in D['kuTip'], D['kuTip'])
            chk(f'라이브 {w}×{h} SW hanja-chinese-v39.1 · 프리캐시 49건 · data-deep 포함 · 구캐시 0',
                bool(D['sw']) and D['sw'].get('n') == 49 and D['sw'].get('cache') == 'hanja-chinese-v39.1' and D['sw'].get('deep') and not D['sw'].get('old') and D['sw'].get('active'),
                D['sw'])

            # 來·從·坐 상세
            for ch in ['來', '從', '坐']:
                pg.evaluate("(c) => window.__hanjaApp.openHanja(c)", ch); pg.wait_for_timeout(480)
                d = pg.evaluate("""() => { const s = document.getElementById('sheetBody'), sh = document.getElementById('sheet');
                  const q = (sel) => (s.querySelector(sel) || {}).innerText || ''; const t = s.innerText;
                  return { comp: q('.ycomp'), origin: q('.yorigin'), tip: q('.ytip'), bad: t.indexOf('좆') !== -1 || /undefined|null/.test(t), over: sh.scrollWidth - sh.clientWidth }; }""")
                pg.screenshot(path=str(DL / f'hanja-v391-live-{ch}-{w}x{h}.png'))
                chk(f'라이브 {w}×{h} {ch} 상세: 从(좇을 종) · 좆 0 · 넘침 0', '从(좇을 종)' in d['comp'] and not d['bad'] and d['over'] <= 1,
                    (d['comp'][:90], d['origin'][:70], d['tip'][:70], d['over']))
                pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(200)

            # 苦盡甘來 상세 카드
            pg.evaluate("() => window.__hanjaApp.setTab('idiom')"); pg.wait_for_timeout(550)
            idm = pg.evaluate("""() => { const c = [...document.querySelectorAll('#iList .icard')].find((x) => ((x.querySelector('.igas .t') || {}).innerText || '').trim() === '苦盡甘來');
              if (!c) return null; c.scrollIntoView({ block: 'center' }); const tip = (c.querySelector('.itip') || {}).innerText || '';
              return { tip, bad: c.innerText.indexOf('내(來)') !== -1 || c.innerText.indexOf('좆') !== -1, over: c.scrollWidth - c.clientWidth }; }""")
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(DL / f'hanja-v391-live-kujin-detail-{w}x{h}.png'))
            chk(f'라이브 {w}×{h} 苦盡甘來 상세: 구분 팁 래(來) · 내(來) 0 · 넘침 0',
                bool(idm) and '래(來)' in idm['tip'] and '내(來)' not in idm['tip'] and not idm['bad'] and idm['over'] <= 1, idm)

            # 苦盡甘來 퀴즈 오답
            pg.evaluate("() => window.__hanjaApp.setTab('quiz')"); pg.wait_for_timeout(250)
            pg.evaluate("() => window.__hanjaApp.startRound(['i::苦盡甘來::idiom'], { weak: false })"); pg.wait_for_timeout(450)
            pg.evaluate("""() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; const wrong = q.correct === 0 ? 1 : 0; document.querySelectorAll('#qOpts .opt')[wrong].click(); }""")
            pg.wait_for_timeout(500)
            fb = pg.evaluate("""() => { const fb = document.getElementById('qFb');
              return { tip: (fb.querySelector('.fd-tip') || {}).innerText || '', story: (fb.querySelector('.fd-story') || {}).innerText || '',
                over: fb.scrollWidth - fb.clientWidth, hidden: fb.hidden }; }""")
            pg.screenshot(path=str(DL / f'hanja-v391-live-kujin-quiz-{w}x{h}.png'))
            chk(f'라이브 {w}×{h} 苦盡甘來 퀴즈 오답 해설: 래(來) · 내(來) 0 · 넘침 0',
                '래(來)' in fb['tip'] and '내(來)' not in fb['tip'] and '쓴 것이 다하면 단 것이 온다' in fb['tip']
                and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in fb['story'] and fb['over'] <= 1 and fb['hidden'] is False, fb)

            # 모의고사 3급 완성형 苦盡甘□ 해설
            pg.evaluate("() => { const A = window.__hanjaApp; A.openTrain('exam'); A.exam.tab = 'hanja'; A.exam.lv = '3급'; }"); pg.wait_for_timeout(350)
            pg.evaluate("() => window.__hanjaApp.examSetup()"); pg.wait_for_timeout(350)
            pg.evaluate("() => window.__hanjaApp.examStart()"); pg.wait_for_timeout(650)
            pg.evaluate("""() => { const A = window.__hanjaApp, st = A.examState();
              st.qs[0] = { type: '완성형', ask: '빈칸에 들어갈 한자는?', prompt: '苦盡甘□', promptKind: 'hanja',
                options: [{ label: '來', glyph: true }, { label: '去', glyph: true }, { label: '木', glyph: true }, { label: '水', glyph: true }],
                correct: 0, trad: '來', idiom: '苦盡甘來', expl: '苦盡甘來 (고진감래) — 고생이 끝나면 그 뒤에 즐거움이 찾아옴.' };
              st.ans[0] = { done: true, pick: 1 }; }""")
            pg.evaluate("() => window.__hanjaApp.examSubmit(false)"); pg.wait_for_timeout(850)
            pg.evaluate("""() => { const b = document.querySelector('#exWrongList [data-review]'); if (b) b.click(); }"""); pg.wait_for_timeout(600)
            rev = pg.evaluate("""() => { const r = document.getElementById('exReview'); if (!r) return { err: 'no review' };
              const hanja = r.querySelector('.fbdeep[data-fbdeep="來"]'), idiom = r.querySelector('.fbdeep[data-fbdeep="苦盡甘來"]');
              return { hanja: !!hanja, idiom: !!idiom, tip: idiom ? ((idiom.querySelector('.fd-tip') || {}).innerText || '') : '',
                story: idiom ? ((idiom.querySelector('.fd-story') || {}).innerText || '') : '',
                bad: r.innerText.indexOf('좆') !== -1 || r.innerText.indexOf('내(來)') !== -1, over: r.scrollWidth - r.clientWidth,
                hdr: document.getElementById('trBody').innerText.slice(0, 40) }; }""")
            pg.screenshot(path=str(DL / f'hanja-v391-live-exam-review-{w}x{h}.png'))
            pg.evaluate("""() => { const el = document.querySelector('#exReview .fbdeep[data-fbdeep="苦盡甘來"]'); if (el) el.scrollIntoView({ block: 'center' }); }""")
            pg.wait_for_timeout(350)
            pg.screenshot(path=str(DL / f'hanja-v391-live-exam-review-idiom-{w}x{h}.png'))
            chk(f'라이브 {w}×{h} 모의고사 3급 苦盡甘□ 해설: 來 카드 + 苦盡甘來 성어 카드(래(來)·유래) · 넘침 0',
                rev.get('hanja') and rev.get('idiom') and '래(來)' in rev.get('tip', '') and '내(來)' not in rev.get('tip', '')
                and '쓴 것이 다하면 단 것이 온다' in rev.get('tip', '') and '고생 끝에' in rev.get('story', '')
                and rev.get('bad') is False and rev.get('over', 99) <= 1 and '3급' in rev.get('hdr', ''), rev)

            chk(f'라이브 {w}×{h} 콘솔 오류 0', len(errs) == 0, errs[-4:])
            ctx.close()
        browser.close()

    passed = sum(1 for r in results if r['ok']); total = len(results)
    (HERE / 'results-live-v391.json').write_text(json.dumps({'script': 'live_v391', 'passed': passed, 'total': total,
        'ok': passed == total, 'console_errors': console_errors[:20], 'results': results}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n=== 라이브 v39.1 {passed}/{total} PASS ===')


if __name__ == '__main__':
    main()
