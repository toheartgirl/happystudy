# -*- coding: utf-8 -*-
"""하루 블록 v1 — 라이브 배포 검증 (해시 일치 + 실제 라이브 화면 스모크)."""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, urllib.parse, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v1')
from common import HERE, SHOTS, launch, new_page, goto_retry, ENV, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()

def sha(b): return hashlib.sha256(b).hexdigest()
def fetch(url, tries=4):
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
st, sw = fetch(HUB + 'sw.js'); R.ok('L.허브 sw.js hub-v23', st == 200 and b"hub-v23" in sw)

with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, dsf=2)
    pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, 9, 30, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=15000); pg.wait_for_timeout(300)
    R.ok('L.01 라이브 페이지 로드 · 제목', pg.title() == '하루 블록 (Haru Block)', pg.title())
    R.ok('L.02 수학 5시간 10분 · 21블록', pg.inner_text('#mathTotal').strip() == '5시간 10분' and pg.eval_on_selector_all('#schedBody .block-card', 'els => els.length') == 21)
    R.ok('L.03 지금 할 일 히어로 (09:30 수학 개념·원리 탐구)', '수학 개념·원리 탐구' in pg.inner_text('#heroCard'))
    pg.screenshot(path=str(SHOTS / 'live-01-schedule.png'))
    pg.click('#presetBtn'); pg.wait_for_selector('.preset-card')
    R.ok('L.04 추천 일과 3종 시트', pg.eval_on_selector_all('.preset-card', 'els => els.length') == 3)
    pg.click('.preset-card[data-preset="standard"]'); pg.wait_for_timeout(300)
    R.ok('L.05 표준 집중 불러오기 → 3시간 30분', pg.inner_text('#mathTotal').strip() == '3시간 30분')
    pg.click('#toastAct'); pg.wait_for_timeout(250)
    R.ok('L.06 되돌리기 → 5시간 10분', pg.inner_text('#mathTotal').strip() == '5시간 10분')
    # 타이머
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(300)
    pg.click('#timerStart'); pg.wait_for_timeout(400)
    R.ok('L.07 타이머 시작 → 작동', '일시정지' in pg.inner_text('#timerStart') and bool(pg.query_selector('#ttWedge')))
    pg.screenshot(path=str(SHOTS / 'live-02-timer.png'))
    pg.click('#timerStart'); pg.wait_for_timeout(200)
    # 잔소리
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(300)
    R.ok('L.08 잔소리: 수학 멘트·4톤·4단계 표시', '수학 집중 시간이에요' in pg.inner_text('#nagBigMsg') and pg.eval_on_selector_all('.tone-card', 'els => els.length') == 4 and pg.eval_on_selector_all('.stage-card', 'els => els.length') == 4)
    pg.click('.stage-card[data-stage="start"] .tts-btn'); pg.wait_for_timeout(150)
    R.ok('L.09 TTS 듣기 호출', '수학 집중 시간이에요' in (pg.evaluate('window.__hbLastSpoken && window.__hbLastSpoken.text') or ''))
    # 가족 미리보기
    pg.click('#tabbarInner [data-tab="family"]'); pg.wait_for_timeout(250)
    pg.click('#famPreviewBtn'); pg.wait_for_timeout(300)
    R.ok('L.10 가족 탭: 같은 폰 미리보기 대시보드', '같은 폰 미리보기' in pg.inner_text('.p-review') and '수학 개념·원리 탐구' in pg.inner_text('.p-hero'))
    pg.screenshot(path=str(SHOTS / 'live-03-family-parent.png'))
    pg.click('#famBackKid'); pg.wait_for_timeout(200)
    # 대기화면
    pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(500)
    R.ok('L.11 대기화면: 저전력 검정 · 시계 · 타이머 버튼', pg.get_attribute('#standRoot', 'data-theme') == 'black' and pg.eval_on_selector('#standClock', 'e => e.textContent').startswith('09:30') and bool(pg.query_selector('#stStart')) and bool(pg.query_selector('#stPlus')) and bool(pg.query_selector('#stDone')))
    pg.screenshot(path=str(SHOTS / 'live-04-stand.png'))
    # 서비스워커
    sw = pg.evaluate("async () => { try { const reg = await navigator.serviceWorker.ready; return { ok: true, scope: reg.scope }; } catch(e) { return { ok: false, err: String(e) }; } }")
    pg.wait_for_timeout(600)
    keys = pg.evaluate('async () => await caches.keys()')
    R.ok('L.12 라이브 서비스워커 haru-block-v1 등록', sw.get('ok') and 'haru-block-v1' in keys, (sw, keys))
    R.ok('L.13 라이브 콘솔 오류 0', len(errs) == 0, errs[:4])
    try: ctx.close(); br.close()
    except Exception: pass

p, t = R.summary()
pathlib.Path(HERE / 'results-live.json').write_text(json.dumps({'pass': p, 'total': t, 'hashes': hashes, 'errors': R.errors, 'results': R.results}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if p == t else 1)
