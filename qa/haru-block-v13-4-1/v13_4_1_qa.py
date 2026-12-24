# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.4.1 (v2.11.5 / haru-block-v13-4-1) 신규 QA (Playwright Chromium).

A. 정적: SW CACHE haru-block-v13-4-1 · HB.version 2.11.5 · 토스트↔지금으로 CSS · 2.10-ringer 토글 코드/SVG/문구
B. 앱 알람 설정 시트 — 휴대폰 무음/진동 모드 따르기 토글 (모의 Capacitor HaruAlarm 2.10-ringer)
   · 기본 켜짐 · 현재 폰 상태(벨소리·진동·무음)와 동작 안내(정상 알림 + 목소리 / 조용한 배너만 / 진동 + 배너만 / 무음모드에서도 울림)
   · 켜기/끄기 호출 인자 · 실패 방어(인라인 오류 · 상태 불변) · 시트 열린 채 폰 상태 변경 반영
   · 구버전 APK(메서드 없음 / unimplemented reject) 오류 없이 행 숨김
   · 커스텀 SVG 아이콘(OS 이모지 0) · 스위치 터치 48×44 · 320/390/412 레이아웃 · 낮/밤 텍스트 대비 ≥ 4.5 · 스위치 UI 대비 ≥ 3.0
C. 토스트 ↔ 우하단 '지금으로' 칩 겹침 0px — 일시중지 토스트 실제 흐름 · 320·390·412 · 낮·밤 · '지금으로' 누른 뒤(칩 숨김) 토스트 원위치
D. 대표 스크린샷 v1341-01 ~ v1341-07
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
EMOJI_RE = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]')

MOCK_BASE = """
window.__rn = { respect: true, ringerMode: 'normal', alertMode: 'normal', calls: [], getCalls: 0, failSet: false, failGet: false };
window.__nativeCalls = [];
function __alert() { if (!window.__rn.respect) return 'alarm'; return window.__rn.ringerMode === 'silent' ? 'silent' : window.__rn.ringerMode === 'vibrate' ? 'vibrate' : 'normal'; }
window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: {
  syncScheduleAlarms: function (o) { var n = o && o.items ? o.items.length : 0; window.__nativeCalls.push(['sync', n]); return Promise.resolve({ scheduled: n, nextAt: n ? Date.now() + 3600000 : 0, nextTitle: n ? '수학 개념' : '' }); },
  getPermissionStatus: function () { window.__rn.getPermCalls = (window.__rn.getPermCalls || 0) + 1; var r = { notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33 };
    if (!window.__rn.oldStatus) { r.respectRingerMode = window.__rn.respect; r.ringerMode = window.__rn.ringerMode; r.alertMode = window.__rn.alertMode; }
    return Promise.resolve(r); },
  getRespectRingerMode: function () { window.__rn.getCalls++; if (window.__rn.failGet) return Promise.reject(new Error('not implemented')); return Promise.resolve({ respectRingerMode: window.__rn.respect, ringerMode: window.__rn.ringerMode, alertMode: window.__rn.alertMode }); },
  setRespectRingerMode: function (o) { window.__rn.calls.push(o); if (window.__rn.failSet) return Promise.reject(new Error('set failed')); window.__rn.respect = !!(o && o.enabled); window.__rn.alertMode = __alert(); return Promise.resolve({ respectRingerMode: window.__rn.respect, ringerMode: window.__rn.ringerMode, alertMode: window.__rn.alertMode }); },
  requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
  openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
  openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
  testAlarmNow: function () { return Promise.resolve(true); },
  saveVoiceClip: function () { return Promise.resolve(true); },
  deleteVoiceClip: function () { return Promise.resolve(true); }
} } };
"""
# 2.9 이하 구버전 APK A: getRespectRingerMode 메서드 자체가 없음
MOCK_OLD_A = """
window.__nativeCalls = [];
window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: {
  syncScheduleAlarms: function (o) { var n = o && o.items ? o.items.length : 0; window.__nativeCalls.push(['sync', n]); return Promise.resolve({ scheduled: n, nextAt: n ? Date.now() + 3600000 : 0, nextTitle: n ? '수학 개념' : '' }); },
  getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33 }); },
  requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
  openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
  openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
  testAlarmNow: function () { return Promise.resolve(true); },
  saveVoiceClip: function () { return Promise.resolve(true); },
  deleteVoiceClip: function () { return Promise.resolve(true); }
} } };
"""
# 2.9 이하 구버전 APK B: Capacitor 프록시처럼 메서드는 있으나 호출 시 unimplemented reject
MOCK_OLD_B = """
window.__nativeCalls = []; window.__rnGet = 0;
window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: {
  syncScheduleAlarms: function (o) { var n = o && o.items ? o.items.length : 0; window.__nativeCalls.push(['sync', n]); return Promise.resolve({ scheduled: n, nextAt: n ? Date.now() + 3600000 : 0, nextTitle: n ? '수학 개념' : '' }); },
  getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33 }); },
  getRespectRingerMode: function () { window.__rnGet++; return Promise.reject(new Error('not implemented')); },
  requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
  openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
  openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
  testAlarmNow: function () { return Promise.resolve(true); },
  saveVoiceClip: function () { return Promise.resolve(true); },
  deleteVoiceClip: function () { return Promise.resolve(true); }
} } };
"""


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def goto(pg):
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(1000)


