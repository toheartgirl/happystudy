# -*- coding: utf-8 -*-
"""v28 — 남은 12자 + 어문회 隣 의 한국 정자 획순 자료를 만든다.

대조 기준: 네이버 한자사전(제공 ㈜오픈마인드인포테인먼트, ©2020 (e-hanja))의 글자별
필순 애니메이션 — 획 개수·순서·중심선. 그림은 쓰지 않고, 도형은 아래 라이선스 자료로 만든다.
  · hanzi-move 공개 자료(AnimCJK Kr/Ja/Zh 기반, Arphic Public License)
  · 이미 v27 에서 한국 정자로 검증한 kr 획 자료(같은 글꼴 계열)
"""
import sys, math
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v27/_src')
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v28/_src')
import nav, synth
from krlib import load_recs, rec_to_km, bbox_med, load_D

CHARS = '慨槪旣屛殺御與譽爵奬響戱隣'

def group(rec, i0=None, i1=None):
    S, M, T = rec_to_km(rec)
    if i0 is None:
        return S, M, T
    return S[i0:i1], M[i0:i1], T[i0:i1]

def nvbox(nv, i0, i1):
    """네이버 획 i0..i1 (1부터) 의 중심선 bbox"""
    mids = [nv[i - 1]['pts'] for i in range(i0, i1 + 1)]
    return bbox_med(mids)

NOTES = {
    '慨': '한국 정자 14획 · 중국 표준 12획 — 왼쪽 忄(3획)에 오른쪽 旣(11획)를 붙여 써요. 중국 표준은 旣 자리에 既를 써요.',
    '槪': '한국 정자 15획 · 중국 표준 13획 — 木(4획) + 旣(11획)이고, 중국 표준은 木 + 既를 써요.',
    '旣': '한국 정자 11획 · 중국 표준 9획 — 왼쪽 皀을 한국은 7획으로 쓰고, 오른쪽 旡도 4획으로 써요.',
    '屛': '한국 정자 11획 · 중국 표준 9획 — 위 尸(3획) 아래를 幷(8획)로 써요. 중국 표준은 并(6획)을 써요.',
    '殺': '한국 정자 11획 · 중국 표준 10획 — 왼쪽 杀 안에 점(丶)이 하나 더 있어요.',
    '御': '한국 정자 12획 — 전통 옥편(강희자전) 기준으로는 11획으로 세기도 해요.',
    '與': '한국 정자 14획 · 중국 표준 13획 — 위쪽 가운데에 세로획이 하나 더 있어요.',
    '譽': '한국 정자 21획 · 중국 표준 20획 — 위 與(한국 14획) + 아래 言(7획)이에요.',
    '爵': '한국 정자 18획 · 중국 표준 17획 — 아래 皀 부분을 한국은 한 획 더 써요.',
    '奬': '한국 정자 14획 · 중국 표준 15획 — 아래를 大(3획)로 써요. 중국 표준 獎은 犬(4획)로 써요.',
    '響': '한국 정자 22획 · 중국 표준 20획 — 왼쪽 鄕을 한국은 13획으로 써요(중국 표준 鄉은 11획).',
    '戱': '한국 정자 16획 · 중국 표준 17획 — 왼쪽을 虛(12획)로 써요. 중국 표준 戲는 虍+豆(13획)를 써요.',
    '隣': '한국 정자 15획 · 중국 표준 14획 — 隣은 왼쪽에 阝(阜), 鄰은 오른쪽에 阝(邑)가 와요.',
}

def _reorder_to_nav(c, S, M, T):
    """내 획 순서를 네이버 필순 배정 결과에 맞춰 정렬"""
    nv = nav.load_char(c)
    nvm = [it['pts'] for it in nv]
    if len(nvm) != len(S) or len(S) == 0:
        return S, M, T
    asg, cost = nav.assign(nvm, M)
    if asg == list(range(len(asg))) or -1 in asg:
        return S, M, T
    newS = [S[j] for j in asg]; newM = [M[j] for j in asg]; newT = [T[j] for j in asg]
    return newS, newM, newT

