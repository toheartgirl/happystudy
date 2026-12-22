import functools, http.server, socketserver, threading
PORT=8942
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address=True; daemon_threads=True
httpd=Srv(('127.0.0.1',PORT), functools.partial(Quiet, directory='/workspace'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
BASE=f'http://127.0.0.1:{PORT}/mini-apps/hanja-chinese/index.html'
OUT='/workspace/work/happystudy/qa/hanja-v38/shots/'
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', service_workers='block')
    pg=ctx.new_page(); errs=[]
    pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(800)
    pg.evaluate("()=>{const b=document.getElementById('tsEnter'); if(b) b.click();}"); pg.wait_for_timeout(450)
    pg.evaluate("()=>window.__hanjaApp.startRound(['h::請::hun'],{weak:false})"); pg.wait_for_timeout(380)
    pg.evaluate("()=>{const Q=window.__hanjaApp.quiz,q=Q.queue[Q.i]; document.querySelectorAll('#qOpts .opt')[q.correct===0?1:0].click();}"); pg.wait_for_timeout(450)
    r=pg.evaluate("""()=>{const fb=document.getElementById('qFb'); return {ver:window.__hanjaApp.appVersion, remote: typeof window.__hjTestRemote, deep: !!fb.querySelector('.fbdeep'), text: fb.innerText.slice(0,300), over: fb.scrollWidth-fb.clientWidth};}""")
    pg.screenshot(path=OUT+'v38-mini-feedback-qing-390x844.png')
    print(r); print('errs', errs[:3])
    b.close()
