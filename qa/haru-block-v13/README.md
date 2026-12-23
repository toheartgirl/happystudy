# 잔소리 스케줄러 v13 (v2.11 / haru-block-v13) QA 기록 — 2026-12-24

커밋 `851a8aa` (toheartgirl/happystudy `main`) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/ · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화
수정 전 백업: `work/backup/20261224-haru-block-v13/` (haru-block v12 원본 · miniapp-before · pre.sha256)

## v13 변경 (현정님 확정 사양 + 스티어링 2건)
1. **5탭 구조 전면 개편**: 하단 `오늘 · 타이머 · 편집 · 잔소리 · 가족` (대기화면 탭 제거 → 헤더 🖥️ 버튼으로 오픈, `✕ 닫기` 버튼/뒤로가기로 복귀). 기존 `hb:*` 데이터 키 100% 보존(v14 다인 프로필은 다음 단계).
2. **오늘(첫 화면)**: 상단 헤더(작은 날짜+큰 시각 12/24시 연동 · 📅 캘린더 · 🖥️ 대기화면 · 원형 타임타이머 · 📱 앱 알람은 권한 꺼짐 경고 때만) / **38px 한 줄 요약 바**(D-day 배지 → 디데이 목록, 달성률 XX% → 공부 통계) / **체크리스트 기본 펼침**(`▾/▸` 접기 상태 `hb:todosOpen:v1` localStorage 저장) / **• 지금 스포트라이트**(v12 원근감·정중앙 착지·📍 지금으로 유지).
3. **프랭클린 · 아이젠하워 체크리스트** (`hb:todos:v1:{date}` · 기존 `{text,done}` 하위 호환)
   - 우선순위 4단계 **A(급·중요 🔴 지금 꼭) → C(급·덜중요 🟠 먼저 처리) → B(중요·여유 🔵) → D(여유 ⚪)** 자동 정렬, 같은 등급 안 **A1·C1·B1 순번** 배지, 맨 위 **🔥 오늘 꼭! Big 3** 강조.
   - 정렬: 미완료 → 오늘 마감(시각 빠른 순) → 우선순위 A→C→B→D → 완료/이월/취소는 아래로.
   - 기한 7종(오늘/내일/날짜 지정/이번 주까지/이번 달까지/다음 달까지/없음). **오늘만 완료 시각 선택**(v12 `#hbTimePicker` 재사용 · kicker "완료 시각 고르기") → **`오늘 18:00까지` 진한 코랄 배지 + 왼쪽 막대**, 지난 시각은 빨간 **`⏰ 마감 지남`**. 비오늘 기한은 시간 없이 `내일`/`12/28까지`/`이번 주까지`/`이번 달까지`/`다음 달까지`만.
   - 프랭클린 상태 4종 탭 순환 **○ 할 일 → ✓ 완료 → → 내일로 이월(내일 목록에 사본) → ✕ 취소 → ○**. 항목 탭 → 편집 시트(텍스트·우선순위·기한·시각·삭제).
   - **🌙 밤 1분 정리**: 안 끝난 A등급·오늘 항목 한 번에 내일로 보내기 + 한 줄 회고 저장(`hb:review:v1:{date}`) → `편집 → 공부 통계`의 `🌙 밤 정리 회고`에 최근 7일 표시.
4. **편집 탭(세팅 전용)**: `📊 시간표 막대 | 🧰 세팅 메뉴` 세그먼트 · 세트 칩/규칙 칩 · 보호자 잠금 칩 · **카드형 타일 13종**(시간표 막대 편집 · 세트 관리·요일/날짜 · 목표 계산기·자동 채우기 · 디데이 추가·관리 · 과목·활동 추가·관리 · 공부 통계 · 추천 일과 · 블록 추가 · 빈틈 없이 당기기 · 되돌리기 · 백업 내보내기·불러오기 · 밤 1분 정리 · 정리 메뉴). 막대 도구(＋ 블록 추가 · 되돌리기 · 추천 일과 · 빈틈 당기기 · ⋯ 정리 · 뒤 일정 밀기 · 시작/길이/이동 손잡이) 유지.
5. **📅 헤더 캘린더 시트**: 월 그리드(오늘·선택·예약·디데이 표시) · 날짜 선택 → 그날 규칙/예약/디데이 상세 · 세트 예약 즉시 저장·해제 · 오늘/내일/다음 예약 빠른 이동 · 날짜별 예약 관리 이동.
6. **2.9-tts 네이티브 TTS 브리지** (스티어링):
   - `app.js` `nativeTtsPlugin()` — Capacitor 네이티브일 때만 `HaruAlarm.speak({ text, lang, rate, pitch, flush: true })` · 이전 발음/녹음 재생 시작 시 `stopSpeak()` · `ttsEnd` 리스너 1회 등록 · 실패(`res.ok===false`/catch)에만 `음성을 읽지 못했어요` 토스트 · `__hbLastSpoken.via='native-tts'`, `lang`, `nativeLangFallback`, `utteranceId` 기록. 일반 브라우저는 기존 `speechSynthesis` 경로 그대로.
   - `native-alarm.js` — `buildSchedule()` 알람 item에 `lang`·`rate`·`pitch` (`H.voiceConfig` 기준) · `scheduleSignature`에 `lang` 추가 · `onTestAlarm()` payload에 `lang/rate/pitch` 추가 · 헤더 경고 배지 표시 시 `body.hn-warn-on`(좁은 화면 헤더 보호).
