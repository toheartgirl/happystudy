# 고양이 체스 v50 — 이슈 #4 Codex v49 재검수 해설 수정 (R49-01~05 + 동종 오류 2건) · 검증 (2026-12-22)

- 대상: `cat-chess/index.html` (771,772 bytes · sha256 `a3308ef71ed3e96c2ec4641c7945a4f3fc94f12a51165b6bf21cae11cfe619f9`), `cat-chess/sw.js` (8,215 bytes · 캐시 `cat-chess-v50` · sha256 `7a723d163f36acd427561b53a57094c9c004a7c658ed3b19ae6f0d40ec3497a9`)
- happystudy `main` 코드 커밋: `5137764` (`51377648bd8f96025f1ec508dfc612b719ba4ae7`) · 작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>` · QA 기록 커밋: 이 폴더를 넣은 커밋
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — **771,772 bytes** sha256 `a3308ef7…` · sw.js **8,215 bytes** sha256 `7a723d16…` (라이브 = 로컬 바이트 일치, `verify_live_v50.py` L5·L6 · `results-live-v50.json` HASH)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-apps/cat-chess/index.html` = 공개본 + 🧪 5건 (md5 `abc4fe1edf536b7473291834171e147d` · 783,244 bytes · sha256 `6933d869…`), `app.py` md5 `ce6eab6a6ef067b2763837c17b421cec` (변경 없음). 공개본 🧪 0 / 미니앱 🧪 5. `mini-app update` 결과 `ok: true, code: updated` · 저장 바이트 대조 확인.
- 변경 전 백업: `work/backup/20261222-cat-chess-v50/` (v49 `cat-chess/` 771,136 bytes sha256 `85327f29…` · `cat-chess-mini/` index.html 782,608 bytes md5 `6a00a306…`)
- QA 결과 파일 41개 합계 **1440/1440 PASS** (로컬 39파일 1383건: 회귀 보존 1301건 + v50 검산 27 + 화면 수정 30 + 미니앱 스모크 25 · 라이브 2파일 57건 = `verify_live_v50` 47 + 라이브 수정 10) + `smoke_boot.py` PASS

## 무엇이 바뀌었나 — 이슈 #4 Codex v49 재검수(`issuecomment-7946050128`) 지적 5건 (전부 `python-chess` 1.11.2 검산)

배움 교실 → 🏆 명국 따라 두기 → 오페라 게임(M01)·사베드라(M05) 해설. 앱 데이터는 `#ccAcadData` JSON `masters[]` 의 `ko`/`en` 쌍.

