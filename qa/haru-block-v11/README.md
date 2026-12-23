# 🎙️ 잔소리 스케줄러 v11 (v2.9 / `haru-block-v11`) — 52종 말투 팩 + TTS 연동 QA (2026-12-23)

**공개 PWA `https://toheartgirl.github.io/happystudy/haru-block/` · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` (⏰)**
**수정 전 백업 `work/backup/20261223-haru-block-v11/` (v2.7 / `haru-block-v10` 원본 + `20261223-haru-block-v11.sha256.txt` + `miniapp-before/`)**
**배포 커밋 `2b9a5b9` (toheartgirl, `happystudy` main) · 이슈 댓글 `toheartgirl/happystudy-dev#9` (issuecomment-7993081363)**

- 로컬 검증: **v11 신규 68/68 PASS** + 회귀 **789/789 PASS** (rename_check 26 · main 150 · v3 88 · v4 72 · v5 64 · v6 42 · v7 102 · v8 79 · v9_features 85 · back 35 · family 34 · visual 12) — 콘솔/페이지 오류 0
- 라이브 검증(`live_check.py`): **24/24 PASS** — 배포 파일 13종 로컬=라이브 sha256 일치 · `haru-block-v11` SW 등록(옛 캐시 없음) · `voice-packs.js` 200 OK · 미니앱 동기화 완료(11파일 + 페이지 · 저장값 5개 보존)

## 1. 구현 요약

### ① 별도 데이터 파일 `haru-block/voice-packs.js` (기존 `phrases.js` 무변경 · sha256 동일)
- **52종** · 4단계(① 5분 전 예고 · ② 정각 출동 · ③ 지연 재알림 · ④ 완료 칭찬) × **각 2문장** = **416문장 전부 고유(중복 0)** · `{task}`(할 일)·`{할일}`·`{label}`(상황 이름) 치환
- 그룹: 지역 가족 24(서울·표준/경상/전라/충청/강원/제주 × 엄마·아빠·할머니·할아버지) · 외국어 10 · 캐릭터 16(남/여 8쌍) · 막내 동생 2 = 52
- 외국어 lang 10: `en-US` `en-GB` `ja-JP` `zh-CN` `es-ES` `fr-FR` `de-DE` **`ru-RU`** `it-IT` `vi-VN` — 태국어 없음
- 외국어 팩은 `{task}` 자리에 그 언어의 상황 낱말(`LANG_TASK_WORDS[lang][catId]` — 예: `math`→math/maths/算数/数学/la clase de mates/…/học toán)을 넣어 문장이 자연스럽게 들리게 함
- 메타: `id, group, region, regionName, name, short, emoji, lang, gender, ttsHint, rate, pitch, voiceTag, voiceChip, color, desc, audioUrl, lines[4]`
- `voiceTag`: `natural` 26(표준어·외국어 — 깔끔) / `beta-accent` 26(사투리 20 + 서울 어르신 2 + 또래 친구 2 + 막내 동생 2 — 글자·말투 맛 위주)
- `voiceChip`(화면 표시): `자연 목소리` 26 · `사투리 글자 팩` 20 · `캐릭터 말투` 6
- `audioUrl` 전부 `null` — 나중에 팩별 MP3 주소를 한 줄로 넣으면 TTS 대신 MP3 먼저 재생, 실패/없음이면 TTS 자동 폴백
- 금지어 `먼지` 0 · 기존 앱 이름/실존 인물·방송사 언급 없음(오리지널 대사)

### ② 「잔소리」 탭 UI (`index.html` + `app.js`)
- 기존 기본 4말투 카드(4) · 상황 칩(12) · 4단계 카드(4) 그대로 유지
- 카드 아래 **`🎭 52종 말투 팩 더 보기`** 버튼 → `🎭 52종 말투 팩` 시트
  - 카테고리 탭 `전체 52` / `지역 가족 24` / `외국어 10` / `캐릭터 16` / `막내 동생 2` · 검색(`이름·지역·언어·설명·id`)
  - 52개 카드: 이모지·이름·설명·`lang · 지역` 칩·voiceChip·**4단계 미리보기(①~④ 치환 문장)** · **`🔊 미리 듣기`**(② 정각 대표 문장) · `이 말투 고르기`
  - 솔직한 안내: “사투리 글자 팩·캐릭터 말투는 기기 목소리가 억양·음색을 완전히 따라 하진 못해요. … 자연 목소리는 깔끔하게 읽혀요.”
  - `[기본 4말투 쓰기]` 버튼으로 한 번에 해제
