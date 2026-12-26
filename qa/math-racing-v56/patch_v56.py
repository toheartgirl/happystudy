#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v55 → v56 패치.
   A) HD 배경 질주감 복원 ('배경은 멈춰있고 도로만 움직이자나' 2026-12-26 제보)
      · hdGround: 24열 블러 그라디언트(box)·페더(feather) 제거 → cols만 남김 ('배경 아랫쪽 뿌옇고')
      · hdPanorama: 밴드 폭 1.05→1.28 · 커브/조향 패럴랙스 · 속도 미세 줌 1.0~1.06 · 호라이즌 세이프티 배리어
      · drawSeg HD 경로: 도로와 같은 세그먼트 주기로 흐르는 선명한 갓길 밴드(hdGroundBand) + F1 가드레일(hdRailSeg)
      · drawScene HD: mow-line 오버레이(hdGroundLines) · 길가 소품(hdSideProps) · 테마 파티클(hdThemeFx) · 바람 궤적(hdSpeedFX)
   B) 차고/홈 히어로: 거짓 360° 배지 → 실제 토글(🔄 360° 보기 ↔ ✨ HD 화보) · 색을 고르면 즉시 360° 3D · 홈 히어로에도 HD 화보
   C) HD 후면 색조(hdTint): 26% 원색 덮기 → 리버리 색상 계열 픽셀만 색상·채도 변경 + 밝기 보정(자연스러운 색)
   D) 타이틀: 옛 3D 차 지나가는 오버레이 제거 → 포스터 바닥 네온 광선·스파크·훅 지나가는 빛줄기
   E) 버전: MG_VER v56 · sw CACHE math-racing-v56
"""
import io

ROOT = '/workspace/work/tmp-mr-v50'
P = ROOT + '/math-racing/index.html'
QA = ROOT + '/qa/math-racing-v56/'
s = io.open(P, encoding='utf-8').read()
orig_len = len(s)
DONE = []


def rep(old, new, cnt=1, tag=''):
    global s
    c = s.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:200])
    s = s.replace(old, new, cnt)
    DONE.append(tag)


def between(start, end, new, tag=''):
    """start 마커부터 end 마커 직전까지를 new로 교체"""
    global s
    i0 = s.find(start)
    assert i0 >= 0, 'between start not found ' + tag + ': ' + start[:80]
    assert s.find(start, i0 + 1) < 0, 'between start not unique ' + tag
    i1 = s.find(end, i0)
    assert i1 > i0, 'between end not found ' + tag + ': ' + end[:80]
    s = s[:i0] + new + s[i1:]
    DONE.append(tag)


# ────────────────────────────────────────────────────────────────
# 0) 버전
# ────────────────────────────────────────────────────────────────
rep("var MG_VER='v55';", "var MG_VER='v56';", 1, 'ver')

# ────────────────────────────────────────────────────────────────
# A-1) hdGround + hdPanorama 교체 (v53 box/feather 제거 · 밴드 1.28 · 패럴랙스 · 줌 · 호라이즌 배리어)
# ────────────────────────────────────────────────────────────────
new_pan = io.open(QA + 'v56_panorama_js.txt', encoding='utf-8').read()
between("/* v53: HD 경기장 '사진 도로' 제거", "function drawHdSky(t,sp,tmask,imA,cfgA,imB,cfgB,k,fallback2D){", new_pan, 'hdGround+hdPanorama')

# ────────────────────────────────────────────────────────────────
# A-2) v56 HD 코드 블록 (테마 팔레트 · 갓길 밴드 · 가드레일 · 소품 · 파티클 · 호라이즌 배리어) 삽입
# ────────────────────────────────────────────────────────────────
block = io.open(QA + 'v56_hd_js.txt', encoding='utf-8').read()
anchor = """function hdRoadColors(pi){
  var id=hdBgOfPreset(PRESETS[pi]); if(!id||!HD.bg[id]) return null;
  var c=HD.bg[id]; return { road:c.road, rumble:c.rumble, lane:c.lane };
}
"""
assert s.count(anchor) == 1
s = s.replace(anchor, """function hdRoadColors(pi){
  var id=hdBgIdForPi(pi); if(!id||!HD.bg[id]) return null;
  var c=HD.bg[id]; return { road:c.road, rumble:c.rumble, lane:c.lane };
}
""" + block, 1)
DONE.append('v56-hd-block')

# ────────────────────────────────────────────────────────────────
# A-3) drawSeg HD 경로 — 갓길 밴드 + 가드레일
# ────────────────────────────────────────────────────────────────
rep("""  /* v55: HD 파노라마가 그려진 프레임이면 계열과 무관하게 HD 경로 — 파노라마의 자기 지면·건물·명소를 살리고 도로만 얹는다 */
  var hdSt=(window.__hdSkyDrawn===true && TUNMASK<0.05);
""", """  /* v55: HD 파노라마가 그려진 프레임이면 계열과 무관하게 HD 경로 — 파노라마의 자기 지면·건물·명소를 살리고 도로만 얹는다 */
  var hdSt=(window.__hdSkyDrawn===true && TUNMASK<0.05);
  var hdTh=hdSt?hdThemeOfPi(s.pi):null;      /* v56: HD 테마(갓길 밴드·가드레일·소품 팔레트) */
