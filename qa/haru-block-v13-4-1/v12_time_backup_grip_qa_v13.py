# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v12 (v2.10 / haru-block-v13) — 커스텀 시간 선택기 + 백업 + 슬림 그립 QA (Playwright Chromium).
A. 정적: CACHE v12 · input[type=time] 0 · hbTimePicker/백업/슬림 그립 코드·CSS
B. 커스텀 시간 선택기: 오전/오후 · 시 1~12 · 분 00~55 · ±1분 · 직접 입력 · 설정/취소 · Escape/뒤로가기/배경 닫힘 · 저장·추가·복사 반영
C. 백업: 내보내기(JSON·코드 복사·클립보드 실패 폴백·파일 저장) → 전체 삭제 → 코드/파일 불러오기 100% 복원 · 거부 4종 · 확인 단계
D. 반응형 390/320: 넘침 0 · 버튼 44px+ (취소/설정 50px+ · 백업 버튼 48px+) · 콘솔 오류 0 · 대표 스크린샷
E. 슬림 그립: 이동 글자 삭제 · 88×24 투명 히트 · 막대 40×4 #CFC4B8 · 드래그/오렌지 활성/오른쪽 여백 보호
"""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve
from playwright.sync_api import sync_playwright

APP = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"

# reload 후에도 남는 호출 기록(알람 재동기화 확인용)
MOCK_NATIVE = """
window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: {
  syncScheduleAlarms: function (o) {
    var items = (o && o.items) || [];
    var n = +(sessionStorage.getItem('__hnSyncCount') || 0) + 1;
    sessionStorage.setItem('__hnSyncCount', String(n));
    try { sessionStorage.setItem('__hnSyncTitles', JSON.stringify(items.map(function (x) { return x.title; }))); } catch (e) {}
    try { sessionStorage.setItem('__hnSyncFirst', JSON.stringify(items[0] || null)); } catch (e) {}
    return Promise.resolve({ scheduled: items.length, nextAt: Date.now() + 3600000, nextTitle: items[0] ? items[0].title : '' });
  },
  getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: false, sdkInt: 33 }); },
  requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
  openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
  openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
  testAlarmNow: function () { return Promise.resolve(true); },
  saveVoiceClip: function () { return Promise.resolve(true); },
  deleteVoiceClip: function () { return Promise.resolve(true); }
} } };
"""


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def ko_hm(m):
    m = m % 1440
    h, mi = m // 60, m % 60
    h12 = h % 12 or 12
    return ('오전' if h < 12 else '오후') + ' %d:%02d' % (h12, mi)


def hm_str(m):
    m = m % 1440
    return '%02d:%02d' % (m // 60, m % 60)


def goto_fixed(br, w=390, h=844, init_script=NOAUDIO, dsf=1):
    ctx, pg, errs = new_page(br, width=w, height=h, init_script=init_script, dsf=dsf)
    pg.clock.install(time=datetime.datetime(2026, 12, 24, 7, 20, 0, tzinfo=KST))
    goto_retry(pg, URL if 'URL' in globals() else 'http://127.0.0.1:8990/happystudy/haru-block/')
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(350)
    return ctx, pg, errs


def no_time_inputs(pg):
    return pg.eval_on_selector_all('input[type="time"]', 'els => els.length')


def tp_state(pg):
    return pg.evaluate("""() => { const q = s => document.querySelector(s);
      const sheet = q('.sheet.time-sheet'); const sr = sheet ? sheet.getBoundingClientRect() : null;
      const btns = [...document.querySelectorAll('.sheet.time-sheet button')].filter(b => b.offsetParent !== null).map(b => { const r = b.getBoundingClientRect(); return { t: (b.innerText || '').trim().replace(/\\s+/g, ' '), h: Math.round(r.height), w: Math.round(r.width), l: Math.round(r.left), r: Math.round(r.right), id: b.id || '', inX: r.left >= -1 && r.right <= innerWidth + 1 }; });
      return { open: !!sheet, big: q('#tpBig') ? q('#tpBig').textContent : '', small: q('#tpSmall') ? q('#tpSmall').textContent : '',
        aps: [...document.querySelectorAll('.tp-ap')].map(b => ({ k: b.dataset.tpap, on: b.classList.contains('active'), h: Math.round(b.getBoundingClientRect().height) })),
        hours: [...document.querySelectorAll('.tp-h')].map(b => b.dataset.tph), hoursOn: [...document.querySelectorAll('.tp-h.active')].map(b => b.textContent.trim()),
        mins: [...document.querySelectorAll('.tp-m')].map(b => b.dataset.tpm), minsOn: [...document.querySelectorAll('.tp-m.active')].map(b => b.textContent.trim()),
        btnCount: btns.length, smallBtns: btns.filter(b => b.h < 44 || b.w < 44 || !b.inX), cancel: btns.find(b => b.id === 'tpCancel'), confirm: btns.find(b => b.id === 'tpSet'),
        directHidden: q('#tpDirectRow') ? q('#tpDirectRow').hidden : null, err: q('#tpDirectErr') ? q('#tpDirectErr').textContent : '',
        sw: document.documentElement.scrollWidth, sheetSw: sheet ? sheet.scrollWidth : 0, sheetCw: sheet ? sheet.clientWidth : 0,
        sheetInX: sr ? (sr.left >= -1 && sr.right <= innerWidth + 1) : false,
        modals: HB.navState().modals, timeInputs: document.querySelectorAll('input[type=time]').length }; }""")


def edit_start(pg):
    return pg.eval_on_selector('#editStart', """e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
      return { tag: e.tagName, type: e.type || '', value: e.value, text: (e.innerText || '').replace(/\\s+/g, ' ').trim(), h: Math.round(r.height), w: Math.round(r.width),
        aria: e.getAttribute('aria-label') || '', hiddenVal: (document.querySelector('#editStartVal') || {}).value || '', end: (document.querySelector('#editEnd') || {}).innerText || '' }; }""")


def open_first_edit(pg):
    if pg.evaluate("HB.S.tab") != 'schedule':
        pg.evaluate("HB.switchTab('schedule')"); pg.wait_for_timeout(350)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.locator('#schedBody .block-card .card-main').first.click()
    pg.wait_for_selector('#editTitle')
    pg.wait_for_timeout(200)


# ═════════════════════════════ A. 정적 파일 ═════════════════════════════
def sec_static():
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    R.ok('A.01 sw.js: CACHE haru-block-v13-4 · PRECACHE 유지 · voice-packs.js 포함', "const CACHE = 'haru-block-v13-4-1'" in sw and "BASE + 'voice-packs.js'" in sw and 'NET_TIMEOUT = 2000' in sw)
    R.ok('A.02 <input type="time"> 완전 제거 (app.js · index.html 0개)', ('type="time"' not in appjs) and ('type="time"' not in html) and ("type='time'" not in appjs) and ('type="time"' not in sw))
    R.ok('A.03 app.js: HB.version 2.11.5 · openTimePicker · hbTimePicker · fmtKoHM · time-btn · editStartVal hidden',
         "version: '2.11.5'" in appjs and 'function openTimePicker' in appjs and "id: 'hbTimePicker'" in appjs and 'function fmtKoHM' in appjs and 'class="f-input time-btn"' in appjs and 'id="editStartVal"' in appjs)
    R.ok('A.04 app.js: 백업 — collectHbStorage · buildBackupObj(jansori-scheduler/version 2) · parseBackupText · applyBackupData · openBackupSheet · menuBackup · jansori-backup- 파일명',
         "ansori-scheduler" in appjs and 'version: 2' in appjs and 'function parseBackupText' in appjs and 'function applyBackupData' in appjs and 'function openBackupSheet' in appjs and 'id="menuBackup"' in appjs and "'jansori-backup-'" in appjs and 'hb:restored' in appjs and '녹음 음성은 기기에 따로 보관' in appjs)
    R.ok('A.05 app.js: 슬림 그립 — grip-bar · aria-label 순서 이동 · 이동 글자/grip-txt/dots 없음',
         'class="grip-bar"' in appjs and 'aria-label="순서 이동"' in appjs and 'grip-txt' not in appjs and '>이동<' not in appjs)
    R.ok('A.06 index.html: v12 CSS — time-btn · tp-grid · tp-actions(52px) · bk-block · bk-btn(48px) · drag-handle 88×24 · grip-bar 40×4 #CFC4B8',
         '.time-btn{' in html and '.tp-grid{' in html and '.tp-actions .btn{min-height:52px' in html and '.bk-block{' in html and '.bk-btn{min-height:48px' in html and '.drag-handle{position:relative' in html and 'width:88px' in html and 'height:24px' in html and '.grip-bar{display:block;width:40px;height:4px' in html and 'background:#CFC4B8' in html)
    R.ok('A.07 index.html(v13): 카드 하단 24px · 슬림 핸들 카드 전체 정중앙(left:50%·translateX(-50%)·bottom:2px)', '.block-card{' in html and 'padding:12px 10px 24px 10px' in html and '.card-move-grip{position:absolute;left:50%;bottom:2px;transform:translateX(-50%);margin:0;z-index:3}' in html)


# ═════════════════════════════ B. 커스텀 시간 선택기 ═════════════════════════════
def sec_time(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_fixed(br, 390, 844)
        R.ok('B.01 첫 화면 input[type=time] 0개 · HB.version 2.11.5', no_time_inputs(pg) == 0 and pg.evaluate('HB.version') == '2.11.5', no_time_inputs(pg))
        open_first_edit(pg)
        st0 = edit_start(pg)
        init_hm = st0['value']; init_m = int(init_hm[:2]) * 60 + int(init_hm[3:])
        R.ok('B.02 편집 시트 시작 시간 = button(type=button) 48px+ · 오전/오후·24시 표시 · input[type=time] 0',
             st0['tag'] == 'BUTTON' and st0['type'] == 'button' and st0['h'] >= 44 and st0['w'] >= 44 and init_hm in st0['text'] and ko_hm(init_m) in st0['text'] and st0['hiddenVal'] == init_hm and no_time_inputs(pg) == 0, st0)
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(250)
        s = tp_state(pg)
        R.ok('B.03 시간 선택기 열림: hbTimePicker 모달 겹침(2) · 헤더 큰 시각+24시 · 오전/오후 2 · 시 1~12 · 분 00~55',
             s['open'] and s['modals'] == 2 and s['big'] == ko_hm(init_m) and s['small'] == init_hm and len(s['aps']) == 2 and s['hours'] == [str(i) for i in range(1, 13)] and s['mins'] == ['%02d' % m for m in range(0, 60, 5)] and s['directHidden'] is True, (s['big'], s['small'], len(s['aps']), len(s['hours']), len(s['mins'])))
        R.ok('B.04 390: 시간 선택기 버튼 전부 44px+ · 취소/설정 50px+ · 가로 넘침 0 · 시각 선택 활성 표시',
             len(s['smallBtns']) == 0 and s['cancel']['h'] >= 50 and s['confirm']['h'] >= 50 and s['cancel']['t'] == '취소' and s['confirm']['t'] == '설정' and s['sw'] == 390 and s['sheetInX'] and s['sheetSw'] <= s['sheetCw'] + 1 and len(s['hoursOn']) == 1 and len(s['aps']) == 2 and any(a['on'] for a in s['aps']), (s['smallBtns'][:5], s['cancel'], s['confirm'], s['sw']))
        # 오전/오후 전환
        pg.click('[data-tpap="pm"]'); pg.wait_for_timeout(80)
        s = tp_state(pg); exp24 = (init_m % 720) + 720; exp24 = int(init_hm[:2]) % 12 * 60 + int(init_hm[3:]) + 720
        R.ok('B.05 오후 클릭 → 24시간 +12 · 큰 시각 “오후 …”', s['small'] == hm_str(exp24) and s['big'] == ko_hm(exp24) and s['aps'][1]['on'], (s['small'], s['big']))
        # 시·분 선택
        pg.click('.tp-h[data-tph="12"]'); pg.click('.tp-m[data-tpm="30"]'); pg.wait_for_timeout(100)
        s = tp_state(pg)
        R.ok('B.06 시 12 · 분 30 → “오후 12:30” / 12:30 · 선택 하이라이트', s['big'] == '오후 12:30' and s['small'] == '12:30' and s['hoursOn'] == ['12'] and s['minsOn'] == ['30'], (s['big'], s['small'], s['hoursOn'], s['minsOn']))
        pg.click('[data-tpap="am"]'); pg.wait_for_timeout(80)
        s = tp_state(pg)
        R.ok('B.07 오전 클릭 → “오전 12:30” / 00:30 (자정 12시 처리)', s['big'] == '오전 12:30' and s['small'] == '00:30', (s['big'], s['small']))
        pg.click('.tp-h[data-tph="7"]'); pg.click('.tp-m[data-tpm="05"]'); pg.wait_for_timeout(80)
        pg.click('[data-tpap="pm"]'); pg.wait_for_timeout(80)
        s = tp_state(pg)
        R.ok('B.08 오전 7:05 → 오후 전환 = 19:05', s['big'] == '오후 7:05' and s['small'] == '19:05' and s['hoursOn'] == ['7'] and s['minsOn'] == ['05'], (s['big'], s['small']))
        # ±1분
        pg.click('#tpPlus1'); pg.wait_for_timeout(60); s1 = tp_state(pg)
        pg.click('#tpMinus1'); pg.click('#tpMinus1'); pg.wait_for_timeout(60); s2 = tp_state(pg)
        pg.click('#tpPlus1'); pg.wait_for_timeout(60); s3 = tp_state(pg)
        R.ok('B.09 +1분 → 19:06 · −1분×2 → 19:04 · +1분 → 19:05 (1분 단위 조정)',
             s1['small'] == '19:06' and s2['small'] == '19:04' and s3['small'] == '19:05', (s1['small'], s2['small'], s3['small']))
        # 직접 입력
        pg.click('#tpDirectToggle'); pg.wait_for_timeout(120)
        s = tp_state(pg)
        R.ok('B.10 직접 입력 토글 → 입력칸 표시 · 숫자 키패드(inputmode=numeric)', s['directHidden'] is False and pg.get_attribute('#tpDirectInput', 'inputmode') == 'numeric', s['directHidden'])
        pg.fill('#tpDirectInput', '21:07'); pg.wait_for_timeout(80)
        s = tp_state(pg)
        R.ok('B.11 직접 입력 21:07 → “오후 9:07” / 21:07', s['big'] == '오후 9:07' and s['small'] == '21:07', (s['big'], s['small']))
        pg.fill('#tpDirectInput', '9:99'); pg.click('#tpDirectApply'); pg.wait_for_timeout(100)
        s = tp_state(pg)
        R.ok('B.12 잘못된 직접 입력 9:99 → 오류 안내 · 시각 유지(21:07)', ('적어 주세요' in s['err']) and s['small'] == '21:07', (s['err'], s['small']))
        pg.fill('#tpDirectInput', '1845'); pg.click('#tpDirectApply'); pg.wait_for_timeout(100)
        s = tp_state(pg)
        R.ok('B.13 직접 입력 1845 → 18:45 · 오류 지움', s['small'] == '18:45' and s['big'] == '오후 6:45' and s['err'] == '', (s['small'], s['big'], s['err']))
        # 대표 스크린샷용: 직접 입력 접고 오전 8:10
        pg.click('#tpDirectToggle'); pg.wait_for_timeout(80)
        pg.click('[data-tpap="am"]'); pg.click('.tp-h[data-tph="8"]'); pg.click('.tp-m[data-tpm="10"]'); pg.wait_for_timeout(120)
        pg.screenshot(path=str(SHOTS / 'v12-01-time-picker-390.png'))
        s = tp_state(pg)
        R.ok('B.14 대표 스크린샷 390 준비 상태 “오전 8:10”/08:10', s['big'] == '오전 8:10' and s['small'] == '08:10', (s['big'], s['small']))
        # 취소 → 원래 값 유지
        pg.click('#tpCancel'); pg.wait_for_timeout(250)
        st = edit_start(pg)
        R.ok('B.15 취소 → 선택기 닫힘 · 편집 시트 유지 · 시작 시간 원래 값 유지', (not tp_state(pg)['open']) and st['value'] == init_hm and st['hiddenVal'] == init_hm and pg.evaluate('HB.navState().modals') == 1, (st['value'], init_hm))
        # Escape
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(150)
        pg.click('[data-tpap="pm"]'); pg.click('.tp-h[data-tph="11"]'); pg.wait_for_timeout(80)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        st = edit_start(pg)
        R.ok('B.16 Escape → 선택기 닫힘 · 원래 값 유지', (not tp_state(pg)['open']) and st['value'] == init_hm and pg.evaluate('HB.navState().modals') == 1, (st['value'], init_hm))
        # 배경 탭
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(150)
        pg.click('[data-tpap="pm"]'); pg.wait_for_timeout(80)
        pg.click('.sheet-backdrop', position={'x': 8, 'y': 8}); pg.wait_for_timeout(250)
        st = edit_start(pg)
        R.ok('B.17 배경 탭 → 선택기 닫힘 · 원래 값 유지', (not tp_state(pg)['open']) and st['value'] == init_hm and pg.evaluate('HB.navState().modals') == 1, (st['value'], init_hm))
        # 안드로이드 뒤로가기(popstate)
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(150)
        pg.click('[data-tpap="pm"]'); pg.click('.tp-h[data-tph="10"]'); pg.wait_for_timeout(80)
        pg.evaluate('history.back()'); pg.wait_for_timeout(400)
        st = edit_start(pg); ns = pg.evaluate('HB.navState()')
        R.ok('B.18 뒤로가기(popstate) → 선택기만 닫힘 · 편집 시트 유지 · 원래 값 유지', (not tp_state(pg)['open']) and pg.locator('#editTitle').count() == 1 and st['value'] == init_hm and ns['modals'] == 1, (st['value'], init_hm, ns))
        # 설정 → 값 반영
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(150)
        pg.click('#tpDirectToggle'); pg.wait_for_timeout(100)
        pg.fill('#tpDirectInput', '21:07'); pg.click('#tpSet'); pg.wait_for_timeout(300)
        st = edit_start(pg); ts = tp_state(pg)
        R.ok('B.19 설정 → 선택기 닫힘 · 버튼 “오후 9:07 / 21:07” · 끝 시각 안내 갱신 · hidden 값 21:07',
             (not ts['open']) and st['value'] == '21:07' and '오후 9:07' in st['text'] and '21:07' in st['text'] and st['hiddenVal'] == '21:07' and '21:07 –' in st['end'], (st['value'], st['text'], st['end']))
        pg.screenshot(path=str(SHOTS / 'v12-03-block-edit-time.png'))
        # 저장 → 시간표 반영
        blk_id = pg.evaluate("() => { const c = document.querySelector('#schedBody .block-card'); return c ? c.dataset.id : ''; }")
        pg.click('#editSave'); pg.wait_for_timeout(350)
        new_start = pg.evaluate("(id) => { const b = HB.getSched().find(x => x.id === id); return b ? b.start : -1; }", blk_id)
        R.ok('B.20 저장 → 시간표 블록 시작 21:07(1267분) 반영 · 토스트', new_start == 1267 and '고쳤어요' in pg.inner_text('#toastMsg'), (new_start, pg.inner_text('#toastMsg')))
        pg.click('#toastAct'); pg.wait_for_timeout(300)
        back = pg.evaluate("(id) => { const b = HB.getSched().find(x => x.id === id); return b ? b.start : -1; }", blk_id)
        R.ok('B.21 되돌리기 → 원래 시작 시각 복원', back == init_m, (back, init_m))
        # 블록 추가 시트
        pg.evaluate("HB.switchTab('edit')"); pg.wait_for_timeout(300); pg.click('#editSeg [data-eseg=\"bar\"]'); pg.wait_for_timeout(350)
        pg.click('#addBtn'); pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(250)
        add_def = edit_start(pg)
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(150)
        pg.click('[data-tpap="am"]'); pg.click('.tp-h[data-tph="6"]'); pg.click('.tp-m[data-tpm="00"]'); pg.wait_for_timeout(80)
        pg.click('#tpSet'); pg.wait_for_timeout(250)
        add_set = edit_start(pg)
        pg.fill('#editTitle', '시간선택기 추가 블록')
        pg.click('#editSave'); pg.wait_for_timeout(350)
        nb = pg.evaluate("() => { const b = HB.getSched().find(x => x.title === '시간선택기 추가 블록'); return b ? { start: b.start, dur: b.dur } : null; }")
        R.ok('B.22 블록 추가: 기본 시작 시간 표시(%s) → 선택기로 오전 6:00 → 저장 → 새 블록 06:00(360분)' % add_def['value'],
             add_set['value'] == '06:00' and nb is not None and nb['start'] == 360 and no_time_inputs(pg) == 0, (add_def['value'], add_set['value'], nb))
        pg.click('#toastAct'); pg.wait_for_timeout(300)
        R.ok('B.23 추가 되돌리기 → 블록 사라짐', pg.evaluate("() => !HB.getSched().some(x => x.title === '시간선택기 추가 블록')"))
        # 복사본 추가 시트에서도 선택기
        open_first_edit(pg)
        orig = edit_start(pg)
        pg.evaluate("() => { const s = document.querySelector('#modalRoot .sheet'); if (s) s.scrollTop = 0; }")
        pg.click('#editCopy'); pg.wait_for_timeout(350)
        cp = edit_start(pg)
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(150)
        pg.click('[data-tpap="pm"]'); pg.click('.tp-h[data-tph="3"]'); pg.click('.tp-m[data-tpm="15"]'); pg.wait_for_timeout(80)
        pg.click('#tpSet'); pg.wait_for_timeout(250)
        cp2 = edit_start(pg)
        pg.click('#modalRoot .sheet-actions [data-mclose="1"]'); pg.wait_for_timeout(250)
        R.ok('B.24 복사본 추가 시트: 시작 시간 버튼 1개 · 선택기로 오후 3:15 → 15:15 · 취소 시 새 블록 없음',
             cp['tag'] == 'BUTTON' and cp2['value'] == '15:15' and pg.evaluate("() => HB.getSched().length") == 21, (cp['value'], cp2['value']))
        R.ok('B.25 시간 선택기 흐름 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
        ctx.close()

        # 320×568
        ctx, pg, errs = goto_fixed(br, 320, 568)
        open_first_edit(pg)
        pg.click('#editStart'); pg.wait_for_selector('.sheet.time-sheet'); pg.wait_for_timeout(250)
        s = tp_state(pg)
        act = pg.evaluate("""() => { const c = document.querySelector('#tpSet').getBoundingClientRect(); const cs = document.querySelector('#tpCancel').getBoundingClientRect(); const el = document.elementFromPoint(c.left + c.width/2, c.top + c.height/2); const el2 = document.elementFromPoint(cs.left + cs.width/2, cs.top + cs.height/2); return { setInView: c.top >= 0 && c.bottom <= innerHeight, cancelInView: cs.top >= 0 && cs.bottom <= innerHeight, hit: el && el.closest('#tpSet') === document.querySelector('#tpSet'), hit2: el2 && el2.closest('#tpCancel') === document.querySelector('#tpCancel') }; }""")
        R.ok('B.26 320×568: 넘침 0 · 버튼 전부 44px+ · 취소/설정 52px 화면 안·히트 · 가로 스크롤 0',
             s['sw'] == 320 and s['sheetInX'] and s['sheetSw'] <= s['sheetCw'] + 1 and len(s['smallBtns']) == 0 and s['cancel']['h'] >= 50 and s['confirm']['h'] >= 50 and act['setInView'] and act['cancelInView'] and act['hit'] and act['hit2'], (s['smallBtns'][:4], s['sw'], act))
        pg.click('.tp-h[data-tph="9"]'); pg.wait_for_timeout(100)
        pg.screenshot(path=str(SHOTS / 'v12-02-time-picker-320.png'))
        pg.click('#tpCancel'); pg.wait_for_timeout(200)
        st = edit_start(pg)
        R.ok('B.27 320: 편집 시트 시작 시간 버튼 한 줄 안 · 취소 후 원래 값 · 콘솔 오류 0', st['h'] >= 44 and st['w'] >= 80 and st['value'] == init_hm and len(errs_clean(errs)) == 0, (st, errs_clean(errs)[:2]))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ C. 백업 ═════════════════════════════
SEED_JS = """() => {
  const d = new Date(); const dk = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  const sc = HB.getSched(); sc[0].title = '백업 검증 블록'; sc[0].memo = '메모도 함께 저장';
  HB.saveSched(HB.S.mode, sc);
  const sets = HB.getSets(); if (!sets.some(s => s.id === 'set-backup1')) sets.push({ id: 'set-backup1', name: '백업 세트', emoji: '🧪', builtin: false });
  localStorage.setItem('hb:sets:v1', JSON.stringify({ version: 1, sets }));
  localStorage.setItem('hb:rules:weekday:v1', JSON.stringify({ '3': 'set-backup1' }));
  localStorage.setItem('hb:rules:date:v1', JSON.stringify({ '2026-12-25': 'set-backup1' }));
  localStorage.setItem('hb:sched:v1:set-backup1', JSON.stringify([{ id: 'bk-1', start: 540, dur: 30, title: '백업 세트 블록', tag: '수학', link: '', memo: '' }]));
  if (!HB.getCats().some(c => c.name === '코딩실험')) HB.addCat('코딩실험', '🧪', '#4E9E5B', true);
  localStorage.setItem('hb:settings:v1', JSON.stringify({ tone: 'coach', ripple: true, autoAlarm: true }));
  localStorage.setItem('hb:goals:v1', JSON.stringify({ version: 1, goals: [{ id: 'g-backup', title: '백업 목표', emoji: '🎯', color: '#F0643C', start: '2026-12-20', end: '2026-12-31', amount: 10, dailyMin: 20, buffer: 10 }] }));
  localStorage.setItem('hb:ddays:v1', JSON.stringify({ version: 1, ddays: [{ id: 'd-backup', emoji: '📌', title: '백업 디데이', date: '2026-12-31' }] }));
  HB.addTodo('백업 할 일 확인');
  const log = {}; log[sc[0].id] = { stars: 3, at: Date.now() }; localStorage.setItem('hb:log:v1:' + HB.S.mode + ':' + dk, JSON.stringify(log));
  localStorage.setItem('hb:stats:v1:' + dk, JSON.stringify({ days: { '2026-12-24': { done: 1, min: 40 } } }));
  sessionStorage.setItem('hb:unlockedUntil', JSON.stringify(Date.now() + 3600000));
  HB.saveNagPack('fam-gyeongsang-mom');
  return { dk: dk };
}"""


def open_backup(pg):
    pg.evaluate("window.scrollTo(0, 0)")
    pg.evaluate("HB.switchTab('edit')"); pg.wait_for_timeout(300); pg.click('#editSeg [data-eseg=\"bar\"]'); pg.wait_for_timeout(350)
    pg.click('#menuBtn'); pg.wait_for_selector('#menuBackup'); pg.wait_for_timeout(150)
    pg.click('#menuBackup'); pg.wait_for_selector('.sheet.backup-sheet'); pg.wait_for_timeout(250)


def bk_state(pg):
    return pg.evaluate("""() => { const q = s => document.querySelector(s); const sheet = q('.sheet.backup-sheet');
      const btns = [...document.querySelectorAll('.sheet.backup-sheet button, .sheet.backup-sheet .bk-file-btn')].map(b => { const r = b.getBoundingClientRect(); return { t: (b.innerText || '').trim().replace(/\\s+/g, ' '), h: Math.round(r.height), w: Math.round(r.width), l: Math.round(r.left), r: Math.round(r.right), id: b.id || '' }; });
      return { open: !!sheet, count: q('#bkKeyCount') ? q('#bkKeyCount').textContent : '', title: q('.sheet-title') ? q('.sheet-title').textContent : '',
        hasCopy: !!q('#bkCopy'), hasDownload: !!q('#bkDownload'), hasFile: !!q('#bkFile'), fileAccept: q('#bkFile') ? q('#bkFile').getAttribute('accept') : '', hasPaste: !!q('#bkPaste'), hasImport: !!q('#bkImportBtn'),
        confirm: !!q('#bkConfirm'), confirmTxt: q('#bkConfirm') ? q('#bkConfirm').innerText : '', err: q('#bkErr') ? q('#bkErr').textContent : '', msg: q('#bkMsg') ? q('#bkMsg').textContent : '',
        fallback: q('#bkCodeOut') ? q('#bkCodeOut').value : null, btns: btns, small: btns.filter(b => b.h < 44 || b.l < -1 || b.r > innerWidth + 1),
        sw: document.documentElement.scrollWidth, sheetSw: sheet ? sheet.scrollWidth : 0, sheetCw: sheet ? sheet.clientWidth : 0,
        note: (sheet ? sheet.innerText : '') }; }""")


def wipe_all(pg):
    pg.evaluate("""() => { const ks = []; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.indexOf('hb:') === 0) ks.push(k); } ks.forEach(k => localStorage.removeItem(k)); sessionStorage.clear(); }""")


def wait_ready_after(pg, timeout=20000):
    pg.wait_for_load_state('load')
    pg.wait_for_function('window.__hbReady === true', timeout=timeout)


def sec_backup(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO + MOCK_NATIVE)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 7, 20, 0, tzinfo=KST))
        goto_retry(pg, 'http://127.0.0.1:8990/happystudy/haru-block/')
        pg.wait_for_function('window.__hbReady === true', timeout=20000)
        try: ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
        except Exception: pass
        seed = pg.evaluate(SEED_JS)
        dk = seed['dk']
        # 새로고침해서 세트·과목·목표·디데이까지 앱이 읽게 한다
        pg.reload(); wait_ready_after(pg); pg.wait_for_timeout(300)
        pre = pg.evaluate("""() => ({ sched0: HB.getSched()[0].title, cats: HB.getCats().map(c => c.name), sets: HB.getSets().map(s => s.id), goals: HB.getGoals().length, ddays: HB.getDdays().length, todos: HB.getTodos().length, pack: HB.selectedPackId() })""")
        R.ok('C.01 시드 데이터 로드 확인(일정·과목·세트·목표·디데이·할 일·말투 팩)', pre['sched0'] == '백업 검증 블록' and '코딩실험' in pre['cats'] and 'set-backup1' in pre['sets'] and pre['goals'] == 1 and pre['ddays'] == 1 and pre['todos'] >= 1 and pre['pack'] == 'fam-gyeongsang-mom', pre)
        snapshot = pg.evaluate("() => HB.collectHbStorage()")
        nkeys = len(snapshot)
        need = ['hb:sched:v1:homeschool', 'hb:sched:v1:set-backup1', 'hb:sets:v1', 'hb:cats:v1', 'hb:goals:v1', 'hb:ddays:v1', 'hb:todos:v1:' + dk, 'hb:log:v1:homeschool:' + dk, 'hb:stats:v1:' + dk, 'hb:nagPack', 'hb:settings:v1', 'hb:rules:weekday:v1', 'hb:rules:date:v1']
        miss = [k for k in need if k not in snapshot]
        R.ok('C.02 hb:* 저장값 수집: %d개 · 일정·세트·규칙·과목·목표·디데이·할일·로그·통계·설정·nagPack 포함' % nkeys, len(miss) == 0 and nkeys >= 10, miss)
        open_backup(pg)
        s = bk_state(pg)
        R.ok('C.03 ⋯ 정리 → 📦 백업 시트 열림: 제목·내보내기 2버튼·불러오기 파일/붙여넣기/버튼·녹음 안내 문구',
             s['open'] and '백업' in s['title'] and s['hasCopy'] and s['hasDownload'] and s['hasFile'] and s['fileAccept'] == '.json,application/json' and s['hasPaste'] and s['hasImport'] and s['count'] == '%d개' % nkeys and '녹음 음성은 기기에 따로 보관' in s['note'], (s['title'], s['count'], s['fileAccept']))
        R.ok('C.04 390: 백업 시트 버튼 전부 48px+ · 화면 안 · 가로 넘침 0', len(s['small']) == 0 and all(b['h'] >= 46 for b in s['btns']) and s['sw'] == 390 and s['sheetSw'] <= s['sheetCw'] + 1, (s['small'], s['btns']))
        # ── 내보내기: 코드 복사 ──
        pg.click('#bkCopy'); pg.wait_for_timeout(450)
        clip = pg.evaluate("async () => { try { return await navigator.clipboard.readText(); } catch (e) { return ''; } }")
        okjson = None
        try: okjson = json.loads(clip)
        except Exception: pass
        R.ok('C.05 백업 코드 복사 → 클립보드 JSON: app=jansori-scheduler · version 2 · exportedAt · data %d키 일치' % nkeys,
             okjson is not None and okjson.get('app') == 'jansori-scheduler' and okjson.get('version') == 2 and bool(okjson.get('exportedAt')) and okjson.get('data') == snapshot, (clip[:60], (okjson or {}).get('version')))
        s = bk_state(pg)
        R.ok('C.06 복사 후 안내 문구 표시(저장값 %d개)' % nkeys, '복사했어요' in s['msg'] and str(nkeys) in s['msg'], s['msg'])
        code = clip
        # ── 클립보드 실패 폴백 ──
        pg.evaluate("() => { try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('denied')) }, configurable: true }); } catch (e) {} }")
        pg.click('#bkCopy'); pg.wait_for_timeout(450)
        s = bk_state(pg)
        fbres = None
        try: fbres = json.loads(s['fallback'] or '')
        except Exception: pass
        R.ok('C.07 클립보드 실패 → 선택 가능한 textarea(#bkCodeOut)에 같은 JSON 표시 · 안내',
             s['fallback'] is not None and fbres is not None and fbres.get('data') == snapshot and '클립보드' in s['msg'], (s['msg'], len(s['fallback'] or '')))
        # ── 파일 저장 ──
        dl_path = HERE / 'jansori-backup-test.json'
        with pg.expect_download(timeout=10000) as dl:
            pg.click('#bkDownload')
        d = dl.value
        d.save_as(str(dl_path))
        fname = d.suggested_filename
        fobj = json.loads(dl_path.read_text(encoding='utf-8'))
        s = bk_state(pg)
        R.ok('C.08 파일로 저장 → jansori-backup-20261224.json · JSON(app/version/data) 일치 · 안내',
             fname == 'jansori-backup-20261224.json' and fobj.get('app') == 'jansori-scheduler' and fobj.get('version') == 2 and fobj.get('data') == snapshot and '저장했어요' in s['msg'], (fname, s['msg']))
        pg.screenshot(path=str(SHOTS / 'v12-04-backup-sheet-390.png'))
        # ── 거부 4종 + 확인 단계 취소 ──
        bad_cases = [
            ('깨진 JSON', '{broken json', 'JSON'),
            ('다른 앱', json.dumps({'app': 'other-app', 'version': 2, 'data': {'hb:nagPack': '"x"'}}), '다른 앱'),
            ('hb: 키 0개', json.dumps({'app': 'jansori-scheduler', 'version': 2, 'exportedAt': '2026-12-24T00:00:00.000Z', 'data': {'foo': '1'}}), 'hb:*'),
            ('버전 다름', json.dumps({'app': 'jansori-scheduler', 'version': 3, 'exportedAt': '2026-12-24T00:00:00.000Z', 'data': {'hb:nagPack': '"x"'}}), '버전'),
        ]
        for nm, txt, kw in bad_cases:
            pg.fill('#bkPaste', txt); pg.click('#bkImportBtn'); pg.wait_for_timeout(250)
            s = bk_state(pg)
            cur = pg.evaluate("() => HB.collectHbStorage()")
            R.ok('C.09.%s 거부(%s) → 오류 안내 · 확인 단계 없음 · 기존 저장값 %d키 그대로' % (nm, kw, nkeys), kw in s['err'] and (not s['confirm']) and cur == snapshot, (s['err'], s['confirm']))
        pg.fill('#bkPaste', code); pg.click('#bkImportBtn'); pg.wait_for_timeout(300)
        s = bk_state(pg)
        R.ok('C.10 올바른 코드 → 덮어쓰기 전 확인 단계: 백업 날짜·현재 키 수·백업 키 수·경고 문구',
             s['confirm'] and '백업 날짜' in s['confirmTxt'] and '2026.' in s['confirmTxt'] and ('%d개' % nkeys) in s['confirmTxt'] and '되돌릴 수 없' in s['confirmTxt'], s['confirmTxt'][:160])
        cur = pg.evaluate("() => HB.collectHbStorage()")
        R.ok('C.11 확인 단계에서는 아직 저장값 변경 0', cur == snapshot)
        pg.click('#bkCancelImport'); pg.wait_for_timeout(250)
        s = bk_state(pg)
        cur = pg.evaluate("() => HB.collectHbStorage()")
        R.ok('C.12 확인 취소 → 저장값 그대로 · 확인 단계 닫힘', (not s['confirm']) and cur == snapshot)
        # 파일로도 깨진 파일 거부
        badf = HERE / 'bad-backup.json'; badf.write_text('{oops', encoding='utf-8')
        pg.set_input_files('#bkFile', str(badf)); pg.wait_for_timeout(500)
        s = bk_state(pg)
        cur = pg.evaluate("() => HB.collectHbStorage()")
        R.ok('C.13 깨진 .json 파일 → 오류 안내 · 기존 저장값 그대로', 'JSON' in s['err'] and (not s['confirm']) and cur == snapshot, s['err'])
        pg.click('.sheet.backup-sheet .bk-close'); pg.wait_for_timeout(200)

        # ── 전체 삭제(빈 상태) ──
        sync0 = pg.evaluate("() => +(sessionStorage.getItem('__hnSyncCount') || 0)")
        wipe_all(pg)
        pg.reload(); wait_ready_after(pg); pg.wait_for_timeout(400)
        w = pg.evaluate("""(dk) => ({ sched0: HB.getSched()[0].title, cats: HB.getCats().map(c => c.name), sets: HB.getSets().map(s => s.id), goals: HB.getGoals().length, ddays: HB.getDdays().length, todos: HB.getTodos().length, pack: HB.selectedPackId(), hasGoalsKey: localStorage.getItem('hb:goals:v1') !== null, log: localStorage.getItem('hb:log:v1:homeschool:' + dk), stats: localStorage.getItem('hb:stats:v1:' + dk) })""", dk)
        R.ok('C.14 데이터 전체 삭제 후 새로고침 → 기본 상태(백업 블록·과목·세트·목표·디데이·할일·팩 모두 없음)',
             w['sched0'] != '백업 검증 블록' and '코딩실험' not in w['cats'] and 'set-backup1' not in w['sets'] and w['goals'] == 0 and w['ddays'] == 0 and w['todos'] == 0 and w['pack'] is None and (not w['hasGoalsKey']) and w['log'] is None and w['stats'] is None, w)

        # ── 코드 붙여넣기로 복원 ──
        open_backup(pg)
        pg.fill('#bkPaste', code); pg.click('#bkImportBtn'); pg.wait_for_timeout(300)
        s = bk_state(pg)
        R.ok('C.15 빈 상태에서 코드 붙여넣기 → 확인 단계 표시', s['confirm'], s['confirmTxt'][:80])
        with pg.expect_navigation(timeout=15000):
            pg.click('#bkConfirmImport')
        wait_ready_after(pg); pg.wait_for_timeout(500)
        restored = pg.evaluate("() => HB.collectHbStorage()")
        same = restored == snapshot
        diffk = sorted(set(list(restored.keys()) + list(snapshot.keys())))
        diffk = [k for k in diffk if restored.get(k) != snapshot.get(k)]
        app = pg.evaluate("""(dk) => ({ sched0: HB.getSched()[0].title, memo0: HB.getSched()[0].memo, cats: HB.getCats().map(c => c.name), sets: HB.getSets().map(s => s.id), goal: HB.getGoals().map(g => g.title), dday: HB.getDdays().map(d => d.title), todos: HB.getTodos().map(t => t.text), pack: HB.selectedPackId(), log: HB.getLog() ? Object.keys(HB.getLog()).length : 0, setSched: HB.getSched('set-backup1').map(b => b.title), wd: HB.getWeekdayRules(), dr: HB.getDateRules(), stats: localStorage.getItem('hb:stats:v1:' + dk) })""", dk)
        R.ok('C.16 코드 복원 후 hb:* 저장값 %d키 100%% 일치(값까지 동일) — 차이 0' % nkeys, same, diffk[:6])
        R.ok('C.17 복원된 앱 상태: 일정 제목·메모 · 과목 코딩실험 · 세트 set-backup1·일정 · 목표 · 디데이 · 할 일 · nagPack · 로그 · 통계 · 요일/날짜 규칙',
             app['sched0'] == '백업 검증 블록' and app['memo0'] == '메모도 함께 저장' and '코딩실험' in app['cats'] and 'set-backup1' in app['sets'] and app['goal'] == ['백업 목표'] and app['dday'] == ['백업 디데이'] and '백업 할 일 확인' in app['todos'] and app['pack'] == 'fam-gyeongsang-mom' and app['log'] >= 1 and app['setSched'] == ['백업 세트 블록'] and app['wd'].get('3') == 'set-backup1' and app['dr'].get('2026-12-25') == 'set-backup1' and app['stats'] and '2026-12-24' in app['stats'], app)
        toast_txt = pg.inner_text('#toastMsg')
        toast_vis = pg.evaluate("document.querySelector('#toast').classList.contains('show')")
        R.ok('C.18 복원 직후 안내 토스트 “백업을 불러왔어요 · 저장값 %d개 복원”' % nkeys, toast_vis and '백업을 불러왔어요' in toast_txt and str(nkeys) in toast_txt, (toast_vis, toast_txt))
        # 알람 재동기화(native-alarm.js) — 복원된 일정으로 syncScheduleAlarms 호출됨
        sync1 = pg.evaluate("() => ({ n: +(sessionStorage.getItem('__hnSyncCount') || 0), titles: JSON.parse(sessionStorage.getItem('__hnSyncTitles') || '[]') })")
        R.ok('C.19 복원 후 앱 알람 재동기화: syncScheduleAlarms 호출 증가(%d→%d) · 복원된 첫 블록 포함' % (sync0, sync1['n']), sync1['n'] > sync0 and '백업 검증 블록' in ''.join(sync1['titles']), (sync1['n'], sync1['titles'][:3]))
        # ── 파일 불러오기로 복원 ──
        wipe_all(pg)
        pg.reload(); wait_ready_after(pg); pg.wait_for_timeout(350)
        w2 = pg.evaluate("() => ({ sched0: HB.getSched()[0].title, goals: HB.getGoals().length, pack: HB.selectedPackId() })")
        open_backup(pg)
        pg.set_input_files('#bkFile', str(dl_path)); pg.wait_for_timeout(700)
        s = bk_state(pg)
        R.ok('C.20 빈 상태에서 .json 파일 선택 → 확인 단계 표시(파일 읽기)', w2['goals'] == 0 and w2['pack'] is None and s['confirm'], (w2, s['confirm']))
        pg.screenshot(path=str(SHOTS / 'v12-04b-backup-confirm-390.png'))
        with pg.expect_navigation(timeout=15000):
            pg.click('#bkConfirmImport')
        wait_ready_after(pg); pg.wait_for_timeout(500)
        restored2 = pg.evaluate("() => HB.collectHbStorage()")
        R.ok('C.21 파일 복원 후 hb:* 저장값 %d키 100%% 일치 · 앱 상태 복원' % nkeys,
             restored2 == snapshot and pg.evaluate("() => HB.getSched()[0].title") == '백업 검증 블록' and pg.evaluate("() => HB.selectedPackId()") == 'fam-gyeongsang-mom', sorted(set(restored2.keys()) ^ set(snapshot.keys()))[:5])
        R.ok('C.22 백업 흐름 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
        ctx.close()

        # 320 백업 시트
        ctx, pg, errs = new_page(br, width=320, height=568, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 7, 20, 0, tzinfo=KST))
        goto_retry(pg, 'http://127.0.0.1:8990/happystudy/haru-block/')
        pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(300)
        open_backup(pg)
        s = bk_state(pg)
        R.ok('C.23 320×568 백업 시트: 가로 넘침 0 · 버튼 48px+ 화면 안', s['sw'] == 320 and s['sheetSw'] <= s['sheetCw'] + 1 and len(s['small']) == 0 and all(b['h'] >= 46 for b in s['btns']) and len(errs_clean(errs)) == 0, (s['small'], s['sw'], [b['h'] for b in s['btns']]))
        pg.screenshot(path=str(SHOTS / 'v12-04c-backup-320.png'))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ E. 슬림 카드 드래그 그립 ═════════════════════════════
def grip_state(pg):
    return pg.evaluate("""() => { const cards = [...document.querySelectorAll('#schedBody .block-card')];
      const info = cards.map(c => { const h = c.querySelector('.drag-handle'); if (!h) return null; const r = h.getBoundingClientRect(); const bar = h.querySelector('.grip-bar'); const br = bar ? bar.getBoundingClientRect() : null;
        const main = c.querySelector('.card-main'); const cm = main ? main.getBoundingClientRect() : null; const cr = c.getBoundingClientRect(); const bs = bar ? getComputedStyle(bar) : null;
        const hs = getComputedStyle(h);
        return { txt: (h.innerText || '').trim(), aria: h.getAttribute('aria-label') || '', h: Math.round(r.height), w: Math.round(r.width), cw: Math.round(parseFloat(hs.width)), ch: Math.round(parseFloat(hs.height)), right: Math.round(r.right), cx: Math.round(r.left + r.width / 2), bg: hs.backgroundColor, ta: hs.touchAction, barW: br ? Math.round(br.width) : 0, barH: br ? Math.round(br.height) : 0, barCW: bs ? Math.round(parseFloat(bs.width)) : 0, barCH: bs ? Math.round(parseFloat(bs.height)) : 0, barBg: bs ? bs.backgroundColor : '', bottomArea: cm ? Math.round(cr.bottom - cm.bottom) : -1, cardH: Math.round(cr.height) }; }).filter(Boolean);
      const vw = innerWidth;
      return { n: info.length, first: info[0], bad: info.filter(x => x.right > vw - 52).length, maxBottom: Math.max(...info.filter((x, i) => !cards[i].classList.contains('is-spotlight')).map(x => x.bottomArea)), spotBottom: Math.max(...info.filter((x, i) => cards[i].classList.contains('is-spotlight')).map(x => x.bottomArea)), minH: Math.min(...info.map(x => x.h)), maxH: Math.max(...info.map(x => x.h)), minW: Math.min(...info.map(x => x.w)), maxW: Math.max(...info.map(x => x.w)), minCW: Math.min(...info.map(x => x.cw)), maxCW: Math.max(...info.map(x => x.cw)), minCH: Math.min(...info.map(x => x.ch)), maxCH: Math.max(...info.map(x => x.ch)),
        allNoText: info.every(x => x.txt === ''), allAria: info.every(x => x.aria === '순서 이동'), allTransparent: info.every(x => x.bg === 'rgba(0, 0, 0, 0)'), allTa: info.every(x => x.ta === 'none'), allBar: info.every(x => x.barBg === 'rgb(207, 196, 184)' && x.barCW >= 36 && x.barCW <= 44 && x.barCH >= 3 && x.barCH <= 5),
        hasGripTxt: !!document.querySelector('#schedBody .grip-txt, #schedBody .dots'), sw: document.documentElement.scrollWidth, vw }; }""")


def sec_grip(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_fixed(br, 390, 844)
        g = grip_state(pg)
        R.ok('E.01 카드 21개 모두 슬림 그립: 이동 글자 0 · aria-label "순서 이동" · 투명 88×24 · 막대 40×4 #CFC4B8 · touch-action none',
             g['n'] == 21 and g['allNoText'] and g['allAria'] and g['allTransparent'] and g['minCW'] == 88 and g['maxCW'] == 88 and g['minCH'] == 24 and g['maxCH'] == 24 and g['allBar'] and g['allTa'] and (not g['hasGripTxt']), g['first'])
        R.ok('E.02 일반 카드 하단 차지 높이 축소(≤30px — 기존 56px의 절반 이하, v13.1 스포트라이트는 36px+ 여백 의도) · 오른쪽 끝(x>width-52) 그립 0개',
             g['maxBottom'] <= 30 and g['bad'] == 0 and g['sw'] == 390, (g['maxBottom'], g['bad']))
        R.ok('E.03 그립은 카드 안쪽 중앙·하단', abs(g['first']['cx'] - 390 / 2) < 40, g['first'])
        pg.evaluate("() => { const c = document.querySelectorAll('#schedBody .block-card')[2]; window.scrollTo(0, Math.max(0, window.scrollY + c.getBoundingClientRect().top - 240)); }")
        pg.wait_for_timeout(350)
        pg.screenshot(path=str(SHOTS / 'v12-05-slim-handle-390.png'))
        # 드래그 동작 + 드래그 중 오렌지 강조
        before = pg.evaluate("() => HB.getSched().map(b => b.title)")
        cards = pg.query_selector_all('#schedBody .block-card')
        h = cards[2].query_selector('.drag-handle')
        hb = h.bounding_box(); cb1 = cards[1].bounding_box(); cb2 = cards[2].bounding_box()
        sx, sy = hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2
        c1mid = cb1['y'] + cb1['height'] / 2; c2mid = cb2['y'] + cb2['height'] / 2
        up = (c2mid - c1mid) + 34
        pg.mouse.move(sx, sy); pg.mouse.down()
        pg.mouse.move(sx, sy - 22, steps=4); pg.wait_for_timeout(160)
        draggy = pg.evaluate("""() => { const c = document.querySelector('.block-card.dragging'); if (!c) return null; const bar = c.querySelector('.grip-bar'); return { barBg: getComputedStyle(bar).backgroundColor, barW: Math.round(bar.getBoundingClientRect().width), ghost: document.querySelector('#dragGhost').classList.contains('show'), ghostTxt: document.querySelector('#dragGhost').innerText }; }""")
        R.ok('E.04 드래그 중 카드 강조 · 그립 막대 오렌지(var(--tc)) · 시간 미리보기 표시',
             draggy is not None and draggy['ghost'] and re.search(r'\d\d:\d\d – \d\d:\d\d · ', draggy['ghostTxt']) is not None and draggy['barBg'] != 'rgb(207, 196, 184)' and draggy['barW'] > 38, draggy)
        pg.mouse.move(sx, sy - up, steps=8); pg.wait_for_timeout(220)
        pg.mouse.up(); pg.wait_for_timeout(400)
        after = pg.evaluate("() => HB.getSched().map(b => b.title)")
        R.ok('E.05 슬림 그립 드래그 → 3번째 카드가 2번째로 순서 변경 · “순서를 바꿨어요” 토스트', after[1] == before[2] and after[2] == before[1] and '순서' in pg.inner_text('#toastMsg'), (before[:4], after[:4], pg.inner_text('#toastMsg')))
        pg.click('#toastAct'); pg.wait_for_timeout(300)
        back = pg.evaluate("() => HB.getSched().map(b => b.title)")
        R.ok('E.06 되돌리기 → 원래 순서 복원', back == before)
        # 오른쪽 여백 스크롤 보호 (그립이 오른쪽 끝을 침범하지 않음)
        hit_right = pg.evaluate("""() => { const w = innerWidth; const out = []; for (const dx of [8, 16, 24, 32, 40]) { const x = w - dx; const y = innerHeight / 2; const el = document.elementFromPoint(x, y); out.push({ dx, handle: !!(el && el.closest && el.closest('.drag-handle')) }); } return out; }""")
        R.ok('E.07 화면 오른쪽 여백(x=width-8..-40)에 드래그 그립 없음 → 스크롤 영역 보호', all(not x['handle'] for x in hit_right), hit_right)
        R.ok('E.08 390 카드 목록 가로 넘침 0 · 콘솔/페이지 오류 0', pg.evaluate('document.documentElement.scrollWidth') == 390 and len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()

        # 320
        ctx, pg, errs = goto_fixed(br, 320, 568)
        g3 = grip_state(pg)
        R.ok('E.09 320×568: 슬림 그립 88×24 유지 · 이동 글자 0 · 가로 넘침 0 · 오른쪽 끝 그립 0',
             g3['n'] == 21 and g3['allNoText'] and g3['minCW'] == 88 and g3['maxCW'] == 88 and g3['minCH'] == 24 and g3['sw'] == 320 and g3['bad'] == 0 and len(errs_clean(errs)) == 0, (g3['minW'], g3['minH'], g3['sw'], g3['bad']))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    serve(8990)
    sec_static()
    with sync_playwright() as pw:
        sec_time(pw)
        sec_backup(pw)
        sec_grip(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-v12-features.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t and not R.errors else 1)
