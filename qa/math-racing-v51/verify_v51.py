#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v51 — HD 통합 기능 검증.
  · HD 로더 15키 · HD 경기장 파노라마(4장면 매핑·크로스페이드·비경기장 폴백)
  · HD 후면 스프라이트 3종(색 틴트 포함) · 차고 HD 쇼룸/9종 카드/360° 토글/안내 칩
  · ?hd=0 · 설정 '고전 3D' 폴백 · 이미지 차단 폴백 · 콘솔 오류 0 · 404 0
  · 스타디움 주행 중 게이트/해설 겹침 0 · selfTest 2,800/2,800 · '먼지/munji' 0
"""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v51')
SHOTS = ROOT / 'shots'
PORT = int(os.environ.get('PORT', '9081'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');}catch(e){}"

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

def jump_scene(pg, name, plus=24, first=False):
    sc = pg.evaluate("__mgr.scenes()")
    hit = [s for s in sc if s['name']==name]
    if not hit: return False
    s = hit[0] if first else hit[-1]
    pg.evaluate("(s)=>{ __mgr.jumpTo(s.a+%d); }" % plus, s)
    return True

def main():
    srv = serve()
    with sync_playwright() as pw:
        # ---------- 1) 390: 로더·버전
        b, pg, logs, bad = open_page(pw)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        ver = pg.evaluate("__mgr.version()")
        chk('버전 v51', ver=='v51', ver)
        hd = pg.evaluate("__mgr.hd()")
        keys = ['bg:daylight-gp','bg:sunset-gp','bg:rain-night-gp']+['car:'+k for k in ['truck','suv','sedan','coupe','sports','race','muscle','ship','goldf1']]+['rear:sports','rear:race','rear:goldf1']
        chk('HD 로더 15키 모두 로드', all(hd['rdy'].get(k) is True for k in keys) and len(hd['rdy'])==15, {k:hd['rdy'].get(k) for k in keys if hd['rdy'].get(k) is not True})
        chk('390 모바일은 M 티어(L=false)', hd['L'] is False, hd['L'])
        # ---------- 2) 차고: HD 쇼룸 · 9종 카드 · 360° 토글 · 안내 칩
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        for _w in range(20):
            if pg.evaluate("[...document.querySelectorAll('#carChips .hdThumbImg')].every(i=>i.complete&&i.naturalWidth>0)"): break
            pg.wait_for_timeout(150)
        cards = pg.evaluate("""()=>{ const cc=document.getElementById('carChips'); return {cls:cc.className, n:cc.children.length,
            imgs:[...cc.querySelectorAll('.hdThumbImg')].map(i=>({src:i.getAttribute('src'), nw:i.naturalWidth})),
            catIcon: !!cc.children[0].querySelector('.cic'), catImg: !!cc.children[0].querySelector('.hdThumbImg')}; }""")
        chk('차고 카드 HD 그리드 10장 · HD 썸네일 9장 로드', cards['cls'].find('hdCards')>=0 and cards['n']==10 and len(cards['imgs'])==9 and all(i['nw']>0 for i in cards['imgs']) and cards['catImg'] is False and cards['catIcon'] is True, cards['cls'])
        # 고양이 카트는 HD 없음 → 360° 캔버스
        h0 = pg.evaluate("__mgr.hd()")
        chk('고양이 카트는 HD 히어로 없이 360° 무대', h0['hero'] is False and pg.evaluate("getComputedStyle(document.getElementById('gcv2')).visibility")=='visible', h0['heroSrc'])
        # 9종 HD 차 모두 히어로 확인
        hero_ok = []
        for idx in range(1,10):
            pg.evaluate("(i)=>document.querySelectorAll('#carChips .chip.car')[i].click()", idx); pg.wait_for_timeout(420)
            h = pg.evaluate("__mgr.hd()")
            im = pg.evaluate("(()=>{const i=document.getElementById('hdHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
            hero_ok.append(h['hero'] and im['nw']>0 and im['disp']=='block' and h['badge'])
        chk('9종 HD 차량 모두 차고 쇼룸 히어로 표시', all(hero_ok), hero_ok)
        # 스포츠카(오렌지) 안내 칩 · 붉은 리버리
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(500)
        note = pg.evaluate("__mgr.hd().note")
        chk('스포츠카 오렌지 → HD 리버리 안내 칩(틴트 문구)', '리버리(레드)' in note and '틴트' in note, note)
        # 레이싱카 시안(리버리 일치) → 적용 문구
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[6].click()"); pg.wait_for_timeout(500)
        note2 = pg.evaluate("__mgr.hd().note")
        chk('레이싱카 시안 → HD 리버리 적용 문구', '적용' in note2, note2)
        # 360° 토글
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(600)
        t1 = pg.evaluate("(()=>{const h=__mgr.hd(); return {hero:h.hero, cv:getComputedStyle(document.getElementById('gcv2')).visibility, txt:document.getElementById('hdToggleTxt').textContent};})()")
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(500)
        t2 = pg.evaluate("__mgr.hd().hero")
        chk('360° ↔ HD 쇼룸 토글', t1['hero'] is False and t1['cv']=='visible' and t1['txt']=='HD' and t2 is True, t1)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)

        # ---------- 3) 주행: HD 경기장 4장면 · 후면 스프라이트 · 비경기장 폴백
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(200)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        chk('레이스 시작', wait_phase(pg,'run',25))
        sc = pg.evaluate("__mgr.scenes()")
        tail = [s['name'] for s in sc[-5:]]
        chk('HD 스퍼트: 결승 앞 노을→밤→불꽃→챔피언 스타디움', tail[-4:]==['노을 스타디움','밤 스타디움','불꽃 스타디움','챔피언 스타디움'], tail)
        def to_seg(seg):
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg)
            pg.wait_for_timeout(600)
        exp = [('챔피언 스타디움','daylight-gp'), ('노을 스타디움','sunset-gp'), ('밤 스타디움','rain-night-gp'), ('불꽃 스타디움','rain-night-gp')]
        for nm, bgid in exp:
            hit = [s for s in sc if s['name']==nm]
            if hit: to_seg(hit[-1]['a']+24)
            ld = pg.evaluate("window.__lastDraw")
            hdd = (ld or {}).get('hd') or {}
            chk('HD 파노라마 %s → %s' % (nm, bgid), bool(hit) and (ld or {}).get('scene')==nm and (hdd.get('a')==bgid or hdd.get('b')==bgid) and pg.evaluate("__mgr.hd().drawn") is True, hdd)
        # 마지막 스타디움(챔피언)에서 스포츠 레드 후면 스프라이트 적용 확인
        champ = [s for s in sc if s['name']=='챔피언 스타디움'][-1]
        to_seg(champ['a']+24)
        spr = pg.evaluate("__mgr.hd().spr")
        chk('후면 스프라이트: sports(레드) HD 적용', 'sports' in spr, spr)
        # 비경기장 장면 → HD 미적용(기존 2D)
        other = [s for s in sc if s['fam'] not in ('stadium',)][3]
        to_seg(other['a']+20)
        ld2 = pg.evaluate("window.__lastDraw")
        chk('비경기장 장면은 HD 미적용(기존 렌더)', (ld2 or {}).get('hd') is None and pg.evaluate("__mgr.hd().drawn") is False, (ld2 or {}).get('scene'))
        # 장면 경계 크로스페이드 (챔피언 스타디움 시작 - 8조각: 불꽃 → 챔피언 전환 중)
        to_seg(champ['a']-8)
        ld3 = pg.evaluate("window.__lastDraw")
        hd3 = (ld3 or {}).get('hd') or {}
        chk('스타디움 장면 전환 크로스페이드(0<k<1)', 0 < (hd3.get('k') or 0) < 1 and hd3.get('a')=='rain-night-gp' and hd3.get('b')=='daylight-gp', hd3)
        # 게이트/해설 겹침 — 새 레이스에서 첫 문제 오답 해설 카드가 게이트/선택지와 겹치지 않는지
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

        # ---------- 4) 후면 스프라이트: race(cyan) · goldf1(amber) · 색 틴트(비매칭 색) · cat/truck 미적용
        for car,color,stmt in [('race','cyan','race'),('goldf1','amber','goldf1'),('sports','orange','sports'),('cat','pink',None),('truck','midnight',None)]:
            b, pg, logs, bad = open_page(pw)
            pg.evaluate("(a)=>__mgr.setSkin(a[0],a[1])", [car,color]); pg.wait_for_timeout(200)
            pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
            wait_phase(pg,'run',25)
            scs = pg.evaluate("__mgr.scenes()"); chp = [s for s in scs if s['name']=='챔피언 스타디움'][-1]
            pg.evaluate("(s)=>{ __mgr.freeRun(s); __mgr.freeze(true); }", chp['a']+24); pg.wait_for_timeout(800)
            spr = pg.evaluate("__mgr.hd().spr")
            tint = None
            if stmt:
                tint = pg.evaluate("(t)=>{ try{ return __HD.spr[t]? __HD.spr[t].tint : null; }catch(e){ return 'ERR'; } }", stmt)
            ok = (stmt in spr) if stmt else (len(spr)==0)
            if stmt=='sports': ok = ok and tint=='#f97316'
            chk('후면 스프라이트 %s/%s → %s' % (car, color, stmt or 'HD 미적용'), ok and not errs_of(logs), {'spr':spr,'tint':tint})
            b.close()

        # ---------- 5) ?hd=0 폴백
        b, pg, logs, bad = open_page(pw, query='?hd=0')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        hd0 = pg.evaluate("__mgr.hd()")
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(600)
        cls0 = pg.evaluate("document.getElementById('carChips').className")
        note0 = pg.evaluate("__mgr.hd().note")
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(250)
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        sc0 = pg.evaluate("__mgr.scenes()")
        chp0 = [s for s in sc0 if s['name']=='챔피언 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeRun(s); __mgr.freeze(true); }", chp0['a']+24); pg.wait_for_timeout(800)
        ld0 = pg.evaluate("window.__lastDraw")
        chk('?hd=0 → HD 완전 비활성(+v50.1 카드/장면 배치)', hd0['on'] is False and len(hd0['rdy'])==0 and cls0=='chips' and note0=='' and (ld0 or {}).get('hd') is None and [s['name'] for s in sc0].count('노을 스타디움')==0, {'cls':cls0,'tail':[s['name'] for s in sc0[-3:]]})
        chk('?hd=0 콘솔 오류 0 · 404 0', (not errs_of(logs)) and (not bad), errs_of(logs)[:2]+bad[:2])
        b.close()

        # ---------- 6) 이미지 차단 폴백 (모든 /hd/ 요청 abort)
        b, pg, logs, bad = open_page(pw, block='**/hd/**')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        hdb = pg.evaluate("__mgr.hd()")
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        scb = pg.evaluate("__mgr.scenes()"); chpb = [s for s in scb if s['name']=='챔피언 스타디움'][-1]
        pg.evaluate("(s)=>{ __mgr.freeRun(s); __mgr.freeze(true); }", chpb['a']+24); pg.wait_for_timeout(800)
        ldb = pg.evaluate("window.__lastDraw")
        perr = [l for l in logs if 'PAGEERROR' in l]
        chk('HD 이미지 전부 차단 → 기존 2D/3D로 폴백(오류 없음)', hdb['on'] is True and all(v is False for v in hdb['rdy'].values()) and (ldb or {}).get('hd') is None and not perr and (ldb or {}).get('scene')=='챔피언 스타디움', {'rdy':sum(1 for v in hdb['rdy'].values() if v is True),'perr':perr[:2],'ld':(ldb or {}).get('scene')})
        pg.screenshot(path=str(SHOTS/'v51_blocked_fallback_stadium.png'))
        b.close()

        # ---------- 7) 설정 '고전 3D' 토글 → 저장 → 새로고침 유지 → 되돌리기
        b, pg, logs, bad = open_page(pw)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(400)
        gtxt = pg.evaluate("[...document.querySelectorAll('#gfxSeg button')].map(b=>b.textContent+':'+b.getAttribute('aria-pressed'))")
        pg.evaluate("document.querySelector('#gfxSeg button[data-h=\"off\"]').click()"); pg.wait_for_timeout(400)
        offstate = pg.evaluate("({on:__mgr.hd().on, cfg:__mgr.cfg().hd, ls:localStorage.getItem('cfg.hd'), txt:[...document.querySelectorAll('#gfxSeg button')].map(b=>b.getAttribute('aria-pressed'))})")
        pg.evaluate("document.getElementById('soundClose').click()"); pg.wait_for_timeout(200)
        pg.reload(wait_until='load'); pg.wait_for_timeout(900)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(600)
        afterreload = pg.evaluate("({on:__mgr.hd().on, hero:__mgr.hd().hero, cls:document.getElementById('carChips').className, ver:__mgr.version()})")
        # 되돌리기
        pg.evaluate("document.getElementById('homeGear').click()"); pg.wait_for_timeout(400)
        pg.evaluate("document.querySelector('#gfxSeg button[data-h=\"on\"]').click()"); pg.wait_for_timeout(500)
        backon = pg.evaluate("({on:__mgr.hd().on, ls:localStorage.getItem('cfg.hd')})")
        chk('설정 차 그래픽 HD↔고전 3D · 저장 · 재시작 유지', 'HD 3D:true' in gtxt and offstate['on'] is False and offstate['cfg']=='0' and offstate['ls']=='0' and afterreload['on'] is False and afterreload['cls']=='chips' and backon['on'] is True and backon['ls']=='1', {'gtxt':gtxt,'off':offstate,'reload':afterreload,'back':backon})
        chk('설정 콘솔 오류 0', not errs_of(logs), errs_of(logs)[:2])
        b.close()

        # ---------- 8) 큰 화면(1280×720 DPR1) → L 티어 + HD
        b, pg, logs, bad = open_page(pw, 1280, 720, dpr=1, mobile=False)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(150)
        hdl = pg.evaluate("__mgr.hd()")
        res = pg.evaluate("performance.getEntriesByType('resource').map(r=>r.name).filter(n=>n.indexOf('/hd/')>=0)")
        hasL = any(n.endswith('car-06-sports.webp') for n in res) and any(n.endswith('daylight-gp.webp') for n in res)
        chk('1280×720 → L 티어(1344px) 로드', hdl['L'] is True and all(hdl['rdy'].get(k) for k in keys) and hasL, [n.split('/hd/')[-1] for n in res][:6])
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[5].click()"); pg.wait_for_timeout(700)
        hsrc = pg.evaluate("__mgr.hd().heroSrc")
        chk('1280×720 차고 쇼룸 히어로 L 티어', hsrc.endswith('car-06-sports.webp'), hsrc)
        chk('1280×720 콘솔 오류 0', not errs_of(logs), errs_of(logs)[:2])
        b.close()

        # ---------- 9) selfTest 2,800/2,800
        b, pg, logs, bad = open_page(pw)
        st = pg.evaluate("__mgr.test(50)")
        chk('selfTest 2,800문항 실패 0', st.get('total')==2800 and st.get('fails')==0, {k:st.get(k) for k in ('total','fails')})
        b.close()

    srv.shutdown()
    # ---------- 10) 소스 문자열 점검
    for f in ['index.html','tester.html','sw.js','manifest.webmanifest']:
        t = (Path('/workspace/work/tmp-mr-v50/math-racing')/f).read_text(encoding='utf-8')
        chk("%s '먼지/munji' 0건" % f, ('먼지' not in t) and ('munji' not in t.lower()))
    sw = (Path('/workspace/work/tmp-mr-v50/math-racing')/'sw.js').read_text(encoding='utf-8')
    chk("sw.js CACHE=math-racing-v51 · HD M티어 12 + 후면 3 프리캐시", "CACHE = 'math-racing-v51'" in sw and sw.count('hd/bg/')==3 and sw.count('hd/cars/')==9 and sw.count('hd/rear/')==3)

    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    (ROOT/'verify_v51_results.json').write_text(json.dumps({'ok': ok==tot, 'pass':ok, 'total':tot, 'results':RES}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n==== VERIFY_V51 %d/%d PASS ====' % (ok, tot))
    for r in RES:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    sys.exit(0 if ok==tot else 1)

if __name__ == '__main__':
    main()
