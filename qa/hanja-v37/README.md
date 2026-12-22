# 한자 아지트 v37 — 이슈 #3 Codex v36 재검수 R36-01 P3 수정·검증 기록

- 대상: `toheartgirl/happystudy` main — 코드+로컬 QA `22e1e017076d371a915181537abfece6e140e1bf` (+ 이 README·라이브 QA 증거 커밋)
- 라이브 https://toheartgirl.github.io/happystudy/hanja-chinese/ · 서비스워커 `hanja-chinese-v37`(프리캐시 49건, v36과 동일 목록) · `APP_VERSION v37`
- 백업: `work/backup/20261222-hanja-v37/`(앱 폴더 전체) · `work/backup/20261222-hanja-v37-mini/index.html`(미니앱 사본)

## R36-01 P3 — 저장 실패 오류 상자와 중복 하단 알림(토스트)

Codex v36 재검수 지적(2026-12-22 08:57 KST, `issuecomment-7930946190`): 390×844에서 제출 저장 실패 안내(오류 상자 `#exSaveFailBox`)가 떠 있을 때 같은 내용의 하단 알림(토스트)이 `[다시 제출]`·`[계속 풀기]` 두 버튼을 잠시 가림.

### 원인
- `examSubmitFailed()`가 `#exSaveFailBox` 상자를 그린 뒤에도 `toast('저장 공간이 부족해 결과를 저장하지 못했어요…')`를 무조건 띄웠다. 토스트는 `position:fixed; bottom:calc(navH + safe-area + 14px); z-index:120`으로 화면 하단에 떠서, 맨 끝 문항(70/70)의 오류 상자 두 버튼(y 761~807, 390×844)과 겹쳤다(재현: `shots/r36-01-prefix-390x844-t300ms.png`).
- 같은 패턴이 차단 제출 안내 `examBlockedSubmitNotice()`(이미 제출·다른 탭에서 바뀜·새 시험 시작)에도 있었다 — 상자를 그리기 전에 토스트를 먼저 띄웠다.
- 제출 직전에 뜬 다른 토스트(예: 어순 답안 `[이대로 답하기]` → "답안을 담았어요…")가 남아 있으면 2.8초 동안 오류 상자 위에 그대로 겹쳐 있었다.

### 수정 (`hanja-chinese/index.html`, `hanja-chinese/sw.js`)
1. `hideToast()` 추가 — 토스트를 전환(0.2s fade) 없이 즉시 내린다(`transition:none` → `.on` 제거 → reflow → transition 복원). 다음 `toast()` 호출의 애니메이션은 그대로.
2. `examSubmitFailed()` — 오류 상자 `#exSaveFailBox`가 실제로 붙었으면(`shown`) 토스트를 띄우지 않고 `hideToast()`로 앞서 떠 있던 토스트도 즉시 내린다. 상자를 못 띄운 경우(`#exSheet` 없음)에만 기존 토스트 문구로 알린다.
3. `examBlockedSubmitNotice()` — 같은 원칙. `busy`는 상자가 없으므로 토스트만, 나머지는 상자(`#exStaleBack`)가 붙으면 토스트 생략·기존 토스트 내림, 못 붙으면 토스트 폴백.
4. 버전: `APP_VERSION 'v37'`, 화면 버전 문구 `2026-12-22 v37 검수`, SW `CACHE 'hanja-chinese-v37'`(+ 헤더 이력). 캐시 목록 49건·화면 구조·저장 키·디자인 시안 변경 없음.

### 바뀐 파일 (v36 `b45fc08` 대비)
| 파일 | v36 (백업) | v37 | 크기 |
|---|---|---|---|
| `hanja-chinese/index.html` | `776ac2ac48e3ca0f…` | `fc2c909ee5ae7252…` (full `fc2c909ee5ae7252824cb1b46c38920abcf26db2deaaa102d4016e7e71a237c0`) | 683,458 B |
| `hanja-chinese/sw.js` | `a3f3771d6db5dd6a…` | `83a57a9921f8c382…` (full `83a57a9921f8c3827bb355c88afe90bd4c59e10ff391c6a6f6cb984ab2a4099a`) | 23,374 B |
그 밖의 파일(`data-*.js`·음원 24조각·글꼴·아이콘·매니페스트)은 백업과 바이트 동일.

