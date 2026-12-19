# 초등 공부방 v15 — 통합 빌드·전수 검증 (12학기 개편 + 초1~초6 수학 개념 애니메이션 실물 고퀄리티, 2026-12-20)

4개 병렬 작업(① 학기별 12학기 구성 개편 ② 초1·초2 애니메이션 HQ 업그레이드 ③ 초3·초4 ④ 초5·초6)을 하나로 통합 빌드하고 **초1~초6 71단원 616단계 전수** + **12학기(1-1 ~ 6-2) 필터링** + UX 흐름 + 공개 PWA를 검증했다.
`verify15.py` **58/58 PASS**, 콘솔 오류 0.

## 바뀐 것 (v14 → v15)
- **학기별 12학기 체계**: 학기 선택 화면이 `1학년 1학기 ~ 6학년 2학기` 12개 카드(`data-grade`+`data-sem`)로 바뀌고, 홈·과목 화면·국어 읽기 지문·오늘의 10문제가 모두 현재 선택한 학기 기준으로 필터링된다. 홈/과목 화면에 `○학년 [1학기 | 2학기]` 전환 토글, `el:v2:sem` 저장, 딥링크 `sem`(또는 `unit`의 학기) 자동 전환.
- **초1~초6 수학 개념 애니메이션 실물 고퀄리티 업그레이드**: `src/g1-anims.js` ~ `src/g6-anims.js` 6파일 전면 재작성(총 ~87만 바이트). 사과·쿠키·동전·연필 묶음·벽시계·양팔저울·피자·각도기·전개도·쌓기나무 등 실물 일러스트 + SVG 그라데이션·그림자 + 연속 스토리텔링 모션(`@keyframes g1_…` ~ `g6_…`). 단계 수·`G1A.*`~`G6A.*` 함수 시그니처·`viewBox 0 0 340 190`·`g1v`~`g6v` 마커·`.ok` 마커는 그대로 유지 → **71단원 616단계**(초1 91 · 초2 94 · 초3 109 · 초4 109 · 초5 107 · 초6 106).
- **`.ok` 전제 숨김**: 정답 전에는 모든 `.ok` 요소가 opacity 0(숨김), 정답을 누르면 이어서 움직이며 표시된다(616단계 전수 확인).
- **캐시**: `elementary-v14` → `elementary-v15` (`work/happystudy/elementary/sw.js`).
- **피클 미니앱** `caacbb9b-8e39-4f51-ba99-f82308e20eed` · PWA `https://toheartgirl.github.io/happystudy/elementary/` 동기화.

## verify15의 실제 bbox 검사 (v14 overlaps 버그 수정)
v14는 `getBBox()`(로컬 좌표, CSS transform 미반영)끼리 교차를 비교해 `out.ov = this.overlaps(out.texts)`로 겹침을 봤다. v15는 **`getBoundingClientRect()`의 실제 렌더 bbox를 SVG viewBox 좌표로 환산**해 교차를 계산한다(JS `overlaps`). `finishAll()`도 유한 애니메이션은 끝 상태로, 무한 반복(`pulse` 등)은 한 주기의 50% 시점으로 옮겨 최대로 커진 순간의 bbox까지 측정한다. `clip-path`로 잘려 보이는 그룹(피자 조각 등)의 자식은 렌더 bbox가 잘리지 않으므로 넘침 계산에서 제외한다.
그 결과 v14까지 통과했던 실제 결함이 드러났고, 아래 7건을 `src/`에서 고친 뒤 재빌드·재검증했다.

### 전수 검증 중 발견해 고친 것 (7건)
| # | 위치 | 문제 | 수정 |
|---|---|---|---|
| 1 | `g2-anims.js` `cmpCards` | `T()`가 `&`를 이스케이프해 `'&gt;'`가 글자 그대로 `&gt;`로 표시되고 숫자 카드 위에 겹침 (m1-1[7], m2-1[7]) | `'>'`·`a + ' > ' + b`로 수정 |
| 2 | `g2-anims.js` `cmpCards` | 풀이 후 `=` 배지(ok-pop)와 `>` 표시가 같은 자리(170,76)에 동시에 남아 겹침 | `=` 원·글자를 `a:'eq'`(ok-eq, 1.5초 뒤 사라짐)로 변경 |
| 3 | `g1-anims.js` `skip10` | 쌓인 동전마다 '10' 라벨이 9px 간격으로 찍혀 세로 2.1px 글자 겹침 (m1g-5[2]) | 맨 위 동전에만 라벨 (`label: j === i ? '10' : ''`) |
| 4 | `g2-anims.js` `placeCols` | `ok-pulse` 테두리가 1.13배 확대되며 viewBox 위/옆으로 최대 6.8 넘침 (m1-1[4], m2-1[4]) | `a:'fade'`로 변경(확대 없음) |
| 5 | `g3-anims.js` `g3_steam` | 수증기 키프레임(`translateY(-13px) scale(1.18)`)이 위로 1.6 넘침 (m3-6[0~1]) | `translateY(-7px) scale(1.12)` |
| 6 | `app.js` `semPool` / `semBankCount` | 국어 읽기 지문 문제 36개가 학기 구분 없이 양 학기에 들어가 **오늘의 10문제에 다른 학기 지문**이 뽑히고(footNote 문제 수도 틀림) | `semPool`이 `passagesForSem` 지문 id만 남기게 수정, `semBankCount = semPool(...).length` |
| 7 | `app.js` `startSession` | 읽기 단원 `✏️ 바로 문제 풀기`가 양 학기 지문 전체에서 10문항을 뽑음 (1-1에서 2학기 지문 출제) | `isReadingUnit()`이면 현재 학기 지문에서만 출제 |

