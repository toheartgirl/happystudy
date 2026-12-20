/* ================================================================
   v46 · 오프라인 A4 학습지 PDF (구몬식 1일 1장 드릴 · 오답 집중 복습지)
   · 외부 CDN·서버 전송 0 — 캔버스에 200dpi A4(1654×2339)를 그려
     JPEG(DCTDecode)로 심은 2장짜리 PDF를 순수 JS로 조립한다.
   · 한글·분수·세로셈·소수점이 모두 캔버스(로컬 Pretendard 폰트)로
     그려지므로 Android/PC 어떤 PDF 뷰어에서도 깨지지 않는다.
   ================================================================ */
var WSP=(function(){
  var PW=1654, PH=2339, PDF_W=595.28, PDF_H=841.89, N_PROB=20;
  var INK='#181830', INK2='#3f3e5c', MUTED='#7c7a98', ACCENT='#4f46e5', ACCENT_D='#3730a3',
      ACCENT_SOFT='#edefff', WARM='#b45309', WARM_D='#7a3b06', RED='#c81e1e', RED_SOFT='#fdecec',
      TEAL='#0f766e', LINE='#dcd9f0', CELL='#fbfaff', WHITE='#ffffff', UNDER='#c9c7e4';
  var F_BODY='"Pretendard","Malgun Gothic","Apple SD Gothic Neo",sans-serif';
  var F_TITLE='"Black Han Sans","Pretendard","Malgun Gothic",sans-serif';
  var last=null;

  /* ---------- 캔버스 도우미 ---------- */
  function newPage(){
    var cv=document.createElement('canvas'); cv.width=PW; cv.height=PH;
    var g=cv.getContext('2d');
    g.fillStyle=WHITE; g.fillRect(0,0,PW,PH);
    g.textBaseline='alphabetic'; g.textAlign='left';
    return { cv:cv, g:g };
  }
  function rr(g,x,y,w,h,r){
    r=Math.max(0,Math.min(r,w/2,h/2));
    g.beginPath();
    g.moveTo(x+r,y); g.arcTo(x+w,y,x+w,y+h,r); g.arcTo(x+w,y+h,x,y+h,r);
    g.arcTo(x,y+h,x,y,r); g.arcTo(x,y,x+w,y,r); g.closePath();
  }
  function fillRR(g,x,y,w,h,r,fill,stroke,lw){
    rr(g,x,y,w,h,r);
    if(fill){ g.fillStyle=fill; g.fill(); }
    if(stroke){ g.strokeStyle=stroke; g.lineWidth=lw||2; g.stroke(); }
  }
  function setFont(g,weight,px,fam){ g.font=weight+' '+px+'px '+(fam||F_BODY); }
  function wrapText(g,text,maxW){
    var lines=[], cur='';
    var raw=String(text).match(/[A-Za-z0-9.,%°²³+\-−×÷/=:()\[\]~]+|\s+|[\s\S]/g)||[];
    var units=[];
    for(var ri=0;ri<raw.length;ri++){
      var ru=raw[ri];
      if(/^[.,!?%)]+$/.test(ru) && units.length) units[units.length-1]+=ru;
      else units.push(ru);
    }
    for(var i=0;i<units.length;i++){
      var u=units[i], test=cur+u;
      if(g.measureText(test).width>maxW && cur.replace(/\s+$/,'')!==''){
        lines.push(cur.replace(/\s+$/,'')); cur=(u===' '?'':u);
      } else cur=test;
    }
    if(cur.replace(/\s+$/,'')!=='') lines.push(cur.replace(/\s+$/,''));
    return lines.length?lines:[''];
  }
  function htmlToTxt(h){
    if(!h) return '';
    var s=String(h);
    s=s.replace(/<span class="fr"><b>([^<]*)<\/b><i><\/i><b>([^<]*)<\/b><\/span>/g,'$1/$2');
    s=s.replace(/<[^>]+>/g,' ');
    s=s.replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>');
    return s.replace(/\s+/g,' ').trim();
  }
  function drawBadge(g,x,y,size,num,fill,color){
    fillRR(g,x,y,size,size,size*0.28,fill||ACCENT,null,0);
    g.fillStyle=color||'#ffffff';
    setFont(g,800,Math.round(size*0.52),F_BODY);
    g.textAlign='center'; g.textBaseline='middle';
    g.fillText(String(num), x+size/2, y+size/2+size*0.045);
    g.textAlign='left'; g.textBaseline='alphabetic';
  }
  function drawBlankBox(g,x,yMid,size){
    var s=size*0.86;
    fillRR(g, x+size*0.06, yMid-s*0.52, s, s, size*0.12, '#ffffff', ACCENT, Math.max(3,size*0.075));
    return s+size*0.24;
  }

  /* ---------- 식 토큰 그리기 (분수·빈칸·소수·기호) ---------- */
  function measureTok(g,t,size){
    if(t.k==='f'){
      setFont(g,700,Math.round(size*0.66),F_BODY);
      var wn=g.measureText(String(t.n)).width, wd=g.measureText(String(t.d)).width;
      return Math.max(wn,wd,size*0.92)+size*0.26;
    }
    if(t.k==='w'){
      setFont(g,600,Math.round(size*0.78),F_BODY);
      return g.measureText(isKR()?t.ko:t.en).width+size*0.02;
    }
    if(t.v==='□'||t.v==='?') return size*0.86+size*0.24;
    setFont(g,700,size,F_BODY);
    return g.measureText(String(t.v)).width+(t.k==='s'?size*0.32:size*0.12);
  }
  function measureAll(g,toks,size){
    var w=0,i; for(i=0;i<toks.length;i++) w+=measureTok(g,toks[i],size); return w;
  }
  function drawToks(g,toks,x,yMid,size,color){
    var cur=x,i,t;
    g.fillStyle=color||INK; g.textAlign='left'; g.textBaseline='middle';
    for(i=0;i<toks.length;i++){
      t=toks[i];
      if(t.k==='f'){
        var adv=measureTok(g,t,size), fw=adv-size*0.26, fcx=cur+size*0.13+fw/2;
        var fs=Math.round(size*0.66), lineY=yMid+size*0.05;
        setFont(g,700,fs,F_BODY); g.textAlign='center'; g.textBaseline='alphabetic';
        g.fillText(String(t.n), fcx, lineY-size*0.17);
        g.fillRect(fcx-fw/2, lineY-size*0.07, fw, Math.max(3,size*0.075));
        g.fillText(String(t.d), fcx, lineY+size*0.76);
        g.textAlign='left'; g.textBaseline='middle'; g.fillStyle=color||INK;
        cur+=adv;
      } else if(t.k==='w'){
        var wt=isKR()?t.ko:t.en;
        setFont(g,600,Math.round(size*0.78),F_BODY);
        g.fillText(wt, cur, yMid+size*0.02);
        cur+=g.measureText(wt).width+size*0.02;
      } else if(t.v==='□'||t.v==='?'){
        cur+=drawBlankBox(g,cur,yMid,size);
        g.fillStyle=color||INK;
      } else {
        var s=String(t.v);
        setFont(g,700,size,F_BODY);
        g.fillText(s, cur+(t.k==='s'?size*0.16:0), yMid+size*0.02);
        cur+=(t.k==='s'?size*0.32:size*0.12)+g.measureText(s).width;
      }
    }
    return cur;
  }

  /* ---------- 세로셈 ---------- */
  function canVertical(prob){
    var t=prob.raw;
    if(!t || t.length!==3) return false;
    if(t[0].k!=='n'||t[2].k!=='n'||t[1].k!=='s') return false;
    var op=t[1].v; if(op!=='-'&&op!=='−'&&op!=='+'&&op!=='×') return false;
    if(!/^\d+(\.\d+)?$/.test(String(t[0].v))||!/^\d+(\.\d+)?$/.test(String(t[2].v))) return false;
    return true;
  }
  function padDec(s,dp){
    var i=s.indexOf('.'), cur=(i<0)?0:(s.length-i-1);
    if(cur>=dp) return s;
    if(i<0) return s+(dp?'.'+'0'.repeat(dp):'');
    return s+'0'.repeat(dp-cur);
  }
  function drawVertical(g,prob,x0,y0,w,h){
    var t=prob.raw, s1=String(t[0].v), s2=String(t[2].v), op=(t[1].v==='-')?'−':t[1].v;
    var d1=s1.indexOf('.'), d2=s2.indexOf('.');
    var dec=(d1>=0||d2>=0);
    if(dec && op!=='×'){
      var p1=(d1<0)?0:(s1.length-d1-1), p2=(d2<0)?0:(s2.length-d2-1), dp=Math.max(p1,p2);
      s1=padDec(s1,dp); s2=padDec(s2,dp);
    }
    var cols=Math.max(s1.length,s2.length);
    var size=46, cellW=Math.round(size*0.62);
    while((cols+2)*cellW > w-6 && size>26){ size-=2; cellW=Math.round(size*0.62); }
    var rowGap=Math.round(size*1.24);
    var totalH=rowGap*2+Math.round(size*0.6);
    var top=y0+Math.max(4,(h-totalH)/2);
    var y1=top+rowGap*0.5, y2=y1+rowGap, lineY=y2+rowGap*0.5;
    var tableW=(cols+1.8)*cellW;
    var xR=x0+Math.max(8,Math.round((w-tableW)/2))+(cols+1.45)*cellW;
    setFont(g,700,size,F_BODY); g.fillStyle=INK; g.textAlign='center'; g.textBaseline='middle';
    function rowNum(s,y){
      for(var i=0;i<s.length;i++){
        var ch=s.charAt(i);
        g.fillText(ch==='-'?'−':ch, xR-(s.length-i-0.5)*cellW, y);
      }
    }
    rowNum(s1,y1); rowNum(s2,y2);
    g.fillText(op, xR-(cols+0.95)*cellW, y2);
    g.strokeStyle=INK; g.lineWidth=Math.max(4,Math.round(size*0.085)); g.lineCap='round';
    g.beginPath(); g.moveTo(xR-(cols+1.45)*cellW, lineY); g.lineTo(xR+cellW*0.35, lineY); g.stroke();
    g.textAlign='left'; g.textBaseline='alphabetic';
  }

  /* ---------- 문제 한 칸 ---------- */
  function renderProblem(g,prob,x,y,w,h,num){
    var ko=isKR(), i, t, toks=prob.raw;
    var hasWord=false;
    if(toks){ for(i=0;i<toks.length;i++) if(toks[i].k==='w') hasWord=true; }
    var bx=x+16, bs=46, cx=x+16+bs+28;
    /* 1) 문장제(또는 옛 오답 기록처럼 토큰이 없는 경우) */
    if(!toks || hasWord){
      drawBadge(g,bx,y+14,bs,num);
      var txt='';
      if(toks){ for(i=0;i<toks.length;i++) if(toks[i].k==='w') txt+=(ko?toks[i].ko:toks[i].en); }
      else txt=prob.plain||'';
      var cw=x+w-20-cx, fs=34;
      setFont(g,600,fs,F_BODY);
      var lines=wrapText(g,txt,cw-8);
      while(lines.length>3 && fs>23){ fs-=2; setFont(g,600,fs,F_BODY); lines=wrapText(g,txt,cw-8); }
      var lh=Math.round(fs*1.28), blockH=lines.length*lh+52;
      var ty=y+Math.max(16,(h-blockH)/2)+fs;
      g.fillStyle=INK; g.textAlign='left'; g.textBaseline='alphabetic';
      for(i=0;i<lines.length;i++) g.fillText(lines[i], cx, ty+i*lh);
      var ay=ty+(lines.length-1)*lh+46;
      var lab=ko?'답':'Answer';
      setFont(g,800,29,F_BODY); g.fillStyle=MUTED;
      g.fillText(lab, cx, ay);
      drawBlankBox(g, cx+g.measureText(lab).width+14, ay-10, 36);
      return;
    }
    /* 2) 세로셈 */
    if(canVertical(prob)){
      drawBadge(g,bx,y+Math.round((h-bs)/2),bs,num);
      drawVertical(g,prob,cx-6,y+2,x+w-16-(cx-6),h-4);
      return;
    }
    /* 3) 가로셈 */
    drawBadge(g,bx,y+Math.round((h-bs)/2),bs,num);
    var suffix=[];
    if(prob.kind==='pat' && !prob.noEq){ suffix.push({k:'s',v:'→'}); suffix.push({k:'s',v:'□'}); }
    else if(!prob.noEq && prob.kind!=='eq'){ suffix.push({k:'s',v:'='}); suffix.push({k:'s',v:'□'}); }
    var all=toks.concat(suffix);
    var cw2=x+w-18-cx, size=46, tw=measureAll(g,all,size);
    while(tw>cw2 && size>24){ size-=2; tw=measureAll(g,all,size); }
    g.fillStyle=INK;
    drawToks(g,all,cx+Math.max(0,Math.round((cw2-tw)*0.35)),y+Math.round(h/2)+2,size);
  }

  /* ---------- 머리말 · 꼬리말 ---------- */
  function drawKicker(g,ko){
    setFont(g,800,25,F_BODY); g.fillStyle=ACCENT; g.textAlign='left'; g.textBaseline='alphabetic';
    g.fillText(ko?'매쓰 드릴 레이싱 100 · 학습지':'MATH DRILL RACING 100 · WORKSHEET', 64, 90);
    g.textAlign='right'; g.fillStyle=MUTED; setFont(g,700,24,F_BODY);
    g.fillText('Math Drill Racing 100', PW-64, 90);
    g.textAlign='left';
  }
  function drawTitle(g,title,pill){
    setFont(g,400,76,F_TITLE); g.fillStyle=INK; g.textAlign='left'; g.textBaseline='alphabetic';
    g.fillText(title, 64, 184);
    if(pill){
      setFont(g,800,28,F_BODY);
      var pw2=g.measureText(pill).width+54;
      fillRR(g, PW-64-pw2, 134, pw2, 58, 29, ACCENT_SOFT, null, 0);
      g.fillStyle=ACCENT_D; g.textAlign='center'; g.textBaseline='middle';
      g.fillText(pill, PW-64-pw2/2, 164);
      g.textAlign='left'; g.textBaseline='alphabetic';
    }
  }
  function drawInfoRow(g,y,ko){
    var labs=ko?['이름','날짜','목표 시간','걸린 시간','점수']:['Name','Date','Goal time','Time taken','Score'];
    var M=64, gap=18, bw=((PW-2*M)-4*gap)/5, bh=78, i;
    for(i=0;i<5;i++){
      var bx=M+i*(bw+gap);
      fillRR(g,bx,y,bw,bh,16,CELL,LINE,2);
      setFont(g,800,22,F_BODY); g.fillStyle=MUTED; g.textAlign='left'; g.textBaseline='alphabetic';
      g.fillText(labs[i], bx+18, y+30);
      if(i===4){
        setFont(g,800,32,F_BODY); g.fillStyle=INK; g.textAlign='right';
        g.fillText('/ 20', bx+bw-18, y+64);
        g.strokeStyle=UNDER; g.lineWidth=2; g.beginPath(); g.moveTo(bx+18,y+66); g.lineTo(bx+bw-74,y+66); g.stroke();
        g.textAlign='left';
      } else if(i===1){
        setFont(g,700,22,F_BODY); g.fillStyle='#b3b1cf';
        g.fillText(ko?'월      일':'M      D', bx+18, y+64);
        g.strokeStyle=UNDER; g.lineWidth=2; g.beginPath(); g.moveTo(bx+18,y+69); g.lineTo(bx+bw-18,y+69); g.stroke();
      } else {
        var unit=(i===0)?'':(ko?'분':'min');
        var uw=0;
        if(unit){
          setFont(g,800,23,F_BODY); g.fillStyle=MUTED; g.textAlign='right';
          g.fillText(unit, bx+bw-16, y+64);
          uw=g.measureText(unit).width;
          g.textAlign='left';
        }
        g.strokeStyle=UNDER; g.lineWidth=2;
        g.beginPath(); g.moveTo(bx+18,y+66); g.lineTo(bx+bw-(unit?26+uw:18),y+66); g.stroke();
      }
    }
  }
  function drawFooter(g,page,npages,ko){
    setFont(g,600,22,F_BODY); g.fillStyle=MUTED; g.textAlign='left'; g.textBaseline='alphabetic';
    g.fillText(ko?'매쓰 드릴 레이싱 100 · 오프라인 학습지':'Math Drill Racing 100 · printable worksheet', 64, PH-42);
    g.textAlign='right';
    g.fillText(ko?((page)+' / '+npages+' 쪽'):('Page '+page+' / '+npages), PW-64, PH-42);
    g.textAlign='left';
  }

  /* ---------- 1쪽: 문제 ---------- */
  function drawProblemGrid(g,probs,ko){
    var M=64, gap=26, colW=(PW-2*M-gap)/2, y0=332, rowH=193;
    for(var i=0;i<N_PROB;i++){
      var col=i%2, row=Math.floor(i/2);
      var x=M+col*(colW+gap), y=y0+row*rowH;
      fillRR(g,x+4,y+4,colW-8,rowH-8,18,CELL,LINE,2);
      renderProblem(g,probs[i]||{},x+4,y+4,colW-8,rowH-8,i+1);
    }
  }

  /* ---------- 2쪽: 정답·해설 (1:1) ---------- */
  function drawLabeledBlock(g,x,yTop,maxW,yBottom,label,labelColor,textColor,text,baseSize,weight){
    text=String(text||'');
    var size=baseSize||25, availH=yBottom-yTop;
    function layout(){
      setFont(g,800,size,F_BODY);
      var lw=label?g.measureText(label+' ').width:0;
      setFont(g,weight||600,size,F_BODY);
      var lines=wrapText(g,text,maxW-lw);
      var lh=Math.round(size*1.26);
      var maxL=Math.max(1,Math.floor(availH/lh));
      return { lw:lw, lines:lines, lh:lh, maxL:maxL };
    }
    var L=layout();
    while(L.lines.length>L.maxL && size>17){ size-=1; L=layout(); }
    if(L.lines.length>L.maxL) L.lines=L.lines.slice(0,L.maxL);
    var cy=yTop+size;
    g.textAlign='left'; g.textBaseline='alphabetic';
    if(label){ setFont(g,800,size,F_BODY); g.fillStyle=labelColor; g.fillText(label, x, cy); }
    setFont(g,weight||600,size,F_BODY); g.fillStyle=textColor;
    g.fillText(L.lines[0]||'', x+L.lw, cy);
    for(var i=1;i<L.lines.length;i++){ cy+=L.lh; g.fillText(L.lines[i], x, cy); }
    return cy+L.lh;
  }
  function drawKeyCell(g,item,x,y,w,h,num,ko){
    var bs=44, bx=x+16, by=y+12;
    drawBadge(g,bx,by,bs,num,item.wrong?RED:ACCENT,'#ffffff');
    var tx=bx+bs+16, ty=by+33, maxW=x+w-18-tx;
    if(item.wrong) fillRR(g,x+3,y+3,w-6,h-6,16,'#fff8f6',null,0);
    setFont(g,800,23,F_BODY); g.fillStyle=MUTED; g.textAlign='left'; g.textBaseline='alphabetic';
    var lab=(ko?'정답':'Answer')+' ';
    g.fillText(lab, tx, ty);
    var lw=g.measureText(lab).width;
    setFont(g,800,38,F_BODY); g.fillStyle=item.wrong?INK:ACCENT_D;
    g.fillText(String(item.ansTxt), tx+lw, ty+3);
    if(item.wrong){
      var my=(ko?'내 답 ':'My answer ')+(item.pickText||'?');
      setFont(g,800,24,F_BODY); g.fillStyle=RED; g.textAlign='right';
      g.fillText(my, x+w-16, ty);
      g.textAlign='left';
    }
    var top=ty+18, bottom=y+h-10;
    if(item.wrong && item.misText){
      var blockH=bottom-top;
      var misH=Math.max(44,Math.min(100,Math.round(blockH*0.46)));
      var after=drawLabeledBlock(g,tx,top,maxW,bottom-misH-6,ko?'해설':'Tip',ACCENT,INK2,item.why||'',22,600);
      drawLabeledBlock(g,tx,Math.max(after+4,bottom-misH+2),maxW,bottom,ko?'오답 원인':'Why',WARM,WARM_D,item.misText,22,700);
    } else {
      drawLabeledBlock(g,tx,top,maxW,bottom,ko?'해설':'Tip',ACCENT,INK2,item.why||'',24,600);
    }
  }
  function drawKeyGrid(g,items,ko){
    var M=64, gap=26, colW=(PW-2*M-gap)/2, y0=214, rowH=204;
    for(var i=0;i<N_PROB;i++){
      var col=i%2, row=Math.floor(i/2);
      var x=M+col*(colW+gap), y=y0+row*rowH;
      fillRR(g,x+4,y+4,colW-8,rowH-8,16,CELL,LINE,2);
      drawKeyCell(g,items[i]||{},x+4,y+4,colW-8,rowH-8,i+1,ko);
    }
  }

  /* ---------- PDF 바이트 조립 (순수 JS · 외부 전송 0) ---------- */
  function dataUrlToBytes(dataUrl){
    var i=dataUrl.indexOf(',')+1, bin=atob(dataUrl.slice(i)), n=bin.length, u=new Uint8Array(n);
    for(var k=0;k<n;k++) u[k]=bin.charCodeAt(k);
    return u;
  }
  function pdfFromJpegs(jpegs){
    var n=jpegs.length, parts=[], offsets=[], len=0, i;
    function addStr(s){ var u=new Uint8Array(s.length); for(var j=0;j<s.length;j++) u[j]=s.charCodeAt(j)&255; parts.push(u); len+=u.length; }
    function addBytes(u){ parts.push(u); len+=u.length; }
    function objStr(id,body){ offsets[id]=len; addStr(id+' 0 obj\n'+body+'\nendobj\n'); }
    addStr('%PDF-1.4\n');
    objStr(1,'<< /Type /Catalog /Pages 2 0 R >>');
    var pageIds=[], imgIds=[], cntIds=[];
    for(i=0;i<n;i++){ pageIds.push(3+i); imgIds.push(3+n+i); cntIds.push(3+2*n+i); }
    objStr(2,'<< /Type /Pages /Kids ['+pageIds.map(function(id){ return id+' 0 R'; }).join(' ')+'] /Count '+n+' >>');
    for(i=0;i<n;i++){
      objStr(pageIds[i],'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+PDF_W+' '+PDF_H+'] /Resources << /XObject << /Im0 '+imgIds[i]+' 0 R >> >> /Contents '+cntIds[i]+' 0 R >>');
    }
    for(i=0;i<n;i++){
      var jp=jpegs[i];
      offsets[imgIds[i]]=len;
      addStr(imgIds[i]+' 0 obj\n<< /Type /XObject /Subtype /Image /Width '+PW+' /Height '+PH+' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+jp.length+' >>\nstream\n');
      addBytes(jp);
      addStr('\nendstream\nendobj\n');
    }
    for(i=0;i<n;i++){
      var cs='q '+PDF_W+' 0 0 '+PDF_H+' 0 0 cm /Im0 Do Q\n';
      objStr(cntIds[i],'<< /Length '+cs.length+' >>\nstream\n'+cs+'endstream');
    }
    var maxId=3+3*n-1, xref=len;
    addStr('xref\n0 '+(maxId+1)+'\n0000000000 65535 f \n');
    for(i=1;i<=maxId;i++) addStr(('0000000000'+offsets[i]).slice(-10)+' 00000 n \n');
    addStr('trailer\n<< /Size '+(maxId+1)+' /Root 1 0 R >>\nstartxref\n'+xref+'\n%%EOF\n');
    var out=new Uint8Array(len), p=0;
    for(i=0;i<parts.length;i++){ out.set(parts[i],p); p+=parts[i].length; }
    return out;
  }
  function canvasesToPdf(cvs){
    var jps=[], i;
    for(i=0;i<cvs.length;i++) jps.push(dataUrlToBytes(cvs[i].toDataURL('image/jpeg',0.92)));
    return pdfFromJpegs(jps);
  }
  function b64(bytes){
    var s='', CH=0x8000;
    for(var i=0;i<bytes.length;i+=CH) s+=String.fromCharCode.apply(null,bytes.subarray(i,i+CH));
    return btoa(s);
  }

  /* ---------- 데이터 구성 ---------- */
  function sanitizeKind(k){
    if(!k) return 'add';
    for(var i=0;i<PG.KINDS.length;i++) if(PG.KINDS[i].id===k) return k;
    return 'add';
  }
  function sanitizeLevel(l){
    if(!l||l==='master') return 'mid';
    for(var i=0;i<PG.LEVELS.length;i++) if(PG.LEVELS[i].id===l) return l;
    return 'mid';
  }
  function pillDrill(kind,level,ko){
    return PG.kindName(kind)+' · '+levelName(level)+' · '+N_PROB+(ko?'문제':' problems');
  }
  function stamp(){
    var d=new Date();
    function z(n){ return (n<10?'0':'')+n; }
    return ''+d.getFullYear()+z(d.getMonth()+1)+z(d.getDate());
  }
  function fileName(mode,kind,level){
    var st=stamp();
    if(isKR()){
      if(mode==='drill') return '매쓰드릴_1일1장_'+String(PG.kindName(kind)).replace(/[\\/:*?"<>|\s]/g,'')+'_'+String(levelName(level)).replace(/[\\/:*?"<>|\s]/g,'')+'_'+st+'.pdf';
      return '매쓰드릴_오답집중복습지_'+st+'.pdf';
    }
    if(mode==='drill') return 'math-drill_1day_'+kind+'_'+level+'_'+st+'.pdf';
    return 'math-drill_wrong-review_'+st+'.pdf';
  }
  function probRow(p){
    return { wrong:false, raw:p.raw||null, kind:p.kind, noEq:!!p.noEq,
             ansTxt:PG.ratText(p.ans), why:p.why||'', whyEn:p.whyEn||'' };
  }
  function buildDrill(kind,level){
    kind=sanitizeKind(kind); level=sanitizeLevel(level);
    var ko=isKR(), probs=[], seen={}, guard=0, p, i, key;
    while(probs.length<N_PROB && guard<N_PROB*10){
      guard++; p=PG.make(kind,level);
      key=PG.toHTML(p.tokens)+'|'+PG.ratText(p.ans);
      if(seen[key] && guard<N_PROB*4) continue;
      seen[key]=1; probs.push(p);
    }
    var items=[]; for(i=0;i<probs.length;i++) items.push(probRow(probs[i]));
    var pill=pillDrill(kind,level,ko);
    var p1=newPage();
    drawKicker(p1.g,ko);
    drawTitle(p1.g, ko?'1일 1장 수학 드릴':'Daily Math Drill', pill);
    drawInfoRow(p1.g,222,ko);
    drawProblemGrid(p1.g,items,ko);
    drawFooter(p1.g,1,2,ko);
    var p2=newPage();
    drawKicker(p2.g,ko);
    drawTitle(p2.g, ko?'정답 및 해설':'Answer Key', pill);
    var kitems=[];
    for(i=0;i<items.length;i++){
      kitems.push({ wrong:false, ansTxt:items[i].ansTxt, why:ko?items[i].why:items[i].whyEn, misText:null });
    }
    drawKeyGrid(p2.g,kitems,ko);
    drawFooter(p2.g,2,2,ko);
    var cvs=[p1.cv,p2.cv], bytes=canvasesToPdf(cvs);
    last={ bytes:bytes, canvases:cvs, filename:fileName('drill',kind,level), pages:2,
           meta:{ mode:'drill', kind:kind, level:level, count:N_PROB } };
    return last;
  }
  function buildWrong(items,kind,level){
    kind=sanitizeKind(kind); level=sanitizeLevel(level);
    var ko=isKR(), rows=[], i, src=items||[];
    for(i=0;i<src.length && rows.length<N_PROB;i++){
      var it=src[i];
      rows.push({ wrong:true, raw:it.raw||null, plain:it.raw?null:htmlToTxt(it.expr||''), kind:it.kind||kind,
                  noEq:!!it.noEq, ansTxt:it.ansText||htmlToTxt(it.ans||''), pickText:it.pickText||htmlToTxt(it.pick||''),
                  why:it.why||it.whyEn||'', whyEn:it.whyEn||it.why||'',
                  mis:it.mis||null,
                  misText:it.mis?(ko?(it.mis.ko||it.mis.en||''):(it.mis.en||it.mis.ko||'')):'' });
    }
    var wN=rows.length, guard=0, seen={}, p, key;
    while(rows.length<N_PROB && guard<200){
      guard++; p=PG.make(kind,level);
      key=PG.toHTML(p.tokens)+'|'+PG.ratText(p.ans);
      if(seen[key] && guard<120) continue;
      seen[key]=1;
      var r=probRow(p); r.wrong=false; r.misText=''; rows.push(r);
    }
    var likeN=rows.length-wN;
    var pill=ko?('오답 '+wN+'개 + 닮은 문제 '+likeN+'개'):('Wrong '+wN+' + Similar '+likeN);
    var p1=newPage();
    drawKicker(p1.g,ko);
    drawTitle(p1.g, ko?'오답 집중 복습지':'Wrong-Answer Review', pill);
    drawInfoRow(p1.g,222,ko);
    drawProblemGrid(p1.g,rows,ko);
    drawFooter(p1.g,1,2,ko);
    var p2=newPage();
    drawKicker(p2.g,ko);
    drawTitle(p2.g, ko?'정답 및 해설':'Answer Key', pill);
    var kitems=[];
    for(i=0;i<rows.length;i++){
      var rmis='';
      if(rows[i].mis) rmis=ko?(rows[i].mis.ko||rows[i].mis.en||''):(rows[i].mis.en||rows[i].mis.ko||'');
      kitems.push({ wrong:!!rows[i].wrong, ansTxt:rows[i].ansTxt,
                    pickText:rows[i].pickText||'', why:ko?(rows[i].why||rows[i].whyEn||''):(rows[i].whyEn||rows[i].why||''),
                    misText:rmis });
    }
    drawKeyGrid(p2.g,kitems,ko);
    drawFooter(p2.g,2,2,ko);
    var cvs=[p1.cv,p2.cv], bytes=canvasesToPdf(cvs);
    last={ bytes:bytes, canvases:cvs, filename:fileName('wrong',kind,level), pages:2,
           meta:{ mode:'wrong', kind:kind, level:level, wrong:wN, similar:likeN } };
    return last;
  }

  /* ---------- 저장/공유 ---------- */
  function deliver(bytes,filename){
    var blob=new Blob([bytes],{type:'application/pdf'});
    try{
      var url=URL.createObjectURL(blob);
      var a=document.createElement('a');
      if('download' in a){
        a.href=url; a.download=filename; a.rel='noopener'; a.style.display='none';
        document.body.appendChild(a); a.click();
        setTimeout(function(){ try{ document.body.removeChild(a); }catch(e){} try{ URL.revokeObjectURL(url); }catch(e){} },15000);
        return { ok:true, mode:'download' };
      }
      URL.revokeObjectURL(url);
    }catch(e){}
    try{
      if(navigator.share){
        var file=null;
        try{ file=new File([blob],filename,{type:'application/pdf'}); }catch(e2){ file=null; }
        if(file && navigator.canShare && navigator.canShare({files:[file]})){
          navigator.share({files:[file], title:filename}).catch(function(){});
          return { ok:true, mode:'share' };
        }
        navigator.share({title:filename, text:filename}).catch(function(){});
        return { ok:true, mode:'share-text' };
      }
    }catch(e){}
    return { ok:false, mode:'none' };
  }
  function action(mode,opts){
    opts=opts||{};
    try{
      var r;
      if(mode==='drill'){
        r=buildDrill(opts.kind||CFG.kind, opts.level||CFG.level);
      } else {
        var v=loadLastReview(), items, k, lv;
        if(mode==='wrongLog'){ items=(S.wrongLog||[]).slice(); k=opts.kind||CFG.kind; lv=opts.level||CFG.level; }
        else { items=(v&&v.items)||[]; k=opts.kind||(v&&v.kind)||CFG.kind; lv=opts.level||(v&&v.level)||CFG.level; }
        if(!items.length){ try{ flt(T('pdf_none_wrong'),'small',0); }catch(e){} return { ok:false, reason:'empty' }; }
        r=buildWrong(items,k,lv);
      }
      var dv=deliver(r.bytes,r.filename);
      try{ flt(T('pdf_done'),'mint',0); }catch(e){}
      return { ok:true, len:r.bytes.length, pages:r.pages, filename:r.filename, deliver:dv };
    }catch(e){
      try{ flt(T('pdf_err'),'red',0); }catch(e2){}
      return { ok:false, reason:String((e&&e.message)||e) };
    }
  }
  function warm(){
    if(document.fonts && document.fonts.load){
      try{
        document.fonts.load('700 44px Pretendard','가나다 0123456789');
        document.fonts.load('900 44px Pretendard','가나다');
        document.fonts.load('400 40px "Black Han Sans"','가나다');
      }catch(e){}
    }
  }
  return {
    buildDrill:buildDrill, buildWrong:buildWrong, action:action, deliver:deliver, warm:warm,
    lastB64:function(){ return last?b64(last.bytes):''; },
    lastPage:function(i){ return (last&&last.canvases&&last.canvases[i])?last.canvases[i].toDataURL('image/jpeg',0.86):''; },
    deliverLast:function(){ return last?deliver(last.bytes,last.filename):{ok:false}; },
    meta:function(){ return last?{ len:last.bytes.length, pages:last.pages, filename:last.filename, meta:last.meta }:null; },
    PW:PW, PH:PH, N_PROB:N_PROB
  };
})();
