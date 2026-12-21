#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v42 R41-01 — 친구 대전 시계: 매 수 스냅샷(수순·양쪽 잔여 시간·차례 시작 기준 시각)으로 재동기화.

Codex v41 재검수 재현과 같은 조건:
  · PeerJS 전송만 메모리 중계 스텁으로 바꿔 실제 앱 두 화면을 대전시킨다.
  · 각 화면이 만든 메시지를 내용 변경 없이 순서대로 전달하되, 지정한 쪽의 'move' 메시지만 2초 늦춘다.
  · 방장(흰) 3분 · 손님 없음 → 방장 제한시간 3분.
시나리오:
  A. 흰(방장)의 두 move 를 각각 2초 지연 — e2e4 e7e5 g1f3 b8c6
  B. 무지연 같은 4수
  C. 8수 대조군 — 흑(손님)의 두 move(g8f6·f8c5)만 각각 2초 지연
  D. A 뒤 색을 바꾼 재대국
  E. 시간패 — 양쪽 승자·결과·기록 같음 (흰 시간패, 재대국 뒤 흑 시간패)
"""
import json, sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10143
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r41-01')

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

SNAP = """() => { const d=__diag(); const cm=document.getElementById('clkMe'), co=document.getElementById('clkOpp');
  return {screen:screen, timer:d.timer, cw:+d.clockW.toFixed(3), cb:+d.clockB.toFixed(3), meT:cm.hidden?null:cm.textContent, opT:co.hidden?null:co.textContent,
          code:NET.code, seat:seat, isHost:NET.isHost, netTimer:NET.clock?NET.clock.tm:null, t0:NET.clock?NET.clock.t0:0,
          offset:+(NET.clockOffset||0).toFixed(1), snap: d.netSnap, movesApplied:NET.movesApplied, turn:st.turn, over:over,
          endResult: END ? END.result : null, endWinner: END ? END.winner : null, endText: document.getElementById('endText').textContent,
          counted: countedGame, wins: localStorage.getItem('catchess_wins'), losses: localStorage.getItem('catchess_losses'),
          msg:document.getElementById('netMsg').textContent }; }"""


class Pair:
    def __init__(self, pw, br):
        self.br = br
        self.log = []
        self.pending = []          # [(deliver_at, dst_tag, msg)]
        self.delay = {'H': 0.0, 'G': 0.0}     # 쪽별 'move' 메시지 지연(초)
        self.ctx_h, self.host = self._mk(br)
        self.ctx_g, self.guest = self._mk(br)
        for pg in (self.host, self.guest):
            pg.evaluate("() => setLang('ko')")

    def _mk(self, br):
        ctx, pg = new_ctx(br, NO_SW + PEER_STUB, 390, 844)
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
                    else:
                        self._deliver(dst_tag, m)
            now = time.time()
            keep = []
            for (due, dst_tag, m) in self.pending:
                if due <= now:
                    self.log.append({'from': 'H' if dst_tag == 'G' else 'G', 't': 'move', 'm': m, 'at': time.time(), 'delayed': True})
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

    def snap(self, pg):
        return pg.evaluate(SNAP)

    def moves_n(self, n, timeout=8.0):
        """양쪽 화면에 n 수가 모두 반영될 때까지 중계한다."""
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                a = self.host.evaluate("() => NET.movesApplied")
                b = self.guest.evaluate("() => NET.movesApplied")
            except Exception:
                a = b = -1
            if a >= n and b >= n:
                return True
            self.pump(0.08)
        return False

    def play(self, move, timeout=8.0):
        """차례인 쪽 화면에서 실제 commitMove 로 둔다(법합수만)."""
        f, t = sq(move[:2]), sq(move[2:4])
        for who in ('H', 'G'):
            pg = self.host if who == 'H' else self.guest
            turn = pg.evaluate("() => st.turn")
            mine = pg.evaluate("() => meColor()")
            if turn == mine:
                ok = pg.evaluate("""(a) => { const lm = legalMoves(st).filter(m => m.from === a[0] && m.to === a[1]); if (!lm.length) return false; commitMove(lm[0]); return true; }""", [f, t])
                if not ok:
                    raise RuntimeError('illegal move %s' % move)
                n = pg.evaluate("() => NET.movesApplied")
                self.moves_n(n, timeout)
                return who
        raise RuntimeError('no side to move for %s' % move)

    def close(self):
        for e in (self.host._errs, self.guest._errs):
            if e:
                print('PAGEERR', e[:2])
        self.ctx_h.close(); self.ctx_g.close()


def diffs(hs, gs):
    return abs(hs['cw'] - gs['cw']), abs(hs['cb'] - gs['cb'])


def check_sync(tag, hs, gs, tol=1.0):
    dw, db = diffs(hs, gs)
    R.chk('%s: 양쪽 시계 차이 표시 한 단위(1초) 이내 (Δw=%.3f Δb=%.3f)' % (tag, dw, db), dw <= tol and db <= tol, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    R.chk('%s: 같은 차례·같은 수순' % tag, hs['turn'] == gs['turn'] and hs['movesApplied'] == gs['movesApplied'], (hs['turn'], gs['turn'], hs['movesApplied'], gs['movesApplied']))
    return dw, db


def run_delay_white(pw, br):
    P = Pair(pw, br)
    P.setup('3', 'me', 'none')
    hs, gs = P.snap(P.host), P.snap(P.guest)
    R.chk('A0 대국 시작: 양쪽 3분·흰 차례', hs['screen'] == 'game' and gs['screen'] == 'game' and hs['timer'] == '3' and gs['timer'] == '3' and hs['turn'] == 'w' and gs['turn'] == 'w', (hs['timer'], gs['timer']))
    check_sync('A1 시작 직후', hs, gs)

    # 흰 두 수(e2e4·g1f3)만 각각 2초 늦춘다
    P.delay['H'] = 2.0
    t_first = time.time()
    P.play('e2e4')
    R.chk('A2 흰 첫 수 전달까지 2초 이상 걸림(지연 조건)', time.time() - t_first >= 1.9, round(time.time() - t_first, 2))
    hs, gs = P.snap(P.host), P.snap(P.guest)
    check_sync('A3 첫 수(2초 지연) 전달 직후', hs, gs)
    mv1 = [x['m'] for x in P.log if x.get('t') == 'move']
    R.chk('A4 착수 메시지에 수순 번호·스냅샷(양쪽 잔여 시간·기준 시각·제한시간) 실림',
          len(mv1) >= 1 and mv1[0].get('ply') == 0 and isinstance(mv1[0].get('snap'), dict) and
          mv1[0]['snap'].get('tm') == '3' and mv1[0]['snap'].get('ply') == 1 and
          all(isinstance(mv1[0]['snap'].get(k), (int, float)) for k in ('w', 'b', 't0')) and mv1[0]['snap']['t0'] > 1e12,
          json.dumps(mv1[0], ensure_ascii=False)[:300] if mv1 else None)

    P.play('e7e5')
    P.play('g1f3')
    P.play('b8c6')
    time.sleep(3.0)
    hs, gs = P.snap(P.host), P.snap(P.guest)
    dw, db = check_sync('A5 4수(흰 2수 2초 지연) 반영 후 3초', hs, gs)
    R.chk('A6 흰·검 잔여 시간이 3분에서 정상 감소(양쪽 160~180초)', 150 <= hs['cw'] < 180 and 150 <= hs['cb'] < 180 and 150 <= gs['cw'] < 180 and 150 <= gs['cb'] < 180, (hs['cw'], gs['cw'], hs['cb'], gs['cb']))
    R.chk('A7 화면 표시(mm:ss)도 1초 이내', abs((int(hs['meT'][:2]) * 60 + int(hs['meT'][3:])) - (int(gs['opT'][:2]) * 60 + int(gs['opT'][3:]))) <= 1, (hs['meT'], gs['opT']))
    P.host.screenshot(path=str(SHOTS / 'r41-01-A-delay-host.png'))
    P.guest.screenshot(path=str(SHOTS / 'r41-01-A-delay-guest.png'))

    # D. 색을 바꾼 재대국
    P.delay['H'] = 0.0
    P.host.evaluate("() => endGame('resign', true)")
    P.pump(0.5)
    R.chk('A8 기권 전달: 양쪽 종료', P.snap(P.host)['over'] and P.snap(P.guest)['over'])
    P.guest.evaluate("() => newGame()")
    P.pump(0.9); time.sleep(0.2)
    hr, gr = P.snap(P.host), P.snap(P.guest)
    R.chk('A9 재대국: 선후공 교체(방장 b · 손님 w) · 둘 다 3분', hr['seat'] == 'b' and gr['seat'] == 'w' and hr['timer'] == '3' and gr['timer'] == '3', (hr['seat'], gr['seat']))
    check_sync('A10 재대국 직후', hr, gr)
    R.chk('A11 재대국 시계 170~180초', 170 <= hr['cw'] <= 180 and 170 <= gr['cw'] <= 180, (hr['cw'], gr['cw']))

    # E1. 재대국 판(방장 흑·손님 흰): 손님(흰)이 e2e4 → 이제 흑 차례 → 흑 시간패 → 승자 흰, 양쪽 같음
    P.play('e2e4')
    t0 = P.host.evaluate("() => Date.now()")
    for pg in (P.host, P.guest):
        pg.evaluate("""(t0) => { NET.snap = {tm:'3', ply:1, w:179, b:0.7, t0:t0}; NET.clock = {tm:'3', t0:t0}; clockLast = nowMs(); }""", t0)
    P.pump(1.6)
    hr, gr = P.snap(P.host), P.snap(P.guest)
    R.chk('E1 흑 시간패: 양쪽 종료 · 결과 timeout · 승자 w · 기록 안 함',
          hr['over'] and gr['over'] and hr['endResult'] == 'timeout' and gr['endResult'] == 'timeout' and hr['endWinner'] == 'w' and gr['endWinner'] == 'w'
          and hr['counted'] is False and gr['counted'] is False and hr['wins'] is None and gr['losses'] is None, (hr['endResult'], hr['endWinner'], gr['endResult'], gr['endWinner']))
    R.chk('E2 시간패 안내 문구가 각자 색에 맞게 다름(방장=내 시간, 손님=상대 시간)',
          '내 시간이 먼저' in hr['endText'] and '상대 시간이 먼저' in gr['endText'], (hr['endText'], gr['endText']))
    P.host.screenshot(path=str(SHOTS / 'r41-01-E1-timeout-host.png'))
    P.guest.screenshot(path=str(SHOTS / 'r41-01-E1-timeout-guest.png'))
    R.chk('A12 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()


def run_control(pw, br, delayed_side, label, moves, delay_secs=2.0):
    P = Pair(pw, br)
    P.setup('3', 'me', 'none')
    P.delay[delayed_side] = delay_secs
    for mv in moves:
        P.play(mv)
    time.sleep(2.8)
    hs, gs = P.snap(P.host), P.snap(P.guest)
    dw, db = check_sync(label, hs, gs)
    P.close()
    return dw, db


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        run_delay_white(pw, br)
        # B. 무지연 4수
        run_control(pw, br, None, 'B 무지연 4수', ['e2e4', 'e7e5', 'g1f3', 'b8c6'])
        # C. 흑(손님) 두 수만 2초 지연 — 8수 대조군
        run_control(pw, br, 'G', 'C 흑 2수 지연 8수', ['e2e4', 'e7e5', 'g1f3', 'b8c6', 'f1c4', 'g8f6', 'd2d3', 'f8c5'])
        # C2. 흰 지연 반복(다른 수순) — 반복 검증
        run_control(pw, br, 'H', 'C2 흰 지연 반복', ['d2d4', 'd7d5', 'c2c4', 'e7e6'])
        br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
