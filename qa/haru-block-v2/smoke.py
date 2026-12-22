# -*- coding: utf-8 -*-
"""quick smoke: bar view renders, handles exist, no console errors."""
import sys, json, datetime
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v2')
from common import *

httpd = serve(8990)
R = Runner()
KST = datetime.timezone(datetime.timedelta(hours=9))

with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True, dsf=2)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, 9, 10, 0, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(200)
    pg.click('#viewSeg [data-view="bar"]')
    pg.wait_for_timeout(500)
    R.ok('bar blocks', pg.eval_on_selector_all('.tl-block', 'els => els.length') == 21, pg.eval_on_selector_all('.tl-block', 'els => els.length'))
    R.ok('top handles', pg.eval_on_selector_all('.tl-top-handle', 'els => els.length') == 21)
    R.ok('move handles', pg.eval_on_selector_all('.tl-move-handle', 'els => els.length') == 21)
    R.ok('len handles', pg.eval_on_selector_all('.len-handle', 'els => els.length') == 21)
    R.ok('hint', '▲ 시작 · ⠿ 이동 · ⇕ 길이' in pg.inner_text('.bar-hint'), pg.inner_text('.bar-hint'))
    info = pg.evaluate("""() => {
      const b = [...document.querySelectorAll('.tl-block')].find(e => e.textContent.includes('방 정리'));
      const r = e => { const x = e.getBoundingClientRect(); return {x:x.x,y:x.y,w:x.width,h:x.height}; };
      const el = { block: r(b), top: r(b.querySelector('.tl-top-handle')), info: r(b.querySelector('.tl-info')),
                   move: r(b.querySelector('.tl-move-handle')), len: r(b.querySelector('.len-handle')) };
      const hit = k => { const q = el[k]; const t = document.elementFromPoint(q.x + q.w/2, q.y + q.h/2); return t ? (t.className || t.tagName) : null; };
      return { el, hit: { top: hit('top'), info: hit('info'), move: hit('move'), len: hit('len') },
               infoScrollH: b.querySelector('.tl-info').scrollHeight, infoClientH: b.querySelector('.tl-info').clientHeight };
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    b = info['el']['block']
    pg.evaluate('(y) => window.scrollTo(0, Math.max(0, y - 280))', b['y'] + pg.evaluate('window.scrollY'))
    pg.wait_for_timeout(200)
    pg.screenshot(path=str(SHOTS / 'smoke-bar.png'))
    R.ok('console errors 0', len(errs) == 0, errs[:5])
    R.summary()
    ctx.close()
    br.close()
