# -*- coding: utf-8 -*-
"""v45 content patch: kinds/levels, explanations, review tips, selfTest, codec."""
import io

P = '/workspace/work/happystudy/math-racing/index.html'
s = io.open(P, encoding='utf-8').read()

def rep(old, new, cnt=1):
    global s
    n = s.count(old)
    assert n == cnt, (n, old[:90].replace('\n', '⏎'))
    s = s.replace(old, new, cnt)

# ---------- 1. LV_NAMES: add Challenge(도전) ----------
rep("var LV_NAMES={ low:['Easy','쉬움'], mid:['Normal','보통'], high:['Hard','어려움'] };",
    "var LV_NAMES={ low:['Easy','쉬움'], mid:['Normal','보통'], high:['Hard','어려움'], chal:['Challenge','도전'] };")

# ---------- 2. DICT: wrong-state line ----------
rep("  qstate_finish:['Sprint to the finish line!','결승선까지 전력 질주!'],",
    "  qstate_finish:['Sprint to the finish line!','결승선까지 전력 질주!'],\n"
    "  qstate_wrong:['💡 Check the tip and pick again!','💡 해설을 보고 다시 골라보세요!'],")

# ---------- 3. CSS: word problem wrapping, why card, review why line ----------
rep("""#qExpr{
  display:flex;align-items:center;justify-content:center;gap:.24em;
  font-family:'JetBrains Mono','Pretendard',sans-serif;font-weight:800;
  font-size:clamp(29px,9.6vw,42px);line-height:1.08;letter-spacing:-.9px;min-height:38px;
  text-shadow:0 2px 14px rgba(0,0,0,.7),0 0 26px rgba(38,231,255,.22);overflow:hidden;white-space:nowrap;
}""",
"""#qExpr{
  display:flex;align-items:center;justify-content:center;gap:.24em;
  font-family:'JetBrains Mono','Pretendard',sans-serif;font-weight:800;
  font-size:clamp(29px,9.6vw,42px);line-height:1.08;letter-spacing:-.9px;min-height:38px;
  text-shadow:0 2px 14px rgba(0,0,0,.7),0 0 26px rgba(38,231,255,.22);overflow:hidden;white-space:nowrap;
}
/* v45: 도형·응용 문장 문제 — 긴 문장은 배너 안에서 두 줄까지 줄바꿈한다 */
#qExpr.wordq{flex-wrap:wrap;white-space:normal;font-size:clamp(17px,4.9vw,24px);line-height:1.24;letter-spacing:-.3px;padding:2px 2px 3px;font-weight:800}
#qExpr .tk.word{font-family:'Pretendard',sans-serif;font-weight:800;display:inline-block;white-space:normal;text-align:center}""")

rep("#gateTip .gtArrow{display:block;font-size:15px;line-height:1;margin-top:1px;animation:tipBob .95s ease-in-out infinite;filter:drop-shadow(0 3px 9px rgba(255,150,40,.55))}",
    "#gateTip .gtArrow{display:block;font-size:15px;line-height:1;margin-top:1px;animation:tipBob .95s ease-in-out infinite;filter:drop-shadow(0 3px 9px rgba(255,150,40,.55))}\n"
    "/* v45: 오답 한 줄 해설 카드 — 같은 콜아웃을 해설 모드로(화살표 없이, 시안 테두리) */\n"
    "#gateTip.why{border-color:rgba(120,240,255,.55);box-shadow:0 10px 26px rgba(0,0,0,.52),0 0 22px rgba(38,231,255,.22),inset 0 1px 0 rgba(255,255,255,.12)}\n"
    "#gateTip.why .gtArrow{display:none}\n"
    "#gateTip.why .gtTxt{font-size:12px;line-height:1.5;color:#e9fbff}\n"
    "#gateTip.why .gtTxt b{color:#8dffd0}")

rep(".rvt{font-style:normal;font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:800;color:#ffd166;",
    "/* v45: 오답 복습 한 줄 해설 */\n"
    ".rvi .rvwhy{grid-column:2 / 4;font-size:10.5px;font-weight:700;line-height:1.42;color:#bfe9ff;white-space:normal;letter-spacing:-.1px;margin-top:1px;text-align:left}\n"
    ".rvt{font-style:normal;font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:800;color:#ffd166;")

