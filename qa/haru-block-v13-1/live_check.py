# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.1 (v2.11.1 / haru-block-v13-1) — 라이브 배포 검증.
· 배포 파일 13종 sha256 로컬=라이브
· sw.js CACHE haru-block-v13-1 · app.js version 2.11.1
· 라이브 실제 화면(02:59 취침 진행 중 · 현정님 스크린샷 상태):
  • 지금 스포트라이트 카드 — 남음 텍스트 ↔ 슬림 그립 ↔ 진행 바 겹침 0px · 순서 · 정중앙 ≤1px · 좌우 여백 ≥8px · padding-bottom 36px · scale 1.025
· 라이브 10:00: 버전 2.11.1 · 5탭 · 요약 바 · 체크리스트 펼침 · 스포트라이트 정중앙 · 320×568 넘침 0 · 콘솔 오류 0
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
TITLE = '잔소리 스케줄러: 자기주도시간표·타임타이머·목소리알람'
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fetch(url, tries=12, delay=5):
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
    R.ok('LIVE sw.js: CACHE haru-block-v13-1 · PRECACHE 전체', st == 200 and b"const CACHE = 'haru-block-v13-1';" in body and b"const CACHE = 'haru-block-v13';" not in body, st)
    st, body = fetch(LIVE + 'app.js')
    R.ok('LIVE app.js: version 2.11.1', st == 200 and b"version: '2.11.1'" in body and b"version: '2.11'," not in body, st)
    st, body = fetch(LIVE + 'index.html')
    R.ok('LIVE index.html: 스포트라이트 padding-bottom 36px · scale 1.025 · spotlight grip bottom 8px',
         st == 200 and b'.block-card.is-spotlight{padding:18px 14px 36px 12px;' in body and b'transform:scale(1.025);' in body and b'.block-card.is-spotlight .card-move-grip{bottom:8px}' in body and b'scale(1.035)' not in body, st)
    st, body = fetch(HUB)
    R.ok('허브(index.html) 200 OK · 잔소리 스케줄러 카드 존재', st == 200 and 'haru-block'.encode() in body and '잔소리 스케줄러'.encode() in body, st)


SPOT_JS = """() => {
  const ov = (a, b) => (a && b) ? Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t)) : 0;
  const rr = el => { if (!el) return null; const b = el.getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height, cx: (b.left + b.right) / 2 }; };
  const card = document.querySelector('#schedBody .block-card.is-spotlight'); if (!card) return { err: 'no spotlight' };
  const cs = getComputedStyle(card);
  const meta = card.querySelector('.spot-meta'), remain = card.querySelector('.spot-remain'), pct = card.querySelector('.spot-pct');
  const grip = card.querySelector('.card-move-grip'), bar = grip ? grip.querySelector('.grip-bar') : null, prog = card.querySelector('.card-prog');
  const o = { v: HB.version, title: document.title, sw: document.documentElement.scrollWidth, tabs: [...document.querySelectorAll('#tabbarInner .tab-btn')].map(b => b.querySelector('span').textContent.trim()).join(','),
    sumH: Math.round(document.querySelector('#todaySummary').getBoundingClientRect().height), todoOpen: document.querySelector('#todoCard').classList.contains('open'),
    cardTitle: card.querySelector('.card-title').textContent.trim(), cls: card.className, metaText: meta ? meta.innerText.replace(/\\s+/g, ' ').trim() : '',
    padBottom: cs.paddingBottom, transform: cs.transform,
    card: rr(card), meta: rr(meta), remain: rr(remain), pct: rr(pct), grip: rr(grip), gripBar: rr(bar), prog: rr(prog) };
  o.over = { remain_grip: ov(o.remain, o.grip), remain_gripBar: ov(o.remain, o.gripBar), pct_grip: ov(o.pct, o.grip), meta_grip: ov(o.meta, o.grip), meta_gripBar: ov(o.meta, o.gripBar), meta_prog: ov(o.meta, o.prog), gripBar_prog: ov(o.gripBar, o.prog), grip_prog: ov(o.grip, o.prog) };
  o.gaps = { meta_to_grip: o.grip.t - o.meta.b, bar_to_prog: o.prog ? o.prog.t - o.gripBar.b : null };
  o.leftGap = o.card.l; o.rightGap = innerWidth - o.card.r; o.centerDiff = Math.abs(o.card.cx - o.grip.cx);
  const head = document.querySelector('#appHeader').getBoundingClientRect().bottom, tab = document.querySelector('#tabbar').getBoundingClientRect().top;
  o.centerOff = Math.round(Math.abs((o.card.t + o.card.h / 2) - (head + (tab - head) / 2)));
  return o;
}"""


