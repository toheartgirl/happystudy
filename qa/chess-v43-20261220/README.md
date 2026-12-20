# 고양이 체스 v43 — 이슈 #4 Codex v42 재검수 R42-01(P1 후보) 시간패 경계 늦은 수 최종 판 불일치 수정 (2026-12-20)

- 대상: `cat-chess/index.html` (542,878 bytes · sha256 `7a9bc881896f6d83fef563b0f035d34ce773edf73002432ce864ff683faac733`), `cat-chess/sw.js` (캐시 `cat-chess-v43` · sha256 `fcbafef94b735431f462a20c98ad3f6ce53a6478344d0e166e011f70288f5203`)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-apps/cat-chess/index.html` = 공개본 + 🧪 블록 5개 (md5 `d14273ed6d3451aff6c92738baef37d4`, `mini-app pull` 재확인 일치), `app.py` (md5 `c74c5de6cc6052abb487496f4711243c`)
- happystudy `main`: `fd6aae8` (작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`)
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — index.html SHA-256 = 로컬 `7a9bc881896f6d83…`, sw.js SHA-256 = 로컬 `fcbafef94b735431…`
- 백업: `work/backup/20261220-chess-v43/` (v42 index/sw/미니앱 index/app.py)

## 판정 정책 (확정)

| 경로 | 최종 판정 주체 | 유효 착수 시각 기준 | 늦은 수 처리 |
|---|---|---|---|
| peer (GitHub Pages P2P) | 방장 기기 시계를 기준으로 한 공유 스냅샷(`NET.snap {tm, ply, w, b, t0}`)이 만료를 가리키는 시점. 만료를 먼저 확정한 쪽의 **종료 패킷**(확정 `ply`·확정 수순 `moves`·양쪽 잔여 시간 `snap(fz)`·확정 시각 `tf`)이 최종 판 | **수신 측이 만료를 확정하기 전에 도착한 수는 유효**(양쪽 보드에 반영, 대국 계속), 확정 뒤 도착한 수는 거절 | 거절. 보낸 쪽은 종료 패킷의 확정 판으로 보드·기보·시계를 되돌리고 같은 결과로 종료 |
| api (피클 미니앱 `app.py`) | 서버 (Flask) | **서버가 `api/room/move` 를 받은 시각**(서버 시계). 그 시점에 차례 쪽 잔여가 0 이하이면 거절 | 서버가 착수를 받지 않고 시간패를 확정(`status over`, `result timeout`, 확정 `moves`·`clk` 고정). 클라이언트는 로컬에 먼저 반영한 수를 서버 `moves` 로 되돌리고 서버 확정으로 종료 |

- 양쪽이 거의 동시에 시간패를 확정한 경우(무착수 만료·서로 다른 쪽 판정): `tf`(방장 기준 시각)가 더 이른 패킷을 따르고, 같으면 방장의 확정 판을 따른다.
- api 경로에서 클라이언트는 스스로 시간패를 확정하지 않는다. 화면 시계가 0이 되면 공유 스냅샷의 `clk` 가 아니라 서버에 `GET api/room/<code>` 를 불러 서버 확정(`status over`)을 받아 종료한다.
- api 응답 `public(room)` 에 서버 시각 `now`(ms)가 들어가고, 클라이언트는 `NET.clockOffset = room.now - Date.now()` 로 기기 시계 차이를 보정한다(시계가 어긋난 기기의 조기/지연 시간패 표시 방지).

## 결과 요약 — 869/869 PASS

| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| **R42-01 peer** 백 e4 4.2초 지연 · 흑 e5 4.2초 지연 · 150ms 지연(양쪽 색) · 무착수 만료 · 기권(비시간패) 수렴 · 종료 패킷 지연 순서 변형 · 시간패 뒤 재대국 | 61/61 | `t_r42_01_timeout.py` · `results-r42-01.json` |
| **R42-01 확정 수순 재생** 캐슬링·앙파상·승격(Q/N)·불법 수순·빈 수순·객체 형식 | 10/10 | `t_r42_01_replay.py` · `results-r42-01-replay.json` |
| **R42-01 api 서버 단위** 만료 전 수락·만료 뒤 거절+확정·timeout 신고 서버 검증·확정 clk 고정·재대국·`now` | 20/20 | `t_r42_01_api.py` · `results-r42-01-api.json` |
| **R42-01 api 브라우저(실제 app.py)** 백 늦은 수·흑 늦은 수 수렴·클라이언트 자체 확정 금지·기기 시계 +45초 보정 | 27/27 | `t_r42_01_api_client.py` · `results-r42-01-api-client.json` |
| v42 회귀 — R41-01 친구 대전 시계 스냅샷 재동기화 | 25/25 | `reg_t_r41_01_clock.py` · `results-r41-01.json` |
| v42 회귀 — CC-07 시작 전 판 뒤집기 4조합 | 60/60 | `reg_t_cc07_start.py` · `results-cc07-start.json` |
| v42 회귀 — R41-02 AI 리포트 시각(ms) | 20/20 | `reg_t_r41_02_seen.py` · `results-r41-02.json` |
| v42 회귀 — api 시계 스냅샷 단위 | 13/13 | `reg_t_api_clock.py` · `results-api-clock.json` |
| v42 회귀 — api 경로 브라우저 | 8/8 | `reg_t_api_clock_client.py` · `results-api-clock-client.json` |
| v41 회귀 — R39-02 친구 대전 시계 | 76/76 | `reg_v41reg_t_r39_02_clock.py` · `results-r39-02.json` |
| v41 회귀 — CC-07 저장 판 방향 | 20/20 | `reg_v41reg_t_cc07_flip.py` · `results-cc07.json` |
| v41 회귀 — R39-03 스승님 리포트 중복 집계 | 21/21 | `reg_v41reg_t_r39_03_coach.py` · `results-r39-03.json` |
| v41 회귀 — CC-10/12 api/ping 0 · 실패 안내 | 15/15 | `reg_v41reg_t_cc10_network.py` · `results-cc10.json` |
| v41 회귀 — R39-04 배움 교실 지연 응수 | 16/16 | `reg_v41reg_t_r39_04_retry.py` · `results-r39-04.json` |
| v41 회귀 — R39-05 해금 안내 | 39/39 | `reg_v41reg_t_r39_05_lock.py` · `results-r39-05.json` |
| v41 회귀 — R39-01 2수 메이트 해설 | 117/117 | `reg_v41reg_t_r39_01_tactics.py` · `results-r39-01.json` |
| v41 회귀 — CC-04 가로 화면 기권 버튼 | 95/95 | `reg_v41reg_t_cc04_landscape.py` · `results-cc04.json` |
| v40 회귀 (📤 공유 · `?room=` 초대 링크) | 59/59 | `reg_v41reg_regress_v40.py` · `results-regress-v40.json` |
| v39 회귀 (배움 교실·스승님 분석 등) | 97/97 | `reg_v41reg_regress_v39.py` · `results-regress-v39.json` |
| v39 회귀 (해금 잠금·레이아웃·위생) | 28/28 | `reg_v41reg_regress_v39b.py` · `results-regress-v39b.json` |
| 오프라인 (SW `cat-chess-v43` 캐시 34) | 9/9 | `verify_offline_v43.py` · `results-offline-v43.json` |
| 미니앱 스모크 (공개본+🧪 5) | 9/9 | `smoke_mini_v43.py` · `results-mini-v43.json` |
| 라이브 (해시 일치 · api 0건 · 공유·초대·스냅샷 착수 · v43 종료 패킷 수신 · 가로 · CC-07) | 24/24 | `verify_live_v43.py` · `results-live-v43.json` |

모든 Playwright 실행에서 페이지 오류 0건. 스크린샷 JPG는 `shots/` (원본 PNG는 `work/cat-chess-v43/shots/`).

참고: v42 시절의 `reg_t_api_clock.py` A11 검사(`chk['w'] < 300`, 재대국 직후 첫 수의 잔여 시간이 300보다 작아야 함)는 재대국과 착수가 같은 밀리초에 처리되면 `w == 300.0` 이 되어 간헐적으로 실패한다. v42 백업 코드에서도 동일하게 재현되는 기존 테스트 타이밍 문제이며(같은 ms면 흐른 시간 0이 정상), v43 변경과 무관하다. 최종 실행은 13/13 PASS.

## 수정 내용

