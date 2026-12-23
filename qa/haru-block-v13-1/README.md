# 잔소리 스케줄러 v13.1 (v2.11.1 / haru-block-v13-1) QA 기록 — 2026-12-24

커밋 `689b59e` (toheartgirl/happystudy `main`) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/ · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 유지)
수정 전 백업: `work/backup/20261224-haru-block-v13-1/` (haru-block 원본 · miniapp-before · pre.sha256)

## 현상 (현정님 실기기 스크린샷 `attachments/2026-12-24/1000061626-95e04a5614de464485b3a9c4492b8141.jpg`)
`• 지금` 스포트라이트 카드(취침 · 21:30–07:00 · 02:59)에서 **`4시간 1분 남음` · `58% 진행`** 텍스트 줄이 카드 맨 아래로 붙어
**슬림 그립 막대(`.card-move-grip`)** 와 **오렌지 진행 바(`.card-prog`)** 에 겹쳐 보이고, `scale(1.035)` 카드 좌우 오렌지 테두리가 화면 끝에 바짝 붙음.

### 재현 측정 (수정 전 · 390×844 · 2026-12-24 02:59 KST · 기본 일과의 취침 21:00–07:30⁺¹ 진행 중)
| 항목 | 수정 전 | 수정 후 |
|---|---|---|
| `.block-card.is-spotlight` padding-bottom | **0px** (`padding:18px 14px 0 12px`) | **36px** (`padding:18px 14px 36px 12px`) |
| 남음/진행 텍스트(`.spot-meta`) ↔ 그립(`.card-move-grip`) 세로 겹침 | **24.84px** | **0px** |
| 남음/진행 텍스트 ↔ 진행 바(`.card-prog`) 세로 겹침 | **6.21px** | **0px** |
| 그립 ↔ 진행 바 세로 겹침 | **4.14px** | **0px** (스포트라이트 그립 `bottom:8px`) |
| 좌우 여백(카드 테두리 ↔ 화면 끝) 390 / 320 | 9.74px / 10.96px (`scale 1.035`) | **11.53px / 12.40px** (`scale 1.025`) |

원인: v8에서 들어온 `.block-card.is-spotlight{padding:18px 14px 0 12px}` 의 **하단 padding 0** — `.spot-meta` 가 카드 안쪽 맨 아래까지 내려오는데
그립 히트박스(24px · `bottom:2px`)와 진행 바(6px · `bottom:0`)가 같은 자리에 절대배치되어 겹쳤습니다.

## 수정 (CSS 3줄 + 버전)
1. `.block-card.is-spotlight{padding:18px 14px 36px 12px}` — 하단 여백 36px 확보(일반 카드는 `padding:12px 10px 24px 10px` 그대로 유지)
2. `.block-card.is-spotlight .card-move-grip{bottom:8px}` — 스포트라이트 카드의 슬림 그립 막대를 텍스트 줄과 진행 바 사이 정중앙에 배치
3. `transform:scale(1.025)` (1.035 → 1.025) — 390/320 모두 좌우 오렌지 테두리 바깥에 8~10px+ 숨쉴 여백(11.5px / 12.4px)
4. `HB.version = "2.11.1"` (백업 안내 문구 포함) · SW `CACHE = 'haru-block-v13-1'`

수정 후 하단 배치(390 실측 · 배율 1.025 반영): **텍스트 줄 → 여백 14.3px → 그립 막대(4px) → 여백 12.3px → 진행 바(6px)** · 텍스트 박스↔그립 히트박스 여백 4.1px · 그립 정중앙 오차 0.000px.

## 검증 결과 (로컬 388/388 · 라이브 38/38 · 콘솔/페이지 오류 0 · 390/320 가로 넘침 0)
| 스위트 | 결과 | 비고 |
|---|---|---|
| `v13_1_qa.py` (신규) | **90/90** | 아래 항목 A~E |
| `v13_qa.py` (v13 회귀 · 적응본) | 106/106 | A.01·A.02·A.09 버전/캐시 문자열만 2.11.1·v13-1로 적응 |
| `v12_time_backup_grip_qa_v13.py` (적응본) | 69/69 | A.01·A.03·B.01 버전/캐시 · E.02는 일반 카드만 ≤30px(스포트라이트는 36px 여백 의도) |
| `v12_timer_spotlight_qa_v13.py` (적응본) | 41/41 | G.03 스포트라이트 scale 1.035 → 1.025 적응 |
| `v12_native_qa_v13.py` (적응본) | 14/14 | 변경 없음(경로만) |
| `v11_voice_packs_qa_v13.py` (적응본) | 68/68 | A.01·A.03 버전/캐시 문자열 적응 |
| `live_check.py` (라이브) | **38/38** | 13파일 sha256 일치 · 라이브 02:59/10:00 실측 |

