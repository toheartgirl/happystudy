# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v50.1 — 응용(chal) 2단계 연속 할인 → 1단계 할인으로 완화 + 버전/캐시 갱신."""
import io

IDX = '/workspace/work/tmp-mr-v50/math-racing/index.html'
SW  = '/workspace/work/tmp-mr-v50/math-racing/sw.js'

s = io.open(IDX, encoding='utf-8').read()
lines = s.split('\n')

# --- 1) gApp lv4 form===4 완화 (lines 3864-3867, 1-indexed) ---
i0 = None
for i, ln in enumerate(lines):
    if "p=ri(4,7)*2000; d=pick([10,20,25,30]); e2=10; ans=p*(100-d)/100*90/100;" in ln:
        i0 = i; break
assert i0 is not None, 'old discount line not found'
assert lines[i0-1].strip() == 'if(form===4){', lines[i0-1]
assert '10% 한 번 더 할인하면' in lines[i0+2], lines[i0+2][:120]
assert lines[i0+3].strip() == '}', lines[i0+3]

new_block = [
"      /* v50.1: 2단계 연속 할인('할인 후 10% 한 번 더')은 게임 빠른 암산에 너무 어려워 1단계 할인으로 완화",
"         — 정가 4000~12000원 · 10/20/25/30/40/50% 한 번 할인 (예: 정가 12000원, 30% 할인하면 = 8400원) */",
"      p=ri(4,12)*1000; d=pick([10,20,25,30,40,50]); ans=p*(100-d)/100;",
"      why=W('할인가 = 정가×(100−'+d+')% = '+p+'×'+(100-d)+'% = '+ans+'원.', p+'×(100−'+d+')% = '+ans+' won.');",
"      return R([WT('정가 '+p+'원, '+d+'% 할인하면 얼마','Price '+p+' won, '+d+'% off. Sale price')],ans,[p,d],why,[X(p*d/100,'할인액만 구했어요 (할인 후 가격을 물었어요)','Wrote the discount amount instead of the sale price'), X(p,'할인 전 가격 그대로','Used the price before the discount'), X(p*(100+d)/100,'할인 대신 더했어요','Added the percent instead of subtracting')]);",
]
lines[i0:i0+4] = new_block
s = '\n'.join(lines)

# --- 2) 버전 ---
assert s.count("var MG_VER='v50';") == 1
s = s.replace("var MG_VER='v50';", "var MG_VER='v50.1';", 1)
io.open(IDX, 'w', encoding='utf-8', newline='').write(s)

# --- 3) 캐시 ---
w = io.open(SW, encoding='utf-8').read()
old_c = "const CACHE = 'math-racing-v50';   /* v50: 문제·해설 정확도(독립 수학 검산 12,000·등식 4,800) · 숫자 뒤 조사·오답 라벨 정합성 전수 수정 + 모바일 터치 44px·대비 4.5+·홈"
assert old_c in w
j0 = w.index(old_c); j1 = w.index('\n', j0)
new_c = "const CACHE = 'math-racing-v50-1';   /* v50.1: 응용 도전 2단계 연속 할인('할인 후 10% 한 번 더') → 1단계 할인(정가×할인율 한 번)으로 완화 */"
w = w[:j0] + new_c + w[j1:]
io.open(SW, 'w', encoding='utf-8', newline='').write(w)
print('patched index (lines %d..%d -> %d lines), sw cache -> math-racing-v50-1' % (i0+1, i0+4, len(new_block)))
