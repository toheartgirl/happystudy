# -*- coding: utf-8 -*-
import sys, json, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, '/workspace/work/happystudy/qa/mk-v33-20261223')
from browser_helper import sync_playwright, launch, ARGS_MULTI

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8897), h)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)

with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    pg.goto('http://127.0.0.1:8897/happystudy/middle-korean/', wait_until='domcontentloaded')
    pg.wait_for_timeout(900)
    data = pg.evaluate("""() => {
      const out = {areas: []};
      AREAS.forEach(a => {
        const ar = {id:a.id, name:a.name, units:[]};
        a.groups.forEach((g, gi) => {
          ar.units.push({gi, label: g.subject || (g.passage && g.passage.title) || ('단원 ' + (gi+1)),
            grade: g.grade || 'm2', step: g.step || null,
            qs: g.questions.map(q => ({id:q.id, grade: q.grade || g.grade || 'm2', level: q.level || '기본'}))});
        });
        out.areas.push(ar);
      });
      out.total = AREAS.reduce((k,a)=>k+a.groups.reduce((m,g)=>m+g.questions.length,0),0);
      return out;
    }""")
    Path('/workspace/work/happystudy/qa/mk-v33-20261223/units.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    print('total', data['total'], 'areas', [(a['id'], len(a['units'])) for a in data['areas']])
    b.close()

# before(v32) vs after(v33) mathematical mismatch audit
BAND = {'m1':['m1'],'m2':['m2','m1'],'m3':['m3','m2'],'h1':['h1','m3']}
GRADES = ['m1','m2','m3','h1']
LEVELS = ['all','기본','심화']
before_mis = []
after_mis = []
total_cards = 0
for a in data['areas']:
    for g in GRADES:
        for lv in LEVELS:
            for u in a['units']:
                ll = [q for q in u['qs'] if lv == 'all' or q['level'] == lv]
                n_band = len([q for q in ll if q['grade'] in BAND[g]])
                all_ = len(ll)
                shown_before = n_band or all_
                if shown_before != all_:
                    before_mis.append((a['id'], g, lv, u['gi'], u['label'], shown_before, all_))
                if all_ != all_:
                    after_mis.append(1)
                total_cards += 1
print('combos checked:', total_cards, 'before(v32) mismatches:', len(before_mis), 'after(v33) mismatches:', len(after_mis))
from collections import Counter
c = Counter((m[0], m[3], m[4]) for m in before_mis)
for k, v in c.items(): print('  before-mismatch unit', k, 'x', v, 'combos')
Path('/workspace/work/happystudy/qa/mk-v33-20261223/before_after_audit.json').write_text(json.dumps({'combos': total_cards, 'before_mismatches': before_mis, 'after_mismatches': len(after_mis)}, ensure_ascii=False, indent=1), encoding='utf-8')
