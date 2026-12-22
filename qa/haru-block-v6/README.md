# ⏰ 하루 블록 (Haru Block) v2.4 / `haru-block-v6` — 오른쪽 스크롤 여백 · ⠿ 그립 분리 QA 기록 (2026-12-23)

**공개 PWA `https://toheartgirl.github.io/happystudy/haru-block/` · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` (⏰ alarm-clock.png)**
**로컬 검증 `v6_scroll_gutter_qa` 42/42 + `v5_ui_qa` 64/64 + `v4_qa` 72/72 + `v3_regress` 88/88 + `main_qa` 150/150 + `back_qa` 35/35 + `family_qa` 34/34 + `visual_qa` 12/12 = 497/497 PASS · 콘솔 오류 0**
**라이브 검증 `live_check` 51/51 PASS · 배포 파일 11종 로컬=라이브 해시 일치 · SW `haru-block-v6` 등록(옛 v1~v5 캐시 없음) · 미니앱 동기화 완료**

## 사용자 지적 (원문)
> "이 페이지에서 화면 오른쪽을 오른손가락으로 드래그 할 때마다 스크롤이 내려가는게 아니라 시간이 변동 됨 ㅜㅜ 오른쪽에 스크롤할 여백이 필요한 듯"
— 폰 스크린샷(`attachments/2026-12-23/1000061548-bbcf1a360fb7446197e9bc03342ec69d.jpg`)에서 보듯 시간표 막대의 각 블록 오른쪽에 `.tl-move-handle`(⠿)이 블록 높이만큼 세로로 꽉 찬 **38px 기둥**으로 붙어 있고, 블록 오른쪽 끝이 화면 오른쪽 끝에서 **16px** 밖에 없어 오른손 엄지 세로 드래그가 매번 ⠿ 이동 손잡이에 잡혀 시간이 변동됐다.

## v6 변경 요약

### 1) 오른쪽 스크롤 전용 여백 48px
- `.tl { margin-right: 32px }` 추가 → `#main` 기본 오른쪽 패딩 16px과 합쳐 **블록 오른쪽 끝 ↔ 화면 오른쪽 끝 = 48px**(390·320 기준, 740×360 앱 560px 기준 앱 끝까지 48px·화면 끝까지 138px)의 깨끗한 배경 여백을 확보(요구 최소 38~44px 이상).
- 시간표 막대 블록 폭: 390×844 **310→278px**, 320×568 **240→208px**(오른쪽 ⠿ 기둥 38px를 없애고 footer로 옮겨 본문 정보 폭은 오히려 270→276px / 200→206px로 넓어짐 → 제목·시간·태그 잘림 0 유지).

### 2) ⠿ 이동 손잡이 → 블록 안쪽 footer의 50px 그립 버튼
- 블록 그리드: `minmax(0,1fr) 38px` 2열 → **`minmax(0,1fr)` 1열**(`20px / 1fr / 30px`, short는 `18px / 1fr / 28px` 유지).
- 하단에 `.tl-foot`(플렉스 footer, 과목색 15% 틴트 + 위쪽 점선) 추가: 왼쪽 `⇕ 길이`(`.len-handle`, `flex:1`) + 오른쪽 **⠿ 이동 그립**(`.tl-move-handle`, `width:50px`, 높이 25~27px, `margin:1px 3px 1px 0` → **블록 오른쪽 끝에서 4px 안쪽 인셋**, 둥근 점선 테두리·카드 틴트 배경의 뚜렷한 버튼).
- **세로로 꽉 찬 38×62~73px 기둥(약 2,356px²) 제거** → 50×25~27px 버튼(약 1,250~1,350px²)을 footer 한 줄 안으로 한정. `info` 줄(제목·시간)과 겹치지 않음(`grip.top ≥ info.bottom`).
- `touch-action`: `.tl-block`·`.tl-info` = `pan-y`, `.tl-move-handle`·`.tl-top-handle`·`.len-handle` = `none`, `#tl`·`#schedBody`·오른쪽 여백 = `auto`(스크롤 허용). 기존 v5의 `▲ 시작`·`⇕ 길이` 손잡이 터치 접근성과 모든 기능(짧은 블록 compact, 2줄 긴 제목, NOW 기준선/진행 채움, `지금 %` 배지, 수학/일과 비율, `↩️ 되돌리기` 20단계, `뒤 전체 당기기`, `⋯ 정리`, 복사 시트, 삭제 당김, 안드로이드 뒤로가기, 가족 P2P, 대기화면) 그대로.

