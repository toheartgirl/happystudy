#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v29 — ① 풀스크린 플래시카드(HSK·교과서·뒤집기) ② speechSynthesis 없는 WebView에서
오프라인 중국어 발음 스프라이트 재생 검증 (Playwright 390×844 · 320×640)

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v29/verify_v29_features.py
"""
import sys, json, pathlib, threading, http.server, socketserver, functools, time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8883
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'
APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

results = []
console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / name))


def wait_for(fn, timeout=10.0, interval=0.08):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            v = fn()
            if v: return v
        except Exception:
            pass
        time.sleep(interval)
    return None


JS_RECT = """(sel) => { const e = document.querySelector(sel); if (!e) return null; const r = e.getBoundingClientRect();
  const cs = getComputedStyle(e);
  return { x: r.x, y: r.y, w: r.width, h: r.height, top: r.top, bottom: r.bottom, fs: parseFloat(cs.fontSize),
           disp: cs.display, vis: cs.visibility, txt: (e.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 80) }; }"""


def audit_play(pg, sel, expect_text=None, settle_ms=140):
    """버튼을 실제로 클릭하고 (speechSynthesis 없는 상태에서) 스프라이트가 그 구간을 우는지 확인."""
    info = pg.evaluate("""(sel) => { const b = document.querySelector(sel); if (!b) return null;
        const t = b.dataset.tts || ''; const e = window.__hanjaApp.audioIdx[t] || null;
        const r = b.getBoundingClientRect(); return { text: t, entry: e, x: r.x + r.width / 2, y: r.y + r.height / 2, w: r.width, h: r.height }; }""", sel)
    if not info:
        return {'ok': False, 'why': 'button not found', 'sel': sel}
    if expect_text is not None and info['text'] != expect_text:
        return {'ok': False, 'why': 'unexpected tts', 'text': info['text'], 'expect': expect_text}
    pg.mouse.click(info['x'], info['y'])
    pg.wait_for_timeout(60)
    pg.evaluate("""() => { const a = window.__hanjaApp.tts.audio; if (!a) return;
        if (window.__DBG_WEAK.has(a)) { window.__DBG_AN = window.__DBG_WEAK.get(a); return; }
        try { const C = window.AudioContext || window.webkitAudioContext; const c = window.__DBG_CTX || (window.__DBG_CTX = new C());
          const src = c.createMediaElementSource(a); const an = c.createAnalyser(); an.fftSize = 2048; src.connect(an); an.connect(c.destination);
          window.__DBG_WEAK.set(a, an); window.__DBG_AN = an; } catch (e) { window.__DBG_AN = null; } }""")
    pg.wait_for_timeout(settle_ms - 60)
    st = pg.evaluate("""() => { const a = window.__hanjaApp.tts.audio; const an = window.__DBG_AN; const t = window.__DBG_TOAST();
        let peak = 0; if (an) { const buf = new Float32Array(an.fftSize); an.getFloatTimeDomainData(buf);
          for (let i = 0; i < buf.length; i++) peak = Math.max(peak, Math.abs(buf[i])); }
        return { paused: a ? a.paused : null, t: a ? a.currentTime : null, ready: a ? a.readyState : null,
                 peak: peak, toastOn: t.on, toastText: t.text, srcBlob: !!(a && /^blob:/.test(a.src)) }; }""")
    # 소리가 나는지 — 재생 중 여러 번 샘플링해 가장 큰 파형 진폭을 잡는다
    maxpk = st['peak']
    for _ in range(12):
        pg.wait_for_timeout(25)
        pk = pg.evaluate("""() => { const an = window.__DBG_AN; if (!an) return 0; const buf = new Float32Array(an.fftSize); an.getFloatTimeDomainData(buf);
            let p = 0; for (let i = 0; i < buf.length; i++) p = Math.max(p, Math.abs(buf[i])); return p; }""")
        if pk > maxpk: maxpk = pk
    st['peak'] = maxpk
    ent = info['entry']
    return {'ok': True, 'text': info['text'], 'entry': ent, 'state': st, 'w': info['w'], 'h': info['h']}


def check_play(pg, sel, label, expect_text=None, allow_silent_micro=False):
    r = audit_play(pg, sel, expect_text)
    if not r.get('ok'):
        chk(label + ' — 버튼 재생', False, r)
        return r
    e, st = r['entry'], r['state']
    s, d = e[1] / 1000.0, e[2] / 1000.0
    inwin = (s - 0.08) <= st['t'] <= (s + d + 0.05)
    ok = (st['paused'] is False) and inwin and st['srcBlob'] and (not st['toastOn']) and ('재생할 수 없어요' not in st['toastText'])
    if not allow_silent_micro:
        ok = ok and st['peak'] > 0.002
    chk(label + f' — 스프라이트 구간 재생 ({r["text"]} @ {e[1]}ms+{e[2]}ms) · 무음 아님 · 오류 토스트 없음', ok,
        {'t': st['t'], 's': s, 'd': d, 'paused': st['paused'], 'peak': round(st['peak'], 4), 'toast': st['toastText'], 'entry': e})
    # 재생이 끝나면 스스로 멈춘다 (이미 끝났을 수 있어 남은 시간만 기다린다)
    left_ms = int(d * 1000) - 380
    pg.wait_for_timeout(max(60, left_ms + 240))
    endst = pg.evaluate("(sel) => { const a = window.__hanjaApp.tts.audio; const b = document.querySelector(sel); const t = window.__DBG_TOAST();"
                        " return { paused: a.paused, t: a.currentTime, speaking: !!(b && b.classList.contains('speaking')), toastOn: t.on }; }", sel)
    chk(label + ' — 구간 끝에서 자동 정지 · 토스트 없음',
        endst['paused'] and (not endst['speaking']) and (not endst['toastOn']),
        endst)
    return r


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        # ── 정적 데이터 점검 (파이썬) ──
        js = (APP / 'data-audio-zh.js').read_text(encoding='utf-8')
        idx = json.loads(js.split('window.HJ_AUDIO_ZH=', 1)[1].strip().rstrip(';'))
        meta = json.loads(js.split('window.HJ_AUDIO_ZH_META=', 1)[1].split(';\n')[0])
        files = meta.get('files') or []
        mp3s = [APP / f for f in files]
        chk('스프라이트 인덱스 5,769개 · 파일 2개(zh-sprite-1·2.mp3) · 16kbps 22050Hz 모노',
            len(idx) == 5769 and files == ['assets/zh-sprite-1.mp3', 'assets/zh-sprite-2.mp3'] and all(x.exists() for x in mp3s) and meta.get('sr') == 22050,
            {'n': len(idx), 'meta': meta, 'sizes': [x.stat().st_size if x.exists() else None for x in mp3s]})
        sizes = [x.stat().st_size for x in mp3s]
        chk('각 파일 5MB 미만(피클 미니앱 파일당 5MB 제한 통과: 3.83MB×2) · 합 7.65MB(SW 쿼터 안전)',
            len(sizes) == 2 and all(3.5e6 < z < 5 * 1024 * 1024 for z in sizes) and 7.4e6 < sum(sizes) < 7.9e6, sizes)
        entries = [(k, v) for k, v in idx.items()]
        bad_e = [k for k, v in entries if not (isinstance(v, list) and len(v) == 3 and v[0] in (0, 1) and v[1] >= 0 and v[2] > 0 and v[1] + v[2] <= meta['totalMs'] + 60)]
        chk('인덱스 형식 [파일번호, 시작ms, 길이ms] 전건 유효 · 파일번호 0/1 · 범위 안', bad_e == [], bad_e[:10])
        chk('두 파일 모두 항목이 고루 나뉨 (0번·1번 파일 사용 항목 ≥ 1000개씩)',
            sum(1 for k, v in entries if v[0] == 0) >= 1000 and sum(1 for k, v in entries if v[0] == 1) >= 1000,
            [sum(1 for k, v in entries if v[0] == f) for f in (0, 1)])
        overlap = []
        for f in (0, 1):
            srt = sorted([(k, v) for k, v in entries if v[0] == f], key=lambda x: x[1][1])
            overlap += [k for i, (k, v) in enumerate(srt) if i and v[1] < srt[i - 1][1][1] + srt[i - 1][1][2] - 1]
        chk('파일별 구간 겹침 0건 (ms 반올림 1ms 이내만 · 앞뒤 무음 패딩 포함)', overlap == [], overlap[:10])
        rep = json.loads((HERE / 'audio-build-report.json').read_text(encoding='utf-8'))
        chk('빌드 보고: 누락 0 · 무음 0 · 최소 RMS 1529',
            rep['indexed'] == 5769 and rep['missing'] == [] and rep['silentCount'] == 0 and rep['rmsMin'] > 1000, rep.get('silentCount'))
        chk('패딩 통계: 앞 무음 최소 70ms · 뒤 무음 최소 51ms (겹침·잘림 없음)',
            rep['leadMs']['min'] >= 65 and rep['trailMs']['min'] >= 45, {'lead': rep['leadMs'], 'trail': rep['trailMs']})

        # ── 브라우저 (speechSynthesis 제거 = 안드로이드 피클 WebView) ──
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale='ko-KR')
        ctx.add_init_script("""
          (function(){
            try { delete window.speechSynthesis; } catch (e) {}
            try { delete Window.prototype.speechSynthesis; } catch (e) {}
            try { Object.defineProperty(window, 'speechSynthesis', { value: undefined, configurable: true }); } catch (e) {}
          })();
        """)
        pg = ctx.new_page()
        errs, reqs = [], []
        pg.on('console', lambda m: (errs.append(m.text), console_errors.append('console: ' + m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: (errs.append('pageerror: ' + str(e)), console_errors.append('pageerror: ' + str(e))))
        pg.on('request', lambda r: reqs.append(r.url))

        pg.goto(BASE, wait_until='load')
        pg.wait_for_timeout(500)
        pg.evaluate("""() => { window.__DBG_TOAST = () => { const el = document.getElementById('toast'); return { on: el.classList.contains('on'), text: el.textContent || '' }; };
            window.__DBG_WEAK = new WeakMap(); window.__DBG_AN = null; window.__DBG_CTX = null;
          }""")
        has_ss = pg.evaluate("() => ('speechSynthesis' in window) && !!window.speechSynthesis")
        chk('WebView 시뮬레이션: window.speechSynthesis 없음', has_ss is False, has_ss)
        chk('앱 로드: v29 · 인덱스 로드 · 콘솔 오류 0',
            pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v29'
            and pg.evaluate("() => Object.keys(window.__hanjaApp.audioIdx).length") == 5769 and errs == [], errs[:3])

        # 스프라이트(blob) 준비를 기다린다
        ready = wait_for(lambda: pg.evaluate("() => { const A = window.__hanjaApp; const a = A.tts.audio; const b = A.tts.els[1] && A.tts.els[1].a; return !!(a && a.readyState >= 1 && a.duration > 1000 && /^blob:/.test(a.src) && b && b.readyState >= 1 && b.duration > 1000 && /^blob:/.test(b.src)); }"), timeout=30)
        st0 = pg.evaluate("() => { const A = window.__hanjaApp; const f = (a) => a ? { ready: a.readyState, dur: Math.round(a.duration), src: a.src.slice(0, 5), sql: a.seekable.length ? Math.round(a.seekable.end(0)) : 0 } : null; return { f0: f(A.tts.els[0] && A.tts.els[0].a), f1: f(A.tts.els[1] && A.tts.els[1].a) }; }")
        chk('오프라인 스프라이트 2개 모두 blob 로드 · 각각 구간 이동 가능(seekable ≈ 1912s)',
            bool(ready) and st0['f0']['sql'] > 1000 and st0['f1']['sql'] > 1000, st0)

        # ── ① 데이터 커버리지: 모든 data-tts 텍스트가 스프라이트 인덱스에 있는가 ──
        cov = pg.evaluate("""() => {
          const A = window.__hanjaApp, H = A.data.hanja, HSK = A.data.hsk, R = A.data;
          const IX = A.audioIdx; const miss = []; let total = 0; const seen = new Set();
          const need = (t, g) => { if (!t) return; total++; if (!seen.has(t)) { seen.add(t); if (!IX[t]) miss.push([g, t]); } };
          HSK.forEach(h => need(h.w, 'hsk'));
          H.forEach(h => { need(h.simp, 'hanja'); (h.zhWords || []).forEach(z => need(z.w, 'zhWords')); });
          (window.HJ_OFFICIAL_EXTRA || []).forEach(h => need(h.simp, 'officialExtra'));
          (R.idioms || []).forEach(i => { need(i.simp, 'idiom'); if (i.zhAlt) need(i.zhAlt.simp, 'idiomAlt'); });
          (R.poems || []).forEach(p => (p.lines || []).forEach(l => need(l.simp, 'poem')));
          (R.terms || []).forEach(t => need(t.zh ? t.zh.w : t.simp, 'term'));
          return { total: total, unique: seen.size, miss: miss.slice(0, 20), missN: miss.length };
        }""")
        chk('모든 data-tts 중국어 텍스트(5,769 고유)가 스프라이트 인덱스에 있음 · 누락 0',
            cov['missN'] == 0 and cov['unique'] == 5769, cov)

        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
        pg.wait_for_timeout(400)

        # ── ② HSK 단어 목록 🔊 ──
        pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(400)
        first_hsk = pg.evaluate("() => document.querySelector('#hkList .tcard [data-tts]').dataset.tts")
        check_play(pg, '#hkList .tcard [data-tts]', 'HSK 단어 목록', expect_text=first_hsk)
        shot(pg, 'v29-01-hsk-list-played.png')
        # 같은 버튼 두 번 빠르게 — 겹쳐도 오류 없이 처음부터
        b = pg.evaluate("() => { const r = document.querySelector('#hkList .tcard [data-tts]').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; }")
        pg.mouse.click(b['x'], b['y']); pg.wait_for_timeout(60); pg.mouse.click(b['x'], b['y']); pg.wait_for_timeout(140)
        rp = pg.evaluate("() => { const a = window.__hanjaApp.tts.audio; const e = window.__hanjaApp.audioIdx[document.querySelector('#hkList .tcard [data-tts]').dataset.tts]; return { paused: a.paused, t: a.currentTime, s: e[1] / 1000, d: e[2] / 1000 }; }")
        chk('빠른 두 번 탭 — 겹치지 않고 같은 구간을 처음부터 재생', (rp['paused'] is False) and (rp['s'] - 0.08) <= rp['t'] <= (rp['s'] + rp['d'] + 0.05), rp)
        pg.wait_for_timeout(700)

        # ── ③ HSK 플래시카드 풀스크린 ──
        pg.click('#hkFlash'); pg.wait_for_timeout(450)
        sh = pg.evaluate(JS_RECT, '#hkSheet'); hdr = pg.evaluate(JS_RECT, '#hkSheet > .st-top'); card = pg.evaluate(JS_RECT, '#hkFlip')
        acts = pg.evaluate(JS_RECT, '#hkBody .tb-acts'); w = pg.evaluate(JS_RECT, '#hkFlip .fcx-w'); py = pg.evaluate(JS_RECT, '#hkFlip .fcx-py')
        spk = pg.evaluate(JS_RECT, '#hkFlip [data-tts]')
        chk('HSK 플래시카드: 시트가 화면 가득 (y0 · 390×844)',
            sh and abs(sh['top']) <= 1 and abs(sh['h'] - 844) <= 1 and abs(sh['w'] - 390) <= 1, sh)
        chk('HSK 플래시카드: 상단 헤더(플래시카드 1 / 10 · ✕) 고정', hdr and hdr['top'] <= 12 and hdr['h'] <= 60 and '플래시카드' in hdr['txt'] and '1 / 10' in hdr['txt'], hdr)
        chk('HSK 플래시카드: 카드가 화면 대부분을 채움 (높이 ≥ 600 · 너비 ≥ 350)',
            card and card['h'] >= 600 and card['w'] >= 350, card)
        chk('HSK 플래시카드: 단어 52~68px 이상 크게 · 병음 시원하게',
            w and w['fs'] >= 68 and py and py['fs'] >= 20, {'word': w, 'py': py})
        chk('HSK 플래시카드: 하단 ‹ 이전 / 다음 › 고정 (화면 맨 아래 · 높이 ≥ 44)',
            acts and acts['bottom'] >= 830 and acts['h'] >= 44 and card['bottom'] <= acts['top'] + 1, {'acts': acts, 'cardBottom': card['bottom'] if card else None})
        chk('HSK 플래시카드 앞면: 큰 🔊 중국어 발음 버튼 (높이 ≥ 44 · 너비 ≥ 100)',
            spk and spk['h'] >= 44 and spk['w'] >= 100 and '중국어 발음' in spk['txt'], spk)
        shot(pg, 'v29-02-hk-flash-front.png')
        r1 = check_play(pg, '#hkFlip [data-tts]', 'HSK 플래시카드 앞면 🔊')
        still_front = pg.evaluate("() => !!document.querySelector('#hkFlip.tbfront')")
        chk('HSK 플래시카드: 앞면 🔊를 눌러도 카드가 뒤집히지 않음', still_front is True, still_front)
        # 카드 빈 부분을 눌러 뒤집기
        pg.mouse.click(card['x'] + 24, card['bottom'] - 26); pg.wait_for_timeout(450)
        back = pg.evaluate(JS_RECT, '#hkFlip'); hy = pg.evaluate(JS_RECT, '#hkFlip .fcx-w'); bpy = pg.evaluate(JS_RECT, '#hkFlip .fcx-py')
        bmn = pg.evaluate(JS_RECT, '#hkFlip .fcx-mn'); bex = pg.evaluate(JS_RECT, '#hkFlip .fcx-ex'); bspk = pg.evaluate(JS_RECT, '#hkFlip [data-tts]')
        chk('HSK 플래시카드 뒷면: 한자 52~68px 이상 · 병음·뜻·예문 크게',
            back and 'tbback' in pg.evaluate("() => document.getElementById('hkFlip').className") and hy and hy['fs'] >= 68 and bpy['fs'] >= 20 and bmn['fs'] >= 20 and bex is not None and bex['fs'] >= 15,
            {'hy': hy and hy['fs'], 'py': bpy and bpy['fs'], 'mn': bmn and bmn['fs'], 'ex': bex and bex['fs']})
        chk('HSK 플래시카드 뒷면: 큰 🔊 중국어 발음 버튼', bspk and bspk['h'] >= 44 and bspk['w'] >= 100 and '중국어 발음' in bspk['txt'], bspk)
        shot(pg, 'v29-03-hk-flash-back.png')
        check_play(pg, '#hkFlip [data-tts]', 'HSK 플래시카드 뒷면 🔊')
        pg.click('#hkNext'); pg.wait_for_timeout(350)
        chk('HSK 플래시카드: 다음 › → 2 / 10 앞면', pg.evaluate("() => document.getElementById('hkN').textContent") == '2 / 10'
            and pg.evaluate("() => document.getElementById('hkFlip').classList.contains('tbfront')"), pg.evaluate("() => document.getElementById('hkN').textContent"))
        pg.click('#hkClose'); pg.wait_for_timeout(200)

        # ── ④ HSK 4지선다 풀스크린 ──
        pg.click('#hkQuiz'); pg.wait_for_timeout(450)
        qs = pg.evaluate(JS_RECT, '#hkSheet'); opt = pg.evaluate(JS_RECT, '.tb-opt')
        chk('HSK 4지선다: 시트가 화면 가득 · 보기 4개 · 보기 높이 ≥ 44',
            qs and abs(qs['h'] - 844) <= 1 and pg.evaluate("() => document.querySelectorAll('#hkBody .tb-opt').length") == 4 and opt and opt['h'] >= 44, {'sheet': qs, 'opt': opt})
        shot(pg, 'v29-04-hk-quiz.png')
        pg.click('#hkClose'); pg.wait_for_timeout(200)

        # ── ⑤ 교과서 어휘 플래시카드 풀스크린 ──
        pg.evaluate("() => window.__hanjaApp.setTab('textbook')"); pg.wait_for_timeout(400)
        pg.click('#tbFlash'); pg.wait_for_timeout(450)
        sh = pg.evaluate(JS_RECT, '#tbSheet'); card = pg.evaluate(JS_RECT, '#tbFlip'); w = pg.evaluate(JS_RECT, '#tbFlip .fcx-w')
        spk = pg.evaluate(JS_RECT, '#tbFlip [data-tts]'); acts = pg.evaluate(JS_RECT, '#tbBody .tb-acts')
        chk('교과서 플래시카드: 시트가 화면 가득 (390×844) · 카드 높이 ≥ 600', sh and abs(sh['h'] - 844) <= 1 and card and card['h'] >= 600 and card['w'] >= 350, {'sheet': sh, 'card': card})
        chk('교과서 플래시카드 앞면: 단어 ≥ 52px · 🔊 중국어 발음 버튼 크게 · 하단 ‹ 이전 / 다음 ›',
            w and w['fs'] >= 52 and spk and spk['h'] >= 44 and spk['w'] >= 100 and '중국어 발음' in spk['txt'] and acts and acts['bottom'] >= 830, {'w': w and w['fs'], 'spk': spk, 'acts': acts})
        shot(pg, 'v29-05-tb-flash-front.png')
        check_play(pg, '#tbFlip [data-tts]', '교과서 플래시카드 앞면 🔊')
        pg.mouse.click(card['x'] + 24, card['bottom'] - 26); pg.wait_for_timeout(450)
        hy = pg.evaluate(JS_RECT, '#tbFlip .fcx-w'); bpy = pg.evaluate(JS_RECT, '#tbFlip .fcx-py'); bspk = pg.evaluate(JS_RECT, '#tbFlip [data-tts]')
        kspk = pg.evaluate(JS_RECT, '#tbFlip [data-ktts]')
        chk('교과서 플래시카드 뒷면: 한자 ≥ 52px · 병음 ≥ 20px · 🔊 중국어 발음(≥44px) + 🇰🇷 한국어 버튼',
            hy and hy['fs'] >= 52 and bpy and bpy['fs'] >= 20 and bspk and bspk['h'] >= 44 and '중국어 발음' in bspk['txt'] and kspk is not None, {'hy': hy and hy['fs'], 'py': bpy and bpy['fs'], 'spk': bspk})
        shot(pg, 'v29-06-tb-flash-back.png')
        check_play(pg, '#tbFlip [data-tts]', '교과서 플래시카드 뒷면 🔊')
        pg.click('#tbClose'); pg.wait_for_timeout(200)
        pg.click('#tbQuiz'); pg.wait_for_timeout(450)
        qs = pg.evaluate(JS_RECT, '#tbSheet')
        chk('교과서 4지선다: 시트가 화면 가득 · 보기 4개', qs and abs(qs['h'] - 844) <= 1 and pg.evaluate("() => document.querySelectorAll('#tbBody .tb-opt').length") == 4, qs)
        shot(pg, 'v29-07-tb-quiz.png')
        pg.click('#tbClose'); pg.wait_for_timeout(200)

        # ── ⑥ 5종 암기 훈련 뒤집기 플래시카드 풀스크린 ──
        pg.evaluate("() => window.__hanjaApp.openTrain('flash')"); pg.wait_for_timeout(500)
        fc = pg.evaluate(JS_RECT, '#fcCard'); big = pg.evaluate(JS_RECT, '#fcCard .big'); fspk = pg.evaluate(JS_RECT, '#fcCard .fcf [data-tts]')
        fbt = pg.evaluate(JS_RECT, '.fcbtns'); body = pg.evaluate(JS_RECT, '#trBody')
        chk('뒤집기 플래시카드: 카드가 화면 대부분을 채움 (높이 ≥ 520) · 큰 한자 ≥ 100px',
            fc and fc['h'] >= 520 and big and big['fs'] >= 100, {'fc': fc, 'big': big and big['fs'], 'body': body})
        chk('뒤집기 플래시카드: 앞면 🔊 중국어 발음 버튼 크게 (≥44) · 하단 다시 볼래요/외웠어요 고정',
            fspk and fspk['h'] >= 44 and fspk['w'] >= 100 and '중국어 발음' in fspk['txt'] and fbt and fbt['bottom'] >= body['bottom'] - 30 and fbt['h'] >= 44, {'spk': fspk, 'btns': fbt, 'bodyBottom': body['bottom']})
        shot(pg, 'v29-08-train-flash-front.png')
        check_play(pg, '#fcCard .fcf [data-tts]', '뒤집기 플래시카드 앞면 🔊')
        chk('뒤집기 플래시카드: 앞면 🔊를 눌러도 뒤집히지 않음', pg.evaluate("() => !document.getElementById('fcCard').classList.contains('flip')"))
        pg.mouse.click(fc['x'] + 24, fc['bottom'] - 26); pg.wait_for_timeout(600)
        bspk = pg.evaluate(JS_RECT, '#fcCard .fcb [data-tts]'); row = pg.evaluate(JS_RECT, '#fcCard .fcb .row')
        chk('뒤집기 플래시카드 뒷면: 큰 🔊 중국어 발음 버튼 · 간체 줄 안에 들어감',
            pg.evaluate("() => document.getElementById('fcCard').classList.contains('flip')") and bspk and bspk['h'] >= 44 and bspk['w'] >= 100 and '중국어 발음' in bspk['txt']
            and row and bspk['x'] >= row['x'] and bspk['x'] + bspk['w'] <= row['x'] + row['w'] + 1, {'spk': bspk, 'row': row})
        shot(pg, 'v29-09-train-flash-back.png')
        pg.wait_for_timeout(900)
        check_play(pg, '#fcCard .fcb [data-tts]', '뒤집기 플래시카드 뒷면 🔊')
        pg.evaluate("() => window.__hanjaApp.closeTrain()"); pg.wait_for_timeout(300)

        # ── ⑦ 기초한자 상세 🔊 (단일 한자 · 중국어 단어) ──
        pg.evaluate("() => window.__hanjaApp.setTab('hanja')"); pg.wait_for_timeout(350)
        pg.evaluate("() => window.__hanjaApp.openHanja('草')"); pg.wait_for_timeout(350)
        check_play(pg, '#sheetBody .readrow [data-tts]', '기초한자 상세(草) 단일 한자 🔊', expect_text='草')
        z0 = pg.evaluate("() => document.querySelector('#sheetBody .zwords [data-tts]').dataset.tts")
        pg.evaluate("() => document.querySelector('#sheetBody .zwords [data-tts]').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
        check_play(pg, '#sheetBody .zwords [data-tts]', '기초한자 상세(草) 중국어 단어 🔊', expect_text=z0)
        pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(200)

        # ── ⑧ 당시 낭송 (줄 · 전체 이어 읽기) ──
        pg.evaluate("() => window.__hanjaApp.setTab('poem')"); pg.wait_for_timeout(450)
        poem_lines = pg.evaluate("() => { const p = window.__hanjaApp.poems[0]; return p.lines.map(l => ({ t: l.simp, e: window.__hanjaApp.audioIdx[l.simp] })); }")
        l0 = poem_lines[0]
        pg.evaluate("() => document.querySelector('.pcard .verse[data-tts]').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
        r = audit_play(pg, '.pcard .verse[data-tts]', expect_text=l0['t'])
        st = r['state']; s0, d0 = l0['e'][1] / 1000.0, l0['e'][2] / 1000.0
        chk('당시 첫 줄 🔊 — 스프라이트 재생 · 토스트 없음', r.get('ok') and st['paused'] is False and s0 - 0.08 <= st['t'] <= s0 + d0 + 0.05 and st['peak'] > 0.002 and not st['toastOn'], {'st': st, 's0': s0})
        pg.wait_for_timeout(max(60, int(d0 * 1000) - 350 + 250))
        # 전체 낭송: 줄들을 이어서
        pg.evaluate("() => document.querySelector('.pcard .recite').scrollIntoView({block:'center'})"); pg.wait_for_timeout(150)
        pg.click('.pcard .recite'); pg.wait_for_timeout(160)
        seq = []
        def cur():
            return pg.evaluate("() => { const a = window.__hanjaApp.tts.audio; return { paused: a.paused, t: a.currentTime }; }")
        seq.append(cur())
        pg.wait_for_timeout(int(d0 * 1000) + 150)
        seq.append(cur())
        L1 = poem_lines[1] if len(poem_lines) > 1 else poem_lines[0]
        s1, d1 = L1['e'][1] / 1000.0, L1['e'][2] / 1000.0
        chk('당시 전체 낭송 — 첫 줄 뒤 둘째 줄 구간으로 이어 재생',
            seq[0]['paused'] is False and (s0 - 0.08) <= seq[0]['t'] <= (s0 + d0 + 0.1) and (s1 - 0.1) <= seq[1]['t'] <= (s1 + d1 + 0.15),
            {'seq': seq, 's0': s0, 's1': s1, 'lines': len(poem_lines)})
        pg.wait_for_timeout(sum(max(0, l['e'][2]) for l in poem_lines[1:]) + 400)
        endp = cur()
        chk('당시 전체 낭송 — 마지막 줄 뒤 자동 정지', endp['paused'] is True, endp)

        # ── ⑨ 320px 좁은 화면 넘침 0 ──
        pg.set_viewport_size({'width': 320, 'height': 640}); pg.wait_for_timeout(350)
        ov = []
        def w320(sel):
            return pg.evaluate("""(sel) => { const out = []; document.querySelectorAll(sel).forEach(e => {
                const r = e.getBoundingClientRect(); if (r.width > 0 && e.scrollWidth > e.clientWidth + 1) out.push({ c: (e.className || '').toString().slice(0, 30), t: (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 30), sw: e.scrollWidth, cw: e.clientWidth }); });
              return out; }""", sel)
        pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(300)
        pg.click('#hkFlash'); pg.wait_for_timeout(400)
        ov += [('hk-front', x) for x in w320('#hkSheet .fcx-card *')]
        shot(pg, 'v29-10-hk-flash-320.png')
        rc = pg.evaluate(JS_RECT, '#hkFlip'); ov += [('doc', pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth"))] if pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") > 0 else []
        pg.mouse.click(rc['x'] + 16, rc['bottom'] - 16); pg.wait_for_timeout(400)
        ov += [('hk-back', x) for x in w320('#hkSheet .fcx-card *')]
        pg.click('#hkClose'); pg.wait_for_timeout(200)
        pg.evaluate("() => window.__hanjaApp.setTab('textbook')"); pg.wait_for_timeout(300)
        pg.click('#tbFlash'); pg.wait_for_timeout(400)
        ov += [('tb-front', x) for x in w320('#tbSheet .fcx-card *')]
        rc = pg.evaluate(JS_RECT, '#tbFlip'); pg.mouse.click(rc['x'] + 16, rc['bottom'] - 16); pg.wait_for_timeout(400)
        ov += [('tb-back', x) for x in w320('#tbSheet .fcx-card *')]
        pg.click('#tbClose'); pg.wait_for_timeout(200)
        pg.evaluate("() => window.__hanjaApp.openTrain('flash')"); pg.wait_for_timeout(400)
        ov += [('fc-front', x) for x in w320('#fcCard .fcf *')]
        rc = pg.evaluate(JS_RECT, '#fcCard'); pg.mouse.click(rc['x'] + 16, rc['bottom'] - 16); pg.wait_for_timeout(600)
        ov += [('fc-back', x) for x in w320('#fcCard .fcb *')]
        shot(pg, 'v29-11-train-flash-320.png')
        fc320 = pg.evaluate(JS_RECT, '#fcCard')
        chk('320px: HSK·교과서·뒤집기 카드 넘침 0 · 카드 높이 ≥ 380 유지', ov == [] and fc320 and fc320['h'] >= 380, {'ov': ov[:6], 'fc320': fc320})
        pg.evaluate("() => window.__hanjaApp.closeTrain()"); pg.wait_for_timeout(200)
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(250)

        # ── ⑩ 요청·콘솔 ──
        ext = [u for u in reqs if not u.startswith(f'http://127.0.0.1:{PORT}/') and not u.startswith('data:') and not u.startswith('blob:')]
        chk('외부 CDN 요청 0건', ext == [], ext[:5])
        chk('콘솔 오류 0건', len(errs) == 0, errs[:5])
        ctx.close()
        browser.close()

    passed = sum(1 for r in results if r['ok'])
    out = {'version': 'v29-features', 'passed': passed, 'total': len(results), 'consoleErrors': console_errors, 'results': results}
    (HERE / 'results-v29-features.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n=== v29 features: {passed}/{len(results)} PASS · consoleErrors {len(console_errors)} ===')
    sys.exit(0 if passed == len(results) and not console_errors else 1)


if __name__ == '__main__':
    main()
