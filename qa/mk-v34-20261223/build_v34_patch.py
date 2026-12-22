# -*- coding: utf-8 -*-
"""v34 patch: 1,050 tips + why/choices/q audit fixes → insert MK34_Q block into middle-korean/index.html"""
import json, glob, re
from pathlib import Path

ROOT = Path('/workspace/work/happystudy')
IDX = ROOT / 'middle-korean' / 'index.html'
QA = Path('/workspace/work/happystudy/qa/mk-v34-20261223')

D = json.loads((QA / 'full_v33.json').read_text(encoding='utf-8'))
ids = [q['id'] for a in D['areas'] for g in a['groups'] for q in g['questions']]

tips = {}
for f in sorted(glob.glob(str(QA / 'tips' / '*.txt'))):
    for ln in open(f, encoding='utf-8'):
        ln = ln.strip()
        if not ln: continue
        k, v = ln.split('|', 1)
        assert k not in tips, k
        tips[k] = v
assert set(tips) == set(ids), (len(tips), len(ids), set(ids) - set(tips))

WHY = {
 'h1l04': "같은 말을 거듭함으로써 떠나는 임을 붙잡고 싶은 마음이 간절함을 강조하고, 반복이 노래의 리듬도 살린다.",
 'h1l07': "떠나는 임에게 ‘무슨 일로’ 이유를 묻는 말투에서 붙잡고 싶은 마음과 서운함·야속함이 함께 드러난다.",
 'h1l17': "‘상춘곡’은 조선 전기에 지어진 가사로, 장의 구분 없이 4음보가 길게 이어지는 시가 형식이다.",
 'h1l24': "심청이 아버지를 위해 자신을 희생하고 그 효가 복으로 이어지는 줄거리로, 효와 희생이 이야기를 이끄는 가치다.",
 'g76': "‘사과를’의 ‘를’은 체언 ‘사과’에 붙어 서술어 ‘먹었다’의 목적어임을 나타내는 목적격 조사다.",
 'g89': "줄임표(……)는 말이 이어지지 않고 끊길 때나 할 말을 줄여 나타낼 때 쓰는 문장 부호다.",
 'g102': "‘가자’의 ‘-자’는 듣는 사람에게 함께 하자고 권하는 청유형 종결어미로, 명령형인 ‘닫아라’와 구별한다.",
 'h1g58': "‘-겠-’은 미래의 일에 대한 추측이나 말하는 이의 의지를 나타내는 선어말어미다.",
 'v68': "‘어깨가 무겁다’는 맡은 일이나 책임이 커서 마음의 부담이 크다는 뜻의 관용구다.",
 'v115': "‘혀를 내두르다’는 혀를 이리저리 흔들며 감탄하는 모습에서 나온 말로, 몹시 놀라거나 감탄할 때 쓴다.",
 'v120': "山川(산천)은 산과 내를 나란히 이은 말로, 뜻이 대등한 두 말이 이어진 병렬 관계다.",
 'v123': "異常은 정상이 아니라는 뜻으로, 행동이 보통과 달랐던 상황에 알맞고 ‘어딘가 이상하다’처럼 쓴다.",
 'v124': "謝過는 잘못을 인정하고 용서를 비는 일로, 고개를 숙여 사과한 상황에 맞으며 과일 ‘사과’와는 다른 한자어다.",
 'v125': "首都는 한 나라의 중앙 정부가 있는 중심 도시로, 수도가 다른 도시로 옮겨졌다는 문맥에 맞다.",
 'h1v03': "‘含意’는 겉으로 드러난 말 너머에 담긴 뜻을 가리키며, 문학 작품의 함축과도 통하는 말이다.",
 'h1v04': "‘改善’은 잘못되거나 모자란 것을 고쳐 더 좋게 만드는 일로, 시설 개선·환경 개선처럼 쓴다.",
 'h1v05': "‘傾向’은 일정한 방향으로 기울어지는 흐름이나 성질을 가리키며, ‘~하는 경향이 있다’처럼 쓴다.",
 'h1v06': "‘여흘’은 물살이 빠른 얕은 곳인 ‘여울’에 해당하는 옛말로, 고전 시가에서 자주 만나는 말이다.",
 'h1v07': "‘어엿비’는 ‘가엾게’라는 뜻으로, ‘어엿비 너겨’는 ‘가엾게 여겨’로 풀이된다.",
 'h1v14': "‘금시에’가 줄어든 말은 ‘금세’이므로, ‘금새’로 적은 ④가 틀린 표기다. ‘금세’는 지금 바로라는 뜻이다.",
 'v146': "尖銳(첨예)는 뾰족하고 날카롭다는 데서, 대립이나 갈등이 아주 심하고 날카로운 상태를 이른다.",
 'v148': "여쭈다는 웃어른에게 묻는다는 뜻의 높임말로, 선생님께 묻는 자리에 어울리고 ‘물었다’로 바꾸면 안 된다.",
 'v152': "웃어른의 병은 ‘병환’으로 높여 말하고, 주체 높임 ‘누우셨습니다’도 함께 살려야 한다.",
 'v158': "설상가상은 눈 위에 또 서리가 내린다는 뜻으로, 어려운 일이 거듭 겹치는 상황에 쓰인다.",
 'v165': "손발이 맞다는 함께 일하는 사람들의 뜻과 행동이 잘 어울려 일이 수월해진다는 뜻으로 쓴다.",
 'v177': "‘치르다’의 활용형은 ‘치렀다·치러·치르고’로 적는다. ‘치루다’는 잘못된 표기다.",
 'v178': "‘설거지’로 적는다. 옛말에서 왔다고 해서 ‘설겆이’로 적지 않고, ‘설거지’가 굳어진 표준어다.",
 'v191': "‘입이 무겁다’는 말을 함부로 옮기지 않고 비밀을 잘 지킨다는 뜻으로, ‘입이 가볍다’와 반대다.",
 'v193': "‘머리를 굴리다’는 어떤 일을 해결하려고 꾀를 짜낸다는 뜻으로, 문제를 풀기 위해 생각을 모을 때 쓴다.",
 'v204': "晴에는 해 日이 부수로 들어 ‘날이 갠다’는 뜻을 나타내며, ‘맑을 청(晴)’처럼 날씨와 관련된 글자다.",
 'v206': "有口無言은 입은 있으나 할 말이 없다는 뜻으로, 변명하거나 대꾸할 말이 없는 상황에 쓴다.",
 'v212': "말 한마디에 천 냥 빚 갚는다는 잘 고른 말 한마디가 큰 빚을 갚은 것처럼 큰 효과를 낸다는 뜻이다.",
 'v219': "‘입에 맞다’는 음식의 맛이 좋아 먹을 만하다는 뜻으로, ‘입에 맞지 않다’로도 쓴다.",
 'v220': "‘손에 익다’는 어떤 일을 여러 번 되풀이하여 몸에 익숙해졌다는 뜻으로, ‘손에 익은 솜씨’처럼 쓴다.",
 'v221': "‘귀가 솔깃하다’는 어떤 말이 관심을 끌어 귀를 기울이게 된다는 뜻으로, 좋은 소식이나 제안에 쓴다.",
 'v175': "며칠로 적는다. ‘몇일’은 ‘몇’과 ‘일’이 합쳐진 말이 아니므로 잘못된 표기다.",
}
CHOICES = {
 'g19': ['<span class="ul">할아버지의 나이</span> → 연세','<span class="ul">할아버지의 나이</span> → 연령','<span class="ul">할아버지의 집</span> → 댁','<span class="ul">할아버지의 생일</span> → 생신'],
 'v99': ['아기가 <span class="ul">아장아장</span> 걸어간다','눈이 <span class="ul">소복소복</span> 내린다','물이 <span class="ul">졸졸</span> 흐른다','종이 <span class="ul">째깍째깍</span> 울린다','나비가 <span class="ul">팔랑팔랑</span> 난다'],
}
QTEXT = {
 'r26q4': "윗글을 바탕으로 할 때, 누가 시켜서 하는 놀이는 놀이가 아니라고 한 까닭으로 가장 적절한 것은?",
}

