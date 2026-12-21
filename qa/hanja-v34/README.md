---
title: "한자 아지트 v34 — 이슈 #3 Codex v32·v33 재검수(R32-01~05·R33-01·R32-04) 수정·검증·배포"
kind: qa-evidence
---

- 대상: `hanja-chinese` **v34** (서비스워커 `hanja-chinese-v34`, 캐시 49건) · `APP_VERSION v34`
- 근거: `toheartgirl/happystudy-dev` 이슈 #3 Codex 재검수 (`qa/hanja-v32-33/`, 커밋 `4e76fdeeff39c740afa7f958c1de66a4c968fdd5`) — 판정표 `status.csv` · 증거 `evidence.md` · `strokes/README.md` · `pwa/README.md` · `deep/README.md`
- 작업 전 백업: `work/backup/20261221-hanja-v34/`(PWA) · `work/backup/20261221-hanja-v34-mini/`(미니앱 사본)
- 바뀐 파일(3개만): `hanja-chinese/index.html` · `hanja-chinese/sw.js` · `hanja-chinese/data-stroke-info.js`
  나머지(`data-hanja.js`·`data-deep.js`·`data-hsk.js`·`data-audio-zh.js`·`data-strokes*.js`·음원 24조각·글꼴·아이콘·매니페스트)은 v33과 바이트 동일.

## 1. 수정 내역 (status.csv 전수)

### R32-01 (P1)·R32-02 (P1) — 저장 공간 부족 시 제출 결과 유실·오답 저장 거짓 성공 안내
- `exSubmit`을 **하나의 트랜잭션**(`examClaimSubmit(st, bundle)`)으로 바꿨다.
  ① 잠금 안에서 `attemptId`·최신 `rev`·`stale`을 다시 확인 → ② 이력(`hj.exam2.hist`)·최고 기록·배지·오답노트(`hj.wrong`)를 쓰고, 이어서 `done` 레지스트리와 pending의 `submitted` 표시를 쓴 뒤 **하나씩 다시 읽어 확인**한다.
  ③ 어느 쓰기든 실패(`QuotaExceededError`)하거나 다시 읽은 값이 다르면 **손대기 전 값으로 모두 되돌리고**(rollback) 제출을 확정하지 않는다. pending은 `submitted=false` 그대로 남아 **이어 풀기와 다시 제출**이 가능하다.
  ④ 성공했을 때만 실제 저장된 오답 건수(`bundle.savedWrong`)를 돌려주고, 결과 화면의 "틀린 글자 N개 가운데 M개를 오답노트에 담았어요"는 그 확인된 건수만 표시한다.
