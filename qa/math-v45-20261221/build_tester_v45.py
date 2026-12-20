# -*- coding: utf-8 -*-
"""v45 index.html → tester.html 재구성.
v44 시점의 'index → tester' 차이(테스터 전용 델타)를 새 v45 index에 그대로 적용하고,
문맥이 겹쳐 자동 적용이 안 된 5개 블록은 아래에서 명시적으로 처리한다."""
import difflib, io

OLD = '/workspace/work/backup/20261221-math-v45/math-racing/index.html'
TES = '/workspace/work/backup/20261221-math-v45/math-racing/tester-v44.html'
NEW = '/workspace/work/happystudy/math-racing/index.html'
OUT = '/workspace/work/happystudy/math-racing/tester.html'

a = io.open(OLD, encoding='utf-8').read().split('\n')
t = io.open(TES, encoding='utf-8').read().split('\n')
n = io.open(NEW, encoding='utf-8').read()
orig_len = len(n)

sm = difflib.SequenceMatcher(a=a, b=t, autojunk=False)
ops = [o for o in sm.get_opcodes() if o[0] != 'equal']

def op_new(idx):
    tag, i1, i2, j1, j2 = ops[idx]
    return '\n'.join(t[j1:j2])

manual = {1, 8, 10, 11, 15, 17}
fails = []
done = 0
for idx, (tag, i1, i2, j1, j2) in enumerate(ops):
    if idx in manual:
        continue
    old = '\n'.join(a[i1:i2])
    new = '\n'.join(t[j1:j2])
    if tag == 'delete':
        cnt = n.count(old)
        if cnt != 1:
            fails.append((idx, tag, i1 + 1, cnt, old[:100].replace('\n', '⏎'))); continue
        n = n.replace(old + '\n', '', 1) if (old + '\n') in n else n.replace(old, '', 1)
        done += 1
    elif tag == 'insert':
        ctx_before = '\n'.join(a[max(0, i1 - 3):i1])
        if n.count(ctx_before + '\n') == 1:
            n = n.replace(ctx_before + '\n', ctx_before + '\n' + new + '\n', 1)
            done += 1
        else:
            fails.append((idx, tag, i1 + 1, n.count(ctx_before + '\n'), ctx_before[-80:].replace('\n', '⏎')))
    else:  # replace
        cnt = n.count(old)
        if cnt != 1:
            fails.append((idx, tag, i1 + 1, cnt, old[:100].replace('\n', '⏎'))); continue
        n = n.replace(old, new, 1)
        done += 1

# ---- manual fixes ----
# (1) 테스터 전용 localStorage 셰임 스크립트를 <style> 바로 앞에 삽입 (op0 헤드 치환 뒤 문맥이 바뀜)
m = 'href="title-circuit.webp">\n<style>'
assert n.count(m) == 1, n.count(m)
n = n.replace(m, 'href="title-circuit.webp">\n' + op_new(1) + '\n<style>', 1)
done += 1
# (8) v42 초등 공부방 연동 블록 삭제 (elemGradeNow·ELEM_CONCEPT_STEPS 포함)
m0 = '/* ================================================================\n   v42 · 패밀리(초등 공부방) 연동'
i = n.find(m0)
assert i > 0, 'v42 block start not found'
j = n.find('function resetResultCard(){', i)
assert j > i, 'resetResultCard not found after v42 block'
n = n[:i] + n[j:]
done += 1

# (10)(11) renderStudyLink(); 호출 두 곳 삭제
cnt = n.count('  renderStudyLink();\n')
assert cnt == 2, 'renderStudyLink calls=%d' % cnt
n = n.replace('  renderStudyLink();\n', '')
done += 2

# (15) 테스터 패널 <style> + HTML 을 </script> 와 SW <script> 사이에 삽입
anchor = '</script>\n<script>\n(function(){'
assert n.count(anchor) == 1, n.count(anchor)
block15 = op_new(15)
if not block15.endswith('\n'):
    block15 += '\n'
n = n.replace(anchor, '</script>\n' + block15 + '<script>\n(function(){', 1)
done += 1

# (17) 테스터 부트 스크립트 닫는 3줄 추가 (op16 본문 뒤, </script> 앞)
block16 = op_new(16)
k = n.find(block16)
assert k > 0, 'op16 block not found'
tail_anchor = '\n</script>\n</body>\n</html>'
k2 = n.find(tail_anchor, k)
assert k2 > k, 'tail anchor not found'
n = n[:k2] + '\n' + op_new(17) + n[k2:]
done += 1

io.open(OUT, 'w', encoding='utf-8', newline='').write(n)
print('ops:', len(ops), 'done:', done, 'fails:', len(fails), 'bytes', orig_len, '->', len(n.encode('utf-8')))
for f in fails: print('  FAIL', f)
