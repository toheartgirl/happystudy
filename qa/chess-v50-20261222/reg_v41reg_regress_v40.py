#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 회귀: 고양이 체스 v40 기능(친구 대전 📤 공유 버튼 + ?room=XXXX 초대 링크) 그대로 확인.
 v41 달라진 점: 정적 배포(표식 없음)에서는 api/ping 을 부르지 않고 PeerJS 로 간다 → 피클 미니앱(api) 흐름은
 window.__PICKLE_MINIAPP__=true 로 표시한 환경에서 확인한다.

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/chess-v40-20261219/verify_v40.py

· 로컬 정적 서버(127.0.0.1:10121) · 390×844 / 360×800 · 서비스워커 차단
· PeerJS 는 window.Peer 스텁(호스트 대기실 = setup 의 #netRoom, 스크린샷과 같은 흐름)
· 피클 미니앱 백엔드(api/...)는 Playwright route 목으로 재현
"""
import json, threading, http.server, socketserver, functools, pathlib, time, urllib.parse

ROOT = pathlib.Path('/workspace/work/happystudy')
SHOTS = pathlib.Path('/workspace/work/cat-chess-v50/shots')
SHOTS.mkdir(parents=True, exist_ok=True)
QA = pathlib.Path('/workspace/work/happystudy/qa/chess-v50-20261222')
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 10121), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:10121/cat-chess/index.html'
PAGE_BASE = 'http://127.0.0.1:10121/cat-chess/index.html'


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:240] if extra != '' else ''))


INIT_COMMON = r"""
try{ navigator.serviceWorker.register = function(){ return Promise.reject(new Error('off')); }; }catch(e){}
window.__shareCalls = [];
window.__clipCalls = [];
window.__shareBehavior = 'resolve';
window.__clipBehavior = 'ok';
"""

# navigator.share 스텁 (기본: 브라우저에 share 가 없으므로 defineProperty 로 심는다)
INIT_SHARE = INIT_COMMON + r"""
try{
  Object.defineProperty(navigator, 'share', { configurable:true, writable:true, value:function(data){
    window.__shareCalls.push(JSON.parse(JSON.stringify(data)));
    var b = window.__shareBehavior;
    if (b === 'abort') return Promise.reject(new DOMException('Share canceled', 'AbortError'));
    if (b === 'notallowed') return Promise.reject(new DOMException('Permission denied', 'NotAllowedError'));
    if (b === 'throw') throw new TypeError('share failed');
    return Promise.resolve();
  }});
}catch(e){ window.__shareErr = String(e); }
try{
  Object.defineProperty(navigator, 'clipboard', { configurable:true, value:{ writeText:function(t){
    window.__clipCalls.push(String(t));
    if (window.__clipBehavior === 'reject') return Promise.reject(new Error('no clipboard'));
    return Promise.resolve();
  }}});
}catch(e){ window.__clipErr = String(e); }
"""

# navigator.share 가 없는 환경 (미지원) — clipboard 는 스텁
INIT_NOSHARE = INIT_COMMON + r"""
try{ delete Navigator.prototype.share; }catch(e){}
try{ Object.defineProperty(navigator, 'share', { configurable:true, value: undefined }); }catch(e){}
try{
  Object.defineProperty(navigator, 'clipboard', { configurable:true, value:{ writeText:function(t){
    window.__clipCalls.push(String(t));
    if (window.__clipBehavior === 'reject') return Promise.reject(new Error('no clipboard'));
    return Promise.resolve();
  }}});
}catch(e){ window.__clipErr = String(e); }
"""

# PeerJS 스텁 — 호스트: new Peer(id) → open / 손님: new Peer(null) → open → connect()
INIT_PEER = r"""
(function(){
  function StubPeer(id, opts){
    this.id = id; this._h = {};
    var self = this;
    this.on = function(ev, cb){ (this._h[ev] = this._h[ev] || []).push(cb); return this; };
    this.emit = function(ev, a){ var l = this._h[ev] || []; for (var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){} } };
    this.destroy = function(){ window.__peerDestroyed = (window.__peerDestroyed || 0) + 1; };
    this.connect = function(pid, o){
      window.__peerConnectTo = pid;
      var conn = { open:false, _h:{},
        on:function(ev, cb){ (this._h[ev] = this._h[ev] || []).push(cb); return this; },
        send:function(m){ (window.__peerSent = window.__peerSent || []).push(m); },
        close:function(){ this.open = false; } };
      window.__lastConn = conn;
      setTimeout(function(){ conn.open = true; var l = conn._h.open || []; for (var i=0;i<l.length;i++){ try{ l[i](); }catch(e){} } }, 30);
      return conn;
    };
    setTimeout(function(){ self.emit('open', self.id || 'guest-peer'); }, 30);
  }
  window.Peer = StubPeer;
  window.__sendWelcome = function(code, hostSide, breeds){
    var conn = window.__lastConn; if (!conn) return false;
    var l = conn._h.data || [];
    for (var i=0;i<l.length;i++){ try{ l[i]({t:'welcome', code:code, gid:'reg-v40-gid', breeds:breeds || {w:'dust', b:'calico'}, hostSide:hostSide || 'w'}); }catch(e){} }
    return l.length > 0;
  };
})();
"""

# api/ping 을 늦춰 ?room= 자동 채움을 응답 전에 관찰
INIT_SLOW_PING = r"""
(function(){
  var of = window.fetch;
  window.fetch = function(u, o){
    if (String(u).indexOf('api/ping') >= 0) return new Promise(function(res){ setTimeout(function(){ res(of(u, o)); }, 800); });
    return of(u, o);
  };
})();
"""


def api_route(state):
    """state: dict(join_codes: set, room: dict, calls: list) → route handler"""
    def handler(route):
        req = route.request
        path = urllib.parse.urlparse(req.url).path.split('/cat-chess/')[-1]
        method = req.method
        try:
            body = json.loads(req.post_data) if req.post_data else {}
        except Exception:
            body = {}
        state['calls'].append((method, path, body))
        if path == 'api/ping':
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'rooms': True}))
        elif path == 'api/room/create':
            room = dict(state['room'])
            room['code'] = state.get('code', '4821')
            room['side'] = room.get('hostSide', 'w')
            route.fulfill(status=200, content_type='application/json',
                          body=json.dumps({'ok': True, 'code': room['code'], 'side': room['side'], 'room': room}))
        elif path == 'api/room/join':
            code = str(body.get('code') or '')
            if code in state.get('open_codes', set()):
                room = dict(state['room'])
                room.update({'code': code, 'status': 'playing', 'side': 'b', 'players': {'w': True, 'b': True}})
                route.fulfill(status=200, content_type='application/json',
                              body=json.dumps({'ok': True, 'side': 'b', 'room': room}))
            else:
                route.fulfill(status=404, content_type='application/json',
                              body=json.dumps({'ok': False, 'error': 'not_found'}))
        elif path.startswith('api/room/'):
            code = path.split('/')[-1]
            room = dict(state['room'])
            room['code'] = code
            if code in state.get('open_codes', set()):
                room.update({'status': 'playing', 'side': state.get('poll_side', 'b'), 'players': {'w': True, 'b': True}})
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'room': room}))
        else:
            route.fulfill(status=404, content_type='application/json', body=json.dumps({'ok': False}))
    return handler


def api_404(route):
    """정적 PWA(깃허브 페이지)처럼 api/* 가 404 — peer 폴백 경로."""
    route.fulfill(status=404, content_type='text/html', body='not found')


def room_state(code='4821'):
    return {'code': code, 'status': 'waiting', 'breeds': {'w': 'dust', 'b': 'calico'}, 'hostSide': 'w',
            'turn': 'w', 'moves': [], 'result': None, 'players': {'w': True, 'b': False}, 'side': 'w',
            'nicks': {'w': '브숏 왕국', 'b': ''}, 'chat': [], 'updated': 0}


def real_errs(errs):
    """테스트가 일부러 목으로 404 를 준 api/* 응답의 'Failed to load resource 404' 는 제외."""
    out = []
    for e in errs:
        txt = e[1] if len(e) > 1 else ''
        url = e[2] if len(e) > 2 else ''
        if 'Failed to load resource' in txt and '404' in txt and '/api/' in url:
            continue
        out.append(e)
    return out


def elbox(pg, sel):
    return pg.eval_on_selector(sel, """e => { const r = e.getBoundingClientRect(); const c = getComputedStyle(e);
        return {x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width), h:Math.round(r.height),
                sw:e.scrollWidth, cw:e.clientWidth, sh:e.scrollHeight, ch:e.clientHeight,
                vis:(c.display !== 'none' && c.visibility !== 'hidden' && r.width > 0), fs:c.fontSize, ws:c.whiteSpace}; }""")


def layout_checks(pg, tag, shot=None):
    c = elbox(pg, '#netCopy'); s = elbox(pg, '#netShare'); x = elbox(pg, '#netCancel')
    fld = elbox(pg, '#netRoom .netfield')
    res = {}
    res['visible'] = c['vis'] and s['vis'] and x['vis']
    res['same_row'] = abs(s['y'] - c['y']) <= 1
    res['copy_left'] = c['x'] + c['w'] <= s['x']
    res['gap'] = s['x'] - (c['x'] + c['w'])
    res['equal_w'] = abs(c['w'] - s['w']) <= 1
    res['cancel_below'] = x['y'] >= c['y'] + c['h'] and abs(x['y'] - (c['y'] + c['h'])) <= 12
    res['cancel_full'] = abs(x['w'] - (s['x'] + s['w'] - c['x'])) <= 2
    res['inside'] = c['x'] >= fld['x'] and (s['x'] + s['w']) <= (fld['x'] + fld['w']) and (x['x'] + x['w']) <= (fld['x'] + fld['w'])
    res['no_clip'] = all(b['sw'] <= b['cw'] + 1 and b['sh'] <= b['ch'] + 1 for b in (c, s, x))
    res['tap_h'] = min(c['h'], s['h'], x['h'])
    res['page_overflow'] = pg.evaluate('() => document.documentElement.scrollWidth - document.documentElement.clientWidth')
    res['nowrap'] = s['ws'] == 'nowrap' and c['ws'] == 'nowrap'
    return res


def goto_home_friend_peer(pg):
    """타이틀 → 홈 → 🌐 온라인 친구 대전 → (PeerJS 스텁) 방 만들기 → setup 의 방 코드 상자."""
    pg.wait_for_function("() => screen === 'title'")
    pg.click('#titlePlay'); pg.wait_for_timeout(300)
    pg.click('#homeNet'); pg.wait_for_timeout(400)
    pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=8000)
    pg.wait_for_function("() => document.getElementById('netStart').hidden === false", timeout=4000)
    pg.click('#netCreate')
    pg.wait_for_function("() => NET.code !== null && NET.code !== undefined", timeout=6000)
    pg.wait_for_timeout(250)


def new_ctx(browser, init_script, width=390, height=844, api_state=None, mini_env=False):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2)
    pg = ctx.new_page()
    if mini_env:
        init_script = 'window.__PICKLE_MINIAPP__ = true;\n' + init_script
    pg.add_init_script(init_script)
    if api_state is not None:
        pg.route('**/cat-chess/api/**', api_route(api_state))
    else:
        pg.route('**/cat-chess/api/**', api_404)
    pg.set_default_timeout(12000)
    errs = []
    pg.on('console', lambda m: errs.append((m.type, m.text, (m.location or {}).get('url', ''))) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e), '')))
    bad = []
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 and '/api/' not in r.url else None)
    return ctx, pg, errs, bad


with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])

    # ══════════════════════════ A. 부팅 · 회귀 기본 ══════════════════════════
    ctx, pg, errs, bad = new_ctx(br, INIT_SHARE)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(500)
    chk('A1 첫 화면 로드 · 콘솔 오류 0', not errs, errs[:2])
    chk('A2 404 없음', not bad, bad[:2])
    chk('A3 첫 화면(타이틀) 유지 · room 파라미터 없음', pg.evaluate("() => screen") == 'title' and pg.evaluate("() => location.search") == '', pg.evaluate("() => location.search"))
    chk('A4 navigator.share 스텁 준비', pg.evaluate("() => typeof navigator.share") == 'function')
    pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
    chk('A5 한국어 전환', pg.evaluate("() => lang") == 'ko')
    ctx.close()

    # ══════════════════════════ B. 방 만들기 → 방 코드 상자 · 버튼 3개 ══════════════════════════
    ctx, pg, errs, bad = new_ctx(br, INIT_SHARE + INIT_PEER)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(400)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(250)
    goto_home_friend_peer(pg)
    st = pg.evaluate("() => ({screen:screen, mode:mode, code:NET.code, transport:NET.transport, status:NET.room && NET.room.status, roomHidden:document.getElementById('netRoom').hidden, roomCode:document.getElementById('netRoomCode').textContent})")
    chk('B1 방 만들기 → setup 방 코드 상자(대기)', st['screen'] == 'setup' and st['mode'] == 'friend' and st['transport'] == 'peer' and st['status'] == 'waiting' and st['roomHidden'] is False and st['roomCode'] == st['code'] and len(st['code']) == 4, st)
    code = st['code']
    txts = pg.evaluate("() => ({copy:document.getElementById('netCopy').textContent.trim(), share:document.getElementById('netShare').textContent.trim(), cancel:document.getElementById('netCancel').textContent.trim()})")
    chk('B2 버튼 3개 문구(한국어)', txts == {'copy': '📋 코드 복사', 'share': '📤 공유', 'cancel': '방 나가기'}, txts)
    order = pg.evaluate("() => [...document.querySelectorAll('#netRoom .netfield .btn')].map(b => b.id)")
    chk('B3 버튼 순서 복사→공유→나가기', order == ['netCopy', 'netShare', 'netCancel'], order)
    pg.evaluate("() => document.getElementById('netRoom').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / '01-room-share-390-kr.png'), full_page=False)
    L = layout_checks(pg, '390')
    chk('B4 390 레이아웃: 복사·공유 한 줄 같은 폭', L['visible'] and L['same_row'] and L['copy_left'] and L['equal_w'] and 4 <= L['gap'] <= 10 and L['inside'], L)
    chk('B5 390 레이아웃: 방 나가기 아래 전체 폭', L['cancel_below'] and L['cancel_full'], L)
    chk('B6 390 글자 잘림 0 · 가로 넘침 0', L['no_clip'] and L['page_overflow'] <= 0 and L['nowrap'], L)
    chk('B7 390 버튼 높이(기존 .btn 과 같은 39px)', L['tap_h'] >= 38, L['tap_h'])
    pg.set_viewport_size({'width': 360, 'height': 800}); pg.wait_for_timeout(200)
    pg.evaluate("() => document.getElementById('netRoom').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / '02-room-share-360-kr.png'), full_page=False)
    L360 = layout_checks(pg, '360')
    chk('B8 360 레이아웃: 한 줄 같은 폭 · 잘림 0 · 넘침 0', L360['visible'] and L360['same_row'] and L360['equal_w'] and L360['copy_left'] and 4 <= L360['gap'] <= 10 and L360['inside'] and L360['no_clip'] and L360['page_overflow'] <= 0, L360)
    chk('B9 360 레이아웃: 방 나가기 아래 전체 폭', L360['cancel_below'] and L360['cancel_full'], L360)
    # 영어 전환 (360)
    pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(350)
    txts_en = pg.evaluate("() => ({copy:document.getElementById('netCopy').textContent.trim(), share:document.getElementById('netShare').textContent.trim(), cancel:document.getElementById('netCancel').textContent.trim()})")
    chk('B10 360 EN 버튼 문구', txts_en == {'copy': '📋 Copy code', 'share': '📤 Share', 'cancel': 'Leave room'}, txts_en)
    pg.evaluate("() => document.getElementById('netRoom').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / '03-room-share-360-en.png'), full_page=False)
    L360en = layout_checks(pg, '360-en')
    chk('B11 360 EN 레이아웃 유지(잘림 0·넘침 0)', L360en['same_row'] and L360en['equal_w'] and L360en['no_clip'] and L360en['page_overflow'] <= 0 and L360en['cancel_below'] and L360en['cancel_full'], L360en)
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(200)
    L390en = layout_checks(pg, '390-en')
    chk('B12 390 EN 레이아웃', L390en['same_row'] and L390en['equal_w'] and L390en['no_clip'] and L390en['page_overflow'] <= 0, L390en)

    # ══════════════════════════ C. 📤 공유 동작 ══════════════════════════
    # C1 성공 (EN 상태)
    pg.evaluate("() => { window.__shareBehavior = 'resolve'; }")
    pg.click('#netShare'); pg.wait_for_timeout(300)
    calls = pg.evaluate("() => window.__shareCalls")
    want_url = PAGE_BASE + '?room=' + code
    c1 = calls[-1] if calls else {}
    chk('C1 navigator.share 호출 1회', len(calls) == 1, len(calls))
    chk('C2 share.title (EN)', c1.get('title') == 'Cat Chess — Friend Battle', c1.get('title'))
    chk('C3 share.url = 현재 페이지 기준 ?room=코드', c1.get('url') == want_url, c1.get('url'))
    chk('C4 share.text 에 방 코드 + 링크 포함 (EN)', ('Room code: ' + code) in c1.get('text', '') and want_url in c1.get('text', '') and 'Cat Chess' in c1.get('text', ''), c1.get('text', '')[:200])
    msg = pg.evaluate("() => ({msg:document.getElementById('netMsg').textContent, hidden:document.getElementById('netMsg').hidden, room:document.getElementById('netRoomMsg').textContent})")
    chk('C5 공유 성공 안내(EN)', (not msg['hidden']) and msg['msg'] == 'Invite shared! Send it to your friend.', msg)
    chk('C6 공유 성공 시 #netRoomMsg(대기 안내)는 그대로', msg['room'].startswith('Share this code with your friend'), msg['room'])
    pg.screenshot(path=str(SHOTS / '04-share-success-390-en.png'), full_page=False)

    # C7 한국어로 바꿔 다시 공유 → 한국어 문구
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(350)
    pg.evaluate("() => { window.__shareCalls = []; }")
    pg.click('#netShare'); pg.wait_for_timeout(300)
    calls = pg.evaluate("() => window.__shareCalls")
    want_ko = 'http://127.0.0.1:10121/cat-chess/index.html?room=' + code
    c2 = calls[-1] if calls else {}
    chk('C7 KR 공유 title', c2.get('title') == '고양이 체스 — 친구 대전', c2.get('title'))
    chk('C8 KR 공유 text: 방 코드 + 링크', ('방 코드: ' + code) in c2.get('text', '') and want_ko in c2.get('text', '') and '고양이 체스' in c2.get('text', ''), c2.get('text', '').replace('\n', ' / '))
    chk('C9 KR 공유 url', c2.get('url') == want_ko, c2.get('url'))
    m_ko = pg.evaluate("() => document.getElementById('netMsg').textContent")
    chk('C10 KR 공유 성공 안내', m_ko == '초대 문구를 공유했어요! 친구에게 보내 보세요.', m_ko)
    pg.screenshot(path=str(SHOTS / '05-share-success-390-kr.png'), full_page=False)

    # C11 취소(AbortError) → 아무 것도 안 함 (복사 0 · 안내 변화 0)
    before = pg.evaluate("() => ({m:document.getElementById('netMsg').textContent, r:document.getElementById('netRoomMsg').textContent, clip:window.__clipCalls.length})")
    pg.evaluate("() => { window.__shareBehavior = 'abort'; window.__shareCalls = []; }")
    pg.click('#netShare'); pg.wait_for_timeout(350)
    after = pg.evaluate("() => ({m:document.getElementById('netMsg').textContent, r:document.getElementById('netRoomMsg').textContent, clip:window.__clipCalls.length, calls:window.__shareCalls.length, err:document.getElementById('netMsg').className})")
    chk('C11 AbortError: share 는 불렸지만 오류 처리·복사 없음', after['calls'] == 1 and after['clip'] == 0 and after['m'] == before['m'] and after['r'] == before['r'] and 'err' not in after['err'], after)

    # C12 NotAllowedError(취소 외 실패) → 클립보드 복사 + #netRoomMsg 안내
    pg.evaluate("() => { window.__shareBehavior = 'notallowed'; window.__clipCalls = []; }")
    pg.click('#netShare'); pg.wait_for_timeout(400)
    fb = pg.evaluate("() => ({clip:window.__clipCalls, r:document.getElementById('netRoomMsg').textContent, m:document.getElementById('netMsg').textContent, mh:document.getElementById('netMsg').hidden})")
    chk('C12 실패 → 초대 문구를 클립보드로 복사', len(fb['clip']) == 1 and fb['clip'][0] == c2.get('text'), [len(fb['clip']), (fb['clip'][0] if fb['clip'] else '')[:80]])
    chk('C13 실패 → #netRoomMsg 안내 문구', fb['r'] == '공유 기능을 쓸 수 없어 초대 문구를 복사했어요! 친구에게 붙여넣어 보내 주세요.', fb['r'])
    chk('C14 실패 안내 중 이전 #netMsg 는 닫힘', fb['mh'] is True, fb)
    pg.screenshot(path=str(SHOTS / '06-share-fallback-390-kr.png'), full_page=False)

    # C15 동기 throw(TypeError) → fallback
    pg.evaluate("() => { window.__shareBehavior = 'throw'; window.__clipCalls = []; window.__shareCalls = []; }")
    pg.evaluate("() => { try{ netShareFallback = netShareFallback; }catch(e){} }")
    pg.click('#netShare'); pg.wait_for_timeout(400)
    fb2 = pg.evaluate("() => ({clip:window.__clipCalls.length, r:document.getElementById('netRoomMsg').textContent, calls:window.__shareCalls.length})")
    chk('C15 동기 throw 도 fallback(복사 + 안내)', fb2['calls'] == 1 and fb2['clip'] == 1 and fb2['r'].startswith('공유 기능을 쓸 수 없어'), fb2)

    chk('C16 C 구간 콘솔 오류 0(의도한 api 404 제외)', not real_errs(errs), real_errs(errs)[:3])
    chk('C17 C 구간 404 없음', not bad, bad[:3])
    ctx.close()

    # ══════════════════════════ D. 미지원 환경(navigator.share 없음) ══════════════════════════
    ctx, pg, errs, bad = new_ctx(br, INIT_NOSHARE + INIT_PEER)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(400)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(250)
    chk('D1 navigator.share 없는 환경', pg.evaluate("() => typeof navigator.share") == 'undefined', pg.evaluate("() => typeof navigator.share"))
    goto_home_friend_peer(pg)
    code = pg.evaluate("() => NET.code")
    pg.evaluate("() => { window.__clipCalls = []; }")
    pg.click('#netShare'); pg.wait_for_timeout(400)
    fb = pg.evaluate("() => ({clip:window.__clipCalls, r:document.getElementById('netRoomMsg').textContent, mh:document.getElementById('netMsg').hidden})")
    want_ko = PAGE_BASE + '?room=' + code
    chk('D2 미지원 → 클립보드에 초대 문구 복사', len(fb['clip']) == 1 and ('방 코드: ' + code) in fb['clip'][0] and want_ko in fb['clip'][0], [len(fb['clip']), (fb['clip'][0] if fb['clip'] else '').replace('\n', ' / ')[:160]])
    chk('D3 미지원 → #netRoomMsg 안내', fb['r'] == '공유 기능을 쓸 수 없어 초대 문구를 복사했어요! 친구에게 붙여넣어 보내 주세요.', fb['r'])
    chk('D4 미지원 안내 중 #netMsg 닫힘', fb['mh'] is True)
    pg.evaluate("() => document.getElementById('netRoom').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / '07-noshare-fallback-390-kr.png'), full_page=False)

    # D5 EN 전환 후 미지원 → 영어 문구 + 영어 안내
    pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(350)
    pg.evaluate("() => { window.__clipCalls = []; }")
    pg.click('#netShare'); pg.wait_for_timeout(400)
    fb_en = pg.evaluate("() => ({clip:window.__clipCalls, r:document.getElementById('netRoomMsg').textContent})")
    chk('D5 미지원 EN: 영어 초대 문구 복사', len(fb_en['clip']) == 1 and ('Room code: ' + code) in fb_en['clip'][0] and ('?room=' + code) in fb_en['clip'][0], (fb_en['clip'][0] if fb_en['clip'] else '')[:120])
    chk('D6 미지원 EN → 영어 안내', fb_en['r'] == 'Sharing isn’t available here, so I copied the invite. Paste it to your friend!', fb_en['r'])

    # D7 클립보드도 막히고 execCommand 도 실패 → #netRoomMsg 에 코드·링크를 직접 보여 준다
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(300)
    pg.evaluate("() => { window.__clipBehavior = 'reject'; document.execCommand = function(){ return false; }; }")
    pg.click('#netShare'); pg.wait_for_timeout(400)
    fb_fail = pg.evaluate("() => document.getElementById('netRoomMsg').textContent")
    chk('D7 복사까지 막히면 코드·링크를 #netRoomMsg 에 표시', ('공유 기능을 쓸 수 없어요' in fb_fail) and ('방 코드: ' + code) in fb_fail and ('?room=' + code) in fb_fail, fb_fail.replace('\n', ' / ')[:200])
    pg.screenshot(path=str(SHOTS / '08-share-copyfail-390-kr.png'), full_page=False)
    chk('D8 D 구간 콘솔 오류 0(의도한 api 404 제외)', not real_errs(errs), real_errs(errs)[:3])
    ctx.close()

    # ══════════════════════════ E. ?room=XXXX 초대 링크 (api 목 · 피클 미니앱 백엔드 흐름) ══════════════════════════
    # E1 정상 초대: 자동 채움 → 자동 참가 → 대국 화면, 주소에서 room 제거
    state = {'room': room_state('4821'), 'open_codes': {'4821'}, 'calls': []}
    ctx, pg, errs, bad = new_ctx(br, INIT_SHARE + INIT_SLOW_PING, api_state=state, mini_env=True)
    pg.goto(BASE + '?room=4821', wait_until='domcontentloaded')
    pg.wait_for_timeout(350)
    mid = pg.evaluate("() => ({screen:screen, mode:mode, val:(document.getElementById('netCode')||{}).value, busy:NET.busy, code:NET.code})")
    chk('E1 ?room=4821: 응답 전에도 참가 칸에 코드 자동 채움 · 친구 대전 화면', mid['val'] == '4821' and mid['screen'] == 'setup' and mid['mode'] == 'friend', mid)
    pg.wait_for_function("() => screen === 'game' && NET.code === '4821'", timeout=8000)
    pg.wait_for_timeout(400)
    g = pg.evaluate("() => ({screen:screen, mode:mode, code:NET.code, seat:NET.seat, isHost:NET.isHost, transport:NET.transport, status:NET.room && NET.room.status, search:location.search, msg:document.getElementById('netMsg').textContent})")
    joins = [c for c in state['calls'] if c[1] == 'api/room/join']
    chk('E2 ?room=4821: 자동으로 api/room/join 호출', len(joins) == 1 and joins[0][2].get('code') == '4821', joins)
    chk('E3 ?room=4821: 바로 대국 화면 입장(후공)', g['screen'] == 'game' and g['mode'] == 'friend' and g['code'] == '4821' and g['seat'] == 'b' and g['isHost'] is False and g['transport'] == 'api' and g['status'] == 'playing', g)
    chk('E4 입장 후 주소에서 room 제거(새로고침 재참가 방지)', g['search'] == '', g['search'])
    pg.screenshot(path=str(SHOTS / '09-invite-deeplink-joined.png'), full_page=False)
    chk('E5 E1 콘솔 오류 0', not real_errs(errs), real_errs(errs)[:3])
    ctx.close()

    # E6 없는 방 코드: 채워진 코드 유지 + 안내 + setup 화면 유지
    state2 = {'room': room_state('9999'), 'open_codes': set(), 'calls': []}
    ctx, pg, errs, bad = new_ctx(br, INIT_SHARE, api_state=state2, mini_env=True)
    pg.goto(BASE + '?room=9999', wait_until='load')
    pg.wait_for_function("() => NET.checked === true", timeout=6000)
    pg.wait_for_timeout(700)
    s2 = pg.evaluate("() => ({screen:screen, mode:mode, val:document.getElementById('netCode').value, msg:document.getElementById('netMsg').textContent, mh:document.getElementById('netMsg').hidden, search:location.search, friend:!document.getElementById('friendSec').hidden, code:NET.code})")
    joins2 = [c for c in state2['calls'] if c[1] == 'api/room/join']
    chk('E6 ?room=9999(없는 방): join 호출 후 오류 안내', len(joins2) == 1 and joins2[0][2].get('code') == '9999' and ('그 코드의 방이 없어요' in s2['msg'] or 'No room with that code' in s2['msg']) and s2['mh'] is False, s2)
    chk('E7 ?room=9999: 코드 자동 채움 유지 · 친구 대전 화면 유지', s2['screen'] == 'setup' and s2['mode'] == 'friend' and s2['val'] == '9999' and s2['friend'] is True and s2['code'] is None, s2)
    chk('E8 ?room=9999: 주소의 room 유지(입장 못 했으므로)', s2['search'] == '?room=9999', s2['search'])
    pg.evaluate("() => document.getElementById('friendSec').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / '10-invite-notfound.png'), full_page=False)
    chk('E9 E6 콘솔 오류 0(의도한 join 404 제외)', not real_errs(errs), real_errs(errs)[:3])
    ctx.close()

    # E10 잘못된 room 파라미터는 무시 → 첫 화면
    state3 = {'room': room_state(), 'open_codes': set(), 'calls': []}
    ctx, pg, errs, bad = new_ctx(br, INIT_SHARE, api_state=state3, mini_env=True)
    pg.goto(BASE + '?room=ab12', wait_until='load'); pg.wait_for_timeout(500)
    chk('E10 ?room=ab12(잘못된 값) 무시 → 타이틀 유지', pg.evaluate("() => screen") == 'title' and len(state3['calls']) == 0, (pg.evaluate("() => screen"), state3['calls']))
    pg.goto(BASE + '?room=12345', wait_until='load'); pg.wait_for_timeout(500)
    chk('E11 ?room=12345(5자리) 무시 → 타이틀 유지', pg.evaluate("() => screen") == 'title' and len(state3['calls']) == 0, (pg.evaluate("() => screen"), state3['calls']))
    ctx.close()

    # E12 PeerJS(PWA) 초대 링크: ?room=4821 → 호스트 ID catchess-v1-4821 로 연결 → welcome → 대국 화면
    ctx, pg, errs, bad = new_ctx(br, INIT_SHARE + INIT_PEER)
    pg.goto(BASE + '?room=4821', wait_until='domcontentloaded')
    pg.wait_for_function("() => window.__peerConnectTo === 'catchess-v1-4821'", timeout=8000)
    pg.wait_for_timeout(250)
    pre = pg.evaluate("() => ({screen:screen, mode:mode, code:NET.code, host:NET.isHost, connOpen: !!(window.__lastConn && window.__lastConn.open), val:document.getElementById('netCode').value, inv:NET_INVITE})")
    chk('E12 PWA ?room=4821: PeerJS 방 ID catchess-v1-4821 로 연결 시도', pre['mode'] == 'friend' and pre['connOpen'] is True and pre['val'] == '4821', pre)
    pg.evaluate("() => window.__sendWelcome('4821', 'w', {w:'dust', b:'calico'})")
    pg.wait_for_function("() => screen === 'game' && NET.code === '4821'", timeout=6000)
    pg.wait_for_timeout(300)
    g2 = pg.evaluate("() => ({screen:screen, seat:NET.seat, host:NET.isHost, transport:NET.transport, search:location.search, sent:(window.__peerSent||[]).map(m=>m.t)})")
    chk('E13 PWA 초대: welcome 수신 → 대국 화면(후공 b) · room 주소 정리', g2['screen'] == 'game' and g2['seat'] == 'b' and g2['host'] is False and g2['transport'] == 'peer' and g2['search'] == '', g2)
    chk('E14 PWA 초대: hello 응답 전송', 'hello' in g2['sent'], g2['sent'])
    pg.screenshot(path=str(SHOTS / '11-invite-peer-joined.png'), full_page=False)
    chk('E15 E12 콘솔 오류 0(의도한 api 404 제외)', not real_errs(errs), real_errs(errs)[:3])
    ctx.close()

    # E16 평소(room 파라미터 없음) 방 만들기는 기존 그대로: setup → #netShare 로 공유 가능
    #     (B/C 에서 확인) + ?room 없이 직접 코드 입력 참가가 기존 그대로인지 회귀
    state4 = {'room': room_state('4821'), 'open_codes': {'4821'}, 'calls': []}
    ctx, pg, errs, bad = new_ctx(br, INIT_SHARE, api_state=state4, mini_env=True)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(400)
    pg.click('#titlePlay'); pg.wait_for_timeout(250)
    pg.click('#homeNet'); pg.wait_for_timeout(300)
    pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=6000)
    pg.wait_for_timeout(200)
    pg.fill('#netCode', '4821'); pg.click('#netJoin')
    pg.wait_for_function("() => screen === 'game' && NET.code === '4821'", timeout=6000)
    chk('E16 room 파라미터 없이 기존 코드 입력 참가 회귀 통과', pg.evaluate("() => NET.seat") == 'b' and pg.evaluate("() => location.search") == '', pg.evaluate("() => location.search"))
    chk('E17 E16 콘솔 오류 0', not real_errs(errs), real_errs(errs)[:3])
    ctx.close()

    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
json.dump(RES, open(QA / 'results-regress-v40.json', 'w'), ensure_ascii=False, indent=1)
