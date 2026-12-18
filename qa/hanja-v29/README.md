---
title: "한자 아지트 v29 — 풀스크린 플래시카드 + 중국어 발음 오프라인 스프라이트 내장"
kind: qa-evidence
---

> 대상: `hanja-chinese` **v29** (서비스워커 `hanja-chinese-v29`) · 커밋 `toheartgirl/happystudy` main
> 현정님 지적(2026-12-18 15:41): ① "플래시카드는 화면 가득 크게 보여야지 이게 뭐야" ② "발음은 왜 안나오고 ㅡ.ㅡ"
> 원인: 안드로이드 피클 미니앱 WebView에는 `window.speechSynthesis`가 없어 기존 Web Speech 방식이 100% 실패.

## 1. 바뀐 것

### ① 풀스크린 플래시카드 (화면 가득)
| 화면 | v28 (이전) | **v29** |
|---|---|---|
| HSK 플래시카드 `#hkSheet` | 하단 바텀시트(화면 1/3) · 카드 322px · 앞면 발음 버튼 없음 | **390×844 꽉 찬 시트** · 카드 높이 710px · 단어 85.8px · 앞/뒷면 모두 큰 `🔊 중국어 발음` 버튼(52px) |
| HSK 4지선다 `#hkSheet` | 바텀시트 | 풀스크린 시트 · 보기 54px · 질문 단어 42px |
| 교과서 어휘 플래시카드 `#tbSheet` | 바텀시트 · 카드 작음 | 풀스크린 · 카드 710px · 앞면에도 `🔊 중국어 발음` · 뒷면 `🔊 한국어` + `🔊 중국어 발음` |
| 교과서 4지선다 `#tbSheet` | 바텀시트 | 풀스크린 |
| 5종 암기 훈련 뒤집기 카드 `#train` | 카드 340×322 상단 고정 · 작은 🔊 아이콘 | **화면 가득 카드** · 한자 110~150px · 앞/뒷면 큰 `🔊 중국어 발음` · 하단 `다시 볼래요 / 외웠어요 ✓` 고정 |

- 공통: 시트 = `position:absolute; inset:0; height:100dvh; display:flex; column` → 헤더(`플래시카드 1 / 10 ✕`) 상단 고정 · 카드 `flex:1` 세로 중앙 · 하단 `‹ 이전 / 다음 ›` 고정.
- HSK 카드 뒷면에 **예문(중국어 + 병음)** 을 새로 크게 넣었다(기존에는 뜻만 있었음). 뜻·병음도 20~28px로 키움.
- 카드 안 🔊 버튼을 눌러도 카드가 뒤집히지 않게 클릭 처리 분리(`[data-tts]` 가드) · 카드 빈 곳을 누르면 뒤집힘 · 키보드 Enter/Space 지원.
- 전후 비교: `shots/compare-hsk-front.png`, `compare-hsk-back.png`, `compare-tb-front.png`, `compare-tb-back.png`, `compare-train-front.png`, `compare-train-back.png` (v28=git HEAD `f979f99` ↔ v29 같은 조건 캡처).

### ② 중국어 발음 오프라인 스프라이트 (`data-audio-zh.js` + `assets/zh-sprite.mp3`)
- **텍스트 추출**: 앱의 모든 `data-tts` 중국어 텍스트 **5,769개 고유(10,457자)**
  - HSK 단어 988 · 기초한자 간체(+어문회 추가) 1,797 · 한자 상세 중국어 단어(zhWords) 3,034 · 사자성어(간체·중국식 대체) 109 · 당시 44줄 · 교과서 어휘 606
  - 누락 0 (검증: `verify_v29_features.py` — 데이터에서 data-tts로 만들어지는 텍스트 전수와 인덱스 대조).
