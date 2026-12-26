# 한자 아지트 v39.1 — 이슈 #3 Codex v39 재검수 R39-01(P2)·R39-02(P2) 수정

- 대상: `toheartgirl/happystudy` main — 코드 커밋 `abc3723` (+ 이 QA 기록 커밋)
- 라이브: https://toheartgirl.github.io/happystudy/hanja-chinese/ · `APP_VERSION v39.1` · SW **`hanja-chinese-v39.1`** (프리캐시 49건)
- 미니앱 `69b0cc16-4e65-46ec-b4f9-a42289a7b915` v39.1 동기화 완료 (저장값 5개 유지)

## 1. Codex 지적 (issuecomment-8083953555, 2026-12-26 KST)

- **R39-01 P2** — 한자 공부실에서 來·從·坐 상세를 열면 `从(좆을 종)`으로 나오고 모의고사 해설에도 노출. 생성 원본과 c/o/t 총 7곳을 `좇을 종`으로 교정하고 세 카드·해설에서 재확인 필요.
- **R39-02 P2** — 苦盡甘來 상세에서 읽기·훈음은 `래`인데 구분 팁은 `내(來)`. 마지막 음절을 `래(來)`로 통일하고 상세·퀴즈 양쪽 확인 필요. (참고) 3급 PBT 90번 `苦盡甘□` 오답 해설에도 같은 팁이 빠졌는지 확인해 쉽게 반영 가능하면 함께 반영.

## 2. 수정

### R39-01 — `좆을 종` → `좇을 종` (7곳)

`qa/hanja-v39/_src/fix_v391.py`로 검사·교정:

- **data-deep.js** 7곳(필드 단위): `來.c` 1 · `從.c` 1 · `從.o` 1 · `從.t` 1 · `坐.c` 1 · `坐.o` 1 · `坐.t` 1 — 모두 `从(좆을 종)` → `从(좇을 종)`.
- **생성 원본** `work/hanja-v33-src/` — `hanjaDic.js`의 从·従 `"def":"좆을"` 2곳(뿌리), `auto-deep.json` 7곳, `deep-hanja.json` 7곳도 함께 교정.
- 전수 확인: `hanja-chinese/` 서빙 파일 전체(HTML·JS·SW·manifest 등)에 `좆` **0건**, DEEP 1,800자·DOM **0건**. 麥의 `來(올 래)` 등 다른 來 표기는 그대로. `좃·씹·새끼·보지` 등 유사 표기는 검색상 모두 정상 훈음(씹을·새끼·`듣지도 보지도 않을`) 또는 미수록 글자여서 수정 대상 없음(`data-hanja.js`의 `병신(丙申)`은 간지).

### R39-02 — 苦盡甘來 구분 팁 `내(來)` → `래(來)` + 모의고사 완성형 해설

- **data-deep.js 苦盡甘來 tip**: `'고(苦) → 진(盡) → 감(甘) → 내(來)'의 순서로 '쓴 것이 다하면 단 것이 온다'를 기억해요.` → **`… 감(甘) → 래(來)…`**. 상세 카드(`.itip`)·퀴즈 오답 해설(`.fd-tip`)이 같은 값을 쓴다.
- **children**: 사자성어 100개 해설 전체에서 `내(來)` 0 · 훈음 來 = `올 래`(읽기 고진감래)와 일치.
- **생성 원본** `work/hanja-v33-src/idioms.json`의 苦盡甘來 tip·ex2를 data-deep.js와 일치시킴(`내(來)`→`래(來)`, v38에서 고친 `쓴 것이 다하면 단 것이 온다`·예문 반영).
- **모의고사 완성형 사자성어 해설** (`index.html` `openExReview`): 완성형 문항(`q.idiom` 있음)은 빈칸 한자 카드(`q.trad`, 예: 來)만 보여 주고 성어 해설이 빠지던 것을, 한자 카드 + **사자성어 해설 카드(뜻풀이·구분 팁·유래 이야기·예문)**를 함께 붙이도록 수정. 3급 PBT `苦盡甘□` 오답 해설에서 `래(來)` 팁·유래가 보인다.
- 디자인·기능·저장 키 변경 없음. 데이터·해설 문구와 해설 카드 추가만.

### 버전

- `index.html`: `APP_VERSION = 'v39.1'`, 화면 표기 `v39.1 · 2026-12-26 v39.1 검수`
- `sw.js`: `CACHE = 'hanja-chinese-v39.1'` · 프리캐시 49건 그대로 · `hanja-chinese-v39` 구캐시는 activate에서 정리

