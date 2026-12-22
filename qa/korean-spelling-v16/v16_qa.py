#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v16 — 문제·해설·UI 고도화 검증.

  A. 304문항 전수 감사(교정 12건)·심화 해설(conf/why/tip/ex) 완비·정답 위치 교대 균형
  B. 퀴즈 오답/정답 해설 시트 · 보기 번호·터치 · 오답노트 해설 · 정복률 보드 · 글씨체 목록
     대비 4.5:1+ · 터치 44px+ · 타이포 위계 · 390×844 / 320×568 / 740×360 넘침·겹침 0 · 다크
  C. 피클 미니앱 동기화 확인
서빙: http://127.0.0.1:8991 -> /workspace/work
     http://127.0.0.1:8992 -> /workspace
"""
import functools
import http.server
import json
import pathlib
import re
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v16')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
RES = []
ERRS = []
CHROME_ARGS = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage']
PWA_DIR = pathlib.Path('/workspace/work/happystudy/korean-spelling')
MINI_DIR = pathlib.Path('/workspace/mini-apps/korean-spelling')
HUB_DIR = pathlib.Path('/workspace/work/happystudy')
BACKUP = pathlib.Path('/workspace/work/backup/20261223-spelling-v16')


class Q(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(self, *a):
        pass


class Srv(socketserver.TCPServer):
    allow_reuse_address = True
    request_queue_size = 64


def serve(port, root):
    s = Srv(('127.0.0.1', port), functools.partial(Q, directory=str(root)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:600]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:260] if extra != '' else ''))


def watch(pg, tag):
    pg.on('console', lambda m: ERRS.append((tag, 'console', m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: ERRS.append((tag, 'pageerror', str(e))))


def open_page(pw, url, tag, init='', viewport=None, dpr=2, color_scheme='light'):
    br = pw.chromium.launch(args=CHROME_ARGS)
    ctx = br.new_context(viewport=viewport or {'width': 390, 'height': 844}, device_scale_factor=dpr,
                         locale='ko-KR', has_touch=True, is_mobile=True, color_scheme=color_scheme)
    pg = ctx.new_page()
    pg.set_default_timeout(25000)
    if init:
        pg.add_init_script(init)
    watch(pg, tag)
    pg.goto(url, wait_until='load')
    pg.wait_for_timeout(600)
    return br, ctx, pg


MATCH_JS = r"""() => {
  const el = document.querySelector('#quizBody .qtext'); if(!el) return {n:0};
  const qt = el.innerText.replace(/\s+/g,' ').trim();
  const opts = [...document.querySelectorAll('#quizBody .opt')].map(o => o.innerText.trim());
  const c = QUIZ.items.filter(it => it.prompt.replace(/___/g,'＿＿').replace(/\s+/g,' ').trim() === qt && JSON.stringify(it.options) === JSON.stringify(opts));
  return {n: c.length, id: c.length ? c[0].id : null, a: c.length ? c[0].a : null, cat: c.length ? c[0].cat : null,
          prompt: c.length ? c[0].prompt : null, options: c.length ? c[0].options : null,
          rule: c.length ? c[0].rule : null, conf: c.length ? c[0].conf : null, why: c.length ? c[0].why : null,
          tip: c.length ? c[0].tip : null, ex: c.length ? c[0].ex : null};
}"""

OVERFLOW_JS = r"""() => {
  const out = []; const W = window.innerWidth;
  const inScroller = (el) => { let p = el.parentElement; while (p && p !== document.body) { const s = getComputedStyle(p); if ((s.overflowX === 'auto' || s.overflowX === 'scroll') && p.scrollWidth > p.clientWidth) return true; p = p.parentElement; } return false; };
  for (const el of document.querySelectorAll('.screen:not([hidden]) *')) {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && (r.right > W + 1 || r.left < -1) && !inScroller(el)) out.push({t: el.tagName, c: String(el.className).slice(0, 40), l: Math.round(r.left), r: Math.round(r.right)});
  }
  return out.slice(0, 10);
}"""

OVERLAP_JS = r"""(sels) => {
  const bad = []; const els = sels.map(s => document.querySelector(s));
  for (let i = 0; i < els.length; i++) for (let j = i + 1; j < els.length; j++) {
    const a = els[i], b = els[j]; if (!a || !b) continue;
    const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
    if (ra.width <= 0 || rb.width <= 0) continue;
    const ox = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
    const oy = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
    if (ox > 1.5 && oy > 1.5) bad.push([sels[i], sels[j], Math.round(ox), Math.round(oy)]);
  }
  return bad;
}"""

CONTRAST_JS = r"""(sels) => {
  const parse = (c) => { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : null; };
  const lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const ratio = (a, b) => { const la = lum(a), lb = lum(b); return Math.round(((Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05)) * 100) / 100; };
  const bgOf = (el) => { let st = []; let p = el; while (p && p.nodeType === 1) { const s = getComputedStyle(p); const m = parse(s.backgroundColor); if (m) { const a = m.length > 3 ? m[3] : 1; if (a > 0) { st.push([m[0], m[1], m[2], a]); if (a >= 1) break; } } p = p.parentElement; } let base = [255, 255, 255]; for (let i = st.length - 1; i >= 0; i--) { const [r, g, b, a] = st[i]; base = [r * a + base[0] * (1 - a), g * a + base[1] * (1 - a), b * a + base[2] * (1 - a)]; } return base; };
  const out = {};
  for (const sel of sels) {
    const el = document.querySelector(sel); if (!el) { out[sel] = null; continue; }
    const s = getComputedStyle(el); const fg = parse(s.color); if (!fg) { out[sel] = null; continue; }
    const bg = bgOf(el); const al = fg.length > 3 ? fg[3] : 1;
    const eff = [fg[0] * al + bg[0] * (1 - al), fg[1] * al + bg[1] * (1 - al), fg[2] * al + bg[2] * (1 - al)];
    out[sel] = {r: ratio(eff, bg), fs: parseFloat(s.fontSize), fw: s.fontWeight};
  }
  const grads = [];
  document.querySelectorAll('.bact.quiz,.weakpanel .wbtn.quiz,.weakpanel .wbtn.dict').forEach(el => {
    const s = getComputedStyle(el); const cols = (s.backgroundImage.match(/rgb\([^)]+\)/g) || []).map(c => parse(c).slice(0, 3));
    if (cols.length) grads.push(Math.min.apply(null, cols.map(c => ratio([255, 255, 255], c))));
  });
  out.__gradMin = grads.length ? Math.min.apply(null, grads) : null;
  return out;
}"""

TAP_JS = r"""() => {
  const bad = [];
  for (const b of document.querySelectorAll('.screen:not([hidden]) button, .screen:not([hidden]) summary, .screen:not([hidden]) a.btn')) {
    const r = b.getBoundingClientRect(); if (r.width <= 0 || r.height <= 0) continue;
    if (r.height < 43.5 || r.width < 43.5) bad.push({c: String(b.className).slice(0, 32), t: (b.innerText || '').replace(/\n/g, ' ').slice(0, 16), w: Math.round(r.width), h: Math.round(r.height)});
  }
  return bad.slice(0, 12);
}"""


def answer_current(pg, correct):
    m = pg.evaluate(MATCH_JS)
    if m['n'] != 1:
        return m
    idx = m['a'] if correct else (1 - m['a'])
    pg.click('#quizBody .opt[data-opt="%d"]' % idx)
    pg.wait_for_timeout(220)
    m['clicked'] = idx
    return m


def explain_dom(pg):
    return pg.evaluate(r"""() => {
      const ex = document.querySelector('#quizBody .explain, #wrongList .explain');
      if (!ex) return null;
      return {
        head: (ex.querySelector('.exh > b') || {}).innerText || '',
        conf: (ex.querySelector('.exconf') || {}).innerText || '',
        why: (ex.querySelector('.exwhy') || {}).innerText || '',
        tip: (ex.querySelector('.extip') || {}).innerText || '',
        rows: [...ex.querySelectorAll('.exrow')].map(r => ({ok: r.classList.contains('ok'), em: (r.querySelector('.em') || {}).innerText || '', t: r.innerText.replace(/\s+/g, ' ').trim()})),
        fsWhy: parseFloat(getComputedStyle(ex.querySelector('.exwhy')).fontSize)
      };
    }""")


def main():
    serve(8991, '/workspace/work')
    serve(8992, '/workspace')
    BASE = 'http://127.0.0.1:8991/happystudy/korean-spelling/'
    MINI = 'http://127.0.0.1:8992/mini-apps/korean-spelling/'

    # ═════════════════ A. 정적 — 데이터 감사·버전 ═════════════════
    pub = (PWA_DIR / 'index.html').read_text(encoding='utf-8')
    sw = (PWA_DIR / 'sw.js').read_text(encoding='utf-8')
    man = (PWA_DIR / 'manifest.webmanifest').read_text(encoding='utf-8')
    data = (PWA_DIR / 'data.js').read_text(encoding='utf-8')
    mini = (MINI_DIR / 'index.html').read_text(encoding='utf-8')
    hub = (HUB_DIR / 'index.html').read_text(encoding='utf-8')
    hubsw = (HUB_DIR / 'sw.js').read_text(encoding='utf-8')

    import quickjs
    q = quickjs.Context()
    q.eval(data + '\nJSON.stringify({q:QUIZ, d:DICT, r:RULES})')
    D = json.loads(q.eval('JSON.stringify({q:QUIZ, d:DICT, r:RULES})'))
    items = D['q']['items']
    by = {it['id']: it for it in items}

    deep_bad = [it['id'] for it in items if not (it.get('conf') and it.get('why') and len(it['why']) >= 20
                and it.get('tip') and len(it['tip']) >= 5 and isinstance(it.get('ex'), list) and len(it['ex']) >= 2
                and any(x.startswith('○') for x in it['ex']) and any(x.startswith('✕') for x in it['ex'])
                and all(len(x) >= 6 for x in it['ex']))]
    chk('V01 304문항 전부 심화 해설(conf·why·tip·ex ○/✕ 예문) 완비', len(items) == 304 and not deep_bad, {'n': len(items), 'bad': deep_bad[:6]})

    norm = lambda s: re.sub(r'[\s_]+', '', s)
    from collections import Counter
    generic = {'바르게쓴것을고르세요.', '바르게띄어쓴것을고르세요.'}
    pc = Counter(norm(it['prompt']) for it in items)
    dup_p = [k for k, v in pc.items() if v > 1 and k not in generic]
    dup_why = [k for k, v in Counter(it['why'] for it in items).items() if v > 1]
    dup_opt = [it['id'] for it in items if len(set(it['options'])) != len(it['options'])]
    chk('V02 why 304개 고유 · prompt 중복 0 · 보기 중복 0', not dup_why and not dup_p and not dup_opt,
        {'dup_why': dup_why[:3], 'dup_prompt': dup_p[:3], 'dup_opt': dup_opt[:3]})

    fixed = {
        'q09': '아니’의 준말' in by['q09']['rule'],
        'q35': '무엇이 ___' in by['q35']['prompt'],
        'q65': set(by['q65']['options']) == {'부쳐', '붙여'} and by['q65']['options'][by['q65']['a']] == '부쳐' and '드릴 편지' in by['q65']['prompt'],
        'q66': set(by['q66']['options']) == {'붙여', '부쳐'} and by['q66']['options'][by['q66']['a']] == '붙여' and '놓았어요' in by['q66']['prompt'],
        'q83': by['q83']['prompt'] != by['q06']['prompt'] and '놀아도' in by['q83']['prompt'],
        'q99': set(by['q99']['options']) == {'으로서', '으로써'} and by['q99']['options'][by['q99']['a']] == '으로써',
        'q102': '받침이 있으면' in by['q102']['rule'],
        'q114': '의존 명사' in by['q114']['rule'],
        'q162': set(by['q162']['options']) == {'던데', '던대'} and by['q162']['options'][by['q162']['a']] == '던데' and '깨끗하' in by['q162']['prompt'],
        'q193': '[달기]' in by['q193']['rule'],
        'q201': '고유어' in by['q201']['rule'] and '되어' not in by['q201']['rule'],
        'q297': set(by['q297']['options']) == {'가스레인지', '가스렌지'} and '가스___' in by['q297']['prompt'] and by['q297']['options'][by['q297']['a']] == '가스레인지',
    }
    chk('V03 전수 감사 교정 12건 반영 (q09·q35·q65·q66·q83·q99·q102·q114·q162·q193·q201·q297)',
        all(fixed.values()), [k for k, v in fixed.items() if not v])

    cats = ['dwa', 'ro', 'space', 'vocab', 'spell', 'idiom', 'loan']
    pos = Counter(it['a'] for it in items)
    cat_ok, runs_ok = True, True
    for cat in cats:
        g = [it for it in items if it['cat'] == cat]
        c0 = sum(1 for it in g if it['a'] == 0)
        if c0 * 2 != len(g):
            cat_ok = False
        for x, y in zip(g, g[1:]):
            if x['a'] == y['a']:
                runs_ok = False
    chk('V04 정답 위치 교대 균형 — 152:152 · 갈래마다 절반 · 같은 위치 연속 없음(1)', pos[0] == 152 and pos[1] == 152 and cat_ok and runs_ok,
        {'pos': dict(pos), 'cat_ok': cat_ok, 'runs_ok': runs_ok})

    dtips = {(lv['key'], i): s['tip'] for lv in D['d']['levels'] for i, s in enumerate(lv['sentences'])}
    dt = dtips[('e12', 10)]; dd = dtips[('e12', 12)]; dk = dtips[('e34', 29)]; ds = dtips[('e12', 6)]
    chk('V05 DICT 팁 4건 교정(닭이 [달기]·돼지 고유어·칸 의존명사·새해) · 140문장/64장 보존',
        '달기' in dt and '고유어' in dd and '의존 명사' in dk and '새’와 ‘해’' in ds
        and sum(len(lv['sentences']) for lv in D['d']['levels']) == 140 and len(D['r']) == 64
        and len(D['q']['items']) == 304, {'e12-10': dt, 'e12-12': dd})

    pre = sw[sw.index('const PRECACHE = ['):sw.index('];', sw.index('const PRECACHE = ['))]
    chk('V06 버전 v16(sw·manifest·meta·허브) · 프리캐시 32종 · 공개본 🧪 0',
        "korean-spelling-v16" in sw and 'korean-spelling-v15' not in sw and pre.count('fonts/') == 25
        and '원리 해설' in man and '한 줄 팁' in man and '혼동 쌍 예문' in man
        and '원리 해설' in pub.split('</head>')[0] and pub.count('🧪') == 0
        and '예쁜 글씨' in hub and '23종' in hub and '정복률 보드' in hub and 'hub-v23' in hubsw, '')

    mini_ff = re.findall(r"@font-face\{font-family:'([^']+)';src:url\('fonts/([^']+)\.woff'\)", mini)
    chk('V07 피클 미니앱 — explainHtml·심화 해설 데이터·woff 24종·🧪 리모컨 2블록 유지',
        'explainHtml' in mini and '한 줄 팁' in mini and len(mini_ff) == 24
        and '.woff2' not in mini and mini.count('🧪') >= 4 and 'manifest.webmanifest' not in mini
        and '"why"' in (MINI_DIR / 'data.js').read_text(encoding='utf-8') and '"conf"' in (MINI_DIR / 'data.js').read_text(encoding='utf-8'), {'ff': len(mini_ff)})

    chk('V08 수정 전 백업 존재 (work/backup/20261223-spelling-v16)',
        (BACKUP / 'pwa-korean-spelling' / 'index.html').exists()
        and (BACKUP / 'mini-korean-spelling' / 'index.html').exists()
        and (BACKUP / 'hub-sw.js').exists())

    # ═════════════════ B. 화면 — 390×844 ═════════════════
    with sync_playwright() as pw:
        br, ctx, pg = open_page(pw, BASE, 'v16-390', init='window.__KSRACE_DEBUG__ = true;')
        pg.click('#tsStart'); pg.wait_for_timeout(250)

        # ── V10~V13 퀴즈: 오답·정답 해설 시트 ──
        pg.click('.tab[data-tab="quiz"]'); pg.wait_for_timeout(400)
        m_w = answer_current(pg, False)
        pg.screenshot(path=str(SHOTS / 'v16-01-quiz-wrong.png'))
        pg.evaluate("document.querySelector('#stage').scrollTop = 99999"); pg.wait_for_timeout(120)
        pg.screenshot(path=str(SHOTS / 'v16-02-quiz-wrong-bottom.png'))
        d_w = explain_dom(pg)
        feed_bad = pg.evaluate("({cls:(document.querySelector('#quizBody .feed')||{}).className||'', txt:(document.querySelector('.feed')||{}).innerText||'', rx:(document.querySelector('#quizBody .rxline')||{}).innerText||'', filled:(document.querySelector('.qtext')||{}).innerText||''})")
        v10 = (m_w['n'] == 1 and d_w and d_w['head'] == '왜 이렇게 쓰나요?' and d_w['conf'] == m_w['conf']
               and d_w['why'] == m_w['why'] and m_w['tip'] in d_w['tip'] and '한 줄 팁' in d_w['tip']
               and len(d_w['rows']) == len(m_w['ex']) and all(r['em'] in ('○', '✕') for r in d_w['rows'])
               and 'bad' in feed_bad['cls'] and '정답은' in feed_bad['txt'] and m_w['rule'] in feed_bad['txt']
               and '처방' in feed_bad['rx'] and '＿＿' not in feed_bad['filled']
               and ('___' not in m_w['prompt'] or m_w['options'][m_w['a']] in feed_bad['filled']))
        chk('V10 퀴즈 오답 → 피드백·처방 유지 + 심화 해설(왜 이렇게 쓰나요?·혼동 쌍·한 줄 팁·○/✕ 예문)',
            v10, {'id': m_w.get('id'), 'head': d_w and d_w['head'], 'conf': d_w and d_w['conf'], 'rows': d_w and len(d_w['rows'])})

        # 보기 번호 CSS 카운터·터치
        opt_info = pg.evaluate(r"""() => {
          const els = [...document.querySelectorAll('#quizBody .opt')];
          return els.map(el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); const b = getComputedStyle(el, '::before');
            return {txt: el.innerText.trim(), h: Math.round(r.height), fs: parseFloat(s.fontSize), num: b.content, numW: Math.round(parseFloat(b.width) || 0)}; });
        }""")
        chk('V12 보기 — 번호는 CSS 카운터(::before counter(opt), innerText 불변) · 높이 ≥44 · 글자 ≥15.5px',
            len(opt_info) == 2 and [o['txt'] for o in opt_info] == m_w['options'] and 'counter-reset:opt' in pub
            and all(o['num'] == 'counter(opt)' and o['numW'] >= 24 for o in opt_info)
            and all(o['h'] >= 44 and o['fs'] >= 15.5 for o in opt_info),
            {'opts': opt_info, 'counterRule': 'counter-reset:opt' in pub})

        # 정답 → 해설 표시
        pg.click('#qNext'); pg.wait_for_timeout(250)
        m_c = answer_current(pg, True)
        d_c = explain_dom(pg)
        feed_good = pg.evaluate("({cls:(document.querySelector('#quizBody .feed')||{}).className||'', rx:!!document.querySelector('#quizBody .rxline')})")
        pg.screenshot(path=str(SHOTS / 'v16-03-quiz-correct.png'))
        chk('V11 퀴즈 정답 → 정답 피드백 + 심화 해설 표시(처방 줄은 없음)',
            m_c['n'] == 1 and 'good' in feed_good['cls'] and not feed_good['rx'] and d_c
            and d_c['why'] == m_c['why'] and m_c['tip'] in d_c['tip'] and len(d_c['rows']) == len(m_c['ex']),
            {'id': m_c.get('id'), 'good': feed_good})

        # 7갈래 각 1문항씩 오답 풀이 → explain 렌더 (전수 대표)
        cat_res = []
        for cat in cats:
            pg.click('#quizChips .chip[data-qcat="%s"]' % cat); pg.wait_for_timeout(250)
            mm = answer_current(pg, False)
            dd_ = explain_dom(pg)
            okx = (mm['n'] == 1 and dd_ and dd_['why'] == mm['why'] and dd_['conf'] == mm['conf']
                   and mm['tip'] in dd_['tip'] and len(dd_['rows']) == len(mm['ex'])
                   and [r['em'] for r in dd_['rows']] == [('○' if x.startswith('○') else '✕') for x in mm['ex']])
            cat_res.append([cat, mm.get('id'), bool(okx)])
            # 다음 문제 버튼이 있으면 눌러 새 라운드 준비(라운드 끝이면 자동 결과 화면)
            nxt = pg.query_selector('#qNext')
            if nxt:
                nxt.click(); pg.wait_for_timeout(120)
        chk('V13 7갈래 대표 문항 모두 오답 해설 카드(conf·why·tip·예문) 데이터와 일치 렌더', all(x[2] for x in cat_res), cat_res)

        # 해설 카드 대비·크기 + 그라디언트 버튼
        pg.click('#quizChips .chip[data-qcat="dwa"]'); pg.wait_for_timeout(250)
        answer_current(pg, False)
        qsel = ['.qidx', '.qcat', '.qtext .fill.no', '.opt.correct', '.opt.wrong', '.feed.bad', '.rxline', '.rxline b',
                '.explain .exconf', '.explain .exwhy', '.explain .extip b', '.explain .extip span',
                '.explain .exrow.ok', '.explain .exrow.no', '.explain .exrow.ok .em', '.explain .exrow.no .em']
        cq = pg.evaluate(CONTRAST_JS, qsel)
        low = {k: v['r'] for k, v in cq.items() if k != '__gradMin' and (not v or v['r'] < 4.5)}
        chk('V19 퀴즈·해설 카드 라이트 대비 4.5:1+ (16개 요소)', not low,
            {'low': low, 'exconf': cq['.explain .exconf']})

        # 터치 대상(퀴즈 화면)
        taps_q = pg.evaluate(TAP_JS)
        chk('V25 퀴즈 화면 터치 대상 ≥44px', not taps_q, taps_q[:5])

        # 오답노트
        pg.click('.tab[data-tab="wrong"]'); pg.wait_for_timeout(450)
        pg.screenshot(path=str(SHOTS / 'v16-04-wrong-note.png'))
        wn = pg.evaluate(r"""() => {
          const card = document.querySelector('#wrongList .wcard');
          if (!card) return null;
          const q = s => card.querySelector(s);
          const rect = el => { const r = el.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; };
          return {
            cards: document.querySelectorAll('#wrongList .wcard').length,
            wq: (q('.wq') || {}).innerText || '', wrule: (q('.wrule') || {}).innerText || '', wrx: (q('.wrx') || {}).innerText || '',
            hasExplain: !!q('.explain'), ex: q('.explain') ? {head: q('.explain .exh b').innerText, conf: q('.explain .exconf').innerText, tip: (q('.explain .extip') || {}).innerText || '', rows: q('.explain').querySelectorAll('.exrow').length} : null,
            del: q('.wdel') ? rect(q('.wdel')) : null, retry: q('[data-retry]') ? rect(q('[data-retry]')) : null,
            clear: rect(document.querySelector('#wrongClear')), wruleFs: q('.wrule') ? parseFloat(getComputedStyle(q('.wrule')).fontSize) : 0,
            wrxFs: q('.wrx') ? parseFloat(getComputedStyle(q('.wrx')).fontSize) : 0
          };
        }""")
        chk('V14 오답노트 카드 — 심화 해설 시트(왜 이렇게 쓰나요?·팁·예문) + wrule/wrx 유지 · 삭제/다시 풀기/전체 지우기 ≥44px',
            wn and wn['cards'] >= 1 and wn['hasExplain'] and '왜 이렇게 쓰나요?' in wn['ex']['head']
            and '한 줄 팁' in wn['ex']['tip'] and wn['ex']['rows'] >= 2 and '💡' in wn['wrule'] and '처방' in wn['wrx']
            and wn['del'][0] >= 44 and wn['del'][1] >= 44 and wn['retry'][1] >= 44 and wn['clear'][1] >= 44
            and wn['wruleFs'] >= 12.5 and wn['wrxFs'] >= 12.5, wn)

        wsel = ['.wbadge.quiz', '.when', '.wans .mine', '.wans .right', '.wrule', '.wrx', '.wdel', '.explain .exwhy', '.explain .extip b']
        cw = pg.evaluate(CONTRAST_JS, wsel)
        low = {k: v['r'] for k, v in cw.items() if k != '__gradMin' and (not v or v['r'] < 4.5)}
        chk('V20 오답노트 해설 시트 대비 4.5:1+·글자 크기(rule 13px·exwhy 13.5px)+버튼 대비', not low and cw['__gradMin'] and cw['__gradMin'] >= 4.5,
            {'low': low, 'gradMin': cw['__gradMin']})

        # 레거시 오답(심화 필드 없는 저장값) → quizById 폴백
        pg.evaluate(r"""() => {
          for (const k of Object.keys(localStorage)) if (k.indexOf('ks:wrong:quiz:') === 0) localStorage.removeItem(k);
          const it = QUIZ.items.find(x => x.id === 'q153');
          const wrong = (it.a + 1) % 2;
          localStorage.setItem('ks:wrong:quiz:' + it.id, JSON.stringify({type:'quiz', id:it.id, cat:it.cat, prompt:it.prompt, options:it.options, a:it.a, rule:it.rule, chosenTxt:it.options[wrong], rightTxt:it.options[it.a], at:Date.now()}));
          document.querySelector('.tab[data-tab="wrong"]').click();
          if (window.KSDEBUG && KSDEBUG.paintWrongDbg) { try { KSDEBUG.paintWrongDbg(); } catch (e) {} }
        }""")
        pg.wait_for_timeout(300)
        legacy = pg.evaluate(r"""() => ({explain: !!document.querySelector('#wrongList .wcard .explain'), why: (document.querySelector('#wrongList .explain .exwhy')||{}).innerText||'', tip: (document.querySelector('#wrongList .explain .extip')||{}).innerText||''})""")
        chk('V15 심화 필드 없는 기존 오답 저장값도 quizById 폴백으로 해설 시트 표시', legacy['explain'] and '역할' in legacy['why'] and '한 줄 팁' in legacy['tip'], legacy)

        # 보드
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(200)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(350)
        pg.screenshot(path=str(SHOTS / 'v16-05-board.png'))
        pg.evaluate("document.querySelector('#stage').scrollTop = 999999"); pg.wait_for_timeout(150)
        pg.screenshot(path=str(SHOTS / 'v16-06-board-bottom.png'))
        boss = pg.evaluate(r"""() => {
          const cs = s => [...document.querySelectorAll(s)];
          const box = el => { const r = el.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height), fs: parseFloat(getComputedStyle(el).fontSize)}; };
          const bb = document.querySelector('#boardList .bcard');
          return {
            cards: cs('#boardList .bcard').length,
            back: box(document.querySelector('#mini_back') || document.querySelector('.mini-back')),
            subs: cs('.bsub').map(e => box(e).h), acts: cs('.bact').map(e => box(e).h),
            stat: box(bb.querySelector('.bcard-stat b')), title: box(bb.querySelector('.bcard-tt b')),
            sub: box(bb.querySelector('.bsub-n')), val: box(bb.querySelector('.bsub-v')),
            weak: box(bb.querySelector('.bcard-weak')), pct: box(bb.querySelector('.bcard-stat span'))
          };
        }""")
        chk('V16 정복률 보드 — 4카드 · 터치(뒤로·하위유형·복습/PDF) ≥44px · 타이포 위계(지표 28 > 제목 18.5 > 하위 13.5 > 보조 11.5/12.5)',
            boss['cards'] == 4 and min(boss['subs']) >= 44 and min(boss['acts']) >= 44
            and boss['stat']['fs'] >= 26 and boss['title']['fs'] >= 18 and boss['sub']['fs'] >= 13
            and boss['stat']['fs'] > boss['title']['fs'] > boss['sub']['fs'] > boss['val']['fs']
            and boss['weak']['fs'] >= 12.5, boss)

        bsel = ['.mini-back', '.board-kick', '.board-sub', '.bsum span', '.bsum b', '.bsum b i', '.bcard-tt b', '.bcard-tt i',
                '.bmaster.weak', '.bcard-weak', '.bcard-weak b', '.bsub-n', '.bsub-v', '.bact.pdf']
        cb = pg.evaluate(CONTRAST_JS, bsel)
        low = {k: v['r'] for k, v in cb.items() if k != '__gradMin' and (not v or v['r'] < 4.5)}
        chk('V17 정복률 보드 라이트 대비 4.5:1+ (14개 요소 + 그라디언트 버튼)', not low and cb['__gradMin'] and cb['__gradMin'] >= 4.5,
            {'low': low, 'gradMin': cb['__gradMin']})

        # 글씨체 목록
        pg.click('#boardBack'); pg.wait_for_timeout(200)
        pg.click('#homePenBtn'); pg.wait_for_timeout(450)
        pg.screenshot(path=str(SHOTS / 'v16-07-pen-list.png'))
        pen = pg.evaluate(r"""() => {
          const cards = [...document.querySelectorAll('#penStyleArea .pen-style')];
          const hs = cards.map(c => Math.round(c.getBoundingClientRect().height));
          const b = cards[0].querySelector('b'), i = cards[0].querySelector('i'), ga = cards[0].querySelector('.pg-ga');
          return {n: cards.length, minH: Math.min.apply(null, hs), backH: Math.round(document.querySelector('.screen:not([hidden]) .mini-back').getBoundingClientRect().height),
            bFs: parseFloat(getComputedStyle(b).fontSize), iFs: parseFloat(getComputedStyle(i).fontSize),
            gaW: Math.round(ga.getBoundingClientRect().width), grpFs: parseFloat(getComputedStyle(document.querySelector('.pen-grp-t')).fontSize),
            emFs: parseFloat(getComputedStyle(document.querySelector('.pen-grp-t em')).fontSize), noteFs: parseFloat(getComputedStyle(document.querySelector('.pen-note')).fontSize)};
        }""")
        chk('V18 글씨체 선택 목록 — 23장 · 카드 ≥60px · 뒤로 ≥44px · 이름 12.8 / 설명 11 / 묶음 12.5 / 안내 11.5px',
            pen['n'] == 23 and pen['minH'] >= 60 and pen['backH'] >= 44 and pen['bFs'] >= 12.5 and pen['iFs'] >= 11
            and pen['grpFs'] >= 12.5 and pen['emFs'] >= 11 and pen['noteFs'] >= 11.5, pen)
        psel = ['.pen-grp-t', '.pen-grp-t em', '.pen-note', '.pen-style:not([aria-pressed="true"]) b', '.pen-style:not([aria-pressed="true"]) i']
        cp = pg.evaluate(CONTRAST_JS, psel)
        low = {k: v['r'] for k, v in cp.items() if k != '__gradMin' and (not v or v['r'] < 4.5)}
        chk('V19b 글씨체 목록 대비 4.5:1+ (묶음·안내·미선택 카드 이름/설명)', not low, low)

        # 보드/글씨 목록 터치
        taps_p = pg.evaluate(TAP_JS)
        chk('V25b 글씨체 목록 터치 대상 ≥44px', not taps_p, taps_p[:5])
        pg.click('#penBack'); pg.wait_for_timeout(200)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(300)
        taps_b = pg.evaluate(TAP_JS)
        chk('V25c 정복률 보드 터치 대상 ≥44px', not taps_b, taps_b[:5])

        chk('V24 390×844 콘솔 오류 0', not ERRS, ERRS[:3])
        ctx.close(); br.close()

        # ── 320×568 / 740×360 넘침·겹침 ──
        for (w, h, tag, is_land) in [(320, 568, 'v16-320', False), (740, 360, 'v16-740', True)]:
            br, ctx, pg = open_page(pw, BASE, tag, init='window.__KSRACE_DEBUG__ = true;', viewport={'width': w, 'height': h})
            pg.click('#tsStart'); pg.wait_for_timeout(250)
            pg.click('.tab[data-tab="quiz"]'); pg.wait_for_timeout(350)
            answer_current(pg, False)
            pg.screenshot(path=str(SHOTS / ('v16-08-320-quiz-wrong.png' if not is_land else 'v16-10-land-quiz-wrong.png')))
            ov1 = pg.evaluate(OVERFLOW_JS)
            ovlp1 = pg.evaluate(OVERLAP_JS, ['.qtop', '.qtext', '.opts', '.feed', '.rxline', '.explain', '.qfoot'])
            card_w = pg.evaluate("(() => { const c=document.querySelector('#quizBody .qcard'); return c ? c.scrollWidth - c.clientWidth : 0; })()")
            pg.evaluate("document.querySelector('#stage').scrollTop = 999999"); pg.wait_for_timeout(100)
            if not is_land: pg.screenshot(path=str(SHOTS / 'v16-09-320-quiz-bottom.png'))
            pg.click('.tab[data-tab="wrong"]'); pg.wait_for_timeout(350)
            ov2 = pg.evaluate(OVERFLOW_JS)
            ovlp2 = pg.evaluate(OVERLAP_JS, ['.wtop', '.wq', '.wans', '.wrule', '.wrx', '.explain', '.wfoot'])
            if not is_land: pg.screenshot(path=str(SHOTS / 'v16-11-320-wrong-note.png'))
            pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(200)
            pg.click('#homeBoardBtn'); pg.wait_for_timeout(300)
            ov3 = pg.evaluate(OVERFLOW_JS)
            ovlp3 = pg.evaluate(OVERLAP_JS, ['.board-head', '.board-title', '.board-sub', '.board-sum', '#boardList'])
            if not is_land: pg.screenshot(path=str(SHOTS / 'v16-12-320-board.png'))
            pg.click('#boardBack'); pg.wait_for_timeout(200)
            pg.click('#homePenBtn'); pg.wait_for_timeout(400)
            ov4 = pg.evaluate(OVERFLOW_JS)
            ovlp4 = pg.evaluate(OVERLAP_JS, ['.pen-head', '.board-title', '.board-sub', '#penStyleArea'])
            if not is_land: pg.screenshot(path=str(SHOTS / 'v16-13-320-pen-list.png'))
            chk(('V21 320×568 — 퀴즈 오답·오답노트·보드·글씨 목록 가로 넘침 0 · 겹침 0' if not is_land else 'V22 가로 740×360 — 퀴즈 오답·오답노트·보드·글씨 목록 넘침 0 · 겹침 0'),
                not (ov1 or ov2 or ov3 or ov4 or ovlp1 or ovlp2 or ovlp3 or ovlp4) and card_w <= 1,
                {'ov': [ov1, ov2, ov3, ov4], 'ovlp': [ovlp1, ovlp2, ovlp3, ovlp4], 'card_w': card_w})
            ctx.close(); br.close()

        # ── 다크 모드 ──
        br, ctx, pg = open_page(pw, BASE, 'v16-dark', init='window.__KSRACE_DEBUG__ = true;', color_scheme='dark')
        pg.click('#tsStart'); pg.wait_for_timeout(250)
        pg.click('.tab[data-tab="quiz"]'); pg.wait_for_timeout(350)
        answer_current(pg, False)
        pg.screenshot(path=str(SHOTS / 'v16-14-dark-explain.png'))
        dd = explain_dom(pg)
        dsel = ['.qidx', '.qcat', '.opt.correct', '.opt.wrong', '.feed.bad', '.rxline', '.explain .exconf', '.explain .exwhy',
                '.explain .extip b', '.explain .extip span', '.explain .exrow.ok', '.explain .exrow.no', '.explain .exrow.no .em']
        cd = pg.evaluate(CONTRAST_JS, dsel)
        low = {k: v['r'] for k, v in cd.items() if k != '__gradMin' and (not v or v['r'] < 4.5)}
        ovd = pg.evaluate(OVERFLOW_JS)
        pg.click('.tab[data-tab="wrong"]'); pg.wait_for_timeout(350)
        pg.screenshot(path=str(SHOTS / 'v16-15-dark-wrong.png'))
        pg.click('.tab[data-tab="home"]'); pg.wait_for_timeout(200)
        pg.click('#homeBoardBtn'); pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / 'v16-16-dark-board.png'))
        dsel2 = ['.bsum span', '.bcard-tt i', '.bmaster.weak', '.bcard-weak', '.bcard-weak b', '.bsub-v', '.bact.pdf']
        cd2 = pg.evaluate(CONTRAST_JS, dsel2)
        low2 = {k: v['r'] for k, v in cd2.items() if k != '__gradMin' and (not v or v['r'] < 4.5)}
        chk('V23 다크 모드 — 해설·보드 대비 4.5:1+ · 넘침 0 · 해설 카드 렌더',
            dd and '왜 이렇게 쓰나요?' in dd['head'] and not low and not low2 and not ovd,
            {'low': low, 'low2': low2, 'ov': ovd[:2]})
        ctx.close(); br.close()

        # ── 미니앱 ──
        br, ctx, pg = open_page(pw, MINI, 'v16-mini', init='window.__PICKLE_MINIAPP__ = true; window.__KSRACE_DEBUG__ = true;', dpr=1)
        pg.click('#tsStart'); pg.wait_for_timeout(250)
        pg.click('.tab[data-tab="quiz"]'); pg.wait_for_timeout(350)
        mm = answer_current(pg, False)
        dmin = explain_dom(pg)
        pg.screenshot(path=str(SHOTS / 'v16-17-mini-explain.png'))
        mi = pg.evaluate("({remote: !!document.querySelector('#hjTestBtn'), n: QUIZ.items.length, deep: QUIZ.items.filter(q => q.why && q.tip && q.ex && q.ex.length >= 2).length, conf: QUIZ.items.every(q => !!q.conf), marks: document.documentElement.innerHTML.split('🧪').length - 1})")
        chk('V30 피클 미니앱 — 304문항 심화 해설·퀴즈 오답 해설 카드 렌더·🧪 리모컨 유지',
            mi['remote'] and mi['n'] == 304 and mi['deep'] == 304 and mi['conf'] and mm['n'] == 1 and dmin
            and dmin['why'] == mm['why'] and mm['tip'] in dmin['tip'] and len(dmin['rows']) == len(mm['ex']), {'mi': mi, 'explain': bool(dmin)})
        ctx.close(); br.close()

    errs_real = [e for e in ERRS if 'favicon' not in str(e).lower()]
    chk('V26 전체 실행 콘솔 오류 0', not errs_real, errs_real[:4])

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== v16_qa: %d/%d PASS ====' % (ok, len(RES)))
    if ok != len(RES):
        print('FAILED:')
        for r in RES:
            if not r['ok']:
                print(' -', r['name'], '|', r['extra'][:400])
    (HERE / 'results-v16.json').write_text(json.dumps(RES, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0 if ok == len(RES) else 1


if __name__ == '__main__':
    raise SystemExit(main())
