# 중학 국어 v32 — 갈래별 약점 집중 복습 · 개념 카드/용어 바로 연결 · 오프라인 A4 오답·핵심 개념 복습지 PDF

- 대상: `middle-korean/index.html` (v32, **1,727,618 B**, SHA-256 `bc4bbca9eb6dbee8e8f079f55ae3faa2f460eed91e1b4b215332ba41977aafd0`), `middle-korean/sw.js` (`middle-korean-v32`, 4,537 B, SHA-256 `773f5039f724c9d618c0527e711f21550a5ca39559726ae6f0784d938f941ff1`)
- 이전: v31 — index `ae01926b…` 1,667,398 B · sw `61556fae…` `middle-korean-v31`. 백업: `work/backup/20261221-middle-korean-v32/` (v31 index·sw·manifest·webp·icons + `miniapp-pulled-before.html` = v31 미니앱 원문)
- 공개 배포: https://toheartgirl.github.io/happystudy/middle-korean/ — 공개 커밋 **`c51ec33`**(`middle-korean/index.html`·`middle-korean/sw.js`·`qa/mk-v32-20261221/`만 변경), author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`
- QA 커밋: `037f1f85477e858c0c8580c71d92fa0aba6c7caa` (라이브 결과·README·미니앱 동기화 기록)

## 추가한 학습 기능 (v32)

기존 디자인·아이콘·문항 데이터·채점/저장 로직은 그대로 두고, 복습 흐름만 한 단계 확장했습니다.

### 1) 갈래별 약점 집중 복습 — 결과 화면 & 오답 노트
- **갈래 5묶음**: 문학(238문항) · 독해(241) · 문법(285) · 어휘(94) · 관용표현(192). `vocab` 영역 중 관용구·관용 표현·관용·속담·사자성어/한자성어/고사성어 태그를 `관용표현`으로 묶습니다(앱의 `관용 표현` 50문항 오버레이·`어휘 표현` 탭 구성과 같은 분류).
- **풀이 결과 화면**(단원·영역·오늘의 10문제·모의고사 공통 `#result`): 기존 `틀린 문항` 목록(`#missWrap`)은 그대로 두고, 아래에 **`갈래별 약점 복습`(`#weakWrap`)** 카드를 더했습니다.
  - 틀린 문항을 갈래별로 묶어(번호·발문·문항 수), 갈래마다 **`○○ 바로 다시 풀기`** 와 **`○○ 복습지 PDF`** 버튼, 그리고 그 갈래에 걸린 **핵심 개념 카드 칩**을 보여 줍니다.
  - 하단에 **`틀린 문항 전체 복습지 PDF`** · **`오답 노트 갈래별로 보기`** 버튼.
  - `바로 다시 풀기` → `kind:'weak'` 세션(라벨 `약점 복습 · 문학` 등)으로 그 갈래만 다시 풀고, 맞힌 문항은 즉시 오답 노트에서 해제됩니다. 만점 시 "이 갈래의 약점을 모두 정복했어요" 안내, 다시 버튼은 `이 갈래 다시`.
  - 모의고사 결과에서도 같은 카드를 씁니다(`실전 모의고사 · 중1 · 6월 · 틀린 문항 43개`). 미응답 문항도 결과의 `틀린 문항`·약점 복습·PDF에는 들어가고, 오답 노트 목록에는 기존 규칙대로 **답한 오답만** 담깁니다.
- **오답 노트 보드**(새 화면 `#wrongBoard`): 홈 오답노트 타일의 오른쪽 위에 붙인 작은 **`갈래별 ›`** 칩(`data-act="wrongboard"`), 결과 화면의 `오답 노트 갈래별로 보기` 버튼으로 엽니다.
  - **기존 홈 오답노트 타일 본체(`data-act="wrong"`)의 동작은 그대로**입니다(누르면 오답 전체를 바로 다시 풂 — v31 회귀 테스트 MK-07·R27-03·fix flow 호환).
  - 보드에는 전체 다시 풀기·전체 PDF, 갈래별카드(문항 수 · 다시 풀기 · PDF), 갈래별로 묶은 오답 미리보기(발문·태그·단원 + 개념 카드/용어 칩)를 보여 줍니다. 비었을 때는 빈 안내.
  - 폰 뒤로가기(`NAV`)·`홈으로` 버튼 모두 홈으로 돌아옵니다.

