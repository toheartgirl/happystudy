#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""해피스터디 허브 v23 통합 검증 — 카드 최신화(v49/v32/v36/v48/v1.5/v22)·SW hub-v23·구 캐시 정리·오프라인·전 앱 진입·390×844/1280×800·콘솔/페이지 오류 0·SW 등록."""
import http.server, socketserver, threading, functools, json, hashlib, pathlib, re, time
from playwright.sync_api import sync_playwright

ROOT = '/workspace/work'
PORT = 8796
BASE = f'http://127.0.0.1:{PORT}/happystudy/'
QA = pathlib.Path('/workspace/work/happystudy/qa/hub-v23')
SHOTS = QA / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
HUB = pathlib.Path('/workspace/work/happystudy')

RESULTS = []
def check(name, ok, detail=''):
    RESULTS.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
    print(('PASS ' if ok else 'FAIL ') + name + ((' — ' + str(detail)) if detail else ''), flush=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    timeout = 15
    def log_message(self, *a): pass

class Srv(socketserver.TCPServer):
    # 고정 스레드 풀(24) — 컨텍스트를 여러 개 돌려도 서버 스레드가 고갈되지 않는다
    allow_reuse_address = True
    request_queue_size = 256
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        from concurrent.futures import ThreadPoolExecutor
        self._pool = ThreadPoolExecutor(max_workers=24)
    def process_request(self, request, client_address):
        self._pool.submit(self._handle, request, client_address)
    def _handle(self, request, client_address):
        try:
            self.finish_request(request, client_address)
        except Exception:
            self.handle_error(request, client_address)
        finally:
            self.shutdown_request(request)

srv = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

html = (HUB / 'index.html').read_text(encoding='utf-8')
sw = (HUB / 'sw.js').read_text(encoding='utf-8')
hub_sha = hashlib.sha256((HUB / 'index.html').read_bytes()).hexdigest()
sw_sha = hashlib.sha256((HUB / 'sw.js').read_bytes()).hexdigest()

# 카드 기대값(2026-12-22 허브 v23)
EXPECT_APPS = [
    ('cat-hangul/', '🐱 Cat Hangul · Learn Korean', 'Cat Hangul · Learn Korean',
     '자모 40자 따라쓰기 · 단어 175 · 문장 48 · 받아쓰기 10 · 이야기 5편 · 퀴즈 4단계 · 약점 복습 · 정복률 보드(기본 자모·받침·어휘 175) · 발음 힌트 · A4 연습지 PDF (English UI)',
     'cat-hangul-v11'),
    ('korean-spelling/', '✍️ 한글 맞춤법 · 받아쓰기', '한글 맞춤법 · 받아쓰기',
     '받아쓰기 140문장 · 맞춤법 퀴즈 304문제(7갈래·외래어 40) · 공식집 64장 · 오답노트 · 약점 복습 · 유형별 정복률 보드 · 예쁜 글씨·캘리 교실 23종 글씨체(12칸 깍뚜기노트 따라쓰기) · A4 받아쓰기·오답 낱말·글씨체 교정 연습장 PDF',
     'korean-spelling-v15b'),
    ('cat-chess/', '♟️ 고양이 체스', '고양이 체스',
     '13품종 냥이 + 클래식 2종 · 13단계 도장깨기 · 킹냥이 스승님 분석 · 냥코치 전술·엔드게임 코칭 · 배움 교실(레슨 12단계 55스텝 · 전술 퍼즐 200 · 공부대전 · 명국 따라 두기 5선) · 기보(PGN) 복사 · 친구 대전',
     'cat-chess-v49'),
    ('middle-korean/', '📖 중학 국어 · 언어영역', '중학 국어 · 언어영역',
     '1,050문항 · 개념 카드 46장 · 용어 112개 · 어휘 탭 · 관용 표현 50문항 · 고1 모의고사 · 실전 모의고사 45문항·80분 · 갈래별 약점 집중 복습 · 개념 카드·용어 바로 연결 · A4 오답·핵심 개념 복습지 PDF',
     'middle-korean-v32'),
    ('hanja-chinese/', '📜 한자 · 사자성어 · 중국어', '한자·사자성어·중국어',
     '한자 1,800자(8~3급) · HSK 3.0 1,000단어 · 교과 어휘 608 · 사자성어 100선(유의·반대말) · 활용 어휘 900개 · 혼동 한자 54쌍 비교 연계 · 약점 한자 집중 복습 · 급수별 정복률 보드 · A4 한자 쓰기·복습지 PDF',
     'hanja-chinese-v36'),
    ('math-racing/', '🏎️ Math Drill Racing 100', 'Math Drill Racing 100',
     '100문제를 달리며 푸는 암산 레이싱 · 문제 유형 14종 × 4단계 · 오개념 1:1 저격 진단 · 약점 리매치 20게이트 · 단원별 약점 누적 보드 · 자유연습(FREE ∞) · 구몬식 A4 학습지 PDF',
     'math-racing-v48'),
    ('history/', '🏛️ 역사 아지트', '역사 아지트',
     '한국사 64 · 세계사 56 사건 · 나란히 연표 · 3단계 난이도(초등~수능·한능검) · 사료 퀴즈 396문항 · 인물·유물·용어·사료 카드 178종 · 흐름 애니메이션 4편 · 약점 집중 복습 · 같은 시대 비교 · 시대별 정복률 보드 · 연표↔도감·퀴즈 연결 · A4 요약 PDF',
     'history-v6'),
    ('elementary/', '🏫 초등 공부방', '초등 공부방',
     '초1~초6 전과목 (2022 개정) · 초1·초2 국어·수학·통합교과 / 초3·초4 국어·수학·사회·과학·도덕·음악·미술·체육 / 초5·초6 실과 포함 9과목 · 학년·학기·과목별 정복률 보드(252단원) · 187단원 개념 그림 카드 · 홈스쿨 활동 미션 · 수학 71단원 개념 애니메이션 · 과학 37장면 실험 애니메이션 · 읽기 지문 86편 · 비수학 문제은행 1만 문항 · 오개념 저격 · 약점 복습 · 구몬식 1일 1장 드릴·오답 복습지 A4 PDF',
     'elementary-v22'),
]

# ---------- 정적 검사 ----------
check('S1 허브 index.html 존재·카드 8장', len(re.findall(r'<a class="card"', html)) == 8,
      f'{len(re.findall(r"<a class=\"card\"", html))}장 · sha256 {hub_sha[:16]}…')
check('S2 sw.js CACHE=hub-v23', "const CACHE = 'hub-v23';" in sw and 'hub-v22' not in sw, f'sha256 {sw_sha[:16]}…')
check('S3 SW 구 허브 캐시 정리 규칙(HUB_VER) 포함', "const HUB_VER = /^hub-v\\d+$/;" in sw and 'HUB_VER.test(k) && k !== CACHE' in sw)
links = re.findall(r'<a class="card" href="\./([^"]+)"', html)
check('S4 카드 링크 8개 순서 일치', links == [a[0] for a in EXPECT_APPS], links)
for href, _, _, _, _ in EXPECT_APPS:
    d = HUB / href.strip('/')
    ok = (d / 'index.html').is_file() and (d / 'icons' / 'icon-192.png').is_file() and (d / 'sw.js').is_file() and (d / 'manifest.webmanifest').is_file()
    check(f'S5 링크·아이콘·SW·매니페스트 존재 {href}', ok)
check('S6 보조 링크 존재(tester.html·privacy.html)', (HUB / 'math-racing/tester.html').is_file() and (HUB / 'privacy.html').is_file())
blocks = re.findall(r'<a class="card" href="\./([^"]+)">.*?<strong>(.*?)</strong>\s*<em>(.*?)</em>', html, re.S)
got = {href: (title.strip(), re.sub(r'\s+', ' ', em).strip()) for href, title, em in blocks}
for href, title, _, em, _ in EXPECT_APPS:
    gt, ge = got.get(href, ('', ''))
    check(f'S7 카드 문구 {href}', gt == title and ge == em, ('OK' if gt == title and ge == em else f'TITLE={gt!r} EM={ge!r}'))
check('S8 허브 HTML에 🧪 테스트 리모컨 없음', '🧪' not in html and 'hj-test-remote' not in html)
# 각 앱 버전·SW 캐시·매니페스트 id
ids = []
for href, _, _, _, cache in EXPECT_APPS:
    d = HUB / href.strip('/')
    asw = (d / 'sw.js').read_text(encoding='utf-8')
    ok = (f"'{cache}'" in asw)
    check(f'S9 앱 SW 캐시 {cache}', ok)
    mf = json.loads((d / 'manifest.webmanifest').read_text(encoding='utf-8'))
    ids.append(mf.get('id'))
    check(f'S10 앱 매니페스트 id/scope {href}', mf.get('id') == f'/happystudy/{href}' and mf.get('scope') == f'/happystudy/{href}', mf.get('id'))
check('S11 앱 매니페스트 id 8개 모두 고유', len(set(ids)) == 8, ids)
# 허브 메타 설명에 8개 앱 이름 포함
md = re.search(r'<meta name="description" content="([^"]*)"', html)
md_txt = md.group(1) if md else ''
need = ['Cat Hangul', '한글 맞춤법', '고양이 체스', '중학 국어', '한자', 'Math Drill Racing 100', '초등 공부방', '역사 아지트']
check('S12 허브 메타 설명 8개 앱 포함', all(k in md_txt for k in need), md_txt[:100])

# ---------- Playwright ----------
LAYOUTS = [(390, 844, 2, '390x844'), (1280, 800, 1, '1280x800')]

def attach_errors(pg, bucket):
    pg.on('console', lambda m: bucket.append('console: ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: bucket.append('pageerror: ' + str(e)))

def sw_ready(pg, timeout=6000):
    return pg.evaluate("""async (ms) => {
        if (!('serviceWorker' in navigator)) return {ok:false, why:'no-api'};
        try {
            const r = await Promise.race([
                navigator.serviceWorker.ready,
                new Promise(res => setTimeout(() => res(null), ms))
            ]);
            if (!r) return {ok:false, why:'timeout'};
            return {ok:!!r.active, scope:r.scope, active:!!r.active, controller:!!navigator.serviceWorker.controller};
        } catch(e) { return {ok:false, err:String(e)}; }
    }""", timeout)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # 1) 허브 390×844 + SW + 오프라인
    errs = []
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page(); attach_errors(pg, errs)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    check('H1 허브 카드 8장 렌더(390×844)', pg.locator('a.card').count() == 8, pg.locator('a.card').count())
    texts = pg.locator('a.card em').all_inner_texts()
    check('H2 8장 카드 문구 전부 기대값 일치', all(re.sub(r'\s+', ' ', t).strip() == EXPECT_APPS[i][3] for i, t in enumerate(texts)),
          [t[:40] for t in texts if re.sub(r'\s+', ' ', t).strip() != EXPECT_APPS[texts.index(t)][3]][:2])
    ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
    check('H3 390×844 가로 넘침 0', ov['sw'] <= ov['iw'], ov)
    boxes_ok = pg.evaluate('''() => Array.from(document.querySelectorAll('a.card')).every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= window.innerWidth + 0.5; })''')
    check('H4 카드 박스 뷰포트 안', boxes_ok)
    pg.screenshot(path=str(SHOTS / 'hub-390x844.png'), full_page=True)

    sw_state = sw_ready(pg, 6000)
    check('H5 SW 등록·활성', sw_state.get('ok') and '/happystudy/' in (sw_state.get('scope') or ''), sw_state)
    pg.wait_for_timeout(700)
    sw_state2 = pg.evaluate('''async () => {
        const keys = await caches.keys();
        const c = await caches.open('hub-v23');
        const hit = await c.match('/happystudy/index.html');
        let text = hit ? await hit.text() : '';
        return { keys, has: !!hit, len: text.length,
                 hasNew: text.includes('자유연습(FREE ∞)') && text.includes('연표↔도감·퀴즈 연결'),
                 hasOld: text.includes('약점 리매치 20게이트 · 구몬식'),
                 controller: !!navigator.serviceWorker.controller };
    }''')
    check('H6 hub-v23 캐시에 최신 index.html', sw_state2['has'] and sw_state2['hasNew'] and not sw_state2['hasOld'], {k: sw_state2[k] for k in ('keys','has','len','hasNew','hasOld','controller')})
    check('H7 신규 설치 캐시 키 = hub-v23만', sw_state2['keys'] == ['hub-v23'], sw_state2['keys'])

    ctx.set_offline(True)
    pg.reload(wait_until='load'); pg.wait_for_timeout(500)
    off_cards = pg.locator('a.card').count()
    off_text = pg.locator('a.card em').nth(5).inner_text()
    check('H8 오프라인 reload: 카드 8장·v48 문구', off_cards == 8 and '자유연습(FREE ∞)' in off_text, f'cards={off_cards} text={off_text[:60]}')
    pg.screenshot(path=str(SHOTS / 'hub-390x844-offline.png'), full_page=True)
    ctx.set_offline(False)
    check('H9 허브 390×844 콘솔·페이지 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # 2) 허브 1280×800 (PC)
    errs = []
    ctx = b.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1)
    pg = ctx.new_page(); attach_errors(pg, errs)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    pc = pg.evaluate('''() => {
        const wrap = document.querySelector('.wrap').getBoundingClientRect();
        return {sw:document.documentElement.scrollWidth, iw:window.innerWidth, wrapW:wrap.width, wrapLeft:wrap.left,
                cards:Array.from(document.querySelectorAll('a.card')).map(e=>{const r=e.getBoundingClientRect(); return [r.left, r.right, r.top];})};
    }''')
    within = all(c[0] >= 0 and c[1] <= 1280 and c[0] >= pc['wrapLeft'] - 0.5 and c[1] <= pc['wrapLeft'] + pc['wrapW'] + 0.5 for c in pc['cards'])
    check('H10 허브 1280×800 카드 8장·가로 넘침 0·중앙 560px 카드 폭', pc['sw'] <= pc['iw'] and len(pc['cards']) == 8 and abs(pc['wrapW'] - 560) < 1 and abs(pc['wrapLeft'] - (1280 - 560) / 2) < 2 and within, pc)
    pg.screenshot(path=str(SHOTS / 'hub-1280x800.png'), full_page=True)
    check('H11 허브 1280×800 콘솔·페이지 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # 3) 업그레이드 시나리오: 옛 hub-v22(옛 카드)·hub-v21·cat-chess-v5 캐시 → hub-v23 갱신·정리·오프라인 최신
    errs = []
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page(); attach_errors(pg, errs)
    pg.goto(BASE + 'privacy.html', wait_until='load')
    pg.evaluate('''async () => {
        const old = await caches.open('hub-v22');
        await old.put('/happystudy/index.html', new Response('<html><body>STALE-HUB-V22 약점 리매치 20게이트 · 구몬식 A4 학습지 PDF</body></html>', {headers:{'content-type':'text/html'}}));
        const old2 = await caches.open('hub-v21');
        await old2.put('/happystudy/index.html', new Response('<html><body>STALE-HUB-V21</body></html>', {headers:{'content-type':'text/html'}}));
        const leg = await caches.open('cat-chess-v5');
        await leg.put('/happystudy/x', new Response('legacy'));
        await caches.open('cat-chess-v49');
    }''')
    seeded = pg.evaluate('async () => await caches.keys()')
    check('H12 업그레이드 시드: hub-v21·v22·cat-chess-v5·v49 캐시', set(['hub-v21','hub-v22','cat-chess-v5','cat-chess-v49']).issubset(set(seeded)), seeded)
    pg.goto(BASE, wait_until='load')
    pg.evaluate('() => navigator.serviceWorker.ready.then(() => true)')
    pg.wait_for_timeout(900)
    after = pg.evaluate('''async () => {
        const keys = await caches.keys();
        const c = await caches.open('hub-v23');
        const hit = await c.match('/happystudy/index.html');
        const text = hit ? await hit.text() : '';
        return { keys, hasNew: text.includes('자유연습(FREE ∞)') && text.includes('연표↔도감·퀴즈 연결') };
    }''')
    check('H13 업그레이드: hub-v21·v22·cat-chess-v5 삭제·hub-v23 유지·cat-chess-v49 보존',
          'hub-v23' in after['keys'] and 'cat-chess-v49' in after['keys'] and not ({'hub-v21','hub-v22','cat-chess-v5'} & set(after['keys'])) and after['hasNew'],
          after['keys'])
    ctx.set_offline(True)
    pg.reload(wait_until='load'); pg.wait_for_timeout(400)
    off_ok = pg.locator('a.card em').nth(5).inner_text()
    check('H14 업그레이드 뒤 오프라인 reload = 최신 허브(v48 문구)', pg.locator('a.card').count() == 8 and '자유연습(FREE ∞)' in off_ok, off_ok[:50])
    ctx.set_offline(False)
    check('H15 업그레이드 시나리오 콘솔·페이지 오류 0', len(errs) == 0, errs[:3])
    ctx.close()

    # 4) 각 앱 진입: 로컬 8종 × 2 레이아웃 + SW 등록
    app_report = {}
    for href, title, tmatch, _, cache in EXPECT_APPS:
        app = href.strip('/')
        app_report[app] = {}
        for w, h, dpr, label in LAYOUTS:
            errs = []
            ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr)
            pg = ctx.new_page(); attach_errors(pg, errs)
            try:
                pg.goto(BASE + href, wait_until='load', timeout=60000)
                pg.wait_for_timeout(1400)
                t = pg.title()
                t_ok = (t == tmatch) or (re.sub(r'\s+', '', tmatch) == re.sub(r'\s+', '', t))
                ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth, blen:(document.body?document.body.innerText.length:0)})')
                # korean-spelling·elementary는 https + /happystudy/ 경로에서만 SW를 등록하는 가드가 있다(로컬 http에서는 설계상 미등록 → 라이브 https에서 확인)
                https_only = app in ('korean-spelling', 'elementary')
                guard = ("location.protocol === 'https:'" in (HUB / app / 'index.html').read_text(encoding='utf-8')) if https_only else False
                swr = {'ok': False, 'why': 'https-guard'} if https_only else sw_ready(pg, 6000)
                sw_ok = (guard if https_only else bool(swr.get('ok')))
                ok = (t_ok and ov['sw'] <= ov['iw'] + 1 and ov['blen'] > 0 and sw_ok and len(errs) == 0)
                check(f'A {app} {label} 진입·제목·가로 넘침 0·SW({"https 전용 가드" if https_only else "등록"})·콘솔/페이지 오류 0', ok,
                      f'title={t!r} sw={ov["sw"]} iw={ov["iw"]} bodyText={ov["blen"]} sw_reg={sw_ok} errs={errs[:2]}')
                pg.screenshot(path=str(SHOTS / f'app-{app}-{label}.png'))
                app_report[app][label] = {'title': t, 'scrollWidth': ov['sw'], 'innerWidth': ov['iw'], 'errs': errs[:3], 'textLen': ov['blen'], 'sw': swr}
            except Exception as e:
                check(f'A {app} {label} 진입', False, repr(e)[:200])
                app_report[app][label] = {'error': repr(e)[:200]}
            ctx.close()

    # 5) 보조 페이지: tester.html · privacy.html · grade2 이사 페이지(리다이렉트)
    for slug, tmatch in [('math-racing/tester.html', 'Math Drill Racing 100'), ('privacy.html', None)]:
        errs = []
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
        pg = ctx.new_page(); attach_errors(pg, errs)
        try:
            pg.goto(BASE + slug, wait_until='load', timeout=30000); pg.wait_for_timeout(600)
            ov = pg.evaluate('({sw:document.documentElement.scrollWidth, iw:window.innerWidth, blen:(document.body?document.body.innerText.length:0)})')
            t = pg.title()
            tok = (tmatch is None) or (tmatch in t) or ('Racing' in t)
            check(f'P {slug} 로드·가로 넘침 0·콘솔/페이지 오류 0', ov['sw'] <= ov['iw'] + 1 and ov['blen'] > 0 and len(errs) == 0 and tok,
                  f'title={t!r} sw={ov["sw"]} errs={errs[:2]}')
            pg.screenshot(path=str(SHOTS / f'page-{slug.replace("/", "-")}.png'))
        except Exception as e:
            check(f'P {slug} 로드', False, repr(e)[:200])
        ctx.close()
    for slug in ['grade2-math/', 'grade2-study/']:
        errs = []
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
        pg = ctx.new_page(); attach_errors(pg, errs)
        try:
            pg.goto(BASE + slug, wait_until='domcontentloaded', timeout=30000)
            pg.wait_for_url('**/elementary/', timeout=15000)
            pg.wait_for_timeout(800)
            url = pg.url
            check(f'P {slug} → 초등 공부방 이동·콘솔/페이지 오류 0', '/elementary/' in url and len(errs) == 0, f'{url} errs={errs[:2]}')
        except Exception as e:
            import traceback; traceback.print_exc()
            check(f'P {slug} 이동', False, repr(e)[:200])
        ctx.close()

    b.close()

srv.shutdown()
passed = sum(1 for r in RESULTS if r['ok'])
total = len(RESULTS)
(QA / 'results-hub-v23.json').write_text(json.dumps({
    'hub_index_sha256': hub_sha, 'hub_sw_sha256': sw_sha, 'passed': passed, 'total': total,
    'results': RESULTS, 'apps': app_report,
}, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'\nSUMMARY {passed}/{total} PASS')
