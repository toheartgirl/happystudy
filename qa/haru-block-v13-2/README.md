# 잔소리 스케줄러 v13.2 (v2.11.2 / haru-block-v13-2) QA 기록 — 2026-12-24

커밋 `e486c31` (toheartgirl/happystudy `main`) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/ · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 유지 · 제목 `잔소리 스케줄러` 유지)
수정 전 백업: `work/backup/20261224-haru-block-v13-2/` (haru-block 원본 · miniapp-before · pre.sha256 · miniapp-after.sha256)

## 실기기 피드백 4건 (모두 반영)

| # | 현정님 피드백 (스크린샷) | 원인 | 수정 |
|---|---|---|---|
| 1 | `• 지금` 카드가 화면 중앙보다 위(약 37%)에 치우침 (`1000061642`) | `.pad-end` 하단 여백이 `clamp(180px, 42vh, 340px)` 상한에 걸려 마지막 카드(취침)가 스크롤 상한에서 멈춤 + `centerSpotlight`가 `window.innerHeight` 기준 | `.pad-end` → `calc(50dvh - 40px)`(fallback `50vh`) · `visibleMidY()` = `(headerBottom + tabBarTop) / 2` 기준 정확 계산 · 늦은 레이아웃(폰트·높이 변화) `ResizeObserver` 재보정 · `history.scrollRestoration='manual'` |
| 2 | `타이머` 탭이 너무 길어 초록 `✓ 완료 체크하고 별점 남기기` 버튼이 하단 탭 바에 가림 (`1000061643`) | 다이얼 284px + 큰 여백·패딩으로 탭 내용 812px(844 화면에서 141px 초과) | `#panel-timer` 전용 슬림 CSS: 다이얼 `min(250px, 33dvh)` · 여백·패딩·버튼 높이 압축 · `body.tab-timer #main` 하단 패딩 12px · 800px·620px 이하 미디어쿼리(360×740 · 320×568 초슬림) |
| 3 | `대기화면 모드 버튼 글자로 이름 써줘` | 헤더 버튼이 🖥️ 아이콘 단독 | `#standOpenBtn` → 아이콘 위 + 글자 라벨 `대기화면`(.hn-stand-btn · .hn-lbl) 2줄 미니 버튼(390: 46.5×44 · 320: 42.6×44) |
| 4 | 캘린더 시트 날짜 칸·상세 박스만 시커멈 (`1000061645`, 반쪽 다크) | **대기화면(저전력 검정)에서 `body.stand-black{--bg:#04070C}` 가 전역 변수를 바꿔**, 라이트 테마 시트 안 `.cal-cell`·`.date-detail` 의 `var(--bg)` 배경만 까매짐 | `body.stand-black` 은 `background:#04070C` 만 지정(변수 변조 제거) → 캘린더·모든 시트가 OS 테마를 그대로 따름. 라이트 `--ink-3` 계열 `.stage-when` 글자색도 `--ink-2`로 올려 대비 4.5+ 확보 |

## 실측 검증 — `v13_2_qa.py` **115/115 PASS** (콘솔/페이지 오류 0)

### B. 스포트라이트 세로 정중앙 (04:21 · 마지막 카드 `취침` · `visibleMidY=(headerBottom+tabBarTop)/2`)

| 화면 | visibleMidY | cardMidY | \|오차\| | pad-end | scrollY / maxY |
|---|---|---|---|---|---|
| 390×844 | 424.0 | 424.3 | **0.27px** | 382px | 2898 / 3061 |
| 412×915 | 459.5 | 459.3 | **0.23px** | 417.5px | 2863 / 3026 |
| 412×809 (실기기 비율) | 406.5 | 406.3 | **0.23px** | 364.5px | 2916 / 3079 |
| 360×740 | 372.0 | 372.2 | **0.24px** | 330px | 2971 / 3132 |
| 320×568 | 286.0 | 286.5 | **0.46px** | 244px | 3228 / 3389 |

