### ⏰ 잔소리 스케줄러 v13.2 + v13.3 + 전수 독립 QA — 실기기 피드백 4건 · ➕ 새 목소리 만들기 · 🔒 보호자 확인 키패드 수정

`toheartgirl/happystudy` `main` 라이브 반영 완료 · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화(저장값 5개 유지) · 라이브 https://toheartgirl.github.io/happystudy/haru-block/

#### 1) v13.2 — 실기기 피드백 4건 (`e486c31` 코드 · `2db6c91` QA 기록 / v2.11.2 / `haru-block-v13-2`)
- **`• 지금` 스포트라이트 세로 정중앙**: `.pad-end` `calc(50dvh - 40px)` · `visibleMidY()`(헤더 아래~탭 바 위 실제 보임 영역 중앙) · 늦은 레이아웃 `ResizeObserver` 보정 · `history.scrollRestoration='manual'` → 04:21 마지막 카드까지 390/412×915/320 오차 ≤0.46px
- **`타이머` 탭 한 화면 수납**: 다이얼 `min(250px,33dvh)`·슬림 CSS → 완료 버튼이 탭 바 위 여유(390 112.8px · 412×915 183.8px · 320 28.4px) · 세로 스크롤 0
- **헤더 `대기화면` 글자 라벨**(아이콘+글자 2줄 버튼)
- **대기화면(저전력 검정)에서 캘린더 반쪽 다크 수정**: `body.stand-black{--bg}` 제거 → 시트는 OS 테마 유지(라이트 칸 휘도 0.91 / 다크 0.02)
- `v13_2_qa.py` 115/115 PASS

#### 2) v13.3 — 현정님 요청 2건 (`bd44252` / v2.11.3 / `haru-block-v13-3`)
- **➕ 새 목소리 만들기 — 개수 무제한 사용자 전용 목소리 슬롯**
  - `잔소리` 탭 `말투 고르기` 아래 **`내 목소리 (직접 녹음)`** 섹션 + `➕ 새 목소리 만들기`(이름 1~16자 필수·이모지 12칩·한 줄 설명 선택)
  - 저장: **`hb:customVoices:v1`** `[{ id, name, emoji, desc, createdAt }]` · 선택: `hb:nagCustomVoice` — 기존 4기본 말투·52종 팩과 완전 분리, `hb:*` 백업/복원 JSON 자동 포함
  - 말투 id `'custom:<id>'` → 녹음 키 `'custom:<id>|<상황>|<단계>'` 가 기존 IndexedDB·`hb:recs:v1`·네이티브 `voiceKey`/클립 미러링에 그대로 통합
  - 카드 선택 시 상황별(지금 일정·기상·등교…) × 4단계 녹음·미리듣기·다시 녹음·삭제·문구 수정 · 녹음 없는 단계는 **`🎙 아직 녹음 없음 · 눌러서 녹음`** 표시 + `nativeTtsPlugin`/`speechSynthesis` 폴백
  - `✏️` 이름·이모지·설명 수정 · `🗑` 슬롯 삭제(둘 다 보호자 확인) · 삭제 시 그 슬롯의 `hb:recs:v1`·IndexedDB 녹음·수정 문구·선택 상태까지 정리(다른 슬롯은 유지)
  - 5개 이상 연속 생성·선택·새로고침 보존·백업 복원·네이티브 알람(`voice=custom:<id>`, `voiceKey`, `packName/voiceChip='내 목소리'`) 검증
- **🔒 보호자 확인 키패드 깜빡임·터치 씹힘 제거**
  - 원인: 숫자/← 클릭마다 `refreshModal()` 로 모달 전체 재렌더
  - 수정: `openGate()` 에 `refs`+`sync()` — 숫자·←·오답에서 **`refreshModal()` 0건**, 정답 칸 `textContent`/`filled`·오류 문구·재생성 문제만 제자리 갱신
  - Playwright(5×5 고정): 연속 `2`→`5` → 모달 시트·정답 칸 노드 동일(`===`) · `#modalRoot` childList 변이 **0** · 정답 `25` · `확인` 즉시 통과·콜백 1회

