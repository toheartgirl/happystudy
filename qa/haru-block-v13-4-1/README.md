# 잔소리 스케줄러 v13.4.1 (v2.11.5 / haru-block-v13-4-1) QA 기록 — 2026-12-24

커밋 `ec84cee` (toheartgirl/happystudy `main`) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/ · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 sha256 동일 유지 · 제목 `잔소리 스케줄러` 유지 · 파일 11개 + 페이지 갱신)
수정 전 백업: `work/backup/20261224-haru-block-v13-4-1/` (haru-block 원본 · miniapp-before · miniapp-state-before/after)

## 필수 구현 2건 (모두 반영)

### 1) `2.10-ringer` 웹 토글 연결 — `haru-block/native-alarm.js`
- `앱 알람 권한·예약·테스트 설정` 시트(헤더 알람 → `앱 알람 권한·예약·테스트 설정` 1줄)에 **`휴대폰 무음/진동 모드 따르기 (기본 켜짐)`** 토글 행 추가
  - `HaruAlarm.getRespectRingerMode()` / `HaruAlarm.setRespectRingerMode({ enabled: boolean })`(2.10-ringer APK `versionCode 30` · `feat/haru-block-android` `dd46029`) 연동 · `getPermissionStatus`의 `respectRingerMode`·`ringerMode`·`alertMode`도 반영
  - **현재 폰 벨소리 상태**를 토글 옆에 칩으로 표시: **`벨소리` / `진동` / `무음`**
  - **실제 동작 안내**를 한눈에:
    - 켜짐 · 벨소리 → **`정상 알림 + 목소리`** (알림음·진동·부모 목소리 정상)
    - 켜짐 · 진동 → **`진동 + 배너만`** (소리·목소리 없이 진동과 알림 배너만)
    - 켜짐 · 무음 → **`조용한 배너만`** (소리·진동·목소리 없이 알림 배너만)
    - 꺼짐 → **`무음모드에서도 울림`** (휴대폰이 무음·진동이어도 기상 알람처럼 소리와 목소리로 울림)
  - 토글 1탭 → `setRespectRingerMode({ enabled: next })` 호출, 성공 시 반환값으로 상태·안내 즉시 갱신 + `hnToast`(`휴대폰 무음/진동 모드를 따라요` / `무음모드에서도 울려요`)
  - **오류 방어**: `setRespectRingerMode` 없음/throw/reject 시 상태를 바꾸지 않고 `role="alert"` 인라인 오류(“무음/진동 설정을 바꾸지 못했어요. 잠시 뒤 다시 시도해 주세요.”), busy 중 중복 탭 방지, 재시도 성공
  - **구버전 APK 안전 건너뛰기**(2.9 이하): 메서드 없음/`unimplemented` reject 모두 조용히 catch → 토글 행 숨김, 기존 권한 3행·테스트 버튼 그대로, 콘솔/페이지 오류 0
  - **커스텀 SVG 아이콘**: `viewBox 0 0 24 24` · `stroke-width 1.9` · `round` — 휴대폰 + 양쪽 진동 파형, `currentColor`(브랜드 잉크 `--brand-ink`), **새 OS 이모지 0**
  - **스위치**: 48×44px 터치 타깃(`::before` 트랙 30px 높이 · `::after` 노브 23px) · OFF `--ink-3` 트랙 / ON `--brand-ink` 트랙 · 노브 `--card` · 트랙↔행 배경·노브↔트랙 대비 **낮 5.14/5.44(ON) · 4.81/5.10(OFF) · 밤 7.75/8.23(ON) · 5.02/5.33(OFF)** (≥ 3.0)
  - 시트 열림·부팅·가시화·포커스·시트 열린 중 2.5초마다 `refreshRinger()`로 폰 상태 변화를 따라감(변할 때만 다시 그림)
  - 시트 나머지 텍스트도 **낮 최저 4.61 · 밤 최저 4.58**(≥ 4.5) — QA 중 기존 시트의 `✓ 켜짐` 배지(`--green` on `--green-soft`, 2.97)와 요약 문구(`--ink-3` on `--brand-soft`, 4.34)가 기준 미달이던 것을 `--green-ink` / `--ink-2`로 보정

### 2) 토스트 ↔ 우하단 `지금으로` 버튼 겹침 수정 — `haru-block/index.html`
- 원인: `.toast`(z 85 · `bottom: 탭바+14px`)와 `.now-jump`(z 36 · `bottom: 탭바+12px` · 높이 44px)가 같은 하단 띠에 있어, 일시중지 토스트(`오늘 하루는 쉬는 날 — 스케줄을 멈췄어요`)가 뜬 채 `지금으로` 칩이 보이면 2~3초 겹쳤음
- 수정: **`#nowJump.show ~ .toast{bottom:calc(var(--tabbar-h) + env(safe-area-inset-bottom) + 66px)}`**
  - `지금으로` 보일 때만 토스트를 칩 위로(`44px + 간격 10px + 기존 12px`), 칩이 숨겨지면 토스트는 원래 자리(78px = 탭바 64 + 14)로 복귀
  - **실측**: `390×844` · `320×568` · `412×915` · `390 밤` 모두 **겹침 면적 0.00px² · 세로 간격 10.0px** · 가로 넘침 0 · 토스트 대비 4.64(낮) / 5.33(밤)