- 전 화면 첫 진입 · `📍 지금으로` 클릭(스크롤 위로→버튼→클릭) · 탭 복귀(타이머→오늘) 모두 **≤ 0.5px** (기준 ≤ 4px)
- 스크롤 상한에 걸리지 않음(`scrollY < maxY - 164px`) — 수정 전 실기기에서 상한(=37%)에 멈추던 원인 제거
- v13.1 회귀: 스포트라이트 `padding-bottom 36px` · `scale 1.025` · 남음↔그립↔진행 바 **겹침 0px** · 그립 정중앙 ≤ 0.01px · 가로 넘침 0

### C. 타이머 탭 한 화면 수납 (`✓ 완료 체크하고 별점 남기기` 버튼 하단 ≤ 탭 바 상단 − 8px · 세로 스크롤 0)

| 화면 | 완료 버튼 여유 | scrollHeight / clientHeight | 다이얼 | 시간 글자 | 세그먼트 | 다음 블록 |
|---|---|---|---|---|---|---|
| 390×844 | **112.8px** | 844 / 844 (스크롤 0) | 250px | 28.1px | 46px | 표시 |
| 412×915 | **183.8px** | 915 / 915 (스크롤 0) | 250px | 29.7px | 46px | 표시 |
| 360×740 | **101.1px** | 740 / 740 (스크롤 0) | 177.6px | 25.9px | 44px | 표시 |
| 320×568 | **28.4px** | 568 / 568 (스크롤 0) | 125px | 19px | 34px | 접힘(슬림) |

- 수정 전(390×844): 완료 버튼 하단 776.4 (탭 바 779에 2.6px) · scrollHeight 985 (141px 스크롤 필요)
- 안내 문구 1줄 유지(`실제 시계…` 문구 그대로) · `내 타이머` 전환 후에도 한 화면 유지 · 가로 넘침 0 · 스크롤 시도 후 `scrollY 0`

### D. 헤더 `대기화면` 버튼 (아이콘+글자)

| 화면 | 버튼 | 시계↔버튼 간격 | 버튼끼리 겹침 | scrollWidth / innerWidth | 헤더 높이 |
|---|---|---|---|---|---|
| 390×844 | 46.5×44 · 라벨 30.5px | 39px | 0 | 390 / 390 | 69px |
| 412×915 | 46.5×44 · 라벨 30.5px | 61px | 0 | 412 / 412 | 69px |
| 320×568 | 42.6×44 · 라벨 30.6px | 16.3px | 0 | 320 / 320 | 69px |

- 라벨 `nowrap` · `aria-label="대기화면 모드 열기"` 유지 · 클릭 → 대기화면 진입(`stand-black`) → ✕ 닫기 → 오늘 복귀·`stand-black` 해제
- 큰 시각 한 줄(33px 높이) · 날짜/시각 텍스트 유지

### E. 캘린더 시트 대비 (WCAG) — light · dark · 대기화면검정+light · 대기화면검정+dark

| 모드 | 날짜 31칸 최소 대비 | 오늘 칸 대비 | 상세 박스(제목 / 보조) | 시트 텍스트 49개 감사 |
|---|---|---|---|---|
| light | **4.64** | 4.64 | 14.39 / 4.64 | 실패 0 |
| dark | **7.11** | 7.11 | 16.19 / 5.95 | 실패 0 |
| stand-black + light | **4.64** (수정 전: 시커먼 배경) | 4.64 | 14.39 / 4.64 | 실패 0 |
| stand-black + dark | **7.11** | 7.11 | 16.19 / 5.95 | 실패 0 |

- 전 탭 대비 감사(라이트·다크): 오늘 27 · 타이머 50 · 편집 64 · 잔소리 57 · 가족 32 텍스트 **실패 0** (그라디언트 배경은 모든 색 정지점 중 최악값으로 판정)
- 라이트 캘린더 날짜 칸 최대 휘도 0.906(밝은 크림) · 다크 0.023(어두운 톤) — 톤 일관
- `.stage-when`(잔소리 탭 `5분 전` 칩) 수정 전 4.25 → `--ink-2`로 **4.5+** 확보

## 전체 테스트 결과 — 로컬 **503/503** · 라이브 **48/48** PASS (콘솔/페이지 오류 0)

