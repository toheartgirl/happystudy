# 잔소리 스케줄러 v13.4 (v2.11.4 / haru-block-v13-4) QA 기록 — 2026-12-24

커밋 `01f8c21` (toheartgirl/happystudy `main`) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/ · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 유지 · 제목 `잔소리 스케줄러` 유지 · 파일 11개 + 페이지 갱신)
수정 전 백업: `work/backup/20261224-haru-block-v13-4/` (haru-block 원본 · miniapp-before · miniapp-state · pre.sha256)

## 필수 구현 2건 (모두 반영)

### 1) 맨 위 고정 헤더 아이콘 전체 — 직접 그린 커스텀 SVG로 통일 (`#17777`)
- 현정님: **“맨 위의 아이콘들은 니가 직접 그려”**
- **헤더에서 OS 이모지(`📅` `🖥️` `⏱`) 완전 제거** — `<header>` 안에 이모지 0
- **`viewBox="0 0 24 24"` · `stroke-linecap/linejoin="round"` · `stroke-width="1.9"` · `currentColor`(낮 `#26221D` / 밤 `#F3EEE6`) + 포인트(`--brand`: 낮 `#EB6534` / 밤 `#FF8A58`)** 세트
  - **캘린더(`#calOpenBtn`)**: 미니멀 달력 SVG(상단 링 2개 + 오늘 날짜 숫자 `#calDateNum` 8.6px = 24 · 하루가 바뀌면 tickUI가 갱신 · 구분선 포인트 톤)
  - **대기화면(`#standOpenBtn`)**: 모니터/거치대 + 시계바늘(포인트) SVG + 아래 **`대기화면`** 라벨 유지
  - **알람/중지(`#alarmQuickBtn`)**: 상태별 3종 SVG 전환 + 권한 경고 빨간 점 배지
    - `normal`: bell(아래 clapper 포인트) / `mute`: bell + 사선(차분한 amber `#7A5210`·밤 `#F2BB4B`, gold-soft 타일) / `pause`: **선명한 이중 막대 SVG**(브랜드 배경 · `#1B0F08` 막대 · 대비 5.76 낮 / 8.07 밤)
    - 권한 꺼짐 경고: `#alarmQuickBtn.perm-warn::after` 작은 빨간 점 9px로만 표시(옛 헤더 `📱 앱 알람` 글자 버튼은 항상 숨김 · 진입점은 `⋯ 정리`·`잔소리` 탭·퀵 제어 시트 유지)
  - **타이머 칩(`#topTimerBtn`)**: 안쪽 스톱워치 아이콘도 같은 1.9px·round SVG로 통일
- **412·390·360·320 전 화면 × 낮·밤**: 헤더 한 줄(`69px`) · 4개 버튼 폭/높이(높이 44+) · 겹침 0 · 넘침 0 · **시계 글자 끝 ↔ 첫 버튼 실제 간격 18.7 / 12.0 / 45.0 / 26.3px (≥6)**
- 371~410px 전용 규격 추가(추가 버튼으로 좁아진 390에서 시계 글자가 버튼 밑으로 들어가던 10px 겹침 수정): `.now-clock 28px` · `.top-timer min-width 112px` · `.topbar gap 8px`, ≤370 36~38px 컴팩트, ≤330 추가 축소

