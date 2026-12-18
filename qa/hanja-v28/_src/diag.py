# -*- coding: utf-8 -*-
import sys, json, re
sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v27/_src')
sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v28/_src')
from krlib import *
import nav
recs=load_recs()
D=load_D(); DD=D['d']; ALIAS=D['alias']
import glob,os
chars='慨槪旣屛殺御與譽爵奬響戱隣'
def navof(c):
    cp='%04X'%ord(c)
    return f'/workspace/work/happystudy/qa/hanja-v28/nref/naver_{cp}.svg'
def cand(c):
    for k in ('kr','jp','cn','tw'):
        r=recs.get((c,k))
        if r: return k,r
    return None,None
for c in chars:
    p=navof(c)
    if not os.path.exists(p):
        print('==',c,'NO NAV'); continue
    t,items=nav.parse_svg(p); items=nav.to_app(items)
    navpt=[it['pts'] for it in items]
    nbox=nav.bbox([p for s in navpt for p in s])
    k,r=cand(c)
    print(f'== {c}  naver={len(navpt)}획  (bbox {nbox[0]:.0f},{nbox[1]:.0f}-{nbox[2]:.0f},{nbox[3]:.0f})  cand={k}:{len(r["strokes"]) if r else None}')
    if not r: 
        continue
    S,M,T=rec_to_km(r); cbox=bbox_med(M)
    print(f'   cand bbox {cbox[0]:.0f},{cbox[1]:.0f}-{cbox[2]:.0f},{cbox[3]:.0f}')
    asg,cost=nav.assign(navpt,M,nbox,cbox)
    for i,(pts,it) in enumerate(zip(navpt,items)):
        b=nav.bbox(pts)
        j=asg[i]
        extra=''
        if j>=0:
            cm=M[j]; cb=bbox_med([cm])
            extra=f'cand#{j} {T[j]} cbox({cb[0]:.0f},{cb[1]:.0f}-{cb[2]:.0f},{cb[3]:.0f}) cost={cost[i][j]:.2f} rev?{"?" }'
        print(f'   nav#{i+1:2d} {it["type"][:3]} len={nav.median_len(pts):5.0f} bbox({b[0]:4.0f},{b[1]:4.0f}-{b[2]:4.0f},{b[3]:4.0f}) {extra}')
