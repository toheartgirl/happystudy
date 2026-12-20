# 고양이 체스 v44 — 이슈 #4 Codex v43 재검수 R43-01~04 수정 (2026-12-21)

- 대상: `cat-chess/index.html` (548,481 bytes · sha256 `a396e859f72d20ba3eb8dd5e570b6d8badea6ebafef998fff3d919c32c5f428a`), `cat-chess/sw.js` (6,513 bytes · 캐시 `cat-chess-v44` · sha256 `ac6489af00a4b4af81139fd61f33216a34d168a060392d9342fcde796efa6a03`)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-apps/cat-chess/index.html` = 공개본 + 🧪 블록 5개 (md5 `bb31605eb3aa7679cbcef2fdad556cd7`, `mini-app pull` 재확인 일치), `app.py` (md5 `ce6eab6a6ef067b2763837c17b421cec`, gid·gen 서버 판 추가). `mini-app update` 완료(페이지 + 31파일 + `app.py`), 공개본 🧪 0 / 미니앱 🧪 5.
- happystudy `main` 코드 커밋: `fcbdf5f5c6a35cc2d5a54e652f865e98fe7585d4` (작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`)
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — index.html SHA-256 = 로컬 `a396e859f72d20ba…`, sw.js SHA-256 = 로컬 `ac6489af00a4b4af…`
- 변경 전 백업: `work/backup/20261221-chess-v44/` (v43 `cat-chess/` 및 `mini-apps/cat-chess/`)

## 판정 정책 (확정) — 만료 뒤 늦은 수 vs 더 이른 종료 시각

| 경로 | 최종 판정 주체 | 유효 착수 시각 기준 | 늦은 수 처리 |
|---|---|---|---|
| **peer (GitHub Pages P2P)** | 방장 기기 시계 기준 공유 스냅샷(`NET.snap {tm, ply, w, b, t0}`)이 만료를 가리키는 시점. 만료를 먼저 확정한 쪽의 **종료 패킷**(확정 `ply`·확정 수순 `moves`·양쪽 잔여 시간 `snap(fz)`·확정 시각 `tf`)이 최종 판 | **수신 측이 만료를 확정하기 전에 도착한 수는 유효**(양쪽 보드 반영, 대국 계속), 확정 뒤 도착한 수는 거절 | 거절. 보낸 쪽도 종료 패킷의 확정 판으로 보드·기보·시계를 되돌리고 같은 결과로 종료 |
| **api (피클 미니앱 `app.py`)** | 서버 (Flask) | **서버가 `api/room/move` 를 받은 시각**(서버 시계). 이 시점에 차례 쪽 잔여가 0 이하이면 거절 | 서버가 착수를 받지 않고 시간패 확정(`status over`, `result timeout`, 확정 `moves`·`clk` 고정). 클라이언트는 로컬에 먼저 반영한 수를 서버 `moves` 로 되돌리고 서버 확정으로 종료 |

**판정 원칙 (코드 `netBuildFinish`·`netReceiveFinish` 주석과 동일):**
1. 이미 종료가 확정된 판에서, 판을 계속하는 늦은 수(체크메이트 등 판을 끝내지 않는 수)는 보드에 적용하지 않는다 — 기존 시간패가 최종이다.
2. 이미 끝난 판에 다른 종료 패킷이 도착하면 **확정 시각 `tf`(방장 기준 시계)가 더 이른 종료가 우선**한다. `tf` 가 같으면 방장의 확정 판을 따른다.
3. 따라서 만료 뒤 도착한 수가 **판을 끝내는 수(체크메이트)** 이고 그 종료 패킷의 `tf` 가 만료 확정 시각보다 이르면(수 자체가 만료 전에 둔 것) 더 이른 그 종료(메이트)가 채택된다.
   - 재현 검증 `t_r43_rule.py` (8/8): f3 e5 g4 뒤 흑 잔여 약 1.1초에서 흑 Qh4# 착수·종료 패킷을 4.2초 보류 → 방장이 흑 시간패(백 승)를 먼저 확정 → 4.2초 뒤 도착한 Qh4# 종료 패킷의 `tf` 가 더 이르므로 양쪽 모두 **흑 승(메이트)·4반수·퀸 h4·잔여 시간 Δ≤0.001** 로 수렴.
   - 만료 뒤 도착한 판을 잇는 수(늦은 e4/e5)는 거절되어 시간패가 최종 (`t_r42_01_timeout.py` A·B).
