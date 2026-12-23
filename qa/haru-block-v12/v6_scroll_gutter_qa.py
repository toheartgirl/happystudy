# -*- coding: utf-8 -*-
"""하루 블록 v6(v2.4, haru-block-v12) — 오른쪽 스크롤 전용 여백(gutter) · ⠿ 그립 분리 검증.
1. 정적 파일(CACHE haru-block-v12 · HB.version 2.10 · 우측 margin 32px · tl-foot 그립)
2. 390×844 배치: 블록 오른쪽 끝 ~ 화면 끝 48px 여백 · 그립이 footer 안쪽(오른쪽 4px 인셋) · 21블록 잘림 0
3. 390×844 실제 터치(CDP) 드래그: x=width-8/-16/-24/-32/-40 여백과 카드 안쪽 오른편에서 '스크롤만' · 시간 변경 0 · 블록 이동 0
4. ⠿ 그립 터치 이동 · ▲ 시작 터치 · ⇕ 길이 터치 정상 동작(후 되돌리기 원상복구)
5. 320×568 좁은 화면: 여백 48px · 잘림 0 · 여백 터치 스크롤 정상 · 그립 이동 정상
6. 740×360 가로 화면: 레이아웃·여백·터치 스크롤 정상
7. 여백 스크롤 후에도 블록 탭(편집 시트) 정상 · 가로 넘침 0 · 콘솔 오류 0
"""
import sys, json, time, datetime, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
APP = pathlib.Path('/workspace/work/happystudy/haru-block')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)


def wait_ready(pg):
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(240)


def goto_fixed(br, w=390, h=844, hh=9, mi=30, dsf=1, color='light'):
    ctx, pg, errs = new_page(br, width=w, height=h, dsf=dsf, color_scheme=color, mobile=True)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, hh, mi, 0, tzinfo=KST))
    goto_retry(pg, URL)
    wait_ready(pg)
    return ctx, pg, errs


def go_bar(pg):
    pg.click('#viewSeg [data-view="bar"]')
    pg.wait_for_timeout(620)


