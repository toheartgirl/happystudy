# Cat Hangul v12 검증 보고 — 문제·해설·UI 품질 고도화 (2026-12-23)

## 변경 요약

### 1. 206항목(자모 31 + 어휘 175) 전수 감사
- **받침 28 예시 단어 감사 — 실제 오류 1건 교정**: 받침 `ㄽ` 예시가 `외곽 (oegwak, outskirts)`이었으나 `외곽`에는 ㄽ이 전혀 없음(ㄱ 받침). 실제 ㄽ 받침 낱말 **`외곬` (oegol, a one-way path)**로 교체. 27개 받침 예시가 모두 그 받침을 품고 있는지 기계 검증 통과.
- **175어휘 로마자 전수 검증**: 기본 로마자 조합과 다른 단어는 수기 분절 7개(거북이·초콜릿·숙제·졸리다·놀라다·일어나다·할아버지)뿐이며, 그 7개도 하이픈을 뺀 값이 `r` 필드와 정확히 일치. 단어/로마자/뜻 중복 0, 공백·한글 잔여 0.
- **영어 예문·뜻 감사 10건 교정**:
  - 새: "sings on the tree" → **"sings in the tree"**
  - 수박: "cool watermelon is nice" → **"cold watermelon is refreshing"**
  - 화나다: "a little upset" → **"a little angry"** (속상하다 = upset과 구분)
  - 드라마: "watched drama" → **"watched a drama"**
  - 마음: "They are a very warm-hearted person." → **"They have a very warm heart."** (주술 일치)
  - 로봇: "cleans instead of me" → **"does the cleaning for me"**
  - 급식: "was served at school lunch" → **"came with school lunch today"**
  - 돌: "at the sea" → **"by the sea"**
  - 무섭다: "Dark night roads are scary." → **"A dark road at night is scary."**
  - 뛰다: "runs in the field" → **"runs around the playground"**
  - 보다 뜻: `to see / look` → **`to see / to watch`**
- 자음 19·모음 21·받침 28 로마자 = 국립국어원 표기 표(INI_RR/MED_RR/FIN_RR) 순서와 전부 일치, 40자·받침 팁 길이 기준 통과.

### 2. 퀴즈 해설층 (v12 신설)
- **소리 원리 박스 `#qWhy`** — 답을 고르면 해설(`#qTipText`) 아래에 유형별 원리 한 줄이 붙는다(EN/KO):
  - SOUND → HANGUL: `Sound rule: start with ㄱ (g (soft)), then glide into ㅏ ('a' as in father) — one beat: "ga".`
  - JAMO → SYLLABLE: `Read the blocks left to right: first sound + vowel + final — all in one beat.`
  - VOWEL BUILDING: `Two vowels glide: say the first vowel, then slide straight into the second.`
  - BATCHIM SOUND: `Batchim rule: every final is one of seven stops — k · n · t · l · m · p · ng. This one is "l".`
  - FILL THE BLANK: `Particle clue: 가 — subject marker after a vowel (사과 → 사과가)` (조사 없는 빈칸은 문장 안내)
  - 단어·문구 문항은 숨김.
- **해설(`#qTipText`) 보강**:
  - SOUND: `가 = ga (ㄱ + ㅏ)` 자모 분해 + 첫소리/모음/받침 팁 + 가능할 때 예시 단어(`e.g. 바다 (ba-da, sea)`).
  - JAMO → SYLLABLE: `찹 = ㅊ + ㅏ + ㅂ (chap)` 분해 + 자모 팁 + 예시 단어.
  - BATCHIM SOUND: 받침 팁 + 예시 단어(로마자·뜻).
  - 단어(pic·w2m·m2w): `단어 (분절 발음) = 뜻 · 단어 = 자모 분해 · 예문 (번역) · WORD_TIPS 발음 팁`.
  - 빈칸: `단어 (발음) = 뜻 · 문장 (로마자) — 번역 · 조사: 설명`.
  - 문구(e2p·p2e): 존댓말 (로마자) — 상황 메모 · 반말 (로마자).
