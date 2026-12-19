#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v31 — 한국 획순(kr) 데이터 · 안내표(data-stroke-info.js) 보정

17:19 Codex 검수 ②③⑤ 관련 데이터 패치
 ② 한국 획순에서 중심선이 좌표 1개(길이 0)라 애니메이션에 안 그려지는 획 4개 보정
    · 警 3번째(인덱스 2), 觀 3번째(2), 荷 3번째(2), 署 5번째(4)
    · 원인: v28 patch_cao 의 split_med_x 가 가로획 중심선을 마지막 구간에서 자를 때
      오른쪽 조각 중심선이 자른 점 1개만 남았다(원래 중심선의 끝점이 빠짐).
    · 원본 AnimCJK kr 레코드의 가로획 중심선 끝점을 이어 붙인다.
 ③ 같은 획순인데 '한국·중국 획순이 달라요'로 잘못 분류된 글자(글자별 안내표) 정리
    · 원본 AnimCJK kr 레코드가 cn 레코드와 같은 글자 42자 + 중심선 표본만 다른 같은 순서 6자
      → k='same', note='' (두 탭 같은 순서), kr 데이터는 지워 cn 1벌로 양쪽 재생
    · 안내문이 '중국은 같은 N번째에 획'으로 깨진 海(획 순서 8↔9 자리바꿈)·薦(2↔3) 문구 정리
 ⑤ 같은 획수인데 '획수가 달라요'라고 안내하던 문구는 index.html(strokeResolve)에서 수치 비교로 분기

