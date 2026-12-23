# -*- coding: utf-8 -*-
"""하루 블록 v9(v2.7, haru-block-v12) — v9 신규 기능 5종 + 네이티브 훅 QA (Playwright Chromium).

검증 범위:
 A. 정적 파일 (CACHE haru-block-v12 · HB.version 2.10 · 저장 키 5종 · native-alarm 훅)
 B. 📊 공부 시간 통계 (오늘/1주일/한 달/1년 · 완료 반영 · 스냅샷 · 과목별 합계 · 연속 일수 · 잔디 · 빈 상태)
 C. 🏷️ 커스텀 과목 (추가·수정·삭제·새로고침 유지 · 카드/편집 시트/막대/통계 반영 · 통계 제외 · 안전 폴백)
 D. 🎯 고정 일정 + 목표 자동 채우기 (🔒 불변 · 120p/20일 계산 · 미리보기 · 적용 · 되돌리기 · 유지)
 E. 📅 디데이 (D-2 · D-Day · D+3 · 핀 고정 · 수정 · 삭제 · 새로고침 유지)
 F. ✅ 오늘 잊지 않을 일 (추가 · 체크 · 어제 이월 · 삭제 · 접기 · 새로고침 유지)
 G. 📱 native-alarm.js 훅 (일반 브라우저 무노출/오류 0 · 모의 네이티브 노출 · SW 가드)
 H. 390×844 · 320×568 가로 넘침 0 · 대비 4.5:1+ · 콘솔 오류 0 · 대표 스크린샷 5장
"""
import sys, json, time, datetime, re
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
APP = pathlib.Path('/workspace/work/happystudy/haru-block')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"

