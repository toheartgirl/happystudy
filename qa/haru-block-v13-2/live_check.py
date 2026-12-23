# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.2 (v2.11.2 / haru-block-v13-2) — 라이브 배포 검증.
· 배포 파일 13종 sha256 로컬=라이브
· sw.js CACHE haru-block-v13-2 · app.js version 2.11.2
· 라이브 실제 화면(04:21 취침 마지막 카드):
  • 지금 스포트라이트 세로 정중앙 |오차| ≤ 4px (390×844 · 412×915 · 320×568) · v13.1 겹침 0px·그립 정중앙·여백 ≥8px
  • 타이머 탭 한 화면 수납 — 초록 완료 버튼 여유 ≥8px · scrollHeight ≤ clientHeight
  • 헤더 대기화면 버튼 글자 라벨
  • 캘린더 시트 라이트/다크/대기화면-검정 대비 4.5:1+
· 라이브 10:00: 버전 2.11.2 · 5탭 · 요약 바 · 체크리스트 펼침 · 스포트라이트 정중앙 · 넘침 0 · 콘솔 오류 0
"""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-2')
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


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fetch(url, tries=14, delay=5):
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
    R.ok('LIVE sw.js: CACHE haru-block-v13-2 · PRECACHE 전체', st == 200 and b"const CACHE = 'haru-block-v13-2';" in body and b"const CACHE = 'haru-block-v13-1';" not in body, st)
    st, body = fetch(LIVE + 'app.js')
    R.ok('LIVE app.js: version 2.11.2 · visibleMidY · style 동적 재보정', st == 200 and b"version: '2.11.2'" in body and b'function visibleMidY()' in body and b'new ResizeObserver' in body, st)
    st, body = fetch(LIVE + 'index.html')
    R.ok('LIVE index.html: 스포트라이트 padding 36px · scale 1.025 · pad-end calc(50dvh - 40px) · 대기화면 라벨 · stand-black --bg 제거',
         st == 200 and b'.block-card.is-spotlight{padding:18px 14px 36px 12px;' in body and b'transform:scale(1.025);' in body
         and b'#schedBody.cards-body.pad-end{padding-bottom:calc(50vh - 40px);padding-bottom:calc(50dvh - 40px)}' in body
         and b'<span class="hn-lbl">\xeb\x8c\x80\xea\xb8\xb0\xed\x99\x94\xeb\xa9\xb4</span>' in body and b'body.stand-black{--bg' not in body and b'scale(1.035)' not in body, st)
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
    padBottom: cs.paddingBottom, transform: cs.transform, padEnd: parseFloat(getComputedStyle(document.querySelector('#schedBody')).paddingBottom),
    card: rr(card), meta: rr(meta), remain: rr(remain), pct: rr(pct), grip: rr(grip), gripBar: rr(bar), prog: rr(prog),
    standLbl: document.querySelector('#standOpenBtn .hn-lbl') ? document.querySelector('#standOpenBtn .hn-lbl').textContent : '' };
  o.over = { remain_grip: ov(o.remain, o.grip), remain_gripBar: ov(o.remain, o.gripBar), pct_grip: ov(o.pct, o.grip), meta_grip: ov(o.meta, o.grip), meta_gripBar: ov(o.meta, o.gripBar), meta_prog: ov(o.meta, o.prog), gripBar_prog: ov(o.gripBar, o.prog), grip_prog: ov(o.grip, o.prog) };
  o.gaps = { meta_to_grip: o.grip.t - o.meta.b, bar_to_prog: o.prog ? o.prog.t - o.gripBar.b : null };
  o.leftGap = o.card.l; o.rightGap = innerWidth - o.card.r; o.centerDiff = Math.abs(o.card.cx - o.grip.cx);
  const head = document.querySelector('#appHeader').getBoundingClientRect().bottom, tab = document.querySelector('#tabbar').getBoundingClientRect().top;
  o.centerOff = Math.round(Math.abs((o.card.t + o.card.h / 2) - (head + (tab - head) / 2)) * 100) / 100;
  return o;
}"""


