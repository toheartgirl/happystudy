#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""턱시도 폰 — 원래 무늬(흰 가슴 포함)는 절대 건드리지 않고,
   턱 밑 '목 경계'에만 부드러운 음영을 넣어 얼굴 라인(입체감)을 살린다.
   (퀸·비숍의 턱 밑 그림자와 같은 결)"""
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

SRC = '/workspace/work/happystudy/cat-chess/pieces/tuxedo.webp'
OUT = '/workspace/work/cat-chess-v38/art/tuxedo_new.webp'
PREV = '/workspace/work/cat-chess-v38/art/tuxedo_preview.png'
P = 5 * 192
CX = 103.0

# ① 주둥이 밑 그림자 (턱 바로 아래)
M_Y0, M_RX, M_RY = 100.0, 54.0, 8.0
M_A, M_DOWN, M_UP = 0.30, 10.0, 3.0
# ② 머리 아래 둥근 경계 (목 전체)
H_CY, H_RX, H_RY = 58.0, 80.0, 64.0
H_A, H_DOWN, H_UP = 0.20, 15.0, 8.0
TINT = np.array([34, 29, 44], dtype=np.float32)   # 살짝 차가운 그림자색


def white_mask(tile):
    a = np.array(tile).astype(np.float32)
    lum = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    sat = (np.max(a[:, :, :3], axis=2) - np.min(a[:, :, :3], axis=2))
    m = ((lum > 120) & (sat < 70) & (a[:, :, 3] > 60)).astype(np.float32)
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4))
    return np.array(mi).astype(np.float32) / 255.0


def band(yy, xx, yarc, a, down, up):
    """yarc(곡선) 바로 아래로 down px, 위로 up px 번지는 띠."""
    d = yy - yarc
    prof = np.where(d >= 0, np.exp(-(d / down) ** 2), np.exp(-(-d / up) ** 2))
    return a * prof


def shadow_field(h, w):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # ① 주둥이 밑
    arc1 = M_Y0 + M_RY * np.sqrt(np.clip(1 - ((xx - CX) / M_RX) ** 2, 0, 1))
    s1 = band(yy, xx, arc1, M_A, M_DOWN, M_UP)
    # ② 머리 둥근 경계
    arc2 = H_CY + H_RY * np.sqrt(np.clip(1 - ((xx - CX) / H_RX) ** 2, 0, 1))
    s2 = band(yy, xx, arc2, H_A, H_DOWN, H_UP)
    s = np.maximum(s1, s2)
    s *= np.clip((yy - 92.0) / 6.0, 0, 1)      # 코·입은 건드리지 않는다
    return np.clip(s, 0, 1)


def apply(tile):
    a = np.array(tile).astype(np.float32)
    h, w = a.shape[:2]
    s = shadow_field(h, w) * white_mask(tile)
    for c in range(3):
        a[:, :, c] = a[:, :, c] * (1 - s) + TINT[c] * s
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main():
    im = Image.open(SRC).convert('RGBA')
    tile = im.crop((P, 0, P + 192, 192))
    new = apply(tile)
    out = im.copy()
    out.paste(new, (P, 0))
    out.save(OUT, 'WEBP', quality=95, method=6)

    W = 4
    prev = Image.new('RGB', (192 * W * 2 + 60, 192 * W + 130), (250, 249, 252))
    prev.paste(tile.convert('RGB').resize((192 * W, 192 * W), Image.LANCZOS), (10, 60))
    prev.paste(new.convert('RGB').resize((192 * W, 192 * W), Image.LANCZOS), (192 * W + 40, 60))
    d = ImageDraw.Draw(prev)
    f = ImageFont.truetype('/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf', 27)
    d.text((10, 16), 'v37 원본', font=f, fill=(20, 20, 30))
    d.text((192 * W + 40, 16), 'v38 턱 밑 음영 (무늬 그대로)', font=f, fill=(20, 20, 30))
    prev.save(PREV, quality=95)
    # 턱 확대 비교
    c1 = tile.convert('RGB').crop((55, 85, 155, 140)).resize((100 * 6, 55 * 6), Image.LANCZOS)
    c2 = new.convert('RGB').crop((55, 85, 155, 140)).resize((100 * 6, 55 * 6), Image.LANCZOS)
    zoom = Image.new('RGB', (100 * 12 + 30, 55 * 6 + 50), (250, 249, 252))
    zoom.paste(c1, (5, 40)); zoom.paste(c2, (100 * 6 + 20, 40))
    d2 = ImageDraw.Draw(zoom)
    d2.text((5, 8), 'v37', font=f, fill=(20, 20, 30)); d2.text((100 * 6 + 20, 8), 'v38', font=f, fill=(20, 20, 30))
    zoom.save('/workspace/work/cat-chess-v38/art/tuxedo_zoom.png', quality=95)
    print('saved', OUT)


if __name__ == '__main__':
    main()
