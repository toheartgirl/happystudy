# -*- coding: utf-8 -*-
"""매쓰 레이싱 v45 → v46 패치: 오개념 저격(1:1 오답 원인 진단) + 구몬식 A4 PDF 학습지.
   · PG(문제 생성기)에 오개념 보기·진단 추가
   · 결과/홈 오답 복습에 🖨️ PDF 버튼 · WSP(순수 JS A4 PDF) 모듈 삽입
   · 기존 v45 기능·문구·DOM 구조는 그대로 보존 (v45 verify 스크립트 52/52 호환)
"""
import io, sys

P = '/workspace/work/happystudy/math-racing/index.html'
SW = '/workspace/work/happystudy/math-racing/sw.js'
HERE = '/workspace/work/happystudy/qa/math-v46-20261221/'

s = io.open(P, encoding='utf-8').read()
orig_len = len(s)
steps = []

def rep(name, old, new, count=1):
    global s
    c = s.count(old)
    assert c == count, 'ANCHOR %s count=%d (expected %d) :: %r' % (name, c, count, old[:90])
    s = s.replace(old, new, count)
    steps.append(name)

# =====================================================================
# 1. CSS
# =====================================================================
rep('css-gtmis',
    "#gateTip.why .gtTxt b{color:#8dffd0}\n",
    "#gateTip.why .gtTxt b{color:#8dffd0}\n"
    "/* v46: 오개념 저격 1:1 진단 줄 — 해설(.gtTxt)과 분리해 v45 텍스트 계약을 유지한다 */\n"
    "#gateTip .gtMis{display:none;margin-top:3px;font-size:11.5px;font-weight:800;line-height:1.42;letter-spacing:-.2px;color:#ffd166;text-shadow:0 1px 6px rgba(0,0,0,.7)}\n")

rep('css-review-pdf',
    ".rvi .rvwhy{grid-column:2 / 4;font-size:10.5px;font-weight:700;line-height:1.42;color:#bfe9ff;white-space:normal;letter-spacing:-.1px;margin-top:1px;text-align:left}\n",
    ".rvi .rvwhy{grid-column:2 / 4;font-size:10.5px;font-weight:700;line-height:1.42;color:#bfe9ff;white-space:normal;letter-spacing:-.1px;margin-top:1px;text-align:left}\n"
    "/* v46: 오개념 저격 1:1 진단 줄 · 구몬식 A4 학습지 PDF 버튼 */\n"
    ".rvi .rvmis{grid-column:2 / 4;font-size:10.5px;font-weight:800;line-height:1.42;color:#ffd166;white-space:normal;letter-spacing:-.1px;margin-top:1px;text-align:left}\n"
    ".rPdfRow{display:flex;gap:8px;margin-top:8px}\n"
    ".revPdfBar{display:flex;gap:8px;margin:0 0 7px}\n"
    ".revPdfNote{margin:0 0 8px;font-size:10.5px;font-weight:700;line-height:1.45;color:#9a92b8;text-align:left}\n"
    ".pdfBtn{flex:1 1 0;min-width:0;display:flex;align-items:center;justify-content:center;gap:5px;padding:9px 6px;border-radius:11px;\n"
    "  font-family:'Pretendard',sans-serif;font-size:12px;font-weight:800;letter-spacing:-.2px;color:#eaf7ff;white-space:nowrap;\n"
    "  background:linear-gradient(180deg,rgba(56,189,248,.22),rgba(14,116,144,.30));border:1px solid rgba(125,211,252,.52);\n"
    "  box-shadow:0 4px 12px -8px rgba(0,0,0,.6),inset 0 1px 0 rgba(255,255,255,.14)}\n"
    ".pdfBtn .ic{font-size:13px;line-height:1}\n"
    ".pdfBtn:active{transform:scale(.98)}\n"
    ".pdfBtn:disabled{opacity:.42;filter:grayscale(.45)}\n")

# =====================================================================
# 2. HTML
# =====================================================================
rep('html-gtmis',
    '  <div id="gateTip" aria-hidden="true">\n'
    '    <div class="gtTxt">🏁 Finish faster! <b>Tap the answer</b> before the gate (wrong = <b>+1s</b>)</div>\n'
    '    <div class="gtArrow" aria-hidden="true">👇</div>\n'
    '  </div>\n',
    '  <div id="gateTip" aria-hidden="true">\n'
    '    <div class="gtTxt">🏁 Finish faster! <b>Tap the answer</b> before the gate (wrong = <b>+1s</b>)</div>\n'
    '    <div class="gtMis" id="gtMis"></div>\n'
    '    <div class="gtArrow" aria-hidden="true">👇</div>\n'
    '  </div>\n')

