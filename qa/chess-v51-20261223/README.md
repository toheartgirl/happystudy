# 고양이 체스 v51 — 배움 교실·명국 해설·공부대전 문제·해설·UI 고도화 · 검증 (2026-12-23)

- 대상: `cat-chess/index.html` **783,830 bytes** · sha256 `bf7814e81936d29e8b1c1953478dc48c9b926b86d263f34215dd4d1ef6bcd7f5`, `cat-chess/sw.js` **8,563 bytes** · 캐시 `cat-chess-v51` · sha256 `dc51fa8e5912f37e70982a7a5ad450f694fe11bbdd30bea689cdc4f436adb348`
- happystudy `main` 코드 커밋: `cba38cd` (`cba38cde38d59896857e5640fbb4afca43eec260`) · 작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>` · QA 기록 커밋: 이 폴더를 넣은 커밋
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — **783,830 bytes** sha256 `bf7814e8…` · sw.js **8,563 bytes** sha256 `dc51fa8e…` (라이브 = 로컬 바이트 일치, `verify_live_v51.py` L5·L6)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-app update` → `ok: true, code: updated`. `mini-app pull` md5 `373d3bcbf3414a3d781f23aa4a3f7646` = `mini-apps/cat-chess/index.html` (795,302 bytes · 공개본 + 🧪 5 · 공개본 🧪 0 유지). `app.py` md5 `ce6eab6a6ef067b2763837c17b421cec` 변경 없음(저장값 보존).
- 변경 전 백업: `work/backup/20261223-cat-chess-v51/` (v50 `cat-chess/index.html` 771,772 bytes sha256 `a3308ef7…` · `sw.js` 8,215 bytes `7a723d16…` · `cat-chess-mini/` index.html md5 `abc4fe1e…`)
- QA 결과 파일 45개 합계 **1,489/1,489 PASS** — 로컬 1,423건(v51 신규·검산 92건 + 기존 회귀 1,331건) + 라이브 66건 (`verify_live_v51` 47 + `verify_live_fixes_v51` 10 + `verify_live_v51b` 9) + `smoke_boot.py` PASS. python-chess 1.11.2.

## 무엇을 감사했고 무엇을 고쳤나

### 1) 문제·해설 데이터 전수 감사 (python-chess 1.11.2 · `verify_v51_data.py` 14/14)
| 구분 | 전수 결과 | v51 개선 |
|---|---|---|
| 레슨 12단계 **55스텝** | FEN 합법·백 차례·목표 합법 수 존재 55/55 | 오답 시 목표별 **핵심 한 줄 원리**(⭐별 칸·⭕테두리·🏰캐슬링·👑승급·🎯메이트), 정답 시 「💡 기억할 점」 라벨 |
| 전술 퍼즐 **200** | 정답 합법수·SAN 일치·goalOk 200/200 (mate1 40·mate2 21·win 139), 2수 메이트는 모든 흑 응수 뒤 1수 메이트 존재 | 아래 표의 조사·SAN·힌트·중복 교체 + **갈래별 핵심 원리 5종**(`prins`) |
| 명국 따라 두기 **5선 74반수** | 합법수·SAN 일치 74/74, 해설/핵심 과제 쌍언어 완비 | 부제에 「명국 5선」 표기, 화면 문구는 v50 검산 유지 |
| 공부대전 냥코치 문장 | `pieceName()` 이 언어에 따라 바뀌어 ko 문장에 영어 이름이 섞이거나 조사가 틀리던 곳(예: "나이트이 지켜지지") | `pieceNameKo`/`pieceNameEn` 분리 + `josa()` 적용(아차·공짜·포크·핀·스큐어·스큐어 경고 등 12곳) |

