# Cat Hangul v11 검증 보고 — 자모·어휘 정복률 보드 + 따라쓰기·읽기 발음 힌트·일상 표현 보강 (2026-12-21)

## 변경 요약
- **자모·어휘 정복률 보드 (`#view-board`, 홈 상단 `Mastery Board` 스트립 `#homeMastery`)** — 기본 자음 14 · 기본 모음 10 · 대표 받침 7(ㄱㄴㄷㄹㅁㅂㅇ) · 어휘 175단어 = **206항목**의 학습/약점 현황을 한눈에 본다.
  - 상태 4종: **약점**(v10 `ch_weak`에 해당 글자/낱말이 있으면 최우선) · **정복**(연속 2번 맞힘 또는 '외웠어요' 표시) · **학습 중**(학습·따라쓰기·오답 기록만 있음) · **시작 전**.
  - 진행률은 새 `localStorage.ch_mastery`(`c:ㄱ`·`v:ㅏ`·`f:ㄱ`·`w:고양이` → `{ok, wrong, streak, studied, last}`)와 기존 `ch_weak`를 합쳐 계산. 1개 이상 정복 시 1% 미만은 `<1%`로 표시.
  - 홈 스트립: 전체 정복률 %·진행 바·`N / 206 mastered · weak N` 요약, 탭하면 보드가 열린다. 홈 히어로 높이를 스트립만큼 줄여(`calc(100dvh - 583px)`) 390×844에서 CTA까지 한 화면에 유지.
  - 보드 구성: 전체 정복률 링(`#bdRing`) + 범례(약점/학습 중/정복/시작 전 카운트) + 빠른 동작(`💪 Review weak items (n)`·`🖨️ Weak A4 PDF`) + 그룹 타일 5개(All/Consonants 0/14/Vowels 0/10/Batchim 0/7/Words 0/175, 3색 진행 바) + 상태 필터 5개(All/Weak/Learning/Mastered/Not started, 현재 그룹 기준 카운트) + 항목 그리드.
  - 항목 표시: 자모는 7열 타일(글자·로마자·상태 아이콘 `!`/`•`/`✓`), 어휘 175개는 행(이모지·단어·발음 분절·뜻·상태 배지). 기본 정렬은 원래 순서(ㄱㄴㄷ…·사전 순), 필터로 약점만 모아 보기.
  - 약점 음절/문장처럼 보드 항목이 아닌 약점은 보드 상단 안내(`N weak syllables or phrases also wait in Weak Review…`)로 알리고 빠른 동작으로 이어진다.
  - 상태 갱신 훅: 퀴즈 정답/오답(`qMasteryRecord`: sound→초성·중성·받침, build→초성·모음·받침, vform→구성 기본 모음 2개, final→대표 받침, pic·w2m·m2w·blank→어휘), 받아쓰기(오답 단어→어휘/음절 자모 오답, 정답→문장의 어휘 `ok`; 조사가 붙은 토큰은 `vocabMatchToken`으로 최대 2글자 조사까지 어휘와 매칭), 블록 연구소 칩 조작→`studied`, 따라쓰기 완료→`studied`, 단어 카드 🔊/예문 🔊→`studied`, 단어 카드 ✓→정복/해제.
