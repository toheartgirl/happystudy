#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v56 — 통합 검증.
  · 버전 v56 · sw math-racing-v56 · tester 동일 빌드
  · HD 로더 35키(bg 11 · car 12 · rear 12) · 108/108 프리셋 HD 매핑(v55 회귀) · 이중 도로 0(cut 위쪽만)
  · v56 핵심(수치):
      ① 갓길 전진 모션 — pos 0 → +200 → +500 연속 3프레임 '도로 밖 좌우 갓길+소품' 영역 픽셀 차이
         (v55 베이스라인과 같은 측정으로 비교 — v55는 ~0, v56은 크게)
      ② 갓길 선명도 — 좌우 갓길 세로 그라디언트(블러 제거 확인), v55 blur 대비
      ③ 파노라마 커브 패럴랙스 — P.sky 0 → 25 (그리고 P.x 0 → 1) 에서 상단 HD 파노라마가 실제로 이동한 픽셀량(가로 상관 이동)
      ④ 속도 미세 줌 — 속도 0 → 크루즈에서 zoom 1.0 → 1.06, 파노라마 폭 증가
      ⑤ 밴드 폭 1.28 (slack ≥ 0.28W)
  · 차고/홈 히어로: 거짓 360° 배지 제거 · 실제 토글(🔄 360° 보기 ↔ ✨ HD 화보) · 색을 고르면 즉시 360° 3D · 홈 히어로 HD 화보
  · HD 후면 색조(자연 재색칠): SUV 민트 → 핑크 선택 시 리버리 계열 픽셀만 핑크로(칙칙한 자주빛 아님)
  · 타이틀: 옛 차 스프라이트 오버레이 0
  · 회귀: ?hd=0 폴백 · 오리지널 12종 스프라이트 · 콘솔 오류 0 · 404 0 · selfTest 2,800/2,800
