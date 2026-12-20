import os, sys, time, json, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def main():
    h = functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8897), h)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.3)
    ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions','--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader']
    with sync_playwright() as pw:
        b=None
        for i in range(8):
            try: b=pw.chromium.launch(args=ARGS); break
            except Exception as e: print('retry',i); time.sleep(2)
        ctx=b.new_context(viewport={'width':390,'height':844}, locale='ko-KR')
        pg=ctx.new_page()
        logs=[]
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:300]))
        pg.goto('http://127.0.0.1:8897/happystudy/math-racing/', wait_until='load', timeout=60000)
        pg.wait_for_timeout(800)
        per=int(os.environ.get('PER','120'))
        r=pg.evaluate("(n)=>__mgr.test(n)", per)
        print('total',r['total'],'fails',r['fails'],'whys',r['whys'],'decs',r['decs'],'words',r['words'])
        # run again to sample more, grouped
        from collections import Counter
        cnt=Counter(); samples={}
        for i in range(6):
            rr=pg.evaluate("(n)=>__mgr.test(n)", per)
            for f in rr['sample']:
                key=(f['kind'],f['level'],f['err'])
                cnt[key]+=1
                samples.setdefault(key, f['expr'][:200])
        for k,v in cnt.most_common(40):
            print(k, v, '|', samples[k])
        print('pageerrors', logs[:5])
        b.close()
    srv.shutdown()
main()
