#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v48 — 📚 공부대전 상황별 연습 시나리오 UI 검증
  ① 허브 상황별 연습 칩 3개(오프닝 원칙·킹+룩 체크메이트·폰 승급)
  ② 오프닝 원칙: 체크리스트 진행 · 원칙 순서 힌트 · 난이도 전환·새로 두기 시 시나리오 유지
  ③ 킹+룩 체크메이트: 실제 힌트 따라 끝까지 → 체크메이트 승리
  ④ 폰 승급: 실제 힌트 따라 끝까지 → 승급 성공 종료
  ⑤ EN: 시나리오 칩·안내 한글 0자
"""
import sys, re
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10183
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v48-scen')
HANGUL = re.compile('[\uac00-\ud7a3]')


def tap(pg, s, wait=140):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def hint_move(pg):
    """힌트 버튼을 눌러 ring(출발)·star(도착) 칸 이름을 읽는다."""
    pg.click('#acadHintBtn'); pg.wait_for_timeout(260)
    d = pg.evaluate("""() => {
      function cellOf(cls){
        var all = document.querySelectorAll('#acadBoard .sq ' + cls);
        for (var i = 0; i < all.length; i++) {
          var e = all[i];
          if (getComputedStyle(e).display === 'none') continue;
          var s = e.closest('.sq'); if (s) return s.getAttribute('data-i');
        }
        return null;
      }
      function nm(i){ i = parseInt(i, 10); return 'abcdefgh'.charAt(i % 8) + (8 - ((i / 8) | 0)); }
      var r = cellOf('.acadsq-ring'), s = cellOf('.acadsq-star');
      return { from: r === null ? null : nm(r), to: s === null ? null : nm(s), msg: document.getElementById('acadMsg').innerText };
    }""")
    return d


def state(pg):
    return pg.evaluate("() => __ccAcad.state()")


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, _ = launch(pw)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(150)
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.click('#homeAcademy'); pg.wait_for_timeout(400)

        # ① 허브 상황별 연습 칩
        chips = pg.eval_on_selector_all('#acadHub .acadscnbtn', 'e => e.map(x => x.getAttribute("data-scn") + "|" + x.textContent)')
        lb = pg.inner_text('#acadHub .acadscnlb') if pg.locator('#acadHub .acadscnlb').count() else ''
        R.chk('H1 허브 상황별 연습: 칩 3개(opening·rook·promo) + 라벨', len(chips) == 3 and [c.split('|')[0] for c in chips] == ['opening', 'rook', 'promo'] and lb == '상황별 연습'
              and '오프닝 원칙' in chips[0] and '킹+룩 체크메이트' in chips[1] and '폰 승급' in chips[2], (lb, chips))
        pg.screenshot(path=str(SHOTS / 'v48-01-hub-scenarios.png'), full_page=True)

        # ② 오프닝 원칙
        pg.click('#acadHub .acadscnbtn[data-scn="opening"]'); pg.wait_for_timeout(420)
        st = state(pg)
        R.chk('O1 오프닝 원칙 시작: scen=opening · 부제에 시나리오 · 시작 안내', st['study']['scen'] == 'opening' and '오프닝 원칙' in pg.inner_text('#acadItemSub') and '오프닝 원칙 연습' in pg.inner_text('#acadMsg'),
              (st['study'], pg.inner_text('#acadItemSub'), pg.inner_text('#acadMsg')[:50]))
        pg.screenshot(path=str(SHOTS / 'v48-02-opening-start.png'))
        pg.evaluate("""() => {
          window.__aiQ = ['e7e5', 'b8c6'];
          window.pickAIMove = function (st, lv) { var q = window.__aiQ.shift(); if (!q) return null;
            var S = function (n) { return (8 - parseInt(n[1], 10)) * 8 + (n.charCodeAt(0) - 97); };
            return { from: S(q.slice(0, 2)), to: S(q.slice(2, 4)) }; };
        }""")
        hm = hint_move(pg)
        R.chk('O2 오프닝 힌트 1: 첫 번째 원칙(중앙 폰 e4/d4) + 출발·도착 칸 강조', hm['from'] in ('e2', 'd2') and hm['to'] in ('e4', 'd4') and '첫 번째 원칙' in hm['msg'], hm)
        tap(pg, hm['from']); tap(pg, hm['to']); pg.wait_for_timeout(1250)
        m = pg.inner_text('#acadMsg')
        R.chk('O3 1.e4 뒤 AI 응수 → 오프닝 체크리스트: ✓ 중앙 폰 · ☐ 캐슬링', '오프닝 체크리스트' in m and '✓ 중앙 폰' in m and '☐ 캐슬링' in m, m.replace('\n', ' / ')[:120])
        pg.screenshot(path=str(SHOTS / 'v48-03-opening-checklist.png'))
        hm = hint_move(pg)
        R.chk('O4 오프닝 힌트 2: 두 번째 원칙(나이트 g1→f3 또는 b1→c3)', hm['from'] in ('g1', 'b1') and hm['to'] in ('f3', 'c3') and '두 번째 원칙' in hm['msg'], hm)
        tap(pg, hm['from']); tap(pg, hm['to']); pg.wait_for_timeout(1250)
        m = pg.inner_text('#acadMsg')
        R.chk('O5 2.Nf3/Nc3 뒤 체크리스트: ✓ 나이트 전개 · ☐ 비숍 전개', '✓ 나이트 전개' in m and '☐ 비숍 전개' in m and '✓ 중앙 폰' in m, m.replace('\n', ' / ')[:120])
        # 난이도 칩 → 같은 시나리오로 새 판
        pg.click('#acadDots .acadlv[data-study-level="easy"]'); pg.wait_for_timeout(380)
        st = state(pg)
        R.chk('O6 난이도 아기냥 전환: 같은 오프닝 시나리오 · 0수 새 판', st['study']['scen'] == 'opening' and st['study']['level'] == 'easy' and st['study']['moves'] == 0, st['study'])
        # 새로 두기 버튼 → 같은 시나리오 유지
        tap_hint_play = None
        hm = hint_move(pg); tap(pg, hm['from']); tap(pg, hm['to']); pg.wait_for_timeout(300)
        pg.click('#acadNextBtn'); pg.wait_for_timeout(350)     # 🔄 새로 두기
        st = state(pg)
        R.chk('O7 🔄 새로 두기: 오프닝 시나리오 유지 · 0수', st['study']['scen'] == 'opening' and st['study']['moves'] == 0, st['study'])

        # ③ 킹+룩 체크메이트 — 허브로 → 칩
        pg.click('#acadPlayBack'); pg.wait_for_timeout(350)
        R.chk('R0 공부대전 뒤로가기: 허브 · study 해제', pg.is_visible('#acadHub') and state(pg)['study'] is None and state(pg)['view'] == 'hub', state(pg)['view'])
        pg.evaluate("() => { window.pickAIMove = function(st, lv){ var lm = legalMoves(st); return lm.length ? lm[0] : null; }; }")
        pg.click('#acadHub .acadscnbtn[data-scn="rook"]'); pg.wait_for_timeout(400)
        st = state(pg)
        pieces = pg.locator('#acadBoard .sq .bdg:visible').count()
        R.chk('R1 킹+룩 시작: scen=rook · 기물 3개(백 룩·킹, 흑 킹) · 시작 안내', st['study']['scen'] == 'rook' and pieces == 3 and '킹+룩 체크메이트 연습' in pg.inner_text('#acadMsg'), (st['study'], pieces))
        hm = hint_move(pg)
        R.chk('R2 킹+룩 힌트: 1수 칸 강조 + 룩/킹 이유', hm['from'] and hm['to'] and ('룩' in hm['msg'] or '킹' in hm['msg']) and '최선의 수:' in hm['msg'], hm)
        pg.screenshot(path=str(SHOTS / 'v48-04-rook-hint.png'))
        done = False
        for turn in range(40):
            hm = hint_move(pg)
            if not hm['from'] or not hm['to']:
                break
            tap(pg, hm['from']); tap(pg, hm['to']); pg.wait_for_timeout(250)
            st = state(pg)
            if st['study']['end']:
                done = True; break
            pg.wait_for_timeout(1000)
            st = state(pg)
            if st['study']['end']:
                done = True; break
        st = state(pg)
        mend = pg.inner_text('#acadMsg')
        rows = pg.eval_on_selector_all('#acadMsg .rvrow', 'e => e.length')
        R.chk('R3 힌트만 따라 킹+룩 체크메이트 완성: end=mate · 🎉 체크메이트! 이겼어요 · 복기 목록', st['study']['end'] == 'mate' and '체크메이트! 이겼어요' in mend and rows >= 5, (turn + 1, st['study'], mend[:60].replace('\n', ' / '), rows))
        pg.screenshot(path=str(SHOTS / 'v48-05-rook-mate-review.png'))
        pg.click('#acadNextBtn'); pg.wait_for_timeout(380)
        st = state(pg)
        R.chk('R4 새로 두기: 킹+룩 시나리오 유지 · 0수 · 기물 3개', st['study']['scen'] == 'rook' and st['study']['moves'] == 0 and pg.locator('#acadBoard .sq .bdg:visible').count() == 3, st['study'])

        # ④ 폰 승급
        pg.click('#acadPlayBack'); pg.wait_for_timeout(350)
        pg.click('#acadHub .acadscnbtn[data-scn="promo"]'); pg.wait_for_timeout(400)
        st = state(pg)
        pieces = pg.locator('#acadBoard .sq .bdg:visible').count()
        R.chk('P1 폰 승급 시작: scen=promo · 기물 3개(백 킹·폰, 흑 킹) · 시작 안내', st['study']['scen'] == 'promo' and pieces == 3 and '폰 승급 연습' in pg.inner_text('#acadMsg'), (st['study'], pieces))
        done = False
        for turn in range(30):
            hm = hint_move(pg)
            if not hm['from'] or not hm['to']:
                break
            tap(pg, hm['from']); tap(pg, hm['to']); pg.wait_for_timeout(250)
            st = state(pg)
            if st['study']['end']:
                done = True; break
            pg.wait_for_timeout(1000)
            st = state(pg)
            if st['study']['end']:
                done = True; break
        st = state(pg)
        mend = pg.inner_text('#acadMsg')
        rows = pg.eval_on_selector_all('#acadMsg .rvrow', 'e => e.length')
        R.chk('P2 힌트만 따라 폰 승급 성공: end=promo · 👑 승급 성공! · 복기 목록', st['study']['end'] == 'promo' and '승급 성공' in mend and rows >= 3, (turn + 1, st['study'], mend[:60].replace('\n', ' / '), rows))
        pg.screenshot(path=str(SHOTS / 'v48-06-promo-success.png'))

        # ⑤ EN
        pg.click('#acadPlayBack'); pg.wait_for_timeout(350)
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(300)
        hub_en = pg.inner_text('#acadHub .acadscn')
        R.chk('E1 EN 허브 상황별 연습: 한글 0자 · Opening / Rook / Pawn', not HANGUL.search(hub_en) and 'Opening' in hub_en and 'Rook' in hub_en and 'Pawn' in hub_en, hub_en.replace('\n', ' | '))
        pg.click('#acadHub .acadscnbtn[data-scn="rook"]'); pg.wait_for_timeout(400)
        view_en = pg.inner_text('#acadPlayView')
        R.chk('E2 EN 킹+룩 시나리오: 부제 English · 안내 한글 0자', 'King + Rook mate' in pg.inner_text('#acadItemSub') and not HANGUL.search(view_en), (pg.inner_text('#acadItemSub'), [c for c in view_en if HANGUL.match(c)][:5]))
        pg.screenshot(path=str(SHOTS / 'v48-07-rook-en.png'))
        pg.evaluate("() => setLang('ko')")

        R.chk('Z1 콘솔 오류 0', len(errs) == 0, errs[:4])
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