### 2) 언제든 1탭으로 끄는 `🔔 알람 · 스케줄 퀵 제어` 시트 (`#17724`)
- 현정님: **“앱알람설정 승인했어도 언제든 알람 간단라게 끌 수 있도록 아주 좋은 위치에 버튼 넣어줘 / 알람소리만 끄는거 말고 스케줄중지도 가능해야할것 같은데 아이디어 내서 해결해”**
- 진입점: 헤더 **알람 아이콘 버튼(`#alarmQuickBtn`)** — 1탭으로 시트 열림(상태가 버튼 색·아이콘으로 바로 보임)
- **저장 키**: `hb:alarmControl:v1` `{ mode: 'normal'|'mute'|'pause', scope: 'block'|'today'|'tomorrow'|'date'|'manual', until: ISO|null, lockWithGate: boolean }` + `hb:pausedDates:v1`(쉬는 날 날짜 목록 — 통계 감점 제외) — 둘 다 `hb:*` 자동 백업/복원에 포함
- **모드 3종**
  1. **`정상`** — 스케줄·타이머·소리·진동·꺼진 화면 알람 모두 작동
  2. **`알람 소리만 끔`** — 스케줄·타이머는 그대로 흐르고 **소리·TTS·진동·예약 알람(`native-alarm.js`)만 조용히**. 기간: `지금 블록만`(진행 중 블록 끝 시각 · 없으면 오늘 하루로 안내) / `오늘 하루`(내일 00:00 자동 복귀) / `직접 다시 켤 때까지`
  3. **`스케줄 일시중지`** — **쉬는 날: 자동 알람·잔소리·진행 알림·공부 통계 누락 감점까지 전부 정지**. 기간: `오늘 하루 쉬기` / `내일까지 쉬기` / `날짜 지정(여행·아픈 날)` / `직접 다시 켤 때까지`
     - **`오늘` 탭 상단에 `쉬는 날 · 스케줄 일시중지 중` 배너 + `다시 켜기` 버튼**, 기존 카드 목록은 읽기 전용(`.ac-readonly` · opacity .52 · pointer-events none · 카드 체크/편집/드래그 무시)으로 흐리게 유지
     - 대기화면도 “🌴 쉬는 날 / 오늘은 푹 쉬어요” + 타이머 `--:-- 쉬는 날` · 컨트롤 비활성, 타이머 탭 상단에 안내 띠
- **하단 옵션**: **`무음·중지 바꿀 때 보호자 확인` 토글**(기본 OFF — 켤 때는 바로, 끌 때와 mute/pause 변경은 `openGate()` 곱셈 통과 · 해제 후 20분 유지) · **`앱 알람 권한·예약·테스트 설정` 1줄**(네이티브 `native-alarm.js` 시트 오픈 · 웹에서는 APK 안내) · 닫기
- 시트 안 모든 아이콘도 커스텀 SVG(bell·bellOff·pauseBars·shield·phone·chevron·reset·check) · OS 이모지 0
- `until` 이 지나면 로드/틱에서 자동 normal 복귀 · 새로고침 보존 · `다시 켜기` 1탭 복귀 · **다시 켜면 오늘 pausedDates 해제**(지난 쉬는 날 기록만 유지)
- **`native-alarm.js` 연동**: `alarmControlBlocking()` 이 mute/pause(유효 기간 내)면 `buildSchedule()` → `[]` → `syncScheduleAlarms({items: []})` 로 **이전 예약 전부 취소(cancelAll)**. `hb-alarm-control` 이벤트를 받아 **즉시** `syncNow(true)`, `normal` 복귀 시 즉시 재예약. 웹(플러그인 없음)과 모의 Capacitor 플러그인 양쪽 검증
- **통계**: 쉬는 날은 `statsPlanOfDay` 계획 0 → 달성률 누락 감점 제외, `statsStreak` 쉬는 날 건너뛰어 연속 기록 유지

### 추가 (현정님 실기기 삼성 스크린샷 긴급 피드백)
- 삼성 안드로이드 폰에서 `⏸` 가 노란 네모 안 흰 막대로 렌더링돼 주황 `btn-primary` 위에서 뭉개지던 문제 →
  - **타이머 컨트롤 버튼 전부 `currentColor` 커스텀 SVG**: `#timerStart`(`⏸ 일시정지` = 이중 세로 막대 `fill="currentColor" stroke="none" rx=1.5` / `▶ 시작` = 둥근 재생 삼각형), `#timerReset`(`↺` = 둥근 되돌리기 화살표 stroke 2), `#timerDone`(`✓` = 체크 stroke 2.5) · **팝업 타이머·대기화면 컨트롤(`#stStart/#stPlus/#stDone`)도 동일**
  - 타이머 모드 세그먼트 `🕒 원래 시간`→시계 SVG, `✋ 내 타이머`→슬라이더 SVG, `🛠 보정`→슬라이더 SVG
  - 헤더 `보정` 배지: `.ttr-badge{top:-7px;right:2px}` — 버튼 테두리·화면 밖으로 잘리지 않음
  - 앱 전체 핵심 제어 버튼 이모지 점검: `▶ 미리듣기`·`▶ 학습 페이지 열기`·`▶ 지금 시작 멘트`·`🏆 칭찬 멘트`·네이티브 `🔔 5초 뒤 테스트 알람`·링크 `▶` 까지 SVG로 교체 (`⏸ ↺ 🔔 5초 뒤` 잔존 0)

