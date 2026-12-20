# -*- coding: utf-8 -*-
import os, sys, json, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, '/workspace/work/happystudy/qa/mk-v29-20261221')
from browser_helper import sync_playwright, launch, ARGS_SINGLE

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8893), h)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)

with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_SINGLE)
    pg.goto('http://127.0.0.1:8893/happystudy/middle-korean/', wait_until='load')
    pg.wait_for_timeout(600)
    data = pg.evaluate("""() => {
      const out = {areas: AREAS.map(a => ({id:a.id, name:a.name, sub:a.sub, groups:a.groups.length})),
                   total: 0, qstats: {}, glossary: GLOSSARY.length, study: STUDY.length,
                   studyList: STUDY.map(s=>({id:s.id, cat:s.cat, title:s.title, sub:s.sub, bodyLen:(s.body||'').length, eg:!!s.eg, check:!!s.check})),
                   glossaryList: GLOSSARY.map(g=>({t:g.t, cat:g.cat})),
                   studyCat: {}, gcat: {}};
      // use internal lists
      let all = [];
      AREAS.forEach(a => a.groups.forEach((g,gi) => (g.questions||[]).forEach(q => all.push({a:a.id, gi, unit:(g.subject||(g.passage&&g.passage.title)||('단원 '+(gi+1))), id:q.id, tag:q.tag, q:q.q, why:q.why||'', note:q.note||'', a:q.a, choices:(q.choices||[]).length, grade:q.grade, step:q.step, level:q.level, src:q._src||null}))));
      out.total = all.length;
      const byA = {};
      all.forEach(x => { const k = x.a; byA[k] = byA[k] || {n:0, why:0, note:0, whyLong:0, noteLong:0, whyEmpty:0, noteEmpty:0, whyAvg:0, noteAvg:0, tags:{}, groups:new Set(), sources:{}};
        const s = byA[k]; s.n++; s.groups.add(x.gi); s.tags[x.tag]=(s.tags[x.tag]||0)+1;
        s.why += x.why.length; s.note += x.note.length;
        if(!x.why) s.whyEmpty++; if(!x.note) s.noteEmpty++;
        if(x.why.length>=80) s.whyLong++; if(x.note.length>=50) s.noteLong++;
        s.whyAvg += x.why.length; s.noteAvg += x.note.length;
        if (x.note) s.sources[x.src]=(s.sources[x.src]||0)+1;
      });
      Object.keys(byA).forEach(k => { const s=byA[k]; s.groups=s.groups.size; s.whyAvg=Math.round(s.whyAvg/s.n); s.noteAvg=Math.round(s.noteAvg/s.n); });
      out.byArea = byA;
      out.studyCat = {}; STUDY.forEach(s=>out.studyCat[s.cat]=(out.studyCat[s.cat]||0)+1);
      out.gcat = {}; GLOSSARY.forEach(g=>out.gcat[g.cat]=(out.gcat[g.cat]||0)+1);
      out.allShort = all.filter(x=>x.why.length<60).length;
      out.ids = all.map(x=>x.id);
      return out;
    }""")
    print(json.dumps({k:v for k,v in data.items() if k not in ('glossaryList','ids')}, ensure_ascii=False, indent=1))
    Path('/workspace/work/happystudy/qa/mk-v30-20261221/introspect.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    b.close()
