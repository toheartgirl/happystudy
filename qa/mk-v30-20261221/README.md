# 중학 국어 v30 콘텐츠 보강 — 관용 표현 + 해설·개념·배경지식

- 대상: `middle-korean/index.html` (v30, 1,666,631 B, SHA-256 `7e03883e87a282ef8a847fa0f8fcb1c1cf4ad2a2798b7543845bd21c60ebbd3d`), `middle-korean/sw.js` (`middle-korean-v30`, 4,537 B, SHA-256 `4ce5557ea7a6cced07ab5f1b0e36c062e034db40da036934305a8bce85836851`)
- 이전: v29 (`c1e79a0`, index `fa39fd6c…`, sw `middle-korean-v29`). 백업: `work/backup/20261221-mk-v30-pre/` (index.html · sw.js)
- 라이브: https://toheartgirl.github.io/happystudy/middle-korean/

## v30에서 달라진 점

1. **오답 해설 전면 보강 (기존 1,000문항)**
   - 모든 문항의 `note`(오답 선지별 해설)를 새로 씀: ①~⑤ 각 선택지가 왜 틀렸는지 문항마다 구체적으로 서술(모든 오답 원문자 포함, 45자 이상, 평균 85자).
   - 짧았던 기존 83문항은 `why`(정답 근거) 끝에 근거 문장을 한 줄 더 덧붙여 모든 why도 45자 이상이 되게 함. 기존 why 문구 자체는 그대로 보존(테스트 고정 문자열 g09·g30·v15 포함).
   - `out/*.txt` 14개 파일(독해 5 · 문학 5 · 문법 6 · 어휘 5 → 241+238+285+236=1,000문항), `validate_batch.py` 0 err/0 warn/0 dup.
2. **관용 표현 신규 50문항 (어휘 영역 끝에 4단원 append, `iv01`~`iv50`)**
   - 45단원 `관용구 — 몸의 낱말로 이룬 표현` 12문항(iv01~12) · 46단원 `속담 — 상황에 맞는 지혜` 12문항(iv13~24) · 47단원 `사자성어 — 뜻과 유래` 13문항(iv25~37) · 48단원 `관용 표현 문맥 적용·점검` 13문항(iv38~50).
   - 4지선다, 정답 위치 ①13·②13·③12·④12. 학년 m1 7·m2 18·m3 14·h1 11. 신규 문항도 why·note 모두 상세 해설(모든 오답 원문자+이유).
   - 표준국어대사전 기준 대표 관용구·속담·사자성어와, 자주 틀리는 표기(귀를 기울이다/목이 메다/마음을 졸이다) 점검 문항 포함.
3. **개념 공부방 카드 15 → 46장**
   - 문법 s16~s25(10): 음운 체계, 활용·불규칙, 겹문장, 문법 요소, 높임법 심화, 중세 국어 문법, 한글 맞춤법 길잡이, 로마자·외래어 표기법, 형태소와 단어 형성, 언어 특성과 담화.
   - 문학 s26~s33(8): 시 감상 포인트, 변화법·강조법, 소설 감상 포인트, 극·수필, 고전 시가 갈래, 고전 소설 특징·갈래, 문학 갈래 분류, 현대 문학 감상.
   - 독해 s34~s39(6): 설명 방식, 논증 방법, 글의 구조, 문맥으로 뜻 풀기, 사실과 의견·추론, 매체 자료와 통합 읽기.
   - 어휘 s40~s46(7): 어휘의 체계, 의미 관계, 관용구·속담·사자성어 구별과 문맥 읽기, **관용구 40선**, **속담 40선**, **사자성어 40선**, 자주 틀리기 쉬운 관용 표현과 표기.
   - 카드마다 확인 문제 3지선다(정답·해설 포함), 표(body) 안의 용어는 용어 사전 링크 없음(스포일러 회피).
4. **용어 사전 66 → 112개**
   - 어휘 24(관용구·관용 표현·속담·사자성어·한자성어·고사성어·성어·어휘·고유어·한자어·외래어·다의어·동음이의어·유의어·반의어·상위어·하위어·어휘의 체계·어휘의 의미 관계·속담의 기능·관용 표현의 특징·부수·표준어·방언), 문법 +10, 문학 +8, 독해 +4.
   - 개별 관용구·속담·사자성어는 용어 사전이 아니라 STUDY 표로 넣어 `linkTerms` 자동 링크가 문제의 밑줄 대상을 정답으로 노출하지 않게 함(스포일러 감사 통과).
