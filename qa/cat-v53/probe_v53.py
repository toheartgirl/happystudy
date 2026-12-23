#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v53 R52-01 확인용 — P302 초기/오답/정정 스크린샷 + 카드 내부 스크롤 여부."""
import sys, json
sys.path.insert(0, '/workspace/work/happystudy/qa/cat-v53')
from common import SHOTS, NO_SW, serve, launch, new_ctx, sq

PORT = 10168
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT

MEAS = r"""() => {
  const bd = document.getElementById('acadBoard');
  const c1 = bd.querySelector('.sq[data-i="56"]');
  const b = bd.getBoundingClientRect(), r = c1.getBoundingClientRect();
  const msg = document.getElementById('acadMsg');
  const d = document.documentElement;
  return {bw: +b.width.toFixed(2), cw: +r.width.toFixed(2), c1x: +r.left.toFixed(2), c1y: +r.top.toFixed(2),
          msgh: +msg.getBoundingClientRect().height.toFixed(1), msgsh: msg.scrollHeight, msgch: msg.clientHeight,
          sh: d.scrollHeight, ch: d.clientHeight, sw: d.scrollWidth, cw2: d.clientWidth};
}"""

def tap_sq(pg, s, wait=150):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)

def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as pw:
        br, args = launch(pw)
        for (w, h) in [(320, 568), (360, 640), (390, 844)]:
            ctx, pg = new_ctx(br, NO_SW, w, h); pg.set_default_timeout(30000)
            errs = []
            pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(450)
            pg.evaluate("(l) => setLang(l)", 'ko')
            pg.click('#titlePlay'); pg.wait_for_timeout(220)
            pg.click('#homeAcademy'); pg.wait_for_timeout(320)
            pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(130)
            pg.click('.acadcard.cat[data-cat="2"]'); pg.wait_for_timeout(220)
            pg.click('.acadlist .row[data-puzzle="P302"]'); pg.wait_for_timeout(400)
            st = {'initial': pg.evaluate(MEAS)}
            pg.screenshot(path=str(SHOTS / ('v53-P302-%d-initial.png' % w)))
            pg.click('#acadRetryBtn'); pg.wait_for_timeout(300)
            tap_sq(pg, 'c1'); tap_sq(pg, 'd2'); pg.wait_for_timeout(320)
            st['wrong'] = pg.evaluate(MEAS)
            pg.screenshot(path=str(SHOTS / ('v53-P302-%d-wrong.png' % w)))
            tap_sq(pg, 'c1'); tap_sq(pg, 'b2'); pg.wait_for_timeout(320)
            st['correct'] = pg.evaluate(MEAS)
            pg.screenshot(path=str(SHOTS / ('v53-P302-%d-correct.png' % w)))
            st['errs'] = errs
            out['%dx%d' % (w, h)] = st
            ctx.close()
        br.close()
    json.dump(out, open('/workspace/work/happystudy/qa/cat-v53/results-probe.json', 'w'), ensure_ascii=False, indent=1)
    for vp, st in out.items():
        print('==', vp)
        for k in ['initial', 'wrong', 'correct']:
            m = st[k]
            print('  %-8s bw=%.1f cell=%.2f c1=(%.2f,%.2f) msgH=%.1f msgScroll=%d/%d doc=%d/%d %d/%d' % (
                k, m['bw'], m['cw'], m['c1x'], m['c1y'], m['msgh'], m['msgsh'], m['msgch'], m['sh'], m['ch'], m['sw'], m['cw2']))
        print('  errs', st['errs'])

if __name__ == '__main__':
    main()
