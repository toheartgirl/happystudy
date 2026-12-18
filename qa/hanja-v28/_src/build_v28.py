# -*- coding: utf-8 -*-
"""한자 아지트 v27 — 한국 획순(kr) 데이터 구축 + 중국(cn) 대조 분류

입력 : data-strokes.js(cn, MakeMeAHanzi) · data-hanja.js · data-official.js(EXTRA)
       qa/hanja-v27/_src/hanzi-move-strokes-apl.jsonl.gz (AnimCJK 기반 kr/jp/tw/cn, Arphic PL)
출력 : data-strokes-kr.js  (한국 획순 — 차이가 있는 글자만 저장)
       qa/hanja-v27/kr-build-report.json (전수 점검 결과)
"""
import sys, json, gzip, base64, re, math, datetime
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v27/_src')
from krlib import *
from collections import Counter, defaultdict
sys.path.insert(0, '/workspace/work/happystudy/qa/hanja-v28/_src')
import v28chars, synth

D = load_D(); DD = D['d']; ALIAS = D['alias']; DMETA = D['meta']
HANJA = load_json_after(BASE + 'data-hanja.js', 'window.HJ_HANJA=')
_s = open(BASE + 'data-official.js', encoding='utf-8').read()
EXTRA = json.loads(re.search(r'window\.HJ_OFFICIAL_EXTRA\s*=\s*(\[.*?\]);', _s, re.S).group(1))
recs = load_recs()
idx_html = open(BASE + 'index.html', encoding='utf-8').read()
_i = idx_html.index('const STROKE_CMP = {'); _j = idx_html.index('\n};', _i)
STROKE_CMP = {}
for kr, cn, n, note in re.findall(r"'([^']+)': \{ cn: '([^']+)', n: (\d+), note: '([^']*)'", idx_html[_i:_j]):
    STROKE_CMP[kr] = {'cn': cn, 'n': int(n), 'note': note}

# ---------- matching (cn 대조용) ----------
def _feat(med):
    if not med: return (512, 512, 512, 1, 0, 1)
    def interp(t):
        if len(med) == 1: return med[0]
        f = t * (len(med) - 1); i = min(len(med) - 2, int(f)); u = f - i
        return [med[i][0] + (med[i + 1][0] - med[i][0]) * u, med[i][1] + (med[i + 1][1] - med[i][1]) * u]
    a = interp(0.0); b = interp(1.0); m = interp(0.5)
    dx = b[0] - a[0]; dy = b[1] - a[1]; L = math.hypot(dx, dy) or 1.0
    return (m[0], m[1], a[0], a[1], dx / L, dy / L, L)

def _cost(f1, f2):
    m1x, m1y, a1x, a1y, ux1, uy1, L1 = f1
    m2x, m2y, a2x, a2y, ux2, uy2, L2 = f2
    d_mid = math.hypot(m1x - m2x, m1y - m2y)
    d_a = math.hypot(a1x - a2x, a1y - a2y)
    dot = ux1 * ux2 + uy1 * uy2
    ang = min(1.0 - dot, 1.0 + dot)
    return 0.30 * d_mid + 0.25 * d_a + 120 * ang + 0.08 * abs(L1 - L2)

def _hungarian(costm):
    n = len(costm)
    if n == 0: return []
    N = n; INF = 1e18
    u = [0] * (N + 1); v = [0] * (N + 1); p = [0] * (N + 1); way = [0] * (N + 1)
    for i in range(1, N + 1):
        p[0] = i; j0 = 0; minv = [INF] * (N + 1); used = [False] * (N + 1)
        while True:
            used[j0] = True; i0 = p[j0]; delta = INF; j1 = 0
            for j in range(1, N + 1):
                if not used[j]:
                    cur = costm[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]: minv[j] = cur; way[j] = j0
                    if minv[j] < delta: delta = minv[j]; j1 = j
            for j in range(N + 1):
                if used[j]: u[p[j]] += delta; v[j] -= delta
                else: minv[j] -= delta
            j0 = j1
            if p[j0] == 0: break
        while True:
            j1 = way[j0]; p[j0] = p[j1]; j0 = j1
            if j0 == 0: break
    ans = [-1] * n
    for j in range(1, N + 1):
        if p[j] - 1 < n: ans[p[j] - 1] = j - 1
    return ans

