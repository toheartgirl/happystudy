### ⏰ 잔소리 스케줄러 v13.4 (v2.11.4 / `haru-block-v13-4`) — 🔔 알람·스케줄 퀵 제어 + 헤더·타이머 커스텀 SVG 통일(삼성 `⏸` 뭉개짐 수정)

`toheartgirl/happystudy` `main` 커밋 `01f8c21` 라이브 반영 완료 · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 유지 · 제목 `잔소리 스케줄러` 유지) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/
수정 전 백업: `work/backup/20261224-haru-block-v13-4/` · QA 기록: `work/happystudy/qa/haru-block-v13-4/` (`README.md`)

#### 1) 🔔 알람 · 스케줄 퀵 제어 시트 (`#17724`) — 헤더 알람 버튼 1탭
- 현정님: “앱알람설정 승인했어도 언제든 알람 간단하게 끌 수 있도록 아주 좋은 위치에 버튼 / 알람소리만 끄는거 말고 스케줄중지도 가능해야”
- **저장 키**: `hb:alarmControl:v1` `{ mode:'normal'|'mute'|'pause', scope:'block'|'today'|'tomorrow'|'date'|'manual', until: ISO|null, lockWithGate: boolean }` + `hb:pausedDates:v1` (`hb:*` 자동 백업/복원 포함)
- **모드 3종**
  1. `정상` — 스케줄·타이머·소리·진동·꺼진 화면 알람 모두 작동
  2. `알람 소리만 끔` — 스케줄·타이머는 그대로, **소리·TTS·진동·예약 알람(`native-alarm.js`)만 조용히**(알림 배너만 “소리 끔”으로 조용히 표시) · 기간 `지금 블록만`(진행 블록 끝 10:15, 없으면 오늘 하루) / `오늘 하루`(내일 00:00 자동 복귀) / `직접 다시 켤 때까지`
  3. `스케줄 일시중지` — **쉬는 날: 자동 알람·잔소리·진행 알림·예약 알람·공부 통계 누락 감점 전부 정지** · 기간 `오늘 하루 쉬기` / `내일까지 쉬기` / `날짜 지정(여행·아픈 날)` / `직접 다시 켤 때까지`
     - **`오늘` 탭 상단 `쉬는 날 · 스케줄 일시중지 중` 배너 + `다시 켜기`**, 카드 목록은 읽기 전용(흐리게 · pointer-events none · 체크/편집/드래그 무시)
     - 대기화면은 “🌴 쉬는 날 / 오늘은 푹 쉬어요 · --:-- 쉬는 날” · 타이머 탭 안내 띠 · 통계 달성률 계획 0(감점 제외) · 연속 기록 유지
- **하단 옵션**: `무음·중지 바꿀 때 보호자 확인` 토글(기본 OFF · 켤 땐 바로, mute/pause 변경과 끌 때 `openGate()` 곱셈 · 해제 20분 유지) · `앱 알람 권한·예약·테스트 설정` 1줄(네이티브 시트 오픈) · 시트 아이콘 전부 커스텀 SVG
- **native-alarm.js**: mute/pause(유효 기간 내)면 `buildSchedule()` → `[]` → `syncScheduleAlarms({items: []})` 로 **즉시 예약 전부 취소(cancelAll)**, `hb-alarm-control` 이벤트로 즉시 반영, normal 복귀 시 즉시 재예약 — 웹·모의 Capacitor 플러그인 양쪽 검증

