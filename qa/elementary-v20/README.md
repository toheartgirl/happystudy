# 초등 공부방 v20 — 구몬식 A4 PDF 학습지(드릴·오답 복습지) + 오개념 저격 + 패밀리 앱 연결 칩 (2026-12-21)

사용자 확정 지시에 따라 초등 공부방을 v19에서 **v20**으로 올렸다.
① **구몬식 1일 1장 드릴 PDF**(수학 71단원 × 20·30문제, 매번 새 숫자)와 **오답 집중 복습지 PDF**를 순수 JS 벡터 PDF로 앱 안에서 직접 만든다(외부 CDN·서버 전송 0, `window.print()` 미사용).
② 수학 오답 시 **🎯 이 답을 고른 이유** — 아이가 고른 오답 보기·입력값이 어떤 흔한 실수인지 1:1로 짚어 주고, **🎬 이 원리 개념 그림 다시 보기**로 해당 개념 애니메이션의 진단 단계로 바로 점프한다(돌아오면 채점·진단 그대로 복원, 중복 기록 0).
③ 국어·사회·역사·한자·수학 단원과 개념 카드·지문 화면에 **패밀리 앱 연결 칩**(한자 아지트 · 역사 아지트 · 중학·고1 국어 · 매쓰 드릴 레이싱 100 · 한글 맞춤법·받아쓰기)을 보강했다. 칩은 모두 기존 **부모님 확인 게이트**를 거치고 `from=study` 링크로 이어진다. 저장소 키는 `el:v2:`만 쓰고 다른 앱 키는 건드리지 않는다.
④ **가족끼리 공부대결 기능은 넣지 않았다**(본문에 '공부대결'·'가족 대결' 없음 — G8 검사).
`verify20.py` **33/33 PASS**, 콘솔 오류 0.

## 숫자 (전 → 후)
- 수학 드릴 생성기 **71단원** (초2 12단원 · 초1 11단원 · 초3~6 각 12단원) × 20문제 / 30문제 — 단원마다 전용 템플릿(세로셈 `v` · 가로셈/빈칸/분수·소수 `h` · 글 문제·객관식 `t`), 매번 새 숫자로 생성
- 전수 조판 **168회** = 71×2(20·30) + 12학기 종합(24) + 오답 복습지(20·30) — 글자 누락 0 · 행 넘침 0 · 모두 2쪽 · `%PDF-1.4` · 341~451KB
- PDF 글꼴: Pretendard 가변 글꼴에서 wght 500(R)·800(B) 인스턴스 서브셋 **1,419자(한글 1,204)** → TTF를 zlib(FlateDecode)로 압축해 Type0/CIDFontType2/FontFile2 + ToUnicode로 삽입 (글자 복사·검색 가능, 확대해도 선명)
- 미니앱·PWA 빌드: **8,185,477B**(PWA) / **8,184,640B**(미니앱) — v19 7,581,149B + PDF 엔진·글꼴 데이터 약 0.6MB
- v19 데이터 회귀 그대로: 개념 카드 187단원 1,157단계 · x19 270단계 · 수학 71단원 891단계 · 문제은행 10,187문항 · 읽기 지문 86편 · 과학 37장면

