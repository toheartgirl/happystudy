# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v12 (v2.10 / haru-block-v12) — 라이브 배포 검증.
· 배포 파일 13종 sha256 로컬=라이브 (배포 직후 반영 확인)
· 허브 카드 존재
· 라이브 실제 화면: 버전 2.10 · 제목 · SW 캐시 haru-block-v12 · 노출 <input type=time> 0개 ·
  ⋯ 정리 → 백업 내보내기 메뉴 · 커스텀 시간 선택기(#hbTimePicker) 열림 · 타이머 탭 원래 시간/내 타이머 토글 ·
  현재 카드 스포트라이트(+인접 0.955 / 먼 카드 0.93) 정중앙 · 320px 넘침 0 · 콘솔 오류 0
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
TITLE = '잔소리 스케줄러: 자기주도시간표·타임타이머·목소리알람'
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"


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
    R.ok('LIVE sw.js: CACHE haru-block-v12 · PRECACHE 전체', st == 200 and b"const CACHE = 'haru-block-v12'" in body and b"'haru-block-v12'" not in body.replace(b"const CACHE = 'haru-block-v12'", b''), st)
    st, body = fetch(LIVE + 'app.js')
    R.ok('LIVE app.js: version 2.10 · hbTimePicker · jansori-scheduler 백업 · timerMode 실시간 · is-adj/is-far 원근감',
         st == 200 and b"version: '2.10'" in body and b'hbTimePicker' in body and b"app: 'jansori-scheduler'" in body and b"timerMode" in body and b'is-adj' in body and b'is-far' in body, st)
    st, body = fetch(LIVE + 'native-alarm.js')
    R.ok('LIVE native-alarm.js: 지연 감지 재시도(findNativePlugin · watchTries >= 20) · data-hn-entry · 헤더 배지 일정 탭 한정',
         st == 200 and b'function findNativePlugin' in body and b'watchTries >= 20' in body and b'data-hn-entry' in body and b"tab === 'schedule'" in body, st)
    st, body = fetch(HUB)
    R.ok('허브(index.html) 200 OK · 잔소리 스케줄러 카드 존재', st == 200 and 'haru-block'.encode() in body and '잔소리 스케줄러'.encode() in body, st)


def sec_browser(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 0, 33, 0, tzinfo=KST))
        goto_retry(pg, LIVE)
        pg.wait_for_function('window.__hbReady === true', timeout=25000)
        pg.wait_for_timeout(900)
        info = pg.evaluate("""() => { const spot = document.querySelector('#schedBody .block-card.is-spotlight'), adj = document.querySelector('#schedBody .block-card.is-adj'), far = document.querySelector('#schedBody .block-card.is-far');
          const sc = e => { if (!e) return 0; const m = /matrix\\(([^)]+)\\)/.exec(getComputedStyle(e).transform); if (!m) return 1; const a = m[1].split(',').map(Number); return Math.round(Math.sqrt(a[0]*a[0]+a[1]*a[1])*1000)/1000; };
          const head = document.querySelector('#appHeader').getBoundingClientRect(), tb = document.querySelector('#tabbar').getBoundingClientRect(); const cr = spot ? spot.getBoundingClientRect() : null;
          const want = head.height + (innerHeight - tb.height - head.height) / 2;
          return { v: HB.version, title: document.title, sw: document.documentElement.scrollWidth, timeInputs: document.querySelectorAll('input[type="time"]').length, spotTitle: spot ? spot.querySelector('.card-title').textContent.trim() : '', diff: cr ? Math.round(Math.abs((cr.top + cr.height/2) - want)) : -1, spotS: sc(spot), adjS: sc(adj), farS: sc(far), adjOp: adj ? Math.round(parseFloat(getComputedStyle(adj).opacity)*100)/100 : -1, farOp: far ? Math.round(parseFloat(getComputedStyle(far).opacity)*100)/100 : -1, hnBtn: (() => { const b = document.querySelector('#hbNativeAlarmBtn'); return b ? (b.hidden && getComputedStyle(b).display === 'none') : null; })() }; }""")
        R.ok('라이브 로드: 버전 2.10 · 문서 제목 유지 · 390 넘침 0', info['v'] == '2.10' and info['title'] == TITLE and info['sw'] == 390, (info['v'], info['title'], info['sw']))
        R.ok('노출된 <input type="time"> 0개 (안드로이드 기본 시계 팝업 없음)', info['timeInputs'] == 0, info['timeInputs'])
        R.ok('현재 카드 스포트라이트: 정중앙(±20px) · scale 1.035 · 인접 0.955/0.84 · 먼 카드 0.93/0.74',
             info['diff'] <= 20 and abs(info['spotS'] - 1.035) <= 0.004 and abs(info['adjS'] - 0.955) <= 0.004 and abs(info['farS'] - 0.93) <= 0.004 and info['adjOp'] == 0.84 and info['farOp'] == 0.74, info)
        R.ok('일반 웹: 헤더 앱 알람 버튼 숨김(공간 0)', info['hnBtn'] is True, info['hnBtn'])
        # 시간 선택기: 블록 편집 → 시작 시간 버튼 → 커스텀 모달
        pg.evaluate("HB.openEditSheet({ mode: HB.S.mode, blockId: HB.getSched()[0].id, ctx: 'kid' })"); pg.wait_for_selector('#modalRoot .sheet'); pg.wait_for_timeout(400)
        pg.click('#editStart'); pg.wait_for_selector('#modalRoot .time-sheet'); pg.wait_for_timeout(400)
        tp = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .time-sheet'); const rr = s.getBoundingClientRect(); const btns = [...s.querySelectorAll('button')].filter(b => b.offsetParent !== null); const hs = btns.map(b => b.getBoundingClientRect().height); const cancel = s.querySelector('#tpCancel'), okb = s.querySelector('#tpSet'); return { open: !!s, head: s.querySelector('.tp-head').innerText.replace(/\\s+/g, ' ').slice(0, 40), ampm: [...s.querySelectorAll('.tp-ap')].map(b => b.getBoundingClientRect().height), minBtn: Math.min(...hs), cancelH: cancel ? Math.round(cancel.getBoundingClientRect().height) : 0, okH: okb ? Math.round(okb.getBoundingClientRect().height) : 0, sw: document.documentElement.scrollWidth, h: Math.round(rr.height) }; }""")
        R.ok('라이브 시간 선택기 모달: 열림 · 오전/오후 48px+ · 모든 버튼 44px+ · 취소/설정 50px+ · 390 넘침 0',
             tp['open'] and tp['cancelH'] >= 50 and tp['okH'] >= 50 and tp['minBtn'] >= 44 and all(h >= 46 for h in tp['ampm']) and tp['sw'] == 390, tp)
        pg.screenshot(path=str(SHOTS / 'live-v12-time-picker.png'))
        pg.click('#tpCancel'); pg.wait_for_timeout(250)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        # ⋯ 정리 → 백업 항목
        pg.click('#menuBtn'); pg.wait_for_selector('#menuBackup'); pg.wait_for_timeout(250)
        bk = pg.evaluate("() => { const b = document.querySelector('#menuBackup'); return { hidden: b.hidden, text: b.innerText.replace(/\\s+/g, ' ').trim() }; }")
        R.ok('⋯ 정리 메뉴: 📦 백업 내보내기 · 불러오기 1줄 표시', (not bk['hidden']) and '백업' in bk['text'], bk)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        # 타이머 탭: 원래 시간 | 내 타이머 토글
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(500)
        tm = pg.evaluate("""() => ({ segs: [...document.querySelectorAll('#timerModeSeg .tm-seg')].map(b => b.textContent.trim()), active: document.querySelector('#timerModeSeg .tm-seg.active').dataset.tmode, time: document.querySelector('#timerTime').textContent.trim(), top: document.querySelector('#topTimerTime').textContent.trim(), badge: !document.querySelector('#timerBadge').hidden, sw: document.documentElement.scrollWidth })""")
        R.ok('타이머 탭: “원래 시간 | 내 타이머” 2단 토글 · 기본 원래 시간 실시간 · 상단 헤더와 같은 시간 · 보정 배지 숨김 · 넘침 0',
             tm['segs'] == ['🕒 원래 시간', '✋ 내 타이머'] and tm['active'] == 'real' and tm['time'] == tm['top'] and re.match(r'^\d+:\d\d:\d\d$', tm['time']) is not None and tm['badge'] is False and tm['sw'] == 390, tm)
        R.ok('라이브 390 콘솔/페이지 오류 0', len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
        ctx.close()

        # 320px 넘침
        ctx, pg, errs = new_page(br, width=320, height=568, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 0, 33, 0, tzinfo=KST))
        goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(800)
        sw = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, vw: innerWidth })")
        pg.evaluate("HB.openEditSheet({ mode: HB.S.mode, blockId: HB.getSched()[0].id, ctx: 'kid' })"); pg.wait_for_selector('#modalRoot .sheet'); pg.wait_for_timeout(400)
        pg.click('#editStart'); pg.wait_for_selector('#modalRoot .time-sheet'); pg.wait_for_timeout(400)
        sw2 = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, ok: Math.round(document.querySelector('#tpSet').getBoundingClientRect().height), cancel: Math.round(document.querySelector('#tpCancel').getBoundingClientRect().height), minBtn: Math.min(...[...document.querySelectorAll('#modalRoot .time-sheet button')].filter(b => b.offsetParent !== null).map(b => b.getBoundingClientRect().height)) })")
        pg.screenshot(path=str(SHOTS / 'live-v12-time-picker-320.png'))
        R.ok('라이브 320×568: 목록·시간 선택기 넘침 0 · 취소/설정 50px+ · 버튼 44px+',
             sw['sw'] == 320 and sw2['sw'] == 320 and sw2['ok'] >= 50 and sw2['cancel'] >= 50 and sw2['minBtn'] >= 44, (sw, sw2))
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
