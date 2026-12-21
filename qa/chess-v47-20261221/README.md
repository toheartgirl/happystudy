# 고양이 체스 v47 — 친구 대전 가로 화면 대사·이모티콘 배치 개선 (2026-12-21)

- 대상: `cat-chess/index.html` (686,442 bytes · sha256 `e0f2c97d8b65009bf2ab043759e4bbce399132d0d20c89dc0fd8501d91e5ef72`), `cat-chess/sw.js` (7,109 bytes · 캐시 `cat-chess-v47` · sha256 `fb977a4d2abb380b748cd10afe4cfa345b96c92d5cb53ffae090a1d05cd3cc5a`)
- happystudy `main` 코드 커밋: `ce62fec3654b8b4690be33807814576f1c3cecfc` · QA 기록 커밋: `3a8ba58b92845d8fddc52d865301db18b6f3cc3d` · README 해시 기입 커밋: `(다음 커밋)` (작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`)
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — index.html / sw.js SHA-256 라이브 = 로컬 일치 (`verify_live_v47.py` L5·L6)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-apps/cat-chess/index.html` = 공개본 + 🧪 5건 (md5 `c96a34f059450ebdb2d18a8681226410`, `mini-app pull` 재확인 일치 · 697,914 bytes), `app.py` (md5 `ce6eab6a6ef067b2763837c17b421cec`, 변경 없음). `mini-app update` 완료(페이지 + 31파일 + `app.py`, 새 seen `ph-E5CE00T8OfeVcIXQ4uB0gpTsVntktyj65RwEDvrqY`, 저장값 11개 보존, 테스트 리모컨 core/adapter 10 actions 유지). 공개본 🧪 0 / 미니앱 🧪 5.
- 변경 전 백업: `work/backup/20261221-cat-chess-v47/` (v46 `cat-chess/`, `mini-apps/cat-chess/`)
- QA 결과 파일 33개 합계 **1221/1221 PASS** (로컬 31파일 1167건: v39~v46 회귀·보존 1049건 + v47 신규 118건 · 미니 v47 20건 · 라이브 v47 34건) + `smoke_boot.py` PASS

## 무엇이 바뀌었나

사용자 지시: "오른쪽 빈공간이 아까워 / 선택할 간단한 대사랑 이모티콘 잘보이게 배치해" (`cc04-land-740-friendbar.png`)

### 1) 가로로 짧은 화면 친구 대전 — 남는 가운데 높이를 2열 대사 칩 그리드가 채운다
- `@media (orientation: landscape) and (max-height: 500px)` 의 `.gamewrap` 오른쪽 기둥 차례를 **상대 명패 → 내 명패 → 차례 안내(hud) → 대사 바(`#emoteBar`, 1fr) → 조작 버튼(`무르기·기권·설정`)** 으로 바꿔, 예전에 `무르기·기권·설정` 위에 비어 있던 `1fr` 을 대사 그리드가 모두 쓴다.
- `#emoteStrip`: 한 줄 가로 스크롤(44px 이모티콘만 잘림) → **2열 칩 그리드**(`grid-template-columns:repeat(2,minmax(0,1fr))`, 세로만 스크롤). 각 칩은 **이모티콘 + 대사 문구** (`안녕! 반가워 냥`, `잘 부탁해!`, `준비됐어!`, `냥?`, `좋은 수였어!`, `오, 날카로운데?`, `멋지다!`, `최고야 냥!` …) 를 한눈에 보여 준다. 문구는 2줄까지 줄바꿈(EN `Hi! Nice to meet you` 등) · 잘림 0.
- 스크롤 없이 바로 보이는 대사: **740×360 8개(4행)** · **844×390 10개(5행)** · 568×320 6개(3행, 작은 화면용 축소 규칙). 나머지 27개는 세로 스크롤로 도달.

### 2) 말풍선이 명패·안내·칩·버튼·판을 가리지 않는 자리
- 대사 그리드 바로 위에 힌트 줄 `#emoteTip`(`💬 누르면 냥이 말풍선이 떠요` / EN `💬 Tap a line to pop a speech bubble`, 높이 34px·작은 화면 28px)을 두고, **가로 친구 대전의 말풍선은 그 줄 높이에 맞춘 작은 말풍선(`.bubble.lane`, 꼬리는 위로)** 으로 그 줄 안에만 뜬다.
- 말풍선이 떠 있는 동안 힌트 문구는 숨기고(`seatTipSync` → `.emotetip.quiet`), 3.8초 뒤 말풍선이 사라지면 다시 보인다.
- 그 줄은 한 개뿐이라 **새 말풍선이 뜨면 다른 쪽 말풍선은 내려간다**(겹침 0).
- 세로 390×844 친구 대전(한 줄 가로 스트립·명패 위/아래 말풍선)과 일반 2인·AI 대전 가로 화면은 기존 동작·자리 그대로. 자유 텍스트 입력 0, `EMOTE_LIST` 27개 id(`stamp`) 전송 구조 그대로.
- `sw.js`: `CACHE='cat-chess-v47'` (+ 주석). `index.html`: `__ccAcad.ver='v47'`, EN_UI 사전에 힌트 줄 문구 추가.

## 검증 결과 — 1221/1221 PASS (Playwright Chromium · 페이지 오류 0)

### v47 신규
| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| 친구 대전 가로 740×360 · 844×390 · 568×320 (KO) + 740×360 EN: 2열 그리드 27칩 · 이모티콘+대사 문구 잘림 0 · 스크롤 없이 8/10/6개(첫 8개 포함) · 가로 스크롤 0 · 세로 스크롤 끝까지 마지막 대사 도달 · 힌트 줄 문구/높이 · 판 280/310/240px 유지 · 문서 스크롤 0 · 칩 터치→`api/room/say` stamp id만 전송+내 말풍선이 힌트 줄 안(명패·hud·칩·버튼·판 겹침 0 · quiet) · 친구 stamp 수신→말풍선 교체(겹침 0) · 자유 텍스트/모르는 id 무시(주입 0) · 3.8초 뒤 소멸+힌트 복귀 · 자유 입력칸 0 · 오류 0 / 세로 390×844: 기존 가로 스트립·말풍선 자리 보존·두 말풍선 동시 표시 / 일반 2인·AI 가로: 대사 바·힌트 줄 숨김·기존 말풍선 / 공개본 🧪 0·sw v47·ver v47 | 118/118 | `t_v47_friendbar.py` · `results-v47-friendbar.json` |
| 미니앱 사본 스모크: 공개본 🧪 0 / 미니 🧪 5 · v47 기능 포함 · verifyAll 212 · v46 표식 → v47 · 740×360 공부대전 · **740×360 친구 대전 2열 그리드·칩 터치 stamp hi·말풍선 자리** · 테스트 리모컨 10 actions · 오류 0 | 20/20 | `smoke_mini_v47.py` · `results-mini-v47.json` |
| 라이브: 해시 일치 · SW v47 · 공개본 🧪 0 · v47 표식 · 공유/초대/welcome gid · v45 허브 verifyAll 212 · 공부대전 · v46 공부대전 가로 740×360/844×390 · **라이브 친구 대전 가로 740×360·844×390 (2열 그리드 8/10개 · stamp hi 전송 · 힌트 줄 말풍선 · 친구 말풍선)** · CC-07 | 34/34 | `verify_live_v47.py` · `results-live-v47.json` |

### v39~v46 회귀 (전부 PASS · v47 버전에 맞춰 바꾼 단언만 명시)
- `reg_v41reg_regress_v39.py` 97/97, `reg_v41reg_regress_v39b.py` 28/28 (H2 캐시 `cat-chess-v47`), `reg_v41reg_regress_v40.py` 59/59, `reg_v41reg_t_cc04_landscape.py` 95/95 (740 친구 대사 바 표시 겹침 0 포함), `reg_v41reg_t_cc07_flip.py` 20/20, `reg_v41reg_t_cc10_network.py` 15/15, `reg_v41reg_t_r39_01_tactics.py` 117/117, `r39_02_clock` 76/76, `r39_03_coach` 21/21, `r39_04_retry` 16/16, `r39_05_lock` 39/39, `regress_v40` 59/59, `t_api_clock` 13/13, `t_api_clock_client` 8/8, `reg_t_cc07_start` 60/60, `r41_01_clock` 25/25, `r41_02_seen` 20/20, `r42_01_timeout` 61/61, `r42_01_replay` 10/10, `r42_01_api` 20/20, `r42_01_api_client` 27/27, `r43_01_gid` 24/24, `r43_01_api` 11/11, `r43_02_pwa` 11/11 (`cat-chess-v47` 활성·34개·페이지 v47), `r43_03_mate_order` 41/41, `r43_04_hud` 9/9, `r43_rule` 8/8, `verify_offline_v44.py` 9/9 (`cat-chess-v47`), `t_v45_acad.py` 38/38, `t_v45_study.py` 29/29, `t_v46_landscape.py` 42/42, `smoke_boot.py` PASS.

## 한계 · 참고
- 가로 친구 대전의 말풍선 자리는 한 줄이라, 3.8초 안에 양쪽 대사가 연달아 오면 가장 최근 말풍선만 보인다(겹쳐 보이지 않게 한 줄 교체). 세로 화면에서는 예전처럼 양쪽 말풍선이 동시에 뜬다.
- 말풍선 글씨·패딩·힌트 줄·칩 높이를 가로 높이에 맞춰 줄였지만(말풍선 12px · 칩 10px), 세로 화면·일반 모드 글자 크기는 그대로다.
- 740×360 에서 스크롤 없이 보이는 대사는 8개, 스크롤하면 27개 전부 도달한다.
- 헤드리스 환경 오디오 장치 부재로 인한 간헐 `AudioContext` 콘솔 메시지는 환경 오류로 보고 제외(앱·일반 페이지 오류 0). 실제 폰 2대 P2P 대전은 이 환경에서 확인 불가(v46과 동일: 로컬 API 목·라이브 페이지 mock으로 대국 화면·메시지 전송 경로 확인).
- 스크린샷 17장은 `shots/` (원본 PNG는 `work/cat-chess-v47/shots/`).