## v20 신규 파일 (`work/elementary-study/src/`)
- `x20-pdf.js` — 순수 JS A4 벡터 PDF 엔진 `X20PDF`: A4(595.28×841.89pt) 새 문서·페이지, 사각형/선/원, 한글 CID 텍스트(`text`·`wrap`·`rich` — `{n/d}` 분수 토큰은 위아래 분수로 조판), `vertical`(세로셈: 자리 맞춤·소수점 정렬·답 칸), `doc.finish()`로 Catalog/Pages/Font(Type0·CIDFontType2·FontFile2·ToUnicode)/콘텐츠 스트림/xref/trailer 바이트 조립. `download(bytes, filename)`은 `navigator.canShare({files})`면 `navigator.share`로, 아니면 `<a download>`+Blob URL로 저장. 이모지·장식 기호는 조용히 빼고(누락 0), `㎠→cm²` 등 기호 대체표 처리. `usedList()`/`missingList()` 계측.
- `x20-fontdata.js` — 위 PDF 글꼴 데이터(`var X20FONT = {R,B}`: zlib TTF base64 + 글자→gid·폭 표 + 메트릭). `gen_pdf_font.py`가 생성.
- `x20-drill.js` — 71단원 드릴 생성기 `X20DRILL`: `sheet(unitId, n, {sem})`, `mixedSheet(grade, sem, n)`(학기 종합), `wrongSheet(wrongList, n)`(오답 → 복습지: 오답 스냅샷을 세로셈/분수/객관식으로 복원하고 부족분은 같은 단원 새 문제로 채움). 오답 노트 스냅샷 `wrongToItem`은 지문(passage) 문제를 제외.
- `x20-sheet.js` — 구몬식 조판 `X20SHEET.build(spec)`: 1쪽 상단 라벨·제목·학년/학기, **이름 · 날짜 · 목표 시간(분) · 걸린 시간(분) · 맞힌 개수(/ 20 또는 / 30문제)** 기입 칸, 2단 문제 그리드(20문제 → 10행, 30문제 → 15행, 글자 크기 자동 맞춤), 2쪽~ **정답지 · 1:1 채점용** + 번호별 정답(분수·세로셈 포함)과 한 줄 핵심 해설(2줄 넘침은 다음 열/쪽으로 자동 흐름), 꼬리말 `쪽수 / 전체`. 파일명 `초등공부방_1일1장드릴_초3-2학기_곱셈_20261221.pdf` / `초등공부방_오답집중복습지_20261221.pdf`.
- `x20-mis.js` — 오개념 저격 `X20MIS.diagnose(src, pickedText, answerText)` + `stepFor(unitId, kws, fallback)`: 유리수 식 파서(+ − × ÷ 괄호, 앞에서부터/괄호 무시 계산 비교)로 ① 받아올림·받아내림 누락, 자릿수 착각 ② 연산 순서(왼쪽부터·괄호 무시) ③ 분모끼리 더하기, 통분 없이 더하기, 약분·대분수, 분수×자연수 분모에 곱, 분수÷분수 뒤집기 누락 ④ 소수점 자리 이동, 같은 자리 착각 ⑤ 시간 60분/100분, 1m=100cm, 1kg=1000g, 1km=1000m, 1L=1000mL ⑥ 삼각형 180°/사각형 360°, 올림·버림·반올림, 이상·이하·초과·미만 경계, 평균 나누기 누락, 약수·최대공약수·최소공배수, 삼각형·사다리꼴 ÷2 누락, 원주↔원의 넓이, 지름↔반지름 ⑦ 분수·소수·자연수 크기 비교 ⑧ 규칙 찾기 ⑨ 값 차이 기반 일반 진단. 단원 개념 단계 텍스트(`t`/`hero`/`lines`/`tip`)에서 진단 키워드가 맞는 단계를 골라 `step`으로 돌려준다.
- `x20-family.js` — 패밀리 연결 칩 `X20FAM.chipsFor/render`: 수학 → **매쓰 드릴 레이싱 100**(학년별 `k`·`lv`·`g`), 초1~2 수학 → **한자 아지트**(`tier=g12|g34|g56`, `subj=math`); 국어 → **한자 아지트**(`subj=korean`) · **한글 맞춤법·받아쓰기**(`tab=dictation&lv=e12|e34|e56&g=`) · 초5~6 → **중학·고1 국어**; 사회 → **역사 아지트** · **한자 아지트**(`subj=social`) · 초5~6 → **중학·고1 국어**; 과학 → **한자 아지트**(`subj=science`); 초1~2 통합 → 받아쓰기·한자. 단원 이름에 맞춰 첫 칩을 바꾼다(맞춤법 단원 → 받아쓰기 먼저 등). 모든 칩은 `<button data-fam-chip data-fam-name data-fam-href>` → 기존 `openGate({name, href})` 부모님 확인 게이트 경유.
- `x20.css` — 드릴 배너, `🖨️ 1장 드릴 PDF` 보조 버튼, 오개념 저격 상자(`.mis-box`·`.mis-btn`), 퀴즈 상단 🖨️ 버튼, 홈 오답 카드의 `🖨️ 오답 복습지 PDF`, 결과 화면 PDF 버튼, 아래에서 올라오는 드릴 선택 시트(`#drillModal`), 패밀리 칩 그리드(.fam-chips), 가로/좁은 화면 대응
- `gen_pdf_font.py` — 글꼴 서브셋 생성기(글자 목록 `v20probe/charset_final.txt` + src 전체 글자)
- `verify20.py` — 정식 검증 · 수정 전 백업 `backup-20261221-v20-pre/`

