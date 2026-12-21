# -*- coding: utf-8 -*-
"""v31 빌드: v30 index.html/sw.js(백업) → v31.

이슈 #6 Codex v30 재검수 R30-01·02·03(관용 표현 iv10·iv38·iv39) 수정.
- iv10: '손이 맵다'(X) → '손이 거칠다'(O) — 표준국어대사전 뜻에 맞게 발문·해설 수정
- iv38: '귀 기울였다'도 사전 '귀(를) 기울이다'로 바른 형태 → 명백히 틀린 보기 '기울었다'로 교체
- iv39: '목메어'도 표준어 '목메다'의 바른 활용 → 명백히 틀린 보기 '목이 메였다'로 교체
같은 사전 대조에서 함께 발견한 것:
- v191 note: '손이 맵다' 뜻 설명 수정
- iv48: '손에 꼽다' → 표준어 '손꼽다'
- s43 관용구 40선: 손이 맵다 / 손꼽다 / 입이 무겁다(귀가 무겁다 X) 행 수정
- s46 자주 틀리는 표기: 귀를 기울이다·목이 메다 행과 예문 수정
- iv40·s46: '졸이다' 뜻풀이를 사전 뜻('속을 태우다시피 초조해하다')에 맞게 수정
"""
import json, os, re, sys, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
APP = '/workspace/work/happystudy/middle-korean'
BACKUP = '/workspace/work/backup/20261221-middle-korean-v31'   # v30 백업