def match_order(kr_m, cn_m):
    fk = [_feat(m) for m in kr_m]; fc = [_feat(m) for m in cn_m]
    cm = [[_cost(fk[i], fc[j]) for j in range(len(fc))] for i in range(len(fk))]
    asg = _hungarian(cm)
    return asg

# ---------- build rules ----------
SHI5 = {'祈', '祥', '禍', '視', '祿', '禪', '祕', '祀'}
CHENG = {'成', '城', '盛', '誠'}
ZHE = {'者': 8, '都': 8, '諸': 15, '暑': 12, '署': 13, '著': 12}
YIN_SPLIT = {'延', '廷', '誕'}
FOOD9 = {'飯', '館', '飢', '餓', '飽'}          # 밥식변 飠 8획 → 𩙿 9획 (JP 餘 0..8 template)
JP_FALLBACK = {'愧', '魂', '禽', '騷', '弊', '豫', '卿', '巨', '拒', '距', '餘'}
JP_CAO = {'蔽'}
SAME_CN = {'棄', '統', '睡', '華', '衰', '畓'}
FROM_CN_FU = {'郵', '阿'}        # 중국 간체/대만 자형(cn)에 阝 3획 분할을 적용해 한국 획수에 맞춘다
DICT_DIFF = {'慨', '殺', '與', '爵', '御'}   # 한국 사전 획수(h)가 kr·cn 어느 자료와도 다른 글자 (안내 문구용)
SPEC_NOTE = {
    '巨': '한국 사전은 巨(클 거)를 5획으로 세어요 — 중국 표준은 4획이에요.',
    '拒': '한국 사전은 巨 부분을 5획으로 세어 8획 — 중국 표준은 7획이에요.',
    '距': '한국 사전은 巨 부분을 5획으로 세어 12획 — 중국 표준은 11획이에요.',
    '卿': '한국 정자는 卿(벼슬 경)을 12획으로 써요 — 중국 표준은 10획이에요.',
    '禽': '한국 정자는 禽(새 금)을 13획으로 써요 — 중국 표준은 12획이에요.',
    '騷': '한국 정자는 騷(떠들 소)를 20획으로 써요 — 중국 표준은 19획이에요.',
    '弊': '한국 정자는 弊(폐단 폐)를 15획으로 써요 — 중국 표준은 14획이에요.',
    '豫': '한국 정자는 豫(미리 예)를 16획으로 써요 — 중국 표준은 15획이에요.',
    '餘': '한국 사전은 밥식변(𩙿)을 9획으로 세어 16획 — 중국 표준 飹(8획)는 15획이에요.',
    '愧': '한국 정자는 鬼를 10획으로 세어 13획 — 중국 표준은 9획으로 12획이에요.',
    '魂': '한국 정자는 鬼를 10획으로 세어 14획 — 중국 표준은 9획으로 13획이에요.',
    '蔽': '한국은 艹(4획)와 敝를 합쳐 16획 — 중국 표준은 14획이에요.',
    '廊': '한국 정자 郎은 良 7획 + 阝 3획으로 10획 — 중국 표준은 8획이에요.',
    '槪': '한국 정자 사전 총획은 15획이에요(중국 자형 概 13획).',
    '旣': '한국 정자 사전 총획은 11획이에요(중국 자형 既 9획).',
    '響': '한국 정자 사전 총획은 22획이에요(중국 표준 20획).',
    '獎': '한국 정자 사전 총획은 15획이에요 — 이 애니메이션은 14획 자형으로 보여 줘요.',
    '奬': '한국 정자 사전 총획은 15획이에요 — 이 애니메이션은 奬(大) 14획 자형으로 보여 줘요.',
    '譽': '한국 정자 사전 총획은 21획이에요(중국 표준 20획) — 與 부분을 한국 정자는 14획으로 세요.',
}

def get_food9():
    r = recs[('餘', 'jp')]
    S, M, T = rec_to_km(r)
    return S[:9], M[:9]

