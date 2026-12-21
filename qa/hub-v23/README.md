# 해피스터디 허브 v23 — 카드 6장 최신화 · 허브 SW hub-v23 · 로컬·라이브 통합 헬스체크 (2026-12-22)

## 배포 산출물
| 항목 | 값 |
|---|---|
| 허브 `index.html` | 12,115 B · sha256 `a38e5aae3a5ae5104ba599c82af6ea5285afbb739f5b957bd1be57d387f97693` |
| 허브 `sw.js` | 2,566 B · `CACHE = 'hub-v23'` · sha256 `80b13bcb12aa0343ba55523c5da418d18ad94a86e4e783d41172bb2d68de6bd2` |
| 공개 커밋 (`toheartgirl/happystudy` main) | `f9c65e3dc2811a6b07a9d9c6af6882e5cd3df805` (author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`) — `index.html`·`sw.js` 2파일(+7/−7) |
| 라이브 해시 | https://toheartgirl.github.io/happystudy/index.html `a38e5aae3a5ae510…` 12,115 B = 로컬 · `sw.js` `80b13bcb12aa0343…` 2,566 B = 로컬 |
| 수정 전 백업 | `work/backup/20261222-hub-v23/` (`index.html` sha256 `0dc257e6…` · `sw.js` sha256 `1d5a8d0f…`) |

## 무엇을 바꿨나
1. **허브 카드 6장 최신화** (`index.html`, 디자인·구조·아이콘 그대로, `<em>` 문구만)
   | 앱 | 이전 문구 → 이후 문구(추가분) | 근거(앱 코드·QA 기록 대조) |
   |---|---|---|
   | 고양이 체스 | `… 공부대전) · 친구 대전` → `… 공부대전 · 명국 따라 두기 5선) · 기보(PGN) 복사 · 친구 대전` | v49 `3f5557e`·`qa/chess-v49-20261221/README.md` — `MASTERS` 명국 5선(오페라 게임·스콜라스 함정/방어·레갈·사베드라), 결과 화면 `📋 기보 복사`(PGN). 앱 소스에 `명국 따라 두기`·`기보 복사`·`55스텝`·`전술 퍼즐 200`·`공부대전`·`친구 대전` 존재 확인 |
   | 중학 국어 | `… 실전 모의고사 45문항·80분` → `… · 갈래별 약점 집중 복습 · 개념 카드·용어 바로 연결 · A4 오답·핵심 개념 복습지 PDF` | v32 `c51ec33`·`qa/mk-v32-20261221/README.md` — 갈래 5묶음(문학 238·독해 241·문법 285·어휘 94·관용표현 192 = 1,050), `#weakWrap` 갈래별 약점 복습, `CARD_RULES`(46장)→개념 카드 시트·112개 용어 시트, 순수 JS A4 오답·핵심 개념 복습지 PDF. 기존 수치 1,050문항·46장·112개·관용 표현 50문항·45문항·80분 앱 소스에서 그대로 확인 |
   | 한자 아지트 | `… 약점 한자 집중 복습` → `… · 급수별 정복률 보드 · A4 한자 쓰기·복습지 PDF` | v36 `b45fc08`·`qa/hanja-v36/README.md` — `APP_VERSION v36`, `#page-board` 급수 정복률 보드(8~3급 1,800자), `hpBuildPages`/`hpAssemblePdf` A4 한자 쓰기·복습지 PDF. 1,800자·1,000단어·608·100선·900·54쌍 앱 소스에서 그대로 확인 |
   | Math Drill Racing 100 | `… 약점 리매치 20게이트 · 구몬식 A4 학습지 PDF` → `… · 단원별 약점 누적 보드 · 자유연습(FREE ∞) · 구몬식 A4 학습지 PDF` | v48 `27a989e`·`qa/math-v48-20261221/summary_v48.md` — `race.unitStats`·`#unitBoard` 14개 단원 약점 보드, `COURSES` 4번째 `free`(자유연습 ∞·LAP·즉시 오개념 진단). `KINDS` 14종·4단계·20게이트·오개념·A4 학습지 문구 유지 |
   | 역사 아지트 | `… 시대별 정복률 보드 · A4 요약 PDF` → `… · 연표↔도감·퀴즈 연결 · A4 요약 PDF` | v1.5 `7ad8cb0`(허브 카드에 `시대별 정복률 보드`는 이미 반영) · 앱 manifest·meta `연표↔도감·퀴즈 연결`, 소스 `돌아오기`(시트 돌아가기 스택·역방향 관련 사건). 64+56·396·178·4편 그대로 |
   | 초등 공부방 | `… 187단원 개념 그림 카드 … 약점 복습 · A4 학습지 PDF` → `… 학년·학기·과목별 정복률 보드(252단원) · 187단원 개념 그림 카드 … 약점 복습 · 구몬식 1일 1장 드릴·오답 복습지 A4 PDF` | v22 `6e428b5`·`qa/elementary-v22/README.md` — 전 학년 252단원(수학 71+비수학 181) 정복률 보드, `X20DRILL.unitSheet` 비수학 181단원 1일 1장 드릴 PDF, 오답→개념·PDF 연결. 187단원·71단원·37장면·86편·1만 문항 그대로 |
