import sys, json, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, '/workspace/work/happystudy/qa/mk-v34-20261223')
from browser_helper import sync_playwright, launch, ARGS_MULTI
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8898), h)
srv.daemon_threads=True
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)
with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    pg.goto('http://127.0.0.1:8898/happystudy/middle-korean/', wait_until='domcontentloaded')
    pg.wait_for_timeout(900)
    data = pg.evaluate("""() => {
      const out = {areas: [], study: (typeof STUDY!=='undefined'?STUDY:null), glossary:(typeof GLOSSARY!=='undefined'?GLOSSARY:null)};
      AREAS.forEach(a => {
        const ar = {id:a.id, name:a.name, sub:a.sub, groups:[]};
        a.groups.forEach((g, gi) => {
          ar.groups.push({gi, keys:Object.keys(g), grade:g.grade||null, step:g.step||null,
            subject:g.subject||null, passage: g.passage ? {type:g.passage.type, title:g.passage.title, source:g.passage.source, body:g.passage.body, further:g.passage.further||null} : null,
            questions: g.questions.map(q=>Object.assign({}, q))});
        });
        out.areas.push(ar);
      });
      out.total = AREAS.reduce((k,a)=>k+a.groups.reduce((m,g)=>m+g.questions.length,0),0);
      return out;
    }""")
    Path('/workspace/work/happystudy/qa/mk-v34-20261223/full_v33.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print('total', data['total'], [(a['id'], len(a['groups'])) for a in data['areas']], 'study', len(data['study'] or []), 'gloss', len(data['glossary'] or []))
    b.close()
