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
      const all = [];
      AREAS.forEach(a => a.groups.forEach((g,gi) => (g.questions||[]).forEach(q => all.push({
        area:a.id, gi, unit:(g.subject||(g.passage&&g.passage.title)||('단원 '+(gi+1))), id:q.id, tag:q.tag, q:q.q,
        why:q.why||'', note:q.note||'', ans:q.a, nch:(q.choices||[]).length, grade:q.grade, step:q.step||null,
        glvl: g.step||null, hasPassage: !!g.passage, ptype: g.passage? g.passage.type : null, src: g.passage? g.passage.source : null,
        qlen: q.q.length, noteHasChoice: /[①②③④⑤]/.test(q.note||''), whyHasChoice: /[①②③④⑤]/.test(q.why||'')
      }))));
      const byA = {};
      for (const x of all) {
        const s = byA[x.area] = byA[x.area] || {n:0, whySum:0, noteSum:0, whyMin:9999, noteMin:9999, whyUnder50:0, noteUnder30:0, noteNoChoice:0, whyNoChoice:0, ans:[0,0,0,0,0], nch:{}, grades:{}, steps:{}, units:new Set(), tags:{}, totalChars:0};
        s.n++; s.whySum += x.why.length; s.noteSum += x.note.length; s.whyMin=Math.min(s.whyMin,x.why.length); s.noteMin=Math.min(s.noteMin,x.note.length);
        if (x.why.length < 50) s.whyUnder50++; if (x.note.length < 30) s.noteUnder30++;
        if (!x.noteHasChoice) s.noteNoChoice++; if (!x.whyHasChoice) s.whyNoChoice++;
        s.ans[x.ans] = (s.ans[x.ans]||0)+1; s.nch[x.nch]=(s.nch[x.nch]||0)+1;
        s.grades[x.grade]=(s.grades[x.grade]||0)+1; s.steps[String(x.glvl)]=(s.steps[String(x.glvl)]||0)+1;
        s.units.add(x.gi); s.tags[x.tag]=(s.tags[x.tag]||0)+1; s.totalChars += x.q.length+x.why.length+x.note.length;
      }
      Object.values(byA).forEach(s => { s.whyAvg=Math.round(s.whySum/s.n); s.noteAvg=Math.round(s.noteSum/s.n); s.units=s.units.size; });
      return {total: all.length, byA, ids: all.map(x=>x.id), all: all};
    }""")
    Path('/workspace/work/happystudy/qa/mk-v30-20261221/introspect2.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    for k,v in data['byA'].items():
        print(k, json.dumps({x:v[x] for x in ('n','units','whyAvg','noteAvg','whyMin','noteMin','whyUnder50','noteUnder30','noteNoChoice','whyNoChoice','ans','nch','grades','steps','totalChars')}, ensure_ascii=False))
    # dup ids
    from collections import Counter
    c = Counter(data['ids']); print('dups', [k for k,v in c.items() if v>1][:20])
    # list shortest whys
    srt = sorted(data['all'], key=lambda x: len(x['why']))[:25]
    for x in srt: print(len(x['why']), len(x['note']), x['id'], x['area'], x['q'][:40], '||', x['why'][:110])
    print('---note shortest')
    srt = sorted(data['all'], key=lambda x: len(x['note']))[:25]
    for x in srt: print(len(x['note']), x['id'], x['area'], '||', x['note'][:100])
    b.close()