| ID | 위치 | 수정 전 | 수정 후 | python-chess 근거 (FEN·합법 수) |
|---|---|---|---|---|
| R49-01 P2 | 오페라 4/33 `2...d6` | d6은 … e5 폰은 지키지만 **c8 비숍**의 길을 막아요. | d6은 … e5 폰은 지키지만 **f8 비숍**의 길을 막아요. **c8 비숍의 길은 열려 있어 3...Bg4로 나올 수 있어요.** | `rnbqkbnr/ppp2ppp/3p4/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 3` — f8 비숍 대각선은 e7 에서 막힘(d6 폰), c8 비숍 대각선 d7·e6·f5·g4·h3 열림. 3.d4 뒤 `c8g4`=Bg4 합법(실제 6수). |
| R49-02 P3 | 오페라 12/33 `6...Nf6` | 흑 나이트가 **f7을 지키러** 와요. | 흑 나이트가 f6로 와서 **f3 퀸이 f7을 노리는 길을 막아요. 그래서 f7을 간접적으로 지켜요.** | `rn1qkb1r/ppp2ppp/5n2/4p3/2B1P3/5Q2/PPP2PPP/RNB1K2R w KQkq - 2 7` — f7 공격자는 c4 비숍뿐(f3 퀸은 f6 나이트가 막음). f6 나이트를 빼면 f3 퀸이 공격자에 추가. f7 수비자는 킹 e8 하나. |
| R49-03 P3 | 오페라 25/33 `13.Rxd7` | 룩으로 d7의 나이트를 잡아요! **흑 룩은 반드시 되잡아야 해요.** | 룩으로 d7의 나이트를 잡아요! **흑은 룩뿐 아니라 퀸이나 나이트로도 d7을 되잡을 수 있어요. 실전에서는 룩으로 되잡았어요.** | `3rkb1r/p2Rqppp/5n2/1B2p1B1/4P3/1Q6/PPP2PPP/2K4R b k - 0 13` — d7 합법 캡처 3개: `Rxd7`(d8 룩) · `Qxd7`(e7 퀸) · `Nxd7`(f6 나이트, 합법이나 g5 비숍 핀으로 퀸을 내줌). 실전 26수는 `Rxd7`. |
| R49-04 P2 | 오페라 28/33 `14...Qe6` | 흑 퀸이 e6로 와서 **d줄을 막아요.** | 흑 퀸이 e6로 와서 **d7 룩을 대각선으로 지켜요.** | `4kb1r/p2r1ppp/4qn2/1B2p1B1/4P3/1Q6/PPP2PPP/2KR4 w k - 2 15` — d파일은 d1 룩·d7 룩뿐(e6 아님). d7 수비자 e6·f6·e8, e6 퀸이 대각선으로 d7 룩 수비. |
| R49-05 P3 | 사베드라 11/13 `6.c8=R` | … 퀸이었다면 **...Rc4+로 스테일메이트가 됐어요.** 이제 Ra8#을 노려요! | … **퀸으로 승급하면 흑이 ...Rc4+!로 체크하고, 7.Qxc4로 받는 순간 스테일메이트(무승부)가 돼요.** 이제 Ra8#을 노려요! | `8/2P5/8/8/3r4/8/2K5/k7 w - - 9 6` — 6.c8=Q? `d4c4`=Rc4+ 체크 → 7.Qxc4(`c8c4`) 뒤 `8/8/8/8/2Q5/8/2K5/k7 b - - 0 7` 체크 아님·스테일메이트. 6.c8=R 뒤 6...Ra4 7.Kb3 후 위협 Rc1# 확인. |