""", 1, 'drawSeg-hdTh')

rep("""  var inTun=(TUNMASK>0.35&&fam!=='tunnel');
  if(!hdSt) q(a.x,a.y,a.w*10,b.x,b.y,b.w*10,inTun?'#0a0b14':s.gcol[0]);
""", """  var inTun=(TUNMASK>0.35&&fam!=='tunnel');
  if(hdSt){ if(hdTh) hdGroundBand(s,a,b,hdTh); }          /* v56: HD 갓길 — 도로와 같은 pos 주기로 흐르는 선명한 밴드 */
  else q(a.x,a.y,a.w*10,b.x,b.y,b.w*10,inTun?'#0a0b14':s.gcol[0]);
""", 1, 'drawSeg-ground')

rep("""  if(hdSt){ /* v51/v55 HD 파노라마: 파노라마가 관중석·건물·조명·터널 벽을 그대로 그린다 → 2D 소품 생략 */ }
  else if(fam==='tunnel') tunnelSurf(s);""", """  if(hdSt){ /* v51/v55 HD 파노라마: 2D 소품 생략 · v56: 그 자리에 F1 가드레일(패널 교차 + 상단 액센트 + 기둥) */
    if(hdTh && a.w>7) hdRailSeg(s,a,b,hdTh,alt);
  }
  else if(fam==='tunnel') tunnelSurf(s);""", 1, 'drawSeg-rail')

# ────────────────────────────────────────────────────────────────
# A-4) drawScene — HD 프레임에서 mow-line · 길가 소품 · 테마 파티클 · 바람 궤적
# ────────────────────────────────────────────────────────────────
rep("""  var hdFrame=(window.__hdSkyDrawn===true && tmask<0.05);   /* v51: HD 파노라마가 지면까지 덮은 프레임 */
""", """  var hdFrame=(window.__hdSkyDrawn===true && tmask<0.05);   /* v51: HD 파노라마가 지면까지 덮은 프레임 */
  if(!hdFrame) window.__hdView=null;
""", 1, 'drawScene-hdview')

rep("""    drawSeg(s);
    maxy=s.p2.screen.y;
  }

  var visMax=baseIdx+DRAW, now=performance.now();""", """    drawSeg(s);
    maxy=s.p2.screen.y;
  }
  if(hdFrame){ hdGroundLines(baseIdx); hdSideProps(baseIdx); }   /* v56: 세로 잔디 줄 + F1 길가 소품(도로 밖 ±1.36~) */

  var visMax=baseIdx+DRAW, now=performance.now();""", 1, 'drawScene-props')

rep("""  drawAtmos(t,baseIdx);
  drawSpeedLines(t,clamp(sp+(S.warpD>0?0.50:0),0,1.4));
  drawSurge();""", """  drawAtmos(t,baseIdx);
  if(hdFrame) hdThemeFx(t,clamp(sp+(S.warpD>0?0.50:0),0,1.4));     /* v56: 테마 파티클(네온·은하·사막·정글·비) */
  drawSpeedLines(t,clamp(sp+(S.warpD>0?0.50:0),0,1.4));
  if(hdFrame) hdSpeedFX(t,clamp(sp+(S.warpD>0?0.50:0),0,1.4));     /* v56: 가장자리 바람 궤적 */
  drawSurge();""", 1, 'drawScene-fx')

# ────────────────────────────────────────────────────────────────
# B) 차고·홈 히어로 토글 + HD 후면 색조
# ────────────────────────────────────────────────────────────────
rep("  view:{ hero:true, car:'' },", "  view:{ hero:true, home:true, car:'', init:false },", 1, 'HD.view')

# B-1) hdRearSprite 틴트 → 선택 리버리 색상 계열만 자연 재색칠
between("  if(spr.tint!==hx){\n    var g=spr.cv.getContext('2d');", "  return spr;\n}\n/* ---------- 차고 HD 쇼룸 히어로 · 카드 · 안내 칩 ---------- */", """  if(spr.tint!==hx){
    var g=spr.cv.getContext('2d');
    g.setTransform(1,0,0,1,0,0);
    g.globalCompositeOperation='source-over'; g.globalAlpha=1;
    g.clearRect(0,0,e.w,e.h);
    g.imageSmoothingEnabled=true; g.imageSmoothingQuality='high';
    g.drawImage(img,0,0,e.w,e.h);
    if(hx && hx!==colorOf(e.clr).hex.toLowerCase()){
      hdRecolorSprite(g, e.w, e.h, colorOf(e.clr).hex, hx);   /* v56: 자연 색조(과한 자주빛 틴트 제거) */
    }
    spr.tint=hx; spr.bk=null;
  }
""", 'hdRearSprite-tint')

rep("""/* HD 후면 스프라이트 — 스포츠카/레이싱카/황금 F1. 고른 색이 리버리와 다르면 미세 틴트. */""",
    """/* v56: HD 후면 스프라이트 색조 — v55는 차 전체에 고른 색을 26% 원색으로 덮어(SUV 에메랄드→칙칙한 자주빛)
   금속 롤바·타이어·유리까지 뭉개졌다(2026-12-26 제보). 이제 리버리와 같은 색상 계열의 픽셀만 골라
   색상(H)·채도(S)를 바꾸고, 밝기(V)는 차체 평균이 목표색 밝기에 닿도록 보정한다.
   · 무채색(펄 화이트 등) 리버리는 고를 색이 없어 아주 옅은 워시만.
   · 스프라이트당 한 번(색을 바꿀 때만) 계산하고 캐시한다. */
