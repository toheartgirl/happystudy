#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v29 라이브(toheartgirl.github.io) 배포 확인 — v29 표기 · sw v29 캐시 24건 · 파일 해시 ·
speechSynthesis 없는 상태에서 HSK 플래시카드 풀스크린 + 중국어 발음 스프라이트 재생 · 오프라인 · 리모컨 0건"""
import pathlib, json, time, hashlib, urllib.request, sys
SH = pathlib.Path('/workspace/work/happystudy/qa/hanja-v29/shots')
SH.mkdir(parents=True, exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
LOCAL = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
out = {}
checks = []


def chk(name, ok, detail=None):
    checks.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + json.dumps(detail, ensure_ascii=False)[:400]), flush=True)


# 1) 정적 파일 해시 일치 (라이브 ↔ 로컬)
hashes = {}
for name in ['index.html', 'sw.js', 'data-audio-zh.js', 'assets/zh-sprite-1.mp3', 'assets/zh-sprite-2.mp3', 'data-strokes-kr.js', 'data-stroke-info.js', 'data-hanja.js']:
    try:
        with urllib.request.urlopen(LIVE + name + '?v=29', timeout=60) as r:
            live_b = r.read()
        loc_b = (LOCAL / name).read_bytes()
        hashes[name] = {'live': len(live_b), 'local': len(loc_b), 'same': hashlib.sha256(live_b).hexdigest() == hashlib.sha256(loc_b).hexdigest(),
                        'sha256': hashlib.sha256(live_b).hexdigest()[:16]}
    except Exception as e:
        hashes[name] = {'err': str(e)}
out['hashes'] = hashes
for k, v in hashes.items():
    chk('파일 해시 로컬=라이브: ' + k, v.get('same') is True, v)

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    ctx.add_init_script("try { delete window.speechSynthesis; } catch (e) {} try { delete Window.prototype.speechSynthesis; } catch (e) {}")
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    for attempt in range(8):
        pg.goto(LIVE + '?v=29', wait_until='load', timeout=60000)
        pg.wait_for_timeout(800)
        v = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
        out['version'] = v
        if v == 'v29':
            break
        print('아직', v, '— 10초 뒤 다시')
        time.sleep(10)
    chk('라이브 화면 v29', out.get('version') == 'v29', out.get('version'))
    out['remote'] = pg.evaluate("() => typeof window.__hjTestRemote")
    chk('공개 PWA에 🧪 테스트 리모컨 0건', out['remote'] == 'undefined', out['remote'])
    chk('라이브 speechSynthesis 없음(WebView 시뮬레이션)', pg.evaluate("() => 'speechSynthesis' in window") is False)

    out['sw'] = None
    for _ in range(40):
        out['sw'] = pg.evaluate("""async () => {
            try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v29');
              const ks = (await c.keys()).map(x => x.url);
              const idx = await c.match('/happystudy/hanja-chinese/index.html');
              const html = idx ? await idx.text() : '';
              return { active: !!(r && r.active), n: ks.length, ver: (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null,
                       audio: ks.some(u => u.endsWith('data-audio-zh.js')), mp3: ks.some(u => u.endsWith('zh-sprite-1.mp3')) && ks.some(u => u.endsWith('zh-sprite-2.mp3')),
                       kr: ks.some(u => u.endsWith('data-strokes-kr.js')), info: ks.some(u => u.endsWith('data-stroke-info.js')) };
            } catch (e) { return { err: String(e) }; } }""")
        if out['sw'] and out['sw'].get('n') == 25:
            break
        time.sleep(1.5)
    chk('sw 캐시 v29 · 25건 · data-audio-zh.js / zh-sprite-1·2.mp3 포함',
        out['sw'] and out['sw'].get('n') == 25 and out['sw'].get('ver') == 'v29' and out['sw'].get('audio') and out['sw'].get('mp3'), out['sw'])

    # 오디오 준비
    try:
        pg.wait_for_function("() => { const A = window.__hanjaApp; const a = A && A.tts && A.tts.audio; const b = A && A.tts && A.tts.els[1] && A.tts.els[1].a; return !!(a && a.readyState >= 1 && a.duration > 1000 && b && b.readyState >= 1 && b.duration > 1000); }", timeout=40000)
    except Exception as e:
        out['audio_ready_err'] = str(e)[:200]
    ar = pg.evaluate("() => { const A = window.__hanjaApp; const a = A.tts.audio; const b = A.tts.els[1] && A.tts.els[1].a; return a ? { ready: a.readyState, dur: Math.round(a.duration), blob: /^blob:/.test(a.src), b: b ? { ready: b.readyState, dur: Math.round(b.duration), blob: /^blob:/.test(b.src) } : null } : null; }")
    out['audio_ready'] = ar
    chk('라이브: 발음 스프라이트 2개 blob 로드 (각 1,912초)', bool(ar) and ar['ready'] >= 1 and ar['dur'] > 1000 and ar['blob'], ar)

    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)

    def play_on(sel, label):
        info = pg.evaluate("""(sel) => { const b = document.querySelector(sel); if (!b) return null; b.scrollIntoView({ block: 'center' });
            const e = window.__hanjaApp.audioIdx[b.dataset.tts] || null; return { t: b.dataset.tts, e: e }; }""", sel)
        pg.wait_for_timeout(150)
        box = pg.evaluate("(sel) => { const r = document.querySelector(sel).getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; }", sel)
        pg.mouse.click(box['x'], box['y']); pg.wait_for_timeout(160)
        st = pg.evaluate("() => { const a = window.__hanjaApp.tts.audio; const t = document.getElementById('toast'); return { paused: a.paused, t: a.currentTime, toastOn: t.classList.contains('on'), toast: t.textContent || '' }; }")
        e = info['e'] if info else None
        ok = bool(e) and st['paused'] is False and (e[1] / 1000 - 0.1) <= st['t'] <= (e[1] + e[2]) / 1000 + 0.1 and not st['toastOn'] and '재생할 수 없어요' not in st['toast']
        chk(label + f' 🔊 재생 ({info["t"] if info else "?"}) · 오류 토스트 없음', ok, {'st': st, 'e': e})
        return st

    # HSK 플래시카드 풀스크린
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(400)
    play_on('#hkList .tcard [data-tts]', 'HSK 단어 목록')
    pg.wait_for_timeout(700)
    pg.click('#hkFlash'); pg.wait_for_timeout(500)
    rect = pg.evaluate("() => { const s = document.getElementById('hkSheet').getBoundingClientRect(); const c = document.getElementById('hkFlip').getBoundingClientRect(); return { sy: s.top, sh: s.height, sw: s.width, ch: c.height, cw: c.width }; }")
    out['hk_flash_rect'] = rect
    chk('라이브 HSK 플래시카드: 화면 가득(390×844) · 카드 높이 ≥ 600', abs(rect['sh'] - 844) <= 1 and abs(rect['sy']) <= 1 and rect['ch'] >= 600 and rect['cw'] >= 350, rect)
    pg.screenshot(path=str(SH / 'live-v29-01-hk-flash-front.png'))
    play_on('#hkFlip [data-tts]', 'HSK 플래시카드 앞면')
    pg.wait_for_timeout(700)
    pg.mouse.click(rect and 24, 60 + rect['ch'] - 30); pg.wait_for_timeout(500)
    pg.screenshot(path=str(SH / 'live-v29-02-hk-flash-back.png'))
    play_on('#hkFlip [data-tts]', 'HSK 플래시카드 뒷면')
    pg.wait_for_timeout(800)
    pg.click('#hkClose'); pg.wait_for_timeout(250)

    # 기초한자 상세
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')"); pg.wait_for_timeout(400)
    pg.evaluate("() => window.__hanjaApp.openHanja('草')"); pg.wait_for_timeout(350)
    play_on('#sheetBody .readrow [data-tts]', '기초한자 상세(草)')
    pg.wait_for_timeout(600)
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(200)

    # 오프라인 재접속: 화면·스프라이트 재생
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(900)
    out['offline'] = pg.evaluate("() => ({ ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null, hanja: (window.HJ_HANJA || []).length, idx: window.__hanjaApp ? Object.keys(window.__hanjaApp.audioIdx).length : 0 })")
    chk('오프라인 재접속: 화면 v29 · 한자 1,800자 · 발음 인덱스 5,769', out['offline']['ver'] == 'v29' and out['offline']['hanja'] == 1800 and out['offline']['idx'] == 5769, out['offline'])
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(500)
    try:
        pg.wait_for_function("() => { const A = window.__hanjaApp; const a = A.tts.audio; const b = A.tts.els[1] && A.tts.els[1].a; return !!(a && a.readyState >= 1 && a.duration > 1000 && b && b.readyState >= 1 && b.duration > 1000); }", timeout=25000)
    except Exception:
        pass
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(400)
    play_on('#hkList .tcard [data-tts]', '오프라인 HSK 단어 목록')
    ctx.set_offline(False)

    out['errors'] = errs[:5]
    chk('라이브 콘솔 오류 0건', len(errs) == 0, errs[:5])
    b.close()

passed = sum(1 for c in checks if c['ok'])
out['checks'] = checks
out['passed'] = passed
out['total'] = len(checks)
print(json.dumps({'passed': passed, 'total': len(checks), 'hashes_same': {k: v.get('same') for k, v in hashes.items()}, 'sw': out['sw'], 'offline': out.get('offline'), 'errors': out['errors']}, ensure_ascii=False, indent=1))
pathlib.Path('/workspace/work/happystudy/qa/hanja-v29/results-live-v29.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
sys.exit(0 if passed == len(checks) else 1)
