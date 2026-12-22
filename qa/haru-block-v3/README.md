# ⏰ 하루 블록 (Haru Block) v2.1 / `haru-block-v3` — 복사 UX 개선(복사본 추가 시트) · 삭제 시 뒤 일정 자동 당기기 · 버튼 고정 · SW 네트워크 우선 QA 기록 (2026-12-22)

**공개 PWA `https://toheartgirl.github.io/happystudy/haru-block/` · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` (⏰ alarm-clock.png)**
**로컬 검증 `v3_qa` 88/88 + `back_qa` 35/35 + 회귀 `main_qa` 150/150 · `family_qa` 34/34 · `visual_qa` 11/12(SW 이름만 v1 기대값과 다름) = 318/319 PASS · 콘솔 오류 0**

## 현정님 피드백 → v3 변경 요약
1. “복사 누르면 바로 아래 생기면서 아랫쪽 일정들이 쫙 밀리자나 ㅠㅠ” → 편집 시트의 **`복사`**는 이제 바로 꽂아 넣지 않고, 제목·길이·태그·학습 링크·메모가 채워진 **‘복사본 추가’ 시트**를 연다(`뒤 일정 자동 밀기` 기본 꺼짐 · 원하는 시간으로 고쳐 저장 · `취소` 시 무변화).
2. “그리고 그 일정 빼도 한번 내려간 일정들이 다시 안올라와 ㅜㅜ” → `뒤 일정 자동 밀기(ripple)`가 켜져 있고 삭제한 블록과 바로 뒷 블록이 맞닿아 있으면, **삭제한 길이만큼 뒤 일정을 전부 위로 당겨** 원래 시간대로 복구한다(토스트 `블록을 지우고 뒤 일정을 N분 당겼어요 [되돌리기]` · 같은 폰 미리보기/연결된 엄마·아빠 폰도 동일).
3. 추가 요청: 편집 시트 하단 액션 바(`취소 | 복사 | 삭제 | 저장`)를 **sticky + 불투명 배경**으로 고정해 짧은 화면에서도 스크롤 없이 바로 누르게.
4. 추가 요청: SW를 **앱 코드 네트워크 우선(2초 타임아웃 → 캐시 폴백)**으로 바꿔 온라인에서 앱을 열면 항상 최신 버전을 바로 받게 하고, 캐시 이름을 **`haru-block-v3`**로 올림.

## 배포 산출물 (`work/happystudy/haru-block/`)
| 파일 | 바이트 | sha256 |
|---|---:|---|
| `index.html` (CSS 인라인 + 뼈대 · sticky 액션 바 · `.copy-note`) | 56,472 | `9d7ccf4d96b712ec980acc6aeed1d27bc94703a85e942ca16dc5e9d9a2189fb4` |
| `app.js` (v2.1 · 복사본 추가 시트 · `simulateDeletePull` · 대시보드 · 뒤로가기) | 170,189 | `8a4772dc48d7179889365d894435e38ef615e0f2fb0196c185e0f6d4657a9ff5` |
| `sw.js` (캐시 **`haru-block-v3`** · 네트워크 우선 2초 · `cache:'no-store'` · 프리캐시 11파일) | 4,147 | `50af7127cc3f53ba9b9745a3676bba40308ac7a7bc259b6cdbfea0209072a93b` |
| `phrases.js` (변경 없음) | 33,509 | `263807318433fe424b75b69d62b69ed7f89009cc05824b0d4407392f929b373d` |
| `manifest.webmanifest` (변경 없음) | 1,114 | `695950c56f4a6ab04281a3a25f8db6c3b5037e67063fe5ff1161d52742069ea0` |
| `vendor/peerjs.min.js` (변경 없음) | 92,865 | `ad5d8870d1e389914f9cba8d35be313c4327c69ee0a221e482e9bf7621136fe5` |

작업 전 백업: `work/backup/20261222-haru-block-v3/` (haru-block 전체 + qa-haru-block-v2 사본)

## 1) 블록 삭제 시 뒤 일정 자동 당기기 (`simulateDeletePull` · `editDelete`)
- 편집 시트 `삭제` 클릭 시 시트의 `뒤 일정 자동 밀기` 체크(= `settings.ripple`)를 읽어 `simulateDeletePull(srcSched, origIdx, ripple)` 실행.
- 동작 조건: `ripple` 켜짐 + 삭제 블록 `idx`의 **다음 블록이 존재** + **`next.start - blockEnd(cur) <= 0`**(맞닿음/뒤로 밀려 있던 상태). 원래 빈틈이 있던 경우(`> 0`)는 사용자가 둔 빈 시간으로 보고 당기지 않음. 마지막 블록도 당길 뒤 일정 없음.
- 당김: `pull = min(cur.dur, max(0, next.start - max(0, prevEnd)))` → 삭제 위치 이후 모든 블록의 `start = clamp(start - pull, 0, 1439)` (최소 0 클램프 · 앞 블록 끝과 겹치지 않게 클램프 · 내부 간격 유지).
- 토스트: 당겼으면 **`블록을 지우고 뒤 일정을 N분 당겼어요` + `[되돌리기]`**, 아니면 기존 **`블록을 삭제했어요` + `[되돌리기]`**. `pushUndo` 스냅샷으로 되돌리기 가능.
- `ripple` 꺼짐: 기존처럼 해당 블록만 삭제하고 뒤 일정은 그대로.
- 대시보드: `parentLocal`(같은 폰 미리보기)도 `undoToast(message + ' · ‘아이 폰’으로 바꾸면 그대로 보여요')` + `doUndo`가 가족 탭도 다시 그림. `parentRemote`(연결된 엄마·아빠 폰)는 `edit` 메시지로 당겨진 일정을 아이 폰에 즉시 반영하고 부모 토스트에 `메시지 · 아이 폰에 바로 보냈어요 ✓` 표시(아이 폰은 기존처럼 `👩 엄마·아빠가 시간표를 바꿨어요 [되돌리기]`).

## 2) 복사 UX 개선 — ‘복사본 추가’ 시트 (`editCopy` → `isCopy`)
- 편집 시트에서 **`복사`**를 누르면: 원본은 그대로 두고(저장 전 편집 내용도 원본에 반영하지 않음), 같은 시트가 **복사본 추가 시트**로 바뀐다(히스토리 겹 변화 없음 → 뒤로가기 1회로 시트만 닫힘).
- 상단에 1줄 안내: **`복사한 일정이에요 — 원하는 시간을 골라 저장하세요`** (`.copy-note`, 스크롤 없이 보이는 최상단).
- 기본값: 제목·길이(`dur`)·태그(`tag`)·학습 링크(`link`)·메모(`memo`)는 편집 중이던 내용 그대로, 시작 시각은 **`blockEnd(cur)`**, 24:00을 넘으면 끝을 24:00에 맞춰 시작을 당김(`cstart = 1440 - dur`, 예: 취침 630분 → 13:30–24:00), `clamp(cstart, 0, 1439)`.
- **`뒤 일정 자동 밀기`는 기본 꺼짐(`unchecked`)** — 복사본 시트의 체크는 그 저장 1회에만 적용하고 전역 `settings.ripple`은 건드리지 않는다. 체크하고 저장하면 겹치는 바로 뒷 일정부터 밀어 넣는다(같은 시각 블록보다 앞에 정렬 삽입 → 바로 뒤 삽입).
- 버튼: `취소 | 저장` (복사본 시트에는 복사·삭제 없음). `저장` 시 `uid('copy')` 새 id로 시작 시각 순서에 끼워 넣고 **`블록을 복사했어요` + `[되돌리기]`** 토스트. `취소`·뒤로가기는 아무 변화 없음.
- 대시보드(`parentLocal` / `parentRemote`)에서도 같은 복사본 시트·저장·삭제 당김 동작.

## 3) 편집 시트 하단 액션 바 고정 (`index.html` CSS)
- `.edit-sheet{padding-bottom:0}` + `.edit-sheet .sheet-actions{position:sticky;bottom:0;z-index:3;margin:12px -18px 0;padding:10px 18px calc(12px + env(safe-area-inset-bottom));background:var(--card);border-top:1px solid var(--line);box-shadow:...}`
- 390×844·360×640 모두 `scrollTop=0`에서 `취소 | 복사 | 삭제 | 저장`(복사본 시트는 `취소 | 저장`) 4버튼이 뷰포트 안에 있고 `elementFromPoint` 히트 정상(가려짐 0). 맨 아래 스크롤 시에도 버튼 고정되며 메모 입력칸이 바 위에 온전히 보임.

## 4) SW 즉시 갱신 (`sw.js` · 캐시 `haru-block-v3`)
- `networkFirst(req, cacheKey)`: **2초 타임아웃 → 실패/지연 시 캐시 폴백**, 성공 시 응답을 그대로 주고 캐시 갱신. `fetch(req, {cache:'no-store'})`로 브라우저 HTTP 캐시(GitHub Pages max-age 등)를 건너뛰고 진짜 네트워크에서 최신 파일을 받는다.
- 네트워크 우선 대상: **페이지 이동**, **`index.html`·`app.js`·`phrases.js`**(`CODE_KEYS`, `BASE` 포함).
- 캐시 우선 유지: 그 밖의 같은 출처 파일(**폰트·아이콘·`vendor/peerjs.min.js`** 등)은 기존처럼 캐시 먼저 + 뒤에서 갱신.
- `CACHE = 'haru-block-v3'`, activate 시 새 캐시가 준비된 뒤에만 옛 `haru-block*` 캐시 삭제. 프리캐시 11파일 유지.
- 기능 검증(임시 사본 + 별도 서버): ① app.js 갱신 후 새로 열면 즉시 새 코드 실행(8.03) ② 서버 3초 지연 시 ~2.05초에 직전 캐시 버전으로 열림(8.05) ③ 지연 응답 도착 후 캐시가 최신으로 갱신(8.06) ④ peerjs는 파일이 바뀌어도 첫 fetch가 캐시본(8.08).

## 5) 기존 v2 규칙 유지 (회귀 없음)
- 시간표 막대 `▲ 시작` · `⠿ 이동` · `⇕ 길이` / 줄임 시 바로 뒷 블록만 흡수(끝 고정) / 안드로이드 뒤로가기 popstate 스택 / 가족 연결(PeerJS 6자리 코드) 모두 유지 — `v3_qa` 6그룹 + `back_qa` 35/35 + `main_qa` 150/150 + `family_qa` 34/34 PASS.

## 검증 결과
| 스위트 | 결과 | 내용 |
|---|---|---|
| `v3_qa.py` (신규) | **88/88 PASS** | 1 sticky 액션 바(390×844·360×640·스크롤 없이·히트) / 2 복사 UX(복사본 시트·안내·내용 그대로·기본 꺼짐·시간 바꿔 저장·뒤 안 밀림·취소 무변화·뒤로가기·24:00 클램프) / 3 복사 ripple 저장→뒤 40분 밀림→복사본 삭제→복귀 40분+Undo / 4 삭제 규칙(ripple OFF·연속 15분·빈틈·마지막·0/겹침 클램프) / 5 대시보드 parentLocal·parentRemote(연결·복사·삭제·되돌리기) / 6 v2 회귀(⠿·▲·⇕ 흡수) / 7 정적 파일 / 8 SW 기능(네트워크 우선·2초 폴백·캐시 갱신·peerjs 캐시 우선) |
| `back_qa.py` (v2 계승) | **35/35 PASS** | 안드로이드 뒤로가기 스택 회귀 (모달만/탭→일정/막대→카드/루트 2회) |
| `main_qa.py` (v1 회귀) | **150/150 PASS** | 기존 일정·편집·드래그·막대·타이머·잔소리·가족·대기화면 전체 |
| `family_qa.py` (v1 회귀) | **34/34 PASS** | 가족 P2P 프로토콜 |
| `visual_qa.py` (v1 회귀) | **11/12** | V.07만 실패: v1 테스트가 캐시 이름 `haru-block-v1` 을 기대하지만 실제는 `haru-block-v3`(의도된 변경) |

모든 신규 테스트 390×844 뷰포트 기준, 콘솔/페이지 오류 0. 결과 JSON: `results-v3.json`, `results-back.json`, 로그: `run-v3.log`, `run-back.log`, `run-main.log`, `run-family.log`, `run-visual.log`.

## 주요 스크린샷 (`shots/`)
- `v3-01-edit-sticky-top.png` — 편집 시트 맨 위(스크롤 0)에서 바로 보이는 하단 고정 `취소 | 복사 | 삭제 | 저장`
- `v3-02-edit-sticky-bottom.png` — 맨 아래 스크롤 시에도 고정된 액션 바·메모/밀기 체크 온전히 보임
- `v3-03-edit-sticky-short-360x640.png` — 짧은 화면 360×640에서도 스크롤 없이 버튼 4개
- `v3-04-copy-sheet.png` — ‘복사본 추가’ 시트(안내 1줄·내용 그대로·시작 09:05·뒤 일정 밀기 꺼짐·`취소 | 저장`)
- `v3-04b-copy-sheet-time-changed.png` — 시작 10:00으로 고쳐 저장 전
- `v3-05-copy-saved-off.png` — 10:00에 복사본 추가·뒤 일정 그대로·`블록을 복사했어요 [되돌리기]`
- `v3-06-copy-ripple-pushed.png` — ripple 체크 저장 → 09:05 복사본·수학 개념 09:45(`뒤 일정 +40분`)·토스트
- `v3-07-delete-pulled.png` — 복사본 삭제 → `블록을 지우고 뒤 일정을 40분 당겼어요 [되돌리기]`·개념 09:05 복귀
- `v3-08-delete-pull-15min.png` — 방 정리(15분) 삭제 → 뒤 일정 15분 당김
- `v3-09-parentlocal-copied.png` / `v3-10-parentlocal-delete-pull.png` — 엄마·아빠 폰 같은 폰 미리보기
- `v3-11-parentremote-copied.png` / `v3-12-parentremote-kid-deleted.png` — 연결된 엄마 폰 → 아이 폰 반영
- `v3-13-bar-handles.png` / `v3-14-move-preview.png` / `v3-15-top-pull.png` — v2 막대 회귀
- `live-01-schedule.png` · `live-02-bar.png` · `live-03-edit-sticky.png` · `live-04-copy-sheet.png` · `live-05-copy-saved.png` · `live-06-delete-pulled.png` · `live-07-back-toast.png` — 라이브 배포 화면

## 배포 · 라이브 검증 (2026-12-22)
- 커밋 **`d77afa8`** (`toheartgirl <367353236+toheartgirl@users.noreply.github.com>`, `toheartgirl/happystudy` `main` 푸시 완료).
- **라이브 해시**: 배포 파일 11종 전부 로컬 = 라이브 일치 (index.html `9d7ccf4d…` · app.js `8a4772dc…` · sw.js `50af7127…` · phrases.js `26380731…` · manifest `695950c5…` · peerjs `ad5d8870…` · 아이콘 3종 · 폰트 2종).
- **`live_check.py` 29/29 PASS**: 라이브 HB.version 2.1 · 수학 5시간 10분/21블록 · 막대 손잡이 3종(v2 회귀) · 편집 시트 하단 액션 바 sticky(스크롤 0에서 4버튼 뷰포트 안·히트 정상) · 복사 → 복사본 추가 시트(안내 1줄·내용 그대로·시작 09:05·ripple 기본 꺼짐·취소|저장·21블록 유지) · 취소 무변화 · ripple 체크 복사 저장(09:05 복사본·개념 09:45·취침 21:40·`블록을 복사했어요 [되돌리기]`) · 복사본 삭제(`블록을 지우고 뒤 일정을 40분 당겼어요 [되돌리기]`·개념 09:05 복귀) · 되돌리기 22블록 복원 · 뒤로가기(막대→카드, 타이머→일정, 루트 토스트) · 타이머·잔소리 스모크 · **SW `haru-block-v3` 등록 & 옛 `haru-block-v1/v2` 캐시 없음** · 콘솔 오류 0.
- **피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화**: `mini-apps/haru-block/`에 v3 파일 복사 후 `mini-app update` → `code: updated` (page + 9 files: app.js·phrases.js·sw.js·vendor/peerjs.min.js·fonts 2·icons 3; `manifest.webmanifest`는 형식 정책상 제외 — v1·v2와 동일). 다시 `mini-app pull` 한 페이지 sha256 `9d7ccf4d…` = 원본과 일치 확인. 새 seen: `pjxZp41kyTWm98uUfIB6yDySE6csxPUgHjiSqV2J23W8`.
