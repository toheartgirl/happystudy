#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v43 R42-01 — 시간패 경계 늦은 수 → 양쪽 화면이 완전히 같은 최종 판으로 수렴하는지 검증.

Codex v42 재검수(R42-01) 재현과 같은 조건:
  · PeerJS 전송만 메모리 중계 스텁으로 바꿔 실제 앱 두 화면을 대전시킨다.
  · 두 화면의 Date.now 를 같은 가상 시계(__skew ms)로 함께 옮겨(앱 상태·시계 변수 주입 없음) 시간패 경계에 닿게 한다.
  · 방장(흰) 3분 · 손님 없음 → 방장 제한시간 3분.
시나리오:
  A. 백(방장) e2e4 를 4.2초 지연 — 손님이 백 시간패 확정 → 늦게 도착한 e4 거절 → 양쪽 0반수·e2 폰·백 0초·흑 180초·승자 흑
  A2. '이 판 계속 보기' 뒤에도 양쪽 최종 판(보드·반수·시계) 동일
  B. 흑(손님) e7e5 를 4.2초 지연 — 방장이 흑 시간패 확정 → 양쪽 1반수(e4)·흑 0초·승자 백
  C1. 백 150ms 지연(유효 시간 안) → 대국 계속 · 양쪽 1반수
  C2. 흑 150ms 지연(유효 시간 안) → 대국 계속 · 양쪽 2반수
  D. 무착수 만료 — 양쪽 0반수·백 시간패·잔여 시간 일치
  E. 흑 지연 중 백 기권(비시간패 종료 패킷) — 늦게 도착한 흑 e5 가 빠진 방장 확정 판으로 손님도 수렴
  F. 시간패 뒤 재대국 — 선후공 교체·새 시계로 깨끗하게 시작
  G. 종료 패킷 필드(확정 ply·확정 수순·양쪽 잔여 시간·확정 시각 tf) 확인
