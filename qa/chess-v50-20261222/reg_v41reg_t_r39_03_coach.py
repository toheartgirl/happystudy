#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 R39-03 — 같은 대국 ID 의 킹냥이 리포트 분석은 한 번만 누적되는지.

아기 냥이 상대 백 선공: 양쪽 5수씩 → 기권 → 이 판 계속 보기 → 무르기(8수) → 홈 → 새로고침
→ 이어서 두기 → 재기권 → 홈 → 새로고침 → 리포트.
일반 전적 1패 · 리포트 1판 1패 · 습관 태그 1회. 이어서 '새 판'을 따로 기권하면 2판 2패.
"""
import json, sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq, tap_sel

PORT = 10117
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r39-03')


def coach_state(pg):
    return pg.evaluate("() => { const s=__ccCoach.state(); return {games:s.games, wins:s.wins, losses:s.losses, tags:s.tagCounts, hasLast:!!s.last}; }")


def wait_ai(pg, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = pg.evaluate("() => ({turn:st.turn, thinking:thinking, over:over, n:moveLog.length})")
        if s['over'] or (s['turn'] == 'w' and not s['thinking'] and s['n'] % 2 == 0):
            return s
        pg.wait_for_timeout(120)
    return pg.evaluate("() => ({turn:st.turn, thinking:thinking, over:over, n:moveLog.length, timeout:true})")


def play_five(pg):
    """백 5수(1:e2e4, 2:퀸 조기 출동, 3~5:안전한 개발 수) — AI 응수 포함 10수."""
    for i in range(5):
        pg.evaluate("""(i) => {
          const lm = legalMoves(st);
          const S = (n) => (8 - parseInt(n[1], 10)) * 8 + (n.charCodeAt(0) - 97);
          const pick = (a,b) => lm.find(m => m.from===S(a) && m.to===S(b));
          let mv = null;
          if (i === 0) mv = pick('e2','e4') || lm[0];
          else if (i === 1) {
            mv = pick('d1','h5') || pick('d1','f3') || pick('d1','g4') || pick('d1','e2') || lm.find(m => st.b[m.from].c==='w' && st.b[m.from].t==='q') || lm[0];
          } else {
            const cand = [['g1','f3'],['f1','c4'],['b1','c3'],['d2','d3'],['d2','d4'],['c2','c3'],['f1','b5'],['c1','e3']];
            for (const c of cand) { mv = pick(c[0], c[1]); if (mv) break; }
            if (!mv) mv = lm[0];
          }
          commitMove(mv);
        }""", i)
        st = wait_ai(pg)
        if st.get('over') or st['n'] != (i + 1) * 2:
            return i, st
    return 5, pg.evaluate("() => ({turn:st.turn, thinking:thinking, over:over, n:moveLog.length})")


def resign_and_wait(pg):
    pg.click('#resignBtn'); pg.wait_for_timeout(250)
    # 코치 분석(60ms 뒤 엔진 분석)이 끝난다: last 가 생기고 카드가 보인다
    t0 = time.time()
    while time.time() - t0 < 6.0:
        ok = pg.evaluate("() => { const s=__ccCoach.state(); return !!(s.last && s.last.ok) && !document.getElementById('endCoach').hidden; }")
        if ok:
            break
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(150)


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        pg.evaluate("""() => { localStorage.clear(); localStorage.setItem('catchess_lang','ko'); setLang('ko');
          localStorage.removeItem('catchess_coach_v1'); localStorage.removeItem('catchess_wins'); localStorage.removeItem('catchess_losses');
          diff='easy'; quickStart('ai'); }"""); pg.wait_for_timeout(400)
        init = pg.evaluate("() => ({mode:mode, diff:diff, my:meColor(), turn:st.turn, gid:gameId})")
        R.chk('아기 냥이(easy) 상대 백 선공 시작', init['mode'] == 'ai' and init['diff'] == 'easy' and init['my'] == 'w' and init['turn'] == 'w' and bool(init['gid']), init)
        gid1 = init['gid']

        n, st = play_five(pg)
        after5 = pg.evaluate("() => ({n:moveLog.length, turn:st.turn, over:over, gid:gameId, q:moveLog.filter(m=>m.p==='q').length})")
        R.chk('양쪽 다섯 번씩 10수 둠 · 종료 안 됨', n == 5 and after5['n'] == 10 and not after5['over'] and after5['gid'] == gid1, after5)
        R.chk('아직 일반 전적·리포트 0', pg.evaluate("() => [localStorage.getItem('catchess_losses'), __ccCoach.state().games]") == [None, 0], pg.evaluate("() => [localStorage.getItem('catchess_losses'), __ccCoach.state().games]"))

        # 1) 첫 기권
        resign_and_wait(pg)
        c1 = coach_state(pg)
        gen1 = pg.evaluate("() => ({losses:localStorage.getItem('catchess_losses'), wins:localStorage.getItem('catchess_wins'), cg:countedGame, gid:gameId})")
        R.chk('첫 기권: 일반 전적 1패 · countedGame', gen1['losses'] == '1' and gen1['cg'] is True and gen1['gid'] == gid1, gen1)
        R.chk('첫 기권: 리포트 1판 1패 · 습관 태그 1회 이상', c1['games'] == 1 and c1['losses'] == 1 and c1['hasLast'] and sum(c1['tags'].values()) >= 1, c1)
        R.chk('첫 기권: 퀸 조기 출동 태그(early_queen) 잡힘', c1['tags'].get('early_queen', 0) >= 1, c1['tags'])
        pg.screenshot(path=str(SHOTS / 'r3903-first-loss.png'))

        # 2) 이 판 계속 보기 → 무르기 → 홈
        pg.click('#endClose'); pg.wait_for_timeout(250)
        pg.click('#undoBtn'); pg.wait_for_timeout(450)
        u1 = pg.evaluate("() => ({over:over, n:moveLog.length, gid:gameId, cg:countedGame, turn:st.turn})")
        R.chk('계속 보기 → 무르기: 8수 남음 · 같은 대국 ID · countedGame 유지', u1['n'] == 8 and u1['gid'] == gid1 and u1['cg'] is True and u1['over'] is False, u1)
        pg.click('#homeBtn'); pg.wait_for_timeout(250)
        if pg.evaluate("() => !document.getElementById('leaveOvl').hidden"):
            pg.click('#leaveYes'); pg.wait_for_timeout(400)
        R.chk('홈 복귀', pg.evaluate("() => screen") == 'home')

        # 3) 새로고침 → 이어서 두기
        pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(650)
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.click('#homeResume'); pg.wait_for_timeout(550)
        rs = pg.evaluate("() => ({screen:screen, gid:gameId, cg:countedGame, n:moveLog.length, over:over, turn:st.turn})")
        R.chk('새로고침 → 이어서 두기: 같은 대국 ID · 8수 복원', rs['screen'] == 'game' and rs['gid'] == gid1 and rs['n'] == 8 and rs['over'] is False and rs['cg'] is True, rs)

        # 4) 재기권
        resign_and_wait(pg)
        c2 = coach_state(pg)
        gen2 = pg.evaluate("() => ({losses:localStorage.getItem('catchess_losses'), cg:countedGame, gid:gameId, raw:JSON.parse(localStorage.getItem('catchess_coach_v1'))})")
        R.chk('재기권: 일반 전적 그대로 1패 (중복 없음)', gen2['losses'] == '1' and gen2['gid'] == gid1, gen2['losses'])
        R.chk('재기권: 리포트 여전히 1판 1패 (2판 2패 아님)', c2['games'] == 1 and c2['losses'] == 1, c2)
        R.chk('재기권: 습관 태그 누적 그대로 (1회만 반영)', c2['tags'] == c1['tags'], (c1['tags'], c2['tags']))
        R.chk('저장값에 같은 대국 ID 가 한 번만(seen) 기록', gen2['raw']['games'] == 1 and len(gen2['raw'].get('seen', {})) == 1 and gid1 in gen2['raw'].get('seen', {}), {k: gen2['raw'].get(k) for k in ('games', 'losses', 'seen')})
        pg.screenshot(path=str(SHOTS / 'r3903-second-loss.png'))

        # 5) 홈 → 새로고침 → 리포트 화면 숫자 (결과창의 홈 버튼)
        pg.click('#endSetup'); pg.wait_for_timeout(450)
        R.chk('결과창 홈 버튼 → 홈', pg.evaluate("() => screen") == 'home', pg.evaluate("() => screen"))
        pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(650)
        pg.click('#titlePlay'); pg.wait_for_timeout(350)
        pill = pg.evaluate("() => document.getElementById('homeCoachPill').textContent")
        R.chk('홈 스승님 타일: 1판', pill == '1판', pill)
        pg.click('#homeCoach'); pg.wait_for_timeout(450)
        rep = pg.evaluate("() => ({open:!document.getElementById('coachOvl').hidden, stat:[...document.querySelectorAll('#coachBody .crstat span')].map(s=>({k:s.childNodes[0].textContent.trim(), v:s.querySelector('b').textContent})), hits:[...document.querySelectorAll('#coachBody .crhit .rtx i')].map(e=>e.textContent)})")
        stat = {x['k']: x['v'] for x in rep['stat']}
        R.chk('리포트 화면: 총 대국 1 · 승 0 · 패 1', rep['open'] and stat.get('총 대국') == '1' and stat.get('승') == '0' and stat.get('패') == '1', rep['stat'])
        R.chk('리포트 습관 문구 "최근 기록 1회" (2회 아님)', any('1회' in h for h in rep['hits']) and not any('2회' in h for h in rep['hits']), rep['hits'])
        pg.screenshot(path=str(SHOTS / 'r3903-report.png'))
        pg.click('#coachClose'); pg.wait_for_timeout(250)

        # 6) 새 판(별도 대국 ID)을 따로 기권하면 2판 2패로 늘어야 한다
        pg.evaluate("() => { diff='easy'; quickStart('ai'); }"); pg.wait_for_timeout(400)
        gid2 = pg.evaluate("() => gameId")
        R.chk('새 판: 새 대국 ID 발급', gid2 != gid1 and bool(gid2), (gid1, gid2))
        play_five(pg)
        resign_and_wait(pg)
        c3 = coach_state(pg)
        gen3 = pg.evaluate("() => localStorage.getItem('catchess_losses')")
        R.chk('새 판 기권: 일반 전적 2패 · 리포트 2판 2패', gen3 == '2' and c3['games'] == 2 and c3['losses'] == 2, (gen3, c3))
        R.chk('새 판은 다른 대국 ID 로 한 번 더 누적(early_queen 1→2, 모든 태그가 최소 이전 값 이상)',
              c3['tags'].get('early_queen', 0) == c1['tags'].get('early_queen', 0) + 1 and all(c3['tags'].get(k, 0) >= c1['tags'].get(k, 0) for k in c1['tags']), (c1['tags'], c3['tags']))

        R.chk('R39-03 페이지 오류 0', not errs, errs[:2])
        ctx.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
