# -*- coding: utf-8 -*-
"""tester.html 에서 앵커 겹침으로 건너뛴 5개 v46 블록을 같은 내용으로 보완."""
import io
HERE = '/workspace/work/happystudy/qa/math-v46-20261221/'
T = '/workspace/work/happystudy/math-racing/tester.html'
s = io.open(T, encoding='utf-8').read()

def rep(name, old, new, count=1):
    global s
    c = s.count(old)
    assert c == count, '%s count=%d' % (name, c)
    s = s.replace(old, new, count)
    print('  ✓', name)

# 1) 오개념 저격 PG 블록
mis_js = io.open(HERE + 'mis_v46.js', encoding='utf-8').read()
rep('tester-insert-mis', "  function make(kind,level){\n    if(level==='master') level='high';",
    mis_js + "\n  function make(kind,level){\n    if(level==='master') level='high';")

# 2) makeChoices prior
rep('tester-makeChoices-prior',
    "    for(i=pool.length-1;i>0;i--){ var j=ri(0,i); var t=pool[i]; pool[i]=pool[j]; pool[j]=t; }\n"
    "    for(var k=0;k<pool.length && out.length<3;k++){\n"
    "      var c=pool[k], dup=false;\n"
    "      for(var m=0;m<out.length;m++) if(eq(out[m],c)){ dup=true; break; }\n"
    "      if(!dup) out.push(c);\n"
    "    }\n"
    "    /* 예비: 그래도 3개가 안 되면 가까운 값으로 채운다 */\n",
    "    /* v46: 오개념 저격 보기 — 흔한 실수에서 나온 오답을 먼저 두 자리 채운다 */\n"
    "    if(prior){\n"
    "      for(i=0;i<prior.length && out.length<3;i++){\n"
    "        var pc=prior[i];\n"
    "        if(!pc || !(pc.d>0) || !isFinite(pc.n) || !isFinite(pc.d)) continue;\n"
    "        var pr=rat(pc.n,pc.d), Ap=ans.n/ans.d, vp=pr.n/pr.d;\n"
    "        if(eq(pr,ans)) continue;\n"
    "        if(ans.n>0 && pr.n<=0) continue;\n"
    "        if(Math.abs(vp) > Math.abs(Ap)*20+1000) continue;\n"
    "        if(isFrac && Math.abs(vp-Ap) > Math.max(2, Math.abs(Ap)*1.6)) continue;\n"
    "        if(pr.d>180) continue;\n"
    "        var dupP=false;\n"
    "        for(var m2=0;m2<out.length;m2++) if(eq(out[m2],pr)){ dupP=true; break; }\n"
    "        if(!dupP) out.push(pr);\n"
    "      }\n"
    "    }\n"
    "    for(i=pool.length-1;i>0;i--){ var j=ri(0,i); var t=pool[i]; pool[i]=pool[j]; pool[j]=t; }\n"
    "    for(var k=0;k<pool.length && out.length<3;k++){\n"
    "      var c=pool[k], dup=false;\n"
    "      for(var m=0;m<out.length;m++) if(eq(out[m],c)){ dup=true; break; }\n"
    "      if(!dup) out.push(c);\n"
    "    }\n"
    "    /* 예비: 그래도 3개가 안 되면 가까운 값으로 채운다 */\n")

# 3) reviewSheet PDF 바
rep('tester-review-pdf-html',
    '    <div class="shBody">\n'
    '      <div id="reviewHead"></div>\n'
    '      <div class="revList show" id="homeRevList"></div>\n'
    '    </div>\n',
    '    <div class="shBody">\n'
    '      <div class="revPdfBar">\n'
    '        <button type="button" class="pdfBtn" id="hPdfDrillBtn"><span class="ic" aria-hidden="true">🖨️</span><span id="hPdfDrillLbl">1장 드릴 PDF</span></button>\n'
    '        <button type="button" class="pdfBtn" id="hPdfWrongBtn"><span class="ic" aria-hidden="true">🖨️</span><span id="hPdfWrongLbl">오답 복습지 PDF</span></button>\n'
    '      </div>\n'
    '      <p class="revPdfNote" id="revPdfNote"></p>\n'
    '      <div id="reviewHead"></div>\n'
    '      <div class="revList show" id="homeRevList"></div>\n'
    '    </div>\n')

# 4) resetResultCard — tester 에서는 rStudy 줄이 없으므로 frb2 줄 뒤에 넣는다
rep('tester-resetResultCard-pdf',
    "  var frb2=$('#retryBtn'); if(frb2) frb2.textContent=T('play_again');\n}\n",
    "  var frb2=$('#retryBtn'); if(frb2) frb2.textContent=T('play_again');\n"
    "  var pdb=$('#pdfDrillBtn'), pwb=$('#pdfWrongBtn');\n"
    "  if(pdb) pdb.disabled=false;\n"
    "  if(pwb) pwb.disabled=false;\n"
    "}\n")

# 5) renderReview 끝 — pwb1 활성화
rep('tester-renderReview-pwb1',
    "  for(var i=0;i<log.length;i++) html+=rvRowHtml(log[i], i);\n  list.innerHTML=html;\n\n}\n",
    "  for(var i=0;i<log.length;i++) html+=rvRowHtml(log[i], i);\n  list.innerHTML=html;\n  var pwb1=$('#pdfWrongBtn'); if(pwb1) pwb1.disabled=false;\n}\n")

io.open(T, 'w', encoding='utf-8', newline='').write(s)
print('tester fixed bytes', len(s.encode('utf-8')))
