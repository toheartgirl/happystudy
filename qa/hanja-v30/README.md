---
title: "한자 아지트 v30 — 따라 쓰기 글자체 SVG 통일 · 중국어 발음 Web Audio 엔진 · 간체 글꼴/65자 중국어 활용 · 모의고사·따라쓰기 접근성"
kind: qa-evidence
---

> 대상: `hanja-chinese` **v30** (서비스워커 `hanja-chinese-v30`, 캐시 48건) · 커밋 `toheartgirl/happystudy` main
> 2026-12-19 04:15~04:18 현정님 지적 5건 + 긴급 추가 지시 4건을 한 판에 반영

## 1. 바뀐 것

### ① 따라 쓰기 글자체 SVG 통일 (브리프)
- `③ 따라 쓰기`의 `.wrguide`(가이드)·`.wrtrue`(정답 겹쳐 보기)를 시스템 글꼴 텍스트에서 **필순 애니메이션과 같은 SVG 붓글씨 경로**(`strokeResolve(ch, lang, 'hanja')`의 `D.s`·`D.c`, `viewBox="0 0 1024 1024"`, `transform="translate(0,900) scale(1,-1)"`)로 교체 (`strokeGlyphSvg()` 신규).
  - 필순 자료가 이미 로드돼 있으면 즉시, 없으면 `loadStrokeAll()`이 끝나는 대로 교체. 로드 실패(네트워크 없는 극한) 때만 기존 텍스트 fallback 유지.
  - `① 획순 힌트`(`#wrHintSvg`)와 같은 좌표계라 가이드·힌트·정답 겹쳐 보기·애니메이션이 1:1 겹침 (`淚` 11획 경로 문자열 완전 일치 검증).
- **한국 획순 ↔ 중국 획순 탭 동기화**: `strokePlay`에 `onLang` 콜백 추가. 탭을 바꾸면 `.wrguide`·`.wrtrue`·`#wrHintSvg`도 같은 기준 자형으로 바뀜. 패널을 접었다 열어도 유지, 다음 글자로 가면 기본 한국 획순으로 리셋 (`慨` kr 14획 ↔ cn 12획으로 검증).
- 모의고사 PBT 필기(`.exwghost`)는 `strokeBlocked()` 원칙(모의고사 중 필순·힌트·정답 절대 비노출)에 따라 손대지 않음. 다른 따라 쓰기/연습 화면은 없음.

### ② 중국어 발음 — Web Audio 엔진 + 무음 180ms 재구축 (긴급 1·5)
- **원인**: v29는 `<audio>` blob + `setTimeout` 폴링이었고, 클립 사이 무음이 0ms(`min_gap=-1ms`)라 MP3 인코더 딜레이만큼 다음 글자 첫소리가 섞였으며, WebView 자동재생 잠금·seek 경합·blob 차단 가능성도 있었다.
- **엔진(`TTS` 전면 개편)**:
  - 1순위 **Web Audio**: 클릭 핸들러 **동기 시점**에 `AudioContext`(sampleRate 22050) 생성 + `resume()` → `fetch` → `decodeAudioData` → `AudioBufferSourceNode.start(0, s, d)` (`onended`로 시 낭송 줄 클립 체이닝). `setTimeout` 감시 없음.
  - 메모리: 스프라이트를 클립 경계에서 자른 **작은 조각 24개**(`assets/zh-chunk-01..24.mp3`, 각 ≈0.4MB)로 나눠 필요한 조각만 디코딩, `AudioBuffer` LRU 6개(조각당 ≈16.8MB · 최대 ≈100MB). v29처럼 32분짜리 2파일을 통째로 디코딩(≈330MB)하지 않는다.
  - 2순위 **HTMLAudioElement 폴백**(AudioContext 없음 또는 `decodeAudioData` 실패 시에만): 클릭 동기 시점에 `play()`로 잠금 해제, `seeked` 이후에만 끝 지점 판정, `play()` 거부는 토스트로 알림.
- **음원 재빌드**: v29 캐시(합성 원본)를 그대로 재사용하고 **새로 채운 64자 zhWords + 교정된 간체자 119개 텍스트**만 새 배치로 합성(edge-tts `zh-CN-XiaoxiaoNeural`). 클립마다 뒤에 **순수 무음 180ms**를 끼워 재조립, 24조각으로 인코딩.
  - 검증(MP3 디코딩 PCM 전 5,888클립): **최소 간격 179ms** · 간격 RMS 최대 2.2 · 앞 20ms RMS 최대 5.7 · 뒤 20ms RMS 최대 6.6 · 본문 RMS 최소 1,492 · 문제 0건 · 무작위 표본 24개 보고서 기록.
  - 인덱스 5,888건(기존 5,769 + 신규 119) · 앱의 모든 data-tts 텍스트 5,845개 커버(누락 0) · 총 9.93MB(24조각, 최대 조각 446KB).

