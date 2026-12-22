#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v50 라이브 확인 — github.io 배포본 해시 일치 + v50(🏆 명국 따라 두기 5선·📋 기보(PGN) 복사) + v48~v39 기능 보존.

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/chess-v50-20261222/verify_live_v50.py
"""
import json, time, urllib.request, hashlib, pathlib

BASE = 'https://toheartgirl.github.io/happystudy/cat-chess/'
LOCAL = pathlib.Path('/workspace/work/happystudy/cat-chess')
SHOTS = pathlib.Path('/workspace/work/cat-chess-v50/shots')
QA = pathlib.Path('/workspace/work/happystudy/qa/chess-v50-20261222')
RES = []


def chk(n, c, e=''):
    RES.append({'name': n, 'ok': bool(c), 'extra': str(e)[:400]})
    print(('PASS ' if c else 'FAIL ') + n + ('   ' + str(e)[:220] if e != '' else ''))


def getb(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'Pragma': 'no-cache', 'Accept-Encoding': 'identity'})
    return urllib.request.urlopen(req, timeout=30).read()


# 배포 반영 대기 (최대 6분)
html_b = b''
for i in range(36):
    try:
        html_b = getb(BASE + 'index.html?cb=%d' % int(time.time()))
        if b'function netNewGid' in html_b and b'function netReceiveFinish' in html_b and b'STUDY_SCEN' in html_b and b'masters' in html_b and b'acadMaster' in html_b and b'endCopyPgn' in html_b and b"ver: 'v50'" in html_b:
            break
    except Exception as e:
        print('wait', e)
    time.sleep(10)
html = html_b.decode('utf-8', 'replace')
chk('L1 라이브 index.html v47 + v46(L45-01) + v45 + v44(R43-01~04) 보존',
    all(k in html for k in ['function netReceiveFinish', 'function netBuildFinish', 'function netRebuildFromList', 'function netFinalSnap', 'netAskServerTimeout', 'netSyncServerClock', 'fz: true', 'function netSnapApply', 'function netSnapAfterMove', 'flipPref', 'room.clk', 'R41-02',
                              'function netNewGid', 'NET.gid', "gid: NET.gid || ''", 'by: mover', 'NET.gen', 'if (over){ renderClocks(); return; }', '시간 초과로 끝났어요', '복기 중이에요 · 기물은 움직이지 않아요', 'netReceiveFinish(msg)', 'msg.gid !== NET.gid',
                              # v45
                              '공부대전', '냥코치 무한 훈수 모드', 'Study Match', 'Cat Coach Unlimited Hints', 'STUDY_START_FEN', 'studyEval', 'studyAfterAI', 'studyHint', 'acadStudy', 'P540', 'P213', 'P540',
                              # v46 (L45-01)
                              'L45-01', 'main.acad.is-play .acadplay{display:contents}', 'main.acad.is-play .acadboxwrap{grid-column:1; grid-row:1 / span 5', 'availW2', 'availH2',
                              # v47
                              'id="emoteTip"', 'seatTipSync', 'grid-template-columns:repeat(2,minmax(0,1fr))', 'bubble them up',
                              # v48
                              'STUDY_SCEN', 'sFork', 'sLineTactics', 'sCheckKind', 'sOpeningCheck', 'sRookHint', 'sPromoHint', 'sOpeningHint', 'acadscnbtn', 'hintStage', 'onBoardKey', 'onAcadBoardKey',
                              # v50 (🏆 명국 따라 두기 + 📋 기보 복사)
                              'acadMaster', 'masterOnCell', 'masterApplyScripted', 'masterPromoPick', 'acadmpbtn', 'c8=R!!', 'Qb8+!!', 'endCopyPgn', 'sanFromState', 'gamePgnText', '__ccPgn', "ver: 'v50'"]))
chk('L1b 라이브 v41 R39-01 해설 보존(옛 오류 문구 0 · v45 Bf8 은 정상 블록 메이트 해설)', 'Raxb8#' in html and 'Qxb8#' in html and html.count('Bf8') == html.count('Bf8·Bb8') + html.count('with Bf8 and Bb8') + html.count('Bf8 →'), html.count('Bf8'))
chk('L2 라이브 공개본 🧪 0', '🧪' not in html, html.count('🧪'))
chk('L3 라이브 v39·v40·v41 기능 보존(스승님·공유·초대·가로)',
    '킹냥이 스승님' in html and 'catchess_coach_v1' in html and 'id="netShare"' in html and 'NET_INVITE' in html and 'function netHasApiBackend' in html)
sw_b = getb(BASE + 'sw.js?cb=%d' % int(time.time()))
chk('L4 라이브 서비스워커 cat-chess-v50', b"cat-chess-v50" in sw_b and b"cat-chess-v48" not in sw_b and b"cat-chess-v46" not in sw_b and b"cat-chess-v43" not in sw_b and b"cat-chess-v45" not in sw_b and b'ESSENTIAL' in sw_b and b'healCache' in sw_b, sw_b.decode('utf-8', 'replace').split('\n')[3] if len(sw_b.decode('utf-8','replace').split('\n'))>3 else '')

loc_html = (LOCAL / 'index.html').read_bytes()
loc_sw = (LOCAL / 'sw.js').read_bytes()
h_live = hashlib.sha256(html_b).hexdigest(); h_loc = hashlib.sha256(loc_html).hexdigest()
chk('L5 라이브 index.html SHA-256 = 로컬', h_live == h_loc, h_live[:16] + ' / ' + h_loc[:16])
h_sw_l = hashlib.sha256(sw_b).hexdigest(); h_sw_o = hashlib.sha256(loc_sw).hexdigest()
chk('L6 라이브 sw.js SHA-256 = 로컬', h_sw_l == h_sw_o, h_sw_l[:16] + ' / ' + h_sw_o[:16])
RES.append({'name': 'HASH index.html', 'ok': h_live == h_loc, 'extra': '%s bytes sha256=%s' % (len(html_b), h_live)})
RES.append({'name': 'HASH sw.js', 'ok': h_sw_l == h_sw_o, 'extra': '%s bytes sha256=%s' % (len(sw_b), h_sw_l)})

from playwright.sync_api import sync_playwright

INIT = r"""
try{ navigator.serviceWorker.register = function(){ return Promise.reject(new Error('off')); }; }catch(e){}
window.__shareCalls = [];
window.__copied = [];
try{ Object.defineProperty(navigator, 'clipboard', { configurable:true, value:{ writeText:function(t){ window.__copied.push(String(t)); return Promise.resolve(); } } }); }catch(e){}
try{
  Object.defineProperty(navigator, 'share', { configurable:true, writable:true, value:function(data){
    window.__shareCalls.push(JSON.parse(JSON.stringify(data))); return Promise.resolve();
  }});
}catch(e){}
(function(){
  window.__peerSent = [];
  function mkConn(){
    return { open:false, _h:{},
      on:function(ev,cb){ (this._h[ev]=this._h[ev]||[]).push(cb); return this; },
      emit:function(ev,a){ var l=this._h[ev]||[]; for(var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){} } },
      send:function(m){ window.__peerSent.push(JSON.parse(JSON.stringify(m))); },
      close:function(){ this.open=false; } };
  }
  function StubPeer(id){ this.id=id; this._h={}; var self=this;
    this.on=function(ev,cb){ (this._h[ev]=this._h[ev]||[]).push(cb); return this; };
    this.emit=function(ev,a){ var l=this._h[ev]||[]; for(var i=0;i<l.length;i++){ try{ l[i](a); }catch(e){} } };
    this.destroy=function(){};
    this.connect=function(pid){ window.__peerConnectTo=pid;
      var conn = mkConn(); window.__lastConn = conn;
      setTimeout(function(){ conn.open=true; conn.emit('open'); }, 30);
      return conn; };
    setTimeout(function(){ self.emit('open', self.id || 'guest'); }, 30);
  }
  window.Peer = StubPeer;
  window.__sendWelcome=function(code, timer, t0){ var c=window.__lastConn; var m={t:'welcome', code:code, gid:'live-gid-1', breeds:{w:'dust',b:'calico'}, hostSide:'w'};
    if (timer) { m.timer=timer; m.t0=t0||Date.now(); }
    (c._h.data||[]).forEach(function(cb){ try{ cb(m); }catch(e){} }); };
})();
"""

with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs = []; reqs = []; bads = []
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.on('request', lambda r: reqs.append(r.url))
    pg.on('response', lambda r: bads.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(400)
    pg.click('#titlePlay'); pg.wait_for_timeout(500)
    pg.click('#homeNet'); pg.wait_for_timeout(600)
    pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=15000)
    pg.wait_for_function("() => document.getElementById('netStart').hidden === false", timeout=5000)
    api_reqs = [u for u in reqs if '/api/' in u]
    chk('L6b 라이브 정적 배포: api/ping 요청 0건 · apiSkipped', len(api_reqs) == 0 and pg.evaluate("() => NET.apiSkipped === true && NET.transport === 'peer'"), api_reqs[:3])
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
    real = [e for e in errs if 'favicon' not in e[1] and 'AudioContext' not in e[1]]
    chk('L10 라이브 로비 콘솔·404 오류 0 (api/ping 404 없음)', not real and not bads, (real[:2], bads[:2]))
    pg.screenshot(path=str(SHOTS / 'live-02-share-success.png'), full_page=False)
    ctx.close()

    # 라이브 초대 링크 ?room=4821 + welcome 에 timer·t0 → 손님 시계도 같게 + 스냅샷 착수 수신
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs2 = []; reqs2 = []
    pg.on('pageerror', lambda e: errs2.append(('pageerror', str(e))))
    pg.on('console', lambda m: errs2.append((m.type, m.text)) if m.type == 'error' else None)
    pg.on('request', lambda r: reqs2.append(r.url))
    pg.goto(BASE + '?room=4821', wait_until='domcontentloaded')
    pg.wait_for_function("() => window.__peerConnectTo === 'catchess-v1-4821'", timeout=15000)
    pre = pg.evaluate("() => ({mode:mode, val:document.getElementById('netCode').value, screen:screen})")
    chk('L11 라이브 ?room=4821: 참가 칸 자동 채움 + catchess-v1-4821 연결', pre['val'] == '4821' and pre['mode'] == 'friend', pre)
    pg.evaluate("() => window.__sendWelcome('4821', '3', Date.now())")
    pg.wait_for_function("() => screen === 'game' && NET.code === '4821'", timeout=8000)
    pg.wait_for_timeout(400)
    g = pg.evaluate("() => ({screen:screen, seat:NET.seat, search:location.search, mode:mode, timer:timerPick, cw:+clock.w.toFixed(1), netTimer:NET.clock&&NET.clock.tm, clkHidden:document.getElementById('clkMe').hidden, clk:document.getElementById('clkMe').textContent, snap:__diag().netSnap, gid:NET.gid})")
    chk('L12 라이브 ?room=4821: welcome → 대국 화면(후공 b) · 주소 room 제거 · v44 gid 공유', g['screen'] == 'game' and g['seat'] == 'b' and g['search'] == '' and g['gid'] == 'live-gid-1', g)
    chk('L12b 라이브: welcome 의 timer·t0 로 손님(후공)도 방장 3분 시계 동기화(스냅샷 생성)', g['netTimer'] == '3' and g['timer'] == '3' and not g['clkHidden'] and 170 <= g['cw'] <= 180 and g['snap'] and g['snap']['tm'] == '3' and g['snap']['w'] == 180, g)
    chk('L12c 라이브 정적 배포 초대 링크도 api 요청 0', not [u for u in reqs2 if '/api/' in u], [u for u in reqs2 if '/api/' in u][:2])
    # 라이브 v42 스냅샷 착수 수신: 방장(흰) e2–e4 메시지(스냅샷 포함) → 손님 화면이 그 스냅샷을 따른다
    t0m = pg.evaluate("() => Date.now() - 1200")
    pg.evaluate("""(t0) => { peerOnData({t:'move', gid:'live-gid-1', by:'w', from:52, to:36, promo:null, ply:0, snap:{tm:'3', ply:1, w:178.8, b:180, t0:t0}}); }""", t0m)
    pg.wait_for_timeout(400)
    mv = pg.evaluate("() => ({turn:st.turn, moves:NET.movesApplied, snap:__diag().netSnap, cw:+clock.w.toFixed(2), cb:+clock.b.toFixed(2), gid:NET.gid})")
    chk('L12d 라이브 v44: gid·차례·반수 맞는 스냅샷 착수 메시지 → 검은 차례 · 양쪽 잔여 시간 기준값 적용(백 178.8 기준)',
        mv['turn'] == 'b' and mv['moves'] == 1 and mv['snap'] and mv['snap']['ply'] == 1 and abs(mv['snap']['w'] - 178.8) < 0.01 and mv['snap']['b'] == 180 and mv['cb'] < 180 and mv['cw'] == 178.8 and mv['gid'] == 'live-gid-1',
        mv)
    # 라이브 v43 종료 패킷(확정 ply·확정 수순·고정 잔여 시간) 수신 → 손님 화면이 확정 판으로 종료
    tfin = pg.evaluate("() => Date.now()")
    # 먼저 지난 gid 의 종료 패킷은 무시되는지(진행 중인 판 유지)
    pg.evaluate("""(tf) => { peerOnData({t:'finish', gid:'old-gid-0', result:'timeout', winner:'w', ply:0, moves:[], snap:{tm:'3', ply:0, w:178.8, b:180, t0:tf, fz:true}, tf:tf, host:true}); }""", tfin)
    pg.wait_for_timeout(150)
    stale = pg.evaluate("() => ({over:over, moves:NET.movesApplied})")
    chk('L12d2 라이브 v44: 지난 gid 종료 패킷 무시(계속 대국 중 · 1반수)', (not stale['over']) and stale['moves'] == 1, stale)
    pg.evaluate("""(tf) => { peerOnData({t:'finish', gid:'live-gid-1', result:'timeout', winner:'w', ply:1, moves:[[52,36,null]], snap:{tm:'3', ply:1, w:178.8, b:0, t0:tf, fz:true}, tf:tf, host:true}); }""", tfin)
    pg.wait_for_timeout(400)
    fin = pg.evaluate("() => ({over:over, endResult:END?END.result:null, endWinner:END?END.winner:null, moves:NET.movesApplied, turn:st.turn, cw:+clock.w.toFixed(2), cb:+clock.b.toFixed(2), snap:__diag().netSnap, e4:st.b[36]?st.b[36].c+st.b[36].t:'', e2:st.b[52]?st.b[52].c+st.b[52].t:''})")
    chk('L12e 라이브 v44: 같은 gid 종료 패킷(fz 확정 시계) 수신 → 흑 시간패 · 승자 백 · 1반수 · 흑 0초 · 백 178.8초 고정',
        fin['over'] and fin['endResult'] == 'timeout' and fin['endWinner'] == 'w' and fin['moves'] == 1 and fin['turn'] == 'b' and fin['cb'] == 0 and fin['cw'] == 178.8 and fin['e4'] == 'wp' and fin['e2'] == '' and fin['snap'] and fin['snap'].get('fz') is True,
        fin)
    pg.screenshot(path=str(SHOTS / 'live-03-invite-joined.png'), full_page=False)
    real2 = [e for e in errs2 if 'favicon' not in e[1]]
    chk('L13 라이브 초대 링크 콘솔 오류 0 (api/ping 404 없음)', not real2, real2[:3])
    ctx.close()

    # 라이브 v45: 배움 교실 — 전술 퍼즐 200 · 레슨 55스텝 verifyAll · 공부대전 진입/힌트
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs5 = []
    pg.on('pageerror', lambda e: errs5.append(str(e)))
    pg.on('console', lambda m: errs5.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(1000)
    pg.evaluate("() => { localStorage.clear(); location.reload(); }"); pg.wait_for_timeout(1200)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(250)
    pg.click('#titlePlay'); pg.wait_for_timeout(350)
    tile5 = pg.inner_text('#homeAcademy')
    pg.click('#homeAcademy'); pg.wait_for_timeout(450)
    va5 = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return { ok: v.ok, counts: v.counts }; }")
    chk('L17 라이브 v46 보존: 배움 교실 허브(전술 퍼즐 200) · verifyAll 212 통과(퍼즐 200·스텝 55)',
        '전술 퍼즐 200' in tile5 and va5['ok'] and va5['counts'] == {'lessons': 12, 'steps': 55, 'puzzles': 200, 'total': 212}, (tile5.replace('\n', ' '), va5))
    hub5 = pg.inner_text('#acadStudy') if pg.is_visible('#acadStudy') else ''
    pg.click('#acadStudy'); pg.wait_for_timeout(400)
    ttl5 = pg.inner_text('#acadItemTitle'); sub5 = pg.inner_text('#acadItemSub')
    chk('L18 라이브 v46 보존: 공부대전 카드 → 📚 공부대전 / 냥코치 무한 훈수 모드', '공부대전' in hub5 and '냥코치 무한 훈수 모드' in hub5 and '공부대전' in ttl5 and sub5 == '냥코치 무한 훈수 모드', (hub5.replace('\n', ' | '), ttl5, sub5))
    pg.click('#acadHintBtn'); pg.wait_for_timeout(300)
    h5 = pg.inner_text('#acadMsg')
    stars5 = pg.locator('#acadBoard .sq .acadsq-star:visible').count()
    chk('L19 라이브 v46 보존: 공부대전 최선 수 힌트 동작(강조 칸 + 문구)', '최선의 수:' in h5 and stars5 == 1, (h5.replace('\n', ' / ')[:80], stars5))
    pg.screenshot(path=str(SHOTS / 'live-06-v45-study.png'), full_page=False)
    chk('L20 라이브 공부대전(세로) 페이지 오류 0', not errs5, errs5[:3])
    chk('L20b 라이브 v50 표식(__ccAcad.ver)', pg.evaluate("() => window.__ccAcad && __ccAcad.ver") == 'v50', pg.evaluate("() => window.__ccAcad && __ccAcad.ver"))
    ctx.close()

    # 라이브 v48: 상황별 연습 시나리오 · 전술 퍼즐 힌트 2단계 · CC-08 키보드
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs8 = []
    pg.on('pageerror', lambda e: errs8.append(str(e)))
    pg.on('console', lambda m: errs8.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(1000)
    pg.evaluate("() => { localStorage.clear(); location.reload(); }"); pg.wait_for_timeout(1200)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(250)
    pg.click('#titlePlay'); pg.wait_for_timeout(350)
    pg.click('#homeAcademy'); pg.wait_for_timeout(450)
    chips8 = pg.eval_on_selector_all('#acadHub .acadscnbtn', 'e => e.map(x => x.getAttribute("data-scn"))')
    chk('L23 라이브 v48: 허브 상황별 연습 칩 3개(opening·rook·promo)', chips8 == ['opening', 'rook', 'promo'], chips8)
    pg.click('#acadHub .acadscnbtn[data-scn="opening"]'); pg.wait_for_timeout(450)
    st8 = pg.evaluate("() => __ccAcad.state().study")
    pg.click('#acadHintBtn'); pg.wait_for_timeout(300)
    h8 = pg.inner_text('#acadMsg'); s8 = pg.locator('#acadBoard .sq .acadsq-star:visible').count()
    ok24 = bool(st8) and st8.get('scen') == 'opening' and '첫 번째 원칙' in h8 and s8 == 1 and '최선의 수:' in h8
    chk('L24 라이브 v48: 오프닝 원칙 시나리오(힌트 첫 번째 원칙 e4/d4 · 별 1 · 최선의 수)', ok24, (st8, h8.replace('\n', ' / ')[:100], s8))
    pg.screenshot(path=str(SHOTS / 'live-11-v48-opening-hint.png'), full_page=False)
    pg.click('#acadPlayBack'); pg.wait_for_timeout(350)
    pg.evaluate("() => { __ccAcad.startPuzzle(0, 0); }"); pg.wait_for_timeout(350)
    pg.click('#acadHintBtn'); pg.wait_for_timeout(250)
    h1 = pg.inner_text('#acadMsg')
    pg.click('#acadHintBtn'); pg.wait_for_timeout(250)
    h2 = pg.inner_text('#acadMsg'); r2 = pg.locator('#acadBoard .sq .acadsq-ring:visible').count(); s2 = pg.locator('#acadBoard .sq .acadsq-star:visible').count()
    chk('L25 라이브 v48: 전술 퍼즐 힌트 2단계 — 1단계 방향(강조 0) → 2단계 칸(ring 1·star 1)',
        '힌트 1단계' in h1 and '힌트 2단계' in h2 and r2 == 1 and s2 == 1 and '한 번 더' in h1, (h1.replace('\n', ' / ')[:80], h2.replace('\n', ' / ')[:80], r2, s2))
    pg.screenshot(path=str(SHOTS / 'live-12-v48-hint2.png'), full_page=False)
    pg.click('#acadPlayBack'); pg.wait_for_timeout(300)
    pg.evaluate("() => { if (__ccAcad.state().view !== 'hub') __ccAcad.back(); }"); pg.wait_for_timeout(350)
    pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(250)
    hub8 = pg.inner_text('#acadHub .acadscn')
    pg.click('#acadHub .acadscnbtn[data-scn="rook"]'); pg.wait_for_timeout(450)
    v8 = pg.inner_text('#acadPlayView')
    chk('L26 라이브 v48 EN: 상황별 연습 칩·킹+룩 시나리오 한글 0자', not any('\uac00' <= c <= '\ud7a3' for c in hub8) and 'King + Rook mate' in pg.inner_text('#acadItemSub') and not any('\uac00' <= c <= '\ud7a3' for c in v8), (hub8.replace('\n', ' | ')[:100], [c for c in v8 if '\uac00' <= c <= '\ud7a3'][:4]))
    pg.evaluate("() => { setLang('ko'); __ccAcad.close(); }"); pg.wait_for_timeout(350)
    pg.evaluate("() => showScreen('home')"); pg.wait_for_timeout(300)
    pg.focus('#heroCard'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
    ok_h = pg.evaluate("() => !document.getElementById('setup').hidden")
    pg.click('#setupHomeBtn'); pg.wait_for_timeout(350)
    pg.click('#home2p'); pg.wait_for_timeout(500)
    kb8 = pg.evaluate("() => ({ tab: document.getElementById('board').getAttribute('tabindex'), cells: document.querySelectorAll('#board .sq[tabindex]').length })")
    pg.focus('#board'); pg.keyboard.press('ArrowUp'); pg.wait_for_timeout(150)
    kbf = pg.evaluate("() => { var e = document.querySelector('#board .sq.kbf'); return e ? e.getAttribute('data-i') : null; }")
    pg.keyboard.press('ArrowDown'); pg.keyboard.press('Enter'); pg.wait_for_timeout(200)
    sel8 = pg.evaluate("() => sel")
    chk('L27 라이브 v48 CC-08: 대진 카드 Enter 열기 · 판 진입점 1개(tabindex=0) · 방향키 커서(.kbf) · Enter 선택(sel 52)',
        ok_h and kb8['tab'] == '0' and kb8['cells'] == 0 and kbf == '44' and sel8 == 52, (ok_h, kb8, kbf, sel8))
    pg.screenshot(path=str(SHOTS / 'live-13-v48-keyboard.png'), full_page=False)
    chk('L28 라이브 v48 페이지 오류 0', not errs8, errs8[:3])
    ctx.close()

    # 라이브 v46 (L45-01): 공부대전 가로 740×360 · 844×390 — 스크롤 없이 64칸 · 안내 · 버튼 한 화면
    for (vw, vh, exp) in [(740, 360, 280), (844, 390, 310)]:
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.add_init_script(INIT)
        pg.set_default_timeout(20000)
        e6 = []
        pg.on('pageerror', lambda e: e6.append(str(e)))
        pg.on('console', lambda m: e6.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(1000)
        pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
        pg.click('#titlePlay'); pg.wait_for_timeout(350)
        pg.click('#homeAcademy'); pg.wait_for_timeout(400)
        pg.click('#acadStudy'); pg.wait_for_timeout(450)
        m6 = pg.evaluate("""() => {
          const de=document.documentElement; const R=(s)=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),b:+r.bottom.toFixed(1),r:+r.right.toFixed(1),vis:cs.display!=='none'&&r.width>0&&r.height>0};};
          const sqs=[...document.querySelectorAll('#acadBoard .sq')].map(e=>e.getBoundingClientRect());
          return {vw:innerWidth, vh:innerHeight, docH:de.scrollHeight, docW:de.scrollWidth, sy:scrollY, sqVis:sqs.filter(q=>q.left>=-0.5&&q.top>=-0.5&&q.right<=innerWidth+0.5&&q.bottom<=innerHeight+0.5).length, sqW:+sqs[0].width.toFixed(2),
            box:R('#acadBox'), board:R('#acadBoard'), msg:R('#acadMsg'), acts:R('.acadacts'), dots:R('#acadDots'), hd:R('.acadhd'), bar:R('.acadbar'), hint:R('#acadHintBtn'), retry:R('#acadRetryBtn'), next:R('#acadNextBtn')};
        }""")
        ok6 = (m6['docH'] <= vh and m6['docW'] <= vw and m6['sy'] == 0 and m6['sqVis'] == 64 and round(m6['board']['w']) == exp
               and m6['box']['y'] >= 50 and m6['box']['b'] <= vh and m6['box']['r'] <= min(m6[k]['x'] for k in ['hd','bar','dots','msg','acts'])
               and all(m6[k] and m6[k]['vis'] and m6[k]['y'] >= 50 and m6[k]['b'] <= vh and m6[k]['r'] <= vw for k in ['hd','bar','dots','msg','acts','hint','retry','next']))
        pg.touchscreen.tap(m6['hint']['x'] + m6['hint']['w']/2, m6['hint']['y'] + m6['hint']['h']/2); pg.wait_for_timeout(300)
        htxt = pg.inner_text('#acadMsg'); stars = pg.locator('#acadBoard .sq .acadsq-star:visible').count()
        ok6b = ('최선의 수:' in htxt and stars == 1 and pg.evaluate('() => window.scrollY') == 0)
        pg.screenshot(path=str(SHOTS / ('live-07-v46-landscape-%dx%d.png' % (vw, vh))), full_page=False)
        chk('L21 라이브 v46 가로 %d×%d 공부대전: 스크롤 0 · 판 %dpx · 64칸 전부 · 안내/버튼 화면 안 · 힌트 터치 동작 · 오류 0' % (vw, vh, exp),
            ok6 and ok6b and not e6, (m6, htxt.replace(chr(10),' / ')[:70], stars, e6[:2]))
        ctx.close()

    # 라이브 가로 740×360: 판이 기권 버튼을 덮지 않음 · 모서리·기권 터치 대상
    ctx = br.new_context(viewport={'width': 740, 'height': 360}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(900)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
    pg.evaluate("() => quickStart('2p')"); pg.wait_for_timeout(500)
    m = pg.evaluate("""() => {
      const r=(s)=>{const b=document.querySelector(s).getBoundingClientRect(); return {x:b.x,y:b.y,w:b.width,h:b.height,right:b.right,bottom:b.bottom};};
      const rs=r('#resignBtn'), bb=r('.boardbox'), gb=r('.gbtns'), bd=r('#board');
      const el=document.elementFromPoint(rs.x+rs.w/2, rs.y+rs.h/2); let rc=el; while(rc&&rc!==document.body&&rc.id!=='resignBtn') rc=rc.parentNode;
      const cellOf=(e)=>{let c=e; while(c&&c.getAttribute&&c.getAttribute('data-i')===null)c=c.parentNode; return c&&c.getAttribute?c.getAttribute('data-i'):null;};
      const sqs=[...document.querySelectorAll('#board .sq')];
      const corners=[0,7,56,63].map(i=>{const e=sqs.find(s=>s.getAttribute('data-i')===String(i)); const b=e.getBoundingClientRect(); return cellOf(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));});
      return {boardW:bd.w, boardH:bd.h, hitResign: rc && rc.id==='resignBtn', corners, overlap: !(bb.right<=gb.x+0.5||gb.right<=bb.x+0.5||bb.bottom<=gb.y+0.5||gb.bottom<=bb.y+0.5)};
    }""")
    chk('L14 라이브 가로 740×360: 판 280px · 기권·네 모서리 터치 대상 정상 · 버튼과 겹침 없음', m['boardW'] >= 270 and m['hitResign'] and m['corners'] == ['0', '7', '56', '63'] and not m['overlap'], m)
    pg.screenshot(path=str(SHOTS / 'live-04-landscape.png'), full_page=False)
    ctx.close()


    # ── 라이브 v47: 친구 대전 가로 740×360 — 대사·이모티콘 2열 칩 그리드 + 말풍선 자리(힌트 줄) ──
    import json as _json
    def _friend_api(calls):
        def handler(route):
            req = route.request
            path = req.url.split('/cat-chess/')[-1].split('?')[0]
            try:
                body = _json.loads(req.post_data) if req.post_data else {}
            except Exception:
                body = {}
            calls.append((req.method, path, body))
            room = {'code': '4821', 'status': 'playing', 'breeds': {'w': 'dust', 'b': 'calico'}, 'hostSide': 'w', 'turn': 'w',
                    'moves': [], 'result': None, 'players': {'w': True, 'b': True}, 'side': 'w', 'chat': [], 'updated': 0,
                    'gid': 'live-v47-gid', 'gen': 0, 'timer': 0, 't0': 0}
            if path == 'api/ping':
                route.fulfill(status=200, content_type='application/json', body=_json.dumps({'ok': True, 'rooms': True}))
            elif path in ('api/room/create', 'api/room/join'):
                route.fulfill(status=200, content_type='application/json', body=_json.dumps({'ok': True, 'code': '4821', 'side': 'w', 'room': room}))
            else:
                route.fulfill(status=200, content_type='application/json', body=_json.dumps({'ok': True, 'room': room}))
        return handler

    LIVE_M = r"""() => {
      const R=(s)=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e);
        return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),b:+r.bottom.toFixed(1),r:+r.right.toFixed(1),sw:e.scrollWidth,sh:e.scrollHeight,cw:e.clientWidth,ch:e.clientHeight,vis:cs.display!=='none'&&r.width>0&&r.height>0};};
      const strip=document.getElementById('emoteStrip'), sr=strip.getBoundingClientRect();
      const chips=[...strip.querySelectorAll('button')].map(b=>{const br=b.getBoundingClientRect(); const sp=b.querySelector('span'); const pr=sp.getBoundingClientRect();
        const inStrip=br.top>=sr.top-0.5&&br.bottom<=sr.bottom+0.5&&br.left>=sr.left-0.5&&br.right<=sr.right+0.5;
        return {id:b.getAttribute('data-emote'), text:sp.textContent, x:+br.x.toFixed(1), y:+br.y.toFixed(1), w:+br.width.toFixed(1), h:+br.height.toFixed(1),
          fs:parseFloat(getComputedStyle(sp).fontSize), pos:getComputedStyle(sp).position, clip:sp.scrollHeight>sp.clientHeight+1||sp.scrollWidth>sp.clientWidth+1,
          fullyVisible: inStrip && br.top>=-0.5 && br.bottom<=innerHeight+0.5};});
      const B=(el)=>{ if(!el||el.hidden) return {hidden:true,cls:el?el.className:null,text:''}; const r=el.getBoundingClientRect();
        return {hidden:false,cls:el.className,text:(el.querySelector('[data-btxt]')||{}).textContent||'',x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),b:+r.bottom.toFixed(1),r:+r.right.toFixed(1)};};
      const tip=document.getElementById('emoteTip');
      return {vw:innerWidth, vh:innerHeight, docH:document.documentElement.scrollHeight, docW:document.documentElement.scrollWidth,
        board:R('#board'), box:R('.boardbox'), seatOpp:R('#seatOpp'), seatMe:R('#seatMe'), hud:R('#hud'), gbtns:R('.gbtns'), emoteBar:R('#emoteBar'), strip:R('#emoteStrip'), tip:R('#emoteTip'),
        tipText:tip.textContent.trim(), tipQuiet:tip.classList.contains('quiet'), bubbles:{them:B(document.getElementById('bubble')), me:B(document.getElementById('bubbleMe'))}, chips};
    }"""

    for (vw, vh, need) in [(740, 360, 8), (844, 390, 10)]:
        calls = []
        ctx = br.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=2, has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.add_init_script('window.__PICKLE_MINIAPP__ = true;\n' + INIT)
        pg.route('**/cat-chess/api/**', _friend_api(calls))
        pg.set_default_timeout(20000)
        e7 = []
        pg.on('pageerror', lambda e: e7.append(str(e)))
        pg.on('console', lambda m: e7.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(1000)
        pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
        pg.click('#titlePlay'); pg.wait_for_timeout(350)
        pg.click('#homeNet'); pg.wait_for_timeout(600)
        pg.wait_for_function("() => NET.checked === true && NET.available === true", timeout=15000)
        pg.wait_for_function("() => document.getElementById('netStart').hidden === false", timeout=5000)
        pg.click('#netCreate'); pg.wait_for_function("() => screen === 'game' && !!NET.code", timeout=8000)
        pg.wait_for_timeout(700)
        m = pg.evaluate(LIVE_M)
        xs = sorted(set(round(c['x']) for c in m['chips']))
        full = [c for c in m['chips'] if c['fullyVisible']]
        okA = (m['docH'] <= vh and m['docW'] <= vw and m['emoteBar']['vis'] and m['tip']['vis']
               and len(m['chips']) == 27 and len(xs) == 2 and len(full) >= need
               and all(not c['clip'] and c['pos'] == 'static' and c['fs'] >= 8.5 for c in m['chips'])
               and m['strip']['sw'] <= m['strip']['cw'] + 1 and m['strip']['sh'] > m['strip']['ch']
               and m['box']['r'] <= m['emoteBar']['x'] + 0.5 and m['gbtns']['b'] <= vh + 0.5)
        pg.screenshot(path=str(SHOTS / ('live-08-v47-friendbar-%dx%d.png' % (vw, vh))), full_page=False)
        b0 = m['chips'][0]
        pg.touchscreen.tap(b0['x'] + b0['w'] / 2, b0['y'] + b0['h'] / 2); pg.wait_for_timeout(600)
        m1 = pg.evaluate(LIVE_M)
        says = [c for c in calls if c[1] == 'api/room/say']
        bm = m1['bubbles']['me']; lane = m1['tip']
        okB = (len(says) >= 1 and says[-1][2].get('k') == 'stamp' and says[-1][2].get('v') == 'hi'
               and (not bm['hidden']) and 'lane' in (bm['cls'] or '') and bm['text'] == '안녕! 반가워 냥'
               and bm['y'] >= lane['y'] - 3.5 and bm['b'] <= lane['b'] + 3.5 and m1['tipQuiet'] is True
               and not (not (bm['r'] <= m1['strip']['x'] + 0.5 or m1['strip']['r'] <= bm['x'] + 0.5 or bm['b'] <= m1['strip']['y'] + 0.5 or m1['strip']['b'] <= bm['y'] + 0.5)))
        pg.screenshot(path=str(SHOTS / ('live-09-v47-friendbar-mebubble-%dx%d.png' % (vw, vh))), full_page=False)
        pg.evaluate("() => chatPeerIn('stamp', 'cool')"); pg.wait_for_timeout(520)
        m2 = pg.evaluate(LIVE_M)
        bt = m2['bubbles']['them']
        okC = (not bt['hidden']) and 'lane' in (bt['cls'] or '') and bt['text'] == '멋지다!' and m2['bubbles']['me']['hidden'] and bt['y'] >= m2['tip']['y'] - 3.5 and bt['b'] <= m2['tip']['b'] + 3.5
        pg.screenshot(path=str(SHOTS / ('live-10-v47-friendbar-thembubble-%dx%d.png' % (vw, vh))), full_page=False)
        chk('L22 라이브 v47 친구 대전 가로 %d×%d: 대사 27개 2열 그리드 · 스크롤 없이 %d개 · 가로 스크롤 0 · 힌트 줄 · 칩 터치→stamp hi 전송+말풍선 자리 · 친구 말풍선 · 오류 0' % (vw, vh, need),
            okA and okB and okC and not e7, (len(full), xs, bm, bt, says[-1] if says else None, e7[:2]))
        ctx.close()

    # 라이브 CC-07: 새 프로필 → 2인 → 상대 선공 → 판 뒤집기 명시적으로 끄기(두 번) → 시작 → 방향 유지
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs3 = []
    pg.on('pageerror', lambda e: errs3.append(str(e)))
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(900)
    pg.evaluate("() => { localStorage.clear(); location.reload(); }"); pg.wait_for_timeout(1200)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
    pg.click('#titlePlay'); pg.wait_for_timeout(350)
    pg.click('#homePick'); pg.wait_for_timeout(350)
    pg.tap('.segbtn[data-mode="2p"]'); pg.wait_for_timeout(250)
    pg.tap('#firsts .pill[data-first="opp"]'); pg.wait_for_timeout(200)
    pg.tap('#flipBtn'); pg.wait_for_timeout(200)
    pg.tap('#flipBtn'); pg.wait_for_timeout(200)
    pre = pg.evaluate("() => ({flip:flip, pref:__diag().flipPref, v:document.getElementById('flipV').textContent})")
    pg.tap('#startBtn'); pg.wait_for_timeout(550)
    g3 = pg.evaluate("""() => { const a1=document.querySelector('#board [data-i="56"]').getBoundingClientRect(); const h1=document.querySelector('#board [data-i="63"]').getBoundingClientRect();
      return {screen:screen, flip:flip, pref:__diag().flipPref, myColor:__diag().myColor, a1x:+a1.x.toFixed(1), h1x:+h1.x.toFixed(1), setTxt:document.getElementById('setFlip').textContent,
              fl:(JSON.parse(localStorage.getItem('catchess_state')||'null')||{}).fl }; }""")
    chk('L15 라이브 CC-07: 상대 선공 + 판 뒤집기 명시적 꺼짐 → 시작해도 꺼짐(뒤집힘 기본값 무시) · a1 왼쪽 · 설정 꺼짐 · 저장 fl 0',
        pre['flip'] is False and pre['pref'] == 0 and g3['screen'] == 'game' and g3['myColor'] == 'b' and g3['flip'] is False and g3['a1x'] < g3['h1x'] and g3['setTxt'] == '판 뒤집기 · 꺼짐' and g3['fl'] == 0, g3)
    pg.screenshot(path=str(SHOTS / 'live-05-cc07-flip.png'), full_page=False)
    chk('L16 라이브 CC-07 페이지 오류 0', not errs3, errs3[:2])
    ctx.close()

    # ── 라이브 v50: 🏆 명국 따라 두기 · 📋 결과/복기 기보(PGN) 복사 ──
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    pg.set_default_timeout(20000)
    errs9 = []
    pg.on('pageerror', lambda e: errs9.append(str(e)))
    pg.on('console', lambda m: errs9.append(m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='domcontentloaded'); pg.wait_for_timeout(1000)
    pg.evaluate("() => { localStorage.clear(); location.reload(); }"); pg.wait_for_timeout(1200)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(250)
    pg.click('#titlePlay'); pg.wait_for_timeout(350)
    pg.click('#homeAcademy'); pg.wait_for_timeout(450)
    hub9 = pg.inner_text('#acadMaster') if pg.is_visible('#acadMaster') else ''
    vm9 = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return { ok: v.ok, counts: v.counts, mok: v.masters.ok, mg: v.masters.games.length }; }")
    chk('L29 라이브 v50: 허브 🏆 명국 따라 두기 카드 · verifyAll(212 + 명국 5선 legal/SAN) 통과',
        '명국 따라 두기' in hub9 and '세계 체스 명국 5선' in hub9 and vm9['ok'] and vm9['counts'] == {'lessons': 12, 'steps': 55, 'puzzles': 200, 'total': 212} and vm9['mok'] and vm9['mg'] == 5,
        (hub9.replace('\n', ' | ')[:90], vm9))
    pg.click('#acadMaster'); pg.wait_for_timeout(400)
    rows9 = pg.eval_on_selector_all('#acadListView .row', 'e=>e.map(x=>x.getAttribute("data-master"))')
    chk('L30 라이브 v50: 명국 목록 5선(M01~M05)', rows9 == ['M01', 'M02', 'M03', 'M04', 'M05'], rows9)
    pg.click('#acadListView .row[data-master="M03"]'); pg.wait_for_timeout(450)
    def _lnext(p):
        for _ in range(30):
            if p.evaluate("() => __ccAcad.state().master.pending"): return True
            p.click('#acadNextBtn'); p.wait_for_timeout(70)
        return False
    okp = _lnext(pg)
    pg.click('#acadHintBtn'); pg.wait_for_timeout(250)
    mk9 = pg.evaluate("""() => {
      const get = (cls) => { const all = document.querySelectorAll('#acadBoard .sq ' + cls); for (const e of all){ if (getComputedStyle(e).display === 'none') continue; const s = e.closest('.sq'); if (s) return +s.getAttribute('data-i'); } return null; };
      return { ring: get('.acadsq-ring'), star: get('.acadsq-star'), turn: __ccAcad.state().turn, msg: document.getElementById('acadMsg').innerText };
    }""")
    chk('L31 라이브 v50: M03 흑 차례 핵심 수 3...g6! — 힌트 ring g7·star g6 · 흑 차례 안내',
        okp and mk9['ring'] == 14 and mk9['star'] == 22 and mk9['turn'] == 'b' and '흑 차례' in mk9['msg'] and '스콜라스 메이트를 막는' in mk9['msg'],
        (okp, mk9['ring'], mk9['star'], mk9['turn'], mk9['msg'].replace('\n', ' / ')[:80]))
    pg.screenshot(path=str(SHOTS / 'live-14-v50-master-key.png'), full_page=False)
    for (a, b) in [('g7', 'g6')]:
        for n in (a, b):
            i = (8 - int(n[1])) * 8 + (ord(n[0]) - 97)
            pg.click('#acadBoard .sq[data-i="%d"]' % i); pg.wait_for_timeout(120)
    pg.wait_for_timeout(200)
    st9 = pg.evaluate("() => __ccAcad.state().master")
    chk('L32 라이브 v50: 3...g6 직접 두기 정답 → 6수 · 완벽한 방어 해설',
        st9['ply'] == 6 and 5 in st9['solved'] and '완벽한 방어' in pg.inner_text('#acadMsg'), (st9, pg.inner_text('#acadMsg').replace('\n', ' / ')[:70]))
    pg.screenshot(path=str(SHOTS / 'live-15-v50-master-solved.png'), full_page=False)
    # 기보 복사: 2인 대전 → 4수 메이트 → 결과 창 📋 기보 복사
    pg.evaluate("() => { __ccAcad.close(); showScreen('home'); }"); pg.wait_for_timeout(350)
    pg.click('#home2p'); pg.wait_for_timeout(550)
    def _ltap(p, n, wait=170):
        bb = p.eval_on_selector('#board .sq[data-i="%d"]' % ((8 - int(n[1])) * 8 + (ord(n[0]) - 97)), "e => { const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
        p.touchscreen.tap(bb['x'], bb['y']); p.wait_for_timeout(wait)
    _ltap(pg, 'f2'); _ltap(pg, 'f3', 150); _ltap(pg, 'e7'); _ltap(pg, 'e5', 150)
    _ltap(pg, 'g2'); _ltap(pg, 'g4', 150); _ltap(pg, 'd8'); _ltap(pg, 'h4', 550)
    btn9 = pg.inner_text('#endCopyPgn') if pg.is_visible('#endCopyPgn') else ''
    pgn9 = pg.evaluate("() => __ccPgn.build()")
    chk('L33 라이브 v50: 결과 창 📋 기보 복사 버튼 · 2인 대전 4수 메이트 PGN(0-1 · 1. f3 e5 2. g4 Qh4# 0-1)',
        pg.is_visible('#endOvl') and btn9 == '📋 기보 복사' and '[Result "0-1"]' in pgn9 and pgn9.rstrip('\n').endswith('1. f3 e5 2. g4 Qh4# 0-1'),
        (btn9, pgn9.replace('\n', '\\n')[-90:]))
    pg.click('#endCopyPgn'); pg.wait_for_timeout(350)
    cp9 = pg.evaluate("() => window.__copied")
    chk('L34 라이브 v50: 기보 복사 클릭 → 클립보드에 PGN · 버튼 "✅ 기보를 복사했어요!" · 토스트',
        len(cp9) == 1 and cp9[0] == pgn9 and pg.inner_text('#endCopyPgn') == '✅ 기보를 복사했어요!' and '기보(PGN)를 복사했어요' in pg.inner_text('#ccToast'),
        (len(cp9), pg.inner_text('#endCopyPgn'), pg.inner_text('#ccToast')))
    pg.screenshot(path=str(SHOTS / 'live-16-v50-pgn-copied.png'), full_page=False)
    chk('L35 라이브 v50 페이지·콘솔 오류 0', not errs9, errs9[:3])
    ctx.close()
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
json.dump(RES, open(QA / 'results-live-v50.json', 'w'), ensure_ascii=False, indent=1)