# ---------- 4. gLaneTxt: decimal display on road / gate ----------
rep("function gLaneTxt(c){ if(!c) return '–'; return (c.d===1)?String(c.n):(c.n+'/'+c.d); }",
    "function gLaneTxt(c){ if(!c) return '–'; if(c.dec) return PG.decText(c.n,c.d); return (c.d===1)?String(c.n):(c.n+'/'+c.d); }")

# ---------- 5. answerTap wrong branch: why card + state ----------
rep("""    logWrong(g,idx);
    wordMiss();""",
"""    logWrong(g,idx);
    wordMiss();
    showWhyTip(whyOf(g.problem));
    setState(T('qstate_wrong'));""")

# ---------- 6. logWrong: store explanation ----------
rep("""  S.wrongLog.push({ g:g.g, expr:PG.toHTML(g.problem.tokens), pick:PG.ratHTML(picked),
                    ans:PG.ratHTML(g.problem.ans), tries:1, kind:g.problem.kind });""",
"""  S.wrongLog.push({ g:g.g, expr:PG.toHTML(g.problem.tokens), pick:PG.ratHTML(picked),
                    ans:PG.ratHTML(g.problem.ans), tries:1, kind:g.problem.kind,
                    why:g.problem.why||'', whyEn:g.problem.whyEn||'', dec:!!g.problem.dec });""")

# ---------- 7. fitExpr: word problems wrap instead of shrinking ----------
rep("""function fitExpr(){
  var ex=$('#qExpr');
  if(!ex) return;
  ex.style.fontSize='';
  var avail=ex.clientWidth;
  if(!avail) return;
  var need=ex.scrollWidth;
  if(need>avail+1){
    var fs=parseFloat(window.getComputedStyle(ex).fontSize)||34;
    ex.style.fontSize=Math.max(17,Math.floor(fs*avail/need*0.97))+'px';
  }
}""",
"""function fitExpr(){
  var ex=$('#qExpr');
  if(!ex) return;
  ex.style.fontSize='';
  if(ex.classList.contains('wordq')) return;   /* 문장 문제는 줄바꿈으로 보여 준다 */
  var avail=ex.clientWidth;
  if(!avail) return;
  var need=ex.scrollWidth;
  if(need>avail+1){
    var fs=parseFloat(window.getComputedStyle(ex).fontSize)||34;
    ex.style.fontSize=Math.max(17,Math.floor(fs*avail/need*0.97))+'px';
  }
}
/* ---------- v45: 오답 한 줄 핵심 해설/팁 ----------
   · 문제마다 why(한글)/whyEn(영어)가 있고, 틀린 순간·게이트 정지 순간에
     기존 #gateTip 콜아웃을 해설 모드(.why)로 바꿔 한 줄 띄운다.
   · 다음 문제가 나오면 해설을 거두고 튜토리얼 원래 문구로 되돌린다.
   · 복습 목록에도 같은 문장이 붙는다. */
function whyOf(p){ if(!p) return ''; return isKR() ? (p.why||p.whyEn||'') : (p.whyEn||p.why||''); }
function showWhyTip(txt){
  var el=$('#gateTip'); if(!el) return;
  if(!txt) return;
  var gt=el.querySelector('.gtTxt');
  if(gt) gt.innerHTML='💡 '+esc(txt);
  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }
  el.classList.remove('out'); el.classList.add('why','on');
  el.setAttribute('aria-hidden','false');
  S.whyOn=true;
}
function clearWhyTip(){
  var el=$('#gateTip'); if(!el) return;
  S.whyOn=false;
  if(!el.classList.contains('why')) return;
  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }
  el.classList.remove('why','on','out');
  var gt=el.querySelector('.gtTxt');
  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');
}""")

# ---------- 8. showProblem: clear why tip, wordq toggle ----------
rep("""function showProblem(){
  var g=currentGate();
  var tag=$('#qTag');
  var bn=$('#qBanner');
  if(!g){""",
"""function showProblem(){
  var g=currentGate();
  var tag=$('#qTag');
  var bn=$('#qBanner');
  clearWhyTip();
  if(!g){""")

rep("""  $('#qExpr').innerHTML=PG.toHTML(g.problem.tokens);
  fitExpr();""",
"""  var exEl=$('#qExpr');
  exEl.classList.toggle('wordq', PG.hasWord(g.problem.tokens));
  exEl.style.fontSize='';
  exEl.innerHTML=PG.toHTML(g.problem.tokens);
  fitExpr();""")

