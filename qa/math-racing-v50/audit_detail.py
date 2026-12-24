#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v49 감사 상세: 단원·난이도별 문항/보기/해설 품질 분포 + 실제 샘플 덤프."""
import os, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v49-20261223')
PORT = int(os.environ.get('PORT', '8979'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
N = int(os.environ.get('N', '300'))
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return s

JS = r"""
async (N) => {
  const txt = await (await fetch('./index.html')).text();
  const i0 = txt.indexOf('var PG=(function(){');
  const i1 = txt.indexOf("\n})();\n\n/* ================================================================\n   사운드", i0);
  const src = txt.slice(i0 + 4, i1 + 5);
  const PG = (new Function('esc', 'isKR', 'return ' + src))(
    (s) => String(s).replace(/[&<>]/g, c => c === '&' ? '&amp;' : (c === '<' ? '&lt;' : '&gt;')), () => true);
  const kinds = PG.KINDS.map(k => k.id);
  const levels = PG.LEVELS.map(l => l.id);
  const rows = {};
  const whyTpl = {};
  const examples = {};
  const tags = ['absurd-small','wrong-negative','choice-nonint','tiny-gap','huge-gap','wrong-zero'];
  for (const kind of kinds) {
    for (const lv of levels) {
      const key = kind + '/' + lv;
      const r = { n: 0, uniq: 0, ansMin: 1e9, ansMax: -1e9, genericMis: 0, misTotal: 0, sameMis: 0,
                  whyLenMax: 0, whyLenAvg: 0, whyUnique: 0, fracChoices: 0, decChoices: 0, tiny: 0, small: 0,
                  neg: 0, genWhy: 0, kindsSeen: {}, hun: 0, whys: new Set(), exprs: new Set(), misSet: {} };
      for (let i = 0; i < N; i++) {
        const p = PG.make(kind, lv);
        r.n++;
        const A = p.ans.n / p.ans.d;
        r.ansMin = Math.min(r.ansMin, A); r.ansMax = Math.max(r.ansMax, A);
        const ex = PG.toHTML(p.tokens).replace(/<[^>]+>/g, '');
        r.exprs.add(ex);
        r.whys.add(p.why.replace(/[0-9]+(\.[0-9]+)?/g, '#'));
        r.whyLenMax = Math.max(r.whyLenMax, p.why.length);
        r.whyLenAvg += p.why.length;
        if (A >= 100) r.hun++;
        const misKo = [];
        for (let j = 0; j < 3; j++) {
          const c = p.choices[j];
          if (PG.eq(c, p.ans)) continue;
          const v = c.n / c.d;
          if (p.frac) r.fracChoices++; else if (p.ans.dec) r.decChoices++;
          else if (Math.abs(v - Math.round(v)) > 1e-9) r.choiceNonInt = (r.choiceNonInt || 0) + 1;
          if (v < 0) r.neg++;
          if (A >= 100) {
            if (Math.abs(v - A) / Math.abs(A) < 0.015) r.tiny++;
            if (Math.abs(v) < 20) {
              r.small++;
              if (!examples['absurd-small']) examples['absurd-small'] = [];
              if (examples['absurd-small'].length < 12) examples['absurd-small'].push(key + ': ' + PG.toHTML(p.tokens).replace(/<[^>]+>/g, '') + ' = ' + PG.ratText(p.ans) + ' | wrong ' + PG.ratText(c));
            }
          }
          if (v < 0 && !examples['wrong-negative']) examples['wrong-negative'] = [];
          if (v < 0 && examples['wrong-negative'].length < 12) examples['wrong-negative'].push(key + ': ' + PG.toHTML(p.tokens).replace(/<[^>]+>/g, '') + ' = ' + PG.ratText(p.ans) + ' | wrong ' + PG.ratText(c));
          const m = p.mis ? p.mis[j] : null;
          r.misTotal++;
          if (m && m.ko) {
            r.misSet[m.ko] = (r.misSet[m.ko] || 0) + 1;
            if (/정답과 헷갈리는 값을 골랐어요|계산을 하나 잘못했어요 \(정답과 1 차이\)|받아올림·받아내림을 빠뜨렸거나/.test(m.ko)) r.genericMis++;
            misKo.push(m.ko);
          }
        }
        if (misKo.length === 3 && misKo[0] === misKo[1] && misKo[1] === misKo[2]) r.sameMis++;
      }
      r.uniq = r.exprs.size;
      r.whyUnique = r.whys.size;
      r.whyLenAvg = Math.round(r.whyLenAvg / r.n * 10) / 10;
      delete r.exprs; delete r.whys;
      r.topMis = Object.entries(r.misSet).sort((a, b) => b[1] - a[1]).slice(0, 6);
      delete r.misSet;
      rows[key] = r;
      whyTpl[key] = Object.keys(whyTpl[key] || {});
    }
  }
  return { rows, examples };
}
"""

def main():
    srv = start_server()
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page()
        pg.goto(BASE, wait_until='load', timeout=60000)
        pg.wait_for_timeout(600)
        res = pg.evaluate(JS, N)
        out = ROOT / ('audit_detail_%s.json' % os.environ.get('TAG', 'before'))
        out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        print('%-14s %4s %4s %6s %8s %6s %5s %5s %5s %5s %5s' % ('kind/lv', 'uniq', 'whyU', 'whyMax', 'ansRange', 'genMis', 'same', 'tiny', 'small', 'neg', 'nonInt'))
        for k, r in res['rows'].items():
            print('%-14s %4d %4d %6d %8s %6d %5d %5d %5d %5d %5d' % (
                k, r['uniq'], r['whyUnique'], r['whyLenMax'], '%s~%s' % (r['ansMin'], r['ansMax']),
                r['genericMis'], r['sameMis'], r.get('tiny', 0), r.get('small', 0), r.get('neg', 0), r.get('choiceNonInt', 0) or 0))
        print('\nEXAMPLES:')
        for tag, arr in res['examples'].items():
            print(' ', tag)
            for s in arr:
                print('    ', s)
        b.close()

if __name__ == '__main__':
    main()
