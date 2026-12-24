#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v50 1단계: 문제 생성기·해설·오답 라벨 정확도 및 한국어 조사 패치."""
import io, sys

PATH = '/workspace/work/tmp-mr-v50/math-racing/index.html'
n = io.open(PATH, encoding='utf-8').read()
DONE = []

def rep(old, new, cnt=1, tag=''):
    global n
    c = n.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d :: %r' % (tag, c, cnt, old[:120])
    n = n.replace(old, new, cnt)
    DONE.append(tag)

# ---------- helpers: J / JB / smallAddWhy ----------
rep(
"  function X(v, ko, en){ return { v:v, ko:ko, en:en }; }          /* v49: 라벨이 붙은 오답 후보 */\n  function XF(n, d, ko, en){ return { n:n, d:d, ko:ko, en:en }; }",
"  function X(v, ko, en){ return { v:v, ko:ko, en:en }; }          /* v49: 라벨이 붙은 오답 후보 */\n  function XF(n, d, ko, en){ return { n:n, d:d, ko:ko, en:en }; }\n"
"  /* v50: 숫자 바로 뒤 한국어 조사를 한글 읽기 받침으로 고른다 (2·4·5·9=받침 없음, 1·7·8=ㄹ, 그 밖=받침) */\n"
"  function J(v, kind){ var m=String(v).match(/(\\d)(?:\\.\\d+)?$/); if(!m) return kind=='으로'?'로':kind=='와'?'와':kind; var d=+m[1], cls=(d===2||d===4||d===5||d===9)?0:((d===1||d===7||d===8)?1:2);\n"
"    if(kind==='을') return cls===0?'를':'을'; if(kind==='이') return cls===0?'가':'이'; if(kind==='은') return cls===0?'는':'은';\n"
"    if(kind==='으로') return cls===2?'으로':'로'; if(kind==='와') return cls===0?'와':'과'; return kind; }\n"
"  function JB(v, kind){ return v+J(v, kind); }\n"
"  /* v50: 받아올림 없는 한 자리 덧셈 해설 — 두 배·10 짝을 문제에 맞게 고른다 */\n"
"  function smallAddWhy(a,b){ var res=a+b, need=10-a;\n"
"    if(res===10) return W('10 짝: '+a+'+'+b+'=10! 한 번에 외워 두면 빨라요.', '10-pair: '+a+'+'+b+'=10! Memorise this pair.');\n"
"    if(res>10) return W('10 짝: '+a+'+'+need+'=10, 남은 '+JB(b-need,'을')+' 더해 '+res+'.', 'Make 10: '+a+'+'+need+'=10, then +'+(b-need)+' → '+res+'.');\n"
"    if(a===b) return W(JB(a,'을')+' 두 번 더하면 '+a+'의 2배! '+a+'+'+a+'='+res+'.', 'Double '+a+' → '+res+' ('+a+'+'+a+').');\n"
"    if(a>=5) return W(a+'에서 '+b+'칸 더 세면 '+res+'. '+a+'+'+(10-a)+'=10 짝을 기억하면 빨라요.', 'Count '+b+' more from '+a+' → '+res+'. Remember the 10-pair '+a+'+'+(10-a)+'.');\n"
"    return W(a+'에서 '+b+'칸 더 세면 '+res+'. '+b+'+'+b+'='+(b+b)+' (2배)와도 비교해 봐요.', 'Count '+b+' more from '+a+' → '+res+'. Compare with the double '+b+'+'+b+'='+(b+b)+'.');\n"
"  }",
1, 'helpers-J-JB-smallAddWhy')

# ---------- gAdd ----------
rep(
"      if(res<10) why=W(a+'에서 '+b+'칸 더 세면 '+res+'. '+a+'+'+(10-a)+'=10 짝을 기억하면 빨라요.', 'Count '+b+' more from '+a+' → '+res+'. Remember the 10-pair '+a+'+'+(10-a)+'.');\n"
"      else if(res===10) why=W('10 짝: '+a+'+'+b+'=10! 한 번에 외워 두면 빨라요.', '10-pair: '+a+'+'+b+'=10! Memorise this pair.');\n"
"      else { need=10-a; why=W('10 짝: '+a+'+'+need+'=10, 남은 '+(b-need)+'를 더해 '+res+'.', 'Make 10: '+a+'+'+need+'=10, then +'+(b-need)+' → '+res+'.'); }",
"      why=smallAddWhy(a,b);",
1, 'gAdd-lv1-why')

rep(
"        aw=[X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-10,'받아올림한 10을 더하지 않았어요 (받아올림 누락)','Forgot the carry of 10'), X(res+1,'하나 더 세었어요','Counted one too many')];",
"        var carA=((a%10)+(b%10)>=10);\n"
"        aw=[X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-10, carA?'받아올림한 10을 더하지 않았어요 (받아올림 누락)':'십의 자리를 하나 덜 세었어요', carA?'Forgot the carry of 10':'Counted the tens one too few'), X(res+1,'하나 더 세었어요','Counted one too many')];",
1, 'gAdd-lv2-branch1')

rep(
"X(res+1,'하나 더 세었어요','Counted one too many'), X(res-10,'10 짝을 만들지 않고 그냥 더했어요','Did not make a 10-pair')]);",
"X(res+1,'하나 더 세었어요','Counted one too many'), X(res-10,'십의 자리를 하나 덜 세었어요','Counted the tens one too few')]);",
1, 'gAdd-lv2-branch2')

rep(
"        return R([T(a),O('+'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-10,'받아올림한 10을 더하지 않았어요 (받아올림 누락)','Forgot the carry of 10'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
"        var car3=((a%10)+(b%10)+(c%10)>=10);\n"
"        return R([T(a),O('+'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-10, car3?'받아올림한 10을 더하지 않았어요 (받아올림 누락)':'십의 자리를 하나 덜 세었어요', car3?'Forgot the carry of 10':'Counted the tens one too few'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
1, 'gAdd-lv3-branch1')

rep(
"      why=colAddWhy(a,b);\n      return R([T(a),O('+'),T(b)],res,[a,b],why,[X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry'), X(res+100,'백의 자리 받아올림을 두 번 더했어요','Added the hundreds carry twice'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
"      why=colAddWhy(a,b);\n      var carH=((a%100)+(b%100)>=100);\n      return R([T(a),O('+'),T(b)],res,[a,b],why,[X(res-100, carH?'백의 자리 받아올림을 빠뜨렸어요':'백의 자리를 하나 덜 세었어요', carH?'Missed the hundreds carry':'Counted the hundreds one too few'), X(res+100, carH?'백의 자리 받아올림을 두 번 더했어요':'백의 자리를 하나 더 세었어요', carH?'Added the hundreds carry twice':'Counted the hundreds one too many'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
1, 'gAdd-lv3-branch2')

rep(
"      why=colAddWhy(a,b);\n      return R([T(a),O('+'),T(b)],res,[a,b],why,[X(res+100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry'), X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
"      why=colAddWhy(a,b);\n      var carH4=((a%100)+(b%100)>=100);\n      return R([T(a),O('+'),T(b)],res,[a,b],why,[X(res+100, carH4?'백의 자리 받아올림을 두 번 더했어요':'백의 자리를 하나 더 세었어요', carH4?'Added the hundreds carry twice':'Counted the hundreds one too many'), X(res-100, carH4?'백의 자리 받아올림을 빠뜨렸어요':'백의 자리를 하나 덜 세었어요', carH4?'Missed the hundreds carry':'Counted the hundreds one too few'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
1, 'gAdd-lv4-branch1')

