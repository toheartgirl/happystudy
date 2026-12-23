#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — 이슈 #3 Codex v38 재검수 R38-01(P3)·R38-02(P2) 수정 검증 (Playwright, 로컬)

 R38-01 P3: 글자 구성·자원 이야기·연상 팁에 남아 있던 IDS 기호(⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻)와
            희귀 확장 한자(CJK Ext-A/B+·호환 한자)를 전수 검색 → 0. 對 상세 390×844·320×568.
 R38-02 P2: 사자성어 苦盡甘來 오답 해설 '쓴 것이 다하면 단 것이 온다' 통일,
            다른 사자성어 해설의 '쓴다/쓰다' 중의 표현 0.

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v39/verify_v39_r38.py
"""
import functools, http.server, json, pathlib, socketserver, threading

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
OUT = HERE / 'results-v39-r38.json'
PORT = 8952
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'

# JS 쪽 희귀 글자 판정 — 코드 포인트로 직접 검사(IDS U+2FF0~2FFF, Ext-A 3400~4DBF, Ext-B+ 20000+, 호환 2F800~2FA1F)
RARE_FN = ("const isRare = (s) => { for (const ch of String(s == null ? '' : s)) { const cp = ch.codePointAt(0); "
           "if (cp >= 0x20000 || (cp >= 0x3400 && cp <= 0x4DBF) || (cp >= 0x2F800 && cp <= 0x2FA1F) || (cp >= 0x2FF0 && cp <= 0x2FFF)) return true; } return false; }; "
           "const cntRare = (s) => { let n = 0; for (const ch of String(s == null ? '' : s)) { const cp = ch.codePointAt(0); "
           "if (cp >= 0x20000 || (cp >= 0x3400 && cp <= 0x4DBF) || (cp >= 0x2F800 && cp <= 0x2FA1F) || (cp >= 0x2FF0 && cp <= 0x2FFF)) n++; } return n; };")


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

RESULTS = []
CONSOLE = []


def chk(name, ok, detail=''):
    RESULTS.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:1200]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:900]), flush=True)
    return bool(ok)


def new_page(browser, width=390, height=844):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul',
                              service_workers='block')
    pg = ctx.new_page()
    pg.set_default_timeout(15000)
    errs = []
    pg.on('console', lambda m: (errs.append(m.text), CONSOLE.append(m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append(str(e)), CONSOLE.append(str(e))))
    return ctx, pg, errs


def enter(pg):
    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(450)


A_JS = """() => {
  """ + RARE_FN + """
  const A = window.__hanjaApp, D = A.deep || {}, H = D.hanja || {}, I = D.idioms || {}, T = D.twins || [];
  const bad = [], badN_cnt = [];
  const keys = Object.keys(H);
  keys.forEach((k) => { ['c', 'o', 't'].forEach((f) => { if (isRare(H[k][f])) bad.push([k, f, String(H[k][f]).slice(0, 40)]); }); });
  Object.keys(I).forEach((k) => { ['story', 'tip', 'mean'].forEach((f) => { if (isRare(I[k][f])) bad.push(['idiom:' + k, f]); }); });
  T.forEach((g) => { if (isRare(JSON.stringify(g))) bad.push(['twin', g.id || '']); });
  const shortO = keys.filter((k) => String(H[k].o || '').length < 12).length;
  const shortT = keys.filter((k) => String(H[k].t || '').length < 5).length;
  const cN = keys.filter((k) => String(H[k].c || '').trim()).length;
  const idioms = A.data.idioms;
  const find = (t) => idioms.find((x) => x.trad === t) || {};
  const kujin = find('苦盡甘來'), jeok = find('適材適所'), tasan = find('他山之石'), som = find('小貪大失'), saChin = find('千辛萬苦');
  const allText = idioms.map((x) => [x.trad, x.meaning, x.story, x.tip, x.example, x.ex2].join(' ')).join(' | ');
  const badPhrase = /쓴다|쓴다는|쓰다는|쓴 경우/.test(allText);
  const rareInStrokeNote = (() => { for (const k of Object.keys(window.__hanjaApp.strokeInfoAll ? window.__hanjaApp.strokeInfoAll() : {})) {} return null; })();
  return {
    n: keys.length, bad: bad.slice(0, 8), badN: bad.length, shortO, shortT, cN,
    dui: { c: H['對'].c, o: H['對'].o, t: H['對'].t },
    tang: H['堂'].c, jue: H['覺'].c, xue: H['學'].c, men: H['門'].c, ai: H['愛'].c, han: H['韓'].c,
    ku: { o: H['苦'].o, t: H['苦'].t },
    kujin: { tip: kujin.tip, story: kujin.story, mean: kujin.meaning },
    jeok: { story: jeok.story, meaning: jeok.meaning },
    tasan: { tip: tasan.tip }, som: { tip: som.tip }, saChin: { tip: saChin.tip },
    badPhrase, oldPhrase: /쓴다 → 다하다|쓴다 →/.test(allText)
  };
}"""

DETAIL_JS = """(ch) => {
  """ + RARE_FN + """
  const s = document.getElementById('sheetBody');
  const comp = (s.querySelector('.ycomp') || {}).innerText || '';
  const origin = (s.querySelector('.yorigin') || {}).innerText || '';
  const tip = (s.querySelector('.ytip') || {}).innerText || '';
  const t = s.innerText;
  const el = s.querySelector('.ycomp');
  const cr = el ? el.getBoundingClientRect() : null;
  const sh = document.getElementById('sheet');
  return { comp, origin, tip, rare: isRare(t), bad: /undefined|null/.test(t) || t.indexOf('\\uFFFD') !== -1,
    over: sh.scrollWidth - sh.clientWidth, compW: cr ? Math.round(cr.width) : 0, compH: cr ? Math.round(cr.height) : 0,
    sheetW: Math.round(sh.getBoundingClientRect().width) };
}"""


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])

        # ============ A. 데이터 전수 검사 ============
        print('\n=== A. R38-01·02 데이터 전수 검사 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        A = pg.evaluate(A_JS)
        chk('R38-01 A1 DEEP 1,800자 c·o·t + 사자성어 + 쌍둥이에 IDS 기호·희귀 확장 한자 0',
            A['n'] == 1800 and A['badN'] == 0 and A['bad'] == [], A['bad'][:4])
        chk('R38-01 A2 글자 구성 있는 글자 1,500+ 유지 · 짧은 o 0 · 짧은 t 0',
            A['cN'] >= 1500 and A['shortO'] == 0 and A['shortT'] == 0, (A['cN'], A['shortO'], A['shortT']))
        chk("R38-01 A3 對 글자 구성 = '业과 羊(양 양)이 위아래로 합쳐진 부분 + 寸(마디 촌)' · IDS/희귀 0",
            A['dui']['c'] == '业과 羊(양 양)이 위아래로 합쳐진 부분 + 寸(마디 촌)', A['dui'])
        chk('R38-01 A4 표본: 堂·覺·學·門·愛·韓 모두 한글 결합 풀이',
            '윗부분' in A['tang'] and '윗부분 모양' in A['jue'] and '윗부분 모양' in A['xue'] and '왼쪽 짝' in A['men'] and '위아래로 합쳐진 모양' in A['ai'] and '위아래로 합쳐진 모양' in A['han'],
            (A['tang'], A['jue'], A['xue'], A['men'], A['ai'], A['han']))
        chk("R38-02 A5 苦盡甘來 해설 = '쓴 것이 다하면 단 것이 온다' · 옛 '쓴다 → 다하다' 0",
            '쓴 것이 다하면 단 것이 온다' in A['kujin']['tip'] and '쓴다' not in A['kujin']['tip']
            and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in A['kujin']['story'] and not A['oldPhrase'],
            (A['kujin'], A['oldPhrase']))
        chk('R38-02 A6 사자성어 100 해설에 중의적 표현(쓴다/쓴다는/쓰다는/쓴 경우) 0 · 適材適所·他山之石·小貪大失 다듬음',
            not A['badPhrase'] and '놓는다는' in A['jeok']['story'] and '놓는다는' in A['jeok']['meaning'] and '요긴하다는' in A['tasan']['tip'] and '오히려 돈을 더 많이 낸' in A['som']['tip'],
            (A['badPhrase'], A['jeok'], A['tasan'], A['som']))
        chk('R38-02 A7 千辛萬苦(=쓸 고·맵고 쓴)는 그대로 · 苦 자원 이야기·연상 팁도 쓰게 한다로 정리',
            '쓸 고' in A['saChin']['tip'] and '쓰게 한다' in A['ku']['t'] and '쓴맛이 나다' in A['ku']['o'], (A['saChin'], A['ku']))
        chk('A 콘솔 오류 0', len(errs) == 0, errs[-4:])
        ctx.close()

        # ============ B. 390×844 · 320×568 UI ============
        for (w, h) in [(390, 844), (320, 568)]:
            print(f'\n=== B. {w}×{h} 對 상세 · 苦盡甘來 오답 해설 ===', flush=True)
            ctx, pg, errs = new_page(browser, w, h)
            enter(pg)
            pg.evaluate("() => window.__hanjaApp.openHanja('對')")
            pg.wait_for_timeout(450)
            d = pg.evaluate(DETAIL_JS, '對')
            pg.screenshot(path=str(SHOTS / f'v39-r38-dui-{w}x{h}.png'))
            chk(f'R38-01 B1 {w}×{h} 對 상세: 글자 구성에 위아래 결합 풀이 표시 · IDS/희귀 0 · 가로 넘침 0',
                '业과 羊(양 양)이 위아래로 합쳐진 부분' in d['comp'] and '寸(마디 촌)' in d['comp'] and not d['rare'] and not d['bad'] and d['over'] <= 1 and d['compW'] > 0 and d['compW'] <= d['sheetW'],
                d)
            chk(f'R38-01 B2 {w}×{h} 對 자원 이야기·연상 팁 정상 표시', '임금 앞에서' in d['origin'] and '대할 대' in d['tip'], (d['origin'][:60], d['tip']))

            for ch in ['覺', '韓', '門', '滿']:
                pg.evaluate("(c) => window.__hanjaApp.openHanja(c)", ch)
                pg.wait_for_timeout(300)
                x = pg.evaluate(DETAIL_JS, ch)
                chk(f'R38-01 B3 {w}×{h} {ch} 상세: IDS/희귀 0 · 넘침 0', (not x['rare']) and (not x['bad']) and x['over'] <= 1, (ch, x['comp'][:60], x['rare'], x['bad'], x['over']))
            pg.evaluate("() => window.__hanjaApp.sheetClose()")
            pg.wait_for_timeout(200)

            # 苦盡甘來 오답 해설
            pg.evaluate("() => window.__hanjaApp.startRound(['i::苦盡甘來::idiom'], { weak: false })")
            pg.wait_for_timeout(420)
            info = pg.evaluate("""() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i];
              const wrong = q.correct === 0 ? 1 : 0;
              document.querySelectorAll('#qOpts .opt')[wrong].click();
              return { ask: q.ask, src: q.src, correct: q.options[q.correct].label }; }""")
            pg.wait_for_timeout(450)
            fb = pg.evaluate("""() => { const fb = document.getElementById('qFb');
              return { hidden: fb.hidden, text: fb.innerText, tip: (fb.querySelector('.fd-tip') || {}).innerText || '',
                story: (fb.querySelector('.fd-story') || {}).innerText || '', over: fb.scrollWidth - fb.clientWidth,
                bad: /undefined|null|NaN/.test(fb.innerText) }; }""")
            pg.screenshot(path=str(SHOTS / f'v39-r38-kujin-{w}x{h}.png'))
            chk(f'R38-02 B4 {w}×{h} 苦盡甘來 오답 해설: "쓴 것이 다하면 단 것이 온다" 표시 · "쓴다 →" 0 · 넘침 0',
                '쓴 것이 다하면 단 것이 온다' in fb['tip'] and '쓴다' not in fb['tip'] and '쓴 것(苦)이 다하면 단 것(甘)이 온다' in fb['story']
                and not fb['bad'] and fb['over'] <= 1 and fb['hidden'] is False,
                (fb['tip'][:120], fb['story'][:80], fb['over']))
            chk(f'B {w}×{h} 콘솔 오류 0', len(errs) == 0, errs[-4:])
            ctx.close()

        browser.close()

    passed = sum(1 for r in RESULTS if r['ok'])
    total = len(RESULTS)
    summary = {'script': 'verify_v39_r38', 'passed': passed, 'total': total, 'ok': passed == total, 'results': RESULTS}
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n=== R38 {passed}/{total} PASS ===')
    print('saved', OUT)


if __name__ == '__main__':
    main()