function rgb2hsv1(r,g,b){
  var mx=Math.max(r,g,b), mn=Math.min(r,g,b), d=mx-mn, h=0, s=mx<=0?0:d/mx;
  if(d>0){ if(mx===r) h=((g-b)/d)%6; else if(mx===g) h=(b-r)/d+2; else h=(r-g)/d+4; h/=6; if(h<0) h+=1; }
  return [h,s,mx];
}
function hsv2rgb1(h,s,v){
  var i=Math.floor(h*6), f=h*6-i, p=v*(1-s), q=v*(1-f*s), t=v*(1-(1-f)*s), r,g,b;
  i=((i%6)+6)%6;
  if(i===0){r=v;g=t;b=p;} else if(i===1){r=q;g=v;b=p;} else if(i===2){r=p;g=v;b=t;}
  else if(i===3){r=p;g=q;b=v;} else if(i===4){r=t;g=p;b=v;} else {r=v;g=p;b=q;}
  return [Math.round(r*255),Math.round(g*255),Math.round(b*255)];
}
function hdRecolorSprite(g,w,h,baseHex,tgtHex){
  var bA=hex2rgb(baseHex), tA=hex2rgb(tgtHex);
  var bhsv=rgb2hsv1(bA[0]/255,bA[1]/255,bA[2]/255), thsv=rgb2hsv1(tA[0]/255,tA[1]/255,tA[2]/255);
  var bh=bhsv[0], bs=bhsv[1], th=thsv[0], ts=thsv[1], tv=thsv[2];
  if(bs<0.20){                         /* 무채색 리버리(펄 화이트) — 옅은 워시 */
    g.globalCompositeOperation='source-atop';
    g.globalAlpha=Math.max(0.10, HD.TINT_A*0.45); g.fillStyle=tgtHex; g.fillRect(0,0,w,h);
    g.globalAlpha=1; g.globalCompositeOperation='source-over';
    return;
  }
  var img, d, i, n=w*h, cnt=0, sumV=0, sel;
  try{ img=g.getImageData(0,0,w,h); }catch(err){ return; }
  d=img.data; sel=new Uint8Array(n);
  for(i=0;i<n;i++){
    if(d[i*4+3]<40) continue;
    var c=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
    if(c[1]<0.20||c[2]<0.05) continue;
    var dh=Math.abs(c[0]-bh); if(dh>0.5) dh=1-dh;
    if(dh>52/360) continue;
    sel[i]=1; cnt++; sumV+=c[2];
  }
  if(!cnt) return;
  var meanV=sumV/cnt, gain=Math.min(3.2, Math.max(0.85, 0.80*tv/Math.max(0.12,meanV)));
  var sGain=ts/Math.max(bs,0.15), k=0.94;
  for(i=0;i<n;i++){
    if(!sel[i]) continue;
    var c2=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
    var ns=Math.min(1, Math.max(0.30, c2[1]*sGain));
    var nv=Math.min(1, c2[2]*gain);
    var o=hsv2rgb1(th,ns,nv);
    d[i*4]  =Math.round(d[i*4]  +(o[0]-d[i*4])*k);
    d[i*4+1]=Math.round(d[i*4+1]+(o[1]-d[i*4+1])*k);
    d[i*4+2]=Math.round(d[i*4+2]+(o[2]-d[i*4+2])*k);
  }
  g.putImageData(img,0,0);
}
/* HD 후면 스프라이트 — 오리지널 차량 12종. 고른 색이 리버리와 다르면 차체 색조를 바꾼다. */""", 1, 'hdRecolorSprite-def')

# B-2) hdOnAssetReady → 홈 히어로도 동기화
rep("""function hdOnAssetReady(key){
  if(key && key.indexOf('car:')===0){ try{ hdSyncStage(); }catch(e){} }
}""", """function hdOnAssetReady(key){
  if(key && key.indexOf('car:')===0){ try{ hdSyncStage(); }catch(e){} try{ hdSyncHome(); }catch(e){} }
}""", 1, 'hdOnAssetReady')

# B-3) hdStageHeroOn ~ hdSyncStage ~ toggleHdHero 교체
between("/* ---------- 차고 HD 쇼룸 히어로 · 카드 · 안내 칩 ---------- */", "function paintGfxSeg(){", """/* ---------- 차고·홈 HD 히어로 · 카드 · 안내 칩 ----------
   v56: 거짓 '360°' 배지를 실제 토글 버튼으로 바꾼다.
   · 보이는 것이 HD 화보(사진)면 버튼은 '🔄 360° 보기' → 누르면 실시간 3D 회전 무대로
   · 360° 3D 무대면 버튼은 '✨ HD 화보' → 누르면 고화질 원본 화보로
   · 색을 고르면(리버리와 다른 색) 즉시 360° 3D로 넘어가 고른 색 그대로 360° 회전 */