### ③ 간체 글꼴 ☒ 깨짐 + 65자 중국어 활용 (긴급 2)
- **글꼴**: `--hanja`·`--sans`·`--serif` fallback에 `'Noto Serif CJK SC'`, `'Noto Sans CJK SC'`, 내장 `'HanjaZh'` 추가. 간체·중국어 표시 요소에 `lang="zh-CN"` + `--zhcn`(Noto Serif CJK SC → Noto Sans CJK SC → PingFang SC → Microsoft YaHei → HanjaZh → sans-serif) 적용.
  - **내장 서브셋 `fonts/hanja-zh.woff2`(597KB, Noto Serif CJK KR · OFL)**: 앱 데이터 전체 한자 **3,234자** 포함 → 시스템 글꼴에 없어도 간체자(鉴 등) 절대 ☒ 안 됨. 피클 미니앱은 `.woff2` 확장자를 올리지 않아(플랫폼 파일 형식 제한: css·js·mp3·woff 등) 같은 서브셋의 **`fonts/hanja-zh.woff`(816KB)** 도 두고, PWA `@font-face`는 woff2→woff 순, 미니앱 사본은 woff만 가리킨다(미니앱 45파일 업로드 확인).
  - 간체 표시 위치(상세 시트 간체 칸·중국어 활용·HSK 목록·교과서 어휘·사자성어 간체·당시 간체·퀴즈 보기 등)에 `lang="zh-CN"` 부여.
- **zhWords 64자 신규 + 간체 교정 45건**:
  - `data-hanja.js` 1,800자 중 비어 있던 65자 → 64자에 현대 중국어 활용 단어 2개씩 추가 (예: `鑑` 鉴别 jiàn bié·借鉴 jiè jiàn · `槪` 概念·大概 · `擧` 举行·选举 · `飮` 饮料·饮食 …). 한국 국자 **`畓`만 비워 두고** 상세 시트에 "한국에서 만든 국자(국내 한자)라 중국어 활용 단어가 없어요." 안내(🔊 0개).
  - 한국 이체자 간체 교정: `槪→概`·`敎→教`·`眞→真`·`飮→饮`·`飜→翻`·`戱→戏`·`氷→冰`·`遊→游` 등 43자 + `沈` simp 沈→沉·pinyin shěn→chén, `査` pinyin zhā→chá.
  - 새 simp·zhWords 119개 텍스트 중국어 음원을 스프라이트에 추가 합성(오프라인 🔊 동작).

### ④ 모의고사·따라쓰기 접근성 (긴급 3·4)
- **퀴즈 탭**: 부제목 `10문제 한 판 · 스피드 레이싱 · 실전 모의고사`, 모드 목록에 **`🏅 실전 모의고사`(`8~3급 · HSK`)** 버튼 추가 → `trOpen('exam')`.
- **한자 상세 시트**: `▶ 필순 보기` 옆에 **`✍️ 따라 쓰기`** 버튼. 누르면 그 글자(`h.trad`)를 첫 글자로 한 `③ 따라 쓰기`가 열리고 **`#wrSo` 획순 애니메이션 자동 열림**.
- **③ 따라 쓰기 기본 열림**: 들어가면 `#wrSo`가 열린 상태(버튼으로 접기 가능). 열림 상태에서는 위 칸 184px·애니메이션 160px로 줄여 한 화면에 들어오게 컴팩트 배치(같은 자형 글자 기준 `scrollHeight ≤ 뷰포트`).
- **홈**: `오늘은 어디로 갈까요?` 헤더 오른쪽에 **`✍️ 따라 쓰기 ›`**·**`🏅 모의고사 ›`** 칩 나란히. `레이싱·모의고사` 타일 → 퀴즈 탭 → 실전 모의고사 버튼.