rep(
"    why=W('어림 '+ea+'+'+eb+'+'+ec+'='+(ea+eb+ec)+', 정확히 '+a+'+'+b+'='+(a+b)+', +'+c+'='+res+'.', 'Estimate '+ea+'+'+eb+'+'+ec+'='+(ea+eb+ec)+'; exact '+a+'+'+b+'='+(a+b)+', +'+c+'='+res+'.');\n"
"    return R([T(a),O('+'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry'), X(res+100,'백의 자리 받아올림을 두 번 더했어요','Added the hundreds carry twice'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
"    why=W('어림 '+ea+'+'+eb+'+'+ec+'='+(ea+eb+ec)+', 정확히 '+a+'+'+b+'='+(a+b)+', +'+c+'='+res+'.', 'Estimate '+ea+'+'+eb+'+'+ec+'='+(ea+eb+ec)+'; exact '+a+'+'+b+'='+(a+b)+', +'+c+'='+res+'.');\n"
"    var car3c=((a%100)+(b%100)+(c%100)>=100);\n"
"    return R([T(a),O('+'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(res-100, car3c?'백의 자리 받아올림을 빠뜨렸어요':'백의 자리를 하나 덜 세었어요', car3c?'Missed the hundreds carry':'Counted the hundreds one too few'), X(res+100, car3c?'백의 자리 받아올림을 두 번 더했어요':'백의 자리를 하나 더 세었어요', car3c?'Added the hundreds carry twice':'Counted the hundreds one too many'), X(res+10,'십의 자리를 하나 더 세었어요','Counted the tens one too many'), X(res-1,'일의 자리에서 1만큼 덜 더했어요','Added one less in the ones place')]);",
1, 'gAdd-lv4-branch2')

# ---------- gSub ----------
rep(
"      why=W(a+'에서 '+b+'칸 거꾸로 세면 '+res+'. '+b+'+'+res+'='+a+'로 확인!', 'Count back '+b+' from '+a+' → '+res+'. Check: '+b+'+'+res+'='+a+'.');",
"      why=W(a+'에서 '+b+'칸 거꾸로 세면 '+res+'. '+b+'+'+res+'='+JB(a,'으로')+' 확인!', 'Count back '+b+' from '+a+' → '+res+'. Check: '+b+'+'+res+'='+a+'.');",
2, 'sub+mix-lv1-why-josa')

rep(
"      if(Math.random()<0.55){ a=ri(35,98); b=ri(12,a-10); res=a-b; return R([T(a),O('−'),T(b)],res,[a,b],subTip(a,b),[X(res+10,'받아내림(10을 빌려오기)을 하지 않았어요','Did not borrow 10 from the tens place'), X(res-10,'십의 자리를 하나 더 뺐어요','Subtracted one ten too many'), X(res+1,'하나 덜 뺐어요','Subtracted one less'), X(res-1,'하나 더 뺐어요','Subtracted one too many')]); }",
"      if(Math.random()<0.55){ a=ri(35,98); b=ri(12,a-10); res=a-b; var br2=((a%10)<(b%10)); return R([T(a),O('−'),T(b)],res,[a,b],subTip(a,b),[X(res+10, br2?'받아내림(10을 빌려오기)을 하지 않았어요':'십의 자리를 하나 덜 뺐어요', br2?'Did not borrow 10 from the tens place':'Subtracted one ten too few'), X(res-10,'십의 자리를 하나 더 뺐어요','Subtracted one ten too many'), X(res+1,'하나 덜 뺐어요','Subtracted one less'), X(res-1,'하나 더 뺐어요','Subtracted one too many')]); }",
1, 'gSub-lv2-branch1')

rep(
"        return R([T(a),O('−'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(res+b,'첫 뺄셈만 하고 멈췄어요','Stopped after the first subtraction'), X(res+10,'받아내림을 하지 않았어요','Missed a borrow of 10'), X(res-1,'하나 더 뺐어요','Subtracted one too many'), X(res+1,'하나 덜 뺐어요','Subtracted one less')]);",
"        var br3=((a%10)<(b%10))||(((a-b)%10)<(c%10));\n"
"        return R([T(a),O('−'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(res+b,'첫 뺄셈만 하고 멈췄어요','Stopped after the first subtraction'), X(res+10, br3?'받아내림을 하지 않았어요':'십의 자리를 하나 덜 뺐어요', br3?'Missed a borrow of 10':'Subtracted one ten too few'), X(res-1,'하나 더 뺐어요','Subtracted one too many'), X(res+1,'하나 덜 뺐어요','Subtracted one less')]);",
1, 'gSub-lv3-branch1')

rep(
"      why=colSubWhy(a,b);\n      return R([T(a),O('−'),T(b)],res,[a,b],why,[X(res+100,'백의 자리에서 받아내림하지 않았어요','Did not borrow from the hundreds place'), X(res-100,'백의 자리에서 10을 빌려 내림한 뒤 백을 하나 더 뺐어요','Subtracted one hundred too many'), X(res+10,'받아내림(10을 빌려오기)을 하지 않았어요','Did not borrow 10 from the tens place'), X(res-1,'일의 자리에서 1만큼 덜 뺐어요','Subtracted one less in the ones place')]);",
"      why=colSubWhy(a,b);\n"
"      var sb1=((a%10)<(b%10)), sb10=((Math.floor(a/10)%10)-(sb1?1:0) < Math.floor(b/10)%10), sb100=((Math.floor(a/100)-(sb10?1:0)) < Math.floor(b/100));\n"
"      return R([T(a),O('−'),T(b)],res,[a,b],why,[X(res+100, sb100?'백의 자리에서 받아내림하지 않았어요':'백의 자리를 하나 덜 뺐어요', sb100?'Did not borrow from the hundreds place':'Subtracted one hundred too few'), X(res-100, sb100?'백의 자리에서 10을 빌려 내림한 뒤 백을 하나 더 뺐어요':'백의 자리를 하나 더 뺐어요', sb100?'Subtracted one hundred too many':'Subtracted one hundred too many'), X(res+10, sb1?'받아내림(10을 빌려오기)을 하지 않았어요':'십의 자리를 하나 덜 뺐어요', sb1?'Did not borrow 10 from the tens place':'Subtracted one ten too few'), X(res-1,'일의 자리에서 1만큼 더 뺐어요','Subtracted one too many in the ones place')]);",
1, 'gSub-lv3-branch2')

rep(
"      why=colSubWhy(a,b);\n      return R([T(a),O('−'),T(b)],res,[a,b],why,[X(res+1000,'천의 자리에서 받아내림하지 않았어요','Did not borrow from the thousands place'), X(res+100,'백의 자리에서 받아내림하지 않았어요','Did not borrow from the hundreds place'), X(res-100,'십의 자리에서 받아내림 후 100을 더 뺐어요','Subtracted one hundred too many'), X(res-1,'일의 자리에서 1만큼 덜 뺐어요','Subtracted one less in the ones place')]);",
"      why=colSubWhy(a,b);\n"
"      var tb1=((a%10)<(b%10)), tb10=((Math.floor(a/10)%10)-(tb1?1:0) < Math.floor(b/10)%10), tb100=((Math.floor(a/100)%10)-(tb10?1:0) < Math.floor(b/100)%10), tb1000=((Math.floor(a/1000)-(tb100?1:0)) < Math.floor(b/1000));\n"
"      return R([T(a),O('−'),T(b)],res,[a,b],why,[X(res+1000, tb1000?'천의 자리에서 받아내림하지 않았어요':'천의 자리를 하나 덜 뺐어요', tb1000?'Did not borrow from the thousands place':'Subtracted one thousand too few'), X(res+100, tb100?'백의 자리에서 받아내림하지 않았어요':'백의 자리를 하나 덜 뺐어요', tb100?'Did not borrow from the hundreds place':'Subtracted one hundred too few'), X(res-100, tb100?'백의 자리에서 10을 빌려 내림한 뒤 백을 하나 더 뺐어요':'백의 자리를 하나 더 뺐어요', 'Subtracted one hundred too many'), X(res-1,'일의 자리에서 1만큼 더 뺐어요','Subtracted one too many in the ones place')]);",
1, 'gSub-lv4-branch1')

