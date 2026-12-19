# 중학 국어 v28 검증 — 이슈 #6 Codex v27 재검수 R27-01~04 + MK-05/08/10

- 대상: `middle-korean/index.html` (v28, 1,291,684 B, SHA-256 `89b2eb16334afe6a73167053e5f11832a2b7df2fe910b575d7d46f2757963f37`), `middle-korean/sw.js` (`middle-korean-v28`, SHA-256 `47e48ef206f9c7f9fa05b130494cf51d26b6605cc5e6508584c357ab28303d76`)
- 공개 커밋: `b0f2f58` (toheartgirl/happystudy main)
- 실행:
  - 신규: `qa/mk-v28-20261220/test_v28.py` (로컬: 스크립트가 `/workspace/work`를 루트로 127.0.0.1:8892 서버를 띄움)
  - 회귀(구 v27 스위트): `qa/mk-v28-20261220/test_v28_regress.py`
- 환경: Playwright(headless Chromium), `LD_LIBRARY_PATH=/workspace/work/qa-browser-libs/root/usr/lib/x86_64-linux-gnu` 필요
- 라이브: `MK_URL=https://toheartgirl.github.io/happystudy/middle-korean/ MK_TAG=live python3 test_v28.py` (배치 실행 시 `MK_OUT=<파일>`로 배치별 결과를 합침)

## 결과

- 로컬 **393/393 PASS** — 회귀 219/219 (`results-local-v28.json`) + 신규 174/174 (`results-local-v28new.json`)
- 라이브 **393/393 PASS** — 회귀 219/219 (`results-live-v28.json`) + 신규 174/174 (`results-live-v28new.json`)
  - 라이브 해시 일치 확인: index `89b2eb16…`(1,291,684 B), sw `47e48ef2…`(`middle-korean-v28`)

| 그룹 | 검사 수 | 내용 |
|---|---:|---|
| R27-01 | 35 | 확인창 열 때의 examId·startedAt·답 수·ts 최대 보관, 승인 직전 잠금 재대조: 다른 시험 교체 시 승인 폐기·안내(삭제/새로 시작 두 경로, 취소 대조군), 같은 시험 답 증가 시 최신 개수로 재질문, 재접속 2회 보존 |
| R27-02 | 32 | 삭제 확인창 만료 승인 시 잠금 안 만료 재검사 → 자동 채점·장부·결과·안내 저장 확인 후 진행본 정리: 79:58 확인창 → 80:01.1 승인, 80:00 경계, 79:59 정상 삭제, 만료 후 취소, 시작 확인창 만료 승인(이전 채점+새 시험 배너), 재접속 2회 중복 0 |
| R27-03 | 28 | 잠금 안 최신 저장본에 변화분만 합산(state/noteSolved/examApply/saveAnswer): A 4답 제출(3/45·오답 1) → 새로고침 없는 B 홈 4/1000·75% → B 새로고침 없이 고1 11월 1답 제출 → 진도 5·시도 5·정답 4·오답 1 유지·오답노트 열림, 중간 새로고침 대조군·A/B 제출 순서 반대 동일 |
| R27-04 | 21 | 늦은 탭 확정 결과 표시: 실시간 제출 4/45(점수·해설·후입력 차단·장부 1·시도 4), 장부만 먼저 기록된 결정적 경합에서 「채점 결과를 불러오는 중」 잠금 → 타이머 재조회 / 결과 storage 이벤트 두 경로로 2/45·1/45 확정 결과 열림, 표시만 하고 통계 재기록 0 |
| MK-05 | 15 | g09『빨간』·g30『날씨가』 찾기형 문제 선택 전 밑줄 제거, 해설(why)에서만 `.ul` 표시. 찾기형 문항 문제 본문 `.ul` 잔존 0건 |
| MK-08 | 30 | 4개 학년 × 3개 난이도 12조합 + 난이도 먼저→학년 변경 4조합 + 데이터 기준값 검산 12조합: 출제 범위 안내 숫자 == 네 영역 합계 |
| MK-10 | 13 | 품사 5/5·고1 11월 45/45 만점 전용 문구, 4/5·44/45와 문구 구분, 오답 버튼 표시/숨김. '거의 다 맞혔습니다/틀린 문항의 해설만' 미출력 |
| 회귀 | 219 | MK-01~04, R26-01~03, MK-06/07/09, REGRESS, OFFLINE(`middle-korean-v28` 캐시·구 v27 제거) — 구 v27 스위트 그대로 |

## 증거

- `shots/` 67장 — r2701-*, r2702-*, r2703-*, r2704-*, mk05-*, mk08-*, mk10-* 및 v27 회귀 화면
- `results-local-v28.json`, `results-local-v28new.json`, `results-live-v28.json`, `results-live-v28new.json`
- 콘솔 오류·페이지 예외 0건(헤드리스 AudioContext 메시지 제외)

## 미검증 범위

- 실물 모바일 기기·iOS/Safari, 80분 실시간 대기, 실제 절전·앱 전환 조합은 가상 시계와 다중 탭으로만 검증.
- R27-04의 실제 동시 실행 경합은 실시간 제출 조건과 장부만 먼저 기록된 결정적 재현 두 가지로 확인.
