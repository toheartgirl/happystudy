#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v57 — 모바일 UI·접근성 전수 감사(v57 피트 스톱·연습 게임·연습 시트 추가).
뷰포트 320×568 · 390×844 · 412×915 · 가로 740×360 에서
홈 · 설정(setupSheet/soundSheet) · 게임플레이(문제+오답 해설) · 결과 · 오답 노트(reviewSheet)을
캡처하고 가로 넘침·잘림·겹침·대비(<4.5)·터치(<44px)를 측정한다.
"""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v57')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9266'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

CONTRAST_JS = r"""
() => {
  const parseR = s => { const m = String(s).match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const parseAllR = s => {
    const out = []; let m;
    const re = /rgba?\(([^)]+)\)/g;
    while ((m = re.exec(String(s)))) { const p = m[1].split(',').map(x => parseFloat(x)); if (p.length >= 3 && !isNaN(p[0])) out.push({ r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }); }
    const re2 = /color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?/g;
    while ((m = re2.exec(String(s)))) out.push({ r: parseFloat(m[1]) * 255, g: parseFloat(m[2]) * 255, b: parseFloat(m[3]) * 255, a: m[4] !== undefined ? parseFloat(m[4]) : 1 });
    return out;
  };
  const blend = (fg, bg) => ({ r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a) });
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); };
  const bgCandsOf = el => {
    const layers = []; let e = el;
    while (e && e.nodeType === 1) {
      const cs = getComputedStyle(e);
      const bg = parseR(cs.backgroundColor);
      const img = cs.backgroundImage;
      const stops = (img && img !== 'none') ? parseAllR(img) : null;
      if (stops && stops.length && !(cs.webkitBackgroundClip === 'text' || cs.backgroundClip === 'text')) layers.push({ stops: stops.slice(0, 5) });
      if (bg && bg.a > 0.004) layers.push({ color: bg });
      if (bg && bg.a >= 0.999) break;
      e = e.parentElement;
    }
    let cands = [{ r: 7, g: 4, b: 15 }];
    for (let i = layers.length - 1; i >= 0; i--) {
      const L = layers[i], next = [];
      for (const c of cands) {
        if (L.color) next.push(blend(L.color, c));
        else for (const s of L.stops) next.push(blend(s, c));
      }
      // 후보 폭발 방지: 최대 16개 (밝기 극단 유지)
      if (next.length > 16) { next.sort((a, b) => lum(a) - lum(b)); cands = next.filter((_, i) => i < 4 || i >= next.length - 4).slice(0, 16); }
      else cands = next;
    }
    return cands;
  };
  const out = [];
  const els = [...document.querySelectorAll('body *')].filter(e => {
    if (['SCRIPT', 'STYLE', 'SVG', 'PATH', 'CIRCLE', 'LINE', 'DEFS', 'G', 'RECT', 'TEXT', 'CANVAS'].includes(e.tagName)) return false;
    if (e.closest && e.closest('svg')) return false;
    let t = ''; for (const n of e.childNodes) if (n.nodeType === 3) t += n.textContent;
    if (!t.trim()) return false;
    const cs = getComputedStyle(e);
    if (cs.webkitBackgroundClip === 'text' || cs.backgroundClip === 'text') return false;
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.5) return false;
    const r = e.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    if (r.bottom < 0 || r.top > innerHeight + 4 || r.right < 0 || r.left > innerWidth + 4) return false;
    return true;
  });
  for (const e of els) {
    const cs = getComputedStyle(e); const fg = parseR(cs.color); if (!fg || fg.a < 0.5) continue;
    const cands = bgCandsOf(e);
    let worst = null, worstBg = null;
    for (const bg of cands) { const c2 = { r: fg.r, g: fg.g, b: fg.b, a: fg.a }; const fb = fg.a < 0.999 ? blend(c2, bg) : c2; const cr = ratio(fb, bg); if (worst === null || cr < worst) { worst = cr; worstBg = bg; } }
    const fs = parseFloat(cs.fontSize), fw = parseInt(cs.fontWeight) || 400;
    const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
    const need = large ? 3.0 : 4.5;
    const disabled = e.disabled || (e.closest && e.closest('[aria-disabled="true"]'));
    if (worst < need) out.push({ tag: e.tagName.toLowerCase(), id: e.id || '', cls: (e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className || '').toString().slice(0, 34),
      text: (e.innerText || e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 28), cr: Math.round(worst * 100) / 100, fs: Math.round(fs * 10) / 10, need, disabled: !!disabled, fg: cs.color, bg: `rgb(${Math.round(worstBg.r)}, ${Math.round(worstBg.g)}, ${Math.round(worstBg.b)})` });
  }
  out.sort((a, b) => a.cr - b.cr);
  return out.slice(0, 25);
}
"""

MEASURE_JS = r"""
() => {
  const R = el => { const r = el.getBoundingClientRect(); return { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height), r: Math.round(r.right), b: Math.round(r.bottom) }; };
  const vis = el => { if (!el) return false; const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return false; const r = el.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const out = { vw: innerWidth, vh: innerHeight, docW: document.documentElement.scrollWidth, docH: document.documentElement.scrollHeight, overflowX: document.documentElement.scrollWidth > innerWidth + 1 };
  // 화면 밖으로 삐져나간 가시 요소 (가로)
  const over = [];
  for (const e of document.querySelectorAll('body *')) {
    if (['SCRIPT','STYLE','CANVAS','SVG','PATH'].includes(e.tagName) || (e.closest && e.closest('svg'))) continue;
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) continue;
    const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    if (r.bottom < 0 || r.top > innerHeight) continue;
    if (r.right > innerWidth + 1.5 || r.left < -1.5) {
      // 부모가 스크롤 컨테이너 안이면 제외
      let p = e.parentElement, inScroll = false;
      while (p) { const pc = getComputedStyle(p); if ((pc.overflowX === 'auto' || pc.overflowX === 'scroll' || pc.overflowX === 'hidden') && p !== document.body && p !== document.documentElement) { inScroll = true; break; } p = p.parentElement; }
      if (!inScroll) over.push({ tag: e.tagName.toLowerCase(), id: e.id || '', cls: (e.className || '').toString().slice(0, 30), r: Math.round(r.right), l: Math.round(r.left), t: Math.round(r.top) });
    }
  }
  out.overflowEls = over.slice(0, 12);
  // 잘린 텍스트 (글자 범위 기준 · 스크롤 컨테이너 안/장식 애니메이션 제외)
  const clipped = [];
  for (const e of document.querySelectorAll('body *')) {
    if (['SCRIPT','STYLE','CANVAS','SVG','OPTION'].includes(e.tagName) || (e.closest && e.closest('svg'))) continue;
    if (e.id === 'floaters' || (e.closest && e.closest('#floaters'))) continue;
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    let t = ''; for (const n of e.childNodes) if (n.nodeType === 3) t += n.textContent;
    if (!t.trim()) continue;
    const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    if (r.bottom < 0 || r.top > innerHeight) continue;
    for (const n of e.childNodes) {
      if (n.nodeType !== 3 || !n.textContent.trim()) continue;
      const rg = document.createRange(); rg.selectNodeContents(n);
      const tr = rg.getBoundingClientRect(); if (tr.width < 2) continue;
      let clipL = 0, clipR = innerWidth, clipT = 0, clipB = innerHeight, reachX = false, reachY = false, foundX = false;
      let a = e;
      while (a && a.nodeType === 1) {
        const ac = getComputedStyle(a), ar = a.getBoundingClientRect();
        const ox = ac.overflowX, oy = ac.overflowY;
        if (ox === 'auto' || ox === 'scroll') reachX = true;
        if (oy === 'auto' || oy === 'scroll') reachY = true;
        if (!foundX && !reachX && (ox === 'hidden' || ox === 'clip')) { clipL = Math.max(clipL, ar.left); clipR = Math.min(clipR, ar.right); foundX = true; }
        if (!reachY && (oy === 'hidden' || oy === 'clip')) { clipT = Math.max(clipT, ar.top); clipB = Math.min(clipB, ar.bottom); }
        if (a.id === 'home' || a === document.body || a === document.documentElement) break;
        a = a.parentElement;
      }
      const cutX = !reachX && (tr.right > clipR + 1.5 || tr.left < clipL - 1.5);
      const cutY = !reachY && (tr.bottom > clipB + 3 || tr.top < clipT - 3);
      if (cutX || cutY) {
        clipped.push({ tag: e.tagName.toLowerCase(), id: e.id || '', cls: (e.className || '').toString().slice(0, 26), txt: t.trim().slice(0, 16), cutX, cutY, tr: [Math.round(tr.left), Math.round(tr.right), Math.round(tr.top), Math.round(tr.bottom)], clip: [Math.round(clipL), Math.round(clipR), Math.round(clipT), Math.round(clipB)] });
        break;
      }
    }
  }
  out.clipped = clipped.slice(0, 12);
  // 터치 대상 44px 미만
  const small = [];
  const sel = 'button, select, input, a[href], [role="button"], [role="tab"], [onclick], summary';
  for (const e of document.querySelectorAll(sel)) {
    const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    if (r.bottom < 0 || r.top > innerHeight) continue;
    if (r.width < 44 - 0.5 || r.height < 44 - 0.5) small.push({ tag: e.tagName.toLowerCase(), id: e.id || '', cls: (e.className || '').toString().slice(0, 24), txt: (e.innerText || e.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim().slice(0, 14), w: Math.round(r.width), h: Math.round(r.height) });
  }
  out.smallTouch = small.slice(0, 20);
  out.smallTouchCount = small.length;
  const hm = document.getElementById('home');
  out.homeScroll = hm ? hm.scrollHeight : null; out.homeClient = hm ? hm.clientHeight : null;
  const sc = document.querySelector('.sheet.on .sheetCard');
  out.sheetCard = sc ? R(sc) : null;
  const rc = document.querySelector('.rcard');
  out.rCard = rc ? R(rc) : null;
  return out;
}
"""

def main():
    srv = start_server()
    report = {}
    with sync_playwright() as pw:
        for bw, bh, tag in [(320, 568, 'p320'), (390, 844, 'p390'), (412, 915, 'p412'), (740, 360, 'land')]:
            if os.environ.get('ONLY') and os.environ.get('ONLY') != tag: continue
            b = pw.chromium.launch(args=ARGS)
            ctx = b.new_context(viewport={'width': bw, 'height': bh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            pg = ctx.new_page(); logs = []
            pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
            pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
            pg.add_init_script("try{localStorage.setItem('cfg.pitIntro','0');localStorage.setItem('mdr_tut_seen','1');}catch(e){}")
            pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
            if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
                pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
            pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
            pg.evaluate("__mgr.setCourse('50')"); pg.wait_for_timeout(200)
            V = {}

            def snap(name, shot=True, contrast=True):
                pg.wait_for_timeout(520)
                m = pg.evaluate(MEASURE_JS)
                m['contrast'] = pg.evaluate(CONTRAST_JS) if contrast else []
                m['screen'] = pg.evaluate("document.body.getAttribute('data-screen')")
                V[name] = m
                if shot:
                    pg.screenshot(path=str(SHOTS / ('v57_%s_%s.png' % (tag, name))))

            # 1) 홈
            snap('home')
            # 2) 설정 — 코스·문제 선택 시트
            pg.evaluate("document.getElementById('setupChip').click()"); pg.wait_for_timeout(350)
            snap('setup', contrast=True)
            pg.evaluate("document.getElementById('setupClose').click()"); pg.wait_for_timeout(250)
            # 3) 설정 — 소리·진동 시트
            pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(350)
            snap('sound')
            pg.evaluate("document.getElementById('soundClose').click()"); pg.wait_for_timeout(250)

            # 3b) v56 🎬 영상 극장 — 피트 스톱 탭 / F1 연습 트랙 탭 / 플레이어
            pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(900)
            snap('theatre_pit')
            pg.evaluate("document.getElementById('thTabTrack').click()"); pg.wait_for_timeout(800)
            snap('theatre_track')
            pg.evaluate("document.querySelector('#thList .vCard .vOpen').click()"); pg.wait_for_timeout(1600)
            snap('player', contrast=False)
            pg.evaluate("document.getElementById('vpClose').click()"); pg.wait_for_timeout(300)
            pg.evaluate("document.getElementById('theatreClose').click()"); pg.wait_for_timeout(300)

            # 3c) v57 🏁 연습 게임 트랙 선택 시트 · 🛠️ 피트 스톱(정상/오답)
            pg.evaluate("document.getElementById('pracBtn').click()"); pg.wait_for_timeout(800)
            snap('prac_sheet')
            pg.evaluate("document.getElementById('pracClose').click()"); pg.wait_for_timeout(300)
            pg.evaluate("document.getElementById('pitBtn').click()"); pg.wait_for_timeout(1300)
            snap('pit_game', contrast=False)
            pg.evaluate("__mgr.pitWrong()"); pg.wait_for_timeout(480)
            snap('pit_wrong', contrast=False)
            pg.evaluate("document.getElementById('pitClose').click()"); pg.wait_for_timeout(450)

            # 4) 게임플레이 (자유연습, 앱 응용 도전 → 긴 해설)
            pg.evaluate("__mgr.setCourse('free')"); pg.wait_for_timeout(150)
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='app'; c.level='chal'; c.course='free'; __mgr.start(); }")
            t0 = time.time()
            while time.time() - t0 < 20 and pg.evaluate("__mgr.state().phase") != 'run':
                pg.wait_for_timeout(100)
            pg.wait_for_timeout(350)
            snap('play_q')
            cur = pg.evaluate("__mgr.cur()")
            wis = [i for i, m in enumerate(cur['mis']) if m] if cur else []
            if wis:
                pg.evaluate("(i)=>__mgr.wrongAt(i)", wis[0]); pg.wait_for_timeout(260)
            gt = pg.evaluate("""()=>{ const g=document.getElementById('gateTip'), q=document.getElementById('qBanner'), a=document.getElementById('ansPanel'); const R=e=>{const r=e.getBoundingClientRect(); return {t:Math.round(r.top), b:Math.round(r.bottom), h:Math.round(r.height), l:Math.round(r.left), r:Math.round(r.right)};};
                const gr=g.getBoundingClientRect(), qr=q.getBoundingClientRect(), ar=a.getBoundingClientRect();
                return { tip:R(g), q:R(q), ans:R(a), ovQ: !(gr.top >= qr.bottom || gr.bottom <= qr.top), ovA: !(gr.top >= ar.bottom || gr.bottom <= ar.top), shown: getComputedStyle(g).display !== 'none', tipTxt: (g.innerText||'').replace(/\\s+/g,' ').slice(0,90), docW: document.documentElement.scrollWidth, iw: innerWidth }; }""")
            V['tipOverlap'] = gt
            snap('play_tip')
            # 5) 결과
            pg.wait_for_timeout(2100); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(200)
            pg.evaluate("document.getElementById('pauseBtn').click()"); pg.wait_for_timeout(300)
            pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(650)
            rc = pg.evaluate("""()=>{ const c=document.querySelector('.rcard').getBoundingClientRect(); return {t:Math.round(c.top), b:Math.round(c.bottom), h:Math.round(c.height), vh:innerHeight, docW:document.documentElement.scrollWidth, iw:innerWidth, sh:document.querySelector('.rcard').scrollHeight, ch:document.querySelector('.rcard').clientHeight}; }""")
            V['rcard'] = rc
            snap('result')
            # 결과 복습 펼치기
            try:
                pg.evaluate("document.getElementById('revToggle').click()"); pg.wait_for_timeout(300)
                snap('result_open')
            except Exception as e:
                V['result_open_err'] = str(e)

            # 6) 오답 노트 (홈 → 오답 복습 시트)
            pg.evaluate("__mgr.home()"); pg.wait_for_timeout(450)
            pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)
            sb = pg.evaluate("""()=>{ const card=document.querySelector('#reviewSheet .sheetCard').getBoundingClientRect(); const rows=[...document.querySelectorAll('#ubList .ubRow')]; return { h:Math.round(card.height), b:Math.round(card.bottom), vh:innerHeight, rows:rows.length, rowH:rows[0]?Math.round(rows[0].getBoundingClientRect().height):0, ubOverflow:rows.filter(r=>r.scrollWidth>r.clientWidth+1).length }; }""")
            V['reviewSheet'] = sb
            snap('review')
            try:
                pg.evaluate("document.querySelector('#reviewSheet .shBody').scrollTop = 380"); pg.wait_for_timeout(250)
                snap('review_scroll', contrast=False)
            except Exception as e:
                V['review_scroll_err'] = str(e)

            # 7) v56 피트 스톱 인트로 (레이스 출발 직전)
            try:
                pg.evaluate("()=>{ var c=__mgr.cfg(); c.pitIntro='1'; c.pitTheme='pit-holo'; c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.home(); }"); pg.wait_for_timeout(500)
                pg.evaluate("__mgr.start()"); pg.wait_for_timeout(900)
                snap('pitintro', contrast=False)
                pg.evaluate("__mgr.skipPit()"); pg.wait_for_timeout(400)
            except Exception as e:
                V['pitintro_err'] = str(e)
            # 8) v57 🏁 연습 게임 주행 + 오답 힌트/해설 토스트
            try:
                pg.evaluate("document.getElementById('pause').classList.remove('on')")
                pg.evaluate("__mgr.pracStart('track-sakura')")
                t1 = time.time()
                while time.time() - t1 < 25 and pg.evaluate("__mgr.state().phase") != 'run':
                    pg.wait_for_timeout(100)
                pg.wait_for_timeout(600)
                snap('prac_run', contrast=False)
                pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(520)
                snap('prac_toast', contrast=False)
                tgeo = pg.evaluate("""()=>{const tt=document.getElementById('pracToast'); const q=document.getElementById('qBanner'); const a=document.getElementById('ansPanel'); const r=e=>{const b=e.getBoundingClientRect(); return {t:Math.round(b.top),b:Math.round(b.bottom)};}; const tr=r(tt), qr=r(q), ar=r(a); return {ovQ: !(tr.t>=qr.b || tr.b<=qr.t), tt:tr, q:qr, ans:ar, txt:(tt.innerText||'').replace(/\\s+/g,' ').slice(0,120)};}""")
                V['pracToastGeom'] = tgeo
                pg.evaluate("__mgr.pracEnd()"); pg.wait_for_timeout(450)
            except Exception as e:
                V['prac_err'] = str(e)
            V['console_errors'] = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
            report[tag] = V
            b.close()
    (ROOT / ('ui_audit_%s.json' % os.environ.get('TAG', 'after'))).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    # 요약 출력
    for tag, V in report.items():
        print('\n=====', tag)
        for name in ['home', 'setup', 'sound', 'theatre_pit', 'theatre_track', 'player', 'prac_sheet', 'pit_game', 'pit_wrong', 'play_q', 'play_tip', 'result', 'result_open', 'review', 'review_scroll', 'pitintro', 'prac_run', 'prac_toast']:
            if name not in V: continue
            m = V[name]
            print(' %-12s ovX=%s over=%d clip=%d small=%d contrast=%d | %dx%d scrollH=%d' % (name, m['overflowX'], len(m['overflowEls']), len(m['clipped']), m.get('smallTouchCount', 0), len(m['contrast']), m['vw'], m['vh'], m['docH']))
            for o in m['overflowEls'][:3]: print('    OVER', o)
            for c in m['clipped'][:3]: print('    CLIP', c)
            for s in m['smallTouch'][:8]: print('    SMALL', s)
            for c in m['contrast'][:6]: print('    CONTRAST', c)
        print(' TIP', V.get('tipOverlap'), 'PRACTOAST', V.get('pracToastGeom'), 'PRACERR', V.get('prac_err'), 'PITERR', V.get('pitintro_err'))
        print(' RCARD', V.get('rcard'), 'REVIEW', V.get('reviewSheet'), 'ERRS', V.get('console_errors'))

if __name__ == '__main__':
    main()