rep(
"    return R([T(a),O('−'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(res+b,'첫 뺄셈만 하고 멈췄어요','Stopped after the first subtraction'), X(res+100,'백의 자리에서 받아내림하지 않았어요','Did not borrow from the hundreds place'), X(res-1,'하나 더 뺐어요','Subtracted one too many'), X(res+1,'하나 덜 뺐어요','Subtracted one less')]);",
"    var zb=(((a%100)<(b%100))||(((a-b)%100)<(c%100)));\n"
"    return R([T(a),O('−'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(res+b,'첫 뺄셈만 하고 멈췄어요','Stopped after the first subtraction'), X(res+100, zb?'백의 자리에서 받아내림하지 않았어요':'백의 자리를 하나 덜 뺐어요', zb?'Did not borrow from the hundreds place':'Subtracted one hundred too few'), X(res-1,'하나 더 뺐어요','Subtracted one too many'), X(res+1,'하나 덜 뺐어요','Subtracted one less')]);",
1, 'gSub-lv4-branch2')

# ---------- gMix ----------
rep(
"      if(Math.random()<0.5){ res=a+b; why=W('더하기: '+a+'+'+b+'='+res+'.', 'Add: '+a+'+'+b+'='+res+'.'); return R([T(a),O('+'),T(b)],res,[a,b],why,[X(res-1,'하나 덜 더했어요','Added one too few'), X(res+1,'하나 더 더했어요','Added one too many'), X(Math.abs(a-b),'빼기로 착각했어요','Subtracted instead of adding')]); }",
"      if(Math.random()<0.5){ why=smallAddWhy(a,b); return R([T(a),O('+'),T(b)],res,[a,b],why,[X(res-1,'하나 덜 더했어요','Added one too few'), X(res+1,'하나 더 더했어요','Added one too many'), X(Math.abs(a-b),'빼기로 착각했어요','Subtracted instead of adding')]); }",
1, 'gMix-lv1-addwhy')

rep(
"        return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(a+b,'마지막 뺄셈을 하지 않고 멈췄어요','Stopped before the last subtraction'), X(res+c,'뺄셈 대신 더했어요 (부호 착각)','Added instead of subtracting (sign slip)'), X(res+1,'하나 덜 뺐어요','Subtracted one less'), X(res-1,'하나 더 뺐어요','Subtracted one too many')]);",
"        return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(a+b,'마지막 뺄셈을 하지 않고 멈췄어요','Stopped before the last subtraction'), X(a+b+c,'뺄셈 대신 더했어요 (부호 착각)','Added instead of subtracting (sign slip)'), X(res+1,'하나 덜 뺐어요','Subtracted one less'), X(res-1,'하나 더 뺐어요','Subtracted one too many')]);",
1, 'gMix-lv2-branch1')

rep(
"      return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(a-b,'마지막 덧셈을 하지 않고 멈췄어요','Stopped before the last addition'), X(res-c,'덧셈 대신 뺐어요 (부호 착각)','Subtracted instead of adding (sign slip)'), X(res+1,'하나 더했어요','Added one too many'), X(res-1,'하나 덜 더했어요','Added one too few')]);",
"      return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(a-b,'마지막 덧셈을 하지 않고 멈췄어요','Stopped before the last addition'), X(a-b-c>0?a-b-c:res+1,'덧셈 대신 뺐어요 (부호 착각)','Subtracted instead of adding (sign slip)'), X(res+1,'하나 더했어요','Added one too many'), X(res-1,'하나 덜 더했어요','Added one too few')]);",
1, 'gMix-lv2-branch2')

rep(
"        return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(a+b,'마지막 뺄셈을 하지 않고 멈췄어요','Stopped before the last subtraction'), X(res+c,'뺄셈 대신 더했어요 (부호 착각)','Added instead of subtracting (sign slip)'), X(res+10,'받아내림을 하지 않았어요','Missed a borrow of 10'), X(res-10,'받아올림한 10을 더하지 않았어요','Forgot the carry of 10')]);",
"        var mc1=((a%10)+(b%10)>=10), mb1=(((a+b)%10)<(c%10));\n"
"        return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(a+b,'마지막 뺄셈을 하지 않고 멈췄어요','Stopped before the last subtraction'), X(a+b+c,'뺄셈 대신 더했어요 (부호 착각)','Added instead of subtracting (sign slip)'), X(res+10, mb1?'받아내림을 하지 않았어요':'십의 자리를 하나 덜 뺐어요', mb1?'Missed a borrow of 10':'Subtracted one ten too few'), X(res-10, mc1?'받아올림한 10을 더하지 않았어요':'십의 자리를 하나 더 뺐어요', mc1?'Forgot the carry of 10':'Subtracted one ten too many')]);",
1, 'gMix-lv3-branch1')

rep(
"      return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(a-b,'마지막 덧셈을 하지 않고 멈췄어요','Stopped before the last addition'), X(res-c,'덧셈 대신 뺐어요 (부호 착각)','Subtracted instead of adding (sign slip)'), X(res-10,'받아올림한 10을 더하지 않았어요','Forgot the carry of 10'), X(res+10,'받아내림을 하지 않았어요','Missed a borrow of 10')]);",
"      var mb2=((a%10)<(b%10)), mc2=((((a-b)%10)+c%10)>=10);\n"
"      return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(a-b,'마지막 덧셈을 하지 않고 멈췄어요','Stopped before the last addition'), X(a-b-c>0?a-b-c:res+1,'덧셈 대신 뺐어요 (부호 착각)','Subtracted instead of adding (sign slip)'), X(res-10, mc2?'받아올림한 10을 더하지 않았어요':'십의 자리를 하나 덜 더했어요', mc2?'Forgot the carry of 10':'Added one ten too few'), X(res+10, mb2?'받아내림을 하지 않았어요':'십의 자리를 하나 덜 뺐어요', mb2?'Missed a borrow of 10':'Subtracted one ten too few')]);",
1, 'gMix-lv3-branch2')

rep(
"      return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(a+b,'마지막 뺄셈을 하지 않고 멈췄어요','Stopped before the last subtraction'), X(res+c,'뺄셈 대신 더했어요 (부호 착각)','Added instead of subtracting (sign slip)'), X(res+100,'백의 자리 받아내림을 빠뜨렸어요','Missed the hundreds borrow'), X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry')]);",
"      var mc4=((a%100)+(b%100)>=100), mb4=(((a+b)%100)<(c%100));\n"
"      return R([T(a),O('+'),T(b),O('−'),T(c)],res,[a,b,c],why,[X(a+b,'마지막 뺄셈을 하지 않고 멈췄어요','Stopped before the last subtraction'), X(a+b+c,'뺄셈 대신 더했어요 (부호 착각)','Added instead of subtracting (sign slip)'), X(res+100, mb4?'백의 자리 받아내림을 빠뜨렸어요':'백의 자리를 하나 덜 뺐어요', mb4?'Missed the hundreds borrow':'Subtracted one hundred too few'), X(res-100, mc4?'백의 자리 받아올림을 빠뜨렸어요':'백의 자리를 하나 더 뺐어요', mc4?'Missed the hundreds carry':'Subtracted one hundred too many')]);",
1, 'gMix-lv4-branch1')

