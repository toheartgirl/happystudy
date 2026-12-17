#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cat-chess index.html 에 🎓 체스 배움 교실(v37) 블록을 주입한다."""
import json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
BASE = pathlib.Path('/workspace/work/backup/20261218-chess-academy/index.html')
OUT = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')

css = (HERE / 'acad.css').read_text(encoding='utf-8')
html = (HERE / 'acad.html').read_text(encoding='utf-8')
js = (HERE / 'acad.js').read_text(encoding='utf-8')
data = json.loads((HERE / 'acad-data.json').read_text(encoding='utf-8'))

src = BASE.read_text(encoding='utf-8')
n_mark = src.count('</style>')
assert n_mark == 1, n_mark


def once(old, new, s):
    assert s.count(old) == 1, ('anchor count', s.count(old), old[:70])
    return s.replace(old, new)


# 1) CSS
src = once('</style>\n', css + '\n</style>\n', src)

# 2) 홈 진입 카드
ai_btn = """  <button class="hbtn primary" id="homeAi" type="button">
    <span class="hi" aria-hidden="true">🤖</span>
    <span class="ht"><b>AI 대전</b><i id="homeAiSub">똑똑 냥이 · 시간 없음</i></span>
    <span class="harrow" aria-hidden="true">›</span>
  </button>
"""
acad_btn = ai_btn + """  <button class="hbtn acad" id="homeAcademy" type="button">
    <span class="hi" aria-hidden="true">🎓</span>
    <span class="ht"><b>체스 배움 교실</b><i>기초 레슨 12 · 전술 퍼즐 60</i></span>
    <span class="acadpill" id="homeAcadPill">0/72</span>
    <span class="harrow" aria-hidden="true">›</span>
  </button>
"""
src = once(ai_btn, acad_btn, src)

# 3) 교실 화면 + 데이터 블록 (오버레이 앞)
acad_block = html + """
<script type="application/json" id="ccAcadData">""" + json.dumps(data, ensure_ascii=False) + """</script>

"""
src = once('<!-- ==================== 오버레이 ==================== -->', acad_block + '<!-- ==================== 오버레이 ==================== -->', src)

# 4) showScreen: 교실 화면 숨김 처리
src = once("""  document.getElementById('setup').hidden = (name !== 'setup');
  document.getElementById('game').hidden = (name !== 'game');""",
"""  document.getElementById('setup').hidden = (name !== 'setup');
  document.getElementById('game').hidden = (name !== 'game');
  var acadEl = document.getElementById('academy');
  if (acadEl) acadEl.hidden = (name !== 'academy');""", src)

# 5) 뒤로가기 깊이
src = once("var n = (screen === 'title') ? 0 : (screen === 'home' ? 1 : (screen === 'setup' ? 2 : 3));",
"""var n = (screen === 'title') ? 0 : (screen === 'home' ? 1 : (screen === 'setup' ? 2
    : (screen === 'academy' ? (window.__ccAcad ? window.__ccAcad.depth() : 2) : 3)));""", src)

# 6) 뒤로가기 처리
src = once("""function __navBack() {
  if (__ccOv('themeOvl')) {""",
"""function __navBack() {
  if (screen === 'academy' && window.__ccAcad && window.__ccAcad.back()) return;
  if (__ccOv('themeOvl')) {""", src)

# 7) 언어 전환 시 교실 다시 그리기
src = once("""  var rulesBox = document.getElementById('lgRules');""",
"""  if (screen === 'academy' && window.__ccAcad) window.__ccAcad.refresh();
  var rulesBox = document.getElementById('lgRules');""", src)

# 8) 홈 타일 문구 영어 사전 + 교실 모듈
acad_js = """
/* ===== 🎓 체스 배움 교실 (v37) ===== */
Object.assign(EN_UI, {
  '체스 배움 교실': 'Chess Academy',
  '기초 레슨 12 · 전술 퍼즐 60': '12 lessons · 60 tactics puzzles'
});
""" + js + """

"""
src = once('/* 테스트 · 진단용 */', acad_js + '/* 테스트 · 진단용 */', src)

OUT.write_text(src, encoding='utf-8')
print('written', OUT, len(src))
print('academy tag', src.count('id="academy"'), 'data', src.count('id="ccAcadData"'), 'remote', src.count('🧪'))
