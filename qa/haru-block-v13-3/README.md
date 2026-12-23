# 잔소리 스케줄러 v13.3 (v2.11.3 / haru-block-v13-3) QA 기록 — 2026-12-24

커밋 `bd44252` (toheartgirl/happystudy `main`) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/ · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 유지 · 제목 `잔소리 스케줄러` 유지)
수정 전 백업: `work/backup/20261224-haru-block-v13-3/` (haru-block 원본 · miniapp-before · pre.sha256)

## 필수 구현 2건 (모두 반영)

### 1) ➕ 새 목소리 만들기 — 개수 무제한 사용자 전용 목소리 슬롯
- **기존 4기본 말투(`유쾌 엄마`·`다정 코치`·`게임 NPC`·`사극 임금`)와 52종 말투 팩과 완전 분리**
  - 정의: `hb:customVoices:v1` — `[{ id, name, emoji, desc, createdAt }]` (개수 제한 없음, `hb:*` 백업/복원에 자동 포함)
  - 선택: `hb:nagCustomVoice` (기본 4말투 `hb:settings:v1.tone` · 52종 팩 `hb:nagPack` 과 분리)
  - 말투 id: `'custom:<id>'` → 녹음 키 `'custom:<id>|<상황>|<단계>'` 가 기존 IndexedDB(`haru-block-media/rec`)·`hb:recs:v1`·네이티브 `voiceKey`·클립 미러링 체계를 그대로 탄다
- **UI (`잔소리` 탭 → `말투 고르기` 아래 `내 목소리 (직접 녹음)` 섹션)**
  - 빈 안내 → `➕ 새 목소리 만들기` 버튼 → 시트: 이름(필수 1~16자, 중복 거부)·이모지 12칩(`👩 👨 👵 👴 👧 👦 👩‍🦰 🧔 👩‍🏫 👨‍🏫 🧑 👶`)·한 줄 설명(선택 30자)
  - 두 칼럼 카드: 이름·이모지·설명·`🎙 녹음 N개`(사용 중 표시) + `✏️` 수정 버튼(44×44)
  - 카드 선택은 기존 말투 변경과 같이 보호자 확인을 거침 · `✏️` 수정·`🗑` 삭제도 보호자 확인
  - 수정 시 기존 값 유지(id·createdAt 보존) · 삭제 시 그 슬롯의 **녹음 키(`hb:recs:v1` + IndexedDB `idbDel`)·수정 문구(`hb:customphrases:v1`)·선택 상태**를 함께 정리(다른 슬롯 녹음은 유지)
  - 카드 선택 시 기존 상황별(`지금 일정`·`기상`·`등교`…) × 4단계(`5분 전`·`정각`·`미완료·지연`·`완료 체크`)마다 녹음·미리듣기·다시 녹음·삭제·문구 수정 완전 지원
  - 녹음이 없는 단계: **`🎙 아직 녹음 없음 · 눌러서 녹음`** 표시(hero 버튼도 동일) + `🔊 듣기`·알람은 입력 문구를 `nativeTtsPlugin` / `speechSynthesis` 폴백 낭독
  - 내 목소리 선택 시 hero 버튼 2개가 세로로 쌓임(`.nag-mainbtns.cv-stack`) — 긴 안내 문구 가로 넘침 0
  - `native-alarm.js`: `selectedCustomVoice()` · `voiceId='custom:<id>'` · 알람 item `voiceKey/packName/packEmoji/voiceChip='내 목소리'` · `phraseFor`/`finishLine` 은 고친 문구 → 지금 기본 말투 문장 순으로 폴백

### 2) 🔒 보호자 확인 키패드 깜빡임·터치 씹힘 제거
- 원인: 숫자/지우기 클릭마다 `refreshModal()` 로 `#modalRoot` 를 통째로 재렌더 → 시트 애니메이션 재시작 + 연속 터치 씹힘
- 수정: `openGate()` 안에 `refs = { ans, err, expr }` 와 `sync()` 추가 — **숫자·←·오답 처리에서 `refreshModal()` 0건**, 정답 칸 `textContent`·`filled` 클래스와 오류 문구만 제자리 갱신(두 번째 오답 시 문제 `a × b` 도 textContent 교체). 정답 확인 때만 `popModal()` 로 통과
- 검증(390×844, `Math.random` 훅으로 5×5 고정): 연속 `2`→`5` 동기 클릭 시 모달 시트·정답 칸 **노드 동일(`===`)**, `#modalRoot` 직계 자식 childList 변이 **0**, 정답 `25`·`filled`, `확인` 즉시 통과·콜백 1회·잠금 해제. 빈 정답 `←`·오답 2회(문제 재생성)·키보드 입력에서도 같은 노드 유지

