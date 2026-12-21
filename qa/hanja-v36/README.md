# 한자 아지트 v36 — 급수별 정복률 보드 · 오프라인 A4 한자 쓰기·복습지 PDF

- 앱: `hanja-chinese/` · `APP_VERSION v36` · 서비스워커 `hanja-chinese-v36`(프리캐시 49건, v35와 동일 목록)
- 공개: https://toheartgirl.github.io/happystudy/hanja-chinese/
- 미니앱: `69b0cc16-4e65-46ec-b4f9-a42289a7b915` v36 동기화(페이지 + 46파일 · 🧪 테스트 리모컨 core/adapter 보존 · 공개 PWA 🧪 0 · 기존 저장값 5개 보존)
- 작업 전 백업: `work/backup/20261221-hanja-v36/`(PWA) · `work/backup/20261221-hanja-v36-mini/`(미니앱) · `work/backup/hanja-v36-audio-sha256.txt`

## 바뀐 파일 (v36)

| 파일 | 크기 | SHA-256 |
|---|---:|---|
| `hanja-chinese/index.html` | 682,270 B | `776ac2ac48e3ca0f137ce960bdf6c17f1e25e5a59302372f9f56bc021c92ca1c` |
| `hanja-chinese/sw.js` | 22,701 B | `a3f3771d6db5dd6acd8605ce673e1b5e56bf4d0e8b021ff01d8e327abbd4e6ac` |

- 나머지 앱 파일 51개는 v35와 **바이트 동일**(백업과 전수 비교: 53개 중 2개만 변경). 특히 `data-audio-zh.js`(`ec889b80…`)와 `assets/zh-chunk-01~24.mp3` 24조각(SHA-256 목록 `work/backup/hanja-v36-audio-sha256.txt` 25/25 OK), `data-hanja.js`·`data-rest.js`·`data-deep.js`·`data-hsk.js`·`data-exam.js`·`data-official.js`·`data-yakja.js`·`data-strokes.js`·`data-strokes-kr.js`·`data-stroke-info.js`·글꼴·아이콘·`manifest.webmanifest` 그대로. 저장 키 추가 없음(`hj.weak.v1`·`hj.wrong`·`hj.learned.*`·`hj.star.*`·`hj.daily.*`·시험 키 그대로).
- v35 보존: 약점 집중 복습 · 혼동 한자 54쌍(150자) 비교 시트 · 사자성어 유의어/반의어·예문 · 1,800자 자원 이야기/활용 어휘 900 · 1,800자 한국·중국 이중 필순 · 중국어 발음 스프라이트 24조각 · R32-01~05 저장 트랜잭션·구 탭 잠금·혼합 버전 격리 · PBT 지우기 · 디자인 시안 변경 없음.
- `index.html` 변경 요지: CSS v36 블록(보드·PDF 시트·홈 띠·홈 높이 보정 미디어쿼리), 홈 `#homeBoard` 띠, 한자 탭 圖 버튼 `#hBoard`, `#page-board`, `#pdfWrap`/`#pdfSheet`, `window.__hanjaApp`에 보드·PDF API 추가, 약점 허브 `#wkPdf` 버튼, `TAB_OF.board`, 폰 뒤로가기 스택(`pdfWrap`), `APP_VERSION v36`·표시 문구. `sw.js`는 캐시 이름 `hanja-chinese-v36`과 v36 주석만 변경(프리캐시 49건 목록 그대로).

## 새 기능

### 1) 급수별 정복률 보드 (`#page-board`)