"""
import json, sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10163
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r42-01')

SKEW_STUB = r"""
(function(){
  var _now = Date.now.bind(Date);
  window.__skew = 0;
  Date.now = function(){ return _now() + (window.__skew || 0); };
})();
"""

PEER_STUB = r"""
(function(){
  window.__peerSent = [];
  window.__peerHandlerErr = '';
  function mkConn(role){
    return { open:false, _h:{}, role:role,
      on:function(ev,cb){ (this._h[ev]=this._h[ev]||[]).push(cb); return this; },
      emit:function(ev,a){ var l=this._h[ev]||[]; for(var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){ window.__peerHandlerErr = String(e && e.stack || e); } } },
      send:function(m){ try{ window.__peerSent.push(JSON.parse(JSON.stringify(m))); }catch(e){ window.__peerSent.push(m); } },
      close:function(){ this.open=false; this.emit('close'); } };
  }
  function StubPeer(id, opts){
    var self=this; this.id=id; this._h={}; window.__lastPeer=this;
    this.on=function(ev,cb){ (this._h[ev]=this._h[ev]||[]).push(cb); return this; };
    this.emit=function(ev,a){ var l=this._h[ev]||[]; for(var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){ window.__peerHandlerErr=String(e); } } };
    this.destroy=function(){ window.__peerDestroyed=(window.__peerDestroyed||0)+1; };
    this.connect=function(pid,o){
      window.__peerConnectTo=pid;
      var c=mkConn('guest'); window.__conn=c;
      setTimeout(function(){ c.open=true; c.emit('open'); }, 30);
      return c;
    };
    setTimeout(function(){ self.emit('open', self.id||'guest-peer'); }, 30);
  }
  window.Peer = StubPeer;
  window.__peerIncoming = function(){
    var p=window.__lastPeer; if(!p) return false;
    var c=mkConn('host'); window.__conn=c;
    var l=p._h['connection']||[]; for(var i=0;i<l.length;i++){ try{ l[i](c); }catch(e){ window.__peerHandlerErr=String(e);} }
    setTimeout(function(){ c.open=true; c.emit('open'); }, 30);
    return true;
  };
  window.__peerDeliver = function(msg){
    var c=window.__conn; if(!c) return false;
    c.emit('data', JSON.parse(JSON.stringify(msg))); return true;
  };
  window.__drain = function(){ var a=window.__peerSent.slice(0); window.__peerSent.length=0; return a; };
})();
"""

STATE = """() => { const d=__diag(); const b=[];
  for (let i=0;i<64;i++){ const p=st.b[i]; if(p) b.push(i+':'+p.c+p.t); }
  const cm=document.getElementById('clkMe'), co=document.getElementById('clkOpp');
  return { screen:screen, timer:d.timer, cw:+d.clockW.toFixed(3), cb:+d.clockB.toFixed(3),
    meT:cm.hidden?null:cm.textContent, opT:co.hidden?null:co.textContent,
    seat:seat, isHost:NET.isHost, snap:d.netSnap, moves:d.netMoves, movesList:d.netMovesList, movesApplied:NET.movesApplied,
    finTf:d.finTf, turn:st.turn, board:b.join(','), over:over,
    endResult: END ? END.result : null, endWinner: END ? END.winner : null,
    endText: document.getElementById('endText').textContent,
    endOpen: !document.getElementById('endOvl').hidden,
    counted: d.countedGame, wins: localStorage.getItem('catchess_wins'), losses: localStorage.getItem('catchess_losses'),
    e2: st.b[52] ? st.b[52].c + st.b[52].t : '', e4: st.b[36] ? st.b[36].c + st.b[36].t : '',
    e7: st.b[12] ? st.b[12].c + st.b[12].t : '', e5: st.b[28] ? st.b[28].c + st.b[28].t : '',
    msg:document.getElementById('netMsg').textContent }; }"""


class Pair:
    def __init__(self, br):
        self.br = br
        self.log = []
        self.pending = []          # [(deliver_at, dst_tag, msg)]
        self.delay = {'H': 0.0, 'G': 0.0}
        self.delay_fin = {'H': 0.0, 'G': 0.0}   # 종료 패킷만 따로 늦추는 메시지 순서 변형용
        self.ctx_h, self.host = self._mk(br)
        self.ctx_g, self.guest = self._mk(br)
        for pg in (self.host, self.guest):
            pg.evaluate("() => setLang('ko')")

    def _mk(self, br):
        ctx, pg = new_ctx(br, SKEW_STUB + NO_SW + PEER_STUB, 390, 844)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg._errs = errs
        pg.goto(BASE, wait_until='domcontentloaded', timeout=20000); pg.wait_for_timeout(600)
        return ctx, pg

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
                    if m.get('t') == 'move' and self.delay[tag] > 0:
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

    def _deliver(self, dst_tag, m):
        dst = self.guest if dst_tag == 'G' else self.host
        try:
            dst.evaluate("(m) => window.__peerDeliver(m)", m)
        except Exception:
            pass

    def setup(self, timer_host='3', first='me', timer_guest='none'):
        pg = self.host
        pg.evaluate("() => { localStorage.removeItem('catchess_state'); openSetupFor('friend'); }"); pg.wait_for_timeout(200)
        pg.evaluate("(f) => { FIRST.friend = f; }", first)
        pg.evaluate("(t) => setTimerPick(t)", timer_host); pg.wait_for_timeout(120)
        pg.click('#netCreate'); pg.wait_for_timeout(400)
        h = pg.evaluate("() => ({code:NET.code, transport:NET.transport, timer:timerPick, seat:NET.seat})")
        g = self.guest
        g.evaluate("() => { localStorage.removeItem('catchess_state'); openSetupFor('friend'); }"); g.wait_for_timeout(200)
        g.evaluate("(t) => setTimerPick(t)", timer_guest); g.wait_for_timeout(120)
        g.fill('#netCode', h['code']); g.click('#netJoin'); g.wait_for_timeout(350)
        self.host.evaluate("() => window.__peerIncoming()")
        self.host.wait_for_timeout(80)
        self.pump(1.3)
        time.sleep(0.2)
        return h

    def skew(self, delta_ms):
        for pg in (self.host, self.guest):
            pg.evaluate("(d) => { window.__skew = (window.__skew || 0) + d; }", delta_ms)

    def set_remaining(self, side, target):
        """가상 시계를 함께 옮겨 지금 차례 쪽 잔여 시간을 target 초로 맞춘다(호스트 화면 표시값 기준)."""
        hs = self.stt(self.host)
        cur = hs[side]
        self.skew((cur - target) * 1000.0)

    def stt(self, pg):
        return pg.evaluate(STATE)

    def both(self):
        return self.stt(self.host), self.stt(self.guest)

    def play_local(self, who, move):
        """차례인 쪽 화면에서 실제 commitMove 로 둔다(법합수만)."""
        f, t = sq(move[:2]), sq(move[2:4])
        pg = self.host if who == 'H' else self.guest
        ok = pg.evaluate("""(a) => { const lm = legalMoves(st).filter(m => m.from === a[0] && m.to === a[1]); if (!lm.length) return false; commitMove(lm[0]); return true; }""", [f, t])
        if not ok:
            raise RuntimeError('illegal move %s' % move)

    def play(self, move, timeout=8.0):
        f, t = sq(move[:2]), sq(move[2:4])
        for who in ('H', 'G'):
            pg = self.host if who == 'H' else self.guest
            turn = pg.evaluate("() => st.turn")
            mine = pg.evaluate("() => meColor()")
            if turn == mine:
                self.play_local(who, move)
                n = pg.evaluate("() => NET.movesApplied")
                t0 = time.time()
                while time.time() - t0 < timeout:
                    a = self.host.evaluate("() => NET.movesApplied")
                    b = self.guest.evaluate("() => NET.movesApplied")
                    if a >= n and b >= n:
                        return who
                    self.pump(0.08)
                raise RuntimeError('sync timeout %s' % move)
        raise RuntimeError('no side to move for %s' % move)

    def close(self):
        for e in (self.host._errs, self.guest._errs):
            if e:
                print('PAGEERR', e[:2])
        self.ctx_h.close(); self.ctx_g.close()


def same_final(tag, hs, gs):
    """양쪽 화면이 완전히 같은 최종 판인지: 보드·반수·차례·결과·승자·시계."""
    same_board = (hs['board'] == gs['board'])
    same_ply = (hs['moves'] == gs['moves'] == hs['movesApplied'] == gs['movesApplied'])
    same_turn = (hs['turn'] == gs['turn'])
    same_end = (hs['over'] == gs['over'] == True and hs['endResult'] == gs['endResult'] and hs['endWinner'] == gs['endWinner'])
    dw = abs(hs['cw'] - gs['cw']); db = abs(hs['cb'] - gs['cb'])
    R.chk('%s: 양쪽 보드 완전 일치 (%s)' % (tag, '0반수' if hs['moves'] == 0 else ('%d반수' % hs['moves'])), same_board, (hs['board'][:120], gs['board'][:120]))
    R.chk('%s: 양쪽 반수·차례 일치 (%d반수 · %s 차례)' % (tag, hs['moves'], hs['turn']), same_ply and same_turn, (hs['moves'], gs['moves'], hs['movesApplied'], gs['movesApplied'], hs['turn'], gs['turn']))
    R.chk('%s: 양쪽 종료 결과·승자 일치 (%s · %s)' % (tag, hs['endResult'], hs['endWinner']), same_end, (hs['over'], gs['over'], hs['endResult'], gs['endResult'], hs['endWinner'], gs['endWinner']))
    R.chk('%s: 양쪽 잔여 시간 완전 일치 (Δw=%.3f Δb=%.3f · 흰 %.3f/%.3f 검 %.3f/%.3f)' % (tag, dw, db, hs['cw'], gs['cw'], hs['cb'], gs['cb']),
          dw <= 0.001 and db <= 0.001, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))


def count_ok(tag, hs, gs):
    R.chk('%s: 친구 대전 전적 미기록' % tag, hs['counted'] is False and gs['counted'] is False and hs['wins'] is None and gs['losses'] is None, (hs['counted'], hs['wins'], gs['losses']))


def run_A(br, review=True):
    """A. 백(방장) e4 4.2초 지연 — 시간패 확정 뒤 늦은 수 거절."""
    P = Pair(br)
    P.setup('3', 'me', 'none')
    hs, gs = P.both()
    R.chk('A0 대국 시작: 양쪽 3분·흰(방장) 차례', hs['screen'] == 'game' and gs['screen'] == 'game' and hs['timer'] == '3' and gs['timer'] == '3' and hs['turn'] == 'w' and gs['turn'] == 'w', (hs['timer'], gs['timer'], hs['turn']))
    # 가상 시계를 함께 옮겨 백 잔여 시간이 약 2.1초가 되게 한다
    P.set_remaining('cw', 2.1)
    P.pump(0.4)
    hs, gs = P.both()
    R.chk('A1 백 잔여 약 1.7초(1.0~2.1) · 양쪽 표시(1초 단위) 일치 · 차이 0.3초 이내(손님 기기 시계 보정 추정 오차)', 1.0 <= hs['cw'] <= 2.1 and abs(hs['cw'] - gs['cw']) <= 0.3 and hs['meT'] == gs['opT'], (hs['cw'], gs['cw'], hs['meT'], gs['opT']))
    # 백이 e2e4 착수 → 전송 4.2초 지연
    P.delay['H'] = 4.2
    t_move = time.time()
    P.play_local('H', 'e2e4')
    hs = P.stt(P.host)
    R.chk('A2 백이 e4 를 두었다고 화면에 반영(1반수·흑 차례·백 잔여 0보다 큼)', hs['moves'] == 1 and hs['turn'] == 'b' and hs['cw'] > 0 and hs['e4'] == 'wp', (hs['moves'], hs['turn'], hs['cw']))
    # 2초 조금 넘게 흐르면 손님(흑) 화면에서 백 시간패 확정 → 종료 패킷이 방장에 전달
    P.pump(2.4)
    hs, gs = P.both()
    R.chk('A3 손님이 백 시간패를 먼저 확정해 종료 패킷 전송 · 방장도 같은 결과로 종료됨',
          hs['over'] and gs['over'] and hs['endResult'] == 'timeout' and gs['endResult'] == 'timeout' and hs['endWinner'] == 'b' and gs['endWinner'] == 'b',
          (hs['over'], hs['endResult'], hs['endWinner'], gs['over'], gs['endResult'], gs['endWinner']))
    R.chk('A4 종료 시점에 아직 지연 중인 e4 메시지가 남아 있음(조건 확인)', len([x for x in P.pending if x[2].get('t') == 'move']) >= 1, len(P.pending))
    # 4.2초 뒤 원래 착수 메시지가 도착한다
    P.pump(max(0.2, 4.5 - (time.time() - t_move)))
    hs, gs = P.both()
    R.chk('A5 늦은 e4 가 도착한 뒤에도 방장 보드는 확정 판(0반수·e2 폰)으로 되돌려져 있음', hs['moves'] == 0 and hs['movesApplied'] == 0 and hs['e2'] == 'wp' and hs['e4'] == '' and hs['turn'] == 'w', (hs['moves'], hs['e2'], hs['e4'], hs['turn']))
    same_final('A6 늦은 e4 도착 뒤', hs, gs)
    R.chk('A7 백 시간패: 백 0초 · 흑 180초 유지', hs['cw'] == 0 and gs['cw'] == 0 and abs(hs['cb'] - 180.0) <= 0.01 and abs(gs['cb'] - 180.0) <= 0.01, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    R.chk('A8 안내 문구 색에 맞게 구분(백=진 방장=내 시간, 흑=이긴 손님=상대 시간)', '내 시간이 먼저' in hs['endText'] and '상대 시간이 먼저' in gs['endText'], (hs['endText'], gs['endText']))
    count_ok('A9', hs, gs)
    # 종료 패킷 확인
    fins = [x['m'] for x in P.log if x.get('t') == 'finish']
    R.chk('A10 종료 패킷에 확정 ply·확정 수순·양쪽 잔여 시간·확정 시각(tf)이 실림',
          len(fins) >= 1 and fins[0].get('result') == 'timeout' and fins[0].get('winner') == 'b' and fins[0].get('ply') == 0 and fins[0].get('moves') == []
          and isinstance(fins[0].get('snap'), dict) and fins[0]['snap'].get('w') == 0 and abs(fins[0]['snap'].get('b', 0) - 180.0) <= 0.01
          and fins[0]['snap'].get('ply') == 0 and fins[0]['snap'].get('t0', 0) > 1e12 and isinstance(fins[0].get('tf'), (int, float)) and fins[0]['tf'] > 1e12,
          json.dumps(fins[0], ensure_ascii=False)[:300] if fins else None)
    R.chk('A11 거절된 늦은 수는 상대(손님) 보드에 반영되지 않음(수신 거절)', gs['moves'] == 0 and gs['e2'] == 'wp' and gs['e4'] == '', (gs['moves'], gs['e2'], gs['e4']))
    if review:
        # '이 판 계속 보기' 뒤 최종 판 확인
        for pg in (P.host, P.guest):
            pg.evaluate("() => { const e=document.getElementById('endClose'); if (e) e.click(); }")
        P.pump(0.35)
        hs, gs = P.both()
        R.chk('A12 이 판 계속 보기: 양쪽 다 결과창이 닫히고 보드는 확정 최종 판(0반수·e2 폰·e4 빔)',
              (not hs['endOpen']) and (not gs['endOpen']) and hs['board'] == gs['board'] and hs['e2'] == 'wp' and hs['e4'] == '' and hs['moves'] == 0 and hs['cw'] == 0 and gs['cw'] == 0 and hs['meT'] == '00:00' and gs['opT'] == '00:00',
              (hs['endOpen'], gs['endOpen'], hs['e2'], hs['e4'], hs['meT'], gs['opT']))
        P.host.screenshot(path=str(SHOTS / 'r42-01-A-review-host.png'))
        P.guest.screenshot(path=str(SHOTS / 'r42-01-A-review-guest.png'))
    # F. 재대국 — 선후공 교체·새 시계
    P.delay['H'] = 0.0
    P.host.evaluate("() => newGame()")
    P.pump(1.0); time.sleep(0.2)
    hr, gr = P.both()
    R.chk('F1 시간패 뒤 재대국: 선후공 교체(방장 흑·손님 백) · 둘 다 3분 · 0반수 · 새 보드',
          hr['seat'] == 'b' and gr['seat'] == 'w' and hr['timer'] == '3' and gr['timer'] == '3' and hr['moves'] == 0 and gr['moves'] == 0
          and hr['board'] == gr['board'] and (not hr['over']) and (not gr['over']) and hr['turn'] == 'w' and gr['turn'] == 'w' and 170 <= hr['cw'] <= 180 and 170 <= gr['cw'] <= 180,
          (hr['seat'], gr['seat'], hr['moves'], hr['cw'], gr['cw']))
    R.chk('F2 재대국 직후 양쪽 시계 차이 0.3초 이내(손님 기기 시계 보정 추정 오차 포함)', abs(hr['cw'] - gr['cw']) <= 0.3 and abs(hr['cb'] - gr['cb']) <= 0.05, (hr['cw'], gr['cw'], hr['cb'], gr['cb']))
    # F3. 재대국 판(방장 흑·손님 백): 정상 착수 뒤 시간패도 같은 최종 판
    P.play('e2e4')
    hr, gr = P.both()
    R.chk('F3 재대국 판 정상 진행: 양쪽 1반수·흑 차례', hr['moves'] == 1 and gr['moves'] == 1 and hr['turn'] == 'b' and gr['turn'] == 'b', (hr['moves'], gr['moves'], hr['turn']))
    R.chk('A13 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def run_B(br):
    """B. 흑(손님) e5 4.2초 지연 — 방장이 흑 시간패 확정."""
    P = Pair(br)
    P.setup('3', 'me', 'none')
    P.play('e2e4')
    hs, gs = P.both()
    R.chk('B0 e4 정상 반영: 양쪽 1반수·흑 차례', hs['moves'] == 1 and gs['moves'] == 1 and hs['turn'] == 'b' and gs['turn'] == 'b' and hs['e4'] == 'wp', (hs['moves'], gs['moves']))
    P.set_remaining('cb', 1.6)
    P.pump(0.4)
    hs, gs = P.both()
    R.chk('B1 흑 잔여 약 1.3초(0.8~1.6) · 양쪽 표시(1초 단위) 일치 · 차이 0.3초 이내', 0.8 <= hs['cb'] <= 1.6 and abs(hs['cb'] - gs['cb']) <= 0.3 and hs['opT'] == gs['meT'], (hs['cb'], gs['cb'], hs['opT'], gs['meT']))
    P.delay['G'] = 4.2
    t_move = time.time()
    P.play_local('G', 'e7e5')
    gs = P.stt(P.guest)
    R.chk('B2 흑이 e5 를 두었다고 손님 화면에 반영(2반수·백 차례·흑 잔여 0보다 큼)', gs['moves'] == 2 and gs['turn'] == 'w' and gs['cb'] > 0 and gs['e5'] == 'bp', (gs['moves'], gs['turn'], gs['cb']))
    P.pump(2.2)
    hs, gs = P.both()
    R.chk('B3 방장이 흑 시간패 확정 · 손님도 같은 결과로 종료됨(방장 승)',
          hs['over'] and gs['over'] and hs['endResult'] == 'timeout' and gs['endResult'] == 'timeout' and hs['endWinner'] == 'w' and gs['endWinner'] == 'w',
          (hs['over'], hs['endResult'], hs['endWinner'], gs['over'], gs['endResult'], gs['endWinner']))
    P.pump(max(0.2, 4.5 - (time.time() - t_move)))
    hs, gs = P.both()
    R.chk('B4 늦은 e5 가 도착한 뒤에도 손님 보드는 확정 판(1반수·e4 만·e7 폰)으로 되돌려짐', gs['moves'] == 1 and gs['movesApplied'] == 1 and gs['e4'] == 'wp' and gs['e5'] == '' and gs['e7'] == 'bp' and gs['turn'] == 'b', (gs['moves'], gs['e4'], gs['e5'], gs['e7'], gs['turn']))
    same_final('B5 늦은 e5 도착 뒤', hs, gs)
    R.chk('B6 흑 시간패: 흑 0초 · 백은 스냅샷 잔여(약 178초) 그대로', hs['cb'] == 0 and gs['cb'] == 0 and 177.0 <= hs['cw'] <= 180.0 and abs(hs['cw'] - gs['cw']) <= 0.001, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    R.chk('B7 손님 결과 문구 = 내 시간이 먼저 · 방장 = 상대 시간이 먼저', '내 시간이 먼저' in gs['endText'] and '상대 시간이 먼저' in hs['endText'], (gs['endText'], hs['endText']))
    count_ok('B8', hs, gs)
    fins = [x['m'] for x in P.log if x.get('t') == 'finish']
    R.chk('B9 종료 패킷: 확정 ply 1 · 확정 수순 [e2e4] · 흑 잔여 0 · 백 잔여 스냅샷 값',
          len(fins) >= 1 and fins[0].get('ply') == 1 and fins[0].get('moves') == [[52, 36, None]] and fins[0]['snap'].get('b') == 0 and abs(fins[0]['snap'].get('w', 0) - hs['cw']) <= 0.01,
          json.dumps(fins[0], ensure_ascii=False)[:300] if fins else None)
    for pg in (P.host, P.guest):
        pg.evaluate("() => { const e=document.getElementById('endClose'); if (e) e.click(); }")
    P.pump(0.3)
    hs, gs = P.both()
    R.chk('B10 이 판 계속 보기: 양쪽 최종 판 동일(1반수 · 흑 0초)', (not hs['endOpen']) and (not gs['endOpen']) and hs['board'] == gs['board'] and hs['moves'] == 1 and gs['moves'] == 1 and hs['cb'] == 0 and gs['cb'] == 0,
          (hs['endOpen'], gs['endOpen'], hs['moves'], gs['moves'], hs['cb'], gs['cb']))
    P.host.screenshot(path=str(SHOTS / 'r42-01-B-review-host.png'))
    P.guest.screenshot(path=str(SHOTS / 'r42-01-B-review-guest.png'))
    R.chk('B11 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def run_C(br):
    """C. 150ms 지연(유효 시간 안) — 대국 계속·착수 양쪽 반영."""
    P = Pair(br)
    P.setup('3', 'me', 'none')
    # C1: 백 잔여 약 1.6초에서 150ms 지연
    P.set_remaining('cw', 1.6); P.pump(0.4)
    P.delay['H'] = 0.15
    P.play_local('H', 'e2e4')
    P.pump(0.9)
    hs, gs = P.both()
    R.chk('C1 백 150ms 지연: 대국 계속 · 양쪽 1반수(e4) · 흑 차례 · 백 잔여 > 0',
          (not hs['over']) and (not gs['over']) and hs['moves'] == 1 and gs['moves'] == 1 and hs['e4'] == 'wp' and gs['e4'] == 'wp' and hs['turn'] == 'b' and gs['turn'] == 'b' and hs['cw'] > 0 and gs['cw'] > 0,
          (hs['over'], gs['over'], hs['moves'], gs['moves'], hs['cw'], gs['cw']))
    R.chk('C1b 150ms 지연 뒤에도 양쪽 시계 차이 0.3초 이내', abs(hs['cw'] - gs['cw']) <= 0.3 and abs(hs['cb'] - gs['cb']) <= 0.3, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    # C2: 흑 잔여 약 1.6초에서 150ms 지연
    P.delay['H'] = 0.0
    P.delay['G'] = 0.15
    P.set_remaining('cb', 1.6); P.pump(0.4)
    hs, gs = P.both()
    R.chk('C2a 흑 잔여 약 1.2초(0.7~1.6)', 0.7 <= gs['cb'] <= 1.6, (hs['cb'], gs['cb']))
    P.play_local('G', 'e7e5')
    P.pump(0.9)
    hs, gs = P.both()
    R.chk('C2b 흑 150ms 지연: 대국 계속 · 양쪽 2반수(e4·e5) · 백 차례 · 흑 잔여 > 0',
          (not hs['over']) and (not gs['over']) and hs['moves'] == 2 and gs['moves'] == 2 and hs['e5'] == 'bp' and gs['e5'] == 'bp' and hs['turn'] == 'w' and gs['turn'] == 'w' and hs['cb'] > 0 and gs['cb'] > 0,
          (hs['over'], gs['over'], hs['moves'], gs['moves'], hs['cb'], gs['cb']))
    R.chk('C3 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def run_D(br):
    """D. 무착수 만료 — 둘 다 다른 쪽 시간패를 확정하는 동시 확정."""
    P = Pair(br)
    P.setup('3', 'me', 'none')
    P.set_remaining('cw', 0.6)
    P.pump(1.0)
    hs, gs = P.both()
    same_final('D1 무착수 만료', hs, gs)
    R.chk('D2 무착수 만료: 양쪽 0반수 · 백 시간패 · 승자 흑 · 양쪽 백 0초', hs['moves'] == 0 and gs['moves'] == 0 and hs['endResult'] == 'timeout' and gs['endResult'] == 'timeout' and hs['endWinner'] == 'b' and gs['endWinner'] == 'b' and hs['cw'] == 0 and gs['cw'] == 0 and abs(hs['cb'] - 180) <= 0.01 and abs(gs['cb'] - 180) <= 0.01,
          (hs['moves'], hs['endResult'], hs['endWinner'], hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    count_ok('D3', hs, gs)
    # 양쪽이 보낸 종료 패킷이 모두 확정 시각(tf)을 싣고, 양쪽 최종 판이 같다
    fins = [x['m'] for x in P.log if x.get('t') == 'finish']
    R.chk('D4 양쪽 종료 패킷 모두 확정 상태(ply 0·빈 수순·백 0초)를 실음',
          len(fins) >= 1 and all(f.get('ply') == 0 and f.get('moves') == [] and isinstance(f.get('tf'), (int, float)) for f in fins),
          json.dumps(fins[0], ensure_ascii=False)[:200] if fins else None)
    P.close()


def run_E(br):
    """E. 흑 e5 지연 중 방장(백) 기권 — 비시간패 종료 패킷도 확정 수순으로 수렴."""
    P = Pair(br)
    P.setup('3', 'me', 'none')
    P.play('e2e4')
    P.delay['G'] = 4.2
    P.play_local('G', 'e7e5')
    # 곧바로 방장이 기권 (흑의 e5 는 아직 방장에게 도착 전)
    P.host.evaluate("() => endGame('resign', true)")
    P.pump(0.4)
    hs, gs = P.both()
    R.chk('E1 방장(백) 기권: 양쪽 종료 · 결과 resign · 승자 흑',
          hs['over'] and gs['over'] and hs['endResult'] == 'resign' and gs['endResult'] == 'resign' and hs['endWinner'] == 'b' and gs['endWinner'] == 'b',
          (hs['over'], gs['over'], hs['endResult'], gs['endResult'], hs['endWinner'], gs['endWinner']))
    same_final('E2 기권 직후', hs, gs)
    R.chk('E3 기권 확정 판은 방장이 가진 1반수(e4) · 손님 화면도 e5 되돌림', hs['moves'] == 1 and gs['moves'] == 1 and gs['e5'] == '' and gs['e7'] == 'bp' and hs['e4'] == 'wp' and gs['e4'] == 'wp', (hs['moves'], gs['moves'], gs['e5'], gs['e7']))
    # 4.2초 뒤 늦은 e5 도착 — 방장은 이미 종료라 무시
    P.pump(3.2)
    hs, gs = P.both()
    R.chk('E4 늦은 e5 도착 뒤에도 양쪽 최종 판 그대로(1반수)', hs['moves'] == 1 and gs['moves'] == 1 and hs['board'] == gs['board'] and hs['e5'] == '' and gs['e5'] == '',
          (hs['moves'], gs['moves'], hs['e5'], gs['e5']))
    P.close()


def run_H(br):
    """H. 메시지 순서 변형 — 손님의 종료 패킷을 1.6초 늦춰 보낸다(늦은 수가 종료 패킷보다 먼저 확정 쪽에 도달하는 순서).
    그래도 방장 화면은 손님 확정 판(0반수)으로 수렴해야 한다."""
    P = Pair(br)
    P.setup('3', 'me', 'none')
    P.set_remaining('cw', 2.1); P.pump(0.4)
    P.delay['H'] = 4.2
    P.delay_fin['G'] = 1.6
    t_move = time.time()
    P.play_local('H', 'e2e4')
    # 약 1.8초 뒤 손님이 시간패 확정 → 종료 패킷은 1.6초 늦게(약 3.4초에) 방장에 도달, e4 는 4.2초에 도달
    # (v44: 도달 시각이 3.3~3.5초로 흔들릴 수 있어 e4 도달(4.2초) 전까지 방장 종료를 폴링한다)
    t_poll = time.time()
    while time.time() - t_poll < 3.9 and not P.stt(P.host)['over']:
        P.pump(0.1)
    hs, gs = P.both()
    R.chk('H1 종료 패킷이 늦게 도착해도 방장은 그 패킷을 받는 즉시 확정 판으로 종료',
          hs['over'] and gs['over'] and hs['endResult'] == 'timeout' and gs['endResult'] == 'timeout' and hs['endWinner'] == 'b' and gs['endWinner'] == 'b' and hs['moves'] == 0,
          (hs['over'], hs['moves'], hs['endResult'], hs['endWinner'], gs['moves']))
    P.pump(max(0.2, 4.7 - (time.time() - t_move)))
    hs, gs = P.both()
    same_final('H2 종료 패킷 지연 순서 변형', hs, gs)
    R.chk('H3 양쪽 백 0초·흑 180초·0반수', hs['cw'] == 0 and gs['cw'] == 0 and abs(hs['cb'] - 180) <= 0.01 and abs(gs['cb'] - 180) <= 0.01 and hs['moves'] == 0 and gs['moves'] == 0, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    R.chk('H4 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    # v44 실행 환경(프로세스/스레드 한도) 대응: 시나리오마다 브라우저를 새로 띄워 앞선 컨텍스트 자원을 확실히 회수한다
    for fn in (run_A, run_B, run_C, run_D, run_E, run_H):
        with sync_playwright() as pw:
            br, args = launch(pw)
            print('launch args', args, fn.__name__)
            fn(br)
            br.close()
        time.sleep(1.0)
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
