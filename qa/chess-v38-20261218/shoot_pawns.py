#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v37 vs v38 — 실제 보드 위 폰 비교 스크린샷 (390×844, 판 1:1).
   앙고라/페르시안/턱시도/고등어 폰을 같은 조건에서 찍어 한 장으로 붙인다."""
import threading, http.server, socketserver, functools, pathlib, json
from PIL import Image, ImageDraw, ImageFont

V37 = pathlib.Path('/workspace/work/cat-chess-v38/qa/v37site')
V38 = pathlib.Path('/workspace/work/happystudy')
SHOTS = pathlib.Path('/workspace/work/cat-chess-v38/shots')
SHOTS.mkdir(exist_ok=True)

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
socketserver.TCPServer.allow_reuse_address = True
for root, port in ((V37, 8871), (V38, 8872)):
    httpd = socketserver.TCPServer(('127.0.0.1', port), functools.partial(Q, directory=str(root)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BREEDS = ['angora', 'persian', 'tuxedo', 'mackerel', 'ragdoll', 'scottishfold', 'calico', 'dust']


def shot(pg, url, breed):
    pg.goto(url, wait_until='load')
    pg.wait_for_timeout(350)
    pg.click('#titlePlay'); pg.wait_for_timeout(200)
    pg.evaluate("""(b) => { playerBreed=b; opponent='calico'; mode='ai'; diff='easy';
                            timerPick='none'; myColor='w'; flip=false;
                            lsSet('catchess_playerbreed', b); lsSet('catchess_mode','ai');
                            startGame(); }""", breed)
    pg.wait_for_timeout(700)
    el = pg.query_selector('#board')
    box = el.bounding_box()
    # 폰 줄(내 진영 2번째 줄)까지 포함해서 판 전체 + 약간 여백
    clip = {'x': box['x'] - 2, 'y': box['y'] - 2, 'width': box['width'] + 4, 'height': box['height'] + 4}
    return pg.screenshot(clip=clip)


def main():
    out = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, root, port in (('v37', V37, 8871), ('v38', V38, 8872)):
            pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
            pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
            for br in BREEDS:
                png = shot(pg, 'http://127.0.0.1:%d/cat-chess/index.html' % port, br)
                f = SHOTS / ('board-%s-%s.png' % (br, name))
                f.write_bytes(png)
                out[(br, name)] = f
            pg.close()
        b.close()

    # 한 장으로 붙이기 (행=품종, 열=v37/v38)
    f = ImageFont.truetype('/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf', 30)
    fb = ImageFont.truetype('/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf', 34)
    ims = {k: Image.open(v) for k, v in out.items()}
    w, h = ims[(BREEDS[0], 'v37')].size
    label_w, head_h = 230, 70
    canvas = Image.new('RGB', (label_w + w * 2 + 30, head_h + h * len(BREEDS) + 10), (252, 251, 255))
    d = ImageDraw.Draw(canvas)
    names = {'angora': '터키시 앙고라', 'persian': '페르시안', 'tuxedo': '턱시도', 'mackerel': '고등어',
             'ragdoll': '랙돌', 'scottishfold': '스코티시 폴드', 'calico': '삼색이', 'dust': '브숏'}
    d.text((16, 18), '실제 보드 위 폰 비교 (390px 화면 · 판 1:1)', font=fb, fill=(30, 25, 45))
    d.text((label_w + 10, 18), 'v37 (전)', font=f, fill=(120, 60, 60))
    d.text((label_w + w + 20, 18), 'v38 (후)', font=f, fill=(40, 100, 70))
    for i, br in enumerate(BREEDS):
        y = head_h + i * h
        d.text((16, y + h // 2 - 16), names[br], font=f, fill=(40, 34, 60))
        canvas.paste(ims[(br, 'v37')], (label_w, y))
        canvas.paste(ims[(br, 'v38')], (label_w + w + 10, y))
    save = SHOTS / 'pawn-before-after.png'
    canvas.save(save, quality=95)
    print('saved', save, canvas.size)


if __name__ == '__main__':
    main()
