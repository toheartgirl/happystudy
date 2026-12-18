# ♟️ 고양이 체스 v40 (2026-12-19)

**친구 대전 📤 공유 버튼 + `?room=XXXX` 초대 링크.**
현정님이 매쓰 레이싱 100의 친구 대전 화면(`코드 복사 | 📤 공유`)처럼 "고양이 체스도 친구 초대를 카톡이나 문자로 바로 보낼 수 있으면 좋겠다"고 요청해,
방 코드 상자(`#netRoom`)에 `📤 공유`(`#netShare`)를 추가하고 기기 공유 시트(`navigator.share`)로 카톡·문자 등으로 바로 보내지게 했다.
공유 문구에는 **방 코드 + 접속 링크**가 들어가고, 그 링크(`?room=XXXX`)를 열면 코드가 채워진 채 **바로 참가**한다.

## 무엇을 바꿨나

| 항목 | 내용 |
|---|---|
| 📤 공유 버튼 | `#netRoom` 의 `📋 코드 복사` 옆에 `📤 공유` 추가(EN: `📤 Share`). 누르면 `navigator.share({ title, text, url })` 로 기기 공유 시트가 바로 뜬다. |
| ✉️ 공유 문구 | `🐾 고양이 체스 — 친구 대전 / 방 코드: 1234 / 링크를 누르면 바로 방에 들어와요! / <링크>` (EN 동일). 링크는 **현재 페이지 주소 기준** `…/cat-chess/?room=1234`. `pickle://`·`file://` 처럼 http(s)가 아니면 공개 PWA 주소(`https://toheartgirl.github.io/happystudy/cat-chess/?room=1234`)로. |
| ↩️ 미지원/실패 폴백 | `navigator.share` 가 없거나 취소(`AbortError`) 외의 이유로 실패하면 → 클립보드에 **초대 문구 전체**를 복사하고 `#netRoomMsg` 에 "공유 기능을 쓸 수 없어 초대 문구를 복사했어요! 친구에게 붙여넣어 보내 주세요." 표시. 클립보드도 막히면 `#netRoomMsg` 에 방 코드·링크를 그대로 보여 준다. **사용자가 공유창을 닫은 `AbortError` 는 오류 처리하지 않는다**(안내 변화·복사 없음). |
| 🎉 공유 성공 안내 | `#netMsg` 에 `초대 문구를 공유했어요! 친구에게 보내 보세요.` (EN: `Invite shared! Send it to your friend.`) |
| 🔗 `?room=XXXX` 초대 링크 | 4자리 숫자면 앱을 열자마자 🌐 친구 대전 화면으로 가서 `#netCode` 에 코드를 채우고, 연결 확인(api/ping·PeerJS)이 끝나는 대로 **자동 참가**한다. 방에 들어가면 주소에서 `room` 을 지운다(새로고침 재참가 방지). 없는 방이면 입력칸에 코드가 남은 채 오류 안내. 4자리 숫자가 아니면(`ab12`, `12345`) 무시하고 첫 화면 유지. |
| 📐 버튼 배치 | `#netRoom` 안에서 `📋 코드 복사`·`📤 공유` 는 **한 줄에 같은 폭**, `방 나가기`(#netCancel)는 **아래 한 줄 전체 폭**. 360·390px 한국어/영어 모두 글자 잘림 0 · 가로 넘침 0. |
| 🧩 버전 | `cat-chess/sw.js` 캐시 `cat-chess-v40`. 피클 미니앱(고양이 체스 `87e13908-4d34-4fc3-9f79-57085d0e2e07`)에 공개본 + 🧪 두 블록 그대로 동기화(공개본 🧪 0건). |

## 검증 (390×844 · 360×800 · 서비스워커 차단 · 실제 DOM/클릭)

- `verify_v40.py` **59/59 PASS** — A(부팅) 5 · B(방 만들기→방 코드 상자·버튼 3개·레이아웃) 12 · C(공유 동작) 17 · D(미지원 환경) 8 · E(`?room=` 초대 링크) 17.
  - B: PeerJS 스텁(스크린샷과 같은 PWA 흐름)으로 방 만들기 → `#netRoom` 표시, 버튼 순서 `netCopy→netShare→netCancel`, 390·360 · KR·EN 에서 복사·공유 같은 줄 같은 폭(간격 6px), 방 나가기 아래 전체 폭, 잘림 0·가로 넘침 0.
  - C: `navigator.share` 가 `{title:'고양이 체스 — 친구 대전', text:'…방 코드: 1030…링크…', url:'…/index.html?room=1030'}` 로 **1회** 호출. EN 문구 확인. `AbortError` → 복사 0·안내 변화 0. `NotAllowedError`/동기 throw → 클립보드에 초대 문구 복사 + `#netRoomMsg` 안내 + 이전 `#netMsg` 닫힘.
  - D: `navigator.share === undefined` 환경 → 클립보드 복사·안내(한/영). 클립보드 거부 + `execCommand` 실패 → `#netRoomMsg` 에 코드·링크 표시.
  - E: `?room=4821` → 응답 전에도 `#netCode=4821`·친구 대전 화면, `api/room/join {code:'4821'}` 1회, 바로 대국 화면(후공 b), 입장 후 `location.search==''`. `?room=9999`(없는 방) → join 후 오류 안내·코드 유지·setup 유지. `?room=ab12`/`12345` 무시. PWA 흐름 `?room=4821` → `catchess-v1-4821` 연결 → welcome → 대국 화면. 방 파라미터 없이 기존 코드 입력 참가 회귀 통과.
- `regress_v39.py` **97/97 PASS** — v38/v39 회귀(13단계·배움 교실 72/72·뒤로가기·AI 잠금·킹냥이 스승님 분석) 그대로 통과.
- `regress_v39b.py` **28/28 PASS** — v39b 회귀(공개본 🧪 0·레이아웃 360/430·콘솔 오류 0). `H2` 만 캐시 버전 고정 문자열이라 `cat-chess-v40` 으로 바꿔 확인.
- `verify_offline_v40.py` **9/9 PASS** — 서비스워커 `cat-chess-v40` 프리캐시 34개, 오프라인 새로고침 후 앱·리포트·대국 분석 동작, 콘솔 오류 0.
- `smoke_mini_v40.py` **9/9 PASS** — 미니앱 사본 부팅 오류 0, 공개본 🧪 0건·미니앱 🧪 5건(🧪 테스트 리모컨 두 블록 보존), v40 함수·버튼 반영, v39 기능 보존.
- `verify_live_v40.py` **13/13 PASS** — 배포본(github.io): index.html v40·공개본 🧪 0·sw `cat-chess-v40`, **index.html·sw.js SHA-256 라이브=로컬 일치**, 라이브 방 만들기 → 📤 공유 → `navigator.share` 파라미터(실제 라이브 주소 `https://toheartgirl.github.io/happystudy/cat-chess/?room=3027`), 라이브 `?room=4821` → `catchess-v1-4821` 연결 → 대국 화면, 콘솔 오류 0(api/ping 404 제외).
- 피클 미니앱 `mini-app update 87e13908-4d34-4fc3-9f79-57085d0e2e07 --file mini-apps/cat-chess/index.html` — 페이지 + 31파일 + `app.py` 반영(저장 바이트 업로드본과 일치 확인), 저장값 11개 유지.

## 파일

- 앱: `work/happystudy/cat-chess/index.html` · `cat-chess/sw.js`(`cat-chess-v40`)
- 미니앱: `mini-apps/cat-chess/index.html` (`sync_mini.py` 로 공개본 + 🧪 두 블록 동기화)
- QA: `qa/chess-v40-20261219/{verify_v40,regress_v39,regress_v39b,verify_offline_v40,smoke_mini_v40,verify_live_v40}.py` · `results-v40.json`·`results-regress-v39*.json`·`results-offline-v40.json`·`results-mini-v40.json`·`results-live-v40.json` · `shots/*.jpg`(라이브 `live-*.jpg` 포함)
- 스크린샷 원본 PNG: `/workspace/work/cat-chess-v40/shots/`
- 백업: `work/backup/20261219-chess-v40/` (v39 index.html·sw.js·미니앱 index.html)

## 알아 둘 점

- **피클 미니앱(api 트랜스포트)의 방 만들기**는 기존 그대로 `방 만들기 → 대국 화면(대기 HUD '방 코드 1234')` 으로 들어가서 setup 의 `#netRoom` 상자가 보이지 않는다. 즉 `📤 공유` 버튼은 **PWA(PeerJS) 흐름의 방 코드 상자**(현정님 스크린샷과 같은 화면)에서 보인다. 미니앱 대기 화면에도 복사·공유가 필요하면 대기 HUD 쪽에 자리를 만들어야 한다(이번 v40 범위 밖, 기존 동작 유지).
- 미니앱 화면에는 `navigator.clipboard` 가 없다(플랫폼 경고). 그 화면에서 `navigator.share` 도 없으면 폴백이 `execCommand('copy')` → 막히면 `#netRoomMsg` 에 초대 문구(코드·링크)를 길게 눌러 복사할 수 있게 그대로 보여 준다.
