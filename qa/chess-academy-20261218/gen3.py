# -*- coding: utf-8 -*-
import sys, random
sys.path.insert(0,'.')
import chess, chesslib as L
def name(s): return chess.square_name(s)

def sample(wfixed, bfixed, wpieces, bpieces, want, tries=800, seed=1, matlan=(None,None), maxpieces=9):
    rnd = random.Random(seed)
    out = {}
    allsq = list(chess.SQUARES)
    for _ in range(tries):
        occ = set()
        w = dict(wfixed); b = dict(bfixed)
        for d in (w, b):
            for k in d: occ.add(chess.parse_square(k))
        free = [s for s in allsq if s not in occ]
        rnd.shuffle(free)
        ok = True
        for d, spec in ((w, wpieces), (b, bpieces)):
            for pc, n in spec.items():
                for _i in range(n):
                    if not free: ok=False; break
                    sq = free.pop()
                    if pc.lower()=='p' and chess.square_rank(sq) in (0,7): ok=False; break
                    d[name(sq)] = pc
        if not ok or len(w)+len(b) > maxpieces: continue
        bd = L.board_from(w, b)
        if not bd.is_valid() or bd.is_check(): continue
        wk = bd.king(chess.WHITE); bk = bd.king(chess.BLACK)
        if chess.square_distance(wk, bk) < 2: continue
        mw, mb = L.material(bd, chess.WHITE), L.material(bd, chess.BLACK)
        d0 = mw - mb
        if matlan[0] is not None and d0 < matlan[0]: continue
        if matlan[1] is not None and d0 > matlan[1]: continue
        wins = L.win_moves(bd, 200)
        if len(wins) != 1: continue
        m = wins[0]
        tg = set(L.classify(bd, m))
        if not (tg & set(want)): continue
        key = bd.fen().split(' ')[0]
        if key in out: continue
        out[key] = dict(fen=key+' w - - 0 1', san=L.san(bd,m), uci=m.uci(),
                        tags=sorted(tg), mat=(mw,mb), n=len(w)+len(b),
                        w=w, b=b)
    return list(out.values())

def show(t, rows, n=16):
    print('##', t, len(rows))
    for r in sorted(rows, key=lambda r: (r['n'], abs(r['mat'][0]-r['mat'][1])))[:n]:
        print('  ', r['fen'], r['san'], r['tags'], 'mat', r['mat'])
