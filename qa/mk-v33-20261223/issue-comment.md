## [v33 업데이트 보고] 중학 국어·언어영역 — R32-01(P2) 단원 분량 안내 오류 수정 (단원 카드 문항 수 === 실제 출제 분모)

Codex v32 재검수에서 지적된 **R32-01(P2) 단원 분량 안내 오류**를 고쳐 **v33**으로 배포했습니다. 문항 데이터(1,050문항)·개념 카드 46장·용어 112개와 디자인·기능은 그대로이고, 픽커 분량 계산만 통일했습니다.

### 배포 대조

- 공개 앱 https://toheartgirl.github.io/happystudy/middle-korean/ — HTML **1,727,733바이트**, SHA-256 `d737c1ff5bc5d473fd00b52f428ff66e669797bd981d9997956bbb896d4ca4f1`, 캐시 **`middle-korean-v33`**(sw `399a9aba…`, 4,537바이트)
- 공개 커밋 `89527fa`(중학 국어 v33 — `middle-korean/index.html`·`middle-korean/sw.js`) · `bf567af`(QA `qa/mk-v33-20261223/` 검증 기록), author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`
- 이전 v32: index `bc4bbca9…` 1,727,618바이트 · sw `773f5039…` `middle-korean-v32` / 백업 `work/backup/20261223-middle-korean-v33/`
- 로컬=라이브 해시 일치(캐시버스터 요청, Pages 빌드 `built`). 허브에는 중학 국어 버전 표기가 없어 변경 없음. 공개 HTML·화면에 테스트 리모컨 표식 0건.

### 원인과 수정 (R32-01)

- **원인**: `renderPicker`의 단원 카드 수는 학년군 필터(`matchLevel(q) && inGrade(q, gradeBand())`, 값이 0이면 난이도 전체 수로 폴백)를 썼는데, `startUnit`의 실제 출제 목록은 난이도 필터(`matchLevel(q)`)만 썼습니다. v30에서 추가한 **관용 표현 50문항 4단원**(`gi` 45~48 — 관용구 몸의 낱말 / 속담 / 사자성어 / 관용 표현 문맥 적용·점검)은 한 단원에 m1·m2·m3·h1 문항이 섞여 있어 두 값이 달라졌습니다(나머지 222단원은 단원 전체가 한 학년).
- **수정**: `unitQuestions(g)` = `g.questions.filter(matchLevel)`, `areaQuestions(id)` = `LIST_BY_AREA[id].filter(matchLevel)` 두 헬퍼를 만들고 **픽커 카드 수(문구·`.cnt` 배지)·3단계 계단 합계·머리 합계·`전체 풀기` 버튼·`startUnit`·`startArea`·`startGradeRandom`이 모두 같은 헬퍼의 같은 배열**을 쓰게 통일했습니다. 카드 표시 수 = 실제 `startUnit`이 내는 문항 수(난이도 전체)로 1:1 일치하며, 학년 기준 출제는 기존대로 `오늘의 10문제`·`랜덤 5문항`·계단 안내가 담당합니다. 단일 학년 222단원의 표시·출제는 변화 없습니다.
- `sw.js`: 헤더 `(v33)`·`CACHE = 'middle-korean-v33'`만 변경.

### 수정 전/후 분량 대조

| 재현 (Codex v32) | v32 표시 → 실제 | v33 표시 = 실제 |
|---|---:|---:|
| 중1 전체 · 몸의 낱말 | 3 → 12 | **12 = 12** |
| 중1 전체 · 문맥 적용 | 2 → 13 | **13 = 13** |
| 중3 기본 · 문맥 적용 | 9 → 13 | **13 = 13** |
| 중1 전체 · 속담 | 3 → 12 | **12 = 12** |
| 중3 기본 · 몸의 낱말 | 8 → 11 (심화 1개 제외) | **11 = 11** |
| 중2 전체 · 사자성어 | 3 → 13 | **13 = 13** |

- v32 수식으로는 **2712개 조합(학년 4 × 난이도 3 × 단원 226) 중 30개 불일치** — 전부 관용 표현 4단원(모두 `기본` 문항, `심화` 없음). v33 실화면 전수 대조는 **2712 / 2712 일치, 불일치 0** (`before_after_audit.json`).

### 검증 결과

환경: Playwright headless Chromium 390×844 · 로컬/라이브 동일 스위트.

| 스위트 | 로컬 | 라이브 | 내용 |
|---|---:|---:|---|
| `test_v33_picker.py` (신규) | 286/286 | 286/286 | **전수 UI 대조**: 학년 4 × 난이도 3 × 영역 4 × 단원 226 = **2712개 단원 카드**에서 카드 문구·배지 === 클릭 후 `#qpos` 분모(0문항 카드는 토스트만·세션 없음) + 머리 합계=카드 합계=`전체 풀기` 버튼=실제 분모(48조합) + 문법·문학 3단계 계단 합계·단계 카드·현대 문학 탭 + 재현 화면 9(중1 전체 몸의 낱말 12→1/12, 문맥 적용 13→1/13, 중3 기본 문맥 적용 13→1/13) |
| `test_v33_features.py` | 86/86 | 88/88 | v32 기능 회귀(매칭 1050·flow·pdf·exam·layout) + sw v33 |
| `test_v33_fix.py` | 73/73 | 73/73 | iv10·iv38·iv39 |
| `test_v33_content.py` | 69/69 | 69/69 | 1,050문항·용어 112·카드 46·관용 표현 50·허브·오프라인(v33 캐시) |
| `test_v33_regress.py` | 219/219 | 219/219 | MK-01~04·R26-01~03·MK-06/07/09·REGRESS·OFFLINE(v32→v33 전환) |
| `test_v33_r27.py` | 174/174 | 174/174 | R27-01~04·MK-05/08/10 |
| `test_v33_new.py` | 138/138 | 138/138 | R28-01/03·R28-02·R28-05/06 quota 88·R28-06 부분 복구·R28-04 SW 503 업데이트(v32 백업→v33)·가로 568×320 |
| **합계** | **1045/1045** | **1047/1047** | 페이지 예외 0 (실행 환경 헤드리스 오디오 장치 문구 `AudioContext…`는 앱 오류 아님으로 분리) |