class Pool:
    """한국 정자 획 모양 은행 — v27 에서 검증한 kr 자료 + 사전 획수와 같은 jp/cn 자료"""
    def __init__(self, recs, hanja):
        self.items = []
        ok = {}
        for h in hanja:
            c = h['trad']
            for k in ('kr', 'jp'):
                r = recs.get((c, k))
                if not r:
                    continue
                S, M, T = rec_to_km(r)
                if len(S) == h['strokes'] or (k == 'jp' and len(S) == h['strokes']):
                    for s, m in zip(S, M):
                        self.items.append((c, k, s, m))
                break
        self.cache = {}

    def best(self, dst_med, avoid=None):
        key = (tuple(map(tuple, dst_med)), avoid)
        if key in self.cache:
            return self.cache[key]
        ld = synth.median_len(dst_med)
        bestv = None
        for (c, k, s, m) in self.items:
            d, ls, lm = synth.canon_cost(dst_med, m)
            if ld > 1e-6 and ls > 1e-6:
                kr = ld / ls
                if kr < 0.45 or kr > 2.4:
                    continue
                d += 0.28 * abs(math.log(kr))
            if bestv is None or d < bestv[0]:
                bestv = (d, c, k, s, m)
        self.cache[key] = bestv
        return bestv

def build(recs, hanja, pool):
    out = {}     # c -> (S, M, C, T, meta)

    # 1) 旣(11) — kr 12획에서 旡 부분의 세로획+가로획을 한 획으로 합친다
    S, M, T = group(recs[('旣', 'kr')])
    d, m = synth.merge_strokes(S[8], M[8], S[9], M[9])
    S2 = S[:8] + [d] + S[10:]
    M2 = M[:8] + [m] + M[10:]
    T2 = T[:8] + ['㇄'] + T[10:]
    JI = (S2, M2, T2)
    out['旣'] = (S2, M2, [None] * len(S2), T2, {'by': 'kr12-merge8,9'})

    # 2) 憫? no — 慨(14) = 忄(3) + 旣(11)
    nv = nav.load_char('慨')
    s1, m1, t1 = group(recs[('慨', 'jp')], 0, 3)
    p1 = synth.place_group(s1, m1, nvbox(nv, 1, 3), widen=-0.15)
    p2 = synth.place_group(*JI[:2], nvbox(nv, 4, 14), widen=-0.22)
    S3 = p1[0] + p2[0]; M3 = p1[1] + p2[1]
    T3 = list(t1) + list(JI[2])
    out['慨'] = (S3, M3, [None] * len(S3), T3, {'by': '忄+jie11'})

    # 3) 槪(15) = 木(4) + 旣(11)
    nv = nav.load_char('槪')
    s1, m1, t1 = group(recs[('槪', 'kr')], 0, 4)
    p1 = synth.place_group(s1, m1, nvbox(nv, 1, 4), widen=-0.15)
    p2 = synth.place_group(*JI[:2], nvbox(nv, 5, 15), widen=-0.22)
    S4 = p1[0] + p2[0]; M4 = p1[1] + p2[1]; T4 = list(t1) + list(JI[2])
    out['槪'] = (S4, M4, [None] * len(S4), T4, {'by': '木+jie11'})

    # 4) 屛(11) = 중국 자형 屛(尸+并 9획) + 幷에만 있는 두 획(nav#5·#6)
    nv = nav.load_char('屛')
    s1, m1, t1 = group(recs[('尸', 'jp')])
    S5 = []; M5 = []; T5 = []
    for i in range(3):              # 尸(3획) — 획마다 참조 자료 위치·길이에 맞춘다
        bS, bM, k = synth.fit_to_median(s1[i], m1[i], nv[i]['pts'])
        S5.append(bS); M5.append(bM); T5.append(t1[i])
    for nav_i in range(4, 12):      # 幷(8획) — 획 모양을 참조 자료 위치에 맞춰 빌려 온다
        dst = nv[nav_i - 1]['pts']
        bp = pool.best(dst)
        bS, bM, k = synth.fit_to_median(bp[3], bp[4], dst)
        S5.append(bS); M5.append(bM); T5.append('')
    out['屛'] = (S5, M5, [None] * len(S5), T5, {'by': '尸+幷(획별 합성)'})

    # 5) 殺(11) = 殺(10) + 점 하나 (nav#7)
    nv = nav.load_char('殺')
    S6, M6, T6 = group(recs[('殺', 'jp')])
    S6 = list(S6); M6 = [list(m) for m in M6]; T6 = list(T6)
    bp = pool.best(nv[6]['pts'])
    bS, bM, k = synth.fit_to_median(bp[3], bp[4], nv[6]['pts'])
    S6.insert(6, bS); M6.insert(6, bM); T6.insert(6, '㇔')
    out['殺'] = (S6, M6, [None] * len(S6), T6, {'by': '殺10+점'})

    # 6) 與(14) = 與(13) + 세로획 하나 (nav#6)
    nv = nav.load_char('與')
    S7, M7, T7 = group(recs[('與', 'kr')])
    S7 = list(S7); M7 = [list(m) for m in M7]; T7 = list(T7)
    bp = pool.best(nv[5]['pts'])
    bS, bM, k = synth.fit_to_median(bp[3], bp[4], nv[5]['pts'])
    S7.insert(5, bS); M7.insert(5, bM); T7.insert(5, '㇄')
    YEO = (S7, M7, T7)
    out['與'] = (S7, M7, [None] * len(S7), T7, {'by': '與13+세로'})

    # 7) 譽(21) = 譽(20) + 가로획 하나 (nav#11)
    nv = nav.load_char('譽')
    S8, M8, T8 = group(recs[('譽', 'kr')])
    S8 = list(S8); M8 = [list(m) for m in M8]; T8 = list(T8)
    bp = pool.best(nv[10]['pts'])
    bS, bM, k = synth.fit_to_median(bp[3], bp[4], nv[10]['pts'])
    S8.insert(10, bS); M8.insert(10, bM); T8.insert(10, '㇐')
    out['譽'] = (S8, M8, [None] * len(S8), T8, {'by': '譽20+가로'})

    # 8) 爵(18) = 爵(17) + 가로획 하나 (nav#14)
    nv = nav.load_char('爵')
    S9, M9, T9 = group(recs[('爵', 'kr')])
    S9 = list(S9); M9 = [list(m) for m in M9]; T9 = list(T9)
    bp = pool.best(nv[13]['pts'])
    bS, bM, k = synth.fit_to_median(bp[3], bp[4], nv[13]['pts'])
    S9.insert(13, bS); M9.insert(13, bM); T9.insert(13, '㇐')
    out['爵'] = (S9, M9, [None] * len(S9), T9, {'by': '爵17+가로'})

    # 9) 響(22) = 響(21) + 점 하나 (nav#17)
    nv = nav.load_char('響')
    S10, M10, T10 = group(recs[('響', 'kr')])
    S10 = list(S10); M10 = [list(m) for m in M10]; T10 = list(T10)
    bp = pool.best(nv[16]['pts'])
    bS, bM, k = synth.fit_to_median(bp[3], bp[4], nv[16]['pts'])
    S10.insert(16, bS); M10.insert(16, bM); T10.insert(16, '㇔')
    out['響'] = (S10, M10, [None] * len(S10), T10, {'by': '響21+점'})

    # 10) 戱(16) = 虛(12) + 戈(4)
    nv = nav.load_char('戱')
    s1, m1, t1 = group(recs[('虛', 'kr')])
    p1 = synth.place_group(s1, m1, nvbox(nv, 1, 12), widen=-0.1)
    s2, m2, t2 = group(recs[('戈', 'jp')])
    p2 = synth.place_group(s2, m2, nvbox(nv, 13, 16), widen=-0.1)
    S11 = p1[0] + p2[0]; M11 = p1[1] + p2[1]; T11 = list(t1) + list(t2)
    # 필순 대조: 虛 안의 세로획과 짧은 삐침 순서가 사전 필순과 반대라 두 획을 맞바꾼다
    for arr in (S11, M11, T11):
        arr[6], arr[7] = arr[7], arr[6]
    out['戱'] = (S11, M11, [None] * len(S11), T11, {'by': '虛+戈 (7·8획 순서 교정)'})

    # 11) 隣(15) = jp 隣(16) 에서 舛 부분 두 획을 한 획으로
    S12, M12, T12 = group(recs[('隣', 'jp')])
    d, m = synth.merge_strokes(S12[13], M12[13], S12[14], M12[14])
    S12 = S12[:13] + [d] + S12[15:]
    M12 = M12[:13] + [m] + M12[15:]
    T12 = T12[:13] + ['㇄'] + T12[15:]
    out['隣'] = (S12, M12, [None] * len(S12), T12, {'by': 'jp16-merge13,14'})

    # 획 순서를 사전 필순에 맞춰 정렬한다 (槪는 白 표준 필순을 지키려고 그대로 둔다)
    for c in list(out):
        if c in ('槪', '屛'):
            continue
        S_, M_, T_ = out[c][0], out[c][1], out[c][2]
        S2, M2, T2 = _reorder_to_nav(c, S_, M_, T_)
        out[c] = (S2, M2, out[c][2], T2, out[c][4])

    # 12) 御(12) · 奬(14) — 기록 그대로 (네이버 필순과 순서·개수 일치 확인)
    for c in '御奬':
        S13, M13, T13 = group(recs[(c, 'kr')])
        out[c] = (list(S13), [list(m) for m in M13], [None] * len(S13), list(T13), {'by': 'kr 그대로'})
    return out

