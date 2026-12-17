#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고등어(먹색 태비) 폰 — 이마·볼·앞다리·꼬리 줄무늬 대비를 살리고,
   눈을 조금 크고 또렷하게(홍채 채도·반사광), 윤곽을 깔끔하게 다듬는다.
   (원본 그림의 형태·색 계열은 유지, 대비와 선명도만 올린다)"""
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

SRC = '/workspace/work/happystudy/cat-chess/pieces/mackerel.webp'
OUT = '/workspace/work/cat-chess-v38/art/mackerel_new.webp'
PREV = '/workspace/work/cat-chess-v38/art/mackerel_preview.png'
P = 5 * 192

# 눈(192 좌표): 중심과 반지름
EYES = [(77.0, 82.5, 16.2), (136.0, 82.5, 16.2)]
EYE_SCALE = 1.05
LOC_CONTRAST = 0.26      # 줄무늬 대비 (국소 명암차 증폭)
SHARP_R, SHARP_A = 2.0, 0.32


def rgb_f(a):
    return a[:, :, :3].astype(np.float32)


def fur_mask(a):
    """털(회색·갈색) 영역 — 목걸이(빨강)·코(분홍)·눈(초록/검정)·종(금색)은 뺀다"""
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mx = np.max(a[:, :, :3], axis=2)
    mn = np.min(a[:, :, :3], axis=2)
    sat = (mx - mn)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    red = (r > 110) & (r - g > 45) & (r - b > 45)
    green = (g > 90) & (g - b > 18) & (g - r > 8)
    gold = (r > 150) & (g > 110) & (b < 120) & (r - b > 60)
    eye_dark = np.zeros_like(red)
    h, w = red.shape
    yy, xx = np.mgrid[0:h, 0:w]
    for (cx, cy, rr) in EYES:
        eye_dark |= (((xx - cx) ** 2 + (yy - cy) ** 2) < (rr * 1.12) ** 2)
    m = ~(red | green | gold | eye_dark) & (a[:, :, 3] > 40) & (lum > 18)
    mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
    return np.array(mi).astype(np.float32) / 255.0


def local_contrast(a, amount):
    f = rgb_f(a)
    lum = (0.299 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.114 * f[:, :, 2])
    base = np.array(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(6.0))).astype(np.float32)
    diff = lum - base
    # 어두운 줄은 더 어둡게, 밝은 털은 살짝 밝게
    gain = np.where(diff < 0, amount * 1.15, amount * 0.55)
    out = lum + diff * gain
    out = np.clip(out, 0, 255)
    # 밝기만 바꾸고 색은 유지
    ratio = np.where(lum > 1, out / np.maximum(lum, 1.0), 1.0)
    for c in range(3):
        f[:, :, c] = np.clip(f[:, :, c] * ratio, 0, 255)
    return f, out


def boost_eyes(tile):
    """눈을 중심에서 살짝 확대하고 홍채 채도·반사광을 올린다"""
    base = tile
    for (cx, cy, rr) in EYES:
        box = (int(cx - rr * 1.35), int(cy - rr * 1.35), int(cx + rr * 1.35), int(cy + rr * 1.35))
        patch = base.crop(box)
        w, h = patch.size
        big = patch.resize((int(w * EYE_SCALE), int(h * EYE_SCALE)), Image.LANCZOS)
        # 중심을 맞춰 자른다
        ox = (big.size[0] - w) // 2
        oy = (big.size[1] - h) // 2
        big = big.crop((ox, oy, ox + w, oy + h))
        # 부드러운 원형 마스크
        mask = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(mask)
        d.ellipse([2, 2, w - 3, h - 3], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(rr * 0.28))
        base.paste(big, box, mask)
    # 홍채 채도 + 반사광
    a = np.array(base).astype(np.float32)
    f = a[:, :, :3]
    mx = np.max(f, axis=2); mn = np.min(f, axis=2)
    sat = mx - mn
    lum = 0.299 * f[:, :, 0] + 0.587 * f[:, :, 1] + 0.114 * f[:, :, 2]
    yy, xx = np.mgrid[0:f.shape[0], 0:f.shape[1]]
    eyem = np.zeros(f.shape[:2], np.float32)
    for (cx, cy, rr) in EYES:
        eyem = np.maximum(eyem, (((xx - cx) ** 2 + (yy - cy) ** 2) < (rr * 1.02) ** 2).astype(np.float32))
    iris = eyem * np.clip((sat - 8) / 40, 0, 1) * np.clip((lum - 45) / 60, 0, 1)
    mean = f.mean(axis=2, keepdims=True)
    f2 = mean + (f - mean) * (1 + 0.34 * iris[:, :, None])   # 채도
    f2 = np.clip(f2 * (1 + 0.06 * iris[:, :, None]), 0, 255)  # 밝기
    spark = eyem * np.clip((lum - 205) / 50, 0, 1) * 0.85
    f2 = np.clip(f2 + 255 * spark[:, :, None] * 0.55, 0, 255)
    a[:, :, :3] = f2
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def clean_alpha(tile):
    a = tile.split()[3]
    arr = np.array(a).astype(np.float32)
    arr = np.clip((arr - 14) / 235.0, 0, 1) * 255
    # 아주 약한 반투명 티끌 정리
    small = Image.fromarray(arr.astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    out = Image.fromarray(arr.astype(np.uint8))
    return out, small


def process(tile):
    t = boost_eyes(tile)
    a = np.array(t).astype(np.float32)
    fm = fur_mask(a)
    f, lum_new = local_contrast(a, LOC_CONTRAST)
    a[:, :, :3] = a[:, :, :3] * (1 - fm[:, :, None]) + f * fm[:, :, None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    # 언샤프 마스크 (윤곽·눈 선명)
    blur = img.filter(ImageFilter.GaussianBlur(SHARP_R))
    arr = np.array(img).astype(np.float32)
    b = np.array(blur).astype(np.float32)
    sharp = arr.copy()
    sharp[:, :, :3] = np.clip(arr[:, :, :3] + (arr[:, :, :3] - b[:, :, :3]) * SHARP_A, 0, 255)
    img = Image.fromarray(np.clip(sharp, 0, 255).astype(np.uint8))
    # 알파 정리
    hard, soft = clean_alpha(img)
    img.putalpha(hard)
    return img


def main():
    im = Image.open(SRC).convert('RGBA')
    tile = im.crop((P, 0, P + 192, 192))
    new = process(tile)
    out = im.copy()
    out.paste(new, (P, 0))
    out.save(OUT, 'WEBP', quality=95, method=6)

    W = 4
    prev = Image.new('RGB', (192 * W * 2 + 60, 192 * W + 200), (250, 249, 252))
    prev.paste(tile.convert('RGB').resize((192 * W, 192 * W), Image.LANCZOS), (10, 50))
    prev.paste(new.convert('RGB').resize((192 * W, 192 * W), Image.LANCZOS), (192 * W + 40, 50))
    d = ImageDraw.Draw(prev)
    f = ImageFont.truetype('/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf', 26)
    d.text((10, 12), 'v37 원본', font=f, fill=(20, 20, 30))
    d.text((192 * W + 40, 12), 'v38 다듬기 (줄무늬 대비·눈·윤곽)', font=f, fill=(20, 20, 30))
    # 실제 보드 크기 26px 비교 (칸의 58%)
    sc = 26
    board = Image.new('RGB', (2 * 140, 120), (246, 233, 205))
    board.paste(tile.convert('RGB').resize((sc, sc), Image.LANCZOS), (30, 20))
    board.paste(new.convert('RGB').resize((sc, sc), Image.LANCZOS), (170, 20))
    board = board.resize((board.size[0] * 2, board.size[1] * 2), Image.NEAREST)
    prev.paste(board, (10, 192 * W + 70))
    d.text((10 + 2 * 30 * 2 + 10, 192 * W + 74), '← 실제 폰 크기(26px) 비교', font=f, fill=(20, 20, 30))
    prev.save(PREV, quality=95)
    print('saved', OUT, PREV)


if __name__ == '__main__':
    main()
