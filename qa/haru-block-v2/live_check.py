# -*- coding: utf-8 -*-
"""하루 블록 v2 — 라이브 배포 검증 (해시 일치 + 실제 라이브 화면 스모크: 막대 손잡이·복사·뒤로가기·SW haru-block-v2)."""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, urllib.parse, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v2')
from common import HERE, SHOTS, launch, new_page, goto_retry, ENV, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()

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
    hashes[f] = {'status': st, 'local': lh[:16], 'live': rh[:16], 'match': (st == 200 and lh == rh)}
    R.ok('L.해시 ' + f, st == 200 and lh == rh, (st, lh[:12], rh[:12]))
st, body = fetch(HUB + 'index.html'); hub_ok = st == 200 and b'haru-block/' in body and b'Haru Block' in body
R.ok('L.허브 index.html 에 하루 블록 카드', hub_ok, st)

with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, dsf=2)
    pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, 9, 30, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=15000); pg.wait_for_timeout(400)
    R.ok('L.01 라이브 페이지 로드 · 제목 · HB.version 2.0', pg.title() == '하루 블록 (Haru Block)' and pg.evaluate('HB.version') == '2.0', (pg.title(), pg.evaluate('HB.version')))
    R.ok('L.02 수학 5시간 10분 · 21블록', pg.inner_text('#mathTotal').strip() == '5시간 10분' and pg.eval_on_selector_all('#schedBody .block-card', 'els => els.length') == 21)
    R.ok('L.03 지금 할 일 히어로 (09:30 수학 개념·원리 탐구)', '수학 개념·원리 탐구' in pg.inner_text('#heroCard'))
    pg.screenshot(path=str(SHOTS / 'live-01-schedule.png'))
    # v2: 시간표 막대 손잡이 3종 + 힌트 + ▲ 위로 당기기 스모크
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(550)
    R.ok('L.04 막대 힌트 ▲ 시작 · ⠿ 이동 · ⇕ 길이 · 손잡이 3종 21개씩', pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이' and pg.eval_on_selector_all('.tl-top-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e=>e.length') == 21)
    pg.screenshot(path=str(SHOTS / 'live-02-bar-v2.png'))
    # v2: 편집 시트 복사 → 바로 뒤 복제 → Undo
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('연산 워밍업')); b.querySelector('.tl-info').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(150)
    R.ok('L.05 편집 시트 하단 복사 버튼', bool(pg.query_selector('#editCopy')) and pg.inner_text('#editCopy') == '복사' and bool(pg.query_selector('#editDelete')))
    pg.click('#editCopy'); pg.wait_for_timeout(600)
    sc = pg.evaluate('HB.getSched()')
    cp = sc[3] if len(sc) > 3 else {}
    R.ok('L.06 복사 → 09:05에 같은 내용 복제(22블록, 새 id) · 다음 블록 +40분 · Undo 토스트', len(sc) == 22 and cp.get('start') == 545 and cp.get('dur') == 40 and cp.get('title') == '연산 워밍업' and cp.get('id', '').startswith('copy') and sc[4]['start'] == 585 and '복사' in pg.inner_text('#toastMsg'), (len(sc), cp.get('start'), cp.get('id')))
    pg.screenshot(path=str(SHOTS / 'live-03-copied.png'))
    pg.click('#toastAct'); pg.wait_for_timeout(500)
    R.ok('L.07 Undo → 21블록 원복', pg.evaluate('HB.getSched().length') == 21 and pg.evaluate("HB.getSched()[3].start") == 545)
    # v2: 뒤로가기 — 막대 보기 → 카드 목록
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('L.08 뒤로가기: 막대 보기 → 카드 목록 복귀 · 앱 유지', pg.evaluate('HB.S.view') == 'cards' and pg.evaluate('HB.S.tab') == 'schedule' and pg.eval_on_selector_all('#schedBody .block-card', 'e=>e.length') == 21 and pg.evaluate("HB.navState().depth") == 1, pg.evaluate('HB.navState()'))
    # v2: 뒤로가기 — 타이머 탭 → 일정 탭
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('L.09 뒤로가기: 타이머 탭 → 일정 탭 복귀', pg.evaluate('HB.S.tab') == 'schedule' and pg.evaluate("HB.navState().layers") == 0, pg.evaluate('HB.navState()'))
    # v2: 루트 뒤로가기 → 종료 대신 안내 토스트
    pg.wait_for_timeout(600)
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('L.10 루트 뒤로가기 → 종료되지 않고 “한 번 더 누르면 종료돼요” 토스트', '한 번 더 누르면 종료돼요' in pg.inner_text('#toastMsg') and pg.is_visible('#toast.show') and pg.evaluate('HB.S.tab') == 'schedule', pg.inner_text('#toastMsg'))
    pg.screenshot(path=str(SHOTS / 'live-04-back-toast.png'))
    # 타이머 · 잔소리 기본 스모크
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(300)
    pg.click('#timerStart'); pg.wait_for_timeout(400)
    R.ok('L.11 타이머 시작 → 작동', '일시정지' in pg.inner_text('#timerStart') and bool(pg.query_selector('#ttWedge')))
    pg.click('#timerStart'); pg.wait_for_timeout(200)
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(300)
    R.ok('L.12 잔소리: 수학 멘트·4톤·4단계 표시', '수학 집중 시간이에요' in pg.inner_text('#nagBigMsg') and pg.eval_on_selector_all('.tone-card', 'els => els.length') == 4 and pg.eval_on_selector_all('.stage-card', 'els => els.length') == 4)
    # 서비스워커
    sw = pg.evaluate("async () => { try { const reg = await navigator.serviceWorker.ready; return { ok: true, scope: reg.scope }; } catch(e) { return { ok: false, err: String(e) }; } }")
    pg.wait_for_timeout(800)
    keys = pg.evaluate('async () => await caches.keys()')
    R.ok('L.13 라이브 서비스워커 haru-block-v2 등록 · 옛 haru-block-v1 캐시 없음', sw.get('ok') and 'haru-block-v2' in keys and 'haru-block-v1' not in keys, (sw, keys))
    R.ok('L.14 라이브 콘솔 오류 0', len([e for e in errs if 'AudioContext' not in e]) == 0, errs[:4])
    try: ctx.close(); br.close()
    except Exception: pass

p, t = R.summary()
pathlib.Path(HERE / 'results-live.json').write_text(json.dumps({'pass': p, 'total': t, 'hashes': hashes, 'errors': R.errors, 'results': R.results}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if p == t else 1)