5. **개념 공부방 어휘 탭 신설**
   - `#hubTabs`에 `어휘 표현`(data-cat="vocab") 4번째 탭, `#hubMeta` "문법 · 문학 · 독해 · 어휘", `CAT_LABEL.vocab='어휘'`, `CAT_LEAD.vocab`, 검색 placeholder "용어 찾기 — 관용구, 은유법, 품사".
   - 390×844에서 4탭이 가로 스크롤 없이 들어감(358px = clientWidth 358px).
6. **배경지식(further) 누락 보강**
   - 문학 8편 추가: 가시리(34), 서경별곡(35), 서동요(36), 제망매가(37), 상춘곡(38), 심청전(39), 박씨전(40), 이화우 흩뿌릴 제(41). 이제 지문이 있는 문학 60개 단원 모두 further 3점(13번 '고전 갈래' 개관 단원은 제외).
   - 독해 60편 모두 4번째 포인트 `독해 포인트: …` 추가(further.points 3→4).
7. **정적 문구·버전**: 홈 1050문항·용어 112·카드 46, `sw.js` 캐시 `middle-korean-v30`, 로직(P1~P3·rev 가드·다중 탭·저장/quota·만료 자동채점·뒤로가기·SW 캐시 정리)은 무변경. 데이터는 문항 색인 직전 오버레이 IIFE로 주입(기존 리터럴 미수정).

## 실행

- 레거시 스위트(캐시명·상한만 v30에 맞게 갱신): `test_v30_regress.py`(219), `test_v30.py`(174), `test_v30_new.py`(138 — R28-04는 로컬 전용 12건 포함)
- v30 신규: `test_v30_content.py` — 그룹 `data`(36) `hub`(16) `flow`(9) `landscape`(3) `offline`(5), 합계 69.
  - `python3 test_v30_content.py data` 처럼 그룹별 실행 가능(이 실행 환경에서 한 프로세스로 여러 브라우저를 띄우면 간헐적 `Target crashed`가 있어 그룹별 실행 결과를 합쳤다; 실패 원인이 로직이 아님은 재실행 전수 통과로 확인).
- 환경: Playwright(headless Chromium), `LD_LIBRARY_PATH=/workspace/work/qa-browser-libs/root/usr/lib/x86_64-linux-gnu`
- 라이브: `MK_URL=https://toheartgirl.github.io/happystudy/middle-korean/ MK_TAG=live python3 test_v30_content.py`

## 결과

- 로컬 **600/600 PASS**
  - 회귀 `results-local-v30regress.json` 219/219 · R27·MK `results-local-v30r27.json` 174/174 · R28 `results-local-v30new.json` 138/138 · v30 콘텐츠 `results-local-v30content.json` 69/69
  - v30 콘텐츠 세부: data 36/36 · hub 16/16 · flow 9/9 · landscape 3/3 · offline 5/5
- 라이브 **600/600 PASS** — 회귀 219/219(`results-live-v30regress.json`) · R27·MK 174/174(`results-live-v30r27.json`) · R28 138/138(`results-live-v30new.json`) · v30 콘텐츠 69/69(`results-live-v30content.json`, data 36·hub 16·flow 9·landscape 3·offline 5)
- 피클 미니앱 `c2d10684-33c0-4ae8-9370-5db1a95b01b6` v30 동기화: 풀백 SHA-256 `6a3026b5ace2d8ebf69c4710a48732a55c7ca26581bb11472c50b4ada5caf092`(공개 v30 + 🧪 리모컨 core/adapter) 일치, 파일 `munji-library.webp`·`sw.js` 동봉, 저장값 6건 보존, 리모컨은 미니앱에만(공개 PWA 0건)
- 이슈 보고: https://github.com/toheartgirl/happystudy-dev/issues/6#issuecomment-7894771864
- 라이브 index `7e03883e87a282ef8a847fa0f8fcb1c1cf4ad2a2798b7543845bd21c60ebbd3d`(1,666,631 B) · sw `4ce5557e…` — 로컬 해시와 일치(배포 전환 중 v29 해시가 4회 관측된 뒤 5회차에 v30 확인)
- 콘솔 오류·페이지 예외 0건

