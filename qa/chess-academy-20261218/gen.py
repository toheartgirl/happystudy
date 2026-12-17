# -*- coding: utf-8 -*-
import sys, random, json, itertools
sys.path.insert(0,'.')
import chess, chesslib as L

random.seed(int(sys.argv[2]) if len(sys.argv)>2 else 7)
S = chess.SQUARES
def name(s): return chess.square_name(s)

def build(w, b):
    bd = L.board_from(w, b)
    if not bd.is_valid(): return None
    if bd.is_check(): return None          # white(움직이는 쪽)가 체크면 제외
    return bd

def gen(bk, wpawn, bpawn, wpieces, bpieces, tries=4000, mate_fn=None, max_sols=1):
    """bk: 흑 킹 자리, wpawn/bpawn: 고정 폰 리스트, wpieces/bpieces: {기물:개수}"""
    res = {}
    pool = [s for s in S if s != chess.parse_square(bk)]
    for _ in range(tries):
        free = [s for s in pool]
        random.shuffle(free)
        w, b = {}, {}
        okpos = True
        wk = free.pop()
        w[name(wk)] = 'K'
        for sq in wpawn:
            if sq in w or sq in b: okpos=False; break
            w[sq] = 'P'
        for sq in bpawn:
            if sq in w or sq in b: okpos=False; break
            b[sq] = 'p'
        b[bk] = 'k'
        if not okpos: continue
        for pc, n in wpieces.items():
            for _i in range(n):
                if not free: okpos=False; break
                sq = name(free.pop())
                if sq in w or sq in b: okpos=False; break
                w[sq] = pc
        for pc, n in bpieces.items():
            for _i in range(n):
                if not free: okpos=False; break
                sq = name(free.pop())
                if sq in w or sq in b: okpos=False; break
                b[sq] = pc
        if not okpos: continue
        bd = build(w, b)
        if bd is None: continue
        if chess.square_distance(wk, chess.parse_square(bk)) < 2: continue
        # 폰은 1·8랭크에 못 섬
        bad = False
        for sq, pc in list(w.items()) + list(b.items()):
            if pc.lower() == 'p' and chess.square_rank(chess.parse_square(sq)) in (0,7): bad=True
        if bad: continue
        ms = (mate_fn or L.mates_in_1)(bd)
        if not ms or len(ms) > max_sols: continue
        key = bd.fen()
        if key in res: continue
        mw, mb = L.material(bd, chess.WHITE), L.material(bd, chess.BLACK)
        res[key] = dict(fen=key.split(' ')[0] + ' w - - 0 1',
                        san=[L.san(bd,m) for m in ms], uci=[m.uci() for m in ms],
                        mat=(mw,mb), pieces=len(w)+len(b))
    return list(res.values())

def show(title, rows, n=12):
    print('##', title, len(rows))
    rows = sorted(rows, key=lambda r: (-(r['mat'][0]-r['mat'][1]), r['pieces']))
    for r in rows[:n]:
        print('  ', r['fen'], r['san'], 'mat', r['mat'])