### 2) 오답 해설에서 핵심 개념 카드(46장)·용어 사전(112개) 바로 열기 → 돌아오기
- **개념 카드 매칭**: 46장 STUDY 카드마다 영역·태그·단원명·발문·해설·지문 유형을 가중 점수로 맞추는 규칙 표(`CARD_RULES`)를 넣어, 1,050문항 **모두** 1~2장의 카드와 연결됩니다(1050/1050, 46장 중 43장 사용). 예) iv10→`관용구 40선`(s43)+`관용구·속담·사자성어 구별`(s42), g01→`9품사 한눈에 보기`(s1), l1q1→`비유법`(s7)+`변화법과 강조법`(s27), r1q1→`주제와 추론`(s14).
- **용어 매칭**: 문항의 태그·단원·지문 유형·정답 근거·오답 정리에서 112개 용어 사전 항목을 찾아 최대 4개 연결(앞 글자가 한글인 부분 문자열은 제외해 ‘성어’가 ‘합성어’에 걸리지 않게 처리).
- **해설의 `이 문제의 개념 연결` 블록**(`#fbConcepts` — 일반 풀이 피드백 / `#exConcepts` — 모의고사 복습 화면): `핵심 개념 카드` 칩과 `용어 사전` 칩. 칩을 누르면
  - 개념 카드 → **`#cardSheet` 바텀 시트**가 열려 개념 공부방과 같은 카드(본문·예시·`1문제 바로 확인` 인터랙티브 확인문제)를 보여 주고, `해설로 돌아가기`/×/배경/Escape/뒤로가기로 닫으면 원래 해설로 돌아옵니다.
  - 용어 → 기존 용어 사전 시트(`#termSheet`)가 열리고 닫으면 해설로 돌아옵니다.
  - 오답 노트 보드·약점 복습 카드의 개념 칩도 같은 카드 시트를 엽니다.
  - 기출 발문·정답 근거·오답 정리 DOM(`#fbWhy`·`#fbNote` 등)은 건드리지 않아 기존 내용 회귀 테스트와 호환됩니다.

### 3) 오프라인 A4 오답·핵심 개념 복습지 PDF (순수 JS — 외부 라이브러리·네트워크 없음)
- **구성**: ① **PART 1 · 문제지** — 표지(앱 이름 · 복습지 제목 · 회차/갈래 · 문항 수 · 만든 날 · 연결 개념 카드/용어 수 · 이름/날짜 칸) → 지문이 있는 문항은 **지문을 먼저 한 번만** 싣고(시는 행 그대로, 산문은 문단 흐름; 지문 `type·title·source·body`) 문항 번호·단원/태그/난이도·발문(밑줄 `<span class="ul">`은 밑줄로 그림)·선택지 ①~⑤ → 페이지가 넘어가면 자동으로 다음 쪽으로 흐르며 쪽 번호·꼬리말. ② **PART 2 · 정답과 선지별 해설** — 문항마다 `정답 ②` · 발문 · **정답 근거**(`why`) · **선지별 해설**(정답 선지는 `✓ 정답`, 오답 선지는 `note`의 ①~⑤ 표기를 선지별로 잘라 그 문장을 붙임) · 남은 `오답 정리` 문장 · **이어 볼 개념**(매칭된 개념 카드 제목 + 관련 용어).
- **방식**: 1240×1754px(150dpi) 캔버스에 A4 레이아웃으로 직접 그리고 JPEG(`DCTDecode`)로 각 쪽을 만든 뒤, 자체 조립기(`assemblePdf`)로 `%PDF-1.4` · Catalog/Pages/Page/Image XObject/Content stream/xref/trailer 구조의 PDF 바이트를 생성해 `Blob` → `<a download>`로 내려받습니다(피클 미니앱에서는 이 download 링크가 공유 시트로 열림). 쪽당 약 150~220KB, 12문항 혼합 표본이 11쪽·1.97MB·약 0.5초(헤드리스 기준).
- **들어가는 곳**: 결과 화면 갈래별 `○○ 복습지 PDF` / `틀린 문항 전체 복습지 PDF`, 오답 노트 보드 갈래별 `○○ 복습지 PDF` / `전체 오답 복습지 PDF`. 한 번에 최대 **40문항**(초과 시 앞 40문항으로 만들고 “갈래별 PDF를 이용해 주세요” 안내). 파일명 예: `중학국어_오답복습지_20261221_오늘의_10문제_문학_2문항.pdf`.
- 완료/안내 문구는 화면 어디서든 보이는 전역 토스트(`#v32Toast`)로 띄웁니다.

