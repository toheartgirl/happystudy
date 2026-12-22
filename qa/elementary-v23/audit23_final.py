#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v23 — 최종 데이터 감사 요약 (audit23_dump.json · drill_dump.json 기준)"""
import json, re, collections, pathlib

HERE = pathlib.Path(__file__).resolve().parent
D = json.loads((HERE / 'audit23_dump.json').read_text(encoding='utf-8'))
BANK = D['bank']; MATH = D['math']; DRILL = json.loads((HERE / 'drill_dump.json').read_text(encoding='utf-8'))

def norm(s): return re.sub(r'\s+', ' ', str(s or '')).strip()

out = {'bank': {}, 'math': {}, 'drill': {}}
bad = collections.defaultdict(list)

for q in BANK:
    qid = q['id']; t = q['q']; ch = [str(c) for c in q['ch']]; ex = q['ex']
    if not t or not ex: bad['missing'].append(qid)
    if len(ch) < 3: bad['choices_le2'].append(qid)
    if len(set(ch)) != len(ch): bad['dup_choice'].append(qid)
    if not isinstance(q['ans'], int) or not (0 <= q['ans'] < len(ch)): bad['ans_bad'].append(qid)
    if not q.get('tip'): bad['tip_missing'].append(qid)
    if len(ex) < 20: bad['ex_lt20'].append(qid)
    blob = t + ' ' + ' '.join(ch) + ' ' + ex
    for tok in ('undefined', 'NaN', 'null'):
        if tok in blob: bad['token_' + tok].append(qid)
    if '‘‘' in blob or '’’' in blob: bad['nested_quote'].append(qid)

# x18 전용: 유형별 풀이 힌트 100% · 해설 길이
X18 = [q for q in BANK if q['id'].startswith('x18-')]
hint_need = ['낱말과 그 뜻을 한 짝으로 기억해 두면', '낱말의 뜻을 먼저 떠올린 뒤', '낱말과 뜻을 하나씩 맞춰 보면', '낱말과 뜻을 짝지어 기억해 두면']
hint_ok = 0
for q in X18:
    if any(h in q['ex'] for h in hint_need): hint_ok += 1
x18_len = [len(q['ex']) for q in X18]

# 숫자·따옴표 조사 오류 잔여 검사 (v23 수정식과 같은 규칙)
VOWEL = {'2','4','5','9'}; RIEUL = {'1','7','8'}
def wrong_digit(d, kind):
    if kind in ('이에요','은','이','을','과','으로'): return d in VOWEL or (kind == '으로' and d in RIEUL)
    if kind in ('예요','는','가','를','와','로'): return d not in VOWEL and d not in RIEUL
CH = [('이에요', r'(\d+)이에요'), ('예요', r'(\d+)예요'), ('은', r'(\d+)은'), ('는', r'(\d+)는'),
      ('이', r'(\d+)이(?=[\s,.)]|$)'), ('가', r'(\d+)가(?=[\s,.)]|$)'), ('을', r'(\d+)을'), ('를', r'(\d+)를'),
      ('과', r'(\d+)과'), ('와', r'(\d+)와'), ('으로', r'(\d+)으로'), ('로', r'(\d+)로')]
def josa_err(texts):
    n = 0
    for t in texts:
        for kind, p in CH:
            for m in re.finditer(p, t):
                a, b = m.span()
                if (a > 0 and t[a-1] == '/') or (b < len(t) and t[b] == '/'): continue
                if wrong_digit(m.group(1)[-1], kind): n += 1
    return n
def josa_err_quote(texts):
    n = 0
    def fin(ch):
        c = ord(ch)
        if c < 0xAC00 or c > 0xD7A3: return None
        return (c - 0xAC00) % 28
    for t in texts:
        for j, req in [('이에요','c'),('예요','v'),('은','c'),('는','v'),('을','c'),('를','v'),('과','c'),('와','v')]:
            for m in re.finditer(r"([‘'\"“])([^’'\"”]{1,40})([’'\"”])\s?" + j, t):
                w = m.group(2)
                f = fin(w[-1]) if w else None
                if f is None: continue
                c = 'v' if f == 0 else 'c'
                if c != req: n += 1
    return n