rep('html-review-pdf',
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

rep('html-result-pdf',
    '    </div>\n    <a class="rStudy" id="rStudy" href="#" hidden>📚 부족한 단원 개념 보러 가기</a>\n',
    '    </div>\n'
    '    <div class="rPdfRow" id="rPdfRow">\n'
    '      <button type="button" class="pdfBtn" id="pdfDrillBtn"><span class="ic" aria-hidden="true">🖨️</span><span id="pdfDrillLbl">1장 드릴 PDF</span></button>\n'
    '      <button type="button" class="pdfBtn" id="pdfWrongBtn"><span class="ic" aria-hidden="true">🖨️</span><span id="pdfWrongLbl">오답 복습지 PDF</span></button>\n'
    '    </div>\n'
    '    <a class="rStudy" id="rStudy" href="#" hidden>📚 부족한 단원 개념 보러 가기</a>\n')

# =====================================================================
# 3. DICT · STATIC_TXT · STATIC_ARIA
# =====================================================================
rep('dict-pdf',
    "  fr_stale:['Your friend may have lost the connection…','친구와의 연결이 약한 것 같아요…']\n};",
    "  fr_stale:['Your friend may have lost the connection…','친구와의 연결이 약한 것 같아요…'],\n"
    "  /* ---------- v46: 오개념 저격 · 구몬식 A4 학습지 PDF ---------- */\n"
    "  pdf_drill:['1-Sheet Drill PDF','1장 드릴 PDF'],\n"
    "  pdf_wrong:['Wrong-Answer Sheet PDF','오답 복습지 PDF'],\n"
    "  pdf_drill_aria:['Save today\\'s daily math drill worksheet as an A4 PDF','오늘의 1일 1장 수학 드릴 학습지를 A4 PDF로 저장'],\n"
    "  pdf_wrong_aria:['Save a wrong-answer review worksheet as an A4 PDF','오답 집중 복습지 학습지를 A4 PDF로 저장'],\n"
    "  pdf_done:['PDF ready — open it from Downloads or the share sheet','PDF를 만들었어요 — 다운로드함이나 공유 시트에서 열어 보세요'],\n"
    "  pdf_none_wrong:['No wrong answers to review yet','복습할 오답이 아직 없어요'],\n"
    "  pdf_err:['Could not make the PDF. Try again.','PDF를 만들지 못했어요. 다시 시도해 주세요'],\n"
    "  rev_pdf_note:['Drill: {1} · 20 problems  |  Wrong sheet: {2} wrong + similar practice','1장 드릴: {1} · 20문제  |  오답 복습지: 지난 오답 {2}개 + 닮은 문제']\n};")

rep('static-txt-pdf',
    "  ['#rHomeBtn','home'],\n",
    "  ['#rHomeBtn','home'],\n"
    "  ['#pdfDrillLbl','pdf_drill'],\n"
    "  ['#pdfWrongLbl','pdf_wrong'],\n"
    "  ['#hPdfDrillLbl','pdf_drill'],\n"
    "  ['#hPdfWrongLbl','pdf_wrong'],\n")

rep('static-aria-pdf',
    "  ['#friendClose','close'],\n  ['#frCodeIn','fr_code_aria']\n];",
    "  ['#friendClose','close'],\n"
    "  ['#frCodeIn','fr_code_aria'],\n"
    "  ['#pdfDrillBtn','pdf_drill_aria'],\n"
    "  ['#pdfWrongBtn','pdf_wrong_aria'],\n"
    "  ['#hPdfDrillBtn','pdf_drill_aria'],\n"
    "  ['#hPdfWrongBtn','pdf_wrong_aria']\n];")

# =====================================================================
# 4. PG — 오개념 저격
# =====================================================================
mis_js = io.open(HERE + 'mis_v46.js', encoding='utf-8').read()
rep('pg-insert-mis',
    "  function make(kind,level){\n    if(level==='master') level='high';",
    mis_js + "\n  function make(kind,level){\n    if(level==='master') level='high';")

rep('pg-makeChoices-sig',
    "  function makeChoices(ans,isFrac,nums,kind,wrongs){",
    "  function makeChoices(ans,isFrac,nums,kind,wrongs,prior){" )

rep('pg-makeChoices-prior',
    "    for(i=pool.length-1;i>0;i--){ var j=ri(0,i); var t=pool[i]; pool[i]=pool[j]; pool[j]=t; }\n"
    "    for(var k=0;k<pool.length && out.length<3;k++){\n"
    "      var c=pool[k], dup=false;\n"
    "      for(var m=0;m<out.length;m++) if(eq(out[m],c)){ dup=true; break; }\n"
    "      if(!dup) out.push(c);\n"
    "    }\n",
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
    "    }\n")

rep('pg-makeDecChoices-sig',
    "  function makeDecChoices(ans, wrongs){",
    "  function makeDecChoices(ans, wrongs, prior){")

rep('pg-makeDecChoices-prior',
    "    for(i=pool.length-1;i>0;i--){ var j=ri(0,i); var t=pool[i]; pool[i]=pool[j]; pool[j]=t; }\n"
    "    for(var k=0;k<pool.length && out.length<3;k++){\n"
    "      var c=pool[k], dup=false;\n"
    "      for(var m=0;m<out.length;m++) if(same(c.n/c.d,out[m])){ dup=true; break; }\n"
    "      if(!dup) out.push(c);\n"
    "    }\n",
    "    /* v46: 오개념 저격 소수 보기(×10·÷10·±0.1 …)를 먼저 자리 잡게 */\n"
    "    if(prior){\n"
    "      for(i=0;i<prior.length && out.length<3;i++){\n"
    "        var pc=prior[i]; if(!pc) continue;\n"
    "        var pv=(pc.v!==undefined)?pc.v:(pc.n/pc.d);\n"
    "        if(!isFinite(pv) || !okV(pv)) continue;\n"
    "        var pn=Math.round(pv*D);\n"
    "        if(A>0 && pn<=0) continue;\n"
    "        if(Math.abs(pn/D - A)<1e-9) continue;\n"
    "        var dupP=false;\n"
    "        for(var m2=0;m2<out.length;m2++) if(same(pn/D, out[m2])){ dupP=true; break; }\n"
    "        if(!dupP) out.push({n:pn, d:D, dec:true});\n"
    "      }\n"
    "    }\n"
    "    for(i=pool.length-1;i>0;i--){ var j=ri(0,i); var t=pool[i]; pool[i]=pool[j]; pool[j]=t; }\n"
    "    for(var k=0;k<pool.length && out.length<3;k++){\n"
    "      var c=pool[k], dup=false;\n"
    "      for(var m=0;m<out.length;m++) if(same(c.n/c.d,out[m])){ dup=true; break; }\n"
    "      if(!dup) out.push(c);\n"
    "    }\n")

rep('pg-make',
    "    var choices = p.ans.dec ? makeDecChoices(p.ans, p.wrongs) : makeChoices(p.ans, !!p.frac, p.nums, k, p.wrongs);\n"
    "    var why=p.why||{ ko:'', en:'' };\n"
    "    return { kind:k, level:level, levelNo:lv, tokens:tokens, ans:p.ans, choices:choices,\n"
    "             frac:!!p.frac, dec:!!(p.ans&&p.ans.dec), nums:(p.nums||[]).slice(),\n"
    "             parens:(p.tokens.length && p.tokens[0].k==='s' && p.tokens[0].v==='('),\n"
    "             why:why.ko||'', whyEn:why.en||'', noEq:!!p.noEq };\n",
    "    /* v46: 오개념 저격 — 흔한 실수 보기를 먼저 만들고, 고른 오답마다 원인 문구를 1:1로 붙인다 */\n"
    "    var cands = misCands(k, p);\n"
    "    var choices = p.ans.dec ? makeDecChoices(p.ans, p.wrongs, cands) : makeChoices(p.ans, !!p.frac, p.nums, k, p.wrongs, cands);\n"
    "    var why=p.why||{ ko:'', en:'' };\n"
    "    var mic=[], ci;\n"
    "    for(ci=0;ci<choices.length;ci++) mic.push(eq(choices[ci], p.ans) ? null : diagnosePick(k, p, choices[ci], cands));\n"
    "    return { kind:k, level:level, levelNo:lv, tokens:tokens, raw:p.tokens.slice(), ans:p.ans, choices:choices,\n"
    "             frac:!!p.frac, dec:!!(p.ans&&p.ans.dec), nums:(p.nums||[]).slice(),\n"
    "             parens:(p.tokens.length && p.tokens[0].k==='s' && p.tokens[0].v==='('),\n"
    "             why:why.ko||'', whyEn:why.en||'', noEq:!!p.noEq, mis:mic };\n")

rep('pg-return',
    "  return { make:make, toHTML:toHTML, ratHTML:ratHTML, kindLabel:kindLabel, kindName:kindName, levelLabel:levelLabel,\n"
    "           hasWord:hasWord, decText:fmtDec,\n",
    "  function ratText(r){\n"
    "    if(!r) return '';\n"
    "    if(r.dec) return fmtDec(r.n,r.d);\n"
    "    return r.d===1 ? String(r.n) : (r.n+'/'+r.d);\n"
    "  }\n"
    "  return { make:make, toHTML:toHTML, ratHTML:ratHTML, ratText:ratText, kindLabel:kindLabel, kindName:kindName, levelLabel:levelLabel,\n"
    "           hasWord:hasWord, decText:fmtDec,\n")

# =====================================================================
# 5. selfTest — 오개념 진단 완전성
# =====================================================================
rep('selftest-vars',
    "  var fails=[], total=0, whyMissing=0, decCount=0, wordCount=0;",
    "  var fails=[], total=0, whyMissing=0, decCount=0, wordCount=0;\n  var misCount=0, misSamples=[];")

rep('selftest-mis',
    "        if(err) fails.push({ kind:kinds[a], level:lv, err:err, expr:html });\n",
    "        /* v46: 오개념 저격 — 정답을 제외한 모든 보기에 한/영 진단이 있어야 한다 */\n"
    "        if(!err && (!p.mis || p.mis.length!==p.choices.length)) err='mis-len';\n"
    "        if(!err){\n"
    "          for(i=0;i<p.choices.length;i++){\n"
    "            if(PG.eq(p.choices[i],p.ans)){ if(p.mis[i]!==null) err='mis-on-answer'; }\n"
    "            else {\n"
    "              var mm=p.mis[i];\n"
    "              if(!mm || !mm.ko || !mm.en){ err='mis-missing'; break; }\n"
    "              if(!/[가-힣]/.test(mm.ko)){ err='mis-ko-no-hangul'; break; }\n"
    "              if(/[가-힣]/.test(mm.en)){ err='mis-en-has-ko'; break; }\n"
    "              misCount++;\n"
    "              if(misSamples.length<5) misSamples.push(kinds[a]+'/'+lv+': '+PG.ratText(p.choices[i])+' → '+mm.ko);\n"
    "            }\n"
    "          }\n"
    "        }\n"
    "        if(err) fails.push({ kind:kinds[a], level:lv, err:err, expr:html });\n")

rep('selftest-return',
    "  return { total:total, fails:fails.length, sample:fails.slice(0,12), whys:whyMissing, decs:decCount, words:wordCount };",
    "  return { total:total, fails:fails.length, sample:fails.slice(0,12), whys:whyMissing, decs:decCount, words:wordCount, mis:misCount, misSamples:misSamples };")

# =====================================================================
# 6. whyTip · 오답 처리 · wrongLog
# =====================================================================
rep('whyTip-fns',
    "function whyOf(p){ if(!p) return ''; return isKR() ? (p.why||p.whyEn||'') : (p.whyEn||p.why||''); }\n"
    "function showWhyTip(txt){\n"
    "  var el=$('#gateTip'); if(!el) return;\n"
    "  if(!txt) return;\n"
    "  var gt=el.querySelector('.gtTxt');\n"
    "  if(gt) gt.innerHTML='💡 '+esc(txt);\n"
    "  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }\n"
    "  el.classList.remove('out'); el.classList.add('why','on');\n"
    "  el.setAttribute('aria-hidden','false');\n"
    "  S.whyOn=true;\n"
    "}\n"
    "function clearWhyTip(){\n"
    "  var el=$('#gateTip'); if(!el) return;\n"
    "  S.whyOn=false;\n"
    "  if(!el.classList.contains('why')) return;\n"
    "  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }\n"
    "  el.classList.remove('why','on','out');\n"
    "  var gt=el.querySelector('.gtTxt');\n"
    "  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n"
    "}\n",
    "function whyOf(p){ if(!p) return ''; return isKR() ? (p.why||p.whyEn||'') : (p.whyEn||p.why||''); }\n"
    "/* v46: 고른 오답에 1:1로 붙는 오개념 진단 한 줄 */\n"
    "function koJosaEul(txt){\n"
    "  var s=String(txt||'').trim(), ch=s.charAt(s.length-1);\n"
    "  if(ch>='0'&&ch<='9') return ('013678'.indexOf(ch)>=0)?'을':'를';\n"
    "  return '을';\n"
    "}\n"
    "function misLineOf(m, pickTxt){\n"
    "  if(!m) return '';\n"
    "  var pt=String(pickTxt||'');\n"
    "  if(isKR()) return pt+koJosaEul(pt)+' 고른 이유: '+(m.ko||m.en||'');\n"
    "  return 'You picked '+pt+' — '+(m.en||m.ko||'');\n"
    "}\n"
    "function setGtMis(html){\n"
    "  var gm=$('#gtMis'); if(!gm) return;\n"
    "  if(html){ gm.innerHTML=html; gm.style.display='block'; }\n"
    "  else { gm.innerHTML=''; gm.style.display='none'; }\n"
    "}\n"
    "function showWhyTip(txt, misObj, pickTxt){\n"
    "  var el=$('#gateTip'); if(!el) return;\n"
    "  if(!txt) return;\n"
    "  var gt=el.querySelector('.gtTxt');\n"
    "  if(gt) gt.innerHTML='💡 '+esc(txt);\n"
    "  setGtMis(misObj ? ('🎯 '+esc(misLineOf(misObj, pickTxt))) : '');\n"
    "  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }\n"
    "  el.classList.remove('out'); el.classList.add('why','on');\n"
    "  el.setAttribute('aria-hidden','false');\n"
    "  S.whyOn=true;\n"
    "}\n"
    "function clearWhyTip(){\n"
    "  var el=$('#gateTip'); if(!el) return;\n"
    "  S.whyOn=false;\n"
    "  if(!el.classList.contains('why')) return;\n"
    "  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }\n"
    "  el.classList.remove('why','on','out');\n"
    "  setGtMis('');\n"
    "  var gt=el.querySelector('.gtTxt');\n"
    "  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n"
    "}\n")

rep('answerTap-whytip',
    "    wordMiss();\n    showWhyTip(whyOf(g.problem));\n    setState(T('qstate_wrong'));\n",
    "    wordMiss();\n    showWhyTip(whyOf(g.problem), (g.problem.mis&&g.problem.mis[idx])||null, PG.ratText(ch));\n    setState(T('qstate_wrong'));\n")

rep('onGateStop-whytip',
    "  setState(T('qstate_stop'));\n  showWhyTip(whyOf(g.problem));\n  Snd.wrong();\n",
    "  setState(T('qstate_stop'));\n"
    "  var mpStop=(g.lastPick!=null&&g.problem.mis)?g.problem.mis[g.lastPick]:null;\n"
    "  var mpTxt=(g.lastPick!=null)?PG.ratText(g.problem.choices[g.lastPick]):'';\n"
    "  showWhyTip(whyOf(g.problem), mpStop, mpTxt);\n"
    "  Snd.wrong();\n")

rep('logWrong',
    "function logWrong(g,idx){\n"
    "  var picked=g.problem.choices[idx], i;\n"
    "  for(i=0;i<S.wrongLog.length;i++){\n"
    "    if(S.wrongLog[i].g===g.g){ S.wrongLog[i].tries++; S.wrongLog[i].last=PG.ratHTML(picked); return; }\n"
    "  }\n"
    "  S.wrongLog.push({ g:g.g, expr:PG.toHTML(g.problem.tokens), pick:PG.ratHTML(picked),\n"
    "                    ans:PG.ratHTML(g.problem.ans), tries:1, kind:g.problem.kind,\n"
    "                    why:g.problem.why||'', whyEn:g.problem.whyEn||'', dec:!!g.problem.dec });\n"
    "}\n",
    "function logWrong(g,idx){\n"
    "  var picked=g.problem.choices[idx], i;\n"
    "  var mm=(g.problem.mis&&g.problem.mis[idx])||null;\n"
    "  for(i=0;i<S.wrongLog.length;i++){\n"
    "    if(S.wrongLog[i].g===g.g){\n"
    "      S.wrongLog[i].tries++; S.wrongLog[i].last=PG.ratHTML(picked);\n"
    "      S.wrongLog[i].pickText=PG.ratText(picked);\n"
    "      S.wrongLog[i].mis=mm?{ko:mm.ko,en:mm.en}:null;\n"
    "      return;\n"
    "    }\n"
    "  }\n"
    "  S.wrongLog.push({ g:g.g, expr:PG.toHTML(g.problem.tokens), pick:PG.ratHTML(picked), pickText:PG.ratText(picked),\n"
    "                    ans:PG.ratHTML(g.problem.ans), ansText:PG.ratText(g.problem.ans), tries:1, kind:g.problem.kind,\n"
    "                    why:g.problem.why||'', whyEn:g.problem.whyEn||'', dec:!!g.problem.dec,\n"
    "                    raw:g.problem.raw||null, noEq:!!g.problem.noEq, frac:!!g.problem.frac,\n"
    "                    mis:mm?{ko:mm.ko,en:mm.en}:null });\n"
    "}\n")

# gateTip reset sites
rep('setLang-gtmis',
    "  var gt=$('#gateTip .gtTxt');\n  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n  if(document.body.getAttribute('data-screen')==='race'){ showProblem(); updateHud(true); }\n",
    "  var gt=$('#gateTip .gtTxt');\n  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n  setGtMis('');\n  if(document.body.getAttribute('data-screen')==='race'){ showProblem(); updateHud(true); }\n")

rep('startRace-gtmis',
    "  var gtt=$('#gateTip .gtTxt');\n  if(gtt) gtt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n",
    "  var gtt=$('#gateTip .gtTxt');\n  if(gtt) gtt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n  setGtMis('');\n")

rep('showGateTip-gtmis',
    "  el.classList.remove('out','why');\n"
    "  var gt=el.querySelector('.gtTxt');\n"
    "  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n"
    "  el.classList.add('on');\n",
    "  el.classList.remove('out','why');\n"
    "  setGtMis('');\n"
    "  var gt=el.querySelector('.gtTxt');\n"
    "  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');\n"
    "  el.classList.add('on');\n")

# =====================================================================
# 7. 복습 목록 · 결과 카드 · 홈 오답 복습
# =====================================================================
rep('whyRow',
    "function whyRow(r){\n"
    "  var w = r ? (isKR() ? (r.why||r.whyEn||'') : (r.whyEn||r.why||'')) : '';\n"
    "  return w ? ('<span class=\"rvwhy\">💡 '+esc(w)+'</span>') : '';\n"
    "}\n",
    "function whyRow(r){\n"
    "  var w = r ? (isKR() ? (r.why||r.whyEn||'') : (r.whyEn||r.why||'')) : '';\n"
    "  return w ? ('<span class=\"rvwhy\">💡 '+esc(w)+'</span>') : '';\n"
    "}\n"
    "function htmlPickText(h){\n"
    "  if(!h) return '';\n"
    "  var s=String(h);\n"
    "  s=s.replace(/<span class=\"fr\"><b>([^<]*)<\\/b><i><\\/i><b>([^<]*)<\\/b><\\/span>/g,'$1/$2');\n"
    "  s=s.replace(/<[^>]+>/g,' ');\n"
    "  return s.replace(/&amp;/g,'&').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/\\s+/g,' ').trim();\n"
    "}\n"
    "/* v46: 고른 오답에 1:1 진단 한 줄 */\n"
    "function misRow(r){\n"
    "  if(!r||!r.mis) return '';\n"
    "  var mm=isKR()?(r.mis.ko||r.mis.en||''):(r.mis.en||r.mis.ko||'');\n"
    "  if(!mm) return '';\n"
    "  var pt=r.pickText||htmlPickText(r.pick);\n"
    "  return '<span class=\"rvmis\">🎯 '+esc(misLineOf(r.mis, pt))+'</span>';\n"
    "}\n"
    "function rvRowHtml(r, i){\n"
    "  return '<div class=\"rvi\">'\n"
    "    + '<b>'+(i+1)+'</b>'\n"
    "    + '<span class=\"rvex\">'+r.expr+(r.tries>1?('<em class=\"rvt\">×'+r.tries+'</em>'):'')+'</span>'\n"
    "    + '<span class=\"rvans\"><span class=\"w\">'+esc(T('my_answer'))+' '+r.pick+'</span><span class=\"c\">'+esc(T('correct_answer'))+' '+r.ans+'</span></span>'\n"
    "    + whyRow(r)\n"
    "    + misRow(r)\n"
    "    + '</div>';\n"
    "}\n")

rep('renderReview-pdfbtn',
    "  log.sort(function(a,b){ return a.g-b.g; });\n"
    "  /* v44: 기본은 접힘 — 오답이 많아도 아래 버튼이 화면 밖으로 밀리지 않는다 */\n",
    "  log.sort(function(a,b){ return a.g-b.g; });\n"
    "  var pwb0=$('#pdfWrongBtn'); if(pwb0) pwb0.disabled=!log.length;\n"
    "  /* v44: 기본은 접힘 — 오답이 많아도 아래 버튼이 화면 밖으로 밀리지 않는다 */\n")

rep('renderReview-loop',
    "  var html='';\n"
    "  for(var i=0;i<log.length;i++){\n"
    "    var r=log[i];\n"
    "    html+='<div class=\"rvi\">'\n"
    "      + '<b>'+(i+1)+'</b>'\n"
    "      + '<span class=\"rvex\">'+r.expr+(r.tries>1?('<em class=\"rvt\">×'+r.tries+'</em>'):'')+'</span>'\n"
    "      + '<span class=\"rvans\"><span class=\"w\">'+esc(T('my_answer'))+' '+r.pick+'</span><span class=\"c\">'+esc(T('correct_answer'))+' '+r.ans+'</span></span>'\n"
    "      + whyRow(r)\n"
    "      + '</div>';\n"
    "  }\n"
    "  list.innerHTML=html;\n"
    "}\n",
    "  var html='';\n"
    "  for(var i=0;i<log.length;i++) html+=rvRowHtml(log[i], i);\n"
    "  list.innerHTML=html;\n"
    "  var pwb1=$('#pdfWrongBtn'); if(pwb1) pwb1.disabled=false;\n"
    "}\n")

rep('saveLastReview',
    "      items:(S.wrongLog||[]).map(function(r){\n"
    "        return { g:r.g, expr:r.expr, pick:r.pick, ans:r.ans, tries:r.tries, kind:r.kind||'', why:r.why||'', whyEn:r.whyEn||'' };\n"
    "      })\n",
    "      items:(S.wrongLog||[]).map(function(r){\n"
    "        return { g:r.g, expr:r.expr, pick:r.pick, pickText:r.pickText||'', ans:r.ans, ansText:r.ansText||'',\n"
    "                 tries:r.tries, kind:r.kind||'', why:r.why||'', whyEn:r.whyEn||'',\n"
    "                 raw:r.raw||null, noEq:!!r.noEq, mis:r.mis||null };\n"
    "      })\n")

rep('openReview-loop',
    "    var html='', i, r;\n"
    "    for(i=0;i<items.length;i++){\n"
    "      r=items[i];\n"
    "      html+='<div class=\"rvi\">'\n"
    "        + '<b>'+(i+1)+'</b>'\n"
    "        + '<span class=\"rvex\">'+r.expr+(r.tries>1?('<em class=\"rvt\">×'+r.tries+'</em>'):'')+'</span>'\n"
    "        + '<span class=\"rvans\"><span class=\"w\">'+esc(T('my_answer'))+' '+r.pick+'</span><span class=\"c\">'+esc(T('correct_answer'))+' '+r.ans+'</span></span>'\n"
    "        + whyRow(r)\n"
    "        + '</div>';\n"
    "    }\n"
    "    box.innerHTML=html;\n"
    "  }\n"
    "  openSheet('reviewSheet');\n",
    "    var html='', i, r;\n"
    "    for(i=0;i<items.length;i++) html+=rvRowHtml(items[i], i);\n"
    "    box.innerHTML=html;\n"
    "  }\n"
    "  var pdw=$('#hPdfWrongBtn'), pdd=$('#hPdfDrillBtn'), noteEl=$('#revPdfNote');\n"
    "  if(pdw) pdw.disabled=!items.length;\n"
    "  if(pdd) pdd.disabled=false;\n"
    "  if(noteEl) noteEl.textContent=tf('rev_pdf_note', PG.kindName(CFG.kind)+' · '+levelName(CFG.level), items.length);\n"
    "  openSheet('reviewSheet');\n")

rep('resetResultCard-pdf',
    "  var rs=$('#rStudy'); if(rs){ rs.hidden=true; rs.setAttribute('href','#'); }\n}\n",
    "  var rs=$('#rStudy'); if(rs){ rs.hidden=true; rs.setAttribute('href','#'); }\n"
    "  var pdb=$('#pdfDrillBtn'), pwb=$('#pdfWrongBtn');\n"
    "  if(pdb) pdb.disabled=false;\n"
    "  if(pwb) pwb.disabled=false;\n"
    "}\n")

# =====================================================================
# 8. WSP 모듈 · 버튼 배선 · __mgr API
# =====================================================================
wsp_js = io.open(HERE + 'wsp_v46.js', encoding='utf-8').read()
rep('insert-wsp',
    "function init(){\n  loadCfg();",
    wsp_js + "\n\nfunction init(){\n  loadCfg();")

rep('init-pdf-listeners',
    "  $('#reviewBtn').addEventListener('click',function(){ Snd.ensure(); openReview(); },false);\n",
    "  $('#reviewBtn').addEventListener('click',function(){ Snd.ensure(); openReview(); },false);\n"
    "  /* v46: 구몬식 A4 학습지 PDF — 결과·홈 오답 복습에서 바로 저장(다운로드/공유 폴백) */\n"
    "  if($('#pdfDrillBtn')) $('#pdfDrillBtn').addEventListener('click',function(){ Snd.ensure(); WSP.action('drill',{kind:CFG.kind, level:CFG.level}); },false);\n"
    "  if($('#pdfWrongBtn')) $('#pdfWrongBtn').addEventListener('click',function(){ Snd.ensure(); WSP.action('wrongLog',{kind:CFG.kind, level:CFG.level}); },false);\n"
    "  if($('#hPdfDrillBtn')) $('#hPdfDrillBtn').addEventListener('click',function(){ Snd.ensure(); WSP.action('drill',{kind:CFG.kind, level:CFG.level}); },false);\n"
    "  if($('#hPdfWrongBtn')) $('#hPdfWrongBtn').addEventListener('click',function(){ Snd.ensure(); WSP.action('lastReview',{}); },false);\n"
    "  try{ WSP.warm(); }catch(e){}\n")

rep('mgr-cur-mis',
    "cur:function(){ var g=currentGate(); if(!g) return null; return { g:g.g, expr:PG.toHTML(g.problem.tokens), ans:g.problem.ans, choices:g.problem.choices, nums:g.problem.nums, level:g.problem.level, kind:g.problem.kind, solved:g.solved, seg:g.seg, z:g.z, why:g.problem.why, whyEn:g.problem.whyEn, dec:!!g.problem.dec, frac:!!g.problem.frac }; },",
    "cur:function(){ var g=currentGate(); if(!g) return null; return { g:g.g, expr:PG.toHTML(g.problem.tokens), ans:g.problem.ans, choices:g.problem.choices, nums:g.problem.nums, level:g.problem.level, kind:g.problem.kind, solved:g.solved, seg:g.seg, z:g.z, why:g.problem.why, whyEn:g.problem.whyEn, dec:!!g.problem.dec, frac:!!g.problem.frac, noEq:!!g.problem.noEq, mis:(g.problem.mis||[]).map(function(m){ return m?{ko:m.ko,en:m.en}:null; }), ansText:PG.ratText(g.problem.ans), choicesText:(g.problem.choices||[]).map(function(c){ return PG.ratText(c); }) }; },")

rep('mgr-review-api',
    "    review:function(){\n"
    "      return { n:(S.wrongLog||[]).length,\n"
    "               items:(S.wrongLog||[]).map(function(r){ return { g:r.g, expr:r.expr, pick:r.pick, ans:r.ans, tries:r.tries, kind:r.kind||'', why:r.why||'', whyEn:r.whyEn||'' }; }),\n"
    "               open:$('#rev')?$('#rev').classList.contains('open'):null,\n"
    "               title:$('#revTitle')?$('#revTitle').textContent:'',\n"
    "               rows:$('#revList')?$('#revList').children.length:0,\n"
    "               whyRows:$('#revList')?$('#revList').querySelectorAll('.rvwhy').length:0 };\n"
    "    },\n"
    "    /* v45 검수용: 지금 뜬 오답 해설 카드 상태 */\n"
    "    whyTip:function(){\n"
    "      var el=$('#gateTip'), gt=el?el.querySelector('.gtTxt'):null;\n"
    "      return { on:!!(el&&el.classList.contains('on')), why:!!(el&&el.classList.contains('why')), text:gt?gt.textContent:'' };\n"
    "    },\n"
    "    homeReview:function(){\n"
    "      var box=$('#homeRevList');\n"
    "      return { n:box?box.querySelectorAll('.rvi').length:0, whyRows:box?box.querySelectorAll('.rvwhy').length:0,\n"
    "               firstWhy:box&&box.querySelector('.rvwhy')?box.querySelector('.rvwhy').textContent:'' };\n"
    "    },\n",
    "    review:function(){\n"
    "      return { n:(S.wrongLog||[]).length,\n"
    "               items:(S.wrongLog||[]).map(function(r){ return { g:r.g, expr:r.expr, pick:r.pick, pickText:r.pickText||'', ans:r.ans, ansText:r.ansText||'', tries:r.tries, kind:r.kind||'', why:r.why||'', whyEn:r.whyEn||'', mis:r.mis||null, hasRaw:!!r.raw }; }),\n"
    "               open:$('#rev')?$('#rev').classList.contains('open'):null,\n"
    "               title:$('#revTitle')?$('#revTitle').textContent:'',\n"
    "               rows:$('#revList')?$('#revList').children.length:0,\n"
    "               whyRows:$('#revList')?$('#revList').querySelectorAll('.rvwhy').length:0,\n"
    "               misRows:$('#revList')?$('#revList').querySelectorAll('.rvmis').length:0,\n"
    "               firstMis:$('#revList')&&$('#revList').querySelector('.rvmis')?$('#revList').querySelector('.rvmis').textContent:'' };\n"
    "    },\n"
    "    /* v45 검수용: 지금 뜬 오답 해설 카드 상태 (+ v46 오개념 진단 줄) */\n"
    "    whyTip:function(){\n"
    "      var el=$('#gateTip'), gt=el?el.querySelector('.gtTxt'):null, gm=$('#gtMis');\n"
    "      return { on:!!(el&&el.classList.contains('on')), why:!!(el&&el.classList.contains('why')), text:gt?gt.textContent:'',\n"
    "               mis:gm?gm.textContent:'', misOn:!!(gm&&gm.style.display!=='none'&&gm.textContent) };\n"
    "    },\n"
    "    homeReview:function(){\n"
    "      var box=$('#homeRevList');\n"
    "      return { n:box?box.querySelectorAll('.rvi').length:0, whyRows:box?box.querySelectorAll('.rvwhy').length:0,\n"
    "               misRows:box?box.querySelectorAll('.rvmis').length:0,\n"
    "               firstWhy:box&&box.querySelector('.rvwhy')?box.querySelector('.rvwhy').textContent:'',\n"
    "               firstMis:box&&box.querySelector('.rvmis')?box.querySelector('.rvmis').textContent:'' };\n"
    "    },\n")

rep('mgr-v46-apis',
    "    test:selfTest,\n",
    "    test:selfTest,\n"
    "    /* ── v46 검수용: 오개념 저격 · 학습지 PDF ── */\n"
    "    misSample:function(kind,level,n){\n"
    "      var o=[], i, j, p;\n"
    "      for(i=0;i<(n||3);i++){\n"
    "        p=PG.make(kind||'add', level||'mid');\n"
    "        var row={ kind:p.kind, expr:PG.toHTML(p.tokens), ans:PG.ratText(p.ans), choices:[], mis:[] };\n"
    "        for(j=0;j<p.choices.length;j++){\n"
    "          row.choices.push(PG.ratText(p.choices[j]));\n"
    "          row.mis.push(p.mis[j]?{ko:p.mis[j].ko,en:p.mis[j].en,ok:false}:{ok:true});\n"
    "        }\n"
    "        o.push(row);\n"
    "      }\n"
    "      return o;\n"
    "    },\n"
    "    pdfBuild:function(mode, kind, level){\n"
    "      var r, v;\n"
    "      if(mode==='drill') r=WSP.buildDrill(kind||CFG.kind, level||CFG.level);\n"
    "      else if(mode==='wrongLog') r=WSP.buildWrong(S.wrongLog||[], kind||CFG.kind, level||CFG.level);\n"
    "      else { v=loadLastReview(); r=WSP.buildWrong((v&&v.items)||[], kind||(v&&v.kind)||CFG.kind, level||(v&&v.level)||CFG.level); }\n"
    "      return { len:r.bytes.length, pages:r.pages, filename:r.filename, meta:r.meta };\n"
    "    },\n"
    "    pdfB64:function(){ return WSP.lastB64(); },\n"
    "    pdfPage:function(i){ return WSP.lastPage(i||0); },\n"
    "    pdfMeta:function(){ return WSP.meta(); },\n"
    "    pdfDeliver:function(){ return WSP.deliverLast(); },\n"
    "    pdfAction:function(mode,opts){ return WSP.action(mode,opts||{}); },\n")

io.open(P, 'w', encoding='utf-8', newline='').write(s)

# SW 버전 올리기
sw = io.open(SW, encoding='utf-8').read()
old_c = "const CACHE = 'math-racing-v45';   /* v45: 3D 반사 정면화 + 문제 유형·난이도·해설 대폭 확장 */"
new_c = "const CACHE = 'math-racing-v46';   /* v46: 오개념 저격 1:1 진단 + 구몬식 A4 PDF 학습지 */"
assert sw.count(old_c) == 1, 'sw cache anchor %d' % sw.count(old_c)
sw = sw.replace(old_c, new_c, 1)
io.open(SW, 'w', encoding='utf-8', newline='').write(sw)

print('PATCH OK: steps=%d  bytes %d -> %d (+%d)' % (len(steps), orig_len, len(s), len(s) - orig_len))
for st in steps:
    print('  ✓', st)