#### 3) 전수 독립 QA (코덱스·지피티 몫까지 직접 실행·시각 검수) — `full_audit_qa.py` **277/277 PASS**
- **3화면(412×915·390×844·320×568) × 2테마(light·dark)** × (5개 탭 전부 + 시트/모달 15종: 캘린더·보호자 확인·백업·52종 말투 팩·새 목소리 만들기/수정·녹음 시트·세트 관리·목표 계산기·디데이·공부 통계·밤 1분 정리·할 일 편집·시간 선택기·정리 + 대기화면 stand-black 켜기/끄기) + 04:21 스포트라이트 6조합
- **결과**: 132개 화면 상태에서 텍스트 **WCAG 대비 최저 4.51**(기준 4.5, 큰 글씨 예외 없이) · 실패 0 · 가로 넘침 0 · 글자 잘림 0 · 같은 그룹 겹침 0 · 타이머 한 화면 수납 · 스포트라이트 정중앙 ≤4px · 슬림 그립 정중앙 ≤1px · 대기화면 검정 위 캘린더 라이트 톤 유지 · 대기화면 끈 뒤 5개 탭 `stand-black` 잔존 0
- **발견해 즉시 수정한 결함 7건**
  1. P1 내 목소리 hero 녹음 버튼 가로 넘침 1px(390·320) → 내 목소리일 때만 hero 버튼 세로 배치(`.cv-stack`)
  2. P2 320 카드 메타 단어 중간 줄바꿈 → `.cv-meta` 줄바꿈 허용 + `keep-all`
  3. P1 보호자 확인 `확인` 버튼 대비 2.28(흰 글자 on 주황) → 글자 `#241006`(7.99/5.59)
  4. P1 라이트 `--danger` 대비 3.77(`btn-danger-soft` 삭제 등) → `#B6352C`(4.96 on danger-soft·5.94 on white)
  5. P1 초록 글자 on 초록 배경 2.97(`vp-chip-natural`·`rec-btn.has`·`lock-chip.open` 등) → `--green-ink` 신설(`#1B7446`/`#8FE0AF`)
  6. P2 `.vp-lang` 4.25 · `.bk-note` 4.34 → `var(--ink-2)`(4.93+)
  7. P1 대기화면(stand-black) 헤더 버튼·탭 글자 대비 1.20(light)/3.23(dark)·진행 중 라벨 3.07 → stand-black 전용 색 지정
  - 구현 검증 중 `deleteCustomVoice` 가 목록 삭제 뒤 선택 여부를 확인해 `hb:nagCustomVoice` 가 남던 문제도 발견·수정(`wasSelected` 를 먼저 기록)

#### 4) 검증 합계 — 로컬 **843/843** · 라이브 **54/54** PASS (콘솔/페이지 오류 0)
- 신규: `v13_3_qa.py` **63/63** · `full_audit_qa.py` **277/277**
- 회귀: `v13_2_qa` 115/115 · `v13_1_qa` 90/90 · `v13_qa` 106/106 · `v12_timer_spotlight` 41/41 · `v12_time_backup_grip` 69/69 · `v12_native` 14/14 · `v11_voice_packs` 68/68
- 라이브: `live_check.py` **54/54** — 13파일 sha256 로컬=라이브 · CACHE `haru-block-v13-3` · 버전 2.11.3 · 04:21 정중앙 390/412×915/320 · 타이머 390/412 · 캘린더 3모드 대비 · 라이브 새 목소리 생성→키패드 2→5(정답 25·재마운트 0)→선택→4단계 안내→대비/넘침 0 · 10:00 회귀
- QA 기록: `work/happystudy/qa/haru-block-v13-3/` (`README.md`·`results-*.json`·`run-*.log`·`shots/`) · 수정 전 백업 `work/backup/20261224-haru-block-v13-3/`
- 대표 스크린샷(모두 직접 눈 검수, `downloads/` 에도 복사): `v133-01-custom-voices-390.png` · `v133-02-custom-voice-sheet-390.png` · `v133-03-custom-voices-dark-390.png` · `v133-04-guardian-keypad-390.png` · `v133-05-audit-edit-dark-412x915.png` 외 live 포함 24장
- 참고: 녹음 흐름은 마이크 없는 샌드박스라 `MediaRecorder`/`getUserMedia` 모의 객체로 앱 로직(IDB 저장·recs·UI 갱신)을 검증했고 미리듣기·삭제는 실제 IndexedDB blob 으로 확인했습니다. 실제 기기 마이크 녹음과 알림은 실기기 확인 항목입니다.
