#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""공개 PWA(work/tmp-mr-v50/math-racing/index.html) v54 → 피클 미니앱(mini-apps/math-gate-race/index.html) 동기화 v55 (v50.1 변환 그대로 재현).
미니앱 파일은 공개본과 다음 6가지가 다르다 (v49 미니앱의 변환을 그대로 재현):
  ① PWA 전용 @font-face 블록 삭제 — 미니앱은 Pickle 앱이 폰트를 이름으로 제공
  ② 🧪 테스트 리모컨 core 블록을 </head> 앞에 유지
  ③ 공부방 URL 진입(applyEntryFromStudy) 함수 삭제
  ④ 그 호출 한 줄 삭제
  ⑤ ELEM_URL_BASE 를 절대 URL 로
  ⑥ 서비스워커 등록 스크립트 제거 + 🧪 테스트 리모컨 panel 블록을 메인 IIFE 닫기 전에 유지
  ⑦ v54: VID_UNAVAIL='mini' · VID_SPRITE='hd/videos/thumbs-mini.jpg' — 피클 미니앱은 mp4 를 담을 수 없어(형식·용량 제한)
     카드는 포스터 12장을 합친 스프라이트 1장(thumbs-mini.jpg)을 쓰고, 재생 대신 웹 앱 링크 안내 · 피트 테마 선택은 그대로 저장
"""
import io

PUB = '/workspace/work/tmp-mr-v50/math-racing/index.html'
MINI = '/workspace/mini-apps/math-gate-race/index.html'
OLD_PUB = '/workspace/work/backup/20261224-math-racing-v50/math-racing/index.html'

pub = io.open(PUB, encoding='utf-8').read()
mini_old = io.open(MINI, encoding='utf-8').read()
old = io.open(OLD_PUB, encoding='utf-8').read()

assert '🧪' not in pub, '공개본에는 🧪 코드가 있으면 안 된다'

# ① PWA 폰트 블록 (v49 백업의 19~35행)
old_lines = old.split('\n')
font_block = '\n'.join(old_lines[18:35])
assert '@font-face' in font_block and 'blackitalic' in font_block, font_block[:120]
assert pub.count(font_block) == 1, 'font block count %d' % pub.count(font_block)
pub = pub.replace(font_block + '\n', '', 1)

# ② core 블록
i1 = mini_old.index('<!--hj-test-remote-core-->')
i2 = mini_old.index('</head>')
core = mini_old[i1:i2]
assert pub.count('</head>') == 1
pub = pub.replace('</head>', core + '</head>', 1)

# ③ applyEntryFromStudy 함수 삭제
_s = '/* 공부방에서 들어오기 (?from=study&k=mul&lv=low&g=2&course=50) — 그 종류·난이도로 맞추고 바로 홈으로 */\nfunction applyEntryFromStudy(){'
_e = '\n/* ================================================================\n   v34 자동 저장 · 이어하기'
_i0 = pub.index(_s); _i1 = pub.index(_e, _i0)
entry_fn = pub[_i0:_i1]
assert entry_fn.count('function applyEntryFromStudy') == 1
pub = pub[:_i0] + pub[_i1 + 1:]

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
p_end = mini_old.index('})();\n})();\n</script>\n</body>', j1) + len('})();')
panel = mini_old[j1:p_end]
assert panel.count('\n})();') >= 1 and panel.endswith('})();')

tail_old = ("})();\n</script>\n<script>\n  // PWA: 오프라인 플레이용 서비스워커\n  if ('serviceWorker' in navigator) {\n    window.addEventListener('load', function () {\n      navigator.serviceWorker.register('./sw.js').catch(function () {});\n    });\n  }\n</script>\n</body>\n</html>\n")
assert pub.count(tail_old) == 1, 'tail count %d' % pub.count(tail_old)
pub = pub.replace(tail_old, panel + "\n})();\n</script>\n</body>\n</html>\n", 1)

# ⑦ v54: 미니앱은 영상 파일을 실을 수 없다 → 카드 포스터 스프라이트 + 재생 안내
u0 = "var VID_UNAVAIL='';"
u1 = "var VID_UNAVAIL='mini';"
assert pub.count(u0)==1
pub = pub.replace(u0, u1, 1)
w0 = "var VID_SPRITE='';"
w1 = "var VID_SPRITE='hd/videos/thumbs-mini.jpg';"
assert pub.count(w0)==1
pub = pub.replace(w0, w1, 1)

io.open(MINI, 'w', encoding='utf-8', newline='').write(pub)
print('mini-app index written:', len(pub), 'bytes | 🧪', pub.count('🧪'), '| core', 'hj-test-remote-core' in pub, '| panel', 'Math Drill Racing 100 (피클 미니앱 전용)' in pub, '| sw', 'serviceWorker' in pub, '| ELEM', absu in pub, '| mini', u1 in pub, '| sprite', w1 in pub)
