#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — 라이브 배포 확인 (해시·SW·v39 신규 품질 기능)
 실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v39/live_v39.py
"""
import hashlib, json, pathlib, time, urllib.request, sys

HERE = pathlib.Path(__file__).resolve().parent
SH = HERE / 'shots'; SH.mkdir(parents=True, exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
LOCAL = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
checks = []; out = {}


def chk(name, ok, detail=None):
    checks.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + json.dumps(detail, ensure_ascii=False)[:500]), flush=True)


def fetch(name):
    with urllib.request.urlopen(LIVE + name + '?t=' + str(int(time.time() * 1000)), timeout=60) as r:
        return r.read()


FILES = ['index.html', 'sw.js', 'data-deep.js', 'data-hanja.js', 'data-strokes-kr.js', 'data-stroke-info.js', 'data-hsk.js',
         'fonts/hanja-zh.woff2', 'fonts/hanja-zh.woff', 'assets/zh-chunk-01.mp3', 'assets/zh-chunk-24.mp3']
want = hashlib.sha256((LOCAL / 'index.html').read_bytes()).hexdigest()
for _ in range(60):
    try:
        if hashlib.sha256(fetch('index.html')).hexdigest() == want:
            break
    except Exception:
        pass
    print('Pages 배포 대기… 5초', flush=True)
    time.sleep(5)
hashes = {}
for name in FILES:
    try:
        lb = fetch(name); b = (LOCAL / name).read_bytes()
        hashes[name] = {'same': hashlib.sha256(lb).hexdigest() == hashlib.sha256(b).hexdigest(), 'len': len(lb), 'sha': hashlib.sha256(lb).hexdigest()[:16]}
    except Exception as e:
        hashes[name] = {'err': str(e)}
out['hashes'] = hashes
chk('라이브 해시 11파일 로컬=라이브', all(v.get('same') for v in hashes.values()), hashes)

from playwright.sync_api import sync_playwright  # noqa: E402

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--disable-dev-shm-usage'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    ver = None
    for _ in range(20):
        try:
            pg.goto(LIVE + '?t=' + str(int(time.time())), wait_until='load', timeout=60000)
        except Exception:
            pass
        pg.wait_for_timeout(900)
        ver = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
        if ver == 'v39':
            break
        pg.wait_for_timeout(5000)
    out['version'] = ver
    chk('라이브 화면 v39 · 공개 PWA 🧪 리모컨 0', ver == 'v39' and pg.evaluate("() => typeof window.__hjTestRemote") == 'undefined', ver)
    sw = pg.evaluate("""async () => { try { const r = await navigator.serviceWorker.ready; if (!r.active) return null;
        const ks = await caches.keys(); const c = await caches.open('hanja-chinese-v39'); const urls = (await c.keys()).map(x => x.url);
        const html = await (await c.match('./index.html')).text(); const m = html.match(/APP_VERSION = '([^']+)'/);
        return { keys: ks, n: urls.length, ver: m && m[1], deep: urls.some(u => u.includes('data-deep.js')), old: ks.filter(k => k.includes('hanja-chinese-') && k !== 'hanja-chinese-v39') }; } catch (e) { return { err: String(e) }; } }""")
    out['sw'] = sw
    chk('라이브 SW hanja-chinese-v39 · 프리캐시 49건 · data-deep 포함 · 구캐시 0', bool(sw) and sw.get('n') == 49 and sw.get('ver') == 'v39' and sw.get('deep') and not sw.get('old'), sw)

    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(450)
    A = pg.evaluate("""() => { const A = window.__hanjaApp, H = A.data.hanja, D = A.deep.hanja;
      const z = H.find(h => h.trad === '占'), c = H.find(h => h.trad === '陳');
      const keys = Object.keys(D), cur = keys.filter(k => D[k].cur === 1), auto = keys.filter(k => D[k].cur !== 1);
      let claims = 0, bad = 0;
      keys.forEach(k => { const o = D[k].o || '', h = H.find(x => x.trad === k); let i = 0;
        while ((i = o.indexOf('소리를 빌려온 ', i)) !== -1){ const m = o.slice(i + 7).match(/^(.+?)\\((.+)\\)/); if (!m){ bad++; break; } const e = m[2].trim().split(' ').pop(); claims++; if (e !== h.eum) bad++; i += 7; } });
      return { n: keys.length, cur: cur.length, auto: auto.length, zhan: A.hunEum(z), chen: A.hunEum(c), qing: D['請'].o, circled: keys.filter(k => /[①-⑩]/.test(D[k].c || '')).length, vague: auto.filter(k => /더 나눌 수 없는/.test(D[k].o)).length, claims, bad, jia: A.hunEum(H.find(h => h.trad === '家')), badStr: Object.keys(D).filter(k => /undefined|null/.test(D[k].o + D[k].t)).length }; }""")
    out['data'] = A
    chk('라이브 데이터: 1,800자 · 자동 1,500 · 사람 300 · 占/陳 훈 공백 수정 · 請 소리 青 · 분해 오류 0 · 빈약 문구 0 · 틀린 어원 0',
        A['n'] == 1800 and A['cur'] == 300 and A['auto'] == 1500 and A['zhan'] == '점령할 점' and A['chen'] == '베풀 진' and '소리를 빌려온 青(푸를 청)' in A['qing'] and A['circled'] == 0 and A['vague'] == 0 and A['claims'] >= 350 and A['bad'] == 0 and A['badStr'] == 0, A)

    # 오답 해설 카드 — 家 (390×844)
    pg.evaluate("() => window.__hanjaApp.startRound(['h::家::hun'], { weak: false })")
    pg.wait_for_timeout(400)
    pg.evaluate("() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct === 0 ? 1 : 0].click(); }")
    pg.wait_for_timeout(500)
    f = pg.evaluate("""() => { const fb = document.getElementById('qFb'); return { deep: !!fb.querySelector('.fbdeep'), text: fb.innerText, words: fb.querySelectorAll('.fdwords li').length,
        secs: [...fb.querySelectorAll('.fd-h')].map(x => x.innerText.trim()), over: fb.scrollWidth - fb.clientWidth, bodyOver: document.documentElement.scrollWidth - innerWidth }; }""")
    pg.screenshot(path=str(SH / 'live-v39-01-feedback-jia-390x844.png'))
    chk('라이브 家 오답 해설 카드: 기억 팁·부수 원리·자원 이야기·활용 어휘(뜻·예문 3) · 넘침 0',
        f['deep'] and '기억 팁' in f['text'] and '부수 원리' in f['text'] and '자원 이야기' in f['text'] and '활용 어휘' in f['text'] and f['words'] == 3 and '우리 가족' in f['text'] and "'집·지붕'과" in f['text'] and f['over'] <= 1 and f['bodyOver'] <= 1, f['secs'])

    # 자동 글자 請 + 사자성어
    pg.evaluate("() => window.__hanjaApp.startRound(['h::請::hun'], { weak: false })")
    pg.wait_for_timeout(380)
    pg.evaluate("() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct === 0 ? 1 : 0].click(); }")
    pg.wait_for_timeout(450)
    fq = pg.evaluate("""() => { const fb = document.getElementById('qFb'); return { text: fb.innerText, gp: fb.querySelectorAll('.fdgp').length, words: fb.querySelectorAll('.fdwords li').length }; }""")
    pg.screenshot(path=str(SH / 'live-v39-02-feedback-qing-390x844.png'))
    chk('라이브 請 오답 해설: 자원(소리 靑) · 부수 言=말·글·의논 · 활용 어휘 3낱말 글자 뜻 풀이',
        '소리를 빌려온 青(푸를 청)' in fq['text'] and '말·글·의논' in fq['text'] and fq['words'] == 3 and fq['gp'] >= 6 and '신청' in fq['text'], (fq['words'], fq['gp']))

    pg.evaluate("() => { window.__hanjaApp.quiz.mode = 'idiom'; window.__hanjaApp.startRound(['i::一石二鳥::idiom'], { weak: false }); }")
    pg.wait_for_timeout(380)
    pg.evaluate("() => { const Q = window.__hanjaApp.quiz, q = Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct === 0 ? 1 : 0].click(); }")
    pg.wait_for_timeout(500)
    fi = pg.evaluate("""() => { const fb = document.getElementById('qFb'); return { text: fb.innerText, ex: fb.querySelectorAll('.fd-ex').length, chars: fb.querySelectorAll('.fdch').length, ch: fb.querySelectorAll('.fdh, .fdch').length }; }""")
    pg.screenshot(path=str(SH / 'live-v39-03-feedback-idiom-390x844.png'))
    chk('라이브 사자성어 오답 해설: 글자 4 · 뜻풀이 · 구분 팁 · 유래 이야기·출처 · 예문 2 · 비슷한 말',
        fi['chars'] == 4 and '뜻풀이' in fi['text'] and '구분 팁' in fi['text'] and '유래 이야기' in fi['text'] and '출처' in fi['text'] and 'kill two birds' in fi['text'] and fi['ex'] == 2 and '비슷한 말' in fi['text'], (fi['chars'], fi['ex']))

    # 320×568 넘침·터치
    pg.set_viewport_size({'width': 320, 'height': 568}); pg.wait_for_timeout(350)
    o320 = pg.evaluate("() => ({ doc: document.documentElement.scrollWidth - innerWidth, fb: document.getElementById('qFb').scrollWidth - document.getElementById('qFb').clientWidth })")
    pg.screenshot(path=str(SH / 'live-v39-04-feedback-320x568.png'))
    chk('라이브 320×568 해설 카드 가로 넘침 0', o320['doc'] <= 1 and o320['fb'] <= 1, o320)
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(300)

    # 보드·상세 터치·대비
    ui = pg.evaluate("""() => { const A = window.__hanjaApp; A.setTab('board'); return new Promise(res => setTimeout(() => {
        const q = s => [...document.querySelectorAll(s)].map(e => e.getBoundingClientRect());
        const g = q('.bd-gacts button').map(r => r.height), a = q('.bd-acts button').map(r => r.height), p = q('.bd-pdfsrc button').map(r => r.height);
        const cs = getComputedStyle(document.documentElement);
        res({ gMin: Math.min(...g), aMin: Math.min(...a), pMin: Math.min(...p), ink3: cs.getPropertyValue('--ink-3').trim(), card: cs.getPropertyValue('--card').trim(), gold: cs.getPropertyValue('--gold').trim() }); }, 450)); }""")
    pg.screenshot(path=str(SH / 'live-v39-05-board-390x844.png'))
    def lum(h):
        h = h.lstrip('#'); r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
    def cr(a, b):
        x, y = sorted([lum(a), lum(b)], reverse=True); return (x + 0.05) / (y + 0.05)
    chk('라이브 보드 터치 44px+ · 대비 4.5:1+ (--ink-3·--gold)',
        ui['gMin'] >= 43.5 and ui['aMin'] >= 43.5 and ui['pMin'] >= 43.5 and cr(ui['ink3'], ui['card']) >= 4.5 and cr(ui['gold'], ui['card']) >= 4.5,
        {'ui': ui, 'ink3': round(cr(ui['ink3'], ui['card']), 2), 'gold': round(cr(ui['gold'], ui['card']), 2)})
    pg.evaluate("() => window.__hanjaApp.openHanja('請')"); pg.wait_for_timeout(450)
    sh = pg.evaluate("""() => { const b = document.getElementById('sheetBody'); const n = [...b.querySelectorAll('.sheet-top .navbtn, .sheet-top .x')].map(e => e.getBoundingClientRect().width);
        return { navMin: Math.min(...n), origin: (b.querySelector('.yorigin') || {}).innerText || '', tip: (b.querySelector('.ytip') || {}).innerText || '', over: document.getElementById('sheet').scrollWidth - document.getElementById('sheet').clientWidth }; }""")
    pg.screenshot(path=str(SH / 'live-v39-06-sheet-qing-390x844.png'))
    chk('라이브 請 상세 시트: 자원 이야기·연상 팁 · 이동/닫기 44px · 넘침 0', '소리를 빌려온 青(푸를 청)' in sh['origin'] and '청' in sh['tip'] and sh['navMin'] >= 43.5 and sh['over'] <= 1, sh)
    chk('라이브 콘솔 오류 0', len(errs) == 0, errs[-4:])
    b.close()

npass = sum(1 for c in checks if c['ok'])
print(f"\n=== 라이브 v39 품질 검증: {npass}/{len(checks)} PASS ===")
(HERE / 'results-live-v39-quality.json').write_text(json.dumps({'checks': checks, 'out': out, 'pass': npass, 'total': len(checks)}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if npass == len(checks) else 1)
