### 🎭 잔소리 스케줄러 v11 (v2.9 / `haru-block-v11`) — 52종 말투 팩 추가

현정님 승인으로 「잔소리」 탭에 **52종 말투 팩**(서버비 0원 · 기기 TTS)을 추가해 공개 라이브에 반영했습니다.

- **웹 (`toheartgirl/happystudy` `main`)**: `2b9a5b9` (toheartgirl)
  - 라이브: https://toheartgirl.github.io/happystudy/haru-block/ · `HB.version 2.9` · SW 캐시 `haru-block-v11` (`voice-packs.js` 프리캐시 포함)
  - 신규 `haru-block/voice-packs.js`: **52종**(지역 가족 24 · 외국어 10 · 캐릭터 16 · 막내 동생 2) × 4단계 × 2문장 = **416문장 고유 대사** · `{task}`/`{label}` 치환 · 팩별 `lang`/`rate`/`pitch`/`ttsHint`/`voiceTag`/`audioUrl`(null 슬롯)
  - 외국어 10종: en-US · en-GB · ja-JP · zh-CN · es-ES · fr-FR · de-DE · **ru-RU** · it-IT · vi-VN (태국어 없음)
  - `voiceTag`: natural 26 / beta-accent 26 — 화면 칩은 `자연 목소리` · `사투리 글자 팩` · `캐릭터 말투`
  - UI: 기존 4말투 · 11상황 · 4단계 유지 + `🎭 52종 말투 팩 더 보기` 시트(카테고리 탭 5개 `전체 52`/`지역 가족 24`/`외국어 10`/`캐릭터 16`/`막내 동생 2` · 검색 · 카드 4단계 미리보기 · `🔊 미리 듣기`) · 선택 시 `hb:nagPack` 저장(보호자 확인) · 「잔소리」 상단 배지와 알람 배너 배지 즉시 반영
  - TTS: `SpeechSynthesisUtterance.lang` BCP-47 정확 매칭 + 가능한 기기 음성 자동 선택(없어도 크래시 0) · `audioUrl` 에 MP3 주소를 넣으면 TTS보다 먼저 재생(실패 시 TTS 폴백)
  - 부모 목소리 녹음 최우선 규칙 유지(팩 키 `pack:<id>|<상황>|<단계>`, 기존 말투 키 그대로)
  - `native-alarm.js`: `hb:nagPack` 을 읽어 알람 items `body`/`nagText` 를 팩 단계 문장으로 · `packId`/`packName`/`voice`/`lang`/`voiceChip`/`label` 추가(기존 `id·slotKey·triggerAtMs·title·body·voiceKey·nagText` 유지)
  - 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화 완료(`voice-packs.js` 포함) · 수정 전 백업 `work/backup/20261223-haru-block-v11/`
  - 자체 검증: v11 신규 68/68 · 라이브 24/24 PASS · 회귀 789/789 PASS(rename_check 26 · main 150 · v3 88 · v4 72 · v5 64 · v6 42 · v7 102 · v8 79 · v9_features 85 · back 35 · family 34 · visual 12) · 콘솔/페이지 오류 0 · 가로 넘침 0(390×844 · 320×568)
