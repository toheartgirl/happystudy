#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v50 문제·해설·오답 라벨 표본 덤프 — 14단원×4단계 표본을 사람이 읽을 수 있게 출력.
사용: python3 dump_v50.py [N_PER_CELL] [SAMPLES_PER_CELL]
"""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50')
PORT = int(os.environ.get('PORT', '9001'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
S = int(sys.argv[2]) if len(sys.argv) > 2 else 4
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

JS = r"""
async ([N, S]) => {
  const txt = await (await fetch('./index.html')).text();
  const i0 = txt.indexOf('var PG=(function(){');
  const i1 = txt.indexOf('\n})();\n\n/* ================================================================\n   사운드', i0);
  const PG = (new Function('esc', 'isKR', 'return ' + txt.slice(i0 + 4, i1 + 5)))(
    (s) => String(s).replace(/[&<>]/g, c => c === '&' ? '&amp;' : (c === '<' ? '&lt;' : '&gt;')), () => true);
  const kinds = PG.KINDS.map(k => k.id), levels = PG.LEVELS.map(l => l.id);
  const strip = (p) => p.tokens.map(t => {
    if (t.k === 'f') return t.n + '/' + t.d;
    if (t.k === 'w') return '[W:' + t.ko + ']';
    return String(t.v);
  }).join(' ');
  const out = { cells: {}, labels: {}, whyTpl: {}, meta: {} };
  for (const kind of kinds) for (const lv of levels) {
    const cell = { samples: [], n: N, generic: 0, labels: {}, why: [] };
    for (let i = 0; i < N; i++) {
      const p = PG.make(kind, lv);
      const ch = p.choices.map((c, j) => ({ txt: PG.ratText(c), ans: PG.eq(c, p.ans), mis: p.mis[j] ? p.mis[j].ko : null }));
      for (const c of ch) if (!c.ans) {
        const k = c.mis || '(none)';
        cell.labels[k] = (cell.labels[k] || 0) + 1;
        out.labels[k] = (out.labels[k] || 0) + 1;
        if (/정답과 헷갈리는 값을 골랐어요|계산을 하나 잘못했어요 \(정답과 1 차이\)|받아올림·받아내림을 빠뜨렸거나/.test(k)) cell.generic++;
      }
      if (i < S) cell.samples.push({ q: strip(p), ans: PG.ratText(p.ans), ch, why: p.why, whyEn: p.whyEn });
    }
    out.cells[kind + '/' + lv] = cell;
  }
  out.meta.version = (typeof MG_VER !== 'undefined') ? MG_VER : null;
  return out;
}
"""

def main():
    srv = start_server()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page()
        logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
        t0 = time.time()
        res = pg.evaluate(JS, [N, S])
        res['meta']['elapsed_s'] = round(time.time() - t0, 1)
        res['meta']['logs'] = logs[:10]
        tag = os.environ.get('TAG', 'before')
        (ROOT / ('dump_v50_%s.json' % tag)).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        print('version', res['meta']['version'], 'elapsed', res['meta']['elapsed_s'])
        # summarize
        for cell, v in res['cells'].items():
            top = sorted(v['labels'].items(), key=lambda x: -x[1])[:4]
            print('%-12s n=%d generic=%d | %s' % (cell, v['n'], v['generic'], '; '.join('%s×%d' % (k[:28], c) for k, c in top)))
        if os.environ.get('SHOW', '1') == '1':
            print('\n===== SAMPLES =====')
            for cell, v in res['cells'].items():
                print('\n--- ' + cell)
                for s in v['samples']:
                    print(' Q :', s['q'])
                    print(' A :', s['ans'], ' | choices:', ' / '.join(('[%s]' % c['txt']) + ('' if c['ans'] else ' (' + str(c['mis']) + ')') for c in s['ch']))
                    print(' WHY:', s['why'])
                    print(' EN :', s['whyEn'])
        b.close()
    if logs: print('console:', logs[:5])

if __name__ == '__main__':
    main()
