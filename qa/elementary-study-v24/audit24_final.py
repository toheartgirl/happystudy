#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v24 감사 — 잔여 조사·해설·구조 문제 탐색"""
import json, re, collections, pathlib, html

HERE = pathlib.Path(__file__).resolve().parent
D = json.loads((HERE / 'audit24_dump.json').read_text(encoding='utf-8'))
BANK = D['bank']; MATH = D['math']; MC = D['mc']; HC = D['hc']; DRILL = D['drill']

def norm(s): return re.sub(r'\s+', ' ', str(s or '')).strip()
def strip(h): return norm(html.unescape(re.sub(r'<[^>]+>', ' ', str(h or ''))))

VOWEL = {'2','4','5','9'}; RIEUL = {'1','7','8'}
def wrong_digit(d, kind):
    if kind in ('이에요','은','이','을','과','으로'): return d in VOWEL or (kind == '으로' and d in RIEUL)
    if kind in ('예요','는','가','를','와','로'): return d not in VOWEL and d not in RIEUL
CH = [('이에요', r'(\d+)이에요'), ('예요', r'(\d+)예요'), ('은', r'(\d+)은'), ('는', r'(\d+)는'),
      ('이', r'(\d+)이(?=[\s,.)]|$)'), ('가', r'(\d+)가(?=[\s,.)]|$)'), ('을', r'(\d+)을'), ('를', r'(\d+)를'),
      ('과', r'(\d+)과'), ('와', r'(\d+)와'), ('으로', r'(\d+)으로'), ('로', r'(\d+)로')]
def josa_err(texts):
    hits = []
    for t in texts:
        for kind, p in CH:
            for m in re.finditer(p, t):
                a, b = m.span()
                if (a > 0 and t[a-1] == '/') or (b < len(t) and t[b] == '/'): continue
                if wrong_digit(m.group(1)[-1], kind): hits.append((m.group(0), t[max(0,a-25):b+15]))
    return hits

out = {}
# --- BANK ---
btexts = [q['q'] + ' ' + ' '.join(q['ch']) + ' ' + q['ex'] + ' ' + q.get('tip','') for q in BANK]
h = josa_err(btexts)
out['bank_josa_digit'] = len(h)
print('BANK josa digit errors', len(h), h[:8])

# explanation length + template distribution
exl = [len(q['ex']) for q in BANK]
print('BANK ex min/med/max', min(exl), sorted(exl)[len(exl)//2], max(exl))
# shortest explanations
short = sorted(BANK, key=lambda q: len(q['ex']))[:15]
for q in short: print('  short', q['id'], len(q['ex']), '|', q['q'][:50], '|', q['ex'][:90])

# does explanation contain the correct choice text?
miss_ans = [q for q in BANK if q['ans'] is not None and 0 <= q['ans'] < len(q['ch']) and q['ch'][q['ans']] and q['ch'][q['ans']] not in q['ex'] and len(q['ch'][q['ans']]) >= 2]
print('BANK ex not mentioning answer', len(miss_ans), '/', len(BANK))
for q in miss_ans[:10]: print('  ', q['id'], '| ans:', q['ch'][q['ans']], '|', q['ex'][:100])

# duplicates questions
seen = collections.defaultdict(list)
for q in BANK: seen[norm(q['q'])].append(q['id'])
dup = {k:v for k,v in seen.items() if len(v)>1}
print('BANK duplicate question stems', len(dup))
for k,v in list(dup.items())[:8]: print('  dup', v, k[:70])

# --- MATH ---
for name, arr in [('MATH', MATH), ('DRILL', DRILL)]:
    texts = []; prob = collections.defaultdict(list); n = 0; exs = []
    for uid, items in arr.items():
        for it in items:
            if 'err' in it: prob['err'].append(uid + ':' + it['err']); continue
            n += 1
            if name == 'MATH':
                ch = [str(c) for c in it['ch']]
                t = (it['q'] + ' ' + ' '.join(ch) + ' ' + it['ex'])
                if not it['ex']: prob['ex_empty'].append(uid)
                if ch:
                    if len(set(ch)) != len(ch): prob['dup_ch'].append(uid + ':' + '|'.join(ch))
                    if not (isinstance(it['ans'], int) and 0 <= it['ans'] < len(ch)): prob['ans_bad'].append(uid)
                    elif ch[it['ans']] and len(ch[it['ans']])>=1 and ch[it['ans']] not in it['ex']: prob['ex_no_ans'].append(uid + ':' + str(ch[it['ans']]) + '|' + it['ex'][:60])
                exs.append(len(it['ex']))
            else:
                t = (str(it.get('q','')) + ' ' + str(it.get('x','')) + ' ' + str(it.get('ex','')) + ' ' + ' '.join(it['ch']) if isinstance(it.get('ch'), list) else str(it.get('q','')) + ' ' + str(it.get('ex','')) + ' ' + str(it.get('ch') or ''))
                if it.get('k') == 't' and isinstance(it.get('ch'), list) and len(set(it['ch'])) != len(it['ch']): prob['dup_ch'].append(uid + ':' + '|'.join(it['ch']))
                if it.get('k') == 't' and isinstance(it.get('ch'), list) and it.get('ans') not in it['ch']: prob['ans_not_in_ch'].append(uid + ':' + str(it.get('ans')) + '|' + '|'.join(it['ch']))
                if '을(를)' in t: prob['placeholder'].append(uid)
                exs.append(len(str(it.get('ex',''))))
            texts.append(t)
    hh = josa_err(texts)
    print(name, 'n', n, 'problems', {k: len(v) for k, v in prob.items()}, 'josa', len(hh), 'ex min/med', min(exs) if exs else 0, sorted(exs)[len(exs)//2] if exs else 0)
    for k, v in prob.items(): print('   ', k, v[:4])
    for x in hh[:6]: print('    josa', x)

# --- MC lessons (text fields) ---
mct = []; mcs = []
for uid, c in MC.items():
    for i, s in enumerate(c['steps']):
        txt = ' '.join([s['t'], s['hero'], s['tip']] + [' '.join(l) for l in s['lines']] + ([s['ask']['q']] + s['ask']['opts'] + [s['ask']['ok']] if s['ask'] else []))
        txt = strip(txt)
        mct.append(txt); mcs.append((uid, i, len(txt)))
        svg_txt = ' '.join(re.findall(r'>([^<>]+)<', s['svg']))
        if 'undefined' in txt or 'NaN' in txt or 'undefined' in svg_txt or 'NaN' in svg_txt: print('  MC nan', uid, i)
hh = josa_err(mct)
print('MC steps', len(mct), 'josa', len(hh))
for x in hh[:20]: print('  mc josa', x)
print('MC shortest steps', sorted(mcs, key=lambda x: x[2])[:10])

# --- HC ---
hct = []
for k, h in HC.items():
    for i, s in enumerate(h['st']):
        hct.append(strip(s['t'] + ' ' + s['s'] + ' ' + s['ex'] + ' ' + s['tip']))
hh = josa_err(hct)
print('HC steps', len(hct), 'josa', len(hh))
for x in hh[:20]: print('  hc josa', x)
