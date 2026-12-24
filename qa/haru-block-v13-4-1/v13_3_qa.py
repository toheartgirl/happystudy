# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13.3 (v2.11.5 / haru-block-v13-4) QA (Playwright Chromium).

v13.3 = 현정님 요청 2건
 1) ➕ 새 목소리 만들기 — 개수 무제한 사용자 전용 목소리 슬롯 (hb:customVoices:v1 · hb:nagCustomVoice)
    · 기본 4말투·52종 말투 팩과 완전 분리 · id 'custom:<id>' 로 IDB/네이티브 voiceKey 통합
    · 이름(1~16자)·이모지 12종·한 줄 설명 · 수정/삭제(보호자 확인)·삭제 시 녹음 키 정리
    · 녹음 없는 단계는 '아직 녹음 없음 · 눌러서 녹음' 표시 + TTS 폴백
 2) 🔒 보호자 확인 키패드 — 숫자 클릭마다 모달 재렌더(깜빡임·터치 씹힘) 제거
    · 같은 모달 DOM 노드 유지 · 재마운트 0 · 정답 칸만 제자리 textContent 갱신

A. 정적 (버전·키·문구·구조)
B. 보호자 확인 키패드 DOM 불변·연속 입력·정답 통과 (390×844)
C. 새 목소리 CRUD·무제한 생성·선택·녹음/TTS/문구/삭제·백업·네이티브 알람 연동
D. 반응형 390×844 · 412×915 · 320×568 + 낮/밤
"""
import sys, json, re, pathlib, datetime
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve, URL
from playwright.sync_api import sync_playwright

APP = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
# 보호자 확인 문제를 5×5 로 고정하기 위한 Math.random 훅
RAND_HOOK = """
(function(){ var _mr = Math.random; window.__gateForce = 0;
  Math.random = function(){ if (window.__gateForce > 0) { window.__gateForce--; return 0.4; } return _mr(); };
})();
"""
# 마이크 없는 샌드박스에서 녹음 흐름을 결정적으로 검사하는 가짜 MediaRecorder
MOCK_REC = """
(function(){
  window.__mrLog = [];
  try {
    navigator.mediaDevices.getUserMedia = function(){ window.__mrLog.push('gum'); return Promise.resolve({ getTracks: function(){ return [{ stop: function(){ window.__mrLog.push('trackstop'); } }]; } }); };
  } catch(e) {}
  window.MediaRecorder = function(stream, opts){
    this.state = 'inactive'; this.mimeType = (opts && opts.mimeType) || 'audio/webm';
    var self = this;
    this.start = function(){ self.state = 'recording'; window.__mrLog.push('start'); };
    this.stop = function(){ self.state = 'inactive'; window.__mrLog.push('stop');
      if (self.ondataavailable) self.ondataavailable({ data: new Blob([new Uint8Array([1,2,3,4,5,6,7,8])], { type: self.mimeType }) });
      if (self.onstop) self.onstop(); };
  };
  window.MediaRecorder.isTypeSupported = function(){ return true; };
})();
"""


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def goto_app(br, w=390, h=844, scheme='light', init_script='', dt=(2026, 12, 24, 10, 0, 0)):
    ctx, pg, errs = new_page(br, width=w, height=h, color_scheme=scheme, init_script=NOAUDIO + init_script)
    if dt:
        pg.clock.install(time=datetime.datetime(*dt, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(500)
    return ctx, pg, errs


def unlock(pg):
    pg.evaluate("sessionStorage.setItem('hb:unlockedUntil', JSON.stringify(Date.now() + 20*60*1000))")


def open_nag(pg):
    pg.click('#tabbarInner [data-tab="nag"]')
    pg.wait_for_timeout(450)


def solve_gate(pg, wait=260):
    q = pg.inner_text('.gate-expr')
    nums = [int(x) for x in re.findall(r'\d+', q)]
    for ch in str(nums[0] * nums[1]):
        pg.click('.gate-key[data-k="%s"]' % ch)
    pg.click('.gate-key[data-k="ok"]')
    pg.wait_for_timeout(wait)


def cv_list(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('hb:customVoices:v1') || '[]')")


def pick_val(pg):
    return pg.evaluate("(() => { const v = localStorage.getItem('hb:nagCustomVoice'); try { return v == null ? null : JSON.parse(v); } catch (e) { return v; } })()")


def make_voice(pg, name, emoji=None, desc=''):
    pg.click('#cvAddBtn')
    pg.wait_for_timeout(320)
    pg.fill('#cvName', name)
    if emoji:
        pg.click('.cv-emoji-chip[data-cv-emoji="%s"]' % emoji)
    if desc:
        pg.fill('#cvDesc', desc)
    pg.click('#cvSave')
    pg.wait_for_timeout(380)


# ═════════════════════════════ A. 정적 ═════════════════════════════
def sec_static():
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    nat = (APP / 'native-alarm.js').read_text(encoding='utf-8')
    R.ok('A.01 sw.js: CACHE haru-block-v13-4 · 이전 캐시명 없음 · PRECACHE voice-packs/native-alarm 유지',
         "const CACHE = 'haru-block-v13-4-1';" in sw and 'haru-block-v13-2' not in sw and "BASE + 'voice-packs.js', BASE + 'native-alarm.js']" in sw and 'NET_TIMEOUT = 2000' in sw)
    R.ok('A.02 app.js: HB.version 2.11.5 · 백업 안내 v2.11.5 · 2.11.2 없음',
         "version: '2.11.5'" in appjs and '이 앱(v2.11.5)의 백업(v2)' in appjs and "version: '2.11.2'" not in appjs and '이 앱(v2.11.2)' not in appjs)
    R.ok('A.03 저장 키: hb:customVoices:v1 · hb:nagCustomVoice · 기존 4말투/팩 키(hb:nagPack) 유지',
         "'hb:customVoices:v1'" in appjs and "'hb:nagCustomVoice'" in appjs and "'hb:nagPack'" in appjs and "'hb:settings:v1'" in appjs)
    R.ok('A.04 UI 코드: 내 목소리 섹션·새 목소리 만들기·빈 슬롯 안내·12종 이모지·미녹음 안내 문구',
         '내 목소리 (직접 녹음)' in appjs and '새 목소리 만들기' in appjs and '아직 녹음 없음 · 눌러서 녹음' in appjs
         and 'CUSTOM_VOICE_EMOJIS' in appjs and "['👩', '👨', '👵', '👴', '👧', '👦', '👩‍🦰', '🧔', '👩‍🏫', '👨‍🏫', '🧑', '👶']" in appjs)
    R.ok('A.05 함수: openCustomVoiceSheet · deleteCustomVoice · getCustomVoices · customVoiceRecCount · voiceConfig custom 분기',
         all(s in appjs for s in ['function openCustomVoiceSheet', 'function deleteCustomVoice', 'function getCustomVoices',
                                   'function customVoiceRecCount', "customVoiceIdOfTone(toneId)"]) and 'activeTone' in appjs)
    R.ok('A.06 삭제 정리: recs prefix custom:<id>| + IndexedDB idbDel + customphrases + 선택 해제',
         "var prefix = 'custom:' + id + '|';" in appjs and 'idbDel(k)' in appjs and 'delete cm[k]' in appjs and 'saveCustomVoicePick(null)' in appjs)
    gate_src = appjs[appjs.index('function openGate(reason, cb)'):appjs.index('/* ══════════════════════════ 소리 · TTS')]
    R.ok('A.07 보호자 확인: openGate 안에 refreshModal() 0건 · press() 는 sync() 만 호출 (DOM 제자리 갱신)',
         'refreshModal' not in gate_src and 'function sync()' in gate_src and 'refs.ans.textContent' in gate_src and "refs.ans.classList.toggle('filled'" in gate_src)
    R.ok('A.08 native-alarm.js: K_CUSTOM_VOICE/K_CUSTOM_VOICES · selectedCustomVoice · custom: 문구·마무리 폴백',
         'K_CUSTOM_VOICE' in nat and 'K_CUSTOM_VOICES' in nat and 'function selectedCustomVoice' in nat
         and "tone.indexOf('custom:') === 0" in nat and "('custom:' + custom.id)" in nat)
    R.ok('A.09 index.html: v13.3 CSS(cv-grid·cv-card·cv-emoji-grid·cv-add-btn·rec-btn.norec) · 기존 tone/vp CSS 유지',
         all(s in html for s in ['.cv-grid{', '.cv-card{', '.cv-emoji-grid{', '.cv-add-btn{', '.rec-btn.norec{', '.tone-grid{', '.vp-open-btn{']))
    R.ok('A.10 백업 대상: hb:* 전체 수집(collectHbStorage) → hb:customVoices:v1 자동 포함 구조 유지',
         "k.indexOf('hb:') === 0" in appjs and 'function collectHbStorage' in appjs)


# ═════════════════════════════ B. 보호자 확인 키패드 ═════════════════════════════
def sec_gate(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_app(br, 390, 844, init_script=RAND_HOOK)
        # 5×5 고정으로 문제 생성
        pg.evaluate("""() => {
          window.__gateCb = 0; window.__gateForce = 2;
          HB.openGate('잔소리 편집·녹음 삭제는 보호자 확인이 필요해요', function(){ window.__gateCb++; });
        }""")
        pg.wait_for_timeout(350)
        m = pg.evaluate("""() => {
          const sheet = document.querySelector('#modalRoot .sheet');
          const ans = sheet && sheet.querySelector('.gate-answer');
          window.__gateSheet = sheet; window.__gateAns = ans;
          window.__gateMut = 0; window.__gateObs = new MutationObserver(list => { for (const mr of list) window.__gateMut += mr.addedNodes.length + mr.removedNodes.length; });
          window.__gateObs.observe(document.querySelector('#modalRoot'), { childList: true });
          return { expr: sheet.querySelector('.gate-expr').textContent, ans: ans.textContent, open: document.querySelector('#modalRoot').classList.contains('open'),
                   keys: sheet.querySelectorAll('.gate-key').length, keyH: sheet.querySelector('.gate-key').getBoundingClientRect().height };
        }""")
        R.ok('B.01 보호자 확인 열림: 문제 5 × 5 = · 정답 칸 ? · 키 12개 · 키 높이 54px', m['open'] and m['expr'] == '5 × 5 =' and m['ans'] == '?' and m['keys'] == 12 and round(m['keyH']) == 54, m)

        # 2 → 5 연속 클릭 (한 evaluate 안에서 동기 클릭 = 가장 빠른 연속 터치)
        r1 = pg.evaluate("""() => {
          document.querySelector('.gate-key[data-k="2"]').click();
          document.querySelector('.gate-key[data-k="5"]').click();
          const sheet = document.querySelector('#modalRoot .sheet');
          const ans = sheet.querySelector('.gate-answer');
          window.__gateMut = 0;  // 클릭 전후까지 합쳐 아래에서 다시 잡음
          return { sameSheet: sheet === window.__gateSheet, sameAns: ans === window.__gateAns, ans: ans.textContent,
                   filled: ans.classList.contains('filled'), expr: sheet.querySelector('.gate-expr').textContent };
        }""")
        mut1 = pg.evaluate("() => window.__gateMut")
        R.ok('B.02 연속 2 → 5: 모달 루트·정답 칸 노드 동일(===) · 정답 25 · filled · 재마운트(childList 변이) 0',
             r1['sameSheet'] and r1['sameAns'] and r1['ans'] == '25' and r1['filled'] and mut1 == 0, (r1, mut1))

        # 실제 마우스 클릭으로도 노드 유지·반영 확인 (지우기 → 2 → 5)
        pg.click('.gate-key[data-k="del"]'); pg.wait_for_timeout(60)
        pg.click('.gate-key[data-k="del"]'); pg.wait_for_timeout(60)
        pg.click('.gate-key[data-k="2"]'); pg.wait_for_timeout(40)
        pg.click('.gate-key[data-k="5"]'); pg.wait_for_timeout(40)
        r2 = pg.evaluate("""() => { const sheet = document.querySelector('#modalRoot .sheet'); const ans = sheet.querySelector('.gate-answer');
          return { sameSheet: sheet === window.__gateSheet, sameAns: ans === window.__gateAns, ans: ans.textContent, mut: window.__gateMut }; }""")
        R.ok('B.03 실제 클릭: ← ← 2 5 → 정답 25 · 노드 동일 · 재마운트 0', r2['sameSheet'] and r2['sameAns'] and r2['ans'] == '25' and r2['mut'] == 0, r2)
        pg.screenshot(path=str(SHOTS / 'v133-04-guardian-keypad-390.png'))

        pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(400)
        r3 = pg.evaluate("""() => ({ open: document.querySelector('#modalRoot').classList.contains('open'), cb: window.__gateCb,
          unlocked: !!sessionStorage.getItem('hb:unlockedUntil'), toast: document.querySelector('#toastMsg').textContent,
          sheetSame: document.querySelector('#modalRoot .sheet') === window.__gateSheet })""")
        R.ok('B.04 확인 즉시 통과: 모달 닫힘 · 콜백 1회 · 잠금 해제 저장 · 해제 토스트',
             (not r3['open']) and r3['cb'] == 1 and r3['unlocked'] and '보호자 잠금 해제' in r3['toast'], r3)
        pg.evaluate("() => { try { window.__gateObs.disconnect(); } catch(e){} }")

        # 오답·지우기·키보드 입력에서도 같은 노드 유지
        pg.evaluate("""() => { sessionStorage.removeItem('hb:unlockedUntil'); window.__gateForce = 2;
          HB.openGate('테스트', function(){}); }""")
        pg.wait_for_timeout(300)
        pg.evaluate("""() => { window.__gateSheet = document.querySelector('#modalRoot .sheet');
          window.__gateMut = 0; window.__gateObs = new MutationObserver(list => { for (const mr of list) window.__gateMut += mr.addedNodes.length + mr.removedNodes.length; });
          window.__gateObs.observe(document.querySelector('#modalRoot'), { childList: true }); }""")
        pg.keyboard.press('Backspace'); pg.wait_for_timeout(30)
        r4 = pg.evaluate("() => ({ same: document.querySelector('#modalRoot .sheet') === window.__gateSheet, ans: document.querySelector('.gate-answer').textContent })")
        R.ok('B.05 빈 정답에서 ← 눌러도 모달 유지 · 정답 ? 유지', r4['same'] and r4['ans'] == '?', r4)
        pg.click('.gate-key[data-k="1"]'); pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(150)
        r5 = pg.evaluate("""() => ({ same: document.querySelector('#modalRoot .sheet') === window.__gateSheet, ans: document.querySelector('.gate-answer').textContent,
          err: document.querySelector('.gate-err').textContent, mut: window.__gateMut })""")
        R.ok('B.06 오답 확인: “앗, 다시 계산해 볼까요?” · 정답 ? 초기화 · 노드 동일 · 재마운트 0',
             r5['same'] and r5['ans'] == '?' and '다시 계산' in r5['err'] and r5['mut'] == 0, r5)
        pg.click('.gate-key[data-k="1"]'); pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(200)
        r6 = pg.evaluate("""() => ({ same: document.querySelector('#modalRoot .sheet') === window.__gateSheet, expr: document.querySelector('.gate-expr').textContent,
          ans: document.querySelector('.gate-answer').textContent, mut: window.__gateMut })""")
        R.ok('B.07 두 번째 오답 → 문제 재생성(3~9 × 3~9) · 같은 노드 유지 · 재마운트 0',
             r6['same'] and re.match(r'^[3-9] × [3-9] =$', r6['expr']) and r6['ans'] == '?' and r6['mut'] == 0, r6)
        # 키보드로 정답 입력
        nums = [int(x) for x in re.findall(r'\d+', r6['expr'])]
        for ch in str(nums[0] * nums[1]):
            pg.keyboard.press(ch)
        pg.wait_for_timeout(60)
        r7 = pg.evaluate("() => ({ ans: document.querySelector('.gate-answer').textContent, same: document.querySelector('#modalRoot .sheet') === window.__gateSheet })")
        pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
        r8 = pg.evaluate("() => ({ open: document.querySelector('#modalRoot').classList.contains('open'), unlocked: !!sessionStorage.getItem('hb:unlockedUntil') })")
        R.ok('B.08 키보드 숫자·Enter 입력 → 정답 반영 후 통과 · 노드 동일', r7['same'] and r7['ans'] == str(nums[0] * nums[1]) and (not r8['open']) and r8['unlocked'], (r7, r8))
        pg.evaluate("() => { try { window.__gateObs.disconnect(); } catch(e){} }")

        # 실제 UI 진입: 잠금 해제 상태에서 잠금 칩 → 게이트 → 취소
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        open_nag(pg)
        pg.click('#lockChip'); pg.wait_for_timeout(320)
        r9 = pg.evaluate("() => ({ open: document.querySelector('#modalRoot').classList.contains('open'), gate: !!document.querySelector('#modalRoot .gate-sheet') })")
        pg.click('#gateCancel'); pg.wait_for_timeout(250)
        r10 = pg.evaluate("() => ({ open: document.querySelector('#modalRoot').classList.contains('open') })")
        R.ok('B.09 잔소리 탭 🔒 보호자 잠금 → 게이트 열림 · 취소로 닫힘', r9['open'] and r9['gate'] and (not r10['open']), (r9, r10))
        R.ok('B.10 보호자 확인 흐름 콘솔/페이지 오류 0 · 가로 넘침 0',
             len(errs_clean(errs)) == 0 and pg.evaluate('document.documentElement.scrollWidth') <= 390, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ C. 새 목소리 ═════════════════════════════
def sec_custom(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_app(br, 390, 844, init_script=RAND_HOOK + MOCK_REC)
        open_nag(pg)
        s0 = pg.evaluate("""() => ({ title: [...document.querySelectorAll('#panel-nag .sect-title')].map(e => e.innerText.replace(/\\s+/g,' ').trim()),
          empty: !!document.querySelector('#cvEmpty'), add: !!document.querySelector('#cvAddBtn'), addTxt: document.querySelector('#cvAddBtn').innerText.replace(/\\s+/g,' ').trim(),
          baseCards: document.querySelectorAll('.tone-card').length, packBtn: !!document.querySelector('#nagPackOpen') })""")
        R.ok('C.01 잔소리 탭: “내 목소리 (직접 녹음)” 섹션 · 빈 안내 · ➕ 새 목소리 만들기 · 기본 4말투·52종 팩 그대로',
             any('내 목소리 (직접 녹음)' in t for t in s0['title']) and s0['empty'] and s0['add'] and '새 목소리 만들기' in s0['addTxt'] and s0['baseCards'] == 4 and s0['packBtn'], s0)

        pg.click('#cvAddBtn'); pg.wait_for_timeout(350)
        s1 = pg.evaluate("""() => { const sh = document.querySelector('#modalRoot .sheet'); return { title: sh.querySelector('.sheet-title').textContent,
          nameMax: sh.querySelector('#cvName').maxLength, descMax: sh.querySelector('#cvDesc').maxLength, chips: sh.querySelectorAll('.cv-emoji-chip').length,
          activeChip: sh.querySelectorAll('.cv-emoji-chip.active').length, deleteBtn: !!sh.querySelector('#cvDelete'), saveTxt: sh.querySelector('#cvSave').textContent,
          labels: [...sh.querySelectorAll('.cv-label')].map(e => e.innerText.replace(/\\s+/g,' ').trim()) }; }""")
        R.ok('C.02 새 목소리 시트: 제목·이름(16자)·설명(30자)·이모지 12칩(1개 선택)·삭제 없음·만들기 버튼',
             s1['title'] == '➕ 새 목소리 만들기' and s1['nameMax'] == 16 and s1['descMax'] == 30 and s1['chips'] == 12 and s1['activeChip'] == 1
             and (not s1['deleteBtn']) and s1['saveTxt'] == '만들기' and any('이름' in l and '필수' in l for l in s1['labels']) and any('한 줄 설명' in l for l in s1['labels']), s1)

        # 빈 이름 검증
        pg.click('#cvSave'); pg.wait_for_timeout(200)
        s2 = pg.evaluate("""() => ({ err: document.querySelector('#cvErr').textContent, open: !!document.querySelector('#modalRoot .sheet'),
          stored: JSON.parse(localStorage.getItem('hb:customVoices:v1') || '[]').length })""")
        R.ok('C.03 빈 이름 저장 거부: 오류 안내 · 시트 유지 · 저장 0', s2['open'] and '이름을 적어 주세요' in s2['err'] and s2['stored'] == 0, s2)

        # 16자 초과 검증 (maxlength 우회 주입)
        pg.evaluate("""() => { const n = document.querySelector('#cvName'); n.value = '가나다라마바사아자차카타파하가나다'; n.dispatchEvent(new Event('input', { bubbles: true })); }""")
        pg.click('#cvSave'); pg.wait_for_timeout(180)
        s3 = pg.evaluate("() => document.querySelector('#cvErr').textContent")
        R.ok('C.04 이름 16자 초과 저장 거부', '16자 이하' in s3, s3)

        # 첫 목소리 생성 (이모지 선택·설명 포함)
        pg.fill('#cvName', '엄마 목소리')
        pg.click('.cv-emoji-chip[data-cv-emoji="👵"]')
        pg.fill('#cvDesc', '부드럽게 깨워 주는 진짜 엄마 목소리')
        pg.screenshot(path=str(SHOTS / 'v133-02-custom-voice-sheet-390.png'))
        pg.click('#cvSave'); pg.wait_for_timeout(420)
        l1 = cv_list(pg)
        v1 = l1[0] if l1 else {}
        s4 = pg.evaluate("""() => ({ open: !!document.querySelector('#modalRoot .sheet'), cards: document.querySelectorAll('.cv-card').length,
          name: (document.querySelector('.cv-card .cv-name') || {}).textContent, desc: (document.querySelector('.cv-card .cv-desc') || {}).textContent,
          emoji: (document.querySelector('.cv-card .cv-emoji') || {}).textContent, meta: (document.querySelector('.cv-card .cv-meta') || {}).textContent,
          empty: !!document.querySelector('#cvEmpty') })""")
        R.ok('C.05 첫 목소리 생성: hb:customVoices:v1 [{id,name,emoji,desc,createdAt}] · 카드 표시 · 빈 안내 사라짐',
             len(l1) == 1 and v1.get('name') == '엄마 목소리' and v1.get('emoji') == '👵' and v1.get('desc') == '부드럽게 깨워 주는 진짜 엄마 목소리'
             and isinstance(v1.get('id'), str) and isinstance(v1.get('createdAt'), int) and (not s4['open']) and s4['cards'] == 1
             and s4['name'] == '엄마 목소리' and s4['desc'].startswith('부드럽게') and s4['emoji'] == '👵' and '녹음 0개' in s4['meta'] and not s4['empty'], (l1, s4))

        # 중복 이름 거부
        pg.click('#cvAddBtn'); pg.wait_for_timeout(280); pg.fill('#cvName', '엄마 목소리'); pg.click('#cvSave'); pg.wait_for_timeout(200)
        s5 = pg.evaluate("() => ({ err: document.querySelector('#cvErr').textContent, open: !!document.querySelector('#modalRoot .sheet') })")
        R.ok('C.06 같은 이름 중복 생성 거부', s5['open'] and '같은 이름' in s5['err'] and len(cv_list(pg)) == 1, s5)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(260)

        # 개수 제한 없음: 이어서 4개 더 → 총 5개
        for nm, em, ds in [('아빠 목소리', '👨', '낮고 든든한 아빠 목소리'), ('할머니', '👵', ''), ('이모', '👩‍🦰', '재미있는 이모'), ('담임쌤', '👩‍🏫', '학교 선생님 목소리')]:
            make_voice(pg, nm, em, ds)
        l5 = cv_list(pg)
        s6 = pg.evaluate("""() => ({ cards: document.querySelectorAll('.cv-card').length, names: [...document.querySelectorAll('.cv-name')].map(e => e.textContent),
          sw: document.documentElement.scrollWidth, iw: innerWidth, addH: document.querySelector('#cvAddBtn').getBoundingClientRect().height,
          edit: [...document.querySelectorAll('.cv-edit')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; }) })""")
        R.ok('C.07 5개 이상 연속 생성(무제한): 배열 5개 · id 전부 고유 · 카드 5장 · 넘침 0 · ✏️ 44×44 · 추가 버튼 64px+',
             len(l5) == 5 and len(set(x['id'] for x in l5)) == 5 and s6['cards'] == 5 and s6['names'] == ['엄마 목소리', '아빠 목소리', '할머니', '이모', '담임쌤']
             and s6['sw'] <= 390 and all(e == [44, 44] for e in s6['edit']) and s6['addH'] >= 60, (s6, l5))

        # 새로고침 보존
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(500)
        open_nag(pg)
        s7 = pg.evaluate("() => ({ cards: document.querySelectorAll('.cv-card').length, names: [...document.querySelectorAll('.cv-name')].map(e => e.textContent), stored: JSON.parse(localStorage.getItem('hb:customVoices:v1')).length })")
        R.ok('C.08 새로고침 후 내 목소리 5장·이름 그대로 보존', s7['cards'] == 5 and s7['stored'] == 5 and s7['names'][0] == '엄마 목소리' and s7['names'][4] == '담임쌤', s7)

        # 카드 선택은 보호자 확인 거침 (잠금 상태)
        id1 = l5[0]['id']
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        pg.click('.cv-card[data-cv-card="%s"] .cv-main' % id1); pg.wait_for_timeout(320)
        s8 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), active: HB.activeTone().id })")
        p8 = pick_val(pg)
        R.ok('C.09 잠금 상태에서 내 목소리 카드 선택 → 보호자 확인 게이트 (아직 선택 안 됨)', s8['gate'] and p8 is None and s8['active'] == 'coach', (s8, p8))
        solve_gate(pg, 450)
        s9 = pg.evaluate("""() => ({ active: HB.activeTone().id, customId: HB.activeTone().customId,
          activeCards: document.querySelectorAll('.tone-card.active').length, packOn: document.querySelector('#nagPackOpen').classList.contains('on'),
          pack: HB.selectedPackId(), badge: (document.querySelector('#nagCustomBadge') || {}).innerText || '', heroName: (document.querySelector('.tone-now b') || {}).textContent,
          cardActive: document.querySelectorAll('.cv-card.active').length })""")
        p9 = pick_val(pg)
        R.ok('C.10 게이트 통과 후 선택: hb:nagCustomVoice=id · activeTone=custom:<id> · 기본 4말투/팩 비활성 · 내 목소리 배지·카드 active',
             p9 == id1 and s9['active'] == 'custom:' + id1 and s9['customId'] == id1 and s9['activeCards'] == 0 and (not s9['packOn'])
             and s9['pack'] is None and '내 목소리' in s9['badge'] and s9['heroName'] == '엄마 목소리' and s9['cardActive'] == 1, (p9, s9))

        # 4단계 미녹음 안내 + 문구 폴백
        s10 = pg.evaluate("""() => ({ stages: document.querySelectorAll('.stage-card').length,
          recBtns: [...document.querySelectorAll('.stage-card .rec-btn')].map(b => b.textContent.trim()),
          heroRec: document.querySelector('#nagRecNow').textContent.trim(), norec: document.querySelectorAll('.rec-btn.norec').length,
          texts: [...document.querySelectorAll('.stage-card .stage-text')].map(e => e.textContent.trim()),
          ttsBtns: document.querySelectorAll('.stage-card .tts-btn').length, editBtns: document.querySelectorAll('.stage-card .edit-phrase-btn').length })""")
        R.ok('C.11 내 목소리 4단계: 전부 “아직 녹음 없음 · 눌러서 녹음” 표시 · norec 4 · hero도 동일 · 문구 4개 폴백 · 듣기 4 · 해제 중이라 문구 수정 4',
             s10['stages'] == 4 and all('아직 녹음 없음 · 눌러서 녹음' in t for t in s10['recBtns']) and '아직 녹음 없음 · 눌러서 녹음' in s10['heroRec']
             and s10['norec'] == 4 and all(len(t) > 3 for t in s10['texts']) and s10['ttsBtns'] == 4 and s10['editBtns'] == 4, s10)

        # TTS 폴백 듣기 (브라우저 speechSynthesis 경로)
        pg.click('.stage-card[data-stage="start"] .tts-btn'); pg.wait_for_timeout(200)
        s11 = pg.evaluate("() => window.__hbLastSpoken")
        R.ok('C.12 녹음 없이 🔊 듣기 → 기본 말투 문구를 custom:<id> 목소리로 TTS 폴백(ko-KR)',
             s11 and s11.get('tone') == 'custom:' + id1 and s11.get('lang') == 'ko-KR' and s11.get('text') == s10['texts'][1], s11)

        # 상황별 전환 (기상/등교 등) + 4단계 라벨 유지
        pg.click('.cat-chip[data-cat="wake"]'); pg.wait_for_timeout(250)
        s12 = pg.evaluate("() => ({ texts: [...document.querySelectorAll('.stage-card .stage-text')].map(e => e.textContent.trim()), whens: [...document.querySelectorAll('.stage-when')].map(e => e.textContent), activeCat: (document.querySelector('.cat-chip.active') || {}).textContent })")
        R.ok('C.13 상황별(기상) 전환: 4단계 문구 모두 바뀌고 비어 있지 않음 · 단계 칩 유지',
             len(s12['texts']) == 4 and all(len(t) > 3 for t in s12['texts']) and s12['texts'][1] != s10['texts'][1] and len(s12['whens']) == 4, s12)
        pg.click('.cat-chip[data-cat="auto"]'); pg.wait_for_timeout(250)

        # 녹음 시트: 열기 → 녹음 시작/중지 → IDB·recs 저장 → UI 반영
        pg.click('.stage-card[data-stage="start"] .rec-btn'); pg.wait_for_timeout(350)
        s13 = pg.evaluate("""() => { const sh = document.querySelector('#modalRoot .sheet'); return { title: sh.querySelector('.sheet-title').textContent,
          sub: sh.querySelector('.sheet-sub').textContent, toggle: sh.querySelector('#recToggle').textContent, playDis: sh.querySelector('#recPlay').disabled,
          delDis: sh.querySelector('#recDelete').disabled, status: sh.querySelector('#recStatus').textContent }; }""")
        R.ok('C.14 녹음 시트(내 목소리): 제목 “엄마 목소리 녹음” · 단계 안내 · 녹음 시작 · 미리듣기/삭제 비활성',
             s13['title'] == '🎙 엄마 목소리 녹음' and '정각' in s13['sub'] and '녹음 시작' in s13['toggle'] and s13['playDis'] and s13['delDis'], s13)
        pg.click('#recToggle'); pg.wait_for_timeout(450)
        s14 = pg.evaluate("""() => { const sh = document.querySelector('#modalRoot .sheet'); return { toggle: sh.querySelector('#recToggle').textContent, status: sh.querySelector('#recStatus').textContent,
          recording: !!window.__hbRecording, log: (window.__mrLog || []).slice() }; }""")
        R.ok('C.15 녹음 시작: 버튼 “녹음 중지” · 녹음 중 상태 · MediaRecorder 시작', '녹음 중지' in s14['toggle'] and s14['recording'] and 'start' in s14['log'], s14)
        pg.wait_for_timeout(900)
        pg.click('#recToggle'); pg.wait_for_timeout(650)
        s15 = pg.evaluate("""() => ({ recs: JSON.parse(localStorage.getItem('hb:recs:v1') || '{}'), status: document.querySelector('#recStatus').textContent,
          hasBtn: (document.querySelector('.stage-card[data-stage="start"] .rec-btn') || {}).className || '', label: (document.querySelector('.stage-card[data-stage="start"] .rec-btn') || {}).textContent || '',
          editBtn: !!document.querySelector('.stage-card[data-stage="start"] .rec-edit-btn'), meta: (document.querySelector('.cv-card.active .cv-meta') || {}).textContent || '' })""")
        rk = 'custom:%s|math|start' % id1
        idb_has = pg.evaluate("""(key) => new Promise(res => { const rq = indexedDB.open('haru-block-media', 1); rq.onsuccess = () => { const db = rq.result; const r = db.transaction('rec','readonly').objectStore('rec').get(key); r.onsuccess = () => { db.close(); res(!!r.result && r.result.size > 0); }; r.onerror = () => { db.close(); res(false); }; }; rq.onerror = () => res(false); })""", rk)
        R.ok('C.16 녹음 저장: IDB + hb:recs:v1 “custom:<id>|math|start” · 상태 “저장 완료” · 단계 버튼 ▶·다시 녹음·카드 녹음 1개',
             rk in s15['recs'] and idb_has and '저장 완료' in s15['status'] and 'has' in s15['hasBtn'] and '내 목소리 ▶' in s15['label']
             and s15['editBtn'] and '녹음 1개' in s15['meta'], (rk, s15, idb_has))
        pg.click('#recClose'); pg.wait_for_timeout(280)

        # 미리듣기 버튼 클릭
        pg.click('.stage-card[data-stage="start"] .rec-btn'); pg.wait_for_timeout(550)
        s16 = pg.evaluate("() => ({ played: window.__hbLastRecPlayed, open: !!document.querySelector('#modalRoot .sheet') })")
        R.ok('C.17 녹음된 단계 버튼 → 재생(시트 안 열림) · 재생 키 custom:<id>|math|start', s16['played'] == rk and not s16['open'], s16)

        # 문구 수정 (잠금 해제 후 ✏️ 문구 수정)
        unlock(pg); open_nag(pg); pg.wait_for_timeout(200)
        pg.click('.cat-chip[data-cat="math"]'); pg.wait_for_timeout(200)
        eb = pg.evaluate("() => document.querySelectorAll('.stage-card .edit-phrase-btn').length")
        pg.click('.stage-card[data-stage="start"] .edit-phrase-btn'); pg.wait_for_timeout(320)
        s17 = pg.evaluate("() => ({ sub: (document.querySelector('#modalRoot .sheet-sub') || {}).textContent || '', val: (document.querySelector('#phraseInput') || {}).value || '' })")
        pg.fill('#phraseInput', '엄마가 직접 쓴 수학 시작 잔소리!')
        pg.click('#phraseSave'); pg.wait_for_timeout(400)
        s18 = pg.evaluate("""() => ({ cm: JSON.parse(localStorage.getItem('hb:customphrases:v1') || '{}'), text: (document.querySelector('.stage-card[data-stage="start"] .stage-text') || {}).textContent || '' })""")
        R.ok('C.18 내 목소리 문구 수정: 해제 후 4단계 ✏️ 표시 · 저장 → custom:<id>|math|start 문구 반영',
             eb == 4 and '엄마 목소리' in s17['sub'] and s17['val'] and s18['cm'].get(rk.split('|')[0] + '|math|start') == '엄마가 직접 쓴 수학 시작 잔소리!' and s18['text'] == '엄마가 직접 쓴 수학 시작 잔소리!', (eb, s17, s18))
        # 기본 문구 되돌리기
        pg.click('.stage-card[data-stage="start"] .edit-phrase-btn'); pg.wait_for_timeout(300)
        pg.click('#phraseReset'); pg.wait_for_timeout(350)
        s19 = pg.evaluate("() => ({ cm: JSON.parse(localStorage.getItem('hb:customphrases:v1') || '{}')['custom:%s|math|start'], text: (document.querySelector('.stage-card[data-stage=\"start\"] .stage-text') || {}).textContent || '' })" % id1)
        R.ok('C.19 기본 문구 되돌리기: customphrases 키 제거 · 기본 문구 복귀', s19['cm'] is None and len(s19['text']) > 3, s19)

        # 다시 녹음 시트 → 녹음 삭제(보호자 확인)
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        open_nag(pg); pg.click('.cat-chip[data-cat="math"]'); pg.wait_for_timeout(200)
        pg.click('.stage-card[data-stage="start"] .rec-edit-btn'); pg.wait_for_timeout(320)
        s20 = pg.evaluate("() => ({ title: (document.querySelector('#modalRoot .sheet-title') || {}).textContent, toggle: (document.querySelector('#recToggle') || {}).textContent, playDis: (document.querySelector('#recPlay') || {}).disabled })")
        st20 = pg.evaluate("() => (document.querySelector('#modalRoot .sheet .rec-status') || {}).textContent || ''")
        pg.click('#recDelete'); pg.wait_for_timeout(320)
        s21 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet') })")
        solve_gate(pg, 600)
        s22 = pg.evaluate("""() => ({ recs: JSON.parse(localStorage.getItem('hb:recs:v1') || '{}'), status: (document.querySelector('#recStatus') || {}).textContent || '',
          reopened: !!document.querySelector('#modalRoot .sheet'), label: (document.querySelector('.stage-card[data-stage="start"] .rec-btn') || {}).textContent || '' })""")
        idb_gone = pg.evaluate("""(key) => new Promise(res => { const rq = indexedDB.open('haru-block-media', 1); rq.onsuccess = () => { const db = rq.result; const r = db.transaction('rec','readonly').objectStore('rec').get(key); r.onsuccess = () => { db.close(); res(!r.result); }; r.onerror = () => { db.close(); res(false); }; }; rq.onerror = () => res(false); })""", rk)
        R.ok('C.20 다시 녹음 시트: 기존 녹음 표시(미리듣기·삭제 활성 · 저장된 녹음 안내) · 🗑 삭제 → 보호자 확인 → IDB·recs 제거 · “아직 녹음 없음” 복귀',
             (not s20['playDis']) and '저장된 녹음' in st20 and s21['gate'] and rk not in s22['recs'] and idb_gone
             and '아직 녹음 없음' in s22['label'] and '삭제했어요' in s22['status'], (s20, st20, s21, s22, idb_gone))
        pg.click('#recClose'); pg.wait_for_timeout(250)

        # 이름/이모지/설명 수정 (보호자 확인)
        open_nag(pg)
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        pg.click('.cv-card[data-cv-card="%s"] .cv-edit' % id1); pg.wait_for_timeout(320)
        s23 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet'), cvOpen: document.querySelector('#modalRoot .sheet') && document.querySelector('#modalRoot .sheet-title') && document.querySelector('#modalRoot .sheet-title').textContent })")
        solve_gate(pg, 420)
        s24 = pg.evaluate("""() => { const sh = document.querySelector('#modalRoot .sheetTitle'); const s = document.querySelector('#modalRoot .sheet'); return { title: s.querySelector('.sheet-title').textContent,
          name: s.querySelector('#cvName').value, desc: s.querySelector('#cvDesc').value, del: !!s.querySelector('#cvDelete'), save: s.querySelector('#cvSave').textContent,
          activeChip: (s.querySelector('.cv-emoji-chip.active') || {}).textContent }; }""")
        R.ok('C.21 ✏️ 수정: 보호자 확인 후 시트에 기존 값(이름·이모지·설명) · 삭제 버튼 · 저장 버튼',
             s23['gate'] and s24['title'] == '✏️ 목소리 수정' and s24['name'] == '엄마 목소리' and s24['desc'].startswith('부드럽게') and s24['activeChip'] == '👵'
             and s24['del'] and s24['save'] == '저장', (s23, s24))
        pg.fill('#cvName', '우리 엄마')
        pg.click('.cv-emoji-chip[data-cv-emoji="👩"]')
        pg.fill('#cvDesc', '다정하게 깨워 주는 우리 엄마')
        pg.click('#cvSave'); pg.wait_for_timeout(420)
        s25 = pg.evaluate("""() => ({ item: (HB.getCustomVoices().find(v => v.id === '%s') || {}), cardName: (document.querySelector('.cv-card[data-cv-card="%s"] .cv-name') || {}).textContent,
          hero: (document.querySelector('.tone-now b') || {}).textContent })""" % (id1, id1))
        R.ok('C.22 수정 저장: 이름 “우리 엄마” · 이모지 👩 · 설명 갱신 · 사용 중 헤더에도 반영 · id/createdAt 유지',
             s25['item'].get('name') == '우리 엄마' and s25['item'].get('emoji') == '👩' and s25['item'].get('desc') == '다정하게 깨워 주는 우리 엄마'
             and s25['cardName'] == '우리 엄마' and s25['hero'] == '우리 엄마' and s25['item'].get('id') == id1, s25)

        # 기본 4말투·52종 팩과 분리: 팩 선택 → custom pick 해제, 기본 말투 선택 → 그대로
        unlock(pg)
        pg.click('#nagPackOpen'); pg.wait_for_timeout(320)
        pg.click('.vp-card[data-pack="char-king"] .vp-pick'); pg.wait_for_timeout(420)
        s26 = pg.evaluate("() => ({ pack: HB.selectedPackId(), active: HB.activeTone().id })")
        p26 = pick_val(pg)
        R.ok('C.23 52종 팩 선택 → 팩이 우선 · 내 목소리 선택 해제(hb:nagCustomVoice 제거) · activeTone pack:char-king',
             s26['pack'] == 'char-king' and s26['active'] == 'pack:char-king' and p26 is None, (s26, p26))
        pg.click('.tone-card[data-tone="coach"]'); pg.wait_for_timeout(380)
        s27 = pg.evaluate("() => ({ pack: HB.selectedPackId(), active: HB.activeTone().id, activeCards: document.querySelectorAll('.tone-card.active').length })")
        p27 = pick_val(pg)
        R.ok('C.24 기본 4말투(다정 코치) 선택 → 팩 해제 · coach · 내 목소리 아님 · 기본 카드 active',
             s27['pack'] is None and s27['active'] == 'coach' and p27 is None and s27['activeCards'] == 1, (s27, p27))
        # 다시 내 목소리 선택 (잠금 해제 상태라 게이트 없이)
        pg.click('.cv-card[data-cv-card="%s"] .cv-main' % id1); pg.wait_for_timeout(380)
        s28 = pg.evaluate("() => ({ active: HB.activeTone().id, gateOpen: !!document.querySelector('#modalRoot .sheet') })")
        p28 = pick_val(pg)
        R.ok('C.25 해제 상태에서 내 목소리 재선택 → 즉시 선택(custom:<id>)', s28['active'] == 'custom:' + id1 and (not s28['gateOpen']) and p28 == id1, (s28, p28))

        # 두 번째 슬롯에 녹음·문구를 심고 삭제 → 그 슬롯의 키만 정리되는지
        id2 = l5[1]['id']
        pg.click('.cv-card[data-cv-card="%s"] .cv-main' % id2); pg.wait_for_timeout(350)
        rk2 = 'custom:%s|math|start' % id2
        pg.evaluate("""async (key) => {
          await new Promise((res, rej) => { const rq = indexedDB.open('haru-block-media', 1);
            rq.onupgradeneeded = () => { try { rq.result.createObjectStore('rec'); } catch (e) {} };
            rq.onsuccess = () => { const db = rq.result; const tx = db.transaction('rec','readwrite');
              tx.objectStore('rec').put(new Blob([new Uint8Array([9,9,9])], { type: 'audio/webm' }), key);
              tx.oncomplete = () => { db.close(); res(true); }; tx.onerror = () => { db.close(); rej(tx.error); }; }; });
          const recs = JSON.parse(localStorage.getItem('hb:recs:v1') || '{}'); recs[key] = { sec: 2, at: Date.now() }; localStorage.setItem('hb:recs:v1', JSON.stringify(recs));
          const cm = JSON.parse(localStorage.getItem('hb:customphrases:v1') || '{}'); cm[key] = '아빠 목소리 문구'; localStorage.setItem('hb:customphrases:v1', JSON.stringify(cm));
        }""", rk2)
        # 슬롯 1에도 녹음 하나 심어 다른 슬롯은 남는지 확인
        rk1b = 'custom:%s|wake|before' % id1
        pg.evaluate("""(key) => { const recs = JSON.parse(localStorage.getItem('hb:recs:v1') || '{}'); recs[key] = { sec: 1, at: Date.now() }; localStorage.setItem('hb:recs:v1', JSON.stringify(recs)); }""", rk1b)
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(450); open_nag(pg)
        s29 = pg.evaluate("() => ({ active: HB.activeTone().id, meta2: (document.querySelector('.cv-card[data-cv-card=\"%s\"] .cv-meta') || {}).textContent || '' })" % id2)
        R.ok('C.26 두 번째 슬롯 선택 상태 유지 + 녹음 1개 메타 표시', s29['active'] == 'custom:' + id2 and '녹음 1개' in s29['meta2'], s29)

        # 삭제 (보호자 확인)
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        pg.click('.cv-card[data-cv-card="%s"] .cv-edit' % id2); pg.wait_for_timeout(320)
        solve_gate(pg, 420)
        pg.evaluate("() => sessionStorage.removeItem('hb:unlockedUntil')")
        pg.click('#cvDelete'); pg.wait_for_timeout(320)
        s30 = pg.evaluate("() => ({ gate: !!document.querySelector('#modalRoot .gate-sheet') })")
        solve_gate(pg, 600)
        s31 = pg.evaluate("""() => ({ voices: HB.getCustomVoices().map(v => v.id), recs: JSON.parse(localStorage.getItem('hb:recs:v1') || '{}'),
          cm: JSON.parse(localStorage.getItem('hb:customphrases:v1') || '{}'), pick: localStorage.getItem('hb:nagCustomVoice'), active: HB.activeTone().id,
          cards: document.querySelectorAll('.cv-card').length, modalOpen: !!document.querySelector('#modalRoot .sheet') })""")
        idb_gone2 = pg.evaluate("""(key) => new Promise(res => { const rq = indexedDB.open('haru-block-media', 1); rq.onsuccess = () => { const db = rq.result; const r = db.transaction('rec','readonly').objectStore('rec').get(key); r.onsuccess = () => { db.close(); res(!r.result); }; r.onerror = () => { db.close(); res(false); }; }; rq.onerror = () => res(false); })""", rk2)
        R.ok('C.27 슬롯 삭제(보호자 확인): 슬롯 2 제거 · 그 슬롯 recs/customphrases/IDB 키 정리 · 다른 슬롯 녹음 유지 · 선택 해제 → 기본 말투 복귀',
             s30['gate'] and id2 not in s31['voices'] and len(s31['voices']) == 4 and rk2 not in s31['recs'] and rk1b in s31['recs']
             and rk2 not in s31['cm'] and idb_gone2 and s31['pick'] is None and s31['active'] == 'coach' and s31['cards'] == 4 and not s31['modalOpen'],
             (s30, s31, idb_gone2))
        R.ok('C.28 내 목소리 흐름 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()

        # ── 백업 내보내기/불러오기: hb:customVoices:v1 자동 포함·복원 ──
        ctx, pg, errs = goto_app(br, 390, 844)
        open_nag(pg)
        for nm in ['첫째 목소리', '둘째 목소리']:
            make_voice(pg, nm, '👩', nm + ' 설명')
        unlock(pg)
        id1b = cv_list(pg)[0]['id']
        pg.click('.cv-card[data-cv-card="%s"] .cv-main' % id1b); pg.wait_for_timeout(350)
        bk = pg.evaluate("""() => { const o = HB.buildBackup(); const json = JSON.stringify(o); const p = HB.parseBackupText(json);
          return { json: json, keys: Object.keys(o.data), hasVoices: !!o.data['hb:customVoices:v1'], hasPick: !!o.data['hb:nagCustomVoice'], ok: p.ok, nKeys: p.ok ? p.keys.length : 0,
                   voices: o.data['hb:customVoices:v1'] }; }""")
        R.ok('C.29 백업 내보내기: hb:* 수집에 hb:customVoices:v1·hb:nagCustomVoice 자동 포함 · JSON 파싱 ok',
             bk['hasVoices'] and bk['hasPick'] and bk['ok'] and '첫째 목소리' in bk['json'], (bk['keys'], bk['ok'], bk['nKeys']))
        ctx.close()
        # 다른 기기(빈 저장소)에 복원
        ctx2, pg2, errs2 = new_page(br, width=390, height=844, init_script=NOAUDIO)
        ctx2.close()
        ctx, pg, errs = goto_app(br, 390, 844)
        pg.evaluate("""(json) => { const p = HB.parseBackupText(json); window.__bkApply = HB.applyBackupData(p); }""", bk['json'])
        pg.wait_for_timeout(1800)
        try:
            pg.wait_for_function('window.__hbReady === true', timeout=15000)
        except Exception:
            pass
        pg.wait_for_timeout(500)
        open_nag(pg)
        s32 = pg.evaluate("""() => ({ stored: JSON.parse(localStorage.getItem('hb:customVoices:v1') || '[]').length, cards: document.querySelectorAll('.cv-card').length,
          names: [...document.querySelectorAll('.cv-name')].map(e => e.textContent), active: HB.activeTone().id,
          same: (HB.getCustomVoices()[0] || {}).id === '%s' })""" % id1b)
        p32 = pick_val(pg)
        R.ok('C.30 빈 기기에 백업 복원 → 내 목소리 2개·선택 상태 복원 · 카드 2장 · activeTone custom:<id>',
             s32['stored'] == 2 and s32['cards'] == 2 and s32['names'] == ['첫째 목소리', '둘째 목소리'] and p32 == id1b
             and s32['active'] == 'custom:' + id1b and s32['same'], (p32, s32))
        R.ok('C.31 복원 후 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ C2. 네이티브 TTS/알람 연동 ═════════════════════════════
MOCK_NATIVE = """
window.__nativeCalls = []; window.__nativeItems = null; window.__nativeSpeak = [];
window.Capacitor = {
  isNativePlatform: function () { return true; },
  Plugins: { HaruAlarm: {
    syncScheduleAlarms: function (o) { window.__nativeCalls.push(['sync', o && o.items ? o.items.length : 0]); window.__nativeItems = o ? o.items : null; return Promise.resolve({ scheduled: o && o.items ? o.items.length : 0, nextAt: Date.now() + 3600000, nextTitle: '수학 개념' }); },
    getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33 }); },
    requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
    openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
    openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
    testAlarmNow: function (p) { window.__nativeCalls.push(['test', p && p.title]); return Promise.resolve(true); },
    saveVoiceClip: function (o) { window.__nativeCalls.push(['saveClip', o && o.key]); return Promise.resolve(true); },
    deleteVoiceClip: function () { return Promise.resolve(true); },
    speak: function (o) { window.__nativeSpeak.push(o); return Promise.resolve({ ok: true, utteranceId: 'ut-' + (window.__nativeSpeak.length) }); },
    stopSpeak: function () { window.__nativeCalls.push(['stopSpeak']); return Promise.resolve(true); },
    addListener: function () { return { remove: function () {} }; }
  } }
};
"""


def sec_native(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_app(br, 390, 844, init_script=MOCK_NATIVE)
        pg.wait_for_function("window.HaruNativeAlarm && window.HaruNativeAlarm.available === true", timeout=6000)
        pg.wait_for_timeout(600)
        open_nag(pg)
        cv = pg.evaluate("""() => { const list = [{ id: 'cva', name: '엄마 목소리', emoji: '👩', desc: '진짜 엄마', createdAt: 1 }, { id: 'cvb', name: '아빠 목소리', emoji: '👨', desc: '', createdAt: 2 }];
          localStorage.setItem('hb:customVoices:v1', JSON.stringify(list)); localStorage.setItem('hb:nagCustomVoice', JSON.stringify('cva'));
          return list.length; }""")
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(1200)
        open_nag(pg)
        # TTS 폴백이 네이티브 HaruAlarm.speak 로 가는지
        pg.click('.stage-card[data-stage="start"] .tts-btn'); pg.wait_for_timeout(250)
        s1 = pg.evaluate("() => ({ speak: window.__nativeSpeak.slice(), last: window.__hbLastSpoken, at: HB.activeTone().id })")
        R.ok('C2.01 네이티브 APK: 녹음 없는 내 목소리 🔊 듣기 → HaruAlarm.speak({lang:ko-KR, rate:1, pitch:1}) 폴백',
             len(s1['speak']) >= 1 and s1['at'] == 'custom:cva' and s1['speak'][-1]['lang'] == 'ko-KR' and s1['last']['via'] == 'native-tts'
             and s1['last']['tone'] == 'custom:cva' and len(s1['last']['text']) > 3, s1)

        # 알람 목록에 custom:<id> 반영 + 녹음 키 매칭
        key = 'custom:cva|math|start'
        pg.evaluate("""async (key) => {
          await new Promise((res) => { const rq = indexedDB.open('haru-block-media', 1);
            rq.onupgradeneeded = () => { try { rq.result.createObjectStore('rec'); } catch (e) {} };
            rq.onsuccess = () => { const db = rq.result; const tx = db.transaction('rec','readwrite');
              tx.objectStore('rec').put(new Blob([new Uint8Array([5,5,5])], { type: 'audio/webm' }), key);
              tx.oncomplete = () => { db.close(); res(); }; }; });
          const recs = JSON.parse(localStorage.getItem('hb:recs:v1') || '{}'); recs[key] = { sec: 3, at: 111 }; localStorage.setItem('hb:recs:v1', JSON.stringify(recs));
        }""", key)
        pg.evaluate("() => { try { window.HaruNativeAlarm.syncNow(true); } catch (e) {} }")
        pg.wait_for_timeout(1200)
        s2 = pg.evaluate("""() => { const items = window.__nativeItems || []; const it = items.find(x => x.voice === 'custom:cva' && x.voiceKey);
          return { n: items.length, item: it, allCustom: items.filter(x => x.voice === 'custom:cva').length, sample: items[0] || null,
                   clips: (window.__nativeCalls || []).filter(c => c[0] === 'saveClip').length }; }""")
        R.ok('C2.02 네이티브 알람 목록: voice=custom:cva · voiceKey=custom:cva|math|start · body 문구 · packName/voiceChip 내 목소리 · 클립 미러링',
             s2['n'] > 0 and s2['allCustom'] > 0 and s2['item'] and s2['item']['voiceKey'] == key and len(s2['item']['body']) > 3
             and s2['item']['packName'] == '엄마 목소리' and s2['item']['voiceChip'] == '내 목소리' and s2['clips'] >= 1, s2)

        # 알람 배너도 내 목소리 배지·문구
        al = pg.evaluate("""() => { const b = HB.getSched().find(x => x.title === '수학 개념') || HB.getSched()[0]; HB.fireAlarm(b, 'start');
          const el = document.querySelector('#alarmBanner'); return { show: el.classList.contains('show'), badge: el.querySelector('.alarm-badge') ? el.querySelector('.alarm-badge').textContent : '',
            kicker: el.querySelector('.alarm-kicker') ? el.innerText : '', last: window.__hbLastAlarm }; }""")
        R.ok('C2.03 알람 배너: 🎙 내 목소리 배지 · 이름 kicker · __hbLastAlarm.voice=custom:cva',
             al['show'] and al['badge'] == '🎙 내 목소리' and '엄마 목소리' in al['kicker'] and al['last']['voice'] == 'custom:cva', al)
        R.ok('C2.04 네이티브 연동 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ D. 반응형(3 화면) ═════════════════════════════
def sec_responsive(pw):
    br = launch(pw)
    try:
        for (w, h, scheme, shot_prefix) in [(390, 844, 'light', 'v133-01-custom-voices-390.png'), (412, 915, 'light', 'v133-06-custom-voices-412x915.png'),
                                             (320, 568, 'light', 'v133-07-custom-voices-320.png'), (390, 844, 'dark', 'v133-03-custom-voices-dark-390.png')]:
            ctx, pg, errs = goto_app(br, w, h, scheme)
            open_nag(pg)
            make_voice(pg, '엄마 목소리', '👩', '부드럽게 깨워 주는 진짜 엄마 목소리')
            make_voice(pg, '아빠 목소리', '👨', '낮고 든든하게 불러요')
            unlock(pg)
            pg.click('.cv-card .cv-main'); pg.wait_for_timeout(390)
            pg.wait_for_timeout(2500)  # 선택 토스트가 사라진 뒤 스크린샷
            m = pg.evaluate("""() => {
              const iw = innerWidth; const out = { sw: document.documentElement.scrollWidth, bsw: document.body.scrollWidth, iw: iw,
                cards: [...document.querySelectorAll('.cv-card')].map(c => { const r = c.getBoundingClientRect(); const nm = c.querySelector('.cv-name').getBoundingClientRect(); const ed = c.querySelector('.cv-edit').getBoundingClientRect(); return { l: r.left, r: r.right, w: r.width, nameR: nm.right, editL: ed.left, editW: ed.width, editH: ed.height }; }),
                add: (() => { const r = document.querySelector('#cvAddBtn').getBoundingClientRect(); return [r.left, r.right, r.height]; })(),
                stageBtns: [...document.querySelectorAll('.stage-card[data-stage="start"] .rec-btn')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), b.textContent.trim()]; }),
                hero: (() => { const r = document.querySelector('#nagRecNow').getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })(),
                cardActive: document.querySelectorAll('.cv-card.active').length, tabs: document.querySelectorAll('#tabbarInner .tab-btn').length };
              return out; }""")
            ok = (m['sw'] <= w and m['bsw'] <= w and m['cardActive'] == 1 and len(m['cards']) == 2
                  and all(c['l'] >= -0.5 and c['r'] <= w + 0.5 and c['nameR'] <= c['editL'] + 0.5 and c['editW'] >= 44 and c['editH'] >= 44 for c in m['cards'])
                  and m['add'][0] >= 0 and m['add'][1] <= w + 0.5 and m['add'][2] >= 60)
            R.ok('D.%s %dx%d %s: 내 목소리 카드 2장·선택 1 · 가로 넘침 0 · 이름↔✏️ 겹침 0 · ✏️ 44px · 추가 버튼 60px+ · 탭 5개' % (scheme, w, h, shot_prefix),
                 ok and m['tabs'] == 5, m)
            # 스크린샷(헤더 아래로 내 목소리 섹션 제목이 보이게)
            pg.evaluate("() => { const el = document.querySelector('.cv-sect-title'); if (el) { const y = el.getBoundingClientRect().top + window.scrollY - 84; window.scrollTo(0, y); } }")
            pg.wait_for_timeout(350)
            pg.screenshot(path=str(SHOTS / shot_prefix))
            R.ok('D.%s %dx%d: 콘솔/페이지 오류 0' % (scheme, w, h), len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
            ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    serve(8990)
    sec_static()
    with sync_playwright() as pw:
        sec_gate(pw)
        sec_custom(pw)
        sec_native(pw)
        sec_responsive(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-v13_3.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t else 1)
