# 중학 국어 v27 검증 — 이슈 #6 Codex v26 재검수 P1 3건(R26-01~03) + P2 3건(MK-06/07/09)

- 대상: `middle-korean/index.html` (v27), `middle-korean/sw.js` (`middle-korean-v27` 이후)
- 실행: `qa/mk-v27-20261219/test_v27.py` (로컬: 스크립트가 `/workspace/work`를 루트로 127.0.0.1:8891 에서 서버를 직접 띄움)
- 환경: Playwright(headless Chromium), `LD_LIBRARY_PATH=/workspace/work/qa-browser-libs/root/usr/lib/x86_64-linux-gnu` 필요
- 라이브 검증: `MK_URL=https://toheartgirl.github.io/happystudy/middle-korean/ MK_TAG=live python3 test_v27.py`

## 결과 (라이브)

- `https://toheartgirl.github.io/happystudy/middle-korean/` 대상 동일 스위트 **219/219 PASS** → `results-live-v27.json`
- 라이브 해시: `index.html` `4eb50fb9b61f266b35441240067e89f3bbe552f44ed434c5ebf5c8a559510416`(1,280,151 B), `sw.js` `dd74faafef2d4cd28767f63cfb5c9a41153719e614e5825005cf707186a56a40` (`middle-korean-v27`)

## 결과 (로컬)

- 전체 **219/219 PASS** → `results-local-v27.json`
  - MK-01 21/21 · MK-02 19/19 · MK-03 17/17 · MK-04 14/14
  - R26-01 49/49 · R26-02 25/25 · R26-03 14/14
  - MK-06 16/16 · MK-07 14/14 · MK-09 11/11
  - 회귀(REGRESS) 13/13 · 오프라인(OFFLINE) 6/6 (`middle-korean-v27`, 구 v26 캐시 제거)
- 레거시 저장본 호환 `test_legacy_v27.py` **13/13 PASS** → `results-legacy-v27.json`
  - v25 저장본(optv 없음·examId 없음) 이어풀기: 보기 순서 재매핑(44/45), v26 형식 승격, examId는 기존 지문 키 형식으로 결정적 발급
  - v26 만료 저장본(examId 없음): 부팅 시 1회 자동 채점, 기존 지문 키로 장부·결과 기록, 재로드 2회 중복 0

## 그룹별 확인 내용

- **R26-01**: 선택창을 둔 채 만료(같은 회차·다른 회차) → 시작 시 이전 시험 1회 자동 채점(1/45·auto·오답 44)·장부 1건·결과 저장, 새 시험 새 examId로 시작, 시험 화면 만료 배너·홈 자동 채점 안내 유지. 새로고침 2회에도 결과·장부·학습량 1회 유지. 경계(79:59 정상 확인창 / 80:00 만료 먼저 채점).
- **R26-02**: A·B 같은 시험(4답) → A 제출 4/45(누적 시도 4·장부 1) → B는 확정 결과 읽기 전용("다른 탭에서 먼저 제출했어요"), 늦은 답 변경·재제출 무시. 2문항 제출 후 이전 탭에서 추가·재제출 시 90문항 누적 재현 경로 차단(B 2/45 고정). 동시 제출 경합도 1회 집계(2/45·attempts 2·ledger 1).
- **R26-03**: A가 고1 11월로 교체 → 새 examId·1답 저장. B(중1 시험 Q3)는 storage event로 잠금+배너("다른 탭에서 모의고사가 바뀌었어요"), 늦은 입력 거절, 제출 버튼 숨김. B·A 새로고침 후에도 새 examId·시작 시각·문항 순서·답안 유지, B는 새 시험 1/45 이어풀기.
- **MK-06**: 빈 시험 수동 제출·자동 만료 → 0/45 결과는 남기되 푼 문항 0·오답 노트 0·연속 학습 0. 부분 응답 1정답+1오답 → attempts 2/solved 2/correct 1, 오답 노트는 실제 틀린 1문항만.
- **MK-07**: 45문항(43정답·2오답) → 진도 45, 오답 노트 2. 같은 두 문항 오답 복습 → 진도 45 유지(47 아님), 누적 시도 47. 고유 ID 1,000개 채운 뒤 더 풀어도 1000/1000. v26 이전 1,035/1,000 저장값은 1000/1000으로 보정, 정답률은 누적 시도 기준(800/1035=77%).
- **MK-09**: 360×740에서 답안지로 24번 이동 → 한 번의 나가기/뒤로가기로 홈 도착, 답안 보존, 이어풀기 2번.
- **회귀**: MK-01 정답 위치 분포·전수 매핑, MK-02 교체 확인창, MK-03 만료 자동 채점(응답 1문항만 학습량 반영하도록 기대값 갱신), MK-04 두 탭 병합, 오늘의 10문제·뒤로가기·OMR 2단계 제출, 오프라인(SW `middle-korean-v27`).

## 증거

- `shots/` — 38장 (r2601-*, r2602-*, r2603-*, mk06-*, mk07-*, mk09-*, mk01~04·회귀·오프라인)
- `results-local-v27.json`, `results-legacy-v27.json`, `results-live-v27.json`
- 주의: 테스트 실행 시 `PyAudio/AudioContext` 관련 헤드리스 메시지는 제외하고 콘솔 오류 0건.
