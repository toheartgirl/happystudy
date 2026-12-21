# 한자 아지트 v35 — 약점 한자 집중 복습 · 혼동 한자 연계 · 콘텐츠 보강

- 앱: `hanja-chinese/` · `APP_VERSION v35` · 서비스워커 `hanja-chinese-v35`(프리캐시 49건, v34와 동일 목록)
- 공개: https://toheartgirl.github.io/happystudy/hanja-chinese/
- 미니앱: `69b0cc16-4e65-46ec-b4f9-a42289a7b915` v35 동기화(페이지 + 46파일 · 🧪 테스트 리모컨 core/adapter 보존 · 공개 PWA 🧪 0 · 기존 저장값 5개 보존)
- 작업 전 백업: `work/backup/20261221-hanja-v35/`(PWA) · `work/backup/20261221-hanja-v35-mini/`(미니앱) · `work/backup/hanja-v35-audio-sha256.txt`

## 바뀐 파일 (v35)

| 파일 | 크기 | SHA-256 |
|---|---:|---|
| `hanja-chinese/index.html` | 633,714 B | `3508066168d42b7ce3c7a05cf1e74d8673d2c10371252d94365ee01cb6fdcb71` |
| `hanja-chinese/sw.js` | 21,486 B | `f60162b927e54541a557826c2aa3a1ac34d3f842a03b48a28bc0b0099e8e30ed` |
| `hanja-chinese/data-deep.js` | 543,955 B | `2457cb9a3bac55775e7aebd9e7ae8b1f720401a3d07bd7095263556cb54b1cc3` |

- 나머지 앱 파일은 v34와 **바이트 동일**(백업과 전수 비교: 50개 동일 · 3개만 변경). 특히 `data-audio-zh.js`(`ec889b80…`)와 `assets/zh-chunk-01~24.mp3` 24조각(SHA-256 목록 `work/backup/hanja-v35-audio-sha256.txt` 25/25 OK), `data-hanja.js`·`data-rest.js`·`data-hsk.js`·`data-exam.js`·`data-official.js`·`data-yakja.js`·`data-strokes.js`·`data-strokes-kr.js`·`data-stroke-info.js`·글꼴·아이콘·`manifest.webmanifest` 그대로.
- v34 보존: 이중 필순(한국/중국) · 사자성어 100개 400칸 훈음 · 쌍둥이 54쌍 · 저장 공간 부족 제출 롤백(R32-01·02, `examClaimSubmit`) · 두 탭 잠금(R32-03) · 혼합 버전 격리(`hj.exam2.pending.v3`, R32-05) · PBT 지우기 정책 · 오프라인/SW 49건 · 디자인 시안 변경 없음.

## 새 기능

### 1) 약점 집중 복습 (새 저장 키 `hj.weak.v1`)

기존 `hj.wrong`(오답노트)·`localStorage` 5개 키는 그대로 두고, 새 키 `hj.weak.v1`에 `{kind:'hanja'|'idiom', src, why:[flash|flash2|write|wrong], at}`만 저장합니다. `weakItems()`가 저장된 약점과 기존 오답노트(`hj.wrong`)를 실행 중에 합쳐 보여 주므로 **v34에서 이미 쌓인 오답도 그대로 약점으로 이어집니다**(미니앱 실제 저장값 25건 → 한자 11·사자성어 14 확인).

