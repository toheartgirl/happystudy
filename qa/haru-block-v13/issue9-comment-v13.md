### ⏰ 잔소리 스케줄러 v13 (v2.11 / `haru-block-v13`) — 5탭 개편(오늘·타이머·편집·잔소리·가족) + 프랭클린·아이젠하워 체크리스트 + 2.9-tts 네이티브 TTS 연동

현정님이 확정한 v13을 공개 라이브에 반영했습니다. (`v14` 다인 프로필은 다음 단계 · 기존 `hb:*` 데이터 키 100% 보존)

- **웹 (`toheartgirl/happystudy` `main`)**: `851a8aa` (toheartgirl)
  - 라이브: https://toheartgirl.github.io/happystudy/haru-block/ · `HB.version 2.11` · SW 캐시 `haru-block-v13` (13파일 sha256 로컬=라이브)
  - **5탭 구조**: 하단 `오늘 · 타이머 · 편집 · 잔소리 · 가족` (대기화면 탭 제거 → 헤더 `🖥️` 버튼으로 즉시 오픈 · `✕ 닫기`/뒤로가기로 원래 탭 복귀)
  - **① 오늘(첫 화면)**: 헤더(작은 날짜+큰 시각 12/24시 연동 · `📅` 캘린더 · `🖥️` 대기화면 · 원형 타임타이머 · `📱 앱 알람`은 권한 꺼짐 경고 때만) / **38px 한 줄 요약 바**(D-day 배지 → 디데이 목록 · 달성률 XX% → 공부 통계) / 체크리스트 **기본 펼침**(`▾/▸` 접기 상태 `hb:todosOpen:v1` 저장) / `• 지금` 스포트라이트(v12 얕은 원근감 · 첫 진입 정중앙 ±20px · `📍 지금으로` 유지)
  - **프랭클린 · 아이젠하워 체크리스트** (`hb:todos:v1:{date}` · 기존 `{text,done}` 자동 읽기)
    - 우선순위 4단계 **A(급·중요 🔴 지금 꼭) → C(급·덜중요 🟠 먼저 처리) → B(중요·여유 🔵) → D(여유 ⚪)** 자동 정렬 · 같은 등급 안 **A1/C1/B1 순번** · 맨 위 **🔥 오늘 꼭! Big 3**
    - 정렬: 미완료 → 오늘 마감(시각 빠른 순) → 우선순위 A→C→B→D → 완료/이월/취소는 아래로
    - 기한 7종(오늘/내일/날짜 지정/이번 주까지/이번 달까지/다음 달까지/없음) · **오늘만 완료 시각 선택**(v12 `#hbTimePicker` 재사용) → **`오늘 18:00까지` 진한 코랄 배지+왼쪽 막대**, 지난 시각은 빨간 **`⏰ 마감 지남`** · 비오늘 기한은 시간 없이 `내일`/`12/28까지`/`이번 주까지`/`이번 달까지`/`다음 달까지`
    - 프랭클린 상태 4종 순환 **○ → ✓ → → (내일로 이월 · 내일 목록에 사본) → ✕ → ○** · 항목 탭 편집 시트 · **🌙 밤 1분 정리**(안 끝난 A·오늘 항목 일괄 내일로 + 한 줄 회고 `hb:review:v1:{date}` → 공부 통계 `🌙 밤 정리 회고`에 최근 7일 표시)
  - **③ 편집(세팅 전용)**: `📊 시간표 막대 | 🧰 세팅 메뉴` 세그먼트 · 카드형 타일 13종(시간표 막대 편집 · 세트 관리·요일/날짜 배정 · 목표 계산기·자동 채우기 · 디데이 추가·관리 · 과목·활동 추가·관리 · 공부 통계 · 추천 일과 · 블록 추가 · 빈틈 없이 당기기 · 되돌리기 · 백업 내보내기·불러오기 · 밤 1분 정리 · 정리 메뉴) · 보호자 잠금 칩
  - **📅 헤더 캘린더 시트**: 월 그리드(오늘·선택·예약·디데이) · 날짜 선택 → 규칙/예약/디데이 상세 · 세트 예약 즉시 저장·해제 · 오늘/내일/다음 예약 빠른 이동
  - **슬림 드래그 핸들 중앙 정렬**: `.card-move-grip` 을 카드 전체 기준 `left:50%; translateX(-50%); bottom:2px` 로 배치 → 390/320 실측 `cardCenterX`–`handleCenterX` 오차 **0.0px** (v12에서 오른쪽 본문 컬럼 중앙이라 치우쳐 보이던 문제 수정)
