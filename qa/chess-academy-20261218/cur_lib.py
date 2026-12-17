# -*- coding: utf-8 -*-
import sys; sys.path.insert(0,'.')
import chess, chesslib as L

def parse(s):
    d = {}
    if not s: return d
    for tok in s.replace(' ', '').split(','):
        if not tok: continue
        pc = tok[0]; sq = tok[1:]
        d[sq] = pc if pc.isupper() else pc.lower()
    return d

def make(item):
    bd = L.board_from(parse(item['W']), parse(item['B']))
    return bd

def goal_ok(b0, m, goal, must=None):
    """앱의 판정과 같은 규칙"""
    nb = b0.copy(); nb.push(m)
    if goal == 'mate1':
        return nb.is_checkmate()
    if goal == 'mate2':
        if nb.is_checkmate(): return False
        if nb.is_game_over(): return False
        reps = list(nb.legal_moves)
        if not reps: return False
        for r in reps:
            nb2 = nb.copy(); nb2.push(r)
            if not L.mates_in_1(nb2): return False
        return True
    if goal == 'win':
        if must and (m.uci()[2:4] != must) and not nb.is_attacked_by(chess.WHITE, chess.parse_square(must)):
            return False
        base = L.material(b0, chess.WHITE) - L.material(b0, chess.BLACK)
        if L.see(b0, m) >= 200: return True
        if nb.is_checkmate(): return True
        if nb.is_game_over(): return False
        for r in nb.legal_moves:
            nb2 = nb.copy(); nb2.push(r)
            if L.mates_in_1(nb2): continue
            adv = L.material(nb2, chess.WHITE) - L.material(nb2, chess.BLACK) - base
            if adv >= 200: continue
            if L.max_see(nb2) < 200: return False
        return True
    return False

def puzzle_report(item):
    b0 = make(item)
    sol = chess.Move.from_uci(item['sol'])
    info = dict(id=item['id'], fen=b0.fen().split(' ')[0], legal=sol in b0.legal_moves,
                san=None, goal_ok=False, alts=0)
    if info['legal']:
        info['san'] = L.san(b0, sol)
        info['goal_ok'] = goal_ok(b0, sol, item['goal'], item.get('must'))
        info['alts'] = sum(1 for m in b0.legal_moves if goal_ok(b0, m, item['goal'], item.get('must')))
        info['tags'] = L.classify(b0, sol)
        info['see'] = L.see(b0, sol)
    info['valid'] = b0.is_valid()
    return info

def lesson_report(step):
    bd = L.board_from(parse(step['W']), parse(step['B']), cast=step.get('cast','-'), ep=step.get('ep'))
    g = step['goal']
    hits = []
    for m in bd.legal_moves:
        nb = bd.copy(); nb.push(m); u = m.uci()
        if g['t'] == 'goto':
            sq = g['sq'] if isinstance(g['sq'], list) else [g['sq']]
            if m.uci()[2:4] in sq and (not g.get('pc') or bd.piece_at(m.from_square).symbol().lower() == g['pc']):
                hits.append(u)
        elif g['t'] == 'capture':
            if bd.is_capture(m) and (not g.get('sq') or m.uci()[2:4] in (g['sq'] if isinstance(g['sq'], list) else [g['sq']])):
                hits.append(u)
        elif g['t'] == 'castle':
            if bd.is_castling(m) and ('K' if m.to_square > m.from_square else 'Q') == g['side']:
                hits.append(u)
        elif g['t'] == 'promo':
            if m.promotion and chess.piece_symbol(m.promotion) == g.get('pc','q'): hits.append(u)
        elif g['t'] == 'mate1':
            nn = bd.copy(); nn.push(m)
            if nn.is_checkmate(): hits.append(u)
        elif g['t'] == 'escape':
            hits.append(u)   # 체크 탈출: 모든 합법수가 곧 탈출
    return dict(fen=bd.fen().split(' ')[0], hits=hits, valid=bd.is_valid(), check=bd.is_check(), n=len(list(bd.legal_moves)))