- **합성**: `edge-tts 7.4.2`, `zh-CN-XiaoxiaoNeural`, `WordBoundary`(단어별 offset/duration) 이벤트로 항목별 정확한 구간을 얻어 자름.
  - 요청 109배치(캐시 `_src/cache/`, 150자 단위 · 동시 4) — 429 없이 전건 성공, WordBoundary/항목 1:1 불일치 0건.
  - 자르기: 항목 경계 앞 10ms · 뒤 85ms(자연 무음 포함) → **앞 무음 최소 70.2ms(중앙값 99.9) · 뒤 무음 최소 51.5ms(중앙값 96.3)** = 항목 사이 120~200ms 패딩. 옆 항목과 겹치지 않게 간격 12ms 클램프.
  - 인코딩: **모노 22050Hz · 16kbps MP3(CBR)** → `assets/zh-sprite.mp3` **7,649,088B (7.65MB · 3,824.4초)** · 인덱스 `data-audio-zh.js` 139,764B
  - 형식: `window.HJ_AUDIO_ZH = { "动": [파일번호, 시작ms, 길이ms], ... }` + `window.HJ_AUDIO_ZH_META`
  - 왕복(인코딩→디코딩) 시프트 0ms · **무음 구간 0/5,769 · 최소 RMS 1,529** (전 항목 소리 있음).
- **재생 엔진(`TTS`)**:
  1. `TTS.speak(text)` → 인덱스에 있으면 스프라이트 재생 (`<audio>` + blob 주소·`currentTime` 시크 · 10ms 폴링으로 구간 끝에서 자동 정지 · `speaking` 표시). blob은 서버 Range 지원과 무관하게 어느 WebView에서도 구간 이동이 확실하고 메모리도 7.6MB만 쓴다.
  2. 페이지 로드 직후 스프라이트를 미리 받아 둠(`preload`) → 첫 🔊 탭이 바로 울림. 탭이 아직 준비 전이면 `loadedmetadata`에서 이어 재생.
  3. 스프라이트에 없는 문장만 `speechSynthesis` 폴백(기존 로직 유지) · 그것도 없을 때만 기존 안내 토스트.
  4. `TTS.speakLines` — 당시 전체 낭송은 줄 스프라이트를 이어서 재생(줄 사이 자동 진행).
  5. HSK 모의고사 듣기: `TTS.canZh(q.listen)` — 단어는 스프라이트로 재생되고 기기 음성 없어도 문제를 글로 보여 주지 않는다.
- **용량 판단**: 5,769개를 16kbps로 묶으면 실제 음성 길이(≈52분)+패딩 때문에 7.65MB가 나온다(브리프의 3~5MB 추정보다 큼). 8kbps(3.8MB)는 구간 SNR이 18.3→11.9dB로 떨어져 학습용 발음 품질이 나빠져서 택하지 않았다. SW 프리캐시 총량은 약 15MB → 22.6MB로, CacheStorage 쿼터(수GB)에서 안전하다. `verify_sw_v29.py`로 24건 프리캐시·업데이트 실패 롤백·버전 불변 모두 통과.
- **제외(한계)**: HSK 예문 999문장은 `data-tts` 버튼이 없고 모의고사 듣기(문장형, 회차당 소수)에서만 `TTS.speak`로 불린다. 스프라이트에 넣으면 +9,000자가 되어 용량이 두 배가 되므로 이번 범위에서 뺐다(기기 음성이 있으면 그대로 읽고, 없으면 기존처럼 문제를 글로 보여 줌). 한국어 `🔊 한국어` 버튼(data-ktts)도 기기 음성 사용 그대로다.

### ③ 서비스워커 `sw.js`
- `CACHE = 'hanja-chinese-v29'`, PRECACHE **25건** (`data-audio-zh.js`, `assets/zh-sprite-1.mp3`, `assets/zh-sprite-2.mp3` 추가).
- 미디어의 `Range` 요청은 캐시에 든 같은 파일을 잘라 **206 Partial Content**로 응답(구간 이동 보장). 캐시 쓰기·덮어쓰기 원칙은 v26과 동일.
- `APP_VERSION = 'v29'`, 하단 표기 `v29 · 2026-12-18 v29 검수`.

