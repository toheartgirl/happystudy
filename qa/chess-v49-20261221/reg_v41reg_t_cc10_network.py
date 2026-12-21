#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 CC-10 / CC-12 — 정적 배포 api/ping 404 제거 + 연결 실패 안내 구분.

· 정적 배포(127.0.0.1, 피클 표식 없음): api/* 요청 0건 · 콘솔 오류 0 · transport peer
· 연결 서비스 실패(스크립트 로드 실패 / network·server-error) ↔ 기기 간 직접 통신 실패(WebRTC 미연결·timeout) 문구 구분 (KR·EN)
· 없는 방(peer-unavailable)은 기존 '방 없음' 안내 유지
"""
import sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, tap_sel

PORT = 10118
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('cc10')

MSG_LOAD_KO = '연결 서비스를 불러오지 못했어요. 인터넷 연결을 확인해 주세요.'
MSG_DOWN_KO = '연결 서비스에 연결하지 못했어요. 인터넷 연결을 확인해 주세요.'
MSG_DEV_JOIN_KO = '친구 폰과 직접 연결하지 못했어요. 두 폰의 인터넷(와이파이·데이터)을 확인해 주세요.'
MSG_DEV_HOST_KO = '친구 폰과 직접 연결하지 못했어요. 두 폰의 인터넷(와이파이·데이터)을 확인하거나 방을 새로 만들어 주세요.'
MSG_LOAD_EN = 'Could not load the connection service. Check your internet connection.'
MSG_DOWN_EN = 'Could not reach the connection service. Check your internet connection.'
MSG_DEV_JOIN_EN = "Could not connect directly to your friend's phone. Check both phones' internet (Wi-Fi or data)."

PEER_STUB = r"""
(function(){
  window.__peerSent = [];
  window.__peerAutoError = null; window.__peerConnectMode = 'open';
  function mkConn(role){
    return { open:false, _h:{}, role:role,
      on:function(ev,cb){ (this._h[ev]=this._h[ev]||[]).push(cb); return this; },
      emit:function(ev,a){ var l=this._h[ev]||[]; for(var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){} } },
      send:function(m){ window.__peerSent.push(JSON.parse(JSON.stringify(m))); },
      close:function(){ var w=this.open; this.open=false; if(w) this.emit('close'); } };
  }
  function StubPeer(id, opts){
    var self=this; this.id=id; this._h={}; window.__lastPeer=this;
    this.on=function(ev,cb){ (this._h[ev]=this._h[ev]||[]).push(cb); return this; };
    this.emit=function(ev,a){ var l=this._h[ev]||[]; for(var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){} } };
    this.destroy=function(){ window.__peerDestroyed=(window.__peerDestroyed||0)+1; };
    this.connect=function(pid,o){
      window.__peerConnectTo=pid;
      var c=mkConn('guest'); window.__conn=c;
      if (window.__peerConnectMode === 'open') setTimeout(function(){ c.open=true; c.emit('open'); }, 30);
      return c;
    };
    setTimeout(function(){ self.emit('open', self.id||'guest-peer'); }, 30);
    if (window.__peerAutoError) setTimeout(function(){ self.emit('error', {type: window.__peerAutoError}); }, 260);
  }
  window.Peer = StubPeer;
  window.__peerEmitError = function(type){ var p=window.__lastPeer; if(p) p.emit('error', {type:type}); };
})();
"""


def friend_panel(pg):
    return pg.evaluate("() => ({screen:screen, mode:mode, checked:NET.checked, avail:NET.available, transport:NET.transport, apiSkipped:NET.apiSkipped, msg:document.getElementById('netMsg').textContent, msgErr:document.getElementById('netMsg').className, startHidden:document.getElementById('netStart').hidden, code:NET.code})")


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)

        # ═══ A. 정적 배포: api/ping 요청 자체가 없음 ════════════════════════════
        ctx, pg = new_ctx(br, NO_SW + PEER_STUB, 390, 844)
        reqs, bads, errs = [], [], []
        pg.on('request', lambda r: reqs.append(r.url))
        pg.on('response', lambda r: bads.append((r.status, r.url)) if r.status >= 400 else None)
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        R.chk('A1 첫 로드: api 요청 0 · 콘솔 오류 0 · 404 0', not [u for u in reqs if '/api/' in u] and not errs and not bads, ([u for u in reqs if '/api/' in u][:2], errs[:2], bads[:2]))
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        pg.click('#homeNet'); pg.wait_for_timeout(100)
        pg.wait_for_function("() => NET.checked === true", timeout=6000)
        pg.wait_for_timeout(300)
        f = friend_panel(pg)
        api_reqs = [u for u in reqs if '/api/' in u]
        R.chk('A2 친구 대전 화면: api/ping 을 아예 부르지 않음(요청 0)', f['apiSkipped'] is True and len(api_reqs) == 0, (f, api_reqs))
        R.chk('A3 정적 배포: transport peer · 연결 가능 (#netStart 보임)', f['avail'] is True and f['transport'] == 'peer' and f['startHidden'] is False, f)
        R.chk('A4 친구 대전 화면 콘솔 오류 0 · 404 0 (api/ping 404 없음)', not errs and not bads, (errs[:2], bads[:2]))
        pg.screenshot(path=str(SHOTS / 'cc10-static-friend.png'))
        ctx.close()

        # ═══ B. 연결 서비스를 불러오지 못함 (PeerJS 스크립트 로드 실패) ══════════
        #   방 연결은 가능했는데(probe 성공) 이후 PeerJS 스크립트를 다시 불러오다 실패한 상황
        for lang, want in (('ko', MSG_LOAD_KO), ('en', MSG_LOAD_EN)):
            ctx, pg = new_ctx(br, NO_SW + PEER_STUB, 390, 844)
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
            pg.evaluate("(l) => { setLang(l); openSetupFor('friend'); }", lang); pg.wait_for_timeout(250)
            pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
            pg.route('**/peerjs*', lambda route: route.abort())
            pg.evaluate("() => { try{ delete window.Peer; }catch(e){ window.Peer = undefined; } peerLoadState = 0; }")
            pg.click('#netCreate'); pg.wait_for_timeout(900)
            st = friend_panel(pg)
            R.chk('B[%s] 스크립트 로드 실패 → 연결 서비스 불러오기 실패 안내' % lang, st['msg'] == want and 'err' in st['msgErr'], (st, errs[:2]))
            pg.screenshot(path=str(SHOTS / ('cc10-service-load-%s.png' % lang)))
            ctx.close()

        # ═══ C. 연결 서비스 오류(network) — 방 만들기 / 참가 (KR·EN) ══════════════
        ctx, pg = new_ctx(br, NO_SW + PEER_STUB, 390, 844)
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { setLang('ko'); openSetupFor('friend'); }"); pg.wait_for_timeout(250)
        pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
        pg.click('#netCreate'); pg.wait_for_timeout(300)
        pg.evaluate("() => window.__peerEmitError('network')"); pg.wait_for_timeout(250)
        st = friend_panel(pg)
        R.chk('C1 방 만들기 중 network 오류 → 연결 서비스 안내', st['msg'] == MSG_DOWN_KO and 'err' in st['msgErr'], st)
        pg.screenshot(path=str(SHOTS / 'cc10-service-down-ko.png'))
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(250)
        st = friend_panel(pg)
        R.chk('C2 같은 안내 영어로 전환', st['msg'] == MSG_DOWN_EN, st['msg'])
        ctx.close()

        # ═══ D. 방 참가 중 네트워크 오류 → 연결 서비스 안내 (기기 간 실패와 구분) ══
        ctx, pg = new_ctx(br, NO_SW + PEER_STUB + "\nwindow.__peerConnectMode='hang';\nwindow.__peerAutoError='network';\n", 390, 844)
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { setLang('ko'); openSetupFor('friend'); }"); pg.wait_for_timeout(250)
        pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
        pg.fill('#netCode', '4821'); pg.click('#netJoin'); pg.wait_for_timeout(700)
        st = friend_panel(pg)
        R.chk('D1 참가 중 network 오류 → 연결 서비스 안내(기기 간 통신 안내 아님)', st['msg'] == MSG_DOWN_KO, st)
        ctx.close()

        # ═══ E. 기기 간 직접 통신 실패 — webrtc 오류 ═════════════════════════════
        for lang, want in (('ko', MSG_DEV_JOIN_KO), ('en', MSG_DEV_JOIN_EN)):
            ctx, pg = new_ctx(br, NO_SW + PEER_STUB + "\nwindow.__peerConnectMode='hang';\nwindow.__peerAutoError='webrtc';\n", 390, 844)
            pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
            pg.evaluate("(l) => { setLang(l); openSetupFor('friend'); }", lang); pg.wait_for_timeout(250)
            pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
            pg.fill('#netCode', '4821'); pg.click('#netJoin'); pg.wait_for_timeout(600)
            st = friend_panel(pg)
            R.chk('E[%s] 참가 중 webrtc 오류 → 친구 폰과 직접 연결 실패 안내' % lang, st['msg'] == want and 'err' in st['msgErr'], st)
            pg.screenshot(path=str(SHOTS / ('cc10-device-fail-%s.png' % lang)))
            ctx.close()

        # ═══ F. 기기 간 직접 통신 실패 — 연결이 열리지 않고 12초 타임아웃 ════════
        ctx, pg = new_ctx(br, NO_SW + PEER_STUB + "\nwindow.__peerConnectMode='hang';\n", 390, 844)
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { setLang('ko'); openSetupFor('friend'); }"); pg.wait_for_timeout(250)
        pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
        pg.fill('#netCode', '4821'); pg.click('#netJoin'); pg.wait_for_timeout(600)
        mid = friend_panel(pg)
        R.chk('F1 연결 대기 중에는 "친구 방에 연결하는 중이에요..."', '친구 방에 연결하는 중' in mid['msg'], mid['msg'])
        pg.wait_for_function("() => NET.busy === false && NET.code === null", timeout=16000)
        st = friend_panel(pg)
        R.chk('F2 12초 뒤 연결 열리지 않음 → 친구 폰과 직접 연결 실패 안내', st['msg'] == MSG_DEV_JOIN_KO and 'err' in st['msgErr'], st)
        pg.screenshot(path=str(SHOTS / 'cc10-device-timeout.png'))
        ctx.close()

        # ═══ G. 방 만들기 중 webrtc 오류 → 기기 간 실패(방 새로 만들기 안내) ══════
        ctx, pg = new_ctx(br, NO_SW + PEER_STUB, 390, 844)
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { setLang('ko'); openSetupFor('friend'); }"); pg.wait_for_timeout(250)
        pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
        pg.click('#netCreate'); pg.wait_for_timeout(300)
        pg.evaluate("() => window.__peerEmitError('webrtc')"); pg.wait_for_timeout(250)
        st = friend_panel(pg)
        R.chk('G1 방 만들기 중 webrtc 오류 → 기기 간 실패(방 새로 만들기 포함)', st['msg'] == MSG_DEV_HOST_KO, st)
        ctx.close()

        # ═══ H. 없는 방(peer-unavailable)은 기존 '방 없음' 안내 유지 ═══════════════
        ctx, pg = new_ctx(br, NO_SW + PEER_STUB + "\nwindow.__peerConnectMode='hang';\nwindow.__peerAutoError='peer-unavailable';\n", 390, 844)
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { setLang('ko'); openSetupFor('friend'); }"); pg.wait_for_timeout(250)
        pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
        pg.fill('#netCode', '4821'); pg.click('#netJoin')
        # 전파 지연 대비 재시도 2회(1.5초 간격) 뒤 세 번째 peer-unavailable 에서 최종 안내
        try:
            pg.wait_for_function("() => document.getElementById('netMsg').textContent === '그 코드의 방이 없어요. 코드를 다시 확인해 주세요.'", timeout=8000)
        except Exception:
            pass
        st = friend_panel(pg)
        R.chk('H1 peer-unavailable → "그 코드의 방이 없어요" 안내 유지', st['msg'] == '그 코드의 방이 없어요. 코드를 다시 확인해 주세요.', st)
        ctx.close()

        br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
