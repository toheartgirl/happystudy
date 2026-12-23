# -*- coding: utf-8 -*-
"""하루 블록 v6(v2.4, haru-block-v12) — UI·사용성 다듬기 검증.
1. 일과 요약(수학 진행 막대 + 오늘 일과 비율) · 2. 시간표 막대 시인성(짧은 블록·긴 제목·NOW 기준선·진행 중 강조·카테고리 대비)
3. 편집/복사 시트 터치 영역(44px+)·간격·sticky · 4. 원형 타이머·대기화면 숫자 가독성/버튼 대비
5. 390×844 · 320×568 · 740×360 가로 넘침·잘림·겹침 0 · 6. 정적 파일·버전 확인
"""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
APP = pathlib.Path('/workspace/work/happystudy/haru-block')
SHOTS = HERE / 'shots'

CONTRAST_JS = r"""
window.__cx = (function(){
  function parse(s){
    s=String(s||'').trim();
    if(s==='transparent') return [0,0,0,0];
    var m=s.match(/^rgba?\(([^)]+)\)$/);
    if(m){ var p=m[1].split(/[\s,\/]+/).filter(Boolean).map(Number); return [p[0],p[1],p[2], p.length>3?p[3]:1]; }
    m=s.match(/^color\(srgb\s+([^)]+)\)$/);
    if(m){ var q=m[1].split(/[\s\/]+/).filter(Boolean).map(Number); return [q[0]*255,q[1]*255,q[2]*255,q.length>3?q[3]:1]; }
    return null;
  }
  function lum(c){ var a=c.slice(0,3).map(function(v){v/=255; return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);}); return .2126*a[0]+.7152*a[1]+.0722*a[2]; }
  function ratio(a,b){ var la=lum(a), lb=lum(b); return (Math.max(la,lb)+.05)/(Math.min(la,lb)+.05); }
  function comp(fg,bg){ return [fg[0]*fg[3]+bg[0]*(1-fg[3]), fg[1]*fg[3]+bg[1]*(1-fg[3]), fg[2]*fg[3]+bg[2]*(1-fg[3]), 1]; }
  function effBg(el){
    var stack=[], cur=el;
    while(cur && cur.nodeType===1){
      var cs=getComputedStyle(cur);
      var c=parse(cs.backgroundColor);
      if(c && c[3]>0){ stack.push(c); if(c[3]>=0.999) break; }
      cur=cur.parentElement;
    }
    var base=[255,255,255,1];
    if(stack.length && stack[stack.length-1][3]>=0.999) base=stack.pop();
    while(stack.length){ base=comp(stack.pop(),base); }
    return base;
  }
  function of(el){
    var cs=getComputedStyle(el); var fg=parse(cs.color); var bg=effBg(el);
    return {fg:fg, bg:bg, ratio:ratio(fg,bg), color:cs.color, bgColor:cs.backgroundColor};
  }
  function varColor(name, onEl){
    var d=document.createElement('div'); d.style.position='absolute'; d.style.left='-999px'; d.style.backgroundColor='var('+name+')';
    (onEl||document.body).appendChild(d); var c=parse(getComputedStyle(d).backgroundColor); d.remove(); return c;
  }
  return {parse:parse, lum:lum, ratio:ratio, comp:comp, effBg:effBg, of:of, varColor:varColor};
})();
"""

def wait_ready(pg):
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(220)

def goto_fixed(br, w=390, h=844, hh=9, mi=30, dsf=1, color='light'):
    ctx, pg, errs = new_page(br, width=w, height=h, dsf=dsf, color_scheme=color, mobile=True, init_script=CONTRAST_JS)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, hh, mi, 0, tzinfo=KST))
    goto_retry(pg, URL)
    wait_ready(pg)
    pg.wait_for_timeout(260)
    return ctx, pg, errs

