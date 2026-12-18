# 중학 국어 v26 — 이슈 #6 MK-01~04 수정 검증 (2026-12-19)

- 대상: `middle-korean/index.html`, `middle-korean/sw.js` (`middle-korean-v26`)
- 로컬 검증: `/workspace/work`를 루트로 `python3 -m http.server 8891` 실행 후
  `python3 qa/mk-v26-20261219/test_mk6.py` (MK-01~04 + 회귀 + 오프라인) / `test_legacy.py` (v25 저장본 호환)
- 결과: `results-local-v26.json` 89/89 통과, `results-legacy-v26.json` 5/5 통과
- 화면: `shots/` (mk01·mk02·mk03·mk04·offline 등)

## MK-01 · 정답 위치 재분배
- `migrate_mk01.py`(seed 20261219)로 1,000문항 보기 순서를 한 번 결정적으로 재배치.
  - 학년·영역·보기 수(4/5)별 균형, 독서·문학은 지문 묶음 안에서도 균형.
  - 정답을 옮길 때 두 보기를 맞바꾸고 `a`, `why`/`note`의 원문자(①②③④⑤)와 뒤따르는 조사(은/는·이/가)를 함께 고침.
  - 결과 분포: ① 223 · ② 225 · ③ 224 · ④ 224 · ⑤ 104 (v25: ① 476 · ② 151 · ③ 155 · ④ 146 · ⑤ 72)
  - 바뀐 789문항의 예전 정답 위치는 `legacy-opt-a.js` → `LEGACY_OPT_A`로 넣어 v25 이어풀기 답안을 새 위치로 옮김(`EXAM_OPT_V = 26`).
- 고1 11월 45문항 모두 ① 선택: v25 37/45(82%) → v26 정답 키 수와 일치(표본 8~12/45, 18~27%). 출제 표본 32회 최대 ① 14/45(31%).
- 해설·정답 번호·보기 순서 45/45 대조 통과, 이어풀기 뒤 같은 뜻 보기로 채점됨.

## MK-02 · 기존 답안 교체 확인
- `exStartBtn`·`exResumeDrop` 모두 진행 중 시험이 있으면 `#examConfirm` 모달(답한 문항 수·남은 시간 표시)을 띄움.
- 취소 시 `ids`·`answers`·`startedAt`·`ts` 그대로 유지. 확인 시에만 삭제 후 새 시험 시작.

## MK-03 · 만료 시험 1회 자동 채점
- 부팅·reload·focus·visibilitychange·시트 열기에서 만료 감지 → `navigator.locks`로 탭 간 직렬화 + `mid_kor_exam_graded` 장부로 1회만 `examApply`.
- 결과는 `mid_kor_exam_last`에 보존, 홈에 `#examNotice`(시간이 끝나 자동으로 채점했어요 · n/45 · 결과 보기) 표시. 재로드·재포커스에도 중복 집계 0.

## MK-04 · 두 탭 답안 병합
- 저장 시 `ts`(문항별 수정 시각) 기준으로 최신 답안을 병합해 기록, `storage` 이벤트로 다른 탭 답안을 즉시 반영(현재 문항·OMR 갱신, 빠진 항목은 재저장).
- A·B 입력 순서를 바꿔도 세 답 유지, 같은 문항은 더 늦게 고른 답이 이기고 오래된 탭이 덮어쓰지 않음.
