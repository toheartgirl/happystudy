#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v52 → v53 패치 (index.html 문자열 치환, 앵커 개수 검증).
변경 요약
  1) MG_VER v53
  2) PRESET_ROWS +4 (산호 해안·정글 유적·화산 야간·은하 아레나 — 총 108) + SCENE_EN
  3) HD.bg 11종: 지평선 실측 hY + cut(사진 자르는 선) + 새 경기장 4종 팔레트
  4) HD.rear 12종: assets3 후면 스프라이트 5종(cat·catf1·catbubble·sedan·ship) + ship wf
  5) HD_PRESET_BG 12장면 + 결승 스퍼트 11연전
  6) hdEdgeBot → hdGround(갓길 톤) + hdPanorama: 지평선 위쪽만 사진, 아래는 갓길 그라디언트 (이중 도로 제거)
  7) paintCar: hdSpr.wf 배율 (ship 가로 긴 스프라이트 접지폭 기준 스케일)
  8) QA 훅: edgeBot → ground/cut/hY
"""
import io

P = '/workspace/work/tmp-mr-v50/math-racing/index.html'
s = io.open(P, encoding='utf-8').read()
orig = s
done = []


def rep(old, new, cnt=1, tag=''):
    global s
    c = s.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:160])
    s = s.replace(old, new, cnt)
    done.append(tag)


# 1) 버전
rep("var MG_VER='v52';", "var MG_VER='v53';", 1, 'ver')

# 2) PRESET_ROWS +4 (총 108) + SCENE_EN
rep("""  /* v52: assets2 HD F1 경기장 파노라마 4종 — HD 모드 결승 스퍼트에서만 순환(HD 끄면 v50.1과 동일) */
  ['알프스 스노우 서킷','🏔️','stadium','snow','snow'],
  ['사쿠라 스프링 그랑프리','🌸','stadium','candy','petal'],
  ['사막 스타디움','🏜️','stadium','gold',''],
  ['네온 시티 그랑프리','🌃','stadium','cyber','']
];""",
"""  /* v52: assets2 HD F1 경기장 파노라마 4종 — HD 모드 결승 스퍼트에서만 순환(HD 끄면 v50.1과 동일) */
  ['알프스 스노우 서킷','🏔️','stadium','snow','snow'],
  ['사쿠라 스프링 그랑프리','🌸','stadium','candy','petal'],
  ['사막 스타디움','🏜️','stadium','gold',''],
  ['네온 시티 그랑프리','🌃','stadium','cyber',''],
  /* v53: assets4 HD F1 경기장 파노라마 4종 — HD 모드 결승 스퍼트에서만 순환(HD 끄면 v50.1과 동일) */
  ['산호 해안 그랑프리','🏝️','stadium','day',''],
  ['정글 유적 서킷','🏛️','stadium','day',''],
  ['화산 야간 그랑프리','🌋','stadium','night','ember'],
  ['은하 아레나','🌌','stadium','space','']
];""", 1, 'preset-rows')

rep("""  '사쿠라 스프링 그랑프리':'Sakura Spring GP',
  '사막 스타디움':'Desert Stadium',
  '네온 시티 그랑프리':'Neon City GP'
};""",
"""  '사쿠라 스프링 그랑프리':'Sakura Spring GP',
  '사막 스타디움':'Desert Stadium',
  '네온 시티 그랑프리':'Neon City GP',
  '산호 해안 그랑프리':'Coral Coast GP',
  '정글 유적 서킷':'Jungle Ruin Circuit',
  '화산 야간 그랑프리':'Volcano Night GP',
  '은하 아레나':'Galaxy Arena'
};""", 1, 'scene-en')

rep("/* 104가지 배경: [이름, 아이콘, 패밀리, 하늘, 날씨, 옵션] — v52에서 HD 경기장 4종 추가 */",
    "/* 108가지 배경: [이름, 아이콘, 패밀리, 하늘, 날씨, 옵션] — v53에서 HD 경기장 4종 더 추가 */", 1, 'preset-comment')

# 3) HD 섹션 헤더 + HD.bg + HD.rear + init 주석 + HD_PRESET_BG
rep("""   v51 HD 에셋 하이브리드 — HD F1 경기장 파노라마 3종 · HD 3D 쇼룸 차량 9종 · 후면 스프라이트 3종
   v52 확장 — HD 경기장 4종 더(총 7종) · 고양이 카트 3종 HD 쇼룸(총 12종) · 후면 스프라이트 4종 더(총 7종)
   · work/math-racing-hd/assets(2) 의 최적화 WebP 팩을 hd/ 로 배포 (M 티어 19장 + 후면 7장 = SW 프리캐시)""",
"""   v51 HD 에셋 하이브리드 — HD F1 경기장 파노라마 3종 · HD 3D 쇼룸 차량 9종 · 후면 스프라이트 3종
   v52 확장 — HD 경기장 4종 더(총 7종) · 고양이 카트 3종 HD 쇼룸(총 12종) · 후면 스프라이트 4종 더(총 7종)
   v53 확장 — HD 경기장 4종 더(총 11종) · 후면 스프라이트 5종 더(총 12종 = 전 차량) · 이중 도로 제거(지평선 아래 갓길 그라디언트)
   · work/math-racing-hd/assets(2,3,4) 의 최적화 WebP 팩을 hd/ 로 배포 (M 티어 23장 + 후면 12장 = SW 프리캐시)""", 1, 'hd-header')

rep("""  /* hY: 그림의 지평선 y 비율(실측). road/rumble/lane: HD 경기장에서 도로에 쓰는 색 */
  bg:{
    'daylight-gp':  { f:'bg/daylight-gp',   hY:0.56, road:['#8d8172','#85796b'], rumble:['#f6f1e4','#c8442e'], lane:'#f7f2e4' },
    'sunset-gp':    { f:'bg/sunset-gp',     hY:0.65, road:['#c39a6c','#b98e64'], rumble:['#fff1dc','#bd4a2b'], lane:'#fff1d8' },
    'rain-night-gp':{ f:'bg/rain-night-gp', hY:0.65, road:['#161d25','#11171e'], rumble:['#d9e4f2','#b73a40'], lane:'#dbe7f6' },
    /* v52: assets2 HD 경기장 4종 — 도로 색은 각 파노라마 바닥 실측값 */
    'desert-stadium':  { f:'bg/desert-stadium',  hY:0.56, road:['#9a836c','#8d7761'], rumble:['#f3e7d2','#c14a2f'], lane:'#f6edd9' },
    'neon-city-gp':    { f:'bg/neon-city-gp',    hY:0.61, road:['#3b3c40','#2e2f33'], rumble:['#e6e8ec','#bd3d44'], lane:'#eef3fa' },
    'alpine-snow-gp':  { f:'bg/alpine-snow-gp',  hY:0.56, road:['#9b9fa4','#8f9499'], rumble:['#f2f5f8','#c7483b'], lane:'#ffffff' },
    'sakura-spring-gp':{ f:'bg/sakura-spring-gp', hY:0.62, road:['#b9afa8','#afa29a'], rumble:['#f7f2ec','#c9503f'], lane:'#ffffff' }
  },""",
"""  /* hY: 그림의 지평선(도로 시작선) y 비율(실측) · cut: 그림을 자르는 선(지평선 바로 위, 이 아래 사진 도로·연석은 절대 안 그린다)
     road/rumble/lane: HD 경기장에서 도로에 쓰는 색 (v53: 모든 HD 경기장 지평선 재실측 + cut 추가) */
  bg:{
    'daylight-gp':  { f:'bg/daylight-gp',   hY:0.574, cut:0.570, road:['#8d8172','#85796b'], rumble:['#f6f1e4','#c8442e'], lane:'#f7f2e4' },
    'sunset-gp':    { f:'bg/sunset-gp',     hY:0.652, cut:0.648, road:['#c39a6c','#b98e64'], rumble:['#fff1dc','#bd4a2b'], lane:'#fff1d8' },
    'rain-night-gp':{ f:'bg/rain-night-gp', hY:0.610, cut:0.606, road:['#161d25','#11171e'], rumble:['#d9e4f2','#b73a40'], lane:'#dbe7f6' },
    /* v52: assets2 HD 경기장 4종 — 도로 색은 각 파노라마 바닥 실측값 */
    'desert-stadium':  { f:'bg/desert-stadium',  hY:0.565, cut:0.561, road:['#9a836c','#8d7761'], rumble:['#f3e7d2','#c14a2f'], lane:'#f6edd9' },
    'neon-city-gp':    { f:'bg/neon-city-gp',    hY:0.605, cut:0.600, road:['#3b3c40','#2e2f33'], rumble:['#e6e8ec','#bd3d44'], lane:'#eef3fa' },
    'alpine-snow-gp':  { f:'bg/alpine-snow-gp',  hY:0.518, cut:0.514, road:['#9b9fa4','#8f9499'], rumble:['#f2f5f8','#c7483b'], lane:'#ffffff' },
    'sakura-spring-gp':{ f:'bg/sakura-spring-gp', hY:0.595, cut:0.585, road:['#b9afa8','#afa29a'], rumble:['#f7f2ec','#c9503f'], lane:'#ffffff' },
    /* v53: assets4 HD 경기장 4종 — 지평선은 그림 실측(도로 시작선), 도로 색은 파노라마 바닥 실측값 */
    'coral-coast-gp':   { f:'bg/coral-coast-gp',   hY:0.482, cut:0.478, road:['#696560','#605c58'], rumble:['#f2ece2','#d94f40'], lane:'#f5f0e6' },
    'jungle-ruin-gp':   { f:'bg/jungle-ruin-gp',   hY:0.568, cut:0.564, road:['#393c3c','#323535'], rumble:['#efe9da','#c9483c'], lane:'#f4efe2' },
    'volcano-night-gp': { f:'bg/volcano-night-gp', hY:0.604, cut:0.600, road:['#2f2b28','#262220'], rumble:['#e8dedb','#b0261f'], lane:'#f1e3da' },
    'galaxy-arena-gp':  { f:'bg/galaxy-arena-gp',  hY:0.665, cut:0.660, road:['#414751','#383e47'], rumble:['#dfe5ee','#bf3f3a'], lane:'#e9eff8' }
  },""", 1, 'hd-bg')

rep("""         coupe: { f:'rear/rear-coupe',  w:684, h:476, pad:16, clr:'midnight' },
         muscle:{ f:'rear/rear-muscle', w:742, h:528, pad:16, clr:'orange' } },""",
"""         coupe: { f:'rear/rear-coupe',  w:684, h:476, pad:16, clr:'midnight' },
         muscle:{ f:'rear/rear-muscle', w:742, h:528, pad:16, clr:'orange' },
         /* v53: assets3 후면 스프라이트 5종 — 남은 5종까지 채워 12종 전 차량 HD 후면(아래 wf: 가로로 긴 스프라이트 배율) */
         cat:      { f:'rear/rear-cat-a', w:578,  h:576, pad:16, clr:'pink' },
         catf1:    { f:'rear/rear-cat-b', w:650,  h:536, pad:16, clr:'pink' },
         catbubble:{ f:'rear/rear-cat-c', w:630,  h:603, pad:16, clr:'pink' },
         sedan:    { f:'rear/rear-sedan', w:758,  h:579, pad:16, clr:'pearl' },
         ship:     { f:'rear/rear-ship',  w:1249, h:514, pad:16, clr:'pearl', wf:1.5 } },""", 1, 'hd-rear')

rep("      for(k in this.rear) this.load('rear:'+k,this.rear[k].f,true);   /* 후면 7종 524KB — 부팅 때 전부 */",
    "      for(k in this.rear) this.load('rear:'+k,this.rear[k].f,true);   /* 후면 12종 507KB — 부팅 때 전부 */", 1, 'rear-comment')

rep("""/* HD 파노라마 매핑: 스타디움 계열 8장면 (v52에서 assets2 4종 추가 — 나머지 96장면은 기존 2D 연출 유지) */
var HD_PRESET_BG={ '챔피언 스타디움':'daylight-gp', '노을 스타디움':'sunset-gp', '밤 스타디움':'rain-night-gp', '불꽃 스타디움':'rain-night-gp',
  '알프스 스노우 서킷':'alpine-snow-gp', '사쿠라 스프링 그랑프리':'sakura-spring-gp', '사막 스타디움':'desert-stadium', '네온 시티 그랑프리':'neon-city-gp' };""",
"""/* HD 파노라마 매핑: 스타디움 계열 12장면 (v53에서 assets4 4종 추가 — 나머지 96장면은 기존 2D 연출 유지) */
var HD_PRESET_BG={ '챔피언 스타디움':'daylight-gp', '노을 스타디움':'sunset-gp', '밤 스타디움':'rain-night-gp', '불꽃 스타디움':'rain-night-gp',
  '알프스 스노우 서킷':'alpine-snow-gp', '사쿠라 스프링 그랑프리':'sakura-spring-gp', '사막 스타디움':'desert-stadium', '네온 시티 그랑프리':'neon-city-gp',
  '산호 해안 그랑프리':'coral-coast-gp', '정글 유적 서킷':'jungle-ruin-gp', '화산 야간 그랑프리':'volcano-night-gp', '은하 아레나':'galaxy-arena-gp' };""", 1, 'preset-bg-map')

# 4) 스퍼트 순서
rep("""  /* v51: HD 경기장이면 결승(챔피언 스타디움) 직전에 그랑프리 스퍼트 — 노을 → 밤 → 불꽃 스타디움.
     v52: assets2 HD 경기장 4종을 더해 알프스 → 사쿠라 → 사막 → 노을 → 네온 시티 → 밤 → 불꽃 스타디움 순으로 달린 뒤 결승.
     (HD를 끄면 v50.1과 똑같이 결승 스타디움 하나만 배치된다) */
  var sprint=[], i0, pj;
  if(HD.ok&&HD.on){
    var sn=['알프스 스노우 서킷','사쿠라 스프링 그랑프리','사막 스타디움','노을 스타디움','네온 시티 그랑프리','밤 스타디움','불꽃 스타디움'];""",
"""  /* v51: HD 경기장이면 결승(챔피언 스타디움) 직전에 그랑프리 스퍼트 — 노을 → 밤 → 불꽃 스타디움.
     v52: assets2 HD 경기장 4종을 더해 알프스 → 사쿠라 → 사막 → 노을 → 네온 시티 → 밤 → 불꽃 스타디움 순으로 달린 뒤 결승.
     v53: assets4 HD 경기장 4종을 더해 낮(알프스→사쿠라→산호 해안→정글 유적→사막) → 해질녘(노을) → 야간(네온 시티→화산 야간→밤) → 우주(은하 아레나) → 불꽃 → 결승.
     (HD를 끄면 v50.1과 똑같이 결승 스타디움 하나만 배치된다) */
  var sprint=[], i0, pj;
  if(HD.ok&&HD.on){
    var sn=['알프스 스노우 서킷','사쿠라 스프링 그랑프리','산호 해안 그랑프리','정글 유적 서킷','사막 스타디움','노을 스타디움','네온 시티 그랑프리','화산 야간 그랑프리','밤 스타디움','은하 아레나','불꽃 스타디움'];""", 1, 'sprint')

# 5) hdEdgeBot → hdGround + hdPanorama 전면 교체 (v52 블록 ~ drawHdSky 직전까지)
i0 = s.index('/* v52: 파노라마 바닥 가장자리 색')
i1 = s.index('function drawHdSky(')
NEWPAN = r'''/* v53: HD 경기장 '사진 도로' 제거 — 지평선 아래는 길가(잔디·벚꽃·눈·자갈·모래·아스팔트) 평균 톤 그라디언트.
   파노라마 아래쪽에는 그림 자체에 그려진 도로 + 빨강/하양 연석이 있어서, 게임이 실시간 3D 도로를 또 그리면
   연석이 두 줄(이중 도로)로 보였다(2026-12-26 제보). 그래서 파노라마는 지평선(도로 시작선, cut) 위쪽 풍경만
   그리고, 지평선 아래(게임 도로 양옆 갓길)는 사진 길가의 평균 톤으로 매끄럽게 잇는다.
   · cols: cut 바로 위 3% 띠를 24열로 평균(가로 스무딩) → 화면 폭 그라디언트 정지점. 사진과 색이 이어진다.
   · feather: cut 바로 위 3.5%를 256×32로 담아 아래로 갈수록 투명 → 지평선 경계를 부드럽게 흘려 보낸다. */
function hdGround(im,cfg){
  if(im.__hdGnd) return im.__hdGnd;
  var iw=im.naturalWidth||im.width, ih=im.naturalHeight||im.height;
  var cut=clamp((cfg&&cfg.cut)||(cfg&&cfg.hY)||0.6,0.2,0.9);
  var N=24, out={ cols:null, cut:cut, fw:256, fh:32, feather:null };
  try{
    var c=document.createElement('canvas'); c.width=N; c.height=1;
    var g=c.getContext('2d');
    g.imageSmoothingEnabled=true; g.imageSmoothingQuality='high';
    var y1=Math.max(1, Math.floor(ih*cut)-1);
    var y0=Math.max(0, y1-Math.max(3, Math.round(ih*0.03)));
    g.drawImage(im, 0, y0, iw, y1-y0, 0, 0, N, 1);
    var d=g.getImageData(0,0,N,1), p=d.data, i, j, src=new Uint8ClampedArray(p);
    for(i=0;i<N;i++){
      var a=Math.max(0,i-1), b=Math.min(N-1,i+1);
      for(j=0;j<3;j++) p[i*4+j]=Math.round((src[a*4+j]+src[i*4+j]*2+src[b*4+j])/4);
    }
    var cols=[]; for(i=0;i<N;i++) cols.push([p[i*4],p[i*4+1],p[i*4+2]]);
    out.cols=cols;
    var fr=Math.max(3, Math.round(ih*0.035));
    var fc=document.createElement('canvas'); fc.width=out.fw; fc.height=out.fh;
    var fg=fc.getContext('2d');
    fg.imageSmoothingEnabled=true; fg.imageSmoothingQuality='high';
    fg.drawImage(im, 0, Math.max(0,y1-fr), iw, Math.min(fr,y1), 0, 0, out.fw, out.fh);
    fg.globalCompositeOperation='destination-in';
    var m=fg.createLinearGradient(0,0,0,out.fh);
    m.addColorStop(0,'rgba(0,0,0,1)'); m.addColorStop(0.30,'rgba(0,0,0,.66)');
    m.addColorStop(0.66,'rgba(0,0,0,.22)'); m.addColorStop(1,'rgba(0,0,0,0)');
    fg.fillStyle=m; fg.fillRect(0,0,out.fw,out.fh);
    fg.globalCompositeOperation='source-over';
    out.feather=fc;
  }catch(e){ out.cols=null; out.feather=null; }
  im.__hdGnd=out; return out;
}
/* HD 파노라마 한 장 — 지평선 정렬 · 좌우 패럴랙스 · v53 지평선 아래 갓길 그라디언트.
   · 가로가 넓은 화면: 지평선(HORF)에 그림의 hY를 맞추며 화면을 꽉 채우는 최소 배율(커버-핏).
   · 세로로 긴 폰 화면: 파노라마 전체 폭이 보이도록 '밴드' 로 깔고(관중석·교각·개러지가 다 보인다),
     위는 그림 꼭대기 하늘색으로 이어 칠한다.
   · 어느 모드든 사진은 cut(지평선) 위쪽만 그리고, 그 아래는 hdGround 의 갓길 그라디언트로 채운다.
     → 사진 속 도로·연석·차선·그림자가 게임 도로 밖으로 절대 드러나지 않는다. */
function hdPanorama(im,cfg,alpha){
  if(!im||!(alpha>0.002)) return;
  var iw=im.naturalWidth||im.width, ih=im.naturalHeight||im.height;
  if(!iw||!ih) return;
  var hor=H*HORF, hY=clamp((cfg&&cfg.hY)||0.6,0.2,0.9);
  var cut=clamp((cfg&&cfg.cut)||hY,0.2,0.9);
  var band=(window.__HD_BAND===false)?false:(H>W*1.35);
  var gnd=hdGround(im,cfg);
  var dw, dh, dx, dy, i;
  if(band){
    dw=W*1.05; dh=ih*(dw/iw);                       /* 폭을 살짝 넘겨 — 좌우 패럴랙스 여유 */
    var slackB=dw-W;
    var panB=clamp(P.x||0,-1.4,1.4)*slackB*0.42 + Math.sin((P.sky||0)*0.02)*slackB*0.10;
    dx=clamp(W/2-dw/2-panB, W-dw, 0);
  } else {
    /* v53: 사진은 지평선 위까지만 덮으면 된다 → 아래(1-hY)를 채우던 배율 조건은 뺀다 */
    var s=Math.max(W/iw, hor/(hY*ih));
    dw=iw*s; dh=ih*s;
    var slack=Math.max(0,dw-W);
    var pan=clamp(P.x||0,-1.4,1.4)*slack*0.16 + Math.sin((P.sky||0)*0.02)*slack*0.018;
    dx=slack>0?clamp(W/2-dw/2-pan, W-dw, 0):(W/2-dw/2);
  }
  dy=hor-hY*dh;
  var yCut=Math.min(H, Math.max(0, dy+cut*dh));     /* 사진을 자르는 화면 y = 지평선(도로 시작선) */
  ctx.save();
  ctx.globalAlpha=clamp(alpha,0,1);
  ctx.imageSmoothingEnabled=true; ctx.imageSmoothingQuality='high';
  /* 세로 긴 화면: 그림 위쪽 빈 하늘은 꼭대기 하늘색으로 이어 칠하기 */
  if(band && dy>0.5){
    var top=hdEdgeTop(im);
    var tg=ctx.createLinearGradient(0,0,0,dy+1);
    tg.addColorStop(0,'rgb('+Math.round(top[0]*0.72)+','+Math.round(top[1]*0.72)+','+Math.round(top[2]*0.72)+')');
    tg.addColorStop(1,'rgb('+top[0]+','+top[1]+','+top[2]+')');
    ctx.fillStyle=tg; ctx.fillRect(0,0,W,dy+1);
  }
  /* 지평선 아래: 사진 길가 톤 그라디언트 (게임 도로는 이 위에 나중에 그려진다) */
  if(yCut<H-0.5){
    var fy=yCut-0.5, fh2=H-fy;
    var hg=ctx.createLinearGradient(dx,0,dx+dw,0);
    if(gnd.cols){
      for(i=0;i<gnd.cols.length;i++) hg.addColorStop(i/(gnd.cols.length-1),'rgb('+gnd.cols[i][0]+','+gnd.cols[i][1]+','+gnd.cols[i][2]+')');
    } else hg.addColorStop(0,'#4a9144');
    ctx.fillStyle=hg; ctx.fillRect(0,fy,W,fh2);
    var vg=ctx.createLinearGradient(0,yCut,0,H);      /* 가까운 갓길일수록 살짝 어둡게 */
    vg.addColorStop(0,'rgba(0,0,0,0)'); vg.addColorStop(0.55,'rgba(0,0,0,.12)'); vg.addColorStop(1,'rgba(0,0,0,.34)');
    ctx.fillStyle=vg; ctx.fillRect(0,fy,W,fh2);
  }
  /* 사진: 지평선(cut) 위쪽만 — 클립 밖(아래)의 사진 도로·연석은 그리지 않는다 */
  if(yCut>0.5){
    ctx.save();
    ctx.beginPath(); ctx.rect(0,0,W,yCut); ctx.clip();
    ctx.drawImage(im, dx, dy, dw, dh);
    ctx.restore();
  }
  /* 지평선 경계 페더 — 풍경의 아래 끝을 갓길 톤으로 부드럽게 흘려 보낸다 */
  if(gnd.feather && yCut<H-0.5){
    var fe=clamp(Math.round(dh*0.07),7,20);
    ctx.drawImage(gnd.feather, 0,0,gnd.fw,gnd.fh, dx, yCut-fe*0.45, dw, fe);
  }
  ctx.restore();
}
'''
s = s[:i0] + NEWPAN + s[i1:]
done.append('hdGround+hdPanorama')

# 6) hdRearSprite: wf 승계
rep("    spr=HD.spr[type]={cv:cv,w:e.w,h:e.h,pad:e.pad,foot:e.h-e.pad,deg:0,tint:'',bk:null};",
    "    spr=HD.spr[type]={cv:cv,w:e.w,h:e.h,pad:e.pad,foot:e.h-e.pad,deg:0,tint:'',bk:null,wf:e.wf||1};", 1, 'spr-wf')

# 7) paintCar: wf 배율
rep("""    var tw=car3dTargetW(s,type);
    if(hdSpr) car3dPutBaked(g,hdSpr,0,(hdSpr.pad||0)*tw/hdSpr.w,tw);   /* 아래 투명 패드만큼 내려 접지선을 by에 맞춘다 */""",
"""    var tw=car3dTargetW(s,type);
    if(hdSpr&&hdSpr.wf) tw*=hdSpr.wf;       /* v53: 배(ship)처럼 가로로 긴 스프라이트는 접지폭 기준 배율 */
    if(hdSpr) car3dPutBaked(g,hdSpr,0,(hdSpr.pad||0)*tw/hdSpr.w,tw);   /* 아래 투명 패드만큼 내려 접지선을 by에 맞춘다 */""", 1, 'paintcar-wf')

# 8) QA 훅: edgeBot → ground/cut/hY
rep("""                            band:(H>W*1.35), edgeBot:(function(){ var im=HD.img['bg:'+((window.__hdSkyInfo||{}).a||'')]; return !!(im&&im.__hdBot&&im.__hdBot.strip); })(),""",
"""                            band:(H>W*1.35),
                            ground:(function(){ var im=HD.img['bg:'+((window.__hdSkyInfo||{}).a||'')]; return !!(im&&im.__hdGnd&&im.__hdGnd.cols); })(),
                            cut:(function(){ var c=HD.bg[(window.__hdSkyInfo||{}).a||'']; return c?c.cut:null; })(),
                            hY:(function(){ var c=HD.bg[(window.__hdSkyInfo||{}).a||'']; return c?c.hY:null; })(),""", 1, 'mgr-hd-hook')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('PATCH_V53 OK | ops', len(done), '| bytes', len(orig), '->', len(s), '|', ', '.join(done))
