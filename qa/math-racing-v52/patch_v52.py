#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v51 → v52 패치 (index.html 문자열 치환, 앵커 개수 검증).
변경 요약
  1) MG_VER v52
  2) PRESET_ROWS + HD 경기장 4종(알프스 스노우·사쿠라 스프링·사막·네온 시티) + SCENE_EN
  3) HD.bg 4종 추가 · HD.car 고양이 3종(cat/catf1/catbubble) · HD.rear 4종(truck/suv/coupe/muscle)
  4) HD_PRESET_BG 매핑 8장면 + layoutScenes HD 스퍼트 7연전
  5) hdPanorama 하단 이음새 수정 — hdEdgeBot(열별 바닥색 띠 + 페더)
  6) CAR_TYPES 고양이 카트 3종(냥토이카=cat 유지) · id 기준 해금표 · colorsOnIdx
  7) buildMesh/PAINTERS/CART/drawWheelBody — catf1·catbubble → 고양이 카트 모델/그림
"""
import io, sys
P = '/workspace/work/tmp-mr-v50/math-racing/index.html'
s = io.open(P, encoding='utf-8').read()
orig = s
done = []

def rep(old, new, cnt=1, tag=''):
    global s
    c = s.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:140])
    s = s.replace(old, new, cnt)
    done.append(tag)

# 1) 버전
rep("var MG_VER='v51';", "var MG_VER='v52';", 1, 'ver')

# 2) PRESET_ROWS +4 (총 104)
rep("""  ['불꽃 스타디움','🎆','stadium','night','',{fireworks:1}]
];""",
"""  ['불꽃 스타디움','🎆','stadium','night','',{fireworks:1}],
  /* v52: assets2 HD F1 경기장 파노라마 4종 — HD 모드 결승 스퍼트에서만 순환(HD 끄면 v50.1과 동일) */
  ['알프스 스노우 서킷','🏔️','stadium','snow','snow'],
  ['사쿠라 스프링 그랑프리','🌸','stadium','candy','petal'],
  ['사막 스타디움','🏜️','stadium','gold',''],
  ['네온 시티 그랑프리','🌃','stadium','cyber','']
];""", 1, 'preset-rows')

rep("""  '불꽃 스타디움':'Fireworks Stadium'
};""",
"""  '불꽃 스타디움':'Fireworks Stadium',
  '알프스 스노우 서킷':'Alpine Snow GP',
  '사쿠라 스프링 그랑프리':'Sakura Spring GP',
  '사막 스타디움':'Desert Stadium',
  '네온 시티 그랑프리':'Neon City GP'
};""", 1, 'scene-en')

rep("/* 100가지 배경: [이름, 아이콘, 패밀리, 하늘, 날씨, 옵션] */",
    "/* 104가지 배경: [이름, 아이콘, 패밀리, 하늘, 날씨, 옵션] — v52에서 HD 경기장 4종 추가 */", 1, 'preset-comment')

# 3) HD 섹션 헤더 주석
rep("""   v51 HD 에셋 하이브리드 — HD F1 경기장 파노라마 3종 · HD 3D 쇼룸 차량 9종 · 후면 스프라이트 3종
   · work/math-racing-hd/assets 의 최적화 WebP 팩을 hd/ 로 배포 (M 티어 12장 + 후면 3장 = SW 프리캐시)""",
"""   v51 HD 에셋 하이브리드 — HD F1 경기장 파노라마 3종 · HD 3D 쇼룸 차량 9종 · 후면 스프라이트 3종
   v52 확장 — HD 경기장 4종 더(총 7종) · 고양이 카트 3종 HD 쇼룸(총 12종) · 후면 스프라이트 4종 더(총 7종)
   · work/math-racing-hd/assets(2) 의 최적화 WebP 팩을 hd/ 로 배포 (M 티어 19장 + 후면 7장 = SW 프리캐시)""", 1, 'hd-header')

# 4) HD.bg / HD.car / HD.rear
rep("""  bg:{
    'daylight-gp':  { f:'bg/daylight-gp',   hY:0.56, road:['#8d8172','#85796b'], rumble:['#f6f1e4','#c8442e'], lane:'#f7f2e4' },
    'sunset-gp':    { f:'bg/sunset-gp',     hY:0.65, road:['#c39a6c','#b98e64'], rumble:['#fff1dc','#bd4a2b'], lane:'#fff1d8' },
    'rain-night-gp':{ f:'bg/rain-night-gp', hY:0.65, road:['#161d25','#11171e'], rumble:['#d9e4f2','#b73a40'], lane:'#dbe7f6' }
  },
  car:{ truck:'cars/car-02-truck', suv:'cars/car-03-suv', sedan:'cars/car-04-sedan', coupe:'cars/car-05-coupe',
        sports:'cars/car-06-sports', race:'cars/car-07-race', muscle:'cars/car-08-muscle', ship:'cars/car-09-ship', goldf1:'cars/car-10-goldf1' },
  rear:{ sports:{ f:'rear/rear-sports', w:988, h:599, pad:16, clr:'red' },
         race:  { f:'rear/rear-race',   w:762, h:588, pad:16, clr:'cyan' },
         goldf1:{ f:'rear/rear-goldf1', w:876, h:565, pad:16, clr:'amber' } },""",
"""  bg:{
    'daylight-gp':  { f:'bg/daylight-gp',   hY:0.56, road:['#8d8172','#85796b'], rumble:['#f6f1e4','#c8442e'], lane:'#f7f2e4' },
    'sunset-gp':    { f:'bg/sunset-gp',     hY:0.65, road:['#c39a6c','#b98e64'], rumble:['#fff1dc','#bd4a2b'], lane:'#fff1d8' },
    'rain-night-gp':{ f:'bg/rain-night-gp', hY:0.65, road:['#161d25','#11171e'], rumble:['#d9e4f2','#b73a40'], lane:'#dbe7f6' },
    /* v52: assets2 HD 경기장 4종 — 도로 색은 각 파노라마 바닥 실측값 */
    'desert-stadium':  { f:'bg/desert-stadium',  hY:0.56, road:['#9a836c','#8d7761'], rumble:['#f3e7d2','#c14a2f'], lane:'#f6edd9' },
    'neon-city-gp':    { f:'bg/neon-city-gp',    hY:0.61, road:['#3b3c40','#2e2f33'], rumble:['#e6e8ec','#bd3d44'], lane:'#eef3fa' },
    'alpine-snow-gp':  { f:'bg/alpine-snow-gp',  hY:0.56, road:['#9b9fa4','#8f9499'], rumble:['#f2f5f8','#c7483b'], lane:'#ffffff' },
    'sakura-spring-gp':{ f:'bg/sakura-spring-gp', hY:0.62, road:['#b9afa8','#afa29a'], rumble:['#f7f2ec','#c9503f'], lane:'#ffffff' }
  },
  car:{ cat:'cars/cat-toy', catf1:'cars/cat-f1', catbubble:'cars/cat-bubble',
        truck:'cars/car-02-truck', suv:'cars/car-03-suv', sedan:'cars/car-04-sedan', coupe:'cars/car-05-coupe',
        sports:'cars/car-06-sports', race:'cars/car-07-race', muscle:'cars/car-08-muscle', ship:'cars/car-09-ship', goldf1:'cars/car-10-goldf1' },
  rear:{ sports:{ f:'rear/rear-sports', w:988, h:599, pad:16, clr:'red' },
         race:  { f:'rear/rear-race',   w:762, h:588, pad:16, clr:'cyan' },
         goldf1:{ f:'rear/rear-goldf1', w:876, h:565, pad:16, clr:'amber' },
         /* v52: assets2 후면 스프라이트 4종 — clr은 차체 리버리와 가장 가까운 팔레트 색 */
         truck: { f:'rear/rear-truck',  w:794, h:597, pad:16, clr:'midnight' },
         suv:   { f:'rear/rear-suv',    w:599, h:610, pad:16, clr:'mint' },
         coupe: { f:'rear/rear-coupe',  w:684, h:476, pad:16, clr:'midnight' },
         muscle:{ f:'rear/rear-muscle', w:742, h:528, pad:16, clr:'orange' } },""", 1, 'hd-tables')

rep("      for(k in this.rear) this.load('rear:'+k,this.rear[k].f,true);   /* 후면 3종 242KB — 부팅 때 전부 */",
    "      for(k in this.rear) this.load('rear:'+k,this.rear[k].f,true);   /* 후면 7종 524KB — 부팅 때 전부 */", 1, 'rear-comment')

rep("""/* HD 파노라마 매핑: 스타디움 계열 4장면만 (나머지 96장면은 기존 2D 연출 유지) */
var HD_PRESET_BG={ '챔피언 스타디움':'daylight-gp', '노을 스타디움':'sunset-gp', '밤 스타디움':'rain-night-gp', '불꽃 스타디움':'rain-night-gp' };""",
"""/* HD 파노라마 매핑: 스타디움 계열 8장면 (v52에서 assets2 4종 추가 — 나머지 96장면은 기존 2D 연출 유지) */
var HD_PRESET_BG={ '챔피언 스타디움':'daylight-gp', '노을 스타디움':'sunset-gp', '밤 스타디움':'rain-night-gp', '불꽃 스타디움':'rain-night-gp',
  '알프스 스노우 서킷':'alpine-snow-gp', '사쿠라 스프링 그랑프리':'sakura-spring-gp', '사막 스타디움':'desert-stadium', '네온 시티 그랑프리':'neon-city-gp' };""", 1, 'preset-bg-map')

# 5) 스퍼트 순서
rep("""  /* v51: HD 경기장이면 결승(챔피언 스타디움) 직전에 그랑프리 스퍼트 3연전 — 노을 → 밤 → 불꽃 스타디움.
     (HD를 끄면 v50.1과 똑같이 결승 스타디움 하나만 배치된다) */
  var sprint=[], i0, pj;
  if(HD.ok&&HD.on){
    var sn=['노을 스타디움','밤 스타디움','불꽃 스타디움'];""",
"""  /* v51: HD 경기장이면 결승(챔피언 스타디움) 직전에 그랑프리 스퍼트 — 노을 → 밤 → 불꽃 스타디움.
     v52: assets2 HD 경기장 4종을 더해 알프스 → 사쿠라 → 사막 → 노을 → 네온 시티 → 밤 → 불꽃 스타디움 순으로 달린 뒤 결승.
     (HD를 끄면 v50.1과 똑같이 결승 스타디움 하나만 배치된다) */
  var sprint=[], i0, pj;
  if(HD.ok&&HD.on){
    var sn=['알프스 스노우 서킷','사쿠라 스프링 그랑프리','사막 스타디움','노을 스타디움','네온 시티 그랑프리','밤 스타디움','불꽃 스타디움'];""", 1, 'sprint')

# 6) hdEdgeBot 삽입 + hdPanorama 하단 이음새 수정
rep("""/* HD 파노라마 한 장 — 지평선 정렬 · 좌우 패럴랙스.
   · 가로가 넓은 화면: 지평선(HORF)에 그림의 hY를 맞추며 화면을 꽉 채우는 최소 배율(커버-핏).
   · 세로로 긴 폰 화면: 파노라마 전체 폭이 보이도록 '밴드' 로 깔고(관중석·교각·개러지가 다 보인다),
     위는 그림 꼭대기 하늘색으로 이어 칠하고 아래는 그림 바닥 아스팔트를 이어 늘린다. */""",
"""/* v52: 파노라마 바닥 가장자리 색 — 열별 평균 1px 띠(strip)와, 맨 아래 몇 줄을 짧게 겹칠 페더(feather).
   · strip: 맨 아래 몇 줄을 64열로 평균 내고 가로 3탭 스무딩 → 세로로 이어 깔아도 세로 줄무늬가 생기지 않는다.
   · feather: 맨 아래 약 5.5%를 256×40 으로 담고 위는 진하게, 아래로 갈수록 투명하게 마스크 → 질감이 자연히 사라진다. */
function hdEdgeBot(im){
  if(im.__hdBot) return im.__hdBot;
  var iw=im.naturalWidth||im.width, ih=im.naturalHeight||im.height;
  var out={ w:64, fw:256, fh:40, strip:null, feather:null };
  try{
    var cw=64, rows=Math.max(2,Math.round(ih*0.006));
    var c=document.createElement('canvas'); c.width=cw; c.height=1;
    var g=c.getContext('2d');
    g.imageSmoothingEnabled=true; g.imageSmoothingQuality='high';
    g.drawImage(im, 0, ih-rows, iw, rows, 0, 0, cw, 1);
    var d=g.getImageData(0,0,cw,1), p=d.data, src=new Uint8ClampedArray(p), i, j;
    for(i=0;i<cw;i++){
      var a=Math.max(0,i-1), b=Math.min(cw-1,i+1);
      for(j=0;j<3;j++) p[i*4+j]=Math.round((src[a*4+j]+src[i*4+j]*2+src[b*4+j])/4);
    }
    g.putImageData(d,0,0);
    out.strip=c;
    var fr=Math.max(3, Math.round(ih*0.055));
    var fc=document.createElement('canvas'); fc.width=out.fw; fc.height=out.fh;
    var fg=fc.getContext('2d');
    fg.imageSmoothingEnabled=true; fg.imageSmoothingQuality='high';
    fg.drawImage(im, 0, ih-fr, iw, fr, 0, 0, out.fw, out.fh);
    fg.globalCompositeOperation='destination-in';
    var m=fg.createLinearGradient(0,0,0,out.fh);
    m.addColorStop(0,'rgba(0,0,0,1)'); m.addColorStop(0.34,'rgba(0,0,0,.72)');
    m.addColorStop(0.70,'rgba(0,0,0,.26)'); m.addColorStop(1,'rgba(0,0,0,0)');
    fg.fillStyle=m; fg.fillRect(0,0,out.fw,out.fh);
    fg.globalCompositeOperation='source-over';
    out.feather=fc;
  }catch(e){ out.strip=null; out.feather=null; }
  im.__hdBot=out; return out;
}
/* HD 파노라마 한 장 — 지평선 정렬 · 좌우 패럴랙스.
   · 가로가 넓은 화면: 지평선(HORF)에 그림의 hY를 맞추며 화면을 꽉 채우는 최소 배율(커버-핏).
   · 세로로 긴 폰 화면: 파노라마 전체 폭이 보이도록 '밴드' 로 깔고(관중석·교각·개러지가 다 보인다),
     위는 그림 꼭대기 하늘색으로 이어 칠하고 아래는 그림 바닥색을 부드럽게 이어 깐다. */""", 1, 'edgebot')

rep("""    /* 아래: 그림 바닥 아스팔트를 이어 늘려 가까운 노면처럼 */
    var yb=dyB+bh;
    if(yb<H-0.5){
      var sh=Math.max(2,Math.round(ih*0.06));
      ctx.drawImage(im, 0, ih-sh, iw, sh, dxB, yb-1, bw, H-yb+2);
      var dg=ctx.createLinearGradient(0,yb,0,H);
      dg.addColorStop(0,'rgba(0,0,0,0)'); dg.addColorStop(1,'rgba(0,0,0,.22)');
      ctx.fillStyle=dg; ctx.fillRect(0,yb-1,W,H-yb+2);
    }
    ctx.drawImage(im, dxB, dyB, bw, bh);
    /* 꼭대기 가장자리를 하늘색으로 부드럽게 페이드(지붕이 잘린 자리를 감춘다) */""",
"""    /* 아래: v52 이음새 수정 — 맨 아래 6%를 세로로 길게 늘리던 방식은 아스팔트 결이 세로 줄무늬로 보였다.
       ① 파노라마 바닥 가장자리 색(열별 평균 띠)을 세로로 이어 깔고 → ② 맨 아래 몇 줄을 짧게 페더로 겹쳐
       질감을 잇고 → ③ 가까울수록 살짝 어둡게 덮는다. 파노라마와 바닥 사이에 경계선이 생기지 않는다. */
    var yb=dyB+bh;
    var below=(yb<H-0.5);
    var bot=below?hdEdgeBot(im):null;
    if(below){
      if(bot&&bot.strip) ctx.drawImage(bot.strip, 0,0,bot.w,1, dxB, yb-1, bw, H-yb+2);
      else { var sh0=Math.max(2,Math.round(ih*0.03)); ctx.drawImage(im, 0, ih-sh0, iw, sh0, dxB, yb-1, bw, H-yb+2); }
    }
    ctx.drawImage(im, dxB, dyB, bw, bh);
    if(below){
      if(bot&&bot.feather){
        var fh=clamp(Math.round(bh*0.09), 10, 26); fh=Math.min(fh, H-yb+1);
        ctx.drawImage(bot.feather, 0,0,bot.fw,bot.fh, dxB, yb-0.5, bw, fh);
      }
      var dg=ctx.createLinearGradient(0,yb,0,H);
      dg.addColorStop(0,'rgba(0,0,0,0)'); dg.addColorStop(1,'rgba(0,0,0,.22)');
      ctx.fillStyle=dg; ctx.fillRect(0,yb-1,W,H-yb+2);
    }
    /* 꼭대기 가장자리를 하늘색으로 부드럽게 페이드(지붕이 잘린 자리를 감춘다) */""", 1, 'panorama-bottom')

# 7) 고양이 카트 3종
rep("/* 차 10종 — 앞 차의 색 10개를 다 채우면 다음 차가 열린다(아래 CAR_THRESHOLD 참고). */\nvar CAR_TYPES=[\n  { id:'cat',    label:'Cat Kart',   ko:'고양이 카트', icon:'🐱', note:'포실포실 수염 + 고양이 귀 · 처음부터 색 10개' },\n  { id:'truck',  label:'Truck',      ko:'트럭',     icon:'🚚', note:'적재함 + 이중 뒷바퀴 · 처음부터 색 2개' },",
"""/* 차 12종 — 앞 차의 색 10개를 다 채우면 다음 차가 열린다(아래 CAR_UNLOCK_BY_ID 참고). */
var CAR_TYPES=[
  /* v52: 고양이 카트 3종 — 1번 id 'cat'(냥토이카)은 기존 저장값 그대로 이어 쓴다 · 셋 다 처음부터 색 10개 */
  { id:'cat',    label:'Kitty Toy Kart',    ko:'냥토이카', icon:'🐱', note:'파스텔 토이 카트 · 발바닥 바퀴 · 처음부터 색 10개' },
  { id:'catf1',  label:'Kitty F1 Kart',     ko:'냥F1카',   icon:'🏎️', note:'회색 브숏 미니 F1 · 별무늬 · 처음부터 색 10개' },
  { id:'catbubble', label:'Kitty Bubble Kart', ko:'냥버블카', icon:'🫧', note:'유리 돔 + 네온 귀·꼬리 · 처음부터 색 10개' },
  { id:'truck',  label:'Truck',      ko:'트럭',     icon:'🚚', note:'적재함 + 이중 뒷바퀴 · 처음부터 색 2개' },""", 1, 'car-types')

rep("""var CAR_SIGNATURE={
  cat:'pink', truck:'midnight', suv:'mint', sedan:'pearl', coupe:'red',
  sports:'orange', race:'cyan', muscle:'lime', ship:'violet', goldf1:'amber'
};""",
"""var CAR_SIGNATURE={
  cat:'pink', catf1:'pink', catbubble:'cyan', truck:'midnight', suv:'mint', sedan:'pearl', coupe:'red',
  sports:'orange', race:'cyan', muscle:'lime', ship:'violet', goldf1:'amber'
};""", 1, 'signature')

rep("""var CAR_THRESHOLD=[0,0];   /* 1번 트럭 · 2번 SUV는 처음부터 열려 있다 */
(function(){
  var i;
  for(i=2;i<CAR_TYPES.length;i++) CAR_THRESHOLD[i]=8+9*(i-2);   /* SUV 8 · 세단 17 … 황금F1 71 */
})();""",
"""/* v52: 해금 기준을 순서(인덱스)가 아니라 차 id로 고정한다 — 고양이 카트 3종이 앞에 끼어도
   기존 차의 해금 시점(트럭 0 · SUV 8 · 세단 17 … 황금F1 71)은 그대로다. 고양이 카트 3종은 처음부터 10색 전부. */
var CAR_UNLOCK_BY_ID={ cat:0, catf1:0, catbubble:0, truck:0, suv:8, sedan:17, coupe:26, sports:35, race:44, muscle:53, ship:62, goldf1:71 };
var CAR_THRESHOLD=[];
function isKittyCar(id){ return id==='cat'||id==='catf1'||id==='catbubble'; }
(function(){
  for(var i=0;i<CAR_TYPES.length;i++) CAR_THRESHOLD[i]=CAR_UNLOCK_BY_ID[CAR_TYPES[i].id]||0;
})();""", 1, 'threshold')

rep("""function colorsOnIdx(i){
  if(testUnlockAll()) return COLORS.length;
  var cr=creditsNow();
  if(i<=0) return COLORS.length;
  if(i===1) return Math.min(COLORS.length,2+cr);
  var t=CAR_THRESHOLD[i]||0;
  if(cr<t) return 0;
  return Math.min(COLORS.length,1+(cr-t));
}""",
"""function colorsOnIdx(i){
  if(testUnlockAll()) return COLORS.length;
  var c=CAR_TYPES[i]||CAR_TYPES[0];
  var cr=creditsNow();
  if(isKittyCar(c.id)) return COLORS.length;          /* v52: 고양이 카트 3종 — 처음부터 10색 */
  if(c.id==='truck') return Math.min(COLORS.length,2+cr);
  var t=CAR_THRESHOLD[i]||0;
  if(cr<t) return 0;
  return Math.min(COLORS.length,1+(cr-t));
}""", 1, 'colorsOnIdx')

# 8) 3D 모델 · 2D 그림 · 무게 · 핸들
rep("""function buildMesh(type){
  if(MESH_CACHE[type]) return MESH_CACHE[type];
  var M={v:[],f:[],p:[]};
  if(type==='cat') carCat(M);""",
"""function buildMesh(type){
  /* v52: 냥F1카·냥버블카는 360° 무대·게임 스프라이트에서도 고양이 카트 3D 모델을 그대로 쓴다 */
  if(type==='catf1'||type==='catbubble') type='cat';
  if(MESH_CACHE[type]) return MESH_CACHE[type];
  var M={v:[],f:[],p:[]};
  if(type==='cat') carCat(M);""", 1, 'buildMesh')

rep("""var PAINTERS={ sports:pSports, race:pRacing, sedan:pSedan, suv:pSuv, truck:pTruck,
                coupe:pCoupe, muscle:pMuscle,
                cat:pCat, ship:pShip, goldf1:pGoldF1 };""",
"""var PAINTERS={ sports:pSports, race:pRacing, sedan:pSedan, suv:pSuv, truck:pTruck,
                coupe:pCoupe, muscle:pMuscle,
                cat:pCat, catf1:pCat, catbubble:pCat, ship:pShip, goldf1:pGoldF1 };""", 1, 'painters')

rep("""  cat:   { bounce:1.04 },""",
"""  cat:   { bounce:1.04 },
  catf1: { bounce:1.20 },
  catbubble: { bounce:1.04 },""", 1, 'cart-bounce')

rep("  var paw=(id==='cat');", "  var paw=(id==='cat'||id==='catf1'||id==='catbubble');", 1, 'paw')

rep("/* 차고 선택 카드 — HD 쇼룸 썸네일 9종 (10번 고양이 카트는 기존 아이콘) */",
    "/* 차고 선택 카드 — HD 쇼룸 썸네일 12종 (v52: 고양이 카트 3종 포함) */", 1, 'css-comment')

# 9) QA 훅: 밴드 모드 여부·바닥 가장자리(이음새 검수용)를 __mgr.hd() 로 읽을 수 있게
rep("""    hd:function(){ return { on:HD.on, ok:HD.ok, L:HD.L, rdy:HD.rdy, drawn:window.__hdSkyDrawn===true, info:window.__hdSkyInfo||null,""",
"""    hd:function(){ return { on:HD.on, ok:HD.ok, L:HD.L, rdy:HD.rdy, drawn:window.__hdSkyDrawn===true, info:window.__hdSkyInfo||null,
                            band:(H>W*1.35), edgeBot:(function(){ var im=HD.img['bg:'+((window.__hdSkyInfo||{}).a||'')]; return !!(im&&im.__hdBot&&im.__hdBot.strip); })(),""", 1, 'mgr-hd-hook')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('PATCH_V52 OK | ops', len(done), '| bytes', len(orig), '->', len(s), '|', ', '.join(done))