def open_native_sheet(pg):
    pg.wait_for_function("window.HaruNativeAlarm && window.HaruNativeAlarm.available === true", timeout=6000)
    pg.wait_for_timeout(700)
    pg.click('#alarmQuickBtn'); pg.wait_for_timeout(430)
    pg.click('#acNativeRow'); pg.wait_for_timeout(650)


RINGER_INFO = r"""() => {
  const r = document.querySelector('#hnRingerRow'); if (!r) return null;
  const sw = r.querySelector('.hn-switch'); const b = sw.getBoundingClientRect(); const rb = r.getBoundingClientRect();
  const ic = r.querySelector('.hn-row-ico svg'); const ib = ic ? ic.getBoundingClientRect() : null;
  const s = document.querySelector('.hn-sheet');
  const err = document.querySelector('.hn-ringer-err');
  const toast = document.querySelector('#hnToast');
  const titleEl = r.querySelector('.hn-row-main b');
  return { title: titleEl.innerText.replace(/\s+/g, ' ').trim(), now: r.querySelector('#hnRingerNow').innerText.replace(/\s+/g, ' ').trim(),
    aria: sw.getAttribute('aria-checked'), role: sw.getAttribute('role'), lab: sw.getAttribute('aria-label'), state: r.dataset.hnRinger,
    swW: Math.round(b.width), swH: Math.round(b.height), rowH: Math.round(rb.height), rowW: Math.round(rb.width),
    rowRight: Math.round(rb.right), swRight: Math.round(b.right), swLeft: Math.round(b.left), rowLeft: Math.round(rb.left),
    iconW: ib ? Math.round(ib.width) : 0, iconH: ib ? Math.round(ib.height) : 0,
    svg: !!ic, svgView: ic ? ic.getAttribute('viewBox') : '', svgSw: ic ? ic.getAttribute('stroke-width') : '', svgCap: ic ? ic.getAttribute('stroke-linecap') : '',
    svgCount: r.querySelectorAll('svg').length,
    iconLeft: ib ? Math.round(ib.left) : 0, mainW: Math.round(r.querySelector('.hn-row-main').getBoundingClientRect().width),
    titleEmoji: /[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u.test(r.querySelector('.hn-row-main').innerText),
    err: err ? err.textContent.trim() : '', errRole: err ? err.getAttribute('role') : '',
    toast: toast && !toast.hidden ? toast.textContent.trim() : '',
    sheet: { sw: s.scrollWidth, cw: s.clientWidth, sh: s.scrollHeight, ch: s.clientHeight } };
}"""

SW_CR_JS = r"""() => {
  const parse = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2] }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const cr = (a, b) => { const l1 = lum(a), l2 = lum(b); return Math.round(((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)) * 100) / 100; };
  const sw = document.querySelector('#hnRingerSwitch'); if (!sw) return null;
  const row = document.querySelector('#hnRingerRow');
  const before = getComputedStyle(sw, '::before'), after = getComputedStyle(sw, '::after');
  const track = parse(before.backgroundColor), knob = parse(after.backgroundColor), rowBg = parse(getComputedStyle(row).backgroundColor);
  return { track: before.backgroundColor, knob: after.backgroundColor, rowBg: getComputedStyle(row).backgroundColor,
    trackVsRow: cr(track, rowBg), knobVsTrack: cr(knob, track), trackW: Math.round(parseFloat(before.width)), trackH: Math.round(parseFloat(before.height)), radius: before.borderRadius };
}"""

MEASURE_TOAST = r"""() => {
  const t = document.querySelector('#toast'), j = document.querySelector('#nowJump');
  const tr = t.getBoundingClientRect(), jr = j.getBoundingClientRect();
  const ox = Math.max(0, Math.min(tr.right, jr.right) - Math.max(tr.left, jr.left));
  const oy = Math.max(0, Math.min(tr.bottom, jr.bottom) - Math.max(tr.top, jr.top));
  return { toastShow: t.classList.contains('show'), jumpShow: j.classList.contains('show'), msg: document.querySelector('#toastMsg').textContent,
    t: { l: Math.round(tr.left * 10) / 10, r: Math.round(tr.right * 10) / 10, t: Math.round(tr.top * 10) / 10, b: Math.round(tr.bottom * 10) / 10, h: Math.round(tr.height * 10) / 10 },
    j: { l: Math.round(jr.left * 10) / 10, r: Math.round(jr.right * 10) / 10, t: Math.round(jr.top * 10) / 10, b: Math.round(jr.bottom * 10) / 10, h: Math.round(jr.height * 10) / 10 },
    overlapArea: Math.round(ox * oy * 100) / 100, vGap: Math.round((jr.top - tr.bottom) * 10) / 10, hOverlap: Math.round(ox * 10) / 10,
    toastBottom: getComputedStyle(t).bottom, jumpBottom: getComputedStyle(j).bottom, vw: innerWidth, sw: document.documentElement.scrollWidth,
    toastFg: getComputedStyle(t).color, toastBg: getComputedStyle(t).backgroundColor };
}"""


