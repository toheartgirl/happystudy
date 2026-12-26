#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39.1 — 이슈 #3 Codex v39 재검수 R39-01(P2)·R39-02(P2) 데이터 교정 (2026-12-26)

 R39-01 P2 — 아동 앱에 치명적인 오타 '좆을 종' → '좇을 종'
   data-deep.js의 1,800자 글자 구성(c)·자원 이야기(o)·연상 팁(t) 가운데 7곳
   (來.c / 從.c·o·t / 坐.c·o·t)의 `从(좆을 종)`을 `从(좇을 종)`으로 교정한다.
   생성 원본(work/hanja-v33-src/hanjaDic.js · auto-deep.json · deep-hanja.json)도 함께 교정한다.
   (hanjaDic.js의 从·従 '좆을' 2곳이 딥 데이터의 `从(… 종)`을 만든 뿌리다.)

 R39-02 P2 — 苦盡甘來 구분 팁의 두음 불일치
   data-deep.js 사자성어 苦盡甘來 tip `고(苦) → 진(盡) → 감(甘) → 내(來)`를
   읽기 '고진감래'·훈음 '올 래'에 맞춰 `… 래(來)`로 통일한다.
   생성 원본 idioms.json의 같은 팁(그리고 v38에서 이미 고친 '쓴 것이 다하면 단 것이 온다'·예문)도
   data-deep.js와 같게 맞춘다.

 사용:
   python3 qa/hanja-v39/_src/fix_v391.py                       # 검사만
   python3 qa/hanja-v39/_src/fix_v391.py --apply                # data-deep.js 교정
   python3 qa/hanja-v39/_src/fix_v391.py --apply --src-dir DIR  # 원본(hanja-v33-src)도 교정
"""
import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]                       # …/qa/hanja-v39/_src → 저장소 루트
DEEP = REPO / 'hanja-chinese' / 'data-deep.js'

BAD_HUN = '좆을 종'
GOOD_HUN = '좇을 종'
BAD_READ = '감(甘) → 내(來)'
GOOD_READ = '감(甘) → 래(來)'
OLD_TIP = "'쓴다 → 다하다 → 달다 → 온다'"
NEW_TIP = "'쓴 것이 다하면 단 것이 온다'"
OLD_EX2 = '어려운 시기를 견뎌 내니 온고지신처럼 고진감래의 날이 왔어요.'
NEW_EX2 = '어려운 시기를 견뎌 내고 봄이 오듯, 고진감래의 날이 드디어 찾아왔어요.'


def load_deep(text):
    i = text.index('window.HJ_DEEP=')
    body = text[i + len('window.HJ_DEEP='):]
    body = body.rstrip()
    if body.endswith(';'):
        body = body[:-1]
    return json.loads(body)


def report(text):
    deep = load_deep(text)
    places = []
    for ch, ent in deep.get('hanja', {}).items():
        for f in ('c', 'o', 't'):
            v = ent.get(f)
            if isinstance(v, str) and BAD_HUN in v:
                places.append(('hanja', ch, f, v.count(BAD_HUN)))
    for key, ent in deep.get('idioms', {}).items():
        for f, v in ent.items():
            if isinstance(v, str) and BAD_HUN in v:
                places.append(('idiom', key, f, v.count(BAD_HUN)))
    raw_bad = text.count('좆')
    ku = deep.get('idioms', {}).get('苦盡甘來', {})
    return deep, places, raw_bad, ku


def fix_deep(path, apply):
    text = path.read_text(encoding='utf-8')
    deep, places, raw_bad, ku = report(text)
    total = sum(p[3] for p in places)
    print(f'[data-deep] {path}')
    print(f'  R39-01 좆(좆을 종) 총 {raw_bad}건 · 필드별 {[(p[1], p[2], p[3]) for p in places]}')
    print(f'  R39-02 苦盡甘來 tip = {ku.get("tip")}')
    ok = True
    for p in places:
        if p[0] != 'hanja' or (p[1], p[2]) not in {('來', 'c'), ('從', 'c'), ('從', 'o'), ('從', 't'), ('坐', 'c'), ('坐', 'o'), ('坐', 't')}:
            print('  !! 예상하지 못한 위치:', p)
            ok = False
    if apply:
        if raw_bad:
            assert text.count(BAD_HUN) == raw_bad, '좆이 모두 "좆을 종" 형태여야 한다'
            text = text.replace(BAD_HUN, GOOD_HUN)
        if BAD_READ in text:
            assert text.count(BAD_READ) == 1
            text = text.replace(BAD_READ, GOOD_READ)
        path.write_text(text, encoding='utf-8')
        deep2, places2, raw_bad2, ku2 = report(text)
        print(f'  → 교정 후: 좆 {raw_bad2}건 · 남은 "좆을 종" {sum(p[3] for p in places2)}건 · tip = {ku2.get("tip")}')
        ok = ok and raw_bad2 == 0 and '내(來)' not in ku2.get('tip', '') and '래(來)' in ku2.get('tip', '')
    else:
        print('  (검사만 — 교정은 --apply)')
    return ok, total


def fix_sources(src_dir, apply):
    ok = True
    # 1) hanjaDic.js — 훈음 사전: 从·従 '좆을' → '좇을'
    dic = src_dir / 'hanjaDic.js'
    if dic.exists():
        t = dic.read_text(encoding='utf-8')
        n = t.count('"def":"좆을"')
        print(f'[source] hanjaDic.js "def":"좆을" {n}건')
        if apply and n:
            t = t.replace('"def":"좆을"', '"def":"좇을"')
            dic.write_text(t, encoding='utf-8')
        ok = ok and (t.count('좆') == 0 if apply else True)
    # 2) auto-deep.json · deep-hanja.json — 딥 데이터 원본
    for name in ('auto-deep.json', 'deep-hanja.json'):
        p = src_dir / name
        if not p.exists():
            print(f'[source] {name} 없음 — 건너뜀')
            continue
        t = p.read_text(encoding='utf-8')
        n = t.count('좆')
        print(f'[source] {name} 좆 {n}건')
        if apply and n:
            t = t.replace(BAD_HUN, GOOD_HUN)
            p.write_text(t, encoding='utf-8')
        ok = ok and ((t.count('좆') == 0) if apply else True)
    # 3) idioms.json — 苦盡甘來 tip·ex2를 data-deep.js와 일치
    p = src_dir / 'idioms.json'
    if p.exists():
        t = p.read_text(encoding='utf-8')
        print(f'[source] idioms.json 내(來) {t.count("내(來)")}건 · 옛 팁 {t.count(OLD_TIP)}건')
        if apply:
            if BAD_READ in t:
                t = t.replace(BAD_READ, GOOD_READ)
            if OLD_TIP in t:
                t = t.replace(OLD_TIP, NEW_TIP)
            if OLD_EX2 in t:
                t = t.replace(OLD_EX2, NEW_EX2)
            p.write_text(t, encoding='utf-8')
        ok = ok and ((t.count('내(來)') == 0 and t.count(OLD_TIP) == 0) if apply else True)
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--src-dir', default='/workspace/work/hanja-v33-src')
    args = ap.parse_args()
    ok, total = fix_deep(DEEP, args.apply)
    src = pathlib.Path(args.src_dir)
    if src.exists():
        ok = fix_sources(src, args.apply) and ok
    else:
        print('[source] src-dir 없음 — 건너뜀:', src)
    print('RESULT:', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
