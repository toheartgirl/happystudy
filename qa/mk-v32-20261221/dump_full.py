# -*- coding: utf-8 -*-
import os, sys, json, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_MULTI

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8894), h)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)
with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    pg.goto('http://127.0.0.1:8894/happystudy/middle-korean/', wait_until='domcontentloaded')
    pg.wait_for_timeout(900)
    data = pg.evaluate("""() => {
      const all = [];
      AREAS.forEach(a => a.groups.forEach((g, gi) => g.questions.forEach(q => all.push({
        area:a.id, gi, unit:(g.subject||(g.passage&&g.passage.title)||('단원 '+(gi+1))),
        id:q.id, tag:q.tag, q:q.q, choices:q.choices, a:q.a, why:q.why||'', note:q.note||'', grade:q.grade, step:q.step, level:q.level,
        passage: g.passage ? {title:g.passage.title, type:g.passage.type, source:g.passage.source, len:(g.passage.body||'').length} : null
      }))));
      return { all, study: STUDY, glossary: GLOSSARY };
    }""")
    Path('full_v31.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print('saved', len(data['all']), 'study', len(data['study']), 'glossary', len(data['glossary']))
    b.close()
