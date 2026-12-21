# Cat Hangul v10 검증 보고 — 약점 글자·퀴즈 집중 복습 + 오프라인 A4 한글 따라쓰기·조합 연습지 PDF (2026-12-21)

## 변경 요약
- **약점 복습(Weak Review)**: 퀴즈·받아쓰기에서 틀린 글자·음절·낱말·문장을 `localStorage.ch_weak`에 자동으로 모은다.
  - 퀴즈 오답 1건 → 문항 종류별 약점 항목 기록: `sound`→음절, `build`→음절+자모 3종, `vform`→복모음, `final`→받침(+낱말), `pic·w2m·m2w`→낱말, `blank`→낱말, `e2p·p2e`→문장(존댓말). 항목별 `wrong` 횟수·`ts`·로마자/뜻(`sub`) 저장, 최대 40개(오래되고 적게 틀린 것부터 밀려남).
  - 받아쓰기 오답·정답 보기 → 틀린 단어를 약점에 기록(사전 낱말이면 낱말, 아니면 음절 최대 4자). 받아쓰기 정답이면 그 문장의 약점 낱말을 목록에서 제거.
  - **퀴즈 시작 화면 💪 Weak Review 카드**: 남은 약점 수·안내 문구·`Review weak items`/`Trace` 버튼. 없으면 비활성·안내.
  - **퀴즈·약점 결과 화면**: 점수 아래에 `🔁 Review misses`(이번에 틀린 것만 모아 바로 다시 풀기) / `✏️ Trace misses`(약점 따라쓰기로 이동) 버튼을 리뷰 목록 위에 배치. 약점 복습 결과는 제목 `Weak review done!`·`N cleared · M still to practise.`, 남으면 `Review remaining`, 없으면 `Play again`.
  - **약점 다시 풀기**: 약점 항목 1개당 문항 1개를 원래 형태로 재출제(sound↔build, vform, final, pic/w2m/m2w, blank, e2p/p2e) 최대 10문항. 맞히면 목록에서 제거(cleared), 틀리면 `wrong+1`로 남아 다음 판에 다시 나옴. 전부 맞힐 때까지 반복 가능.
  - **따라쓰기와 연결**: 따라쓰기 탭에 `Weak` 세그먼트 추가. 약점 자모(획순 가이드)와 약점 음절(점선 블록 가이드, `trace the whole block`)을 손가락으로 따라 쓰고 `Done!` 반응. 따라쓸 글자가 없으면 `wEmpty` 안내 카드(약점이 낱말뿐이면 연습지 안내).
  - **받아쓰기 완료 화면**: 약점이 있으면 `Review misses` / `Trace` 버튼 추가.
- **오프라인 A4 한글 연습지 PDF (순수 JS, 외부 전송 0)**: 따라쓰기 탭 하단 `🖨️ A4 Tracing Worksheet` 카드.
  - 캔버스 1654×2339(A4 200dpi)에 로컬 폰트(Jua·Pretendard·JetBrains Mono)로 그리고 JPEG(DCTDecode)로 심은 PDF 1.4를 순수 JS로 조립. 다운로드 `<a download>`(blob:), 안 되면 `navigator.share` 폴백.
  - 6종 연습지: **Jamo** 2쪽(기본 자음 14·모음 10 + 쌍자음 5·복모음 11·받침 7, 획순 번호 원+점선 획), **Syllables** 1쪽(가~하 14자, 본 글자·점선 2회·빈 칸 + 로마자), **Batchim** 1쪽(각 간 갈 감 갑 강 · 국 눈 물 밤 집 방 옷), **Words** 2쪽(8주제×3 = 24낱말, 로마자·뜻), **Combine** 1쪽(자음 8×모음 6 조합 격자 48블록 + 내가 만든 블록 8칸), **Weak** (틀린 약점만: 자모·음절·낱말·문장, 최대 24개, 필요 시 여러 쪽).
  - 파일명 `cat-hangul-worksheet-<type>-YYYYMMDD.pdf`, 완성 후 "PDF ready · N pages · KB" 안내 + 토스트. EN/KO 모두 지원(한국어 연습지는 제목·이름/날짜·안내문이 한국어).
