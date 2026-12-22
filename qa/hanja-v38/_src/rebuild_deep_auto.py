#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v38 — data-deep.js 자동(1,500자) 자원 풀이(o)·연상 팁(t) 재구성 + 글자 구성(c) 정리.

배경(감사 결과)
 - 기존 자동 풀이는 cjkvi-ids 분해 글자 가운데 소리와 맞지 않는 부품을 '소리를 빌려온 X'라고 단정해
   아이에게 틀린 어원을 가르치는 경우가 354건 있었다. (加: '소리를 빌려온 口(입 구)' 등)
 - '⑤(다섯째 하늘 천간)' 같은 분해 표기 오류 36자가 글자 구성에 남아 있었다.
 - '더 나눌 수 없는 기본 글자' 같은 빈약한 문구, 삐침 丿/丨을 소리 부분으로 단정한 경우 등 부실 풀이 다수.

원칙
 - 사람이 쓴 8~6급 300자(cur=1, wd 포함)는 그대로 둔다.
 - 1,500자는 다음만 말한다.
   1) 정말로 음이 같은 부품이 있을 때만 '소리를 빌려온'이라고 쓴다(정확 일치만).
   2) 그 밖에는 '부수 X(훈 음)에 Y가 더해진 형성자'처럼 사실만 말하고,
      부수의 뜻(radicalKo 앞부분)으로 뜻을 짐작하게 한다.
   3) 상형·지사·회의는 육서 갈래에 맞는 문장을 쓴다.
 - 연상 팁(t)은 글자 자체(trad)와 부수·부품을 눈으로 익히게 하는 문장으로 다시 쓴다.
