#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v53b — 갓길 그라디언트 개선: 지평선 줄 색 → 사진 길가(잔디·눈·자갈·모래·아스팔트) 톤으로 18% 전환.
   · HD.bg 각 항목에 g:[왼,오른쪽] 길가 톤 추가
   · hdGround: 96×64 box 캔버스 캐시 (cols → g 전환 알파 램프)
   · hdPanorama: box 를 한 번에 drawImage"""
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


# 1) HD.bg 각 줄에 갓길 톤 g:[좌,우] 추가
GB = [
 ("'daylight-gp':  { f:'bg/daylight-gp',   hY:0.574, cut:0.570,", "'daylight-gp':  { f:'bg/daylight-gp',   hY:0.574, cut:0.570, g:['#7b7264','#968875'],"),
 ("'sunset-gp':    { f:'bg/sunset-gp',     hY:0.652, cut:0.648,", "'sunset-gp':    { f:'bg/sunset-gp',     hY:0.652, cut:0.648, g:['#a2856a','#a58769'],"),
 ("'rain-night-gp':{ f:'bg/rain-night-gp', hY:0.610, cut:0.606,", "'rain-night-gp':{ f:'bg/rain-night-gp', hY:0.610, cut:0.606, g:['#141b22','#182028'],"),
 ("'desert-stadium':  { f:'bg/desert-stadium',  hY:0.565, cut:0.561,", "'desert-stadium':  { f:'bg/desert-stadium',  hY:0.565, cut:0.561, g:['#a28062','#8f7660'],"),
 ("'neon-city-gp':    { f:'bg/neon-city-gp',    hY:0.605, cut:0.600,", "'neon-city-gp':    { f:'bg/neon-city-gp',    hY:0.605, cut:0.600, g:['#3a3d43','#41444a'],"),
 ("'alpine-snow-gp':  { f:'bg/alpine-snow-gp',  hY:0.518, cut:0.514,", "'alpine-snow-gp':  { f:'bg/alpine-snow-gp',  hY:0.518, cut:0.514, g:['#b9c4cf','#d6dde4'],"),
 ("'sakura-spring-gp':{ f:'bg/sakura-spring-gp', hY:0.595, cut:0.585,", "'sakura-spring-gp':{ f:'bg/sakura-spring-gp', hY:0.595, cut:0.585, g:['#94a272','#c2a4ad'],"),
 ("'coral-coast-gp':   { f:'bg/coral-coast-gp',   hY:0.482, cut:0.478,", "'coral-coast-gp':   { f:'bg/coral-coast-gp',   hY:0.482, cut:0.478, g:['#5f7d51','#7d8b63'],"),
 ("'jungle-ruin-gp':   { f:'bg/jungle-ruin-gp',   hY:0.568, cut:0.564,", "'jungle-ruin-gp':   { f:'bg/jungle-ruin-gp',   hY:0.568, cut:0.564, g:['#44563a','#3c4f35'],"),
 ("'volcano-night-gp': { f:'bg/volcano-night-gp', hY:0.604, cut:0.600,", "'volcano-night-gp': { f:'bg/volcano-night-gp', hY:0.604, cut:0.600, g:['#3d2e2b','#46322e'],"),
 ("'galaxy-arena-gp':  { f:'bg/galaxy-arena-gp',  hY:0.665, cut:0.660,", "'galaxy-arena-gp':  { f:'bg/galaxy-arena-gp',  hY:0.665, cut:0.660, g:['#414b56','#4a5560'],"),
]
for a, b in GB:
    rep(a, b, 1, 'g-' + a.split(':')[0].strip("'"))

rep("""  /* hY: 그림의 지평선(도로 시작선) y 비율(실측) · cut: 그림을 자르는 선(지평선 바로 위, 이 아래 사진 도로·연석은 절대 안 그린다)
     road/rumble/lane: HD 경기장에서 도로에 쓰는 색 (v53: 모든 HD 경기장 지평선 재실측 + cut 추가) */""",
"""  /* hY: 그림의 지평선(도로 시작선) y 비율(실측) · cut: 그림을 자르는 선(지평선 바로 위, 이 아래 사진 도로·연석은 절대 안 그린다)
     g: 지평선 아래 갓길 그라디언트의 [왼쪽, 오른쪽] 톤 — 사진의 잔디·벚꽃·눈·자갈·사막·아스팔트 평균 톤
     road/rumble/lane: HD 경기장에서 도로에 쓰는 색 (v53: 모든 HD 경기장 지평선 재실측 + cut 추가) */""", 1, 'bg-comment')

# 2) hdGround: box 캔버스 추가
rep("""    var fr=Math.max(3, Math.round(ih*0.035));
    var fc=document.createElement('canvas'); fc.width=out.fw; fc.height=out.fh;""",
"""    /* box: 지평선 줄 색(cols) → 18% 사이에 길가 톤(g)으로 부드럽게 바뀌는 96×64 그라디언트 필드 */
    var bw2=96, bh2=64, g2=cfg&&cfg.g;
    var box=document.createElement('canvas'); box.width=bw2; box.height=bh2;
    var bx=box.getContext('2d');
    bx.imageSmoothingEnabled=true; bx.imageSmoothingQuality='high';
    bx.drawImage(c, 0,0,N,1, 0,0,bw2,bh2);
    var gc=document.createElement('canvas'); gc.width=bw2; gc.height=bh2;
    var gx=gc.getContext('2d');
    var gg=gx.createLinearGradient(0,0,bw2,0);
    var gc0=(g2&&g2[0])||hexStr(cols[0][0],cols[0][1],cols[0][2]);
    var gc1=(g2&&g2[1])||hexStr(cols[N-1][0],cols[N-1][1],cols[N-1][2]);
    gg.addColorStop(0,gc0); gg.addColorStop(1,gc1);
    gx.fillStyle=gg; gx.fillRect(0,0,bw2,bh2);
    gx.globalCompositeOperation='destination-in';
    var am=gx.createLinearGradient(0,0,0,bh2);
    am.addColorStop(0,'rgba(0,0,0,0)'); am.addColorStop(0.18,'rgba(0,0,0,1)');
    gx.fillStyle=am; gx.fillRect(0,0,bw2,bh2);
    gx.globalCompositeOperation='source-over';
    bx.drawImage(gc,0,0);
    out.box=box;
    var fr=Math.max(3, Math.round(ih*0.035));
    var fc=document.createElement('canvas'); fc.width=out.fw; fc.height=out.fh;""", 1, 'ground-box')

rep("  var N=24, out={ cols:null, cut:cut, fw:256, fh:32, feather:null };",
    "  var N=24, out={ cols:null, cut:cut, fw:256, fh:32, feather:null, box:null };", 1, 'ground-out')
rep("  }catch(e){ out.cols=null; out.feather=null; }\n  im.__hdGnd=out; return out;",
    "  }catch(e){ out.cols=null; out.feather=null; out.box=null; }\n  im.__hdGnd=out; return out;", 1, 'ground-catch')

# 3) hdPanorama: box drawImage
rep("""  /* 지평선 아래: 사진 길가 톤 그라디언트 (게임 도로는 이 위에 나중에 그려진다) */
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
  }""",
"""  /* 지평선 아래: 사진 길가 톤 그라디언트 (게임 도로는 이 위에 나중에 그려진다)
     gnd.box = [지평선 줄 색(사진과 이어짐) → 위 18% 안에 길가 잔디·눈·자갈 톤으로 부드럽게 전환] */
  if(yCut<H-0.5){
    var fy=yCut-0.5, fh2=H-fy;
    if(gnd.box) ctx.drawImage(gnd.box, dx, fy, dw, fh2);
    else {
      var hg=ctx.createLinearGradient(dx,0,dx+dw,0); hg.addColorStop(0,'#4a9144'); hg.addColorStop(1,'#3d7a39');
      ctx.fillStyle=hg; ctx.fillRect(0,fy,W,fh2);
    }
    var vg=ctx.createLinearGradient(0,yCut,0,H);      /* 가까운 갓길일수록 살짝 어둡게 */
    vg.addColorStop(0,'rgba(0,0,0,0)'); vg.addColorStop(0.55,'rgba(0,0,0,.10)'); vg.addColorStop(1,'rgba(0,0,0,.30)');
    ctx.fillStyle=vg; ctx.fillRect(0,fy,W,fh2);
  }""", 1, 'panorama-box')

# 4) QA 훅 ground: box 확인
rep("""                            ground:(function(){ var im=HD.img['bg:'+((window.__hdSkyInfo||{}).a||'')]; return !!(im&&im.__hdGnd&&im.__hdGnd.cols); })(),""",
"""                            ground:(function(){ var im=HD.img['bg:'+((window.__hdSkyInfo||{}).a||'')]; return !!(im&&im.__hdGnd&&im.__hdGnd.cols&&im.__hdGnd.box); })(),""", 1, 'hook-ground')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('PATCH_V53B OK | ops', len(done), '| bytes', len(orig), '->', len(s), '|', ', '.join(done))
