# 매쓰 드릴 레이싱 100 v45 검증 요약 (2026-12-21)

## 1. 3D 반사 그림자 버그 수정
- **원인**: 홈 360° 쇼룸 받침 반사가 WebGL 캔버스 전체를 받침 가운데 가로선(`cy0`) 기준으로 **2D 상하 뒤집기**해서 그리는 방식이었다. 카메라가 비스듬히 내려다보는 원근 화면이라 앞·뒤 바퀴의 접지선이 서로 다른 화면 높이에 있는데, 한 줄로 뒤집다 보니 반사된 바퀴·차체가 실제 차와 어긋나고 이중상이 생겼다(v44 `paintShowcase3D`: `g.translate(0,2*L.cy0); g.scale(1,-1); g.drawImage(cv,...)` alpha 0.17).
- **수정**: 지면(y=0, 타이어 접지면)을 거울면으로 둔 **3D 거울상**을 같은 카메라로 한 번 더 렌더한다.
  - `s3dDraw(..., mirror)`: `st.pivot.scale.set(1, mirror?-1:1, 1)` 후 렌더 → `paintShowcase3D`가 정상본을 임시 캔버스에 복사하고, 거울상 캔버스를 받침 타원(`L.cx,L.pedY,rx*0.98,ry*0.98`) 안에 alpha 0.18로 합성한 뒤 정상본을 위에 그린다. 타이어가 닿는 y=0이 거울면이라 반사된 바퀴가 실제 바퀴에 정확히 붙는다.
  - 2D 폴백(`paintShowcase2D`)도 점을 y→−y로 다시 투영한 `ptsM`으로 반사를 그리게 수정.
  - `showArt` 그림자·우주선 글로우를 `pedY±` → `L.cy0`(모델 원점 y=0의 화면 투영선)으로 정렬.
  - 타이틀·차고·홈 360° 쇼룸 공통 경로.
- **시각 증거**: `shots/compare_reflection.png` (v44 2D 뒤집기 vs v45 3D 거울상), `shots/show_ship_ref.png`(살짝 뜬 우주선), `shots/show_sports_ref.png`, `shots/show_race_ref.png`, `shots/show_goldf1_ref.png`, `shots/show_cat_chat_*.png`(4방향), `shots/show_garage_ref.png`.

## 2. 학습 콘텐츠 대폭 확충
- **문제 종류 8 → 14종**: 기존 add·sub·mix·mul·div·mdiv·frac + 신규 **소수(dec)·규칙(pat)·도형/측정(shape)·비율/백분율(ratio)·□ 방정식(eq)·응용 문장(app)**, 전체 섞기(all, 단계별 가중 풀 — 고난도는 괄호 식 포함).
- **난이도 3 → 4단계**: low(쉬움) · mid(보통) · high(어려움) · **chal(도전)** — 종류×난이도 **24 → 56 조합**.
- **한 줄 핵심 해설(why/whyEn)**: 모든 문제에 왜·어떻게 푸는지 한 줄(예: "공통분모 12로 통분: 3/4=9/12, 4/6=8/12 → 17/12", "직육면체의 부피 = 가로×세로×높이 = 3×3×4 = 36cm³").
- **오개념 오답(distractor)**: 자리 이동(×10/÷10), 부호 착각, 공통분모 무시 등 흔한 실수를 오답 보기로. 소수 문항은 전용 보기 생성기(`makeDecChoices`)로 소수 표기 보기.
- **문장 문제 표시**: `#qExpr.wordq` — 줄바꿈 표시 + 두 줄 안에 들어오도록 글자 크기 자동 축소, `= ?`는 한 덩어리(`.eqq`)로 유지. eq 문제는 등호 중복(`4+□=10=?`) 제거.
- **오답 해설 UI**: 오답 시 게이트 팁 자리에 `💡 한 줄 해설` 카드(`#gateTip.why`, 보기 잠금 2초 동안), 결과 화면·홈 오답 복습 목록에 `💡` 해설 줄(`.rvwhy`) 추가. 해설은 한/영 모두 제공(EN 모드 한글 0).
- **도전 코드**: bit28 확장으로 새 종류·도전 난이도까지 14×4×3×2=336 조합 인코딩, 기존 v44 코드 144개 디코드 호환 유지. 미니앱 백엔드 `app.py`의 KINDS/LEVELS도 갱신.
- **기타**: 설정 시트 콤보 보너스 문구를 실제 규칙(5·10·20·50·80·100연속 → −1·−2·−5·−15·−25·−40초, 주행 시간 35% 상한)과 일치.

## 3. 검증 결과 (로컬 — Playwright, 390×844 및 844×390, 콘솔 오류 0)
| 구분 | 결과 |
|---|---|
| `verify_v45.py` (SKIP_MATRIX=1: 로드·카탈로그·selfTest·코덱·3D 반사 캡처·설정 UI·회귀·가로·SW/오프라인) | **52/52 PASS** |
| `verify_matrix.py` BATCH=1 (add·sub·mix·mul·div·mdiv·frac·dec × 도전) | **10/10 PASS** |
| `verify_matrix.py` BATCH=2 (pat·shape·ratio·eq·app × 도전 + all 4단계 + EN 해설) | **11/11 PASS** |
| `selfTest` (14종×4단계×120 = 6,720문제) | 실패 0 · 해설 누락 0 · whyEn 한글 0 |
| `probe_tester.py` (tester.html) | 14종·selfTest 2,240 실패 0 · 콘솔 오류 0 |
| `probe_mini.py` (미니앱 index) | 14종·selfTest 2,240 실패 0 · 콘솔 오류 0 |
| `probe_live.py` (라이브) | **10/10 PASS** (selfTest 3,360 실패 0, SW v45 캐시 29개, 오프라인 재접속·주행) |
| 옛 v44 도전 코드 호환 | 144/144 |
| 새 도전 코드 왕복 | 336/336 |

- 라이브 해시 일치: index `20df7958…` · sw `db8efc5c…` · tester `91aab575…` · manifest `5be1a26c…`
- 커밋: `6fea209` (math-racing/index.html, tester.html, sw.js)
- 미니앱 `becb8928-1727-4734-979b-4e45588da7c7` 동기화 완료(페이지+14파일+app.py), pull sha256 `b3a94ba7…` 로컬과 일치.

## 4. 파일
- `verify_v45.py`, `verify_matrix.py`, `probe_tester.py`, `probe_mini.py`, `probe_live.py` — 검증 스크립트
- `patch_content.py`, `pg_new.js`, `patch_reflection.py`, `build_tester_v45.py`, `sync_mini_v45.py` — 패치 스크립트
- `verify_final_rest.json`, `verify_matrix_1_results.json`, `verify_matrix_2_results.json`, `verify_live_results.json` — 결과 JSON
- `shots_jpg/` — 증거 스크린샷 JPG 42장 (전체 PNG는 `shots/`)
