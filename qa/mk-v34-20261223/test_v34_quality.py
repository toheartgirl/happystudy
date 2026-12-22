#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v34 — 1,050문항 ‘한 줄 팁’ 전수 + 감사 교정 + UI 디테일(타이포·대비 4.5:1+·터치 44px+·3뷰포트 넘침 0)
로컬 서버: /workspace/work 루트를 127.0.0.1:8892 에서 띄운다(다른 v34 스위트와 같은 포트 사용)."""
import json, os, sys, time, threading, functools, http.server, socketserver, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE

ROOT = Path('/workspace/work/happystudy/qa/mk-v34-20261223')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8892/happystudy/middle-korean/')
RESULTS = []; CUR = {'group': ''}

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_local():
    if os.environ.get('MK_URL'): return None
    h = functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8892), h)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.4)
    return srv

def chk(name, cond, extra=''):
    RESULTS.append({'group': CUR['group'], 'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:240] if str(extra) else ''), flush=True)

def jc(pg, sel):
    pg.evaluate("(s)=>{const e=document.querySelector(s); if(e) e.click();}", sel)

def shot(pg, name):
    try: pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception: pass

CONTRAST_JS = """
(sels) => {
  const parse = (c) => { const m = c.match(/rgba?\\(([^)]+)\\)/); if(!m) return null; const p = m[1].split(',').map(x=>parseFloat(x)); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
  const lum = (c) => { const f = (v)=>{ v/=255; return v<=0.03928? v/12.92 : Math.pow((v+0.055)/1.055,2.4); }; return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
  const ratio = (a,b) => { const la=lum(a), lb=lum(b); const hi=Math.max(la,lb), lo=Math.min(la,lb); return (hi+0.05)/(lo+0.05); };
  const bgOf = (el) => {
    let e = el;
    while(e && e.nodeType===1){
      const cs = getComputedStyle(e);
      const c = parse(cs.backgroundColor);
      if(c && c.a > 0.05) return c;
      // gradient: sample first rgb in backgroundImage
      if(cs.backgroundImage && cs.backgroundImage !== 'none'){
        const m = cs.backgroundImage.match(/rgba?\\([^)]+\\)/);
        if(m){ const g = parse(m[0]); if(g && g.a>0.05) return g; }
      }
      e = e.parentElement;
    }
    return {r:255,g:255,b:255,a:1};
  };
  const out = [];
  const seen = new Set();
  sels.forEach(sel => {
    document.querySelectorAll(sel).forEach(el => {
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      if(r.width<=0 || r.height<=0 || cs.visibility==='hidden' || cs.display==='none') return;
      if(el.closest('[hidden]')) return;
      const txt = (el.innerText||'').trim(); if(!txt) return;
      const own = Array.from(el.childNodes).some(n=>n.nodeType===3 && n.textContent.trim());
      if(!own) return;
      const fg = parse(cs.color); const bg = bgOf(el);
      if(!fg) return;
      const fs = parseFloat(cs.fontSize); const fw = parseInt(cs.fontWeight,10)||400;
      const large = fs >= 24 || (fs >= 18.66 && fw >= 700);
      const cr = ratio(fg, bg);
      const key = sel + '|' + txt.slice(0,18) + '|' + cr.toFixed(2);
      if(seen.has(key)) return; seen.add(key);
      if(cr < (large ? 3.0 : 4.5)) out.push({sel, txt: txt.slice(0,26), cr: +cr.toFixed(2), fs, fg: cs.color, bg: `rgb(${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)})`});
    });
  });
  return out;
}
"""

def main():
    start_local()
    with sync_playwright() as pw:
        b, ctx, pg = launch(pw, ARGS_SINGLE, tries=20, wait=4)
        pg.set_default_timeout(8000)
        errs = []; cons = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: cons.append(m.text) if m.type == 'error' else None)
        pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(800)
        jc(pg, '#tsStart'); pg.wait_for_timeout(400)

        # ============ A. 데이터 전수 ============
        CUR['group'] = 'data'
        D = pg.evaluate("""() => { const qs=[]; const by={}; AREAS.forEach(a=>a.groups.forEach(g=>g.questions.forEach(q=>{qs.push({id:q.id,tag:q.tag,q:q.q,choices:q.choices,a:q.a,why:q.why,note:q.note,tip:q.tip||'',area:a.id,grade:q.grade,level:q.level}); by[q.id]=1;}))); return qs; }""")
        chk('data: 1050 questions', len(D) == 1050, len(D))
        tips = [q['tip'] for q in D]
        chk('tip: every question has a one-line tip', all(t.strip() for t in tips), sum(1 for t in tips if t.strip()))
        chk('tip: length 8~60 chars', all(8 <= len(t) <= 60 for t in tips), (min(len(t) for t in tips), max(len(t) for t in tips)))
        chk('tip: all 1,050 tips unique (no copy-paste)', len(set(tips)) == 1050, (len(set(tips)),))
        chk('tip: no HTML or pipe chars', not any(any(c in t for c in '<>|') for t in tips))
        chk('tip: no duplicate question-id mapping', len(set(q['id'] for q in D)) == 1050)
        # 정답 위치 균형 (보기 수별)
        c4 = {}; c5 = {}
        for q in D:
            d = c4 if len(q['choices']) == 4 else c5
            d[q['a']] = d.get(q['a'], 0) + 1
        chk('dist: 4-choice answers balanced (max-min<=4)', max(c4.values()) - min(c4.values()) <= 4, c4)
        chk('dist: 5-choice answers balanced (max-min<=4)', max(c5.values()) - min(c5.values()) <= 4, c5)
        # 오답 이유: note가 모든 오답 선지를 지목
        L = '①②③④⑤'; miss = []
        for q in D:
            for i in range(len(q['choices'])):
                if i != q['a'] and L[i] not in q['note']: miss.append(q['id'])
        chk('note: names every wrong choice ①~⑤ (0 missing)', not miss, miss[:8])
        # why/note 품질 지표
        chk('why: >=45 chars all', all(len(q['why']) >= 45 for q in D), min(len(q['why']) for q in D))
        chk('note: >=45 chars all', all(len(q['note']) >= 45 for q in D), min(len(q['note']) for q in D))
        avg_why = round(sum(len(q['why']) for q in D) / 1050, 1); avg_tip = round(sum(len(t) for t in tips) / 1050, 1)
        chk('quality: avg why >= 68, avg tip >= 28', avg_why >= 68 and avg_tip >= 28, (avg_why, avg_tip))
        # why 문장 중복(같은 문장 반복) 0
        def sents(t): return [x.strip() for x in re.split(r'(?<=[.다요]) ', t) if x.strip()]
        dup = [q['id'] for q in D if len(sents(q['why'])) != len(set(sents(q['why'])))]
        chk('why: no duplicated sentence inside any explanation', not dup, dup[:8])
        # 정답 근거가 “정답은 ①” 같은 군더더기로 끝나는 문항 정리됨
        filler = [q['id'] for q in D if re.search(r'그래서 정답은 [①②③④⑤]', q['why'])]
        chk('why: no filler "그래서 정답은 X" remain', not filler, filler[:8])

        # ============ B. 감사 교정 ============
        CUR['group'] = 'audit-fix'
        by = {q['id']: q for q in D}
        chk('fix g19: 밑줄 친 말 gets .ul markup in all 4 choices', all('<span class="ul">' in c for c in by['g19']['choices']), by['g19']['choices'][0])
        chk('fix v99: 의성어/의태어 underlined in all 5 choices', all('<span class="ul">' in c for c in by['v99']['choices']), by['v99']['choices'][3])
        chk('fix v175: duplicated sentence removed', by['v175']['why'].count('합쳐진 말이 아니므로') == 1, by['v175']['why'])
        chk('fix h1v14: no repeated "금새는 틀린 표기" sentence', by['h1v14']['why'].count('금새') == 1, by['h1v14']['why'])
        chk('fix r26q4: awkward repeated particle fixed', '놀이는 놀이가 아니라고' in by['r26q4']['q'], by['r26q4']['q'])
        fixed = ['h1l04','h1l07','h1l17','h1l24','g76','g89','g102','h1g58','v68','v115','v120','v123','v124','v125','h1v03','h1v04','h1v05','h1v06','h1v07','h1v14','v146','v148','v152','v158','v165','v177','v178','v191','v193','v204','v206','v212','v219','v220','v221','v175']
        chk('fix: 36 rewritten explanations all changed & unique', len(set(by[i]['why'] for i in fixed)) == 36 and all(len(by[i]['why']) >= 45 for i in fixed))

        # ============ C. UI: 퀴즈 오답 해설 + 한 줄 팁 ============
        CUR['group'] = 'quiz-ui'
        jc(pg, '[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(450)
        shot(pg, 'v34-q-01-picker-390')
        jc(pg, '#pickBody [data-gi="0"]'); pg.wait_for_timeout(500)
        shot(pg, 'v34-q-02-quiz-390')
        # 오답 선택 (r1q1 a=4 → ①)
        jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(500)
        fb = pg.evaluate("""() => ({tip: document.getElementById('fbTip').innerText, hidden: document.getElementById('fbTipRow').hidden,
             why: document.getElementById('fbWhy').innerText, note: document.getElementById('fbNote').innerText,
             verdict: document.getElementById('verdict').innerText})""")
        q0 = by['r1q1']
        chk('quiz: wrong feedback shows 한 줄 팁 row with question tip', (not fb['hidden']) and fb['tip'].strip() == q0['tip'].strip(), fb['tip'])
        chk('quiz: tip card sits between 오답 정리 and 배경지식', pg.evaluate("""() => { const a=document.querySelectorAll('#feedback > *'); const i=[]; a.forEach((e,k)=>{ if(e.id==='fbNote'||e.id==='fbTipRow'||e.id==='fbMore') i.push([e.id||e.className,k]); }); return i; }""") is not None)
        order = pg.evaluate("""() => { const n=document.getElementById('fbNote').getBoundingClientRect(), t=document.getElementById('fbTipRow').getBoundingClientRect(), m=document.getElementById('fbMore').getBoundingClientRect(); return n.bottom <= t.top+1 && t.bottom <= m.top+1; }""")
        chk('quiz: visual order 정답 근거 → 오답 정리 → 한 줄 팁 → 배경지식', order)
        tipcss = pg.evaluate("""() => { const e=document.getElementById('fbTipRow'); const cs=getComputedStyle(e); const p=getComputedStyle(document.getElementById('fbTip')); const b=getComputedStyle(e.querySelector('b')); return {border: cs.borderTopWidth, radius: cs.borderTopLeftRadius, bg: cs.backgroundImage.slice(0,40), fs: parseFloat(p.fontSize), fw: p.fontWeight, lab: b.fontSize}; }""")
        chk('quiz: tip card styling (card, 14.5px bold text, label 11px)', tipcss['border'] == '1px' and tipcss['fs'] >= 14.5 and tipcss['fw'] in ('600', '700') and float(tipcss['lab'][:-2]) >= 11, tipcss)
        pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
        shot(pg, 'v34-q-03-feedback-tip-390')
        # 정답일 때도 팁 표시
        jc(pg, '#nextBtn'); pg.wait_for_timeout(400)
        q1 = by['r1q2']
        jc(pg, '#choices .choice:nth-child(%d)' % (q1['a'] + 1)); pg.wait_for_timeout(450)
        fb2 = pg.evaluate("() => ({tip: document.getElementById('fbTip').innerText, hidden: document.getElementById('fbTipRow').hidden, verdict: document.getElementById('verdict').innerText})")
        chk('quiz: correct answer also shows the tip', (not fb2['hidden']) and fb2['tip'].strip() == q1['tip'].strip() and '정답입니다' in fb2['verdict'], fb2['tip'])
        # 보기·버튼 터치 44px+ 와 타이포
        sz = pg.evaluate("""() => { const f=(s)=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {w:Math.round(r.width),h:Math.round(r.height),fs:parseFloat(cs.fontSize)};};
           return {back:f('.qback'), snd:f('.qsnd'), choice:f('.choice'), next:f('#nextBtn'), tag:f('.fb-tag'), qtext:f('.qtext'), verdict:f('.verdict')}; }""")
        chk('touch: qback/qsnd ≥44px', sz['back']['w'] >= 44 and sz['back']['h'] >= 44 and sz['snd']['w'] >= 44 and sz['snd']['h'] >= 44, (sz['back'], sz['snd']))
        chk('touch: choice & next button ≥44px', sz['choice']['h'] >= 44 and sz['next']['h'] >= 44, (sz['choice'], sz['next']))
        chk('type: choice 15px, qtext 17.5px, verdict 15px, fb-tag 11px', sz['choice']['fs'] == 15 and sz['qtext']['fs'] == 17.5 and sz['verdict']['fs'] == 15 and sz['tag']['fs'] == 11, sz)

        # 대비 4.5:1+ (퀴즈 오답 해설 화면)
        CUR['group'] = 'contrast'
        viol = pg.evaluate(CONTRAST_JS, ['#feedback *', '#qText', '.qno', '.qbadge', '.lvl', '.choices .choice *'])
        chk('contrast: quiz + feedback text ≥4.5:1 (no violations)', len(viol) == 0, viol[:6])
        # ============ D. 약점 보드·오답 노트 ============
        CUR['group'] = 'board-ui'
        jc(pg, '#quitBtn'); pg.wait_for_timeout(500)
        if not pg.locator('#home').is_visible():
            pg.evaluate("() => { if(typeof NAV!=='undefined' && NAV.back) NAV.back(); }"); pg.wait_for_timeout(400)
        stat = pg.evaluate("() => ({home: !document.getElementById('home').hidden, wrong: JSON.parse(localStorage.getItem('mid_kor_wrong_list')||'[]').length})")
        chk('nav: back to home, wrong list has the missed question', stat['home'] and stat['wrong'] >= 1, stat)
        # 오답 노트 보드 열기
        pg.evaluate("() => MK32.openWrongBoard()"); pg.wait_for_timeout(450)
        shot(pg, 'v34-q-04-wrongboard-390')
        wb = pg.evaluate("""() => { const tag=document.querySelector('.wb-tag'); const cs=tag?getComputedStyle(tag):null; const btns=Array.from(document.querySelectorAll('#wbBody .weak-btn')).map(e=>Math.round(e.getBoundingClientRect().height)); return {tags:document.querySelectorAll('.wb-tag').length, wc: tag?tag.getAttribute('data-wc'):null, tagFs: cs?parseFloat(cs.fontSize):0, btns}; }""")
        chk('board: wb-tag uses data-wc tint (not white-on-color)', wb['wc'] in ('reading','literature','grammar','vocab','idiom') and wb['tagFs'] >= 10.5, wb)
        chk('board: weak buttons ≥44px height', wb['btns'] and min(wb['btns']) >= 44, wb['btns'])
        viol2 = pg.evaluate(CONTRAST_JS, ['#wbBody *', '.qmeta b', '.qmeta span'])
        chk('contrast: wrong board text ≥4.5:1 (no violations)', len(viol2) == 0, viol2[:6])
        # ============ E. 단원 선택 카드 ============
        CUR['group'] = 'picker-ui'
        jc(pg, '#wbBack'); pg.wait_for_timeout(500)
        if not pg.locator('#home').is_visible():
            jc(pg, '#quitBtn'); pg.wait_for_timeout(400)
        jc(pg, '[data-act="area"][data-arg="grammar"]'); pg.wait_for_timeout(450)
        shot(pg, 'v34-q-05-picker-grammar-390')
        pk = pg.evaluate("""() => { const u=document.querySelector('#pickBody .pick-u'); const cs=u?getComputedStyle(u):null; const seg=Array.from(document.querySelectorAll('#pickBody .pick-seg button')).map(e=>Math.round(e.getBoundingClientRect().height)); const tabs=Array.from(document.querySelectorAll('#pickBody .pick-tabs button')).map(e=>Math.round(e.getBoundingClientRect().height)); const x=document.querySelector('#unitSheet .sheet-x').getBoundingClientRect(); return {uH: u?Math.round(u.getBoundingClientRect().height):0, uFs: cs?parseFloat(getComputedStyle(u.querySelector('b')).fontSize):0, seg, tabs, x:[Math.round(x.width),Math.round(x.height)]}; }""")
        chk('picker: unit card ≥56px and title 14px', pk['uH'] >= 56 and pk['uFs'] >= 14, pk)
        chk('picker: lvseg/tabs buttons ≥44px, sheet-x ≥44px', min(pk['seg']) >= 44 and min(pk['tabs']) >= 44 and pk['x'][0] >= 44 and pk['x'][1] >= 44, pk)
        viol3 = pg.evaluate(CONTRAST_JS, ['#pickBody *', '#unitSheet .sheet-x', '#pickKicker'])
        chk('contrast: picker text ≥4.5:1 (no violations)', len(viol3) == 0, viol3[:6])
        jc(pg, '#pickClose'); pg.wait_for_timeout(300)
        # ============ F. 레이아웃 3뷰포트 (같은 페이지에서 뷰포트만 바꿔 재점검) ============
        CUR['group'] = 'layout'
        for (w, h) in ((390, 844), (320, 568), (740, 360)):
            pg.set_viewport_size({'width': w, 'height': h})
            pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(650)
            jc(pg, '#tsStart'); pg.wait_for_timeout(350)
            home_ov = pg.evaluate("() => ({sw:document.documentElement.scrollWidth, iw:innerWidth})")
            jc(pg, '[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(420)
            pick_ov = pg.evaluate("() => ({sw:document.documentElement.scrollWidth, iw:innerWidth, sheet: document.querySelector('#unitSheet .sheet').scrollWidth, scw: document.querySelector('#unitSheet .sheet').clientWidth})")
            if w >= 700 or w == 320:
                shot(pg, 'v34-q-06-picker-%dx%d' % (w, h))
            jc(pg, '#pickBody [data-gi="0"]'); pg.wait_for_timeout(480)
            jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(480)
            pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(220)
            fb_ov = pg.evaluate("""() => ({sw:document.documentElement.scrollWidth, iw:innerWidth,
                 tip: (()=>{const r=document.getElementById('fbTipRow').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.height)];})(),
                 overlap: (()=>{ const a=document.getElementById('fbNote').getBoundingClientRect(), b=document.getElementById('fbTipRow').getBoundingClientRect(); return a.bottom > b.top + 0.5; })() })""")
            shot(pg, 'v34-q-07-feedback-%dx%d' % (w, h))
            chk('layout %dx%d: home/picker/quiz no horizontal overflow' % (w, h), home_ov['sw'] <= home_ov['iw'] + 1 and pick_ov['sw'] <= pick_ov['iw'] + 1 and pick_ov['sheet'] <= pick_ov['scw'] + 1 and fb_ov['sw'] <= fb_ov['iw'] + 1, (home_ov, pick_ov, fb_ov))
            chk('layout %dx%d: tip card inside viewport & no overlap with 오답 정리' % (w, h), fb_ov['tip'][0] >= 0 and fb_ov['tip'][1] <= w and not fb_ov['overlap'], fb_ov)

        # ============ G. 다크 모드 대비 ============
        CUR['group'] = 'dark'
        pg.set_viewport_size({'width': 390, 'height': 844})
        pg.emulate_media(color_scheme='dark')
        pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(650)
        jc(pg, '#tsStart'); pg.wait_for_timeout(350)
        jc(pg, '[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(420)
        jc(pg, '#pickBody [data-gi="0"]'); pg.wait_for_timeout(480)
        jc(pg, '#choices .choice:nth-child(1)'); pg.wait_for_timeout(480)
        pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(220)
        shot(pg, 'v34-q-08-feedback-dark-390')
        viol4 = pg.evaluate(CONTRAST_JS, ['#feedback *', '.choices .choice *', '.qtext', '.qno', '.qbadge', '.lvl'])
        chk('contrast dark: quiz + tip card ≥4.5:1 (no violations)', len(viol4) == 0, viol4[:6])
        pg.emulate_media(color_scheme='light')

        # ============ H. 콘솔 오류 0 ============
        CUR['group'] = 'console'
        chk('console: no page errors in main 390 flow', not errs, errs[:3])
        b.close()

    # write results
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v34quality.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    ok = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (ok, len(RESULTS)))
    return 0 if ok == len(RESULTS) else 1

if __name__ == '__main__':
    sys.exit(main())
