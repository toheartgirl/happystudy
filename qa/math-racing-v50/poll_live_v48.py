#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v48 라이브 해시 일치 대기·확인: index.html / tester.html / sw.js / manifest.webmanifest SHA-256 로컬 == 라이브."""
import hashlib, json, sys, time, urllib.request
from pathlib import Path

LOC = Path('/workspace/work/tmp-mr-v50/math-racing')
BASE = 'https://toheartgirl.github.io/happystudy/math-racing/'
FILES = ['index.html', 'tester.html', 'sw.js', 'manifest.webmanifest']

def fetch(url):
    sep = '?v=%d' % int(time.time() * 1000)
    req = urllib.request.Request(url + sep, headers={'Cache-Control': 'no-cache', 'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def main():
    loc = {f: hashlib.sha256((LOC / f).read_bytes()).hexdigest() for f in FILES}
    out = {'local': loc, 'live': {}, 'match': {}}
    ok = False
    for attempt in range(40):
        for f in FILES:
            try:
                b = fetch(BASE + f)
                out['live'][f] = hashlib.sha256(b).hexdigest()
                out['sizes'] = out.get('sizes', {}); out['sizes'][f] = len(b)
            except Exception as e:
                out['live'][f] = 'ERR ' + str(e)[:80]
        out['match'] = {f: out['live'].get(f) == loc[f] for f in FILES}
        if all(out['match'].values()):
            ok = True; break
        print('attempt', attempt + 1, out['match'], flush=True)
        time.sleep(10)
    out['ok'] = ok
    out['checked_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
    Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50/verify_live_hash_v50.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1)[:1500])
    print('LIVE_HASH_V48_OK' if ok else 'LIVE_HASH_V48_WAIT')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