- **들어가는 곳**: 홈의 새 띠 **📊 급수 정복률 보드**(`#homeBoard` — "익힘 N/1,800 · 정복률 P% · 약점 한자 M · A4 연습지 PDF"가 실시간 갱신, 약점 띠 바로 아래) · 한자 탭 머리의 **圖** 버튼(`#hBoard`) · 약점 집중 복습 허브·플래시/퀴즈 결과에서 이어지는 기존 약점 동선. 하단 탭은 홈을 켜 둔 채 보드 화면이 열리고(`TAB_OF.board='home'`), 보드의 `‹` 버튼·폰 뒤로가기로 홈에 돌아옵니다.
- **전체 현황 히어로**: 원형 링에 전체 정복률(`hj.learned.*` 기준, 1% 미만이면 소수 첫째 자리 예: 0.4%) · "1,800자 중 N자 익혔어요" · 가장 약한 급수 안내 · 칩 3개(약점 한자/사자성어 · ★ 즐겨찾기 · 오늘의 한자 N/5).
- **약한 급수 선정**: ① 약점(`hj.weak.v1` + `hj.wrong`을 실행 중에 합친 `weakItems()`)이 있는 급수 중 약점이 가장 많은 급수(동률이면 정복률이 낮은 쪽) → 없으면 ② 공부를 시작했지만 다 못 외운 급수 중 정복률이 가장 낮은 급수 → 없으면 ③ 시작 전 안내("아직 첫 글자를 외우기 전이에요. 8급 50자부터…") 또는 전부 완료 안내. 띠·카드에 `약한 급수` 표시, 약점 있는 급수는 `약점 N` 태그와 붉은 테두리.
- **급수별 카드 6개(8급 50 · 7급 100 · 6급 150 · 5급 196 · 4급 494 · 3급 810 = 1,800자)**: 정복률 큰 숫자 · 2색 막대(익힘 초록 / 약점 안 외운 글자 빨강 / 남음 회색) · `익힘 N · 약점 N · 남음 N` · **[🔥 집중 복습 · N문제]** · **[🖨️ 연습지 PDF]**.
  - **집중 복습**: 그 급수에 약점이 있으면 그 약점 한자만 약점 퀴즈(`Q.weak`·약점 띠·맞히면 약점/오답에서 제거)로, 없으면 그 급수의 **안 외운 글자**에서 무작위 10문제 훈음 퀴즈로 이어집니다.
  - **연습지 PDF**: PDF 시트가 그 급수로 미리 선택된 채 열립니다.
- **약점 한자 한눈에**: 약점 한자 칩(글자·훈음·급수 — 누르면 한자 상세 시트, 뒤로가기 시 보드 유지) · **[🔥 약점 집중 복습]**(약점 허브) · **[🖨️ 약점 한자 연습지 PDF]**. 사자성어 약점만 있으면 "사자성어 약점 N개가 있어요…"로 안내하고 약점 복습 버튼은 허브로 연결, 약점 한자 PDF는 비활성.
- **오늘의 한자**: 오늘의 5자(`hj.daily.*`) 칩 + **[🖨️ 오늘의 한자 연습지 PDF]**. 아직 시작 전이면 **[오늘의 5자 시작하기]**.
- **A4 한자 쓰기 연습지 PDF** 안내 카드: 약점 한자·오늘의 한자·8~3급 급수 버튼 8개(없는 소스는 비활성).

### 2) 오프라인 A4 한자 쓰기·복습지 PDF 생성기 (순수 JS)