"""
import json, re, sys, pathlib

ROOT = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
HANJA = ROOT / 'data-hanja.js'
DEEP = ROOT / 'data-deep.js'
REST = ROOT / 'data-rest.js'
RAD_VARIANT = {'艸': '艹', '水': '氵', '人': '亻', '心': '忄', '手': '扌', '糸': '糹', '辵': '辶',
               '犬': '犭', '食': '飠', '网': '罒', '示': '礻', '衣': '衤', '刀': '刂', '火': '灬',
               '肉': '月', '玉': '王', '竹': '⺮', '言': '讠', '阜': '阝', '邑': '阝', '金': '钅'}

CIRC = set('①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳')
IDS_OPS = set('⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻')


def load(fn):
    s = open(fn, encoding='utf-8').read()
    i = s.index('=') + 1
    j = s.rindex(';') if s.rstrip().endswith(';') else len(s)
    return json.loads(s[i:j].strip())


def hun_clean(hun):
    return re.sub(r'\[[^\]]*\]|\([^)]*\)', '', str(hun or '')).strip() or str(hun or '').strip()


def batchim(ch):
    code = ord(ch) - 0xAC00
    if not (0 <= code < 11172):
        return False
    return (code % 28) != 0


def josa(word, a, b):
    """a: 받침 있을 때, b: 받침 없을 때"""
    return a if batchim(word[-1]) else b


def clean_parts(c):
    """(부품 목록, 정리 중 분해 표기 오류를 버렸는지) 반환"""
    out = []
    dropped = False
    for p in str(c or '').split(' + '):
        p = p.strip()
        if not p:
            continue
        if any(ch in CIRC for ch in p) or any(ch in IDS_OPS for ch in p) or '?' in p:
            dropped = True
            continue
        if len(p) > 24:
            dropped = True
            continue
        m = re.match(r'^(.+?)\((.+)\)$', p)
        if m:
            glyph = m.group(1).strip()
            inner = m.group(2).strip()
            parts = inner.rsplit(' ', 1)
            if len(parts) == 2:
                out.append({'g': glyph, 'hun': parts[0].strip(), 'eum': parts[1].strip(), 'raw': p})
            else:
                out.append({'g': glyph, 'hun': '', 'eum': inner, 'raw': p})
        else:
            out.append({'g': p, 'hun': '', 'eum': '', 'raw': p})
    return out, dropped


def fmt_part(p):
    if p['hun'] and p['eum']:
        return p['g'] + '(' + hun_clean(p['hun']) + ' ' + p['eum'] + ')'
    return p['g']


def find_rad(parts, h):
    """글자 구성에서 부수 부품 찾기 — 부수 글자와 흔한 변형(艹·氵·亻·忄·扌·糹·辶·犭·飠·罒·礻·衤·刂·灬)을 모두 본다"""
    rad = h['radical']
    vg = RAD_VARIANT.get(rad, '')
    for p in parts:
        if p['g'] == rad or (vg and p['g'] == vg):
            return p
    return None


def radical_info(h, parts, by_trad, rads):
    """부수 표기(disp)·뜻(meaning)·음(eum) — radicalKo가 '물수'처럼 훈+음인지 '갓머리'처럼 이름인지 가른다.
       우선순위: 부수 도감(RADS, 45개 — 뜻이 정리됨) → 글자 구성(c)의 부수 부품 → 1,800자 데이터 → radicalKo."""
    rad = h['radical']
    rk = str(h.get('radicalKo') or '')
    rp = find_rad(parts, h)
    c_hun = rp['hun'] if (rp and rp['hun']) else ''
    c_eum = rp['eum'] if (rp and rp['eum']) else ''
    base = by_trad.get(rad)
    k_eum = base['eum'] if base else ''
    rg = rads.get(rad)
    if rg:
        nm = str(rg.get('name') or rk)
        meaning = re.sub(r'\s*\(.*?\)', '', str(rg.get('meaning') or ''))
        eum = c_eum or k_eum or ''
        if len(nm) > 1 and eum and nm[-1] == eum:
            return rad + '(' + nm[:-1] + ' ' + eum + ')', meaning, eum, nm[:-1]
        # '갓머리·책받침·초두머리'처럼 부수 이름으로 통하는 형태
        return rad + '(' + nm + ')', meaning, eum or (nm[-1] if nm else ''), nm
    if c_eum:
        g = rp['g']
        return g + '(' + (c_hun + ' ' if c_hun else '') + c_eum + ')', c_hun, c_eum, c_hun
    if len(rk) > 1 and k_eum and rk[-1] == k_eum:
        return rad + '(' + rk[:-1] + ' ' + k_eum + ')', rk[:-1], k_eum, rk[:-1]
    return rad + '(' + rk + ')', '', (rk[-1] if rk else ''), rk


def build(h, old, by, rads):
    trad = h['trad']
    hun = hun_clean(h['hun'])
    eum = h['eum']
    label = hun + ' ' + eum
    yuk = (h.get('yuk') or {}).get('key') or '형성'
    rad = h['radical']
    rad_ko = h['radicalKo']

    parts, dropped = clean_parts(old.get('c', ''))
    # 분해 표기에 오류 부품(⑤·⿱ 등)이 섞여 있던 글자는 잘못된 구성을 보여 주지 않는다
    if dropped:
        parts = []
    c_out = ' + '.join(p['raw'] if (p['hun'] and p['eum']) else p['g'] for p in parts) if parts else ''

    rp = find_rad(parts, h)
    rad_disp, rad_meaning, rad_eum, rad_hun = radical_info(h, parts, by, rads)

    # 같은 음(정확 일치) 부품 — 소리 글자로 말해도 되는 유일한 경우
    sound = None
    for p in parts:
        if p is rp:
            continue
        if p['eum'] and p['eum'] == eum:
            sound = p
            break
    others = [p for p in parts if p is not rp and p is not sound]
    read_parts = [p for p in parts if p['eum'] and p['hun']]
    comps_txt = ' + '.join(fmt_part(p) for p in parts) if parts else ''

    if yuk == '상형':
        o = ('사물의 모습을 본떠 그린 상형자예요. 글자의 생김새를 그림처럼 떠올리며 '
             "'" + label + "'으로 읽어요.")
        t = '그림을 그리듯 모양을 떠올려요 → ' + trad + " '" + label + "'"
    elif yuk == '지사':
        o = "점과 선으로 위치나 뜻을 가리키게 만든 지사자예요. '" + label + "'."
        t = '점과 선이 가리키는 자리를 생각하며 → ' + trad + " '" + label + "'"
    elif yuk == '회의':
        if len(read_parts) >= 2:
            joined = ' + '.join(fmt_part(p) for p in read_parts)
            o = ('뜻을 가진 ' + joined + josa(read_parts[-1]['eum'], '을', '를') +
                 " 모아 새 뜻을 만든 회의자예요. '" + label + "'.")
            t = joined + " = " + trad + " '" + label + "' — 두 뜻을 합쳐 떠올려요."
        elif parts:
            o = ("여러 부품이 합쳐져 새 뜻을 만든 회의자예요. '" + label + "'. 부수는 " + rad_disp + '.')
            t = comps_txt + ' → ' + trad + " '" + label + "'"
        else:
            o = ("뜻과 뜻이 모여 새로운 뜻을 만든 회의자예요. '" + label +
                 "'. 부수 " + rad_disp + josa(rad_eum, '을', '를') + ' 먼저 기억해요.')
            t = '부수 ' + rad_disp + ' → ' + trad + " '" + label + "'"
    else:  # 형성(기본)
        # 형성자 — 정확히 같은 소리 부품이 있을 때만 '소리를 빌려온'이라고 말한다.
        if sound is not None:
            sem = rp
            if sem is None:
                cands = [p for p in parts if p is not sound and p['eum'] and p['hun']]
                sem = cands[0] if cands else None
            if sem is not None:
                sem_txt = fmt_part(sem)
                snd_txt = fmt_part(sound)
                o = ('뜻을 담당하는 ' + sem_txt + josa(sem['eum'] or sem['g'], '과', '와') +
                     ' 소리를 빌려온 ' + snd_txt + josa(sound['eum'], '으로', '로') +
                     " 이루어진 형성자예요. '" + label + "'.")
                t = (snd_txt + josa(sound['eum'], '이', '가') + " '" + eum + "' 소리를 내요 → " + trad + " '" + label +
                     "' — " + sem_txt + '의 뜻과 함께 기억해요.')
            else:
                o = ('소리를 빌려온 ' + fmt_part(sound) + josa(sound['eum'], '으로', '로') +
                     " 이루어진 형성자예요. '" + label + "'.")
                t = fmt_part(sound) + "의 '" + eum + "' 소리 → " + trad + " '" + label + "'"
        elif rp is not None and others:
            other_txt = ' + '.join(fmt_part(p) for p in others)
            last_p = others[-1]
            last_snd = last_p['eum'] or last_p['g']
            o = ('부수 ' + rad_disp + '에 ' + other_txt + josa(last_snd, '이', '가') +
                 " 더해진 형성자예요. '" + label + "'. " +
                 (("부수 " + rad_disp + '의 뜻은 ' + "'" + rad_meaning + "'이에요.") if rad_meaning else '부수의 모양을 함께 기억해요.'))
            t = (trad + " '" + label + "' = " + rad_disp + ' + ' + other_txt +
                 (" — 부수 '" + rad_meaning + "'도 함께 기억해요." if rad_meaning else ' — 부수 모양도 함께 기억해요.'))
        elif rp is not None:
            o = ("부수 " + rad_disp + josa(rad_eum, '이', '가') + ' 뜻의 바탕이 되고 소리 부분이 더해진 형성자예요. ' + "'" + label +
                 "'. " + (("부수 " + rad_disp + "의 뜻은 '" + rad_meaning + "'이에요.") if rad_meaning else '부수의 모양을 함께 기억해요.'))
            t = ('부수 ' + rad_disp + ("의 뜻 '" + rad_meaning + "'" if rad_meaning else '의 모양') + ' → ' + trad + " '" + label + "'")
        else:
            # 부품 표기가 없거나 읽을 수 없는 글자
            o = ("부수 " + rad_disp + josa(rad_eum, '을', '를') + ' 바탕으로 소리 부분이 더해진 형성자예요. ' + "'" + label +
                 "'. " + (("부수 " + rad_disp + "의 뜻은 '" + rad_meaning + "'이에요.") if rad_meaning else '부수의 모양을 함께 기억해요.'))
            t = ('부수 ' + rad_disp + ("의 뜻 '" + rad_meaning + "'" if rad_meaning else '의 모양') + ' → ' + trad + " '" + label + "'")

    return c_out, o, t


def main():
    apply = '--apply' in sys.argv
    H = load(HANJA)
    D = load(DEEP)
    R = load(REST)
    RADS = {x['r']: x for x in R.get('radicals', [])}
    by = {h['trad']: h for h in H}
    for h in H:
        if h['radical'] in RADS and RADS[h['radical']].get('name') == h.get('radicalKo'):
            pass
    dh = D['hanja']
    changed_o = changed_t = changed_c = 0
    samples = []
    for t, v in dh.items():
        if v.get('cur') == 1:
            continue
        h = by[t]
        c_out, o, t_out = build(h, v, by, RADS)
        if c_out != v.get('c'):
            changed_c += 1
        if o != v.get('o'):
            changed_o += 1
        if t_out != v.get('t'):
            changed_t += 1
        # 품질 가드
        assert len(o) >= 12, (t, o)
        assert len(t_out) >= 5, (t, t_out)
        assert not re.search(r'undefined|null|None|을\(를\)|이\(가\)', o + t_out + c_out), (t, o, t_out)
        if len(samples) < 0:
            samples.append((t, c_out, o, t_out))
        if apply:
            nv = {}
            if c_out:
                nv['c'] = c_out
            else:
                nv['c'] = ''
            nv['o'] = o
            nv['t'] = t_out
            dh[t] = nv
    # 중복 검사
    os_ = [dh[t]['o'] for t in dh]
    ts_ = [dh[t]['t'] for t in dh]
    assert len(set(os_)) == len(os_), 'duplicate o'
    assert len(set(ts_)) == len(ts_), 'duplicate t'
    print('changed c/o/t:', changed_c, changed_o, changed_t)
    if apply:
        header = ('/* 한자 아지트 v38 — 깊은 학습 콘텐츠 (v38: 자동 1,500자 자원 풀이·연상 팁을 사실에 맞게 다시 씀 — '
                  "소리가 정확히 같은 부품만 '소리를 빌려온'으로 안내, 부수의 뜻으로 뜻을 짐작, 분해 표기 오류 ⑤ 등 정리)\n"
                  '   · hanja  : 1,800자 자원(어원) 풀이(o)·연상 팁(t)·글자 구성(c)\n'
                  '              8~6급 300자는 사람이 쓴 자원 스토리·연상 팁 + 실생활 활용 어휘 3개(뜻·예문) wd\n'
                  '              나머지 1,500자는 표준 자형 분해(cjkvi-ids)와 부수·훈음으로 만든 자원 풀이(정확한 소리 부품만 소리로 안내)\n'
                  '   · idioms : 사자성어 100개 — 유래 스토리·출전(src)·유의어(syn)·반의어(ant)·구분 팁(tip)·예문 2(ex2)\n'
                  '   · twins  : 헷갈리는 한자 54쌍/무리 — 모양이 닮은 짝·소리가 같은 짝\n'
                  '   출처: 한국어문회·교육부 한문 교육용 기초한자(1,800자), cjkvi-ids, Unihan, 표준국어대사전 표기 */\n')
        with open(DEEP, 'w', encoding='utf-8') as f:
            f.write(header + 'window.HJ_DEEP=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + '\n')
        print('written', DEEP, DEEP.stat().st_size)


if __name__ == '__main__':
    main()
