# -*- coding: utf-8 -*-
import sys, json, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, '/workspace/work/happystudy/qa/mk-v29-20261221')
from browser_helper import sync_playwright, launch, ARGS_SINGLE
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8893), functools.partial(Q, directory='/workspace/work'))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_SINGLE)
    pg.goto('http://127.0.0.1:8893/happystudy/middle-korean/', wait_until='load'); pg.wait_for_timeout(500)
    d = pg.evaluate("""() => {
      const out = {areas:[]};
      AREAS.forEach(a => {
        const ar = {id:a.id, name:a.name, sub:a.sub, groups:[]};
        a.groups.forEach((g,gi) => {
          const gr = {gi, subject:g.subject||null, grade:g.grade||null, step:g.step||null,
            passage: g.passage? {type:g.passage.type, title:g.passage.title, source:g.passage.source, body:g.passage.body, further:g.passage.further||null} : null,
            questions: (g.questions||[]).map(q => ({id:q.id, tag:q.tag, q:q.q, choices:q.choices, a:q.a, why:q.why, note:q.note, grade:q.grade||null, step:q.step||null, level:q.level||null}))};
          ar.groups.push(gr);
        });
        out.areas.push(ar);
      });
      out.glossary = GLOSSARY; out.study = STUDY;
      return out;
    }""")
    Path('/workspace/work/happystudy/qa/mk-v30-20261221/full_v29.json').write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding='utf-8')
    b.close()
print('ok')