## 검증 결과 — 로컬 **1054/1054** · 라이브 **86/86** PASS (콘솔/페이지 오류 0)

| 스위트 | 결과 | 비고 |
|---|---|---|
| `v13_4_qa.py` (신규) | **151/151** | A 정적 11 · B 헤더 SVG 4화면×2테마 + stand-black 40 · C 알람 퀵 제어 29 · D 웹 알림 정지 6 · E native 모의 8 · F 타이머 SVG·배지 9 · G 알람 시트 전체 대비 18 · H 대표 스크린샷 |
| `full_audit_qa.py` (확장) | **337/337** | 3화면 × 2테마 × (5탭 + 시트 18종 + MUTE/PAUSED 오늘 탭 + 대기화면) + 04:21 6조합 = **162개 화면 상태** · 텍스트 WCAG 대비 **최저 4.51**(기준 4.5) 실패 0 · 넘침/잘림/겹침 0 |
| `v13_3_qa.py` (회귀) | 63/63 | 새 목소리·보호자 확인 키패드 회귀 |
| `v13_2_qa.py` (회귀) | 115/115 | 스포트라이트 정중앙·타이머 한 화면·헤더 라벨 / D.01은 커스텀 SVG 아이콘(+320 최소폭 36) 허용으로 적응 |
| `v13_1_qa.py` (회귀) | 90/90 | 스포트라이트 겹침·여백·그립 |
| `v13_qa.py` (회귀) | 106/106 | 5탭·체크리스트·캘린더 / A.10 헤더 4버튼(알람 퀵 제어 포함)으로 적응 · H.04 세그먼트 글자 이모지 제거 반영 |
| `v12_timer_spotlight_qa_v13.py` | 41/41 | 타이머 동기화·스포트라이트 / 시작·일시정지 글자만 검증으로 적응 |
| `v12_time_backup_grip_qa_v13.py` | 69/69 | 시간 선택기·백업·슬림 그립 |
| `v12_native_qa_v13.py` | 14/14 | 권한 경고를 `#alarmQuickBtn` 빨간 점(perm-warn 9px)으로, 퀵 제어 시트 경유 네이티브 시트 열림으로 적응 |
| `v11_voice_packs_qa_v13.py` | 68/68 | 52종 말투 팩 회귀 |
| `live_check.py` (라이브) | **86/86** | 13파일 sha256 일치 · CACHE `haru-block-v13-4` · 헤더 390/412밤/320(실제 글자 간격 18.7/12.0/24.3 · 이모지 0) · 라이브 알람 흐름 전체(mute block/today/manual → 새로고침 보존 → 다시 켜기 → pause today/tomorrow/date/manual → 배너·읽기 전용·통계 → 보호자 확인 토글 ON/곱셈/OFF) · 알람 시트 대비 light/dark 3상태 · 타이머 SVG·배지·한 화면 · 04:21 정중앙 390/412/320 · 캘린더 3모드 · 10:00 회귀 |

