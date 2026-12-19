# 고양이 체스 v42 — 이슈 #4 Codex v41 재검수 잔여 3건(R41-01·CC-07·R41-02) 수정 검증 (2026-12-19)

- 대상: `cat-chess/index.html` (532,823 bytes · sha256 `f44e5bad2c598cad3289e20f5559ff3033c58b8cc9e6da712f41f172ff054bcc`), `cat-chess/sw.js` (캐시 `cat-chess-v42` · sha256 `bb4892ad6c83bfec79cd673c98a9ada9dad9c51d746c6b084711cc402a26b1d9`)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-apps/cat-chess/index.html` = 공개본 + 🧪 블록 5개 (md5 `c2794291810666dd8fdf9b4be3935e39`, pull 재확인 일치), `app.py` 에 방 시계 스냅샷 `clk {tm, w, b, t0, ply}` · 서버 시각 기준 시간패 확정 추가 (md5 `1ca3d70854f56d37f8979455a5fc58bf`)
- happystudy `main`: `dd06f39` (작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`)
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — index.html SHA-256 = 로컬 `f44e5bad2c598cad…`, sw.js SHA-256 = 로컬 `bb4892ad6c83bfec…`
- 백업: `work/backup/20261219-chess-v42/` (v41 index/sw/미니앱 index/app.py)

## 결과 요약 — 750/750 PASS

| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| 1. R41-01 친구 대전 시계 스냅샷 재동기화 (PeerJS 전송 중계 스텁 · 2초 지연 양방향 반복 · 재대국 · 시간패) | 25/25 | `t_r41_01_clock.py` · `results-r41-01.json` |
| 2. CC-07 시작 전 판 뒤집기 명시적 선택 4조합 + 기본값 (선공·후공 × 켜짐·꺼짐 · 이어두기 · 새 게임) | 60/60 | `t_cc07_start.py` · `results-cc07-start.json` |
| 3. R41-02 AI 리포트 seen·lastAt 밀리초 타임스탬프 (재기권·다른 판·206→200 정렬) | 20/20 | `t_r41_02_seen.py` · `results-r41-02.json` |
| 4. R41-01 피클 미니앱(api) 백엔드 app.py 단위 (clk·시간패·재대국) | 13/13 | `t_api_clock.py` · `results-api-clock.json` |
| 5. R41-01 api 경로 브라우저 (서버 clk → 양쪽 화면 시계) | 8/8 | `t_api_clock_client.py` · `results-api-clock-client.json` |
| v41 회귀 — R39-02 친구 대전 시계(welcome·rematch·기기 시계 보정·api 목) | 76/76 | `v41reg_t_r39_02_clock.py` · `results-r39-02.json` |
| v41 회귀 — CC-07 저장 판 방향(fl) 이어두기 | 20/20 | `v41reg_t_cc07_flip.py` · `results-cc07.json` |
| v41 회귀 — R39-03 스승님 리포트 중복 집계 | 21/21 | `v41reg_t_r39_03_coach.py` · `results-r39-03.json` |
| v41 회귀 — CC-10/12 정적 배포 api/ping 0 · 실패 안내 | 15/15 | `v41reg_t_cc10_network.py` · `results-cc10.json` |
| v41 회귀 — R39-04 배움 교실 지연 응수 | 16/16 | `v41reg_t_r39_04_retry.py` · `results-r39-04.json` |
| v41 회귀 — R39-05 해금 안내 | 39/39 | `v41reg_t_r39_05_lock.py` · `results-r39-05.json` |
| v41 회귀 — R39-01 2수 메이트 해설 | 117/117 | `v41reg_t_r39_01_tactics.py` · `results-r39-01.json` |
| v41 회귀 — CC-04 가로 화면 기권 버튼 | 95/95 | `v41reg_t_cc04_landscape.py` · `results-cc04.json` |
| v40 회귀 (📤 공유 · `?room=` 초대 링크) | 59/59 | `v41reg_regress_v40.py` · `results-regress-v40.json` |
| v39 회귀 (배움 교실·스승님 분석 등) | 97/97 | `v41reg_regress_v39.py` · `results-regress-v39.json` |
| v39 회귀 (해금 잠금·레이아웃·위생) | 28/28 | `v41reg_regress_v39b.py` · `results-regress-v39b.json` |
| 오프라인 (SW `cat-chess-v42` 캐시) | 9/9 | `verify_offline_v42.py` · `results-offline-v42.json` |
| 미니앱 스모크 (공개본+🧪 5) | 9/9 | `smoke_mini_v42.py` · `results-mini-v42.json` |
| 라이브 (해시 일치 · api 0건 · 공유·초대·스냅샷 착수·가로·CC-07) | 23/23 | `verify_live_v42.py` · `results-live-v42.json` |