4. api 경로는 서버가 최종 판정자이며, `gid` 가 현재 판과 다른 늦은 수·종료 신고는 서버가 `stale_game` 으로 버린다.

## 결과 요약 — 977/977 PASS (Playwright Chromium · 페이지 오류 0)

| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| **R43-01 판 식별자(gid)** — 무착수 시간패 뒤 손님 종료 패킷 보류→방장 새 게임→이전 종료 패킷(새 판 즉시 종료 안 됨·새 판 e4 정상 반영)·지난 판 흑 e5 보류→기권·새 게임→늦은 e5 무시·손님 새 게임 요청(rematchReq)·현재 판 중복 수/지난 gid 수/차례·반수 불일치 수/지난 gid 종료 패킷 무시·정상 e5 반영 | 24/24 | `t_r43_01_gid.py` · `results-r43-01.json` |
| **R43-01 api 단위 (app.py)** — 방 gid·gen 공유, 다른 gid 수 `stale_game` 거절, 다른 gid 종료 신고 무시, 재대국 새 gid·gen+1, 지난 gid 늦은 수·종료 무시, 현재 gid 수락, ply 불일치 거절, gid 없는 옛 형식 하위 호환 | 11/11 | `t_r43_01_api.py` · `results-r43-01-api.json` |
| **R43-02 PWA 503 격리** — v43 설치(34) → 루트·index.html 503(각 1회 이상) 중 업데이트: 새 워커 설치 실패·구 캐시 34 유지·오프라인 OK → 503 해제: v44 34·필수 HTML 확인 후 구 캐시 삭제·오프라인 OK → 활성 캐시 HTML 두 키 삭제(32) → 온라인 재진입 보충(34) → 오프라인 OK | 11/11 | `t_r43_02_pwa.py` · `results-r43-02.json` |
| **R43-03 체크메이트 종료 순서** — 손님→방장 hello 0ms/600ms/1,800ms 지연(실제 시계 1,800ms 실험 포함)에서 f3 e5 g4 Qh4#: 양쪽 흑 승·퀸 h4·4반수·모든 종료 패킷 ply 4·4수(마지막 d8→h4)·방장 백 시계 흘러내림 없음(착수 전=종료 후)·양쪽 잔여 시간 Δ0.000·종료 1.6초 뒤에도 정지·복기(이 판 계속 보기)에서도 h4/4반수 일치 | 41/41 | `t_r43_03_mate_order.py` · `results-r43-03.json` |
| **R43-04 복기 HUD** — 시간패 후 '이 판 계속 보기': 양쪽 HUD `시간 초과로 끝났어요 / 복기 중이에요 · 기물은 움직이지 않아요`(차례 안내 없음), e2→e4 탭 차단·보드 그대로, 영어 전환 안내 | 9/9 | `t_r43_04_hud.py` · `results-r43-04.json` |
| **판정 원칙 (늦은 메이트 vs 이른 종료 시각)** — 위 정책 3번 재현 | 8/8 | `t_r43_rule.py` · `results-r43-rule.json` |
| **R42-01 peer 회귀** (백/흑 4.2초 지연·150ms 지연·무착수 만료·기권 수렴·종료 패킷 지연 순서·재대국·계속 보기) | 61/61 | `t_r42_01_timeout.py` · `results-r42-01.json` |
| R42-01 확정 수순 재생 (캐슬링·앙파상·승격·불법·빈 수순 등) | 10/10 | `t_r42_01_replay.py` · `results-r42-01-replay.json` |
| R42-01 api 서버 단위 | 20/20 | `t_r42_01_api.py` · `results-r42-01-api.json` |
| R42-01 api 브라우저(실제 app.py) | 27/27 | `t_r42_01_api_client.py` · `results-r42-01-api-client.json` |
| v42 회귀 — R41-01 친구 대전 시계 스냅샷 재동기화 | 25/25 | `reg_t_r41_01_clock.py` · `results-r41-01.json` |
| v42 회귀 — CC-07 시작 전 판 뒤집기 4조합 | 60/60 | `reg_t_cc07_start.py` · `results-cc07-start.json` |
| v42 회귀 — R41-02 AI 리포트 시각(ms) | 20/20 | `reg_t_r41_02_seen.py` · `results-r41-02.json` |
| v42 회귀 — api 시계 스냅샷 단위 | 13/13 | `reg_t_api_clock.py` · `results-api-clock.json` |
| v42 회귀 — api 경로 브라우저 | 8/8 | `reg_t_api_clock_client.py` · `results-api-clock-client.json` |
| v41 회귀 — R39-02 친구 대전 시계 | 76/76 | `reg_v41reg_t_r39_02_clock.py` · `results-r39-02.json` |
| v41 회귀 — CC-07 저장 판 방향 | 20/20 | `reg_v41reg_t_cc07_flip.py` · `results-cc07.json` |
| v41 회귀 — R39-03 스승님 리포트 중복 집계 | 21/21 | `reg_v41reg_t_r39_03_coach.py` · `results-r39-03.json` |
| v41 회귀 — CC-10/12 정적 배포 api/ping 0 · 실패 안내 | 15/15 | `reg_v41reg_t_cc10_network.py` · `results-cc10.json` |
| v41 회귀 — R39-04 배움 교실 지연 응수 | 16/16 | `reg_v41reg_t_r39_04_retry.py` · `results-r39-04.json` |
| v41 회귀 — R39-05 해금 안내 | 39/39 | `reg_v41reg_t_r39_05_lock.py` · `results-r39-05.json` |
| v41 회귀 — R39-01 2수 메이트 해설 | 117/117 | `reg_v41reg_t_r39_01_tactics.py` · `results-r39-01.json` |
| v41 회귀 — CC-04 가로 화면 기권 버튼 | 95/95 | `reg_v41reg_t_cc04_landscape.py` · `results-cc04.json` |
| v40 회귀 (📤 공유 · `?room=` 초대 링크) | 59/59 | `reg_v41reg_regress_v40.py` · `results-regress-v40.json` |
| v39 회귀 (배움 교실·스승님 분석 등) | 97/97 | `reg_v41reg_regress_v39.py` · `results-regress-v39.json` |
| v39 회귀 (해금 잠금·레이아웃·위생 — SW v44 확인 포함) | 28/28 | `reg_v41reg_regress_v39b.py` · `results-regress-v39b.json` |
| 오프라인 (SW `cat-chess-v44` 캐시 34) | 9/9 | `verify_offline_v44.py` · `results-offline-v44.json` |
| 미니앱 스모크 (공개본 🧪 0 + 🧪 5 · v44 함수·진단값 · 부팅 오류 0) | 12/12 | `smoke_mini_v44.py` · `results-mini-v44.json` |
| 라이브 (해시 일치 · api 0건 · 공유·초대·welcome gid · v44 gid 착수/지난 gid 종료 무시/같은 gid 종료 패킷 수신 → 확정 판 · 가로 · CC-07) | 25/25 | `verify_live_v44.py` · `results-live-v44.json` |

