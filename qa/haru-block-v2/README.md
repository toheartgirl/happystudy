# ⏰ 하루 블록 (Haru Block) v2 — 시간표 막대 블록 이동 · 시작시간 당기기 · 블록 복사 · 뒤로가기 · 줄면 뒷일정 흡수 QA 기록 (2026-12-22)

**공개 PWA `https://toheartgirl.github.io/happystudy/haru-block/` · 피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` (⏰ alarm-clock.png)**
**로컬 검증 `v2_qa` 89/89 + `back_qa` 35/35 + 회귀 `main_qa` 150/150 · `family_qa` 34/34 · `visual_qa` 11/12(SW 이름만 v1 기대값과 다름) = 386/387 PASS · 콘솔 오류 0**

## 현정님 피드백 → v2 변경 요약
1. “스케줄 위치를 아예 옮긴다거나 시작시간 당기기 위로 당기는건 안되네?” → 시간표 막대 `.tl-block`을 **4영역 그리드**로 다시 짜고
   상단 **`▲ 시작`**(`startTopResizeDrag`), 오른쪽 **`⠿ 이동`**(`startBarMoveDrag`), 하단 기존 **`⇕ 길이`**(`startLenDrag`) 세 손잡이를 붙였다.
   상단 `.bar-hint`는 `▲ 시작 · ⠿ 이동 · ⇕ 길이`.
2. “뒤로 가기 누르면 꺼져 ㅠㅠ” → **안드로이드 뒤로가기(popstate)** 레이어 스택 추가.
3. “복사하기 기능도 있으면 좋겠어. 휴식 같은 하루에 여러 번 하는 일정도 있으니” → 빠른 편집 시트 하단에 **`복사`** 버튼.
4. “앞쪽 일정 시간이 줄어들면(끝나는 시간이 빨라지면) 바로 뒷일정 시작시간은 자동으로 빨라지는거야. 전체 일정을 당기지 말고 바로 뒷 일정 시간이 길어지는거”
   → 길이 손잡이/편집 시트에서 줄일 때 **바로 뒷 블록만 시작을 당기고 길이로 흡수(끝 고정)**, i+2 이후는 그대로.

## 배포 산출물 (`work/happystudy/haru-block/`)
| 파일 | 바이트 | sha256 |
|---|---:|---|
| `index.html` (CSS 인라인 + 뼈대) | 55,919 | `57da145cb85fcadbff71ce99f43cb4160801fb13b556e11be4665c217f1a546f` |
| `app.js` (일정·드래그·막대·타이머·잔소리·녹음·가족 P2P·대기화면·뒤로가기) | 168,692 | `c94473990e29fc94efd81e65acbdb7a593b0aad0dca5ba077de964c019643a9f` |
| `sw.js` (서비스워커 캐시 **`haru-block-v2`** · 프리캐시 11파일 · 옛 haru-block 캐시 정리) | 3,174 | `da925892007cc1a0c5e528f6a34a0a3711662281595e004b802d7baf4556f494` |
| `phrases.js` (변경 없음) | 33,509 | `263807318433fe424b75b69d62b69ed7f89009cc05824b0d4407392f929b373d` |
| `manifest.webmanifest` (변경 없음) | 1,114 | `695950c56f4a6ab04281a3a25f8db6c3b5037e67063fe5ff1161d52742069ea0` |
| `vendor/peerjs.min.js` (변경 없음) | 92,865 | `ad5d8870d1e389914f9cba8d35be313c4327c69ee0a221e482e9bf7621136fe5` |

작업 전 백업: `work/backup/20261222-haru-block-v2/` (haru-block 전체 + qa-haru-block-v1 사본)

## 1) 시간표 막대 손잡이 3종 (작은 15분 블록 배려)
- `.tl-block` = `grid-template-columns: minmax(0,1fr) 38px; grid-template-rows: 22px minmax(0,1fr) 32px`
  - row1 col1 **`.tl-top-handle`** (`▲ 시작`, 22px 높이·가로 전체, `touch-action:none`, `cursor:ns-resize`)
  - col2 row1~2 **`.tl-move-handle`** (`⠿`, 38px 폭 × 58px 높이→긴 블록은 더 길게, `touch-action:none`, `cursor:grab`)
  - row3 전체 **`.len-handle`** (`⇕ 길이`, 32px, `touch-action:none`)
  - row2 col1 **`.tl-info`** (편집 탭, `touch-action:pan-y`, 세로 스크롤 유지)
- 최소 높이 15분 블록(92px)에서도 22 + 35 + 32 = 89px(테두리 3px) 로 네 영역이 겹치지 않음 — 21개 블록 전부에서 `elementFromPoint` 히트 정상·겹침 0·제목/시각줄 잘림 0 (`1.04`, `1.05`).
- 드래그 중 `#dragGhost` 배지: 위쪽 가장자리에서는 손가락 아래(`.drag-ghost.below`), 보통은 위에 뜬다. 안내 배지는 `.gnote` 칩.

