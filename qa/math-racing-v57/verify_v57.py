#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v57 — 통합 검증.
  · 버전 v57 · sw math-racing-v57 · tester 동일 빌드
  · v57 신규:
      ① 홈 🛠️ 피트 스톱 · 🏁 연습 게임 카드 버튼(가시성·터치≥44·390×844 한 화면 수납·영상 극장 유지)
      ② 🛠️ 피트 스톱: 5테마 전환(CFG.pitTheme) · 4단계(타이어 교체→주유/배터리→윙/에어로→출발 체크) · 오답 힌트/해설 ·
         타이머 · 출발 신호 완료 카드 · 최고 기록 저장(새 키 mdr_pit_best, 기존 키 불변)
      ③ 🏁 연습 게임: 트랙 7종 선택(HD 경기장 배경 고정) · 영상 미리보기 · TIME ∞ 무제한 · 오답 힌트→해설 토스트 ·
         기록·통계·이어하기 저장 없음 · 연습 끝내기 복귀
      ④ 🎬 타이틀 라이브 영상(title-live.mp4 540×960 crf · ≤1MB · 무음 · faststart · 프리캐시 제외) + ?vid=0·로드 실패 폴백
      ⑤ 차고·홈 HD 화보 10색 리컬러 — 색을 골라도 자동 360° 전환 없음(언제나 HD 화보) · 360° 토글은 직접 누를 때만
  · v56 회귀: HD 로더 35키 · 108/108 HD 매핑 · 갓길 모션/선명도/파노라마/줌 · 영상 12편 · hd=0 폴백 · selfTest 2,800/2,800