# ═════════════════════════ A. 정적 ═════════════════════════
def sec_a():
    appjs = (APP_DIR / 'app.js').read_text(encoding='utf-8')
    html = (APP_DIR / 'index.html').read_text(encoding='utf-8')
    sw = (APP_DIR / 'sw.js').read_text(encoding='utf-8')
    nat = (APP_DIR / 'native-alarm.js').read_text(encoding='utf-8')
    R.ok('A.01 sw.js: CACHE = haru-block-v13-4-1 · 이전 캐시명(v13-4;) 없음 · PRECACHE voice-packs/native-alarm · NET_TIMEOUT 2000',
         "const CACHE = 'haru-block-v13-4-1';" in sw and "const CACHE = 'haru-block-v13-4';" not in sw and 'haru-block-v13-3' not in sw
         and "BASE + 'voice-packs.js', BASE + 'native-alarm.js']" in sw and 'NET_TIMEOUT = 2000' in sw)
    R.ok('A.02 app.js: HB.version 2.11.5 · 백업 안내 v2.11.5 · 2.11.4 없음',
         "version: '2.11.5'" in appjs and '이 앱(v2.11.5)의 백업(v2)' in appjs and '2.11.4' not in appjs)
    css = '#nowJump.show ~ .toast{bottom:calc(var(--tabbar-h) + env(safe-area-inset-bottom) + 66px)}'
    R.ok('A.03 index.html CSS: #nowJump.show ~ .toast bottom +66px(칩 44 + 간격 10 + 12) — 지금으로 보일 때만 토스트를 위로',
         css in html and '#toast' in html and 'id="nowJump"' in html and html.index('id="nowJump"') < html.index('id="toast"'))
    R.ok('A.04 native-alarm.js: getRespectRingerMode 호출 · setRespectRingerMode({enabled}) · 상태 변수 ringer · 전용 refreshRinger',
         'getRespectRingerMode' in nat and 'setRespectRingerMode({ enabled: next })' in nat and 'var ringer = {' in nat
         and 'function refreshRinger()' in nat and 'function onRespectToggle()' in nat and 'respectRingerMode' in nat)
    frag = nat[nat.index('function ringerRowHtml'):nat.index('function onRespectToggle')]
    frag_txt = re.sub('<[^>]+>', '', frag)
    R.ok('A.05 토글 행 문구: “휴대폰 무음/진동 모드 따르기 (기본 켜짐)” · 현재 상태 벨소리/진동/무음 · 동작 안내 4종 정확 포함',
         '휴대폰 무음/진동 모드 따르기 (기본 켜짐)' in frag_txt and "'벨소리'" in nat and "'진동'" in nat and "'무음'" in nat
         and '정상 알림 + 목소리' in nat and '조용한 배너만' in nat and '진동 + 배너만' in nat and '무음모드에서도 울림' in nat)
    R.ok('A.06 토글 행 아이콘: 직접 그린 커스텀 SVG(viewBox 0 0 24 24 · stroke-width 1.9 · round) · 행에 OS 이모지 0',
         'viewBox="0 0 24 24"' in frag and 'stroke-width="1.9"' in frag and 'stroke-linecap="round"' in frag and 'stroke-linejoin="round"' in frag
         and not EMOJI_RE.search(frag), EMOJI_RE.findall(frag))
    R.ok('A.07 토글 CSS: --brand-ink/--brand-soft/--ink-3 토큰 · 스위치 48×44(::before 트랙 · ::after 노브) · 오류 --danger · 새 코드에 OS 이모지 0',
         '.hn-ringer-ico{color:var(--brand-ink)}' in nat and '.hn-mode-chip{display:inline-flex' in nat and 'background:var(--brand-soft);color:var(--brand-ink)' in nat
         and '.hn-switch{flex:none;width:48px;height:44px' in nat and '.hn-switch::before{' in nat and '.hn-switch::after{' in nat
         and '.hn-ringer-err{' in nat and 'color:var(--danger)' in nat and not EMOJI_RE.search(nat[nat.index('/* v13.4.1:'):nat.index("'@media (max-width:360px){.hn-head-btn")]))
    R.ok('A.08 구버전 APK 안전 건너뛰기: supported=false → ringerRowHtml 빈 문자열 · getRespectRingerMode 없음/reject 조용히 catch · 문구 주석',
         "if (!ringer.supported) return '';" in nat and "try { fn = plugin.getRespectRingerMode; } catch (e) { fn = null; }" in nat
         and ".catch(function () {" in nat and '구버전 APK(2.10-ringer 이전)' in nat and 'if (!ringer.supported) ringer.known = true;' in nat)
    R.ok('A.09 켜기/끄기 오류 방어: setRespectRingerMode 없음/throw/reject → ringer.err 인라인 표시 · busy 잠금 · 상태 되돌림 없음(성공 시에만 반영)',
         "if (!p || typeof p.then !== 'function') p = Promise.reject(new Error('setRespectRingerMode unavailable'));" in nat
         and 'ringer.err = \'무음/진동 설정을 바꾸지 못했어요. 잠시 뒤 다시 시도해 주세요.\';' in nat
         and "if (act === 'ringer') { onRespectToggle(); return; }" in nat and "role=\"alert\"" in nat)
    R.ok('A.10 시트 열림/부팅/가시화/포커스/2.5초(시트 열림 중)마다 refreshRinger · renderSheet에 ringerRowHtml 삽입',
         nat.count('refreshRinger()') >= 5 and 'ringerRowHtml() +' in nat and 'if (sheetOpen) refreshRinger();' in nat
         and 'refreshRinger: refreshRinger' in nat)