## 전수 독립 QA (`full_audit_qa.py` **277/277 PASS** · 콘솔/페이지 오류 0)

- **매트릭스**: 화면 `412×915` · `390×844` · `320×568` × 테마 `light` · `dark` = 6조합 + `04:21` 스포트라이트 6조합
- **점검 대상**: 5개 탭 전부(`오늘`·`타이머`·`편집`·`잔소리`·`가족`) + 시트/모달 15종(`📅 캘린더`·`🔒 보호자 확인`·`📦 백업`·`🎭 52종 말투 팩`·`➕ 새 목소리 만들기`·`✏️ 목소리 수정`·`🎙 녹음 시트`·`세트·요일·날짜 관리`·`🎯 목표 계산기`·`📅 디데이`·`📊 공부 통계`·`🌙 밤 1분 정리`·`✏️ 할 일 편집`·`🕐 시간 선택기`·`⋯ 정리`) + `🖥️ 대기화면(stand-black)` 켜기/끄기
- **실측 결과**: 132개 화면 상태에서 텍스트 **WCAG 대비 최저 4.51** (기준 4.5) · 실패 0 · 가로 넘침 0 · 글자 잘림 0 · 같은 그룹 겹침 0 · 탭 5개 화면 안 · 타이머 한 화면 수납(스크롤 0) · `• 지금` 카드 정중앙 ≤4px · 슬림 그립 정중앙 ≤1px · 대기화면 검정 위 캘린더 라이트 톤 유지(최소 휘도 >0.5) · 대기화면 끈 뒤 5개 탭 stand-black 잔존 0
- **새 목소리 컨트롤 터치 영역**: 카드 전체 ≥94px · `✏️` 44×44 · 이모지 칩 44~46px · 추가 버튼 64px+ · 키패드 키 54px · 시트 버튼 46px+ (기존의 슬림 드래그 핸들 `순서 이동` 22px 높이는 "슬림 드래그 핸들" 디자인 그대로 유지)
- **전수 QA에서 발견해 즉시 수정한 결함 7건**
  1. **[P1] 내 목소리 hero 녹음 버튼 가로 넘침 1px** (390·320, `#nagRecNow` 긴 `아직 녹음 없음 · 눌러서 녹음` + nowrap) → 내 목소리일 때만 hero 버튼 세로 배치(`.nag-mainbtns.cv-stack`)
  2. **[P2] 320에서 카드 메타 줄바꿈 어색** (`녹음 0개 · 사용 중` 이 단어 중간에서 잘림) → `.cv-meta` 줄바꿈 허용 + `word-break:keep-all`
  3. **[P1] 보호자 확인 `확인` 버튼 대비 2.28** (흰 글자 on 주황 그라디언트) → 글자 `#241006` (7.99/5.59)
  4. **[P1] 라이트 `--danger` 대비 3.77** (`btn-danger-soft` 삭제 버튼·토스트·오류 문구, `#D2453A` on `#FBE6E3`) → `#B6352C` (4.96 on danger-soft · 5.94 on white)
  5. **[P1] 초록 글자 on 초록 배경 2.97** (`vp-chip-natural`·`vp-inuse`·`rec-btn.has`·`lock-chip.open`·`fam-status.ok`·`p-status.done`·`fb-badge`·`bk-msg`) → `--green-ink` 신설 (`#1B7446` light 5.06 / `#8FE0AF` dark 8.65)
  6. **[P2] `.vp-lang` 4.25 · `.bk-note` 4.34** → 둘 다 `var(--ink-2)` (4.93+)
  7. **[P1] 대기화면(stand-black) 헤더 버튼·탭 글자 대비 1.20(light)/3.23(dark) · 진행 중 라벨 3.07** → stand-black 전용 `.hn-icon-btn`·`.hn-lbl`·`.tab-btn`·`.running .ttr-label` 색 지정
  - (구현 검증 중 발견) `deleteCustomVoice` 가 목록을 먼저 지운 뒤 선택 여부를 확인해 `hb:nagCustomVoice` 가 남던 문제 → 삭제 전 `wasSelected` 를 잡도록 수정

## 전체 테스트 결과 — 로컬 **843/843** · 라이브 **54/54** PASS (콘솔/페이지 오류 0)

