# 해피스터디 허브 v19 — 한자 아지트 v35 카드 최신화 + 허브 SW 캐시 정리 검증 (2026-12-21)

## 배포 산출물
| 항목 | 값 |
|---|---|
| 허브 `index.html` | 11,351 B · sha256 `1234463b56507d7c9b23b213bcbb07893e69eff10108864f0b3448f64af902c8` |
| 허브 `sw.js` | 2,566 B · `CACHE = 'hub-v19'` · sha256 `d7839c60abe2b2dd430d25510339d6f08153c54fadf4d34099b232961edffdad` |
| 공개 커밋 (`toheartgirl/happystudy` main) | `0c9a8d4f49fb42a5e7f9c886a2fa6bd33d960ccb` (author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`) |
| 라이브 해시 | https://toheartgirl.github.io/happystudy/index.html `1234463b56507d7c…` 11,351 B = 로컬 · `sw.js` `d7839c60abe2b2dd…` 2,566 B = 로컬 |
| 수정 전 백업 | `work/backup/20261221-hub-v19/` (`index.html`, `sw.js`) |

## 무엇을 바꿨나
1. **한자 아지트 카드 문구 v35 최신화** (`index.html`, 디자인·구조 그대로)
   - 이전: `한자 1,800자(8~3급) · HSK 3.0 1,000단어 · 교과 어휘 608 · 사자성어 100선`
   - 이후: `한자 1,800자(8~3급) · HSK 3.0 1,000단어 · 교과 어휘 608 · 사자성어 100선(유의·반대말) · 활용 어휘 900개 · 혼동 한자 54쌍 비교 연계 · 약점 한자 집중 복습`
   - 근거(v35 콘텐츠·QA 기록 = `qa/hanja-v35/README.md`, `work/hanja-v35-qa/issue3-comment-v35.md`): 한자 1,800자(8~3급)·HSK 3.0 1,000단어·교과서 한자어휘 608개·사자성어 100선·활용 어휘 900개(v33, v35에서 134항목 보강)·쌍둥이(혼동) 한자 54쌍(모양 32·소리 22, v33→v35 비교 시트 연계)·사자성어 유의어 66·반대말 13(v35)·약점 집중 복습(v35 신규, `hj.weak.v1`).
2. **허브 SW `hub-v18 → hub-v19`** (`sw.js`)
   - `CACHE = 'hub-v19'`, 프리캐시 목록(`BASE`, `BASE + 'index.html'`)은 그대로.
   - 이전 허브 캐시(`hub-v\d+`, 현재 버전 제외)를 정리하는 `HUB_VER` 규칙을 추가했습니다. 이전에는 `cat-chess-v1~6`만 지워 기기의 옛 `hub-v17`·`hub-v18` 캐시가 계속 남았고, 오프라인 폴백의 `caches.match(...)`가 생성 순서가 빠른 옛 캐시의 낡은 `index.html`을 먼저 돌려줄 수 있었습니다.
   - 안전 순서: activate에서 새 캐시를 먼저 채운(`precache()`가 실제로 `index.html`을 확보한) 뒤에만 옛 캐시·`cat-chess-v1~6`을 지웁니다. 오프라인 폴백은 현재 `CACHE`의 `index.html`을 먼저 보고, 없을 때만 전체 캐시를 조회합니다.
3. **나머지 7장 카드 점검(변경 없음)**
   - Cat Hangul v10 · 한글 맞춤법·받아쓰기 v12 · 고양이 체스 v48 · 중학 국어 v31 · Math Drill Racing 100 v47 · 초등 공부방 v21 카드는 각 최신 배포 수치와 일치 확인(아래 표).
   - 역사 아지트는 v1.4 작업 중이라 카드·앱 파일 모두 건드리지 않았습니다. 공개 중인 v1.3 카드 문구(`한국사 64 · 세계사 56 사건 … 사료 퀴즈 396문항 · … 178종 · 흐름 애니메이션 4편`)는 라이브 v1.3과 일치합니다.
   - 허브의 `history/`·`middle-korean/` 작업 중 변경분 및 기타 기존 QA 변경분은 스테이징·커밋하지 않았습니다(이번 커밋 파일 = `index.html`, `sw.js`, `qa/hub-v19/*`).

## 카드 문구 · 숫자 대조 (로컬 = 라이브 sha256 확인, 2026-12-21)
| 앱 | 버전 / SW 캐시 | 라이브 = 로컬 | 카드 문구 근거 |
|---|---|---|---|
| Cat Hangul | v10 · `cat-hangul-v10` | `index.html` `90111ce9a3469430…` MATCH | `qa/cat-hangul-v10/README.md` (자모 40 · 단어 175 · 문장 48 · 받아쓰기 10 · 이야기 5편 · 퀴즈 4단계 · 약점 복습 · A4 연습지 6종) |
| 한글 맞춤법·받아쓰기 | v12 · `korean-spelling-v12` | `8f0b2c58368f8788…` MATCH | 앱 내 표기 `받아쓰기 140문장 · 퀴즈 264문제 · 공식집 64장` · A4 10칸 연습지 · 약점 복습 |
| 고양이 체스 | v48 · `cat-chess-v48` | `6401b8dec77be0ee…` MATCH | `qa/chess-v48-20261221/README.md` · 앱 내 `13품종`·`클래식 2종`·`13단계`·`레슨 12단계`·`55스텝`·`전술 퍼즐 200`·`공부대전` |
| 중학 국어 | v31 · `middle-korean-v31` | `ae01926b527a4af9…` MATCH | 앱 타이틀 `1050문항 · 용어 112개 · 개념 카드 46장` · 실전 모의고사 45문항·80분 |
| 한자 아지트 | v35 · `hanja-chinese-v35` | `3508066168d42b7c…` MATCH | `qa/hanja-v35/README.md` · 앱 `APP_VERSION 'v35'` · v35 카드 문구로 갱신 |
| Math Drill Racing 100 | v47 · `math-racing-v47` | `6a639f1b65fd18d0…` MATCH | 앱 내 `100게이트`·`약점 리매치 20게이트`·`구몬식 A4 학습지`·`오개념 저격` |
| 역사 아지트 | 라이브 v1.3 · `history-v4` (작업 트리 v1.4 진행 중, 미변경) | HEAD `090b4098031edb98…` = 라이브 MATCH (로컬 작업분은 별도) | v1.3 카드 유지 |
| 초등 공부방 | v21 · `elementary-v21` | `1dbe050d3c101e25…` MATCH | `qa/elementary-v21/README.md` (187단원 · 71단원 수학 애니메이션 · 37장면 과학 · 읽기 지문 86편 · 비수학 문제은행 10,187문항) |

링크 점검: 허브 카드 8개(디렉터리·`index.html`·`sw.js`·`icons/icon-192.png`), `math-racing/tester.html`, `privacy.html` 모두 로컬 존재 + 라이브 HTTP 200.

## 검증 결과 (Playwright Chromium 159.0.8154.6 · `LD_LIBRARY_PATH=/workspace/.cache/sysroot/usr/lib/x86_64-linux-gnu`)
- **로컬 `verify_hub_v19.py`: 53 / 53 PASS** (`results-hub-v19.json`)
  - 정적 S1~S8: 카드 8장·sw `hub-v19`·`HUB_VER` 정리 규칙·링크 8개 순서·각 앱 `index.html`/`sw.js`/아이콘 존재·보조 링크·8장 카드 문구 전수 일치·허브에 🧪 없음.
  - 허브 390×844: 카드 8장·한자 카드 v35 문구·가로 넘침 0(`sw=iw=390`)·카드 박스 뷰포트 안·SW 활성 후 `caches.keys()=['hub-v19']`에 최신 `index.html` 저장(길이 9,952자, v35 문구 포함·구 문구 없음)·**오프라인 reload** 카드 8장+v35 문구·콘솔 오류 0.
  - 허브 844×390: 카드 8장·가로 넘침 0(`sw=iw=844`)·콘솔 오류 0.
  - 업그레이드 시나리오: `hub-v17`·`hub-v18`(옛 카드 내용)·`cat-chess-v5`·`cat-chess-v48` 캐시를 심어 둔 기기에서 허브를 열면 → `hub-v17`·`hub-v18`·`cat-chess-v5` 삭제, `hub-v19` 최신, `cat-chess-v48` 보존. 오프라인 reload에서 최신 v35 문구 표시·콘솔 오류 0.
  - 각 앱 진입(로컬) 8종 × 390×844 / 844×390 = 16회: 제목 일치·가로 넘침 0·본문 렌더·콘솔 오류 0.
- **라이브 `live_check.py`: 17 / 17 PASS** (`results-live-hub-v19.json`)
  - 공개 `index.html`/`sw.js` 해시 = 로컬, v35 카드 표시, 카드 8장, 390×844 넘침 0, 라이브 SW `hub-v19` 캐시에 최신 index·컨트롤러, **라이브 오프라인 reload** v35 문구 + 카드 8장, 콘솔 오류 0.
  - 라이브 앱 8종 진입(390×844): 제목 일치·가로 넘침 0·콘솔 오류 0.
- **스크린샷 육안 확인(read_file)** — `shots/`: `hub-390x844.png`, `hub-390x844-offline.png`, `hub-844x390.png`, `live-hub-390x844.png`, `live-hub-390x844-offline.png`, 앱 진입 8종 × 2레이아웃 16장. 허브에서는 한자 카드가 새 문구로 정상 줄바꿈되고 카드 8장·배지·푸터가 깨짐 없이 보이며, 각 앱 첫 화면도 잘림 없이 정상 렌더되었습니다.

## 참고
- `verify_hub_v19.py`는 `/workspace/work`를 루트로 정적 서버(포트 8795)를 띄워 `/happystudy/`를 검증합니다.
- 역사 아지트 로컬 작업분(v1.4, `history/` 변경 4파일 + `data-compare.js`)은 이번 작업에서 읽기만 했고 수정·스테이징하지 않았습니다.