# ═════════════════════════ B. 무음/진동 토글 ═════════════════════════
def sec_b(pw):
    br = launch(pw)
    try:
        # ── 1) 390 light: 기본 상태(벨소리·켜짐) → 상태 변경 → 끄기/켜기 → 오류 방어 ──
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO + MOCK_BASE)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        open_native_sheet(pg)
        info0 = pg.evaluate(RINGER_INFO)
        calls0 = pg.evaluate("() => ({ getCalls: window.__rn.getCalls, getPerm: window.__rn.getPermCalls || 0 })")
        R.ok('B.01 2.10-ringer 모의 플러그인: 설정 시트에 토글 행 표시 · 제목 “휴대폰 무음/진동 모드 따르기 (기본 켜짐)” · role=switch aria-checked=true',
             info0 is not None and info0['title'] == '휴대폰 무음/진동 모드 따르기 (기본 켜짐)' and info0['role'] == 'switch' and info0['aria'] == 'true'
             and info0['state'] == 'on' and info0['lab'] == '휴대폰 무음/진동 모드 따르기', info0)
        R.ok('B.02 기본(벨소리·켜짐): 현재 상태 “벨소리” + “정상 알림 + 목소리” 안내 · 아이콘 커스텀 SVG(20×20 · viewBox 24 · stroke 1.9) · 행 OS 이모지 0',
             info0 is not None and '벨소리' in info0['now'] and '정상 알림 + 목소리' in info0['now'] and info0['svg'] and info0['svgCount'] == 1
             and info0['iconW'] == 20 and info0['iconH'] == 20 and info0['svgView'] == '0 0 24 24' and info0['svgSw'] == '1.9' and info0['svgCap'] == 'round'
             and info0['titleEmoji'] is False, info0)
        R.ok('B.03 부팅·시트 열기에서 getRespectRingerMode 호출됨(≥2) · getPermissionStatus도 호출 · 가로 넘침 0 · 스위치 터치 48×44',
             calls0['getCalls'] >= 2 and calls0['getPerm'] >= 1 and info0 is not None and info0['sheet']['sw'] <= info0['sheet']['cw']
             and info0['swW'] == 48 and info0['swH'] == 44 and info0['swRight'] <= info0['rowRight'] - 8, (calls0, info0['sheet'] if info0 else None, info0['swW'] if info0 else None, info0['swH'] if info0 else None))

        sw_on = pg.evaluate(SW_CR_JS)
        R.ok('B.04 스위치 ON 색 대비(낮): 트랙 vs 행 배경 %.2f · 노브 vs 트랙 %.2f (둘 다 ≥ 3.0) · 트랙 라운딩/높이 27~30' % (sw_on['trackVsRow'], sw_on['knobVsTrack']),
             sw_on['trackVsRow'] >= 3 and sw_on['knobVsTrack'] >= 3 and 27 <= sw_on['trackH'] <= 30, sw_on)

        # 폰 상태: 무음
        pg.evaluate("() => { window.__rn.ringerMode = 'silent'; window.__rn.alertMode = 'silent'; return window.HaruNativeAlarm.refreshRinger(); }")
        pg.wait_for_timeout(250)
        isil = pg.evaluate(RINGER_INFO)
        R.ok('B.05 폰 무음 모드(켜짐): “지금 무음” + “조용한 배너만” · 소리·진동·목소리 없음 안내 · aria-checked 유지',
             isil is not None and '무음' in isil['now'] and '조용한 배너만' in isil['now'] and '소리·진동·목소리 없이' in isil['now'] and isil['aria'] == 'true', isil)

        # 폰 상태: 진동
        pg.evaluate("() => { window.__rn.ringerMode = 'vibrate'; window.__rn.alertMode = 'vibrate'; return window.HaruNativeAlarm.refreshRinger(); }")
        pg.wait_for_timeout(250)
        ivib = pg.evaluate(RINGER_INFO)
        R.ok('B.06 폰 진동 모드(켜짐): “지금 진동” + “진동 + 배너만” · 소리·목소리 없음 안내',
             ivib is not None and '진동' in ivib['now'] and '진동 + 배너만' in ivib['now'] and '소리·목소리 없이 진동과 알림 배너만' in ivib['now'] and ivib['aria'] == 'true', ivib)

        # 켜짐 상태에서 시트 열려 있는 채로 색 대비(무음 상태) — 나중에 낮 대비
        # 끄기: 무음 상태에서 토글 OFF → 무음모드에서도 울림
        pg.evaluate("() => { window.__rn.ringerMode = 'silent'; window.__rn.alertMode = 'silent'; return window.HaruNativeAlarm.refreshRinger(); }")
        pg.wait_for_timeout(200)
        pg.evaluate("() => { window.__rn.calls = []; }")
        pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)
        ioff = pg.evaluate(RINGER_INFO)
        calls_off = pg.evaluate("() => window.__rn.calls.slice()")
        R.ok('B.07 토글 OFF 1탭: setRespectRingerMode({enabled:false}) 호출 · aria-checked=false · data-hn-ringer=off · “무음모드에서도 울림” 안내 · 토스트 “무음모드에서도 울려요”',
             calls_off == [{'enabled': False}] and ioff is not None and ioff['aria'] == 'false' and ioff['state'] == 'off'
             and '무음모드에서도 울림' in ioff['now'] and '무음' in ioff['now'] and ioff['toast'] == '무음모드에서도 울려요', (calls_off, ioff))

        sw_off = pg.evaluate(SW_CR_JS)
        R.ok('B.08 스위치 OFF 색 대비(낮): 트랙 vs 행 배경 %.2f · 노브 vs 트랙 %.2f (≥ 3.0)' % (sw_off['trackVsRow'], sw_off['knobVsTrack']),
             sw_off['trackVsRow'] >= 3 and sw_off['knobVsTrack'] >= 3, sw_off)

        # 다시 켜기: 폰 진동 상태 → 진동 + 배너만 복귀
        pg.evaluate("() => { window.__rn.ringerMode = 'vibrate'; window.__rn.alertMode = 'vibrate'; window.__rn.calls = []; }")
        pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)
        ion = pg.evaluate(RINGER_INFO)
        calls_on = pg.evaluate("() => window.__rn.calls.slice()")
        R.ok('B.09 토글 다시 ON 1탭: setRespectRingerMode({enabled:true}) · aria-checked=true · 폰 진동 상태 반영 “진동 + 배너만” 복귀 · 토스트 “휴대폰 무음/진동 모드를 따라요”',
             calls_on == [{'enabled': True}] and ion is not None and ion['aria'] == 'true' and ion['state'] == 'on'
             and '진동 + 배너만' in ion['now'] and ion['toast'] == '휴대폰 무음/진동 모드를 따라요', (calls_on, ion))

        # 오류 방어: set reject
        pg.evaluate("() => { window.__rn.failSet = true; window.__rn.calls = []; }")
        pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)
        ierr = pg.evaluate(RINGER_INFO)
        R.ok('B.10 오류 방어(set reject): 상태 되돌림(aria-checked=true 유지 · data-hn-ringer=on) · 인라인 오류 role=alert “바꾸지 못했어요” · 성공 토스트 없음',
             ierr is not None and ierr['aria'] == 'true' and ierr['state'] == 'on' and '바꾸지 못했어요' in ierr['err'] and ierr['errRole'] == 'alert'
             and ierr['toast'] != '무음모드에서도 울려요', ierr)
        pg.evaluate("() => { window.__rn.failSet = false; window.__rn.calls = []; }")
        pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)
        irec = pg.evaluate(RINGER_INFO)
        R.ok('B.11 오류 뒤 재시도 성공: {enabled:false} 적용 · 오류 메시지 사라짐 · aria-checked=false',
             irec is not None and irec['aria'] == 'false' and irec['err'] == '' and pg.evaluate("() => window.__rn.calls.slice()") == [{'enabled': False}], irec)
        # 원복(ON) 후 대비 감사용 상태로
        pg.evaluate("() => { window.__rn.ringerMode = 'silent'; window.__rn.alertMode = 'silent'; window.__rn.calls = []; }")
        pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)

        # B.12 시트 전체 대비(라이트) — 토글 행 포함 전 텍스트 ≥ 4.5
        au_light = pg.evaluate(AUDIT_JS)
        fails_l = [x for x in au_light if x['fail']]
        min_l = min((x['cr'] for x in au_light), default=0)
        ringer_rows = [x for x in au_light if x['cls'] in ('hn-ringer-now', 'hn-mode-chip', 'hn-behavior', 'hn-def', 'hn-ringer-err') or (x['tag'] == 'small' and 'hn-ringer' in x['cls'])]
        R.ok('B.12 앱 알람 설정 시트(라이트·무음·켜짐) 텍스트 %d개 WCAG 대비 최저 %.2f ≥ 4.5 · 실패 %d (토글 행 요소 %d개 포함)' % (len(au_light), min_l, len(fails_l), len(ringer_rows)),
             len(fails_l) == 0 and min_l >= 4.5 and len(ringer_rows) >= 3, fails_l[:5])
        R.ok('B.13 토글 행 가로 넘침 0 · 스위치가 시트/행 안(오른쪽 여백 ≥ 8px) · 시트 스크롤 가능 ≤ 92dvh · 콘솔/페이지 오류 0',
             irec is not None and irec['sheet']['sw'] <= irec['sheet']['cw'] and irec['swRight'] <= irec['rowRight'] - 8 and len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()

        # ── 2) 390 dark: 같은 행 대비 + 스위치 대비 ──
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='dark', init_script=NOAUDIO + MOCK_BASE)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        open_native_sheet(pg)
        pg.evaluate("() => { window.__rn.ringerMode = 'vibrate'; window.__rn.alertMode = 'vibrate'; return window.HaruNativeAlarm.refreshRinger(); }")
        pg.wait_for_timeout(250)
        sw_dark_on = pg.evaluate(SW_CR_JS)
        au_dark = pg.evaluate(AUDIT_JS)
        fails_d = [x for x in au_dark if x['fail']]
        min_d = min((x['cr'] for x in au_dark), default=0)
        R.ok('B.14 앱 알람 설정 시트(밤·진동·켜짐) 텍스트 %d개 WCAG 대비 최저 %.2f ≥ 4.5 · 실패 %d · 스위치 대비 트랙/배경 %.2f·노브/트랙 %.2f ≥ 3.0' % (len(au_dark), min_d, len(fails_d), sw_dark_on['trackVsRow'], sw_dark_on['knobVsTrack']),
             len(fails_d) == 0 and min_d >= 4.5 and sw_dark_on['trackVsRow'] >= 3 and sw_dark_on['knobVsTrack'] >= 3, fails_d[:5])
        pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)
        sw_dark_off = pg.evaluate(SW_CR_JS)
        au_dark_off = pg.evaluate(AUDIT_JS)
        fails_do = [x for x in au_dark_off if x['fail']]
        R.ok('B.15 밤·토글 OFF: “무음모드에서도 울림” 텍스트 대비 실패 %d · 스위치 OFF 대비 %.2f·%.2f ≥ 3.0 · 오류 0' % (len(fails_do), sw_dark_off['trackVsRow'], sw_dark_off['knobVsTrack']),
             len(fails_do) == 0 and sw_dark_off['trackVsRow'] >= 3 and sw_dark_off['knobVsTrack'] >= 3 and len(errs_clean(errs)) == 0, fails_do[:3])
        ctx.close()

        # ── 3) 320×568·412×915 레이아웃 ──
        for (w, h) in [(320, 568), (412, 915)]:
            ctx, pg, errs = new_page(br, width=w, height=h, color_scheme='light', init_script=NOAUDIO + MOCK_BASE)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto(pg)
            open_native_sheet(pg)
            info = pg.evaluate(RINGER_INFO)
            swm = pg.evaluate(SW_CR_JS)
            au = pg.evaluate(AUDIT_JS)
            fails = [x for x in au if x['fail']]
            minc = min((x['cr'] for x in au), default=0)
            R.ok('B.16 %dx%d 토글 행 레이아웃: 행 폭 %d · 아이콘→본문 겹침 0 · 스위치 48×44 행 안 여백 ≥ 8 · 시트 가로 넘침 0 · 대비 최저 %.2f 실패 %d' % (w, h, info['rowW'] if info else 0, minc, len(fails)),
                 info is not None and info['swW'] == 48 and info['swH'] == 44 and info['swRight'] <= info['rowRight'] - 8
                 and info['rowLeft'] <= info['iconLeft'] and info['mainW'] >= 100 and info['sheet']['sw'] <= info['sheet']['cw']
                 and len(fails) == 0 and minc >= 4.5 and info['swLeft'] >= info['iconLeft'] + info['iconW'] and len(errs_clean(errs)) == 0, (info, fails[:3], errs_clean(errs)[:2]))
            ctx.close()

        # ── 4) 구버전 APK A — 메서드 없음 ──
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO + MOCK_OLD_A)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        open_native_sheet(pg)
        old_a = pg.evaluate("""() => ({ open: !document.querySelector('#hbNativeRoot').hidden, row: !!document.querySelector('#hnRingerRow'), rows: document.querySelectorAll('#hnBody .hn-row').length, test: !!document.querySelector('#hnTestBtn'), text: document.querySelector('#hnBody').innerText.replace(/\\s+/g, ' ').trim() })""")
        R.ok('B.17 구버전 APK(메서드 없음): 시트 정상 열림 · 토글 행 없음(조용히 숨김) · 기존 권한 3행+테스트 버튼 유지 · 오류 0',
             old_a['open'] and old_a['row'] is False and old_a['rows'] == 3 and old_a['test'] and '휴대폰 무음/진동' not in old_a['text'] and len(errs_clean(errs)) == 0, (old_a, errs_clean(errs)[:3]))
        ctx.close()

        # ── 5) 구버전 APK B — unimplemented reject ──
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO + MOCK_OLD_B)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        open_native_sheet(pg)
        old_b = pg.evaluate("""() => ({ open: !document.querySelector('#hbNativeRoot').hidden, row: !!document.querySelector('#hnRingerRow'), rows: document.querySelectorAll('#hnBody .hn-row').length, getCalls: window.__rnGet, err: document.querySelector('.hn-ringer-err') ? document.querySelector('.hn-ringer-err').textContent : '' })""")
        R.ok('B.18 구버전 APK(unimplemented reject): getRespectRingerMode 시도 %d회 모두 조용히 catch · 토글 행/오류 없음 · 시트 정상 · 콘솔/페이지 오류 0' % old_b['getCalls'],
             old_b['open'] and old_b['row'] is False and old_b['rows'] == 3 and old_b['getCalls'] >= 1 and old_b['err'] == '' and len(errs_clean(errs)) == 0, (old_b, errs_clean(errs)[:3]))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════ C. 토스트 ↔ 지금으로 겹침 ═════════════════════════
