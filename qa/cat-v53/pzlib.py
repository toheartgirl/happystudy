# -*- coding: utf-8 -*-
"""고양이 체스 v45 — 전술 퍼즐 저작·검증 라이브러리.

앱(ACAD)의 판정 로직(goalOk / goalWin / goalMate2 / seeGain / maxSee / mate1Here)을
python-chess 로 그대로 옮긴 것. 퍼즐이 '앱에서 실제로 정답 처리되는지'와
'정답이 유일한지(alts)'를 독립적으로 계산한다.
"""
import chess

PVAL = {'p': 100, 'n': 320, 'b': 335, 'r': 500, 'q': 950, 'k': 0}
VAL = PVAL
SQ = chess.square_name
NAMES = {v: k for k, v in
         [('p', 'p'), ('n', 'n'), ('b', 'b'), ('r', 'r'), ('q', 'q'), ('k', 'k')]}


def board_from(white, black, turn=chess.WHITE, cast='-', ep=None):
    b = chess.Board(None)
    for sq, pc in white.items():
        b.set_piece_at(chess.parse_square(sq), chess.Piece.from_symbol(pc.upper()))
    for sq, pc in black.items():
        b.set_piece_at(chess.parse_square(sq), chess.Piece.from_symbol(pc))
    b.turn = turn
    b.castling_rights = 0
    if cast and cast != '-':
        for ch in cast:
            b.castling_rights |= {'K': chess.BB_H1, 'Q': chess.BB_A1,
                                  'k': chess.BB_H8, 'q': chess.BB_A8}[ch]
    if ep:
        b.ep_square = chess.parse_square(ep)
    return b


def to_board(spec, turn='w', cast='-', ep=None):
    """spec: {'W': 'Kg1,Rd1,Pf2', 'B': 'kg8,pf7'} 또는 (W,B)"""
    W = spec['W'] if isinstance(spec, dict) else spec[0]
    B = spec['B'] if isinstance(spec, dict) else spec[1]
    white, black = {}, {}
    for item in [x for x in W.split(',') if x]:
        t, sq = item[0], item[1:]
        white[sq] = t.lower()
    for item in [x for x in B.split(',') if x]:
        t, sq = item[0], item[1:]
        black[sq] = t.lower()
    return board_from(white, black, chess.WHITE if turn == 'w' else chess.BLACK, cast, ep)


def uci(m):
    return m.uci()


def find_move(b, sol):
    """sol 'd1d8' (프로모션은 'b7b8q') → chess.Move"""
    for m in b.legal_moves:
        if m.uci() == sol:
            return m
    return None


def legal_san(b, m):
    try:
        return b.san(m)
    except Exception:
        return m.uci()


# ── 앱의 seeGain / maxSee / mate1Here / goal* 를 그대로 옮긴 것 ──
def apply_move(b, m):
    nb = b.copy()
    nb.push(m)
    return nb


def _pval(t):
    return PVAL[t] if t else 0


def see_gain(s0, mv, depth=0):
    if depth > 4:
        return 0
    cap = 0
    if s0.is_en_passant(mv):
        cap = 100
    elif s0.piece_at(mv.to_square):
        cap = _pval(s0.piece_at(mv.to_square).symbol().lower())
    if mv.promotion:
        cap += _pval(chess.piece_symbol(mv.promotion).lower()) - 100
    ns = apply_move(s0, mv)
    best = 0
    for m in ns.legal_moves:
        if m.to_square != mv.to_square:
            continue
        if m.promotion:
            continue
        g = see_gain(ns, m, depth + 1)
        if g > best:
            best = g
    return cap - best


def max_see(s):
    best = -99999
    for m in s.legal_moves:
        g = see_gain(s, m, 0)
        if g > best:
            best = g
    return best


def mate1_here(s):
    for m in s.legal_moves:
        if apply_move(s, m).is_checkmate():
            return True
    return False


def is_mate(s):
    return s.is_checkmate()


def status_play(s):
    """앱 statusOf: 'play' 이외면 판 종료"""
    lm = list(s.legal_moves)
    if not lm:
        return 'mate' if s.is_check() else 'stale'
    return 'play'


