---
title: "한자 아지트 v26 — 이슈 #3 QA 오류 3건 수정·검증"
kind: qa-evidence
---

> 대상: `hanja-chinese` **v26** (서비스워커 `hanja-chinese-v26`) · 커밋 `toheartgirl/happystudy`
> 지시: ChatGPT 독립 QA 재검수(2026-12-18 05:05 KST)의 **P1-EDU-25-01 · P1-EDU-25-02 · P1-OFFLINE 후속** 수정 후 즉시 배포

## 1. 무엇을 고쳤나

| 번호 | QA 지적 | v25 | v26 |
|---|---|---|---|
| P1-EDU-25-02 | `飮/飲` 설명이 "오른쪽 부품이 今(飮)과 欠(飲)"으로 틀림 | 오른쪽 부품이 다르다고 설명 | **두 글자 모두 오른쪽은 欠**, 차이는 **왼쪽 食(9획)/飠(8획) 자형** — 飮 13획 ↔ 飲 12획 |
| P1-EDU-25-02 후속 | 39자 설명 전수 점검 | `隣`= "오른쪽 粦의 아래 모양이 달라요", `隷`= "아래 隶의 모양이 달라요" | **`隣`**: 隣은 阝(阜)가 왼쪽·粦이 오른쪽, 鄰은 粦이 왼쪽·阝(邑)가 오른쪽 — **阝 자리(부수 위치)가 다름** · **`隷`**: 왼쪽 위가 **士(隷)/木(隸)** — 위쪽 부품이 다름 · `玆/茲`는 "茲에만 艹" 로 명확히 |
| P1-EDU-25-01 | 日 상세에서 열기 전 버튼 `한국 정자 기준` ↔ 열고 나면 `중국 표준 자료 기준` | 버튼에 한국 정자 기준 | 열기 전부터 **`중국 필순 참고`** 배지 + 안내 줄 `필순 자료 · 중국 기준 / 한국 정자 4획 · 애니메이션은 중국 표준 자형`, 패널 안내도 같은 출처. 한국 정자 획수 표시(총획·대조 상자)는 그대로 |
| P1-OFFLINE | 버전 무결성 — 구버전 캐시에 새 응답이 덮어써짐(전역 `caches.match`, stale-while-revalidate) | 전역 `caches.match` + navigation 응답을 캐시에 저장 + 정적 파일 배경 갱신 | **버전별 불변 캐시**: 이 버전 캐시의 `cache.match`만 사용, navigation 응답을 캐시에 저장하지 않음, 정적 파일은 캐시에 없을 때만 받음(덮어쓰기 0). 새 버전이 활성화되면 열린 화면에 `HJ_SW_ACTIVE` 알림 → **자동 새로고침 없이** '새 버전이 준비됐어요' 띠(시험 중 튕김 방지) |

## 2. 검증 결과 (Playwright · Chromium 390×844)

| 스크립트 | 결과 | 내용 |
|---|---|---|
| [`verify_v26.py`](verify_v26.py) | **74/74 PASS · 콘솔 오류 0** ([`results-v26.json`](results-v26.json)) | 日 필순 출처 일치(열기 전·후) · 320px 버튼 넘침 0 · 39자 설명 전수(飮·隣·隷) · 氷·飮·鬪·慙 대조 상자 · HSK 学习·冰·饮料·一点 · 오프라인 · 모의고사 중 비노출 · 미니앱 사본 |
| [`verify_sw_v26.py`](verify_sw_v26.py) | **26/26 PASS** ([`results-sw-v26.json`](results-sw-v26.json)) | V1 신규 설치·오프라인 / **V2 새 버전 파일이 올라와도 v26 캐시 20건 SHA-256 전부 불변** / **V3 업데이트 실패(프리캐시 503) → 반쪽 캐시 0·v26 해시 불변·오프라인 v26 화면+데이터 일치** / V4 열린 탭 알림·새로고침 · V5 v27 활성화·v26 정리·학습기록 보존 |
| [`regress_smoke.py`](regress_smoke.py) | **12/12 PASS · 콘솔 0** ([`results-regress-v26.json`](results-regress-v26.json)) | 홈·한자 그리드·HSK 플래시카드/4지선다·사자성어·교과서·HSK 모의고사·오답노트 |
| [`live_check.py`](live_check.py) | 라이브 v26 확인 ([`results-live-v26.json`](results-live-v26.json)) | `toheartgirl.github.io` 공개 주소 — v26 · SW 캐시 `hanja-chinese-v26` 20건 · 리모컨 0건 · 日 열기 전/후 출처 · 飮·饮料 설명 · 오프라인 1,800자 · 콘솔 오류 0 |

