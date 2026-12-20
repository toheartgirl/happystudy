#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import hashlib, time, urllib.request, json, sys
LOCAL='/workspace/work/happystudy/math-racing/'
BASE='https://toheartgirl.github.io/happystudy/math-racing/'
files=['index.html','sw.js','tester.html','manifest.webmanifest']
def sha(b): return hashlib.sha256(b).hexdigest()
want={f: sha(open(LOCAL+f,'rb').read()) for f in files}
print('local:', json.dumps({k:v[:16] for k,v in want.items()}))
t0=time.time(); got={}
while time.time()-t0 < 240:
    ok=True
    for f in files:
        try:
            req=urllib.request.Request(BASE+f+'?t=%d'%int(time.time()), headers={'Cache-Control':'no-cache','User-Agent':'Mozilla/5.0'})
            b=urllib.request.urlopen(req, timeout=20).read()
            h=sha(b); got[f]=(len(b),h)
            if h != want[f]: ok=False
        except Exception as e:
            got[f]=('ERR',str(e)[:80]); ok=False
    print('t=%.0fs'%(time.time()-t0), json.dumps({k:(v[0], v[1][:12] if isinstance(v[1],str) else '') for k,v in got.items()}), flush=True)
    if ok:
        print('LIVE_MATCH'); sys.exit(0)
    time.sleep(8)
print('LIVE_TIMEOUT'); sys.exit(1)
