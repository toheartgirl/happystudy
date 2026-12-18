#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v30 라이브(toheartgirl.github.io) 배포 확인
 · v30 표기 · sw hanja-chinese-v30 캐시 48건(zh-chunk-01..24 · hanja-zh.woff2) · 파일 해시 로컬=라이브
 · speechSynthesis 없는 상태(WebView)에서 Web Audio 발음(假·放假·请假·鉴别) · 따라 쓰기 SVG 통일
 · 퀴즈 탭 모의고사 · 오프라인 재생 · 리모컨 0건
"""
import pathlib, json, time, hashlib, urllib.request, sys

HERE = pathlib.Path(__file__).resolve().parent
SH = HERE / 'shots'
SH.mkdir(parents=True, exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
LOCAL = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
out = {}
checks = []


def chk(name, ok, detail=None):
    checks.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + json.dumps(detail, ensure_ascii=False)[:400]), flush=True)


HASH_FILES = ['index.html', 'sw.js', 'data-audio-zh.js', 'data-hanja.js', 'data-strokes-kr.js', 'data-stroke-info.js',
              'fonts/hanja-zh.woff2', 'fonts/hanja-zh.woff', 'assets/zh-chunk-01.mp3', 'assets/zh-chunk-12.mp3', 'assets/zh-chunk-24.mp3']


def fetch_live(name):
    sep = '&' if '?' in name else '?'
    with urllib.request.urlopen(LIVE + name + sep + 't=' + str(int(time.time() * 1000)), timeout=60) as r:
        return r.read()


# Pages 배포가 끝날 때까지(최대 4분) 라이브 index.html 해시가 로컬과 같아질 때까지 기다린다
loc_index_sha = hashlib.sha256((LOCAL / 'index.html').read_bytes()).hexdigest()
for _ in range(48):
    try:
        if hashlib.sha256(fetch_live('index.html')).hexdigest() == loc_index_sha:
            break
    except Exception:
        pass
    print('Pages 배포 대기… 5초')
    time.sleep(5)
hashes = {}
for name in HASH_FILES:
    try:
        live_b = fetch_live(name)
        loc_b = (LOCAL / name).read_bytes()
        hashes[name] = {'live': len(live_b), 'local': len(loc_b),
                        'same': hashlib.sha256(live_b).hexdigest() == hashlib.sha256(loc_b).hexdigest(),
                        'sha256': hashlib.sha256(live_b).hexdigest()[:16]}
    except Exception as e:
        hashes[name] = {'err': str(e)}
out['hashes'] = hashes
for k, v in hashes.items():
    chk('파일 해시 로컬=라이브: ' + k, v.get('same') is True, v)
try:
    urllib.request.urlopen(LIVE + 'assets/zh-sprite-1.mp3', timeout=30)
    old_gone = False
except Exception as e:
    old_gone = '404' in str(e) or 'Not Found' in str(e)
chk('구 스프라이트 assets/zh-sprite-1.mp3 라이브에서 제거(404)', old_gone)

HOOK = r"""
(() => {
  window.__TTSDBG = { starts: [], peak: 0 };
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  const P = AC.prototype;
  const oCBS = P.createBufferSource;
  P.createBufferSource = function() {
    const src = oCBS.call(this); const ctx = this;
    if (!ctx.__an) { try { const an = ctx.createAnalyser(); an.fftSize = 2048; an.connect(ctx.destination); ctx.__an = an; window.__TTSDBG.an = an; window.__TTSDBG.ctx = ctx; } catch (e) {} }
    const oStart = src.start.bind(src);
    src.start = function(when, offset, dur) {
      window.__TTSDBG.starts.push({ when: when, offset: +(offset || 0).toFixed(3), dur: dur ? +dur.toFixed(3) : null, sr: ctx.sampleRate, state: ctx.state });
      try { if (ctx.__an) src.connect(ctx.__an); } catch (e) {}
      return oStart(when, offset, dur);
    };
    return src;
  };
})();
"""

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    ctx.add_init_script("try { delete window.speechSynthesis; } catch (e) {} try { delete Window.prototype.speechSynthesis; } catch (e) {}")
    ctx.add_init_script(HOOK)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    for attempt in range(10):
        try:
            pg.goto(LIVE + '?v=30', wait_until='load', timeout=60000)
        except Exception as e:
            print('goto retry', repr(e)[:120])
        pg.wait_for_timeout(900)
        v = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
        out['version'] = v
        if v == 'v30':
            break
        print('아직', v, '— 12초 뒤 다시')
        time.sleep(12)
    chk('라이브 화면 v30', out.get('version') == 'v30', out.get('version'))
    chk('공개 PWA에 🧪 테스트 리모컨 0건', pg.evaluate("() => typeof window.__hjTestRemote") == 'undefined')
    chk('라이브 speechSynthesis 없음(WebView 시뮬레이션)', pg.evaluate("() => 'speechSynthesis' in window") is False)

    out['sw'] = None
    for _ in range(40):
        out['sw'] = pg.evaluate("""async () => {
            try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v30');
              const ks = (await c.keys()).map(x => x.url);
              const idx = await c.match('/happystudy/hanja-chinese/index.html');
              const html = idx ? await idx.text() : '';
              return { active: !!(r && r.active), n: ks.length, ver: (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null,
                       audio: ks.some(u => u.endsWith('data-audio-zh.js')), chunk1: ks.some(u => u.endsWith('zh-chunk-01.mp3')), chunk24: ks.some(u => u.endsWith('zh-chunk-24.mp3')),
                       font: ks.some(u => u.endsWith('hanja-zh.woff2')), old: ks.some(u => u.includes('zh-sprite')) };
            } catch (e) { return { err: String(e) }; } }""")
        if out['sw'] and out['sw'].get('n') == 48:
            break
        time.sleep(1.5)
    chk('sw 캐시 v30 · 48건 · zh-chunk-01..24 · hanja-zh.woff2 · 구 zh-sprite 0',
        bool(out['sw']) and out['sw'].get('n') == 48 and out['sw'].get('ver') == 'v30' and out['sw'].get('audio') and out['sw'].get('chunk1') and out['sw'].get('chunk24') and out['sw'].get('font') and not out['sw'].get('old'), out['sw'])

    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)

    def tts_click(sel, word):
        pg.evaluate("() => { window.__TTSDBG.starts.length = 0; }")
        pg.click(sel)
        t0 = time.time()
        while time.time() - t0 < 6:
            if pg.evaluate("() => window.__TTSDBG.starts.length > 0"):
                break
            time.sleep(0.05)
        pk = pg.evaluate("""async () => { const an = window.__TTSDBG.an; if (!an) return -1; const buf = new Float32Array(an.fftSize); let pk = 0; const t0 = performance.now();
            while (performance.now() - t0 < 420) { an.getFloatTimeDomainData(buf); for (let i = 0; i < buf.length; i++) { const v = Math.abs(buf[i]); if (v > pk) pk = v; } await new Promise(r => requestAnimationFrame(r)); } return pk; }""")
        st = pg.evaluate("(w) => ({ st: window.__TTSDBG.starts.slice(-1)[0] || null, idx: window.__hanjaApp.audioIdx[w] || null })", word)
        return st, pk

    # 假 · 放假 · 请假
    pg.evaluate("() => window.__hanjaApp.openHanja('假')"); pg.wait_for_timeout(400)
    st, pk = tts_click('.readrow .spk', '假')
    chk('라이브 假 발음: Web Audio start(0, idx초, idx초) · 피크 > 0.03',
        bool(st['st']) and st['idx'] and abs(st['st']['offset'] - st['idx'][1] / 1000) < 0.01 and abs(st['st']['dur'] - st['idx'][2] / 1000) < 0.01 and pk > 0.03, (st, pk))
    pg.wait_for_timeout(500)
    for word, li in [('放假', 1), ('请假', 2)]:
        st, pk = tts_click(f'.zwords li:nth-child({li}) .spk', word)
        chk(f'라이브 {word} 발음: Web Audio · 피크 > 0.03', bool(st['st']) and st['idx'] and abs(st['st']['offset'] - st['idx'][1] / 1000) < 0.01 and pk > 0.03, (st, pk))
        pg.wait_for_timeout(450)
    shot = SH / 'live-v30-01-sheet-jia.png'
    pg.screenshot(path=str(shot))

    # 鑑 · 鉴别 (신규 간체 글꼴·zhWords·음원)
    pg.evaluate("() => window.__hanjaApp.openHanja('鑑')"); pg.wait_for_timeout(400)
    st, pk = tts_click('.zwords li:nth-child(1) .spk', '鉴别')
    jian = pg.evaluate("""() => { const ch = document.querySelector('.gbox.side .ch'); const zw = [...document.querySelectorAll('.zwords .zw')].map(e => e.innerText);
        return { ch: ch.innerText, lang: ch.getAttribute('lang'), zw: zw, ff: getComputedStyle(ch).fontFamily }; }""")
    chk('라이브 鑑 상세: 간체 鉴 lang=zh-CN · 중국어 글꼴 · 鉴别/借鉴 · 鉴别 발음 재생',
        jian['ch'] == '鉴' and jian['lang'] == 'zh-CN' and 'Noto Serif CJK SC' in jian['ff'] and jian['zw'] == ['鉴别', '借鉴']
        and bool(st['st']) and st['idx'] and abs(st['st']['offset'] - st['idx'][1] / 1000) < 0.01 and pk > 0.03, (jian, st, pk))
    pg.screenshot(path=str(SH / 'live-v30-02-sheet-jian.png'))
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(200)

    # R29-03: 飲·饮·飮 검색 → 飮 · HSK 饮 필순 리드에 13/12/7획 구분
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')"); pg.wait_for_timeout(250)
    r03live = {}
    for q in ['饮', '飲', '飮']:
        pg.fill('#hSearch', q); pg.wait_for_timeout(300)
        r03live[q] = pg.evaluate("() => [...document.querySelectorAll('#hGrid .hcard')].map(b => b.dataset.t)")
    pg.fill('#hSearch', ''); pg.wait_for_timeout(150)
    chk('라이브 R29-03 검색: 饮·飲 → 飮 카드만 · 飮 → 飮 포함(다른 단어 활용어와 함께)', r03live['饮'] == ['飮'] and r03live['飲'] == ['飮'] and '飮' in r03live['飮'], r03live)
    pg.evaluate("() => window.__hanjaApp.openHanja('飮')"); pg.wait_for_timeout(350)
    chk('라이브 R29-03 飮 상세: 간체 饮 · 중국어 활용 饮料/饮食', pg.evaluate("() => ({ ch: document.querySelector('.gbox.side .ch').innerText, zw: [...document.querySelectorAll('.zwords .zw')].map(e => e.innerText) })") == {'ch': '饮', 'zw': ['饮料', '饮食']})
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(300)
    pg.fill('#hkSearch', '饮料'); pg.wait_for_timeout(300)
    pg.click('#hkList [data-hkstroke]')
    t0 = time.time()
    while time.time() - t0 < 12:
        if pg.evaluate("() => !!document.querySelector('#hkList .hkso [data-hkbody] .so-stroke')"):
            break
        time.sleep(0.1)
    pg.click('#hkList .hkso-chips [data-hkch="饮"]'); pg.wait_for_timeout(700)
    dl = pg.evaluate("() => { const p = document.querySelector('#hkList .hkso [data-hkbody]'); return { lead: (p.querySelector('.so-lead') || {}).innerText.replace(/\\s+/g, ' '), note: (p.querySelector('.so-diff-n') || {}).innerText || '', n: p.querySelectorAll('.so-stroke').length }; }")
    chk('라이브 R29-03 HSK 饮 중국 획순: 饮 7획 · 한국 정자 飮 13획 · 중국 번체 飲 12획', dl['n'] == 7 and '중국 간체 饮 7획' in dl['lead'] and '한국 정자 飮 13획' in dl['lead'] and '중국 번체 飲 12획' in dl['lead'] and '와는' not in dl['note'], dl)
    pg.screenshot(path=str(SH / 'live-v30-05-drink-hsk.png'))
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')"); pg.wait_for_timeout(200)

    # 따라 쓰기 SVG 통일 (淚)
    pg.evaluate("() => window.__hanjaApp.openTrain('write')"); pg.wait_for_timeout(300)
    pg.evaluate("""() => { const A = window.__hanjaApp; const h = A.data.hanja.find(x => x.trad === '淚'); A.train.wr.deck = [h]; A.train.wr.i = 0; A.renderWrite(); }""")
    t0 = time.time()
    while time.time() - t0 < 12:
        if pg.evaluate("() => !!document.querySelector('.wrguide svg') && document.querySelectorAll('#wrSo .so-stroke').length > 0"):
            break
        time.sleep(0.1)
    w = pg.evaluate("""() => ({ g: [...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d')).length,
        same: JSON.stringify([...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d'))) === JSON.stringify([...document.querySelectorAll('#wrSo .so-stroke')].map(p => p.getAttribute('d'))) && JSON.stringify([...document.querySelectorAll('.wrtrue svg path')].map(p => p.getAttribute('d'))) === JSON.stringify([...document.querySelectorAll('#wrSo .so-stroke')].map(p => p.getAttribute('d'))),
        soHidden: document.getElementById('wrSo').hidden, n: document.querySelectorAll('#wrSo .so-stroke').length })""")
    chk('라이브 따라 쓰기 淚: 가이드=정답=애니메이션 SVG 경로 · #wrSo 자동 열림', w['same'] and w['g'] == w['n'] and w['n'] > 0 and not w['soHidden'], w)
    pg.screenshot(path=str(SH / 'live-v30-03-write-lei.png'))
    pg.evaluate("() => window.__hanjaApp.closeTrain()"); pg.wait_for_timeout(250)

    # 홈 칩 · 퀴즈 탭 모의고사
    pg.evaluate("() => window.__hanjaApp.setTab('home')"); pg.wait_for_timeout(300)
    chips = pg.evaluate("""() => { const f = (id) => { const e = document.getElementById(id); const r = e && e.getBoundingClientRect(); return e ? { t: e.innerText.trim(), vis: !!r && r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= innerHeight, x: Math.round(r.left), r: Math.round(r.right) } : null; };
        return { exam: f('homeExam'), write: f('homeWrite') }; }""")
    chk('라이브 홈: ✍️ 따라 쓰기 · 🏅 모의고사 칩 표시', chips['exam']['vis'] and chips['write']['vis'] and chips['write']['r'] <= 390 and chips['exam']['r'] <= 390, chips)
    pg.evaluate("() => document.querySelector('.hv-card.g4').click()"); pg.wait_for_timeout(400)
    quiz = pg.evaluate("() => ({ sub: document.querySelector('#page-quiz .thtext p').innerText, btn: document.getElementById('qExamMode').innerText.replace(/\\s+/g, ' '), vis: document.getElementById('qExamMode').getBoundingClientRect().height > 0 })")
    chk('라이브 퀴즈 탭: 부제목 실전 모의고사 · 🏅 실전 모의고사 버튼', '실전 모의고사' in quiz['sub'] and '실전 모의고사' in quiz['btn'] and quiz['vis'], quiz)
    pg.click('#qExamMode'); pg.wait_for_timeout(450)
    chk('라이브 퀴즈 탭 → 실전 모의고사 화면 진입', pg.evaluate("() => document.getElementById('train').classList.contains('on')"))
    pg.screenshot(path=str(SH / 'live-v30-04-quiz-exam.png'))
    pg.evaluate("() => window.__hanjaApp.closeTrain()"); pg.wait_for_timeout(250)

    # 오프라인 재접속: v30 + 발음 재생
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(900)
    out['offline'] = pg.evaluate("() => ({ ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null, hanja: (window.HJ_HANJA || []).length, idx: window.__hanjaApp ? Object.keys(window.__hanjaApp.audioIdx).length : 0 })")
    chk('오프라인 재접속: 화면 v30 · 한자 1,800자 · 발음 인덱스 5,888', out['offline']['ver'] == 'v30' and out['offline']['hanja'] == 1800 and out['offline']['idx'] == 5888, out['offline'])
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(500)
    pg.evaluate("() => window.__hanjaApp.openHanja('假')"); pg.wait_for_timeout(400)
    st, pk = tts_click('.readrow .spk', '假')
    chk('오프라인 假 발음 Web Audio 재생', bool(st['st']) and st['idx'] and abs(st['st']['offset'] - st['idx'][1] / 1000) < 0.01 and pk > 0.03, (st, pk))
    ctx.set_offline(False)

    out['errors'] = errs[:5]
    chk('라이브 콘솔 오류 0건', len(errs) == 0, errs[:5])
    b.close()

passed = sum(1 for c in checks if c['ok'])
out['checks'] = checks
out['passed'] = passed
out['total'] = len(checks)
(HERE / 'results-live-v30.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(f'\n=== live {passed}/{len(checks)} PASS ===')
if passed != len(checks):
    sys.exit(1)
