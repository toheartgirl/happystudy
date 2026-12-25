#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v54 GitHub Pages 라이브 해시 일치 확인 — index/tester/sw/manifest + hd/ WebP 58장 + hd/videos MP4 12편·포스터 JPG 12장·manifest.json SHA-256 로컬 == 라이브."""
import hashlib, json, time, urllib.request, datetime
from pathlib import Path
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v54')
LOC = Path('/workspace/work/tmp-mr-v50/math-racing')
BASE = 'https://toheartgirl.github.io/happystudy/math-racing/'
FILES = ['index.html', 'tester.html', 'sw.js', 'manifest.webmanifest']
HDFILES = sorted(str(p.relative_to(LOC)) for p in (LOC/'hd').rglob('*.webp'))
VIDFILES = sorted(str(p.relative_to(LOC)) for p in (LOC/'hd'/'videos').iterdir() if p.suffix in ('.mp4', '.jpg', '.json'))
def sha(b): return hashlib.sha256(b).hexdigest()
def fetch(url):
    req = urllib.request.Request(url + '?v=' + str(int(time.time()*1000)), headers={'Cache-Control':'no-cache','User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=25) as r: return r.read()
loc = {f: sha((LOC/f).read_bytes()) for f in FILES}
loc.update({f: sha((LOC/f).read_bytes()) for f in HDFILES})
loc.update({f: sha((LOC/f).read_bytes()) for f in VIDFILES})
t0 = time.time(); live = {}; match = {}
while time.time() - t0 < 420:
    live = {}
    for f in FILES:
        try: live[f] = sha(fetch(BASE + f))
        except Exception as e: live[f] = 'ERR:' + str(e)[:80]
    match = {f: (live.get(f) == loc[f]) for f in FILES}
    if all(match.values()): break
    time.sleep(10)
# HD WebP + 영상(MP4 12 · JPG 12 · manifest)도 라이브 해시 확인
for f in HDFILES + VIDFILES:
    try: live[f] = sha(fetch(BASE + f.replace('\\\\','/')))
    except Exception as e: live[f] = 'ERR:' + str(e)[:80]
    match[f] = (live.get(f) == loc[f])
out = {'local': loc, 'live': live, 'match': match,
       'sizes': {f: (LOC/f).stat().st_size for f in FILES},
       'ok': all(match.values()), 'hd_files': len(HDFILES), 'video_files': len(VIDFILES), 'mp4_files': len([f for f in VIDFILES if f.endswith('.mp4')]), 'jpg_files': len([f for f in VIDFILES if f.endswith('.jpg')]),
       'waited_s': round(time.time()-t0, 1), 'checked_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
(ROOT/'verify_live_hash_v54.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps({k: out[k] for k in ('ok','waited_s','checked_at','hd_files','video_files','mp4_files','jpg_files')}, ensure_ascii=False))
print('main match', {k: match[k] for k in FILES})
bad = [k for k in HDFILES if not match[k]]
print('hd match %d/%d' % (len(HDFILES)-len(bad), len(HDFILES)), 'bad:', bad[:5])
vbad = [k for k in VIDFILES if not match[k]]
print('videos match %d/%d' % (len(VIDFILES)-len(vbad), len(VIDFILES)), 'bad:', vbad[:5])
print('LIVE_HASH_V54_OK' if out['ok'] else 'LIVE_HASH_V54_WAIT')
raise SystemExit(0 if out['ok'] else 1)
