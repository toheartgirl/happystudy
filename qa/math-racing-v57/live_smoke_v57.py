#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v56 라이브 스모크 — 공개 PWA(GitHub Pages)에서 v56·HD 로더 35키·차고 오리지널 9대 쇼룸·HD 경기장(주간/사쿠라/산호 해안/은하 아레나) 주행·오리지널 3D 후면(sports) 실주행·벚꽃 흩날리는 빌딩숲 HD·콘솔 오류 0 확인."""
import os, sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v57')
DL = Path('/workspace/downloads')
BASE = 'https://toheartgirl.github.io/happystudy/math-racing/'
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');localStorage.setItem('cfg.pitTheme','pit-holo');}catch(e){}"

def wait_phase(pg, ph, timeout=25):
    t0=time.time()
    while time.time()-t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

def main():
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs=[]; bad=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:220]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
        pg.on('requestfailed', lambda r: bad.append(('FAILED', r.url[-70:], str(r.failure)[:60])))
        pg.add_init_script(SEED)
        pg.goto(BASE, wait_until='load', timeout=90000); pg.wait_for_timeout(1200)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(800)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        out['version'] = pg.evaluate("__mgr.version()")
        for _ in range(40):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=35 and all(hd['rdy'].values()): break
            pg.wait_for_timeout(250)
        out['hd'] = {'on':hd['on'], 'L':hd['L'], 'keys':len(hd['rdy']), 'allTrue': len(hd['rdy'])==35 and all(hd['rdy'].values()),
                     'bad':[k for k,v in hd['rdy'].items() if v is not True]}
        # 차고 — 오리지널 레이싱카(9번 카드) 선택
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[8].click()"); pg.wait_for_timeout(900)
        h = pg.evaluate("__mgr.hd()")
        im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src'), nw:i.naturalWidth};})()")
        cards = pg.evaluate("(()=>{const cc=document.getElementById('carChips'); return {n:cc.children.length, imgs:[...cc.querySelectorAll('.hdThumbImg')].filter(i=>i.naturalWidth>0).length};})()")
        out['garage'] = {'hero':h['hero'], 'src':im['src'], 'nw':im['nw'], 'note':h['note'], 'badge':h['badge'], 'cards':cards['n'], 'thumbsOk':cards['imgs']}
        pg.screenshot(path=str(DL/'mr-v57-live-garage-390.png'))
        out['garage']['raceNote'] = h['note']
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        # 주행 — 오리지널 레이싱카(시안 리버리)로 HD 후면 스프라이트(race) 실주행
        pg.evaluate("__mgr.setSkin('race','cyan')"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        out['run'] = wait_phase(pg,'run',30)
        sc = pg.evaluate("__mgr.scenes()")
        out['tail'] = [s['name'] for s in sc[-9:]]
        chp = [s for s in sc if s['name']=='챔피언 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", chp['a']+24); pg.wait_for_timeout(900)
        ld = pg.evaluate("window.__lastDraw")
        out['champion'] = {'scene':(ld or {}).get('scene'), 'hd':(ld or {}).get('hd'), 'spr':pg.evaluate("__mgr.hd().spr")}
        pg.screenshot(path=str(DL/'mr-v57-live-play-daylight-390.png'))
        # 사쿠라 스프링 그랑프리
        sn = [s for s in sc if s['name']=='사쿠라 스프링 그랑프리'][-1]
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", sn['a']+24); pg.wait_for_timeout(800)
        ld2 = pg.evaluate("window.__lastDraw")
        out['sakura'] = {'scene':(ld2 or {}).get('scene'), 'hd':(ld2 or {}).get('hd'), 'spr':pg.evaluate("__mgr.hd().spr")}
        pg.screenshot(path=str(DL/'mr-v57-live-play-sakura-390.png'))
        # 산호 해안 그랑프리 · 은하 아레나 (assets4 신규)
        for nm, key, fn in [('산호 해안 그랑프리','coral','mr-v57-live-play-coral-390.png'), ('은하 아레나','galaxy','mr-v57-live-play-galaxy-390.png')]:
            sn2 = [s for s in sc if s['name']==nm][-1]
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", sn2['a']+24); pg.wait_for_timeout(800)
            ld3 = pg.evaluate("window.__lastDraw")
            out[key] = {'scene':(ld3 or {}).get('scene'), 'hd':(ld3 or {}).get('hd'), 'ground':pg.evaluate("__mgr.hd().crisp")}
            pg.screenshot(path=str(DL/fn))
        # v56 스티어링 제보 재현 — '벚꽃 흩날리는 빌딩숲' → sakura-spring-gp HD 경기장 + 오리지널 3D 후면차 (라이브)
        sklist = [s for s in sc if s['name']=='벚꽃 흩날리는 빌딩숲']
        if sklist:
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", sklist[0]['a']+120); pg.wait_for_timeout(900)
            ld4 = pg.evaluate("window.__lastDraw")
            out['sakuraCity'] = {'scene':(ld4 or {}).get('scene'), 'hd':(ld4 or {}).get('hd'), 'spr':pg.evaluate("__mgr.hd().spr"), 'ground':pg.evaluate("__mgr.hd().crisp")}
            pg.screenshot(path=str(DL/'mr-v57-sakura-city-fix-390.png'))
        else:
            out['sakuraCity'] = None
        # v56 🎬 영상 극장(라이브) — 시트 열기 · 포스터 12장 · MP4 실제 스트리밍 재생
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(500)
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(1000)
        th = pg.evaluate("__mgr.theatre()")
        for _ in range(40):
            th = pg.evaluate("__mgr.theatre()")
            if all(c['imgOk'] for c in th['cards'] if c['id']!='random'): break
            pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('thTabTrack').click()"); pg.wait_for_timeout(800)
        for _ in range(40):
            th2 = pg.evaluate("__mgr.theatre()")
            if all(c['imgOk'] for c in th2['cards']): break
            pg.wait_for_timeout(200)
        pg.evaluate("document.querySelector('#thList .vCard .vOpen').click()")
        pl = {}
        for _ in range(80):
            pl = pg.evaluate("__mgr.player()")
            if pl['open'] and pl['readyState']>=2 and pl['cur']>0.05: break
            pg.wait_for_timeout(200)
        out['theatre'] = {'open': th['open'], 'pitCards': th['count'], 'pitPostersOk': sum(1 for c in th['cards'] if c['id']!='random' and c['imgOk']), 'trackCards': th2['count'], 'trackPostersOk': sum(1 for c in th2['cards'] if c['imgOk'])}
        out['player'] = {k: pl[k] for k in ('id','readyState','cur','dur','paused','muted','src','title','err')}
        pg.screenshot(path=str(DL/'mr-v57-live-player-390.png'))
        pg.evaluate("document.getElementById('vpClose').click()"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('theatreClose').click()"); pg.wait_for_timeout(300)
        # v56 피트 스톱 인트로(라이브 MP4) — pit-holo 5s
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.pitIntro='1'; c.pitTheme='pit-holo'; c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; }")
        pg.evaluate("__mgr.start()"); pg.wait_for_timeout(300)
        piL = {}
        for _ in range(40):
            piL = pg.evaluate("__mgr.pitIntro()")
            if piL['readyState']>=2 and piL['cur']>0.02: break
            pg.wait_for_timeout(150)
        out['pitIntro'] = piL
        pg.screenshot(path=str(DL/'mr-v57-live-pitintro-390.png'))
        pg.evaluate("__mgr.skipPit()"); pg.wait_for_timeout(500)
        out['pitIntroAfterSkip'] = {'phase': pg.evaluate("__mgr.state()")['phase'], 'on': pg.evaluate("__mgr.pitIntro()")['on']}
        # ── v57 라이브: 홈 버튼 2종 · 피트 스톱(라이브 영상 배경) · 연습 게임(사쿠라) ──
        pg.evaluate("__mgr.skipPit()"); pg.wait_for_timeout(300)
        pg.evaluate("__mgr.freeze(false)")
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(600)
        hb = pg.evaluate("""()=>{const g=id=>{const e=document.getElementById(id); if(!e) return null; const r=e.getBoundingClientRect(); return {w:Math.round(r.width),h:Math.round(r.height),txt:e.innerText.replace(/\\s+/g,' ').trim()};}; return {pit:g('pitBtn'), prac:g('pracBtn'), theatre:g('theatreBtn')};}""")
        out['homeBtns'] = hb
        pg.evaluate("document.getElementById('pitBtn').click()"); pg.wait_for_timeout(1500)
        pv = pg.evaluate("__mgr.pit()")
        out['pitStop'] = {'on':pv['on'], 'stages':len(pv['stages']), 'themes':len(pv['themes']), 'posterOk':pv['posterOk'], 'vidSrc':pv['vidSrc'], 'vidPaused':pv['vidPaused'], 'expr':pv['expr'], 'title':pv['title']}
        pg.screenshot(path=str(DL/'mr-v57-live-pit-390.png'))
        pg.evaluate("document.getElementById('pitClose').click()"); pg.wait_for_timeout(450)
        pg.evaluate("document.getElementById('pracBtn').click()"); pg.wait_for_timeout(900)
        for _ in range(40):
            psh = pg.evaluate("__mgr.pracSheet()")
            if all(c['imgOk'] for c in psh['cards']): break
            pg.wait_for_timeout(200)
        out['pracSheet'] = {'open':psh['open'], 'count':psh['count'], 'postersOk':sum(1 for c in psh['cards'] if c['imgOk']), 'names':[c['name'] for c in psh['cards']]}
        pg.screenshot(path=str(DL/'mr-v57-live-prac-sheet-390.png'))
        pg.evaluate("__mgr.pracStart('track-sakura')")
        out['pracRun'] = wait_phase(pg,'run',30)
        pg.wait_for_timeout(700)
        pr = pg.evaluate("__mgr.prac()")
        out['prac'] = {'on':pr['on'], 'hdView':pr['hdView'], 'timeLab':pr['timeLab'], 'scene':pr['scene'], 'endShown':pr['endShown']}
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(560)
        out['pracToast'] = pg.evaluate("__mgr.pracToast()")
        pg.screenshot(path=str(DL/'mr-v57-live-prac-run-390.png'))
        pg.evaluate("__mgr.pracEnd()"); pg.wait_for_timeout(500)
        # 타이틀 라이브 영상(라이브): 새로 열어 입장 전 상태 확인
        pg.goto(BASE, wait_until='load', timeout=90000); pg.wait_for_timeout(2800)
        out['titleVideo'] = pg.evaluate("__mgr.tsVideo()")
        out['titleScreen'] = pg.evaluate("document.body.getAttribute('data-screen')")
        pg.screenshot(path=str(DL/'mr-v57-live-title-390.png'))
        out['errors'] = [l for l in logs if 'PAGEERROR' in l or l.startswith('error')][:5]
        out['bad'] = bad[:5]
        b.close()
    (ROOT/'live_smoke_v57.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    tv = out.get('titleVideo') or {}
    ok_v57 = (out['homeBtns']['pit'] and out['homeBtns']['prac'] and out['homeBtns']['pit']['h']>=44 and out['homeBtns']['prac']['h']>=44
          and out['homeBtns']['theatre'] is not None
          and out['pitStop']['on'] and out['pitStop']['stages']==4 and out['pitStop']['themes']==5 and out['pitStop']['posterOk'] and ('/pit-' in out['pitStop']['vidSrc'] and out['pitStop']['vidSrc'].endswith('.mp4')) and out['pitStop']['vidPaused'] is False
          and out['pracSheet']['open'] and out['pracSheet']['count']==7 and out['pracSheet']['postersOk']==7
          and out['pracRun'] and out['prac']['on'] and out['prac']['hdView']=='sakura-spring-gp' and out['prac']['timeLab']=='시간 ∞' and out['prac']['endShown']
          and out['pracToast']['on'] and out['pracToast']['l1']!='' and out['pracToast']['l2in']
          and out['titleScreen']=='title' and tv.get('src')=='hd/videos/title-live.mp4' and tv.get('on') is True and tv.get('ok') is True and tv.get('ct',0)>0.1 and tv.get('paused') is False)
    ok = (out['version']=='v57' and ok_v57 and out['hd']['allTrue'] and out['garage']['hero'] and out['garage']['nw']>0 and out['garage']['cards']==12 and out['garage']['thumbsOk']==12 and out['run'] and out['champion']['hd'] and out['sakura']['hd']
          and 'race' in (out['sakura'].get('spr') or []) and out['garage'].get('raceNote')=='✨ HD 후면 리버리 적용' and out['garage']['src']=='hd/cars/car-07-race-m.webp'
          and (out['coral']['hd'] or {}).get('a')=='coral-coast-gp' and out['coral']['ground'] and (out['galaxy']['hd'] or {}).get('a')=='galaxy-arena-gp' and out['galaxy']['ground']
          and out['theatre']['pitCards']==6 and out['theatre']['pitPostersOk']==5 and out['theatre']['trackCards']==7 and out['theatre']['trackPostersOk']==7
          and out['player']['id']=='track-daylight' and out['player']['readyState']>=2 and out['player']['err']==0
          and out['pitIntro']['on'] and out['pitIntro']['id']=='pit-holo' and out['pitIntro']['readyState']>=2 and out['pitIntro']['src'].startswith('https://toheartgirl.github.io/')
          and out['pitIntroAfterSkip']['on'] is False and out['pitIntroAfterSkip']['phase'] in ('count','run')
          and (out.get('sakuraCity') is None or ((out['sakuraCity']['hd'] or {}).get('a')=='sakura-spring-gp' and out['sakuraCity']['ground'] and len(out['sakuraCity']['spr'] or [])>=1 and out['sakuraCity']['scene']=='벚꽃 흩날리는 빌딩숲'))
          and out['errors']==[] and out['bad']==[])
    print('LIVE_SMOKE_V57_OK' if ok else 'LIVE_SMOKE_V57_FAIL')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