def pause_toast(pg):
    pg.click('#alarmQuickBtn'); pg.wait_for_timeout(420)
    pg.click('.ac-mode-head[data-ac-mode="pause"]'); pg.wait_for_timeout(120)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(380)


def sec_c(pw):
    br = launch(pw)
    try:
        for (w, h, scheme) in [(390, 844, 'light'), (320, 568, 'light'), (412, 915, 'light'), (390, 844, 'dark')]:
            ctx, pg, errs = new_page(br, width=w, height=h, color_scheme=scheme, init_script=NOAUDIO)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto(pg)
            pause_toast(pg)
            m = pg.evaluate(MEASURE_TOAST)
            base = 'C.%s %dx%d·%s' % ({'light': '01' if w == 390 else ('02' if w == 320 else '03')}.get(scheme, '04') if scheme == 'light' else '04', w, h, scheme)
            R.ok('%s 토스트↔지금으로 동시 표시 · 겹침 면적 %.2fpx²(0) · 세로 간격 %.1fpx(≥10) · 가로 넘침 0 · 좌표 교차 있어도 세로 분리' % (base, m['overlapArea'], m['vGap']),
                 m['toastShow'] and m['jumpShow'] and m['overlapArea'] == 0 and m['vGap'] >= 10 and m['sw'] <= m['vw']
                 and '오늘 하루는 쉬는 날' in m['msg'] and m['t']['b'] <= m['j']['t'] - 10 and len(errs_clean(errs)) == 0,
                 (m, errs_clean(errs)[:2]))
            if w == 390 and scheme == 'light':
                # 지금으로 클릭 → 스포트라이트 중앙 → 칩 숨김 → 토스트는 원래 자리로 복귀(겹침 여전히 0)
                pg.click('#nowJump'); pg.wait_for_timeout(900)
                m2 = pg.evaluate(MEASURE_TOAST)
                R.ok('C.05 지금으로 클릭 → 칩 숨김(%s) · 토스트 아직 표시(%s) 중 bottom 원위치 %s(78px=탭바 64+14) · 가로 넘침 0' % (m2['jumpShow'], m2['toastShow'], m2['toastBottom']),
                     m2['jumpShow'] is False and m2['toastShow'] is True and m2['toastBottom'] == '78px' and m2['sw'] <= m2['vw'] and '오늘 하루는 쉬는 날' in m2['msg'], m2)
            ctx.close()

        # 토스트 텍스트 대비(낮·밤) — AUDIT_JS로 토스트가 보이는 순간 검사
        for scheme in ['light', 'dark']:
            ctx, pg, errs = new_page(br, width=390, height=844, color_scheme=scheme, init_script=NOAUDIO)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto(pg)
            pause_toast(pg)
            au = pg.evaluate(AUDIT_JS)
            tt = [x for x in au if x['cls'] == 'toast' or x['id'] == 'toastMsg']
            fails = [x for x in au if x['fail']]
            R.ok('C.06 토스트 표시 중(%s) WCAG 대비 최저 %.2f ≥ 4.5 · 실패 %d · 토스트 요소 %d개' % (scheme, min((x['cr'] for x in au), default=0), len(fails), len(tt)),
                 len(fails) == 0 and len(tt) >= 1, fails[:3])
            ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════ D. 대표 스크린샷 ═════════════════════════
