# -*- coding: utf-8 -*-
import functools, http.server, socketserver, threading, pathlib, os, sys, warnings, json
warnings.filterwarnings('ignore')
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path('/workspace/work')
HERE = pathlib.Path('/workspace/work/happystudy/qa/haru-block-v13-4-1')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
CHROME_ARGS = ['--disable-dev-shm-usage']
ENV = dict(os.environ)
ENV['LD_LIBRARY_PATH'] = '/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu'

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

class SingleServer(socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64

def serve(port=8990, directory=str(ROOT)):
    handler = functools.partial(Quiet, directory=directory)
    httpd = SingleServer(('127.0.0.1', port), handler)
    t = threading.Thread(target=httpd.serve_forever, daemon=True); t.start()
    return httpd

URL = 'http://127.0.0.1:8990/happystudy/haru-block/'

class Runner:
    def __init__(self, results=None, errors=None):
        self.results = results if results is not None else []
        self.errors = errors if errors is not None else []
    def ok(self, name, cond, detail=''):
        self.results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:400]})
        print(('PASS ' if cond else 'FAIL ') + name + ((' — ' + str(detail)[:200]) if detail else ''))
        return bool(cond)
    def err(self, name, detail=''):
        self.results.append({'name': name, 'pass': False, 'detail': str(detail)[:400]})
        print('FAIL ' + name + ' — ' + str(detail)[:200])
    def summary(self):
        p = sum(1 for r in self.results if r['pass']); t = len(self.results)
        print('\n== %d/%d PASS · console errors %d ==' % (p, t, len(self.errors)))
        for e in self.errors[:20]: print('  ERR:', e)
        return p, t

def launch(pw, extra_args=None, tries=7):
    import time
    last = None
    for i in range(tries):
        br = None
        try:
            br = pw.chromium.launch(headless=True, args=list(CHROME_ARGS) + list(extra_args or []), env=ENV)
            c = br.new_context(); p = c.new_page(); p.goto('about:blank'); c.close()
            return br
        except Exception as e:
            last = e
            try:
                if br: br.close()
            except Exception: pass
            time.sleep(1.0)
    raise last

def goto_retry(pg, url, tries=4, **kw):
    last = None
    for i in range(tries):
        try:
            pg.goto(url, wait_until='load', timeout=20000, **kw)
            return
        except Exception as e:
            last = e
            pg.wait_for_timeout(400)
    raise last

def new_page(browser, init_script='', width=390, height=844, mobile=True, dsf=1, routes=None, color_scheme='light', locale='ko-KR', timezone='Asia/Seoul', storage=None):
    import time
    ctx = pg = None
    for attempt in range(4):
        try:
            ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=dsf,
                                      is_mobile=mobile, has_touch=mobile, locale=locale, timezone_id=timezone,
                                      color_scheme=color_scheme, storage_state=storage)
            pg = ctx.new_page()
            break
        except Exception:
            try: ctx.close()
            except Exception: pass
            time.sleep(0.8)
            if attempt == 3: raise
    errs = []
    pg.on('console', lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    if init_script:
        pg.add_init_script(init_script)
    for pat, handler in (routes or []):
        pg.route(pat, handler)
    return ctx, pg, errs
