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
- `clockHold`(설정·도감/룰을 여는 동안 시계 일시정지)는 도감/룰과 일관된 기존 동작 그대로 유지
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