**발견 → 수정**
| # | 위치 | 발견 | 수정 |
|---|---|---|---|
| 1 | 조사 오류 **19곳** | P228·P232 `나이트을`, P313–316·P321–322·P337 `퀸를`, P323–324·P329–331·P335–336 `룩를`, P424·P440 제목 `폰와 룩`, P302 `king을` | `나이트를`·`퀸을`·`룩을`·`폰과 룩`·`킹을` 로 정정 (`verify_v51_data` A10) |
| 2 | **P302** | P209(`비숍의 긴 대각선 포크`, cat1 lv3)와 **FEN·정답이 똑같은 중복 문제**(cat2 `스큐어: 킹 뒤의 퀸`) | 새 비숍 스큐어 `7q/8/8/8/3k4/8/8/2B3K1 w` → **1.Bb2+ 유일해**(pzlib `alts=1`·goalOk, d4 킹 체크 → h8 퀸 스큐어). 200문제 FEN+sol 중복 0 |
| 3 | **P120** why | `Qa4xe8#!` (SAN 표기 오류) | `Qxe8#!` (whyEn 도) |
| 4 | **P221** 힌트 | 정답은 `dxe5`(e5 폰을 잡으며 포크)인데 힌트가 "폰을 한 칸 밀면" | "d4 폰으로 e5의 폰을 잡으면 두 나이트가 한꺼번에 걸려요." (+EN) |
| 5 | 퍼즐 오답 화면 | 틀리면 "좋은 수지만 정답은 아니에요" 한 줄뿐, **왜 그 답인지 원리**가 없음 | 갈래별 **📐 핵심 원리 한 줄** 표시(체크메이트 3박자 / 포크 / 핀·스큐어 / 디스커버드·더블 체크 / 수비수 제거·2수 메이트), 정답 화면은 「왜 이 수가 정답일까요?」 라벨+왜Ko |

> 참고로 승리형 레거시 10문제(P308·P311·P403·P407·P408·P409·P501–P504)는 앱의 `goalWin` 기준으로 대안 승리수도 함께 성립합니다(정답 `sol` 처리·유일성은 v45 신규 140문제 기준으로 검증됨). 데이터 변경 없이 기록만 남겨 둡니다.

### 2) UI 디테일 (교실 범위 `main.acad` — 다른 화면 영향 없음)
- **대비 4.5:1+**: 교실 안 `--ink-3` `#8B8CAA`(2.97~3.27:1) → **`#5F6184`**(5.28~5.58:1, 다크 `#A6A8CE`). 정답 제목 `#178A55` → **`#0F7A49`**(4.84:1, 다크 `#7CC79E`), 오답 제목 `#C23B52` → **`#B02A42`**(5.55:1, 다크 `#FF9BB0`).
- **타이포 위계**: 머리글 21px · 부제 11.5px · 안내 카드 본문 13px/제목 14.5px · 버튼 12.5px · 목록 12.5px · 단계수 11px. 안내 카드는 `제목 → 「왜/기억할 점」 라벨 → 본문 → 힌트 줄 → 핵심 원리 박스` 순서.
- **터치 영역 44px+**: 뒤로가기(28→44)·언어(28→44)·플레이 뒤로(36→44)·조작 버튼(39→48)·난이도 칩·상황별 연습 칩(30→44)·탭(52)·목록 행(46+). 가로 740×360 조작부는 44px, 머리글 보조 버튼 40px.
- **작은 폰·가로 한 화면**: 세로 320×568에서 안내 카드가 길어지면 `fitBoard` 가 판을 조금 줄여(최소 170px) 문서 스크롤 0(퍼즐 오답·정답·레슨·공부대전·명국 모두). 가로 740×360 은 오른쪽 기둥 `clamp(200px,42vw,330px)` 로 넓혀 복기 3줄이 내부 스크롤 없이 보이게 하고, 복기 중에는 난이도 칩을 숨김(`:has(.studyreview)`).
- **허브 부제**: `기초 레슨 12 · 전술 퍼즐 200 · 명국 5선` (320 이하에서는 `레슨 12 · 퍼즐 200 · 명국 5선`).
- `__ccAcad.ver='v51'`, `sw.js CACHE='cat-chess-v51'` · 공개본 🧪 0 · 「먼지」 0 유지. **CC-11 5회 무승부 정책 변경 없음.**

## 검증 결과 — 1,489/1,489 PASS (Playwright Chromium · 페이지 오류 0)

### v51 신규 (로컬 92건)
| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| python-chess 전수 + 데이터 감사(레슨 55·퍼즐 200·명국 74반수·P302/조사/prins) | 14/14 | `verify_v51_data.py` · `results-v51-data.json` |
| 화면 검증: 대비·타이포·터치 44px+·핵심 원리·왜 라벨·P302/P120/P221 화면·EN 한글 0·320/740 한 화면·먼지 0·콘솔 오류 0, 스크린샷 18종 | 53/53 | `t_v51_ui.py` · `results-v51-ui.json` |
| 미니앱 사본 스모크(v51 표식·verifyAll·명국·PGN·가로) | 25/25 | `smoke_mini_v51.py` · `results-mini-v51.json` |