## 2) `⠿ 이동` 동작 규칙 (`startBarMoveDrag` · `simulateMove`)
- 손가락 밑 **시각의 변화량**만큼 시작 시각을 5분 단위로 옮긴다(길이 `dur` 유지, 드래그 시작 시점 레이아웃 기준).
- 놓을 때 시작 시각 순으로 자동 재정렬.
- **ripple(뒤 일정 밀기) 켜짐 — 놓은 자리가 우선**: 내 블록이 `wantStart`를 차지하고, 그 자리에 걸린(시작은 앞이지만 끝이 `wantStart`를 넘는) 블록은 내 뒤로 넘어가며, 뒤로 겹치는 블록들은 겹친 만큼 함께 밀린다. 배지: `뒤 일정 +N분`.
- **ripple 꺼짐 — 빈자리에만**: 앞 블록과 겹치면 그 블록 끝에 붙고(`앞 블록 뒤에 붙음`), 다음 블록과 겹치면 다음 블록 앞에서 멈춤. 끼울 자리가 없으면 제자리 유지 + `⛔ 자리가 좁아 멈춤`.
- 화면 가장자리(위 150px/아래 130px)로 끌면 자동 스크롤. 드래그 중 미리보기는 `paintBarPreview`가 블록 위치·높이·**시각줄 텍스트**·눈금·지금선·전체 높이를 실시간 갱신.
- 놓으면 `pushUndo` + `saveSched` + `renderSchedule` + Undo 토스트 `블록을 옮겼어요 · 제목 HH:MM–HH:MM` (6.5초).
- `computeRange`: 첫 블록이 06:00 전이면 00:00–24:00, 블록이 22:00 뒤로 밀리면 06:00–24:00 로 자동 확장(기본은 06:00–22:00 유지).

## 3) `▲ 시작` 동작 규칙 (`startTopResizeDrag` · `simulateTopResize`)
- 종료 시각 고정, 시작만 5분 단위로 이동(위로 당기면 시작 빨라지고 길이 증가, 아래로 당기면 길이 감소, **최소 5분** `최소 5분` 배지).
- 위로 당기다 앞 블록과 겹칠 때:
  - **ripple 켜짐**: 앞 블록들을 **같은 만큼 함께 위로** 당김(간격 유지). 첫 블록이 **00:00에 닿으면** 거기서 멈추고 `⛔ 00:00 한계` 배지 + `앞 일정 함께 -N분` 배지.
  - **ripple 꺼짐**: 앞 블록 끝에서 멈춤 + `⛔ 앞 일정에 막혀 멈춤` 배지.
- 놓으면 Undo 토스트 `시작 시간을 바꿨어요 · 제목 HH:MM–HH:MM`.

## 4) 앞 일정이 줄면 바로 뒷일정만 흡수 (`absorbShrinkIntoNext`)
- 적용: **`simulateResize`(아래쪽 `⇕ 길이` 드래그)** 와 **편집 시트 저장(기존 블록)** — `ripple` 켜짐일 때만.
- 조건: `newEnd < oldEnd` 이고 **바로 뒷 블록 `i+1` 존재**, 그리고 원래 `next.start - oldEnd <= 0`(맞닿아 있던 연속 일정).
  → `nextEnd = next.start + next.dur` 고정, `next.start = newEnd`, `next.dur = nextEnd - newEnd`. **`i+2` 이후는 절대 건드리지 않음.**
- 원래 빈틈이 있던 경우(`next.start - oldEnd > 0`)는 사용자가 둔 빈 시간으로 보고 **흡수하지 않음**(빈틈이 줄어든 만큼만 늘어남).
- 안전장치: `next.dur`는 5~1440분으로 클램프. 자정을 넘는 `취침`(21:00–다음 날 07:30, 1890)도 `nextEnd` 기준으로 `start`만 당겨 `dur`가 커짐(1260→1245 이면 dur 645, 합 1890 유지, 1440 이하). 다음 블록이 없으면 그 블록만 줄어든다.
- 늘릴 때(overflow>0)는 기존처럼 ripple 이면 뒤 블록을 함께 밀고(`뒤 일정 +N분`), 꺼짐이면 다음 블록 시작에서 멈춤.
- 줄이는 드래그 중 다시 늘리면 매 프레임 `simulateResize(sched0, idx, ...)` 기준이라 미리보기가 원래대로 복원된다(놓아도 변화 없음 → Undo 토스트 없음).
- 줄일 때 배지: `뒤 일정 흡수 +N분`.

