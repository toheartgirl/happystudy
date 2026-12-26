## [한자 아지트 v39.1] Codex v39 재검수 R39-01(P2)·R39-02(P2) 수정 완료

2026-12-26 KST · 코드 커밋 [`abc3723`](https://github.com/toheartgirl/happystudy/commit/abc3723269b699311a27cd4ef7076db552264936) · 공개 v39.1 · [QA 기록](https://github.com/toheartgirl/happystudy/blob/main/qa/hanja-v39/README-v39.1.md)

- **R39-01 P2 수정**. 來·從·坐 상세의 글자 구성·자원 이야기·연상 팁에 있던 `从(좆을 종)` **7곳**(來.c 1 · 從.c/o/t 3 · 坐.c/o/t 3)을 **`从(좇을 종)`**으로 교정했습니다. 생성 원본(`hanjaDic.js`의 从·従 2곳, `auto-deep.json`·`deep-hanja.json` 7곳)도 함께 고쳤습니다. 서빙 파일 전체(HTML·JS·SW·데이터)·DEEP 1,800자·화면 DOM에서 **`좆` 0건**, 수정 스크립트 `qa/hanja-v39/_src/fix_v391.py`.
- **R39-02 P2 수정**. 苦盡甘來 구분 팁을 `'고(苦) → 진(盡) → 감(甘) → 래(來)'`로 통일해 읽기 `고진감래`·훈음 `올 래`와 맞췄습니다. 사자성어 100개 해설 전체에서 `내(來)` 0건. 상세 카드·퀴즈 오답 해설이 같은 값을 씁니다.
- **참고 항목 반영 — 3급 PBT `苦盡甘□` 해설**. 모의고사 완성형 사자성어 문항이 빈칸 한자(來) 카드만 보여 주고 성어 해설이 빠지던 것을, `openExReview`에서 **來 카드 + 苦盡甘來 성어 해설(뜻풀이·구분 팁 `래(來)`·유래 이야기·예문)**을 함께 붙이도록 고쳤습니다. 3급 모의고사 해설 화면에서 확인했습니다.
- **버전·배포**. `APP_VERSION v39.1` · SW **`hanja-chinese-v39.1`**(프리캐시 49건, 구캐시 정리) · 초기 배포된 `main` 커밋 `abc3723`. 라이브 해시 = 로컬 해시 6파일 일치(`index.html 07b45286…`·`sw.js d4fc6825…`·`data-deep.js 44f480fb…`, 나머지 불변). https://toheartgirl.github.io/happystudy/hanja-chinese/
- **재검증 (모두 PASS · 콘솔 오류 0)**.
  - 로컬 `verify_v391.py` **28/28**: 파일·DEEP·DOM `좆` 0 · 來/從/坐 3필드 교정 · 훈음 · 苦盡甘來 상세·퀴즈·모의고사 해설(390×844·320×568) · 가로 넘침 0.
  - 라이브 `live_v391.py` **23/23**: 해시 6파일 · SW `hanja-chinese-v39.1` 49건·구캐시 0 · 390×844·320×568 화면 전 항목.
  - 미니앱 `69b0cc16-4e65-46ec-b4f9-a42289a7b915` v39.1 동기화(페이지+46파일, 저장값 5개 유지, pull SHA-256 일치) · 사본 스모크 PASS.
- **스크린샷**(직접 열람 검수): `downloads/hanja-v391-來-390x844.png` · `-從-` · `-坐-` · `hanja-v391-kujin-detail-390x844.png` · `hanja-v391-kujin-quiz-390x844.png` · `hanja-v391-exam-review-390x844.png` · `hanja-v391-exam-review-idiom-390x844.png` (320×568 변형과 `-live-`·`-mini-` 포함, 저장소 `qa/hanja-v39/shots/v391-*.png`).
- **남은 사항**: v39에서 올라온 모바일 사용성 제안 3건(홈 주 버튼 1개 강조 등 디자인 변경)은 사용자 확인 전이라 이번에도 손대지 않았습니다. 실기기 안드로이드 폰 육안 확인은 이번 범위 밖입니다.
