import threading, http.server, socketserver, functools, pathlib, json
ROOT = pathlib.Path('/workspace/work/happystudy')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8857), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
out = {}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for w,h in [(390,844),(360,780),(430,932)]:
        pg = b.new_page(viewport={'width':w,'height':h})
        pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
        pg.goto('http://127.0.0.1:8857/cat-chess/index.html', wait_until='load'); pg.wait_for_timeout(400)
        pg.click('#titlePlay'); pg.wait_for_timeout(200)
        pg.click('#langBtnHome'); pg.wait_for_timeout(200)
        pg.click('#homeAcademy'); pg.wait_for_timeout(300)
        hub = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        pg.click('#acadHub .acadcard[data-cat=\"1\"]'); pg.wait_for_timeout(250)
        lst = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        pg.click('#acadListView .row[data-puzzle=\"P201\"]'); pg.wait_for_timeout(350)
        play = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        bw = pg.evaluate("() => document.getElementById('acadBoard').offsetWidth")
        btn = pg.evaluate("() => { const r = document.getElementById('acadNextBtn').getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom), window.innerHeight]; }")
        out['%dx%d' % (w,h)] = dict(hub=hub, list=lst, play=play, board=bw, nextBtn=btn)
        pg.close()
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
json.dump(out, open('results-layout.json','w'), ensure_ascii=False, indent=1)
