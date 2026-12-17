#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""아틀라스 실제 그림 폭(알파 bbox)을 읽어, 폰 그림 폭이 칸의 58%가 되는 CSS 를 만든다.
   - 터키시 앙고라는 지금 크기(73% 박스) 그대로 두고 정중앙 정렬만 한다.
   - 클래식 세트는 손대지 않는다(규칙 없음 → 기존 73%·아래 정렬 유지)."""
import numpy as np, os, json, re
from PIL import Image

SRC = '/workspace/work/happystudy/cat-chess/pieces'
TARGET = 58.15          # 칸 대비 그림 폭(%)
ANGORA_BOX = 73.0       # 앙고라는 지금 그대로
BREEDS = ['abyssinian','ameshort','bengal','blackcat','calico','cheese','dust',
          'mackerel','persian','ragdoll','scottishfold','tuxedo']


def bbox(b, t=5):
    im = Image.open(os.path.join(SRC, b + '.webp')).convert('RGBA')
    a = np.array(im)[:, t*192:(t+1)*192, 3]
    xs = np.where((a >= 40).any(axis=0))[0]
    return int(xs.max() - xs.min() + 1)


def main():
    vals = {}
    for b in BREEDS + ['angora']:
        w = bbox(b)
        box = ANGORA_BOX if b == 'angora' else TARGET * 192.0 / w
        vals[b] = {'bbox': w, 'box': round(box, 2), 'artPct': round(box * w / 192.0, 2)}
    # bbox 별로 묶어 CSS 생성
    groups = {}
    for b in BREEDS:
        groups.setdefault(vals[b]['box'], []).append(b)
    lines = []
    lines.append('/* v38: 폰(Pawn) 크기·정렬 통일 — 13품종 폰의 "그림 폭"을 칸의 약 58%로 맞추고 칸 정중앙에 놓는다.')
    lines.append('   터키시 앙고라는 지금 크기(73%) 그대로, 클래식 세트는 규칙을 만들지 않아 기존 모양 그대로다. */')
    a = vals['angora']
    lines.append('.sq .pc[data-t="p"][data-breed="angora"]{left:%.2f%%; top:%.2f%%; bottom:auto; width:%.2f%%; height:%.2f%%}'
                 % ((100-a['box'])/2, (100-a['box'])/2, a['box'], a['box']))
    for box in sorted(groups, reverse=True):
        sel = ',\n'.join('.sq .pc[data-t="p"][data-breed="%s"]' % b for b in sorted(groups[box]))
        lines.append(sel + '{left:%.2f%%; top:%.2f%%; bottom:auto; width:%.2f%%; height:%.2f%%}'
                     % ((100-box)/2, (100-box)/2, box, box))
    css = '\n'.join(lines)

    p = '/workspace/work/happystudy/cat-chess/index.html'
    s = open(p, encoding='utf-8').read()
    begin, end = '/* v38:PAWN-CSS:BEGIN */', '/* v38:PAWN-CSS:END */'
    block = begin + '\n' + css + '\n' + end
    if begin in s:
        s = re.sub(re.escape(begin) + r'.*?' + re.escape(end), block, s, flags=re.S)
    else:
        anchor = '.sq .pc[data-t="p"]{left:13.5%; top:auto; bottom:1.2%; width:73%; height:73%}'
        assert s.count(anchor) == 1
        s = s.replace(anchor, anchor + '\n' + block, 1)
    open(p, 'w', encoding='utf-8').write(s)
    json.dump(vals, open('/workspace/work/cat-chess-v38/qa/pawn-values.json', 'w'), indent=1)
    print(css)
    print(json.dumps(vals, indent=1))


if __name__ == '__main__':
    main()
