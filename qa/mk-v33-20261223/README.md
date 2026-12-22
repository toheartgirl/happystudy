# 중학 국어 v33 — 이슈 #6 Codex v32 재검수 R32-01(P2) 단원 분량 안내 수정

- 대상: `middle-korean/index.html` (v33, **1,727,733 B**, SHA-256 `d737c1ff5bc5d473fd00b52f428ff66e669797bd981d9997956bbb896d4ca4f1`), `middle-korean/sw.js` (`middle-korean-v33`, 4,537 B, SHA-256 `399a9aba372585460262da5ad0cecde773a81ddac99297a47ad9dc9020539cfe`)
- 이전: v32 — index `bc4bbca9…` 1,727,618 B · sw `773f5039…` `middle-korean-v32`. 백업: `work/backup/20261223-middle-korean-v33/` (v32 index·sw·manifest·webp·icons + `miniapp-pulled-before.html` = v32 미니앱 원문 `095b6697…`, 저장값 스냅샷 `state-before.json`)
- 공개 배포: https://toheartgirl.github.io/happystudy/middle-korean/ — 공개 커밋 **`89527fa`**(`middle-korean/index.html`·`middle-korean/sw.js`만 변경), author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`
- 라이브 해시: index `d737c1ff…` 1,727,733 B · sw `399a9aba…` 4,537 B — 로컬과 일치(캐시버스터 요청으로 확인, Pages 빌드 `built`). 허브(`happystudy/index.html`)에는 중학 국어 버전 표기가 없어 건드리지 않음.

## 고친 내용 (R32-01 P2 — 단원 분량 안내 오류)

### 원인
- `renderPicker`의 단원 카드 수: `g.questions.filter(q => matchLevel(q) && inGrade(q, gradeBand())).length` (학년군 필터, 내 학년+바로 아래 학년) — 값이 0이면 `u.n || u.all`로 난이도 전체 수를 대신 표시.
- `startUnit`의 실제 출제 목록: `g.questions.filter(matchLevel)` (학년군 필터 없음).
- v30에서 추가한 **어휘·한자성어의 관용 표현 50문항 4단원**(`gi` 45·46·47·48 — 몸의 낱말 / 속담 / 사자성어 / 관용 표현 문맥 적용·점검)은 한 단원 안에 m1·m2·m3·h1 문항이 섞여 있어, 학년군 필터 결과와 난이도 전체 수가 달라졌습니다. 나머지 222단원은 단원 전체가 한 학년이라 두 값이 항상 같았습니다.

### 수정 (단일 헬퍼로 통일)
- `function unitQuestions(g){ return g.questions.filter(matchLevel); }` · `function areaQuestions(id){ return (LIST_BY_AREA[id] || []).filter(matchLevel); }` 두 헬퍼를 추가하고
  - `renderPicker` 단원 카드 수(문구 `… · N문항`과 오른쪽 `.cnt` 배지) = `unitQuestions(g).length`
  - `renderPicker` 3단계 계단 합계 = 단계별 카드 수의 합(`u.n`)
  - `renderPicker` 머리 합계 = `areaQuestions(area.id).length`
  - `startUnit` 출제 목록 = `unitQuestions(g)`
  - `startArea`(전체 풀기) 목록 = `areaQuestions(areaId)` · `startGradeRandom` 풀 = `areaQuestions(areaId)`
  이 모두가 **같은 함수의 같은 배열**을 쓰므로 카드 표시 수 === 실제 출제 분모가 구조적으로 보장됩니다.
- 학년 필터(`inGrade(q, gradeBand())`)는 픽커 표시에서만 쓰이고 있었고 `u.n || u.all` 폴백 때문에 v30 이전에는 화면에 드러난 효과가 없었습니다(단일 학년 단원은 `n===all` 또는 `n===0→all`). 그래서 이번 수정은 단일 학년 222단원의 표시·출제를 바꾸지 않고, 혼합 학년 4단원만 **실제 출제되는 난이도 전체 문항 수**로 표시하게 합니다. 학년 기준 출제는 홈의 `오늘의 10문제`·`랜덤 5문항`·계단 안내에서 그대로 유지됩니다.
- 데이터(1,050문항·STUDY 46장·GLOSSARY 112개)와 디자인·기능은 변경 없음. `sw.js`는 헤더 주석 `(v33)`·`const CACHE = 'middle-korean-v33'`만 변경.