### ⑤ Codex v29 재검수 7건 (`R29-01`~`R29-07`, 이슈 #3 댓글 7838452594)
- **R29-01 (P1) HSK IBT 병음→한자 후보 누락**: `pyCandidateScore()` 신규 — 성조 숫자(`ji4`)·성조 부호를 쓰면 성조까지 맞추고, 안 쓰면 성조 무시 앞부분 일치. 후보를 4개로 자르지 않고 전부 표시(12개씩 `더 보기`, 후보함 스크롤 `max-height:196px`). `季`가 `ji`/`ji4` 후보에 뜨고 선택·채점됨.
- **R29-02 (P1) 보기 4개 밖 후보 무시**: 후보 클릭 시 `q.options` 인덱스가 없어도 `{ label: 선택한 단어 }`로 저장(채점·해설은 글자 기준). `学生` 선택·정정·왕복 유지.
- **R29-03 (P1) 飮·飲·饮**: `飮.simp = 饮`(v30 데이터 교정) + 한자 검색 haystack에 `STROKE_CMP` 중국 번체형(`飲`) 포함 → 饮·飲·飮 모두 飮 검색. 획순 안내 `중국 간체 饮 7획 · 한국 정자 飮 13획 · 중국 번체 飲 12획` + 설명(飮 13획 食 9획 · 飲 12획 飠 8획 · 饮 7획)을 index·data-stroke-info 양쪽 동일하게.
- **R29-04 (P2) PBT 필기 오답 기록 왜곡**: `exMarkO/X`가 `pick=null`로 저장 → `exSubmit`이 `pick 0`을 선택지 0번(公交车)으로 읽지 않음. 필기 ×는 `chosen='×'`, ○는 정답 제외, 빈칸은 `''`.
- **R29-05 (P2) 교과서 어휘 단건 복습**: `retryOne`에 `mode==='tb'` → `TERMS.find(x => x.ko === it.src)`.
- **R29-06 (P2) 가로(740×360) 플래시카드 첫 줄 잘림**: `.fcx-card`/`.fcf`/`.fcb`를 `justify-content:flex-start` + 첫/마지막 자식 `margin:auto`(짧으면 가운데, 넘치면 위부터 스크롤) + `max-height:520px`에서 패딩·큰 글자 축소.
- **R29-07 (P3) 획순 설명 조사 오류**: `學 16획와는`·`学는` → `한국 한자 정자 學 16획 · 중국 간체 学 8획 — 자형·획 순서가 달라요.` (조사 없는 나열식).

## 2. 검증 결과

| 스크립트 | 결과 | 내용 |
|---|---|---|
| [`verify_v30_r29.py`](verify_v30_r29.py) | **29/29 PASS · 콘솔 오류 0** ([`results-r29-v30.json`](results-r29-v30.json)) | R29-01~07 각 재현 시나리오(ji/ji4 후보·더 보기·季 선택·学生 저장/정정/왕복 · 飲·饮 검색·飮 상세·HSK 饮 획순 리드 · PBT 필기 ×/○ 오답노트 · 교과서 단건 복습 · 740×360 플래시카드 스크롤 · 조사 오류 0) |
| [`verify_v30.py`](verify_v30.py) | **70/70 PASS · 콘솔 오류 0** ([`results-v30.json`](results-v30.json)) | 따라 쓰기 SVG 통일(淚 경로 일치·정렬) · 획순 힌트 · 가이드 ON/OFF · 지우기 · 정답 겹쳐 보기 · 자기평가 3버튼 · 中/韓 탭 동기화(慨 14↔12획) · 320px · fallback · Web Audio TTS(假·放假·请假·鉴·鉴别·饮料·시 낭송) · 피크 실측 · 무음 경계 실측 · HTMLAudio/디코드 실패 폴백 · 65자 zhWords·글꼴 · 퀴즈 탭/홈 칩/상세→따라 쓰기 · 모의고사 차단 · SW 48건 · 오프라인 재생 |
| [`verify_sw_v30.py`](verify_sw_v30.py) | **26/26 PASS** ([`results-sw-v30.json`](results-sw-v30.json)) | v30 프리캐시 48건 · 버전 불변(덮어쓰기 0) · 업데이트 실패 롤백 · 열린 탭 알림 · 정상 업데이트 시 v30 캐시 정리·학습기록 보존 |
| [`regress_smoke.py`](regress_smoke.py) | **12/12 PASS** ([`results-regress-v30.json`](results-regress-v30.json)) | 홈·한자 그리드·HSK 플래시/4지선다·사자성어·교과서·모의고사·오답노트 |
| [`live_check.py`](live_check.py) | 라이브 확인 ([`results-live-v30.json`](results-live-v30.json)) | `toheartgirl.github.io` v30 · SW 48건 · 파일 10개 해시 로컬=라이브 · 라이브 Web Audio 발음 · 오프라인 재생 |

- 음원 빌드 보고: [`audio-build-report.json`](audio-build-report.json)
- 빌드 재현: `python3 work/happystudy/qa/hanja-v30/_src/build_audio_v30.py` → `apply_zhwords.py` → `build_mini_copy.py`

## 3. 스크린샷
- `shots/v30-01-sheet-jian.png` — 鑑 상세(간체 鉴·鉴别/借鉴)
- `shots/v30-02-sheet-ta.png` — 畓 국자 안내
- `shots/v30-03-home.png` — 홈 칩(✍️ 따라 쓰기 / 🏅 모의고사)
- `shots/v30-04-quiz-tab.png` · `v30-05-quiz-exam.png` — 퀴즈 탭 실전 모의고사
- `shots/v30-06-sheet-to-write-jia.png` — 상세 → 따라 쓰기(假)
- `shots/v30-07-write-lei-guide-reveal-anim.png` — 淚 가이드·힌트·정답 겹쳐 보기·애니메이션
- `shots/v30-08-write-gai-cn-sync.png` — 慨 중국 획순 동기화
- `shots/v30-09-write-320.png` — 320px
- `shots/v30-10..13-*.png` — TTS 화면
- `shots/live-v30-*.png` — 라이브 화면
