# -*- coding: utf-8 -*-
"""v13 현상 재현 측정: 02:59 취침(21:30–07:00) 스포트라이트 카드 하단 배치."""
import sys, json, datetime, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve
from playwright.sync_api import sync_playwright

URL_APP = 'http://127.0.0.1:8990/happystudy/haru-block/'
KST = datetime.timezone(datetime.timedelta(hours=9))
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"


def measure(pg):
    return pg.evaluate("""() => {
      const card = document.querySelector('#schedBody .block-card.is-spotlight');
      if (!card) return { err: 'no spotlight' };
      const r = el => { const b = el.getBoundingClientRect(); return { l: b.left, r: b.right, t: b.top, b: b.bottom, w: b.width, h: b.height, cx: (b.left + b.right) / 2, cy: (b.top + b.bottom) / 2 }; };
      const cr = r(card);
      const meta = card.querySelector('.spot-meta');
      const remain = card.querySelector('.spot-remain');
      const pct = card.querySelector('.spot-pct');
      const grip = card.querySelector('.card-move-grip');
      const bar = grip ? grip.querySelector('.grip-bar') : null;
      const prog = card.querySelector('.card-prog');
      const cs = getComputedStyle(card);
      const out = {
        title: card.querySelector('.card-title').textContent.trim(),
        viewport: { w: innerWidth, h: innerHeight },
        card: cr,
        cardPad: { t: cs.paddingTop, r: cs.paddingRight, b: cs.paddingBottom, l: cs.paddingLeft },
        cardTransform: cs.transform,
        meta: meta ? r(meta) : null,
        remain: remain ? r(remain) : null,
        pct: pct ? r(pct) : null,
        grip: grip ? r(grip) : null,
        gripBar: bar ? r(bar) : null,
        prog: prog ? r(prog) : null,
        metaText: meta ? meta.innerText.replace(/\\s+/g, ' ').trim() : '',
      };
      const ov = (a, b) => (a && b) ? Math.max(0, Math.min(a.b, b.b) - Math.max(a.t, b.t)) : -1;
      out.overlaps = {
        remain_grip: ov(out.remain, out.grip),
        remain_bar: ov(out.remain, out.prog),
        pct_grip: ov(out.pct, out.grip),
        meta_grip: ov(out.meta, out.grip),
        meta_prog: ov(out.meta, out.prog),
        grip_prog: ov(out.grip, out.prog),
      };
      out.leftGap = cr.l;
      out.rightGap = innerWidth - cr.r;
      out.centerDiff = (out.grip ? Math.abs(cr.cx - out.grip.cx) : -1);
      out.docScrollW = document.documentElement.scrollWidth;
      return out;
    }""")


with sync_playwright() as pw:
    httpd = serve(8990)
    br = launch(pw)
    for (w, h, tag) in [(390, 844, '390'), (320, 568, '320')]:
        ctx, pg, errs = new_page(br, width=w, height=h, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 2, 59, 0, tzinfo=KST))
        goto_retry(pg, URL_APP)
        pg.wait_for_function('window.__hbReady === true', timeout=20000)
        pg.wait_for_timeout(900)
        m = measure(pg)
        print('====', tag, '====')
        print(json.dumps(m, ensure_ascii=False, indent=1))
        pg.screenshot(path=str(SHOTS / ('repro-%s.png' % tag)))
        ctx.close()
    br.close()
    httpd.shutdown()
