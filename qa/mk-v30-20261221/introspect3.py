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
      const out = {};
      AREAS.forEach(a => {
        const gs = a.groups.map((g,gi) => {
          const p = g.passage;
          return {gi, label:(g.subject||(p&&p.title)||('단원 '+(gi+1))), n:(g.questions||[]).length,
            grade:g.grade||null, step:g.step||null,
            ptype: p? p.type : null, source: p? p.source : null, bodyLen: p&&p.body? p.body.length:0,
            further: p&&p.further? {title:p.further.title, n:p.further.points.length, concepts:p.further.concepts||[], pts:p.further.points} : null,
            qids:(g.questions||[]).map(q=>q.id)};
        });
        out[a.id] = gs;
      });
      return out;
    }""")
    Path('/workspace/work/happystudy/qa/mk-v30-20261221/groups.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
    for a, gs in d.items():
        withf=[g for g in gs if g['further']]
        nop=[g for g in gs if g['ptype']]
        print('==',a,'groups',len(gs),'with passage',len(nop),'with further',len(withf), 'pts avg', round(sum(g['further']['n'] for g in withf)/max(1,len(withf)),1))
        print('  no-further passages:', [(g['gi'],g['label']) for g in nop if not g['further']][:20])
        print('  bodyLen avg', round(sum(g['bodyLen'] for g in gs)/len(gs)))
        if a in ('reading','literature'):
            for g in gs:
                print('  ', g['gi'], g['grade'], g['step'], '|', g['label'], '|', g['ptype'], '|', (g['source'] or '')[:50], '| n', g['n'], '| body', g['bodyLen'], '| fur', (g['further']['n'] if g['further'] else 0))
        else:
            for g in gs:
                print('  ', g['gi'], g['grade'], g['step'], '|', g['label'], '| n', g['n'], g['qids'])
    b.close()
