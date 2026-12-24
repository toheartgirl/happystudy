#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v24 데이터 감사용 덤프 — 문제은행·수학 생성기·드릴·개념 레슨·HC·지문을 JSON으로 저장"""
import json, pathlib, threading, http.server, socketserver, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parent.parent
HS = WS / 'work' / 'happystudy'
PORT = 8974

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, path):
        q = urllib.parse.urlsplit(path).path
        if q.startswith('/happystudy/'):
            return str(HS / q[len('/happystudy/'):])
        return str(HS / q.lstrip('/'))

class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

httpd = Srv(('127.0.0.1', PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright

DUMP = r"""
() => {
  const T = window.__EL_TEST__;
  const bank = T.BANK.map(q => ({
    id: q.id, g: q.grade, sub: q.sub, unit: q.unit, type: q.type,
    q: q.q, ch: (q.choices || []).map(c => c && c.label != null ? c.label : String(c)),
    ans: q.ans, ex: q.ex || '', tip: q.tip || '', passage: !!q.passage, genre: q.genre || ''
  }));
  const math = {};
  const allMathUnits = [].concat(T.MATH_UNITS1, T.MATH_UNITS, T.MATH_UNITS3, T.MATH_UNITS4, T.MATH_UNITS5, T.MATH_UNITS6);
  const seen = {};
  allMathUnits.forEach(u => { if (u && !seen[u.id]) seen[u.id] = u; });
  Object.keys(seen).forEach(uid => {
    const arr = [];
    for (let k = 0; k < 14; k++) {
      let qs = [];
      try { qs = T.buildMathQuestions(uid, 2) || []; } catch (e) { arr.push({ err: String(e), k }); }
      qs.forEach(q => arr.push({ q: q.q, ch: (q.choices || []).map(c => c && c.label != null ? c.label : String(c)), ans: q.ans, ex: q.ex || '', type: q.type }));
    }
    math[uid] = arr;
  });
  // MATH_CONCEPTS (g1~g6 lessons merged)
  const mc = {};
  Object.keys(T.MATH_CONCEPTS).forEach(uid => {
    const c = T.MATH_CONCEPTS[uid];
    mc[uid] = { name: c.name || '', steps: (c.steps || []).map(s => ({ t: s.t || '', hero: s.hero || '', tip: s.tip || '', ask: s.ask ? { q: s.ask.q || '', opts: (s.ask.opts || []).map(o => o.t || ''), ok: s.ask.ok || '' } : null, lines: (s.lines || []).map(l => Array.isArray(l) ? l : [l, '']), vlen: (s.v || '').length, svg: s.v || '' })) };
  });
  // HC
  const hc = {};
  Object.keys(T.HC).forEach(k => {
    const h = T.HC[k];
    hc[k] = { n: h.n || '', st: (h.st || []).map(s => ({ t: s.t || '', s: s.s || '', ex: s.ex || '', tip: s.tip || '', x19: !!s.x19, v: s.v || '' })) };
  });
  // drill specs
  const drill = {};
  try {
    const dr = T.X20DRILL;
    Object.keys(dr.units || dr).forEach(u => {
      if (typeof dr.units === 'undefined') return;
    });
  } catch (e) {}
  return { total: bank.length, bank, math, mc, hc };
}
"""

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.goto(f'http://127.0.0.1:{PORT}/happystudy/elementary/index.html?eldebug=1', wait_until='load')
    pg.wait_for_timeout(800)
    data = pg.evaluate(DUMP)
    # drill dump: per unit makeDrill(unit, 20)
    DRILL = r"""
    () => {
      const T = window.__EL_TEST__; const out = {};
      let units = [];
      try { units = T.X20DRILL.units ? Object.keys(T.X20DRILL.units) : []; } catch (e) {}
      if (!units.length) {
        const all = [].concat(T.MATH_UNITS1, T.MATH_UNITS, T.MATH_UNITS3, T.MATH_UNITS4, T.MATH_UNITS5, T.MATH_UNITS6);
        const seen = {}; all.forEach(u => { if (u && !seen[u.id]) { seen[u.id] = 1; units.push(u.id); } });
      }
      units.forEach(uid => {
        const arr = [];
        for (let k = 0; k < 2; k++) {
          let s = null;
          try { s = T.X20DRILL.sheet(uid, 20, { sem: 1 }); } catch (e) { arr.push({ err: String(e) }); }
          if (s && s.items) s.items.forEach(it => arr.push({ k: it.k, q: it.q || '', x: it.x || '', a: it.a || '', op: it.op || '', b: it.b || '', ch: it.ch || null, ans: it.ans != null ? String(it.ans) : '', ex: it.ex || '', ky: it.ky || '' }));
        }
        out[uid] = arr;
      });
      return out;
    }
    """
    data['drill'] = pg.evaluate(DRILL)
    b.close()

out = HERE / 'audit24_dump.json'
out.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
print('bank', data['total'], 'math units', len(data['math']), 'mc', len(data['mc']), 'hc', len(data['hc']), 'drill', len(data['drill']), 'bytes', out.stat().st_size)
