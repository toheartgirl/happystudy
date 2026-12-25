#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v51 index.html → tester.html 재구성 (v50 테스터 diff 15개 op 동일 적용).
v49 백업의 (index → tester) 차이 15개 op 를 그대로 떼어 v50 index 에 적용한다.
"""
import difflib, io

B = '/workspace/work/backup/20261224-math-racing-v50/math-racing/'
NEW = '/workspace/work/tmp-mr-v50/math-racing/index.html'
OUT = '/workspace/work/tmp-mr-v50/math-racing/tester.html'

a = io.open(B + 'index.html', encoding='utf-8').read().split('\n')
t = io.open(B + 'tester.html', encoding='utf-8').read().split('\n')
n = io.open(NEW, encoding='utf-8').read()
orig_len = len(n)

sm = difflib.SequenceMatcher(a=a, b=t, autojunk=False)
ops = [o for o in sm.get_opcodes() if o[0] != 'equal']
assert len(ops) == 15, len(ops)

def op_old(k):
    tag, i1, i2, j1, j2 = ops[k]
    return '\n'.join(a[i1:i2])

def op_new(k):
    tag, i1, i2, j1, j2 = ops[k]
    return '\n'.join(t[j1:j2])

done = []

def rep(old, new, cnt=1, tag=''):
    global n
    c = n.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:120])
    n = n.replace(old, new, cnt)
    done.append(tag)

# 0) head
rep(op_old(0), op_new(0), 1, 'head')
# 1) 테스터 전용 localStorage 셰임
shim = op_new(1)
assert shim.startswith('<script>') and shim.endswith('</script>')
m1 = '<link rel="preload" as="image" href="title-circuit.webp">\n<style>'
assert n.count(m1) == 1
rep(m1, '<link rel="preload" as="image" href="title-circuit.webp">\n' + shim + '\n<style>', 1, 'shim')
# 2~7) rStudy CSS·요소·DICT·STATIC 제거 + 타이틀 풋터 문구(테스터: 8 OPS)
rep(op_old(2) + '\n', '', 1, 'rstudy-css')
rep(op_old(3), op_new(3), 1, 'tsfoot-html')
rep(op_old(4) + '\n', '', 1, 'rstudy-el')
rep(op_old(5), op_new(5), 1, 'tsfoot-dict')
rep(op_old(6) + '\n', '', 1, 'rstudy-dict')
rep(op_old(7) + '\n', '', 1, 'rstudy-static')
# 8) gateTotal
rep(op_old(8), op_new(8), 1, 'gatetotal')
# 9) applyEntryFromStudy 함수 삭제
rep(op_old(9) + '\n', '', 1, 'entry-fn')
# 10) resetResultCard 의 rStudy 흔적 제거
rep(op_old(10) + '\n', '', 1, 'reset-rstudy')
# 11) applyEntryFromStudy 호출 → 테스터 브리지
call = '  try{ applyEntryFromStudy(); }catch(e){}\n'
bridge = op_new(11)
assert bridge.startswith('  /* ===== 테스터 모드 브리지') or bridge.startswith('  /* ====='), bridge[:40]
rep(call, bridge + '\n', 1, 'entry-call')
# 12~14) 꼬리: SW 등록 스크립트 → 테스터 패널 + 부트
sw_tail = ("</script>\n<script>\n  // PWA: 오프라인 플레이용 서비스워커\n"
           "  if ('serviceWorker' in navigator) {\n    window.addEventListener('load', function () {\n"
           "      navigator.serviceWorker.register('./sw.js').catch(function () {});\n    });\n  }\n</script>\n</body>\n</html>\n")
panel = op_new(12)
boot = op_new(13)
tail3 = op_new(14)
assert panel.startswith('<style>'), panel[:30]
assert boot.startswith('(function(){'), boot[:30]
assert tail3.startswith("  if(document.readyState"), tail3[:40]
tail = ("</script>\n" + panel + "\n<script>\n" + boot + "\n  }\n" + tail3 + "\n</script>\n</body>\n</html>\n")
rep(sw_tail, tail, 1, 'tail')

io.open(OUT, 'w', encoding='utf-8', newline='').write(n)
print('tester v50 built | steps', len(done), '| bytes', orig_len, '->', len(n.encode('utf-8')),
      '| 🧪', n.count('🧪'), '| __TESTER', n.count('window.__TESTER='), '| sw', ('serviceWorker' in n),
      '| rStudy el', n.count('id="rStudy"'), '| done:', done)
