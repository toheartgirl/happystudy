#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v50 — 📋 결과/복기 화면 기보(PGN) 복사 검증.

  ① AI 대전(4수 스콜라스 메이트) 종료 → 결과 창에 📋 기보 복사 버튼
     · PGN 헤더(Event·Date·White·Black·Result) + SAN 수순(1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7# 1-0)
     · 클릭 → 로컬 클립보드에 그대로 복사 · 버튼/토스트 안내 · 1.8초 뒤 라벨 복귀
  ② EN 모드: Copy PGN · 헤더·기물 이름 영문 · 수순 동일
  ③ 한 화면 2인 대전(흑 승 체크메이트) → Result "0-1" · 다른 수순
  ④ 결과 매핑: 무승부 1/2-1/2 · 진행 중 '*'
  ⑤ 클립보드가 막힌 환경 → 직접 복사용 대체 상자(#endPgnFallback·#endPgnText)
  ⑥ 기존 결과 창 버튼(새 게임·홈으로·이 판 계속 보기) 동작 유지
"""
import sys, re, json
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10184
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v50-pgn')
HANGUL = re.compile('[\uac00-\ud7a3]')

CLIP_JS = NO_SW + """
window.__copied = [];
try {
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
    writeText: function(t){ window.__copied.push(String(t)); return Promise.resolve(); }
  }});
} catch (e) {}
"""

FALLBACK_JS = NO_SW + """
try {
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: {
    writeText: function(t){ return Promise.reject(new Error('blocked')); }
  }});
} catch (e) {}
try { document.execCommand = function(){ return false; }; } catch (e) {}
"""

AI_SETUP = """() => {
  window.__aiQ = [];
  window.pickAIMove = function (st, lv) {
    var q = window.__aiQ.shift(); if (!q) return null;
    var S = function (n) { return (8 - parseInt(n[1], 10)) * 8 + (n.charCodeAt(0) - 97); };
    return { from: S(q.slice(0, 2)), to: S(q.slice(2, 4)) };
  };
}"""


def tap(pg, name, wait=160):
    b = pg.eval_on_selector('#board .sq[data-i="%d"]' % sq(name), "e => { const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    pg.touchscreen.tap(b['x'], b['y']); pg.wait_for_timeout(wait)


def play_ai_scholar(pg):
    pg.evaluate(AI_SETUP)
    pg.evaluate("() => { window.__aiQ.push('e7e5'); }")
    tap(pg, 'e2'); tap(pg, 'e4', 500)
    pg.evaluate("() => { window.__aiQ.push('b8c6'); }")
    tap(pg, 'f1'); tap(pg, 'c4', 500)
    pg.evaluate("() => { window.__aiQ.push('g8f6'); }")
    tap(pg, 'd1'); tap(pg, 'h5', 500)
    tap(pg, 'h5'); tap(pg, 'f7', 600)


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, _ = launch(pw)
        ctx, pg = new_ctx(br, CLIP_JS, 390, 844)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(150)
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.click('#homeAi'); pg.wait_for_timeout(600)
        play_ai_scholar(pg)

        R.chk('P1 AI 대전 체크메이트 종료 · 결과 창 열림', pg.evaluate("() => over && END && END.result === 'mate' && !document.getElementById('endOvl').hidden"), pg.evaluate("() => ({over:over, r:END&&END.result})"))
        R.chk('P2 결과 창에 📋 기보 복사 버튼(활성) · 기존 버튼 3개 유지',
              pg.is_visible('#endCopyPgn') and pg.inner_text('#endCopyPgn') == '📋 기보 복사' and not pg.eval_on_selector('#endCopyPgn', 'e=>e.disabled')
              and pg.is_visible('#endNew') and pg.is_visible('#endSetup') and pg.is_visible('#endClose'),
              pg.inner_text('#endCopyPgn'))
        pgn = pg.evaluate("() => __ccPgn.build()")
        lines = pgn.split('\n')
        ok_h = ('[Event "고양이 체스"]' in lines and '[Date "' in pgn and re.search(r'\[Date "\d{4}\.\d{2}\.\d{2}"\]', pgn)
                and '[White "브숏 왕국"]' in lines and '[Black "삼색이 왕국"]' in lines and '[Result "1-0"]' in lines)
        ok_m = pgn.rstrip('\n').endswith('1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7# 1-0')
        R.chk('P3 PGN: 헤더(Event·Date·White·Black·Result 1-0) + SAN 수순(4수 메이트)', ok_h and ok_m, pgn.replace('\n', '\\n'))
        pg.screenshot(path=str(SHOTS / 'v50-20-pgn-end-ko.png'))

        pg.click('#endCopyPgn'); pg.wait_for_timeout(350)
        copied = pg.evaluate("() => window.__copied")
        R.chk('P4 복사 클릭 → 로컬 클립보드에 PGN 그대로 · 버튼 "✅ 기보를 복사했어요!" · 토스트 안내',
              len(copied) == 1 and copied[0] == pgn and pg.inner_text('#endCopyPgn') == '✅ 기보를 복사했어요!'
              and '기보(PGN)를 복사했어요' in pg.inner_text('#ccToast'), (len(copied), copied[:1], pg.inner_text('#endCopyPgn'), pg.inner_text('#ccToast')))
        pg.screenshot(path=str(SHOTS / 'v50-21-pgn-copied.png'))
        pg.wait_for_timeout(1900)
        R.chk('P5 1.8초 뒤 버튼 라벨 복귀', pg.inner_text('#endCopyPgn') == '📋 기보 복사', pg.inner_text('#endCopyPgn'))

        # ② EN
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(350)
        R.chk('P6 EN: 버튼 Copy PGN · 결과 창 영문', pg.inner_text('#endCopyPgn') == '📋 Copy PGN' and 'Checkmate!' in pg.inner_text('#endTitle'), (pg.inner_text('#endCopyPgn'), pg.inner_text('#endTitle')))
        pgn_en = pg.evaluate("() => __ccPgn.build()")
        R.chk('P7 EN PGN: Cat Chess · British Shorthair / Calico · 수순 동일 · 한글 0자',
              '[Event "Cat Chess"]' in pgn_en and '[White "British Shorthair"]' in pgn_en and '[Black "Calico"]' in pgn_en
              and '1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7# 1-0' in pgn_en and not HANGUL.search(pgn_en), pgn_en.replace('\n', '\\n'))
        pg.click('#endCopyPgn'); pg.wait_for_timeout(300)
        copied_en = pg.evaluate("() => window.__copied")
        R.chk('P8 EN 복사: 영문 PGN 이 클립보드로 · 버튼 "✅ PGN copied!"', len(copied_en) == 2 and copied_en[1] == pgn_en
              and pg.inner_text('#endCopyPgn') == '✅ PGN copied!', (len(copied_en), pg.inner_text('#endCopyPgn')))
        pg.wait_for_timeout(1900)
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(300)

        # ④ 결과 매핑 단위 확인 (무승부·진행 중)
        resmap = pg.evaluate("""() => {
          const keepEnd = END, keepOver = over;
          var out = {};
          over = true; END = {result:'stale', winner:null}; out.stale = __ccPgn.result();
          END = {result:'material', winner:null}; out.material = __ccPgn.result();
          END = {result:'fifty', winner:null}; out.fifty = __ccPgn.result();
          END = {result:'draw', winner:null}; out.draw = __ccPgn.result();
          over = false; out.playing = __ccPgn.result();
          END = keepEnd; over = keepOver;
          return out;
        }""")
        R.chk('P9 결과 매핑: 무승부 1/2-1/2(스테일·기물부족·50수·무승부) · 진행 중 *', resmap == {'stale': '1/2-1/2', 'material': '1/2-1/2', 'fifty': '1/2-1/2', 'draw': '1/2-1/2', 'playing': '*'}, resmap)

        # ⑥ 기존 결과 창 동작: 이 판 계속 보기 → 복기 화면, 새 게임 → 버튼 초기화
        pg.click('#endClose'); pg.wait_for_timeout(250)
        R.chk('P10 "이 판 계속 보기" → 결과 창 닫힘·복기 안내 유지', pg.evaluate("() => document.getElementById('endOvl').hidden && over && document.getElementById('st2').textContent.indexOf('복기') >= 0"),
              pg.evaluate("() => [document.getElementById('endOvl').hidden, document.getElementById('st2').textContent]"))
        pg.evaluate("() => { document.getElementById('endOvl').hidden = false; }"); pg.wait_for_timeout(100)
        pg.click('#endNew'); pg.wait_for_timeout(400)
        R.chk('P11 새 게임 → 결과 창 닫힘·새 판 시작', pg.evaluate("() => document.getElementById('endOvl').hidden && over === false"), pg.evaluate("() => ({ov:over, hid:document.getElementById('endOvl').hidden})"))

        # ③ 한 화면 2인 대전 — 흑 승(0-1)
        pg.click('#homeBtn'); pg.wait_for_timeout(300)
        if pg.is_visible('#leaveYes'): pg.click('#leaveYes'); pg.wait_for_timeout(400)
        if pg.evaluate("() => !document.getElementById('titleScreen').hidden"):
            pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.click('#home2p'); pg.wait_for_timeout(600)
        R.chk('P12 2인 대전 시작(흰 차례)', pg.evaluate("() => screen === 'game' && mode === '2p' && st.turn === 'w'"), pg.evaluate("() => ({screen:screen, mode:mode})"))
        tap(pg, 'f2'); tap(pg, 'f3', 200)     # 1.f3
        tap(pg, 'e7'); tap(pg, 'e5', 200)     # 1...e5
        tap(pg, 'g2'); tap(pg, 'g4', 200)     # 2.g4
        tap(pg, 'd8'); tap(pg, 'h4', 500)     # 2...Qh4#
        R.chk('P13 2인 대전 흑 체크메이트 종료', pg.evaluate("() => over && END && END.result === 'mate' && END.winner === 'b' && !document.getElementById('endOvl').hidden"), pg.evaluate("() => ({over:over, e:END})"))
        pgn2 = pg.evaluate("() => __ccPgn.build()")
        R.chk('P14 2인 대전 PGN: Result 0-1 · 수순 "1. f3 e5 2. g4 Qh4# 0-1"',
              '[Result "0-1"]' in pgn2 and pgn2.rstrip('\n').endswith('1. f3 e5 2. g4 Qh4# 0-1'), pgn2.replace('\n', '\\n'))
        pg.click('#endCopyPgn'); pg.wait_for_timeout(300)
        copied2 = pg.evaluate("() => window.__copied")
        R.chk('P15 2인 대전 기보 복사: 클립보드에 PGN', len(copied2) == 3 and copied2[2] == pgn2, (len(copied2), copied2[-1:]))
        R.chk('P16 포트레이트 콘솔·페이지 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # ⑤ 클립보드 차단 환경 → 대체 상자
        ctx2, pg2 = new_ctx(br, FALLBACK_JS, 390, 844)
        errs2 = []
        pg2.on('console', lambda m: errs2.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text and 'blocked' not in m.text) else None)
        pg2.on('pageerror', lambda e: errs2.append(('pageerror', str(e))))
        pg2.goto(BASE, wait_until='load'); pg2.wait_for_timeout(600)
        pg2.evaluate("() => setLang('ko')"); pg2.wait_for_timeout(150)
        pg2.click('#titlePlay'); pg2.wait_for_timeout(300)
        pg2.click('#home2p'); pg2.wait_for_timeout(500)
        tap(pg2, 'f2'); tap(pg2, 'f3', 180); tap(pg2, 'e7'); tap(pg2, 'e5', 180)
        tap(pg2, 'g2'); tap(pg2, 'g4', 180); tap(pg2, 'd8'); tap(pg2, 'h4', 500)
        pg2.click('#endCopyPgn'); pg2.wait_for_timeout(900)
        fb = pg2.evaluate("""() => {
          const b = document.getElementById('endPgnFallback'), ta = document.getElementById('endPgnText');
          return { vis: !!(b && !b.hidden), val: ta ? ta.value : '', tip: b ? b.innerText : '', btn: document.getElementById('endCopyPgn').textContent };
        }""")
        R.chk('P17 클립보드 차단: 직접 복사용 대체 상자(PGN 담긴 textarea) + 안내 문구 · 버튼은 복사됨 표시 안 함',
              fb['vis'] and '1. f3 e5 2. g4 Qh4# 0-1' in fb['val'] and '직접 복사' in fb['tip'] and fb['btn'] == '📋 기보 복사', (fb['vis'], fb['val'][-40:], fb['tip'][:50], fb['btn']))
        pg2.screenshot(path=str(SHOTS / 'v50-22-pgn-fallback.png'))
        pg2.click('#endClose'); pg2.wait_for_timeout(200)
        pg2.evaluate("() => { document.getElementById('endOvl').hidden = false; }")
        R.chk('P18 다른 환경 오류 0', len(errs2) == 0, errs2[:4])
        ctx2.close()
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