def build_kr(c, h):
    """returns (S,M,C,T, notes) or None"""
    notes = []
    if c in FROM_CN_FU:
        key = ALIAS.get(c, c)
        if key not in DD: key = c
        if key in DD:
            S = list(DD[key][0]); M = [list(m) for m in DD[key][1]]; C = [None] * len(S); T = [''] * len(S)
            if patch_fu(S, M, C, T): notes.append('fu')
            return S, M, C, T, notes + ['from-cn']
    if c in JP_CAO:
        S, M, T = rec_to_km(recs[(c, 'jp')]); C = [None] * len(S)
        if patch_cao(S, M, C, T): notes.append('cao')
        return S, M, C, T, notes + ['jp']
    if c in JP_FALLBACK:
        S, M, T = rec_to_km(recs[(c, 'jp')]); C = [None] * len(S)
        return S, M, C, T, ['jp']
    rec = recs.get((c, 'kr'))
    if not rec:
        return None
    S, M, T = rec_to_km(rec); C = [None] * len(S)
    hN = h['strokes']
    def delta(): return hN - len(S)
    if delta() > 0 and find_cao(M):
        patch_cao(S, M, C, T); notes.append('cao')
    if delta() > 0 and patch_zou(S, M, C, T): notes.append('zou')
    if delta() > 0 and patch_fu(S, M, C, T): notes.append('fu')
    if delta() > 0 and c in SHI5:
        patch_shi5(S, M, C, T, recs); notes.append('shi5')
    if delta() > 0 and c in CHENG and patch_cheng(S, M, C, T): notes.append('cheng')
    if delta() > 0 and c in ZHE:
        at = ZHE[c]
        b = bbox_med([M[i] for i in range(at - 4, at)])
        w = b[2] - b[0]; hh = b[3] - b[1]
        add_dot(S, M, C, T, at, (round(b[0] + 0.72 * w), round(b[3] + 0.22 * hh)), recs); notes.append('zhe-dot')
    if delta() > 0 and c in YIN_SPLIT:
        idx = None
        for i, t in enumerate(T):
            if t == '㇇' and i == len(T) - 2 and max(p[1] for p in M[i]) - min(p[1] for p in M[i]) > 280 and max(p[0] for p in M[i]) - min(p[0] for p in M[i]) > 90:
                idx = i
        if idx is not None:
            patch_split_y(S, M, C, T, idx, frac=0.56); notes.append('yin')
    if delta() > 0 and c in FOOD9:
        # 밥식변 8획 → 9획 템플릿(JP 餘 0..8) 이식
        tS, tM = get_food9()
        sb = bbox_med(tM); tb = bbox_med(M[:8])
        sx = (tb[2] - tb[0]) / (sb[2] - sb[0]); sy = (tb[3] - tb[1]) / (sb[3] - sb[1])
        tx = tb[0] - sb[0] * sx; ty = tb[1] - sb[1] * sy
        nS = [xform_path(d, sx, sy, tx, ty) for d in tS]; nM = [xform_med(m, sx, sy, tx, ty) for m in tM]
        S[:] = nS + S[8:]; M[:] = nM + M[8:]; C[:] = [None] * 9 + C[8:]
        T[:] = ['㇒', '㇏', '㇐', '㇑', '㇕', '㇐', '㇐', '㇐', '㇐'] + T[8:]
        notes.append('food9')
    if delta() > 0 and c == '廊':
        # 广(3획) + 郞(10획) — 郞의 한국 획순 자형을 廊의 郎 자리에 맞춰 이식
        rj = recs[('郞', 'kr')]
        jS, jM, jT = rec_to_km(rj)
        sb = bbox_med(jM); tb = bbox_med(M[3:11])
        sx = (tb[2] - tb[0]) / (sb[2] - sb[0]); sy = (tb[3] - tb[1]) / (sb[3] - sb[1])
        tx = tb[0] - sb[0] * sx; ty = tb[1] - sb[1] * sy
        nS = [xform_path(d, sx, sy, tx, ty) for d in jS]; nM = [xform_med(m, sx, sy, tx, ty) for m in jM]
        S[:] = S[:3] + nS; M[:] = M[:3] + nM; C[:] = [None] * 13; T[:] = T[:3] + jT
        notes.append('lang')
    return S, M, C, T, notes

