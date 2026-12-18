#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v29 — v28(한국 정자 획순 100%) 전체 회귀 + 오프라인 중국어 발음 스프라이트 검증 (Playwright 390×844 · 320px)
⓿ 데이터: 1,800자 전수 — kr 애니메이션 획수 = 한국 정자 획수 1,800/1,800(100%) · 어문회 21/21
   · 사전 획수 안내(dict) 0건 · 남은 글자 0건
① 한국 정자 획순 대조: 12자(慨·槪·旣·屛·殺·御·與·譽·爵·奬·響·戱) + 隣 — 화면 획수 = 사전 획수
① 데이터: 1,800자 전수(한국 정자 획수 vs 중국 애니메이션 획수 221자 → 221자 전부 해결) · 어문회 21자 · HSK 655자
② 한자 급수 메뉴: 기본 = 🇰🇷 한국 획순, 탭으로 🇨🇳 중국 획순 전환 (실제 획 순서·획수·경로가 다름을 DOM으로 확인)
③ 차이 배지: 획순 다름(必) · 자형 다름(草·飮·者·飯·成·慨) · 같음(日)
④ 따라 쓰기: 기본 한국 획순 · 획순 힌트도 한국 자료
⑤ HSK 메뉴: 기본 = 🇨🇳 중국 획순, 탭으로 🇰🇷 한국 획순 전환 (饮→飮 · 学→學 · 冰→氷 · 必须 必)
⑥ 320px 넘침 0 · 모의고사 중 비노출 · 오프라인(v29 캐시) · 이전 수정사항 보존
실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v29/verify_v29.py
"""
import os, sys, json, pathlib, threading, http.server, socketserver, functools, time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8881
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'
MINI_PORT = 8882
MINI_BASE = f'http://127.0.0.1:{MINI_PORT}/mini-apps/hanja-chinese/index.html'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
httpd2 = socketserver.TCPServer(('127.0.0.1', MINI_PORT), functools.partial(Quiet, directory='/workspace'))
threading.Thread(target=httpd2.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

results = []
console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]))


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / name))


def wait_for(fn, timeout=8.0, interval=0.1):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            v = fn()
            if v: return v
        except Exception:
            pass
        time.sleep(interval)
    return None


def open_sheet(pg, ch):
    pg.evaluate("(c) => window.__hanjaApp.openHanja(c)", ch)
    pg.wait_for_timeout(260)


def panel_state(pg, root='#soPanel'):
    return pg.evaluate("""(root) => {
      const p = document.querySelector(root);
      if (!p) return null;
      const a = p.querySelector('.so-anim');
      const lead = p.querySelector('.so-lead');
      const badge = p.querySelector('.so-diff');
      const paths = [...p.querySelectorAll('.so-stroke')].map(e => e.getAttribute('d'));
      const masks = [...p.querySelectorAll('.so-mp')].map(e => e.getAttribute('d'));
      const tabs = [...p.querySelectorAll('.so-tab')].map(b => ({ lang: b.getAttribute('data-solang'), on: b.getAttribute('aria-selected'), text: b.innerText.trim() }));
      return a ? {
        orig: a.getAttribute('data-orig'), ch: a.getAttribute('data-ch'), ctx: a.getAttribute('data-ctx'), lang: a.getAttribute('data-lang'),
        n: p.querySelectorAll('.so-stroke').length, count: (p.querySelector('[data-so=count]') || {}).innerText || '',
        lead: lead ? lead.innerText.replace(/\\s+/g, ' ').trim() : '',
        badge: badge ? (badge.querySelector('.so-diff-b') || {}).innerText.trim() : '',
        note: badge && badge.querySelector('.so-diff-n') ? badge.querySelector('.so-diff-n').innerText.replace(/\\s+/g, ' ').trim() : '',
        warn: badge && badge.querySelector('.so-diff-w') ? badge.querySelector('.so-diff-w').innerText.replace(/\\s+/g, ' ').trim() : '',
        tabs: tabs, paths: paths, masks: masks
      } : null;
    }""", root)


def w320(pg, sel):
    return pg.evaluate("""(sel) => {
      const out = [];
      document.querySelectorAll(sel).forEach(e => {
        const r = e.getBoundingClientRect();
        if (r.width > 0 && e.scrollWidth > e.clientWidth + 1) out.push({ t: (e.innerText || '').replace(/\\s+/g, ' ').slice(0, 40), sw: e.scrollWidth, cw: e.clientWidth });
      });
      return out;
    }""", sel)


def run_public(browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR')
    ctx.add_init_script("try { delete window.speechSynthesis; } catch (e) {} try { delete Window.prototype.speechSynthesis; } catch (e) {}")
    pg = ctx.new_page()
    reqs, errs = [], []
    pg.on('console', lambda m: (errs.append(m.text), console_errors.append('console: ' + m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append('pageerror: ' + str(e)), console_errors.append('pageerror: ' + str(e))))
    pg.on('request', lambda r: reqs.append(r.url))

    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(450)
    chk('v29 로드 · APP_VERSION=v29', pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v29',
        pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion"))
    html = pg.content()
    chk('공개 PWA에 🧪 테스트 리모컨 미주입(0건)', 'hj-test-remote-core' not in html and pg.evaluate("() => typeof window.__hjTestRemote === 'undefined'"))
    chk('하단 버전 표기 v29 (2026-12-18 v29 검수)', 'v29 검수' in pg.evaluate("() => (document.getElementById('appVer')||{}).textContent || ''"),
        pg.evaluate("() => (document.getElementById('appVer')||{}).textContent || ''"))

    # ---------- ① 데이터 전수 점검 (1,800자 · 어문회 21자 · HSK) ----------
    ok = pg.evaluate("() => window.__hanjaApp.loadStrokeAll()")
    wait_for(lambda: pg.evaluate("() => window.__hanjaApp.loadStrokeAll()") if False else True, 0.1)
    pg.wait_for_function("() => !!window.HJ_STROKES && !!window.HJ_STROKES_KR && !!window.HJ_STROKE_INFO", timeout=30000)
    chk('필순 자료 로드(cn 4.56MB + kr 신규 + 차이표) · 프리캐시 파일', ok is True and pg.evaluate("() => window.__hanjaApp.loadStrokeAll()") is not None)
    stat = pg.evaluate("""() => {
      const A = window.__hanjaApp, H = A.data.hanja, KR = window.HJ_STROKES_KR, INFO = window.HJ_STROKE_INFO || {};
      const krEntries = Object.keys(KR).filter(k => k !== '__meta').length;
      let cnMismatch = [], fixed = [], resid = [], krEqH = 0, noNote = [], badKind = [];
      const kinds = {};
      H.forEach(h => {
        const c = h.trad, cn = A.strokeDataFor(c), r = A.strokeResolve(c, 'kr', 'hanja');
        const info = INFO[c]; const k = info ? info.k : 'same'; kinds[k] = (kinds[k] || 0) + 1;
        const cnN = cn ? cn.s.length : -1, krN = r && r.D ? r.D.s.length : -1;
        if (cnN !== h.strokes) { cnMismatch.push(c); if (krN === h.strokes) fixed.push(c); else resid.push([c, h.strokes, krN]); }
        if (krN === h.strokes) krEqH++;
        if (k !== 'same' && (!info || !info.note || info.note.length < 4)) noNote.push(c);
        if (k !== 'same' && !r) badKind.push(c);
      });
      // 어문회 추가 21자
      const extra = A.officialExtra || window.HJ_OFFICIAL_EXTRA || [];
      let exMis = [], exFix = [], exRes = [];
      extra.forEach(h => {
        const c = h.trad, cn = A.strokeDataFor(c), r = A.strokeResolve(c, 'kr', 'hanja');
        const cnN = cn ? cn.s.length : -1, krN = r && r.D ? r.D.s.length : -1;
        if (cnN !== h.strokes) { exMis.push(c); if (krN === h.strokes) exFix.push(c); else exRes.push([c, h.strokes, krN]); }
      });
      // HSK 655자
      const chars = new Set(); (A.data.hsk || []).forEach(h => String(h.w || '').split('').forEach(c => chars.add(c)));
      let hskDiff = 0, hskSame = 0, hskNoData = [];
      chars.forEach(c => {
        const ko = A.koInfoOf(c);
        if (ko.differs) { hskDiff++; const r = A.strokeResolve(c, 'kr', 'hsk'); if (!r || !r.D) hskNoData.push(c); }
        else hskSame++;
      });
      const infoCount = Object.keys(INFO).length;
      return { krEntries: krEntries, metaCount: (KR.__meta || {}).count, krFileLen: 0, infoCount: infoCount,
               kinds: kinds, cnMismatch: cnMismatch.length, fixed: fixed.length, resid: resid, krEqH: krEqH,
               noNote: noNote.length, badKind: badKind.length,
               exMis: exMis, exFix: exFix, exRes: exRes, hskChars: chars.size, hskDiff: hskDiff, hskSame: hskSame, hskNoData: hskNoData.length };
    }""")
    chk('데이터: kr 별도 저장 글자 = 383자 · 차이표 402항목', stat['krEntries'] == 383 and stat['metaCount'] == 383 and stat['infoCount'] == 402, stat)
    chk('데이터: 1,800자 전수 — 한국 정자 획수 ≠ 중국 애니메이션 획수 = 221자', stat['cnMismatch'] == 221, stat['cnMismatch'])
    chk('데이터: 그 221자 전부 한국 정자 획수에 맞는 kr 애니메이션 = 221자', stat['fixed'] == 221, stat['fixed'])
    chk('데이터: 1,800자 중 kr 애니메이션 획수 = 한국 정자 획수 1,800자(100.0%)', stat['krEqH'] == 1800, stat['krEqH'])
    chk('데이터: 남은 글자 0건 (사전 획수 안내 dict 0건)', stat['resid'] == [] and stat['kinds'].get('dict', 0) == 0, stat['resid'])
    chk('데이터: 차이 글자 모두 설명 문장 존재(빈 설명 0)', stat['noNote'] == 0 and stat['badKind'] == 0, stat)
    chk('데이터: 어문회 추가 21자 — 불일치 4자(朗·阿·週·隣) 전부 해결 · 남은 0', set(stat['exMis']) == {'阿', '隣', '朗', '週'} and set(stat['exFix']) == {'阿', '隣', '朗', '週'} and stat['exRes'] == [], (stat['exMis'], stat['exFix'], stat['exRes']))
    chk('데이터: HSK 655자 — 한국 정자 자형 다름 239자 · 같은 자형 416자 · kr 자료 누락 0', stat['hskChars'] == 655 and stat['hskDiff'] == 239 and stat['hskSame'] == 416 and stat['hskNoData'] == 0, stat)
    kinds = stat['kinds']
    chk('데이터: 글자 종류 분류 (획순 다름 144 · 자형/획수 다름 234 · 같음 1420 · 자형 대체 2 · 사전 획수 안내 0)',
        kinds.get('order') == 144 and kinds.get('glyph') == 234 and kinds.get('same', 0) == 1420 and kinds.get('alias', 0) == 2 and kinds.get('dict', 0) == 0, kinds)
    # 파일 크기(미니앱 5MB 제한) · 외부 URL 없음
    kr_js = pathlib.Path('/workspace/work/happystudy/hanja-chinese/data-strokes-kr.js').read_text(encoding='utf-8')
    chk('data-strokes-kr.js < 5MB · 외부 CDN URL 0건', len(kr_js.encode('utf-8')) < 5 * 1024 * 1024 and '://' not in kr_js, len(kr_js))

    # ---------- ② 한자 급수 메뉴 — 상세 시트 (기본 한국 획순) ----------
    pg.click('#tsEnter')
    pg.wait_for_timeout(650)
    open_sheet(pg, '草')
    pre = pg.evaluate("""() => { const b = document.getElementById('soBlock');
      return { lead: (b.querySelector('.so-lead') || {}).innerText.replace(/\\s+/g, ' ').trim(), badge: (b.querySelector('.so-diff-b') || {}).innerText.trim(),
               btn: document.getElementById('soOpen').innerText.replace(/\\s+/g, ' ').trim() }; }""")
    chk('② 草: 열기 전 — 🇰🇷 한국 획순 · 한국 정자 10획 · 중국 표준 9획', '한국 획순' in pre['lead'] and '한국 정자 10획' in pre['lead'] and '중국 표준 9획' in pre['lead'], pre['lead'])
    chk('② 草: 열기 전 배지 "한국·중국 획순(자형)이 달라요"', '한국·중국 획순(자형)이 달라요' in pre['badge'], pre['badge'])
    chk('② 草: 버튼 "필순 보기 · 한국 획순 · 중국 획순"', '한국 획순 · 중국 획순' in pre['btn'], pre['btn'])
    shot(pg, '01-sheet-cao-before.png')

    pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=12)
    pg.wait_for_timeout(900)
    kr = panel_state(pg)
    chk('② 草: 열면 기본 = 🇰🇷 한국 획순 (data-lang=kr, 첫 탭 활성)', kr and kr['lang'] == 'kr' and kr['tabs'][0]['lang'] == 'kr' and kr['tabs'][0]['on'] == 'true' and '한국 획순' in kr['tabs'][0]['text'], kr and kr['tabs'])
    chk('② 草: 한국 획순 애니메이션 = 10획(한국 정자와 일치) · 카운터 "/ 10획"', kr['n'] == 10 and kr['count'].endswith('/ 10획'), (kr['n'], kr['count']))
    chk('② 草: 한국 획순 안내 "한국은 艹를 4획… 중국 표준은 3획"', '艹' in kr['note'] and '4획' in kr['note'] and '3획' in kr['note'], kr['note'])
    shot(pg, '02-sheet-cao-kr.png')

    pg.click('#soPanel .so-tab[data-solang="cn"]')
    pg.wait_for_timeout(900)
    cn = panel_state(pg)
    chk('② 草: 🇨🇳 중국 획순 탭 전환 — 9획으로 실제 바뀜', cn['lang'] == 'cn' and cn['n'] == 9 and cn['count'].endswith('/ 9획') and cn['tabs'][1]['on'] == 'true', (cn['n'], cn['count']))
    chk('② 草: 전환 뒤 실제 획 경로가 다름(한국 10개 ↔ 중국 9개, 경로 목록 불일치)', cn['paths'] != kr['paths'] and len(kr['paths']) == 10 and len(cn['paths']) == 9)
    chk('② 草: 중국 탭 안내도 같은 차이 설명 · 배지 유지', '한국·중국 획순(자형)이 달라요' in cn['badge'] and '艹' in cn['note'] and '중국 표준 9획' in cn['lead'], (cn['lead'], cn['badge']))
    shot(pg, '03-sheet-cao-cn.png')

    # 必 — 획 순서만 다른 글자 (자형 같음)
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    open_sheet(pg, '必')
    pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10)
    pg.wait_for_timeout(800)
    bi_kr = panel_state(pg)
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(800)
    bi_cn = panel_state(pg)
    chk('② 必: 기본 한국 5획 · 배지 "한국·중국 획순이 달라요"', bi_kr['lang'] == 'kr' and bi_kr['n'] == 5 and '한국·중국 획순이 달라요' in bi_kr['badge'], (bi_kr['badge'], bi_kr['lead']))
    chk('② 必: 중국도 5획이지만 첫 획 경로·순서가 한국과 다름', bi_cn['n'] == 5 and bi_cn['paths'] != bi_kr['paths'] and bi_cn['masks'] != bi_kr['masks'], (bi_kr['paths'][0][:30], bi_cn['paths'][0][:30]))
    chk('② 必: 어느 획이 다른지 설명("2번째에 왼쪽 삐침" ↔ "중국은 같은 2번째에")', '한국은 2번째에' in bi_kr['note'] and '중국은 같은 2번째에' in bi_kr['note'], bi_kr['note'])
    shot(pg, '04-sheet-bi-kr.png')
    pg.click('#soPanel .so-tab[data-solang="kr"]'); pg.wait_for_timeout(700)
    shot(pg, '04b-sheet-bi-kr-active.png')

    # 日 — 같은 글자
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    open_sheet(pg, '日')
    pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10)
    pg.wait_for_timeout(700)
    il_kr = panel_state(pg)
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(700)
    il_cn = panel_state(pg)
    chk('② 日: 같음 배지 "한국·중국 획순이 같아요" · 두 탭 모두 4획 동일', '한국·중국 획순이 같아요' in il_kr['badge'] and '한국·중국 획순이 같아요' in il_cn['badge'] and il_kr['n'] == 4 and il_cn['n'] == 4 and il_kr['note'] == '' and il_cn['note'] == '', (il_kr['badge'], il_cn['badge']))
    shot(pg, '05-sheet-il-same.png')

    # 飮 — 자형 다른 39자 (한국 정자 13획 ↔ 중국 12획)
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    open_sheet(pg, '飮')
    pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10)
    pg.wait_for_timeout(800)
    eum_kr = panel_state(pg)
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(700)
    eum_cn = panel_state(pg)
    chk('② 飮: 한국 획순 13획(飮) · 중국 획순 12획(飲) · 획 경로 다름', eum_kr['n'] == 13 and eum_cn['n'] == 12 and eum_kr['paths'] != eum_cn['paths'], (eum_kr['n'], eum_cn['n']))
    chk('② 飮: 수정된 설명 유지(오른쪽은 欠 · 왼쪽 食 9획 ↔ 飠 8획)', '오른쪽은 欠' in eum_kr['note'] and '왼쪽 食' in eum_kr['note'] and '今' not in eum_kr['note'], eum_kr['note'])
    shot(pg, '06-sheet-eum-kr.png')

    # 한국 정자 보정 글자 — 者 · 飯 · 成 · 降 · 過
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    open_sheet(pg, '者'); pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10); pg.wait_for_timeout(500)
    zhe = panel_state(pg)
    chk('② 者(丶): 한국 9획 vs 중국 8획 · 점(丶) 설명', zhe['n'] == 9 and '점(丶)' in zhe['note'], (zhe['n'], zhe['note']))
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    open_sheet(pg, '飯'); pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10); pg.wait_for_timeout(500)
    fan = panel_state(pg)
    chk('② 飯(밥식변 9획): 한국 13획 vs 중국 12획 · 𩙿 9획 설명', fan['n'] == 13 and '밥식변' in fan['note'] and '9획' in fan['note'], (fan['n'], fan['note']))
    shot(pg, '07-sheet-fan-kr.png')
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    open_sheet(pg, '成'); pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10); pg.wait_for_timeout(500)
    seong = panel_state(pg)
    chk('② 成: 한국 7획 vs 중국 6획 · 丁 두 획 설명', seong['n'] == 7 and '7획' in seong['note'] and '6획' in seong['note'], (seong['n'], seong['note']))
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)

    # v29: 남은 12자 + 隣 — 화면 획수 = 사전 획수 (사전 획수 안내 0건)
    # 隣 은 어문회 추가 글자라 학습 그리드 시트가 없다 → 아래에서 자료 수준으로 따로 확인한다
    V29_EXPECT = {'慨': 14, '槪': 15, '旣': 11, '屛': 11, '殺': 11, '御': 12,
                  '與': 14, '譽': 21, '爵': 18, '奬': 14, '響': 22, '戱': 16}
    v29_bad = []
    for c, n in V29_EXPECT.items():
        open_sheet(pg, c); pg.click('#soOpen')
        wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10)
        pg.wait_for_timeout(420)
        st = panel_state(pg)
        if not st or st['n'] != n or ('한국 정자 ' + str(n) + '획') not in st['lead']:
            v29_bad.append((c, st['n'] if st else None, n, st['lead'] if st else ''))
        if c == '慨':
            gae = st
        pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(120)
    chk('② v29 12자: 화면 획수 = 사전 획수 (12/12) · "애니메이션 N획" 안내 0건', v29_bad == [], v29_bad)
    rin = pg.evaluate("""() => { const A = window.__hanjaApp; const r = A.strokeResolve('隣', 'kr', 'hanja');
        const info = window.HJ_STROKE_INFO['隣'];
        return { n: r && r.D ? r.D.s.length : -1, kind: r ? r.kind : '', note: r ? r.note : '', h: info && info.h }; }""")
    chk('② 隣(어문회 추가): 한국 획순 15획 = 사전 획수 · 자형 배지 · 설명 있음', rin['n'] == 15 and rin['h'] == 15 and rin['kind'] == 'glyph' and '阝' in rin['note'], rin)
    chk('② 慨: 🈶 자형 배지 · 한국 정자 14획 · 설명에 忄+旣', '한국·중국 획순(자형)이 달라요' in gae['badge'] and '한국 정자 14획' in gae['lead'] and '旣' in gae['note'] and '애니메이션' not in gae['lead'], (gae['badge'], gae['lead'], gae['note']))
    # 鬪: 한국 20획 정자 획순 (v26에서 중국 10획만 있던 것)
    open_sheet(pg, '鬪'); pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10); pg.wait_for_timeout(500)
    tu_kr = panel_state(pg)
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(500)
    tu_cn = panel_state(pg)
    chk('② 鬪: 한국 획순 20획(鬪 전체) ↔ 중국 10획(鬥만) · 경고 없이 한국 정자 표시', tu_kr['n'] == 20 and tu_cn['n'] == 10 and tu_kr['warn'] == '', (tu_kr['n'], tu_cn['n'], tu_kr['warn']))
    shot(pg, '08-sheet-tu-kr.png')
    pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)

    # ---------- ③ 따라 쓰기 (기본 한국 획순 + 힌트) ----------
    pg.evaluate("() => window.__hanjaApp.openTrain('write')")
    pg.wait_for_timeout(300)
    pg.evaluate("""() => { const A = window.__hanjaApp; const h = A.data.hanja.find(x => x.trad === '必');
        A.train.wr.deck = [h]; A.train.wr.i = 0; A.renderWrite(); }""")
    pg.wait_for_timeout(300)
    wpre = pg.evaluate("""() => ({ sub: document.querySelector('.wrprompt .sub').innerText.replace(/\\s+/g, ' ').trim(),
        btn: document.getElementById('wrStroke').innerText.replace(/\\s+/g, ' ').trim() })""")
    chk('③ 따라 쓰기(必): 버튼 "필순 보기 · 한국 획순 · 중국 획순" · 부제 한국 5획', '한국 획순 · 중국 획순' in wpre['btn'] and '한국 5획' in wpre['sub'], wpre)
    pg.click('#wrOrder'); pg.wait_for_timeout(700)
    hint = pg.evaluate("""() => { const b = document.getElementById('wrHintSvg');
        return { on: !b.hidden, nums: b.querySelectorAll('.hnum text').length, cx0: b.querySelector('.hnum circle') ? +b.querySelector('.hnum circle').getAttribute('cx') : -1,
                 cy0: b.querySelector('.hnum circle') ? +b.querySelector('.hnum circle').getAttribute('cy') : -1 }; }""")
    kr_first = pg.evaluate("""() => { const A = window.__hanjaApp; const r = A.strokeResolve('必', 'kr', 'hanja');
        const cn = A.strokeDataFor('必'); return { kx: r.D.m[0][0][0], ky: 900 - r.D.m[0][0][1], cx: cn.m[0][0][0], cy: 900 - cn.m[0][0][1] }; }""")
    chk('③ 따라 쓰기 ① 획순 힌트 = 한국 획순 자료(5획, 첫 번호가 한국 첫 획)', hint['on'] and hint['nums'] == 5 and abs(hint['cx0'] - kr_first['kx']) < 1 and abs(hint['cy0'] - kr_first['ky']) < 1, (hint, kr_first))
    pg.click('#wrOrder'); pg.wait_for_timeout(150)
    pg.click('#wrStroke')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#wrSo .so-stroke')"), timeout=10)
    pg.wait_for_timeout(800)
    ws = panel_state(pg, '#wrSo')
    chk('③ 따라 쓰기 필순: 기본 🇰🇷 한국 획순 · 배지 "획순이 달라요"', ws['lang'] == 'kr' and ws['n'] == 5 and '한국·중국 획순이 달라요' in ws['badge'], ws['badge'])
    shot(pg, '09-write-bi-kr.png')
    pg.click('#wrSo .so-tab[data-solang="cn"]'); pg.wait_for_timeout(700)
    wsc = panel_state(pg, '#wrSo')
    chk('③ 따라 쓰기 필순: 🇨🇳 중국 획순 전환 시 경로가 실제 다름', wsc['lang'] == 'cn' and wsc['paths'] != ws['paths'] and wsc['n'] == 5)
    pg.evaluate("() => window.__hanjaApp.closeTrain()"); pg.wait_for_timeout(250)

    # ---------- ④ HSK 메뉴 (기본 중국 획순) ----------
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(500)
    pg.fill('#hkSearch', '饮料')
    pg.wait_for_timeout(500)
    hbtn = pg.evaluate("() => document.querySelector('#hkList [data-hkstroke]').innerText.replace(/\\s+/g, ' ').trim()")
    chk('④ HSK 버튼 "필순 보기 · 중국 획순 · 한국 획순"', '중국 획순 · 한국 획순' in hbtn, hbtn)
    pg.click('#hkList [data-hkstroke]')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso-body .so-stroke')"), timeout=12)
    pg.wait_for_timeout(900)
    hk_cn = panel_state(pg, '#hkList .hkso-body')
    chk('④ HSK 饮料·饮: 기본 = 🇨🇳 중국 획순 (탭 순서 중국 먼저 · data-lang=cn · 7획)', hk_cn['lang'] == 'cn' and hk_cn['tabs'][0]['lang'] == 'cn' and hk_cn['tabs'][0]['on'] == 'true' and hk_cn['ch'] == '饮' and hk_cn['n'] == 7, (hk_cn['ch'], hk_cn['n'], hk_cn['tabs']))
    chk('④ HSK 饮: 배지 "한국·중국 획순(자형)이 달라요" + 한국 정자 飮 13획 안내', '한국·중국 획순(자형)이 달라요' in hk_cn['badge'] and '飮' in hk_cn['lead'] and '13획' in hk_cn['lead'] and '오른쪽은 欠' in hk_cn['note'], (hk_cn['lead'], hk_cn['note']))
    shot(pg, '10-hsk-drink-cn.png')

    pg.click('#hkList .hkso-body .so-tab[data-solang="kr"]')
    pg.wait_for_timeout(900)
    hk_kr = panel_state(pg, '#hkList .hkso-body')
    chk('④ HSK 饮 → 🇰🇷 한국 획순: 한국 정자 飮 13획으로 실제 바뀜(간체 饮 7획과 다른 글자·다른 획)', hk_kr['lang'] == 'kr' and hk_kr['ch'] == '飮' and hk_kr['n'] == 13 and hk_kr['paths'] != hk_cn['paths'], (hk_kr['ch'], hk_kr['n']))
    chk('④ HSK 饮 한국 탭 안내 "한국 정자 飮 13획 · 중국 간체 饮 7획"', '한국 정자 飮 13획' in hk_kr['lead'] and '중국 간체 饮 7획' in hk_kr['lead'], hk_kr['lead'])
    shot(pg, '11-hsk-drink-kr.png')

    # 学 → 學 (한국 정자 다른 글자) / 冰 → 氷 (39자 대조표 역방향)
    pg.fill('#hkSearch', '学习'); pg.wait_for_timeout(450)
    pg.click('#hkList [data-hkstroke]')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso-body .so-stroke')"), timeout=12)
    pg.wait_for_timeout(600)
    x_cn = panel_state(pg, '#hkList .hkso-body')
    pg.click('#hkList .hkso-body .so-tab[data-solang="kr"]'); pg.wait_for_timeout(700)
    x_kr = panel_state(pg, '#hkList .hkso-body')
    chk('④ HSK 学习·学: 중국 学 8획(기본) → 한국 學 16획 전환', x_cn['lang'] == 'cn' and x_cn['n'] == 8 and x_kr['lang'] == 'kr' and x_kr['ch'] == '學' and x_kr['n'] == 16, (x_cn['n'], x_kr['ch'], x_kr['n']))

    pg.fill('#hkSearch', '冰'); pg.wait_for_timeout(450)
    pg.click('#hkList [data-hkstroke]')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso-body .so-stroke')"), timeout=12)
    pg.wait_for_timeout(600)
    b_cn = panel_state(pg, '#hkList .hkso-body')
    pg.click('#hkList .hkso-body .so-tab[data-solang="kr"]'); pg.wait_for_timeout(700)
    b_kr = panel_state(pg, '#hkList .hkso-body')
    chk('④ HSK 冰: 중국 冰 6획(기본) → 한국 氷 5획 전환 · 39자 설명 유지', b_cn['n'] == 6 and b_kr['ch'] == '氷' and b_kr['n'] == 5 and '부수 위치' in b_kr['note'], (b_cn['n'], b_kr['ch'], b_kr['n'], b_kr['note'][:60]))

    # 必须 — 같은 자형인데 획순만 다른 必
    pg.fill('#hkSearch', '必须'); pg.wait_for_timeout(450)
    pg.click('#hkList [data-hkstroke]')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso-body .so-stroke')"), timeout=12)
    pg.wait_for_timeout(600)
    k_cn = panel_state(pg, '#hkList .hkso-body')
    pg.click('#hkList .hkso-body .so-tab[data-solang="kr"]'); pg.wait_for_timeout(700)
    k_kr = panel_state(pg, '#hkList .hkso-body')
    chk('④ HSK 必须·必: 기본 중국에서도 "획순이 달라요" 배지 · 한국 전환 시 실제 순서 다름', '한국·중국 획순이 달라요' in k_cn['badge'] and k_cn['lang'] == 'cn' and k_kr['lang'] == 'kr' and k_kr['paths'] != k_cn['paths'] and '한국은 2번째에' in k_kr['note'], (k_cn['badge'], k_kr['badge']))
    shot(pg, '12-hsk-bixu-kr.png')

    # 一点 — 같은 글자
    pg.fill('#hkSearch', '一点'); pg.wait_for_timeout(450)
    pg.click('#hkList [data-hkstroke]')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso-body .so-stroke')"), timeout=12)
    pg.wait_for_timeout(600)
    one = panel_state(pg, '#hkList .hkso-body')
    chk('④ HSK 一: "한국·중국 획순이 같아요" 배지', '한국·중국 획순이 같아요' in one['badge'], one['badge'])

    # 320px HSK
    pg.set_viewport_size({'width': 320, 'height': 640}); pg.wait_for_timeout(350)
    ov_hk = w320(pg, '#hkList .hkso *')
    chk('⑤ 320px HSK 필순 패널 넘침 0', ov_hk == [] and pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth") <= 0, ov_hk[:4])
    shot(pg, '13-hsk-320.png')
    # HSK 패널 접기
    pg.evaluate("() => { const b = document.querySelector('#hkList [data-hkstroke]'); b.click(); }")
    pg.wait_for_timeout(250)
    hk_closed = pg.evaluate("""() => { const b = document.querySelector('#hkList [data-hkstroke]'); const box = b.closest('.tcard').querySelector('.hkso');
        return { hidden: box.hidden, exp: b.getAttribute('aria-expanded'), svg: !!box.querySelector('.so-svg') }; }""")
    chk('④ HSK 필순 패널 접기(aria-expanded false · SVG 제거)', hk_closed['hidden'] and hk_closed['exp'] == 'false' and not hk_closed['svg'], hk_closed)
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(300)

    # ---------- ⑤ 320px 한자 시트·따라쓰기 넘침 0 ----------
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')"); pg.wait_for_timeout(300)
    pg.set_viewport_size({'width': 320, 'height': 640}); pg.wait_for_timeout(300)
    ov_all = []
    for c in ['草', '者', '飯', '必', '日', '鬪', '響']:
        open_sheet(pg, c)
        pg.click('#soOpen')
        wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-stroke')"), timeout=10)
        pg.wait_for_timeout(450)
        ov_all += [('kr', c, x) for x in w320(pg, '#sheetBody *')]
        pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(450)
        ov_all += [('cn', c, x) for x in w320(pg, '#sheetBody *')]
        if c == '草':
            shot(pg, '14-sheet-cao-320-kr.png')
            pg.click('#soPanel .so-tab[data-solang="kr"]'); pg.wait_for_timeout(450)
            shot(pg, '15-sheet-cao-320-cn.png')
        pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(150)
    chk('⑤ 320px 한자 상세 시트(탭·배지·안내·버튼) 넘침 0 (7자 × 양쪽 탭)', ov_all == [], ov_all[:4])
    # 따라 쓰기 320
    pg.evaluate("() => window.__hanjaApp.openTrain('write')"); pg.wait_for_timeout(350)
    pg.evaluate("""() => { const A = window.__hanjaApp; const h = A.data.hanja.find(x => x.trad === '草');
        A.train.wr.deck = [h]; A.train.wr.i = 0; A.renderWrite(); }""")
    pg.wait_for_timeout(300)
    pg.click('#wrStroke')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#wrSo .so-stroke')"), timeout=10)
    pg.wait_for_timeout(600)
    ov_wr = w320(pg, '#wrBox *, #wrSo *, .wrtools *')
    chk('⑤ 320px 따라 쓰기 필순 패널 넘침 0', ov_wr == [], ov_wr[:4])
    shot(pg, '16-write-cao-320.png')
    pg.evaluate("() => { window.__hanjaApp.closeTrain(); }"); pg.wait_for_timeout(300)
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(250)

    # ---------- ⑥ v26 수정사항 보존 (39자 대조표 설명) ----------
    notes = pg.evaluate("""() => { const A = window.__hanjaApp; const pick = (k) => { const e = A.strokeCmp(k); return e ? e.note : ''; };
        const alias = window.HJ_STROKE_ALIAS || {}; const all = Object.keys(alias).map(k => ({ k: k, note: pick(k) }));
        return { yin: pick('飮'), lin: pick('隣'), rye: pick('隷'), zha: pick('玆'), all: all }; }""")
    chk('⑥ 이전 버전 39자 설명 보존 — 飮(오른쪽 欠 · 왼쪽 食/飠) · 隣(阝 자리) · 隷(士/木) · 玆(艹)',
        '오른쪽은 欠' in notes['yin'] and '왼쪽 食' in notes['yin'] and '今' not in notes['yin'] and '阝 자리' in notes['lin'] and '왼쪽 위가 士' in notes['rye'] and '艹' in notes['zha'], notes)
    bad_note = [x['k'] for x in notes['all'] if not x['note'] or len(x['note']) < 6]
    chk('⑥ 39자 모두 대조표 설명 문장 존재(빈 설명 0)', bad_note == [], bad_note)

    # ---------- ⑦ 모의고사 중 필순 비노출 ----------
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(300)
    pg.evaluate("() => { const A = window.__hanjaApp; A.exam.mode = 'pbt'; A.exam.practice = false; A.examStart(); }")
    pg.wait_for_timeout(300)
    exam = pg.evaluate("""() => { const A = window.__hanjaApp; A.openHanja('草');
        const sheetOn = document.getElementById('sheetWrap').classList.contains('on');
        const vis = (e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
          return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity !== 0; };
        const bad = [...document.querySelectorAll('.so-svg,.so-open,.so-block,.so-panel,.so-tabs,.so-diff,.wrhint-svg,#wrStroke,#wrOrder')].filter(vis).length;
        const txt = /필순\\s*보기|획순\\s*힌트|한국 획순|중국 획순/.test(document.body.innerText);
        return { blocked: A.strokeBlocked(), sheetOn: sheetOn, bad: bad, txt: txt }; }""")
    chk('⑦ 모의고사 중 상세 시트·필순 UI 차단 유지', exam['blocked'] and not exam['sheetOn'] and exam['bad'] == 0, exam)
    chk('⑦ 모의고사 중 화면에 획순 안내 문구 0', not exam['txt'], exam)
    pg.evaluate("() => { window.__hanjaApp.examSubmit(true); window.__hanjaApp.closeTrain(); }"); pg.wait_for_timeout(350)
    chk('⑦ 모의고사 닫은 뒤 차단 해제', pg.evaluate("() => window.__hanjaApp.strokeBlocked()") is False)

    # ---------- ⑧ 오프라인 (v29 캐시) ----------
    pg.wait_for_timeout(900)
    swinfo = pg.evaluate("""async () => { try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v29');
        const ks = (await c.keys()).map(x => x.url); return { active: !!(r && r.active), n: ks.length, kr: ks.some(u => u.endsWith('data-strokes-kr.js')), info: ks.some(u => u.endsWith('data-stroke-info.js')), audio: ks.some(u => u.endsWith('data-audio-zh.js')), mp3: ks.some(u => u.endsWith('zh-sprite-1.mp3')) && ks.some(u => u.endsWith('zh-sprite-2.mp3')) }; } catch (e) { return { err: String(e) }; } }""")
    chk('⑧ 서비스워커 v29 등록 · 캐시 25건 · data-strokes-kr.js/data-stroke-info.js/data-audio-zh.js/zh-sprite-1·2.mp3 포함', swinfo.get('active') and swinfo.get('n') == 25 and swinfo.get('kr') and swinfo.get('info') and swinfo.get('audio') and swinfo.get('mp3'), swinfo)
    ctx.set_offline(True)
    pg.reload(wait_until='load')
    pg.wait_for_timeout(700)
    chk('⑧ 오프라인 재접속: v29 화면·한자 1,800자', pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v29' and pg.evaluate("() => window.__hanjaApp.data.hanja.length") == 1800)
    pg.click('#tsEnter'); pg.wait_for_timeout(600)
    pg.evaluate("() => window.__hanjaApp.openHanja('草')"); pg.wait_for_timeout(250)
    pg.click('#soOpen'); pg.wait_for_timeout(1100)
    off_kr = panel_state(pg)
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(700)
    off_cn = panel_state(pg)
    chk('⑧ 오프라인에서도 한국 草 10획 ↔ 중국 9획 전환', off_kr['n'] == 10 and off_cn['n'] == 9 and off_kr['paths'] != off_cn['paths'], (off_kr['n'], off_cn['n']))
    shot(pg, '17-offline-cao-kr.png')
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(400)
    pg.fill('#hkSearch', '饮料'); pg.wait_for_timeout(400)
    pg.click('#hkList [data-hkstroke]')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso-body .so-stroke')"), timeout=10)
    pg.wait_for_timeout(600)
    pg.click('#hkList .hkso-body .so-tab[data-solang=\"kr\"]'); pg.wait_for_timeout(700)
    off_hk = panel_state(pg, '#hkList .hkso-body')
    chk('⑧ 오프라인 HSK 饮 → 한국 飮 13획 전환', off_hk['ch'] == '飮' and off_hk['n'] == 13, (off_hk['ch'], off_hk['n']))
    # v29: 오프라인에서도 중국어 발음 스프라이트가 재생된다 (speechSynthesis 없는 WebView)
    pg.wait_for_function("() => { const A = window.__hanjaApp; const a = A.tts.audio; const b = A.tts.els[1] && A.tts.els[1].a; return !!(a && a.readyState >= 1 && a.duration > 1000 && b && b.readyState >= 1 && b.duration > 1000); }", timeout=25000)
    pg.evaluate("() => { const b = document.querySelector('#hkList .tcard [data-tts]'); if (b) b.scrollIntoView({ block: 'center' }); }"); pg.wait_for_timeout(250)
    ob = pg.evaluate("""() => { const b = document.querySelector('#hkList .tcard [data-tts]'); const r = b.getBoundingClientRect(); const e = window.__hanjaApp.audioIdx[b.dataset.tts];
        return { x: r.x + r.width / 2, y: r.y + r.height / 2, text: b.dataset.tts, e: e }; }""")
    pg.mouse.click(ob['x'], ob['y']); pg.wait_for_timeout(200)
    oa = pg.evaluate("""() => { const a = window.__hanjaApp.tts.audio; const t = document.getElementById('toast');
        return { paused: a.paused, t: a.currentTime, toastOn: t.classList.contains('on'), toast: t.textContent || '', blob: /^blob:/.test(a.src) }; }""")
    chk('⑧ 오프라인 🔊 ' + ob['text'] + ' — 스프라이트 재생 · 오류 토스트 없음',
        oa['paused'] is False and ob['e'][1] / 1000 - 0.1 <= oa['t'] <= (ob['e'][1] + ob['e'][2]) / 1000 + 0.1 and oa['blob'] and not oa['toastOn'],
        {'o': oa, 'e': ob['e']})
    pg.wait_for_timeout(600)
    ctx.set_offline(False)

    # ---------- ⑨ 요청·콘솔 ----------
    ext = [u for u in reqs if not u.startswith(f'http://127.0.0.1:{PORT}/') and not u.startswith('data:') and not u.startswith('blob:')]
    chk('⑨ 외부 CDN 요청 0건(오프라인 자기완결)', ext == [], ext[:5])
    chk('⑨ 콘솔 오류 0건', len(errs) == 0, errs[:5])
    ctx.close()


def run_mini(browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR')
    ctx.add_init_script("try { delete window.speechSynthesis; } catch (e) {} try { delete Window.prototype.speechSynthesis; } catch (e) {}")
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.goto(MINI_BASE, wait_until='load')
    pg.wait_for_timeout(500)
    html = pg.content()
    chk('미니앱 사본: v29 · 🧪 테스트 리모컨 보존(core+adapter)', pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v29' and 'hj-test-remote-core' in html and '테스트 리모컨 (피클 미니앱 전용)' in html, len(html))
    pg.click('#tsEnter'); pg.wait_for_timeout(600)
    pg.evaluate("() => window.__hanjaApp.openHanja('草')"); pg.wait_for_timeout(250)
    pg.click('#soOpen'); pg.wait_for_timeout(1200)
    st = panel_state(pg)
    pg.click('#soPanel .so-tab[data-solang="cn"]'); pg.wait_for_timeout(700)
    st2 = panel_state(pg)
    chk('미니앱 사본: 한국 草 10획 기본 ↔ 중국 9획 전환 · 콘솔 오류 0', st and st['n'] == 10 and st2['n'] == 9 and len(errs) == 0, (st and st['n'], st2 and st2['n'], errs[:3]))
    shot(pg, '18-mini-sheet-cao-kr.png')
    ctx.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            run_public(browser)
            run_mini(browser)
        finally:
            browser.close()
    passed = sum(1 for r in results if r['ok'])
    total = len(results)
    out = {'version': 'v29', 'passed': passed, 'total': total, 'consoleErrors': console_errors, 'results': results}
    (HERE / 'results-v29.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n=== v29 verify: {passed}/{total} PASS · consoleErrors {len(console_errors)} ===')
    sys.exit(0 if passed == total and not console_errors else 1)


if __name__ == '__main__':
    main()