- **모이는 곳**: 퀴즈 오답(`wrong`, 일반 퀴즈·모의고사 오답노트 모두) · 플래시카드 **[다시 볼래요]**(`flash`) · 따라 쓰기 **[조금 헷갈렸어요]**(`write`) · 약점 허브/오답 카드에서 따라 쓰기.
- **들어가는 곳**: 홈 상단 **약점 집중 복습 배너**(약점이 있을 때만, "한자 N · 사자성어 M — 뜻·음 퀴즈와 따라 쓰기로 정리해요") · 오답노트 도구줄 **[🔥 약점 복습 · N]** · 플래시카드 완료 화면 **[🔥 다시 본 글자 집중 복습]** · 퀴즈(약점) 결과 화면 버튼.
- **약점 허브 `🔥 약점 집중 복습`**: `#train` 오버레이 모드 `weak`. 요약(개수·갈래), **[🔥 약점 퀴즈 풀기]**(뜻·음 퀴즈, 한 판 최대 10문제) · **[✍️ 약점 한자 따라 쓰기]**(약점 한자만 필순 덱으로, 마지막 글자 뒤 완료 화면 → 약점 목록 복귀), 갈래 필터(전체/한자/사자성어), 이유 배지(틀림/다시 볼래요/조금 헷갈렸어요), 항목별 **[⚖️ 짝 비교 · 己·已·巳]**(쌍둥이 글자일 때) · **[✍️ 따라 쓰기]** · **[📖 한자 카드]** · 사자성어는 **[📖 사자성어에서 보기]**(검색으로 바로 이동).
- **약점 퀴즈**: `Q.weak` 플래그 · 문제 상단 약점 띠 "약점 집중 복습 — 틀리거나 '다시 볼래요'로 모은 문제예요. 맞히면 목록에서 사라져요." · 정답이면 약점 목록(`hj.weak.v1`)과 오답노트(`hj.wrong`)에서 함께 제거, 오답이면 유지 · 최고 기록은 덮어쓰지 않음 · 결과는 "약점을 3/4 맞혔어요 — 아직 1개 남았어요…" + **[남은 약점 더 풀기]**(다 맞히면 **[약점 목록 보기]**) · **[🔥 약점 집중 복습 시작]** · **[✍️ 약점 한자 따라 쓰기]** · **[📋 약점 목록 보기]**.
- **오답노트 카드**: 한자 오답에 **[⚖️ 헷갈리는 짝]** · **[✍️ 따라 쓰기]** 버튼 추가.

### 2) 혼동 한자(쌍둥이 54쌍 · 150자) 비교 연계

- **비교 시트 `#twinWrap`**(`z-index 130`, 하단 시트): 글자가 든 짝을 모두 보여 주고 각 짝의 갈래 배지(모양/소리) · 글자 칸(훈·음·뜻) · 구분 팁 · 글자별 **[✍️ 따라 쓰기] / [📖 카드]** 버튼 · **[쌍둥이 한자 54쌍 전체 보기]**. 뒤로가기(popstate)로 시트만 닫힘.
- **여는 곳 5가지**:
  1. 약점 허브·약점 퀴즈 피드백의 **[⚖️ 짝 비교 · …]** / **[⚖️ 헷갈리는 짝 비교: 己·已·巳]**
  2. 일반 퀴즈 피드백의 **[⚖️ 헷갈리는 짝 비교: …]** (한자·사자성어)
  3. 오답노트 카드의 **[⚖️ 헷갈리는 짝]**
  4. 한자 상세 시트의 **"헷갈리는 한자 · 눌러서 비교"** 칸(기존 `.ipchar` 텍스트는 건드리지 않아 R33-01 유지)
  5. 사자성어 카드의 `.itwinrow` **[⚖️ 鳥 · 烏·鳥 비교]** 배지(성어 100개 중 48개 글자 자리) · 사자성어·따라 쓰기 화면의 짝 보기 버튼
- 비교 시트의 **[己 따라 쓰기]** / **[己 카드]** → 시트를 닫고 해당 글자의 따라 쓰기/상세 시트로 이동.

### 3) 콘텐츠 보강 (`data-deep.js`, `data-rest.js`는 그대로)

- **사자성어 100개 유의어/반의어 정리**: 의미가 어긋나던 관계 14건(반대 순서 `전화위복(轉禍爲福)`·자기 참조 `온고지신(溫故知新)`·`苦莫相忘(고막상망)?` 물음표·임의 연결)을 정리하고 의미가 가까운 사자성어 19개를 채워 **유의어 66 · 반대말 13 · 한쪽 이상 72** (v34 원본 54/14/59는 형식·의미 오류 포함). 표본: 同苦同樂↔同甘共苦 · 以心傳心↔心心相印 · 東奔西走↔東西奔走 · 一觸即發↔千鈞一髮 · 言行一致↔表裏一致 / 반대 表裏不同 · 雪中送炭↔錦上添花 · 錦上添花↔雪上加霜 · 各自圖生 반대 없음. 모두 `漢字(읽기)` 형식.
- **사자성어 뜻·예문·팁**: 뜻풀이 29개(15자+) · 예문1 27개(20자+) · 예문2 52개(30자+) · 빈 구분 팁 2개(單刀直入·見物生心) 보강. 모든 예문 100개가 성어 읽기를 포함하고 예문1≠예문2, 塞翁之馬·苦盡甘來(온고지신 오용 제거)·螳螂捕蟬(숙제 오용 제거)·喜怒哀樂(희노애락 표기) 정리.
- **활용 어휘 900개**: 부적절 낱말 `春 매춘`→`입춘(立春)` · `飮 음주` 중복→`음용(飮用)` · `子 여자` 뜻 "계집"→"여자아이, 여성" · 숫자 훈 순환 정의 정리 등 **134개 항목**의 뜻(120)·예문(54)·낱말(2) 보강. 같은 글자 안 중복 낱말 0 · 뜻 4자+ · 예문 12자+ · `매춘/계집/음주` 0.
- 초성/음원/훈음/자원 스토리/쌍둥이 데이터는 변경 없음. 1,800자·300자 상세·활용 어휘 900·사자성어 100·쌍둥이 54(모양 32·소리 22) 불변.

