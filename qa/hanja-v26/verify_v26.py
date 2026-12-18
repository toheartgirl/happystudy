#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hanja-chinese v26 — P1-EDU-25-01/02 수정 검증 (필순 출처 표기 일치 · 飮/飮 설명 · 39자 부품 설명) (Playwright 390×844)
① 일반 일치 한자(日) — 한국 기준 중심, 중국과 같은 자형 안내
② 자형이 다른 39자(氷·飮·鬪·慙) — 한국 정자/중국 표준 나란히 + 애니메이션 '중국 기준 참고' 구분
③ 따라 쓰기(鬪) — 쓰기 대상은 한국 정자, 필순은 중국 참고 안내
④ HSK 단어 — 중국 표준 간체 기준 + 한국 한자(정자)와 다른 점 안내
⑤ 오프라인 재접속에서도 동일
⑥ 모의고사 중 필순 비노출(회귀)
실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v26/verify_v26.py
"""
import os, sys, json, pathlib, threading, http.server, socketserver, functools, time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8861
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'
MINI_PORT = 8862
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
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:600]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:600]))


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


def sheet_state(pg):
    return pg.evaluate("""() => {
      const A = window.__hanjaApp;
      const blk = document.getElementById('soBlock');
      const lead = blk.querySelector('.so-lead');
      const btn = document.getElementById('soOpen');
      const p = document.getElementById('soPanel');
      const cmp = p.querySelector('.so-cmp');
      const cells = cmp ? [...cmp.querySelectorAll('.cmp-cell')].map(c => c.innerText.replace(/\\s+/g, ' ').trim()) : [];
      return {
        lead: lead ? lead.innerText.replace(/\\s+/g, ' ').trim() : '',
        btn: btn ? btn.innerText.replace(/\\s+/g, ' ').trim() : '',
        meta: (document.querySelector('.metagrid') || {}).innerText.replace(/\\s+/g, ' '),
        head: (document.querySelector('.sheet-top .c') || {}).innerText,
        open: !p.hidden,
        strokes: p.querySelectorAll('.so-stroke').length,
        cnt: (p.querySelector('[data-so=count]') || {}).innerText,
        cells: cells,
        cmpNote: (cmp && cmp.querySelector('.cmp-note')) ? cmp.querySelector('.cmp-note').innerText.replace(/\\s+/g, ' ') : '',
        cmpWarn: (cmp && cmp.querySelector('.cmp-warn')) ? cmp.querySelector('.cmp-warn').innerText.replace(/\\s+/g, ' ') : '',
        note: p.querySelector('.so-note') ? p.querySelector('.so-note').innerText.replace(/\\s+/g, ' ') : '',
        tag: p.querySelector('.so-tag') ? p.querySelector('.so-tag').innerText : '',
        mode: p.querySelector('.so-anim') ? p.querySelector('.so-anim').getAttribute('data-mode') : ''
      };
    }""")


def open_sheet_char(pg, ch, shot_name=None, wait=900):
    pg.evaluate("(ch) => window.__hanjaApp.openHanja(ch)", ch)
    pg.wait_for_timeout(280)
    before = sheet_state(pg)
    pg.click('#soOpen')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#soPanel .so-svg')"), timeout=8)
    pg.wait_for_timeout(wait)
    st = sheet_state(pg)
    if shot_name:
        shot(pg, shot_name)
    return before, st


def run_public(browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    reqs, errs = [], []
    pg.on('console', lambda m: (errs.append(m.text), console_errors.append('console: ' + m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append('pageerror: ' + str(e)), console_errors.append('pageerror: ' + str(e))))
    pg.on('request', lambda r: reqs.append(r.url))

    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(400)
    chk('v26 로드 · APP_VERSION/표기 v26', pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v26',
        pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion"))
    html = pg.content()
    chk('공개 PWA에 테스트 리모컨 미주입(0건)', 'hj-test-remote-core' not in html and pg.evaluate("() => typeof window.__hjTestRemote === 'undefined'"))
    chk('서비스워커 v26 등록·제어', pg.evaluate("""async () => {
        try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v26');
          const ks = (await c.keys()).map(x => x.url);
          return !!(r && r.active) && ks.some(u => u.endsWith('data-strokes.js'));
        } catch (e) { return false; }
      }""") is True)

    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)

    # ---------- ① 일반 일치 한자 日 ----------
    before, st = open_sheet_char(pg, '日', '01-sheet-il-same.png', wait=1000)
    chk('① 日: 열기 전 필순 버튼 "필순 보기 · 중국 필순 참고"', '필순 보기' in before['btn'] and '중국 필순 참고' in before['btn'], before['btn'])
    chk('① 日: 열기 전 안내 "필순 자료 · 중국 기준 / 한국 정자 4획"', '중국 기준' in before['lead'] and '한국 정자 4획' in before['lead'], before['lead'])
    chk('① 日: 비교 상자 없음 · 총획에 중국 획수 없음', st['cells'] == [] and '중국' not in (before['meta'] or ''), (st['cells'], before['meta']))
    chk('① 日: 패널 태그 "한국·중국 같은 자형" + 한국 정자 4획', st['tag'] == '한국·중국 같은 자형' and '한국 정자 4획' in st['note'], (st['tag'], st['note']))
    chk('① 日: 패널 안내도 애니메이션 출처를 중국 표준 자료로 밝힘', '중국 표준 자료(hanzi-writer) 기준' in st['note'], st['note'])
    chk('① 日: "중국 표준 4획 — 자형이 같아요" 안내', '중국 표준 4획' in st['note'] and '자형이 같아요' in st['note'], st['note'])
    chk('① 日: 애니메이션 4획 렌더 · 재생', st['strokes'] == 4 and st['cnt'] not in ('0 / 4획', '4 / 4획'), (st['strokes'], st['cnt']))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")

    # ---------- ①-2 320px 좁은 화면: 바뀐 버튼 글자가 넘치지 않는지 ----------
    pg.set_viewport_size({'width': 320, 'height': 568})
    pg.wait_for_timeout(300)
    open_sheet_char(pg, '日', '01b-sheet-il-320.png', wait=300)
    fit = pg.evaluate("""() => { const b = document.getElementById('soOpen'); const r = b.getBoundingClientRect();
        const em = b.querySelector('em'); const er = em ? em.getBoundingClientRect() : null;
        return { w: r.width, sw: b.scrollWidth, cw: b.clientWidth, h: r.height,
                 docW: document.documentElement.scrollWidth, vw: window.innerWidth,
                 txt: b.innerText.replace(/\\s+/g, ' ').trim(), emOver: er ? (er.right > r.right + 1 || er.bottom > r.bottom + 1) : null }; }""")
    chk('① 320px: 필순 버튼·배지가 상자 안에 들어옴(넘침 0)', fit['sw'] <= fit['cw'] + 1 and not fit['emOver'] and fit['docW'] <= fit['vw'] + 1, fit)
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.evaluate("() => window.__hanjaApp.openTrain('write')")
    pg.wait_for_timeout(400)
    wf = pg.evaluate("""() => { const b = document.getElementById('wrStroke'); const r = b.getBoundingClientRect();
        const em = b.querySelector('em'); const er = em ? em.getBoundingClientRect() : null;
        const row = b.closest('.wrtools');
        return { sw: b.scrollWidth, cw: b.clientWidth, h: r.height, em: em ? em.textContent : '',
                 emOver: er ? (er.right > r.right + 1 || er.bottom > r.bottom + 1) : null,
                 rowOver: row ? row.scrollWidth > row.clientWidth + 1 : null }; }""")
    chk('① 320px: 따라 쓰기 필순 버튼도 넘침 0 · "중국 필순 참고" 표시', wf['sw'] <= wf['cw'] + 1 and not wf['emOver'] and not wf['rowOver'] and '중국 필순 참고' in wf['em'], wf)
    shot(pg, '01c-write-320.png')
    pg.evaluate("() => window.__hanjaApp.closeTrain()")
    pg.set_viewport_size({'width': 390, 'height': 844})
    pg.wait_for_timeout(350)

    # ---------- ② 자형이 다른 39자 ----------
    cases = {
        '氷': dict(cn='冰', kr=5, cn_n=6, note_kw='水 위에 점', warn=False),
        '飮': dict(cn='飲', kr=13, cn_n=12, note_kw='오른쪽은 欠', warn=False),  # 2026-12-18 정정: 오른쪽은 둘 다 欠, 왼쪽 食/飠 자형이 다르다
        '鬪': dict(cn='鬥', kr=20, cn_n=10, note_kw='앞부분 鬥만', warn=True),
        '慙': dict(cn='慚', kr=15, cn_n=14, note_kw='부품 배치', warn=False),
    }
    for i, (ch, c) in enumerate(cases.items()):
        before, st = open_sheet_char(pg, ch, f'02-sheet-{i+1}-{ch}.png', wait=900)
        ok_lead = '중국 자형 다름' in before['lead'] and f"한국 정자 {c['kr']}획" in before['lead'] and f"중국 표준자 {c['cn']} {c['cn_n']}획" in before['lead']
        chk(f'② {ch}: 열기 전 "중국 자형 다름 · 한국 정자 {c["kr"]}획 · 중국 표준자 {c["cn"]} {c["cn_n"]}획"', ok_lead, before['lead'])
        chk(f'② {ch}: 총획 표시 "한국 {c["kr"]}획 · 중국 표준 {c["cn_n"]}획"', f"{c['kr']}획" in before['meta'] and f"중국 표준 {c['cn_n']}획" in before['meta'], before['meta'])
        chk(f'② {ch}: 필순 버튼 "중국 필순 참고"', '중국 필순 참고' in before['btn'], before['btn'])
        chk(f'② {ch}: 한국 정자/중국 표준 두 칸 나란히', len(st['cells']) == 2 and '한국 정자' in st['cells'][0] and '중국 표준' in st['cells'][1]
            and str(c['kr']) in st['cells'][0] and str(c['cn_n']) in st['cells'][1], st['cells'])
        chk(f'② {ch}: 차이 설명 "{c["note_kw"]}"', c['note_kw'] in (st['cmpNote'] + st['cmpWarn']), (st['cmpNote'], st['cmpWarn']))
        chk(f'② {ch}: 애니메이션 = 중국 기준 {c["cn_n"]}획 · 참고 구분 문구', st['strokes'] == c['cn_n'] and '중국 기준 필순 참고 보기' in st['cmpWarn'], (st['strokes'], st['cmpWarn']))
        if c['warn']:
            chk(f'② {ch}: 애니메이션이 학습 글자와 다르다는 경고', '鬪 전체(20획)가 아니라' in st['cmpWarn'], st['cmpWarn'])
        else:
            chk(f'② {ch}: 경고 상자 없이 차이 설명만', '다른 글자예요' not in st['cmpWarn'], st['cmpWarn'])
        pg.evaluate("() => window.__hanjaApp.sheetClose()")

    # 39자 전체가 대조표에 있는지 (데이터 정합)
    cov = pg.evaluate("""() => {
        const A = window.__hanjaApp, alias = window.HJ_STROKE_ALIAS || {};
        const keys = Object.keys(alias);
        const missing = keys.filter(k => !A.strokeCmp(k));
        const bad = keys.filter(k => A.strokeCmp(k) && (A.strokeCmp(k).cn !== alias[k]));
        const cnt = keys.filter(k => { const e = A.data.hanja.find(x => x.trad === k); return e && A.strokeCmp(k) && A.strokeCmp(k).n !== e.strokes; }).length;
        return { alias: keys.length, missing: missing, bad: bad, diffCount: cnt };
    }""")
    chk('② 이체자 매핑 39자 모두 대조표에 있음(중국 자형 일치)', cov['alias'] == 39 and not cov['missing'] and not cov['bad'], cov)
    chk('② 앱 1,800자 안에서 애니 획수와 한국 획수가 다른 39자 = 23자 중 22자(隣은 1,800자 밖)', cov['diffCount'] == 22, cov)

    # P1-EDU-25-02: 39자 설명 전수 — 좌/우 부품 위치가 틀린 설명이 남아 있지 않은지
    notes = pg.evaluate("""() => {
        const A = window.__hanjaApp;
        const pick = (k) => { const e = A.strokeCmp(k); return e ? e.note : ''; };
        const alias = window.HJ_STROKE_ALIAS || {};
        const all = Object.keys(alias).map(k => ({ k: k, cn: alias[k], note: pick(k) }));
        return { yin: pick('飮'), lin: pick('隣'), rye: pick('隷'), zha: pick('玆'), all: all };
    }""")
    chk('② 飮 설명: 두 글자 모두 오른쪽은 欠 · 왼쪽 食/飠 자형 차이', '오른쪽은 欠' in notes['yin'] and '왼쪽 食' in notes['yin'] and '今' not in notes['yin'], notes['yin'])
    chk('② 隣 설명: 阝 자리(부수 위치)가 다르다', '阝 자리' in notes['lin'] and '오른쪽 粦의 아래' not in notes['lin'], notes['lin'])
    chk('② 隷 설명: 왼쪽 위 士/木 부품이 다르다(아래 隶 아님)', '왼쪽 위가 士' in notes['rye'] and '아래 隶의 모양' not in notes['rye'], notes['rye'])
    bad_note = [x['k'] for x in notes['all'] if not x['note'] or len(x['note']) < 6]
    chk('② 39자 모두 설명 문장이 있음(빈 설명 0)', not bad_note, bad_note)

    # ---------- ③ 따라 쓰기 ----------
    pg.evaluate("() => window.__hanjaApp.openTrain('write')")
    pg.wait_for_timeout(350)
    pg.evaluate("""() => { const A = window.__hanjaApp; const h = A.data.hanja.find(x => x.trad === '鬪');
        A.train.wr.deck = [h]; A.train.wr.i = 0; A.renderWrite(); }""")
    pg.wait_for_timeout(350)
    w = pg.evaluate("""() => { const g = (id) => document.getElementById(id);
        return { sub: document.querySelector('.wrprompt .sub').innerText.replace(/\\s+/g, ' ').trim(),
                 btn: g('wrStroke').innerText.replace(/\\s+/g, ' ').trim(), ask: document.querySelector('.wrprompt .ask').innerText }; }""")
    chk('③ 따라 쓰기(鬪): 부제 "한국 20획 · 중국 10획"', '한국 20획' in w['sub'] and '중국 10획' in w['sub'], w['sub'])
    chk('③ 따라 쓰기(鬪): 버튼 "필순 보기 · 중국 필순 참고"', '중국 필순 참고' in w['btn'], w['btn'])
    pg.click('#wrStroke')
    wait_for(lambda: pg.evaluate("() => !!document.querySelector('#wrSo .so-svg')"), timeout=8)
    pg.wait_for_timeout(800)
    ws = pg.evaluate("""() => { const p = document.getElementById('wrSo'); const cmp = p.querySelector('.so-cmp');
        return { n: p.querySelectorAll('.so-stroke').length,
                 note: (cmp && cmp.querySelector('.cmp-note')) ? cmp.querySelector('.cmp-note').innerText.replace(/\\s+/g, ' ') : '',
                 warn: (cmp && cmp.querySelector('.cmp-warn')) ? cmp.querySelector('.cmp-warn').innerText.replace(/\\s+/g, ' ') : '',
                 cnt: p.querySelector('[data-so=count]').innerText }; }""")
    chk('③ 따라 쓰기: 쓰는 글자는 한국 정자(鬪), 필순은 중국 기준 참고 10획', ws['n'] == 10 and '鬪 전체(20획)가 아니라' in ws['warn'] and '중국 기준 필순 참고 보기' in ws['warn'], ws)
    shot(pg, '03-write-鬪-cmp.png')
    pg.evaluate("() => window.__hanjaApp.closeTrain()")
    pg.wait_for_timeout(250)

    # ---------- ④ HSK ----------
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(400)
    btn0 = pg.evaluate("""() => { const b = document.querySelector('#hkList [data-hkstroke]');
        return b ? { text: b.innerText.replace(/\\s+/g, ' ').trim(), exp: b.getAttribute('aria-expanded'), vis: !!(b.offsetWidth || b.offsetHeight) } : null; }""")
    chk('④ HSK 카드마다 "필순 보기 · 중국 간체 기준" 버튼', btn0 and '필순 보기' in btn0['text'] and '중국 간체 기준' in btn0['text'] and btn0['vis'], btn0)

    def hsk_word(pg, word, chips_idx, shot_name=None):
        pg.fill('#hkSearch', word)
        pg.wait_for_timeout(300)
        pg.evaluate("() => { const b = document.querySelector('#hkList [data-hkstroke]'); if (b) b.click(); }")
        wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso .so-svg')"), timeout=10)
        out = []
        n = pg.evaluate("() => document.querySelectorAll('#hkList .tcard:first-child .hkchip').length")
        for i in chips_idx:
            pg.evaluate("(i) => document.querySelectorAll('#hkList .tcard:first-child .hkchip')[i].click()", i)
            pg.wait_for_timeout(450)
            out.append(pg.evaluate("""() => { const box = document.querySelector('#hkList .tcard:first-child .hkso');
                const a = box.querySelector('.so-anim'); const cmp = a.querySelector('.so-cmp');
                return { ch: a.getAttribute('data-ch'), mode: a.getAttribute('data-mode'), n: a.querySelectorAll('.so-stroke').length,
                         hsoLead: box.querySelector('.so-lead') ? box.querySelector('.so-lead').innerText.replace(/\s+/g, ' ').trim() : '',
                         lead: a.querySelector('.so-lead-t') ? a.querySelector('.so-lead-t').innerText : '',
                         tag: a.querySelector('.so-tag') ? a.querySelector('.so-tag').innerText : '',
                         cells: cmp ? [...cmp.querySelectorAll('.cmp-cell')].map(c => c.innerText.replace(/\\s+/g, ' ').trim()) : [],
                         cmpNote: (cmp && cmp.querySelector('.cmp-note')) ? cmp.querySelector('.cmp-note').innerText.replace(/\\s+/g, ' ') : '',
                         warn: (cmp && cmp.querySelector('.cmp-warn')) ? cmp.querySelector('.cmp-warn').innerText.replace(/\\s+/g, ' ') : '',
                         note: a.querySelector('.so-note') ? a.querySelector('.so-note').innerText.replace(/\\s+/g, ' ') : '' }; }"""))
        if shot_name:
            shot(pg, shot_name)
        return n, out

    n1, study = hsk_word(pg, '学习', [0, 1], '04-hsk-study.png')
    chk('④ 学习: 글자 칩 2개(学 8획 · 习 3획)', n1 == 2 and study[0]['ch'] == '学' and study[1]['ch'] == '习', n1)
    chk('④ 学: 패널 머리 "중국 표준 간체 기준" + 중국 표준 学 8획', '중국 표준 간체 기준' in study[0]['hsoLead'] and study[0]['cells'][0] == '중국 표준 学 8획', study[0])
    chk('④ 学: 한국 정자 學 16획과 다르다고 안내', len(study[0]['cells']) == 2 and '한국 정자' in study[0]['cells'][1] and '學' in study[0]['cells'][1] and '16획' in study[0]['cells'][1]
        and '자형·획 순서가 달라요' in study[0]['warn'], study[0])
    chk('④ 习: 한국 정자 習 11획과 다르다고 안내', '習' in study[1]['cells'][1] and '11획' in study[1]['cells'][1], study[1])

    n2, ice = hsk_word(pg, '冰', [0], '05-hsk-bing.png')
    chk('④ 冰: 39자 대조표 역방향 — 한국 정자 氷 5획과 다르다고 안내', friends := (len(ice[0]['cells']) == 2 and '氷' in ice[0]['cells'][1] and '5획' in ice[0]['cells'][1]), ice[0])
    chk('④ 冰: 차이 설명(부수 위치)도 함께', '부수 위치' in (ice[0]['cmpNote'] + ice[0]['warn']), ice[0])

    n3, drink = hsk_word(pg, '饮料', [0], '06-hsk-drink.png')
    chk('④ 饮料: 饮 → 한국 정자 飮 13획과 다르다고 안내', '飮' in drink[0]['cells'][1] and '13획' in drink[0]['cells'][1], drink[0])
    chk('④ 饮料: 饮 설명도 고친 문장(오른쪽 欠 · 왼쪽 飠)을 그대로 쓴다', '오른쪽은 欠' in drink[0]['cmpNote'] and '今' not in drink[0]['cmpNote'], drink[0]['cmpNote'])

    n4, one = hsk_word(pg, '一点', [0], '07-hsk-yi.png')
    chk('④ 一: 자형이 같은 글자는 "한국 한자와 자형이 같은 글자" 안내', one[0]['cells'] == [] and '자형이 같은 글자' in one[0]['note'], one[0])

    # 접기/펼치기
    pg.evaluate("() => { const b = document.querySelector('#hkList [data-hkstroke]'); b.click(); }")
    pg.wait_for_timeout(250)
    closed = pg.evaluate("""() => { const b = document.querySelector('#hkList [data-hkstroke]'); const box = b.closest('.tcard').querySelector('.hkso');
        return { hidden: box.hidden, exp: b.getAttribute('aria-expanded'), svg: !!box.querySelector('.so-svg') }; }""")
    chk('④ HSK 필순 패널 접기(aria-expanded false · SVG 제거)', closed['hidden'] and closed['exp'] == 'false' and not closed['svg'], closed)
    # 다른 카드 열면 앞 카드 패널은 접힌다
    pg.fill('#hkSearch', '')
    pg.wait_for_timeout(300)
    two = pg.evaluate("""() => {
        const btns = [...document.querySelectorAll('#hkList [data-hkstroke]')];
        btns[0].click();
        return { a: btns[0].dataset.hkstroke, b: btns[1].dataset.hkstroke };
      }""")
    pg.wait_for_timeout(1200)
    pg.evaluate("() => document.querySelectorAll('#hkList [data-hkstroke]')[1].click()")
    pg.wait_for_timeout(1200)
    st2 = pg.evaluate("""() => {
        const boxes = [...document.querySelectorAll('#hkList .hkso')];
        const open = boxes.filter(b => !b.hidden).length;
        const btns = [...document.querySelectorAll('#hkList [data-hkstroke]')];
        return { open: open, exp: btns.slice(0, 2).map(b => b.getAttribute('aria-expanded')), anims: document.querySelectorAll('#hkList .hkso .so-svg').length };
      }""")
    chk('④ 다른 단어 필순을 열면 앞 패널은 접힘(애니메이션 1개)', st2['open'] <= 1 and st2['anims'] <= 1 and st2['exp'][1] == 'true', (two, st2))
    pg.fill('#hkSearch', '')
    pg.wait_for_timeout(300)
    chk('④ 검색 필터를 바꿔 다시 그려도 버튼 유지', pg.evaluate("() => document.querySelectorAll('#hkList [data-hkstroke]').length") > 10,
        pg.evaluate("() => document.querySelectorAll('#hkList [data-hkstroke]').length"))
    shot(pg, '08-hsk-list.png')

    # ---------- ⑥ 모의고사 중 비노출 ----------
    pg.evaluate("() => window.__hanjaApp.setTab('hanja')")
    pg.wait_for_timeout(250)
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')")
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const A = window.__hanjaApp; A.exam.mode = 'pbt'; A.exam.practice = false; A.examStart(); }")
    pg.wait_for_timeout(300)
    exam = pg.evaluate("""() => { const A = window.__hanjaApp;
        A.openHanja('鬪');
        const sheetOn = document.getElementById('sheetWrap').classList.contains('on');
        const vis = (e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
            return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity !== 0; };
        const bad = [...document.querySelectorAll('.so-svg,.so-open,.so-block,.so-panel,.so-cmp,.wrhint-svg,#wrStroke,#wrOrder')].filter(vis).length;
        const txt = /필순\\s*보기|획순\\s*힌트|중국 기준 참고|중국 필순 참고/.test(document.body.innerText);
        return { blocked: A.strokeBlocked(), sheetOn: sheetOn, bad: bad, txt: txt }; }""")
    chk('⑥ 모의고사 중 상세 시트·필순 UI 차단 유지', exam['blocked'] and not exam['sheetOn'] and exam['bad'] == 0, exam)
    chk('⑥ 모의고사 중 화면에 필순 문구 0', not exam['txt'], exam)
    pg.evaluate("() => { window.__hanjaApp.examSubmit(true); window.__hanjaApp.closeTrain(); }")
    pg.wait_for_timeout(400)
    chk('⑥ 모의고사 닫은 뒤 차단 해제', pg.evaluate("() => window.__hanjaApp.strokeBlocked()") is False)

    # ---------- ⑤ 오프라인 ----------
    pg.wait_for_timeout(800)
    ctx.set_offline(True)
    reqs_before = len(reqs)
    pg.reload(wait_until='load')
    pg.wait_for_timeout(700)
    chk('⑤ 오프라인 재접속 로드 · v26', pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v26')
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(400)
    before, st = open_sheet_char(pg, '氷', '09-offline-sheet-bing.png', wait=900)
    chk('⑤ 오프라인에서도 氷 비교 상자(한국 5획 ↔ 중국 6획)', len(st['cells']) == 2 and '氷' in st['cells'][0] and '冰' in st['cells'][1], st['cells'])
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(300)
    pg.fill('#hkSearch', '学习')
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const b = document.querySelector('#hkList [data-hkstroke]'); b.click(); }")
    ok = wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso .so-svg')"), timeout=12)
    note = pg.evaluate("""() => { const a = document.querySelector('#hkList .hkso .so-anim'); const c = a.querySelector('.so-cmp');
        return { n: a.querySelectorAll('.so-stroke').length, warn: (c && c.querySelector('.cmp-warn')) ? c.querySelector('.cmp-warn').innerText.replace(/\\s+/g, ' ') : '' }; }""")
    chk('⑤ 오프라인에서도 HSK 필순(중국 8획) + 한국 정자 學 안내', bool(ok) and note['n'] == 8 and '學' in note['warn'], note)
    shot(pg, '10-offline-hsk-study.png')
    ctx.set_offline(False)

    ext = [u for u in reqs if not u.startswith(f'http://127.0.0.1:{PORT}/')]
    chk('외부 네트워크 요청 0건', len(ext) == 0, ext[:5])
    chk('콘솔 오류 0건(온라인+오프라인 전체)', len(errs) == 0, errs[:5])
    ctx.close()


def run_mini(browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: (errs.append(m.text), console_errors.append('mini console: ' + m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append('mini pageerror: ' + str(e))))
    pg.goto(MINI_BASE, wait_until='load')
    pg.wait_for_timeout(600)
    chk('미니앱 v26 · 테스트 리모컨 꺼짐(공개 http)', pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion") == 'v26'
        and pg.evaluate("() => !window.__hjTestRemote || window.__hjTestRemote.on === false"),
        pg.evaluate("() => [window.__hanjaApp && window.__hanjaApp.appVersion, window.__hjTestRemote && window.__hjTestRemote.on]"))
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(400)
    before, st = open_sheet_char(pg, '鬪', '11-mini-sheet-dou.png', wait=800)
    chk('미니앱에서도 鬪 한국 정자/중국 표준 비교 · 경고', len(st['cells']) == 2 and '鬪 전체(20획)가 아니라' in st['cmpWarn'], (st['cells'], st['cmpWarn']))
    pg.evaluate("() => window.__hanjaApp.sheetClose()")
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')")
    pg.wait_for_timeout(300)
    pg.fill('#hkSearch', '冰')
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const b = document.querySelector('#hkList [data-hkstroke]'); b.click(); }")
    ok = wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso .so-svg')"), timeout=12)
    mi = pg.evaluate("""() => { const a = document.querySelector('#hkList .hkso .so-anim'); const c = a.querySelector('.so-cmp');
        return { n: a.querySelectorAll('.so-stroke').length, warn: c ? c.querySelector('.cmp-warn').innerText.replace(/\\s+/g, ' ') : '' }; }""")
    chk('미니앱 HSK 冰: 중국 6획 + 한국 정자 氷 안내', bool(ok) and mi['n'] == 6 and '氷' in mi['warn'], mi)
    chk('미니앱 콘솔 오류 0건', len(errs) == 0, errs[:3])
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
    summary = {'v': 26, 'passed': passed, 'total': total, 'ok': passed == total,
               'console_errors': console_errors[:10], 'results': results}
    (HERE / 'results-v26.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n{passed}/{total} PASS · 콘솔 오류 {len(console_errors)}')
    print('saved', HERE / 'results-v26.json')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(main())
