# 잔소리 스케줄러 v12 (v2.10 / haru-block-v12) QA 기록 — 2026-12-24

커밋 `5e544a2` (toheartgirl/happystudy `main`) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/ · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화
수정 전 백업: `work/backup/20261224-haru-block-v12/` (haru-block v11 원본 · miniapp-before · pre.sha256)

## v12 변경 (현정님 실기기 피드백 + 스티어링 8건)
1. **커스텀 시간 선택기 (`#hbTimePicker`)**: 모든 `<input type="time">` 제거 → `button.time-btn` + 오렌지 바텀시트(오전/오후 48px+ · 시 1~12 · 분 00~55 그리드 · ±1분 · 직접 입력 HH:MM · 취소/설정 52px · Escape/배경/뒤로가기 원값 유지). `HB.setEditStart(hm)` 로 기존 `#editStart.value` 호환.
2. **백업 내보내기·불러오기**: `⋯ 정리 → 📦 백업 내보내기 · 불러오기` — `{app:"jansori-scheduler",version:2,exportedAt,data:{모든 hb:*}}` JSON(`jansori-backup-YYYYMMDD.json`) · 확인 단계 · 잘못된 파일 시 기존 데이터 100% 보존(롤백) · 녹음(IndexedDB) 제외 안내 · 복원 후 reload + 토스트 + 네이티브 알람 재동기화.
3. **슬림 드래그 핸들**: 카드 하단 투명 88×24px 히트 · 40×4px 막대 `#CFC4B8` · 글자/··· 제거 · `aria-label="순서 이동"` · 카드 하단 차지 ≤30px.
4. **타이머 실시간 동기화**: 기본 `원래 시간`(실제 시계와 1초 단위, 자정 넘김 21:30–07:00 계산) · `🕒 원래 시간 | ✋ 내 타이머` 2단 토글 · `보정` 배지(헤더/팝업/대기/위젯) · 일시정지·+5분·리셋 시 `내 타이머` 자동 전환(원래 시간에서 +5분은 계속 진행) · 두 값 독립 유지 · 카드·상단 헤더·타이머 탭·팝업·대기화면 모두 같은 값 · 블록 전환 시 자동 추적.
5. **`• 지금` 스포트라이트 팝업 강조**: 3px 브랜드 테두리 · 그라데이션 배경 · 깊은 입체 그림자 · 배지(브랜드 배경+짙은 글자)·남은 시간·% 진행 알약·진행 바 브랜드 강조.
6. **첫 진입 중앙 자동 착지**: 마지막 카드(취침)까지 헤더~탭바 사이 세로 정중앙(±20px, 하단 여백 `clamp(180px,42vh,340px)`), 사용자가 스크롤하면 취소·재진입 안 함. `📍 지금으로` 우측 하단(중앙이면 숨김, `↩️ 되돌리기`·`+ 블록 추가`와 겹침 0).
7. **세로 얕은 원근감**: `• 지금` scale 1.035/opacity 1/z-index 4 · 인접(1단계) 0.955/0.84 · 2단계+ 0.93/0.74 · `transition: transform .22s ease, opacity .22s ease, box-shadow .22s ease` · `prefers-reduced-motion` 존중 · 가로 겹침 0·내용 100% 읽힘.
8. **native-alarm.js**: `findNativePlugin()` 로 Capacitor 지연 주입 재시도(250ms×최대 5초 + DOMContentLoaded/load/가시화) · 헤더 버튼 **기본 숨김**(3개 권한 중 하나라도 꺼질 때만 `일정` 탭에 안내 배지, 모두 켜지면 완전 숨김) · 진입점은 `⋯ 정리` 메뉴 1줄(`#menuAlarm`) + `잔소리` 탭 링크(`#nagAlarmLink`) — 네이티브에서만 노출, 웹은 숨김.

