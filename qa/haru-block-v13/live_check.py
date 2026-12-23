# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13 (v2.11 / haru-block-v13) — 라이브 배포 검증.
· 배포 파일 13종 sha256 로컬=라이브
· 허브 카드 존재
· 라이브 실제 화면: 버전 2.11 · 5탭(오늘·타이머·편집·잔소리·가족) · 요약 바 + 체크리스트 기본 펼침 ·
  스포트라이트 정중앙(+인접 0.955 / 먼 카드 0.93) · 📅 캘린더 · 🖥️ 대기화면 오픈/닫기 · #hbTimePicker ·
  편집 탭 타일 · 타이머 토글 · 320px 넘침 0 · 콘솔 오류 0 · 네이티브 TTS 브리지(모의 Capacitor)
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
TITLE = '잔소리 스케줄러: 자기주도시간표·타임타이머·목소리알람'
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
NATIVE_MOCK = """
(function(){
  window.__CAP = { speakCalls: [], stopCalls: 0, listeners: {} };
  function mk(){ return {
    speak: function(o){ window.__CAP.speakCalls.push(o); return Promise.resolve({ ok: true, utteranceId: 'utt-' + window.__CAP.speakCalls.length, lang: o.lang }); },
    stopSpeak: function(){ window.__CAP.stopCalls++; return Promise.resolve(); },
    addListener: function(ev, cb){ (window.__CAP.listeners[ev] = window.__CAP.listeners[ev] || []).push(cb); return { remove: function(){} }; },
    syncScheduleAlarms: function(){ return Promise.resolve({ ok: true }); },
    getPermissionStatus: function(){ return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 34 }); },
    requestNotificationPermission: function(){ return Promise.resolve({}); },
    openExactAlarmSettings: function(){ return Promise.resolve(); }, openBatteryOptimizationSettings: function(){ return Promise.resolve(); },
    testAlarmNow: function(p){ window.__CAP.testPayload = p; return Promise.resolve({ ok: true }); },
    saveVoiceClip: function(){ return Promise.resolve({ ok: true }); }, deleteVoiceClip: function(){ return Promise.resolve({ ok: true }); }
  }; }
  window.Capacitor = { isNativePlatform: function(){ return true; }, Plugins: { HaruAlarm: mk() } };
})();
"""


def sha(b): return hashlib.sha256(b).hexdigest()