| 스위트 | 결과 | 비고 |
|---|---|---|
| `v13_2_qa.py` (신규) | **115/115** | A 정적 · B 스포트라이트 정중앙(5화면×6) · C 타이머 한 화면(4화면×7) · D 헤더 라벨(3화면×5) · E 캘린더/전 탭 대비 |
| `v13_1_qa.py` (적응) | 90/90 | v13.1 스포트라이트 겹침·여백·그립 회귀 |
| `v13_qa.py` (적응) | 106/106 | 5탭·요약바·체크리스트·캘린더·대기화면 회귀 |
| `v12_timer_spotlight_qa_v13.py` (적응) | 41/41 | 타이머 동기화·스포트라이트·팝업 회귀 |
| `v12_time_backup_grip_qa_v13.py` (적응) | 69/69 | 시간 선택기·백업·슬림 그립 드래그 회귀 |
| `v12_native_qa_v13.py` (적응) | 14/14 | 네이티브 알람 진입점 회귀 |
| `v11_voice_packs_qa_v13.py` (적응) | 68/68 | 52종 말투 팩 회귀 |
| `live_check.py` (라이브) | **48/48** | 13파일 sha256 일치 · 라이브 04:21 390/412×915/320 정중앙 · 라이브 타이머 390/412 · 라이브 캘린더 3모드 대비 · 10:00 회귀 |

## 대표 스크린샷 (모두 직접 `read_file` 눈 검수)

- `shots/v132-01-center-390.png` · `v132-02-center-412x915.png` — 스포트라이트 세로 정중앙(390 / 412×915)
- `shots/v132-03-timer-390.png` · `v132-04-timer-412x915.png` — 타이머 탭 한 화면(완료 버튼 위 탭 바 여유)
- `shots/v132-05-calendar-light-390.png` · `v132-06-calendar-dark-390.png` — 캘린더 라이트/다크
- `shots/v132-07-center-390-04_21.png` · `v132-08-center-320.png` — 04:21 / 320 정중앙
- `shots/v132-09-timer-360x740.png` · `v132-10-timer-320x568.png` — 짧은 화면 타이머
- `shots/v132-11-header-390.png` · `v132-12-header-320.png` — 헤더 `대기화면` 글자 버튼
- `shots/v132-13-calendar-standblack-light-390.png` · `v132-14-calendar-standblack-dark-390.png` — 대기화면 검정 위 캘린더(수정 후)
- 라이브: `shots/v132-07-live-center-390.png` · `v132-08-live-center-412x915.png` · `v132-09-live-center-320.png` · `v132-15-live-timer-390.png` · `v132-16-live-timer-412x915.png` · `v132-17-live-calendar-light-390.png` · `v132-18-live-calendar-dark-390.png` · `v132-19-live-calendar-standblack-390.png`

## 실행 방법
```
cd work/happystudy/qa/haru-block-v13-2
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_2_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_1_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_timer_spotlight_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_time_backup_grip_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_native_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v11_voice_packs_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 live_check.py
```
(`common.py` 가 8990 포트로 로컬 서버 제공 · `contrast_helper.py` 가 WCAG 대비 실측 JS · 결과 `results-*.json` · 로그 `run-*.log`)

## 메모
- 스포트라이트 정중앙은 `centerSpotlight`/`scheduleCenter` 를 정비: 실제 보이는 영역 기준 계산, 늦은 레이아웃 변화만 `ResizeObserver` 로 재보정(문서 높이가 바뀐 경우만), 사용자가 스크롤·터치하면(`wheel`·`touchstart`·`pointerdown`·스크롤 위치 이탈) 남은 예약 보정은 양보. 탭 복귀 시 `history.go(-n)` 의 스크롤 복원이 정중앙을 덮지 않도록 `history.scrollRestoration='manual'`.
- 타이머 탭 슬림 CSS 는 `#panel-timer` 로 범위를 한정해 타이머 팝업(`.timer-pop`)과 다른 탭 레이아웃은 그대로.
- SW 네트워크 우선(2초) 구조라 이미 설치된 PWA·APK는 앱을 한 번 새로고침하면 v13.2가 적용됩니다. 캐시 이름 `haru-block-v13-2`.
- 미니앱 `index.html` 은 이전처럼 `<title>잔소리 스케줄러</title>` 만 원본과 다르게 유지(탭 이름 보존), 나머지 12파일은 원본과 sha256 일치.
- 작은 버그 수정 묶음이라 `toheartgirl/happystudy-dev` 이슈 댓글은 생략했습니다.