## 3. 검증 (모두 PASS · 콘솔 오류 0)

| 스위트 | 결과 | 범위 |
|---|---|---|
| `verify_v391.py` **(신규, 로컬)** | **28/28** | 서빙 파일 좆 0 · DEEP/DOM 좆 0 · 來/從/坐 c·o·t 7곳 교정 · 훈음 · 苦盡甘來 tip/상세·퀴즈·모의고사 해설(390×844·320×568) · 넘침 0 · 콘솔 0 |
| `live_v391.py` **(신규, 라이브)** | **23/23** | 라이브 해시 6파일 = 로컬 · SW `hanja-chinese-v39.1` 49건·구캐시 0 · 라이브 화면 390×844·320×568 전 항목 |
| `_src/mini_v391_smoke.py` (미니앱 사본) | **PASS** | v39.1 · 🧪 리모컨 유지 · 來/從/坐 상세 · 苦盡甘來 상세·퀴즈 · 좆 0 · 콘솔 0 |
| `_src/fix_v391.py` (검사) | **PASS** | data-deep·원본 좆 0 · 내(來) 0 |

- 라이브 해시(로컬=라이브): `index.html 07b452862b23e455…` (699,790 B) · `sw.js d4fc6825babef16b…` (26,262 B) · `data-deep.js 44f480fbbeb16bab…` (675,925 B) · `data-hanja.js 509d135c…`(불변) · `data-rest.js 59d3c2e3…`(불변) · `data-stroke-info.js`(불변)
- 결과 JSON: `results-v391-local.json` · `results-live-v391.json`

### 피클 미니앱 동기화 (`69b0cc16-4e65-46ec-b4f9-a42289a7b915`)

- `mini-app update` → `updated` (페이지 + 46파일, 5개 저장값 유지), 새 seen `pabDMFk5lRuy0-aQiiae5FZ5nkOFJ70RJoX5h-Z5tyqQ`
- `mini-app pull` SHA-256 일치 `932b137c7d028d4729ec0d0f37c6bf1a2ca8fb29ce07431552bc58b37ce6090e` · 🧪 테스트 리모컨 core/adapter 보존
- 저장값 5개(`hj.wrong`·`hj.streak`·`hj.envProbe`·`hj.race.snd`·`hj.race.best.idiom.전체`) 전·후 동일 (`logs/v391-state-before.txt`·`logs/v391-state-after.txt`)

## 4. 스크린샷 (직접 열람 검수 — `downloads/hanja-v391-*.png`)

- 來·從·坐 상세: `hanja-v391-來-390x844.png` · `-從-` · `-坐-` (+ 320×568 각각) — 글자 구성·자원 이야기·연상 팁 `从(좇을 종)`
- 苦盡甘來 상세 카드: `hanja-v391-kujin-detail-390x844.png` — 구분 팁 `'고(苦) → 진(盡) → 감(甘) → 래(來)'`
- 苦盡甘來 퀴즈 오답 해설: `hanja-v391-kujin-quiz-390x844.png`
- 3급 모의고사 `苦盡甘□` 해설: `hanja-v391-exam-review-390x844.png` · `hanja-v391-exam-review-idiom-390x844.png` (＋320×568)
- 라이브: `hanja-v391-live-*.png` · 미니앱 사본: `hanja-v391-mini-*.png`
- 저장소 사본: `qa/hanja-v39/shots/v391-*.png` · `live-v391-*.png`

## 5. 참고·한계

- 백업: `work/backup/20261226-hanja-v39-1/` (수정 전 hanja-chinese·미니앱 사본·원본 json)
- v39 스위트(`verify_v39*.py`·`live_v39.py`·`live_r38.py` 등)는 버전 v39·캐시 `hanja-chinese-v39` 기준 하드코딩이라 v39.1에서는 돌리지 않았다. 이번 검증은 신규 `verify_v391.py`·`live_v391.py`가 v39.1 기준으로 덮는다.
- 실기기 안드로이드 폰 육안 확인은 범위 밖이며, 데이터·DOM·서빙 파일에 `좆` 0건을 검증했다.
- 남은 사항: v39에서 남아 있는 모바일 사용성 제안 3건(디자인, 사용자 확인 대기)은 이번에도 손대지 않았다.