- **선택**: `hb:nagPack` 에 팩 id 저장(보호자 확인 게이트 — 기본 말투 변경과 같은 규칙) · 기존 `hb:settings:v1` 의 `tone`(기본 4말투)은 그대로 보존 · `hb:nagStyle` 이라는 옛 키가 있어도 건드리지 않음(현재 빌드에 이 키는 없고 기본 말투는 `hb:settings:v1.tone` 에 저장)
- **배지 즉시 반영**: 「잔소리」 상단 `🎭 경상 엄마 [사투리 글자 팩]` 배지 · `tone-now` · 4단계 문구 · 더 보기 버튼의 “지금 사용 중” · 토스트 · **알람 배너** `🎭 52종 팩 · 사투리 글자 팩` 배지 · 타이머 종료 배너
- 기본 4말투 카드를 누르면 팩 선택이 풀리고 원래 말투로 복귀 · 새로고침 유지 · 탭 간 storage 동기화(`hb:nagPack`) · 가족 스냅샷 `settings.nagPack` 포함
- **외국어 TTS**: `SpeechSynthesisUtterance.lang` 에 팩의 BCP-47 정확히 지정 + `pickVoiceFor(lang, gender)` 로 기기 음성 중 `lang` 일치(없으면 언어 prefix → 없으면 `null`) 자동 선택 · 음성이 없어도 크래시 0 · ko 는 기존 `pickKoVoice()` 유지
- **부모 목소리 녹음 최우선 유지**: 녹음 키는 `pack:<id>|<상황>|<단계>`(팩 선택 시) 또는 `기존 말투 id|<상황>|<단계>`(기본 4말투). 알람·카드 모두 녹음이 있으면 `playRec` 먼저, 없으면 TTS/MP3
- 문구 수정(`hb:customphrases:v1`)도 팩 키로 동작 · 화면 문구 `{task}` 는 현재/해당 상황 블록 제목으로 치환
- `window.HB` 공개: `version '2.9'`, `getVoicePacks() · selectedPackId() · selectedPack() · activeTone() · openVoicePackSheet() · saveNagPack() · voiceConfig() · pickVoiceFor() · packPhrase()`
- **`audioUrl` 훅**: `speak()` 가 팩 `audioUrl` 이 있으면 `Audio` 로 먼저 재생(`__hbLastSpoken.via='mp3'`), 재생 거부 시 `tts-fallback` → TTS

### ③ `native-alarm.js` (네이티브 알람 동기화)
- `hb:nagPack` 선택 시 알람 item 의 `body`·`nagText` = 팩 단계 문장(app.js 와 같은 날짜 seed 로 ② 변형 선택 · `{task}`→블록 제목) · 종료 알람은 팩 ④ 완료 문장
- item 에 `voice`(`pack:<id>` 또는 기존 tone) · `packId` · `packName` · `packEmoji` · `voiceChip` · `lang` · `label`(`5분 전 예고`/`정각 출동`/`완료 칭찬`) 추가 — **기존 필드 `id · slotKey · triggerAtMs · title · body · voiceKey · nagText` 그대로**
- `voiceKey` = `pack:<id>|<상황>|<단계>` 녹음이 있으면 그 키 · `scheduleSignature` 에 body·packId 포함 → 팩을 바꾸면 즉시 재동기화
- 기본 4말투는 기존과 동일(`packId ''`, `voice 'coach'`)