FAMILY_NOTE = {
    'cao': '한국은 艹(초두머리)를 4획(세로·가로·가로·세로)으로 쓰고, 중국 표준은 3획(가로·세로·세로)으로 써요.',
    'zou': '한국은 책받침(辶)을 점 두 개로 4획 쓰고, 중국 표준은 점 하나로 3획 써요.',
    'fu': '한국은 阝(언덕부·고을 읍)를 3획으로, 중국 표준은 2획으로 써요.',
    'shi5': '한국은 示(보일시) 부수를 5획으로, 중국 표준은 4획 礻로 써요.',
    'cheng': '한국 정자는 成을 7획(丁을 가로획·세로홈 두 획으로) 쓰고, 중국 표준은 6획으로 써요.',
    'zhe-dot': '한국 정자 者에는 점(丶)이 하나 더 있어요 — 한국 9획, 중국 표준 8획이에요.',
    'yin': '한국 정자는 廴(민엄호)를 3획으로 세요 — 중국 표준보다 1획 많아요.',
    'food9': '한국 사전은 밥식변(𩙿)을 9획으로 세요 — 중국 표준 飠는 8획이에요.',
    'lang': '한국 정자 郎은 良 7획 + 阝 3획으로 10획이에요 — 중국 표준은 8획이에요.',
    'jp': '한국 정자 사전 획수에 맞는 자형(해서체)으로 보여 줘요 — 중국 표준과 획수·자형이 달라요.',
}
TNAME = {'㇐': '가로획', '㇑': '세로획', '㇒': '왼쪽 삐침', '㇔': '점', '㇏': '오른쪽 파임(捺)', '㇕': '가로 꺾임',
         '㇆': '가로굽은갈고리', '㇇': '가로삐침', '㇁': '굽은갈고리', '㇙': '세로 올림', '㇟': '세로꺾어 굽은갈고리',
         '㇚': '세로갈고리', '㇋': '가로 꺾어 삐침', '㇜': '삐침 꺾임', '㇂': '사선 갈고리', '㇃': '눕은 갈고리(卧钩)',
         '㇄': '세로 꺾임', '㇀': '올림(提)', '㇈': '가로 꺾어 굽은갈고리', '㇓': '세로 삐침', '㇗': '세로 꺾임',
         '㇞': '가로세로 꺾임', '㇡': '가로 꺾은 세로꺾임', '㇖': '가로 꺾어 갈고리', '㇛': '삐침과 점', '': '획'}

def tseq(rec):
    return ''.join((st.get('t') or '·') for st in rec['strokes'])

def order_note(kr_t, cn_t, seq=None):
    k = None
    for i in range(min(len(kr_t), len(cn_t))):
        if kr_t[i] != cn_t[i]:
            k = i; break
    if k is None and seq:
        for i, j in enumerate(seq):
            if i != j: k = i; break
    if k is None: return '한국과 중국의 획 순서가 달라요.'
    a = TNAME.get(kr_t[k], '획'); b = TNAME.get(cn_t[k], '획')
    if a != b:
        return f"한국은 {k+1}번째에 '{a}', 중국은 같은 {k+1}번째에 '{b}' — 먼저 쓰는 획의 순서가 달라요."
    return f"{k+1}번째 획부터 순서가 달라요 — 같은 모양의 획을 한국과 중국이 다른 자리에 먼저 써요."

# ---------- v28 남은 12자 + 隣 ----------
_pool = v28chars.Pool(recs, HANJA)
V28 = v28chars.build(recs, HANJA, _pool)
print('v28 chars:', len(V28), {c: len(V28[c][0]) for c in V28})

# ---------- build all HANJA ----------
kr_data = {}       # char -> [S, M, C]  (차이가 있는 글자만)
info = {}          # char -> dict
stat = Counter()
report_rows = []
odd_residual = []
def v28_cn_len(c):
    k = ALIAS.get(c, c)
    if k not in DD: k = c
    return len(DD[k][0]) if k in DD else None