- **여는 곳**: 보드의 급수 카드 [연습지 PDF]·약점/오늘/PDF 패널 버튼 · 약점 허브 **[🖨️ 약점 한자 연습지 PDF]**(`#wkPdf`). 하단 시트 `#pdfWrap`/`#pdfSheet`(z 135, twinWrap과 같은 모양, 뒤로가기·✕·바깥 클릭·Esc로 닫힘).
- **고르기**: 소스 8개(약점 한자 · 오늘의 한자 · 8~3급) · 급수는 **순서**(안 외운 글자·약점 먼저 / 책 차례대로)와 **글자 수**(12·24·30자) — 한 번에 최대 30자. 선택 즉시 "담을 한자 N자 · 출처 · 연습 N쪽 + 정답·뜻풀이"와 글자 미리보기(약점 빨강·외운 글자 초록)가 갱신되고, **[🖨️ A4 연습지 PDF 만들기 (N자)]** 버튼으로 다운로드합니다.
- **글자 우선순위(스마트 순서)**: 약점(`hj.weak.v1`·`hj.wrong`) → 안 외운 글자(데이터 차례) → 외운 글자. 3급 등 800자 급수도 30자까지 담고 최대 30자로 자릅니다. `약점`/`오늘` 소스는 각각 약점 한자·오늘의 5자를 그대로 담습니다.
- **렌더링(캔버스 1240×1754 px → JPEG → 자체 PDF 조립, A4 595.28×841.89 pt)**: 외부 라이브러리·네트워크 없음. `hpBuildPages`가 캔버스에 그리고 `hpAssemblePdf`가 `%PDF-1.4` 객체를 직접 만듭니다. 보기·인쇄용 PDF에는 텍스트가 아니라 150dpi 래스터 페이지가 들어가요(v35의 가운데·중학 국어 PDF와 같은 방식).
  - **연습지 쪽**: 머리(날짜·붉은 漢 도장·제목·부제·"① 흐린 글자를 따라 쓰고 ② 옆 빈 칸에 혼자 써 보세요."·이름/날짜 줄) → 글자마다 한 줄: `번호 · 급수 · 획수 · 부수(부수 훈음)` / **훈·음** / **자원 요약**(`data-deep.js`의 연상 팁·글자 구성, 2줄까지) + **田자 격자 칸 5개**: 첫 칸은 **흐린 회색 따라쓰기 글자**(`#C2BAAE`, 앱의 한국 필순 SVG 경로 `strokeResolve(trad,'kr','hanja').D.s`를 `Path2D`로 그대로 채워 필순 애니메이션과 같은 자형) + 점선 십자, 나머지 4칸은 빈 칸. 6~7줄/쪽(첫 쪽 6자).
  - **정답·뜻풀이 쪽**: 쪽마다 붉은 띠 **정답 · 뜻풀이** → 글자마다 번호·글자 상자(잉크색 SVG 글자)·**훈·음**·`급수 · 획수 · 부수 · 병음 · 간체` · **자원**(어원 풀이) · **연상**(연상 팁) · **활용**(8~6급 300자는 실생활 활용 어휘 3개(뜻), 그 밖은 `krWords` 낱말). 쪽 번호·꼬리말.
  - 파일명: `한자아지트_쓰기연습지_YYYYMMDD_<약점한자|오늘의한자|8급…>_N자.pdf`. 예: 약점 3자 = 2쪽(연습 1+정답 1) 214KB, 8급 24자 = 8쪽(연습 4+정답 4) 1.2MB, 3급 30자 ≈ 10쪽.
  - 오프라인: `data-strokes.js`·`data-strokes-kr.js`는 49건 프리캐시에 있어, 오프라인에서도 `loadStrokeAll()`이 캐시에서 읽어 PDF가 만들어집니다. 미니앱에서는 blob `<a download>`가 공유 시트로 열립니다.

### 3) 홈 높이 보정 (v36 CSS)

- 홈에 정복률 띠가 하나 늘어도 390×844·짧은 화면에서 홈 로비(더보기 4버튼까지)가 탭바 위에 다 들어오도록 `.hv-stage` 최소 높이만 미디어쿼리로 조정했습니다(≥741px 108px · 681~740px 62px · ≤680px 18px + 띠 여백/아이콘 축소). 기존 카드·시안·아이콘·장면은 그대로입니다.

## 검증 결과

