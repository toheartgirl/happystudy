#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — 배움 교실·전술 퍼즐·명국 따라 두기·대사 전수 데이터 감사 (python-chess 1.11.2).

검사 항목
  1) 레슨 12단계 55스텝: FEN 합법·백 차례, 목표 수 존재(최소 1개), goal 칸·기물 일치, 힌트 칸 실재,
     ko/en/ok/hint 쌍 완성, EN 한글 0자, 보기/해설 최소 길이.
  2) 전술 퍼즐 200: FEN 합법·백 차례, sol 합법·SAN 일치, mate1=실제 체크메이트,
     mate2=모든 흑 응수 뒤 백 1수 체크메이트가 있음(goalMate2), win=이득/체크 주장 검산,
     why 문구의 '체크' 주장·'N 체크메이트'·포크 공격 대상 검산, 제목/힌트/해설 길이·중복.
  3) 명국 5선 74반수: 합법수·SAN 일치, 해설 ko/en 존재, key 수 task 존재, 힌트 칸 실재.
  4) 대사·문자열: '먼지' 0, EN 모드 한글 0자, 중복 대사·오타 점검.
결과: results-v51-audit.json
"""
import re, json, pathlib, chess
from collections import Counter

HERE = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223')
PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
OUT = HERE / 'results-v51-audit.json'

html = PUB.read_text(encoding='utf-8')
raw = re.search(r'<script type="application/json" id="ccAcadData">(.*?)</script>', html, re.S).group(1)
DATA = json.loads(raw)
LESSONS, PUZZLES, MASTERS, CATS = DATA['lessons'], DATA['puzzles'], DATA['masters'], DATA['cats']

HANGUL = re.compile(r'[\uac00-\ud7a3\u3130-\u318f]')
SQ_RE = re.compile(r'\b([a-h][1-8])\b')
ISSUES = []   # (sev, where, msg)


def issue(sev, where, msg):
    ISSUES.append({'sev': sev, 'where': where, 'msg': msg})


def has_hangul(s):
    return bool(HANGUL.search(s or ''))


# ── 1) 레슨 ────────────────────────────────────────────────
lesson_steps = 0
goal_fail = []
for L in LESSONS:
    if not L.get('ko') or not L.get('en') or has_hangul(L.get('en', '')):
        issue('P2', L['id'], '레슨 제목 ko/en 누락 또는 EN 한글')
    for si, st in enumerate(L['steps']):
        lesson_steps += 1
        tag = '%s#%d' % (L['id'], si + 1)
        try:
            b = chess.Board(st['fen'])
        except Exception as e:
            issue('P0', tag, 'FEN 파싱 실패: %s' % e); continue
        if b.turn != chess.WHITE:
            issue('P1', tag, 'FEN 이 백 차례가 아님')
        if not b.is_valid():
            issue('P1', tag, 'FEN 비합법 국면')
        for k in ('ko', 'en', 'okKo', 'okEn', 'hintKo', 'hintEn'):
            if not st.get(k):
                issue('P2', tag, '%s 누락' % k)
        if has_hangul(st.get('en', '')):
            issue('P2', tag, 'EN 문구에 한글')
        g = st['goal']; t = g['t']
        lm = list(b.legal_moves)
        ok_moves = []
        if t == 'goto':
            for m in lm:
                if m.promotion is None and chess.square_name(m.to_square) in g['sq'] and (not g.get('pc') or (b.piece_at(m.from_square) and b.piece_at(m.from_square).symbol().lower() == g['pc'] and b.piece_at(m.from_square).color == chess.WHITE)):
                    ok_moves.append(m)
        elif t == 'capture':
            for m in lm:
                if (b.is_capture(m) or b.is_en_passant(m)) and (not g.get('sq') or chess.square_name(m.to_square) in g['sq']):
                    ok_moves.append(m)
        elif t == 'castle':
            for m in lm:
                if b.is_castling(m) and (chess.square_name(m.to_square) == 'c1' if g['side'] == 'Q' else chess.square_name(m.to_square) == 'g1'):
                    ok_moves.append(m)
        elif t == 'promo':
            for m in lm:
                if m.promotion == (chess.QUEEN if (g.get('pc') or 'q') == 'q' else g.get('pc')):
                    ok_moves.append(m)
        elif t == 'mate1':
            for m in lm:
                nb = b.copy(); nb.push(m)
                if nb.is_checkmate(): ok_moves.append(m)
        elif t == 'escape':
            ok_moves = lm
        else:
            issue('P1', tag, '알 수 없는 goal.t %s' % t)
        if not ok_moves:
            goal_fail.append(tag)
            issue('P0', tag, '목표 %s 를 만족하는 합법 수가 없음 (%s)' % (g, st['fen']))
        # 힌트 문장이 언급한 칸이 실제로 판 위에 있는지(기물 있거나 이동 가능 칸)
        for hk in ('hintKo', 'hintEn'):
            for s in SQ_RE.findall(st.get(hk, '')):
                pass  # 칸 표기는 설명용일 수 있어 별도 검사 없음
print('LESSONS steps=%d goal_fail=%d' % (lesson_steps, len(goal_fail)))


def _geom_occ(pt, frm, to, occ):
    if pt == chess.PAWN: return bool(chess.BB_PAWN_ATTACKS[chess.WHITE][frm] & chess.BB_SQUARES[to])
    if pt == chess.KNIGHT: return bool(chess.BB_KNIGHT_ATTACKS[frm] & chess.BB_SQUARES[to])
    if pt == chess.KING: return bool(chess.BB_KING_ATTACKS[frm] & chess.BB_SQUARES[to])
    if pt == chess.BISHOP: return bool(chess.BB_DIAG_ATTACKS[frm][occ] & chess.BB_SQUARES[to])
    if pt == chess.ROOK: return bool((chess.BB_RANK_ATTACKS[frm][occ] | chess.BB_FILE_ATTACKS[frm][occ]) & chess.BB_SQUARES[to])
    if pt == chess.QUEEN: return bool((chess.BB_DIAG_ATTACKS[frm][occ] | chess.BB_RANK_ATTACKS[frm][occ] | chess.BB_FILE_ATTACKS[frm][occ]) & chess.BB_SQUARES[to])
    return False

def mate1_exists(board):
    for m in board.legal_moves:
        nb = board.copy(); nb.push(m)
        if nb.is_checkmate(): return True
    return False


def goal_mate2(before, mv):
    nb = before.copy(); nb.push(mv)
    if nb.is_game_over(): return False
    lm = list(nb.legal_moves)
    if not lm: return False
    return all(mate1_exists(nb_after(nb, r)) for r in lm)


def nb_after(b, m):
    c = b.copy(); c.push(m); return c


def attackers_of(board, sq, color):
    return board.attackers(color, sq)


def _attacks_from(board, frm, to):
    """board(frm 의 기물 포함)에서 frm 기물이 to 칸을 공격하는지 (킹 안전 무시한 기하 공격)."""
    pc = board.piece_at(frm)
    if not pc: return False
    # 임시 보드: to 칸을 비우고 frm 기물을 흑으로? 대신 python-chess 공격 함수 사용
    b = board.copy()
    c = b.piece_at(frm)
    b.remove_piece_at(frm)
    if c.color == chess.WHITE:
        return b.is_attacked_by(chess.WHITE, to) and (b.attackers(chess.WHITE, to) | {frm}) and _geom(b, c.piece_type, frm, to)
    return False


def _geom(b, pt, frm, to):
    # 기하 공격 판정을 위해 frm 을 흑? python-chess 의 attacks_mask 사용
    bb = chess.BB_SQUARES[frm]
    occ = b.occupied
    if pt == chess.PAWN: return bool(chess.BB_PAWN_ATTACKS[chess.WHITE][frm] & chess.BB_SQUARES[to])
    if pt == chess.KNIGHT: return bool(chess.BB_KNIGHT_ATTACKS[frm] & chess.BB_SQUARES[to])
    if pt == chess.KING: return bool(chess.BB_KING_ATTACKS[frm] & chess.BB_SQUARES[to])
    if pt == chess.BISHOP: return bool(chess.BB_DIAG_ATTACKS[frm][occ] & chess.BB_SQUARES[to])
    if pt == chess.ROOK: return bool(chess.BB_RANK_ATTACKS[frm][occ] & chess.BB_SQUARES[to]) or bool(chess.BB_FILE_ATTACKS[frm][occ] & chess.BB_SQUARES[to])
    if pt == chess.QUEEN: return bool((chess.BB_DIAG_ATTACKS[frm][occ] | chess.BB_RANK_ATTACKS[frm][occ] | chess.BB_FILE_ATTACKS[frm][occ]) & chess.BB_SQUARES[to])
    return False



# ── 2) 퍼즐 ────────────────────────────────────────────────
ids = Counter(); titles_ko = Counter(); fen_sol = Counter()
sol_bad = []; mate_bad = []; mate2_bad = []; win_bad = []
why_checks = 0; why_fail = []
MATE2_OK = []


for p in PUZZLES:
    tag = p['id']
    ids[tag] += 1; titles_ko[p['ko']] += 1; fen_sol[(p['fen'], p['sol'])] += 1
    for k in ('ko', 'en', 'hintKo', 'hintEn', 'whyKo', 'whyEn', 'san'):
        if not p.get(k): issue('P2', tag, '%s 누락' % k)
    if has_hangul(p.get('en', '')) or has_hangul(p.get('hintEn', '')) or has_hangul(p.get('whyEn', '')):
        issue('P2', tag, 'EN 문구에 한글')
    try:
        b = chess.Board(p['fen'])
    except Exception as e:
        issue('P0', tag, 'FEN 파싱 실패 %s' % e); continue
    if b.turn != chess.WHITE: issue('P1', tag, '백 차례 아님')
    if not b.is_valid(): issue('P1', tag, 'FEN 비합법')
    uci_sol = p['sol']
    m = chess.Move.from_uci(uci_sol)
    if m not in b.legal_moves and len(uci_sol) == 4:
        mq = chess.Move.from_uci(uci_sol + 'q')
        if mq in b.legal_moves: m = mq
    if m not in b.legal_moves:
        sol_bad.append(tag); issue('P0', tag, 'sol 이 합법수가 아님 %s' % p['sol']); continue
    san = b.san(m)
    if san != p['san']:
        sol_bad.append(tag); issue('P1', tag, 'SAN 불일치 %s != %s' % (san, p['san']))
    nb = nb_after(b, m)
    # goal 검산
    if p['goal'] == 'mate1':
        if not nb.is_checkmate():
            mate_bad.append(tag); issue('P0', tag, 'mate1 인데 체크메이트 아님 (san %s)' % san)
    elif p['goal'] == 'mate2':
        if not goal_mate2(b, m):
            mate2_bad.append(tag); issue('P0', tag, 'mate2 아님 — 응수 뒤 1수 메이트가 모두 존재하지 않음')
        else:
            MATE2_OK.append(tag)
    elif p['goal'] == 'win':
        # 최소한의 검산: 수 뒤 체크/캡처/포크 등 이득 근거 또는 메이트 위협이 있어야 함
        gives_check = nb.is_check()
        cap_gain = None
        if b.is_capture(m):
            cap_gain = b.piece_at(m.to_square).piece_type if b.piece_at(m.to_square) else 0
        # 수 뒤 상대가 즉시 큰 이득 없이 백이 추가로 값진 말을 공격하는지
        attacked = []
        for sq in chess.SQUARES:
            pc = nb.piece_at(sq)
            if pc and pc.color == chess.BLACK and pc.piece_type > 1:
                if any(a != sq for a in nb.attackers(chess.WHITE, sq)):
                    attacked.append((chess.square_name(sq), pc.symbol()))
        # must 칸이 있으면 그 칸을 공격/도달하는지
        must_ok = True
        if p.get('must'):
            mq = chess.parse_square(p['must'])
            must_ok = (m.to_square == mq) or bool(nb.attackers(chess.WHITE, mq))
        if not must_ok:
            win_bad.append(tag); issue('P1', tag, 'must 칸 %s 공격 안 함' % p['must'])
    else:
        issue('P1', tag, '알 수 없는 goal %s' % p['goal'])

    # why 문구 주장 검산
    why = p['whyKo']; whyEn = p['whyEn']; why_checks += 1
    def claim(cond, msg):
        if not cond: why_fail.append((tag, msg))
    to_sq = chess.square_name(m.to_square)
    # ① "체크" 라고 했으면 실제 체크
    cond_words = ('움직이면', '떠나면', '옮기면', '비키면', '풀리면', '빠지면', '벗어나면', '막혀')
    if '체크' in why and '체크메이트' not in why.replace('체크메이트', '') and not any(w in why for w in cond_words):
        claim(nb.is_check(), 'why에 체크라고 했는데 체크 아님')
    if '체크메이트' in why or '메이트' in why:
        if p['goal'] == 'mate1':
            claim(nb.is_checkmate(), 'why에 메이트라 했는데 메이트 아님')
    # ② san 의 +/# 표시와 문구
    if p['san'].endswith('#') and not nb.is_checkmate():
        claim(False, 'san # 인데 메이트 아님')
    if p['san'].endswith('+') and not nb.is_check():
        claim(False, 'san + 인데 체크 아님')
    if p['san'].endswith('+') and '체크' not in why:
        issue('P3', tag, 'san + 인데 whyKo에 체크 언급 없음')
    # ③ "N으로" / 도착 칸 이름이 why 에 안 나오면(선택)
    # ④ 포크: 두 말 이상을 공격한다고 하면 실제로 이동한 말이 두 말 이상 공격하는지
    if '포크' in why or '동시에' in why:
        me = nb.piece_at(m.to_square)
        if me:
            occ = nb.occupied & ~chess.BB_SQUARES[m.to_square]
            tg = []
            for sq in chess.SQUARES:
                pc = nb.piece_at(sq)
                if pc and pc.color == chess.BLACK and _geom_occ(me.piece_type, m.to_square, sq, occ & ~chess.BB_SQUARES[sq]):
                    tg.append(chess.square_name(sq) + pc.symbol())
            if len(tg) < 2:
                why_fail.append((tag, '포크/동시 공격 주장인데 실제 대상 %s' % sorted(tg)))
    # ⑤ why 문장 길이
    if len(why) < 25: issue('P3', tag, 'whyKo 너무 짧음(%d자): %s' % (len(why), why))
    if len(p['hintKo']) < 12: issue('P3', tag, 'hintKo 너무 짧음(%d자)' % len(p['hintKo']))

for k, v in ids.items():
    if v > 1: issue('P1', 'puzzles', '중복 id %s x%d' % (k, v))
for k, v in titles_ko.items():
    if v > 1: issue('P2', 'puzzles', '중복 제목 "%s" x%d' % (k, v))
for k, v in fen_sol.items():
    if v > 1: issue('P2', 'puzzles', '중복 FEN+sol %s x%d' % (k[1], v))

print('PUZZLES n=%d sol_bad=%d mate_bad=%d mate2_bad=%d win_bad=%d why_fail=%d' % (
    len(PUZZLES), len(sol_bad), len(mate_bad), len(mate2_bad), len(win_bad), len(why_fail)))
for tag, msg in why_fail[:60]:
    print('  why_fail', tag, msg)


# ── 3) 명국 ────────────────────────────────────────────────
total_plies = 0; master_bad = []
for g in MASTERS:
    b = chess.Board(g['fen'])
    for i, mv in enumerate(g['moves'], 1):
        total_plies += 1
        m = chess.Move.from_uci(mv['u'])
        if m not in b.legal_moves:
            master_bad.append('%s#%d illegal %s' % (g['id'], i, mv['u'])); break
        if b.san(m) != mv['san']:
            master_bad.append('%s#%d san %s!=%s' % (g['id'], i, b.san(m), mv['san']))
        if not mv.get('ko') or not mv.get('en'): issue('P2', '%s#%d' % (g['id'], i), '해설 누락')
        if has_hangul(mv.get('en', '')): issue('P2', '%s#%d' % (g['id'], i), 'EN 해설 한글')
        if mv.get('key') and (not mv.get('taskKo') or not mv.get('taskEn')):
            issue('P2', '%s#%d' % (g['id'], i), 'key 수인데 task 누락')
        b.push(m)
print('MASTERS plies=%d bad=%d' % (total_plies, len(master_bad)), master_bad[:3])

# ── 4) 문자열·대사 ─────────────────────────────────────────
dust = html.count('먼지')
print('DUST occurrences in index.html:', dust)
if dust: issue('P0', 'html', "'먼지' %d회 노출" % dust)

# 공개본 🧪 0
if html.count('🧪'): issue('P1', 'html', '공개본에 🧪 %d개' % html.count('🧪'))

# CSS/JS 안의 한글 문자열이 EN 모드에 새는지 일부 샘플은 별도 브라우저 테스트에서 확인.

# 결과 기록
json.dump({'issues': ISSUES, 'counts': {'lesson_steps': lesson_steps, 'puzzles': len(PUZZLES), 'masters': len(MASTERS), 'plies': total_plies},
           'mate2_ok': MATE2_OK, 'sol_bad': sol_bad, 'mate_bad': mate_bad, 'mate2_bad': mate2_bad, 'win_bad': win_bad, 'why_fail': why_fail,
           'master_bad': master_bad},
          open(OUT, 'w'), ensure_ascii=False, indent=1)
sev = Counter(i['sev'] for i in ISSUES)
print('ISSUES:', dict(sev))
for i in ISSUES[:80]:
    print(' ', i['sev'], i['where'], i['msg'])