### 4) v35에서 고친 시험 타이머 경합 (R32-03 유지 보강)

- 다른 탭의 **최신 답안으로 전환만 한 탭**(`examResume(..., {noSave:true})`, `st.noAuto=true`)은 실제로 답을 바꿀 때까지 5초 주기 자동 저장을 쉬도록 했습니다. 전환 직후 바꿀 것 없이 `rev`만 올려 저장하면 최신본을 들고 있던 다른 탭이 곧바로 잠겨(pending 격리와 무관한 타이머 경합) B가 제출 직전에 stale이 되는 경우가 있어, 실제 답안 변경·저장이 일어나면 `noAuto=false`로 돌아갑니다. 다른 v34 보호 로직은 그대로입니다.

## 검증 결과

| 스크립트 | 결과 | 범위 |
|---|---|---|
| `qa/hanja-v35/verify_v35.py` | **173/173 PASS · 콘솔 오류 0** | v34 회귀 173건(A~P) — 1,800자·이중 필순·음원·자원 스토리·활용 어휘 900·사자성어·쌍둥이 54·390×844/844×390·오프라인(SW 49건) |
| `qa/hanja-v35/verify_v35_issues.py` | **34/34 PASS · 콘솔 오류 0** | R32-01·02 저장 부족 롤백·오답 20 · R32-03 두 탭 잠금/전환 · PBT 지우기 · 레이아웃 |
| `qa/hanja-v35/mixed_version.py` | **31/31 PASS** | R32-05 혼합 버전(v31·v33↔v35) 답안 격리·단일 탭 업그레이드 |
| `qa/hanja-v35/verify_sw_v35.py` | **34/34 PASS** | 프리캐시 49건·버전 불변·업데이트 실패 롤백·열린 탭 띠·새로고침 뒤 이어 풀기·구 캐시 정리 |
| `qa/hanja-v35/verify_v35_new.py` | **63/63 PASS · 콘솔 오류 0** | W1~W9 약점 복습 · T1~T7 혼동 한자 연계 · C1~C4 콘텐츠 · L1~L3 레이아웃/공개본 🧪 0 |
| `qa/hanja-v35/live_check.py` | **46/46 PASS · 콘솔 오류 0** | 공개 v35 라이브 대조 — 해시 11파일 로컬=라이브 · SW 49건 · 오프라인 · R33-01/R32-04/R32-01·02·03/PBT/기본 흐름 + v35 신규(약점 배너·허브·퀴즈, 비교 시트, 콘텐츠) |

- 라이브 파일 11개 해시 로컬=라이브: `index.html` `3508066168d42b7c…` · `sw.js` `f60162b927e54541…` · `data-deep.js` `2457cb9a3bac5577…` · `data-strokes-kr.js` `3c629dcb5d954f2a…` · `data-stroke-info.js` `cf57b30cce9aa505…` · `data-hsk.js` `368d425edef3e834…` · `data-hanja.js` `6bc62f7a276a9021…` · 글꼴 2 · 음원 조각 2. SW `hanja-chinese-v35` 캐시 49건(`data-deep.js`·`data-strokes-kr.js`·`data-stroke-info.js` 포함, 구 zh-sprite 0) · 공개 PWA 🧪 0 · 오프라인 재접속 v35 · 라이브에서도 R33-01 100/400 · R32-04 28설명 · R32-01·02 여유 240자 실패→이어 풀기→재시도 성공(이력 1·오답 20) · R32-03 두 탭 잠금·최신 답안 전환 · PBT 지우기 · v35 약점 배너/허브/퀴즈·비교 시트·콘텐츠 확인.
- 실행 환경: WebKit 아님 Chromium headless `/workspace/.cache/ms-playwright/...`, `LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu`, 로컬 HTTP 서버(`/workspace/work`).
- 재실행:
  - `python3 work/happystudy/qa/hanja-v35/verify_v35.py`
  - `python3 work/happystudy/qa/hanja-v35/verify_v35_issues.py`
  - `V35_ROOTS=/workspace/work/hanja-v35-qa/roots python3 work/happystudy/qa/hanja-v35/mixed_version.py`
  - `python3 work/happystudy/qa/hanja-v35/verify_sw_v35.py`
  - `python3 work/happystudy/qa/hanja-v35/verify_v35_new.py`
  - `python3 work/happystudy/qa/hanja-v35/live_check.py`
  - 미니앱 사본 재생성: `python3 work/happystudy/qa/hanja-v35/_src/build_mini_copy.py` → `mini-app update 69b0cc16-4e65-46ec-b4f9-a42289a7b915 --file mini-apps/hanja-chinese/index.html --seen <list seen>`