### 3) 서비스워커·버전
- `CACHE = 'haru-block-v6'`, `HB.version = '2.4'`. 네트워크 우선(2초 타임아웃·`cache:'no-store'`)·CODE_KEYS·정적 파일 캐시 우선 분기 유지, 활성화 시 옛 `haru-block-*` 캐시(v5 포함) 정리.

## 실측 (Playwright Chromium, `v6_scroll_gutter_qa.py`)
| 항목 | 390×844 | 320×568 | 740×360 |
|---|---:|---:|---:|
| 블록 오른쪽 끝 ↔ 화면 끝 여백 | **48px** | **48px** | 138px (앱 끝 48px) |
| 블록 폭 | 278px | 208px | 448px |
| 본문 정보 폭(제목/시간 줄) | 276px | 206px | 446px |
| ⠿ 그립 | 50×25~27px · 오른쪽 인셋 4px · footer 안 | 동일 | 동일 |
| 21블록 제목/시간/태그 잘림·넘침 | 0 | 0 | 0 |
| 여백 히트 지점(x=width-8/-16/-24/-32/-40) | 105/105 블록 밖 | 105/105 | — |
| 터치 세로 스크롤 x=width-16/-24/-32/-40 | 스크롤 +135/-135/… · **시간 변경 0 · 블록 이동 0 · undo 0** | +135 / -135 · 변경 0 | 블록+16px 바깥 +65 · 변경 0 |
| 카드 안쪽 오른편(info 줄) 터치 드래그 | 스크롤 +135 · 시간 변경 0 · 편집 시트 안 열림 | — | — |
| ⠿ 그립 직접 터치 드래그 | 방 정리 08:10→08:00 · undo 1 · 토스트 “블록을 옮겼어요” | 동일(08:10→08:00) | — |
| ▲ 시작 직접 터치 드래그 | 연산 워밍업 08:25–09:05 → 08:40–09:05(25분) · undo 1 | — | — |
| ⇕ 길이 직접 터치 드래그 | 연산 워밍업 40분 → 70분 · undo 1 | — | — |

- 터치 드래그는 CDP `Input.dispatchTouchEvent`(touchStart→move×10→end) 실제 터치 제스처로 실행. `pointerdown` 캡처 리스너로 여백 스와이프 중 손잡이 판정 0건을 함께 확인.
- `x=width-40`(블록 끝 8px 바깥)에서는 Chrome 모바일 터치 보정으로 `pointerdown` 타깃이 `.tl-info`로 잡히지만 `touch-action:pan-y`라 스크롤 +135px·시간 변경 0·손잡이 판정 0.
- 여백에서 여러 블록을 가로지르는 360px 긴 스윕: scrollY +345 · 21블록 시간 변경 0.
- 그립·시작·길이 터치 드래그 뒤 `↩️ 되돌리기`로 원상복구 확인(각 undo 1→0).
- 여백 스크롤 뒤 블록(info) 터치 → 편집 시트 정상 열림 · 다크 모드에서도 여백 48px·그립 50px·틴트 배경 유지.

