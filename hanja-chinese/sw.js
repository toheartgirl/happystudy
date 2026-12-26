/* 한자 · 사자성어 · 중국어 — service worker
   범위: /happystudy/hanja-chinese/

   2026-12-26 v39.1 (이슈 #3 Codex v39 재검수 R39-01 P2 · R39-02 P2 수정)
   · R39-01: 來·從·坐 상세의 글자 구성·자원 이야기·연상 팁에 있던 从의 잘못된 훈 7곳을 '좇을 종'으로 교정.
   · R39-02: 사자성어 苦盡甘來 구분 팁의 '내(來)'를 읽기 '고진감래'·훈음 '올 래'에 맞춰 '래(來)'로 통일.
     모의고사 완성형 사자성어 문항(苦盡甘□) 해설에도 성어 해설(구분 팁·유래)을 함께 붙인다.
   · 화면 동작·저장 키·캐시 목록(49건)은 v39와 같고, 캐시 이름만 hanja-chinese-v39.1로 올렸다.

   2026-12-23 v39 (이슈 #3 Codex v38 재검수 R38-01 P3 · R38-02 P2 수정)
   · R38-01: 글자 구성·자원 이야기·연상 팁에 남아 있던 IDS 기호(⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻)와
     희귀 확장 한자(CJK Ext-A/B/C…·호환 한자) 136종 209자를 기본 한자와 한글 상하/좌우 결합 풀이로 교체
     (예: 對 '⿱业𦍌 + 寸(마디 촌)' → '业과 羊(양 양)이 위아래로 합쳐진 부분 + 寸(마디 촌)'),
     밥식변 획수 안내의 飠도 飠로 교체.
   · R38-02: 사자성어 苦盡甘來 해설의 '쓴다 → 다하다 → 달다 → 온다'를
     '쓴 것이 다하면 단 것이 온다'로 통일하고, 適材適所·他山之石·小貪大失·苦 해설의 '쓴다/쓰다' 중의 표현을 정리.
   · 화면 동작·저장 키·캐시 목록(49건)은 v38과 같고, 캐시 이름만 hanja-chinese-v39로 올렸다.

   2026-12-23 v38 (문제·해설·UI 품질 고도화)
   · 자동 1,500자 자원 풀이·연상 팁을 사실에 맞게 다시 썼다 — 소리가 정확히 같은 부품일 때만 '소리를 빌려온'으로 안내,
     부수의 뜻으로 뜻을 짐작하게 하고, 분해 표기 오류(⑤·⿱ 등) 38자 정리, 占·陳 훈의 공백 오타 수정.
   · 퀴즈 오답 보기: 같은 소리(동음) → 닮은 글자(쌍둥이) → 같은 부수 → 비슷한 획수 순으로 고른다.
     훈음 퀴즈·모의고사에서 같은 훈음을 가진 글자가 정답과 함께 보기에 들어가던 중복 정답을 막았다.
   · 오답 해설 카드: 부수 원리·자원 이야기·기억 팁·활용 어휘(8~6급 300자는 뜻·예문, 나머지는 글자 뜻으로 낱말 풀이)를 보여 준다.
     사자성어는 뜻풀이·구분 팁·유래 이야기·예문 2·비슷한 말까지, 모의고사 해설 시트에도 같은 깊은 해설을 붙였다.
   · UI: --ink-3·--gold 대비를 4.5:1 이상으로 올리고(라이트·다크), 보드·퀴즈 보기·피드백·상세 카드의 글자 위계와
     터치 영역(보드·칩·해설 링크·시트 버튼 ≥44px)을 정돈했다. 한지 배경·화면 구조·저장 키·캐시 목록(49건)은 그대로다.
   · 캐시 이름만 hanja-chinese-v38로 올렸다.

   2026-12-22 v37 (이슈 #3 Codex v36 재검수 R36-01 P3 — 저장 실패 오류 상자와 중복 하단 알림)
   · 제출 저장 실패 안내 상자(#exSaveFailBox)가 이미 보이면 같은 내용을 되풀이하는 하단 토스트를 생략하고,
     앞서 떠 있던 알림도 내려 320×568·390×844에서 [다시 제출]·[계속 풀기/모의고사로 돌아가기] 두 버튼 문구를
     가림 없이 즉시 읽을 수 있게 한다. 오류 상자(차단 제출 안내 포함)를 못 띄웠을 때만 토스트로 알린다.
   · 화면 동작·저장 키·캐시 목록(49건)은 v36과 같고, 캐시 이름만 hanja-chinese-v37로 올렸다.

   2026-12-21 v36 (급수별 정복률 보드 · 오프라인 A4 한자 쓰기·복습지 PDF)
   · 급수 정복률 보드(#page-board): 8~3급 1,800자의 익힘·약점·남음 글자를 급수별 막대로 한눈에 보고,
     약한 급수·약점 한자를 카드·약점 집중 복습·A4 연습지 PDF로 바로 연결한다(홈 배너·한자 탭 圖 버튼·약점 허브 PDF 버튼).
   · A4 한자 쓰기 연습지 PDF(순수 JS — 캔버스 렌더 + 자체 PDF 조립): 급수(8~3급 · 안 외운 글자·약점 먼저/책 차례대로/12·24·30자) ·
     약점 한자 · 오늘의 한자를 골라 훈·음·획수·부수·자원 요약과 흐린 회색 따라쓰기 칸(田자 격자) 연습지 +
     정답·뜻풀이(자원·연상·활용 어휘)를 오프라인에서 PDF로 만든다. 글자 도형은 앱의 필순 SVG 경로(Path2D)로 그린다.
   · 새 저장 키 없음(hj.weak.v1·hj.learned·hj.wrong 그대로). v35의 약점 복습·혼동 한자·v34의 제출 트랜잭션·다중 탭 격리·
     이중 필순·중국어 음원은 그대로 보존한다.
   · 캐시 이름만 hanja-chinese-v36으로 올렸다(파일 목록 49건·동작 원칙은 v35와 같다).

   2026-12-21 v35 (약점 집중 복습 · 혼동 한자 연계 · 사자성어·활용 어휘 예문/뜻풀이 보강)
   · 약점 집중 복습: 오답노트(틀린 것·‘조금 헷갈렸어요’)와 플래시카드 ‘다시 볼래요’(새 키 hj.weak.v1)를 모아
     뜻·음 퀴즈 → 필순 따라 쓰기로 이어 주는 복습 동선(홈 배너·오답노트·퀴즈 결과·플래시 완료에서 진입).
     약점 퀴즈에서 맞힌 글자는 약점 목록과 오답노트에서 지운다(기존 오답노트 저장 키 hj.wrong 그대로).
   · 혼동 한자 연계: 헷갈리는 한자 54쌍(150자)을 퀴즈 피드백·오답 노트·상세 시트·사자성어 카드·따라 쓰기에서
     비교 시트로 바로 연다(글자 카드·따라 쓰기·전체 54쌍으로 연결).
   · 콘텐츠 보강: 사자성어 100개 유의어/반의어 오류·빈 구분 팁 2개·짧은 뜻풀이/예문·중복 예문 정리,
     활용 어휘 900개 중 짧은 뜻·예문과 부적절한 어휘(매춘 등) 교체.
   · v34의 제출 저장 트랜잭션(R32-01~05)·다중 탭 격리(hj.exam2.pending.v3)·구 탭 잠금·이중 필순·중국어 음원
     (data-audio-zh.js·zh-chunk 24조각)은 그대로 보존한다.
   · 캐시 이름만 hanja-chinese-v35로 올렸다(파일 목록 49건·동작 원칙은 v34와 같다).

   2026-12-21 v34 (이슈 #3 Codex v32·v33 재검수 R32-01~05·R33-01·R32-04 — 제출 저장 트랜잭션·오답 안내 일치·구 탭 잠금·혼합 버전 격리·사자성어 훈음·밥식변 안내)
   · R32-01·R32-02: 시험 제출을 하나의 트랜잭션으로 저장한다 — 이력·최고 기록·배지·오답노트·done·submitted를 모두 쓰고 다시 읽어 확인하고,
     하나라도 실패하면 손대기 전 값으로 되돌려 pending(submitted=false)을 그대로 둔다. 실패 안내와 다시 제출 버튼을 보여 주고,
     '오답노트에 담았어요'는 실제 저장을 확인한 건수만 표시한다.
   · R32-03: 다른 탭의 최신 저장을 storage 이벤트로 보면 그 즉시 시험 화면을 다시 그려 입력을 잠그고(선택지·쓰기·병음칸·어순 버튼),
     잠깐 뜨는 알림이 사라진 뒤에도 남는 잠금 띠에 '최신 답안으로 전환'·'새로고침'을 둔다.
   · R32-05: 새 형식의 시험 임시 저장을 'hj.exam2.pending.v3'로 격리하고 구 키('hj.exam2.pending')에는 미러만 쓴다.
     구버전(v31~v33) 탭이 열린 채 주기 저장·새로고침을 해도 새 답안·제출 표식을 덮어쓰지 못한다. 구 키에만 답안이 있으면 새 키로 옮긴다.
   · R33-01: 사자성어 100개 글자 풀이에 빠진 25개 성어 31자리를 성어 전용 훈음 사전(IDIOM_HUN·IDIOM_HUN_CTX)으로 채우고,
     그럼에도 찾지 못한 글자는 '훈음 미등록'으로 노출한다.
   · R32-04: 밥식변 글자의 획수 안내가 한국 정자 飠 9획 · 중국 번체 飠 8획 · 중국 간체 饣 3획을 모두 구분해 적는다.
   · PBT 지우기: 지우기는 필기와 함께 자기 채점(○/×)도 지운다(빈 답안이 ○로 남지 않게).
   · 캐시 이름만 hanja-chinese-v34로 올렸다(파일 목록 49건·동작 원칙은 v33과 같다).

   2026-12-21 v33 (깊은 학습 콘텐츠 — 자원 이야기·연상 팁·실생활 활용 어휘·사자성어 유의어/반의어/구분 팁·헷갈리는 한자)
   · data-deep.js 추가(PRECACHE 49건): 1,800자 자원 풀이(o)·연상 팁(t)·글자 구성(c), 8~6급 300자 실생활 활용 어휘 3개(뜻·예문),
     사자성어 100개 유래 이야기·출전·유의어·반의어·구분 팁·예문 2, 헷갈리는 한자 54(모양이 닮은 짝·소리가 같은 짝).
   · index.html: 상세 시트의 육서 칸에 글자 구성·자원 이야기·연상 팁, 한국어 활용을 뜻·예문 카드로 표시, 사자성어 카드에
     글자 풀이·유의어·반의어·구분 팁·출처, 쌍둥이 한자에 갈래 배지. 기존 1,800자·이중 획순·음원·시험 로직은 그대로다.
   · 캐시 이름만 hanja-chinese-v33으로 올렸다(파일 목록에 data-deep.js 1건 추가).

   2026-12-20 v32 (이슈 #3 Codex v31 재검수 R31-01~03 — 여러 탭 저장 차단·병음 초안 보존·획수 비교 대상 일치)
   · R31-01: 시험 임시 저장에 시도 ID(attemptId)·단조 증가 저장 차수(rev)·제출 완료(submitted)와 done 레지스트리를 둔다.
     저장 전에 저장소의 rev 를 대조하고 storage 이벤트로 다른 탭의 저장·제출을 보면 이전 탭의 저장·재개·재제출을 막는다.
     같은 시도 ID 는 한 번만 기록한다(제출 시 저장본을 submitted 표시로 남겨 다른 탭·새로고침이 알 수 있게).
   · R31-02: HSK IBT 병음 입력 초안(draft)을 문항별로 빈 문자열까지 저장한다 — 다음/이전 이동·새로고침 뒤에도 확정 답과 별도로 최신 입력이 남는다.
   · R31-03: HSK 획순 안내의 획수 비교 대상을 실제 화면(한국 정자 ↔ 중국 간체)에 맞춘다.
     STROKE_CMP 설명이 중국 번체(為) 기준일 때 간체(为) 비교에 그대로 쓰이면 '획수는 같아요'(12 vs 4)가 잘못 붙던 문제를 고치고,
     중국 번체 為 만 12획임을 참고로 분명히 밝힌다(因为·认为·为·为了·以为 · 대조군 沒·丟).
   · 캐시 이름만 hanja-chinese-v32으로 올렸다(파일 목록·동작 원칙은 v31과 같다).

   2026-12-20 v31 (이슈 #3 Codex v30 재검수 7건 — 시험 병음 성조·새로고침 자동 저장·한국 정자 문맥·빈 획·자형 안내)
   · R30-01: HSK IBT 병음 후보를 음절별 성조로 비교한다(yǐjīng·jīdàn·xuéshēng 같은 붙여 쓴 병음을 표준 음절 목록으로 끊는다).
   · R30-02: 시험 중 답·이동·입력·필기 때 답안을 자동 저장하고, 새로고침·탭 종료 때도 보존한다.
     새 버전 안내의 '새로고침'은 진행 중인 시험 답안을 먼저 저장해 읽히는지 확인한 뒤에만 갱신한다.
   · 17:19 ①: HSK 단어 필순에서 단어·글자 위치에 따른 한국 정자를 쓴다(头发→髮, 表演→表, 干→幹, 了解→瞭 …).
   · 17:19 ②: 한국 획순에서 길이 0 이던 중심선 4개(警·觀·荷·署) 복구 — data-strokes-kr.js 보정 · 같은 획순인데 order로 잘못 든 44자 정리.
   · 17:19 ③④⑤: 한국 자형 획순 자료가 없는 글자(晩·玆·HSK 晚·麪)는 같은 자료를 보여 준다고 그대로 안내,
     사전 획수가 없는 정자(雞·餃·媽 …)는 애니메이션 획수임을 구분 표기, 획수가 같으면 '자형은 다르고 획수는 같아요'로 분기.
   · R30-03: 따라 쓰기 '다시 연습할래요' 뒤 가이드 버튼 문구·aria-pressed·실제 표시를 일치.
   · 캐시 이름만 hanja-chinese-v31으로 올렸다(파일 목록·동작 원칙은 v30과 같다).

   2026-12-19 v30 (따라 쓰기 가이드·정답 겹쳐 보기 글자체를 필순 SVG와 통일)
   · ③ 따라 쓰기의 .wrguide(가이드)·.wrtrue(정답 겹쳐 보기)를 시스템 글꼴 텍스트에서
     필순 애니메이션과 같은 SVG 붓글씨 경로(strokeResolve의 D.s·D.c)로 그린다.
     필순 자료가 이미 있으면 즉시, 없으면 loadStrokeAll()이 끝나는 대로 교체(오프라인 실패 때만 텍스트 fallback).
   · 필순 보기의 🇰🇷 한국 획순 ↔ 🇨🇳 중국 획순 탭을 바꾸면 가이드·정답 겹쳐 보기·① 획순 힌트도 같은 기준 자형으로 따라 바뀐다.
   · 중국어 발음 스프라이트를 재빌드했다: 클립마다 뒤에 순수 무음 180ms(인접 클립 간격 179ms 이상 검증),
     Web Audio decodeAudioData 메모리 때문에 클립 경계에서 자른 작은 조각 24개(assets/zh-chunk-01..24.mp3, 각 ≈0.4MB)로 분할.
     PRECACHE가 zh-sprite-1·2.mp3 2건 → zh-chunk-01..24.mp3 24건으로 바뀐다.
   · 캐시 이름만 hanja-chinese-v30으로 올렸다(파일 목록·동작 원칙은 v29와 같다).

   2026-12-18 v29 (중국어 발음 오프라인 스프라이트 + 풀스크린 플래시카드)
   · data-audio-zh.js(발음 인덱스) · assets/zh-sprite-1.mp3 · zh-sprite-2.mp3(중국어 음성 스프라이트,
     미니앱 파일당 5MB 제한 때문에 3.8MB씩 둘로 나눔)를 PRECACHE에 넣어 오프라인에서도 모든 🔊 발음이 선다(프리캐시 25건).
   · <audio>의 Range 요청은 캐시에 저장된 같은 파일을 잘라 206으로 답한다(구간 이동이 확실하게).
   · 캐시 이름만 hanja-chinese-v29로 올렸다(그 밖의 동작 원칙은 v26과 같다).

   2026-12-18 v27 (한국·중국 이중 획순 애니메이션)
   · 데이터 추가: data-strokes-kr.js(한국 획순, 차이 나는 글자만) · data-stroke-info.js(글자별 차이 안내)
   · 두 파일 모두 PRECACHE에 넣어 오프라인에서도 한국·중국 획순을 모두 볼 수 있게 한다.
   · 캐시 이름만 hanja-chinese-v27로 올렸다(내용·버전 불변 원칙은 v26과 같다).

   2026-12-18 v26 (P1-OFFLINE 후속 — 버전별 불변 캐시)
   · 캐시는 이 버전 하나만 담는다(hanja-chinese-v26). 설치할 때 저장한 필수 파일이
     이 버전의 유일한 사본이고, 설치가 끝난 뒤에는 어떤 요청도 이 캐시의 파일을
     덮어쓰지 않는다 → 구버전 캐시에 새 파일이, 새 캐시에 구버전 파일이 섞이지 않는다.
   · 캐시 조회는 전역 caches.match가 아니라 이 버전 캐시의 cache.match로만 한다.
     (전역 조회는 다른 버전 캐시의 index.html을 집어 와 화면과 데이터 버전이 갈라졌다)
   · 페이지(navigation)는 네트워크 우선이지만 받은 HTML을 캐시에 저장하지 않는다.
     저장하면 새 버전 HTML이 구버전 데이터·화면과 섞인다. 오프라인에서는 설치 때
     저장한 이 버전의 index.html로만 연다.
   · 정적 파일도 이 버전 캐시에 없을 때만 네트워크에서 받는다(덮어쓰기 없음).
     파일을 고칠 때는 반드시 CACHE 이름을 함께 올린다.
   · 새 버전이 활성화되면 열린 화면에 알림을 보낸다(HJ_SW_ACTIVE). 자동 새로고침은
     하지 않는다 — 시험·학습 중에 화면이 튕기지 않게, 새로고침은 사용자가 고른다.

   2026-12-17 v24 (P1-OFFLINE 수정)
   · install: 필수 파일을 하나라도 저장하지 못하면(catch로 삼키지 않고) install을 실패시킨다.
     그러면 브라우저가 새 워커를 버리고 기존 정상 워커·캐시를 그대로 둔다.
   · activate: 새 캐시에 필수 파일이 전부 들어 있는지 확인한 뒤에만 구버전 캐시를 지운다.
   · install에서 이미 받은 파일을 activate에서 다시 받지 않는다(중복 다운로드 제거).
   · 캐시 목록에서 디렉터리 주소(BASE)를 뺐다. index.html과 같은 파일을 두 번 받던 중복이다.
*/
const BASE = '/happystudy/hanja-chinese/';
const CACHE = 'hanja-chinese-v39.1';
const CACHE_PREFIX = 'hanja-chinese-';
const PRECACHE = [
  // index.html을 가장 먼저 — 저장 공간이 모자라 실패하더라도 오프라인 페이지부터 확보한다
  BASE + 'index.html',
  BASE + 'manifest.webmanifest',
  BASE + 'icons/icon-192.png',
  BASE + 'icons/icon-512.png',
  // 2026-12-14: 홈 '한자 아지트' 3D 장면·카드 아이콘·폰트도 오프라인에 남긴다
  BASE + 'assets/scene-cat-c.webp',
  BASE + 'assets/icon-books.webp',
  BASE + 'assets/icon-pad.webp',
  BASE + 'assets/icon-scroll.webp',
  BASE + 'assets/icon-racer.webp',
  // HS-25: CSS가 요청하는 .woff와 사전 저장 경로를 맞춘다(오프라인에서 글꼴 누락)
  BASE + 'fonts/jua-400.woff',
  BASE + 'fonts/black-han-sans.woff',
  // 2026-12-19(v30): 간체·중국어 글자 서브셋(Noto Serif CJK KR 3,234자 · OFL) — 안드로이드 간체자 ☒ 깨짐 방지
  BASE + 'fonts/hanja-zh.woff2',
  // 2026-12-15(v18): 1,800자·어문회 배정 범위·약자·HSK 3.0 1,000단어·모의고사 데이터도 오프라인에 남긴다
  BASE + 'data-hanja.js',
  BASE + 'data-official.js',
  BASE + 'data-yakja.js',
  BASE + 'data-hsk.js',
  BASE + 'data-exam.js',
  BASE + 'data-rest.js',
  // 2026-12-21(v33): 자원 풀이·연상 팁·실생활 활용 어휘(뜻·예문)·사자성어 보강·헷갈리는 한자 54 — 오프라인에도 남긴다
  BASE + 'data-deep.js',
  // 2026-12-17(v21): 오프라인 필순(획순) 애니메이션 데이터 + 라이선스 원문
  BASE + 'data-strokes.js',
  // 2026-12-18(v27): 한국 획순(차이 나는 글자만) + 글자별 차이 안내
  BASE + 'data-strokes-kr.js',
  BASE + 'data-stroke-info.js',
  BASE + 'ARPHICPL.TXT',
  BASE + 'ARPHICPL.js',
  // 2026-12-19(v30): 중국어 발음 스프라이트 재빌드 — 클립 사이 무음 180ms · 작은 조각 24개(각 ≈0.4MB, 합 9.9MB)
  BASE + 'data-audio-zh.js',
  BASE + 'assets/zh-chunk-01.mp3',
  BASE + 'assets/zh-chunk-02.mp3',
  BASE + 'assets/zh-chunk-03.mp3',
  BASE + 'assets/zh-chunk-04.mp3',
  BASE + 'assets/zh-chunk-05.mp3',
  BASE + 'assets/zh-chunk-06.mp3',
  BASE + 'assets/zh-chunk-07.mp3',
  BASE + 'assets/zh-chunk-08.mp3',
  BASE + 'assets/zh-chunk-09.mp3',
  BASE + 'assets/zh-chunk-10.mp3',
  BASE + 'assets/zh-chunk-11.mp3',
  BASE + 'assets/zh-chunk-12.mp3',
  BASE + 'assets/zh-chunk-13.mp3',
  BASE + 'assets/zh-chunk-14.mp3',
  BASE + 'assets/zh-chunk-15.mp3',
  BASE + 'assets/zh-chunk-16.mp3',
  BASE + 'assets/zh-chunk-17.mp3',
  BASE + 'assets/zh-chunk-18.mp3',
  BASE + 'assets/zh-chunk-19.mp3',
  BASE + 'assets/zh-chunk-20.mp3',
  BASE + 'assets/zh-chunk-21.mp3',
  BASE + 'assets/zh-chunk-22.mp3',
  BASE + 'assets/zh-chunk-23.mp3',
  BASE + 'assets/zh-chunk-24.mp3',
];

