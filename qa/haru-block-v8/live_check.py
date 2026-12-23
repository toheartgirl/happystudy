# -*- coding: utf-8 -*-
"""하루 블록 v8(v2.6, haru-block-v8) — 라이브 배포 검증.
· 배포 파일 11종 sha256 로컬=라이브
· 허브 카드 존재
· 라이브 실제 화면: 고정 헤더(날짜·시각·미니 타이머) · 중앙 스포트라이트 · 하단 그립 · 타이머 팝업 ·
  세트 관리 시트 · 대기화면(세트 배지·원형 타이머·이전/다음·12/24시 토글) · 320px 넘침 0 ·
  SW 캐시 haru-block-v8 · 콘솔 오류 0
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v8')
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


files = ['index.html', 'phrases.js', 'app.js', 'sw.js', 'manifest.webmanifest', 'vendor/peerjs.min.js',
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


with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, 16, 45, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(700)
    R.ok('L.01 라이브 버전 HB.version 2.6 · 제목', pg.evaluate('HB.version') == '2.6' and pg.title() == '하루 블록 (Haru Block)', pg.evaluate('HB.version'))
    hdr = pg.evaluate("""() => { const h = document.querySelector('#appHeader').getBoundingClientRect(); const b = document.querySelector('#topTimerBtn').getBoundingClientRect(); return { top: Math.round(h.top), h: Math.round(h.height), date: document.querySelector('#dateChip').textContent.trim(), clock: document.querySelector('#nowClock').textContent.trim(), btn: document.querySelector('#topTimerBtn').textContent.replace(/\\s+/g, ' ').trim(), bw: Math.round(b.width), bh: Math.round(b.height) }; }""")
    R.ok('L.02 고정 헤더: 날짜(12월 22일 화) 작게 + 현재 시각(16:45) 크게 + 미니 타이머 버튼(35분 남음 · 대기)',
         hdr['top'] == 0 and hdr['date'] == '12월 22일 (화)' and hdr['clock'] == '16:45' and '35분 남음' in hdr['btn'] and hdr['bw'] >= 112 and hdr['bh'] >= 48, hdr)
    g = pg.evaluate("""() => { const c = document.querySelector('#schedBody .block-card.is-spotlight'); if (!c) return null; const r = c.getBoundingClientRect(); const h = document.querySelector('#appHeader').getBoundingClientRect().height; const tb = document.querySelector('#tabbar').getBoundingClientRect().height; const cards = [...document.querySelectorAll('#schedBody .block-card')]; const i = cards.indexOf(c); return { title: c.querySelector('.card-title').textContent, diff: Math.round(Math.abs((r.top + r.height / 2) - (h + (innerHeight - tb - h) / 2))), prev: i > 0 ? cards[i - 1].querySelector('.card-title').textContent : '', next: i < cards.length - 1 ? cards[i + 1].querySelector('.card-title').textContent : '', hero: !!document.querySelector('#heroCard'), grips: document.querySelectorAll('#schedBody .drag-handle').length, y: Math.round(scrollY) }; }""")
    R.ok('L.03 별도 히어로 없음 · 사고력 카드 스포트라이트 중앙(±15%) · 위=간식 & 휴식 · 아래=음악 · 하단 그립 21개',
         g and g['title'] == '사고력·도형·복습 챌린지' and not g['hero'] and g['diff'] <= 844 * 0.15 and g['prev'] == '간식 & 휴식' and g['next'] == '음악 — 악기·리듬·작곡 연습' and g['grips'] == 21 and g['y'] > 0, g)
    pg.screenshot(path=str(SHOTS / 'live-v8-01-schedule.png'))

    # 타이머 팝업 → 시작 → 상단 버튼 동기화 → 뒤로가기
    pg.click('#topTimerBtn'); pg.wait_for_timeout(450)
    pop = pg.evaluate("() => { const s = document.querySelector('#modalRoot .sheet.timer-pop'); return s ? { time: s.querySelector('#timerTime').textContent.trim(), title: s.querySelector('.timer-title').textContent.trim() } : null; }")
    R.ok('L.04 타이머 버튼 → 큰 타이머 팝업(1:20:00 · 사고력·도형·복습 챌린지)', pop is not None and pop['time'] == '1:20:00' and pop['title'] == '사고력·도형·복습 챌린지', pop)
    pg.click('#modalRoot .timer-pop #timerStart'); pg.wait_for_timeout(250)
    pg.click('#modalRoot .timer-pop #timerPlus'); pg.wait_for_timeout(250)
    t1 = pg.evaluate("() => ({ lbl: document.querySelector('#topTimerLabel').textContent.trim(), top: document.querySelector('#topTimerTime').textContent.trim(), total: HB.computeTimer().t.total, running: HB.computeTimer().t.running })")
    R.ok('L.05 팝업에서 시작 + ＋5분 → total 5100 · 상단 버튼 “진행 중” · 1:24:5x', t1['running'] and t1['total'] == 5100 and t1['lbl'] == '진행 중' and re.match(r'^1:(24:5\d|25:00)$', t1['top']) is not None, t1)
    pg.evaluate('history.back()'); pg.wait_for_timeout(450)
    R.ok('L.06 뒤로가기 → 팝업만 닫힘(일정 탭 유지 · depth 1)', pg.query_selector('#modalRoot .sheet') is None and pg.evaluate('HB.S.tab') == 'schedule' and pg.evaluate('HB.navState().depth') == 1, pg.evaluate('HB.navState()'))

    # 세트 관리 시트
    pg.click('#setManageBtn'); pg.wait_for_timeout(400)
    st = pg.evaluate("() => ({ open: !!document.querySelector('#modalRoot .sets-sheet'), tabs: document.querySelectorAll('#modalRoot .set-tabs button').length, cards: document.querySelectorAll('#modalRoot .set-card').length })")
    R.ok('L.07 ⚙️ 세트 관리 → 세트·요일·날짜 관리 시트(탭 3 · 세트 4)', st['open'] and st['tabs'] == 3 and st['cards'] == 4, st)
    pg.screenshot(path=str(SHOTS / 'live-v8-02-sets.png'))
    pg.evaluate('history.back()'); pg.wait_for_timeout(400)

    sw = pg.evaluate("async () => { const r = await navigator.serviceWorker.ready; const ks = await caches.keys(); const c = await caches.open('haru-block-v8'); const hit = await c.match(location.origin + '/happystudy/haru-block/app.js'); return { keys: ks, hasV8: ks.indexOf('haru-block-v8') >= 0, old: ks.filter(k => k.indexOf('haru-block') === 0 && k !== 'haru-block-v8'), cached: !!hit }; }")
    R.ok('L.08 SW 캐시 haru-block-v8 등록 · 옛 haru-block 캐시 없음 · app.js 캐시됨', sw['hasV8'] and len(sw['old']) == 0 and sw['cached'], sw)
    R.ok('L.09 라이브 일정 화면 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
    ctx.close()

    # 대기화면 (별도 컨텍스트 · 2026-12-23 17:26:24)
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 23, 17, 26, 24, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(500)
    pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(500)
    sd = pg.evaluate("""() => ({ badge: document.querySelector('#standSetBadge').textContent.trim(), clock: document.querySelector('#standClock').textContent.replace(/\\s+/g, ''), ampm: document.querySelector('#standAmpm').textContent.trim(), tt: document.querySelector('#standTimerBtn').textContent.replace(/\\s+/g, ' ').trim(), prev: document.querySelector('#standPrev').textContent.trim(), next: document.querySelector('#standNext').textContent.trim(), sw: document.documentElement.scrollWidth })""")
    R.ok('L.10 대기화면: 현재 세트 배지 하나 · 시계 17:26 + 원형 타이머(29분 남음) · 작은 줄 · 이전/다음 줄',
         sd['badge'] == '🏠 홈스쿨링' and sd['clock'].startswith('17:26:') and sd['ampm'] == '오후 5시 26분' and '29분' in sd['tt'] and '남음' in sd['tt'] and '이전 · 16:00–17:20' in sd['prev'] and '다음 · 17:55' in sd['next'] and sd['sw'] == 390, sd)
    pg.screenshot(path=str(SHOTS / 'live-v8-03-stand.png'))
    pg.click('#standTimeFmtBtn'); pg.wait_for_timeout(300)
    R.ok('L.11 시간 표시 토글 → 오전·오후 12시간 + 헤더 동기화 · 대기화면 콘솔 오류 0', '오후' in pg.inner_text('#nowClock') and pg.evaluate('HB.UI.timeFmt') == '12' and len(errs_clean(errs)) == 0, (pg.inner_text('#nowClock'), errs_clean(errs)[:2]))
    pg.click('#standTimeFmtBtn'); pg.wait_for_timeout(250)
    ctx.close()

    # 320 라이브
    ctx, pg, errs = new_page(br, width=320, height=568, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, 16, 45, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(600)
    R.ok('L.12 320×568 라이브: 가로 넘침 0 · 스포트라이트 중앙 · 헤더 화면 안', pg.evaluate("document.documentElement.scrollWidth") == 320 and pg.evaluate("() => { const c=document.querySelector('.block-card.is-spotlight').getBoundingClientRect(); const h=document.querySelector('#appHeader').getBoundingClientRect().height; const tb=document.querySelector('#tabbar').getBoundingClientRect().height; return Math.abs((c.top+c.height/2)-(h+(innerHeight-tb-h)/2)) <= innerHeight*0.15; }") and len(errs_clean(errs)) == 0)
    ctx.close()
    try: br.close()
    except Exception: pass

print()
p, t = R.summary()
with open(HERE / 'results-live.json', 'w', encoding='utf-8') as f:
    json.dump({'pass': p, 'total': t, 'results': R.results, 'hashes': hashes, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