## 구현·QA 중 발견해 즉시 수정한 결함
1. **[P1] 390px 헤더 시계 글자 ↔ 캘린더 버튼 10px 겹침** — 알람 버튼이 늘며 `.topbar-clock` 상자(65.5px)가 줄어 `10:00`(85.5px) 글자가 버튼 밑으로 들어감 → 371~410px 전용 규격(28px 시계·112px 타이머·gap 8) → 실제 글자 간격 18.7px. QA에 **Range 기반 실제 글자 끝 간격 측정** 추가
2. **[P1] 알람 시트 `#acResumeBtn` 이벤트 바인딩 누락** → 다시 켜기 1탭이 동작하지 않던 문제 수정
3. **[P2] pause·날짜 지정 상태에서 시트 날짜 입력이 오늘로 표시** → `acEndDate()`로 초기화(12/27 표시)
4. **[P1] 타이머 시작/일시정지 버튼이 매 틱마다 글자만으로 덮어써 SVG 아이콘 사라짐** — `updateTimerWidget` 이 `timerMainBtnLabel` 의 textContent를 넣던 것 → `timerMainBtnHTML` innerHTML로 수정
5. **[P1] 같은 날 일시중지→다시 켜기 후 오늘 통계 계획이 0으로 남음** → 다시 켤 때 오늘·앞으로의 `pausedDates` 해제(`unmarkPausedFrom`), 지난 쉬는 날 기록만 보존
6. **[P2] ≤370px 타이머 칩 아이콘 14px** → 16px 유지(≥16 기준)
7. **[QA] `contrast_helper` 가 SVG `<text>`(캘린더 날짜 숫자)의 `innerText` undefined 로 예외** → SVG 내부 요소 제외로 수정
8. 대표 스크린샷에서 토스트가 배너/시트를 가리던 것 → 토스트 사라진 뒤 캡처

## 대표 스크린샷 (모두 직접 `read_file` 눈 검수 · `downloads/` 에도 복사)
- `shots/v134-01-header-normal-390.png` (+ `v134-01-header-closeup-390.png` — `downloads/v134-01-header-normal-390.png` 는 전체 화면 + 헤더 SVG 클로즈업 합성본, 클로즈업 단독 `downloads/v134-01b-header-svg-closeup-390.png`)
- `shots/v134-02-header-320.png` — 320×568 헤더 한 줄(달력 24·대기화면·종·타이머)
- `shots/v134-03-alarm-sheet-light-390.png` — 알람 · 스케줄 퀵 제어 시트(낮 · 정상)
- `shots/v134-04-alarm-sheet-dark-390.png` — 밤 모드 · 일시중지/날짜 지정 12/27 펼침
- `shots/v134-05-paused-today-390.png` — 쉬는 날 배너 + 흐린 읽기 전용 카드 · 헤더 일시중지 버튼
- `shots/v134-06-mute-header-412x915.png` — 412×915 무음(amber bell-off) 헤더 · `v134-06b-mute-header-closeup-412.png`
- `shots/v134-07-timer-dark-412x915.png` — 412×915 밤 타이머 실행 중: `⏸` 대신 선명한 이중 막대 SVG + `보정` 배지(right 2px)
- 그 외 QA 자동 캡처 28장(`v134-15-paused-today-dark-412x915.png`, `v134-20~31-live-*`, `v134-05-mute-today-390.png` 등)

## 실행 방법
```
cd work/happystudy/qa/haru-block-v13-4
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_4_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 full_audit_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_3_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_2_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_1_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_timer_spotlight_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_time_backup_grip_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_native_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v11_voice_packs_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 live_check.py
```

## 메모
- SW 네트워크 우선(2초) 구조라 이미 설치된 PWA·`-auto` APK는 새로고침 한 번이면 v13.4가 적용됩니다. 캐시 이름 `haru-block-v13-4`.
- 미니앱 `mini-apps/haru-block` 은 `<title>잔소리 스케줄러</title>` 한 줄만 원본과 다르게 유지, 나머지 11파일은 원본과 sha256 일치. 저장값 5개(`hb:sched:v1:*` 4 + `hb:fired:v1:homeschool:2026-12-23`) before/after sha256 동일.
- SVG 아이콘은 기기 폰트가 아니라 벡터 경로(`currentColor`)로 그리므로 삼성 폰 `⏸` 뭉개짐이 원천 차단됩니다. 실제 삼성 폰·APK 실기기에서 최종 육안 확인은 실기기 확인 항목입니다(네이티브 `-auto` 빌드는 원격 로드, 내장 방식 APK는 재빌드 필요).
- 녹음·알림 예약의 실제 소리 재생은 그대로 실기기 확인 항목이며, 본 QA는 웹 오디오 스파이(`speechSynthesis.speak`·`navigator.vibrate`)와 모의 Capacitor `HaruAlarm` 플러그인으로 호출 여부를 검증했습니다.
