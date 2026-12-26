#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v54 → v55 패치.
   v55 두 가지:
   A) 오리지널 3D 차량 9대 전면 교체 (work/math-racing-hd/original-cars-v1 → hd/cars 9대 + hd/rear 9종, 고양이 카트 3종 유지)
      · HD.rear 9종 크기(w×h)를 새 누끼 실측값으로 갱신 (pad 16 · clr 유지 · ship wf 1.5 유지)
   B) 108개 프리셋 ALL HD 배경 매핑 (v55 버그 수정 — '벚꽃 흩날리는 빌딩숲' 등 96개 2D 만화 배경 + HD 차 불일치 제거)
      · hdBgOfPreset(P_) — 스타디움 12종 고정 매핑 + 나머지 96종은 이름 키워드 → 팔레트/날씨 → 계열(fam) 순으로 11종 HD 경기장에 매핑
      · hdRoadColors(pi) — hdBgOfPreset(PRESETS[pi]) 사용 (108개 전부 HD 도로/연석/차선 색)
      · drawSeg hdSt — fam==='stadium' 제한 제거 (HD 파노라마가 그려진 프레임이면 모든 계열이 HD 경로)
      · 터널 6종 — HD 모드에서는 터널 2D 오버레이(tunnelMask/tunnelW) 끄고 HD 파노라마 위로 달린다 (?hd=0 또는 HD 이미지 실패 시 기존 2D 터널 그대로)
      · 2D 평면 배경은 ?hd=0 또는 HD.ok===false(이미지 차단)일 때만 폴백
