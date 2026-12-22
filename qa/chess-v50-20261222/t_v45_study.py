#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v45 — 📚 공부대전 (냥코치 무한 훈수 모드) 검증
   · 배움 교실 안의 별도 연습 모드: 매 수 훈수(칭찬·위험 경고·놓친 전술·더 좋은 수) + 최선 수 힌트 + 한 수 무르기
   · 일반 AI 대전·친구 대전과 완전히 분리: 전적·저장 대국·스승님 리포트에 쌓이지 않고, 일반 대국에는 끼어들지 않는다
   · 한국어/영어 이름(공부대전/냥코치 무한 훈수 모드 ↔ Study Match/Cat Coach Unlimited Hints)
"""
import sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10142
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v45-study')


def tap(pg, s, wait=130):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def mv(pg, a, b, wait=130, after=0):
    tap(pg, a, wait); tap(pg, b, wait)
    if after: pg.wait_for_timeout(after)


def has_piece(pg, s):
    return pg.eval_on_selector('#acadBoard .sq[data-i="%d"] .bdg' % sq(s),
                               "e => e.textContent && getComputedStyle(e).display !== 'none'")


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
        pg.evaluate("() => { setLang('ko'); try{localStorage.setItem('catchess_wins','3'); localStorage.setItem('catchess_losses','1');}catch(e){} }")
        pg.click('#titlePlay'); pg.wait_for_timeout(300)

        # 0. 일반 AI 대전에는 코칭/훈수가 끼어들지 않는다
        pg.click('#homeAi'); pg.wait_for_timeout(400)
        ai_st = pg.evaluate("() => window.__ccAcad.state().study")
        R.chk('S0-1 일반 AI 대전: 공부대전 상태 없음', ai_st is None, ai_st)
        R.chk('S0-2 일반 AI 대전 화면에 교실·냥코치 메시지 없음', (not pg.is_visible('#academy')) and (not pg.is_visible('#acadMsg')) and (not pg.is_visible('#acadStudy')))
        pg.click('#homeBtn'); pg.wait_for_timeout(350)
        if pg.is_visible('#leaveYes'): pg.click('#leaveYes'); pg.wait_for_timeout(400)
        if pg.evaluate("() => !document.getElementById('titleScreen').hidden"):
            pg.click('#titlePlay'); pg.wait_for_timeout(300)

        # 1. 허브 → 공부대전 들어가기
        pg.click('#homeAcademy'); pg.wait_for_timeout(350)
        hub = pg.inner_text('#acadStudy')
        R.chk('S1 허브 공부대전 카드: 이름·부제', '공부대전' in hub and '냥코치 무한 훈수 모드' in hub, hub.replace('\n', ' | '))
        before_ls = pg.evaluate("() => JSON.stringify(Object.assign({}, localStorage))")
        pg.click('#acadStudy'); pg.wait_for_timeout(400)
        R.chk('S2 공부대전 머리말: 📚 공부대전 / 냥코치 무한 훈수 모드', '공부대전' in pg.inner_text('#acadItemTitle') and '냥코치 무한 훈수 모드' in pg.inner_text('#acadItemSub'),
              (pg.inner_text('#acadItemTitle'), pg.inner_text('#acadItemSub')))
        R.chk('S3 난이도 칩 3개(아기냥·새싹냥·똑똑냥) · 기본 새싹냥', pg.eval_on_selector_all('#acadDots .acadlv', 'e=>e.map(x=>x.textContent)') == ['아기냥', '새싹냥', '똑똑냥']
              and pg.eval_on_selector('#acadDots .acadlv.on', 'e=>e.textContent') == '새싹냥', pg.eval_on_selector_all('#acadDots .acadlv', 'e=>e.map(x=>x.textContent)'))
        R.chk('S4 버튼 라벨: 💡 최선 수 힌트 / ↩ 한 수 무르기 / 🔄 새로 두기',
              pg.inner_text('#acadHintBtn') == '💡 최선 수 힌트' and pg.inner_text('#acadRetryBtn') == '↩ 한 수 무르기' and pg.inner_text('#acadNextBtn') == '🔄 새로 두기',
              (pg.inner_text('#acadHintBtn'), pg.inner_text('#acadRetryBtn'), pg.inner_text('#acadNextBtn')))
        R.chk('S5 시작 안내 메시지', '공부대전을 시작해요' in pg.inner_text('#acadMsg'), pg.inner_text('#acadMsg')[:50].replace('\n', ' '))
        pg.screenshot(path=str(SHOTS / 'v45-s01-study-start.png'))

        # 2. 최선 수 힌트: 반짝이는 칸 표시 + 문구
        pg.click('#acadHintBtn'); pg.wait_for_timeout(250)
        htxt = pg.inner_text('#acadMsg')
        stars = pg.locator('#acadBoard .sq .acadsq-star:visible').count()
        rings = pg.locator('#acadBoard .sq .acadsq-ring:visible').count()
        R.chk('S6 최선 수 힌트: 칸 강조(별·테두리) + 수 알려 줌', '최선의 수:' in htxt and stars == 1 and rings == 1, (htxt.replace('\n', ' / ')[:70], stars, rings))
        pg.screenshot(path=str(SHOTS / 'v45-s02-hint.png'))

        # 3. AI 응수 고정(결정적 검증)
        pg.evaluate("""() => {
          window.__aiQ = [];
          window.pickAIMove = function (st, lv) {
            var q = window.__aiQ.shift(); if (!q) return null;
            var S = function (n) { return (8 - parseInt(n[1], 10)) * 8 + (n.charCodeAt(0) - 97); };
            return { from: S(q.slice(0, 2)), to: S(q.slice(2, 4)) };
          };
        }""")
        # 1.e4 (좋은 수: 중앙 폰) → AI ...e5
        pg.evaluate("() => { window.__aiQ.push('e7e5'); }")
        mv(pg, 'e2', 'e4', after=1200)
        st = pg.evaluate("() => __ccAcad.state().study")
        m1 = pg.inner_text('#acadMsg')
        R.chk('S7 1.e4: 중앙 폰 칭찬 + AI 응수 뒤 내 차례', '중앙 폰' in m1 and st['phase'] == 'ask' and st['moves'] == 2, (m1.replace('\n', ' / ')[:70], st))
        # 2.Qh5 → AI ...Nc6
        pg.evaluate("() => { window.__aiQ.push('b8c6'); }")
        mv(pg, 'd1', 'h5', after=1200)
        # 3.Qxe5+?? — 퀸이 나이트에게 잡히는 실수
        pg.evaluate("() => { window.__aiQ.push('c6e5'); }")
        mv(pg, 'h5', 'e5', after=260)
        m3 = pg.inner_text('#acadMsg')
        R.chk('S8 실수 순간 훈수: 🙀 위험 경고 + 더 좋은 수 안내', '아차' in m3 and 'e5의 퀸' in m3 and '더 좋은 수' in m3, m3.replace('\n', ' / ')[:100])
        pg.screenshot(path=str(SHOTS / 'v45-s03-blunder.png'))
        pg.wait_for_timeout(1150)
        m4 = pg.inner_text('#acadMsg')
        st = pg.evaluate("() => __ccAcad.state().study")
        R.chk('S9 AI가 혼냄: “아까 e5의 퀸이 잡혔어요” + 무르기 권유', '잡혔어요' in m4 and '무르기' in m4 and st['phase'] == 'ask' and st['moves'] == 6, m4.replace('\n', ' / ')[:90])
        pg.screenshot(path=str(SHOTS / 'v45-s04-punished.png'))
        # 4. 한 수 무르기 → 실수 직전으로 복원 (퀸 h5로 돌아옴, 나이트 c6, 리뷰 2개)
        pg.click('#acadRetryBtn'); pg.wait_for_timeout(300)
        st = pg.evaluate("() => __ccAcad.state().study")
        mu = pg.inner_text('#acadMsg')
        e5_black = pg.eval_on_selector('#acadBoard .sq[data-i="%d"]' % sq('e5'), "e => e.classList.contains('b')")
        h5_white = pg.eval_on_selector('#acadBoard .sq[data-i="%d"]' % sq('h5'), "e => !e.classList.contains('b') && getComputedStyle(e.querySelector('.bdg')).display !== 'none'")
        R.chk('S10 한 수 무르기: 실수 직전 국면 복원(퀸 h5·흑 나이트 c6·흑 폰 e5·내 차례)', st['phase'] == 'ask' and st['moves'] == 4 and st['review'] == 2 and has_piece(pg, 'h5') and h5_white and has_piece(pg, 'c6') and has_piece(pg, 'e5') and e5_black,
              (st, has_piece(pg, 'h5'), has_piece(pg, 'c6'), has_piece(pg, 'e5')))
        R.chk('S11 무르기 안내 메시지', '되돌렸어요' in mu, mu.replace('\n', ' / ')[:60])
        pg.screenshot(path=str(SHOTS / 'v45-s05-undone.png'))
        # 무르기 뒤 다른 수: 3.Nf3 좋은 수
        pg.evaluate("() => { window.__aiQ.push('g8f6'); }")
        mv(pg, 'g1', 'f3', after=1200)
        st = pg.evaluate("() => __ccAcad.state().study")
        R.chk('S12 무르기 뒤 다시 둔 수: 정상 진행', st['phase'] == 'ask' and st['moves'] == 6 and st['review'] == 3, st)

        # 5. 난이도 칩 바꾸기 → 새 판
        pg.click('#acadDots .acadlv[data-study-level="easy"]'); pg.wait_for_timeout(350)
        st = pg.evaluate("() => __ccAcad.state().study")
        R.chk('S13 난이도 아기냥: 새 판으로 재시작', st['level'] == 'easy' and st['moves'] == 0 and st['review'] == 0, st)

        # 6. 체크메이트로 끝까지: 1.e4 f6 2.d4 g5 3.Qh5#
        pg.evaluate("() => { window.__aiQ = ['f7f6', 'g7g5']; }")
        mv(pg, 'e2', 'e4', after=1200)
        mv(pg, 'd2', 'd4', after=1200)
        mv(pg, 'd1', 'h5', after=300)
        st = pg.evaluate("() => __ccAcad.state().study")
        mend = pg.inner_text('#acadMsg')
        rows = pg.eval_on_selector_all('#acadMsg .rvrow', 'e=>e.length')
        R.chk('S14 체크메이트 승리: 🎉 종료 + 내 수 복기 목록 3줄', st['end'] == 'mate' and '체크메이트! 이겼어요' in mend and rows == 3, (st, mend.replace('\n', ' / ')[:80], rows))
        rv = pg.eval_on_selector_all('#acadMsg .rvrow b', 'e=>e.map(x=>x.textContent)')
        R.chk('S15 복기 줄에 수·메시지 포함', len(rv) == 3 and rv[0].startswith('1수') and 'e4' in rv[0] and rv[1].startswith('2수') and 'd4' in rv[1] and rv[2].startswith('3수') and 'h5#' in rv[2],
              rv)
        pg.screenshot(path=str(SHOTS / 'v45-s06-win-review.png'))

        # 7. 공부대전은 전적·저장 대국·스승님 기록에 쌓이지 않는다
        after_ls = pg.evaluate("() => JSON.stringify(Object.assign({}, localStorage))")
        d0 = {**__import__('json').loads(before_ls), **{}}
        import json
        a0 = json.loads(before_ls); a1 = json.loads(after_ls)
        diff = {k: (a0.get(k), a1.get(k)) for k in set(a0) | set(a1) if a0.get(k) != a1.get(k)}
        R.chk('S16 전적(catchess_wins/losses)·저장 대국(catchess_state)·스승님 기록 변화 없음', all(k not in diff for k in ('catchess_wins', 'catchess_losses', 'catchess_draws', 'catchess_state')), diff)
        R.chk('S17 스승님(COACH) 기록 키 변화 없음', not any(('coach' in k.lower() or 'skill' in k.lower() or 'learn' in k.lower()) for k in diff), [k for k in diff][:6])

        # 8. 영어 모드: Study Match / Cat Coach Unlimited Hints
        pg.click('#acadNextBtn'); pg.wait_for_timeout(300)   # 새로 두기
        pg.evaluate("() => { __ccAcad.refresh(); }")
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(350)
        R.chk('S18 EN: Study Match / Cat Coach Unlimited Hints', pg.inner_text('#acadItemTitle') == '📚 Study Match' and pg.inner_text('#acadItemSub') == 'Cat Coach Unlimited Hints',
              (pg.inner_text('#acadItemTitle'), pg.inner_text('#acadItemSub')))
        R.chk('S19 EN 버튼 라벨', pg.inner_text('#acadHintBtn') == '💡 Best move' and pg.inner_text('#acadRetryBtn') == '↩ Undo move' and pg.inner_text('#acadNextBtn') == '🔄 New game',
              (pg.inner_text('#acadHintBtn'), pg.inner_text('#acadRetryBtn'), pg.inner_text('#acadNextBtn')))
        R.chk('S20 EN 난이도 칩', pg.eval_on_selector_all('#acadDots .acadlv', 'e=>e.map(x=>x.textContent)') == ['Kitten', 'Sprout', 'Smart'])
        msg_en = pg.inner_text('#acadMsg')
        R.chk('S21 EN 화면 한글 0자', not any('\uac00' <= c <= '\ud7a3' for c in pg.inner_text('#acadPlayView')), [c for c in pg.inner_text('#acadPlayView') if '\uac00' <= c <= '\ud7a3'][:5])
        pg.screenshot(path=str(SHOTS / 'v45-s07-en.png'))
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(300)
        # EN 허브 문구
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(250)
        pg.evaluate("() => __ccAcad.back()"); pg.wait_for_timeout(300)
        hub_en = pg.inner_text('#acadHub')
        R.chk('S22 EN 허브: Study Match 카드', 'Study Match' in hub_en and 'Cat Coach Unlimited Hints' in hub_en and not any('\uac00' <= c <= '\ud7a3' for c in hub_en), hub_en.replace('\n', ' | ')[:120])
        pg.screenshot(path=str(SHOTS / 'v45-s08-hub-en.png'), full_page=True)
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(250)

        # 9. 뒤로가기: 공부대전 → 허브 → 홈, 그리고 일반 AI 대전은 여전히 깔끔
        pg.click('#acadStudy'); pg.wait_for_timeout(300)
        pg.evaluate("() => history.back()"); pg.wait_for_timeout(350)
        R.chk('S23 폰 뒤로가기: 공부대전 → 교실 허브', pg.is_visible('#acadHub') and pg.evaluate("() => !__ccAcad.state().study && __ccAcad.state().view === 'hub'"), pg.evaluate("() => __ccAcad.state()"))
        pg.evaluate("() => history.back()"); pg.wait_for_timeout(350)
        R.chk('S24 뒤로가기: 교실 → 홈', pg.is_visible('#home') and not pg.is_visible('#academy'))
        pg.click('#homeAi'); pg.wait_for_timeout(400)
        pg.screenshot(path=str(SHOTS / 'v45-s09-normal-ai.png'))
        R.chk('S25 일반 AI 대전 재확인: 코칭 요소 0', (not pg.is_visible('#academy')) and pg.evaluate("() => __ccAcad.state().study") is None)
        pg.click('#homeBtn'); pg.wait_for_timeout(300)
        if pg.is_visible('#leaveYes'): pg.click('#leaveYes'); pg.wait_for_timeout(400)
        if pg.evaluate("() => !document.getElementById('titleScreen').hidden"):
            pg.click('#titlePlay'); pg.wait_for_timeout(250)

        # 10. 레이아웃: 844×390 가로 공부대전 화면 넘침 없음
        ctx2, pg2 = new_ctx(br, NO_SW, 844, 390, mobile=True)
        pg2.goto(BASE, wait_until='load'); pg2.wait_for_timeout(500)
        pg2.evaluate("() => { setLang('ko'); document.getElementById('titlePlay').click(); }"); pg2.wait_for_timeout(250)
        pg2.click('#homeAcademy'); pg2.wait_for_timeout(300)
        pg2.click('#acadStudy'); pg2.wait_for_timeout(350)
        ov = pg2.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        R.chk('S26 844×390 공부대전 화면·넘침 없음', pg2.is_visible('#acadPlayView') and ov <= 0, ov)
        pg2.screenshot(path=str(SHOTS / 'v45-s10-landscape-study.png'))
        R.chk('S27 콘솔 오류 0', len(errs) == 0, errs[:4])
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
