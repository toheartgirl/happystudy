  /* ================================================================
     v46 · 오개념 저격 — 흔한 실수로 나오는 오답 보기를 먼저 만들고,
     사용자가 고른 오답에 그 실수의 이름을 1:1로 붙인다.
     ================================================================ */
  function mis(ko,en){ return { ko:ko, en:en }; }
  function closeEnough(a,b,eps){ return Math.abs(a-b) <= (eps==null?1e-6:eps); }
  function flipDigits(n){
    var neg=n<0, s=String(Math.abs(Math.round(n)));
    if(s.length<2) return null;
    var r=s.split('').reverse().join('');
    if(r.charAt(0)==='0') return null;
    return (neg?-1:1)*parseInt(r,10);
  }
  function parseArith(tokens){
    var nums=[], ops=[], i, t;
    for(i=0;i<tokens.length;i++){
      t=tokens[i];
      if(t.k==='n') nums.push(parseFloat(t.v));
      else if(t.k==='f') nums.push(t.n/t.d);
      else if(t.k==='s' && '+-−×÷'.indexOf(t.v)>=0) ops.push(t.v==='-'?'−':t.v);
    }
    return { nums:nums, ops:ops };
  }
  function frToks(tokens){
    var fs=[], op='', i, t;
    for(i=0;i<tokens.length;i++){
      t=tokens[i];
      if(t.k==='f') fs.push({ n:t.n, d:t.d });
      else if(t.k==='s' && '+-−×÷'.indexOf(t.v)>=0) op=(t.v==='-'?'−':t.v);
    }
    return { fs:fs, op:op };
  }
  function candList(p){
    var A=p.ans.n/p.ans.d, out=[], isDec=!!p.ans.dec, D=p.ans.d;
    function addNum(v,_d,ko,en){
      if(!isFinite(v)) return;
      if(isDec){
        if(D<=0) return;
        var n=Math.round(v*D);
        if(p.ans.n>0 && n<=0) return;
        if(Math.abs(n/D - A)<1e-9) return;
        if(Math.abs(n/D) > Math.abs(A)*20+1000) return;
        out.push({ n:n, d:D, v:n/D, dec:true, ko:ko, en:en });
      } else {
        if(p.frac) return;                      /* 분수는 addFrac 사용 */
        var r=rat(Math.round(v*1000), 1000), val=r.n/r.d;
        if(p.ans.n>0 && val<=0) return;
        if(Math.abs(val-A)<1e-9) return;
        if(Math.abs(val) > Math.abs(A)*20+1000) return;
        out.push({ n:r.n, d:r.d, v:val, ko:ko, en:en });
      }
    }
    function addFrac(n,d,ko,en){
      if(!isFinite(n)||!isFinite(d)||d<=0) return;
      if(d>180) return;
      var r=rat(Math.round(n), Math.round(d)), val=r.n/r.d;
      if(!isFinite(val)) return;
      if(Math.abs(val-A)<1e-9) return;
      if(p.ans.n>0 && val<=0) return;
      if(Math.abs(val) > Math.max(10, Math.abs(A)*6)) return;
      out.push({ n:r.n, d:r.d, v:val, ko:ko, en:en });
    }
    return { A:A, out:out, add:addNum, afd:addFrac };
  }

  function misCands(kind, p){
    var C=candList(p), add=C.add, afd=C.afd, A=C.A, toks=p.tokens||[], ns=p.nums||[], i;
    if(kind==='mdiv'){
      var pm=parseArith(toks);
      kind=(pm.ops[0]==='×') ? 'mul' : 'div';
    }
    /* ---------- 덧셈 ---------- */
    if(kind==='add'){
      var ar=parseArith(toks), a=ar.nums;
      if(a.length>=2){
        var uSum=0, tSum=0;
        for(i=0;i<a.length;i++){ uSum+=a[i]%10; tSum+=Math.floor(a[i]/10)%10; }
        var c10=Math.floor(uSum/10), c100=Math.floor((tSum+c10)/10);
        if(c10>0) add(A-10*c10,1,'받아올림한 10을 더하지 않았어요 (받아올림 누락)','Forgot to add the carry of 10');
        if(c10>0) add(A+10,1,'받아올림한 10을 두 번 더했어요','Added the carry of 10 twice');
        if(c100>0) add(A-100*c100,1,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry');
      }
      add(A+10,1,'십의 자리를 하나 더 세었어요','Counted the tens one too many');
      add(A-1,1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place');
      add(flipDigits(A),1,'답의 숫자 순서를 바꿔 썼어요','Wrote the digits in the wrong order');
    }
    /* ---------- 뺄셈 ---------- */
    if(kind==='sub'){
      var ar=parseArith(toks), a=ar.nums;
      if(a.length>=2){
        var need10=(a[0]%10)<(a[1]%10);
        add(A+10,1, need10?'받아내림(10을 빌려오기)을 하지 않았어요':'십의 자리를 하나 덜 뺐어요',
                    need10?'Did not borrow 10 from the tens place':'Subtracted one ten too few');
        add(A-10,1,'받아내림을 두 번 했어요','Borrowed 10 twice');
        if(Math.floor(a[0]/10)%10 < Math.floor(a[1]/10)%10) add(A+100,1,'백의 자리에서 받아내림하지 않았어요','Did not borrow from the hundreds place');
      }
      add(A-1,1,'일의 자리에서 1만큼 덜 뺐어요','Subtracted one less in the ones place');
      add(flipDigits(A),1,'답의 숫자 순서를 바꿔 썼어요','Wrote the digits in the wrong order');
    }
    /* ---------- 덧뺄셈 랜덤 ---------- */
    if(kind==='mix'){
      var ar=parseArith(toks), a=ar.nums, o=ar.ops;
      if(a.length>=3){
        var step1=(o[0]==='+')?a[0]+a[1]:a[0]-a[1];
        add(step1,1,'마지막 '+(o[1]==='+'?'덧셈':'뺄셈')+'을 하지 않고 멈췄어요','Stopped before the last step');
        var allPlus=true, allMinus=true, hasMinus=false;
        for(i=0;i<o.length;i++){ if(o[i]!=='+') allPlus=false; if(o[i]!=='−') allMinus=false; if(o[i]==='−') hasMinus=true; }
        if(!allPlus) add(a[0]+a[1]+a[2],1,'뺄셈 부호를 더하기로 착각했어요 (부호 착각)','Treated a subtraction as addition');
        if(!allMinus && hasMinus) add(a[0]-a[1]-a[2],1,'덧셈 부호를 빼기로 착각했어요 (부호 착각)','Treated an addition as subtraction');
      }
      add(A+10,1,'받아내림을 하지 않았어요','Missed a borrow');
      add(A-10,1,'받아올림한 10을 더하지 않았어요','Missed a carry');
      add(A-1,1,'한 단계에서 1만큼 실수했어요','Off by 1 in one step');
    }
    /* ---------- 곱셈 ---------- */
    if(kind==='mul'){
      var ar=parseArith(toks), a=ar.nums;
      if(a.length>=2){
        var x=a[0], y=a[1];
        if(y>1) add(x*(y-1),1,'곱하는 수를 하나 덜 곱했어요 ('+y+' 대신 '+(y-1)+')','Multiplied by one too few ('+(y-1)+' instead of '+y+')');
        add(x*(y+1),1,'곱하는 수를 하나 더 곱했어요 ('+y+' 대신 '+(y+1)+')','Multiplied by one too many ('+(y+1)+' instead of '+y+')');
        if((x%10)*y>=10 || (y%10)*x>=10) add(A-10,1,'받아올림한 수를 더하지 않았어요 (받아올림 누락)','Forgot to add the carry');
        add(A-1,1,'곱셈구구를 한 칸 옆으로 봤어요','Off by one in the times table');
        add(flipDigits(A),1,'답의 숫자 순서를 바꿔 썼어요','Wrote the digits in the wrong order');
      }
    }
    /* ---------- 나눗셈 ---------- */
    if(kind==='div'){
      var ar=parseArith(toks), a=ar.nums;
      if(a.length>=2){
        var dvd=a[0], dvs=a[1], q=A;
        add(q+1,1,'곱셈구구를 한 칸 옆으로 봤어요 ('+dvs+'×'+(q+1)+'='+(dvs*(q+1))+')','Off by one in the times table');
        if(q>1) add(q-1,1,'곱셈구구를 한 칸 옆으로 봤어요 ('+dvs+'×'+(q-1)+'='+(dvs*(q-1))+')','Off by one in the times table');
        if(dvd-dvs!==q && dvd-dvs>0) add(dvd-dvs,1,'나누지 않고 뺐어요 ('+dvd+'−'+dvs+')','Subtracted instead of dividing');
        if(dvs!==q) add(dvs,1,'나누는 수를 답으로 썼어요','Wrote the divisor as the answer');
        if(q>=11){
          add(q+10,1,'몫의 십의 자리를 하나 더 잡았어요','Tens digit of the quotient too high');
          add(q-10,1,'몫의 십의 자리를 하나 덜 잡았어요','Tens digit of the quotient too low');
        }
        add(q*2,1,'몫을 두 배로 잡았어요','Doubled the quotient');
      }
    }
    /* ---------- 분수 ---------- */
    if(kind==='frac'){
      var ft=frToks(toks), fs=ft.fs, op=ft.op;
      if(fs.length===2){
        var n1=fs[0].n, d1=fs[0].d, n2=fs[1].n, d2=fs[1].d;
        if(op==='+'||op==='−'){
          var N=(op==='+')?(n1+n2):(n1-n2), D=(op==='+')?(d1+d2):(d1-d2);
          if(D>0 && N>0) afd(N,D, op==='+'?'분모끼리 그대로 더했어요 — 분모가 다르면 먼저 통분해야 해요!':'분모끼리 그대로 뺐어요 — 분모가 다르면 먼저 통분해야 해요!',
                              op==='+'?'Added the denominators straight — use a common denominator first!':'Subtracted the denominators straight — use a common denominator first!');
          if(N>0 && d1!==d2){
            afd(N,d1,'분자만 계산하고 분모는 한쪽 것을 그대로 썼어요','Used only one denominator');
            afd(N,d2,'분자만 계산하고 분모는 한쪽 것을 그대로 썼어요','Used only one denominator');
          }
          var l=lcm(d1,d2);
          if(d1!==d2 && N>0) afd(N,l,'분모만 통분하고 분자에 같은 수를 곱하지 않았어요','Changed the denominator but did not scale the numerators');
          if(d1!==d2){
            var x1=n1*(l/d1), x2=n2*(l/d2);
            afd((op==='+')?(x1+n2):(x1-n2), l, '두 번째 분수의 분자에 곱할 수를 빠뜨렸어요','Forgot to scale the second numerator');
            afd((op==='+')?(n1+x2):(n1-x2), l, '첫 번째 분수의 분자에 곱할 수를 빠뜨렸어요','Forgot to scale the first numerator');
          }
          afd(p.ans.n+1,p.ans.d,'분자를 하나 잘못 셌어요','Mis-counted the numerator by 1');
          afd(p.ans.n-1,p.ans.d,'분자를 하나 잘못 셌어요','Mis-counted the numerator by 1');
        }
        if(op==='×'){
          afd(n1+n2,d1+d2,'곱해야 하는데 분자끼리·분모끼리 그대로 더했어요','Added across instead of multiplying');
          afd(n1*n2,d1+d2,'분자는 곱했는데 분모는 더했어요','Multiplied the numerators but added the denominators');
          afd(n1+n2,d1*d2,'분자는 더했는데 분모는 곱했어요','Added the numerators but multiplied the denominators');
          afd(n1*d2,d1*n2,'곱해야 할 것을 뒤집어서 나눗셈처럼 계산했어요','Flipped it and divided instead of multiplying');
        }
        if(op==='÷'){
          afd(n1*n2,d1*d2,'뒤 분수를 뒤집지 않고 그냥 곱했어요','Multiplied without flipping the second fraction');
          afd(d1*d2,n1*n2,'앞 분수까지 뒤집어 버렸어요','Flipped both fractions');
          afd(d1*n2,n1*d2,'분자와 분모를 거꾸로 썼어요','Flipped numerator and denominator');
        }
      }
      afd(p.ans.n+1,p.ans.d,'분자를 하나 잘못 셌어요','Mis-counted the numerator by 1');
      afd(p.ans.d,p.ans.n,'분자와 분모를 거꾸로 썼어요','Flipped numerator and denominator');
      afd(p.ans.n,p.ans.d+1,'분모를 하나 잘못 셌어요','Mis-counted the denominator by 1');
    }
    /* ---------- 소수 ---------- */
    if(kind==='dec'){
      var ar=parseArith(toks);
      if(ar.ops[0]==='×' && (ar.nums[1]===10||ar.nums[1]===100)) add(ar.nums[0],1,'소수점을 오른쪽으로 옮기지 않았어요 (그대로 뒀어요)','Left the decimal point where it was');
      add(A*10,1,'소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)','Moved the decimal point one place too far right (×10)');
      add(A/10,1,'소수점을 왼쪽으로 한 자리 옮겼어요 (÷10)','Moved the decimal point one place left (÷10)');
      if(p.ans.d>=100){
        add(A*100,1,'소수점을 오른쪽으로 두 자리 더 옮겼어요 (×100)','Moved the decimal point two places too far right (×100)');
        add(A/100,1,'소수점을 왼쪽으로 두 자리 옮겼어요 (÷100)','Moved the decimal point two places left (÷100)');
      }
      add(A+0.1,1,'소수 첫째 자리끼리 맞추지 않고 하나 더했어요','Miscounted the tenths place by 1');
      add(A-0.1,1,'소수 첫째 자리끼리 맞추지 않고 하나 덜 더했어요','Miscounted the tenths place by 1');
      add(A+1,1,'소수점 자리를 맞추지 않고 일의 자리를 하나 더했어요','Miscounted the ones place by 1');
      add(A-1,1,'소수점 자리를 맞추지 않고 일의 자리를 하나 덜 더했어요','Miscounted the ones place by 1');
    }
    /* ---------- 수 규칙 ---------- */
    if(kind==='pat'){
      var ar=parseArith(toks), a=ar.nums;
      if(a.length>=2){
        var last=a[a.length-1], prev=a[a.length-2], step=last-prev;
        if(step!==0) add(last-step,1,'규칙의 부호를 반대로 적용했어요 ('+(step>0?'더해야 할 차이를 뺐어요':'빼야 할 차이를 더했어요')+')','Applied the rule in the wrong direction');
        add(last,1,'마지막 수를 그대로 썼어요 — 규칙을 한 번 더 적용해야 해요','Repeated the last number instead of applying the rule');
        if(step>0){
          add(A+step,1,'차이를 한 번 더 더했어요','Added the step one extra time');
          if(A-step>0) add(A-step,1,'차이를 덜 더했어요','Added one step too few');
        }
        if(a.length>=3 && prev!==0 && a[0]!==0){
          var r1=a[1]/a[0], r2=last/prev;
          if(Math.abs(r1-r2)<1e-9 && r1>1){
            add(A*r1,1,'규칙을 한 번 더 곱했어요','Multiplied one extra time');
            add(last+r1,1,'곱해야 할 규칙을 더하기로 착각했어요','Added instead of multiplying');
          }
        }
        add(A+1,1,'차이를 1로 잘못 봤어요','Misread the step as 1');
      }
    }
    /* ---------- 도형·측정 ---------- */
    if(kind==='shape'){
      var a=ns||[];
      if(a.length===1){
        var s=a[0];
        if(closeEnough(A,s*s)){ add(4*s,1,'넓이를 구해야 하는데 둘레 공식(한 변×4)을 썼어요','Used the perimeter formula instead of area'); add(s*2,1,'한 변×4 대신 한 변×2로 계산했어요','Used side×2 instead of side×4'); }
        if(closeEnough(A,4*s)){ add(s*s,1,'둘레를 구해야 하는데 넓이 공식(한 변×한 변)을 썼어요','Used the area formula instead of perimeter'); add(s*2,1,'한 변×4 대신 한 변×2로 계산했어요','Used side×2 instead of side×4'); }
        if(closeEnough(A,6*s*s)){ add(s*s*s,1,'겉넓이를 구해야 하는데 부피 공식(한 모서리³)을 썼어요','Used the volume formula instead of surface area'); add(s*s*4,1,'6면 중 4면만 더했어요','Added only 4 of the 6 faces'); }
        if(closeEnough(A,s*s*s)){ add(6*s*s,1,'부피를 구해야 하는데 겉넓이 공식(한 면×6)을 썼어요','Used the surface-area formula instead of volume'); }
        if(closeEnough(A,180*(s-2))){ add(180*s,1,'180×n 공식을 썼어요 ((n−2)×180이 맞아요)','Used 180×n instead of (n−2)×180'); add(180*(s-3),1,'(n−2) 대신 (n−3)으로 계산했어요','Subtracted 3 instead of 2'); }
      }
      if(a.length===2){
        var x=a[0], y=a[1];
        if(closeEnough(A,2*(x+y))) add(x*y,1,'둘레를 구해야 하는데 넓이 공식(가로×세로)을 썼어요','Used the area formula instead of perimeter');
        if(closeEnough(A,x*y) && !closeEnough(x*y,2*(x+y))) add(2*(x+y),1,'넓이를 구해야 하는데 둘레 공식((가로+세로)×2)을 썼어요','Used the perimeter formula instead of area');
        if(closeEnough(A,x*y/2)) add(x*y,1,'삼각형 넓이에서 ÷2를 빠뜨렸어요','Forgot the ÷2 in the triangle area formula');
        if(closeEnough(A,x*y) && x*y!==x*y/2) add(x*y/2,1,'÷2를 한 번 더 했어요 (평행사변형은 ÷2가 없어요)','Divided by 2 an extra time (a parallelogram has no ÷2)');
        if(closeEnough(A,180-x-y) && x<180 && y<180) add(x+y,1,'180°에서 빼지 않고 두 각을 더했어요','Added the two angles instead of subtracting from 180°');
        if(x>=2&&x<=9&&y>=10&&closeEnough(A,x*100+y)) add(x*10+y,1,'1m=100cm인데 ×10으로 계산했어요','Used ×10 instead of ×100 for m→cm');
      }
      if(a.length===3){
        var q1=a[0], q2=a[1], q3=a[2];
        if(closeEnough(A,2*(q1*q2+q2*q3+q3*q1))){
          add(q1*q2*q3,1,'겉넓이를 구해야 하는데 부피 공식을 썼어요','Used the volume formula instead of surface area');
          add(A/2,1,'2를 곱하지 않았어요 (같은 면이 한 쌍씩 있어요)','Forgot to double the faces');
        }
        if(closeEnough(A,q1*q2*q3)) add(2*(q1*q2+q2*q3+q3*q1),1,'부피를 구해야 하는데 겉넓이 공식을 썼어요','Used the surface-area formula instead of volume');
      }
      add(A*2,1,'×2를 한 번 더 했거나 ÷2를 빠뜨렸어요','Doubled once more or missed a ÷2 in the formula');
      add(A/2,1,'÷2를 한 번 더 했거나 ×2를 빠뜨렸어요','Halved once more or missed a ×2 in the formula');
      add(A+10,1,'계산에서 십의 자리를 하나 더했어요','Added one ten by mistake');
      add(A-10,1,'계산에서 십의 자리를 하나 덜 했어요','Missed one ten by mistake');
      add(A+100,1,'단위를 바꾸거나 자리값(100)을 하나 더했어요','Added one hundred by mistake');
      add(A-100,1,'단위를 바꾸거나 자리값(100)을 하나 덜 했어요','Missed one hundred by mistake');
      add(A-1,1,'계산을 조금 잘못했어요 — 공식에 다시 넣어 보세요','Small slip — plug the numbers back in');
    }
    /* ---------- 비와 비율 ---------- */
    if(kind==='ratio'){
      var a=ns||[];
      if(A>0 && A<100) add(100-A,1,'100%에서 빼서 반대쪽(나머지)을 구했어요','Found the complement (100% − answer) instead of the part asked for');
      if(a.length>=2){
        var x=a[0], y=a[1];
        if(Math.abs(A - x*(100-y)/100) < 1e-6){
          add(x*y/100,1,'할인 후 가격이 아니라 할인액(빼야 할 돈)을 그대로 썼어요','Wrote the discount amount instead of the sale price');
          add(x,1,'할인하기 전 원래 가격을 그대로 썼어요','Used the original price before the discount');
        }
        if(Math.abs(A - x*(100+y)/100) < 1e-6) add(x*y/100,1,'판매가가 아니라 이익금만 구했어요','Wrote only the profit instead of the selling price');
        if(x!==y) add(x+y,1,'비의 두 항을 그냥 더했어요','Added the two terms of the ratio');
      }
      add(A*10,1,'백분율로 바꿀 때 ×100을 빠뜨려 10배가 작아요','Missed a ×100 when converting to a percent');
      add(A/10,1,'백분율로 바꿀 때 소수점을 한 자리 더 옮겼어요','Moved the decimal point one place too far in the percent');
      add(A-1,1,'마지막 계산에서 1만큼 실수했어요','Off by 1 at the last step');
    }
    /* ---------- 방정식 기초 ---------- */
    if(kind==='eq'){
      var N=[], seq=[];
      for(i=0;i<toks.length;i++){
        var t=toks[i];
        if(t.k==='s' && t.v==='□') seq.push('B');
        else if(t.k==='n'){ N.push(parseFloat(t.v)); seq.push('#'); }
        else if(t.k==='s') seq.push(t.v==='-'?'−':t.v);
      }
      var sig=seq.join(' ');
      if(sig==='B + # = #' || sig==='# + B = #')
        add(N[0]+N[1],1,'빼야 할 것을 더했어요 (덧셈의 반대는 뺄셈)','Added instead of subtracting (the inverse of + is −)');
      if(sig==='# − B = #')
        add(N[0]+N[1],1,'□를 빼는 대신 더했어요 (큰 수에서 작은 수를 빼야 해요)','Added instead of subtracting the smaller number');
      if(sig==='B − # = #'){
        add(Math.abs(N[1]-N[0]),1,'더해야 할 것을 뺐어요 (뺄셈의 반대는 덧셈)','Subtracted instead of adding (the inverse of − is +)');
      }
      if(sig==='B × # = #' || sig==='# × B = #'){
        add(N[0]*N[1],1,'나눠야 할 것을 곱했어요 (곱셈의 반대는 나눗셈)','Multiplied instead of dividing (the inverse of × is ÷)');
        add(N[0]+N[1],1,'나눠야 할 것을 더했어요 (곱셈의 반대는 나눗셈)','Added instead of dividing');
        add(Math.abs(N[1]-N[0]),1,'나눠야 할 것을 뺐어요 (곱셈의 반대는 나눗셈)','Subtracted instead of dividing');
      }
      if(sig==='# ÷ B = #'){
        add(N[0]*N[1],1,'나눠야 할 것을 곱했어요 (나눗셈의 반대는 곱셈)','Multiplied instead of dividing');
        add(N[0]+N[1],1,'나눠야 할 것을 더했어요 (나눗셈의 반대는 곱셈)','Added instead of dividing');
        add(Math.abs(N[0]-N[1]),1,'나눠야 할 것을 뺐어요 (나눗셈의 반대는 곱셈)','Subtracted instead of dividing');
      }
      if(sig==='B ÷ # = #'){
        add(N[1]+N[0],1,'곱해야 할 것을 더했어요 (나눗셈의 반대는 곱셈)','Added instead of multiplying');
        add(Math.abs(N[1]-N[0]),1,'곱해야 할 것을 뺐어요 (나눗셈의 반대는 곱셈)','Subtracted instead of multiplying');
      }
      if(sig==='# × B + # = #' || sig==='# × B − # = #'){
        var qa=N[0], qc=N[1], qd=N[2];
        if(sig.indexOf('+')>=0) add(qd-qa*qc,1,'+'+qc+' 되돌리기 전에 '+qd+'에서 '+qa+'×'+qc+'의 값('+(qa*qc)+')부터 뺐어요','Subtracted '+qa+'×'+qc+' before undoing +'+qc);
        else add(qd+qa*qc,1,'−'+qc+' 되돌리기 전에 '+qd+'에 '+qa+'×'+qc+'의 값('+(qa*qc)+')부터 더했어요','Added '+qa+'×'+qc+' before undoing −'+qc);
      }
      if(sig==='( B + # ) × # = #' || sig==='( B − # ) × # = #'){
        var qa2=N[0], qb2=N[1], qd2=N[2];
        add(qd2/(qa2+qb2),1,'괄호를 한 덩어리로 보지 않고 '+qd2+'÷('+qa2+'+'+qb2+')로 나눴어요','Divided by the sum of the bracket numbers instead of the multiplier');
      }
      if(sig==='B ÷ # − # = #'){
        add(N[2]+N[1],1,'□÷'+N[0]+' 의 값에서 멈췄어요 (×'+N[0]+' 곱하기를 빠뜨렸어요)','Stopped after □÷'+N[0]+' (forgot the ×'+N[0]+')');
      }
      add(A+1,1,'□의 값을 하나 잘못 셌어요 — 거꾸로 계산해 확인해요','Off by 1 — check by working backwards');
      add(A-1,1,'□의 값을 하나 잘못 셌어요 — 거꾸로 계산해 확인해요','Off by 1 — check by working backwards');
    }
    /* ---------- 생활 응용(문장제) ---------- */
    if(kind==='app'){
      var a=ns||[];
      if(a.length>=2 && Math.abs(A - a[0]*(100-a[1])/100) < 1e-6){
        add(a[0]*a[1]/100,1,'할인 후 가격이 아니라 할인액만 구했어요','Wrote the discount amount instead of the sale price');
        add(a[0],1,'할인하기 전 가격을 그대로 썼어요','Used the price before the discount');
      }
      add(A*2,1,'×2를 한 번 더 했거나 ÷2를 빠뜨렸어요','Doubled once more or missed a ÷2');
      add(A/2,1,'÷2를 한 번 더 했거나 ×2를 빠뜨렸어요','Halved once more or missed a ×2');
      add(A-10,1,'단위를 바꾸거나 계산할 때 십의 자리를 잘못했어요','Slipped by one ten in the unit change or calculation');
      add(A+10,1,'단위를 바꾸거나 계산할 때 십의 자리를 잘못했어요','Slipped by one ten in the unit change or calculation');
      add(A-100,1,'단위를 바꾸거나 계산할 때 백의 자리를 잘못했어요','Slipped by one hundred in the unit change or calculation');
      add(A+100,1,'단위를 바꾸거나 계산할 때 백의 자리를 잘못했어요','Slipped by one hundred in the unit change or calculation');
      for(i=0;i<a.length;i++) if(a[i]!==A) add(a[i],1,'문제에 주어진 수를 그대로 답으로 썼어요 — 구하는 것을 다시 확인해요','Used a given number instead of the quantity asked for');
      add(A-1,1,'마지막 계산에서 1만큼 실수했어요 — 문제의 수를 다시 확인해요','Off by 1 at the last step — recheck the numbers');
    }
    /* ---------- 괄호 계산(전체 랜덤) ---------- */
    if(kind==='paren'){
      var inB=false, seenB=false, inN=[], outN=[], inOp='', outOp='';
      for(i=0;i<toks.length;i++){
        var t=toks[i];
        if(t.k==='s' && t.v==='('){ inB=true; seenB=true; continue; }
        if(t.k==='s' && t.v===')'){ inB=false; continue; }
        if(t.k==='s' && '+-−×÷'.indexOf(t.v)>=0){ if(inB) inOp=(t.v==='-'?'−':t.v); else outOp=(t.v==='-'?'−':t.v); }
        if(t.k==='n'){ if(inB) inN.push(parseFloat(t.v)); else outN.push(parseFloat(t.v)); }
      }
      if(inN.length===2 && outN.length===1){
        var a1=inN[0], b1=inN[1], c1=outN[0];
        var pre=(outOp==='×')?'괄호를 무시하고 곱셈을 먼저 했어요':'괄호를 무시하고 나눗셈을 먼저 했어요';
        var preEn=(outOp==='×')?'Ignored the brackets and multiplied first':'Ignored the brackets and divided first';
        if(outOp==='×'){
          if(inOp==='+'){ add(a1+b1*c1,1,pre,preEn); add(c1*a1+b1,1,pre,preEn); add(c1*b1+a1,1,pre,preEn); }
          else { add(c1*a1-b1,1,pre,preEn); add(c1*b1-a1,1,pre,preEn); }
        } else {
          if(inOp==='+'){ add(a1+b1/c1,1,pre,preEn); add(a1/c1+b1,1,pre,preEn); }
          else { add(a1-b1/c1,1,pre,preEn); add(a1/c1-b1,1,pre,preEn); }
        }
      }
      add(A-1,1,'괄호 안을 계산한 뒤 한 번 더 계산하다 1만큼 실수했어요','Off by 1 after the bracket step');
    }
    /* ---------- 공통 예비 후보 ---------- */
    add(A+1,1,'계산을 하나 잘못했어요 (정답과 1 차이)','Off by 1 — check your calculation');
    add(A-1,1,'계산을 하나 잘못했어요 (정답과 1 차이)','Off by 1 — check your calculation');
    add(A+10,1,'받아올림·받아내림을 빠뜨렸거나 자리값을 잘못 맞췄어요','Missed a carry/borrow or misaligned a place value');
    add(A-10,1,'받아올림·받아내림을 빠뜨렸거나 자리값을 잘못 맞췄어요','Missed a carry/borrow or misaligned a place value');
    if(!p.frac) add(A*10,1,'소수점(10배)을 잘못 옮겼어요','Moved the decimal point by a factor of 10');
    return C.out;
  }

  function diagnosePick(kind, p, pick, cands){
    var P=pick.n/pick.d, A=p.ans.n/p.ans.d, i, isDec=!!p.ans.dec;
    if(cands){
      for(i=0;i<cands.length;i++){
        var c=cands[i];
        if(isDec ? (Math.abs(c.v-P)<1e-9) : (Math.abs(c.v-P)<1e-7)) return { ko:c.ko, en:c.en };
      }
    }
    var toks=p.tokens||[];
    if(p.frac){
      if(pick.n===p.ans.d && pick.d===p.ans.n) return mis('분자와 분모를 거꾸로 썼어요','Flipped numerator and denominator');
      if(pick.d===p.ans.d && Math.abs(pick.n-p.ans.n)<=2) return mis('분자를 하나 잘못 셌어요','Mis-counted the numerator by 1');
      if(pick.n===p.ans.n && Math.abs(pick.d-p.ans.d)<=2) return mis('분모를 하나 잘못 셌어요','Mis-counted the denominator by 1');
      var ft=frToks(toks);
      if(ft.fs.length===2){
        var n1=ft.fs[0].n,d1=ft.fs[0].d,n2=ft.fs[1].n,d2=ft.fs[1].d;
        if(ft.op==='×' && closeEnough(P,(n1+n2)/(d1+d2))) return mis('곱해야 하는데 분자끼리·분모끼리 그대로 더했어요','Added across instead of multiplying');
        if(ft.op==='÷' && closeEnough(P,(n1*n2)/(d1*d2))) return mis('뒤 분수를 뒤집지 않고 그냥 곱했어요','Multiplied without flipping the second fraction');
      }
      return mis('통분·약분 과정에서 실수했어요 — 다시 계산해 보세요','Slip in finding the common denominator or simplifying');
    }
    if(isDec){
      if(closeEnough(P,A*10,1e-9)) return mis('소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)','Moved the decimal point one place too far right (×10)');
      if(closeEnough(P,A/10,1e-9)) return mis('소수점을 왼쪽으로 한 자리 옮겼어요 (÷10)','Moved the decimal point one place left (÷10)');
      if(closeEnough(P,A*100,1e-9)) return mis('소수점을 오른쪽으로 두 자리 더 옮겼어요 (×100)','Moved the decimal point two places too far right (×100)');
      if(closeEnough(P,A/100,1e-9)) return mis('소수점을 왼쪽으로 두 자리 옮겼어요 (÷100)','Moved the decimal point two places left (÷100)');
      if(closeEnough(P,A+0.1,1e-9) || closeEnough(P,A-0.1,1e-9)) return mis('소수 첫째 자리끼리 맞추지 않고 하나 잘못했어요','Miscounted the tenths place by 1');
      if(closeEnough(P,A+1,1e-9) || closeEnough(P,A-1,1e-9)) return mis('소수점 자리를 맞추지 않고 일의 자리를 하나 잘못했어요','Miscounted the ones place by 1');
      return mis('소수점 위치나 받아올림을 잘못했어요 — 자리값을 맞춰 다시 계산해 보세요','Misplaced the decimal point or missed a carry');
    }
    if(kind==='add' || kind==='sub' || kind==='mix'){
      if(closeEnough(P,A+10)) return mis(kind==='add'?'십의 자리를 하나 더 세었어요':'받아내림(10을 빌려오기)을 하지 않았어요','Missed a borrow of 10');
      if(closeEnough(P,A-10)) return mis('받아올림한 10을 더하지 않았어요 (받아올림 누락)','Forgot to add the carry of 10');
      if(closeEnough(P,A+100)) return mis('백의 자리에서 받아내림하지 않았어요','Missed a borrow of 100');
      if(closeEnough(P,A-100)) return mis('백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry');
    }
    if(kind==='mul' || kind==='div' || kind==='mdiv'){
      if(closeEnough(P,A+1) || closeEnough(P,A-1)) return mis('곱셈구구를 한 칸 옆으로 봤어요','Off by one in the times table');
    }
    if(closeEnough(P,A+10) || closeEnough(P,A-10)) return mis('받아올림·받아내림을 빠뜨렸거나 자리값을 잘못 맞췄어요','Missed a carry or borrow');
    if(closeEnough(P,A*2) || closeEnough(P,A/2)) return mis('×2·÷2를 빠뜨렸거나 한 번 더 했어요','Missed a ×2 or ÷2 (or did it twice)');
    if(closeEnough(P,A*10) || closeEnough(P,A/10)) return mis('소수점(10배)을 잘못 옮겼어요','Moved the decimal point by a factor of 10');
    if(flipDigits(A)===Math.round(P)) return mis('답의 숫자 순서를 바꿔 썼어요','Wrote the digits in the wrong order');
    if(Math.abs(P-A)===1) return mis('계산을 하나 잘못했어요 (정답과 1 차이)','Off by 1 — check your calculation');
    if(kind==='eq') return mis('□를 구할 때 반대 연산(덧↔뺄, 곱↔나눗)을 하거나 거꾸로 계산하는 순서를 잊었어요','Used the wrong inverse operation or order for □');
    if(kind==='paren') return mis('괄호 안을 먼저 계산하지 않고 바깥 연산부터 했어요','Did the operation outside the brackets first');
    if(kind==='shape') return mis('공식(둘레·넓이·부피)을 바꿔 썼거나 단위를 잘못 바꿨어요','Used the wrong formula or unit conversion');
    if(kind==='ratio') return mis('비의 양쪽에 같은 수를 곱해야 하는데(또는 백분율로 바꿀 때) 한쪽만 바꿨어요','Scaled only one side of the ratio');
    if(kind==='app') return mis('문제의 조건에서 어떤 수를 더하거나 뺄지 잘못 골랐어요 — 구하는 것을 다시 확인해요','Picked the wrong quantity from the word problem');
    return mis('정답과 헷갈리는 값을 골랐어요 — 다시 계산해 보세요','Picked a value close to the answer — recalculate');
  }