"""
import io

P = '/workspace/work/tmp-mr-v50/math-racing/index.html'
s = io.open(P, encoding='utf-8').read()
orig_len = len(s)
DONE = []


def rep(old, new, cnt=1, tag=''):
    global s
    c = s.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:160])
    s = s.replace(old, new, cnt)
    DONE.append(tag)


# ────────────────────────────────────────────────────────────────
# 0) 버전
# ────────────────────────────────────────────────────────────────
rep("var MG_VER='v54';", "var MG_VER='v55';", 1, 'ver')

# ────────────────────────────────────────────────────────────────
# 1) HD.rear 9종 새 크기 (오리지널 9대 후면 누끼) + 주석
# ────────────────────────────────────────────────────────────────
rep("""   v51 HD 에셋 하이브리드 — HD F1 경기장 파노라마 3종 · HD 3D 쇼룸 차량 9종 · 후면 스프라이트 3종
   v52 확장 — HD 경기장 4종 더(총 7종) · 고양이 카트 3종 HD 쇼룸(총 12종) · 후면 스프라이트 4종 더(총 7종)
   v53 확장 — HD 경기장 4종 더(총 11종) · 후면 스프라이트 5종 더(총 12종 = 전 차량) · 이중 도로 제거(지평선 아래 갓길 그라디언트)""",
    """   v51 HD 에셋 하이브리드 — HD F1 경기장 파노라마 3종 · HD 3D 쇼룸 차량 9종 · 후면 스프라이트 3종
   v52 확장 — HD 경기장 4종 더(총 7종) · 고양이 카트 3종 HD 쇼룸(총 12종) · 후면 스프라이트 4종 더(총 7종)
   v53 확장 — HD 경기장 4종 더(총 11종) · 후면 스프라이트 5종 더(총 12종 = 전 차량) · 이중 도로 제거(지평선 아래 갓길 그라디언트)
   v55 교체 — 실차 브랜드 위험 있던 9대를 오리지널 창작 3D 차량 9대(work/math-racing-hd/original-cars-v1)로 전면 교체
              · hd/cars car-02~car-10 (L/M) · hd/rear 9종(아래 w/h = 새 누끼 실측값, pad 16) · 고양이 카트 3종은 그대로 유지""",
    1, 'hd-comment')

rep("""  rear:{ sports:{ f:'rear/rear-sports', w:988, h:599, pad:16, clr:'red' },
         race:  { f:'rear/rear-race',   w:762, h:588, pad:16, clr:'cyan' },
         goldf1:{ f:'rear/rear-goldf1', w:876, h:565, pad:16, clr:'amber' },
         /* v52: assets2 후면 스프라이트 4종 — clr은 차체 리버리와 가장 가까운 팔레트 색 */
         truck: { f:'rear/rear-truck',  w:794, h:597, pad:16, clr:'midnight' },
         suv:   { f:'rear/rear-suv',    w:599, h:610, pad:16, clr:'mint' },
         coupe: { f:'rear/rear-coupe',  w:684, h:476, pad:16, clr:'midnight' },
         muscle:{ f:'rear/rear-muscle', w:742, h:528, pad:16, clr:'orange' },
         /* v53: assets3 후면 스프라이트 5종 — 남은 5종까지 채워 12종 전 차량 HD 후면(아래 wf: 가로로 긴 스프라이트 배율) */
         cat:      { f:'rear/rear-cat-a', w:578,  h:576, pad:16, clr:'pink' },
         catf1:    { f:'rear/rear-cat-b', w:650,  h:536, pad:16, clr:'pink' },
         catbubble:{ f:'rear/rear-cat-c', w:630,  h:603, pad:16, clr:'pink' },
         sedan:    { f:'rear/rear-sedan', w:758,  h:579, pad:16, clr:'pearl' },
         ship:     { f:'rear/rear-ship',  w:1249, h:514, pad:16, clr:'pearl', wf:1.5 } },""",
    """  /* v55: 오리지널 9대 후면 스프라이트 — w×h 는 새 누끼(알파 bbox+16px 패드) 실측값, clr 은 차체 리버리와 가장 가까운 팔레트 색 */
  rear:{ sports:{ f:'rear/rear-sports', w:986,  h:644, pad:16, clr:'red' },
         race:  { f:'rear/rear-race',   w:828,  h:596, pad:16, clr:'cyan' },
         goldf1:{ f:'rear/rear-goldf1', w:886,  h:604, pad:16, clr:'amber' },
         truck: { f:'rear/rear-truck',  w:949,  h:701, pad:16, clr:'midnight' },
         suv:   { f:'rear/rear-suv',    w:976,  h:756, pad:16, clr:'mint' },
         coupe: { f:'rear/rear-coupe',  w:873,  h:576, pad:16, clr:'midnight' },
         muscle:{ f:'rear/rear-muscle', w:718,  h:708, pad:16, clr:'orange' },
         /* v52/v53 고양이 카트 3종 — 이미 확정·적용된 상태라 v55에서도 그대로 유지 */
         cat:      { f:'rear/rear-cat-a', w:578,  h:576, pad:16, clr:'pink' },
         catf1:    { f:'rear/rear-cat-b', w:650,  h:536, pad:16, clr:'pink' },
         catbubble:{ f:'rear/rear-cat-c', w:630,  h:603, pad:16, clr:'pink' },
         sedan:    { f:'rear/rear-sedan', w:1250, h:639, pad:16, clr:'pearl' },
         ship:     { f:'rear/rear-ship',  w:1246, h:654, pad:16, clr:'pearl', wf:1.5 } },""",
    1, 'hd-rear')

# ────────────────────────────────────────────────────────────────
# 2) 108개 프리셋 ALL → 11종 HD 경기장 매핑
# ────────────────────────────────────────────────────────────────
rep("""/* HD 파노라마 매핑: 스타디움 계열 12장면 (v53에서 assets4 4종 추가 — 나머지 96장면은 기존 2D 연출 유지) */
var HD_PRESET_BG={ '챔피언 스타디움':'daylight-gp', '노을 스타디움':'sunset-gp', '밤 스타디움':'rain-night-gp', '불꽃 스타디움':'rain-night-gp',
  '알프스 스노우 서킷':'alpine-snow-gp', '사쿠라 스프링 그랑프리':'sakura-spring-gp', '사막 스타디움':'desert-stadium', '네온 시티 그랑프리':'neon-city-gp',
  '산호 해안 그랑프리':'coral-coast-gp', '정글 유적 서킷':'jungle-ruin-gp', '화산 야간 그랑프리':'volcano-night-gp', '은하 아레나':'galaxy-arena-gp' };