function hdStageCarId(){ try{ return stageCar().id||''; }catch(e){ return ''; } }
function hdLiveryMatch(id,colId){ var e=id?HD.rear[id]:null; return !!(e && e.clr===colId); }
function hdHeroViewInit(){
  if(HD.view.init) return;
  HD.view.init=true;
  var m=hdLiveryMatch(CFG.car, CFG.color);
  HD.view.hero=m; HD.view.home=m;
}
function hdStageHeroOn(){
  if(!HD.ok||!HD.on||!HD.view.hero) return false;
  var id=hdStageCarId();
  return !!(id && HD.car[id] && HD.rdy['car:'+id]);
}
function hdHomeHeroOn(){
  if(!HD.ok||!HD.on||!HD.view.home) return false;
  var id=CFG.car||'';
  return !!(id && HD.car[id] && HD.rdy['car:'+id]);
}
function hdV56PickColor(){
  HD.view.init=true; HD.view.hero=false; HD.view.home=false;     /* 고른 색은 고정 리버리 사진에 없다 → 실시간 360° 3D */
}
function hdV56PickCar(id){
  HD.view.init=true;
  var m=hdLiveryMatch(id, CFG.color);
  HD.view.hero=m; HD.view.home=m;
}
function hdPaintToggle(tb,tt,can,hero){
  if(!tb||!tt) return;
  if(!can){
    tb.setAttribute('data-mode','off');
    tb.setAttribute('aria-pressed','false');
    tt.textContent='360°';
    tb.setAttribute('aria-label',T('hd_360_aria'));
    return;
  }
  tb.setAttribute('data-mode',hero?'photo':'spin');
  tt.textContent=hero?L('🔄 360° view','🔄 360° 보기'):L('✨ HD photo','✨ HD 화보');
  tb.setAttribute('aria-label',hero?T('hd_spin_aria'):T('hd_photo_aria'));
  tb.setAttribute('aria-pressed',hero?'true':'false');
}
function hdSyncStage(){
  var st=document.getElementById('gStage'); if(!st) return;
  try{ hdHeroViewInit(); }catch(e){}
  var id=hdStageCarId();
  var can=!!(HD.ok&&HD.on&&id&&HD.car[id]);
  var hero=can&&hdStageHeroOn();
  var img=document.getElementById('hdHero');
  if(img){
    if(hero){ var src=HD.carUrl(id); if(img.getAttribute('data-src')!==src){ img.src=src; img.setAttribute('data-src',src); } }
    else if(img.getAttribute('data-src')){ img.removeAttribute('src'); img.removeAttribute('data-src'); }
  }
  st.classList.toggle('hdOn',hero);
  hdPaintToggle(document.getElementById('hdToggleBtn'), document.getElementById('hdToggleTxt'), can, hero);
  var nEl=document.getElementById('hdLivery');
  if(nEl){
    var note='';
    if(can&&HD.rdy['car:'+id]){
      var e=HD.rear[id];
      if(e){
        var sid=stageColorId();
        if(sid===e.clr) note=T('hd_note_live');
        else note=tf('hd_note_tint',colorName(colorOf(e.clr)),colorName(colorOf(sid)));
      } else note=T('hd_note_shop');
    }
    nEl.textContent=note;
    nEl.classList.toggle('on',!!note);
  }
}
/* v56: 홈 화면 히어로 스테이지 — 기본은 HD 화보, 토글하면 360° 회전 3D */
function hdSyncHome(){
  var st=document.getElementById('stage'); if(!st) return;
  try{ hdHeroViewInit(); }catch(e){}
  var id=CFG.car||'';
  var can=!!(HD.ok&&HD.on&&id&&HD.car[id]);
  var hero=can&&hdHomeHeroOn();
  var img=document.getElementById('hdHomeHero');
  if(img){
    if(hero){ var src=HD.carUrl(id); if(img.getAttribute('data-src')!==src){ img.src=src; img.setAttribute('data-src',src); } }
    else if(img.getAttribute('data-src')){ img.removeAttribute('src'); img.removeAttribute('data-src'); }
  }
  st.classList.toggle('hdOn',hero);
  hdPaintToggle(document.getElementById('hdHomeToggle'), document.getElementById('hdHomeToggleTxt'), can, hero);
  var bg=document.getElementById('hdHomeBadge');
  if(bg) bg.style.display=hero?'inline-flex':'none';
}
function toggleHdHero(){
  var id=hdStageCarId(); if(!(HD.ok&&HD.on&&id&&HD.car[id])) return;
  HD.view.hero=!HD.view.hero; HD.view.init=true;
  try{ Snd.ensure(); Snd.tick(true); }catch(e){}
  hdSyncStage();
}
function toggleHdHome(){
  var id=CFG.car||''; if(!(HD.ok&&HD.on&&id&&HD.car[id])) return;
  HD.view.home=!HD.view.home; HD.view.init=true;
  try{ Snd.ensure(); Snd.tick(true); }catch(e){}
  hdSyncHome();
}
""", 'hdSyncStage-block')

# hdSyncStage()가 원래 있던 자리의 이전 정의 제거 (위 between 이 통째로 교체했으므로 중복 없음) — 확인만
assert s.count('function hdSyncStage(){') == 1
assert s.count('function toggleHdHero(){') == 1

# B-4) buildHome: 색·차 선택 시 HD 히어로 전환 · 끝에서 홈 히어로 동기화
rep("""        PREV_COLOR=null; PREV_CAR=null;
        CFG.color=cl.id; saveCfg('color'); saveCarColor(shCar.id,cl.id); colorHint(''); buildHome();""",
    """        PREV_COLOR=null; PREV_CAR=null;
        CFG.color=cl.id; saveCfg('color'); saveCarColor(shCar.id,cl.id); colorHint('');
        hdV56PickColor();                       /* v56: 색을 고르면 즉시 360° 실시간 3D (고른 색 그대로) */
        buildHome();""", 1, 'buildHome-color')

rep("""        PREV_CAR=null; PREV_COLOR=null;
        CFG.car=c.id; fitColor(c); saveCfg('car');
        carHint(''); colorHint(''); buildHome();""",
    """        PREV_CAR=null; PREV_COLOR=null;
        CFG.car=c.id; fitColor(c); saveCfg('car');
        carHint(''); colorHint('');
        hdV56PickCar(c.id);                     /* v56: 리버리 색과 고른 색이 같으면 HD 화보, 다르면 360° 3D */
        buildHome();""", 1, 'buildHome-car')

rep("""  sizeShowcase();
  try{ hdSyncStage(); }catch(e){}
