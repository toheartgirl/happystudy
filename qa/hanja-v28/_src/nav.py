# -*- coding: utf-8 -*-
"""네이버 한자사전 획순 애니메이션 SVG(제공: ㈜오픈마인드인포테인먼트 / ©2020 (e-hanja),
네이버 한자사전 표시)에서 '획 개수·획 순서·획 중심선'만 뽑아 대조 기준으로 쓴다.
그림(외곽선)은 앱에 쓰지 않는다 — 순서·개수·위치 대조용 참조.

SVG 구조:
  <g transform="scale(1,-1) translate(12,-830)" ...>
    <path class="stroke-normal" d="..."/>                     ← 글자 외곽선(획별 아님)
    <path style="--d:500ms;--t:489ms;..." clip-path="url(#..)" d="M 108 525L55 343" type="radical"/>
                                                              ← 획 1개 = 중심선 폴리라인, --d 가 클수록 뒤 획
"""
import re, math, os
import xml.etree.ElementTree as ET

NS = '{http://www.w3.org/2000/svg}'
# 앱: <g transform="translate(0,900) scale(1,-1)"> → 화면 y = 900 - y
# 네이버: <g transform="scale(1,-1) translate(12,-830)"> → 화면 y = 830 - y
NAV_DX, NAV_DY = 12.0, 70.0
_PT = re.compile(r'(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)')

def svg_path(code):
    return f'/workspace/work/happystudy/qa/hanja-v28/nref/naver_{code:04X}.svg'

def parse_svg(path):
    s = open(path, encoding='utf-8').read()
    title = re.search(r'<title>(.*?)</title>', s).group(1)
    root = ET.fromstring(re.sub(r'<script[^>]*/>', '', s))
    items = []
    for p in root.iter(NS + 'path'):
        typ = p.get('type')
        if typ not in ('normal', 'radical'):
            continue
        st = p.get('style') or ''
        m = re.search(r'--d:(\d+)ms', st)
        delay = int(m.group(1)) if m else 0
        d = p.get('d') or ''
        pts = [[float(a), float(b)] for a, b in _PT.findall(d)]
        clip = p.get('clip-path') or ''
        cm = re.search(r'#([^)]+)', clip)
        items.append({'delay': delay, 'pts': pts, 'type': typ, 'clip': cm.group(1) if cm else ''})
    items.sort(key=lambda it: it['delay'])
    return title, items

def load_char(ch):
    t, items = parse_svg(svg_path(ord(ch)))
    out = []
    for it in items:
        out.append({'pts': [[p[0] + NAV_DX, p[1] + NAV_DY] for p in it['pts']],
                    'type': it['type'], 'delay': it['delay']})
    return out

def median_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))

def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

def norm_pts(pts, box):
    x0, y0, x1, y1 = box
    w = max(x1 - x0, 1.0); h = max(y1 - y0, 1.0)
    return [[(p[0] - x0) / w, (p[1] - y0) / h] for p in pts]

def resample(pts, n=9):
    if len(pts) == 1:
        return [[pts[0][0], pts[0][1]]] * n
    segs = []; total = 0.0
    for i in range(len(pts) - 1):
        L = math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        segs.append(L); total += L
    if total == 0:
        return [[pts[0][0], pts[0][1]]] * n
    out = []
    for k in range(n):
        target = total * k / (n - 1); acc = 0.0
        for i, L in enumerate(segs):
            if acc + L >= target - 1e-9 or i == len(segs) - 1:
                t = 0.0 if L == 0 else max(0.0, min(1.0, (target - acc) / L))
                out.append([pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                            pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t])
                break
            acc += L
    return out

def shape_cost(a, b):
    return sum(math.hypot(pa[0] - pb[0], pa[1] - pb[1]) for pa, pb in zip(a, b)) / len(a)

def hungarian(cost, n, m, BIG=9.0):
    N = max(n, m); INF = 1e18
    M = [[cost[i][j] if (i < n and j < m) else BIG for j in range(N)] for i in range(N)]
    u = [0.0] * (N + 1); v = [0.0] * (N + 1); p = [0] * (N + 1); way = [0] * (N + 1)
    for i in range(1, N + 1):
        p[0] = i; j0 = 0
        minv = [INF] * (N + 1); used = [False] * (N + 1)
        while True:
            used[j0] = True; i0 = p[j0]; delta = INF; j1 = 0
            for j in range(1, N + 1):
                if not used[j]:
                    cur = M[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur; way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]; j1 = j
            for j in range(N + 1):
                if used[j]:
                    u[p[j]] += delta; v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]; p[j0] = p[j1]; j0 = j1
            if j0 == 0:
                break
    ans = [-1] * n
    for j in range(1, N + 1):
        i = p[j] - 1
        if i < n and j - 1 < m:
            ans[i] = j - 1
    return ans

def assign(refs, cands, ref_box=None, cand_box=None):
    if ref_box is None:
        ref_box = bbox([p for s in refs for p in s])
    if cand_box is None:
        cand_box = bbox([p for s in cands for p in s])
    R = [resample(norm_pts(r, ref_box)) for r in refs]
    C = [resample(norm_pts(c, cand_box)) for c in cands]
    Rr = [r[::-1] for r in R]
    cost = [[min(shape_cost(R[i], C[j]), shape_cost(Rr[i], C[j])) for j in range(len(C))] for i in range(len(R))]
    asg = hungarian(cost, len(R), len(C))
    return asg, cost
