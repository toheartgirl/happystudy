#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v29 전후 비교 — v28(이전 커밋)과 v29(현재)의 플래시카드 화면을 같은 조건에서 캡처해 나란히 비교 이미지를 만든다."""
import threading, http.server, socketserver, functools, pathlib
from PIL import Image, ImageDraw

S = pathlib.Path('/workspace/work/happystudy/qa/hanja-v29/shots')
S.mkdir(parents=True, exist_ok=True)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
h = socketserver.TCPServer(('127.0.0.1', 8885), functools.partial(Q, directory='/workspace/work'))
threading.Thread(target=h.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BEFORE = 'http://127.0.0.1:8885/hanja-before/hanja-chinese/'
AFTER = 'http://127.0.0.1:8885/happystudy/hanja-chinese/'


def enter(pg):
    pg.wait_for_timeout(500)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(450)


def capture(url, prefix, browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    ctx.add_init_script("try { delete window.speechSynthesis; } catch (e) {} try { delete Window.prototype.speechSynthesis; } catch (e) {}")
    pg = ctx.new_page()
    pg.goto(url, wait_until='load')
    enter(pg)
    # HSK 플래시카드
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(400)
    pg.click('#hkFlash'); pg.wait_for_timeout(500)
    pg.screenshot(path=str(S / f'{prefix}-hsk-front.png'))
    fl = pg.evaluate("() => document.getElementById('hkFlip')")
    # 카드 왼쪽 아래 빈 곳을 눌러 뒤집기(발음 버튼과 겹치지 않게)
    box = pg.evaluate("() => { const r = document.getElementById('hkFlip').getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }")
    pg.mouse.click(box['x'] + 16, box['y'] + box['h'] - 18); pg.wait_for_timeout(500)
    pg.screenshot(path=str(S / f'{prefix}-hsk-back.png'))
    pg.evaluate("() => window.__hanjaApp.closeHkPractice()"); pg.wait_for_timeout(200)
    # 교과서 어휘 플래시카드
    pg.evaluate("() => window.__hanjaApp.setTab('textbook')"); pg.wait_for_timeout(400)
    pg.click('#tbFlash'); pg.wait_for_timeout(500)
    pg.screenshot(path=str(S / f'{prefix}-tb-front.png'))
    pg.mouse.click(box['x'] + 16, box['y'] + box['h'] - 18); pg.wait_for_timeout(500)
    pg.screenshot(path=str(S / f'{prefix}-tb-back.png'))
    pg.evaluate("() => window.__hanjaApp.closeTbPractice()"); pg.wait_for_timeout(200)
    # 5종 암기 훈련 뒤집기 플래시카드
    pg.evaluate("() => window.__hanjaApp.openTrain('flash')"); pg.wait_for_timeout(500)
    pg.screenshot(path=str(S / f'{prefix}-train-front.png'))
    fc = pg.evaluate("() => { const r = document.getElementById('fcCard').getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }")
    pg.mouse.click(fc['x'] + 16, fc['y'] + fc['h'] - 18); pg.wait_for_timeout(600)
    pg.screenshot(path=str(S / f'{prefix}-train-back.png'))
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    capture(BEFORE, 'before', b)
    capture(AFTER, 'after', b)
    b.close()


def label(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width, 52], fill=(35, 28, 18))
    d.text((14, 16), text, fill=(245, 232, 206))
    return img


for name in ['hsk-front', 'hsk-back', 'tb-front', 'tb-back', 'train-front', 'train-back']:
    a = Image.open(S / f'before-{name}.png').convert('RGB')
    c = Image.open(S / f'after-{name}.png').convert('RGB')
    label(a, f'v28 BEFORE — {name}')
    label(c, f'v29 AFTER — {name}')
    w = a.width // 2 + c.width // 2 + 24
    out = Image.new('RGB', (w, max(a.height, c.height) // 2 + 8), (20, 16, 12))
    out.paste(a.resize((a.width // 2, a.height // 2)), (8, 8))
    out.paste(c.resize((c.width // 2, c.height // 2)), (a.width // 2 + 16, 8))
    out.save(S / f'compare-{name}.png')
    print('wrote', S / f'compare-{name}.png', out.size)