### ④ SW · 배포
- `sw.js`: `CACHE = 'haru-block-v11'` · `PRECACHE`/`CODE_KEYS` 에 `voice-packs.js` 추가
- `index.html`: `<script src="voice-packs.js"></script>` 를 `phrases.js` 뒤 `app.js` 앞에 추가 · meta 설명에 “52종 말투 팩” 반영 · v11 CSS(`.vp-*`, `.alarm-badge`)
- 피클 미니앱 `8f1669e3-…`: `mini-apps/haru-block/` 에 파일 복사(index.html 은 `<title>잔소리 스케줄러</title>` 로 유지) → `mini-app update` (11파일 + 페이지 · 저장값 5개 보존)
- 안드로이드 APK `2.8-auto` 는 원격 로드라 자동 반영 · `work/haru-block-android/…/www/` 사본은 건드리지 않음(기존 참고본과 바이트 동일 아님 — v11 부터 `native-alarm.js` 가 팩 연동으로 수정됨)

## 2. 검증 결과

### `v11_voice_packs_qa.py` — **68/68 PASS** · console errors 0
| 그룹 | 수 | 핵심 확인 |
|---|---:|---|
| A 정적·데이터 | 26 | CACHE v11 · voice-packs.js 프리캐시/스크립트 순서 · HB.version 2.9 · hb:nagPack · native-alarm 연결 · `먼지` 0 · 태국어 0/러시아어 포함 · 52 id 정확(누락 0) · 그룹 24/10/16/2 · lang 10 정확 · 416문장 전부 고유 · 4단계 각 2문장 · audioUrl null · voiceTag natural 26/beta 26 · 칩 3종 |
| B UI 흐름 | 27 | 기존 4/12/4 유지 · 더 보기 버튼 · 시트 탭 5개·카드 52 · 4단계 미리보기·미리 듣기 · 탭 필터(10/16/24/2/52) · 검색(러시아·경상·호랑이·담임·결과 없음) · 미리 듣기 lang(en-US/ja-JP/ru-RU/it-IT) + `{task}` 언어 낱말 · 잠긴 상태 게이트 → 통과 후 `hb:nagPack` 저장 · 배지·문구·tone-now·active 0 · 새로고침 유지 · 일본어 팩 선택→4단계 일본어·lang ja-JP · coach 클릭 복귀 · 기본 4말투 쓰기 · audioUrl 훅(`via mp3`) |
| C 알람·녹음·native | 14 | 알람 배너 배지·kicker·치환 문구 · 알람 TTS 팩 목소리 · **부모 녹음 우선(팩 키)** · 기본 말투 녹음 우선 유지 · 모의 네이티브 64 items · 기존 필드 유지 · packId/voice/lang/voiceChip · label 3종 · body/nagText 치환 · 수학 블록 제목 · 녹음 `voiceKey` · 일본어 팩 재동기화 · 되돌리면 기존 규칙 · SW 등록 0 |
| D 반응형 | 6 | 390×844 · 320×568 잔소리 탭/시트 가로 넘침 0 · 삐져나온 컨트롤 0 · 버튼 44px+ · 콘솔 오류 0 |

### 회귀 (v9 스위트 → v11 경로·캐시·버전 문자열만 치환) — **789/789 PASS**
| 스위트 | 결과 | 비고 |
|---|---|---|
| `rename_check_v11.py` | 26/26 | 이름(잔소리 스케줄러) · 390/320 · 허브 · SW v11 |
| `main_qa.py` | 150/150 | 제목 기대값만 현재 제목으로 갱신 |
| `v3_regress.py` | 88/88 | |
| `v4_qa.py` | 72/72 | |
| `v5_ui_qa.py` | 64/64 | |
| `v6_scroll_gutter_qa.py` | 42/42 | |
| `v7_codex_hb_qa.py` | 102/102 | HB-07 이전 버전 = `backup/20261223-haru-block-v11`(v10/2.7) 로 지정 |
| `v8_spotlight_qa.py` | 79/79 | |
| `v9_features_qa.py` | 85/85 | A.04 는 native-alarm 바이트 동일 대신 v11 팩 연동 마커 확인으로 교체 |
| `back_qa.py` | 35/35 | |
| `family_qa.py` | 34/34 | |
| `visual_qa.py` | 12/12 | 오프라인 제목 기대값만 갱신 |