| 스크립트 | 결과 | 범위 |
|---|---|---|
| `qa/hanja-v36/verify_v36.py` | **173/173 PASS · 콘솔 오류 0** | v35 회귀 173건(A~P) — 1,800자·이중 필순·음원·자원 스토리·활용 어휘 900·사자성어·쌍둥이 54·R31/R32/R33·390×844/844×390·오프라인(SW 49건). H(따라 쓰기 힌트) 다음 글자를 學으로 고정해 1획 글자 무작위로 인한 흔들림 제거 |
| `qa/hanja-v36/verify_v36_issues.py` | **34/34 PASS · 콘솔 오류 0** | R32-01·02 저장 부족 롤백·오답 20 · R32-03 두 탭 잠금/전환 · PBT 지우기 · 레이아웃 |
| `qa/hanja-v36/mixed_version.py` | **31/31 PASS** | R32-05 혼합 버전(v31·v33↔v36) 답안 격리·단일 탭 업그레이드 |
| `qa/hanja-v36/verify_sw_v36.py` | **34/34 PASS** | 프리캐시 49건·버전 불변·업데이트 실패 롤백·열린 탭 띠·새로고침 뒤 이어 풀기·구 캐시 정리(v36↔가짜 v37) |
| `qa/hanja-v36/verify_v36_v35reg.py` | **63/63 PASS · 콘솔 오류 0** | v35 신규 기능 회귀 — W1~W9 약점 복습 · T1~T7 혼동 한자 연계(54쌍 전수) · C1~C4 콘텐츠 · L1~L3 |
| `qa/hanja-v36/verify_v36_new.py` | **70/70 PASS · 콘솔 오류 0** | U1~U9 급수 정복률 보드 · P1~P9 A4 한자 쓰기 연습지 PDF · L1~L3 레이아웃/공개본 🧪 0 |
| `qa/hanja-v36/live_check.py` | **51/51 PASS · 콘솔 오류 0** | 공개 v36 라이브 대조 — 해시 11파일 로컬=라이브 · SW 49건 · 오프라인 · R30/R31/R32/R33/R32-04/PBT + v35 회귀 + v36 보드·PDF 다운로드(3자 2쪽)·픽셀 확인·8급 30자 빌드 |

- **신규 v36 테스트 요지**
  - U1 홈 띠 문구·클릭→보드·보드 ‹→홈·한자 탭 圖→보드 / U2 빈 상태(0% 링·급수별 50/100/150/196/494/810자·비활성 버튼·안내) / U3 학습·약점 주입(익힘 10·0.6%·약점 한자 3·사자성어 1·8급 10% 약한 급수·약점 2·막대 폭 10%·4%·7급 3%·홈 띠 갱신) / U4 약점 없이 8급 다 외움 → 6급이 약한 급수·8급 '다 외움 ✓' / U5 약점 칩→상세 시트→뒤로가기 시트만 닫힘 / U6 8급 약점 집중 복습=약점 2문제·약점 띠, 6급=안 외운 글자 훈음 10문제 / U7 사자성어 약점만: 약점 복습 허브 연결·약점 한자 PDF 비활성 / U8~U9 급수 PDF 버튼→시트(8급·24자·소스 8개·옵션)·뒤로가기 2회(시트→보드→홈).
  - P1 약점 3자 PDF(파일명·`%PDF-1.4`·`%%EOF`·A4 2쪽·JPEG 1240×1754·`HPF.last`·시트 버튼 복구) / P2 8급 24자 스마트 순서(약점 2자 먼저·외운 글자는 뒤에만·8쪽 4+4·1.2MB) / P3 12자·책 차례(첫 글자 敎)·30자·최대 30자 제한 / P4 오늘의 한자 3자(2쪽) / P5 픽셀 검사(따라쓰기 칸에만 회색 화소 2152·빈 칸 0·2번째 글자 2527·제목 잉크 6155·정답 쪽 글자 상자 잉크 437·붉은 띠 346·여백 흰색) / P6 약점 허브 `#wkPdf`(약점 없으면 비활성·2자→시트·뒤로가기 시 허브 유지) / P7 SW 프리캐시 49건 뒤 **오프라인 재접속**에서 보드→약점 2자 PDF 생성·다운로드 성공 / P8 엣지(빈 상태 약점→8급 대체·3급 30자 10쪽) / P9 844×390 보드·시트 넘침 0.
