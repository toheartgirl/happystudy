#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — 🏆 명국 따라 두기(세계 체스 명국 5선) 검증.

  ① 허브 카드 → 명국 목록 5선 (완주 표시·수순 칸수) · 뒤로가기
  ② 오페라 게임(M01): 한 수씩 ▶ 다음 / ◀ 이전 · 핵심 수 3개(12.O-O-O · 16.Qb8+ · 17.Rd8#)
     직접 판에서 찾아 두기(오답 되돌림 · 힌트 ring/star) · 완주 저장 · 완주 문구
  ③ 4수 체크메이트 함정(M02) 완주 · 레갈의 함정(M04) 핵심 수 3개 완주
  ④ 스콜라스 메이트 방어(M03): 흑 차례 핵심 수 3...g6! 을 검은 폰으로 직접 두기
  ⑤ 엔드게임 명장면(M05): 6.c8=R!! 승급 말 고르기(퀸 오답 → 스테일메이트 해설 · 룩 정답)
  ⑥ verifyAll(마스터 포함) · 진행 212 분리 저장 · 허브 5/5
  ⑦ EN 모드: 한글 0자 · 키보드(방향키·Enter)로 핵심 수 두기 · 가로 740×360 레이아웃
"""
import sys, re, json
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10183
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v51-master')
HANGUL = re.compile('[\uac00-\ud7a3]')


def tap(pg, s, wait=120):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def mst(pg):
    return pg.evaluate("() => __ccAcad.state().master")


def msg(pg):
    return pg.inner_text('#acadMsg')


def next_to_pending(pg, limit=40):
    for _ in range(limit):
        s = mst(pg)
        if s['pending'] or s['atEnd']:
            return s
        pg.click('#acadNextBtn'); pg.wait_for_timeout(70)
    return mst(pg)


def marks(pg):
    return pg.evaluate("""() => {
      function cellOf(cls){
        var all = document.querySelectorAll('#acadBoard .sq ' + cls);
        for (var i=0;i<all.length;i++){
          if (getComputedStyle(all[i]).display === 'none') continue;
          var s = all[i].closest('.sq'); if (s) return parseInt(s.getAttribute('data-i'), 10);
        }
        return null;
      }
      return { ring: cellOf('.acadsq-ring'), star: cellOf('.acadsq-star') };
    }""")


def piece_at(pg, name):
    return pg.evaluate("""(i) => {
      var c = document.querySelector('#acadBoard .sq[data-i="' + i + '"]');
      var pc = c ? c.querySelector('.pc') : null;
      if (!pc || getComputedStyle(pc).display === 'none') return '';
      return (pc.classList.contains('b') ? 'b' : 'w') + (pc.getAttribute('data-t') || '');
    }""", sq(name))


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

        # ── ① 허브·목록 ──
        hub_card = pg.inner_text('#acadMaster') if pg.locator('#acadMaster').count() else ''
        R.chk('H1 허브 🏆 명국 따라 두기 카드: 이름·부제·5선', pg.is_visible('#acadMaster') and '🏆' in hub_card and '명국 따라 두기' in hub_card and '세계 체스 명국 5선' in hub_card and '냥코치 해설' in hub_card, hub_card.replace('\n', ' | ')[:120])
        R.chk('H2 v48 허브 보존: 탭 2개 · 상황별 연습 칩 3개 · 공부대전 카드', pg.eval_on_selector_all('.acadtab', 'e=>e.length') == 2
              and pg.eval_on_selector_all('#acadHub .acadscnbtn', 'e=>e.map(x=>x.getAttribute("data-scn"))') == ['opening', 'rook', 'promo'] and pg.is_visible('#acadStudy'))
        va = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return {ok:v.ok, counts:v.counts, masters:v.masters, n:__ccAcad.masterList()}; }")
        R.chk('H3 verifyAll: 212 그대로 + 명국 5선 전부 합법수·SAN 일치·핵심 문구 완비', va['ok'] and va['counts'] == {'lessons': 12, 'steps': 55, 'puzzles': 200, 'total': 212}
              and va['masters']['ok'] and len(va['masters']['games']) == 5 and all(g['legal'] and g['sanOk'] and not g['bad'] for g in va['masters']['games']),
              (va['counts'], va['masters']['ok'], [g['bad'] for g in va['masters']['games']]))
        R.chk('H4 명국 구성: M01 33수(핵심 3) · M02 7수(2) · M03 8수(1) · M04 13수(3) · M05 13수(1)',
              [(g['id'], g['moves'], len(g['keys'])) for g in va['n']] == [('M01', 33, 3), ('M02', 7, 2), ('M03', 8, 1), ('M04', 13, 3), ('M05', 13, 1)]
              and [g['keys'] for g in va['n']] == [[22, 30, 32], [4, 6], [5], [8, 10, 12], [10]], va['n'])
        R.chk('H5 __ccAcad.ver = v51', pg.evaluate("() => __ccAcad.ver") == 'v51', pg.evaluate("() => __ccAcad.ver"))
        pg.screenshot(path=str(SHOTS / 'v51-01-hub.png'), full_page=True)

        pg.click('#acadMaster'); pg.wait_for_timeout(350)
        rows = pg.eval_on_selector_all('#acadListView .row', 'e=>e.map(x=>x.getAttribute("data-master")+"|"+x.innerText.replace(/\\n/g," / "))')
        R.chk('L1 목록: 명국 5선(오페라·4수 함정·방어·레갈·사베드라) · 수 칸수 배지 · 안내 문구',
              pg.is_visible('#acadListView') and len(rows) == 5 and rows[0].startswith('M01|1 / 🎭 / 오페라 게임') and '33수' in rows[0]
              and rows[4].startswith('M05|5 / 🏁 / 엔드게임 명장면') and '13수' in rows[4] and '핵심 수는 직접 판에서 찾아 두어요' in pg.inner_text('#acadListView'),
              rows[:2])
        pg.screenshot(path=str(SHOTS / 'v51-02-list.png'), full_page=True)
        pg.evaluate("() => __ccAcad.back()"); pg.wait_for_timeout(250)
        R.chk('L2 목록에서 뒤로가기 → 허브', pg.is_visible('#acadHub') and pg.evaluate("() => __ccAcad.state().view") == 'hub', pg.evaluate("() => __ccAcad.state().view"))

        # ── ② 오페라 게임 M01 ──
        pg.click('#acadMaster'); pg.wait_for_timeout(300)
        pg.click('#acadListView .row[data-master="M01"]'); pg.wait_for_timeout(400)
        s = mst(pg)
        R.chk('M01-a 시작: 제목·부제·0/33·소개·버튼 3개(힌트/◀ 이전/▶ 다음 수)·이전 비활성',
              pg.inner_text('#acadItemTitle') == '🎭 오페라 게임 — 모피의 명국' and pg.inner_text('#acadItemSub') == '1858 · 파리 오페라 극장 · 17수'
              and pg.inner_text('#acadItemCnt') == '0/33' and '1858년 파리 오페라 극장에서 폴 모피' in msg(pg)
              and pg.inner_text('#acadHintBtn') == '💡 힌트' and pg.inner_text('#acadRetryBtn') == '◀ 이전' and pg.inner_text('#acadNextBtn') == '▶ 다음 수'
              and pg.eval_on_selector('#acadRetryBtn', 'e=>e.disabled') and not pg.eval_on_selector('#acadNextBtn', 'e=>e.disabled')
              and s['ply'] == 0 and not s['pending'], s)
        pg.screenshot(path=str(SHOTS / 'v51-03-m01-start.png'), full_page=True)

        pg.click('#acadNextBtn'); pg.wait_for_timeout(140)
        R.chk('M01-b ▶ 다음 수: 1. e4 착수·해설·차례 흑 · 판에 e4 폰·개수 1/33',
              mst(pg)['ply'] == 1 and '1. e4' in msg(pg) and '중앙 폰' in msg(pg) and pg.inner_text('#acadItemCnt') == '1/33'
              and pg.evaluate("() => __ccAcad.state().turn") == 'b' and piece_at(pg, 'e4') == 'wp' and piece_at(pg, 'e2') == ''
              and not pg.eval_on_selector('#acadRetryBtn', 'e=>e.disabled'), (mst(pg), msg(pg)[:50]))
        pg.click('#acadRetryBtn'); pg.wait_for_timeout(140)
        R.chk('M01-c ◀ 이전: 0수로 되돌림 · e4 폰 e2로 복원 · 소개 문구 · 이전 비활성',
              mst(pg)['ply'] == 0 and '1858년 파리 오페라 극장' in msg(pg) and piece_at(pg, 'e2') == 'wp' and piece_at(pg, 'e4') == ''
              and pg.eval_on_selector('#acadRetryBtn', 'e=>e.disabled'), mst(pg))

        s = next_to_pending(pg)
        R.chk('M01-d 22수에서 핵심 수 12.O-O-O 멈춤: 다음 비활성 · 안내 "핵심 수"·흰 차례 · 22/33',
              s['ply'] == 22 and s['pending'] and pg.eval_on_selector('#acadNextBtn', 'e=>e.disabled')
              and '핵심 수를 찾아 보세요' in msg(pg) and '흰 차례' in msg(pg) and '캐슬링으로 킹을 안전하게' in msg(pg)
              and pg.inner_text('#acadItemCnt') == '22/33', (s, msg(pg)[:60]))
        pg.screenshot(path=str(SHOTS / 'v51-04-m01-key-castle.png'), full_page=True)

        tap(pg, 'a2'); tap(pg, 'a3', 180)
        s = mst(pg)
        R.chk('M01-e 오답(a2→a3): 되돌림(22수) · tries 1 · "조금 달라요" 안내 · 판 그대로(a2 폰)',
              s['ply'] == 22 and s['pending'] and s['tries'] == 1 and '조금 달라요' in msg(pg) and piece_at(pg, 'a2') == 'wp' and piece_at(pg, 'a3') == '', (s, msg(pg)[:70]))

        pg.click('#acadHintBtn'); pg.wait_for_timeout(160)
        mk = marks(pg)
        R.chk('M01-f 힌트: e1 ring · c1 star + 힌트 문장', mk == {'ring': sq('e1'), 'star': sq('c1')} and 'e1의 킹을 c1로' in msg(pg), (mk, msg(pg)[-40:]))
        pg.screenshot(path=str(SHOTS / 'v51-05-m01-hint.png'))

        tap(pg, 'e1'); tap(pg, 'c1', 220)
        s = mst(pg)
        R.chk('M01-g 정답 12.O-O-O: 23수 · 정답 문구·해설 · 킹 c1·룩 d1 · solved[22]',
              s['ply'] == 23 and not s['pending'] and 22 in s['solved'] and '✨ 정답이에요! 12. O-O-O' in msg(pg) and '룩은 d1로' in msg(pg)
              and piece_at(pg, 'c1') == 'wk' and piece_at(pg, 'd1') == 'wr' and piece_at(pg, 'a1') == '' and piece_at(pg, 'h1') == 'wr', (s, msg(pg)[:60]))
        pg.screenshot(path=str(SHOTS / 'v51-06-m01-solved.png'))

        # 16.Qb8+ (30수)까지 자동 진행
        s = next_to_pending(pg)
        R.chk('M01-h 30수에서 핵심 수 16.Qb8+ 멈춤: 퀸 희생 안내 · 직전 수 15...Nxd7 해설 · 다음 비활성',
              s['ply'] == 30 and s['pending'] and pg.eval_on_selector('#acadNextBtn', 'e=>e.disabled') and '퀸을 희생하는 멋진 수' in msg(pg)
              and '15... Nxd7' in msg(pg) and '되잡아요' in msg(pg), (s, msg(pg)[:90]))
        tap(pg, 'c1'); tap(pg, 'b1', 120)   # 오답(킹 c1→b1)
        s = mst(pg)
        R.chk('M01-i 오답(킹 c1→b1): 30수 유지 · tries 1', s['ply'] == 30 and s['pending'] and s['tries'] == 1, s)
        pg.click('#acadHintBtn'); pg.wait_for_timeout(140)
        mk = marks(pg)
        R.chk('M01-j 힌트: b3 ring · b8 star', mk == {'ring': sq('b3'), 'star': sq('b8')}, mk)
        tap(pg, 'b3'); tap(pg, 'b8', 220)
        s = mst(pg)
        R.chk('M01-k 정답 16.Qb8+: 31수 · 30 in solved · 해설(퀸을 버리는) · b8에 흰 퀸',
              s['ply'] == 31 and 30 in s['solved'] and '✨ 정답이에요! 16. Qb8+' in msg(pg) and '퀸을 버리는' in msg(pg) and piece_at(pg, 'b8') == 'wq', (s, msg(pg)[:50]))
        pg.click('#acadNextBtn'); pg.wait_for_timeout(140)   # 16...Nxb8
        s = mst(pg)
        R.chk('M01-l 16...Nxb8 자동 진행: 32수 · b8 흑 나이트 · 직전 수 해설(퀸을 잡아요) + 마지막 핵심 수 안내',
              s['ply'] == 32 and s['pending'] and piece_at(pg, 'b8') == 'bn' and '16... Nxb8' in msg(pg) and '퀸을 잡아요' in msg(pg)
              and '마지막 한 수' in msg(pg), (s, msg(pg)[:110]))
        tap(pg, 'd1'); tap(pg, 'd8', 220)
        s = mst(pg)
        R.chk('M01-m 정답 17.Rd8#: 완주(33수·atEnd·done) · 🏆 명국 완주! · 공격의 교과서 · 저장 · 버튼 "다음 명국 ›"',
              s['ply'] == 33 and s['atEnd'] and s['done'] and 32 in s['solved'] and '🏆 명국 완주!' in msg(pg) and '공격의 교과서' in msg(pg)
              and pg.inner_text('#acadNextBtn') == '다음 명국 ›' and not pg.eval_on_selector('#acadNextBtn', 'e=>e.disabled')
              and pg.eval_on_selector('#acadHintBtn', 'e=>e.disabled') and pg.evaluate("() => JSON.parse(localStorage.getItem('catchess_master_v1') || '{}')") .get('M01', None) is not None,
              (s, msg(pg)[:60]))
        pg.screenshot(path=str(SHOTS / 'v51-07-m01-end.png'), full_page=True)

        pg.click('#acadRetryBtn'); pg.wait_for_timeout(150)
        s = mst(pg)
        R.chk('M01-n ◀ 이전(완주 뒤): 32수 · 해설 16...Nxb8 · 이미 맞힌 핵심 수는 자동 진행 가능',
              s['ply'] == 32 and not s['pending'] and '16... Nxb8' in msg(pg) and not pg.eval_on_selector('#acadNextBtn', 'e=>e.disabled'), (s, msg(pg)[:50]))

        # 목록으로 → 완주 표시
        pg.click('#acadPlayBack'); pg.wait_for_timeout(300)
        done_rows = pg.eval_on_selector_all('#acadListView .row.done', 'e=>e.map(x=>x.getAttribute("data-master"))')
        R.chk('L3 목록: M01 완주 표시(✓·done) · 나머지는 미완주', done_rows == ['M01']
              and pg.eval_on_selector('#acadListView .row[data-master="M01"]', 'e=>e.className').find('done') >= 0, done_rows)

        # ── ③ M02 4수 체크메이트 함정 ──
        pg.click('#acadListView .row[data-master="M02"]'); pg.wait_for_timeout(350)
        s = next_to_pending(pg)
        R.chk('M02-a 4수에서 핵심 수 3.Qh5 멈춤(f7 두 번째 공격)', s['ply'] == 4 and s['pending'] and 'f7을 두 번째로 공격' in msg(pg), (s, msg(pg)[:60]))
        pg.click('#acadHintBtn'); pg.wait_for_timeout(120)
        R.chk('M02-b 힌트: d1 ring · h5 star', marks(pg) == {'ring': sq('d1'), 'star': sq('h5')}, marks(pg))
        tap(pg, 'd1'); tap(pg, 'h5', 200)
        pg.click('#acadNextBtn'); pg.wait_for_timeout(140)
        s = mst(pg)
        R.chk('M02-c 3...Nf6(실수) 뒤 6수 핵심 수 4.Qxf7# 멈춤', s['ply'] == 6 and s['pending'] and '4수 만에' not in msg(pg) and '체크메이트' in msg(pg), (s, msg(pg)[:60]))
        tap(pg, 'h5'); tap(pg, 'f7', 220)
        s = mst(pg)
        R.chk('M02-d 4.Qxf7# 완주: done · f7 흰 퀸 · 🏆 명국 완주! · 끝 해설 "3...g6!"',
              s['ply'] == 7 and s['atEnd'] and s['done'] and piece_at(pg, 'f7') == 'wq' and '🏆 명국 완주!' in msg(pg) and '3...g6!' in msg(pg)
              and pg.inner_text('#acadNextBtn') == '다음 명국 ›', (s, msg(pg)[:70]))
        pg.screenshot(path=str(SHOTS / 'v51-08-m02-end.png'))

        # ── ③-b M04 레갈의 함정 ──
        pg.click('#acadPlayBack'); pg.wait_for_timeout(250)
        pg.click('#acadListView .row[data-master="M04"]'); pg.wait_for_timeout(350)
        s = next_to_pending(pg)
        R.chk('M04-a 8수에서 핵심 수 5.Nxe5!!(핀에 묶인 나이트 희생) 멈춤', s['ply'] == 8 and s['pending'] and '핀에 묶인 나이트' in msg(pg) and 'e5' in msg(pg), (s, msg(pg)[:70]))
        tap(pg, 'f3'); tap(pg, 'e5', 200)
        R.chk('M04-b 5.Nxe5 정답: 9수 · e5에 흰 나이트', mst(pg)['ply'] == 9 and piece_at(pg, 'e5') == 'wn', mst(pg))
        pg.click('#acadNextBtn'); pg.wait_for_timeout(140)     # 5...Bxd1 (퀸을 잡음)
        s = next_to_pending(pg)
        R.chk('M04-c 5...Bxd1 뒤 10수 핵심 수 6.Bxf7+ 멈춤 · d1 흑 비숍', s['ply'] == 10 and s['pending'] and '체크' in msg(pg) and piece_at(pg, 'd1') == 'bb', (s, msg(pg)[:50]))
        tap(pg, 'c4'); tap(pg, 'f7', 200)
        pg.click('#acadNextBtn'); pg.wait_for_timeout(140)     # 6...Ke7
        s = next_to_pending(pg)
        R.chk('M04-d 6...Ke7 뒤 12수 핵심 수 7.Nd5# 멈춤 · e7 흑 킹', s['ply'] == 12 and s['pending'] and piece_at(pg, 'e7') == 'bk' and '체크메이트' in msg(pg), (s, msg(pg)[:50]))
        tap(pg, 'c3'); tap(pg, 'd5', 220)
        s = mst(pg)
        R.chk('M04-e 7.Nd5# 완주: done · d5 흰 나이트 · 🏆 명국 완주! · 레갈의 체크메이트 해설',
              s['ply'] == 13 and s['atEnd'] and s['done'] and piece_at(pg, 'd5') == 'wn' and '🏆 명국 완주!' in msg(pg) and '레갈의 체크메이트' in msg(pg), (s, msg(pg)[:70]))

        # ── ④ M03 스콜라스 메이트 방어 (흑 차례 핵심 수) ──
        pg.click('#acadPlayBack'); pg.wait_for_timeout(250)
        pg.click('#acadListView .row[data-master="M03"]'); pg.wait_for_timeout(350)
        s = next_to_pending(pg)
        R.chk('M03-a 5수에서 흑 차례 핵심 수 3...g6! 멈춤 · 안내 "흑 차례" · 다음 비활성',
              s['ply'] == 5 and s['pending'] and pg.evaluate("() => __ccAcad.state().turn") == 'b' and '흑 차례' in msg(pg)
              and '스콜라스 메이트를 막는' in msg(pg) and pg.eval_on_selector('#acadNextBtn', 'e=>e.disabled'), (s, msg(pg)[:60]))
        pg.screenshot(path=str(SHOTS / 'v51-09-m03-black-key.png'))
        tap(pg, 'g8'); tap(pg, 'f6', 150)     # 오답(나이트 g8→f6)
        s = mst(pg)
        R.chk('M03-b 흑 말로 오답(g8→f6): 5수 유지 · tries 1 · g8 나이트 그대로', s['ply'] == 5 and s['pending'] and s['tries'] == 1 and piece_at(pg, 'g8') == 'bn' and piece_at(pg, 'f6') == '', (s, piece_at(pg, 'g8')))
        pg.click('#acadHintBtn'); pg.wait_for_timeout(120)
        R.chk('M03-c 힌트: g7 ring · g6 star', marks(pg) == {'ring': sq('g7'), 'star': sq('g6')}, marks(pg))
        tap(pg, 'g7'); tap(pg, 'g6', 220)
        s = mst(pg)
        R.chk('M03-d 3...g6! 정답: 6수 · g6 검은 폰 · "완벽한 방어" 해설 · solved[5]',
              s['ply'] == 6 and not s['pending'] and 5 in s['solved'] and piece_at(pg, 'g6') == 'bp' and '완벽한 방어' in msg(pg) and '3... g6' in msg(pg), (s, msg(pg)[:60]))
        pg.click('#acadNextBtn'); pg.wait_for_timeout(120)   # 4.Qf3
        pg.click('#acadNextBtn'); pg.wait_for_timeout(140)   # 4...Nf6
        s = mst(pg)
        R.chk('M03-e 8수 완주: done · g6 검은 폰 유지 · 끝 해설 "스콜라스 메이트는 통하지 않아요"',
              s['ply'] == 8 and s['atEnd'] and s['done'] and piece_at(pg, 'g6') == 'bp' and '🏆 명국 완주!' in msg(pg) and '통하지 않아요' in msg(pg), (s, msg(pg)[:60]))

        # ── ⑤ M05 엔드게임 명장면 — 사베드라 (승급 말 고르기) ──
        pg.click('#acadPlayBack'); pg.wait_for_timeout(250)
        pg.click('#acadListView .row[data-master="M05"]'); pg.wait_for_timeout(350)
        R.chk('M05-a 시작: 제목·부제·기물 4개 · "퀸이 아니에요" 안내',
              pg.inner_text('#acadItemTitle') == '🏁 엔드게임 명장면 — 사베드라의 기적' and pg.inner_text('#acadItemSub') == '1895 · 룩으로 승급해 이기는 언더프로모션'
              and pg.locator('#acadBoard .sq .bdg:visible').count() == 4 and '퀸이 아니에요' in msg(pg), pg.inner_text('#acadItemSub'))
        s = next_to_pending(pg)
        R.chk('M05-b 10수에서 핵심 수 6.c8=R!! 멈춤: 승급 말 고르기 안내', s['ply'] == 10 and s['pending'] and '어떤 말로 바꿀지 골라 보세요' in msg(pg), (s, msg(pg)[:60]))
        pg.click('#acadHintBtn'); pg.wait_for_timeout(120)
        R.chk('M05-c 힌트: c7 ring · c8 star · "룩, 비숍, 나이트 중에서"', marks(pg) == {'ring': sq('c7'), 'star': sq('c8')} and '룩, 비숍, 나이트' in msg(pg), marks(pg))
        tap(pg, 'c7'); tap(pg, 'c8', 200)
        s = mst(pg)
        btns = pg.eval_on_selector_all('.acadmpbtn', 'e=>e.map(x=>x.getAttribute("data-promo")+":"+x.innerText.replace(/\\n/g," "))')
        R.chk('M05-d c7→c8: 승급 말 고르기 4버튼(♕퀸·♖룩·♗비숍·♘나이트) · 아직 10수 · 다음 비활성',
              s['promoAsk'] and s['ply'] == 10 and btns == ['q:♕ 퀸', 'r:♖ 룩', 'b:♗ 비숍', 'n:♘ 나이트'] and '어떤 말로 승급할까요' in msg(pg)
              and pg.eval_on_selector('#acadNextBtn', 'e=>e.disabled'), (s, btns))
        pg.screenshot(path=str(SHOTS / 'v51-10-m05-promo.png'), full_page=True)
        pg.click('.acadmpbtn[data-promo="q"]'); pg.wait_for_timeout(200)
        s = mst(pg)
        R.chk('M05-e 퀸 선택 → 오답: 스테일메이트(...Rc4+·7.Qxc4) 해설 · 10수 유지 · 다시 고르기 버튼 4개 · tries 1',
              s['ply'] == 10 and s['promoAsk'] and s['tries'] == 1 and '스테일메이트' in msg(pg) and 'Rc4+' in msg(pg)
              and pg.locator('.acadmpbtn').count() == 4, (s, msg(pg)[:80]))
        pg.screenshot(path=str(SHOTS / 'v51-11-m05-promo-wrong.png'), full_page=True)
        pg.click('.acadmpbtn[data-promo="n"]'); pg.wait_for_timeout(180)
        s = mst(pg)
        R.chk('M05-f 나이트 선택 → 오답: "나이트로는 체크메이트를 만들 수 없어요" · tries 2',
              s['ply'] == 10 and s['tries'] == 2 and '나이트로는' in msg(pg) and pg.locator('.acadmpbtn').count() == 4, (s, msg(pg)[:70]))
        pg.click('.acadmpbtn[data-promo="r"]'); pg.wait_for_timeout(250)
        s = mst(pg)
        R.chk('M05-g 룩 정답 6.c8=R!!: 11수 · 해설 "룩으로 승급!"·"Ra8#" · c8 흰 룩 · solved[10]',
              s['ply'] == 11 and not s['promoAsk'] and 10 in s['solved'] and '✨ 정답이에요! 6. c8=R' in msg(pg)
              and '룩으로 승급' in msg(pg) and 'Ra8#' in msg(pg) and piece_at(pg, 'c8') == 'wr', (s, msg(pg)[:60]))
        pg.click('#acadNextBtn'); pg.wait_for_timeout(130)   # 6...Ra4
        pg.click('#acadNextBtn'); pg.wait_for_timeout(160)   # 7.Kb3
        s = mst(pg)
        R.chk('M05-h 13수 완주: done · b3 흰 킹 · 🏆 명국 완주! · 사베드라 해설 · 마지막이라 "목록으로 ›"',
              s['ply'] == 13 and s['atEnd'] and s['done'] and piece_at(pg, 'b3') == 'wk' and '🏆 명국 완주!' in msg(pg) and '사베드라' in msg(pg)
              and pg.inner_text('#acadNextBtn') == '목록으로 ›', (s, msg(pg)[:60]))
        pg.screenshot(path=str(SHOTS / 'v51-12-m05-end.png'), full_page=True)

        pg.click('#acadNextBtn'); pg.wait_for_timeout(300)   # 목록으로 ›
        done_all = pg.eval_on_selector_all('#acadListView .row.done', 'e=>e.map(x=>x.getAttribute("data-master"))')
        R.chk('L4 완주 5선 전부 ✓ 표시', pg.is_visible('#acadListView') and done_all == ['M01', 'M02', 'M03', 'M04', 'M05'], done_all)
        pg.screenshot(path=str(SHOTS / 'v51-13-list-all-done.png'), full_page=True)

        # ── ⑥ 진행 분리 저장 · 허브 5/5 ──
        pg.evaluate("() => __ccAcad.back()"); pg.wait_for_timeout(250)
        store = pg.evaluate("() => JSON.parse(localStorage.getItem('catchess_master_v1') || '{}')")
        viewer = pg.inner_text('#acadMaster').replace('\n', ' | ')
        R.chk('S1 허브 카드 5/5 · master 저장 5개 · 레슨/퍼즐 진행은 0 그대로(분리)',
              '5/5' in viewer and sorted(store.keys()) == ['M01', 'M02', 'M03', 'M04', 'M05']
              and pg.evaluate("() => __ccAcad.state().solved") == 0 and pg.inner_text('#acadProgNum') == '0 / 212', (viewer, list(store.keys())))

        # ── ⑦ EN 모드 ──
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(300)
        R.chk('E1 EN 허브: Follow the Masters · 한글 0자', 'Follow the Masters' in pg.inner_text('#acadMaster') and '5 famous games' in pg.inner_text('#acadMaster') and not HANGUL.search(pg.inner_text('#acadHub')), pg.inner_text('#acadMaster').replace('\n', ' | '))
        pg.click('#acadMaster'); pg.wait_for_timeout(300)
        lv_en = pg.inner_text('#acadListView')
        R.chk('E2 EN 목록: 한글 0자 · The Opera Game · Légal · Saavedra', not HANGUL.search(lv_en) and 'The Opera Game' in lv_en and 'Saavedra' in lv_en, [c for c in lv_en if HANGUL.match(c)][:5])
        pg.click('#acadListView .row[data-master="M01"]'); pg.wait_for_timeout(350)
        R.chk('E3 EN 시작: 제목·부제·버튼 EN · 한글 0자',
              pg.inner_text('#acadItemTitle') == '🎭 The Opera Game — Morphy' and pg.inner_text('#acadItemSub') == '1858 · Paris Opera House · 17 moves'
              and pg.inner_text('#acadHintBtn') == '💡 Hint' and pg.inner_text('#acadRetryBtn') == '◀ Previous' and pg.inner_text('#acadNextBtn') == '▶ Next move'
              and not HANGUL.search(pg.inner_text('#acadPlayView')), [c for c in pg.inner_text('#acadPlayView') if HANGUL.match(c)][:5])
        s = next_to_pending(pg)
        pg.click('#acadHintBtn'); pg.wait_for_timeout(140)
        R.chk('E4 EN 핵심 수·힌트: 한글 0자 · Find the key move · queenside castling',
              s['pending'] and 'Find the key move' in msg(pg) and 'queenside castling' in msg(pg) and not HANGUL.search(pg.inner_text('#acadPlayView')),
              [c for c in msg(pg) if HANGUL.match(c)][:6])
        # 키보드(CC-08)로 핵심 수 두기: 방향키로 e1(60)→Enter→c1(58)→Enter
        pg.focus('#acadBoard'); pg.wait_for_timeout(80)
        pg.evaluate("() => { const bd = document.getElementById('acadBoard'); bd.focus(); }")
        # 기본 커서 52(e2). ArrowDown → 60(e1), Enter로 킹 선택, ArrowLeft ×2 → 58(c1), Enter로 캐슬링
        pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(60)
        pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
        pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(60)
        pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(60)
        pg.keyboard.press('Enter'); pg.wait_for_timeout(220)
        s = mst(pg)
        R.chk('E5 EN 키보드로 12.O-O-O 두기: 방향키·Enter → 23수 · 해설 EN · 한글 0자',
              s['ply'] == 23 and 22 in s['solved'] and 'Correct! 12. O-O-O' in msg(pg) and 'rook leaps to d1' in msg(pg) and not HANGUL.search(pg.inner_text('#acadPlayView')),
              (s, msg(pg)[:60]))
        pg.screenshot(path=str(SHOTS / 'v51-14-en-master.png'))
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(250)

        R.chk('Z1 포트레이트 콘솔·페이지 오류 0', len(errs) == 0, errs[:4])
        ctx.close()

        # ── 가로 740×360 레이아웃 (v46 스타일) ──
        ctx2, pg2 = new_ctx(br, NO_SW, 740, 360, mobile=True, dsf=1)
        errs2 = []
        pg2.on('console', lambda m: errs2.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg2.on('pageerror', lambda e: errs2.append(('pageerror', str(e))))
        pg2.goto(BASE, wait_until='load'); pg2.wait_for_timeout(600)
        pg2.evaluate("() => { setLang('ko'); document.getElementById('titlePlay').click(); }"); pg2.wait_for_timeout(300)
        pg2.click('#homeAcademy'); pg2.wait_for_timeout(350)
        pg2.evaluate("() => document.getElementById('acadMaster').click()"); pg2.wait_for_timeout(300)
        pg2.click('#acadListView .row[data-master="M01"]'); pg2.wait_for_timeout(400)
        s2 = next_to_pending(pg2)
        MEASURE = r"""() => {
          const R = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect();
            const cs = getComputedStyle(e);
            return {x:Math.round(r.x*10)/10, y:Math.round(r.y*10)/10, w:Math.round(r.width*10)/10, h:Math.round(r.height*10)/10,
                    b:Math.round(r.bottom*10)/10, r:Math.round(r.right*10)/10, vis: cs.display!=='none' && cs.visibility!=='hidden' && r.width>0 && r.height>0}; };
          const de = document.documentElement;
          const sqs = [...document.querySelectorAll('#acadBoard .sq')].map(e => { const r = e.getBoundingClientRect(); return {l:r.left,t:r.top,r:r.right,b:r.bottom}; });
          const inVp = q => q.l >= -0.5 && q.t >= -0.5 && q.r <= innerWidth+0.5 && q.b <= innerHeight+0.5;
          return { vw: innerWidth, vh: innerHeight, docW: de.scrollWidth, docH: de.scrollHeight, scrollY: window.scrollY,
            box: R('#acadBox'), board: R('#acadBoard'), msg: R('#acadMsg'), acts: R('.acadacts'), dots: R('#acadDots'),
            hint: R('#acadHintBtn'), retry: R('#acadRetryBtn'), next: R('#acadNextBtn'), bar: R('.acadbar'), hd: R('.acadhd'),
            sqVis: sqs.filter(inVp).length, sqN: sqs.length };
        }"""
        m = pg2.evaluate(MEASURE)
        need = ['box', 'bar', 'msg', 'acts', 'hint', 'retry', 'next', 'hd']
        inside = all(m[k] and m[k]['vis'] and m[k]['y'] >= 50 - 0.5 and m[k]['b'] <= 360 + 0.5 and m[k]['x'] >= -0.5 and m[k]['r'] <= 740 + 0.5 for k in need)
        R.chk('W1 740×360 가로 명국 핵심 수 화면: 스크롤 0 · 64칸 전부 · 판 280px · 버튼/안내 화면 안',
              m['docH'] <= 361 and m['docW'] <= 741 and m['scrollY'] == 0 and m['sqN'] == 64 and m['sqVis'] == 64
              and abs(m['board']['w'] - 280) <= 1 and inside and s2['pending'], (s2['ply'], m['docH'], m['docW'], m['board']['w'], m['sqVis'], [(k, m[k]) for k in need if not (m[k] and m[k]['vis'] and m[k]['b'] <= 360.5)]))
        pg2.screenshot(path=str(SHOTS / 'v51-15-land-740x360.png'))
        pg2.evaluate("() => __ccAcad.back()"); pg2.wait_for_timeout(250)
        m2 = pg2.evaluate("() => ({docH: document.documentElement.scrollHeight, docW: document.documentElement.scrollWidth, vw: innerWidth, vh: innerHeight})")
        R.chk('W2 740×360 명국 목록: 가로 넘침 0 (문서 폭 = 740)', m2['docW'] <= 741, m2)
        R.chk('Z2 가로 콘솔·페이지 오류 0', len(errs2) == 0, errs2[:4])
        ctx2.close()
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