## 2. 검증 결과

| 스크립트 | 결과 | 내용 |
|---|---|---|
| [`verify_v29_features.py`](verify_v29_features.py) | **55/55 PASS · 콘솔 오류 0** ([`results-v29-features.json`](results-v29-features.json)) | speechSynthesis 제거(WebView) 상태에서 HSK 목록·HSK 플래시 앞/뒷면·교과서 앞/뒷면·뒤집기 앞/뒷면·기초한자 상세(단일 한자·중국어 단어)·당시 줄/전체 낭송이 실제 구간 재생+무음 아님(Web Audio 분석기 파형 진폭)+오류 토스트 0 · 풀스크린 치수/글자 크기/버튼 52px · 320px 넘침 0 · 스프라이트 인덱스 전수 |
| [`verify_v29.py`](verify_v29.py) | **67/67 PASS · 콘솔 오류 0** ([`results-v29.json`](results-v29.json)) | v28의 1,800자·어문회 21자·한국/중국 이중 획순·HSK·320px·모의고사 차단 전건 회귀 + **오프라인 재접속 🔊 饮料 스프라이트 재생** + 미니앱 사본(🧪 리모컨 보존) |
| [`verify_sw_v29.py`](verify_sw_v29.py) | **26/26 PASS** ([`results-sw-v29.json`](results-sw-v29.json)) | v29 프리캐시 25건 · 새 버전 파일이 올라와도 캐시 해시 불변 · 503 실패 시 반쪽 캐시 0 · 열린 탭 알림 · 정상 업데이트 시 학습기록 보존·중복 다운로드 0 |
| [`regress_smoke.py`](regress_smoke.py) | **12/12 PASS** ([`results-regress-v29.json`](results-regress-v29.json)) | 홈·한자 그리드·HSK 플래시/4지선다·교과서·사자성어·모의고사·오답노트 |
| [`live_check.py`](live_check.py) | 라이브 확인 ([`results-live-v29.json`](results-live-v29.json)) | `toheartgirl.github.io` v29 · SW 캐시 25건 · 파일 8개 해시 로컬=라이브 · 라이브에서 플래시카드 풀스크린 + 발음 재생 + 오프라인 재생 |

- 발음 분석: `verify_v29_features.py`는 페이지의 `<audio>`를 Web Audio `AnalyserNode`에 연결해 재생 중 파형 최대 진폭이 0이 아님을 확인한다(실제 디코딩·출력 신호가 있다는 증거).
- 회귀 스크립트 `verify_v29.py`·`verify_v29_features.py` 모두 `window.speechSynthesis`를 지운 저장소(안드로이드 피클 WebView)와 같은 조건에서 돌았다.

## 3. 스크린샷
- `shots/v29-02-hk-flash-front.png` · `v29-03-hk-flash-back.png` — HSK 플래시카드 풀스크린 앞/뒷면
- `shots/v29-05-tb-flash-front.png` · `v29-06-tb-flash-back.png` — 교과서 어휘 플래시카드
- `shots/v29-08-train-flash-front.png` · `v29-09-train-flash-back.png` — 뒤집기 플래시카드
- `shots/v29-04-hk-quiz.png` · `v29-07-tb-quiz.png` — 4지선다 풀스크린
- `shots/v29-10-hk-flash-320.png` · `v29-11-train-flash-320.png` — 320px
- `shots/compare-*.png` — v28 ↔ v29 전후 비교 6장
- `shots/live-v29-*.png` — 라이브 배포 화면

## 4. 빌드 재현
```
python3 work/happystudy/qa/hanja-v29/_src/build_audio.py     # edge-tts 필요 · 캐시 재사용
python3 work/happystudy/qa/hanja-v29/_src/build_mini_copy.py # 미니앱 사본(index+core/adapter, mp3 포함)
```
- `audio-build-report.json` — 빌드 통계(누락 0·무음 0·패딩·크기).