합계 **977/977 PASS** (결과 JSON 29개). 스크린샷 JPG 24장은 `shots/` (원본 PNG는 `work/cat-chess-v44/shots/`).

## 수정 내용

### peer (P2P) — `work/happystudy/cat-chess/index.html`
1. **R43-03 종료 순서** — `commitMove(mv, fromNet, netMsg)`(L5906): 친구 대전에서 상대 수를 받으면 `statusOf`(메이트 판정)·`endGame` 보다 먼저 `NET.movesApplied++`·`NET.moves.push`·착수 스냅샷 `netSnapApply(msg.snap)` 을 반영한다. v43 은 `peerOnData` move(L6874)가 `commitMove(mv,true)` 뒤에 `NET.moves` 를 쌓아, 방장이 3반수 종료 패킷을 먼저 보냈다. 이제 양쪽 종료 패킷 모두 확정 ply 4·4수 수순을 싣는다.
   - `tickClock`(L4248): `if (over){ renderClocks(); return; }` — 종료 뒤 시계가 더 흐르지 않는다(v43 은 늦게 도착한 비고정 스냅샷이 종료 스냅샷을 덮어 백 시계가 171.177→164.115 로 줄었다).
2. **R43-01 판 식별자** — `NET.gid`·`NET.gen`(L4164~4168), `netNewGid()`(L6658). 방장이 `welcome`(L6860 부근 hostBegin)·`rematch`(hostRematch L7293)마다 새 gid 를 만들어 양쪽이 공유한다. `move` 패킷에 `gid`·`by`(둔 쪽)·`ply` 를 함께 싣고(netSendMove L7372), `peerOnData` move(L6874)는 `gid` 불일치 · `ply !== NET.movesApplied` · `by !== st.turn` · 비합법 수를 적용 전에 버린다. `finish` 패킷(netBuildFinish L6504)에 `gid` 를 싣고 `netReceiveFinish`(L6514)는 gid 가 다르면 버린다. `netLeave`(L7227)에서 초기화.
3. **R43-04 복기 HUD** — `renderHud`(L5725): `over` 일 때 차례 안내보다 먼저 종료 사유(`시간 초과로 끝났어요`/`체크메이트로 끝났어요`/`기권으로 끝났어요`/`친구가 나가서 끝났어요`)와 `복기 중이에요 · 기물은 움직이지 않아요` 를 표시한다. 영어 `Time out — game over` / `Review mode · pieces cannot move now`.
4. **api 경로 동기화** — `applyRoom`(L7439)에 `gen` 이 작은 지난 판 응답 폐기·새 판 gid 채택, applyRoom/rebuildFromRoom 의 수 적용은 `commitMove(mv,true,{snap:null})` 로 통일. `netCreate`·`netJoin` 이 방의 `gid`·`gen` 을 받고, `api/room/move`·`api/room/finish` 에 `gid` 를 싣는다. `__diag()` 에 `netGid`·`netGen` 추가.