### `v13_1_qa.py` (90항목) 요약
- **A. 정적(4)**: `version: '2.11.1'` · `CACHE = 'haru-block-v13-1'` · CSS `padding:18px 14px 36px 12px` · `scale(1.025)` · `.block-card.is-spotlight .card-move-grip{bottom:8px}` · 일반 카드 하단 24px 유지 · manifest 유지
- **B. 390×844 · 02:59(현정님 스크린샷 상태 · 취침 4시간 31분 남음 57% 진행)**: padding 36px · scale 1.025 · **겹침 0px**(remain↔grip, remain↔gripBar, remain↔prog, pct↔grip, pct↔prog, meta↔grip, meta↔gripBar, meta↔prog, gripBar↔prog, grip↔prog) · 순서(텍스트→여백 14.3→막대→여백 12.3→진행 바) · 그립 정중앙 0.000px · **좌우 여백 11.53px** · 그립 히트 88×24 · 막대 40×4 · aria-label `순서 이동` · 일반 카드 하단 24px(보이는 막대까지 최소 7.4px) · 오류 0
- **C. 320×568 · 02:59**: 같은 전 조합 겹침 0px(남음 문구가 두 줄로 접혀도 meta↔grip 4.1px 여백) · 정중앙 0.000px · **좌우 여백 12.40px** · 넘침 0 · 오류 0
- **D. 다른 상태(390·320)**: 10:00 링크 버튼 있는 수학 카드 · 완료 체크(별점 칩) 카드 · 08:45 빈 구간 다음 일정 `.is-upcoming`(연산 워밍업, 진행 바 없음) · 360×640 · 21:05 긴 문구 `10시간 25분 남음`(320 두 줄) · 다크 모드 — 전부 **겹침 0px** · 정중앙 · 좌우 ≥8px
- **E. 회귀**: 첫 진입 스포트라이트 세로 정중앙(오차 0px) · 📍 지금으로 숨김 · 카드/그립/진행 바 화면 가로 안 · 탭 전환 후 복귀도 겹침 0px

## 대표 스크린샷 (모두 직접 눈 검수)
- `shots/v131-01-current-card-390.png` — 390×844 02:59 현재 카드(수정 후)
- `shots/v131-02-current-card-320.png` — 320×568 02:59 현재 카드(수정 후)
- `shots/v131-03-study-link-390.png` — 10:00 링크 있는 공부 카드
- `shots/v131-04-done-card-390.png` — 완료 체크(별점 칩) 카드
- `shots/v131-05-upcoming-390.png` — 08:45 다음 일정(`다음` · 15분 뒤 시작)
- `shots/v131-06-dark-390.png` — 다크 모드
- `shots/v131-07-live-current-card-390.png` · `v131-08-live-current-card-320.png` — **라이브** 배포 화면
- `shots/repro-390.png` · `repro-320.png` — 수정 전 재현(참고 · `repro_measure.py`)

## 실행 방법
```
cd work/happystudy/qa/haru-block-v13-1
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_1_qa.py
python3 v13_qa.py                       # v13 회귀(적응본) 106/106
python3 v12_time_backup_grip_qa_v13.py  # 69/69
python3 v12_timer_spotlight_qa_v13.py   # 41/41
python3 v12_native_qa_v13.py            # 14/14
python3 v11_voice_packs_qa_v13.py       # 68/68
python3 live_check.py                   # 공개 URL 검증 38/38
```
(`common.py` 가 8990 포트로 로컬 서버 제공 · 결과 `results-*.json` · 로그 `run-*.log`)

## 메모
- 이번 건은 작은 CSS 버그 수정이라 `toheartgirl/happystudy-dev` 이슈 #9 댓글은 생략했습니다.
- SW 네트워크 우선(2초) 구조라 이미 설치된 PWA·APK는 앱을 한 번 새로고침하면 v13.1이 바로 적용됩니다. 캐시 이름이 `haru-block-v13-1`로 올라가 새 프리캐시가 완성된 뒤에만 전환됩니다.