# ---------- 9. onGateStop: show why tip ----------
rep("""  tag.textContent=tf('qtag_stop',g.g,PG.kindLabel(g.problem.kind));
  setState(T('qstate_stop'));
  Snd.wrong();""",
"""  tag.textContent=tf('qtag_stop',g.g,PG.kindLabel(g.problem.kind));
  setState(T('qstate_stop'));
  showWhyTip(whyOf(g.problem));
  Snd.wrong();""")

# ---------- 10. celebrateFinish: clear why tip ----------
rep("""function celebrateFinish(){
  if(S.phase!=='run') return;
  S.phase='finish';""",
"""function celebrateFinish(){
  if(S.phase!=='run') return;
  clearWhyTip();
  S.phase='finish';""")

# ---------- 11. review lists: show why line ----------
rep("""      + '<span class="rvans"><span class="w">'+esc(T('my_answer'))+' '+r.pick+'</span><span class="c">'+esc(T('correct_answer'))+' '+r.ans+'</span></span>'
      + '</div>';
  }
  list.innerHTML=html;""",
"""      + '<span class="rvans"><span class="w">'+esc(T('my_answer'))+' '+r.pick+'</span><span class="c">'+esc(T('correct_answer'))+' '+r.ans+'</span></span>'
      + whyRow(r)
      + '</div>';
  }
  list.innerHTML=html;""")

rep("""        + '<span class="rvans"><span class="w">'+esc(T('my_answer'))+' '+r.pick+'</span><span class="c">'+esc(T('correct_answer'))+' '+r.ans+'</span></span>'
        + '</div>';""",
"""        + '<span class="rvans"><span class="w">'+esc(T('my_answer'))+' '+r.pick+'</span><span class="c">'+esc(T('correct_answer'))+' '+r.ans+'</span></span>'
        + whyRow(r)
        + '</div>';""")

# helper whyRow before renderReview
rep("/* ---------- 결과: 이번 판 틀린 문제 복습 ---------- */\nfunction renderReview(){",
    "/* ---------- 결과: 이번 판 틀린 문제 복습 ---------- */\n"
    "function whyRow(r){\n"
    "  var w = r ? (isKR() ? (r.why||r.whyEn||'') : (r.whyEn||r.why||'')) : '';\n"
    "  return w ? ('<span class=\"rvwhy\">💡 '+esc(w)+'</span>') : '';\n"
    "}\n"
    "function renderReview(){")

# ---------- 12. saveLastReview: persist why ----------
rep("""      items:(S.wrongLog||[]).map(function(r){
        return { g:r.g, expr:r.expr, pick:r.pick, ans:r.ans, tries:r.tries };
      })""",
"""      items:(S.wrongLog||[]).map(function(r){
        return { g:r.g, expr:r.expr, pick:r.pick, ans:r.ans, tries:r.tries, kind:r.kind||'', why:r.why||'', whyEn:r.whyEn||'' };
      })""")

# ---------- 13. goHome / showGateTip: clear why ----------
rep("""  clearRun();                        /* v34: 그만두면 이어하기 저장도 지운다 */
  hideGateTip(false); hideResume(); document.body.classList.remove('hideQ');""",
"""  clearRun();                        /* v34: 그만두면 이어하기 저장도 지운다 */
  clearWhyTip();
  hideGateTip(false); hideResume(); document.body.classList.remove('hideQ');""")

rep("""function showGateTip(){
  var el=$('#gateTip');
  if(!el) return;
  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }
  el.classList.remove('out');
  el.classList.add('on');""",
"""function showGateTip(){
  var el=$('#gateTip');
  if(!el) return;
  if(S.tipT){ clearTimeout(S.tipT); S.tipT=null; }
  el.classList.remove('out','why');
  var gt=el.querySelector('.gtTxt');
  if(gt) gt.innerHTML=T(isTime60()?'gate_tip_t60':'gate_tip');
  el.classList.add('on');""")

