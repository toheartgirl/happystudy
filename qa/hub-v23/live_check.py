#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""해피스터디 허브 v23 라이브 확인 — 공개 Pages 허브·앱 파일 해시 일치, 카드 8장, SW hub-v23·전 앱 SW 등록·캐시, 오프라인, 390×844·1280×800, 콘솔/페이지 오류 0."""
import hashlib, json, pathlib, re, time, urllib.request, urllib.error
from playwright.sync_api import sync_playwright

BASE = 'https://toheartgirl.github.io/happystudy/'
QA = pathlib.Path('/workspace/work/happystudy/qa/hub-v23')
SHOTS = QA / 'shots'
HUB = pathlib.Path('/workspace/work/happystudy')
R = []

def check(name, ok, detail=''):
    R.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    print(('PASS ' if ok else 'FAIL ') + name + ((' — ' + str(detail)) if detail else ''), flush=True)

def fetch(url, tries=10, wait=4):
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url + ('&' if '?' in url else '?') + f'cb={time.time_ns()}', headers={'Cache-Control': 'no-cache'})
            return urllib.request.urlopen(req, timeout=30).read()
        except Exception as e:
            last = e; time.sleep(wait)
    raise last

EXPECT_APPS = [
    ('cat-hangul/', 'Cat Hangul · Learn Korean', 'cat-hangul-v11',
     '자모 40자 따라쓰기 · 단어 175 · 문장 48 · 받아쓰기 10 · 이야기 5편 · 퀴즈 4단계 · 약점 복습 · 정복률 보드(기본 자모·받침·어휘 175) · 발음 힌트 · A4 연습지 PDF (English UI)'),
    ('korean-spelling/', '한글 맞춤법 · 받아쓰기', 'korean-spelling-v15b',
     '받아쓰기 140문장 · 맞춤법 퀴즈 304문제(7갈래·외래어 40) · 공식집 64장 · 오답노트 · 약점 복습 · 유형별 정복률 보드 · 예쁜 글씨·캘리 교실 23종 글씨체(12칸 깍뚜기노트 따라쓰기) · A4 받아쓰기·오답 낱말·글씨체 교정 연습장 PDF'),
    ('cat-chess/', '고양이 체스', 'cat-chess-v49',
     '13품종 냥이 + 클래식 2종 · 13단계 도장깨기 · 킹냥이 스승님 분석 · 냥코치 전술·엔드게임 코칭 · 배움 교실(레슨 12단계 55스텝 · 전술 퍼즐 200 · 공부대전 · 명국 따라 두기 5선) · 기보(PGN) 복사 · 친구 대전'),
    ('middle-korean/', '중학 국어 · 언어영역', 'middle-korean-v32',
     '1,050문항 · 개념 카드 46장 · 용어 112개 · 어휘 탭 · 관용 표현 50문항 · 고1 모의고사 · 실전 모의고사 45문항·80분 · 갈래별 약점 집중 복습 · 개념 카드·용어 바로 연결 · A4 오답·핵심 개념 복습지 PDF'),
    ('hanja-chinese/', '한자·사자성어·중국어', 'hanja-chinese-v36',
     '한자 1,800자(8~3급) · HSK 3.0 1,000단어 · 교과 어휘 608 · 사자성어 100선(유의·반대말) · 활용 어휘 900개 · 혼동 한자 54쌍 비교 연계 · 약점 한자 집중 복습 · 급수별 정복률 보드 · A4 한자 쓰기·복습지 PDF'),
    ('math-racing/', 'Math Drill Racing 100', 'math-racing-v48',
     '100문제를 달리며 푸는 암산 레이싱 · 문제 유형 14종 × 4단계 · 오개념 1:1 저격 진단 · 약점 리매치 20게이트 · 단원별 약점 누적 보드 · 자유연습(FREE ∞) · 구몬식 A4 학습지 PDF'),
    ('history/', '역사 아지트', 'history-v6',
     '한국사 64 · 세계사 56 사건 · 나란히 연표 · 3단계 난이도(초등~수능·한능검) · 사료 퀴즈 396문항 · 인물·유물·용어·사료 카드 178종 · 흐름 애니메이션 4편 · 약점 집중 복습 · 같은 시대 비교 · 시대별 정복률 보드 · 연표↔도감·퀴즈 연결 · A4 요약 PDF'),
    ('elementary/', '초등 공부방', 'elementary-v22',
     '초1~초6 전과목 (2022 개정) · 초1·초2 국어·수학·통합교과 / 초3·초4 국어·수학·사회·과학·도덕·음악·미술·체육 / 초5·초6 실과 포함 9과목 · 학년·학기·과목별 정복률 보드(252단원) · 187단원 개념 그림 카드 · 홈스쿨 활동 미션 · 수학 71단원 개념 애니메이션 · 과학 37장면 실험 애니메이션 · 읽기 지문 86편 · 비수학 문제은행 1만 문항 · 오개념 저격 · 약점 복습 · 구몬식 1일 1장 드릴·오답 복습지 A4 PDF'),
]

