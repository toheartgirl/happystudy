# 한글 맞춤법·받아쓰기 v15b — 선택 23종 글씨체 · 12칸 깍뚜기노트 교정 교실 + 동동 라이트 ‘룬’ 직접 합성 QA 기록 (2026-12-22)

**v15 신규 `v15_qa.py` 37/37 PASS · ‘룬’ 합성 `run_glyph_qa.py` 11/11 PASS · v13 회귀 `v13_regress.py` 78/78 · 기존 회귀 `main_qa.py` 42/42 · 전 문항 `allitems_qa.py` 3/3(퀴즈 304·받아쓰기 140·공식집 64) · 오프라인 `offline_qa.py` 14/14 · 라이브 `live_check.py` 24/24 — 합계 209/209 PASS · 콘솔 오류 0**

## 배포 산출물
| 항목 | 값 |
|---|---|
| 공개 PWA `korean-spelling/index.html` | 295,968 B · sha256 `fafdb54100d792e00140c9dd0f49b55c9c55b6e5a6217784af5b95376391ef3f` |
| `korean-spelling/data.js` | 119,590 B · sha256 `7bed8914…9ddf6e46` — v14와 **바이트 동일**(304문항·140문장·64장 보존) |
| 서비스워커 `korean-spelling/sw.js` | 캐시 `korean-spelling-v15b` · 프리캐시 32종(글꼴 25종: UI 2 + 선택 23) · 3,602 B · sha256 `f9336bea…1f5d007` |
| 매니페스트 `korean-spelling/manifest.webmanifest` | 1,311 B · sha256 `e6d0f140…6f6c` — 23종·12칸 안내 |
| 글꼴 `korean-spelling/fonts/*.woff2` | 선택 23종 합계 **10,563,780 B**(89,536~607,568 B) + UI `pretendard-var.woff2`·`jua-400.woff2` · `fonts/README.md` 23종 매핑 · `fonts/licenses/` 7종(OFL·Cafe24 원문) · **카페24 동동 라이트 `dongdong.woff2` 310,740 B · sha256 `1d8e8275…cb7ecb` — 합성 ‘룬’(U+B8EC) 포함(기존 310,680 B → +60 B)** |
| 허브 `index.html` · `sw.js` | 받아쓰기 카드 v15 문구(예쁜 글씨·캘리 교실 23종·12칸 깍뚜기노트) · 캐시 `hub-v22` (이번 변경 없음) |
| git 본체 커밋 (`toheartgirl/happystudy` main) | `b248e36` (author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`) — `korean-spelling/fonts/dongdong.woff2` · `fonts/README.md` · `sw.js` 3파일 |
| 라이브 해시 확인 | `https://toheartgirl.github.io/happystudy/korean-spelling/` — index·data·sw·manifest + 글꼴 4종(dahaeng·somi·monggeul·**dongdong**) + 허브 index·sw **10파일 sha256 로컬=라이브 일치** · 라이브 화면에서 23종 로드·카드 탭 즉시 전환·12칸 캔버스·A4 PDF 3쪽·**동동 라이트 ‘룬’ 이 Jua 대체 글자와 다른 서명으로 렌더** 확인 · SW `korean-spelling-v15b` 캐시 확인 |
| 피클 미니앱 `d60eb250-4dca-422e-bc55-240e793a5d3b` | `mini-app update` 완료(30파일: 페이지 + `fonts/*.woff` 24종(선택 23 + jua) + data·sw·아이콘·webp) · `pull` 재확인 sha256 `1ee43c10e6603979d29e29216455eae04b0e6511ffdd95bf44016fdd7833f785` = 로컬 `mini-apps/korean-spelling/index.html` 바이트 일치 · 새 seen `p1g6yUE3KQi68VSQOeTpdO3RwCu1DREYfqXzsZxVpqYo` · 공개본 🧪 0 · `dongdong.woff` 512,220 B(합성 ‘룬’ 포함) |
| 수정 전 백업 | `work/backup/20261222-spelling-v15/` (pwa-korean-spelling · mini-korean-spelling · hub-index.html · hub-sw.js) + `work/backup/20261222-spelling-v15b/` (dongdong.woff2·woff·README·sw·index·manifest·hub · before-woff2.sha256) |

## v15 변경 요약 — 사용자가 고른 23종 글씨체 · 12칸 깍뚜기노트 교정 교실

### 1) 선택 23종 글씨체 (v14의 12종 전면 교체 · PoorStory·Cafe24 Moyamoya·Diphylleia 등 제거)
그룹: **시험·노트 필기 교정 10종** · **감성 손편지·붓글씨 6종** · **귀엽고 몽글몽글 7종** = 23종. 모두 SIL OFL 1.1 원문을 `fonts/licenses/`에 동봉했고, 예약 이름(Nanum…·Gaegu)을 피해 서브셋 내부 글꼴 이름을 `KS…`로 바꿨습니다(저작권·라이선스 메타 유지). 서브셋 = KS X 1001 한글 2,350자 + 한글 자모 + ASCII + 앱 데이터·기호 글자 → 글꼴당 90~608 KB.
| # | 앱 글씨체 | 파일(PWA `woff2` / 미니앱 `woff`) | 원본 글꼴 | woff2 |
|---|---|---|---|---|
| 1 | 나눔손글씨 다행체 | `dahaeng.woff2` / `dahaeng.woff` | Nanum DaHaengCe | 519,508 B |
| 2 | 나눔손글씨 고딕 아니고 고딩 | `godik.woff2` / `godik.woff` | Nanum GoDigANiGoGoDing | 583,372 B |
| 3 | 나눔손글씨 중학생 | `junghak.woff2` / `junghak.woff` | Nanum JungHagSaeng | 503,056 B |
| 4 | 나눔손글씨 철필글씨 | `cheolpil.woff2` / `cheolpil.woff` | Nanum CeorPirGeurSsi | 565,940 B |
| 5 | 나눔손글씨 바른정신 | `bareun.woff2` / `bareun.woff` | Nanum BaReunJeongSin | 607,568 B |
| 6 | 나눔손글씨 다시 시작해 | `dasi.woff2` / `dasi.woff` | Nanum DaSiSiJagHae | 503,024 B |
| 7 | 나눔손글씨 비상체 | `bisang.woff2` / `bisang.woff` | Nanum BiSangCe | 484,272 B |
| 8 | 나눔손글씨 안쌍체 | `anssang.woff2` / `anssang.woff` | Nanum AnSsangCe | 556,380 B |
| 9 | 나눔손글씨 또박또박 | `ttobak.woff2` / `ttobak.woff` | Nanum DdoBagDdoBag | 482,668 B |
| 10 | Gaegu (개구) | `gaegu.woff2` / `gaegu.woff` | Gaegu | 283,748 B |
| 11 | 나눔손글씨 아빠의 연애편지 | `yeonae.woff2` / `yeonae.woff` | Nanum ABbaEuiYeonAePyeonJi | 527,740 B |
| 12 | 나눔손글씨 할아버지의나눔 | `harabeoji.woff2` / `harabeoji.woff` | Nanum HarABeoJiEuiNaNum | 561,016 B |
| 13 | 나눔손글씨 소미체 | `somi.woff2` / `somi.woff` | Nanum SoMiCe | 546,664 B |
| 14 | 나눔손글씨 장미체 | `jangmi.woff2` / `jangmi.woff` | Nanum JangMiCe | 478,948 B |
| 15 | 카페24 고운밤 | `gounbam.woff2` / `gounbam.woff` | Cafe24 OnePrettyNight | 243,300 B |
| 16 | 나눔손글씨 펜 | `pen.woff2` / `pen.woff` | Nanum Pen Script | 483,876 B |
| 17 | 나눔손글씨 미니 손글씨 | `mini.woff2` / `mini.woff` | Nanum MiNiSonGeurSsi | 499,696 B |
| 18 | 나눔손글씨 시우 귀여워 | `siu.woff2` / `siu.woff` | Nanum SiUGwiYeoWeo | 496,212 B |
| 19 | Hi Melody (하이멜로디) | `himelody.woff2` / `himelody.woff` | Hi Melody | 221,224 B |
| 20 | 나눔손글씨 범솜체 | `beomsom.woff2` / `beomsom.woff` | Nanum BeomSomCe | 534,220 B |
| 21 | 카페24 동동 라이트 | `dongdong.woff2` / `dongdong.woff` | Cafe24 Dongdong Light (+ 합성 ‘룬’) | 310,740 B |
| 22 | 학교안심 몽글몽글 | `monggeul.woff2` / `monggeul.woff` | Hakgyoansim Monggeulmonggeul R | 89,536 B |
| 23 | 나눔손글씨 기쁨밝음 | `gippeum.woff2` / `gippeum.woff` | Nanum GiBbeumBarkEum | 481,072 B |
- **v15b — 카페24 동동 라이트 ‘룬’(U+B8EC) 직접 합성**: 원본에 KS X 1001 중 유일하게 빠져 있던 1자를 **같은 글꼴 안의 동일 부품 그대로 조합**해 넣었습니다(`work/korean-spelling-expand/add_run_glyph.py` → `45_Cafe24DongdongLight-with-run.ttf` → 서브셋). 초성 ㄹ ← ‘를’ 의 ㄹ 윤곽(68점 · x 209..546 · y 414..762, ‘른’·‘률’·‘륜’ 의 ㄹ 과 정규화 차이 <2%) · 중성 ㅜ ← ‘둔’ 의 공통 ㅜ 윤곽(24점 · x 73..686 · y 100..322) · 받침 ㄴ ← ‘둔’ 의 공통 ㄴ 윤곽(32점 · x 224..595 · y -57..191). advance 751 · lsb 73 은 ‘둔’ 과 동일, bbox (73,-57,686,762), 윤곽 3개·124점. 그래서 **23종 전부 KS X 1001 한글 2,350자 100% 완성(누락 0)** — 이제 어느 글씨체에서도 다른 글꼴로 대체되는 글자가 없습니다. SIL OFL 1.1 이 수정·파생을 허용하며 저작권·라이선스 표기와 원문은 그대로 유지했습니다. 눈 검수 비교 시트: `run-dongdong-compare.png`.
- 각 글씨체마다 실제 글꼴 생김새에 맞춘 **특징 4항목 · 쓰는 법 5줄 · 팁 · (붓펜 3종) 구도 잡는 법**을 넣었습니다(23종 전부).
- 미니앱은 woff2를 받지 않아(허용 형식에 woff 포함) 같은 서브셋을 WOFF로 변환해 `mini-apps/korean-spelling/fonts/*.woff` 24종(선택 23 + `jua-400.woff`)으로 넣었고, 미니앱 `@font-face` 24종도 `.woff`를 가리킵니다.

### 2) 사용자가 지적한 4가지 UX·교정용 개편 (모두 반영)
1. **글씨체 선택 즉시 화면 전환** — `#sc-pen` 안에 목록(`#penListView`)과 전용 화면(`#penDetailView`)을 분리. `✍️ 예쁜 글씨·캘리 교실`에 들어가면 **먼저 23종 목록만** 나오고, 카드를 탭하면 같은 이벤트 루프에서 곧바로 그 글씨체 전용 화면 상단(← 다른 글씨체 고르기 · 번호/이름 · 미리보기 · 특징·쓰는 법 접기/펼치기 · 따라쓰기 캔버스 · A4 PDF 버튼)으로 전환하고 최상단으로 이동합니다. 폰 뒤로가기는 **상세 → 목록 → 홈** 순서(N28). 전용 화면 visited 후 다시 들어와도 목록부터(N29).
2. **12칸 깍뚜기노트 칸 크기 기준 통일** — 화면 캔버스: 한 줄 4칸, 390px 화면에서 **77px 정사각**(72~84px 범위), 낱글자 **3×2=6칸 반복**, 단어 **4칸×2줄 반복**(봄날봄날…), 문장 **4칸씩 줄바꿈**(띄어쓰기 빈칸 점, 길면 3~5줄), 직접 쓰기 40자 제한. 세 모드 모두 같은 칸 크기(N20·N21). 320px에서는 59px로 화면에 맞춰 축소(넘침 0, N30). PDF는 **가로 12칸 × 117px(≈14.9mm) 정사각 칸**으로 낱글자·단어·문장 모두 통일.
3. **격자선 vs 글자 가이드 색·선 완전 분리** — 격자 테두리 `#CBDCF0`, 내부 십자 보조선 `#E3EEF9`(옅은 하늘색 실선). 따라쓰기 글자 가이드는 점선(`setLineDash`) 없이 **슬레이트 실선 그림자**(화면 `rgba(138,150,168,.58)`, PDF `.6` solid fill). 화면·PDF 모두 동일 팔레트이고, `penDrawBg`·PDF `penRow` 안에 `setLineDash`가 한 줄도 없음을 정적으로 확인(N22·N52).
4. **A4 PDF도 글씨체 교정용 반복 따라쓰기 그림자** — v14처럼 뒤를 비우지 않고 **3쪽**으로 재설계:
   - 1쪽 **낱글자 반복 교정**: 기본 글자 12자 · 받침 글자 12자, 각 그룹 3줄 = `[12칸 그림자, 12칸 그림자, 앞 9칸 그림자 + 끝 3칸 혼자]` + 자유롭게 써 보기 빈칸 3줄.
   - 2쪽 **단어 반복 교정**: 봄날·햇살·꽃잎·구름 × 3줄 = `[12칸 그림자(단어 반복), 12칸 그림자, 앞 10칸 그림자 + 끝 2칸 혼자]`.
   - 3쪽 **문장 반복 교정**: ‘오늘도 빛나는 너에게’ · ‘천천히 가도 괜찮아’ · ‘꿈은 이루어지는 거야’ × 3줄 = `[문장 그림자, 문장 그림자, 앞 9칸 그림자 + 끝 3칸 혼자]` + 내가 좋아하는 문장 쓰기 빈칸 3줄.
   - 픽셀 분석으로 확인(N51): 1쪽 `[12,12,9, 12,12,9, 0,0,0]` · 2쪽 `[12,12,10]×4` · 3쪽 문장별 `[9,9,7]/[8,8,7]/[9,9,7]`(공백 칸 제외) + 끝 3칸 비어 있음. 파일명 `예쁜글씨_교정_<글씨체>_YYYYMMDD.pdf` · 완성 창 3쪽 안내.

## 검증 항목
- **v15_qa.py (37)**: N01~N08 정적(공개본 🧪 0·sw v15b·프리캐시 32·manifest·허브 hub-v22 / @font-face 25종=Pretendard·Jua+KS 23, v14 글꼴 0 / 글꼴 폴더 25 / 23종 **KS 2,350자 100% 커버(동동 ‘룬’ 합성 글리프 존재·3윤곽·advance 751·lsb 73·bbox 확인 포함)**·자모·ASCII / 내부 이름 KS… / OFL 7종·README / 미니앱 woff 24·woff2 0·🧪 2블록 / 백업) · N10~N12 홈 버튼·목록 23종(10·6·7)·글꼴 23/23 로드·23종 렌더 서명 고유 23/23 · N13 즉시 동기 전환·최상단 · N14 전용 화면 상단 구성 · N15 가이드 펼치기(특징4·쓰는 법5·팁·구도) · N15b 접기 · N16 23종 전용 화면 전수 · N17 23종 PDF 전수(3쪽·items 9·해시 23/23 고유) · N20~N21 12칸 칸 크기·6칸/8칸/줄바꿈·17자 5줄 · N22 색 분리 픽셀+점선 0 · N23 획 긋기·색/굵기·되돌리기·지우기 · N24 연습 묶음(14/12/20, 받아쓰기 35문장, ‹›) · N25~N26 PDF 완성 창·다운로드 · N27~N29 뒤로가기·재진입 · N30 320px · N31 다크 · N40~N41 미니앱(목록 23·woff 23/23·12칸 캔버스·Gaegu PDF 3쪽) · N50~N52 PDF 3쪽·A4·1654×2339 JPEG·반복 그림자 픽셀·격자/가이드 색.
- **run_glyph_qa.py (11)**: R01~R04 정적(합성 원본 = ‘를’ ㄹ + ‘둔’ ㅜ + ‘둔’ ㄴ 좌표 완전 일치 / PWA woff2·미니앱 woff 에 룬 글리프·advance 751·lsb 73·bbox·3윤곽·부품 좌표 동일 / 23종 woff2 KS 2,350자 누락 0 / fonts README 갱신) · R10~R12 Chromium 화면(KSDongdong 로드·‘룬’ 이 Jua·KSSomi·대체 글꼴과 다른 픽셀 서명 / 세 층(ㄹ·ㅜ·ㄴ) 잉크 분포·높이 루>·둔≈ / 앱 ‘직접 쓰기’ 캔버스에 ‘룬 루 둔 군 론 훈’ 을 그린 스크린샷) · R13 앱 A4 교정 연습장 PDF(동동 라이트) 3쪽·A4 · R14 비교 시트 PNG(`run-dongdong-compare.png`) · R15 ‘룬’ 문장 Chromium A4 PDF(1쪽·A4·텍스트 추출·KSDongdong 내장) · R16 피클 미니앱 woff 렌더.
- **v13_regress.py (78)**: v12 회귀 V01~V41 + v13 신규 W00~W36(정복률 보드·외래어 40문항·오답 낱말 반복 쓰기 PDF·미니앱)을 v15b 기대값(버전·캐시)만 갱신해 통과.
- **main_qa.py (42)** · **allitems_qa.py (3)** · **offline_qa.py (14)** — v15b 기대값(캐시 `korean-spelling-v15b`·프리캐시 32종·구 v13 캐시 정리·O9e 23종 오프라인 로드/12칸 캔버스/소미체 PDF 3쪽)으로 갱신·통과.
- **live_check.py (24)**: **10파일 라이브 해시 일치(동동 woff2 포함)**·허브 카드·140/304/64·공개본 리모컨 0 + v12/v13 기능 + **라이브 예쁜 글씨 교실**(23종 이름·3묶음 10·6·7·목록→상세 전환·접기/펼치기·23/23 글꼴·12칸 캔버스·소미체 PDF 3쪽·**동동 ‘룬’ 합성 글리프가 Jua 대체와 다른 서명으로 렌더**) + SW `korean-spelling-v15b` 캐시.
- **육안 검수(`read_file`)**: `shots/v15-01~12`, `shots/pen_{dahaeng,somi,monggeul}_p1~p3.png`, `compare-23-fonts.png` + **`run-dongdong-compare.png`(합성 ‘룬’ 비교 시트: 또래 글자·문장 속 쓰임·이전 Jua 대체 모습) · `run-dongdong-app.png`(앱 직접 쓰기 12칸 캔버스) · `shots/run-dongdong-a4-p1.png`(A4 PDF) · `shots/run-pen-dongdong-p1~p3.png`(앱 교정 연습장 PDF)**.

## 파일
- 스크립트: `v15_qa.py` · `run_glyph_qa.py` · `v13_regress.py` · `main_qa.py` · `allitems_qa.py` · `offline_qa.py` · `live_check.py` (+ `results-*.json` 7종 — `results-run.json` 포함)
- 23종 비교 시트: `compare-23-fonts.png` · `compare-23.html`
- ‘룬’ 합성 검수: `run_glyph_qa.py` · `results-run.json` · `run-dongdong-compare.png` · `run-dongdong-app.png` · `run-dongdong-a4.pdf` · `shots/run-dongdong-a4-p1.png` · `run_pen_dongdong.pdf` · `shots/run-pen-dongdong-p1~p3.png`
- 합성 원본·빌드 스크립트(작업 폴더): `work/korean-spelling-expand/add_run_glyph.py` · `45_Cafe24DongdongLight-with-run.ttf` · `build_fonts_v15.py`(‘룬’ 문자셋 포함·동동 라이트는 합성 사본 사용)
- 스크린샷(`shots/`): `v15-01-home.png`, `v15-02-list-top.png`, `v15-02b-list-mid.png`, `v15-02c-list-bottom.png`, `v15-03-detail-collapsed.png`, `v15-04-detail-guide-open.png`, `v15-05-detail-canvas.png`, `v15-06-syl-canvas.png`, `v15-07-word-canvas.png`, `v15-08-sent-canvas.png`, `v15-09-pdf-done.png`, `v15-10-320.png`, `v15-11-dark.png`, `v15-12-mini-pen.png`, `19-live-pen.png`
- 빌드된 PDF: `pen_dahaeng.pdf` · `pen_somi.pdf` · `pen_monggeul.pdf` · `pen_mini_gippeum.pdf` + 렌더 PNG `shots/pen_{dahaeng,somi,monggeul}_p{1,2,3}.png`

## 미검증·참고
- 글씨체별 특징·쓰는 법·팁 문구는 글꼴 생김새를 눈으로 보고 정리한 앱용 지도 기준입니다(외부 전문가 감수 없음).
- 글꼴은 KS X 1001 2,350자 서브셋이라 그 밖의 드문 음절(자유 입력)은 다음 글꼴(Jua→Pretendard)로 대체됩니다. 자유 입력은 40자 제한. 카페24 동동 라이트의 ‘룬’ 은 원본 글꼴 안 부품(‘를’ ㄹ·‘둔’ ㅜ·ㄴ)을 합성한 글자로, 외부 전문가 감수 없이 눈 검수(비교 시트·Chrome 화면·A4 PDF)와 좌표·픽셀 자동 검증으로 확인했습니다.
- 실제 Android 기기의 공유 시트·다운로드 폴더 위치는 헤드리스 Chromium 다운로드 캡처와 `canShare` 분기로만 확인.
- `offline_qa.py` 재실행에는 자체 서명 `cert.pem`/`key.pem`이 QA 폴더에 필요합니다(기록 커밋에는 개인 키를 넣지 않아 제외 — `work/korean-spelling-expand/qa/`에서 복사해 사용).
- v13_regress W18(오답 누적 개수 기대값)은 퀴즈 오답 선택에 따라 1회 흔들림이 있어 재실행에서 78/78 통과했습니다.