## 검증 (모두 PASS · 콘솔 오류 0)

| 스크립트 | 결과 | 범위 |
|---|---|---|
| `verify_v37_r36.py` | **46/46** | R36-01 전용 — 390×844·320×568 수동 저장 실패(여유 240자), 자동(시간 만료) 실패, 직전 토스트가 남은 실패, 상자 없음 폴백, 다른 탭 차단 상자 |
| `verify_v37.py` | **173/173** | v35 회귀(A~P) — 1,800자·이중 필순·음원·자원·사자성어·쌍둥이·R31/R32/R33·390×844/844×390·오프라인(SW 49건) |
| `verify_v37_issues.py` | **34/34** | R32-01·02 저장 부족 롤백·오답 20 · R32-03 두 탭 잠금/전환 · PBT 지우기 · 레이아웃 |
| `verify_v37_v35reg.py` | **63/63** | v35 약점 복습·혼동 한자 54쌍·콘텐츠 회귀 |
| `verify_v37_new.py` | **70/70** | v36 급수 정복률 보드·A4 연습지 PDF·레이아웃·공개본 🧪 0 |
| `verify_sw_v37.py` | **34/34** | 프리캐시 49건·업데이트 실패 롤백·열린 탭 띠·구 캐시 정리(v37↔가짜 v38) |
| `mixed_version.py` | **31/31** | R32-05 혼합 버전(v31·v33↔v37) 답안 격리 |
| `verify_v37_mini.py` | **6/6** | 피클 미니앱 사본(테스트 리모컨 포함) 390×844·320×568 R36-01 스모크 |
| `live_check.py` | **51/51** | 공개 v37 라이브 대조 — 해시 11파일·SW 49건·오프라인·R30~R33·v35·v36 보드/PDF |
| `live_r36.py` | **18/18** | 공개 v37 라이브 R36-01 — 390×844·320×568 수동/자동 저장 실패 |

### R36-01 핵심 확인 (직후 250ms 측정 + 800~900ms 표본)
- 390×844·320×568 수동 실패: `#exSaveFailBox` 화면 안 완전 표시 · 두 버튼 `다시 제출`/`계속 풀기` 글자 잘림 0 · 두 버튼 5점 히트 테스트 모두 버튼 자신 · 토스트 없음(opacity 0, 900ms 표본 on 0회) · 상자 문구·버튼과 겹치는 요소 0.
- 자동(시간 만료) 실패: 두 버튼 `다시 제출`/`모의고사로 돌아가기` — 320×568에서도 한 줄로 잘리지 않고 화면 안.
- 직전 토스트("답안을 담았어요…")가 떠 있는 채 실패: 실패 직후 토스트 즉시 사라짐(전환 없음) · 두 버튼 읽힘.
- 상자를 못 띄우는 경우(`#exSheet` 제거)에만 토스트 폴백("저장 공간이 부족해…").
- 차단 상자(다른 탭 최신 답안): 상자 표시·토스트 생략·`모의고사로 돌아가기` 읽힘.
- 실패 시 제출 확정·이력·오답 0 유지, 공간 확보 뒤 `[다시 제출]` 탭 → 이력 1·done 1·오답 20 성공.

### 육안 검수 (`read_file` 직접 열람)
- 수정 전 재현: `shots/r36-01-prefix-390x844-t300ms.png`(토스트가 두 버튼 위를 덮음) · `shots/r36-01-prefix-320x568-t300ms.png`(안내 문구를 덮음)
- 수정 후 로컬: `shots/r36-01-postfix-390x844-t300ms.png` · `shots/r36-01-postfix-320x568-t300ms.png` · `shots/v37-R36-01-390x844-fail.png` · `shots/v37-R36-01-320x568-fail.png` · `shots/v37-R36-01-390x844-auto-fail.png` · `shots/v37-R36-01-320x568-auto-fail.png` · `shots/v37-R36-01-390x844-prior-toast.png` · `shots/v37-R36-01-390x844-blocked-box.png` · `shots/v37-R36-01-390x844-fallback-toast.png` · `shots/v37-R36-01-320x568-retry-ok.png`
- 수정 후 라이브: `shots/live-v37-R36-01-390x844-fail.png` · `shots/live-v37-R36-01-320x568-fail.png` · `shots/live-v37-R36-01-320x568-auto-fail.png` · `shots/live-v37-R36-01-390x844-auto-fail.png`
- 미니앱 사본: `shots/v37-mini-R36-01-390x844-fail.png` · `shots/v37-mini-R36-01-320x568-fail.png`

