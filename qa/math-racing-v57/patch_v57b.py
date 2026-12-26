#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v57 추가(현정님 16:14 스티어링): 차고·홈 HD 화보 10색 리컬러.
  · 색을 골라도 자동으로 360° 저폴리 3D 로 튀지 않는다 — 언제나 고화질 HD 화보(기본)
  · HD 화보 사진(hd/cars/car-*.webp) 속 차체 페인트 픽셀만 골라 고른 색으로 리컬러
  · 360° 토글은 사용자가 직접 눌렀을 때만
"""
import io
R = '/workspace/work/tmp-mr-v50/math-racing/'
p = R + 'index.html'
s = io.open(p, encoding='utf-8').read()
done = []
def rep(old, new, cnt=1, tag=''):
    global s
    c = s.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:140])
    s = s.replace(old, new, cnt)
    done.append(tag)

# 1) HD 객체에 캐시 필드
rep("  on:false, ok:false, L:false, inited:false, base:'hd/', img:{}, rdy:{}, spr:{},",
    "  on:false, ok:false, L:false, inited:false, base:'hd/', img:{}, rdy:{}, spr:{}, heroCache:{}, heroStat:{},",
    1, 'hd-fields')

# 2) HD 화보 리컬러 함수 (hdRecolorSprite 뒤, hdRearSprite 앞)
JS = r'''/* ---------- v57: HD 화보 10색 리컬러 ----------
   v56은 리버리와 다른 색을 고르면 곧바로 360° 저폴리 3D 로 튀어(각진 박스 트럭) 멋진 HD 화보와 딴판이 됐다.
   v57은 차고·홈 히어로의 HD 화보 사진(hd/cars/car-*.webp) 속 '차체 페인트 픽셀'만 골라 색상(H)·채도(S)를
   바꾸고 밝기 구조·금속·타이어·유리·스튜디오 조명은 그대로 둔다. 결과는 (차, 색)마다 한 번만 계산해 캐시.
   · 유채색 페인트 차: 기준 페인트 색상 ±win° 안의 진한 픽셀
   · 펄 화이트 차(sedan·ship): 밝고 무채색인 차체 픽셀
   · 펄 화이트를 고르면 유채색 차는 은백 펄로 */
var HD_HERO_PAINT={
  truck:    { hex:'#1f8fd8', win:20, sMin:0.28, vMin:0.30 },
  suv:      { hex:'#19b584', win:26, sMin:0.25, vMin:0.28 },
  sedan:    { pear:1 },
  coupe:    { hex:'#2f6fd0', win:19, sMin:0.30, vMin:0.32 },
  sports:   { hex:'#e5372e', win:24, sMin:0.30, vMin:0.30 },
  race:     { hex:'#22b8e6', win:22, sMin:0.25, vMin:0.28 },
  muscle:   { hex:'#e2571b', win:20, sMin:0.30, vMin:0.28 },
  ship:     { pear:1 },
  goldf1:   { hex:'#e0aa2a', win:22, sMin:0.28, vMin:0.26 },
  cat:      { hex:'#ff6aa8', win:22, sMin:0.22, vMin:0.42 },
  catf1:    { hex:'#ff6aa8', win:20, sMin:0.22, vMin:0.42 },
  catbubble:{ hex:'#ff6aa8', win:20, sMin:0.22, vMin:0.42 }
};
function hdHeroRecolorUrl(id, colId){
  if(!HD.ok||!HD.on||!HD.car||!HD.car[id]) return '';
  var key=id+'|'+colId;
  if(HD.heroCache[key]) return HD.heroCache[key];
  var im=HD.carImg(id); if(!im) return '';
  var cfg=HD_HERO_PAINT[id]||{ hex:'#e2571b', win:22, sMin:0.25, vMin:0.30 };
  var col=colorOf(colId), tA=hex2rgb(col.hex||'#ff2e7e'), thsv=rgb2hsv1(tA[0]/255,tA[1]/255,tA[2]/255), th=thsv[0], ts=thsv[1], tv=thsv[2];
  var w=im.naturalWidth||im.width||0, h=im.naturalHeight||im.height||0;
  if(!w||!h) return '';
  var MAXW=1100; if(w>MAXW){ h=Math.round(h*MAXW/w); w=MAXW; }
  var cv=document.createElement('canvas'); cv.width=w; cv.height=h;
  var g=cv.getContext('2d'); if(!g) return '';
  g.imageSmoothingEnabled=true; g.imageSmoothingQuality='high';
  try{ g.drawImage(im,0,0,w,h); }catch(e){ return ''; }
  var img; try{ img=g.getImageData(0,0,w,h); }catch(e){ return ''; }
  var d=img.data, n=w*h, i, c, dh, sel=new Uint8Array(n), cnt=0, sumV=0, k=0.94, j;
  if(cfg.pear){
    if(ts<0.20){ HD.heroCache[key]=HD.carUrl(id); return HD.heroCache[key]; }
    for(i=0;i<n;i++){
      c=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
      if(c[1]<=0.20 && c[2]>=0.45){ sel[i]=1; cnt++; sumV+=c[2]; }
    }
    if(cnt){
      k=0.92;
      for(i=0;i<n;i++){
        if(!sel[i]) continue;
        c=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
        var k1=clamp((c[2]-0.45)/0.35,0.15,1.0);
        var ns=clamp(ts*0.85*k1,0.10,0.95), nv=clamp(c[2]*(0.55+0.45*tv),0,1);
        var o=hsv2rgb1(th,ns,nv);
        d[i*4]  =Math.round(d[i*4]  +(o[0]-d[i*4])*k);
        d[i*4+1]=Math.round(d[i*4+1]+(o[1]-d[i*4+1])*k);
        d[i*4+2]=Math.round(d[i*4+2]+(o[2]-d[i*4+2])*k);
      }
    }
  } else {
    var bA=hex2rgb(cfg.hex), bhsv=rgb2hsv1(bA[0]/255,bA[1]/255,bA[2]/255), bh=bhsv[0], win=(cfg.win||22)/360, bs=bhsv[1];
    for(i=0;i<n;i++){
      c=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
      if(c[1]<cfg.sMin||c[2]<cfg.vMin) continue;
      dh=Math.abs(c[0]-bh); if(dh>0.5) dh=1-dh;
      if(dh>win) continue;
      sel[i]=1; cnt++; sumV+=c[2];
    }
    if(cnt){
      var meanV=sumV/cnt;
      if(ts<0.20){                      /* 유채색 차 → 펄 화이트 */
        k=0.90;
        for(i=0;i<n;i++){
          if(!sel[i]) continue;
          c=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
          var ns2=clamp(c[1]*0.10,0.01,0.12), nv2=clamp(c[2]*(0.62+0.55*tv),0,1);
          var o2=hsv2rgb1(th,ns2,nv2);
          d[i*4]  =Math.round(d[i*4]  +(o2[0]-d[i*4])*k);
          d[i*4+1]=Math.round(d[i*4+1]+(o2[1]-d[i*4+1])*k);
          d[i*4+2]=Math.round(d[i*4+2]+(o2[2]-d[i*4+2])*k);
        }
      } else {
        var gain=Math.min(3.2,Math.max(0.85,0.80*tv/Math.max(0.12,meanV)));
        var sGain=ts/Math.max(bs,0.15);
        for(i=0;i<n;i++){
          if(!sel[i]) continue;
          c=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
          var ns3=clamp(c[1]*sGain,0.25,1.0), nv3=clamp(c[2]*gain,0,1);
          var o3=hsv2rgb1(th,ns3,nv3);
          d[i*4]  =Math.round(d[i*4]  +(o3[0]-d[i*4])*k);
          d[i*4+1]=Math.round(d[i*4+1]+(o3[1]-d[i*4+1])*k);
          d[i*4+2]=Math.round(d[i*4+2]+(o3[2]-d[i*4+2])*k);
        }
      }
    }
  }
  g.putImageData(img,0,0);
  var url=''; try{ url=cv.toDataURL('image/jpeg',0.90); }catch(e){ url=''; }
  if(!url||url.length<64) return '';
  /* 검수 통계: 바뀐(선택된) 픽셀 비율 · 결과 사진의 유채색 픽셀 중 목표 색상 계열 비율 */
  var post=0, sat=0;
  for(i=0;i<n;i+=7){
    c=rgb2hsv1(d[i*4]/255,d[i*4+1]/255,d[i*4+2]/255);
    if(c[1]>=0.25&&c[2]>=0.12){ sat++; dh=Math.abs(c[0]-th); if(dh>0.5) dh=1-dh; if(dh<=28/360) post++; }
  }
  HD.heroStat[key]={ w:w, h:h, n:n, picked:cnt, pickedFrac:Math.round(cnt/Math.max(1,n)*1000)/1000, sat:sat, tgtHueFrac:Math.round(post/Math.max(1,sat)*1000)/1000, len:url.length, pear:!!cfg.pear };
  HD.heroCache[key]=url;
  return url;
}
/* 차고·홈 HD 화보에 띄울 사진 주소 — 리버리 색 그대로면 원본 webp, 다른 색이면 리컬러한 화보 */
function hdHeroPhotoSrc(id, colId){
  if(!HD.ok||!HD.on||!id||!HD.car[id]||!HD.rdy['car:'+id]) return '';
  var e=HD.rear[id];
  if(e && e.clr===colId) return HD.carUrl(id);
  var u=''; try{ u=hdHeroRecolorUrl(id,colId); }catch(err){ u=''; }
  return u||HD.carUrl(id);
}
'''
rep("/* HD 후면 스프라이트 — 오리지널 차량 12종. 고른 색이 리버리와 다르면 차체 색조를 바꾼다. */",
    JS + "/* HD 후면 스프라이트 — 오리지널 차량 12종. 고른 색이 리버리와 다르면 차체 색조를 바꾼다. */", 1, 'hero-recolor-fn')

# 3) HD.view 기본 = 언제나 화보(사진). 색/차 선택으로 자동 360 전환하지 않는다.
rep('''function hdHeroViewInit(){
  if(HD.view.init) return;
  HD.view.init=true;
  var m=hdLiveryMatch(CFG.car, CFG.color);
  HD.view.hero=m; HD.view.home=m;
}''',
'''function hdHeroViewInit(){
  if(HD.view.init) return;
  HD.view.init=true;
  HD.view.hero=true; HD.view.home=true;     /* v57: 기본은 언제나 HD 화보(사진) — 360°는 사용자가 토글을 눌렀을 때만 */
}''', 1, 'hero-init')
rep('''function hdV56PickColor(){
  HD.view.init=true; HD.view.hero=false; HD.view.home=false;     /* 고른 색은 고정 리버리 사진에 없다 → 실시간 360° 3D */
}
function hdV56PickCar(id){
  HD.view.init=true;
  var m=hdLiveryMatch(id, CFG.color);
  HD.view.hero=m; HD.view.home=m;
}''',
'''function hdV56PickColor(){
  /* v57: 색을 골라도 보던 화면 그대로 — HD 화보는 고른 색으로 사진 속 차체를 직접 리컬러한다 (자동 360° 전환 없음) */
  HD.view.init=true;
}
function hdV56PickCar(id){
  /* v57: 차를 바꿔도 HD 화보 유지 (기본값 photo) */
  HD.view.init=true;
}''', 1, 'hero-pick')

# 4) hdSyncStage / hdSyncHome — 리컬러 화보 주소 사용
rep('''  if(img){
    if(hero){ var src=HD.carUrl(id); if(img.getAttribute('data-src')!==src){ img.src=src; img.setAttribute('data-src',src); } }
    else if(img.getAttribute('data-src')){ img.removeAttribute('src'); img.removeAttribute('data-src'); }
  }
  st.classList.toggle('hdOn',hero);
  hdPaintToggle(document.getElementById('hdToggleBtn'), document.getElementById('hdToggleTxt'), can, hero);''',
'''  if(img){
    if(hero){ var src=hdHeroPhotoSrc(id, stageColorId()); if(src && img.getAttribute('data-src')!==src){ img.src=src; img.setAttribute('data-src',src); } }
    else if(img.getAttribute('data-src')){ img.removeAttribute('src'); img.removeAttribute('data-src'); }
  }
  st.classList.toggle('hdOn',hero);
  hdPaintToggle(document.getElementById('hdToggleBtn'), document.getElementById('hdToggleTxt'), can, hero);''', 1, 'sync-stage')
rep('''  if(img){
    if(hero){ var src=HD.carUrl(id); if(img.getAttribute('data-src')!==src){ img.src=src; img.setAttribute('data-src',src); } }
    else if(img.getAttribute('data-src')){ img.removeAttribute('src'); img.removeAttribute('data-src'); }
  }
  st.classList.toggle('hdOn',hero);
  hdPaintToggle(document.getElementById('hdHomeToggle'), document.getElementById('hdHomeToggleTxt'), can, hero);''',
'''  if(img){
    if(hero){ var src=hdHeroPhotoSrc(id, CFG.color); if(src && img.getAttribute('data-src')!==src){ img.src=src; img.setAttribute('data-src',src); } }
    else if(img.getAttribute('data-src')){ img.removeAttribute('src'); img.removeAttribute('data-src'); }
  }
  st.classList.toggle('hdOn',hero);
  hdPaintToggle(document.getElementById('hdHomeToggle'), document.getElementById('hdHomeToggleTxt'), can, hero);''', 1, 'sync-home')

# 5) __mgr hd(): heroSrc 축약 + heroProbe
rep("hero:hdStageHeroOn(), heroSrc:(function(){var im=$('#hdHero'); return im?(im.getAttribute('src')||''):'';})(),",
    "hero:hdStageHeroOn(), heroSrc:(function(){var im=$('#hdHero'); var s=im?(im.getAttribute('src')||''):''; return s.length>120?s.slice(0,120):s;})(), heroData:(function(){var im=$('#hdHero'); return !!(im&&(im.getAttribute('src')||'').indexOf('data:')===0);})(), heroStat:HD.heroStat||{},",
    1, 'mgr-hd')

# 6) __mgr: hdHeroProbe
rep('''    hdRearProbe:function(type,hex){''',
'''    /* v57 검수용: HD 화보 리컬러 — 차+색의 리컬러 화보 주소와 픽셀 통계(바뀐 픽셀 비율 · 목표 색상 계열 비율) */
    hdHeroProbe:function(id,colId,hex){
      var e=HD.rear[id]||null;
      if(hex && colId==='__hex'){ /* 임의 hex 검사용 */ }
      var key=id+'|'+colId;
      var src=hdHeroPhotoSrc(id, colId);
      var st=HD.heroStat[key]||null;
      if(!st && src){ var r,g,c,dd,n=0,post=0,sat=0;
        try{
          r=new Image(); r.src=src;
          var im=HD.carImg(id);
          /* 통계가 없으면(원본 webp 또는 캐시) — 결과 픽셀을 다시 읽어 잰다 */
          var cv=document.createElement('canvas'); cv.width=im.naturalWidth; cv.height=im.naturalHeight;
          g=cv.getContext('2d'); g.drawImage(r,0,0);
          dd=g.getImageData(0,0,cv.width,cv.height).data; n=cv.width*cv.height;
          var tA=hex2rgb(colorOf(colId).hex), th=rgb2hsv1(tA[0]/255,tA[1]/255,tA[2]/255)[0];
          for(var i=0;i<n;i+=7){ c=rgb2hsv1(dd[i*4]/255,dd[i*4+1]/255,dd[i*4+2]/255); if(c[1]>=0.25&&c[2]>=0.12){ sat++; var dh=Math.abs(c[0]-th); if(dh>0.5) dh=1-dh; if(dh<=28/360) post++; } }
          st={ n:n, sat:sat, tgtHueFrac:Math.round(post/Math.max(1,sat)*1000)/1000, cached:false };
        }catch(err){ st={ err:String(err).slice(0,80) }; }
      }
      return { id:id, col:colId, livery:(e?e.clr:null), isLivery:!!(e&&e.clr===colId), src:src?(src.length>120?src.slice(0,120):src):'', data:src.indexOf('data:')===0, stat:st, cacheKeys:Object.keys(HD.heroCache||{}) };
    },
    hdRearProbe:function(type,hex){''', 1, 'mgr-probe')

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('patch_v57b ok | steps', len(done), '|', done)
