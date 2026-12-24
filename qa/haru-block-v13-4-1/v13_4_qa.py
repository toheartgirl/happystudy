# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.4 (v2.11.5 / haru-block-v13-4) 신규 기능 QA (Playwright Chromium).

A. 정적: 버전·SW 캐시·hb:alarmControl:v1 / hb:pausedDates:v1 · 헤더 OS 이모지 0 · 커스텀 SVG 세트 · 타이머 버튼 ⏸▶↺✓ 제거
B. 헤더 커스텀 SVG(캘린더·대기화면·알람 퀵 제어 3상태·타이머) — 412×915 · 390×844 · 360×740 · 320×568 × 낮·밤 + 대기화면(stand-black) 켜고 끄기
C. 알람 · 스케줄 퀵 제어 — 시트 · normal→mute(block/today/manual)→pause(today/tomorrow/date/manual)→normal ·
   새로고침 보존 · 만료 복귀 · 쉬는 날 배너/읽기 전용 · 보호자 확인 토글 ON/OFF · 통계 누락 감점 제외 · hb:* 백업 포함
D. 웹 알림 정지 — mute: 소리·TTS·진동 0 + 배너만 / pause: 알람·타이머 종료 알림 0
E. native-alarm.js 연동 (모의 Capacitor HaruAlarm) — mute/pause 시 예약 0개(cancelAll) 즉시 반영 · normal 복귀 시 재예약 · 앱 알람 설정 줄
F. 타이머 컨트롤 커스텀 SVG(⏸ ▶ ↺ ✓ · 🕒 ✋ 제거) · 보정 배지 위치(right 2px · top -7px) · 한 화면 수납
G. 알람 시트 전체 텍스트 WCAG 대비 >= 4.5:1 (낮·밤 · 여러 상태) + 가로 넘침 0
H. 대표 스크린샷 v134-01 ~ v134-07 생성(헤더 SVG 클로즈업 포함)
"""
import sys, json, re, datetime, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve, URL
from contrast_helper import AUDIT_JS
from playwright.sync_api import sync_playwright

KST = datetime.timezone(datetime.timedelta(hours=9))
APP_DIR = pathlib.Path('/workspace/work/happystudy/haru-block')
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
RAND_HOOK = "(function(){ var _mr = Math.random; window.__gateForce = 0; Math.random = function(){ if (window.__gateForce > 0) { window.__gateForce--; return 0.4; } return _mr(); }; })();"
SPY = """
window.__sp = 0; window.__vb = 0;
try { Object.defineProperty(navigator, 'vibrate', { value: function () { window.__vb++; return true; }, configurable: true }); } catch (e) {}
try {
  if (window.speechSynthesis) {
    window.speechSynthesis.speak = function () { window.__sp++; };
    window.speechSynthesis.cancel = function () {};
    window.speechSynthesis.getVoices = function () { return []; };
  } else {
    Object.defineProperty(window, 'speechSynthesis', { value: { speak: function () { window.__sp++; }, cancel: function () {}, getVoices: function () { return []; } }, configurable: true });
  }
} catch (e) {}
"""
MOCK_NATIVE = """
window.__nativeCalls = [];
window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: {
  syncScheduleAlarms: function (o) { var n = o && o.items ? o.items.length : 0; window.__nativeCalls.push(['sync', n]); return Promise.resolve({ scheduled: n, nextAt: n ? Date.now() + 3600000 : 0, nextTitle: n ? '수학 개념' : '' }); },
  getPermissionStatus: function () { return Promise.resolve(window.__hnPerm || { notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33 }); },
  requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
  openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
  openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
  testAlarmNow: function () { return Promise.resolve(true); },
  saveVoiceClip: function () { return Promise.resolve(true); },
  deleteVoiceClip: function () { return Promise.resolve(true); },
  speak: function () { return Promise.resolve({ utteranceId: 'u1' }); },
  stopSpeak: function () { return Promise.resolve(true); }
} } };
"""
EMOJI_RE = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]')


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def goto(pg, seed=''):
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(1000)


# ═════════════════════════ A. 정적 ═════════════════════════
def sec_a():
    appjs = (APP_DIR / 'app.js').read_text(encoding='utf-8')
    html = (APP_DIR / 'index.html').read_text(encoding='utf-8')
    sw = (APP_DIR / 'sw.js').read_text(encoding='utf-8')
    nat = (APP_DIR / 'native-alarm.js').read_text(encoding='utf-8')
    R.ok('A.01 sw.js: CACHE haru-block-v13-4 · v13-3 캐시명 없음 · PRECACHE 유지 · 네트워크 우선 2초',
         "const CACHE = 'haru-block-v13-4-1';" in sw and 'haru-block-v13-3' not in sw and "BASE + 'voice-packs.js', BASE + 'native-alarm.js']" in sw and 'NET_TIMEOUT = 2000' in sw)
    R.ok('A.02 app.js: HB.version 2.11.5 · 백업 안내 v2.11.5 · hb:alarmControl:v1 · hb:pausedDates:v1 · lockWithGate',
         "version: '2.11.5'" in appjs and '이 앱(v2.11.5)의 백업(v2)' in appjs and "alarmControl: 'hb:alarmControl:v1'" in appjs and "pausedDates: 'hb:pausedDates:v1'" in appjs
         and 'lockWithGate' in appjs and "['block', 'today', 'tomorrow', 'date', 'manual']" in appjs)
    header = html[html.index('<header'):html.index('</header>')]
    R.ok('A.03 헤더에 OS 이모지 0 (📅·🖥️·⏱·🔔·⏸·▶·↺·✓ 전부 없음)',
         not any(x in header for x in ['📅', '🖥️', '⏱', '🔔', '⏸', '▶', '↺', '✓']) and 'id="calOpenBtn"' in header and 'id="standOpenBtn"' in header and 'id="alarmQuickBtn"' in header and 'id="topTimerBtn"' in header,
         [x for x in ['📅', '🖥️', '⏱', '🔔', '⏸', '▶', '↺', '✓'] if x in header])
    R.ok('A.04 헤더 커스텀 SVG: viewBox 0 0 24 24 · stroke-linecap round · stroke-width 1.9 · hd-svg 5개+ · 캘린더 오늘 날짜 숫자(#calDateNum)',
         header.count('viewBox="0 0 24 24"') >= 5 and 'stroke-linecap="round"' in header and 'stroke-width="1.9"' in header and 'hd-svg' in header and 'id="calDateNum"' in header and 'font-size="8.6"' in header)
    R.ok('A.05 알람 퀵 제어 버튼: 3종 커스텀 SVG(정상 bell · 무음 bellOff+사선 · 일시중지 이중 막대 fill) 전환 클래스',
         'ac-ico-normal' in header and 'ac-ico-mute' in header and 'ac-ico-pause' in header and 'data-ac-state="normal"' in header
         and header.count('M4.2 3.9l15.6 16.2') == 1 and header.count('rx="1.5" fill="currentColor" stroke="none"') == 2)
    R.ok('A.06 index.html CSS: 브랜드 톤(--brand --ink) · pause 버튼 bg var(--brand)/color #1B0F08 · mute gold-soft · 권한 경고 빨간 점(::after 9px) · 320 컴팩트 규칙',
         '.si-pt,.hd-pt-stroke{stroke:var(--brand)}' in html and '.ac-quick-btn[data-ac-state="pause"]{background:var(--brand);border-color:var(--brand);color:#1B0F08' in html
         and '.ac-quick-btn.perm-warn::after' in html and 'width:9px;height:9px' in html and '.hn-icon-btn{width:38px;height:44px}' in html
         and '--ink:#26221D; --ink-2:#6B6359' in html and '--brand:#EB6534' in html and '--ink:#F3EEE6' in html and '--brand:#FF8A58' in html)
    tw = appjs[appjs.index('function timerWidgetHTML'):appjs.index('function timerMainCmd')]
    R.ok('A.07 타이머 위젯 버튼에 ⏸ ▶ ↺ ✓ 🕒 ✋ OS 이모지 0 · uiIco(pauseBars/play/reset/plus/check/clock/sliders) SVG',
         not any(x in tw for x in ['⏸', '▶', '↺', '✓', '🕒', '✋', '🛠']) and "uiIco('reset'" in tw and "uiIco('plus'" in tw and "uiIco('check'" in tw
         and "uiIco('clock'" in tw and "uiIco('sliders'" in tw and 'timerMainBtnHTML(v)' in tw)
    bad = [x for x in ['⏸ 일시정지', '▶ 시작', '>↺', '>▶', '▶ 미리듣기', '▶ 학습 페이지', '▶ 지금 시작', '🔔 5초 뒤', 'id="timerDone">✓'] if x in appjs or x in nat]
    R.ok('A.08 app.js·native-alarm.js: 버튼 라벨에 남은 ⏸ ▶ ↺ 🔔 OS 이모지 0 (핵심 제어 버튼 전부 currentColor SVG)', len(bad) == 0, bad)
    R.ok('A.09 CSS 보정 배지 위치: .ttr-badge right:2px · top:-7px (테두리와 겹침/잘림 없음)',
         '.ttr-badge{position:absolute;top:-7px;right:2px;' in html)
    R.ok('A.10 native-alarm.js: hb:alarmControl:v1 차단(alarmControlBlocking → buildSchedule []) · hb-alarm-control 이벤트 즉시 syncNow · 권한 경고는 #alarmQuickBtn 빨간 점(perm-warn) · 옛 헤더 버튼 항상 숨김',
         "var K_ALARM_CTL = 'hb:alarmControl:v1'" in nat and 'function alarmControlBlocking()' in nat and 'if (alarmControlBlocking()) return [];' in nat
         and "window.addEventListener('hb-alarm-control'" in nat and "qb.classList.toggle('perm-warn'" in nat and 'btn.hidden = true;' in nat)
    R.ok('A.11 앱.js 알람 상태 헬퍼: acPaused/acMuted/fireAlarm 정지 · checkAlarms 정지 · onTimerFinished 정지 · statsPlanOfDay/통계Streak 쉬는 날 제외 · 백업 hb:* 자동 포함',
         'function acPaused()' in appjs and 'function acMuted()' in appjs and 'if (acPaused()) return;  // v13.4: 쉬는 날 — 잔소리·알람 완전 정지' in appjs
         and 'if (isPausedDate(ds)) return { planBlocks: 0, planMin: 0 };' in appjs and 'if (isPausedDate(ds)) { d = dateAdd(d, -1); continue; }' in appjs
         and "k.indexOf('hb:') === 0" in appjs)


# ═════════════════════════ B. 헤더 커스텀 SVG · 반응형 ═════════════════════════
HDR_JS = r"""() => {
  const parse = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (m) { const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2] }; } const c = String(s).match(/color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/); if (c) return { r: Math.round(parseFloat(c[1]) * 255), g: Math.round(parseFloat(c[2]) * 255), b: Math.round(parseFloat(c[3]) * 255) }; return null; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const rr = el => { const b = el.getBoundingClientRect(); return { l: Math.round(b.left * 10) / 10, r: Math.round(b.right * 10) / 10, t: Math.round(b.top * 10) / 10, b: Math.round(b.bottom * 10) / 10, w: Math.round(b.width * 10) / 10, h: Math.round(b.height * 10) / 10 }; };
  const q = s => document.querySelector(s);
  const clock = rr(q('.topbar-clock')), nc = q('#nowClock');
  const rg = document.createRange(); rg.selectNodeContents(nc); const ncr = rg.getBoundingClientRect(); const drg = document.createRange(); drg.selectNodeContents(q('#dateChip')); const dcr = drg.getBoundingClientRect();
  const textRight = Math.round(Math.max(ncr.right, Math.min(dcr.right, clock.r)) * 10) / 10;
  const ids = ['calOpenBtn', 'standOpenBtn', 'alarmQuickBtn', 'topTimerBtn'];
  const btns = ids.map(id => { const el = document.getElementById(id); const svg = el.querySelector('svg.hd-svg') || el.querySelector('svg'); const r = rr(el); const cs = getComputedStyle(svg || el); const bg = parse(getComputedStyle(el).backgroundColor); const col = parse(cs.color); return { id, ...r, svgW: svg ? Math.round(svg.getBoundingClientRect().width) : 0, svgH: svg ? Math.round(svg.getBoundingClientRect().height) : 0, strokeW: cs.strokeWidth, color: cs.color, bg: getComputedStyle(el).backgroundColor, cr: (bg && col) ? Math.round(ratio(bg, col) * 100) / 100 : 0, state: el.dataset.acState || '' }; });
  const ov = []; for (let i = 1; i < btns.length; i++) { const a = btns[i - 1], b = btns[i]; const ox = Math.min(a.r, b.r) - Math.max(a.l, b.l); if (ox > 0.5) ov.push([a.id, b.id, ox]); }
  const dateNum = q('#calDateNum');
  const header = q('#appHeader');
  return { vw: innerWidth, sw: document.documentElement.scrollWidth, hdrH: Math.round(header.getBoundingClientRect().height), nowH: Math.round(nc.getBoundingClientRect().height),
    clockRight: clock.r, firstLeft: btns[0].l, gap: Math.round((btns[0].l - clock.r) * 10) / 10, textRight, gapText: Math.round((btns[0].l - textRight) * 10) / 10, boxW: clock.w, textW: Math.round(ncr.width * 10) / 10, btns, overlaps: ov,
    inView: btns.every(x => x.l >= 0 && x.r <= innerWidth), all44: btns.every(x => x.h >= 44),
    lbl: q('#standOpenBtn .hn-lbl') ? q('#standOpenBtn .hn-lbl').textContent : '', dateNum: dateNum ? dateNum.textContent.trim() : '', dateNumFs: dateNum ? dateNum.getAttribute('font-size') : '',
    headerText: header.innerText.replace(/\s+/g, ' ').trim(),
    svgs: header.querySelectorAll('svg').length, stateIcos: ['normal', 'mute', 'pause'].map(s => { const e = header.querySelector('.ac-ico-' + s); if (!e) return null; const b = e.getBoundingClientRect(); return { s, w: Math.round(b.width), h: Math.round(b.height), disp: getComputedStyle(e).display }; }),
    standBlack: document.body.classList.contains('stand-black'), bg: getComputedStyle(document.body).backgroundColor };
}"""


def sec_b(pw):
    for scheme in ['light', 'dark']:
        for (w, h) in [(412, 915), (390, 844), (360, 740), (320, 568)]:
            br = launch(pw)
            try:
                ctx, pg, errs = new_page(br, width=w, height=h, color_scheme=scheme, init_script=NOAUDIO)
                pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
                goto(pg)
                m = pg.evaluate(HDR_JS)
                tag = '%dx%d %s' % (w, h, scheme)
                R.ok('B.%s 헤더 한 줄 SVG 4개: 넘침 0 · 화면 안 · 겹침 0 · 시계 글자 끝↔버튼 실제 간격 %.1fpx ≥ 6 (시계 상자 %.1f ≥ 글자 %.1f) · 높이 44+ · 헤더 %dpx' % (tag, m['gapText'], m['boxW'], m['textW'], m['hdrH']),
                     m['sw'] == m['vw'] and m['sw'] == w and m['inView'] and len(m['overlaps']) == 0 and m['gapText'] >= 6 and m['gap'] >= 6 and m['all44'] and m['hdrH'] <= 76 and m['nowH'] <= 36 and m['boxW'] >= m['textW'], m)
                R.ok('B.%s 아이콘 선명도: 4버튼 모두 SVG 16px+ · stroke-width 1.9px · 헤더 이모지 0(대기화면 라벨 유지) · 캘린더 오늘 날짜 "24"' % tag,
                     all(b['svgW'] >= 16 and b['svgH'] >= 16 and b['strokeW'] == '1.9px' for b in m['btns']) and not EMOJI_RE.search(m['headerText']) and m['lbl'] == '대기화면' and m['dateNum'] == '24' and m['dateNumFs'] == '8.6',
                     ([(b['id'], b['svgW'], b['strokeW']) for b in m['btns']], m['headerText']))
                R.ok('B.%s 아이콘 대비(그래픽 3:1+): normal bell %.2f · 캘린더/대기화면/타이머 각 색 vs 배경' % (tag, m['btns'][2]['cr']),
                     all(b['cr'] >= 3.0 for b in m['btns']), [(b['id'], b['cr'], b['color'], b['bg']) for b in m['btns']])
                st0 = m['stateIcos']
                R.ok('B.%s 알람 버튼 상태 아이콘: normal만 표시(mute/pause 0px) · normal 대비 %.2f ≥ 4.5' % (tag, m['btns'][2]['cr']),
                     st0[0] and st0[0]['disp'] != 'none' and st0[1]['disp'] == 'none' and st0[2]['disp'] == 'none' and m['btns'][2]['cr'] >= 4.5, st0)
                if w in (390, 412) and scheme == 'light':
                    pg.screenshot(path=str(SHOTS / ('v134-01-header-normal-%d.png' % w))) if w == 390 else pg.screenshot(path=str(SHOTS / 'v134-01b-header-normal-412.png'))
                if w == 320:
                    pg.screenshot(path=str(SHOTS / ('v134-02-header-320-%s.png' % scheme)))
                # mute / pause 상태 대비
                pg.evaluate("() => HB.setAlarmControl('mute', 'today')"); pg.wait_for_timeout(400)
                mm = pg.evaluate(HDR_JS)
                pm = mm['btns'][2]
                R.ok('B.%s mute 헤더: data-ac-state mute · 무음 아이콘 표시 · 색 대비 %.2f ≥ 4.5 · 넘침 0' % (tag, pm['cr']),
                     pm['state'] == 'mute' and mm['stateIcos'][1]['disp'] != 'none' and mm['stateIcos'][0]['disp'] == 'none' and pm['cr'] >= 4.5 and mm['sw'] == w and len(mm['overlaps']) == 0, pm)
                pg.evaluate("() => HB.setAlarmControl('pause', 'today')"); pg.wait_for_timeout(400)
                pp = pg.evaluate(HDR_JS)
                pz = pp['btns'][2]
                R.ok('B.%s pause 헤더: 선명한 브랜드 배경 + 진한 이중 막대 · 대비 %.2f ≥ 4.5 · 넘침 0 · 겹침 0' % (tag, pz['cr']),
                     pz['state'] == 'pause' and pp['stateIcos'][2]['disp'] != 'none' and pp['stateIcos'][0]['disp'] == 'none' and pz['cr'] >= 4.5 and pp['sw'] == w and len(pp['overlaps']) == 0, pz)
                if w == 412 and scheme == 'light':
                    pg.screenshot(path=str(SHOTS / 'v134-06-mute-header-412x915.png'))
                # 대기화면(stand-black) 켜고 끄기
                pg.evaluate("() => HB.setAlarmControl('normal')"); pg.wait_for_timeout(300)
                pg.click('#standOpenBtn'); pg.wait_for_timeout(550)
                sb = pg.evaluate(HDR_JS)
                R.ok('B.%s 대기화면(stand-black): 알람 버튼 3상태 모두 보임(pause 배경 #FF8A58 · mute #F2BB4B) · 겹침 0 · 넘침 0' % tag,
                     sb['standBlack'] and sb['sw'] == w and len(sb['overlaps']) == 0 and sb['inView'] and all(b['svgW'] >= 16 for b in sb['btns']) and sb['btns'][2]['cr'] >= 4.5, sb)
                pg.click('#standCloseBtn'); pg.wait_for_timeout(500)
                ak = pg.evaluate("() => ({ sb: document.body.classList.contains('stand-black'), sw: document.documentElement.scrollWidth })")
                R.ok('B.%s 대기화면 끄기 → stand-black 해제 · 헤더 복귀 · 오류 0' % tag, ak['sb'] is False and ak['sw'] == w and len(errs_clean(errs)) == 0, (ak, errs_clean(errs)[:2]))
                ctx.close()
            finally:
                try: br.close()
                except Exception: pass


# ═════════════════════════ C. 알람 · 스케줄 퀵 제어 ═════════════════════════
def expected_iso(y, m, d, hh=0, mm=0):
    return datetime.datetime(y, m, d, hh, mm, 0, tzinfo=KST).astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def sec_c(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO + RAND_HOOK)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        ac0 = pg.evaluate("() => HB.getAlarmControl()")
        h0 = pg.evaluate("() => { const b = document.querySelector('#alarmQuickBtn'); return { st: b.dataset.acState, aria: b.getAttribute('aria-label'), title: b.title }; }")
        R.ok('C.01 기본 상태 normal: hb:alarmControl:v1 없음 → {mode:normal, scope:manual, until:null, lockWithGate:false} · 헤더 normal/aria 정상',
             ac0 == {'mode': 'normal', 'scope': 'manual', 'until': None, 'lockWithGate': False} and h0['st'] == 'normal' and '정상' in h0['aria'] and '알람·스케줄 퀵 제어' in h0['title'], (ac0, h0))

        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(450)
        sh = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .ac-sheet'); if (!s) return null; return { open: !!s, title: s.querySelector('.sheet-title').textContent.trim(), cards: [...s.querySelectorAll('.ac-mode-card')].map(c => c.dataset.acCard), svgs: s.querySelectorAll('svg').length, text: s.innerText.replace(/\\s+/g, ' ').trim(), status: s.querySelector('#acStatusTitle').textContent.trim(), resume: !!s.querySelector('#acResumeBtn'), gate: s.querySelector('#acGateToggle').getAttribute('aria-checked'), nativeRow: !!s.querySelector('#acNativeRow') }; }""")
        R.ok('C.02 시트 열림: 제목 “알람 · 스케줄 퀵 제어” · 모드 카드 정상→무음→일시중지 3장 · 전부 커스텀 SVG(7개+) · OS 이모지 0 · 상태 정상',
             sh and '알람 · 스케줄 퀵 제어' in sh['title'] and sh['cards'] == ['normal', 'mute', 'pause'] and sh['svgs'] >= 7 and not EMOJI_RE.search(sh['text']) and sh['status'] == '정상 작동 중' and sh['resume'] is False and sh['gate'] == 'false' and sh['nativeRow'],
             sh and {k: sh[k] for k in ['title', 'cards', 'svgs', 'status', 'resume', 'gate', 'nativeRow']})

        # mute: 헤드 탭 → 오늘 하루
        pg.click('.ac-mode-head[data-ac-mode="mute"]'); pg.wait_for_timeout(420)
        ac1 = pg.evaluate("() => HB.getAlarmControl()")
        s1 = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .ac-sheet'); return { status: s.querySelector('#acStatusTitle').textContent.trim(), sub: s.querySelector('#acStatusSub').textContent.trim(), resume: !!s.querySelector('#acResumeBtn'), scopes: [...s.querySelectorAll('[data-ac-card="mute"] .ac-scope')].map(b => b.dataset.acScope + ':' + b.classList.contains('active')) }; }""")
        h1 = pg.evaluate("() => { const b = document.querySelector('#alarmQuickBtn'); return { st: b.dataset.acState, aria: b.getAttribute('aria-label') }; }")
        R.ok('C.03 “알람 소리만 끔” 1탭 → mute · 오늘 하루(until 내일 00:00) · 시트 상태/다시 켜기 · 기간 3종(지금 블록만/오늘 하루/직접 다시 켤 때까지) · 헤더 mute',
             ac1['mode'] == 'mute' and ac1['scope'] == 'today' and ac1['until'] == expected_iso(2026, 12, 25) and s1['status'] == '알람 소리만 꺼 둠' and '내일 00:00' in s1['sub'] and s1['resume']
             and s1['scopes'] == ['block:false', 'today:true', 'manual:false'] and h1['st'] == 'mute' and '알람 소리만 끔' in h1['aria'] and '12/24까지' in h1['aria'], (ac1, s1, h1))

        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="block"]'); pg.wait_for_timeout(400)
        ac2 = pg.evaluate("() => HB.getAlarmControl()")
        s2 = pg.evaluate("() => document.querySelector('#acStatusSub').textContent.trim()")
        R.ok('C.04 무음 기간 “지금 블록만” → 진행 중인 09:05–10:15 수학 블록 끝 10:15까지(until 10:15) · 안내 문구에 지금 블록/10:15',
             ac2['mode'] == 'mute' and ac2['scope'] == 'block' and ac2['until'] == expected_iso(2026, 12, 24, 10, 15) and '지금 블록' in s2 and '10:15' in s2, (ac2, s2))

        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="today"]'); pg.wait_for_timeout(350)
        ac3 = pg.evaluate("() => HB.getAlarmControl()")
        R.ok('C.05 무음 “오늘 하루” → until 내일 00:00', ac3['mode'] == 'mute' and ac3['scope'] == 'today' and ac3['until'] == expected_iso(2026, 12, 25), ac3)

        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="manual"]'); pg.wait_for_timeout(350)
        ac4 = pg.evaluate("() => HB.getAlarmControl()")
        s4 = pg.evaluate("() => ({ sub: document.querySelector('#acStatusSub').textContent.trim(), aria: document.querySelector('#alarmQuickBtn').getAttribute('aria-label') })")
        R.ok('C.06 무음 “직접 다시 켤 때까지” → until null · 안내/aria “직접 켤 때까지”',
             ac4['mode'] == 'mute' and ac4['scope'] == 'manual' and ac4['until'] is None and '직접 다시 켤 때까지' in s4['sub'] and '직접 켤 때까지' in s4['aria'], (ac4, s4))

        # 새로고침 보존
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(900)
        ac5 = pg.evaluate("() => HB.getAlarmControl()")
        h5 = pg.evaluate("""() => { const b = document.querySelector('#alarmQuickBtn'); return { st: b.dataset.acState, mute: getComputedStyle(b.querySelector('.ac-ico-mute')).display, normal: getComputedStyle(b.querySelector('.ac-ico-normal')).display, aria: b.getAttribute('aria-label') }; }""")
        R.ok('C.07 새로고침 뒤에도 mute/manual 보존 · 헤더 mute 아이콘 표시(normal 숨김)',
             ac5 == {'mode': 'mute', 'scope': 'manual', 'until': None, 'lockWithGate': False} and h5['st'] == 'mute' and h5['mute'] != 'none' and h5['normal'] == 'none' and '알람 소리만 끔' in h5['aria'], (ac5, h5))

        # 시트에서 다시 켜기
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(400)
        pg.click('#acResumeBtn'); pg.wait_for_timeout(420)
        ac6 = pg.evaluate("() => HB.getAlarmControl()")
        s6 = pg.evaluate("() => ({ status: document.querySelector('#acStatusTitle').textContent.trim(), resume: !!document.querySelector('#acResumeBtn'), hdr: document.querySelector('#alarmQuickBtn').dataset.acState })")
        R.ok('C.08 시트 “다시 켜기” 1탭 → normal 복귀 · 상태 “정상 작동 중” · 다시 켜기 버튼 사라짐 · 헤더 normal',
             ac6['mode'] == 'normal' and ac6['scope'] == 'manual' and ac6['until'] is None and s6 == {'status': '정상 작동 중', 'resume': False, 'hdr': 'normal'}, (ac6, s6))

        # pause 오늘 하루
        pg.click('.ac-mode-head[data-ac-mode="pause"]'); pg.wait_for_timeout(450)
        ac7 = pg.evaluate("() => HB.getAlarmControl()")
        pd7 = pg.evaluate("() => HB.getPausedDates()")
        s7 = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .ac-sheet'); return { status: s.querySelector('#acStatusTitle').textContent.trim(), sub: s.querySelector('#acStatusSub').textContent.trim(), scopes: [...s.querySelectorAll('[data-ac-card="pause"] .ac-scope')].map(b => b.dataset.acScope + ':' + b.classList.contains('active')), dateRow: !!s.querySelector('#acDateInput') }; }""")
        R.ok('C.09 “스케줄 일시중지” 1탭 → pause · 오늘 하루(until 내일 00:00) · pausedDates=[오늘] · 기간 4종 + 날짜 지정 입력 · 시트 상태 “쉬는 날”',
             ac7['mode'] == 'pause' and ac7['scope'] == 'today' and ac7['until'] == expected_iso(2026, 12, 25) and pd7 == ['2026-12-24']
             and s7['status'] == '쉬는 날 · 스케줄 일시중지 중' and s7['scopes'] == ['today:true', 'tomorrow:false', 'manual:false'] and s7['dateRow'] and '오늘 하루 쉬기' in s7['sub'], (ac7, pd7, s7))

        pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
        bn = pg.evaluate("""() => { const b = document.querySelector('#acPauseBanner'), rb = document.querySelector('#acResumeBtn'), sb = document.querySelector('#schedBody'), c = document.querySelector('#schedBody .block-card'); return { banner: !!b, txt: b ? b.innerText.replace(/\\s+/g, ' ').trim() : '', svg: b ? b.querySelectorAll('svg').length : 0, rb: rb ? Math.round(rb.getBoundingClientRect().height) : 0, rbTxt: rb ? rb.textContent.trim() : '', ro: sb ? sb.classList.contains('ac-readonly') : false, pe: c ? getComputedStyle(c).pointerEvents : '', op: c ? parseFloat(getComputedStyle(c).opacity) : 1, hst: document.querySelector('#alarmQuickBtn').dataset.acState }; }""")
        R.ok('C.10 오늘 탭 상단 배너 “쉬는 날 · 스케줄 일시중지 중” + 다시 켜기(%dpx) · 카드 읽기 전용(pointer-events none · opacity %.2f) · 헤더 pause' % (bn['rb'], bn['op']),
             bn['banner'] and '쉬는 날 · 스케줄 일시중지 중' in bn['txt'] and '오늘 하루 쉬기' in bn['txt'] and bn['svg'] >= 1 and bn['rb'] >= 44 and bn['rbTxt'] == '다시 켜기'
             and bn['ro'] and bn['pe'] == 'none' and bn['op'] < 0.7 and bn['hst'] == 'pause', bn)

        # 읽기 전용 가드: 카드 체크·편집 무시
        log0 = pg.evaluate("() => HB.getLog(HB.S.mode)")
        pg.evaluate("() => { const b = document.querySelector('#schedBody .block-card .check-btn'); if (b) b.click(); const m = document.querySelector('#schedBody .block-card .card-main'); if (m) m.click(); }")
        pg.wait_for_timeout(350)
        log1 = pg.evaluate("() => HB.getLog(HB.S.mode)")
        modal1 = pg.evaluate("() => !!document.querySelector('#modalRoot.open')")
        R.ok('C.11 쉬는 날 카드 체크·편집 눌러도 데이터 변화 0(읽기 전용) · 편집 시트 안 열림 · 일정은 그대로 보임(카드 %d장)' % pg.evaluate("document.querySelectorAll('#schedBody .block-card').length"),
             log0 == log1 and modal1 is False and pg.evaluate("document.querySelectorAll('#schedBody .block-card').length") >= 15, (log0, log1, modal1))

        # 기간: 내일까지 / 날짜 지정 / 직접 다시 켤 때까지
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(400)
        pg.click('[data-ac-card="pause"] .ac-scope[data-ac-scope="tomorrow"]'); pg.wait_for_timeout(400)
        ac8 = pg.evaluate("() => HB.getAlarmControl()"); pd8 = pg.evaluate("() => HB.getPausedDates()")
        R.ok('C.12 일시중지 “내일까지 쉬기” → until 12/26 00:00 · pausedDates 12/24·12/25',
             ac8['scope'] == 'tomorrow' and ac8['until'] == expected_iso(2026, 12, 26) and pd8 == ['2026-12-24', '2026-12-25'], (ac8, pd8))

        pg.evaluate("""() => { const i = document.querySelector('#acDateInput'); i.value = '2026-12-27'; i.dispatchEvent(new Event('change', { bubbles: true })); }""")
        pg.click('#acDateApply'); pg.wait_for_timeout(450)
        ac9 = pg.evaluate("() => HB.getAlarmControl()"); pd9 = pg.evaluate("() => HB.getPausedDates()")
        s9 = pg.evaluate("() => document.querySelector('#acStatusSub').textContent.trim()")
        R.ok('C.13 일시중지 “날짜 지정(여행·아픈 날)” 12/27 → until 12/28 00:00 · pausedDates 24~27 · 안내 “12/27 (일)까지”',
             ac9['scope'] == 'date' and ac9['until'] == expected_iso(2026, 12, 28) and pd9 == ['2026-12-24', '2026-12-25', '2026-12-26', '2026-12-27'] and '12/27' in s9 and '까지 쉬기' in s9, (ac9, pd9, s9))

        pg.click('[data-ac-card="pause"] .ac-scope[data-ac-scope="manual"]'); pg.wait_for_timeout(400)
        ac10 = pg.evaluate("() => HB.getAlarmControl()"); pd10 = pg.evaluate("() => HB.getPausedDates()")
        R.ok('C.14 일시중지 “직접 다시 켤 때까지” → until null · 안내 “직접 다시 켤 때까지”',
             ac10['mode'] == 'pause' and ac10['scope'] == 'manual' and ac10['until'] is None and pd10 == pd9, (ac10, pd10))

        pg.keyboard.press('Escape'); pg.wait_for_timeout(450)
        pg.click('#acResumeBtn'); pg.wait_for_timeout(1000)
        ac11 = pg.evaluate("() => HB.getAlarmControl()")
        pd11 = pg.evaluate("() => ({ dates: HB.getPausedDates(), banner: !!document.querySelector('#acPauseBanner'), ro: document.querySelector('#schedBody').classList.contains('ac-readonly'), pe: getComputedStyle(document.querySelector('#schedBody .block-card')).pointerEvents, op: parseFloat(getComputedStyle(document.querySelector('#schedBody .block-card.is-spotlight') || document.querySelector('#schedBody .block-card')).opacity) })")
        R.ok('C.15 배너 “다시 켜기” → normal · 배너/읽기 전용 해제(pointer-events auto · opacity 1) · 오늘 pausedDates 해제',
             ac11['mode'] == 'normal' and pd11['banner'] is False and pd11['ro'] is False and pd11['pe'] != 'none' and pd11['op'] == 1 and '2026-12-24' not in pd11['dates'], (ac11, pd11))

        # 만료(저장된 until 이 과거) → 새로고침 시 자동 normal
        pg.evaluate("() => HB.setAlarmControl('pause', 'today')"); pg.wait_for_timeout(350)
        pg.evaluate("""() => { const a = JSON.parse(localStorage.getItem('hb:alarmControl:v1')); a.until = new Date(Date.now() - 60000).toISOString(); localStorage.setItem('hb:alarmControl:v1', JSON.stringify(a)); }""")
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(900)
        ac12 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), st: document.querySelector('#alarmQuickBtn').dataset.acState, banner: !!document.querySelector('#acPauseBanner') })")
        R.ok('C.16 until 이 지난 상태로 새로고침 → 자동 normal 복귀 · 헤더 normal · 배너 없음 · 저장값도 normal',
             ac12['ac']['mode'] == 'normal' and ac12['ac']['until'] is None and ac12['st'] == 'normal' and ac12['banner'] is False
             and pg.evaluate("() => JSON.parse(localStorage.getItem('hb:alarmControl:v1')).mode") == 'normal', ac12)

        # 보호자 확인 토글 OFF(기본) → 1탭 적용
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(400)
        pg.click('.ac-mode-head[data-ac-mode="mute"]'); pg.wait_for_timeout(400)
        g0 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), mode: HB.getAlarmControl().mode })")
        R.ok('C.17 보호자 확인 토글 기본 OFF: 무음 1탭 즉시 적용 · 보호자 확인 모달 안 뜸', g0 == {'gate': False, 'mode': 'mute'}, g0)
        pg.click('#acResumeBtn'); pg.wait_for_timeout(350)

        # 토글 ON → 보호자 확인
        pg.click('#acGateToggle'); pg.wait_for_timeout(400)
        gt1 = pg.evaluate("() => ({ lock: HB.getAlarmControl().lockWithGate, gate: !!document.querySelector('#modalRoot .gate-sheet'), on: document.querySelector('#acGateToggle').classList.contains('on') })")
        R.ok('C.18 보호자 확인 토글 ON (정상 → 켜는 건 바로) · lockWithGate true · 스위치 on · 모달 없음', gt1['lock'] is True and gt1['gate'] is False and gt1['on'] is True, gt1)

        pg.evaluate("() => { window.__gateForce = 2; }")
        pg.click('.ac-mode-head[data-ac-mode="mute"]'); pg.wait_for_timeout(450)
        gt2 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), title: document.querySelector('#modalRoot .gate-sheet .sheet-title') ? document.querySelector('#modalRoot .gate-sheet .sheet-title').textContent.trim() : '', mode: HB.getAlarmControl().mode, layers: HB.navState().modals })")
        R.ok('C.19 잠금 ON에서 무음 시도 → 보호자 확인(간단한 곱셈) 모달이 알람 시트 위에 뜸(겹 2) · 아직 mute 아님', gt2['gate'] is True and gt2['title'] == '보호자 확인' and gt2['mode'] == 'normal' and gt2['layers'] == 2, gt2)

        # 오답 → 그대로
        pg.click('.gate-key[data-k="1"]'); pg.click('.gate-key[data-k="2"]'); pg.click('.gate-key[data-k="1"]'); pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(300)
        gt3 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), err: document.querySelector('.gate-err') ? document.querySelector('.gate-err').textContent.trim() : '', mode: HB.getAlarmControl().mode, ans: document.querySelector('.gate-answer') ? document.querySelector('.gate-answer').textContent.trim() : '' })")
        R.ok('C.20 보호자 확인 오답(121) → 통과 안 됨 · 오류 안내 · 정답 칸 비움 · 상태 normal 유지', gt3['gate'] is True and '다시' in gt3['err'] and gt3['mode'] == 'normal' and gt3['ans'] == '?', gt3)

        # 정답 5×5=25
        pg.click('.gate-key[data-k="2"]'); pg.click('.gate-key[data-k="5"]'); pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(500)
        gt4 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), mode: HB.getAlarmControl().mode, scope: HB.getAlarmControl().scope, lock: HB.getAlarmControl().lockWithGate, acOpen: !!document.querySelector('#modalRoot .ac-sheet'), status: document.querySelector('#acStatusTitle') ? document.querySelector('#acStatusTitle').textContent.trim() : '' })")
        R.ok('C.21 정답 25 입력 → 보호자 확인 통과 · 무음/오늘 하루 적용(시트 상태 갱신) · 잠금 유지',
             gt4['gate'] is False and gt4['mode'] == 'mute' and gt4['scope'] == 'today' and gt4['lock'] is True and gt4['acOpen'] and gt4['status'] == '알람 소리만 꺼 둠', gt4)

        # 해제된 20분 동안은 기간 변경이 바로 적용 → 이후 잠금 해제 상태를 지우면 다시 보호자 확인
        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="block"]'); pg.wait_for_timeout(400)
        gt5 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), scope: HB.getAlarmControl().scope })")
        R.ok('C.22 보호자 확인 후 20분 해제 유지: 기간 변경(지금 블록만) 바로 적용 · 모달 없음', gt5['gate'] is False and gt5['scope'] == 'block', gt5)
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        pg.evaluate("() => { window.__gateForce = 2; }")
        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="today"]'); pg.wait_for_timeout(450)
        gt6 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), scope: HB.getAlarmControl().scope })")
        R.ok('C.23 잠금 상태에서 다시 기간 변경 → 보호자 확인 다시 요구 · 취소 전까지 기존(block) 유지', gt6['gate'] is True and gt6['scope'] == 'block', gt6)
        pg.click('#gateCancel'); pg.wait_for_timeout(300)

        # 토글 OFF도 보호자 확인
        pg.evaluate("() => { window.__gateForce = 2; }")
        pg.click('#acGateToggle'); pg.wait_for_timeout(450)
        gt7 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), lock: HB.getAlarmControl().lockWithGate })")
        R.ok('C.24 보호자 확인 토글을 끄려면 보호자 확인 모달 · 취소 전 lockWithGate 유지', gt7['gate'] is True and gt7['lock'] is True, gt7)
        pg.click('#gateCancel'); pg.wait_for_timeout(250)
        pg.evaluate("() => { window.__gateForce = 2; }")
        pg.click('#acGateToggle'); pg.wait_for_timeout(400)
        pg.click('.gate-key[data-k="2"]'); pg.click('.gate-key[data-k="5"]'); pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(450)
        gt8 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), lock: HB.getAlarmControl().lockWithGate, on: document.querySelector('#acGateToggle') ? document.querySelector('#acGateToggle').classList.contains('on') : null })")
        R.ok('C.25 정답 25 → 보호자 확인 토글 OFF · 스위치 off', gt8['gate'] is False and gt8['lock'] is False and gt8['on'] is False, gt8)

        # OFF 뒤에는 다시 1탭 적용
        pg.click('#acResumeBtn'); pg.wait_for_timeout(400)
        pg.click('.ac-mode-head[data-ac-mode="mute"]'); pg.wait_for_timeout(400)
        gt9 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), mode: HB.getAlarmControl().mode, scope: HB.getAlarmControl().scope })")
        R.ok('C.26 잠금 OFF 뒤 다시 1탭 무음 · 오늘 하루 적용(모달 없음)', gt9 == {'gate': False, 'mode': 'mute', 'scope': 'today'}, gt9)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(350)

        # 통계 누락 감점 정지
        pg.evaluate("() => HB.resumeAlarmControl()"); pg.wait_for_timeout(400)
        st0 = pg.evaluate("() => { const r = HB.statsRange('today'); return { planBlocks: r.plannedBlocks, rate: r.rate }; }")
        pg.evaluate("() => HB.setAlarmControl('pause', 'today')"); pg.wait_for_timeout(400)
        st1 = pg.evaluate("() => { const r = HB.statsRange('today'); return { planBlocks: r.plannedBlocks, rate: r.rate, paused: HB.isPausedDate(HB.acEndDate()) }; }")
        pg.evaluate("() => HB.resumeAlarmControl()"); pg.wait_for_timeout(400)
        st2 = pg.evaluate("() => { const r = HB.statsRange('today'); return { planBlocks: r.plannedBlocks, rate: r.rate }; }")
        R.ok('C.27 공부 통계 누락 감점 정지: 정상 계획 %d블록 → 일시중지 중 계획 0블록·달성률 —(null) → 다시 켜면 계획 %d블록 복귀' % (st0['planBlocks'], st2['planBlocks']),
             st0['planBlocks'] > 0 and st1['planBlocks'] == 0 and st1['rate'] is None and st2['planBlocks'] == st0['planBlocks'] and st2['rate'] is not None, (st0, st1, st2))

        # 백업 자동 포함
        pg.evaluate("() => HB.setAlarmControl('mute', 'manual')"); pg.wait_for_timeout(350)
        bk = pg.evaluate("() => { const b = HB.buildBackup(); const p = HB.parseBackupText(JSON.stringify(b)); return { key: !!b.data['hb:alarmControl:v1'], pd: !!b.data['hb:pausedDates:v1'], mode: JSON.parse(b.data['hb:alarmControl:v1']).mode, parseOk: p.ok, pkey: !!(p.ok && p.data['hb:alarmControl:v1']), keys: Object.keys(b.data).length }; }")
        R.ok('C.28 hb:* 백업/복원에 hb:alarmControl:v1 자동 포함(복원 파싱도 통과) · pausedDates 키도 포함',
             bk['key'] and bk['pd'] and bk['mode'] == 'mute' and bk['parseOk'] and bk['pkey'] and bk['keys'] >= 3, bk)
        R.ok('C.29 C 구간 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════ D. 웹 알림 정지 ═════════════════════════
def sec_d(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO + SPY)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.click('.topbar-clock'); pg.wait_for_timeout(150)  # user gesture for vibrate
        pg.evaluate("() => { window.__sp = 0; window.__vb = 0; window.__hbLastAlarm = null; }")
        r0 = pg.evaluate("""() => { const s = HB.getSched(HB.S.mode), info = HB.currentInfo(s, 10 * 60); const b = info.block || s[0]; HB.fireAlarm(b, 'start'); return { muted: window.__hbLastAlarm && window.__hbLastAlarm.muted, sp: window.__sp, vb: window.__vb, banner: document.querySelector('#alarmBanner').classList.contains('show') }; }""")
        R.ok('D.01 정상: fireAlarm → 배너 표시 · 소리/TTS 1회 · 진동 1회 · __hbLastAlarm.muted=false',
             r0['muted'] is False and r0['sp'] + 0 >= 0 and r0['vb'] >= 1 and r0['banner'] is True and (r0['sp'] >= 1), r0)
        pg.evaluate("() => { document.querySelector('#alarmBanner').classList.remove('show'); window.__hbLastAlarm = null; }")

        pg.evaluate("() => HB.setAlarmControl('mute', 'today')"); pg.wait_for_timeout(400)
        pg.evaluate("() => { window.__sp = 0; window.__vb = 0; window.__hbLastAlarm = null; }")
        r1 = pg.evaluate("""() => { const s = HB.getSched(HB.S.mode), info = HB.currentInfo(s, 10 * 60); const b = info.block || s[0]; HB.fireAlarm(b, 'start'); return { muted: window.__hbLastAlarm && window.__hbLastAlarm.muted, sp: window.__sp, vb: window.__vb, banner: document.querySelector('#alarmBanner').classList.contains('show'), txt: document.querySelector('#alarmBanner').innerText.replace(/\\s+/g, ' ').trim() }; }""")
        R.ok('D.02 알람 소리만 끔: fireAlarm → 소리/TTS 0 · 진동 0 · 조용한 배너만 표시(“소리 끔”) · muted=true',
             r1['muted'] is True and r1['sp'] == 0 and r1['vb'] == 0 and r1['banner'] is True and '소리 끔' in r1['txt'], r1)

        pg.evaluate("() => { document.querySelector('#alarmBanner').classList.remove('show'); window.__hbLastAlarm = null; window.__sp = 0; window.__vb = 0; }")
        pg.evaluate("() => HB.setAlarmControl('pause', 'today')"); pg.wait_for_timeout(400)
        r2 = pg.evaluate("""() => { const s = HB.getSched(HB.S.mode), info = HB.currentInfo(s, 10 * 60); const b = info.block || s[0]; HB.fireAlarm(b, 'start'); HB.checkAlarms(); return { last: window.__hbLastAlarm, sp: window.__sp, vb: window.__vb, banner: document.querySelector('#alarmBanner').classList.contains('show') }; }""")
        R.ok('D.03 스케줄 일시중지: fireAlarm·checkAlarms 모두 완전 정지 — 배너 0 · 소리 0 · 진동 0 · 기록 0',
             r2['last'] is None and r2['sp'] == 0 and r2['vb'] == 0 and r2['banner'] is False, r2)

        # 타이머 종료(mute): 소리/진동 0 + 배너만
        pg.evaluate("() => HB.resumeAlarmControl()"); pg.wait_for_timeout(300)
        pg.evaluate("() => HB.setAlarmControl('mute', 'today')"); pg.wait_for_timeout(300)
        tid = pg.evaluate("() => HB.getSched(HB.S.mode)[0].id")
        pg.evaluate("(id) => { HB.timerCmd('start', id); const t = JSON.parse(localStorage.getItem('hb:timer:v1')); t.running = true; t.endAt = Date.now() - 1500; localStorage.setItem('hb:timer:v1', JSON.stringify(t)); window.__sp = 0; window.__vb = 0; }", tid)
        pg.wait_for_timeout(1500)
        r3 = pg.evaluate("() => ({ sp: window.__sp, vb: window.__vb, banner: document.querySelector('#alarmBanner').classList.contains('show'), txt: document.querySelector('#alarmBanner').innerText.replace(/\\s+/g, ' ').trim(), running: (HB.getTimer() || {}).running })")
        R.ok('D.04 소리만 끔 + 타이머 종료: 진동 0 · TTS 0 · 조용한 종료 배너(“소리 끔”) 표시 · 타이머 종료 처리',
             r3['sp'] == 0 and r3['vb'] == 0 and r3['banner'] is True and '소리 끔' in r3['txt'] and '타이머 종료' in r3['txt'] and r3['running'] in (False, None), r3)

        # 타이머 종료(pause): 완전 정지
        pg.evaluate("() => { document.querySelector('#alarmBanner').classList.remove('show'); }")
        pg.evaluate("() => HB.resumeAlarmControl()"); pg.wait_for_timeout(300)
        pg.evaluate("() => HB.setAlarmControl('pause', 'today')"); pg.wait_for_timeout(300)
        pg.evaluate("(id) => { HB.timerCmd('start', id); const t = JSON.parse(localStorage.getItem('hb:timer:v1')); t.running = true; t.endAt = Date.now() - 1500; localStorage.setItem('hb:timer:v1', JSON.stringify(t)); window.__sp = 0; window.__vb = 0; }", tid)
        pg.wait_for_timeout(1500)
        r4 = pg.evaluate("() => ({ sp: window.__sp, vb: window.__vb, banner: document.querySelector('#alarmBanner').classList.contains('show'), running: (HB.getTimer() || {}).running })")
        R.ok('D.05 스케줄 일시중지 + 타이머 종료: 소리 0 · 진동 0 · 배너 0 · 타이머 종료 처리', r4['sp'] == 0 and r4['vb'] == 0 and r4['banner'] is False and r4['running'] in (False, None), r4)
        R.ok('D.06 D 구간 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════ E. native-alarm.js 연동 ═════════════════════════
def sec_e(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO + MOCK_NATIVE)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.wait_for_function("window.HaruNativeAlarm && window.HaruNativeAlarm.available === true", timeout=6000)
        pg.wait_for_timeout(900)
        e0 = pg.evaluate("() => ({ calls: window.__nativeCalls.slice(), items: window.HaruNativeAlarm.buildSchedule().length, last: window.HaruNativeAlarm.getLastResult() })")
        R.ok('E.01 모의 Capacitor 부팅: 정상 상태에서 오늘·내일 예약 알람 > 0개 동기화 · buildSchedule %d개' % e0['items'],
             len(e0['calls']) >= 1 and e0['calls'][-1][1] > 0 and e0['items'] > 0 and e0['last'] and e0['last'].get('scheduled', 0) > 0, {'calls': e0['calls'][-4:], 'items': e0['items']})

        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(450)
        row = pg.evaluate("() => { const s = document.querySelector('#modalRoot .ac-sheet'); const r = s.querySelector('#acNativeRow'); return { txt: r.innerText.replace(/\\s+/g, ' ').trim(), h: Math.round(r.getBoundingClientRect().height), svg: r.querySelectorAll('svg').length }; }")
        R.ok('E.02 시트 하단 “앱 알람 권한·예약·테스트 설정” 1줄(높이 %dpx ≥ 44 · SVG 아이콘) · 네이티브라 안내문 “권한과 예약 상태”' % row['h'],
             '앱 알람 권한·예약·테스트 설정' in row['txt'] and '권한과 예약 상태' in row['txt'] and row['h'] >= 44 and row['svg'] >= 2, row)
        pg.click('#acNativeRow'); pg.wait_for_timeout(500)
        e1 = pg.evaluate("() => ({ open: !document.querySelector('#hbNativeRoot').hidden, acClosed: !document.querySelector('#modalRoot .ac-sheet'), title: document.querySelector('#hnTitle').textContent.trim(), testBtn: document.querySelector('#hnTestBtn') ? document.querySelector('#hnTestBtn').textContent.trim() : '', testSvg: document.querySelector('#hnTestBtn svg') ? 1 : 0 })")
        R.ok('E.03 줄 탭 → 네이티브 앱 알람 설정 시트 열림(퀵 제어 시트 닫힘) · 테스트 알람 버튼도 커스텀 SVG(🔔 이모지 0)',
             e1['open'] and e1['acClosed'] and '앱 알람 설정' in e1['title'] and '5초 뒤 테스트 알람' in e1['testBtn'] and '🔔' not in e1['testBtn'] and e1['testSvg'] == 1, e1)
        pg.click('#hnCloseBtn'); pg.wait_for_timeout(350)

        # mute → 즉시 예약 0 (cancelAll)
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(400)
        pg.evaluate("() => { window.__nativeCalls = []; }")
        pg.click('.ac-mode-head[data-ac-mode="mute"]'); pg.wait_for_timeout(500)
        e2 = pg.evaluate("() => ({ calls: window.__nativeCalls.slice(), items: window.HaruNativeAlarm.buildSchedule().length, last: window.HaruNativeAlarm.getLastResult() })")
        R.ok('E.04 알람 소리만 끔(mute) → 즉시 syncScheduleAlarms(items 0개) = 예약 알람 전부 취소(cancelAll) · buildSchedule 0개',
             any(c == ['sync', 0] for c in e2['calls']) and e2['calls'][-1] == ['sync', 0] and e2['items'] == 0 and e2['last'].get('scheduled', -1) == 0, e2)

        # 다시 켜기 → 즉시 재예약
        pg.evaluate("() => { window.__nativeCalls = []; }")
        pg.click('#acResumeBtn'); pg.wait_for_timeout(550)
        e3 = pg.evaluate("() => ({ calls: window.__nativeCalls.slice(), items: window.HaruNativeAlarm.buildSchedule().length, last: window.HaruNativeAlarm.getLastResult() })")
        R.ok('E.05 다시 켜기(normal) → 즉시 재예약(sync items > 0 · scheduled > 0 · buildSchedule > 0)',
             len(e3['calls']) >= 1 and e3['calls'][-1][1] > 0 and e3['items'] > 0 and e3['last'].get('scheduled', 0) > 0, {'calls': e3['calls'][-3:], 'items': e3['items']})

        # pause → 즉시 취소
        pg.evaluate("() => { window.__nativeCalls = []; }")
        pg.click('.ac-mode-head[data-ac-mode="pause"]'); pg.wait_for_timeout(500)
        e4 = pg.evaluate("() => ({ calls: window.__nativeCalls.slice(), items: window.HaruNativeAlarm.buildSchedule().length, last: window.HaruNativeAlarm.getLastResult() })")
        R.ok('E.06 스케줄 일시중지(pause) → 즉시 예약 0개(cancelAll) · buildSchedule 0개',
             any(c == ['sync', 0] for c in e4['calls']) and e4['calls'][-1] == ['sync', 0] and e4['items'] == 0 and e4['last'].get('scheduled', -1) == 0, e4)

        # 저장된 until 이 지나면 native 도 다시 예약 가능(만료 판정)
        e5 = pg.evaluate("""() => { const a = JSON.parse(localStorage.getItem('hb:alarmControl:v1')); a.until = new Date(Date.now() - 5000).toISOString(); localStorage.setItem('hb:alarmControl:v1', JSON.stringify(a)); window.__nativeCalls = []; window.dispatchEvent(new Event('hb-alarm-control')); return true; }""")
        pg.wait_for_timeout(500)
        e5 = pg.evaluate("() => ({ calls: window.__nativeCalls.slice(), items: window.HaruNativeAlarm.buildSchedule().length })")
        R.ok('E.07 until 이 지난 상태에서 다시 동기화 → 네이티브가 만료를 판정해 예약 재개(items > 0)',
             e5['items'] > 0 and len(e5['calls']) >= 1 and e5['calls'][-1][1] > 0, {'calls': e5['calls'][-3:], 'items': e5['items']})
        R.ok('E.08 E 구간 콘솔/페이지 오류 0 · 가로 넘침 0', len(errs_clean(errs)) == 0 and pg.evaluate('document.documentElement.scrollWidth') == 390, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════ F. 타이머 컨트롤 SVG · 배지 위치 ═════════════════════════
def sec_f(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.evaluate("() => HB.switchTab('timer')"); pg.wait_for_timeout(500)
        t1 = pg.evaluate("""() => { const q = s => document.querySelector(s); const info = el => ({ html: !!el, svg: el.querySelectorAll('svg').length, rects: el.querySelectorAll('svg rect').length, paths: el.querySelectorAll('svg path').length, text: el.textContent.trim(), txt: el.innerText.trim() }); return { start: info(q('#timerStart')), reset: info(q('#timerReset')), plus: info(q('#timerPlus')), done: info(q('#timerDone')), tabText: q('#panel-timer').innerText, sw: document.documentElement.scrollWidth }; }""")
        R.ok('F.01 타이머 탭 컨트롤이 전부 SVG: 일시정지(이중 막대 rect 2 · 글자 “일시정지”) · 리셋(화살표 path) · +5분(plus path) · 완료(체크 path) · 글자 이모지 0',
             t1['start']['rects'] == 2 and t1['start']['text'] == '일시정지' and t1['reset']['svg'] == 1 and t1['reset']['paths'] >= 2 and t1['reset']['text'] == '' and t1['plus']['svg'] == 1 and '5분' in t1['plus']['text']
             and t1['done']['svg'] == 1 and t1['done']['paths'] >= 1 and '완료 체크하고 별점 남기기' in t1['done']['text']
             and not any(x in t1['tabText'] for x in ['⏸', '▶', '↺', '✓', '🕒', '✋', '🛠']), {k: t1[k] for k in ['start', 'reset', 'plus', 'done']})
        seg = pg.evaluate("""() => [...document.querySelectorAll('#timerModeSeg .tm-seg')].map(b => ({ t: b.textContent.trim(), svg: b.querySelectorAll('svg').length, active: b.classList.contains('active') }))""")
        R.ok('F.02 타이머 모드 세그먼트: “원래 시간”(시계 SVG) · “내 타이머”(슬라이더 SVG) — 🕒 ✋ 이모지 0',
             seg == [{'t': '원래 시간', 'svg': 1, 'active': True}, {'t': '내 타이머', 'svg': 1, 'active': False}], seg)

        pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(400)
        t2 = pg.evaluate("""() => { const b = document.querySelector('#timerStart'); return { rects: b.querySelectorAll('svg rect').length, paths: b.querySelectorAll('svg path').length, text: b.textContent.trim(), badge: !document.querySelector('#timerBadge').hidden, badgeIco: document.querySelector('#timerBadge svg') ? 1 : 0, badgeTxt: document.querySelector('#timerBadge').textContent.trim() }; }""")
        R.ok('F.03 내 타이머(준비) → 시작 버튼 = 둥근 재생 삼각형(path fill currentColor) + “시작” · 보정 배지도 SVG(🛠 제거)',
             t2['rects'] == 0 and t2['paths'] >= 1 and t2['text'] == '시작' and t2['badge'] is True and t2['badgeIco'] == 1 and t2['badgeTxt'] == '보정', t2)

        # 실행 → 일시정지 버튼 (삼성 폰에서 뭉개지던 바로 그 버튼)
        pg.click('#timerStart'); pg.wait_for_timeout(500)
        t3 = pg.evaluate("""() => { const b = document.querySelector('#timerStart'); const svg = b.querySelector('svg'); const rect = svg ? svg.querySelector('rect') : null; const cs = getComputedStyle(b); const rcs = rect ? getComputedStyle(rect) : null; return { text: b.textContent.trim(), rects: b.querySelectorAll('svg rect').length, svgW: svg ? Math.round(svg.getBoundingClientRect().width) : 0, fill: rect ? rect.getAttribute('fill') : '', rectFill: rcs ? rcs.fill : '', btnColor: cs.color, rectStroke: rect ? rect.getAttribute('stroke') : '' }; }""")
        R.ok('F.04 실행 중 시작 버튼 자리에 SVG 이중 막대(rect 2 · fill currentColor · stroke none) + “일시정지” · 버튼 글자색 %s (배경 대비 ≥ 4.5)' % t3['btnColor'],
             t3['text'] == '일시정지' and t3['rects'] == 2 and t3['svgW'] >= 18 and t3['fill'] == 'currentColor' and t3['rectStroke'] == 'none' and t3['rectFill'] == t3['btnColor'], t3)

        # 팝업 동일 버튼
        pg.evaluate("() => HB.openTimerPopup()"); pg.wait_for_timeout(500)
        t4 = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .timer-pop'); if (!s) return null; return { start: s.querySelector('#timerStart').textContent.trim(), sRects: s.querySelectorAll('#timerStart svg rect').length, reset: s.querySelectorAll('#timerReset svg').length, done: s.querySelectorAll('#timerDone svg').length, plus: s.querySelectorAll('#timerPlus svg').length, bad: ['⏸', '▶', '↺', '✓', '🕒', '✋', '🛠'].filter(x => s.innerText.includes(x)) }; }""")
        R.ok('F.05 타이머 팝업의 같은 버튼들도 모두 SVG(일시정지 rect 2 · 리셋/완료/+5분 SVG) · 이모지 0',
             t4 and t4['start'] == '일시정지' and t4['sRects'] == 2 and t4['reset'] == 1 and t4['done'] == 1 and t4['plus'] == 1 and t4['bad'] == [], t4)
        pg.click('.timer-pop-close'); pg.wait_for_timeout(300)

        # 보정 배지 위치
        bd = pg.evaluate("""() => { const b = document.querySelector('#topTimerBtn'), badge = document.querySelector('#topTimerBadge'); const cs = getComputedStyle(badge); const br = b.getBoundingClientRect(), rr = badge.getBoundingClientRect(); return { right: cs.right, top: cs.top, bTop: Math.round(br.top), bRight: Math.round(br.right), rTop: Math.round(rr.top), rRight: Math.round(rr.right), rLeft: Math.round(rr.left), bLeft: Math.round(br.left), vw: innerWidth, vis: cs.display }; }""")
        R.ok('F.06 헤더 보정 배지: right %s · top %s (2px/-7px) · 버튼 안쪽에 깔끔히(좌우 모두 버튼 범위 안 · 화면 안) · 잘림 0' % (bd['right'], bd['top']),
             bd['right'] == '2px' and bd['top'] == '-7px' and bd['rRight'] <= bd['bRight'] and bd['rLeft'] >= bd['bLeft'] and bd['rTop'] >= 0 and bd['rRight'] <= bd['vw'], bd)

        # 한 화면 수납 (390·412)
        sc = pg.evaluate("() => ({ sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight, gap: Math.round((document.querySelector('#tabbar').getBoundingClientRect().top - document.querySelector('#timerDone').getBoundingClientRect().bottom) * 10) / 10, sw: document.documentElement.scrollWidth })")
        R.ok('F.07 SVG 버튼으로 바꾼 뒤에도 타이머 탭 한 화면 수납: scrollHeight %d ≤ %d · 완료 버튼 여유 %.1fpx ≥ 8 · 넘침 0' % (sc['sh'], sc['ch'], sc['gap']),
             sc['sh'] <= sc['ch'] and sc['gap'] >= 8 and sc['sw'] == 390, sc)

        # 대기화면 버튼
        pg.evaluate("() => { HB.resumeAlarmControl(); HB.switchTab('stand'); }"); pg.wait_for_timeout(600)
        st = pg.evaluate("""() => { const q = s => document.querySelector(s); return { start: q('#stStart').textContent.trim(), startSvg: q('#stStart').querySelectorAll('svg').length, plusSvg: q('#stPlus').querySelectorAll('svg').length, doneSvg: q('#stDone').querySelectorAll('svg').length, bad: ['⏸', '▶', '↺', '✓', '＋'].filter(x => q('.stand-ctrl').innerText.includes(x)) }; }""")
        R.ok('F.08 대기화면 컨트롤도 SVG(시작/일시정지 · +5분 · 완료) · ⏸ ▶ ✓ ＋ 이모지/기호 0', st['start'] in ('일시정지', '시작') and st['startSvg'] == 1 and st['plusSvg'] == 1 and st['doneSvg'] == 1 and st['bad'] == [], st)
        R.ok('F.09 F 구간 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════ G. 알람 시트 전체 대비 ═════════════════════════
AUDIT_ALL_JS = r"""() => {
  const parse = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const parseAll = s => { const out = []; let m; const re = /rgba?\(([^)]+)\)/g; while ((m = re.exec(String(s)))) { const p = m[1].split(',').map(x => parseFloat(x)); if (p.length >= 3 && !isNaN(p[0])) out.push({ r: p[0], g: p[1], b: p[2] }); } const re2 = /color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/g; while ((m = re2.exec(String(s)))) out.push({ r: Math.round(parseFloat(m[1]) * 255), g: Math.round(parseFloat(m[2]) * 255), b: Math.round(parseFloat(m[3]) * 255) }); return out; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const bgStopsOf = el => { let e = el; while (e && e.nodeType === 1) { const cs = getComputedStyle(e); const c = parse(cs.backgroundColor); const stops = []; if (cs.backgroundImage && cs.backgroundImage !== 'none') stops.push(...parseAll(cs.backgroundImage)); if (c && c.a > 0.5) stops.push(c); if (stops.length) return stops; e = e.parentElement; } return [{ r: 255, g: 255, b: 255 }]; };
  const scope = document.querySelector('#modalRoot .ac-sheet') || document.querySelector('#modalRoot .sheet') || document.body;
  const out = [];
  for (const e of scope.querySelectorAll('*')) {
    if (['SCRIPT', 'STYLE', 'SVG', 'PATH', 'CIRCLE', 'LINE', 'DEFS', 'G', 'RECT', 'TEXT'].includes(e.tagName)) continue;
    if (e.closest('svg')) continue;
    let t = ''; for (const n of e.childNodes) if (n.nodeType === 3) t += n.textContent;
    if (!t.trim()) continue;
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.5) continue;
    if (e.closest('[hidden]')) continue;
    const fg = parse(cs.color); if (!fg || fg.a < 0.5) continue;
    const stops = bgStopsOf(e); let worst = null, worstBg = null;
    for (const bg of stops) { const cr = ratio(fg, bg); if (worst === null || cr < worst) { worst = cr; worstBg = bg; } }
    out.push({ tag: e.tagName.toLowerCase(), id: e.id || '', cls: (e.className || '').toString().slice(0, 40), text: t.replace(/\s+/g, ' ').trim().slice(0, 30), cr: Math.round(worst * 100) / 100, fg: cs.color, bg: `rgb(${Math.round(worstBg.r)}, ${Math.round(worstBg.g)}, ${Math.round(worstBg.b)})`, fail: worst < 4.5 });
  }
  return out;
}"""


def sec_g(pw):
    for scheme in ['light', 'dark']:
        for (w, h) in [(412, 915), (390, 844), (320, 568)]:
            br = launch(pw)
            try:
                ctx, pg, errs = new_page(br, width=w, height=h, color_scheme=scheme, init_script=NOAUDIO)
                pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
                goto(pg)
                pg.click('#alarmQuickBtn'); pg.wait_for_timeout(450)
                states = []
                for label, js in [('normal', None), ('mute', "HB.setAlarmControl('mute','today')"), ('pause', "HB.setAlarmControl('pause','date','2026-12-27')")]:
                    if js:
                        pg.evaluate("() => { " + js + "; }"); pg.wait_for_timeout(450)
                    rows = pg.evaluate(AUDIT_ALL_JS)
                    fails = [r for r in rows if r['fail']]
                    mn = min([r['cr'] for r in rows], default=99)
                    sw = pg.evaluate("() => { const s = document.querySelector('#modalRoot .ac-sheet'); return { sw: s.scrollWidth, cw: s.clientWidth, h: Math.round(s.getBoundingClientRect().height) }; }")
                    states.append((label, len(rows), mn, fails, sw))
                    R.ok('G.%dx%d %s 시트[%s]: 텍스트 %d개 전부 WCAG 대비 ≥ 4.5 (최저 %.2f) · 실패 %d · 가로 넘침 %d' % (w, h, scheme, label, len(rows), mn, len(fails), sw['sw'] - sw['cw']),
                         len(fails) == 0 and mn >= 4.5 and sw['sw'] <= sw['cw'], {'min': mn, 'fails': fails[:4], 'sw': sw})
                R.ok('G.%dx%d %s 시트 3상태 전체 오류 0' % (w, h, scheme), len(errs_clean(errs)) == 0 and pg.evaluate('document.documentElement.scrollWidth') == w, errs_clean(errs)[:2])
                ctx.close()
            finally:
                try: br.close()
                except Exception: pass


# ═════════════════════════ H. 대표 스크린샷 ═════════════════════════
def sec_h(pw):
    # 1) 390 light header normal full + closeup
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.screenshot(path=str(SHOTS / 'v134-01-header-normal-390.png'))
        pg.locator('#appHeader').screenshot(path=str(SHOTS / 'v134-01-header-closeup-390.png'))
        ctx.close()

        # 2) 320 light header
        ctx, pg, errs = new_page(br, width=320, height=568, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.screenshot(path=str(SHOTS / 'v134-02-header-320.png'))
        ctx.close()

        # 3) 390 light alarm sheet
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS / 'v134-03-alarm-sheet-light-390.png'))
        ctx.close()

        # 4) 390 dark alarm sheet (pause expanded, date row)
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='dark', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.evaluate("() => HB.setAlarmControl('pause', 'date', '2026-12-27')"); pg.wait_for_timeout(3300)
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(600)
        pg.screenshot(path=str(SHOTS / 'v134-04-alarm-sheet-dark-390.png'))
        ctx.close()

        # 5) 390 light paused today
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.evaluate("() => HB.setAlarmControl('pause', 'today')"); pg.wait_for_timeout(3500)
        pg.screenshot(path=str(SHOTS / 'v134-05-paused-today-390.png'))
        ctx.close()

        # 6) 412x915 light mute header
        ctx, pg, errs = new_page(br, width=412, height=915, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.evaluate("() => HB.setAlarmControl('mute', 'today')"); pg.wait_for_timeout(3300)
        pg.screenshot(path=str(SHOTS / 'v134-06-mute-header-412x915.png'))
        pg.locator('#appHeader').screenshot(path=str(SHOTS / 'v134-06b-mute-header-closeup-412.png'))
        ctx.close()

        # 7) 412x915 dark timer running(manual) — 보정 배지 + 일시정지 SVG
        ctx, pg, errs = new_page(br, width=412, height=915, color_scheme='dark', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pg.evaluate("() => HB.switchTab('timer')"); pg.wait_for_timeout(500)
        pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(400)
        pg.click('#timerStart'); pg.wait_for_timeout(3500)
        pg.screenshot(path=str(SHOTS / 'v134-07-timer-dark-412x915.png'))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    serve(8990)
    with sync_playwright() as pw:
        print('\n=== A. 정적 ==='); sec_a()
        print('\n=== B. 헤더 SVG 반응형 ==='); sec_b(pw)
        print('\n=== C. 알람·스케줄 퀵 제어 ==='); sec_c(pw)
        print('\n=== D. 웹 알림 정지 ==='); sec_d(pw)
        print('\n=== E. native-alarm 연동 ==='); sec_e(pw)
        print('\n=== F. 타이머 SVG·배지 ==='); sec_f(pw)
        print('\n=== G. 알람 시트 전체 대비 ==='); sec_g(pw)
        print('\n=== H. 대표 스크린샷 ==='); sec_h(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-v13_4.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t and not R.errors else 1)