## 라이브 배포 확인
- 로컬 = 라이브 해시 11파일 동일: `index.html` `fc2c909ee5ae7252…`(683,458 B) · `sw.js` `83a57a9921f8c382…`(23,374 B) · `data-deep.js` `2457cb9a3bac5577…` · `data-strokes-kr.js` `3c629dcb5d954f2a…` · `data-stroke-info.js` `cf57b30cce9aa505…` · `data-hsk.js` `368d425edef3e834…` · `data-hanja.js` `6bc62f7a276a9021…` · 글꼴 2(`4cfc8869…`·`9ea2cffc…`) · 음원 2(`32c1917f…`·`a3052240…`)
- 라이브 화면 `v37` · 공개 PWA 🧪 테스트 리모컨 0건 · SW 캐시 `hanja-chinese-v37` 49건(`data-deep`·`data-strokes-kr`·`data-stroke-info` 포함, 구 zh-sprite 0) · 오프라인 재접속 v37 · 라이브 약점 3자 PDF(2쪽)·8급 30자 빌드 PASS.

## 피클 미니앱 동기화 (`69b0cc16-4e65-46ec-b4f9-a42289a7b915`)
- `qa/hanja-v37/_src/build_mini_copy.py`로 `mini-apps/hanja-chinese/index.html` 재생성 — PWA v37 + 기존 🧪 테스트 리모컨 core/adapter 보존, `hanja-zh.woff`만 참조. SHA-256 `31a51e94859e1c46…`(642,240 B). 바뀐 줄은 v37 버전·`hideToast`·`examSubmitFailed`·`examBlockedSubmitNotice` 4곳뿐(백업 사본과 diff 63줄).
- `mini-app update … --seen pabDMFk5lRuy0-aQiiae5FZfEwuvIJ0TVpE1JRqEFWPw` → `updated`(페이지+46파일) · 새 seen `pabDMFk5lRuy0-AQiiae5FZMl5PLa_EsBht8t1GrJcnQ`
- `mini-app pull` SHA-256 일치(`31a51e94859e1c46…`) · 저장값 5개 전/후 완전 동일(`hj.wrong` 4,499자 · `hj.streak` · `hj.envProbe` · `hj.race.snd` · `hj.race.best.idiom.전체`)
- 미니앱 사본 스모크 6/6 PASS(위 표) — v37 · 🧪 리모컨 유지 · 390×844/320×568 두 버튼 읽힘·토스트 없음·콘솔 오류 0.

## 허브
- `happystudy/index.html` 한자 카드에 버전 표기(`v36` 등) 없음 — 카드 문구는 "한자 1,800자(8~3급) … 급수별 정복률 보드 · A4 한자 쓰기·복습지 PDF" 그대로. 허브 수정 없음.

## QA 스크립트 메모
- v36 스크립트를 v37용으로 복제하며 버전 표기·캐시 이름(v37/v38 가짜 업그레이드)만 교체.
- `verify_v37_new.py`·`live_check.py`의 오늘의 한자 시드 키를 고정 `hj.daily.2026-12-21` → 실행일 기준(`new Date()`의 `dayKey`와 같은 형식)으로 바꿨다(테스트 날짜가 12-22로 넘어가 생긴 실패 방지 — 앱 문제 아님).
- 이 컨테이너는 프로세스/스레드 한도(Max processes 256)가 빡빡해 병렬 중일 때 간헐적으로 `can't start new thread`/`Target crashed`/`ERR_EMPTY_RESPONSE`가 났다. `verify_v37_issues.py`는 33/34(서버 스레드 실패) 1회 뒤 재실행 34/34, `verify_v37_new.py`는 재실행 70/70, `verify_sw_v37.py`·`mixed_version.py`·`verify_v37_mini.py`도 재실행에서 만점 PASS였다. 앱·v37 변경과 무관한 환경 기인(로그 `logs/`에 최종 PASS 실행만 남김).
- 실기기 펜 입력·시간 만료 자동 제출의 실시간 대기·전체 PBT 전수는 범위 밖(v36과 같은 한계).
