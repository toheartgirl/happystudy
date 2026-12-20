# -*- coding: utf-8 -*-
"""공개 PWA(work/happystudy/math-racing/index.html) v45 → 피클 미니앱(mini-apps/math-gate-race/index.html) 동기화.

미니앱 파일은 공개본과 다음 6가지가 다르다 (v44 때와 같은 변환을 그대로 재현):
  ① PWA 전용 @font-face 블록(19~35행) 삭제 — 미니앱은 Pickle 앱이 폰트를 이름으로 제공
  ② 🧪 테스트 리모컨 core 블록을 </head> 앞에 유지
  ③ 공부방 URL 진입(applyEntryFromStudy) 함수 삭제
  ④ 그 호출 한 줄 삭제
  ⑤ ELEM_URL_BASE 를 절대 URL 로
  ⑥ 서비스워커 등록 스크립트 제거 + 🧪 테스트 리모컨 panel 블록을 메인 IIFE 닫기 전에 유지
"""
import io, re

PUB = '/workspace/work/happystudy/math-racing/index.html'
MINI = '/workspace/mini-apps/math-gate-race/index.html'
OLD_PUB = '/workspace/work/backup/20261221-math-v46-pre/math-racing/index.html'

pub = io.open(PUB, encoding='utf-8').read()
mini_old = io.open(MINI, encoding='utf-8').read()
old = io.open(OLD_PUB, encoding='utf-8').read()

assert '🧪' not in pub, '공개본에는 🧪 코드가 있으면 안 된다'

# ① PWA 폰트 블록 (백업 v44 의 19~35행)
old_lines = old.split('\n')
font_block = '\n'.join(old_lines[18:35])
assert pub.count(font_block) == 1, 'font block count %d' % pub.count(font_block)
pub = pub.replace(font_block + '\n', '', 1)

# ② core 블록
i1 = mini_old.index('<!--hj-test-remote-core-->')
i2 = mini_old.index('</head>')
core = mini_old[i1:i2]
assert pub.count('</head>') == 1
pub = pub.replace('</head>', core + '</head>', 1)

# ③ applyEntryFromStudy 함수 삭제
entry_fn = old[old.index('/* 공부방에서 들어오기 (?from=study'):old.index('\n\n', old.index('return true;', old.index('function applyEntryFromStudy')))]
assert pub.count(entry_fn) == 1, 'entry fn count %d' % pub.count(entry_fn)
pub = pub.replace(entry_fn, '', 1)

# ④ 호출 삭제
call = '  try{ applyEntryFromStudy(); }catch(e){}\n'
assert pub.count(call) == 1
pub = pub.replace(call, '', 1)

# ⑤ ELEM_URL_BASE 절대 경로
rel = "var ELEM_URL_BASE='/happystudy/elementary/';"
absu = "var ELEM_URL_BASE='https://toheartgirl.github.io/happystudy/elementary/';"
assert pub.count(rel) == 1
pub = pub.replace(rel, absu, 1)

# ⑥ panel + SW 스크립트 제거
j1 = mini_old.index('/* 🧪 테스트 리모컨 — Math Drill Racing 100 (피클 미니앱 전용) */')
# panel 은 리모컨 IIFE 의 닫는 })(); 까지만 — 그 뒤의 })(); 는 메인 앱 IIFE 닫기(우리가 다시 붙인다)
p_end = mini_old.index('})();\n})();\n</script>\n</body>', j1) + len('})();')
panel = mini_old[j1:p_end]
assert panel.count('\n})();') >= 1 and panel.endswith('})();')

tail_old = ("})();\n</script>\n<script>\n  // PWA: 오프라인 플레이용 서비스워커\n  if ('serviceWorker' in navigator) {\n    window.addEventListener('load', function () {\n      navigator.serviceWorker.register('./sw.js').catch(function () {});\n    });\n  }\n</script>\n</body>\n</html>\n")
assert pub.count(tail_old) == 1, 'tail count %d' % pub.count(tail_old)
pub = pub.replace(tail_old, panel + "\n})();\n</script>\n</body>\n</html>\n", 1)

io.open(MINI, 'w', encoding='utf-8', newline='').write(pub)
print('mini-app index written:', len(pub), 'bytes | 🧪', pub.count('🧪'), '| core', 'hj-test-remote-core' in pub, '| panel', 'Math Drill Racing 100 (피클 미니앱 전용)' in pub, '| sw', 'serviceWorker' in pub, '| ELEM', absu in pub)

# app.py: 친구 대전 방 설정 검증에 새 종류·난이도 추가
AP = '/workspace/mini-apps/math-gate-race/app.py'
ap = io.open(AP, encoding='utf-8').read()
k_old = 'KINDS = {"add", "sub", "mix", "mul", "div", "mdiv", "frac", "all"}\nLEVELS = {"low", "mid", "high"}'
k_new = 'KINDS = {"add", "sub", "mix", "mul", "div", "mdiv", "frac", "dec", "pat", "shape", "ratio", "eq", "app", "all"}\nLEVELS = {"low", "mid", "high", "chal"}'
if k_old in ap:
    ap = ap.replace(k_old, k_new, 1)
    io.open(AP, 'w', encoding='utf-8', newline='').write(ap)
    print('app.py KINDS/LEVELS updated')
else:
    print('app.py KINDS/LEVELS already up to date' if k_new in ap else 'WARN app.py KINDS line differs')
