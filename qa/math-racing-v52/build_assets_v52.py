#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v52 에셋 반영 — work/math-racing-hd/assets2(읽기 전용)에서 배경 4종·후면 4종을 math-racing/hd/ 로 복사,
고양이 카트 3종 PNG(downloads/)를 WebP L(1344×756 q90)·M(960×540 q86)로 최적화해 hd/cars/ 에 배치."""
import shutil, math, json
from pathlib import Path
import numpy as np
from PIL import Image

A2 = Path('/workspace/work/math-racing-hd/assets2')
HD = Path('/workspace/work/tmp-mr-v50/math-racing/hd')
DL = Path('/workspace/downloads')
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v52')

def psnr(a, b):
    a = np.asarray(a, dtype=np.float64); b = np.asarray(b, dtype=np.float64)
    mse = ((a - b) ** 2).mean()
    return 99.99 if mse == 0 else 10 * math.log10(255.0 * 255.0 / mse)

out = {'bg': {}, 'rear': {}, 'cat': {}}
for d in ('bg', 'rear', 'cars'):
    (HD / d).mkdir(parents=True, exist_ok=True)

# 1) 배경 L+M 4종
for bid in ['desert-stadium', 'neon-city-gp', 'alpine-snow-gp', 'sakura-spring-gp']:
    for suf in ['', '-m']:
        src = A2 / 'bg' / (bid + suf + '.webp')
        dst = HD / 'bg' / (bid + suf + '.webp')
        shutil.copyfile(src, dst)
    out['bg'][bid] = {'L': (HD/'bg'/(bid+'.webp')).stat().st_size, 'M': (HD/'bg'/(bid+'-m.webp')).stat().st_size}

# 2) 후면 스프라이트 4종
for rid in ['truck', 'suv', 'coupe', 'muscle']:
    src = A2 / 'rear' / ('rear-' + rid + '.webp')
    dst = HD / 'rear' / ('rear-' + rid + '.webp')
    shutil.copyfile(src, dst)
    out['rear'][rid] = dst.stat().st_size

# 3) 고양이 카트 3종 → WebP L/M
CATS = [
    ('cat-toy',    DL/'mr-car-hd-cat-a-bsh-toy.png'),
    ('cat-f1',     DL/'catkart-concept-b-bsh-f1.png'),
    ('cat-bubble', DL/'mr-car-hd-cat-c-bsh-cyber.png'),
]
for cid, src in CATS:
    im = Image.open(src).convert('RGB')
    assert im.size == (1344, 756), (cid, im.size)
    big = HD / 'cars' / (cid + '.webp')
    mid = HD / 'cars' / (cid + '-m.webp')
    im.save(big, 'WEBP', quality=90, method=6)
    im2 = im.resize((960, 540), Image.LANCZOS)
    im2.save(mid, 'WEBP', quality=86, method=6)
    back_l = Image.open(big).convert('RGB'); back_m = Image.open(mid).convert('RGB')
    out['cat'][cid] = {'L': big.stat().st_size, 'M': mid.stat().st_size,
                       'psnrL': round(psnr(im, back_l), 2), 'psnrM': round(psnr(im2, back_m), 2),
                       'png': im.size, 'Lsize': back_l.size, 'Msize': back_m.size}

(ROOT / 'assets_v52.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(out, ensure_ascii=False, indent=1))