""", """  sizeShowcase();
  try{ hdSyncStage(); }catch(e){}
  try{ hdSyncHome(); }catch(e){}
""", 1, 'buildHome-sync')

# B-5) drawShowcase: 홈 HD 화보가 떠 있으면 360° 무대는 쉽니다
rep("""function drawShowcase(t){
  sizeShowCanvas(gcv,SHOW);""", """function drawShowcase(t){
  if(hdHomeHeroOn()) return;               /* v56: 홈 히어로에 HD 화보가 떠 있으면 360° 무대는 쉽니다 */
  sizeShowCanvas(gcv,SHOW);""", 1, 'drawShowcase')

# B-6) 이벤트 배선: 홈 토글 버튼
rep("""  var hdTb=$('#hdToggleBtn');
  if(hdTb) hdTb.addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); toggleHdHero(); },false);
  var hdHeroEl=$('#hdHero');
  if(hdHeroEl) hdHeroEl.addEventListener('error',function(){ var id=hdStageCarId(); if(id){ HD.rdy['car:'+id]=false; try{ hdSyncStage(); }catch(err){} } },false);""",
    """  var hdTb=$('#hdToggleBtn');
  if(hdTb) hdTb.addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); toggleHdHero(); },false);
  var hdHTb=$('#hdHomeToggle');
  if(hdHTb) hdHTb.addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); toggleHdHome(); },false);
  var hdHeroEl=$('#hdHero');
  if(hdHeroEl) hdHeroEl.addEventListener('error',function(){ var id=hdStageCarId(); if(id){ HD.rdy['car:'+id]=false; try{ hdSyncStage(); }catch(err){} } },false);
  var hdHomeEl=$('#hdHomeHero');
  if(hdHomeEl) hdHomeEl.addEventListener('error',function(){ var id=CFG.car||''; if(id){ HD.rdy['car:'+id]=false; try{ hdSyncHome(); }catch(err){} } },false);""", 1, 'bind-home-toggle')

# B-7) 홈 스테이지 DOM: HD 화보 이미지 + 배지 + 토글 버튼 (옛 정적 '360°' 배지 제거)
rep("""    <div class="stage" id="stage">
      <canvas id="gcv" aria-label="내 차 360도 회전 쇼케이스"></canvas>
      <button type="button" class="theatreBtn" id="theatreBtn" aria-label="HD 영상 극장">
        <span class="tbIc" aria-hidden="true">🎬</span>
        <span class="tbTx"><b id="theatreLbl">영상 극장</b><i id="theatreSub">피트 5 · 트랙 7</i></span>
      </button>
      <div class="spinBadge">360°</div>
      <div class="carTag" id="carTag">스포츠카 · 핑크</div>
    </div>""", """    <div class="stage" id="stage">
      <canvas id="gcv" aria-label="내 차 360도 회전 쇼케이스"></canvas>
      <img class="hdHero" id="hdHomeHero" alt="" decoding="async">
      <div class="hdBadge" id="hdHomeBadge" aria-hidden="true">✨ HD 화보</div>
      <button type="button" class="spinBadgeBtn" id="hdHomeToggle" aria-label="360° 회전 보기"><span class="spinBadgeTxt" id="hdHomeToggleTxt">🔄 360° 보기</span></button>
      <button type="button" class="theatreBtn" id="theatreBtn" aria-label="HD 영상 극장">
        <span class="tbIc" aria-hidden="true">🎬</span>
        <span class="tbTx"><b id="theatreLbl">영상 극장</b><i id="theatreSub">피트 5 · 트랙 7</i></span>
      </button>
      <div class="carTag" id="carTag">스포츠카 · 핑크</div>
    </div>""", 1, 'home-stage-dom')

# B-8) 차고 gStage 배지 문구: 'HD 3D' → 'HD 화보'
rep("""      <div class="hdBadge" id="hdBadge" aria-hidden="true">✨ HD 3D</div>""",
    """      <div class="hdBadge" id="hdBadge" aria-hidden="true">✨ HD 화보</div>""", 1, 'garage-badge-txt')
rep("""<button type="button" class="spinBadgeBtn" id="hdToggleBtn" aria-label="360° 회전 보기"><span class="spinBadgeTxt" id="hdToggleTxt">360°</span></button>""",
    """<button type="button" class="spinBadgeBtn" id="hdToggleBtn" aria-label="360° 회전 보기"><span class="spinBadgeTxt" id="hdToggleTxt">🔄 360° 보기</span></button>""", 1, 'garage-toggle-initial')

# B-9) CSS: 공용 hdHero / hdBadge / 토글 버튼 폭
rep(""".gStage .hdHero{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 56%;display:none;pointer-events:none}
.gStage.hdOn .hdHero{display:block}
.gStage.hdOn #gcv2{visibility:hidden}""",
    """.gStage .hdHero,.stage .hdHero{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 56%;display:none;pointer-events:none}
.gStage.hdOn .hdHero,.stage.hdOn .hdHero{display:block}
.gStage.hdOn #gcv2,.stage.hdOn #gcv{visibility:hidden}
.stage.hdOn .spinBadge{display:none}
.stage .hdBadge{left:8px;bottom:8px;font-size:10px}
.stage.hdOn .hdBadge{display:inline-flex}
.stage.hdOn .theatreBtn{top:auto;bottom:8px;left:auto;right:8px}""", 1, 'css-hd-hero')

