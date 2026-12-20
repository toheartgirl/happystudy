# -*- coding: utf-8 -*-
"""v45 3D reflection alignment fix (showroom / garage / title sprite / 2D fallback)."""
import io

P = '/workspace/work/happystudy/math-racing/index.html'
s = io.open(P, encoding='utf-8').read()

def rep(old, new, cnt=1):
    global s
    n = s.count(old)
    assert n == cnt, (n, old[:90].replace('\n', '⏎'))
    s = s.replace(old, new, cnt)

# 1) s3dDraw: optional mirror render about the ground plane (y = 0)
rep("""function s3dDraw(key,W,H,dpr,yaw,type,hex,L){
  var st=s3dStage(key);
  if(!st) return null;
  if(st.q===undefined) st.q=1;
  var pw=Math.max(1,Math.round(W*dpr*st.q)), ph=Math.max(1,Math.round(H*dpr*st.q));
  if(st.pw!==pw||st.ph!==ph){ st.pw=pw; st.ph=ph; st.r.setSize(pw,ph,false); }
  if(st.type!==type) s3dAttach(st,type);
  if(st.hex!==hex) s3dTint(st,hex);
  st.pivot.rotation.set(0,-yaw,0);""",
"""function s3dDraw(key,W,H,dpr,yaw,type,hex,L,mirror){
  var st=s3dStage(key);
  if(!st) return null;
  if(st.q===undefined) st.q=1;
  var pw=Math.max(1,Math.round(W*dpr*st.q)), ph=Math.max(1,Math.round(H*dpr*st.q));
  if(st.pw!==pw||st.ph!==ph){ st.pw=pw; st.ph=ph; st.r.setSize(pw,ph,false); }
  if(st.type!==type) s3dAttach(st,type);
  if(st.hex!==hex) s3dTint(st,hex);
  st.pivot.rotation.set(0,-yaw,0);
  /* v45: 바닥 반사는 지면(y=0) 기준 3D 거울상 — 같은 카메라로 한 번 더 그린다.
     타이어가 닿는 접지점(y=0)이 거울면이라 반사된 바퀴가 실제 바퀴와 정확히 만난다. */
  st.pivot.scale.set(1, mirror?-1:1, 1);""")

# 2) paintShowcase3D: copy normal render, render mirrored, draw reflection (clipped) then normal
rep("""function paintShowcase3D(g,W,H,ST,t,opt,L,car,hex){
  var dpr=ST.dpr||1;
  var now=(window.performance&&performance.now)?performance.now():Date.now();
  var cv=s3dDraw(ST.__k||'stage',W,H,dpr,ST.yaw,car.id,hex,L);
  if(!cv){ paintShowcase2D(g,W,H,ST,t,opt,L,car,hex); return; }
  /* 받침 위 반사 — 3D 차량을 아래로 뒤집어 받침 안에만 비친다 */
  g.save();
  g.beginPath(); g.ellipse(L.cx,L.pedY,L.rx*0.98,L.ry*0.98,0,0,TAU); g.clip();
  g.globalAlpha=0.17;
  g.translate(0,2*L.cy0); g.scale(1,-1);
  g.drawImage(cv,0,0,W,H);
  g.restore();
  g.globalAlpha=1;
  /* 차량 */
  g.drawImage(cv,0,0,W,H);""",
"""function paintShowcase3D(g,W,H,ST,t,opt,L,car,hex){
  var dpr=ST.dpr||1;
  var now=(window.performance&&performance.now)?performance.now():Date.now();
  var key=ST.__k||'stage';
  var cv=s3dDraw(key,W,H,dpr,ST.yaw,car.id,hex,L);
  if(!cv){ paintShowcase2D(g,W,H,ST,t,opt,L,car,hex); return; }
  /* v45 받침 위 반사 —
     예전에는 받침 가운데 가로선(cy0)을 축으로 2D 상하 뒤집기만 했다. 카메라가
     비스듬히 내려다보는 원근 화면이라, 앞·뒤 바퀴의 접지 높이가 서로 달라
     뒤집힌 차가 실제 차와 어긋나 보였다(바퀴·차체 이중상).
     이제 지면(y=0)을 거울면으로 둔 3D 거울상을 같은 카메라로 한 번 더 그려
     받침 안에만 비친다. 접지점이 거울면 위라 반사된 바퀴가 제자리에 딱 붙는다. */
  var st=S3D.stages[key], sc2=null;
  if(st){
    if(!st.refl) st.refl=document.createElement('canvas');
    sc2=st.refl;
    if(sc2.width!==cv.width||sc2.height!==cv.height){ sc2.width=cv.width; sc2.height=cv.height; }
    var gR=sc2.getContext('2d');
    gR.clearRect(0,0,sc2.width,sc2.height);
    gR.drawImage(cv,0,0);
  }
  var cvM=s3dDraw(key,W,H,dpr,ST.yaw,car.id,hex,L,true);
  if(cvM){
    g.save();
    g.beginPath(); g.ellipse(L.cx,L.pedY,L.rx*0.98,L.ry*0.98,0,0,TAU); g.clip();
    g.globalAlpha=0.18;
    g.drawImage(cvM,0,0,W,H);
    g.restore();
    g.globalAlpha=1;
  }
  /* 차량 */
  if(sc2) g.drawImage(sc2,0,0,W,H);
  else g.drawImage(s3dDraw(key,W,H,dpr,ST.yaw,car.id,hex,L)||cv,0,0,W,H);""")