rep(
"    return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(a-b,'마지막 덧셈을 하지 않고 멈췄어요','Stopped before the last addition'), X(res-c,'덧셈 대신 뺐어요 (부호 착각)','Subtracted instead of adding (sign slip)'), X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry'), X(res+100,'백의 자리 받아내림을 빠뜨렸어요','Missed the hundreds borrow')]);",
"    var mb5=((a%100)<(b%100)), mc5=((((a-b)%100)+(c%100))>=100);\n"
"    return R([T(a),O('−'),T(b),O('+'),T(c)],res,[a,b,c],why,[X(a-b,'마지막 덧셈을 하지 않고 멈췄어요','Stopped before the last addition'), X(a-b-c>0?a-b-c:res+1,'덧셈 대신 뺐어요 (부호 착각)','Subtracted instead of adding (sign slip)'), X(res-100, mc5?'백의 자리 받아올림을 빠뜨렸어요':'백의 자리를 하나 덜 더했어요', mc5?'Missed the hundreds carry':'Added one hundred too few'), X(res+100, mb5?'백의 자리 받아내림을 빠뜨렸어요':'백의 자리를 하나 덜 뺐어요', mb5?'Missed the hundreds borrow':'Subtracted one hundred too few')]);",
1, 'gMix-lv4-branch2')

# ---------- gMul ----------
rep(
"      return R([T(a),O('×'),T(b)],res,[a,b],why,[X(a*(b-1),'곱하는 수를 하나 덜 곱했어요 ('+b+' 대신 '+(b-1)+')','Multiplied by one too few'), X(a*(b+1),'곱하는 수를 하나 더 곱했어요 ('+b+' 대신 '+(b+1)+')','Multiplied by one too many'), X(a+b,'곱하지 않고 더했어요','Added instead of multiplying'), X(res-10,'받아올림한 수를 더하지 않았어요 (받아올림 누락)','Forgot to add the carry')]);",
"      var m2c=((a%10)*b>=10);\n"
"      return R([T(a),O('×'),T(b)],res,[a,b],why,[X(a*(b-1),'곱하는 수를 하나 덜 곱했어요 ('+b+' 대신 '+(b-1)+')','Multiplied by one too few'), X(a*(b+1),'곱하는 수를 하나 더 곱했어요 ('+b+' 대신 '+(b+1)+')','Multiplied by one too many'), X(a+b,'곱하지 않고 더했어요','Added instead of multiplying'), X(res-10, m2c?'받아올림한 수를 더하지 않았어요 (받아올림 누락)':'십의 자리를 하나 덜 계산했어요', m2c?'Forgot to add the carry':'One ten too few in the answer')]);",
1, 'gMul-lv2')

rep(
"      var aw4=[X((a%100)*b,'백의 자리 곱을 빠뜨렸어요','Left out the hundreds product'), X(res+b,'곱하는 수를 하나 더 곱했어요 ('+b+' 대신 '+(b+1)+')','Multiplied by one too many'), X(res-b,'곱하는 수를 하나 덜 곱했어요 ('+b+' 대신 '+(b-1)+')','Multiplied by one too few'), X(res-100,'백의 자리 받아올림을 빠뜨렸어요','Missed the hundreds carry')];",
"      var hc4=((a%100)*b>=100);\n"
"      var aw4=[X((a%100)*b,'백의 자리 곱을 빠뜨렸어요','Left out the hundreds product'), X(a*(b+1),'곱하는 수를 하나 더 곱했어요 ('+b+' 대신 '+(b+1)+')','Multiplied by one too many ('+(b+1)+' instead of '+b+')'), X(a*(b-1),'곱하는 수를 하나 덜 곱했어요 ('+b+' 대신 '+(b-1)+')','Multiplied by one too few ('+(b-1)+' instead of '+b+')'), X(res-100, hc4?'백의 자리 받아올림을 빠뜨렸어요':'백의 자리를 하나 덜 계산했어요', hc4?'Missed the hundreds carry':'One hundred too few in the answer')];",
1, 'gMul-lv4-branch1')

# ---------- gDiv ----------
rep(
"      why=W(b+'×'+q+'='+a+'이니 '+a+'÷'+b+'='+q+'. '+b+'에 '+a+'가 되는 수를 구해요.', b+'×'+q+'='+a+', so '+a+'÷'+b+'='+q+'. What times '+b+' makes '+a+'?');",
"      why=W(b+'×'+q+'='+a+'이니 '+a+'÷'+b+'='+q+'. '+b+'에 무엇을 곱하면 '+JB(a,'이')+' 될까요?', b+'×'+q+'='+a+', so '+a+'÷'+b+'='+q+'. What times '+b+' makes '+a+'?');",
1, 'gDiv-lv1-why')

rep(
"      return R([T(a),O('÷'),T(b)],q,[a,b],why,[X(q+1,'곱셈구구를 한 칸 옆으로 봤어요 ('+b+'×'+(q+1)+'='+(b*(q+1))+')','Off by one in the times table'), X(q-1,'곱셈구구를 한 칸 옆으로 봤어요 ('+b+'×'+(q-1)+'='+(b*(q-1))+')','Off by one in the times table'), X(q+10,'몫의 십의 자리를 하나 더 잡았어요','Tens digit of the quotient too high'), X(q-10>0?q-10:q+2,'몫의 십의 자리를 하나 덜 잡았어요','Tens digit of the quotient too low')]);",
"      var dw3=[X(q+1,'곱셈구구를 한 칸 옆으로 봤어요 ('+b+'×'+(q+1)+'='+(b*(q+1))+')','Off by one in the times table'), X(q-1,'곱셈구구를 한 칸 옆으로 봤어요 ('+b+'×'+(q-1)+'='+(b*(q-1))+')','Off by one in the times table'), X(q+10,'몫의 십의 자리를 하나 더 잡았어요','Tens digit of the quotient too high')];\n"
"      dw3.push(q>10?X(q-10,'몫의 십의 자리를 하나 덜 잡았어요','Tens digit of the quotient too low'):X(q+2,'곱셈구구를 두 칸 옆으로 봤어요','Off by two in the times table'));\n"
"      return R([T(a),O('÷'),T(b)],q,[a,b],why,dw3);",
1, 'gDiv-lv3')

# ---------- gDec ----------
rep(
"        return RD([DT(x,10),O('+'),DT(y,10)],x+y,10,[x,y],why,[X(Math.abs(x-y)/10,'빼기로 착각했어요','Subtracted instead of adding'), X((x+y+1)/10,'소수 첫째 자리를 하나 더 셌어요','Counted one tenth too many'), X(x+y,'소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)','Moved the decimal point one place right (×10)')]);",
"        return RD([DT(x,10),O('+'),DT(y,10)],x+y,10,[x,y],why,[X(Math.abs(x-y)/10,'빼기로 착각했어요','Subtracted instead of adding'), X((x+y+1)/10,'소수 첫째 자리를 하나 더했어요','Added one tenth too many'), X(x+y,'소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)','Moved the decimal point one place right (×10)')]);",
1, 'gDec-lv1-add')

rep(
"      return RD([DT(x,10),O('−'),DT(y,10)],x-y,10,[x,y],why,[X((x+y)/10,'더하기로 착각했어요','Added instead of subtracting'), X((x-y+1)/10,'소수 첫째 자리를 하나 더 셌어요','Counted one tenth too many'), X(x-y,'소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)','Moved the decimal point one place right (×10)')]);",
"      return RD([DT(x,10),O('−'),DT(y,10)],x-y,10,[x,y],why,[X((x+y)/10,'더하기로 착각했어요','Added instead of subtracting'), X((x-y+1)/10,'소수 첫째 자리를 하나 덜 뺐어요','Subtracted one tenth too little'), X(x-y,'소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)','Moved the decimal point one place right (×10)')]);",
1, 'gDec-lv1-sub')

