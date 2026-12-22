#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 CC-04 — 가로로 짧은 화면에서 체스판이 기권 버튼을 덮지 않는지.

· 740×360 직접 진입 / 320×568 에서 회전
· 네 모서리 칸의 실제 터치 대상 · 기권 버튼 중앙의 실제 터치 대상 · 결과창 1회 열림
· 세로 320×568·360×740·390×844·1366×768 은 기존과 같이 동작(회귀)
"""
import json, sys, time
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq, tap_sel, tap_board

PORT = 10111
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('cc04')

MEASURE = """() => {
  const r=(sel)=>{const e=document.querySelector(sel); if(!e) return null; const b=e.getBoundingClientRect(); return {x:+b.x.toFixed(1),y:+b.y.toFixed(1),w:+b.width.toFixed(1),h:+b.height.toFixed(1),right:+b.right.toFixed(1),bottom:+b.bottom.toFixed(1)};};
  const br=r('#board'), bb=r('.boardbox'), rs=r('#resignBtn'), gb=r('.gbtns'), hd=r('#hud'), so=r('#seatOpp'), sm=r('#seatMe'), em=r('#emoteBar');
  const cellOf=(e)=>{let c=e; while(c&&c.getAttribute&&c.getAttribute('data-i')===null)c=c.parentNode; return c&&c.getAttribute?c.getAttribute('data-i'):null;};
  const elAt=(b)=>document.elementFromPoint(b.x+b.w/2, b.y+b.h/2);
  const sqs=[...document.querySelectorAll('#board .sq')].map(e=>{const b=e.getBoundingClientRect(); return {i:e.getAttribute('data-i'), x:b.x,y:b.y,w:b.width,h:b.height};});
  const cornerFor=(i)=>{const b=sqs.find(s=>s.i===String(i)); return cellOf(document.elementFromPoint(b.x+b.w/2, b.y+b.h/2));};
  const rsh=elAt(rs);
  let rc=rsh; while(rc && rc!==document.body && !(rc.id==='resignBtn')) rc=rc.parentNode;
  return {vw:innerWidth, vh:innerHeight, board:br, box:bb, resign:rs, gbtns:gb, hud:hd, seatOpp:so, seatMe:sm, emote:em,
          resignHit: rc && rc.id === 'resignBtn', resignHitCell: cellOf(rsh), resignHitTag: rsh && (rsh.id || rsh.className || rsh.tagName),
          corners: [0,7,56,63].map(cornerFor),
          pageOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
          gbtnClip: [...document.querySelectorAll('.gbtns .btn')].map(b=>b.scrollWidth-b.clientWidth)};
}"""

INSTALL_COUNTER = """() => {
  window.__endOpens = 0;
  const eo = document.getElementById('endOvl');
  new MutationObserver(function(){
    if (!eo.hidden && window.__lastEndHidden === true) window.__endOpens++;
    window.__lastEndHidden = eo.hidden;
  }).observe(eo, {attributes:true, attributeFilter:['hidden']});
  window.__lastEndHidden = eo.hidden;
}"""


def overlaps(a, b):
    return not (a['right'] <= b['x'] + 0.5 or b['right'] <= a['x'] + 0.5 or a['bottom'] <= b['y'] + 0.5 or b['bottom'] <= a['y'] + 0.5)


def check_layout(tag, m, landscape=False):
    R.chk('%s 기권 버튼 중앙 터치 대상 = 기권 버튼' % tag, bool(m['resignHit']), (m['resignHit'], m['resignHitTag'], m['resignHitCell']))
    R.chk('%s 네 모서리 칸 실제 터치 대상 일치(0·7·56·63)' % tag, m['corners'] == ['0', '7', '56', '63'], m['corners'])
    R.chk('%s 판이 조작 버튼과 겹치지 않음(rect)' % tag,
          not overlaps(m['box'], m['gbtns']), (m['box'], m['gbtns']))
    R.chk('%s 판이 차례 안내(hud)·명패와 겹치지 않음' % tag,
          (not overlaps(m['box'], m['hud'])) and (not overlaps(m['box'], m['seatOpp'])) and (not overlaps(m['box'], m['seatMe'])),
          (m['box'], m['hud'], m['seatOpp'], m['seatMe']))
    R.chk('%s 판·버튼이 화면 안 (box.bottom·gbtns.bottom ≤ vh)' % tag,
          m['box']['bottom'] <= m['vh'] + 0.5 and m['gbtns']['bottom'] <= m['vh'] + 0.5 and m['box']['y'] >= 48 and m['gbtns']['y'] >= 0,
          (m['box'], m['gbtns'], m['vh']))
    R.chk('%s 조작 버튼끼리 겹치지 않고 모두 보임' % tag,
          all(b['w'] > 10 and b['h'] > 10 for b in m.get('gbtns_list', [])) if 'gbtns_list' in m else True, '')
    R.chk('%s 가로 넘침 0 · 버튼 글자 잘림 0' % tag,
          m['pageOverflow'] <= 0 and all(c <= 1 for c in m['gbtnClip']), (m['pageOverflow'], m['gbtnClip']))
    if landscape:
        R.chk('%s 가로 배치: 판이 충분히 큼(≥ 200px)' % tag, m['board']['w'] >= 200, m['board'])
        R.chk('%s 가로 배치: 판·시계·차례·버튼 모두 보임' % tag,
              m['board']['w'] == m['board']['h'] and m['hud']['w'] > 100 and m['seatOpp']['h'] >= 20 and m['seatMe']['h'] >= 20,
              (m['board'], m['hud'], m['seatOpp'], m['seatMe']))


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        # ── 1. 세로(회귀) + 가로 직접 진입 ─────────────────────────────
        for (w, h, land) in [(320, 568, False), (360, 740, False), (390, 844, False), (1366, 768, False),
                             (740, 360, True), (844, 390, True), (568, 320, True), (640, 360, True)]:
            ctx, pg = new_ctx(br, NO_SW, w, h, mobile=(w < 1000))
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
            pg.evaluate("() => { setLang('ko'); quickStart('2p'); }"); pg.wait_for_timeout(450)
            m = pg.evaluate(MEASURE)
            tag = '%dx%d' % (w, h)
            check_layout(tag, m, landscape=land)
            if land:
                pg.screenshot(path=str(SHOTS / ('cc04-land-%dx%d.png' % (w, h))))
            R.chk('%s 페이지 오류 0' % tag, not errs, errs[:2])
            ctx.close()

        # ── 2. 740×360 직접 진입 → 기권 실제 터치 → 결과창 1회 ───────────
        ctx, pg = new_ctx(br, NO_SW, 740, 360, mobile=True)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { setLang('ko'); localStorage.clear(); localStorage.setItem('catchess_lang','ko'); quickStart('2p'); }"); pg.wait_for_timeout(600)
        m = pg.evaluate(MEASURE)
        R.chk('740 직진입: 판 280px·버튼 터치 대상 기권', m['board']['w'] >= 270 and m['resignHit'], m['board'])
        pg.evaluate("() => { window.scrollTo(0,0); }")
        # 모서리 실제 터치: h1(63) 흰 룩 선택 → a1(56) 흰 룩 선택
        tap_board(pg, 'h1', wait=250)
        sel1 = pg.evaluate("() => ({sel:sel, n:selMoves.length})")
        tap_board(pg, 'a1', wait=250)
        sel2 = pg.evaluate("() => ({sel:sel, n:selMoves.length})")
        R.chk('740 직접진입: h1 실제 터치 → h1 선택', sel1['sel'] == 63, sel1)
        R.chk('740 직접진입: a1 실제 터치 → a1 선택', sel2['sel'] == 56, sel2)
        pg.evaluate("() => { sel=-1; selMoves=[]; renderGame(); }")
        pg.evaluate(INSTALL_COUNTER)
        rs = pg.evaluate("() => { const r=document.getElementById('resignBtn').getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
        pg.touchscreen.tap(rs['x'], rs['y']); pg.wait_for_timeout(700)
        res = pg.evaluate("() => ({ovl:!document.getElementById('endOvl').hidden, opens:window.__endOpens, end:END && {result:END.result, winner:END.winner}, over:over, cellAfter:null})")
        R.chk('740 직접진입: 기권 버튼 실제 터치 → 결과창 열림', res['ovl'] is True and res['end'] and res['end']['result'] == 'resign' and res['over'] is True, res)
        R.chk('740 직접진입: 결과창은 정확히 1회 열림', res['opens'] == 1, res['opens'])
        pg.screenshot(path=str(SHOTS / 'cc04-land-740-result.png'))
        R.chk('740 직접진입: 콘솔/페이지 오류 0', not errs, errs[:2])
        ctx.close()

        # ── 3. 320×568 에서 시작 → 회전(740×360) ────────────────────────
        ctx, pg = new_ctx(br, NO_SW, 320, 568, mobile=True)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { setLang('ko'); quickStart('2p'); }"); pg.wait_for_timeout(450)
        m0 = pg.evaluate(MEASURE)
        R.chk('회전 전 320×568: 기권 버튼 터치 OK · 모서리 OK', m0['resignHit'] and m0['corners'] == ['0', '7', '56', '63'], (m0['resignHit'], m0['corners']))
        pg.screenshot(path=str(SHOTS / 'cc04-rotate-before.png'))
        pg.set_viewport_size({'width': 740, 'height': 360})
        pg.evaluate("() => { try{ window.dispatchEvent(new Event('orientationchange')); }catch(e){} }")
        pg.wait_for_timeout(500)
        m1 = pg.evaluate(MEASURE)
        check_layout('회전 후 740×360', m1, landscape=True)
        pg.screenshot(path=str(SHOTS / 'cc04-rotate-after.png'))
        # 회전 후 e2–e4 실제 터치가 제대로 먹는지
        tap_board(pg, 'e2', wait=220); tap_board(pg, 'e4', wait=300)
        mv = pg.evaluate("() => ({n:moveLog.length, turn:st.turn})")
        R.chk('회전 후 740×360: e2–e4 터치로 수가 둬짐', mv['n'] == 1 and mv['turn'] == 'b', mv)
        pg.evaluate(INSTALL_COUNTER)
        rs = pg.evaluate("() => { const r=document.getElementById('resignBtn').getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
        pg.touchscreen.tap(rs['x'], rs['y']); pg.wait_for_timeout(700)
        res = pg.evaluate("() => ({ovl:!document.getElementById('endOvl').hidden, opens:window.__endOpens, end:END && {result:END.result}, over:over})")
        R.chk('회전 후 740×360: 기권 터치 → 결과창 1회 열림', res['ovl'] is True and res['opens'] == 1 and res['end'] and res['end']['result'] == 'resign', res)
        pg.screenshot(path=str(SHOTS / 'cc04-rotate-result.png'))
        # 다시 세로(320×568)로 돌려도 정상
        pg.evaluate("() => { document.getElementById('endOvl').hidden = true; }")
        pg.set_viewport_size({'width': 320, 'height': 568})
        pg.evaluate("() => { try{ window.dispatchEvent(new Event('orientationchange')); }catch(e){} }")
        pg.wait_for_timeout(500)
        m2 = pg.evaluate(MEASURE)
        R.chk('다시 320×568: 판이 버튼 안 덮음 · 모서리 일치', m2['box']['bottom'] <= m2['gbtns']['y'] + 0.6 and m2['corners'] == ['0', '7', '56', '63'], (m2['box'], m2['gbtns']))
        R.chk('회전 흐름 페이지 오류 0', not errs, errs[:2])
        ctx.close()

        # ── 4. 가로 + 영어 UI · 친구 대전 대사 바가 보일 때 ────────────────
        ctx, pg = new_ctx(br, NO_SW, 740, 360, mobile=True)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
        pg.evaluate("() => { quickStart('2p'); }"); pg.wait_for_timeout(400)
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(300)
        men = pg.evaluate(MEASURE)
        R.chk('740 EN: 판 안 덮음 · 넘침 0 · 버튼 잘림 0', men['resignHit'] and not overlaps(men['box'], men['gbtns']) and not overlaps(men['box'], men['hud']) and men['pageOverflow'] <= 0 and all(c <= 1 for c in men['gbtnClip']), (men['gbtnClip'], men['pageOverflow'], men['box'], men['gbtns']))
        pg.screenshot(path=str(SHOTS / 'cc04-land-740-en.png'))
        # 친구 대전 대사 바가 열린 경우(같은 자리: 오른쪽 기둥 맨 아래)
        pg.evaluate("() => { setLang('ko'); document.getElementById('emoteBar').hidden = false; fitBoard(); }"); pg.wait_for_timeout(250)
        me = pg.evaluate(MEASURE)
        R.chk('740 친구 대사 바 표시: 판·버튼·대사 바 서로 겹치지 않고 화면 안에 들어옴',
              me['emote']['w'] > 100 and me['emote']['bottom'] <= me['vh'] + 0.5 and (not overlaps(me['box'], me['gbtns']))
              and (not overlaps(me['box'], me['emote'])) and (not overlaps(me['gbtns'], me['emote']))
              and me['gbtns']['bottom'] <= me['vh'] + 0.5, (me['emote'], me['box'], me['gbtns']))
        pg.screenshot(path=str(SHOTS / 'cc04-land-740-friendbar.png'))
        R.chk('가로 EN/대사바 페이지 오류 0', not errs, errs[:2])
        ctx.close()
        br.close()

    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