# 3) showArt: shadow / ship glow follow the ground plane's screen line (L.cy0), not pedY+3
rep("""  /* 차량 그림자 */
  g.save();
  g.translate(cx,pedY+3); g.scale(1,ry/rx*1.5);""",
"""  /* 차량 그림자 — v45: 차가 실제로 서 있는 지면 중심(L.cy0)에 맞춘다 */
  g.save();
  g.translate(cx,L.cy0); g.scale(1,ry/rx*1.5);""")

rep("""  if(car&&car.id==='ship'){
    g.save(); g.globalCompositeOperation='lighter';
    var hg=g.createRadialGradient(cx,pedY-2,2,cx,pedY-2,rx*0.62);
    hg.addColorStop(0,'rgba(120,240,255,.26)'); hg.addColorStop(1,'rgba(120,240,255,0)');
    g.fillStyle=hg;
    g.beginPath(); g.ellipse(cx,pedY-2,rx*0.62,ry*0.60,0,0,TAU); g.fill();
    g.restore();
  }""",
"""  if(car&&car.id==='ship'){
    g.save(); g.globalCompositeOperation='lighter';
    var hg=g.createRadialGradient(cx,L.cy0,2,cx,L.cy0,rx*0.62);
    hg.addColorStop(0,'rgba(120,240,255,.26)'); hg.addColorStop(1,'rgba(120,240,255,0)');
    g.fillStyle=hg;
    g.beginPath(); g.ellipse(cx,L.cy0,rx*0.62,ry*0.60,0,0,TAU); g.fill();
    g.restore();
  }""")

# 4) 2D fallback: project true mirrored vertices (y -> -y) instead of a 2D flip
rep("""  var pts=[], i, j, p;
  for(i=0;i<M.v.length;i++){
    p=M.v[i];
    var vx=p[0]*cY - p[2]*sY;
    var vz=p[0]*sY + p[2]*cY;
    var vy=p[1];
    var dep=vz*cP - vy*sP;
    var upv=vy*cP + vz*sP;
    var kk=camD/(camD+dep);
    pts.push([cx+vx*scale*kk, cy0-upv*scale*kk, dep]);
  }""",
"""  var pts=[], ptsM=[], i, j, p;
  for(i=0;i<M.v.length;i++){
    p=M.v[i];
    var vx=p[0]*cY - p[2]*sY;
    var vz=p[0]*sY + p[2]*cY;
    var vy=p[1];
    var dep=vz*cP - vy*sP;
    var upv=vy*cP + vz*sP;
    var kk=camD/(camD+dep);
    pts.push([cx+vx*scale*kk, cy0-upv*scale*kk, dep]);
    /* v45: 지면(y=0) 거울상 — y를 뒤집어 같은 카메라 식으로 따로 투영한다 */
    var vyM=-vy;
    var depM=vz*cP - vyM*sP;
    var upM=vyM*cP + vz*sP;
    var kkM=camD/(camD+depM);
    ptsM.push([cx+vx*scale*kkM, cy0-upM*scale*kkM, depM]);
  }""")

rep("""  function paintVis(alpha,mirror){
    g.globalAlpha=alpha;
    g.lineJoin='round';
    g.lineWidth=1;
    for(var fi=0;fi<vis.length;fi++){
      var fa=vis[fi], col=faceFill(fa), vv=fa.v, qi, pt;
      g.fillStyle=col; g.strokeStyle=col;
      g.beginPath();
      for(qi=0;qi<vv.length;qi++){
        pt=pts[vv[qi]];
        var yy=mirror?(cy0+(cy0-pt[1])):pt[1];
        if(qi===0) g.moveTo(pt[0],yy); else g.lineTo(pt[0],yy);
      }
      g.closePath(); g.fill(); g.stroke();
    }
    g.globalAlpha=1;
  }""",
"""  function paintVis(alpha,mirror){
    g.globalAlpha=alpha;
    g.lineJoin='round';
    g.lineWidth=1;
    var arr=mirror?ptsM:pts;
    for(var fi=0;fi<vis.length;fi++){
      var fa=vis[fi], col=faceFill(fa), vv=fa.v, qi, pt;
      g.fillStyle=col; g.strokeStyle=col;
      g.beginPath();
      for(qi=0;qi<vv.length;qi++){
        pt=arr[vv[qi]];
        if(qi===0) g.moveTo(pt[0],pt[1]); else g.lineTo(pt[0],pt[1]);
      }
      g.closePath(); g.fill(); g.stroke();
    }
    g.globalAlpha=1;
  }""")

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('reflection patched ok', len(s))
