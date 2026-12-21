# 중학 국어 v31 — 이슈 #6 Codex v30 재검수 R30-01·02·03(관용 표현 3문항) 수정

- 대상: `middle-korean/index.html` (v31, 1,667,398 B, SHA-256 `ae01926b527a4af9711eef54d59466ca48b72e51f916094fc579b028329c0ae0`), `middle-korean/sw.js` (`middle-korean-v31`, 4,537 B, SHA-256 `61556fae1323e480b34354dc79f748c864ae51a457478b58b3882faa137bfe51`)
- 이전: v30 (`9bc10d6^` = `1cb375e` 시점, index `7e03883e…` 1,666,631 B, sw `4ce5557e…` `middle-korean-v30`). 백업: `work/backup/20261221-middle-korean-v31/` (v30 index·sw·manifest·webp·icons + `mini-app/` 현재 미니앱 사본)
- 공개 배포: https://toheartgirl.github.io/happystudy/middle-korean/ — 공개 커밋 `9bc10d6`(이 커밋: `middle-korean/index.html`·`middle-korean/sw.js`·`qa/mk-v31-20261221/`만 변경), author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`
- QA 커밋 `7950bf4` (QA 라이브 결과·README·미니앱 동기화 기록)

## 수정 내용 (R30-01·02·03)

### R30-01 P2 · `iv10` — '손이 맵다' 오개념
- 발문: `동생은 <span class="ul">손이 매워</span> 형의 물건을 자주 가져갔다.` → `동생은 <span class="ul">손이 거칠어</span> 형의 물건을 자주 가져갔다.`
- 보기 재대조(표준국어대사전): ① 손이 차가워… ② **손버릇이 좋지 않아 남의 물건을 잘 가져갔다(정답 유지, ②)** ③ 손이 커서… ④ 손이 아파…
  - `손(이) 거칠다` = 도둑질 같은 나쁜 손버릇이 있다(또는 일을 하는 솜씨가 세밀하지 못하다). `손(이) 맵다` = 손으로 슬쩍 때려도 몹시 아프다 / 일하는 것이 빈틈없고 매우 야무지다 / 가축·날짐승·식물을 거둔 결과가 좋지 않은 경우를 미신적으로 이르는 말.
- `why`: 「'손이 거칠다'는 도둑질 같은 나쁜 손버릇이 있다는 뜻의 관용구다. 형의 물건을 자주 가져갔다는 문맥이 그 뜻을 보여 준다. '손이 맵다'는 손으로 때리면 몹시 아프거나 일하는 것이 빈틈없이 야무지다는 뜻으로 서로 다르다.」
- `note`: 「①은 손의 온도, ③은 손의 크기, ④는 손의 부상에 관한 해석으로 모두 이 관용구와 다르다. 남의 물건을 슬쩍 가지는 버릇은 '손이 맵다'가 아니라 '손이 거칠다'다.」

### R30-02 P2 · `iv39` — '목메어'도 바른 활용
- 보기 ① `그 소식에 목메어 말을 잇지 못했다` → `그 소식에 목이 메였다 말을 잇지 못했다`
  - 표준국어대사전 `목메다`(동사) = 기쁨이나 설움 따위의 감정이 북받쳐 솟아올라 그 기운이 목에 엉기어 막히다 → `목메어`는 바른 활용(정답 ②와 복수 정답). `목이 메다`도 같은 뜻으로 쓰이는 바른 표현. `메다`의 과거형은 `메었다(멨다)`이며 `메였다`가 잘못된 활용(국립국어원·중앙일보 우리말 바루기).
- 정답 ② 유지(`그 소식에 목이 메어 말을 잇지 못했다`), ③ 목이 매어(매다=묶다), ④ 목을 메어(조사 을 오류) 유지.
- `why`: 「'목이 메다'와 '목메다'가 모두 바른 표현이다. '메다'는 감정이 북받쳐 목구멍이 막힌 듯 답답해지는 뜻이고, '매다'는 끈을 묶는다는 뜻이다. '메다'의 과거형은 '메었다(멨다)'다.」
- `note`: 「①은 '메다'를 '메이다'처럼 활용한 잘못으로 '메었다'로 써야 하고, ③은 '매어'를 써서 뜻이 달라졌으며, ④는 조사 '이' 대신 '을'을 쓴 잘못이다.」

