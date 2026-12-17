# -*- coding: utf-8 -*-
"""고양이 체스 배움 교실 — 퍼즐 저작/검증 도우미 (python-chess)"""
import chess, random, itertools

VAL = {'p':100,'n':320,'b':330,'r':500,'q':900,'k':0}
NAMESQ = chess.SQUARE_NAMES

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
            b.castling_rights |= {'K':chess.BB_H1,'Q':chess.BB_A1,'k':chess.BB_H8,'q':chess.BB_A8}.get(ch,0)
    if ep:
        b.ep_square = chess.parse_square(ep)
    return b

def san(b, mv):
    try: return b.san(mv)
    except Exception: return mv.uci()

def see(b, mv):
    """이 수를 둔 쪽이 얻는 순수 기물 이득 (간이 SEE)"""
    cap = 0
    tgt = b.piece_at(mv.to_square)
    if b.is_en_passant(mv): cap = 100
    elif tgt: cap = VAL[tgt.symbol().lower()]
    if mv.promotion: cap += VAL[chess.piece_symbol(mv.promotion)] - 100
    nb = b.copy(); nb.push(mv)
    best = 0
    for m in nb.legal_moves:
        if m.to_square != mv.to_square: continue
        if m.promotion: continue
        g = see(nb, m)
        if g > best: best = g
    return cap - best

def max_see(b):
    best = -99999
    for m in b.legal_moves:
        g = see(b, m)
        if g > best: best = g
    return best

def mates_in_1(b):
    out = []
    for m in b.legal_moves:
        nb = b.copy(); nb.push(m)
        if nb.is_checkmate(): out.append(m)
    return out

def force_mate_in_2(b):
    """1수 뒤 어떤 응수에도 2수째 메이트가 되는 수들"""
    out = []
    for m in b.legal_moves:
        nb = b.copy(); nb.push(m)
        if nb.is_game_over(): continue
        if not mates_in_1(nb):          # 이미 메이트면 1수 메이트
            pass
        ok = True
        replies = list(nb.legal_moves)
        if not replies: continue
        for r in replies:
            nb2 = nb.copy(); nb2.push(r)
            if not mates_in_1(nb2): ok = False; break
        if ok: out.append(m)
    return out

def win_moves(b, thr=200):
    """둔 뒤 상대가 무엇을 두든 화이트가 thr 이상 이득을 볼 수 있는 수 + 즉시 이득 수"""
    out = []
    for m in b.legal_moves:
        if see(b, m) >= thr:
            out.append(m); continue
        nb = b.copy(); nb.push(m)
        if nb.is_checkmate(): out.append(m); continue
        if nb.is_game_over(): continue
        ok = True
        for r in nb.legal_moves:
            nb2 = nb.copy(); nb2.push(r)
            if mates_in_1(nb2):     # 상대가 둔 뒤 화이트가 1수 메이트면 OK (이득 이상)
                continue
            if max_see(nb2) < thr: ok = False; break
        if ok: out.append(m)
    return out

def material(b, color):
    s = 0
    for sq in chess.SQUARES:
        p = b.piece_at(sq)
        if p and p.color == color: s += VAL[p.symbol().lower()]
    return s

def attack_targets(b, sq):
    """sq에 있는 (방금 움직인) 기물이 공격하는 상대 기물 목록"""
    out = []
    p = b.piece_at(sq)
    if not p: return out
    for t in b.attacks(sq):
        q = b.piece_at(t)
        if q and q.color != p.color:
            out.append((t, q.symbol().lower(), VAL[q.symbol().lower()]))
    return out

def classify(b0, mv, thr=200):
    """수 두기 전 보드 b0 에서 mv의 전술 이름 추정"""
    tags = []
    nb = b0.copy(); nb.push(mv)
    to = mv.to_square
    pc = b0.piece_at(mv.from_square)
    tgt = attack_targets(nb, to)
    big = [x for x in tgt if x[2] >= 300]
    king_atk = nb.is_check()
    if king_atk and len(big) >= 1: tags.append('fork')          # 킹 + 기물 동시 공격
    if not king_atk and len(big) >= 2: tags.append('fork')
    if nb.is_check() and len(big) >= 1: pass
    # 스큐어: 체크 후 같은 선상 뒤에 큰 기물
    if king_atk:
        bk = nb.king(not pc.color)
        # 같은 랭크/파일/대각선 방향으로 뒤쪽 기물
        for d in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
            f = chess.square_file(bk)+d[0]; r = chess.square_rank(bk)+d[1]
            line = []
            while 0 <= f < 8 and 0 <= r < 8:
                line.append(chess.square(f,r)); f+=d[0]; r+=d[1]
            if line and nb.piece_at(line[0]) is None:
                for s in line:
                    q = nb.piece_at(s)
                    if q:
                        if q.color != pc.color and VAL[q.symbol().lower()] >= 500: tags.append('skewer')
                        break
    # 디스커버드 체크: 움직인 기물 외 다른 화이트 기물이 체크
    if nb.is_check():
        checkers = nb.checkers()
        if len(checkers) >= 2: tags.append('double')
        elif checkers and to not in checkers: tags.append('discovered')
    # 핀: 새로 생긴 절대 핀
    for s, p2 in nb.piece_map().items():
        if p2.color != pc.color and nb.is_pinned(p2.color, s): tags.append('pin')
    return sorted(set(tags))
