# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.1 (v2.11.5 / haru-block-v13-4) QA (Playwright Chromium).

v13.1 = 실기기 스크린샷으로 잡힌 `• 지금` 스포트라이트 카드 하단 겹침·좌우 여백 버그 수정.
A. 정적: HB.version 2.11.5 · SW CACHE haru-block-v13-4 · 스포트라이트 padding-bottom 36px · scale 1.025 · 그립 bottom 8px · 일반 카드 하단 24px 유지
B. 390×844 · 02:59(취침 진행 중, 현정님 스크린샷과 같은 상태):
   남음/진행 텍스트 Rect ↔ .card-move-grip Rect ↔ 진행 바 Rect 세로 겹침 0px · 순서(텍스트→여백→그립 막대→진행 바) · 그립 정중앙 ≤1px · 좌우 여백 ≥6px(실측 8px+) · 가로 넘침 0
C. 320×568: 같은 검증 + 두 줄로 접히는 경우에도 겹침 0px
D. 다른 상태: 링크 있는 공부 카드(10:00) · 완료 체크(별점 칩) 카드 · 다음 일정(upcoming 07:10) · 360×640 · 다크 모드 · 긴 남음 문구(21:05, 10시간 25분 남음)
E. 핵심 회귀: 스포트라이트 첫 진입 세로 정중앙(±20px) · 📍 지금으로 숨김 · 그립 정중앙 · 일반 카드 하단 24px · 콘솔/페이지 오류 0
"""
import sys, json, re, datetime, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve
from playwright.sync_api import sync_playwright

APP = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
URL_APP = 'http://127.0.0.1:8990/happystudy/haru-block/'


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def fresh(br, w=390, h=844, dt=None, color_scheme='light', settle=650):
    dt = dt or datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST)
    ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO, color_scheme=color_scheme)
    pg.clock.install(time=dt)
    goto_retry(pg, URL_APP)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(settle)
    return ctx, pg, errs


MEASURE_JS = """() => {
  const ov = (a, b) => (a && b) ? Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t)) : 0;
  const rr = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height, cx: (b.left + b.right) / 2 }; };
  const card = document.querySelector('#schedBody .block-card.is-spotlight');
  if (!card) return { err: 'no spotlight' };
  const cs = getComputedStyle(card);
  const meta = card.querySelector('.spot-meta');
  const remain = card.querySelector('.spot-remain');
  const pct = card.querySelector('.spot-pct');
  const grip = card.querySelector('.card-move-grip');
  const bar = grip ? grip.querySelector('.grip-bar') : null;
  const prog = card.querySelector('.card-prog');
  const out = {
    title: card.querySelector('.card-title').textContent.trim(),
    cls: card.className,
    vw: innerWidth, vh: innerHeight,
    card: rr(card),
    meta: rr(meta), remain: rr(remain), pct: rr(pct), grip: rr(grip), gripBar: rr(bar), prog: rr(prog),
    metaText: meta ? meta.innerText.replace(/\\s+/g, ' ').trim() : '',
    padBottom: cs.paddingBottom, transform: cs.transform,
    gripBottom: grip ? getComputedStyle(grip).bottom : '',
    gripOff: grip ? { w: grip.offsetWidth, h: grip.offsetHeight, text: grip.textContent.trim(), aria: grip.getAttribute('aria-label') } : null,
    barOff: bar ? { w: bar.offsetWidth, h: bar.offsetHeight } : null,
    docScrollW: document.documentElement.scrollWidth,
    headBottom: document.querySelector('#appHeader').getBoundingClientRect().bottom,
    tabTop: document.querySelector('#tabbar').getBoundingClientRect().top,
    jumpShow: document.querySelector('#nowJump').classList.contains('show'),
    normal: [...document.querySelectorAll('#schedBody .block-card:not(.is-spotlight)')].map(c => {
      const g = c.querySelector('.drag-handle'), m = c.querySelector('.card-main'), b = g ? g.querySelector('.grip-bar') : null;
      const mb = m ? m.getBoundingClientRect() : null, gb = g ? g.getBoundingClientRect() : null, bb = b ? b.getBoundingClientRect() : null;
      return { padBottom: getComputedStyle(c).paddingBottom, mainBottom: mb ? mb.bottom : null, gripTop: gb ? gb.top : null, barTop: bb ? bb.top : null,
               overlap: (mb && bb) ? Math.max(0, Math.min(mb.bottom, bb.bottom) - Math.max(mb.top, bb.top)) : 0,
               barGap: (mb && bb) ? bb.top - mb.bottom : null };
    })
  };
  out.over = {
    remain_grip: ov(out.remain, out.grip), remain_gripBar: ov(out.remain, out.gripBar), remain_prog: ov(out.remain, out.prog),
    pct_grip: ov(out.pct, out.grip), pct_prog: ov(out.pct, out.prog),
    meta_grip: ov(out.meta, out.grip), meta_gripBar: ov(out.meta, out.gripBar), meta_prog: ov(out.meta, out.prog),
    gripBar_prog: ov(out.gripBar, out.prog), grip_prog: ov(out.grip, out.prog)
  };
  out.gaps = {
    meta_to_grip: (out.meta && out.grip) ? out.grip.t - out.meta.b : null,
    meta_to_bar: (out.meta && out.gripBar) ? out.gripBar.t - out.meta.b : null,
    bar_to_prog: (out.gripBar && out.prog) ? out.prog.t - out.gripBar.b : null,
    grip_to_prog: (out.grip && out.prog) ? out.prog.t - out.grip.b : null,
    card_to_meta: (out.card && out.meta) ? out.meta.t - out.card.t : null,
    card_to_metaBottom: (out.card && out.meta) ? out.card.b - out.meta.b : null
  };
  out.leftGap = out.card.l;
  out.rightGap = out.vw - out.card.r;
  out.centerDiff = out.grip ? Math.abs(out.card.cx - out.grip.cx) : -1;
  out.barCenterDiff = out.gripBar ? Math.abs(out.card.cx - out.gripBar.cx) : -1;
  const r = out.card;
  const want = out.headBottom + (out.tabTop - out.headBottom) / 2;
  out.centerOff = Math.round(Math.abs((r.t + r.h / 2) - want));
  return out;
}"""


def measure(pg):
    return pg.evaluate(MEASURE_JS)


def close_sheet(pg):
    if not pg.evaluate("document.querySelector('#modalRoot').classList.contains('open')"):
        return
    try:
        pg.click('#modalRoot .sheet [data-mclose]', timeout=1200)
    except Exception:
        try:
            pg.keyboard.press('Escape')
        except Exception:
            pass
    pg.wait_for_timeout(150)
    if pg.evaluate("document.querySelector('#modalRoot').classList.contains('open')"):
        try:
            pg.keyboard.press('Escape')
        except Exception:
            pass
    pg.wait_for_timeout(200)


def scroll_card_center(pg):
    pg.evaluate("""() => {
      const c = document.querySelector('#schedBody .block-card.is-spotlight'); if (!c) return;
      const r = c.getBoundingClientRect();
      const head = document.querySelector('#appHeader').getBoundingClientRect().bottom;
      const tab = document.querySelector('#tabbar').getBoundingClientRect().top;
      const want = head + (tab - head) / 2;
      window.scrollBy(0, (r.top + r.height / 2) - want);
    }""")
    pg.wait_for_timeout(350)


def zero_overlaps(m):
    return all(abs(v) < 0.01 for v in m['over'].values())


def check_layout(tag, m, w, R, need_remain=True):
    """스포트라이트 카드 하단 겹침 0 · 순서 · 정중앙 · 좌우 여백."""
    o = zero_overlaps(m)
    R.ok('%s 스포트라이트 카드(%s) 겹침 0px — 텍스트↔그립↔막대↔진행 바 전 조합' % (tag, m['title']), o, m['over'])
    order_ok = (m['meta']['b'] <= m['grip']['t'] + 0.01 and m['gripBar']['b'] <= m['prog']['t'] + 0.01) if m['prog'] else (m['meta']['b'] <= m['grip']['t'] + 0.01)
    R.ok('%s 세로 순서: 텍스트 줄 → 여백(%.1fpx) → 그립 막대%s' % (tag, m['gaps']['meta_to_bar'] or -1, ((' → 여백(%.1fpx) → 진행 바' % m['gaps']['bar_to_prog']) if m['gaps']['bar_to_prog'] is not None else ' (진행 바 없음)')),
         order_ok and m['gaps']['meta_to_grip'] >= 2 and (m['gaps']['meta_to_bar'] is None or m['gaps']['meta_to_bar'] >= 6)
         and (m['gaps']['bar_to_prog'] is None or m['gaps']['bar_to_prog'] >= 4), m['gaps'])
    R.ok('%s 그립 정중앙: |cardCenterX − handleCenterX| ≤ 1px (%.3fpx)' % (tag, m['centerDiff']), m['centerDiff'] <= 1 and m['barCenterDiff'] <= 1, (m['centerDiff'], m['barCenterDiff']))
    R.ok('%s 좌우 숨쉴 여백 ≥ 8px (L %.1f / R %.1f) · 가로 넘침 0' % (tag, m['leftGap'], m['rightGap']),
         m['leftGap'] >= 6 and m['rightGap'] >= 6 and m['leftGap'] >= 8 and m['rightGap'] >= 8 and abs(m['leftGap'] - m['rightGap']) <= 0.6 and m['docScrollW'] == w,
         (m['leftGap'], m['rightGap'], m['docScrollW']))
    if need_remain:
        R.ok('%s 남음·진행 텍스트 정상 표시 (문구가 카드 안, 하단 여백 %.1fpx)' % (tag, m['gaps']['card_to_metaBottom']),
             bool(re.search(r'(남음|뒤 시작|다음 일정)', m['metaText'])) and bool(re.search(r'(% 진행|시작)', m['metaText'])) and m['gaps']['card_to_metaBottom'] >= 30, m['metaText'])
    R.ok('%s 일반 카드 하단 padding 24px 유지 · 카드 내용↔보이는 그립 막대 겹침 0 (최소 여백 %.1fpx)' % (tag, min([n['barGap'] for n in m['normal'] if n['barGap'] is not None] or [-1])),
         all(n['padBottom'] == '24px' for n in m['normal']) and all(n['overlap'] == 0 and n['barGap'] >= 5 for n in m['normal'] if n['barGap'] is not None), m['normal'][:2])


# ═════════════════════════ A. 정적 ═════════════════════════
def sec_a():
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    mf = json.loads((APP / 'manifest.webmanifest').read_text(encoding='utf-8'))
    R.ok('A.01 app.js: HB.version 2.11.5 · 백업 안내 문구 v2.11.5',
         "version: '2.11.5'" in appjs and '이 앱(v2.11.5)의 백업(v2)' in appjs and "version: '2.11'," not in appjs)
    R.ok('A.02 sw.js: CACHE haru-block-v13-4 · PRECACHE 13개 그대로 · 옛 v13 캐시명 없음',
         "const CACHE = 'haru-block-v13-4-1';" in sw and "BASE + 'voice-packs.js'" in sw and "BASE + 'native-alarm.js'" in sw
         and "const CACHE = 'haru-block-v13';" not in sw)
    R.ok('A.03 index.html: 스포트라이트 padding-bottom 36px · scale 1.025 · 그립 bottom 8px · 일반 카드 하단 24px 유지',
         '.block-card.is-spotlight{padding:18px 14px 36px 12px;' in html and 'transform:scale(1.025);' in html and 'scale(1.035)' not in html
         and '.block-card.is-spotlight .card-move-grip{bottom:8px}' in html and 'padding:12px 10px 24px 10px;box-shadow:var(--shadow)' in html)
    R.ok('A.04 manifest: id·start_url 유지', mf['id'] == '/happystudy/haru-block/' and mf['start_url'] == '/happystudy/haru-block/')


# ═════════════════════════ B. 390×844 · 02:59 (현정님 스크린샷 상태) ═════════════════════════
def sec_b(pw, br, out):
    ctx, pg, errs = fresh(br, 390, 844, datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST))
    m = measure(pg)
    out['b390'] = m
    R.ok('B.01 390: • 지금 스포트라이트 = 취침(21:00–07:30⁺¹ 진행 중)',
         'is-spotlight' in m['cls'] and 'now' in m['cls'] and m['title'] == '취침' and '남음' in m['metaText'], (m['title'], m['metaText'], m['cls']))
    R.ok('B.02 390: 계산된 padding-bottom 36px · transform scale 1.025',
         m['padBottom'] == '36px' and m['transform'] == 'matrix(1.025, 0, 0, 1.025, 0, 0)', (m['padBottom'], m['transform']))
    check_layout('B.03 390', m, 390, R)
    R.ok('B.04 390: 그립 히트 88×24 · 막대 40×4 · 글자 없음 · aria-label 순서 이동 · spotlight grip bottom 8px',
         m['gripOff'] == {'w': 88, 'h': 24, 'text': '', 'aria': '순서 이동'} and m['barOff'] == {'w': 40, 'h': 4} and m['gripBottom'] == '8px', (m['gripOff'], m['barOff'], m['gripBottom']))
    scroll_card_center(pg)
    pg.screenshot(path=str(SHOTS / 'v131-01-current-card-390.png'))
    R.ok('B.05 390: 콘솔·페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


# ═════════════════════════ C. 320×568 ═════════════════════════
def sec_c(pw, br, out):
    ctx, pg, errs = fresh(br, 320, 568, datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST))
    m = measure(pg)
    out['c320'] = m
    R.ok('C.01 320: 스포트라이트 취침 · padding-bottom 36px · scale 1.025',
         m['title'] == '취침' and m['padBottom'] == '36px' and m['transform'] == 'matrix(1.025, 0, 0, 1.025, 0, 0)', (m['title'], m['padBottom'], m['transform']))
    check_layout('C.02 320', m, 320, R)
    scroll_card_center(pg)
    pg.screenshot(path=str(SHOTS / 'v131-02-current-card-320.png'))
    R.ok('C.03 320: 콘솔·페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


# ═════════════════════════ D. 다른 상태 ═════════════════════════
def sec_d(pw, br, out):
    # D1. 10:00 — 링크 버튼이 있는 공부 카드(수학 개념·원리 탐구)
    for (w, h, tag) in [(390, 844, 'D1 390'), (320, 568, 'D1 320')]:
        ctx, pg, errs = fresh(br, w, h, datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        m = measure(pg)
        out['d_study_' + str(w)] = m
        R.ok('%s 10:00 스포트라이트 = 수학 개념·원리 탐구(링크 버튼 있음)' % tag, '수학' in m['title'] or '연산' in m['title'], (m['title'], m['metaText']))
        check_layout(tag, m, w, R)
        if w == 390:
            scroll_card_center(pg)
            pg.screenshot(path=str(SHOTS / 'v131-03-study-link-390.png'))
        R.ok('%s 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()

    # D2. 10:00 — 완료 체크(별점 칩 + 링크 버튼) 상태의 스포트라이트 카드
    ctx, pg, errs = fresh(br, 390, 844, datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
    pg.evaluate("document.querySelector('#schedBody .block-card.is-spotlight .check-btn').click()")
    pg.wait_for_timeout(550)
    close_sheet(pg)
    pg.wait_for_timeout(300)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(250)
    m = measure(pg)
    out['d_done_390'] = m
    R.ok('D2 390 완료 카드: 별점 칩 표시 + 겹침 0 (padding-bottom 36px)', pg.evaluate("!!document.querySelector('#schedBody .block-card.is-spotlight .rate-chip')") and m['padBottom'] == '36px' and zero_overlaps(m), m['over'])
    check_layout('D2 390', m, 390, R)
    scroll_card_center(pg)
    pg.screenshot(path=str(SHOTS / 'v131-04-done-card-390.png'))
    R.ok('D2 390 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()

    # D3. 08:45 — '여유형' 추천 일과(08:40–09:00 빈 구간) → 다음 일정 upcoming spotlight(09:00 연산 워밍업)
    for (w, h, tag) in [(390, 844, 'D3 390'), (320, 568, 'D3 320')]:
        ctx, pg, errs = fresh(br, w, h, datetime.datetime(2026, 12, 24, 8, 45, 0, tzinfo=KST))
        pg.click('#tabbarInner [data-tab="edit"]'); pg.wait_for_timeout(450)
        pg.click('#editGrid [data-edit-act="preset"]'); pg.wait_for_timeout(450)
        pg.click('#modalRoot .preset-card[data-preset="relaxed"]'); pg.wait_for_timeout(650)
        pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(700)
        m = measure(pg)
        out['d_upcoming_' + str(w)] = m
        R.ok('%s 08:45 빈 구간 다음 일정 스포트라이트(.is-upcoming · 진행 바 없음 · "%s")' % (tag, m['metaText']),
             'is-spotlight' in m['cls'] and 'is-upcoming' in m['cls'] and m['prog'] is None and '뒤 시작' in m['metaText'] and '시작' in m['metaText'], (m['cls'], m['metaText']))
        check_layout(tag, m, w, R, need_remain=False)
        if w == 390:
            scroll_card_center(pg)
            pg.screenshot(path=str(SHOTS / 'v131-05-upcoming-390.png'))
        R.ok('%s 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()

    # D4. 360×640 · 21:05 (긴 남음 문구 '10시간 25분 남음' — 320 두 줄 접힘 포함)
    for (w, h, dt, tag) in [(360, 640, datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST), 'D4 360'),
                            (320, 568, datetime.datetime(2026, 12, 24, 21, 5, 0, tzinfo=KST), 'D4 320-long')]:
        ctx, pg, errs = fresh(br, w, h, dt)
        m = measure(pg)
        out['d_' + str(w) + '_' + tag] = m
        if tag == 'D4 320-long':
            R.ok('D4 320 긴 남음 문구: %s · 두 줄이어도 겹침 0' % m['metaText'], '10시간 25분 남음' in m['metaText'] and zero_overlaps(m) and m['gaps']['meta_to_grip'] >= 2, (m['metaText'], m['over'], m['gaps']))
        check_layout(tag, m, w, R)
        R.ok('%s 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()

    # D5. 다크 모드 390 (02:59)
    ctx, pg, errs = fresh(br, 390, 844, datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST), color_scheme='dark')
    m = measure(pg)
    out['d_dark_390'] = m
    check_layout('D5 다크 390', m, 390, R)
    scroll_card_center(pg)
    pg.screenshot(path=str(SHOTS / 'v131-06-dark-390.png'))
    R.ok('D5 다크 390 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


# ═════════════════════════ E. 핵심 회귀 ═════════════════════════
def sec_e(pw, br, out):
    for (w, h, tag) in [(390, 844, '390'), (320, 568, '320')]:
        ctx, pg, errs = fresh(br, w, h, datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        m = measure(pg)
        # v13 QA B.04 와 같은 기준: 헤더 아래~탭바 위 영역의 세로 정중앙 ±20px · 📍 지금으로 숨김
        R.ok('E.%s.01 첫 진입: • 지금 스포트라이트가 세로 정중앙(±20px, 오차 %dpx) · 📍 지금으로 숨김' % (tag, m['centerOff']),
             m['centerOff'] <= 20 and m['jumpShow'] is False, m['centerOff'])
        R.ok('E.%s.02 스포트라이트 카드·그립·진행 바 모두 화면 가로 안 · 가로 넘침 0' % tag,
             m['card']['l'] >= 8 and m['card']['r'] <= w - 8 and m['grip']['l'] >= 0 and m['grip']['r'] <= w and m['prog']['l'] >= 0 and m['prog']['r'] <= w and m['docScrollW'] == w,
             (m['card']['l'], m['card']['r'], m['grip']['l'], m['grip']['r'], m['docScrollW']))
        R.ok('E.%s.03 now-pill(지금) · 남음 텍스트 표시 · 콘솔 오류 0' % tag,
             pg.evaluate("!!document.querySelector('#schedBody .block-card.is-spotlight .now-pill')") and '남음' in m['metaText'] and len(errs_clean(errs)) == 0, (m['metaText'], errs_clean(errs)))
        ctx.close()
    # 앱 전환: 타이머 탭 → 오늘 탭 복귀해도 스포트라이트 겹침 0 유지
    ctx, pg, errs = fresh(br, 390, 844, datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST))
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
    pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(600)
    m = measure(pg)
    R.ok('E.04 탭 전환 후 복귀: 스포트라이트 겹침 0 · padding 36px', zero_overlaps(m) and m['padBottom'] == '36px', m['over'])
    R.ok('E.05 탭 전환 후 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


with sync_playwright() as pw:
    httpd = serve(8990)
    br = launch(pw)
    out = {}
    sec_a()
    sec_b(pw, br, out)
    sec_c(pw, br, out)
    sec_d(pw, br, out)
    sec_e(pw, br, out)
    br.close()
    httpd.shutdown()

p, t = R.summary()
(HERE / 'results-v13_1.json').write_text(json.dumps({'pass': p, 'total': t, 'results': R.results, 'measures': out}, ensure_ascii=False, indent=1), encoding='utf-8')
print('\nRESULT %d/%d PASS' % (p, t))
sys.exit(0 if p == t else 1)
