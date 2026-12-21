# 한글 맞춤법·받아쓰기 v14 — QA 검증 기록 (2026-12-22)

**v14 신규 `v14_qa.py` 37/37 PASS · v13 회귀 `v13_regress.py` 78/78 · 기존 회귀 `main_qa.py` 42/42 · 전 문항 `allitems_qa.py` 3/3(퀴즈 304·받아쓰기 140·공식집 64) · 오프라인 `offline_qa.py` 14/14 · 라이브 `live_check.py` 23/23 — 합계 197/197 PASS · 콘솔 오류 0**

## 배포 산출물
| 항목 | 값 |
|---|---|
| 공개 PWA `korean-spelling/index.html` | 277,421 B · sha256 `dab01c346273a4c936bf08f2024e295952c71dfb185833672555077b0c387b06` |
| `korean-spelling/data.js` | 119,590 B · sha256 `7bed8914…6e46` — v13과 **바이트 동일**(304문항·140문장·64장 보존) |
| 서비스워커 `korean-spelling/sw.js` | 캐시 `korean-spelling-v14` · 프리캐시 21종(글꼴 14종) · 3,255 B · sha256 `a48b9f24…0cc4b4` |
| 매니페스트 `korean-spelling/manifest.webmanifest` | 1,247 B · sha256 `e2b46412…015de` — 예쁜 글씨 12종·캘리그래피 안내 추가 |
| 신규 글꼴 11종 `korean-spelling/fonts/*.woff2` | 합계 2,649,224 B (각 96,804~483,596 B) + `fonts/licenses/`(OFL·카페24 원문) + `fonts/README.md` |
| 허브 `index.html` · `sw.js` | 받아쓰기 카드 v14 문구(예쁜 글씨·캘리 12종·글씨체 연습장 PDF) · 캐시 `hub-v21` |
| git 본체 커밋 (`toheartgirl/happystudy` main) | `f7316dd` (author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`) |
| 라이브 해시 확인 | `https://toheartgirl.github.io/happystudy/korean-spelling/` — index·data·sw·manifest + 글꼴 3종(gosi·myeongjo·brush) + 허브 index·sw **9파일 sha256 로컬=라이브 일치** · 라이브 화면에서 글씨체 12종 로드·가이드 캔버스·고시체 PDF 빌드 확인 · SW `korean-spelling-v14` 캐시 확인 |
| 피클 미니앱 `d60eb250-4dca-422e-bc55-240e793a5d3b` | `mini-app update` 완료(18파일: 페이지 + `fonts/*.woff` 12종 + data·sw·아이콘·webp) · `pull` 재확인 sha256 `24e24c8b…89cf51` = 로컬 `mini-apps/korean-spelling/index.html` 바이트 일치 · 새 seen `p1g6yUE3KQi68VSQOeTpdOzrpOaY4nE-vovcUAHNZXh4` · 공개본 🧪 0건 |
| 수정 전 백업 | `work/backup/20261221-spelling-v14/` (pwa-korean-spelling · mini-korean-spelling · hub-index.html · hub-sw.js) |

## v14 변경 요약 — ✍️ 예쁜 글씨·캘리 교실
### 1) 12가지 글씨체 (실용·교정 3 / 귀엽고 예쁜 학생 인기 손글씨 7 / 캘리그래피 2)
| # | 글씨체 | 태그 | 원본 글꼴 | 파일 | 크기 |
|---|---|---|---|---|---|
| 1 | 고시체 | 시험·단정형 | PoorStory (© YoonDesign) | `gosi.woff2` | 119,340 B |
| 2 | 바른 정자체 | 교과서 기본 | Cafe24 Simplehae (카페24 심플해) | `jeongja.woff2` | 96,804 B |
| 3 | 단아한 명조체 | 책 글씨·판본 | Gowun Batang (고운바탕) | `myeongjo.woff2` | 211,080 B |
| 4 | 동글 굴림체 | 동글·또렷 | Jua (배달의민족 주아체, 기존 내장) | `jua-400.woff2` | 368,172 B |
| 5 | 감성 엽서체 | 손편지·엽서 | Cafe24 One Pretty Night (고운밤) | `postcard.woff2` | 244,108 B |
| 6 | 몽글몽글 구름체 | 둥글고 굵은 귀여운 체 | Cafe24 Moyamoya (모야모야) | `cloud.woff2` | 184,064 B |
| 7 | 통통 다꾸·스티커체 | 장난기·아기자기 | Cafe24 Dangdanghae (당당해) | `dakku.woff2` | 105,312 B |
| 8 | 또박또박 모범생 노트체 | 깔끔한 반 친구 노트 | Cafe24 Supermagic (슈퍼매직) | `notebook.woff2` | 220,380 B |
| 9 | 슬림 모던 손글씨 | 길쭉·세련된 10대 취향 | Diphylleia (디필레이아) | `slim.woff2` | 330,588 B |
| 10 | 아기자기 꼬마 손글씨 | 개성 있는 손글씨 | Hi Melody (하이멜로디) | `baby.woff2` | 221,308 B |
| 11 | 붓펜 캘리그래피 | 강약·필압·여백 | Nanum Brush Script (나눔손글씨 붓) | `brush.woff2` | 432,644 B |
| 12 | 감성 펜 캘리그래피 | 가는 펜·감성 문구 | Nanum Pen Script (나눔손글씨 펜) | `pen.woff2` | 483,596 B |

- **라이선스**: 모두 상업적 무료 배포 가능한 **SIL OFL 1.1**(카페24 글꼴은 카페24 OFL 안내 + OFL 1.1 전문). 원문은 `korean-spelling/fonts/licenses/`에 동봉, `fonts/README.md`에 12종 매핑. 나눔 2종은 OFL 예약 글꼴 이름(Nanum…)을 피해 서브셋 내부 이름을 `KSBrush`·`KSPen`으로 변경(저작권·라이선스 메타 유지, N05 확인).
- **서브셋**: KS X 1001 한글 2,350자 + 자음·모음 94자 + ASCII + 문장부호·기호 + 앱 데이터의 KS 밖 글자(꼳됬빧썻씯읅켙) → 글꼴당 97~484 KB, 11종 합 2.65 MB. (fontTools subsetter, woff2)
- **미니앱은 woff2를 받지 않아**(허용 형식: css·gif·jpg·js·m4a·mp3·png·svg·ttf·webp·woff) 같은 서브셋을 WOFF로 변환해 `mini-apps/korean-spelling/fonts/*.woff` 12종(5.66 MB)으로 넣었고, 미니앱 index의 `@font-face` 12종도 `.woff`를 가리킨다. (Jua도 미니앱에 함께 넣어 화면·PDF 글꼴 일치)

### 2) 화면 구성 (홈 메뉴를 어지럽히지 않게 홈에 전체 폭 진입 버튼 1개 추가)
- 홈 `✍️ 예쁜 글씨·캘리 교실` 버튼(`#homePenBtn`, 기존 도구 2개·탭 5개 그대로) → `#sc-pen` 전용 화면. `← 홈`·폰 뒤로가기로 홈 복귀.
- 글씨체 카드 12종(3·7·2 묶음, 각 카드에 그 글씨체로 쓴 ‘가’·이름·태그) → 선택 시 가이드·연습지·글씨체가 한 번에 바뀜(선택은 `ks:pen:style`에 저장).
- **특징 & 쓰는 법 가이드**: 큰 미리보기(그 글씨체로 쓴 문장), 설명, 4분할 칸 시각 가이드(자음/모음/받침/기울기 라벨), 특징 4항목(비율·받침 위치·기울기·획 굵기 등), 쓰는 법 5줄, 팁, 접기/펼치기.
  - 3 단아한 명조체: **정자체와 명조체 차이 비교 블록**(교과서 필기 vs 가로 가늘게·세로 굵게·삐침·부리, 두 글씨체로 같은 글자 나란히 렌더), 2 바른 정자체에도 ‘명조체와 헷갈리지 않기’ 안내.
  - 11·12 캘리그래피: 강약(필압)·여백·문장 구도·획 리듬 항목 + ‘캘리그래피 구도 잡는 법’ 블록.
- **따라쓰기 캔버스**: 흐린 회색 글자 가이드 + 4분할 점선(십자) 가이드 + 원고지 셀 테두리. 낱글자 1칸(최대 320px)·단어(글자별 칸)·문장 10칸 원고지(띄어쓰기 칸은 점 표시). 배경 캔버스(가이드)와 잉크 캔버스 분리, Pointer Events로 손가락·펜·마우스 획 그리기(곡선 보정), 펜 색 5종·굵기 3종(얇게 2.5·보통 4.5·굵게 7), ↩ 되돌리기, 🧽 모두 지우기. 글씨체·내용 전환 시 획 초기화.
- **연습 내용**: 낱글자(기본 글자 14·받침 글자 12·자음·모음 20) / 단어(예쁜 낱말 16) / 문장(**받아쓰기 4단계 140문장 연동**·예쁜 응원 문장 8·**✏️ 직접 쓰기** 입력창) + ‹ › 이전/다음.

### 3) 오프라인 A4 글씨체 따라쓰기 PDF (`KSPDF.buildPen(styleKey)`)
- 글씨체마다 **A4 2쪽**(200dpi 1654×2339 JPEG → 순수 JS PDF 조립, 외부 전송 0):
  - 1쪽: 이름·날짜·글씨체 + 특징·쓰는 법 요약 + **낱글자 따라쓰기**(가~차 10칸, 따라쓰기 1줄 + 빈칸 1줄) + **단어 따라쓰기**(봄날·햇살·꽃잎·구름, 따라쓰기 + 빈칸) + 자유롭게 써 보기 칸.
  - 2쪽: **문장 따라쓰기**(10칸 원고지 — ‘오늘도 빛나는 너에게’·‘천천히 가도 괜찮아’·‘매일 조금씩 자라는 너를 응원해’ 각각 따라쓰기 + 빈칸) + 내가 좋아하는 문장 쓰기 칸.
- 모든 칸에 4분할 점선, 흐린 회색 글자(+가는 점선 외곽). **화면 캔버스와 PDF 캔버스가 같은 `cssFam/pdfFam` 글꼴 스택**을 사용하고, 글씨체별로 실제 서로 다른 폰트로 렌더링됨을 12종 PDF 1·2쪽 해시 고유(12/12)와 `document.fonts.check` 12/12로 확인. 캘리그래피 2종은 글자가 작게 보이는 폰트라 글자 크기를 1.22배 스케일.
- 파일명 `예쁜글씨_따라쓰기_<글씨체>_YYYYMMDD.pdf` · 완성 창(제목 ‘글씨체 따라쓰기 연습장이 준비됐어요!’·2쪽·글씨체 안내) → `📥 PDF 다운로드`·`📤 공유하기`(canShare) 재사용, 뒤로가기 단계 동작.

## 검증 항목
- **v14_qa.py (37)**: N01~N07 정적(공개본 🧪 0·v13 데이터 바이트 보존·sw v14·프리캐시 글꼴 14종·manifest·허브 / 글꼴 11종 KS 2,350자·자모·영문 커버·라이선스·나눔 예약 이름 회피 / 미니앱 WOFF 12종 / @font-face 14종) · N10~N19 홈 버튼·12종 카드(3·7·2)·폰트 로드 12/12·서로 다른 렌더링·가이드 12종 선택(특징 4·쓰는 법 5·팁)·각 글씨체별 가이드 팩트(고시체 60:40·5~10°, 정자/명조 비교, 캘리 강약·구도, 학생 7종 특징)·접기 · N20~N24 낱글자/받침/자모·이전/다음·4분할 점선 픽셀·단어 2칸·문장 받아쓰기 4단계 35문장 연동·예쁜 응원 8·직접 쓰기 10칸 · N30~N31 획 그리기·색/굵기·되돌리기·모두 지우기(잉크 픽셀 검증)·글씨체 전환 시 획 초기화 · N40~N47 **12종 PDF 전수**(2쪽·A4·1654×2339 JPEG·내용 있음·메타·고유 해시 12/12)·화면 가이드 글리프 픽셀·완성 창·다운로드(파일명·크기 일치)·폰 뒤로가기 2단계·← 홈 · N50~N51 320×568·다크 모드 · N60~N62 미니앱(리모컨 액션·WOFF 12종 로드·PDF 2쪽 A4).
- **v13_regress.py (78)**: v13 `v13_qa.py`의 v12 회귀 V01~V41 + v13 신규 W00~W36(정복률 보드·외래어 40문항·오답 낱말 반복 쓰기 PDF·미니앱)을 v14 기대값(버전·캐시)만 갱신해 전부 그대로 통과.
- **main_qa.py (42)** · **allitems_qa.py (3)** · **offline_qa.py (14)** — v14 기대값(캐시 `korean-spelling-v14`·프리캐시 21종·구 v13 캐시 정리)으로 갱신했고, `offline_qa` O9e에서 **오프라인 상태로 글씨체 12종 글꼴 로드 12/12 + 가이드 캔버스 + 붓펜 글씨체 PDF 생성**까지 확인.
- **live_check.py (23)**: 9파일 라이브 해시 일치·허브 카드·140/304/64·공개본 리모컨 0·v12/v13 기능 + **라이브 예쁜 글씨 교실**(12종 이름·3묶음·글꼴 12/12·명조 비교 블록·가이드 캔버스·고시체 PDF) + SW `korean-spelling-v14`.
- **육안 검수**: `shots/v14-01~09`(홈·교실·가이드 3종·문장 직접 쓰기·그리기·PDF 완성 창·320·다크·미니앱), `shots/19-live-pen.png`, `pen_{gosi,myeongjo,cloud,brush,pen}_p1/p2.png`(PDF 페이지 렌더) 및 12종 PDF 전부를 `read_file`로 확인.

## 파일
- 스크립트: `v14_qa.py` · `v13_regress.py` · `main_qa.py` · `allitems_qa.py` · `offline_qa.py` · `live_check.py` (+ `results-*.json` 6종)
- 스크린샷(`shots/`): `v14-01-home.png`, `v14-02-pen-top.png`, `v14-03-sentence-custom.png`, `v14-04-syll-paper.png`, `v14-05-drawn.png`, `v14-06-pen-pdfdone.png`, `v14-07-320.png`, `v14-08-dark.png`, `v14-09-mini-pen.png`, `19-live-pen.png`
- 빌드된 PDF: `pen_{gosi,jeongja,myeongjo,dunggeul,postcard,cloud,dakku,notebook,slim,baby,brush,pen}.pdf` + `pen_mini_slim.pdf` (12종+미니앱) · 렌더 PNG: `pen_{gosi,myeongjo,cloud,brush,pen}_p1/p2.png`

## 미검증·참고
- 글꼴은 KS X 1001 2,350자 서브셋이라 그 밖의 드문 음절(키보드 자유 입력의 희귀 글자)은 기기 글꼴로 대체된다. 자유 입력 40자로 길이 제한.
- 9 슬림 모던 손글씨(Diphylleia) 원본 글꼴에 자모 ‘ㅣ’(U+3163) 글리프가 없어, 자음·모음 묶음의 ‘ㅣ’만 다음 글꼴(Pretendard)로 표시된다(완성형 2,350자와 다른 자모 93자는 원 글꼴 그대로).
- 글씨체별 가이드 문구(비율·기울기·획 굵기 등)는 서예·필기 교재에서 널리 쓰는 일반 지도 기준을 이 앱용으로 정리한 것이다(외부 전문가 감수는 받지 않음).
- 실제 Android 기기의 공유 시트·다운로드 폴더 위치는 헤드리스 Chromium 다운로드 캡처와 `canShare` 분기로만 확인.
- `offline_qa.py` 재실행에는 자체 서명 `cert.pem`/`key.pem`이 QA 폴더에 필요하다(기록 커밋에는 개인 키를 넣지 않아 제외 — `work/korean-spelling-expand/qa/`에서 복사해 사용).