## 자체 검증 (로컬 982/982 · 라이브 26/26 · 콘솔/페이지 오류 0)
| 스위트 | 결과 |
|---|---|
| `v12_time_backup_grip_qa.py` (시간선택기 27 · 백업 23 · 슬림그립 9 · 정적 7) | 69/69 |
| `v12_timer_spotlight_qa.py` (타이머 동기화·토글·보정·블록전환 27 · 스포트라이트/원근감/첫진입/reduced-motion 14) | 41/41 |
| `v12_native_qa.py` (지연 주입 · 5탭 헤더 숨김 · 진입점 · 권한 부족 배지 · 웹 숨김) | 14/14 |
| `rename_check_v12.py` | 26/26 |
| 회귀: `main_qa` 151 · `v3` 88 · `v4` 72 · `v5` 64 · `v6` 42 · `v7` 102 · `v8` 79 · `v9_features` 85 · `back` 35 · `family` 34 · `visual` 12 · `v11_voice_packs` 68 | 832/832 |
| `live_check.py` (라이브 13파일 sha256 · 2.10 · time input 0 · 시간선택기 390/320 · 백업 메뉴 · 타이머 토글 · 스포트라이트) | 26/26 |

### v12에서 새 사양에 맞춰 고친 기존 회귀 테스트
- `main_qa.py` 7.02–7.09(원래 시간 실시간 · +5분 내 타이머 전환 · 리셋 1:10:00), 9.05–9.09(대기화면 기본 ⏸ 일시정지 → 내 타이머 · 보정 배지)
- `v5_ui_qa.py` 4.01–4.03(1:05:00 실시간 감소)
- `v8_spotlight_qa.py` A.02·B.03·D.01(스케일 반영 computed 88×24/40×4)·E.05·F.01–F.09(원래 시간 기본 → +5분 → 일시정지 → 재개)·H.02·H.05
- `v7_codex_hb_qa.py` OLD_DIR(백업 하위 `haru-block/`)·HB07.05(실패 시 이전 백업 2.9)
- `v9_features_qa.py` A.04 / `v11_voice_packs_qa.py` A.04(native-alarm 재시도 가드 문구)

## 대표 스크린샷 (모두 직접 눈 검수)
`shots/v12-01-time-picker-390.png` · `v12-02-time-picker-320.png` · `v12-03-block-edit-time.png` · `v12-04-backup-sheet-390.png` · `v12-05-slim-handle-390.png` · `v12-06-timer-sync-390.png` · `v12-07-spotlight-popup-390.png` · `v12-08-fresh-load-390.png` · `v12-09-native-warn-schedule.png` · `live-v12-time-picker.png` · `live-v12-time-picker-320.png`

## 실행 방법
```
cd work/happystudy/qa/haru-block-v12
python3 v12_time_backup_grip_qa.py
python3 v12_timer_spotlight_qa.py
python3 v12_native_qa.py
python3 live_check.py            # 라이브(공개 URL) 검증
```
(`common.py` 가 8990 포트로 로컬 서버 제공 · `shots/` 에 스크린샷 · 결과는 `results-*.json` / `run-*.log`)

## 안드로이드 APK 참고
- 실기기 `2.8-auto` APK는 `capacitor.config.json` 의 `server.url`(라이브 URL) + `allowNavigation:["toheartgirl.github.io"]` 로 원격 페이지를 여는 구조이고 `HaruAlarm` 플러그인은 정상 동작 확인됨(권한 3종 켜짐 · 예약 64개). **v12는 라이브 페이지(native-alarm.js 포함)만 갱신되므로 APK 재빌드는 불필요** — 앱을 완전히 껐다 켜면(웹뷰 캐시 갱신) 헤더 버튼이 사라지고 `⋯ 정리`/`잔소리` 링크가 생긴다.
- `work/haru-block-android/haru-block-android/android/app/src/main/assets/public/` 의 번들 www 사본은 구버전이지만 `server.url` 사용 중이라 쓰이지 않음(추후 오프라인 폴백 빌드 시 동기화 필요).
