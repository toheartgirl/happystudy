#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v53 — 통합 기능 검증.
  · HD 로더 35키(bg 11 · car 12 · rear 12) · HD 경기장 12장면 매핑 · 스퍼트 11연전+결승 · 크로스페이드(2D→HD·HD→HD) · 비경기장 폴백
  · v53 이중 도로 제거: 모든 HD 경기장 hY/cut 실측 일치(cut ≤ 사진 도로 시작선) + 지평선 아래 갓길 그라디언트(box) 사용
  · HD 후면 스프라이트 12종(전 차량): 고양이 3종(cat·catf1·catbubble) · sedan · ship(wf 1.5 접지폭 스케일)
  · ?hd=0 · 설정 '고전 3D' 폴백 · 이미지 차단 폴백 · 콘솔 오류 0 · 404 0
  · 해금 기준(id별) 불변 · selfTest 2,800/2,800 · '먼지/munji' 0
"""
import os, sys, time, json, functools, http.server, socketserver, threading, re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v54')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9382'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');}catch(e){}"
SEED13 = "try{localStorage.setItem('stat.racesFinished','13');localStorage.setItem('stat.totalSolved','654');localStorage.setItem('stat.bestCombo','59');localStorage.setItem('stat.perfectRuns','2');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.car','cat');localStorage.setItem('cfg.color','pink');localStorage.setItem('cfg.pitIntro','0');}catch(e){}"

BG_IDS = ['daylight-gp','sunset-gp','rain-night-gp','desert-stadium','neon-city-gp','alpine-snow-gp','sakura-spring-gp',
          'coral-coast-gp','jungle-ruin-gp','volcano-night-gp','galaxy-arena-gp']
CAR_IDS = ['cat','catf1','catbubble','truck','suv','sedan','coupe','sports','race','muscle','ship','goldf1']
REAR_IDS = ['sports','race','goldf1','truck','suv','coupe','muscle','cat','catf1','catbubble','sedan','ship']
HD_KEYS = ['bg:'+k for k in BG_IDS] + ['car:'+k for k in CAR_IDS] + ['rear:'+k for k in REAR_IDS]
SPRINT = ['알프스 스노우 서킷','사쿠라 스프링 그랑프리','산호 해안 그랑프리','정글 유적 서킷','사막 스타디움','노을 스타디움',
          '네온 시티 그랑프리','화산 야간 그랑프리','밤 스타디움','은하 아레나','불꽃 스타디움','챔피언 스타디움']
SPRINT_BG = [('알프스 스노우 서킷','alpine-snow-gp'),('사쿠라 스프링 그랑프리','sakura-spring-gp'),('산호 해안 그랑프리','coral-coast-gp'),
             ('정글 유적 서킷','jungle-ruin-gp'),('사막 스타디움','desert-stadium'),('노을 스타디움','sunset-gp'),
             ('네온 시티 그랑프리','neon-city-gp'),('화산 야간 그랑프리','volcano-night-gp'),('밤 스타디움','rain-night-gp'),
             ('은하 아레나','galaxy-arena-gp'),('불꽃 스타디움','rain-night-gp'),('챔피언 스타디움','daylight-gp')]
UNLOCK = {'cat':0,'catf1':0,'catbubble':0,'truck':0,'suv':8,'sedan':17,'coupe':26,'sports':35,'race':44,'muscle':53,'ship':62,'goldf1':71}
# v53: 지평선(hY)·사진 자르는 선(cut) 실측값 + 사진 도로/연석이 시작되는 행(눈 검수 실측)
GEO = {
 'daylight-gp':   {'hY':0.574,'cut':0.570,'roadStart':0.577},
 'sunset-gp':     {'hY':0.652,'cut':0.648,'roadStart':0.652},
 'rain-night-gp': {'hY':0.610,'cut':0.606,'roadStart':0.612},
 'desert-stadium':{'hY':0.565,'cut':0.561,'roadStart':0.566},
 'neon-city-gp':  {'hY':0.605,'cut':0.600,'roadStart':0.606},
 'alpine-snow-gp':{'hY':0.518,'cut':0.514,'roadStart':0.521},
 'sakura-spring-gp':{'hY':0.595,'cut':0.585,'roadStart':0.590},
 'coral-coast-gp':{'hY':0.482,'cut':0.478,'roadStart':0.483},
 'jungle-ruin-gp':{'hY':0.568,'cut':0.564,'roadStart':0.569},
 'volcano-night-gp':{'hY':0.604,'cut':0.600,'roadStart':0.605},
 'galaxy-arena-gp':{'hY':0.665,'cut':0.660,'roadStart':0.665},
}

RES = []
def chk(name, cond, extra=''):
    RES.append({'name':name, 'ok':bool(cond), 'extra':str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | '+str(extra)[:240] if str(extra) else ''), flush=True)

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3); return s

def wait_phase(pg, ph, timeout=25):
    t0=time.time()
    while time.time()-t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

def open_page(pw, bw=390, bh=844, query='', block=None, seed=SEED, dpr=2, mobile=True):
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=dpr, is_mobile=mobile, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); logs=[]; bad=[]
    pg.on('console', lambda m: logs.append(m.type+': '+m.text[:220]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
    if not block:
        pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
    if seed: pg.add_init_script(seed)
    if block: pg.route(block, lambda route: route.abort())
    pg.goto(BASE+query, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
    return b, pg, logs, bad

def errs_of(logs):
    return [l for l in logs if 'PAGEERROR' in l or l.startswith('error')]

def main():
    srv = serve()
    with sync_playwright() as pw:
        # ---------- 1) 390: 로더·버전
        b, pg, logs, bad = open_page(pw)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        ver = pg.evaluate("__mgr.version()")
        chk('버전 v54', ver=='v54', ver)
        chk('프리셋 108종(HD 경기장 4종 추가)', pg.evaluate("__mgr.presetCount()")==108, pg.evaluate("__mgr.presetCount()"))
        for _w in range(40):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=len(HD_KEYS) and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        chk('HD 로더 35키(bg11·car12·rear12) 모두 로드', all(hd['rdy'].get(k) is True for k in HD_KEYS) and len(hd['rdy'])==35, {k:hd['rdy'].get(k) for k in HD_KEYS if hd['rdy'].get(k) is not True})
        chk('390 모바일은 M 티어(L=false)', hd['L'] is False, hd['L'])

        # ---------- 2) 차고: HD 쇼룸 · 12종 카드 · 고양이 카트 3종 · 토글 · 안내 칩
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        for _w in range(25):
            if pg.evaluate("[...document.querySelectorAll('#carChips .hdThumbImg')].every(i=>i.complete&&i.naturalWidth>0)"): break
            pg.wait_for_timeout(150)
        cards = pg.evaluate("""()=>{ const cc=document.getElementById('carChips'); return {cls:cc.className, n:cc.children.length,
            imgs:[...cc.querySelectorAll('.hdThumbImg')].map(i=>({src:i.getAttribute('src'), nw:i.naturalWidth})),
            labels:[...cc.querySelectorAll('.carLb')].map(e=>e.textContent.trim())}; }""")
        chk('차고 카드 HD 그리드 12장 · HD 썸네일 12장 로드', cards['cls'].find('hdCards')>=0 and cards['n']==12 and len(cards['imgs'])==12 and all(i['nw']>0 for i in cards['imgs']), cards['cls'])
        chk('고양이 카트 3종 카드(냥토이카·냥F1카·냥버블카) 이름/썸네일', cards['labels'][:3]==['1. 냥토이카','2. 냥F1카','3. 냥버블카'] and cards['imgs'][0]['src']=='hd/cars/cat-toy-m.webp' and cards['imgs'][1]['src']=='hd/cars/cat-f1-m.webp' and cards['imgs'][2]['src']=='hd/cars/cat-bubble-m.webp', (cards['labels'][:3], [i['src'] for i in cards['imgs'][:3]]))
        cats = {}
        for idx, cid, src in [(0,'cat','cat-toy-m.webp'),(1,'catf1','cat-f1-m.webp'),(2,'catbubble','cat-bubble-m.webp')]:
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(500)
            h = pg.evaluate("__mgr.hd()")
            im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
            cats[cid] = {'hero':h['hero'], 'src':im['src'], 'nw':im['nw'], 'disp':im['disp'], 'note':h['note'], 'name':pg.evaluate("document.getElementById('carName').textContent"), 'cfg':pg.evaluate("__mgr.cfg().car")}
        chk('고양이 카트 3종 HD 쇼룸 히어로 + 선택(cat/catf1/catbubble)',
            all(cats[c]['hero'] and cats[c]['src'].endswith(s) and cats[c]['nw']>0 and cats[c]['disp']=='block' and cats[c]['cfg']==c for c,s in [('cat','cat-toy-m.webp'),('catf1','cat-f1-m.webp'),('catbubble','cat-bubble-m.webp')]), cats)
        chk('고양이 카트 v53 안내 칩: 냥토이카·냥F1카(핑크) 리버리 적용 / 냥버블카(시안 선택) 핑크 리버리 틴트',
            cats['cat']['note']=='✨ HD 3D 후면 리버리 적용' and cats['catf1']['note']=='✨ HD 3D 후면 리버리 적용'
            and '리버리(핑크)' in cats['catbubble']['note'] and '틴트' in cats['catbubble']['note'], {k:v['note'] for k,v in cats.items()})
        hero_ok = []
        for idx in range(12):
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(380)
            h = pg.evaluate("__mgr.hd()")
            im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
            hero_ok.append(h['hero'] and im['nw']>0 and im['disp']=='block' and h['badge'])
        chk('12종 HD 차량 모두 차고 쇼룸 히어로 표시', all(hero_ok), hero_ok)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[7].click()"); pg.wait_for_timeout(450)
        note = pg.evaluate("__mgr.hd().note")
        chk('스포츠카 오렌지 → HD 리버리 안내 칩(틴트 문구)', '리버리(레드)' in note and '틴트' in note, note)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[8].click()"); pg.wait_for_timeout(450)
        note2 = pg.evaluate("__mgr.hd().note")
        chk('레이싱카 시안 → HD 리버리 적용 문구', '적용' in note2 and '틴트' not in note2, note2)
        notes = {}
        for idx, cid in [(3,'truck'),(4,'suv'),(6,'coupe'),(9,'muscle'),(5,'sedan'),(10,'ship')]:
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(450)
            notes[cid] = pg.evaluate("__mgr.hd().note")
        chk('후면 12종 안내 칩: truck·suv·sedan 적용 / coupe(미드나잇)·muscle(오렌지)·ship(펄 화이트) 틴트 문구',
            notes['truck']=='✨ HD 3D 후면 리버리 적용' and notes['suv']=='✨ HD 3D 후면 리버리 적용' and notes['sedan']=='✨ HD 3D 후면 리버리 적용'
            and '리버리(미드나잇)' in notes['coupe'] and '틴트' in notes['coupe']
            and '리버리(오렌지)' in notes['muscle'] and '틴트' in notes['muscle']
            and '리버리(펄 화이트)' in notes['ship'] and '틴트' in notes['ship'], notes)
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(600)
        t1 = pg.evaluate("(()=>{const h=__mgr.hd(); return {hero:h.hero, cv:getComputedStyle(document.getElementById('gcv2')).visibility, txt:document.getElementById('hdToggleTxt').textContent};})()")
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(500)
        t2 = pg.evaluate("__mgr.hd().hero")
        chk('360° ↔ HD 쇼룸 토글', t1['hero'] is False and t1['cv']=='visible' and t1['txt']=='HD' and t2 is True, t1)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)

        # ---------- 3) 주행: HD 경기장 12장면 · 스퍼트 11연전 · 후면 스프라이트 · 비경기장 폴백
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        chk('레이스 시작', wait_phase(pg,'run',25))
        sc = pg.evaluate("__mgr.scenes()")
        tail = [s['name'] for s in sc[-13:]]
        chk('HD 스퍼트 11연전+결승(알프스→사쿠라→산호 해안→정글 유적→사막→노을→네온 시티→화산 야간→밤→은하 아레나→불꽃→챔피언)', tail[-12:]==SPRINT, tail)
        def to_seg(seg):
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg)
            pg.wait_for_timeout(600)
        geo_seen = {}
        for nm, bgid in SPRINT_BG:
            hit = [s for s in sc if s['name']==nm]
            if hit: to_seg(hit[-1]['a']+24)
            ld = pg.evaluate("window.__lastDraw")
            hdd = (ld or {}).get('hd') or {}
            hj = pg.evaluate("__mgr.hd()")
            geo_seen[bgid] = {'hY':hj.get('hY'), 'cut':hj.get('cut'), 'ground':hj.get('ground'), 'band':hj.get('band')}
            chk('HD 파노라마 %s → %s (지평선 아래 갓길 그라디언트)' % (nm, bgid),
                bool(hit) and (ld or {}).get('scene')==nm and (hdd.get('a')==bgid or hdd.get('b')==bgid) and hj.get('drawn') is True
                and hj.get('ground') is True and abs((hj.get('hY') or 0)-GEO[bgid]['hY'])<1e-6 and abs((hj.get('cut') or 0)-GEO[bgid]['cut'])<1e-6,
                {'hd':hdd, 'hY':hj.get('hY'), 'cut':hj.get('cut'), 'ground':hj.get('ground')})
        chk('v53 지평선·cut 실측 일치: 모든 HD 경기장 cut ≤ 사진 도로 시작선(이중 도로 0 전제)',
            all(g['ground'] is True and GEO[k]['cut'] <= GEO[k]['roadStart'] and GEO[k]['cut'] >= GEO[k]['roadStart']-0.02 for k,g in geo_seen.items()), geo_seen)
        hd390 = pg.evaluate("__mgr.hd()")
        chk('세로 390: 밴드 모드 + 갓길 그라디언트(box)', hd390.get('band') is True and hd390.get('ground') is True, {'band':hd390.get('band'), 'ground':hd390.get('ground')})
        champ = [s for s in sc if s['name']=='챔피언 스타디움'][-1]
        to_seg(champ['a']+24)
        spr = pg.evaluate("__mgr.hd().spr")
        chk('후면 스프라이트: sports(레드) HD 적용', 'sports' in spr, spr)
        other = [s for s in sc if s['fam'] not in ('stadium',)][3]
        to_seg(other['a']+20)
        ld2 = pg.evaluate("window.__lastDraw")
        chk('비경기장 장면은 HD 미적용(기존 렌더)', (ld2 or {}).get('hd') is None and pg.evaluate("__mgr.hd().drawn") is False, (ld2 or {}).get('scene'))
        to_seg(champ['a']-8)
        ld3 = pg.evaluate("window.__lastDraw")
        hd3 = (ld3 or {}).get('hd') or {}
        chk('스타디움 장면 전환 크로스페이드(불꽃→챔피언, 0<k<1)', 0 < (hd3.get('k') or 0) < 1 and hd3.get('a')=='rain-night-gp' and hd3.get('b')=='daylight-gp', hd3)
        alp = [s for s in sc if s['name']=='알프스 스노우 서킷'][-1]
        to_seg(alp['b']-8)
        ld4 = pg.evaluate("window.__lastDraw")
        hd4 = (ld4 or {}).get('hd') or {}
        chk('새 경기장 장면 전환 크로스페이드(알프스→사쿠라)', 0 < (hd4.get('k') or 0) < 1 and hd4.get('a')=='alpine-snow-gp' and hd4.get('b')=='sakura-spring-gp', hd4)
        sak = [s for s in sc if s['name']=='사쿠라 스프링 그랑프리'][-1]
        to_seg(sak['b']-8)
        ld5 = pg.evaluate("window.__lastDraw")
        hd5 = (ld5 or {}).get('hd') or {}
        chk('새 경기장 크로스페이드(사쿠라→산호 해안, assets4)', 0 < (hd5.get('k') or 0) < 1 and hd5.get('a')=='sakura-spring-gp' and hd5.get('b')=='coral-coast-gp', hd5)
        to_seg(alp['a']-8)
        ld6 = pg.evaluate("window.__lastDraw")
        hd6 = (ld6 or {}).get('hd') or {}
        chk('2D 장면→HD 경기장 페이드 인(한쪽만 HD: b=alpine, 0<k<1, ground 사용)', 0 < (hd6.get('k') or 0) < 1 and hd6.get('a') is None and hd6.get('b')=='alpine-snow-gp' and pg.evaluate("__mgr.hd().ground") is True, hd6)
        # 게이트/해설 겹침
        pg.evaluate("__mgr.freeze(false)"); pg.evaluate("try{__mgr.home();}catch(e){}"); pg.wait_for_timeout(400)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25); pg.wait_for_timeout(500)
        got_wrong = pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(400)
        gt = pg.evaluate("""()=>{ const g=document.getElementById('gateTip'), q=document.getElementById('qBanner'), a=document.getElementById('ansPanel');
            const R=e=>{const r=e.getBoundingClientRect(); return {t:Math.round(r.top), b:Math.round(r.bottom), l:Math.round(r.left), r:Math.round(r.right)};};
            const gr=R(g), qr=R(q), ar=R(a);
            const ov=(x,y)=>!(x.b<=y.t || x.t>=y.b || x.r<=y.l || x.l>=y.r);
            return {shown:getComputedStyle(g).display!=='none', ovQ:ov(gr,qr), ovA:ov(gr,ar), gr, qr, ar, docW:document.documentElement.scrollWidth, iw:innerWidth}; }""")
        chk('주행 중 게이트/해설 겹침 0', got_wrong and gt['shown'] and (not gt['ovQ']) and (not gt['ovA']) and gt['docW']<=gt['iw'], gt)
        chk('390 메인 흐름 콘솔 오류 0 · 404 0', (not errs_of(logs)) and (not bad), errs_of(logs)[:2] + bad[:2])
        b.close()

        # ---------- 4) 후면 스프라이트 12종 (전 차량)
        cases = [('race','cyan','race'),('goldf1','amber','goldf1'),('sports','orange','sports'),
                 ('truck','midnight','truck'),('suv','mint','suv'),('coupe','red','coupe'),('muscle','lime','muscle'),
                 ('cat','pink','cat'),('catf1','pink','catf1'),('catbubble','cyan','catbubble'),('sedan','pearl','sedan'),('ship','violet','ship')]
        bakes = {}
        for car,color,stmt in cases:
            b, pg, logs, bad = open_page(pw)
            pg.evaluate("(a)=>__mgr.setSkin(a[0],a[1])", [car,color]); pg.wait_for_timeout(200)
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
            wait_phase(pg,'run',25)
            scs = pg.evaluate("__mgr.scenes()"); chp = [s for s in scs if s['name']=='챔피언 스타디움'][-1]
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", chp['a']+24); pg.wait_for_timeout(800)
            spr = pg.evaluate("__mgr.hd().spr")
            c3 = pg.evaluate("__mgr.car3d()")
            bakes[car] = (c3.get('bake') or {})
            pg.screenshot(path=str(SHOTS/('v53_verify_rear_%s.png' % car)))
            ok = (stmt in spr)
            chk('후면 스프라이트 %s/%s → %s HD 적용' % (car, color, stmt), ok and not errs_of(logs), {'spr':spr})
            b.close()
        ship_ratio = (bakes.get('ship',{}).get('tw') or 0) / max(1.0, (bakes.get('cat',{}).get('tw') or 0))
        chk('ship(배) 가로 긴 스프라이트 접지폭 기준 확대(wf 1.5): 목표폭이 일반 차의 1.6~2.2배', 1.6 <= ship_ratio <= 2.2, {'ratio':round(ship_ratio,3),'ship':bakes.get('ship'),'cat':bakes.get('cat')})

        # ---------- 5) ?hd=0 폴백
        b, pg, logs, bad = open_page(pw, query='?hd=0')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        hd0 = pg.evaluate("__mgr.hd()")
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(600)
        cls0 = pg.evaluate("document.getElementById('carChips').className")
        n0 = pg.evaluate("document.getElementById('carChips').children.length")
        note0 = pg.evaluate("__mgr.hd().note")
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(250)
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        sc0 = pg.evaluate("__mgr.scenes()")
        chp0 = [s for s in sc0 if s['name']=='챔피언 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeRun(s); __mgr.freeze(true); }", chp0['a']+24); pg.wait_for_timeout(800)
        ld0 = pg.evaluate("window.__lastDraw")
        hdnames = [nm for nm,_ in SPRINT_BG if nm!='챔피언 스타디움']
        chk('?hd=0 → HD 완전 비활성(+v50.1 카드/장면 배치, HD 경기장 미등장)',
            hd0['on'] is False and len(hd0['rdy'])==0 and cls0=='chips' and n0==12 and note0=='' and (ld0 or {}).get('hd') is None
            and not any(nm in [s['name'] for s in sc0] for nm in hdnames), {'cls':cls0,'n':n0,'tail':[s['name'] for s in sc0[-3:]]})
        chk('?hd=0 콘솔 오류 0 · 404 0', (not errs_of(logs)) and (not bad), errs_of(logs)[:2]+bad[:2])
        b.close()

        # ---------- 6) 이미지 차단 폴백 (모든 /hd/ 요청 abort)
        b, pg, logs, bad = open_page(pw, block='**/hd/**')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        scb = pg.evaluate("__mgr.scenes()"); chpb = [s for s in scb if s['name']=='챔피언 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeRun(s); __mgr.freeze(true); }", chpb['a']+24); pg.wait_for_timeout(800)
        ldb = pg.evaluate("window.__lastDraw")
        hdb = pg.evaluate("__mgr.hd()")
        perr = [l for l in logs if 'PAGEERROR' in l]
        chk('HD 이미지 전부 차단 → 2D 스타디움으로 폴백(오류 없음)', hdb['on'] is True and all(v is False for v in hdb['rdy'].values()) and (ldb or {}).get('hd') is None and not perr and (ldb or {}).get('scene')=='챔피언 스타디움', {'rdy':sum(1 for v in hdb['rdy'].values() if v is True),'perr':perr[:2],'ld':(ldb or {}).get('scene'),'hd':(ldb or {}).get('hd')})
        pg.screenshot(path=str(SHOTS/'v53_blocked_fallback_stadium.png'))
        b.close()

        # ---------- 7) 설정 '고전 3D' 토글 → 저장 → 새로고침 유지 → 되돌리기
        b, pg, logs, bad = open_page(pw)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(400)
        gtxt = pg.evaluate("[...document.querySelectorAll('#gfxSeg button')].map(b=>b.textContent+':'+b.getAttribute('aria-pressed'))")
        pg.evaluate("document.querySelector('#gfxSeg button[data-h=\\\"off\\\"]').click()"); pg.wait_for_timeout(400)
        offstate = pg.evaluate("({on:__mgr.hd().on, cfg:__mgr.cfg().hd, ls:localStorage.getItem('cfg.hd'), txt:[...document.querySelectorAll('#gfxSeg button')].map(b=>b.getAttribute('aria-pressed'))})")
        pg.evaluate("document.getElementById('soundClose').click()"); pg.wait_for_timeout(200)
        pg.reload(wait_until='load'); pg.wait_for_timeout(900)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        afterreload = pg.evaluate("({on:__mgr.hd().on, cls:document.getElementById('carChips').className, ver:__mgr.version()})")
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('#gfxSeg button[data-h=\\\"on\\\"]').click()"); pg.wait_for_timeout(500)
        backon = pg.evaluate("({on:__mgr.hd().on, ls:localStorage.getItem('cfg.hd')})")
        chk('설정 차 그래픽 HD↔고전 3D · 저장 · 재시작 유지', 'HD 3D:true' in gtxt and offstate['on'] is False and offstate['cfg']=='0' and offstate['ls']=='0' and afterreload['on'] is False and afterreload['cls']=='chips' and backon['on'] is True and backon['ls']=='1', {'gtxt':gtxt,'off':offstate,'reload':afterreload,'back':backon})
        chk('설정 콘솔 오류 0', not errs_of(logs), errs_of(logs)[:2])
        b.close()

        # ---------- 8) 320×568(밴드) + 740×360(커버-핏)
        b, pg, logs, bad = open_page(pw, 320, 568)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(120)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        sc3 = pg.evaluate("__mgr.scenes()");
        for nm, bgid in [('챔피언 스타디움','daylight-gp'), ('은하 아레나','galaxy-arena-gp')]:
            hit3 = [s for s in sc3 if s['name']==nm][-1]
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", hit3['a']+24); pg.wait_for_timeout(700)
            hd320 = pg.evaluate("__mgr.hd()"); ld320 = pg.evaluate("window.__lastDraw")
            chk('320×568: 밴드 모드 + 갓길 그라디언트 + HD 파노라마(%s)' % nm, hd320.get('band') is True and hd320.get('ground') is True and ((ld320 or {}).get('hd') or {}).get('a')==bgid, {'band':hd320.get('band'),'ground':hd320.get('ground'),'hd':(ld320 or {}).get('hd')})
        b.close()
        b, pg, logs, bad = open_page(pw, 740, 360)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(120)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        scl = pg.evaluate("__mgr.scenes()")
        for nm, bgid in [('챔피언 스타디움','daylight-gp'), ('산호 해안 그랑프리','coral-coast-gp')]:
            hitl = [s for s in scl if s['name']==nm][-1]
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", hitl['a']+24); pg.wait_for_timeout(700)
            hdl = pg.evaluate("__mgr.hd()"); ldl = pg.evaluate("window.__lastDraw")
            chk('740×360 가로: 커버-핏 모드 + 갓길 그라디언트 + HD 파노라마(%s)' % nm, hdl.get('band') is False and hdl.get('ground') is True and ((ldl or {}).get('hd') or {}).get('a')==bgid, {'band':hdl.get('band'),'ground':hdl.get('ground'),'hd':(ldl or {}).get('hd')})
        b.close()

        # ---------- 9) 큰 화면(1280×720 DPR1) → L 티어 + HD (새 자산 L 포함)
        b, pg, logs, bad = open_page(pw, 1280, 720, dpr=1, mobile=False)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        for _w in range(40):
            hdl2 = pg.evaluate("__mgr.hd()")
            if len(hdl2['rdy'])>=35 and all(hdl2['rdy'].values()): break
            pg.wait_for_timeout(200)
        res = pg.evaluate("performance.getEntriesByType('resource').map(r=>r.name).filter(n=>n.indexOf('/hd/')>=0)")
        needL = ['daylight-gp.webp','desert-stadium.webp','alpine-snow-gp.webp','sakura-spring-gp.webp','coral-coast-gp.webp','galaxy-arena-gp.webp',
                 'cat-toy.webp','cat-f1.webp','cat-bubble.webp','car-06-sports.webp','rear-cat-a.webp','rear-sedan.webp','rear-ship.webp']
        hasL = all(any(n.endswith(x) for n in res) for x in needL)
        chk('1280×720 → L 티어(1344px) 로드 + 새 배경/고양이 3종/새 후면 L 파일', hdl2['L'] is True and all(hdl2['rdy'].get(k) for k in HD_KEYS) and hasL, [n.split('/hd/')[-1] for n in res][:8])
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[1].click()"); pg.wait_for_timeout(700)
        hsrc = pg.evaluate("__mgr.hd().heroSrc")
        chk('1280×720 차고 쇼룸 히어로 L 티어(냥F1카)', hsrc.endswith('cat-f1.webp'), hsrc)
        chk('1280×720 콘솔 오류 0', not errs_of(logs), errs_of(logs)[:2])
        b.close()

        # ---------- 10) 저장값 호환
        b, pg, logs, bad = open_page(pw, seed=SEED13)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        g = pg.evaluate("__mgr.garage()")
        sel = g['selected']; byid = {c['id']:c for c in g['cars']}
        thr_ok = all(c['threshold']==UNLOCK[c['id']] for c in g['cars'])
        chk('기존 cat 선택 데이터 호환(저장값 cat→냥토이카 · 해금 기준 id별 v52와 동일)',
            sel['car']=='cat' and thr_ok and byid['cat']['label']=='Kitty Toy Kart' and byid['cat']['colors']==10 and byid['catf1']['colors']==10 and byid['catbubble']['colors']==10 and byid['truck']['colors']==10,
            {'sel':sel,'thr':{k:v['threshold'] for k,v in byid.items()}})
        chk('13완주 저장값: 고양이 3종·트럭·SUV만 열림 / 세단·쿠페 잠김 유지',
            byid['cat']['unlocked'] and byid['catf1']['unlocked'] and byid['catbubble']['unlocked'] and byid['truck']['unlocked'] and byid['suv']['unlocked'] and not byid['sedan']['unlocked'] and not byid['coupe']['unlocked'],
            {k:(v['unlocked'],v['colors']) for k,v in byid.items()})
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[2].click()"); pg.wait_for_timeout(500)
        pick = pg.evaluate("({cfg:__mgr.cfg().car, color:__mgr.cfg().color, name:document.getElementById('carName').textContent})")
        chk('잠금 없이 냥버블카 선택 가능(10색 전부 열림)', pick['cfg']=='catbubble' and pick['color']=='cyan' and '냥버블카' in pick['name'], pick)
        chk('저장값 호환 흐름 콘솔 오류 0', not errs_of(logs), errs_of(logs)[:2])
        b.close()

        # ================= v54: 🎬 HD 영상 극장 · 피트 스톱 인트로 =================
        SEED_V = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','1');localStorage.setItem('cfg.pitTheme','pit-holo');}catch(e){}"
        VMAN = json.loads(Path('/workspace/work/math-racing-hd/videos-web/manifest.json').read_text(encoding='utf-8'))['items']
        b, pg, logs, bad = open_page(pw, seed=SEED_V)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        vids = pg.evaluate("__mgr.videos()")
        chk('v54 영상 12편(피트 5 · 트랙 7) · pit-human-01 제외',
            len(vids)==12 and [v['id'] for v in vids if v['cat']=='pit']==['pit-white','pit-red','pit-holo','pit-daylight','pit-neon-cyber']
            and len([v for v in vids if v['cat']=='track'])==7 and not any('human' in v['id'] for v in vids), [v['id'] for v in vids])
        chk('영상 목록이 manifest와 일치(파일·포스터·테마·길이·수식·정답)',
            all(v['file']==m['file'] and v['poster']==m['poster'] and v['theme']==m['theme'] and v['themeEn']==m['themeEn']
                and v['formula']==m['formula'] and v['answer']==str(m['answer']) and v['secs']==int(round(m['duration'])) for v, m in zip(vids, VMAN)),
            [(v['id'], v['secs'], v['formula']) for v in vids[:3]])
        hb = pg.evaluate("""()=>{ const b=document.getElementById('theatreBtn'); if(!b) return null; const r=b.getBoundingClientRect(); const st=getComputedStyle(b); const hm=document.getElementById('home'); return {w:Math.round(r.width), h:Math.round(r.height), vis:(st.display!=='none'&&st.visibility!=='hidden'), txt:b.innerText.replace(/\\s+/g,' ').trim(), homeScroll:hm.scrollHeight, homeClient:hm.clientHeight}; }""")
        chk('홈 무대 위 🎬 영상 극장 버튼(44px 이상 · 홈 넘침 0)', bool(hb) and hb['vis'] and hb['h']>=44 and hb['w']>=44 and '영상 극장' in hb['txt'] and hb['homeScroll']<=hb['homeClient']+1, hb)
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(900)
        th = pg.evaluate("__mgr.theatre()")
        chk('극장 시트 열기 · 🛠️ 피트 스톱 (5) 탭 활성 · 랜덤 + 피트 5장',
            th['open'] and th['tab']=='pit' and th['pit']['on'] and '피트 스톱 (5)' in th['pit']['text'] and th['count']==6
            and th['cards'][0]['id']=='random' and [c['id'] for c in th['cards'][1:]]==['pit-white','pit-red','pit-holo','pit-daylight','pit-neon-cyber'],
            (th['pit'], th['track'], [c['id'] for c in th['cards']]))
        chk('카드 정보: 테마 이름 + 길이(8s/10s/5s) + 수식 배지 + 포스터 경로',
            any(c['id']=='pit-white' and c['name']=='화이트 하이테크 피트' and c['dur']=='8s' and c['form']=='8 × 7 = ?' and c['ans']=='= 56' and c['img']=='hd/videos/pit-white-poster.jpg' for c in th['cards'])
            and any(c['id']=='pit-red' and c['dur']=='10s' for c in th['cards']) and any(c['id']=='pit-holo' and c['dur']=='5s' for c in th['cards']),
            [(c['id'], c['name'], c['dur'], c['form'], c['ans'], c['img']) for c in th['cards'][:3]])
        for _ in range(40):
            th = pg.evaluate("__mgr.theatre()")
            if all(c['imgOk'] for c in th['cards'] if c['id']!='random'): break
            pg.wait_for_timeout(150)
        chk('피트 5종 포스터 실제 로드(자연폭 540)',
            all(c['imgOk'] and c['imgNw']==540 for c in th['cards'] if c['id']!='random') and all(c['img'].startswith('hd/videos/') for c in th['cards'][1:]),
            [(c['id'], c['imgOk'], c['imgNw']) for c in th['cards'][1:]])
        pg.evaluate("document.getElementById('thTabTrack').click()"); pg.wait_for_timeout(700)
        for _ in range(40):
            th2 = pg.evaluate("__mgr.theatre()")
            if all(c['imgOk'] for c in th2['cards']): break
            pg.wait_for_timeout(150)
        chk('탭 전환 → 🏁 F1 연습 트랙 (7) 7장 · 이름/길이/수식 배지',
            th2['tab']=='track' and th2['track']['on'] and 'F1 연습 트랙 (7)' in th2['track']['text'] and th2['count']==7
            and [c['id'] for c in th2['cards']]==['track-daylight','track-desert','track-neon','track-alpine','track-sakura','track-sunset','track-rain']
            and [c['dur'] for c in th2['cards']]==['12s','10s','10s','10s','10s','5s','5s'] and th2['cards'][0]['name']=='데이라이트 GP 스타디움',
            (th2['track'], [(c['id'], c['dur'], c['form'], c['ans']) for c in th2['cards']]))
        chk('트랙 7종 포스터 실제 로드(자연폭 540)', all(c['imgOk'] and c['imgNw']==540 for c in th2['cards']), [(c['id'], c['imgOk']) for c in th2['cards']])
        chk('포스터 12장 모두 200 응답(404 0)', not bad, bad[:3])

        # ---------- 플레이어
        pg.evaluate("document.querySelector('#thList .vCard .vOpen').click()")
        pl = {}
        for _ in range(60):
            pl = pg.evaluate("__mgr.player()")
            if pl['open'] and pl['readyState']>=2 and pl['cur']>0.05: break
            pg.wait_for_timeout(150)
        chk('카드 탭 → 전체 화면 플레이어 · <video> 실제 재생(readyState≥2 · 재생 위치 진행)',
            pl['open'] and pl['id']=='track-daylight' and pl['readyState']>=2 and pl['cur']>0.05 and pl['paused'] is False
            and pl['src'].endswith('hd/videos/track-daylight.mp4') and pl['poster']=='hd/videos/track-daylight-poster.jpg' and pl['err']==0,
            {k:pl[k] for k in ('id','readyState','cur','dur','paused','muted','src','poster')})
        chk('플레이어 제목/메타/소리 ON 기본 · 트랙 영상은 피트 선택 버튼 숨김',
            pl['title']=='데이라이트 GP 스타디움' and pl['meta'].startswith('12s · 9 × 7 = ?') and pl['muted'] is False and '소리 켜짐' in pl['sound'] and pl['pick']['hidden'] is True,
            (pl['title'], pl['meta'], pl['sound'], pl['pick']))
        pel = pg.evaluate("""()=>{ const v=document.getElementById('vpVideo'); const r=v.getBoundingClientRect(); const el=document.getElementById('vPlayer'); const cs=getComputedStyle(el); const er=el.getBoundingClientRect(); const ad=document.getElementById('ad-title-slot').getBoundingClientRect(); return {playsInline:v.playsInline, controls:v.controls, autoplay:v.autoplay, w:Math.round(r.width), h:Math.round(r.height), top:Math.round(er.top), adB:Math.round(ad.bottom), vh:innerHeight, display:cs.display, nvids:document.querySelectorAll('video').length}; }""")
        chk('플레이어 <video playsinline controls autoplay> · 세로 9:16 · 상단 광고 슬롯 아래 전체 화면',
            pel['playsInline'] and pel['controls'] and pel['autoplay'] and pel['display']=='flex' and pel['h']>=pel['w']*1.4 and pel['top']>=pel['adB']-1 and pel['h']<=pel['vh'], pel)
        pg.evaluate("document.getElementById('vpSound').click()"); pg.wait_for_timeout(300)
        p_off = pg.evaluate("__mgr.player()")
        pg.evaluate("document.getElementById('vpSound').click()"); pg.wait_for_timeout(300)
        p_on = pg.evaluate("__mgr.player()")
        chk('소리 ON/OFF 토글(음소거 + 라벨 + aria-pressed)',
            p_off['muted'] is True and '소리 꺼짐' in p_off['sound'] and p_on['muted'] is False and '소리 켜짐' in p_on['sound']
            and pg.evaluate("document.getElementById('vpSound').getAttribute('aria-pressed')")=='true',
            (p_off['muted'], p_off['sound'], p_on['muted'], p_on['sound']))
        pg.evaluate("document.getElementById('vpNext').click()")
        p_n = {}
        for _ in range(60):
            p_n = pg.evaluate("__mgr.player()")
            if p_n['readyState']>=2 and p_n['id']=='track-desert': break
            pg.wait_for_timeout(150)
        chk('⏭ 다음 영상 → 같은 탭 다음 트랙(track-desert) 재생',
            p_n['id']=='track-desert' and p_n['title']=='사막 협곡 스타디움' and p_n['readyState']>=2 and p_n['src'].endswith('track-desert.mp4') and p_n['idx']==1,
            {k:p_n[k] for k in ('id','idx','title','readyState','src')})
        for _i in range(6):
            pg.evaluate("document.getElementById('vpNext').click()"); pg.wait_for_timeout(150)
        chk('트랙 7편 끝 → 다음 영상은 처음(track-daylight)으로 순환', pg.evaluate("__mgr.player()")['id']=='track-daylight', pg.evaluate("__mgr.player()")['id'])
        pg.evaluate("document.getElementById('vpClose').click()"); pg.wait_for_timeout(350)
        chk('닫기 버튼 → 플레이어 닫힘 · 극장 시트로', pg.evaluate("__mgr.player()")['open'] is False and pg.evaluate("__mgr.theatre()")['open'] is True)

        # ---------- 피트 테마 선택 · 저장
        pg.evaluate("document.getElementById('thTabPit').click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.querySelector('#thList .vCard[data-id=\"pit-red\"] .vPick').click()"); pg.wait_for_timeout(300)
        thp = pg.evaluate("__mgr.theatre()")
        sel_card = [c for c in thp['cards'] if c['id']=='pit-red'][0]
        chk('피트 카드 선택 버튼 → cfg.pitTheme=pit-red · ✓ 선택됨 · 지금 피트 테마 갱신',
            pg.evaluate("__mgr.pitTheme()")['id']=='pit-red' and sel_card['pickOn'] and '선택됨' in sel_card['pick']
            and '빨간 카본 나이트' in thp['now'] and pg.evaluate("localStorage.getItem('cfg.pitTheme')")=='pit-red',
            (sel_card['pick'], thp['now'], pg.evaluate("localStorage.getItem('cfg.pitTheme')")))
        pg.evaluate("document.querySelector('#thList .vCard[data-id=\"pit-holo\"] .vOpen').click()")
        pl2 = {}
        for _ in range(60):
            pl2 = pg.evaluate("__mgr.player()")
            if pl2['open'] and pl2['readyState']>=2 and pl2['id']=='pit-holo': break
            pg.wait_for_timeout(150)
        chk('피트 카드 탭 → 플레이어 · 5s 피트 영상 재생 · 피트 테마 선택 버튼 표시',
            pl2['open'] and pl2['id']=='pit-holo' and pl2['title']=='홀로그램 튜닝 베이' and pl2['meta'].startswith('5s · 72 ÷ 8 = ?')
            and pl2['pick']['hidden'] is False and pl2['n']==5,
            {k:pl2[k] for k in ('id','title','meta','readyState','pick','n')})
        pg.evaluate("document.getElementById('vpPick').click()"); pg.wait_for_timeout(300)
        pl3 = pg.evaluate("__mgr.player()")
        chk('플레이어 ⭐ 피트 테마로 선택 → pit-holo 저장 · 버튼 ✓ 내 피트 테마',
            pg.evaluate("__mgr.pitTheme()")['id']=='pit-holo' and pl3['pick']['on'] and '내 피트 테마' in pl3['pick']['text'],
            (pg.evaluate("__mgr.pitTheme()")['id'], pl3['pick']))
        pg.evaluate("document.getElementById('vpClose').click()"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('theatreClose').click()"); pg.wait_for_timeout(350)
        chk('극장 시트 닫기', pg.evaluate("__mgr.theatre()")['open'] is False)
        chk('v54 극장·플레이어 콘솔 오류 0 · 404 0', not errs_of(logs) and not bad, (errs_of(logs)[:2], bad[:3]))

        # ---------- 재시작 후 유지
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        after = pg.evaluate("({t:__mgr.pitTheme(), ls:localStorage.getItem('cfg.pitTheme')})")
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(500)
        th_r = pg.evaluate("__mgr.theatre()")
        chk('재시작 후 피트 테마 유지(pit-holo · 시트 카드 ✓ · 지금 피트 테마)',
            after['t']['id']=='pit-holo' and after['ls']=='pit-holo' and '홀로그램' in th_r['now'] and [c for c in th_r['cards'] if c['id']=='pit-holo'][0]['pickOn'], after)
        pg.evaluate("document.querySelector('#thList .vCard[data-id=\"random\"] .vPick').click()"); pg.wait_for_timeout(300)
        th_r2 = pg.evaluate("__mgr.theatre()")
        chk('🎲 랜덤 피트 선택 저장(cfg.pitTheme=random · 랜덤 카드 ✓ · 랜덤은 5종 중)',
            pg.evaluate("localStorage.getItem('cfg.pitTheme')")=='random' and th_r2['cards'][0]['pickOn'] and '랜덤' in th_r2['now']
            and pg.evaluate("__mgr.pitTheme().picked") in ['pit-white','pit-red','pit-holo','pit-daylight','pit-neon-cyber'], th_r2['now'])
        pg.evaluate("document.getElementById('theatreClose').click()"); pg.wait_for_timeout(250)

        # ---------- 피트 스톱 인트로: 선택 테마(pit-holo 5s) → 끝나면 자동 카운트다운
        pg.evaluate("__mgr.pickPit('pit-holo')"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        pg.wait_for_timeout(300)
        pi = {}
        for _w in range(25):
            pi = pg.evaluate("__mgr.pitIntro()")
            if pi['readyState']>=2 and pi['cur']>0.02: break
            pg.wait_for_timeout(120)
        chk('레이스 출발 직전 피트 스톱 인트로: phase=pit · 고른 테마(pit-holo) 영상 재생',
            pi['on'] and pi['phase']=='pit' and pi['id']=='pit-holo' and pi['src'].endswith('hd/videos/pit-holo.mp4')
            and pi['name']=='홀로그램 튜닝 베이' and pi['readyState']>=2 and pi['muted'] is False and pi['skip']=='⏭ 건너뛰기', pi)
        pg.wait_for_timeout(700)
        st_i = pg.evaluate("__mgr.state()")
        pi_c = pg.evaluate("__mgr.pitIntro()")
        chk('인트로 재생 중에는 카운트다운·타이머 정지(phase=pit · elapsed 0 · 영상 위치 진행)',
            st_i['phase']=='pit' and st_i['elapsed']==0 and pi_c['cur']>0.3, (st_i['phase'], st_i['elapsed'], pi_c['cur']))
        got_run = False; t_i = time.time()
        while time.time() - t_i < 13:
            if pg.evaluate("__mgr.state()")['phase']=='run': got_run=True; break
            pg.wait_for_timeout(120)
        pi_e = pg.evaluate("__mgr.pitIntro()")
        chk('인트로 영상이 끝나면 자동으로 3·2·1 카운트다운 → 주행(run)', got_run and pi_e['on'] is False, (got_run, pi_e['on']))

        # ---------- ⏭ 건너뛰기 버튼
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(500)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        pg.wait_for_timeout(500)
        pi_s = pg.evaluate("__mgr.pitIntro()")
        pg.evaluate("document.getElementById('piSkip').click()"); pg.wait_for_timeout(300)
        aft_s = pg.evaluate("({pi:__mgr.pitIntro(), st:__mgr.state()})")
        chk('⏭ 건너뛰기 버튼 → 인트로 닫고 바로 카운트다운(count)', pi_s['on'] and aft_s['pi']['on'] is False and aft_s['st']['phase']=='count', (pi_s['on'], aft_s['st']['phase']))
        chk('피트 스톱 인트로 흐름 콘솔 오류 0', not errs_of(logs), errs_of(logs)[:2])
        b.close()

        # ---------- 인트로 끔(cfg.pitIntro=0) + 설정 토글
        b, pg, logs, bad = open_page(pw, seed=SEED)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        pg.wait_for_timeout(350)
        off = pg.evaluate("({pi:__mgr.pitIntro(), ph:__mgr.state().phase, introOn:__mgr.pitTheme().introOn})")
        chk('피트 스톱 인트로 끔(cfg.pitIntro=0) → 인트로 없이 바로 카운트다운', off['pi']['on'] is False and off['ph'] in ('count','run') and off['introOn'] is False, off)
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(450)
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(450)
        tg0 = pg.evaluate("(()=>{const t=document.getElementById('pitIntroTog'); return {txt:t.textContent, on:t.classList.contains('on'), lab:document.getElementById('pitIntroLab').textContent};})()")
        pg.evaluate("document.getElementById('pitIntroTog').click()"); pg.wait_for_timeout(300)
        tg1 = pg.evaluate("(()=>{const t=document.getElementById('pitIntroTog'); return {txt:t.textContent, on:t.classList.contains('on'), ls:localStorage.getItem('cfg.pitIntro'), introOn:__mgr.pitTheme().introOn};})()")
        chk('설정 🎬 피트 스톱 인트로 토글(꺼짐 → 켜짐 · 저장 · 라벨)',
            tg0['txt']=='꺼짐' and tg0['on'] is False and '피트 스톱 인트로' in tg0['lab'] and tg1['txt']=='켜짐' and tg1['on'] is True and tg1['ls']=='1' and tg1['introOn'] is True,
            (tg0, tg1))
        chk('설정 토글 흐름 콘솔 오류 0', not errs_of(logs), errs_of(logs)[:2])
        b.close()

        # ---------- ?hd=0 → 인트로 없음(폴백)
        b, pg, logs, bad = open_page(pw, query='?hd=0', seed=SEED_V)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        pg.wait_for_timeout(400)
        hd0 = pg.evaluate("({pi:__mgr.pitIntro(), ph:__mgr.state().phase, hd:__mgr.hd().on, introOn:__mgr.pitTheme().introOn})")
        chk('?hd=0 → HD 끔 · 피트 스톱 인트로 건너뛰고 바로 카운트다운(폴백)', hd0['hd'] is False and hd0['introOn'] is False and hd0['pi']['on'] is False and hd0['ph'] in ('count','run'), hd0)
        b.close()

        # ---------- 영상 로드 실패(차단) → 인트로 자동 폴백
        b, pg, logs, bad = open_page(pw, seed=SEED_V, block='**/hd/videos/*.mp4')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("__mgr.pickPit('pit-white')"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        pg.wait_for_timeout(350)
        pi_f = pg.evaluate("__mgr.pitIntro()")
        ph_f = None; t_f = time.time()
        while time.time() - t_f < 6:
            ph_f = pg.evaluate("__mgr.state()")['phase']
            if ph_f in ('count','run'): break
            pg.wait_for_timeout(120)
        chk('영상 로드 실패(차단) → 인트로 자동 닫고 카운트다운으로 매끄러운 폴백', pi_f['on'] and ph_f in ('count','run'), (pi_f['on'], ph_f))
        chk('영상 실패 폴백 페이지 오류 0', not [l for l in logs if 'PAGEERROR' in l], [l for l in logs if 'PAGEERROR' in l][:2])
        b.close()

        # ---------- EN 모드: 한글 0자
        b, pg, logs, bad = open_page(pw, seed=SEED_V)
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(250)
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(800)
        en = pg.evaluate("__mgr.theatre()")
        pg.evaluate("document.getElementById('thTabTrack').click()"); pg.wait_for_timeout(500)
        en2 = pg.evaluate("__mgr.theatre()")
        pg.evaluate("document.querySelector('#thList .vCard .vOpen').click()"); pg.wait_for_timeout(1500)
        enp = pg.evaluate("__mgr.player()")
        ent = pg.evaluate("({h:document.getElementById('thTitle').textContent, sub:document.getElementById('thSub').textContent, now:document.getElementById('thNowTxt').textContent, btn:document.getElementById('theatreLbl').textContent, sub2:document.getElementById('theatreSub').textContent, snd:document.getElementById('vpSound').textContent, nxt:document.getElementById('vpNext').textContent, pick:document.getElementById('vpPick').textContent, lab:document.getElementById('pitIntroLab').textContent})")
        kr = re.compile(r'[가-힣]')
        kr_hits = [c['name'] for c in en['cards'] + en2['cards'] if kr.search(c['name'])] + [x for x in [enp['title'], enp['meta']] if kr.search(x)] + [k for k, v in ent.items() if kr.search(v)]
        chk('EN 모드: 극장·카드·플레이어·설정 라벨 한글 0자(테마 영문명)',
            not kr_hits and 'PIT STOP (5)' in en['pit']['text'] and 'F1 PRACTICE TRACK (7)' in en2['track']['text'] and en['cards'][0]['name']=='🎲 Random pit',
            (kr_hits[:4], en['pit']['text'], en2['track']['text'], enp['title']))
        pg.evaluate("__mgr.closeVideo()"); pg.wait_for_timeout(200)
        b.close()

        # ---------- ?theatre=track 바로 열기
        b, pg, logs, bad = open_page(pw, query='?theatre=track', seed=SEED_V)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        th_u = pg.evaluate("__mgr.theatre()")
        chk('?theatre=track 링크 → 홈에서 극장 시트가 F1 연습 트랙 탭으로 바로 열림', th_u['open'] and th_u['tab']=='track' and th_u['count']==7, (th_u['open'], th_u['tab'], th_u['count']))
        b.close()

        # ---------- 11) selfTest 2,800/2,800
        b, pg, logs, bad = open_page(pw)
        st = pg.evaluate("__mgr.test(50)")
        chk('selfTest 2,800문항 실패 0', st.get('total')==2800 and st.get('fails')==0, {k:st.get(k) for k in ('total','fails')})
        b.close()

    srv.shutdown()
    # ---------- 12) 소스 문자열 점검
    MD = Path('/workspace/work/tmp-mr-v50/math-racing')
    for f in ['index.html','tester.html','sw.js','manifest.webmanifest']:
        t = (MD/f).read_text(encoding='utf-8')
        chk("%s '먼지/munji' 0건" % f, ('먼지' not in t) and ('munji' not in t.lower()))
    idx = (MD/'index.html').read_text(encoding='utf-8')
    tst = (MD/'tester.html').read_text(encoding='utf-8')
    sw = (MD/'sw.js').read_text(encoding='utf-8')
    chk('index/tester 동일 빌드 v54 · tester __TESTER 유지(공개본엔 테스트 훅 없음)',
        "var MG_VER='v54';" in idx and "var MG_VER='v54';" in tst and '🧪' not in idx and '🧪' not in tst
        and 'window.__TESTER=' in tst and 'window.__TESTER=' not in idx and ('serviceWorker' not in tst)
        and all(x in tst for x in ['catf1','catbubble','coral-coast-gp','galaxy-arena-gp','hdGround','냥버블카','rear-cat-a','rear-ship']),
        {'idxTest': idx.count('window.__TESTER='), 'tstTest': tst.count('window.__TESTER='), 'tstSW': 'serviceWorker' in tst})
    chk('sw.js CACHE=math-racing-v54 · HD M 23 + 후면 12 프리캐시', "CACHE = 'math-racing-v54'" in sw and sw.count('hd/bg/')==11 and sw.count('hd/cars/')==12 and sw.count('hd/rear/')==12,
        {'bg':sw.count('hd/bg/'),'cars':sw.count('hd/cars/'),'rear':sw.count('hd/rear/')})
    chk('냥토이카/냥F1카/냥버블카 이름 반영', all(x in idx for x in ['냥토이카','냥F1카','냥버블카']))
    chk('신규 경기장 4종 이름/영문명 반영', all(x in idx for x in ['산호 해안 그랑프리','정글 유적 서킷','화산 야간 그랑프리','은하 아레나','Coral Coast GP','Jungle Ruin Circuit','Volcano Night GP','Galaxy Arena']))
    # HD.bg 설정 11종(hY·cut·g·도로 팔레트) 파싱 검증
    pat = re.compile(r"'([a-z0-9-]+)':\s*\{ f:'bg/[a-z0-9-]+',\s*hY:([0-9.]+), cut:([0-9.]+), g:\['(#[0-9a-f]{6})','(#[0-9a-f]{6})'\], road:\['(#[0-9a-f]{6})','(#[0-9a-f]{6})'\], rumble:\['(#[0-9a-f]{6})','(#[0-9a-f]{6})'\], lane:'(#[0-9a-f]{6})' \}")
    found = {m[0]:m for m in pat.findall(idx)}
    chk('HD.bg 설정 11종 모두 hY·cut·g(갓길 톤)·road·rumble·lane 보유', set(found.keys())==set(BG_IDS) and all(GEO[k]['hY']==float(found[k][1]) and GEO[k]['cut']==float(found[k][2]) for k in BG_IDS), sorted(found.keys()))
    hd_files = sorted(str(p.relative_to(MD/'hd')) for p in (MD/'hd').rglob('*.webp'))
    chk('hd/ WebP 58장(bg 22 · cars 24 · rear 12)', len(hd_files)==58, {'n':len(hd_files)})

    # ---------- v54 소스·파일 점검: 영상 12편 탑재 · 프리캐시 제외 · 금지 표기 0
    vdir = MD / 'hd' / 'videos'
    mp4s = sorted(p.name for p in vdir.glob('*.mp4'))
    jpgs = sorted(p.name for p in vdir.glob('*-poster.jpg'))
    vman = json.loads((vdir / 'manifest.json').read_text(encoding='utf-8'))
    chk('hd/videos/: MP4 12편 · 포스터 JPG 12장 · manifest.json (pit-human-01 없음)',
        len(mp4s)==12 and len(jpgs)==12 and (vdir / 'manifest.json').exists() and not any('human' in f for f in mp4s+jpgs)
        and sorted(i['file'] for i in vman['items'])==mp4s and sorted(i['poster'] for i in vman['items'])==jpgs,
        {'mp4': len(mp4s), 'jpg': len(jpgs)})
    chk('hd/videos/ 파일 크기가 manifest와 일치 · 합계 16.1MB(16,884,900B)',
        all((vdir / i['file']).stat().st_size == i['bytes'] for i in vman['items']) and sum(i['bytes'] for i in vman['items'])==16884900,
        sum((vdir / i['file']).stat().st_size for i in vman['items']))
    sw_assets = sw[sw.index('const ASSETS'):sw.index('];', sw.index('const ASSETS'))]
    chk('sw.js 프리캐시에 영상(hd/videos) 없음 · MP4 는 SW 캐시 우회(Range) · 포스터 JPG 는 런타임 캐시',
        'hd/videos' not in sw_assets and "hd/videos/') === 0 && /\\.mp4$/i.test" in sw and 'math-racing-v54' in sw and sw_assets.count("BASE + 'hd/")==35,
        {'assets_hd': sw_assets.count("BASE + 'hd/"), 'videos_in_assets': 'hd/videos' in sw_assets})
    chk('index/tester 에 영상 12편 정의 · pit-human-01 0건 · SW 프리캐시에 영상 없음',
        idx.count("{ id:'pit-")==5 and idx.count("{ id:'track-")==7 and 'pit-human' not in idx and 'pit-human' not in tst
        and 'VID_DIR=\'hd/videos/\'' in idx and 'VID_DIR=\'hd/videos/\'' in tst and 'VID_UNAVAIL=\'\'' in idx,
        {'pit': idx.count("{ id:'pit-"), 'track': idx.count("{ id:'track-")})
    vmt = (vdir / 'manifest.json').read_text(encoding='utf-8')
    badw = []
    for nm, txt in [('index.html', idx), ('tester.html', tst), ('sw.js', sw), ('videos/manifest.json', vmt)]:
        low = txt.lower()
        if ('먼지' in txt) or ('munji' in low) or ('dust' in low): badw.append(nm)
    chk("v54 산출물 '먼지/munji/dust' 0건 (index·tester·sw·영상 manifest)", not badw, badw)
    chk('영상 테마 이름 12종 반영(피트 5 · 트랙 7)', all(nm in idx for nm in ['화이트 하이테크 피트','빨간 카본 나이트 피트','홀로그램 튜닝 베이','주간 F1 패독','네온 사이버 개러지','데이라이트 GP 스타디움','사막 협곡 스타디움','네온 시티 야간 그랑프리','알프스 설산 서킷','사쿠라 봄 그랑프리','노을 스타디움 그랑프리','빗속 야간 스타디움 그랑프리']))

    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    (ROOT/'verify_v54_results.json').write_text(json.dumps({'ok': ok==tot, 'pass':ok, 'total':tot, 'results':RES}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n==== VERIFY_V54 %d/%d PASS ====' % (ok, tot))
    for r in RES:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    sys.exit(0 if ok==tot else 1)

if __name__ == '__main__':
    main()
