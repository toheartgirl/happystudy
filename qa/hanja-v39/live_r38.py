#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — R38-01·R38-02 라이브(공개 PWA) 검증
   390×844 · 320×568: 對 상세 글자 구성에 위아래 결합 풀이 · IDS/희귀 0 · 苦盡甘來 오답 해설 통일
실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v39/live_r38.py
"""
import json, pathlib, time
HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'; SHOTS.mkdir(exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
from playwright.sync_api import sync_playwright

results = []; console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)


RARE_FN = ("const isRare = (s) => { for (const ch of String(s == null ? '' : s)) { const cp = ch.codePointAt(0); "
           "if (cp >= 0x20000 || (cp >= 0x3400 && cp <= 0x4DBF) || (cp >= 0x2F800 && cp <= 0x2FA1F) || (cp >= 0x2FF0 && cp <= 0x2FFF)) return true; } return false; };")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])
        for (w, h) in ((390, 844), (320, 568)):
            ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                      locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page(); pg.set_default_timeout(25000); errs = []
            pg.on('console', lambda m: (errs.append(m.text), console_errors.append(m.text)) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append(str(e))))
            pg.goto(LIVE + '?r38=1', wait_until='load', timeout=60000); pg.wait_for_timeout(900)
            pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(500)
            ver = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
            chk(f'라이브 {w}×{h} v39 화면', ver == 'v39', ver)

            # 데이터 전수(라이브 DEEP)
            D = pg.evaluate("""() => { """ + RARE_FN + """
              const A = window.__hanjaApp, D = A.deep || {}, H = D.hanja || {}, I = D.idioms || {};
              const bad = [];
              Object.keys(H).forEach(k => ['c','o','t'].forEach(f => { if (isRare(H[k][f])) bad.push([k,f]); }));
              Object.keys(I).forEach(k => ['story','tip','mean'].forEach(f => { if (isRare(I[k][f])) bad.push(['idiom:'+k,f]); }));
              const idioms = A.data.idioms, kj = idioms.find(x => x.trad === '苦盡甘來') || {};
              return { badN: bad.length, bad: bad.slice(0,5), dui: (H['對']||{}).c, kujinTip: kj.tip, kujinStory: kj.story,
                n: Object.keys(H).length };
            }""")
            chk(f'라이브 {w}×{h} DEEP 1,800자 c·o·t·사자성어 IDS/희귀 0', D['n'] == 1800 and D['badN'] == 0, D['bad'])
            chk(f'라이브 {w}×{h} 對 글자 구성 교체 확인', D['dui'] == '业과 羊(양 양)이 위아래로 합쳐진 부분 + 寸(마디 촌)', D['dui'])
            chk(f'라이브 {w}×{h} 苦盡甘來 해설 통일', '쓴 것이 다하면 단 것이 온다' in D['kujinTip'] and '쓴다' not in D['kujinTip']
                and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in D['kujinStory'], (D['kujinTip'], D['kujinStory']))

            # 對 상세
            pg.evaluate("() => window.__hanjaApp.openHanja('對')"); pg.wait_for_timeout(500)
            d = pg.evaluate("""() => { """ + RARE_FN + """
              const s = document.getElementById('sheetBody'), sh = document.getElementById('sheet');
              const t = s.innerText;
              return { comp: (s.querySelector('.ycomp') || {}).innerText || '', origin: (s.querySelector('.yorigin') || {}).innerText || '',
                rare: isRare(t), bad: /undefined|null/.test(t) || t.indexOf('\\uFFFD') !== -1,
                over: sh.scrollWidth - sh.clientWidth, sw: sh.clientWidth, cw: innerWidth };
            }""")
            pg.screenshot(path=str(SHOTS / f'live-v39-r38-dui-{w}x{h}.png'))
            chk(f'라이브 {w}×{h} 對 상세: 위아래 결합 풀이 표시 · IDS/희귀 0 · 넘침 0',
                '业과 羊(양 양)이 위아래로 합쳐진 부분 + 寸(마디 촌)' in d['comp'] and '임금 앞에서' in d['origin'] and not d['rare'] and not d['bad'] and d['over'] <= 1, d)
            pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(200)

            # 苦盡甘來 오답 해설
            pg.evaluate("() => window.__hanjaApp.startRound(['i::苦盡甘來::idiom'], { weak: false })"); pg.wait_for_timeout(450)
            pg.evaluate("""() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; const wrong = q.correct === 0 ? 1 : 0; document.querySelectorAll('#qOpts .opt')[wrong].click(); }""")
            pg.wait_for_timeout(500)
            fb = pg.evaluate("""() => { const fb = document.getElementById('qFb');
              return { tip: (fb.querySelector('.fd-tip') || {}).innerText || '', story: (fb.querySelector('.fd-story') || {}).innerText || '',
                over: fb.scrollWidth - fb.clientWidth, hidden: fb.hidden }; }""")
            pg.screenshot(path=str(SHOTS / f'live-v39-r38-kujin-{w}x{h}.png'))
            chk(f'라이브 {w}×{h} 苦盡甘來 오답 해설: "쓴 것이 다하면 단 것이 온다" · "쓴다 →" 0 · 넘침 0',
                '쓴 것이 다하면 단 것이 온다' in fb['tip'] and '쓴다' not in fb['tip']
                and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in fb['story'] and fb['over'] <= 1 and fb['hidden'] is False, fb)
            chk(f'라이브 {w}×{h} 콘솔 오류 0', len(errs) == 0, errs[-3:])
            ctx.close()
        browser.close()

    passed = sum(1 for r in results if r['ok']); total = len(results)
    summary = {'script': 'live_r38', 'passed': passed, 'total': total, 'ok': passed == total, 'results': results}
    (HERE / 'results-live-v39-r38.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n=== 라이브 R38 {passed}/{total} PASS ===')
    if console_errors:
        print('console errors:', console_errors[:5])


if __name__ == '__main__':
    main()
