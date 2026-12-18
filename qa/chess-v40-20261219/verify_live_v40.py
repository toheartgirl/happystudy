#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v40 라이브 확인 — github.io 배포본 해시 일치 + 실제 버튼/공유/초대 링크.

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/chess-v40-20261219/verify_live_v40.py
"""
import json, time, urllib.request, hashlib, pathlib

BASE = 'https://toheartgirl.github.io/happystudy/cat-chess/'
LOCAL = pathlib.Path('/workspace/work/happystudy/cat-chess')
SHOTS = pathlib.Path('/workspace/work/cat-chess-v40/shots')
QA = pathlib.Path('/workspace/work/happystudy/qa/chess-v40-20261219')
RES = []


def chk(n, c, e=''):
    RES.append({'name': n, 'ok': bool(c), 'extra': str(e)[:300]})
    print(('PASS ' if c else 'FAIL ') + n + ('   ' + str(e)[:200] if e != '' else ''))


def getb(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'Pragma': 'no-cache', 'Accept-Encoding': 'identity'})
    return urllib.request.urlopen(req, timeout=30).read()


# 배포 반영 대기 (최대 5분)
html_b = b''
for i in range(30):
    try:
        html_b = getb(BASE + 'index.html?cb=%d' % int(time.time()))
        if b'netShare' in html_b and b'NET_INVITE' in html_b:
            break
    except Exception as e:
        print('wait', e)
    time.sleep(10)
html = html_b.decode('utf-8', 'replace')
chk('L1 라이브 index.html v40(공유 버튼·초대 링크)', 'id="netShare"' in html and 'NET_INVITE' in html and 'function netShareRoom' in html)
chk('L2 라이브 공개본 🧪 0', '🧪' not in html, html.count('🧪'))
chk('L3 라이브 v39 스승님 분석 보존', '킹냥이 스승님' in html and 'catchess_coach_v1' in html)
sw_b = getb(BASE + 'sw.js?cb=%d' % int(time.time()))
chk('L4 라이브 서비스워커 cat-chess-v40', b"cat-chess-v40" in sw_b, sw_b.decode('utf-8', 'replace').split('\n')[3])

loc_html = (LOCAL / 'index.html').read_bytes()
loc_sw = (LOCAL / 'sw.js').read_bytes()
h_live = hashlib.sha256(html_b).hexdigest(); h_loc = hashlib.sha256(loc_html).hexdigest()
chk('L5 라이브 index.html SHA-256 = 로컬', h_live == h_loc, h_live[:16] + ' / ' + h_loc[:16])
h_sw_l = hashlib.sha256(sw_b).hexdigest(); h_sw_o = hashlib.sha256(loc_sw).hexdigest()
chk('L6 라이브 sw.js SHA-256 = 로컬', h_sw_l == h_sw_o, h_sw_l[:16] + ' / ' + h_sw_o[:16])

from playwright.sync_api import sync_playwright

INIT = r"""
try{ navigator.serviceWorker.register = function(){ return Promise.reject(new Error('off')); }; }catch(e){}
window.__shareCalls = [];
try{
  Object.defineProperty(navigator, 'share', { configurable:true, writable:true, value:function(data){
    window.__shareCalls.push(JSON.parse(JSON.stringify(data))); return Promise.resolve();
  }});
}catch(e){}
(function(){
  function StubPeer(id){ this.id=id; this._h={}; var self=this;
    this.on=function(ev,cb){ (this._h[ev]=this._h[ev]||[]).push(cb); return this; };
    this.emit=function(ev,a){ var l=this._h[ev]||[]; for(var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){} } };
    this.destroy=function(){};
    this.connect=function(pid){ window.__peerConnectTo=pid;
      var conn={open:false,_h:{},on:function(ev,cb){(this._h[ev]=this._h[ev]||[]).push(cb);return this;},
        send:function(m){(window.__peerSent=window.__peerSent||[]).push(m);}, close:function(){this.open=false;}};
      window.__lastConn=conn;
      setTimeout(function(){ conn.open=true; (conn._h.open||[]).forEach(function(cb){try{cb();}catch(e){}}); }, 30);
      return conn; };
    setTimeout(function(){ self.emit('open', self.id || 'guest'); }, 30);
  }
  window.Peer = StubPeer;
  window.__sendWelcome=function(code){ var c=window.__lastConn; (c._h.data||[]).forEach(function(cb){ try{ cb({t:'welcome', code:code, breeds:{w:'dust',b:'calico'}, hostSide:'w'}); }catch(e){} }); };
})();
"""

with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs = []
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    pg.on('console', lambda m: errs.append((m.type, m.text)) if m.type == 'error' else None)
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='load'); pg.wait_for_timeout(1500)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(400)
    pg.click('#titlePlay'); pg.wait_for_timeout(500)
    pg.click('#homeNet'); pg.wait_for_timeout(600)
    pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=15000)
    pg.wait_for_function("() => document.getElementById('netStart').hidden === false", timeout=5000)
    pg.click('#netCreate')
    pg.wait_for_function("() => NET.code !== null && NET.code !== undefined", timeout=8000)
    pg.wait_for_timeout(300)
    st = pg.evaluate("() => ({screen:screen, mode:mode, code:NET.code, transport:NET.transport, status:NET.room&&NET.room.status, share:document.getElementById('netShare').textContent.trim(), hidden:document.getElementById('netRoom').hidden})")
    chk('L7 라이브 방 만들기 → 방 코드 상자 + 📤 공유 버튼', st['screen'] == 'setup' and st['mode'] == 'friend' and st['transport'] == 'peer' and st['status'] == 'waiting' and st['share'] == '📤 공유' and st['hidden'] is False and len(st['code']) == 4, st)
    code = st['code']
    pg.evaluate("() => document.getElementById('netRoom').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
    pg.screenshot(path=str(SHOTS / 'live-01-room-share.png'), full_page=False)
    pg.click('#netShare'); pg.wait_for_timeout(400)
    calls = pg.evaluate("() => window.__shareCalls")
    c = calls[-1] if calls else {}
    want = 'https://toheartgirl.github.io/happystudy/cat-chess/?room=' + code
    chk('L8 라이브 📤 공유 → navigator.share(title,text,url)', len(calls) == 1 and c.get('title') == '고양이 체스 — 친구 대전' and c.get('url') == want and ('방 코드: ' + code) in c.get('text', '') and want in c.get('text', ''), c)
    chk('L9 라이브 공유 성공 안내', pg.inner_text('#netMsg') == '초대 문구를 공유했어요! 친구에게 보내 보세요.', pg.inner_text('#netMsg'))
    pg.screenshot(path=str(SHOTS / 'live-02-share-success.png'), full_page=False)
    real = [e for e in errs if not ('Failed to load resource' in e[1] and '404' in e[1])]
    chk('L10 라이브 로비 콘솔 오류 0 (api/ping 404 제외)', not real, real[:3])
    ctx.close()

    # 라이브 초대 링크 ?room=4821 (PeerJS 스텁 → catchess-v1-4821 연결 → welcome → 대국)
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs2 = []
    pg.on('pageerror', lambda e: errs2.append(('pageerror', str(e))))
    pg.on('console', lambda m: errs2.append((m.type, m.text)) if m.type == 'error' else None)
    pg.goto(BASE + '?room=4821', wait_until='domcontentloaded')
    pg.wait_for_function("() => window.__peerConnectTo === 'catchess-v1-4821'", timeout=15000)
    pre = pg.evaluate("() => ({mode:mode, val:document.getElementById('netCode').value, screen:screen})")
    chk('L11 라이브 ?room=4821: 참가 칸 자동 채움 + catchess-v1-4821 연결', pre['val'] == '4821' and pre['mode'] == 'friend', pre)
    pg.evaluate("() => window.__sendWelcome('4821')")
    pg.wait_for_function("() => screen === 'game' && NET.code === '4821'", timeout=8000)
    pg.wait_for_timeout(300)
    g = pg.evaluate("() => ({screen:screen, seat:NET.seat, search:location.search, mode:mode})")
    chk('L12 라이브 ?room=4821: welcome → 대국 화면(후공 b) · 주소 room 제거', g['screen'] == 'game' and g['seat'] == 'b' and g['search'] == '', g)
    pg.screenshot(path=str(SHOTS / 'live-03-invite-joined.png'), full_page=False)
    real2 = [e for e in errs2 if not ('Failed to load resource' in e[1] and '404' in e[1])]
    chk('L13 라이브 초대 링크 콘솔 오류 0 (api/ping 404 제외)', not real2, real2[:3])
    ctx.close()
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
json.dump(RES, open(QA / 'results-live-v40.json', 'w'), ensure_ascii=False, indent=1)