- **항목 상세 시트 (`#bdSheetWrap`, 화면 하단 고정)** — 타일/행을 누르면 열린다.
  - 내용: 큰 글자/단어 · 로마자·발음 분절·뜻 · 상태 배지 · 상태 설명(약점 `missed N×` / 학습 중 `right·missed·practised` / 정복 / 시작 전) · **발음 힌트**(자모 EN 팁 그대로, KO는 40자 한국어 힌트 표 `KO_JAMO_TIPS`; 약점 음절은 `블록 감 = ㄱ + ㅏ + ㅁ · gam` 분해) · **일상 단어**(그 글자가 들어간 어휘 최대 4개, 누르면 발음+뜻 토스트+학습 기록; 받침은 대표 예시 단어로 보충) 또는 **일상 예문**(어휘의 `ex`·`exEn` + 🔊).
  - 동작 버튼 6종: `🔊 Hear`(학습 기록) · `✏️ Trace`(자모만; 따라쓰기 탭 해당 글자 선택) · `🔁 Review now`(그 항목을 첫 문항으로 약점 복습 퀴즈 시작, 최대 10문항·최소 5문항: 같은 분류 랜덤 보충) · `🖨️ A4 … sheet`(v10 PDF 6종 그대로 연결: 자음/모음→Jamo, 받침→Batchim, 약점 낱말→Weak, 그 외 낱말→Words; 버튼 누르면 해당 연습지 선택 후 PDF 생성) · `✓ I know it`(정복 표시 + 약점 해제) · `↺ Reset`(학습 기록·약점 해제).
  - 뒤로가기 지원: 보드 위 시트가 열리면 back 1회 = 시트 닫기, 다시 back = 홈. `__navState`/`__navBack`에 `state.bdSel` 층 추가, backdrop/닫기 버튼/시트 액션 이동 시 히스토리 정리.
- **따라쓰기·읽기 퀴즈 발음 힌트·일상 표현 보강**
  - 따라쓰기 탭: 대상 아래 `#wLearn`에 **발음 힌트**(`#wTip`, EN=자모 팁/KO=한국어 힌트, 약점 음절=자모 분해+로마자)와 **일상 단어**(`#wLinkChips`: 그 글자가 들어간 어휘 최대 3개, 누르면 발음·뜻·학습 기록). 비었을 때는 숨김.
  - 단어 카드: 로마자 옆에 **분절 발음**(`goyangi · go-yang-i`; 음운 변화 7단어 `WORD_SAY_FIX` 수기: 거북이 geo-bu-gi · 초콜릿 cho-kol-lit · 숙제 suk-je · 졸리다 jol-li-da · 놀라다 nol-la-da · 일어나다 i-reo-na-da · 할아버지 ha-ra-beo-ji). 각 카드에 `✓`('외웠어요') 토글 추가, 🔊/예문 🔊를 누르면 학습 기록.
  - 데이터 수정: `숙제` 로마자 `sukjae` → `sukje`(오타 교정).
  - 읽기 퀴즈: `KOREAN → MEANING`·`KOREAN → MEANING`(문장)·`BATCHIM SOUND` 문제에 발음 힌트(` · say dal` / ` · say annyeonghaseyo` / ` · say guk`) 추가. 어휘·빈칸·문장 문제 팁에 **분절 발음·문장 로마자**를 넣고, 팁 오른쪽 `🔊`(`#qTipSpk`, `q.speakTip`)로 예문/문장/표현을 바로 다시 들을 수 있게 함. (예: `달 (dal) = moon · 밤에 달이 밝게 빛나요. (The moon shines brightly at night.)`)
- **버전 v11**: `<meta name="cat-hangul-version" content="v11">`, `sw.js` 캐시 `cat-hangul-v10 → cat-hangul-v11`, 매니페스트 설명 갱신, 첫 화면 문구에 mastery board 반영. v10 기능(블록 연구소 3단계·따라쓰기 40자·배움 탭 175단어/48문장/받아쓰기 10/이야기 5편·K-Life 40쌍·퀴즈 4단계·약점 복습·A4 PDF 6종) 모두 보존, 공개본 🧪 0건.
- **허브 카드**: `happystudy/index.html` Cat Hangul 카드에 `정복률 보드(기본 자모·받침·어휘 175) · 발음 힌트` 추가(다른 작업이 편집 중인 역사 아지트 카드 줄은 건드리지 않고 Cat Hangul 줄만 스테이징해 커밋).

