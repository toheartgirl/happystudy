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
