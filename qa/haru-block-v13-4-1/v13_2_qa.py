# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.2 (v2.11.5 / haru-block-v13-4) QA (Playwright Chromium).

v13.2 = 실기기 피드백 4건 통합 수정
 1) `• 지금` 스포트라이트 카드 세로 정중앙 정렬 (마지막 카드 `취침`도 화면 정중앙)
    - .pad-end padding-bottom calc(50dvh - 40px) (fallback 50vh)
    - centerSpotlight(): (headerBottom + tabBarTop) / 2 기준 정확 계산 + 늦은 레이아웃 재보정
 2) 타이머 탭 한 화면 수납 — 초록 `✓ 완료 체크하고 별점 남기기` 버튼이 탭 바 위에 여유 있게, 세로 스크롤 0
 3) 헤더 대기화면 버튼 — 아이콘 + 글자 라벨(`대기화면`)
 4) 대기화면(저전력 검정)에서 캘린더 시트가 반쪽 다크로 까매지던 버그 — body.stand-black 의 --bg 변조 제거
    + 라이트/다크 모든 탭·캘린더 시트 텍스트 WCAG 대비 >= 4.5:1

A. 정적
B. 스포트라이트 세로 정중앙 (04:21 · 취침 마지막 카드) — 390×844 · 320×568 · 412×915 · 412×809 · 360×740
C. 타이머 탭 한 화면 수납 — 390×844 · 412×915 · 360×740 · 320×568
D. 헤더 대기화면 버튼(아이콘+글자) — 390×844 · 412×915 · 320×568
E. 캘린더 시트 대비 — light · dark · stand-black+light + 전 탭 대비 감사
"""
import sys, json, re, datetime, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve
from contrast_helper import AUDIT_JS
from playwright.sync_api import sync_playwright

APP = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
URL_APP = 'http://127.0.0.1:8990/happystudy/haru-block/'
MEASURES = {}


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def fresh(br, w=390, h=844, dt=None, color_scheme='light', settle=750):
    dt = dt or datetime.datetime(2026, 12, 24, 4, 21, 0, tzinfo=KST)
    ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO, color_scheme=color_scheme)
    pg.clock.install(time=dt)
    goto_retry(pg, URL_APP)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(settle)
    return ctx, pg, errs


# ═════════════════════════ A. 정적 ═════════════════════════
def sec_a(pw, br):
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    mf = json.loads((APP / 'manifest.webmanifest').read_text(encoding='utf-8'))
    R.ok('A.01 app.js: HB.version 2.11.5 · 백업 안내 문구 v2.11.5',
         "version: '2.11.5'" in appjs and '이 앱(v2.11.5)의 백업(v2)' in appjs and "version: '2.11.1'," not in appjs)
    R.ok('A.02 sw.js: CACHE haru-block-v13-4 · PRECACHE 그대로',
         "const CACHE = 'haru-block-v13-4-1';" in sw and "BASE + 'voice-packs.js'" in sw and 'haru-block-v13-1' not in sw)
    R.ok('A.03 manifest: id·start_url 유지', mf['id'] == '/happystudy/haru-block/' and mf['start_url'] == '/happystudy/haru-block/')
    R.ok('A.04 index.html: .pad-end padding-bottom calc(50dvh - 40px) + fallback 50vh',
         '#schedBody.cards-body.pad-end{padding-bottom:calc(50vh - 40px);padding-bottom:calc(50dvh - 40px)}' in html and 'clamp(180px, 42vh, 340px)' not in html)
    R.ok('A.05 app.js: centerSpotlight 가 (headerBottom + tabBarTop)/2 기준 · visibleMidY · ResizeObserver 재보정',
         'function visibleMidY()' in appjs and '(hb + tt) / 2' in appjs and 'var targetY = window.scrollY + r.top + r.height / 2 - midY;' in appjs and 'new ResizeObserver' in appjs)
    R.ok('A.06 index.html: 대기화면 버튼 아이콘+글자 라벨(.hn-stand-btn · .hn-lbl) · hn-ico',
         'class="hn-icon-btn hn-stand-btn" id="standOpenBtn"' in html and '<span class="hn-lbl">대기화면</span>' in html and '.hn-stand-btn{' in html)
    R.ok('A.07 index.html: body.stand-black 가 --bg 를 바꾸지 않음(캘린더 변조 원인 제거) · background:#04070C 만',
         'body.stand-black{background:#04070C}' in html and 'body.stand-black{--bg' not in html)
    R.ok('A.08 index.html: 타이머 탭 슬림 CSS — #panel-timer .tt min(250px, 33dvh) · body.tab-timer #main · 800/620 이하 미디어쿼리',
         '#panel-timer .tt{width:min(250px, 33dvh);' in html and 'body.tab-timer #main{padding-bottom:calc(var(--tabbar-h) + env(safe-area-inset-bottom) + 12px)}' in html
         and '@media (max-height: 800px)' in html and '@media (max-height: 620px)' in html)
    R.ok('A.09 app.js: renderTab 가 body.tab-timer 클래스 토글 · #timerDone 인라인 margin-top 제거',
         "document.body.classList.toggle('tab-timer', S.tab === 'timer');" in appjs and 'id=\\"timerDone\\" style=' not in appjs and 'id="timerDone" style=' not in appjs)
    R.ok('A.10 index.html: .stage-when 글자색 ink-2(대비 4.5+ 확보)', '.stage-when{font-size:11px;font-weight:750;color:var(--ink-2);' in html)


# ═════════════════════════ B. 스포트라이트 세로 정중앙 ═════════════════════════
SPOT_JS = r"""() => {
  const q = s => document.querySelector(s);
  const card = q('#schedBody .block-card.is-spotlight');
  const head = q('#appHeader').getBoundingClientRect(), tb = q('#tabbar').getBoundingClientRect();
  const visibleMidY = (head.bottom + tb.top) / 2;
  const r = card ? card.getBoundingClientRect() : null;
  const cs = card ? getComputedStyle(card) : null;
  const padEndEl = q('#schedBody');
  const scr = document.documentElement;
  const rr = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { t: b.top, b: b.bottom, l: b.left, r: b.right, w: b.width, h: b.height, cx: (b.left + b.right) / 2 }; };
  const meta = card ? card.querySelector('.spot-meta') : null, grip = card ? card.querySelector('.card-move-grip') : null, bar = grip ? grip.querySelector('.grip-bar') : null, prog = card ? card.querySelector('.card-prog') : null;
  const ov = (a, b) => (a && b) ? Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t)) : 0;
  const lastCard = (() => { const cs2 = document.querySelectorAll('#schedBody .block-card'); return cs2.length ? cs2[cs2.length - 1].classList.contains('is-spotlight') : false; })();
  return {
    title: card ? card.querySelector('.card-title').textContent.trim() : null,
    vw: innerWidth, vh: innerHeight,
    scrollY: Math.round(window.scrollY), maxY: Math.max(0, scr.scrollHeight - (scr.clientHeight || innerHeight)),
    headBottom: Math.round(head.bottom * 100) / 100, tabTop: Math.round(tb.top * 100) / 100,
    visibleMidY: Math.round(visibleMidY * 100) / 100,
    cardMidY: r ? Math.round((r.top + r.height / 2) * 100) / 100 : null,
    off: r ? Math.round(Math.abs((r.top + r.height / 2) - visibleMidY) * 100) / 100 : 999,
    signed: r ? Math.round(((r.top + r.height / 2) - visibleMidY) * 100) / 100 : null,
    cardTop: r ? Math.round(r.top * 100) / 100 : null, cardBottom: r ? Math.round(r.bottom * 100) / 100 : null,
    insideVisible: r ? (r.top >= head.bottom - 1 && r.bottom <= tb.top + 1) : false,
    padEnd: padEndEl ? getComputedStyle(padEndEl).paddingBottom : null,
    padEndPx: padEndEl ? parseFloat(getComputedStyle(padEndEl).paddingBottom) : 0,
    wantMinPad: Math.max(0, innerHeight * 0.5 - 40),
    lastCardSpot: lastCard,
    padBottom: cs ? cs.paddingBottom : null, transform: cs ? cs.transform : null,
    sw: document.documentElement.scrollWidth, iw: innerWidth,
    over: { meta_grip: ov(rr(meta), rr(grip)), meta_prog: ov(rr(meta), rr(prog)), gripBar_prog: ov(rr(bar), rr(prog)), grip_prog: ov(rr(grip), rr(prog)) },
    gripCenterDiff: (card && grip) ? Math.abs((r.left + r.right) / 2 - (grip.getBoundingClientRect().left + grip.getBoundingClientRect().right) / 2) : 99,
    jumpShow: q('#nowJump').classList.contains('show')
  };
}"""


def sec_b(pw, br):
    sizes = [(390, 844), (320, 568), (412, 915), (412, 809), (360, 740)]
    for (w, h) in sizes:
        tag = '%dx%d' % (w, h)
        ctx, pg, errs = fresh(br, w, h)
        m = pg.evaluate(SPOT_JS)
        MEASURES['spot_' + tag] = m
        mm = max(0, m['vh'] * 0.5 - 40)
        R.ok('B.%s.01 첫 진입: 취침(마지막 카드) 스포트라이트 · cardMidY %.1f vs visibleMidY %.1f → |오차| %.2fpx ≤ 4px' % (tag, m['cardMidY'], m['visibleMidY'], m['off']),
             m['title'] == '취침' and m['lastCardSpot'] and m['off'] <= 4.0, m)
        R.ok('B.%s.02 .pad-end padding-bottom %.1fpx ≥ calc(50dvh-40px)=%.1fpx · 스크롤 상한에 걸리지 않음(scrollY %d < maxY %d)' % (tag, m['padEndPx'], mm, m['scrollY'], m['maxY']),
             m['padEndPx'] >= mm - 0.6 and m['scrollY'] < m['maxY'] - 40, (m['padEnd'], m['wantMinPad'], m['scrollY'], m['maxY']))
        R.ok('B.%s.03 카드가 보이는 영역 안 · 가로 넘침 0 · v13.1 회귀(스포트라이트 padding 36px · 그립 정중앙 ≤1px · 겹침 0px · scale 1.025)' % tag,
             m['insideVisible'] and m['sw'] == m['iw'] and m['padBottom'] == '36px' and m['gripCenterDiff'] <= 1 and all(v == 0 for v in m['over'].values()) and m['transform'] == 'matrix(1.025, 0, 0, 1.025, 0, 0)',
             (m['insideVisible'], m['sw'], m['padBottom'], m['gripCenterDiff'], m['over'], m['transform']))
        # 📍 지금으로 버튼으로 돌아오기 (사용자가 스크롤을 시작한 것처럼 wheel → 예약 보정 취소 → 맨 위로)
        pg.evaluate("window.dispatchEvent(new Event('wheel', { bubbles: true }))")
        pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(300)
        shown = pg.evaluate("document.querySelector('#nowJump').classList.contains('show')")
        pg.click('#nowJump'); pg.wait_for_timeout(1700)
        m2 = pg.evaluate(SPOT_JS)
        R.ok('B.%s.04 📍 지금으로(스크롤 위로 → 버튼 표시 %s → 클릭) 후 |오차| %.2fpx ≤ 4px · 📍 숨김' % (tag, shown, m2['off']),
             shown and m2['off'] <= 4.0 and m2['jumpShow'] is False, m2)
        # 탭 복귀 (타이머 → 오늘)
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(420)
        pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(950)
        m3 = pg.evaluate(SPOT_JS)
        R.ok('B.%s.05 탭 복귀(타이머→오늘): |오차| %.2fpx ≤ 4px' % (tag, m3['off']), m3['off'] <= 4.0, m3)
        if (w, h) == (390, 844):
            pg.evaluate("window.dispatchEvent(new Event('wheel', { bubbles: true }))")
            pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(200)
            pg.click('#nowJump'); pg.wait_for_timeout(1700)
            pg.screenshot(path=str(SHOTS / 'v132-01-center-390.png'))
            pg.screenshot(path=str(SHOTS / 'v132-07-center-390-04_21.png'))
            pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(100)
        if (w, h) == (412, 915):
            pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(900)
            pg.screenshot(path=str(SHOTS / 'v132-02-center-412x915.png'))
        if (w, h) == (320, 568):
            pg.screenshot(path=str(SHOTS / 'v132-08-center-320.png'))
        R.ok('B.%s.06 콘솔·페이지 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()


# ═════════════════════════ C. 타이머 탭 한 화면 수납 ═════════════════════════
TIMER_JS = r"""() => {
  const q = s => document.querySelector(s);
  const rr = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { t: Math.round(b.top * 10) / 10, b: Math.round(b.bottom * 10) / 10, l: Math.round(b.left * 10) / 10, r: Math.round(b.right * 10) / 10, w: Math.round(b.width * 10) / 10, h: Math.round(b.height * 10) / 10 }; };
  const tb = q('#tabbar').getBoundingClientRect();
  const scr = document.documentElement;
  const d = q('#timerDone'), tt = q('#ttBox'), st = q('#timerStart'), pl = q('#timerPlus'), rs = q('#timerReset');
  const hint = q('#timerHint'), seg = [...document.querySelectorAll('#panel-timer .tm-seg')];
  const ng = q('#nextGuide');
  return {
    vw: innerWidth, vh: innerHeight, tabTop: Math.round(tb.top * 10) / 10,
    scrollH: scr.scrollHeight, clientH: scr.clientHeight, scrollY: window.scrollY,
    done: rr(d), doneGap: d ? Math.round((tb.top - d.getBoundingClientRect().bottom) * 10) / 10 : -999,
    start: rr(st), plus: rr(pl), reset: rr(rs), tt: rr(tt), toggle: rr(q('#timerModeSeg')), hint: rr(hint), hintLines: hint ? Math.round(hint.getBoundingClientRect().height / parseFloat(getComputedStyle(hint).lineHeight)) : 0,
    hintText: hint ? hint.textContent.trim() : '',
    segH: seg.map(b => Math.round(b.getBoundingClientRect().height)),
    pick: rr(q('#pickRow')), card: rr(q('.timer-card')), ng: rr(ng), ngDisplay: ng ? getComputedStyle(ng).display : '',
    sw: document.documentElement.scrollWidth, iw: innerWidth,
    mode: q('.timer-wrap') ? q('.timer-wrap').dataset.tmode : '', time: q('#timerTime') ? q('#timerTime').textContent : '',
    timeFs: q('#timerTime') ? parseFloat(getComputedStyle(q('#timerTime')).fontSize) : 0
  };
}"""


def sec_c(pw, br):
    for (w, h) in [(390, 844), (412, 915), (360, 740), (320, 568)]:
        tag = '%dx%d' % (w, h)
        ctx, pg, errs = fresh(br, w, h, dt=datetime.datetime(2026, 12, 24, 4, 22, 0, tzinfo=KST))
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(520)
        m = pg.evaluate(TIMER_JS)
        MEASURES['timer_' + tag] = m
        R.ok('C.%s.01 초록 완료 버튼 하단 %.1f ≤ 탭 바 상단 %.1f - 8 → 여유 %.1fpx (≥8)' % (tag, m['done']['b'], m['tabTop'], m['doneGap']),
             m['doneGap'] >= 8, m)
        pg.evaluate("window.scrollTo(0, 99999)"); pg.wait_for_timeout(120)
        sy = pg.evaluate("window.scrollY")
        R.ok('C.%s.02 세로 스크롤 불필요: scrollHeight %d ≤ clientHeight %d · 스크롤 시도 후 scrollY %d' % (tag, m['scrollH'], m['clientH'], sy),
             m['scrollH'] <= m['clientH'] and sy == 0, (m['scrollH'], m['clientH'], sy))
        R.ok('C.%s.03 토글·다이얼·일시정지/＋5분/↺·완료 버튼 모두 화면 안 · 다이얼 %.1fpx · 시간 글자 %.1fpx · 가로 넘침 0' % (tag, m['tt']['h'], m['timeFs']),
             all(x and x['t'] >= 69 and x['b'] <= m['tabTop'] for x in [m['toggle'], m['tt'], m['start'], m['plus'], m['reset'], m['done']]) and m['tt']['h'] >= 110 and m['sw'] == m['iw'], m)
        R.ok('C.%s.04 안내 문구 1줄(줄 수 %d) · “실제 시계” 문구 유지 · 완료 버튼 “완료 체크하고 별점 남기기”' % (tag, m['hintLines']),
             m['hintLines'] == 1 and '실제 시계' in m['hintText'] and pg.evaluate("document.querySelector('#timerDone').textContent.trim()") == '완료 체크하고 별점 남기기', m['hint'])
        if w >= 360:
            R.ok('C.%s.05 세그먼트 높이 %s ≥ 44 · 다음 블록 카드 표시(%s)' % (tag, m['segH'], m['ngDisplay']),
                 all(x >= 44 for x in m['segH']) and m['ngDisplay'] != 'none' and m['ng'] and m['ng']['b'] <= m['tabTop'], (m['segH'], m['ng']))
        else:
            R.ok('C.%s.05 단축 화면: 세그먼트 34px 슬림 · 다음 블록 카드는 접힘(display %s)' % (tag, m['ngDisplay']), m['ngDisplay'] == 'none', m['segH'])
        # 내 타이머로 전환 후에도 한 화면 유지
        pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(420)
        m2 = pg.evaluate(TIMER_JS)
        R.ok('C.%s.06 “내 타이머” 전환 후에도 한 화면: 완료 버튼 여유 %.1fpx · scrollHeight %d ≤ %d · 보정 배지 표시' % (tag, m2['doneGap'], m2['scrollH'], m2['clientH']),
             m2['mode'] == 'manual' and m2['doneGap'] >= 8 and m2['scrollH'] <= m2['clientH'] and pg.evaluate("!document.querySelector('#timerBadge').hidden"), m2)
        pg.click('#timerModeSeg .tm-seg[data-tmode="real"]'); pg.wait_for_timeout(300)
        if (w, h) == (390, 844):
            pg.screenshot(path=str(SHOTS / 'v132-03-timer-390.png'))
        if (w, h) == (412, 915):
            pg.screenshot(path=str(SHOTS / 'v132-04-timer-412x915.png'))
        if (w, h) == (360, 740):
            pg.screenshot(path=str(SHOTS / 'v132-09-timer-360x740.png'))
        if (w, h) == (320, 568):
            pg.screenshot(path=str(SHOTS / 'v132-10-timer-320x568.png'))
        R.ok('C.%s.07 콘솔·페이지 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()


# ═════════════════════════ D. 헤더 대기화면 버튼 ═════════════════════════
HDR_JS = r"""() => {
  const q = s => document.querySelector(s);
  const rr = el => { const b = el.getBoundingClientRect(); return { l: Math.round(b.left * 10) / 10, r: Math.round(b.right * 10) / 10, t: Math.round(b.top * 10) / 10, b: Math.round(b.bottom * 10) / 10, w: Math.round(b.width * 10) / 10, h: Math.round(b.height * 10) / 10 }; };
  const clock = rr(q('.topbar-clock')), now = rr(q('#nowClock')), date = rr(q('#dateChip')), acts = rr(q('.topbar-actions'));
  const kids = [...q('.topbar-actions').children].filter(e => !e.hidden).map(e => ({ id: e.id, ...rr(e), text: e.innerText.replace(/\s+/g, ' ').trim() }));
  const sb = q('#standOpenBtn'), lbl = sb.querySelector('.hn-lbl'), ico = sb.querySelector('.hd-svg');
  return {
    vw: innerWidth, vh: innerHeight, sw: document.documentElement.scrollWidth, hdrH: Math.round(q('#appHeader').getBoundingClientRect().height),
    clockRight: clock.r, actsLeft: acts.l, gap: Math.round((acts.l - clock.r) * 10) / 10,
    kids, kidsOverlap: kids.slice(1).map((k, i) => Math.max(0, Math.round((kids[i].r - k.l) * 10) / 10)),
    stand: { ...rr(sb), lbl: lbl ? lbl.textContent : '', icoSvg: !!ico, icoKids: ico ? ico.querySelectorAll('path,rect,circle').length : 0, icoText: ico ? ico.textContent.trim() : '', lblRect: lbl ? rr(lbl) : null, lblWrap: lbl ? getComputedStyle(lbl).whiteSpace : '', aria: sb.getAttribute('aria-label') },
    dateText: q('#dateChip').textContent, clockText: q('#nowClock').textContent, nowH: now.h, dateH: date.h,
    inView: kids.every(k => k.l >= 0 && k.r <= innerWidth)
  };
}"""


def sec_d(pw, br):
    for (w, h) in [(390, 844), (412, 915), (320, 568)]:
        tag = '%dx%d' % (w, h)
        ctx, pg, errs = fresh(br, w, h)
        m = pg.evaluate(HDR_JS)
        MEASURES['hdr_' + tag] = m
        minW = 44 if w >= 390 else 36
        R.ok('D.%s.01 대기화면 버튼 = 커스텀 SVG 아이콘+글자 라벨 “대기화면” · %s×%s (≥%d×44) · aria 유지' % (tag, m['stand']['w'], m['stand']['h'], minW),
             m['stand']['lbl'] == '대기화면' and m['stand']['icoSvg'] and m['stand']['icoKids'] >= 2 and m['stand']['icoText'] == '' and m['stand']['w'] >= minW and m['stand']['h'] >= 44 and m['stand']['aria'] == '대기화면 모드 열기' and m['stand']['lblWrap'] == 'nowrap' and m['stand']['lblRect']['w'] >= 28, m['stand'])
        R.ok('D.%s.02 헤더 겹침 0: 날짜/시각 ↔ 📅 ↔ 대기화면 ↔ 타이머 (시각·버튼 간격 %.1fpx · 버튼끼리 %s) · 가로 넘침 0' % (tag, m['gap'], m['kidsOverlap']),
             m['gap'] >= 8 and all(v == 0 for v in m['kidsOverlap']) and m['sw'] == m['vw'] and m['inView'] and m['hdrH'] == 69, m)
        R.ok('D.%s.03 시계 한 줄(큰 시각 높이 %.1fpx) · 날짜/시각 텍스트 유지(%s / %s)' % (tag, m['nowH'], m['dateText'], m['clockText']),
             m['nowH'] <= 36 and '12월 24일' in m['dateText'] and re.match(r'^\d{2}:\d{2}$', m['clockText']) is not None, (m['nowH'], m['dateText'], m['clockText']))
        # 버튼을 눌러 대기화면 진입 → 닫기 복귀
        pg.click('#standOpenBtn'); pg.wait_for_timeout(520)
        st = pg.evaluate("({tab: HB.S.tab, stand: document.body.classList.contains('stand-black'), root: !!document.querySelector('#standRoot')})")
        pg.click('#standCloseBtn'); pg.wait_for_timeout(520)
        bk = pg.evaluate("({tab: HB.S.tab, stand: document.body.classList.contains('stand-black')})")
        R.ok('D.%s.04 대기화면 버튼 클릭 → 대기화면 진입(stand-black) → ✕ 닫기 → 오늘 복귀 · stand-black 해제' % tag,
             st['tab'] == 'stand' and st['stand'] and st['root'] and bk['tab'] == 'schedule' and bk['stand'] is False, (st, bk))
        if (w, h) == (390, 844):
            pg.screenshot(path=str(SHOTS / 'v132-11-header-390.png'))
        if (w, h) == (320, 568):
            pg.screenshot(path=str(SHOTS / 'v132-12-header-320.png'))
        R.ok('D.%s.05 콘솔·페이지 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()


# ═════════════════════════ E. 캘린더 대비 ═════════════════════════
CAL_JS = r"""() => {
  const q = s => document.querySelector(s);
  const parse = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2] }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const cells = [...document.querySelectorAll('#modalRoot .cal-cell:not(.empty)')];
  const rows = cells.map(c => {
    const cs = getComputedStyle(c), sp = c.querySelector('span');
    const fg = parse(cs.color), bg = parse(cs.backgroundColor);
    return { d: c.getAttribute('data-gcaldate'), today: c.classList.contains('today'), bg: cs.backgroundColor, color: cs.color, cr: Math.round(ratio(fg, bg) * 100) / 100, l: lum(bg), sw: c.scrollWidth - c.clientWidth };
  });
  const det = q('#modalRoot #gcalDetail');
  let dets = null;
  if (det) {
    const dcs = getComputedStyle(det), dbg = parse(dcs.backgroundColor), dcol = parse(dcs.color);
    const sub = det.querySelector('small, .sheet-sub, p, span');
    dets = { bg: dcs.backgroundColor, color: dcs.color, cr: Math.round(ratio(dcol, dbg) * 100) / 100, lum: lum(dbg), title: det.querySelector('b').textContent.trim(), titleColor: getComputedStyle(det.querySelector('b')).color,
      subText: sub ? sub.textContent.trim() : '', subColor: sub ? getComputedStyle(sub).color : '', subCr: sub ? Math.round(ratio(parse(getComputedStyle(sub).color), dbg) * 100) / 100 : null };
  }
  const sheet = q('#modalRoot .sheet');
  return { n: cells.length, min: Math.min(...rows.map(r => r.cr)), minCell: rows.slice().sort((a, b) => a.cr - b.cr)[0], maxCellLum: Math.max(...rows.map(r => r.l)), minToday: Math.min(...rows.filter(r => r.today).map(r => r.cr)),
    todayBg: rows.find(r => r.today) ? rows.find(r => r.today).bg : null, todayColor: rows.find(r => r.today) ? rows.find(r => r.today).color : null,
    det: dets, sheetBg: sheet ? getComputedStyle(sheet).backgroundColor : null, bodyCls: document.body.className };
}"""


def cal_case(br, scheme, stand, tag):
    ctx, pg, errs = fresh(br, 390, 844, dt=datetime.datetime(2026, 12, 24, 4, 24, 0, tzinfo=KST), color_scheme=scheme)
    if stand:
        pg.click('#standOpenBtn'); pg.wait_for_timeout(520)
    pg.click('#calOpenBtn'); pg.wait_for_timeout(520)
    m = pg.evaluate(CAL_JS)
    MEASURES['cal_' + tag] = m
    rows = pg.evaluate(AUDIT_JS)
    fails = [r for r in rows if r['fail']]
    MEASURES['cal_audit_' + tag] = {'n': len(rows), 'fails': fails[:10]}
    R.ok('E.%s.01 달력 31칸 모두 대비 ≥ 4.5:1 (최소 %.2f · %s) · 오늘 칸 대비 %.2f · 가로 넘침 0' % (tag, m['min'], m['minCell']['d'], m['minToday']),
         m['n'] == 31 and m['min'] >= 4.5 and m['minToday'] >= 4.5 and m['minCell']['sw'] <= 0, m['minCell'])
    R.ok('E.%s.02 상세 박스(%s) 배경/글자 대비 ≥ 4.5:1 (제목 %.2f · 보조 %.2f)' % (tag, m['det']['title'], m['det']['cr'], m['det']['subCr'] if m['det']['subCr'] is not None else 99),
         m['det'] and m['det']['cr'] >= 4.5 and (m['det']['subCr'] is None or m['det']['subCr'] >= 4.5), m['det'])
    R.ok('E.%s.03 시트 전체 텍스트 %d개 대비 감사 실패 0' % (tag, len(rows)), len(fails) == 0, fails[:6])
    if scheme == 'light' and not stand:
        R.ok('E.%s.04 라이트 모드: 날짜 칸 배경이 밝음(최대 휘도 %.2f > 0.5) · 오늘 칸 따뜻한 크림+오렌지 테두리' % (tag, m['maxCellLum']), m['maxCellLum'] > 0.5 and m['sheetBg'] == 'rgb(255, 255, 255)', m['maxCellLum'])
        pg.screenshot(path=str(SHOTS / 'v132-05-calendar-light-390.png'))
    if scheme == 'dark' and not stand:
        R.ok('E.%s.05 다크 모드: 시트·칸·상세 모두 어두운 톤으로 일관(최대 칸 휘도 %.2f < 0.06)' % (tag, m['maxCellLum']), m['maxCellLum'] < 0.06, m['maxCellLum'])
        pg.screenshot(path=str(SHOTS / 'v132-06-calendar-dark-390.png'))
    if stand and scheme == 'light':
        R.ok('E.%s.06 대기화면(저전력 검정) 위에서도 라이트 OS 시트는 라이트 톤 그대로 — 날짜 칸 밝기(최대 휘도 %.2f > 0.5) · 24일 칸 %s / %s' % (tag, m['maxCellLum'], m['todayBg'], m['todayColor']),
             m['maxCellLum'] > 0.5 and m['todayBg'] == 'rgb(253, 233, 223)' and m['todayColor'] == 'rgb(184, 67, 27)', m)
        pg.screenshot(path=str(SHOTS / 'v132-13-calendar-standblack-light-390.png'))
    if stand and scheme == 'dark':
        R.ok('E.%s.06 대기화면(저전력 검정) + 다크 OS: 시트는 다크 톤으로 일관(최대 칸 휘도 %.2f < 0.06) · 대비 최소 %.2f' % (tag, m['maxCellLum'], m['min']),
             m['maxCellLum'] < 0.06 and m['min'] >= 4.5, m['minCell'])
        pg.screenshot(path=str(SHOTS / 'v132-14-calendar-standblack-dark-390.png'))
    R.ok('E.%s.07 콘솔·페이지 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


def sec_e(pw, br):
    cal_case(br, 'light', False, 'light')
    cal_case(br, 'dark', False, 'dark')
    cal_case(br, 'light', True, 'standblack_light')
    cal_case(br, 'dark', True, 'standblack_dark')
    # 전 탭 대비 감사 (라이트 · 다크)
    for scheme in ['light', 'dark']:
        ctx, pg, errs = fresh(br, 390, 844, dt=datetime.datetime(2026, 12, 24, 4, 24, 0, tzinfo=KST), color_scheme=scheme)
        for tab in ['schedule', 'timer', 'edit', 'nag', 'family']:
            pg.click('#tabbarInner [data-tab="%s"]' % tab); pg.wait_for_timeout(460)
            rows = pg.evaluate(AUDIT_JS)
            fails = [r for r in rows if r['fail']]
            MEASURES['tab_audit_%s_%s' % (scheme, tab)] = {'n': len(rows), 'fails': fails[:8]}
            R.ok('E.%s/%s 탭: 보이는 텍스트 %d개 WCAG 대비 ≥ 4.5:1(큰 글씨 3.0) 실패 %d' % (scheme, tab, len(rows), len(fails)), len(fails) == 0 and len(rows) > 10, fails[:5])
        R.ok('E.%s 전 탭 감사 오류 0' % scheme, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()


def main():
    serve(8990)
    with sync_playwright() as pw:
        br = launch(pw)
        for name, fn in [('A', sec_a), ('B', sec_b), ('C', sec_c), ('D', sec_d), ('E', sec_e)]:
            try:
                fn(pw, br)
            except Exception as e:
                import traceback; traceback.print_exc()
                R.err('%s 섹션 예외' % name, e)
        br.close()
    p, t = R.summary()
    out = {'pass': p, 'total': t, 'results': R.results, 'measures': MEASURES, 'errors': R.errors}
    (HERE / 'results-v13_2.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0 if p == t else 1


if __name__ == '__main__':
    sys.exit(main())