## 증거 파일

- 결과 JSON: `results-v35.json` · `results-v35-issues.json` · `results-v35-mixed.json` · `results-sw-v35.json` · `results-v35-new.json` · `results-live-v35.json`
- 로그: `logs/verify_v35.log` · `logs/verify_v35_issues.log` · `logs/verify_v35_mixed.log` · `logs/verify_sw_v35.log` · `logs/verify_v35_new.log` · `logs/live_check.log`
- 스크린샷 `shots/` (72장, read_file 직접 검수): `v35-new-01-flash-done.png`(다시 본 글자 집중 복습) · `02-weak-hub-flash` · `03-quiz-feedback-links` · `04-home-banner` · `05-twin-from-weak` · `06-weak-quiz-play` · `07-weak-result` · `08-weak-all-done` · `09-weak-write` · `10-weak-write-done` · `11-wrong-note` · `12-sheet-twins` · `13-twin-sheet` · `14-idiom-twinrow` · `15-idiom-quiz-feedback` · `16-twin-over-write` · `17-home` · `18-idiom-jianwu` · `19~25` 390 레이아웃(홈·약점 허브·비교 시트·퀴즈 피드백·오답노트·상세 시트·약점 따라 쓰기) · `26~28` 844×390 가로 레이아웃 외 v34 회귀 스크린샷.

## 미니앱 동기화 (v35)

- `mini-apps/hanja-chinese/index.html` SHA-256 `e81a368cb276ce1de896a7baa600edf035f491d6ab027669e86cba61bda229b5` (596,064B) — PWA v35 index + 기존 🧪 테스트 리모컨 core(`</style>` 뒤) + adapter(맨 끝), `hanja-zh.woff2` `@font-face`는 `.woff`만 참조하도록 치환, `sw.js` 없음.
- `mini-app update 69b0cc16-4e65-46ec-b4f9-a42289a7b915 --file mini-apps/hanja-chinese/index.html --seen pabDMFk5lRuy0-aQiiae5FdK8ztGIg0xYkp5B7gyTT18` → `updated` · 46파일 업로드 · 저장값 5개 유지(`hj.wrong` 4,499자 · `hj.streak` · `hj.envProbe` · `hj.race.snd` · `hj.race.best.idiom.전체` 전/후 완전 동일, `mini-app state get` 대조) · `mini-app pull` 페이지 SHA-256 로컬 미니 사본과 일치 · 새 seen `pabDMFk5lRuy0-aQiiae5FYNuQA5AM0D7i-lZ3WjAAWY`.
- 미니앱 사본 로드 스모크(실제 저장값 주입): `appVersion v35` · 🧪 테스트 리모컨 객체 존재 · 콘솔 오류 0 · 기존 오답 25건이 그대로 약점 25개(한자 11·사자성어 14)로 표시 · 페이지가 열기만 해서 저장소를 새로 쓰지 않음(키 5개 유지). 스크린샷 `work/hanja-v35-qa/minipull/mini-home.png`·`mini-weak-hub.png` 검수.

## 남은 한계

- 실기기 펜 입력·중국어 음성 품질·설치형 PWA·1,800자 의미 정확성은 검증 범위 밖( v34와 같은 한계). 콘텐츠 검증은 스크립트 길이·형식·표본 검수와 카드 스크린샷 검수까지입니다.
- 혼합 버전 실험은 보관 사본을 로컬 HTTP 서버로 번갈아 서빙한 통제 실험이며 운영 서버 갱신 시점의 관찰은 아닙니다.
- 쌍둥이 비교 시트는 54쌍(150자)을 글자 기준으로 연결합니다. 士처럼 두 짝에 속한 글자는 두 짝을 모두 보여 줍니다.