def live_spot_check(tag, w, h, dt, shot=None):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO)
        pg.clock.install(time=dt)
        goto_retry(pg, LIVE)
        pg.wait_for_function('window.__hbReady === true', timeout=25000)
        pg.wait_for_timeout(900)
        m = pg.evaluate(SPOT_JS)
        R.ok('%s 라이브 로드: 버전 %s · 문서 제목 유지 · %d 넘침 0' % (tag, m['v'], w), m['v'] == '2.11.1' and m['title'] == TITLE and m['sw'] == w, (m['v'], m['title'], m['sw']))
        R.ok('%s 라이브 5탭: 오늘,타이머,편집,잔소리,가족 · 요약 바 · 체크리스트 펼침' % tag, m['tabs'] == '오늘,타이머,편집,잔소리,가족' and 34 <= m['sumH'] <= 42 and m['todoOpen'], (m['tabs'], m['sumH'], m['todoOpen']))
        R.ok('%s 라이브 스포트라이트(%s · %s): padding-bottom 36px · scale 1.025' % (tag, m['cardTitle'], m['metaText']), m['padBottom'] == '36px' and m['transform'] == 'matrix(1.025, 0, 0, 1.025, 0, 0)', (m['padBottom'], m['transform']))
        R.ok('%s 라이브 하단 겹침 0px — 텍스트↔그립↔막대↔진행 바 전 조합' % tag, all(abs(v) < 0.01 for v in m['over'].values()), m['over'])
        R.ok('%s 라이브 세로 순서: 텍스트→여백(%.1f)→그립 막대→여백(%.1f)→진행 바' % (tag, m['gaps']['meta_to_grip'], m['gaps']['bar_to_prog'] if m['gaps']['bar_to_prog'] is not None else -1),
             m['gaps']['meta_to_grip'] >= 2 and m['gaps']['bar_to_prog'] is not None and m['gaps']['bar_to_prog'] >= 4, m['gaps'])
        R.ok('%s 라이브 그립 정중앙 ≤1px (%.3fpx)' % (tag, m['centerDiff']), m['centerDiff'] <= 1, m['centerDiff'])
        R.ok('%s 라이브 좌우 숨쉴 여백 ≥ 8px (L %.1f / R %.1f)' % (tag, m['leftGap'], m['rightGap']), m['leftGap'] >= 8 and m['rightGap'] >= 8 and abs(m['leftGap'] - m['rightGap']) <= 0.6, (m['leftGap'], m['rightGap']))
        R.ok('%s 라이브 남음·진행 텍스트 정상 표시' % tag, bool(re.search(r'남음', m['metaText'])) and bool(re.search(r'% 진행', m['metaText'])), m['metaText'])
        if shot:
            pg.evaluate("window.scrollTo(0, Math.max(0, window.scrollY))")
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(SHOTS / shot))
        R.ok('%s 라이브 콘솔/페이지 오류 0' % tag, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


def sec_browser():
    # 현정님 스크린샷 상태(02:59 취침 진행 중) — 390 · 320
    live_spot_check('LIVE 390 02:59', 390, 844, datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST), 'v131-07-live-current-card-390.png')
    live_spot_check('LIVE 320 02:59', 320, 568, datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST), 'v131-08-live-current-card-320.png')
    # 10:00 정상 진입 회귀(정중앙·스포트라이트)
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST))
        goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
        m = pg.evaluate(SPOT_JS)
        R.ok('LIVE 390 10:00 첫 진입: 스포트라이트 정중앙(±20px, 오차 %dpx)' % m['centerOff'], m['centerOff'] <= 20, m['centerOff'])
        R.ok('LIVE 390 10:00 겹침 0px · 좌우 여백 ≥8px', all(abs(v) < 0.01 for v in m['over'].values()) and m['leftGap'] >= 8 and m['rightGap'] >= 8, (m['over'], m['leftGap'], m['rightGap']))
        R.ok('LIVE 390 10:00 콘솔/페이지 오류 0', len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    sec_static()
    with sync_playwright() as pw:
        sec_browser()
    print()
    p, t = R.summary()
    with open(HERE / 'results-live.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t else 1)
