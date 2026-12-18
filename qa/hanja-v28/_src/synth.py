# -*- coding: utf-8 -*-
"""획 도형 합성 도구 — 부품 이식(place), 중심선에 맞춘 빌려오기(borrow), 획 합치기(merge)."""
import sys, math, re
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v27/_src')
from krlib import bbox_med, xform_med

_NUM = re.compile(r'-?\d+(?:\.\d+)?')
_CMD = re.compile(r'[MLQCZ]')

def affine_pt(p, M, t):
    return [M[0][0] * p[0] + M[0][1] * p[1] + t[0], M[1][0] * p[0] + M[1][1] * p[1] + t[1]]

def xform_path_a(d, M, t):
    """SVG path → 아핀 변환 (M: 2x2, t: 이동)"""
    out = []
    for m in _CMD.finditer(d):
        cmd = m.group(0)
        if cmd == 'Z':
            out.append('Z'); continue
        nxt = _CMD.search(d, m.end())
        end = nxt.start() if nxt else len(d)
        nums = [float(x) for x in _NUM.findall(d[m.end():end])]
        parts = [cmd]
        for i in range(0, len(nums), 2):
            x, y = nums[i], nums[i + 1]
            nx = M[0][0] * x + M[0][1] * y + t[0]
            ny = M[1][0] * x + M[1][1] * y + t[1]
            parts.append(f'{nx:.1f},{ny:.1f}')
        out.append(' '.join(parts))
    return ''.join(out)

def xform_med_a(m, M, t):
    return [[round(M[0][0] * p[0] + M[0][1] * p[1] + t[0], 1),
             round(M[1][0] * p[0] + M[1][1] * p[1] + t[1], 1)] for p in m]

def bbox_matrix(src, dst):
    sx = (dst[2] - dst[0]) / max(src[2] - src[0], 1e-6)
    sy = (dst[3] - dst[1]) / max(src[3] - src[1], 1e-6)
    M = [[sx, 0.0], [0.0, sy]]
    t = [dst[0] - src[0] * sx, dst[1] - src[1] * sy]
    return M, t, sx, sy

def thicken(d, m, c):
    """획 두께만 c 배로 (중심선은 그대로)"""
    if abs(c - 1.0) < 1e-3:
        return d
    nd, nm, k = fit_to_median(d, m, m, cross=c)
    return nd

def place_group(S, M_, dst_box, src_box=None, pad=0.0, widen=0.0):
    """획 묶음(S:path 리스트, M_:median 리스트)을 dst_box 에 맞춰 옮긴다(아핀)."""
    if src_box is None:
        src_box = bbox_med(M_)
    if pad:
        w = dst_box[2] - dst_box[0]; h = dst_box[3] - dst_box[1]
        dst_box = (dst_box[0] - pad * w, dst_box[1] - pad * h, dst_box[2] + pad * w, dst_box[3] + pad * h)
    M, t, sx, sy = bbox_matrix(src_box, dst_box)
    sM = [xform_med_a(m, M, t) for m in M_]
    if widen:
        c = (sx * sy) ** widen
        return [thicken(xform_path_a(d, M, t), m, c) for d, m in zip(S, sM)], sM
    return [xform_path_a(d, M, t) for d in S], sM

def place_group_keep_weight(S, M_, dst_box, src_box=None):
    """획 굵기는 그대로 두고 위치·길이만 목표 영역에 맞춘다(부품이 작아져도 획이 얇아지지 않게)."""
    if src_box is None:
        src_box = bbox_med(M_)
    M, t, sx, sy = bbox_matrix(src_box, dst_box)
    sM = [xform_med_a(m, M, t) for m in M_]
    S2 = []
    for d, m, sm in zip(S, M_, sM):
        nd, nm, k = fit_to_median(d, m, sm)
        S2.append(nd)
    return S2, sM

def median_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))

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
                tt = 0.0 if L == 0 else max(0.0, min(1.0, (target - acc) / L))
                out.append([pts[i][0] + (pts[i + 1][0] - pts[i][0]) * tt,
                            pts[i][1] + (pts[i + 1][1] - pts[i][1]) * tt])
                break
            acc += L
    return out

def canonical(pts):
    """시작점 원점·끝점 +x·길이 1 로 정규화한 모양(방향·크기 무관)"""
    L = median_len(pts)
    rs = resample(pts, 9)
    if L < 1e-6:
        return [[0.0, 0.0]] * 9, 0.0
    ang = math.atan2(rs[-1][1] - rs[0][1], rs[-1][0] - rs[0][0])
    ca, sa = math.cos(-ang), math.sin(-ang)
    out = []
    for p in rs:
        x = p[0] - rs[0][0]; y = p[1] - rs[0][1]
        out.append([(x * ca - y * sa) / L, (x * sa + y * ca) / L])
    return out, L

def canon_cost(a, b):
    ca, la = canonical(a); cb, lb = canonical(b)
    d = sum(math.hypot(pa[0] - pb[0], pa[1] - pb[1]) for pa, pb in zip(ca, cb)) / len(ca)
    return d, la, lb

def fit_to_median(path, src_med, dst_med, cross=1.0):
    """빌려온 획을 대상 중심선에 맞춘다 — 중심선 방향으로만 늘리고 두께는 유지"""
    s0 = src_med[0]; s1 = src_med[-1]
    d0 = dst_med[0]; d1 = dst_med[-1]
    vs = (s1[0] - s0[0], s1[1] - s0[1]); vd = (d1[0] - d0[0], d1[1] - d0[1])
    ls = math.hypot(*vs) or 1.0; ld = math.hypot(*vd) or 1.0
    k = max(0.30, min(3.6, ld / ls))
    ang = math.atan2(vd[1], vd[0]) - math.atan2(vs[1], vs[0])
    ca, sa = math.cos(ang), math.sin(ang)
    R = [[ca, -sa], [sa, ca]]
    S_ = [[k, 0.0], [0.0, cross]]
    # M = R · S · R^T
    Rt = [[ca, sa], [-sa, ca]]
    tmp = [[R[i][0] * S_[0][j] + R[i][1] * S_[1][j] for j in range(2)] for i in range(2)]
    M = [[tmp[i][0] * Rt[0][j] + tmp[i][1] * Rt[1][j] for j in range(2)] for i in range(2)]
    t = [d0[0] - (M[0][0] * s0[0] + M[0][1] * s0[1]),
         d0[1] - (M[1][0] * s0[0] + M[1][1] * s0[1])]
    return xform_path_a(path, M, t), xform_med_a(src_med, M, t), k

def merge_strokes(d1, m1, d2, m2):
    """두 획을 한 획으로 — path 는 두 개의 서브패스, 중심선은 이어 붙인다"""
    return d1 + ' ' + d2, [list(p) for p in m1] + [list(p) for p in m2]
