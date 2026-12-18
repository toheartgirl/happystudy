import sys; sys.path.insert(0,'.'); sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v27/_src')
import nav
from krlib import *
recs=load_recs()
chars='慨槪旣屛殺御與譽爵奬響戱隣'
def best(c):
    order=['kr','jp','cn','tw']
    best=None
    for k in order:
        r=recs.get((c,k))
        if not r: continue
        S,M,T=rec_to_km(r)
        nv=nav.load_char(c) if True else None
        navm=[it['pts'] for it in nv]
        asg,cost=nav.assign(navm,M)
        tot=sum(cost[i][j] for i,j in enumerate(asg) if j>=0)
        nmatch=sum(1 for j in asg if j>=0)
        sc=tot/max(nmatch,1)+0.3*abs(len(M)-len(navm))
        if best is None or sc<best[0]: best=(sc,k,r,S,M,T,asg,cost)
    return best
for c in chars:
    b=best(c)
    if not b: print('==',c,'no cand'); continue
    sc,k,r,S,M,T,asg,cost=b
    print(f'== {c} cand={k} n={len(M)} score={sc:.3f}')
    used=set(j for j in asg if j>=0)
    for j,(s,m,t) in enumerate(zip(S,M,T)):
        p0=[round(v) for v in m[0]]; p1=[round(v) for v in m[-1]]
        tag='' if j in used else '  <== UNUSED'
        print(f'   cand#{j:2d} {t} {p0}->{p1}{tag}')
    print('   nav->cand:', asg)
