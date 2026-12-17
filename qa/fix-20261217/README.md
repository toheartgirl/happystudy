# 고양이 체스 — 전적 중복(`countedGame` 미저장) 수정 (2026-12-17)

ChatGPT 추가 회귀 검수(`work/qa-3items-20261217/`)에서 남은 1건.
`qa/fix-20261216`(08f8b42) 위에 얹은 수정입니다.

## 원인

`countedGame`(이 판의 전적을 이미 기록했는지)이 메모리에만 있었고 `saveGame()` 상태에 저장되지 않았습니다.
`undo()`가 종료를 되돌리며 `ov:0`으로 저장 → 새로고침 뒤 `resumeGame()`이 `countedGame = false`로 초기화 →
같은 판을 다시 끝내면 `endGame()`이 전적을 한 번 더 집계(1→2).

## 수정 (2줄)

- `saveGame()`: 저장 상태에 `cg: countedGame ? 1 : 0` 추가
- `resumeGame()`: `countedGame = !!o.cg;` 로 복원 (`newGame()`은 새 판이라 `false` 유지)

## 검증 (`verify_followup.py`, 390×844·SW 차단·친구 대전은 방 API 목킹)

| 항목 | 수정 전 | 수정 후 |
|---|---|---|
| B2 기권 종료 → 무르기 → 홈 → 새로고침 → 이어서 두기 → 재기권 | losses 1→2 | **losses 1→1** |
| B3b 체크메이트 종료 → 무르기 → 홈 → 새로고침 → 같은 체크메이트 재종료 | losses 1→2 | **losses 1→1** |
| A1·A2·A3 (대국 중 시간 변경 뒤 새로고침·홈 이동) | — | PASS (11/11) |

저장 상태 키에 `cg`가 들어간 것도 실측으로 확인했습니다
(`['s','last','hist','op','pb','md','df','fl','mc','tm','cw','cb','ov','cg']`).

같은 회차 재실행 결과
- `qa/fix-20261217/verify_followup.py` → 11/11 PASS
- `qa/fix-20261216/verify_cat_chess.py` → 12/12 PASS
- `qa/fix-20261216/verify_hs32.py` → 10/10 PASS

## 배포 버전

- `cat-chess/sw.js` 캐시 `cat-chess-v32` → `v33`
- `hanja-chinese`: `APP_VERSION` v19 → `v20`, SW 캐시 `hanja-chinese-v19` → `v20`

---

## 친구 대전 중 시간 변경 잠금 (`cat-chess-v34`, 2026-12-17)

현정님 결정: **"체스 친구대전 중에는 시간 변경 못하게 해"**

### 바뀐 것
- `friendTimerLocked()` = `mode === 'friend' && inGame` (친구 대전 **대국 중**에만 해당, 시작 전 준비 화면은 기존대로 선택 가능)
- `setTimerPick(v)`: `friendTimerLocked()`이면 즉시 return (버튼 클릭 이벤트·직접 호출 모두 차단)
- `syncSetTimers()`: 설정 창을 열 때 `#setTimers .pill` 4개 `disabled`·`aria-disabled="true"`, `.pills.locked`·`.settm.locked` 시각 표시, `#setTimerLock` 안내 문구 표시
- 안내 문구: `🔒 친구 대전 중에는 시간을 바꿀 수 없어요` / EN `🔒 You can't change the time during a Friend Battle`
- `clockHold`(설정·도감/룰을 여는 동안 시계 일시정지)는 도감/룰과 일관된 기존 동작 그대로 유지 → **v35에서 친구 대전에 한해 폐지**(아래 v35 절)
- `cat-chess/sw.js` 캐시 `cat-chess-v33` → `cat-chess-v34`

### 검증 (`verify_friend_timer_lock.py`, Playwright 390×844 · SW 차단 · 친구 대전 방 API 목킹)

| # | 검사 | 결과 |
|---|---|---|
| F1 | 친구 대전 중 설정: 버튼 4개 disabled·잠금 안내·잠금 스타일 · 포인터 클릭/JS click 이벤트/`setTimerPick('5')`·`setTimerPick('none')` 직접 호출 모두 차단 · 방 API POST 0건 · 닫은 뒤 시계 계속 | PASS |
| F2 | 친구 대전(시간 없음) 중 5분 선택 시도: 차단·시계 0 유지·시간패 없음·`finish` POST 0건 | PASS |
| F3 | 친구 대전 시작 전 준비 화면: 시간 5분 선택 가능 → 방 만들고 대국 중 설정은 잠김(5분 active) | PASS |
| F4 | AI 대전 중 설정: 잠금 없음 · 3→5분 변경 · 양측 05:00 리셋 · 닫은 뒤 감소 | PASS |
| F5 | 한 화면 2인 대국 중 설정: 잠금 없음 · 3→5분 변경 · 양측 05:00 리셋 · 닫은 뒤 감소 | PASS |
| F6 | 잠금 안내 문구 영어 모드 번역 · 한국어 복귀 | PASS |

- `verify_friend_timer_lock.py` **6/6 PASS**, 콘솔·페이지 오류 0건 (`results-friend-timer-lock.json`)
- 기존 회귀 `qa/fix-20261216/verify_cat_chess.py` (현재 `main` + 이번 수정 대상) **12/12 PASS**, 오류 0건
- 화면: `shots/after-F1-friend-settings-locked.png` (KR) · `shots/after-F6-friend-locked-en.png` (EN)

---

## 친구 대전 중 시계 정지 차단 (`cat-chess-v35`, 2026-12-17)