def no_x(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1 && document.body.scrollWidth <= window.innerWidth + 1")

def open_card(pg, title):
    pg.evaluate("""(t) => { const cs=[...document.querySelectorAll('#schedBody .block-card')]; const c=cs.find(e=>e.querySelector('.card-title').textContent.includes(t)); if(!c) throw new Error('no card '+t); c.querySelector('.card-main').click(); }""", title)
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(380)

def touch_targets(pg):
    return pg.evaluate("""() => {
      const sels = ['#modalRoot .dur-stepper button','#modalRoot .dur-chips button','#modalRoot .tag-pick','#modalRoot .link-pick','#modalRoot .sheet-actions .btn','#modalRoot .f-input','#modalRoot .ripple-row'];
      const out=[];
      sels.forEach(sel => document.querySelectorAll(sel).forEach(e=>{
        const r=e.getBoundingClientRect(); const cs=getComputedStyle(e);
        if(cs.display==='none'||cs.visibility==='hidden'||r.width<=0) return;
        const scrollX = !!e.closest('.link-picks');
        out.push({sel:sel, id:e.id||'', h:Math.round(r.height), w:Math.round(r.width), minH: parseFloat(cs.minHeight)||0,
          left:Math.round(r.left), right:Math.round(r.right), inX: scrollX ? true : (r.left >= -1 && r.right <= innerWidth + 1), scrollX:scrollX});
      }));
      return out;
    }""")

def sheet_actions_geom(pg):
    return pg.evaluate("""() => {
      const sheet=document.querySelector('#modalRoot .sheet'); const bar=sheet.querySelector('.sheet-actions'); const cs=getComputedStyle(bar);
      const btns=[...bar.querySelectorAll('.btn')].map(b=>{ const r=b.getBoundingClientRect(); const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
        return {txt:b.textContent.trim(), id:b.id, h:Math.round(r.height), w:Math.round(r.width), inView: r.top>=0 && r.bottom<=innerHeight && r.left>=0 && r.right<=innerWidth, hit: el ? (el.closest('.btn')===b) : false}; });
      return {vh:innerHeight, scrollTop:sheet.scrollTop, scrollH:sheet.scrollHeight, clientH:sheet.clientHeight, position:cs.position, bottom:cs.bottom, bg:cs.backgroundColor, btns};
    }""")

def tag_contrasts(pg, selector, skipNow=False):
    return pg.evaluate("""([sel, skipNow]) => {
      const out=[]; const seen={};
      document.querySelectorAll(sel).forEach(e=>{
        if(skipNow && e.closest('.tl-block.now, .block-card.now')) return;
        const tag=e.textContent.trim(); if(seen[tag]) return; seen[tag]=1;
        const c=window.__cx.of(e); out.push({tag:tag, ratio:Math.round(c.ratio*100)/100, color:c.color, bg:c.bgColor});
      });
      return out;
    }""", [selector, skipNow])

def bar_clip_info(pg):
    return pg.evaluate("""() => {
      return [...document.querySelectorAll('.tl-block')].map(b=>{
        const t=b.querySelector('.tl-title'), l=b.querySelector('.tl-line2'), i=b.querySelector('.tl-info');
        const br=b.getBoundingClientRect(), ir=i.getBoundingClientRect();
        const isLong=b.classList.contains('long-title');
        const clip = isLong ? (t.scrollHeight > t.clientHeight + 1) : (t.scrollWidth > t.clientWidth + 1);
        const nt=b.querySelector('.tl-now-tag'); let nowOverlap=false;
        if(nt){ const nr=nt.getBoundingClientRect(); const sp=b.querySelector('.tl-top-handle span').getBoundingClientRect();
          nowOverlap = !(nr.right <= sp.left || nr.left >= sp.right || nr.bottom <= sp.top || nr.top >= sp.bottom); }
        return {title:t.textContent.trim(), cls:b.className, h:Math.round(br.height), infoH:Math.round(ir.height),
          titleClip:clip, lineClip:l.scrollWidth>l.clientWidth+1, infoOverflow:i.scrollHeight>i.clientHeight+1,
          short:b.classList.contains('short'), nowTagOverlap:nowOverlap, inX: br.left>=-1 && br.right<=innerWidth+1};
      });
    }""")

def responsive_checks(br, w, h, tag):
    ctx, pg, errs = goto_fixed(br, w, h, 9, 30, dsf=1)
    res = {'tag': tag, 'ov': {}}
    res['ov']['schedule'] = no_x(pg)
    # cards layout
    cards = pg.evaluate("""() => [...document.querySelectorAll('#schedBody .block-card')].map(c=>{ const r=c.getBoundingClientRect(); return {w:Math.round(r.width), right:Math.round(r.right), title:c.querySelector('.card-title').textContent.trim(), cardOverflow: c.scrollWidth > c.clientWidth + 1}; })""")
    res['cards_in_x'] = all(c['cardOverflow'] is False and c['right'] <= w + 1 for c in cards)
    res['math_in'] = pg.evaluate("""() => { const m=document.querySelector('#mathCard').getBoundingClientRect(); const bad=[...document.querySelectorAll('#mathCard *')].filter(e=>{const r=e.getBoundingClientRect(); return r.width>0 && (r.right>m.right+1 || r.left<m.left-1);}).map(e=>e.className||e.id||e.tagName); return {ok:bad.length===0, bad:bad.slice(0,5)}; }""")
    res['daymix_in'] = pg.evaluate("""() => { const m=document.querySelector('#dayMix'); if(!m) return true; const mr=m.getBoundingClientRect(); return [...m.querySelectorAll('*')].every(e=>{const r=e.getBoundingClientRect(); return r.width===0 || (r.left>=mr.left-1 && r.right<=mr.right+1);}); }""")
    # bar view
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    res['ov']['bar'] = no_x(pg)
    bi = bar_clip_info(pg)
    res['bar_clip'] = [b for b in bi if b['titleClip'] or b['lineClip'] or b['infoOverflow'] or not b['inX'] or b['nowTagOverlap']]
    res['bar_short'] = sum(1 for b in bi if b['short'])
    # bar now label inside gutter and not overlapping a block
    res['now_geom'] = pg.evaluate("""() => { const nl=document.querySelector('#nowLine'); const sp=nl.querySelector('span'); const r=sp.getBoundingClientRect(); const bl=[...document.querySelectorAll('.tl-block')]; const hit=bl.some(b=>{const br=b.getBoundingClientRect(); return !(r.right<=br.left+0.5 || r.left>=br.right || r.bottom<=br.top || r.top>=br.bottom);}); return {inX:r.left>=0&&r.right<=innerWidth, hitBlock:hit, txt:sp.textContent}; }""")
    pg.evaluate("() => { const b=document.querySelector('.tl-block.now'); if(b) b.scrollIntoView({block:'center'}); }"); pg.wait_for_timeout(220)
    pg.screenshot(path=str(SHOTS / ('v6-r-%s-bar.png' % tag)))
    # edit sheet
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(120)
    pg.evaluate("document.querySelector('#viewSeg [data-view=\"cards\"]').click()"); pg.wait_for_timeout(300)
    open_card(pg, '연산 워밍업')
    res['edit_targets'] = [t for t in touch_targets(pg) if t['h'] < 44 or t['w'] < 44]
    res['edit_targets_x'] = [t for t in touch_targets(pg) if not t['inX']]
    sa = sheet_actions_geom(pg)
    res['edit_actions_ok'] = sa['position'] == 'sticky' and sa['bottom'] == '0px' and all(b['inView'] and b['hit'] and b['h'] >= 44 and b['w'] >= 44 for b in sa['btns'])
    pg.screenshot(path=str(SHOTS / ('v6-r-%s-edit.png' % tag)))
    pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop = 99999"); pg.wait_for_timeout(250)
    res['edit_bottom'] = pg.evaluate("""() => { const s=document.querySelector('#modalRoot .sheet'); const m=document.querySelector('#editMemo').getBoundingClientRect(); const b=document.querySelector('#modalRoot .sheet-actions').getBoundingClientRect(); return {memoBottom:Math.round(m.bottom), barTop:Math.round(b.top), inView:m.top>=0&&m.bottom<=innerHeight, ok:m.bottom<=b.top+1 && m.top>=0}; }""")
    # copy sheet
    pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop=0"); pg.wait_for_timeout(120)
    pg.click('#editCopy'); pg.wait_for_timeout(400)
    ci = pg.evaluate("""() => { const q=s=>document.querySelector(s); const note=q('#copyNote'); const r=note.getBoundingClientRect(); return {title:q('.sheet-title').textContent.trim(), note:note.textContent.trim(), noteInView:r.top>=0&&r.bottom<=innerHeight, btns:[...document.querySelectorAll('#modalRoot .sheet-actions .btn')].map(e=>e.textContent.trim()), targets:[...document.querySelectorAll('#modalRoot .dur-stepper button, #modalRoot .dur-chips button, #modalRoot .tag-pick, #modalRoot .link-pick, #modalRoot .sheet-actions .btn')].map(e=>{const b=e.getBoundingClientRect(); const sc=!!e.closest('.link-picks'); return {h:Math.round(b.height),w:Math.round(b.width),inX: sc ? true : (b.left>=-1&&b.right<=innerWidth+1)};})}; }""")
    res['copy'] = {'title': ci['title'], 'note': ci['note'], 'noteInView': ci['noteInView'], 'btns': ci['btns'],
                   'small': [x for x in ci['targets'] if x['h'] < 44 or x['w'] < 44 or not x['inX']]}
    pg.screenshot(path=str(SHOTS / ('v6-r-%s-copy.png' % tag)))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    # timer
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(300)
    res['ov']['timer'] = no_x(pg)
    res['timer_geom'] = pg.evaluate("""() => { const c=document.querySelector('.tt-center').getBoundingClientRect(); const t=document.querySelector('#timerTime').getBoundingClientRect(); const l=document.querySelector('#timerState').getBoundingClientRect(); const ctrl=[...document.querySelectorAll('.timer-ctrl .btn, #timerDone')].map(e=>{const r=e.getBoundingClientRect(); return {id:e.id,h:Math.round(r.height),w:Math.round(r.width),inX:r.left>=-1&&r.right<=innerWidth+1};}); return {timeFits: t.width <= c.width-8 && t.top>=c.top && t.bottom<=c.bottom, labelFits: l.width<=c.width-4 && l.bottom<=c.bottom, ctrlOk: ctrl.every(x=>x.h>=44&&x.w>=44&&x.inX), ctrl}; }""")
    pg.screenshot(path=str(SHOTS / ('v6-r-%s-timer.png' % tag)))
    # stand
    pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(450)
    res['ov']['stand'] = no_x(pg)
    res['stand_geom'] = pg.evaluate("""() => { const c=document.querySelector('#standClock'); const r=document.querySelector('#standNow').getBoundingClientRect(); const btns=[...document.querySelectorAll('.stand-ctrl .st-btn, .stand-topbtns .st-chip')].map(e=>{const q=e.getBoundingClientRect(); return {id:e.id,h:Math.round(q.height),w:Math.round(q.width),inX:q.left>=-1&&q.right<=innerWidth+1};}); return {clockNoOverflow: c.scrollWidth<=c.clientWidth+1, clockW:Math.round(c.getBoundingClientRect().width), vw:innerWidth, nowInX: r.left>=-1&&r.right<=innerWidth+1, btnsOk: btns.every(x=>x.h>=44&&x.w>=44&&x.inX), btns}; }""")
    pg.screenshot(path=str(SHOTS / ('v6-r-%s-stand.png' % tag)))
    res['errs'] = errs[:3]
    ctx.close()
    return res

with sync_playwright() as pw:
    br = launch(pw)

    # ═══════════ 1. 정적 파일 · 요약 카드(수학 진행 + 오늘 일과 비율) ═══════════
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    R.ok('1.01 sw.js: CACHE haru-block-v12 · 네트워크 우선 2초 · no-store 유지', "const CACHE = 'haru-block-v12'" in sw and 'NET_TIMEOUT = 2000' in sw and "cache: 'no-store'" in sw and 'function networkFirst' in sw)
    R.ok('1.02 app.js: HB.version 2.10 · 요약 비율(day-mix) · short/long-title · tl-now-tag · card-prog · tt-inner 코드', "version: '2.10'" in appjs and 'day-mix' in appjs and 'dayMixBar' in appjs and 'long-title' in appjs and 'tl-now-tag' in appjs and 'card-prog' in appjs and 'tt-inner' in appjs)
    R.ok('1.03 index.html: v6 스타일(요약 비율·짧은 블록·NOW 기준선·진행 강조·터치 44px) 포함', '.day-mix{' in html and '.tl-block.short{' in html and '.tl-block.now{' in html and '.now-line span{' in html and '.card-prog{' in html and '.tt-inner{' in html and '.dur-chips button{min-height:44px' in html and '.link-pick{flex:none;min-height:44px' in html)

    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=2)
    R.ok('1.04 기본 화면: 수학 5시간 10분 · 21블록 · 수학 막대 5조각(완료 0)', pg.inner_text('#mathTotal').strip() == '5시간 10분' and pg.eval_on_selector_all('#schedBody .block-card', 'e=>e.length') == 21 and pg.eval_on_selector_all('#mathBar .math-seg', 'e=>e.length') == 5 and pg.eval_on_selector_all('#mathBar .math-seg.done', 'e=>e.length') == 0, pg.inner_text('#mathTotal'))
    R.ok('1.05 수학 완료 배지 “0 / 5 블록 완료” · 기존 하단 문구 유지', pg.inner_text('#mathCountPill').strip() == '0 / 5 블록 완료' and '수학 5블록 · 0블록 완료' in pg.inner_text('#mathFoot') and '공부 블록 합계 8시간 20분' in pg.inner_text('.math-foot'), (pg.inner_text('#mathCountPill'), pg.inner_text('.math-foot')))
    dm = pg.inner_text('#dayMix')
    R.ok('1.06 오늘 일과 비율: 깨어 있는 시간 13시간 30분 · 공부 8시간 20분 62% · 휴식·생활 5시간 10분 38%', '오늘 일과 비율' in dm and '깨어 있는 시간 13시간 30분' in dm and '공부' in dm and '8시간 20분' in dm and '62%' in dm and '휴식·생활' in dm and '5시간 10분' in dm and '38%' in dm, dm.replace('\n', ' | '))
    dmbar = pg.evaluate("""() => { const bar=document.querySelector('#dayMixBar'); const segs=[...bar.querySelectorAll('i')]; const ws=segs.map(e=>e.getBoundingClientRect().width); const cs=segs.map(e=>getComputedStyle(e)); return {aria:bar.getAttribute('aria-label'), ws:ws, ratio: ws[0]/(ws[0]+ws[1]), colors:[cs[0].backgroundColor, cs[1].backgroundColor], bgis:[cs[0].backgroundImage, cs[1].backgroundImage]}; }""")
    R.ok('1.07 오늘 일과 비율 미니 바: 공부 62% 비율 시각화 · 두 색 구분 · aria-label', dmbar['aria'] == '공부 62%, 휴식·생활 38%' and abs(dmbar['ratio'] - 0.6173) < 0.02 and dmbar['colors'][0] != dmbar['colors'][1], dmbar)
    R.ok('1.08 수학 막대 조각 색·형태: 미완료는 은은한 틴트(그라데이션 없음) · 완료는 진한 그라데이션+체크', pg.evaluate("() => getComputedStyle(document.querySelector('#mathBar .math-seg')).backgroundImage") == 'none', '')
    pg.screenshot(path=str(SHOTS / 'v6-01-summary-top.png'))
    # 완료 체크 1개 → 요약 반영
    c = [x for x in pg.query_selector_all('#schedBody .block-card') if '연산 워밍업' in x.inner_text()][0]
    c.query_selector('.check-btn').click(); pg.wait_for_selector('.rate-sheet'); pg.click('#rateSkip'); pg.wait_for_timeout(300)
    done_info = pg.evaluate("""() => { const d=document.querySelector('#mathBar .math-seg.done'); const p=[...document.querySelectorAll('#mathBar .math-seg')].find(e=>!e.classList.contains('done')); return {doneBi: d?getComputedStyle(d).backgroundImage:'', doneAfter: d?getComputedStyle(d,'::after').content:'', pendBi: p?getComputedStyle(p).backgroundImage:''}; }""")
    R.ok('1.09 수학 1블록 완료 → 배지 1 / 5 · 막대 1조각 완료(체크 표시) · 미완료 조각과 구분', pg.inner_text('#mathCountPill').strip() == '1 / 5 블록 완료' and pg.eval_on_selector_all('#mathBar .math-seg.done', 'e=>e.length') == 1 and '1블록 완료' in pg.inner_text('#mathFoot') and 'linear-gradient' in done_info['doneBi'] and '✓' in done_info['doneAfter'] and done_info['pendBi'] == 'none', done_info)
    R.ok('1.10 390×844 요약 카드 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    ctx.close()

    # ═══════════ 2. 편집·복사 시트 터치 영역 44px · 요약 스트립 · sticky ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=2)
    open_card(pg, '연산 워밍업')
    tt = touch_targets(pg)
    bad_touch = [t for t in tt if t['h'] < 44 or t['w'] < 44 or not t['inX']]
    R.ok('2.01 편집 시트 터치 영역: 스테퍼·길이칩·과목칩·링크칩·입력·액션 모두 높이/너비 44px 이상 · 화면 안', len(tt) >= 28 and not bad_touch, (len(tt), bad_touch[:5]))
    R.ok('2.02 입력칸 높이 46px 이상 · 길이 칩 5열 그리드(2줄)로 정돈', all(t['h'] >= 46 for t in tt if 'f-input' in t['sel']) and pg.evaluate("""() => { const bs=[...document.querySelectorAll('#modalRoot .dur-chips button')].map(e=>Math.round(e.getBoundingClientRect().top)); return new Set(bs).size===2 && bs.filter(y=>y===bs[0]).length===5; }"""))
    end1 = pg.evaluate("""() => { const e=document.querySelector('#editEnd'); const c=getComputedStyle(e); return {txt:e.textContent.replace(/\\s+/g,' ').trim(), bg:c.backgroundColor, tc:e.style.getPropertyValue('--tc').trim(), h:Math.round(e.getBoundingClientRect().height)}; }""")
    R.ok('2.03 편집 시트 요약 스트립: 08:25 – 09:05 · 40분 블록 · 과목 색 틴트', end1['txt'].startswith('08:25 – 09:05') and '40분 블록' in end1['txt'] and end1['tc'] == '#F0643C' and end1['bg'] != 'rgba(0, 0, 0, 0)' and end1['h'] >= 30, end1)
    pg.click('#tagGrid [data-tagpick="한문"]'); pg.wait_for_timeout(120)
    end2 = pg.evaluate("""() => { const e=document.querySelector('#editEnd'); return {bg:getComputedStyle(e).backgroundColor, tc:e.style.getPropertyValue('--tc').trim()}; }""")
    R.ok('2.04 과목 바꾸면 요약 스트립 색도 함께 변경(한문)', end2['tc'] == '#A6723A' and end2['bg'] != end1['bg'], (end1['bg'], end2))
    pg.click('#tagGrid [data-tagpick="수학"]'); pg.wait_for_timeout(100)
    sa = sheet_actions_geom(pg)
    R.ok('2.05 하단 액션 바 sticky · 스크롤 0에서 취소|복사|삭제|저장 4버튼 뷰포트 안·히트·높이 48px', sa['position'] == 'sticky' and sa['bottom'] == '0px' and [b['txt'] for b in sa['btns']] == ['취소', '복사', '삭제', '저장'] and all(b['inView'] and b['hit'] and b['h'] >= 44 for b in sa['btns']) and all(b['h'] >= 48 for b in sa['btns']), sa)
    pg.screenshot(path=str(SHOTS / 'v6-02-edit-sheet.png'))
    pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop = 99999"); pg.wait_for_timeout(250)
    mb = pg.evaluate("""() => { const m=document.querySelector('#editMemo').getBoundingClientRect(); const b=document.querySelector('#modalRoot .sheet-actions').getBoundingClientRect(); return {memoBottom:Math.round(m.bottom), barTop:Math.round(b.top), memoTop:Math.round(m.top), ok:m.bottom<=b.top+1 && m.top>=0}; }""")
    R.ok('2.06 맨 아래 스크롤: 메모 입력칸이 sticky 액션 바 위에 온전히 보임(겹침 0)', mb['ok'], mb)
    pg.screenshot(path=str(SHOTS / 'v6-03-edit-bottom.png'))
    pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop = 0"); pg.wait_for_timeout(150)
    pg.click('#editCopy'); pg.wait_for_timeout(420)
    ci = pg.evaluate("""() => { const q=s=>document.querySelector(s); const n=q('#copyNote'); const r=n.getBoundingClientRect(); const ts=[...document.querySelectorAll('#modalRoot .dur-stepper button, #modalRoot .dur-chips button, #modalRoot .tag-pick, #modalRoot .link-pick, #modalRoot .sheet-actions .btn')].map(e=>{const b=e.getBoundingClientRect(); const sc=!!e.closest('.link-picks'); return {h:Math.round(b.height),w:Math.round(b.width),inX: sc ? true : (b.left>=-1&&b.right<=innerWidth+1)};}); return {title:q('.sheet-title').textContent.trim(), note:n.textContent.trim(), noteInView:r.top>=0&&r.bottom<=innerHeight, ripple:q('#editRipple').checked, start:q('#editStart').value, dur:q('#editDurTxt').textContent.trim(), btns:[...document.querySelectorAll('#modalRoot .sheet-actions .btn')].map(e=>e.textContent.trim()), small:ts.filter(x=>x.h<44||x.w<44||!x.inX).length}; }""")
    R.ok('2.07 복사본 추가 시트: 안내 1줄·내용 그대로·ripple 기본 꺼짐·취소|저장 · 모든 터치 44px+ · 화면 안', ci['title'] == '복사본 추가' and ci['note'] == '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' and ci['noteInView'] and ci['ripple'] is False and ci['start'] == '09:05' and ci['dur'] == '40분' and ci['btns'] == ['취소', '저장'] and ci['small'] == 0, ci)
    pg.screenshot(path=str(SHOTS / 'v6-04-copy-sheet.png'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    R.ok('2.08 390×844 편집/복사 시트 가로 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    ctx.close()

    # ═══════════ 3. 시간표 막대: 짧은 블록·긴 제목·NOW 기준선·진행 중 강조·카테고리 대비 ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=2)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(650)
    R.ok('3.01 막대 보기: 21블록 · 손잡이 3종 21개씩 · 힌트 유지 · 상시 ↩️ 버튼 유지', pg.eval_on_selector_all('.tl-block', 'e=>e.length') == 21 and pg.eval_on_selector_all('.tl-top-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e=>e.length') == 21 and pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이' and pg.is_visible('#undoBtn'), pg.inner_text('.bar-hint'))
    now = pg.evaluate("""() => { const b=document.querySelector('.tl-block.now'); if(!b) return null; const tag=b.querySelector('.tl-now-tag'); const br=b.getBoundingClientRect(); const nl=document.querySelector('#nowLine'); const nr=nl.getBoundingClientRect(); const nsp=nl.querySelector('span'); const sr=nsp.getBoundingClientRect(); const base=document.querySelector('.tl-block:not(.now)'); const cs=getComputedStyle(b), cbs=getComputedStyle(base); return {title:b.querySelector('.tl-title').textContent.trim(), count:document.querySelectorAll('.tl-block.now').length, prog:b.style.getPropertyValue('--prog').trim(), tag:tag?tag.textContent.trim():'', bg:cs.backgroundImage, border:cs.borderTopColor, baseBorder:cbs.borderTopColor, shadow:cs.boxShadow, nlHidden:nl.hidden, nlText:nsp.textContent.trim(), nlBg:getComputedStyle(nl).backgroundColor, lineY:Math.round(nr.top), blockTop:Math.round(br.top), blockBottom:Math.round(br.bottom), labelRight:Math.round(sr.right), blockLeft:Math.round(br.left), inX:sr.left>=0&&sr.right<=innerWidth }; }""")
    R.ok('3.02 진행 중 블록(.now) 1개 = 수학 개념·원리 탐구 · “지금 36%” 배지 · --prog 36%', now and now['count'] == 1 and now['title'] == '수학 개념·원리 탐구' and now['prog'] == '36%' and now['tag'] == '지금 36%', now)
    R.ok('3.03 진행 중 블록 은은한 강조: 그라데이션 진행 채움·테두리·그림자 / 일반 블록과 구분', now and 'linear-gradient' in now['bg'] and now['border'] != now['baseBorder'] and now['shadow'] != 'none', now)
    R.ok('3.04 NOW 기준선: 현재 시각 “09:30” · 활성 블록 안을 통과 · 라벨은 왼쪽 시간축(블록과 겹침 0)', now and (not now['nlHidden']) and now['nlText'] == '09:30' and now['lineY'] >= now['blockTop'] and now['lineY'] <= now['blockBottom'] and now['labelRight'] <= now['blockLeft'] + 1 and now['inX'] and now['nlBg'] != 'rgba(0, 0, 0, 0)', now)
    bi = bar_clip_info(pg)
    R.ok('3.05 짧은 블록(≤60분)은 compact 행(18/1fr/28)로 여백 확보 · 15~30분 블록 수 포함', sum(1 for b in bi if b['short']) >= 12 and all(b['infoH'] >= 40 for b in bi if b['short']), (sum(1 for b in bi if b['short']), min(b['infoH'] for b in bi if b['short'])))
    R.ok('3.06 390에서 21블록 제목·시간·태그 모두 잘림 없음', not [b for b in bi if b['titleClip'] or b['lineClip'] or b['infoOverflow']], [b for b in bi if b['titleClip'] or b['lineClip'] or b['infoOverflow']][:3])
    R.ok('3.07 활성 블록 “지금 36%” 배지가 시작 손잡이 글자와 겹치지 않음 · 블록 화면 안', not [b for b in bi if b['nowTagOverlap'] or not b['inX']], [b for b in bi if b['nowTagOverlap'] or not b['inX']][:3])
    pg.evaluate("() => { const b=document.querySelector('.tl-block.now'); if(b) b.scrollIntoView({block:'center'}); }"); pg.wait_for_timeout(220)
    pg.screenshot(path=str(SHOTS / 'v6-05-bar-active.png'))
    # 짧은 블록 구간(방 정리/물·스트레칭) 화면
    pg.evaluate("() => { const b=[...document.querySelectorAll('.tl-block')].find(e=>e.querySelector('.tl-title').textContent.includes('방 정리')); b.scrollIntoView({block:'center'}); }"); pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / 'v6-06-bar-short.png'))
    # 카테고리 배지 대비 (막대 태그 + 카드 태그)
    tcl = tag_contrasts(pg, '.tl-block:not(.now) .tl-tag')
    badt = [x for x in tcl if x['ratio'] < 4.5]
    R.ok('3.08 막대 카테고리 배지 대비 4.5:1 이상 (모든 과목·활동)', len(tcl) >= 8 and not badt, (len(tcl), badt))
    # 시간표 다시 카드로 → 활성 카드 강조·태그 대비
    pg.click('#viewSeg [data-view="cards"]'); pg.wait_for_timeout(400)
    ac = pg.evaluate("""() => { const c=document.querySelector('.block-card.now'); if(!c) return null; const r=c.getBoundingClientRect(); const prog=c.querySelector('.card-prog i'); const pill=c.querySelector('.now-pill'); const pr=prog?prog.getBoundingClientRect():null, bar=prog?prog.parentElement.getBoundingClientRect():null; return {title:c.querySelector('.card-title').textContent.trim(), bg:getComputedStyle(c).backgroundImage, shadow:getComputedStyle(c).boxShadow, pill:pill?pill.textContent.trim():'', progPct:pr&&bar?Math.round(pr.width/bar.width*100):-1, count:document.querySelectorAll('.block-card.now').length}; }""")
    R.ok('3.09 카드 목록 진행 중 카드: 그라데이션·그림자·“지금” 배지·하단 진행 바 36%', ac and ac['count'] == 1 and ac['title'] == '수학 개념·원리 탐구' and 'linear-gradient' in ac['bg'] and ac['shadow'] != 'none' and ac['pill'] == '지금' and 30 <= ac['progPct'] <= 42, ac)
    tcc = tag_contrasts(pg, '.block-card:not(.now) .tag-chip')
    badc = [x for x in tcc if x['ratio'] < 4.5]
    R.ok('3.10 카드 카테고리 칩 대비 4.5:1 이상 (모든 과목·활동)', len(tcc) >= 8 and not badc, (len(tcc), badc))
    npc = pg.evaluate("() => { const p=document.querySelector('.block-card.now .now-pill'); return window.__cx.of(p); }")
    R.ok('3.11 “지금” 배지 대비 4.5:1 이상', npc['ratio'] >= 4.5, npc)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / 'v6-07-card-active.png'))
    R.ok('3.12 390 막대/카드 가로 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    ctx.close()

    # ═══════════ 4. 원형 타이머 가독성·버튼 대비 ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 10, dsf=2)
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(400)
    tinfo = pg.evaluate("""() => { const c=document.querySelector('.tt-center').getBoundingClientRect(); const t=document.querySelector('#timerTime'); const tr=t.getBoundingClientRect(); const label=document.querySelector('#timerState'); return {time:t.textContent.trim(), wedge:!!document.querySelector('#ttWedge'), inner:!!document.querySelector('.tt-inner'), timeFits: tr.width <= c.width-8 && tr.top>=c.top && tr.bottom<=c.bottom && t.scrollWidth<=t.clientWidth+1, fsize:parseFloat(getComputedStyle(t).fontSize), labelContrast:window.__cx.of(label).ratio, label:label.textContent.trim()}; }""")
    R.ok('4.01 원형 타이머(v12 원래 시간 기본): 실제 남은 1:05:00(09:10 · 수학 개념 09:05–10:15) · 중심 56% · 숫자 잘림 없음 · 안쪽 링 장식', re.match(r'^1:0[45]:[0-5]\d$', tinfo['time']) is not None and tinfo['wedge'] and tinfo['inner'] and tinfo['timeFits'] and tinfo['fsize'] >= 28, tinfo)
    R.ok('4.02 타이머 상태 문구 대비 4.5:1 이상 · 실제 시계와 같은 “집중하는 중…”', tinfo['labelContrast'] >= 4.5 and tinfo['label'] == '집중하는 중…', tinfo)
    pg.clock.run_for(5000); pg.wait_for_timeout(150)
    R.ok('4.03 실제 시간 5초 경과 → 타이머도 5초 줄어듦(버튼 없이도 자동 감소) · 집중하는 중', re.match(r'^1:04:5\d$', pg.inner_text('#timerTime')) is not None and '집중하는 중' in pg.inner_text('#timerState'), pg.inner_text('#timerTime'))
    pg.screenshot(path=str(SHOTS / 'v6-08-timer-running.png'))
    btns = pg.evaluate("""() => {
      const cx=window.__cx;
      function ct(sel){ const e=document.querySelector(sel); const r=e.getBoundingClientRect(); const c=cx.of(e); return {sel:sel,h:Math.round(r.height),w:Math.round(r.width),ratio:Math.round(c.ratio*100)/100, color:getComputedStyle(e).color, bg:getComputedStyle(e).backgroundColor}; }
      const main=document.querySelector('#timerStart'); const mc=cx.parse(getComputedStyle(main).color);
      const b1=cx.varColor('--brand'), b2=cx.varColor('--brand-2'), g=cx.varColor('--green');
      const done=document.querySelector('#timerDone');
      return {reset:ct('#timerReset'), plus:ct('#timerPlus'), done:ct('#timerDone'), start:ct('#timerStart'),
        startContrast:Math.min(cx.ratio(mc,b1),cx.ratio(mc,b2)), doneContrast:cx.ratio(cx.parse(getComputedStyle(done).color), g),
        allH: [...document.querySelectorAll('.timer-ctrl .btn, #timerDone')].every(e=>e.getBoundingClientRect().height>=44), allInX: [...document.querySelectorAll('.timer-ctrl .btn, #timerDone')].every(e=>{const r=e.getBoundingClientRect(); return r.left>=0&&r.right<=innerWidth;})};
    }""")
    R.ok('4.04 타이머 버튼 대비: 시작(브랜드 그라데이션) 4.5:1+ · 완료(초록) 4.5:1+ · +5분/초기화 4.5:1+', btns['startContrast'] >= 4.5 and btns['doneContrast'] >= 4.5 and btns['plus']['ratio'] >= 4.5 and btns['reset']['ratio'] >= 4.5, btns)
    R.ok('4.05 타이머 버튼 터치 영역 44px+ · 화면 안 · 54px', btns['allH'] and btns['allInX'] and btns['reset']['h'] >= 52 and btns['start']['h'] >= 52, btns)
    R.ok('4.06 타이머 화면 가로 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    ctx.close()

    # ═══════════ 5. 대기화면: 리얼 블랙 · 밝은 낮 숫자 가독성·버튼 대비 ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=2)
    pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(500)
    sb = pg.evaluate("""() => {
      const cx=window.__cx; const root=document.querySelector('#standRoot');
      function conv(sel){ const e=document.querySelector(sel); const c=cx.of(e); const r=e.getBoundingClientRect(); return {ratio:Math.round(c.ratio*100)/100, h:Math.round(r.height), color:getComputedStyle(e).color, bg:getComputedStyle(e).backgroundColor}; }
      const clock=document.querySelector('#standClock');
      return {theme:root.getAttribute('data-theme'), black:document.body.classList.contains('stand-black'), clock:clock.textContent.trim(), clockNoOverflow:clock.scrollWidth<=clock.clientWidth+1,
        clockRatio:cx.of(clock).ratio, now:conv('#standNow .stand-remain'), pct:conv('.stand-pct'), next:conv('.stand-next'), chip:conv('#standThemeBtn'),
        ctrl:[conv('#stStart'),conv('#stPlus'),conv('#stDone')],
        btnH:[...document.querySelectorAll('.stand-ctrl .st-btn, .stand-topbtns .st-chip')].map(e=>Math.round(e.getBoundingClientRect().height)),
        remain:document.querySelector('#standRemain').textContent.trim(), pctTxt:document.querySelector('.stand-pct').textContent.trim()};
    }""")
    R.ok('5.01 대기화면 기본 저전력 검정 · 큰 시계 09:30:xx · 숫자 넘침 없음', sb['theme'] == 'black' and sb['black'] and sb['clock'].startswith('09:30:') and sb['clockNoOverflow'], (sb['theme'], sb['clock']))
    R.ok('5.02 검정 대기화면 숫자·라벨 대비 4.5:1+ (시계·남은시간·진행률·다음일정)', sb['clockRatio'] >= 4.5 and sb['now']['ratio'] >= 4.5 and sb['pct']['ratio'] >= 4.5 and sb['next']['ratio'] >= 4.5, {'clock': round(sb['clockRatio'],2), 'now': sb['now'], 'pct': sb['pct'], 'next': sb['next']})
    R.ok('5.03 검정 대기화면 버튼 대비 4.5:1+ (시작·+5분·완료·상단 칩) · 높이 44px+', all(x['ratio'] >= 4.5 for x in sb['ctrl']) and sb['chip']['ratio'] >= 4.5 and all(h >= 44 for h in sb['btnH']), {'ctrl': sb['ctrl'], 'chip': sb['chip'], 'btnH': sb['btnH']})
    R.ok('5.04 남은 시간 45분 0초 · 36% 표시', '45분 0초' in sb['remain'] and sb['pctTxt'] == '36%', (sb['remain'], sb['pctTxt']))
    pg.screenshot(path=str(SHOTS / 'v6-09-stand-black.png'))
    pg.click('#standThemeBtn'); pg.wait_for_timeout(350)
    sd = pg.evaluate("""() => {
      const cx=window.__cx; const root=document.querySelector('#standRoot');
      function conv(sel){ const e=document.querySelector(sel); const c=cx.of(e); const r=e.getBoundingClientRect(); return {ratio:Math.round(c.ratio*100)/100, h:Math.round(r.height), color:getComputedStyle(e).color, bg:getComputedStyle(e).backgroundColor}; }
      const clock=document.querySelector('#standClock');
      return {theme:root.getAttribute('data-theme'), black:document.body.classList.contains('stand-black'), clockNoOverflow:clock.scrollWidth<=clock.clientWidth+1,
        clockRatio:cx.of(clock).ratio, now:conv('.stand-remain'), pct:conv('.stand-pct'), next:conv('.stand-next'), date:conv('.stand-date'),
        ctrl:[conv('#stStart'),conv('#stPlus'),conv('#stDone')], chipOn:conv('#standWakeBtn')};
    }""")
    R.ok('5.05 밝은 낮 테마 전환 · stand-black 해제 · 숫자 대비 4.5:1+ (시계·남은시간·진행률·다음일정)', sd['theme'] == 'day' and not sd['black'] and sd['clockNoOverflow'] and sd['clockRatio'] >= 4.5 and sd['now']['ratio'] >= 4.5 and sd['pct']['ratio'] >= 4.5 and sd['next']['ratio'] >= 4.5, {'clock': round(sd['clockRatio'],2), 'now': sd['now'], 'pct': sd['pct'], 'next': sd['next']})
    R.ok('5.06 밝은 낮 버튼 대비 4.5:1+ (시작·+5분·완료)', all(x['ratio'] >= 4.5 for x in sd['ctrl']), sd['ctrl'])
    pg.screenshot(path=str(SHOTS / 'v6-10-stand-day.png'))
    R.ok('5.07 대기화면 가로 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    ctx.close()

    # ═══════════ 6. 390×844 · 320×568 · 740×360 반응형 (가로 스크롤·잘림·겹침 0) ═══════════
    for (w, h, tag) in [(390, 844, '390'), (320, 568, '320'), (740, 360, '740x360')]:
        res = responsive_checks(br, w, h, tag)
        R.ok('6.%s-1 %dx%d 가로 넘침 0 (카드·막대·타이머·대기화면) · 콘솔 오류 0' % (tag, w, h), all(res['ov'].values()) and len(res['errs']) == 0, (res['ov'], res['errs']))
        R.ok('6.%s-2 카드·요약 카드·일과 비율 내부 요소 화면 밖으로 넘침 없음' % tag, res['cards_in_x'] and res['math_in']['ok'] and res['daymix_in'], (res['cards_in_x'], res['math_in'], res['daymix_in']))
        R.ok('6.%s-3 시간표 막대 21블록 제목·시간 잘림/겹침 0 · 짧은 블록 compact %d개' % (tag, res['bar_short']), len(res['bar_clip']) == 0 and res['bar_short'] >= 12, res['bar_clip'][:3])
        R.ok('6.%s-4 NOW 기준선 라벨 왼쪽 축 안 · 블록 겹침 0 · “09:30”' % tag, res['now_geom']['txt'] == '09:30' and res['now_geom']['inX'] and not res['now_geom']['hitBlock'], res['now_geom'])
        R.ok('6.%s-5 편집·복사 시트 터치 44px+ · 화면 안 · sticky 액션 4버튼 · 하단 메모 겹침 0' % tag, not res['edit_targets'] and not res['edit_targets_x'] and res['edit_actions_ok'] and res['edit_bottom']['ok'] and res['copy']['title'] == '복사본 추가' and res['copy']['note'] == '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' and res['copy']['noteInView'] and res['copy']['btns'] == ['취소', '저장'] and not res['copy']['small'], (res['edit_targets'][:3], res['edit_targets_x'][:3], res['edit_actions_ok'], res['edit_bottom'], res['copy']))
        R.ok('6.%s-6 타이머 숫자·상태 문구 중심 안 · 버튼 44px+ · 대기화면 시계 넘침 없음·버튼 44px+' % tag, res['timer_geom']['timeFits'] and res['timer_geom']['labelFits'] and res['timer_geom']['ctrlOk'] and res['stand_geom']['clockNoOverflow'] and res['stand_geom']['nowInX'] and res['stand_geom']['btnsOk'], (res['timer_geom'], res['stand_geom']))

    # ═══════════ 7. 다크 모드 카테고리 대비 · 320 좁은 화면 태그 대비 ═══════════
    ctx, pg, errs = goto_fixed(br, 390, 844, 9, 30, dsf=1, color='dark')
    dcc = tag_contrasts(pg, '.block-card:not(.now) .tag-chip')
    R.ok('7.01 다크 모드 카드 카테고리 칩 대비 4.5:1 이상', len(dcc) >= 8 and not [x for x in dcc if x['ratio'] < 4.5], dcc)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    dtc = tag_contrasts(pg, '.tl-block:not(.now) .tl-tag')
    R.ok('7.02 다크 모드 막대 카테고리 배지 대비 4.5:1 이상', len(dtc) >= 8 and not [x for x in dtc if x['ratio'] < 4.5], dtc)
    R.ok('7.03 다크 모드 가로 넘침 0 · 콘솔 오류 0', no_x(pg) and len(errs) == 0, errs[:3])
    ctx.close()

    p, t = R.summary()
    json.dump({'pass': p, 'total': t, 'results': R.results, 'console_errors': R.errors}, open(str(HERE / 'results-v6.json'), 'w'), ensure_ascii=False, indent=1)
    try: br.close()
    except Exception: pass
    httpd.shutdown()
    sys.exit(0 if p == t else 1)
