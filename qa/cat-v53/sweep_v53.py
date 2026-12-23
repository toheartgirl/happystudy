#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v53 전수 스윕 — 배움 교실 모든 퍼즐(200)·레슨(12)·명국(5)을 320×568 에서 열어
한 화면 유지(문서 세로·가로 넘침 0)와 판 크기 고정을 확인한다."""
import sys, json
sys.path.insert(0, '/workspace/work/happystudy/qa/cat-v53')
from common import NO_SW, serve, launch, new_ctx

PORT = 10174
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT

MEAS = r"""() => {
  const bd = document.getElementById('acadBoard');
  const b = bd.getBoundingClientRect();
  const msg = document.getElementById('acadMsg');
  const d = document.documentElement;
  const ac = document.getElementById('academy');
  return {bw: +b.width.toFixed(1), bw2: +document.getElementById('acadBoard').style.width.replace('px',''),
          sh: d.scrollHeight, ch: d.clientHeight, sw: d.scrollWidth, cw: d.clientWidth,
          msgh: Math.round(msg.getBoundingClientRect().height), msgsh: msg.scrollHeight, msgch: msg.clientHeight,
          view: ac.className};
}"""


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    out = {'puzzles': [], 'lessons': [], 'masters': []}
    with sync_playwright() as pw:
        br, args = launch(pw)
        for lang in ['ko', 'en']:
            ctx, pg = new_ctx(br, NO_SW, 320, 568); pg.set_default_timeout(30000)
            errs = []
            pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(400)
            pg.evaluate("(l) => setLang(l)", lang)
            pg.click('#titlePlay'); pg.wait_for_timeout(200)
            pg.click('#homeAcademy'); pg.wait_for_timeout(300)
            cats = pg.evaluate("() => JSON.parse(document.getElementById('ccAcadData').textContent).puzzles.map(p => p.cat)")
            per_cat = {}
            for c in cats: per_cat[c] = per_cat.get(c, 0) + 1
            for c, n in per_cat.items():
                for idx in range(n):
                    pg.evaluate("([c,i]) => __ccAcad.startPuzzle(c,i)", [c, idx])
                    pg.wait_for_timeout(60)
                    m = pg.evaluate(MEAS)
                    bad = m['sh'] > m['ch'] + 1 or m['sw'] > m['cw'] or m['bw'] < 150
                    out['puzzles'].append({'lang': lang, 'cat': c, 'idx': idx, **m, 'bad': bad})
            for li in range(12):
                pg.evaluate("(i) => __ccAcad.startLesson(i)", li)
                pg.wait_for_timeout(80)
                m = pg.evaluate(MEAS)
                out['lessons'].append({'lang': lang, 'idx': li, **m, 'bad': (m['sh'] > m['ch'] + 1 or m['sw'] > m['cw'])})
            for mi in range(5):
                pg.evaluate("() => { try { window.__ccAcad.back(); } catch(e){} }"); pg.wait_for_timeout(80)
                pg.evaluate("(i) => __ccAcad.startMaster(i)", mi)
                pg.wait_for_timeout(100)
                m = pg.evaluate(MEAS)
                out['masters'].append({'lang': lang, 'idx': mi, **m, 'bad': (m['sh'] > m['ch'] + 1 or m['sw'] > m['cw'])})
            out['errs_' + lang] = errs
            ctx.close()
        br.close()
    bp = [x for x in out['puzzles'] if x['bad']]
    bl = [x for x in out['lessons'] if x['bad']]
    bm = [x for x in out['masters'] if x['bad']]
    print('puzzles', len(out['puzzles']), 'bad', len(bp), 'scrollMsgs', sum(1 for x in out['puzzles'] if x['msgsh'] > x['msgch'] + 1))
    print('lessons', len(out['lessons']), 'bad', len(bl), 'scrollMsgs', sum(1 for x in out['lessons'] if x['msgsh'] > x['msgch'] + 1))
    print('masters', len(out['masters']), 'bad', len(bm), 'scrollMsgs', sum(1 for x in out['masters'] if x['msgsh'] > x['msgch'] + 1))
    if bp: print('BAD puzzle ex', bp[:5])
    if bl: print('BAD lesson ex', bl[:5])
    if bm: print('BAD master ex', bm[:5])
    print('errs', out.get('errs_ko'), out.get('errs_en'))
    json.dump(out, open('/workspace/work/happystudy/qa/cat-v53/results-sweep.json', 'w'), ensure_ascii=False)


if __name__ == '__main__':
    main()
