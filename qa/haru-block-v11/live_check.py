# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v11 (v2.9 / haru-block-v11) — 라이브 배포 검증.
· 배포 파일 13종 sha256 로컬=라이브 (voice-packs.js 포함)
· 허브 카드 존재
· 라이브 실제 화면: 버전 2.9 · 제목 · 🎭 52종 말투 팩 시트(탭 5·카드 52) · 미리 듣기 언어 매칭 ·
  팩 선택(hb:nagPack · 상단 배지 · 문구) · 알람 배너 반영 · SW 캐시 haru-block-v11(voice-packs.js 포함) ·
  320px 넘침 0 · 콘솔 오류 0
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v11')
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


files = ['index.html', 'voice-packs.js', 'phrases.js', 'app.js', 'native-alarm.js', 'sw.js', 'manifest.webmanifest', 'vendor/peerjs.min.js',
         'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png', 'fonts/pretendard-var.woff', 'fonts/jua.woff']
hashes = {}
for f in files:
    st, body = fetch(LIVE + f)
    lh = sha((LOCAL / f).read_bytes()); rh = sha(body)
    hashes[f] = {'status': st, 'local': lh, 'live': rh, 'match': (st == 200 and lh == rh)}
    R.ok('L.해시 ' + f, st == 200 and lh == rh, (st, lh[:12], rh[:12]))
st, body = fetch(LIVE + 'voice-packs.js')
R.ok('L.voice-packs.js 200 OK · 52종 데이터 문자열 포함', st == 200 and b'HB_VOICE_PACKS' in body and body.count(b"group: '") >= 52, (st, len(body)))
st, body = fetch(HUB + 'index.html')
R.ok('L.허브 index.html 에 잔소리 스케줄러 카드(haru-block/)', st == 200 and b'haru-block/' in body and '잔소리 스케줄러'.encode('utf-8') in body, st)