- **버전 v10**: `<meta name="cat-hangul-version" content="v10">`, `sw.js` 캐시 `cat-hangul-v9 → cat-hangul-v10`, 매니페스트 설명 갱신, 첫 화면 문구에 175단어·약점 복습·A4 연습지 반영. v9 기능(블록 연구소 3단계·따라쓰기 40자·단어 175·문장 48·이야기 5편·K-Life 40쌍·받아쓰기 10·퀴즈 4단계)은 모두 보존.
- **허브 숫자 정비** (`happystudy/index.html`, 디자인·구조 보존, `hub-v17 → hub-v18`): Cat Hangul 카드 최신 수치, 고양이 체스 `배움 교실 72` → `13단계 도장깨기 · 냥코치 전술·엔드게임 코칭 · 배움 교실(레슨 12단계 55스텝 · 전술 퍼즐 200 · 공부대전)`, 중학 국어 → `1,050문항 · 개념 카드 46장 · 용어 112개 · 어휘 탭 · 관용 표현 50문항 · 고1 모의고사 · 실전 모의고사 45문항·80분`, 매쓰 레이싱 → `문제 유형 14종 × 4단계 · 오개념 1:1 저격 진단 · 약점 리매치 20게이트 · 구몬식 A4 학습지 PDF`, 초등 공부방 → `읽기 지문 86편 · 비수학 문제은행 1만 문항 · 오개념 저격 · 약점 복습 · A4 학습지 PDF`. 한글 맞춤법 카드는 v12 커밋에서 이미 최신, 한자 아지트·역사 아지트 카드는 진행 중인 v35/v1.4 작업 전 기준으로 최신 수치였음.

## 검증 결과 (Playwright Chromium, 2026-12-21)
- **`verify_v10.py`: 95 / 95 PASS**, 콘솔 오류·페이지 오류 0.
  - 정적: v10 메타·SW `cat-hangul-v10`·매니페스트, 공개본 🧪/hj-test-remote 0건, i18n EN/KO 키 123개 일치.
  - 퀴즈 1단계 10문항(4맞음·6틀림, 글자 오답 강제 포함) → `ch_weak` 11항목(jamo/syl/word/sent), `end score 4/10`·리뷰 6행·`Review misses`/`Trace misses` 노출.
  - `Trace misses` → 따라쓰기 Weak 모드: 약점 자모+음절 4칩, 자모 획 가이드 & 음절 점선 블록 가이드 캔버스 렌더, 실제 드래그 → `Done!` good 반응.
  - A4 연습지 6종 UI 생성·다운로드: 파일명 규칙, `%PDF-` 헤더, pymupdf로 A4 595.28×841.89·쪽수(jamo 2·syl 1·batchim 1·words 2·combine 1·weak 1) 확인, 완성 안내 문구 확인.
  - 약점 복습: 11항목 → 1판 10문항(모두 정답 solver) → 1남음 → `Review remaining` → 2판 → 목록 0. 결과 제목/문구/버튼 라벨 확인.
  - 약점 오답: `word:사과` 시드 → 일부러 오답 → `wrong 2` 유지·`still to practise`·`Review remaining` → 정답 → cleared.
  - 받아쓰기: 오답 입력 → 약점 11항목 기록, 10문장 정답 보기 완료 → 완료 화면 `Review misses`/`Trace` 노출 → `Trace`로 Weak 모드 이동.
  - KO 전환: 약점 복습/따라쓰기/연습지 카드·칩 한국어화, 한국어 연습지 PDF 1쪽 생성.
  - 오프라인: SW `cat-hangul-v10` 캐시(≥9) → 오프라인 reload → 첫 화면·퀴즈 → **오프라인에서 자모 PDF 2쪽(642,294B) 생성 성공**.
  - 반응형: 390×844 전 화면 가로 넘침 0, 가로 844×390(write·weak empty·quiz start·quiz question), 320×568(write·quiz start) 넘침 0.
- **`verify_regress.py` (v9 회귀 103항목): 103 / 103 PASS** — 블록 3세트 68칩, 따라쓰기 40자 획 가이드·ㄲ/ㅢ 드래그, 단어 175·필터 9종, 문장 48·받아쓰기 10문장 두 경로, 이야기 5편 29문장, K-Life 40쌍, 퀴즈 4단계×10문제 전수, 저장값·홈 반영·뒤로가기, 오프라인, 가로/320 반응형, 콘솔 오류 0.
- **PDF 렌더 육안 검수** (`pdfpng/*.png`, read_file로 직접 확인): 자모 1·2쪽(획순 번호 원, 점선 획, 빈 칸), 기본 글자 가~하, 받침 글자, 낱말 1·2쪽, 조합 격자, 약점 연습지, 한국어 기본 글자 — 글자·격자·머리말·쪽번호 모두 정상.
- **미니앱 검증** (`mini_check_v10.py`: ALL PASS) — HTTP에서는 테스트 리모컨 OFF(🧪 0), Pickle 플래그에서만 ON(🧪 버튼·v10 액션 4종 추가: 약점 복습 채우기/시작, A4 연습지 PDF 자모/약점, 기록 초기화에 `ch_weak` 추가), 미니앱 동작·콘솔 오류 0.
- **허브 확인** (`hub_check.py`): 카드 8장, 390px 가로 넘침 0, 콘솔 오류 0.

