#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""공개 PWA(work/happystudy/cat-chess/index.html) → 미니앱(mini-apps/cat-chess/index.html) 동기화.

  미니앱 파일은 "공개본 + 🧪 테스트 리모컨 두 블록" 이다.
  리모컨 블록은 지금 미니앱 파일 안에 있는 것을 그대로 떼어 다시 심으므로,
  공개 저장소에는 🧪 코드가 한 줄도 들어가지 않는다(공개본 🧪 0건 유지).
  두 번 실행해도 결과가 같다(멱등).
"""
import pathlib

HERE = pathlib.Path('/workspace/work/happystudy/qa/chess-academy-20261218')
PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
MINI = pathlib.Path('/workspace/mini-apps/cat-chess/index.html')

old = MINI.read_text(encoding='utf-8')

# ① core 블록: 표식부터 </head> 앞까지
i1 = old.index('<!--hj-test-remote-core-->')
i2 = old.index('</head>')
core = old[i1:i2]

# ② panel 블록: 표식 주석부터 그 스크립트의 </script> 까지
j1 = old.index('<!-- ══════════ 🧪 테스트 리모컨 (피클 미니앱 전용) ══════════ -->')
j2 = old.index('</script>', j1) + len('</script>')
panel = old[j1:j2]

src = PUB.read_text(encoding='utf-8')
assert '🧪' not in src, '공개본에 리모컨 코드가 있으면 안 된다'
assert src.count('</head>') == 1
src = src.replace('</head>', core + '</head>', 1)

anchor = "\n</script>\n<script>\n  if ('serviceWorker' in navigator) {"
assert src.count(anchor) == 1, src.count(anchor)
src = src.replace(anchor, "\n</script>\n" + panel + "\n<script>\n  if ('serviceWorker' in navigator) {", 1)

MINI.write_text(src, encoding='utf-8')
print('miniapp written', len(src), 'remote marks', src.count('🧪'))