`src/app.js`·`g1-anims.js`·`g2-anims.js`·`g3-anims.js` 외 파일(g4~g6-anims, g*-lessons, concept.css, build.py)은 건드리지 않았다. 수정 전 원본은 `work/elementary-study/backup-20261220-v15-pre/`.

## 검증 항목 (`verify15.py` 58/58 PASS · `verify15-results.json`)
- **A1~A3 데이터**: 71단원 · 616단계(91/94/109/109/107/106) · 매 단계 hero/①②③/참여형(정답 1개·오답 why)/팁/전용 SVG(`g1v`~`g6v`)/모션/`.ok` 마커/`viewBox 0 0 340 190`/NaN·undefined 0 · 616단계 전부 학년별 `@keyframes g1_`~`g6_` 보유.
- **B1~B6 전수 616단계** (학년별): 렌더 · **실제 렌더 bbox 기준 viewBox 넘침 0** · **실제 렌더 bbox 기준 글자 겹침 0** · 모션(애니메이션)>0 · 390×844 세로 스크롤 0(정답 전/후, `max=0`) · 하단 버튼 화면 안 · 정답 전 `.ok` 숨김(opacity 0)·정답 후 `.ok` 표시.
- **B*-초1~초6**: 390×844 한 화면(스크롤 0), 하단 버튼 화면 안.
- **C1~C6 참여형**: 오답 → `.wrong`·`bad` 피드백, 정답 → `solved`·`ok` 피드백·정답 후 오답 클릭 무시, 다시 보기 → 초기화.
- **D1 학기 선택**: 12학기 카드(`data-grade`+`data-sem`) · 과목/단원 요약 · 현재 학기 강조(`aria-current`).
- **D2 홈**: 12학기 모두 칩/제목/CTA/footNote 라벨, 학기 세그먼트 상태, 과목 카드 수와 `○학기 N단원/주제` 메타 일치.
- **D3 과목 화면**: 12학기 × 전체 **80개 과목 화면** — 그 학기 단원만 표시(DOM 목록 = `unitsForSem`), 지문 단원 카드, 배지, 학기 설명, 가로 넘침 0, NaN 0.
- **D4 오늘의 10문제 데이터**: 12학기 × 3회 `buildMixed()` — 매번 10문항, 현재 학기 단원만, 읽기 지문도 학기 절반만(→ `semPool` 누수 0), `semBankCount = semPool().length`.
- **D5 오늘의 10문제 UI**: 12학기 각각 홈 CTA → 퀴즈 `오늘의 10문제` `1 / 10`, 개념 버튼 숨김, 지문이면 현재 학기 지문.
- **D6 학기 전환 토글**: 5-1 수학(m5-1~6) → 2학기(m5-7~12) 즉시 교체 · 배지 · `el:v2:sem` 저장 · 홈 토글도 5학년 2학기로 전환.
- **D7 국어 읽기 지문 목록**: 12학기 각각 학기 절반(6편, 2학년 7편)만 · 제목 일치 · 학기 배지.
- **D7b 읽기 단원 바로 풀기**: 1-1·1-2 각 10문항 전부 그 학기 지문만.
- **D8 패밀리 딥링크**: `?from=racing&g=5&subj=math&unit=m5-8&concept=1&back=1` → 5학년 2학기 자동 전환 후 ② 분수의 곱셈 개념 + 복귀 줄.
- **F1~F13 UX 흐름**: 5-1 수학 6단원+보조 `✏️ 바로 문제 풀기`+개념 hero → 단원 카드 클릭 시 개념 먼저 → 마지막 단계 `개념 완료 🎉`+pulse → `🎉 문제 풀러 가기 →` 퀴즈 `1 / 10`+`🎬 개념 보기` → 개념+`← 문제로 돌아가기` 같은 문제 복귀 → conceptBack 복귀 → 바로 풀기 직행 → 5-2 hero 개념(m5-7) → 초1 1-1 국어 g1jamo 개념 한눈에(`📖 개념 보기`) → 개념 없는 단원은 바로 퀴즈.
- **G1~G11 공개 PWA**: 🧪 리모컨 0 · 12학기 카드 · 5-1 홈/수학 6단원 · m5-2 HQ 개념(3보기) → 퀴즈 → 개념 복귀 · 학기 토글 2학기(m5-7~12) · SW 제어 + 캐시 `elementary-v15`(v14 없음) · 캐시 index/표지/글꼴 · 오프라인 제목 화면 열림.
- **H1**: 콘솔 오류 0.
- **I1~I3 파일**: `dist` 미니/PWA = 배포본 일치 · `sw.js` `elementary-v15` · PWA만 manifest/SW 등록(미니앱은 없음) · v15 HQ 애니메이션 마커 전부 포함 · 고친 수정 7건 포함.

## 산출물
- `verify15.py` — 검증 스크립트(원본 `work/elementary-study/verify15.py`)
- `verify15-results.json` — 58개 항목 결과
- `shots/` — 390×844 대표 스크린샷 21장
  - `v15-g1-apples.png` · `v15-g1-skip10.png` · `v15-g1-add.png` · `v15-g2-cmpcards.png` · `v15-g2-placecols.png` · `v15-g2-gugu.png` · `v15-g3-fraccircle.png` · `v15-g3-add.png` · `v15-g4-move.png` · `v15-g4-angle.png` · `v15-g5-mix.png` · `v15-g5-sym.png` · `v15-g6-circleidea.png` · `v15-g6-fracdiv.png`
  - `v15-sem-grade-select.png` · `v15-sem-mixed-1-1.png` · `v15-ux-subject-5-1-math.png` · `v15-ux-concept-last.png` · `v15-ux-quiz-conceptbtn.png` · `v15-ux-concept-backtoquiz.png` · `v15-live-route-g5.png`

## 실행
```
cd work/elementary-study
LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify15.py
```
