# -*- coding: utf-8 -*-
import os, sys, json, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE, ARGS_MULTI

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8893), h)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)

with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    pg.goto('http://127.0.0.1:8893/happystudy/middle-korean/', wait_until='domcontentloaded')
    pg.wait_for_timeout(900)
    data = pg.evaluate("""() => {
      const all = [];
      AREAS.forEach(a => a.groups.forEach((g, gi) => g.questions.forEach(q => all.push({area:a.id, gi, unit:(g.subject||(g.passage&&g.passage.title)||('단원 '+(gi+1))), id:q.id, tag:q.tag, q:q.q, grade:q.grade, step:q.step, level:q.level, a:q.a}))));
      const tagsByArea = {};
      all.forEach(x => { tagsByArea[x.area] = tagsByArea[x.area] || {}; tagsByArea[x.area][x.tag] = (tagsByArea[x.area][x.tag]||0)+1; });
      const unitsByArea = {};
      AREAS.forEach(a => { unitsByArea[a.id] = a.groups.map((g,gi)=>({gi, subject:(g.subject||(g.passage&&g.passage.title)||('단원 '+(gi+1))), n:g.questions.length, grade:g.grade, step:g.step, ids:g.questions.slice(0,2).map(q=>q.id), tags:[...new Set(g.questions.map(q=>q.tag))]})); });
      return {
        areas: AREAS.map(a=>({id:a.id, name:a.name, sub:a.sub, groups:a.groups.length, n:a.groups.reduce((s,g)=>s+g.questions.length,0)})),
        total: all.length,
        tagsByArea,
        unitsByArea,
        study: STUDY.map(s=>({id:s.id, cat:s.cat, title:s.title, sub:s.sub, bodyLen:(s.body||'').length, hasEg:!!s.eg, hasCheck:!!s.check})),
        glossaryCats: GLOSSARY.reduce((o,g)=>{o[g.cat]=(o[g.cat]||0)+1;return o;},{}),
        glossarySample: GLOSSARY.slice(0,5),
        catLabel: (typeof CAT_LABEL!=='undefined') ? CAT_LABEL : null,
        domMeta: { tsMeta: document.getElementById('tsMeta').textContent, areaCount: document.getElementById('areaCount').textContent, hubCardMeta: document.getElementById('hubCardMeta').textContent }
      };
    }""")
    Path('/workspace/work/happystudy/qa/mk-v32-20261221/introspect.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    out={k:data[k] for k in ('areas','total','tagsByArea','glossaryCats','domMeta')}; out['studyCount']=len(data['study']); print(json.dumps(out, ensure_ascii=False, indent=1))
    print('STUDY:')
    for s in data['study']: print(' ', s['id'], s['cat'], '|', s['title'], '|', s['sub'], '| body', s['bodyLen'], 'eg', s['hasEg'], 'chk', s['hasCheck'])
    print('UNITS:')
    for a, us in data['unitsByArea'].items():
      print('==', a, len(us))
      for u in us: print('  ', u['gi'], u['subject'], u['n'], u['grade'], u['step'], u['ids'], u['tags'])
    b.close()