### 오프라인 무결성 테스트가 실제로 확인한 것

- V2: v26 워커가 도는 동안 서버에 **v27 표식 index.html**을 올리고 온라인으로 열어도(화면은 네트워크 우선으로 v27 HTML을 받음) **v26 캐시 20건의 SHA-256이 하나도 바뀌지 않았고**, 캐시 안 index.html은 v26 그대로였다.
- V3: v27 프리캐시 중 1건을 503으로 끊어 업데이트를 실패시킨 뒤 온라인 방문을 반복해도 **v26 캐시 해시 불변·반쪽 v27 캐시 0**, 오프라인 재접속은 **화면 v26 + 데이터 v26**(1800자)로 일치했다.
- V4: 열려 있던 v26 화면에 v27 활성화 알림이 도착해 띠가 떴고, **자동 새로고침은 일어나지 않았으며**, [새로고침]을 누른 뒤에만 v27이 되고 학습기록(`hj.learned` 7·`hj.star` 3·`hj.wrong` 2)이 그대로였다.

## 3. 화면

| 파일 | 내용 |
|---|---|
| `shots/01-sheet-il-same.png` | 日 — 열기 전 `필순 자료 · 중국 기준 / 한국 정자 4획`, 버튼 `중국 필순 참고` |
| `shots/01b-sheet-il-320.png` · `shots/01c-write-320.png` | 320px에서 버튼·배지 넘침 0 |
| `shots/02-sheet-2-飮.png` | 飮 ↔ 飲 — 왼쪽 食/飠 자형 차이 설명 |
| `shots/06-hsk-drink.png` | HSK 饮料 — 같은 설명이 그대로 |
| `shots/V3-offline-v26.png` | 업데이트 실패 뒤 오프라인 = v26 화면·1800자 |
| `shots/V4-open-tab-bar.png` | 열린 탭의 '새 버전이 준비됐어요' 띠 |
| `shots/39-cmp-1~3.png` | 39자 대조 시트 — 한국 정자 ↔ 중국 표준 자형 + 차이 설명(전수 점검용) |
| `shots/39-pair-隷飮.png` · `shots/39-pair-奬値.png` | 300px 확대 대조(隷 士/木 · 飮/飮 欠 확인) |
| `shots/live-01~04-*.png` | 라이브 v26 화면(日·飮·HSK 饮料·오프라인) |

## 4. 남은 것 / 미검증

- **v25 → v26 전환 한 번**은 구 워커(v25)의 코드가 자기 캐시(`hanja-chinese-v25`)에 새 index.html을 넣을 수 있다. 새 코드는 v26부터 적용되므로 그 전환에서만 이론상 화면/데이터가 한 세대 섞일 수 있고, v25→v26은 데이터 파일이 동일해 실제 차이는 문구뿐이다. **v26부터의 모든 업데이트는 V2·V3에서 확인한 대로 해시 불변**이다.
- 실제 안드로이드 Chrome·iOS Safari 실기기, 홈 화면 설치 독립 실행은 확인하지 않았다(Chromium 390×844).
- QA가 요청한 **1,800자 전체 획수 불일치 검증**과 한국 필순 문헌 대조는 이번 범위 밖이다(39자 대조표는 `alias:39, missing:0, bad:0`).
- 한국 필순(획 순서) 자체는 여전히 문헌 대조 전이라, 화면은 "애니메이션은 중국 표준 자료 기준"이라고만 밝힌다.

## 5. 실행

```bash
LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
  python3 work/happystudy/qa/hanja-v26/verify_v26.py
LD_LIBRARY_PATH=... python3 work/happystudy/qa/hanja-v26/verify_sw_v26.py
LD_LIBRARY_PATH=... python3 work/happystudy/qa/hanja-v26/regress_smoke.py
```
