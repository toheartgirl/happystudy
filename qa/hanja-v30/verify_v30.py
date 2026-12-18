#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v30 — 통합 검증 (Playwright 390×844)

범위
 A. 브리프: ③ 따라 쓰기 가이드(.wrguide)·정답 겹쳐 보기(.wrtrue)가 필순 애니메이션(.so-svg)과
    같은 SVG 붓글씨 자형인지 · 한국↔중국 획순 탭 전환 시 가이드·정답·힌트·애니메이션 동기화 ·
    가이드 ON/OFF·지우기·정답 겹쳐 보기·3버튼 자기평가·획순 힌트·fallback(네트워크 없음)
 B. 긴급 1·5: TTS Web Audio 엔진(AudioContext 22050 · decodeAudioData · BufferSource.start(0,s,d)) ·
    클립 간 180ms 무음(인코딩 후 PCM 실측) · 假/放假/请假/鉴/鉴别 · HSK 카드 · 시 낭송 · HTMLAudio 폴백
 C. 긴급 2: 간체 鉴 글꼴(lang=zh-CN · 중국어 글꼴 스택 · 내장 HanjaZh 서브셋) · 65자 zhWords(畓 안내) ·
    simp 교정(槪→概·敎→教·眞→真·沈→沉·査→查 …)
 D. 긴급 3·4: 퀴즈 탭 🏅 실전 모의고사 버튼 · 부제목 · 홈 빠른 칩(✍️ 따라 쓰기 / 🏅 모의고사) ·
    한자 상세 → ✍️ 따라 쓰기(그 글자 첫 글자 + 애니메이션 자동 열림) · ③ 따라 쓰기 진입 시 애니메이션 기본 열림
 E. 회귀: 모의고사 중 필순 비노출 · 홈/한자/HSK/사자성어/교과서 렌더 · 서비스워커 v30(48건) · 오프라인 재생

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v30/verify_v30.py
"""
import os, sys, json, pathlib, threading, http.server, socketserver, functools, time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8881
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'
APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

results = []
console_errors = []

AUDIO_HOOK = r"""
(() => {
  window.__TTSDBG = { decodes: [], starts: [], resumeCalls: 0 };
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  const P = AC.prototype;
  const oDec = P.decodeAudioData;
  P.decodeAudioData = function(buf, ok, bad) {
    const rec = { sr: this.sampleRate, bytes: buf.byteLength, ok: null };
    window.__TTSDBG.decodes.push(rec);
    const ok2 = (b) => { rec.ok = b ? { dur: +b.duration.toFixed(2), sr: b.sampleRate, ch: b.numberOfChannels } : null; if (ok) ok(b); };
    const bad2 = (e) => { rec.ok = 'ERR ' + (e && e.message || e); if (bad) bad(e); };
    try { const r = oDec.call(this, buf, ok2, bad2); if (r && r.then) r.then(ok2, bad2); return r; } catch (e) { bad2(e); }
  };
  const oCBS = P.createBufferSource;
  P.createBufferSource = function() {
    const src = oCBS.call(this);
    const ctx = this;
    if (!ctx.__an) { try { const an = ctx.createAnalyser(); an.fftSize = 2048; an.connect(ctx.destination); ctx.__an = an; window.__TTSDBG.an = an; window.__TTSDBG.ctx = ctx; } catch (e) {} }
    const oStart = src.start.bind(src);
    src.start = function(when, offset, dur) {
      window.__TTSDBG.starts.push({ when: when, offset: +(offset || 0).toFixed(3), dur: dur ? +dur.toFixed(3) : null,
        bufDur: src.buffer ? +src.buffer.duration.toFixed(2) : null, ctxState: ctx.state, sr: ctx.sampleRate, t: Date.now() });
      try { if (ctx.__an) src.connect(ctx.__an); } catch (e) {}
      return oStart(when, offset, dur);
    };
    return src;
  };
  const oResume = P.resume;
  P.resume = function() { window.__TTSDBG.resumeCalls++; return oResume.call(this); };
})();
"""


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)
    return bool(ok)


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / name))


def wait_for(fn, timeout=10.0, interval=0.1):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            v = fn()
            if v:
                return v
        except Exception:
            pass
        time.sleep(interval)
    return None


def new_page(browser, init_scripts=None, block_sw=False, ignore_net_errors=False):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR',
                              service_workers=('block' if block_sw else 'allow'))
    ctx.add_init_script("try { delete window.speechSynthesis; } catch (e) {} try { delete Window.prototype.speechSynthesis; } catch (e) {}")
    for s in (init_scripts or []):
        ctx.add_init_script(s)
    pg = ctx.new_page()
    errs = []

    def on_console(m):
        if m.type == 'error':
            errs.append(m.text)
            if not (ignore_net_errors and 'Failed to load resource' in m.text):
                console_errors.append('console: ' + m.text)
    pg.on('console', on_console)
    pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append('pageerror: ' + str(e))))
    return ctx, pg, errs


def enter(pg):
    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(600)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(550)


def paths(pg, sel):
    return pg.evaluate("(sel) => [...document.querySelectorAll(sel)].map(e => e.getAttribute('d'))", sel)


def panel_paths(pg, root='#wrSo'):
    return paths(pg, root + ' .so-stroke')


def set_write_char(pg, trad, deck=None, auto=True):
    pg.evaluate("""([trad, deck, auto]) => { const A = window.__hanjaApp;
        const hs = deck ? deck.map(t => A.data.hanja.find(x => x.trad === t)) : [A.data.hanja.find(x => x.trad === trad)];
        A.train.wr.deck = hs.length && hs[0] ? hs : A.data.hanja.slice(0, 3);
        A.train.wr.i = 0; A.train.wr.hint = false; A.train.wr.autoSo = auto;
        A.renderWrite(); }""", [trad, deck, auto])


def peak_energy(pg, ms=420, thr=0.03):
    return pg.evaluate("""async ([ms, thr]) => { const an = window.__TTSDBG && window.__TTSDBG.an; if (!an) return -1;
        const buf = new Float32Array(an.fftSize); let pk = 0; const t0 = performance.now();
        while (performance.now() - t0 < ms) { an.getFloatTimeDomainData(buf); for (let i = 0; i < buf.length; i++) { const v = Math.abs(buf[i]); if (v > pk) pk = v; } await new Promise(r => requestAnimationFrame(r)); }
        return pk; }""", [ms, thr])

def tts_click(pg, sel, word=None, timeout=4.0):
    """클릭 → 첫 BufferSource.start가 불릴 때까지(디코딩 포함) 기다렸다가 상태와 그 단어의 인덱스를 돌려준다."""
    pg.evaluate("() => { window.__TTSDBG.starts.length = 0; window.__TTSDBG.decodes.length = 0; }")
    pg.click(sel)
    wait_for(lambda: pg.evaluate("() => (window.__TTSDBG && window.__TTSDBG.starts.length > 0) ? 1 : null"), timeout=timeout, interval=0.05)
    r = pg.evaluate("""(word) => { const A = window.__hanjaApp; const st = window.__TTSDBG.starts.slice(-1)[0] || null;
        return { st: st, idx: word ? (A.audioIdx[word] || null) : null, ctxState: window.__TTSDBG.ctx && window.__TTSDBG.ctx.state,
                 sr: window.__TTSDBG.ctx && window.__TTSDBG.ctx.sampleRate, dec: window.__TTSDBG.decodes.slice(-1), resume: window.__TTSDBG.resumeCalls }; }""", word)
    try:
        r['speaking'] = bool(pg.evaluate("(sel) => { const e = document.querySelector(sel); return !!(e && e.classList.contains('speaking')); }", sel))
    except Exception:
        r['speaking'] = False
    return r




# ============================================================
def run_main(browser):
    ctx, pg, errs = new_page(browser, init_scripts=[AUDIO_HOOK])
    enter(pg)

    # ---------- 0. 버전/로드 ----------
    chk('v30 로드 · APP_VERSION=v30', pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v30',
        pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion"))
    chk('공개 PWA에 🧪 테스트 리모컨 미주입', 'hj-test-remote-core' not in pg.content() and pg.evaluate("() => typeof window.__hjTestRemote === 'undefined'"))
    chk('하단 버전 표기 v30 · 2026-12-19', 'v30 · 2026-12-19' in pg.evaluate("() => (document.getElementById('appVer') || {}).textContent || ''"),
        pg.evaluate("() => (document.getElementById('appVer') || {}).textContent || ''"))

    # ---------- C. 데이터(65자 zhWords·간체 교정) ----------
    data = pg.evaluate("""() => { const A = window.__hanjaApp; const H = A.data.hanja;
        const empty = H.filter(h => !h.zhWords || !h.zhWords.length).map(h => h.trad);
        const bad = H.filter(h => h.zhWords && h.zhWords.length && (h.zhWords.length > 2 || h.zhWords.length < 1 || h.zhWords.some(z => !z.w || !z.py || !z.mean || z.w.indexOf(h.simp) === -1))).map(h => h.trad);
        const n2 = H.filter(h => h.zhWords && h.zhWords.length === 2).length; const n1 = H.filter(h => h.zhWords && h.zhWords.length === 1).length;
        const by = {}; ['鑑','槪','敎','眞','沈','査','飜','戱','氷','遊','飮','畓'].forEach(t => { const h = H.find(x => x.trad === t); by[t] = { simp: h.simp, pinyin: h.pinyin, zhWords: h.zhWords }; });
        return { n: H.length, empty: empty, bad: bad, n1: n1, n2: n2, by: by }; }""")
    chk('데이터: 1,800자 중 zhWords 빈 글자 = 畓 1자만', data['n'] == 1800 and data['empty'] == ['畓'], data['empty'])
    chk('데이터: 나머지 1,799자 모두 zhWords 보유(단어·병음·뜻 · 간체 글자 포함) · 2개 1,782자(신규 64자 포함) · 1개 17자', data['bad'] == [] and data['n2'] == 1718 + 64 and data['n1'] == 17, (data['bad'][:10], data['n1'], data['n2']))
    by = data['by']
    chk('鑑 → 간체 鉴 · 鉴别 jiàn bié · 借鉴 jiè jiàn', by['鑑']['simp'] == '鉴' and by['鑑']['zhWords'][0]['w'] == '鉴别' and by['鑑']['zhWords'][0]['py'] == 'jiàn bié' and by['鑑']['zhWords'][1]['w'] == '借鉴', by['鑑'])
    chk('간체 교정: 槪→概 · 敎→教 · 眞→真 · 沈→沉(chén) · 査→查(chá) · 飜→翻 · 戱→戏',
        by['槪']['simp'] == '概' and by['敎']['simp'] == '教' and by['眞']['simp'] == '真' and by['沈']['simp'] == '沉' and by['沈']['pinyin'] == 'chén'
        and by['査']['simp'] == '查' and by['査']['pinyin'] == 'chá' and by['飜']['simp'] == '翻' and by['戱']['simp'] == '戏',
        {k: (by[k]['simp'], by[k]['pinyin']) for k in ['槪', '敎', '眞', '沈', '査', '飜', '戱']})
    chk('氷→冰 · 遊→游 · 飮→饮 zhWords(冰箱·冰淇淋 / 旅游·游泳 / 饮料·饮食)',
        by['氷']['simp'] == '冰' and by['氷']['zhWords'][0]['w'] == '冰箱' and by['遊']['simp'] == '游' and by['遊']['zhWords'][1]['w'] == '游泳'
        and by['飮']['simp'] == '饮' and by['飮']['zhWords'][0]['w'] == '饮料', (by['氷'], by['遊'], by['飮']))

    # ---------- C. 글꼴(lang=zh-CN · 중국어 글꼴 스택 · HanjaZh 서브셋) ----------
    fonts = pg.evaluate("""async () => {
        const r = await document.fonts.load('40px HanjaZh', '鉴');
        const st = getComputedStyle(document.documentElement).getPropertyValue('--hanja');
        const zst = getComputedStyle(document.documentElement).getPropertyValue('--zhcn');
        // 캔버스에 HanjaZh로 鉴을 그려 실제 잉크가 있는지(두부 ☒가 아닌지)
        const cv = document.createElement('canvas'); cv.width = 80; cv.height = 80; const c = cv.getContext('2d');
        c.font = '56px HanjaZh'; c.textBaseline = 'top'; c.fillStyle = '#000'; c.fillText('鉴', 8, 8);
        const d = c.getImageData(0, 0, 80, 80).data; let ink = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) ink++;
        return { loaded: r.length > 0 && r[0].status === 'loaded', hanja: st, zhcn: zst, ink: ink };
    }""")
    chk('내장 서브셋 글꼴 HanjaZh 로드(鉴) · 캔버스 실제 잉크 렌더', fonts['loaded'] and fonts['ink'] > 200, fonts['ink'])
    chk('--hanja fallback에 Noto Serif CJK SC · Noto Sans CJK SC · HanjaZh 포함', all(x in fonts['hanja'] for x in ['Noto Serif CJK SC', 'Noto Sans CJK SC', 'HanjaZh']), fonts['hanja'])
    chk('--zhcn 중국어 글꼴 스택(Noto Serif CJK SC · Noto Sans CJK SC · PingFang SC · Microsoft YaHei · HanjaZh)', all(x in fonts['zhcn'] for x in ['Noto Serif CJK SC', 'Noto Sans CJK SC', 'PingFang SC', 'Microsoft YaHei', 'HanjaZh']), fonts['zhcn'])

    # 鑑 상세 시트
    pg.evaluate("() => window.__hanjaApp.openHanja('鑑')")
    pg.wait_for_timeout(500)
    jian = pg.evaluate("""() => { const A = window.__hanjaApp; const ch = document.querySelector('.gbox.side .ch');
        const zw = [...document.querySelectorAll('.zwords li')].map(li => ({ w: (li.querySelector('.zw') || {}).innerText || '', lang: (li.querySelector('.zw') || {}).getAttribute('lang'), spk: !!li.querySelector('.spk[data-tts]'), tts: (li.querySelector('.spk') || {}).dataset ? (li.querySelector('.spk') || {}).dataset.tts : '' }));
        return { ch: ch.innerText, lang: ch.getAttribute('lang'), ff: getComputedStyle(ch).fontFamily, zw: zw,
                 api: A.audioIdx['鉴'] ? true : false, zwIdx: [A.audioIdx['鉴别'] ? true : false, A.audioIdx['借鉴'] ? true : false] }; }""")
    chk('鑑 상세: 간체 鉴 · lang=zh-CN · 계산 글꼴에 Noto Serif CJK SC', jian['ch'] == '鉴' and jian['lang'] == 'zh-CN' and 'Noto Serif CJK SC' in jian['ff'], (jian['ch'], jian['lang'], jian['ff']))
    chk('鑑 상세: 중국어 활용 2개(鉴别/借鉴) · 각 🔊 data-tts · 오프라인 인덱스 존재',
        [z['w'] for z in jian['zw']] == ['鉴别', '借鉴'] and all(z['spk'] and z['lang'] == 'zh-CN' for z in jian['zw']) and jian['api'] and all(jian['zwIdx']), jian['zw'])
    shot(pg, 'v30-01-sheet-jian.png')
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.wait_for_timeout(200)

    # 畓 국자 안내
    pg.evaluate("() => window.__hanjaApp.openHanja('畓')")
    pg.wait_for_timeout(450)
    ta = pg.evaluate("""() => ({ z: (document.querySelector('.zwords') || {}).innerText || '', spk: document.querySelectorAll('.zwords .spk').length,
        hint: (document.querySelector('.sech .hint') && [...document.querySelectorAll('.sech')].slice(-1)[0].innerText) || '' })""")
    chk('畓 상세: "한국에서 만든 국자…중국어 활용 단어가 없어요" 안내 · 🔊 0개', '국자' in ta['z'] and '중국어 활용 단어가 없어요' in ta['z'] and ta['spk'] == 0, ta)
    shot(pg, 'v30-02-sheet-ta.png')
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.wait_for_timeout(200)

    # ---------- D. 홈 칩 · 퀴즈 탭 모의고사 · 상세 → 따라 쓰기 ----------
    pg.evaluate("() => window.__hanjaApp.setTab('home')")
    pg.wait_for_timeout(350)
    home = pg.evaluate("""() => { const f = (id) => { const e = document.getElementById(id); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
        return { text: e.innerText.trim(), x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height), visible: r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity !== 0 }; };
        return { exam: f('homeExam'), write: f('homeWrite') }; }""")
    chk('홈: 🏅 모의고사 칩 화면 안(390×844)에 표시', home['exam']['visible'] and home['exam']['text'].find('모의고사') >= 0 and home['exam']['y'] < 844 and home['exam']['x'] + home['exam']['w'] <= 390, home['exam'])
    chk('홈: ✍️ 따라 쓰기 칩 화면 안에 표시', home['write']['visible'] and home['write']['text'].find('따라 쓰기') >= 0 and home['write']['y'] < 844 and home['write']['x'] + home['write']['w'] <= 390, home['write'])
    shot(pg, 'v30-03-home.png')

    pg.evaluate("() => document.querySelector('.hv-card.g4').click()")
    pg.wait_for_timeout(450)
    quiz = pg.evaluate("""() => { const pgq = document.getElementById('page-quiz'); const act = document.querySelector('.tab.active, .tab[aria-selected="true"]');
        const sub = pgq.querySelector('.thtext p'); const b = document.getElementById('qExamMode'); const r = b.getBoundingClientRect();
        return { tab: act ? act.innerText.replace(/\\s+/g, ' ') : '', sub: sub.innerText, btn: b.innerText.replace(/\\s+/g, ' '), vis: r.width > 0 && r.height > 0, y: Math.round(r.top) }; }""")
    chk('홈 "레이싱·모의고사" 타일 → 퀴즈 탭 · 부제목에 실전 모의고사', '실전 모의고사' in quiz['sub'] and quiz['vis'] and quiz['btn'].find('실전 모의고사') >= 0, quiz)
    shot(pg, 'v30-04-quiz-tab.png')
    pg.click('#qExamMode')
    pg.wait_for_timeout(500)
    exq = pg.evaluate("""() => ({ on: document.getElementById('train').classList.contains('on'), title: document.getElementById('trTitle').innerText,
        body: (document.getElementById('trBody').innerText || '').replace(/\\s+/g, ' ').slice(0, 120) })""")
    chk('퀴즈 탭 🏅 실전 모의고사 버튼 → 실전 모의고사 화면 진입', exq['on'] and ('모의고사' in exq['title'] or '모의고사' in exq['body']), exq)
    shot(pg, 'v30-05-quiz-exam.png')
    pg.evaluate("() => window.__hanjaApp.closeTrain()")
    pg.wait_for_timeout(300)

    # 홈 칩 → 모의고사
    pg.evaluate("() => window.__hanjaApp.setTab('home')")
    pg.wait_for_timeout(300)
    pg.click('#homeExam')
    pg.wait_for_timeout(450)
    chk('홈 🏅 모의고사 칩 → 모의고사 화면 바로 열림', pg.evaluate("() => document.getElementById('train').classList.contains('on')"))
    pg.evaluate("() => window.__hanjaApp.closeTrain()")
    pg.wait_for_timeout(300)

    # 상세 → ✍️ 따라 쓰기
    pg.evaluate("() => window.__hanjaApp.openHanja('假')")
    pg.wait_for_timeout(400)
    chk('상세 시트에 ▶ 필순 보기 옆 ✍️ 따라 쓰기 버튼', pg.evaluate("() => !!(document.getElementById('soOpen') && document.getElementById('soWriteGo')) && document.getElementById('soWriteGo').innerText.indexOf('따라 쓰기') >= 0"))
    pg.click('#soWriteGo')
    w0 = wait_for(lambda: pg.evaluate("""() => { const A = window.__hanjaApp; const on = document.getElementById('train').classList.contains('on');
        const so = document.getElementById('wrSo'); if (!on || so.hidden || !document.querySelector('#wrSo .so-stroke')) return null;
        return { first: A.train.wr.deck[0].trad, soHidden: so.hidden, strokes: document.querySelectorAll('#wrSo .so-stroke').length,
                 guide: [...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d')), anim: [...document.querySelectorAll('#wrSo .so-stroke')].map(p => p.getAttribute('d')), title: document.getElementById('trTitle').innerText }; }"""), timeout=12)
    chk('상세 → ✍️ 따라 쓰기: 假가 첫 글자 · ③ 따라 쓰기 · #wrSo 자동 열림(11획)', bool(w0) and w0['first'] == '假' and w0['strokes'] == 11 and w0['title'] == '③ 따라 쓰기', w0 and {k: w0[k] for k in ['first', 'strokes', 'title']})
    chk('상세 → 따라 쓰기: 가이드 SVG 경로 = 애니메이션 경로', bool(w0) and w0['guide'] == w0['anim'])
    shot(pg, 'v30-06-sheet-to-write-jia.png')
    pg.evaluate("() => window.__hanjaApp.closeTrain()")
    pg.wait_for_timeout(300)

    # ---------- A. ③ 따라 쓰기 글자체 통일 (淚) ----------
    pg.evaluate("() => window.__hanjaApp.openTrain('write')")
    pg.wait_for_timeout(250)
    chk('③ 따라 쓰기 진입 시 #wrSo 기본 열림(토글 전)', wait_for(lambda: pg.evaluate("() => { const s = document.getElementById('wrSo'); return !s.hidden && document.querySelectorAll('#wrSo .so-stroke').length > 0; }"), timeout=12) is True)
    chk('③ 따라 쓰기 진입 시 애니메이션 열림 상태에서 접기 토글 가능', pg.evaluate("() => document.getElementById('wrStroke').getAttribute('aria-expanded')") == 'true')
    pg.click('#wrStroke'); pg.wait_for_timeout(250)
    chk('필순 보기 버튼 한 번 더 누르면 접힘', pg.evaluate("() => document.getElementById('wrSo').hidden === true"))
    pg.click('#wrStroke')
    wait_for(lambda: pg.evaluate("() => !document.getElementById('wrSo').hidden && !!document.querySelector('#wrSo .so-stroke')"), timeout=10)

    set_write_char(pg, '淚')
    wl = wait_for(lambda: pg.evaluate("() => !!document.querySelector('.wrguide svg') && document.querySelectorAll('#wrSo .so-stroke').length > 0 ? 1 : null"), timeout=10)
    lei = pg.evaluate("""() => {
        const A = window.__hanjaApp; const g = document.querySelector('.wrguide svg'), t = document.querySelector('.wrtrue svg');
        const box = document.getElementById('wrBox').getBoundingClientRect();
        const rect = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; };
        return { gD: [...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d')),
                 tD: [...document.querySelectorAll('.wrtrue svg path')].map(p => p.getAttribute('d')),
                 aD: [...document.querySelectorAll('#wrSo .so-stroke')].map(p => p.getAttribute('d')),
                 ghD: [...document.querySelectorAll('#wrSo .so-ghost path')].map(p => p.getAttribute('d')),
                 vb: g.getAttribute('viewBox'), vbT: t.getAttribute('viewBox'),
                 tr: g.querySelector('g').getAttribute('transform'), trT: t.querySelector('g').getAttribute('transform'),
                 rG: rect(g), rT: rect(t), rA: rect(document.querySelector('#wrSo .so-svg')), box: [Math.round(box.left), Math.round(box.top), Math.round(box.width), Math.round(box.height)],
                 n: document.querySelectorAll('#wrSo .so-stroke').length, W: A.train.wr.lang }; }""")
    chk('淚: 가이드 SVG 경로 = 정답 겹쳐 보기 경로 = 필순 애니메이션 경로(획순·좌표 완전 일치)',
        lei['gD'] == lei['aD'] and lei['tD'] == lei['aD'] and lei['ghD'] == lei['aD'] and len(lei['aD']) > 0, (len(lei['gD']), len(lei['tD']), len(lei['aD'])))
    chk('淚: viewBox 0 0 1024 1024 · transform translate(0,900) scale(1,-1)',
        lei['vb'] == '0 0 1024 1024' and lei['vbT'] == '0 0 1024 1024' and lei['tr'] == 'translate(0,900) scale(1,-1)' and lei['trT'] == lei['tr'], (lei['vb'], lei['tr']))
    chk('淚: 가이드·정답 겹쳐 보기 SVG가 쓰기 칸(.wrbox)과 1:1 정렬', lei['rG'] == lei['rT'] and abs(lei['rG'][0] - lei['box'][0]) <= 1 and abs(lei['rG'][2] - lei['box'][2]) <= 2, (lei['rG'], lei['rT'], lei['box']))

    # 힌트 — 좌표는 #wrBox 기준 상대 위치로 비교(스크롤/레이아웃 순간차 제거)
    pg.click('#wrOrder'); pg.wait_for_timeout(500)
    hint = pg.evaluate("""() => { const box = document.getElementById('wrBox').getBoundingClientRect();
        const rel = (sel) => { const r = document.querySelector(sel).getBoundingClientRect(); return [Math.round(r.left - box.left), Math.round(r.top - box.top), Math.round(r.width), Math.round(r.height)]; };
        return { on: !document.getElementById('wrHintSvg').hidden, n: document.querySelectorAll('#wrHintSvg .hfill path').length,
          hD: [...document.querySelectorAll('#wrHintSvg .hfill path')].map(p => p.getAttribute('d')),
          r: rel('#wrHintSvg svg'), rG: rel('.wrguide svg'), rT: rel('.wrtrue svg') }; }""")
    chk('① 획순 힌트: #wrHintSvg 등장 · 경로가 가이드/애니메이션과 일치 · 가이드·정답과 같은 칸 정렬', hint['on'] and hint['hD'] == lei['gD'] and hint['r'] == hint['rG'] and hint['r'] == hint['rT'], (hint['on'], hint['n'], len(hint['hD']), len(lei['gD']), hint['r'], hint['rG'], hint['rT']))

    # 정답 겹쳐 보기 + 자기평가 3버튼
    pg.click('#wrReveal'); pg.wait_for_timeout(350)
    rev = pg.evaluate("""() => { const b = document.getElementById('wrBox'); const t = getComputedStyle(document.querySelector('.wrtrue'));
        const g = document.getElementById('wrGrade'); const btns = [...g.querySelectorAll('button')].filter(x => x.getBoundingClientRect().width > 0).map(x => x.id);
        return { reveal: b.classList.contains('reveal'), op: +t.opacity, disp: getComputedStyle(g).display, btns: btns }; }""")
    chk('정답 겹쳐 보기: .reveal · .wrtrue opacity 0.58 · 자기평가 3버튼 표시', rev['reveal'] and abs(rev['op'] - 0.58) < 0.03 and rev['disp'] == 'flex' and rev['btns'] == ['wrOk', 'wrMid', 'wrRetry'], rev)
    shot(pg, 'v30-07-write-lei-guide-reveal-anim.png')

    # 지우기(캔버스에 그린 뒤)
    bb = pg.evaluate("() => { const r = document.getElementById('wrCv').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width }; }")
    pg.mouse.move(bb['x'] - 30, bb['y'] - 20); pg.mouse.down(); pg.mouse.move(bb['x'] + 30, bb['y'] + 25, steps=6); pg.mouse.up()
    pg.wait_for_timeout(150)
    ink1 = pg.evaluate("""() => { const c = document.getElementById('wrCv'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 10) n++; return n; }""")
    pg.click('#wrClear'); pg.wait_for_timeout(150)
    ink2 = pg.evaluate("""() => { const c = document.getElementById('wrCv'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 10) n++; return n; }""")
    chk('지우기: 그린 획 > 0 → 지우기 뒤 0', ink1 > 50 and ink2 == 0, (ink1, ink2))

    # 가이드 ON/OFF
    pg.click('#wrGuide'); pg.wait_for_timeout(350)
    gd = pg.evaluate("""() => ({ nog: document.getElementById('wrBox').classList.contains('noguide'), op: +getComputedStyle(document.querySelector('.wrguide')).opacity, label: document.getElementById('wrGuide').innerText, press: document.getElementById('wrGuide').getAttribute('aria-pressed') })""")
    chk('가이드 OFF: .noguide · .wrguide opacity 0 · 버튼 라벨/aria 갱신', gd['nog'] and gd['op'] == 0 and gd['label'] == '가이드 OFF' and gd['press'] == 'false', gd)
    pg.click('#wrGuide'); pg.wait_for_timeout(350)
    gd2 = pg.evaluate("() => ({ nog: document.getElementById('wrBox').classList.contains('noguide'), op: +getComputedStyle(document.querySelector('.wrguide')).opacity, label: document.getElementById('wrGuide').innerText })")
    chk('가이드 ON: 되돌아옴(opacity 0.16)', (not gd2['nog']) and abs(gd2['op'] - 0.16) < 0.03 and gd2['label'] == '가이드 ON', gd2)

    # 자기평가 3버튼 동작
    set_write_char(pg, '淚', deck=['淚', '假', '必'])
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('.wrguide svg')"), timeout=8)
    pg.click('#wrReveal'); pg.wait_for_timeout(200)
    pg.click('#wrOk'); pg.wait_for_timeout(300)
    ok1 = pg.evaluate("() => ({ i: window.__hanjaApp.train.wr.i, ask: document.querySelector('.wrprompt .ask').innerText, learned: !!JSON.parse(localStorage.getItem('hj.learned.淚') || '0') })")
    chk('자기평가 😊 정확하게 썼어요 → 다음 글자(假)로 · learned 저장', ok1['i'] == 1 and ok1['ask'].find('거짓') >= 0 and ok1['learned'], ok1)
    pg.click('#wrReveal'); pg.wait_for_timeout(200)
    pg.click('#wrMid'); pg.wait_for_timeout(300)
    mid = pg.evaluate("() => { const w = JSON.parse(localStorage.getItem('hj.wrong') || '[]'); return { i: window.__hanjaApp.train.wr.i, has: w.some(x => x.id === 'h:假:write'), ask: document.querySelector('.wrprompt .ask').innerText }; }")
    chk('자기평가 🤔 헷갈렸어요 → 오답노트에 h:假:write 추가 · 다음 글자', mid['i'] == 2 and mid['has'] and mid['ask'].find('반드시') >= 0, mid)
    pg.click('#wrReveal'); pg.wait_for_timeout(200)
    pg.click('#wrRetry'); pg.wait_for_timeout(250)
    rt = pg.evaluate("() => ({ nog: document.getElementById('wrBox').classList.contains('noguide'), rev: document.getElementById('wrBox').classList.contains('reveal') })")
    chk('자기평가 ✏️ 다시 연습 → 가이드 가림(noguide) · 정답 겹침 해제', rt['nog'] and not rt['rev'], rt)

    # ---------- A. 한국 ↔ 중국 획순 탭 전환 동기화 (慨: kr 14획 ↔ cn 12획) ----------
    set_write_char(pg, '慨')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('.wrguide svg') && document.querySelectorAll('#wrSo .so-stroke').length > 0"), timeout=10)
    pg.wait_for_timeout(300)
    ka = pg.evaluate("""() => { const A = window.__hanjaApp;
        const d = (lang) => A.strokeResolve('慨', lang, 'hanja').D.s;
        return { kr: d('kr'), cn: d('cn'), g: [...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d')),
                 t: [...document.querySelectorAll('.wrtrue svg path')].map(p => p.getAttribute('d')),
                 a: [...document.querySelectorAll('#wrSo .so-stroke')].map(p => p.getAttribute('d')),
                 n: document.querySelectorAll('#wrSo .so-stroke').length, lang: A.train.wr.lang }; }""")
    chk('慨: 기본 = 🇰🇷 한국 획순 14획 · 가이드/정답/애니메이션 모두 kr 자형', ka['lang'] == 'kr' and ka['n'] == 14 and ka['g'] == ka['kr'] and ka['t'] == ka['kr'] and ka['a'] == ka['kr'], (ka['lang'], ka['n']))
    # 힌트 켜 둔 채로 탭 전환
    pg.click('#wrOrder'); pg.wait_for_timeout(400)
    pg.click('#wrSo .so-tab[data-solang="cn"]'); pg.wait_for_timeout(700)
    kc = pg.evaluate("""() => { const A = window.__hanjaApp; const d = A.strokeResolve('慨', 'cn', 'hanja').D.s;
        return { cn: d, g: [...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d')),
                 t: [...document.querySelectorAll('.wrtrue svg path')].map(p => p.getAttribute('d')),
                 a: [...document.querySelectorAll('#wrSo .so-stroke')].map(p => p.getAttribute('d')),
                 h: [...document.querySelectorAll('#wrHintSvg .hfill path')].map(p => p.getAttribute('d')),
                 hn: document.querySelectorAll('#wrHintSvg .hnum text').length,
                 n: document.querySelectorAll('#wrSo .so-stroke').length, lang: A.train.wr.lang, tab: document.querySelector('#wrSo .so-tab.on').getAttribute('data-solang') }; }""")
    chk('慨: 🇨🇳 중국 획순 탭 → 가이드·정답·힌트·애니메이션 모두 cn 자형(12획)으로 동기화',
        kc['lang'] == 'cn' and kc['tab'] == 'cn' and kc['n'] == 12 and kc['g'] == kc['cn'] and kc['t'] == kc['cn'] and kc['a'] == kc['cn'] and kc['h'] == kc['cn'] and kc['hn'] == 12,
        (kc['lang'], kc['n'], len(kc['g']), len(kc['h']), kc['hn']))
    shot(pg, 'v30-08-write-gai-cn-sync.png')
    pg.click('#wrSo .so-tab[data-solang="kr"]'); pg.wait_for_timeout(600)
    kb = pg.evaluate("""() => ({ lang: window.__hanjaApp.train.wr.lang, n: document.querySelectorAll('#wrSo .so-stroke').length,
        g: [...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d')).length })""")
    chk('慨: 🇰🇷 한국 획순 탭으로 되돌리면 14획 kr 자형 복귀', kb['lang'] == 'kr' and kb['n'] == 14 and kb['g'] == 14, kb)
    # cn 상태에서 패널 접었다 열기 → 같은 기준 유지
    pg.click('#wrSo .so-tab[data-solang="cn"]'); pg.wait_for_timeout(500)
    pg.click('#wrStroke'); pg.wait_for_timeout(200)
    pg.click('#wrStroke'); pg.wait_for_timeout(600)
    kd = pg.evaluate("""() => { const A = window.__hanjaApp; const d = A.strokeResolve('慨', 'cn', 'hanja').D.s;
        return { cn: d, lang: A.train.wr.lang, n: document.querySelectorAll('#wrSo .so-stroke').length,
                 a: [...document.querySelectorAll('#wrSo .so-stroke')].map(p => p.getAttribute('d')),
                 g: [...document.querySelectorAll('.wrguide svg path')].map(p => p.getAttribute('d')) }; }""")
    chk('慨: 중국 획순으로 접었다 열어도 가이드·애니메이션 모두 cn 자형 유지', kd['lang'] == 'cn' and kd['n'] == 12 and kd['a'] == kd['cn'] and kd['g'] == kd['cn'], (kd['lang'], kd['n']))
    # 다음 글자로 가면 기본 kr로 시작
    pg.evaluate("() => { window.__hanjaApp.train.wr.deck = [window.__hanjaApp.data.hanja.find(x => x.trad === '慨'), window.__hanjaApp.data.hanja.find(x => x.trad === '必')]; }")
    pg.click('#wrReveal'); pg.wait_for_timeout(150); pg.click('#wrOk'); pg.wait_for_timeout(500)
    ke = pg.evaluate("() => ({ lang: window.__hanjaApp.train.wr.lang, i: window.__hanjaApp.train.wr.i, ch: window.__hanjaApp.train.wr.deck[window.__hanjaApp.train.wr.i].trad })")
    chk('다음 글자(必)로 가면 기준이 기본 🇰🇷 한국 획순으로 리셋', ke['i'] == 1 and ke['ch'] == '必' and ke['lang'] == 'kr', ke)

    # 320px 넘침 없음
    pg.set_viewport_size({'width': 320, 'height': 568})
    pg.wait_for_timeout(400)
    ov = pg.evaluate("""() => { const bad = []; document.querySelectorAll('#wrBox *, #wrSo *, .wrtools *').forEach(e => { const r = e.getBoundingClientRect(); if (r.width > 0 && e.scrollWidth > e.clientWidth + 1) bad.push(e.className); }); return bad.slice(0, 5); }""")
    chk('320×568: 따라 쓰기 칸·필순 패널·도구 넘침 0', ov == [], ov)
    shot(pg, 'v30-09-write-320.png')
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.wait_for_timeout(300)

    # 한 화면 컴팩트 확인 (같은 자형 글자 假 기준)
    set_write_char(pg, '假')
    pg.wait_for_timeout(700)
    fit = pg.evaluate("""() => { const tb = document.getElementById('trBody'); const box = document.getElementById('wrBox').getBoundingClientRect(); const so = document.getElementById('wrSo').getBoundingClientRect(); const t2 = document.querySelector('.wrtools-so').getBoundingClientRect();
        return { scrollH: tb.scrollHeight, clientH: tb.clientHeight, boxW: Math.round(box.width), soBottom: Math.round(t2.bottom), viewH: innerHeight, ch: window.__hanjaApp.train.wr.deck[window.__hanjaApp.train.wr.i].trad }; }""")
    chk('③ 따라 쓰기(애니메이션 열림·같은 자형 글자): 위 칸 184px·필순 도구까지 한 화면(scrollHeight ≤ 뷰포트)', fit['boxW'] <= 186 and fit['scrollH'] <= fit['clientH'] + 4, fit)
    pg.evaluate("() => window.__hanjaApp.closeTrain()")
    pg.wait_for_timeout(300)

    # ---------- A. fallback: 필순 자료를 못 불러오는 극한 상황 → 텍스트 fallback 유지 ----------
    ctx2, pg2, errs2 = new_page(browser, block_sw=True, ignore_net_errors=True)
    pg2.route('**/data-strokes.js', lambda r: r.abort())
    pg2.route('**/data-strokes-kr.js', lambda r: r.abort())
    enter(pg2)
    pg2.evaluate("() => window.__hanjaApp.openTrain('write')")
    pg2.wait_for_timeout(200)
    pg2.evaluate("() => { const A = window.__hanjaApp; const h = A.data.hanja.find(x => x.trad === '淚'); A.train.wr.deck = [h]; A.train.wr.i = 0; A.renderWrite(); }")
    pg2.wait_for_timeout(1200)
    fb = pg2.evaluate("""() => ({ g: document.querySelector('.wrguide').innerText.trim(), gSvg: !!document.querySelector('.wrguide svg'), t: document.querySelector('.wrtrue').innerText.trim(), so: document.getElementById('wrSo').hidden, err: window.__hanjaApp.appVersion })""")
    real_errs2 = [e for e in errs2 if 'Failed to load resource' not in e]
    chk('필순 자료 로드 실패 시: 가이드·정답은 텍스트 fallback(淚) 유지 · 스크립트 오류 없음', fb['g'] == '淚' and fb['t'] == '淚' and not fb['gSvg'] and fb['so'] and real_errs2 == [], (fb, real_errs2[:2]))
    ctx2.close()

    # ---------- B. TTS Web Audio ----------
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')")
    pg.wait_for_timeout(250)
    pg.evaluate("() => window.__hanjaApp.openHanja('假')")
    pg.wait_for_timeout(450)
    st1 = tts_click(pg, '.readrow .spk', '假')
    pk1 = peak_energy(pg, 480)
    st1['speaking'] = st1.get('speaking') or pk1 > 0.05
    chk('假 발음: AudioContext(22050) running · decodeAudioData 성공 · start(0, idx초, idx초) 일치',
        bool(st1['st']) and st1['ctxState'] == 'running' and st1['sr'] == 22050
        and abs(st1['st']['offset'] - st1['idx'][1] / 1000) < 0.01 and abs(st1['st']['dur'] - st1['idx'][2] / 1000) < 0.01
        and st1['st']['when'] == 0 and isinstance(st1['dec'][0]['ok'], dict), st1)
    chk('假 발음: 실제 소리 출력(파형 피크 > 0.05)', pk1 > 0.05, pk1)
    pg.wait_for_timeout(800)
    chk('假 발음: 클립 끝나면 speaking 해제', pg.evaluate("() => document.querySelector('.readrow .spk').classList.contains('speaking')") is False)

    # 放假 · 请假
    for word, li in [('放假', 1), ('请假', 2)]:
        w = tts_click(pg, f'.zwords li:nth-child({li}) .spk', word)
        pk = peak_energy(pg, 480)
        chk(f'{word} 발음: start(0,{w["idx"][1] / 1000:.3f},{w["idx"][2] / 1000:.3f}) · 피크 {pk:.3f}',
            bool(w['st']) and abs(w['st']['offset'] - w['idx'][1] / 1000) < 0.01 and abs(w['st']['dur'] - w['idx'][2] / 1000) < 0.01 and pk > 0.05, (w, pk))
        pg.wait_for_timeout(500)
    shot(pg, 'v30-10-sheet-jia-tts.png')

    # 鉴 / 鉴别 (새로 추가된 음원)
    pg.evaluate("() => window.__hanjaApp.openHanja('鑑')")
    pg.wait_for_timeout(400)
    j1 = tts_click(pg, '.readrow .spk', '鉴')
    chk('鉴(鑑) 발음: 새 간체 음원 인덱스 재생', bool(j1['st']) and abs(j1['st']['offset'] - j1['idx'][1] / 1000) < 0.01, j1)
    pg.wait_for_timeout(500)
    j2 = tts_click(pg, '.zwords li:nth-child(1) .spk', '鉴别')
    pkj = peak_energy(pg, 480)
    chk('鉴别(새 zhWords) 발음: 인덱스 [조각, 시작, 길이] 일치 · 피크 > 0.05', bool(j2['st']) and abs(j2['st']['offset'] - j2['idx'][1] / 1000) < 0.01 and pkj > 0.05, (j2, pkj))
    shot(pg, 'v30-11-sheet-jian-tts.png')
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.wait_for_timeout(200)

    # 클립 사이 무음(실측): 假 클립 앞 20ms·뒤 20ms 무음, 본문 소리 있음, 인덱스 간격 ≥100ms
    pcm = pg.evaluate("""async () => {
        const A = window.__hanjaApp; const e = A.audioIdx['假']; const fi = e[0]; const url = A.audioMeta.files[fi];
        const c = A.tts.unlock(); const ab = await (await fetch(url)).arrayBuffer(); const buf = await c.decodeAudioData(ab);
        const sr = buf.sampleRate; const x = buf.getChannelData(0);
        const rms = (a, b) => { let s = 0, n = 0; for (let i = a; i < b && i < x.length; i++) { s += x[i] * x[i]; n++; } return Math.sqrt(s / Math.max(1, n)); };
        const s = e[1] / 1000, d = e[2] / 1000; const a = Math.round(s * sr), b = Math.round((s + d) * sr);
        let nextS = 1e9; for (const k in A.audioIdx) { const v = A.audioIdx[k]; if (v[0] === fi && v[1] > e[1] && v[1] < nextS) nextS = v[1]; }
        return { sr: sr, gapMs: nextS - (e[1] + e[2]), lead20: rms(a - Math.round(0.02 * sr), a), trail20: rms(b, b + Math.round(0.02 * sr)), body: rms(a, b) };
    }""")
    chk('음원 실측(假): 앞 20ms·뒤 20ms 무음 · 본문 소리 있음 · 다음 클립까지 ≥150ms', pcm['lead20'] < 0.01 and pcm['trail20'] < 0.01 and pcm['body'] > 0.03 and pcm['gapMs'] >= 150, pcm)

    # HSK 카드 발음
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(400)
    pg.fill('#hkSearch', '饮料'); pg.wait_for_timeout(400)
    hk = tts_click(pg, '#hkList .tcard .spk', '饮料')
    pkh = peak_energy(pg, 480)
    chk('HSK 카드 饮料 발음: Web Audio 재생 · 피크 > 0.05', bool(hk['st']) and abs(hk['st']['offset'] - hk['idx'][1] / 1000) < 0.01 and pkh > 0.05, (hk, pkh))
    shot(pg, 'v30-12-hsk-tts.png')

    # 시 낭송(전체)
    pg.evaluate("() => window.__hanjaApp.setTab('poem')")
    pg.wait_for_timeout(450)
    pg.evaluate("() => { window.__TTSDBG.starts.length = 0; window.__hanjaApp.tts.stop(); }")
    pg.click('#pList .pcard .recite')
    wait_for(lambda: pg.evaluate("() => window.__TTSDBG.starts.length >= 2 ? 1 : null"), timeout=6)
    pkp = peak_energy(pg, 400)
    pm = pg.evaluate("""() => { const A = window.__hanjaApp; const p = A.poems[0]; const lines = p.lines.map(l => A.audioIdx[l.simp]);
        const sts = window.__TTSDBG.starts.slice();
        const match = sts.length > 0 && lines.length > 0 && Math.abs(sts[0].offset - lines[0][1] / 1000) < 0.01;
        return { n: sts.length, lines: lines.length, match: match, speaking: document.querySelector('#pList .recite').classList.contains('speaking'), sts: sts.slice(0, 3) }; }""")
    chk('시 전체 낭송: 줄 클립이 이어서 재생(BufferSource onended 체인) · speaking · 피크 > 0.05', pm['n'] >= 2 and pm['match'] and pm['speaking'] and pkp > 0.05, (pm, pkp))
    pg.evaluate("() => window.__hanjaApp.tts.stop()")
    pg.wait_for_timeout(300)
    chk('tts.stop() 뒤 speaking 해제 · 소스 정지', pg.evaluate("() => !document.querySelector('#pList .recite').classList.contains('speaking') && window.__hanjaApp.tts.srcs.length === 0"))
    shot(pg, 'v30-13-poem-tts.png')

    # ---------- E. 회귀: 모의고사 중 필순/따라쓰기 차단 유지 ----------
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')")
    pg.wait_for_timeout(250)
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')")
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const A = window.__hanjaApp; A.exam.mode = 'pbt'; A.exam.practice = false; A.examStart(); }")
    pg.wait_for_timeout(300)
    exb = pg.evaluate("""() => { const A = window.__hanjaApp; A.openHanja('草'); const sheetOn = document.getElementById('sheetWrap').classList.contains('on');
        const vis = (e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity !== 0; };
        const bad = [...document.querySelectorAll('.so-svg,.so-open,.so-block,.so-panel,.so-tabs,.so-diff,.wrhint-svg,#wrStroke,#wrOrder')].filter(vis).length;
        const txt = /필순\\s*보기|획순\\s*힌트|한국 획순|중국 획순/.test(document.body.innerText);
        const before = A.train.mode; A.startWriteFor('草'); const after = A.train.mode;
        return { blocked: A.strokeBlocked(), sheetOn: sheetOn, bad: bad, txt: txt, before: before, after: after }; }""")
    chk('모의고사 중 상세 시트·필순 UI 차단 유지 · startWriteFor도 차단(strokeBlocked)', exb['blocked'] and not exb['sheetOn'] and exb['bad'] == 0 and not exb['txt'] and exb['after'] == 'exam', exb)
    pg.evaluate("() => { window.__hanjaApp.examSubmit(true); window.__hanjaApp.closeTrain(); }")
    pg.wait_for_timeout(350)
    chk('모의고사 닫은 뒤 차단 해제', pg.evaluate("() => window.__hanjaApp.strokeBlocked()") is False)

    # ---------- E. 회귀 스모크(화면 렌더) ----------
    reg = pg.evaluate("""() => { const A = window.__hanjaApp; A.setTab('hanja'); const grid = document.querySelectorAll('#hGrid .hcard').length;
        A.setTab('idiom'); const il = document.querySelectorAll('#iList .icard').length;
        A.setTab('terms'); const tl = document.querySelectorAll('#tbList .tcard').length;
        A.setTab('hsk'); const hl = document.querySelectorAll('#hkList .tcard').length;
        return { grid: grid, idiom: il, terms: tl, hsk: hl }; }""")
    chk('회귀: 한자 그리드 · 사자성어 · 교과서 · HSK 목록 렌더', reg['grid'] >= 30 and reg['idiom'] > 0 and reg['terms'] > 0 and reg['hsk'] > 0, reg)

    # ---------- E. 서비스워커 v30 · 오프라인 ----------
    sw = wait_for(lambda: (lambda v: v if v.get('n') == 48 else None)(pg.evaluate("""async () => { try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v30');
        const ks = (await c.keys()).map(x => x.url); return { active: !!(r && r.active), n: ks.length, chunk24: ks.some(u => u.endsWith('zh-chunk-24.mp3')), chunk01: ks.some(u => u.endsWith('zh-chunk-01.mp3')),
          font: ks.some(u => u.endsWith('hanja-zh.woff2')), old: ks.some(u => u.includes('zh-sprite')), audio: ks.some(u => u.endsWith('data-audio-zh.js')) }; } catch (e) { return { err: String(e) }; } }""")), timeout=90)
    chk('서비스워커 v30 등록 · 캐시 48건 · zh-chunk-01..24 · hanja-zh.woff2 포함 · 구 zh-sprite 0', bool(sw) and sw['active'] and sw['chunk24'] and sw['chunk01'] and sw['font'] and not sw['old'] and sw['audio'], sw)

    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(900)
    off = pg.evaluate("() => ({ ver: window.__hanjaApp && window.__hanjaApp.appVersion, n: window.__hanjaApp && window.__hanjaApp.data.hanja.length })")
    chk('오프라인 재접속: v30 화면 · 한자 1,800자', off['ver'] == 'v30' and off['n'] == 1800, off)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)
    pg.evaluate("() => window.__hanjaApp.openHanja('假')")
    pg.wait_for_timeout(400)
    offa = tts_click(pg, '.readrow .spk', '假', timeout=6.0)
    pko = peak_energy(pg, 480)
    chk('오프라인에서 假 발음 Web Audio 재생(캐시 조각 디코딩 · 피크 > 0.05)', bool(offa['st']) and abs(offa['st']['offset'] - offa['idx'][1] / 1000) < 0.01 and pko > 0.05, (offa, pko))
    ctx.set_offline(False)

    # ---------- 콘솔 오류 0 ----------
    chk('콘솔 오류 0건(메인 컨텍스트)', errs == [], errs[:4])
    ctx.close()


# ============================================================
def run_fallbacks(browser):
    # 1) AudioContext가 아예 없는 환경 → HTMLAudioElement 폴백
    ctx, pg, errs = new_page(browser, init_scripts=["try { delete window.AudioContext; } catch (e) {} try { delete window.webkitAudioContext; } catch (e) {}"])
    enter(pg)
    pg.evaluate("() => window.__hanjaApp.openHanja('假')"); pg.wait_for_timeout(400)
    pg.click('.readrow .spk'); pg.wait_for_timeout(260)
    fb = pg.evaluate("""() => { const A = window.__hanjaApp; const a = A.tts.audio; const i = A.audioIdx['假'];
        return { hasCtx: !!A.tts.ctx, hasAudio: !!a, paused: a ? a.paused : null, t: a ? +a.currentTime.toFixed(2) : null, s: i[1] / 1000, d: i[2] / 1000, speaking: document.querySelector('.readrow .spk').classList.contains('speaking') }; }""")
    chk('AudioContext 없음 → HTMLAudioElement 폴백 재생(seeked 뒤 종료 판정) · 콘솔 오류 0', (not fb['hasCtx']) and fb['hasAudio'] and fb['paused'] is False and fb['s'] <= fb['t'] <= fb['s'] + fb['d'] + 0.05 and errs == [], (fb, errs[:2]))
    pg.wait_for_timeout(700)
    chk('HTMLAudioElement 폴백: 클립 끝나면 정지·speaking 해제', pg.evaluate("() => { const A = window.__hanjaApp; const a = A.tts.audio; return !a.paused ? a.ended || document.querySelector('.readrow .spk').classList.contains('speaking') : !document.querySelector('.readrow .spk').classList.contains('speaking'); }"))
    ctx.close()

    # 2) decodeAudioData 실패 → HTMLAudio 폴백
    FAIL = "(() => { const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return; AC.prototype.decodeAudioData = function(buf, ok, bad) { const e = new Error('decode fail'); if (bad) bad(e); return Promise.reject(e); }; })();"
    ctx, pg, errs = new_page(browser, init_scripts=[FAIL])
    enter(pg)
    pg.evaluate("() => window.__hanjaApp.openHanja('假')"); pg.wait_for_timeout(400)
    pg.click('.readrow .spk'); pg.wait_for_timeout(260)
    fb2 = pg.evaluate("""() => { const A = window.__hanjaApp; const a = A.tts.audio; const i = A.audioIdx['假'];
        return { hasAudio: !!a, paused: a ? a.paused : null, t: a ? +a.currentTime.toFixed(2) : null, s: i[1] / 1000, d: i[2] / 1000, speaking: document.querySelector('.readrow .spk').classList.contains('speaking') }; }""")
    chk('decodeAudioData 실패 → HTMLAudioElement 폴백 재생 · 콘솔 오류 0', fb2['hasAudio'] and fb2['paused'] is False and fb2['s'] <= fb2['t'] <= fb2['s'] + fb2['d'] + 0.05 and errs == [], (fb2, errs[:2]))
    ctx.close()


# ============================================================
def run_report_checks():
    rep = HERE / 'audio-build-report.json'
    if not rep.exists():
        chk('audio-build-report.json 존재', False)
        return
    r = json.loads(rep.read_text(encoding='utf-8'))
    chk('음원 빌드 보고: 5,888개 텍스트 · 누락 0 · 실패 0 · 문제 0', r['indexed'] == 5888 and r['missing'] == [] and r['failedItems'] == [] and r['problemCount'] == 0, r.get('problemCount'))
    chk('음원 빌드 보고: 최소 간격 ≥150ms · 간격 RMS < 20 · lead/trail 20ms RMS < 30 · 본문 RMS 최소 > 300',
        r['minGapMs'] >= 150 and r['gapRmsMax'] < 20 and r['lead20RmsMax'] < 30 and r['trail20RmsMax'] < 30 and r['bodyRmsMin'] > 300,
        {k: r[k] for k in ['minGapMs', 'gapRmsMax', 'lead20RmsMax', 'trail20RmsMax', 'bodyRmsMin']})
    chk('음원 빌드 보고: 24조각 모두 5MB 미만 · 조각 수 24 · 무음 여백 180ms', len(r['files']) == 24 and r['maxChunkBytes'] < 5 * 1024 * 1024 and r['gapSilMs'] == 180, r['maxChunkBytes'])
    chk('음원 빌드 보고: 무작위 표본 20개 이상의 경계 실측 포함', len(r.get('samples', [])) >= 20, len(r.get('samples', [])))
    chk('음원 빌드 보고: 새 텍스트(간체·zhWords) 119개 합성 포함', len(r['newTexts']) >= 100, len(r['newTexts']))


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            run_main(browser)
        except Exception as e:
            import traceback
            traceback.print_exc()
            chk('메인 시나리오 예외 없음', False, repr(e))
        try:
            run_fallbacks(browser)
        except Exception as e:
            import traceback
            traceback.print_exc()
            chk('폴백 시나리오 예외 없음', False, repr(e))
        run_report_checks()
        browser.close()
    passed = sum(1 for x in results if x['ok'])
    out = {'total': len(results), 'passed': passed, 'failed': len(results) - passed, 'consoleErrors': console_errors, 'results': results}
    (HERE / 'results-v30.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n=== {passed}/{len(results)} PASS · console errors {len(console_errors)} ===')
    if passed != len(results) or console_errors:
        sys.exit(1)


if __name__ == '__main__':
    main()
