# 고양이 체스 v41 — 이슈 #4 Codex v39 재검수 8건 수정 검증 (2026-12-19)

- 대상: `cat-chess/index.html` (526,048 bytes · sha256 `7231f01168c311c809806213c78beadb3c4ddd0e491d5593830e87126bfc6053`), `cat-chess/sw.js` (캐시 `cat-chess-v41` · sha256 `8f7aa6f4a35937fe6af3d6518385e95f914c4c00d5a3fc3b4b658cc908db01e5`)
- 피클 미니앱 `87e13908-4d34-4fc3-9f79-57085d0e2e07` 동기화: `mini-apps/cat-chess/index.html` = 공개본 + 🧪 블록 5개 (md5 `e05bcbc3d0317a51488aab3e70ebb665`, pull 재확인 일치), `app.py` 에 방 `timer`·`t0` 저장 추가
- happystudy `main`: `8f7fc28` (작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`)
- 라이브: https://toheartgirl.github.io/happystudy/cat-chess/ — index.html SHA-256 = 로컬 `7231f01168c311c8…`, sw.js SHA-256 = 로컬 `8f7aa6f4a35937fe…`

## 결과 요약 — 621/621 PASS

| 검증 | 결과 | 스크립트 · 결과 |
|---|---|---|
| 1. CC-04 가로 화면 기권 버튼 덮임 | 95/95 | `t_cc04_landscape.py` · `results-cc04.json` |
| 2. R39-01 2수 메이트 해설(P505~P512) | 117/117 | `t_r39_01_tactics.py` · `results-r39-01.json` |
| 3. R39-02 친구 대전 양쪽 시계 동기화 | 76/76 | `t_r39_02_clock.py` · `results-r39-02.json` |
| 4. R39-03 킹냥이 리포트 중복 집계 | 21/21 | `t_r39_03_coach.py` · `results-r39-03.json` |
| 5. R39-04 배움 교실 `다시` 지연 응수 레이스 | 16/16 | `t_r39_04_retry.py` · `results-r39-04.json` |
| 6. CC-07 저장한 판 방향(`fl`) 유실 | 20/20 | `t_cc07_flip.py` · `results-cc07.json` |
| 7. R39-05 AI 상대 해금 안내 1단계 어긋남 | 39/39 | `t_r39_05_lock.py` · `results-r39-05.json` |
| 8. CC-10/12 정적 배포 api/ping 404 제거 · 실패 안내 구분 | 15/15 | `t_cc10_network.py` · `results-cc10.json` |
| v40 회귀 (📤 공유 · `?room=` 초대 링크) | 59/59 | `regress_v40.py` · `results-regress-v40.json` |
| v39 회귀 (배움 교실·스승님 분석 등) | 97/97 | `regress_v39.py` · `results-regress-v39.json` |
| v39 회귀 (해금 잠금·레이아웃·위생) | 28/28 | `regress_v39b.py` · `results-regress-v39b.json` |
| 오프라인 (SW `cat-chess-v41` 캐시) | 9/9 | `verify_offline_v41.py` · `results-offline-v41.json` |
| 미니앱 스모크 (공개본+🧪 5) | 9/9 | `smoke_mini_v41.py` · `results-mini-v41.json` |
| 라이브 (해시 일치 · api 0건 · 공유·초대·시계·가로) | 20/20 | `verify_live_v41.py` · `results-live-v41.json` |

모든 Playwright 실행에서 페이지 오류 0건. 스크린샷 JPG는 `shots/` (원본 PNG는 `work/cat-chess-v41/shots/`).

## 수정 내용

1. **CC-04 (P1)** — `@media (orientation: landscape) and (max-height: 500px)` 에서 `.gamewrap` 을 2단 그리드(왼쪽 판, 오른쪽 시계·차례·버튼)로 바꾸고 `.wrap/.side` 는 `display:contents` 로 펼침. `fitBoard()` 가 가로에서는 `#game` 실제 높이와 첫 열 너비로 판 크기를 계산.
   740×360 판 280px (v40 320px, y 35.5→355.5 덮임 → v41 58~338, 버튼 319~352 오른쪽 열), 844×390 310px, 568×320 240px, 640×360 280px.
   세로 320×568 286px·360×740 326px·390×844 356px·1366×768 528px는 그대로.
   직접 진입·320×568→회전·재회전 모두 기권 버튼 중앙 터치 = `#resignBtn`, 네 모서리 칸(0·7·56·63) 터치 대상 일치, 결과창 1회 열림(MutationObserver), 회전 후 e2–e4 터치 동작, 가로 EN·친구 대사 바까지 확인.
2. **R39-01 (P1)** — python-chess 1.11.2 로 독립 검산(P505~P512 각 sol 이 유일한 2수 메이트 첫 수, 합법 응수·메이트·SAN).
   - P506 `Ra8+`: Nb8→`Raxb8#`(또는 `Rbxb8#`) / Nd8→`Rxd8#`, 출발 파일 표기 `Raxb8#` 포함
   - P507·P510 `Ra8+`: `Nb8`/`Nd8` 두 가지 ("하나뿐" 문구 제거), 각각 `Rxb8#`·`Rxd8#`
   - P508 `Ra8+`: 유일 응수 `Bd8 → Rxd8#` (EN `Rxd8# is mate`)
   - P509 `Ra8+`: `Qf8→Rxf8#`, `Qd8→Rxd8#` (EN에 `#` 표기로 통일)
   - P511 `Ra8+`: 유일 응수 `Bb8 → Rxb8#`(또는 `Qxb8#`)
   - P512 `Rd8+`: 유일 응수 `Nxd8 → Rxd8#` (옛 Nb8 문구 제거)
   앱 `__ccAcad.verifyAll()` 60문제 전부 PASS. 화면에서 초기 국면=FEN, 첫 수 터치→흑 응수를 화면에서 읽어 합법 응수 집합과 대조, 메이트 터치→정답·`whyKo`/`whyEn` 표시, 대안 메이트(P506 `Rbxb8#`, P511 `Qxb8#`) 수락, 힌트 KR·EN 일치.
3. **R39-02 (P1)** — 방장 제한시간·기준 시각(`NET.clock={tm,t0}`)을 `welcome`·`rematch` 메시지에 실음. 손님은 `hello`/`helloAck` 왕복으로 기기 시계 오차(`NET.clockOffset`)를 보정해 다시 적용. 피클 미니앱(api) 경로도 `app.py` room 에 `timer`·`t0`(참가 시각) 저장 후 `applyRoom` 에서 동일 적용.
   PeerJS 전송 중계 스텁으로 실제 앱 두 화면 대전: 3분/없음→둘 다 3분 (178.39/178.40 등 Δ≤0.02초), 3분/5분→3분, 없음/3분→없음(양쪽 시계 숨김), 5분/3분 후공 방장→5분, 재대국(선후공 교체) 둘 다 3분·179.00/179.00, 착수 뒤 검은 시계 −0.16초/초 동일. 양쪽 설정 4버튼 잠김·3분 선택·5분 터치 무시. 손님 Date.now +5초 오류도 offset −5004ms 로 보정해 178.28/178.30. api 목 흐름도 동일(76/76).
4. **R39-03 (P2)** — 대국마다 `gameId`(새 판마다 새로, 저장·이어두기에서 유지). `coachAfterGame` 가 `gid` 를 넘기고 `record()` 는 `seen[gid]` 가 있으면 카운터·태그를 더하지 않고 `seen[gid].t` 만 갱신(최근 200개 유지).
   아기 냥이 백 선공 양쪽 5수(10수) → 기권(1패·리포트 1판 1패, 태그 hanging_piece·missed_tactic·early_queen) → 계속 보기 → 무르기(8수, 같은 gid) → 홈 → 새로고침 → 이어두기 → 재기권: 일반 전적 1패 유지, 리포트 1판 1패·태그 그대로, seen 에 gid 1개. 리포트 화면 "총 대국 1 · 승 0 · 패 1", 습관 "1회". 새 판(새 gid) 기권 시 2판 2패.
5. **R39-04 (P2)** — `A.replyTok` 토큰 + `A.replyT`; `autoCancel()` 이 토큰을 올리고 타이머 제거, academy `close()` 도 `autoCancel()`. 지연 응수 콜백은 예약 당시 문제·분류·인덱스·레슨·차례·시도 번호가 모두 같고 `A.open && view==='play' && phase==='reply'` 일 때만 반영.
   P512(다섯째 갈래 12번)·P507 에서 첫 수 직후 60·137·300·500·590ms 안에 `다시` 터치 → 1.25초 기다려도 초기 국면·초기 안내·phase ask·채점 0. `reply` 대기 중 `다시`, 첫 수 직후 목록으로 → 재진입 초기 국면. 정상 흐름은 620ms 뒤 Nxd8 → Rxd8# 정답 유지. 레슨 자동 넘김 취소 회귀도 통과.
6. **CC-07 (P2)** — `resumeGame`: 저장된 `fl` 이 0/1 이면 그대로 복원, 없을 때만 선후공 기본 방향(`myColor==='b'`).
   선공→뒤집기: 이어두기 후 a1 x=334.5(뒤집힘)·flip true·설정 '판 뒤집기 · 켜짐'. 후공→되돌리기: a1 x=23·flip false. `fl` 없는 옛 저장본은 선후공 기본 방향으로 복원.
7. **R39-05 (P3)** — `oppLockNeed(id)=n>1?n-1:0`, `oppLocked`·카드 라벨(`lkn`)·터치 토스트·`selectOppBreed` 모두 이 값 사용. KR "N단계 클리어"/"N단계 클리어 시 해금", EN "Stage N"/"Clear stage N to unlock".
   2~13단계 전수: 잠긴 카드 라벨이 "(n-1)단계 클리어"·터치 안내 "(n-1)단계 클리어 시 해금". 1단계를 실제 `endGame` 경로로 이기면 `campCleared(1)`·치즈 해금·"1단계 클리어! 2단계가 열렸어요"·고등어는 "2단계 클리어". 2~13단계 순차 클리어 시 각 다음 단계 해금·다음 안내 번호 일치. 클래식은 "2인·친구만"/"Locked as a rival", 2인에서는 전부 열림.
8. **CC-10/12 (P3)** — `netHasApiBackend()`(피클 미니앱 표식 `__PICKLE_MINIAPP__`/브리지, `pickle*` 스킴, pickle 호스트/UA — 실제 기기 envProbe `pickle-artifact:` 확인) 가 없으면 `netProbe` 가 `api/ping` 을 아예 호출하지 않고 PeerJS 로 직행(`NET.apiSkipped`).
   문구 구분: `연결 서비스를 불러오지 못했어요…`(스크립트 로드 실패), `연결 서비스에 연결하지 못했어요…`(network·server-error·socket-error·disconnected·ssl-unavailable), `친구 폰과 직접 연결하지 못했어요. 두 폰의 인터넷(와이파이·데이터)을 확인해 주세요.`(WebRTC·negotiation·12초 타임아웃, 참가), `…확인하거나 방을 새로 만들어 주세요.`(방 만들기). `peer-unavailable` 은 "그 코드의 방이 없어요" 유지. KR·EN 모두.
   정적(127.0.0.1)에서 api 요청 0건·콘솔 오류 0·404 0, 라이브 github.io 에서도 api 요청 0건·오류 0.

## 한계 · 참고

- PeerJS 전송은 로컬 중계 스텁(실제 `Peer` 대신 메시지를 파이썬이 양쪽 페이지 사이로 옮김)으로 검증했다. 실제 서버·WebRTC 미디어 경로는 이 환경에서 열 수 없다.
- 피클 미니앱(api) 흐름은 Flask 테스트 클라이언트 단위 검증 + Playwright api 목 + `mini-app call ... --shared` (POST `api/room/create` → `room.timer:"3", t0:null`)로 확인했다. 실제 폰 웹뷰에서의 대전은 사용자 확인 영역.
- 가로 짧은 화면(높이 500px 이하)에서만 새 2단 레이아웃이 적용된다. 그 외 가로(1366×768 등)는 기존 레이아웃 그대로.
- v40 회귀는 피클 미니앱(api) 경로 검증을 위해 `window.__PICKLE_MINIAPP__=true` 를 주입한 환경에서 했다(정적 배포 경로에서는 api 를 부르지 않으므로).
