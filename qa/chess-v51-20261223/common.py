#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 QA 공통 도우미 — 로컬 정적 서버 · Playwright 실행 재시도 · 결과 기록."""
import json, threading, http.server, socketserver, functools, pathlib, time

QA = pathlib.Path('/workspace/work/happystudy/qa/chess-v51-20261223')
ROOT = pathlib.Path('/workspace/work/happystudy')        # /cat-chess/... 로 서빙
SHOTS = pathlib.Path('/workspace/work/cat-chess-v51/shots')
SHOTS.mkdir(parents=True, exist_ok=True)
QA.mkdir(parents=True, exist_ok=True)

CHROME_ARGS = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage']
CHROME_ARGS_SINGLE = ['--single-process', '--no-zygote', '--disable-gpu', '--disable-dev-shm-usage']

NO_SW = "try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}"


class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class _Server(socketserver.TCPServer):
    # v51: 샌드박스 스레드 한도로 인한 'can't start new thread' / ERR_EMPTY_RESPONSE 를 막기 위해
    # 요청을 한 스레드에서 차례로 처리한다(정적 파일 서빙이라 충분히 빠르다).
    allow_reuse_address = True
    daemon_threads = True


def serve(port, root=None):
    httpd = _Server(('127.0.0.1', port), functools.partial(_Q, directory=str(root or ROOT)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def launch(pw, tries=8):
    """Chromium 실행 — 환경이 빡빡할 때(EAGAIN/Target crashed) 잠시 쉬었다 다시 시도."""
    last = None
    import os
    orders = (CHROME_ARGS_SINGLE, CHROME_ARGS) if os.environ.get('CC_SINGLE') else (CHROME_ARGS, CHROME_ARGS_SINGLE)
    for i in range(tries):
        for args in orders:
            try:
                br = pw.chromium.launch(args=args)
                return br, args
            except Exception as e:      # noqa
                last = e
                time.sleep(2 + i)
    raise last


def new_ctx(br, init_script='', width=390, height=844, mobile=True, dsf=2, routes=None):
    ctx = br.new_context(viewport={'width': width, 'height': height},
                         device_scale_factor=dsf if width < 1000 else 1,
                         has_touch=mobile, is_mobile=mobile)
    pg = ctx.new_page()
    if init_script:
        pg.add_init_script(init_script)
    for pat, handler in (routes or []):
        pg.route(pat, handler)
    pg.set_default_timeout(12000)
    return ctx, pg


class Res:
    def __init__(self, name):
        self.name = name
        self.RES = []

    def chk(self, name, cond, extra=''):
        self.RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
        print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:260] if extra != '' else ''))

    def dump(self):
        out = QA / ('results-%s.json' % self.name)
        json.dump(self.RES, open(out, 'w'), ensure_ascii=False, indent=1)
        ok = sum(1 for r in self.RES if r['ok'])
        print('\n==== %s: %d/%d PASS ====' % (self.name, ok, len(self.RES)))
        for r in self.RES:
            if not r['ok']:
                print('  FAIL:', r['name'], r['extra'])
        return ok, len(self.RES)


def sq(name):
    return (8 - int(name[1])) * 8 + (ord(name[0]) - 97)


def tap_sel(pg, sel, wait=220, touch=True):
    b = pg.eval_on_selector(sel, "e => { const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    if touch:
        pg.touchscreen.tap(b['x'], b['y'])
    else:
        pg.mouse.click(b['x'], b['y'])
    pg.wait_for_timeout(wait)


def tap_board(pg, name, board='#board', wait=220, touch=True):
    tap_sel(pg, '%s [data-i="%d"]' % (board, sq(name)), wait=wait, touch=touch)
