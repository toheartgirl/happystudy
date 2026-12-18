#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MK-01: 중학 국어 문항 은행의 정답 위치 재분배.

- 1,000문항의 보기 순서를 정답이 ①~④(또는 ①~⑤)에 고르게 퍼지도록 결정적으로 섞는다.
- 정답 위치를 옮길 때 보기 두 개를 맞바꾸고, a 값과 why/note 안의 원문자(①②③④⑤)와
  뒤따르는 조사(은/는, 이/가)를 새 위치에 맞게 함께 바꾼다.
- 이전 버전(v25)에서 저장된 이어풀기 답안을 새 보기 순서로 옮길 수 있도록
  LEGACY_OPT_A 맵(바뀐 문항만)을 만들어 준다.
"""
import json, random, re, sys
from collections import defaultdict, Counter

SRC = sys.argv[1] if len(sys.argv) > 1 else '/workspace/work/happystudy/middle-korean/index.html'
META = '/workspace/work/qa-mk6/questions-v25-groups.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/workspace/work/qa-mk6/candidate-v26.html'
OUT_META = sys.argv[3] if len(sys.argv) > 3 else '/workspace/work/qa-mk6/mk01-migration.json'

LETTERS = '①②③④⑤'
SEED = 20261219

html = open(SRC, encoding='utf-8').read()


def scan_obj(s, i):
    """i의 '{'부터 짝이 맞는 '}'까지 (문자열 무시)."""
    depth = 0
    j = i
    q = None
    while j < len(s):
        c = s[j]
        if q:
            if c == '\\':
                j += 2
                continue
            if c == q:
                q = None
        else:
            if c in "'\"`":
                q = c
            elif c in '{[':
                depth += 1
            elif c in '}]':
                depth -= 1
                if depth == 0:
                    return j + 1
        j += 1
    raise ValueError('unterminated object at %d' % i)


def scan_bracket(s, i):
    """i의 '['부터 짝이 맞는 ']'까지."""
    depth = 0
    j = i
    q = None
    while j < len(s):
        c = s[j]
        if q:
            if c == '\\':
                j += 2
                continue
            if c == q:
                q = None
        else:
            if c in "'\"`":
                q = c
            elif c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0:
                    return j + 1
        j += 1
    raise ValueError('unterminated array at %d' % i)


def scan_string(s, i):
    """i의 따옴표부터 닫는 따옴표까지."""
    q = s[i]
    j = i + 1
    while j < len(s):
        if s[j] == '\\':
            j += 2
            continue
        if s[j] == q:
            return j + 1
        j += 1
    raise ValueError('unterminated string at %d' % i)


def split_top(s, pieces_start, pieces_end):
    """배열 안을 쉼표로 나눠 원문 조각(쉼표 제외) 리스트로. 문자열/중첩 무시."""
    parts = []
    start = pieces_start
    j = pieces_start
    while j < pieces_end:
        c = s[j]
        if c in "'\"`":
            j = scan_string(s, j)
            continue
        if c == ',':
            parts.append(s[start:j])
            start = j + 1
        j += 1
    parts.append(s[start:pieces_end])
    return parts


def top_fields(blk):
    """질문 객체 최상위 필드 이름 -> (값 시작, 값 끝) 위치."""
    fields = {}
    n = len(blk)
    i = 1
    while i < n - 1:
        # skip whitespace / commas
        while i < n - 1 and blk[i] in ' \t\r\n,':
            i += 1
        if i >= n - 1:
            break
        m = re.match(r"[A-Za-z_$][A-Za-z0-9_$]*", blk[i:])
        if not m:
            raise ValueError('key parse fail at %d: %r' % (i, blk[i:i + 40]))
        key = m.group(0)
        i += len(key)
        while i < n and blk[i] in ' \t\r\n':
            i += 1
        if blk[i] != ':':
            raise ValueError('colon expected at %d' % i)
        i += 1
        while i < n and blk[i] in ' \t\r\n':
            i += 1
        vs = i
        c = blk[i]
        if c in "'\"":
            ve = scan_string(blk, i)
        elif c in '[{':
            ve = scan_obj(blk, i) if c == '{' else scan_bracket(blk, i)
        else:
            # 숫자/식별자
            j = i
            while j < n - 1 and blk[j] not in ',}':
                j += 1
            ve = j
        fields[key] = (vs, ve)
        i = ve
    return fields


def unquote(raw):
    raw = raw.strip()
    q = raw[0]
    assert raw[-1] == q, raw[:40]
    return raw[1:-1], q


# ---------- 1. 질문 블록 찾기 ----------
qstarts = [m.start() for m in re.finditer(r"\{id:'[A-Za-z0-9_-]+',\s*tag:", html)]
print('question blocks:', len(qstarts))
meta_list = json.load(open(META, encoding='utf-8'))
meta = {m['id']: m for m in meta_list}

blocks = []  # (id, start, end, fields, olda, choices_parts, why_raw, note_raw)
for st in qstarts:
    en = scan_obj(html, st)
    blk = html[st:en]
    qid = re.match(r"\{id:'([A-Za-z0-9_-]+)'", blk).group(1)
    f = top_fields(blk)
    for need in ('choices', 'a', 'why', 'note'):
        assert need in f, (qid, need, sorted(f.keys()))
    cs, ce = f['choices']
    assert blk[cs] == '['
    inner_s, inner_e = cs + 1, ce - 1
    parts = split_top(blk, inner_s, inner_e)
    parts = [p for p in parts]  # keep raw
    assert len(parts) in (4, 5), (qid, len(parts))
    # verify with meta
    assert qid in meta, qid
    assert meta[qid]['len'] == len(parts), (qid, meta[qid]['len'], len(parts))
    olda = int(blk[f['a'][0]:f['a'][1]].strip())
    assert olda == meta[qid]['a'], (qid, olda, meta[qid]['a'])
    blocks.append(dict(id=qid, st=st, en=en, blk=blk, fields=f, olda=olda, parts=parts))

assert len(blocks) == 1000
assert len(set(b['id'] for b in blocks)) == 1000

# ---------- 2. 새 정답 위치 배정 ----------
rng = random.Random(SEED)
newpos = {}

# reading/literature: 지문 묶음 안에서 고르게 (묶음 안 균형 + 학년·영역 전체 누적 균형)
for area in ('reading', 'literature'):
    for grade in sorted(set(meta_list[i]['grade'] for i in range(len(meta_list)))):
        for ln in (4, 5):
            # 그 (학년, 영역, 보기 수)에 속한 묶음별 문항 id
            gmap = defaultdict(list)
            for b in blocks:
                m = meta[b['id']]
                if m['area'] == area and m['grade'] == grade and m['len'] == ln:
                    gmap[m['group']].append(b['id'])
            if not gmap:
                continue
            gkeys = list(gmap.keys())
            rng.shuffle(gkeys)
            pointer = rng.randrange(ln)
            for gk in gkeys:
                ids = gmap[gk]
                ids = sorted(ids, key=lambda x: meta[x]['qi'])
                for k, qid in enumerate(ids):
                    newpos[qid] = (pointer + k) % ln
                pointer = (pointer + len(ids)) % ln

# vocab/grammar: 영역 문항 풀 전체에서 고르게
for area in ('vocab', 'grammar'):
    for grade in sorted(set(meta_list[i]['grade'] for i in range(len(meta_list)))):
        for ln in (4, 5):
            ids = [b['id'] for b in blocks if meta[b['id']]['area'] == area and meta[b['id']]['grade'] == grade and meta[b['id']]['len'] == ln]
            if not ids:
                continue
            rng.shuffle(ids)
            start = rng.randrange(ln)
            for k, qid in enumerate(ids):
                newpos[qid] = (start + k) % ln

assert len(newpos) == 1000, len(newpos)


def remap_text(txt, olda, p, ln):
    def rep(m):
        ch = m.group(0)
        idx = LETTERS.index(ch)
        if idx == olda:
            ni = p
        elif idx == p:
            ni = olda
        else:
            ni = idx
        return LETTERS[ni]
    out = re.sub('[①②③④⑤]', rep, txt)

    def fixpart(m):
        ch, part = m.group(1), m.group(2)
        i = LETTERS.index(ch)
        if part in '은는':
            return ch + ('은' if i in (0, 2) else '는')
        if part in '이가':
            return ch + ('이' if i in (0, 2) else '가')
        return m.group(0)
    out = re.sub('([①②③④⑤])(은|는|이|가)', fixpart, out)
    return out


# ---------- 3. 본문 치환 ----------
edits = []  # (start, end, newtext)
legacy = {}
changed = 0
expl_changed = 0
for b in blocks:
    qid = b['id']
    olda, p, ln = b['olda'], newpos[qid], len(b['parts'])
    blk = b['blk']
    st = b['st']
    # choices
    if p != olda:
        parts = list(b['parts'])
        parts[olda], parts[p] = parts[p], parts[olda]
        cs, ce = b['fields']['choices']
        newinner = ','.join(parts)
        edits.append((st + cs + 1, st + ce - 1, newinner))
        # a 값
        as_, ae = b['fields']['a']
        edits.append((st + as_, st + ae, str(p)))
        legacy[qid] = olda
        changed += 1
    # why / note 원문자 재매핑
    for key in ('why', 'note'):
        vs, ve = b['fields'][key]
        raw = blk[vs:ve]
        inner, q = unquote(raw)
        if re.search('[①②③④⑤]', inner):
            newinner = remap_text(inner, olda, p, ln)
            if newinner != inner:
                edits.append((st + vs, st + ve, q + newinner + q))
                expl_changed += 1

edits.sort()
newhtml = []
cur = 0
for s, e, txt in edits:
    assert s >= cur, (s, cur)
    newhtml.append(html[cur:s])
    newhtml.append(txt)
    cur = e
newhtml.append(html[cur:])
newhtml = ''.join(newhtml)

open(OUT, 'w', encoding='utf-8').write(newhtml)

# ---------- 4. 검증 ----------
# 4-1. 다시 파싱해 보기 개수/문항 id/정답 텍스트 보존 확인
def parse_all(src):
    out = {}
    for m in re.finditer(r"\{id:'([A-Za-z0-9_-]+)',\s*tag:", src):
        st = m.start()
        en = scan_obj(src, st)
        blk = src[st:en]
        qid = m.group(1)
        f = top_fields(blk)
        cs, ce = f['choices']
        parts = [p.strip() for p in split_top(blk, cs + 1, ce - 1)]
        a = int(blk[f['a'][0]:f['a'][1]].strip())
        why, _ = unquote(blk[f['why'][0]:f['why'][1]])
        note, _ = unquote(blk[f['note'][0]:f['note'][1]])
        out[qid] = dict(parts=parts, a=a, why=why, note=note)
    return out

old_p = parse_all(html)
new_p = parse_all(newhtml)
assert set(old_p) == set(new_p) and len(new_p) == 1000
bad = 0
for qid, o in old_p.items():
    n = new_p[qid]
    # 같은 보기 집합
    if sorted(o['parts']) != sorted(n['parts']):
        bad += 1
        print('choices differ', qid)
    # 정답 텍스트 보존
    if o['parts'][o['a']] != n['parts'][n['a']]:
        bad += 1
        print('answer text moved wrong', qid)
    if n['a'] != newpos[qid]:
        bad += 1
        print('newpos mismatch', qid)
assert bad == 0, bad

# 4-2. 해설 원문자가 가리키는 보기 뜻 보존 확인 (old letter idx -> new letter idx)
bad_expl = 0
for qid, o in old_p.items():
    olda, p = old_p[qid]['a'], new_p[qid]['a']
    def exp_map(idx):
        return p if idx == olda else (olda if idx == p else idx)
    for key in ('why', 'note'):
        oldtxt, newtxt = o[key], new_p[qid][key]
        old_letters = re.findall('[①②③④⑤]', oldtxt)
        new_letters = re.findall('[①②③④⑤]', newtxt)
        if len(old_letters) != len(new_letters):
            bad_expl += 1
            print('letter count differs', qid, key)
            continue
        for ol, nl in zip(old_letters, new_letters):
            oi = LETTERS.index(ol)
            ni = LETTERS.index(nl)
            if oi >= len(o['parts']):
                continue
            # old option at oi == new option at ni
            if o['parts'][oi] != new_p[qid]['parts'][ni]:
                bad_expl += 1
                print('explanation letter wrong', qid, key, ol, '->', nl)
                break
assert bad_expl == 0, bad_expl

# 4-3. 정답 위치 분포
dist_old = Counter(o['a'] for o in old_p.values())
dist_new = Counter(n['a'] for n in new_p.values())
print('changed questions:', changed, 'explanation remaps:', expl_changed, 'legacy entries:', len(legacy))
print('old a dist:', dict(sorted(dist_old.items())))
print('new a dist:', dict(sorted(dist_new.items())))
bygrade = defaultdict(Counter)
byga = defaultdict(Counter)
for qid, n in new_p.items():
    bygrade[meta[qid]['grade']][n['a']] += 1
    byga[(meta[qid]['grade'], meta[qid]['area'])][n['a']] += 1
for g in sorted(bygrade):
    print(' ', g, dict(sorted(bygrade[g].items())))
for k in sorted(byga):
    print('   ', k, dict(sorted(byga[k].items())))

# 4-4. legacy 맵 JS 문자열
legacy_js = '{' + ','.join("%s:%d" % (json.dumps(k), v) for k, v in legacy.items()) + '}'
json.dump(dict(seed=SEED, changed=changed, newpos=newpos, legacy=legacy), open(OUT_META, 'w'), ensure_ascii=False)
open('/workspace/work/qa-mk6/legacy-opt-a.js', 'w', encoding='utf-8').write(legacy_js)
print('legacy js bytes:', len(legacy_js))
print('WROTE', OUT)