out['bank'] = {
    'total': len(BANK), 'x18': len(X18),
    'problems': {k: len(v) for k, v in bad.items()},
    'x18_hint_ok': hint_ok, 'x18_ex_min': min(x18_len), 'x18_ex_med': sorted(x18_len)[len(x18_len)//2],
    'josa_digit_err': josa_err([q['q'] + ' ' + ' '.join(q['ch']) + ' ' + q['ex'] for q in BANK]),
    'josa_quote_err': josa_err_quote([q['q'] + ' ' + q['ex'] for q in BANK]),
    'tip_cover': sum(1 for q in BANK if q.get('tip')),
}
print('BANK', json.dumps(out['bank'], ensure_ascii=False))
if bad: print('  sample bad:', {k: v[:5] for k, v in bad.items()})

# --- MATH generator samples ---
m_bad = collections.defaultdict(list); m_ex = []; m_n = 0
for uid, arr in MATH.items():
    for it in arr:
        if 'err' in it: m_bad['err'].append(uid); continue
        m_n += 1
        ex = norm(it.get('ex', '')); m_ex.append(len(ex))
        if not ex: m_bad['ex_empty'].append(uid)
        ch = [str(c) for c in it.get('ch', [])]
        if ch:
            if len(ch) < 2: m_bad['choices_lt2'].append(uid)
            if len(set(ch)) != len(ch): m_bad['dup_choice'].append(uid + ':' + '|'.join(ch))
        if it.get('ans') is None: m_bad['ans_none'].append(uid)
        blob = it['q'] + ' ' + ' '.join(ch) + ' ' + it['ex']
        for tok in ('undefined', 'NaN', 'null'):
            if tok in blob: m_bad['token_' + tok].append(uid)
m_texts = [it['q'] + ' ' + ' '.join(it['ch']) + ' ' + it['ex'] for arr in MATH.values() for it in arr if 'err' not in it]
out['math'] = {'sampled': m_n, 'units': len(MATH), 'problems': {k: len(v) for k, v in m_bad.items()},
               'ex_min': min(m_ex), 'ex_med': sorted(m_ex)[len(m_ex)//2],
               'josa_digit_err': josa_err(m_texts), 'josa_quote_err': josa_err_quote(m_texts)}
print('MATH', json.dumps(out['math'], ensure_ascii=False))
if m_bad: print('  sample bad:', {k: v[:4] for k, v in m_bad.items()})

# --- DRILL (X20DRILL.sheet 71단원 × 20) ---
d_bad = collections.defaultdict(list); d_texts = []; d_n = 0
for u, items in DRILL.items():
    for it in items:
        d_n += 1
        ch = it.get('ch') or []
        if isinstance(ch, str): ch = [ch]
        if not it.get('q') and it.get('k') == 't': d_bad['q_empty'].append(u)
        if it.get('k') == 't' and ch and len(set(ch)) != len(ch): d_bad['dup_choice'].append(u)
        if '을(를)' in json.dumps(it, ensure_ascii=False): d_bad['placeholder'].append(u)
        d_texts.append(str(it.get('q','')) + ' ' + ' '.join(str(x) for x in ch) + ' ' + str(it.get('ex','')))
out['drill'] = {'items': d_n, 'units': len(DRILL), 'problems': {k: len(v) for k, v in d_bad.items()},
                'josa_digit_err': josa_err(d_texts)}
print('DRILL', json.dumps(out['drill'], ensure_ascii=False))
if d_bad: print('  sample bad:', {k: v[:4] for k, v in d_bad.items()})

(HERE / 'audit23_final.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('saved audit23_final.json')