def errs_clean(errs): return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 23, 16, 45, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(600)
    R.ok('L.01 라이브 HB.version 2.9 · 제목 · voice-packs.js 로드(52팩)', pg.evaluate('HB.version') == '2.9' and pg.title() == TITLE
         and pg.evaluate('window.HB_VOICE_PACKS ? HB_VOICE_PACKS.PACKS.length : -1') == 52, (pg.evaluate('HB.version'), pg.title()))
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(450)
    n0 = pg.evaluate("""() => ({ tones: document.querySelectorAll('.tone-card').length, cats: document.querySelectorAll('.cat-chip').length, stages: document.querySelectorAll('.stage-card').length, open: !!document.querySelector('#nagPackOpen'), sw: document.documentElement.scrollWidth })""")
    R.ok('L.02 라이브 잔소리 탭: 4말투·12상황·4단계 유지 · 🎭 52종 말투 팩 더 보기 버튼 · 넘침 0',
         n0['tones'] == 4 and n0['cats'] == 12 and n0['stages'] == 4 and n0['open'] and n0['sw'] == 390, n0)
    pg.click('#nagPackOpen'); pg.wait_for_timeout(500)
    sh = pg.evaluate("""() => ({ tabs: [...document.querySelectorAll('#vpTabs .vp-tab')].map(b => b.textContent.trim()), cards: document.querySelectorAll('#vpList .vp-card').length, sw: document.documentElement.scrollWidth, ls: [...document.querySelectorAll('#vpList .vp-card:first-child .vp-lines li')].map(e => e.textContent) })""")
    R.ok('L.03 라이브 시트: 탭 5개(전체 52·지역 가족 24·외국어 10·캐릭터 16·막내 동생 2) · 카드 52 · 4단계 미리보기',
         sh['tabs'] == ['전체 52', '지역 가족 24', '외국어 10', '캐릭터 16', '막내 동생 2'] and sh['cards'] == 52 and len(sh['ls']) == 4 and sh['sw'] == 390, sh)
    pg.click('.vp-tab[data-g="lang"]'); pg.wait_for_timeout(250)
    pg.click('.vp-card[data-pack="lang-jp"] .vp-listen'); pg.wait_for_timeout(250)
    sp = pg.evaluate('window.__hbLastSpoken')
    R.ok('L.04 라이브 미리 듣기: 일본어 팩 → lang ja-JP · 算数 치환 · pack:lang-jp', sp and sp['lang'] == 'ja-JP' and sp['tone'] == 'pack:lang-jp' and '算数' in sp['text'], sp)
    pg.evaluate("sessionStorage.setItem('hb:unlockedUntil', JSON.stringify(Date.now() + 20*60*1000))")
    pg.click('.vp-tab[data-g="all"]'); pg.wait_for_timeout(250)
    pg.click('.vp-card[data-pack="fam-gyeongsang-mom"] .vp-pick'); pg.wait_for_timeout(500)
    pk = pg.evaluate("""() => ({ stored: localStorage.getItem('hb:nagPack'), tone: HB.activeTone().id, badge: (document.querySelector('#nagPackBadge') || {}).innerText || '', texts: [...document.querySelectorAll('.stage-text')].map(e => e.textContent), sw: document.documentElement.scrollWidth })""")
    R.ok('L.05 라이브 팩 선택(경상 엄마): hb:nagPack 저장 · 상단 배지 · 4단계 경상 사투리 문구 · 넘침 0',
         pk['stored'] == json.dumps('fam-gyeongsang-mom') and pk['tone'] == 'pack:fam-gyeongsang-mom' and '경상 엄마' in pk['badge'] and '사투리 글자 팩' in pk['badge']
         and len(pk['texts']) == 4 and '{task}' not in ''.join(pk['texts']) and pk['sw'] == 390, (pk['stored'], pk['badge'], pk['texts'][0]))
    pg.screenshot(path=str(SHOTS / 'live-v11-01-nag.png'))
    al = pg.evaluate("""() => { const b = HB.getSched().find(x => x.title === '사고력·도형·복습 챌린지'); HB.fireAlarm(b, 'start'); const el = document.querySelector('#alarmBanner'); return { show: el.classList.contains('show'), badge: el.querySelector('.alarm-badge') ? el.querySelector('.alarm-badge').textContent : '', text: el.querySelector('.alarm-text') ? el.querySelector('.alarm-text').textContent : '', kicker: el.querySelector('.alarm-kicker') ? el.querySelector('.alarm-kicker').innerText : '' }; }""")
    R.ok('L.06 라이브 알람 배너: 팩 배지 + 경상 엄마 + 블록 제목 치환 문구', al['show'] and al['badge'] == '🎭 52종 팩 · 사투리 글자 팩' and '경상 엄마' in al['kicker'] and '사고력' in al['text'] and '{task}' not in al['text'], (al['badge'], al['kicker'], al['text']))
    pg.screenshot(path=str(SHOTS / 'live-v11-02-alarm.png'))
    sw = pg.evaluate("""async () => { const r = await navigator.serviceWorker.ready; const ks = await caches.keys(); const c = await caches.open('haru-block-v11');
      const vp = await c.match(location.origin + '/happystudy/haru-block/voice-packs.js'); const app = await c.match(location.origin + '/happystudy/haru-block/app.js');
      return { keys: ks, has: ks.indexOf('haru-block-v11') >= 0, old: ks.filter(k => k.indexOf('haru-block') === 0 && k !== 'haru-block-v11'), vp: !!vp, app: !!app }; }""")
    R.ok('L.07 SW 캐시 haru-block-v11 · voice-packs.js·app.js 프리캐시 · 옛 haru-block 캐시 없음', sw['has'] and sw['old'] == [] and sw['vp'] and sw['app'], sw)
    R.ok('L.08 라이브 잔소리 화면 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
    pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(350)
    ctx.close()

    # 320 라이브
    ctx, pg, errs = new_page(br, width=320, height=568, mobile=True, init_script=NOAUDIO)
    pg.clock.install(time=datetime.datetime(2026, 12, 23, 16, 45, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(500)
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(400)
    pg.evaluate("sessionStorage.setItem('hb:unlockedUntil', JSON.stringify(Date.now() + 20*60*1000)); HB.saveNagPack('char-little-sister'); HB.switchTab('nag');")
    pg.wait_for_timeout(400)
    t320 = pg.evaluate("({sw: document.documentElement.scrollWidth, badge: !!document.querySelector('#nagPackBadge'), open: !!document.querySelector('#nagPackOpen')})")
    pg.click('#nagPackOpen'); pg.wait_for_timeout(450)
    t320s = pg.evaluate("({sw: document.documentElement.scrollWidth, cards: document.querySelectorAll('#vpList .vp-card').length})")
    pg.screenshot(path=str(SHOTS / 'live-v11-03-320.png'))
    R.ok('L.09 320×568 라이브: 잔소리 탭·팩 시트 가로 넘침 0 · 배지 표시 · 카드 52 · 콘솔 오류 0',
         t320['sw'] == 320 and t320['badge'] and t320['open'] and t320s['sw'] == 320 and t320s['cards'] == 52 and len(errs_clean(errs)) == 0, (t320, t320s, errs_clean(errs)[:2]))
    ctx.close()
    try: br.close()
    except Exception: pass

print()
p, t = R.summary()
with open(HERE / 'results-live.json', 'w', encoding='utf-8') as f:
    json.dump({'pass': p, 'total': t, 'results': R.results, 'hashes': hashes, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