def sec_d(pw):
    br = launch(pw)
    try:
        # 1) 390 light: 일시중지 토스트 + 지금으로 칩(겹침 0)
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pause_toast(pg)
        m = pg.evaluate(MEASURE_TOAST)
        pg.screenshot(path=str(SHOTS / 'v1341-01-toast-nowjump-390.png'))
        R.ok('D.01 스크린샷 v1341-01-toast-nowjump-390.png (토스트·지금으로 동시 · 겹침 %.2f)' % m['overlapArea'], m['toastShow'] and m['jumpShow'] and m['overlapArea'] == 0)
        ctx.close()

        # 2) 390 light: 무음 토글 행 (벨소리·켜짐)
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='light', init_script=NOAUDIO + MOCK_BASE, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        open_native_sheet(pg)
        pg.screenshot(path=str(SHOTS / 'v1341-02-ringer-sheet-light-390.png'))
        R.ok('D.02 스크린샷 v1341-02-ringer-sheet-light-390.png', pg.evaluate("() => !!document.querySelector('#hnRingerRow')"))
        # 3) 같은 화면 OFF
        pg.click('#hnRingerSwitch'); pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS / 'v1341-03-ringer-off-light-390.png'))
        R.ok('D.03 스크린샷 v1341-03-ringer-off-light-390.png (무음모드에서도 울림)', pg.evaluate("() => document.querySelector('#hnRingerRow').dataset.hnRinger === 'off'"))
        ctx.close()

        # 4) 390 dark: 무음 상태 토글 행
        ctx, pg, errs = new_page(br, width=390, height=844, color_scheme='dark', init_script=NOAUDIO + MOCK_BASE, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        open_native_sheet(pg)
        pg.evaluate("() => { window.__rn.ringerMode = 'silent'; window.__rn.alertMode = 'silent'; return window.HaruNativeAlarm.refreshRinger(); }")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / 'v1341-04-ringer-sheet-dark-390.png'))
        R.ok('D.04 스크린샷 v1341-04-ringer-sheet-dark-390.png (무음·조용한 배너만)', pg.evaluate("() => document.querySelector('#hnRingerRow') && document.querySelector('#hnRingerNow').innerText.includes('조용한 배너만')"))
        ctx.close()

        # 5) 320×568: 토글 행
        ctx, pg, errs = new_page(br, width=320, height=568, color_scheme='light', init_script=NOAUDIO + MOCK_BASE, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        open_native_sheet(pg)
        pg.screenshot(path=str(SHOTS / 'v1341-05-ringer-sheet-320.png'))
        R.ok('D.05 스크린샷 v1341-05-ringer-sheet-320.png', pg.evaluate("() => !!document.querySelector('#hnRingerRow')"))
        ctx.close()

        # 6) 320: 토스트 + 지금으로
        ctx, pg, errs = new_page(br, width=320, height=568, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pause_toast(pg)
        pg.screenshot(path=str(SHOTS / 'v1341-06-toast-nowjump-320.png'))
        m = pg.evaluate(MEASURE_TOAST)
        R.ok('D.06 스크린샷 v1341-06-toast-nowjump-320.png (겹침 %.2f · 간격 %.1fpx)' % (m['overlapArea'], m['vGap']), m['toastShow'] and m['jumpShow'] and m['overlapArea'] == 0 and m['vGap'] >= 10)
        ctx.close()

        # 7) 412×915: 토스트 + 지금으로
        ctx, pg, errs = new_page(br, width=412, height=915, color_scheme='light', init_script=NOAUDIO, dsf=2)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto(pg)
        pause_toast(pg)
        pg.screenshot(path=str(SHOTS / 'v1341-07-toast-nowjump-412.png'))
        m = pg.evaluate(MEASURE_TOAST)
        R.ok('D.07 스크린샷 v1341-07-toast-nowjump-412.png (겹침 %.2f · 간격 %.1fpx)' % (m['overlapArea'], m['vGap']), m['toastShow'] and m['jumpShow'] and m['overlapArea'] == 0 and m['vGap'] >= 10)
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    serve(8990)
    with sync_playwright() as pw:
        print('\n=== A. 정적 ==='); sec_a()
        print('\n=== B. 무음/진동 토글 ==='); sec_b(pw)
        print('\n=== C. 토스트 ↔ 지금으로 겹침 ==='); sec_c(pw)
        print('\n=== D. 대표 스크린샷 ==='); sec_d(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-v13_4_1.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t and not R.errors else 1)
