#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v54 차고(HD 쇼룸·12종 카드·고양이 카트 3종)·설정(차 그래픽) UI 감사 — 가로 넘침·잘림·44px 터치·대비 4.5+.
   + 스크롤 후 마지막 카드(12. 황금 F1) 선택 가능 확인 · 고양이 3종 히어로/안내 칩 · 후면 스프라이트 4종 안내 칩."""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui_audit_v54 as UA

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v54')
SHOTS = ROOT / 'shots'
PORT = int(os.environ.get('PORT', '9272'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def main():
    srv = serve()
    report = {}
    with sync_playwright() as pw:
        for bw, bh, tag in [(320,568,'p320'),(390,844,'p390'),(740,360,'land')]:
            b = pw.chromium.launch(args=UA.ARGS)
            ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
            pg = ctx.new_page(); logs = []
            pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
            pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
            pg.add_init_script(SEED)
            pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
            if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
                pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
            pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
            V = {}
            def snap(name, shot=True):
                pg.wait_for_timeout(450)
                m = pg.evaluate(UA.MEASURE_JS)
                m['contrast'] = pg.evaluate(UA.CONTRAST_JS)
                V[name] = m
                if shot: pg.screenshot(path=str(SHOTS / ('v54audit_%s_%s.png' % (tag, name))))
            def click_car(id_):
                idx = pg.evaluate("(id)=>{ const cc=document.getElementById('carChips'); return [...cc.children].findIndex(b=>b.getAttribute('aria-label').indexOf(({cat:'냥토이카',catf1:'냥F1카',catbubble:'냥버블카',truck:'트럭',suv:'SUV',sedan:'세단',coupe:'쿠페',sports:'스포츠카',race:'레이싱카',muscle:'머슬카',ship:'우주선',goldf1:'황금 F1'})[id])===0); }", id_)
                if idx >= 0:
                    pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].scrollIntoView({block:'center'})", idx); pg.wait_for_timeout(200)
                    pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(650)
                return idx

            # 설정 — 차 그래픽 행
            pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(450)
            snap('settings_ko')
            pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(350)
            snap('settings_en')
            pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
            pg.evaluate("document.getElementById('soundClose').click()"); pg.wait_for_timeout(300)

            # 차고 — 기본(냥토이카) · 고양이 3종 · HD 카드 12장
            pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
            snap('garage_cat')
            V['garage_init'] = pg.evaluate("""()=>{ const cc=document.getElementById('carChips');
                return { n:cc.children.length, cls:cc.className, labels:[...cc.querySelectorAll('.carLb')].map(e=>e.textContent.trim()),
                         imgs:[...cc.querySelectorAll('.hdThumbImg')].map(i=>({s:i.getAttribute('src'), nw:i.naturalWidth})),
                         hero:__mgr.hd().hero, heroSrc:__mgr.hd().heroSrc, note:__mgr.hd().note,
                         shBody:(()=>{const b=document.querySelector('#garageSheet .shBody'); return {sh:b.scrollHeight, ch:b.clientHeight};})() }; }""")
            V['cats'] = {}
            for cid in ['catf1','catbubble','cat']:
                click_car(cid)
                V['cats'][cid] = pg.evaluate("({hero:__mgr.hd().hero, src:__mgr.hd().heroSrc, note:__mgr.hd().note, badge:__mgr.hd().badge, name:document.getElementById('carName').textContent, color:document.getElementById('carColor').textContent})")
            snap('garage_catf1')
            click_car('sports')
            snap('garage_sports')
            V['hero'] = pg.evaluate("""()=>{ const im=document.getElementById('hdHero'); const r=im.getBoundingClientRect(); const cs=getComputedStyle(im);
                const tb=document.getElementById('hdToggleBtn').getBoundingClientRect(); const bd=document.getElementById('hdBadge');
                const cc=document.getElementById('carChips');
                return { src:im.getAttribute('src'), nw:im.naturalWidth, disp:cs.display, obj:cs.objectFit, box:[Math.round(r.width),Math.round(r.height)],
                         toggle:[Math.round(tb.width),Math.round(tb.height)], toggleTxt:document.getElementById('hdToggleTxt').textContent,
                         badge:getComputedStyle(bd).display, cards:cc.children.length, cls:cc.className,
                         cardBoxes:[...cc.children].map(c=>{const x=c.getBoundingClientRect(); return [Math.round(x.width),Math.round(x.height)];}),
                         imgs:[...cc.querySelectorAll('.hdThumbImg')].map(i=>i.naturalWidth), note:__mgr.hd().note }; }""")
            # 360 토글
            pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(700)
            snap('garage_sports_360')
            V['toggle360'] = pg.evaluate("(()=>{const h=__mgr.hd(); return {hero:h.hero, view:h.view, cv:getComputedStyle(document.getElementById('gcv2')).visibility, txt:document.getElementById('hdToggleTxt').textContent};})()")
            pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(500)
            # 후면 스프라이트 4종 안내 칩
            V['rear_notes'] = {}
            for cid in ['truck','suv','coupe','muscle']:
                click_car(cid)
                V['rear_notes'][cid] = pg.evaluate("({note:__mgr.hd().note, name:document.getElementById('carName').textContent})")
            # 마지막 카드(12. 황금 F1) — 스크롤 후 선택 가능
            idx = click_car('goldf1')
            V['last_card'] = pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].getAttribute('aria-label')", idx) if idx>=0 else None
            V['last_selected'] = pg.evaluate("__mgr.cfg().car")
            snap('garage_last')

            V['console_errors'] = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
            report[tag] = V
            b.close()
    srv.shutdown()
    (ROOT / ('garage_audit_%s.json' % os.environ.get('TAG', 'v54'))).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    for tag, V in report.items():
        print('\n=====', tag)
        for name in ['settings_ko','settings_en','garage_cat','garage_catf1','garage_sports','garage_sports_360','garage_last']:
            m = V[name]
            print(' %-18s ovX=%s over=%d clip=%d small=%d contrast=%d | %dx%d' % (name, m['overflowX'], len(m['overflowEls']), len(m['clipped']), m.get('smallTouchCount',0), len(m['contrast']), m['vw'], m['vh']))
            for o in m['overflowEls'][:4]: print('    OVER', o)
            for c in m['clipped'][:4]: print('    CLIP', c)
            for s in m['smallTouch'][:8]: print('    SMALL', s)
            for c in m['contrast'][:6]: print('    CONTRAST', c)
        print(' HERO', json.dumps(V.get('hero'), ensure_ascii=False)[:500])
        print(' CATS', json.dumps(V.get('cats'), ensure_ascii=False))
        print(' REAR', json.dumps(V.get('rear_notes'), ensure_ascii=False))
        print(' LAST', V.get('last_card'), V.get('last_selected'))
        print(' TOGGLE', V.get('toggle360'), 'ERRS', V.get('console_errors'))

if __name__ == '__main__':
    main()
