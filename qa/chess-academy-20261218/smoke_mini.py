import threading, http.server, socketserver, functools, pathlib
ROOT = pathlib.Path('/workspace')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8855), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
errs=[]; bad=[]
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={'width':390,'height':844}, device_scale_factor=2)
    pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
    pg.on('response', lambda r: bad.append((r.status,r.url)) if r.status>=400 else None)
    pg.goto('http://127.0.0.1:8855/mini-apps/cat-chess/index.html', wait_until='load'); pg.wait_for_timeout(600)
    pg.click('#titlePlay'); pg.wait_for_timeout(250)
    pg.click('#langBtnHome'); pg.wait_for_timeout(250)
    pg.click('#homeAcademy'); pg.wait_for_timeout(350)
    print('academy', pg.is_visible('#academy'), 'cards', pg.locator('#acadHub .acadcard').count())
    v = pg.evaluate("() => window.__ccAcad.verifyAll()")
    print('verify ok', v['ok'], v['counts'])
    print('remote active?', pg.evaluate("() => !!document.querySelector('[data-hj-remote], #hjRemotePanel, .hj-remote')"))
    pg.click('#acadHub .acadcard[data-cat="2"]'); pg.wait_for_timeout(250)
    pg.click('#acadListView .row[data-puzzle="P301"]'); pg.wait_for_timeout(300)
    def sq(n): return (8-int(n[1]))*8 + (ord(n[0])-97)
    pg.click('#acadBoard .sq[data-i="%d"]' % sq('a1')); pg.wait_for_timeout(120)
    pg.click('#acadBoard .sq[data-i="%d"]' % sq('d1')); pg.wait_for_timeout(350)
    print('P301 phase', pg.evaluate("() => window.__ccAcad.state().phase"))
    pg.screenshot(path='shots/mini-academy.png')
    print('errors', errs[:5], '404', bad[:5])
    b.close()
