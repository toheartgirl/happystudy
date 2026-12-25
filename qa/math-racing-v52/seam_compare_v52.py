#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v52 daylight-gp 하단 이음새: v51(전) vs v52(후) 비교 이미지 + 세로 줄무늬 수치.
  · 지표: 파노라마 바닥 경계(yb≈1047px) 바로 아래 띠(1055~1250px)에서 도로 밖 가장자리(왼쪽 0~120px · 오른쪽 700~780px)의
    가로 이웃 픽셀 차이 gx 와 세로 이웃 픽셀 차이 gy.
    세로 줄무늬(늘어찜)가 있으면 gx >> gy (비율 > 2), 고른 블렌딩이면 gx ≈ gy (비율 ≈ 1)."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v52')
DL = Path('/workspace/downloads')

def metric(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float).mean(axis=2)
    out = {}
    for lab, (y0, y1, x0, x1) in {'left': (1055, 1250, 0, 120), 'right': (1055, 1250, 700, 780)}.items():
        reg = a[y0:y1, x0:x1]
        gx = float(np.abs(np.diff(reg, axis=1)).mean()); gy = float(np.abs(np.diff(reg, axis=0)).mean())
        out[lab] = {'gx': round(gx, 2), 'gy': round(gy, 2), 'stripeRatio': round(gx / max(gy, 1e-6), 2)}
    return out

before = DL/'mr-v51-live-play-daylight-390.png'
after  = DL/'mr-v52-play-daylight-seam-390.png'
res = {'before_v51': metric(before), 'after_v52': metric(after), 'region': 'y 1055-1250 (bitmap px), x 0-120 / 700-780', 'shots': [str(before.name), str(after.name)]}

cb = Image.open(before).crop((0, int(1688*0.57), 780, int(1688*0.80)))
ca = Image.open(after).crop((0, int(1688*0.57), 780, int(1688*0.80)))
W = 780; Hd = cb.height
canvas = Image.new('RGB', (W*2+30, Hd+70), (16, 14, 24))
canvas.paste(cb, (0, 70)); canvas.paste(ca, (W+30, 70))
d = ImageDraw.Draw(canvas)
d.text((14, 22), 'BEFORE  v51   stripe ratio L %.2f / R %.2f  (gx>>gy: vertical streaks)' % (res['before_v51']['left']['stripeRatio'], res['before_v51']['right']['stripeRatio']), fill=(255, 190, 120))
d.text((W+44, 22), 'AFTER  v52   stripe ratio L %.2f / R %.2f  (gx~gy: smooth)' % (res['after_v52']['left']['stripeRatio'], res['after_v52']['right']['stripeRatio']), fill=(150, 255, 190))
canvas.save(DL/'mr-v52-seam-before-after.png')

zb = cb.crop((0, 80, 280, 260)).resize((560, 360), Image.NEAREST)
za = ca.crop((0, 80, 280, 260)).resize((560, 360), Image.NEAREST)
z = Image.new('RGB', (560*2+20, 360+50), (16, 14, 24))
z.paste(zb, (0, 50)); z.paste(za, (580, 50))
dz = ImageDraw.Draw(z)
dz.text((8, 16), 'BEFORE v51 x2 (left edge)', fill=(255, 190, 120))
dz.text((588, 16), 'AFTER v52 x2 (left edge)', fill=(150, 255, 190))
z.save(DL/'mr-v52-seam-before-after-zoom.png')
(ROOT/'seam_compare_v52.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(res, ensure_ascii=False, indent=1))