q_map = {}
for i in ids:
    e = {}
    e['tip'] = tips[i]
    if i in WHY: e['why'] = WHY[i]
    if i in CHOICES: e['choices'] = CHOICES[i]
    if i in QTEXT: e['q'] = QTEXT[i]
    q_map[i] = e

blob = json.dumps(q_map, ensure_ascii=False, separators=(',', ':'))
# make sure JS literal-safe: escape </script> and line separators
blob = blob.replace('</', '<\\/').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')

block = (
 "\n  /* ===== v34 콘텐츠 보강 — 1,050문항 ‘한 줄 팁’ + 전수 감사 해설·보기 교정 ===== */\n"
 "  (function(){\n"
 "    var MK34_Q = " + blob + ";\n"
 "    AREAS.forEach(function(a){ a.groups.forEach(function(g){ g.questions.forEach(function(q){\n"
 "      var u = MK34_Q[q.id]; if(u){ if(u.tip) q.tip = u.tip; if(u.why) q.why = u.why; if(u.choices) q.choices = u.choices; if(u.q) q.q = u.q; }\n"
 "    }); }); });\n"
 "  })();\n"
)

src = IDX.read_text(encoding='utf-8')
if '/* ===== v34 콘텐츠 보강' in src:
    # replace existing block (idempotent rebuild)
    src = re.sub(r"\n  /\* ===== v34 콘텐츠 보강.*?\n  \}\)\(\);\n", block, src, count=1, flags=re.S)
else:
    anchor = "\n  })();\n\n  /* ---------- 문항 색인 ---------- */"
    assert src.count(anchor) == 1, src.count(anchor)
    src = src.replace(anchor, "\n  })();\n" + block + "\n  /* ---------- 문항 색인 ---------- */", 1)
IDX.write_text(src, encoding='utf-8')
print('MK34_Q entries', len(q_map), 'block chars', len(block), 'index bytes', IDX.stat().st_size)
print('why fixes', len(WHY), 'choice fixes', len(CHOICES), 'q fixes', len(QTEXT))