모든 Playwright 실행에서 페이지 오류 0건. 스크린샷 JPG는 `shots/` (원본 PNG는 `work/cat-chess-v42/shots/`).

## 수정 내용

1. **R41-01 (P1)** — 친구 대전 시계를 `NET.snap {tm, ply, w, b, t0}` 스냅샷 하나로 통일했다.
   - `w·b` = 기준 시각 `t0`(방장 기기 epoch ms) 때의 양쪽 잔여 초. `tickClock`/`settleClock` 은 친구 대전에서 스냅샷의 `t0` 이후 흐른 시간을 **지금 차례인 쪽** 시계에서만 빼서 매 틱 다시 계산한다(로컬 누적 감소 없음 → 전송 지연이 쌓여도 시계가 벌어지지 않음).
   - `netSendMove`: 착수할 때 `netSnapAfterMove(mover, ply+1)` 로 방금 둔 쪽 시계만 깎은 새 스냅샷을 만들고, `{t:'move', from, to, promo, ply, snap}` 로 **수순 번호·양쪽 잔여 시간·차례 시작 기준 시각**을 함께 보낸다. 받는 쪽은 `commitMove` 뒤 `msg.snap` 을 `netSnapApply` 로 채택하고, 보낸 쪽도 같은 스냅샷을 즉시 적용한다. `ply` 가 더 오래된 스냅샷은 무시.
   - `netApplyClock` 은 `{w:sec, b:sec, t0}` 스냅샷을 만든다(제한시간 없음이면 `NET.snap=null`). `helloAck` 기기 시계 보정은 새 스냅샷 값은 유지하고 보정된 시계로 표시만 다시 계산.
   - 시간패: 스냅샷 기준 차례 쪽 잔여가 0이 되면 `endGame('timeout', true)` → 양쪽 같은 승자(`OTHER[st.turn]`)·같은 결과, 친구 대전은 전적에 넣지 않음.
   - 피클 미니앱(api) 경로: `app.py` 가 참가·재대국 때 `clk {tm, w, b, t0, ply}` 를 시작하고 `api/room/move` 마다 둔 쪽 시계만 깎아 확정한다. `GET api/room/<code>` 는 서버 시각 기준으로 시간이 다 된 쪽이 있으면 `status:over, result:{kind:'timeout', winner}` 를 확정한다. 클라이언트 `applyRoom` 은 `room.clk` 이 있으면 양쪽 같은 값으로 맞춘다(v41 목처럼 `clk` 없는 응답은 기존 동작 유지).
   - 검증(실제 앱 두 화면, PeerJS 전송만 로컬 중계 스텁): 흰(방장) 두 move 2초 지연 `e2e4 e7e5 g1f3 b8c6` → 반영 3초 뒤 잔여 차이 **Δw 0.008초·Δb 0.000초**(v41: 4.0초). 무지연 4수 Δ 0.041/0.000. 흑(손님) 두 move 2초 지연 8수 대조군 Δ 0.038/0.000. 흰 지연 반복 `d2d4 d7d5 c2c4 e7e6` Δ 0.053/0.000. 2초 지연 직후에도 Δ ≤ 0.25초. 재대국(색 교체) Δ 0.009/0.000. 흑 시간패 → 양쪽 `timeout`·승자 `w`·전적 미기록, 안내 문구 색에 맞게 구분. 착수 메시지 `{ply:0, snap:{tm:'3', ply:1, w:178.408, b:180, t0:1797698274144}}` 확인.