### 수정 전/후 분량 대조 (2712 = 학년 4 × 난이도 3 × 단원 226)
- 수정 전(v32 수식): **30개 조합 불일치** — 모두 관용 표현 4단원(모두 난이도 `기본` 문항, 심화 없음)
  - 중1 전체: 몸의 낱말 3→12 · 속담 2→12 · 문맥 적용 2→13
  - 중3 기본: 몸의 낱말 8→11 · 속담 8→12 · 사자성어 7→13 · 문맥 적용 9→13 (Codex 재현 `9→13`과 일치)
  - 그 밖에 중1 기본, 중2 전체·기본, 중3 전체, 고1 전체·기본에서 같은 4단원 불일치
  - 전체 목록: `before_after_audit.json`
- 수정 후(v33): **0개 불일치** — 2712/2712 카드 표시 === 실제 출제 분모 (로컬·라이브 각각 전수 UI 대조)

## 검증

환경: Playwright headless Chromium, 뷰포트 390×844, 로컬 `http://127.0.0.1:8895/happystudy/middle-korean/`, 라이브 `https://toheartgirl.github.io/happystudy/middle-korean/`.
이 실행 환경의 프로세스/스레드 제한 때문에 긴 스윕·일부 스위트는 잡(job)·그룹 단위로 나눠 실행하고 결과 JSON을 합쳤습니다(실패한 잡만 같은 케이스 재실행). 헤드리스 오디오 장치 문구(`The AudioContext encountered an error…`)는 앱 오류가 아닌 환경 잡음으로 분리해 기록했고, 페이지 예외는 0건입니다.

### 신규: `test_v33_picker.py` — R32-01 전수 UI 대조 (로컬 286/286 · 라이브 286/286)
- **exhaustive**: 학년 4(예비중·중1 / 중2 / 중3 / 고1 공통) × 난이도 3(전체·기본·심화) × 영역 4(비문학 독해·문학·문법·어휘) × 모든 단원 226 = **2712개 단원 카드**
  - 실제 피커 화면의 카드 문구(`… · N문항`)와 `.cnt` 배지 === 카드 클릭 → 퀴즈 화면 `#qpos`의 분모(`1 / N`)를 전부 대조. 0문항 카드는 클릭 시 `이 난이도의 문항이 없습니다.` 토스트만 뜨고 세션이 열리지 않음(0 === 0).
  - 픽커 머리 합계 === 카드 수 합계 === `전체 풀기 · N문항` 버튼 === 실제 전체 풀기 `1 / N` (48개 학년×난이도×영역 조합 전부)
  - 문법·문학 `3단계 계단` 합계 === 그 단계 카드 합계, 단계 화면 카드 = 그 단계 단원, 문학 `현대 문학` 탭 카드 = step 없는 단원
- **repro**: Codex R32-01 재현 3건 실제 화면 + 스크린샷
  - 중1 전체: 몸의 낱말 카드 **12문항** → 시작 시 `1 / 12` · 문맥 적용 카드 **13문항** → `1 / 13` · 속담 12 · 사자성어 13
  - 중3 기본: 문맥 적용 카드 **13문항** → `1 / 13` · 몸의 낱말 11(심화 iv12 1개 제외) · 속담 12 · 사자성어 13
- 스크린샷: `shots/{local,live}-v33-repro-m1-vocab-picker*.png` · `…-m1-momui-quiz.png` · `…-m1-munmaek-quiz.png` · `…-m3-basic-picker*.png` · `…-m3-munmaek-quiz.png` — `read_file`로 직접 열어 확인: 피커 카드 `12`/`13`/`11` 표시와 퀴즈 상단 `1 / 12`, `1 / 13` 일치.

