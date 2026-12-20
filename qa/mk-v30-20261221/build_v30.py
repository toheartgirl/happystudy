# -*- coding: utf-8 -*-
"""v30 빌드: v29 index.html/sw.js → v30 (overlay 주입 · 정적 문구 갱신 · SW 캐시명)."""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'overlay'))
from new_vocab import NEW_VOCAB_GROUPS
from new_study import NEW_STUDY, NEW_GLOSSARY
from further import LIT_FURTHER, READING_P4
from why_extra import WHY_TAIL

APP = '/workspace/work/happystudy/middle-korean'
BACKUP = '/workspace/work/backup/20261221-mk-v30-pre'

def load_notes():
    qd = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'out', '*.txt'))):
        for line in open(p, encoding='utf-8'):
            line = line.rstrip('\n')
            if '|' not in line:
                continue
            a = line.split('|')
            assert len(a) == 3, line[:40]
            qid, kind, text = a
            assert kind in ('N', 'W'), qid
            if kind == 'N':
                qd.setdefault(qid, {})['note'] = text
            else:
                qd.setdefault(qid, {})['why'] = text
    for qid, tail in WHY_TAIL.items():
        qd.setdefault(qid, {})['whyTail'] = tail
    return qd

def js(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    return s.replace('\u2028', '\\u2028').replace('\u2029', '\\u2029').replace('</', '<\\/')

def main():
    html = open(os.path.join(BACKUP, 'index.html'), encoding='utf-8').read()
    sw = open(os.path.join(BACKUP, 'sw.js'), encoding='utf-8').read()
    orig_len = len(html)

    notes = load_notes()
    assert len(notes) == 1000 and all(k in notes for k in WHY_TAIL), (len(notes), len(WHY_TAIL))

    overlay = (
        "\n  /* ===== v30 콘텐츠 보강 — 기존 문항·로직은 두고 해설·개념·관용 표현만 더한다 ===== */\n"
        "  (function(){\n"
        "    var MK30_Q = " + js(notes) + ";\n"
        "    AREAS.forEach(function(a){ a.groups.forEach(function(g){ g.questions.forEach(function(q){\n"
        "      var u = MK30_Q[q.id]; if(u){ if(u.why) q.why = u.why; if(u.whyTail) q.why = q.why + ' ' + u.whyTail; if(u.note) q.note = u.note; }\n"
        "    }); }); });\n"
        "    var MK30_F = " + js(LIT_FURTHER) + ";\n"
        "    AREAS.forEach(function(a){ a.groups.forEach(function(g, gi){\n"
        "      var f = MK30_F[a.id + '-' + gi];\n"
        "      if(f && g.passage) g.passage.further = f;\n"
        "    }); });\n"
        "    var MK30_RP4 = " + js(READING_P4) + ";\n"
        "    var rd = null; AREAS.forEach(function(a){ if(a.id === 'reading') rd = a; });\n"
        "    if(rd){ rd.groups.forEach(function(g, gi){\n"
        "      var p = g.passage, p4 = MK30_RP4['reading-' + gi];\n"
        "      if(p && p.further && p4){\n"
        "        if(!p.further.points) p.further.points = [];\n"
        "        if(p.further.points.indexOf(p4) < 0) p.further.points.push(p4);\n"
        "      }\n"
        "    }); }\n"
        "    var vg = null; AREAS.forEach(function(a){ if(a.id === 'vocab') vg = a; });\n"
        "    if(vg){ var MK30_VG = " + js(NEW_VOCAB_GROUPS) + "; MK30_VG.forEach(function(gr){ vg.groups.push(gr); }); }\n"
        "    var MK30_STUDY = " + js(NEW_STUDY) + "; MK30_STUDY.forEach(function(s){ STUDY.push(s); });\n"
        "    var MK30_GL = " + js(NEW_GLOSSARY) + "; MK30_GL.forEach(function(g){ GLOSSARY.push(g); });\n"
        "  })();\n\n"
    )

    anchor = "  /* ---------- 문항 색인 ---------- */\n  var AREA_BY_ID = {};"
    assert html.count(anchor) == 1
    html = html.replace(anchor, overlay + anchor)

    # 정적 문구 (런타임에 TOTAL/GLOSSARY/STUDY 로 다시 칠해지지만 초기 표시도 맞춘다)
    TOTAL = 1000 + sum(len(g['questions']) for g in NEW_VOCAB_GROUPS)
    NG = 66 + len(NEW_GLOSSARY)
    NS = 15 + len(NEW_STUDY)
    reps = [
        ('<span id="tsCount">1000</span>문항', '<span id="tsCount">%d</span>문항' % TOTAL),
        ('<span id="tsMeta">1000문항 · 용어 66개 · 개념 카드 15장</span>',
         '<span id="tsMeta">%d문항 · 용어 %d개 · 개념 카드 %d장</span>' % (TOTAL, NG, NS)),
        ('<b id="statSolved">0<i>/1000</i></b>', '<b id="statSolved">0<i>/%d</i></b>' % TOTAL),
        ('<em id="areaCount">4개 영역 · 1000문항</em>', '<em id="areaCount">4개 영역 · %d문항</em>' % TOTAL),
        ('<i id="subVocab">고사성어 · 맞춤법</i>', '<i id="subVocab">고사성어 · 관용 표현 · 맞춤법</i>'),
        ('<i id="hubCardMeta">용어 66 · 카드 15</i>', '<i id="hubCardMeta">용어 %d · 카드 %d</i>' % (NG, NS)),
        ('<span id="hubMeta">문법 · 문학 · 독해</span>', '<span id="hubMeta">문법 · 문학 · 독해 · 어휘</span>'),
        ('placeholder="용어 찾기 — 은유법, 품사, 비음화"', 'placeholder="용어 찾기 — 관용구, 은유법, 품사"'),
        ('<button type="button" data-cat="reading" role="tab">독해·어휘 팁</button>',
         '<button type="button" data-cat="reading" role="tab">독해·어휘 팁</button>\n      <button type="button" data-cat="vocab" role="tab">어휘 표현</button>'),
        ("var CAT_LABEL = {grammar:'문법', literature:'문학', reading:'독해'};",
         "var CAT_LABEL = {grammar:'문법', literature:'문학', reading:'독해', vocab:'어휘'};"),
        ("    reading:'설명문과 논설문을 읽는 순서, 낯선 말을 문맥으로 푸는 법을 정리했습니다.'\n  };",
         "    reading:'설명문과 논설문을 읽는 순서, 낯선 말을 문맥으로 푸는 법을 정리했습니다.',\n    vocab:'관용구·속담·사자성어를 뜻과 쓰임으로 정리했습니다. 헷갈리는 표기까지 카드와 확인 문제로 점검해 보세요.'\n  };"),
    ]
    for a, b in reps:
        assert html.count(a) == 1, a[:50]
        html = html.replace(a, b)

    sw2 = sw.replace('service worker (v29)', 'service worker (v30)')
    sw2 = sw2.replace("const CACHE = 'middle-korean-v29';", "const CACHE = 'middle-korean-v30';")
    assert sw2 != sw and "middle-korean-v30" in sw2

    open(os.path.join(APP, 'index.html'), 'w', encoding='utf-8').write(html)
    open(os.path.join(APP, 'sw.js'), 'w', encoding='utf-8').write(sw2)
    print('built v30: index.html %d -> %d bytes, sw.js %d bytes' % (orig_len, len(html), len(sw2)))
    print('TOTAL=%d GLOSSARY=%d STUDY=%d' % (TOTAL, NG, NS))

if __name__ == '__main__':
    main()
