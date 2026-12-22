#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — 배움 교실 데이터(#ccAcadData) 감사 수정 적용.

1) 조사 오류: 나이트을→나이트를 · 퀸를→퀸을 · 룩를→룩을 · 폰와→폰과 · king을→킹을
2) P120 whyKo/whyEn: Qa4xe8# → Qxe8# (SAN 표기 정정)
3) P221 힌트: 정답(dxe5, e5 폰 잡기)과 어긋나던 '한 칸 밀면' 문구를 정확하게
4) P302: P209와 FEN·정답이 똑같던 중복 문제를 새 비숍 스큐어 문제로 교체
   (7q/8/8/8/3k4/8/8/2B3K1 w — 1.Bb2+ 유일해, pzlib analyze_puzzle 로 검산)
5) 갈래별 '핵심 한 줄 원리' prins[5] 추가
"""
import re, json, pathlib

PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
html = PUB.read_text(encoding='utf-8')
m = re.search(r'(<script type="application/json" id="ccAcadData">)(.*?)(</script>)', html, re.S)
raw = m.group(2)
DATA = json.loads(raw)

REPL = [('나이트을', '나이트를'), ('퀸를', '퀸을'), ('룩를', '룩을'), ('폰와', '폰과'), ('king을', '킹을')]
n_fix = 0


def fix(s):
    global n_fix
    if not isinstance(s, str): return s
    for a, b in REPL:
        if a in s:
            n_fix += s.count(a)
            s = s.replace(a, b)
    return s


def walk(o):
    if isinstance(o, dict):
        return {k: walk(v) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(v) for v in o]
    if isinstance(o, str):
        return fix(o)
    return o


DATA = walk(DATA)
print('particle fixes:', n_fix)

P = {p['id']: p for p in DATA['puzzles']}

# 2) P120
p = P['P120']
assert p['whyKo'].startswith('Qa4xe8#!')
p['whyKo'] = p['whyKo'].replace('Qa4xe8#!', 'Qxe8#!')
p['whyEn'] = p['whyEn'].replace('Qa4xe8#', 'Qxe8#')

# 3) P221
p = P['P221']
p['hintKo'] = 'd4 폰으로 e5의 폰을 잡으면 두 나이트가 한꺼번에 걸려요.'
p['hintEn'] = 'Capture the pawn on e5 with your pawn to hit both knights at once.'

# 4) P302 교체
p = P['P302']
assert p['fen'] == 'q7/5ppp/8/3k4/8/8/4BP2/6K1 w - - 0 1'
p.update({
    'fen': '7q/8/8/8/3k4/8/8/2B3K1 w - - 0 1',
    'sol': 'c1b2',
    'san': 'Bb2+',
    'hintKo': '비숍이 대각선 하나로 킹과 퀸을 꿰뚫을 자리를 찾아요.',
    'hintEn': 'Find the bishop move that lines up the king and the queen on one diagonal.',
    'whyKo': 'Bb2+는 b2-c3-d4 대각선으로 킹을 체크해요. 킹이 피하면 같은 대각선 끝 h8의 퀸을 잡아요.',
    'whyEn': 'Bb2+ checks the king on d4 along the diagonal; once the king steps aside, the queen on h8 falls.',
})

# 5) 갈래별 핵심 한 줄 원리
DATA['prins'] = [
    {'ko': '체크메이트 3박자 — ①킹을 체크 ②도망 칸을 모두 막기 ③잡거나 막을 수 없게 하기. 셋이 모두 되어야 진짜 메이트예요.',
     'en': 'Mate in three beats: check the king, cover every escape, and leave no block or capture.'},
    {'ko': '포크는 내 말 하나가 상대의 두 말을 동시에 노려, 하나를 반드시 잡는 전술이에요.',
     'en': 'A fork is one piece attacking two enemy pieces at once — one of them must fall.'},
    {'ko': '핀은 움직이면 뒤의 말이 드러나 꼼짝 못 하게 묶는 것, 스큐어는 킹을 먼저 체크해 뒤의 말을 잡는 것이에요.',
     'en': 'A pin freezes a piece in front of something valuable; a skewer checks the king first to win the piece behind it.'},
    {'ko': '디스커버드 공격은 앞 말이 비키며 뒤 말의 공격이 열리는 것, 더블 체크는 두 말이 동시에 체크하는 것이에요.',
     'en': 'A discovered attack steps one piece aside to open another piece’s line; a double check gives check with two pieces at once.'},
    {'ko': '수비수를 먼저 없애거나 유인한 뒤 남은 말로 마무리해요. 2수 메이트는 상대가 막을 수 있는 수를 미리 읽는 것이에요.',
     'en': 'Remove or deflect the defender, then finish with what is left. In mate in 2, read the opponent’s only reply first.'},
]

new_raw = json.dumps(DATA, ensure_ascii=False)
html2 = html[:m.start(2)] + new_raw + html[m.end(2):]
PUB.write_text(html2, encoding='utf-8')
print('written', len(html), '->', len(html2))