rep(
"        a=ri(11,39); b=ri(12,49);\n        return RD([DT(a,10),O('+'),DT(b,10)],a+b,10,[a,b],decAddTip(a,b),[X(a+b+10,'소수 첫째 자리 받아올림을 빠뜨렸어요','Missed the carry from the tenths'), X(a+b-10,'소수 첫째 자리를 하나 덜 더했어요','Added one tenth too few'), X(a+b+1,'소수 첫째 자리를 하나 더했어요','Added one tenth too many')]);",
"        a=ri(11,39); b=ri(12,49); var dac=((a%10)+(b%10)>=10);\n"
"        return RD([DT(a,10),O('+'),DT(b,10)],a+b,10,[a,b],decAddTip(a,b),[X(a+b-10, dac?'소수 첫째 자리 받아올림을 빠뜨렸어요':'일의 자리를 하나 덜 더했어요', dac?'Missed the carry from the tenths':'Added one too few in the ones place'), X(a+b+10,'일의 자리를 하나 더 세었어요','Counted the ones one too many'), X(a+b+1,'소수 첫째 자리를 하나 더했어요','Added one tenth too many'), X(a+b-1,'소수 첫째 자리를 하나 덜 더했어요','Added one tenth too few')]);",
1, 'gDec-lv2-add')

rep(
"      a=ri(21,59); b=ri(12,a-6);\n      return RD([DT(a,10),O('−'),DT(b,10)],a-b,10,[a,b],decSubTip(a,b),[X(a-b+10,'소수 첫째 자리에서 받아내림을 하지 않았어요','Did not borrow from the tenths'), X(a-b-10,'십의 자리를 하나 더 뺐어요','Subtracted one ten too many'), X(a-b+1,'소수 첫째 자리를 하나 덜 뺐어요','Subtracted one tenth too little'), X(a-b-1,'소수 첫째 자리를 하나 더 뺐어요','Subtracted one tenth too many')]);",
"      a=ri(21,59); b=ri(12,a-6); var dsb=((a%10)<(b%10));\n"
"      return RD([DT(a,10),O('−'),DT(b,10)],a-b,10,[a,b],decSubTip(a,b),[X(a-b+10, dsb?'소수 첫째 자리에서 받아내림을 하지 않았어요':'일의 자리를 하나 덜 뺐어요', dsb?'Did not borrow from the tenths':'Subtracted one too few in the ones place'), X(a-b-10,'일의 자리를 하나 더 뺐어요','Subtracted one too many in the ones place'), X(a-b+1,'소수 첫째 자리를 하나 덜 뺐어요','Subtracted one tenth too little'), X(a-b-1,'소수 첫째 자리를 하나 더 뺐어요','Subtracted one tenth too many')]);",
1, 'gDec-lv2-sub')

rep(
"        a=ri(12,49); k=ri(2,9);\n        why=W('0.1이 '+a+'개×'+k+'='+(a*k)+'개 → '+fmtDec(a*k,10)+'. 소수점은 그대로 두고 정수처럼 곱해요.', '0.1 × '+a+' × '+k+' = '+(a*k)+' tenths → '+fmtDec(a*k,10)+'. Multiply as whole tenths.');\n"
"        return RD([DT(a,10),O('×'),T(k)],a*k,10,[a,k],why,[X(a*k+10,'소수 첫째 자리에서 받아올림을 더하지 않았어요','Missed the carry from the tenths'), X(a*k-10,'소수 첫째 자리를 하나 덜 곱했어요','Multiplied one tenth too few'), X(a*k+k,'곱하는 수를 하나 더 곱했어요','Multiplied by one too many')]);",
"        a=ri(12,49); k=ri(2,9); var dmc=((a%10)*k>=10);\n"
"        why=W('0.1이 '+a+'개×'+k+'='+(a*k)+'개 → '+fmtDec(a*k,10)+'. 소수점은 그대로 두고 정수처럼 곱해요.', a+' tenths × '+k+' = '+(a*k)+' tenths → '+fmtDec(a*k,10)+'. Multiply as whole tenths.');\n"
"        return RD([DT(a,10),O('×'),T(k)],a*k,10,[a,k],why,[X(a*k-10, dmc?'소수 첫째 자리에서 받아올림을 더하지 않았어요':'일의 자리를 하나 덜 계산했어요', dmc?'Missed the carry from the tenths':'One too few in the ones place'), X(a*k-1,'소수 첫째 자리를 하나 덜 곱했어요','Multiplied one tenth too few'), X(a*k+1,'소수 첫째 자리를 하나 더 곱했어요','Multiplied one tenth too many'), X(a*k+a,'곱하는 수를 하나 더 곱했어요 ('+k+' 대신 '+(k+1)+')','Multiplied by one too many ('+(k+1)+' instead of '+k+')'), X(a*k+k,'0.1을 하나 더 곱했어요','Multiplied one extra tenth')]);",
1, 'gDec-lv3-mul')

rep(
"      why=W(k+'배는 소수점을 오른쪽으로 '+(k===10?'한 자리':'두 자리')+' 옮겨요: '+fmtDec(a,10)+'×'+k+'='+fmtDec(a*k,10)+'.', '×'+k+' shifts the decimal point '+(k===10?'1':'2')+' place(s) right: '+fmtDec(a,10)+'×'+k+'='+fmtDec(a*k,10)+'.');",
"      why=W(k+'배는 소수점을 오른쪽으로 '+(k===10?'한 자리':'두 자리')+' 옮겨요: '+fmtDec(a,10)+'×'+k+'='+fmtDec(a*k,10)+'.', '×'+k+' shifts the decimal point '+(k===10?'1 place':'2 places')+' to the right: '+fmtDec(a,10)+'×'+k+'='+fmtDec(a*k,10)+'.');",
1, 'gDec-lv3-pow10-en')

rep(
"      return RD([DT(a,10),O('×'),DT(b,10)],a*b,100,[a,b],why,[X(fmtDecNum(a*b,10),'소수점을 한 자리 더 옮겼어요 (×10)','Moved the point one place too far right (×10)'), X(fmtDecNum(a*b,1000),'소수점을 한 자리 덜 옮겼어요 (÷10)','Moved the point one place too short (÷10)'), X(a*b+10,'소수 첫째 자리를 하나 더했어요','Added one tenth too many'), X(a*b-10,'소수 첫째 자리를 하나 덜 더했어요','Added one tenth too few')]);",
"      return RD([DT(a,10),O('×'),DT(b,10)],a*b,100,[a,b],why,[X(fmtDecNum(a*b,10),'소수점을 한 자리 더 옮겼어요 (×10)','Moved the point one place too far right (×10)'), X(fmtDecNum(a*b,1000),'소수점을 한 자리 덜 옮겼어요 (÷10)','Moved the point one place too short (÷10)'), X(a*b+10,'소수 첫째 자리를 하나 더했어요','Added one tenth too many'), X(a*b-10,'소수 첫째 자리를 하나 덜 계산했어요','One tenth too few')]);",
1, 'gDec-lv4-mulmul')

rep(
"      return RD([DT(a,10),O('÷'),T(k)],q10,10,[a,k],why,[X(q10+10,'소수 첫째 자리를 하나 더 잡았어요','Quotient off by one tenth'), X(q10-10>0?q10-10:q10+1,'소수 첫째 자리를 하나 덜 잡았어요','Quotient off by one tenth'), X(q10*k,'나누지 않고 곱했어요','Multiplied instead of dividing')]);",
"      return RD([DT(a,10),O('÷'),T(k)],q10,10,[a,k],why,[X(q10+10,'몫을 1만큼 크게 잡았어요','Quotient too big by 1'), X(q10-10>0?q10-10:q10+1, q10>10?'몫을 1만큼 작게 잡았어요':'몫을 하나 잘못 잡았어요','Quotient off by one'), X(q10*k,'소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)','Moved the decimal point one place right (×10)')]);",
1, 'gDec-lv4-div')