- **스크린샷·PDF 육안 검수**(`read_file` 직접 열람): `shots/v36-new-01~24-*`(홈·보드 빈/주입/다른 급수/가로·PDF 시트 8급/약점/허브·오프라인·퀴즈), `shots/v36-pdf-g8-24-p1·p2·p4·p5·p8.png`(연습 1·2·4쪽, 정답 1·4쪽), `shots/live-v36-01-board.png`·`live-v36-pdf-p1/p2.png`, `work/hanja-v36-qa/minipull/mini-board.png`·`mini-home.png`·`mini-pdf-sheet.png`. 머리 문구·이름/날짜 줄 겹침을 발견해 수정했고, PDF 시트의 `.opts` 클래스가 퀴즈 선택지 CSS와 충돌해 옵션이 세로로 쌓이던 것을 `.pdf-opts`로 고쳤습니다.
- **라이브 해시 로컬=라이브 11파일**: `index.html` `776ac2ac48e3ca0f…`(682,270B) · `sw.js` `a3f3771d6db5dd6a…`(22,701B) · `data-deep.js` `2457cb9a3bac5577…` · `data-strokes-kr.js` `3c629dcb5d954f2a…` · `data-stroke-info.js` `cf57b30cce9aa505…` · `data-hsk.js` `368d425edef3e834…` · `data-hanja.js` `6bc62f7a276a9021…` · `fonts/hanja-zh.woff2` `4cfc8869cc09727d…` · `fonts/hanja-zh.woff` `9ea2cffc10aa6b80…` · `assets/zh-chunk-01.mp3` `32c1917f212e98ea…` · `assets/zh-chunk-24.mp3` `a305224023331aa6…`. SW `hanja-chinese-v36` 캐시 49건(`data-deep.js`·`data-strokes-kr.js`·`data-stroke-info.js` 포함, 구 zh-sprite 0) · 공개 PWA 🧪 0 · 라이브에서 보드(0.4% 링·약한 급수 8급·8급 10% 익힘 5 약점 2 남음 45)·약점 3자 PDF 다운로드(2쪽)·8급 30자 빌드 확인.
- 실행 환경: Chromium headless(Playwright) + `LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu`, 로컬 HTTP 서버(`/workspace/work`). PDF 픽셀 검사는 Pillow, PDF 구조·렌더는 `pymupdf`.
- 재실행:
  - `python3 work/happystudy/qa/hanja-v36/verify_v36.py`
  - `python3 work/happystudy/qa/hanja-v36/verify_v36_issues.py`
  - `V36_ROOTS=/workspace/work/hanja-v36-qa/roots python3 work/happystudy/qa/hanja-v36/mixed_version.py`
  - `python3 work/happystudy/qa/hanja-v36/verify_sw_v36.py`
  - `python3 work/happystudy/qa/hanja-v36/verify_v36_v35reg.py`
  - `python3 work/happystudy/qa/hanja-v36/verify_v36_new.py`
  - `python3 work/happystudy/qa/hanja-v36/live_check.py`
  - 미니앱 사본 재생성: `python3 work/happystudy/qa/hanja-v36/_src/build_mini_copy.py` → `mini-app update 69b0cc16-4e65-46ec-b4f9-a42289a7b915 --file mini-apps/hanja-chinese/index.html --seen <list seen>`

## 증거 파일