실행: python3 work/happystudy/qa/hanja-v31/_src/patch_kr_v31.py
"""
import base64
import gzip
import json
import pathlib
import re
import sys

APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
RAW = pathlib.Path('/workspace/work/happystudy/qa/hanja-v27/_src/hanzi-move-strokes-apl.jsonl.gz')

# ② 빈 중심선 보정 — (글자, 만들어진 획 인덱스, 원본 AnimCJK 가로획 레코드)
ZERO_FIX = {
    '警': (2, 0),   # 警 kr: 1번 획(가로)을 1·2번으로 쪼갠 patch_cao → 2번이 길이 0
    '觀': (2, 0),
    '荷': (2, 0),
    '署': (4, 4),   # 署 kr: 원본 4번 획(㇐)을 3·4번으로 쪼갬 → 4번이 길이 0
}

# ③ 원본 cn/kr 레코드가 같은데 'order'로 잘못 분류된 글자(원본 비교로 자동 검출) + 중심선 표본만 다른 6자
SAME_ORDER_EXTRA = {'器', '練', '突', '閱', '臭', '脫'}
NOTE_FIX = {
    '海': "한국은 9번째에 '세로획', 중국은 같은 9번째에 '가로획' — 먼저 쓰는 획의 순서가 달라요.",
    '薦': '3번째 획부터 순서가 달라요 — 같은 모양의 획을 한국과 중국이 다른 자리에 먼저 써요.',
}


def load_raw():
    recs = {}
    for line in gzip.open(RAW, 'rt', encoding='utf-8'):
        j = json.loads(line)
        if j.get('country') in ('cn', 'kr'):
            recs[(j['char'], j['country'])] = j
    return recs


def main():
    src = (APP / 'data-strokes-kr.js').read_text(encoding='utf-8')
    m = re.search(r'window\.HJ_STROKES_KR_GZ="([A-Za-z0-9+/=]+)"', src)
    obj = json.loads(gzip.decompress(base64.b64decode(m.group(1))))
    d = obj['d']
    info_src = (APP / 'data-stroke-info.js').read_text(encoding='utf-8')
    i0 = info_src.index('window.HJ_STROKE_INFO=') + len('window.HJ_STROKE_INFO=')
    info, end = json.JSONDecoder().raw_decode(info_src, i0)
    assert info_src[end:].strip() == ';', info_src[end:][:40]

    recs = load_raw()
    log = {'zero_fix': [], 'reclass_same': [], 'note_fix': [], 'kr_removed': [], 'warn': []}

    # ── ② 빈 중심선 4개 보정 ──
    for ch, (idx, raw_idx) in ZERO_FIX.items():
        M = d[ch][1]
        assert len(M[idx]) == 1, (ch, idx, M[idx])
        raw_kr = recs[(ch, 'kr')]
        raw_med = [[p[0], round(900 - p[1], 1)] for p in raw_kr['strokes'][raw_idx]['m']]
        end_pt = raw_med[-1]
        cut = M[idx][0]
        # 왼쪽 조각은 자른 점에서 끝나야 한다
        assert M[idx - 1][-1] == cut, (ch, M[idx - 1][-1], cut)
        # 자른 점과 원본 끝점 사이(오른쪽 조각) 중심선을 다시 만든다
        if end_pt[0] == cut[0] and end_pt[1] == cut[1]:
            log['warn'].append((ch, 'end==cut'))
        M[idx] = [list(cut), end_pt]
        log['zero_fix'].append((ch, idx, cut, end_pt))

    # ── ③ 잘못 분류된 order 정리 ──
    order_chars = [c for c, v in info.items() if v.get('k') == 'order']
    reclass = []
    for ch in order_chars:
        cn = recs.get((ch, 'cn'))
        kr = recs.get((ch, 'kr'))
        same_raw = bool(cn and kr and cn['strokes'] == kr['strokes'])
        if same_raw or ch in SAME_ORDER_EXTRA:
            reclass.append(ch)
    for ch in reclass:
        v = info[ch]
        notes = v.get('notes') or []
        if notes:
            log['warn'].append((ch, 'patched-char skipped', notes))
            continue
        v['k'] = 'same'
        v['note'] = ''
        log['reclass_same'].append(ch)
        if ch in d:
            # cn 자료와 같은 순서이므로 cn 1벌로 양쪽을 그린다
            del d[ch]
            log['kr_removed'].append(ch)

    # ── 깨진 안내문 정리 ──
    for ch, txt in NOTE_FIX.items():
        assert info[ch]['k'] == 'order' and "'획'" in info[ch].get('note', ''), (ch, info[ch])
        info[ch]['note'] = txt
        log['note_fix'].append(ch)

    # 아직 남은 깨진 안내문 확인
    left_bad = [c for c, v in info.items() if v.get('k') == 'order' and "'획'" in (v.get('note') or '')]
    if left_bad:
        log['warn'].append(('garbled-left', left_bad))

    # ── 다시 저장 ──
    obj['info'] = info
    obj['meta'] = dict(obj.get('meta') or {})
    obj['meta'].update({
        'app': 'v31', 'built': '2026-12-19', 'count': len(d),
        'fix': 'v31: 警·觀·荷·署 빈 중심선 보정 · 같은 획순/오분류 order 48자 정리 · 안내문 정리',
    })
    raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    gz = gzip.compress(raw, compresslevel=9, mtime=0)
    b64 = base64.b64encode(gz).decode('ascii')
    header = (
        '/* 한자 획순 — 한국(kr) 자료 (오프라인 정적 파일, 외부 요청 없음)\n'
        '   출처: hanzi-move 공개 데이터(AnimCJK Kr/Ja/Zh 기반) · Arphic Public License (ARPHICPL.TXT)\n'
        '   · 중국(cn) 획순과 순서·자형·획수가 다른 글자만 담았다 — 같은 글자는 data-strokes.js(cn) 1벌을 양쪽에 쓴다\n'
        '   · 한국 정자 보정: 艹 4획 · 辶 점 두 개 4획 · 阝 3획 · 示 5획 · 成 7획 · 者(丶) 9획 · 廴 3획 · 밥식변 9획\n'
        '   · v31 보정: 警·觀·荷·署 의 길이 0 획 중심선(3번째·3번째·3번째·5번째) 복구 · 같은 획순인데 order 로 잘못 든 48자 정리\n'
        '   · gzip+base64 (data-strokes.js 와 같은 형식) · 2026-12-19 · v31 */\n'
    )
    (APP / 'data-strokes-kr.js').write_text(header + 'window.HJ_STROKES_KR_GZ="' + b64 + '";\n', encoding='utf-8')

    info_header = '/* 한자 획순 — 글자별 한국·중국 차이 안내(작은 표) — v27 · data-strokes-kr.js 와 함께 생성 (v31 보정) */\n'
    (APP / 'data-stroke-info.js').write_text(
        info_header + 'window.HJ_STROKE_INFO=' + json.dumps(info, ensure_ascii=False, separators=(',', ':')) + ';\n',
        encoding='utf-8')

    print('zero_fix', log['zero_fix'])
    print('reclass_same', len(log['reclass_same']), log['reclass_same'])
    print('kr_removed', len(log['kr_removed']))
    print('note_fix', log['note_fix'])
    print('warn', log['warn'])
    print('kr entries', len(d), 'gzip bytes', len(gz), 'b64', len(b64))


if __name__ == '__main__':
    main()
