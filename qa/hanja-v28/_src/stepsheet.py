# -*- coding: utf-8 -*-
import sys, asyncio
sys.path.insert(0,'.'); sys.path.insert(0,'/workspace/work/happystudy/qa/hanja-v27/_src')
import v28chars, sheet
from krlib import load_recs, load_json_after
BASE='/workspace/work/happystudy/hanja-chinese/'
HANJA=load_json_after(BASE+'data-hanja.js','window.HJ_HANJA=')
recs=load_recs(); pool=v28chars.Pool(recs,HANJA)
out=v28chars.build(recs,HANJA,pool)
async def main():
    chars=sys.argv[1].split(',') if len(sys.argv)>1 else v28chars.CHARS
    for c in chars:
        S,M,C,T,meta=out[c]
        p=f'../shots/step-{c}.png'
        await sheet.shot(c,S,M,p)
        print('saved',p)
asyncio.run(main())
