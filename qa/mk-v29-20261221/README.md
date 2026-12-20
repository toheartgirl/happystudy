# 중학 국어 v29 검증 — 이슈 #6 Codex v28 재검수 R28-01~06 + 가로 568×320

- 대상: `middle-korean/index.html` (v29, 1,303,397 B, SHA-256 `fa39fd6c5da02b00f6ce93bf30ac701a1c9480f1b8241b147a5af3521ba334ae`), `middle-korean/sw.js` (`middle-korean-v29`, 4,537 B, SHA-256 `f60204fc872ceceb0c477f74b254d8ecbe1c82057e14e6bbbae23cc5ea1e17e9`)
- 공개 커밋: `c1e79a0` (toheartgirl/happystudy main, author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`)
- 피클 미니앱 `c2d10684-33c0-4ae8-9370-5db1a95b01b6` v29 동기화(풀백 SHA-256 `e870b9777b2596cd6a0019af4bce42681353cf9ae9072f9f6b1486313cd283e0` 일치, 저장값 6건 보존, 테스트 리모컨은 미니앱에만 있고 공개 PWA 0건)
- 라이브: https://toheartgirl.github.io/happystudy/middle-korean/ — index `fa39fd6c…` 1,303,397 B, sw `f60204fc…` 로컬과 해시 일치
- 백업: `work/backup/20261221-mk-v29/` (v28 index.html · sw.js · miniapp-index.html)

## 실행

- 신규(R28): `test_v29_new.py` — 로컬 서버(8892, 루트 `/workspace/work`) 또는 `MK_URL` 라이브, R28-04는 격리 서버 8896에서 v28 백업→v29 로컬 파일 업데이트 실험
- v28에서 이어온 신규/회귀: `test_v29.py`(R27-01~04·MK-05/08/10·v29에서는 v28 회귀), `test_v29_regress.py`(MK-01~04·R26-01~03·MK-06/07/09·REGRESS·OFFLINE)
- 환경: Playwright(headless Chromium), `LD_LIBRARY_PATH=/workspace/work/qa-browser-libs/root/usr/lib/x86_64-linux-gnu`
- 예: `python3 test_v29_new.py` / `MK_URL=https://toheartgirl.github.io/happystudy/middle-korean/ MK_TAG=live python3 test_v29_new.py quota`

## 결과

- 로컬 **531/531 PASS** — 회귀 219/219(`results-local-v29-regress.json`) + R27/MK 174/174(`results-local-v29-r27.json`) + R28 신규 138/138(`results-local-v29-r28.json`)
- 라이브 **519/519 PASS** — 회귀 219/219(`results-live-v29-regress.json`) + R27/MK 174/174(`results-live-v29-r27.json`) + R28 신규 126/126(`results-live-v29-r28.json`; R28-04 격리 12건은 로컬 전용이라 제외)
- 콘솔 오류·페이지 예외 0건(헤드리스 AudioContext 메시지 제외)

| 그룹 | 검사 수 | 내용 |
|---|---:|---|
| R28-01/03 | 19 | v15 발문에 회복 상황 명시('아픈 몸이 회복되어 다시 건강해졌다는 뜻으로 쓸 때…'), 단일 정답 ④, 해설이 났다·나았다 뜻 차이 설명, 은행에 v15 1개(단원·시험·복습 공용 객체). 단원 UI 7번째 v15 발문·③ 오답 처리·6/7, 오답 노트 복습 UI 같은 발문·④ 정답·1/1. g30 why '이 문장에서 "좋다"의 주어는 "날씨가"입니다…' 조사 경계 확인·`.ul` 유지, g09 '빨간은'→'"빨간"은' likewise |
| R28-02 | 10 | 품사 g01만 오답(4/5·[g01]) → 문장 성분 g06만 오답(4/5·[g01,g06]) → 결과의 '틀린 문제 다시'로 g06만 풀어 1/1 → 문구에 '완전히 비웠' 없이 남은 1문항 안내·저장소 g01 유지·재접속에도 g01 남음 → 오답 노트 전체(g01) 다시 맞힘 → '오답 노트를 완전히 비웠습니다' + 오답 0 |
| R28-05/06 | 88 | 수동·자동 × 여유 0·95·6,000 각각 + 수동 2탭 × 0·95·6,000 + 자동 2탭 동시 만료 × 0·95·6,000. 0·95에서 수동 제출은 2/45·저장 실패 경고·진행본 pending 유지, 자동 만료는 부분 쓰기 0·답안 유지, 6,000은 즉시 정상 저장. 공간 복구 후 새로고침 2회(두 탭 각각 2회) 모두 `[정답 2, 장부 1, 진도 3, 오답 1, 시도 3, 정답 2]`로 정확히 1회 집계. 2탭 동시 자동 만료도 1회만 채점 |
| R28-06 부분 복구 | 5 | 저장 쓰기 도중 `mid_kor_exam_graded`에서 QuotaExceededError를 인위적으로 1회 발생 → journal(진행본·prev)과 진도 일부만 저장·장부/결과 없음 확인 → 다음 새로고침에서 journal.prev 기준 절대값으로 복구해 중복 없이 `[2,1,3,1,3,2]`, 다시 새로고침도 동일 |
| R28-04 | 12 | 격리 서버 8896: v28 캐시로 시작 → v29 worker install·activate 중 index.html에만 503 두 번 → v29 캐시에 index 없음·기존 v28 캐시 유지 확인 → 오프라인 새로고침이 대체 문서(루트 BASE HTML/이전 캐시)로 200 열림·3답과 시작 시각 유지·Q4 이어 풀기·타이머 동작 → 온라인 재방문 시 v29에 index 저장·구 v28 캐시 정리 → 다시 오프라인 200 |
| 가로 568×320 | 4 | 고1 11월 지문 문항에서 스크롤 없이(`scrollY=0`) 지문 첫 줄(187~202px)이 하단 버튼바(274px) 위에 보임, 가로 넘침 없음(568=568). `shots/landscape-568x320-v29.png` |
| 회귀 | 219 | MK-01~04, R26-01~03, MK-06/07/09, REGRESS, OFFLINE(`middle-korean-v29` 캐시·구 v28 제거) — 구 v28 스위트 그대로(v29 캐시명만 갱신) |
| R27·MK 회귀 | 174 | R27-01 35 · R27-02 32 · R27-03 28 · R27-04 21 · MK-05 15 · MK-08 30 · MK-10 13 |

## 수정 요약

- **R28-05·06 저장 실패**: `lsSetOk/lsDelOk`로 성공 여부를 받고, `storageBatchFits`가 배치 저장 전 필요한 여유를 확인(모자라면 아무것도 쓰지 않음). `commitExamResult`는 ① `EXAM_KEY`에 `journal.prev`(잠금 안 기준 진행 스냅샷)를 먼저 기록 → ② 진도 9키를 `prev` 기준 절대값으로 덮어쓰기 → ③ 장부 → ④ 결과 → ⑤ 안내 순으로 쓰고 전부 읽어 검증한 뒤에만 진행본을 삭제한다. 수동 제출 실패 시 답안을 더 짧은 '제출 대기(pendingSubmit)' 레코드로 남겨 공간 확보 뒤 재접속·재시도에서 같은 목표로 복구(중복 0). 자동 만료 실패 시 진행본을 그대로 두고 다음 접속에서 재시도. 홈/결과 화면에서 공간 부족을 안내.
- **R28-01**: v15 발문을 회복 상황으로 명시, why/note에 '났다(나다: 병이 생기다)'와 '나았다(낫다)' 차이 추가. 정답 위치 ④ 유지. g09·g30 해설의 조사 경계도 함께 명확히.
- **R28-02**: `finish()`의 오답 노트 만점 문구는 `wrongItems().length === 0`일 때만 '완전히 비웠습니다', 남아 있으면 '이번에 푼 문항은 모두 맞혔어요. 오답 노트에 N문항이 남아 있어요.'
- **R28-03**: g30 why를 `이 문장에서 "좋다"의 주어는 "<span class="ul">날씨가</span>"입니다. 오늘은 서술어가 언제인지를 알려 주는 부사어다.`로 교체.
- **R28-04**: sw `middle-korean-v29` — `cacheCoreOk`로 새 캐시의 `index.html` 저장을 확인한 뒤에만 구 캐시 삭제. install/activate/fetch 탐색에서 실패·비정상 응답이면 현재/이전 캐시의 `index.html` 또는 루트 `BASE` HTML로 연다. 온라인 탐색으로 index가 저장되면 그때 구 캐시 정리.
- **가로 568×320**: `@media (orientation: landscape) and (max-height: 430px)`에서 상단 여백·헤더·지문 카드 패딩·글자 크기를 줄여 지문 첫 줄이 스크롤 없이 보이게 함.

## 증거

- `test_v29.py`, `test_v29_regress.py`, `test_v29_new.py`, `browser_helper.py`, `README.md`
- `results-local-v29-*.json`, `results-live-v29-*.json`
- `shots/` 96장 — r2801/r28-03 검증, r2802 부분 완료/전체 완료, quota-* (0/95/6000·manual/auto·2tab), partial-journal-state, r2804-*, landscape-568x320-v29 및 v28 회귀 화면

## 미검증 범위

- 실물 모바일 기기·iOS/Safari, 80분 실시간 대기, 실제 저장소 용량 압박의 자연 발생은 가상 시계·임시 할당량 키·인위적 1회 쓰기 실패로만 검증.
- R28-04의 503은 격리 서버에서만 재현(공개 서버 관측 없음). 실제 운영 배포 전환 중 장시간 절전은 미검증.
- `test_v29_new.py r2804`는 로컬 전용이므로 라이브 결과 JSON에서 제외(12건은 `results-local-v29-r28.json`에 포함).
