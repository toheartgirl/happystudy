#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""해피스터디 허브 v19 라이브 확인 — 공개 Pages index.html/sw.js 해시 일치·v35 카드·SW hub-v19·오프라인·콘솔 오류 0."""
import hashlib, json, pathlib, re, time, urllib.request
from playwright.sync_api import sync_playwright

BASE = 'https://toheartgirl.github.io/happystudy/'
QA = pathlib.Path('/workspace/work/happystudy/qa/hub-v19')
SHOTS = QA / 'shots'
HUB = pathlib.Path('/workspace/work/happystudy')
R = []

def check(name, ok, detail=''):
    R.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    print(('PASS ' if ok else 'FAIL ') + name + ((' — ' + str(detail)) if detail else ''), flush=True)

def fetch(url, tries=6):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url + ('&' if '?' in url else '?') + f'cb={time.time_ns()}', headers={'Cache-Control': 'no-cache'})
            return urllib.request.urlopen(req, timeout=20).read()
        except Exception as e:
            last = e; time.sleep(3)
    raise last

lo = (HUB / 'index.html').read_bytes(); ls = (HUB / 'sw.js').read_bytes()
loh = hashlib.sha256(lo).hexdigest(); lsh = hashlib.sha256(ls).hexdigest()
live_h = fetch(BASE + 'index.html'); live_s = fetch(BASE + 'sw.js')
li_h = hashlib.sha256(live_h).hexdigest(); li_s = hashlib.sha256(live_s).hexdigest()
check('L1 라이브 index.html = 로컬 해시', li_h == loh, f'{li_h[:16]} / {len(live_h)}B')
check('L2 라이브 sw.js = 로컬 해시(hub-v19)', li_s == lsh and b"const CACHE = 'hub-v19';" in live_s, f'{li_s[:16]} / {len(live_s)}B')
check('L3 라이브 허브 HTML에 v35 카드 문구', '혼동 한자 54쌍 비교 연계' in live_h.decode('utf-8') and '활용 어휘 900개' in live_h.decode('utf-8'))

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    errs = []
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.goto(BASE, wait_until='load', timeout=30000); pg.wait_for_timeout(700)
    texts = pg.locator('a.card em').all_inner_texts()
    check('L4 라이브 허브 카드 8장', pg.locator('a.card').count() == 8)
    check('L5 라이브 한자 카드 v35 문구', '혼동 한자 54쌍 비교 연계' in texts[4] and '약점 한자 집중 복습' in texts[4], texts[4])
    ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
    check('L6 라이브 390×844 가로 넘침 0', ov['sw'] <= ov['iw'], ov)
    pg.screenshot(path=str(SHOTS / 'live-hub-390x844.png'), full_page=True)

    pg.evaluate('() => navigator.serviceWorker.ready.then(() => true)')
    pg.wait_for_timeout(1200)
    st = pg.evaluate('''async () => {
        const keys = await caches.keys();
        const c = await caches.open('hub-v19');
        const hit = await c.match('/happystudy/index.html');
        const t = hit ? await hit.text() : '';
        return { keys, has: !!hit, hasNew: t.includes('혼동 한자 54쌍 비교 연계'), controller: !!navigator.serviceWorker.controller };
    }''')
    check('L7 라이브 SW hub-v19 캐시·최신 index.html·컨트롤러', st['has'] and st['hasNew'] and st['controller'] and 'hub-v19' in st['keys'], st['keys'])

    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=30000); pg.wait_for_timeout(500)
    off_txt = pg.locator('a.card em').nth(4).inner_text()
    check('L8 라이브 오프라인 reload = 카드 8장·v35 문구', pg.locator('a.card').count() == 8 and '혼동 한자 54쌍 비교 연계' in off_txt, off_txt[:50])
    pg.screenshot(path=str(SHOTS / 'live-hub-390x844-offline.png'), full_page=True)
    ctx.set_offline(False)
    check('L9 라이브 허브 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # 라이브 앱 진입(390×844) — 허브 링크 8개 + tester
    apps = [('cat-hangul', 'Cat Hangul · Learn Korean'), ('korean-spelling', '한글 맞춤법 · 받아쓰기'), ('cat-chess', '고양이 체스'),
            ('middle-korean', '중학 국어 · 언어영역'), ('hanja-chinese', '한자·사자성어·중국어'), ('math-racing', 'Math Drill Racing 100'),
            ('history', '역사 아지트'), ('elementary', '초등 공부방')]
    for slug, title in apps:
        e2 = []
        c2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
        p2 = c2.new_page()
        p2.on('console', lambda m: e2.append('console: ' + m.text) if m.type == 'error' else None)
        p2.on('pageerror', lambda e: e2.append('pageerror: ' + str(e)))
        try:
            p2.goto(BASE + slug + '/', wait_until='load', timeout=30000); p2.wait_for_timeout(1000)
            t = p2.title(); ov2 = p2.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
            tok = t == title or re.sub(r'\s+', '', t) == re.sub(r'\s+', '', title)
            check(f'L10 라이브 진입 {slug}', tok and ov2['sw'] <= ov2['iw'] + 1 and len(e2) == 0, f'{t!r} sw={ov2["sw"]} errs={e2[:1]}')
        except Exception as e:
            check(f'L10 라이브 진입 {slug}', False, repr(e)[:150])
        c2.close()
    b.close()

passed = sum(1 for r in R if r['ok']); total = len(R)
(QA / 'results-live-hub-v19.json').write_text(json.dumps({
    'live_index_sha256': li_h, 'local_index_sha256': loh,
    'live_sw_sha256': li_s, 'local_sw_sha256': lsh,
    'passed': passed, 'total': total, 'results': R,
}, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'\nLIVE SUMMARY {passed}/{total} PASS')
