# -*- coding: utf-8 -*-
import sys, random
sys.path.insert(0,'.')
import chess, chesslib as L
def name(s): return chess.square_name(s)

def sample(wfixed, bfixed, wpieces, bpieces, want, tries=600, seed=1, strict=1, matmax=1200):
    """wfixed/bfixed: {'e1':'K','e8':'k'} 고정, wpieces/bpieces: {기물:개수} 랜덤 배치"""
    rnd = random.Random(seed)
    out = {}
    allsq = [s for s in chess.SQUARES]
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
        if not ok: continue
        bd = L.board_from({k:v for k,v in w.items()}, {k:v for k,v in b.items()})
        if not bd.is_valid() or bd.is_check(): continue
        wk = bd.king(chess.WHITE); bk = bd.king(chess.BLACK)
        if chess.square_distance(wk, bk) < 2: continue
        mw, mb = L.material(bd, chess.WHITE), L.material(bd, chess.BLACK)
        if abs(mw-mb) > matmax: continue
        hits = []
        for m in L.win_moves(bd, 200):
            tg = set(L.classify(bd, m))
            if tg & set(want): hits.append(m)
        if len(hits) != strict: continue
        m = hits[0]
        key = bd.fen().split(' ')[0]
        if key in out: continue
        nb = bd.copy(); nb.push(m)
        out[key] = dict(fen=key+' w - - 0 1', san=L.san(bd,m), uci=m.uci(),
                        tags=sorted(L.classify(bd,m)), mat=(mw,mb), n=len(w)+len(b))
    return list(out.values())

def show(t, rows, n=14):
    print('##', t, len(rows))
    for r in sorted(rows, key=lambda r: (r['n'], -abs(r['mat'][0]-r['mat'][1])))[:n]:
        print('  ', r['fen'], r['san'], r['tags'], 'mat', r['mat'])