## 검증 결과 (Playwright Chromium, 2026-12-21)
- **`verify_v11.py`: 123 / 123 PASS**, 콘솔 오류·페이지 오류 0.
  - 정적: v11 메타, SW `cat-hangul-v11`, 매니페스트, 공개본 원격 테스트 표식 0건, 어휘 175개 전부 `ex`/`exEn` 보유, 숙제 로마자 교정, i18n EN/KO 167키 일치.
  - 홈/보드 초기: 홈 스트립(`0%`, `0 / 206 mastered`), 한 화면에 CTA까지 표시(`docH<=vh`), 보드 그룹 5개(All 0/206·14/10/7/175), 상태 칩 5개, 항목 206개(타일 31 + 행 175), 그룹/상태 필터 동작(Consonants 14·Vowels 10·Batchim 7·Words 175·Mastered 빈 상태 안내·Not started 206), 가로 넘침 0.
  - 시드 상태(약점 `jamo:ㄱ`·`syl:감`·`word:사과`·`sent:안녕하세요` + 정복 `v:ㅏ` + 학습 `c:ㄴ`·`w:고양이`): 홈 `<1% · 1/206 · 3 weak`, 보드 `1 / 206 mastered · 2 learning · 200 not started`, 범례 `Weak 3 · Learning 2 · Mastered 1 · Not started 200`, 약점 추가 안내 2, 빠른 버튼 `Review weak items (4)`, 타일 상태(ㄱ weak·ㄴ learning·ㅏ mastered·고양이 learning·사과 weak), Weak 필터 3항목(`c:ㄱ`,`f:ㄱ`,`w:사과`), Learning 2, Mastered 1, 받침 그룹 ㄱ weak 공유 확인.
  - 시트: ㅏ(정복 배지, 팁 `father`, ㅏ가 든 일상 단어 4개 모두 모음 ㅏ 포함, Reset→Not started), ㄱ(약점 `missed 2×`, 팁 `soft`, 일상 단어 탭→학습 기록, `I know it`→정복+`jamo:ㄱ` 약점 해제+받침 타일도 weak 해제), ㄴ(학습 중 `practised 3`, Trace→따라쓰기 ㄴ 선택+팁+일상 단어), 고양이(단어 시트: 로마자·분절·뜻, `Say it: go-yang-i`, `Everyday sentence` 라벨+예문/번역+🔊, Hear→studied+1, Trace 숨김, PDF 라벨 A4 Word sheet), 사과(약점, A4 Weak sheet).
  - 보드→PDF: `A4 Weak sheet` 클릭 → 다운로드 `cat-hangul-worksheet-weak-YYYYMMDD.pdf`, pymupdf A4·%PDF, Weak 칩 선택·`PDF ready` 안내, 렌더 PNG 검수(`pdfpng/board_weak_p1.png`: 감·사과·안녕하세요 따라쓰기).
  - 보드→복습: 사과 `Review now` → `WEAK REVIEW` 첫 문항이 사과(그림/뜻/단어 중 하나), 정답 후 `word:사과` 약점 해제·`w:사과 ok>=1`·팁+예문 🔊, 5문항 모두 정답→`Weak review done!`·약점 0·`Play again`. 보드로 돌아와 약점 0·빠른 버튼 비활성·사과 learning·`Mastered 1` 확인.
  - 학습 흐름: 블록 칩 ㄱ+ㅏ 조작→`c:ㄱ`·`v:ㅏ` studied; 따라쓰기 ㄱ 팁+일상 단어+드래그→good 반응+studied+1, 일상 단어 탭→어휘 studied, 모음 ㅏ 팁 `father`; 단어 카드 `goyangi · go-yang-i`·숙제 `sukje · suk-je`·`.wk` 175개·✓ 토글 정복/해제·🔊 studied; 받아쓰기 오답→자모/음절 mastery wrong, 받아쓰기 10문장 정답→어휘 `w:*` ok 기록; 퀴즈 1단계 10/10 정답→`w2m`/`final`/`p2e` 문제 sub에 `say` 힌트, 모든 팁 8자 이상+예문 🔊, 단어 팁에 분절 발음+예문 포함, `ch_mastery`에 초성·모음·어휘 ok+streak 기록, 보드 Learning 필터 일치.
  - KO 전환: 보드 제목·리드·그룹 타일(전체/자음/모음/받침/어휘)·상태 칩(전체/약점/학습 중/정복/시작 전), ㄱ 시트 한국어 발음 힌트+일상 단어+`외웠어요`, 고양이 시트 `이렇게 읽어요: go-yang-i`+`일상 예문`, 홈 스트립 `정복률 보드`, 따라쓰기 ㄱ 한국어 팁 `혀 뒤쪽…`+`일상 단어`, EN 복원.
  - 뒤로가기 층: 보드+시트에서 back→시트만 닫힘(보드 유지), back→홈, 보드 `← Home` 버튼→홈.
  - 오프라인: SW `cat-hangul-v11` 캐시(≥9) 확인 후 오프라인 reload→첫 화면→홈 스트립→보드 206항목→ㄱ 시트(팁·일상 단어)→**오프라인에서 A4 자모 PDF 2쪽 생성**.
  - 반응형: 390×844 전 화면·844×390(홈·보드·시트)·320×568(홈·보드·단어 시트·따라쓰기 힌트) 가로 넘침 0, 가로 시트 폭 ≤460.
  - 콘솔 오류 0. 스크린샷 28장(`shots/v11-*.jpg`)과 PDF 렌더 PNG를 `read_file`로 직접 검수.
