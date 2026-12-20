/* ================================================================
   문제 생성기 — v45 (14 종류 × 4 난이도 + 한 줄 해설)
   · 연산 7종: 덧셈·뺄셈·덧뺄셈·곱셈·나눗셈·곱나눗셈·분수
   · 영역 6종: 소수·수 규칙·도형/측정·비와 비율·방정식 기초·생활 응용
   · 전체 랜덤: 난이도에 맞춰 13종을 골고루 섞는다
   · 난이도: low(쉬움) · mid(보통) · high(어려움) · chal(도전·심화)
   · 모든 문제에 한 줄 핵심 해설(why: ko/en)이 함께 나온다
     → 오답 순간 HUD 카드와 오답 복습 목록에 그대로 보인다
   ================================================================ */
var PG=(function(){
  function ri(a,b){ if(b<a) b=a; return a+Math.floor(Math.random()*(b-a+1)); }
  function pick(a){ return a[Math.floor(Math.random()*a.length)]; }
  function gcd(a,b){ a=Math.abs(a); b=Math.abs(b); while(b){ var t=a%b; a=b; b=t; } return a||1; }
  function lcm(a,b){ return a/gcd(a,b)*b; }
  function rat(n,d){ d=(d==null?1:d); if(d<0){ n=-n; d=-d; } var g=gcd(n,d)||1; return { n:n/g, d:d/g }; }
  function W(ko,en){ return { ko:ko, en:en }; }
  function fmtDec(n,d){
    if(d===1) return String(n);
    var dp=d===10?1:(d===100?2:(d===1000?3:0));
    var neg=n<0; if(neg) n=-n;
    var ip=Math.floor(n/d), fr=n%d;
    if(!dp) return (neg?'-':'')+ip;
    var fs=String(fr); while(fs.length<dp) fs='0'+fs;
    var s=ip+'.'+fs;
    s=s.replace(/0+$/,''); if(s.charAt(s.length-1)==='.') s=s.slice(0,-1);
    return (neg?'-':'')+s;
  }
  function decVal(n,d){ return { n:n, d:d, dec:true }; }
  function rs(r){ return r.d===1?String(r.n):(r.n+'/'+r.d); }

  /* label = 칩·요약·기록에 보이는 표시용 기호, name/en = 화면 낭독용 이름
     labelKo/labelEn 이 있으면 언어에 따라 짧은 칩 글자를 바꾼다 */
  var KINDS=[
    { id:'add',  label:'+',   name:'덧셈',          en:'Addition' },
    { id:'sub',  label:'−',   name:'뺄셈',          en:'Subtraction' },
    { id:'mix',  label:'+ −', name:'덧뺄셈 랜덤',   en:'Add & subtract mix' },
    { id:'mul',  label:'×',   name:'곱셈',          en:'Multiplication' },
    { id:'div',  label:'÷',   name:'나눗셈',        en:'Division' },
    { id:'mdiv', label:'× ÷', name:'곱나눗셈 랜덤', en:'Multiply & divide mix' },
    { id:'frac', label:'a/b', name:'분수',          en:'Fractions' },
    { id:'dec',  label:'소수', labelKo:'소수', labelEn:'Dec',    name:'소수',         en:'Decimals' },
    { id:'pat',  label:'규칙', labelKo:'규칙', labelEn:'Rule',   name:'수 규칙',      en:'Number patterns' },
    { id:'shape',label:'도형', labelKo:'도형', labelEn:'Shape',  name:'도형·측정',    en:'Shapes & measurement' },
    { id:'ratio',label:'비율', labelKo:'비율', labelEn:'Ratio',  name:'비와 비율',    en:'Ratio & percent' },
    { id:'eq',   label:'□',   labelKo:'□',   labelEn:'□',       name:'방정식 기초',  en:'Basic equations' },
    { id:'app',  label:'응용', labelKo:'응용', labelEn:'Word',   name:'생활 응용',    en:'Word problems' },
    { id:'all',  label:'ALL', name:'전체 랜덤',     en:'All mixed' }
  ];
  var LEVELS=[
    { id:'low',    label:'Easy' },
    { id:'mid',    label:'Normal' },
    { id:'high',   label:'Hard' },
    { id:'chal',   label:'Challenge' }
  ];
  var LVI={ low:1, mid:2, high:3, chal:4 };

  function T(v){ return { k:'n', v:v }; }
  function FR(n,d){ return { k:'f', n:n, d:d }; }
  function O(v){ return { k:'s', v:v }; }
  function WT(ko,en){ return { k:'w', ko:ko, en:en }; }
  function DT(n,d){ return { k:'n', v:fmtDec(n,d) }; }
  function R(tokens,val,nums,why,wrongs){ var o={ tokens:tokens, ans:rat(val,1), nums:nums, why:why }; if(wrongs) o.wrongs=wrongs; return o; }
  function RF(tokens,res,nums,why,wrongs){ var o={ tokens:tokens, ans:res, nums:nums, frac:true, why:why }; if(wrongs) o.wrongs=wrongs; return o; }
  function RD(tokens,n,d,nums,why,wrongs){ var o={ tokens:tokens, ans:decVal(n,d), nums:nums, why:why }; if(wrongs) o.wrongs=wrongs; return o; }

  /* ---------- 자리별 계산 해설 도우미 (두 자리 수) ---------- */
  function addTip(a,b){
    var ua=a%10, ub=b%10, s=ua+ub, ta=a-ua, tb=b-ub, res=a+b;
    if(s>=10) return W('일의 자리 '+ua+'+'+ub+'='+s+' → '+(s%10)+' 쓰고 1 올림. 십의 자리 '+ta+'+'+tb+'+10='+(ta+tb+10)+' → '+res+' (받아올림!)',
                       'Ones: '+ua+'+'+ub+'='+s+' → write '+(s%10)+', carry 1. Tens: '+ta+'+'+tb+'+10='+(ta+tb+10)+' → '+res+'.');
    return W('일의 자리 '+ua+'+'+ub+'='+s+', 십의 자리 '+ta+'+'+tb+'='+(ta+tb)+' → '+res+'.',
             'Ones: '+ua+'+'+ub+'='+s+'; tens: '+ta+'+'+tb+'='+(ta+tb)+' → '+res+'.');
  }
  function subTip(a,b){
    var ua=a%10, ub=b%10, res=a-b;
    if(ua<ub) return W('일의 자리 '+ua+'−'+ub+'가 안 되니 십의 자리에서 10을 빌려요: '+(ua+10)+'−'+ub+'='+(ua+10-ub)+' → '+res+' (받아내림!)',
                       'Ones: '+ua+'−'+ub+' needs a borrow → '+(ua+10)+'−'+ub+'='+(ua+10-ub)+' → '+res+'.');
    return W('일의 자리 '+ua+'−'+ub+'='+(ua-ub)+', 십의 자리 '+(a-ua)+'−'+(b-ub)+'='+((a-ua)-(b-ub))+' → '+res+'.',
             'Ones: '+ua+'−'+ub+'='+(ua-ub)+'; tens: '+(a-ua)+'−'+(b-ub)+'='+((a-ua)-(b-ub))+' → '+res+'.');
  }
  function decAddTip(a,b){
    var ua=a%10, ub=b%10, s=ua+ub;
    if(s>=10) return W('소수 첫째 자리 '+ua+'+'+ub+'='+s+' → '+(s%10)+' 쓰고 1 올림. '+fmtDec(a,10)+'+'+fmtDec(b,10)+'='+fmtDec(a+b,10)+' (받아올림!)',
                       'Tenths: '+ua+'+'+ub+'='+s+' → carry 1. '+fmtDec(a,10)+'+'+fmtDec(b,10)+'='+fmtDec(a+b,10)+'.');
    return W('소수점을 맞춰요: 소수 첫째 자리 '+ua+'+'+ub+'='+s+' → '+fmtDec(a+b,10)+'.',
             'Line up the decimal point: '+ua+'+'+ub+'='+s+' → '+fmtDec(a+b,10)+'.');
  }
  function decSubTip(a,b){
    var ua=a%10, ub=b%10;
    if(ua<ub) return W('소수 첫째 자리 '+ua+'−'+ub+'가 안 되니 1을 빌려요(10칸): '+fmtDec(a,10)+'−'+fmtDec(b,10)+'='+fmtDec(a-b,10)+'.',
                       'Tenths: '+ua+'−'+ub+' needs a borrow (10 tenths) → '+fmtDec(a-b,10)+'.');
    return W('소수점을 맞춰요: 소수 첫째 자리 '+ua+'−'+ub+'='+(ua-ub)+' → '+fmtDec(a-b,10)+'.',
             'Line up the decimal point: '+ua+'−'+ub+'='+(ua-ub)+' → '+fmtDec(a-b,10)+'.');
  }

  /* ---------- 덧셈 ---------- */
  function gAdd(lv){
    var a,b,c,res,why,need;
    if(lv===1){
      a=ri(2,9); b=ri(2,9); res=a+b;
      if(res<=10) why=W(a+'+'+b+'은 '+a+'에서 '+b+'칸 더 세면 '+res+'.', 'Count '+b+' more from '+a+' → '+res+'.');
      else { need=10-a; why=W('10 짝: '+a+'+'+need+'=10, 남은 '+(b-need)+'를 더해 '+res+'.', 'Make 10: '+a+'+'+need+'=10, then +'+(b-need)+' → '+res+'.'); }
      return R([T(a),O('+'),T(b)],res,[a,b],why,[res-10,res+1,res-1,res+10]);
    }
    if(lv===2){
      if(Math.random()<0.55){ a=ri(21,78); b=ri(11,Math.max(11,99-a)); res=a+b; return R([T(a),O('+'),T(b)],res,[a,b],addTip(a,b),[res+10,res-10,res-1,res+1]); }
      a=ri(2,9); b=ri(2,9); c=ri(2,9); res=a+b+c;
      if(a+b===10) why=W('10 짝 '+a+'+'+b+'=10이 먼저! 10+'+c+'='+res+'.', '10-pair first: '+a+'+'+b+'=10, then +'+c+'='+res+'.');
      else if(a+c===10) why=W('10 짝 '+a+'+'+c+'=10이 먼저! 10+'+b+'='+res+'.', '10-pair first: '+a+'+'+c+'=10, then +'+b+'='+res+'.');
      else if(b+c===10) why=W('10 짝 '+b+'+'+c+'=10이 먼저! 10+'+a+'='+res+'.', '10-pair first: '+b+'+'+c+'=10, then +'+a+'='+res+'.');
      else why=W(a+'+'+b+'='+(a+b)+', '+(a+b)+'+'+c+'='+res+'. 두 수씩 묶어 더해요.', 'Add in steps: '+a+'+'+b+'='+(a+b)+', then +'+c+'='+res+'.');
      return R([T(a),O('+'),T(b),O('+'),T(c)],res,[a,b,c],why,[res+10,res-1,res+1,res-10]);
    }
    if(lv===3){
      if(Math.random()<0.5){
        a=ri(24,88); b=ri(13,87); c=ri(12,86); res=a+b+c;
        why=(b+c===100)?W('백 짝 '+b+'+'+c+'=100이 먼저! 100+'+a+'='+res+'.', '100-pair first: '+b+'+'+c+'=100, then +'+a+'='+res+'.')
                        :W('두 수씩 묶어 더해요: '+a+'+'+b+'='+(a+b)+', '+(a+b)+'+'+c+'='+res+'.', 'Add in steps: '+a+'+'+b+'='+(a+b)+', +'+c+'='+res+'.');
        return R([T(a),O('+'),T(b),O('+'),T(c)],res,[a,b,c],why,[res+10,res-10,res-1,res+100]);
      }
      a=ri(135,685); b=ri(115,999-a); res=a+b;
      why=W('자리별로(일→십→백) 더하며 받아올림을 챙겨요: '+a+'+'+b+'='+res+'.', 'Add place by place (ones→tens→hundreds) with carries: '+a+'+'+b+'='+res+'.');
      return R([T(a),O('+'),T(b)],res,[a,b],why,[res+100,res-100,res+10,res-1]);
    }
    /* 도전(4): 세 자리 + 세 자리, 또는 세 수(두 자리+두 자리+세 자리) */
    if(Math.random()<0.5){
      a=ri(235,899); b=ri(148,999); res=a+b;
      why=W('자리별로(일→십→백→천) 더하며 받아올림을 챙겨요: '+a+'+'+b+'='+res+'.', 'Add place by place with carries: '+a+'+'+b+'='+res+'.');
      return R([T(a),O('+'),T(b)],res,[a,b],why,[res+100,res-100,res+10,res-1]);
    }
    a=ri(125,685); b=ri(115,499); c=ri(105,399); res=a+b+c;
    why=W('두 수씩 묶어 더해요: '+a+'+'+b+'='+(a+b)+', '+(a+b)+'+'+c+'='+res+'.', 'Group two at a time: '+a+'+'+b+'='+(a+b)+', then +'+c+'='+res+'.');
    return R([T(a),O('+'),T(b),O('+'),T(c)],res,[a,b,c],why,[res+100,res-100,res+10,res-1]);
  }

  /* ---------- 뺄셈 ---------- */
  function gSub(lv){
    var a,b,c,res,why;
    if(lv===1){
      a=ri(4,9); b=ri(1,a-1); res=a-b;
      why=W(a+'에서 '+b+'칸 거꾸로 세면 '+res+'.', 'Count back '+b+' from '+a+' → '+res+'.');
      return R([T(a),O('−'),T(b)],res,[a,b],why,[res+1,res-1,a+b,res+2]);
    }
    if(lv===2){
      if(Math.random()<0.55){ a=ri(35,98); b=ri(12,a-10); res=a-b; return R([T(a),O('−'),T(b)],res,[a,b],subTip(a,b),[res+10,res-10,res+1,res-1]); }
      a=ri(9,15); b=ri(2,5); c=ri(1,Math.max(1,a-b-1)); res=a-b-c;
      why=W('왼쪽부터: '+a+'−'+b+'='+(a-b)+', '+(a-b)+'−'+c+'='+res+'.', 'Left to right: '+a+'−'+b+'='+(a-b)+', then −'+c+'='+res+'.');
      return R([T(a),O('−'),T(b),O('−'),T(c)],res,[a,b,c],why,[res+b,res+1,res-1,res+b+1]);
    }
    if(lv===3){
      if(Math.random()<0.5){
        a=ri(60,98); b=ri(14,40); c=ri(12,Math.max(12,a-b-1)); res=a-b-c;
        why=W('왼쪽부터: '+a+'−'+b+'='+(a-b)+', '+(a-b)+'−'+c+'='+res+'.', 'Left to right: '+a+'−'+b+'='+(a-b)+', then −'+c+'='+res+'.');
        return R([T(a),O('−'),T(b),O('−'),T(c)],res,[a,b,c],why,[res+b,res+10,res-1,res+1]);
      }
      a=ri(320,999); b=ri(115,a-30); res=a-b;
      why=W('받아내림이 있으면 윗자리에서 10을 빌려요: '+a+'−'+b+'='+res+'.', 'Borrow 10 from the next place when needed: '+a+'−'+b+'='+res+'.');
      return R([T(a),O('−'),T(b)],res,[a,b],why,[res+100,res-100,res+10,res-1]);
    }
    /* 도전(4): 네 자리 − 세 자리 / 세 수 빼기 */
    if(Math.random()<0.5){
      a=ri(1235,4999); b=ri(235,1199); res=a-b;
      why=W('자리별로 빼고, 모자라면 윗자리에서 10을 빌려요: '+a+'−'+b+'='+res+'.', 'Subtract place by place, borrowing 10 when needed: '+a+'−'+b+'='+res+'.');
      return R([T(a),O('−'),T(b)],res,[a,b],why,[res+100,res-100,res+1000,res-1]);
    }
    a=ri(240,999); b=ri(45,160); c=ri(25,Math.max(25,a-b-5)); res=a-b-c;
    why=W('두 번 빼기: ('+a+'−'+b+')−'+c+'='+(a-b)+'−'+c+'='+res+'.', 'Subtract twice: ('+a+'−'+b+')−'+c+'='+res+'.');
    return R([T(a),O('−'),T(b),O('−'),T(c)],res,[a,b,c],why,[res+b,res+100,res-1,res+1]);
  }

  /* ---------- 덧뺄셈혼합 ---------- */
  function gMix(lv){
    var a,b,c,res,why;
    if(lv===1){
      a=ri(2,9); b=ri(2,9);
      if(Math.random()<0.5){ res=a+b; why=W('더하기: '+a+'+'+b+'='+res+'.', 'Add: '+a+'+'+b+'='+res+'.'); return R([T(a),O('+'),T(b)],res,[a,b],why,[res-10,res+1,res-1]); }
      if(a<b){ c=a; a=b; b=c; } res=a-b;
      why=W(a+'에서 '+b+'칸 거꾸로 세면 '+res+'.', 'Count back '+b+' from '+a+' → '+res+'.');
      return R([T(a),O('−'),T(b)],res,[a,b],why,[res+1,res-1,a+b]);
    }
    if(lv===2){
      if(Math.random()<0.5){
        a=ri(4,9); b=ri(2,9); c=ri(1,Math.min(9,Math.max(1,a+b-1))); res=a+b-c;
        why=W('왼쪽부터: '+a+'+'+b+'='+(a+b)+', '+(a+b)+'−'+c+'='+res+'.', 'Left to right: '+a+'+'+b+'='+(a+b)+', then −'+c+'='+res+'.');
        return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[res+c,res+1,res-1,res+10]);
      }
      a=ri(7,9); b=ri(1,a-1); c=ri(1,9); res=a-b+c;
      why=W('왼쪽부터: '+a+'−'+b+'='+(a-b)+', '+(a-b)+'+'+c+'='+res+'.', 'Left to right: '+a+'−'+b+'='+(a-b)+', then +'+c+'='+res+'.');
      return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[res-c,res+1,res-1,res+10]);
    }
    if(lv===3){
      if(Math.random()<0.5){
        a=ri(24,88); b=ri(13,78); c=ri(12,Math.max(12,a+b-2)); res=a+b-c;
        why=W('왼쪽부터: '+a+'+'+b+'='+(a+b)+', '+(a+b)+'−'+c+'='+res+'.', 'Left to right: '+a+'+'+b+'='+(a+b)+', then −'+c+'='+res+'.');
        return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[res+c,res+10,res-10,res-1]);
      }
      a=ri(120,320); b=ri(45,a-25); c=ri(24,Math.max(24,a-b-2)); res=a-b+c;
      why=W('왼쪽부터: '+a+'−'+b+'='+(a-b)+', '+(a-b)+'+'+c+'='+res+'.', 'Left to right: '+a+'−'+b+'='+(a-b)+', then +'+c+'='+res+'.');
      return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[res-c,res+10,res-10,res+1]);
    }
    /* 도전(4): 세 자리 섞어 계산 / 괄호 없는 두 단계 큰 수 */
    if(Math.random()<0.5){
      a=ri(145,680); b=ri(48,320); c=ri(36,Math.min(500,a+b-15)); res=a+b-c;
      why=W('왼쪽부터: '+a+'+'+b+'='+(a+b)+', '+(a+b)+'−'+c+'='+res+'.', 'Left to right: '+a+'+'+b+'='+(a+b)+', then −'+c+'='+res+'.');
      return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[res+c,res+100,res-100,res+10]);
    }
    a=ri(420,980); b=ri(125,a-90); c=ri(68,320); res=a-b+c;
    why=W('왼쪽부터: '+a+'−'+b+'='+(a-b)+', '+(a-b)+'+'+c+'='+res+'.', 'Left to right: '+a+'−'+b+'='+(a-b)+', then +'+c+'='+res+'.');
    return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[res-c,res+100,res-100,res+10]);
  }

  /* ---------- 곱셈 ---------- */
  function gMul(lv){
    var a,b,res,ua,ta,tb,ub,why;
    if(lv===1){
      a=ri(2,9); b=ri(2,9); res=a*b;
      why=W('구구단: '+a+'×'+b+'='+res+'. '+a+'씩 '+b+'번 더한 값이에요.', 'Times table: '+a+'×'+b+'='+res+' ('+a+' added '+b+' times).');
      return R([T(a),O('×'),T(b)],res,[a,b],why,[res+a,res-a,res+1,res-1]);
    }
    if(lv===2){
      a=ri(11,29); b=ri(2,9); res=a*b; ua=a%10; ta=a-ua;
      why=W('나눠서 곱해요: '+ta+'×'+b+'='+(ta*b)+', '+ua+'×'+b+'='+(ua*b)+' → '+(ta*b)+'+'+(ua*b)+'='+res+'.', 'Split it: '+ta+'×'+b+'='+(ta*b)+' and '+ua+'×'+b+'='+(ua*b)+' → '+res+'.');
      return R([T(a),O('×'),T(b)],res,[a,b],why,[res+b,res-b,res+10,res-10]);
    }
    if(lv===3){
      a=ri(12,29); b=ri(12,19); res=a*b; tb=b-(b%10); ub=b%10;
      why=W('십의 자리부터: '+a+'×'+tb+'='+(a*tb)+', '+a+'×'+ub+'='+(a*ub)+' → '+(a*tb)+'+'+(a*ub)+'='+res+'.', 'Split the bigger number: '+a+'×'+tb+'='+(a*tb)+' + '+a+'×'+ub+'='+(a*ub)+' → '+res+'.');
      return R([T(a),O('×'),T(b)],res,[a,b],why,[a*(b+1),a*(b-1),res+10,res-10]);
    }
    /* 도전(4): 세 자리 × 한 자리 / 두 자리 × 두 자리(큰 수) */
    if(Math.random()<0.5){
      a=ri(112,489); b=ri(3,9); res=a*b; ta=a-(a%10); ua=a%10;
      why=W('백·십·일을 나눠 곱해요: '+ta+'×'+b+'='+(ta*b)+', '+ua+'×'+b+'='+(ua*b)+' → '+(ta*b)+'+'+(ua*b)+'='+res+'.', 'Multiply by place: '+ta+'×'+b+'='+(ta*b)+' + '+ua+'×'+b+'='+(ua*b)+' → '+res+'.');
      return R([T(a),O('×'),T(b)],res,[a,b],why,[res+b,res-b,res+100,res-100]);
    }
    a=ri(23,49); b=ri(21,49); res=a*b; tb=b-(b%10); ub=b%10;
    why=W('나눠 곱하기: '+a+'×'+tb+'='+(a*tb)+', '+a+'×'+ub+'='+(a*ub)+' → '+(a*tb)+'+'+(a*ub)+'='+res+'.', 'Split: '+a+'×'+tb+'='+(a*tb)+' + '+a+'×'+ub+'='+(a*ub)+' → '+res+'.');
    return R([T(a),O('×'),T(b)],res,[a,b],why,[a*(b+1),a*(b-1),res+100,res-100]);
  }

  /* ---------- 나눗셈 ---------- */
  function gDiv(lv){
    var a,b,q,why;
    if(lv===1){
      b=ri(2,4); q=ri(2,Math.max(2,Math.floor(9/b))); a=b*q;
      if(a>9){ b=2; q=2; a=4; }
      why=W('곱셈구구로: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.', 'Use the times table: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.');
      return R([T(a),O('÷'),T(b)],q,[a,b],why,[q+1,q-1,a-b,q*2]);
    }
    if(lv===2){
      b=ri(3,9); q=ri(3,Math.max(3,Math.floor(99/b))); a=b*q;
      if(a<20){ q=ri(7,Math.max(7,Math.floor(99/b))); a=b*q; }
      why=W('곱셈으로 확인: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.', 'Check by multiplying: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.');
      return R([T(a),O('÷'),T(b)],q,[a,b],why,[q+1,q-1,q+2,a-b]);
    }
    if(lv===3){
      b=ri(12,29); q=ri(5,Math.max(5,Math.floor(999/b))); a=b*q;
      if(a<100){ b=12; q=9; a=108; }
      why=W('곱셈으로 확인: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.', 'Check by multiplying: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.');
      return R([T(a),O('÷'),T(b)],q,[a,b],why,[q+1,q-1,q+10,a-b]);
    }
    /* 도전(4): 세 자리 ÷ 두 자리 (몫 11 이상) */
    b=ri(12,24); q=ri(11,Math.max(11,Math.floor(999/b))); a=b*q;
    if(a<120){ b=12; q=11; a=132; }
    why=W('어림으로 몫을 잡고 곱셈으로 확인: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.', 'Estimate the quotient, then check: '+b+'×'+q+'='+a+' → '+a+'÷'+b+'='+q+'.');
    return R([T(a),O('÷'),T(b)],q,[a,b],why,[q+1,q-1,q+10,q-10]);
  }

  /* ---------- 곱나눗셈혼합 ---------- */
  function gMDiv(lv){ return (Math.random()<0.5 ? gMul : gDiv)(lv); }

  /* ---------- 괄호 문제 (전체 랜덤 '고'·'도전' 전용) ---------- */
  function gParen(lv){
    var big=(lv===4), d=(big?ri(12,45):ri(2,9))*10, a, b, c, i, cands=[], form=ri(1,5);
    if(form===1 || form===2){
      a=big?ri(20,d-20):ri(2,d-2); b=d-a; c=big?ri(3,9):ri(2,9);
      if(form===1) return R([O('('),T(a),O('+'),T(b),O(')'),O('×'),T(c)],d*c,[a,b,c],
        W('괄호 먼저: ('+a+'+'+b+')='+d+', '+d+'×'+c+'='+(d*c)+'.','Brackets first: ('+a+'+'+b+')='+d+', then ×'+c+'='+(d*c)+'.'),
        [(d*c)+c,(d*c)-c,d+c]);
      return R([T(c),O('×'),O('('),T(a),O('+'),T(b),O(')')],d*c,[c,a,b],
        W('괄호 먼저: ('+a+'+'+b+')='+d+', '+c+'×'+d+'='+(d*c)+'.','Brackets first: ('+a+'+'+b+')='+d+', then '+c+'×'+d+'='+(d*c)+'.'),
        [(d*c)+d,(d*c)-d,c+d]);
    }
    if(form===3 || form===4){
      b=big?ri(60,260):ri(10,60); a=b+d;
      if(form===4){ c=big?ri(3,9):ri(2,9); return R([T(c),O('×'),O('('),T(a),O('−'),T(b),O(')')],d*c,[c,a,b],
        W('괄호 먼저: ('+a+'−'+b+')='+d+', '+c+'×'+d+'='+(d*c)+'.','Brackets first: ('+a+'−'+b+')='+d+', then '+c+'×'+d+'='+(d*c)+'.'),
        [(d*c)+d,(d*c)-d,c+d]); }
      for(i=2;i<=9;i++) if(d%i===0) cands.push(i);
      c=pick(cands);
      return R([O('('),T(a),O('−'),T(b),O(')'),O('÷'),T(c)],d/c,[a,b,c],
        W('괄호 먼저: ('+a+'−'+b+')='+d+', '+d+'÷'+c+'='+(d/c)+'.','Brackets first: ('+a+'−'+b+')='+d+', then ÷'+c+'='+(d/c)+'.'),
        [(d/c)+1,(d/c)-1,c]);
    }
    for(i=2;i<=9;i++) if(d%i===0) cands.push(i);
    c=pick(cands); a=big?ri(20,d-20):ri(2,d-2); b=d-a;
    return R([O('('),T(a),O('+'),T(b),O(')'),O('÷'),T(c)],d/c,[a,b,c],
      W('괄호 먼저: ('+a+'+'+b+')='+d+', '+d+'÷'+c+'='+(d/c)+'.','Brackets first: ('+a+'+'+b+')='+d+', then ÷'+c+'='+(d/c)+'.'),
      [(d/c)+1,(d/c)-1,c]);
  }

  /* ---------- 분수 ---------- */
  function fracOp(add,n1,d1,n2,d2){
    var a={n:n1,d:d1}, b={n:n2,d:d2};   /* 화면에는 약분 전 분수를 그대로 보여준다 */
    if(!add && a.n*b.d === b.n*a.d) add=true;
    if(!add && a.n*b.d < b.n*a.d){ var t=a; a=b; b=t; }
    var res = add ? rat(a.n*b.d + b.n*a.d, a.d*b.d) : rat(a.n*b.d - b.n*a.d, a.d*b.d);
    if(res.n<=0) res=rat(1,2);
    return { a:a, b:b, res:res, add:add };
  }
  function fracWhy(p,op){
    var l=lcm(p.a.d,p.b.d), x1=p.a.n*(l/p.a.d), x2=p.b.n*(l/p.b.d), raw=p.add?x1+x2:x1-x2, rawS=raw+'/'+l, resS=rs(p.res);
    var tail=(resS!==rawS)?(' = '+resS+' (약분)'):(' = '+resS);
    return W('공통분모 '+l+'로 통분: '+p.a.n+'/'+p.a.d+'='+x1+'/'+l+', '+p.b.n+'/'+p.b.d+'='+x2+'/'+l+' → '+rawS+tail+'.',
             'Common denominator '+l+': '+x1+'/'+l+' '+(p.add?'+':'−')+' '+x2+'/'+l+' = '+rawS+tail+'.');
  }
  function fracMD(lv){
    var big=(lv===4), maxD=big?9:6, d1=ri(2,maxD), d2=ri(2,maxD);
    var n1=ri(1,Math.max(1,d1-1)), n2=ri(1,Math.max(1,d2-1));
    if(Math.random()<0.55){
      var res=rat(n1*n2,d1*d2);
      return RF([FR(n1,d1),O('×'),FR(n2,d2)],res,[d1,d2], W('분수 곱셈은 분자×분자, 분모×분모: '+n1+'×'+n2+'='+(n1*n2)+', '+d1+'×'+d2+'='+(d1*d2)+' → '+rs(res)+'.',
        'Multiply across: '+n1+'×'+n2+'='+(n1*n2)+' over '+d1+'×'+d2+'='+(d1*d2)+' → '+rs(res)+'.'));
    }
    res=rat(n1*d2,d1*n2);
    return RF([FR(n1,d1),O('÷'),FR(n2,d2)],res,[d1,d2], W('나눗셈은 뒤 분수를 뒤집어 곱해요: '+n1+'/'+d1+'×'+d2+'/'+n2+' → '+rs(res)+'.',
      'Flip the second fraction and multiply: '+n1+'/'+d1+'×'+d2+'/'+n2+' → '+rs(res)+'.'));
  }
  function gFrac(lv){
    var d1,d2,n1,n2,p,add;
    var sets3=[[3,4],[4,6],[3,6],[6,8],[4,6],[5,10],[4,8],[9,12]];
    var sets4=[[3,4],[4,5],[5,6],[6,8],[3,5],[4,7],[5,8],[6,7],[5,12],[8,9]];
    if(lv===1){
      /* 저: 같은 분모의 진분수 덧셈·뺄셈 — 분모 3~8, 분자 작게, 받아올림·대분수 없음 */
      d1=d2=ri(3,8);
      add=Math.random()<0.62;
      if(add){ n1=ri(1,Math.min(3,d1-1)); n2=ri(1,Math.min(3,Math.max(1,d1-n1))); }
      else { n1=ri(2,Math.min(3,d1-1)); n2=ri(1,n1-1); }
      p=fracOp(add,n1,d1,n2,d2);
      return RF([FR(p.a.n,p.a.d),O(p.add?'+':'−'),FR(p.b.n,p.b.d)],p.res,[],fracWhy(p), p.add?[]:[p.res.n+1,p.res.n-1]);
    }
    if(lv===2){
      /* 중: 한 분모가 다른 분모의 배수인 짝 (1/2+1/4, 2/3−1/6) — 분모 2~6 */
      var base=ri(2,3), mult=(base===2)?ri(2,3):2;
      d1=base*mult; d2=base;
      n1=ri(1,Math.min(3,d1-1)); n2=ri(1,Math.min(2,d2-1));
      if(Math.random()<0.45){ var td=d1; d1=d2; d2=td; var tn=n1; n1=n2; n2=tn; }
      p=fracOp(Math.random()<0.6,n1,d1,n2,d2);
      return RF([FR(p.a.n,p.a.d),O(p.add?'+':'−'),FR(p.b.n,p.b.d)],p.res,[],fracWhy(p));
    }
    if(lv===3){
      /* 고: 분모가 다른 두 분수의 덧셈·뺄셈 또는 분수 곱셈·나눗셈 — 두 항만 */
      if(Math.random()<0.26) return fracMD(3);
      var st=pick(sets3); d1=st[0]; d2=st[1];
      n1=ri(1,Math.max(1,d1-1)); n2=ri(1,Math.max(1,d2-1));
      p=fracOp(Math.random()<0.6,n1,d1,n2,d2);
      return RF([FR(p.a.n,p.a.d),O(p.add?'+':'−'),FR(p.b.n,p.b.d)],p.res,[],fracWhy(p));
    }
    /* 도전(4): 분모가 서로소에 가까운 어려운 통분 · 분수 곱셈/나눗셈(큰 분모) */
    if(Math.random()<0.34) return fracMD(4);
    var st4=pick(sets4); d1=st4[0]; d2=st4[1];
    n1=ri(1,Math.max(1,d1-1)); n2=ri(1,Math.max(1,d2-1));
    p=fracOp(Math.random()<0.55,n1,d1,n2,d2);
    return RF([FR(p.a.n,p.a.d),O(p.add?'+':'−'),FR(p.b.n,p.b.d)],p.res,[],fracWhy(p));
  }

  /* ---------- 소수 ---------- */
  function gDec(lv){
    var x,y,a,b,k,res,why,q10;
    if(lv===1){
      if(Math.random()<0.5){
        x=ri(2,8); y=ri(2,9-x);
        why=W('0.1이 '+x+'개 + '+y+'개 = '+(x+y)+'개 → '+fmtDec(x+y,10)+'.', x+' tenths + '+y+' tenths = '+(x+y)+' tenths → '+fmtDec(x+y,10)+'.');
        return RD([DT(x,10),O('+'),DT(y,10)],x+y,10,[x,y],why,[x+y+10,Math.abs(x-y)]);
      }
      x=ri(3,9); y=ri(1,x-1);
      why=W('0.1이 '+x+'개 − '+y+'개 = '+(x-y)+'개 → '+fmtDec(x-y,10)+'.', x+' tenths − '+y+' tenths = '+(x-y)+' tenths → '+fmtDec(x-y,10)+'.');
      return RD([DT(x,10),O('−'),DT(y,10)],x-y,10,[x,y],why,[x+y,x-y+1,x-y-1]);
    }
    if(lv===2){
      if(Math.random()<0.55){
        a=ri(11,39); b=ri(12,49);
        return RD([DT(a,10),O('+'),DT(b,10)],a+b,10,[a,b],decAddTip(a,b),[a+b+10,a+b-10,a+b+1]);
      }
      a=ri(21,59); b=ri(12,a-6);
      return RD([DT(a,10),O('−'),DT(b,10)],a-b,10,[a,b],decSubTip(a,b),[a-b+10,a-b-10,a-b+1]);
    }
    if(lv===3){
      var r=Math.random();
      if(r<0.42){                       /* 백분의 몇 덧셈·뺄셈 */
        a=ri(15,95); b=ri(5,90);
        if(Math.random()<0.5 && a+b<=190){
          why=W('소수 둘째 자리까지 맞춰 자리별로 더해요: '+fmtDec(a,100)+'+'+fmtDec(b,100)+'='+fmtDec(a+b,100)+'.', 'Line up hundredths and add: '+fmtDec(a,100)+'+'+fmtDec(b,100)+'='+fmtDec(a+b,100)+'.');
          return RD([DT(a,100),O('+'),DT(b,100)],a+b,100,[a,b],why,[a+b+10,a+b-10]);
        }
        if(b>=a) b=ri(5,a-5);
        why=W('소수 둘째 자리까지 맞춰 자리별로 빼요: '+fmtDec(a,100)+'−'+fmtDec(b,100)+'='+fmtDec(a-b,100)+'.', 'Line up hundredths and subtract: '+fmtDec(a,100)+'−'+fmtDec(b,100)+'='+fmtDec(a-b,100)+'.');
        return RD([DT(a,100),O('−'),DT(b,100)],a-b,100,[a,b],why,[a-b+10,a-b-10]);
      }
      if(r<0.74){                       /* 소수 × 한 자리 수 */
        a=ri(12,49); k=ri(2,9);
        why=W('0.1이 '+a+'개×'+k+'='+(a*k)+'개 → '+fmtDec(a*k,10)+'.', '0.1 × '+a+' × '+k+' = '+(a*k)+' tenths → '+fmtDec(a*k,10)+'.');
        return RD([DT(a,10),O('×'),T(k)],a*k,10,[a,k],why,[a*k+10,a*k-10,a*k+k]);
      }
      a=ri(12,99); k=pick([10,100]); /* ×10 · ×100 — 소수점 옮기기 */
      why=W(k+'배는 소수점을 오른쪽으로 '+(k===10?'한 자리':'두 자리')+' 옮겨요: '+fmtDec(a,10)+'×'+k+'='+fmtDec(a*k,10)+'.', '×'+k+' shifts the decimal point '+(k===10?'1':'2')+' place(s) right: '+fmtDec(a,10)+'×'+k+'='+fmtDec(a*k,10)+'.');
      return RD([DT(a,10),O('×'),T(k)],a*k,10,[a,k],why,[Math.round(a*k/10),a*k*10]);
    }
    /* 도전(4): 소수×소수 / 소수÷한 자리 / 두 자리 소수 덧뺄셈 */
    var r4=Math.random();
    if(r4<0.42){
      a=pick([ri(2,9),ri(11,29),ri(31,49)]); b=ri(2,9);
      why=W('분수로 바꿔 곱해요: '+fmtDec(a,10)+'='+a+'/10, '+fmtDec(b,10)+'='+b+'/10 → ('+a+'×'+b+')/100 = '+fmtDec(a*b,100)+'.', 'Use tenths: ('+a+'×'+b+') ÷ 100 = '+fmtDec(a*b,100)+'.');
      return RD([DT(a,10),O('×'),DT(b,10)],a*b,100,[a,b],why,[a*b*10,a*b+10,a*b-10,Math.round(a*b/10)]);
    }
    if(r4<0.72){
      k=pick([2,3,4,5]); q10=ri(4,Math.max(4,Math.floor(99/k))); a=q10*k;
      why=W('곱셈으로 확인: '+fmtDec(q10,10)+'×'+k+'='+fmtDec(a,10)+' → '+fmtDec(a,10)+'÷'+k+'='+fmtDec(q10,10)+'.', 'Check by multiplying: '+fmtDec(q10,10)+'×'+k+'='+fmtDec(a,10)+' → ÷'+k+'='+fmtDec(q10,10)+'.');
      return RD([DT(a,10),O('÷'),T(k)],q10,10,[a,k],why,[q10+10,q10-10,q10*k]);
    }
    a=ri(115,499); b=ri(105,a-6);
    if(Math.random()<0.5){
      why=W('소수점을 맞춰 더해요: '+fmtDec(a,100)+'+'+fmtDec(b,100)+'='+fmtDec(a+b,100)+'.', 'Align decimals and add: '+fmtDec(a,100)+'+'+fmtDec(b,100)+'='+fmtDec(a+b,100)+'.');
      return RD([DT(a,100),O('+'),DT(b,100)],a+b,100,[a,b],why,[a+b+10,a+b-10]);
    }
    why=W('소수점을 맞춰 빼요: '+fmtDec(a,100)+'−'+fmtDec(b,100)+'='+fmtDec(a-b,100)+'.', 'Align decimals and subtract: '+fmtDec(a,100)+'−'+fmtDec(b,100)+'='+fmtDec(a-b,100)+'.');
    return RD([DT(a,100),O('−'),DT(b,100)],a-b,100,[a,b],why,[a-b+10,a-b-10]);
  }

  /* ---------- 수 규칙 ---------- */
  function arrowToks(arr){ var tk=[],i; for(i=0;i<arr.length;i++){ if(i) tk.push(O('→')); tk.push(T(arr[i])); } return tk; }
  function gPat(lv){
    var a,b,c,d,step,arr,res,why,i,p,q,form;
    if(lv===1){
      var up=Math.random()<0.7;
      d=up?ri(1,5):-ri(1,3);
      a=up?ri(1,9):ri(-4*d+1,-4*d+9);
      arr=[a,a+d,a+2*d,a+3*d]; res=a+4*d;
      why=W('이웃한 두 수의 차가 '+(d>0?'+'+d:d)+'씩이에요: '+arr[3]+(d>0?'+':'−')+Math.abs(d)+'='+res+'.', 'Each step changes by '+(d>0?'+'+d:d)+' → '+arr[3]+(d>0?'+':'−')+Math.abs(d)+'='+res+'.');
      return R(arrowToks(arr),res,[a,Math.abs(d)],why,[res+d,res-d,res+1,res-1]);
    }
    if(lv===2){
      if(Math.random()<0.5){
        d=ri(3,9); a=ri(2,9); arr=[a,a+d,a+2*d,a+3*d]; res=a+4*d;
        why=W('규칙은 +'+d+'씩! '+arr[3]+'+'+d+'='+res+'.', 'Rule: +'+d+' each step → '+arr[3]+'+'+d+'='+res+'.');
        return R(arrowToks(arr),res,[a,d],why,[res+d,res-d,res+1]);
      }
      a=ri(2,5); arr=[a,a*2,a*4,a*8]; res=a*16;
      why=W('앞의 수를 2배씩: '+arr[3]+'×2='+res+'.', 'Double each time: '+arr[3]+'×2='+res+'.');
      return R(arrowToks(arr),res,[a],why,[res*2,res-a,res+2]);
    }
    if(lv===3){
      form=ri(1,4);
      if(form===1){
        step=ri(1,3); arr=[ri(1,5)]; for(i=1;i<4;i++) arr.push(arr[i-1]+step*i); res=arr[3]+step*4;
        why=W('더하는 수가 '+step+', '+(step*2)+', '+(step*3)+', '+(step*4)+'로 커져요: '+arr[3]+'+'+(step*4)+'='+res+'.', 'The add-on grows: +'+step+', +'+(step*2)+', … → '+res+'.');
        return R(arrowToks(arr),res,[step],why,[res+step,res-step,res+1]);
      }
      if(form===2){
        a=ri(1,3); b=a+ri(1,4); arr=[a,b,a+b,a+b+b]; res=arr[2]+arr[3];
        why=W('앞의 두 수를 더하면 다음 수: '+arr[2]+'+'+arr[3]+'='+res+'.', 'Add the two before it: '+arr[2]+'+'+arr[3]+'='+res+'.');
        return R(arrowToks(arr),res,[a,b],why,[arr[3]+a,res+1,res-1,res+2]);
      }
      if(form===3){
        a=ri(1,4); arr=[a]; for(i=1;i<4;i++) arr.push(arr[i-1]*2+1); res=arr[3]*2+1;
        why=W('앞의 수를 2배 하고 1을 더해요: '+arr[3]+'×2+1='+res+'.', 'Double then add 1: '+arr[3]+'×2+1='+res+'.');
        return R(arrowToks(arr),res,[a],why,[arr[3]*2,res+1,res-1,res+2]);
      }
      p=ri(2,5); q=ri(1,3); if(p===q) q=(q<3?q+1:q-1); a=ri(4,9); arr=[a,a+p,a+p-q,a+2*p-q,a+2*p-2*q]; res=arr[4]+p;
      why=W('두 수마다 번갈아 +'+p+', −'+q+' 규칙: '+arr[4]+'+'+p+'='+res+'.', 'Alternating +'+p+' then −'+q+': '+arr[4]+'+'+p+'='+res+'.');
      return R(arrowToks(arr),res,[p,q],why,[res-q,res+p,res+1]);
    }
    /* 도전(4): 제곱수 · ×3 · 연속한 두 수의 곱 · 커지는 증가폭 */
    var f4=ri(1,4);
    if(f4===1){
      a=ri(2,5); arr=[a*a,(a+1)*(a+1),(a+2)*(a+2),(a+3)*(a+3)]; res=(a+4)*(a+4);
      why=W('제곱수: '+a+'×'+a+', '+(a+1)+'×'+(a+1)+' … 처럼 같은 수를 두 번 곱해요. '+(a+4)+'×'+(a+4)+'='+res+'.', 'Square numbers: n×n → '+(a+4)+'×'+(a+4)+'='+res+'.');
      return R(arrowToks(arr),res,[a],why,[res+a,res+1,res-1,arr[3]+a]);
    }
    if(f4===2){
      a=ri(1,4); arr=[a,a*3,a*9,a*27]; res=a*81;
      why=W('앞의 수의 3배씩: '+arr[3]+'×3='+res+'.', 'Triple each time: '+arr[3]+'×3='+res+'.');
      return R(arrowToks(arr),res,[a],why,[res*3,res-a,res+3,res-1]);
    }
    if(f4===3){
      a=ri(1,3); arr=[a*(a+1),(a+1)*(a+2),(a+2)*(a+3),(a+3)*(a+4)]; res=(a+4)*(a+5);
      why=W('연속한 두 수의 곱: '+(a+3)+'×'+(a+4)+'='+arr[3]+', 다음은 '+(a+4)+'×'+(a+5)+'='+res+'.', 'Product of consecutive numbers: '+(a+4)+'×'+(a+5)+'='+res+'.');
      return R(arrowToks(arr),res,[a],why,[res+(a+4),res-1,res+1,arr[3]+(a+3)]);
    }
    step=ri(2,4); arr=[ri(2,7)]; for(i=1;i<4;i++) arr.push(arr[i-1]+step*i); res=arr[3]+step*4;
    why=W('더하는 수가 '+step+', '+(step*2)+', '+(step*3)+', '+(step*4)+'로 커져요: '+arr[3]+'+'+(step*4)+'='+res+'.', 'The add-on grows by '+step+' each step → '+res+'.');
    return R(arrowToks(arr),res,[step],why,[res+step,res-step,res+1]);
  }

  /* ---------- 도형 · 측정 ---------- */
  function gShape(lv){
    var s,a,b,c,h,p,ans,why,k,form;
    if(lv===1){
      form=ri(1,4); s=ri(2,9); a=ri(2,8); b=ri(2,8);
      if(form===1){ ans=4*s; why=W('정사각형의 둘레 = 한 변 × 4 = '+s+'×4 = '+ans+'cm.', 'Perimeter of a square = side × 4 = '+s+'×4 = '+ans+'cm.'); return R([WT('한 변 '+s+'cm인 정사각형의 둘레','Perimeter of a square, side '+s+'cm')],ans,[s],why,[s*s,s*2,ans-4]); }
      if(form===2){ if(a===b) b=a+1; ans=2*(a+b); why=W('직사각형의 둘레 = (가로+세로)×2 = ('+a+'+'+b+')×2 = '+ans+'cm.', 'Perimeter of a rectangle = (width+height)×2 = ('+a+'+'+b+')×2 = '+ans+'cm.'); return R([WT('가로 '+a+'cm, 세로 '+b+'cm인 직사각형의 둘레','Perimeter of a '+a+'cm by '+b+'cm rectangle')],ans,[a,b],why,[a*b,a+b,ans-2]); }
      if(form===3){ ans=s*s; why=W('정사각형의 넓이 = 한 변 × 한 변 = '+s+'×'+s+' = '+ans+'cm².', 'Area of a square = side × side = '+s+'×'+s+' = '+ans+'cm².'); return R([WT('한 변 '+s+'cm인 정사각형의 넓이','Area of a square, side '+s+'cm')],ans,[s],why,[4*s,s*2,ans+s]); }
      ans=a*b; why=W('직사각형의 넓이 = 가로 × 세로 = '+a+'×'+b+' = '+ans+'cm².', 'Area of a rectangle = width × height = '+a+'×'+b+' = '+ans+'cm².');
      return R([WT('가로 '+a+'cm, 세로 '+b+'cm인 직사각형의 넓이','Area of a '+a+'cm by '+b+'cm rectangle')],ans,[a,b],why,[2*(a+b),a+b,ans+a]);
    }
    if(lv===2){
      form=ri(1,5);
      if(form===1){ a=ri(11,25); b=ri(3,9); ans=2*(a+b); why=W('직사각형의 둘레 = (가로+세로)×2 = ('+a+'+'+b+')×2 = '+ans+'cm.', 'Perimeter = (width+height)×2 = ('+a+'+'+b+')×2 = '+ans+'cm.'); return R([WT('가로 '+a+'cm, 세로 '+b+'cm인 직사각형의 둘레','Perimeter of a '+a+'cm by '+b+'cm rectangle')],ans,[a,b],why,[a*b,a+b,ans-2]); }
      if(form===2){ a=ri(4,12); b=ri(4,12); c=ri(4,12); ans=a+b+c; why=W('삼각형의 둘레 = 세 변의 합 = '+a+'+'+b+'+'+c+' = '+ans+'cm.', 'Perimeter of a triangle = sum of three sides = '+ans+'cm.'); return R([WT('세 변이 '+a+'cm, '+b+'cm, '+c+'cm인 삼각형의 둘레','Triangle sides '+a+'cm, '+b+'cm, '+c+'cm: perimeter')],ans,[a,b,c],why,[a*b,ans-a,ans+3]); }
      if(form===3){ s=ri(4,12); p=4*s; ans=s; why=W('정사각형의 한 변 = 둘레 ÷ 4 = '+p+'÷4 = '+ans+'cm.', 'Side of a square = perimeter ÷ 4 = '+p+'÷4 = '+ans+'cm.'); return R([WT('둘레가 '+p+'cm인 정사각형의 한 변','A square has perimeter '+p+'cm. Its side')],ans,[s,p],why,[p/2,p-4,ans+1]); }
      if(form===4){ a=ri(11,19); b=ri(3,9); ans=a*b; why=W('직사각형의 넓이 = 가로 × 세로 = '+a+'×'+b+' = '+ans+'cm².', 'Area = width × height = '+a+'×'+b+' = '+ans+'cm².'); return R([WT('가로 '+a+'cm, 세로 '+b+'cm인 직사각형의 넓이','Area of a '+a+'cm by '+b+'cm rectangle')],ans,[a,b],why,[2*(a+b),a+b,ans+a]); }
      a=ri(5,12); b=ri(4,9); p=2*(a+b); ans=b;
      why=W('(가로+세로)=둘레÷2 = '+p+'÷2 = '+(a+b)+' → 세로='+(a+b)+'−'+a+'='+b+'cm.', '(width+height)=perimeter÷2='+(a+b)+' → height='+(a+b)+'−'+a+'='+b+'cm.');
      return R([WT('둘레 '+p+'cm, 가로 '+a+'cm인 직사각형의 세로','Perimeter '+p+'cm, width '+a+'cm: height of the rectangle')],ans,[a,b,p],why,[a+1,p-a,ans+1]);
    }
    if(lv===3){
      form=ri(1,6);
      if(form===1){ k=ri(2,9); c=ri(1,9)*10; if(c>=100) c=90; ans=k*100+c; why=W('1m = 100cm → '+k+'×100 '+c+' = '+ans+'cm.', '1m = 100cm → '+k+'×100 + '+c+' = '+ans+'cm.'); return R([WT(k+'m '+c+'cm는 몇 cm',''+k+'m '+c+'cm = how many cm')],ans,[k,c],why,[k*10+c,k*100+c+100,ans-10]); }
      if(form===2){ k=ri(2,9); c=ri(1,9)*100; ans=k*1000+c; why=W('1kg = 1000g → '+k+'×1000 '+c+' = '+ans+'g.', '1kg = 1000g → '+k+'×1000 + '+c+' = '+ans+'g.'); return R([WT(k+'kg '+c+'g는 몇 g',''+k+'kg '+c+'g = how many g')],ans,[k,c],why,[k*100+c,ans+1000,ans-100]); }
      if(form===3){ b=ri(4,12); h=ri(4,10); if((b*h)%2) h++; ans=b*h/2; why=W('삼각형의 넓이 = 밑변×높이÷2 = '+b+'×'+h+'÷2 = '+ans+'cm².', 'Area of a triangle = base×height÷2 = '+b+'×'+h+'÷2 = '+ans+'cm².'); return R([WT('밑변 '+b+'cm, 높이 '+h+'cm인 삼각형의 넓이','Triangle: base '+b+'cm, height '+h+'cm. Area')],ans,[b,h],why,[b*h,b+h,ans+b]); }
      if(form===4){ b=ri(4,12); h=ri(4,10); ans=b*h; why=W('평행사변형의 넓이 = 밑변×높이 = '+b+'×'+h+' = '+ans+'cm².', 'Area of a parallelogram = base×height = '+b+'×'+h+' = '+ans+'cm².'); return R([WT('밑변 '+b+'cm, 높이 '+h+'cm인 평행사변형의 넓이','Parallelogram: base '+b+'cm, height '+h+'cm. Area')],ans,[b,h],why,[b*h/2,b+h,ans+b]); }
      if(form===5){ a=ri(30,80); b=ri(30,80); if(a+b>165){ a=60; b=60; } ans=180-a-b; if(ans<10){ a=50; b=60; ans=70; } why=W('삼각형 세 각의 합 = 180° → 180−'+a+'−'+b+' = '+ans+'°.', 'Angles of a triangle add to 180° → 180−'+a+'−'+b+' = '+ans+'°.'); return R([WT('두 각이 '+a+'°, '+b+'°인 삼각형의 나머지 각','A triangle has angles '+a+'° and '+b+'°. The third angle')],ans,[a,b],why,[a+b,180-a,ans+10]); }
      k=ri(2,9); c=ri(2,9)*100; ans=k*1000+c;
      why=W('1L = 1000mL → '+k+'×1000 '+c+' = '+ans+'mL.', '1L = 1000mL → '+k+'×1000 + '+c+' = '+ans+'mL.');
      return R([WT(k+'L '+c+'mL는 몇 mL',''+k+'L '+c+'mL = how many mL')],ans,[k,c],why,[k*100+c,ans+1000,ans-100]);
    }
    /* 도전(4): 정육면체·직육면체 겉넓이/부피 · 원(원주율 3.14) · 다각형 내각의 합 */
    form=ri(1,6);
    if(form===1){ s=ri(3,9); ans=6*s*s; why=W('정육면체의 겉넓이 = 한 면 × 6 = ('+s+'×'+s+')×6 = '+ans+'cm².', 'Surface area of a cube = one face × 6 = ('+s+'×'+s+')×6 = '+ans+'cm².'); return R([WT('한 모서리 '+s+'cm인 정육면체의 겉넓이','Surface area of a cube, edge '+s+'cm')],ans,[s],why,[s*s*s,s*s*4,ans+6]); }
    if(form===2){ a=ri(3,7); b=ri(3,7); c=ri(3,7); ans=2*(a*b+b*c+c*a); why=W('직육면체의 겉넓이 = 2×(가로×세로 + 세로×높이 + 높이×가로) = 2×('+a*b+'+'+b*c+'+'+c*a+') = '+ans+'cm².', 'Surface area of a cuboid = 2×(ab+bc+ca) = '+ans+'cm².'); return R([WT('가로 '+a+'cm, 세로 '+b+'cm, 높이 '+c+'cm인 직육면체의 겉넓이','Cuboid '+a+'×'+b+'×'+c+'cm: surface area')],ans,[a,b,c],why,[a*b*c,ans/2,ans+2]); }
    if(form===3){ a=ri(3,7); b=ri(3,7); c=ri(3,7); ans=a*b*c; why=W('직육면체의 부피 = 가로×세로×높이 = '+a+'×'+b+'×'+c+' = '+ans+'cm³.', 'Volume of a cuboid = length×width×height = '+a+'×'+b+'×'+c+' = '+ans+'cm³.'); return R([WT('가로 '+a+'cm, 세로 '+b+'cm, 높이 '+c+'cm인 직육면체의 부피','Cuboid '+a+'×'+b+'×'+c+'cm: volume')],ans,[a,b,c],why,[2*(a*b+b*c+c*a),a*b+c,ans+a]); }
    if(form===4){ s=ri(2,9); k=2*s; why=W('원의 둘레 = 지름 × 원주율 = '+k+'×3.14 = '+fmtDec(314*k,100)+'cm.', 'Circumference = diameter × π = '+k+'×3.14 = '+fmtDec(314*k,100)+'cm.'); return RD([WT('원주율 3.14, 지름 '+k+'cm인 원의 둘레','π = 3.14. Circumference of a circle with diameter '+k+'cm')],314*k,100,[k],why,[314*s,314*k*10,Math.round(314*k/10)]); }
    if(form===5){ s=ri(2,9); why=W('원의 넓이 = 반지름×반지름×원주율 = '+s+'×'+s+'×3.14 = '+fmtDec(314*s*s,100)+'cm².', 'Area = radius×radius×π = '+s+'×'+s+'×3.14 = '+fmtDec(314*s*s,100)+'cm².'); return RD([WT('원주율 3.14, 반지름 '+s+'cm인 원의 넓이','π = 3.14. Area of a circle with radius '+s+'cm')],314*s*s,100,[s],why,[314*2*s,314*s,Math.round(314*s*s/10)]); }
    k=ri(5,8); ans=180*(k-2);
    why=W(k+'각형의 내각의 합 = ('+k+'−2)×180° = '+ans+'°.', 'Interior angles of a '+k+'-gon = ('+k+'−2)×180° = '+ans+'°.');
    return R([WT(k+'각형의 내각의 합','Sum of interior angles of a '+k+'-gon')],ans,[k],why,[180*k,180*(k-3),ans+180]);
  }

  /* ---------- 비와 비율 ---------- */
  function gRatio(lv){
    var a,b,k,t,ans,pct,why,price,d,total,salt,form,res;
    if(lv===1){
      if(Math.random()<0.5){
        a=ri(1,4); b=ri(2,5); k=ri(2,5); ans=b*k;
        why=W('비의 양쪽에 같은 수를 곱해요: '+a+'→'+(a*k)+'는 ×'+k+', 그러니 '+b+'×'+k+'='+ans+'.', 'Multiply both sides by '+k+': '+b+'×'+k+'='+ans+'.');
        var tk1=[T(a),O(':'),T(b),O('='),T(a*k),O(':'),O('?')]; var o1=R(tk1,ans,[a,b,k],why,[ans+1,ans-1,b+a,ans+b]); o1.noEq=true; return o1;
      }
      a=ri(2,4); b=ri(2,5); k=ri(2,5); ans=a*k;
      why=W('비의 양쪽에 같은 수를 곱해요: '+b+'→'+(b*k)+'는 ×'+k+', 그러니 '+a+'×'+k+'='+ans+'.', 'Multiply both sides by '+k+': '+a+'×'+k+'='+ans+'.');
      var tk2=[O('?'),O(':'),T(b),O('='),T(a*k),O(':'),T(b*k)]; var o2=R(tk2,ans,[a,b,k],why,[ans+1,ans-1,b+a,ans+b]); o2.noEq=true; return o2;
    }
    if(lv===2){
      if(Math.random()<0.45){
        a=ri(1,4); b=ri(2,5); k=ri(3,7); ans=b*k;
        why=W('비례식: '+a+'→'+(a*k)+'가 ×'+k+'이니 '+b+'도 ×'+k+'='+ans+'.', 'In a proportion, ×'+k+' on one side → '+b+'×'+k+'='+ans+'.');
        var tk3=[T(a),O(':'),T(b),O('='),T(a*k),O(':'),O('?')]; var o3=R(tk3,ans,[a,b,k],why,[ans+1,ans-1,b+a,ans+b]); o3.noEq=true; return o3;
      }
      var pairs=[[1,2,50],[1,4,25],[3,4,75],[1,5,20],[2,5,40],[3,5,60],[4,5,80],[1,10,10],[3,10,30],[7,10,70],[9,10,90],[1,20,5],[3,20,15],[7,20,35],[1,25,4],[3,25,12]];
      var pr=pick(pairs); a=pr[0]; b=pr[1]; ans=pr[2];
      why=W('비율 = '+a+'÷'+b+'='+fmtDec(a*100/b,100)+' → 백분율로 '+ans+'%.', 'Ratio '+a+'÷'+b+' = '+ans+'%.');
      return R([WT('비 '+a+':'+b+'를 백분율(%)로','Ratio '+a+':'+b+' as a percent')],ans,[a,b],why,[100-ans,ans+b,ans+10]);
    }
    if(lv===3){
      form=ri(1,3);
      if(form===1){
        a=ri(2,9)*10; pct=pick([10,20,25,30,40,50,60,70,75,80,90]);
        while(a*pct%100!==0) pct=pick([10,20,25,50]);
        ans=a*pct/100;
        why=W(a+'의 '+pct+'% = '+a+'×'+pct+'÷100 = '+ans+'.', pct+'% of '+a+' = '+a+'×'+pct+'÷100 = '+ans+'.');
        return R([T(a),O('×'),T(pct),O('%')],ans,[a,pct],why,[a-pct,a+pct,a*pct/100+1]);
      }
      if(form===2){
        price=ri(3,12)*1000; d=pick([10,20,25,30,40,50]); ans=price*(100-d)/100;
        why=W('할인 후 가격 = 정가×(100−'+d+')% = '+price+'×'+(100-d)+'% = '+ans+'원. ('+d+'% 할인액 '+price*d/100+'원을 빼도 같은 값)', 'Sale price = '+price+'×'+(100-d)+'% = '+ans+' won.');
        return R([WT('정가 '+price+'원에서 '+d+'% 할인한 가격','Price '+price+' won with '+d+'% off')],ans,[price,d],why,[price*d/100,price*(100+d)/100,ans-d]);
      }
      a=ri(20,90); pct=pick([10,20,25,30,40,50]);
      while(a*pct%100!==0) a+=1;
      ans=a*pct/100; if(ans!==Math.round(ans)){ a=60; pct=25; ans=15; }
      why=W('(비교하는 양) = (기준량)×(비율) = '+a+'×'+pct+'% = '+ans+'.', 'Part = base × rate = '+a+'×'+pct+'% = '+ans+'.');
      return R([WT(a+'의 '+pct+'%인 수','What is '+pct+'% of '+a)],ans,[a,pct],why,[a-pct,pct,ans+a]);
    }
    /* 도전(4): 비례배분 · 원가+이익 · 소금물 농도 · 비례식 큰 수 */
    form=ri(1,4);
    if(form===1){
      a=ri(2,4); b=ri(4,7); if(b===a) b=a+2;
      t=(a+b)*ri(300,900); ans=t*Math.max(a,b)/(a+b);
      why=W('전체를 '+(a+b)+'칸으로 나눠 한 칸 '+t+'÷'+(a+b)+'='+(t/(a+b))+' → 큰 몫 '+(Math.max(a,b))+'칸 = '+ans+'.', 'Split '+t+' into '+(a+b)+' parts: bigger share '+Math.max(a,b)+' parts = '+ans+'.');
      return R([WT(t+'원을 '+a+':'+b+'로 나눈 큰 몫','Share '+t+' won in the ratio '+a+':'+b+'. Larger share')],ans,[t,a,b],why,[t*Math.min(a,b)/(a+b),t/2,t/(a+b)]);
    }
    if(form===2){
      price=ri(20,60)*100; pct=pick([10,20,25,30,50]); ans=price*(100+pct)/100;
      why=W('판매가 = 원가×(100+'+pct+')% = '+price+'×'+(100+pct)+'% = '+ans+'원.', 'Selling price = cost×'+(100+pct)+'% = '+ans+' won.');
      return R([WT('원가 '+price+'원에 '+pct+'% 이익을 붙인 판매가','Cost '+price+' won, '+pct+'% profit. Selling price')],ans,[price,pct],why,[price*pct/100,price,ans-price]);
    }
    if(form===3){
      total=ri(10,30)*20; pct=pick([5,10,15,20,25]); salt=total*pct/100;
      why=W('농도 = 소금 ÷ 소금물 × 100 = '+salt+'÷'+total+'×100 = '+pct+'%.', 'Concentration = salt ÷ solution × 100 = '+salt+'÷'+total+'×100 = '+pct+'%.');
      return R([WT('소금물 '+total+'g에 소금 '+salt+'g, 농도는 몇 %',''+total+'g of salt water holds '+salt+'g of salt. Concentration %')],pct,[total,salt],why,[100-pct,salt,total/10]);
    }
    a=ri(3,7); b=ri(4,9); k=ri(4,9); ans=a*k;
    why=W('비례식: '+b+'→'+(b*k)+'가 ×'+k+'이니 '+a+'도 ×'+k+'='+ans+'.', 'In the proportion, ×'+k+' → '+a+'×'+k+'='+ans+'.');
    var tk4=[T(a),O(':'),T(b),O('='),O('?'),O(':'),T(b*k)]; var o4=R(tk4,ans,[a,b,k],why,[a+b,ans+1,ans-1,b*k]); o4.noEq=true; return o4;
  }

  /* ---------- 방정식 기초 ---------- */
  function gEq(lv){
    var x,a,b,c,d,q,form;
    if(lv===1){
      form=ri(1,4);
      if(form===1){ a=ri(2,9); x=ri(2,9); b=a+x; return R([O('□'),O('+'),T(a),O('='),T(b)],x,[a,b], W('□ = '+b+'−'+a+' = '+x+' (덧셈의 반대는 뺄셈).', '□ = '+b+'−'+a+' = '+x+' (subtract to undo adding).'), [b+a,a,b]); }
      if(form===2){ a=ri(2,9); x=ri(2,9); b=a+x; return R([T(a),O('+'),O('□'),O('='),T(b)],x,[a,b], W('□ = '+b+'−'+a+' = '+x+' (덧셈의 반대는 뺄셈).', '□ = '+b+'−'+a+' = '+x+'.'), [b+a,a,x+1]); }
      if(form===3){ b=ri(5,15); a=ri(1,b-1); x=b-a; return R([T(b),O('−'),O('□'),O('='),T(a)],x,[a,b], W('□ = '+b+'−'+a+' = '+x+'.', '□ = '+b+'−'+a+' = '+x+'.'), [a,b+a,x+1]); }
      x=ri(3,12); a=ri(1,5); b=x-a; if(b<1){ b=1; x=a+1; }
      return R([O('□'),O('−'),T(a),O('='),T(b)],x,[a,b], W('□ = '+b+'+'+a+' = '+x+' (뺄셈의 반대는 덧셈).', '□ = '+b+'+'+a+' = '+x+' (add to undo subtracting).'), [b-a,x+1,x-1]);
    }
    if(lv===2){
      form=ri(1,3);
      if(form===1){ a=ri(2,9); q=ri(2,9); b=a*q; return R([O('□'),O('×'),T(a),O('='),T(b)],q,[a,b], W('□ = '+b+'÷'+a+' = '+q+' (곱셈의 반대는 나눗셈).', '□ = '+b+'÷'+a+' = '+q+' (divide to undo multiplying).'), [b-a,b+a,q+1]); }
      if(form===2){ a=ri(2,9); q=ri(2,9); b=a*q; return R([T(b),O('÷'),O('□'),O('='),T(a)],q,[a,b], W('□ = '+b+'÷'+a+' = '+q+'.', '□ = '+b+'÷'+a+' = '+q+'.'), [b-a,b+a,q+1]); }
      a=ri(2,9); q=ri(2,9); x=a*q;
      return R([O('□'),O('÷'),T(a),O('='),T(q)],x,[a,q], W('□ = '+q+'×'+a+' = '+x+' (나눗셈의 반대는 곱셈).', '□ = '+q+'×'+a+' = '+x+' (multiply to undo dividing).'), [q+a,x+1,x-1]);
    }
    if(lv===3){
      form=ri(1,3);
      if(form===1){
        a=ri(2,9); x=ri(2,12); c=ri(2,15); d=a*x+c;
        return R([T(a),O('×'),O('□'),O('+'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'−'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'−'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [d-a*c,x+1,x-1]);
      }
      if(form===2){
        a=ri(2,9); x=ri(3,12); c=ri(2,15); d=a*x-c; if(d<1){ c=1; d=a*x-1; }
        return R([T(a),O('×'),O('□'),O('−'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'+'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'+'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [d+a*c,x+1,x-1]);
      }
      x=ri(3,15); a=ri(2,10); b=ri(2,6); d=(x+a)*b;
      return R([O('('),O('□'),O('+'),T(a),O(')'),O('×'),T(b),O('='),T(d)],x,[a,b,d], W('괄호를 한 덩어리로: '+d+'÷'+b+'='+(x+a)+', '+(x+a)+'−'+a+'='+x+'.', 'Treat brackets as one: '+d+'÷'+b+'='+(x+a)+', then −'+a+'='+x+'.'), [d/(a+b),x+1,x-1]);
    }
    /* 도전(4): 두 단계 · 괄호 · 나눗셈이 섞인 방정식 */
    form=ri(1,3);
    if(form===1){
      a=ri(3,9); x=ri(11,30); c=ri(10,40); d=a*x+c;
      return R([T(a),O('×'),O('□'),O('+'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'−'+c+'='+(a*x)+', '+a*x+'÷'+a+'='+x+'.', 'First '+d+'−'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [d-a*c,x+a,x-1]);
    }
    if(form===2){
      a=ri(3,12); x=ri(5,20); if(x<=a) x=a+ri(2,8); b=ri(3,9); d=(x-a)*b;
      return R([O('('),O('□'),O('−'),T(a),O(')'),O('×'),T(b),O('='),T(d)],x,[a,b,d], W('괄호를 한 덩어리로: '+d+'÷'+b+'='+(x-a)+', '+(x-a)+'+'+a+'='+x+'.', 'Treat brackets as one: '+d+'÷'+b+'='+(x-a)+', then +'+a+'='+x+'.'), [d/(b+a),x+1,x-1]);
    }
    a=pick([2,3,4,5]); x=a*ri(3,10); c=ri(2,9); b=x/a-c; if(b<1){ a=2; x=12; c=2; b=4; }
    d=b;
    return R([O('□'),O('÷'),T(a),O('−'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'+'+c+'='+(x/a)+', '+(x/a)+'×'+a+'='+x+'.', 'First '+d+'+'+c+'='+(x/a)+', then ×'+a+'='+x+'.'), [d+c,x+1,x-1]);
  }

  /* ---------- 생활 응용(문장제) ---------- */
  function gApp(lv){
    var a,b,c,d,e,p,price,total,ans,why,form,ad,ch,s,m,h;
    if(lv===1){
      form=ri(1,4);
      if(form===1){ a=ri(2,9); b=ri(2,9); ans=a*b; why=W('한 봉지 '+a+'개가 '+b+'봉지 → '+a+'×'+b+'='+ans+'개.', a+' per bag × '+b+' bags = '+ans+'.'); return R([WT('사탕 '+a+'개씩 '+b+'봉지, 모두 몇 개',''+a+' candies per bag × '+b+' bags. Total')],ans,[a,b],why,[a+b,ans+1,ans-a]); }
      if(form===2){ b=ri(2,5); a=ri(2,9); total=a*b; ans=a; why=W(total+'개를 '+b+'명에게 똑같이 → '+total+'÷'+b+'='+ans+'개.', 'Share '+total+' equally among '+b+' → '+total+'÷'+b+'='+ans+'.'); return R([WT('사탕 '+total+'개를 '+b+'명이 똑같이 나누면 한 사람은','Share '+total+' candies equally among '+b+' children. Each gets')],ans,[a,b,total],why,[total-b,ans+1,ans-1]); }
      if(form===3){ a=ri(5,9); b=ri(1,a-1); ans=a-b; why=W('새 '+a+'마리 중 '+b+'마리가 날아가면 '+a+'−'+b+'='+ans+'마리.', a+' birds, '+b+' fly away → '+a+'−'+b+'='+ans+'.'); return R([WT('새 '+a+'마리 중 '+b+'마리가 날아가면 남은 수',''+a+' birds: '+b+' fly away. Left')],ans,[a,b],why,[a+b,ans+1,ans-1]); }
      a=ri(3,9); b=ri(2,9); ans=a+b; why=W('빨간 공 '+a+'개와 파란 공 '+b+'개 → '+a+'+'+b+'='+ans+'개.', a+' red + '+b+' blue = '+ans+' balls.'); return R([WT('빨간 공 '+a+'개, 파란 공 '+b+'개, 모두 몇 개',''+a+' red balls and '+b+' blue balls. Total')],ans,[a,b],why,[a*b,ans+1,ans-1]);
    }
    if(lv===2){
      form=ri(1,4);
      if(form===1){ a=ri(3,9); b=ri(3,8); c=ri(1,9); ans=a*b-c; why=W('상자에 '+a+'개씩 '+b+'상자 = '+(a*b)+'개, '+c+'개 먹으면 '+(a*b)+'−'+c+'='+ans+'개.', a+'×'+b+'='+(a*b)+', minus '+c+' = '+ans+'.'); return R([WT('한 상자 '+a+'개씩 '+b+'상자, '+c+'개 먹으면 남은 수',''+a+' per box × '+b+' boxes, eat '+c+'. Left')],ans,[a,b,c],why,[a*b+c,ans+c,ans-1]); }
      if(form===2){ p=ri(3,9)*100; a=ri(2,5); e2=ri(1,9)*100; ans=p*a+e2; why=W(p+'원짜리 '+a+'개 = '+(p*a)+'원, '+e2+'원 더해 '+ans+'원.', p+'×'+a+'='+(p*a)+' + '+e2+' = '+ans+' won.'); return R([WT(p+'원짜리 '+a+'개와 '+e2+'원, 모두 얼마',''+a+' items at '+p+' won plus '+e2+' won. Total')],ans,[p,a,e2],why,[p*a,ans+100,ans-100]); }
      if(form===3){ b=ri(3,8); a=ri(3,9); total=a*b; ans=a; why=W(total+'명을 '+b+'명씩 묶으면 '+total+'÷'+b+'='+ans+'모둠.', total+'÷'+b+'='+ans+' groups.'); return R([WT(total+'명이 '+b+'명씩 한 모둠이면 모두 몇 모둠',''+total+' students in groups of '+b+'. How many groups')],ans,[a,b,total],why,[total-b,ans+1,ans-1]); }
      a=ri(3,9); b=ri(3,9); if(a===b) b=a+1; ans=Math.abs(a-b); why=W('귤 '+b+'개 − 사과 '+a+'개 = '+ans+'개 더 많아요.', b+'−'+a+'='+ans+' more.'); return R([WT('사과 '+a+'개, 귤 '+b+'개, 귤이 몇 개 더 많은가',''+a+' apples and '+b+' oranges. How many more oranges')],ans,[a,b],why,[a+b,ans+1,ans-1]);
    }
    if(lv===3){
      form=ri(1,5);
      if(form===1){ p=ri(2,9)*1000; d=pick([10,20,25,30,40,50]); ans=p*(100-d)/100; why=W('할인 후 가격 = '+p+'×(100−'+d+')% = '+ans+'원.', p+'×(100−'+d+')% = '+ans+' won.'); return R([WT('정가 '+p+'원에서 '+d+'% 할인하면 얼마','Price '+p+' won, '+d+'% off. Sale price')],ans,[p,d],why,[p*d/100,p,ans-d]); }
      if(form===2){ s=ri(40,90); m=ri(3,8); ans=s*m; why=W('1분에 '+s+'m씩 '+m+'분 → '+s+'×'+m+'='+ans+'m.', s+'m per minute × '+m+' minutes = '+ans+'m.'); return R([WT('1분에 '+s+'m씩 '+m+'분 동안 가는 거리(m)','Goes '+s+'m per minute for '+m+' minutes. Distance in m')],ans,[s,m],why,[s+m,s*m+10,ans-s]); }
      if(form===3){ a=ri(3,8); price=a*ri(1,9)*100; b=ri(3,9); ans=price/a*b; why=W('1개 값 = '+price+'÷'+a+'='+(price/a)+'원 → ×'+b+' = '+ans+'원.', 'Each costs '+price+'÷'+a+'='+(price/a)+', ×'+b+'='+ans+' won.'); return R([WT(a+'개에 '+price+'원인 과자 '+b+'개의 가격',''+a+' snacks cost '+price+' won. Price of '+b+' snacks')],ans,[a,price,b],why,[price*b/a,price,ans-price]); }
      if(form===4){ total=ri(30,120); c=ri(10,total-5); ans=total-c; why=W('남은 쪽 = 전체 − 읽은 쪽 = '+total+'−'+c+'='+ans+'쪽.', total+'−'+c+'='+ans+' pages left.'); return R([WT('전체 '+total+'쪽 중 '+c+'쪽 읽으면 남은 쪽','Read '+c+' of '+total+' pages. Pages left')],ans,[total,c],why,[total+c,ans+10,ans-1]); }
      a=ri(2,5); c=ri(3,9); total=a*c; ans=c; why=W('리본을 '+a+'cm씩 자르면 '+total+'÷'+a+'='+ans+'조각.', total+'÷'+a+'='+ans+' pieces.'); return R([WT('길이 '+total+'cm 리본을 '+a+'cm씩 자르면 몇 조각','Cut a '+total+'cm ribbon into '+a+'cm pieces. How many pieces')],ans,[a,c,total],why,[total-a,ans+1,ans-1]);
    }
    /* 도전(4): 여러 단계 문장제 */
    form=ri(1,5);
    if(form===1){
      ad=ri(2,4)*500; ch=ri(5,9)*100; a=ri(2,5); c2=ri(2,6); ans=a*ad+c2*ch;
      why=W('어른 '+a+'명 '+ad+'원 = '+(a*ad)+', 어린이 '+c2+'명 '+ch+'원 = '+(c2*ch)+' → '+ans+'원.', 'Adults '+a+'×'+ad+'='+(a*ad)+', children '+c2+'×'+ch+'='+(c2*ch)+' → '+ans+' won.');
      return R([WT('어른 '+a+'명('+ad+'원)과 어린이 '+c2+'명('+ch+'원) 입장료 합계','Admission: '+a+' adults ('+ad+' won) and '+c2+' children ('+ch+' won). Total')],ans,[ad,ch,a,c2],why,[(a+c2)*ad,a*ad+c2*ch+100,a*ad]);
    }
    if(form===2){
      var L=ri(2,3), ml=pick([200,250,500]); while(L*1000%ml!==0) ml=250; ans=L*1000/ml;
      why=W('1L = 1000mL → '+L+'L = '+(L*1000)+'mL, '+ml+'mL씩 나누면 '+(L*1000)+'÷'+ml+'='+ans+'컵.', '1L=1000mL: '+(L*1000)+'÷'+ml+'='+ans+' cups.');
      return R([WT('물 '+L+'L를 '+ml+'mL 컵으로 나누면 몇 컵',''+L+'L of water into '+ml+'mL cups. How many cups')],ans,[L,ml],why,[L*1000-ml,ans+1,ans-1]);
    }
    if(form===3){
      m=pick([0,30]); s=m?ri(20,40)*2:ri(40,80); h=ri(2,5); ans=s*h+(m?s*m/60:0);
      why=W('시속 '+s+'km는 1분에 '+(s/60)+'km → '+(h*60+m)+'분 = '+ans+'km.', s+'km/h for '+h+'h '+m+'min = '+ans+'km.');
      return R([WT('시속 '+s+'km로 '+h+'시간 '+m+'분 달리면 거리(km)','At '+s+'km/h for '+h+'h '+m+'min. Distance in km')],ans,[s,h,m],why,[s*h,ans+10,ans-s]);
    }
    if(form===4){
      p=ri(4,7)*2000; d=pick([10,20,25,30]); e2=10; ans=p*(100-d)/100*90/100;
      why=W('1차 할인: '+p+'×'+(100-d)+'% = '+(p*(100-d)/100)+'원, 2차 10% 할인 → '+ans+'원.', 'After '+d+'% off: '+(p*(100-d)/100)+', then 10% more → '+ans+' won.');
      return R([WT('정가 '+p+'원, '+d+'% 할인 후 10% 한 번 더 할인하면','Price '+p+' won: '+d+'% off, then another 10% off')],ans,[p,d],why,[p*(100-d-e2)/100,p*(100-d)/100,p]);
    }
    a=ri(2,5); x=ri(4,12); c=ri(3,15); d=a*x-c; if(d<1){ a=2; x=6; c=3; d=9; }
    why=W('거꾸로: '+d+'+'+c+'='+(a*x)+', '+(a*x)+'÷'+a+'='+x+'.', 'Work backwards: '+d+'+'+c+'='+(a*x)+', ÷'+a+'='+x+'.');
    return R([WT('어떤 수의 '+a+'배에서 '+c+'를 빼니 '+d+', 어떤 수는','A number × '+a+' minus '+c+' equals '+d+'. What is the number')],x,[a,c,d],why,[d+a*c,x+1,x-1]);
  }

  var GEN={ add:gAdd, sub:gSub, mix:gMix, mul:gMul, div:gDiv, mdiv:gMDiv, frac:gFrac,
            dec:gDec, pat:gPat, shape:gShape, ratio:gRatio, eq:gEq, app:gApp };

  /* 전체 랜덤 — 난이도별 가중치(합 100) */
  var ALLPOOL={
    low:  [['add',18],['sub',18],['mix',8],['mul',14],['div',10],['frac',8],['dec',8],['pat',6],['shape',4],['eq',3],['app',3]],
    mid:  [['add',14],['sub',14],['mix',8],['mul',14],['div',10],['mdiv',5],['frac',10],['dec',8],['pat',5],['shape',5],['ratio',3],['eq',2],['app',2]],
    high: [['add',8],['sub',8],['mix',6],['mul',8],['div',8],['mdiv',4],['frac',10],['dec',10],['pat',6],['shape',8],['ratio',7],['eq',6],['app',7],['paren',4]],
    chal: [['add',5],['sub',5],['mix',5],['mul',6],['div',6],['mdiv',3],['frac',10],['dec',10],['pat',7],['shape',10],['ratio',8],['eq',9],['app',10],['paren',6]]
  };
  function pickAllKind(lv){
    var pool=ALLPOOL[lv]||ALLPOOL.mid, tot=0, i, r;
    for(i=0;i<pool.length;i++) tot+=pool[i][1];
    r=Math.random()*tot;
    for(i=0;i<pool.length;i++){ r-=pool[i][1]; if(r<0) return pool[i][0]; }
    return 'add';
  }

  function eq(a,b){ return a.n*b.d === b.n*a.d; }
  /* 오답은 정답 근처에서 '그럴듯하게' 만든다.
     - 작은 수(|ans|<=20): ±1~±4 / 큰 수: ±1,±2,±10(받아올림 실수),±20, 자리 바꿈
     - 분수: 분자 ±1/±2, 분모 ±1 등 가까운 값만
     - wrongs(생성기가 준 대표 실수): 자리 올림 누락·공식 혼동·할인액 같은
       '왜 틀렸는지'에 해당하는 값을 후보에 먼저 섞는다 */
  function makeChoices(ans,isFrac,nums,kind,wrongs){
    var out=[ans], pool=[], i;
    var A=ans.d?ans.n/ans.d:ans.n;
    var mag=Math.abs(A);
    function ok(r){
      if(!(r.d>0)) return false;
      var v=r.n/r.d;
      if(Math.abs(v)>1000000) return false;
      if(ans.n>0 && r.n<=0) return false;
      if(ans.n<0 && r.n>=0) return false;
      if(ans.n===0 && r.n<=0) return false;
      if(isFrac) return Math.abs(v-A) <= Math.max(0.8, mag*0.42);
      return Math.abs(v-A) <= Math.max(4, mag*0.45);
    }
    function push(n,d){
      if(d<=0||d>180||n===0) return;
      var r=rat(n,d);
      if(!ok(r)) return;
      for(var q=0;q<pool.length;q++) if(eq(pool[q],r)) return;
      pool.push(r);
    }
    if(wrongs){
      for(i=0;i<wrongs.length;i++){
        var wv=wrongs[i];
        if(wv===null||wv===undefined||!isFinite(wv)) continue;
        if(typeof wv==='number') push(Math.round(wv),1);
      }
    }
    if(isFrac){
      var cands=[
        [ans.n+1,ans.d],[ans.n-1,ans.d],[ans.n+2,ans.d],[ans.n-2,ans.d],
        [ans.n,ans.d+1],[ans.n,ans.d-1],[ans.n,ans.d+2],
        [ans.n+1,ans.d+1],[ans.n-1,ans.d+1],[ans.n+2,ans.d+2],
        [ans.n+ans.d,ans.d*2],[ans.n-ans.d,ans.d*2]
      ];
      for(i=0;i<cands.length;i++) push(cands[i][0],cands[i][1]);
    } else {
      var N=ans.n, offs;
      if(mag<=20){
        offs=[1,-1,2,-2,3,-3,4,-4];
      } else {
        offs=[1,-1,2,-2,10,-10,20,-20,11,-11];
        if(mag>60) offs.push(Math.round(mag*0.1),-Math.round(mag*0.1));
        var sN=String(Math.abs(N)), rev=sN.split('').reverse().join('');
        if(rev.length===sN.length && rev.charAt(0)!=='0'){
          var rv=parseInt(rev,10);
          if(rv!==Math.abs(N)) offs.push((N<0?-rv:rv)-N);
        }
      }
      for(i=0;i<offs.length;i++) push(N+offs[i],1);
      /* 곱셈/나눗셈: 인수를 한 번 더/덜 곱한 실수 */
      if(kind==='mul'||kind==='div'||kind==='mdiv'){
        var ns=nums||[];
        for(i=0;i<ns.length;i++){
          var f=Math.abs(ns[i]);
          if(f>=2&&f<=60){ push(N+f,1); push(N-f,1); }
        }
      }
    }
    for(i=pool.length-1;i>0;i--){ var j=ri(0,i); var t=pool[i]; pool[i]=pool[j]; pool[j]=t; }
    for(var k=0;k<pool.length && out.length<3;k++){
      var c=pool[k], dup=false;
      for(var m=0;m<out.length;m++) if(eq(out[m],c)){ dup=true; break; }
      if(!dup) out.push(c);
    }
    /* 예비: 그래도 3개가 안 되면 가까운 값으로 채운다 */
    var fb=[], kk;
    for(kk=1;kk<=8;kk++){
      if(isFrac){
        fb.push([ans.n+kk,ans.d],[ans.n-kk,ans.d],[ans.n,ans.d+kk],[ans.n+kk,ans.d+kk],
                [ans.n*2+kk,ans.d*2],[ans.n*2-kk,ans.d*2],[ans.n+kk,ans.d*2]);
      } else {
        fb.push([ans.n+kk,1],[ans.n-kk,1]);
      }
    }
    for(kk=0;kk<fb.length && out.length<3;kk++){
      var cd=rat(fb[kk][0],fb[kk][1]);
      if(!ok(cd)) continue;
      var dup2=false;
      for(var q2=0;q2<out.length;q2++) if(eq(out[q2],cd)){ dup2=true; break; }
      if(!dup2) out.push(cd);
    }
    for(var z=out.length-1;z>0;z--){ var w=ri(0,z); var tmp=out[z]; out[z]=out[w]; out[w]=tmp; }
    return out;
  }

  /* 소수 정답 전용 보기 만들기 — 소수점 자리를 맞춘 값·한 자리 밀린 값·±0.1/±1 */
  function makeDecChoices(ans, wrongs){
    var D=ans.d, A=ans.n/D, out=[ans], pool=[], i;
    function same(v,r){ return Math.abs(v - r.n/r.d) < 1e-9; }
    function okV(v){
      if(!isFinite(v)) return false;
      if(A>0 && v<=0.0000001) return false;
      if(A<0 && v>=0) return false;
      if(A===0 && v===0) return false;
      if(Math.abs(v-A) < 1e-9) return false;
      if(Math.abs(v-A*10) < 1e-9 || Math.abs(v-A/10) < 1e-9) return true;   /* 소수점 한 자리 밀림 */
      return Math.abs(v-A) <= Math.max(0.5, Math.abs(A)*0.6);
    }
    function pushV(v){
      if(!okV(v)) return;
      var dp=D;
      /* 소수 자릿수를 더 세밀하게 보여야 하는 실수(예: 0.3×0.4=0.12의 0.12)는 D를 그대로 쓴다 */
      var n=Math.round(v*dp);
      if(n<=0 && A>0) return;
      for(var q=0;q<pool.length;q++) if(Math.abs(pool[q].n/pool[q].d - v) < 1e-9) return;
      pool.push({ n:n, d:dp, dec:true });
    }
    if(wrongs){ for(i=0;i<wrongs.length;i++) if(typeof wrongs[i]==='number') pushV(wrongs[i]); }
    pushV(A+0.1); pushV(A-0.1); pushV(A+0.2); pushV(A-0.2); pushV(A+1); pushV(A-1); pushV(A+2); pushV(A-2); pushV(A+0.5); pushV(A-0.5);
    if(A*10<100) pushV(A*10); pushV(A/10);
    if(D===100){ pushV(A+0.01); pushV(A-0.01); pushV(A+0.05); pushV(A-0.05); }
    for(i=pool.length-1;i>0;i--){ var j=ri(0,i); var t=pool[i]; pool[i]=pool[j]; pool[j]=t; }
    for(var k=0;k<pool.length && out.length<3;k++){
      var c=pool[k], dup=false;
      for(var m=0;m<out.length;m++) if(same(c.n/c.d,out[m])){ dup=true; break; }
      if(!dup) out.push(c);
    }
    /* 예비: 1/D 간격으로 가까운 값 채우기 */
    var step=1/D, kk=1;
    while(out.length<3 && kk<=200){
      var cands=[A+step*kk, A-step*kk];
      for(var cc=0;cc<cands.length && out.length<3;cc++){
        var v=cands[cc]; if(!okV(v)) continue;
        var n2=Math.round(v*D), dup3=false;
        for(var q3=0;q3<out.length;q3++) if(same(n2/D,out[q3])){ dup3=true; break; }
        if(!dup3) out.push({ n:n2, d:D, dec:true });
      }
      kk++;
    }
    while(out.length<3){ out.push({ n:ans.n+out.length, d:D, dec:true }); }
    for(var z=out.length-1;z>0;z--){ var w=ri(0,z); var tmp=out[z]; out[z]=out[w]; out[w]=tmp; }
    return out;
  }

  function make(kind,level){
    if(level==='master') level='high';      /* 없어진 마스터 난이도의 옛 기록·설정은 '고'로 */
    if(!LVI[level]) level='mid';
    var k, p, lv=LVI[level], r;
    if(kind==='all'){
      k=pickAllKind(lv);
      p=(k==='paren')?gParen(lv):GEN[k](lv);
    } else {
      k = GEN[kind]?kind:'add';
      p = GEN[k](lv);
    }
    var tokens = p.tokens.slice();
    if(!p.noEq){ tokens.push(O('='), O('?')); }
    var choices = p.ans.dec ? makeDecChoices(p.ans, p.wrongs) : makeChoices(p.ans, !!p.frac, p.nums, k, p.wrongs);
    var why=p.why||{ ko:'', en:'' };
    return { kind:k, level:level, levelNo:lv, tokens:tokens, ans:p.ans, choices:choices,
             frac:!!p.frac, dec:!!(p.ans&&p.ans.dec), nums:(p.nums||[]).slice(),
             parens:(p.tokens.length && p.tokens[0].k==='s' && p.tokens[0].v==='('),
             why:why.ko||'', whyEn:why.en||'', noEq:!!p.noEq };
  }

  function toHTML(tokens){
    var out='', i, t;
    for(i=0;i<tokens.length;i++){
      t=tokens[i];
      if(t.k==='f') out+='<span class="fr"><b>'+t.n+'</b><i></i><b>'+t.d+'</b></span>';
      else if(t.k==='w') out+='<span class="tk word">'+esc(isKR()?t.ko:t.en)+'</span>';
      else if(t.k==='n') out+='<span class="tk">'+esc(t.v)+'</span>';
      else if(t.v==='('||t.v===')') out+='<span class="tk paren">'+esc(t.v)+'</span>';
      else out+='<span class="tk'+(t.v==='?'?' qm':'')+'">'+esc(t.v)+'</span>';
    }
    return out;
  }
  function ratHTML(r){
    if(r.dec) return '<span class="tk">'+esc(fmtDec(r.n,r.d))+'</span>';
    return toHTML(r.d===1?[T(r.n)]:[FR(r.n,r.d)]);
  }
  function kindLabel(id){
    if(id==='paren') return 'ALL';
    for(var i=0;i<KINDS.length;i++) if(KINDS[i].id===id){
      var K=KINDS[i];
      return isKR()?(K.labelKo||K.label):(K.labelEn||K.label);
    }
    return id;
  }
  function kindName(id){
    if(id==='paren') return isKR()?'전체 랜덤':'All mixed';
    for(var i=0;i<KINDS.length;i++) if(KINDS[i].id===id){
      var K=KINDS[i];
      return isKR()?(K.name||K.label):(K.en||K.label);
    }
    return id;
  }
  function levelLabel(id){
    if(id==='master') return 'Hard';
    for(var i=0;i<LEVELS.length;i++) if(LEVELS[i].id===id) return LEVELS[i].label;
    return id;
  }
  function hasWord(tokens){
    for(var i=0;i<tokens.length;i++) if(tokens[i].k==='w') return true;
    return false;
  }

  return { make:make, toHTML:toHTML, ratHTML:ratHTML, kindLabel:kindLabel, kindName:kindName, levelLabel:levelLabel,
           hasWord:hasWord, decText:fmtDec,
           KINDS:KINDS, LEVELS:LEVELS, rat:rat, eq:eq,
           _gen:{ add:gAdd,sub:gSub,mix:gMix,mul:gMul,div:gDiv,mdiv:gMDiv,frac:gFrac,dec:gDec,pat:gPat,shape:gShape,ratio:gRatio,eq:gEq,app:gApp } };
})();
