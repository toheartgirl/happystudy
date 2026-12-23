#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R52-01 재현: P302에서 초기 → 오답(c1-d2) → 정정(c1-b2) 동안 칸 너비·c1 좌표 측정."""
import sys, json, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/cat-v53')
from common import SHOTS, NO_SW, serve, launch, new_ctx, sq

PORT = 10163
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT

MEAS = r"""() => {
  const bd = document.getElementById('acadBoard');
  const c1 = bd.querySelector('.sq[data-i="56"]');
  const b = bd.getBoundingClientRect();
  const r = c1 ? c1.getBoundingClientRect() : null;
  const box = document.getElementById('acadBox').getBoundingClientRect();
  const msg = document.getElementById('acadMsg');
  const m = msg.getBoundingClientRect();
  const d = document.documentElement;
  return {bw: +b.width.toFixed(2), bh: +b.height.toFixed(2), bw1: +b.left.toFixed(2), bt: +b.top.toFixed(2),
          cw: r ? +r.width.toFixed(2) : null, ch: r ? +r.height.toFixed(2) : null,
          c1x: r ? +r.left.toFixed(2) : null, c1y: r ? +r.top.toFixed(2) : null,
          boxx: +box.left.toFixed(2), boxt: +box.top.toFixed(2), boxw: +box.width.toFixed(2),
          msgw: +m.width.toFixed(2), msgh: +m.height.toFixed(2), msgsh: msg.scrollHeight,
          sh: d.scrollHeight, chh: d.clientHeight, sw: d.scrollWidth, cw2: d.clientWidth,
          msg: msg.innerText.replace(/\n/g, ' | ').slice(0, 120)};
}"""


def tap_sq(pg, s, wait=150):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def go_p302(pg):
    pg.goto(BASE, wait_until='load', timeout=45000)
    pg.wait_for_timeout(500)
    pg.evaluate("(l) => setLang(l)", 'ko')
    pg.click('#titlePlay'); pg.wait_for_timeout(250)
    pg.click('#homeAcademy'); pg.wait_for_timeout(350)
    pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(150)
    pg.click('.acadcard.cat[data-cat="2"]'); pg.wait_for_timeout(250)
    pg.click('.acadlist .row[data-puzzle="P302"]'); pg.wait_for_timeout(400)


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as pw:
        br, args = launch(pw)
        for (w, h) in [(320, 568), (360, 640), (390, 844)]:
            ctx, pg = new_ctx(br, NO_SW, w, h)
            pg.set_default_timeout(30000)
            errs = []
            pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            go_p302(pg)
            steps = {}
            steps['initial'] = pg.evaluate(MEAS)
            pg.click('#acadRetryBtn'); pg.wait_for_timeout(350)
            steps['after_retry'] = pg.evaluate(MEAS)
            tap_sq(pg, 'c1'); tap_sq(pg, 'd2'); pg.wait_for_timeout(350)
            steps['wrong'] = pg.evaluate(MEAS)
            tap_sq(pg, 'c1'); tap_sq(pg, 'b2'); pg.wait_for_timeout(350)
            steps['correct'] = pg.evaluate(MEAS)
            steps['errs'] = errs
            out['%dx%d' % (w, h)] = steps
            pg.screenshot(path=str(SHOTS / ('repro-%d-initial.png' % w)))
            ctx.close()
        br.close()
    json.dump(out, open('/workspace/work/happystudy/qa/cat-v53/results-repro.json', 'w'), ensure_ascii=False, indent=1)
    for vp, st in out.items():
        print('==', vp)
        for k in ['initial', 'after_retry', 'wrong', 'correct']:
            m = st[k]
            print('  %-11s bw=%.2f cell=%.2f c1=(%.2f, %.2f) boxT=%.2f msgH=%.2f sh=%d ch=%d' % (
                k, m['bw'], m['cw'] or -1, m['c1x'] or -1, m['c1y'] or -1, m['boxt'], m['msgh'], m['sh'], m['chh']))
        print('  errs', st['errs'])


if __name__ == '__main__':
    main()
