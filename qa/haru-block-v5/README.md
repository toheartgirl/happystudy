# ⏰ 하루 블록 (Haru Block) v2.3 / `haru-block-v5` — UI·사용성 완성도 다듬기 QA 기록 (2026-12-23)

**공개 PWA `https://toheartgirl.github.io/happystudy/haru-block/` · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` (⏰ alarm-clock.png)**
**로컬 검증 `v5_ui_qa` 64/64 + `v4_qa` 72/72 + `v3_regress` 88/88 + `main_qa` 150/150 + `back_qa` 35/35 + `family_qa` 34/34 + `visual_qa` 12/12 = 455/455 PASS · 콘솔 오류 0**
**라이브 검증 `live_check` 49/49 PASS · 배포 파일 11종 로컬=라이브 해시 일치 · SW `haru-block-v5` 등록(옛 v1~v4 캐시 없음) · 미니앱 동기화 완료**

## v5 변경 요약

### 1) 시간표 막대 시인성 & 밀도
- **짧은 블록(≤60분) compact 행 구성** — `.tl-block.short`로 위/아래 손잡이 행을 18px·28px로 줄이고 가운데 정보 영역을 42px→46px로 넓혀 15~30분 블록(방 정리 15분, 물·스트레칭 15분, 간식 20분 등)에서도 제목·시간·태그가 여유롭게 들어간다.
- **긴 제목 2줄 허용** — 제목 15자 이상은 `.long-title`로 2줄 줄바꿈(320px에서 `다개국어 — 중국어·일본어·스페인어`·`심화·서술형 & 오답 말로 설명하기` 잘림 0). 짧은 블록은 12~13.5px로 정밀 조정.
- **카테고리 배지/태그 가독성** — 카드 `.tag-chip`, 막대 `.tl-tag`, 손잡이 라벨, `지금`/`지금 %` 배지의 글자색을 `color-mix(과목색 52%, 잉크)`로 통일하고 틴트 배경에 1px 테두리를 더함. 10개 과목·활동(라이브/다크 모두) 실측 대비 **4.5:1 이상**(최저 놀이 4.6:1, 다크 6.2:1+).
- **NOW 기준선 개선** — 시간축 왼쪽에 `09:30` 알약+주황 점을 붙여 블록 제목과 겹치지 않게 정리. 기준선은 블록 배경 위·글자 아래(z-index)로 지나가고 진행 중 블록은 `.tl-block.now`로 은은한 그라데이션 진행 채움(`--prog:36%`)·테두리·그림자 강조. 시작 손잡이 오른쪽에 `지금 36%` 배지(손잡이 글자와 겹침 0).
- **카드 목록 진행 중 강조** — `.block-card.now`에 과목색 틴트 그라데이션·그림자·하단 3px 진행 바(`.card-prog`)를 추가하고 `지금` 알약을 고대비 틴트 알약으로 변경.

### 2) 편집·복사 시트 & 일과 요약 Polish
- **오늘의 수학 집중 카드** — `5시간 10분` 옆에 완료 배지 `0 / 5 블록 완료` 추가. 수학 막대는 5조각 라운드 캡슐로, 미완료는 은은한 틴트·완료는 진한 그라데이션+`✓` 체크 표시.
- **오늘 일과 비율 미니 바** — 깨어 있는 시간(취침 제외) 기준 `공부 8시간 20분 62%`(주황 그라데이션)와 `휴식·생활 5시간 10분 38%`(세이지 그린)를 컬러 스택 바로 시각화. 상단에 `깨어 있는 시간 13시간 30분`, 하단 범례에 분·% 표시, `role="img"` aria-label 제공.
- **편집·복사 시트 터치 영역 44px+** — 길이 스테퍼 `−/＋` 46×44px·컨테이너 52px, 길이 칩 5열 그리드(15~90분 9개, 각 44px), 과목 칩 52px, 학습 링크 칩 44px, 액션 버튼 48px, 입력칸 46~48px, `뒤 일정 자동 밀기` 행 56px. 가로 넘침 0.
- **편집 요약 스트립** — `🕒 08:25 – 09:05 · 40분 블록`을 과목 색 틴트 스트립으로 표시하고 과목을 바꾸면 색도 즉시 따라 바뀜.
- **복사본 추가 시트** — 기존 안내 1줄·기본 ripple 꺼짐·취소|저장 구조 유지, 복사본에서도 모든 터치 영역 44px+.

### 3) 원형 타이머 · 리얼 블랙 대기화면 가독성/대비
- **원형 타이머** — 중심 원 52%→56%, 안쪽 장식 링(`.tt-inner`) 추가, `/` 숫자 크기 확대(긴 시간 28~36px, 390px 32.7px). 상태 문구 `준비됐어요/집중하는 중…`을 `--ink-2` 12px로 올려 대비 5.38:1. 시작 버튼(브랜드 그라데이션)·완료 버튼(초록)은 어두운 글자로 바꿔 대비 4.5:1+(`btn-primary` #241006, `btn-done` #05170D). 버튼 높이 54px.
- **대기화면(저전력 검정/밝은 낮)** — 시계 `09:30:xx` 넘침 0(320px 포함), 남은 시간 32px·`tabular-nums`, 진행률 `36%` 알약. 검정 테마 보조 텍스트 `#9AA3B0`(대비 7.9:1), 낮 테마 보조 `#6E655B`·강조 `#D6531F`/`#209359`로 정리해 숫자·라벨·버튼 모두 실측 4.5:1+. 상단 칩 높이 44px.
- **공통** — `--brand-ink`(#B8431B / 다크 #FF9D72)를 도입해 탭 활성·되돌리기 활성·추천/정리 등 브랜드 글자 대비 확보, `--ink-3` 상향(#756D62).

### 4) 서비스워커
- `CACHE = 'haru-block-v5'`, `HB.version = '2.3'`. 네트워크 우선(2초 타임아웃·`cache:'no-store'`)·CODE_KEYS·정적 파일 캐시 우선 분기 유지, 활성화 시 옛 `haru-block-*` 캐시 정리.

## 배포 산출물 (`work/happystudy/haru-block/`)
| 파일 | 바이트 | sha256 |
|---|---:|---|
| `index.html` (v5 CSS 인라인 — 요약 비율·짧은/긴 블록·NOW·진행 강조·터치 44px) | 65,012 | `18fb470001b8c33a7957fbf8b86a37f5e98360f4582e5da1b9eafd0d8b0d4beb` |
| `app.js` (v2.3 — dayMix·mathCountPill·short/long-title·tl-now-tag·card-prog·tt-inner) | 178,181 | `e53eb1d8a38bf05e0b9ad05e1aeceb6153c92f8b92803d31570a2231e80a4960` |
| `sw.js` (캐시 **`haru-block-v5`** · 네트워크 우선 2초 · `cache:'no-store'`) | 4,147 | `e3daebe627b4a9a6dc5819c2d18698bb6541e999b2af4690b6dae292181894a7` |
| `phrases.js` (변경 없음) | 33,509 | `263807318433fe424b75b69d62b69ed7f89009cc05824b0d4407392f929b373d` |
| `manifest.webmanifest` (변경 없음) | 1,114 | `695950c56f4a6ab04281a3a25f8db6c3b5037e67063fe5ff1161d52742069ea0` |
| `vendor/peerjs.min.js` (변경 없음) | 92,865 | `ad5d8870d1e389914f9cba8d35be313c4327c69ee0a221e482e9bf7621136fe5` |
| `icons/icon-180.png` | 13,330 | `badbdce7c351d8f1f6223268ecb27ba3d87ea8bbb626b2def7c7f361754f4c8b` |
| `icons/icon-192.png` | 14,480 | `d57274b50ab6db25befd8901f1f24f77443dc0e3b7b2c5b57aa03a24a09067e9` |
| `icons/icon-512.png` | 39,057 | `77d6e3b2f13ae98e5d12ef00ceca88fcdb5d530c69ff51ef085709ff3f965c8c` |
| `fonts/pretendard-var.woff` | 186,916 | `39000cddb4df935a7a38f3de19ddf80e32e2b06cff47d5bd22b42f91f5107ec8` |
| `fonts/jua.woff` | 116,400 | `7556eb4845c217be07b0743abdbfb1abace3c9b0c92ec5cb0650bfafd5363db7` |

작업 전 백업: `work/backup/20261223-haru-block-v4/` (haru-block 전체 + qa-haru-block-v4 + mini-app-haru-block 사본)

## 검증 결과
| 스위트 | 결과 | 내용 |
|---|---|---|
| `v5_ui_qa.py` (신규) | **64/64 PASS** | 1 요약 카드(수학 완료 배지·체크 막대·일과 비율 62/38) / 2 편집·복사 시트 터치 44px+·요약 스트립·sticky / 3 막대 짧은/긴 블록 잘림 0·NOW 기준선·`.now` 강조·카테고리 대비 4.5:1+ / 4 타이머 숫자·대비 / 5 대기화면 검정·낮 대비 / 6 390·320·740×360 반응형 / 7 다크 모드 대비 |
| `v4_qa.py` (v4 기능 회귀, v5 이름 반영) | **72/72 PASS** | 상시 되돌리기 20단계·뒤 전체 당기기·빈틈 없이 위로 당기기·추천 덮어쓰기 Undo·v3 핵심 회귀 |
| `v3_regress.py` (v3 기능 회귀, v5 이름 반영) | **88/88 PASS** | sticky 액션 바·복사본 추가 시트·삭제 뒤 일정 당기기·SW 즉시 갱신(네트워크 우선/2초 폴백/캐시 우선) |
| `main_qa.py` (v1 회귀) | **150/150 PASS** | 일정·편집·드래그·막대·타이머·잔소리·가족·대기화면 전체 |
| `back_qa.py` (v2 회귀) | **35/35 PASS** | 안드로이드 뒤로가기 레이어 스택 |
| `family_qa.py` (v1 회귀) | **34/34 PASS** | 가족 P2P 프로토콜 |
| `visual_qa.py` (v1 회귀) | **12/12 PASS** | 다크·320·가로 화면 넘침 0 · 오프라인 캐시 `haru-block-v5` |
| `live_check.py` (라이브) | **49/49 PASS** | 11파일 해시 일치 · v5 요약/막대/편집/타이머 스모크 · SW v5 · 콘솔 오류 0 |

모든 로컬 테스트 390×844(반응형은 320×568·740×360 추가)·시계 고정, 콘솔/페이지 오류 0. 결과 JSON: `results-v5.json`, `results-v4.json`, `results-v3reg.json`, `results-main.json`, `results-back.json`, `results-family.json`, `results-visual.json`, `results-live.json`; 로그: `run-v5ui.log`, `run-v4.log`, `run-v3reg.log`, `run-main.log`, `run-back.log`, `run-family.log`, `run-visual.log`, `run-live.log`, `run-mini.log`.

## 주요 스크린샷 (`shots/`, read_file 육안 검수 완료)
- `v5-01-summary-top.png` — 390×844 상단: 진행 중 히어로 + 수학 완료 배지 `0 / 5 블록 완료` + **오늘 일과 비율 62% / 38% 미니 바**
- `v5-02-edit-sheet.png` · `v5-03-edit-bottom.png` — 편집 시트: 5열 길이 칩 44px+ · 과목 색 요약 스트립 `08:25 – 09:05 · 40분 블록` · sticky 액션 바
- `v5-04-copy-sheet.png` — 복사본 추가 시트: 안내 1줄·ripple 기본 꺼짐·취소|저장·터치 44px+
- `v5-05-bar-active.png` · `v5-06-bar-short.png` — **시간표 막대: NOW `09:30` 왼쪽 축·진행 중 `수학 개념·원리 탐구` 채움/테두리 + `지금 36%` 배지**, 15분 블록 compact
- `v5-07-card-active.png` — 카드 목록 진행 중 카드 강조·하단 진행 바
- `v5-08-timer-running.png` — 원형 타이머: 안쪽 링·`1:09:56` 확대·고대비 시작/완료 버튼
- `v5-09-stand-black.png` · `v5-10-stand-day.png` — 대기화면 저전력 검정/밝은 낮
- `v5-r-320-bar.png` · `v5-r-320-edit.png` · `v5-r-320-timer.png` · `v5-r-320-stand.png` — 320×568
- `v5-r-740x360-bar.png` · `v5-r-740x360-edit.png` · `v5-r-740x360-timer.png` · `v5-r-740x360-stand.png` — 가로 740×360
- `live-01-schedule.png` · `live-02-bar.png` · `live-09-edit-sticky.png` … `live-11-delete-pulled.png` — 라이브 배포 화면

## 배포 · 라이브 검증 (2026-12-23)
- 커밋 **`e7ebb4a20afabdf01306f3a38abe9b7502ee6b36`** (`toheartgirl <367353236+toheartgirl@users.noreply.github.com>`, `toheartgirl/happystudy` `main` 푸시 완료).
- **라이브 해시**: 배포 파일 11종 전부 로컬 = 라이브 일치.
- **`live_check.py` 49/49 PASS**: 라이브 HB.version 2.3 · 21블록/수학 5시간 10분 · v5 요약(0 / 5 · 일과 비율 13시간 30분 62%/38%) · 막대 `.now` 1개(수학 개념·원리 탐구·`지금 36%`·NOW 09:30 왼쪽 축·짧은 블록 compact 18개) · 편집 시트 터치 44px+·요약 스트립 · v4 기능(상시 ↩️·뒤 전체 당기기·빈틈 없이 위로 당기기·추천 Undo) · v3 회귀(sticky·복사본·삭제 당김) · 타이머 v5 · 뒤로가기 3종 · SW `haru-block-v5` 등록 & 옛 v1~v4 캐시 없음 · 콘솔 오류 0.
- **피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화**: `mini-apps/haru-block/`에 v5 파일(index.html·app.js·sw.js) 복사 후 `mini-app update` → `code: updated` (page + 9 files; `manifest.webmanifest`는 형식 정책상 제외 — 이전 버전과 동일). `mini-app pull`로 다시 받은 페이지 sha256 `18fb470001b8c33a…` = 원본과 일치 확인. 새 seen: `pjxZp41kyTWm98uUfIB6yD0AUHjdBJEpOmOGbUD0K3aI`.