#### 2) 직접 그린 커스텀 SVG로 헤더·타이머 컨트롤 통일 (`#17777` + 실기기 피드백)
- 현정님: **“맨 위의 아이콘들은 니가 직접 그려”** + 삼성 폰 스크린샷 **`⏸` 가 노란 네모 안 흰 막대로 뭉개짐**
- 헤더 `<header>` OS 이모지 **0**: 캘린더(`#calOpenBtn`, 오늘 날짜 숫자 `#calDateNum` 24 + 포인트 구분선) · 대기화면(`#standOpenBtn`, 모니터+시계바늘 SVG + `대기화면` 라벨) · 알람(`#alarmQuickBtn`: 정상 bell / 무음 bell+사선 amber / 일시중지 진한 이중 막대 · 브랜드 배경 `#1B0F08` 대비 5.76/8.07 · 권한 경고는 빨간 점 배지 9px) · 타이머 칩(`#topTimerBtn`, 스톱워치 SVG)
- 공통 규격 `viewBox 0 0 24 24` · `round` · `stroke-width 1.9` · `currentColor`(낮 `#26221D` / 밤 `#F3EEE6`) + 포인트 `--brand`(낮 `#EB6534` / 밤 `#FF8A58`)
- **타이머 컨트롤 전부 `currentColor` SVG**: `#timerStart`(`⏸ 일시정지` 이중 막대 `fill=currentColor stroke=none rx=1.5` / `▶ 시작` 재생 삼각형) · `#timerReset`(되돌리기 화살표) · `#timerDone`(체크) · 팝업·대기화면 컨트롤 동일 · 세그먼트 `🕒/✋` → 시계/슬라이더 SVG ·
- **`보정` 배지 위치**: `.ttr-badge{top:-7px;right:2px}` — 버튼 테두리·화면 밖 잘림 없음
- 남은 핵심 버튼 이모지까지 SVG 교체(`▶ 미리듣기`·`▶ 학습 페이지`·`▶ 지금 시작 멘트`·`🏆 칭찬 멘트`·네이티브 `🔔 5초 뒤 테스트 알람`·링크 `▶`)
- 헤더 412·390·360·320 × 낮·밤: 한 줄 69px · 겹침/넘침 0 · **시계 글자 끝↔버튼 실제 간격 12.0 / 18.7 / 45.0 / 26.3px** · 대기화면(stand-black) 켜고 끄기 정상

#### 3) 검증 — 로컬 **1054/1054** · 라이브 **86/86** PASS (콘솔/페이지 오류 0)
- 신규 `v13_4_qa.py` **151/151** (정적 11 · 헤더 SVG 4화면×2테마+stand-black 40 · 알람 퀵 제어 29 · 웹 알림 정지 6 · native 모의 8 · 타이머 SVG·배지 9 · 알람 시트 전체 대비 18 · 스크린샷)
- `full_audit_qa.py` **337/337** — 3화면(412×915·390×844·320×568) × 2테마 × (5탭 + 시트 18종: 알람 시트 normal/mute/pause-date 포함 + MUTE/PAUSED 오늘 탭 + 대기화면) + 04:21 6조합 = **162개 화면 상태**, 텍스트 WCAG 대비 **최저 4.51** 실패 0 · 넘침/잘림/겹침 0
- 회귀: `v13_3_qa` 63/63 · `v13_2_qa` 115/115 · `v13_1_qa` 90/90 · `v13_qa` 106/106 · `v12_timer_spotlight` 41/41 · `v12_time_backup_grip` 69/69 · `v12_native` 14/14 · `v11_voice_packs` 68/68 — 디자인 변경(알람 버튼 추가·SVG 아이콘·권한 빨간 점)에 맞춘 선택자/문자열만 최소 적응
- 라이브 `live_check.py` **86/86** — 13파일 sha256 일치 · CACHE `haru-block-v13-4` · 헤더 390/412밤/320 · 라이브 알람 흐름 전체(mute block/today/manual → 새로고침 보존 → 다시 켜기 → pause today/tomorrow/date/manual → 배너·읽기 전용·통계 → 보호자 확인 토글 ON/곱셈/OFF) · 시트 대비 light/dark · 타이머 SVG·배지·한 화면 · 04:21 정중앙 · 캘린더 3모드 · 10:00
- QA 중 발견·수정: 390 헤더 시계 10px 겹침(371~410 전용 규격) · 시트 `다시 켜기` 바인딩 누락 · 날짜 지정 시트 입력 초기값 · `updateTimerWidget` 이 SVG를 글자로 덮어쓰던 문제 · 같은 날 pause→resume 후 통계 계획 0 잔존 · 타이머 아이콘 14px · contrast_helper SVG text 예외
- 대표 스크린샷(직접 눈 검수 · `downloads/` 복사): `v134-01-header-normal-390.png`(헤더 SVG 클로즈업 합성 포함 · 단독 `v134-01b-header-svg-closeup-390.png`) · `v134-02-header-320.png` · `v134-03-alarm-sheet-light-390.png` · `v134-04-alarm-sheet-dark-390.png` · `v134-05-paused-today-390.png` · `v134-06-mute-header-412x915.png` · **`v134-07-timer-dark-412x915.png`**
- 참고: SVG는 벡터 경로라 기기 폰트와 무관하지만, 실제 삼성 폰·APK에서의 최종 육안 확인과 알림 소리 재생은 실기기 확인 항목입니다(`-auto` APK는 원격 로드라 새로고침 한 번이면 적용).