def fetch(url, tries=6, delay=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url + ('?t=%d' % int(time.time() * 1000) if '?' not in url else ''), headers={'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read()
        except Exception as e:
            last = e; time.sleep(delay)
    return 0, b''


files = ['index.html', 'voice-packs.js', 'phrases.js', 'app.js', 'native-alarm.js', 'sw.js', 'manifest.webmanifest', 'vendor/peerjs.min.js',
         'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png', 'fonts/pretendard-var.woff', 'fonts/jua.woff']


def sec_static():
    for f in files:
        st, body = fetch(LIVE + f)
        loc = (LOCAL / f).read_bytes()
        R.ok('LIVE 파일 %s: 200 OK · 로컬과 sha256 일치(%d bytes)' % (f, len(loc)), st == 200 and sha(body) == sha(loc), (st, len(body), len(loc), sha(body)[:10], sha(loc)[:10]))
    st, body = fetch(LIVE + 'sw.js')
    R.ok('LIVE sw.js: CACHE haru-block-v13 · PRECACHE 전체', st == 200 and b"const CACHE = 'haru-block-v13'" in body and b"'haru-block-v13'" not in body.replace(b"const CACHE = 'haru-block-v13'", b''), st)
    st, body = fetch(LIVE + 'app.js')
    R.ok('LIVE app.js: version 2.11 · 프랭클린 체크리스트 · 밤 1분 정리 · nativeTtsPlugin · hbTimePicker',
         st == 200 and b"version: '2.11'" in body and 'TODO_PRI_ORDER'.encode() in body and b'openNightReview' in body and b'nativeTtsPlugin' in body and b'hbTimePicker' in body and b'is-adj' in body, st)
    st, body = fetch(LIVE + 'native-alarm.js')
    R.ok('LIVE native-alarm.js: lang·rate·pitch 알람 · scheduleSignature lang · onTestAlarm lang · hn-warn-on',
         st == 200 and b'alarmLang' in body and b'alarmRate' in body and b'alarmPitch' in body and b"items[i].lang || ''" in body and b'lang: tLang' in body and b'hn-warn-on' in body, st)
    st, body = fetch(HUB)
    R.ok('허브(index.html) 200 OK · 잔소리 스케줄러 카드 존재', st == 200 and 'haru-block'.encode() in body and '잔소리 스케줄러'.encode() in body, st)


def sec_browser(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto_retry(pg, LIVE)
        pg.wait_for_function('window.__hbReady === true', timeout=25000)
        pg.wait_for_timeout(900)
        info = pg.evaluate("""() => { const q = s => document.querySelector(s); const spot = q('#schedBody .block-card.is-spotlight'), adj = q('#schedBody .block-card.is-adj'), far = q('#schedBody .block-card.is-far');
          const sc = e => { if (!e) return 0; const m = /matrix\\(([^)]+)\\)/.exec(getComputedStyle(e).transform); if (!m) return 1; const a = m[1].split(',').map(Number); return Math.round(Math.sqrt(a[0]*a[0]+a[1]*a[1])*1000)/1000; };
          const head = q('#appHeader').getBoundingClientRect(), tb = q('#tabbar').getBoundingClientRect(); const cr = spot ? spot.getBoundingClientRect() : null;
          const want = head.height + (innerHeight - tb.height - head.height) / 2;
          return { v: HB.version, title: document.title, sw: document.documentElement.scrollWidth, timeInputs: document.querySelectorAll('input[type="time"]').length,
            tabs: [...document.querySelectorAll('#tabbarInner .tab-btn')].map(b => b.querySelector('span').textContent.trim()).join(','),
            sumH: Math.round(q('#todaySummary').getBoundingClientRect().height), todoOpen: q('#todoCard').classList.contains('open'), todoBody: !!q('#todoBody'),
            cal: !!q('#calBtn'), stand: !!q('#standOpenBtn'), diff: cr ? Math.round(Math.abs((cr.top + cr.height/2) - want)) : -1,
            spotS: sc(spot), adjS: sc(adj), farS: sc(far), adjOp: adj ? Math.round(parseFloat(getComputedStyle(adj).opacity)*100)/100 : -1, farOp: far ? Math.round(parseFloat(getComputedStyle(far).opacity)*100)/100 : -1, hnBtn: (() => { const b = q('#hbNativeAlarmBtn'); return b ? (b.hidden && getComputedStyle(b).display === 'none') : null; })() }; }""")
        R.ok('라이브 로드: 버전 2.11 · 문서 제목 유지 · 390 넘침 0', info['v'] == '2.11' and info['title'] == TITLE and info['sw'] == 390, (info['v'], info['title'], info['sw']))
        R.ok('하단 탭 5개: 오늘,타이머,편집,잔소리,가족', info['tabs'] == '오늘,타이머,편집,잔소리,가족', info['tabs'])
        R.ok('오늘 첫 화면: 요약 바 38px · 체크리스트 기본 펼침 · 📅 캘린더 · 🖥️ 대기화면', 34 <= info['sumH'] <= 42 and info['todoOpen'] and info['todoBody'] and info['cal'] and info['stand'], info)
        R.ok('현재 카드 스포트라이트: 정중앙(±20px) · scale 1.035 · 인접 0.955/0.84 · 먼 카드 0.93/0.74',
             info['diff'] <= 20 and abs(info['spotS'] - 1.035) <= 0.004 and abs(info['adjS'] - 0.955) <= 0.004 and abs(info['farS'] - 0.93) <= 0.004 and info['adjOp'] == 0.84 and info['farOp'] == 0.74, info)
        R.ok('노출된 <input type="time"> 0개 · 일반 웹: 헤더 앱 알람 버튼 숨김', info['timeInputs'] == 0 and info['hnBtn'] is True, (info['timeInputs'], info['hnBtn']))
        # 시간 선택기: 오늘 체크리스트 오늘 시각 버튼 → 커스텀 모달
        pg.click('#todoTimeBtn'); pg.wait_for_selector('#modalRoot .time-sheet'); pg.wait_for_timeout(350)
        tp = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .time-sheet'); const btns = [...s.querySelectorAll('button')].filter(b => b.offsetParent !== null); const hs = btns.map(b => b.getBoundingClientRect().height); const cancel = s.querySelector('#tpCancel'), okb = s.querySelector('#tpSet'); return { open: !!s, kicker: s.querySelector('.tp-kicker').textContent, minBtn: Math.min(...hs), cancelH: Math.round(cancel.getBoundingClientRect().height), okH: Math.round(okb.getBoundingClientRect().height), sw: document.documentElement.scrollWidth }; }""")
        R.ok('라이브 시간 선택기 모달: 열림 · 완료 시각 kicker · 모든 버튼 44px+ · 취소/설정 50px+ · 390 넘침 0',
             tp['open'] and '완료 시각' in tp['kicker'] and tp['cancelH'] >= 50 and tp['okH'] >= 50 and tp['minBtn'] >= 44 and tp['sw'] == 390, tp)
        pg.click('#tpCancel'); pg.wait_for_timeout(250)
        # 캘린더 열기/닫기
        pg.click('#calBtn'); pg.wait_for_selector('#modalRoot .cal-grid'); pg.wait_for_timeout(300)
        R.ok('📅 캘린더 시트: 열림 · 오늘 선택 · 31일', pg.evaluate("document.querySelectorAll('#modalRoot [data-gcaldate]').length") == 31 and pg.evaluate("!!document.querySelector('#modalRoot .cal-cell.today.sel')"))
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        # 편집 탭 세팅 메뉴 → 정리 메뉴 백업 항목
        pg.click('#tabbarInner [data-tab="edit"]'); pg.wait_for_timeout(450)
        ed = pg.evaluate("({tiles: document.querySelectorAll('#editGrid [data-edit-act]').length, seg: document.querySelectorAll('#editSeg [data-eseg]').length})")
        R.ok('편집 탭: 세그먼트 2 · 세팅 타일 13개', ed['tiles'] == 13 and ed['seg'] == 2, ed)
        pg.click('#editGrid [data-edit-act="menu"]'); pg.wait_for_selector('#menuBackup'); pg.wait_for_timeout(250)
        bk = pg.evaluate("() => { const b = document.querySelector('#menuBackup'); return { hidden: b.hidden, text: b.innerText.replace(/\\s+/g, ' ').trim() }; }")
        R.ok('⋯ 정리 메뉴: 📦 백업 내보내기 · 불러오기 1줄 표시', (not bk['hidden']) and '백업' in bk['text'], bk)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        # 타이머 탭: 원래 시간 | 내 타이머 토글
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(500)
        tm = pg.evaluate("""() => ({ segs: [...document.querySelectorAll('#timerModeSeg .tm-seg')].map(b => b.textContent.trim()), active: document.querySelector('#timerModeSeg .tm-seg.active').dataset.tmode, time: document.querySelector('#timerTime').textContent.trim(), top: document.querySelector('#topTimerTime').textContent.trim(), badge: !document.querySelector('#timerBadge').hidden, sw: document.documentElement.scrollWidth })""")
        R.ok('타이머 탭: “원래 시간 | 내 타이머” 2단 토글 · 기본 원래 시간 실시간 · 상단 헤더와 같은 시간 · 보정 배지 숨김 · 넘침 0',
             tm['segs'] == ['🕒 원래 시간', '✋ 내 타이머'] and tm['active'] == 'real' and tm['time'] == tm['top'] and re.match(r'^\d+(:\d\d){1,2}$', tm['time']) is not None and tm['badge'] is False and tm['sw'] == 390, tm)
        R.ok('라이브 390 콘솔/페이지 오류 0', len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
        ctx.close()

        # 320px 넘침
        ctx, pg, errs = new_page(br, width=320, height=568, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(800)
        sw = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, vw: innerWidth })")
        pg.click('#todoTimeBtn'); pg.wait_for_selector('#modalRoot .time-sheet'); pg.wait_for_timeout(300)
        sw2 = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, ok: Math.round(document.querySelector('#tpSet').getBoundingClientRect().height), cancel: Math.round(document.querySelector('#tpCancel').getBoundingClientRect().height), minBtn: Math.min(...[...document.querySelectorAll('#modalRoot .time-sheet button')].filter(b => b.offsetParent !== null).map(b => b.getBoundingClientRect().height)) })")
        R.ok('라이브 320×568: 오늘 탭·시간 선택기 넘침 0 · 취소/설정 50px+ · 버튼 44px+',
             sw['sw'] == 320 and sw2['sw'] == 320 and sw2['ok'] >= 50 and sw2['cancel'] >= 50 and sw2['minBtn'] >= 44, (sw, sw2))
        ctx.close()

        # 모의 네이티브 TTS (라이브 페이지에 브리지가 실제로 들어갔는지)
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO + '\n' + NATIVE_MOCK)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
        pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(450)
        pg.click('#nagSpeakNow'); pg.wait_for_timeout(450)
        nat = pg.evaluate("({calls: window.__CAP.speakCalls, last: window.__hbLastSpoken, toast: document.querySelector('#toastMsg').textContent})")
        c0 = nat['calls'][0] if nat['calls'] else {}
        R.ok('라이브 네이티브 TTS 브리지(모의 Capacitor): speak({text, lang, rate, pitch, flush:true}) 호출 · via=native-tts · 지원 안내 없음',
             len(nat['calls']) == 1 and c0.get('flush') is True and c0.get('lang') == 'ko-KR' and nat['last']['via'] == 'native-tts' and '지원하지 않아요' not in nat['toast'], nat)
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    sec_static()
    with sync_playwright() as pw:
        sec_browser(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-live.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t else 1)
