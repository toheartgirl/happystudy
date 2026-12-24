#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v50.1 → v51 (HD 경기장 파노라마 · HD 3D 쇼룸/차량 카드 · HD 후면 스프라이트).
work/tmp-mr-v50/math-racing/index.html 에 적용하고 sw.js 도 함께 갱신한다."""
import io, sys

ROOT = '/workspace/work/tmp-mr-v50/math-racing/'
IDX = ROOT + 'index.html'
SW = ROOT + 'sw.js'

n = io.open(IDX, encoding='utf-8').read()
done = []

def rep(old, new, cnt=1, tag=''):
    global n
    c = n.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:140])
    n = n.replace(old, new, cnt)
    done.append(tag)

# ---------------------------------------------------------------- 0) 버전
rep("var MG_VER='v50.1';", "var MG_VER='v51';", 1, 'MG_VER')

# ---------------------------------------------------------------- 1) CSS
CSS = r'''
/* ================================================================
   v51 HD 에셋 — HD F1 경기장 파노라마 · 차고 HD 3D 쇼룸/9종 카드 · HD 후면 리버리
   ================================================================ */
/* 차고 상단 쇼룸: HD 3D 스튜디오 컷(히어로)이 360° 무대 위에 뜬다 */
.gStage .hdHero{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 56%;display:none;pointer-events:none}
.gStage.hdOn .hdHero{display:block}
.gStage.hdOn #gcv2{visibility:hidden}
.spinBadgeBtn{position:absolute;right:2px;top:2px;z-index:3;width:44px;height:44px;display:flex;align-items:flex-start;justify-content:flex-end;padding:6px;border:0;background:transparent;-webkit-tap-highlight-color:transparent}
.spinBadgeBtn .spinBadgeTxt{padding:2px 7px;border-radius:999px;font-family:'Barlow Condensed','Pretendard',sans-serif;font-size:9px;letter-spacing:1.6px;color:#c8f6ff;background:rgba(10,5,22,.66);border:1px solid rgba(120,240,255,.34)}
.spinBadgeBtn:active .spinBadgeTxt{background:rgba(34,22,66,.9)}
.hdBadge{position:absolute;left:7px;bottom:7px;display:none;align-items:center;gap:4px;padding:2px 8px;border-radius:999px;font-size:9px;font-weight:800;letter-spacing:.4px;color:#ffe9a8;background:rgba(12,6,26,.74);border:1px solid rgba(255,209,102,.5);pointer-events:none}
.gStage.hdOn .hdBadge{display:inline-flex}
.gStage.hdOn .prevBadge{top:auto;bottom:32px}
.hdLivery{display:none;margin:0 2px 8px;font-size:10.5px;font-weight:800;line-height:1.4;color:#ffe1a1}
.hdLivery.on{display:block}
/* 차고 선택 카드 — HD 쇼룸 썸네일 9종 (10번 고양이 카트는 기존 아이콘) */
#carChips{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;align-items:stretch}
#carChips .chip.car{display:flex;flex-direction:column;align-items:stretch;padding:0;line-height:1.15;overflow:hidden;text-align:left;min-width:0}
#carChips .chip.car .hdThumb{position:relative;display:flex;align-items:center;justify-content:center;width:100%;aspect-ratio:16/10;overflow:hidden;background:radial-gradient(circle at 50% 62%,#3b2260 0%,#1b0d33 62%,#0d061a 100%)}
#carChips .chip.car .hdThumb .cic{margin:0;font-size:24px;line-height:1}
#carChips .chip.car .hdThumb .cic svg{width:38px;height:24px;display:block}
#carChips .chip.car .hdThumb .hdThumbImg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 56%;display:block}
#carChips .chip.car .carLb{display:block;padding:5px 6px 6px;font-size:clamp(9.5px,2.7vw,11.5px);font-weight:800;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#carChips .chip.car .carLb .lk{font-style:normal}
#carChips .chip.car.lock .hdThumbImg{filter:grayscale(.55) brightness(.66) saturate(.85)}
#carChips .chip.car.lock .hdThumb .cic{opacity:.85}
#carChips .chip.car.on{background:linear-gradient(180deg,#d81b60,#a30d5a);box-shadow:0 5px 16px rgba(255,46,126,.35)}
#carChips .chip.car.special{background:linear-gradient(135deg,rgba(255,201,60,.20),rgba(255,46,126,.10));border-color:rgba(255,201,60,.55);color:#ffe9c2}
#carChips .chip.car.special.on{background:linear-gradient(180deg,#ffc93c,#ff8a1f);color:#3a1a00;border-color:transparent}
#carChips .chip.car.prev{outline:2px dashed #ffd166;outline-offset:1px}
'''
rep(".frOr{color:#aba2c9}\n</style>\n</head>", ".frOr{color:#aba2c9}\n" + CSS + "</style>\n</head>", 1, 'css')

# ---------------------------------------------------------------- 2) HTML: 차고 쇼룸 · 안내칩
rep('''    <div class="gStage on" id="gStage">
      <canvas id="gcv2" aria-label="내 차 360도 미리보기"></canvas>
      <div class="spinBadge">360°</div>
      <div class="prevBadge" id="prevBadge" aria-hidden="true"><span>🔒 미리보기 · 아직 잠김</span><button type="button" id="prevOff" aria-label="미리보기 닫기">✕</button></div>
      <div class="carTag" id="carTag2">트럭 · 핑크</div>
    </div>''', '''    <div class="gStage on" id="gStage">
      <canvas id="gcv2" aria-label="내 차 360도 미리보기"></canvas>
      <img class="hdHero" id="hdHero" alt="" decoding="async">
      <button type="button" class="spinBadgeBtn" id="hdToggleBtn" aria-label="360° 회전 보기"><span class="spinBadgeTxt" id="hdToggleTxt">360°</span></button>
      <div class="hdBadge" id="hdBadge" aria-hidden="true">✨ HD 3D</div>
      <div class="prevBadge" id="prevBadge" aria-hidden="true"><span>🔒 미리보기 · 아직 잠김</span><button type="button" id="prevOff" aria-label="미리보기 닫기">✕</button></div>
      <div class="carTag" id="carTag2">트럭 · 핑크</div>
    </div>''', 1, 'gstage-html')

rep('''        <div class="carMeta"><b id="carName">트럭</b><span id="carColor">핑크</span></div>
        <div class="carHint" id="carHint"></div>''', '''        <div class="carMeta"><b id="carName">트럭</b><span id="carColor">핑크</span></div>
        <div class="hdLivery" id="hdLivery"></div>
        <div class="carHint" id="carHint"></div>''', 1, 'hdlivery-html')

# ---------------------------------------------------------------- 3) HTML: 설정 — 차 그래픽 (HD / 고전 3D)
rep('''        <div class="togRow"><span id="camLab">📷 Camera View</span><span class="seg" id="camSeg" role="group" aria-label="Camera view"><button type="button" data-c="3rd" aria-pressed="true">3rd</button><button type="button" data-c="cockpit" aria-pressed="false">Cockpit</button></span></div>''',
    '''        <div class="togRow"><span id="camLab">📷 Camera View</span><span class="seg" id="camSeg" role="group" aria-label="Camera view"><button type="button" data-c="3rd" aria-pressed="true">3rd</button><button type="button" data-c="cockpit" aria-pressed="false">Cockpit</button></span></div>
        <div class="togRow"><span id="gfxLab">🚗 Car Graphics</span><span class="seg" id="gfxSeg" role="group" aria-label="Car graphics"><button type="button" data-h="on" aria-pressed="true">HD 3D</button><button type="button" data-h="off" aria-pressed="false">Classic 3D</button></span></div>''', 1, 'gfx-html')

# ---------------------------------------------------------------- 4) i18n 키
rep("""  cam_flt_cockpit:['📷 Cockpit','📷 운전석 시점'],""",
    """  cam_flt_cockpit:['📷 Cockpit','📷 운전석 시점'],
  /* v51: HD 경기장·HD 3D 차량 / 고전 3D 폴백 */
  set_gfx:['🚗 Car Graphics','🚗 차 그래픽'],
  gfx_hd:['HD 3D','HD 3D'],
  gfx_classic:['Classic 3D','고전 3D'],
  hd_360_aria:['Spin 360° view','360° 회전 보기'],
  hd_hero_aria:['Show HD 3D showroom cut','HD 3D 쇼룸 컷 보기'],
  hd_note_live:['✨ HD 3D rear livery on','✨ HD 3D 후면 리버리 적용'],
  hd_note_tint:['✨ HD 3D livery ({1}) · your {2} color gets a light tint','✨ HD 3D 리버리({1}) · 고른 {2} 색은 살짝 틴트'],
  hd_note_shop:['✨ HD 3D showroom cut','✨ HD 3D 쇼룸 컷'],""", 1, 'i18n')

rep("  ['#camLab','set_cam'],\n", "  ['#camLab','set_cam'],\n  ['#gfxLab','set_gfx'],\n", 1, 'static-txt')
rep("  ['#camSeg','set_cam'],\n", "  ['#camSeg','set_cam'],\n  ['#gfxSeg','set_gfx'],\n  ['#hdToggleBtn','hd_360_aria'],\n", 1, 'static-aria')

# ---------------------------------------------------------------- 5) CFG / KEYS
rep("var KEYS={ car:'cfg.car', color:'cfg.color', kind:'cfg.kind', level:'cfg.level', speed:'cfg.speed', course:'cfg.course', sfx:'cfg.sfx', bgm:'cfg.bgm', style:'cfg.style', haptic:'cfg.haptic', hapPower:'cfg.hapPower', cam:'cfg.cam', ghost:'cfg.ghost', pace:'cfg.pace', paceSec:'cfg.paceSec', paceTouched:'cfg.paceTouched', seed:'cfg.seed', code:'cfg.code' };",
    "var KEYS={ car:'cfg.car', color:'cfg.color', kind:'cfg.kind', level:'cfg.level', speed:'cfg.speed', course:'cfg.course', sfx:'cfg.sfx', bgm:'cfg.bgm', style:'cfg.style', haptic:'cfg.haptic', hapPower:'cfg.hapPower', cam:'cfg.cam', ghost:'cfg.ghost', pace:'cfg.pace', paceSec:'cfg.paceSec', paceTouched:'cfg.paceTouched', seed:'cfg.seed', code:'cfg.code', hd:'cfg.hd' };",
    1, 'keys')
rep("var CFG={ car:'cat', color:'pink', kind:'add', level:'mid', speed:'mid', course:'50', sfx:'1', bgm:'1', style:'exciting', haptic:'1', hapPower:'normal', cam:'3rd', ghost:'1', pace:'0', paceSec:'300', paceTouched:'0', seed:'', code:'' };",
    "var CFG={ car:'cat', color:'pink', kind:'add', level:'mid', speed:'mid', course:'50', sfx:'1', bgm:'1', style:'exciting', haptic:'1', hapPower:'normal', cam:'3rd', ghost:'1', pace:'0', paceSec:'300', paceTouched:'0', seed:'', code:'', hd:'1' };",
    1, 'cfg')

# ---------------------------------------------------------------- 6) applyStaticLang → paintGfxSeg
rep("""  paintLangSeg();
  paintCamSeg();
}""", """  paintLangSeg();
  paintCamSeg();
  paintGfxSeg();
}""", 1, 'applyStaticLang')

# ---------------------------------------------------------------- 7) drawSky 래퍼 + drawSky2D
rep("""function drawSky(t,sp,tmask){
  var tmk=clamp(tmask||0,0,1), open=1-tmk;
  var base=clamp(Math.floor(P.z/SEG),0,TRACK_SEGS-2);
  var mx=biomeMix(base);
  var A=PRESETS[SCENES[mx.a].pi], B=PRESETS[SCENES[mx.b].pi], k=mx.t;""",
"""function drawSky(t,sp,tmask){
  /* v51: HD F1 경기장 파노라마(스타디움 계열)면 HD 경로, 아니면 기존 2D 하늘 그대로 */
  var hmx=biomeMix(clamp(Math.floor(P.z/SEG),0,TRACK_SEGS-2));
  var hidA=hdBgOfPreset(PRESETS[SCENES[hmx.a].pi]), hidB=hdBgOfPreset(PRESETS[SCENES[hmx.b].pi]);
  var himA=hidA?HD.bgImg(hidA):null, himB=hidB?HD.bgImg(hidB):null;
  if((himA||himB) && clamp(tmask||0,0,1)<0.98){
    window.__hdSkyInfo={ a:himA?hidA:null, b:himB?hidB:null, k:Math.round(hmx.t*100)/100 };
    drawHdSky(t,sp,tmask,himA,hidA?HD.bg[hidA]:null,himB,hidB?HD.bg[hidB]:null,hmx.t,function(){ drawSky2D(t,sp,tmask); });
    return;
  }
  window.__hdSkyDrawn=false; window.__hdSkyInfo=null;
  drawSky2D(t,sp,tmask);
}
function drawSky2D(t,sp,tmask){
  var tmk=clamp(tmask||0,0,1), open=1-tmk;
  var base=clamp(Math.floor(P.z/SEG),0,TRACK_SEGS-2);
  var mx=biomeMix(base);
  var A=PRESETS[SCENES[mx.a].pi], B=PRESETS[SCENES[mx.b].pi], k=mx.t;""", 1, 'drawSky-wrapper')

rep("/* ---------- 자동차 아트 (10종 · 리어 뷰 · 실루엣 구분) ---------- */",
"""/* ---------- v51: HD F1 경기장 파노라마 (스타디움 계열 4장면) ----------
   · 지평선(그림의 hY)을 화면 지평선(HORF)에 정확히 맞추면서 화면을 꽉 채우는 최소 배율로 그린다.
   · 좌우 패럴랙스: 조향(P.x)·하늘 흐름(P.sky)에 따라 천천히 미끄러진다.
   · 장면 두 개가 스타디움이면 크로스페이드, 한쪽만 HD면 기존 2D 하늘 위로 페이드.
   · 터널 마스크는 기존 drawSky와 같은 막으로 처리한다. */
function hdPanorama(im,cfg,alpha){
  if(!im||!(alpha>0.002)) return;
  var iw=im.naturalWidth||im.width, ih=im.naturalHeight||im.height;
  if(!iw||!ih) return;
  var hor=H*HORF, hY=clamp((cfg&&cfg.hY)||0.6,0.2,0.85);
  var s=Math.max(W/iw, hor/(hY*ih), (H-hor)/((1-hY)*ih));
  var dw=iw*s, dh=ih*s;
  var slack=Math.max(0,dw-W);
  var pan=clamp(P.x||0,-1.4,1.4)*slack*0.16 + Math.sin((P.sky||0)*0.02)*slack*0.018;
  var dx=slack>0?clamp(W/2-dw/2-pan, W-dw, 0):(W/2-dw/2);
  var dy=hor-hY*dh;
  ctx.save();
  ctx.globalAlpha=clamp(alpha,0,1);
  ctx.imageSmoothingEnabled=true; ctx.imageSmoothingQuality='high';
  ctx.drawImage(im, dx, dy, dw, dh);
  ctx.restore();
}
function drawHdSky(t,sp,tmask,imA,cfgA,imB,cfgB,k,fallback2D){
  var tmk=clamp(tmask||0,0,1), open=1-tmk;
  var hor=H*HORF;
  var both=!!(imA&&imB);
  if(!both && fallback2D) fallback2D();          /* 한쪽만 HD: 기존 2D 하늘을 먼저 깔고 HD를 페이드 */
  if(both && open<0.999){ ctx.save(); ctx.fillStyle='#05060c'; ctx.fillRect(0,0,W,H); ctx.restore(); }
  if(both){
    if(imA===imB || k<=0.002) hdPanorama(imA,cfgA,open);
    else if(k>=0.998) hdPanorama(imB,cfgB,open);
    else { hdPanorama(imA,cfgA,open); hdPanorama(imB,cfgB,open*k); }
  } else if(imA) hdPanorama(imA,cfgA,open*(1-k));
  else if(imB) hdPanorama(imB,cfgB,open*k);
  /* 지평선 공기 — 그림의 하늘과 도로 사이를 옅게 잇는다 */
  if(open>0.02){
    ctx.save();
    var hz=ctx.createLinearGradient(0,hor-H*0.055,0,hor+H*0.014);
    hz.addColorStop(0,'rgba(255,255,255,0)');
    hz.addColorStop(0.72,'rgba(255,255,255,'+(0.085*open)+')');
    hz.addColorStop(1,'rgba(255,255,255,0)');
    ctx.fillStyle=hz; ctx.fillRect(0,hor-H*0.055,W,H*0.069);
    ctx.restore();
  }
  /* 터널 막 — drawSky2D와 같은 연출 */
  if(tmk>0.01){
    var dg=ctx.createLinearGradient(0,0,0,H);
    dg.addColorStop(0,'rgba(4,5,12,'+(0.99*tmk)+')');
    dg.addColorStop(0.52,'rgba(6,8,16,'+(0.98*tmk)+')');
    dg.addColorStop(1,'rgba(9,11,22,'+(0.90*tmk)+')');
    ctx.fillStyle=dg; ctx.fillRect(0,0,W,H);
    var ex=ctx.createRadialGradient(W*0.5,hor,H*0.01,W*0.5,hor,H*0.26);
    ex.addColorStop(0,'rgba(176,232,255,'+(0.52*tmk)+')');
    ex.addColorStop(0.45,'rgba(120,190,255,'+(0.20*tmk)+')');
    ex.addColorStop(1,'rgba(90,160,240,0)');
    ctx.fillStyle=ex; ctx.fillRect(0,0,W,hor+H*0.02);
  }
  window.__hdSkyDrawn=true;
}
/* ---------- 자동차 아트 (10종 · 리어 뷰 · 실루엣 구분) ---------- */""", 1, 'hd-sky-fns')

# ---------------------------------------------------------------- 8) drawScene: HD 프레임이면 지면 그라디언트 생략
rep("""  var tmask=tunnelMask(baseIdx);
  TUNMASK=tmask;
  drawSky(t,sp,tmask);
  window.__lastDraw={ z:Math.round(P.z), base:baseIdx, segBiome:segs[baseIdx].biome,
                      scene:PRESETS[SCENES[sceneIdxAt(baseIdx)].pi].name, px:Math.round(P.x*100)/100 };
  var gg=ctx.createLinearGradient(0,H*HORF,0,H);
  /* v33: 터널 안(또는 출구 직후)에는 바깥 지면색이 깔리지 않게 어둡게 */
  var gDark=(tmask>0.35&&segs[baseIdx].biome!=='tunnel');
  gg.addColorStop(0,gDark?'#0a0b14':segs[baseIdx].gcol[0]);
  gg.addColorStop(1,gDark?'#07080f':segs[baseIdx].gcol[1]);
  ctx.fillStyle=gg; ctx.fillRect(0,H*HORF-1,W,H-H*HORF+1);""",
"""  var tmask=tunnelMask(baseIdx);
  TUNMASK=tmask;
  drawSky(t,sp,tmask);
  var hdFrame=(window.__hdSkyDrawn===true && tmask<0.05);   /* v51: HD 파노라마가 지면까지 덮은 프레임 */
  window.__lastDraw={ z:Math.round(P.z), base:baseIdx, segBiome:segs[baseIdx].biome,
                      scene:PRESETS[SCENES[sceneIdxAt(baseIdx)].pi].name, px:Math.round(P.x*100)/100,
                      hd:hdFrame?(window.__hdSkyInfo||null):null };
  var gg=ctx.createLinearGradient(0,H*HORF,0,H);
  /* v33: 터널 안(또는 출구 직후)에는 바깥 지면색이 깔리지 않게 어둡게 */
  var gDark=(tmask>0.35&&segs[baseIdx].biome!=='tunnel');
  gg.addColorStop(0,gDark?'#0a0b14':segs[baseIdx].gcol[0]);
  gg.addColorStop(1,gDark?'#07080f':segs[baseIdx].gcol[1]);
  if(!hdFrame){ ctx.fillStyle=gg; ctx.fillRect(0,H*HORF-1,W,H-H*HORF+1); }""", 1, 'drawScene')

# ---------------------------------------------------------------- 9) drawSeg: HD 경기장 구간은 도로만 얹는다
rep("""  /* 지면 — v33: 터널 안에서는 바깥 지형(잔디·물)이 벽 밖으로 새지 않게 어둡게 깐다 */
  var inTun=(TUNMASK>0.35&&fam!=='tunnel');
  q(a.x,a.y,a.w*10,b.x,b.y,b.w*10,inTun?'#0a0b14':s.gcol[0]);

  /* 지형별 길가 (터널 안에서는 그리지 않는다) */
  if(!inTun){""",
"""  /* 지면 — v33: 터널 안에서는 바깥 지형(잔디·물)이 벽 밖으로 새지 않게 어둡게 깐다 */
  var inTun=(TUNMASK>0.35&&fam!=='tunnel');
  /* v51: HD 파노라마 경기장 구간 — 파노라마의 자기 지면·관중석·건물을 살리고 도로만 얹는다 */
  var hdSt=(fam==='stadium' && window.__hdSkyDrawn===true && TUNMASK<0.05);
  if(!hdSt) q(a.x,a.y,a.w*10,b.x,b.y,b.w*10,inTun?'#0a0b14':s.gcol[0]);

  /* 지형별 길가 (터널 안 · HD 경기장에서는 그리지 않는다) */
  if(!inTun && !hdSt){""", 1, 'drawSeg-ground')

rep("""  /* 갓길 · 노면 */
  q(a.x,a.y,a.w*1.045,b.x,b.y,b.w*1.045,s.rmb[alt]);
  q(a.x,a.y,a.w,b.x,b.y,b.w,s.rcol[alt]);

  if(a.w>1.6){
    q(a.x-a.w*0.955,a.y,Math.max(0.35,a.w*0.010),b.x-b.w*0.955,b.y,Math.max(0.25,b.w*0.010),s.lane);
    q(a.x+a.w*0.955,a.y,Math.max(0.35,a.w*0.010),b.x+b.w*0.955,b.y,Math.max(0.25,b.w*0.010),s.lane);
    /* v29 3차선: 중앙 점선 1줄 → 두 줄(차선 경계 2개) */
    if(Math.floor(s.i/3)%2===0){
      q(a.x-a.w/3,a.y,Math.max(0.4,a.w*0.011),b.x-b.w/3,b.y,Math.max(0.3,b.w*0.011),s.lane);
      q(a.x+a.w/3,a.y,Math.max(0.4,a.w*0.011),b.x+b.w/3,b.y,Math.max(0.3,b.w*0.011),s.lane);
    }""",
"""  /* 갓길 · 노면 — v51: HD 경기장은 파노라마 바닥색에 맞춘 도로 팔레트 */
  var hc=hdSt?hdRoadColors(s.pi):null;
  var rcR=hc?hc.rumble:s.rmb, rcC=hc?hc.road:s.rcol, rcL=hc?hc.lane:s.lane;
  q(a.x,a.y,a.w*1.045,b.x,b.y,b.w*1.045,rcR[alt]);
  q(a.x,a.y,a.w,b.x,b.y,b.w,rcC[alt]);

  if(a.w>1.6){
    q(a.x-a.w*0.955,a.y,Math.max(0.35,a.w*0.010),b.x-b.w*0.955,b.y,Math.max(0.25,b.w*0.010),rcL);
    q(a.x+a.w*0.955,a.y,Math.max(0.35,a.w*0.010),b.x+b.w*0.955,b.y,Math.max(0.25,b.w*0.010),rcL);
    /* v29 3차선: 중앙 점선 1줄 → 두 줄(차선 경계 2개) */
    if(Math.floor(s.i/3)%2===0){
      q(a.x-a.w/3,a.y,Math.max(0.4,a.w*0.011),b.x-b.w/3,b.y,Math.max(0.3,b.w*0.011),rcL);
      q(a.x+a.w/3,a.y,Math.max(0.4,a.w*0.011),b.x+b.w/3,b.y,Math.max(0.3,b.w*0.011),rcL);
    }""", 1, 'drawSeg-road')

rep("""  SEAS=seasOfPi(s.pi);
  if(fam==='tunnel') tunnelSurf(s);
  else if(inTun){ /* 터널 안: 가드레일·관중석·나무·풍차 같은 바깥 소품 생략 */ }
  else {
    if(fam==='elev') guardWall(s);
    else if(fam==='stadium') stands(s);
    drawProps(s);
  }
}""",
"""  SEAS=seasOfPi(s.pi);
  if(fam==='tunnel') tunnelSurf(s);
  else if(inTun){ /* 터널 안: 가드레일·관중석·나무·풍차 같은 바깥 소품 생략 */ }
  else if(hdSt){ /* v51 HD 경기장: 파노라마가 관중석·건물·조명을 그대로 그린다 → 2D 관중석·소품 생략 */ }
  else {
    if(fam==='elev') guardWall(s);
    else if(fam==='stadium') stands(s);
    drawProps(s);
  }
}""", 1, 'drawSeg-tail')

# ---------------------------------------------------------------- 10) paintCar: HD 후면 스프라이트 우선
rep("""  /* v36: 3D 스프라이트는 조향을 각도로 보여 주므로 평면 기울기는 조금만 남긴다 */
  var spr=(CAR3D.ok&&!opt.flat)?car3dSprite(type,hex,car3dPick(opt.lean)):null;
  var roll=(opt.tilt||0)*(spr?0.45:1);
  if(roll) g.rotate(roll);
  carShadow(g,s);
  if(spr){
    if(opt.brake) car3dTailGlow(g,s);      /* 브레이크 잔광은 차체 뒤에 — 차를 가리지 않는다 */
    car3dPutBaked(g,spr,0,0,car3dTargetW(s,type));
  } else {""",
"""  /* v51: HD 후면 스프라이트(스포츠카·레이싱카·황금 F1)를 우선 — 실패/다른 차종은 기존 CAR3D·2D로 폴백 */
  var hdSpr=(!opt.flat)?hdRearSprite(type,hex):null;
  /* v36: 3D 스프라이트는 조향을 각도로 보여 주므로 평면 기울기는 조금만 남긴다 */
  var spr=hdSpr||((CAR3D.ok&&!opt.flat)?car3dSprite(type,hex,car3dPick(opt.lean)):null);
  var roll=(opt.tilt||0)*(spr?(hdSpr?0.55:0.45):1);
  if(hdSpr && opt.lean) g.transform(1,0,clamp(opt.lean,-1,1)*(-0.05),1,0,0);   /* 정후면 1장 — 조향은 살짝 기울임으로 */
  if(roll) g.rotate(roll);
  carShadow(g,s);
  if(spr){
    if(opt.brake) car3dTailGlow(g,s);      /* 브레이크 잔광은 차체 뒤에 — 차를 가리지 않는다 */
    var tw=car3dTargetW(s,type);
    if(hdSpr) car3dPutBaked(g,hdSpr,0,(hdSpr.pad||0)*tw/hdSpr.w,tw);   /* 아래 투명 패드만큼 내려 접지선을 by에 맞춘다 */
    else car3dPutBaked(g,spr,0,0,tw);
  } else {""", 1, 'paintCar')

# ---------------------------------------------------------------- 11) buildHome: HD 카드 + 쇼룸 동기화
rep("""      b.innerHTML='<span class="cic">'+carChipIcon(c)+'</span>'+esc((idx+1)+'. '+carName(c))+(un?'':' 🔒');""",
"""      var hdi=(HD.ok&&HD.on&&HD.car[c.id])?'<img class="hdThumbImg" src="'+HD.carUrl(c.id)+'" alt="" loading="lazy" decoding="async">':'';
      b.innerHTML='<span class="hdThumb"><span class="cic">'+carChipIcon(c)+'</span>'+hdi+'</span>'
                 +'<span class="carLb">'+esc((idx+1)+'. '+carName(c))+(un?'':' <i class="lk" aria-hidden="true">🔒</i>')+'</span>';""", 1, 'buildHome-cards')

rep("""  sizeShowcase();

  var st=$('#sfxTog');""",
"""  sizeShowcase();
  try{ hdSyncStage(); }catch(e){}

  var st=$('#sfxTog');""", 1, 'buildHome-sync')

# ---------------------------------------------------------------- 12) drawMiniShow: HD 쇼룸 컷이 뜨면 360° 무대는 쉽니다
rep("""function drawMiniShow(t){
  var cv=document.getElementById('gcv2');
  if(!cv||!garageCarOpen()) return;
  sizeShowCanvas(cv,MINI);""",
"""function drawMiniShow(t){
  var cv=document.getElementById('gcv2');
  if(!cv||!garageCarOpen()) return;
  if(hdStageHeroOn()) return;               /* v51: HD 쇼룸 컷이 떠 있으면 360° 무대는 쉽니다 */
  sizeShowCanvas(cv,MINI);""", 1, 'drawMiniShow')

# ---------------------------------------------------------------- 13) HD 로더 블록 (CAR3D 정의 앞)
HDJS = r'''/* ================================================================
   v51 HD 에셋 하이브리드 — HD F1 경기장 파노라마 3종 · HD 3D 쇼룸 차량 9종 · 후면 스프라이트 3종
   · work/math-racing-hd/assets 의 최적화 WebP 팩을 hd/ 로 배포 (M 티어 12장 + 후면 3장 = SW 프리캐시)
   · 어떤 실패에도 기존(v50.1) 렌더로 안전 폴백. ?hd=0 또는 설정 '고전 3D'(CFG.hd='0')로 완전 비활성.
   ================================================================ */
var HD={
  on:false, ok:false, L:false, inited:false, base:'hd/', img:{}, rdy:{}, spr:{},
  view:{ hero:true, car:'' },
  TINT_A:0.26,                    /* 다른 색을 고를 때 HD 후면 리버리에 얹는 미세 틴트 */
  /* hY: 그림의 지평선 y 비율(실측). road/rumble/lane: HD 경기장에서 도로에 쓰는 색 */
  bg:{
    'daylight-gp':  { f:'bg/daylight-gp',   hY:0.56, road:['#8d8172','#85796b'], rumble:['#f6f1e4','#c8442e'], lane:'#f7f2e4' },
    'sunset-gp':    { f:'bg/sunset-gp',     hY:0.65, road:['#c39a6c','#b98e64'], rumble:['#fff1dc','#bd4a2b'], lane:'#fff1d8' },
    'rain-night-gp':{ f:'bg/rain-night-gp', hY:0.65, road:['#161d25','#11171e'], rumble:['#d9e4f2','#b73a40'], lane:'#dbe7f6' }
  },
  car:{ truck:'cars/car-02-truck', suv:'cars/car-03-suv', sedan:'cars/car-04-sedan', coupe:'cars/car-05-coupe',
        sports:'cars/car-06-sports', race:'cars/car-07-race', muscle:'cars/car-08-muscle', ship:'cars/car-09-ship', goldf1:'cars/car-10-goldf1' },
  rear:{ sports:{ f:'rear/rear-sports', w:988, h:599, pad:16, clr:'red' },
         race:  { f:'rear/rear-race',   w:762, h:588, pad:16, clr:'cyan' },
         goldf1:{ f:'rear/rear-goldf1', w:876, h:565, pad:16, clr:'amber' } },
  url:function(f,big){ return this.base+f+(big?'':'-m')+'.webp'; },
  load:function(key,f,big){
    if(this.img[key]!==undefined) return;
    var im=new Image(), self=this; this.img[key]=null;
    im.decoding='async';
    im.onload=function(){
      if(!im.naturalWidth){ self.rdy[key]=false; self.img[key]=null; hdOnAssetReady(key); return; }
      self.img[key]=im; self.rdy[key]=true; hdOnAssetReady(key);
    };
    im.onerror=function(){
      if(big){ /* L 티어 실패 → M 티어로 조용히 재시도 */
        im.onerror=function(){ self.rdy[key]=false; self.img[key]=null; hdOnAssetReady(key); };
        im.src=self.url(f,false); return;
      }
      self.rdy[key]=false; self.img[key]=null; hdOnAssetReady(key);
    };
    im.src=this.url(f,big);
  },
  init:function(){
    try{
      if(this.inited) return;
      this.inited=true;
      var q=false; try{ q=/[?&]hd=0\b/.test(location.search); }catch(e){}
      this.on=!q && CFG.hd!=='0';
      if(!this.on){ this.ok=false; return; }
      var sw=(window.screen&&screen.width)||0, sh=(window.screen&&screen.height)||0;
      this.L=(Math.min(sw,sh)>=900)||((window.devicePixelRatio||1)<1.5);
      for(var k in this.bg) this.load('bg:'+k,this.bg[k].f,this.L);
      for(k in this.car) this.load('car:'+k,this.car[k],this.L);
      for(k in this.rear) this.load('rear:'+k,this.rear[k].f,true);   /* 후면 3종 242KB — 부팅 때 전부 */
      this.ok=true;
    }catch(e){ this.ok=false; }
  },
  setMode:function(on){
    var q=false; try{ q=/[?&]hd=0\b/.test(location.search); }catch(e){}
    if(q) on=false;
    this.on=!!on;
    if(this.on){ if(!this.inited){ this.init(); } else this.ok=true; }
    else this.ok=false;
  },
  bgImg:function(id){ var im=this.img['bg:'+id]; return (this.rdy['bg:'+id]&&im&&im.naturalWidth)?im:null; },
  carImg:function(id){ var im=this.img['car:'+id]; return (this.rdy['car:'+id]&&im&&im.naturalWidth)?im:null; },
  rearImg:function(id){ var im=this.img['rear:'+id]; return (this.rdy['rear:'+id]&&im&&im.naturalWidth)?im:null; },
  carUrl:function(id){ return this.car[id]?this.url(this.car[id],this.L):''; }
};
/* HD 파노라마 매핑: 스타디움 계열 4장면만 (나머지 96장면은 기존 2D 연출 유지) */
var HD_PRESET_BG={ '챔피언 스타디움':'daylight-gp', '노을 스타디움':'sunset-gp', '밤 스타디움':'rain-night-gp', '불꽃 스타디움':'rain-night-gp' };
function hdBgOfPreset(P_){ if(!HD.ok||!HD.on||!P_||P_.fam!=='stadium') return null; return HD_PRESET_BG[P_.name]||null; }
function hdRoadColors(pi){
  var id=HD_PRESET_BG[(PRESETS[pi]||{}).name]; if(!id||!HD.bg[id]) return null;
  var c=HD.bg[id]; return { road:c.road, rumble:c.rumble, lane:c.lane };
}
function hdOnAssetReady(key){
  if(key && key.indexOf('car:')===0){ try{ hdSyncStage(); }catch(e){} }
}
/* HD 후면 스프라이트 — 스포츠카/레이싱카/황금 F1. 고른 색이 리버리와 다르면 미세 틴트. */
function hdRearSprite(type,hex){
  if(!HD.ok||!HD.on) return null;
  var e=HD.rear[type]; if(!e) return null;
  var img=HD.rearImg(type); if(!img) return null;
  var hx=(hex||'').toLowerCase();
  var spr=HD.spr[type];
  if(!spr){
    var cv=document.createElement('canvas'); cv.width=e.w; cv.height=e.h;
    spr=HD.spr[type]={cv:cv,w:e.w,h:e.h,pad:e.pad,foot:e.h-e.pad,deg:0,tint:'',bk:null};
  }
  if(spr.tint!==hx){
    var g=spr.cv.getContext('2d');
    g.setTransform(1,0,0,1,0,0);
    g.globalCompositeOperation='source-over'; g.globalAlpha=1;
    g.clearRect(0,0,e.w,e.h);
    g.imageSmoothingEnabled=true; g.imageSmoothingQuality='high';
    g.drawImage(img,0,0,e.w,e.h);
    if(hx && hx!==colorOf(e.clr).hex.toLowerCase()){
      g.globalCompositeOperation='source-atop';
      g.globalAlpha=HD.TINT_A; g.fillStyle=hx;
      g.fillRect(0,0,e.w,e.h);
      g.globalAlpha=1; g.globalCompositeOperation='source-over';
    }
    spr.tint=hx; spr.bk=null;
  }
  return spr;
}
/* ---------- 차고 HD 쇼룸 히어로 · 카드 · 안내 칩 ---------- */
function hdStageCarId(){ try{ return stageCar().id||''; }catch(e){ return ''; } }
function hdStageHeroOn(){
  if(!HD.ok||!HD.on||!HD.view.hero) return false;
  var id=hdStageCarId();
  return !!(id && HD.car[id] && HD.rdy['car:'+id]);
}
function hdSyncStage(){
  var st=document.getElementById('gStage'); if(!st) return;
  var id=hdStageCarId();
  if(HD.view.car!==id){ HD.view.car=id; HD.view.hero=true; }   /* 차가 바뀌면 HD 쇼룸 컷을 먼저 보여 준다 */
  var can=!!(HD.ok&&HD.on&&id&&HD.car[id]);
  var hero=can&&hdStageHeroOn();
  var img=document.getElementById('hdHero');
  if(img){
    if(hero){ var src=HD.carUrl(id); if(img.getAttribute('data-src')!==src){ img.src=src; img.setAttribute('data-src',src); } }
    else if(img.getAttribute('data-src')){ img.removeAttribute('src'); img.removeAttribute('data-src'); }
  }
  st.classList.toggle('hdOn',hero);
  var tb=document.getElementById('hdToggleBtn'), tt=document.getElementById('hdToggleTxt');
  if(tb&&tt){
    tb.style.display=can?'':'none';
    tt.textContent=can?(hero?'360°':'HD 3D'):'360°';
    tb.setAttribute('aria-label',hero?T('hd_360_aria'):(can?T('hd_hero_aria'):'360°'));
    tb.setAttribute('aria-pressed',hero?'true':'false');
  }
  var nEl=document.getElementById('hdLivery');
  if(nEl){
    var note='';
    if(can&&HD.rdy['car:'+id]){
      var e=HD.rear[id];
      if(e){
        var sid=''; try{ sid=stageColorId(); }catch(err){}
        note=(sid===e.clr)?T('hd_note_live'):tf('hd_note_tint',colorName(colorOf(e.clr)),colorName(colorOf(sid)));
      } else note=T('hd_note_shop');
    }
    nEl.textContent=note;
    nEl.classList.toggle('on',!!note);
  }
}
function toggleHdHero(){
  var id=hdStageCarId();
  if(!(HD.ok&&HD.on&&id&&HD.car[id])) return;
  HD.view.hero=!HD.view.hero;
  try{ Snd.ensure(); Snd.tick(true); }catch(e){}
  hdSyncStage();
}
function paintGfxSeg(){
  var seg=$('#gfxSeg'); if(!seg) return;
  var bs=seg.querySelectorAll('button'), i, on;
  for(i=0;i<bs.length;i++){
    on=(bs[i].getAttribute('data-h')===(HD.on?'on':'off'));
    bs[i].classList.toggle('on',on);
    bs[i].setAttribute('aria-pressed',on?'true':'false');
    bs[i].textContent=T(bs[i].getAttribute('data-h')==='off'?'gfx_classic':'gfx_hd');
  }
}
function setGfxHd(v){
  CFG.hd=(v==='off')?'0':'1';
  saveCfg('hd');
  HD.setMode(CFG.hd!=='0');
  paintGfxSeg();
  try{ Snd.ensure(); Snd.tick(true); }catch(e){}
  buildHome();
}
try{ window.__HD=HD; }catch(e){}
'''
rep("""/* ================================================================
   v36 — 본게임 3인칭 주행 차량을 차고의 Three.js 3D 모델 그대로""",
HDJS + """/* ================================================================
   v36 — 본게임 3인칭 주행 차량을 차고의 Three.js 3D 모델 그대로""", 1, 'hd-block')

# ---------------------------------------------------------------- 14) init: HD.init + 바인딩
rep("""  buildTrack();
  PANEL_H=190;
  buildHome();
  sizeCanvas(); measurePanel(); sizeShowcase();""",
"""  try{ HD.init(); }catch(e){ HD.ok=false; }
  buildTrack();
  PANEL_H=190;
  buildHome();
  sizeCanvas(); measurePanel(); sizeShowcase();""", 1, 'init-hd')

rep("""  var camBtn=$('#camBtn');
  if(camBtn) camBtn.addEventListener('click',function(){
    setCam(camIsCockpit()?'3rd':'cockpit');
  },false);""",
"""  var camBtn=$('#camBtn');
  if(camBtn) camBtn.addEventListener('click',function(){
    setCam(camIsCockpit()?'3rd':'cockpit');
  },false);
  var gfxSeg=$('#gfxSeg');
  if(gfxSeg) gfxSeg.addEventListener('click',function(e){
    var b=e.target;
    while(b&&b!==gfxSeg&&b.tagName!=='BUTTON') b=b.parentNode;
    if(!b||b.tagName!=='BUTTON') return;
    setGfxHd(b.getAttribute('data-h'));
  },false);
  var hdTb=$('#hdToggleBtn');
  if(hdTb) hdTb.addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); toggleHdHero(); },false);
  var hdHeroEl=$('#hdHero');
  if(hdHeroEl) hdHeroEl.addEventListener('error',function(){ var id=hdStageCarId(); if(id){ HD.rdy['car:'+id]=false; try{ hdSyncStage(); }catch(err){} } },false);
  document.addEventListener('error',function(e){ var t=e.target; if(t&&t.tagName==='IMG'&&t.classList&&t.classList.contains('hdThumbImg')){ t.style.display='none'; } },true);""",
    1, 'init-bind')

# ---------------------------------------------------------------- 15) __mgr 진단 API
rep("""    version:function(){ return MG_VER; },""",
"""    version:function(){ return MG_VER; },
    /* ── v51 검수용: HD 에셋 로더 · 파노라마 · 후면 스프라이트 · 차고 HD 쇼룸 ── */
    hd:function(){ return { on:HD.on, ok:HD.ok, L:HD.L, rdy:HD.rdy, drawn:window.__hdSkyDrawn===true, info:window.__hdSkyInfo||null,
                            spr:Object.keys(HD.spr), view:HD.view.hero, hero:hdStageHeroOn(), heroSrc:(function(){var im=$('#hdHero'); return im?(im.getAttribute('src')||''):'';})(),
                            badge:(function(){var el=$('#hdBadge'); return !!(el&&getComputedStyle(el).display!=='none');})(),
                            note:(function(){var el=$('#hdLivery'); return el?el.textContent:'';})() }; },
    setHd:function(v){ setGfxHd(v?'on':'off'); return HD.on; },
    hdHero:function(){ toggleHdHero(); return HD.view.hero; },""", 1, 'mgr-hd')

io.open(IDX, 'w', encoding='utf-8', newline='').write(n)
print('index v51 patched:', len(done), 'steps |', len(n.encode('utf-8')), 'bytes')

# ---------------------------------------------------------------- 16) sw.js
s = io.open(SW, encoding='utf-8').read()
oldc = "const CACHE = 'math-racing-v50-1';   /* v50.1: 응용 도전 2단계 연속 할인('할인 후 10% 한 번 더') → 1단계 할인(정가×할인율 한 번)으로 완화 */"
newc = "const CACHE = 'math-racing-v51';   /* v51: HD F1 경기장 파노라마 3종 · HD 3D 쇼룸/차량 카드 9종 · HD 후면 스프라이트 3종 */"
assert s.count(oldc) == 1
s = s.replace(oldc, newc, 1)
olda = "  BASE + 'fonts/barlow-condensed-blackitalic.woff2',\n];"
newa = """  BASE + 'fonts/barlow-condensed-blackitalic.woff2',
  // 2026-12-25 v51: HD 에셋 — M 티어 12장 + 후면 스프라이트 3장(합 864.8KB). L 티어는 정적 파일 캐시에 맡긴다.
  BASE + 'hd/bg/daylight-gp-m.webp', BASE + 'hd/bg/sunset-gp-m.webp', BASE + 'hd/bg/rain-night-gp-m.webp',
  BASE + 'hd/cars/car-02-truck-m.webp', BASE + 'hd/cars/car-03-suv-m.webp', BASE + 'hd/cars/car-04-sedan-m.webp',
  BASE + 'hd/cars/car-05-coupe-m.webp', BASE + 'hd/cars/car-06-sports-m.webp', BASE + 'hd/cars/car-07-race-m.webp',
  BASE + 'hd/cars/car-08-muscle-m.webp', BASE + 'hd/cars/car-09-ship-m.webp', BASE + 'hd/cars/car-10-goldf1-m.webp',
  BASE + 'hd/rear/rear-sports.webp', BASE + 'hd/rear/rear-race.webp', BASE + 'hd/rear/rear-goldf1.webp',
];"""
assert s.count(olda) == 1
s = s.replace(olda, newa, 1)
io.open(SW, 'w', encoding='utf-8', newline='').write(s)
print('sw.js v51 patched')