2. **CC-07 (P2)** — `flipPref`(null=자동, 0/1=사용자가 직접 고른 방향) 도입. `catchess_flip` 저장값은 `toggleFlip()` 로만 쓰이므로 그 값의 존재 자체가 명시적 선택이다(`restore()` 가 `flipPref` 로 읽음). `toggleFlip()` 이 `flipPref` 를 함께 갱신하고, `newGame()` 은 `campaign>0`(13단계, 흰색 고정)이 아니면 `flipPref !== null ? !!flipPref : (myColor==='b')` 로 방향을 정한다. `syncSoundBtns()` 가 `#flipV`·`#flipBtn` 표시도 맞추고 `newGame`·`resumeGame` 에서 호출해 새 판·이어두기 직후 표시가 어긋나지 않는다. `resumeGame` 의 저장 `fl` 우선 복원은 그대로.
   - 새 프로필 실제 터치 검증: ① 내 선공+켜짐(명시) flip=true·a1 x=334.5·설정 켜짐·fl=1 / ② 상대 선공+꺼짐(명시) myColor b·flip=false·a1 x=23·꺼짐·fl=0 / ③ 내 선공+꺼짐(명시) false / ④ 상대 선공+켜짐(명시) true — 네 조합 모두 시작 전 표시·실제 a1/h1 위치·설정 표시·저장 fl·새로고침 뒤 이어두기·결과창 '새 게임'까지 일치. 기본값(토글 없음): 내 선공 false, 상대 선공 true.
3. **R41-02 (P3)** — COACH `load()` 의 `r.lastAt = o.lastAt | 0` → 유한한 숫자 그대로, `r.seen[g].t = sv.t | 0` → 숫자 그대로, 200개 정렬 비교 `(t | 0) - (t | 0)` → `Number(t) || 0` 차. 같은 대국 ID 재기록은 `seen[gid].t` 를 이전 종료 시각 그대로 두고 `r` 만 갱신.
   - 재현: 아기 냥이 10수 → 기권 `seen.t=1797698629016`(양수) → 계속 보기·무르기·재기권 시각 그대로·1판 1패·태그 그대로 → 새 판 기권 뒤에도 첫 판 시각 `1797698629016` 그대로(음수 아님) → 새로고침 + 3판째 뒤에도 무손실. 시드 205판(하루 간격 13자리 ms) + 새 1판 = 206 → 최신 200개만 남기고 `seed0~seed5` 삭제, 남은 200개 시각 전부 원래 양수 값 그대로, 새 판 포함, 무르기 후 재기권에도 206판 유지.

## 한계 · 참고

- 실제 PeerJS 시그널링·WebRTC 연결과 실제 폰 2대 판정은 이 환경에서 불가(CC-12). 전송만 로컬 중계 스텁으로 바꿔 두 화면 메시지·시계를 검증했다.
- 피클 미니앱(api) 경로는 Flask 테스트 클라이언트 단위 검증 + api 목 Playwright + `mini-app update`(31파일+app.py, `GET api/load` 200) + `mini-app call --shared POST api/room/create`(`timer:'3', clk:null, t0:null`)로 확인했다. 실제 폰 웹뷰 대전은 사용자 확인 영역.
- 기기 시계 보정(`hello`/`helloAck`)은 왕복 지연이 비대칭이면 그 절반만큼의 고정 오차가 남을 수 있다. 스냅샷은 매 수 절대값으로 덮어쓰므로 오차가 누적되지 않는다(2초 지연 모의처럼 비대칭이면 최대 약 1초 고정 차, 대칭이면 수십 ms).
- v40 회귀는 피클 미니앱(api) 경로 검증을 위해 `window.__PICKLE_MINIAPP__=true` 를 주입한 환경에서 했다(정적 배포에서는 api 를 부르지 않음).
