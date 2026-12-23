#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v53 — 라이브 R52-01 실측: 320×568 · 360×640 · 390×844 에서 P302 초기→오답→정정
칸 너비·c1 좌표가 라이브에서도 고정(0~2px)인지 확인하고 SW cat-chess-v53 반영을 확인한다."""
import sys, json, re, urllib.request, hashlib
sys.path.insert(0, '/workspace/work/happystudy/qa/cat-v53')
from common import SHOTS, serve, launch, new_ctx, Res, sq

LIVE = 'https://toheartgirl.github.io/happystudy/cat-chess/'
R = Res('live-r52')

MEAS = r"""() => {
  const bd = document.getElementById('acadBoard');
  const c1 = bd.querySelector('.sq[data-i="56"]');
  const b = bd.getBoundingClientRect(), r = c1.getBoundingClientRect();
  const d = document.documentElement;
  return {bw: +b.width.toFixed(2), cw: +r.width.toFixed(2), c1x: +r.left.toFixed(2), c1y: +r.top.toFixed(2),
          sh: d.scrollHeight, ch: d.clientHeight, sw: d.scrollWidth, cw2: d.clientWidth,
          msg: (document.getElementById('acadMsg').innerText || '').replace(/\n/g, ' | ').slice(0, 70)};
}"""


def tap_sq(pg, s, wait=150):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def main():
    # 라이브 파일 바이트 확인
    try:
        idx = urllib.request.urlopen(LIVE + 'index.html?t=' + str(hashlib.md5(b'x').hexdigest()[:6]), timeout=30).read()
        swb = urllib.request.urlopen(LIVE + 'sw.js', timeout=30).read()
        R.chk('V0 라이브 index에 v53 코드(__acadMsgProbe·ver v53) · sw cat-chess-v53',
              b'function msgReserve' in idx and b"ver: 'v53'" in idx and b"const CACHE = 'cat-chess-v53';" in swb and b'cat-chess-v52' not in swb,
              (len(idx), len(swb)))
    except Exception as ex:
        R.chk('V0 라이브 파일 확인', False, ex)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        for (w, h) in [(320, 568), (360, 640), (390, 844)]:
            tag = '%dx%d' % (w, h)
            ctx, pg = new_ctx(br, '', w, h); pg.set_default_timeout(30000)
            errs = []
            pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            pg.goto(LIVE + 'index.html', wait_until='load', timeout=60000); pg.wait_for_timeout(600)
            pg.evaluate("(l) => setLang(l)", 'ko')
            pg.click('#titlePlay'); pg.wait_for_timeout(250)
            pg.click('#homeAcademy'); pg.wait_for_timeout(350)
            ver = pg.evaluate("() => window.__ccAcad && __ccAcad.ver")
            pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(140)
            pg.click('.acadcard.cat[data-cat="2"]'); pg.wait_for_timeout(220)
            pg.click('.acadlist .row[data-puzzle="P302"]'); pg.wait_for_timeout(420)
            st = {'initial': pg.evaluate(MEAS)}
            pg.click('#acadRetryBtn'); pg.wait_for_timeout(320)
            tap_sq(pg, 'c1'); tap_sq(pg, 'd2'); pg.wait_for_timeout(340)
            st['wrong'] = pg.evaluate(MEAS)
            pg.screenshot(path=str(SHOTS / ('live-v53-P302-%s-wrong.png' % w)))
            tap_sq(pg, 'c1'); tap_sq(pg, 'b2'); pg.wait_for_timeout(340)
            st['correct'] = pg.evaluate(MEAS)
            pg.screenshot(path=str(SHOTS / ('live-v53-P302-%s-correct.png' % w)))
            a, ww, c = st['initial'], st['wrong'], st['correct']
            d_cell = max(abs(ww['cw'] - a['cw']), abs(c['cw'] - a['cw']), abs(c['cw'] - ww['cw']))
            d_y = max(abs(ww['c1y'] - a['c1y']), abs(c['c1y'] - a['c1y']), abs(c['c1y'] - ww['c1y']))
            d_x = max(abs(ww['c1x'] - a['c1x']), abs(c['c1x'] - a['c1x']), abs(c['c1x'] - ww['c1x']))
            R.chk('V %s 라이브 ver v53' % tag, ver == 'v53', ver)
            R.chk('V %s P302 칸 너비 고정 %.2f→%.2f→%.2f (최대 %.2fpx)' % (tag, a['cw'], ww['cw'], c['cw'], d_cell), d_cell <= 2.0)
            R.chk('V %s P302 c1 좌표 고정 (x %.2f→%.2f→%.2f · y %.2f→%.2f→%.2f)' % (tag, a['c1x'], ww['c1x'], c['c1x'], a['c1y'], ww['c1y'], c['c1y']),
                  d_x <= 2.0 and d_y <= 2.0, (d_x, d_y))
            R.chk('V %s P302 한 화면·오류 0' % tag,
                  all(st[k]['sh'] <= st[k]['ch'] + 1 and st[k]['sw'] <= st[k]['cw2'] for k in ('initial', 'wrong', 'correct')) and not errs,
                  (st['correct']['sh'], st['correct']['ch'], errs[:2]))
            R.chk('V %s P302 오답→정정 문구' % tag, '조금 달라요' in ww['msg'] and '정답이에요' in c['msg'], (ww['msg'][:30], c['msg'][:30]))
            ctx.close()
        br.close()
    ok, total = R.dump()
    print('verify_live_r52 done', ok, '/', total)


if __name__ == '__main__':
    main()
