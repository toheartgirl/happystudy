#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v42 R41-02 — AI 리포트 seen 저장·정렬 시 밀리초 타임스탬프 32비트 변환(|0) 제거 확인.

Codex v41 재검수 재현:
  AI 대국을 끝내고 같은 판을 무른 뒤 재기권 → 이어서 다른 AI 판을 기권 →
  첫 판의 seen.t 가 음수(-1928284188)로 뒤집히지 않고 숫자 그대로 유지되는지.
추가: 205개 시드 + 새 1판 = 206개에서 최신 200개만 남기고 오래된 6개를 지우는지,
      남은 시각이 전부 양수 원래 값 그대로인지.
"""
import json, sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res

PORT = 10147
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r41-02')


def wait_ai(pg, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = pg.evaluate("() => ({turn:st.turn, thinking:thinking, over:over, n:moveLog.length})")
        if s['over'] or (s['turn'] == 'w' and not s['thinking'] and s['n'] % 2 == 0):
            return s
        pg.wait_for_timeout(120)
    return pg.evaluate("() => ({turn:st.turn, thinking:thinking, over:over, n:moveLog.length, timeout:true})")


def play_five(pg):
    for i in range(5):
        pg.evaluate("""(i) => {
          const S=(n)=>(8-parseInt(n[1],10))*8+(n.charCodeAt(0)-97);
          const lm = legalMoves(st);
          const pick=(a,b)=>lm.find(m=>m.from===S(a)&&m.to===S(b));
          let mv = null;
          if (i === 0) mv = pick('e2','e4') || lm[0];
          else if (i === 1) {
            mv = pick('d1','h5') || pick('d1','f3') || pick('d1','g4') || pick('d1','e2') || lm.find(m => st.b[m.from].c==='w' && st.b[m.from].t==='q') || lm[0];
          } else {
            const cand=[['g1','f3'],['f1','c4'],['b1','c3'],['d2','d3'],['d2','d4'],['c2','c3'],['f1','b5'],['c1','e3']];
            for (const c of cand) { mv = pick(c[0], c[1]); if (mv) break; }
            if (!mv) mv = lm[0];
          }
          commitMove(mv);
        }""", i)
        st = wait_ai(pg)
        if st.get('over'):
            break


def resign_and_wait(pg):
    pg.click('#resignBtn'); pg.wait_for_timeout(250)
    t0 = time.time()
    while time.time() - t0 < 8.0:
        ok = pg.evaluate("() => { const s=__ccCoach.state(); return !!(s.last && s.last.ok) && !document.getElementById('endCoach').hidden; }")
        if ok:
            break
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(200)


def raw(pg):
    return pg.evaluate("() => JSON.parse(localStorage.getItem('catchess_coach_v1')||'null')")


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
          localStorage.removeItem('catchess_coach_v1'); diff='easy'; quickStart('ai'); }"""); pg.wait_for_timeout(400)
        gid1 = pg.evaluate("() => gameId")
        R.chk('S0 첫 AI 판 시작(백 선공)', pg.evaluate("() => mode==='ai' && meColor()==='w' && st.turn==='w'") and bool(gid1), gid1)

        # 1) 첫 기권 → 리포트 1판
        play_five(pg); resign_and_wait(pg)
        r1 = raw(pg)
        t1 = r1['seen'][gid1]['t']
        R.chk('S1 첫 기권: seen 시각이 양수 밀리초(>=1.6e12, 13자리) — 음수 아님', isinstance(t1, int) and t1 >= 1600000000000, (t1, type(t1).__name__))
        R.chk('S1b lastAt 도 양수 밀리초', isinstance(r1['lastAt'], int) and r1['lastAt'] >= 1600000000000, r1['lastAt'])
        R.chk('S1c 첫 기권: 1판 1패', r1['games'] == 1 and r1['losses'] == 1 and len(r1['seen']) == 1, (r1['games'], r1['losses'], list(r1['seen'].keys())))
        c1 = pg.evaluate("() => __ccCoach.state()")
        pg.screenshot(path=str(SHOTS / 'r41-02-first-report.png'))

        # 2) 같은 판 계속 보기 → 무르기 → 재기권
        pg.click('#endClose'); pg.wait_for_timeout(250)
        pg.click('#undoBtn'); pg.wait_for_timeout(450)
        resign_and_wait(pg)
        r2 = raw(pg)
        t2 = r2['seen'][gid1]['t']
        R.chk('S2 같은 판 재기권: seen 시각 유지(숫자 그대로, 음수 아님)', isinstance(t2, int) and t2 >= 1600000000000 and t2 == t1, (t1, t2))
        R.chk('S2b 같은 판 재기권: 판수·태그 중복 없음(1판 1패·태그 그대로)',
              r2['games'] == 1 and r2['losses'] == 1 and r2['tags'] == r1['tags'] and len(r2['seen']) == 1, (r2['games'], r2['losses'], r2['tags']))

        # 3) 다른 AI 판을 따로 기권 — 이 시점에 첫 판 seen.t 가 그대로여야 한다 (v41: -1928284188)
        pg.click('#endSetup'); pg.wait_for_timeout(450)
        pg.evaluate("() => { diff='easy'; quickStart('ai'); }"); pg.wait_for_timeout(400)
        gid2 = pg.evaluate("() => gameId")
        R.chk('S3 새 판: 다른 대국 ID', gid2 != gid1 and bool(gid2), (gid1, gid2))
        play_five(pg); resign_and_wait(pg)
        r3 = raw(pg)
        t3 = r3['seen'][gid1]['t']
        t4 = r3['seen'][gid2]['t']
        R.chk('S4 다른 판 기권 뒤에도 첫 판 seen.t 그대로(양수, -1928284188 아님)',
              t3 == t1 and isinstance(t3, int) and t3 > 0, (t1, t3))
        R.chk('S5 새 판 seen.t 도 양수 밀리초 · 2판 2패 · seen 2개',
              isinstance(t4, int) and t4 >= 1600000000000 and r3['games'] == 2 and r3['losses'] == 2 and len(r3['seen']) == 2, (t4, r3['games'], r3['losses']))
        R.chk('S5b lastAt 양수 밀리초', isinstance(r3['lastAt'], int) and r3['lastAt'] >= 1600000000000, r3['lastAt'])
        pg.screenshot(path=str(SHOTS / 'r41-02-second-report.png'))

        # 4) 새로고침(load) + 한 판 더(load→save 사이클) — 모든 시각이 그대로 양수
        pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(650)
        st_loaded = pg.evaluate("() => { const s=__ccCoach.state(); return {games:s.games, losses:s.losses}; }")
        R.chk('S6 새로고침 뒤 리포트 2판 유지', st_loaded == {'games': 2, 'losses': 2}, st_loaded)
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.evaluate("() => { diff='easy'; quickStart('ai'); }"); pg.wait_for_timeout(400)
        gid3 = pg.evaluate("() => gameId")
        play_five(pg); resign_and_wait(pg)
        r4 = raw(pg)
        R.chk('S7 세 번째 판 뒤에도 기존 두 판 시각 그대로(load→save 무손실)',
              r4['seen'][gid1]['t'] == t1 and r4['seen'][gid2]['t'] == t4 and isinstance(r4['seen'][gid3]['t'], int) and r4['seen'][gid3]['t'] > 0,
              (r4['seen'][gid1]['t'], r4['seen'][gid2]['t'], r4['seen'][gid3]['t']))
        R.chk('S7b 3판 3패 · seen 3개', r4['games'] == 3 and r4['losses'] == 3 and len(r4['seen']) == 3, (r4['games'], r4['losses']))

        # 5) 201판 이상 — 205개 시드 + 새 1판 = 206 → 최신 200개만, 오래된 6개 삭제, 시각 원래 값 보존
        pg.click('#endSetup'); pg.wait_for_timeout(400)
        base_t = 1700000000000
        pg.evaluate("""(base) => {
          const seen = {};
          for (let i = 0; i < 205; i++) seen['seed' + i] = { t: base + i * 86400000, r: 'loss' };   // 하루 간격, 전부 13자리
          localStorage.setItem('catchess_coach_v1', JSON.stringify({ v:1, games:205, wins:0, losses:205, draws:0, tags:{ early_queen: 205 }, lastAt: base + 204*86400000, seen: seen }));
        }""", base_t)
        pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(650)
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.evaluate("() => { diff='easy'; quickStart('ai'); }"); pg.wait_for_timeout(400)
        gidN = pg.evaluate("() => gameId")
        play_five(pg); resign_and_wait(pg)
        r5 = raw(pg)
        seen5 = r5['seen']
        removed = sorted(set('seed%d' % i for i in range(205)) - set(seen5.keys()))
        R.chk('S8 206개 → 최신 200개만 유지(오래된 6개 삭제: seed0~seed5)', len(seen5) == 200 and removed == ['seed0', 'seed1', 'seed2', 'seed3', 'seed4', 'seed5'], (len(seen5), removed[:8]))
        bad = [k for k, v in seen5.items() if not (isinstance(v.get('t'), (int, float)) and v['t'] >= 1600000000000)]
        R.chk('S9 남은 200개 시각 전부 양수 원래 값 그대로(음수·뒤집힘 0)', not bad, bad[:3])
        kept_ok = all(seen5['seed%d' % i]['t'] == base_t + i * 86400000 for i in range(6, 205))
        R.chk('S10 시드 시각 값 변질 0(seed6~seed204 원래 값)', kept_ok, seen5.get('seed6'))
        R.chk('S11 새 판은 남아 있고 시각 양수(최신)', gidN in seen5 and isinstance(seen5[gidN]['t'], int) and seen5[gidN]['t'] >= 1600000000000, seen5.get(gidN))
        R.chk('S12 206판 집계·lastAt 양수', r5['games'] == 206 and isinstance(r5['lastAt'], int) and r5['lastAt'] >= 1600000000000, (r5['games'], r5['lastAt']))

        # 6) 같은 판 중복 방지(장기 저장 상태에서) — 방금 새 판 gidN 을 무르고 재기권해도 206 그대로
        pg.click('#endClose'); pg.wait_for_timeout(250)
        pg.click('#undoBtn'); pg.wait_for_timeout(450)
        resign_and_wait(pg)
        r6 = raw(pg)
        R.chk('S13 무르기 후 재기권: 206판 유지 · seen 200개 · gidN 시각 그대로',
              r6['games'] == 206 and len(r6['seen']) == 200 and r6['seen'][gidN]['t'] == seen5[gidN]['t'], (r6['games'], len(r6['seen']), r6['seen'].get(gidN)))
        R.chk('S14 페이지 오류 0', not errs, errs[:2])
        ctx.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