function hdBgOfPreset(P_){ if(!HD.ok||!HD.on||!P_||P_.fam!=='stadium') return null; return HD_PRESET_BG[P_.name]||null; }
function hdRoadColors(pi){
  var id=HD_PRESET_BG[(PRESETS[pi]||{}).name]; if(!id||!HD.bg[id]) return null;
  var c=HD.bg[id]; return { road:c.road, rumble:c.rumble, lane:c.lane };
}""",
    """/* HD 파노라마 매핑 — v55: 108개 프리셋 ALL(100%)을 11종 HD F1 경기장 파노라마에 매핑한다.
   · 스타디움 12종은 v51~v53 고정 매핑 그대로.
   · 나머지 96종은 이름 키워드(계절·날씨·지형 — 벚꽃/눈/사막/해변/정글/화산/우주/네온/비/노을) → 팔레트·날씨 → 계열(fam) 순으로 고른다.
   · 2D 평면 배경은 ?hd=0 또는 HD.ok===false(HD 이미지 차단)일 때만 폴백으로 그린다. (v55: '벚꽃 흩날리는 빌딩숲' 등 96종 2D 배경 + HD 차 불일치 수정) */
var HD_PRESET_BG={ '챔피언 스타디움':'daylight-gp', '노을 스타디움':'sunset-gp', '밤 스타디움':'rain-night-gp', '불꽃 스타디움':'rain-night-gp',
  '알프스 스노우 서킷':'alpine-snow-gp', '사쿠라 스프링 그랑프리':'sakura-spring-gp', '사막 스타디움':'desert-stadium', '네온 시티 그랑프리':'neon-city-gp',
  '산호 해안 그랑프리':'coral-coast-gp', '정글 유적 서킷':'jungle-ruin-gp', '화산 야간 그랑프리':'volcano-night-gp', '은하 아레나':'galaxy-arena-gp' };