### 기존 회귀 스위트 (v32 스위트를 v33용으로 복사 — 버전 문자열·백업 경로만 갱신)
| 스위트 | 로컬 | 라이브 | 내용 |
|---|---:|---:|---|
| `test_v33_picker.py` (신규) | 286/286 | 286/286 | R32-01 전수 2712 카드 대조 + 머리·버튼·계단·탭 + 재현 화면 9 |
| `test_v33_features.py` | 86/86 | 88/88 | v32 기능(data 매칭 1050·flow·pdf·exam·layout) + 버전 확인 `middle-korean-v33` |
| `test_v33_fix.py` | 73/73 | 73/73 | iv10·iv38·iv39 데이터 + 오답→오답 노트→복습 정답 흐름 |
| `test_v33_content.py` | 69/69 | 69/69 | 1,050문항·용어 112·카드 46·관용 표현 50·further·허브·오프라인(v33 캐시) |
| `test_v33_regress.py` | 219/219 | 219/219 | MK-01~04·R26-01~03·MK-06/07/09·REGRESS·OFFLINE(v32→v33 전환) |
| `test_v33_r27.py` | 174/174 | 174/174 | R27-01~04·MK-05/08/10 |
| `test_v33_new.py` | 138/138 | 138/138 | R28-01/03 19·R28-02 10·R28-05/06 quota 88·R28-06 부분 복구 5·R28-04 SW 503 업데이트 12(v32 백업→v33)·가로 568×320 4 |
| **합계(미니앱 별도)** | **1045/1045** | **1047/1047** | 페이지 예외 0 (헤드리스 AudioContext 장치 문구 제외) |

- `test_v33_new.py`의 `R28-04`는 옛 버전 역할로 `work/backup/20261223-middle-korean-v33/`(v32)을, 새 버전으로 현재 v33 소스를 사용하도록 `BACKUP` 경로만 바꿨습니다.
- `run_quota_chunk_v33.py`의 v32 도우미 버그(`autotwo:0` 같은 2조각 spec을 3조각으로 풀던 것)를 수정해 quota 12개 spec(88검사) 모두 통과했습니다.

### 피클 미니앱 동기화 (`c2d10684-33c0-4ae8-9370-5db1a95b01b6`)
- `build_v33_miniapp.py`: 공개 v33 index + 🧪 core(`work/backup/20261221-mk-v30-pre/remote-core-block.txt`) + adapter(`work/tmp/remote_adapter.txt`). 같은 방식으로 v32 index를 조립하면 기존 v32 미니앱 풀백과 **byte 일치(`095b6697…`)** 확인 후 v33 빌드.
- `mini-app update` → source_path `work/backup/20261223-mk-v33-miniapp/miniapp-index.html`, 동봉 `munji-library.webp`·`sw.js`. **기존 저장값 6건 보존**(업데이트 전후 값 동일, 해시 `980fe803…`; 원문은 로컬 `work/backup/`에만 보관).
- 풀백 `mini-pulled-v33.html` SHA-256 `a6d05a2d6ff162e45017f6250c493ea66790406839d4bffa5b0b96a8bc1fee4b` (1,738,878 B) = 빌드본과 일치.
- `test_v33_miniapp.py` **13/13**: 표식 주입 시 🧪 on·버튼 1·동작 5·MK32·1050 매칭·v31 문항 로드·픽커 몸의 낱말 12/문맥 적용 13·실제 `1 / 12`(스크린샷 `shots/v33-miniapp-pickle-quiz-390.png`), 표식 없음(file://) 🧪 0·오류 0.

## 파일
- 스크립트: `test_v33_picker.py` · `test_v33_features.py` · `test_v33_fix.py` · `test_v33_content.py` · `test_v33_regress.py` · `test_v33_r27.py` · `test_v33_new.py` · `test_v33_miniapp.py` · `run_quota_chunk_v33.py` · `build_v33_miniapp.py` · `dump_units.py` · `browser_helper.py`
- 결과: `results-{local,live}-v33{picker,picker-repro,features,fix,content,regress,r27,new}.json` · `results-local-v33miniapp.json` · `before_after_audit.json` · `units.json` · `sweep-failures.json`(빈 배열) · `*-{local,live}.log`
- 미니앱 증거: `mini-pulled-v33.html`
- 기준 데이터: `full_v29.json` · `full_v31.json` (v32에서 그대로 — 데이터 무변경 대조용)
- 스크린샷: `shots/` 137장 (v33 재현·미니앱 15장 + v32에서 복사한 회귀 스위트 출력)

## 미검증 범위
- 실물 모바일 기기(iOS/Safari·Android Pickle WebView)에서의 표시는 헤드리스 Chromium 390×844로만 확인했습니다.
- 1,050문항 콘텐츠의 사람 전수 감수는 v32와 동일하게 미실시(데이터 byte 무변경 확인).