## 5) 블록 복사 (`openEditSheet` 하단 `복사`)
- 편집 시트 하단 버튼: `취소 | 복사(btn-soft) | 삭제(btn-danger-soft) | 저장(btn-primary)`. 새 블록 추가 시트에서는 복사/삭제 버튼 없음.
- `복사` 클릭: `cur = Object.assign({}, newSched[origIdx], form)` 에서 제목·길이(`dur`)·태그(`tag`)·링크(`link`)·메모(`memo`)를 그대로, **새 id `uid('copy')`** 로 복제해 `blockEnd(cur)` 시각(원래 블록 바로 뒤)에 삽입.
- `ripple` 켜짐: 복제 블록이 다음 블록과 겹치면 뒤 일정을 겹친 만큼 함께 밀기. 꺼짐: 밀지 않고 그대로 삽입(사용자가 바로 이동/조절).
- **24:00 클램프**: `cstart + dur > 1440` 이면 `cstart = max(0, 1440 - dur)` 로 당겨 끝을 24:00에 맞춤(예: 취침 630분 복사 → 13:30–24:00). `cstart < cur.start` 로 당겨진 경우만 시작 순 위치에 정렬 삽입.
- 저장은 기존 **`commitSchedule(mode, newSched, '블록을 복사했어요', ctx)`** → 아이 화면은 Undo 토스트 “블록을 복사했어요 [되돌리기]”, 같은 폰 미리보기(`parentLocal`)·연결된 엄마·아빠 폰(`parentRemote` → `edit` 메시지로 아이 폰 즉시 반영)에서도 동일 동작.

## 6) 안드로이드 뒤로가기 (`history.pushState` / `popstate`) — 단일 스택
- `navLayers() = modalStack.length + (S.tab !== 'schedule' ? 1 : 0) + (S.tab==='schedule' && S.view==='bar' ? 1 : 0)`
- 히스토리 깊이 `navDepth` = 겹 수 + 1(루트 보호 센티넬). 상태가 바뀔 때마다 `navSync()`(microtask)가 `pushState({hbNav})` / `history.go(-n)`+`navSkip` 으로 깊이를 맞춤. 새로고침 시 `history.state.hbNav` 를 이어받아 정리.
- `popstate`: ① 모달·시트(편집·추천 일과·별점·링크·보호자 잠금·녹음·메뉴 등) — **맨 위 모달 하나만** 닫힘(중첩 시 위에서부터 하나씩). ② 모달 없이 `타이머/잔소리/가족/대기화면` 탭 → **일정 탭**. ③ 일정 탭 `시간표 막대` → **카드 목록**(`카드 목록으로 돌아왔어요` 토스트). ④ 루트 → `한 번 더 누르면 종료돼요` 토스트(2초) + 센티넬 재장착(바로 종료 안 됨). 2초 안에 다시 누르면 `history.back()` — 브라우저 탭이면 이전 페이지로 나가고, 설치 PWA 처럼 더 이전 항목이 없으면 루트에 안전하게 머문다(그 다음 시스템 뒤로가기에 종료).
- 디버그: `HB.navState()` → `{depth, skip, layers, rootExitAt, modals, tab, view}` (불변식 `depth === layers + 1`, `skip === 0`).

## 검증 결과
| 스위트 | 결과 | 내용 |
|---|---|---|
| `v2_qa.py` (신규) | **89/89 PASS** | 1 정적·손잡이 히트 21블록 / 2 ⠿ 이동(아래·위·Undo) / 3 ▲ 시작 당기기(ripple ON·OFF·00:00) / 4 ▲ 아래로 줄이기·최소 5분 / 5 ⇕ 늘리기 ripple / 6 작은 15분 블록(편집 탭·휠 스크롤·⠿·▲·⇕) / 7 00:00 한계(첫 블록 클램프·함께 당기다 한계) / 8 가장자리 자동 스크롤 / 9 카드 목록 아래·위 끌기 / 11 복사(시트 하단 버튼·내용·id·ripple·Undo·ripple OFF·24:00 클램프·대시보드) / 12 줄면 뒷일정 흡수(드래그·되돌리기 복원·gap>0 예외·편집 시트·ripple OFF·자정 넘는 취침·마지막 블록) / 10 정적 |
| `back_qa.py` (신규) | **35/35 PASS** | 루트 보호 2회 + 2초 만료, 편집·추천 일과·별점·링크·메뉴+게이트(중첩)·녹음 시트 → 뒤로가기 = 모달만, 버튼으로 닫을 때 히스토리 정리, 타이머·가족·대기화면·잔소리 탭 → 일정, 잔소리+모달 → 모달만 → 일정, 막대 보기 → 카드 → 루트 토스트, depth 불변식, 콘솔 0 |
| `main_qa.py` (v1 회귀) | **150/150 PASS** | 기존 일정·드래그·막대·타이머·잔소리·가족·대기화면 전체 (콘솔 오류 0) |
| `family_qa.py` (v1 회귀) | **34/34 PASS** | 가족 P2P 프로토콜 |
| `visual_qa.py` (v1 회귀) | **11/12** | V.07만 실패: v1 테스트가 캐시 이름 `haru-block-v1` 을 기대하지만 실제는 `haru-block-v2`(의도된 변경) |