### 같은 종류의 해설 오류 2건 추가 보정 (공개 전수 점검에서 발견)
| 위치 | 수정 전 | 수정 후 | 근거 |
|---|---|---|---|
| M02 4수 체크메이트 함정 6/7 `3...Nf6` | 흑이 나이트를 꺼내 **f7을 지키려 해요.** 하지만 수비수는 하나뿐! | 흑이 나이트를 꺼내 **h5의 퀸을 공격하지만, f7은 지켜지지 않아요.** f7을 지키는 말은 킹 하나뿐! | f6 나이트 공격 칸에 h5(퀸) 있음·f7 없음. f7 수비자 e8(킹) 하나. 3...Nf6 는 퀸을 공격하지만 f7 을 버리는 실수(4.Qxf7#). |
| M04 레갈의 함정 7/13 `4.Nc3` | **모피는** 나이트를 하나 더 전개해요. | **레갈은** 나이트를 하나 더 전개해요. | 1750년 레갈(Légal)의 함정 — 오페라 게임 해설에서 옮겨온 이름 혼동. M01 밖 '모피' 오용 0. |

### 보존·버전
- 수순·SAN·핵심 수·힌트·퀘스트·완주 저장(`catchess_master_v1`)·기보(PGN) 복사·레슨/퍼즐 진행(`catchess_academy_v1` 212) 변경 없음. `#ccAcadData`의 명국 74반수 전부 그대로.
- `__ccAcad.ver='v50'`, `sw.js CACHE='cat-chess-v50'`(+ 헤더 주석에 v50 수정 요약). 공개본 🧪 0 유지.
- 화면 문구가 바뀐 7개 수는 영문 해설도 함께 수정(EN 모드 한글 0자 검증).

## 검증 결과 — 1440/1440 PASS (Playwright Chromium · 페이지 오류 0)

### v50 검산·화면 (57건 로컬 + 10건 라이브)
| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| python-chess 검산: 명국 5선 74반수 합법수·SAN 일치 · R49-01~05 각 FEN·합법 수·공격선·해설 문구 · 추가 2건 · 옛 오류 문구 0 | 27/27 | `verify_masters_v50.py` · `results-v50-verify.json` |
| 브라우저 화면: 오페라 4/33 · 12/33 · 25/33 · 28/33 · 사베드라 11/13(룩 정답, 퀸 오답 풀이 유지) · M02 6/7 · M04 7/13 KO 문구, EN 문구 한글 0자, '먼지' 0, 콘솔 오류 0, 캡처 7장 | 30/30 | `t_v50_fixes.py` · `results-v50-fixes.json` |
| 라이브 수정 화면: 배포본에서 7개 수정 화면 문구·먼지 0·콘솔 오류 0·캡처 2장 | 10/10 | `verify_live_fixes_v50.py` · `results-live-fixes-v50.json` |
| 라이브 기본(v49 스위트 v50 갱신): 해시 일치 · SW `cat-chess-v50` · ver v50 · 명국 5선·M03 3...g6!·PGN 복사·v39~v49 보존 | 47/47 | `verify_live_v50.py` · `results-live-v50.json` |
| 미니앱 사본 스모크: v50 표식·🧪 5 유지·verifyMasters 5/5·M02 완주·PGN·가로 740×360·v47 2열 그리드·공개본 🧪 0 | 25/25 | `smoke_mini_v50.py` · `results-mini-v50.json` |

### 기존 회귀 스위트 보존 (1301건 · 36파일 · 전부 PASS)
- v50 master 55/55 · v50 pgn 18/18 · v48 61/61 (coach 20 · scen 18 · hint_kb 23) · v45 67/67 (acad 38 · study 29) · v46 42/42 · v47 118/118
- v39 97/97 · v39b 28/28 · v40 59/59 · CC-04 가로 95/95 · CC-07 20/20 · CC-10 15/15 · R39-01 117/117 · R39-02 76/76 · R39-03 21/21 · R39-04 16/16 · R39-05 39/39
- R41-01 25/25 · R41-02 20/20 · CC-07 시작 60/60 · api clock 13/13 · api clock client 8/8
- R42-01 61/61 · 재생 10/10 · api 20/20 · api client 27/27 · R43-01 gid 24/24 · api 11/11 · R43-02 PWA 11/11 · R43-03 41/41 · R43-04 9/9 · 판정 원칙 8/8 · 오프라인 9/9 · `smoke_boot.py` PASS

### 참고 (v49 QA 폴더에서 손본 것)
- v49 QA 스크립트를 복사하며 경로(`chess-v50-20261222`, `work/cat-chess-v50`)·버전 문자열(`v49 → v50`, `cat-chess-v50`)만 갱신(포트·테스트 데이터는 그대로). `t_v49_master/pgn`→`t_v50_*`, `verify_live_v49`→`verify_live_v50`, `smoke_mini_v49`→`smoke_mini_v50` 로 이름 변경.
- 샌드박스 스레드 한도로 `Target crashed` / `can't start new thread` / `Page.goto Timeout` 이 간헐 발생해(호스트 부하) 스크립트별 재시도(최대 4회, `run_regress.py`)로 통과한 실행 결과만 기록. `reg_v41reg_regress_v40`·`cc10` 의 첫 실행에서 나온 `AudioContext encountered an error from the audio device or the WebAudio renderer` 콘솔 메시지는 헤드리스 오디오 장치 부재 환경 오류로, 재실행에서 59/59·15/15 로 통과한 결과를 기록했다(v49 README 와 동일한 기준).

## 스크린샷 (`shots/`)
- `v50-01-opera-04.jpg` — 오페라 4/33 (f8 비숍·c8 열림·3...Bg4)
- `v50-02-opera-12.jpg` — 오페라 12/33 (f6 나이트가 f3 퀸 경로 차단 → 간접 방어)
- `v50-03-opera-25.jpg` — 오페라 25/33 (룩·퀸·나이트 d7 되잡기)
- `v50-04-opera-28.jpg` — 오페라 28/33 (e6 퀸의 d7 룩 대각선 수비)
- `v50-05-saavedra-11.jpg` — 사베드라 11/13 룩 정답 (…Rc4+! → 7.Qxc4 순간 스테일메이트)
- `v50-06-m02-06.jpg` — 4수 함정 6/7 (3...Nf6 — h5 퀸 공격일 뿐)
- `v50-07-en-saavedra-11.jpg` — EN 모드 사베드라 11/13
- `live-01-v50-opera-04.jpg`, `live-02-v50-saavedra-11.jpg` — 라이브 배포본 확인 화면