# ---------- gPat ----------
rep(
"      why=W('이웃한 두 수의 차가 '+(d>0?'+'+d:d)+'씩이에요: '+arr[3]+(d>0?'+':'−')+Math.abs(d)+'='+res+'.', 'Each step changes by '+(d>0?'+'+d:d)+' → '+arr[3]+(d>0?'+':'−')+Math.abs(d)+'='+res+'.');",
"      why=(d<0)?W('이웃한 두 수가 '+Math.abs(d)+'씩 작아져요: '+arr[3]+'−'+Math.abs(d)+'='+res+'.', 'Each step goes down by '+Math.abs(d)+' → '+arr[3]+'−'+Math.abs(d)+'='+res+'.'):W('이웃한 두 수의 차가 +'+d+'씩이에요: '+arr[3]+'+'+d+'='+res+'.', 'Each step changes by +'+d+' → '+arr[3]+'+'+d+'='+res+'.');",
1, 'gPat-lv1-why')

rep("'+(step*4)+'로 커져요: '+arr[3]+'+'+(step*4)+'='+res+'.'", "'+JB(step*4,'으로')+' 커져요: '+arr[3]+'+'+(step*4)+'='+res+'.'", 2, 'gPat-grow-josa')

# ---------- gShape ----------
rep("(넓이 '+s+'×'+s+'와 구별!)'", "(넓이 '+JB(s*s,'와')+' 구별!)'", 1, 'shape-josa-square')
rep("(넓이 '+a+'×'+b+'와 구별!)'", "(넓이 '+JB(a*b,'와')+' 구별!)'", 2, 'shape-josa-rect')
rep("(부피 '+s+'×'+s+'×'+s+'와 구별!)'", "(부피 '+JB(s*s*s,'와')+' 구별!)'", 1, 'shape-josa-cube')
rep("X(ans+1000,'L를 하나 더 더했어요','Added one litre too many')", "X(ans+1000,'1L를 하나 더 더했어요','Added one litre too many')", 1, 'shape-L-label')

# ---------- gRatio ----------
rep("WT('비 '+a+':'+b+'를 백분율(%)로','Ratio '+a+':'+b+' as a percent')", "WT('비 '+a+':'+JB(b,'을')+' 백분율(%)로','Ratio '+a+':'+b+' as a percent')", 1, 'ratio-pct-wt')
rep("why=W(a+'의 '+pct+'% = '+a+'×'+pct+'÷100 = '+ans+'. (10%가 '+(a/10)+'이니 '+pct+'%는 그만큼)', pct+'% of '+a+' = '+a+'×'+pct+'÷100 = '+ans+'.');",
    "why=W(a+'의 '+pct+'% = '+a+'×'+pct+'÷100 = '+ans+'. (10%가 '+JB(a/10,'이')+'니 '+pct+'%는 그 '+(pct/10)+'배)', pct+'% of '+a+' = '+a+'×'+pct+'÷100 = '+ans+'.');", 1, 'ratio-lv3-why')
rep("WT(t+'원을 '+a+':'+b+'로 나눈 큰 몫','Share '+t+' won in the ratio '+a+':'+b+'. Larger share')", "WT(t+'원을 '+a+':'+JB(b,'으로')+' 나눈 큰 몫','Share '+t+' won in the ratio '+a+':'+b+'. Larger share')", 1, 'ratio-share-wt')

# ---------- gEq ----------
rep("[X(b+a,'더했어요 (덧셈의 반대는 뺄셈)','Added instead of subtracting (the inverse of + is −)'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), X(x-1>0?x-1:x+2,'□의 값을 하나 덜 셌어요','Off by 1 — check backwards')]); }",
    "[X(b+a,'빼야 할 것을 더했어요 (덧셈의 반대는 뺄셈)','Added instead of subtracting (the inverse of + is −)'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), X(x-1>0?x-1:x+2,'□의 값을 하나 덜 셌어요','Off by 1 — check backwards')]); }", 1, 'eq-lv1-form1')
rep("if(form===2){ a=ri(2,9); x=ri(2,9); b=a+x; return R([T(a),O('+'),O('□'),O('='),T(b)],x,[a,b], W('□ = '+b+'−'+a+' = '+x+' (덧셈의 반대는 뺄셈).', '□ = '+b+'−'+a+' = '+x+'.'), [X(b+a,'더했어요 (덧셈의 반대는 뺄셈)','Added instead of subtracting (the inverse of + is −)'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), X(a,'주어진 수를 그대로 썼어요','Used a given number as □')]); }",
    "if(form===2){ a=ri(2,9); x=ri(2,9); b=a+x; return R([T(a),O('+'),O('□'),O('='),T(b)],x,[a,b], W('□ = '+b+'−'+a+' = '+x+' (덧셈의 반대는 뺄셈).', '□ = '+b+'−'+a+' = '+x+'.'), [X(b+a,'빼야 할 것을 더했어요 (덧셈의 반대는 뺄셈)','Added instead of subtracting (the inverse of + is −)'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), X(a,'주어진 수를 그대로 썼어요','Used a given number as □')]); }", 1, 'eq-lv1-form2')
rep("X(b+a,'더했어요 (□+'+a+'='+b+')','Added instead of subtracting (□+'+a+'='+b+')')", "X(b+a,'빼야 할 것을 더했어요 (□+'+a+'='+b+')','Added instead of subtracting (□+'+a+'='+b+')')", 1, 'eq-lv1-form3')
rep("X(Math.abs(b-a)||b+1,'뺐어요 (뺄셈의 반대는 덧셈)','Subtracted instead of adding (the inverse of − is +)')", "X(Math.abs(b-a)||b+1,'더해야 할 것을 뺐어요 (뺄셈의 반대는 덧셈)','Subtracted instead of adding (the inverse of − is +)')", 1, 'eq-lv1-form4')
rep("[X(b*a,'곱했어요 (곱셈의 반대는 나눗셈)','Multiplied instead of dividing (the inverse of × is ÷)')", "[X(b*a,'나눠야 할 것을 곱했어요 (곱셈의 반대는 나눗셈)','Multiplied instead of dividing (the inverse of × is ÷)')", 1, 'eq-lv2-form1')
rep("if(form===2){ a=ri(2,9); q=ri(2,9); b=a*q; return R([T(b),O('÷'),O('□'),O('='),T(a)],q,[a,b], W('□ = '+b+'÷'+a+' = '+q+' (나눗셈의 반대는 곱셈).', '□ = '+b+'÷'+a+' = '+q+' (multiply to undo dividing).'), [X(b*a,'곱했어요 (나눗셈의 반대는 곱셈)','Multiplied instead of dividing'), X(b+a,'곱해야 할 것을 더했어요','Added instead of multiplying'), X(b-a>0?b-a:q+2,'곱해야 할 것을 뺐어요 (나눗셈의 반대는 곱셈)','Subtracted instead of multiplying')]); }",
    "if(form===2){ a=ri(2,9); q=ri(2,9); b=a*q; return R([T(b),O('÷'),O('□'),O('='),T(a)],q,[a,b], W('□ = '+b+'÷'+a+' = '+q+' (나눗셈의 반대는 곱셈).', '□ = '+b+'÷'+a+' = '+q+' (multiply to undo dividing).'), [X(b*a,'나눠야 할 것을 곱했어요 (나눗셈의 반대는 곱셈)','Multiplied instead of dividing'), X(b+a,'곱해야 할 것을 더했어요','Added instead of multiplying'), (b-a>0?X(b-a,'곱해야 할 것을 뺐어요 (나눗셈의 반대는 곱셈)','Subtracted instead of multiplying'):X(q+2,'□의 값을 두 칸 옆으로 봤어요','Off by two — check backwards'))]); }", 1, 'eq-lv2-form2')
