import sys, time, threading, functools, http.server, socketserver, json
from pathlib import Path
sys.path.insert(0, '/workspace/work/happystudy/qa/mk-v34-20261223')
from browser_helper import sync_playwright, launch, ARGS_MULTI
OUT=Path('/workspace/work/happystudy/qa/mk-v34-20261223/shots')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
h = functools.partial(Q, directory='/workspace/work')
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8899), h)
srv.daemon_threads=True
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(0.3)
URL='http://127.0.0.1:8899/happystudy/middle-korean/'
with sync_playwright() as pw:
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(700)
    pg.click('#tsStart'); pg.wait_for_timeout(400)
    d = pg.evaluate("""() => {
      const qs=[]; const by={}; AREAS.forEach(a=>a.groups.forEach(g=>g.questions.forEach(q=>{qs.push(q); by[q.id]=q;}))); window.__by=by;
      return {total:qs.length, tips:qs.filter(q=>q.tip&&q.tip.length>5).length,
        tipMin:Math.min(...qs.map(q=>q.tip.length)), tipMax:Math.max(...qs.map(q=>q.tip.length)),
        q19: by['g19'].choices, q99: by['v99'].choices, v175: by['v175'].why, r26q4: by['r26q4'].q,
        h1v14: by['h1v14'].why };
    }""")
    print(json.dumps(d, ensure_ascii=False)[:900])
    # open reading first unit
    pg.click('[data-act="area"][data-arg="reading"]'); pg.wait_for_timeout(400)
    pg.screenshot(path=str(OUT/'v34-01-picker.png'))
    pg.click('#pickBody [data-gi="0"]'); pg.wait_for_timeout(500)
    pg.screenshot(path=str(OUT/'v34-02-quiz.png'))
    pg.click('#choices .choice:nth-child(1)'); pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('fbTipRow').scrollIntoView({block:'center'})"); pg.wait_for_timeout(250)
    pg.screenshot(path=str(OUT/'v34-03-feedback-tip.png'))
    tip = pg.evaluate("() => ({hidden:document.getElementById('fbTipRow').hidden, text:document.getElementById('fbTip').innerText})")
    print('tip row', tip)
    # sizes
    sz = pg.evaluate("""() => { const o={}; const f=(s)=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return [Math.round(r.width),Math.round(r.height)];};
      ['.qback','.qsnd','.choice','.primary','.fb-tag'].forEach(s=>o[s]=f(s)); return o; }""")
    print('sizes', sz)
    print('errs', errs)
    b.close()
