#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""사용자가 예시로 든 '정가 12000원, 30% 할인하면 = ?' 문제가 새 생성기에서 실제로 나오고 정답이 8400인지 확인."""
import json, time, functools, http.server, socketserver, threading, re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50-1'); PORT=9027
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--mute-audio','--enable-unsafe-swiftshader']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
socketserver.ThreadingTCPServer.allow_reuse_address=True
srv=socketserver.ThreadingTCPServer(('127.0.0.1',PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
threading.Thread(target=srv.serve_forever,daemon=True).start(); time.sleep(0.25)
JS=r"""
() => { const txt = document.documentElement.innerHTML; return null; }
"""
with sync_playwright() as pw:
    b=pw.chromium.launch(args=ARGS)
    ctx=b.new_context(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, locale='ko-KR')
    pg=ctx.new_page(); pg.goto('http://127.0.0.1:%d/happystudy/math-racing/index.html'%PORT, wait_until='load', timeout=60000); pg.wait_for_timeout(700)
    res=pg.evaluate(r"""async () => {
      const txt = await (await fetch('./index.html', {cache:'no-store'})).text();
      const i0 = txt.indexOf('var PG=(function(){');
      const i1 = txt.indexOf('\n})();\n\n/* ================================================================\n   사운드', i0);
      const PG = (new Function('esc','isKR','return ' + txt.slice(i0+4, i1+5)))(s=>String(s), ()=>true);
      const W = p => p.tokens.filter(t=>t.k==='w').map(t=>t.ko).join(' ');
      let hits=[], n=0;
      for (let i=0;i<20000 && hits.length<5;i++){ const p=PG.make('app','chal'); n++; if (W(p)==='정가 12000원, 30% 할인하면 얼마') hits.push({q:W(p), ans:Math.round(p.ans.n/p.ans.d*100)/100, choices:p.choices.map(c=>c.n/c.d), mis:p.mis.map(m=>m&&m.ko), why:p.why.ko, whyEn:p.why.en}); }
      return {probed:n, hits};
    }""")
    out={'source':'v50.1 app/chal (PG.make)','target':'정가 12000원, 30% 할인하면 얼마','probed':res['probed'],'found':len(res['hits']),'sample':res['hits'][0] if res['hits'] else None}
    (ROOT/'probe_exact_12000_30.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8')
    print(json.dumps(out,ensure_ascii=False,indent=1))
    b.close()
srv.shutdown()
