#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v55 — 통합 기능 검증.
  · HD 로더 35키(bg 11 · car 12 · rear 12) · HD 경기장 12장면 매핑 · 스퍼트 11연전+결승 · 크로스페이드(2D→HD·HD→HD) · 비경기장 폴백
  · v53 이중 도로 제거: 모든 HD 경기장 hY/cut 실측 일치(cut ≤ 사진 도로 시작선) + 지평선 아래 갓길 그라디언트(box) 사용
  · v55: 오리지널 9대 쇼룸·후면 교체(cat 3종 유지) · 108개 프리셋 ALL HD 배경 매핑(108/108) · 비경기장·터널도 HD · 벚꽃 흩날리는 빌딩숲→sakura-spring-gp 스크린샷
  · ?hd=0 · 설정 '고전 3D' 폴백 · 이미지 차단 폴백 · 콘솔 오류 0 · 404 0
  · 해금 기준(id별) 불변 · selfTest 2,800/2,800 · '먼지/munji' 0
"""
import os, sys, time, json, functools, http.server, socketserver, threading, re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v55')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9393'))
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
        chk('버전 v55', ver=='v55', ver)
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
        hero_ok = []; hero_src = {}
        HERO_IDS = ['cat','catf1','catbubble','truck','suv','sedan','coupe','sports','race','muscle','ship','goldf1']
        for idx in range(12):
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(380)
            h = pg.evaluate("__mgr.hd()")
            im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
            hero_src[HERO_IDS[idx]] = im['src']
            hero_ok.append(h['hero'] and im['nw']>0 and im['disp']=='block' and h['badge'])
        chk('12종 HD 차량 모두 차고 쇼룸 히어로 표시', all(hero_ok), hero_ok)
        ORIG_SHOP = {'truck':'car-02-truck-m.webp','suv':'car-03-suv-m.webp','sedan':'car-04-sedan-m.webp','coupe':'car-05-coupe-m.webp','sports':'car-06-sports-m.webp','race':'car-07-race-m.webp','muscle':'car-08-muscle-m.webp','ship':'car-09-ship-m.webp','goldf1':'car-10-goldf1-m.webp'}
        chk('v55 오리지널 9대 쇼룸 히어로: car-02~car-10 M 파일 교체 로드(고양이 3종 cat-* 유지)',
            all(hero_src[c]=='hd/cars/'+f for c,f in ORIG_SHOP.items()) and hero_src['cat']=='hd/cars/cat-toy-m.webp' and hero_src['catf1']=='hd/cars/cat-f1-m.webp' and hero_src['catbubble']=='hd/cars/cat-bubble-m.webp', hero_src)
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
        # ---------- v55: 108개 프리셋 ALL HD 배경 매핑 (2D 평면 배경은 ?hd=0·HD.ok===false 폴백에서만) ----------
        mp = pg.evaluate("__mgr.hdBgMap()")
        BG11 = set(BG_IDS)
        mpd = {m2['name']: m2['bg'] for m2 in mp}
        chk('v55 108개 프리셋 전부 → HD 배경 11종 유효 매핑(108/108 · null 0)',
            len(mp)==108 and all(m2['valid'] and m2['bg'] in BG11 for m2 in mp),
            {'n':len(mp), 'bad':[m2['name'] for m2 in mp if not m2['valid']][:5]})
        KW_SAMPLES = {'벚꽃 흩날리는 빌딩숲':'sakura-spring-gp','눈 내리는 해변':'alpine-snow-gp','사막 캐니언':'desert-stadium','하와이 해변':'coral-coast-gp',
                      '정글 유적 서킷':'jungle-ruin-gp','용암 지하터널':'volcano-night-gp','별빛 빌딩숲':'galaxy-arena-gp','네온 전광판 거리':'neon-city-gp',
                      '비 내리는 빌딩숲':'rain-night-gp','노을 진 빌딩숲':'sunset-gp','논밭 풍차 마을':'daylight-gp','오로라 하이웨이':'galaxy-arena-gp',
                      '산호 해안 그랑프리':'coral-coast-gp','화산 야간 그랑프리':'volcano-night-gp','불꽃 스타디움':'rain-night-gp','챔피언 스타디움':'daylight-gp'}
        chk('키워드 매핑 표본 16종(벚꽃·눈·사막·해변·정글·용암·별·네온·비·노을·여운/기본·스타디움 고정)',
            all(mpd.get(k)==v for k,v in KW_SAMPLES.items()), {k:mpd.get(k) for k,v in KW_SAMPLES.items() if mpd.get(k)!=v})
        other = [s for s in sc if s['fam'] not in ('stadium',)][3]
        to_seg(other['a']+120)
        ld2 = pg.evaluate("window.__lastDraw")
        hd_o = (ld2 or {}).get('hd') or {}
        hdo = pg.evaluate("__mgr.hd()")
        chk('v55 비경기장(2D 계열) 장면도 HD 파노라마 적용 — 2D 만화 배경 0',
            (ld2 or {}).get('hd') is not None and hdo.get('drawn') is True and hd_o.get('a')==mpd.get(other['name']) and hd_o.get('b')==mpd.get(other['name'])
            and hdo.get('ground') is True and abs((hdo.get('hY') or 0)-GEO[mpd.get(other['name'])]['hY'])<1e-6,
            {'scene':other['name'], 'fam':other['fam'], 'hd':hd_o, 'exp':mpd.get(other['name'])})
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
        prev_name = [s for s in sc if s['b']==alp['a']][0]['name'] if [s for s in sc if s['b']==alp['a']] else None
        chk('v55 일반 HD 장면→알프스 스퍼트 크로스페이드(양쪽 모두 HD: b=alpine, 0<k<1, ground 사용)',
            0 < (hd6.get('k') or 0) < 1 and hd6.get('a')==mpd.get(prev_name) and hd6.get('b')=='alpine-snow-gp' and pg.evaluate("__mgr.hd().ground") is True,
            {'prev':prev_name, 'hd':hd6})
        # ---------- v55: 실기기 제보 '벚꽃 흩날리는 빌딩숲' — HD 사쿠라 경기장 + 오리지널 3D 후면 차량 ----------
        DL = Path('/workspace/downloads')
        def find_scene(pred, tries=6):
            for _tr in range(tries):
                pg.evaluate("__mgr.freeze(false)"); pg.evaluate("__mgr.home()"); pg.wait_for_timeout(350)
                pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
                wait_phase(pg,'run',25)
                scx = pg.evaluate("__mgr.scenes()")
                hit = [s for s in scx if pred(s)]
                if hit: return hit[0], scx
            return None, scx
        sk_sc, sk_all = find_scene(lambda s: s['name']=='벚꽃 흩날리는 빌딩숲')
        if sk_sc:
            to_seg(sk_sc['a']+120)
            ld7 = pg.evaluate("window.__lastDraw"); hd7 = (ld7 or {}).get('hd') or {}
            sk_hd = pg.evaluate("__mgr.hd()")
            pg.screenshot(path=str(SHOTS/'v55_sakura_city_fix_390.png'))
            pg.screenshot(path=str(DL/'mr-v55-sakura-city-fix-390.png'))
            chk('v55 벚꽃 흩날리는 빌딩숲 → sakura-spring-gp HD 경기장 + HD 3D 후면 차량(2D 폴백 0)',
                (ld7 or {}).get('scene')=='벚꽃 흩날리는 빌딩숲' and hd7.get('a')=='sakura-spring-gp' and hd7.get('b')=='sakura-spring-gp'
                and sk_hd.get('drawn') is True and sk_hd.get('ground') is True and len(sk_hd.get('spr') or [])>=1
                and abs((sk_hd.get('hY') or 0)-GEO['sakura-spring-gp']['hY'])<1e-6 and not errs_of(logs) and not bad,
                {'scene':(ld7 or {}).get('scene'), 'hd':hd7, 'spr':sk_hd.get('spr'), 'hY':sk_hd.get('hY')})
        else:
            chk('v55 벚꽃 흩날리는 빌딩숲 → sakura-spring-gp HD 경기장 + HD 3D 후면 차량(2D 폴백 0)', False, 'scene not found in 6 races')
        # ---------- v55: 터널 프리셋 6종도 HD 파노라마(2D 터널 오버레이 0) ----------
        tn_sc, tn_all = find_scene(lambda s: s['fam']=='tunnel')
        if tn_sc:
            tn_seg = tn_sc['a']+120
            to_seg(tn_seg)
            ld8 = pg.evaluate("window.__lastDraw"); hd8 = (ld8 or {}).get('hd') or {}
            tn_hd = pg.evaluate("__mgr.hd()")
            tn_diag = pg.evaluate("(s)=>__mgr.diag(s)", tn_seg)
            pg.screenshot(path=str(SHOTS/'v55_tunnel_hd_390.png'))
            chk('v55 터널 프리셋(%s) → HD 경기장(%s) 파노라마 + 2D 터널 천장/벽 오버레이 0(tw=0·tm=0)' % (tn_sc['name'], mpd.get(tn_sc['name'])),
                (ld8 or {}).get('scene')==tn_sc['name'] and hd8.get('a')==mpd.get(tn_sc['name']) and hd8.get('a') in BG11
                and tn_hd.get('drawn') is True and tn_hd.get('ground') is True and (tn_diag or {}).get('tw')==0 and (tn_diag or {}).get('tm')==0,
                {'scene':tn_sc['name'], 'hd':hd8, 'diag':{k:tn_diag.get(k) for k in ('tw','tm','zone')}})
        else:
            chk('v55 터널 프리셋 → HD 경기장 파노라마', False, 'tunnel scene not found in 6 races')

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
            pg.screenshot(path=str(SHOTS/('v55_verify_rear_%s.png' % car)))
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
        pg.screenshot(path=str(SHOTS/'v55_blocked_fallback_stadium.png'))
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
                 'cat-toy.webp','cat-f1.webp','cat-bubble.webp','car-02-truck.webp','car-06-sports.webp','car-10-goldf1.webp','rear-cat-a.webp','rear-sedan.webp','rear-ship.webp','rear-goldf1.webp']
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


    srv.shutdown()
    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    (ROOT/'verify_v55_results_A.json').write_text(json.dumps({'ok': ok==tot, 'pass':ok, 'total':tot, 'results':RES}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n==== VERIFY_V55 PART A %d/%d PASS ====' % (ok, tot))
    for r in RES:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    sys.exit(0 if ok==tot else 1)

if __name__ == '__main__':
    main()