def js(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    return s.replace('\u2028', '\\u2028').replace('\u2029', '\\u2029').replace('</', '<\\/')


def find_literal(html, var):
    """`var <var> = <JSON>;`에서 JSON 리터럴의 문자 범위를 찾는다(raw_decode)."""
    pat = 'var %s = ' % var
    i = html.find(pat)
    assert i >= 0 and html.count(pat) == 1, var
    start = i + len(pat)
    obj, end = json.JSONDecoder().raw_decode(html, start)   # CPython: end는 s 기준 절대 위치
    assert end > start and html[end] == ';', (end, repr(html[end:end + 5]))
    lit = html[start:end]
    return start, end, lit


def patch_vg(html):
    s, e, lit = find_literal(html, 'MK30_VG')
    arr = json.loads(lit)
    qs = {q['id']: q for g in arr for q in g['questions']}
    assert set(qs) == {'iv%02d' % i for i in range(1, 51)}, len(qs)

    # ---- R30-01 · iv10 ----
    q = qs['iv10']
    assert q['q'].endswith('동생은 <span class="ul">손이 매워</span> 형의 물건을 자주 가져갔다.')
    q['q'] = q['q'].replace('<span class="ul">손이 매워</span>', '<span class="ul">손이 거칠어</span>')
    assert q['a'] == 1
    q['why'] = ("'손이 거칠다'는 도둑질 같은 나쁜 손버릇이 있다는 뜻의 관용구다. "
                "형의 물건을 자주 가져갔다는 문맥이 그 뜻을 보여 준다. "
                "'손이 맵다'는 손으로 때리면 몹시 아프거나 일하는 것이 빈틈없이 야무지다는 뜻으로 서로 다르다.")
    q['note'] = ("①은 손의 온도, ③은 손의 크기, ④는 손의 부상에 관한 해석으로 모두 이 관용구와 다르다. "
                 "남의 물건을 슬쩍 가지는 버릇은 '손이 맵다'가 아니라 '손이 거칠다'다.")

    # ---- R30-03 · iv38 ----
    q = qs['iv38']
    assert q['choices'] == ['그의 말에 귀를 기울였다', '그의 말에 귀를 기울히였다', '그의 말에 귀 기울였다', '그의 말에 귀를 기울게 했다']
    assert q['a'] == 0
    q['choices'][2] = '그의 말에 귀를 기울었다'
    q['why'] = ("'귀를 기울이다'가 바른 관용구다. 사전에는 '귀(를) 기울이다'로 올라 있어 조사 '를'을 생략한 '귀 기울이다'도 바르다. "
                "'기울이다'의 어간 '기울이-'에 '-었-'이 붙어 '기울였다'가 된다.")
    q['note'] = ("② '기울히였다'는 잘못된 활용이고, ③은 자동사 '기울다'의 활용형 '기울었다'를 써서 '귀를 기울이다'가 되지 않으며, "
                 "④는 '기울게 했다'가 되어 '귀를 기울이다'의 뜻이 되지 않는다.")

    # ---- R30-02 · iv39 ----
    q = qs['iv39']
    assert q['choices'] == ['그 소식에 목메어 말을 잇지 못했다', '그 소식에 목이 메어 말을 잇지 못했다', '그 소식에 목이 매어 말을 잇지 못했다', '그 소식에 목을 메어 말을 잇지 못했다']
    assert q['a'] == 1
    q['choices'][0] = '그 소식에 목이 메였다 말을 잇지 못했다'
    q['why'] = ("'목이 메다'와 '목메다'가 모두 바른 표현이다. '메다'는 감정이 북받쳐 목구멍이 막힌 듯 답답해지는 뜻이고, "
                "'매다'는 끈을 묶는다는 뜻이다. '메다'의 과거형은 '메었다(멨다)'다.")
    q['note'] = ("①은 '메다'를 '메이다'처럼 활용한 잘못으로 '메었다'로 써야 하고, ③은 '매어'를 써서 뜻이 달라졌으며, "
                 "④는 조사 '이' 대신 '을'을 쓴 잘못이다.")

    # ---- 추가(사전 대조): iv48 '손에 꼽다' → '손꼽다' ----
    q = qs['iv48']
    assert '손에 꼽을' in q['q'] and q['a'] == 2
    q['q'] = q['q'].replace('<span class="ul">손에 꼽을</span>', '<span class="ul">손꼽을</span>')
    assert '<span class="ul">손꼽을</span>' in q['q']
    q['why'] = ("'손꼽다'는 많은 가운데 다섯 손가락 안에 들 만큼 수가 적거나 뛰어나다는 뜻의 동사다. "
                "그런 큰 나무가 드물다는 문맥이 그 뜻을 보여 준다.")
    q['note'] = "①은 글자 그대로의 해석이고, ②는 관심에 관한 말이며, ④는 값에 관한 말로 모두 이 표현과 다르다."

    # ---- 추가(사전 대조): iv40 '졸이다' 뜻풀이 ----
    q = qs['iv40']
    assert q['a'] == 2 and '애가 타서 마음을 설레게 한다는 뜻' in q['why']
    q['why'] = q['why'].replace('애가 타서 마음을 설레게 한다는 뜻', '속을 태우다시피 초조해하다는 뜻')

    return html[:s] + js(arr) + html[e:]


def patch_q(html):
    s, e, lit = find_literal(html, 'MK30_Q')
    obj = json.loads(lit)
    assert len(obj) == 1000
    # v191 note — '손이 맵다' 뜻 설명 수정
    n = obj['v191']['note']
    assert "'손이 맵다'는 손버릇이 좋지 않음을 뜻한다." in n
    obj['v191']['note'] = n.replace("'손이 맵다'는 손버릇이 좋지 않음을 뜻한다.",
                                    "'손이 맵다'는 손으로 때리면 몹시 아프거나 일하는 것이 빈틈없이 야무지다는 뜻이다.")
    return html[:s] + js(obj) + html[e:]


def patch_study(html):
    s, e, lit = find_literal(html, 'MK30_STUDY')
    arr = json.loads(lit)
    cards = {c['id']: c for c in arr}
    assert len(cards) == 31

    # s43 관용구 40선
    b = cards['s43']['body']
    reps43 = [
        ('<tr><td>손이 맵다</td><td>손버릇이 좋지 않다</td></tr>',
         '<tr><td>손이 맵다</td><td>때리는 힘이 세거나 일이 빈틈없이 야무지다</td></tr>'),
        ('<tr><td>귀가 무겁다</td><td>말을 함부로 옮기지 않는다</td></tr>',
         '<tr><td>입이 무겁다</td><td>말을 함부로 옮기지 않는다</td></tr>'),
        ('<tr><td>손에 꼽다</td><td>수가 적어 헤아릴 정도다</td></tr>',
         '<tr><td>손꼽다</td><td>수가 적어 손가락으로 헤아릴 정도다</td></tr>'),
    ]
    for a, bb in reps43:
        assert b.count(a) == 1, a
        b = b.replace(a, bb)
    cards['s43']['body'] = b

    # s46 자주 틀리기 쉬운 관용 표현과 표기
    b = cards['s46']['body']
    reps46 = [
        ('<tr><td>귀를 기울이다</td><td>귀 기울이다 / 기울히였다</td><td>‘귀를’ 조사와 ‘기울이-’ 활용</td></tr>',
         '<tr><td>귀를 기울이다</td><td>귀를 기울히였다 / 귀를 기울었다</td><td>‘귀(를) 기울이다’ 조사 생략 가능, ‘기울이-’ 활용</td></tr>'),
        ('<tr><td>목이 메다</td><td>목메다 / 목이 매다</td><td>‘메다’는 막힘, ‘매다’는 묶음</td></tr>',
         '<tr><td>목이 메다</td><td>목이 매다 / 목을 메다</td><td>‘메다’는 막힘(‘목메다’도 같은 말), ‘매다’는 묶음</td></tr>'),
    ]
    for a, bb in reps46:
        assert b.count(a) == 1, a
        b = b.replace(a, bb)
    cards['s46']['body'] = b
    eg = cards['s46']['eg']
    assert eg == '‘그의 말에 귀를 기울였다’가 바른 표현이고, ‘귀 기울였다’는 조사가 빠진 잘못입니다.'
    cards['s46']['eg'] = '‘귀를 기울였다’와 ‘귀 기울였다’는 모두 바른 표현이고, ‘귀를 기울히였다’가 잘못된 활용입니다.'
    chk = cards['s46']['check']
    assert '애가 타서 마음을 설레게 한다는 뜻' in chk['why']
    chk['why'] = chk['why'].replace('애가 타서 마음을 설레게 한다는 뜻', '속을 태우다시피 초조해하다는 뜻')

    return html[:s] + js(arr) + html[e:]


def main():
    html = open(os.path.join(BACKUP, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BACKUP, 'sw.js'), encoding='utf-8').read()
    orig_len = len(html.encode('utf-8'))

    html2 = patch_vg(html)
    html2 = patch_q(html2)
    html2 = patch_study(html2)

    sw2 = sw.replace('service worker (v30)', 'service worker (v31)')
    sw2 = sw2.replace("const CACHE = 'middle-korean-v30';", "const CACHE = 'middle-korean-v31';")
    assert sw2 != sw and 'middle-korean-v31' in sw2 and 'middle-korean-v30' not in sw2

    open(os.path.join(APP, 'index.html'), 'w', encoding='utf-8').write(html2)
    open(os.path.join(APP, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    out = html2.encode('utf-8')
    print('built v31: index.html %d -> %d bytes, sw.js %d bytes' % (orig_len, len(out), len(sw2.encode('utf-8'))))
    print('index sha256', hashlib.sha256(out).hexdigest())
    print('sw sha256', hashlib.sha256(sw2.encode('utf-8')).hexdigest())


if __name__ == '__main__':
    main()
