# 초등 공부방 v17 — 초1~초6 수학 개념 애니메이션 대폭 확충 통합 (2026-12-20)

초1·2·3(`g1~g3`)과 초4·5·6(`g4~g6`) 개념 콘텐츠 확충 병렬 작업(35단원+35단원)을 하나로 통합 빌드하고 전수 검증했다.
`verify17.py` **65/65 PASS**, 콘솔 오류 0.

- **71단원 891단계** (v16 620단계 → +271): 초1 132(11단원) · 초2 145(12) · 초3 153(12) · 초4 156(12) · 초5 153(12) · 초6 152(12)
- 단원별 **11~14단계** (v16까지 8~11단계). v16에서 원리 시각화로 개편한 초3 `m3-7`·`m3-8`(각 11단계)과 초4 `m4-3`(11단계)은 그대로 보존.
- 구성: **기초 개념·원리 → 단계별 원리 시각화(SVG 애니메이션) → 함정·비교 → 실전 적용·문장제 → 오늘 배운 것 정리(`recap`/`recap3`/`board`)**.
- hero 정답 스포일러 **0** (891단계 전수), 정답 전 `.ok` 숨김·정답 후 표시, 정답 전 그림 누출(중간 계산·값 배지) 차단.

## 사용자 지적 건 — 초2 `네 자리 수` `1000이 7개 → 7000` (7상자)

사용자 지적: 초2 `네 자리 수` 1/9(현재 1/12)에서 글·문제는 `1000이 7개 → 7000`인데 그림은 5상자(5000)만 그려진 불일치("장난해?").
→ `src/g2-anims.js`의 `thousandCount(n)`을 **상자·라벨·문장이 모두 같은 인자 N에서 나오는 파라메트릭 빌더**로 고쳤다.

- `thousandCount(7)`: **7상자**를 그리고 라벨은 `1000 ~ 7000`.
- 정답 전: 6상자 라벨 `1000~6000` + 7번째 상자 위 `?`(정답 값 7000 숨김, 문제 문장 `1000이 몇 개일까요?` + 보기 700/7000/1700).
- 정답 후: 7번째 라벨 `7000` 공개(주황 강조), `1000이 7개 → 7000!` + 수열 `1000, 2000, …, 7000` 표시.
- 스크린샷: **`shots/v17-g2-thousand7.png`** (정답 후 7상자·7000 공개) · `shots/v17-g2-thousand7-pre.png` (정답 전 7상자·?·7000 미노출) · `shots/v17-g2-thousand7-ok.png`
- 검증: `K1`(정답 전/후 라벨 7개·상자 7개·오답→bad·정답→solved) · `K2`(단원명·12단계·정답 "7000"·보기 3개).

같은 취지로 두 병렬 작업 모두 **전 단계 글↔그림 수치 감사**를 수행했다(초2 `hundredsCount`/`thousandCount` 파라미터화, `lenCompare` 20cm→10cm, `barChart` 값 자동 계산, `guguRow` 정답 전 가림, `g2 m1-6` 질문 불일치, `placeCols` 주석, `m2-6 wrongSeq`, 초3 `rulerMm`·`pictoChart`, 초4~초6 hero 스포일러 2건·`rhombusArea` 대각선 라벨·`divCheck6`·`cylSurface` 라벨 등).

## 학년별 확충 내용

| 학년 | 단원 | 단계 | 주요 변경 |
|---|---|---|---|
| 초1 | 11 | 132 | 11단원 전면 재작성 — 9까지의 수~규칙 찾기, 신규 빌더 `numSeqGap`·`solidSort`·`cmpAlign`·`cmpLenEqual`·`cmpArea2`·`shapeSortPlane` 등, `countRow`·`patternUnit`·`tenFrame`·`skip10` 보완 |
| 초2 | 12 | 145 | 12단원 전면 재작성 — `recap`·`joinParts`·`readPlace`·`shapeMix`·`squareInRect`·`sidesCorners`·`cmToM`·`lenPair`·`lenOrder3`·`sortBins`·`tableFill`·`mulArray`·`mulBags`·`mulRead`·`patternAsk`·`numSeq`·`shapeRiddle` 신규, `thousandCount`/`hundredsCount` 파라미터화(네 자리 수 7상자) |
| 초3 | 12 | 153 | 10단원 재작성 + `recap3` 신규, `m3-7`·`m3-8`은 v16 그대로(각 11단계, 빌더 19개 보존), `roundEstimate`·`timeCalc`·`partialSplit`·`pictoRow/Chart/Compare` 정답 전 가림 |
| 초4 | 12 | 156 | `m4-3` 제외 11단원 재작성, 신규 빌더 48개(`ptA`·`arcDeg`·`secDeg`·`bigPlaceTable`·`angleSumParts`·`triAngleTear`·`decPlaceAlign`·`quadVenn`·`polyAngleOne` 등), `m4-3`은 v16 그대로(11단계, 빌더 10개 보존) |
| 초5 | 12 | 153 | 12단원 재작성, 신규 빌더 33개(`mixWhy`·`factorRect`·`ladderL`·`reduceWhy`·`fracCompareTrap`·`paraFindBase`·`rangeMeaning`·`fracTimesWhy`·`symDraw`·`cuboidFaceMatch`·`meanChange` 등) |
| 초6 | 12 | 152 | 12단원 재작성, 신규 빌더 20개(`fracDivNatWhy`·`reciprocalWhy`·`prismProp`·`ratioWhy`·`graphChoose6`·`boxLayers`·`stackLayers`·`propWhy`·`circleR`·`cylVol`·`coneThird`·`cylSurface` 등) + 기존 g6 빌더 |