### PWA — `work/happystudy/cat-chess/sw.js` (캐시 `cat-chess-v44`)
5. **R43-02** — `ESSENTIAL = [BASE, BASE+'index.html']`(L8), `fetchAndPut`(2xx 일 때만 캐시), `precache()`(L61: 필수 HTML 먼저 → 나머지 누락분, 이미 있는 항목은 다시 받지 않음 → 필수 HTML 두 키 저장을 확인해야 true). `install`(L92): precache 실패 시 이번 새 캐시를 지우고 설치를 실패시켜 구 워커·구 캐시를 그대로 둔다. `activate`(L106): `precache()` 후 새 캐시에 BASE·index.html 저장이 확인된 뒤에만 구 `cat-chess-*` 캐시를 삭제한다. `healCache()`(L80): 정상 연결 시 5초 제한으로 빠진 프리캐시 항목을 보충. navigate(L137): 캐시 미스면 네트워크 응답이 2xx 일 때 BASE·index.html 키로 캐시에 보충한다.

### api (피클 미니앱) — `work/happystudy/mini-apps/cat-chess/app.py`
6. 방 문서에 `gid`(uuid 12자)·`gen`(생성 1, 재대국마다 +1)을 저장하고 `public(room)` 에 포함(L220·L243·L314·L500). `room_move`(L381)·`room_finish`(L439)는 요청의 `gid` 가 현재 방 gid 와 다르면 `stale_game` 으로 버린다(L395·L449). 기존처럼 gid 없는 요청은 하위 호환으로 처리한다.

## 한계 · 참고
- 실제 PeerJS 시그널링·WebRTC 연결과 실제 폰 2대 판정은 이 환경에서 불가(CC-12). 전송만 로컬 중계 스텁(지연·순서 변형 포함)으로 두 화면을 검증했다. 라이브 정적 배포는 해시·로비·모의 초대/착수/종료로 확인했다.
- api 브라우저 검증은 실제 `app.py` 를 Flask test_client 로 연결했고, 실제 폰 웹뷰 대전은 실기기 확인 영역이다.
- `t_r42_01_timeout.py` 의 H(종료 패킷 1.6초 지연 순서 변형)는 손님 종료 패킷 도착이 3.3~3.5초로 흔들려 3.4초 고정 대기에서 간헐 실패할 수 있어, e4 도달(4.2초) 전까지 방장 종료를 최대 3.9초 폴링하도록 타이밍만 바꿨다(단언 내용 동일).
- 실행 환경의 프로세스/스레드 한도(RLIMIT_NPROC 256, 다른 병행 작업과 공유)로 Chromium `Target crashed`·`can't start new thread` 가 간헐 발생해, 시나리오별 브라우저 재기동과 재시도로 실행했다. 최종 결과 JSON 29개는 모두 전수 통과 실행의 결과다.