- **새 사전**: `WORD_TIPS` 67개(단어 발음 팁, 모두 `wordSay`와 같은 하이픈 분절로 시작), `KO_FIN_TIPS` 27개(한국어 받침 규칙), `PART_EN`/`PART_KO` 19개(조사 문법 설명, 동사 어미 고·서·야·요 제외), `PART_VOWEL`/`PART_CONS`(받침 유무에 따른 조사 꼴).
- **한국어 퀴즈 해설**: KO 모드에서 `qTipText`/`qWhyText`가 한국어 자모 팁(KO_JAMO_TIPS)·한국어 받침 규칙(KO_FIN_TIPS)·한국어 조사 설명(PART_KO)·한국어 소리 원리로 바뀐다.
- **오답 피드백**: `Not quite. The answer is … (you picked …)` / `아쉬워요. 정답은 … (고른 답: …)` — 고른 보기까지 함께 보여 준다.

### 3. 방해지(오답 보기) 정교화
- SOUND: 혼동 자모표(CONF_C: ㄱ↔ㄲ↔ㅋ 등)·혼동 모음표(CONF_V: ㅐ↔ㅔ, ㅘ↔ㅙ↔ㅚ 등)로 같은 첫소리/같은 모음/혼동 자모를 우선 → 문항마다 비슷한 소리 방해지 ≥2개(평균 2.8), 로마자 4개 모두 다름.
- JAMO → SYLLABLE: 정답과 자모 1개만 다른 음절 3개(혼동 자모 우선 60% 확률).
- VOWEL BUILDING: 성분 모음을 공유하는 복모음 우선(복모음 방해지 최소 3개).
- BATCHIM SOUND: 헷갈리는 소리(k↔t·p·l, n↔m·ng, m↔p …) 방해지 3개, 일곱 소리 중복 0.
- PICTURE → WORD / KOREAN → MEANING / MEANING → KOREAN: 같은 주제(cat) 어휘 방해지 ≥2개(실측 3개).
- MEANING ↔ PHRASE: 같은 상황(greet/food/shop/drama) 문구 방해지 3개.
- FILL THE BLANK: **버그 수정** — 이전에는 조각 매칭(`indexOf`)으로 '정말'의 '말', '산책하고'의 '산'처럼 단어 안 부분 문자열도 후보가 되어 어색한 빈칸이 나올 수 있었고, 정답만 조사가 붙은 채 보기에 나와 형태로 정답이 티가 났다. 이제 **어절 앞의 어휘 + 허용 조사만** 빈칸 대상으로 고르고, **빈칸은 어휘 부분만(`_____가`)**, 보기 4개 모두 같은 조사 꼴 + 조사에 맞는 받침 유무(가/는/를/와/예요 ↔ 받침 없음, 이/은/을/과/이에요 ↔ 받침 있음)로 맞추고 같은 주제 어휘를 우선한다. 문장 끝 구두점도 보존.

### 4. UI 폴리시
- **대비 4.5:1+ (라이트·다크 모두 실측 통과)**: `--ink-3` #A0937F→**#756957**(다크 #8D8071→#9A8C7B, 라이트 2.96→5.28), 텍스트용 `--persimmon-ink`(#A83C25 / 다크 #FF8A66) 신설, `--persimmon` #D95B3F→#BF4B2F, `--on-primary/--on-good/--on-bad`로 색 채움 위 글자 대비 확보(다크 모드 흰 글자 2.31→7.52), 홈 스트립·통계 숫자·학습 중 배지(#B07A12→#8F6208) 등 커스텀 색 교정.
- **터치 ≥44px**: 보드(뒤로·빠른 동작·그룹 타일·상태 칩·자모 타일 54px·단어 행 48px), 시트(닫기·동작 버튼·일상 단어 칩·예문 🔊), 퀴즈(보기 50px·다음·해설 🔊 44px·단계 카드), 따라쓰기(구분 탭·자모 칩·일상 단어 칩·지우기/완료), 단어 카드(✓·🔊·예문 🔊), 언어 전환 토글.
- **타이포 위계**: 보드 제목 27 / 리드 12.5 / 총계 14 / 범례 11 / 자모 21 / 단어 15, 시트 글자 36 / 설명 13 / 상태 12, 퀴즈 유형 11 / 보기 16 / 피드백 13 / 해설 12.5, 따라쓰기 팁 12.5.
- **레이아웃**: 보드 상태 칩이 가로로 잘리던 것을 줄바꿈으로 정리, 그룹 타일 부제 줄바꿈 허용, 320px에서 자모 타일 6열·시트 동작 1열 유지. 390×844·320×568·740×360 전 화면 가로 넘침 0.
- 버전: `<meta name="cat-hangul-version" content="v12">`, `sw.js` 캐시 `cat-hangul-v12`, 매니페스트·설명 갱신, 스플래시 문구에 sound tips 반영, 허브 카드 문구에 `퀴즈 4단계 소리 원리 해설` 추가.

