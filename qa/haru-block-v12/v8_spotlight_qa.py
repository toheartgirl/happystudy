# -*- coding: utf-8 -*-
"""하루 블록 v2.7 (haru-block-v12) — v8 중앙 스포트라이트 · 고정 헤더 · 타이머 팝업 · 커스텀 세트/요일/날짜 · 대기화면 개편 QA (Playwright Chromium).

검증 범위:
 A. 정적 파일 (CACHE haru-block-v12 · HB.version 2.10 · 스포트라이트/그립/헤더 CSS)
 B. 고정 헤더(날짜 작게 + 현재 시각 크게 + 미니 타이머) · sticky · 시간 형식(24/12시)
 C. 중앙 스포트라이트 카드뷰 (별도 히어로 없음 · 위=이전/아래=다음 · 자동 중앙 스크롤 · 지금으로 버튼)
 D. 카드 오른쪽 끝 스크롤 오작동 0 · 하단 '··· 이동' 가로 그립으로 순서 변경
 E. 블록 전환 자동 스크롤 · 사용자가 스크롤 중일 때 강제 점프 없음
 F. 큰 타이머 팝업 (열기·시작·+5분·일시정지·뒤로가기 닫기·상단 버튼 실시간 동기화·하단 탭 공유)
 G. 커스텀 세트 추가/복제/이름·이모지 수정/삭제(규칙 해제·마지막 1개 보호) · 요일별 배정 · 날짜 예약 우선순위
 H. 대기화면 개편: 세트 1개 배지 · 시계 옆 원형 타이머 · 이전/다음 줄 · 12/24시간 토글 · 미지원 환경 화면 유지 숨김
 I. 390×844 · 320×568 가로 넘침 0 · 대비 4.5:1+ · 콘솔 오류 0 · 대표 스크린샷
"""
import sys, json, time, datetime, re
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
APP = pathlib.Path('/workspace/work/happystudy/haru-block')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def goto_clock(br, y=2026, mo=12, d=22, h=16, mi=45, s=0, w=390, hh=844, color='light', init_script='', mobile=True, storage=None):
    ctx, pg, errs = new_page(br, width=w, height=hh, mobile=mobile, color_scheme=color, init_script=init_script or NOAUDIO, storage=storage)
    pg.clock.install(time=datetime.datetime(y, mo, d, h, mi, s, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=12000)
    pg.wait_for_timeout(450)
    return ctx, pg, errs


def sched(pg):
    return pg.evaluate('HB.getSched()')


def toast_txt(pg):
    return pg.inner_text('#toastMsg') if pg.is_visible('#toast.show') else ''


def no_x(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1 && document.body.scrollWidth <= innerWidth + 1")


def spot_geom(pg):
    return pg.evaluate("""() => {
      const card = document.querySelector('#schedBody .block-card.is-spotlight');
      const head = document.querySelector('#appHeader').getBoundingClientRect();
      const tb = document.querySelector('#tabbar').getBoundingClientRect();
      if (!card) return null;
      const r = card.getBoundingClientRect();
      const want = head.height + (innerHeight - tb.height - head.height) / 2;
      const cards = [...document.querySelectorAll('#schedBody .block-card')];
      const idx = cards.indexOf(card);
      const prev = idx > 0 ? cards[idx - 1] : null, next = idx < cards.length - 1 ? cards[idx + 1] : null;
      const g = (e) => e ? { title: e.querySelector('.card-title').textContent, h: Math.round(e.getBoundingClientRect().height), spot: e.classList.contains('is-spotlight'), cls: e.className } : null;
      return { title: card.querySelector('.card-title').textContent, center: Math.round(r.top + r.height / 2), want: Math.round(want),
               diff: Math.abs((r.top + r.height / 2) - want), ih: innerHeight, h: Math.round(r.height),
               top: Math.round(r.top), bottom: Math.round(r.bottom), prev: g(prev), next: g(next),
               nowCount: document.querySelectorAll('#schedBody .block-card.now').length,
               spotCount: document.querySelectorAll('#schedBody .block-card.is-spotlight').length,
               pill: card.querySelector('.now-pill') ? card.querySelector('.now-pill').textContent.trim() : '',
               meta: card.querySelector('.spot-meta') ? card.querySelector('.spot-meta').textContent.replace(/\\s+/g, ' ').trim() : '',
               prog: card.querySelector('.card-prog i') ? card.querySelector('.card-prog i').style.width : '',
               y: Math.round(window.scrollY) };
    }""")


def contrast_min(pg, pairs):
    """pairs: [(selector, bgKind)] bgKind in 'bg' | 'card' | 'self'"""
    return pg.evaluate("""(pairs) => {
      const hex = (s) => { s = (s || '').trim(); if (s[0] === '#') { if (s.length === 4) s = '#' + s[1]+s[1]+s[2]+s[2]+s[3]+s[3]; return [parseInt(s.slice(1,3),16), parseInt(s.slice(3,5),16), parseInt(s.slice(5,7),16)]; } const m = s.match(/rgba?\\(([^)]+)\\)/); if (m) return m[1].split(',').slice(0,3).map(parseFloat); const c = s.match(/^color\\(srgb\\s+([\\d.]+)\\s+([\\d.]+)\\s+([\\d.]+)/); if (c) return [c[1], c[2], c[3]].map(v => parseFloat(v) * 255); return null; };
      const L = (c) => { const a = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126*a[0] + 0.7152*a[1] + 0.0722*a[2]; };
      const cr = (a, b) => { const l1 = L(a), l2 = L(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
      const st = getComputedStyle(document.documentElement);
      const bgs = { bg: hex(st.getPropertyValue('--bg')), card: hex(st.getPropertyValue('--card')), bg2: hex(st.getPropertyValue('--bg-2')) };
      const out = [];
      for (const [sel, kind] of pairs) {
        const el = document.querySelector(sel); if (!el) { out.push({ sel, ratio: 0, missing: true }); continue; }
        const cs = getComputedStyle(el);
        let fg = hex(cs.color); let bg = kind === 'self' ? hex(cs.backgroundColor) : bgs[kind];
        if (!bg || (kind === 'self' && cs.backgroundColor.indexOf('rgba') === 0)) bg = bgs.card;
        if (!fg || !bg) { out.push({ sel, ratio: 0, missing: true }); continue; }
        out.push({ sel, ratio: Math.round(cr(fg, bg) * 100) / 100, fg: cs.color, bg: cs.backgroundColor });
      }
      return out;
    }""", pairs)


def swipe_cdp(cdp, pg, x, y0, y1, steps=10, per=16, settle=420):
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': float(x), 'y': float(y0), 'id': 1}]})
    for i in range(1, steps + 1):
        y = y0 + (y1 - y0) * i / steps
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': float(x), 'y': float(y), 'id': 1}]})
        pg.wait_for_timeout(per)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    pg.wait_for_timeout(settle)


# ═════════════════════════════ A. 정적 파일 ═════════════════════════════
def sec_static(pw):
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    R.ok('A.01 sw.js: CACHE haru-block-v12 · 네트워크 우선 2초 · 필수 파일 전체 실패 보호 유지',
         "const CACHE = 'haru-block-v12'" in sw and 'NET_TIMEOUT = 2000' in sw and 'cacheComplete' in sw and "cache: 'no-store'" in sw)
    R.ok('A.02 app.js: HB.version 2.10 · 별도 히어로 제거(heroCard 없음) · v12 슬림 그립(card-move-grip · grip-bar · aria-label 순서 이동) · 스포트라이트(is-spotlight)',
         "version: '2.10'" in appjs and 'heroCard' not in appjs and 'heroCard' not in html and 'card-move-grip' in appjs and 'class="grip-bar"' in appjs and 'aria-label="순서 이동"' in appjs and 'grip-txt' not in appjs and 'is-spotlight' in appjs)
    R.ok('A.03 index.html: 고정 헤더(topbar-date·now-clock·top-timer) · 카드 2열 그리드(오른쪽 ⠿ 열 제거) · 스포트라이트/그립/타이머 팝업/세트 시트 CSS',
         '.topbar-date{' in html and '.now-clock{' in html and '.top-timer{' in html and 'grid-template-columns:44px minmax(0,1fr)' in html and 'grid-template-columns:44px 1fr 44px' not in html and '.block-card.is-spotlight{' in html and '.card-move-grip{' in html and '.sheet.timer-pop{' in html and '.sets-sheet .set-tabs{' in html)
    R.ok('A.04 app.js: 세트/규칙 저장 키(hb:sets:v1 · hb:rules:weekday:v1 · hb:rules:date:v1) · 기존 hb:sched:v1:<id> 유지 · 대기화면 미지원 숨김 코드',
         "'hb:sets:v1'" in appjs and "'hb:rules:weekday:v1'" in appjs and "'hb:rules:date:v1'" in appjs and "return 'hb:sched:v1:' + mode" in appjs and "btn.style.display = 'none'" in appjs and '화면 유지 미지원' not in appjs)


# ═════════════════════════════ B+C. 헤더 · 스포트라이트 ═════════════════════════════
def sec_spotlight(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, d=22, h=16, mi=45)
        hdr = pg.evaluate("""() => { const h = document.querySelector('#appHeader').getBoundingClientRect(); const d = document.querySelector('#dateChip'); const c = document.querySelector('#nowClock'); const b = document.querySelector('#topTimerBtn').getBoundingClientRect();
          const cs = (e, p) => parseFloat(getComputedStyle(e)[p]);
          return { top: Math.round(h.top), h: Math.round(h.height), date: d.textContent.trim(), dateFs: cs(d, 'fontSize'), clock: c.textContent.trim(), clockFs: cs(c, 'fontSize'),
            btn: { w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right), text: document.querySelector('#topTimerBtn').textContent.replace(/\\s+/g, ' ').trim() },
            ringOff: parseFloat(document.querySelector('#topTimerRing').getAttribute('stroke-dashoffset')), pos: getComputedStyle(document.querySelector('#appHeader')).position }; }""")
        R.ok('B.01 고정 헤더: position sticky · top 0 · 높이 64~84px 컴팩트', hdr['pos'] == 'sticky' and hdr['top'] == 0 and 60 <= hdr['h'] <= 86, hdr)
        R.ok('B.02 날짜 작게 · 현재 시각 크게(16:45) · 상대 위계 명확', hdr['date'] == '12월 22일 (화)' and hdr['clock'] == '16:45' and hdr['clockFs'] >= hdr['dateFs'] * 2, hdr)
        R.ok('B.03 타이머 버튼: 112px+ × 48px+ · v12 원래 시간 기본(16:45 · 35:00 남음 · 진행 중) + 링 진행 게이지',
             hdr['btn']['w'] >= 112 and hdr['btn']['h'] >= 48 and re.search(r'3[45]:\d\d', hdr['btn']['text']) is not None and '진행 중' in hdr['btn']['text'] and 0 < hdr['ringOff'] < 94.25, hdr['btn'])
        g = spot_geom(pg)
        R.ok('C.01 별도 히어로 제거 · 현재 카드 1장만 스포트라이트(16:00–17:20 사고력·도형·복습 챌린지) · 지금 배지 · 남은 시간·진행률·진행 바',
             g is not None and g['title'] == '사고력·도형·복습 챌린지' and g['nowCount'] == 1 and g['spotCount'] == 1 and g['pill'] == '지금' and '35분 남음' in g['meta'] and '% 진행' in g['meta'] and g['prog'].endswith('%'), g)
        R.ok('C.02 앱 진입 시 현재 카드가 고정 헤더~탭바 사이 세로 한가운데(±15% 이내)', g['diff'] <= g['ih'] * 0.15 and g['y'] > 0, (g['center'], g['want'], g['diff'], g['ih']))
        R.ok('C.03 위=이전 카드(일반 크기) · 아래=다음 카드(일반 크기) · 스포트라이트가 확연히 큼',
             g['prev'] and g['prev']['title'] == '간식 & 휴식' and not g['prev']['spot'] and g['next'] and g['next']['title'] == '음악 — 악기·리듬·작곡 연습' and not g['next']['spot'] and g['h'] > g['prev']['h'] + 20 and g['h'] > g['next']['h'] + 20, (g['prev'], g['next'], g['h']))
        pg.screenshot(path=str(SHOTS / 'v8-01-spotlight-center.png'))

        # 스크롤해도 헤더 고정
        pg.evaluate('window.scrollTo(0, 900)'); pg.wait_for_timeout(350)
        hdr2 = pg.evaluate("""() => { const h = document.querySelector('#appHeader').getBoundingClientRect(); return { top: Math.round(h.top), y: Math.round(scrollY), clock: document.querySelector('#nowClock').textContent.trim(), timerVisible: document.querySelector('#topTimerBtn').getBoundingClientRect().top >= 0 }; }""")
        R.ok('B.04 아래로 스크롤해도 헤더 top 0 고정 · 시각·타이머 버튼 그대로 보임', hdr2['top'] == 0 and hdr2['y'] >= 800 and hdr2['clock'] == '16:45' and hdr2['timerVisible'], hdr2)
        pg.screenshot(path=str(SHOTS / 'v8-02-scrolled-sticky-header.png'))

        # 지금으로 플로팅 버튼
        jump = pg.evaluate("() => { const b = document.querySelector('#nowJump'); const r = b.getBoundingClientRect(); return { show: b.classList.contains('show'), h: Math.round(r.height), text: b.textContent.trim() }; }")
        R.ok('C.04 멀리 스크롤하면 “📍 지금으로” 버튼 표시(높이 44px+)', jump['show'] and jump['h'] >= 44 and '지금으로' in jump['text'], jump)
        pg.click('#nowJump'); pg.wait_for_timeout(900)
        g2 = spot_geom(pg)
        jump2 = pg.evaluate("document.querySelector('#nowJump').classList.contains('show')")
        R.ok('C.05 “지금으로” 탭 → 현재 카드 한가운데로 부드럽게 복귀 · 버튼 숨김', g2['diff'] <= g2['ih'] * 0.15 and not jump2, (g2['diff'], jump2))

        # 보기 전환(막대→카드) 후 재중앙
        pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
        pg.click('#viewSeg [data-view="cards"]'); pg.wait_for_timeout(700)
        g3 = spot_geom(pg)
        R.ok('C.06 카드 목록 보기로 돌아오면 다시 현재 카드 중앙 정렬', g3 and g3['diff'] <= g3['ih'] * 0.15, g3 and (g3['diff'], g3['want']))

        # 다른 탭 갔다가 돌아와도 중앙
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(300)
        pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(800)
        g4 = spot_geom(pg)
        R.ok('C.07 타이머 탭 → 일정 탭 복귀 시 현재 카드 중앙 정렬 · 가로 넘침 0 · 콘솔 오류 0', g4 and g4['diff'] <= g4['ih'] * 0.15 and no_x(pg) and len(errs_clean(errs)) == 0, (g4 and g4['diff'], errs_clean(errs)[:2]))

        # 대비 (라이트)
        cr = contrast_min(pg, [('.now-clock', 'bg'), ('.topbar-date', 'bg'), ('.ttr-label', 'card'), ('.ttr-time', 'card'), ('.card-memo', 'card'), ('.spot-meta b', 'card'), ('.rule-chip', 'self')])
        low = [x for x in cr if x['ratio'] < 4.5]
        R.ok('I.01 라이트 모드 핵심 텍스트 대비 4.5:1+ (시계·날짜·타이머 라벨/시간·카드 메모·남은 시간·규칙 칩)', len(low) == 0, cr)
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ D. 드래그 스크롤 · 하단 그립 ═════════════════════════════
def sec_drag(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, d=22, h=16, mi=45)
        cdp = ctx.new_cdp_session(pg)
        sc0 = json.dumps(sched(pg), ensure_ascii=False, sort_keys=True)
        info = pg.evaluate("""() => { const w = innerWidth; const cards = [...document.querySelectorAll('#schedBody .block-card')];
          const g = document.querySelector('#schedBody .block-card:nth-of-type(3) .drag-handle') || document.querySelector('#schedBody .drag-handle');
          const bad = [...document.querySelectorAll('#schedBody .drag-handle')].filter(h => { const r = h.getBoundingClientRect(); return r.right > w - 52; }).length;
          const cr = document.querySelector('#schedBody .block-card').getBoundingClientRect();
          const gr = g.getBoundingClientRect();
          const hs = getComputedStyle(g); const bar = g.querySelector('.grip-bar'); const bs = bar ? getComputedStyle(bar) : null;
          return { gripCount: document.querySelectorAll('#schedBody .drag-handle').length, bad, grip: { w: Math.round(gr.width), h: Math.round(gr.height), cw: Math.round(parseFloat(hs.width)), ch: Math.round(parseFloat(hs.height)), cx: Math.round(gr.left + gr.width / 2), cy: Math.round(gr.top + gr.height / 2), text: g.textContent.replace(/\\s+/g, ' ').trim(), ta: hs.touchAction, bg: hs.backgroundColor, barCW: bs ? Math.round(parseFloat(bs.width)) : 0, barCH: bs ? Math.round(parseFloat(bs.height)) : 0, barBg: bs ? bs.backgroundColor : '' }, cardTa: getComputedStyle(document.querySelector('#schedBody .block-card')).touchAction, cardMid: Math.round(cr.top + cr.height / 2), gripMid: Math.round(gr.top + gr.height / 2), vw: w }; }""")
        R.ok('D.01 [v12 슬림] 카드 오른쪽 끝(x>width-52)에 드래그 손잡이 0개 · 모든 카드에 하단 미니 그립(투명 88×24px · 막대 40×4px #CFC4B8 · 글자 없음 · 원근감 스케일만큼 축소 가능)',
             info['gripCount'] == 21 and info['bad'] == 0 and info['grip']['cw'] == 88 and info['grip']['ch'] == 24 and info['grip']['text'] == '' and info['grip']['ta'] == 'none' and info['grip']['bg'] == 'rgba(0, 0, 0, 0)' and info['grip']['barCW'] == 40 and info['grip']['barCH'] == 4 and info['grip']['barBg'] == 'rgb(207, 196, 184)' and info['cardTa'] == 'pan-y', info)
        R.ok('D.02 하단 그립은 카드 안쪽 중앙·하단(카드 중간보다 아래 · 화면 오른쪽 여백 아님)', abs(info['grip']['cx'] - info['vw'] / 2) < 40 and info['gripMid'] > info['cardMid'], info['grip'])
        # 오른쪽 끝에서 실제 터치 스와이프 → 스크롤만 되고 순서 변경 0
        y0 = pg.evaluate('window.scrollY')
        swipe_cdp(cdp, pg, info['vw'] - 30, 640, 300)
        st_after = pg.evaluate("() => ({ y: Math.round(window.scrollY), ghost: document.querySelector('#dragGhost').classList.contains('show'), dragging: document.querySelectorAll('.block-card.dragging').length, undo: HB.undoCount() })")
        sc1 = json.dumps(sched(pg), ensure_ascii=False, sort_keys=True)
        R.ok('D.03 카드 오른쪽 끝(x=width-30) 터치 스와이프 → 정상 스크롤 · 카드 순서 변경 0 · 드래그 안 잡힘',
             abs(st_after['y'] - y0) >= 80 and sc0 == sc1 and st_after['undo'] == 0 and not st_after['ghost'] and st_after['dragging'] == 0, (y0, st_after))
        # 오른쪽 끝에서 한 번 더(반대 방향) → 여전히 순서 변화 0
        swipe_cdp(cdp, pg, info['vw'] - 24, 300, 620)
        sc2 = json.dumps(sched(pg), ensure_ascii=False, sort_keys=True)
        st_after2 = pg.evaluate("() => ({ y: Math.round(window.scrollY), undo: HB.undoCount() })")
        R.ok('D.04 오른쪽 끝(x=width-24) 반대 방향 스와이프도 스크롤만 · 순서 변화 0', sc0 == sc2 and st_after2['undo'] == 0, st_after2)

        # 하단 그립으로 드래그 순서 변경 (3번째 카드를 2번째 위로)
        pg.evaluate("() => { const c = document.querySelectorAll('#schedBody .block-card')[2]; window.scrollTo(0, Math.max(0, window.scrollY + c.getBoundingClientRect().top - 230)); }"); pg.wait_for_timeout(300)
        cards = pg.query_selector_all('#schedBody .block-card')
        h = cards[2].query_selector('.drag-handle')
        hb = h.bounding_box(); cb1 = cards[1].bounding_box(); cb2 = cards[2].bounding_box()
        sx, sy = hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2
        c1mid = cb1['y'] + cb1['height'] / 2; c2mid = cb2['y'] + cb2['height'] / 2
        up = (c2mid - c1mid) + 30
        pg.mouse.move(sx, sy); pg.mouse.down()
        pg.mouse.move(sx, sy - 22, steps=4); pg.wait_for_timeout(140)
        ghost_show = pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')")
        ghost_text = pg.inner_text('#dragGhost')
        pg.mouse.move(sx, sy - up, steps=8); pg.wait_for_timeout(220)
        pg.mouse.up(); pg.wait_for_timeout(420)
        after = sched(pg)
        titles = pg.eval_on_selector_all('#schedBody .block-card .card-title', 'els => els.map(e => e.textContent)')
        undoN = pg.evaluate('HB.undoCount()')
        R.ok('D.05 하단 그립 드래그 → 시간 미리보기 표시 · 순서 변경 성공(3번째→2번째) · 되돌리기 1단계',
             ghost_show and re.search(r'\d\d:\d\d – \d\d:\d\d · ', ghost_text) is not None and titles[1] == '연산 워밍업' and titles[2] == '방 정리 & 책상 청소' and undoN == 1, (ghost_show, ghost_text, titles[:4], undoN))
        R.ok('D.06 재배치 후 시간 재계산(연산 08:10–08:50 · 방정리 08:50–09:05) · 순서 변경 토스트', after[1]['start'] == 490 and after[1]['dur'] == 40 and after[2]['start'] == 530 and after[2]['dur'] == 15 and '순서' in toast_txt(pg), (after[1], after[2], toast_txt(pg)))
        pg.screenshot(path=str(SHOTS / 'v8-08-bottom-grip-drag.png'))
        pg.click('#toastAct'); pg.wait_for_timeout(350)
        R.ok('D.07 되돌리기 → 원래 순서 복원 · 콘솔 오류 0', json.dumps(sched(pg), ensure_ascii=False, sort_keys=True) == sc0 and len(errs_clean(errs)) == 0, errs_clean(errs)[:2])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ E. 블록 전환 자동 이동 ═════════════════════════════
def sec_transition(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, d=22, h=16, mi=45)
        g0 = spot_geom(pg)
        R.ok('E.01 16:45 시작 → 사고력 카드 중앙', g0 and g0['title'] == '사고력·도형·복습 챌린지' and g0['diff'] <= g0['ih'] * 0.15, g0 and g0['diff'])
        # 사용자가 위로 직접 스크롤해 다른 카드를 보는 중
        pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(250)
        y_user = pg.evaluate('Math.round(scrollY)')
        # 시간만 1분 흘려도(같은 블록) 강제로 끌어당기지 않는다
        pg.clock.run_for(3100); pg.wait_for_timeout(350)
        y_after_idle = pg.evaluate('Math.round(scrollY)')
        jump_show = pg.evaluate("document.querySelector('#nowJump').classList.contains('show')")
        R.ok('E.02 사용자가 직접 스크롤한 동안(같은 블록 · 3초 경과) 강제 점프 없음 · “지금으로” 버튼 유지', abs(y_after_idle - y_user) <= 6 and jump_show, (y_user, y_after_idle, jump_show))
        # 블록이 바뀌는 시각(17:20)으로 → 새 현재 카드(음악) 중앙으로 부드럽게 이동
        old_spot = pg.query_selector('#schedBody .block-card.is-spotlight').get_attribute('data-id')
        pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, 17, 20, 5, tzinfo=KST))
        pg.clock.run_for(1600); pg.wait_for_timeout(1200)
        g1 = spot_geom(pg)
        R.ok('E.03 17:20 블록 전환 → 새 현재 카드(음악 — 악기·리듬·작곡 연습)가 스포트라이트 · 화면 중앙으로 자동 이동(±15%)',
             g1 is not None and g1['title'] == '음악 — 악기·리듬·작곡 연습' and g1['pill'] == '지금' and g1['diff'] <= g1['ih'] * 0.15, g1 and (g1['title'], g1['diff'], g1['want']))
        g1prev = g1['prev'] if g1 else None
        R.ok('E.04 전환 뒤 위쪽 이전 카드는 방금 끝난 사고력·도형·복습 챌린지(일반 크기)', g1prev and g1prev['title'] == '사고력·도형·복습 챌린지' and not g1prev['spot'], g1prev)
        R.ok('E.05 전환 뒤 상단 헤더 “남은 시간”도 새 블록 기준(v12 원래 시간: 35:00 → 34:5x 진행 중 · 음악 17:20–17:55)', '진행 중' in pg.inner_text('#topTimerBtn') and re.search(r'3[45]:\d\d', pg.inner_text('#topTimerBtn')) is not None, pg.inner_text('#topTimerBtn').replace('\n', ' '))
        R.ok('E.06 콘솔 오류 0 (전환)', len(errs_clean(errs)) == 0, errs_clean(errs)[:2])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ F. 타이머 팝업 ═════════════════════════════