## 변경 범위 (v31 대비)
- 데이터(1,050문항 `q/choices/a/why/note/tag/area`, STUDY 46장, GLOSSARY 112개)는 **byte 단위로 동일** — `full_v31.json` 기준 대조 테스트 PASS. v31에서 고친 iv10·iv38·iv39 포함 그대로.
- 기존 코드 수정은 v32 블록을 호출하는 최소 연결만: `showView`(wrongboard 토글) · `choose`/`renderQuestion`(개념 연결 표시/초기화) · `finish`(weak 만점 문구·다시 버튼·약점 카드 렌더 훅) · `againBtn`(weak 재시작) · `showExamResult`(약점 카드 렌더 훅) · `renderExamQuestion`(복습 해설 개념 연결) · 홈 클릭(`wrongboard`) · `.sheet-bd`/Escape/`closeAllSheets`(카드 시트 닫기).
- 새로 들어간 것: `#weakWrap`·`#wrongBoard`·`#cardSheet`·`#fbConcepts`·`#exConcepts`·`#v32Toast` 마크업, v32 CSS 블록, `var MK32 = (function(){…})();` 블록(매칭·카드 시트·약점 복습·오답 보드·PDF), 오답 타일 `갈래별 ›` 칩, `window.MK32` 참조(테스트·진단용, 🧪 리모컨과 무관).
- `sw.js`: `const CACHE = 'middle-korean-v32'`, 헤더 주석 v32 외 동일.
- 빌드 스크립트: `build_v32.py` — v31 백업(sha256 `ae01926b…`)에 위 증분을 적용해 재현 가능. 실행 후 sha256 `bc4bbca9…`.
- 공개 HTML·화면에 테스트 리모컨(`hj-test-remote`·`__hjTestRemote`·`hjTest`·🧪) **0건**.

## 검증

환경: Playwright headless Chromium, `LD_LIBRARY_PATH=/workspace/work/qa-browser-libs/root/usr/lib/x86_64-linux-gnu`, 뷰포트 390×844 · 844×390 · 568×320. 로컬 `/workspace/work` 루트 127.0.0.1:8892, 라이브 `https://toheartgirl.github.io/happystudy/middle-korean/`.