def no_x(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1 && document.body.scrollWidth <= window.innerWidth + 1")


def arm_hits(pg):
    pg.evaluate("""() => {
      window.__hits = [];
      if (!window.__hbHitInst) {
        window.__hbHitInst = true;
        document.addEventListener('pointerdown', function (e) {
          var t = e.target;
          var h = t && t.closest ? t.closest('.tl-top-handle,.tl-move-handle,.len-handle') : null;
          var b = t && t.closest ? t.closest('.tl-block') : null;
          window.__hits.push({handle: h ? h.className : null, inBlock: !!b,
            cls: (t && typeof t.className === 'string' && t.className) || (t && t.tagName) || ''});
        }, true);
      }
    }""")


def clear_hits(pg):
    pg.evaluate('window.__hits = []')


def swipe(cdp, pg, x, y0, y1, steps=10, per=16, settle=380):
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': float(x), 'y': float(y0), 'id': 1}]})
    for i in range(1, steps + 1):
        y = y0 + (y1 - y0) * i / steps
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': float(x), 'y': float(y), 'id': 1}]})
        pg.wait_for_timeout(per)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    pg.wait_for_timeout(settle)


def snap(pg):
    return pg.evaluate("""() => ({
      y: window.scrollY,
      sched: JSON.stringify(HB.getSched()),
      undo: HB.undoCount(),
      moving: document.querySelectorAll('.tl-block.moving,.tl-block.resizing').length,
      ghost: document.querySelector('#dragGhost').classList.contains('show'),
      toast: document.querySelector('#toast.show') ? document.querySelector('#toastMsg').textContent.trim() : '',
      modal: !!document.querySelector('#modalRoot .sheet'),
      hits: window.__hits || []
    })""")


def block_rect(pg, title):
    return pg.evaluate("""(t) => {
      const all = [...document.querySelectorAll('.tl-block')];
      const b = all.find(e => e.querySelector('.tl-title').textContent.trim() === t) || all.find(e => e.querySelector('.tl-title').textContent.includes(t));
      if (!b) return null;
      const r0 = b.getBoundingClientRect();
      const cy = Math.max(130, Math.min(innerHeight - 120, innerHeight / 2));
      window.scrollTo(0, Math.max(0, window.scrollY + (r0.top + r0.height / 2) - cy));
      const r = b.getBoundingClientRect();
      const m = b.querySelector('.tl-move-handle').getBoundingClientRect();
      const l = b.querySelector('.len-handle').getBoundingClientRect();
      const tp = b.querySelector('.tl-top-handle').getBoundingClientRect();
      return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, h: r.height,
        grip: {x: m.left + m.width / 2, y: m.top + m.height / 2, left: m.left, right: m.right, top: m.top, bottom: m.bottom, w: m.width, h: m.height},
        len: {x: l.left + l.width / 2, y: l.top + l.height / 2, top: l.top, bottom: l.bottom, w: l.width, h: l.height},
        topH: {x: tp.left + tp.width / 2, y: tp.top + tp.height / 2, top: tp.top, bottom: tp.bottom, w: tp.width, h: tp.height},
        iw: innerWidth, ih: innerHeight};
    }""", title)


def scroll_center_title(pg, title):
    pg.evaluate("""(t) => {
      const all = [...document.querySelectorAll('.tl-block')];
      const b = all.find(e => e.querySelector('.tl-title').textContent.trim() === t) || all.find(e => e.querySelector('.tl-title').textContent.includes(t));
      if (!b) return;
      const r0 = b.getBoundingClientRect();
      const cy = Math.max(130, Math.min(innerHeight - 120, innerHeight / 2));
      window.scrollTo(0, Math.max(0, window.scrollY + (r0.top + r0.height / 2) - cy));
    }""", title)
    pg.wait_for_timeout(220)


def audit_blocks(pg):
    """모든 .tl-block을 화면 중앙에 놓고 여백·그립·인셋·잘림·우측 여백 히트를 측정."""
    n = pg.eval_on_selector_all('.tl-block', 'els => els.length')
    out = []
    for i in range(n):
        pg.evaluate("""(i) => {
          const b = document.querySelectorAll('.tl-block')[i];
          const r = b.getBoundingClientRect();
          const cy = Math.max(130, Math.min(innerHeight - 120, innerHeight / 2));
          window.scrollTo(0, Math.max(0, window.scrollY + (r.top + r.height / 2) - cy));
        }""", i)
        pg.wait_for_timeout(40)
        out.append(pg.evaluate("""(i) => {
          const b = document.querySelectorAll('.tl-block')[i];
          const r = b.getBoundingClientRect();
          const m = b.querySelector('.tl-move-handle').getBoundingClientRect();
          const l = b.querySelector('.len-handle').getBoundingClientRect();
          const tp = b.querySelector('.tl-top-handle').getBoundingClientRect();
          const info = b.querySelector('.tl-info'); const ir = info.getBoundingClientRect();
          const tEl = b.querySelector('.tl-title'), lEl = b.querySelector('.tl-line2');
          const isLong = b.classList.contains('long-title');
          const titleClip = isLong ? (tEl.scrollHeight > tEl.clientHeight + 1) : (tEl.scrollWidth > tEl.clientWidth + 1);
          const lineClip = lEl.scrollWidth > lEl.clientWidth + 1;
          const infoOverflow = info.scrollHeight > info.clientHeight + 1;
          const nt = b.querySelector('.tl-now-tag'); let nowTagOverlap = false;
          if (nt) { const nr = nt.getBoundingClientRect(); const sp = b.querySelector('.tl-top-handle span').getBoundingClientRect();
            nowTagOverlap = !(nr.right <= sp.left || nr.left >= sp.right || nr.bottom <= sp.top || nr.top >= sp.bottom); }
          const vw = innerWidth, vh = innerHeight;
          const cy = Math.max(130, Math.min(vh - 90, r.top + r.height / 2));
          const xs = [vw - 8, vw - 16, vw - 24, vw - 32, vw - 40];
          const gutterHits = xs.map(function (x) {
            const e = document.elementFromPoint(x, cy);
            const bb = e && e.closest ? e.closest('.tl-block') : null;
            const hh = e && e.closest ? e.closest('.tl-top-handle,.tl-move-handle,.len-handle') : null;
            return {x: x, inBlock: !!bb, handle: hh ? hh.className : null, el: e ? ((typeof e.className === 'string' && e.className) || e.tagName) : null};
          });
          const gEl = document.elementFromPoint(m.left + m.width / 2, m.top + m.height / 2);
          const gripHit = !!(gEl && gEl.closest && gEl.closest('.tl-move-handle') === b.querySelector('.tl-move-handle'));
          const tlR = document.querySelector('#tl').getBoundingClientRect();
          return {
            i: i, title: b.querySelector('.tl-title').textContent.trim(), cls: b.className,
            left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), h: Math.round(r.height),
            width: Math.round(r.width), gutter: vw - Math.round(r.right), tlRight: Math.round(tlR.right),
            short: b.classList.contains('short'), infoW: Math.round(ir.width), infoH: Math.round(ir.height),
            titleClip: titleClip, lineClip: lineClip, infoOverflow: infoOverflow, nowTagOverlap: nowTagOverlap,
            grip: {w: Math.round(m.width), h: Math.round(m.height), left: Math.round(m.left), right: Math.round(m.right), top: Math.round(m.top), bottom: Math.round(m.bottom),
              inset: Math.round(r.right - m.right), belowInfo: m.top >= ir.bottom - 1, inBlock: m.left >= r.left - 0.5 && m.right <= r.right + 0.5 && m.bottom <= r.bottom + 0.5},
            len: {w: Math.round(l.width), h: Math.round(l.height), top: Math.round(l.top), bottom: Math.round(l.bottom), right: Math.round(l.right)},
            topH: {w: Math.round(tp.width), h: Math.round(tp.height), top: Math.round(tp.top)},
            gripHit: gripHit, gutterHits: gutterHits,
            inX: r.left >= -1 && r.right <= vw + 1
          };
        }""", i))
    return out


def touch_scroll_case(br, w, h, xmode, direction, title='방 정리', y_off=0):
    """새 페이지에서 지정 x(여백/카드 안쪽)를 실제 터치로 세로 드래그."""
    ctx, pg, errs = goto_fixed(br, w, h, 9, 30, dsf=1)
    go_bar(pg)
    pg.evaluate('window.scrollTo(0, 640)'); pg.wait_for_timeout(180)
    # 화면 안에 블록이 있는 y대 선택
    r = block_rect(pg, title)
    pg.wait_for_timeout(120)
    r = block_rect(pg, title)
    y0 = max(130, min(h - 120, r['top'] + r['h'] / 2 + y_off))
    if xmode == 'gutter':
        x = w - 16 if w <= 390 else r['right'] + 16
    elif xmode == 'gutter-8':
        x = w - 8
    elif xmode == 'gutter-24':
        x = w - 24
    elif xmode == 'gutter-32':
        x = w - 32
    elif xmode == 'gutter-40':
        x = w - 40
    elif xmode == 'card-right':
        x = r['right'] - 14
    elif xmode == 'gutter-inside':
        x = r['right'] + 16
    else:
        x = w - 16
    arm_hits(pg); clear_hits(pg)
    s0 = snap(pg)
    cdp = ctx.new_cdp_session(pg)
    dist = 150 if h >= 500 else 80
    dy = -dist if direction == 'down' else dist
    swipe(cdp, pg, x, y0, y0 + dy)
    s1 = snap(pg)
    res = {'x': x, 'y0': y0, 'dy': dy, 'delta': s1['y'] - s0['y'], 'same': s1['sched'] == s0['sched'], 'undo0': s0['undo'], 'undo1': s1['undo'],
           'moving': s1['moving'], 'ghost': s1['ghost'], 'toast': s1['toast'], 'modal': s1['modal'], 'hits': s1['hits'], 'errs': errs[:3]}
    ctx.close()
    return res


with sync_playwright() as pw:
    br = launch(pw)

    # ═══════════ 1. 정적 파일 ═══════════
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    R.ok('1.01 sw.js: CACHE haru-block-v12 · 네트워크 우선 2초 · no-store 유지', "const CACHE = 'haru-block-v12'" in sw and 'NET_TIMEOUT = 2000' in sw and "cache: 'no-store'" in sw and 'function networkFirst' in sw)
    R.ok('1.02 app.js: HB.version 2.10 · tl-foot 안에 ⇕ 길이 다음 ⠿ 그립 버튼', "version: '2.10'" in appjs and 'class=\"tl-foot\"' in appjs and appjs.index("class=\"len-handle\"") < appjs.index("class=\"tl-move-handle\"") and 'class=\"tl-move-handle\"' in appjs)
    R.ok('1.03 index.html: .tl 오른쪽 32px 여백(margin-right:32px) · 블록 1열 그리드(minmax(0,1fr)) · 옛 38px 오른쪽 열 제거', '.tl{position:relative;margin-top:6px;margin-right:32px}' in html and 'grid-template-columns:minmax(0,1fr);grid-template-rows:20px minmax(0,1fr) 30px' in html and 'grid-template-columns:minmax(0,1fr) 38px' not in html)
    R.ok('1.04 index.html: .tl-foot(플렉스 footer) · .tl-move-handle 안쪽 50px 그립 버튼(인셋·둥근 점선 테두리·touch-action:none) · .len-handle flex:1', '.tl-foot{grid-column:1;grid-row:3;display:flex;' in html and '.tl-move-handle{position:relative;z-index:8;flex:none;width:50px;margin:1px 3px 1px 0;' in html and '.len-handle{position:relative;z-index:8;flex:1;' in html)
    R.ok('1.05 index.html: 카드·정보 영역은 touch-action:pan-y · 옛 세로 기둥 그립(grid-column:2;grid-row:1 / span 2) 제거', '.tl-block{' in html and 'touch-action:pan-y' in html and 'grid-column:2;grid-row:1 / span 2' not in html and 'border-left:1.5px dashed' not in html)

    # ═══════════ 2. 390×844 배치 ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=1)
    go_bar(pg)
    R.ok('2.01 막대 보기: 21블록 · 손잡이 3종 21개씩 · 힌트 그대로 “▲ 시작 · ⠿ 이동 · ⇕ 길이”', pg.eval_on_selector_all('.tl-block', 'e=>e.length') == 21 and pg.eval_on_selector_all('.tl-top-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e=>e.length') == 21 and pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이', pg.inner_text('.bar-hint'))
    tl = pg.evaluate("""() => { const tl=document.querySelector('#tl').getBoundingClientRect(); const blocks=[...document.querySelectorAll('.tl-block')]; const ts=[...document.querySelectorAll('.tl-block')].map(b=>{const r=b.getBoundingClientRect(); return {g:Math.round(innerWidth-r.right), r:Math.round(r.right)};});
      return {tlLeft:Math.round(tl.left), tlRight:Math.round(tl.right), tlW:Math.round(tl.width), vw:innerWidth, gutters:ts.map(x=>x.g), rights:ts.map(x=>x.r)}; }""")
    R.ok('2.02 #tl 오른쪽 끝 = 화면 - 48px (여백 32+기본 16) · 21블록 모두 블록 오른쪽↔화면 끝 여백 48px (≥44)', tl['vw'] - tl['tlRight'] == 48 and min(tl['gutters']) == 48 and max(tl['gutters']) == 48 and all(r == tl['tlRight'] for r in tl['rights']), tl)
    A = audit_blocks(pg)
    R.ok('2.03 390×844 21블록: 제목·시간·태그 잘림/넘침 0 · NOW 배지 겹침 0 · 화면 안', len(A) == 21 and not [a for a in A if a['titleClip'] or a['lineClip'] or a['infoOverflow'] or a['nowTagOverlap'] or not a['inX']], [a['title'] for a in A if a['titleClip'] or a['lineClip'] or a['infoOverflow'] or a['nowTagOverlap'] or not a['inX']][:3])
    gbad = [a for a in A if not (a['grip']['w'] == 50 and a['grip']['inset'] >= 3 and a['grip']['belowInfo'] and a['grip']['inBlock'] and a['grip']['h'] <= 30)]
    R.ok('2.04 ⠿ 그립: 21블록 모두 50px 버튼 · 블록 오른쪽 끝에서 4px 인셋(끝까지 안 닿음) · info 줄 아래 footer 안(높이 25~27px, 세로 기둥 아님)', not gbad, gbad[:2])
    R.ok('2.05 ⠿ 그립은 footer 한 줄 — ⇕ 길이와 같은 행(위상 차 ≤2px), 길이 손잡이는 footer 왼쪽 나머지 폭', all(abs(a['len']['top'] - a['grip']['top']) <= 2 for a in A) and all(a['len']['right'] <= a['grip']['left'] + 1 for a in A), [(a['len']['top'], a['grip']['top'], a['len']['right'], a['grip']['left']) for a in A[:3]])
    R.ok('2.06 그립 중심 elementFromPoint = 해당 블록 ⠿ 버튼 (21블록)', all(a['gripHit'] for a in A), [a['title'] for a in A if not a['gripHit']][:3])
    gh = [h for a in A for h in a['gutterHits']]
    R.ok('2.07 오른쪽 여백(x=width-8/-16/-24/-32/-40) 21블록 105지점 모두 블록 밖 · 손잡이 아님(터치 판정 0)', len(gh) == 105 and not [h for h in gh if h['inBlock'] or h['handle']], [h for h in gh if h['inBlock'] or h['handle']][:4])
    ta = pg.evaluate("""() => ({block:getComputedStyle(document.querySelector('.tl-block')).touchAction, info:getComputedStyle(document.querySelector('.tl-info')).touchAction, grip:getComputedStyle(document.querySelector('.tl-move-handle')).touchAction, top:getComputedStyle(document.querySelector('.tl-top-handle')).touchAction, len:getComputedStyle(document.querySelector('.len-handle')).touchAction, tl:getComputedStyle(document.querySelector('#tl')).touchAction, body:getComputedStyle(document.querySelector('#schedBody')).touchAction})""")
    R.ok('2.08 터치 액션 실측: .tl-block=pan-y · .tl-info=pan-y · 그립·손잡이=none · #tl·#schedBody=auto(여백 스크롤 허용)', ta['block'] == 'pan-y' and ta['info'] == 'pan-y' and ta['grip'] == 'none' and ta['top'] == 'none' and ta['len'] == 'none' and ta['tl'] in ('auto', 'pan-y') and ta['body'] in ('auto', 'pan-y'), ta)
    R.ok('2.09 390×844 가로 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    # 390 대표 스크린샷(사용자 스크린샷과 같은 저녁 구간 + 진행 중 블록)
    # 390 대표 스크린샷(사용자 스크린샷과 같은 저녁 구간 + 진행 중 블록)
    pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(120)
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e=>e.querySelector('.tl-title').textContent.includes('오늘 일기')); if(b) b.scrollIntoView({block:'start'}); window.scrollBy(0,-110); }""")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / 'v6-01-bar-gutter-evening-390.png'))
    pg.evaluate("() => { const b=document.querySelector('.tl-block.now'); if(b) b.scrollIntoView({block:'center'}); }")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / 'v6-02-bar-gutter-now-390.png'))
    ctx.close()

    # ═══════════ 3. 390×844 실제 터치 스크롤 (여백·카드 오른편) ═══════════
    r16 = touch_scroll_case(br, 390, 844, 'gutter', 'down')
    R.ok('3.01 [터치] x=374(width-16) 세로 스크롤: scrollY +%d(≥80) · 시간 변경 0 · 블록 이동 0 · undo 0 · pointerdown 0건이 손잡이' % r16['delta'], r16['delta'] >= 80 and r16['same'] and r16['undo1'] == 0 and r16['moving'] == 0 and not r16['ghost'] and len(r16['hits']) >= 1 and all((not h['handle']) and (not h['inBlock']) for h in r16['hits']), (r16['delta'], r16['same'], r16['undo1'], r16['hits'][:3]))
    r24 = touch_scroll_case(br, 390, 844, 'gutter-24', 'up')
    R.ok('3.02 [터치] x=366(width-24) 반대 방향 스크롤: scrollY %d(≤-80) · 시간 변경 0 · 손잡이 판정 0' % r24['delta'], r24['delta'] <= -80 and r24['same'] and r24['undo1'] == 0 and r24['moving'] == 0 and all((not h['handle']) and (not h['inBlock']) for h in r24['hits']), (r24['delta'], r24['same'], r24['hits'][:3]))
    r32 = touch_scroll_case(br, 390, 844, 'gutter-32', 'down')
    R.ok('3.03 [터치] x=358(width-32) 세로 스크롤 +%d · 시간 변경 0 · 손잡이 판정 0' % r32['delta'], r32['delta'] >= 80 and r32['same'] and r32['undo1'] == 0 and r32['moving'] == 0 and all((not h['handle']) and (not h['inBlock']) for h in r32['hits']), (r32['delta'], r32['same'], r32['hits'][:3]))
    r40 = touch_scroll_case(br, 390, 844, 'gutter-40', 'down')
    R.ok('3.04 [터치] x=350(width-40, 블록 끝 8px 바깥) 세로 스크롤 +%d · 시간 변경 0 · 손잡이 판정 0(터치 보정으로 info에 닿아도 이동·시간조절 없음)' % r40['delta'], r40['delta'] >= 80 and r40['same'] and r40['undo1'] == 0 and r40['moving'] == 0 and all(not h['handle'] for h in r40['hits']), (r40['delta'], r40['same'], r40['hits'][:3]))
    r8 = touch_scroll_case(br, 390, 844, 'gutter-8', 'down')
    R.ok('3.05 [터치] x=382(width-8, 화면 맨 끝) 세로 스크롤 +%d · 시간 변경 0 · 손잡이 판정 0' % r8['delta'], r8['delta'] >= 80 and r8['same'] and r8['undo1'] == 0 and r8['moving'] == 0 and all((not h['handle']) and (not h['inBlock']) for h in r8['hits']), (r8['delta'], r8['same'], r8['hits'][:3]))
    rc = touch_scroll_case(br, 390, 844, 'card-right', 'down')
    R.ok('3.06 [터치] 카드 안쪽 오른편(info 줄, 블록 끝 14px 안): 스크롤 +%d · 시간 변경 0 · 편집 시트 안 열림 · pointerdown은 .tl-info(손잡이 아님)' % rc['delta'], rc['delta'] >= 80 and rc['same'] and rc['undo1'] == 0 and rc['moving'] == 0 and not rc['modal'] and len(rc['hits']) >= 1 and all(not h['handle'] for h in rc['hits']) and any(h['inBlock'] for h in rc['hits']), (rc['delta'], rc['same'], rc['modal'], rc['hits'][:3]))

    # ═══════════ 4. 손잡이 터치 동작 (⠿ 이동 · ▲ 시작 · ⇕ 길이) ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=1)
    go_bar(pg)
    cdp = ctx.new_cdp_session(pg)
    base0 = pg.evaluate('HB.getSched()')

    # 4.01 ⠿ 그립 터치 이동
    scroll_center_title(pg, '방 정리')
    gr = block_rect(pg, '방 정리')
    arm_hits(pg); clear_hits(pg)
    swipe(cdp, pg, gr['grip']['x'], gr['grip']['y'], gr['grip']['y'] - 60)
    st = pg.evaluate("""() => { const b=HB.getSched().find(z=>z.title.includes('방 정리')); return {start:b.start, dur:b.dur, undo:HB.undoCount(), toast:document.querySelector('#toast.show')?document.querySelector('#toastMsg').textContent.trim():'', moving:document.querySelectorAll('.tl-block.moving').length, hits:window.__hits}; }""")
    R.ok('4.01 ⠿ 그립 직접 터치 드래그(위로 60px): 방 정리 시작 08:10→%s 이전 · undo 1 · 토스트 “블록을 옮겼어요” · pointerdown=⠿ 버튼' % st['start'], st['start'] < 490 and st['undo'] == 1 and '블록을 옮겼어요' in st['toast'] and st['moving'] == 0 and any(h['handle'] == 'tl-move-handle' for h in st['hits']), st)
    pg.click('#undoBtn'); pg.wait_for_timeout(420)
    R.ok('4.02 ↩️ 되돌리기 → 시간표 원상복구 · undo 0', pg.evaluate('HB.undoCount()') == 0 and pg.evaluate('HB.getSched()') == base0, '')

    # 4.03 ▲ 시작 터치 드래그(아래 30px → 시작 늦춤, 끝 시각 고정)
    scroll_center_title(pg, '연산 워밍업')
    rb = block_rect(pg, '연산 워밍업')
    arm_hits(pg); clear_hits(pg)
    swipe(cdp, pg, rb['topH']['x'], rb['topH']['y'], rb['topH']['y'] + 30)
    st2 = pg.evaluate("""() => { const b=HB.getSched().find(z=>z.title==='연산 워밍업'); return {start:b.start, dur:b.dur, end:b.start+b.dur, undo:HB.undoCount(), toast:document.querySelector('#toast.show')?document.querySelector('#toastMsg').textContent.trim():'', hits:window.__hits}; }""")
    R.ok('4.03 ▲ 시작 직접 터치 드래그(아래 30px): 연산 워밍업 시작 08:25→%s(지연) · 끝 09:05 고정 · 길이 %d분 · undo 1 · “시작 시간을 바꿨어요”' % (st2['start'], st2['dur']), st2['start'] > 505 and st2['end'] == 545 and st2['dur'] < 40 and st2['undo'] == 1 and '시작 시간을 바꿨어요' in st2['toast'] and any(h['handle'] == 'tl-top-handle' for h in st2['hits']), st2)
    pg.click('#undoBtn'); pg.wait_for_timeout(420)
    R.ok('4.04 ↩️ 되돌리기 → 원상복구(연산 08:25 40분) · undo 0', pg.evaluate('HB.undoCount()') == 0 and pg.evaluate("HB.getSched().find(z=>z.title==='연산 워밍업').start") == 505 and pg.evaluate("HB.getSched().find(z=>z.title==='연산 워밍업').dur") == 40, '')

    # 4.05 ⇕ 길이 터치 드래그(아래 45px → 길이 늘림)
    scroll_center_title(pg, '연산 워밍업')
    rl = block_rect(pg, '연산 워밍업')
    arm_hits(pg); clear_hits(pg)
    swipe(cdp, pg, rl['len']['x'], rl['len']['y'], rl['len']['y'] + 45)
    st3 = pg.evaluate("""() => { const b=HB.getSched().find(z=>z.title==='연산 워밍업'); return {start:b.start, dur:b.dur, undo:HB.undoCount(), toast:document.querySelector('#toast.show')?document.querySelector('#toastMsg').textContent.trim():'', hits:window.__hits}; }""")
    R.ok('4.05 ⇕ 길이 직접 터치 드래그(아래 45px): 연산 워밍업 40분→%d분(늘어남) · undo 1 · “길이를 바꿨어요” · pointerdown=.len-handle' % st3['dur'], st3['dur'] > 40 and st3['undo'] == 1 and '길이를 바꿨어요' in st3['toast'] and any(h['handle'] == 'len-handle' for h in st3['hits']), st3)
    pg.click('#undoBtn'); pg.wait_for_timeout(420)
    R.ok('4.06 ↩️ 되돌리기 → 연산 워밍업 40분 원상복구 · undo 0 · 콘솔 오류 0', pg.evaluate('HB.undoCount()') == 0 and pg.evaluate("HB.getSched().find(z=>z.title==='연산 워밍업').dur") == 40 and len(errs) == 0, errs[:3])
    ctx.close()

    # ═══════════ 5. 320×568 좁은 화면 ═══════════
    ctx, pg, errs = goto_fixed(br, 320, 568, 9, 30, dsf=1)
    go_bar(pg)
    A320 = audit_blocks(pg)
    g320 = [a['gutter'] for a in A320]
    R.ok('5.01 320×568: 21블록 여백 48px(≥44) · 가로 넘침 0 · 블록 화면 안', len(A320) == 21 and min(g320) == 48 and max(g320) == 48 and no_x(pg) and all(a['inX'] for a in A320), (min(g320), max(g320)))
    R.ok('5.02 320×568: 21블록 제목·시간·태그 잘림/넘침 0 · NOW 배지 겹침 0', not [a for a in A320 if a['titleClip'] or a['lineClip'] or a['infoOverflow'] or a['nowTagOverlap']], [a['title'] for a in A320 if a['titleClip'] or a['lineClip'] or a['infoOverflow'] or a['nowTagOverlap']][:3])
    bad320 = [{'t': a['title'], 'grip': a['grip'], 'hit': a['gripHit'], 'g': a['gutter'], 'gh': [h for h in a['gutterHits'] if h['inBlock'] or h['handle']][:1]} for a in A320 if not (a['grip']['w'] == 50 and a['grip']['inset'] >= 3 and a['grip']['belowInfo'] and a['gripHit']) or any(h['inBlock'] or h['handle'] for h in a['gutterHits'])]
    R.ok('5.03 320×568: 그립 50px · 인셋 4px · footer 안 · 그립 히트 21/21 · 여백 105지점 블록 밖', not bad320, bad320[:2])
    pg.evaluate("() => { const b=document.querySelector('.tl-block.now'); if(b) b.scrollIntoView({block:'center'}); }"); pg.wait_for_timeout(260)
    pg.screenshot(path=str(SHOTS / 'v6-03-bar-gutter-now-320.png'))
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e=>e.querySelector('.tl-title').textContent.includes('오늘 일기')); if(b) b.scrollIntoView({block:'start'}); window.scrollBy(0,-90); }"""); pg.wait_for_timeout(260)
    pg.screenshot(path=str(SHOTS / 'v6-04-bar-gutter-evening-320.png'))
    R.ok('5.04 320×568 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()
    t320 = touch_scroll_case(br, 320, 568, 'gutter', 'down')
    R.ok('5.05 [터치 320] x=304(width-16) 세로 스크롤 +%d(≥80) · 시간 변경 0 · 손잡이 판정 0' % t320['delta'], t320['delta'] >= 80 and t320['same'] and t320['undo1'] == 0 and t320['moving'] == 0 and all((not h['handle']) and (not h['inBlock']) for h in t320['hits']), (t320['delta'], t320['same'], t320['hits'][:3]))
    t320b = touch_scroll_case(br, 320, 568, 'gutter-32', 'up')
    R.ok('5.06 [터치 320] x=288(width-32) 반대 스크롤 %d(≤-80) · 시간 변경 0 · 손잡이 판정 0' % t320b['delta'], t320b['delta'] <= -80 and t320b['same'] and t320b['undo1'] == 0 and t320b['moving'] == 0 and all((not h['handle']) and (not h['inBlock']) for h in t320b['hits']), (t320b['delta'], t320b['same'], t320b['hits'][:3]))
    # 320에서 ⠿ 그립 터치 이동
    ctx, pg, errs = goto_fixed(br, 320, 568, 9, 30, dsf=1)
    go_bar(pg)
    cdp = ctx.new_cdp_session(pg)
    scroll_center_title(pg, '방 정리')
    gr3 = block_rect(pg, '방 정리')
    arm_hits(pg); clear_hits(pg)
    swipe(cdp, pg, gr3['grip']['x'], gr3['grip']['y'], gr3['grip']['y'] - 60)
    st4 = pg.evaluate("""() => { const b=HB.getSched().find(z=>z.title.includes('방 정리')); return {start:b.start, undo:HB.undoCount(), toast:document.querySelector('#toast.show')?document.querySelector('#toastMsg').textContent.trim():'', hits:window.__hits}; }""")
    R.ok('5.07 [터치 320] ⠿ 그립 직접 드래그 → 방 정리 시작 08:10→%s 이전 · undo 1 · 토스트 “블록을 옮겼어요”' % st4['start'], st4['start'] < 490 and st4['undo'] == 1 and '블록을 옮겼어요' in st4['toast'] and any(h['handle'] == 'tl-move-handle' for h in st4['hits']), st4)
    R.ok('5.08 320 그립 후 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # ═══════════ 6. 740×360 가로 화면 ═══════════
    ctx, pg, errs = goto_fixed(br, 740, 360, 9, 30, dsf=1)
    go_bar(pg)
    A740 = audit_blocks(pg)
    info740 = pg.evaluate("""() => { const tl=document.querySelector('#tl').getBoundingClientRect(); const app=document.querySelector('.app').getBoundingClientRect(); const b=document.querySelector('.tl-block').getBoundingClientRect(); return {tlRight:Math.round(tl.right), appRight:Math.round(app.right), blockRight:Math.round(b.right), vw:innerWidth, appW:Math.round(app.width)}; }""")
    R.ok('6.01 740×360: 앱 560px 중앙 · 블록↔앱 끝 48px 여백 · 블록↔화면 끝 %dpx(≥44) · 가로 넘침 0' % (info740['vw'] - info740['blockRight']), info740['appRight'] - info740['tlRight'] == 48 and info740['blockRight'] == info740['tlRight'] and info740['vw'] - info740['blockRight'] >= 44 and no_x(pg), info740)
    bad740 = [{'t': a['title'], 'clip': (a['titleClip'], a['lineClip'], a['infoOverflow']), 'inX': a['inX'], 'grip': a['grip'], 'hit': a['gripHit']} for a in A740 if a['titleClip'] or a['lineClip'] or a['infoOverflow'] or not a['inX'] or not (a['grip']['w'] == 50 and a['grip']['inset'] >= 3 and a['grip']['belowInfo'] and a['gripHit'])]
    R.ok('6.02 740×360: 21블록 잘림/넘침 0 · 그립 50px·인셋·footer 안 · 화면 안', not bad740, bad740[:2])
    pg.evaluate("() => { const b=document.querySelector('.tl-block.now'); if(b) b.scrollIntoView({block:'center'}); }"); pg.wait_for_timeout(260)
    pg.screenshot(path=str(SHOTS / 'v6-05-bar-gutter-now-740x360.png'))
    ctx.close()
    t740 = touch_scroll_case(br, 740, 360, 'gutter-inside', 'down')
    R.ok('6.03 [터치 740] 블록 오른쪽 16px 바깥(여백) 세로 스크롤 +%d(≥50) · 시간 변경 0 · 손잡이 판정 0' % t740['delta'], t740['delta'] >= 50 and t740['same'] and t740['undo1'] == 0 and t740['moving'] == 0 and all((not h['handle']) and (not h['inBlock']) for h in t740['hits']), (t740['delta'], t740['same'], t740['hits'][:3]))

    # ═══════════ 7. 연결 스크롤 · 탭 정상 · 다크 ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=1)
    go_bar(pg)
    pg.evaluate('window.scrollTo(0, 1100)'); pg.wait_for_timeout(180)
    arm_hits(pg); clear_hits(pg)
    s0 = snap(pg)
    cdp = ctx.new_cdp_session(pg)
    swipe(cdp, pg, 390 - 22, 640, 280, steps=14, per=16, settle=420)
    s1 = snap(pg)
    R.ok('7.01 [터치] 여백에서 여러 블록을 가로지르는 긴 스크롤(360px): scrollY +%d(≥200) · 21블록 시간 변경 0 · undo 0 · 손잡이 판정 0' % (s1['y'] - s0['y']), s1['y'] - s0['y'] >= 200 and s1['sched'] == s0['sched'] and s1['undo'] == 0 and s1['moving'] == 0 and all((not h['handle']) and (not h['inBlock']) for h in s1['hits']), (s1['y'] - s0['y'], s1['sched'] == s0['sched'], s1['hits'][:3]))
    # 여백 스크롤 후 블록(info) 탭 → 편집 시트 정상
    rc2 = block_rect(pg, '방 정리')
    pg.wait_for_timeout(150)
    rc2 = block_rect(pg, '방 정리')
    pg.touchscreen.tap(rc2['left'] + 90, rc2['top'] + rc2['h'] * 0.55)
    pg.wait_for_timeout(420)
    opened = pg.evaluate("!!document.querySelector('#editTitle')")
    R.ok('7.02 여백 스크롤 뒤 블록 터치 → 편집 시트 정상 열림', opened)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(220)
    R.ok('7.03 최종: 가로 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    ctx.close()

    # 다크 모드에서도 여백·그립 레이아웃 동일
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=1, color='dark')
    go_bar(pg)
    dk = pg.evaluate("""() => { const b=document.querySelector('.tl-block'), m=b.querySelector('.tl-move-handle').getBoundingClientRect(), r=b.getBoundingClientRect(); return {gutter: Math.round(innerWidth - r.right), gripW: Math.round(m.width), inset: Math.round(r.right - m.right), gripBg: getComputedStyle(b.querySelector('.tl-move-handle')).backgroundColor, footBg: getComputedStyle(b.querySelector('.tl-foot')).backgroundColor}; }""")
    R.ok('7.04 다크 모드: 여백 48px · 그립 50px 인셋 4px · 그립/푸터 틴트 배경 유지 · 가로 넘침 0', dk['gutter'] == 48 and dk['gripW'] == 50 and dk['inset'] >= 3 and dk['gripBg'] != 'rgba(0, 0, 0, 0)' and dk['footBg'] != 'rgba(0, 0, 0, 0)' and no_x(pg), dk)
    pg.evaluate("() => { const b=document.querySelector('.tl-block.now'); if(b) b.scrollIntoView({block:'center'}); }"); pg.wait_for_timeout(260)
    pg.screenshot(path=str(SHOTS / 'v6-06-bar-gutter-dark-390.png'))
    R.ok('7.05 다크 모드 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    p, t = R.summary()
    json.dump({'pass': p, 'total': t, 'results': R.results, 'console_errors': R.errors}, open(str(HERE / 'results-v6gutter.json'), 'w'), ensure_ascii=False, indent=1)
    try: br.close()
    except Exception: pass
    httpd.shutdown()
    sys.exit(0 if p == t else 1)