"""
import os, sys, time, json, functools, http.server, socketserver, threading, re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v56')
LOC = Path('/workspace/work/tmp-mr-v50/math-racing')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9456'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
BASE55 = 'http://127.0.0.1:%d/happystudy/qa/math-racing-v56/v55base/' % PORT
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');}catch(e){}"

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
    RES.append({'name':name, 'ok':bool(cond), 'extra':str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | '+str(extra)[:260] if str(extra) else ''), flush=True)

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

def open_page(pw, base=BASE, bw=390, bh=844, query='', seed=SEED, dpr=2, mobile=True):
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=dpr, is_mobile=mobile, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); logs=[]; bad=[]
    pg.on('console', lambda m: logs.append(m.type+': '+m.text[:220]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
    pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
    if seed: pg.add_init_script(seed)
    pg.goto(base+query, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
    return b, pg, logs, bad

def errs_of(logs):
    return [l for l in logs if 'PAGEERROR' in l or l.startswith('error')]

def raf2(pg):
    pg.evaluate("() => new Promise(r => requestAnimationFrame(()=>requestAnimationFrame(()=>r(1))))")

# 픽셀 계측 JS (캔버스 #cv) -----------------------------------------------------
MEASURE_JS = r"""
(() => {
window.__v56 = {};
window.__v56.grab = function(){ var cv=document.getElementById('cv'), g=cv.getContext('2d'); return g.getImageData(0,0,cv.width,cv.height); };
/* 좌우 갓길(도로 밖) 영역의 프레임 차이 — 도로 반폭 aw(y)=0.8802*(y-H/2) 기준 1.18배 밖 */
window.__v56.sideDiff = function(a,b){
  var w=a.width,h=a.height,dp=w/390,d=a.data,bd=b.data,i=0,x,y;
  var Hc=h/dp, Wc=w/dp, cx=Wc/2;
  var y0=Math.round(Hc*0.52*dp), y1=Math.round(Hc*0.70*dp);
  var n=0,sum=0,big=0,rn=0,rsum=0,rbig=0;
  for(y=y0;y<y1;y++){
    var aw=0.8802*(y/dp-Hc*0.5);
    var lim=cx-(aw*1.18+3);
    i=y*w*4;
    for(x=0;x<w;x++){
      var xc=x/dp;
      var diff=(Math.abs(d[i]-bd[i])+Math.abs(d[i+1]-bd[i+1])+Math.abs(d[i+2]-bd[i+2]))/3;
      if(xc<lim||xc>Wc-lim){ n++; sum+=diff; if(diff>8) big++; }
      else if(Math.abs(xc-cx)<Wc*0.10){ rn++; rsum+=diff; if(diff>8) rbig++; }
      i+=4;
    }
  }
  return { n:n, mean:Math.round(sum/Math.max(1,n)*100)/100, frac:Math.round(big/Math.max(1,n)*1000)/1000,
           roadN:rn, roadMean:Math.round(rsum/Math.max(1,rn)*100)/100, roadFrac:Math.round(rbig/Math.max(1,rn)*1000)/1000 };
};
/* 갓길 선명도 — 좌우 갓길 영역의 세로 방향 이웃 픽셀 평균 차이(클수록 또렷·아님 흐림) */
window.__v56.crisp = function(a){
  var w=a.width,h=a.height,dp=w/390,d=a.data;
  var Hc=h/dp, Wc=w/dp, cx=Wc/2;
  var y0=Math.round(Hc*0.53*dp), y1=Math.round(Hc*0.66*dp);
  var n=0,sum=0, x,y;
  for(y=y0;y<y1;y++){
    var aw=0.8802*(y/dp-Hc*0.5);
    var lim=cx-(aw*1.18+3);
    for(x=2;x<w-2;x++){
      var xc=x/dp;
      if(!(xc<lim||xc>Wc-lim)) continue;
      var i=(y*w+x)*4, j=((y+1)*w+x)*4;
      var df=(Math.abs(d[i]-d[j])+Math.abs(d[i+1]-d[j+1])+Math.abs(d[i+2]-d[j+2]))/3;
      sum+=df; n++;
    }
  }
  return { mean:Math.round(sum/Math.max(1,n)*100)/100, n:n };
};
/* 상단 HD 파노라마 가로 이동량 — b가 a에 대해 좌우로 몇 px 밀렸는지 상관 탐색(±90 css px) */
window.__v56.panoShift = function(a,b){
  var w=a.width,h=a.height,dp=w/390,d=a.data,bd=b.data;
  var y0=Math.round(300*dp), y1=Math.round(402*dp);
  var best=0,bestE=1e18,bestS=0;
  for(var s=-90;s<=90;s++){
    var sx=s*dp, e=0, n=0;
    for(var y=y0;y<y1;y+=2){
      for(var x=Math.max(0,-sx); x<Math.min(w,w-sx); x+=2){
        var i=(y*w+x)*4, j=(y*w+(x+sx))*4;
        e+=Math.abs(d[i]-bd[j])+Math.abs(d[i+1]-bd[j+1])+Math.abs(d[i+2]-bd[j+2]);
        n++;
      }
    }
    e/=n; if(e<bestE){ bestE=e; best=s; }
  }
  /* 픽셀 밀도(표준편차) — 파노라마 영역이 실제로 사진인지 */
  var m=0,m2=0,c=0;
  for(var y2=y0;y2<y1;y2+=6) for(var x2=0;x2<w;x2+=6){ var k=(y2*w+x2)*4; var l=(d[k]+d[k+1]+d[k+2])/3; m+=l; m2+=l*l; c++; }
  m/=c; var sd=Math.sqrt(Math.max(0,m2/c-m*m));
  return { shift:best, err:Math.round(bestE*100)/100, std:Math.round(sd*10)/10 };
};
return 1;
})();
"""

def grab(pg):
    return "window.__v56.grab()"

def main():
    srv = serve()
    idx = (LOC/'index.html').read_text(encoding='utf-8')
    tst = (LOC/'tester.html').read_text(encoding='utf-8')
    sw  = (LOC/'sw.js').read_text(encoding='utf-8')
    with sync_playwright() as pw:
        # ---------- 0) 소스 불변 확인
        chk('버전 MG_VER v56 · sw CACHE math-racing-v56 · tester 동일 빌드',
            "var MG_VER='v56';" in idx and "const CACHE = 'math-racing-v56';" in sw and "var MG_VER='v56';" in tst and 'drawTitlePosterRush' in tst,
            {'idx':"var MG_VER='v56';" in idx, 'sw':"math-racing-v56" in sw, 'tst':"var MG_VER='v56';" in tst})
        chk('v56 소스: hdGround box/feather 제거 · 밴드 1.28 · 속도 줌 · hdGroundBand/hdRailSeg/hdSideProps/hdGroundLines/hdHorizonBarrier/hdRecolorSprite 존재',
            ('HD_PAN_W=1.28' in idx and 'HD_PAN_ZOOM=0.06' in idx and 'box:box' not in idx and 'out.box=' not in idx and 'out.feather=' not in idx
             and 'function hdGroundBand(' in idx and 'function hdRailSeg(' in idx and 'function hdSideProps(' in idx and 'function hdGroundLines(' in idx
             and 'function hdHorizonBarrier(' in idx and 'function hdRecolorSprite(' in idx),
            {'panw':'HD_PAN_W=1.28' in idx, 'box':'out.box=' in idx, 'feather':'out.feather=' in idx})
        chk('타이틀: 옛 차 지나가는 오버레이 제거(drawTitleCarPass/titleCarSprite 없음 · drawTitlePosterRush 호출)',
            'drawTitleCarPass' not in idx and 'titleCarSprite' not in idx and 'drawTitlePosterRush(g,W,H,t);' in idx and 'paintShowcase(TSCAR' not in idx,
            {'carPass':'drawTitleCarPass' in idx, 'poster':'drawTitlePosterRush(g,W,H,t);' in idx})

        # ---------- 1) 390 모바일 로더
        b, pg, logs, bad = open_page(pw)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        ver = pg.evaluate("__mgr.version()")
        chk('브라우저 버전 v56', ver=='v56', ver)
        chk('프리셋 108종', pg.evaluate("__mgr.presetCount()")==108, pg.evaluate("__mgr.presetCount()"))
        hd = None
        for _ in range(50):
            hd = pg.evaluate("__mgr.hd()")
            if len(hd['rdy'])>=len(HD_KEYS) and all(hd['rdy'].values()): break
            pg.wait_for_timeout(200)
        chk('HD 로더 35키(bg11·car12·rear12) 모두 로드 · 390 M 티어', all(hd['rdy'].get(k) is True for k in HD_KEYS) and len(hd['rdy'])==35 and hd['L'] is False,
            {k:hd['rdy'].get(k) for k in HD_KEYS if hd['rdy'].get(k) is not True})
        mp = pg.evaluate("__mgr.hdBgMap()")
        chk('v55 회귀 — 108/108 프리셋 HD 11종 유효 매핑', len(mp)==108 and all(m['valid'] and m['bg'] in BG_IDS for m in mp),
            {'n':len(mp), 'bad':[m['name'] for m in mp if not m['valid']][:5]})

        # ---------- 2) 홈 히어로: 기본 HD 화보(고양이·핑크 = 리버리 일치) + 토글
        hh = pg.evaluate("__mgr.hd()")
        himg = pg.evaluate("(()=>{const i=document.getElementById('hdHomeHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
        cvv = pg.evaluate("getComputedStyle(document.getElementById('gcv')).visibility")
        chk('홈 히어로 기본 = HD 화보(cat-toy-m.webp) · 🔄 360° 보기 토글 · ✨ HD 화보 배지',
            hh['homeHero'] is True and himg['src']=='hd/cars/cat-toy-m.webp' and himg['nw']>0 and himg['disp']=='block' and cvv=='hidden'
            and hh['homeTxt']=='🔄 360° 보기' and hh['homeMode']=='photo', {'hd':{k:hh.get(k) for k in ('homeHero','homeTxt','homeMode')}, 'img':himg, 'gcv':cvv})
        pg.evaluate("document.getElementById('hdHomeToggle').click()"); pg.wait_for_timeout(500)
        h2 = pg.evaluate("__mgr.hd()")
        cvv2 = pg.evaluate("[getComputedStyle(document.getElementById('gcv')).visibility, (()=>{var i=document.getElementById('hdHomeHero'); return i.getAttribute('src')||'';})()]")
        chk('홈 히어로 토글 → 360° 실시간 3D (HD 그림 숨김 · 버튼 ✨ HD 화보)',
            h2['homeHero'] is False and cvv2[0]=='visible' and cvv2[1]=='' and h2['homeTxt']=='✨ HD 화보' and h2['homeMode']=='spin', {'hd':{k:h2.get(k) for k in ('homeHero','homeTxt','homeMode')}, 'cv':cvv2})
        pg.wait_for_timeout(350)
        pg.evaluate("document.getElementById('hdHomeToggle').click()"); pg.wait_for_timeout(400)
        chk('홈 히어로 토글 복귀 → HD 화보', pg.evaluate("__mgr.hd().homeHero") is True)

        # ---------- 3) 차고: 실제 토글 + 색을 고르면 즉시 360° 3D
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(800)
        for _ in range(30):
            if pg.evaluate("[...document.querySelectorAll('#carChips .hdThumbImg')].every(i=>i.complete&&i.naturalWidth>0)"): break
            pg.wait_for_timeout(150)
        g0 = pg.evaluate("__mgr.hd()")
        chk('차고 히어로: HD 화보(cat) · 🔄 360° 보기 토글 · 거짓 360° 배지 없음',
            g0['hero'] is True and g0['heroTxt']=='🔄 360° 보기' and g0['heroMode']=='photo' and pg.evaluate("document.querySelectorAll('#gStage .spinBadge').length")==0,
            {'heroTxt':g0['heroTxt'],'mode':g0['heroMode']})
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(600)
        g1 = pg.evaluate("__mgr.hd()")
        cv2v = pg.evaluate("getComputedStyle(document.getElementById('gcv2')).visibility")
        chk('차고 토글 → 360° 3D 무대 표시 · 버튼 ✨ HD 화보', g1['hero'] is False and cv2v=='visible' and g1['heroTxt']=='✨ HD 화보' and g1['heroMode']=='spin', {'hero':g1['hero'],'cv2':cv2v,'txt':g1['heroTxt']})
        pg.wait_for_timeout(400)
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(500)
        # SUV(인덱스 4) 선택 → fitColor가 SUV 첫 색(민트=리버리)으로 맞춤 → HD 화보(민트 SUV)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[4].click()"); pg.wait_for_timeout(700)
        s0 = pg.evaluate("__mgr.hd()"); c0 = pg.evaluate("[__mgr.cfg().car,__mgr.cfg().color]")
        chk('SUV 선택 → 첫 색 민트(=리버리) · HD 화보 표시', c0==['suv','mint'] and s0['hero'] is True and s0['heroMode']=='photo', {'cfg':c0,'hero':s0['hero'],'note':s0['note']})
        # 색상 칩 '핑크' 누름 → 즉시 360° 실시간 3D + 고른 색 반영
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('핑크')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(900)
        nz = pg.evaluate("(()=>{const c=document.getElementById('gcv2'); const g=c.getContext('2d'); const d=g.getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=400) if(d[i]>0) n++; return n;})()")
        pc = pg.evaluate("__mgr.hd()"); c1 = pg.evaluate("[__mgr.cfg().car,__mgr.cfg().color]")
        chk('색상 칩(핑크) 누름 → 즉시 360° 실시간 3D + 고른 색 반영(gcv2 픽셀 존재 · 버튼 ✨ HD 화보)',
            pc['hero'] is False and pc['heroMode']=='spin' and pc['heroTxt']=='✨ HD 화보' and nz>200 and c1==['suv','pink'],
            {'nz':nz, 'cfg':c1, 'txt':pc['heroTxt']})
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS/'v56_garage_suv_pink_360.png'))
        # HD 화보로 돌아가기 → 사진 + 안내 칩(리버리 민트 · 고른 핑크 색조 변경)
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(600)
        s2 = pg.evaluate("__mgr.hd()")
        chk('HD 화보로 돌아가기 → SUV 민트 사진 + 안내 칩(리버리 민트 · 고른 핑크 색조 변경)',
            s2['hero'] is True and s2['heroMode']=='photo' and s2['heroTxt']=='🔄 360° 보기' and '리버리(민트)' in s2['note'] and '핑크' in s2['note'] and '색조' in s2['note'],
            {'hero':s2['hero'],'note':s2['note'],'txt':s2['heroTxt']})
        # 다시 다른 색(레드) 고르면 즉시 360°
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('레드')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(700)
        s3 = pg.evaluate("__mgr.hd()")
        chk('HD 화보 보는 중 다른 색(레드) 선택 → 즉시 360° 3D 전환', s3['hero'] is False and s3['heroMode']=='spin' and pg.evaluate("__mgr.cfg().color")=='red', {'hero':s3['hero'],'mode':s3['heroMode'],'color':pg.evaluate("__mgr.cfg().color")})
        # 홈에도 반영: 색 변경 후 홈 히어로는 360 (사진이 옛 색을 속이지 않음)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(500)
        h3 = pg.evaluate("__mgr.hd()")
        chk('홈 히어로도 색 변경 직후 360° 3D (고른 색 그대로) · ✨ HD 화보 버튼', h3['homeHero'] is False and h3['homeTxt']=='✨ HD 화보', {'homeHero':h3['homeHero'],'txt':h3['homeTxt']})
        # 기본(고양이·핑크)으로 복귀
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[0].click()"); pg.wait_for_timeout(600)
        c2 = pg.evaluate("[__mgr.cfg().car,__mgr.cfg().color]"); hh2 = pg.evaluate("__mgr.hd()")
        chk('고양이 선택 → 첫 색 핑크(=리버리) · HD 화보 자동', c2==['cat','pink'] and hh2['hero'] is True and hh2['heroMode']=='photo', {'cfg':c2,'hero':hh2['hero']})
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(400)
        chk('홈 히어로 HD 화보 복귀', pg.evaluate("__mgr.hd().homeHero") is True)

        # ---------- 4) 주행: 스퍼트 11연전 + HD 경기장별 갓길/파노라마
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(250)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        chk('레이스 시작', wait_phase(pg,'run',25))
        sc = pg.evaluate("__mgr.scenes()")
        tail = [s['name'] for s in sc[-13:]]
        chk('HD 스퍼트 11연전+결승', tail[-12:]==SPRINT, tail)

        def to_seg(seg, speed=0.0, sky=0.0, x=0.0, zoff=None):
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg)
            pg.evaluate("(o)=>{ __mgr.hdVars(o); }", {'speed':speed, 'sky':sky, 'x':x})
            pg.wait_for_timeout(420)
            raf2(pg)

        MIDSEG = pg.evaluate("__mgr.modes().mid.seg")
        geo_seen = {}
        for nm, bgid in SPRINT_BG:
            hit = [s for s in sc if s['name']==nm]
            seg = hit[-1]['a']+26
            to_seg(seg, 0.0, 0.0, 0.0)
            ld = pg.evaluate("window.__lastDraw"); v = pg.evaluate("window.__hdView"); hj = pg.evaluate("__mgr.hd()")
            hdd = (ld or {}).get('hd') or {}
            geo_seen[bgid] = {'hY':hj.get('hY'), 'cut':hj.get('cut'), 'crisp':hj.get('crisp'), 'view':v}
            chk('HD %s → %s: 파노라마 · 선명 갓길(crisp) · 이중 도로 0(yCut≈hor)' % (nm, bgid),
                bool(hit) and (ld or {}).get('scene')==nm and (hdd.get('a')==bgid or hdd.get('b')==bgid) and hj.get('drawn') is True
                and hj.get('crisp') is True and abs((hj.get('hY') or 0)-GEO[bgid]['hY'])<1e-6 and abs((hj.get('cut') or 0)-GEO[bgid]['cut'])<1e-6
                and v and v.get('id')==bgid and abs(v.get('yCut')-v.get('hor'))<=4.0,
                {'hd':hdd, 'yCut':v and v.get('yCut'), 'hor':v and v.get('hor'), 'crisp':hj.get('crisp')})
        chk('v53 회귀 — 모든 HD 경기장 cut ≤ 사진 도로 시작선(이중 도로 0)', all(GEO[k]['cut'] <= GEO[k]['roadStart'] and GEO[k]['cut'] >= GEO[k]['roadStart']-0.02 for k in GEO), {k:GEO[k]['cut'] for k in GEO})
        v0 = pg.evaluate("window.__hdView")
        chk('v56 밴드 폭 1.28 — 세로 390 밴드 모드에서 slack ≥ 0.28W (dw ≥ 1.28W)',
            v0['band'] is True and v0['slack'] >= 390*0.28-0.6 and v0['dw'] >= 390*1.28-0.6, {'slack':v0['slack'],'dw':v0['dw'],'zoom':v0['zoom']})

        # ---------- 5) 핵심 수치: 갓길 전진 모션 (pos 0 → +200 → +500)
        pg.evaluate(MEASURE_JS)
        sak = [s for s in sc if s['name']=='사쿠라 스프링 그랑프리'][-1]
        segS = sak['a']+26
        to_seg(segS, 0.0, 0.0, 0.0)
        z0 = segS*200
        # 페이지 안에서 3프레임 직접 캡처·계산 (pos 0 → +200 → +500)
        pg.evaluate("""(z0) => new Promise(res => {
          __mgr.hdVars({z: z0}); requestAnimationFrame(()=>requestAnimationFrame(()=>{
            const A = __v56.grab();
            __mgr.hdVars({z: z0+200}); requestAnimationFrame(()=>requestAnimationFrame(()=>{
              const B = __v56.grab();
              __mgr.hdVars({z: z0+500}); requestAnimationFrame(()=>requestAnimationFrame(()=>{
                const C = __v56.grab();
                window.__motion = { AB: __v56.sideDiff(A,B), BC: __v56.sideDiff(B,C), AC: __v56.sideDiff(A,C),
                                    crispA: __v56.crisp(A), crispB: __v56.crisp(B), crispC: __v56.crisp(C) };
                res(1);
              }));
            }));
          }));
        })""", z0)
        mo = pg.evaluate("window.__motion")
        chk('① 갓길 전진 모션(벚꽃) — pos 0→+200 프레임 좌우 갓길 픽셀 차이 큼(정지 아님)',
            mo['AB']['mean'] >= 14 and mo['AB']['frac'] >= 0.40, mo['AB'])
        chk('① 갓길 전진 모션(벚꽃) — pos +200→+500 프레임 좌우 갓길 픽셀 차이 큼',
            mo['BC']['mean'] >= 14 and mo['BC']['frac'] >= 0.40, mo['BC'])
        chk('② 갓길 선명도(벚꽃) — 좌우 갓길 세로 이웃 픽셀 평균 차이 ≥ 8 (블러 그라디언트 아님)', mo['crispA']['mean'] >= 8, mo['crispA'])
        pg.screenshot(path=str(SHOTS/'v56_motion_pos0.png'))
        pg.wait_for_timeout(50)

        # ---------- 6) 핵심 수치: 파노라마 커브(P.sky) · 조향(P.x) 패럴랙스 + 속도 줌
        def pano_at(speed=0.0, sky=0.0, x=0.0):
            pg.evaluate("(o)=>{ __mgr.hdVars(o); }", {'speed':speed, 'sky':sky, 'x':x}); pg.wait_for_timeout(140); raf2(pg)
            return pg.evaluate("window.__v56.grab()")
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", segS)
        pg.evaluate("(z)=>{ __mgr.hdVars({z:z}); }", z0); pg.wait_for_timeout(200); raf2(pg)
        pg.evaluate(MEASURE_JS)
        sh = pg.evaluate("""() => new Promise(res => {
          __mgr.hdVars({speed:0, sky:0, x:0});
          requestAnimationFrame(()=>requestAnimationFrame(()=>{
            const A = __v56.grab();
            __mgr.hdVars({sky:25});
            requestAnimationFrame(()=>requestAnimationFrame(()=>{
              const B = __v56.grab();
              __mgr.hdVars({sky:0, x:1.0});
              requestAnimationFrame(()=>requestAnimationFrame(()=>{
                const C = __v56.grab();
                __mgr.hdVars({sky:0, x:0, speed:72});
                requestAnimationFrame(()=>requestAnimationFrame(()=>{
                  const D = __v56.grab();
                  const viewD = window.__hdView;
                  res({ sky: __v56.panoShift(A,B), x: __v56.panoShift(A,C), zoom: __v56.panoShift(A,D), viewD: viewD });
                  __mgr.hdVars({sky:0, x:0, speed:0});
                }));
              }));
            }));
          }));
        })""")
        chk('③ 커브(P.sky 0→25) 상단 HD 파노라마 가로 이동 ≥ 20px (v55 공식 최대 1.95px)', abs(sh['sky']['shift']) >= 20, sh['sky'])
        chk('③ 조향(P.x 0→1.0) 상단 HD 파노라마 가로 이동 ≥ 30px', abs(sh['x']['shift']) >= 30, sh['x'])
        chk('④ 속도 미세 줌 — 속도 0에서 zoom 1.000, 크루즈에서 1.060', abs(sh['viewD']['zoom']-1.06)<0.005 and sh['viewD']['dw'] >= 390*1.28*1.059, {'zoom':sh['viewD']['zoom'],'dw':sh['viewD']['dw'],'slack':sh['viewD']['slack']})

        # ---------- 7) 후면 색조(자연 재색칠) — SUV(민트 리버리) + 핑크
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(500)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[4].click()"); pg.wait_for_timeout(600)
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('핑크')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(700)
        p_suv = pg.evaluate("__mgr.hdRearProbe('suv','#ff2e7e')")
        p_cat = pg.evaluate("__mgr.hdRearProbe('cat','#ff2e7e')")
        p_race = pg.evaluate("__mgr.hdRearProbe('race','#ef4444')")
        chk('HD 후면 재색칠(SUV 민트→핑크): 리버리 계열 픽셀만 핑크 색상(목표 색상 비율 ≥ 0.08) · 금속·타이어 중성 보존(≥ 0.20)',
            p_suv and p_suv['tint']=='#ff2e7e' and p_suv['targetHueFrac']>=0.08 and p_suv['grayFrac']>=0.20, p_suv)
        chk('HD 후면: 같은 색(고양이·핑크)은 재색칠 없음 / 다른 차(레이싱카 시안→레드)도 목표 색상 비율 확보',
            p_cat and p_cat['tint']=='#ff2e7e' and p_cat['targetHueFrac']>=0.05 and p_race and p_race['targetHueFrac']>=0.05,
            {'cat':p_cat, 'race->red':p_race})
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        # 복귀: 기본 (고양이·핑크)
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[0].click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)

        # ---------- 8) ?hd=0 폴백 (2D 경로) · 오류 0
        pg.evaluate("__mgr.setHd(false)"); pg.wait_for_timeout(500)
        hoff = pg.evaluate("__mgr.hd()")
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", segS+1)
        pg.wait_for_timeout(500); raf2(pg)
        ldOff = pg.evaluate("window.__lastDraw")
        chk('?hd=0(고전 2D) 폴백 정상 — HD 비활성·2D 경로 렌더', hoff['on'] is False and (ldOff.get('hd') is None), {'hdOn':hoff['on'],'hd':ldOff.get('hd')})
        chk('390 콘솔 오류 0 · 404 0', len(errs_of(logs))==0 and len(bad)==0, {'errs':errs_of(logs)[:3], 'bad':bad[:3]})
        b.close()

        # ---------- 9) v55 베이스라인 같은 측정 (갓길 모션·선명도·파노라마 이동)
        b55, pg55, logs55, bad55 = open_page(pw, base=BASE55)
        for _ in range(40):
            h55 = pg55.evaluate("__mgr.hd()")
            if len(h55['rdy'])>=35 and all(h55['rdy'].values()): break
            pg55.wait_for_timeout(200)
        pg55.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg55,'run',25)
        sc55 = pg55.evaluate("__mgr.scenes()")
        sak55 = [s for s in sc55 if s['name']=='사쿠라 스프링 그랑프리'][-1]
        seg55 = sak55['a']+26
        pg55.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg55)
        pg55.wait_for_timeout(500); raf2(pg55)
        pg55.evaluate(MEASURE_JS)
        pg55.evaluate("""(seg) => new Promise(res => {
          requestAnimationFrame(()=>requestAnimationFrame(()=>{
            const A = __v56.grab();
            __mgr.setZ(seg+1); requestAnimationFrame(()=>requestAnimationFrame(()=>{
              const B = __v56.grab();
              __mgr.setZ(seg+2); requestAnimationFrame(()=>requestAnimationFrame(()=>{
                const C = __v56.grab();
                window.__motion55 = { AB: __v56.sideDiff(A,B), BC: __v56.sideDiff(B,C), crispA: __v56.crisp(A) };
                res(1);
              }));
            }));
          }));
        })""", seg55)
        m55 = pg55.evaluate("window.__motion55")
        v55view = pg55.evaluate("window.__hdView || null")
        chk('v55 베이스라인(같은 측정·벚꽃): 좌우 갓길은 정지(픽셀 차이 ~0) — v56과 대비', m55['AB']['mean'] < 3 and m55['BC']['mean'] < 3 and m55['AB']['mean']*5 < mo['AB']['mean'],
            {'v55_AB':m55['AB']['mean'],'v55_BC':m55['BC']['mean'],'v56_AB':mo['AB']['mean']})
        chk('v55 베이스라인 갓길 선명도(세로 그라디언트)가 v56보다 훨씬 낮음(뿌옇) — v56/sharp 개선', m55['crispA']['mean']*1.6 < mo['crispA']['mean'], {'v55':m55['crispA']['mean'], 'v56':mo['crispA']['mean']})
        v55src = (ROOT/'v55base'/'index.html').read_text(encoding='utf-8')
        chk('v55 베이스라인 소스: 파노라마 여유 1.05 · pan 진폭 slack*0.10(최대 1.95px) · v56 훅 없음',
            ('dw=W*1.05;' in v55src and 'slackB*0.10' in v55src and 'HD_PAN_W' not in v55src and v55view is None),
            {'dw105':'dw=W*1.05;' in v55src, 'pan010':'slackB*0.10' in v55src, 'view':str(v55view)[:60]})
        chk('v55 베이스라인 콘솔 오류 0', len(errs_of(logs55))==0, errs_of(logs55)[:2])
        b55.close()

        # ---------- 10) 320×568 (밴드) · 740×360 (커버핏) · selfTest
        b2, pg2, logs2, bad2 = open_page(pw, bw=320, bh=568, query='')
        for _ in range(40):
            hd2 = pg2.evaluate("__mgr.hd()")
            if len(hd2['rdy'])>=35 and all(hd2['rdy'].values()): break
            pg2.wait_for_timeout(200)
        pg2.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg2,'run',25)
        sc320 = pg2.evaluate("__mgr.scenes()"); h320 = [s for s in sc320 if s['name']=='사쿠라 스프링 그랑프리'][-1]
        pg2.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", h320['a']+26); pg2.wait_for_timeout(450); raf2(pg2)
        v320 = pg2.evaluate("window.__hdView"); hd320 = pg2.evaluate("__mgr.hd()")
        chk('320×568 세로: 밴드 모드 · slack ≥ 0.28W · crisp', v320['band'] is True and v320['slack'] >= 320*0.28-0.6 and hd320.get('crisp') is True, {'slack':v320['slack'],'dw':v320['dw']})
        pg2.screenshot(path=str(SHOTS/'v56_320_sakura.png'))
        chk('320×568 콘솔 오류 0', len(errs_of(logs2))==0, errs_of(logs2)[:2])
        b2.close()

        b3, pg3, logs3, bad3 = open_page(pw, bw=740, bh=360, dpr=2, mobile=False)
        for _ in range(40):
            hd3 = pg3.evaluate("__mgr.hd()")
            if len(hd3['rdy'])>=35 and all(hd3['rdy'].values()): break
            pg3.wait_for_timeout(200)
        pg3.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg3,'run',25)
        sc740 = pg3.evaluate("__mgr.scenes()"); h740 = [s for s in sc740 if s['name']=='사쿠라 스프링 그랑프리'][-1]
        pg3.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", h740['a']+26); pg3.wait_for_timeout(450); raf2(pg3)
        v740 = pg3.evaluate("window.__hdView"); hd740 = pg3.evaluate("__mgr.hd()")
        chk('740×360 가로: 커버핏 모드 · dw ≥ 1.28W · crisp', v740['band'] is False and v740['dw'] >= 740*1.28-0.6 and hd740.get('crisp') is True, {'dw':v740['dw'],'band':v740['band']})
        pg3.screenshot(path=str(SHOTS/'v56_740_sakura.png'))
        chk('740×360 콘솔 오류 0', len(errs_of(logs3))==0, errs_of(logs3)[:2])
        b3.close()

        b4, pg4, logs4, bad4 = open_page(pw)
        st = pg4.evaluate("__mgr.test()")
        chk('selfTest 2,800/2,800 (fails 0)', (st.get('total')==2800 and st.get('fails')==0) if isinstance(st, dict) else False, {k:st.get(k) for k in ('total','fails','whys','mis')} if isinstance(st,dict) else st)
        b4.close()

    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    (ROOT/'verify_v56_results.json').write_text(json.dumps({'ok': ok==tot, 'pass':ok, 'total':tot, 'results':RES,
        'motion': {'v56': mo if 'mo' in dir() else None, 'v55': m55 if 'm55' in dir() else None}, 'shift': sh if 'sh' in dir() else None}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n==== VERIFY_V56 %d/%d PASS ====' % (ok, tot))
    for r in RES:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    sys.exit(0 if ok==tot else 1)

if __name__ == '__main__':
    main()