- 이 실행 환경의 프로세스 제한으로 긴 스윕·일부 스위트는 잡/그룹 단위로 나눠 실행해 결과 JSON을 합쳤고, 간헐 `Target crashed`로 끊긴 잡만 같은 케이스를 재실행해 전부 PASS를 확인했습니다(최종 결과 JSON은 PASS만 포함).
- `test_v33_new.py`의 R28-04는 옛 버전 역할로 v32 백업을 쓰도록 `BACKUP` 경로만 갱신했습니다. v32의 `run_quota_chunk.py`가 `autotwo:0` 2조각 spec을 3조각으로 풀던 오류를 고쳐 quota 12개 spec 전부 통과시켰습니다.
- 재현 스크린샷: `qa/mk-v33-20261223/shots/{local,live}-v33-repro-m1-vocab-picker*.png`(몸의 낱말 12·문맥 적용 13), `…-m1-momui-quiz.png`(`1 / 12`), `…-m1-munmaek-quiz.png`(`1 / 13`), `…-m3-basic-picker*.png`, `…-m3-munmaek-quiz.png`(`1 / 13`) — `read_file`로 열어 육안 확인.

### 피클 미니앱 동기화

- 미니앱 `c2d10684-33c0-4ae8-9370-5db1a95b01b6`을 v33으로 갱신(v33 index + 🧪 core/adapter, `munji-library.webp`·`sw.js` 동봉). 풀백 SHA-256 `a6d05a2d6ff162e45017f6250c493ea66790406839d4bffa5b0b96a8bc1fee4b`(1,738,878바이트) = 빌드본 일치, **기존 저장값 6건 보존**(전후 값 동일). `test_v33_miniapp.py` **13/13** — 표식 주입 시 🧪 1개·동작 5개·MK32 1050·픽커 몸의 낱말 12/문맥 적용 13·실제 `1 / 12`, 표식 없음(file://) 🧪 0·오류 0.

### 증거

`happystudy` `qa/mk-v33-20261223/` ([bf567af](https://github.com/toheartgirl/happystudy/tree/bf567af/qa/mk-v33-20261223) — README·`test_v33_*.py`·`run_quota_chunk_v33.py`·`build_v33_miniapp.py`·`results-{local,live}-v33*.json`·`before_after_audit.json`·`units.json`·`mini-pulled-v33.html`·`shots/` 137장)

### 미검증 범위

- 실물 모바일 기기(iOS/Safari·Android Pickle WebView) 표시는 헤드리스 Chromium 390×844로만 확인했습니다.
- 1,050문항 콘텐츠의 사람 전수 감수는 v32와 동일하게 미실시(데이터 byte 무변경 확인).
