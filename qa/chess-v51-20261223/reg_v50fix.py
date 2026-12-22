#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — 이슈 #4 Codex v49 재검수(R49-01~05) 해설 수정 + 같은 종류 오류 2건 화면 검증.

오페라 게임 4/33 · 12/33 · 25/33 · 28/33, 사베드라 11/13(룩 정답), M02 6/7(3...Nf6), M04 7/13(4.Nc3)
화면을 직접 캡처하고, KO/EN 새 문구·옛 오류 문구 0·콘솔 오류 0·'먼지' 노출 0을 확인한다.
"""
import sys, re, json, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10283
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
QA = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223')
PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
R = Res('v51-fixes')
HANGUL = re.compile('[\uac00-\ud7a3]')


def tap(pg, s, wait=130):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def mst(pg):
    return pg.evaluate("() => __ccAcad.state().master")


def msg(pg):
    return pg.inner_text('#acadMsg')


def next_to_pending(pg, limit=45):
    for _ in range(limit):
        s = mst(pg)
        if s['pending'] or s['atEnd']:
            return s
        pg.click('#acadNextBtn'); pg.wait_for_timeout(60)
    return mst(pg)


def step_next(pg, n):
    for _ in range(n):
        pg.click('#acadNextBtn'); pg.wait_for_timeout(70)


def no_munji(pg):
    return '먼지' not in pg.inner_text('body') and '먼지' not in pg.title()


def shot(pg, name, full=True):
    p = SHOTS / name
    pg.screenshot(path=str(p), full_page=full)
    return str(p)


def open_master(pg, mid):
    # 목록 화면이 아니면 목록으로
    if pg.is_visible('#acadPlayView'):
        pg.click('#acadPlayBack'); pg.wait_for_timeout(220)
    pg.click('#acadListView .row[data-master="%s"]' % mid); pg.wait_for_timeout(300)


def to_list(pg):
    if pg.is_visible('#acadPlayView'):
        pg.click('#acadPlayBack'); pg.wait_for_timeout(220)
    if pg.is_visible('#acadMasterListView'):
        pass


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

        # 소스 먼지 0 · 버전
        raw = PUB.read_text(encoding='utf-8')
        R.chk('F0 공개본 소스 먼지 0 · ver v51 · 🧪 0', '먼지' not in raw and "ver: 'v51'" in raw and raw.count('🧪') == 0,
              (raw.count('먼지'), raw.count('🧪')))

        pg.click('#titlePlay'); pg.wait_for_timeout(280)
        pg.click('#homeAcademy'); pg.wait_for_timeout(350)
        va = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return {ok:v.ok, masters:v.masters, counts:v.counts, ver:__ccAcad.ver}; }")
        R.chk('F1 부팅·verifyAll: 212 보존 + 명국 5선 legal/SAN 통과 · ver v51',
              va['ok'] and va['ver'] == 'v51' and va['counts'] == {'lessons': 12, 'steps': 55, 'puzzles': 200, 'total': 212}
              and va['masters']['ok'] and all(g['legal'] and g['sanOk'] and not g['bad'] for g in va['masters']['games']),
              (va['ver'], va['counts'], va['masters']['ok']))
        pg.click('#acadMaster'); pg.wait_for_timeout(280)

        # ── 오페라 게임 M01 ──
        open_master(pg, 'M01')

        # R49-01: 4/33 (2...d6)
        step_next(pg, 4)
        m = msg(pg); cnt = pg.inner_text('#acadItemCnt')
        R.chk('F2 오페라 4/33 (2...d6): "f8 비숍의 길을 막아요"·"c8 비숍의 길은 열려 있어 3...Bg4" · 옛 오류(c8 막힘) 0',
              mst(pg)['ply'] == 4 and cnt == '4/33' and 'f8 비숍의 길을 막아요' in m and 'c8 비숍의 길은 열려' in m
              and '3...Bg4' in m and 'c8 비숍의 길을 막' not in m, (cnt, m[:140]))
        s1 = shot(pg, 'v51-01-opera-04.png')
        R.chk('F2b 4/33 화면 먼지 0', no_munji(pg))

        # R49-02: 12/33 (6...Nf6)
        step_next(pg, 8)
        m = msg(pg); cnt = pg.inner_text('#acadItemCnt')
        R.chk('F3 오페라 12/33 (6...Nf6): "f3 퀸이 f7을 노리는 길을 막아" 간접 방어 · 옛 오류(f7 지키러) 0',
              mst(pg)['ply'] == 12 and cnt == '12/33' and 'f6로 와서 f3 퀸이 f7을 노리는 길을 막아요' in m
              and '간접적으로 지켜요' in m and 'f7을 지키러' not in m, (cnt, m[:140]))
        s2 = shot(pg, 'v51-02-opera-12.png')
        R.chk('F3b 12/33 화면 먼지 0', no_munji(pg))

        # 22수 핵심 수 12.O-O-O → 직접 두기
        s = next_to_pending(pg)
        R.chk('F4 22수 핵심 수 12.O-O-O 대기', s['ply'] == 22 and s['pending'], s)
        tap(pg, 'e1'); tap(pg, 'c1', 220)

        # R49-03: 25/33 (13.Rxd7)
        step_next(pg, 2)
        m = msg(pg); cnt = pg.inner_text('#acadItemCnt')
        R.chk('F5 오페라 25/33 (13.Rxd7): 룩·퀸·나이트 모두 d7 되잡기 가능 · 실전은 룩 · 옛 오류 0',
              mst(pg)['ply'] == 25 and cnt == '25/33' and '룩뿐 아니라 퀸이나 나이트로도 d7을 되잡을 수 있어요' in m
              and '실전에서는 룩으로 되잡았어요' in m and '반드시 되잡아야' not in m, (cnt, m[:150]))
        s3 = shot(pg, 'v51-03-opera-25.png')
        R.chk('F5b 25/33 화면 먼지 0', no_munji(pg))

        # R49-04: 28/33 (14...Qe6)
        step_next(pg, 3)
        m = msg(pg); cnt = pg.inner_text('#acadItemCnt')
        R.chk('F6 오페라 28/33 (14...Qe6): "d7 룩을 대각선으로 지켜요" · 옛 오류(d줄을 막아요) 0',
              mst(pg)['ply'] == 28 and cnt == '28/33' and 'e6로 와서 d7 룩을 대각선으로 지켜요' in m
              and 'd줄을 막아요' not in m, (cnt, m[:140]))
        s4 = shot(pg, 'v51-04-opera-28.png')
        R.chk('F6b 28/33 화면 먼지 0', no_munji(pg))

        # 30수 핵심 수 16.Qb8+ → 32수 핵심 수 17.Rd8# 완주
        s = next_to_pending(pg)
        R.chk('F7 30수 핵심 수 16.Qb8+ 대기', s['ply'] == 30 and s['pending'], s)
        tap(pg, 'b3'); tap(pg, 'b8', 220)
        s = next_to_pending(pg)
        R.chk('F7b 32수 핵심 수 17.Rd8# 대기 (16...Nxb8)', s['ply'] == 32 and s['pending'] and '16... Nxb8' in msg(pg), (s, msg(pg)[:100]))
        tap(pg, 'd1'); tap(pg, 'd8', 220)
        s = mst(pg)
        R.chk('F7c 오페라 완주(33수·done·공격의 교과서)', s['ply'] == 33 and s['done'] and '공격의 교과서' in msg(pg), (s, msg(pg)[:80]))

        # ── 사베드라 M05: 11/13 룩 정답 (R49-05) ──
        open_master(pg, 'M05')
        s = next_to_pending(pg)
        R.chk('F8 사베드라 10수 핵심 수 승급 대기', s['ply'] == 10 and s['pending'] and '어떤 말로 바꿀지 골라 보세요' in msg(pg), s)
        tap(pg, 'c7'); tap(pg, 'c8', 200)
        pg.click('.acadmpbtn[data-promo="q"]'); pg.wait_for_timeout(180)
        mq = msg(pg)
        R.chk('F8b 퀸 오답 풀이: ...Rc4+! → 7.Qxc4 스테일메이트(무승부) 안내 유지',
              'Rc4+' in mq and '7.Qxc4' in mq and '스테일메이트' in mq, mq[:160])
        pg.click('.acadmpbtn[data-promo="r"]'); pg.wait_for_timeout(240)
        m = msg(pg); cnt = pg.inner_text('#acadItemCnt')
        R.chk('F9 사베드라 11/13 (6.c8=R) 룩 정답: ...Rc4+! 체크 → 7.Qxc4 순간 스테일메이트(무승부) 명시 · Ra8# 위협 · 옛 모호 문구 0',
              mst(pg)['ply'] == 11 and cnt == '11/13' and '✨ 정답이에요! 6. c8=R' in m
              and '...Rc4+!로 체크하고' in m and '7.Qxc4로 받는 순간 스테일메이트(무승부)' in m
              and 'Ra8#' in m and '...Rc4+로 스테일메이트가 됐어요' not in m, (cnt, m[:200]))
        s5 = shot(pg, 'v51-05-saavedra-11.png')
        R.chk('F9b 11/13 화면 먼지 0', no_munji(pg))

        # ── 추가 보정: M02 6/7 (3...Nf6) · M04 7/13 (4.Nc3) ──
        open_master(pg, 'M02')
        s = next_to_pending(pg)
        R.chk('F10 M02 4수 핵심 3.Qh5 대기', s['ply'] == 4 and s['pending'], s)
        tap(pg, 'd1'); tap(pg, 'h5', 200)
        step_next(pg, 1)                                  # 3...Nf6 → 6수 pending
        s = mst(pg); m = msg(pg)
        R.chk('F11 M02 6수 (3...Nf6): h5 퀸 공격일 뿐 f7은 지켜지지 않아요(킹 하나뿐) · 3...g6! 안내 · 옛 오류 0',
              s['ply'] == 6 and s['pending'] and 'h5의 퀸을 공격하지만, f7은 지켜지지 않아요' in m and '킹 하나뿐' in m
              and '3...g6!' in m and 'f7을 지키려' not in m, (s, m[:160]))
        s6 = shot(pg, 'v51-06-m02-06.png', full=False)
        R.chk('F11b M02 6수 화면 먼지 0', no_munji(pg))

        open_master(pg, 'M04')
        step_next(pg, 7)                                  # 4.Nc3 (7수)
        m = msg(pg); cnt = pg.inner_text('#acadItemCnt')
        R.chk('F12 M04 7/13 (4.Nc3): "레갈은 나이트를 하나 더 전개해요" · 옛 오류 "모피" 0',
              mst(pg)['ply'] == 7 and cnt == '7/13' and '레갈은 나이트를 하나 더 전개해요' in m and '모피' not in m, (cnt, m[:120]))

        # ── EN 모드: 바뀐 7개 문구 영문 확인 + 한글 0자 ──
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(260)
        open_master(pg, 'M01')
        step_next(pg, 4); m = msg(pg)
        R.chk('E1 EN 오페라 4/33: blocks the f8 bishop · c8 diagonal open · 3...Bg4 · 한글 0자',
              'blocks the f8 bishop' in m and "c8 bishop's diagonal stays open" in m and '3...Bg4' in m
              and not HANGUL.search(pg.inner_text('#acadPlayView')), [c for c in pg.inner_text('#acadPlayView') if HANGUL.match(c)][:5])
        step_next(pg, 8); m = msg(pg)
        R.chk('E2 EN 오페라 12/33: blocking the f3 queen\'s path to f7 — indirect defence · 한글 0자',
              "blocking the f3 queen's path to f7" in m and 'indirect defence of f7' in m
              and not HANGUL.search(pg.inner_text('#acadPlayView')), m[:140])
        next_to_pending(pg); tap(pg, 'e1'); tap(pg, 'c1', 200); step_next(pg, 2); m = msg(pg)
        R.chk('E3 EN 오페라 25/33: rook, the queen or even the knight · in the game, the rook recaptured · 한글 0자',
              'rook, the queen or even the knight' in m and 'in the game, the rook recaptured' in m
              and not HANGUL.search(pg.inner_text('#acadPlayView')), m[:150])
        step_next(pg, 3); m = msg(pg)
        R.chk('E4 EN 오페라 28/33: defend the d7 rook along the diagonal · 한글 0자',
              'defend the d7 rook along the diagonal' in m and not HANGUL.search(pg.inner_text('#acadPlayView')), m[:130])
        open_master(pg, 'M05')
        next_to_pending(pg); tap(pg, 'c7'); tap(pg, 'c8', 180)
        pg.click('.acadmpbtn[data-promo="r"]'); pg.wait_for_timeout(220)
        m = msg(pg)
        R.chk('E5 EN 사베드라 11/13: ...Rc4+! and 7.Qxc4 would be stalemate (a draw) on the spot · Ra8# · 한글 0자',
              '...Rc4+!' in m and '7.Qxc4 would be stalemate (a draw) on the spot' in m and 'Ra8# is threatened' in m
              and not HANGUL.search(pg.inner_text('#acadPlayView')), [c for c in m if HANGUL.match(c)][:6])
        s7 = shot(pg, 'v51-07-en-saavedra-11.png')
        open_master(pg, 'M02')
        next_to_pending(pg); tap(pg, 'd1'); tap(pg, 'h5', 180); step_next(pg, 1); m = msg(pg)
        R.chk('E6 EN M02 6/7: attacks the queen on h5 but leaves f7 undefended · only the king guards it · 한글 0자',
              'attacks the queen on h5 but leaves f7 undefended' in m and 'only the king guards it' in m
              and not HANGUL.search(pg.inner_text('#acadPlayView')), m[:150])
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(200)

        R.chk('F13 콘솔·페이지 오류 0', not errs, errs[:3])
        R.chk('F14 캡처 저장', all(pathlib.Path(p).exists() for p in [s1, s2, s3, s4, s5, s6, s7]),
              [pathlib.Path(p).name for p in [s1, s2, s3, s4, s5, s6, s7]])
        ctx.close(); br.close()

    ok, tot = R.dump()
    print('shots:', [str(SHOTS / n) for n in ['v51-01-opera-04.png', 'v51-02-opera-12.png', 'v51-03-opera-25.png', 'v51-04-opera-28.png', 'v51-05-saavedra-11.png']])


if __name__ == '__main__':
    main()