### R30-03 P2 후보 · `iv38` — '귀 기울였다'는 사전 허용 형태
- 표준국어대사전 관용구 `귀(를) 기울이다` = 남의 이야기나 의견에 관심을 가지고 주의를 모으다 → 조사 `를` 생략형 `귀 기울이다`도 바른 표현이므로 ③으로 오답 처리 불가.
- 보기 ③ `그의 말에 귀 기울였다` → `그의 말에 귀를 기울었다` (자동사 `기울다`의 활용형 `기울었다`를 목적어 `귀를`과 쓴 잘못. `기울이다`의 과거형은 `기울였다`.) — 정답 ① 유지.
- `why`: 「'귀를 기울이다'가 바른 관용구다. 사전에는 '귀(를) 기울이다'로 올라 있어 조사 '를'을 생략한 '귀 기울이다'도 바르다. '기울이다'의 어간 '기울이-'에 '-었-'이 붙어 '기울였다'가 된다.」
- `note`: 「② '기울히였다'는 잘못된 활용이고, ③은 자동사 '기울다'의 활용형 '기울었다'를 써서 '귀를 기울이다'가 되지 않으며, ④는 '기울게 했다'가 되어 '귀를 기울이다'의 뜻이 되지 않는다.」

### iv01~iv50 빠른 대조에서 함께 고친 사전 불일치
- `v191` note: 「④ '손이 맵다'는 손버릇이 좋지 않음을 뜻한다.」 → 「④ '손이 맵다'는 손으로 때리면 몹시 아프거나 일하는 것이 빈틈없이 야무지다는 뜻이다.」 (오답 보기 설명 오류)
- `iv40` why: `졸이다` 뜻풀이 「애가 타서 마음을 설레게 한다」 → 「속을 태우다시피 초조해하다」(표준국어대사전 `졸이다`②) — 확인문제 s46 check.why도 같게 수정
- `iv48`: 발문 `손에 꼽을` → `손꼽을`(표준어 `손꼽다`: 많은 가운데 다섯 손가락 안에 들 만큼 뛰어나거나 그 수가 적다). `손에 꼽다`는 사전 관용구가 아님 — why/note도 `손꼽다` 기준으로 수정
- STUDY `s43`(관용구 40선, 40행 유지): `손이 맵다 | 손버릇이 좋지 않다` → `때리는 힘이 세거나 일이 빈틈없이 야무지다` / `귀가 무겁다` → `입이 무겁다`(표준 관용구) / `손에 꼽다` → `손꼽다`
- STUDY `s46`(자주 틀리기 쉬운 관용 표현과 표기):
  - `귀를 기울이다 | 귀 기울이다 / 기울히였다 | ‘귀를’ 조사와 ‘기울이-’ 활용` → `귀를 기울이다 | 귀를 기울히였다 / 귀를 기울었다 | ‘귀(를) 기울이다’ 조사 생략 가능, ‘기울이-’ 활용`
  - `목이 메다 | 목메다 / 목이 매다 | ‘메다’는 막힘, ‘매다’는 묶음` → `목이 메다 | 목이 매다 / 목을 메다 | ‘메다’는 막힘(‘목메다’도 같은 말), ‘매다’는 묶음`
  - eg: 「‘그의 말에 귀를 기울였다’가 바른 표현이고, ‘귀 기울였다’는 조사가 빠진 잘못입니다.」 → 「‘귀를 기울였다’와 ‘귀 기울였다’는 모두 바른 표현이고, ‘귀를 기울히였다’가 잘못된 활용입니다.」