## PDF 산출물 (qa/cat-hangul-v10/pdfs, 렌더 pdfpng)
| 종류 | 쪽 | 크기 | 렌더 |
|---|---|---|---|
| jamo (자모 1·2) | 2 | 642,294 B | jamo_p1.png, jamo_p2.png |
| syl (기본 글자 가~하) | 1 | 277,005 B | syl_p1.png |
| batchim (받침 글자) | 1 | 282,513 B | batchim_p1.png |
| words (낱말 24) | 2 | 605,442 B | words_p1.png, words_p2.png |
| combine (조합 연습) | 1 | 300,794 B | combine_p1.png |
| weak (약점) | 1 | 207,684 B | weak_p1.png |
| ko_syl (한국어) | 1 | 265,153 B | ko_syl_p1.png |
| offline_jamo (오프라인 생성) | 2 | 642,294 B | — |

## 배포 좌표
- 백업: `work/backup/20261221-cat-hangul-v10/` (v9 `cat-hangul/`, `mini-cat-hangul/`, `hub-index.html`, `hub-sw.js`)
- 로컬 해시 (v10):
  - `cat-hangul/index.html` 278,461 B sha256 `90111ce9a3469430f6bbba513bb4be1ab4405d793ea1a73c5ef1a7a0a49c353f`
  - `cat-hangul/sw.js` 2,816 B sha256 `bca6a12e8768d187d3dab8352f7ad6eae7ba027cd05e9fcfa69f935c49328486` (`cat-hangul-v10`)
  - `cat-hangul/manifest.webmanifest` 1,058 B sha256 `bb949084238ba1bcbed1d2af8686605ad4e0d9d4f87336f1587d11659681be2b`
- 미니앱 `3069faf2-238a-4cf9-9f40-922d890ebb40`: `mini-app update` 성공(페이지 + `hangul-room.webp`·아이콘 2개, manifest.webmanifest는 미니앱 파일 형식상 제외 — v9와 동일). `mini-app pull` md5 `24e965e7e9a669068318b63b272a4683` = `mini-apps/cat-hangul/index.html` 288,994 B (공개본 + 🧪 core/adapter, PWA 전용 SW 등록 스크립트 제거). seen `pMGn68iOKTPmfQJItiQ67QOLfGbpvkEi_nG8Ej-XONRg`.
- 커밋/라이브: (아래 '배포 기록'에 추가)

## 배포 기록
- 앱·QA 커밋: **`46e1301`** — `toheartgirl/happystudy` `main` (author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`), `cat-hangul/`·`index.html`·`sw.js`·`qa/cat-hangul-v10/` 외 다른 앱 무변경
- 라이브 해시 일치 (GitHub Pages build `46e1301…` status `built`, 2026-12-21):
  - `cat-hangul/index.html` 278,461 B sha256 `90111ce9a3469430f6bbba513bb4be1ab4405d793ea1a73c5ef1a7a0a49c353f` = 로컬 == 라이브
  - `cat-hangul/sw.js` 2,816 B sha256 `bca6a12e8768d187d3dab8352f7ad6eae7ba027cd05e9fcfa69f935c49328486` = 로컬 == 라이브 (`cat-hangul-v10`)
  - `cat-hangul/manifest.webmanifest` 1,058 B sha256 `bb949084238ba1bcbed1d2af8686605ad4e0d9d4f87336f1587d11659681be2b` = 로컬 == 라이브
  - 허브 `index.html` sha256 `51bd2b7efaedde0397d6e4bd0d95d08f8a259d9962642231a04e8d7d220d389c`, `sw.js` sha256 `c6ced3985b726038b4030a371aeb224a18c3aa65c29de525c23b369fbd331fc3` (`hub-v18`) = 로컬 == 라이브
- 라이브 검증 (`live_check_v10.py`: **18 / 18 ALL PASS**) — HTTP 200, v10 스플래시 문구, 홈 6카드, SW 캐시 `cat-hangul-v10`(≥9), 블록 세트3 28받침, 단어 175, 문장 48, 퀴즈 4단계+약점 박스 빈 상태, 연습지 카드 6칩, **라이브 UI에서 A4 자모 PDF 2쪽 생성(`pdfs/live_jamo.pdf`)**, 허브 카드 5종 최신 문구(Cat Hangul·체스·중학 국어·매쓰 레이싱·초등 공부방), 콘솔 오류 0. 스크린샷 `shots/live-write-worksheet.jpg`.
- 미니앱 `3069faf2-238a-4cf9-9f40-922d890ebb40`은 위 46e1301 공개본 + 🧪 core/adapter로 동기화 완료(위 '배포 좌표' 참고).
