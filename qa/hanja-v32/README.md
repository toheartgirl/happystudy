---
title: "한자 아지트 v32 — 이슈 #3 Codex v31 재검수 R31-01~03 수정"
kind: qa-evidence
---

- 작업 후 커밋: `toheartgirl/happystudy` main `a423aed4588d726d3de09464c0bc003a493ecd58` (작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`) · 라이브 `https://toheartgirl.github.io/happystudy/hanja-chinese/`
- 피클 미니앱 `69b0cc16-4e65-46ec-b4f9-a42289a7b915` v32 동기화 완료(페이지 + 45파일, 🧪 테스트 리모컨 core/adapter 보존 · 공개 PWA 🧪 0 · pull 바이트 해시 일치)
- 대상: `hanja-chinese` **v32** (서비스워커 `hanja-chinese-v32`, 캐시 48건) · APP_VERSION `v32`
- 근거: `toheartgirl/happystudy-dev` 이슈 #3 Codex v31 재검수 댓글(2026-12-20 07:04 KST, `R31-01~03`)
- 작업 전 백업: `work/backup/20261220-hanja-v32/`(PWA) · `work/backup/20261220-hanja-v32-mini/`(미니앱 사본)

## 1. 바뀐 것

### ① R31-01 (P1) 다중 탭 덮어쓰기 · 중복 제출 차단 (`index.html`)
- **원인**: 시험 임시 저장(`hj.exam2.pending`)이 최근 1건을 덮어쓰는 구조라 시도·저장 차수가 없었다. 탭 A가 답 1개를 저장한 뒤 탭 B가 이어 풀어 3개를 저장하고 닫으면, A의 오래된 상태가 `beforeunload/pagehide`에서 다시 저장돼 B의 최신 저장본을 1개로 덮어썼다. 또 제출 시 `pending`을 지우기만 해서 탭 B가 제출한 뒤에도 A 새로고침으로 같은 시도를 다시 이어 풀고 재제출해 기록이 두 건 남았다.
- **수정**:
  - 저장 레코드에 `attemptId`(시도 ID) · `rev`(저장마다 +1, 단조 증가) · `submitted`(제출 완료) · `tab`(탭 ID)를 두고, 제출한 시도 ID는 `hj.exam2.done` 레지스트리에도 남긴다.
  - `examLockAcquire/Release` — 저장소 잠금 토큰을 쓰고 되읽어 확인한 뒤 짧게 읽기-비교-쓰기를 한다.
  - `examPendSet()`은 쓰기 전에 저장소의 `done`/`pending`과 대조한다 — 다른 `attemptId`, `submitted`, 저장소 `rev`보다 내 `rev`가 작으면 쓰지 않고 `examMarkStale()`로 그 탭을 잠근다. `fresh:true`는 `examStart`와 v31 이전 저장본 이전에만.
  - `storage` 이벤트로 다른 탭의 저장·제출·삭제를 바로 보고 이전 탭을 `stale`로 잠근다(토스트 안내). `examResume()`은 누르는 순간 저장소를 다시 확인해 이미 제출됐거나 다른 시도로 바뀌었으면 재개하지 않는다.
  - `examClaimSubmit()` — 잠금 안에서 `done`/`submitted`를 확인해 **같은 attemptId는 한 번만** 기록한다. 제출 시 pending을 지우지 않고 `submitted:true, rev+1` 표시로 남겨 다른 탭·새로고침이 인지한다. `examPendAny()`는 `submitted`·done인 시도를 이어 풀기 카드에서 뺀다. 이전 탭의 `exSubmit`은 차단하고 "이미 다른 탭에서 제출한 시험이에요. 새 기록은 남기지 않았어요." 안내를 보여 준다.
  - `examSaveBeforeReload()`는 stale 탭이라도 저장소에 최신 저장본(또는 제출 기록)이 있으면 `true`, 없으면 `false`.
- **검증**: 탭 A 1답 → 탭 B 이어 풀기로 세 답(rev 증가) → B 닫기 → A stale·`examPendSet()` false(저장본 rev·3답 유지) → A 새로고침 이어 풀기 3/70 → 복구 세 답 `[1,0,1]`. 이어서 B2 제출(기록 1건·`submitted:true`·done 등록) → A storage 이벤트로 제출됨 잠금 → A 재제출 차단(기록 1건 유지·"이미 제출" 안내) → A 새로고침 이어 풀기 카드 없음·기록 1건. 기존 단일 탭 R30-02 저장·복구(답·병음·pagehide·새로고침·제출 후 중복 채점 0)도 통과.

### ② R31-02 (P2) 병음 초안 소실 (`index.html`)
- **원인**: 확정 답을 고를 때 `ans[i].typed`에 그때 병음이 박히고, 화면 복원이 `st.typed[i]`보다 `ans[i].typed`를 먼저 봤다. 확정 뒤 다시 고쳐 입력한 초안(`jīdàn`·`yǐjīng`·빈칸)이 다음/이전·새로고침에서 확정 때 병음으로 되돌아갔다.
- **수정**: 문항별 입력 초안 `st.draft[i]`를 확정 답과 별도로 두고, 빈 문자열까지 `hasOwnProperty`로 최신값을 판별한다. 입력(`onType`)·후보 클릭 때 `draft`를 갱신하고 `examPendSet` 레코드에 `draft`를 저장, `examResume`에서 복원한다. v31 이전 저장본(`draft` 없음)은 `st.typed[i]`→`ans.typed` 순으로 호환.
- **검증**: 61번 병음→한자에서 원문 병음으로 확정 → `jīdàn` 입력(후보 鸡蛋·확정 답 유지) → 다음→이전에서 `jīdàn` 유지 → `yǐjīng` 고치고 새로고침 → 이어 풀기에서 `yǐjīng`·후보 已经·확정 답 유지 → 빈칸으로 지우면 저장본 `draft[i]===""` → 다음→이전·새로고침 모두 빈칸 유지.

### ③ R31-03 (P2) 획수 설명 비교 대상 불일치 (`index.html`)
- **원인**: `koTradInfoOf('为','爲')`가 `STROKE_CMP['爲'].note`("위 爪 자리의 점 배치만 달라요(획수는 같아요)")를 그대로 가져왔다. 이 문구는 **한국 정자 爲 ↔ 중국 번체 為(둘 다 12획)** 비교인데, 화면은 **한국 정자 爲 12획 ↔ 중국 간체 为 4획**을 보여 줘 "획수는 같아요"가 틀렸다. 같은 뿌리로 `data-stroke-info`의 전통자 기준 총획수 안내("한국 정자 19획 · 중국 표준 18획")가 간체 표시(边 5획)와 어긋나는 글자들(过·边·节·适·礼·欢 등)과 "같은 자형인데 획 순서"라는 옛 문구도 간체와 맞지 않았다.
- **수정**:
  - `koTradInfoOf()` — `STROKE_CMP[trad]`의 `note`가 중국 번체(`d.cn`) 기준이고 화면 대상 간체(`cn`)와 다르면 그 문구를 주 안내로 쓰지 않고 `auxNote`·`cnTrad`·`tradN`만 넘긴다.
  - `koAutoNoteFor()` — 항상 실제 화면 수치(한국 정자 h ↔ 중국 간체 cn)로 `한국 한자 정자 爲 12획 · 중국 간체 为 4획 — 자형·획수가 달라요.`를 만들고, 중국 번체 설명이 있으면 대상을 밝혀 덧붙인다: `한국 정자 爲와 중국 번체 為(12획)는 위 爪 자리의 점 배치만 달라요. 둘 다 12획이에요.`
  - `koNoteMismatch()` — 안내문 수치가 화면 수치와 어긋나거나(같은 수인데 '달라요'·다른 수인데 '획수는 같아요'·전통자 총획수 '중국 표준 N획'이 간체와 불일치) 어긋나면 자동 안내로 교체. 간체와 다른 자형인데 "같은 자형"이라던 옛 순서 문구도 교체.
  - `koInfoOf()`의 글자 기준 매핑도 `koTradInfoOf()`를 거치게 해 같은 규칙 적용.
- **검증**: `为` 6단어(`为什么·因为·认为·为·为了·以为`) × 양 탭 — 한국 탭 리드 `한국 정자 爲 12획 · 중국 간체 为 4획`, 중국 탭 리드 `중국 간체 为 4획 · 한국 정자 爲 12획 · 중국 번체 為 12획`, 두 탭 안내 `자형·획수가 달라요` + `중국 번체 為(12획)` + `둘 다 12획이에요`, `획수는 같아요` 0. 대조군 `沒/沒` 7·7·`丟/丢` 6·6 `자형은 다르고 획수는 같아요` 유지. **HSK 1,702자리 × 양 탭 전수** 안내문 획수 수치·같아요/달라요 주장 불일치 **0건**. UI: HSK `为什么` → 필순 → `为` → 한국/중국 탭 확인(`v32-R31-03-wei-kr.png`·`v32-R31-03-wei-cn.png`). 过·边·节·适·礼·欢도 간체 획수로 일치.

### ④ 버전·서비스워커
- `APP_VERSION='v32'`, 하단 표기 `v32 · 2026-12-20 v32 검수`, `sw.js` `CACHE='hanja-chinese-v32'`(캐시 48건 그대로, 헤더에 v32 변경 기록).

## 2. 검증 결과

| 스크립트 | 결과 | 내용 |
|---|---|---|
| [`verify_v32.py`](verify_v32.py) | **141/141 PASS · 콘솔 오류 0** ([`results-v32.json`](results-v32.json)) | A R30-01 · B R30-02(단일 탭 저장·복구·제출 표시) · **J R31-01 다중 탭 12건** · **K R31-02 병음 초안 9건** · **L R31-03 为 6단어 양 탭 + HSK 1,702자리 전수 수치 + 대조군 + UI** · C~G v31 획순 전수(1,821자·1,000단어·512×512 렌더) · D·E·F·G UI 21개 · H R30-03 · I 회귀 |
| [`verify_sw_v32.py`](verify_sw_v32.py) | **34/34 PASS** ([`results-sw-v32.json`](results-sw-v32.json)) | v32 프리캐시 48건 · 버전 불변 · 업데이트 실패 롤백 · 열린 탭 띠(시험 중 문구·용량 부족 시 갱신 보류·정상 시 답안 저장 확인 후 v33 갱신·이어 풀기 복구·학습기록 보존) |
| [`regress_smoke.py`](regress_smoke.py) | **12/12 PASS** ([`logs/regress_smoke.log`](logs/regress_smoke.log)) | 홈·한자 그리드·HSK 플래시/4지선다·필순 연 상태 필터·사자성어·변환·교과서·모의고사·오답노트 |
| [`live_check.py`](live_check.py) | **28/28 PASS** ([`results-live-v32.json`](results-live-v32.json)) | v32 · 공개본 🧪 0 · SW `hanja-chinese-v32` 48건 · 파일 10개 해시 로컬=라이브(`index` `3c3f00e9e492de29` · `sw` `48f0fe69c51d80b8`) · R30-01/02 · 17:19 ①~⑤ · **R31-01 저장본 필드 · R31-03 为 6단어 × 양 탭** · 오프라인 재접속 |

- 미니앱 사본 재현: `python3 work/happystudy/qa/hanja-v32/_src/build_mini_copy.py` (🧪 테스트 리모컨 core/adapter 보존 · 한자 공개본 🧪 0) · `mini-app pull` 바이트 SHA-256 앞 24자리 `a0201b2a935e9be5c2752a72` 로컬 미니 사본과 일치, `APP_VERSION v32`, `hj-test-remote-core` 1.

## 3. 스크린샷 (`shots/`)
- `v32-R31-01-A-resumed-3answers.png` · `v32-R31-01-A-blocked.png` — 이전 탭 새로고침 뒤 세 답 복구 · 제출 차단 안내
- `v32-R31-02-draft-after-nav.png` · `v32-R31-02-draft-reload.png` — 병음 초안 유지·복원
- `v32-R31-03-wei-kr.png` · `v32-R31-03-wei-cn.png` — HSK 为什么→为 한국/중국 획순
- `v32-A-ibt-py-raw.png` · `v32-B-resume-card.png` · `v32-B-resumed.png` · `v32-C-*` · `v32-D-jing-stroke3.png` · `v32-E-*` · `v32-F-jidan-ji-kr.png` · `v32-G-meiyou-mei-kr.png` · `v32-H-*` — v31 회귀 확인
- `V3-offline-v32.png` · `V4-open-tab-bar-exam.png` · `mini-v32-home.png` · `live-v32-01-toufa-kr.png` · `live-v32-02-resumed.png`