def goal_mate2(before, mv):
    nb = apply_move(before, mv)
    if status_play(nb) != 'play':
        return False
    reps = list(nb.legal_moves)
    if not reps:
        return False
    for r in reps:
        if not mate1_here(apply_move(nb, r)):
            return False
    return True


def mat_of(s, color):
    m = 0
    for q in chess.SQUARES:
        p = s.piece_at(q)
        if p and p.color == color:
            m += _pval(p.symbol().lower())
    return m


def goal_win(before, mv, must=None):
    nb = apply_move(before, mv)
    if must and SQ(mv.to_square) != must and not nb.is_attacked_by(chess.WHITE, chess.parse_square(must)):
        return False
    base = mat_of(before, chess.WHITE) - mat_of(before, chess.BLACK)
    if see_gain(before, mv, 0) >= 200:
        return True
    if nb.is_checkmate():
        return True
    reps = list(nb.legal_moves)
    if not reps:
        return False
    for r in reps:
        nr = apply_move(nb, r)
        if mate1_here(nr):
            continue
        adv = mat_of(nr, chess.WHITE) - mat_of(nr, chess.BLACK) - base
        if adv >= 200:
            continue
        if max_see(nr) < 200:
            return False
    return True


def goal_ok(before, mv, goal, must=None):
    if goal == 'mate1':
        return apply_move(before, mv).is_checkmate()
    if goal == 'mate2':
        return goal_mate2(before, mv)
    if goal == 'win':
        return goal_win(before, mv, must)
    return False


def app_moves(b):
    """앱 verifyAll 의 후보 수 목록 — 프로모션 수는 제외한다(기존 동작)."""
    return [m for m in b.legal_moves if not m.promotion]


def ui_candidates(b, allow_promo=False):
    """앱 화면에서 실제로 둘 수 있는 수 — 승급은 퀸 승급만(교실은 자동 퀸 승급)."""
    out = []
    for m in b.legal_moves:
        if not m.promotion:
            out.append(m)
        elif allow_promo and m.promotion == chess.QUEEN:
            out.append(m)
    return out


def analyze_puzzle(p, allow_promo=False):
    """앱 verifyAll 과 같은 방식으로 기록 + python-chess 세부 정보."""
    b = chess.Board(p['fen'])
    out = {'id': p['id'], 'cat': p['cat'], 'lv': p.get('lv'), 'goal': p['goal']}
    sol = None
    cand = ui_candidates(b, allow_promo)
    for m in cand:
        u = m.uci()
        if u == p['sol'] or (allow_promo and m.promotion and u[:4] == p['sol'][:4]):
            sol = m
            break
    out['legal'] = sol is not None
    if not sol:
        return out
    out['san'] = legal_san(b, sol)
    out['goalOk'] = goal_ok(b, sol, p['goal'], p.get('must'))
    alts = 0
    alts_list = []
    for m in cand:
        if goal_ok(b, m, p['goal'], p.get('must')):
            alts += 1
            alts_list.append(m.uci())
    out['alts'] = alts
    out['alts_list'] = alts_list
    if p['goal'] == 'mate2':
        after = apply_move(b, sol)
        reps = list(after.legal_moves)
        out['replies'] = len(reps)
        out['allMateNext'] = all(mate1_here(apply_move(after, r)) for r in reps)
        if not out['allMateNext']:
            out['goalOk'] = False
    # 추가 독립 검증
    if p['goal'] == 'mate1':
        mates = [m for m in cand if apply_move(b, m).is_checkmate()]
        out['mate1_count'] = len(mates)
        out['unique'] = len(mates) == 1
    elif p['goal'] == 'mate2':
        b2 = chess.Board(p['fen'])
        s2 = []
        for m in ui_candidates(b2, allow_promo):
            if goal_mate2(b2, m):
                s2.append(m.uci())
        out['mate2_sols'] = s2
        out['unique'] = len(s2) == 1
    else:
        out['unique'] = (alts == 1)
    return out