7. **슬림 드래그 핸들 카드 전체 기준 정중앙** (스티어링): `.card-move-grip{position:absolute;left:50%;bottom:2px;transform:translateX(-50%)}` · `.block-card` 하단 24px · 390/320에서 `cardCenterX`–`handleCenterX` 오차 **0.0px** (≤2px 통과).
8. SW 캐시 **`haru-block-v13`**, `HB.version = "2.11"`, manifest 설명 갱신, `.block-card` 스포트라이트 원근감 유지.

## 자체 검증 (로컬 298/298 · 라이브 30/30 · 콘솔/페이지 오류 0 · 390/320 가로 넘침 0)
| 스위트 | 결과 |
|---|---|
| `v13_qa.py` — A 정적·5탭 11 · B 오늘 화면·핸들 중앙 14 · C 캘린더·대기화면·12/24시 14 · D 체크리스트 정렬·기한·시간선택기·편집 16 · E 접기 저장·하위 호환 8 · F 상태 순환·이월·밤 정리 9 · G 편집 탭 12 · H 핵심 회귀 9 · I 2.9-tts 네이티브 TTS 13 | **106/106** |
| `v12_time_backup_grip_qa_v13.py` (v12 시간선택기·백업·슬림 그립 — 새 UI 진입만 적응) | 69/69 |
| `v12_timer_spotlight_qa_v13.py` (v12 타이머 실시간·토글·스포트라이트 — 대기화면 버튼만 적응) | 41/41 |
| `v12_native_qa_v13.py` (v12 native-alarm — 편집 탭 정리 메뉴 진입만 적응) | 14/14 |
| `v11_voice_packs_qa_v13.py` (v11 52종 말투 팩 — 버전/캐시명만 적응) | 68/68 |
| `live_check.py` (13파일 sha256 · 2.11 · 5탭 · 요약 바 · 체크리스트 · 스포트라이트 · 캘린더 · 편집 타일 · 타이머 토글 · 320 · 모의 네이티브 TTS) | **30/30** |

### 적응 메모
- 구 v12 탭 구조(대기화면 탭 · 일정 탭의 ＋블록/↩️되돌리기/⋯정리 · 시간표 막대 보기 세그)를 전제한 오래된 전체 회귀(v3~v9, main 등)는 이번 5탭 개편으로 셀렉터가 달라져 재실행하지 않았고, 위 **핵심 회귀(v12 시간선택기·백업·그립·타이머·스포트라이트·native-alarm, v11 52종 말투 팩)** 를 v13 UI 진입 경로만 바꾼 사본으로 돌려 전부 PASS 를 확인했습니다.
- `v13_qa.py` I 섹션: 모의 `window.Capacitor.Plugins.HaruAlarm.speak/stopSpeak` 주입 → `바로 듣기`·52종 팩 `미리 듣기`(미국 영어 en-US · pitch 1.05)에서 `speak({text,lang,rate,pitch,flush:true})` 정확 호출 · `stopSpeak` 호출 · `ttsEnd` 해제 · `"지원하지 않아요"` 토스트 0 · 일반 웹은 `speechSynthesis` 경로 유지 · `buildSchedule` item `lang/rate/pitch` · `onTestAlarm` payload `lang=en-US`.

## 대표 스크린샷 (모두 직접 눈 검수)
`shots/v13-01-today-390.png` · `v13-02-checklist-modal.png` · `v13-03-edit-tab-390.png` · `v13-04-today-320.png` · `v13-05-checklist-390.png` · `v13-06-night-review.png` · `v13-08-edit-bar.png` · `v13-09-stand.png`
(회귀 사본이 남긴 `v11-*` · `v12-*` 스크린샷 포함)

## 실행 방법
```
cd work/happystudy/qa/haru-block-v13
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_qa.py
python3 v12_time_backup_grip_qa_v13.py
python3 v12_timer_spotlight_qa_v13.py
python3 v12_native_qa_v13.py
python3 v11_voice_packs_qa_v13.py
python3 live_check.py            # 공개 URL 검증
```
(`common.py` 가 8990 포트로 로컬 서버 제공 · `shots/` 스크린샷 · 결과 `results-*.json` · 로그 `run-*.log`)

## 안드로이드 APK (2.9-tts)
- `downloads/jansori-scheduler-debug-2.9-tts.apk` 에 `HaruAlarm.speak / stopSpeak / checkTts` 네이티브 메서드가 들어 있음.
- 이번 v13 라이브 페이지(`native-alarm.js`·`app.js` 포함)를 `server.url` 원격 로드로 여는 APK 에서는 **웹 갱신만으로 TTS 브리지가 동작**하며, WebView 에서 `"이 기기에서는 TTS 음성을 지원하지 않아요"` 토스트가 사라지고 기기 TTS 로 실제 소리가 납니다.
- APK 자체의 네이티브 메서드가 새로 필요하므로 `2.9-tts` APK 설치가 함께 이뤄져야 합니다(구 `2.8-auto` APK 에서는 `speak` 가 없어 `nativeTtsPlugin()` 이 null → 기존 웹 경로로 폴백).