### 버전
- `HB.version = "2.11.5"` · `sw.js CACHE = "haru-block-v13-4-1"` · `app.js` 백업 안내 문구 `v2.11.5`
- 수정 파일: `haru-block/native-alarm.js` (+CSS·토글 행·함수) · `haru-block/index.html` (토스트 CSS 1줄) · `haru-block/app.js` (버전 2곳) · `haru-block/sw.js` (캐시명)

## 검증 결과 — 로컬 **1097/1097** · 라이브 **107/107** PASS (콘솔/페이지 오류 0)

| 스위트 | 결과 | 비고 |
|---|---|---|
| `v13_4_1_qa.py` (신규) | **43/43** | A 정적 10 · B 무음/진동 토글 18(모의 2.10 · 무음/진동/벨소리 상태 · OFF/ON 호출 · reject 방어 · 시트 열린 채 상태 변경 · 구버전 2종 · 320/390/412 · 낮밤 대비·스위치 대비) · C 토스트↔지금으로 겹침 8(3화면+밤 · 칩 숨김 뒤 원위치 · 토스트 대비) · D 대표 스크린샷 7 |
| `full_audit_qa.py` (회귀) | **337/337** | 162개 화면 상태 · 텍스트 WCAG 대비 최저 4.51 · 넘침/잘림/겹침 0 |
| `v13_4_qa.py` (회귀) | 151/151 | 알람·스케줄 퀵 제어 · 헤더 SVG · 타이머 SVG |
| `v13_3_qa.py` (회귀) | 63/63 | 새 목소리 · 보호자 확인 키패드 |
| `v13_2_qa.py` (회귀) | 115/115 | 스포트라이트 정중앙 · 타이머 한 화면 |
| `v13_1_qa.py` (회귀) | 90/90 | 스포트라이트 겹침·여백 |
| `v13_qa.py` (회귀) | 106/106 | 5탭 개편 |
| `v12_timer_spotlight_qa_v13.py` | 41/41 | 타이머 동기화·스포트라이트 |
| `v12_time_backup_grip_qa_v13.py` | 69/69 | 시간 선택기·백업·그립 |
| `v12_native_qa_v13.py` | 14/14 | 네이티브 권한·시트 |
| `v11_voice_packs_qa_v13.py` | 68/68 | 52종 말투 팩 |
| `live_check.py` (라이브) | **107/107** | 13파일 sha256 일치 · CACHE `haru-block-v13-4-1` · 버전 2.11.5 · 라이브 토스트↔지금으로 4조합 겹침 0px/간격 10px · 라이브 2.10 모의 토글(낮·밤 OFF/ON·대비 4.61/4.58) · 구버전 숨김 · 기존 라이브 전체 회귀(헤더 SVG·알람 흐름·타이머·04:21 정중앙·캘린더·10:00) |

## 미니앱 동기화
- `mini-apps/haru-block` ← `work/happystudy/haru-block` 7파일 동기화(index.html `<title>잔소리 스케줄러</title>` 한 줄만 유지) → `mini-app update 8f1669e3-5932-4d69-bdf2-e51f201eb20f`
- 저장값 5개 before/after **sha256 5/5 동일** (`hb:sched:v1:weekend` `8fcc1f27…`, `semester` `c394c191…`, `vacation` `8edde2e4…`, `homeschool` `a28e4ef3…`, `hb:fired:v1:homeschool:2026-12-23` `a9e03e74…`) · 제목 `잔소리 스케줄러`·아이콘 ⏰ 유지

## 대표 스크린샷 (직접 눈 검수 · `downloads/` 복사)
- `downloads/v1341-01-toast-nowjump-390.png` — 일시중지 토스트(겹침 0) + 우하단 `지금으로` 칩
- `downloads/v1341-02-ringer-sheet-light-390.png` — 앱 알람 설정 시트의 `휴대폰 무음/진동 모드 따르기 (기본 켜짐)` · 지금 벨소리 → 정상 알림 + 목소리
- QA 폴더 추가본: `v1341-03-ringer-off-light-390.png`(끄기: 무음모드에서도 울림) · `v1341-04-ringer-sheet-dark-390.png`(밤·무음: 조용한 배너만) · `v1341-05-ringer-sheet-320.png` · `v1341-06-toast-nowjump-320.png` · `v1341-07-toast-nowjump-412.png` · 라이브 `v1341-20-live-toast-nowjump-390.png` · `v1341-21-live-ringer-sheet-light-390.png`

## 참고 · 남은 실기기 확인
- `2.10-ringer` APK의 실제 폰 무음·진동·벨소리 모드별 알림음/진동/목소리 재생, 방해금지(DND) 환경은 **실기기 확인 필요**(정적·빌드·모의 플러그인 검증까지만 수행).
- 웹 토글은 APK `server.url` 원격 로드라 **2.10-ringer APK로 덮어 설치 후 새로고침 한 번**이면 적용되며, 기본값이 `respect_ringer_mode=true`라 설치 직후에도 이미 무음 모드가 지켜짐.
