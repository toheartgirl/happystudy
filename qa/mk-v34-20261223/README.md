# 중학 국어 v34 — 1,050문항 문제·해설 품질 + UI 디테일 고도화

- 대상: `middle-korean/index.html` (v34.1, **1,832,234 B**, SHA-256 `81d115436666bf079845158e161c10cad79882624d1d7ccf3d563754447631b7`), `middle-korean/sw.js` (`middle-korean-v34`, 4,537 B, SHA-256 `c7d524e1e9dc3db111ca787a384f07ed227a141f8f79c4b5f907bbb761a76daa`)
- 이전: v33 — index `d737c1ff…` 1,727,733 B · sw `399a9aba…` `middle-korean-v33`. 백업: `work/backup/20261223-middle-korean-v34/` (v33 index·sw·manifest·webp·icons)
- 공개 커밋(둘 다 author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`):
  - **`0ea7ac5`** — v34 본편(콘텐츠 감사·한 줄 팁·UI 폴리시·SW v34·QA)
  - **`c7a667d`** — v34.1(복습지 PDF 빈 꼬리 쪽 제거) + QA 갱신 + 미니앱 재동기화
- 라이브: https://toheartgirl.github.io/happystudy/middle-korean/ — index `81d11543…` 1,832,234 B · sw `c7d524e1…` 4,537 B · manifest `05b3b3be…` · munji-library `54497a36…` · icons `9cfb5395…`/`f3073b84…` 모두 로컬과 일치(캐시버스터 확인, Pages 빌드 후). 허브(`happystudy/index.html`·`sw.js`)는 변경 없음(해시 일치 확인).
- 피클 미니앱 `c2d10684-33c0-4ae8-9370-5db1a95b01b6` 동기화: `mini-app update` 후 `mini-app pull` SHA-256 **`34b7e3ea1b0057a865666561d1497180ff3dca95835512074bfff745749d93fa`** (1,843,379 B) === 빌드본. 저장값 6건(`mid_kor_stats`·`streak`·`last_date`·`wrong_list`·`total_solved`·`total_correct`) 업데이트 전후 완전 동일. 미니앱 빌드 = 공개 index + 🧪 test remote core/adapter(검증용), v33 원문 재구성 해시 `a6d05a2d…` 일치 확인 후 빌드.

## 1) 1,050문항 전수 감사 결과와 교정

동작 확인용 덤프 `full_v33.json`(v34 패치 전 1,050문항·STUDY 46·GLOSSARY 112)로 전수 검사 → `digest/*.txt`.

| 감사 항목 | 결과 |
|---|---|
| 정답 위치 편중 | **균형** — 4지선다 131/131/131/133, 5지선다 105/107/105/103/104 (재배치 불필요) |
| 중복 ID · 같은 문항 내 중복 보기 · 형식 오류 | 0 |
| 오답 정리(`note`)가 모든 오답 선지 ①~⑤ 지목 | 1,050/1,050 |
| `why`/`note` 45자 미만 · 중복 문장 | 0 (단, `v175` why의 같은 문장 반복 1건 → 교정) |
| `why`가 `정답은 ①~⑤`로 끝나는 군더더기 | 35건(글자 모두 정답 일치) → 36개 why 재작성으로 정리 |
| “밑줄 친 말” 발문인데 밑줄 없음 | `g19`(높임 어휘)·`v99`(의성어) → 보기 4·5개에 `<span class="ul">…</span>` 적용 |
| 발문 어색(조사 중복) | `r26q4` “누가 시켜서 하는 놀이가 놀이가 아니라고” → “놀이는 놀이가 아니라고” |
| 자주 틀리는 표기(금새·웬지·몇일·오랫만·설겆·할께·어떻해·반듯이·됬) | 모두 의도된 오답 선지·해설 설명용으로 확인(오류 0) |

- **교정 39문항**: `why` 재작성 36 (`h1l04 h1l07 h1l17 h1l24 g76 g89 g102 h1g58 v68 v115 v120 v123 v124 v125 h1v03 h1v04 h1v05 h1v06 h1v07 h1v14 v146 v148 v152 v158 v165 v177 v178 v191 v193 v204 v206 v212 v219 v220 v221 v175`) + 보기 밑줄 2(`g19`·`v99`) + 발문 1(`r26q4`). 전부 `MK34_Q` 런타임 패치 맵으로 주입(기존 `MK30_Q` 뒤)해 원본 데이터와 diff를 분리. v31 원문 대조로 “교정 39문항 외 1,011문항 무변경”을 자동 검증(`test_v34_features.py`).
- **‘한 줄 팁’ 신설 1,050개** (`tips/reading-01…vocab-02.txt`, `id|tip`): 문항별 손저작·전부 고유(중복 0), 길이 13~50자·평균 30.2자, `~해요/예요` 말투, HTML·파이프 없음. 틀리면 **정답 근거(why) → 오답 정리(note) → 💡 한 줄 팁(tip) → 배경지식 → 개념 연결** 순으로 보이고, 정답일 때도 표시.

## 2) UI 디테일 폴리시

- **한 줄 팁 카드**: 밀크-앰버 카드(라이트 `#FFF9E6→#FFFDF6`·테두리 `#E6D49E`, 다크 `#2B2415→#1F1B12`·테두리 `#5E4E26`), 라벨 11px/본문 14.5px 600(대비 6.06 / 11.59, 다크 9.53). 퀴즈 해설(`#fbTipRow`)과 모의고사 검토(`#exTipRow`)에 공통 적용, 문항 전환 시 초기화. **오프라인 복습지 PDF 해설지에도 ‘한 줄 팁’ 섹션 추가**(`drawSolutionPdf`).
- **대비 4.5:1+**: 라이트 `--muted` `#78829A`(3.65) → **`#5B6579`**(5.65/종이, 5.86/카드, 5.17/line-2, 5.12/navy-tint). 홈 pill 라벨 `#A08E70`/`#9C8567`(3.5/3.2) → `#7A6547`/`#7A5E2E`(5.46/5.95), pill p3 `#0E8A62` → `#0B7A56`. 오답 노트 갈래 태그(`.wb-tag`) 흰 글씨 on 컬러(주황 2.2 등) → **연한 tint 배경 + 진한 글씨**(`data-wc` 5갈래, 다크 변형 포함, 최소 4.5+). 페이지 전체 가시 텍스트를 순회하는 자동 대비 감사(라이트·다크, quiz/feedback/picker/wrongboard) 모두 위반 0.
- **터치 44px+**: `.qback` 34→44 · `.qsnd` 30→44 · `.sheet-x` 28→44 · `.hub-clear` 22→44 · `.pick-seg`/`.lvseg`/`.pick-tabs`/`.ex-seg` 버튼 min-height 44 · `.pick-u` min-height 56 · `.weak-btn` 38→44 · `.fbc-chip` 30→44 · `.sheet-rel button` 44.
- **타이포 위계**: `.qtext` 17→17.5px, `.choice` 14.5→15px(패딩 13), `.verdict` 15px/`.ans` 13px, `.fb-row p` 13.5→14px, `.fb-tag` 9.5→11px, `.qbadge` 10→11px, `.qno` 11.5px, `.pick-h` 21px/.pick-sub 13px/`.pick-u b` 14px·700/`.cnt` 11.5px, `.weak-head` 15px/`.weak-lead` 12.5px/`.weak-cat-name` 16px/목록 13px, `.wb-tag` 10.5px/`.wb-q` 14px, `.wb-item-tag` 11px, `.note-line` 13.5px.
- **PDF 빈 꼬리 쪽 수정(v34.1)**: 해설 마지막 문항 뒤 구분선 `pdfNeed(st,30)`이 쪽을 새로 열어 마무리 문장만 얹힌 꼬리 쪽이 생기던 문제 → 남은 자리가 없으면 구분선 생략, 마무리 문장은 마지막 쪽 꼬리말 자리에. 10문항 전체 복습지 9쪽(빈 쪽 0, 최소 dark 68)·갈래별 4쪽(빈 쪽 0) 확인.
- **3뷰포트 넘침 0**: 390×844 · 320×568 · 740×360에서 홈·픽커·퀴즈+해설(팁 카드 포함) 가로 넘침 0, 팁 카드가 뷰포트 안·`오답 정리`와 겹침 0.
- SW: 헤더 `(v34)` · `const CACHE = 'middle-korean-v34'`. PRECACHE 목록 동일.

## 3) 검증 결과

환경: Playwright headless Chromium 390×844(모바일) 중심 + 320×568·740×360·다크, 로컬 `127.0.0.1:8892`, 라이브 `https://toheartgirl.github.io/happystudy/middle-korean/`. single-process 브라우저 제한으로 전수 픽커 스윕은 `--job` 48조각으로 나눠 돌리고 `--merge`로 합침(실패 조각만 재실행). 스크린샷은 multi 모드(`shots_v34.py`).

| 스위트 | 로컬 | 라이브 | 내용 |
|---|---:|---:|---|
| `test_v34_quality.py` (**신규**) | 44/44 | 44/44 | 팁 1050(전부 고유·13~50자·고유 1050)·정답 위치 균형·note 전 오답 지목·why 중복/군더더기 0·감사 교정 39·팁 렌더(오답·정답·순서·스타일)·터치 44·타이포·대비 4.5(라이트/다크)·wb-tag tint·픽커 카드·3뷰포트 넘침 0·페이지 예외 0 |
| `test_v34_content.py` | 69/69 | 69/69 | 1,050문항·용어 112·카드 46·관용 표현 50·further·허브·오프라인(SW 캐시 `middle-korean-v34`만 활성) |
| `test_v34_features.py` | 88/88 | 88/88 | v32 기능(data 매칭 1050·flow·pdf·exam·layout) + v31 대조(교정 39 외 무변경) + SW v34 |
| `test_v34_fix.py` | 73/73 | 73/73 | iv10·iv38·iv39 데이터 + 오답→오답 노트→복습 정답 흐름 |
| `test_v34_regress.py` | 219/219 | 219/219 | MK-01~04·R26-01~03·MK-06/07/09·REGRESS·OFFLINE(v33→v34 전환) |
| `test_v34_r27.py` | 174/174 | 174/174 | R27-01~04·MK-05/08/10 |
| `test_v34_new.py` | 138/138 | 138/138 | R28-01/03·R28-02·R28-05/06 quota·부분 복구·R28-04 SW 503 업데이트(v33 백업→v34)·가로 568×320 |
| `test_v34_picker.py` | 286/286 | 286/286 | R32-01 전수 2712 카드 = 실제 분모(2712/2712, 불일치 0) + 재현 9 |
| `test_v34_miniapp.py` | 14/14 | — | 미니앱 pull=빌드 해시, 🧪 remote 1버튼/5액션, MK32 1050, R32-01, v34 팁 UI·MK34_Q, 일반 환경 remote off |
| **합계** | **1,105/1,105** | **1,091/1,091**(미니앱 별도) | 페이지 예외 0 (헤드리스 AudioContext 장치 문구 제외) |

### 스크린샷 (`shots/`, `read_file` 육안 확인)
- `v34-04-feedback-tip-390.png` — 오답 해설: 정답 근거 → 오답 정리 → **💡 한 줄 팁 카드** → 배경지식 → 개념 연결 → 다음 문제
- `v34-07-feedback-tip-320.png` · `v34-08-feedback-tip-740x360.png` · `v34-09-feedback-tip-dark-390.png` — 320 좁은 폭·가로·다크에서 팁 카드 배치
- `v34-10-g19-underline-390.png` — `g19` 보기 4개 모두 “할아버지의 나이/집/생일” 밑줄 표시(수정 확인)
- `v34-05-wrongboard-390.png` — 약점 보드: tint 갈래 태그·44px 버튼
- `v34-01-home-390.png` · `v34-02-picker-reading-390.png` · `v34-03-quiz-390.png` · `v34-06-picker-reading-320.png`
- `before-01…06` — v33 기준(수정 전) 화면