2. **변경 없음 확인(이미 최신)** — Cat Hangul v11 카드(정복률 보드 206항목·발음 힌트, `1037ab9`·`112eab1`)와 한글 맞춤법·받아쓰기 v15b 카드(23종 글씨체·12칸 깍뚜기노트·A4 교정 연습장, `83ac02e`)는 앱 소스·매니페스트와 일치해 문구를 그대로 두었습니다. v15b(`b248e36`)는 동동 라이트 ‘룬’ 글리프 합성만으로 카드 변경 사항 없음.
3. **허브 SW `hub-v22 → hub-v23`** (`sw.js`) — `CACHE = 'hub-v23'` 한 줄만 변경. 프리캐시 목록(`BASE`, `BASE+'index.html'`)과 `HUB_VER = /^hub-v\d+$/` 옛 허브 캐시 정리 규칙(새 캐시를 먼저 채운 뒤에만 삭제)은 그대로.
4. 건드리지 않은 것: 디자인·아이콘·새 기능·앱 파일·매니페스트, 작업 중인 미추적 폴더 `haru-block/`, 기존 QA 변경분. 이번 커밋에는 `index.html`·`sw.js`만 넣었습니다.

## 코드 대조 표 (로컬 = 라이브 해시, 2026-12-22)
| 앱 | 버전 / SW 캐시 | 라이브 index.html sha256 | 카드 수치 근거 |
|---|---|---|---|
| Cat Hangul | v11 · `cat-hangul-v11` | `b35fb6c37b8f9997…` 337,339 B | meta version v11 · 자모 40·단어 175·문장 48·받아쓰기 10·이야기 5편·퀴즈 4단계·보드 206항목 |
| 한글 맞춤법·받아쓰기 | v15b · `korean-spelling-v15b` | `fafdb54100d792e0…` 295,968 B | manifest·QA `allitems` 304·140·64 · 23종 글씨체 |
| 고양이 체스 | v49 · `cat-chess-v49` | `85327f29632a69d7…` 771,136 B | `qa/chess-v49-20261221/README.md` · 소스 `명국 따라 두기`·`기보 복사` |
| 중학 국어 | v32 · `middle-korean-v32` | `bc4bbca9eb6dbee8…` 1,727,618 B | title `1050문항 · 용어 112개 · 개념 카드 46장` · v32 README |
| 한자 아지트 | v36 · `hanja-chinese-v36` | `776ac2ac48e3ca0f…` 682,270 B | `APP_VERSION v36` · v36 README |
| Math Drill Racing 100 | v48 · `math-racing-v48` | `9ed9482c93c0f693…` 887,755 B | `summary_v48.md` · 소스 `#unitBoard`·`course_free` |
| 역사 아지트 | v1.5 · `history-v6` | `c768d664bd5385a5…` 222,061 B | meta·manifest `연표↔도감·퀴즈 연결` |
| 초등 공부방 | v22 · `elementary-v22` | `598e348ef95a0df9…` 8,297,966 B | meta `초등 공부방 v22 — 252단원 …` · v22 README |

8개 앱의 `index.html`·`sw.js`·`manifest.webmanifest` **24파일 모두 로컬 = 라이브 sha256 일치**(라이브 `L5` 24/24 PASS). 허브는 `index.html`·`sw.js` 2파일 일치.