for h in HANJA:
    c = h['trad']
    if V28 and c in V28:
        S, M, C, T, meta = V28[c]
        _cn = v28_cn_len(c)
        kind = 'same' if c == '御' else 'glyph'
        note = v28chars.NOTES.get(c, '')
        if kind == 'same':
            info[c] = {'k': 'same', 'cn': _cn, 'kr': len(S), 'h': h['strokes'], 'note': note}
        else:
            kr_data[c] = [S, M, C if any(cl is not None for cl in C) else None]
            info[c] = {'k': kind, 'cn': _cn, 'kr': len(S), 'h': h['strokes'], 'note': note, 'v28': 1}
        stat['v28_' + kind] += 1
        report_rows.append({'c': c, 'h': h['strokes'], 'cn': _cn, 'kr': len(S), 'kind': kind, 'v28': 1})
        continue
    key = ALIAS.get(c, c)
    if key not in DD: key = c
    cnS, cnM = DD[key][0], DD[key][1]
    state = {'c': c, 'h': h['strokes'], 'cn': len(cnS)}
    # 1) same-as-cn 지정
    if c in SAME_CN:
        stat['same_designated'] += 1
        state.update(kr=len(cnS), kind='same'); report_rows.append(state); continue
    # 2) kr 구축
    built = build_kr(c, h)
    if built is None:
        # kr 자료 없음 → cn 대체(별칭) 또는 동일
        if c in ALIAS:
            stat['alias_nokr'] += 1
            sc = STROKE_CMP.get(c, {}) or {}
            state.update(kr=len(cnS), kind='alias', note=sc.get('note', ''))
            nt = sc.get('note', '')
            if len(cnS) != h['strokes']: nt = (nt + ' ' if nt else '') + f"한국 정자 {h['strokes']}획 · 애니메이션은 중국 자형 {len(cnS)}획이에요."
            info[c] = {'k': 'alias', 'cn': len(cnS), 'kr': len(cnS), 'h': h['strokes'], 'note': nt, 'warn': sc.get('warn', '')}
        else:
            stat['nodata_same'] += 1
            state.update(kr=len(cnS), kind='same')
        report_rows.append(state); continue
    S, M, C, T, notes = built
    krN = len(S)
    is_alias = c in ALIAS
    if is_alias:
        kind = 'glyph'
    elif krN != len(cnS):
        kind = 'glyph'
    else:
        asg = match_order(M, cnM)
        ident = asg == list(range(len(asg)))
        cnrec = recs.get((c, 'cn'))
        tdiff = bool(cnrec and len(cnrec['strokes']) == krN and tseq(cnrec) != ''.join(T))
        kind = 'order' if (not ident or tdiff) else 'same'
    # note
    note = ''
    if is_alias:
        note = (STROKE_CMP.get(c) or {}).get('note', '')
        if kind == 'glyph' and krN != h['strokes']:
            note = (note + ' ' if note else '') + f"한국 정자 사전 총획은 {h['strokes']}획 · 이 애니메이션은 {krN}획 자형이에요."
    if kind == 'glyph' and not is_alias:
        if c in SPEC_NOTE:
            note = SPEC_NOTE[c]
        else:
            fam = [n for n in notes if n in FAMILY_NOTE]
            parts = [FAMILY_NOTE[n] for n in fam[:2]]
            if not parts:
                if c in JP_FALLBACK or c in JP_CAO:
                    parts = [FAMILY_NOTE['jp']]
                else:
                    parts = [f"한국 정자 {h['strokes']}획 · 중국 표준 {len(cnS)}획으로 자형·획수가 달라요."]
            note = ' '.join(parts)
        if krN != h['strokes'] and c not in SPEC_NOTE:
            note = (note + ' ' if note else '') + f"사전 총획은 {h['strokes']}획이에요(이 애니메이션은 {krN}획 자형)."
    elif kind == 'order':
        cn_t = ''.join((st.get('t') or '·') for st in (recs[(c, 'cn')]['strokes'] if (c, 'cn') in recs and len(recs[(c, 'cn')]['strokes']) == krN else []))
        if cn_t:
            note = order_note(''.join(T), cn_t)
        else:
            note = '한국과 중국의 획 순서가 달라요 — 같은 자형인데 먼저 쓰는 획이 달라요.'
    if kind == 'same' and krN != h['strokes']:
        # 한국 사전 획수(h)만 다르고 한국·중국 애니메이션 자료가 같은 글자 → cn 1벌 + 사전 획수 안내
        kind = 'dict'
        note = SPEC_NOTE.get(c) or f"한국 정자 사전 총획은 {h['strokes']}획이에요. 획순 애니메이션은 {krN}획 자형으로 보여 줘요."
    if kind == 'same':
        # 같은 글자는 저장하지 않는다 (cn 1벌로 양쪽 재생)
        stat['same'] += 1
        state.update(kr=krN, kind='same'); report_rows.append(state); continue
    if kind == 'dict':
        info[c] = {'k': 'dict', 'cn': len(cnS), 'kr': krN, 'h': h['strokes'], 'note': note}
        stat['dict'] += 1
        state.update(kr=krN, kind='dict'); report_rows.append(state); continue
    # store kr data
    has_clip = any(cl is not None for cl in C)
    kr_data[c] = [S, M, C if has_clip else None]
    entry = {'k': kind, 'cn': len(cnS), 'kr': krN, 'h': h['strokes'], 'note': note, 'notes': notes}
    if is_alias:
        w = (STROKE_CMP.get(c) or {}).get('warn', '')
        entry['warn'] = '' if krN == h['strokes'] else w
    info[c] = entry
    stat[kind] += 1
    if krN != h['strokes']:
        odd_residual.append((c, h['strokes'], krN, kind))
    state.update(kr=krN, kind=kind, notes=notes)
    report_rows.append(state)