## 검증 결과 (Playwright Chromium, 2026-12-23)
- **`verify_v12.py`: 123 / 123 PASS** (v11 검증 123항목을 v12용으로 갱신 — 버전·SW·빈칸 해법 포함. 콘솔 오류 0. 스크린샷 28장 `shots/v12-*.jpg` 육안 검수.)
- **`verify_regress_v12.py`: 103 / 103 PASS** (v9/v10 회귀 103항목: 데이터·블록 3세트·따라쓰기 40자·단어 175·문장 48·받아쓰기·이야기 5편·K-Life 40쌍·퀴즈 4단계·홈 6카드·뒤로가기·오프라인·반응형·콘솔 오류 0.)
- **`verify_quality_v12.py`: 93 / 93 PASS** — v12 품질 전용
  - A. 데이터 전수 감사 24항목: 175어휘 중복 0·로마자 일관성(168+7)·예문 10건 교정 반영·예전 어색 문장 잔여 0·보다 뜻·자모/받침 로마자 정합·**받침 27예시가 모두 그 받침을 실제로 가짐(ㄽ 외곬)**·WORD_TIPS 67개 일치·KO_FIN_TIPS 27개·조사 19개·숙제 sukje 유지.
  - B. 문제·해설 품질 28항목: 3회전 × 4단계 = 120문항(+KO 40문항) 반복 풀이로 9종 문항 전부 등장·해설 20자+·`#qWhy` 노출 규칙·유형별 원리 문구·받침 규칙+예시·단어 해설(뜻+분절+자모 분해+예문/번역+WORD_TIPS)·방해지 품질(SOUND 근접 ≥2 평균 2.8 / JAMO 1자모 차 3 / VOWEL 복모음 ≥1 / BATCHIM 혼동 소리 ≥2 / 단어·그림·문구 같은 주제·상황 ≥2 / 빈칸 조사 꼴·받침 일치·같은 주제 ≥2)·오답 `(you picked …)`·KO 해설(소리 원리·받침 규칙·조사 설명·고른 답).
  - C. UI 폴리시 41항목: 라이트·다크 대비 4.5:1+(전 8쌍)·390×844/320×568/740×360 전 화면(8개 화면) 넘침 0·터치 ≥44px(보드·시트·퀴즈·따라쓰기·단어 카드)·타이포 위계 실측·콘솔 오류 0. 스크린샷 `shots/quality-*.jpg` 육안 검수.
