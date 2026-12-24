#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""추가 시트(차고·순위·친구 대전) 4뷰포트 빠른 점검."""
import os, json, functools, http.server, socketserver, threading, time
from playwright.sync_api import sync_playwright
import ui_audit_v50 as U

PORT = 9027
BASE = 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT
ARGS = U.ARGS

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def main():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
    out = {}
    with sync_playwright() as pw:
        for bw, bh, tag in [(320, 568, 'p320'), (390, 844, 'p390'), (740, 360, 'land')]:
            b = pw.chromium.launch(args=ARGS)
            ctx = b.new_context(viewport={'width': bw, 'height': bh}, device_scale_factor=1, is_mobile=True, has_touch=True, locale='ko-KR')
            pg = ctx.new_page(); pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
            if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
                pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(450)
            pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
            V = {}
            for btn, sel, nm in [('garageBtn', '#garageSheet', 'garage'), ('boardBtn', '#boardSheet', 'board'), ('friendBtn', '#friendSheet', 'friend')]:
                pg.evaluate("document.getElementById('%s').click()" % btn); pg.wait_for_timeout(1400)
                m = pg.evaluate(U.MEASURE_JS); m['contrast'] = pg.evaluate(U.CONTRAST_JS)
                m['card'] = pg.evaluate("()=>{ const c=document.querySelector('%s .sheetCard'); if(!c) return null; const r=c.getBoundingClientRect(); return {t:Math.round(r.top),b:Math.round(r.bottom),h:Math.round(r.height)}; }" % sel)
                m['smallTouchAll'] = pg.evaluate("()=>[...document.querySelectorAll('%s button, %s select')].filter(e=>{const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return cs.display!=='none'&&r.width>1&&r.height>1&&(r.width<43.5||r.height<43.5)&&r.bottom>0&&r.top<innerHeight;}).map(e=>({id:e.id||e.className,t:(e.innerText||e.getAttribute('aria-label')||'').trim().slice(0,16),w:Math.round(e.getBoundingClientRect().width),h:Math.round(e.getBoundingClientRect().height)})).slice(0,14)" % (sel, sel))
                V[nm] = m
                pg.evaluate("document.querySelector('%s .shX').click()" % sel); pg.wait_for_timeout(350)
            out[tag] = V
            b.close()
    srv.shutdown()
    (U.ROOT / 'probe_sheets_final.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    for tag, V in out.items():
        print('\n=====', tag)
        for nm, m in V.items():
            print(' %-7s card=%s ovX=%s over=%d clip=%d small=%d contrast=%d' % (nm, m.get('card'), m['overflowX'], len(m['overflowEls']), len(m['clipped']), m.get('smallTouchCount', 0), len(m['contrast'])))
            for s in m.get('smallTouch', [])[:6]: print('    SMALL', s)
            for s in (m.get('smallTouchAll') or [])[:8]: print('    SMALLSEL', s)
            for c in (m['contrast'] or [])[:5]: print('    CONTRAST', c)

if __name__ == '__main__':
    main()