rep("return R([O('□'),O('÷'),T(a),O('='),T(q)],x,[a,q], W('□ = '+q+'×'+a+' = '+x+' (나눗셈의 반대는 곱셈).', '□ = '+q+'×'+a+' = '+x+' (multiply to undo dividing).'), [X(q+a,'곱해야 할 것을 더했어요 (나눗셈의 반대는 곱셈)','Added instead of multiplying'), X(q-a>0?q-a:x+1,'곱해야 할 것을 뺐어요','Subtracted instead of multiplying'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);",
    "return R([O('□'),O('÷'),T(a),O('='),T(q)],x,[a,q], W('□ = '+q+'×'+a+' = '+x+' (나눗셈의 반대는 곱셈).', '□ = '+q+'×'+a+' = '+x+' (multiply to undo dividing).'), [X(q+a,'곱해야 할 것을 더했어요 (나눗셈의 반대는 곱셈)','Added instead of multiplying'), (q-a>0?X(q-a,'곱해야 할 것을 뺐어요','Subtracted instead of multiplying'):X(x+2,'□의 값을 두 칸 옆으로 봤어요','Off by two — check backwards')), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);", 1, 'eq-lv2-form3')
rep("return R([T(a),O('×'),O('□'),O('+'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'−'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'−'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [X(d-c,'÷'+a+'를 빠뜨렸어요','Forgot ÷'+a), X((d+c)%a===0?(d+c)/a:x+1,'빼야 할 '+c+'를 더했어요','Added '+c+' instead of subtracting it'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), X(x-1>0?x-1:x+2,'□의 값을 하나 덜 셌어요','Off by 1 — check backwards')]);",
    "return R([T(a),O('×'),O('□'),O('+'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'−'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'−'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [X(d-c,'÷'+JB(a,'을')+' 빠뜨렸어요','Forgot ÷'+a), ((d+c)%a===0?X((d+c)/a,'빼야 할 '+JB(c,'을')+' 더했어요','Added '+c+' instead of subtracting it'):X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), (x-1>0?X(x-1,'□의 값을 하나 덜 셌어요','Off by 1 — check backwards'):X(x+2,'□의 값을 두 칸 옆으로 봤어요','Off by two — check backwards'))]);", 1, 'eq-lv3-form1')
rep("return R([T(a),O('×'),O('□'),O('−'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'+'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'+'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [X(d+c,'÷'+a+'를 빠뜨렸어요','Forgot ÷'+a), X(d-c>0&&(d-c)%a===0?(d-c)/a:x+1,'더해야 할 '+c+'를 빼고 계산했어요','Subtracted '+c+' instead of adding it'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);",
    "return R([T(a),O('×'),O('□'),O('−'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'+'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'+'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [X(d+c,'÷'+JB(a,'을')+' 빠뜨렸어요','Forgot ÷'+a), ((d-c>0&&(d-c)%a===0)?X((d-c)/a,'더해야 할 '+JB(c,'을')+' 빼고 계산했어요','Subtracted '+c+' instead of adding it'):X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);", 1, 'eq-lv3-form2')
rep("return R([O('('),O('□'),O('+'),T(a),O(')'),O('×'),T(b),O('='),T(d)],x,[a,b,d], W('괄호를 한 덩어리로: '+d+'÷'+b+'='+(x+a)+', '+(x+a)+'−'+a+'='+x+'.', 'Treat brackets as one: '+d+'÷'+b+'='+(x+a)+', then −'+a+'='+x+'.'), [X(d/b,'괄호 안 '+a+'를 빼지 않았어요','Forgot to subtract '+a+' from the bracket'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), X(x-1,'□의 값을 하나 덜 셌어요','Off by 1 — check backwards')]);",
    "return R([O('('),O('□'),O('+'),T(a),O(')'),O('×'),T(b),O('='),T(d)],x,[a,b,d], W('괄호를 한 덩어리로: '+d+'÷'+b+'='+(x+a)+', '+(x+a)+'−'+a+'='+x+'.', 'Treat brackets as one: '+d+'÷'+b+'='+(x+a)+', then −'+a+'='+x+'.'), [X(d/b,'괄호 안 '+JB(a,'을')+' 빼지 않았어요','Forgot to subtract '+a+' from the bracket'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards'), X(x-1,'□의 값을 하나 덜 셌어요','Off by 1 — check backwards')]);", 1, 'eq-lv3-form3')
rep("return R([T(a),O('×'),O('□'),O('+'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'−'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'−'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [X(d-c,'÷'+a+'를 빠뜨렸어요','Forgot ÷'+a), X((d+c)%a===0?(d+c)/a:x+1,'빼야 할 '+c+'를 더했어요','Added '+c+' instead of subtracting it'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);",
    "return R([T(a),O('×'),O('□'),O('+'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'−'+c+'='+(a*x)+', '+a+'×□='+(a*x)+' → '+a*x+'÷'+a+'='+x+'.', 'First '+d+'−'+c+'='+(a*x)+', then ÷'+a+'='+x+'.'), [X(d-c,'÷'+JB(a,'을')+' 빠뜨렸어요','Forgot ÷'+a), ((d+c)%a===0?X((d+c)/a,'빼야 할 '+JB(c,'을')+' 더했어요','Added '+c+' instead of subtracting it'):X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);", 1, 'eq-lv4-form1')
rep("return R([O('('),O('□'),O('−'),T(a),O(')'),O('×'),T(b),O('='),T(d)],x,[a,b,d], W('괄호를 한 덩어리로: '+d+'÷'+b+'='+(x-a)+', '+(x-a)+'+'+a+'='+x+'.', 'Treat brackets as one: '+d+'÷'+b+'='+(x-a)+', then +'+a+'='+x+'.'), [X(d/b,'괄호 안 '+a+'를 더하지 않았어요','Forgot to add '+a+' to the bracket'), X(d/b>a?d/b-a:d/b+1,'더해야 할 '+a+'를 빼고 계산했어요','Subtracted '+a+' instead of adding it'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);",
    "return R([O('('),O('□'),O('−'),T(a),O(')'),O('×'),T(b),O('='),T(d)],x,[a,b,d], W('괄호를 한 덩어리로: '+d+'÷'+b+'='+(x-a)+', '+(x-a)+'+'+a+'='+x+'.', 'Treat brackets as one: '+d+'÷'+b+'='+(x-a)+', then +'+a+'='+x+'.'), [X(d/b,'괄호 안 '+JB(a,'을')+' 더하지 않았어요','Forgot to add '+a+' to the bracket'), (d/b>a?X(d/b-a,'더해야 할 '+JB(a,'을')+' 빼고 계산했어요','Subtracted '+a+' instead of adding it'):X(d/b+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);", 1, 'eq-lv4-form2')
rep("return R([O('□'),O('÷'),T(a),O('−'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'+'+c+'='+(x/a)+', '+(x/a)+'×'+a+'='+x+'.', 'First '+d+'+'+c+'='+(x/a)+', then ×'+a+'='+x+'.'), [X(d+c,'×'+a+'를 빠뜨렸어요','Forgot ×'+a), X(d*a+c,'빼야 할 '+c+'를 더했어요 (□÷'+a+'='+(d+c)+'일 때)','Added '+c+' instead of subtracting it'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);",
    "return R([O('□'),O('÷'),T(a),O('−'),T(c),O('='),T(d)],x,[a,c,d], W('먼저 '+d+'+'+c+'='+(x/a)+', '+(x/a)+'×'+a+'='+x+'.', 'First '+d+'+'+c+'='+(x/a)+', then ×'+a+'='+x+'.'), [X(d+c,'×'+JB(a,'을')+' 빠뜨렸어요','Forgot ×'+a), X(d*a+c,'×'+JB(a,'을')+' 먼저 하고 '+JB(c,'을')+' 더했어요 (순서 실수)','Multiplied by '+a+' first and then added '+c+' (wrong order)'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);", 1, 'eq-lv4-form3')