| 그룹 | 검사 수 | 내용 |
|---|---:|---|
| data | 36 | 1050문항·영역별 241/238/285/286·v29 1000 ID 보존·iv01~50 신설·중복 없음·전 문항 why/note 45자 이상·why/note에 HTML/파이프 없음(g09·g30 보존 span 예외)·모든 오답 원문자 포함·정답 분포 236/238/236/236/104·4지선다 ① 131·학년별 쏠림 <0.36·note 60자 이상 914·평균 85자·v15/g09/g30 보존 문자열·STUDY 46(문법16·문학13·독해10·어휘7)·확인문제 3지선다·40선 표 40행·GLOSSARY 112(문법45·문학31·독해12·어휘24)·신규 rel 해석·문학 지문 60단원 further≥3·독해 60편 4포인트·신규 4단원·스포일러 감사·정적 문구 |
| hub | 16 | 4탭·390에서 탭바 가로 넘침 없음(358=358)·탭별 카드/용어 16/45·13/31·10/12·7/24·어휘 카드 7장(관용구·속담·사자성어 40선·표기)·40행 표 DOM 렌더·확인문제 오답→잠금·ok/no·다시 볼까요 / 정답→맞았습니다+해설·용어 시트(관용구, cat 어휘, rel)·검색 '관용구' 3건/'사자성어' 3건·지우기 복귀·스크롤 뒤 넘침 없음·오류 0 |
| flow | 9 | 어휘 picker 49단원(신규 4 포함)·관용구 단원 시작→iv01 도달→오답 선택지 클릭→fbWhy·fbNote가 데이터와 일치·새로고침 후 1/1050·seen ids에 iv01·문학 가시리(34) further 3포인트·chips 3 노출 |
| landscape | 3 | 844×390 홈 넘침 없음·허브 어휘 탭 통과(844=844, 탭바 796=796, 카드 7)·헤더 겹침 없음 |
| offline | 5 | `middle-korean-v30` 캐시 활성·v29 캐시 제거·index.html 저장·오프라인 새로고침 200·1050문항·4탭 오프라인 동작 |
| 회귀 | 219 | MK-01~04, R26-01~03, MK-06/07/09, REGRESS, OFFLINE(v30 캐시). v29 스위트에서 1050 상한·캐시명만 갱신. MK-07 '고유 1050 전부 풀이→1050/1050, 재응답 1050 유지, 레거시 1,200→1050 상한' |
| R27·MK | 174 | R27-01~04, MK-05, MK-08, MK-10 |
| R28 | 138 | R28-01/02/03/05/06(quota·partial 포함) 및 R28-04(v29 캐시→v30 503 업데이트 실패→구 캐시 유지→오프라인 열림→재방문 회복, 로컬 격리 12건) |

## 증거

- `test_v30_content.py`, `test_v30.py`, `test_v30_new.py`, `test_v30_regress.py`, `browser_helper.py`, `overlay/`(new_vocab.py·new_study.py·further.py·why_extra.py), `build_v30.py`, `out/*.txt`, `validate_batch.py`, `full_v29.json`
- `results-local-v30*.json`, `results-live-v30*.json` (그룹별 중간 파일 `results-live-v30content-*.json`, `results-local-v30new-*.json` 포함)
- `shots/v30-home-390.png`, `shots/v30-hub-vocab-390.png`, `shots/v30-hub-vocab-390-table.png`, `shots/v30-hub-vocab-844x390.png`, `shots/landscape-568x320-v30.png` + 레거시 스위트 스크린샷

## 미검증 범위

- 실물 모바일 기기(iOS/Safari 포함) 관용 표현 카드 렌더·스크롤은 미검증(헤드리스 Chromium 390×844·844×390·568×320만).
- 라이브 600/600은 로컬과 같은 스위트를 공개 URL로 실행한 것. R28-04(503 업데이트 실험)만 격리 로컬 서버 8896에서 v29 백업→v30 로컬 파일로 수행.
- 문학 60단원·독해 60편의 `further` 문장은 자체 창작 서술이며 별도 원문 대조는 하지 않음(교육과정 수준 개념·지문 내용에 근거).
