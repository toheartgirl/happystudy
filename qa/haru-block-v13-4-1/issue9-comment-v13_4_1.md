### 🔇⏰ 잔소리 스케줄러 `2.10-ringer` APK (무음/진동 모드 존중) + v13.4.1 (v2.11.5 / `haru-block-v13-4-1`) — 웹 토글 & 토스트↔지금으로 겹침 수정

`toheartgirl/happystudy` `main` 커밋 `ec84cee` 라이브 반영 완료 · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 sha256 동일 · 제목 `잔소리 스케줄러` 유지 · 파일 11개) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/
QA 기록: `qa/haru-block-v13-4-1/` (`README.md`) · 수정 전 백업: `work/backup/20261224-haru-block-v13-4-1/`

#### 1) 🔇 `2.10-ringer` 안드로이드 APK — 휴대폰 무음/진동 모드 존중 (`feat/haru-block-android`)
- 현정님 제보: “알림 시끄러워서 내 휴대폰 자체를 무음모드로 해놨는데 알림이 계속 오네” → 원인은 `HaruAlarmReceiver`의 알림 채널·TTS·녹음재생이 전부 `USAGE_ALARM` 고정이었기 때문
- **커밋 `46d10dd`(네이티브 코드) → `dd46029`(APK 첨부)** · `versionCode 30` / `versionName 2.10-ringer` (2.9-tts의 29에서 증가) · `com.happystudy.harublock` · minSdk 26 / targetSdk 35
- **APK**: `downloads/jansori-scheduler-debug-2.10-ringer.apk` (4,745,383 bytes · SHA-256 `539a57249cb9f535ff0c657cc46b73f44ab40b3d31e06e978aa98afd5f5a87a5`)
  - 직접 다운로드: https://github.com/toheartgirl/happystudy-dev/blob/feat/haru-block-android/releases/jansori-scheduler-debug-2.10-ringer.apk · raw: https://raw.githubusercontent.com/toheartgirl/happystudy-dev/feat/haru-block-android/releases/jansori-scheduler-debug-2.10-ringer.apk (비공개 저장소 · GitHub 로그인 필요)
  - **2.9-tts와 동일한 debug 서명**(`apksigner` 지문 `436632c8…f7a235`) → 기존 잔소리 스케줄러 위에 **덮어 설치** 가능(일정·녹음·설정 보존) · `server.url` 원격 로드 유지
- **저장 설정**: `SharedPreferences(haru_alarm_prefs)` `respect_ringer_mode` — **기본값 `true`(휴대폰 무음/진동 모드 따르기)**
- **알림 채널 4종 분리**(Android 8+ 채널 사운드 캐시 우회): `haru_alarm_normal_v2`(USAGE_NOTIFICATION) · `haru_alarm_alarm_v2`(USAGE_ALARM) · `haru_alarm_vibrate_v1`(무음·진동만) · `haru_alarm_silent_v1`(무음·배너만) · 예전 `haru_block_alarm` 정리
- **동작 분기**(`AudioManager.getRingerMode()`):
  - `respect_ringer_mode=true` · **무음** → 소리 X · 진동 X · TTS X · 녹음재생 X → **조용한 배너만**
  - `true` · **진동** → 소리 X · TTS X · 녹음재생 X → **진동 + 배너만**
  - `true` · **벨소리** → 알림음 + 진동 + TTS/녹음재생(`USAGE_NOTIFICATION`으로 방해금지·볼륨 정책 존중)
  - `false`(무음모드에서도 울리기) → 기존처럼 `USAGE_ALARM` 알람음 + 진동 + TTS/녹음재생
- **플러그인 API**: `HaruAlarm.setRespectRingerMode({ enabled: boolean })` → `{ respectRingerMode, ringerMode, alertMode }` resolve · `HaruAlarm.getRespectRingerMode()` · `getPermissionStatus()`에도 `respectRingerMode`·`ringerMode`(`normal|vibrate|silent`)·`alertMode`(`normal|vibrate|silent|alarm`) 포함
- 검증: `aapt2` versionCode 30/versionName 2.10-ringer · `apksigner verify` 서명 동일 · dex 문자열 검사(메서드·채널·키 전부 존재) · APK 내장 `assets/public/*`는 2.9-tts와 동일(웹은 원격 로드)
- ⚠️ **실기기 미검증**: 실제 폰 무음·진동·벨소리 모드별 소리/진동/목소리 재생과 DND 환경은 정적·빌드·모의 플러그인 검증까지만 수행