# ---------- 1) 공개 Pages 파일 해시 대조(배포 반영 대기 포함) ----------
lo = (HUB / 'index.html').read_bytes(); ls = (HUB / 'sw.js').read_bytes()
loh = hashlib.sha256(lo).hexdigest(); lsh = hashlib.sha256(ls).hexdigest()
deployed = False
for attempt in range(12):
    live_h = fetch(BASE + 'index.html', tries=3, wait=3)
    live_s = fetch(BASE + 'sw.js', tries=3, wait=3)
    if hashlib.sha256(live_h).hexdigest() == loh and hashlib.sha256(live_s).hexdigest() == lsh:
        deployed = True; break
    time.sleep(5)
li_h = hashlib.sha256(live_h).hexdigest(); li_s = hashlib.sha256(live_s).hexdigest()
check('L1 라이브 index.html = 로컬 해시(허브 v23)', li_h == loh, f'{li_h[:16]} / {len(live_h)}B')
check('L2 라이브 sw.js = 로컬 해시(hub-v23)', li_s == lsh and b"const CACHE = 'hub-v23';" in live_s, f'{li_s[:16]} / {len(live_s)}B')
live_txt = live_h.decode('utf-8')
check('L3 라이브 허브 HTML에 6장 최신 문구', all(k in live_txt for k in ['명국 따라 두기 5선', '갈래별 약점 집중 복습', '급수별 정복률 보드', '자유연습(FREE ∞)', '연표↔도감·퀴즈 연결', '학년·학기·과목별 정복률 보드(252단원)']))
check('L4 라이브 허브 HTML 공개본 🧪 0', '🧪' not in live_txt)

# 앱별 index.html·sw.js·manifest.webmanifest 해시 = 로컬
for href, _, cache, _ in EXPECT_APPS:
    app = href.strip('/')
    d = HUB / app
    for fn in ['index.html', 'sw.js', 'manifest.webmanifest']:
        local = (d / fn).read_bytes(); lh = hashlib.sha256(local).hexdigest()
        ok = False; detail = ''
        for _ in range(6):
            try:
                live = fetch(BASE + app + '/' + fn, tries=2, wait=2)
                oh = hashlib.sha256(live).hexdigest()
                if oh == lh:
                    ok = True; detail = f'{oh[:16]} / {len(live)}B'
                    break
                detail = f'live {oh[:16]} {len(live)}B != local {lh[:16]} {len(local)}B'
            except Exception as e:
                detail = repr(e)[:80]
            time.sleep(3)
        check(f'L5 해시 일치 {app}/{fn}', ok, detail)

class BrowserHolder:
    """동시 실행 중 다른 작업과 메모리를 다투면 Chromium 렌더러가 드물게 'Target crashed'로 죽는다 → 재기동 재시도."""
    def __init__(self, p):
        self.p = p; self.b = None
    def close(self):
        try:
            if self.b is not None: self.b.close()
        except Exception: pass
        self.b = None
    def launch(self, tries=8):
        ctx = None
        for i in range(tries):
            try:
                b = self.p.chromium.launch(args=['--no-sandbox'])
                c = b.new_context(); pg = c.new_page(); pg.goto('about:blank'); c.close()
                self.b = b; return b
            except Exception as e:
                print('LAUNCH RETRY', i, repr(e)[:90], flush=True); time.sleep(3)
        raise RuntimeError('chromium launch failed')
    def get(self):
        try:
            if self.b is not None and self.b.is_connected(): return self.b
        except Exception: pass
        return self.launch()
    def page(self, w, h, dpr=1, tries=8):
        for i in range(tries):
            ctx = None
            try:
                ctx = self.get().new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
                pg = ctx.new_page()
                return ctx, pg
            except Exception as e:
                print('PAGE RETRY', i, repr(e)[:90], flush=True)
                try:
                    if ctx is not None: ctx.close()
                except Exception: pass
                try:
                    if self.b is not None and not self.b.is_connected(): self.b = None
                except Exception: self.b = None
                time.sleep(3)
        raise RuntimeError('chromium page failed')