def live_spot_check(tag, w, h, dt, shot=None):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO)
        pg.clock.install(time=dt)
        goto_retry(pg, LIVE)
        pg.wait_for_function('window.__hbReady === true', timeout=25000)
        pg.wait_for_timeout(950)
        m = pg.evaluate(SPOT_JS)
        R.ok('%s 라이브 로드: 버전 %s · 문서 제목 유지 · %d 넘침 0' % (tag, m['v'], w), m['v'] == '2.11.2' and m['title'] == TITLE and m['sw'] == w, (m['v'], m['title'], m['sw']))
        R.ok('%s 라이브 5탭: 오늘,타이머,편집,잔소리,가족 · 요약 바 · 체크리스트 펼침' % tag, m['tabs'] == '오늘,타이머,편집,잔소리,가족' and 34 <= m['sumH'] <= 42 and m['todoOpen'], (m['tabs'], m['sumH'], m['todoOpen']))
        R.ok('%s 라이브 스포트라이트(%s): 세로 정중앙 |오차| %.2fpx ≤ 4px · pad-end %.1f ≥ %.1f' % (tag, m['cardTitle'], m['centerOff'], m['padEnd'], h * 0.5 - 40),
             m['centerOff'] <= 4.0 and m['padEnd'] >= h * 0.5 - 40.6, (m['centerOff'], m['padEnd']))
        R.ok('%s 라이브 스포트라이트: padding-bottom 36px · scale 1.025 · 하단 겹침 0px · 그립 정중앙 ≤1px' % tag,
             m['padBottom'] == '36px' and m['transform'] == 'matrix(1.025, 0, 0, 1.025, 0, 0)' and all(abs(v) < 0.01 for v in m['over'].values()) and m['centerDiff'] <= 1,
             (m['padBottom'], m['transform'], m['over'], m['centerDiff']))
        R.ok('%s 라이브 좌우 숨쉴 여백 ≥ 8px (L %.1f / R %.1f) · 남음/진행 문구 표시 · 헤더 라벨 “대기화면”' % (tag, m['leftGap'], m['rightGap']),
             m['leftGap'] >= 8 and m['rightGap'] >= 8 and abs(m['leftGap'] - m['rightGap']) <= 0.6 and bool(re.search(r'남음', m['metaText'])) and bool(re.search(r'% 진행', m['metaText'])) and m['standLbl'] == '대기화면',
             (m['leftGap'], m['rightGap'], m['metaText'], m['standLbl']))
        if shot:
            pg.wait_for_timeout(200)
            pg.screenshot(path=str(SHOTS / shot))
        R.ok('%s 라이브 콘솔/페이지 오류 0' % tag, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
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
    tt: Math.round(q('#ttBox').getBoundingClientRect().height) };
}"""


def sec_timer_live():
    for (w, h, shot) in [(390, 844, 'v132-15-live-timer-390.png'), (412, 915, 'v132-16-live-timer-412x915.png')]:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 4, 22, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
            pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(550)
            m = pg.evaluate(TIMER_JS)
            R.ok('LIVE 타이머 %dx%d: 초록 완료 버튼 여유 %.1fpx ≥ 8 · scrollHeight %d ≤ %d · 다이얼 %dpx · 안내 1줄(%.1fpx)' % (w, h, m['gap'], m['scrollH'], m['clientH'], m['tt'], m['hintH']),
                 m['gap'] >= 8 and m['scrollH'] <= m['clientH'] and m['sw'] == m['iw'] and m['tt'] >= 240 and m['hintH'] <= 18, m)
            pg.screenshot(path=str(SHOTS / shot))
            R.ok('LIVE 타이머 %d 콘솔 오류 0' % w, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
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


def sec_cal_live():
    for (scheme, stand, tag, shot) in [('light', False, '라이트', 'v132-17-live-calendar-light-390.png'), ('dark', False, '다크', 'v132-18-live-calendar-dark-390.png'), ('light', True, '대기화면검정+라이트', 'v132-19-live-calendar-standblack-390.png')]:
        br = launch(pw)
        try:
            ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO, color_scheme=scheme)
            pg.clock.install(time=datetime.datetime(2026, 12, 24, 4, 24, 0, tzinfo=KST))
            goto_retry(pg, LIVE); pg.wait_for_function('window.__hbReady === true', timeout=25000); pg.wait_for_timeout(900)
            if stand:
                pg.click('#standOpenBtn'); pg.wait_for_timeout(520)
            pg.click('#calBtn'); pg.wait_for_timeout(520)
            m = pg.evaluate(CAL_JS)
            rows = pg.evaluate(AUDIT_JS); fails = [r for r in rows if r['fail']]
            okTone = (m['maxLum'] < 0.06) if scheme == 'dark' else (m['maxLum'] > 0.5)
            R.ok('LIVE 캘린더(%s): 31칸 최소 대비 %.2f ≥ 4.5 · 상세 %.2f ≥ 4.5 · 톤 일관(최대 휘도 %.2f) · 시트 텍스트 %d개 실패 %d' % (tag, m['min'], m['detCr'], m['maxLum'], len(rows), len(fails)),
                 m['n'] == 31 and m['min'] >= 4.5 and m['detCr'] >= 4.5 and okTone and len(fails) == 0, (m, fails[:3]))
            pg.screenshot(path=str(SHOTS / shot))
            R.ok('LIVE 캘린더(%s) 콘솔 오류 0' % tag, len([e for e in errs if 'AudioContext' not in e and 'favicon' not in e]) == 0, errs[:3])
            ctx.close()
        finally:
            try: br.close()
            except Exception: pass


def sec_ten():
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


if __name__ == '__main__':
    sec_static()
    with sync_playwright() as pw:
        live_spot_check('LIVE 390 04:21', 390, 844, datetime.datetime(2026, 12, 24, 4, 21, 0, tzinfo=KST), 'v132-07-live-center-390.png')
        live_spot_check('LIVE 412x915 04:21', 412, 915, datetime.datetime(2026, 12, 24, 4, 21, 0, tzinfo=KST), 'v132-08-live-center-412x915.png')
        live_spot_check('LIVE 320 04:21', 320, 568, datetime.datetime(2026, 12, 24, 4, 21, 0, tzinfo=KST), 'v132-09-live-center-320.png')
        sec_timer_live()
        sec_cal_live()
        sec_ten()
    print()
    p, t = R.summary()
    with open(HERE / 'results-live.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t else 1)