"""
import os, sys, time, json, functools, http.server, socketserver, threading, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v57')
LOC = Path('/workspace/work/tmp-mr-v50/math-racing')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '9461'))
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
SEED = "try{localStorage.setItem('stat.racesFinished','120');localStorage.setItem('stat.totalSolved','2000');localStorage.setItem('stat.bestCombo','80');localStorage.setItem('stat.perfectRuns','5');localStorage.setItem('mdr_tut_seen','1');localStorage.setItem('cfg.pitIntro','0');localStorage.setItem('mgr_lang','ko');}catch(e){}"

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
PRAC_TRACKS = [('track-daylight','daylight-gp','데이라이트'),('track-desert','desert-stadium','사막'),('track-neon','neon-city-gp','네온 시티'),
               ('track-alpine','alpine-snow-gp','알프스'),('track-sakura','sakura-spring-gp','사쿠라'),('track-sunset','sunset-gp','노을'),
               ('track-rain','rain-night-gp','빗속 야간')]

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

def open_page(pw, base=BASE, bw=390, bh=844, query='', seed=SEED, dpr=2, mobile=True, enter=True):
    b = pw.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width':bw,'height':bh}, device_scale_factor=dpr, is_mobile=mobile, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); logs=[]; bad=[]
    pg.on('console', lambda m: logs.append(m.type+': '+m.text[:220]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
    pg.on('response', lambda r: bad.append((r.status, r.url[-70:])) if r.status>=400 else None)
    if seed: pg.add_init_script(seed)
    pg.goto(base+query, wait_until='load', timeout=60000); pg.wait_for_timeout(1000)
    if enter and pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(700)
    return b, ctx, pg, logs, bad

def errs_of(logs):
    return [l for l in logs if 'PAGEERROR' in l or l.startswith('error')]

def raf2(pg):
    pg.evaluate("() => new Promise(r => requestAnimationFrame(()=>requestAnimationFrame(()=>r(1))))")

MEASURE_JS = r"""
(() => {
window.__v56 = {};
window.__v56.grab = function(){ var cv=document.getElementById('cv'), g=cv.getContext('2d'); return g.getImageData(0,0,cv.width,cv.height); };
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
  var m=0,m2=0,c=0;
  for(var y2=y0;y2<y1;y2+=6) for(var x2=0;x2<w;x2+=6){ var k=(y2*w+x2)*4; var l=(d[k]+d[k+1]+d[k+2])/3; m+=l; m2+=l*l; c++; }
  m/=c; var sd=Math.sqrt(Math.max(0,m2/c-m*m));
  return { shift:best, err:Math.round(bestE*100)/100, std:Math.round(sd*10)/10 };
};
return 1;
})();
"""

def main():
    srv = serve()
    idx = (LOC/'index.html').read_text(encoding='utf-8')
    tst = (LOC/'tester.html').read_text(encoding='utf-8')
    sw  = (LOC/'sw.js').read_text(encoding='utf-8')
    with sync_playwright() as pw:
        # ---------- 0) 소스·버전
        chk('버전 MG_VER v57 · sw CACHE math-racing-v57 · tester 동일 빌드',
            "var MG_VER='v57';" in idx and "const CACHE = 'math-racing-v57';" in sw and "var MG_VER='v57';" in tst and 'function pitTap(' in tst and 'function startPractice(' in tst,
            {'idx':"var MG_VER='v57';" in idx, 'sw':"math-racing-v57" in sw, 'tst':"var MG_VER='v57';" in tst})
        chk('v57 소스: 피트 스톱·연습 게임·타이틀 라이브 영상·HD 화보 리컬러 함수 존재',
            all(k in idx for k in ['function pitOpen(', 'function pitFinish(', 'PIT_STAGES=[', 'function startPractice(', 'PRAC_TRACKS=[', 'function pracToastShow(', 'id="tsVid"', 'function initTitleVideo(', 'function hdHeroRecolorUrl(', 'HD_HERO_PAINT={', 'function hdHeroPhotoSrc(']),
            {})
        chk('v57 소스: 색 선택 자동 360 전환 제거(hdV56PickColor가 HD.view.hero=false 를 더 이상 세우지 않음)',
            "HD.view.hero=false" not in idx and "HD.view.home=false" not in idx and "hdV56PickColor(){ HD.view.init=true; HD.view.home=false" not in idx,
            {'heroFalse':'HD.view.hero=false' in idx})
        import re as _re
        _blk = sw[sw.index('const ASSETS = ['): sw.index('];', sw.index('const ASSETS = ['))]
        _ents = _re.findall(r"BASE\s*\+\s*'[^']*'|^\s*BASE,", _blk, _re.M)
        chk('v57 소스: SW 프리캐시에 title-live.mp4 없음(영상 런타임 스트리밍 유지) · precache 64개 유지',
            'hd/videos/' not in _blk and len(_ents) == 64 and "url.pathname.indexOf(BASE + 'hd/videos/') === 0 && /\\.mp4$/i" in sw,
            {'count': len(_ents), 'blkVideos':'hd/videos/' in _blk})
        # 타이틀 영상 파일 규격
        tlv = LOC/'hd/videos/title-live.mp4'
        okf = tlv.exists(); sz = tlv.stat().st_size if okf else 0
        pr = {}
        if okf:
            try:
                pr = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,pix_fmt','-of','json',str(tlv)]).decode())
            except Exception as e:
                pr = {'err':str(e)}
        vs = [s for s in pr.get('streams',[]) if s.get('codec_type')=='video']
        au = [s for s in pr.get('streams',[]) if s.get('codec_type')=='audio']
        headb = tlv.read_bytes()[:4096] if okf else b''
        chk('타이틀 라이브 영상 파일: hd/videos/title-live.mp4 · 540×960 H.264 yuv420p · 무음 · 5s · crf 경량(≤1MB) · faststart(moov 먼저)',
            okf and sz <= 1_000_000 and len(vs)==1 and vs[0].get('width')==540 and vs[0].get('height')==960 and vs[0].get('pix_fmt')=='yuv420p'
            and len(au)==0 and 4.5 <= float(pr.get('format',{}).get('duration',0)) <= 5.6 and (b'moov' in headb and (b'mdat' not in headb or headb.index(b'moov') < headb.index(b'mdat'))),
            {'size':sz, 'v':vs, 'audio':len(au), 'dur':pr.get('format',{}).get('duration')})

        # ---------- 1) 타이틀 라이브 영상 (입장 전)
        b0, ctx0, pg0, logs0, bad0 = open_page(pw, enter=False)
        pg0.wait_for_timeout(2600)
        tv = pg0.evaluate("__mgr.tsVideo()")
        chk('타이틀 <video>: src title-live.mp4 · muted·loop·playsinline · autoplay 재생 중(on·ok·ct>0) · poster=title-circuit.webp · img 폴백 유지',
            tv.get('exists') and tv.get('src')=='hd/videos/title-live.mp4' and tv.get('display')=='block' and tv.get('on') is True and tv.get('ok') is True
            and tv.get('rs',0)>=2 and tv.get('ct',0)>0.1 and tv.get('paused') is False and tv.get('muted') is True and tv.get('loop') is True
            and tv.get('poster')=='title-circuit.webp' and tv.get('img')=='title-circuit.webp' and tv.get('imgOk') is True, tv)
        pg0.screenshot(path=str(SHOTS/'v57_title_live_390.png'))
        chk('타이틀 콘솔 오류 0', len(errs_of(logs0))==0 and len(bad0)==0, {'e':errs_of(logs0)[:2], 'b':bad0[:2]})
        b0.close()

        # ?vid=0 → 포스터 폴백
        b1, ctx1, pg1, logs1, bad1 = open_page(pw, query='?vid=0', enter=False)
        pg1.wait_for_timeout(1500)
        tv0 = pg1.evaluate("__mgr.tsVideo()")
        chk('?vid=0 → 타이틀 라이브 영상 끔(src 없음·display none·on false) · title-circuit.webp 포스터 폴백(imgOk)',
            tv0.get('on') is False and tv0.get('display')=='none' and (tv0.get('src') or '')=='' and tv0.get('poster')=='title-circuit.webp' and tv0.get('imgOk') is True, tv0)
        pg1.screenshot(path=str(SHOTS/'v57_title_fallback_390.png'))
        b1.close()

        # 로드 실패(차단) → 자동 폴백
        b1r = pw.chromium.launch(args=ARGS)
        c1r = b1r.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        p1r = c1r.new_page()
        p1r.route('**/title-live.mp4', lambda r: r.abort())
        p1r.add_init_script(SEED)
        p1r.goto(BASE, wait_until='load', timeout=60000); p1r.wait_for_timeout(2500)
        tvr = p1r.evaluate("__mgr.tsVideo()")
        chk('타이틀 영상 로드 실패(차단) → 자동으로 title-circuit.webp 포스터 폴백(display none · on false · imgOk)',
            tvr.get('on') is False and tvr.get('display')=='none' and tvr.get('imgOk') is True, tvr)
        b1r.close()

        # ---------- 2) 390×844: 홈 버튼 2종 · 한 화면 수납 · HD 로더
        b, ctx, pg, logs, bad = open_page(pw)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        ver = pg.evaluate("__mgr.version()")
        chk('브라우저 버전 v57', ver=='v57', ver)
        hm = pg.evaluate("""()=>{const g=id=>{const e=document.getElementById(id); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {l:Math.round(r.left),r:Math.round(r.right),t:Math.round(r.top),b:Math.round(r.bottom),w:Math.round(r.width),h:Math.round(r.height),disp:cs.display,vis:cs.visibility,txt:e.innerText.replace(/\\s+/g,' ').trim()};};
          const h=document.getElementById('home'); return {pit:g('pitBtn'), prac:g('pracBtn'), th:g('theatreBtn'), start:g('startBtn'),
            fit:{sh:h.scrollHeight,ch:h.clientHeight,sw:h.scrollWidth,cw:h.clientWidth,dh:document.documentElement.scrollHeight,ih:innerHeight}};}""")
        pt_, pr_, th_, st_, fit_ = hm['pit'], hm['prac'], hm['th'], hm['start'], hm['fit']
        chk('홈 🛠️ 피트 스톱 · 🏁 연습 게임 버튼 가시(한 줄 2열 · 레이스 시작 아래) · 터치 ≥44px · 명확한 글자 라벨',
            pt_ and pr_ and pt_['w']>=44 and pt_['h']>=44 and pr_['w']>=44 and pr_['h']>=44 and pt_['w']>100 and pr_['w']>100
            and '피트 스톱' in pt_['txt'] and '연습 게임' in pr_['txt'] and abs(pt_['t']-pr_['t'])<=2 and pr_['l']>pt_['l'] and pt_['t']>=st_['b']-1 and pt_['r']<=pr_['l'],
            {'pit':pt_, 'prac':pr_, 'start':st_})
        chk('홈 영상 극장 버튼 유지(🎬 영상 극장 · 피트 5 · 트랙 7) · 터치 ≥44', th_ and '영상 극장' in th_['txt'] and th_['h']>=44 and th_['w']>=44, th_)
        chk('390×844 홈 한 화면 수납(scrollHeight ≤ clientHeight · 가로 넘침 0)', fit_['sh']<=fit_['ch']+0.5 and fit_['sw']<=fit_['cw'] and fit_['dh']<=fit_['ih']+0.5, fit_)
        pg.screenshot(path=str(SHOTS/'v57_home_390.png'))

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

        # ---------- 5) 🛠️ 피트 스톱
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='mid'; c.speed='mid'; c.course='50'; }")
        pg.evaluate("document.getElementById('pitBtn').click()"); pg.wait_for_timeout(1300)
        p1 = pg.evaluate("__mgr.pit()")
        chk('피트 스톱 열림: 4단계 정비(타이어 교체·주유/배터리·윙/에어로 조정·출발 체크) · 5테마 칩 · 문제·보기3 · 타이머 동작 · HD 배경(포스터/영상)',
            p1['on'] is True and p1['stage']==0 and p1['done'] is False and len(p1['stages'])==4 and p1['stages'][0]=='on' and all(st=='' for st in p1['stages'][1:])
            and [t['txt'] for t in p1['themes']]==['화이트','레드 카본','홀로그램','주간 패독','네온 사이버'] and sum(1 for t in p1['themes'] if t['on'])==1
            and len(p1['choices'])==3 and p1['expr'].strip()!='' and p1['cur'] is not None and float(p1['time'].replace('s','')) > 0.3
            and p1['posterOk'] is True and 'pit-' in p1['poster'] and (p1['vidSrc'].endswith('.mp4') and p1['vidPaused'] is False),
            {'on':p1['on'],'stages':p1['stages'],'themes':[t['txt'] for t in p1['themes']],'expr':p1['expr'],'time':p1['time'],'poster':p1['poster'],'vid':p1['vidSrc'][-24:],'paused':p1['vidPaused']})
        chk('피트 스톱 현재 단원 = 홈에서 고른 단원·난이도(+, 보통)', '1단계' in p1['step'] and '타이어 교체' in p1['step'] and p1['cur']['kind'] in ('add','mix') and p1['cur']['level']=='mid', {'step':p1['step'],'kind':p1['cur']['kind'],'level':p1['cur']['level']})
        pg.screenshot(path=str(SHOTS/'v57_pit_stage1_390.png'))

        # 테마 전환 5종 (CFG.pitTheme 저장)
        ths = pg.evaluate("[...document.querySelectorAll('#pitThemes .pgTh')].map(b=>b.getAttribute('data-pth'))")
        seen_th = []
        for tid in ths:
            pg.evaluate("(id)=>document.querySelector('#pitThemes .pgTh[data-pth=\"'+id+'\"]').click()", tid); pg.wait_for_timeout(450)
            pi = pg.evaluate("__mgr.pit()")
            seen_th.append((tid, pi['theme'], pi['cfgTheme'], pi['poster'], pi['on']))
        _ls_theme = pg.evaluate("localStorage.getItem('cfg.pitTheme')")
        _c1 = all(t==x[0] for t,x in zip(ths,seen_th)) and len(seen_th)==5
        _c2 = all(x[1]==x[0] and x[2]==x[0] and ('pit-'+x[0].split('-',1)[1]) in x[3] and x[4] for x in seen_th)
        _c3 = seen_th[-1][3].startswith('hd/videos/pit-')
        _c4 = (_ls_theme==ths[-1])
        chk('피트 테마 5종 전환: 고른 테마가 CFG.pitTheme(cfg.pitTheme)에 저장 · 배경 포스터/영상 교체 · 화면 유지',
            _c1 and _c2 and _c3 and _c4,
            {'c':[_c1,_c2,_c3,_c4], 'ths':ths, 'seen':seen_th, 'ls':_ls_theme})
        pg.evaluate("()=>document.querySelector('#pitThemes .pgTh[data-pth=\"pit-holo\"]').click()"); pg.wait_for_timeout(700)
        pg.screenshot(path=str(SHOTS/'v57_pit_theme_holo_390.png'))

        # 기록 키 스냅샷 → 오답 → 4단계 완주 → 최고 기록 저장
        before_ls = pg.evaluate("(()=>{var o={}; for(var i=0;i<localStorage.length;i++){ var k=localStorage.key(i); if(k!=='mdr_pit_best') o[k]=localStorage.getItem(k); } return o;})()")
        w = pg.evaluate("__mgr.pitWrong()"); pg.wait_for_timeout(420)
        pw1 = pg.evaluate("__mgr.pit()")
        chk('피트 스톱 오답: 고른 오답 잠금(✕) · 힌트(오개념)+해설 토스트 표시 · 단계 유지',
            w>=0 and pw1['wrongs']==1 and pw1['stage']==0 and pw1['toastOn'] is True and '🎯' in pw1['toast'] and '💡' in pw1['toast'] and 'cxlock' in pw1['choices'][w]['cls'] and pw1['choices'][w]['dis'] is True,
            {'w':w,'toast':pw1['toast'][:90],'cls':pw1['choices'][w]['cls']})
        pg.screenshot(path=str(SHOTS/'v57_pit_wrong_390.png'))
        okc = []
        for i in range(4):
            pg.wait_for_timeout(980)
            okc.append(pg.evaluate("__mgr.pitCorrect()")); pg.wait_for_timeout(260)
            if i<3:
                pi = pg.evaluate("__mgr.pit()")
                okc.append(pi['stage']==i+1 and pi['gauge']==('%d%%'%((i+1)*25)) and pi['stages'][i]=='done' and pi['toastOn'] and '✔' in pi['toast'])
                pg.wait_for_timeout(720) if False else None
        pg.wait_for_timeout(1200)
        pf = pg.evaluate("__mgr.pit()")
        best1 = pf['best'] or {}
        chk('피트 스톱 4단계 완주: 게이지 25→50→75→100% · 각 단계 ✓ · 출발 신호 완료 카드 + 정비 시간(초) + 최고 기록 저장',
            all(bool(x) for x in okc) and pf['doneOn'] is True and pf['doneT']=='출발 신호!' and float(pf['doneTime'])>0 and '최고 피트 기록' in pf['doneBest']
            and pf['gauge']=='100%' and all(s=='done' for s in pf['stages']) and best1.get('ms',0)>0 and best1.get('theme')=='pit-holo' and best1.get('wrongs')==1,
            {'okc':okc,'doneT':pf['doneT'],'t':pf['doneTime'],'best':pf['doneBest'],'gauge':pf['gauge'],'stages':pf['stages'],'meta':pf['doneMeta'],'bestObj':best1})
        chk('피트 최고 기록 = 새 localStorage 키 mdr_pit_best (JSON ms/theme/wrongs) · 타이머 정지',
            pg.evaluate("!!localStorage.getItem('mdr_pit_best')") and json.loads(pg.evaluate("localStorage.getItem('mdr_pit_best')")).get('ms',0)>0, pf['best'])
        ms_a = pg.evaluate("__mgr.pit().ms"); pg.wait_for_timeout(600); ms_b = pg.evaluate("__mgr.pit().ms")
        chk('피트 스톱 완료 후 타이머 정지(ms 불변)', ms_a==ms_b, {'a':ms_a,'b':ms_b})
        after_ls = pg.evaluate("(()=>{var o={}; for(var i=0;i<localStorage.length;i++){ var k=localStorage.key(i); if(k!=='mdr_pit_best') o[k]=localStorage.getItem(k); } return o;})()")
        diffk = [k for k in set(list(before_ls.keys())+list(after_ls.keys())) if before_ls.get(k)!=after_ls.get(k)]
        chk('피트 스톱이 기존 localStorage 키를 건드리지 않음(새 키 mdr_pit_best만 추가) · 변경 키 0', len(diffk)==0, {'changed':diffk})
        pg.screenshot(path=str(SHOTS/'v57_pit_done_390.png'))

        # 다시 도전 → 기록 유지(더 느리면 갱신 안 됨)
        pg.evaluate("document.getElementById('pitAgain').click()"); pg.wait_for_timeout(900)
        p2 = pg.evaluate("__mgr.pit()")
        chk('피트 다시 도전: 1단계로 리셋(0 / 4) · 최고 기록 칩 유지 · 완료 카드 닫힘', p2['on'] is True and p2['stage']==0 and p2['done'] is False and p2['doneOn'] is False and p2['gauge']=='0%' and p2['best'] is not None and p2['best']['ms']==best1.get('ms'), {'stage':p2['stage'],'gauge':p2['gauge'],'bestTxt':p2['bestTxt']})
        pg.evaluate("document.getElementById('pitClose').click()"); pg.wait_for_timeout(500)
        p3 = pg.evaluate("__mgr.pit()")
        chk('피트 스톱 닫기 → 홈 복귀(오버레이 꺼짐 · 홈 화면)', p3['on'] is False and pg.evaluate("document.body.getAttribute('data-screen')")=='home', {'on':p3['on']})

        # ---------- 6) 🏁 연습 게임
        pg.evaluate("document.getElementById('pracBtn').click()"); pg.wait_for_timeout(950)
        ps = pg.evaluate("__mgr.pracSheet()")
        chk('연습 게임 시트: 트랙 7종(데이라이트·사막·네온 시티·알프스·사쿠라·노을·빗속 야간) 포스터 + 이름 · 현재 단원 표시 · 영상 버튼',
            ps['open'] is True and ps['count']==7 and [c['name'] for c in ps['cards']]==['데이라이트','사막','네온 시티','알프스','사쿠라','노을','빗속 야간']
            and all(c['imgOk'] and c['img'].startswith('hd/videos/track-') and c['prevTxt']=='🎬 영상' for c in ps['cards']) and '연습 단원' in ps['now'],
            {'n':ps['count'],'names':[c['name'] for c in ps['cards']],'now':ps['now']})
        pg.screenshot(path=str(SHOTS/'v57_prac_tracks_390.png'))
        # 영상 미리보기 → 트랙 영상 플레이어
        pg.evaluate("document.querySelector('#pracList .vPrev').click()"); pg.wait_for_timeout(1700)
        pl = pg.evaluate("__mgr.player()")
        chk('연습 트랙 영상 미리보기: track-daylight.mp4 플레이어 재생 · 목록 7편 · 닫기',
            pl['open'] is True and pl['id']=='track-daylight' and 'hd/videos/track-daylight.mp4' in pl['src'] and pl['n']==7 and pl['readyState']>=2 and pl['paused'] is False, {k:pl[k] for k in ('open','id','src','n','readyState','paused')})
        pg.evaluate("document.getElementById('vpClose').click()"); pg.wait_for_timeout(350)
        pg.evaluate("document.getElementById('pracClose').click()"); pg.wait_for_timeout(350)

        # 7개 트랙 각각 시작 → HD 배경 고정 · TIME ∞ · 연습 끝내기 → 복귀
        t_ok = []; t_bad = []
        for tid, bg, ko in PRAC_TRACKS:
            pg.evaluate("(id)=>__mgr.pracStart(id)", tid)
            wr = wait_phase(pg,'run',25); pg.wait_for_timeout(420); raf2(pg)
            pr = pg.evaluate("__mgr.prac()"); stt = pg.evaluate("__mgr.state()")
            hv = pr['hdView']; sky = pr['hdSky'] or {}
            okT = (wr and pr['on'] and pr['track']==tid and pr['bg']==bg and hv==bg and sky.get('a')==bg and sky.get('b')==bg and pr['bgOverride']==bg
                   and pr['timeLab']=='시간 ∞' and pr['endShown'] is True and pr['endTxt']=='연습 끝내기' and ko in pr['scene'] and '연습' in pr['scene']
                   and stt['course']=='50' and stt['phase']=='run')
            t_ok.append(okT)
            if not okT: t_bad.append((tid, wr, pr, stt))
            if tid=='track-sakura':
                pg.wait_for_timeout(500)
                pg.screenshot(path=str(SHOTS/'v57_prac_run_sakura_390.png'))
            pg.evaluate("document.getElementById('pracEnd').click()"); pg.wait_for_timeout(520)
            pr2 = pg.evaluate("__mgr.prac()"); scr2 = pg.evaluate("document.body.getAttribute('data-screen')")
            okT2 = (scr2=='home' and pr2['on'] is False and pg.evaluate("document.body.classList.contains('prac')") is False)
            if not okT2: t_bad.append(('end', tid, scr2, pr2['on']))
        chk('연습 트랙 7종 각각 시작: HD 배경이 고른 트랙 경기장으로 고정(a=b=bg) · 장면 이름 "🏁 연습 · 트랙" · TIME ∞ · 연습 끝내기 버튼 · 코스 설정(50) 불변',
            len(t_ok)==7 and all(t_ok), {'ok':t_ok, 'bad':t_bad[:2]})
        chk('연습 끝내기 → 홈 복귀 · 연습 모드 해제(7회 모두)', not t_bad, {'bad':t_bad[:3]})

        # 연습 오답 힌트→해설 토스트 · 벌점/기록/통계/저장 없음
        solved_before = pg.evaluate("localStorage.getItem('stat.totalSolved')")
        keys_before = pg.evaluate("Object.keys(localStorage).sort()")
        pg.evaluate("()=>__mgr.pracStart('track-daylight')"); wait_phase(pg,'run',25); pg.wait_for_timeout(500)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(480)
        t1 = pg.evaluate("__mgr.pracToast()"); st1 = pg.evaluate("__mgr.state()"); cur1 = pg.evaluate("__mgr.cur()")
        chk('연습 오답 → 즉시 힌트(오개념) 토스트 + 0.36초 뒤 해설 토스트 차례 표시 · 벌점 0(pen 불변)',
            t1['on'] is True and '힌트' in t1['l1'] and '고른 이유' in t1['l1'] and t1['l2in'] is True and '해설' in t1['l2']
            and st1['pen']==0 and st1['wrongs']==1 and (cur1['why'] or cur1['whyEn'])[:8] in t1['l2'],
            {'toast':t1, 'pen':st1['pen'], 'wrongs':st1['wrongs']})
        pg.screenshot(path=str(SHOTS/'v57_prac_wrong_toast_390.png'))
        pg.wait_for_timeout(2100)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(650)
        st2 = pg.evaluate("__mgr.state()"); pr_after = pg.evaluate("__mgr.prac()")
        chk('연습 정답: 통과 게이트 증가 · 토스트 닫힘 · 통계(stat.totalSolved) 불변 · 기록/오답노트/이어하기 저장 없음',
            st2['passed']>=1 and pr_after['toastOn'] is False and pg.evaluate("localStorage.getItem('stat.totalSolved')")==solved_before
            and pg.evaluate("localStorage.getItem('mdr.run.v34')") is None and pg.evaluate("__mgr.saved()") is None
            and pg.evaluate("localStorage.getItem('race.unitStats')") is None and pg.evaluate("localStorage.getItem('race.lastWrong')") is None
            and sorted(pg.evaluate("Object.keys(localStorage).sort()"))==sorted(keys_before),
            {'passed':st2['passed'], 'toastOn':pr_after['toastOn'], 'solved':pg.evaluate("localStorage.getItem('stat.totalSolved')")})
        chk('연습 주행 HUD: 시간 ∞ 라벨 · 경과 시간 카운트업(제한 없음) · 연속/일시정지(∞) · 연습 끝내기 표시',
            pr_after['timeLab']=='시간 ∞' and pr_after['timeTxt']!='' and pr_after['endShown'] is True and pg.evaluate("getComputedStyle(document.getElementById('hBonus')).display")=='none'
            and '∞' in pg.evaluate("document.getElementById('pauseN').textContent"),
            {'lab':pr_after['timeLab'],'t':pr_after['timeTxt'],'pauseN':pg.evaluate("document.getElementById('pauseN').textContent")})
        pg.screenshot(path=str(SHOTS/'v57_prac_run_daylight_390.png'))
        pg.evaluate("__mgr.pracEnd()"); pg.wait_for_timeout(500)
        chk('연습 종료 후 홈 · 연습 상태 해제', pg.evaluate("document.body.getAttribute('data-screen')")=='home' and pg.evaluate("__mgr.prac().on") is False, {})
        chk('390 콘솔 오류 0 · 404 0', len(errs_of(logs))==0 and len(bad)==0, {'errs':errs_of(logs)[:3], 'bad':bad[:3]})

        # ---------- 3) 차고·홈 HD 화보 리컬러 (v57 신규 + v56 토글 회귀)
        hh = pg.evaluate("__mgr.hd()")
        himg = pg.evaluate("(()=>{const i=document.getElementById('hdHomeHero'); return {src:i.getAttribute('src')||'', nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
        cvv = pg.evaluate("getComputedStyle(document.getElementById('gcv')).visibility")
        chk('홈 히어로 기본 = HD 화보(cat-toy-m.webp) · 🔄 360° 보기 토글 · ✨ HD 화보 배지',
            hh['homeHero'] is True and himg['src']=='hd/cars/cat-toy-m.webp' and himg['nw']>0 and himg['disp']=='block' and cvv=='hidden'
            and hh['homeTxt']=='🔄 360° 보기' and hh['homeMode']=='photo', {'hd':{k:hh.get(k) for k in ('homeHero','homeTxt','homeMode')}, 'img':himg})
        pg.evaluate("document.getElementById('hdHomeToggle').click()"); pg.wait_for_timeout(500)
        h2 = pg.evaluate("__mgr.hd()")
        cvv2 = pg.evaluate("[getComputedStyle(document.getElementById('gcv')).visibility, (()=>{var i=document.getElementById('hdHomeHero'); return i.getAttribute('src')||'';})()]")
        chk('홈 히어로 토글(직접 누름) → 360° 실시간 3D (HD 그림 숨김 · 버튼 ✨ HD 화보)',
            h2['homeHero'] is False and cvv2[0]=='visible' and cvv2[1]=='' and h2['homeTxt']=='✨ HD 화보' and h2['homeMode']=='spin', {'hd':{k:h2.get(k) for k in ('homeHero','homeTxt','homeMode')}})
        pg.wait_for_timeout(350)
        pg.evaluate("document.getElementById('hdHomeToggle').click()"); pg.wait_for_timeout(400)
        chk('홈 히어로 토글 복귀 → HD 화보', pg.evaluate("__mgr.hd().homeHero") is True)

        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900)
        for _ in range(30):
            if pg.evaluate("[...document.querySelectorAll('#carChips .hdThumbImg')].every(i=>i.complete&&i.naturalWidth>0)"): break
            pg.wait_for_timeout(150)
        g0 = pg.evaluate("__mgr.hd()")
        chk('차고 히어로: HD 화보(cat) · 🔄 360° 보기 토글 · 거짓 360° 배지 없음',
            g0['hero'] is True and g0['heroTxt']=='🔄 360° 보기' and g0['heroMode']=='photo' and pg.evaluate("document.querySelectorAll('#gStage .spinBadge').length")==0,
            {'heroTxt':g0['heroTxt'],'mode':g0['heroMode']})
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(650)
        g1 = pg.evaluate("__mgr.hd()")
        cv2v = pg.evaluate("getComputedStyle(document.getElementById('gcv2')).visibility")
        chk('차고 토글 → 360° 3D 무대 표시 · 버튼 ✨ HD 화보', g1['hero'] is False and cv2v=='visible' and g1['heroTxt']=='✨ HD 화보' and g1['heroMode']=='spin', {'hero':g1['hero'],'cv2':cv2v})
        pg.wait_for_timeout(400)
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(550)
        # SUV(4) → 첫 색 민트(=리버리) → 원본 HD 화보
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[4].click()"); pg.wait_for_timeout(750)
        s0 = pg.evaluate("__mgr.hd()"); c0 = pg.evaluate("[__mgr.cfg().car,__mgr.cfg().color]")
        chk('SUV 선택 → 첫 색 민트(=리버리) · 원본 HD 화보(car-03-suv-m.webp)',
            c0==['suv','mint'] and s0['hero'] is True and s0['heroMode']=='photo' and s0['heroData'] is False and s0['heroSrc']=='hd/cars/car-03-suv-m.webp', {'cfg':c0,'heroSrc':s0['heroSrc'],'note':s0['note']})
        # 색상 칩 '핑크' → v57: 자동 360 전환 없음! HD 화보 유지 + 사진 리컬러
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('핑크')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(900)
        prb = pg.evaluate("__mgr.hdHeroProbe('suv','pink')")
        pc = pg.evaluate("__mgr.hd()"); c1 = pg.evaluate("[__mgr.cfg().car,__mgr.cfg().color]")
        nz = pg.evaluate("(()=>{const c=document.getElementById('gcv2'); const g=c.getContext('2d'); const d=g.getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=400) if(d[i]>0) n++; return n;})()")
        chk('SUV + 핑크: 자동 360°로 튀지 않고 HD 화보 유지(hero·photo) · 사진 속 차체를 핑크로 리컬러(data URL·픽셀 변경) · 360 캔버스는 계속 숨김',
            pc['hero'] is True and pc['heroMode']=='photo' and pc['heroTxt']=='🔄 360° 보기' and pc['heroData'] is True and c1==['suv','pink']
            and prb.get('data') is True and prb.get('isLivery') is False and (prb.get('stat') or {}).get('pickedFrac',0) >= 0.02 and (prb.get('stat') or {}).get('len',0) > 20000
            and pg.evaluate("getComputedStyle(document.getElementById('gcv2')).visibility")=='hidden',
            {'cfg':c1, 'hero':pc['hero'], 'mode':pc['heroMode'], 'stat':prb.get('stat'), 'cv2':pg.evaluate("getComputedStyle(document.getElementById('gcv2')).visibility"), 'nz':nz})
        pg.screenshot(path=str(SHOTS/'v57_garage_suv_pink_390.png'))
        chk('SUV + 핑크 안내 칩(리버리 민트 · 고른 핑크 색조 변경) 유지', '리버리(민트)' in pc['note'] and '핑크' in pc['note'] and '색조' in pc['note'], pc['note'])
        # HD 화보 보는 중 다른 색(레드) → 여전히 HD 화보 리컬러
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('레드')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(800)
        s3 = pg.evaluate("__mgr.hd()"); p3 = pg.evaluate("__mgr.hdHeroProbe('suv','red')")
        chk('HD 화보 중 다른 색(레드) → HD 화보 유지 + 레드 리컬러(자동 360 없음)', s3['hero'] is True and s3['heroMode']=='photo' and s3['heroData'] is True and pg.evaluate("__mgr.cfg().color")=='red'
            and p3.get('data') is True and 'suv|red' in (p3.get('cacheKeys') or []) and 'suv|pink' in (p3.get('cacheKeys') or []) and (p3.get('stat') or {}).get('len')!=(prb.get('stat') or {}).get('len'), {'hero':s3['hero'],'data':s3['heroData'],'keys':p3.get('cacheKeys')})
        # 360° 보기 중 색 선택 → 보던 화면(360°) 유지
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(600)
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('시안')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(700)
        s4 = pg.evaluate("__mgr.hd()")
        chk('사용자가 360° 보기를 켠 상태에서 색을 고르면 그대로 360° 유지(토글만 사용자 의지로)', s4['hero'] is False and s4['heroMode']=='spin' and pg.evaluate("__mgr.cfg().color")=='cyan', {'hero':s4['hero'],'mode':s4['heroMode']})
        pg.evaluate("document.getElementById('hdToggleBtn').click()"); pg.wait_for_timeout(600)
        s5 = pg.evaluate("__mgr.hd()")
        chk('✈️ HD 화보 복귀 → SUV 시안 리컬러 화보', s5['hero'] is True and s5['heroMode']=='photo' and s5['heroData'] is True, {'hero':s5['hero'],'data':s5['heroData']})
        # 트럭(3) + 오렌지 → HD 몬스터 픽업 오렌지 (대표 스크린샷)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[3].click()"); pg.wait_for_timeout(700)
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('오렌지')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(950)
        trh = pg.evaluate("__mgr.hd()"); trp = pg.evaluate("__mgr.hdHeroProbe('truck','orange')"); tc = pg.evaluate("[__mgr.cfg().car,__mgr.cfg().color]")
        chk('트럭 + 오렌지: HD 몬스터 픽업 화보 유지 + 차체 오렌지 리컬러(각진 저폴리 360 아님 · hero photo · data URL)',
            tc==['truck','orange'] and trh['hero'] is True and trh['heroMode']=='photo' and trh['heroData'] is True and trp.get('data') is True
            and (trp.get('stat') or {}).get('pickedFrac',0) >= 0.04 and pg.evaluate("getComputedStyle(document.getElementById('gcv2')).visibility")=='hidden',
            {'cfg':tc, 'hero':trh['hero'], 'stat':trp.get('stat')})
        pg.screenshot(path=str(SHOTS/'v57_garage_truck_orange_390.png'))
        # 홈 히어로에도 트럭+오렌지 리컬러 반영
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(700)
        h3 = pg.evaluate("__mgr.hd()"); himg3 = pg.evaluate("(()=>{const i=document.getElementById('hdHomeHero'); return {src:(i.getAttribute('src')||'').slice(0,40), nw:i.naturalWidth, disp:getComputedStyle(i).display};})()")
        chk('홈 히어로도 트럭+오렌지 HD 리컬러 화보(photo·data URL·표시) · 360 캔버스 숨김',
            h3['homeHero'] is True and h3['homeMode']=='photo' and h3['heroData'] is True and himg3['src'].startswith('data:image/jpeg') and himg3['nw']>0 and himg3['disp']=='block' and pg.evaluate("getComputedStyle(document.getElementById('gcv')).visibility")=='hidden',
            {'homeHero':h3['homeHero'], 'img':himg3})
        pg.screenshot(path=str(SHOTS/'v57_home_truck_orange_390.png'))
        # 기본(고양이·핑크) 복귀 → 원본 화보
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(700)
        pg.evaluate("document.querySelectorAll('#carChips .chip.car')[0].click()"); pg.wait_for_timeout(650)
        pg.evaluate("""() => { var bs=[...document.querySelectorAll('#colorRow button')]; var b=bs.find(x=>(x.getAttribute('aria-label')||'').indexOf('핑크')>=0); if(b) b.click(); }"""); pg.wait_for_timeout(700)
        c2 = pg.evaluate("[__mgr.cfg().car,__mgr.cfg().color]"); hh2 = pg.evaluate("__mgr.hd()")
        chk('고양이 + 핑크(=리버리) → 원본 HD 화보(cat-toy-m.webp · data 아님)', c2==['cat','pink'] and hh2['hero'] is True and hh2['heroData'] is False and hh2['heroSrc']=='hd/cars/cat-toy-m.webp', {'cfg':c2,'src':hh2['heroSrc']})
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(450)
        chk('홈 히어로 HD 화보 복귀', pg.evaluate("__mgr.hd().homeHero") is True)

        # ---------- 4) v56 회귀: HD 경기장 11종 · 모션 · 선명도 · 파노라마 · 줌
        pg.evaluate("__mgr.setSkin('sports','red')"); pg.wait_for_timeout(250)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        chk('레이스 시작(v56 회귀)', wait_phase(pg,'run',25))
        sc = pg.evaluate("__mgr.scenes()")
        tail = [s['name'] for s in sc[-13:]]
        chk('HD 스퍼트 11연전+결승(v56 회귀)', tail[-12:]==SPRINT, tail)

        def to_seg(seg, speed=0.0, sky=0.0, x=0.0):
            pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", seg)
            pg.evaluate("(o)=>{ __mgr.hdVars(o); }", {'speed':speed, 'sky':sky, 'x':x})
            pg.wait_for_timeout(420)
            raf2(pg)

        for nm, bgid in SPRINT_BG:
            hit = [s for s in sc if s['name']==nm]
            seg = hit[-1]['a']+26
            to_seg(seg, 0.0, 0.0, 0.0)
            ld = pg.evaluate("window.__lastDraw"); v = pg.evaluate("window.__hdView"); hj = pg.evaluate("__mgr.hd()")
            hdd = (ld or {}).get('hd') or {}
            chk('HD %s → %s: 파노라마 · 선명 갓길(crisp) · 이중 도로 0(yCut≈hor)' % (nm, bgid),
                bool(hit) and (ld or {}).get('scene')==nm and (hdd.get('a')==bgid or hdd.get('b')==bgid) and hj.get('drawn') is True
                and hj.get('crisp') is True and abs((hj.get('hY') or 0)-GEO[bgid]['hY'])<1e-6 and abs((hj.get('cut') or 0)-GEO[bgid]['cut'])<1e-6
                and v and v.get('id')==bgid and abs(v.get('yCut')-v.get('hor'))<=4.0,
                {'hd':hdd, 'yCut':v and v.get('yCut'), 'hor':v and v.get('hor'), 'crisp':hj.get('crisp')})
        chk('v53 회귀 — 모든 HD 경기장 cut ≤ 사진 도로 시작선(이중 도로 0)', all(GEO[k]['cut'] <= GEO[k]['roadStart'] and GEO[k]['cut'] >= GEO[k]['roadStart']-0.02 for k in GEO), {})
        v0 = pg.evaluate("window.__hdView")
        chk('v56 밴드 폭 1.28 — 세로 390 밴드 모드에서 slack ≥ 0.28W (dw ≥ 1.28W)',
            v0['band'] is True and v0['slack'] >= 390*0.28-0.6 and v0['dw'] >= 390*1.28-0.6, {'slack':v0['slack'],'dw':v0['dw'],'zoom':v0['zoom']})

        pg.evaluate(MEASURE_JS)
        sak = [s for s in sc if s['name']=='사쿠라 스프링 그랑프리'][-1]
        segS = sak['a']+26
        to_seg(segS, 0.0, 0.0, 0.0)
        z0 = segS*200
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
        chk('v56 회귀 ① 갓길 전진 모션(벚꽃) pos 0→+200 픽셀 차이 큼(mean≥14·frac≥0.40)', mo['AB']['mean'] >= 14 and mo['AB']['frac'] >= 0.40, mo['AB'])
        chk('v56 회귀 ① 갓길 전진 모션(벚꽃) pos +200→+500 픽셀 차이 큼', mo['BC']['mean'] >= 14 and mo['BC']['frac'] >= 0.40, mo['BC'])
        chk('v56 회귀 ② 갓길 선명도(벚꽃) mean ≥ 8', mo['crispA']['mean'] >= 8, mo['crispA'])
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
        chk('v56 회귀 ③ 커브(P.sky 0→25) 상단 HD 파노라마 가로 이동 ≥ 20px', abs(sh['sky']['shift']) >= 20, sh['sky'])
        chk('v56 회귀 ③ 조향(P.x 0→1.0) 상단 HD 파노라마 가로 이동 ≥ 30px', abs(sh['x']['shift']) >= 30, sh['x'])
        chk('v56 회귀 ④ 속도 미세 줌 — 0에서 1.000, 크루즈에서 1.060', abs(sh['viewD']['zoom']-1.06)<0.005 and sh['viewD']['dw'] >= 390*1.28*1.059, {'zoom':sh['viewD']['zoom'],'dw':sh['viewD']['dw']})

        # HD 후면 재색칠 회귀(v56)
        p_suv = pg.evaluate("__mgr.hdRearProbe('suv','#ff2e7e')")
        p_cat = pg.evaluate("__mgr.hdRearProbe('cat','#ff2e7e')")
        p_race = pg.evaluate("__mgr.hdRearProbe('race','#ef4444')")
        chk('v56 회귀: HD 후면 재색칠(SUV 민트→핑크) 목표 색상 비율 ≥0.08 · 중성 보존 ≥0.20 / 고양이·핑크·레이싱카 레드',
            p_suv and p_suv['targetHueFrac']>=0.08 and p_suv['grayFrac']>=0.20 and p_cat and p_cat['targetHueFrac']>=0.05 and p_race and p_race['targetHueFrac']>=0.05,
            {'suv':p_suv, 'cat':p_cat, 'race':p_race})
        # ?hd=0 폴백
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(500)
        pg.evaluate("__mgr.setHd(false)"); pg.wait_for_timeout(500)
        hoff = pg.evaluate("__mgr.hd()")
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg,'run',25)
        pg.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", segS+1)
        pg.wait_for_timeout(500); raf2(pg)
        ldOff = pg.evaluate("window.__lastDraw")
        chk('?hd=0(고전 2D) 폴백 정상 — HD 비활성·2D 경로 렌더', hoff['on'] is False and (ldOff.get('hd') is None), {'hdOn':hoff['on'],'hd':ldOff.get('hd')})
        pg.evaluate("__mgr.setHd(true)"); pg.evaluate("__mgr.home()"); pg.wait_for_timeout(500)

        # ---------- 7) 320×568 · 740×360 · selfTest
        b.close()
        b2, ctx2, pg2, logs2, bad2 = open_page(pw, bw=320, bh=568)
        pg2.evaluate("__mgr.lang('ko')"); pg2.wait_for_timeout(250)
        hm2 = pg2.evaluate("""()=>{const g=id=>{const e=document.getElementById(id); const r=e.getBoundingClientRect(); return {t:Math.round(r.top),b:Math.round(r.bottom),w:Math.round(r.width),h:Math.round(r.height)};};
          const h=document.getElementById('home'); return {pit:g('pitBtn'), prac:g('pracBtn'), th:g('theatreBtn'), sh:h.scrollHeight, ch:h.clientHeight, dh:document.documentElement.scrollHeight, ih:innerHeight};}""")
        chk('320×568 홈 한 화면 수납 · 피트 스톱/연습 게임 터치 ≥44 · 영상 극장 유지',
            hm2['sh']<=hm2['ch']+0.5 and hm2['dh']<=hm2['ih']+0.5 and hm2['pit']['h']>=44 and hm2['prac']['h']>=44 and hm2['pit']['w']>=44 and hm2['prac']['w']>=44 and hm2['th']['h']>=44, hm2)
        pg2.screenshot(path=str(SHOTS/'v57_home_320.png'))
        pg2.evaluate("document.getElementById('pitBtn').click()"); pg2.wait_for_timeout(1100)
        pp = pg2.evaluate("""()=>{const q=id=>{const e=document.getElementById(id); const r=e.getBoundingClientRect(); return {t:Math.round(r.top),b:Math.round(r.bottom),h:Math.round(r.height),w:Math.round(r.width)};};
          const bs=[...document.querySelectorAll('#pitChoices .ans')].map(e=>{const r=e.getBoundingClientRect(); return {h:Math.round(r.height),w:Math.round(r.width),b:Math.round(r.bottom)};});
          return {on:__mgr.pit().on, back:q('pitClose'), chip:(()=>{const e=document.querySelector('#pitThemes .pgTh'); const r=e.getBoundingClientRect(); return {h:Math.round(r.height),w:Math.round(r.width)};})(), choices:bs, vh:innerHeight, overX:document.documentElement.scrollWidth>innerWidth};}""")
        chk('320×568 피트 스톱: 뒤로가기·테마칩·보기 터치 ≥44 · 가로 넘침 0 · 한 화면 표시',
            pp['on'] is True and pp['back']['h']>=44 and pp['back']['w']>=44 and pp['chip']['h']>=44 and all(c['h']>=44 and c['b']<=pp['vh']+1 for c in pp['choices']) and pp['overX'] is False,
            pp)
        pg2.screenshot(path=str(SHOTS/'v57_pit_320.png'))
        pg2.evaluate("document.getElementById('pitClose').click()"); pg2.wait_for_timeout(400)
        pg2.evaluate("document.getElementById('pracBtn').click()"); pg2.wait_for_timeout(900)
        pg2.evaluate("__mgr.pracStart('track-desert')"); wait_phase(pg2,'run',25); pg2.wait_for_timeout(500); raf2(pg2)
        pr320 = pg2.evaluate("__mgr.prac()")
        chk('320×568 연습 게임(사막): HD 배경 desert-stadium 고정 · TIME ∞ · 연습 끝내기 표시',
            pr320['on'] is True and pr320['hdView']=='desert-stadium' and pr320['timeLab']=='시간 ∞' and pr320['endShown'] is True, {k:pr320[k] for k in ('hdView','timeLab','endShown','scene')})
        pg2.screenshot(path=str(SHOTS/'v57_prac_320_desert.png'))
        chk('320×568 콘솔 오류 0', len(errs_of(logs2))==0 and len(bad2)==0, {'e':errs_of(logs2)[:2], 'b':bad2[:2]})
        b2.close()

        b3, ctx3, pg3, logs3, bad3 = open_page(pw, bw=740, bh=360, dpr=2, mobile=False)
        pg3.evaluate("__mgr.lang('ko')"); pg3.wait_for_timeout(200)
        pg3.evaluate("document.getElementById('pitBtn').click()"); pg3.wait_for_timeout(1100)
        p740 = pg3.evaluate("__mgr.pit()")
        chk('740×360 가로 피트 스톱: 열림 · 테마 5 · 4단계 · 가로 넘침 0', p740['on'] is True and len(p740['themes'])==5 and len(p740['stages'])==4 and pg3.evaluate("document.documentElement.scrollWidth<=innerWidth+1") is True, {'on':p740['on']})
        pg3.screenshot(path=str(SHOTS/'v57_pit_740x360.png'))
        pg3.evaluate("document.getElementById('pitClose').click()"); pg3.wait_for_timeout(400)
        pg3.evaluate("()=>{ var c=__mgr.cfg(); c.kind='add'; c.level='low'; c.speed='mid'; c.course='50'; __mgr.start(); }")
        wait_phase(pg3,'run',25)
        sc740 = pg3.evaluate("__mgr.scenes()"); h740 = [s for s in sc740 if s['name']=='사쿠라 스프링 그랑프리'][-1]
        pg3.evaluate("(s)=>{ __mgr.freeze(false); __mgr.freeRun(s); __mgr.freeze(true); }", h740['a']+26); pg3.wait_for_timeout(450); raf2(pg3)
        v740 = pg3.evaluate("window.__hdView"); hd740 = pg3.evaluate("__mgr.hd()")
        chk('740×360 가로: 커버핏 모드 · dw ≥ 1.28W · crisp(v56 회귀)', v740['band'] is False and v740['dw'] >= 740*1.28-0.6 and hd740.get('crisp') is True, {'dw':v740['dw'],'band':v740['band']})
        chk('740×360 콘솔 오류 0', len(errs_of(logs3))==0, errs_of(logs3)[:2])
        b3.close()

        b4, ctx4, pg4, logs4, bad4 = open_page(pw)
        st = pg4.evaluate("__mgr.test()")
        chk('selfTest 2,800/2,800 (fails 0)', (st.get('total')==2800 and st.get('fails')==0) if isinstance(st, dict) else False, {k:st.get(k) for k in ('total','fails','whys','mis')} if isinstance(st,dict) else st)
        b4.close()


    ok = sum(1 for r in RES if r['ok']); tot = len(RES)
    (ROOT/'verify_v57_results.json').write_text(json.dumps({'ok': ok==tot, 'pass':ok, 'total':tot, 'results':RES,
        'motion': mo if 'mo' in dir() else None, 'shift': sh if 'sh' in dir() else None}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n==== VERIFY_V57 %d/%d PASS ====' % (ok, tot))
    for r in RES:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    sys.exit(0 if ok==tot else 1)

if __name__ == '__main__':
    main()