모든 신규 테스트 390×844 뷰포트, 콘솔/페이지 오류 0. 결과 JSON: `results-v2.json`, `results-back.json`, `run-main.log`, `run-family.log`, `run-visual.log`.

## 주요 스크린샷 (`shots/`)
- `v2-01-small-block-handles.png` — 15분 블록 포함 ▲ 시작·⠿ 이동·⇕ 길이 배치
- `v2-02b-move-down-preview.png` — ⠿ 이동 드래그 중 `08:35 – 08:50 · 15분 · 뒤 일정 +25분`
- `v2-04b-top-pull-preview.png` — ▲ 위로 당기기 `08:10 – 09:05 · 55분 · 앞 일정 함께 -15분`
- `v2-05-top-blocked.png` — ripple OFF `⛔ 앞 일정에 막혀 멈춤`
- `v2-06b-top-shrink-preview.png` / `v2-07-len-drag.png` — ▲ 아래로 줄이기 · ⇕ 늘리기
- `v2-11-early-range-preview.png`, `v2-12-top-0000-limit.png` — 00:00 한계
- `v2-13-autoscroll.png`, `v2-14-card-drag-down.png`
- `v2-15-edit-copy-button.png` — 편집 시트 하단 `취소 | 복사 | 삭제 | 저장`
- `v2-16-copied-card.png` — 복사 직후 09:05–09:45 복제 카드 + `블록을 복사했어요 [되돌리기]`
- `v2-17-shrink-absorb-preview.png` — 연산 08:25–08:45 20분 · 수학 개념 실시간 08:45–10:15 1시간 30분 · `뒤 일정 흡수 +20분`
- `v2-18-shrink-drag-restore-step1.png` — 줄였다 되돌리기 미리보기
- `v2-19-edit-shrink-sheet.png` — 편집 시트에서 길이 줄이기
- `v2-20-back-root-toast.png` — 루트 뒤로가기 `한 번 더 누르면 종료돼요`
- `v2-21-back-nested-gate.png` — 메뉴 시트 위 보호자 잠금(뒤로가기 1회=게이트만 닫힘)
- `v2-22-back-bar-to-cards.png` — 막대 보기 뒤로가기 → 카드 목록

## 배포 · 라이브 검증 (2026-12-22)
- 커밋 **`d121e5f`** (`toheartgirl <367353236+toheartgirl@users.noreply.github.com>`, `toheartgirl/happystudy` `main` 푸시 완료).
- **라이브 해시**: 배포 파일 11종 전부 로컬 = 라이브 일치 (index.html `57da145c…` · app.js `c9447399…` · sw.js `da925892…` · phrases.js `26380731…` · manifest `695950c5…` · peerjs `ad5d8870…` · 아이콘 3종 · 폰트 2종).
- **`live_check.py` 26/26 PASS**: 라이브 페이지 HB.version 2.0 · 막대 손잡이 3종/힌트 · 편집 시트 복사 → 09:05 복제(새 id `copy…`, 개념 +40분) + Undo · 뒤로가기(막대→카드, 타이머→일정, 루트 토스트 “한 번 더 누르면 종료돼요”) · 타이머·잔소리 스모크 · **SW `haru-block-v2` 등록 & 옛 `haru-block-v1` 캐시 삭제** · 콘솔 오류 0. 스크린샷 `shots/live-01-schedule.png`, `live-02-bar-v2.png`, `live-03-copied.png`, `live-04-back-toast.png`.
- **피클 미니앱 `8f1669e3-5932-4d69-bdf2-e51f201eb20f` 동기화**: `mini-apps/haru-block/`에 v2 파일 복사 후 `mini-app update` → `code: updated` (page + 9 files: app.js·phrases.js·sw.js·vendor/peerjs.min.js·fonts 2·icons 3; `manifest.webmanifest`는 형식 정책상 제외 — v1과 동일). 다시 `mini-app pull` 한 페이지 sha256 `57da145c…` = 원본과 일치 확인. 새 seen: `pjxZp41kyTWm98uUfIB6yD9eZRE-V3kcXge5iN2E2wIY`.

