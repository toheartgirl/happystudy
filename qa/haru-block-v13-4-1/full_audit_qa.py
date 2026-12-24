# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.4 전수 독립 QA (코덱스·지피티 몫까지 직접 실행 검수).

화면 3종: 412×915 · 390×844 · 320×568
테마 2종: light · dark (+ 대기화면 stand-black 켜고 끄기)
점검: 5개 탭 전부 + 주요 시트/모달 14종 + 대기화면
기준:
  · 모든 텍스트 WCAG 대비 >= 4.5:1 (라이트·다크)
  · 가로 넘침 0 · 버튼/카드 겹침·잘림 0 · 터치 영역(주요 44px+) 확인
  · 타이머 탭 한 화면 수납 · • 지금 카드 세로 정중앙 · 슬림 드래그 핸들 정중앙
"""
import sys, json, re, datetime
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve, URL
from contrast_helper import AUDIT_JS
from playwright.sync_api import sync_playwright

KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
# 전수 감사용: 내 목소리 2개 + 하나 선택 + 1단계 녹음 기록(상태 표시 검사용)
SEED = """
(function(){
  try {
    if (!localStorage.getItem('__auditSeed')) {
      localStorage.setItem('hb:customVoices:v1', JSON.stringify([
        { id: 'aud1', name: '엄마 목소리', emoji: '👩', desc: '부드럽게 깨워 주는 진짜 엄마 목소리', createdAt: 1 },
        { id: 'aud2', name: '아빠 목소리', emoji: '👨', desc: '', createdAt: 2 }
      ]));
      localStorage.setItem('hb:nagCustomVoice', JSON.stringify('aud1'));
      localStorage.setItem('hb:recs:v1', JSON.stringify({ 'custom:aud1|math|start': { sec: 2, at: 1 } }));
      localStorage.setItem('__auditSeed', '1');
    }
  } catch (e) {}
})();
"""

STATE_JS = r"""() => {
  const iw = innerWidth, ih = innerHeight;
  const de = document.documentElement, b = document.body;
  const open = document.querySelector('#modalRoot.open');
  const scope = open ? (open.querySelector('.sheet') || open) : document.body;
  const inHScroll = el => { let e = el.parentElement; while (e) { const cs = getComputedStyle(e); if (/(auto|scroll)/.test(cs.overflowX) && e.scrollWidth > e.clientWidth + 1) return true; e = e.parentElement; } return false; };
  const escapes = [];
  scope.querySelectorAll('*').forEach(e => {
    if (['SCRIPT','STYLE','SVG','PATH','CIRCLE','LINE','DEFS','G','RECT'].includes(e.tagName)) return;
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return;
    if (e.closest('[hidden]')) return;
    if (e.closest('#dragGhost') || e.closest('#confettiLayer')) return;
    if (r.right > iw + 0.6 || r.left < -0.6) {
      if (!inHScroll(e)) escapes.push({ t: e.tagName, c: (e.className || '').toString().slice(0, 34), id: e.id, l: Math.round(r.left), r: Math.round(r.right), txt: (e.textContent || '').trim().slice(0, 18) });
    }
  });
  // 글자 잘림: 버튼·제목 등에서 내용이 상자를 넘음
  const clipped = [];
  scope.querySelectorAll('.btn, .tab-btn, .sect-title, .sheet-title, .cv-name, .cv-meta, .sum-chip, .chip, .stage-when, .gate-key, .vp-tab, .cat-chip').forEach(e => {
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return;
    if (e.closest('[hidden]')) return;
    if (e.scrollWidth > e.clientWidth + 2 && e.scrollWidth > 0) clipped.push({ c: (e.className || '').toString().slice(0, 34), id: e.id, sw: e.scrollWidth, cw: e.clientWidth, txt: (e.textContent || '').trim().slice(0, 20) });
  });
  // 같은 그룹 안 요소끼리 겹침
  const groups = ['#tabbarInner .tab-btn', '#todaySummary .sum-chip', '.tone-grid .tone-card', '.cv-grid .cv-card', '.stage-list .stage-card', '.block-card', '.nag-mainbtns .btn', '#appHeader .topbar > *'];
  const overlaps = [];
  groups.forEach(sel => {
    const els = [...document.querySelectorAll(sel)].filter(e => { const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); return cs.display !== 'none' && r.width > 1 && r.height > 1 && !e.closest('[hidden]'); });
    const rs = els.map(e => e.getBoundingClientRect());
    for (let i = 1; i < rs.length; i++) {
      const a = rs[i - 1], c = rs[i];
      const ox = Math.min(a.right, c.right) - Math.max(a.left, c.left);
      const oy = Math.min(a.bottom, c.bottom) - Math.max(a.top, c.top);
      if (ox > 1 && oy > 1) overlaps.push({ sel: sel, i: i, ox: Math.round(ox), oy: Math.round(oy) });
    }
  });
  // 터치 영역: 보이는 주요 조작 요소
  const inter = [...scope.querySelectorAll('button, [role="button"], input:not([type=hidden]), select, textarea, a[href]')].filter(e => {
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return false;
    const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false;
    if (e.closest('[hidden]')) return false;
    if (e.closest('.cat-scroll') || e.closest('.vp-tabs') || e.closest('.set-scroll') || e.closest('.tp-grid') || e.closest('.cal-grid')) return false;
    return true;
  });
  const tiny = inter.map(e => { const r = e.getBoundingClientRect(); return { h: Math.round(r.height), w: Math.round(r.width), t: (e.innerText || e.getAttribute('aria-label') || e.id || '').replace(/\s+/g, ' ').trim().slice(0, 16) }; }).filter(x => x.h < 36 || x.w < 24);
  const under44 = inter.filter(e => { const r = e.getBoundingClientRect(); return r.height < 43.5 || r.width < 43.5; }).length;
  const sheet = open ? open.querySelector('.sheet') : null;
  const sheetRect = sheet ? (() => { const r = sheet.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), sw: sheet.scrollWidth, cw: sheet.clientWidth }; })() : null;
  const tabs = [...document.querySelectorAll('#tabbarInner .tab-btn')].map(e => { const r = e.getBoundingClientRect(); return { l: r.left, r: r.right, b: r.bottom }; });
  let tabOverlap = 0; for (let i = 1; i < tabs.length; i++) if (tabs[i].l < tabs[i - 1].r - 0.5) tabOverlap++;
  const tabInside = tabs.length === 5 && tabs.every(t => t.l >= -0.5 && t.r <= iw + 0.5 && t.b <= ih + 0.5);
  const tabbar = document.querySelector('#tabbar').getBoundingClientRect();
  const hdr = document.querySelector('#appHeader').getBoundingClientRect();
  const cssBg = getComputedStyle(b).backgroundColor;
  const title = open ? ((open.querySelector('.sheet-title') || {}).textContent || '') : '';
  return { iw: iw, ih: ih, sw: de.scrollWidth, bsw: b.scrollWidth, cw: de.clientWidth, escapes: escapes.slice(0, 6), nEscapes: escapes.length,
    clipped: clipped.slice(0, 6), nClipped: clipped.length, overlaps: overlaps.slice(0, 6), nOverlaps: overlaps.length,
    interCount: inter.length, tiny: tiny.slice(0, 8), tinyCount: tiny.length, under44: under44, sheetRect: sheetRect, title: title.trim(),
    tabOverlap: tabOverlap, tabInside: tabInside, tabs: tabs.length, hdrH: Math.round(hdr.height), tabTop: Math.round(tabbar.top), tabH: Math.round(tabbar.height),
    modalOpen: !!open, bodyCls: b.className, bg: cssBg };
}"""

SPOT_JS = r"""() => {
  const q = s => document.querySelector(s);
  const card = q('#schedBody .block-card.is-spotlight');
  const grip = card ? card.querySelector('.card-move-grip') : null, bar = grip ? grip.querySelector('.grip-bar') : null;
  const meta = card ? card.querySelector('.spot-meta') : null, remain = card ? card.querySelector('.spot-remain') : null, pct = card ? card.querySelector('.spot-pct') : null, prog = card ? card.querySelector('.card-prog') : null;
  const rr = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top, b: b.bottom, h: b.height, cx: (b.left + b.right) / 2 }; };
  const ov = (a, b) => (a && b) ? Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t)) : 0;
  const head = q('#appHeader').getBoundingClientRect().bottom, tab = q('#tabbar').getBoundingClientRect().top;
  const C = rr(card), G = rr(grip);
  const out = { v: HB.version, tab: HB.S.tab, sw: document.documentElement.scrollWidth, iw: innerWidth, cardTitle: card ? card.querySelector('.card-title').textContent.trim() : '',
    padBottom: card ? getComputedStyle(card).paddingBottom : '', transform: card ? getComputedStyle(card).transform : '' };
  if (C) {
    out.centerDiff = Math.round(Math.abs(C.cx - G.cx) * 100) / 100;
    out.centerOff = Math.round(Math.abs((C.t + C.h / 2) - (head + (tab - head) / 2)) * 100) / 100;
    out.leftGap = Math.round(C.l * 10) / 10; out.rightGap = Math.round((innerWidth - C.r) * 10) / 10;
    out.over = { remain_grip: ov(rr(remain), G), pct_grip: ov(rr(pct), G), meta_grip: ov(rr(meta), G), meta_prog: ov(rr(meta), rr(prog)), grip_prog: ov(G, rr(prog)) };
  }
  return out;
}"""

TIMER_JS = r"""() => {
  const q = s => document.querySelector(s);
  const tb = q('#tabbar').getBoundingClientRect(), d = q('#timerDone').getBoundingClientRect();
  return { tabTop: Math.round(tb.top * 10) / 10, doneBottom: Math.round(d.bottom * 10) / 10, gap: Math.round((tb.top - d.bottom) * 10) / 10,
    scrollH: document.documentElement.scrollHeight, clientH: document.documentElement.clientHeight, sw: document.documentElement.scrollWidth, iw: innerWidth,
    tt: Math.round(q('#ttBox').getBoundingClientRect().height) };
}"""


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def goto_app(br, w, h, scheme, dt, seed=False):
    ctx, pg, errs = new_page(br, width=w, height=h, color_scheme=scheme, init_script=NOAUDIO + (SEED if seed else ''))
    pg.clock.install(time=datetime.datetime(*dt, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(550)
    return ctx, pg, errs


def contrast(pg):
    rows = pg.evaluate(AUDIT_JS)
    fails = [r for r in rows if r['cr'] < 4.5]
    mn = min([r['cr'] for r in rows], default=99)
    return len(rows), mn, fails


def close_all(pg, tries=4):
    for _ in range(tries):
        if pg.evaluate("!!document.querySelector('#modalRoot.open')"):
            pg.keyboard.press('Escape')
            pg.wait_for_timeout(120)
        else:
            break


def check_state(pg, tag, w, h, scheme, R):
    st = pg.evaluate(STATE_JS)
    nrows, mn, fails = contrast(pg)
    ok = (st['sw'] <= w and st['bsw'] <= w and st['nEscapes'] == 0 and st['nClipped'] == 0 and st['nOverlaps'] == 0
          and st['tabOverlap'] == 0 and st['tabInside'] and len(fails) == 0)
    R.ok('%s %dx%d %s · 대비 %d개 최소 %.2f 실패 %d · 넘침 %d · 잘림 %d · 겹침 %d · 탭 %s' % (tag, w, h, scheme, nrows, mn, len(fails), st['nEscapes'], st['nClipped'], st['nOverlaps'], 'OK' if st['tabInside'] and st['tabOverlap'] == 0 else 'BAD'),
         ok, {'fails': fails[:4], 'escapes': st['escapes'], 'clipped': st['clipped'], 'overlaps': st['overlaps'], 'sw': st['sw'], 'iw': st['iw'], 'title': st['title']})
    return st, mn, fails


SHEETS = [
    ('calendar', '캘린더', 'click', '#calOpenBtn'),
    ('gate', '보호자 확인', 'js', "HB.openGate('잔소리 편집·녹음 삭제는 보호자 확인이 필요해요', null)"),
    ('backup', '백업', 'js', "HB.openBackupSheet()"),
    ('voicepacks', '52종 말투 팩', 'js', "HB.openVoicePackSheet()"),
    ('customvoice-new', '새 목소리 만들기', 'js', "HB.openCustomVoiceSheet(null)"),
    ('customvoice-edit', '목소리 수정', 'js', "HB.openCustomVoiceSheet('aud1')"),
    ('rec', '녹음', 'js', "document.querySelector('.stage-card[data-stage=\"before\"] .rec-btn, .stage-card[data-stage=\"before\"] .rec-edit-btn').click()"),
    ('sets', '세트·요일·날짜', 'js', "HB.openSetsSheet()"),
    ('goals', '목표', 'js', "HB.openGoalsSheet()"),
    ('dday', '디데이', 'js', "HB.openDdaySheet('')"),
    ('stats', '공부 시간 통계', 'js', "HB.openStatsSheet()"),
    ('nightreview', '밤 1분 정리', 'js', "HB.openNightReview()"),
    ('todoedit', '할 일 편집', 'js', "(function(){ const k = HB.getTodos().length ? HB.getTodos()[HB.getTodos().length-1].id : ''; HB.openTodoSheet(k); })()"),
    ('timepicker', '시간 선택', 'js', "(function(){ HB.openEditSheet({ mode: HB.S.mode, blockId: null, ctx: 'kid' }); setTimeout(function(){ var b = document.querySelector('#editStart'); if (b) b.click(); }, 120); })()"),
    ('menu', '정리', 'click_edit', '#menuBtn'),
    ('alarmsheet', '알람 · 스케줄 퀵 제어', 'js', "HB.openAlarmControlSheet()"),
    ('alarmsheet-mute', '알람 · 스케줄 퀵 제어', 'js', "(function(){ HB.setAlarmControl('mute','today'); HB.openAlarmControlSheet(); })()"),
    ('alarmsheet-pause-date', '알람 · 스케줄 퀵 제어', 'js', "(function(){ HB.setAlarmControl('pause','date','2026-12-27'); HB.openAlarmControlSheet(); })()"),
]


def run_combo(pw, w, h, scheme):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_app(br, w, h, scheme, (2026, 12, 24, 10, 0, 0), seed=True)
        # 기본 오늘 화면 스포트라이트 정중앙·그립 중앙
        sp = pg.evaluate(SPOT_JS)
        R.ok('S %dx%d %s 오늘 첫 화면: 스포트라이트 정중앙 |오차| %.2fpx ≤ 4 · 그립 정중앙 %.2f ≤ 1 · 겹침 0 · 좌우 여백 ≥ 8' % (w, h, scheme, sp.get('centerOff', 99), sp.get('centerDiff', 99)),
             sp.get('v') == '2.11.5' and sp.get('centerOff', 99) <= 4 and sp.get('centerDiff', 99) <= 1 and all(abs(v) < 0.01 for v in sp.get('over', {}).values())
             and sp.get('leftGap', 0) >= 8 and sp.get('rightGap', 0) >= 8 and sp.get('padBottom') == '36px', sp)

        # 5개 탭
        for tab in ['schedule', 'timer', 'edit', 'nag', 'family']:
            pg.evaluate("(t) => HB.switchTab(t)", tab)
            pg.wait_for_timeout(480)
            st, mn, fails = check_state(pg, 'TAB.' + tab, w, h, scheme, R)
            if tab == 'timer':
                tm = pg.evaluate(TIMER_JS)
                R.ok('  ↳ 타이머 한 화면 수납 %dx%d %s: 완료 버튼 여유 %.1fpx ≥ 8 · scrollHeight %d ≤ %d · 다이얼 %dpx' % (w, h, scheme, tm['gap'], tm['scrollH'], tm['clientH'], tm['tt']),
                     tm['gap'] >= 8 and tm['scrollH'] <= tm['clientH'] and tm['sw'] == tm['iw'] and tm['tt'] >= (120 if w <= 320 else 170), tm)
            if tab == 'schedule' and w == 412 and scheme == 'dark':
                pg.screenshot(path=str(SHOTS / 'v133-08-audit-today-dark-412x915.png'))
            if tab == 'timer' and w == 320:
                pg.screenshot(path=str(SHOTS / 'v133-09-audit-timer-320.png'))
            if tab == 'nag' and w == 390 and scheme == 'light':
                pg.screenshot(path=str(SHOTS / 'v133-10-audit-nag-light-390.png'))
            if tab == 'edit' and w == 412 and scheme == 'dark':
                pg.screenshot(path=str(SHOTS / 'v133-05-audit-edit-dark-412x915.png'))
        R.ok('  ↳ %dx%d %s 탭 전환 후 콘솔/페이지 오류 0' % (w, h, scheme), len(errs_clean(errs)) == 0, errs_clean(errs)[:2])

        # 주요 시트/모달 14종 (+ 정리 메뉴)
        pg.evaluate("() => sessionStorage.setItem('hb:unlockedUntil', JSON.stringify(Date.now() + 20*60*1000))")
        # 할 일 편집용 항목 하나 보장
        pg.evaluate("() => { if (!HB.getTodos().some(t => t.text === '수학 숙제 확인')) HB.addTodo('수학 숙제 확인', { priority: 'A', dueType: 'today', dueTime: '18:00' }); }")
        sheet_summary = []
        for sid, expect, kind, arg in SHEETS:
            pg.evaluate("() => HB.switchTab('schedule')"); pg.wait_for_timeout(250)
            if sid == 'voicepacks' or sid == 'customvoice-new' or sid == 'customvoice-edit' or sid == 'rec':
                pg.evaluate("() => HB.switchTab('nag')"); pg.wait_for_timeout(380)
            if sid == 'timepicker' or sid == 'menu':
                pg.evaluate("() => HB.switchTab('edit')"); pg.wait_for_timeout(380)
            if kind == 'click':
                pg.click(arg)
            elif kind == 'click_edit':
                pg.evaluate("() => HB.switchTab('edit')"); pg.wait_for_timeout(380)
                pg.click('#editSeg [data-eseg="bar"]'); pg.wait_for_timeout(380)
                pg.click(arg)
            else:
                pg.evaluate("() => { " + arg + " }")
            pg.wait_for_timeout(520 if sid == 'timepicker' else 380)
            if sid == 'timepicker':
                # 편집 시트 위에 시간 선택기가 떠야 한다
                t = pg.evaluate("() => (document.querySelector('#modalRoot .tp-kicker') || {}).textContent || ''")
                R.ok('SHEET.timepicker %dx%d %s: 시간 선택기 상단 (%s)' % (w, h, scheme, t), t != '', t)
                # 맨 위 시간 선택기만 감사
                st, mn, fails = check_state(pg, 'SHEET.timepicker', w, h, scheme, R)
            else:
                st, mn, fails = check_state(pg, 'SHEET.' + sid, w, h, scheme, R)
                R.ok('  ↳ %s 시트 제목 확인: “%s”' % (sid, expect), expect in st['title'], st['title'])
            if sid == 'calendar' and w == 390 and scheme == 'light':
                pg.screenshot(path=str(SHOTS / 'v133-11-audit-calendar-light-390.png'))
            if sid == 'voicepacks' and w == 320:
                pg.screenshot(path=str(SHOTS / 'v133-12-audit-voicepacks-320.png'))
            sheet_summary.append((sid, mn))
            close_all(pg)
            if sid.startswith('alarmsheet'):
                pg.evaluate("() => HB.setAlarmControl('normal')"); pg.wait_for_timeout(350)

        # v13.4: 알람 소리만 끔 상태의 오늘 탭 · 쉬는 날(일시중지) 배너 + 읽기 전용 카드
        pg.evaluate("() => HB.switchTab('schedule')"); pg.wait_for_timeout(250)
        pg.evaluate("() => HB.setAlarmControl('mute','today')"); pg.wait_for_timeout(450)
        stm, mnm, failm = check_state(pg, 'MUTE.today', w, h, scheme, R)
        hmute = pg.evaluate("() => ({ st: document.querySelector('#alarmQuickBtn').dataset.acState, ico: !!document.querySelector('#alarmQuickBtn .ac-ico-mute').getBoundingClientRect().width, banner: !!document.querySelector('#acPauseBanner') })")
        R.ok('  ↳ MUTE 오늘 탭 %dx%d %s: 헤더 알람 버튼 mute 상태 · 무음 아이콘 표시 · 쉬는 날 배너 0' % (w, h, scheme), hmute['st'] == 'mute' and hmute['ico'] and hmute['banner'] is False, hmute)
        if w == 390 and scheme == 'light':
            pg.screenshot(path=str(SHOTS / 'v134-06-mute-today-390.png'))
        pg.evaluate("() => HB.setAlarmControl('pause','today')"); pg.wait_for_timeout(650)
        stp, mnp, failp = check_state(pg, 'PAUSED.today', w, h, scheme, R)
        pz = pg.evaluate("() => { const b = document.querySelector('#acPauseBanner'), rb = document.querySelector('#acResumeBtn'), sb = document.querySelector('#schedBody'), c = document.querySelector('#schedBody .block-card'); return { banner: !!b, txt: b ? b.innerText.replace(/\\s+/g, ' ').trim() : '', rb: rb ? Math.round(rb.getBoundingClientRect().height) : 0, ro: sb ? sb.classList.contains('ac-readonly') : false, pe: c ? getComputedStyle(c).pointerEvents : '', op: c ? getComputedStyle(c).opacity : '', hst: document.querySelector('#alarmQuickBtn').dataset.acState, ico: !!document.querySelector('#alarmQuickBtn .ac-ico-pause').getBoundingClientRect().width }; }")
        R.ok('  ↳ PAUSED 오늘 탭 %dx%d %s: 배너 “쉬는 날 · 스케줄 일시중지 중” + 다시 켜기(%dpx) · 카드 읽기 전용(pointer-events none · 흐리게 %.2f) · 헤더 pause' % (w, h, scheme, pz['rb'], float(pz['op'] or 0)),
             pz['banner'] and '쉬는 날' in pz['txt'] and '스케줄 일시중지 중' in pz['txt'] and pz['rb'] >= 44 and pz['ro'] and pz['pe'] == 'none' and float(pz['op'] or 1) < 0.7 and pz['hst'] == 'pause' and pz['ico'], pz)
        if w == 390 and scheme == 'light':
            pg.screenshot(path=str(SHOTS / 'v134-05-paused-today-390.png'))
        if w == 412 and scheme == 'dark':
            pg.screenshot(path=str(SHOTS / 'v134-15-paused-today-dark-412x915.png'))
        pg.evaluate("() => HB.setAlarmControl('normal')"); pg.wait_for_timeout(450)

        # 대기화면 (stand-black) 켜기 → 감사 → 끄기 → 반쪽 다크모드 0
        pg.evaluate("() => HB.switchTab('schedule')"); pg.wait_for_timeout(300)
        pg.click('#standOpenBtn'); pg.wait_for_timeout(600)
        st, mn, fails = check_state(pg, 'STAND', w, h, scheme, R)
        R.ok('  ↳ STAND %dx%d %s: body.stand-black 켜짐 · 검은 배경' % (w, h, scheme), 'stand-black' in st['bodyCls'], (st['bodyCls'], st['bg']))
        if w == 390 and scheme == 'light':
            pg.screenshot(path=str(SHOTS / 'v133-13-audit-stand-light-390.png'))
            # 대기화면 위에서 캘린더 시트 열어 반쪽 다크 재발 확인
            pg.click('#calOpenBtn'); pg.wait_for_timeout(500)
            cst = pg.evaluate("""() => { const parse = s => { const m = String(s).match(/rgba?\\(([^)]+)\\)/); const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2] }; };
              const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
              const cells = [...document.querySelectorAll('#modalRoot .cal-cell:not(.empty)')].map(c => lum(parse(getComputedStyle(c).backgroundColor)));
              return { n: cells.length, max: Math.max(...cells), min: Math.min(...cells) }; }""")
            R.ok('  ↳ 대기화면 검정 위 캘린더(라이트): 날짜 칸이 까매지지 않음(최소 휘도 %.2f > 0.5 · %d칸)' % (cst['min'], cst['n']),
                 cst['n'] == 31 and cst['min'] > 0.5 and cst['max'] > 0.5, cst)
            if scheme == 'light':
                pg.screenshot(path=str(SHOTS / 'v133-14-audit-calendar-standblack-light-390.png'))
            close_all(pg)
        pg.click('#standCloseBtn'); pg.wait_for_timeout(550)
        after = pg.evaluate("() => ({ cls: document.body.className, bg: getComputedStyle(document.body).backgroundColor })")
        R.ok('  ↳ STAND 끄기 %dx%d %s: stand-black 해제 · 배경 복귀' % (w, h, scheme), 'stand-black' not in after['cls'], after)
        # 끈 뒤 5개 탭 배경색 일관성(반쪽 다크 0)
        bad = []
        for tab in ['schedule', 'timer', 'edit', 'nag', 'family']:
            pg.evaluate("(t) => HB.switchTab(t)", tab); pg.wait_for_timeout(200)
            info = pg.evaluate("() => ({ cls: document.body.className, bg: getComputedStyle(document.body).backgroundColor })")
            if 'stand-black' in info['cls']:
                bad.append((tab, info['cls']))
        R.ok('  ↳ STAND 끈 뒤 5개 탭 stand-black 잔존 0', len(bad) == 0, bad)
        R.ok('COMBO %dx%d %s 전체 콘솔/페이지 오류 0' % (w, h, scheme), len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


def run_0421(pw, w, h, scheme):
    """04:21 마지막 카드(취침) 스포트라이트 정중앙 + 그립 중앙 (3화면 × 2테마)."""
    br = launch(pw)
    try:
        ctx, pg, errs = goto_app(br, w, h, scheme, (2026, 12, 24, 4, 21, 0))
        pg.wait_for_timeout(600)
        sp = pg.evaluate(SPOT_JS)
        R.ok('SPOT 04:21 최종카드 %dx%d %s: 정중앙 |오차| %.2fpx ≤ 4 · 그립 중앙 %.2f ≤ 1 · 겹침 0 · 패딩 %s' % (w, h, scheme, sp.get('centerOff', 99), sp.get('centerDiff', 99), sp.get('padBottom')),
             sp.get('centerOff', 99) <= 4 and sp.get('centerDiff', 99) <= 1 and all(abs(v) < 0.01 for v in sp.get('over', {}).values()) and sp.get('padBottom') == '36px', sp)
        st, mn, fails = check_state(pg, 'SPOT.0421', w, h, scheme, R)
        R.ok('  ↳ 04:21 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:2])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    serve(8990)
    with sync_playwright() as pw:
        for scheme in ['light', 'dark']:
            for (w, h) in [(412, 915), (390, 844), (320, 568)]:
                print('\n=== COMBO %dx%d %s ===' % (w, h, scheme))
                run_combo(pw, w, h, scheme)
        for scheme in ['light', 'dark']:
            for (w, h) in [(412, 915), (390, 844), (320, 568)]:
                print('\n=== SPOT 04:21 %dx%d %s ===' % (w, h, scheme))
                run_0421(pw, w, h, scheme)
    print()
    p, t = R.summary()
    with open(HERE / 'results-full-audit.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t else 1)