rep(""".spinBadgeBtn{position:absolute;right:2px;top:2px;z-index:3;width:44px;height:44px;display:flex;align-items:flex-start;justify-content:flex-end;padding:6px;border:0;background:transparent;-webkit-tap-highlight-color:transparent}
.spinBadgeBtn .spinBadgeTxt{padding:2px 7px;border-radius:999px;font-family:'Barlow Condensed','Pretendard',sans-serif;font-size:9px;letter-spacing:1.6px;white-space:nowrap;color:#c8f6ff;background:rgba(10,5,22,.66);border:1px solid rgba(120,240,255,.34)}
.spinBadgeBtn:active .spinBadgeTxt{background:rgba(34,22,66,.9)}""",
    """.spinBadgeBtn{position:absolute;right:2px;top:2px;z-index:5;width:auto;min-width:44px;height:44px;display:flex;align-items:flex-start;justify-content:flex-end;padding:6px;border:0;background:transparent;-webkit-tap-highlight-color:transparent;cursor:pointer}
.spinBadgeBtn .spinBadgeTxt{padding:4px 9px;border-radius:999px;font-family:'Pretendard','Barlow Condensed',sans-serif;font-size:10.5px;font-weight:800;letter-spacing:.1px;white-space:nowrap;color:#d8f8ff;background:rgba(10,5,22,.78);border:1px solid rgba(120,240,255,.55);box-shadow:0 2px 8px rgba(0,0,0,.35)}
.spinBadgeBtn:active .spinBadgeTxt{background:rgba(34,22,66,.95)}
.spinBadgeBtn[data-mode='off']{pointer-events:none}
.spinBadgeBtn[data-mode='off'] .spinBadgeTxt{background:rgba(10,5,22,.55);border-color:rgba(120,240,255,.30);color:#c8f6ff;font-weight:700}""", 1, 'css-toggle-btn')

# B-10) i18n 문구
rep("""  hd_360_aria:['Spin 360° view','360° 회전 보기'],
  hd_hero_aria:['Show HD 3D showroom cut','HD 3D 쇼룸 컷 보기'],
  hd_note_live:['✨ HD 3D rear livery on','✨ HD 3D 후면 리버리 적용'],
  hd_note_tint:['✨ HD 3D livery ({1}) · your {2} color gets a light tint','✨ HD 3D 리버리({1}) · 고른 {2} 색은 살짝 틴트'],
  hd_note_shop:['✨ HD 3D showroom cut','✨ HD 3D 쇼룸 컷'],""",
    """  hd_360_aria:['Spin 360° view','360° 회전 보기'],
  hd_hero_aria:['Show HD photo','HD 화보 보기'],
  hd_spin_aria:['Switch to live 360° 3D view','실시간 360° 3D로 보기'],
  hd_photo_aria:['Show HD photo','HD 화보 보기'],
  hd_note_live:['✨ HD rear livery applied','✨ HD 후면 리버리 적용'],
  hd_note_tint:['✨ HD rear livery ({1}) · body recolored to {2}','✨ HD 리버리({1}) · 고른 {2} 색으로 차체 색조 변경'],
  hd_note_shop:['✨ HD showroom photo','✨ HD 쇼룸 화보'],""", 1, 'dict-hd-strings')

rep("""  ['#hdToggleBtn','hd_360_aria'],""", """  ['#hdToggleBtn','hd_spin_aria'],
  ['#hdHomeToggle','hd_spin_aria'],""", 1, 'static-aria-home')