def sec_timer_popup(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, d=22, h=16, mi=45)
        pg.click('#topTimerBtn'); pg.wait_for_timeout(450)
        pop = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .sheet.timer-pop'); if (!s) return null; const r = s.getBoundingClientRect(); const tt = s.querySelector('.tt').getBoundingClientRect(); const ring = s.querySelector('#ttWedge');
          return { cls: s.className, h: Math.round(r.height), w: Math.round(r.width), ih: innerHeight, iw: innerWidth, ttW: Math.round(tt.width), time: s.querySelector('#timerTime').textContent.trim(), title: s.querySelector('.timer-title').textContent.trim(), ctrl: !!s.querySelector('#timerStart') && !!s.querySelector('#timerPlus') && !!s.querySelector('#timerReset'), close: !!s.querySelector('.timer-pop-close'), wedge: ring ? ring.getAttribute('d').slice(0, 12) : '', nav: HB.navState(), state: s.querySelector('#timerState').textContent.trim(), start: s.querySelector('#timerStart').textContent.trim(), seg: !!s.querySelector('#timerModeSeg') }; }""")
        R.ok('F.01 상단 타이머 버튼 탭 → 화면 가득 큰 타이머 팝업(높이 85%+ · 원형 260px+ · v12 실제 남은 34:5x · 현재 블록 제목 · 시작/+5분/초기화 · ✕ · 토글)',
             pop is not None and pop['h'] >= pop['ih'] * 0.85 and pop['ttW'] >= 250 and re.search(r'3[45]:\d\d', pop['time']) is not None and pop['title'] == '사고력·도형·복습 챌린지' and pop['ctrl'] and pop['close'] and pop['seg'] and pop['start'] == '⏸ 일시정지' and pop['state'] == '집중하는 중…', pop)
        R.ok('F.02 팝업 열림 → 뒤로가기 스택 layers 1 · depth 2 (뒤로가기로 팝업만 닫힘)', pop['nav']['layers'] == 1 and pop['nav']['depth'] == 2 and pop['nav']['modals'] == 1, pop['nav'])
        pg.screenshot(path=str(SHOTS / 'v8-03-timer-popup.png'))
        s1 = pg.evaluate("() => ({ st: document.querySelector('#modalRoot .timer-pop #timerStart').textContent.trim(), state: document.querySelector('#modalRoot .timer-pop #timerState').textContent.trim(), topLbl: document.querySelector('#topTimerLabel').textContent.trim(), topTime: document.querySelector('#topTimerTime').textContent.trim(), popTime: document.querySelector('#modalRoot .timer-pop #timerTime').textContent.trim(), topCls: document.querySelector('#topTimerBtn').className, running: HB.computeTimer().t.running, mode: document.querySelector('#modalRoot .timer-pop .tm-seg.active').dataset.tmode })")
        R.ok('F.03 원래 시간(기본) 진행 중: 팝업 “⏸ 일시정지” · “집중하는 중…” · 상단 “진행 중” running · 팝업=상단 같은 시간',
             '일시정지' in s1['st'] and s1['running'] and s1['topLbl'] == '진행 중' and re.search(r'3[45]:\d\d', s1['topTime']) is not None and s1['popTime'] == s1['topTime'] and 'running' in s1['topCls'] and s1['mode'] == 'real' and s1['state'] == '집중하는 중…', s1)
        pg.clock.run_for(2000); pg.wait_for_timeout(250)
        s2 = pg.evaluate("() => ({ topTime: document.querySelector('#topTimerTime').textContent.trim(), popTime: document.querySelector('#modalRoot .timer-pop #timerTime').textContent.trim(), off: parseFloat(document.querySelector('#topTimerRing').getAttribute('stroke-dashoffset')) })")
        R.ok('F.04 2초 경과 → 팝업·상단 버튼 시간이 함께 줄어듦(아무것도 안 눌러도 실제 시계처럼)', s2['topTime'] != s1['topTime'] and s2['popTime'] == s2['topTime'], (s1['topTime'], s2))
        pg.click('#modalRoot .timer-pop #timerPlus'); pg.wait_for_timeout(350)
        s3 = pg.evaluate("() => { const t = HB.computeTimer().t; return { total: t.total, extra: t.extra, base: t.base, pop: document.querySelector('#modalRoot .timer-pop #timerTime').textContent.trim(), top: document.querySelector('#topTimerTime').textContent.trim(), mode: document.querySelector('#modalRoot .timer-pop .tm-seg.active').dataset.tmode, badge: !document.querySelector('#modalRoot .timer-pop #timerBadge').hidden, topBadge: !document.querySelector('#topTimerBadge').hidden }; }")
        R.ok('F.05 ＋5분 → 내 타이머 전환 · total 5100(extra 300) · 팝업·상단 39:5x · 보정 배지 표시', s3['total'] == 5100 and s3['extra'] == 300 and s3['base'] == 4800 and re.match(r'^39:5\d$', s3['pop']) is not None and s3['pop'] == s3['top'] and s3['mode'] == 'manual' and s3['badge'] and s3['topBadge'], s3)
        pg.click('#modalRoot .timer-pop #timerStart'); pg.wait_for_timeout(300)
        s4 = pg.evaluate("() => ({ topLbl: document.querySelector('#topTimerLabel').textContent.trim(), topTime: document.querySelector('#topTimerTime').textContent.trim(), running: HB.computeTimer().t.running, cls: document.querySelector('#topTimerBtn').className, popSt: document.querySelector('#modalRoot .timer-pop #timerStart').textContent.trim() })")
        pg.clock.run_for(2000); pg.wait_for_timeout(250)
        s5 = pg.evaluate("() => ({ topTime: document.querySelector('#topTimerTime').textContent.trim(), topLbl: document.querySelector('#topTimerLabel').textContent.trim() })")
        R.ok('F.06 일시정지 → 상단 버튼 “일시정지” · 2초 뒤에도 시간 멈춤 · 팝업 “▶ 시작”',
             s4['topLbl'] == '일시정지' and not s4['running'] and 'paused' in s4['cls'] and '시작' in s4['popSt'] and s5['topTime'] == s4['topTime'] and s5['topLbl'] == '일시정지', (s4, s5))
        pg.evaluate('history.back()'); pg.wait_for_timeout(500)
        st = pg.evaluate("() => ({ open: !!document.querySelector('#modalRoot .sheet'), tab: HB.S.tab, nav: HB.navState(), popupGone: !document.querySelector('.timer-pop') })")
        R.ok('F.07 뒤로가기 → 팝업만 닫힘(앱 유지 · 일정 탭 · depth 1 · layers 0) · 상단 버튼은 “일시정지” 상태 유지',
             st['popupGone'] and not st['open'] and st['tab'] == 'schedule' and st['nav']['depth'] == 1 and st['nav']['layers'] == 0 and pg.inner_text('#topTimerLabel').strip() == '일시정지', st)
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(400)
        tm = pg.evaluate("() => ({ title: document.querySelector('#panel-timer .timer-title').textContent.trim(), time: document.querySelector('#panel-timer #timerTime').textContent.trim(), top: document.querySelector('#topTimerTime').textContent.trim(), start: document.querySelector('#panel-timer #timerStart').textContent.trim(), mode: document.querySelector('#panel-timer .tm-seg.active').dataset.tmode })")
        R.ok('F.08 하단 타이머 탭: 같은 블록·같은 남은 시간·같은 일시정지 상태(내 타이머) 공유', tm['title'] == '사고력·도형·복습 챌린지' and tm['time'] == tm['top'] and '시작' in tm['start'] and tm['mode'] == 'manual', tm)
        pg.click('#panel-timer #timerStart'); pg.wait_for_timeout(300)
        pg.clock.run_for(1500); pg.wait_for_timeout(250)
        tm2 = pg.evaluate("() => ({ lbl: document.querySelector('#topTimerLabel').textContent.trim(), top: document.querySelector('#topTimerTime').textContent.trim(), tab: document.querySelector('#panel-timer #timerTime').textContent.trim() })")
        R.ok('F.09 타이머 탭에서 재개 → 상단 버튼 “진행 중” · 1.5초 뒤 상단·탭 시간 함께 감소', tm2['lbl'] == '진행 중' and tm2['top'] == tm2['tab'] and tm2['top'] != tm['top'], (tm['top'], tm2))
        R.ok('F.10 타이머 팝업 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:2])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ G. 세트 · 요일 · 날짜 ═════════════════════════════
def sec_sets(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, d=22, h=16, mi=45)
        pg.click('#setManageBtn'); pg.wait_for_timeout(400)
        sheet = pg.evaluate("() => ({ open: !!document.querySelector('#modalRoot .sets-sheet'), tabs: document.querySelectorAll('#modalRoot .set-tabs button').length, cards: document.querySelectorAll('#modalRoot .set-card').length, title: document.querySelector('#modalRoot .sheet-title').textContent.trim(), nav: HB.navState() })")
        R.ok('G.01 “⚙️ 세트 관리” → 세트·요일·날짜 관리 시트(탭 3개 · 기본 4세트 · 뒤로가기 layers 1/depth 2)', sheet['open'] and sheet['tabs'] == 3 and sheet['cards'] == 4 and '세트' in sheet['title'] and sheet['nav']['layers'] == 1 and sheet['nav']['depth'] == 2, sheet)
        pg.screenshot(path=str(SHOTS / 'v8-05-sets-manage.png'))
        # 새 세트 만들기(홈스쿨링 복사)
        pg.fill('#newSetEmoji', '🧪')
        pg.fill('#newSetName', '수요일 특별반')
        pg.select_option('#newSetFrom', 'homeschool')
        pg.click('#newSetCreate'); pg.wait_for_timeout(450)
        c1 = pg.evaluate("() => ({ sets: HB.getSets(), mode: HB.S.mode, src: HB.modeSource(), chip: document.querySelector('#modeRow .mode-btn.active').textContent.replace(/\\s+/g, ' ').trim(), math: document.querySelector('#mathTotal').textContent.trim(), n: document.querySelectorAll('#schedBody .block-card').length, modal: !!document.querySelector('#modalRoot .sheet'), toast: document.querySelector('#toastMsg').textContent })")
        newId = c1['mode']
        R.ok('G.02 새 세트(🧪 수요일 특별반 · 홈스쿨링 복사) 만들기 → 새 세트로 전환 · 5세트 · 21블록 · 수학 5시간 10분 · 규칙 “직접 선택”',
             len(c1['sets']) == 5 and c1['sets'][-1]['name'] == '수요일 특별반' and c1['sets'][-1]['emoji'] == '🧪' and not c1['sets'][-1]['builtin'] and c1['src'] == 'manual' and '수요일 특별반' in c1['chip'] and c1['math'] == '5시간 10분' and c1['n'] == 21 and not c1['modal'] and '만들었어요' in c1['toast'], (c1['sets'][-1], c1['chrome'] if 'chrome' in c1 else c1['chip'], c1['math'], c1['toast']))
        # 새로고침 유지
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(450)
        r1 = pg.evaluate("() => ({ sets: HB.getSets().length, mode: HB.S.mode, n: document.querySelectorAll('#schedBody .block-card').length })")
        R.ok('G.03 새로고침 뒤에도 커스텀 세트·선택 유지(5세트 · 새 세트 열림 · 21블록)', r1['sets'] == 5 and r1['mode'] == newId and r1['n'] == 21, r1)
        # 커스텀 세트 블록 편집 → 원본(homeschool)과 독립
        card0 = pg.query_selector_all('#schedBody .block-card')[0]
        card0.query_selector('.card-main').click(); pg.wait_for_selector('#editTitle')
        pg.fill('#editTitle', '특별 아침 루틴')
        pg.click('#editSave'); pg.wait_for_timeout(450)
        indep = pg.evaluate("(id) => ({ custom: HB.getSched(id)[0].title, home: HB.getSched('homeschool')[0].title, stored: JSON.parse(localStorage.getItem('hb:sched:v1:homeschool'))[0].title, keys: Object.keys(localStorage).filter(k => k.indexOf('hb:sched:v1:') === 0).length })", newId)
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(350)
        indep2 = pg.evaluate("(id) => ({ custom: HB.getSched(id)[0].title, home: HB.getSched('homeschool')[0].title })", newId)
        R.ok('G.04 커스텀 세트 블록 편집 → 그 세트에만 저장 · 홈스쿨링 원본 그대로 · 새로고침 유지(독립 저장)',
             indep['custom'] == '특별 아침 루틴' and indep['home'] == '기상 & 씻기, 아침 식사' and indep['stored'] == '기상 & 씻기, 아침 식사' and indep['keys'] == 5 and indep2['custom'] == '특별 아침 루틴' and indep2['home'] == '기상 & 씻기, 아침 식사', (indep, indep2))
        # 이름·이모지 수정
        pg.click('#setManageBtn'); pg.wait_for_timeout(400)
        pg.click('#modalRoot [data-setedit="%s"]' % newId); pg.wait_for_timeout(250)
        pg.fill('#setEditEmoji', '🚀'); pg.fill('#setEditName', '수특 집중')
        pg.click('#modalRoot [data-seteditok="%s"]' % newId); pg.wait_for_timeout(400)
        ren = pg.evaluate("(id) => { const s = HB.getSets().find(x => x.id === id); const chip = document.querySelector('#modeRow .mode-btn.active').textContent.replace(/\\s+/g, ' ').trim(); return { name: s.name, emoji: s.emoji, chip, open: !!document.querySelector('#modalRoot .sets-sheet'), card: document.querySelector('#modalRoot [data-setcard=\"' + id + '\"] .set-name b').textContent }; }", newId)
        R.ok('G.05 세트 이름·이모지 수정 → 저장 · 세트 바 칩·관리 시트에 바로 반영(시트 유지)', ren['name'] == '수특 집중' and ren['emoji'] == '🚀' and '🚀' in ren['chip'] and '수특 집중' in ren['chip'] and ren['open'] and ren['card'] == '수특 집중', ren)
        # 복제
        pg.click('#modalRoot [data-setdup="%s"]' % newId); pg.wait_for_timeout(450)
        dup = pg.evaluate("() => { const ss = HB.getSets(); const cur = HB.S.mode; return { n: ss.length, cur, curSet: ss.find(s => s.id === cur), blocks: HB.getSched(cur).length, first: HB.getSched(cur)[0].title, modal: !!document.querySelector('#modalRoot .sheet') }; }")
        dupId = dup['cur']
        R.ok('G.06 복제 → “수특 집중 복사” 세트 생성·전환(6세트 · 21블록 · 편집 내용 포함 · 독립 id)', dup['n'] == 6 and dupId != newId and dupId.startswith('set-') and dup['curSet']['name'] == '수특 집중 복사' and dup['blocks'] == 21 and dup['first'] == '특별 아침 루틴' and not dup['modal'], dup['curSet'])
        # 삭제(연결 규칙 안전 해제 포함) — 먼저 복제 세트에 날짜 예약을 걸어 둔다
        pg.evaluate("(id) => localStorage.setItem('hb:rules:date:v1', JSON.stringify({'2027-01-05': id}))", dupId)
        pg.click('#setManageBtn'); pg.wait_for_timeout(400)
        pg.click('#modalRoot [data-setdel="%s"]' % dupId); pg.wait_for_timeout(250)
        conf = pg.inner_text('#modalRoot [data-setcard="%s"]' % dupId)
        pg.click('#modalRoot [data-setdelok="%s"]' % dupId); pg.wait_for_timeout(450)
        dl = pg.evaluate("(id) => ({ n: HB.getSets().length, gone: !HB.getSets().some(s => s.id === id), cur: HB.S.mode, dates: HB.getDateRules(), toast: document.querySelector('#toastMsg').textContent })", dupId)
        R.ok('G.07 복제 세트 삭제(확인 단계) → 목록에서 제거 · 연결된 날짜 예약 자동 해제 · 다른 세트로 이동 · 안내 토스트',
             '정말 삭제할까요' in conf and dl['n'] == 5 and dl['gone'] and dl['cur'] != dupId and '2027-01-05' not in dl['dates'] and '삭제했어요' in dl['toast'] and '규칙 1개' in dl['toast'], (conf[:80], dl))
        R.ok('G.08 세트 관리 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:2])
        ctx.close()

        # ── 마지막 1개 세트 보호 (별도 컨텍스트) ──
        ctx, pg, errs = goto_clock(br, d=22, h=16, mi=45)
        pg.evaluate("() => { const d=Date.now().toString(36); localStorage.setItem('hb:sets:v1', JSON.stringify({version:1, sets:[{id:'solo', name:'하나뿐인 세트', emoji:'⭐', builtin:false}]})); localStorage.setItem('hb:sched:v1:solo', JSON.stringify([])); localStorage.setItem('hb:ui:v1', JSON.stringify({mode:'solo', view:'cards', standTheme:'black', timeFmt:'24'})); }")
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(350)
        pg.click('#setManageBtn'); pg.wait_for_timeout(400)
        pg.click('#modalRoot [data-setdel="solo"]'); pg.wait_for_timeout(300)
        l1 = pg.evaluate("() => ({ n: HB.getSets().length, err: document.querySelector('#setErr').textContent, confirm: !!document.querySelector('#modalRoot [data-setdelok]') })")
        R.ok('G.09 마지막 1개 세트 삭제 차단 → 확인 단계 없이 안내 문구 · 세트 1개 유지', l1['n'] == 1 and '하나뿐' in l1['err'] and not l1['confirm'], l1)
        ctx.close()

        # ── 요일별 배정 + 날짜 예약 우선순위 ──
        ctx, pg, errs = goto_clock(br, y=2026, mo=12, d=23, h=10, mi=0)  # 수요일
        pg.click('#setManageBtn'); pg.wait_for_timeout(400)
        pg.click('#modalRoot [data-settab="weekday"]'); pg.wait_for_timeout(300)
        R.ok('G.10 요일별 탭: 월~일 7행 선택기(0=일 포함) + 평일/주말 일괄 선택기', pg.eval_on_selector_all('#modalRoot [data-wd]', 'e => e.length') == 7 and pg.eval_on_selector_all('#modalRoot [data-wdbulk]', 'e => e.length') == 2)
        pg.select_option('#wdSel3', 'semester'); pg.wait_for_timeout(450)    # 수요일 → 학기 중
        pg.select_option('#wdSel6', 'weekend'); pg.wait_for_timeout(450)     # 토요일 → 주말
        pg.select_option('#wdSel5', 'semester'); pg.wait_for_timeout(450)    # 금요일 → 학기 중 (날짜 우선순위 시험용)
        wk = pg.evaluate("() => HB.getWeekdayRules()")
        R.ok('G.11 요일 배정 저장(hb:rules:weekday:v1): 수=학기 중 · 토=주말 · 금=학기 중', wk.get('3') == 'semester' and wk.get('6') == 'weekend' and wk.get('5') == 'semester', wk)
        pg.screenshot(path=str(SHOTS / 'v8-06-weekday-date-rules.png'))
        # 오늘(수요일) 즉시 학기 중으로 전환
        nowWed = pg.evaluate("() => ({ mode: HB.S.mode, src: HB.modeSource(), math: document.querySelector('#mathTotal').textContent.trim(), chip: document.querySelector('#ruleChip').textContent.trim() })")
        R.ok('G.12 수요일 오늘: 요일 배정이 바로 적용(학기 중 · 1시간 30분 · “🗓 수요일 자동” 칩)', nowWed['mode'] == 'semester' and nowWed['src'] == 'weekday' and nowWed['math'] == '1시간 30분' and '수요일 자동' in nowWed['chip'], nowWed)
        # 날짜별 탭에서 2026-12-25 예약 → weekend
        pg.click('#modalRoot [data-settab="date"]'); pg.wait_for_timeout(300)
        pg.click('#modalRoot [data-caldate="2026-12-25"]'); pg.wait_for_timeout(250)
        pg.select_option('#dateSetSel', 'weekend'); pg.wait_for_timeout(450)
        dr = pg.evaluate("() => ({ dr: HB.getDateRules(), cell: document.querySelector('#modalRoot [data-caldate=\"2026-12-25\"]').textContent, cls: document.querySelector('#modalRoot [data-caldate=\"2026-12-25\"]').className })")
        R.ok('G.13 날짜별 탭: 달력에서 2026-12-25 선택 → 주말 세트 예약 · 달력 칸에 🌈 배지 · 예약 목록 표시',
             dr['dr'].get('2026-12-25') == 'weekend' and '🌈' in dr['cell'] and 'reserved' in dr['cls'] and '12월 25일' in pg.inner_text('#modalRoot'), dr)
        # 이 날짜 전용 세트 만들기
        pg.click('#modalRoot [data-caldate="2026-12-24"]'); pg.wait_for_timeout(250)
        pg.click('#dateMakeCopy'); pg.wait_for_timeout(500)
        mk = pg.evaluate("() => { const dr = HB.getDateRules(); const id = dr['2026-12-24']; const s = HB.getSets().find(x => x.id === id); return { id, dr, set: s, n: HB.getSets().length, blocks: id ? HB.getSched(id).length : 0, cell: document.querySelector('#modalRoot [data-caldate=\"2026-12-24\"]').textContent }; }")
        R.ok('G.14 “이 날짜 전용 세트 만들기” → 📅 12/24 전용 세트(당일 연 세트 복사 · 학기 중 18블록) 생성 · 그 날짜에 예약 · 달력 배지',
             mk['set'] and mk['set']['name'] == '12/24 전용' and mk['set']['emoji'] == '📅' and mk['n'] == 5 and mk['blocks'] == 18 and mk['dr'].get('2026-12-24') == mk['id'] and '📅' in mk['cell'], {k: (v if k != 'dr' else '...') for k, v in mk.items()})
        pg.screenshot(path=str(SHOTS / 'v8-06b-date-calendar.png'))
        # 뒤로가기 → 시트만 닫힘
        pg.evaluate('history.back()'); pg.wait_for_timeout(450)
        bk = pg.evaluate("() => ({ sheet: !!document.querySelector('#modalRoot .sheet'), tab: HB.S.tab, nav: HB.navState() })")
        R.ok('G.15 세트 시트에서 뒤로가기 → 시트만 닫힘(앱 유지 · 일정 탭 · depth 1)', not bk['sheet'] and bk['tab'] == 'schedule' and bk['nav']['depth'] == 1 and bk['nav']['layers'] == 0, bk)
        # 앱을 다시 열면(수요일) 요일 규칙 로드
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(400)
        wed = pg.evaluate("() => ({ mode: HB.S.mode, src: HB.modeSource(), chip: document.querySelector('#ruleChip').textContent.trim(), math: document.querySelector('#mathTotal').textContent.trim() })")
        R.ok('G.16 수요일(12/23) 재진입 → 요일 규칙 자동 로드: 학기 중 · 1시간 30분 · “🗓 수요일 자동”', wed['mode'] == 'semester' and wed['src'] == 'weekday' and wed['math'] == '1시간 30분' and '수요일 자동' in wed['chip'], wed)
        pg.screenshot(path=str(SHOTS / 'v8-06c-weekday-wed.png'))
        # 같은 날 수동으로 다른 세트 탭 → 직접 선택 표시 + 규칙은 유지
        pg.click('#modeRow [data-mode="homeschool"]'); pg.wait_for_timeout(450)
        man = pg.evaluate("() => ({ mode: HB.S.mode, src: HB.modeSource(), chip: document.querySelector('#ruleChip').textContent.trim(), toast: document.querySelector('#toastMsg').textContent, wr: HB.getWeekdayRules()['3'] })")
        R.ok('G.17 수동으로 다른 세트 탭 → “✋ 직접 선택” 칩 · 토스트에 오늘 규칙 안내 · 요일 규칙은 덮어쓰지 않음', man['mode'] == 'homeschool' and man['src'] == 'manual' and '직접 선택' in man['chip'] and '규칙' in man['toast'] and man['wr'] == 'semester', man)
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(400)
        R.ok('G.18 수동 선택 뒤 다시 열면(수요일) 요일 규칙(학기 중)이 다시 적용', pg.evaluate('HB.S.mode') == 'semester')
        STORAGE = ctx.storage_state()
        ctx.close()

        # 토요일 2026-12-26
        ctx, pg, errs = goto_clock(br, y=2026, mo=12, d=26, h=10, mi=0, storage=STORAGE)
        sat = pg.evaluate("() => ({ mode: HB.S.mode, src: HB.modeSource(), chip: document.querySelector('#ruleChip').textContent.trim(), math: document.querySelector('#mathTotal').textContent.trim() })")
        R.ok('G.19 토요일(12/26) 진입 → 주말 세트 자동 로드 · “🗓 토요일 자동” · 수학 2시간 30분', sat['mode'] == 'weekend' and sat['src'] == 'weekday' and '토요일 자동' in sat['chip'] and sat['math'] == '2시간 30분', sat)
        ctx.close()

        # 금요일 2026-12-25: 날짜 예약(weekend) > 요일 배정(semester)
        ctx, pg, errs = goto_clock(br, y=2026, mo=12, d=25, h=10, mi=0, storage=STORAGE)
        fri = pg.evaluate("() => ({ mode: HB.S.mode, src: HB.modeSource(), chip: document.querySelector('#ruleChip').textContent.trim(), math: document.querySelector('#mathTotal').textContent.trim() })")
        R.ok('G.20 2026-12-25(금): 날짜 예약(주말)이 요일 배정(학기 중)보다 우선 · “📅 12/25 지정” · 수학 2시간 30분', fri['mode'] == 'weekend' and fri['src'] == 'date' and '12/25' in fri['chip'] and '지정' in fri['chip'] and fri['math'] == '2시간 30분', fri)
        pg.screenshot(path=str(SHOTS / 'v8-06d-date-override.png'))
        # 예약 해제 → 요일 배정(금요일=학기 중)으로 복귀
        pg.click('#setManageBtn'); pg.wait_for_timeout(400)
        pg.click('#modalRoot [data-settab="date"]'); pg.wait_for_timeout(300)
        pg.click('#modalRoot [data-datedel="2026-12-25"]'); pg.wait_for_timeout(450)
        pg.evaluate('history.back()'); pg.wait_for_timeout(400)
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(400)
        fri2 = pg.evaluate("() => ({ mode: HB.S.mode, src: HB.modeSource(), chip: document.querySelector('#ruleChip').textContent.trim(), math: document.querySelector('#mathTotal').textContent.trim(), dr: HB.getDateRules() })")
        R.ok('G.21 날짜 예약 해제 → 금요일 요일 배정(학기 중)으로 복귀 · “🗓 금요일 자동” · 수학 1시간 30분',
             fri2['mode'] == 'semester' and fri2['src'] == 'weekday' and '금요일 자동' in fri2['chip'] and fri2['math'] == '1시간 30분' and '2026-12-25' not in fri2['dr'], fri2)
        R.ok('G.22 세트·규칙 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:2])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ H. 대기화면 개편 ═════════════════════════════
def sec_stand(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, d=23, h=17, mi=26, s=24)
        pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(500)
        st = pg.evaluate("""() => { const pane = document.querySelector('#panel-stand'); const txt = pane.innerText; const ck = document.querySelector('#standClock'); const ring = document.querySelector('#standTtRing'); const r = ring.getBoundingClientRect(); const tb = document.querySelector('#tabbar').getBoundingClientRect(); const ctrl = document.querySelector('.stand-ctrl').getBoundingClientRect();
          return { badge: document.querySelector('#standSetBadge').textContent.trim(), hasOthers: ['방학','학기 중','주말'].some(k => txt.indexOf(k) >= 0), clock: ck.textContent.replace(/\\s+/g, ''), ampm: document.querySelector('#standAmpm').textContent.trim(), clockTop: Math.round(ck.getBoundingClientRect().top),
            ttText: document.querySelector('#standTimerBtn').textContent.replace(/\\s+/g, ' ').trim(), ttW: Math.round(document.querySelector('.stand-tt').getBoundingClientRect().width), ringOff: parseFloat(ring.getAttribute('stroke-dashoffset')), ringC: parseFloat(ring.getAttribute('stroke-dasharray')),
            prev: document.querySelector('#standPrev').textContent.trim(), next: document.querySelector('#standNext').textContent.trim(), now: document.querySelector('#standNow').innerText.replace(/\\s+/g, ' ').trim(),
            clockFs: parseFloat(getComputedStyle(ck).fontSize), ctrlBottom: Math.round(ctrl.bottom), tbTop: Math.round(tb.top), sw: document.documentElement.scrollWidth, iw: innerWidth, fmtBtn: document.querySelector('#standTimeFmtBtn').textContent.trim(),
            wakeBtn: document.querySelector('#standWakeBtn') ? document.querySelector('#standWakeBtn').textContent.trim() : '', foot: document.querySelector('#standFoot').textContent.trim() }; }""")
        R.ok('H.01 대기화면 맨 위: 세트 종류 전부 나열 대신 현재 세트 1개 배지(🏠 홈스쿨링)만 표시', st['badge'] == '🏠 홈스쿨링' and not st['hasOthers'], (st['badge'], st['hasOthers']))
        R.ok('H.02 큰 시계 17:26:24 왼쪽 + 오른쪽 동그란 원형 타이머(68px+ · v12 실제 남은 2x:xx 남음 · 진행률 링 0~C) · 작은 줄 “오후 5시 26분”',
             st['clock'].startswith('17:26:') and st['ampm'] == '오후 5시 26분' and st['ttW'] >= 68 and re.search(r'2[89]:\d\d', st['ttText']) is not None and '남음' in st['ttText'] and 0 < st['ringOff'] < st['ringC'], st)
        R.ok('H.03 현재 카드 위/아래 한 줄: 이전 · 16:00–17:20 사고력… / 다음 · 17:55 저녁 식사 & 휴식 · 카드 안 중복 “다음 →” 없음',
             '이전 · 16:00–17:20 사고력·도형·복습 챌린지' in st['prev'] and st['next'] == '다음 · 17:55 저녁 식사 & 휴식' and '다음 →' not in st['now'] and '음악 — 악기·리듬·작곡 연습' in st['now'], (st['prev'], st['next'], st['now'][:90]))
        R.ok('H.04 대기화면 390×844: 가로 넘침 0 · 하단 컨트롤이 탭바 위에 들어옴', st['sw'] == 390 and st['ctrlBottom'] <= st['tbTop'] + 1, (st['sw'], st['ctrlBottom'], st['tbTop']))
        pg.screenshot(path=str(SHOTS / 'v8-07-stand-black.png'))

        # 원형 타이머 탭 → 타이머 팝업
        pg.click('#standTimerBtn'); pg.wait_for_timeout(450)
        tp = pg.evaluate("() => { const s = document.querySelector('#modalRoot .sheet.timer-pop'); return s ? { title: s.querySelector('.timer-title').textContent.trim(), time: s.querySelector('#timerTime').textContent.trim(), nav: HB.navState() } : null; }")
        R.ok('H.05 동그란 타이머 탭 → 큰 타이머 팝업 열림(같은 현재 블록 · 실제 남은 2x:xx)', tp is not None and tp['title'] == '음악 — 악기·리듬·작곡 연습' and re.search(r'2[89]:\d\d', tp['time']) is not None and tp['nav']['layers'] == 2 and tp['nav']['depth'] == 3, tp)
        pg.evaluate('history.back()'); pg.wait_for_timeout(400)
        R.ok('H.06 뒤로가기 → 팝업만 닫히고 대기화면 유지(layers 1 · depth 2)', pg.evaluate("HB.S.tab") == 'stand' and pg.query_selector('#modalRoot .sheet') is None and pg.evaluate('HB.navState().depth') == 2 and pg.evaluate('HB.navState().layers') == 1)

        # 12/24시간 토글
        pg.click('#standTimeFmtBtn'); pg.wait_for_timeout(350)
        f12 = pg.evaluate("() => ({ clock: document.querySelector('#standClock').textContent.replace(/\\s+/g, ''), cls: document.querySelector('#standClock').className, ampm: document.querySelector('#standAmpm').textContent.trim(), hdr: document.querySelector('#nowClock').textContent.trim(), hdrCls: document.querySelector('#nowClock').className, fmt: HB.UI.timeFmt, btn: document.querySelector('#standTimeFmtBtn').textContent.trim(), fs: parseFloat(getComputedStyle(document.querySelector('#standClock')).fontSize), sw: document.documentElement.scrollWidth })")
        R.ok('H.07 시계 옆 토글 탭 → “12시간 크게”: 크게 오후 5:26(:24) · 작게 17:26 · 고정 헤더도 “오후 5:26” · 저장값 12 · 넘침 0',
             '오후5:26' in f12['clock'] and 'fmt12' in f12['cls'] and f12['ampm'] == '17:26' and f12['hdr'] == '오후 5:26' and 'fmt12' in f12['hdrCls'] and f12['fmt'] == '12' and '오전·오후' in f12['btn'] and f12['sw'] == 390, f12)
        pg.screenshot(path=str(SHOTS / 'v8-07b-stand-12h.png'))
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(350)
        R.ok('H.08 새로고침 뒤에도 12시간 표시 유지(대기화면 시계·고정 헤더)',
             pg.evaluate("HB.UI.timeFmt") == '12' and '오후' in pg.inner_text('#nowClock'), (pg.evaluate('HB.UI.timeFmt'), pg.inner_text('#nowClock')))
        pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(450)
        pg.click('#standTimeFmtBtn'); pg.wait_for_timeout(350)
        f24 = pg.evaluate("() => ({ clock: document.querySelector('#standClock').textContent.replace(/\\s+/g, ''), ampm: document.querySelector('#standAmpm').textContent.trim(), hdr: document.querySelector('#nowClock').textContent.trim(), fmt: HB.UI.timeFmt })")
        R.ok('H.09 한 번 더 탭 → “24시간 크게”: 17:26:xx + 작게 오후 5시 26분 · 헤더 17:26',
             f24['clock'].startswith('17:26:') and f24['ampm'] == '오후 5시 26분' and f24['hdr'] == '17:26' and f24['fmt'] == '24', f24)

        # 화면 유지: 지원 환경(Chromium)에서는 버튼·문구 정상
        sup = pg.evaluate("!!(navigator.wakeLock && navigator.wakeLock.request)")
        if sup:
            R.ok('H.10 wakeLock 지원 환경: “🔆 화면 켜짐 유지” 버튼 + 하단 안내 그대로', '화면 켜짐 유지' in st['wakeBtn'] and '화면 유지 버튼으로 꺼짐 방지' in st['foot'] and '화면 유지 미지원' not in st['foot'], (st['wakeBtn'], st['foot']))
        else:
            R.ok('H.10 wakeLock 미지원 환경: 버튼 없음 · 하단에 “화면 유지 미지원” 없음', st['wakeBtn'] == '' and '화면 유지 미지원' not in st['foot'] and '화면 유지 버튼' not in st['foot'], (st['wakeBtn'], st['foot']))
        R.ok('H.11 대기화면 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:2])
        ctx.close()

        # ── wakeLock 미지원 환경(피클 미니앱 WebView 등): 버튼·문구 모두 숨김 ──
        NOWAKE = "try { Object.defineProperty(navigator, 'wakeLock', { value: undefined, configurable: true }); } catch (e) {} try { delete Navigator.prototype.wakeLock; } catch (e) {}"
        ctx, pg, errs = goto_clock(br, d=23, h=17, mi=26, s=24, init_script=NOAUDIO + '\n' + NOWAKE)
        pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(450)
        nw = pg.evaluate("() => { const b = document.querySelector('#standWakeBtn'); const body = document.body.innerText; return { supported: ('wakeLock' in navigator) && !!navigator.wakeLock, btn: b ? getComputedStyle(b).display + '|' + b.textContent : 'none', btnText: b ? b.textContent.trim() : '', hasUnsupported: body.indexOf('화면 유지 미지원') >= 0, hasWakePhrase: body.indexOf('화면 유지 버튼') >= 0, foot: document.querySelector('#standFoot').textContent.trim(), clean: body.indexOf('화면 유지') < 0 }; }")
        R.ok('H.12 wakeLock 미지원 환경: 화면 유지 버튼 없음/숨김 · “화면 유지 미지원” 문구 0건 · 하단 안내에도 “화면 유지” 없음(깨끗)',
             not nw['supported'] and (nw['btn'] == 'none' or 'none' in nw['btn'].split('|')[0] or nw['btnText'] == '') and not nw['hasUnsupported'] and not nw['hasWakePhrase'] and '번인 방지' in nw['foot'], nw)
        pg.screenshot(path=str(SHOTS / 'v8-07c-stand-nowake.png'))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ I. 320×568 · 대비 · 스크린샷 ═════════════════════════════
def sec_responsive(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, d=22, h=16, mi=45, w=320, hh=568)
        g = spot_geom(pg)
        hd = pg.evaluate("() => { const tb = document.querySelector('#tabbar').getBoundingClientRect(); const b = document.querySelector('#topTimerBtn').getBoundingClientRect(); const c = document.querySelector('#nowClock').getBoundingClientRect(); const d = document.querySelector('#dateChip').getBoundingClientRect(); return { btnR: Math.round(b.right), btnW: Math.round(b.width), btnH: Math.round(b.height), clockR: Math.round(c.right), clockL: Math.round(c.left), dateL: Math.round(d.left), tbW: Math.round(tb.width), hdrH: Math.round(document.querySelector('#appHeader').getBoundingClientRect().height) }; }")
        R.ok('I.02 320×568: 가로 넘침 0 · 고정 헤더(시계·타이머 버튼) 화면 안 · 헤더 높이 88px 이하', no_x(pg) and hd['btnR'] <= 320 and hd['clockR'] <= 320 and hd['clockL'] >= 0 and hd['dateL'] >= 0 and hd['hdrH'] <= 88 and hd['btnW'] >= 112, hd)
        R.ok('I.03 320×568: 스포트라이트 카드 중앙(±15%) · 카드 제목·그립·진행 바 화면 안 · 이전/다음 카드 정상', g and g['diff'] <= g['ih'] * 0.15 and g['title'] == '사고력·도형·복습 챌린지' and pg.evaluate("() => { const r = document.querySelector('.block-card.is-spotlight').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && document.querySelector('.block-card.is-spotlight .drag-handle').getBoundingClientRect().right <= innerWidth; }"), g and (g['diff'], g['title']))
        pg.screenshot(path=str(SHOTS / 'v8-04-320-check.png'))
        # 320 막대 보기 · 타이머 팝업 · 세트 시트 넘침 0
        pg.click('#topTimerBtn'); pg.wait_for_timeout(450)
        pop320 = pg.evaluate("() => { const s = document.querySelector('#modalRoot .sheet.timer-pop'); const r = s.getBoundingClientRect(); const t = s.querySelector('#timerTime').getBoundingClientRect(); const card = s.querySelector('.tt').getBoundingClientRect(); return { sw: document.documentElement.scrollWidth, w: Math.round(r.width), timeIn: t.left >= card.left && t.right <= card.right, titleR: Math.round(s.querySelector('.timer-title').getBoundingClientRect().right) }; }")
        pg.screenshot(path=str(SHOTS / 'v8-04b-320-timer-popup.png'))
        pg.evaluate('history.back()'); pg.wait_for_timeout(350)
        pg.click('#setManageBtn'); pg.wait_for_timeout(450)
        set320 = pg.evaluate("() => { const s = document.querySelector('#modalRoot .sets-sheet'); return { sw: document.documentElement.scrollWidth, w: Math.round(s.getBoundingClientRect().width), r: Math.round(s.getBoundingClientRect().right) }; }")
        pg.click('#modalRoot [data-settab="weekday"]'); pg.wait_for_timeout(300)
        wd320 = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, ok: [...document.querySelectorAll('#modalRoot select')].every(e => e.getBoundingClientRect().right <= innerWidth + 1) })")
        pg.click('#modalRoot [data-settab="date"]'); pg.wait_for_timeout(300)
        dt320 = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, cells: document.querySelectorAll('#modalRoot .cal-cell').length, ok: [...document.querySelectorAll('#modalRoot .cal-cell')].every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; }) })")
        R.ok('I.04 320×568: 타이머 팝업·세트 관리(세트/요일/날짜) 가로 넘침 0 · 타이머 숫자 원 안 · 달력 칸 화면 안',
             pop320['sw'] == 320 and pop320['timeIn'] and pop320['titleR'] <= 320 and set320['sw'] == 320 and set320['r'] <= 320 and wd320['sw'] == 320 and wd320['ok'] and dt320['sw'] == 320 and dt320['ok'] and dt320['cells'] >= 31, (pop320, set320, wd320, dt320))
        pg.evaluate('history.back()'); pg.wait_for_timeout(350)
        # 320 대기화면 한 화면에
        pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(450)
        st320 = pg.evaluate("() => { const tb = document.querySelector('#tabbar').getBoundingClientRect(); const ctrl = document.querySelector('.stand-ctrl').getBoundingClientRect(); const foot = document.querySelector('#standFoot').getBoundingClientRect(); const ck = document.querySelector('#standClock'); return { sw: document.documentElement.scrollWidth, ctrlBottom: Math.round(ctrl.bottom), footBottom: Math.round(foot.bottom), tbTop: Math.round(tb.top), clockOk: ck.scrollWidth <= ck.clientWidth + 1, sh: document.documentElement.scrollHeight, ih: innerHeight }; }""")
        R.ok('I.05 320×568 대기화면: 가로 넘침 0 · 시계·원형 타이머 한 줄 · 컨트롤·안내문이 탭바 위 한 화면에',
             st320['sw'] == 320 and st320['clockOk'] and st320['ctrlBottom'] <= st320['tbTop'] + 1 and st320['footBottom'] <= st320['tbTop'] + 1 and st320['sh'] <= st320['ih'], st320)
        pg.screenshot(path=str(SHOTS / 'v8-09-stand-320.png'))
        # 다크 모드 대비
        ctx2, pg2, errs2 = goto_clock(br, d=22, h=16, mi=45, color='dark')
        crd = contrast_min(pg2, [('.now-clock', 'bg'), ('.topbar-date', 'bg'), ('.ttr-label', 'card'), ('.ttr-time', 'card'), ('.card-memo', 'card'), ('.spot-meta b', 'card')])
        lowd = [x for x in crd if x['ratio'] < 4.5]
        R.ok('I.06 다크 모드 핵심 텍스트 대비 4.5:1+ · 가로 넘침 0', len(lowd) == 0 and no_x(pg2), crd)
        R.ok('I.07 320·다크 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0 and len(errs_clean(errs2)) == 0, (errs_clean(errs)[:2], errs_clean(errs2)[:2]))
        ctx2.close(); ctx.close()
    finally:
        try: br.close()
        except Exception: pass


with sync_playwright() as pw:
    for fn in [sec_static, sec_spotlight, sec_drag, sec_transition, sec_timer_popup, sec_sets, sec_stand, sec_responsive]:
        if len(sys.argv) > 1 and fn.__name__ not in sys.argv[1:]:
            continue
        for attempt in range(3):
            mark = len(R.results)
            try:
                fn(pw)
                break
            except Exception as e:
                msg = str(e)
                print('SECTION RETRY', fn.__name__, attempt, msg[:600].replace('\n', ' '))
                del R.results[mark:]
                try: time.sleep(2)
                except Exception: pass
                if attempt == 2:
                    R.err(fn.__name__ + ' section crashed repeatedly', msg[:300])

print()
p, t = R.summary()
with open(HERE / 'results-v8-spotlight.json', 'w', encoding='utf-8') as f:
    json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
httpd.shutdown()