## 바뀐 파일
- `src/body.html` — `#misBox`(🎯 이 답을 고른 이유 · 🎬 이 원리 개념 그림 다시 보기), `#quizPdfBtn`, 결과 화면 `#resPdfDrill`·`#resPdfWrong`, 홈 `#dpWrongPdf`(`.dp-wrap`), 개념 화면 `#conceptFam`, 드릴 선택 시트 `#drillModal`
- `src/app.js` — `openConcept(unitId, {step, fromMis})`·`renderConceptFam`, `renderQuestion` 답한 상태 복원(`paintAnswered`), `afterAnswer` → `showFeedback`+`computeMis`+`showMis`, `openMisConcept`(🎬 버튼), `makeDrill`·`makeWrongPdf`·`deliverPdf`, `openDrillSheet/closeDrillSheet/runDrillGo`, 단원 카드 `[data-pdf-drill]`·수학 화면 드릴 배너·과목/지문/개념 패밀리 칩, `updateWrongBadge`의 `dpWrongPdf`, `__EL_TEST__`에 X20 모듈 노출
- `build.py` — `x20.css`·`x20-fontdata.js`·`x20-pdf.js`·`x20-drill.js`·`x20-sheet.js`·`x20-mis.js`·`x20-family.js` 연결, description 갱신
- `work/happystudy/elementary/sw.js` — `const CACHE = 'elementary-v20'`

## 검증 (`verify20.py` 33/33 PASS · `verify20-results.json` · `shots/` 24장+PFD 렌더 6장 · 콘솔 오류 0)
- A1~A4 데이터 회귀: 개념 카드 187단원 1,157단계 · x19 270단계 · 문제은행 10,187문항
- B1~B2 12학기 회귀 + 수학 화면 v20: 12학기 모두 드릴 배너 + 단원 수만큼 `[data-pdf-drill]` + 매쓰 드레이싱 칩
- C1~C2 181개 비수학 단원 전수 순회 1,125단계 · D1~D2 x19 270단계 정밀(넘침·겹침 0)
- G10 **전수 PDF 조판 168회**: 71단원×20·30 + 12학기 종합 + 오답 복습지 — 글자 누락 0 · 넘침 0 · 모두 2쪽 · `%PDF-1.4` · 341~451KB
- G1~G2 수학 화면 드릴 배너·단원 버튼 → **UI 클릭 다운로드**(`초등공부방_1일1장드릴_초3-2학기_곱셈_20261221.pdf`, 357KB, 2쪽, A4 595.3×841.9, 이름·날짜·목표 시간·걸린 시간·맞힌 개수 / 20문제, 정답지+한 줄 해설, 20번 문항)
- G3 드릴 선택 시트: 3학년 1학기 = 종합+6단원 옵션, 30문제 → `초등공부방_1일1장드릴_초3-1학기_덧셈과뺄셈_...pdf` 30문제(30. · / 30문제) 2쪽 · 모달 닫힘
- G4 오답 집중 복습지: 홈 오답 카드 `🖨️ 오답 복습지 PDF` → `초등공부방_오답집중복습지_20261221.pdf` 2쪽, 「오답 집중 복습지」·20문제(틀린 5문제 + 비슷한 새 문제 15문제)·정답지
- G5a 오개념 저격(숫자 입력): 🎯 이 답을 고른 이유 + 🎬 이 원리 개념 그림 다시 보기 버튼 · G5b 클릭 → m3-7 개념 애니메이션 4번째 단계(진단 단계)로 점프 · G5c 돌아오면 채점·오개념 상자 그대로 복원, `state.stat.solved` 중복 증가 0
- G6a 객관식 오답 진단 · G6b 대표 오개념 **14/14 정확**(일반 문구 0): 받아올림·받아내림 누락, 연산 순서, 분모끼리 더하기, 분수×분수 분모 더하기, 분수÷분수 뒤집기 누락, 소수점 이동, 4시간→100분 착각, 4m→10cm 착각, 삼각형 ÷2 누락, 평균 합만 구함, 대분수 변환, 약분, 원주↔넓이 · G6c 14종 모두 개념 단계 인덱스 산출 · 정답이면 null
- G7a 학년·과목별 패밀리 칩(모두 from=study·버튼·게이트 경유) · G7b 개념 카드·지문 목록 칩 · G7c 칩 클릭 → 부모님 확인 게이트(곱셈 문제) · 링크 = 칩의 주소 · 닫기
- G8 '공부대결'·'가족 대결' 없음 · localStorage 키 `el:v2:` 격리 유지
- E1 844×390 가로(홈·수학 과목·드릴 시트·개념·오개념 저격 화면) 넘침 0 · E2 390×844 세로 넘침 0
- F1 오프라인: 개념(x19) 렌더 + 오프라인 상태에서 구몬식 드릴 PDF 생성·다운로드 성공
- F2~F5 공개 PWA(`elementary-v20` 캐시·x20 모듈·x19 8모듈 유지·precache index.html) · `__EL_TEST__` 꺼짐 · 리모컨 버튼 0 · 미니앱/PWA 동일 빌드 · 콘솔 오류 0