#### 2) ⏰ v13.4.1 웹 — `2.10-ringer` 토글 연결 + 토스트↔`지금으로` 겹침 수정 (`ec84cee`)
- **앱 알람 설정 시트**(헤더 알람 → `앱 알람 권한·예약·테스트 설정`)에 **`휴대폰 무음/진동 모드 따르기 (기본 켜짐)`** 토글 행 추가
  - `getRespectRingerMode()` / `setRespectRingerMode({ enabled })` 연동 · 현재 폰 상태 칩 **`벨소리`/`진동`/`무음`** + 실제 동작 안내 **`정상 알림 + 목소리` / `진동 + 배너만` / `조용한 배너만` / (OFF) `무음모드에서도 울림`**
  - 토글 1탭 → 호출·즉시 갱신·토스트(`휴대폰 무음/진동 모드를 따라요` / `무음모드에서도 울려요`) · **set 실패(reject·throw·메서드 없음) 시 상태 유지 + 인라인 `role="alert"` 오류 + 재시도 성공**
  - **구버전 APK(2.9 이하 · 메서드 없음/unimplemented reject)는 조용히 행 숨김** · 시트 나머지 그대로 · 콘솔 오류 0
  - 새 아이콘은 직접 그린 **커스텀 SVG**(`viewBox 0 0 24 24`·`stroke-width 1.9`·round, 휴대폰+진동 파형, OS 이모지 0) · 스위치 **48×44px** · 시트 열린 중 2.5초/가시화/포커스마다 현재 폰 상태 갱신
  - 대비: 시트 텍스트 **낮 최저 4.61 · 밤 최저 4.58** (스위치 UI 대비 낮 5.14/5.44 ON·4.81/5.10 OFF · 밤 7.75/8.23·5.02/5.33) — QA 중 기존 시트 `✓ 켜짐` 배지(2.97)와 요약 문구(4.34)가 기준 미달이던 것도 `--green-ink`/`--ink-2`로 보정
- **토스트 ↔ 우하단 `지금으로` 겹침 0px**: `#nowJump.show ~ .toast{bottom:calc(var(--tabbar-h) + env(safe-area-inset-bottom) + 66px)}` (칩 44 + 간격 10 + 기존 12) — `지금으로` 보일 때만 토스트를 칩 위로, 숨으면 원위치(78px)
  - 실측 `390×844`·`320×568`·`412×915`·`390 밤`: **겹침 0.00px² · 세로 간격 10.0px** · 가로 넘침 0 · 토스트 대비 4.64/5.33
- 버전: `HB.version = "2.11.5"` · `sw.js CACHE = "haru-block-v13-4-1"`

#### 3) 검증 — 로컬 **1097/1097** · 라이브 **107/107** PASS (콘솔/페이지 오류 0)
- 신규 `v13_4_1_qa.py` **43/43** — 정적 10 · 무음/진동 토글 18(모의 2.10: 벨소리→무음→진동 안내, OFF/ON 호출 인자, reject 방어·재시도, 시트 열린 채 상태 갱신, 구버전 2종, 320/390/412 레이아웃, 낮밤 텍스트·스위치 대비) · 토스트 겹침 8 · 대표 스크린샷 7
- `full_audit_qa.py` **337/337** (162상태 · 최저 대비 4.51)
- 회귀: `v13_4_qa` 151/151 · `v13_3_qa` 63/63 · `v13_2_qa` 115/115 · `v13_1_qa` 90/90 · `v13_qa` 106/106 · `v12_timer_spotlight` 41/41 · `v12_time_backup_grip` 69/69 · `v12_native` 14/14 · `v11_voice_packs` 68/68 — 이전 버전 핀만 v13.4.1/2.11.5로 갱신, 그 외 선택자·문자열 변경 없음
- 라이브 `live_check.py` **107/107** — 13파일 sha256 일치 · CACHE/버전 · **라이브 토스트↔지금으로 4조합 겹침 0px·간격 10px** · **라이브 2.10 모의 토글(낮·밤 OFF/ON·대비·구버전 숨김)** · 기존 라이브 전체 회귀(헤더 SVG·알람 흐름·타이머·04:21 정중앙·캘린더·10:00)
- 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화: 저장값 5개 sha256 before/after **5/5 동일** · 제목 `잔소리 스케줄러` 유지
- 대표 스크린샷(직접 눈 검수): `downloads/v1341-01-toast-nowjump-390.png`(일시중지 토스트+지금으로 겹침 0) · `downloads/v1341-02-ringer-sheet-light-390.png`(무음/진동 토글 행) · QA 폴더 `v1341-03`~`v1341-07`, `v1341-20`~`v1341-21`
- 참고: 웹 토글은 APK `server.url` 원격 로드라 **2.10-ringer로 덮어 설치 후 새로고침 한 번**이면 적용되며, 기본값 `respect_ringer_mode=true`라 설치 직후에도 이미 무음 모드가 지켜집니다. 실기기에서 무음/진동/벨소리 모드별 확인 부탁드립니다.