# ---------- 14. codec: extend kinds/levels while keeping old 6-char codes ----------
rep("""var CODE_KINDS=['add','sub','mix','mul','div','mdiv','frac','all'];
var CODE_LEVELS=['low','mid','high'];
var CODE_SPEEDS=['low','mid','high'];
function makeRunCode(seed,cfg){
  var ki=Math.max(0,CODE_KINDS.indexOf(cfg.kind)),
      li=Math.max(0,CODE_LEVELS.indexOf(cfg.level)),
      si=Math.max(0,CODE_SPEEDS.indexOf(cfg.speed)),
      ci=(cfg.course==='50')?0:1;
  var v=(seed&0xFFFFF)|(ki<<20)|(li<<23)|(si<<25)|(ci<<27), out='', i;
  for(i=0;i<6;i++){ out+=CODE_CH.charAt((v>>>(i*5))&31); }
  return out;
}
function decodeRunCode(raw){
  var code=String(raw||'').toUpperCase().replace(/[^0-9A-Z]/g,'');
  if(code.length!==6) return null;
  var v=0, i, p;
  for(i=0;i<6;i++){
    p=CODE_CH.indexOf(code.charAt(i));
    if(p<0) return null;
    v+=(p&31)*Math.pow(32,i);
  }
  return { code:code, seed:v&0xFFFFF,
           kind:CODE_KINDS[(v>>>20)&7], level:CODE_LEVELS[(v>>>23)&3]||'mid',
           speed:CODE_SPEEDS[(v>>>25)&3]||'mid', course:((v>>>27)&1)?'100':'50' };
}""",
"""/* v45: 종류 14 · 난이도 4로 늘려도 6자리 코드는 그대로 —
      - 앞 8종(0~7)은 옛 방식 그대로, 뒤 6종(8~13)은 bit28=1 + (k-8) 3비트
      - 난이도는 2비트(0~3) = low·mid·high·chal
   옛 코드(bit28=0, 난이도 0~2)는 한 글자도 바뀌지 않는다. */
var CODE_KINDS=['add','sub','mix','mul','div','mdiv','frac','all','dec','pat','shape','ratio','eq','app'];
var CODE_LEVELS=['low','mid','high','chal'];
var CODE_SPEEDS=['low','mid','high'];
function makeRunCode(seed,cfg){
  var ki=CODE_KINDS.indexOf(cfg.kind); if(ki<0) ki=7;
  var ext=(ki>=8)?1:0, kf=ext?(ki-8):ki;
  var li=Math.max(0,CODE_LEVELS.indexOf(cfg.level)),
      si=Math.max(0,CODE_SPEEDS.indexOf(cfg.speed)),
      ci=(cfg.course==='50')?0:1;
  var v=(seed&0xFFFFF)|(kf<<20)|(li<<23)|(si<<25)|(ci<<27)|(ext<<28), out='', i;
  for(i=0;i<6;i++){ out+=CODE_CH.charAt((v>>>(i*5))&31); }
  return out;
}
function decodeRunCode(raw){
  var code=String(raw||'').toUpperCase().replace(/[^0-9A-Z]/g,'');
  if(code.length!==6) return null;
  var v=0, i, p;
  for(i=0;i<6;i++){
    p=CODE_CH.indexOf(code.charAt(i));
    if(p<0) return null;
    v+=(p&31)*Math.pow(32,i);
  }
  var kf=(v>>>20)&7, ki=((v>>>28)&1)?(8+kf):kf;
  return { code:code, seed:v&0xFFFFF,
           kind:CODE_KINDS[ki]||'all', level:CODE_LEVELS[(v>>>23)&3]||'mid',
           speed:CODE_SPEEDS[(v>>>25)&3]||'mid', course:((v>>>27)&1)?'100':'50' };
}""")

# ---------- 15. study link: grades & unit mapping for new kinds ----------
rep("""function elemGradeNow(){
  if(ELEM_ENTRY_G>=1 && ELEM_ENTRY_G<=6) return ELEM_ENTRY_G;
  return CFG.level==='low' ? 2 : (CFG.level==='high' ? 5 : 4);
}""",
"""function elemGradeNow(){
  if(ELEM_ENTRY_G>=1 && ELEM_ENTRY_G<=6) return ELEM_ENTRY_G;
  if(CFG.level==='low') return 2;
  if(CFG.level==='high') return 5;
  if(CFG.level==='chal') return 6;
  return 4;
}""")

rep("""  frac: [[3,'m3-6'],[4,'m4-7'],[5,'m5-5'],[6,'m6-1']]
};""",
"""  frac: [[3,'m3-6'],[4,'m4-7'],[5,'m5-5'],[6,'m6-1']],
  dec:  [[3,'m3-6'],[4,'m4-9'],[5,'m5-10'],[6,'m6-3']],
  pat:  [[2,'m2-6'],[4,'m4-6'],[5,'m5-3']],
  shape:[[2,'m2-3'],[3,'m3-5'],[4,'m4-2'],[5,'m5-6'],[6,'m6-11']],
  ratio:[[6,'m6-4'],[6,'m6-10']],
  eq:   [[3,'m3-1'],[5,'m5-1']],
  app:  [[1,'m1-3'],[2,'m2-2'],[3,'m3-4'],[4,'m4-3'],[5,'m5-1']]
};""")

