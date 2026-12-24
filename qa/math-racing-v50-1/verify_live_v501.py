#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v50.1 GitHub Pages 라이브 해시 확인 — 로컬 index/tester/sw/manifest sha256 == 라이브."""
import hashlib, json, time, urllib.request, datetime
from pathlib import Path
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50-1')
LOC = Path('/workspace/work/tmp-mr-v50/math-racing')
BASE = 'https://toheartgirl.github.io/happystudy/math-racing/'
FILES = ['index.html', 'tester.html', 'sw.js', 'manifest.webmanifest']
def sha(b): return hashlib.sha256(b).hexdigest()
loc = {f: sha((LOC / f).read_bytes()) for f in FILES}
t0 = time.time(); live = {}; match = {}
while time.time() - t0 < 420:
    live = {}
    for f in FILES:
        try:
            req = urllib.request.Request(BASE + f + '?v=' + str(int(time.time() * 1000)), headers={'Cache-Control': 'no-cache', 'User-Agent': 'Mozilla/5.0'})
            live[f] = sha(urllib.request.urlopen(req, timeout=25).read())
        except Exception as e:
            live[f] = 'ERR:' + str(e)[:80]
    match = {f: (live.get(f) == loc[f]) for f in FILES}
    if all(match.values()): break
    time.sleep(10)
out = {'local': loc, 'live': live, 'match': match,
       'sizes': {f: (LOC / f).stat().st_size for f in FILES},
       'ok': all(match.values()), 'waited_s': round(time.time() - t0, 1),
       'checked_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
(ROOT / 'verify_live_hash_v501.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(out, ensure_ascii=False, indent=1))
