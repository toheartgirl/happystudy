# 매쓰 드릴 레이싱 100 v46 검증 요약 (2026-12-21)

- 대상: `work/happystudy/math-racing/` — `index.html` (842,945 B, SHA-256 `68184052…`), `tester.html` (850,168 B, `e6318b3a…`), `sw.js` (`math-racing-v46`, 4,367 B, `a6624f92…`)
- 공개 커밋: `442bda2` (toheartgirl/happystudy main, author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`) — `math-racing/index.html`·`tester.html`·`sw.js` 3파일만
- 라이브 일치: https://toheartgirl.github.io/happystudy/math-racing/ — index `68184052…`(842,945 B) · sw `a6624f92…`(4,367 B) · tester `e6318b3a…`(850,168 B) · manifest `5be1a26c…` 로컬과 해시 일치(푸시 후 약 51초)
- 피클 미니앱 `becb8928-1727-4734-979b-4e45588da7c7` 동기화: `mini-app update` 완료(페이지 + 14파일). `mini-app pull` SHA-256 `8aa1c88467a963045880ba54246be249a3df5bd41c5f92482cb2ae21b574d1be` = 로컬 `mini-apps/math-gate-race/index.html`(850,871 B)과 바이트 일치. 공개본 🧪 0줄 / 미니앱 🧪 4(테스트 리모컨 core·panel 보존), 미니앱 `serviceWorker` 등록 없음.
- 백업: `work/backup/20261221-math-v46-pre/` (v45 index·tester·sw·assets, 미니앱 index·app.py)

## 1. 오개념 저격 — 고른 오답 1:1 원인 진단 (한/영)

- **흔한 실수 오답을 먼저 만든다**: `PG.misCands(kind, p)`가 종류·문제 숫자에 맞는 오개념 값을 계산하고, `makeChoices` / `makeDecChoices`가 일반 오답 풀보다 먼저 두 자리를 채운다.
  - 덧셈: 받아올림 누락(10·100)·두 번 올림 / 뺄셈: 받아내림 누락·두 번 내림 / 덧뺄셈: 마지막 계산 빠뜨림·부호 착각 / 곱셈: 한 번 덜·더 곱함·받아올림 누락 / 나눗셈: 곱셈구구 한 칸 옆·나누는 수를 답으로·나누지 않고 뺌·몫의 십의 자리
  - 분수: **분모끼리 그대로 더하기/빼기**·분자만 계산·통분 누락·분자에 곱할 수 빠뜨림·뒤집지 않고 곱하기·분자/분모 거꾸로
  - 소수: **소수점 ×10/÷10/×100/÷100 이동**·옮기지 않음·소수 첫째 자리/일의 자리 오계산
  - 규칙: 부호 반대로·마지막 수 반복·차이 덧셈 횟수·배수 규칙 착각 / 도형: 둘레↔넓이 혼동·삼각형 ÷2 누락·겉넓이↔부피·180×n·단위 10배 / 비율·응용: **할인액(빼야 할 돈)을 그대로**·할인 전 가격·100%−값·×2/÷2·주어진 수 그대로
  - 방정식: 반대 연산 대신 같은 연산·거꾸로 계산 순서·괄호 덩어리 무시 / 괄호 계산: 곱셈·나눗셈을 먼저(연산 순서 무시)
- **1:1 진단**: `PG.make`가 보기마다 `mis:[{ko,en}|null]`을 붙인다(정답 보기는 null). 생성기 후보에 없는 일반 오답도 `diagnosePick`이 값의 관계(±1·±10·×10·자리 뒤바뀜·공식 혼동 등)로 원인을 짚어 **모든 오답 보기에 진단이 빠짐없이** 붙는다.
- **표시 형식**: `🎯 6을 고른 이유: 받아올림한 10을 더하지 않았어요 (받아올림 누락)` (받침에 맞춘 을/를: 0·1·3·6·7·8 → 을) / EN `🎯 You picked 6 — Forgot to add the carry of 10`.
- **나오는 곳**
  - 주행 오답 순간 `#gateTip` 해설 카드 바로 아래 `#gtMis` 줄(2초 보기 잠금 동안). 정답을 맞히거나 다음 문제로 넘어가면 닫힌다. 기존 v45 계약 유지: `.gtTxt`는 `💡 한 줄 해설`만 그대로 담고 진단은 별도 `#gtMis`에 둔다(EN 모드 한글 0).
  - 결과 화면·홈 오답 복습 목록의 각 틀린 문제에 `🎯 …` 줄(`.rvmis`) 추가 — 새로고침 뒤에도 유지(localStorage `race.lastWrong`에 `raw` 토큰·`pickText`·`ansText`·`mis` 저장).
  - 오답 복습지 PDF 2쪽 정답지에도 `오답 원인`으로 같은 진단이 들어간다.
- **정답 뒤 사라짐**: 정답을 고르면 `clearWhyTip`이 `#gtMis`를 비운다(실측). 가속 실패로 게이트에 멈춘 경우(`onGateStop`)에는 마지막으로 고른 오답의 진단을 이어서 보여 준다.

## 2. 구몬식 A4 PDF 학습지 (순수 JS · 오프라인 · 외부 전송 0)

- **모듈**: `WSP` (index.html 내). 200dpi A4 캔버스 1654×2339를 로컬 Pretendard(제목 Black Han Sans)로 그리고 JPEG로 구워 **PDF 1.4**(`/Filter /DCTDecode`, MediaBox `[0 0 595.28 841.89]`, 2쪽, 594~800KB)를 JS에서 직접 조립한다. 외부 CDN·서버 전송·`window.print()` 0건.
- **1일 1장 드릴 PDF** (20문제, 매번 새 숫자 · 중복 문제 회피)
  - 1쪽: kicker `매쓰 드릴 레이싱 100 · 학습지` / 제목 `1일 1장 수학 드릴` / 우측 알약 `종류 · 난이도 · 20문제`(KR) 또는 `Daily Math Drill`(EN) / **이름·날짜·목표 시간·걸린 시간·점수 `/ 20`** 기입 칸 / 2단 10행 문제 칸(번호 뱃지).
  - 표기: **세로셈**(덧·뺄·곱 2항 정수, 소수는 소수점 자리 맞춤) · 가로셈 · **□ 빈칸**(방정식 `□`·비례식 `?`·`= □`) · **분수**(분자/분수선/분모 스택) · 소수 · 규칙 `→ □` · 괄호식 · 문장제(3줄까지 자동 줄바꿈·글자 축소 + `답 □`).
  - 2쪽: `정답 및 해설` — 1쪽과 같은 2단 1:1 배치로 정답 + 한 줄 핵심 해설(칸에 맞게 자동 축소·줄바꿈).
- **오답 집중 복습지 PDF** (결과 화면·홈 오답 복습)
  - 1쪽: `오답 집중 복습지` — 이번/지난 레이스에서 고른 오답 원문(같은 문제, 원문 토큰 사용)을 먼저, 모자란 자리는 같은 종류·난이도의 **닮은 문제**로 20개까지 채운다.
  - 2쪽: 오답 문제는 빨간 뱃지 + `정답 · 내 답 N` + `해설` + `오답 원인`(1:1 진단), 닮은 문제는 정답·해설.
- **버튼 배치**(주행 UI는 건드리지 않음): 결과 화면 복습 카드 아래 `🖨️ 1장 드릴 PDF` / `🖨️ 오답 복습지 PDF` 두 버튼(`#pdfDrillBtn`·`#pdfWrongBtn`), 홈 `📝 오답 복습` 시트 상단 같은 버튼 두 개(`#hPdfDrillBtn`·`#hPdfWrongBtn`) + 안내줄(`1장 드릴: 덧셈 · 보통 · 20문제 | 오답 복습지: 지난 오답 N개 + 닮은 문제`). 틀린 문제가 없으면 오답 복습지 버튼은 비활성.
- **저장/공유**: `<a download>`로 Blob PDF 저장(파일명 예 `매쓰드릴_1일1장_소수_보통_20261221.pdf`, `매쓰드릴_오답집중복습지_20261221.pdf`; EN `math-drill_1day_dec_high_20261221.pdf`). `<a download>`가 없는 WebView에서는 `navigator.share({files:[File]})`로 폴백(실측: PDF 파일 1개·application/pdf·>100KB 전달). 다운로드함·공유 시트 안내 토스트.
- **가족끼리 공부대결 금지**: 관련 문구·기능 0건(실측 `'가족'` 0).

## 3. 검증 결과 (Playwright headless Chromium, 390×844 · 844×390, 콘솔 오류 0)

| 구분 | 결과 | 비고 |
|---|---|---|
| v45 회귀 스위트 `verify_v46_regress.py` (SKIP_MATRIX=1, SW 캐시명만 v46로 갱신) | **52/52 PASS** | 공유 호스트에서 브라우저가 중간에 종료되는 일이 있어 A–D(19/19)와 E–G(33/33, `verify_v46_regress_efg.py`)로 나눠 실행 후 `verify_v46_regress_results.json`으로 병합. 실패 0 |
| 주행 콘텐츠 매트릭스 `verify_matrix_v46.py` | **10/10 + 11/11 PASS** | add~dec / pat~app × 도전 + ALL 4단계 + EN 해설. 오개념 보기 교체 뒤에도 보기 3개·정답 일치·소수 표기·문장 줄바꿈 유지 |
| v46 신규 `verify_v46_new.py` Part1 (A–C) + `verify_v46_de.py` Part2 (D–E) | **35/35 + 16/16 = 51/51 PASS** | `verify_v46_new_all_results.json` |
| `selfTest` 14종×4단계×120 = 6,720문제 | **실패 0 · 해설 6,720 · 진단 13,440건** (오답 2개×6,720) | 진단 누락 0 · ko 한글 · en 한글 0 |
| 종류×난이도 오답 진단 표본 224문제 + 괄호 120표본·할인 40표본 | bad 0 · 14종 문구 존재 | 핵심 키워드 실측 9/9: 분모끼리 더하기·통분 누락·받아올림·받아내림·소수점 ×10/÷10·부호 착각·괄호 연산 순서·도형 공식·할인액 |
| 주행 오답 9종(add·sub·frac·dec·pat·shape·ratio·eq·app) + EN | 1:1 진단 카드 문구 완전 일치, 정답 뒤 닫힘 | `🎯 [보기]을 고른 이유: [진단]` |
| 실제 버튼 다운로드 4건(결과 드릴·결과 오답·홈 드릴·홈 오답) | 파일명·바이트 수 `__mgr.pdfMeta().len` 일치 | `expect_download` 실측 |
| PDF 구조/이미지(pypdf+fitz+PIL) | 2쪽 A4 595.28×841.89 · DCTDecode 2 · 외부 링크 0 · JPEG 1654×2339 · 비백지(1쪽 nonwhite 4.8%·dark 2,800+/accent, 2쪽 7%+) | 드릴·오답 복습지 모두. 오답 복습지 2쪽 붉은 뱃지/내 답 검출 |
| 드릴 PDF 18조합(14종+all, 4난이도) | 전부 2쪽·20문제·150KB↑·파일명 정상 | 483KB~769KB |
| EN 드릴 PDF | 영문 파일명·2쪽 A4·이미지 정상 | 페이지 미리보기 눈으로 검수 |
| `navigator.share` 폴백 | `<a download>` 제거 시 PDF File 1개 share 호출 | 응답 `{ok:true,mode:'share'}` |
| 오프라인(SW `math-racing-v46` 캐시 29개) | 오프라인 새로고침·입장·dec/high 주행 + PDF 생성(%PDF-1.4, 2쪽) | 콘솔 오류 0 |
| `tester.html` | selfTest 2,240 실패 0 · 진단 4,480 · PDF 586KB 2쪽 · `__TESTER` 보존 · 콘솔 오류 0 | `tester_mini_v46_results.json` |
| 미니앱 로컬 index | selfTest 2,240 실패 0 · 진단 4,480 · PDF 578KB 2쪽 · 🧪 4 보존 · 콘솔 오류 0 | 동일 JSON |
| 라이브 `probe_live_v46.py` | **PASS** — selfTest 1,120 실패 0·진단 2,240, dec 오답 진단 카드, 라이브 PDF 580,161 B 2쪽, 캐시 `math-racing-v46` | `verify_live_v46_results.json` |

- 시각 증거(`shots_jpg/`): UI `v46_race_wrong_{frac,dec,shape,eq}.jpg` (게이트 진단 카드), `v46_race_wrong_en_frac.jpg`, `v46_result_collapsed.jpg`(PDF 버튼 포함 한 화면), `v46_result_review_open.jpg`, `v46_home_review.jpg`, `v46_home_review_en.jpg`, `v46_land_home_review.jpg`(844×390), `v46_tester_race.jpg`, `v46_mini_race.jpg`; PDF `pdf_drill_{add_mid,frac_high,dec_mid,shape_chal,eq_mid,all_chal}_p{1,2}.png`, `pdf_drill_dec_high_en_p{1,2}.png`, `pdf_download_result_wrong_p{1,2}.png`, `pdf_regen_wrong_after_reload_p{1,2}.png`.
- 원본 PDF 표본(`pdf_outputs/`): `download_result_drill.pdf`, `download_result_wrong.pdf`, `download_home_drill.pdf`, `download_home_wrong.pdf`, `regen_wrong_after_reload.pdf`, `drill_add_mid.pdf`, `drill_frac_high.pdf`, `drill_dec_mid.pdf`, `drill_shape_chal.pdf`, `drill_eq_mid.pdf`, `drill_all_chal.pdf`, `drill_dec_high_en.pdf`, `live_drill_add_mid.pdf`.

## 4. v45 기능 무결성

3D 바닥 반사 거울상(쇼룸 360° 4방향·차종 4종 캡처), 14종×4단계 문제·해설, 도전 코드 336/336 + 옛 v44 144/144 호환, 콤보/보너스·차선·시점·일시정지·오답 2초 잠금·결과/복습/기록/순위표·가로 화면·SW 프리캐시 29개·오프라인까지 회귀 52/52 유지. `index.html` 외 다른 앱 폴더(`elementary/`, `middle-korean/`, `cat-chess/`, `hanja-chinese/` 등)는 손대지 않았다(커밋 `442bda2` 변경 파일 3개).

## 5. 파일

- 패치·구성: `patch_v46.py`, `mis_v46.js`, `wsp_v46.js`, `patch_tester_v46.py`, `fix_tester_v46.py`, `sync_mini_v46.py`
- 검증: `verify_v46_regress.py`, `verify_v46_regress_efg.py`, `verify_matrix_v46.py`, `verify_v46_new.py`, `verify_v46_de.py`, `probe_live_v46.py`, `probe_tester_mini_v46.py`, `probe_ui_v46.py`, `probe_v46.py`, `probe_offline_v46.py`, `poll_live_v46.py`
- 결과: `verify_v46_regress_results.json`(52), `verify_v46_new_all_results.json`(51), `verify_matrix_v46_1_results.json`(10), `verify_matrix_v46_2_results.json`(11), `tester_mini_v46_results.json`, `verify_live_v46_results.json`

## 6. 남은 확인 사항(미검증·참고)

- 실제 Android Chrome/Pickle 앱 WebView에서의 **다운로드함 저장·공유 시트 표시**와 종이 인쇄 품질은 헤드리스 Chromium 기준 검증(다운로드 이벤트·share 폴백 목)이며 실기기 눈 확인은 하지 않았다.
- PDF는 캔버스 JPEG 이미지 기반(1654×2339, 200dpi)이라 어떤 뷰어에서도 한글·분수가 그대로 보이지만 **텍스트 선택·검색은 되지 않는다**(폰트 임베딩 대신 선명도·호환 우선).
- 공유 호스트의 프로세스 한도로 Playwright 브라우저가 간헐적으로 종료되어 회귀 스위트를 두 부분으로 나눠 실행·병합했다(각 부분 전 항목 PASS, 실패 0).