### 라이브 (`live_check.py`) — **24/24 PASS**
- 해시 13종 로컬=라이브 일치(`voice-packs.js` 포함) · 허브 카드 · HB.version 2.9 · 제목 · 잔소리 탭 · 시트 52카드 · 미리 듣기 `ja-JP`/算数 · 경상 엄마 선택(`hb:nagPack`·배지·4단계) · 알람 배너 · SW `haru-block-v11`(voice-packs.js·app.js 캐시) · 320 넘침 0 · 콘솔 오류 0

## 3. 대표 스크린샷 (`shots/`, 모두 read_file 로 직접 확인)
- `v11-01-nag-pack-selected.png` — 「잔소리」 탭 · 경상 엄마 선택: 상단 배지 `🎭 경상 엄마 [사투리 글자 팩]` · 4단계 경상 사투리 · 더 보기 버튼 “지금 사용 중” (390×844)
- `v11-02-pack-sheet-390.png` — 🎭 52종 말투 팩 시트: 탭 5개 · 검색 · 안내 · 서울 엄마 카드(4단계 미리보기·미리 듣기·이 말투 고르기) (390×844)
- `v11-03-alarm-banner.png` — 알람 배너: `경상 엄마 · ② 정각 · 사고력·도형·복습 챌린지` + `🎭 52종 팩 · 사투리 글자 팩` 배지 + 치환된 팩 문장
- `v11-04-nag-jp.png` — 일본어 팩 선택: 4단계 일본어(算数 치환) · 자연 목소리 배지
- `v11-05-pack-sheet-320.png` — 320×568 시트(지역 가족 24 탭) 가로 넘침 0
- `live-v11-01-nag.png` · `live-v11-02-alarm.png` · `live-v11-03-320.png` — 라이브 화면
- `v11-01b-nag-little.png` · `v11-02b-pack-sheet-lang-390.png` — 막내 여동생 선택 · 외국어 탭

## 4. 배포 산출물 (`work/happystudy/haru-block/`)
| 파일 | 바이트 | sha256 |
|---|---:|---|
| `index.html` | 107,706 | `5c12d1436b6ce62f6610b97974e291274676eee83ddd2d8f9dd16a05de7ed7d2` |
| `app.js` | 338,816 | `d97bd2aa828d8b02485f8e0043ed950247db4c0fef030c7f236df825065fc0ec` |
| `voice-packs.js` | 63,465 | `cdf01a55f260537b5057d4eb6088793c37ce77831c034ec671873dbfba085856` (신규) |
| `native-alarm.js` | 27,884 | `448f8e8f097622676eda3ca13b33695c98c0f7dd77381b7d2600a51e4c4e379f` |
| `sw.js` | 6,039 | `ae1301c02be2fe8454382d91cbbb4791cfdc7c79fb1501d743db2d689b837028` |
| `phrases.js` | 33,505 | `0d2481621f5e1535566d8c82aa50633a1043c89739f6c9f27d4f6dc7e531d8f2` (변경 없음) |
| `manifest.webmanifest` | 1,263 | `46c5875a9c047c466f42b387eaeeaf0c56d793752a19a816fa2ae703fe035d61` (변경 없음) |

## 5. 파일
- `v11_voice_packs_qa.py` — v11 신규 QA(이 문서 상단 표)
- `main_qa.py` · `v3_regress.py` · `v4_qa.py` · `v5_ui_qa.py` · `v6_scroll_gutter_qa.py` · `v7_codex_hb_qa.py` · `v8_spotlight_qa.py` · `v9_features_qa.py` · `back_qa.py` · `family_qa.py` · `visual_qa.py` · `rename_check_v11.py` — 회귀(경로·캐시·버전 치환)
- `live_check.py` — 라이브 검증 · `common.py` · `results-*.json` · `run-*.log` · `issue9-comment-v11.md`
