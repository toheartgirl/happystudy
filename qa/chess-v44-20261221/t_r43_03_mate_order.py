#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v44 R43-03 — 체크메이트 종료 순서(기보·시계 먼저 → 메이트 판정 → 종료 패킷).

Codex v43 재검수(R43-03) 재현 조건:
  · 두 화면을 PeerJS 로컬 중계 스텁으로 연결할 때 손님→방장 hello 만 1,800ms(또는 600ms) 늦춘다.
  · f3 e5 g4 Qh4# 를 둔다.
기대(수정 후):
  · 양쪽 다 흑 승 · 퀸 h4 · 4반수 · 양쪽 기보/보드 완전 일치
  · 모든 종료 패킷이 확정 ply 4·확정 수순 4수(마지막 d8→h4)를 싣는다 (v43 은 방장이 3반수 패킷을 보냈다)
  · 종료 뒤 시계가 흘러내리지 않고 양쪽 잔여 시간이 일치한다 (v43 은 방장 백 시계가 171.177→164.115 로 줄었다)
"""
import sys, time, json
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v44-20261221')
from common import SHOTS, Res
import t_r42_01_timeout as T

R = Res('r43-03')
H4 = 39      # h4 칸 (rank 4, file h)
D8 = 3       # d8 칸 (rank 8, file d)


class MatePair(T.Pair):
    def __init__(self, br):
        self.hello_delay = 0.0
        super().__init__(br)

    def pump(self, secs, interval=0.03):
        end = time.time() + secs
        while time.time() < end:
            for tag, src in (('H', self.host), ('G', self.guest)):
                try:
                    msgs = src.evaluate("() => window.__drain()")
                except Exception:
                    msgs = []
                for m in msgs:
                    self.log.append({'from': tag, 't': m.get('t'), 'm': m, 'at': time.time()})
                    dst_tag = 'G' if tag == 'H' else 'H'
                    if m.get('t') == 'hello' and tag == 'G' and self.hello_delay > 0:
                        self.pending.append((time.time() + self.hello_delay, dst_tag, m))
                    elif m.get('t') == 'move' and self.delay[tag] > 0:
                        self.pending.append((time.time() + self.delay[tag], dst_tag, m))
                    elif m.get('t') == 'finish' and self.delay_fin[tag] > 0:
                        self.pending.append((time.time() + self.delay_fin[tag], dst_tag, m))
                    else:
                        self._deliver(dst_tag, m)
            now = time.time()
            keep = []
            for (due, dst_tag, m) in self.pending:
                if due <= now:
                    self.log.append({'from': 'H' if dst_tag == 'G' else 'G', 't': m.get('t'), 'm': m, 'at': time.time(), 'delayed': True})
                    self._deliver(dst_tag, m)
                else:
                    keep.append((due, dst_tag, m))
            self.pending = keep
            time.sleep(interval)


EXTRA = """() => {
  const d = __diag();
  const b = [];
  for (let i=0;i<64;i++){ const p=st.b[i]; if(p) b.push(i+':'+p.c+p.t); }
  const cm=document.getElementById('clkMe'), co=document.getElementById('clkOpp');
  return { over:over, moves:d.netMoves, movesList:d.netMovesList, applied:NET.movesApplied,
    cw:+d.clockW.toFixed(3), cb:+d.clockB.toFixed(3), meT:cm.hidden?null:cm.textContent, opT:co.hidden?null:co.textContent,
    h4: st.b[39] ? st.b[39].c + st.b[39].t : '', d8: st.b[3] ? st.b[3].c + st.b[3].t : '',
    board:b.join(','), turn:st.turn, seat:seat, gid:d.netGid, offset:d.netOffset,
    endResult: END ? END.result : null, endWinner: END ? END.winner : null,
    endOpen: !document.getElementById('endOvl').hidden, endText: document.getElementById('endText').textContent,
    hud1: document.getElementById('st1').textContent, hud2: document.getElementById('st2').textContent }; }"""


def mate_run(br, tag, hello_ms, real_wait_sec, expect_offset_min=0):
    P = MatePair(br)
    P.hello_delay = hello_ms / 1000.0
    P.setup('3', 'me', 'none')
    # hello 지연이 끝나 helloAck 로 clockOffset 이 추정될 때까지
    P.pump(max(0.4, hello_ms / 1000.0 + 0.2))
    hs = P.host.evaluate(EXTRA); gs = P.guest.evaluate(EXTRA)
    R.chk('%s0 대국 시작·손님→방장 hello %dms 지연 조건: 양쪽 3분·흰(방장) 차례·gid 공유' % (tag, hello_ms),
          hs['moves'] == 0 and gs['moves'] == 0 and hs['turn'] == 'w' and hs['h4'] == '' and hs['gid'] and hs['gid'] == gs['gid'],
          (hs['moves'], hs['turn'], hs['gid'], gs['gid']))
    if hello_ms > 0:
        R.chk('%s0b 손님 기기 시계 보정 추정 오차 발생 확인(netOffset ≥ %dms)' % (tag, expect_offset_min), gs['offset'] >= expect_offset_min, (hs['offset'], gs['offset']))
    if real_wait_sec > 0:
        P.pump(real_wait_sec, interval=0.05)
    hs = P.host.evaluate(EXTRA); gs = P.guest.evaluate(EXTRA)
    R.chk('%s1 착수 전: 양쪽 반수 0 · 흰 잔여 %.3f/%.3f초' % (tag, hs['cw'], gs['cw']), hs['moves'] == 0 and gs['moves'] == 0 and hs['turn'] == 'w', (hs['cw'], gs['cw']))
    # f3 e5 g4 Qh4#
    P.play('f2f3')
    P.play('e7e5')
    P.play('g2g4')
    hs_before = P.host.evaluate(EXTRA); gs_before = P.guest.evaluate(EXTRA)
    R.chk('%s2 3반수(f3 e5 g4) 정상 반영 · 흑 차례' % tag,
          hs_before['moves'] == 3 and gs_before['moves'] == 3 and hs_before['turn'] == 'b' and hs_before['board'] == gs_before['board'],
          (hs_before['moves'], gs_before['moves'], hs_before['turn']))
    t_mate = time.time()
    P.play('d8h4')
    P.pump(0.4)
    hs = P.host.evaluate(EXTRA); gs = P.guest.evaluate(EXTRA)
    # 결과·보드·기보
    R.chk('%s3 Qh4# 뒤 양쪽 다 흑 승(mate · b) 종료' % tag,
          hs['over'] and gs['over'] and hs['endResult'] == 'mate' and gs['endResult'] == 'mate' and hs['endWinner'] == 'b' and gs['endWinner'] == 'b',
          (hs['over'], hs['endResult'], hs['endWinner'], gs['over'], gs['endResult'], gs['endWinner']))
    R.chk('%s4 양쪽 보드 완전 일치 · 방장 퀸 h4 · 손님 퀸 h4 · d8 빔' % tag,
          hs['board'] == gs['board'] and hs['h4'] == 'bq' and gs['h4'] == 'bq' and hs['d8'] == '' and gs['d8'] == '', (hs['h4'], gs['h4'], hs['d8'], gs['d8']))
    R.chk('%s5 양쪽 4반수 · 확정 수순 4수 · 마지막 수 d8→h4' % tag,
          hs['moves'] == 4 and gs['moves'] == 4 and hs['movesList'] == gs['movesList'] and len(hs['movesList']) == 4 and hs['movesList'][-1] == [3, 39, None]
          and hs['applied'] == 4 and gs['applied'] == 4,
          (hs['moves'], gs['moves'], hs['movesList'], gs['movesList']))
    fins = [x['m'] for x in P.log if x.get('t') == 'finish']
    R.chk('%s6 모든 종료 패킷이 확정 ply 4·4수 수순(마지막 d8→h4)·gid 를 실음 (v43 은 3반수 패킷)' % tag,
          len(fins) >= 1 and all(f.get('ply') == 4 and isinstance(f.get('moves'), list) and len(f['moves']) == 4 and f['moves'][-1] == [3, 39, None]
                                 and f.get('gid') == hs['gid'] for f in fins),
          json.dumps([{'ply': f.get('ply'), 'n': len(f.get('moves') or []), 'gid': f.get('gid'), 'result': f.get('result')} for f in fins], ensure_ascii=False))
    # 시계: 백 시계는 흑 차례 동안 흐르지 않아야 하고(착수 직전 값과 같음), 양쪽 잔여 시간 일치·고정
    R.chk('%s7 방장 백 시계가 메이트 처리 중 흘러내리지 않음(착수 전 %.3f → 종료 후 %.3f)' % (tag, hs_before['cw'], hs['cw']),
          abs(hs['cw'] - hs_before['cw']) <= 0.05 and abs(gs['cw'] - hs['cw']) <= 0.001, (hs_before['cw'], hs['cw'], gs['cw']))
    R.chk('%s8 종료 직후 양쪽 잔여 시간 일치(Δw=%.3f Δb=%.3f · 흰 %.3f/%.3f 검 %.3f/%.3f)' % (tag, abs(hs['cw'] - gs['cw']), abs(hs['cb'] - gs['cb']), hs['cw'], gs['cw'], hs['cb'], gs['cb']),
          abs(hs['cw'] - gs['cw']) <= 0.001 and abs(hs['cb'] - gs['cb']) <= 0.001, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    P.pump(1.6)
    hs2 = P.host.evaluate(EXTRA); gs2 = P.guest.evaluate(EXTRA)
    R.chk('%s9 종료 1.6초 뒤에도 시계 정지 유지(방장 %.3f→%.3f · 손님 %.3f→%.3f)' % (tag, hs['cw'], hs2['cw'], gs['cw'], gs2['cw']),
          abs(hs2['cw'] - hs['cw']) <= 0.005 and abs(hs2['cb'] - hs['cb']) <= 0.005 and abs(gs2['cw'] - gs['cw']) <= 0.005 and abs(gs2['cb'] - gs['cb']) <= 0.005
          and abs(hs2['cw'] - gs2['cw']) <= 0.001 and abs(hs2['cb'] - gs2['cb']) <= 0.001,
          (hs['cw'], hs2['cw'], hs['cb'], hs2['cb'], gs['cw'], gs2['cw'], gs['cb'], gs2['cb']))
    # '이 판 계속 보기' 복기 화면에서도 퀸 h4 · 4반수
    for pg in (P.host, P.guest):
        pg.evaluate("() => { const e=document.getElementById('endClose'); if (e) e.click(); }")
    P.pump(0.3)
    hr = P.host.evaluate(EXTRA); gr = P.guest.evaluate(EXTRA)
    R.chk('%s10 이 판 계속 보기: 양쪽 퀸 h4 · 4반수 · 보드 일치 · 시계 고정(≈%.3f/%.3f)' % (tag, hr['cw'], gr['cw']),
          (not hr['endOpen']) and (not gr['endOpen']) and hr['h4'] == 'bq' and gr['h4'] == 'bq' and hr['board'] == gr['board']
          and hr['moves'] == 4 and gr['moves'] == 4 and hr['movesList'] == gr['movesList'] and abs(hr['cw'] - gr['cw']) <= 0.001 and abs(hr['cb'] - gr['cb']) <= 0.001,
          (hr['endOpen'], gr['endOpen'], hr['h4'], gr['h4'], hr['moves'], gr['moves'], hr['cw'], gr['cw']))
    # R43-04: 복기 중 HUD 안내(차례 안내가 남지 않는다)
    R.chk('%s11 복기 중 HUD: 차례 안내 대신 체크메이트 종료·복기 안내' % tag,
          ('체크메이트로 끝났어요' in hr['hud1'] and '복기 중이에요' in hr['hud2'] and '내 차례예요' not in hr['hud1'] and '눌러 이동' not in hr['hud2']
           and '체크메이트로 끝났어요' in gr['hud1'] and '복기 중이에요' in gr['hud2']),
          (hr['hud1'], hr['hud2'], gr['hud1'], gr['hud2']))
    P.host.screenshot(path=str(SHOTS / ('r43-03-%s-review-host.png' % tag)))
    P.guest.screenshot(path=str(SHOTS / ('r43-03-%s-review-guest.png' % tag)))
    R.chk('%s12 페이지 오류 0' % tag, not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def main():
    T.serve(T.PORT)
    from playwright.sync_api import sync_playwright
    runs = [('D0', 0, 0.0, 0), ('D600', 600, 0.6, 150), ('D1800', 1800, 6.0, 500)]  # D1800: hello 지연 + 실제 시계
    for (tag, hello_ms, wait_sec, omin) in runs:
        with sync_playwright() as pw:
            br, args = T.launch(pw)
            print('launch args', args, tag)
            mate_run(br, tag, hello_ms, wait_sec, omin)
            br.close()
        time.sleep(1.0)
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