def attach(pg, bucket):
    pg.on('console', lambda m: bucket.append('console: ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: bucket.append('pageerror: ' + str(e)))

with sync_playwright() as p:
    H = BrowserHolder(p)

    # ---------- 2) 라이브 허브 390×844 + SW + 오프라인 ----------
    errs = []
    ctx, pg = H.page(390, 844, 1)
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.goto(BASE, wait_until='load', timeout=45000); pg.wait_for_timeout(900)
    texts = pg.locator('a.card em').all_inner_texts()
    check('L6 라이브 허브 카드 8장', pg.locator('a.card').count() == 8, pg.locator('a.card').count())
    norm = [re.sub(r'\s+', ' ', t).strip() for t in texts]
    bad = [i for i, t in enumerate(norm) if t != EXPECT_APPS[i][3]]
    check('L7 라이브 허브 8장 카드 문구 = 기대값', len(norm) == 8 and not bad, bad)
    ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
    check('L8 라이브 허브 390×844 가로 넘침 0', ov['sw'] <= ov['iw'], ov)
    pg.screenshot(path=str(SHOTS / 'live-hub-390x844.png'), full_page=True)

    pg.evaluate('() => navigator.serviceWorker.ready.then(() => true)')
    pg.wait_for_timeout(1200)
    st = pg.evaluate('''async () => {
        const keys = await caches.keys();
        const c = await caches.open('hub-v23');
        const hit = await c.match('/happystudy/index.html');
        const t = hit ? await hit.text() : '';
        return { keys, has: !!hit, hasNew: t.includes('자유연습(FREE ∞)') && t.includes('연표↔도감·퀴즈 연결'), controller: !!navigator.serviceWorker.controller };
    }''')
    check('L9 라이브 SW hub-v23 캐시·최신 index.html·컨트롤러', st['has'] and st['hasNew'] and st['controller'] and 'hub-v23' in st['keys'], st['keys'])
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=30000); pg.wait_for_timeout(600)
    off_txt = pg.locator('a.card em').nth(5).inner_text()
    check('L10 라이브 오프라인 reload = 카드 8장·v48 문구', pg.locator('a.card').count() == 8 and '자유연습(FREE ∞)' in off_txt, off_txt[:50])
    pg.screenshot(path=str(SHOTS / 'live-hub-390x844-offline.png'), full_page=True)
    ctx.set_offline(False)
    check('L11 라이브 허브 390×844 콘솔·페이지 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # ---------- 3) 라이브 허브 1280×800 ----------
    errs = []
    ctx, pg = H.page(1280, 800, 1)
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.goto(BASE, wait_until='load', timeout=45000); pg.wait_for_timeout(800)
    pc = pg.evaluate('''() => { const w = document.querySelector('.wrap').getBoundingClientRect();
        return {sw:document.documentElement.scrollWidth, iw:window.innerWidth, wrapW:w.width, wrapLeft:w.left, cards:document.querySelectorAll('a.card').length}; }''')
    check('L12 라이브 허브 1280×800 카드 8장·가로 넘침 0·중앙 560px', pc['sw'] <= pc['iw'] and pc['cards'] == 8 and abs(pc['wrapW'] - 560) < 1 and abs(pc['wrapLeft'] - 360) < 2, pc)
    pg.screenshot(path=str(SHOTS / 'live-hub-1280x800.png'), full_page=True)
    check('L13 라이브 허브 1280×800 콘솔·페이지 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # ---------- 4) 라이브 앱 8종 × 390×844: 진입·overflow·콘솔 0·SW 등록·캐시 ----------
    for href, title, cache, _ in EXPECT_APPS:
        app = href.strip('/')
        errs = []
        ctx, pg = H.page(390, 844, 1)
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        try:
            pg.goto(BASE + href, wait_until='load', timeout=60000); pg.wait_for_timeout(1200)
            t = pg.title()
            tok = (t == title) or (re.sub(r'\s+', '', t) == re.sub(r'\s+', '', title))
            ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth, blen:(document.body?document.body.innerText.length:0)})')
            # SW 등록·활성 (korean-spelling·elementary는 프리캐시가 커서 오래 걸릴 수 있음)
            swr = pg.evaluate("""async (ms) => {
                if (!('serviceWorker' in navigator)) return {ok:false, why:'no-api'};
                try {
                    const r = await Promise.race([navigator.serviceWorker.ready, new Promise(res=>setTimeout(()=>res(null), ms))]);
                    if (!r) return {ok:false, why:'timeout'};
                    const keys = await caches.keys();
                    return {ok:!!r.active, scope:r.scope, keys};
                } catch(e) { return {ok:false, err:String(e)}; }
            }""", 45000)
            check(f'L14 라이브 진입 {app} 390×844: 제목·가로 넘침 0·SW 등록·캐시 {cache}·콘솔/페이지 오류 0',
                  tok and ov['sw'] <= ov['iw'] + 1 and ov['blen'] > 0 and swr.get('ok') and cache in (swr.get('keys') or []) and len(errs) == 0,
                  f'title={t!r} sw={ov["sw"]} iw={ov["iw"]} sw_reg={swr.get("ok")} keys={swr.get("keys")} errs={errs[:2]}')
            pg.screenshot(path=str(SHOTS / f'live-app-{app}-390x844.png'))
        except Exception as e:
            check(f'L14 라이브 진입 {app}', False, repr(e)[:200])
        ctx.close()

    # ---------- 5) 라이브 앱 8종 × 1280×800: 진입·overflow·콘솔 0 ----------
    for href, title, cache, _ in EXPECT_APPS:
        app = href.strip('/')
        errs = []
        ctx, pg = H.page(1280, 800, 1)
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        try:
            pg.goto(BASE + href, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
            t = pg.title()
            tok = (t == title) or (re.sub(r'\s+', '', t) == re.sub(r'\s+', '', title))
            ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth, blen:(document.body?document.body.innerText.length:0)})')
            check(f'L15 라이브 진입 {app} 1280×800: 제목·가로 넘침 0·콘솔/페이지 오류 0',
                  tok and ov['sw'] <= ov['iw'] + 1 and ov['blen'] > 0 and len(errs) == 0,
                  f'title={t!r} sw={ov["sw"]} iw={ov["iw"]} errs={errs[:2]}')
            pg.screenshot(path=str(SHOTS / f'live-app-{app}-1280x800.png'))
        except Exception as e:
            check(f'L15 라이브 진입 {app} 1280×800', False, repr(e)[:200])
        ctx.close()

    # ---------- 6) 보조 페이지 라이브 ----------
    for slug, label in [('math-racing/tester.html', '테스터'), ('privacy.html', '개인정보'), ('grade2-math/', '초2 수학 이사'), ('grade2-study/', '초2 국어 이사')]:
        errs = []
        ctx, pg = H.page(390, 844, 1)
        pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        try:
            pg.goto(BASE + slug, wait_until='domcontentloaded', timeout=45000)
            pg.wait_for_timeout(2200)
            url = pg.url; t = pg.title()
            ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth, blen:(document.body?document.body.innerText.length:0)})')
            if slug.startswith('grade2-'):
                ok = '/elementary/' in url and t == '초등 공부방'
            else:
                ok = ov['sw'] <= ov['iw'] + 1 and ov['blen'] > 0
            check(f'L16 라이브 보조 {slug} ({label})', ok and len(errs) == 0, f'url={url[:70]} title={t!r} errs={errs[:2]}')
            pg.screenshot(path=str(SHOTS / f'live-page-{slug.replace("/", "-")}.png'))
        except Exception as e:
            check(f'L16 라이브 보조 {slug}', False, repr(e)[:200])
        ctx.close()

    H.close()

passed = sum(1 for r in R if r['ok']); total = len(R)
(QA / 'results-live-hub-v23.json').write_text(json.dumps({
    'live_index_sha256': li_h, 'local_index_sha256': loh,
    'live_sw_sha256': li_s, 'local_sw_sha256': lsh,
    'passed': passed, 'total': total, 'results': R,
}, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'\nLIVE SUMMARY {passed}/{total} PASS')
