# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.4.1 (v2.11.5 / haru-block-v13-4-1) — 라이브 배포 검증.

· 배포 파일 13종 sha256 로컬=라이브
· sw.js CACHE haru-block-v13-4-1 · app.js version 2.11.5 · v13.4 알람·스케줄 퀵 제어·커스텀 SVG 코드 · v13.4.1 무음/진동 토글·토스트 겹침
· 라이브 실제 화면:
  • v13.4.1: 토스트↔우하단 '지금으로' 겹침 0px(320·390·412·낮밤) · 2.10-ringer 웹 토글(모의 플러그인 켜기/끄기/오류 방어·구버전 숨김·낮밤 대비 ≥4.5)
  • 헤더 커스텀 SVG 4버튼(캘린더 날짜 숫자·대기화면·알람 3상태·타이머) — 390·412(밤)·320 · 이모지 0 · 시계 글자와 버튼 실제 간격 ≥ 6px · 넘침/겹침 0
  • 알람 · 스케줄 퀵 제어: normal → mute(block/today/manual) → 새로고침 보존 → 다시 켜기 → pause(today/tomorrow/date/manual) → 배너/읽기 전용 → 배너 다시 켜기 → 보호자 확인 토글
  • 타이머 컨트롤 커스텀 SVG(⏸ ▶ ↺ ✓ 제거) · 보정 배지 right 2px · 한 화면 수납
  • 알람 시트 전체 텍스트 대비 ≥ 4.5 (light/dark)
  • 04:21 스포트라이트 정중앙 · 캘린더 대비 · 10:00 첫 화면(390)
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner
from contrast_helper import AUDIT_JS
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
TITLE = '잔소리 스케줄러: 자기주도시간표·타임타이머·목소리알람'
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
RAND_HOOK = "(function(){ var _mr = Math.random; window.__gateForce = 0; Math.random = function(){ if (window.__gateForce > 0) { window.__gateForce--; return 0.4; } return _mr(); }; })();"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fetch(url, tries=16, delay=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url + ('?t=%d' % int(time.time() * 1000) if '?' not in url else ''), headers={'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read()
        except Exception as e:
            last = e
            time.sleep(delay)
    return 0, b''


files = ['index.html', 'voice-packs.js', 'phrases.js', 'app.js', 'native-alarm.js', 'sw.js', 'manifest.webmanifest', 'vendor/peerjs.min.js',
         'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png', 'fonts/pretendard-var.woff', 'fonts/jua.woff']


def sec_static():
    for f in files:
        st, body = fetch(LIVE + f)
        loc = (LOCAL / f).read_bytes()
        R.ok('LIVE 파일 %s: 200 OK · 로컬과 sha256 일치(%d bytes)' % (f, len(loc)), st == 200 and sha(body) == sha(loc), (st, len(body), len(loc), sha(body)[:10], sha(loc)[:10]))
    st, body = fetch(LIVE + 'sw.js')
    R.ok('LIVE sw.js: CACHE haru-block-v13-4-1 · 이전(v13-4·v13-3) 캐시명 없음 · PRECACHE 전체',
         st == 200 and b"const CACHE = 'haru-block-v13-4-1';" in body and b"const CACHE = 'haru-block-v13-4';" not in body and b"const CACHE = 'haru-block-v13-3';" not in body and b"voice-packs.js" in body, st)
    st, body = fetch(LIVE + 'app.js')
    R.ok('LIVE app.js: version 2.11.5 · hb:alarmControl:v1·hb:pausedDates:v1 · setAlarmControl/applyAlarmControl/openAlarmControlSheet · fireAlarm/checkAlarms/onTimerFinished 정지 · uiIco SVG 세트',
         st == 200 and b"version: '2.11.5'" in body and b"alarmControl: 'hb:alarmControl:v1'" in body and b"pausedDates: 'hb:pausedDates:v1'" in body
         and b'function openAlarmControlSheet' in body and b'function applyAlarmControl' in body and b'function timerMainBtnHTML' in body
         and 'if (acPaused()) return;  // v13.4: 쉬는 날 — 잔소리·알람 완전 정지'.encode() in body and b'var SVGS = {' in body, st)
    st, body = fetch(LIVE + 'index.html')
    hdr = body[body.index(b'<header'):body.index(b'</header>')]
    R.ok('LIVE index.html: 헤더 이모지 0 · calOpenBtn(날짜 숫자 #calDateNum)·standOpenBtn·alarmQuickBtn 3상태·topTimerBtn SVG · CSS pause #1B0F08/gold/perm-warn/ttr-badge right 2px/38px 컴팩트',
         st == 200 and not any(x.encode() in hdr for x in ['📅', '🖥️', '⏱', '🔔', '⏸', '▶', '↺', '✓']) and b'id="calOpenBtn"' in hdr and b'id="alarmQuickBtn"' in hdr
         and b'id="calDateNum"' in hdr and hdr.count(b'viewBox="0 0 24 24"') >= 5 and b'stroke-width="1.9"' in hdr
         and b'.ac-quick-btn[data-ac-state="pause"]{background:var(--brand);border-color:var(--brand);color:#1B0F08' in body and b'top:-7px;right:2px;' in body
         and b'.hn-icon-btn{width:38px;height:44px}' in body and b'.ac-quick-btn.perm-warn::after' in body, st)
    st, body = fetch(LIVE + 'native-alarm.js')
    R.ok('LIVE native-alarm.js: hb:alarmControl:v1 차단(buildSchedule []) · hb-alarm-control 즉시 동기화 · 권한 경고 perm-warn · 테스트 버튼 SVG',
         st == 200 and b"var K_ALARM_CTL = 'hb:alarmControl:v1'" in body and b'function alarmControlBlocking()' in body and b'if (alarmControlBlocking()) return [];' in body
         and b"window.addEventListener('hb-alarm-control'" in body and b"qb.classList.toggle('perm-warn'" in body and b'hn-test-ico' in body, st)
    st, body = fetch(HUB)
    R.ok('허브(index.html) 200 OK · 잔소리 스케줄러 카드 존재', st == 200 and b'haru-block' in body and '잔소리 스케줄러'.encode() in body, st)


HDR_LIVE_JS = r"""() => {
  const parse = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (m) { const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2] }; } const c = String(s).match(/color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/); if (c) return { r: Math.round(parseFloat(c[1]) * 255), g: Math.round(parseFloat(c[2]) * 255), b: Math.round(parseFloat(c[3]) * 255) }; return null; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const q = s => document.querySelector(s);
  const ids = ['calOpenBtn', 'standOpenBtn', 'alarmQuickBtn', 'topTimerBtn'];
  const btns = ids.map(id => { const el = document.getElementById(id); const svg = el.querySelector('svg.hd-svg'); const r = el.getBoundingClientRect(); const cs = getComputedStyle(svg); return { id, l: Math.round(r.left * 10) / 10, r: Math.round(r.right * 10) / 10, h: Math.round(r.height), w: Math.round(r.width), svgW: Math.round(svg.getBoundingClientRect().width), strokeW: cs.strokeWidth, cr: Math.round(ratio(parse(getComputedStyle(el).backgroundColor), parse(cs.color)) * 100) / 100, state: el.dataset.acState || '' }; });
  const ov = []; for (let i = 1; i < btns.length; i++) { const a = btns[i - 1], b = btns[i]; if (Math.min(a.r, b.r) - Math.max(a.l, b.l) > 0.5) ov.push([a.id, b.id]); }
  const nc = q('#nowClock'), rg = document.createRange(); rg.selectNodeContents(nc); const ncr = rg.getBoundingClientRect();
  const drg = document.createRange(); drg.selectNodeContents(q('#dateChip')); const dcr = drg.getBoundingClientRect(); const cb = q('.topbar-clock').getBoundingClientRect();
  const textRight = Math.max(ncr.right, Math.min(dcr.right, cb.right));
  const hdr = q('#appHeader');
  return { v: HB.version, title: document.title, vw: innerWidth, sw: document.documentElement.scrollWidth, hdrH: Math.round(hdr.getBoundingClientRect().height), gapText: Math.round((btns[0].l - textRight) * 10) / 10,
    inView: btns.every(x => x.l >= 0 && x.r <= innerWidth), btns, overlaps: ov, lbl: q('#standOpenBtn .hn-lbl').textContent, dateNum: q('#calDateNum').textContent.trim(),
    headerText: hdr.innerText.replace(/\s+/g, ' ').trim() };
}"""


def sec_header_live(pw):
    for (w, h, scheme, shot) in [(390, 844, 'light', 'v134-20-live-header-390.png'), (412, 915, 'dark', 'v134-21-live-header-dark-412.png'), (320, 568, 'light', 'v134-22-live-header-320.png')]:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO, color_scheme=scheme)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(950)
            m = pg.evaluate(HDR_LIVE_JS)
            R.ok('LIVE 헤더 %d %s: v%s · 4버튼 SVG(16px+ · 1.9px · 대비 ≥ 4.5) · 글자↔버튼 실제 간격 %.1fpx ≥ 6 · 겹침/넘침 0 · 날짜 "%s" · 대기화면 라벨 · 이모지 0' % (w, scheme, m['v'], m['gapText'], m['dateNum']),
                 m['v'] == '2.11.5' and m['title'] == TITLE and m['sw'] == w and m['inView'] and len(m['overlaps']) == 0 and m['gapText'] >= 6 and m['hdrH'] <= 76
                 and all(b['svgW'] >= 16 and b['strokeW'] == '1.9px' and b['cr'] >= 4.5 and b['h'] >= 44 for b in m['btns']) and m['lbl'] == '대기화면' and m['dateNum'] == '24'
                 and not re.search('[\U0001F300-\U0001FAFF\u2600-\u27BF]', m['headerText']), m)
            pg.screenshot(path=str(SHOTS / shot))
            R.ok('LIVE 헤더 %d 콘솔/페이지 오류 0' % w, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
            ctx.close()
        finally:
            try: br.close()
            except Exception: pass


SHEET_AUDIT_JS = r"""() => {
  const parse = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const parseAll = s => { const out = []; let m; const re = /rgba?\(([^)]+)\)/g; while ((m = re.exec(String(s)))) { const p = m[1].split(',').map(x => parseFloat(x)); if (p.length >= 3 && !isNaN(p[0])) out.push({ r: p[0], g: p[1], b: p[2] }); } const re2 = /color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)/g; while ((m = re2.exec(String(s)))) out.push({ r: Math.round(parseFloat(m[1]) * 255), g: Math.round(parseFloat(m[2]) * 255), b: Math.round(parseFloat(m[3]) * 255) }); return out; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const bgStopsOf = el => { let e = el; while (e && e.nodeType === 1) { const cs = getComputedStyle(e); const c = parse(cs.backgroundColor); const stops = []; if (cs.backgroundImage && cs.backgroundImage !== 'none') stops.push(...parseAll(cs.backgroundImage)); if (c && c.a > 0.5) stops.push(c); if (stops.length) return stops; e = e.parentElement; } return [{ r: 255, g: 255, b: 255 }]; };
  const scope = document.querySelector('#modalRoot .ac-sheet'); if (!scope) return null;
  const out = [];
  for (const e of scope.querySelectorAll('*')) {
    if (['SCRIPT', 'STYLE', 'SVG', 'PATH', 'CIRCLE', 'LINE', 'DEFS', 'G', 'RECT', 'TEXT'].includes(e.tagName)) continue;
    if (e.closest('svg')) continue;
    let t = ''; for (const n of e.childNodes) if (n.nodeType === 3) t += n.textContent; if (!t.trim()) continue;
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.5) continue; if (e.closest('[hidden]')) continue;
    const fg = parse(cs.color); if (!fg || fg.a < 0.5) continue;
    const stops = bgStopsOf(e); let worst = null;
    for (const bg of stops) { const cr = ratio(fg, bg); if (worst === null || cr < worst) worst = cr; }
    out.push({ txt: t.replace(/\s+/g, ' ').trim().slice(0, 24), cr: Math.round(worst * 100) / 100, fail: worst < 4.5 });
  }
  const fails = out.filter(r => r.fail);
  return { n: out.length, min: Math.round(Math.min(...out.map(r => r.cr)) * 100) / 100, fails: fails.slice(0, 4), sw: scope.scrollWidth, cw: scope.clientWidth, text: scope.innerText.replace(/\s+/g, ' ').trim() };
}"""


def sec_alarm_live(pw):
    """라이브: normal → mute(block/today/manual) → 새로고침 보존 → 다시 켜기 → pause(today/tomorrow/date/manual) → 배너/읽기 전용 → 배너 다시 켜기 → 보호자 확인."""
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO + RAND_HOOK, color_scheme='light')
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
        a0 = pg.evaluate("() => ({ v: HB.version, ac: HB.getAlarmControl(), st: document.querySelector('#alarmQuickBtn').dataset.acState })")
        R.ok('LIVE 알람 시작 상태: v%s · normal · 헤더 normal' % a0['v'], a0['v'] == '2.11.5' and a0['ac']['mode'] == 'normal' and a0['st'] == 'normal', a0)
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(480)
        sh = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .ac-sheet'); if (!s) return null; const tx = s.innerText.replace(/\\s+/g, ' ').trim(); return { title: s.querySelector('.sheet-title').textContent.trim(), cards: [...s.querySelectorAll('.ac-mode-card')].map(c => c.dataset.acCard), svgs: s.querySelectorAll('svg').length, emoji: ['⏸', '▶', '↺', '✓', '🔔', '🔕', '📅', '🖥️'].filter(x => tx.includes(x)) }; }""")
        R.ok('LIVE 알람 시트 열림: “알람 · 스케줄 퀵 제어” · 정상→무음→일시중지 3장 · SVG 7+ · 이모지 0',
             sh and '알람 · 스케줄 퀵 제어' in sh['title'] and sh['cards'] == ['normal', 'mute', 'pause'] and sh['svgs'] >= 7 and sh['emoji'] == [], sh)

        pg.click('.ac-mode-head[data-ac-mode="mute"]'); pg.wait_for_timeout(420)
        m1 = pg.evaluate("() => HB.getAlarmControl()")
        R.ok('LIVE 무음 1탭 → mute · 오늘 하루 · until 내일 00:00',
             m1['mode'] == 'mute' and m1['scope'] == 'today' and m1['until'] == '2026-12-24T15:00:00.000Z', m1)
        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="block"]'); pg.wait_for_timeout(400)
        m2 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), sub: document.querySelector('#acStatusSub').textContent.trim() })")
        R.ok('LIVE 무음 “지금 블록만” → until 10:15 · 안내 “지금 블록 … 10:15”', m2['ac']['scope'] == 'block' and m2['ac']['until'] == '2026-12-24T01:15:00.000Z' and '지금 블록' in m2['sub'] and '10:15' in m2['sub'], m2)
        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="today"]'); pg.wait_for_timeout(350)
        pg.click('[data-ac-card="mute"] .ac-scope[data-ac-scope="manual"]'); pg.wait_for_timeout(350)
        m3 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), st: document.querySelector('#alarmQuickBtn').dataset.acState, aria: document.querySelector('#alarmQuickBtn').getAttribute('aria-label') })")
        R.ok('LIVE 무음 “직접 다시 켤 때까지” → until null · 헤더 mute · aria “직접 켤 때까지”', m3['ac']['mode'] == 'mute' and m3['ac']['scope'] == 'manual' and m3['ac']['until'] is None and m3['st'] == 'mute' and '직접 켤 때까지' in m3['aria'], m3)

        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
        m4 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), st: document.querySelector('#alarmQuickBtn').dataset.acState, muteIco: getComputedStyle(document.querySelector('#alarmQuickBtn .ac-ico-mute')).display })")
        R.ok('LIVE 새로고침 뒤 mute/manual 보존 · 헤더 무음 아이콘 표시', m4['ac']['mode'] == 'mute' and m4['ac']['scope'] == 'manual' and m4['st'] == 'mute' and m4['muteIco'] != 'none', m4)
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(420)
        pg.click('#acResumeBtn'); pg.wait_for_timeout(420)
        m5 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), st: document.querySelector('#alarmQuickBtn').dataset.acState })")
        R.ok('LIVE 시트 “다시 켜기” → normal 복귀 · 헤더 normal', m5['ac']['mode'] == 'normal' and m5['st'] == 'normal', m5)

        pg.click('.ac-mode-head[data-ac-mode="pause"]'); pg.wait_for_timeout(450)
        p1 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), pd: HB.getPausedDates(), status: document.querySelector('#acStatusTitle').textContent.trim() })")
        R.ok('LIVE 일시중지 1탭 → pause · 오늘 하루 · pausedDates=[12/24] · 상태 “쉬는 날 · 스케줄 일시중지 중”',
             p1['ac']['mode'] == 'pause' and p1['ac']['scope'] == 'today' and p1['ac']['until'] == '2026-12-24T15:00:00.000Z' and p1['pd'] == ['2026-12-24'] and '쉬는 날' in p1['status'], p1)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
        p2 = pg.evaluate("""() => { const b = document.querySelector('#acPauseBanner'), sb = document.querySelector('#schedBody'), c = document.querySelector('#schedBody .block-card'); return { banner: !!b, txt: b ? b.innerText.replace(/\\s+/g, ' ').trim() : '', rb: document.querySelector('#acResumeBtn') ? Math.round(document.querySelector('#acResumeBtn').getBoundingClientRect().height) : 0, ro: sb ? sb.classList.contains('ac-readonly') : false, pe: c ? getComputedStyle(c).pointerEvents : '', op: c ? parseFloat(getComputedStyle(c).opacity) : 1, hst: document.querySelector('#alarmQuickBtn').dataset.acState }; }""")
        R.ok('LIVE 오늘 탭 배너 “쉬는 날 · 스케줄 일시중지 중” + 다시 켜기(%dpx) · 카드 읽기 전용(pointer none · 흐리게 %.2f) · 헤더 pause' % (p2['rb'], p2['op']),
             p2['banner'] and '쉬는 날 · 스케줄 일시중지 중' in p2['txt'] and p2['rb'] >= 44 and p2['ro'] and p2['pe'] == 'none' and p2['op'] < 0.7 and p2['hst'] == 'pause', p2)
        pg.screenshot(path=str(SHOTS / 'v134-25-live-paused-today-390.png'))
        log0 = pg.evaluate("() => HB.getLog(HB.S.mode)")
        pg.evaluate("() => { const b = document.querySelector('#schedBody .block-card .check-btn'); if (b) b.click(); }"); pg.wait_for_timeout(300)
        log1 = pg.evaluate("() => HB.getLog(HB.S.mode)")
        R.ok('LIVE 쉬는 날 카드 체크 무시(읽기 전용) · 일정 기록 변화 0', log0 == log1, (log0, log1))
        st0 = pg.evaluate("() => { const r = HB.statsRange('today'); return { plan: r.plannedBlocks, rate: r.rate }; }")
        R.ok('LIVE 쉬는 날 공부 통계 누락 감점 정지: 오늘 계획 %d블록 · 달성률 %s(null)' % (st0['plan'], st0['rate']), st0['plan'] == 0 and st0['rate'] is None, st0)

        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(420)
        pg.click('[data-ac-card="pause"] .ac-scope[data-ac-scope="tomorrow"]'); pg.wait_for_timeout(400)
        p3 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), pd: HB.getPausedDates() })")
        R.ok('LIVE 일시중지 “내일까지 쉬기” → until 12/26 00:00 · pausedDates 24·25', p3['ac']['scope'] == 'tomorrow' and p3['ac']['until'] == '2026-12-25T15:00:00.000Z' and p3['pd'] == ['2026-12-24', '2026-12-25'], p3)
        pg.evaluate("""() => { const i = document.querySelector('#acDateInput'); i.value = '2026-12-27'; i.dispatchEvent(new Event('change', { bubbles: true })); }""")
        pg.click('#acDateApply'); pg.wait_for_timeout(420)
        p4 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), pd: HB.getPausedDates(), sub: document.querySelector('#acStatusSub').textContent.trim() })")
        R.ok('LIVE 일시중지 “날짜 지정” 12/27 → until 12/28 00:00 · pausedDates 24~27 · 안내 “12/27 (일)까지”',
             p4['ac']['scope'] == 'date' and p4['ac']['until'] == '2026-12-27T15:00:00.000Z' and p4['pd'] == ['2026-12-24', '2026-12-25', '2026-12-26', '2026-12-27'] and '12/27' in p4['sub'], p4)
        pg.click('[data-ac-card="pause"] .ac-scope[data-ac-scope="manual"]'); pg.wait_for_timeout(400)
        p5 = pg.evaluate("() => HB.getAlarmControl()")
        R.ok('LIVE 일시중지 “직접 다시 켤 때까지” → until null', p5['mode'] == 'pause' and p5['scope'] == 'manual' and p5['until'] is None, p5)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(450)
        pg.click('#acResumeBtn'); pg.wait_for_timeout(750)
        p6 = pg.evaluate("() => ({ ac: HB.getAlarmControl(), banner: !!document.querySelector('#acPauseBanner'), ro: document.querySelector('#schedBody').classList.contains('ac-readonly'), st: document.querySelector('#alarmQuickBtn').dataset.acState })")
        R.ok('LIVE 배너 “다시 켜기” → normal · 배너/읽기 전용 해제 · 헤더 normal', p6['ac']['mode'] == 'normal' and p6['banner'] is False and p6['ro'] is False and p6['st'] == 'normal', p6)

        # 보호자 확인 토글 ON → 무음 시도 → 곱셈 통과 → mute · 토글은 다시 게이트로 OFF
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(420)
        pg.click('#acGateToggle'); pg.wait_for_timeout(380)
        g1 = pg.evaluate("() => ({ lock: HB.getAlarmControl().lockWithGate, gate: !!document.querySelector('#modalRoot .gate-sheet') })")
        pg.evaluate("() => { window.__gateForce = 2; }")
        pg.click('.ac-mode-head[data-ac-mode="mute"]'); pg.wait_for_timeout(450)
        g2 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), title: document.querySelector('#modalRoot .gate-sheet .sheet-title') ? document.querySelector('#modalRoot .gate-sheet .sheet-title').textContent.trim() : '', mode: HB.getAlarmControl().mode })")
        pg.click('.gate-key[data-k="2"]'); pg.click('.gate-key[data-k="5"]'); pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(500)
        g3 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), mode: HB.getAlarmControl().mode, scope: HB.getAlarmControl().scope, lock: HB.getAlarmControl().lockWithGate })")
        R.ok('LIVE 보호자 확인 토글 ON(바로) → 무음 시도에 곱셈 게이트 · 정답 25 → mute/오늘 하루 적용 · 잠금 유지',
             g1['lock'] is True and g1['gate'] is False and g2['gate'] is True and g2['title'] == '보호자 확인' and g2['mode'] == 'normal' and g3['gate'] is False and g3['mode'] == 'mute' and g3['scope'] == 'today' and g3['lock'] is True, (g1, g2, g3))
        pg.click('#acResumeBtn'); pg.wait_for_timeout(350)
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        pg.evaluate("() => { window.__gateForce = 2; }")
        pg.click('#acGateToggle'); pg.wait_for_timeout(420)
        g4 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), lock: HB.getAlarmControl().lockWithGate })")
        pg.click('.gate-key[data-k="2"]'); pg.click('.gate-key[data-k="5"]'); pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(450)
        g5 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), lock: HB.getAlarmControl().lockWithGate, mode: HB.getAlarmControl().mode })")
        R.ok('LIVE 보호자 확인 토글 OFF도 게이트 → 정답 25 → lockWithGate false · 상태 normal', g4['gate'] is True and g4['lock'] is True and g5['gate'] is False and g5['lock'] is False and g5['mode'] == 'normal', (g4, g5))
        pg.keyboard.press('Escape'); pg.wait_for_timeout(350)
        sn = pg.evaluate("() => { const st0 = HB.statsRange('today'); return { plan: st0.plannedBlocks, rate: st0.rate }; }")
        R.ok('LIVE 다시 켠 뒤 오늘 공부 통계 계획 %d블록 복귀(달성률 %s)' % (sn['plan'], sn['rate']), sn['plan'] > 0 and sn['rate'] is not None, sn)
        R.ok('LIVE 알람 흐름 콘솔/페이지 오류 0 · 가로 넘침 0', len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0 and pg.evaluate('document.documentElement.scrollWidth') == 390, errs[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


def sec_sheet_contrast_live(pw):
    for scheme in ['light', 'dark']:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO, color_scheme=scheme)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
            pg.click('#alarmQuickBtn'); pg.wait_for_timeout(450)
            res = []
            for label, js in [('normal', None), ('mute', "HB.setAlarmControl('mute','today')"), ('pause', "HB.setAlarmControl('pause','date','2026-12-27')")]:
                if js:
                    pg.evaluate("() => { " + js + "; }"); pg.wait_for_timeout(450)
                m = pg.evaluate(SHEET_AUDIT_JS)
                res.append((label, m))
                R.ok('LIVE 알람 시트 대비 (%s·%s): 텍스트 %d개 최저 %.2f ≥ 4.5 · 실패 %d · 넘침 %d' % (scheme, label, m['n'], m['min'], len(m['fails']), m['sw'] - m['cw']),
                     len(m['fails']) == 0 and m['min'] >= 4.5 and m['sw'] <= m['cw'], m['fails'])
            pg.screenshot(path=str(SHOTS / ('v134-23-live-alarm-sheet-%s-390.png' % scheme)))
            R.ok('LIVE 알람 시트 대비 %s 콘솔 오류 0' % scheme, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
            ctx.close()
        finally:
            try: br.close()
            except Exception: pass


TIMER_JS = """() => {
  const q = s => document.querySelector(s);
  const tb = q('#tabbar').getBoundingClientRect(); const scr = document.documentElement;
  const d = q('#timerDone').getBoundingClientRect();
  const seg = [...document.querySelectorAll('#panel-timer .tm-seg')].map(b => Math.round(b.getBoundingClientRect().height));
  return { tabTop: Math.round(tb.top * 10) / 10, doneBottom: Math.round(d.bottom * 10) / 10, gap: Math.round((tb.top - d.bottom) * 10) / 10,
    scrollH: scr.scrollHeight, clientH: scr.clientHeight, seg, sw: scr.scrollWidth, iw: innerWidth,
    hintH: Math.round(q('#timerHint').getBoundingClientRect().height * 10) / 10,
    tt: Math.round(q('#ttBox').getBoundingClientRect().height),
    startRects: q('#timerStart').querySelectorAll('svg rect').length, startText: q('#timerStart').textContent.trim(),
    resetSvg: q('#timerReset').querySelectorAll('svg').length, doneSvg: q('#timerDone').querySelectorAll('svg').length, plusSvg: q('#timerPlus').querySelectorAll('svg').length,
    bad: ['⏸', '▶', '↺', '✓', '🕒', '✋', '🛠'].filter(x => q('#panel-timer').innerText.includes(x)) };
}"""


def sec_timer_live(pw):
    for (w, h, scheme, shot) in [(390, 844, 'light', 'v134-24-live-timer-390.png'), (412, 915, 'dark', 'v134-24b-live-timer-dark-412x915.png')]:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO, color_scheme=scheme)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
            pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(550)
            m = pg.evaluate(TIMER_JS)
            R.ok('LIVE 타이머 %dx%d %s: 컨트롤 전부 SVG(일시정지 rect2 · 리셋/완료/+5분) · 이모지 0 · 완료 여유 %.1fpx ≥ 8 · scrollHeight %d ≤ %d · 다이얼 %dpx' % (w, h, scheme, m['gap'], m['scrollH'], m['clientH'], m['tt']),
                 m['startRects'] == 2 and m['startText'] == '일시정지' and m['resetSvg'] == 1 and m['doneSvg'] == 1 and m['plusSvg'] == 1 and m['bad'] == []
                 and m['gap'] >= 8 and m['scrollH'] <= m['clientH'] and m['sw'] == m['iw'] and m['tt'] >= 240 and m['hintH'] <= 18, m)
            pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(420)
            bd = pg.evaluate("() => { const cs = getComputedStyle(document.querySelector('#topTimerBadge')); const r = document.querySelector('#topTimerBadge').getBoundingClientRect(), b = document.querySelector('#topTimerBtn').getBoundingClientRect(); return { right: cs.right, top: cs.top, vis: cs.display, inX: r.right <= innerWidth && r.left >= b.left && r.right <= b.right, topOK: r.top >= 0 }; }")
            R.ok('LIVE 보정 배지 %dx%d %s: right %s · top %s · 버튼 안쪽·화면 안(잘림 0)' % (w, h, scheme, bd['right'], bd['top']),
                 bd['right'] == '2px' and bd['top'] == '-7px' and bd['vis'] != 'none' and bd['inX'] and bd['topOK'], bd)
            pg.click('#timerStart'); pg.wait_for_timeout(450)
            st = pg.evaluate("() => ({ rects: document.querySelector('#timerStart').querySelectorAll('svg rect').length, text: document.querySelector('#timerStart').textContent.trim(), fill: document.querySelector('#timerStart svg rect') ? document.querySelector('#timerStart svg rect').getAttribute('fill') : '' })")
            R.ok('LIVE 실행 중 일시정지 버튼 %dx%d %s: SVG 이중 막대(rect 2 · fill currentColor) + “일시정지”' % (w, h, scheme),
                 st['rects'] == 2 and st['text'] == '일시정지' and st['fill'] == 'currentColor', st)
            pg.screenshot(path=str(SHOTS / shot))
            R.ok('LIVE 타이머 %d 콘솔 오류 0' % w, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
            ctx.close()
        finally:
            try: br.close()
            except Exception: pass


SPOT_JS = """() => {
  const ov = (a, b) => (a && b) ? Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t)) : 0;
  const rr = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height, cx: (b.left + b.right) / 2 }; };
  const card = document.querySelector('#schedBody .block-card.is-spotlight'); if (!card) return { err: 'no spotlight' };
  const cs = getComputedStyle(card);
  const meta = card.querySelector('.spot-meta'), remain = card.querySelector('.spot-remain'), pct = card.querySelector('.spot-pct');
  const grip = card.querySelector('.card-move-grip'), bar = grip ? grip.querySelector('.grip-bar') : null, prog = card.querySelector('.card-prog');
  const o = { v: HB.version, title: document.title, sw: document.documentElement.scrollWidth, tabs: [...document.querySelectorAll('#tabbarInner .tab-btn')].map(b => b.querySelector('span').textContent.trim()).join(','),
    sumH: Math.round(document.querySelector('#todaySummary').getBoundingClientRect().height), todoOpen: document.querySelector('#todoCard').classList.contains('open'),
    cardTitle: card.querySelector('.card-title').textContent.trim(), padBottom: cs.paddingBottom, transform: cs.transform,
    card: rr(card), meta: rr(meta), remain: rr(remain), pct: rr(pct), grip: rr(grip), gripBar: rr(bar), prog: rr(prog),
    standLbl: document.querySelector('#standOpenBtn .hn-lbl') ? document.querySelector('#standOpenBtn .hn-lbl').textContent : '' };
  o.over = { remain_grip: ov(o.remain, o.grip), remain_gripBar: ov(o.remain, o.gripBar), pct_grip: ov(o.pct, o.grip), meta_grip: ov(o.meta, o.grip), meta_gripBar: ov(o.meta, o.gripBar), meta_prog: ov(o.meta, o.prog), gripBar_prog: ov(o.gripBar, o.prog), grip_prog: ov(o.grip, o.prog) };
  o.gaps = { meta_to_grip: o.grip.t - o.meta.b, bar_to_prog: o.prog ? o.prog.t - o.gripBar.b : null };
  o.leftGap = o.card.l; o.rightGap = innerWidth - o.card.r; o.centerDiff = Math.abs(o.card.cx - o.grip.cx);
  const head = document.querySelector('#appHeader').getBoundingClientRect().bottom, tab = document.querySelector('#tabbar').getBoundingClientRect().top;
  o.centerOff = Math.round(Math.abs((o.card.t + o.card.h / 2) - (head + (tab - head) / 2)) * 100) / 100;
  return o;
}"""


def live_spot_check(pw, tag, w, h, dt, shot=None):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO)
        pg.clock.install(time=dt)
        goto_retry(pg, LIVE)
        pg.wait_for_function('window.__hbReady === true', timeout=25000)
        pg.wait_for_timeout(950)
        m = pg.evaluate(SPOT_JS)
        R.ok('%s 라이브 로드: 버전 %s · 문서 제목 유지 · %d 넘침 0' % (tag, m['v'], w), m['v'] == '2.11.5' and m['title'] == TITLE and m['sw'] == w, (m['v'], m['title'], m['sw']))
        R.ok('%s 라이브 5탭: 오늘,타이머,편집,잔소리,가족 · 요약 바 · 체크리스트 펼침' % tag, m['tabs'] == '오늘,타이머,편집,잔소리,가족' and 34 <= m['sumH'] <= 42 and m['todoOpen'], (m['tabs'], m['sumH'], m['todoOpen']))
        R.ok('%s 라이브 스포트라이트(%s): 세로 정중앙 |오차| %.2fpx ≤ 4px' % (tag, m['cardTitle'], m['centerOff']), m['centerOff'] <= 4.0, m['centerOff'])
        R.ok('%s 라이브 스포트라이트: padding-bottom 36px · scale 1.025 · 하단 겹침 0px · 그립 정중앙 ≤1px' % tag,
             m['padBottom'] == '36px' and m['transform'] == 'matrix(1.025, 0, 0, 1.025, 0, 0)' and all(abs(v) < 0.01 for v in m['over'].values()) and m['centerDiff'] <= 1,
             (m['padBottom'], m['transform'], m['over'], m['centerDiff']))
        R.ok('%s 라이브 좌우 숨쉴 여백 ≥ 8px · 헤더 라벨 “대기화면”' % tag, m['leftGap'] >= 8 and m['rightGap'] >= 8 and m['standLbl'] == '대기화면', (m['leftGap'], m['rightGap'], m['standLbl']))
        if shot:
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(SHOTS / shot))
        R.ok('%s 라이브 콘솔/페이지 오류 0' % tag, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


CAL_JS = """() => {
  const parse = s => { const m = String(s).match(/rgba?\\(([^)]+)\\)/); const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2] }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const cells = [...document.querySelectorAll('#modalRoot .cal-cell:not(.empty)')].map(c => { const cs = getComputedStyle(c); return { cr: ratio(parse(cs.color), parse(cs.backgroundColor)), l: lum(parse(cs.backgroundColor)) }; });
  const det = document.querySelector('#modalRoot #gcalDetail'); const dcs = getComputedStyle(det);
  return { n: cells.length, min: Math.round(Math.min(...cells.map(c => c.cr)) * 100) / 100, maxLum: Math.max(...cells.map(c => c.l)), detCr: Math.round(ratio(parse(dcs.color), parse(dcs.backgroundColor)) * 100) / 100 };
}"""


def sec_cal_live(pw):
    for (scheme, stand, tag, shot) in [('light', False, '라이트', 'v134-26-live-calendar-light-390.png'), ('dark', False, '다크', 'v134-27-live-calendar-dark-390.png'), ('light', True, '대기화면검정+라이트', 'v134-28-live-calendar-standblack-390.png')]:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO, color_scheme=scheme)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 4, 24, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
            if stand:
                pg.click('#standOpenBtn'); pg.wait_for_timeout(520)
            pg.click('#calOpenBtn'); pg.wait_for_timeout(520)
            m = pg.evaluate(CAL_JS)
            rows = pg.evaluate(AUDIT_JS); fails = [r for r in rows if r['cr'] < 4.5]
            okTone = (m['maxLum'] < 0.06) if scheme == 'dark' else (m['maxLum'] > 0.5)
            R.ok('LIVE 캘린더(%s): 31칸 최소 대비 %.2f ≥ 4.5 · 상세 %.2f ≥ 4.5 · 톤 일관(최대 휘도 %.2f) · 시트 텍스트 %d개 실패 %d' % (tag, m['min'], m['detCr'], m['maxLum'], len(rows), len(fails)),
                 m['n'] == 31 and m['min'] >= 4.5 and m['detCr'] >= 4.5 and okTone and len(fails) == 0, (m, fails[:3]))
            pg.screenshot(path=str(SHOTS / shot))
            R.ok('LIVE 캘린더(%s) 콘솔 오류 0' % tag, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
            ctx.close()
        finally:
            try: br.close()
            except Exception: pass


def sec_ten(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
        m = pg.evaluate(SPOT_JS)
        R.ok('LIVE 390 10:00 첫 진입: 스포트라이트 정중앙(±4px, 오차 %.2fpx)' % m['centerOff'], m['centerOff'] <= 4.0, m['centerOff'])
        R.ok('LIVE 390 10:00 겹침 0px · 좌우 여백 ≥8px', all(abs(v) < 0.01 for v in m['over'].values()) and m['leftGap'] >= 8 and m['rightGap'] >= 8, (m['over'], m['leftGap'], m['rightGap']))
        R.ok('LIVE 390 10:00 콘솔/페이지 오류 0', len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


def sec_v1341_live(pw):
    """v13.4.1 라이브 검증: 토스트↔지금으로 겹침 0px (320·390·412·낮밤) + 2.10-ringer 웹 토글(모의 플러그인)."""
    st, body = fetch(LIVE + 'index.html')
    R.ok('LIVE index.html: v13.4.1 토스트↔지금으로 CSS(#nowJump.show ~ .toast bottom +66px) · HN 토글 CSS는 native-alarm.js',
         st == 200 and b'#nowJump.show ~ .toast{bottom:calc(var(--tabbar-h) + env(safe-area-inset-bottom) + 66px)}' in body, st)
    st, nat = fetch(LIVE + 'native-alarm.js')
    R.ok('LIVE native-alarm.js: 2.10-ringer 웹 토글(get/setRespectRingerMode · 휴대폰 무음/진동 모드 따르기 · 조용한 배너만/진동 + 배너만/정상 알림 + 목소리/무음모드에서도 울림 · 커스텀 SVG · 구버전 catch)',
         st == 200 and b'getRespectRingerMode' in nat and b'setRespectRingerMode({ enabled: next })' in nat and '휴대폰 무음/진동 모드'.encode() in nat
         and '(기본 켜짐)'.encode() in nat and '조용한 배너만'.encode() in nat and '진동 + 배너만'.encode() in nat and '정상 알림 + 목소리'.encode() in nat
         and '무음모드에서도 울림'.encode() in nat and b'hn-ringer-ico' in nat and '구버전 APK(2.10-ringer 이전)'.encode() in nat, st)

    # ── 1) 토스트 ↔ 지금으로 겹침: 실제 일시중지 흐름 ──
    for (w, h, scheme) in [(390, 844, 'light'), (320, 568, 'light'), (412, 915, 'light'), (390, 844, 'dark')]:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO, color_scheme=scheme)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(950)
            pg.click('#alarmQuickBtn'); pg.wait_for_timeout(430)
            pg.click('.ac-mode-head[data-ac-mode="pause"]'); pg.wait_for_timeout(120)
            pg.keyboard.press('Escape'); pg.wait_for_timeout(380)
            m = pg.evaluate("""() => { const t = document.querySelector('#toast'), j = document.querySelector('#nowJump'); const tr = t.getBoundingClientRect(), jr = j.getBoundingClientRect(); const ox = Math.max(0, Math.min(tr.right, jr.right) - Math.max(tr.left, jr.left)); const oy = Math.max(0, Math.min(tr.bottom, jr.bottom) - Math.max(tr.top, jr.top)); return { ts: t.classList.contains('show'), js: j.classList.contains('show'), msg: document.querySelector('#toastMsg').textContent, ov: Math.round(ox * oy * 100) / 100, gap: Math.round((jr.top - tr.bottom) * 10) / 10, sw: document.documentElement.scrollWidth, vw: innerWidth, tb: getComputedStyle(t).bottom }; }""")
            R.ok('LIVE 토스트↔지금으로 %d %s: 동시 표시 · 겹침 %.2fpx²(0) · 세로 간격 %.1fpx ≥ 10 · 토스트 bottom %s(+66px) · 넘침 0' % (w, scheme, m['ov'], m['gap'], m['tb']),
                 m['ts'] and m['js'] and m['ov'] == 0 and m['gap'] >= 10 and m['tb'] == '130px' and m['sw'] <= m['vw'] and '오늘 하루는 쉬는 날' in m['msg'], m)
            if w == 390 and scheme == 'light':
                pg.screenshot(path=str(SHOTS / 'v1341-20-live-toast-nowjump-390.png'))
            R.ok('LIVE 토스트↔지금으로 %d %s 콘솔/페이지 오류 0' % (w, scheme), len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
            ctx.close()
        finally:
            try: br.close()
            except Exception: pass

    # ── 2) 2.10-ringer 웹 토글 라이브(모의 Capacitor 플러그인) ──
    mock = LIVE_RINGER_MOCK
    for scheme in ['light', 'dark']:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO + mock, color_scheme=scheme)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(950)
            pg.wait_for_function('window.HaruNativeAlarm && window.HaruNativeAlarm.available === true', timeout=6000); pg.wait_for_timeout(650)
            pg.click('#alarmQuickBtn'); pg.wait_for_timeout(430)
            pg.click('#acNativeRow'); pg.wait_for_timeout(650)
            info = pg.evaluate("""() => { const r = document.querySelector('#hnRingerRow'); if (!r) return null; const sw = r.querySelector('.hn-switch'); const b = sw.getBoundingClientRect(); return { title: r.querySelector('.hn-row-main b').innerText.replace(/\\s+/g, ' ').trim(), now: r.querySelector('#hnRingerNow').innerText.replace(/\\s+/g, ' ').trim(), aria: sw.getAttribute('aria-checked'), role: sw.getAttribute('role'), swW: Math.round(b.width), swH: Math.round(b.height), svg: r.querySelectorAll('svg').length, emoji: /[\\u{1F300}-\\u{1FAFF}\\u{2600}-\\u{27BF}]/u.test(r.querySelector('.hn-row-main').innerText), open: !document.querySelector('#hbNativeRoot').hidden }; }""")
            R.ok('LIVE 앱 알람 설정 시트(%s): 2.10 모의 플러그인 → 무음/진동 토글 행 표시 · 제목 정확 · 벨소리·정상 알림 + 목소리 · 커스텀 SVG 1개 · OS 이모지 0 · 스위치 48×44' % scheme,
                 info is not None and info['open'] and info['title'] == '휴대폰 무음/진동 모드 따르기 (기본 켜짐)' and info['role'] == 'switch' and info['aria'] == 'true'
                 and '벨소리' in info['now'] and '정상 알림 + 목소리' in info['now'] and info['svg'] == 1 and info['emoji'] is False and info['swW'] == 48 and info['swH'] == 44, info)
            # 폰 무음 → 안내 갱신
            pg.evaluate("() => { window.__rn.ringerMode = 'silent'; window.__rn.alertMode = 'silent'; return window.HaruNativeAlarm.refreshRinger(); }"); pg.wait_for_timeout(250)
            # 토글 OFF
            pg.evaluate("() => { window.__rn.calls = []; }")
            pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)
            off = pg.evaluate("""() => { const r = document.querySelector('#hnRingerRow'); const sw = r.querySelector('.hn-switch'); return { now: r.querySelector('#hnRingerNow').innerText.replace(/\\s+/g, ' ').trim(), aria: sw.getAttribute('aria-checked'), state: r.dataset.hnRinger, calls: window.__rn.calls.slice(), toast: document.querySelector('#hnToast') && !document.querySelector('#hnToast').hidden ? document.querySelector('#hnToast').textContent : '' }; }""")
            R.ok('LIVE 토글 OFF(%s): {enabled:false} · aria false · “무음모드에서도 울림” · 토스트 “무음모드에서도 울려요”' % scheme,
                 off['aria'] == 'false' and off['state'] == 'off' and '무음모드에서도 울림' in off['now'] and off['calls'] == [{'enabled': False}] and off['toast'] == '무음모드에서도 울려요', off)
            au = pg.evaluate(AUDIT_JS); fails = [x for x in au if x['fail']]; mn = min((x['cr'] for x in au), default=0)
            R.ok('LIVE 앱 알람 설정 시트(%s·OFF) 텍스트 %d개 WCAG 대비 최저 %.2f ≥ 4.5 · 실패 %d' % (scheme, len(au), mn, len(fails)), len(fails) == 0 and mn >= 4.5, fails[:3])
            pg.click('#hnRingerSwitch'); pg.wait_for_timeout(450)
            on = pg.evaluate("""() => { const r = document.querySelector('#hnRingerRow'); const sw = r.querySelector('.hn-switch'); return { now: r.querySelector('#hnRingerNow').innerText.replace(/\\s+/g, ' ').trim(), aria: sw.getAttribute('aria-checked'), calls: window.__rn.calls.slice() }; }""")
            R.ok('LIVE 토글 다시 ON(%s): {enabled:true} · 폰 무음 상태 “조용한 배너만” 복귀' % scheme,
                 on['aria'] == 'true' and '조용한 배너만' in on['now'] and on['calls'][-1] == {'enabled': True}, on)
            if scheme == 'light':
                pg.screenshot(path=str(SHOTS / 'v1341-21-live-ringer-sheet-light-390.png'))
            R.ok('LIVE 앱 알람 설정 시트(%s) 콘솔/페이지 오류 0' % scheme, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
            ctx.close()
        finally:
            try: br.close()
            except Exception: pass

    # ── 3) 구버전 APK(메서드 없음) 라이브: 토글 행 숨김 · 오류 0 ──
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO + LIVE_OLD_MOCK, color_scheme='light')
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(950)
        pg.wait_for_function('window.HaruNativeAlarm && window.HaruNativeAlarm.available === true', timeout=6000); pg.wait_for_timeout(650)
        pg.click('#alarmQuickBtn'); pg.wait_for_timeout(430); pg.click('#acNativeRow'); pg.wait_for_timeout(650)
        oa = pg.evaluate("() => ({ open: !document.querySelector('#hbNativeRoot').hidden, row: !!document.querySelector('#hnRingerRow'), rows: document.querySelectorAll('#hnBody .hn-row').length, test: !!document.querySelector('#hnTestBtn') })")
        R.ok('LIVE 구버전 APK(2.9 이하·메서드 없음): 시트 정상 · 토글 행 없음 · 기존 권한 3행 유지 · 콘솔/페이지 오류 0',
             oa['open'] and oa['row'] is False and oa['rows'] == 3 and oa['test'] and len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, (oa, errs[:3]))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


LIVE_RINGER_MOCK = """
window.__rn = { respect: true, ringerMode: 'normal', alertMode: 'normal', calls: [] };
window.__nativeCalls = [];
window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: {
  syncScheduleAlarms: function (o) { var n = o && o.items ? o.items.length : 0; window.__nativeCalls.push(['sync', n]); return Promise.resolve({ scheduled: n, nextAt: n ? Date.now() + 3600000 : 0, nextTitle: n ? '수학 개념' : '' }); },
  getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33, respectRingerMode: window.__rn.respect, ringerMode: window.__rn.ringerMode, alertMode: window.__rn.alertMode }); },
  getRespectRingerMode: function () { return Promise.resolve({ respectRingerMode: window.__rn.respect, ringerMode: window.__rn.ringerMode, alertMode: window.__rn.alertMode }); },
  setRespectRingerMode: function (o) { window.__rn.calls.push(o); window.__rn.respect = !!(o && o.enabled); window.__rn.alertMode = window.__rn.respect ? window.__rn.ringerMode : 'alarm'; return Promise.resolve({ respectRingerMode: window.__rn.respect, ringerMode: window.__rn.ringerMode, alertMode: window.__rn.alertMode }); },
  requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
  openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
  openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
  testAlarmNow: function () { return Promise.resolve(true); },
  saveVoiceClip: function () { return Promise.resolve(true); },
  deleteVoiceClip: function () { return Promise.resolve(true); }
} } };
"""
LIVE_OLD_MOCK = """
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


if __name__ == '__main__':
    sec_static()
    with sync_playwright() as pw:
        sec_v1341_live(pw)
        sec_header_live(pw)
        sec_alarm_live(pw)
        sec_sheet_contrast_live(pw)
        sec_timer_live(pw)
        live_spot_check(pw, 'LIVE 390 04:21', 390, 844, datetime.datetime(2026, 12, 24, 4, 21, 0, tzinfo=KST), 'v134-29-live-center-390.png')
        live_spot_check(pw, 'LIVE 412x915 04:21', 412, 915, datetime.datetime(2026, 12, 24, 4, 21, 0, tzinfo=KST), 'v134-30-live-center-412x915.png')
        live_spot_check(pw, 'LIVE 320 04:21', 320, 568, datetime.datetime(2026, 12, 24, 4, 21, 0, tzinfo=KST), 'v134-31-live-center-320.png')
        sec_cal_live(pw)
        sec_ten(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-live.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t else 1)
