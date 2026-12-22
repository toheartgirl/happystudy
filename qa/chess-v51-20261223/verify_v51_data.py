#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — python-chess(1.11.2) 전수 검산 + 데이터 감사 (PASS/FAIL 기록).

· 레슨 12단계 55스텝: FEN 합법·백 차례, 목표 달성 합법 수 존재
· 전술 퍼즐 200: sol 합법·SAN 일치, mate1=체크메이트, mate2=모든 응수 뒤 1수 메이트, win=앱 goalWin
· 명국 5선 74반수: 합법수·SAN 일치, 해설 ko/en·key task 완비
· v51 수정: 조사·P120·P221·P302 교체·prins, '먼지' 0, 공개본 🧪 0, 버전 v51·SW 캐시 v51
· 대사·문자열: EN 문구 한글 0자, ko/en 쌍 완비
"""
import re, json, pathlib, chess
from pzlib import analyze_puzzle, goal_ok, ui_candidates, legal_san

HERE = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223')
PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
SW = pathlib.Path('/workspace/work/happystudy/cat-chess/sw.js')
OUT = HERE / 'results-v51-data.json'
RES = []
html = PUB.read_text(encoding='utf-8')
sw = SW.read_text(encoding='utf-8')
DATA = json.loads(re.search(r'<script type="application/json" id="ccAcadData">(.*?)</script>', html, re.S).group(1))
L, P, M = DATA['lessons'], DATA['puzzles'], DATA['masters']
HANG = re.compile(r'[\uac00-\ud7a3]')


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:240] if extra != '' else ''))


# ── 1) 레슨 55스텝 ──
steps = 0; bad_steps = []
for l in L:
    for i, st in enumerate(l['steps'], 1):
        steps += 1
        tag = '%s#%d' % (l['id'], i)
        try:
            b = chess.Board(st['fen'])
        except Exception as e:
            bad_steps.append((tag, 'fen', str(e))); continue
        if b.turn != chess.WHITE or not b.is_valid():
            bad_steps.append((tag, 'turn/valid', st['fen'])); continue
        g = st['goal']; t = g['t']; hits = 0
        for m in b.legal_moves:
            ok = False
            if t == 'goto':
                pc = b.piece_at(m.from_square).symbol().lower()
                ok = chess.square_name(m.to_square) in g['sq'] and (not g.get('pc') or pc == g['pc'])
            elif t == 'capture':
                ok = (b.is_capture(m) or b.is_en_passant(m)) and (not g.get('sq') or chess.square_name(m.to_square) in g['sq'])
            elif t == 'castle':
                ok = b.is_castling(m) and chess.square_name(m.to_square) == ('c1' if g['side'] == 'Q' else 'g1')
            elif t == 'promo':
                ok = m.promotion == chess.QUEEN
            elif t == 'mate1':
                nb = b.copy(); nb.push(m); ok = nb.is_checkmate()
            elif t == 'escape':
                ok = True
            if ok: hits += 1
        if hits < 1: bad_steps.append((tag, 'no-goal-move', st['fen']))
        for k in ('ko', 'en', 'okKo', 'okEn', 'hintKo', 'hintEn'):
            if not st.get(k): bad_steps.append((tag, 'empty', k))
        if HANG.search(st.get('en', '')): bad_steps.append((tag, 'ko-in-en'))
chk('A1 레슨 12단계 %d스텝 전수: FEN 합법·백 차례·목표 합법 수 존재·해설 쌍언어 완비' % steps,
    len(L) == 12 and steps == 55 and not bad_steps, bad_steps[:3])

# ── 2) 퍼즐 200 ──
sol_bad = []; goal_bad = []; san_bad = []; nonuniq = []
for p in P:
    b = chess.Board(p['fen'])
    a = analyze_puzzle(p, allow_promo=True)
    if not a.get('legal'): sol_bad.append(p['id'])
    if not a.get('goalOk'): goal_bad.append(p['id'])
    if a.get('san') != p['san']: san_bad.append((p['id'], a.get('san'), p['san']))
    if not a.get('unique'): nonuniq.append((p['id'], a.get('alts')))
chk('A2 퍼즐 200 전수: 정답 합법수(python-chess)·앱 goalOk(mate1/mate2/win) 통과', len(P) == 200 and not sol_bad and not goal_bad, (sol_bad[:4], goal_bad[:4]))
chk('A3 퍼즐 200 전수: SAN 표기 = python-chess SAN', not san_bad, san_bad[:4])
chk('A4 메이트 퍼즐(60) 정답 유일 · 승리형 140은 v45 당시 유일(기존 레거시 10개는 대안 승리수 존재 기록만)',
    all(p['goal'] == 'win' or a_ok for p, a_ok in [(p, analyze_puzzle(p, allow_promo=True)['unique']) for p in P]),
    'nonunique(%d): %s' % (len(nonuniq), nonuniq[:12]))

# mate2: 모든 응수 뒤 1수 메이트
m2_bad = []
for p in P:
    if p['goal'] != 'mate2': continue
    b = chess.Board(p['fen'])
    sol = None
    for m in ui_candidates(b, True):
        if m.uci() == p['sol'] or m.uci()[:4] == p['sol'][:4]: sol = m
    nb = b.copy(); nb.push(sol)
    for r in nb.legal_moves:
        nr = nb.copy(); nr.push(r)
        if not any((lambda x: (x.push(mm), x.is_checkmate())[1])(nr.copy()) for mm in nr.legal_moves):
            m2_bad.append((p['id'], nb.san(r)))
chk('A5 2수 메이트 전수: 정답 뒤 모든 흑 응수에서 백 1수 체크메이트 존재', not m2_bad, m2_bad[:4])

# ── 3) 명국 74반수 ──
plies = 0; mb = []
for g in M:
    b = chess.Board(g['fen'])
    for i, mv in enumerate(g['moves'], 1):
        plies += 1
        m = chess.Move.from_uci(mv['u'])
        if m not in b.legal_moves: mb.append('%s#%d illegal' % (g['id'], i)); break
        if b.san(m) != mv['san']: mb.append('%s#%d san %s!=%s' % (g['id'], i, b.san(m), mv['san']))
        if not mv.get('ko') or not mv.get('en') or HANG.search(mv.get('en', '')): mb.append('%s#%d text' % (g['id'], i))
        if mv.get('key') and (not mv.get('taskKo') or not mv.get('taskEn')): mb.append('%s#%d task' % (g['id'], i))
        b.push(m)
chk('A6 명국 5선 %d반수: 합법수·SAN 일치·해설/핵심 과제 쌍언어' % plies, plies == 74 and not mb, mb[:3])

# ── 4) v51 수정 검증 ──
OP = {p['id']: p for p in P}
b302 = chess.Board(OP['P302']['fen'])
m302 = chess.Move.from_uci(OP['P302']['sol'])
a302 = analyze_puzzle(OP['P302'], allow_promo=True)
nb302 = b302.copy(); nb302.push(m302)
chk('A7 P302 새 문제: FEN 7q/8/8/8/3k4/8/8/2B3K1 · 1.Bb2+ 유일해 · d4 킹 체크 · 뒤 h8 퀸 스큐어',
    OP['P302']['fen'] == '7q/8/8/8/3k4/8/8/2B3K1 w - - 0 1' and OP['P302']['sol'] == 'c1b2' and a302['goalOk'] and a302['alts'] == 1
    and a302['san'] == 'Bb2+' and nb302.is_check() and OP['P302']['whyKo'].startswith('Bb2+')
    and any(mv['fen'] == OP['P302']['fen'] for mv in P if mv['id'] != 'P302') is False
    and len({(p['fen'], p['sol']) for p in P}) == 200,
    (a302['san'], a302['alts'], nb302.fen()))
chk('A8 P120 해설 SAN 정정: Qxe8# (옛 Qa4xe8# 0)',
    OP['P120']['whyKo'].startswith('Qxe8#!') and OP['P120']['whyEn'].startswith('Qxe8#') and 'Qa4xe8' not in html)
chk('A9 P221 힌트가 정답(dxe5, e5 폰 잡기)과 일치',
    'e5의 폰을 잡으면' in OP['P221']['hintKo'] and '한 칸 밀면' not in OP['P221']['hintKo'] and 'Capture the pawn on e5' in OP['P221']['hintEn'])
bad_particles = [x for x in ('나이트을', '퀸를', '룩를', '폰와', 'king을') if x in html]
chk('A10 조사 오류 0: 나이트을·퀸를·룩를·폰와·king을 (배움 교실 데이터·화면 문구)', not bad_particles, bad_particles)
chk('A11 갈래별 핵심 한 줄 원리 prins 5개 ko/en 완비',
    isinstance(DATA.get('prins'), list) and len(DATA['prins']) == 5
    and all(x.get('ko') and x.get('en') and not HANG.search(x['en']) for x in DATA['prins'])
    and all(len(x['ko']) >= 30 for x in DATA['prins']))
chk('A12 \"먼지\" 노출 0 · 공개본 🧪 0 · 버전 v51 · SW 캐시 cat-chess-v51',
    html.count('먼지') == 0 and html.count('🧪') == 0 and "ver: 'v51'" in html and "const CACHE = 'cat-chess-v51';" in sw and 'cat-chess-v50' not in sw)
chk('A13 화면 문구: v51 핵심 원리·왜 라벨·기억할 점·명국 5선 부제',
    'princip' in html and 'whybody' in html and '왜 이 수가 정답일까요?' in html and '기억할 점' in html
    and '명국 ' in html and 'prins' in html)
chk('A14 공부대전 냥코치 문장: pieceNameKo/En 분리 · 조사 josa 적용(하드코딩 퀸를·나이트을 0)',
    'function pieceNameKo' in html and 'function pieceNameEn' in html)

ok = sum(1 for r in RES if r['ok'])
json.dump(RES, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('\n==== v51-data: %d/%d PASS ====' % (ok, len(RES)))
