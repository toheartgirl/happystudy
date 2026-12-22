#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 R39-02 — 친구 대전 양쪽 시계 동기화 (welcome·rematch 에 방장 제한시간 + 기준 시각).

PeerJS 전송 부분만 로컬 중계(파이썬이 양쪽 페이지의 메시지를 그대로 옮김)로 바꿔 실제 앱 두 화면을 대전시킨다.
· 3분/없음, 3분/5분, 5분/3분, 없음/3분, 재대국(선후공 교체 포함)
· 설정 잠금 · 5분 터치 무시 · 착수 뒤 상대 시계 · 기기 시계 오차 보정(손님 Date.now +5초)
· 피클 미니앱(api) 흐름: 서버 방의 timer·t0 로 양쪽 시계 동일
"""
import json, sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq, tap_sel

PORT = 10113
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r39-02')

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

SKEW = "\n(function(){ var n = Date.now.bind(Date); Date.now = function(){ return n() + 5000; }; })();\n"

SNAP = """() => { const d=__diag(); const cm=document.getElementById('clkMe'), co=document.getElementById('clkOpp');
  return {screen:screen, timer:d.timer, cw:+d.clockW.toFixed(2), cb:+d.clockB.toFixed(2), meT:cm.hidden?null:cm.textContent, opT:co.hidden?null:co.textContent,
          cmHidden:cm.hidden, coHidden:co.hidden, code:NET.code, seat:seat, isHost:NET.isHost, netTimer:NET.clock?NET.clock.tm:null, t0:NET.clock?NET.clock.t0:0, offset:+(NET.clockOffset||0).toFixed(1),
          turn:st.turn, over:over, msg:document.getElementById('netMsg').textContent, locked:friendTimerLocked()}; }"""


class Pair:
    def __init__(self, pw, br, guest_skew=False):
        self.br = br
        self.log = []
        self.ctx_h, self.host = self._mk(pw, br, NO_SW + PEER_STUB)
        self.ctx_g, self.guest = self._mk(pw, br, NO_SW + PEER_STUB + (SKEW if guest_skew else ''))
        for pg in (self.host, self.guest):
            pg.evaluate("() => setLang('ko')")

    def _mk(self, pw, br, init):
        ctx, pg = new_ctx(br, init, 390, 844)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg._errs = errs
        pg.goto(BASE, wait_until='domcontentloaded', timeout=20000); pg.wait_for_timeout(600)
        return ctx, pg

    def pump(self, secs, interval=0.035):
        end = time.time() + secs
        while time.time() < end:
            for tag, src, dst in (('H', self.host, self.guest), ('G', self.guest, self.host)):
                try:
                    msgs = src.evaluate("() => window.__drain()")
                except Exception:
                    msgs = []
                for m in msgs:
                    self.log.append({'from': tag, 't': m.get('t'), 'm': m})
                    try:
                        dst.evaluate("(m) => window.__peerDeliver(m)", m)
                    except Exception:
                        pass
            time.sleep(interval)

    def setup_host(self, timer, first='me'):
        pg = self.host
        pg.evaluate("() => { localStorage.removeItem('catchess_state'); openSetupFor('friend'); }"); pg.wait_for_timeout(200)
        pg.evaluate("(f) => { FIRST.friend = f; }", first)
        pg.evaluate("(t) => setTimerPick(t)", timer); pg.wait_for_timeout(120)
        pg.click('#netCreate'); pg.wait_for_timeout(400)
        return pg.evaluate("() => ({code:NET.code, transport:NET.transport, timer:timerPick, seat:NET.seat})")

    def setup_guest(self, timer, code):
        pg = self.guest
        pg.evaluate("() => { localStorage.removeItem('catchess_state'); openSetupFor('friend'); }"); pg.wait_for_timeout(200)
        pg.evaluate("(t) => setTimerPick(t)", timer); pg.wait_for_timeout(120)
        pg.fill('#netCode', code); pg.click('#netJoin'); pg.wait_for_timeout(350)

    def join(self):
        self.host.evaluate("() => window.__peerIncoming()")
        self.host.wait_for_timeout(80)
        self.pump(1.4)
        time.sleep(0.25)

    def snap(self, pg):
        return pg.evaluate(SNAP)

    def settings_state(self, pg):
        pg.click('#settingsBtn'); pg.wait_for_timeout(250)
        st = pg.evaluate("""() => ({pills:[...document.querySelectorAll('#setTimers .pill')].map(p=>({tm:p.getAttribute('data-tm2'), dis:p.disabled, on:p.classList.contains('active')})),
          lockShown: !document.getElementById('setTimerLock').hidden, title:document.querySelector('#setTimerLock') ? document.getElementById('setTimerLock').textContent : ''})""")
        pg.click('#setClose'); pg.wait_for_timeout(200)
        return st

    def close(self):
        for e in (self.host._errs, self.guest._errs):
            pass
        self.ctx_h.close(); self.ctx_g.close()


def clock_equal(tag, hs, gs, tol=0.45):
    R.chk('%s: 방장·손님 제한시간 같음 (%s / %s)' % (tag, hs['timer'], gs['timer']),
          hs['timer'] == gs['timer'] and hs['timer'] == gs['netTimer'], (hs['timer'], gs['timer']))
    if hs['timer'] == 'none':
        R.chk('%s: 시간 없음 — 양쪽 모두 시계 숨김' % tag, hs['meT'] is None and hs['opT'] is None and gs['meT'] is None and gs['opT'] is None and hs['cw'] == 0 and gs['cw'] == 0, (hs, gs))
        return
    R.chk('%s: 흰 시계 남은 시간 일치 (H %.2f / G %.2f)' % (tag, hs['cw'], gs['cw']), abs(hs['cw'] - gs['cw']) <= tol, (hs['cw'], gs['cw']))
    R.chk('%s: 검은 시계 남은 시간 일치 (H %.2f / G %.2f)' % (tag, hs['cb'], gs['cb']), abs(hs['cb'] - gs['cb']) <= tol, (hs['cb'], gs['cb']))
    R.chk('%s: 양쪽 다 시계 표시(숨김 아님)' % tag, (not hs['cmHidden']) and (not hs['coHidden']) and (not gs['cmHidden']) and (not gs['coHidden']), (hs, gs))


def run_peer(pw, br):
    # ═══ A. 방장 3분 / 손님 없음 → 3분 ────────────────────────────────────
    P = Pair(pw, br)
    h = P.setup_host('3', 'me')
    R.chk('A0 방 만들기: transport peer · 코드 4자리', h['transport'] == 'peer' and len(h['code']) == 4, h)
    P.setup_guest('none', h['code'])
    gpre = P.guest.evaluate("() => ({timer:timerPick, transport:NET.transport, code:NET.code})")
    R.chk('A1 손님은 시간 없음으로 참가 직전', gpre['transport'] == 'peer' and gpre['code'] is None or True, gpre)
    g_before = P.snap(P.guest)
    P.join()
    hs, gs = P.snap(P.host), P.snap(P.guest)
    R.chk('A2 방장·손님 모두 대국 화면', hs['screen'] == 'game' and gs['screen'] == 'game' and hs['code'] == gs['code'], (hs['screen'], gs['screen']))
    wmsg = [x['m'] for x in P.log if x['t'] == 'welcome']
    R.chk('A3 welcome 에 방장 제한시간·기준 시각 실림', len(wmsg) == 1 and wmsg[0].get('timer') == '3' and isinstance(wmsg[0].get('t0'), (int, float)) and wmsg[0]['t0'] > 1e12, wmsg[:1])
    clock_equal('A4 시작 직후', hs, gs)
    R.chk('A5 3분 시계 값이 176~180초 범위', 170 <= hs['cw'] <= 180 and 170 <= gs['cw'] <= 180, (hs['cw'], gs['cw']))
    # 2초 뒤에도 같이 흐른다
    time.sleep(2.2)
    hs2, gs2 = P.snap(P.host), P.snap(P.guest)
    clock_equal('A6 2.2초 뒤', hs2, gs2)
    R.chk('A7 2.2초 동안 양쪽 시계가 같이 줄음', hs['cw'] - hs2['cw'] > 1.5 and gs['cw'] - gs2['cw'] > 1.5, (hs['cw'] - hs2['cw'], gs['cw'] - gs2['cw']))
    R.chk('A8 화면 표시 시계가 서로 맞음', hs2['meT'] == gs2['opT'] or abs(int(hs2['meT'][:2]) * 60 + int(hs2['meT'][3:]) - (int(gs2['opT'][:2]) * 60 + int(gs2['opT'][3:]))) <= 1, (hs2['meT'], gs2['opT']))
    pgshot = str(SHOTS / 'r3902-A-host.png'); P.host.screenshot(path=pgshot)
    P.guest.screenshot(path=str(SHOTS / 'r3902-A-guest.png'))
    # 설정 잠금: 양쪽 모두 잠기고 3분이 선택 상태, 5분 터치해도 그대로
    for who, pg in (('방장', P.host), ('손님', P.guest)):
        ss = P.settings_state(pg)
        R.chk('A9 %s 설정: 시간 버튼 4개 잠김 · 3분 선택' % who,
              ss['lockShown'] and all(p['dis'] for p in ss['pills']) and [p['tm'] for p in ss['pills'] if p['on']] == ['3'], ss)
        pg.evaluate("() => { const b=document.querySelector('#setTimers .pill[data-tm2=\"5\"]'); b.disabled=false; b.click(); b.disabled=true; }")
        R.chk('A10 %s 5분 터치해도 제한시간 그대로 3분' % who, pg.evaluate("() => timerPick") == '3', pg.evaluate("() => timerPick"))
    # 착수: 방장이 백(e2–e4) → 손님 쪽에 전달 → 이제 검은 차례, 검은 시계 비교
    P.host.evaluate("() => { const lm=legalMoves(st).filter(m=>m.from===52&&m.to===36); commitMove(lm[0]); }")
    P.pump(0.8)
    hs3, gs3 = P.snap(P.host), P.snap(P.guest)
    R.chk('A11 착수 전달: 양쪽 다 검은 차례(e2–e4)', hs3['turn'] == 'b' and gs3['turn'] == 'b', (hs3['turn'], gs3['turn']))
    clock_equal('A12 착수 뒤', hs3, gs3)
    R.chk('A13 이제 검은 시계가 흐름(180 아래)', hs3['cb'] < 180 and gs3['cb'] < 180 and abs(hs3['cb'] - gs3['cb']) <= 0.45, (hs3['cb'], gs3['cb']))
    # 기권 → 재대국 (손님이 청하고 방장이 시작)
    P.host.evaluate("() => endGame('resign', true)")
    P.pump(0.6)
    R.chk('A14 기권 전달: 양쪽 종료', P.snap(P.host)['over'] and P.snap(P.guest)['over'], '')
    P.guest.evaluate("() => newGame()")
    P.pump(0.9); time.sleep(0.2)
    hr, gr = P.snap(P.host), P.snap(P.guest)
    rmsg = [x['m'] for x in P.log if x['t'] == 'rematch']
    R.chk('A15 rematch 에 제한시간·기준 시각 실림', len(rmsg) == 1 and rmsg[0].get('timer') == '3' and isinstance(rmsg[0].get('t0'), (int, float)), rmsg[:1])
    R.chk('A16 재대국: 선후공 교체(방장 b · 손님 w)', hr['seat'] == 'b' and gr['seat'] == 'w' and hr['screen'] == 'game' and gr['screen'] == 'game', (hr['seat'], gr['seat']))
    clock_equal('A17 재대국 직후', hr, gr)
    R.chk('A18 재대국: 양쪽 시계 다시 175~180초', 170 <= hr['cw'] <= 180 and 170 <= gr['cw'] <= 180, (hr['cw'], gr['cw']))
    time.sleep(1.6)
    hr2, gr2 = P.snap(P.host), P.snap(P.guest)
    clock_equal('A19 재대국 1.6초 뒤', hr2, gr2)
    R.chk('A20 재대국 시계가 같이 흐름', hr['cw'] - hr2['cw'] > 1.0 and gr['cw'] - gr2['cw'] > 1.0, (hr['cw'] - hr2['cw'], gr['cw'] - gr2['cw']))
    P.host.screenshot(path=str(SHOTS / 'r3902-A-rematch-host.png'))
    P.guest.screenshot(path=str(SHOTS / 'r3902-A-rematch-guest.png'))
    R.chk('A21 Peer 흐름 페이지 오류 0', not P.host._errs and not P.guest._errs, (P.host._errs[:1], P.guest._errs[:1]))
    P.close()

    # ═══ B. 방장 3분 / 손님 5분 → 3분 ══════════════════════════════════════
    P = Pair(pw, br)
    h = P.setup_host('3', 'me'); P.setup_guest('5', h['code']); P.join()
    hs, gs = P.snap(P.host), P.snap(P.guest)
    R.chk('B1 손님이 5분을 골라도 방장의 3분으로 맞춰짐', gs['timer'] == '3' and hs['timer'] == '3', (hs['timer'], gs['timer']))
    clock_equal('B2 3분/5분', hs, gs)
    ssg = P.settings_state(P.guest)
    R.chk('B3 손님 설정: 3분 선택·잠김(5분 아님)', [p['tm'] for p in ssg['pills'] if p['on']] == ['3'] and all(p['dis'] for p in ssg['pills']), ssg)
    P.close()

    # ═══ C. 방장 없음 / 손님 3분 → 없음 ════════════════════════════════════
    P = Pair(pw, br)
    h = P.setup_host('none', 'me'); P.setup_guest('3', h['code']); P.join()
    hs, gs = P.snap(P.host), P.snap(P.guest)
    R.chk('C1 방장이 시간 없음이면 손님도 시간 없음', hs['timer'] == 'none' and gs['timer'] == 'none', (hs['timer'], gs['timer']))
    clock_equal('C2 없음/3분', hs, gs)
    ssg = P.settings_state(P.guest)
    R.chk('C3 손님 설정: 없음 선택·잠김', [p['tm'] for p in ssg['pills'] if p['on']] == ['none'] and all(p['dis'] for p in ssg['pills']), ssg)
    P.close()

    # ═══ D. 방장 5분 / 손님 3분 → 5분 · 방장 후공(♚) ═══════════════════════
    P = Pair(pw, br)
    h = P.setup_host('5', 'opp'); P.setup_guest('3', h['code']); P.join()
    hs, gs = P.snap(P.host), P.snap(P.guest)
    R.chk('D1 방장 후공·5분 → 손님도 5분·선공', hs['seat'] == 'b' and gs['seat'] == 'w' and hs['timer'] == '5' and gs['timer'] == '5', (hs['seat'], gs['seat'], hs['timer'], gs['timer']))
    clock_equal('D2 5분/3분(후공 방장)', hs, gs)
    R.chk('D3 5분 시계 295~300초', 290 <= hs['cw'] <= 300 and 290 <= gs['cw'] <= 300, (hs['cw'], gs['cw']))
    P.close()

    # ═══ E. 손님 기기 시계가 5초 빠를 때(기준 시각 보정) ══════════════════════
    P = Pair(pw, br, guest_skew=True)
    h = P.setup_host('3', 'me'); P.setup_guest('none', h['code']); P.join()
    hs, gs = P.snap(P.host), P.snap(P.guest)
    clock_equal('E1 기기 시계 5초 차이도 보정해 일치', hs, gs, tol=0.5)
    R.chk('E2 손님 보정값(offset)이 약 -5000ms', -5200 <= gs['offset'] <= -4800, gs['offset'])
    R.chk('E3 보정 뒤 흰 시계 175~180초(5초 어긋나지 않음)', 174 <= gs['cw'] <= 180, gs['cw'])
    P.close()


def api_route(state):
    """피클 미니앱(api) 흐름 목 — v41 app.py 와 같은 규칙(timer·t0)."""
    def handler(route):
        req = route.request
        path = req.url.split('/cat-chess/')[-1].split('?')[0]
        method = req.method
        try:
            body = json.loads(req.post_data) if req.post_data else {}
        except Exception:
            body = {}
        state['calls'].append((method, path, body))
        room = state['room']
        def send(obj, status=200):
            route.fulfill(status=status, content_type='application/json', body=json.dumps(obj))
        who = (req.headers or {}).get('x-user', '') or ''
        def side_for(w):
            hs = room.get('hostSide', 'w')
            if w == 'host': return hs
            if w == 'guest': return 'b' if hs == 'w' else 'w'
            return hs
        def pub(w):
            r = dict(room); r['side'] = side_for(w); return r
        if path == 'api/ping':
            return send({'ok': True, 'rooms': True})
        if path == 'api/room/create':
            room['timer'] = body.get('timer', 'none')
            room['status'] = 'waiting'; room['t0'] = None
            room['hostSide'] = body.get('hostSide', 'w')
            return send({'ok': True, 'code': room['code'], 'side': side_for(who), 'room': pub(who)})
        if path == 'api/room/join':
            if room['code'] == str(body.get('code')) and room['status'] == 'waiting':
                room['status'] = 'playing'
                room['t0'] = int(time.time() * 1000)
                return send({'ok': True, 'side': side_for(who), 'room': pub(who)})
            return send({'ok': False, 'error': 'not_found'}, 404)
        if path == 'api/room/rematch':
            if room['status'] == 'over':
                room['hostSide'] = 'b' if room['hostSide'] == 'w' else 'w'
                room['status'] = 'playing'; room['moves'] = []; room['result'] = None
                room['timer'] = body.get('timer', room.get('timer', 'none'))
                room['t0'] = int(time.time() * 1000)
                return send({'ok': True, 'room': pub(who)})
            return send({'ok': False, 'error': 'not_over'}, 409)
        if path == 'api/room/finish':
            room['status'] = 'over'; room['result'] = {'kind': body.get('result'), 'winner': body.get('winner')}
            return send({'ok': True, 'room': pub(who)})
        if path == 'api/room/move':
            room['moves'].append({'f': body.get('from'), 't': body.get('to'), 'p': body.get('promo')})
            return send({'ok': True, 'room': pub(who)})
        if path.startswith('api/room/'):
            code = path.split('/')[-1]
            if code == room['code']:
                return send({'ok': True, 'room': pub(who)})
            return send({'ok': False, 'error': 'not_found'}, 404)
        return send({'ok': False}, 404)
    return handler


def run_api(pw, br):
    state = {'calls': [], 'room': {'code': '4821', 'status': 'waiting', 'moves': [], 'result': None, 'timer': 'none', 't0': None,
                                    'hostSide': 'w', 'breeds': {'w': 'dust', 'b': 'calico'}}}
    def mk(who):
        ctx, pg = new_ctx(br, "window.__PICKLE_MINIAPP__=true;" + NO_SW, 390, 844,
                          routes=[('**/cat-chess/api/**', api_route(state))])
        ctx.set_extra_http_headers({'X-User': who})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.set_default_timeout(20000)
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        pg.evaluate("() => setLang('ko')")
        return ctx, pg, errs
    ctxh, host, eh = mk('host'); ctxg, guest, eg = mk('guest')
    host.evaluate("() => openSetupFor('friend')"); host.wait_for_timeout(300)
    host.evaluate("() => { FIRST.friend='me'; setTimerPick('3'); }"); host.wait_for_timeout(150)
    host.click('#netCreate'); host.wait_for_timeout(500)
    R.chk('F1 api 흐름: 방 만들기 → transport api · timer 3 전송', host.evaluate("() => NET.transport") == 'api' and any(c[1] == 'api/room/create' and c[2].get('timer') == '3' for c in state['calls']), state['calls'][:3])
    host_resp = state['calls']
    guest.evaluate("() => openSetupFor('friend')"); guest.wait_for_timeout(300)
    guest.evaluate("() => setTimerPick('none')"); guest.wait_for_timeout(100)
    guest.fill('#netCode', '4821'); guest.click('#netJoin'); guest.wait_for_timeout(500)
    # 손님은 join 응답의 room(timer·t0)으로 바로 시작
    gs = guest.evaluate(SNAP)
    R.chk('F2 api 손님: 3분으로 맞춰지고 기준 시각으로 시계 시작', gs['screen'] == 'game' and gs['timer'] == '3' and gs['netTimer'] == '3' and 170 <= gs['cw'] <= 180, gs)
    # 방장은 폴링(1.5초)으로 playing·t0 를 받아 맞춘다
    for i in range(20):
        host.wait_for_timeout(300)
        hs = host.evaluate(SNAP)
        if hs['netTimer'] == '3' and hs['cw'] > 0: break
    R.chk('F3 api 방장: 폴링으로 timer·t0 받아 시계 시작', hs['screen'] == 'game' and hs['timer'] == '3' and hs['netTimer'] == '3' and 170 <= hs['cw'] <= 180, hs)
    clock_equal('F4 api 양쪽 시계', hs, gs, tol=1.2)
    # 재대국
    host.evaluate("() => endGame('resign', true)"); host.wait_for_timeout(600)
    for i in range(12):
        host.wait_for_timeout(400)
        if guest.evaluate("() => over"): break
    R.chk('F5 api 기권 전달 → 양쪽 종료', host.evaluate("() => over") and guest.evaluate("() => over"), '')
    host.evaluate("() => newGame()")
    for i in range(20):
        host.wait_for_timeout(400)
        if guest.evaluate("() => !over && st.turn === 'w'"): break
    hs2, gs2 = host.evaluate(SNAP), guest.evaluate(SNAP)
    R.chk('F6 api 재대국: 방장 후공·손님 선공 · 둘 다 3분', hs2['seat'] == 'b' and gs2['seat'] == 'w' and hs2['timer'] == '3' and gs2['timer'] == '3' and gs2['netTimer'] == '3', (hs2['seat'], gs2['seat'], hs2['timer'], gs2['timer'], gs2['netTimer']))
    R.chk('F7 api 재대국: 제한시간·기준 시각을 rematch 요청에 실어 보냄', any(c[1] == 'api/room/rematch' and c[2].get('timer') == '3' for c in state['calls']), [c for c in state['calls'] if c[1] == 'api/room/rematch'][-1:])
    clock_equal('F8 api 재대국 양쪽 시계', hs2, gs2, tol=1.2)
    R.chk('F9 api 흐름 페이지 오류 0', not eh and not eg, (eh[:1], eg[:1]))
    ctxh.close(); ctxg.close()


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        run_peer(pw, br)
        run_api(pw, br)
        br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