- **`verify_regress.py` (v9/v10 회귀 103항목): 103 / 103 PASS** — 데이터 검증, 블록 3세트 68칩, 따라쓰기 40자 획 가이드, 단어 175·필터 9종·숨기기, 문장 48·받아쓰기 두 경로, 이야기 5편, K-Life 40쌍, 퀴즈 4단계×10문제 전수, 저장값·홈 반영(홈 카드 6개·탭 5개 유지), 뒤로가기, 오프라인, 가로/320 반응형, 콘솔 오류 0.
- **미니앱 검증 (`mini_check_v11.py`: 26 PASS ALL PASS)** — 소스에 테스트 리모컨 core/adapter 포함·PWA SW 등록/@font-face 제거·v11 마커 확인. HTTP에서는 리모컨 OFF(🧪 0), Pickle 플래그에서만 ON. v10 액션 + v11 액션(`📊 정복률 보드 열기`, `📊 정복률 보드 채우기 (약점·학습·정복)`, `✏️ 따라쓰기 발음 힌트 보기`) 동작, 보드 206항목·시드 카운트·`I know it`·따라쓰기 힌트·기록 초기화에 `ch_mastery` 포함, 콘솔 오류 0.

## 산출물
- 스크린샷: `shots/` (v11-00 ~ v11-26, live-*, mini_board_seeded.jpg)
- PDF: `pdfs/board_weak.pdf`(보드 약점 연습지), `pdfs/offline_board_jamo.pdf`(오프라인 자모 2쪽), `pdfs/live_jamo.pdf`(라이브 UI 생성)
- PDF 렌더: `pdfpng/board_weak_p1.png`
- 스크립트: `verify_v11.py`, `verify_regress.py`, `mini_check_v11.py`, `live_check_v11.py`
- 백업: `work/backup/20261221-cat-hangul-v11/` (v10 `cat-hangul/`, `mini-cat-hangul/`, `hub-index.html`, `hub-sw.js`)
- 빌드 작업물: `work/hangul-v11-build/` (`build_v11.py`, `v11.js`, `v11.css`, `i18n_*_v11.txt`, `build_mini_v11.py`, `part1.js`)

## 배포 좌표
- 로컬 해시 (v11):
  - `cat-hangul/index.html` 337,339 B sha256 `b35fb6c37b8f99970e31caeda7424e16934b63a3be0ce604f0bb539cf7dbb310`
  - `cat-hangul/sw.js` 2,816 B sha256 `0be90e2ca0da1be3c70c0f3bae453e1927cf6e0404a67e62d00b6385bd7aa6d5` (`cat-hangul-v11`)
  - `cat-hangul/manifest.webmanifest` 1,219 B sha256 `28ef739254ef71d46674a1df01694363cf5fcb0fd2743149de0dfdf8abe4f106`
- 미니앱 `3069faf2-238a-4cf9-9f40-922d890ebb40`: `mini-app update` 성공(페이지 + `hangul-room.webp`·아이콘 2개, `manifest.webmanifest`는 형식상 제외 — v10과 동일). `mini-app pull` md5 `19dcb130f3a83e4114a271d4043c9842` = `mini-apps/cat-hangul/index.html` 349,194 B sha256 `2427f0a541e735e1897fd51d839ae3278adc281ba516969498a37fd35b109be3` (공개본 + 🧪 core/adapter, PWA SW 블록·@font-face 제거). seen `pMGn68iOKTPmfQJItiQ67QLLWM7A2HUTZtnmlWMQx7Cg`.