def check_order(out, verbose=True):
    """만든 획 순서가 네이버 필순과 같은지 — 각 획 중심선을 네이버 중심선에 배정해 확인"""
    res = {}
    for c in CHARS:
        S, M, C, T, meta = out[c]
        nv = nav.load_char(c)
        nvm = [it['pts'] for it in nv]
        if len(M) != len(nvm):
            res[c] = (False, f'획수 {len(M)} != {len(nvm)}')
            continue
        asg, cost = nav.assign(nvm, M)
        ident = asg == list(range(len(asg)))
        mx = max(cost[i][j] for i, j in enumerate(asg) if j >= 0)
        mean = sum(cost[i][j] for i, j in enumerate(asg) if j >= 0) / len(asg)
        res[c] = (ident, f'mean={mean:.3f} max={mx:.3f} asg={asg}')
        if verbose:
            print(f'{c} {len(M)}획 order_ok={ident} {res[c][1]}')
    return res

if __name__ == '__main__':
    from krlib import load_json_after
    BASE = '/workspace/work/happystudy/hanja-chinese/'
    HANJA = load_json_after(BASE + 'data-hanja.js', 'window.HJ_HANJA=')
    recs = load_recs()
    pool = Pool(recs, HANJA)
    print('pool strokes', len(pool.items))
    out = build(recs, HANJA, pool)
    check_order(out)