var HD_BG_IDS=['daylight-gp','sunset-gp','rain-night-gp','desert-stadium','neon-city-gp','alpine-snow-gp','sakura-spring-gp','coral-coast-gp','jungle-ruin-gp','volcano-night-gp','galaxy-arena-gp'];
function hdBgByRule(P_){
  var nm=String(P_.name||''), nf=nm.replace(/빌딩숲/g,''), pal=String(P_.pal||''), wtr=String(P_.weather||''), fam=String(P_.fam||'');
  /* 1) 이름 키워드 — 자연 경관·날씨가 먼저, 도시·시간은 뒤 (예: '벚꽃 흩날리는 빌딩숲' → 사쿠라, '단풍 든 빌딩숲' → 노을) */
  if(/벚꽃|사쿠라|봄꽃|봄 |꽃밭|꽃/.test(nm)) return 'sakura-spring-gp';
  if(/눈|겨울|설산|설원|빙하|얼음|스노우/.test(nm)) return 'alpine-snow-gp';
  if(/사막|협곡|피라미드|모래|오아시스|캐니언/.test(nm)) return 'desert-stadium';
  if(/바다|바닷|해변|해안|산호|항구|마리나|등대|요트|하와이/.test(nm)) return 'coral-coast-gp';
  if(/정글|열대|밀림|유적|동굴|나무|숲/.test(nf)) return 'jungle-ruin-gp';
  if(/화산|용암|지옥|불꽃/.test(nm)) return 'volcano-night-gp';
  if(/우주|은하|별빛|별똥별|보름달|달 |행성|외계/.test(nm)) return 'galaxy-arena-gp';
  if(/네온|사이버|야경|도시|라스베이거스|대로|거리|전광판|카지노/.test(nm)) return 'neon-city-gp';
  if(/빌딩/.test(nm) && /밤|자정/.test(nm)) return 'neon-city-gp';
  if(/비 ?(오|내|갠)|폭우|소나기|폭풍|번개|밤/.test(nm)) return 'rain-night-gp';
  if(/노을|단풍|석양|황혼|새벽/.test(nm)) return 'sunset-gp';
  /* 2) 팔레트·날씨 */
  if(wtr==='snow'||pal==='snow') return 'alpine-snow-gp';
  if(wtr==='petal'||pal==='candy') return 'sakura-spring-gp';
  if(wtr==='ember') return 'volcano-night-gp';
  if(pal==='space'||pal==='aurora') return 'galaxy-arena-gp';
  if(wtr==='rain') return 'rain-night-gp';
  if(pal==='dusk'||pal==='dawn'||pal==='sunset') return 'sunset-gp';
  if(pal==='night'||pal==='moon') return 'rain-night-gp';
  /* 3) 계열(fam) */
  if(fam==='city'||fam==='vegas'||fam==='tunnel') return 'neon-city-gp';
  if(fam==='beach') return 'coral-coast-gp';
  if(fam==='canyon') return 'desert-stadium';
  if(fam==='sakura') return 'sakura-spring-gp';
  if(fam==='maple') return 'sunset-gp';
  if(fam==='alpine') return 'alpine-snow-gp';
  if(fam==='aurora') return 'galaxy-arena-gp';
  return 'daylight-gp';
}
function hdBgOfPreset(P_){ if(!HD.ok||!HD.on||!P_) return null; var id=HD_PRESET_BG[P_.name]||hdBgByRule(P_); return HD.bg[id]?id:null; }
function hdRoadColors(pi){
  var id=hdBgOfPreset(PRESETS[pi]); if(!id||!HD.bg[id]) return null;
  var c=HD.bg[id]; return { road:c.road, rumble:c.rumble, lane:c.lane };
}""",
    1, 'hd-bg-map')

# ────────────────────────────────────────────────────────────────
# 3) HD 파노라마가 그려진 프레임 = 모든 계열이 HD 경로 (2D 지면·길가 소품·관중석 생략)
# ────────────────────────────────────────────────────────────────
rep("""function drawSeg(s){
  var a=s.p1.screen, b=s.p2.screen, fam=s.biome;
  if(b.y>H+2){
    if(fam==='tunnel') tunnelSurf(s);
    return;
  }
  if(a.w<0.4) return;
  var alt=s.i%2;

  /* 지면 — v33: 터널 안에서는 바깥 지형(잔디·물)이 벽 밖으로 새지 않게 어둡게 깐다 */
  var inTun=(TUNMASK>0.35&&fam!=='tunnel');
  /* v51: HD 파노라마 경기장 구간 — 파노라마의 자기 지면·관중석·건물을 살리고 도로만 얹는다 */
  var hdSt=(fam==='stadium' && window.__hdSkyDrawn===true && TUNMASK<0.05);
  if(!hdSt) q(a.x,a.y,a.w*10,b.x,b.y,b.w*10,inTun?'#0a0b14':s.gcol[0]);""",
    """function drawSeg(s){
  var a=s.p1.screen, b=s.p2.screen, fam=s.biome;
  /* v55: HD 파노라마가 그려진 프레임이면 계열과 무관하게 HD 경로 — 파노라마의 자기 지면·건물·명소를 살리고 도로만 얹는다 */
  var hdSt=(window.__hdSkyDrawn===true && TUNMASK<0.05);
  if(b.y>H+2){
    if(fam==='tunnel' && !hdSt) tunnelSurf(s);
    return;
  }
  if(a.w<0.4) return;
  var alt=s.i%2;

  /* 지면 — v33: 터널 안에서는 바깥 지형(잔디·물)이 벽 밖으로 새지 않게 어둡게 깐다 */
  var inTun=(TUNMASK>0.35&&fam!=='tunnel');
  if(!hdSt) q(a.x,a.y,a.w*10,b.x,b.y,b.w*10,inTun?'#0a0b14':s.gcol[0]);""",
    1, 'drawseg-hdst')

rep("""  SEAS=seasOfPi(s.pi);
  if(fam==='tunnel') tunnelSurf(s);
  else if(inTun){ /* 터널 안: 가드레일·관중석·나무·풍차 같은 바깥 소품 생략 */ }
  else if(hdSt){ /* v51 HD 경기장: 파노라마가 관중석·건물·조명을 그대로 그린다 → 2D 관중석·소품 생략 */ }
  else {""",
    """  SEAS=seasOfPi(s.pi);
  if(hdSt){ /* v51/v55 HD 파노라마: 파노라마가 관중석·건물·조명·터널 벽을 그대로 그린다 → 2D 소품 생략 */ }
  else if(fam==='tunnel') tunnelSurf(s);
  else if(inTun){ /* 터널 안: 가드레일·관중석·나무·풍차 같은 바깥 소품 생략 */ }
  else {""",
    1, 'drawseg-tail')

# ────────────────────────────────────────────────────────────────
# 4) 터널 6종 — HD 모드에서는 2D 터널 오버레이를 끄고 HD 파노라마 위로 달린다 (?hd=0·이미지 차단 시 기존 2D 터널 유지)
# ────────────────────────────────────────────────────────────────
rep("""function tunnelW(i){
  var s=sceneOf(i), fam=PRESETS[s.pi].fam;
  if(fam!=='tunnel') return 0;
  return clamp(Math.min((i-s.a)/12,(s.b-i)/12),0,1);
}""",
    """function tunnelW(i){
  if(HD.ok&&HD.on) return 0;               /* v55: HD 모드에서는 2D 터널 터널감(천장·벽) 대신 HD 파노라마 경기장을 쓴다 */
  var s=sceneOf(i), fam=PRESETS[s.pi].fam;
  if(fam!=='tunnel') return 0;
  return clamp(Math.min((i-s.a)/12,(s.b-i)/12),0,1);
}""",
    1, 'tunnelW')

rep("""var TUNNEL_SPANS=[];
function tunnelMask(i){
  var best=0, k, sp;""",
    """var TUNNEL_SPANS=[];
function tunnelMask(i){
  if(HD.ok&&HD.on) return 0;               /* v55: HD 모드에서는 터널 프리셋도 HD 파노라마(2D 터널 막 없음) */
  var best=0, k, sp;""",
    1, 'tunnelMask')

# ────────────────────────────────────────────────────────────────
# 5) __mgr 검수 API — 108개 프리셋 → HD 배경 매핑 조회 (verify_v55 108/108 검사용)
# ────────────────────────────────────────────────────────────────
rep("    biomes:function(){ return PRESETS.map(function(b){ return { id:b.id, n:b.i+1, label:b.name, icon:b.icon, fam:b.fam, pal:b.pal, weather:b.weather }; }); },",
    "    biomes:function(){ return PRESETS.map(function(b){ return { id:b.id, n:b.i+1, label:b.name, icon:b.icon, fam:b.fam, pal:b.pal, weather:b.weather }; }); },\n    /* v55 검수용: 108개 프리셋 전부 → HD 배경 11종 매핑 (null 이면 2D 폴백) */\n    hdBgMap:function(){ return PRESETS.map(function(b){ var id=hdBgOfPreset(b); return { n:b.i+1, name:b.name, fam:b.fam, pal:b.pal, weather:b.weather, bg:id, valid:!!id && HD_BG_IDS.indexOf(id)>=0 }; }); },",
    1, 'mgr-hdbgmap')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched v55 | steps', len(DONE), '| bytes', orig_len, '->', len(s.encode('utf-8')))
print('done:', ', '.join(DONE))