- 결과 JSON: `results-v36.json` · `results-v36-issues.json` · `results-v36-mixed.json` · `results-sw-v36.json` · `results-v36-v35reg.json` · `results-v36-new.json` · `results-live-v36.json`
- 로그: `logs/verify_v36.log` · `logs/verify_v36_issues.log` · `logs/verify_v36_mixed.log` · `logs/verify_sw_v36.log` · `logs/verify_v36_v35reg.log` · `logs/verify_v36_new.log` · `logs/live_check.log`
- PDF 산출물: `pdfs/weak-3.pdf`(+`weak-3-p1/p2.png`) · `pdfs/g8-24.pdf`(+`g8-24-page1.png`·`g8-24-p1/p5/p8.jpg`) · `pdfs/today-3.pdf` · `pdfs/offline-weak-2.pdf`
- 스크린샷 `shots/` 106장(v36 회귀 40 · v35 회귀 28 · v36 신규 23 `v36-new-*` · 라이브 8 · PDF 렌더 7 `v36-pdf-*`)

## 미니앱 동기화 (v36)

- `mini-apps/hanja-chinese/index.html` SHA-256 `5668e1c92ca858432fafaf7d74bfe1098277e894f87cfacc14bee86dec70fc9d` (693,778B) — PWA v36 index + 기존 🧪 테스트 리모컨 core(`</style>` 뒤) + adapter(맨 끝), `hanja-zh.woff2` `@font-face`는 `.woff`만 참조하도록 치환, `sw.js` 없음.
- `mini-app update 69b0cc16-4e65-46ec-b4f9-a42289a7b915 --file mini-apps/hanja-chinese/index.html --seen pabDMFk5lRuy0-aQiiae5FYNuQA5AM0D7i-lZ3WjAAWY` → `updated` · 46파일 업로드 · 저장값 5개 유지(`hj.wrong` 4,499자 · `hj.streak` · `hj.envProbe` · `hj.race.snd` · `hj.race.best.idiom.전체` 전/후 완전 동일, `mini-app state get` 대조) · `mini-app pull` 페이지 SHA-256 = 로컬 미니 사본 일치 · 새 seen `pabDMFk5lRuy0-aQiiae5FZfEwuvIJ0TVpE1JRqEFWPw`.
- 미니앱 사본 로드 스모크(실제 저장값 주입, `work/hanja-v36-qa/minipull/`): `appVersion v36` · 🧪 테스트 리모컨 객체 존재 · 콘솔 오류 0 · 기존 오답 25건이 약점 25개(한자 11)로 보드에 표시(익힘 0/1,800 · 약점 한자 11 · 사자성어 14) · 열기만 해서 저장소를 새로 쓰지 않음(키 5개 유지) · 약점 한자 11자 PDF(4쪽 2+2, 585KB) 다운로드 성공.

## 남은 한계

- 실기기 펜 입력·중국어 음성 품질·설치형 PWA·1,800자 의미 정확성은 검증 범위 밖(v35와 같은 한계).
- PDF는 캔버스 래스터(JPEG 150dpi) 페이지로 만듭니다 — 텍스트 검색·복사는 되지 않지만 A4 인쇄 품질과 한글·한자 자형은 검수한 범위에서 깨짐이 없었습니다. 실기기 기본 인쇄 대화상자 동작(용지 여백)은 기기 브라우저에 따르며 자동 검증 범위 밖입니다.
- 혼합 버전 실험은 보관 사본을 로컬 HTTP 서버로 번갈아 서빙한 통제 실험이며 운영 서버 갱신 시점의 관찰은 아닙니다.
- `verify_v36.py`의 1회차 실행에서 H(따라 쓰기 힌트) 다음 글자가 무작위로 一처럼 1획인 글자가 뽑히면 `원 >= 2` 검사가 흔들렸습니다(앱 문제 아님). v36 QA에서는 다음 글자를 學으로 고정해 재현성을 확보했습니다.
- `mixed_version.py` T1의 오프라인 reload 콘솔 검사는 로컬 서버와 오프라인 전환 타이밍에 따라 `net::ERR_SOCKET_NOT_CONNECTED`가 간헐적으로 찍혀 1회 FAIL 뒤 재실행 31/31 PASS가 되었습니다(앱 동작·v36 기능과 무관한 하네스 타이밍).