- 실패 화면: `#exSaveFailBox` — "결과를 저장하지 못했어요 / 기기 저장 공간이 부족하거나 저장이 막혀 시험 결과와 오답노트를 저장하지 못했어요. 지금까지 푼 답안은 그대로 남아 있어요. 저장 공간을 조금 비운 뒤 다시 제출해 주세요." + **[다시 제출]**(#exRetrySubmit) / **[계속 풀기]**. 계속 풀기를 누르면 시험 화면 상단에 `#exSaveBar`(아직 제출하지 못했어요 — 저장 공간 부족 + 다시 제출)가 계속 남는다.
- 자동 제출(시간 종료)이 저장 실패하면 `st.autoBlocked`로 1초마다 재시도를 멈추고 [다시 제출]/[모의고사로 돌아가기]를 보여 준다. 자동 제출 실패에서도 pending 원본은 그대로 남는다.
- 잠금 획득 자체가 용량 부족으로 실패하는 경우(`여유 0자`)도 `__examLockErr`로 구분해 같은 저장 공간 부족 안내를 띄운다.

### R32-03 (P2) — 저장이 차단된 이전 탭에서 계속 풀 수 있음
- `storage` 이벤트로 다른 탭의 최신 저장·제출을 보는 즉시 `exRender()`로 시험 화면을 다시 그려 **입력을 잠근다**: 선택지 버튼 `disabled aria-disabled`, 필기 캔버스 pointer 차단, 정답 보기·지우기·○/× 버튼 disabled, 병음 입력칸·후보 보기 disabled, 어순 배열 버튼 disabled. `exAnswered`·`exBindWrite`·`exBindPyWrite`·`exBindArrange`에도 stale 가드를 두어 강제 클릭도 답안을 바꾸지 못한다.
- 잠깐 뜨는 toast와 별개로 시험 화면 안에 **계속 남는 잠금 띠**(`#exStaleBar`)를 둔다.
  - 최신 답안이 더 있음(`newer`): "다른 탭에서 이 시험의 최신 답안을 저장했어요 — 이 탭에서는 새 답안을 저장할 수 없어 입력을 잠갔어요. 최신 답안으로 전환하거나 새로고침해 이어서 풀어 주세요." + **[최신 답안으로 전환](#exStaleSwitch)** / **[새로고침](#exStaleReload)**
  - 새 시험 시작(`replaced`): 새로고침 / 모의고사로 돌아가기
  - 이미 제출(`submitted`/`done`): "다른 탭에서 이 시험을 제출했어요 …" + 모의고사로 돌아가기
- "최신 답안으로 전환"은 `examResume(cur, { noSave: true })`로 저장소의 최신 답안·위치·초안·남은 시간을 그대로 들여온다. 저장을 다시 쓰지 않아 **rev를 불필요하게 올리지 않는다**(올리면 최신본을 가진 다른 탭이 잠겨 서로 제출을 막게 됨).

### R32-05 (P1) — 구 탭·혼합 버전에서 추가한 답안 유실
- 새 형식의 시험 임시 저장을 **격리된 키 `hj.exam2.pending.v3`**(record `v:3`)로 옮겼다. 구버전(v31·v32·v33) 탭은 `hj.exam2.pending`만 읽고 주기 저장·새로고침 때도 그 키만 쓴다.
- 구 키 `hj.exam2.pending`에는 최신본을 **미러**로만 비춘다(실패해도 새 키 저장에 영향 없음). 구 키에만 답안이 있으면(v31의 v1·v32/v33의 v2) 새 키로 **한 번 옮긴다**(`examPendingMigrateFromLegacy`, attemptId 없으면 발급). `examPendClear`(새 시작·새로 시작) 때는 새 키를 지우고 구 키에는 `{submitted:true, cleared:true}` 표시만 남겨 옛 답안이 다시 옮겨지지 않게 했다.
- 그래서 v31 탭이 열려 주기 저장(5초)으로 구 키를 v1로 덮어써도, v33 탭이 구 키 v2로 주기 저장을 해도 새 키의 답안·rev·제출 표식은 그대로다. 구 탭을 새로고침(v34)하면 새 키의 최신 답안(예: 4/70, i=2)을 이어 푼다. 제출 뒤에는 새 키의 `submitted`·`done`(같은 attemptId 1회)으로 구 탭 새로고침에서도 이어 풀기가 뜨지 않는다.
- `storage` 이벤트 감시도 새 키·`done` 키만 본다(구 키 미러 이벤트 무시).

### R33-01 (P2) — v33 사자성어 25개 훈음 31자리 누락
- 1,800자 기초한자·공식 보충 21자 밖의 성어 글자 30자의 표준 훈음을 **성어 전용 훈음 사전 `IDIOM_HUN`**으로 채웠다:
  刮 비빌 괄 · 即 곧 즉 · 强 강할 강 · 摸 더듬을 모 · 斧 도끼 부 · 昧 어두울 매 · 晚 늦을 만 · 楚 초나라 초 · 瀉 쏟을 사 · 牢 우리 뢰 · 狐 여우 호 · 琢 다듬을 탁 · 睛 눈동자 정 · 瞭 밝을 료 · 磋 갈 차 · 穿 뚫을 천 · 絶 끊을 절 · 縛 묶을 박 · 繩 줄 승 · 膽 쓸개 담 · 舉 들 거 · 薪 섶 신 · 藍 쪽 람 · 蛙 개구리 와 · 螂 사마귀 랑 · 螳 사마귀 당 · 蟬 매미 선 · 軸 굴대 축 · 青 푸를 청 · 鮑 절인 물고기 포
- 성어 문맥에서 읽는 훈이 달라지는 글자는 **`IDIOM_HUN_CTX`**로 성어별 지정: 塞翁之馬 塞 변방 새 · 狐假虎威 假 빌릴 가 · 日就月將 將 나아갈 장 · 百發百中 中 맞힐 중. 1,800자 데이터의 구분 표기(`날[生]`·`쓸[味覺]`·`공[勳]`·`구할[索]`·`모[棱]`·`반(半)`)는 성어 카드에서 `날 출`·`쓸 고`·`공적 공`·`구할 구`·`모 방`·`반 반`으로 읽기 쉽게 정리했다.
- `ichars`는 `IDIOM_HUN_CTX → IDIOM_HUN → HANJA_BY_TRAD/HANJA_EXTRA` 순으로 찾고, 그래도 없으면 빈칸 대신 **`글자 훈음 미등록`**(`.ipchar.miss`)을 보여 준다. 사자성어 100개 400칸 전수 렌더링에서 제목 4글자와 글자 풀이 4칸이 순서대로 100% 일치하고 누락 0건이다.

### R32-04 (P3) — 밥식변(飠/饣) 4자 비교 대상 명확화
- `food9Note()`를 추가해 HSK 한국 획순·중국 획순 두 탭 모두에서 제목이 비교하는 자형의 부수를 구분해 적는다. 예(饭):
  "한국 정자 飯 13획은 밥식변(𩙿)을 9획으로 세요 (𩙿 9획 + 오른쪽 4획). 중국 간체 饭 7획의 왼쪽은 饣 3획 + 오른쪽 4획이고, 중국 번체 飯 12획에 쓰는 飠는 8획이에요 (飠 8획 + 오른쪽 4획)."
  (館 17/16 ↔ 馆 11 · 飽 14/13 ↔ 饱 8 · 餓 16/15 ↔ 饿 10 · 飢 11/10 ↔ 饥 5). 획수는 `strokeCountsOf`에서 가져온다.
- `data-stroke-info.js`의 밥식변 글자 5개(飯·館·飢·餓·飽) 안내와 餘의 깨진 표기(`飹`)도 같은 형식으로 고쳤다. QA가 지적한 13개 단어 14자리(饭·饭店·米饭·晚饭·午饭·早饭·做饭·饭馆 두 글자·饱·宾馆·饿·体育馆·图书馆) 양 탭 28개 설명 모두 𩙿 9획 · 饣 3획 · 飠 8획을 포함하고 제목 획수와 일치한다. 옛 모호 문구("중국 표준 飠는 8획이에요"만 있고 饣 없음)는 0건이다.

### PBT 관찰 항목 — 지우기 뒤 자기 채점 유지
- v31부터의 동작을 **정리하는 쪽으로 결정**했다. 지우기(`#exClear`)는 이제 필기(캔버스·저장된 dataURL)와 함께 **자기 채점 ○/× 표시와 답안 상태(`st.ans[i]`)도 지우고** 답안 수를 되돌린다. 필기를 지웠는데 ○가 남아 **빈 답안이 정답으로 채점되는 위험**을 없애기 위해서다. 캔버스 아래 안내에도 "「지우기」는 필기와 ○/× 표시를 함께 지워요."를 붙였다. 지운 뒤 다시 쓰고 ○/×를 누르면 정상 채점된다.

## 2. 검증 결과 (로컬 — Playwright Chromium 159, 390×844 터치 중심)

| 스크립트 | 결과 | 내용 |
|---|---|---|
| [`verify_v34.py`](verify_v34.py) | **173/173 PASS · 콘솔 오류 0** ([`results-v34.json`](results-v34.json) · [`logs/verify_v34.log`](logs/verify_v34.log)) | v33 회귀 173건(A~P) **그대로 100% 통과** — 1,800자·이중 필순·음원(data-audio-zh·조각 24)·자원 스토리·활용 어휘 900·사자성어·쌍둥이 54·390×844/844×390·오프라인(SW 49건) |
| [`verify_v34_issues.py`](verify_v34_issues.py) | **34/34 PASS · 콘솔 오류 0** ([`results-v34-issues.json`](results-v34-issues.json) · [`logs/verify_v34_issues.log`](logs/verify_v34_issues.log)) | R33-01(100카드 400칸·표본 11성어 44칸) · R32-04(14자리×양 탭=28설명·데이터 5자) · R32-01·02(여유 240자 실패→안내→새로고침 이어 풀기→공간 확보→다시 제출 성공·이력 1·오답 20·안내 건수 일치 / 여유 180·0자도 실패·보존) · R32-03(stale 즉시 잠금·상시 띠·강제 클릭 무효·최신 답안 전환·제출 뒤 잠금) · PBT 지우기 · 레이아웃 390×844·844×390 |
| [`mixed_version.py`](mixed_version.py) | **31/31 PASS** ([`results-v34-mixed.json`](results-v34-mixed.json)) | T1 v33→v34 단일 탭(구 키 v2→새 키 v3·초안 복원·SW 49건·오프라인) · T2 v31 탭 열고 v34 B가 3번 답 추가→6.5초 뒤 v31 주기 저장이 구 키를 v1로 덮어써도 새 키 4답·i=2 유지→v31 새로고침 뒤 4/70 복원 · T3 v31 탭 열고 v34 B 제출→기록 1건·새로고침 뒤 이어 풀기 없음 · T4 v33→v34 혼합 3답 보존 |
| [`verify_sw_v34.py`](verify_sw_v34.py) | **34/34 PASS** ([`results-sw-v34.json`](results-sw-v34.json) · [`logs/verify_sw_v34.log`](logs/verify_sw_v34.log)) | v34 프리캐시 49건·버전 불변·업데이트 실패(503) 롤백·열린 탭 띠에서 시험 답안 저장 후 새로고침·이어 풀기 복구·정상 업데이트 시 구 캐시 정리·중복 다운로드 0 |
| [`build_mini_copy.py`](_src/build_mini_copy.py) | 미니앱 사본 재현 | PWA index + 🧪 테스트 리모컨 core/adapter 보존 · `data-stroke-info.js` 포함 46파일 동기화 · 미니앱 사본 자체 스모크(v34·100/100 성어·remote object·콘솔 오류 0) |

- 로컬 파일 해시: `index.html` `93cab7e4c948c6c0…`(600,977B) · `sw.js` `7eaf02eb9f4b5b86…`(20,122B) · `data-stroke-info.js` `cf57b30cce9aa505…`(61,185B).
- 저장 공간 실험은 QA와 같이 **별도 임시 키(`qa32_ephemeral_capacity`)로만** 공간을 조정했고 앱 키·브라우저 한도는 직접 바꾸지 않았다. 구 탭 혼합 실험은 `git archive 3daf47b`(v31)·`c0900ab`(v33) 사본을 로컬 HTTP 서버로 번갈아 서빙하는 통제 실험이다(운영 서버 파일 변경 없음).

## 3. 스크린샷 (`shots/`)
- `v34-R32-01-fail-240.png` — 여유 240자 제출 실패 안내·다시 제출 · `v34-R32-01-retry-success.png` — 공간 확보 뒤 재시도 성공 · `v34-R32-02-wrong-20.png` — 오답노트 20개
- `v34-R32-03-stale-locked.png` — 이전 탭 잠금 띠·선택지 disabled · `v34-R32-03-switched.png` — 최신 답안으로 전환 · `v34-R32-03-submitted-lock.png` — 제출됨 잠금
- `v34-PBT-marked.png` · `v34-PBT-cleared.png` — PBT 지우기 전/후
- `v34-layout-390x844-exam.png` · `v34-layout-844x390-exam.png`
- `v34-A-*` ~ `v34-P-*` — v33 회귀 173건 증거 · `V3-offline-v34.png` · `V4-open-tab-bar-exam.png`

## 4. 라이브·미니앱
- 작업 후 커밋: `toheartgirl/happystudy` main `133b5ca6cac44c47185df0c80b874b0c16f94bc4` (코드+로컬 QA) · 라이브 QA 증거(`results-live-v34.json`·`logs/live-v34.log`·`shots/live-v34-*.png`) — 작성자·커미터 `toheartgirl <367353236+toheartgirl@users.noreply.github.com>` · 라이브 `https://toheartgirl.github.io/happystudy/hanja-chinese/`
- [`live_check.py`](live_check.py) **42/42 PASS · 콘솔 오류 0** ([`results-live-v34.json`](results-live-v34.json) · [`logs/live-v34.log`](logs/live-v34.log))
  - 파일 11개 해시 로컬=라이브: `index.html` `93cab7e4c948c6c0…`(600,977B) · `sw.js` `7eaf02eb9f4b5b86…`(20,122B) · `data-stroke-info.js` `cf57b30cce9aa505…`(61,185B) · `data-deep.js` `1e2a8a381001ee8a…` · `data-strokes-kr.js` `3c629dcb5d954f2a…` · `data-hsk.js` `368d425edef3e834…` · `data-hanja.js` `6bc62f7a276a9021…` · 글꼴·음원 조각 포함.
  - SW `hanja-chinese-v34` 캐시 49건(`data-deep.js`·`data-strokes-kr.js`·`data-stroke-info.js` 포함, 구 zh-sprite 0) · 공개 PWA 🧪 리모컨 0 · 라이브 v34 표기.
  - v33 회귀(라이브): 병음 성조 995/995 · 1,800자 획순 중심선 0건 · 为 6단어×양 탭 · 头发→髮·手表→錶 · 晩/雞/没·丢 안내 · HJ_DEEP 1,800/300/900·사자성어 100·쌍둥이 54 · 시험 저장(attemptId·rev·draft)·이어 풀기 복구 · 오프라인 재접속(v34 · 한자 1,800자).
  - v34 신규(라이브): **R33-01** 100개 카드 400칸 순서 일치·누락 0·四面楚歌/螳螂捕蟬/塞翁之馬/百發百中 · **R32-04** 14자리×양 탭 28개 설명 𩙿 9획·饣 3획·飠 8획 · **R32-01·02** 여유 240자 제출 실패 안내·새로고침 이어 풀기(2/70)·공간 확보 뒤 재시도 성공(이력 1·오답 20·안내 건수 일치) · **R32-03** 두 탭 즉시 잠금·상시 띠·최신 답안 전환(3답·i=2) · **PBT 지우기** 필기와 ○ 함께 지움.
- 미니앱 `69b0cc16-4e65-46ec-b4f9-a42289a7b915` v34 동기화 완료(페이지 + 46파일) — `mini-app update`가 저장 바이트 일치를 확인, `mini-app pull` 페이지 SHA-256 `a3c0633eb3e3b66e1480d667…` 로컬 미니 사본과 일치 · `APP_VERSION v34` · `hj-test-remote-core` 1(피클 미니앱 전용, 공개 PWA 0) · 기존 저장값 5개 보존 · 보기 전용 링크 유지.
- 미니앱 사본 재현: `python3 qa/hanja-v34/_src/build_mini_copy.py` (PWA index + 🧪 리모컨 core/adapter 보존 + `data-stroke-info.js` 포함 46파일).
