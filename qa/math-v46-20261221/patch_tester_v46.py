# -*- coding: utf-8 -*-
"""v45 변경분을 tester.html에도 그대로 옮긴다 (백업 index → 현재 index 의 줄 단위 차이를 그대로 적용)."""
import difflib, io, sys

BACKUP = '/workspace/work/backup/20261221-math-v46-pre/math-racing/index.html'
CUR = '/workspace/work/happystudy/math-racing/index.html'
TARGET = '/workspace/work/happystudy/math-racing/tester.html'

a = io.open(BACKUP, encoding='utf-8').read().split('\n')
b = io.open(CUR, encoding='utf-8').read().split('\n')
t = io.open(TARGET, encoding='utf-8').read()
orig_t = t

sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
applied = []
skipped = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == 'equal':
        continue
    old = '\n'.join(a[i1:i2])
    new = '\n'.join(b[j1:j2])
    if not old:
        anchor = '\n'.join(a[max(0, i1 - 2):i1])
        cnt = t.count(anchor + '\n')
        if cnt != 1:
            skipped.append(('insert-anchor', i1 + 1, cnt, anchor[:80]))
            continue
        t = t.replace(anchor + '\n', anchor + '\n' + new + '\n', 1)
        applied.append(('insert', i1 + 1, i2, '(삽입)', new[:60].replace('\n', '⏎')))
        continue
    cnt = t.count(old)
    if cnt == 0:
        skipped.append(('missing', i1 + 1, old[:90].replace('\n', '⏎')))
        continue
    if cnt != 1:
        skipped.append(('multi-%d' % cnt, i1 + 1, old[:90].replace('\n', '⏎')))
        continue
    t = t.replace(old, new, 1)
    applied.append((tag, i1 + 1, i2, (old[:60]).replace('\n', '⏎'), (new[:60]).replace('\n', '⏎')))

io.open(TARGET, 'w', encoding='utf-8', newline='').write(t)
print('applied blocks:', len(applied))
for r in applied:
    print(' ', r[0], r[1], r[2], '|', r[3][:50], '=>', r[4][:50] if len(r) > 4 else '')
print('skipped:', len(skipped))
for r in skipped:
    print('   ~', r)
print('tester bytes:', len(t.encode('utf-8')), 'changed:', t != orig_t)