print('HANJA stats:', dict(stat))
print('kr_data entries:', len(kr_data), 'info entries:', len(info))
print('residual krN != h:', len(odd_residual), odd_residual)

# ---------- EXTRA 21 ----------
extra_res = []
for h in EXTRA:
    c = h['trad']
    if V28 and c in V28:
        S, M, C, T, meta = V28[c]
        _cn = v28_cn_len(c)
        kr_data[c] = [S, M, C if any(cl is not None for cl in C) else None]
        info[c] = {'k': 'glyph', 'cn': _cn, 'kr': len(S), 'h': h['strokes'], 'note': v28chars.NOTES.get(c, ''), 'extra': 1, 'v28': 1}
        extra_res.append({'c': c, 'h': h['strokes'], 'cn': _cn, 'kr': len(S), 'kind': 'glyph', 'v28': 1})
        continue
    key = ALIAS.get(c, c)
    if key not in DD: key = c
    cnS = DD[key][0] if key in DD else None
    built = build_kr(c, h)
    e = {'c': c, 'h': h['strokes'], 'cn': len(cnS) if cnS else None, 'kr': len(built[0]) if built else None}
    if built and cnS is not None:
        S, M, C, T, notes = built
        if len(S) != len(cnS) or match_order(M, DD[key][1]) != list(range(len(S))):
            kr_data[c] = [S, M, C if any(cl is not None for cl in C) else None]
            kind = 'glyph' if len(S) != len(cnS) else 'order'
            note = ''
            if c in ALIAS: note = (STROKE_CMP.get(c) or {}).get('note', '')
            elif kind == 'glyph':
                if c in SPEC_NOTE: note = SPEC_NOTE[c]
                else:
                    fam = [n for n in notes if n in FAMILY_NOTE]
                    note = FAMILY_NOTE[fam[0]] if fam else f"한국 정자 {h['strokes']}획 · 중국 표준 {len(cnS)}획으로 자형·획수가 달라요."
            else: note = '한국과 중국의 획 순서가 달라요.'
            info[c] = {'k': kind, 'cn': len(cnS), 'kr': len(S), 'h': h['strokes'], 'note': note, 'notes': notes, 'extra': 1}
            e['kind'] = kind
        else:
            e['kind'] = 'same'
        if c in ALIAS and c not in info:
            info[c] = {'k': 'alias', 'cn': len(cnS), 'kr': len(S), 'h': h['strokes'], 'note': (STROKE_CMP.get(c) or {}).get('note', ''), 'extra': 1}
            e['kind'] = 'alias'
    elif cnS is None:
        e['kind'] = 'no-cn'
        if c in ALIAS:
            sc = STROKE_CMP.get(c, {}) or {}
            info[c] = {'k': 'alias', 'cn': 0, 'kr': 0, 'h': h['strokes'], 'note': sc.get('note', ''), 'warn': sc.get('warn', ''), 'extra': 1}
    else:
        e['kind'] = 'kr-only'
        if c in ALIAS:
            sc = STROKE_CMP.get(c, {}) or {}
            nt = sc.get('note', '')
            if len(cnS) != h['strokes']: nt = (nt + ' ' if nt else '') + f"한국 정자 {h['strokes']}획 · 애니메이션은 중국 자형 {len(cnS)}획이에요."
            info[c] = {'k': 'alias', 'cn': len(cnS), 'kr': len(cnS), 'h': h['strokes'], 'note': nt, 'warn': sc.get('warn', ''), 'extra': 1}
    if c not in info and cnS is not None:
        info[c] = {'k': 'same', 'cn': len(cnS), 'kr': len(cnS), 'h': h['strokes'], 'note': '', 'extra': 1}
    extra_res.append(e)