# ---------- gApp ----------
rep("X(a+b-c>0?a+b-c:ans+1,'곱하지 않고 더했어요','Added instead of multiplying')", "(a+b-c>0?X(a+b-c,'곱하지 않고 더했어요','Added instead of multiplying'):X(ans+1,'하나를 더 셌어요','Counted one too many'))", 1, 'app-lv2-form1')
rep("X(p*a-e2>0?p*a-e2:ans+100,'빼기로 계산했어요','Subtracted instead of adding')", "(p*a-e2>0?X(p*a-e2,'빼기로 계산했어요','Subtracted instead of adding'):X(ans+100,'100원을 더 세었어요','Counted one 100 won too many'))", 1, 'app-lv2-form2')
rep("X(price*b,'a개 값에 '+b+'를 곱했어요 (÷'+a+'를 빠뜨림)','Multiplied the '+a+'-snack price by '+b+' without dividing by '+a)", "X(price*b, a+'개 값에 '+JB(b,'을')+' 곱했어요 (÷'+JB(a,'을')+' 빠뜨림)','Multiplied the '+a+'-snack price by '+b+' without dividing by '+a)", 1, 'app-lv3-form3')
rep("WT('어떤 수의 '+a+'배에서 '+c+'를 빼니 '+d+', 어떤 수는','A number × '+a+' minus '+c+' equals '+d+'. What is the number')],x,[a,c,d],why,[X(d+c,'÷'+a+'를 빠뜨렸어요','Forgot ÷'+a), X(d-c>0&&(d-c)%a===0?(d-c)/a:x+1,'더해야 할 '+c+'를 빼고 계산했어요','Subtracted '+c+' instead of adding it'), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);",
    "WT('어떤 수의 '+a+'배에서 '+JB(c,'을')+' 빼니 '+d+', 어떤 수는','A number × '+a+' minus '+c+' equals '+d+'. What is the number')],x,[a,c,d],why,[X(d+c,'÷'+JB(a,'을')+' 빠뜨렸어요','Forgot ÷'+a), ((d-c>0&&(d-c)%a===0)?X((d-c)/a,'더해야 할 '+JB(c,'을')+' 빼고 계산했어요','Subtracted '+c+' instead of adding it'):X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')), X(x+1,'□의 값을 하나 더 셌어요','Off by 1 — check backwards')]);", 1, 'app-lv4-form5')

# ---------- misCands: p.wrongs dedupe (keep order), dec label text, candList decimal rounding ----------
rep(
"    if(p.wrongs && p.wrongs.length){\n      var wx=p.wrongs.slice();\n      for(var wi=wx.length-1;wi>0;wi--){ var wj=ri(0,wi), wt=wx[wi]; wx[wi]=wx[wj]; wx[wj]=wt; }\n      for(i=0;i<wx.length;i++){\n        var wr=wx[i]; if(!wr || typeof wr!=='object' || !wr.ko) continue;\n        if(p.frac){ if(wr.n!=null && wr.d!=null) afd(wr.n, wr.d, wr.ko, wr.en); }\n        else if(typeof wr.v==='number') add(wr.v, 1, wr.ko, wr.en);\n      }\n    }",
"    if(p.wrongs && p.wrongs.length){\n      /* v50: 생성기 오답의 우선순위(앞이 대표 오개념)를 지키고, 같은 값이 두 번 오면 첫 라벨만 쓴다 */\n      var seenW=[];\n      for(i=0;i<p.wrongs.length;i++){\n        var wr=p.wrongs[i]; if(!wr || typeof wr!=='object' || !wr.ko) continue;\n        if(p.frac){ if(wr.n!=null && wr.d!=null){ var fk=wr.n+'/'+wr.d; if(seenW.indexOf(fk)>=0) continue; seenW.push(fk); afd(wr.n, wr.d, wr.ko, wr.en); } }\n        else if(typeof wr.v==='number'){ if(seenW.indexOf(wr.v)>=0) continue; seenW.push(wr.v); add(wr.v, 1, wr.ko, wr.en); }\n      }\n    }",
1, 'misCands-wrongs-dedupe')

rep(
"      if(isDec){\n        if(D<=0) return;\n        var n=Math.round(v*D);\n        if(A>=0 && n<=0) return;",
"      if(isDec){\n        if(D<=0) return;\n        /* v50: D자리 소수로 정확히 표현되는 값만 후보로 (예: 0.11의 ÷10=0.011 이 0.01로 반올림돼 라벨이 어긋나는 것 방지) */\n        if(Math.abs(v*D - Math.round(v*D)) > 1e-6) return;\n        var n=Math.round(v*D);\n        if(A>=0 && n<=0) return;",
1, 'candList-dec-exact')

rep(
"      if(dOp==='−'){\n        add(A+0.1,1,'소수 첫째 자리를 하나 덜 뺐어요','Subtracted one tenth too little');\n        add(A-0.1,1,'소수 첫째 자리를 하나 더 뺐어요','Subtracted one tenth too many');\n        add(A+1,1,'일의 자리를 하나 덜 뺐어요','Subtracted one too little in the ones place');\n        add(A-1,1,'일의 자리를 하나 더 뺐어요','Subtracted one too many in the ones place');\n      } else {\n        add(A-0.1,1,'소수 첫째 자리끼리 맞추지 않고 하나 덜 더했어요','Added one tenth too few');\n        add(A+0.1,1,'소수 첫째 자리끼리 맞추지 않고 하나 더했어요','Added one tenth too many');\n        add(A-1,1,'일의 자리를 하나 덜 더했어요','Added one too few in the ones place');\n        add(A+1,1,'일의 자리를 하나 더했어요','Added one too many in the ones place');\n      }",
"      if(dOp==='−'){\n        add(A+0.1,1,'소수 첫째 자리를 하나 덜 뺐어요','Subtracted one tenth too little');\n        add(A-0.1,1,'소수 첫째 자리를 하나 더 뺐어요','Subtracted one tenth too many');\n        add(A+1,1,'일의 자리를 하나 덜 뺐어요','Subtracted one too little in the ones place');\n        add(A-1,1,'일의 자리를 하나 더 뺐어요','Subtracted one too many in the ones place');\n      } else if(dOp==='+'){\n        add(A-0.1,1,'소수 첫째 자리를 하나 덜 더했어요','Added one tenth too few');\n        add(A+0.1,1,'소수 첫째 자리를 하나 더했어요','Added one tenth too many');\n        add(A-1,1,'일의 자리를 하나 덜 더했어요','Added one too few in the ones place');\n        add(A+1,1,'일의 자리를 하나 더했어요','Added one too many in the ones place');\n      } else {\n        add(A-0.1,1,'계산 결과가 0.1만큼 작아요 — 자리값을 다시 확인해요','Result is 0.1 too small — recheck place value');\n        add(A+0.1,1,'계산 결과가 0.1만큼 커요 — 자리값을 다시 확인해요','Result is 0.1 too big — recheck place value');\n        add(A-1,1,'일의 자리를 하나 덜 계산했어요','One too few in the ones place');\n        add(A+1,1,'일의 자리를 하나 더 계산했어요','One too many in the ones place');\n      }",
1, 'misCands-dec-labels')

rep(
"      if(closeEnough(P,A+0.1,1e-9) || closeEnough(P,A-0.1,1e-9)) return mis('소수 첫째 자리끼리 맞추지 않고 하나 잘못했어요','Miscounted the tenths place by 1');",
"      if(closeEnough(P,A+0.1,1e-9) || closeEnough(P,A-0.1,1e-9)) return mis('소수 첫째 자리를 하나 잘못 계산했어요','Miscounted the tenths place by 1');",
1, 'diagnosePick-dec-fallback')

io.open(PATH, 'w', encoding='utf-8', newline='').write(n)
print('PATCHED %d edits' % len(DONE))
for d in DONE: print(' -', d)