const shortName = (url) => String(url).replace(BASE, '');

/* 이 버전 캐시만 연다 — 다른 버전 캐시는 읽지도 쓰지도 않는다 */
function openVersionCache() {
  return caches.open(CACHE);
}

/* 이 버전 캐시에서만 찾는다 (전역 caches.match 금지) */
async function matchVersion(req) {
  try {
    const cache = await openVersionCache();
    return (await cache.match(req)) || null;
  } catch (e) {
    return null;
  }
}

/* 캐시에 없는 필수 파일 목록 */
async function missingFiles() {
  let cache;
  try {
    cache = await caches.open(CACHE);
  } catch (e) {
    return PRECACHE.slice();
  }
  const missing = [];
  for (const url of PRECACHE) {
    let hit = null;
    try { hit = await cache.match(url); } catch (e) { hit = null; }
    if (!hit) missing.push(url);
  }
  return missing;
}

/* 필수 파일 저장 — 하나라도 실패하면 예외를 던진다(성공으로 넘기지 않는다) */
async function precache() {
  let existed = false;
  try { existed = await caches.has(CACHE); } catch (e) { existed = false; }
  const cache = await caches.open(CACHE);
  const failed = [];
  let lastErr = null;
  for (const url of PRECACHE) {
    try {
      await cache.add(new Request(url, { cache: 'reload' }));
    } catch (e) {
      failed.push(shortName(url));
      lastErr = e;
    }
  }
  if (failed.length) {
    // 이번 install에서 새로 만든 반쪽 캐시는 남기지 않는다.
    // (이미 있던 캐시 = 구버전이 쓰던 정상 캐시는 건드리지 않는다)
    if (!existed) {
      try { await caches.delete(CACHE); } catch (e) {}
    }
    const err = new Error('필수 파일 저장 실패 ' + failed.length + '/' + PRECACHE.length
      + ': ' + failed.join(', ') + (lastErr && lastErr.name ? ' (' + lastErr.name + ')' : ''));
    err.failed = failed;
    err.cacheDeleted = !existed;
    throw err;
  }
  return PRECACHE.length;
}