# B-11) __mgr.hd() 확장 — v56 테스트 훅 (homeHero, toggleMode, groundCrisp, view)
rep("""                            note:(function(){var el=$('#hdLivery'); return el?el.textContent:'';})() }; },""",
    """                            note:(function(){var el=$('#hdLivery'); return el?el.textContent:'';})() ,
                            homeHero:hdHomeHeroOn(), heroMode:(function(){var b=$('#hdToggleBtn'); return b?b.getAttribute('data-mode'):'';})(),
                            homeMode:(function(){var b=$('#hdHomeToggle'); return b?b.getAttribute('data-mode'):'';})(),
                            heroTxt:(function(){var b=$('#hdToggleTxt'); return b?b.textContent:'';})(),
                            homeTxt:(function(){var b=$('#hdHomeToggleTxt'); return b?b.textContent:'';})(),
                            crisp:(function(){ var inf=window.__hdSkyInfo||{}; var im=HD.img['bg:'+(inf.a||inf.b||'')]; return !!(im&&im.__hdGnd&&im.__hdGnd.crisp&&!im.__hdGnd.box&&!im.__hdGnd.feather); })(),
                            view:window.__hdView||null,
                            viewHome:HD.view.home, viewGarage:HD.view.hero }; },""", 1, 'mgr-hd-ext')

rep("""    hdHero:function(){ toggleHdHero(); return HD.view.hero; },""",
    """    hdHero:function(){ toggleHdHero(); return HD.view.hero; },
    hdHomeHero:function(){ toggleHdHome(); return HD.view.home; },
    /* v56 검수용: 주행 변수 직접 지정·읽기 (P.speed·P.sky·P.x·P.z) */
    hdVars:function(o){ if(o){ if(o.speed!==undefined) P.speed=+o.speed; if(o.sky!==undefined) P.sky=+o.sky; if(o.x!==undefined) P.x=+o.x; if(o.z!==undefined) P.z=+o.z; } return { speed:P.speed, sky:P.sky, x:P.x, z:P.z, seg:Math.floor(P.z/SEG), sp:clamp(P.speed/SPEED.seg,0,1.4) }; },
    /* v56 검수용: HD 후면 색조 통계 — 선택 리버리 색상 계열로 바뀐 픽셀 비율·중성(금속/타이어) 보존 비율 */
    hdRearProbe:function(type,hex){
      var spr=hdRearSprite(type||CFG.car, hex||colorOf(CFG.color).hex); if(!spr) return null;
      var g=spr.cv.getContext('2d'), d=g.getImageData(0,0,spr.w,spr.h).data, i, op=0, hi=0, tgt=0, gray=0;
      var tA=hex2rgb(hex||colorOf(CFG.color).hex), tH=rgb2hsv1(tA[0]/255,tA[1]/255,tA[2]/255)[0];
      for(i=0;i<d.length;i+=4){
        if(d[i+3]<200) continue; op++;
        var c=rgb2hsv1(d[i]/255,d[i+1]/255,d[i+2]/255);
        if(c[1]<0.14) gray++;
        else if(c[1]>=0.30){ hi++; var dh=Math.abs(c[0]-tH); if(dh>0.5) dh=1-dh; if(dh<=44/360) tgt++; }
      }
      return { tint:spr.tint, opaque:op, grayFrac:Math.round(gray/Math.max(1,op)*1000)/1000, hiSatFrac:Math.round(hi/Math.max(1,op)*1000)/1000, targetHueFrac:Math.round(tgt/Math.max(1,op)*1000)/1000 };
    },
    hdPanoFormula:function(){ return { v56:'pan=px*slack*0.40+sin(sky*0.02)*slack*0.5 · slack=dw-W · dw=1.28W..1.357W', v55:'pan=px*slack*0.42+sin(sky*0.02)*slack*0.10 · slack=0.05W=19.5px (max 1.95px)' }; },""", 1, 'mgr-hdHomeHero')

# ────────────────────────────────────────────────────────────────
# D) 타이틀: 옛 3D 차 지나가는 오버레이 제거 → 포스터 질주 연출
# ────────────────────────────────────────────────────────────────
rep("""  /* 3D 차 한 대가 부우웅 하고 지나간다 */
  drawTitleCarPass(g,W,H,t);""", """  /* v56: 구버전 차 스프라이트 오버레이 제거 — 포스터 속 차들이 질주하는 듯한 바닥 네온 광선·스파크·빛줄기 */
  drawTitlePosterRush(g,W,H,t);""", 1, 'title-call')