### 변경 범위
- 데이터는 v30과 같은 오버레이 리터럴(`MK30_Q`·`MK30_VG`·`MK30_STUDY`)만 수정. 문항·보기·해설 문자열 외 HTML/CSS/JS 로직·다른 1,000문항·GLOSSARY·further·정적 문구는 byte 단위로 동일(빌드 스크립트에서 리터럴 밖 동일성 확인).
- v30에서 v31로 바뀐 리터럴 항목: `MK30_Q` v191(note) · `MK30_VG` iv10·iv38·iv39·iv40(why)·iv48 · `MK30_STUDY` s43(body)·s46(body·eg·check.why). 정답 위치(`a`) 변경 0.
- `sw.js`: `const CACHE = 'middle-korean-v31'`, 헤더 주석 v31 외 동일.

## 검증

환경: Playwright(headless Chromium), `LD_LIBRARY_PATH=/workspace/work/qa-browser-libs/root/usr/lib/x86_64-linux-gnu`. 로컬 서버 `/workspace/work` 루트 127.0.0.1:8892.

### 로컬 **673/673 PASS** (+ 미니앱 8/8)
| 스위트 | 검사 수 | 결과 파일 | 내용 |
|---|---:|---|---|
| `test_v31_fix.py` (신규) | 73 | `results-local-v31fix.json` | data 25: iv10·iv38·iv39 수정 데이터·v191·iv40·iv48·iv01~50 품질 규칙·s43·s46·용어 112·공개본 🧪 0건 / flow 48: iv10·iv38·iv39 각각 실제 화면 풀이 → 오답 선택 → 오답 판정·정답 위치·해설 일치·오답 노트 등록 → 나가기·재접속 → 오답 배지 1 → 오답 복습 화면에 수정된 발문·보기 → 정답 선택 → 정답 판정·수정 해설 → 결과 1/1 → 오답 해제·배지 0 |
| `test_v31_content.py` (v30 콘텐츠 회귀) | 69 | `results-local-v31content.json` | data 36 · hub 16 · flow 9 · landscape 3 · offline 5 — 1,050문항·영어 112 용어·카드 46 등 v30 콘텐츠 기준 유지 |
| `test_v31_regress.py` (v30 회귀) | 219 | `results-local-v31regress.json` | MK-01~04·R26-01~03·MK-06/07/09·REGRESS·OFFLINE(v31 캐시, v30 제거) |
| `test_v31_r27.py` (R27·MK 회귀) | 174 | `results-local-v31r27.json` | R27-01~04 · MK-05/08/10 |
| `test_v31_new.py` (R28 회귀) | 138 | `results-local-v31new.json` | R28-01/03 19 · R28-02 10 · R28-05/06(quota) 88 · R28-06 부분 복구 5 · R28-04 격리 503 업데이트 12 · 가로 568×320 4 |
| `test_v31_miniapp.py` (신규) | 8 | `results-local-v31miniapp.json` | 미니앱 풀백 HTML 해시 일치·🧪 core/adapter·표식 주입 시 🧪 1개·동작 5개·v31 데이터 로드·표식 없음(file://) 시 0개 |

### 라이브 **673/673 PASS** (`MK_URL=https://toheartgirl.github.io/happystudy/middle-korean/`)
| 스위트 | 검사 수 | 결과 파일 |
|---|---:|---|
| `test_v31_fix.py` | 73 | `results-live-v31fix.json` |
| `test_v31_content.py` | 69 | `results-live-v31content.json` |
| `test_v31_regress.py` | 219 | `results-live-v31regress.json` |
| `test_v31_r27.py` (그룹 분할 r2701~2703 95 + r2704·MK 79) | 174 | `results-live-v31r27.json` (원본 `-a/-b.json`) |
| `test_v31_new.py` (r2801·r2802 29 + quota 88 + partial 5 + r2804 12 + landscape 4) | 138 | `results-live-v31new.json` (원본 `-a`, `-quota-*`, `-partial`, `-r2804`, `-landscape.json`) |

- 라이브 해시: index `ae01926b…` 1,667,398 B · sw `61556fae…` 4,537 B — 로컬과 일치(배포 전환 중 v30 해시가 9회 관측된 뒤 10회차에 v31 확인).
- 라이브 검증에서 `public: 공개본 HTML·화면에 테스트 리모컨(🧪) 0건` 통과 — 공개 HTML에 `hj-test-remote`·`__hjTestRemote`·`hjTest` 0건.
- 이 실행 환경에서 라이브 다운로드가 느려 한 프로세스 300초 제한 안에 끝나도록 라이브 r27/new 는 그룹을 나눠 실행하고 결과 JSON을 합쳤다(로컬·라이브 모두 브라우저가 간헐 `Target crashed`로 끊기면 해당 경우만 한 번 더 실행 — 로직 실패가 아니라 실행 환경 흔들림이며 최종 결과 JSON은 전부 PASS만 포함). 실패·중단 로그는 정리하고 성공 결과만 남겼다.
- 콘솔 오류·페이지 예외 0건(헤드리스 AudioContext 메시지 제외).

### 스크린샷 (`shots/v31-*.png`)
- `v31-iv10-prompt.png` · `v31-iv10-wrong-feedback.png` · `v31-iv10-review-prompt.png` · `v31-iv10-review-correct.png`
- `v31-iv38-prompt.png` · `v31-iv38-wrong-feedback.png` · `v31-iv38-review-prompt.png` · `v31-iv38-review-correct.png`
- `v31-iv39-prompt.png` · `v31-iv39-wrong-feedback.png` · `v31-iv39-review-prompt.png` · `v31-iv39-review-correct.png`
- `v31-home-390.png` · `v31-miniapp-pickle-390.png` · `landscape-568x320-v31.png` + 기존 회귀 96장

## 피클 미니앱 동기화 (`c2d10684-33c0-4ae8-9370-5db1a95b01b6`)
- `mini-app update` → source_path `work/backup/20261221-mk-v31-miniapp/miniapp-index.html`, 파일 `munji-library.webp`·`sw.js` 동봉, 6 saved values 보존(업데이트 전후 6개 키 값 동일 확인, 개인 저장값 원문은 공개 저장소에 넣지 않고 로컬 `work/backup/20261221-mk-v31-miniapp/`에만 보관).
- 빌드: `build_v31_miniapp.py` — 공개 v31 index + 🧪 core(`work/backup/20261221-mk-v30-pre/remote-core-block.txt`) + adapter(`work/tmp/remote_adapter.txt`) — v30 미니앱 재구성 방식과 byte 단위 일치 검증.
- 풀백 `mini-pulled-v31.html` SHA-256 `b3b5ddd311f37701946668658fef63ea9bd26e4fc6f9a95024faa73785a26715` (1,678,543 B) = 빌드본과 일치.
- `test_v31_miniapp.py` 8/8: 🧪 표식 주입 시 리모컨 on·버튼 1개·동작 5개·v31 문항 로드, 표식 없음(file://) 시 off·0개·오류 0.

## 파일
- 스크립트: `build_v31.py`, `build_v31_miniapp.py`, `test_v31_fix.py`, `test_v31_content.py`, `test_v31_regress.py`, `test_v31_r27.py`, `test_v31_new.py`, `run_quota_chunk.py`, `test_v31_miniapp.py`, `browser_helper.py`, `full_v29.json`
- 결과: `results-local-v31*.json` 6개 · `results-live-v31*.json` 5개(분할 원본 포함) · `*-live.log` · `*.log`
- 미니앱 증거: `mini-pulled-v31.html` (개인 저장값 원문 파일은 공개 저장소 제외 — 로컬 `work/backup/20261221-mk-v31-miniapp/` 보관)
- 스크린샷: `shots/` 110장

## 이슈 보고
- https://github.com/toheartgirl/happystudy-dev/issues/6#issuecomment-7910767195

## 미검증 범위
- 실물 모바일 기기(iOS/Safari 포함) 렌더·스크롤, 80분 실시간 대기, 실제 저장소 용량 압박의 자연 발생은 미검증(헤드리스 Chromium 390×844·844×390·568×320, 가상 시계·임시 할당량 키 사용).
- 관용 표현 50문항·기존 1,000문항 전체의 교과·사전 감수는 이번에 지적된 3문항 + 사전 대조에서 발견한 항목만 수행(나머지는 v30 작성 기준 유지).