현정님 확정: **"친구대전중 정지 안된다고 했자나 그럼 당연히 설정 열때도 안되어야지 공정성!"**

v34는 "시간 변경"만 잠갔고, 설정·도감·룰 창을 여는 동안의 `clockHold`(지역 시계 일시정지)는
AI 대전과 똑같이 남아 있었다. v35는 **친구 대전에 한해 `clockHold` 자체를 막는다.**

### 바뀐 것 (index.html 4곳 + 주석)

- `canHoldClock()` = `inGame && !over && mode !== 'friend'` 신설
- `openLegend()` · `openLegendRules()`: `clockHold = inGame && !over` → `clockHold = canHoldClock()`
- `settingsBtn` 핸들러: `if (canHoldClock())` 일 때만 `clockHold = true`, 친구 대전에서 이전 값이 남아 있으면 `clockHold = false; clockLast = nowMs()`
- `endGame()`: 친구 대전에서 결과가 나면 열려 있던 `setOvl`·`legendOvl`을 닫고 `clockHold = false`
  (설정 창을 연 채 시간패·체크메이트가 나도 결과 화면이 창에 가리지 않는다)
- AI 대전 · 한 화면 2인 대전: `canHoldClock()`가 참이므로 **기존 동작 그대로**(창 보는 동안 시계 정지, 닫으면 재개)
- 창을 닫을 때는 기존처럼 `clockLast = nowMs()`로 다시 맞춰 시간이 깎이거나 튀지 않는다
- `cat-chess/sw.js` 캐시 `cat-chess-v34` → `cat-chess-v35`

### 검증 (`verify_friend_clock_run.py`, Playwright 390×844 · SW 차단 · 친구 대전은 방 API 목킹)

| # | 검사 | 결과 |
|---|---|---|
| V1 | 친구 대전(3분) 중 설정 5초: `clockHold` false 유지 · 내 시계 4.0~5.9초 감소 · 화면 시계 갱신 · 닫을 때 튐 <0.7초 | PASS |
| V2 | 친구 대전 중 도감(상단 📖) 5초: 시계 계속 · 닫을 때 튐 없음 | PASS |
| V3 | 친구 대전 중 규칙 창 4초: 시계 계속 · 닫을 때 튐 없음 | PASS |
| V4 | 친구 대전 중 설정 + 폰 뒤로가기: 설정만 닫히고 앱 유지 · 시계 계속 · 시간패 없음 | PASS |
| V5 | 친구 대전 중 설정을 연 채 0초: 시간패(`END.result=timeout`) · 결과 창 표시 · 설정창 자동 닫힘 · `finish` POST 1건 | PASS |
| V6 | AI 대전 회귀: 설정 여는 동안 `clockHold` true · 3초 정지(변화 ≤0.05초) · 닫으면 재개 | PASS |
| V7 | 한 화면 2인 회귀: 도감 여는 동안 `clockHold` true · 3초 정지 · 닫으면 재개 · 수순 유지 | PASS |
| V8 | 친구 대전(시간 없음) 중 설정 2.5초: `clockHold` false · 시간 버튼 4개 잠금 안내 유지 · 시계 0/0 · 시간패 없음 | PASS |

- `verify_friend_clock_run.py` **8/8 PASS**, 콘솔·페이지 오류 0건 (`results-friend-clock-run.json`)
- 화면: `shots/after-V1-friend-settings-clock-running.png` · `shots/after-V2-friend-legend-clock-running.png` · `shots/after-V5-friend-timeout-while-settings.png`

### 같은 회차 재실행 (정책 변경에 맞춰 기대값 조정)

| 스위트 | 결과 | 조정 내용 |
|---|---|---|
| `qa/fix-20261217/verify_friend_timer_lock.py` | **6/6 PASS** | F1의 "설정을 여는 동안 시계 정지" 기대값을 v35 정책(시계 계속)으로 교체. 나머지 F2~F6 그대로 |
| `qa/fix-20261217/verify_followup.py` | **11/11 PASS** | C1(친구 설정 시 clockHold) 기대값을 v35로 교체, C2·C4는 v34의 "친구 대전 중 시간 변경 잠금" 기준으로 교체(차단 확인), 비교용 `before-root`가 없으면 '수정 전' 실행 생략 |
| `qa/fix-20261216/verify_cat_chess.py` | **12/12 PASS** | 변경 없음 (AI·2인 시간 변경·뒤로가기·P1-3·P2-4 회귀) |

### 미검증

- 실제 폰 두 대 P2P·실제 백엔드 방에서의 확인은 이번에도 하지 않았다(샌드박스 WebRTC 제한, 방 API 목킹).
- 친구 대전 시계는 기존 구조상 기기별 로컬 시계다(방으로 시간 변경 메시지를 보내지 않는다).

### 미니앱 동기화 확인 (같은 v35 코드)

- `mini-app update 87e13908-4d34-4fc3-9f79-57085d0e2e07 --file mini-apps/cat-chess/index.html` → 31개 파일·백엔드 `api/load` 200
- `mini-app pull` 결과 로컬과 바이트 동일 (md5 `47ed931b077b2a09373f09d16aa3a49c`), 🧪 테스트 리모컨 **5건 보존** · 공개 PWA **0건**
- 미니앱 파일(🧪 리모컨 블록 포함)을 로컬 서빙해 같은 조건으로 확인: 친구 대전 중 설정 5초 → `clockHold` false · 내 시계 **5.00초 감소** · 닫은 뒤 차이 **0.25초** · 콘솔 오류 0건 · 리모컨 `on:false`(피클 밖)
  화면: `shots/after-V1b-miniapp-friend-settings-clock-running.png`