## 배포 산출물 (`work/happystudy/haru-block/`)
| 파일 | 바이트 | sha256 |
|---|---:|---|
| `index.html` (v6 CSS — `.tl` margin-right:32px · 1열 그리드 · `.tl-foot`·50px 그립) | 65,056 | `660fc101278faebb0b740a89db7d0df519c918b5e91497286ee72a61ce5392ab` |
| `app.js` (v2.4 — tl-foot 안 ⇕ 길이 → ⠿ 그립 · HB.version 2.4) | 178,238 | `1bdf3ccb140fce90adc412217d47c2ac7da4a5abc21f1603a2eae26398ec68ee` |
| `sw.js` (캐시 **`haru-block-v6`**) | 4,147 | `51bb86acc08880ae61ea9cc32bf2ffd284bfa3406a7968458ccd712d62bb8390` |
| `phrases.js` (변경 없음) | 33,509 | `263807318433fe424b75b69d62b69ed7f89009cc05824b0d4407392f929b373d` |
| `manifest.webmanifest` (변경 없음) | 1,114 | `695950c56f4a6ab04281a3a25f8db6c3b5037e67063fe5ff1161d52742069ea0` |
| `vendor/peerjs.min.js` (변경 없음) | 92,865 | `ad5d8870d1e389914f9cba8d35be313c4327c69ee0a221e482e9bf7621136fe5` |
| `icons/icon-180.png` | 13,330 | `badbdce7c351d8f1f6223268ecb27ba3d87ea8bbb626b2def7c7f361754f4c8b` |
| `icons/icon-192.png` | 14,480 | `d57274b50ab6db25befd8901f1f24f77443dc0e3b7b2c5b57aa03a24a09067e9` |
| `icons/icon-512.png` | 39,057 | `77d6e3b2f13ae98e5d12ef00ceca88fcdb5d530c69ff51ef085709ff3f965c8c` |
| `fonts/pretendard-var.woff` | 186,916 | `39000cddb4df935a7a38f3de19ddf80e32e2b06cff47d5bd22b42f91f5107ec8` |
| `fonts/jua.woff` | 116,400 | `7556eb4845c217be07b0743abdbfb1abace3c9b0c92ec5cb0650bfafd5363db7` |

작업 전 백업: `work/backup/20261223-haru-block-v5/` (haru-block + qa-haru-block-v5 + mini-app-haru-block 사본)

## 검증 결과
| 스위트 | 결과 | 내용 |
|---|---|---|
| `v6_scroll_gutter_qa.py` (신규) | **42/42 PASS** | 정적(v6 CSS·footer 그립) / 390·320·740 배치(여백 48px·그립 인셋 4px·잘림 0) / 실제 터치 스크롤(여백 x=width-8/-16/-24/-32/-40·카드 오른편) / ⠿·▲·⇕ 직접 터치 드래그+되돌리기 / 여백 스크롤 후 편집 시트 / 다크 |
| `v5_ui_qa.py` (v5 UI 회귀, v6 이름 반영) | **64/64 PASS** | 요약 카드·편집/복사 시트 44px+·막대 시인성/NOW/대비·타이머·대기화면·반응형·다크 |
| `v4_qa.py` (v4 기능 회귀) | **72/72 PASS** | 상시 되돌리기 20단계·뒤 전체 당기기·빈틈 없이 위로 당기기·추천 덮어쓰기 Undo |
| `v3_regress.py` (v3 기능 회귀) | **88/88 PASS** | sticky 액션 바·복사본 추가 시트·삭제 뒤 일정 당기기·SW 즉시 갱신 |
| `main_qa.py` (v1 회귀) | **150/150 PASS** | 일정·편집·드래그·막대·타이머·잔소리·가족·대기화면 전체 |
| `back_qa.py` (v2 회귀) | **35/35 PASS** | 안드로이드 뒤로가기 레이어 스택 |
| `family_qa.py` (v1 회귀) | **34/34 PASS** | 가족 P2P 프로토콜 |
| `visual_qa.py` (v1 회귀) | **12/12 PASS** | 다크·320·가로 화면 넘침 0 · 오프라인 캐시 `haru-block-v6` |
| `live_check.py` (라이브) | **51/51 PASS** | 11파일 해시 일치 · v6 여백/그립(48px·50px·인셋 4px) + 라이브 터치 여백 스크롤(x=374, scrollY +135, 시간 변경 0) · v5·v4·v3 회귀 스모크 · SW `haru-block-v6`(옛 v1~v5 없음) · 콘솔 오류 0 |