# ---------- 16. friend settings: accept all levels from PG.LEVELS ----------
rep("  if(['low','mid','high'].indexOf(s.level)>=0) CFG.level=s.level;",
    "  if(PG.LEVELS.some(function(l){ return l.id===s.level; })) CFG.level=s.level;")

# ---------- 17. selfTest: cover 14 kinds × 4 levels + why + decimal ----------
a = s.find('function selfTest(per){')
b = s.find('/* ================================================================\n   시점 · 계기판', a)
assert a > 0 and b > a
new_selftest = r'''function selfTest(per){
  var kinds=[], levels=[], a, b, i, j, n;
  for(a=0;a<PG.KINDS.length;a++) kinds.push(PG.KINDS[a].id);
  for(a=0;a<PG.LEVELS.length;a++) levels.push(PG.LEVELS[a].id);
  per=per||50;
  var fails=[], total=0, whyMissing=0, decCount=0, wordCount=0;
  var checksDone=0;
  for(a=0;a<kinds.length;a++){
    for(b=0;b<levels.length;b++){
      for(n=0;n<per;n++){
        total++;
        var lv=levels[b];
        var p=PG.make(kinds[a],lv);
        var err=null;
        if(!p.tokens||!p.tokens.length) err='no-tokens';
        if(!err && (!p.ans||!isFinite(p.ans.n)||!isFinite(p.ans.d)||p.ans.d<1)) err='bad-answer';
        if(!err && p.choices.length!==3) err='choices-'+p.choices.length;
        for(i=0;i<p.choices.length && !err;i++){
          var c=p.choices[i];
          if(!isFinite(c.n)||!isFinite(c.d)||c.d<1) err='bad-choice';
          for(j=i+1;j<p.choices.length && !err;j++) if(PG.eq(c,p.choices[j])) err='dup-choice';
        }
        var hits=0;
        for(i=0;i<p.choices.length;i++) if(PG.eq(p.choices[i],p.ans)) hits++;
        if(!err && hits!==1) err='hits-'+hits;
        /* 해설: 한/영 모두 비어 있으면 안 된다 */
        if(!err && (!p.why || !p.whyEn)) err='no-why';
        if(!err && /[가-힣]/.test(p.whyEn)) err='whyEn-korean';
        if(!err && !isKR() && /[가-힣]/.test(p.why)) { /* why는 한국어 원문 보관용 — 표시에는 whyEn 사용 */ }
        if(p.why) whyMissing++;
        var html=PG.toHTML(p.tokens);
        var chhtml='';
        for(i=0;i<p.choices.length;i++) chhtml+=PG.ratHTML(p.choices[i]);
        if(!err && /NaN|undefined|Infinity|null/.test(html+chhtml)) err='html';
        if(p.dec){
          decCount++;
          if(!err && !/\d\.\d/.test(html) && !/[가-힣A-Za-z]/.test(html)) err='dec-html';
          if(!err){
            for(i=0;i<p.choices.length;i++){
              var cv=p.choices[i].n/p.choices[i].d;
              if(!isFinite(cv)) err='dec-choice';
            }
          }
        }
        if(PG.hasWord(p.tokens)) wordCount++;
        /* ---- 종류·난이도별 불변식 (옛 규칙 유지 + 새 종류 규칙) ---- */
        if(!err && (kinds[a]==='add'||kinds[a]==='sub'||kinds[a]==='mix'||kinds[a]==='mul'||kinds[a]==='div'||kinds[a]==='mdiv'||kinds[a]==='frac') && !p.parens){
          var nums=p.nums||[];
          if(lv==='low'){
            if(p.frac){
              var fc=0;
              for(i=0;i<p.tokens.length;i++){ if(p.tokens[i].k==='f'){ fc++; if(p.tokens[i].n>9||p.tokens[i].d>9) err='low-frac-digit'; } }
              if(!err && fc!==2) err='low-frac-count-'+fc;
            } else {
              if(nums.length!==2) err='low-operands-'+nums.length;
              for(i=0;i<nums.length && !err;i++) if(nums[i]<1||nums[i]>9) err='low-digit-'+nums[i];
            }
          }
          if(!err && lv==='mid' && !p.frac){
            if(nums.length!==2 && nums.length!==3) err='mid-count-'+nums.length;
            for(i=0;i<nums.length && !err;i++) if(nums[i]>99) err='mid-size-'+nums[i];
            if(!err && nums.length===3){ for(i=0;i<3;i++) if(nums[i]>9) err='mid3-size-'+nums[i]; }
          }
          if(!err && lv==='high' && !p.frac){
            if(nums.length!==2 && nums.length!==3) err='high-count-'+nums.length;
            for(i=0;i<nums.length && !err;i++) if(nums[i]>999) err='high-size-'+nums[i];
          }
          if(!err && lv==='high' && p.frac){
            var fc2=0;
            for(i=0;i<p.tokens.length;i++) if(p.tokens[i].k==='f') fc2++;
            if(fc2!==2) err='high-frac-count-'+fc2;
          }
          if(!err && nums.length===3 && (kinds[a]==='mul'||kinds[a]==='div'||kinds[a]==='mdiv')) err='three-term-'+kinds[a];
        }
        if(!err && p.dec){
          var A=p.ans.n/p.ans.d;
          if(A<=0) err='dec-nonpositive';
          if(!err && Math.abs(A-Math.round(A*100)/100)>1e-6) err='dec-too-many-digits';
        }
        if(!err && (kinds[a]==='ratio'||kinds[a]==='eq')){
          var okEq=true;
          for(i=0;i<p.tokens.length;i++) if(p.tokens[i].k==='f') okEq=false;
          if(!okEq) err='frac-token-'+kinds[a];
        }
        if(!err && (kinds[a]==='shape'||kinds[a]==='app')){
          var hasW=false;
          for(i=0;i<p.tokens.length;i++) if(p.tokens[i].k==='w') hasW=true;
          if(!hasW) err='no-word-token';
          if(p.ans.n/Math.abs(p.ans.d)>1000000) err='answer-huge';
        }
        if(err) fails.push({ kind:kinds[a], level:lv, err:err, expr:html });
        checksDone++;
      }
    }
  }
  return { total:total, fails:fails.length, sample:fails.slice(0,12), whys:whyMissing, decs:decCount, words:wordCount };
}

'''
s = s[:a] + new_selftest + s[b:]