| 스위트 | 결과 | 비고 |
|---|---|---|
| `v13_3_qa.py` (신규) | **63/63** | A 정적 10 · B 보호자 확인 키패드 10 · C 새 목소리(CRUD·무제한 5개·선택·녹음/미리듣기/다시 녹음/삭제/문구·백업 복원) 31 · C2 네이티브 TTS/알람 4 · D 4화면 × 2(대비/반응형) |
| `full_audit_qa.py` (신규) | **277/277** | 3화면 × 2테마 × (5탭 + 15시트 + 대기화면) + 04:21 스포트라이트 6조합 |
| `v13_2_qa.py` (회귀) | 115/115 | 스포트라이트 정중앙·타이머 한 화면·헤더 라벨·캘린더 대비 |
| `v13_1_qa.py` (회귀) | 90/90 | 스포트라이트 겹침·여백·그립 회귀 |
| `v13_qa.py` (회귀) | 106/106 | 5탭·체크리스트·캘린더·대기화면 회귀 (`D.08` 마감 배지 색은 새 `--danger` 값 허용으로 적응) |
| `v12_timer_spotlight_qa_v13.py` | 41/41 | 타이머 동기화·스포트라이트·팝업 |
| `v12_time_backup_grip_qa_v13.py` | 69/69 | 시간 선택기·백업·슬림 그립 |
| `v12_native_qa_v13.py` | 14/14 | 네이티브 알람 진입점 |
| `v11_voice_packs_qa_v13.py` | 68/68 | 52종 말투 팩 회귀 |
| `live_check.py` (라이브) | **54/54** | 13파일 sha256 일치 · CACHE/버전/코드 확인 · 04:21 정중앙 390/412×915/320 · 타이머 390/412 · 캘린더 3모드 대비 · 라이브 새 목소리 생성→키패드 2→5(정답 25·재마운트 0)→선택→4단계 안내→대비/넘침 0 · 10:00 회귀 |

## 대표 스크린샷 (모두 직접 `read_file` 눈 검수 · `downloads/` 에도 복사)

- `shots/v133-01-custom-voices-390.png` — 새 목소리 섹션·슬롯 2개(선택 1)·새 목소리 만들기
- `shots/v133-02-custom-voice-sheet-390.png` — ➕ 새 목소리 만들기 시트(이름·이모지 12칩·설명)
- `shots/v133-03-custom-voices-dark-390.png` — 밤 모드 내 목소리 섹션
- `shots/v133-04-guardian-keypad-390.png` — 보호자 확인 키패드(연속 2→5 = 25)
- `shots/v133-05-audit-edit-dark-412x915.png` — 412×915 밤 모드 편집 탭 전수 감사
- `shots/v133-06-custom-voices-412x915.png` · `v133-07-custom-voices-320.png` · `v133-08-audit-today-dark-412x915.png` · `v133-09-audit-timer-320.png` · `v133-10-audit-nag-light-390.png` · `v133-11-audit-calendar-light-390.png` · `v133-12-audit-voicepacks-320.png` · `v133-13-audit-stand-light-390.png` · `v133-14-audit-calendar-standblack-light-390.png`
- 라이브: `shots/v133-15-live-guardian-keypad-390.png` · `v133-16-live-timer-390.png` · `v133-17-live-timer-412x915.png` · `v133-18~20-live-calendar-*.png` · `v133-21-live-custom-voices-390.png` · `v133-22~24-live-center-*.png`

## 실행 방법
```
cd work/happystudy/qa/haru-block-v13-3
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_3_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 full_audit_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_2_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_1_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v13_qa.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_timer_spotlight_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_time_backup_grip_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v12_native_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 v11_voice_packs_qa_v13.py
LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu python3 live_check.py
```
(`common.py` 8990 포트 로컬 서버 · `contrast_helper.py` WCAG 실측 · 결과 `results-*.json` · 로그 `run-*.log`)

## 메모
- SW 네트워크 우선(2초) 구조라 이미 설치된 PWA·APK는 새로고침 한 번이면 v13.3이 적용됩니다. 캐시 이름 `haru-block-v13-3`.
- 미니앱 `mini-apps/haru-block` 은 이전처럼 `<title>잔소리 스케줄러</title>` 한 줄만 원본과 다르게 유지(탭 이름 보존), 나머지 12파일은 원본과 sha256 일치. `mini-app update` 후 저장값 5개는 before/after sha256 동일.
- `v13_3_qa.py` 의 녹음 흐름은 마이크 없는 샌드박스라 `MediaRecorder`/`getUserMedia` 모의 객체로 앱 로직(IDB 저장·recs·UI 갱신)을 실행 검증했고, 미리듣기·삭제는 실제 IndexedDB blob 으로 확인했습니다. 실제 기기 마이크 녹음은 실기기 확인 항목입니다.
- `full_audit_qa.py` 는 시트 텍스트 대비를 큰 글씨 예외 없이 **모든 텍스트 4.5:1** 기준으로 검사합니다. 그래서 기존에 3.0 예외로 통과하던 곳 없이 `--danger`·`--green-ink` 등 색을 조정했습니다.