def snap_to_nav(c, S, M, T=None, max_k=1.9):
    """각 획의 잉크를 네이버 중심선(한국 사전 필순 위치)에 맞춘다 — 위치·길이는 사전 기준,
    모양·굵기는 라이선스 자료 그대로."""
    nv = nav.load_char(c)
    nvm = [it['pts'] for it in nv]
    assert len(nvm) == len(S), (c, len(nvm), len(S))
    outS = []
    for d, m, dm in zip(S, M, nvm):
        nd, nm, k = synth.fit_to_median(d, m, dm)
        outS.append(nd)
    return outS, [list(map(list, p)) for p in nvm]

def reorder_to_nav(c, S, M, T, nvm=None):
    """내 획 순서를 네이버 필순에 맞춰 정렬(모양 배정 결과 기준)"""
    nv = nav.load_char(c)
    nvm = nvm or [it['pts'] for it in nv]
    if len(nvm) != len(S):
        return S, M, T
    asg, cost = nav.assign(nvm, M)
    if asg == list(range(len(asg))) or -1 in asg:
        return S, M, T
    newS = [None] * len(S); newM = [None] * len(S); newT = [None] * len(S)
    for i, j in enumerate(asg):
        newS[i] = S[j]; newM[i] = M[j]; newT[i] = T[j]
    return newS, newM, newT
