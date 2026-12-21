#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v32 빌드 — v31 백업에 v32 기능(갈래별 약점 복습·개념 카드/용어 연결·오프라인 A4 복습지 PDF)을 증분 적용.

- 입력: work/backup/20261221-middle-korean-v32/index.html (v31, sha256 ae01926b…), sw.js
- 출력: work/happystudy/middle-korean/index.html, sw.js (CACHE middle-korean-v32)
- v31 문항·해설·개념 데이터(MK30_* 리터럴)·기존 로직은 건드리지 않는다.
"""
import hashlib, json, re, sys
from pathlib import Path

QA = Path('/workspace/work/happystudy/qa/mk-v32-20261221')
BACKUP = Path('/workspace/work/backup/20261221-middle-korean-v32')
OUT = Path('/workspace/work/happystudy/middle-korean')
V31_HTML_SHA = 'ae01926b527a4af9711eef54d59466ca48b72e51f916094fc579b028329c0ae0'
V31_SW_SHA = '61556fae1323e480b34354dc79f748c864ae51a457478b58b3882faa137bfe51'

# 개념 카드 매칭 규칙 (46장 중, 문항의 영역·태그·단원·발문·해설·지문 유형을 점수화)
CARD_RULES = [
    # ---- 문법 (grammar) ----
    {'id': 's1', 'area': 'grammar', 'tags': ['품사', '품사와 성분', '조사', '수사', '부사'], 'unit': r'품사|조사|수사|부사', 'kw': r'품사|체언|용언|수식언|독립언|관계언|명사|대명사|형용사|관형사|감탄사'},
    {'id': 's2', 'area': 'grammar', 'tags': ['문장 성분', '문장 호응', '문장 짜임', '부사어', '서술어의 자릿수'], 'unit': r'문장 성분|문장 성분의|서술어의 자릿수|호응', 'kw': r'문장 성분|주어|서술어|목적어|보어|관형어|부사어|독립어|호응'},
    {'id': 's3', 'area': 'grammar', 'tags': ['문장의 짜임', '홑문장과 겹문장', '겹문장', '이어진 문장'], 'unit': r'홑문장|겹문장|문장의 종류', 'kw': r'홑문장|겹문장|이어진 문장|안긴 문장'},
    {'id': 's4', 'area': 'grammar', 'tags': ['음운 변동', '비음화', '유음화', '구개음화', '된소리되기', '끝소리 규칙', '음운의 첨가'], 'unit': r'음운 변동', 'kw': r'음운 변동|비음화|유음화|구개음화|된소리되기|끝소리 규칙|축약|첨가'},
    {'id': 's5', 'area': 'grammar', 'tags': ['주체 높임', '객체 높임', '상대 높임', '높임 어휘', '높임 표현', '높임의 호응', '높임'], 'unit': r'높임법|높임', 'kw': r'높임|하십시오체|해요체|께서|-시-'},
    {'id': 's6', 'area': 'grammar', 'tags': ['피동', '사동', '피동·사동', '이중 피동'], 'unit': r'피동|사동', 'kw': r'피동|사동|이중 피동|-어지다'},
    {'id': 's16', 'area': 'grammar', 'tags': ['모음 체계', '자음 체계', '음운의 수', '음절 구조', '음운 체계', '음절'], 'unit': r'음운 체계|음절', 'kw': r'자음|모음|음절|단모음|이중모음|예사소리|거센소리|비음|유음'},
    {'id': 's17', 'area': 'grammar', 'tags': ['용언의 활용', '불규칙 활용', '어미'], 'unit': r'용언의 활용|어미의 종류', 'kw': r'불규칙|활용|어간|어미'},
    {'id': 's18', 'area': 'grammar', 'tags': ['이어진 문장', '홑문장과 겹문장', '안긴 문장', '겹문장', '문장 짜임', '문장의 짜임'], 'unit': r'겹문장|안긴 문장|이어진 문장', 'kw': r'안긴 문장|이어진 문장|명사절|관형절|부사절|서술절|대등|종속'},
    {'id': 's19', 'area': 'grammar', 'tags': ['시제', '상', '부정 표현', '인용 표현', '인용과 높임', '문법 요소'], 'unit': r'시제|부정 표현|인용|문법 요소|시간 표현', 'kw': r'시제|부정|인용|진행|상태|-고 있다|-어 있다|-겠-|-더-'},
    {'id': 's20', 'area': 'grammar', 'tags': ['높임법', '높임 표현'], 'unit': r'높임법 심화|높임의 실제', 'kw': r'간접 높임|압존|높임법|연세|댁|진지|여쭈다|뵙다|모시다|드리다'},
    {'id': 's21', 'area': 'grammar', 'tags': ['옛말 표기', '선어말어미', '방점', '옛말의 특징', '중세 국어', '훈민정음', '옛말 어휘', '옛글 독해', '중세 국어 문헌'], 'unit': r'중세 국어|훈민정음|옛말', 'kw': r'중세 국어|아래아|방점|선어말어미|옛말|훈민정음|모음 조화|옛글'},
    {'id': 's22', 'area': 'grammar', 'tags': ['맞춤법', '두음 법칙', '사이시옷', '띄어쓰기', '준말', '로서·로써', '데·대'], 'unit': r'맞춤법|띄어쓰기|두음|사이시옷', 'kw': r'맞춤법|두음 법칙|사이시옷|띄어쓰기|준말|로서|로써'},
    {'id': 's23', 'area': 'grammar', 'tags': ['로마자 표기법', '외래어 표기법'], 'unit': r'로마자|외래어', 'kw': r'로마자|외래어'},
    {'id': 's24', 'area': 'grammar', 'tags': ['형태소', '어근', '접사', '합성어', '파생어', '접미사', '합성어의 짜임'], 'unit': r'형태소|단어의 형성', 'kw': r'형태소|어근|접사|합성어|파생어|어절'},
    {'id': 's25', 'area': 'grammar', 'tags': ['언어의 특성', '담화'], 'unit': r'언어의 특성|담화', 'kw': r'언어의 특성|담화|기호성|창조성|역사성|사회성|공손성'},
    # ---- 문학 (literature) ----
    {'id': 's7', 'area': 'literature', 'tags': ['표현법'], 'unit': r'표현법', 'kw': r'비유|직유|은유|의인|활유|대유'},
    {'id': 's8', 'area': 'literature', 'tags': [], 'like': ['표현법'], 'unit': r'변화법', 'kw': r'반어|역설|설의|대구|도치|반복|변화법'},
    {'id': 's9', 'area': 'literature', 'tags': ['심상'], 'unit': r'심상|운율', 'kw': r'심상|운율|음보|음수율|압운|공감각'},
    {'id': 's10', 'area': 'literature', 'tags': ['시점', '서술자'], 'unit': r'시점', 'kw': r'시점|1인칭|3인칭|서술자|전지적|관찰자'},
    {'id': 's11', 'area': 'literature', 'tags': ['갈등', '갈등의 성격', '구성', '구성의 기능', '복선', '결말', '결말의 의미'], 'unit': r'구성|갈등', 'kw': r'구성|갈등|복선|발단|전개|위기|절정|결말'},
    {'id': 's26', 'area': 'literature', 'tags': ['시어의 의미', '정서·태도', '시적 화자', '정서', '화자의 태도', '태도', '정서 파악', '정서·처지', '시어의 기능', '시어 이해', '시상 전개', '감상'], 'unit': r'시', 'kw': r'화자|정서|태도|어조|시어'},
    {'id': 's27', 'area': 'literature', 'tags': [], 'like': ['표현법'], 'unit': r'변화법과 강조법', 'kw': r'강조|점층|반어|역설|설의|대구|도치|반복'},
    {'id': 's28', 'area': 'literature', 'tags': ['인물', '인물의 심리', '인물의 말', '인물의 태도', '인물의 의도', '서술상 특징', '서술 방식', '소재의 역할', '배경', '배경 이해', '배경·상황', '인과 파악', '내용 확인', '내용 이해', '작품 이해', '세부 내용', '추론', '문맥 의미', '표현의 효과', '표현 방식', '표현 파악', '제목의 의미', '의미 파악', '감상', '주제', '주제 파악', '표현상 특징'], 'unit': r'소설|수필', 'kw': r'인물|사건|배경|서술상 특징|서술 방식|복선|갈등|소재|결말'},
    {'id': 's29', 'area': 'literature', 'tags': [], 'like': ['갈래·특징'], 'unit': r'극|희곡|수필', 'kw': r'희곡|무대|방백|독백|지시문|수필'},
    {'id': 's30', 'area': 'literature', 'tags': ['시조의 짜임', '갈래의 특성'], 'unit': r'시조|가사|향가|고려가요|악장|하여가|청산별곡|한산도|단심가|사미인곡|오우가|강호사시가|이화에|이 몸|가노라|국화야|두터비|동짓달|흥망이|찬기파랑가|서경별곡|서동요|제망매가|상춘곡|이화우', 'kw': r'시조|가사|향가|고려가요|악장|평시조|사설시조|연시조|3장 6구|초장|중장|종장|율격|향찰'},
    {'id': 's31', 'area': 'literature', 'tags': ['갈래 구분'], 'unit': r'고전 소설|춘향전|홍길동전|토끼전|심청전|박씨전|장끼전|콩쥐팥쥐전|배비장전|구운몽|장화홍련전|판소리', 'kw': r'고전 소설|판소리계|권선징악|이본|전기적|춘향|홍길동|토끼|심청|박씨|장끼|콩쥐|배비장|구운몽|장화홍련'},
    {'id': 's32', 'area': 'literature', 'tags': ['갈래', '갈래 구분', '갈래의 특성', '갈래·특징'], 'unit': r'갈래', 'kw': r'서정|서사|교술|문학 갈래|갈래'},
    {'id': 's33', 'area': 'literature', 'tags': [], 'unit': r'현대|창작', 'kw': r'현대시|현대 소설|시대|맥락|창작'},
    # ---- 독해 (reading) ----
    {'id': 's12', 'area': 'reading', 'tags': ['설명문', '논설문'], 'unit': r'설명문|논설문', 'kw': r'설명문|논설문'},
    {'id': 's13', 'area': 'reading', 'tags': ['문맥 의미', '지시 대상', '접속어', '빈칸'], 'unit': r'문맥|지시어', 'kw': r'문맥|지시어|지시 대상|대응|낱말 뜻|접속어'},
    {'id': 's14', 'area': 'reading', 'tags': ['주제', '추론', '핵심 내용', '제목'], 'unit': r'주제|추론|핵심 내용', 'kw': r'주제|추론|핵심 내용|중심 생각|제목|함축'},
    {'id': 's15', 'area': 'reading', 'tags': [], 'unit': r'낯선 개념|오버투어리즘|그린워싱|다크 패턴', 'kw': r'오버투어리즘|그린워싱|다크 패턴|낯선 개념', 'body': True},
    {'id': 's34', 'area': 'reading', 'tags': ['전개 방식', '설명 방법'], 'unit': r'설명 방식', 'kw': r'설명 방식|설명 방법|정의|예시|비교|대조|분류|인과|과정|분석'},
    {'id': 's35', 'area': 'reading', 'tags': ['주장'], 'unit': r'논증', 'kw': r'논증|주장|연역|귀납|유추|권위|근거|사례'},
    {'id': 's36', 'area': 'reading', 'tags': [], 'unit': r'글의 구조', 'kw': r'글의 구조|두괄|미괄|양괄|중괄|첫 문단|마지막 문단'},
    {'id': 's37', 'area': 'reading', 'tags': ['문맥 의미', '접속어', '지시 대상'], 'unit': r'문맥|지시어|접속어', 'kw': r'지시어|접속어|대응|생략|낱말|문맥'},
    {'id': 's38', 'area': 'reading', 'tags': ['사실과 의견', '관점 파악', '내용 적용'], 'unit': r'사실과 의견|추론과 평가', 'kw': r'사실|의견|평가|전제|함축|관점'},
    {'id': 's39', 'area': 'reading', 'tags': [], 'unit': r'매체', 'kw': r'매체|그래프|통계|자료|비율|표본|광고|통합'},
    # ---- 어휘 (vocab) ----
    {'id': 's40', 'area': 'vocab', 'tags': ['고유어', '고유어와 한자어', '한자어', '외래어'], 'unit': r'고유어|한자어|외래어|어휘의 체계', 'kw': r'고유어|한자어|외래어|혼종어|어휘의 체계'},
    {'id': 's41', 'area': 'vocab', 'tags': ['유의어', '반의어', '동음이의어', '다의어', '어휘 구분', '단위', '문맥 속 어휘', '어휘의 의미'], 'unit': r'의미 관계|다의어|동음이의어|어휘 관계', 'kw': r'다의어|동음이의어|유의어|반의어|상위어|하위어|의미 관계'},
    {'id': 's42', 'area': 'vocab', 'tags': ['관용구', '관용 표현', '관용', '속담', '사자성어', '한자성어', '고사성어'], 'unit': r'관용|속담|사자성어', 'kw': r'관용구|속담|사자성어|한자성어|관용 표현'},
    {'id': 's43', 'area': 'vocab', 'tags': ['관용구', '관용'], 'like': ['관용구', '관용'], 'unit': r'관용구', 'kw': r'관용구'},
    {'id': 's44', 'area': 'vocab', 'tags': ['속담'], 'like': ['속담'], 'unit': r'속담', 'kw': r'속담'},
    {'id': 's45', 'area': 'vocab', 'tags': ['사자성어', '한자성어', '고사성어'], 'like': ['사자성어', '한자성어', '고사성어'], 'unit': r'사자성어', 'kw': r'사자성어|한자성어|고사성어'},
    {'id': 's46', 'area': 'vocab', 'tags': ['맞춤법', '외래어 표기', '단위'], 'unit': r'표기|맞춤법', 'kw': r'맞춤법|표기|소리|형태'},
]

CSS_INSERT = QA.joinpath('v32.css').read_text(encoding='utf-8')
JS_BLOCK = QA.joinpath('v32.js').read_text(encoding='utf-8')
JS_BLOCK = JS_BLOCK.replace('/*__CARD_RULES__*/[]', json.dumps(CARD_RULES, ensure_ascii=False))


def must_replace(s, old, new, count=1, label=''):
    n = s.count(old)
    assert n == count, 'anchor %s expected %d got %d: %r' % (label, count, n, old[:80])
    return s.replace(old, new, count)


def build():
    idx = (BACKUP / 'index.html').read_text(encoding='utf-8')
    sw = (BACKUP / 'sw.js').read_text(encoding='utf-8')
    assert hashlib.sha256(idx.encode('utf-8')).hexdigest() == V31_HTML_SHA, 'v31 html hash mismatch'
    assert hashlib.sha256(sw.encode('utf-8')).hexdigest() == V31_SW_SHA, 'v31 sw hash mismatch'

    # ---------------- SW ----------------
    assert 'middle-korean-v31' in sw and '(v31)' in sw
    sw_out = sw.replace('(v31)', '(v32)').replace('middle-korean-v31', 'middle-korean-v32')
    assert 'middle-korean-v32' in sw_out and 'v31' not in sw_out

    # ---------------- CSS ----------------
    assert idx.count('</style>') == 1
    idx = must_replace(idx, '</style>', CSS_INSERT + '</style>', 1, 'style')

    # ---------------- HTML ----------------
    # 1) 퀴즈 해설 — 개념 연결 컨테이너
    old = '''          <div class="fb-more" id="fbMore" hidden></div>
          <button class="primary" id="nextBtn" type="button">다음 문제</button>'''
    new = '''          <div class="fb-more" id="fbMore" hidden></div>
          <div class="fb-concepts" id="fbConcepts" hidden></div>
          <button class="primary" id="nextBtn" type="button">다음 문제</button>'''
    idx = must_replace(idx, old, new, 1, 'fbConcepts')

    # 2) 모의고사 복습(해설) — 개념 연결 컨테이너
    old = '''          <div class="fb-more" id="exMore" hidden></div>
        </div>'''
    new = '''          <div class="fb-more" id="exMore" hidden></div>
          <div class="fb-concepts" id="exConcepts" hidden></div>
        </div>'''
    idx = must_replace(idx, old, new, 1, 'exConcepts')

    # 3) 홈 오답노트 타일 — 기존 tap(data-act="wrong") 동작 유지 + 갈래별 보드 버튼
    old = '''        <button class="bc rose half" type="button" data-act="wrong" aria-label="오답노트 다시 풀기">
          <span class="wm" aria-hidden="true">誤</span>
          <span class="seal" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
              <path d="M5.4 3.9h9L19 8.4v11.7H5.4z"/><path d="M14.2 3.9v4.5H19"/>
              <path d="M13.6 12.2l-3.4 3.4M10.2 12.2l3.4 3.4"/>
            </svg>
          </span>
          <span class="ct"><b>오답노트<span class="badge" id="wrongBadge" hidden>0</span></b><i id="wrongSub">틀린 문항 다시 풀기</i></span>
        </button>'''
    new = '''        <div class="wrong-wrap">
          <button class="bc rose half" type="button" data-act="wrong" aria-label="오답노트 다시 풀기">
            <span class="wm" aria-hidden="true">誤</span>
            <span class="seal" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
                <path d="M5.4 3.9h9L19 8.4v11.7H5.4z"/><path d="M14.2 3.9v4.5H19"/>
                <path d="M13.6 12.2l-3.4 3.4M10.2 12.2l3.4 3.4"/>
              </svg>
            </span>
            <span class="ct"><b>오답노트<span class="badge" id="wrongBadge" hidden>0</span></b><i id="wrongSub">틀린 문항 다시 풀기</i></span>
          </button>
          <button class="wrong-board-btn" type="button" data-act="wrongboard" aria-label="오답노트 갈래별로 보기">갈래별 ›</button>
        </div>'''
    idx = must_replace(idx, old, new, 1, 'wrongtile')

    # 4) 결과 화면 — 갈래별 약점 복습 섹션
    old = '''    <div id="missWrap" hidden>
      <div class="miss-head"><h2>틀린 문항</h2><small id="missCount">0</small></div>
      <div id="missList"></div>
    </div>
  </section>'''
    new = '''    <div id="missWrap" hidden>
      <div class="miss-head"><h2>틀린 문항</h2><small id="missCount">0</small></div>
      <div id="missList"></div>
    </div>
    <div id="weakWrap" class="weak-wrap" hidden>
      <div class="weak-card">
        <div class="weak-head"><h2>갈래별 약점 복습</h2><small id="weakCount"></small></div>
        <p class="weak-lead">틀린 문항을 갈래별로 묶었습니다. 갈래를 고르면 바로 다시 풀고, 오프라인 A4 복습지 PDF로 인쇄·공유할 수 있어요.</p>
        <div id="weakList"></div>
        <div class="weak-foot">
          <button class="weak-btn pdf" id="weakPdfAll" type="button">틀린 문항 전체 복습지 PDF</button>
          <button class="weak-btn" id="weakBoardBtn" type="button">오답 노트 갈래별로 보기</button>
        </div>
      </div>
    </div>
  </section>'''
    idx = must_replace(idx, old, new, 1, 'weakWrap')

    # 5) 오답 노트 보드 뷰 (hub 섹션 뒤)
    old = '''    <div id="hubBody"></div>
  </section>

</div>'''
    new = '''    <div id="hubBody"></div>
  </section>

  <section id="wrongBoard" class="view" hidden>
    <div class="qtop">
      <button class="qback" id="wbBack" type="button" aria-label="홈으로">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>
      </button>
      <div class="qmeta"><b>오답 노트</b><span id="wbMeta">갈래별 약점 복습</span></div>
    </div>
    <div id="wbBody"></div>
  </section>

  <p class="v32-toast" id="v32Toast" role="status" hidden></p>

</div>'''
    idx = must_replace(idx, old, new, 1, 'wrongBoard')

    # 6) 개념 카드 시트 (termSheet 앞에 두어야 termSheet가 위로 열린다)
    old = '''<div class="sheet-wrap" id="termSheet" hidden>'''
    new = '''<div class="sheet-wrap" id="cardSheet" hidden>
  <div class="sheet-bd" data-close="card"></div>
  <div class="sheet card-sheet" role="dialog" aria-modal="true" aria-label="개념 카드">
    <div class="sheet-grab"></div>
    <div class="sheet-head">
      <span class="cat-chip" id="cardSheetCat">개념 카드</span>
      <button class="sheet-x" id="cardSheetClose" type="button" aria-label="닫기">×</button>
    </div>
    <div id="cardSheetBody"></div>
    <button class="card-sheet-back" id="cardSheetBack" type="button">해설로 돌아가기</button>
  </div>
</div>

<div class="sheet-wrap" id="termSheet" hidden>'''
    idx = must_replace(idx, old, new, 1, 'cardSheet')

    # ---------------- JS (기존 함수 소폭 연결) ----------------
    # showView — wrongBoard 토글
    old = '''    hubView.hidden = name !== 'hub';
    window.scrollTo(0,0);'''
    new = '''    hubView.hidden = name !== 'hub';
    var wbv = document.getElementById('wrongBoard');
    if(wbv) wbv.hidden = name !== 'wrongboard';
    window.scrollTo(0,0);'''
    idx = must_replace(idx, old, new, 1, 'showView')

    # choose — 해설에 개념 연결 표시
    old = '''    showFurther(q);
    feedback.hidden = false;'''
    new = '''    showFurther(q);
    if(MK32) MK32.showFeedbackLinks(q);
    feedback.hidden = false;'''
    idx = must_replace(idx, old, new, 1, 'choose')

    # renderQuestion — 개념 연결 초기화
    old = '''    fbMore.innerHTML = '';
    fbMore.hidden = true;
    nextBtn.textContent = (session.i === session.list.length - 1) ? '결과 보기' : '다음 문제';'''
    new = '''    fbMore.innerHTML = '';
    fbMore.hidden = true;
    if(MK32) MK32.clearFeedbackLinks();
    nextBtn.textContent = (session.i === session.list.length - 1) ? '결과 보기' : '다음 문제';'''
    idx = must_replace(idx, old, new, 1, 'renderQuestion')

    # finish — weak 만점 문구
    old = '''      else if(session.kind === 'mock') msg = '만점입니다! 오늘의 10문제를 모두 맞혔어요. 이 기세 그대로 다음 문제에도 도전해 보세요.';'''
    new = '''      else if(session.kind === 'weak') msg = '만점입니다! 이 갈래의 약점을 모두 정복했어요. 맞힌 문항은 오답 노트에서 바로 사라집니다.';
      else if(session.kind === 'mock') msg = '만점입니다! 오늘의 10문제를 모두 맞혔어요. 이 기세 그대로 다음 문제에도 도전해 보세요.';'''
    idx = must_replace(idx, old, new, 1, 'finish-msg')

    # finish — 다시 버튼 문구
    old = '''    againBtn.textContent = (session.kind === 'mock') ? '10문제 다시' :
      (session.kind === 'wrong' ? '오답 노트 다시' :
      (session.kind === 'unit' ? '같은 단원 다시' :
      (session.kind === 'random' ? '랜덤 다시' : '같은 영역 다시')));'''
    new = '''    againBtn.textContent = (session.kind === 'mock') ? '10문제 다시' :
      (session.kind === 'wrong' ? '오답 노트 다시' :
      (session.kind === 'weak' ? '이 갈래 다시' :
      (session.kind === 'unit' ? '같은 단원 다시' :
      (session.kind === 'random' ? '랜덤 다시' : '같은 영역 다시'))));'''
    idx = must_replace(idx, old, new, 1, 'finish-again')

    # finish — 약점 복습 섹션 렌더
    old = '''    wrongBtn.hidden = missed.length === 0;
    reviewBtn.hidden = true;
    againBtn.textContent = (session.kind === 'mock') ? '10문제 다시' :'''
    new = '''    wrongBtn.hidden = missed.length === 0;
    reviewBtn.hidden = true;
    if(MK32) MK32.onFinish(missed, session);
    againBtn.textContent = (session.kind === 'mock') ? '10문제 다시' :'''
    idx = must_replace(idx, old, new, 1, 'finish-weak')

    # againBtn — weak 재시작
    old = '''    else if(cfg.kind === 'unit') startUnit(cfg.areaId, cfg.gi);
    else if(cfg.kind === 'random') startAreaRandom(cfg.areaId, cfg.n || 5);'''
    new = '''    else if(cfg.kind === 'unit') startUnit(cfg.areaId, cfg.gi);
    else if(cfg.kind === 'random') startAreaRandom(cfg.areaId, cfg.n || 5);
    else if(cfg.kind === 'weak'){ if(MK32) MK32.startWeakByIds(cfg.ids || []); }'''
    idx = must_replace(idx, old, new, 1, 'again-weak')

    # showExamResult — 약점 복습 섹션 렌더
    old = '''    session = {
      kind:'exam', label:exam.label, list:exam.list, correct:got, missed:exam.missed.slice(),
      answers:[], replay:{kind:'exam', gi:exam.gi, round:exam.round}, startedAt:exam.startedAt
    };
    showView('result');'''
    new = '''    session = {
      kind:'exam', label:exam.label, list:exam.list, correct:got, missed:exam.missed.slice(),
      answers:[], replay:{kind:'exam', gi:exam.gi, round:exam.round}, startedAt:exam.startedAt
    };
    if(MK32) MK32.onFinish(missed, session);
    showView('result');'''
    idx = must_replace(idx, old, new, 1, 'examresult-weak')

    # renderExamQuestion — 모의고사 해설에 개념 연결
    old = '''      exMore.innerHTML = fh;
      exMore.hidden = !fh;
      exFeedback.hidden = false;
    } else {
      exFeedback.hidden = true;
      exMore.innerHTML = '';
    }'''
    new = '''      exMore.innerHTML = fh;
      exMore.hidden = !fh;
      if(MK32) MK32.showExamLinks(q);
      exFeedback.hidden = false;
    } else {
      exFeedback.hidden = true;
      exMore.innerHTML = '';
      if(MK32) MK32.clearExamLinks();
    }'''
    idx = must_replace(idx, old, new, 1, 'examreview-links')

    # 홈 영역 클릭 — wrongboard
    old = '''    else if(act === 'wrong'){
      var items = wrongItems();
      if(!items.length){ toast('아직 오답이 없습니다. 영역 학습에서 틀린 문항이 여기에 모입니다.'); return; }
      startWrong(items);
    }'''
    new = '''    else if(act === 'wrong'){
      var items = wrongItems();
      if(!items.length){ toast('아직 오답이 없습니다. 영역 학습에서 틀린 문항이 여기에 모입니다.'); return; }
      startWrong(items);
    }
    else if(act === 'wrongboard'){ if(MK32) MK32.openWrongBoard(); }'''
    idx = must_replace(idx, old, new, 1, 'home-wrongboard')

    # .sheet-bd 닫기 — card
    old = '''      else if(which === 'examConfirm') NAV.dismiss(closeExamConfirm);
    });
  });'''
    new = '''      else if(which === 'examConfirm') NAV.dismiss(closeExamConfirm);
      else if(which === 'card'){ NAV.dismiss(function(){ if(MK32) MK32.closeCard(); }); }
    });
  });'''
    idx = must_replace(idx, old, new, 1, 'sheetbd-card')

    # Escape — card sheet
    old = '''      if(examConfirm && !examConfirm.hidden){ NAV.dismiss(closeExamConfirm); return; }
      closeTerm(); closePicker();'''
    new = '''      if(examConfirm && !examConfirm.hidden){ NAV.dismiss(closeExamConfirm); return; }
      var csEsc = document.getElementById('cardSheet'); if(csEsc && !csEsc.hidden){ if(MK32) MK32.closeCard(); return; }
      closeTerm(); closePicker();'''
    idx = must_replace(idx, old, new, 1, 'esc-card')

    # closeAllSheets — card
    old = '''    else if(unitSheet && !unitSheet.hidden) closePicker();
    else if(termSheet && !termSheet.hidden) closeTerm();
  }'''
    new = '''    else if(unitSheet && !unitSheet.hidden) closePicker();
    else if(termSheet && !termSheet.hidden) closeTerm();
    var csAll = document.getElementById('cardSheet'); if(csAll && !csAll.hidden) csAll.hidden = true;
  }'''
    idx = must_replace(idx, old, new, 1, 'closeAllSheets')

    # v32 블록 삽입 — 부트 섹션(/* ---------- 시작 ---------- */) 앞
    anchor = '  /* ---------- 시작 ---------- */'
    assert idx.count(anchor) == 1
    idx = idx.replace(anchor, JS_BLOCK + '\n' + anchor, 1)

    # ---------------- 저장 ----------------
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'index.html').write_text(idx, encoding='utf-8')
    (OUT / 'sw.js').write_text(sw_out, encoding='utf-8')
    h_html = hashlib.sha256(idx.encode('utf-8')).hexdigest()
    h_sw = hashlib.sha256(sw_out.encode('utf-8')).hexdigest()
    print('built index.html:', len(idx.encode('utf-8')), h_html)
    print('built sw.js     :', len(sw_out.encode('utf-8')), h_sw)


if __name__ == '__main__':
    build()
