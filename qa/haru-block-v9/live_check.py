# -*- coding: utf-8 -*-
"""하루 블록 v9(v2.7, haru-block-v9) — 라이브 배포 검증.
· 배포 파일 12종 sha256 로컬=라이브 (native-alarm.js 포함)
· 허브 카드 존재
· 라이브 실제 화면: 고정 헤더 · 중앙 스포트라이트 · 하단 그립 · 타이머 팝업 · 세트 관리 시트 · 대기화면 ·
  v9 신규(📊 공부 통계 · 🎯 목표 자동 채우기 · 📅 디데이 · ✅ 오늘 할 일 · 일반 브라우저 앱 알람 버튼 숨김) ·
  320px 넘침 0 · SW 캐시 haru-block-v9 · 콘솔 오류 0
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v9')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"


def sha(b): return hashlib.sha256(b).hexdigest()


def fetch(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url + ('?t=%d' % int(time.time() * 1000) if '?' not in url else ''), headers={'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read()
        except Exception as e:
            last = e; time.sleep(2)
    return 0, b''


files = ['index.html', 'phrases.js', 'app.js', 'native-alarm.js', 'sw.js', 'manifest.webmanifest', 'vendor/peerjs.min.js',
         'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png', 'fonts/pretendard-var.woff', 'fonts/jua.woff']
hashes = {}
for f in files:
    st, body = fetch(LIVE + f)
    lh = sha((LOCAL / f).read_bytes()); rh = sha(body)
    hashes[f] = {'status': st, 'local': lh, 'live': rh, 'match': (st == 200 and lh == rh)}
    R.ok('L.해시 ' + f, st == 200 and lh == rh, (st, lh[:12], rh[:12]))
st, body = fetch(HUB + 'index.html')
R.ok('L.허브 index.html 에 하루 블록 카드', st == 200 and b'haru-block/' in body and b'Haru Block' in body, st)


def errs_clean(errs): return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def nz(s): return re.sub(r'\s+', '', s or '')


with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, 16, 45, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(700)
    R.ok('L.01 라이브 버전 HB.version 2.7 · 제목', pg.evaluate('HB.version') == '2.7' and pg.title() == '하루 블록 (Haru Block)', pg.evaluate('HB.version'))
    hdr = pg.evaluate("""() => { const h = document.querySelector('#appHeader').getBoundingClientRect(); const b = document.querySelector('#topTimerBtn').getBoundingClientRect(); return { top: Math.round(h.top), h: Math.round(h.height), date: document.querySelector('#dateChip').textContent.trim(), clock: document.querySelector('#nowClock').textContent.trim(), btn: document.querySelector('#topTimerBtn').textContent.replace(/\\s+/g, ' ').trim(), bw: Math.round(b.width), bh: Math.round(b.height) }; }""")
    R.ok('L.02 고정 헤더: 날짜(12월 22일 화) 작게 + 현재 시각(16:45) 크게 + 미니 타이머 버튼(35분 남음 · 대기)',
         hdr['top'] == 0 and hdr['date'] == '12월 22일 (화)' and hdr['clock'] == '16:45' and '35분 남음' in hdr['btn'] and hdr['bw'] >= 112 and hdr['bh'] >= 48, hdr)
    g = pg.evaluate("""() => { const c = document.querySelector('#schedBody .block-card.is-spotlight'); if (!c) return null; const r = c.getBoundingClientRect(); const h = document.querySelector('#appHeader').getBoundingClientRect().height; const tb = document.querySelector('#tabbar').getBoundingClientRect().height; const cards = [...document.querySelectorAll('#schedBody .block-card')]; const i = cards.indexOf(c); return { title: c.querySelector('.card-title').textContent, diff: Math.round(Math.abs((r.top + r.height / 2) - (h + (innerHeight - tb - h) / 2))), prev: i > 0 ? cards[i - 1].querySelector('.card-title').textContent : '', next: i < cards.length - 1 ? cards[i + 1].querySelector('.card-title').textContent : '', hero: !!document.querySelector('#heroCard'), grips: document.querySelectorAll('#schedBody .drag-handle').length, y: Math.round(scrollY) }; }""")
    R.ok('L.03 별도 히어로 없음 · 사고력 카드 스포트라이트 중앙(±15%) · 위=간식 & 휴식 · 아래=음악 · 하단 그립 21개',
         g and g['title'] == '사고력·도형·복습 챌린지' and not g['hero'] and g['diff'] <= 844 * 0.15 and g['prev'] == '간식 & 휴식' and g['next'] == '음악 — 악기·리듬·작곡 연습' and g['grips'] == 21 and g['y'] > 0, g)
    pg.screenshot(path=str(SHOTS / 'live-v9-01-schedule.png'))

    # v9: 일정 상단 툴바 · 디데이 추가 · 할 일 카드 · 일반 브라우저 앱 알람 버튼 숨김
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(250)
    v9 = pg.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right), h: Math.round(b.height) }; }; const nb = document.querySelector('#hbNativeAlarmBtn'); return { stats: !!document.querySelector('#statsBtn'), goals: !!document.querySelector('#goalsBtn'), dday: document.querySelector('#ddayAddBtn') ? document.querySelector('#ddayAddBtn').textContent.replace(/\\s+/g, ' ').trim() : '', todo: document.querySelector('#todoCard') ? document.querySelector('#todoToggle').textContent.replace(/\\s+/g, ' ').trim() : '', sb: r('#statsBtn'), gb: r('#goalsBtn'), sw: document.documentElement.scrollWidth, native: nb ? nb.hidden : null, natObj: typeof window.HaruNativeAlarm, hnStyle: !!document.querySelector('#hnStyle'), script: !!document.querySelector('script[src="native-alarm.js"]') }; }""")
    R.ok('L.04 v9 일정 상단: 📊 공부 통계 · 🎯 목표·채우기 버튼 · 📅 디데이 추가 · ✅ 오늘 잊지 않을 일 카드 · 가로 넘침 0',
         v9['stats'] and v9['goals'] and '디데이 추가' in v9['dday'] and '오늘 잊지 않을 일' in v9['todo'] and v9['sb']['r'] <= 390 and v9['gb']['r'] <= 390 and v9['sb']['h'] >= 44 and v9['sw'] == 390, v9)
    R.ok('L.05 일반 브라우저: native-alarm.js 로드돼도 📱 앱 알람 버튼 hidden · 스타일/객체 미노출 · 콘솔 오류 0',
         v9['script'] and v9['native'] is True and v9['natObj'] == 'undefined' and v9['hnStyle'] is False and len(errs_clean(errs)) == 0, (v9['native'], v9['natObj'], v9['hnStyle'], errs_clean(errs)[:2]))

    # 📊 통계
    pg.click('#statsBtn'); pg.wait_for_timeout(500)
    stt = pg.evaluate("""() => ({ open: !!document.querySelector('#modalRoot .stats-sheet'), tabs: [...document.querySelectorAll('#statsTabs [data-period]')].map(e => e.textContent.trim()), total: document.querySelector('#statsTotal').textContent.trim(), fb: document.querySelector('#statsFeedback').textContent.replace(/\\s+/g, ' ').trim() })""")
    pg.click('#statsTabs [data-period="week"]'); pg.wait_for_timeout(320)
    wk = pg.evaluate("document.querySelectorAll('#statsChart .sc-col').length")
    pg.click('#statsTabs [data-period="month"]'); pg.wait_for_timeout(320)
    mo = pg.evaluate("document.querySelectorAll('.grass-grid .grass-cell:not(.empty)').length")
    pg.screenshot(path=str(SHOTS / 'live-v9-02-stats.png'))
    pg.evaluate('history.back()'); pg.wait_for_timeout(420)
    R.ok('L.06 📊 공부 시간 통계: 탭 오늘·1주일·한 달·1년 · 빈 상태 문구 · 주 7칸 막대 · 월 달력 잔디 31칸 · 뒤로가기 닫힘',
         stt['open'] and stt['tabs'] == ['오늘', '1주일', '한 달', '1년'] and stt['total'] == '0분' and '오늘 첫 블록 완료하면 바로 채워져요!' in stt['fb'] and wk == 7 and mo == 31 and pg.query_selector('#modalRoot .sheet') is None, (stt, wk, mo))

    # 🎯 목표 자동 채우기
    pg.click('#goalsBtn'); pg.wait_for_timeout(500)
    pg.fill('#goalTitle', '초3 수학 문제집'); pg.fill('#goalAmount', '120'); pg.wait_for_timeout(200)
    gl = pg.evaluate("""() => ({ open: !!document.querySelector('#modalRoot .goals-sheet'), calc: document.querySelector('#goalCalc').textContent.trim(), previewEmpty: !!document.querySelector('#goalPreviewEmpty'), disabled: document.querySelector('#goalApply').disabled })""")
    pg.screenshot(path=str(SHOTS / 'live-v9-03-goals.png'))
    pg.evaluate('history.back()'); pg.wait_for_timeout(400)
    R.ok('L.07 🎯 목표·자동 채우기: 시트 열림 · 120페이지 ÷ 20일 = 하루 6페이지 (약 40분) · 목표 없으면 미리보기 안내',
         gl['open'] and gl['calc'] == '120페이지 ÷ 20일 = 하루 6페이지 (약 40분)' and gl['previewEmpty'] and gl['disabled'], gl)

    # 📅 디데이 추가 → 칩 표시
    pg.click('#ddayAddBtn'); pg.wait_for_timeout(450)
    pg.fill('#ddayEmoji', '🎄'); pg.fill('#ddayTitle', '크리스마스'); pg.fill('#ddayDate', '2026-12-25'); pg.click('#ddaySave'); pg.wait_for_timeout(420)
    dd = pg.evaluate("""() => ({ n: HB.getDdays().length, chips: [...document.querySelectorAll('#ddayChips .dday-chip:not(.add)')].map(e => e.textContent.replace(/\\s+/g, '').trim()) })""")
    pg.evaluate('history.back()'); pg.wait_for_timeout(380)
    R.ok('L.08 📅 디데이: 추가(🎄 크리스마스 2026-12-25) → 칩 “🎄크리스마스D-3” · hb:ddays:v1 저장',
         dd['n'] == 1 and '🎄크리스마스D-3' in dd['chips'], dd)

    # ✅ 오늘 잊지 않을 일
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(200)
    pg.click('#todoToggle'); pg.wait_for_timeout(320)
    pg.fill('#todoInput', '두부 사오기'); pg.click('#todoAddBtn'); pg.wait_for_timeout(380)
    td = pg.evaluate("""() => ({ items: [...document.querySelectorAll('#todoList .todo-item .todo-text')].map(e => e.textContent), count: document.querySelector('#todoCount').textContent.trim(), stored: JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-22') || '[]').length })""")
    pg.screenshot(path=str(SHOTS / 'live-v9-04-dday-todos.png'))
    R.ok('L.09 ✅ 오늘 잊지 않을 일: 한 줄 추가(두부 사오기) → 목록 1개 · (1) · 날짜별 저장',
         td['items'] == ['두부 사오기'] and td['count'] == '(1)' and td['stored'] == 1, td)

    # 세트 관리(기존 3탭 유지) + 🏷️ 과목·종류 관리
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(200)
    pg.click('#setManageBtn'); pg.wait_for_timeout(420)
    st2 = pg.evaluate("() => ({ tabs: document.querySelectorAll('#modalRoot .set-tabs button').length, cards: document.querySelectorAll('#modalRoot .set-card').length, catsBtn: !!document.querySelector('#openCatsFromSets') })")
    pg.click('#openCatsFromSets'); pg.wait_for_timeout(420)
    cats = pg.evaluate("() => ({ open: !!document.querySelector('#modalRoot .cats-sheet'), n: document.querySelectorAll('#catList .cat-card').length, names: [...document.querySelectorAll('#catList .cat-name b')].map(e => e.textContent) })")
    pg.screenshot(path=str(SHOTS / 'live-v9-05-cats.png'))
    pg.evaluate('history.back()'); pg.wait_for_timeout(350)
    pg.evaluate('history.back()'); pg.wait_for_timeout(350)
    R.ok('L.10 ⚙️ 세트 관리(탭 3 · 세트 4 유지) → 🏷️ 과목·종류 관리: 기본 10과목(수학…생활)',
         st2['tabs'] == 3 and st2['cards'] == 4 and st2['catsBtn'] and cats['open'] and cats['n'] == 10 and cats['names'] == ['수학', '국어', '영어', '한문', '다개국어', '음악', '운동', '독서', '놀이', '생활'], (st2, cats))

    # 타이머 팝업 (v8 기능 유지)
    pg.click('#topTimerBtn'); pg.wait_for_timeout(450)
    pop = pg.evaluate("() => { const s = document.querySelector('#modalRoot .sheet.timer-pop'); return s ? { time: s.querySelector('#timerTime').textContent.trim(), title: s.querySelector('.timer-title').textContent.trim() } : null; }")
    R.ok('L.11 타이머 버튼 → 큰 타이머 팝업(1:20:00 · 사고력·도형·복습 챌린지) 유지', pop is not None and pop['time'] == '1:20:00' and pop['title'] == '사고력·도형·복습 챌린지', pop)
    pg.evaluate('history.back()'); pg.wait_for_timeout(420)

    sw = pg.evaluate("async () => { const r = await navigator.serviceWorker.ready; const ks = await caches.keys(); const c = await caches.open('haru-block-v9'); const hit = await c.match(location.origin + '/happystudy/haru-block/app.js'); const na = await c.match(location.origin + '/happystudy/haru-block/native-alarm.js'); return { keys: ks, hasV9: ks.indexOf('haru-block-v9') >= 0, old: ks.filter(k => k.indexOf('haru-block') === 0 && k !== 'haru-block-v9'), cached: !!hit, nativeCached: !!na }; }")
    R.ok('L.12 SW 캐시 haru-block-v9 등록 · 옛 haru-block 캐시 없음 · app.js·native-alarm.js 캐시됨', sw['hasV9'] and len(sw['old']) == 0 and sw['cached'] and sw['nativeCached'], sw)
    R.ok('L.13 라이브 일정 화면 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
    ctx.close()

    # 대기화면 (별도 컨텍스트 · 2026-12-23 17:26:24)
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 23, 17, 26, 24, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(500)
    pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(500)
    sd = pg.evaluate("""() => ({ badge: document.querySelector('#standSetBadge').textContent.trim(), clock: document.querySelector('#standClock').textContent.replace(/\\s+/g, ''), ampm: document.querySelector('#standAmpm').textContent.trim(), tt: document.querySelector('#standTimerBtn').textContent.replace(/\\s+/g, ' ').trim(), prev: document.querySelector('#standPrev').textContent.trim(), next: document.querySelector('#standNext').textContent.trim(), sw: document.documentElement.scrollWidth })""")
    R.ok('L.14 대기화면: 현재 세트 배지 하나 · 시계 17:26 + 원형 타이머(29분 남음) · 이전/다음 줄 유지',
         sd['badge'] == '🏠 홈스쿨링' and sd['clock'].startswith('17:26:') and sd['ampm'] == '오후 5시 26분' and '29분' in sd['tt'] and '남음' in sd['tt'] and '이전 · 16:00–17:20' in sd['prev'] and '다음 · 17:55' in sd['next'] and sd['sw'] == 390, sd)
    pg.screenshot(path=str(SHOTS / 'live-v9-06-stand.png'))
    pg.click('#standTimeFmtBtn'); pg.wait_for_timeout(300)
    R.ok('L.15 시간 표시 토글 → 오전·오후 12시간 + 헤더 동기화 · 대기화면 콘솔 오류 0', '오후' in pg.inner_text('#nowClock') and pg.evaluate('HB.UI.timeFmt') == '12' and len(errs_clean(errs)) == 0, (pg.inner_text('#nowClock'), errs_clean(errs)[:2]))
    ctx.close()

    # 320 라이브
    ctx, pg, errs = new_page(br, width=320, height=568, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, 16, 45, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(600)
    spot_ok = pg.evaluate("() => { const c = document.querySelector('.block-card.is-spotlight').getBoundingClientRect(); const h = document.querySelector('#appHeader').getBoundingClientRect().height; const tb = document.querySelector('#tabbar').getBoundingClientRect().height; return Math.abs((c.top + c.height / 2) - (h + (innerHeight - tb - h) / 2)) <= innerHeight * 0.15; }")
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(200)
    t320 = pg.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return Math.round(b.right); }; return { sw: document.documentElement.scrollWidth, sbtn: r('#statsBtn'), gbtn: r('#goalsBtn'), todo: r('#todoCard'), dday: r('#ddayRow') }; }""")
    t320['spot'] = spot_ok
    R.ok('L.16 320×568 라이브: 가로 넘침 0 · v9 툴바·할 일·디데이 화면 안 · 스포트라이트 중앙 · 콘솔 오류 0',
         t320['sw'] == 320 and t320['sbtn'] <= 320 and t320['gbtn'] <= 320 and t320['todo'] <= 320 and t320['dday'] <= 320 and t320['spot'] and len(errs_clean(errs)) == 0, t320)
    pg.screenshot(path=str(SHOTS / 'live-v9-07-320.png'))
    ctx.close()
    try: br.close()
    except Exception: pass

print()
p, t = R.summary()
with open(HERE / 'results-live.json', 'w', encoding='utf-8') as f:
    json.dump({'pass': p, 'total': t, 'results': R.results, 'hashes': hashes, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
