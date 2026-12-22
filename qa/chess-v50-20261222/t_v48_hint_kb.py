#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v48 — ① 전술 퍼즐 힌트 2단계(방향 → 칸)  ② CC-08 키보드 접근성(홈 대진 카드·체스판·연습판)
"""
import sys, re
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res

PORT = 10184
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v48-hint-kb')
HANGUL = re.compile('[\uac00-\ud7a3]')


def vis_marks(pg, board='#acadBoard'):
    return pg.evaluate("""(b) => {
      function cnt(cls){ var a = document.querySelectorAll(b + ' .sq ' + cls), n = 0; for (var i=0;i<a.length;i++) if (getComputedStyle(a[i]).display !== 'none') n++; return n; }
      function cell(cls){ var a = document.querySelectorAll(b + ' .sq ' + cls); for (var i=0;i<a.length;i++){ if (getComputedStyle(a[i]).display === 'none') continue; var s=a[i].closest('.sq'); if(s){ var k=parseInt(s.getAttribute('data-i'),10); return 'abcdefgh'.charAt(k%8)+(8-((k/8)|0)); } } return null; }
      return { ring: cnt('.acadsq-ring'), star: cnt('.acadsq-star'), hint: cnt('.acadsq-hint'), ringAt: cell('.acadsq-ring'), starAt: cell('.acadsq-star'), hintAt: cell('.acadsq-hint') };
    }""", board)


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

        # ===== ① 전술 퍼즐 힌트 2단계 =====
        pg.click('#homeAcademy'); pg.wait_for_timeout(380)
        pg.evaluate("() => { __ccAcad.startPuzzle(0, 0); }"); pg.wait_for_timeout(350)   # P101 백랭크 메이트 d1d8
        hintKo = pg.evaluate("() => { var out=null; var m=document.getElementById('ccAcadData').textContent; var d=JSON.parse(m); for (var p of d.puzzles) if (p.id==='P101') out={hintKo:p.hintKo,hintEn:p.hintEn}; return out; }")
        R.chk('K0 P101 시작: 힌트 표시 0', pg.evaluate("() => __ccAcad.state().phase") == 'ask' and pg.evaluate("() => __ccAcad.state().item") == 'P101', pg.evaluate("() => __ccAcad.state()"))

        pg.click('#acadHintBtn'); pg.wait_for_timeout(260)
        m1 = pg.inner_text('#acadMsg'); v1 = vis_marks(pg)
        R.chk('K1 힌트 1단계(방향): 문구만 · 칸 강조 0 · hintKo 포함 · 「한 번 더」 안내', '힌트 1단계' in m1 and '방향' in m1 and hintKo['hintKo'] in m1 and v1['ring'] == 0 and v1['star'] == 0 and v1['hint'] == 0 and '한 번 더' in m1, (m1.replace('\n', ' / ')[:120], v1))
        pg.screenshot(path=str(SHOTS / 'v48-10-hint-stage1.png'))

        pg.click('#acadHintBtn'); pg.wait_for_timeout(260)
        m2 = pg.inner_text('#acadMsg'); v2 = vis_marks(pg)
        R.chk('K2 힌트 2단계(칸): 힌트 2단계 · 출발 d1 테두리(ring) · 도착 d8 별(star) · d1/d8 안내', '힌트 2단계' in m2 and '칸' in m2 and hintKo['hintKo'] in m2 and v2['ring'] == 1 and v2['star'] == 1 and v2['ringAt'] == 'd1' and v2['starAt'] == 'd8' and 'd1' in m2 and 'd8' in m2 and '별' in m2, (m2.replace('\n', ' / ')[:140], v2))
        pg.screenshot(path=str(SHOTS / 'v48-11-hint-stage2.png'))

        pg.click('#acadHintBtn'); pg.wait_for_timeout(260)
        m3 = pg.inner_text('#acadMsg'); v3 = vis_marks(pg)
        R.chk('K3 힌트 3번째: 2단계 유지(중복 없음)', '힌트 2단계' in m3 and v3['ring'] == 1 and v3['star'] == 1 and m3.count('힌트 2단계') == 1, (m3.replace('\n', ' / ')[:100], v3))

        pg.click('#acadRetryBtn'); pg.wait_for_timeout(300)     # 다시 → 초기화
        m4 = pg.inner_text('#acadMsg'); v4 = vis_marks(pg)
        R.chk('K4 다시 누르기: 힌트 단계 초기화(강조 0 · 문제 문구)', v4['ring'] == 0 and v4['star'] == 0 and v4['hint'] == 0 and '힌트 1단계' not in m4, (m4.replace('\n', ' / ')[:80], v4))
        pg.click('#acadHintBtn'); pg.wait_for_timeout(240)
        R.chk('K5 다시 뒤 첫 힌트: 다시 1단계(방향)', '힌트 1단계' in pg.inner_text('#acadMsg') and vis_marks(pg)['star'] == 0, pg.inner_text('#acadMsg')[:60].replace('\n', ' / '))
        # 2단계 뒤 실제 풀이: d1→d8
        pg.click('#acadHintBtn'); pg.wait_for_timeout(220)
        pg.evaluate("() => { var b=document.getElementById('acadBoard'); b.querySelector('.sq[data-i=\"59\"]').click(); }"); pg.wait_for_timeout(160)
        pg.evaluate("() => { var b=document.getElementById('acadBoard'); b.querySelector('.sq[data-i=\"3\"]').click(); }"); pg.wait_for_timeout(260)
        st = pg.evaluate("() => __ccAcad.state()")
        R.chk('K6 힌트 뒤 d1→d8 정답 처리: phase done · whyKo 표시', st['phase'] == 'done' and '정답' in pg.inner_text('#acadMsg'), (st['phase'], pg.inner_text('#acadMsg')[:60].replace('\n', ' / ')))

        # 레슨 힌트는 기존 방식(초록 강조) 그대로
        pg.evaluate("() => { __ccAcad.open(); __ccAcad.startLesson(0); }"); pg.wait_for_timeout(350)
        pg.click('#acadHintBtn'); pg.wait_for_timeout(240)
        vl = vis_marks(pg)
        ml = pg.inner_text('#acadMsg')
        R.chk('K7 레슨 힌트는 기존 그대로: 초록 칸 강조 1 · hintKo 표시', vl['hint'] == 1 and 'e2에 있는 폰' in ml and '힌트 1단계' not in ml, (vl, ml.replace('\n', ' / ')[:80]))

        # EN 2단계
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(250)
        pg.evaluate("() => { __ccAcad.startPuzzle(0, 0); }"); pg.wait_for_timeout(300)
        pg.click('#acadHintBtn'); pg.wait_for_timeout(230)
        e1 = pg.inner_text('#acadMsg')
        R.chk('K8 EN 힌트 1단계: Hint 1 · Direction · hintEn · 한글 0자', 'Hint 1' in e1 and 'Direction' in e1 and hintKo['hintEn'] in e1 and not HANGUL.search(pg.inner_text('#acadPlayView')), e1.replace('\n', ' / ')[:110])
        pg.click('#acadHintBtn'); pg.wait_for_timeout(230)
        e2 = pg.inner_text('#acadMsg')
        R.chk('K9 EN 힌트 2단계: Hint 2 · d1·d8·★ 안내 · 한글 0자', 'Hint 2' in e2 and 'd1' in e2 and 'd8' in e2 and '★' in e2 and not HANGUL.search(pg.inner_text('#acadPlayView')), e2.replace('\n', ' / ')[:120])
        pg.screenshot(path=str(SHOTS / 'v48-12-hint-stage2-en.png'))
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(200)
        pg.evaluate("() => { __ccAcad.close(); }"); pg.wait_for_timeout(300)

        # ===== ② CC-08 키보드 =====
        pg.evaluate("() => { showScreen('home'); }"); pg.wait_for_timeout(300)
        pg.focus('#heroCard')
        pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
        R.chk('A1 홈 대진 카드: Enter로 대진 설정 열기', pg.evaluate("() => !document.getElementById('setup').hidden"), pg.evaluate("() => document.activeElement && document.activeElement.id"))
        pg.click('#setupHomeBtn'); pg.wait_for_timeout(300)
        pg.focus('#heroCard')
        pg.keyboard.press('Space'); pg.wait_for_timeout(300)
        R.chk('A2 홈 대진 카드: Space로 대진 설정 열기', pg.evaluate("() => !document.getElementById('setup').hidden"))
        pg.click('#setupHomeBtn'); pg.wait_for_timeout(300)

        # 2인 대전 시작 → 체스판 키보드
        pg.click('#home2p'); pg.wait_for_timeout(450)
        R.chk('A3 한 화면 2인 대전 시작 · 판 진입점 1개(tabindex=0), 칸 tabindex 0개',
              pg.evaluate("() => !document.getElementById('game').hidden && document.getElementById('board').getAttribute('tabindex') === '0' && document.querySelectorAll('#board .sq[tabindex]').length === 0"))
        pg.focus('#board'); pg.wait_for_timeout(120)
        R.chk('A4 체스판 Tab/포커스 진입: activeElement = #board', pg.evaluate("() => document.activeElement && document.activeElement.id") == 'board')
        pg.keyboard.press('ArrowUp'); pg.wait_for_timeout(120)
        k1 = pg.evaluate("() => { var e=document.querySelector('#board .sq.kbf'); return e ? e.getAttribute('data-i') : null; }")
        R.chk('A5 방향키: 초점 커서 e2 → e3 (표시 .sq.kbf)', k1 == '44', k1)
        pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(100)
        pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
        sel1 = pg.evaluate("() => sel")
        R.chk('A6 Enter로 e2 선택: sel=52 · 이동 칸 표시', sel1 == 52 and pg.locator('#board .sq .mk:visible').count() >= 1, (sel1, pg.locator('#board .sq .mk:visible').count()))
        pg.screenshot(path=str(SHOTS / 'v48-13-kb-select.png'))
        pg.keyboard.press('ArrowUp'); pg.keyboard.press('ArrowUp'); pg.wait_for_timeout(120)
        k2 = pg.evaluate("() => { var e=document.querySelector('#board .sq.kbf'); return e ? e.getAttribute('data-i') : null; }")
        pg.keyboard.press('Enter'); pg.wait_for_timeout(260)
        h1 = pg.evaluate("() => hist.length")
        R.chk('A7 방향키 e2→e4 + Enter로 착수: 1수(e2e4) · 커서 e4(36)', k2 == '36' and h1 == 1, (k2, h1))
        pg.keyboard.press('ArrowUp'); pg.keyboard.press('ArrowUp'); pg.keyboard.press('ArrowUp'); pg.wait_for_timeout(100)
        pg.keyboard.press('Enter'); pg.wait_for_timeout(180)
        sel2 = pg.evaluate("() => sel")
        R.chk('A8 흑 차례: e7 폰 선택(sel=12)', sel2 == 12, sel2)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
        sel3 = pg.evaluate("() => sel")
        kb3 = pg.evaluate("() => { var e=document.querySelector('#board .sq.kbf'); return e ? e.getAttribute('data-i') : null; }")
        R.chk('A9 Esc 취소: 선택 해제(sel=-1) · 초점 커서 유지(e7=12)', sel3 == -1 and kb3 == '12', (sel3, kb3))
        pg.keyboard.press('Enter'); pg.keyboard.press('ArrowDown'); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(100)
        pg.keyboard.press('Enter'); pg.wait_for_timeout(260)
        h2 = pg.evaluate("() => ({ n: hist.length, last: lastMove ? lastMove.to : null })")
        R.chk('A10 키보드만으로 흑 e7→e5 착수: 2수 · 마지막 수 e5(28)', h2['n'] == 2 and h2['last'] == 28, h2)
        pg.screenshot(path=str(SHOTS / 'v48-14-kb-two-moves.png'))

        # 연습 체스판 키보드: P101 d1→d8 풀이
        pg.evaluate("() => { __ccAcad.open(); __ccAcad.startPuzzle(0, 0); }"); pg.wait_for_timeout(400)
        pg.focus('#acadBoard'); pg.wait_for_timeout(100)
        R.chk('A11 연습판 키보드 진입점(tabindex=0)', pg.evaluate("() => document.getElementById('acadBoard').getAttribute('tabindex')") == '0' and pg.evaluate("() => document.activeElement.id") == 'acadBoard')
        # 기본 커서 e2(52) → ArrowLeft d2(51) → ArrowDown d1(59)
        pg.keyboard.press('ArrowLeft'); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(100)
        ka = pg.evaluate("() => { var e=document.querySelector('#acadBoard .sq.kbf'); return e ? e.getAttribute('data-i') : null; }")
        pg.keyboard.press('Enter'); pg.wait_for_timeout(180)
        picked = pg.evaluate("() => document.querySelector('#acadBoard .sq.sel') ? 1 : 0")
        pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
        esc_sel = pg.evaluate("() => document.querySelector('#acadBoard .sq.sel') ? 1 : 0")
        kb_hold = pg.evaluate("() => { var e=document.querySelector('#acadBoard .sq.kbf'); return e ? e.getAttribute('data-i') : null; }")
        pg.keyboard.press('Enter'); pg.wait_for_timeout(180)
        for _ in range(7):
            pg.keyboard.press('ArrowUp')
        pg.wait_for_timeout(120)
        kb = pg.evaluate("() => { var e=document.querySelector('#acadBoard .sq.kbf'); return e ? e.getAttribute('data-i') : null; }")
        pg.screenshot(path=str(SHOTS / 'v48-15-kb-academy-cursor.png'))
        pg.keyboard.press('Enter'); pg.wait_for_timeout(280)
        st = pg.evaluate("() => __ccAcad.state()")
        R.chk('A12 연습판 키보드로 P101 풀이: d1(59) 선택·Esc 취소·재선택 → d8(3) → 정답(done)', ka == '59' and picked == 1 and esc_sel == 0 and kb_hold == '59' and kb == '3' and st['phase'] == 'done' and '정답' in pg.inner_text('#acadMsg'), (ka, picked, esc_sel, kb_hold, kb, st['phase']))

        R.chk('Z1 콘솔 오류 0', len(errs) == 0, errs[:4])
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
