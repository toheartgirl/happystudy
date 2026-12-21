# -*- coding: utf-8 -*-
import os, sys, json, time, base64, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_MULTI
ROOT = Path(__file__).resolve().parent
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8892), h); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
IDS = ['l1q1','l1q2','h1l01','h1l02','r1q1','r1q2','g01','g17','iv10','iv38','v16','r8q5']
with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('http://127.0.0.1:8892/happystudy/middle-korean/', wait_until='domcontentloaded'); pg.wait_for_timeout(800)
    t0=time.time()
    r = pg.evaluate("""(ids) => {
      const all = {}; for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) all[q.id]=q;
      const items = ids.map(id => all[id]).filter(Boolean);
      const t=performance.now();
      const pages = MK32.buildReviewPages({label:'실전 모의고사 · 중1 · 6월', cat:null, items:items});
      const bytes = MK32.assemblePdf(pages);
      const dt = performance.now()-t;
      let bin=''; const CH=0x8000;
      for (let i=0;i<bytes.length;i+=CH) bin += String.fromCharCode.apply(null, bytes.subarray(i, i+CH));
      return {b64: btoa(bin), pages: pages.length, size: bytes.length, ms: Math.round(dt)};
    }""", IDS)
    print('pages', r['pages'], 'size', r['size'], 'ms', r['ms'], 'errs', errs[:3])
    data = base64.b64decode(r['b64'])
    out = ROOT / 'review-mix.pdf'
    out.write_bytes(data)
    print('saved', out, len(data))
    b.close()