/* 앱 화면에 '오프라인 저장 실패'를 알린다 — 조용히 넘어가면 아이는 오프라인에서 빈 화면을 만난다 */
async function notifyClients(payload) {
  try {
    const list = await self.clients.matchAll({ includeUncontrolled: true, type: 'window' });
    for (const c of list) {
      try { c.postMessage(payload); } catch (e) {}
    }
  } catch (e) {}
  try { console.warn('[hanja-sw]', payload.type, payload.message || '', payload.failed || ''); } catch (e) {}
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    try {
      await precache();
    } catch (e) {
      // install을 실패시킨다 → 새 워커는 버려지고, 지금 쓰던 정상 워커와 캐시가 그대로 남는다
      await notifyClients({
        type: 'HJ_SW_PRECACHE_FAIL',
        stage: 'install',
        failed: e.failed || [],
        message: String(e.message || e)
      });
      throw e;
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    // 새 캐시가 필수 파일을 모두 갖췄을 때만 구버전 캐시를 지운다
    let missing = await missingFiles();
    if (missing.length) {
      try { await precache(); } catch (e) {}
      missing = await missingFiles();
    }
    if (missing.length) {
      await notifyClients({
        type: 'HJ_SW_PRECACHE_FAIL',
        stage: 'activate',
        failed: missing.map(shortName),
        message: '새 캐시가 불완전해 구버전 캐시를 지우지 않았습니다: ' + missing.map(shortName).join(', ')
      });
      // 활성화를 실패시켜 구버전 워커·캐시를 그대로 둔다
      throw new Error('activate 중단 — 새 캐시 불완전(' + missing.map(shortName).join(', ') + ')');
    }
    const keys = await caches.keys();
    await Promise.all(keys
      .filter((k) => k !== CACHE && k.indexOf(CACHE_PREFIX) === 0)
      .map((k) => caches.delete(k)));
    await self.clients.claim();
    // 열린 화면에는 '새 버전 준비됨'만 알린다. 새로고침은 화면(사용자)이 고른다.
    await notifyClients({ type: 'HJ_SW_ACTIVE', cache: CACHE });
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  // 페이지 이동: 네트워크 우선(2.5초), 실패하면 이 버전 캐시의 index.html.
  // 네트워크로 받은 HTML은 캐시에 넣지 않는다 — 버전이 섞이지 않게.
  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      const cached = await matchVersion(BASE + 'index.html');
      let timer = null;
      try {
        const res = await new Promise((resolve, reject) => {
          timer = setTimeout(() => reject(new Error('timeout')), 2500);
          fetch(req).then(resolve, reject);
        });
        if (res && res.ok) return res;
        return cached || res;
      } catch (e) {
        if (cached) return cached;
        return new Response(
          '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
          + '<body style="font-family:system-ui;padding:28px;text-align:center">'
          + '<h1 style="font-size:18px">인터넷 연결을 확인해 주세요</h1>'
          + '<p style="font-size:13px;color:#666">오프라인 저장이 끝난 뒤에는 연결 없이도 열립니다.</p></body>',
          { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
        );
      } finally {
        if (timer) clearTimeout(timer);
      }
    })());
    return;
  }

  // 정적 파일: 이 버전 캐시 우선. 캐시에 없을 때만 네트워크에서 받는다(덮어쓰기 없음).
  // 미디어(<audio>)가 보내는 Range 요청은 캐시에 든 같은 파일을 잘라 206으로 답한다.
  const range = req.headers.get('range');
  if (range) {
    event.respondWith((async () => {
      const hit = await matchVersion(req);
      if (!hit) {
        try { return await fetch(req); } catch (e) { return Response.error(); }
      }
      try {
        const buf = await hit.arrayBuffer();
        const total = buf.byteLength;
        const m = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
        let start = m && m[1] ? parseInt(m[1], 10) : 0;
        let end = m && m[2] ? parseInt(m[2], 10) : total - 1;
        if (isNaN(start)) start = 0;
        if (isNaN(end) || end >= total) end = total - 1;
        const type = hit.headers.get('Content-Type') || 'audio/mpeg';
        if (start > end || start >= total) {
          return new Response('', { status: 416, headers: { 'Content-Range': 'bytes */' + total } });
        }
        const slice = buf.slice(start, end + 1);
        return new Response(slice, {
          status: 206,
          statusText: 'Partial Content',
          headers: {
            'Content-Type': type,
            'Content-Range': 'bytes ' + start + '-' + end + '/' + total,
            'Content-Length': String(slice.byteLength),
            'Accept-Ranges': 'bytes'
          }
        });
      } catch (e) {
        return hit;
      }
    })());
    return;
  }
  event.respondWith((async () => {
    const hit = await matchVersion(req);
    if (hit) return hit;
    try {
      return await fetch(req);
    } catch (e) {
      return Response.error();
    }
  })());
});
