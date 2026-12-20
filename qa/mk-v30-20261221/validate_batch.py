# -*- coding: utf-8 -*-
import json, sys, re, glob
from pathlib import Path
ROOT = Path('/workspace/work/happystudy/qa/mk-v30-20261221')
L = '①②③④⑤'
full = json.loads((ROOT/'full_v29.json').read_text(encoding='utf-8'))
Q = {}
for ar in full['areas']:
    for g in ar['groups']:
        for q in g['questions']: Q[q['id']] = q

def parse_batch(path):
    out = {}
    for ln, line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        s = line.strip()
        if not s or s.startswith('#'): continue
        m = re.match(r'^([A-Za-z0-9]+)\|([WN])\|(.*)$', s)
        if not m:
            print(f'  !! bad line {ln}: {s[:60]}'); continue
        qid, kind, txt = m.groups()
        out.setdefault(qid, {})[kind] = txt.strip()
    return out

def check_batch(path):
    b = parse_batch(path)
    errs = []; warns = []
    ids = set(b.keys())
    for qid, r in b.items():
        if qid not in Q: errs.append(f'{qid}: unknown id'); continue
        q = Q[qid]; n = len(q['choices']); a = q['a']
        need = [L[i] for i in range(n) if i != a]
        note = r.get('N', q['note']); why = r.get('W', q['why'])
        if 'N' not in r and 'W' not in r: errs.append(f'{qid}: no N/W')
        if 'N' in r:
            miss = [c for c in need if c not in note]
            if miss: errs.append(f'{qid}: note missing {miss} | {note[:90]}')
            if len(note) < 45: errs.append(f'{qid}: note too short ({len(note)}) {note}')
            if any(ch in note for ch in '<>|'): errs.append(f'{qid}: forbidden char in note: {note[:60]}')
            if note.count(L[a]) > 0:
                # correct letter mentioned in note: only allow when not used as wrong-subject; flag
                for mm in re.finditer(re.escape(L[a]) + r'(은|는|의|도|처럼|과|와|가|이)', note):
                    warns.append(f'{qid}: correct {L[a]} used as subject in note: ...{note[max(0,mm.start()-20):mm.end()+20]}')
        if 'W' in r:
            if len(why) < 40: errs.append(f'{qid}: why too short ({len(why)}) {why}')
            if any(ch in why for ch in '<>|'): errs.append(f'{qid}: forbidden char in why: {why[:60]}')
            if any(c in why for c in L): warns.append(f'{qid}: why mentions option numbers: {why[:80]}')
        if len(note) > 420: warns.append(f'{qid}: note long {len(note)}')
    return b, errs, warns

if __name__ == '__main__':
    allids = set(); allout = {}
    for p in sys.argv[1:]:
        b, errs, warns = check_batch(p)
        print(f'== {Path(p).name}: {len(b)} records, {len(errs)} errors, {len(warns)} warns')
        for e in errs[:40]: print('  ERR', e)
        for w in warns[:15]: print('  warn', w)
        ids = set(b.keys())
        allids |= ids
        for k,v in b.items(): allout.setdefault(k,{}).update(v)
    if len(sys.argv) == 1:
        pass