## 실행
```
cd work/elementary-study
python3 gen_pdf_font.py          # (글자 목록 바뀔 때만) src/x20-fontdata.js 재생성
python3 build.py --write         # dist + work/happystudy/elementary + mini-apps/grade2-study
LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 verify20.py
```

## 산출물
- `verify20.py` · `verify20-results.json` · `shots/` (`v20-math-subject` · `v20-drill-modal` · `v20-mis-number` · `v20-mis-concept-jump` · `v20-quiz-restored` · `v20-mis-choice` · `v20-home-wrong-pdf` · `v20-social-chips` · `v20-family-gate` · `v20-landscape-*` · `v20-offline-concept` · `v20-drill-m3-7-20.pdf`(+`_p1/_p2.png`) · `v20-drill-m3-1-30.pdf`(렌더) · `v20-wrong-review-20.pdf`(렌더) · `v20-offline-drill-m4-3.pdf`(렌더))
- 원본: `work/elementary-study/src/x20-*.js` · `src/x20.css` · `build.py` · `gen_pdf_font.py` · 수정 전 백업 `backup-20261221-v20-pre/`
- 캐시 `elementary-v20` · 라이브 `https://toheartgirl.github.io/happystudy/elementary/` · 피클 미니앱 `caacbb9b-8e39-4f51-ba99-f82308e20eed`(🎒 초등 공부방)
- 배포: 커밋 `da74ee1`(happystudy main · author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`) · 라이브 해시 일치 확인
  - `index.html` sha256 `f6092d07a58ac360485637e18c4ebe007c36aba508608a64ddc88b8d58217119` (8,185,477B) — 라이브 `https://toheartgirl.github.io/happystudy/elementary/index.html` 동일 해시·`X20PDF` 모듈 포함 확인 · `sw.js` sha256 `11be5c4ee1e30fbeb6864417bf6053dac7da72ffca806484ca4a4dcf75206614`(라이브 `elementary-v20`)
  - 미니앱 `caacbb9b-8e39-4f51-ba99-f82308e20eed` `mini-app update` 완료(저장값 14개 유지) · `sha256 837f40c4fc46f256e045861e455c51f58c656d20139a4ddc44f73495a4aa9ddd` (8,184,640B)
