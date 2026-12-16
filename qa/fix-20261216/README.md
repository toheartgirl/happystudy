# QA 수정 검증 — 2026-12-16 (`qa/fix-20261216`)

Issue #3(**HS-32** 한자 아지트 기존 오답 유실) · Issue #4(**고양이 체스** P1 3건 + P2 1건) 수정 검증 스크립트와 결과입니다.
공개 `main`/배포본은 바꾸지 않았습니다.

## 실행

    LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
      python3 qa/fix-20261216/verify_hs32.py
    LD_LIBRARY_PATH=... python3 qa/fix-20261216/verify_cat_chess.py

- Playwright(Chromium) · 로컬 정적 서버 · 390×844 모바일 · `work/happystudy` 루트 서빙
- 수정 전 결과는 `VERIFY_ROOT=<수정 전 백업>`으로 같은 스크립트를 돌려 만들었습니다(`before-*.json`, `shots-before/`).

## 결과

| 파일 | 대상 | 결과 |
|---|---|---|
| `results-hs32.json` | HS-32 — 단위 5건 + 실제 HSK 3급 IBT 제출(19·20·21건) + 콘솔 | **10/10 PASS** |
| `before-hs32.json` | 수정 전 — 21건에서 기존 `w21` 유실 재현 | 4/6 (21건 FAIL) |
| `results-cat-chess.json` | Issue #4 — P1-1·P1-2·P1-3·P2-4 + 회귀(체크메이트·캐슬링·무르기·설정 뒤로가기) | **12/12 PASS** |
| `before-cat-chess.json` | 수정 전 — P1-1·P1-2·P1-3·P2-4 재현 | 6/12 (4건 FAIL) |

### HS-32 요점

- `mergeWrongForExam(addWrong, existing, 20, 60)`을 `exSubmit`에서 사용: 실제 저장할 앞 20건(`keep`)만 고르고 **keep id만** 기존 기록에서 교체, 전체 60건 상한 유지.
- 단위: 19건(기존 같은 표제어 교체) · 20건 · 21건(21번째와 같은 기존 기록 보존) · 회차 내 중복 표제어 1건만 · 60건 상한.
- 실제 제출: 21건을 틀려도 기존 오답 2건(w21·w28)이 모두 남고 새 20건이 저장(총 22건, 중복 0). 수정 전에는 21건에서 w21이 사라짐(총 21건).

### 고양이 체스 요점

| 항목 | 수정 | 검증 |
|---|---|---|
| P1-1 | `newGame()`이 게임 화면에서 다시 시작할 때도 AI 선공이면 `scheduleAI()` 예약 | AI 선공→기권→새 게임: AI 첫 수 후 내 차례 |
| P1-2 | `setTimerPick()`에서 대국 중 시간 변경 시 양측 `resetClocks()`, 설정 창 여는 동안 `clockHold` | 시간 없음→3분: 03:00/02:59 계속, 3→5분: 05:00 리셋, 없음: 시계 숨김 |
| P1-3 | 저장 상태에 `ov`(종료) 표시 → `hasSavedGame()`·`resumeGame()`에서 제외, `goHome()` 재저장 금지, `countedGame`으로 판당 1회만 전적 | 기권→홈→새로고침: `이어서 두기` 없음, 패배 1 유지 |
| P2-4 | `settleClock()` + `pagehide`·`beforeunload`·`visibilitychange`에서 시계 저장, `Math.floor` 저장 | 흑 02:52 새로고침→이어서 두기: 02:51~02:52 유지(예전 02:59) |

스크린샷: `shots-after/` (수정 후)·`shots-before/` (수정 전).