### 로컬 **759/759 PASS** (+ 미니앱 10/10)
| 스위트 | 검사 수 | 결과 파일 | 내용 |
|---|---:|---|---|
| `test_v32_features.py` (신규) | 86 | `results-local-v32features.json` | data 15: 매칭 1050/1050(1~2장·유효 ID)·용어 유효·갈래 수(238/241/285/94/192)·iv10/iv38/iv39 매칭·카드 43/46 커버리지·공개본 🧪 0건·v31 데이터 무변경(문항/카드/용어)·sw v32 / flow 30: 해설 개념 칩→카드 시트(확인문제)→돌아오기·용어 시트→돌아오기, 결과 갈래별 카드·바로 다시 풀기·만점 안내·오답 해제, 오답 노트 보드(갈래별/전체 다시 풀기·개념 칩·뒤로가기·빈 상태) / pdf 19: 갈래별·전체 복습지 다운로드(PDF 헤더·%%EOF·A4·쪽수·이미지 페이지·비공백·토스트·렌더 PNG) / exam 16: 모의고사 결과 갈래별 약점 복습(43문항·5갈래)·복습 화면 개념 연결·카드 시트·갈래 바로 다시 풀기·오답 노트 반영 / layout 6: 390·844×390·568×320 가로 넘침 0 |
| `test_v32_fix.py` (v31 수정 회귀) | 73 | `results-local-v32fix.json` | iv10·iv38·iv39 데이터 25 + 실제 화면 오답→오답 노트→복습 정답 흐름 48 |
| `test_v32_content.py` (v30 콘텐츠 회귀) | 69 | `results-local-v32content.json` | 1,050문항·용어 112·카드 46·관용 표현 50문항·further·허브·오프라인(v32 캐시) |
| `test_v32_regress.py` (v30 회귀) | 219 | `results-local-v32regress.json` | MK-01~04·R26-01~03·MK-06/07/09·REGRESS·OFFLINE(v31→v32 전환) |
| `test_v32_r27.py` (R27·MK 회귀) | 174 | `results-local-v32r27.json` | R27-01~04 · MK-05/08/10 |
| `test_v32_new.py` (R28 회귀) | 138 | `results-local-v32new.json` | R28-01/03 19 · R28-02 10 · R28-05/06(quota 88) · R28-06 부분 복구 5 · R28-04 SW 503 업데이트 12 · 가로 568×320 4 |
| `test_v32_miniapp.py` (신규) | 10 | `results-local-v32miniapp.json` | 풀백 해시 일치·v31 데이터·v32 표식·sw v32·픽클 표식 주입 시 🧪 1개·동작 5개·MK32 1050 매칭·홈 1050, 표식 없음(file://) 🧪 0개·오류 0 |

### 라이브 **760/760 PASS** (`MK_URL=https://toheartgirl.github.io/happystudy/middle-korean/`)
| 스위트 | 검사 수 | 결과 파일 |
|---|---:|---|
| `test_v32_features.py` | 87 | `results-live-v32features.json` (원본 `-df`·`-pdf`·`-el.json`) |
| `test_v32_fix.py` | 73 | `results-live-v32fix.json` |
| `test_v32_content.py` | 69 | `results-live-v32content.json` |
| `test_v32_regress.py` (분할 A 159 + B 60) | 219 | `results-live-v32regress.json` (원본 `-a/-b.json`) |
| `test_v32_r27.py` (분할 A 95 + B 79) | 174 | `results-live-v32r27.json` (원본 `-a/-b.json`) |
| `test_v32_new.py` (분할 A 50 + quota 88) | 138 | `results-live-v32new.json` (원본 `-a`, `-quota-a..d.json`) |

- 라이브 해시: index `bc4bbca9…` 1,727,618 B · sw `773f5039…` 4,537 B — 로컬과 일치(전환 중 v31 해시 7회 관측 후 8회차에 v32 확인).
- 라이브 quota는 `Target crashed`로 끊긴 경우만 같은 케이스를 새 프로세스로 다시 실행해 전부 PASS 확인(로직 실패 아님, 최종 결과 JSON은 PASS만 포함).
- 콘솔 오류·페이지 예외 0건(모든 그룹).

### PDF 렌더 육안 검수
- `shots/v32-pdf-cat-p1.png`·`p4.png` (갈래별 복습지 — 오늘의 10문제 문학 3문항, 4쪽), `v32-pdf-all-p1.png`·`p5.png`·`p9.png` (전체 10문항, 9쪽), `review-mix-p1.png`·`p2.png`·`p6.png`·`p9.png` (12문항 혼합 — 시 「겨울 우체국」 운문 행, 고전 문학 「가시리」, 독해 지문, 문법 밑줄 발문, 관용 표현, 정답·선지별 해설 쪽).
- `read_file`로 직접 열어 확인: A4 여백·한글 글꼴(Noto Sans/Serif CJK KR)·제목/지문 밴드·선택지 ①~⑤·정답 ✓ 표시·선지별 해설 분리·이어 볼 개념·쪽 번호 정상, 넘침/겹침 없음.
- 원본 PDF: `v32-pdf-result-cat.pdf`, `v32-pdf-result-all.pdf`, `review-mix.pdf`.

### 스크린샷 (`shots/v32-*.png`, `shots/review-mix-*.png`)
- `v32-result-weak.png` (결과 갈래별 약점 복습), `v32-weak-quiz.png`, `v32-card-sheet.png`, `v32-wrongboard.png`, `v32-wrongboard-empty.png`
- `v32-exam-result-weak.png`, `v32-exam-review-card.png`, `v32-layout-{390,844x390,568x320}-{home,result,wrongboard,cardsheet}.png`, `v32-miniapp-pickle-390.png`, `v32-result-after-pdf.png`
- 기존 회귀 스크린샷과 PDF 렌더 PNG 포함 `shots/` 126장.

## 피클 미니앱 동기화 (`c2d10684-33c0-4ae8-9370-5db1a95b01b6`)
- 빌드: `build_v32_miniapp.py` — 공개 v32 index + 🧪 core(`work/backup/20261221-mk-v30-pre/remote-core-block.txt`) + adapter(`work/tmp/remote_adapter.txt`). 같은 방식으로 v31 index를 조립하면 기존 v31 미니앱과 **byte 일치(`b3b5ddd3…`)** 확인 후 v32 빌드.
- `mini-app update` → source_path `work/backup/20261221-mk-v32-miniapp/miniapp-index.html`, 동봉 파일 `munji-library.webp`·`sw.js`, **기존 저장값 6건 보존**(업데이트 전후 6개 키 값 동일, 개인 저장값 원문은 공개 저장소에 넣지 않고 로컬 `work/backup/20261221-mk-v32-miniapp/`에만 보관).
- 풀백 `mini-pulled-v32.html` SHA-256 `095b66971ca8a5e2c3777ac499c41e7c50995eca3c404173c8fba5e37bb841e9` (1,738,763 B) = 빌드본과 일치.
- `test_v32_miniapp.py` 10/10: 표식 주입 시 🧪 on·버튼 1·동작 5·MK32 로드·1050 매칭·홈 1050, 표식 없음(file://) 🧪 0·오류 0.

## 파일
- 스크립트: `build_v32.py`, `build_v32_miniapp.py`, `v32.css`, `v32.js`, `test_v32_features.py`, `test_v32_content.py`, `test_v32_fix.py`, `test_v32_regress.py`, `test_v32_r27.py`, `test_v32_new.py`, `run_quota_chunk.py`, `test_v32_miniapp.py`, `gen_review_pdf.py`, `dump_full.py`, `introspect.py`, `browser_helper.py`, 기준 데이터 `full_v29.json`·`full_v31.json`
- 결과: `results-local-v32*.json` 6개 · `results-live-v32*.json` 6개(분할 원본 포함) · `*.log` (로컬·라이브 실행 로그)
- 미니앱 증거: `mini-pulled-v32.html`
- PDF: `v32-pdf-result-cat.pdf`, `v32-pdf-result-all.pdf`, `review-mix.pdf`
- 스크린샷·PDF 렌더 PNG: `shots/` 126장

## 이슈 보고
- https://github.com/toheartgirl/happystudy-dev/issues/6#issuecomment-7913442021

## 미검증 범위
- 실물 모바일 기기(iOS/Safari·Android Pickle WebView 포함)에서의 PDF 공유 시트·파일 저장은 헤드리스 Chromium의 `<a download>` 다운로드로만 검증했습니다(피클 미니앱의 blob download 공유 시트 규칙에 의존).
- 실제 40문항 상한의 대용량 PDF(약 30쪽·5~6MB 추정)는 자동 테스트에서 다운로드하지 않았고, 12문항(11쪽·1.97MB·0.5초)과 10문항(9쪽·1.8MB)까지 생성·검증했습니다.
- 개념 카드 매칭은 규칙 기반(영역·태그·단원·키워드 점수)으로 1,050문항 전수 커버리지·표본 품질(iv10·iv38·iv39·g01·g17·l1q1·r1q1 등)은 확인했으나, 1,050문항 각각의 매칭 적절성을 사람이 전수 감수하지는 않았습니다.
- 80분 실시간 대기·실제 저장소 용량 압박의 자연 발생은 미검증(v29·v31과 같은 가상 시계·임시 할당량 키).