### peer (P2P) — `work/happystudy/cat-chess/index.html`
1. `NET.moves`(확정 수순 `[{f,t,p}]`), `NET.finTf`(내 확정 시각), `NET.applyingFinish`, `NET.askAt` 추가(L4157~4164). `netSendMove`(L7305)와 `peerOnData` move(L6779)에서 적용 수를 `NET.moves` 에 쌓고, `enterNetGame`·`netLeave` 에서 초기화.
2. **종료 패킷**: `netBuildFinish`(L6473) = `{t:'finish', result, winner, ply: NET.moves.length, moves: [[f,t,p]…], snap: {tm, ply, w, b, t0, fz:true}, tf, host}`. `netFinalSnap`(L6457)은 시간패면 진 쪽(`st.turn`) 0·이긴 쪽은 스냅샷 값 그대로, 그 밖의 종료(기권·메이트 등)는 차례 쪽에서 흐른 만큼만 뺀 값을 `fz:true`(고정)로 싣는다. `netFinish`(L7331)는 보낸 쪽에도 같은 확정 스냅샷을 적용해 자기 표시를 멈춘다.
3. **종료 패킷 수신**: `netReceiveFinish`(L6479). 확정 수순이 내 화면과 다르면 `netRebuildFromList`(L6424, `netFindLegal` L6398 로 합법수 해석 → 캐슬링·앙파상·승격·두 칸 전진까지 정확 재생)로 보드·기보·`hist`·`NET.moves` 를 되돌리고, 확정 스냅샷을 적용한 뒤 같은 결과·승자로 `endGame(result, false, winner)` 한다. 이미 종료한 상태면 `tf` 가 더 이른 패킷(같으면 방장)만 채택.
4. **확정 시계**: `netSnapApply`(L6334)와 `tickClock`(L4237)·`settleClock`(L4278)이 `fz:true` 스냅샷이면 흐른 시간을 빼지 않고 값 그대로 표시한다 → 종료 뒤 양쪽 잔여 시간이 Δ0.000초로 같다. 종료 뒤에도 스냅샷 시계를 계속 그려 표시가 유지된다.
5. **확정 순서**: 확정 전 도착한 수는 종전대로 반영(대국 계속), 확정 뒤 도착한 늦은 수는 `peerOnData` 의 `if (!inGame || over) return;` 로 거절되고, 보낸 쪽은 받은 종료 패킷의 확정 판으로 되돌아간다. `endGame`(L6094)은 종료 패킷을 적용하는 중(`NET.applyingFinish`)에는 되돌림 종료 패킷을 다시 보내지 않는다.
6. `__diag`(L11041)에 v43 진단값(`netMoves`, `netMovesList`, `finTf`, `netOffset`, `netSnap.fz`) 추가.

### api (피클 미니앱) — `mini-apps/cat-chess/index.html`(동기화) · `app.py`
7. `app.py`: `finalize_timeout(room)`(L178) — 서버 시각 기준 차례 쪽 잔여가 0 이하이면 `status over`·`result {kind:'timeout', winner}` 를 확정하고, 확정 시점의 `clk` 를 `{tm, w: 진 쪽 0, b: 이긴 쪽 잔여, t0, ply: len(moves)}` 로 고정. `room_state`(L341)·`room_move`(L376)·`room_finish`(L429) 가 모두 이 함수를 쓴다.
   - `room_move`: 서버가 요청을 받은 시점에 이미 만료면 착수를 받지 않고 `{ok:true, stale:true, timeout:true, room}`(확정 수순·확정 clk) 반환.
   - `room_finish`: `timeout` 신고는 클라이언트의 승자·시각을 믿지 않고 서버 시계로만 확정(만료 전 신고는 무시, 이미 over 면 변경 없음).
   - `public(room)` 에 `now`(서버 ms) 추가(L242).
8. `index.html` api 경로: `tickClock` 에서 화면 시계가 0이 되면 api 는 `netAskServerTimeout`(L6510, 500ms 스로틀 `GET api/room/<code>`)으로 서버 확정을 묻고 스스로 끝내지 않는다. `netSyncServerClock`(L6504)이 응답의 `now` 로 `NET.clockOffset` 보정(netCreate·netJoin·applyRoom).
   - `applyRoom`(L7370): 로컬에 먼저 반영된 수가 서버 `moves` 에 없으면 `rebuildFromRoom`(L7440 → `netRebuildFromList`)으로 되돌린 뒤, **중간에 return 하지 않고** 같은 응답의 확정 `clk`(되돌림 직후·over 일 때 우선 적용)와 `status over/result` 까지 이어서 처리해 같은 최종 판으로 종료한다.
   - `rebuildFromRoom` 은 합법수 재생으로 캐슬링·앙파상까지 정확히 복원한다.

## 한계 · 참고

- 실제 PeerJS 시그널링·WebRTC 연결과 실제 폰 2대 판정은 이 환경에서 불가(CC-12). 전송만 로컬 중계 스텁으로 바꿔 두 화면 메시지·시계·확정 판을 검증했다.
- 피클 미니앱(api) 실제 폰 웹뷰 대전은 실기기 확인 영역(Flask 단위 20/20 + 실제 `app.py` 를 Playwright 라우트로 연결한 브라우저 27/27 + `mini-app update`·`pull` 일치·`--shared POST api/room/create` 응답에 `now` 포함 확인).
- peer 경로의 기기 시계 보정(`hello`/`helloAck`)은 왕복 지연이 비대칭이면 그 절반만큼 고정 오차가 남는다(2초 지연 모의에서 Δ≤0.2초). 시간패 확정 시에는 고정 스냅샷(`fz`)으로 Δ0.000초가 된다. api 경로는 응답의 서버 시각 `now` 로 보정한다(편도 지연만큼 오차).
- 양쪽이 거의 동시에 확정하는 경우의 `tf` 비교는 방장 기준 시계(손님은 보정값)라 오프셋 추정 오차 범위에서 순서가 뒤집힐 수 있으나, 두 패킷 모두 같은 승자·같은 차례를 가리키므로 어느 쪽을 채택해도 승자·결과는 같고 최종 판은 하나로 수렴한다.