# ---------- 18. __mgr: expose why in cur/sample/sampleOne for QA ----------
rep("""    cur:function(){ var g=currentGate(); if(!g) return null; return { g:g.g, expr:PG.toHTML(g.problem.tokens), ans:g.problem.ans, choices:g.problem.choices, nums:g.problem.nums, level:g.problem.level, kind:g.problem.kind, solved:g.solved, seg:g.seg, z:g.z }; },""",
"""    cur:function(){ var g=currentGate(); if(!g) return null; return { g:g.g, expr:PG.toHTML(g.problem.tokens), ans:g.problem.ans, choices:g.problem.choices, nums:g.problem.nums, level:g.problem.level, kind:g.problem.kind, solved:g.solved, seg:g.seg, z:g.z, why:g.problem.why, whyEn:g.problem.whyEn, dec:!!g.problem.dec }; },""")

rep("""      var p=PG.make(kind,level), ch=[], cv=[], i;
      for(i=0;i<p.choices.length;i++){ ch.push(PG.ratHTML(p.choices[i])); cv.push(p.choices[i].n/p.choices[i].d); }
      return { expr:PG.toHTML(p.tokens), ansv:p.ans.n/p.ans.d, frac:!!p.frac, choices:ch, choicev:cv, kind:p.kind, level:p.level };""",
"""      var p=PG.make(kind,level), ch=[], cv=[], i;
      for(i=0;i<p.choices.length;i++){ ch.push(PG.ratHTML(p.choices[i])); cv.push(p.choices[i].n/p.choices[i].d); }
      return { expr:PG.toHTML(p.tokens), ansv:p.ans.n/p.ans.d, frac:!!p.frac, dec:!!p.dec, choices:ch, choicev:cv, kind:p.kind, level:p.level, why:p.why, whyEn:p.whyEn };""")

# ---------- 19. __mgr answers for decimal choices already works with PG.eq ----------

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched ok', len(s))