## 검증 항목 (`verify17.py` 65/65 PASS · `verify17-results.json`)

- **A1~A3 데이터**: 71단원 · **891단계**(132/145/153/156/153/152) · 매 단계 hero/①②③/참여형(정답 1개·오답 why)/팁/전용 SVG(`g1v`~`g6v`)/모션/`.ok`/`viewBox 0 0 340 190`/NaN·undefined 0 · 891단계 전부 `@keyframes g1_`~`g6_` 보유.
- **A4·A4b (v16 보존) 33단계**: m3-7 11 · m3-8 11 · m4-3 11 / 원리 시각화 마커 66개 포함.
- **A5**: 891단계 전부 hero 정답 스포일러 0 · 단원별 11~14단계(최소 11·최대 14) · 이상 단원 0.
- **A6**: m2-1 네 자리 수 첫 단계 `1000이 7개 → 7000`(thousandCount(7)) · g1v~g6v 유지.
- **B1~B6 전수 891단계** (학년별): 렌더 · **`getBoundingClientRect()` 실제 bbox 기준** viewBox 넘침 0 · 글자 겹침 0 · 모션>0 · 390×844 세로 스크롤 0(정답 전/후) · 하단 버튼 화면 안 · `.ok` 정답 전 숨김·정답 후 표시.
- **C1~C6 참여형**: 오답→wrong·bad, 정답→solved·ok, 정답 후 오답 무시, 다시 보기 초기화 (6개 학년).
- **D1·D1b 학기 선택**: 12카드 · 학년 27px(≥22) / 학기 13px(12~15) 칩 · 넘침 0.
- **D2~D8**: 12학기 홈 · 80개 과목 화면 · 오늘의 10문제(데이터/UI, 현재 학기만) · 학기 토글·저장 · 읽기 지문 학기 분배 · 읽기 바로 풀기 · 딥링크 학기 자동 전환.
- **F1~F13 UX 흐름**: 단원 카드 → 개념 먼저 / ✏️ 바로 문제 풀기 / 마지막 단계 `🎉 문제 풀러 가기 →` / 퀴즈 상단 `🎬 개념 보기`↔`← 문제로 돌아가기` 같은 문제 복귀 / 개념 없는 단원 바로 퀴즈.
- **G1~G11 공개 PWA**: 🧪 리모컨 0 · 12학기 선택·필터 · m5-2 개념→퀴즈→복귀 · 학기 토글 · SW `elementary-v17` 캐시(v16·v15 없음) · 오프라인 열림.
- **K1~K2 초2 네 자리 수**: 위 사용자 지적 건 전/후 상태·7상자·7000 공개 검증.
- **H1**: 콘솔 오류 0건.
- **I1~I3 파일**: `dist`=배포본 일치 · `sw.js` `elementary-v17`(v16 없음) · PWA만 manifest/SW · v17 신규 빌더 + v16 원리 빌더 35개 함수 마커 포함 · 학년 카드 위계 CSS·JS(`gs-semrow`·`strong.gs-sem`·`font-size:27px`·`g2-hide`) 포함.

## 산출물

- `verify17.py` — 검증 스크립트(원본 `work/elementary-study/verify17.py`)
- `verify17-results.json` — 65개 항목 결과 (65/65 PASS, console_errors 0)
- `shots/` — 390×844 대표 스크린샷 26장
  - **사용자 지적 건**: `v17-g2-thousand7.png` · `v17-g2-thousand7-pre.png` · `v17-g2-thousand7-ok.png`
  - 초1~초6 대표 컷: `v17-g1-m1g-1-count` · `v17-g1-m1g-5-add` · `v17-g2-m1-1-hundred` · `v17-g2-m2-2-gugu` · `v17-g2-thousand7` · `v17-g3-m3-1-add` · `v17-g3-m3-4-mul` · `v17-g3-m3-7-mulmeaning` · `v17-g4-m4-1-bignum` · `v17-g4-m4-4-move` · `v17-g4-m4-8-triangle` · `v17-g5-m5-1-mix` · `v17-g5-m5-2-factor` · `v17-g5-m5-8-fracmul` · `v17-g6-m6-1-fracdiv` · `v17-g6-m6-11-circle` · `v17-g6-m6-12-cyl`
  - 화면: `v17-sem-grade-select` · `v17-sem-mixed-1-1` · `v17-ux-*`(4장) · `v17-live-route-g5`
- 실행:
```
cd work/elementary-study
LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify17.py
```
- 수정 전 원본: `work/elementary-study/backup-20261220-v17-pre/`
- 캐시 `elementary-v17` · 라이브 `https://toheartgirl.github.io/happystudy/elementary/` · 피클 미니앱 `caacbb9b-8e39-4f51-ba99-f82308e20eed` 동기화.
- 검증 중 발견: 첫 실행에서 K1만 FAIL — 실제 화면은 정상(정답 전 7상자·?·7000 숨김, 정답 후 7상자·7000 공개, 스크린샷 육안 확인)이었고 검사가 `1000` 아이콘 글자를 라벨로 잘못 센 테스트 버그였음 → `y=104` 라벨만 세도록 검사 수정 후 재실행 65/65 PASS. `src/` 수정은 필요 없었다.