between("/* ---------- 타이틀: 3D 차 한 대가 부우웅 — 지나가는 연출 (스프라이트) ---------- */", "/* ---------- 부우웅~ 엔진 소리 (오실레이터 합성 · mp3 없음) ---------- */",
        """/* ---------- v56 타이틀: 포스터 질주 연출 (옛 3D 차 스프라이트 제거) ----------
   '시작할때 옛날 차 지나가자나' 제보(2026-12-26) — 포스터 속 차만 화면에 둔다.
   · 포스터의 소실점(TSF.vp)에서 화면 앞쪽으로 흐르는 바닥 시안/마젠타 네온 광선
   · 5.6초마다 빛줄기 하나가 훅 지나가며 타이어 스파크가 튀고, 그 순간에만 엔진 소리가 낮게 울린다 */
var TSCAR={lastPass:-9,revAt:0};
function drawTitlePosterRush(g,W,H,t){
  var vp=TSF.vp||[W*0.5,H*0.60], i;
  g.save();
  g.globalCompositeOperation='lighter';
  /* 1) 바닥 네온 광선 — 소실점에서 앞쪽(아래)으로 뻗으며 흐른다 */
  for(i=0;i<10;i++){
    var side=(i&1)?1:-1;
    var k=(i>>1)/5;
    var ang=0.06+0.52*k;
    var ph=((t*(0.55+0.25*(i%3))+i*0.171)%1);
    var r0=H*(0.10+ph*1.05), r1=r0+H*(0.10+0.18*ph);
    var ddx=Math.cos(ang)*side, ddy=Math.sin(ang)*0.92+0.18;
    var x0=vp[0]+ddx*r0*1.25, y0=vp[1]+ddy*r0;
    var x1=vp[0]+ddx*r1*1.25, y1=vp[1]+ddy*r1;
    var al=(1-ph)*(0.10+0.34*ph);
    var lg=g.createLinearGradient(x0,y0,x1,y1);
    var col=(i%4===0)?'255,120,205':'80,235,255';
    lg.addColorStop(0,'rgba('+col+',0)');
    lg.addColorStop(0.55,'rgba('+col+','+al.toFixed(3)+')');
    lg.addColorStop(1,'rgba('+col+',0)');
    g.strokeStyle=lg; g.lineWidth=1.4+ph*2.6;
    g.beginPath(); g.moveTo(x0,y0); g.lineTo(x1,y1); g.stroke();
  }
  /* 2) 5.6초마다 빛줄기 하나가 훅 — 차 모양은 없다 */
  var per=5.6, sp=t%per, dur=0.72;
  if(sp<dur){
    var pr=sp/dur, hot=Math.sin(Math.PI*Math.min(1,pr*1.12));
    var yy=H*0.86-pr*H*0.05, xx=-0.2*W+pr*1.5*W;
    var rg=g.createRadialGradient(xx,yy,0,xx,yy,W*0.42);
    rg.addColorStop(0,'rgba(255,255,255,'+(0.50*hot).toFixed(3)+')');
    rg.addColorStop(0.4,'rgba(150,240,255,'+(0.22*hot).toFixed(3)+')');
    rg.addColorStop(1,'rgba(120,200,255,0)');
    g.fillStyle=rg;
    g.save(); g.translate(xx,yy); g.scale(2.4,0.9); g.translate(-xx,-yy);
    g.beginPath(); g.arc(xx,yy,W*0.42,0,TAU); g.fill(); g.restore();
    for(i=0;i<4;i++){
      var ty=yy+6+i*10, tx=xx-W*0.36-i*W*0.07;
      var tg=g.createLinearGradient(tx,ty,tx+W*0.80,ty);
      tg.addColorStop(0,'rgba(150,240,255,0)');
      tg.addColorStop(0.65,(i%2?'rgba(255,120,205,':'rgba(170,245,255,')+(0.30*hot).toFixed(3)+')');
      tg.addColorStop(1,'rgba(150,240,255,0)');
      g.strokeStyle=tg; g.lineWidth=2.2-i*0.4;
      g.beginPath(); g.moveTo(tx,ty); g.lineTo(tx+W*0.80,ty-W*0.012); g.stroke();
    }
    if(TSCAR.lastPass<0 || sp<TSCAR.lastPass){
      if(Snd.on && Snd.ctx && Snd.ctx.state==='running'){ engineRev(0.09,0.90); }
    }
  }
  g.restore();
  TSCAR.lastPass=sp;
}

""", 'title-poster-rush')

# ────────────────────────────────────────────────────────────────
# E) sw.js 캐시 키
# ────────────────────────────────────────────────────────────────
SW = ROOT + '/math-racing/sw.js'
w = io.open(SW, encoding='utf-8').read()
old_c = "const CACHE = 'math-racing-v55';   /* v55: 오리지널 3D 차량 9대 교체(hd/cars 9대 L/M + hd/rear 9종 WebP 덮어쓰기 — 캐시 키를 v55로 올려 구버전 실차 이미지가 캐시에 남지 않게) · 108개 프리셋 ALL HD 배경 매핑 · hd/videos/ 는 프리캐시 제외(누를 때만 스트리밍, v54와 동일) */"
new_c = "const CACHE = 'math-racing-v56';   /* v56: HD 배경 질주감 복원(갓길 밴드·F1 가드레일·길가 소품·파노라마 패럴랙스 1.28·호라이즌 배리어) · 차고/홈 HD 화보↔360° 토글 · HD 후면 자연 색조 · 타이틀 옛 차 오버레이 제거 — 캐시 키를 v56으로 올려 새 경로가 바로 반영되게 */"
assert w.count(old_c) == 1, 'sw cache anchor'
w = w.replace(old_c, new_c, 1)
io.open(SW, 'w', encoding='utf-8', newline='').write(w)
DONE.append('sw-cache')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('patch_v56 OK | steps %d | bytes %d -> %d' % (len(DONE), orig_len, len(s)))
print('  ' + ', '.join(DONE))