- **2.9-tts 네이티브 TTS 연동** (`downloads/jansori-scheduler-debug-2.9-tts.apk` 의 `HaruAlarm.speak / stopSpeak / checkTts` 와 함께)
  - `app.js` `nativeTtsPlugin()`: Capacitor 네이티브일 때만 `HaruAlarm.speak({ text, lang, rate, pitch, flush: true })` 호출 · 이전 발음 정지·녹음 재생 시작 시 `stopSpeak()` · `ttsEnd` 리스너 1회 등록 · 실패(`res.ok===false`/catch) 시에만 `음성을 읽지 못했어요` 토스트 · `__hbLastSpoken.via='native-tts'`, `lang`, `nativeLangFallback`, `utteranceId` 기록. 일반 브라우저(PWA)는 기존 `speechSynthesis` 경로 그대로
  - `native-alarm.js`: `buildSchedule()` 각 알람 item에 `lang`·`rate`·`pitch`(`H.voiceConfig` 기준) · `scheduleSignature`에 `lang` 추가 · `onTestAlarm()` payload에 `lang/rate/pitch` 추가
  - 검증: 모의 `Capacitor.Plugins.HaruAlarm.speak/stopSpeak` 주입 시 `바로 듣기` · 52종 팩 `미리 듣기`(미국 영어 `en-US` · pitch 1.05)가 `speak({text,lang,rate,pitch,flush:true})` 정확 호출 · `stopSpeak` 호출 · `ttsEnd` 해제 · `"지원하지 않아요"` 토스트 0 · 웹은 `speechSynthesis` 유지 · `buildSchedule` item `lang/rate/pitch` · `onTestAlarm` payload `lang=en-US` 확인
- 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화 완료 · 수정 전 백업 `work/backup/20261224-haru-block-v13/` · QA 기록 `work/happystudy/qa/haru-block-v13/`
- 자체 검증: **로컬 298/298 · 라이브 30/30 PASS** · 콘솔/페이지 오류 0 · 390×844 / 320×568 가로 넘침 0
  - `v13_qa.py` **106/106** (5탭·오늘 화면·핸들 중앙·캘린더·대기화면·12/24시·체크리스트 정렬/기한/시간 선택기/편집/접기 저장/하위 호환/상태 순환/이월/밤 1분 정리/편집 탭/핵심 회귀/네이티브 TTS)
  - 핵심 회귀(v13 UI 진입 경로만 적응한 사본): `v12_time_backup_grip` 69/69 · `v12_timer_spotlight` 41/41 · `v12_native` 14/14 · `v11_voice_packs` 68/68
  - `live_check.py` 30/30 (13파일 sha256 · 버전 2.11 · 5탭 · 요약 바 · 체크리스트 · 스포트라이트 · 캘린더 · 편집 타일 · 타이머 토글 · 320 · 모의 네이티브 TTS)
- 대표 스크린샷(직접 눈 검수): `v13-01-today-390.png` · `v13-02-checklist-modal.png` · `v13-03-edit-tab-390.png` · `v13-04-today-320.png` · `v13-05-checklist-390.png` · `v13-06-night-review.png` · `v13-08-edit-bar.png` · `v13-09-stand.png`
- 참고: 구 v12 탭 구조를 전제한 오래된 전체 회귀(v3~v9 등)는 이번 5탭 개편으로 셀렉터가 달라 재실행하지 않았고, 위 핵심 회귀 4종 + 신규 v13 스위트로 검증했습니다. `2.9-tts` APK 설치 시 WebView TTS 미지원 토스트가 사라지고 기기 TTS 로 재생됩니다(구 `2.8-auto` APK 에서는 `speak` 가 없어 기존 웹 경로로 폴백).