print('EXTRA:', json.dumps(extra_res, ensure_ascii=False))

# ---------- write data-strokes-kr.js ----------
out = {'meta': {'v': 1, 'app': 'v28', 'built': '2026-12-18', 'source': 'hanzi-move (AnimCJK Kr/Ja/Zh 기반, Arphic PL) + 한국 정자 보정',
                'count': len(kr_data), 'h1800': sum(1 for r in report_rows if r.get('kr') == r['h'])},
       'd': {c: [v[0], v[1]] + ([v[2]] if v[2] else []) for c, v in kr_data.items()},
       'info': info}
raw = json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
gz = gzip.compress(raw, 9)
b64 = base64.b64encode(gz).decode('ascii')
js = ('/* 한자 획순 — 한국(kr) 자료 (오프라인 정적 파일, 외부 요청 없음)\n'
      '   출처: hanzi-move 공개 데이터(AnimCJK Kr/Ja/Zh 기반) · Arphic Public License (ARPHICPL.TXT)\n'
      '   · 중국(cn) 획순과 순서·자형·획수가 다른 글자만 담았다 — 같은 글자는 data-strokes.js(cn) 1벌을 양쪽에 쓴다\n'
      '   · 한국 정자 보정: 艹 4획 · 辶 점 두 개 4획 · 阝 3획 · 示 5획 · 成 7획 · 者(丶) 9획 · 廴 3획 · 밥식변 9획\n'
      '   · gzip+base64 (data-strokes.js 와 같은 형식) · 2026-12-18 · v28 */\n'
      'window.HJ_STROKES_KR_GZ="' + b64 + '";\n')
open(BASE + 'data-strokes-kr.js', 'w', encoding='utf-8').write(js)
print('wrote data-strokes-kr.js', len(js), 'bytes; raw json', len(raw), 'gz', len(gz), 'b64', len(b64))
info_js = ('/* 한자 획순 — 글자별 한국·중국 차이 안내(작은 표) — v27 · data-strokes-kr.js 와 함께 생성 */\n'
           'window.HJ_STROKE_INFO=' + json.dumps(info, ensure_ascii=False, separators=(',', ':')) + ';\n')
open(BASE + 'data-stroke-info.js', 'w', encoding='utf-8').write(info_js)
print('wrote data-stroke-info.js', len(info_js), 'bytes; entries', len(info))
json.dump({'meta': out['meta'], 'stat': dict(stat), 'rows': report_rows, 'residual': odd_residual,
           'extra': extra_res, 'v28': {c: {'n': len(V28[c][0]), 'h': next(h['strokes'] for h in HANJA + EXTRA if h['trad'] == c), 'by': V28[c][4].get('by')} for c in V28}},
          open('/workspace/work/happystudy/qa/hanja-v28/kr-build-report-v28.json', 'w', encoding='utf-8'), ensure_ascii=False)