모든 로컬 테스트 390×844(반응형은 320×568·740×360 추가)·시계 고정(2026-12-22 09:30 KST), 콘솔/페이지 오류 0. 결과 JSON: `results-v6gutter.json`, `results-v6.json`, `results-v4.json`, `results-v3reg.json`, `results-main.json`, `results-back.json`, `results-family.json`, `results-visual.json`, `results-live.json`; 로그: `run-v6gutter.log`, `run-v5ui.log`, `run-v4.log`, `run-v3reg.log`, `run-main.log`, `run-back.log`, `run-family.log`, `run-visual.log`, `run-live.log`.
(※ 로컬 v3_regress 실행 중 공유 호스트 자원 부족으로 Chromium `Target crashed`·스레드 생성 실패가 3회 발생해 재시도 후 88/88 PASS — 코드 문제 아님.)

## 주요 스크린샷 (`shots/`, read_file 육안 검수 완료)
- `v6-01-bar-gutter-evening-390.png` — 390×844 저녁 구간(사용자 스크린샷과 같은 19~21시): 오른쪽 48px 빈 여백 · footer 안 ⠿ 그립
- `v6-02-bar-gutter-now-390.png` — 390×844 진행 중(`수학 개념·원리 탐구`, `지금 36%`) · NOW 09:30 왼쪽 축 · 짧은 블록 compact
- `v6-03-bar-gutter-now-320.png` · `v6-04-bar-gutter-evening-320.png` — 320×568 좁은 화면
- `v6-05-bar-gutter-now-740x360.png` — 740×360 가로
- `v6-06-bar-gutter-dark-390.png` — 다크 모드
- `live-02b-bar-gutter.png` — 라이브 배포 화면
- 기존 회귀 스위트가 만든 `v6-*`, `v4-*`, `v3-*`, `v01~`, `f0*`, `live-*` 스크린샷도 같은 폴더에 있음.

## 배포 · 라이브 검증 (2026-12-23)
- 커밋 **`f711b36102436618e79ac90b0e44681230a254fb`** (`toheartgirl <367353236+toheartgirl@users.noreply.github.com>`, `toheartgirl/happystudy` `main` 푸시 완료).
- **라이브 해시**: 배포 파일 11종 전부 로컬 = 라이브 일치(index `660fc101…`, app `1bdf3ccb…`, sw `51bb86ac…`). Pages 빌드 `46812bb6…`(f711b36 포함) `built` 확인 — 직후 동시 커밋으로 이전 빌드 2건이 superseded(“Page build failed”)로 표시됐으나 최종 빌드가 114.7초에 정상 완료됐다.
- **`live_check.py` 51/51 PASS**: 라이브 HB.version 2.4 · 21블록 · v5 요약(0 / 5 · 62%/38%) · v6 여백 48px·⠿ 그립 50px·인셋 4px 21/21 · 라이브 터치 여백 스크롤 scrollY +135·시간 변경 0·손잡이 판정 0 · v4 기능(상시 ↩️·뒤 전체 당기기·빈틈 없이 위로 당기기·추천 Undo) · v3 회귀 · 편집 시트 터치 44px+ · 타이머 v5 · 뒤로가기 3종 · SW `haru-block-v6` 등록 & 옛 v1~v5 캐시 없음 · 콘솔 오류 0.
- **피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화**: `mini-apps/haru-block/`에 v6 파일(index.html·app.js·sw.js) 복사 후 `mini-app update` → `code: updated` (page + 9 files; `manifest.webmanifest`는 형식 정책상 제외 — 이전 버전과 동일). `mini-app pull`로 다시 받은 페이지 sha256 `660fc101278faebb…` = 원본과 일치 확인. 저장값 1개 유지. 새 seen: `pjxZp41kyTWm98uUfIB6yD-ZVoWlt1U-lvmk0jKUM1UA`.
