# 고양이 체스 v46 — L45-01 공부대전 · 배움 교실 가로 레이아웃 (2026-12-21)

- 대상: `cat-chess/index.html` (680,298 bytes · sha256 `677c1e39b18d5b1b31e27fd36683ab52121c77aa86da0d9ecd30ef019d9f36bc`), `cat-chess/sw.js` (6,884 bytes · 캐시 `cat-chess-v46` · sha256 `14c3d9e19e3a0f2b92c06d516e0f50eb9c95c8964c0db5809e577f97cfa54b32`)
- happystudy `main` 코드 커밋: `8b147e1dde09e8bf210e577c8c92b3ecced300ce` · QA 기록 커밋: `2c88cc4a73c62d09b7389042aee2c18e6379a737` (이 README 커밋 SHA 기입은 바로 다음 커밋) (작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`)
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — index.html / sw.js SHA-256 라이브 = 로컬 일치 (`verify_live_v46.py` L5·L6)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-apps/cat-chess/index.html` = 공개본 + 🧪 5건 (md5 `319c2d97b778d5804f374581f7a6d315`, `mini-app pull` 재확인 일치 · 691,770 bytes), `app.py` (md5 `ce6eab6a6ef067b2763837c17b421cec`, 변경 없음). `mini-app update` 완료(페이지 + 31파일 + `app.py`, 새 seen `ph-E5CE00T8OfeVcIXQ4uB38J3gfink_ulugejL6Ba1o`, 저장값 11개 보존). 공개본 🧪 0 / 미니앱 🧪 5.
- 변경 전 백업: `work/backup/20261221-cat-chess-v46/` (v45 `cat-chess/`, `mini-apps/cat-chess/`)
- QA 결과 파일 32개 합계 **1098/1098 PASS** (기존 v39~v45 회귀·보존 1007건 + v46 가로 레이아웃 42건 + 미니 v46 17건 + 라이브 v46 32건) + `smoke_boot.py` PASS

## 무엇이 바뀌었나 (L45-01 P3)

Codex L45-01: 740×360 가로에서 머리글 아래 사용 높이가 310px 인데 체스판이 320px 라, 64칸 전체와 조작 버튼·훈수 안내를 동시에 보지 못하고 스크롤이 필요했다.
→ v46 은 **배움 교실 플레이 화면**(`main.acad.is-play` — 레슨·퍼즐·📚 공부대전 공용)의 **가로로 짧은 화면**(`(orientation: landscape) and (max-height: 500px)`, 기존 대국 화면 가로 규칙과 같은 기준)만 바꿨다.

- `main.acad.is-play` 가로: 2기둥 그리드 — 왼쪽 기둥 = 체스판(`#acadBox`), 오른쪽 기둥 = 교실 머리글 · 문제 머리(`.acadbar`) · 난이도 칩(`#acadDots`) · 훈수 안내(`#acadMsg`) · 조작 버튼(`.acadacts`)을 차례로. `.acadplay{display:contents}` 로 판과 나머지를 각각 기둥에 배치(기존 대국 화면 가로 규칙과 같은 방식).
- `fitBoard()` 가로 분기: 실제 사용 높이(`innerHeight − 상단 50px − main 위아래 여백`)와 왼쪽 기둥 폭(그리드 `grid-template-columns` 실측) 안에서 `s = floor(min(왼쪽기둥폭 − 22, 사용높이 − 22))` 로 판을 정한다.
  - 740×360 → 판 **280px**(35px 칸 · 박스 302×302 · y 54..356) — 기존 320px(스크롤 291px) → **문서 높이 360 = 뷰포트(스크롤 0)**
  - 844×390 → 판 **310px**(38.75px 칸 · 박스 332×332 · y 54..386) — 스크롤 0
- 오른쪽 기둥 글자·버튼을 가로 높이에 맞게 축소(안내 10.8px · 버튼 10.5px · 칩 9.5px), 안내 상자는 남는 높이를 채우고 길면 내부 스크롤. 공부대전 복기 카드(`.studyreview`)는 행 여백·글자를 줄여 740×360 에서 3줄 복기가 내부 스크롤 없이 한 상자에 들어간다.
- 가로가 아닌 세로(390×844) · 일반 2인/AI/친구 대전 `.gamewrap` · 허브/목록 화면은 CSS·코드 경로를 건드리지 않았다.
- `sw.js`: `CACHE='cat-chess-v46'` (+ 주석). 프리캐시 34개·설치/활성/보충 로직 변화 없음.
- `index.html`: `window.__ccAcad.ver = 'v46'` 표식 추가(테스트의 버전 판별용, 화면 무관), 주석 v46 갱신.
- `mini-apps/cat-chess/index.html`: 공개본 + 기존 🧪 두 블록 그대로 (`sync_mini.py` 로 생성, 공개본 🧪 0건).

## 검증 결과 — 1098/1098 PASS (Playwright Chromium · 페이지 오류 0)

### v46 신규
| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| 가로 740×360 · 844×390 공부대전: 미디어쿼리 활성 · 스크롤 0(문서 높이=뷰포트·가로 넘침 0) · 판 280/310px · 64칸 전부 뷰포트(칸 35/38.75px) · 판 박스·머리글·문제 머리·난이도 칩·안내·버튼 3개 화면 안 · 왼쪽/오른쪽 기둥 겹침 0 · 터치 대상 정상 · 힌트 터치(별 1·문구) · 1.e4 터치 착수→AI 응수 · 실수 경고·무르기 권유 · 무르기 복원(4반수) · 체크메이트 복기 3줄(내부 스크롤도 0) · EN 전환 · 레슨 플레이 · 퍼즐 플레이(1/40) · 오류 0 / 세로 390×844: v45 값 그대로(판 340px·박스 y 180.9·머리글 y 58·안내 y 549.9·버튼 바닥 832) | 42/42 | `t_v46_landscape.py` · `results-v46-landscape.json` |
| 미니앱 사본: 공개본 🧪 0 / 미니 🧪 5 · v46 기능 포함 · verifyAll 212 · v46 표식 · 부팅 오류 0 · 미니 사본 740×360 공부대전(스크롤 0·판 280·64칸·안내/버튼 화면 안) | 17/17 | `smoke_mini_v46.py` · `results-mini-v46.json` |
| 라이브: 해시 일치(index `677c1e39b18d5b1b` · sw `14c3d9e19e3a0f2b`) · SW `cat-chess-v46` · 공개본 🧪 0 · 공유/초대/welcome gid · v44 gid 착수·지난 gid 무시·종료 패킷 · v45 허브 200·verifyAll 212·공부대전 힌트 · **v46 가로 740×360(판 280px·64칸·스크롤 0·힌트 터치)·844×390(판 310px)** · 일반 대전 가로 740×360 보존 · CC-07 | 32/32 | `verify_live_v46.py` · `results-live-v46.json` |

### 기존 회귀 (v39~v45 기능 보존 · 전부 PASS · v46 에 맞춰 바꾼 단언만 명시)
- `reg_v41reg_regress_v39.py` 97/97, `reg_v41reg_regress_v39b.py` 28/28 (H2 sw 문자열 `cat-chess-v46`), `reg_v41reg_regress_v40.py` 59/59, `reg_v41reg_t_cc04_landscape.py` 95/95, `reg_v41reg_t_cc07_flip.py` 20/20, `reg_v41reg_t_cc10_network.py` 15/15, `reg_v41reg_t_r39_01_tactics.py` 117/117, `r39_02_clock` 76/76, `r39_03_coach` 21/21, `r39_04_retry` 16/16, `r39_05_lock` 39/39, `reg_t_api_clock.py` 13/13, `reg_t_api_clock_client.py` 8/8, `reg_t_cc07_start.py` 60/60, `reg_t_r41_01_clock.py` 25/25, `reg_t_r41_02_seen.py` 20/20, `t_r42_01_timeout.py` 61/61, `t_r42_01_replay.py` 10/10, `t_r42_01_api.py` 20/20, `t_r42_01_api_client.py` 27/27, `t_r43_01_gid.py` 24/24, `t_r43_01_api.py` 11/11, `t_r43_02_pwa.py` 11/11 (v43→v46 버전 판별에 `__ccAcad.ver` 추가, 캐시 `cat-chess-v46`; 오프라인 해제 직후 첫 설치가 일시 네트워크 오류로 실패해 캐시를 버리는 환경 플레이크에 대비해 폴링 중 2회 `update()` 재요청 — 단언 동일), `t_r43_03_mate_order.py` 41/41, `t_r43_04_hud.py` 9/9, `t_r43_rule.py` 8/8, `verify_offline_v44.py` 9/9, `t_v45_acad.py` 38/38, `t_v45_study.py` 29/29, `smoke_boot.py` PASS.

## 한계 · 참고
- 헤드리스 환경에 오디오 장치가 없어 간헐 발생하는 `AudioContext … audio device/WebAudio renderer` 콘솔 메시지는 환경 오류로 보고 테스트에서 제외했다(앱 오류 아님 · 일반 페이지 오류 0).
- 가로 공부대전 판은 740×360 에서 280px(칸 35px)로 일반 대전 가로 모드와 같은 크기다. 세로·태블릿·PC 폭에서는 기존 크기(340px 등) 그대로.
- 실제 폰 2대 P2P 대전은 이 환경에서 확인 불가(v45와 동일).
- 공부대전 복기 카드는 3줄까지 내부 스크롤 없이 보이고, 더 길면 안내 상자 안에서만 스크롤된다(문서는 스크롤 0).
- 스크린샷 21장은 `shots/` (JPG 변환본 · 원본 PNG는 `work/cat-chess-v46/shots/`).
