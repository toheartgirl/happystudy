#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v47 — 친구 대전 가로 화면 대사·이모티콘 2열 그리드 + 말풍선 자리 검증.

사용자 지시: "오른쪽 빈공간이 아까워 / 선택할 간단한 대사랑 이모티콘 잘보이게 배치해"
→ 가로로 짧은 화면(740×360 · 844×390 · 568×320) 친구 대전에서
  · 오른쪽 기둥의 남는 높이를 이모티콘+대사 2열 칩 그리드(#emoteStrip)가 채운다 (스크롤 없이 8/10/6개 이상)
  · 말풍선은 그리드 위 힌트 줄(#emoteTip) 안에만 작게 떠서 명패·차례 안내·칩·버튼·판을 가리지 않는다
  · 내가 보낸 대사(칩 터치 → api/room/say stamp id) / 친구 대사 수신(chatPeerIn stamp id) 말풍선 표시·자동 소멸
  · 자유 텍스트 입력 0 · EMOTE_LIST id 전송 구조 유지
  · 세로 390×844 친구 대전(기존 한 줄 가로 스트립·말풍선 자리)과 일반 2인·AI 가로 화면 보존
"""
import json, sys, urllib.parse
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res

PORT = 10178
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v47-friendbar')


def room_state(code='4821'):
    return {'code': code, 'status': 'playing', 'breeds': {'w': 'dust', 'b': 'calico'}, 'hostSide': 'w',
            'turn': 'w', 'moves': [], 'result': None, 'players': {'w': True, 'b': True}, 'side': 'w',
            'chat': [], 'updated': 0, 'gid': 'v47-gid', 'gen': 0, 'timer': 0, 't0': 0}


def api_route(state):
    def handler(route):
        req = route.request
        path = urllib.parse.urlparse(req.url).path.split('/cat-chess/')[-1]
        try:
            body = json.loads(req.post_data) if req.post_data else {}
        except Exception:
            body = {}
        state['calls'].append((req.method, path, body))
        if path == 'api/ping':
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'rooms': True}))
        elif path in ('api/room/create', 'api/room/join'):
            room = dict(state['room'])
            room.update({'code': body.get('code') or '4821', 'status': 'playing', 'side': 'w', 'players': {'w': True, 'b': True}})
            route.fulfill(status=200, content_type='application/json',
                          body=json.dumps({'ok': True, 'code': room['code'], 'side': 'w', 'room': room}))
        elif path.startswith('api/room/'):
            room = dict(state['room'])
            room['code'] = path.split('/')[-1]
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'room': room}))
        else:
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True}))
    return handler


MEASURE = r"""() => {
  const R = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return {x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), b:+r.bottom.toFixed(1), r:+r.right.toFixed(1),
            sw:e.scrollWidth, sh:e.scrollHeight, cw:e.clientWidth, ch:e.clientHeight, vis: cs.display!=='none' && r.width>0 && r.height>0,
            st:+e.scrollTop.toFixed(1)}; };
  const strip = document.getElementById('emoteStrip');
  const sr = strip ? strip.getBoundingClientRect() : null;
  const chips = strip ? [...strip.querySelectorAll('button')].map(b => {
    const br = b.getBoundingClientRect(); const sp = b.querySelector('span'); const ic = b.querySelector('b');
    const pr = sp.getBoundingClientRect(), ir = ic.getBoundingClientRect();
    const inStrip = sr && br.top >= sr.top - 0.5 && br.bottom <= sr.bottom + 0.5 && br.left >= sr.left - 0.5 && br.right <= sr.right + 0.5;
    const inVp = br.top >= -0.5 && br.bottom <= innerHeight + 0.5 && br.left >= -0.5 && br.right <= innerWidth + 0.5;
    const cs = getComputedStyle(sp);
    return {id:b.getAttribute('data-emote'), text:sp.textContent, ic:ic.textContent,
            x:+br.x.toFixed(1), y:+br.y.toFixed(1), w:+br.width.toFixed(1), h:+br.height.toFixed(1), b:+br.bottom.toFixed(1), r:+br.right.toFixed(1),
            tx:+pr.x.toFixed(1), ty:+pr.y.toFixed(1), tw:+pr.width.toFixed(1), th:+pr.height.toFixed(1),
            ix:+ir.x.toFixed(1), iw:+ir.width.toFixed(1), ih:+ir.height.toFixed(1),
            fs:parseFloat(cs.fontSize), pos:cs.position, vis:cs.display!=='none' && cs.visibility!=='hidden' && pr.width>0 && pr.height>0,
            clip: sp.scrollHeight > sp.clientHeight + 1 || sp.scrollWidth > sp.clientWidth + 1 || pr.width < 10 || pr.height < 6,
            fullyVisible: !!(inStrip && inVp)};
  }) : [];
  const tip = document.getElementById('emoteTip');
  const bub = document.getElementById('bubble'), bubMe = document.getElementById('bubbleMe');
  const B = (el) => { if (!el || el.hidden) return {hidden:true, cls: el ? el.className : null, text:''};
    const r = el.getBoundingClientRect();
    return {hidden:false, cls:el.className, text:(el.querySelector('[data-btxt]')||{}).textContent||'',
            x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), b:+r.bottom.toFixed(1), r:+r.right.toFixed(1)}; };
  return {
    vw: innerWidth, vh: innerHeight,
    mode: (typeof mode !== 'undefined') ? mode : null, screen: (typeof screen !== 'undefined') ? screen : null,
    docH: document.documentElement.scrollHeight, docW: document.documentElement.scrollWidth, scrollY: window.scrollY,
    board: R('#board'), box: R('.boardbox'), seatOpp: R('#seatOpp'), seatMe: R('#seatMe'), hud: R('#hud'),
    gbtns: R('.gbtns'), emoteBar: R('#emoteBar'), strip: R('#emoteStrip'), tip: R('#emoteTip'),
    tipText: tip ? tip.textContent.trim() : '', tipQuiet: tip ? tip.classList.contains('quiet') : null,
    tipColor: tip ? getComputedStyle(tip).color : null, tipFs: tip ? parseFloat(getComputedStyle(tip).fontSize) : 0,
    bubbles: {them: B(bub), me: B(bubMe)},
    freeInputs: document.querySelectorAll('#game input, #game textarea, #game [contenteditable="true"]').length,
    emoteCount: (typeof EMOTE_LIST !== 'undefined') ? EMOTE_LIST.length : -1,
    emoteIds: (typeof EMOTE_LIST !== 'undefined') ? EMOTE_LIST.map(e => e.id) : [],
    chips: chips,
  };
}"""


def overlaps(a, b):
    return not (a['r'] <= b['x'] + 0.5 or b['r'] <= a['x'] + 0.5 or a['b'] <= b['y'] + 0.5 or b['b'] <= a['y'] + 0.5)


def inside(inner, outer, pad=0.6):
    return (inner['x'] >= outer['x'] - pad and inner['y'] >= outer['y'] - pad and
            inner['r'] <= outer['r'] + pad and inner['b'] <= outer['b'] + pad)


def open_friend(br, w, h, lang='ko', state=None):
    state = state if state is not None else {'room': room_state(), 'calls': []}
    ctx, pg = new_ctx(br, 'window.__PICKLE_MINIAPP__ = true;\n' + NO_SW, w, h, mobile=True, dsf=2,
                      routes=[('**/cat-chess/api/**', api_route(state))])
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append('console:' + m.text) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
    pg.evaluate("(l) => setLang(l)", lang); pg.wait_for_timeout(200)
    pg.click('#titlePlay'); pg.wait_for_timeout(300)
    pg.click('#homeNet'); pg.wait_for_timeout(500)
    pg.click('#netCreate'); pg.wait_for_function("() => screen === 'game' && !!NET.code", timeout=8000)
    pg.wait_for_timeout(600)
    return ctx, pg, errs, state


def tap_chip(pg, idx=0, wait=520):
    b = pg.evaluate("(i) => { const e=document.querySelectorAll('#emoteStrip button')[i]; const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }", idx)
    pg.touchscreen.tap(b['x'], b['y'])
    pg.wait_for_timeout(wait)
    return b


def landscape_checks(tag, pg, m, state, shot_prefix, lang='ko', errs=()):
    vw, vh = m['vw'], m['vh']
    R.chk('%s 친구 대전 진입 · 가로 짧은 화면 활성' % tag,
          m['screen'] == 'game' and m['mode'] == 'friend' and pg.evaluate("() => matchMedia('(orientation: landscape) and (max-height: 500px)').matches"), (m['screen'], m['mode']))
    R.chk('%s 페이지 스크롤 0 (문서 높이 = 뷰포트 · 가로 넘침 0 · scrollY 0)' % tag,
          m['docH'] <= vh + 1 and m['docW'] <= vw + 1 and m['scrollY'] == 0, (m['docH'], m['docW'], vw, vh, m['scrollY']))
    R.chk('%s 대사 바 표시 · 안내 줄 표시' % tag,
          m['emoteBar']['vis'] and m['emoteBar']['h'] >= 80 and m['tip']['vis'] and m['tip']['h'] >= 26, (m['emoteBar'], m['tip']))
    # 기둥 차례: 명패2 → 안내 → 대사 바(힌트 줄+그리드) → 조작 버튼, 서로 겹침 0
    so, sm, hud, eb, gb = m['seatOpp'], m['seatMe'], m['hud'], m['emoteBar'], m['gbtns']
    order_ok = (so['b'] <= sm['y'] + 0.5 and sm['b'] <= hud['y'] + 0.5 and hud['b'] <= eb['y'] + 0.5 and eb['b'] <= gb['y'] + 0.5)
    no_ov = not any(overlaps(a, b) for i, a in enumerate([so, sm, hud, eb, gb]) for b in [so, sm, hud, eb, gb][i + 1:])
    R.chk('%s 기둥 차례(상대명패→내명패→차례→대사바→버튼) · 겹침 0' % tag, order_ok and no_ov and gb['b'] <= vh + 0.5, (so, sm, hud, eb, gb))
    R.chk('%s 판이 오른쪽 기둥(대사 바·명패·버튼)과 겹치지 않고 화면 안' % tag,
          m['box']['r'] <= eb['x'] + 0.5 and m['box']['b'] <= vh + 0.5 and m['box']['x'] >= -0.5, (m['box'], eb['x']))
    # 칩 그리드: 2열 · 이모티콘+대사 문구 보임 · 잘림 0 · 가로 넘침 0
    chips = m['chips']
    xs = sorted(set(round(c['x']) for c in chips))
    R.chk('%s 칩 27개 · 2열 그리드(열 2개)' % tag, len(chips) == 27 and len(xs) == 2 and m['emoteCount'] == 27, (len(chips), xs))
    R.chk('%s 모든 칩에 이모티콘+대사 문구가 보이고 글자 잘림 0 · 칩끼리 겹침 0' % tag,
          all(c['vis'] and c['ic'] and len(c['text']) >= 2 and c['fs'] >= 8.5 and c['pos'] == 'static' and not c['clip'] for c in chips)
          and all(chips[i]['y'] < chips[i + 2]['y'] for i in range(len(chips) - 2)) and len(set(c['y'] for c in chips)) == 14,
          [(c['id'], c['text'], c['fs'], c['clip']) for c in chips if c['clip']][:4])
    R.chk('%s 첫 대사 문구가 EMOTE_LIST 한글과 일치(안녕! 반가워 냥 → 잘 부탁해! → 준비됐어! → 냥?)' % tag,
          lang != 'ko' or [c['text'] for c in chips[:4]] == ['안녕! 반가워 냥', '잘 부탁해!', '준비됐어!', '냥?'],
          [c['text'] for c in chips[:4]])
    if lang == 'en':
        R.chk('%s EN 대사 문구 표시(Hi! Nice to meet you · Let’s have fun!)' % tag,
              [c['text'] for c in chips[:2]] == ['Hi! Nice to meet you', 'Let’s have fun!'] and 'Tap a line to pop a speech bubble' in m['tipText'],
              ([c['text'] for c in chips[:2]], m['tipText']))
    else:
        R.chk('%s 안내 줄 문구(💬 누르면 냥이 말풍선이 떠요) 한 줄로 다 보임' % tag,
              m['tipText'] == '💬 누르면 냥이 말풍선이 떠요' and m['tip']['sw'] <= m['tip']['cw'] + 1, (m['tipText'], m['tip']['sw'], m['tip']['cw']))
    R.chk('%s 힌트 줄은 칩 그리드를 가리지 않음 · 그리드 안에 칩이 잘리지 않고 들어감' % tag,
          m['tip']['b'] <= m['strip']['y'] + 0.5 and m['strip']['b'] <= eb['b'] + 0.5, (m['tip'], m['strip'], eb))
    # 가로 스크롤 없음 · 세로로만 스크롤되어 마지막 대사까지 도달
    R.chk('%s 가로 스크롤 0(그리드 폭 = 칩 그리드) · 세로 스크롤 가능' % tag,
          m['strip']['sw'] <= m['strip']['cw'] + 1 and m['strip']['sh'] > m['strip']['ch'], (m['strip']['sw'], m['strip']['cw'], m['strip']['sh'], m['strip']['ch']))
    full = [c for c in chips if c['fullyVisible']]
    need = 8 if vw == 740 else (10 if vw == 844 else 6)
    R.chk('%s 스크롤 없이 바로 보이는 대사 %d개 ≥ %d (자주 쓰는 첫 8개 포함)' % (tag, len(full), need),
          len(full) >= need, len(full))
    R.chk('%s 자주 쓰는 첫 %d개(안녕·잘부탁·준비·냥?·좋은수·날카로워·멋지다·최고야 등)가 모두 스크롤 없이 보임' % (tag, min(need, 8)),
          all(c['fullyVisible'] for c in chips[:min(need, 8)]), [(c['id'], c['fullyVisible']) for c in chips[:8]])
    # 아래로 스크롤 → 마지막 칩까지 보이고 잘림 없음
    pg.evaluate("() => { const s=document.getElementById('emoteStrip'); s.scrollTop = s.scrollHeight; }")
    pg.wait_for_timeout(200)
    m_end = pg.evaluate(MEASURE)
    last = m_end['chips'][-1]
    R.chk('%s 스크롤을 끝까지 내리면 마지막 대사(%s)까지 보이고 잘림 0' % (tag, last['text']),
          last['fullyVisible'] and not last['clip'] and m_end['strip']['st'] > 0, (last, m_end['strip']['st']))
    pg.evaluate("() => { const s=document.getElementById('emoteStrip'); s.scrollTop = 0; }")
    pg.wait_for_timeout(150)
    m = pg.evaluate(MEASURE)

    # ── 내 대사 보내기: 칩 터치 → POST api/room/say stamp id + 말풍선이 힌트 줄 안에만 ──
    first = chips[0]
    R.chk('%s 첫 칩 글자 잘림 없음(이모티콘+문구)' % tag, not first['clip'] and first['vis'], first)
    tap_chip(pg, 0, wait=620)
    says = [c for c in state['calls'] if c[1] == 'api/room/say']
    R.chk('%s 칩 터치 → api/room/say 로 정해진 id(stamp hi)만 전송 (자유 텍스트 0)' % tag,
          len(says) >= 1 and says[-1][2].get('k') == 'stamp' and says[-1][2].get('v') == 'hi'
          and set(says[-1][2].keys()) <= set(['code', 'k', 'v']), says[-1] if says else None)
    m1 = pg.evaluate(MEASURE)
    bm = m1['bubbles']['me']
    R.chk('%s 내 말풍선 표시(안녕! 반가워 냥) · 말풍선 자리(lane) 클래스' % tag,
          (not bm['hidden']) and bm['text'] == ('안녕! 반가워 냥' if lang == 'ko' else 'Hi! Nice to meet you') and 'lane' in (bm['cls'] or ''), bm)
    lane = m1['tip']
    R.chk('%s 내 말풍선이 힌트 줄 안에만(세로 ±3px) · 오른쪽 기둥 안' % tag,
          not bm['hidden'] and bm['x'] >= lane['x'] - 1 and bm['r'] <= lane['r'] + 1 and bm['y'] >= lane['y'] - 3.5 and bm['b'] <= lane['b'] + 3.5,
          (bm, lane))
    R.chk('%s 말풍선이 명패·차례 안내·대사 칩·조작 버튼·체스판을 가리지 않음' % tag,
          all(not overlaps(bm, x) for x in [m1['seatOpp'], m1['seatMe'], m1['hud'], m1['strip'], m1['gbtns'], m1['box']]),
          [(k, bm, m1[k]) for k in ('seatOpp', 'seatMe', 'hud', 'strip', 'gbtns', 'box') if overlaps(bm, m1[k])])
    R.chk('%s 말풍선이 떠 있는 동안 힌트 문구 숨김(quiet)' % tag, m1['tipQuiet'] is True, m1['tipQuiet'])
    pg.screenshot(path=str(SHOTS / (shot_prefix + '-mebubble.png')))

    # ── 친구 대사 수신: 칩(내 말풍선)이 떠 있어도 같은 자리 한 줄 → 겹치지 않고 새 말풍선으로 교체 ──
    pg.evaluate("() => chatPeerIn('stamp', 'cool')")
    pg.wait_for_timeout(520)
    m2 = pg.evaluate(MEASURE)
    bt, bm2 = m2['bubbles']['them'], m2['bubbles']['me']
    R.chk('%s 친구 stamp(cool) 수신 → 친구 말풍선 표시(멋지다!) · 내 말풍선은 내려감(겹침 0)' % tag,
          (not bt['hidden']) and bt['text'] == ('멋지다!' if lang == 'ko' else 'Awesome!') and 'lane' in (bt['cls'] or '') and bm2['hidden'], (bt, bm2))
    lane2 = m2['tip']
    R.chk('%s 친구 말풍선도 힌트 줄 안에만 · 다른 요소와 겹침 0' % tag,
          bt['x'] >= lane2['x'] - 1 and bt['r'] <= lane2['r'] + 1 and bt['y'] >= lane2['y'] - 3.5 and bt['b'] <= lane2['b'] + 3.5
          and all(not overlaps(bt, x) for x in [m2['seatOpp'], m2['seatMe'], m2['hud'], m2['strip'], m2['gbtns'], m2['box']]), (bt, lane2))
    pg.screenshot(path=str(SHOTS / (shot_prefix + '-thembubble.png')))

    # 자유 텍스트·모르는 id 는 말풍선을 바꾸지 못한다
    before = pg.evaluate("() => ({t:document.getElementById('bubbleTx').textContent, h:document.getElementById('bubble').hidden})")
    pg.evaluate("() => { chatPeerIn('text', '<img src=x onerror=window.__xss=1>'); chatPeerIn('stamp', 'not-valid-id'); chatPeerIn('stamp', '안녕 자유문장'); }")
    pg.wait_for_timeout(250)
    after = pg.evaluate("() => ({t:document.getElementById('bubbleTx').textContent, h:document.getElementById('bubble').hidden, xss:window.__xss||0, imgs:document.querySelectorAll('#bubble img').length})")
    R.chk('%s 자유 텍스트·모르는 id 수신은 무시(말풍선 그대로 · 주입 0)' % tag,
          after['t'] == before['t'] and after['h'] == before['h'] and after['xss'] == 0 and after['imgs'] == 0, (before, after))

    # 3.8초 뒤 말풍선 자동 소멸 · 힌트 문구 복귀
    pg.wait_for_timeout(3900)
    m3 = pg.evaluate(MEASURE)
    R.chk('%s 3.8초 뒤 말풍선 자동 소멸 · 힌트 문구 다시 보임' % tag,
          m3['bubbles']['them']['hidden'] and m3['bubbles']['me']['hidden'] and m3['tipQuiet'] is False, (m3['bubbles'], m3['tipQuiet']))
    R.chk('%s 자유 텍스트 입력칸 0 (어린이 정책 · EMOTE_LIST %d개 id 구조 유지)' % (tag, m['emoteCount']),
          m3['freeInputs'] == 0 and m3['emoteCount'] == 27 and [c['id'] for c in m3['chips']] == m3['emoteIds'],
          (m3['freeInputs'], m3['emoteCount']))
    R.chk('%s 페이지 오류 0' % tag, not errs, errs[:3])


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)

        # ── 1. 가로 친구 대전: 740×360 · 844×390 · 568×320 (KO) ──
        for (w, h, need, bsz) in [(740, 360, 8, 280), (844, 390, 10, 310), (568, 320, 6, 240)]:
            tag = '%d×%d' % (w, h)
            ctx, pg, errs, state = open_friend(br, w, h, 'ko')
            m = pg.evaluate(MEASURE)
            R.chk('%s 판 크기 %dpx 유지 · 64칸 전부 뷰포트' % (tag, bsz),
                  round(m['board']['w']) == bsz and round(m['board']['h']) == bsz and
                  pg.evaluate("() => [...document.querySelectorAll('#board .sq')].filter(e=>{const r=e.getBoundingClientRect(); return r.left>=-0.5&&r.top>=-0.5&&r.right<=innerWidth+0.5&&r.bottom<=innerHeight+0.5;}).length") == 64,
                  m['board'])
            pg.screenshot(path=str(SHOTS / ('v47-%s-friend-ko.png' % tag.replace('×', 'x'))))
            landscape_checks(tag, pg, m, state, 'v47-%s-friend-ko' % tag.replace('×', 'x'), 'ko', errs)
            ctx.close()

        # ── 2. 가로 친구 대전 EN (740×360) ──
        ctx, pg, errs, state = open_friend(br, 740, 360, 'en')
        m = pg.evaluate(MEASURE)
        pg.screenshot(path=str(SHOTS / 'v47-740x360-friend-en.png'))
        landscape_checks('740×360 EN', pg, m, state, 'v47-740x360-friend-en', 'en', errs)
        ctx.close()

        # ── 3. 세로 390×844 친구 대전: 기존 한 줄 가로 스트립·말풍선 자리 보존 ──
        ctx, pg, errs, state = open_friend(br, 390, 844, 'ko')
        m = pg.evaluate(MEASURE)
        R.chk('390×844 세로: 친구 대사 바 표시 · 힌트 줄 숨김 · 기존 한 줄 가로 스트립 유지',
              m['emoteBar']['vis'] and (not m['tip']['vis']) and m['strip']['sw'] > m['strip']['cw'] and
              len(set(round(c['y']) for c in m['chips'])) == 1 and m['emoteBar']['h'] <= 60, (m['emoteBar'], m['tip'], m['strip']))
        R.chk('390×844 세로: 페이지 스크롤 0 · 가로 넘침 0', m['docH'] <= 844 + 1 and m['docW'] <= 390 + 1, (m['docH'], m['docW']))
        tap_chip(pg, 0, wait=520)
        m1 = pg.evaluate(MEASURE)
        bm = m1['bubbles']['me']
        R.chk('390×844 세로: 칩 터치 → 내 말풍선이 내 명패 아래·대사 바 위(기존 자리 · lane 클래스 아님)',
              (not bm['hidden']) and bm['text'] == '안녕! 반가워 냥' and 'lane' not in (bm['cls'] or '') and
              bm['y'] >= m1['seatMe']['b'] - 0.5 and bm['b'] <= m1['emoteBar']['y'] + 0.5, (bm, m1['seatMe'], m1['emoteBar']))
        pg.evaluate("() => chatPeerIn('stamp', 'cool')")
        pg.wait_for_timeout(520)
        m2 = pg.evaluate(MEASURE)
        bt, bm2 = m2['bubbles']['them'], m2['bubbles']['me']
        R.chk('390×844 세로: 친구 말풍선은 상대 명패 위(기존 자리) · 내 말풍선과 동시에 떠도 겹침 0',
              (not bt['hidden']) and bt['text'] == '멋지다!' and bt['b'] <= m2['seatOpp']['y'] + 0.5 and (not bm2['hidden']) and not overlaps(bt, bm2),
              (bt, bm2, m2['seatOpp']))
        pg.screenshot(path=str(SHOTS / 'v47-390x844-friend-portrait.png'))
        R.chk('390×844 세로: 페이지 오류 0', not errs, errs[:2])
        ctx.close()

        # ── 4. 일반 2인·AI 대전 가로(740×360): 대사 바·힌트 줄 숨김 · 기존 배치 보존 ──
        for mode in ('2p', 'ai'):
            ctx, pg = new_ctx(br, NO_SW, 740, 360, mobile=True, dsf=2)
            e = []
            pg.on('pageerror', lambda x: e.append(str(x)))
            pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(500)
            pg.evaluate("() => { setLang('ko'); }"); pg.wait_for_timeout(200)
            pg.evaluate("(m) => quickStart(m)", mode); pg.wait_for_timeout(600)
            m = pg.evaluate(MEASURE)
            R.chk('가로 740×360 %s: 대사 바·힌트 줄 숨김 · 문서 스크롤 0 · 판 280px · 조작 버튼 화면 안' % mode,
                  (not m['emoteBar']['vis']) and (not m['tip']['vis']) and m['docH'] <= 360 + 1 and round(m['board']['w']) == 280
                  and m['gbtns']['b'] <= 360 + 0.5 and m['gbtns']['y'] >= m['hud']['b'] - 0.5, (m['emoteBar']['vis'], m['tip']['vis'], m['board'], m['gbtns']))
            pg.evaluate("() => seatBubbleShow('me', emoteById('hi'))"); pg.wait_for_timeout(300)
            m2 = pg.evaluate(MEASURE)
            bm = m2['bubbles']['me']
            R.chk('가로 740×360 %s: 말풍선은 lane 없이 기존 방식으로 뜨고 오류 0' % mode,
                  (not bm['hidden']) and 'lane' not in (bm['cls'] or '') and not e, (bm, e[:2]))
            if mode == '2p':
                pg.screenshot(path=str(SHOTS / 'v47-740x360-2p-landscape.png'))
            ctx.close()

        # ── 5. 소스 표식(공개본 🧪 0 · sw v47 · ver v47) ──
        import pathlib
        src = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html').read_text(encoding='utf-8')
        sw = pathlib.Path('/workspace/work/happystudy/cat-chess/sw.js').read_text(encoding='utf-8')
        R.chk('공개본 🧪 0건 · sw.js 캐시 cat-chess-v50 · index ver v47',
              src.count('🧪') == 0 and "const CACHE = 'cat-chess-v50';" in sw and "ver: 'v50'" in src and 'cat-chess-v46' not in sw,
              (src.count('🧪'), "cat-chess-v50" in sw))
        R.chk('v47 기능 표식(그리드·힌트 줄·말풍선 자리) 존재 · 자유 입력 없는 EMOTE_LIST 그대로',
              'grid-template-columns:repeat(2,minmax(0,1fr))' in src and 'id="emoteTip"' in src and 'seatTipSync' in src and
              "var EMOTE_LIST = [" in src and 'bubble them up' in src, '')
        br.close()

    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