K_DATE = '2026-12-23'   # 오늘
K_YEST = '2026-12-22'
K_DAY2 = '2026-12-21'
K_PREVW = '2026-12-16'


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def goto_clock(br, y=2026, mo=12, d=23, h=16, mi=45, s=0, w=390, hh=844, color='light', init_script='', mobile=True):
    ctx, pg, errs = new_page(br, width=w, height=hh, mobile=mobile, color_scheme=color, init_script=init_script or NOAUDIO)
    pg.clock.install(time=datetime.datetime(y, mo, d, h, mi, s, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=12000)
    pg.wait_for_timeout(450)
    return ctx, pg, errs


def no_x(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1 && document.body.scrollWidth <= innerWidth + 1")


def toast_txt(pg):
    return pg.inner_text('#toastMsg') if pg.is_visible('#toast.show') else ''


def top(pg):
    pg.evaluate("window.scrollTo(0, 0)"); pg.wait_for_timeout(120)


def reload_ready(pg):
    pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=12000); pg.wait_for_timeout(350)


def seed(pg, items):
    for k, v in items.items():
        pg.evaluate("([k, v]) => localStorage.setItem(k, v)", [k, json.dumps(v, ensure_ascii=False)])
    reload_ready(pg)


def open_card(pg, title):
    pg.evaluate("""(t) => { const cs=[...document.querySelectorAll('#schedBody .block-card')]; const c=cs.find(e=>e.querySelector('.card-title').textContent.includes(t)); if(!c) throw new Error('no card '+t); c.querySelector('.card-main').click(); }""", title)
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(140)


def complete_card(pg, title):
    pg.evaluate("""(t) => { const cs=[...document.querySelectorAll('#schedBody .block-card')]; const c=cs.find(e=>e.querySelector('.card-title').textContent.includes(t)); if(!c) throw new Error('no card '+t); c.querySelector('.check-btn').click(); }""", title)
    pg.wait_for_selector('.rate-sheet'); pg.wait_for_timeout(150)
    pg.click('#rateSkip'); pg.wait_for_timeout(260)


def open_stats(pg, period=None):
    top(pg)
    pg.click('#statsBtn'); pg.wait_for_timeout(450)
    if period:
        pg.click('#statsTabs [data-period="%s"]' % period); pg.wait_for_timeout(300)


def close_modal(pg):
    pg.evaluate("history.back()"); pg.wait_for_timeout(380)


def contrast_min(pg, pairs):
    return pg.evaluate("""(pairs) => {
      const hex = (s) => { s = (s || '').trim(); if (s[0] === '#') { if (s.length === 4) s = '#' + s[1]+s[1]+s[2]+s[2]+s[3]+s[3]; return [parseInt(s.slice(1,3),16), parseInt(s.slice(3,5),16), parseInt(s.slice(5,7),16)]; } const m = s.match(/rgba?\\(([^)]+)\\)/); if (m) return m[1].split(',').slice(0,3).map(parseFloat); const c = s.match(/^color\\(srgb\\s+([\\d.]+)\\s+([\\d.]+)\\s+([\\d.]+)/); if (c) return [c[1], c[2], c[3]].map(v => parseFloat(v) * 255); return null; };
      const L = (c) => { const a = c.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }); return 0.2126*a[0] + 0.7152*a[1] + 0.0722*a[2]; };
      const cr = (a, b) => { const l1 = L(a), l2 = L(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
      const st = getComputedStyle(document.documentElement);
      const bgs = { bg: hex(st.getPropertyValue('--bg')), card: hex(st.getPropertyValue('--card')), bg2: hex(st.getPropertyValue('--bg-2')) };
      const out = [];
      for (const [sel, kind] of pairs) {
        const el = document.querySelector(sel); if (!el) { out.push({ sel, ratio: 0, missing: true }); continue; }
        const cs = getComputedStyle(el);
        let fg = hex(cs.color); let bg = kind === 'self' ? hex(cs.backgroundColor) : bgs[kind];
        if (!bg || (kind === 'self' && cs.backgroundColor.indexOf('rgba') === 0)) bg = bgs.card;
        if (!fg || !bg) { out.push({ sel, ratio: 0, missing: true }); continue; }
        out.push({ sel, ratio: Math.round(cr(fg, bg) * 100) / 100, fg: cs.color, bg: cs.backgroundColor });
      }
      return out;
    }""", pairs)


# ═════════════════════════════ A. 정적 파일 ═════════════════════════════
def sec_static(pw):
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    nat = (APP / 'native-alarm.js').read_bytes()
    ref = pathlib.Path('/workspace/work/haru-block-android/haru-block-android/www/native-alarm.js').read_bytes()
    R.ok('A.01 sw.js: CACHE haru-block-v12 · PRECACHE/CODE_KEYS에 native-alarm.js · 네트워크 우선 2초 유지',
         "const CACHE = 'haru-block-v12'" in sw and "BASE + 'native-alarm.js'" in sw and "BASE + 'native-alarm.js'];" in sw and 'NET_TIMEOUT = 2000' in sw and "cache: 'no-store'" in sw)
    R.ok('A.02 app.js: HB.version 2.10 · v9 저장 키 5종(hb:cats/goals/ddays/todos/stats) · heroCard 없음 유지',
         "version: '2.10'" in appjs and "'hb:cats:v1'" in appjs and "'hb:goals:v1'" in appjs and "'hb:ddays:v1'" in appjs and "'hb:todos:v1:'" in appjs and "'hb:stats:v1:'" in appjs and 'heroCard' not in appjs)
    R.ok('A.03 index.html: native-alarm.js 로드 · SW 등록 네이티브 가드 · #hbNativeAlarmBtn hidden · v9 CSS(.stats-tabs/.v9-tool/.todo-card/.dday-chip/.fixed-pill)',
         '<script src="native-alarm.js"></script>' in html and "isNativePlatform" in html and "if (isNative) return;" in html and 'id="hbNativeAlarmBtn" hidden' in html
         and '.stats-tabs{' in html and '.v9-tool{' in html and '.todo-card{' in html and '.dday-chip{' in html and '.fixed-pill{' in html and '.grass-cell.g4{' in html)
    R.ok('A.04 native-alarm.js: v11 52종 팩 연동(hb:nagPack · HB_VOICE_PACKS · packId/voice 필드) · v12 지연 감지 재시도(findNativePlugin · 250ms×20) 가드',
         len(nat) > 20000 and b"function findNativePlugin" in nat and b"watchTries >= 20" in nat and b"isNativePlatform" in nat and b"HB_VOICE_PACKS" in nat and b"hb:nagPack" in nat and b"packId" in nat, len(nat))
    R.ok('A.05 app.js: v9 기능 문구·함수(통계·과목·목표·디데이·할 일) 존재',
         '오늘 첫 블록 완료하면 바로 채워져요!' in appjs and '이대로 채우기' in appjs and '어제 남은 할 일' in appjs and 'D-Day' in appjs
         and 'function statsRange' in appjs and 'function goalQuota' in appjs and 'function autoFillPreview' in appjs and 'function openCatsSheet' in appjs and 'function openDdaySheet' in appjs and 'function v9TodosHTML' in appjs)
    R.ok('A.06 index.html: 하단 탭 5개 구조 유지(data-tab) · 고정 헤더 topbar 그대로',
         html.count('id="panel-') == 5 and 'id="topTimerBtn"' in html and 'id="nowClock"' in html)


# ═════════════════════════════ B. 공부 시간 통계 ═════════════════════════════
def sec_stats(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, h=16, mi=45)
        top(pg)
        b = pg.evaluate("""() => { const s = document.querySelector('#statsBtn'); const g = document.querySelector('#goalsBtn'); const r = s.getBoundingClientRect(); return { text: s.textContent.replace(/\\s+/g, ' ').trim(), h: Math.round(r.height), w: Math.round(r.width), right: Math.round(r.right), goals: g.textContent.replace(/\\s+/g, ' ').trim(), sw: document.documentElement.scrollWidth }; }""")
        R.ok('B.01 일정 상단 툴바에 📊 공부 통계 · 🎯 목표·채우기 버튼(높이 44+ · 화면 안)',
             '공부 통계' in b['text'] and '목표·채우기' in b['goals'] and b['h'] >= 44 and b['right'] <= 390 and b['sw'] == 390, b)

        # 빈 상태
        open_stats(pg)
        s0 = pg.evaluate("""() => ({ open: !!document.querySelector('#modalRoot .stats-sheet'), total: document.querySelector('#statsTotal').textContent.trim(), blocks: document.querySelector('#statsBlocks').textContent.trim(), rate: document.querySelector('#statsRate').textContent.trim(), streak: document.querySelector('#statsStreak').textContent.trim(), fb: document.querySelector('#statsFeedback').textContent.replace(/\\s+/g, ' ').trim(), subj: document.querySelector('#statsSubjects').textContent.trim(), empty: !!document.querySelector('#statsTodayEmpty') })""")
        R.ok('B.02 빈 상태: 총 0분 · 완료 0 · 달성률 0% · 연속 0 · “오늘 첫 블록 완료하면 바로 채워져요!” · 과목/오늘 빈 문구',
             s0['open'] and s0['total'] == '0분' and s0['blocks'] == '0' and s0['rate'] == '0%' and s0['streak'] == '0' and '오늘 첫 블록 완료하면 바로 채워져요!' in s0['fb'] and '공부 시간이 쌓이면 과목별 막대가 나타나요' in s0['subj'] and s0['empty'], s0)
        close_modal(pg)

        # 하나 완료 (연산 워밍업 · 수학 · 40분)
        complete_card(pg, '연산 워밍업')
        snap = pg.evaluate("JSON.parse(localStorage.getItem('hb:stats:v1:2026-12-23') || 'null')")
        R.ok('B.03 완료 체크 → hb:stats:v1:2026-12-23 스냅샷(블록 40분·수학·통계 포함 · 하루 계획 11블록 500분)',
             snap is not None and snap.get('planBlocks') == 11 and snap.get('planMin') == 500 and 'homeschool-def-3' in snap.get('items', {})
             and snap['items']['homeschool-def-3']['dur'] == 40 and snap['items']['homeschool-def-3']['tag'] == '수학' and snap['items']['homeschool-def-3']['study'] is True, snap)

        open_stats(pg)
        s1 = pg.evaluate("""() => ({ total: document.querySelector('#statsTotal').textContent.trim(), blocks: document.querySelector('#statsBlocks').textContent.trim(), rate: document.querySelector('#statsRate').textContent.trim(), streak: document.querySelector('#statsStreak').textContent.trim(), fb: document.querySelector('#statsFeedback').textContent.replace(/\\s+/g, ' ').trim(), subj: [...document.querySelectorAll('#statsSubjects .stats-subj-row')].map(e => e.textContent.replace(/\\s+/g, ' ').trim()), today: document.querySelector('#statsTodayList') ? document.querySelector('#statsTodayList').textContent.replace(/\\s+/g, ' ').trim() : '' })""")
        R.ok('B.04 오늘 통계: 총 40분 · 완료 1블록 · 달성률 9%(1/11) · 🔥 1일 연속 · 수학 40분 100% · 오늘 목록에 연산 워밍업',
             s1['total'] == '40분' and s1['blocks'] == '1' and s1['rate'] == '9%' and s1['streak'] == '1' and '오늘도 멋지게 해냈어요!' in s1['fb'] and '🔥 1일 연속!' in s1['fb']
             and len(s1['subj']) == 1 and '수학' in s1['subj'][0] and '40분' in s1['subj'][0] and '100%' in s1['subj'][0] and '연산 워밍업' in s1['today'], s1)
        pg.screenshot(path=str(SHOTS / 'v9-01-stats.png'))
        close_modal(pg)

        # 블록 길이를 고쳐도 통계는 완료 당시 스냅샷 유지
        open_card(pg, '연산 워밍업')
        pg.evaluate("(hm) => HB.setEditStart(hm)", '08:25'); pg.wait_for_timeout(100)
        pg.click('#durChips [data-dur="60"]'); pg.wait_for_timeout(100)
        pg.click('#editSave'); pg.wait_for_timeout(400)
        open_stats(pg)
        s2 = pg.evaluate("document.querySelector('#statsTotal').textContent.trim() + '|' + document.querySelector('#statsBlocks').textContent.trim()")
        R.ok('B.05 완료 뒤 블록 길이 40→60분으로 수정해도 오늘 통계는 스냅샷 그대로 40분', s2 == '40분|1', s2)
        close_modal(pg)

        # 완료 취소 → 오늘 0분
        pg.evaluate("""() => { const cs=[...document.querySelectorAll('#schedBody .block-card')]; const c=cs.find(e=>e.querySelector('.card-title').textContent.includes('연산 워밍업')); c.querySelector('.check-btn').click(); }""")
        pg.wait_for_timeout(350)
        snap2 = pg.evaluate("JSON.parse(localStorage.getItem('hb:stats:v1:2026-12-23') || 'null')")
        open_stats(pg)
        s3 = pg.evaluate("document.querySelector('#statsTotal').textContent.trim() + '|' + document.querySelector('#statsBlocks').textContent.trim()")
        R.ok('B.06 완료 취소 → 스냅샷 항목 삭제 · 오늘 통계 0분/0블록', snap2 is not None and 'homeschool-def-3' not in snap2.get('items', {}) and s3 == '0분|0', (s3, list(snap2.get('items', {}).keys())))
        close_modal(pg)

        # 이제 데이터를 심는다: 오늘 영어 40분 완료(실제 UI) + 어제 수학 개념 70 + 그제 사고력 80 + 지난주 한문 30 (로그만)
        complete_card(pg, '영어 — 단어·듣기·원서 읽기')
        seed(pg, {
            'hb:log:v1:homeschool:2026-12-22': {'homeschool-def-4': {'stars': 2, 'at': 1}},
            'hb:log:v1:homeschool:2026-12-21': {'homeschool-def-14': {'stars': 3, 'at': 2}},
            'hb:log:v1:homeschool:2026-12-16': {'homeschool-def-7': {'stars': 2, 'at': 3}},
        })
        open_stats(pg)
        st = pg.evaluate("""() => ({ total: document.querySelector('#statsTotal').textContent.trim(), blocks: document.querySelector('#statsBlocks').textContent.trim(), streak: document.querySelector('#statsStreak').textContent.trim(), fb: document.querySelector('#statsFeedback').textContent.replace(/\\s+/g, ' ').trim(), subj: [...document.querySelectorAll('#statsSubjects .stats-subj-row')].map(e => e.textContent.replace(/\\s+/g, ' ').trim()) })""")
        R.ok('B.07 오늘 통계 합산: 영어 40분 · 완료 1 · 🔥 3일 연속(오늘·어제·그제) · 어제 70분보다는 적지만 해냈어요',
             st['total'] == '40분' and st['blocks'] == '1' and st['streak'] == '3' and '🔥 3일 연속!' in st['fb'] and '어제보다 30분 적었지만 오늘도 해냈어요!' in st['fb'], st)

        pg.click('#statsTabs [data-period="week"]'); pg.wait_for_timeout(320)
        wk = pg.evaluate("""() => ({ total: document.querySelector('#statsTotal').textContent.trim(), cols: document.querySelectorAll('#statsChart .sc-col').length, fb: document.querySelector('#statsFeedback').textContent.replace(/\\s+/g, ' ').trim(), label: document.querySelector('#statsRangeLabel').textContent.trim(), bars: [...document.querySelectorAll('#statsChart .sc-col')].map(e => e.getAttribute('data-date') + ':' + (e.querySelector('.sc-bar').style.height)) })""")
        R.ok('B.08 1주일 전환: 최근 7일 합계 3시간 10분(그제 80 + 어제 70 + 오늘 40) · 7칸 막대 · 지난주(12/16 30분)보다 +2시간 40분',
             wk['total'] == '3시간 10분' and wk['cols'] == 7 and '지난주보다 +2시간 40분 더 달렸어요!' in wk['fb'] and wk['label'].startswith('최근 7일') and any('2026-12-22' in x for x in wk['bars']), wk)

        pg.click('#statsTabs [data-period="month"]'); pg.wait_for_timeout(320)
        mo = pg.evaluate("""() => ({ total: document.querySelector('#statsTotal').textContent.trim(), cells: document.querySelectorAll('.grass-grid .grass-cell:not(.empty)').length, colored: [...document.querySelectorAll('.grass-grid .grass-cell')].filter(e => / g[1-4]/.test(e.className)).map(e => e.getAttribute('data-date') + ':' + e.className), todayCell: (document.querySelector('.grass-grid .grass-cell[data-date="2026-12-23"]') || {}).className, legend: document.querySelector('.grass-legend').textContent.replace(/\\s+/g, ' ').trim() })""")
        R.ok('B.09 한 달 전환: 12월 달력 잔디(31칸) · 16·21·22·23일 색칠(g1~g4) · 오늘 칸 표시 · 공부한 날 4일',
             mo['total'] == '3시간 40분' and mo['cells'] == 31 and len(mo['colored']) == 4 and 'g' in (mo['todayCell'] or '') and '공부한 날 4일' in mo['legend'], mo)

        pg.click('#statsTabs [data-period="year"]'); pg.wait_for_timeout(320)
        yr = pg.evaluate("""() => ({ total: document.querySelector('#statsTotal').textContent.trim(), cols: document.querySelectorAll('#statsChart .sc-col').length, title: document.querySelector('#statsChartTitle').textContent.trim(), months: [...document.querySelectorAll('#statsChart .sc-col')].slice(11).map(e => e.getAttribute('data-month') + ':' + e.querySelector('.sc-bar').style.height) })""")
        R.ok('B.10 1년 전환: 올해 12개월 막대(12월에 3시간 40분) · 총 3시간 40분 · 월별 제목',
             yr['total'] == '3시간 40분' and yr['cols'] == 12 and '월별' in yr['title'] and yr['months'][0].startswith('12:'), yr)

        # 과목별 2과목 이상: 오늘 두 번째 과목(수학 사고력 80분) 완료 → 오늘 과목별 비율 + 이번 주 최고 기록
        close_modal(pg)
        complete_card(pg, '사고력·도형·복습 챌린지')   # 수학 80분
        open_stats(pg, 'today')
        s4 = pg.evaluate("""() => ({ total: document.querySelector('#statsTotal').textContent.trim(), blocks: document.querySelector('#statsBlocks').textContent.trim(), fb: document.querySelector('#statsFeedback').textContent.replace(/\\s+/g, ' ').trim(), subj: [...document.querySelectorAll('#statsSubjects .stats-subj-row')].map(e => e.textContent.replace(/\\s+/g, ' ').trim()), subjTotal: document.querySelector('#statsSubjTotal').textContent.trim() })""")
        R.ok('B.11 과목별 합계: 오늘 수학 1시간 20분(80분) 67% · 영어 40분 33% · 총 2시간 · 완료 2블록 · “오늘 이번 주 최고 기록 달성!”·“어제보다 +50분”',
             s4['total'] == '2시간' and s4['blocks'] == '2' and len(s4['subj']) == 2 and '수학' in s4['subj'][0] and '1시간 20분' in s4['subj'][0] and '67%' in s4['subj'][0]
             and '영어' in s4['subj'][1] and '40분' in s4['subj'][1] and '33%' in s4['subj'][1] and s4['subjTotal'] == '2시간'
             and '오늘 이번 주 최고 기록 달성!' in s4['fb'] and '어제보다 +50분 더 공부했어요!' in s4['fb'], s4)

        pg.click('#statsTabs [data-period="week"]'); pg.wait_for_timeout(300)
        wk2 = pg.evaluate("document.querySelector('#statsTotal').textContent.trim()")
        R.ok('B.12 1주일 합계 갱신: 3시간 10분 → 4시간 30분 (수학 80분 추가)', wk2 == '4시간 30분', wk2)

        # 뒤로가기 → 통계 시트만 닫힘
        pg.evaluate('history.back()'); pg.wait_for_timeout(400)
        R.ok('B.13 뒤로가기 → 통계 시트만 닫힘(일정 탭 유지 · depth 1)', pg.query_selector('#modalRoot .sheet') is None and pg.evaluate('HB.S.tab') == 'schedule' and pg.evaluate('HB.navState().depth') == 1, pg.evaluate('HB.navState()'))
        R.ok('B.14 통계 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ C. 커스텀 과목 ═════════════════════════════
def sec_cats(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, h=16, mi=45)
        top(pg)
        pg.click('#setManageBtn'); pg.wait_for_timeout(400)
        tabs_before = pg.evaluate("document.querySelectorAll('#modalRoot .set-tabs button').length")
        oc = pg.evaluate("!!document.querySelector('#openCatsFromSets')")
        pg.click('#openCatsFromSets'); pg.wait_for_timeout(420)
        c0 = pg.evaluate("""() => ({ open: !!document.querySelector('#modalRoot .cats-sheet'), cards: document.querySelectorAll('#catList .cat-card').length, names: [...document.querySelectorAll('#catList .cat-name b')].map(e => e.textContent), studies: [...document.querySelectorAll('#catList .cat-name small')].map(e => e.textContent), nav: HB.navState() })""")
        R.ok('C.01 세트 관리(탭 3개 유지) → 🏷️ 과목·종류 관리 버튼 → 과목 시트 열림(뒤로가기 layers 2)',
             tabs_before == 3 and oc and c0['open'] and c0['nav']['layers'] == 2, (tabs_before, oc, c0['nav']))
        R.ok('C.02 기본 과목 10종 보존(math·korean·english·hanja·multi·music·sport·read·play·life) · 공부 시간 포함/제외 표시',
             c0['cards'] == 10 and c0['names'] == ['수학', '국어', '영어', '한문', '다개국어', '음악', '운동', '독서', '놀이', '생활']
             and sum(1 for x in c0['studies'] if '공부 시간 통계 포함' in x) == 7 and sum(1 for x in c0['studies'] if '통계에서 제외' in x) == 3
             and [c['id'] for c in pg.evaluate('HB.getCats()')] == ['math', 'korean', 'english', 'hanja', 'multi', 'music', 'sport', 'read', 'play', 'life'], (c0['names'], c0['studies']))

        # 코딩 추가 (💻 · 보라 #8A63D2)
        pg.fill('#catEmoji', '💻'); pg.fill('#catName', '코딩')
        pg.click('#catColors [data-catcolor="#8A63D2"]'); pg.wait_for_timeout(250)
        still = pg.evaluate("document.querySelector('#catName').value")
        pg.click('#catSave'); pg.wait_for_timeout(450)
        cats1 = pg.evaluate("HB.getCats()")
        co = [c for c in cats1 if c['name'] == '코딩']
        R.ok('C.03 과목 추가(💻 코딩 · 보라) → 11종 · 색·포함 저장 · 토스트 · 이름 입력 유지',
             still == '코딩' and len(cats1) == 11 and len(co) == 1 and co[0]['color'] == '#8A63D2' and co[0]['study'] is True and co[0]['builtin'] is False
             and '과목을 추가했어요' in toast_txt(pg) and pg.evaluate("JSON.parse(localStorage.getItem('hb:cats:v1')).cats.length") == 11, (still, co, toast_txt(pg)))

        # 태권도 추가 · 통계 포함 해제
        pg.fill('#catEmoji', '🥋'); pg.fill('#catName', '태권도')
        pg.uncheck('#catStudy'); pg.click('#catSave'); pg.wait_for_timeout(400)
        cats2 = pg.evaluate("HB.getCats()")
        tk = [c for c in cats2 if c['name'] == '태권도']
        R.ok('C.04 과목 추가(🥋 태권도 · 공부 시간 통계 제외) → 12종 · study=false',
             len(cats2) == 12 and len(tk) == 1 and tk[0]['study'] is False, tk)

        # 중복 이름 에러
        pg.fill('#catName', '수학'); pg.click('#catSave'); pg.wait_for_timeout(300)
        R.ok('C.05 같은 이름 추가 차단: “같은 이름의 과목이 이미 있어요” · 종류 12 유지',
             '같은 이름의 과목이 이미 있어요' in pg.inner_text('#catErr') and pg.evaluate("HB.getCats().length") == 12, pg.inner_text('#catErr'))
        close_modal(pg)  # cats 시트 닫힘
        pg.evaluate('history.back()'); pg.wait_for_timeout(400)  # sets 시트 닫힘

        # 새로고침 유지
        reload_ready(pg)
        cats3 = pg.evaluate("HB.getCats()")
        R.ok('C.06 새로고침 뒤에도 커스텀 과목 유지(12종 · 코딩 보라 · 태권도 제외)',
             len(cats3) == 12 and any(c['name'] == '코딩' and c['color'] == '#8A63D2' for c in cats3) and any(c['name'] == '태권도' and c['study'] is False for c in cats3), [c['name'] for c in cats3])

        # 편집 시트 종류 그리드에 새 과목 등장 + 블록 태그 변경
        open_card(pg, '연산 워밍업')
        grid = pg.evaluate("""() => ({ n: document.querySelectorAll('#tagGrid .tag-pick').length, has: !!document.querySelector('#tagGrid [data-tagpick="코딩"]'), hasT: !!document.querySelector('#tagGrid [data-tagpick="태권도"]'), manage: !!document.querySelector('#editCatManage') })""")
        pg.click('#tagGrid [data-tagpick="코딩"]'); pg.wait_for_timeout(120)
        pg.click('#editSave'); pg.wait_for_timeout(450)
        card = pg.evaluate("""() => { const c=[...document.querySelectorAll('#schedBody .block-card')].find(e=>e.querySelector('.card-title').textContent.includes('연산 워밍업')); return { chip: c.querySelector('.tag-chip').textContent.replace(/\\s+/g, ' ').trim(), tc: c.style.getPropertyValue('--tc').trim(), tag: HB.getSched().find(b=>b.title==='연산 워밍업').tag }; }""")
        R.ok('C.07 편집 시트 종류 그리드에 코딩·태권도 등장(12칸) · 연산 워밍업을 코딩으로 → 카드 태그 “💻 코딩” · --tc #8A63D2',
             grid['n'] == 12 and grid['has'] and grid['hasT'] and grid['manage'] and card['chip'] == '💻 코딩' and card['tc'].upper() == '#8A63D2' and card['tag'] == '코딩', (grid, card))

        # 시간표 막대에도 같은 색
        top(pg); pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
        bar = pg.evaluate("""() => { const bl=[...document.querySelectorAll('#tl .tl-block')].find(e=>e.querySelector('.tl-title').textContent.includes('연산 워밍업')); return { tc: bl.style.getPropertyValue('--tc').trim(), tag: bl.querySelector('.tl-tag').textContent.replace(/\\s+/g, ' ').trim() }; }""")
        R.ok('C.08 시간표 막대 보기에서도 코딩 색(--tc #8A63D2)·태그 반영', bar['tc'].upper() == '#8A63D2' and bar['tag'] == '💻 코딩', bar)
        pg.click('#viewSeg [data-view="cards"]'); pg.wait_for_timeout(400)

        # 이름 수정(코딩 → 코딩·로봇): 블록 태그도 함께 이동
        pg.evaluate("HB.openCatsSheet()"); pg.wait_for_timeout(400)
        cid = pg.evaluate("HB.getCats().find(c=>c.name==='코딩').id")
        pg.click('#catList [data-catcard="%s"] [data-catedit]' % cid); pg.wait_for_timeout(300)
        em = pg.evaluate("document.querySelector('#catName').value")
        pg.fill('#catName', '코딩·로봇'); pg.click('#catSave'); pg.wait_for_timeout(450)
        ren = pg.evaluate("""() => ({ cats: HB.getCats().map(c=>c.name), tag: HB.getSched().find(b=>b.title==='연산 워밍업').tag, chip: ([...document.querySelectorAll('#schedBody .block-card')].find(e=>e.querySelector('.card-title').textContent.includes('연산 워밍업'))||{querySelector:()=>null}).querySelector('.tag-chip') ? [...document.querySelectorAll('#schedBody .block-card')].find(e=>e.querySelector('.card-title').textContent.includes('연산 워밍업')).querySelector('.tag-chip').textContent.trim() : '' })""")
        R.ok('C.09 과목 이름 수정(코딩 → 코딩·로봇) → 쓰던 블록 태그도 함께 이동 · 카드 칩 갱신 · 토스트',
             em == '코딩' and '코딩·로봇' in ren['cats'] and '코딩' not in ren['cats'] and ren['tag'] == '코딩·로봇' and '코딩·로봇' in ren['chip'] and '과목을 수정했어요' in toast_txt(pg), (em, ren))
        # 대표 스크린샷: 새로 만든 과목(코딩·로봇·태권도)이 보이게 시트를 아래로 내려 찍는다
        pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop = 9999"); pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / 'v9-02-custom-cats.png'))
        close_modal(pg)

        # 태권도를 다른 블록에 적용
        open_card(pg, '방 정리 & 책상 청소')
        pg.click('#tagGrid [data-tagpick="태권도"]'); pg.wait_for_timeout(120); pg.click('#editSave'); pg.wait_for_timeout(420)

        # 두 블록 완료: 코딩·로봇(40분·포함) + 태권도(15분·제외)
        complete_card(pg, '연산 워밍업')
        complete_card(pg, '방 정리 & 책상 청소')
        open_stats(pg)
        s = pg.evaluate("""() => ({ total: document.querySelector('#statsTotal').textContent.trim(), blocks: document.querySelector('#statsBlocks').textContent.trim(), subj: [...document.querySelectorAll('#statsSubjects .stats-subj-row')].map(e => e.textContent.replace(/\\s+/g, ' ').trim()), dot: (document.querySelector('#statsSubjects .stats-subj-row i') || {style:{}}).style.getPropertyValue('--sc'), today: [...document.querySelectorAll('#statsTodayList .stats-today-item')].map(e => e.className + '|' + e.textContent.replace(/\\s+/g, ' ').trim()) })""")
        R.ok('C.10 통계 그래프 반영: 코딩·로봇 40분/100% 보라 · 태권도(제외)는 공부 시간에서 빠짐(총 40분 · 1블록)',
             s['total'] == '40분' and s['blocks'] == '1' and len(s['subj']) == 1 and '코딩·로봇' in s['subj'][0] and '100%' in s['subj'][0]
             and s['dot'].upper() == '#8A63D2' and any('태권도' in x and 'no-study' in x for x in s['today']), s)
        close_modal(pg)

        # 삭제 안전 처리 (사용 중 블록 → 생활 폴백)
        pg.evaluate("HB.openCatsSheet()"); pg.wait_for_timeout(400)
        cid2 = pg.evaluate("HB.getCats().find(c=>c.name==='코딩·로봇').id")
        pg.click('#catList [data-catcard="%s"] [data-catdel]' % cid2); pg.wait_for_timeout(300)
        conf = pg.inner_text('#catList .cat-confirm')
        pg.click('#catList [data-catdelok]'); pg.wait_for_timeout(450)
        dele = pg.evaluate("""() => ({ n: HB.getCats().length, names: HB.getCats().map(c=>c.name), tag: HB.getSched().find(b=>b.title==='연산 워밍업').tag, toast: document.querySelector('#toastMsg').textContent })""")
        R.ok('C.11 사용 중인 과목 삭제: 확인 문구 “블록 1개 … 생활로” → 블록 태그 생활로 폴백 · 11종 · 토스트',
             '블록 1개' in conf and '생활' in conf and dele['n'] == 11 and '코딩·로봇' not in dele['names'] and dele['tag'] == '생활' and '삭제했어요' in dele['toast'], (conf, dele))
        close_modal(pg)
        R.ok('C.12 과목 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ D. 고정 블록 + 목표 자동 채우기 ═════════════════════════════
def sec_goals(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, h=16, mi=45)
        open_card(pg, '기상 & 씻기')
        fx0 = pg.evaluate("!!document.querySelector('#editFixed') && document.querySelector('#editFixed').closest('label').textContent.indexOf('고정 일정') >= 0")
        pg.check('#editFixed'); pg.click('#editSave'); pg.wait_for_timeout(420)
        fix1 = pg.evaluate("""() => ({ fixed: HB.getSched().filter(b=>b.fixed).map(b=>b.title + '|' + b.start + '|' + b.dur), pill: ([...document.querySelectorAll('#schedBody .block-card')].find(e=>e.querySelector('.card-title').textContent.includes('기상'))).querySelector('.fixed-pill') ? [...document.querySelectorAll('#schedBody .block-card')].find(e=>e.querySelector('.card-title').textContent.includes('기상')).querySelector('.fixed-pill').textContent.trim() : '' })""")
        R.ok('D.01 블록 편집 시트에 “🔒 고정 일정” 토글 존재', fx0)
        R.ok('D.02 기상 블록 🔒 고정 저장 → 카드 “🔒 고정” 배지 · HB.getSched().fixed',
             fix1['fixed'] == ['기상 & 씻기, 아침 식사|450|40'] and fix1['pill'] == '🔒 고정', fix1)

        reload_ready(pg)
        p1 = pg.evaluate("HB.getSched().filter(b=>b.fixed).length")
        open_card(pg, '점심 식사 & 휴식')
        pg.check('#editFixed'); pg.click('#editSave'); pg.wait_for_timeout(420)
        top(pg); pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
        barfix = pg.evaluate("""() => ([...document.querySelectorAll('#tl .tl-block')].filter(e=>e.querySelector('.tl-line2').textContent.includes('🔒')).map(e=>e.querySelector('.tl-title').textContent.trim()))""")
        R.ok('D.03 새로고침 유지 · 점심 식사도 고정 → 시간표 막대에 🔒 표시(2개)',
             p1 == 1 and sorted(barfix) == sorted(['기상 & 씻기, 아침 식사', '점심 식사 & 휴식']) and pg.evaluate("HB.getSched().filter(b=>b.fixed).length") == 2, (p1, barfix))
        pg.click('#viewSeg [data-view="cards"]'); pg.wait_for_timeout(400)

        top(pg); pg.click('#goalsBtn'); pg.wait_for_timeout(500)
        g0 = pg.evaluate("""() => ({ open: !!document.querySelector('#modalRoot .goals-sheet'), empty: !!document.querySelector('#goalEmpty'), calc: document.querySelector('#goalCalc').textContent.trim(), previewEmpty: !!document.querySelector('#goalPreviewEmpty'), applyDisabled: document.querySelector('#goalApply').disabled, title: document.querySelector('#modalRoot .sheet-title').textContent.trim() })""")
        R.ok('D.04 🎯 목표·채우기 시트 열림 · 빈 목록 문구 · 목표 없을 때 미리보기 안내 + [이대로 채우기] 비활성',
             g0['open'] and g0['empty'] and g0['previewEmpty'] and g0['applyDisabled'] and '목표' in g0['title'], g0)

        # 하루 할당량 계산 예시 3종
        pg.fill('#goalTitle', '초3 수학 문제집'); pg.fill('#goalAmount', '120'); pg.wait_for_timeout(180)
        c120 = pg.inner_text('#goalCalc')
        R.ok('D.05 120페이지 ÷ 20일 = 하루 6페이지 (약 40분)', c120 == '120페이지 ÷ 20일 = 하루 6페이지 (약 40분)', c120)
        pg.fill('#goalAmount', '12'); pg.select_option('#goalUnit', '단원'); pg.fill('#goalEnd', '2027-01-15'); pg.wait_for_timeout(200)
        c12 = pg.inner_text('#goalCalc')
        R.ok('D.06 12단원 ÷ 24일 = 2일에 1단원 (약 45분)', c12 == '12단원 ÷ 24일 = 2일에 1단원 (약 45분)', c12)
        pg.fill('#goalAmount', '30'); pg.select_option('#goalUnit', '시간'); pg.fill('#goalEnd', '2027-01-06'); pg.wait_for_timeout(200)
        c30 = pg.inner_text('#goalCalc')
        R.ok('D.07 30시간 ÷ 15일 = 하루 2시간', c30 == '30시간 ÷ 15일 = 하루 2시간', c30)

        # 다시 120페이지 / 20일로 되돌려 저장
        pg.fill('#goalAmount', '120'); pg.select_option('#goalUnit', '페이지'); pg.fill('#goalEnd', '2027-01-11'); pg.wait_for_timeout(180)
        pg.click('#goalSave'); pg.wait_for_timeout(480)
        g1 = pg.evaluate("""() => ({ goals: HB.getGoals(), cardCalc: (document.querySelector('#goalList .goal-card .goal-calc') || {}).textContent, stored: JSON.parse(localStorage.getItem('hb:goals:v1') || 'null'), toast: document.querySelector('#toastMsg').textContent, sum: (document.querySelector('#goalPreviewSum') || {}).textContent })""")
        R.ok('D.08 목표 저장: 초3 수학 문제집 · 120페이지 · 20일 공부(매일) · 카드에 “하루 6페이지 (약 40분)” · 미리보기 1개',
             len(g1['goals']) == 1 and g1['goals'][0]['title'] == '초3 수학 문제집' and g1['goals'][0]['amount'] == 120 and g1['cardCalc'] == '120페이지 ÷ 20일 = 하루 6페이지 (약 40분)'
             and g1['stored'] and g1['stored']['goals'][0]['days'] == [0, 1, 2, 3, 4, 5, 6] and '목표를 추가했어요' in g1['toast'] and '고정 2개 유지' in (g1['sum'] or ''), g1)

        # 두 번째 목표(한자 5급 · 20페이지 → 하루 10분) 저장 → 휴식 포함 미리보기
        pg.fill('#goalTitle', '한자 5급'); pg.select_option('#goalTag', '한문'); pg.fill('#goalAmount', '20'); pg.wait_for_timeout(160)
        pg.click('#goalSave'); pg.wait_for_timeout(450)
        pv = pg.evaluate("""() => ({ sum: document.querySelector('#goalPreviewSum').textContent.replace(/\\s+/g, ' ').trim(), items: [...document.querySelectorAll('#goalPreview .gf-item')].map(e => ({ kind: e.getAttribute('data-kind'), t: e.querySelector('.gf-time').textContent.trim(), title: e.querySelector('.gf-title').textContent.trim(), dur: e.querySelector('.gf-dur').textContent.trim() })), applyDisabled: document.querySelector('#goalApply').disabled })""")
        kinds = [x['kind'] for x in pv['items']]
        goal_items = [x for x in pv['items'] if x['kind'] == 'goal']
        fixed_items = [x for x in pv['items'] if x['kind'] == 'fixed']
        brk = [x for x in pv['items'] if x['kind'] == 'break']
        R.ok('D.09 미리보기: 🔒 고정 2개 그대로 + 목표 2개(초3 수학 문제집 40분 · 한자 5급 10분) + ☕ 휴식 10분 배치 · 겹침 0 · [이대로 채우기] 활성',
             len(goal_items) == 2 and len(fixed_items) == 2 and len(brk) == 1 and not pv['applyDisabled']
             and fixed_items[0]['title'] == '기상 & 씻기, 아침 식사' and fixed_items[0]['t'] == '07:30–08:10'
             and goal_items[0]['title'] == '초3 수학 문제집' and goal_items[0]['t'] == '08:10–08:50' and goal_items[0]['dur'] == '40분'
             and brk[0]['t'] == '08:50–09:00' and brk[0]['dur'] == '10분'
             and goal_items[1]['title'] == '한자 5급' and goal_items[1]['t'] == '09:00–09:10'
             and fixed_items[1]['t'] == '12:10–13:00' and '고정 2개 유지' in pv['sum'] and '새로 채울 블록 3개' in pv['sum'], pv)
        # 대표 스크린샷: 미리보기 목록이 한눈에 보이게 시트를 내려 찍는다
        pg.evaluate("document.querySelector('#goalPreview').scrollIntoView({ block: 'center' })"); pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / 'v9-03-goal-autofill.png'))

        # 미리보기 ↔ 고정 블록 겹침 0 검증
        overlap = pg.evaluate("""() => { const pv = HB.autoFillPreview(); const toMin = (s) => { const m = /(\\d\\d):(\\d\\d)/.exec(s); return (+m[1]) * 60 + (+m[2]); }; const fx = pv.fixed.map(b => [b.start, b.start + b.dur]); const bad = []; pv.placements.forEach(p => { const ps = p.start, pe = p.start + p.dur; fx.forEach(f => { if (Math.min(pe, f[1]) - Math.max(ps, f[0]) > 0) bad.push([p.title, ps, pe, f]); }); }); return { bad: bad, n: pv.placements.length, goalMin: pv.goalMin }; }""")
        R.ok('D.10 미리보기 배치가 고정 블록과 겹침 0 · 배치 3개 · 목표 공부 50분', len(overlap['bad']) == 0 and overlap['n'] == 3 and overlap['goalMin'] == 50, overlap)

        # 이대로 채우기
        uc0 = pg.evaluate("HB.undoCount()")
        pg.click('#goalApply'); pg.wait_for_timeout(550)
        ap = pg.evaluate("""() => ({ modal: !!document.querySelector('#modalRoot .sheet'), sched: HB.getSched().map(b => ({ id: b.id, start: b.start, dur: b.dur, title: b.title, tag: b.tag, fixed: !!b.fixed, memo: b.memo || '' })), toast: document.querySelector('#toastMsg').textContent, undo: HB.undoCount(), fixedCard: document.querySelectorAll('#schedBody .block-card .fixed-pill').length })""")
        sc = ap['sched']
        R.ok('D.11 [이대로 채우기] → 시트 닫힘 · 시각순 5블록(고정 2 그대로 + 🎯 수학 40분 + ☕ 휴식 10분 + 🎯 한자 10분) · 토스트 · 되돌리기 +1단계',
             (not ap['modal']) and [b['title'] for b in sc] == ['기상 & 씻기, 아침 식사', '🎯 초3 수학 문제집', '☕ 휴식', '🎯 한자 5급', '점심 식사 & 휴식']
             and sc[0]['fixed'] and sc[0]['start'] == 450 and sc[0]['dur'] == 40 and sc[3]['fixed'] is False and sc[4]['fixed'] and sc[4]['start'] == 730 and sc[4]['dur'] == 50
             and sc[1]['start'] == 490 and sc[1]['dur'] == 40 and sc[1]['tag'] == '수학' and sc[2]['dur'] == 10 and sc[3]['start'] == 540 and sc[3]['dur'] == 10 and sc[3]['tag'] == '한문'
             and '목표로 빈 시간을 자동으로 채웠어요' in ap['toast'] and ap['undo'] == uc0 + 1 and ap['fixedCard'] == 2, (uc0, ap))

        # 되돌리기
        pg.evaluate("window.scrollTo(0,0)"); pg.click('#undoBtn'); pg.wait_for_timeout(500)
        un = pg.evaluate("""() => ({ n: HB.getSched().length, fixed: HB.getSched().filter(b => b.fixed).length, undo: HB.undoCount(), t3: (HB.getSched()[3] || {}).title, toast: document.querySelector('#toastMsg').textContent })""")
        R.ok('D.12 ↩️ 되돌리기 → 원래 21블록 · 고정 2 그대로 · 되돌리기 단계 소진 · “되돌렸어요”',
             un['n'] == 21 and un['fixed'] == 2 and un['undo'] == uc0 and un['t3'] == '수학 개념·원리 탐구' and '되돌렸어요' in un['toast'], (uc0, un))

        # 다시 적용 → 새로고침 유지
        top(pg); pg.click('#goalsBtn'); pg.wait_for_timeout(450); pg.click('#goalApply'); pg.wait_for_timeout(500)
        reload_ready(pg)
        rs = pg.evaluate("HB.getSched().map(b => (b.fixed ? 'F|' : '') + b.start + '|' + b.dur + '|' + b.title)")
        R.ok('D.13 자동 채운 일정 새로고침 뒤에도 유지(5블록 · 고정 2 · 🎯 2 · ☕ 1)',
             rs == ['F|450|40|기상 & 씻기, 아침 식사', '490|40|🎯 초3 수학 문제집', '530|10|☕ 휴식', '540|10|🎯 한자 5급', 'F|730|50|점심 식사 & 휴식'], rs)

        # 목표 수정·삭제
        top(pg); pg.click('#goalsBtn'); pg.wait_for_timeout(450)
        gid = pg.evaluate("HB.getGoals().find(g => g.title === '초3 수학 문제집').id")
        pg.click('#goalList [data-goal="%s"] [data-goaledit]' % gid); pg.wait_for_timeout(320)
        pg.fill('#goalAmount', '60'); pg.wait_for_timeout(160)
        c60 = pg.inner_text('#goalCalc')
        pg.click('#goalSave'); pg.wait_for_timeout(420)
        ed = pg.evaluate("HB.getGoals().find(g => g.title === '초3 수학 문제집').amount")
        pg.click('#goalList [data-goal="%s"] [data-goaldel]' % gid); pg.wait_for_timeout(280)
        conf = pg.inner_text('#goalList .cat-confirm')
        pg.click('#goalList .cat-confirm [data-goaldelok]'); pg.wait_for_timeout(380)
        dl = pg.evaluate("HB.getGoals().map(g => g.title)")
        R.ok('D.14 목표 수정(120→60페이지 → 하루 3페이지) · 삭제 확인 문구 2단계 → 1개 남음',
             c60 == '60페이지 ÷ 20일 = 하루 3페이지 (약 20분)' and ed == 60 and '초3 수학 문제집' in conf and dl == ['한자 5급'], (c60, ed, conf, dl))
        close_modal(pg)
        R.ok('D.15 목표·고정 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ E. 디데이 ═════════════════════════════
def sec_dday(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, h=16, mi=45)
        top(pg)
        init = pg.evaluate("""() => ({ add: !!document.querySelector('#ddayAddBtn'), text: document.querySelector('#ddayAddBtn').textContent.replace(/\\s+/g, ' ').trim(), chips: document.querySelectorAll('#ddayChips .dday-chip').length, h: Math.round(document.querySelector('#ddayAddBtn').getBoundingClientRect().height) })""")
        R.ok('E.01 디데이 없음: 맨 위 칩 줄에 “📅 디데이 추가”(높이 40+) 하나', init['add'] and '디데이 추가' in init['text'] and init['chips'] == 1 and init['h'] >= 40, init)
        pg.click('#ddayAddBtn'); pg.wait_for_timeout(420)
        R.ok('E.02 칩 탭 → 📅 디데이 관리 시트 열림 · 빈 문구 “아직 디데이가 없어요”',
             pg.evaluate("!!document.querySelector('#modalRoot .ddays-sheet')") and '아직 디데이가 없어요' in pg.inner_text('#ddayList'), pg.inner_text('#ddayList')[:80])

        # D-2
        pg.fill('#ddayEmoji', '🎄'); pg.fill('#ddayTitle', '크리스마스'); pg.fill('#ddayDate', '2026-12-25'); pg.click('#ddaySave'); pg.wait_for_timeout(420)
        # D-Day
        pg.fill('#ddayEmoji', '📐'); pg.fill('#ddayTitle', '수학 단원평가'); pg.fill('#ddayDate', '2026-12-23'); pg.click('#ddaySave'); pg.wait_for_timeout(380)
        # D+3
        pg.fill('#ddayEmoji', '🎂'); pg.fill('#ddayTitle', '생일'); pg.fill('#ddayDate', '2026-12-20'); pg.click('#ddaySave'); pg.wait_for_timeout(380)
        dd = pg.evaluate("HB.getDdays()")
        chips = pg.evaluate("""() => [...document.querySelectorAll('#ddayChips .dday-chip:not(.add)')].map(e => ({ text: e.textContent.replace(/\\s+/g, '').trim(), cls: e.className, pin: e.classList.contains('pinned') }))""")
        texts = [c['text'] for c in chips]
        R.ok('E.03 디데이 3개 추가: 🎄 크리스마스 D-2 · 📐 수학 단원평가 D-Day · 🎂 생일 D+3 · 첫 항목 자동 핀',
             len(dd) == 3 and '🎄크리스마스D-2' in texts and '📐수학단원평가D-Day' in texts and '🎂생일D+3' in texts
             and dd[0]['pinned'] is True and chips[0]['pin'] is True, (dd, chips))
        # 클래스 정확성: D-Day 칩 today, D+3 칩 past
        cls_map = {c['text']: c['cls'] for c in chips}
        R.ok('E.04 상태 구분: 크리스마스 D-2(pinned) · 수학 단원평가 D-Day(today 강조) · 생일 D+3(past 흐리게)',
             'pinned' in cls_map.get('🎄크리스마스D-2', '') and 'today' in cls_map.get('📐수학단원평가D-Day', '') and 'past' in cls_map.get('🎂생일D+3', ''), cls_map)

        # 핀 고정: 수학 단원평가를 대표로
        pid = [d for d in dd if d['title'] == '수학 단원평가'][0]['id']
        pg.click('#ddayList [data-dday="%s"] [data-ddaypin]' % pid); pg.wait_for_timeout(380)
        pin = pg.evaluate("""() => ({ dd: HB.getDdays().filter(d => d.pinned).map(d => d.title), chips: [...document.querySelectorAll('#ddayChips .dday-chip:not(.add)')].map(e => e.textContent.replace(/\\s+/g, '').trim() + (e.classList.contains('pinned') ? '|PIN' : '')), pinBtn: document.querySelector('#ddayList [data-dday="%s"] .dday-pin').classList.contains('on') })""" % pid)
        R.ok('E.05 📌 핀 고정: 수학 단원평가 대표 핀 · 핀 칩 2개 · D-Day 칩이 맨 앞',
             sorted(pin['dd']) == sorted(['크리스마스', '수학 단원평가']) and pin['pinBtn'] and sum(1 for c in pin['chips'] if '|PIN' in c) == 2 and pin['chips'][0].startswith('📐수학단원평가D-Day'), pin)

        # 수정: 크리스마스 → 크리스마스 연휴
        cid = [d for d in dd if d['title'] == '크리스마스'][0]['id']
        pg.click('#ddayList [data-dday="%s"] [data-ddayedit]' % cid); pg.wait_for_timeout(300)
        pg.fill('#ddayTitle', '크리스마스 연휴'); pg.click('#ddaySave'); pg.wait_for_timeout(400)
        R.ok('E.06 디데이 수정: 크리스마스 → 크리스마스 연휴 · 칩 문구 갱신',
             any(c['text'] == '🎄크리스마스연휴D-2' for c in pg.evaluate("""[...document.querySelectorAll('#ddayChips .dday-chip:not(.add)')].map(e => ({ text: e.textContent.replace(/\\s+/g, '').trim() }))""")), None)

        # 삭제: 생일
        bid = [d for d in dd if d['title'] == '생일'][0]['id']
        pg.click('#ddayList [data-dday="%s"] [data-ddaydel]' % bid); pg.wait_for_timeout(250)
        cmsg = pg.inner_text('#ddayList .cat-confirm')
        pg.click('#ddayList .cat-confirm [data-ddaydelok]'); pg.wait_for_timeout(360)
        R.ok('E.07 디데이 삭제: 확인 2단계(“생일 디데이를 지울까요?”) → 2개 남음 · 칩에서 사라짐',
             '지울까요' in cmsg and pg.evaluate("HB.getDdays().length") == 2 and not any('생일' in x for x in pg.evaluate("Array.from(document.querySelectorAll('#ddayChips .dday-chip')).map(e => e.textContent)")), cmsg)
        pg.evaluate('history.back()'); pg.wait_for_timeout(380)

        # 새로고침 유지
        reload_ready(pg)
        ch2 = pg.evaluate("""() => ({ n: HB.getDdays().length, chips: [...document.querySelectorAll('#ddayChips .dday-chip:not(.add)')].map(e => e.textContent.replace(/\\s+/g, '').trim()), stored: JSON.parse(localStorage.getItem('hb:ddays:v1') || 'null').ddays.length })""")
        R.ok('E.08 새로고침 유지: hb:ddays:v1 2개 · 칩 “크리스마스 연휴 D-2 · 수학 단원평가 D-Day” · 핀 유지',
             ch2['n'] == 2 and ch2['stored'] == 2 and '📐수학단원평가D-Day' in ch2['chips'] and '🎄크리스마스연휴D-2' in ch2['chips'] and pg.evaluate("HB.getDdays().filter(d=>d.pinned).length") == 2, ch2)

        # 칩 탭 → 시트 → 뒤로가기
        top(pg)
        pg.click('#ddayChips .dday-chip:not(.add)'); pg.wait_for_timeout(400)
        opened = pg.evaluate("!!document.querySelector('#modalRoot .ddays-sheet')")
        pg.evaluate('history.back()'); pg.wait_for_timeout(380)
        R.ok('E.09 디데이 칩 탭 → 관리 시트 열림 · 뒤로가기로만 닫힘(일정 유지)', opened and pg.query_selector('#modalRoot .ddays-sheet') is None and pg.evaluate('HB.S.tab') == 'schedule')
        R.ok('E.10 디데이 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ F. 오늘 잊지 않을 일 ═════════════════════════════
def sec_todos(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, h=16, mi=45)
        top(pg)
        f0 = pg.evaluate("""() => ({ card: !!document.querySelector('#todoCard'), head: document.querySelector('#todoToggle').textContent.replace(/\\s+/g, ' ').trim(), open: !!document.querySelector('#todoBody'), count: document.querySelector('#todoCount').textContent.trim() })""")
        R.ok('F.01 빈 할 일 카드: 접힌 상태 “✅ 오늘 잊지 않을 일 (0)”', f0['card'] and f0['count'] == '(0)' and not f0['open'] and '오늘 잊지 않을 일' in f0['head'], f0)
        pg.click('#todoToggle'); pg.wait_for_timeout(320)
        R.ok('F.02 헤더 탭 → 펼침(입력줄 + 빈 문구)', pg.evaluate("!!document.querySelector('#todoInput') && !!document.querySelector('#todoEmpty')"))

        pg.fill('#todoInput', '두부 사오기'); pg.click('#todoAddBtn'); pg.wait_for_timeout(380)
        f1 = pg.evaluate("""() => ({ items: [...document.querySelectorAll('#todoList .todo-item .todo-text')].map(e => e.textContent), count: document.querySelector('#todoCount').textContent.trim(), stored: JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-23') || '[]'), focus: document.activeElement && document.activeElement.id, toast: document.querySelector('#toastMsg').textContent })""")
        R.ok('F.03 “두부 사오기” + 버튼 추가 → 목록 1개 · (1) · hb:todos:v1:2026-12-23 저장 · 입력칸 포커스 유지 · 토스트',
             f1['items'] == ['두부 사오기'] and f1['count'] == '(1)' and len(f1['stored']) == 1 and f1['stored'][0]['text'] == '두부 사오기' and f1['stored'][0]['done'] is False and f1['focus'] == 'todoInput' and '할 일을 추가했어요' in f1['toast'], f1)

        pg.fill('#todoInput', '엄마한테 전화하기'); pg.press('#todoInput', 'Enter'); pg.wait_for_timeout(380)
        f2 = pg.evaluate("""() => ({ items: [...document.querySelectorAll('#todoList .todo-item .todo-text')].map(e => e.textContent), count: document.querySelector('#todoCount').textContent.trim(), remain: document.querySelector('.todo-remain').textContent.trim() })""")
        R.ok('F.04 Enter로 “엄마한테 전화하기” 추가 → 2개 · (2) · “남은 할 일 2개”',
             f2['items'] == ['두부 사오기', '엄마한테 전화하기'] and f2['count'] == '(2)' and '남은 할 일 2개' in f2['remain'], f2)

        reload_ready(pg)
        f3 = pg.evaluate("""() => ({ items: [...document.querySelectorAll('#todoList .todo-item .todo-text')].map(e => e.textContent), open: !!document.querySelector('#todoBody'), count: document.querySelector('#todoCount').textContent.trim() })""")
        R.ok('F.05 새로고침 유지: 할 일 있으면 자동 펼침 · 2개 그대로', f3['open'] and f3['items'] == ['두부 사오기', '엄마한테 전화하기'] and f3['count'] == '(2)', f3)

        # 체크 / 해제
        top(pg)
        pg.click('#todoList .todo-item:first-child .todo-check'); pg.wait_for_timeout(320)
        c1 = pg.evaluate("""() => ({ done: document.querySelector('#todoList .todo-item').classList.contains('done'), aria: document.querySelector('#todoList .todo-item .todo-check').getAttribute('aria-pressed'), stored: JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-23'))[0].done, remain: document.querySelector('.todo-remain').textContent.trim() })""")
        R.ok('F.06 톡톡 체크: 첫 항목 완료 표시(.done · aria-pressed true) · 저장 done=true · “남은 할 일 1개”',
             c1['done'] and c1['aria'] == 'true' and c1['stored'] is True and '남은 할 일 1개' in c1['remain'], c1)
        pg.click('#todoList .todo-item:first-child .todo-check'); pg.wait_for_timeout(320)
        c2 = pg.evaluate("document.querySelector('#todoList .todo-item').classList.contains('done')")
        R.ok('F.07 다시 누르면 완료 해제(.done 해제)', c2 is False, c2)

        # 어제 미완료 이월
        seed(pg, {'hb:todos:v1:2026-12-22': [{'id': 'y1', 'text': '어제 숙제 내기', 'done': False, 'at': 1}, {'id': 'y2', 'text': '어제 한 일', 'done': True, 'at': 2}]})
        top(pg)
        carry = pg.evaluate("document.querySelector('#todoCarryBtn') ? document.querySelector('#todoCarryBtn').textContent.replace(/\\s+/g, ' ').trim() : ''")
        R.ok('F.08 어제(12/22) 미완료 1개 남음 → “↩️ 어제 남은 할 일 1개 오늘로 가져오기” 버튼', '어제 남은 할 일 1개 오늘로 가져오기' in carry, carry)
        pg.click('#todoCarryBtn'); pg.wait_for_timeout(420)
        cr = pg.evaluate("""() => ({ items: [...document.querySelectorAll('#todoList .todo-item .todo-text')].map(e => e.textContent), today: JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-23')), yest: JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-22')), toast: document.querySelector('#toastMsg').textContent, carryGone: !document.querySelector('#todoCarryBtn') })""")
        R.ok('F.09 이월 원터치: 오늘 목록 3개(어제 숙제 내기 추가) · 어제에는 완료 항목만 남음 · 버튼 사라짐 · 토스트',
             cr['items'] == ['두부 사오기', '엄마한테 전화하기', '어제 숙제 내기'] and len(cr['today']) == 3 and len(cr['yest']) == 1 and cr['yest'][0]['done'] is True and cr['carryGone'] and '가져왔어요' in cr['toast'], cr)

        # 삭제
        pg.click('#todoList .todo-item:last-child .todo-del'); pg.wait_for_timeout(350)
        d2 = pg.evaluate("""() => ({ items: [...document.querySelectorAll('#todoList .todo-item .todo-text')].map(e => e.textContent), stored: JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-23')).length, count: document.querySelector('#todoCount').textContent.trim() })""")
        R.ok('F.10 ✕ 삭제: 2개로 줄고 저장 반영 · (2)', d2['items'] == ['두부 사오기', '엄마한테 전화하기'] and d2['stored'] == 2 and d2['count'] == '(2)', d2)

        # 접기
        pg.click('#todoToggle'); pg.wait_for_timeout(320)
        col = pg.evaluate("!!document.querySelector('#todoBody') === false && document.querySelector('#todoCount').textContent.trim() === '(2)'")
        R.ok('F.11 헤더 다시 탭 → 접힘(본문 숨김 · 개수 표시 유지)', col is True)
        pg.screenshot(path=str(SHOTS / 'v9-04-dday-todos.png'))
        R.ok('F.12 할 일 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ G. native-alarm.js 훅 ═════════════════════════════
MOCK_NATIVE = """
window.__nativeCalls = [];
window.Capacitor = {
  isNativePlatform: function () { return true; },
  Plugins: { HaruAlarm: {
    syncScheduleAlarms: function (o) { window.__nativeCalls.push(['sync', o && o.items ? o.items.length : 0]); return Promise.resolve({ scheduled: o && o.items ? o.items.length : 0, nextAt: Date.now() + 3600000, nextTitle: '수학 개념' }); },
    getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: false, sdkInt: 33 }); },
    requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
    openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
    openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
    testAlarmNow: function (p) { window.__nativeCalls.push(['test', p && p.title]); return Promise.resolve(true); },
    saveVoiceClip: function () { return Promise.resolve(true); },
    deleteVoiceClip: function () { return Promise.resolve(true); }
  } }
};
"""


def sec_native(pw):
    br = launch(pw)
    try:
        # 1) 일반 브라우저(PWA) — 완전 무해
        ctx, pg, errs = goto_clock(br, h=16, mi=45)
        pg.wait_for_timeout(600)
        w = pg.evaluate("""() => ({ cap: typeof window.Capacitor, nat: typeof window.HaruNativeAlarm, btn: (() => { const b = document.querySelector('#hbNativeAlarmBtn'); return b ? { hidden: b.hidden, disp: getComputedStyle(b).display, w: b.getBoundingClientRect().width } : null; })(), style: !!document.querySelector('#hnStyle'), root: !!document.querySelector('#hbNativeRoot'), sw: document.documentElement.scrollWidth })""")
        R.ok('G.01 일반 브라우저: 📱 앱 알람 버튼 hidden · 표시 안 됨 · 스타일 미주입 · 허용 목록 무노출',
             w['cap'] == 'undefined' and w['nat'] == 'undefined' and w['btn'] and w['btn']['hidden'] is True and w['btn']['disp'] == 'none' and w['btn']['w'] == 0 and w['style'] is False and w['root'] is False, w)
        R.ok('G.02 일반 브라우저: 콘솔 오류 0 · 가로 넘침 0', len(errs_clean(errs)) == 0 and w['sw'] == 390, errs_clean(errs)[:3])
        swr = pg.evaluate("""async () => { const r = await navigator.serviceWorker.ready; const ks = await caches.keys(); return { ok: !!r.active, keys: ks, v9: ks.indexOf('haru-block-v12') >= 0, old: ks.filter(k => k.indexOf('haru-block') === 0 && k !== 'haru-block-v12'), na: !!(await caches.open('haru-block-v12')).match(location.origin + '/happystudy/haru-block/native-alarm.js') }; }""")
        R.ok('G.03 일반 브라우저: SW 등록 유지 · 캐시 haru-block-v12 · native-alarm.js 포함 · 옛 캐시 없음', swr['ok'] and swr['v9'] and len(swr['old']) == 0 and swr['na'], swr)
        ctx.close()

        # 2) 모의 네이티브 환경
        ctx2, pg2, errs2 = goto_clock(br, h=16, mi=45, init_script=NOAUDIO + MOCK_NATIVE)
        pg2.wait_for_function("window.HaruNativeAlarm && window.HaruNativeAlarm.available === true", timeout=8000)
        pg2.wait_for_timeout(900)
        n = pg2.evaluate("""() => ({ btn: (() => { const b = document.querySelector('#hbNativeAlarmBtn'); return b ? { hidden: b.hidden, disp: getComputedStyle(b).display, text: b.textContent.trim(), w: Math.round(b.getBoundingClientRect().width) } : null; })(), style: !!document.querySelector('#hnStyle'), root: !!document.querySelector('#hbNativeRoot'), avail: window.HaruNativeAlarm.available, calls: window.__nativeCalls, status: window.HaruNativeAlarm.getStatus(), last: window.HaruNativeAlarm.getLastResult(), sw: document.documentElement.scrollWidth })""")
        R.ok('G.04 모의 네이티브: 📱 앱 알람 버튼 표시(📱 앱 알람 · 너비>0) · 스타일 주입 · #hbNativeRoot 생성 · available',
             n['btn'] and n['btn']['hidden'] is False and n['btn']['disp'] != 'none' and n['btn']['text'] == '📱 앱 알람' and n['btn']['w'] > 0 and n['style'] and n['root'] and n['avail'] is True, n)
        R.ok('G.05 모의 네이티브: HaruAlarm.syncScheduleAlarms 호출(알람 items > 0) · 권한 상태 반영(notifications/exactAlarm true · batteryExempt false)',
             any(c[0] == 'sync' and c[1] > 0 for c in n['calls']) and n['status']['notifications'] is True and n['status']['exactAlarm'] is True and n['status']['batteryExempt'] is False, (n['calls'][:3], n['status']))
        pg2.click('#hbNativeAlarmBtn'); pg2.wait_for_timeout(500)
        sh = pg2.evaluate("""() => { const r = document.querySelector('#hbNativeRoot'); return { hidden: r.hidden, title: r.querySelector('#hnTitle').textContent.trim(), html: r.querySelector('#hnBody').innerText.replace(/\\s+/g, ' ').slice(0, 700), sw: document.documentElement.scrollWidth }; }""")
        R.ok('G.06 모의 네이티브: 버튼 탭 → “📱 앱 알람 설정” 시트 열림 · 알림/정확한 알람/배터리 예외/예약 개수/테스트 버튼',
             sh['hidden'] is False and '앱 알람 설정' in sh['title'] and '알림 허용' in sh['html'] and '정확한 알람' in sh['html'] and '배터리 최적화 예외' in sh['html'] and '예약된 앱 알람' in sh['html'] and '테스트 알람' in sh['html'], sh)
        pg2.click('#hnTestBtn'); pg2.wait_for_timeout(300)
        tt = pg2.evaluate("({ calls: window.__nativeCalls, msg: document.querySelector('#hnTestMsg').textContent })")
        pg2.click('#hnCloseBtn'); pg2.wait_for_timeout(250)
        R.ok('G.07 모의 네이티브: 5초 뒤 테스트 알람 호출 · 안내 문구 · 닫기 동작', any(c[0] == 'test' for c in tt['calls']) and '5초 뒤' in tt['msg'] and pg2.evaluate("document.querySelector('#hbNativeRoot').hidden") is True, tt)
        sw2 = pg2.evaluate("async () => { try { const rs = await navigator.serviceWorker.getRegistrations(); return rs.length; } catch (e) { return -1; } }")
        R.ok('G.08 모의 네이티브: 서비스워커 등록 건너뜀(등록 0) · 가로 넘침 0 · 콘솔 오류 0',
             sw2 == 0 and n['sw'] == 390 and len(errs_clean(errs2)) == 0, (sw2, errs_clean(errs2)[:3]))
        ctx2.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ H. 반응형 · 대비 · 스크린샷 ═════════════════════════════
def sec_responsive(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br, w=390, hh=844, h=16, mi=45)
        # 데이터 준비: 디데이 2개 · 완료 1개 · 할 일 2개 · 목표 1개
        seed(pg, {
            'hb:ddays:v1': {'version': 1, 'ddays': [{'id': 'd1', 'title': '크리스마스', 'date': '2026-12-25', 'emoji': '🎄', 'pinned': True}, {'id': 'd2', 'title': '수학 단원평가 준비하기', 'date': '2027-01-04', 'emoji': '📐', 'pinned': False}]},
            'hb:todos:v1:2026-12-23': [{'id': 't1', 'text': '두부 사오기', 'done': False, 'at': 1}, {'id': 't2', 'text': '엄마한테 전화하기 · 책 반납하기', 'done': False, 'at': 2}],
            'hb:goals:v1': {'version': 1, 'goals': [{'id': 'g1', 'title': '초3 수학 문제집', 'tag': '수학', 'start': '2026-12-23', 'end': '2027-01-11', 'amount': 120, 'unit': '페이지', 'dailyMin': 0, 'days': [0, 1, 2, 3, 4, 5, 6], 'buffer': 0, 'createdAt': 1}]},
        })
        complete_card(pg, '연산 워밍업')
        top(pg)
        open_card(pg, '기상 & 씻기'); pg.check('#editFixed'); pg.click('#editSave'); pg.wait_for_timeout(420)
        top(pg)
        m390 = pg.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width) }; }; return { sw: document.documentElement.scrollWidth, bw: document.body.scrollWidth, tool: r('#v9Tools'), sbtn: r('#statsBtn'), gbtn: r('#goalsBtn'), todo: r('#todoCard'), dday: r('#ddayRow'), chips: document.querySelectorAll('#ddayChips .dday-chip').length, todoOpen: !!document.querySelector('#todoBody'), pill: !!document.querySelector('.fixed-pill') }; }""")
        R.ok('H.01 390×844 일정 상단: 가로 넘침 0 · 도구 2버튼·할 일 카드·디데이 칩·🔒 고정 배지 화면 안 · 칩 3개(디데이 2 + ＋)',
             m390['sw'] == 390 and m390['bw'] <= 390 and m390['tool']['r'] <= 390 and m390['sbtn']['l'] >= 0 and m390['gbtn']['r'] <= 390 and m390['todo']['r'] <= 390 and m390['dday']['r'] <= 390 and m390['chips'] == 3 and m390['todoOpen'] and m390['pill'], m390)
        pg.screenshot(path=str(SHOTS / 'v9-04-dday-todos.png'))

        # 390: 네 시트 넘침 0 + 요소 화면 안
        def sheet_check(pg, open_js, sel):
            pg.evaluate(open_js); pg.wait_for_timeout(420)
            r = pg.evaluate("""(sel) => { const sh = document.querySelector(sel); if (!sh) return null; const rr = sh.getBoundingClientRect(); const bad = [...sh.querySelectorAll('button,input,select,.stats-total,.stats-hero,.goal-calc-live,.gf-item,.cat-card,.dday-item,.goal-card,.stats-feedback,.grass-grid')].filter(e => { const b = e.getBoundingClientRect(); return b.right > innerWidth + 1 || b.left < -1; }).length; return { sw: document.documentElement.scrollWidth, r: Math.round(rr.right), l: Math.round(rr.left), w: Math.round(rr.width), bad: bad }; }""", sel)
            pg.evaluate('history.back()'); pg.wait_for_timeout(360)
            return r
        s_stats = sheet_check(pg, "HB.openStatsSheet('month')", '#modalRoot .stats-sheet')
        s_cats = sheet_check(pg, "HB.openCatsSheet()", '#modalRoot .cats-sheet')
        s_dday = sheet_check(pg, "HB.openDdaySheet('d1')", '#modalRoot .ddays-sheet')
        s_goal = sheet_check(pg, "HB.openGoalsSheet()", '#modalRoot .goals-sheet')
        R.ok('H.02 390 시트 4종(통계·과목·디데이·목표) 가로 넘침 0 · 삐져나온 컨트롤 0',
             all(x and x['sw'] == 390 and x['bad'] == 0 and x['r'] <= 390 and x['l'] >= 0 for x in [s_stats, s_cats, s_dday, s_goal]), (s_stats, s_cats, s_dday, s_goal))

        # 대비 (통계 시트 + 일정 상단)
        pg.evaluate("HB.openStatsSheet('today')"); pg.wait_for_timeout(420)
        cr = contrast_min(pg, [('#statsTotal', 'card'), ('.stats-hero-label', 'card'), ('#statsChipBlocks', 'card'), ('.fb-title', 'card'), ('.stats-subj-name', 'card'), ('.stats-today-item .stj-title', 'bg'), ('#statsChartTitle', 'card')])
        low = [x for x in cr if x['ratio'] < 4.5]
        R.ok('H.03 통계 시트 핵심 텍스트 대비 4.5:1+ (큰 숫자·라벨·칩·피드백·과목명·오늘 목록)', len(low) == 0, cr)
        pg.evaluate('history.back()'); pg.wait_for_timeout(360)
        top(pg)
        cr2 = contrast_min(pg, [('.v9-tool b', 'card'), ('.v9-tool small', 'card'), ('.todo-head b', 'card'), ('.todo-text', 'card'), ('.dday-chip .dd-title', 'card'), ('.dday-chip .dd-label', 'card'), ('.fixed-pill', 'card')])
        low2 = [x for x in cr2 if x['ratio'] < 4.5]
        R.ok('H.04 일정 상단 v9 요소 대비 4.5:1+ (도구 버튼·할 일·디데이 칩·고정 배지)', len(low2) == 0, cr2)
        R.ok('H.05 390 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()

        # ── 320×568 ──
        ctx2, pg2, errs2 = goto_clock(br, w=320, hh=568, h=16, mi=45)
        seed(pg2, {
            'hb:ddays:v1': {'version': 1, 'ddays': [{'id': 'd1', 'title': '크리스마스', 'date': '2026-12-25', 'emoji': '🎄', 'pinned': True}, {'id': 'd2', 'title': '수학 단원평가 준비하기', 'date': '2027-01-04', 'emoji': '📐', 'pinned': False}]},
            'hb:todos:v1:2026-12-23': [{'id': 't1', 'text': '두부 사오기', 'done': False, 'at': 1}, {'id': 't2', 'text': '엄마한테 전화하기 · 책 반납하기 오래오래 남는 긴 할 일 제목', 'done': False, 'at': 2}],
            'hb:goals:v1': {'version': 1, 'goals': [{'id': 'g1', 'title': '초3 수학 문제집', 'tag': '수학', 'start': '2026-12-23', 'end': '2027-01-11', 'amount': 120, 'unit': '페이지', 'dailyMin': 0, 'days': [0, 1, 2, 3, 4, 5, 6], 'buffer': 0, 'createdAt': 1}]},
        })
        complete_card(pg2, '연산 워밍업')
        top(pg2)
        m320 = pg2.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right) }; }; const over = [...document.querySelectorAll('#panel-schedule .todo-card *, #panel-schedule .v9-tools *, #panel-schedule .dday-row, #panel-schedule .mathcard')].filter(e => { const b = e.getBoundingClientRect(); return b.width > 0 && (b.right > innerWidth + 1); }).map(e => e.className || e.tagName).slice(0, 5); return { sw: document.documentElement.scrollWidth, sbtn: r('#statsBtn'), gbtn: r('#goalsBtn'), todo: r('#todoCard'), dday: r('#ddayRow'), over: over, btnH: Math.round(document.querySelector('#statsBtn').getBoundingClientRect().height) }; }""")
        R.ok('H.06 320×568 일정 상단: 가로 넘침 0 · 도구 버튼·할 일(긴 제목)·디데이 칩 화면 안 · 버튼 높이 44+',
             m320['sw'] == 320 and m320['sbtn']['l'] >= 0 and m320['gbtn']['r'] <= 320 and m320['todo']['r'] <= 320 and m320['dday']['r'] <= 320 and len(m320['over']) == 0 and m320['btnH'] >= 44, m320)
        pg2.screenshot(path=str(SHOTS / 'v9-05-320-check.png'))

        def sheet_check320(open_js, sel):
            pg2.evaluate(open_js); pg2.wait_for_timeout(450)
            r = pg2.evaluate("""(sel) => { const sh = document.querySelector(sel); if (!sh) return null; const bad = [...sh.querySelectorAll('button,input,select,.stats-total,.goal-calc-live,.gf-item,.cat-card,.dday-item,.goal-card,.stats-feedback,.grass-grid,.stats-subj-row')].filter(e => { const b = e.getBoundingClientRect(); return b.right > innerWidth + 1 || b.left < -1; }).length; return { sw: document.documentElement.scrollWidth, bad: bad, w: Math.round(Math.min(innerWidth, sh.getBoundingClientRect().right)) <= 320 }; }""", sel)
            pg2.evaluate('history.back()'); pg2.wait_for_timeout(380)
            return r
        t320 = [sheet_check320("HB.openStatsSheet('month')", '#modalRoot .stats-sheet'),
                sheet_check320("HB.openCatsSheet()", '#modalRoot .cats-sheet'),
                sheet_check320("HB.openDdaySheet('d1')", '#modalRoot .ddays-sheet'),
                sheet_check320("HB.openGoalsSheet()", '#modalRoot .goals-sheet')]
        R.ok('H.07 320×568 시트 4종(통계 한 달·과목·디데이·목표) 가로 넘침 0 · 삐져나온 컨트롤 0',
             all(x and x['sw'] == 320 and x['bad'] == 0 for x in t320), t320)
        R.ok('H.08 320 그룹 콘솔 오류 0', len(errs_clean(errs2)) == 0, errs_clean(errs2)[:3])
        ctx2.close()
    finally:
        try: br.close()
        except Exception: pass


with sync_playwright() as pw:
    for fn in [sec_static, sec_stats, sec_cats, sec_goals, sec_dday, sec_todos, sec_native, sec_responsive]:
        if len(sys.argv) > 1 and fn.__name__ not in sys.argv[1:]:
            continue
        for attempt in range(3):
            mark = len(R.results)
            try:
                fn(pw)
                break
            except Exception as e:
                msg = str(e)
                print('SECTION RETRY', fn.__name__, attempt, msg[:600].replace('\n', ' '))
                del R.results[mark:]
                try: time.sleep(2)
                except Exception: pass
                if attempt == 2:
                    R.err(fn.__name__ + ' section crashed repeatedly', msg[:300])

print()
p, t = R.summary()
with open(HERE / 'results-v11-features.json', 'w', encoding='utf-8') as f:
    json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
httpd.shutdown()