## 검증 결과 (Playwright Chromium 159.0.8154.6 · `LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu`)
- **로컬 `verify_hub_v23.py`: 75 / 75 PASS** (`results-hub-v23.json`, `local_run.log`) — 127.0.0.1:8796에서 `/workspace/work` 서빙
  - 정적 S1~S12(41건): 허브 카드 8장·`CACHE='hub-v23'`·`HUB_VER` 정리 규칙·링크 순서·앱 파일(매니페스트 포함) 존재·tester/privacy 존재·8장 카드 문구 전수 일치·허브 🧪 0·앱 SW 캐시 8종(`cat-hangul-v11` … `elementary-v22`)·앱 매니페스트 id/scope 8개·id 고유·허브 메타 설명 8개 앱.
  - 허브 390×844: 카드 8장·문구 일치·가로 넘침 0(`sw=iw=390`)·카드 박스 뷰포트 안·SW 등록/활성·`caches.keys()=['hub-v23']`에 최신 index.html(10,312자)·오프라인 reload 최신 문구·콘솔/페이지 오류 0.
  - 허브 1280×800: 카드 8장·가로 넘침 0(`sw=iw=1280`)·`.wrap` 폭 560px·왼쪽 360px 중앙 정렬·카드 8장 모두 560px 안·콘솔/페이지 오류 0.
  - 업그레이드 시나리오: `hub-v22`(옛 카드)·`hub-v21`·`cat-chess-v5`·`cat-chess-v49` 캐시를 심은 기기 → 허브 열면 `hub-v21`·`hub-v22`·`cat-chess-v5` 삭제, `hub-v23` 유지, `cat-chess-v49` 보존, 오프라인 reload 최신 문구, 콘솔/페이지 오류 0.
  - 앱 진입 8종 × 390×844 / 1280×800 = 16회: 제목 일치·가로 넘침 0·본문 렌더·콘솔/페이지 오류 0. SW 등록: 6종(cat-hangul·cat-chess·middle-korean·hanja-chinese·math-racing·history)은 로컬 http에서도 등록 확인, korean-spelling·elementary는 소스의 `location.protocol === 'https:'` 가드(로컬 http에서는 설계상 미등록 → 라이브 https에서 등록 확인).
  - 보조: `math-racing/tester.html`·`privacy.html` 로드·넘침 0·오류 0, `grade2-math/`·`grade2-study/` → `elementary/` 이동·오류 0.
- **라이브 `live_check.py`: 56 / 56 PASS** (`results-live-hub-v23.json`, `live_run.log`)
  - L1~L5(28건): 공개 Pages 허브 index/sw 해시 = 로컬, 6장 최신 문구, 🧪 0, 8개 앱 × (index·sw·manifest) 24파일 해시 = 로컬.
  - L6~L13: 라이브 허브 390×844 카드 8장·문구 일치·넘침 0·SW `hub-v23` 캐시 최신·컨트롤러·오프라인 reload·콘솔/페이지 오류 0, 1280×800 카드 8장·넘침 0·중앙 560px·오류 0.
  - L14(8건): 라이브 앱 8종 390×844 — 제목·가로 넘침 0·**SW 등록·각 앱 캐시 키**(`cat-hangul-v11`, `korean-spelling-v15b`, `cat-chess-v49`, `middle-korean-v32`, `hanja-chinese-v36`, `math-racing-v48`, `history-v6`, `elementary-v22`)·콘솔/페이지 오류 0.
  - L15(8건): 라이브 앱 8종 1280×800 — 제목·가로 넘침 0·콘솔/페이지 오류 0.
  - L16(4건): 라이브 `tester.html`·`privacy.html` 로드, `grade2-math/`·`grade2-study/` → `elementary/` 이동, 오류 0.
- **스크린샷 육안 확인(`read_file`)** — `shots/` 44장.
  - 허브: `hub-390x844.png`, `hub-390x844-offline.png`, `hub-1280x800.png`, `live-hub-390x844.png`, `live-hub-390x844-offline.png`, `live-hub-1280x800.png` — 카드 8장이 깨짐·가림 없이 줄바꿈되고 배지·푸터 정상, PC는 560px 중앙 정렬.
  - 앱: `app-<앱>-390x844.png`·`app-<앱>-1280x800.png`, `live-app-<앱>-390x844.png`·`-1280x800.png` (8종 × 로컬/라이브). 눈으로 확인한 대표: `app-elementary-390x844.png`(첫 화면·시작하기 버튼), `app-cat-chess-390x844.png`(CAT CHESS 타이틀), `app-middle-korean-390x844.png`(1050문항 타이틀), `app-hanja-chinese-390x844.png`(한자·사자성어·중국어 타이틀).
  - 보조: `page-math-racing-tester.html.png`, `page-privacy.html.png`, `live-page-*.png`.

## 참고
- 두 스크립트 모두 `/workspace/work`를 루트로 로컬 서버(8796)를 띄우고 `/happystudy/`를 검증합니다.
- 실행 중 다른 슬롯 작업과 메모리를 다투면 Chromium이 드물게 `Target crashed`로 죽었습니다. `live_check.py`에 브라우저 재기동·페이지 재시도(`BrowserHolder`)만 넣어 우회했고, 앱/허브 코드 문제는 아니었습니다(재시도 0회로 최종 실행 56/56 PASS).
- `verify_hub_v23.py`의 로컬 서버는 고정 스레드 풀(24)로 바꿔 스레드 고갈(`can't start new thread`)을 없앴습니다.
