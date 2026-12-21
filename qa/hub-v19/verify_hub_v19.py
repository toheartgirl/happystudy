#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""해피스터디 허브 v19 검증 — 카드 최신화(한자 아지트 v35)·SW hub-v19·구 캐시 정리·오프라인·전 앱 진입·390×844/844×390·콘솔 오류 0."""
import http.server, socketserver, threading, functools, json, hashlib, pathlib, re, time
from playwright.sync_api import sync_playwright

ROOT = '/workspace/work'
PORT = 8795
BASE = f'http://127.0.0.1:{PORT}/happystudy/'
QA = pathlib.Path('/workspace/work/happystudy/qa/hub-v19')
SHOTS = QA / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
HUB = pathlib.Path('/workspace/work/happystudy')

RESULTS = []
def check(name, ok, detail=''):
    RESULTS.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    print(('PASS ' if ok else 'FAIL ') + name + ((' — ' + str(detail)) if detail else ''), flush=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

srv = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

html = (HUB / 'index.html').read_text(encoding='utf-8')
sw = (HUB / 'sw.js').read_text(encoding='utf-8')
hub_sha = hashlib.sha256((HUB / 'index.html').read_bytes()).hexdigest()
sw_sha = hashlib.sha256((HUB / 'sw.js').read_bytes()).hexdigest()

EXPECT_APPS = [
    ('cat-hangul/', '🐱 Cat Hangul · Learn Korean',
     '자모 40자 따라쓰기 · 단어 175 · 문장 48 · 받아쓰기 10 · 이야기 5편 · 퀴즈 4단계 · 약점 복습 · A4 연습지 PDF (English UI)'),
    ('korean-spelling/', '✍️ 한글 맞춤법 · 받아쓰기',
     '받아쓰기 140문장 · 맞춤법 퀴즈 264문제 · 공식집 64장 · 오답노트 · 약점 복습 · A4 받아쓰기 PDF'),
    ('cat-chess/', '♟️ 고양이 체스',
     '13품종 냥이 + 클래식 2종 · 13단계 도장깨기 · 킹냥이 스승님 분석 · 냥코치 전술·엔드게임 코칭 · 배움 교실(레슨 12단계 55스텝 · 전술 퍼즐 200 · 공부대전) · 친구 대전'),
    ('middle-korean/', '📖 중학 국어 · 언어영역',
     '1,050문항 · 개념 카드 46장 · 용어 112개 · 어휘 탭 · 관용 표현 50문항 · 고1 모의고사 · 실전 모의고사 45문항·80분'),
    ('hanja-chinese/', '📜 한자 · 사자성어 · 중국어',
     '한자 1,800자(8~3급) · HSK 3.0 1,000단어 · 교과 어휘 608 · 사자성어 100선(유의·반대말) · 활용 어휘 900개 · 혼동 한자 54쌍 비교 연계 · 약점 한자 집중 복습'),
    ('math-racing/', '🏎️ Math Drill Racing 100',
     '100문제를 달리며 푸는 암산 레이싱 · 문제 유형 14종 × 4단계 · 오개념 1:1 저격 진단 · 약점 리매치 20게이트 · 구몬식 A4 학습지 PDF'),
    ('history/', '🏛️ 역사 아지트',
     '한국사 64 · 세계사 56 사건 · 나란히 연표 · 3단계 난이도(초등~수능·한능검) · 사료 퀴즈 396문항 · 인물·유물·용어·사료 카드 178종 · 흐름 애니메이션 4편'),
    ('elementary/', '🏫 초등 공부방',
     '초1~초6 전과목 (2022 개정) · 초1·초2 국어·수학·통합교과 / 초3·초4 국어·수학·사회·과학·도덕·음악·미술·체육 / 초5·초6 실과 포함 9과목 · 187단원 개념 그림 카드 · 홈스쿨 활동 미션 · 수학 71단원 개념 애니메이션 · 과학 37장면 실험 애니메이션 · 읽기 지문 86편 · 비수학 문제은행 1만 문항 · 오개념 저격 · 약점 복습 · A4 학습지 PDF'),
]

# ---------- 정적 검사 ----------
check('S1 허브 index.html 존재·카드 8장', len(re.findall(r'<a class="card"', html)) == 8,
      f'{len(re.findall(r"<a class=\"card\"", html))}장 · sha256 {hub_sha[:16]}…')
check('S2 sw.js CACHE=hub-v19', "const CACHE = 'hub-v19';" in sw and 'hub-v18' not in sw, f'sha256 {sw_sha[:16]}…')
check('S3 SW 구 허브 캐시 정리 규칙(HUB_VER) 포함', "const HUB_VER = /^hub-v\\d+$/;" in sw and 'HUB_VER.test(k) && k !== CACHE' in sw)
links = re.findall(r'<a class="card" href="\./([^"]+)"', html)
check('S4 카드 링크 8개 순서 일치', links == [a[0] for a in EXPECT_APPS], links)
for href, _, _ in EXPECT_APPS:
    d = HUB / href.strip('/')
    ok = (d / 'index.html').is_file() and (d / 'icons' / 'icon-192.png').is_file() and (d / 'sw.js').is_file()
    check(f'S5 링크·아이콘·SW 존재 {href}', ok)
check('S6 보조 링크 존재(tester.html·privacy.html)', (HUB / 'math-racing/tester.html').is_file() and (HUB / 'privacy.html').is_file())
# 카드 문구를 HTML에서 직접 파싱해 기대값과 비교
blocks = re.findall(r'<a class="card" href="\./([^"]+)">.*?<strong>(.*?)</strong>\s*<em>(.*?)</em>', html, re.S)
got = {href: (title.strip(), re.sub(r'\s+', ' ', em).strip()) for href, title, em in blocks}
for href, title, em in EXPECT_APPS:
    gt, ge = got.get(href, ('', ''))
    check(f'S7 카드 문구 {href}', gt == title and ge == em, ('OK' if gt == title and ge == em else f'TITLE={gt!r} EM={ge!r}'))
check('S8 허브 HTML에 🧪 테스트 리모컨 없음', '🧪' not in html and 'hj-test-remote' not in html)

# ---------- Playwright ----------
LAYOUTS = [(390, 844, 2, '390x844'), (844, 390, 2, '844x390')]

def attach_errors(pg, bucket):
    pg.on('console', lambda m: bucket.append('console: ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: bucket.append('pageerror: ' + str(e)))

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # 1) 허브 390×844 + SW + 오프라인
    errs = []
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page(); attach_errors(pg, errs)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    cards = pg.locator('a.card').count()
    check('H1 허브 카드 8장 렌더(390×844)', cards == 8, cards)
    texts = pg.locator('a.card em').all_inner_texts()
    check('H2 한자 아지트 카드 v35 문구 표시', texts[4].strip() == EXPECT_APPS[4][2], texts[4][:80])
    check('H3 8장 카드 문구 전부 기대값 일치', all(t.strip() == EXPECT_APPS[i][2] for i, t in enumerate(texts)))
    ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
    check('H4 390×844 가로 넘침 0', ov['sw'] <= ov['iw'], ov)
    boxes_ok = pg.evaluate('''() => Array.from(document.querySelectorAll('a.card')).every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= window.innerWidth + 0.5; })''')
    check('H5 카드 박스 뷰포트 안', boxes_ok)
    pg.screenshot(path=str(SHOTS / 'hub-390x844.png'), full_page=True)

    # SW 등록·활성·캐시
    pg.evaluate('''() => navigator.serviceWorker.ready.then(() => true)''')
    pg.wait_for_timeout(500)
    sw_state = pg.evaluate('''async () => {
        const keys = await caches.keys();
        const c = await caches.open('hub-v19');
        const hit = await c.match('/happystudy/index.html');
        let text = hit ? await hit.text() : '';
        return { keys, has: !!hit, len: text.length,
                 hasNew: text.includes('혼동 한자 54쌍 비교 연계'),
                 hasOld: text.includes('사자성어 100선</em>'),
                 controller: !!navigator.serviceWorker.controller };
    }''')
    check('H6 SW 활성·hub-v19 캐시에 최신 index.html', sw_state['has'] and sw_state['hasNew'] and not sw_state['hasOld'], {k: sw_state[k] for k in ('keys','has','len','hasNew','hasOld','controller')})
    check('H7 신규 설치 캐시 키 = hub-v19만', sw_state['keys'] == ['hub-v19'], sw_state['keys'])

    # 오프라인 재열기
    ctx.set_offline(True)
    pg.reload(wait_until='load'); pg.wait_for_timeout(500)
    off_cards = pg.locator('a.card').count()
    off_text = pg.locator('a.card em').nth(4).inner_text()
    check('H8 오프라인 reload: 카드 8장·v35 문구', off_cards == 8 and '혼동 한자 54쌍 비교 연계' in off_text, f'cards={off_cards} text={off_text[:60]}')
    pg.screenshot(path=str(SHOTS / 'hub-390x844-offline.png'), full_page=True)
    ctx.set_offline(False)
    check('H9 허브 390×844 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # 2) 허브 844×390
    errs = []
    ctx = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2)
    pg = ctx.new_page(); attach_errors(pg, errs)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
    ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
    check('H10 허브 844×390 카드 8장·가로 넘침 0', pg.locator('a.card').count() == 8 and ov['sw'] <= ov['iw'], ov)
    pg.screenshot(path=str(SHOTS / 'hub-844x390.png'), full_page=True)
    check('H11 허브 844×390 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # 3) 업그레이드 시나리오: 옛 hub-v18(옛 카드)·cat-chess-v5 캐시가 있는 기기 → hub-v19로 갱신·정리·오프라인 최신
    errs = []
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page(); attach_errors(pg, errs)
    pg.goto(BASE + 'privacy.html', wait_until='load')
    pg.evaluate('''async () => {
        const old = await caches.open('hub-v18');
        await old.put('/happystudy/index.html', new Response('<html><body>STALE-HUB-V18 한자 1,800자(8~3급) · HSK 3.0 1,000단어 · 교과 어휘 608 · 사자성어 100선</body></html>', {headers:{'content-type':'text/html'}}));
        const old2 = await caches.open('hub-v17');
        await old2.put('/happystudy/index.html', new Response('<html><body>STALE-HUB-V17</body></html>', {headers:{'content-type':'text/html'}}));
        const leg = await caches.open('cat-chess-v5');
        await leg.put('/happystudy/x', new Response('legacy'));
        await caches.open('cat-chess-v48');
    }''')
    seeded = pg.evaluate('async () => await caches.keys()')
    check('H12 업그레이드 시드: hub-v17·v18·cat-chess-v5·v48 캐시', set(['hub-v18','hub-v17','cat-chess-v5','cat-chess-v48']).issubset(set(seeded)), seeded)
    pg.goto(BASE, wait_until='load')
    pg.evaluate('() => navigator.serviceWorker.ready.then(() => true)')
    pg.wait_for_timeout(900)
    after = pg.evaluate('''async () => {
        const keys = await caches.keys();
        const c = await caches.open('hub-v19');
        const hit = await c.match('/happystudy/index.html');
        const text = hit ? await hit.text() : '';
        return { keys, hasNew: text.includes('혼동 한자 54쌍 비교 연계') };
    }''')
    check('H13 업그레이드: hub-v17·v18·cat-chess-v5 삭제·hub-v19 유지·cat-chess-v48 보존',
          'hub-v19' in after['keys'] and 'cat-chess-v48' in after['keys'] and not ({'hub-v17','hub-v18','cat-chess-v5'} & set(after['keys'])) and after['hasNew'],
          after['keys'])
    ctx.set_offline(True)
    pg.reload(wait_until='load'); pg.wait_for_timeout(400)
    off_ok = pg.locator('a.card em').nth(4).inner_text()
    check('H14 업그레이드 뒤 오프라인 reload = 최신 허브(v35 문구)', pg.locator('a.card').count() == 8 and '혼동 한자 54쌍 비교 연계' in off_ok, off_ok[:50])
    ctx.set_offline(False)
    check('H15 업그레이드 시나리오 콘솔 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # 4) 각 앱 진입: 로컬 8종 × 2 레이아웃
    app_report = {}
    for href, title, _ in EXPECT_APPS:
        app = href.strip('/')
        app_report[app] = {}
        for w, h, dpr, label in LAYOUTS:
            errs = []
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
            pg = ctx.new_page(); attach_errors(pg, errs)
            try:
                pg.goto(BASE + href, wait_until='load', timeout=30000)
                pg.wait_for_timeout(1200)
                t = pg.title()
                t_ok = (t == title) or (re.sub(r'\s+', '', title.split(' ', 1)[1]) == re.sub(r'\s+', '', t))
                ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth, bw:document.body?document.body.scrollWidth:0, blen:(document.body?document.body.innerText.length:0)})')
                ok = (t_ok and ov['sw'] <= ov['iw'] + 1 and ov['blen'] > 0)
                check(f'A {app} {label} 진입·제목·가로 넘침 0·콘솔 오류 0', ok and len(errs) == 0,
                      f'title={t!r} sw={ov["sw"]} iw={ov["iw"]} bodyText={ov["blen"]} errs={errs[:2]}')
                pg.screenshot(path=str(SHOTS / f'app-{app}-{label}.png'))
                app_report[app][label] = {'title': t, 'scrollWidth': ov['sw'], 'innerWidth': ov['iw'], 'errs': errs[:3], 'textLen': ov['blen']}
            except Exception as e:
                check(f'A {app} {label} 진입', False, repr(e)[:200])
                app_report[app][label] = {'error': repr(e)[:200]}
            ctx.close()

    b.close()

srv.shutdown()
passed = sum(1 for r in RESULTS if r['ok'])
total = len(RESULTS)
(QA / 'results-hub-v19.json').write_text(json.dumps({
    'hub_index_sha256': hub_sha, 'hub_sw_sha256': sw_sha, 'passed': passed, 'total': total,
    'results': RESULTS, 'apps': app_report,
}, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'\nSUMMARY {passed}/{total} PASS')
