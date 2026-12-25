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

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v53')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9381'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"
SEED13 = "try{localStorage.setItem('stat.racesFinished','13');localStorage.setItem('stat.totalSolved','654');localStorage.setItem('stat.bestCombo','59');localStorage.setItem('stat.perfectRuns','2');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.car','cat');localStorage.setItem('cfg.color','pink');}catch(e){}"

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
        chk('버전 v53', ver=='v53', ver)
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
    chk('index/tester 동일 빌드 v53 · tester __TESTER 유지(공개본엔 테스트 훅 없음)',
        "var MG_VER='v53';" in idx and "var MG_VER='v53';" in tst and '🧪' not in idx and '🧪' not in tst
        and 'window.__TESTER=' in tst and 'window.__TESTER=' not in idx and ('serviceWorker' not in tst)
        and all(x in tst for x in ['catf1','catbubble','coral-coast-gp','galaxy-arena-gp','hdGround','냥버블카','rear-cat-a','rear-ship']),
        {'idxTest': idx.count('window.__TESTER='), 'tstTest': tst.count('window.__TESTER='), 'tstSW': 'serviceWorker' in tst})
    chk('sw.js CACHE=math-racing-v53 · HD M 23 + 후면 12 프리캐시', "CACHE = 'math-racing-v53'" in sw and sw.count('hd/bg/')==11 and sw.count('hd/cars/')==12 and sw.count('hd/rear/')==12,
        {'bg':sw.count('hd/bg/'),'cars':sw.count('hd/cars/'),'rear':sw.count('hd/rear/')})
    chk('냥토이카/냥F1카/냥버블카 이름 반영', all(x in idx for x in ['냥토이카','냥F1카','냥버블카']))
    chk('신규 경기장 4종 이름/영문명 반영', all(x in idx for x in ['산호 해안 그랑프리','정글 유적 서킷','화산 야간 그랑프리','은하 아레나','Coral Coast GP','Jungle Ruin Circuit','Volcano Night GP','Galaxy Arena']))
    # HD.bg 설정 11종(hY·cut·g·도로 팔레트) 파싱 검증
    pat = re.compile(r"'([a-z0-9-]+)':\s*\{ f:'bg/[a-z0-9-]+',\s*hY:([0-9.]+), cut:([0-9.]+), g:\['(#[0-9a-f]{6})','(#[0-9a-f]{6})'\], road:\['(#[0-9a-f]{6})','(#[0-9a-f]{6})'\], rumble:\['(#[0-9a-f]{6})','(#[0-9a-f]{6})'\], lane:'(#[0-9a-f]{6})' \}")
    found = {m[0]:m for m in pat.findall(idx)}
    chk('HD.bg 설정 11종 모두 hY·cut·g(갓길 톤)·road·rumble·lane 보유', set(found.keys())==set(BG_IDS) and all(GEO[k]['hY']==float(found[k][1]) and GEO[k]['cut']==float(found[k][2]) for k in BG_IDS), sorted(found.keys()))
    hd_files = sorted(str(p.relative_to(MD/'hd')) for p in (MD/'hd').rglob('*.webp'))
    chk('hd/ WebP 58장(bg 22 · cars 24 · rear 12)', len(hd_files)==58, {'n':len(hd_files)})

    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    (ROOT/'verify_v53_results.json').write_text(json.dumps({'ok': ok==tot, 'pass':ok, 'total':tot, 'results':RES}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n==== VERIFY_V53 %d/%d PASS ====' % (ok, tot))
    for r in RES:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    sys.exit(0 if ok==tot else 1)

if __name__ == '__main__':
    main()