### 라이브 66건
| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| 라이브 해시·SW·v39~v51 기능 보존·UI 흐름(복사·공유·가로 등) | 47/47 | `verify_live_v51.py` · `results-live-v51.json` |
| 라이브 v50 해설 수정 7건 화면 문구 | 10/10 | `verify_live_fixes_v51.py` · `results-live-fixes-v51.json` |
| 라이브 v51 전용: ver v51·verifyAll·부제·`--ink-3` 대비·P201 오답 핵심 원리·정답 왜 라벨·P302 Bb2+·먼지 0·오류 0 | 9/9 | `verify_live_v51b.py` · `results-live-v51b.json` |

### 기존 회귀 보존 (1,331건 · 38파일 · 전부 PASS)
- v45-acad 38/38(D2는 v51 변경 21문제만 허용하도록 갱신) · v45-study 29/29 · v48-coach 20 · scen 18 · hint-kb 23 · v46-landscape 42/42(P2 v51 좌표로 갱신) · v47-friendbar 118
- v39 97 · v39b 28 · v40 59 · cc04 95 · cc07 20 · cc10 15 · r39-01 117 · r39-02 76 · r39-03 21 · r39-04 16 · r39-05 39
- api-clock 13 · api-clock-client 8 · cc07-start 60 · r41-01 25 · r41-02 20 · r42 api 20 · client 27 · replay 10 · timeout 61
- r43 api 11 · gid 24 · pwa 11 · mate-order 41 · hud 9 · rule 8 · offline 9 · v51-master 55 · v51-pgn 18 · v51-fixes(v50 문구 화면) 30
- `smoke_boot.py` PASS

### 참고
- v50 QA 스크립트를 복사해 경로·버전 문자열만 갱신(`chess-v51-20261223`, `cat-chess-v51`, `v50→v51`, `verify_live_fixes_v51`·`smoke_mini_v51`). `t_v45_acad` D2·`t_v46_landscape` P2 두 단언은 v51 의도된 변경(데이터 21건·타이포/44px)을 반영해 갱신했습니다.
- 샌드박스 스레드 한도로 `Target crashed`/`Page.goto Timeout` 이 간헐 발생해 스크립트별 재시도(최대 4회, `run_regress.py`)로 통과한 실행만 기록했습니다.
- 실제 폰 2대 P2P·실물 기기 낭독기는 이 환경에서 미검증 그대로입니다.

## 스크린샷 (`shots/`)
- 390×844: `v51-01-hub-390.png`(부제·44px) · `v51-02-lesson-fail-390.png`(레슨 핵심 원리) · `v51-03-lesson-good-390.png`(기억할 점) · `v51-04-catlist-390.png` · `v51-05-puzzle-fail-390.png`(📐 핵심 원리) · `v51-06-puzzle-hint2-390.png` · `v51-07-puzzle-solved-390.png`(왜 이 수가 정답일까요?) · `v51-08-P302-solved-390.png`(새 P302 Bb2+) · `v51-09-masterlist-390.png` · `v51-10-master-390.png` · `v51-11-study-390.png` · `v51-12-hub-en-390.png` · `v51-13-puzzle-fail-en-390.png`
- 320×568: `v51-14-hub-320.png` · `v51-15-puzzle-fail-320.png` · `v51-16-puzzle-solved-320.png` · `v51-17-study-320.png` · `v51-18-master-320.png`
- 740×360: `v51-14-hub-740.png` · `v51-15-puzzle-fail-740.png` · `v51-16-puzzle-solved-740.png` · `v51-17-study-740.png` · `v51-18-master-740.png`
- 라이브: `live-v51b-01-principle.png` · `live-v51b-02-solved.png` · `live-v51b-03-P302.png` · `live-01-v51-opera-04.png` · `live-02-v51-saavedra-11.png` · `live-14-v51-master-key.png` · `live-15-v51-master-solved.png` · `live-16-v51-pgn-copied.png`