## 배포 기록
- 앱·QA 커밋: **`1037ab9`** — `toheartgirl/happystudy` `main` (author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`), `cat-hangul/`·`qa/cat-hangul-v11/`만 변경. Pages build `1037ab9…` status `built` (2026-12-21 23:35 KST).
- 라이브 해시 일치 (2026-12-21 23:36 KST, GitHub Pages):
  - `cat-hangul/index.html` 337,339 B sha256 `b35fb6c37b8f99970e31caeda7424e16934b63a3be0ce604f0bb539cf7dbb310` = 로컬 == 라이브
  - `cat-hangul/sw.js` 2,816 B sha256 `0be90e2ca0da1be3c70c0f3bae453e1927cf6e0404a67e62d00b6385bd7aa6d5` = 로컬 == 라이브 (`cat-hangul-v11`)
  - `cat-hangul/manifest.webmanifest` 1,219 B sha256 `28ef739254ef71d46674a1df01694363cf5fcb0fd2743149de0dfdf8abe4f106` = 로컬 == 라이브
- 라이브 검증 (`live_check_v11.py`: **21 / 21 ALL PASS**, LIVE: ALL PASS, 허브 카드 배포 후 재실행 포함) — 해시 3파일 로컬=라이브, HTTP 200, v11 스플래시 문구, 홈 6카드+정복률 스트립(0%·0/206), SW `cat-hangul-v11` 캐시 ≥9, 보드 206항목(타일 31+행 175), 그룹 합계 14/10/7/175, ㄱ 시트 발음 팁·일상 단어·동작 버튼, **라이브 UI에서 보드 → A4 자모 PDF 2쪽 생성(`pdfs/live_jamo.pdf` 642,294 B)**, PDF 안내 문구, 단어 175+분절 발음, 문장 48, 따라쓰기 팁+일상 단어, 퀴즈 4단계+약점 박스, 허브 HTTP 200·Cat Hangul 카드(정복률 보드 문구까지), 콘솔 오류 0. 스크린샷 `shots/live-sheet-jamo.jpg`·`live-board-pdf.jpg`.
- 미니앱 `3069faf2-238a-4cf9-9f40-922d890ebb40`: 349,194 B sha256 `2427f0a541e735e1897fd51d839ae3278adc281ba516969498a37fd35b109be3` = `mini-apps/cat-hangul/index.html` == `mini-app pull` md5 `19dcb130f3a83e4114a271d4043c9842` (공개본 + 🧪 core/adapter, PWA SW 블록·@font-face 제거), v11 보드 액션 3종 추가·v10 액션 유지 확인(`mini_check_v11.py` 26 PASS).
- 허브 카드 갱신: 같은 시각 다른 작업(역사 아지트 v13)이 `index.html`을 편집 중이어서, `HEAD:index.html`에 Cat Hangul 카드 한 줄만 적용한 블롭으로 별도 커밋(역사 아지트 카드 줄과 파일은 손대지 않음).
  - 커밋 **`112eab1`** — `index.html` Cat Hangul 카드 한 줄 + v11 라이브 검증 기록(`qa/cat-hangul-v11/README.md`, `live_check_v11.py`, `pdfs/live_jamo.pdf`, `shots/live-*.jpg`). Pages build `112eab1…` status `built` (2026-12-21 23:46 KST), 허브 `index.html` 11,563 B sha256 `802830f1e40ecdd6…` = `HEAD:index.html` == 라이브.
  - 허브 라이브 검증: `a.card` Cat Hangul 카드에 `정복률 보드(기본 자모·받침·어휘 175) · 발음 힌트` 문구 확인(PASS), 허브 HTTP 200. (작업 트리의 `index.html`은 다른 작업이 편집 중인 역사 아지트 카드 줄이 아직 미커밋이라 로컬 작업트리와 라이브가 다르나, 커밋된 `HEAD:index.html`은 라이브와 일치.)
