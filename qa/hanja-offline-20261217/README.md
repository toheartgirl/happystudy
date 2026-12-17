# 한자 아지트 v24 — P1-OFFLINE 서비스워커 재검수 (2026-12-17)

독립 QA(12/17 19:05 KST)가 지적한 `P1-OFFLINE`을 고치고, 신규/업데이트 설치 각각에서
**쿼터 부족·네트워크 중단·복구·오프라인 재접속·기존 학습기록 보존**을 Playwright(Chromium, 390×844)로 재현·검증한 기록입니다.

## 무엇을 고쳤나 (`hanja-chinese/sw.js`, 캐시 `hanja-chinese-v24`)

| 구분 | 수정 전 (v23) | 수정 후 (v24) |
|---|---|---|
| install 프리캐시 | 파일마다 `catch(() => null)`로 실패를 삼키고 install 성공 처리 | 필수 파일이 하나라도 실패하면 **install 실패**. 이번에 새로 만든 반쪽 캐시는 삭제하고, 이미 있던 정상 캐시는 건드리지 않음 |
| activate | 구버전 캐시를 **먼저** 삭제한 뒤 다시 프리캐시(중복 다운로드) | 새 캐시에 필수 20건이 **전부 있을 때만** 구버전 캐시 삭제. install에서 받은 것을 다시 받지 않음 |
| 캐시 목록 | `BASE`(디렉터리)와 `BASE + 'index.html'`이 같이 있어 같은 HTML을 두 번 다운로드 | `index.html` 하나만 (21건 → 20건) |
| 실패 안내 | 없음(아무것도 모른 채 오프라인에서 빈 화면) | 앱 상단에 "오프라인 저장을 못 했어요 · 저장 공간이나 연결을 확인해 주세요" 안내(9초). `online` 이벤트에서 설치 재시도 |

오프라인 제공 범위(필순 `data-strokes.js` 프리캐시 포함)는 바꾸지 않았습니다.

## 결과

- **수정 후**: `results-v24.json` — **43/43 PASS** (콘솔 오류 0)
- **수정 전 재현**: `before-v23.json` — QA가 본 증상 그대로 재현됨
  - B1: 신규 설치·쿼터 1.5MB → **11/21만 캐시된 채 SW가 activated**, 오프라인 재접속 **카드 0장**, `Cannot read properties of undefined (reading 'concat')`
  - B2: 저장공간 부족 업데이트 → 구버전 v22 캐시(21건) 삭제 후 새 캐시 **0건**, 오프라인 재접속 `net::ERR_FAILED`
- **수정 후 같은 조건**
  - S2: 쿼터 1.5MB → install 실패, 반쪽 캐시 0건, 안내 표시, 온라인 학습 정상 → 쿼터 회복 후 재설치 성공·오프라인 학습
  - S3: 저장공간 부족 업데이트 → 구버전 **v23 캐시 21건 그대로**, 학습기록(`hj.learned` 7·`hj.star` 3·`hj.wrong` 2·`hj.daily`) 그대로, 오프라인 재접속 **카드 1,800장**
  - S4: `data-strokes.js` 응답 끊김 → install 실패·안내, 복구 후 재설치 성공
  - S6: **업데이트 중** 연결 끊김(구버전 정상 캐시 보유) → v23 캐시 21건·학습기록 그대로, 오프라인 카드 1,800장
  - S5: 정상 업데이트 v23→v24 → v24 활성·v23 정리·학습기록 보존·**파일별 중복 다운로드 0**(각 1회)
  - S1: 정상 오프라인 재접속 → v24·카드 1,800장·카드 상세 열림·콘솔 오류 0

## 실행 방법

로컬 정적 서버가 `/happystudy/hanja-chinese/` 경로를 그대로 재현해야 서비스워커 범위가 맞습니다.
스크립트가 `work/hanja-sw-test/root/happystudy → work/happystudy` 심볼릭 링크를 알아서 만듭니다.

```bash
# 수정 후 (v24)
LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
  python3 work/happystudy/qa/hanja-offline-20261217/verify_sw_v24.py

# 수정 전 대조군 (v23 sw.js는 work/backup/hanja-sw-v23-20261217/sw.js)
LD_LIBRARY_PATH=... python3 work/happystudy/qa/hanja-offline-20261217/verify_before_v23.py

# 피클 미니앱 사본 스모크(서비스워커 없이 열리는지·🧪 분기)
LD_LIBRARY_PATH=... python3 work/happystudy/qa/hanja-offline-20261217/verify_miniapp_v24.py
```

쿼터 부족은 CDP `Storage.overrideQuotaForOrigin`, 네트워크 중단은 서버가 해당 경로 응답을 끊는 방식으로 재현합니다.
테스트는 공개 폴더의 `sw.js`를 백업본↔v24로 바꿔 가며 돌리고, 끝나면 항상 v24로 되돌립니다.

## 파일

| 파일 | 내용 |
|---|---|
| `verify_sw_v24.py` | S1~S5 재검수 스크립트 |
| `verify_before_v23.py` | 수정 전(v23) 재현 — B1·B2 |
| `verify_miniapp_v24.py` | 미니앱 사본 스모크 |
| `results-v24.json` | 수정 후 43/43 PASS 원본 |
| `before-v23.json` | 수정 전 재현 원본 |
| `results-miniapp-smoke.json` | 미니앱 스모크 결과 |
| `shots/` | 화면 증거(S1~S6, 수정 전 B1·B2, 미니앱, 라이브) |

## 라이브 배포본 실측 (`results-live.json`)

공개 주소 https://toheartgirl.github.io/happystudy/hanja-chinese/ 를 그대로 열어 확인했습니다.
프리캐시 `hanja-chinese-v24` 20건 완료·서비스워커 activated **2.0초**, 온라인/오프라인 모두 `v24`,
오프라인 재접속 한자 카드 **1,800장**, 실패 안내 없음, 콘솔 오류 0. 화면 `shots/LIVE-v24-offline.png`.

## 미검증

- 실제 안드로이드 폰(Chrome)·iOS Safari에서는 확인하지 않았습니다(Chromium 데스크톱 엔진, 390×844 뷰포트).
- 저장공간 부족은 CDP 쿼터 축소로 재현했습니다. 실제 기기에서 OS가 저장공간을 회수하는 상황은 다를 수 있습니다.