- **`mini_check_v12.py`: 28 / 28 ALL PASS** — 미니앱 소스(v12·WORD_TIPS·KO_FIN_TIPS·PART_EN·SW/폰트 제거), HTTP에서는 리모컨 OFF(🧪 0), Pickle 플래그에서만 ON. v10·v11 액션 유지 + v12 액션(`💡 퀴즈 해설·소리 원리 보기`). 미니앱에서도 해설 분해·`#qWhy`·`(you picked …)` 확인.
- **`live_check_v12.py`: 22 / 22 ALL PASS** (2026-12-23 04:57 KST, GitHub Pages) — 라이브 4파일 해시 로컬=라이브, HTTP 200, v12 스플래시, 홈 6카드+정복률 스트립 0%·0/206, SW `cat-hangul-v12` 캐시 ≥9, 보드 206항목(그룹 14/10/7/175), ㄱ 시트 팁·일상 단어, **라이브 UI에서 A4 자모 PDF 2쪽 생성(`pdfs/live_jamo.pdf` 642,294 B)**, 단어 175+분절, 문장 48, 쓰기 팁, 퀴즈 4단계, **라이브 v12 해설(분해·#qWhy·🔊)**, 허브 카드(정복률 보드 + 소리 원리 해설), 콘솔 오류 0. 스크린샷 `shots/live-*.jpg`.

## 산출물
- 스크린샷: `shots/` — `v12-00 ~ v12-26`(검증 28장), `quality-01 ~ quality-06`, `mini_*.jpg`, `live-sheet-jamo.jpg`·`live-board-pdf.jpg`·`live-quiz-explain.jpg`; `shots_regress/` 17장.
- PDF: `pdfs/board_weak.pdf`, `pdfs/offline_board_jamo.pdf`, `pdfs/live_jamo.pdf`; `pdfpng/board_weak_p1.png`.
- 스크립트: `verify_v12.py`, `verify_regress_v12.py`, `verify_quality_v12.py`, `mini_check_v12.py`, `live_check_v12.py`.
- 백업: `work/backup/20261223-cat-hangul-v12/` (v11 `cat-hangul/`, `mini-cat-hangul/`, `hub-index.html`, `hub-sw.js`).
- 빌드 작업물: `work/hangul-v12-build/` (`patch_v12_data.py`, `patch_v12_css.py`, `v12_quiz_block.js`, `build_mini_v12.py`, `part1.js`, 로그 `verify_v12.out`·`regress_v12.out`·`quality_v12.out`·`mini_v12.out`·`live_v12.out`).

## 배포 좌표
- 로컬·라이브 해시 일치 (v12):
  - `cat-hangul/index.html` 357,380 B sha256 `21c5979fc7eedee9f2a8d614aff866f2986bbccc3b98799581a3f9113af49d9e`
  - `cat-hangul/sw.js` 2,816 B sha256 `81291eae29aa20106fdb3e7e6922944c2964932a85eaa2fe107385e945f9b912` (`cat-hangul-v12`)
  - `cat-hangul/manifest.webmanifest` 1,248 B sha256 `d792ac8e850973742b45ed8e6b9b340c3f7ee1ae2535715f2877a6a457d05bc4`
  - 허브 `index.html` 12,934 B sha256 `a0f477026c57af4f074efafcf0578bebe9625fec68860406b5d04d098fa74c96` (Cat Hangul 카드 한 줄만 변경)
- 미니앱 `3069faf2-238a-4cf9-9f40-922d890ebb40`: `mini-app update` 성공(페이지 + `hangul-room.webp`·아이콘 2개, manifest는 형식상 제외). `mini-app pull` md5 `421b955acf82391acd7a647f364d3562` = `mini-apps/cat-hangul/index.html` 369,722 B sha256 `e7fb8ba96af358ce8955903e0f5a648efce01a6b01b775eb2b82a6b1353dbb53`. seen `pMGn68iOKTPmfQJItiQ67QErRJ1zep0Uovz5sTRnPSpQ`.

## 배포 기록
- 앱·QA 커밋: **`3bb35c1`** — `toheartgirl/happystudy` `main` (author/committer `toheartgirl <367353236+toheartgirl@users.noreply.github.com>`). `cat-hangul/`·`qa/cat-hangul-v12/`·허브 `index.html`만 변경.
- 푸시 후 라이브 확인 (2026-12-23 04:57 KST): `cat-hangul/index.html`·`sw.js`·`manifest.webmanifest`·허브 `index.html` 4파일 모두 로컬=라이브 해시 일치, `live_check_v12.py` 22/22 PASS. (Pages builds API 목록의 마지막 항목은 직전 커밋 445129b로 표시됐으나, 라이브 파일 바이트가 커밋한 blob과 동일함을 확인.)
- QA README 커밋은 배포 후 별도 커밋으로 기록.
