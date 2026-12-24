# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v13 (v2.11 / haru-block-v13) QA (Playwright Chromium).
A. 정적·구조: 5탭(오늘·타이머·편집·잔소리·가족) · 헤더(📅·🖥️·원형 타이머) · 버전/SW/manifest · <input type=time> 0
B. 오늘 탭: 요약 바(D-day·달성률 38px) · 체크리스트 기본 펼침 · 스포트라이트 첫 진입 정중앙 · 390/320 넘침 0
C. 헤더 동작: 📅 캘린더(날짜 선택·예약) · 🖥️ 대기화면 오픈/닫기 복귀 · 12/24시 토글 연동
D. 체크리스트: 추가 폼(우선순위 4 · 기한 7종 · #hbTimePicker) · 정렬(A→C→B→D · 오늘 마감 시각순) · Big 3/A1
                    · '오늘 18:00까지' 강조 · 마감 지남 · 비오늘 시간 미표시(내일/12/28까지/이번 주/이번 달/다음 달)
E. 접기/펼치기 ▾/▸ localStorage 유지 · 기존 {text,done} 하위 호환 · 어제 남은 할 일 가져오기
F. 프랭클린 상태 4종 순환(○/✓/→/✕) · 내일로 이월 복사 · 밤 1분 정리 + 한 줄 회고(통계 시트 표시)
G. 편집 탭: 세팅 메뉴 타일 13종 → 각 시트 · 시간표 막대 뷰 · 추천/빈틈/정리/되돌리기/백업
H. 핵심 회귀: 타이머 토글 · v11 52종 말투 팩 · v12 백업·슬림 그립·시간선택기 · native-alarm(웹 숨김)
"""
import sys, json, re, datetime, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve
from playwright.sync_api import sync_playwright

APP = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
URL_APP = 'http://127.0.0.1:8990/happystudy/haru-block/'
TODAY = '2026-12-24'
TOMORROW = '2026-12-25'


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def fresh(br, w=390, h=844, dt=None, init_script=NOAUDIO, settle=650, storage=None):
    dt = dt or datetime.datetime(2026, 12, 24, 10, 0, 0, tzinfo=KST)
    ctx, pg, errs = new_page(br, width=w, height=h, init_script=init_script, storage=storage)
    pg.clock.install(time=dt)
    goto_retry(pg, URL_APP)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(settle)
    return ctx, pg, errs


def close_sheet(pg):
    # 모달의 닫기(data-mclose) 또는 Esc·배경으로 닫는다
    if not pg.evaluate("document.querySelector('#modalRoot').classList.contains('open')"):
        return
    try:
        pg.click('#modalRoot .sheet [data-mclose]', timeout=1200)
    except Exception:
        try:
            pg.keyboard.press('Escape')
        except Exception:
            pass
    pg.wait_for_timeout(150)
    if pg.evaluate("document.querySelector('#modalRoot').classList.contains('open')"):
        try:
            pg.keyboard.press('Escape')
        except Exception:
            pass
    pg.wait_for_timeout(200)


def add_todo(pg, text, pri='A', due='today', time_hm=None, date_str=None):
    """오늘 체크리스트 추가 폼으로 한 항목을 실제 UI로 넣는다."""
    if not pg.evaluate("!!document.querySelector('#todoBody')"):
        pg.click('#todoToggle'); pg.wait_for_timeout(220)
    pg.fill('#todoInput', text)
    pg.click('.todo-pri-chip[data-todo-pri="%s"]' % pri)
    pg.select_option('#todoDueSel', due)
    pg.wait_for_timeout(80)
    if due == 'today' and time_hm:
        pg.click('#todoTimeBtn'); pg.wait_for_timeout(320)
        pg.click('#tpDirectToggle'); pg.wait_for_timeout(120)
        pg.fill('#tpDirectInput', time_hm)
        pg.click('#tpDirectApply'); pg.wait_for_timeout(120)
        pg.click('#tpSet'); pg.wait_for_timeout(320)
    if due == 'date' and date_str:
        pg.fill('#todoAddDate', date_str)
    pg.click('#todoAddBtn'); pg.wait_for_timeout(320)


def todo_rows(pg):
    return pg.evaluate("""() => [...document.querySelectorAll('#todoList .todo-item')].map(li => ({
      id: li.dataset.todo, pri: li.dataset.pri, status: li.dataset.status, due: li.dataset.due,
      text: li.querySelector('.todo-text').textContent.trim(),
      rank: li.querySelector('.todo-rank') ? li.querySelector('.todo-rank').textContent.trim() : '',
      sym: li.querySelector('.todo-status').textContent.trim(),
      badge: li.querySelector('.todo-due') ? li.querySelector('.todo-due').textContent.trim() : '',
      badgeCls: li.querySelector('.todo-due') ? li.querySelector('.todo-due').className : '',
      overdue: !!li.querySelector('.todo-overdue'),
      big3: li.classList.contains('is-big3'),
      todayOpen: li.classList.contains('due-today-open'),
      cls: li.className
    }))""")


def no_time_inputs(pg):
    return pg.evaluate("document.querySelectorAll('input[type=time]').length")


# ═════════════════════════ A. 정적 · 5탭 구조 ═════════════════════════
def sec_a(pw, br):
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    mf = json.loads((APP / 'manifest.webmanifest').read_text(encoding='utf-8'))
    R.ok('A.01 app.js: HB.version 2.11.5 · 5탭(TABS 오늘·타이머·편집·잔소리·가족)',
         "version: '2.11.5'" in appjs and "name: '오늘'" in appjs and "name: '편집'" in appjs and "id: 'edit'" in appjs and "name: '대기화면'" not in appjs)
    R.ok('A.02 sw.js: CACHE haru-block-v13-4 · PRECACHE 그대로', "const CACHE = 'haru-block-v13-4-1';" in sw and "BASE + 'voice-packs.js'" in sw and 'haru-block-v12' not in sw)
    R.ok('A.03 manifest: id·start_url 유지 · 5탭 체크리스트 설명', mf['id'] == '/happystudy/haru-block/' and mf['start_url'] == '/happystudy/haru-block/' and '프랭클린' in mf['description'])
    R.ok('A.04 index.html: 📅 캘린더(#calOpenBtn) · 🖥️ 대기화면(#standOpenBtn) · 편집 패널(#panel-edit) · <input type=time> 0',
         'id="calOpenBtn"' in html and 'id="standOpenBtn"' in html and 'id="panel-edit"' in html and 'type="time"' not in html and 'type="time"' not in appjs)
    R.ok('A.05 app.js: 프랭클린·아이젠하워 구현(우선순위 A/C/B/D · 상태 ○✓→✕ · 밤 1분 정리 · hb:review)',
         'TODO_PRI_ORDER = [\'A\', \'C\', \'B\', \'D\']' in appjs and 'TODO_STATUS_CYCLE' in appjs and 'openNightReview' in appjs and "review: function (date)" in appjs)

    ctx, pg, errs = fresh(br)
    tabs = pg.evaluate("[...document.querySelectorAll('#tabbarInner .tab-btn')].map(b => b.dataset.tab + '|' + b.querySelector('span').textContent.trim())")
    R.ok('A.06 하단 탭 5개: 오늘 · 타이머 · 편집 · 잔소리 · 가족',
         tabs == ['schedule|오늘', 'timer|타이머', 'edit|편집', 'nag|잔소리', 'family|가족'], tabs)
    R.ok('A.07 탭바 5칸 균등 · 대기화면 탭 제거', pg.evaluate("document.querySelectorAll('#tabbarInner .tab-btn').length") == 5 and pg.evaluate("!document.querySelector('#tabbarInner [data-tab=\"stand\"]')"))
    # 5탭 모두 전환
    seen = []
    for t in ['schedule', 'timer', 'edit', 'nag', 'family', 'schedule']:
        pg.click('#tabbarInner [data-tab="%s"]' % t); pg.wait_for_timeout(320)
        seen.append(pg.evaluate("({tab: HB.S.tab, hidden: document.querySelector('#panel-%s').hidden, active: document.querySelector('#tabbarInner .tab-btn.active').dataset.tab})" % t))
    R.ok('A.08 5탭 전환: 패널 표시 · 활성 탭 · HB.S.tab 일치',
         all(x['tab'] == t and x['hidden'] is False for x, t in zip(seen, ['schedule', 'timer', 'edit', 'nag', 'family', 'schedule']))
         and all(x['active'] == x['tab'] for x in seen), seen)
    R.ok('A.09 HB.version 2.11.5 · 노출 <input type=time> 0 · 오류 0', pg.evaluate('HB.version') == '2.11.5' and no_time_inputs(pg) == 0 and len(errs_clean(errs)) == 0, errs_clean(errs))
    # 헤더 구성
    hdr = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const btns = [...document.querySelectorAll('#appHeader .topbar-actions > *')].map(b => ({ id: b.id, hidden: b.hidden, w: Math.round(b.getBoundingClientRect().width), h: Math.round(b.getBoundingClientRect().height), r: Math.round(b.getBoundingClientRect().right) }));
      const ck = q('#nowClock').getBoundingClientRect(), dt = q('#dateChip').getBoundingClientRect();
      return { btns, clock: q('#nowClock').textContent.trim(), date: q('#dateChip').textContent.trim(), clockFs: parseFloat(getComputedStyle(q('#nowClock')).fontSize), dateFs: parseFloat(getComputedStyle(q('#dateChip')).fontSize), clockRight: Math.round(ck.right), dtRight: Math.round(dt.right), vw: innerWidth, hdrH: Math.round(q('#appHeader').getBoundingClientRect().height) };
    }""")
    calB = [b for b in hdr['btns'] if b['id'] == 'calOpenBtn']; sob = [b for b in hdr['btns'] if b['id'] == 'standOpenBtn']; nat = [b for b in hdr['btns'] if b['id'] == 'hbNativeAlarmBtn']
    acq = [b for b in hdr['btns'] if b['id'] == 'alarmQuickBtn']
    R.ok('A.10 헤더: 작은 날짜 + 큰 시각 · 커스텀 SVG 캘린더 · 대기화면 · 알람 퀵 제어 · 원형 타임타이머(44px+)',
         hdr['clockFs'] >= 24 and hdr['clockFs'] > hdr['dateFs'] and calB and calB[0]['w'] >= 44 and calB[0]['h'] >= 44 and sob and sob[0]['w'] >= 44 and sob[0]['h'] >= 44 and acq and acq[0]['w'] >= 44 and acq[0]['h'] >= 44 and len([b for b in hdr['btns'] if not b['hidden']]) == 4, hdr)
    R.ok('A.11 📱 앱 알람 버튼은 권한 꺼짐 경고 때만(웹 기본 숨김)', nat and nat[0]['hidden'] is True, nat)
    ctx.close()


# ═════════════════════════ B. 오늘 탭 (첫 화면) ═════════════════════════
def sec_b(pw, br):
    for (w, h, tag) in [(390, 844, '390'), (320, 568, '320')]:
        ctx, pg, errs = fresh(br, w, h)
        info = pg.evaluate("""() => {
          const q = s => document.querySelector(s);
          const sr = q('#todaySummary').getBoundingClientRect();
          const chips = [...document.querySelectorAll('#todaySummary .sum-chip')].map(b => ({ id: b.id, t: b.textContent.trim(), w: Math.round(b.getBoundingClientRect().width), r: Math.round(b.getBoundingClientRect().right) }));
          const tc = q('#todoCard'), tcb = tc.getBoundingClientRect();
          const card = q('#schedBody .block-card.is-spotlight'), cr = card ? card.getBoundingClientRect() : null;
          const head = q('#appHeader').getBoundingClientRect(), tb = q('#tabbar').getBoundingClientRect();
          const want = head.height + (innerHeight - tb.height - head.height) / 2;
          const hdiffs = [...document.querySelectorAll('#schedBody .block-card')].map(c => { const h = c.querySelector('.drag-handle'); if (!h) return null; const cr = c.getBoundingClientRect(), hr = h.getBoundingClientRect(); return Math.round((((cr.left + cr.right) / 2) - ((hr.left + hr.right) / 2)) * 10) / 10; });
          const spotH = card ? card.querySelector('.drag-handle') : null;
          const sdiff = (card && spotH) ? Math.round((((cr.left + cr.right) / 2) - ((spotH.getBoundingClientRect().left + spotH.getBoundingClientRect().right) / 2)) * 10) / 10 : 99;
          return {
            sw: document.documentElement.scrollWidth, iw: innerWidth,
            sumH: Math.round(sr.height), sumTop: Math.round(sr.top), chips,
            todoOpen: tc.classList.contains('open'), todoBody: !!q('#todoBody'), todoVisibleTop: Math.round(tcb.top),
            caret: q('#todoCaret') ? q('#todoCaret').textContent.trim() : '',
            body: q('#todoToggle') ? q('#todoToggle').getAttribute('aria-expanded') : '',
            cards: document.querySelectorAll('#schedBody .block-card').length,
            spot: !!card, spotTitle: card ? card.querySelector('.card-title').textContent.trim() : '',
            diff: cr ? Math.round(Math.abs((cr.top + cr.height / 2) - want)) : -1,
            spotHandleDiff: sdiff, maxHandleDiff: Math.max.apply(null, hdiffs.filter(x => x != null)),
            jumpShow: q('#nowJump').classList.contains('show'),
            nowLine: q('#nowClock').textContent.trim(),
            tabbarW: Math.round(tb.width)
          };
        }""")
        R.ok('B.%s.01 %s×%s 가로 넘침 0 (sw==iw) · 헤더/요약 바 화면 안' % (tag, w, h), info['sw'] == info['iw'] and all(c['r'] <= w for c in info['chips']), info)
        R.ok('B.%s.02 요약 바 한 줄 36~40px · D-day 배지 + 달성률 칩 2개' % tag, 34 <= info['sumH'] <= 42 and [c['id'] for c in info['chips']] == ['sumDday', 'sumAchv'] and '달성률' in info['chips'][1]['t'], info['chips'])
        R.ok('B.%s.03 체크리스트 기본 항상 펼침 · ▾/▸ 버튼 · aria-expanded=true' % tag, info['todoOpen'] and info['todoBody'] and info['caret'] == '▾' and info['body'] == 'true', info)
        R.ok('B.%s.04 오늘 첫 진입: • 지금 스포트라이트 카드가 세로 정중앙(±20px) · 📍 지금으로 숨김' % tag, info['spot'] and abs(info['diff']) <= 20 and info['jumpShow'] is False, info)
        R.ok('B.%s.05 헤더 12/24시 표기 정상(24시 기본 HH:MM) · 카드 %d개' % (tag, info['cards']), re.match(r'^\d{2}:\d{2}$', info['nowLine']) is not None and info['cards'] > 0, info['nowLine'])
        R.ok('B.%s.07 슬림 드래그 핸들이 카드 전체 기준 정중앙(오차 ≤ 2px): 스포트라이트 %.1fpx · 전체 최대 %.1fpx' % (tag, info['spotHandleDiff'], info['maxHandleDiff']),
             abs(info['spotHandleDiff']) <= 2 and abs(info['maxHandleDiff']) <= 2, (info['spotHandleDiff'], info['maxHandleDiff']))
        if tag == '390':
            pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(250)
            pg.screenshot(path=str(SHOTS / 'v13-01-today-390.png'))
        else:
            pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(250)
            pg.screenshot(path=str(SHOTS / 'v13-04-today-320.png'))
        R.ok('B.%s.06 콘솔·페이지 오류 0' % tag, len(errs_clean(errs)) == 0, errs_clean(errs))
        ctx.close()


# ═════════════════════════ C. 캘린더 · 대기화면 · 12/24시 ═════════════════════════
def sec_c(pw, br):
    ctx, pg, errs = fresh(br)
    # 달성률 칩 → 공부 통계
    pg.click('#sumAchv'); pg.wait_for_timeout(380)
    R.ok('C.01 달성률 칩 탭 → 공부 통계 시트', pg.evaluate("document.querySelector('#modalRoot .sheet-title') && document.querySelector('#modalRoot .sheet-title').textContent.includes('공부 시간 통계')"))
    close_sheet(pg)
    # D-day 추가 → 요약 바 배지
    pg.evaluate("HB.openDdaySheet('')"); pg.wait_for_timeout(320)
    pg.fill('#ddayTitle', '수학 단원평가'); pg.fill('#ddayDate', '2027-01-05'); pg.click('#ddaySave'); pg.wait_for_timeout(380)
    close_sheet(pg); pg.wait_for_timeout(200)
    sd = pg.evaluate("({t: document.querySelector('#sumDday') ? document.querySelector('#sumDday').innerText.replace(/\\s+/g,' ').trim() : '', lab: document.querySelector('#sumDday .dd-label') ? document.querySelector('#sumDday .dd-label').textContent : '', h: Math.round(document.querySelector('#todaySummary').getBoundingClientRect().height)})")
    R.ok('C.02 요약 바 D-day 배지: D-12 수학 단원평가 · 탭하면 디데이 목록', '수학 단원평가' in sd['t'] and sd['lab'] == 'D-12' and sd['h'] <= 42, sd)
    pg.click('#sumDday'); pg.wait_for_timeout(350)
    R.ok('C.03 D-day 배지 탭 → 디데이 관리 시트', '디데이 관리' in pg.inner_text('#modalRoot .sheet-title'))
    close_sheet(pg)
    # 캘린더
    pg.click('#calOpenBtn'); pg.wait_for_timeout(380)
    cal = pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      return { title: q('#modalRoot .sheet-title') ? q('#modalRoot .sheet-title').textContent.trim() : '', cells: document.querySelectorAll('#modalRoot [data-gcaldate]').length,
        todaySel: !!q('#modalRoot .cal-cell.today.sel'), detail: q('#gcalDetail') ? q('#gcalDetail').innerText.replace(/\\s+/g, ' ').trim() : '',
        hasSetSel: !!q('#gcalSetSel'), todayBtn: !!q('#gcalToday'), tomBtn: !!q('#gcalTomorrow'), sw: document.documentElement.scrollWidth, iw: innerWidth };
    }""")
    R.ok('C.04 📅 헤더 버튼 → 캘린더 시트(12월 그리드 31일 · 오늘 선택 · 상세 · 오늘/내일 빠른 이동)',
         cal['title'] == '📅 캘린더' and cal['cells'] == 31 and cal['todaySel'] and '12월 24일' in cal['detail'] and cal['hasSetSel'] and cal['todayBtn'] and cal['tomBtn'] and cal['sw'] == cal['iw'], cal)
    # 12/28 선택 → 예약
    pg.click('#modalRoot [data-gcaldate="2026-12-28"]'); pg.wait_for_timeout(280)
    R.ok('C.05 날짜 선택 → 상세에 12월 28일 표시', '12월 28일' in pg.inner_text('#gcalDetail'))
    pg.select_option('#gcalSetSel', 'vacation'); pg.wait_for_timeout(320)
    dr = pg.evaluate("HB.getDateRules()")
    R.ok('C.06 캘린더에서 날짜 예약 저장(12/28 → vacation)', dr.get('2026-12-28') == 'vacation', dr)
    pg.click('#modalRoot [data-gcaldate="2026-12-28"]'); pg.wait_for_timeout(200)
    pg.click('#gcalClear'); pg.wait_for_timeout(280)
    R.ok('C.07 예약 해제 동작', '2026-12-28' not in pg.evaluate("HB.getDateRules()"))
    pg.click('#gcalToday'); pg.wait_for_timeout(250)
    pg.click('#gcalTomorrow'); pg.wait_for_timeout(250)
    R.ok('C.08 캘린더 빠른 이동(오늘/내일)', '12월 25일' in pg.inner_text('#gcalDetail'))
    close_sheet(pg)

    # 🖥️ 대기화면 오픈 → 닫기 복귀 (오늘에서)
    pg.click('#standOpenBtn'); pg.wait_for_timeout(480)
    st1 = pg.evaluate("({tab: HB.S.tab, black: document.body.classList.contains('stand-black'), vis: !document.querySelector('#panel-stand').hidden, close: !!document.querySelector('#standCloseBtn'), closeTxt: document.querySelector('#standCloseBtn') ? document.querySelector('#standCloseBtn').textContent.trim() : '', activeTab: document.querySelector('#tabbarInner .tab-btn.active') ? document.querySelector('#tabbarInner .tab-btn.active').dataset.tab : ''})")
    R.ok('C.09 🖥️ 대기화면 버튼 → 저전력 검정 대기화면 즉시 오픈 · 닫기 버튼 · 탭바 활성 없음', st1['tab'] == 'stand' and st1['black'] and st1['vis'] and st1['close'] and '닫기' in st1['closeTxt'] and st1['activeTab'] == '', st1)
    pg.screenshot(path=str(SHOTS / 'v13-09-stand.png'))
    pg.click('#standCloseBtn'); pg.wait_for_timeout(420)
    st2 = pg.evaluate("({tab: HB.S.tab, black: document.body.classList.contains('stand-black'), vis: !document.querySelector('#panel-schedule').hidden, active: document.querySelector('#tabbarInner .tab-btn.active') ? document.querySelector('#tabbarInner .tab-btn.active').dataset.tab : ''})")
    R.ok('C.10 ✕ 닫기 → 오늘 탭 복귀 · stand-black 해제', st2['tab'] == 'schedule' and not st2['black'] and st2['vis'] and st2['active'] == 'schedule', st2)
    # 타이머 탭에서 대기화면 열고 닫기 → 타이머로 복귀
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
    pg.click('#standOpenBtn'); pg.wait_for_timeout(420)
    pg.click('#standCloseBtn'); pg.wait_for_timeout(380)
    R.ok('C.11 타이머 → 대기화면 → 닫기 → 타이머로 복귀', pg.evaluate('HB.S.tab') == 'timer')
    # 대기화면 12/24시 토글 → 헤더 시계 연동
    pg.click('#standOpenBtn'); pg.wait_for_timeout(400)
    pg.click('#standTimeFmtBtn'); pg.wait_for_timeout(350)
    t12 = pg.evaluate("({fmt: HB.UI.timeFmt, clock: document.querySelector('#nowClock').textContent.trim(), cls: document.querySelector('#nowClock').className, stand: document.querySelector('#standClock').innerText.replace(/\\s+/g,' ').trim()})")
    R.ok('C.12 대기화면 12/24시 토글 → 헤더 시계도 오전·오후 12시간 형식 연동', t12['fmt'] == '12' and ('오전' in t12['clock'] or '오후' in t12['clock']) and 'fmt12' in t12['cls'], t12)
    pg.click('#standTimeFmtBtn'); pg.wait_for_timeout(300)
    pg.click('#standCloseBtn'); pg.wait_for_timeout(350)
    # 뒤로가기: 대기화면에서 뒤로 → 오늘
    pg.click('#standOpenBtn'); pg.wait_for_timeout(380)
    pg.go_back(); pg.wait_for_timeout(420)
    R.ok('C.13 대기화면에서 폰 뒤로가기 → 오늘 탭', pg.evaluate('HB.S.tab') == 'schedule')
    R.ok('C.14 C 구간 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


# ═════════════════════════ D. 체크리스트 핵심 ═════════════════════════
def sec_d(pw, br):
    ctx, pg, errs = fresh(br, 390, 844)
    # 1) 정렬: 기한 없음 4개를 섞어 넣고 A→C→B→D 순서 확인
    add_todo(pg, '여유 일 D', 'D', 'none')
    add_todo(pg, '중요 여유 B', 'B', 'none')
    add_todo(pg, '급하고 중요한 A', 'A', 'none')
    add_todo(pg, '급하고 덜 중요한 C', 'C', 'none')
    rows = todo_rows(pg)
    R.ok('D.01 4단계 우선순위 정렬: A(급·중요) → C(급·덜중요) → B(중요·여유) → D(여유)',
         [r['text'] for r in rows if r['status'] == 'todo'] == ['급하고 중요한 A', '급하고 덜 중요한 C', '중요 여유 B', '여유 일 D'] and [r['pri'] for r in rows] == ['A', 'C', 'B', 'D'], [(r['text'], r['pri']) for r in rows])
    R.ok('D.02 같은 등급 안 실행 순번 배지 A1 · C1 · B1 · D1', [r['rank'] for r in rows] == ['A1', 'C1', 'B1', 'D1'], [r['rank'] for r in rows])
    R.ok('D.03 맨 위 오늘 꼭! Big 3: 최대 3개 강조 · 나머지 구분선',
         [r['big3'] for r in rows] == [True, True, True, False] and pg.evaluate("document.querySelector('#todoList .big3-sep') && document.querySelector('#todoList .big3-sep').textContent.includes('Big 3')") and pg.evaluate("document.querySelector('#todoList .rest-sep') !== null"))
    # 2) 오늘 18:00까지 (시간 선택기)
    add_todo(pg, '수학 문제집 2장', 'B', 'today', time_hm='18:00')
    rows = todo_rows(pg)
    top = rows[0]
    R.ok('D.04 오늘 18:00까지: 오늘 마감(시각 18:00)이 최상단 · "오늘 18:00까지" 진한 배지', top['text'] == '수학 문제집 2장' and top['badge'] == '오늘 18:00까지' and 'today' in top['badgeCls'] and top['todayOpen'] and top['rank'] == 'B1', top)
    bg = pg.evaluate("getComputedStyle(document.querySelector('#todoList .todo-item .todo-due.today')).backgroundColor")
    R.ok('D.05 오늘까지 배지 = 진한 코랄(브랜드) 배경 · 왼쪽 강조 막대', bg.replace(' ', '') in ('rgb(235,101,52)', 'rgb(255,138,88)'), bg)
    # 3) 오늘 안 시간순: 09:00(E) → 18:00 → 무시간
    add_todo(pg, '아침에 끝낼 일', 'D', 'today', time_hm='09:00')
    rows = todo_rows(pg)
    R.ok('D.06 오늘 마감은 시각 빠른 순(09:00 → 18:00 → 무시간) 뒤에 우선순위',
         [r['text'] for r in rows[:3]] == ['아침에 끝낼 일', '수학 문제집 2장', '급하고 중요한 A'], [r['text'] for r in rows[:5]])
    # 4) 마감 지남 (현재 10:00, 09:00 지남)
    od = rows[0]
    R.ok('D.07 지난 시각은 빨간 "마감 지남" 표시', od['overdue'] and 'is-overdue' in od['cls'] and pg.evaluate("document.querySelector('#todoList .todo-overdue').textContent.includes('마감 지남')"), od)
    odbg = pg.evaluate("getComputedStyle(document.querySelector('#todoList .todo-overdue')).backgroundColor")
    R.ok('D.08 마감 지남 배지 빨강(danger)', odbg.replace(' ', '') in ('rgb(210,69,58)', 'rgb(255,128,116)', 'rgb(182,53,44)'), odbg)

    # 5) 비오늘 기한: 내일 / 12/28까지 / 이번 주까지 / 이번 달까지 / 다음 달까지 — 시간 없이
    add_todo(pg, '내일 할 일', 'B', 'tomorrow')
    add_todo(pg, '날짜 지정 일', 'C', 'date', date_str='2026-12-28')
    add_todo(pg, '이번 주 일', 'B', 'week')
    add_todo(pg, '이번 달 일', 'D', 'month')
    add_todo(pg, '다음 달 일', 'D', 'nextmonth')
    rows = todo_rows(pg)
    by = {r['text']: r for r in rows}
    R.ok('D.09 비오늘 기한 표시: 내일 · 12/28까지 · 이번 주까지 · 이번 달까지 · 다음 달까지',
         by['내일 할 일']['badge'] == '내일' and by['날짜 지정 일']['badge'] == '12/28까지' and by['이번 주 일']['badge'] == '이번 주까지' and by['이번 달 일']['badge'] == '이번 달까지' and by['다음 달 일']['badge'] == '다음 달까지',
         {k: by[k]['badge'] for k in ['내일 할 일', '날짜 지정 일', '이번 주 일', '이번 달 일', '다음 달 일']})
    non_today_items = pg.evaluate("""() => [...document.querySelectorAll('#todoList .todo-item')].filter(li => ['tomorrow','date','week','month','nextmonth'].includes(li.dataset.due)).map(li => li.innerText.replace(/\\s+/g,' '))""")
    R.ok('D.10 오늘이 아닌 기한은 시각 없음(시간 표기 0) · 오늘 클래스 없음',
         all(re.search(r'\d{1,2}:\d{2}', t) is None for t in non_today_items) and all('오늘' not in t for t in non_today_items) and pg.evaluate("[...document.querySelectorAll('#todoList .todo-item')].filter(li => li.dataset.due !== 'today').every(li => !li.querySelector('.todo-due.today'))"), non_today_items)
    idx_of = {r['text']: i for i, r in enumerate(rows)}
    open_due = [r for r in rows if r['status'] == 'todo']
    first_non_today = next((i for i, r in enumerate(open_due) if not r['todayOpen']), len(open_due))
    non_today = [r['text'] for r in open_due[first_non_today:]]
    R.ok('D.11 오늘 마감이 모두 위 — 오늘 외는 우선순위 순 + 같은 등급 안 기한 가까운 순',
         all(r['todayOpen'] for r in open_due[:first_non_today]) and all(not r['todayOpen'] for r in open_due[first_non_today:])
         and non_today == ['급하고 중요한 A', '날짜 지정 일', '급하고 덜 중요한 C', '내일 할 일', '이번 주 일', '중요 여유 B', '이번 달 일', '다음 달 일', '여유 일 D'],
         [(r['text'], r['pri'], r['due']) for r in open_due])
    # 6) 시간 선택기 UI 확인(#hbTimePicker 재사용)
    pg.select_option('#todoDueSel', 'today'); pg.wait_for_timeout(120)
    time_before = pg.inner_text('#todoTimeBtn').strip()
    pg.click('#todoTimeBtn'); pg.wait_for_timeout(360)
    tp = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .sheet'); return { ok: !!s && s.classList.contains('time-sheet'), kicker: s ? (s.querySelector('.tp-kicker') ? s.querySelector('.tp-kicker').textContent : '') : '', hours: s ? s.querySelectorAll('.tp-h').length : 0, mins: s ? s.querySelectorAll('.tp-m').length : 0, apH: s ? Math.round(s.querySelector('.tp-ap').getBoundingClientRect().height) : 0 }; }""")
    R.ok('D.12 오늘 완료 시각 선택 = v12 #hbTimePicker(시간 선택기) 재사용 · 12시·12분·오전/오후 48px+', tp['ok'] and '완료 시각' in tp['kicker'] and tp['hours'] == 12 and tp['mins'] == 12 and tp['apH'] >= 48, tp)
    pg.click('#tpCancel'); pg.wait_for_timeout(280)
    R.ok('D.13 시간 선택기 취소 → 원래 값 유지 · 시트 닫힘', pg.evaluate("!document.querySelector('#modalRoot').classList.contains('open') && !!document.querySelector('#todoTimeBtn')") and pg.inner_text('#todoTimeBtn').strip() == time_before, (time_before, pg.inner_text('#todoTimeBtn').strip()))
    # 7) 편집 시트 → 우선순위/기한 변경
    pg.click('#todoList .todo-item[data-pri="D"][data-due="none"] .todo-main'); pg.wait_for_timeout(360)
    sheet = pg.evaluate("({title: document.querySelector('#modalRoot .sheet-title') ? document.querySelector('#modalRoot .sheet-title').textContent.trim() : '', pri: document.querySelectorAll('#todoEditPri button').length, due: document.querySelectorAll('#todoEditDue button').length, timeBtn: !!document.querySelector('#todoEditTimeBtn'), dateIn: !!document.querySelector('#todoEditDate'), val: document.querySelector('#todoEditText') ? document.querySelector('#todoEditText').value : ''})")
    R.ok('D.14 항목 탭 → 할 일 편집 시트(우선순위 4 · 기한 7종 · 오늘일 때 시각 버튼)', '할 일 편집' in sheet['title'] and sheet['pri'] == 4 and sheet['due'] == 7 and sheet['timeBtn'] is False and sheet['val'] == '여유 일 D', sheet)
    pg.click('#todoEditPri button[data-tepri="A"]'); pg.wait_for_timeout(200)
    pg.click('#todoEditDue button[data-tedue="today"]'); pg.wait_for_timeout(250)
    pg.click('#todoEditTimeBtn'); pg.wait_for_timeout(300)
    pg.click('#tpDirectToggle'); pg.wait_for_timeout(100); pg.fill('#tpDirectInput', '17:30'); pg.click('#tpDirectApply'); pg.wait_for_timeout(100); pg.click('#tpSet'); pg.wait_for_timeout(320)
    pg.click('#todoEditSave'); pg.wait_for_timeout(350)
    by = {r['text']: r for r in todo_rows(pg)}
    R.ok('D.15 편집 저장: D·기한없음 → A·오늘 17:30까지 · 시트 닫힘', by['여유 일 D']['pri'] == 'A' and by['여유 일 D']['badge'] == '오늘 17:30까지' and pg.evaluate("!document.querySelector('#modalRoot').classList.contains('open')"), by['여유 일 D'])
    # 에러 0
    R.ok('D.16 D 구간 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(250)
    pg.screenshot(path=str(SHOTS / 'v13-05-checklist-390.png'), full_page=False)

    # v13-02-checklist-modal.png: 편집 시트가 보이도록 다시 연다
    pg.evaluate("window.scrollTo(0,0)")
    pg.click('#todoList .todo-item .todo-main'); pg.wait_for_timeout(380)
    pg.screenshot(path=str(SHOTS / 'v13-02-checklist-modal.png'))
    close_sheet(pg)
    ctx.close()


# ═════════════════════════ E. 접기 저장 · 하위 호환 ═════════════════════════
def sec_e(pw, br):
    ctx, pg, errs = fresh(br)
    pg.click('#todoToggle'); pg.wait_for_timeout(280)
    c1 = pg.evaluate("({body: !!document.querySelector('#todoBody'), exp: document.querySelector('#todoToggle').getAttribute('aria-expanded'), caret: document.querySelector('#todoCaret').textContent.trim(), pref: localStorage.getItem('hb:todosOpen:v1')})")
    R.ok('E.01 ▾/▸ 접기: 본문 숨김 · ▸ · aria-expanded=false · localStorage "0"', (not c1['body']) and c1['exp'] == 'false' and c1['caret'] == '▸' and c1['pref'] == '"0"' or c1['pref'] == '0', c1)
    pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=15000); pg.wait_for_timeout(450)
    c2 = pg.evaluate("({body: !!document.querySelector('#todoBody'), caret: document.querySelector('#todoCaret').textContent.trim(), exp: document.querySelector('#todoToggle').getAttribute('aria-expanded')})")
    R.ok('E.02 새로고침 후에도 접힘 유지', (not c2['body']) and c2['caret'] == '▸' and c2['exp'] == 'false', c2)
    pg.click('#todoToggle'); pg.wait_for_timeout(280)
    pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=15000); pg.wait_for_timeout(450)
    c3 = pg.evaluate("({body: !!document.querySelector('#todoBody'), caret: document.querySelector('#todoCaret').textContent.trim(), pref: localStorage.getItem('hb:todosOpen:v1')})")
    R.ok('E.03 펼침 저장 → 새로고침 후 기본 펼침 유지', c3['body'] and c3['caret'] == '▾' and (c3['pref'] == '"1"' or c3['pref'] == '1'), c3)
    ctx.close()

    # 기존 {text, done} 하위 호환 + 어제 남은 할 일 가져오기
    seed = """
    try {
      if (location.pathname.indexOf('/happystudy/haru-block') === 0) {
        if (!localStorage.getItem('hb:todos:v1:2026-12-24')) {
          localStorage.setItem('hb:todos:v1:2026-12-24', JSON.stringify([
            { id: 'leg1', text: '옛날 할 일', done: false, at: 1 },
            { id: 'leg2', text: '옛날 완료', done: true, at: 2 }
          ]));
          localStorage.setItem('hb:todos:v1:2026-12-23', JSON.stringify([
            { id: 'y1', text: '어제 남은 일', done: false, at: 1 }
          ]));
        }
      }
    } catch (e) {}
    """
    ctx, pg, errs = fresh(br, init_script=NOAUDIO + '\n' + seed)
    rows = todo_rows(pg)
    by = {r['text']: r for r in rows}
    R.ok('E.04 기존 hb:todos {id,text,done} 항목 자동 읽기(미완료 ○ · 완료 ✓)',
         len(rows) == 2 and by['옛날 할 일']['status'] == 'todo' and by['옛날 할 일']['sym'] == '○' and by['옛날 완료']['status'] == 'done' and by['옛날 완료']['sym'] == '✓', rows)
    R.ok('E.05 어제 남은 할 일 배너(1개) · 가져오기 동작', pg.evaluate("!!document.querySelector('#todoCarryBtn') && document.querySelector('#todoCarryBtn').textContent.includes('1개')"))
    pg.click('#todoCarryBtn'); pg.wait_for_timeout(320)
    rows2 = todo_rows(pg)
    R.ok('E.06 가져온 항목이 오늘 목록에 추가(어제 목록 정리)', any(r['text'] == '어제 남은 일' for r in rows2) and pg.evaluate("(HB.getTodos('2026-12-23') || []).every(t => t.status !== 'todo')"), [r['text'] for r in rows2])
    pg.click('#todoList .todo-item[data-todo="leg1"] .todo-status'); pg.wait_for_timeout(280)
    r0 = [r for r in todo_rows(pg) if r['id'] == 'leg1'][0]
    R.ok('E.07 옛 항목 상태 순환(○ → ✓ 완료) 정상', r0['status'] == 'done' and r0['sym'] == '✓', r0)
    ctx.close()

    # 320×568에서 체크리스트 항목 포함 가로 넘침 0
    ctx, pg, errs = fresh(br, 320, 568)
    add_todo(pg, '오늘 꼭 수학 문제집 2장 풀기', 'A', 'today', time_hm='18:00')
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(250)
    ov = pg.evaluate("({sw: document.documentElement.scrollWidth, iw: innerWidth, bad: [...document.querySelectorAll('#panel-schedule *')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > innerWidth + 1; }).map(e => e.className || e.id).slice(0, 5)})")
    R.ok('E.08 320×568 체크리스트 항목 포함 가로 넘침 0', ov['sw'] == 320 and ov['bad'] == [], ov)
    pg.screenshot(path=str(SHOTS / 'v13-04-today-320.png'))
    ctx.close()


# ═════════════════════════ F. 상태 순환 · 이월 · 밤 1분 정리 ═════════════════════════
def sec_f(pw, br):
    ctx, pg, errs = fresh(br)
    add_todo(pg, '상태 순환 테스트', 'B', 'none')
    syms = [todo_rows(pg)[0]['sym']]
    for i in range(4):
        pg.click('#todoList .todo-item .todo-status'); pg.wait_for_timeout(260)
        rows = todo_rows(pg)
        cur = [r for r in rows if r['text'] == '상태 순환 테스트'][0]
        syms.append(cur['sym'])
    R.ok('F.01 프랭클린 상태 기호 순환: ○ → ✓ → → → ✕ → ○', syms == ['○', '✓', '→', '✕', '○'], syms)
    stored = pg.evaluate("JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-24'))")
    R.ok('F.02 저장 모델: status·priority·dueType·done 불리언 동기화', stored and stored[0]['status'] == 'todo' and stored[0]['done'] is False and stored[0]['priority'] == 'B' and stored[0]['dueType'] == 'none', stored)
    # 이월 시 내일 목록에 사본
    pg.click('#todoList .todo-item .todo-status'); pg.wait_for_timeout(240)  # ✓
    pg.click('#todoList .todo-item .todo-status'); pg.wait_for_timeout(260)  # →
    tmr = pg.evaluate("JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-25') || '[]')")
    cur = todo_rows(pg)[0]
    R.ok('F.03 → 내일로 이월: 오늘 항목 st-deferred · 내일 목록에 사본(status todo · dueType today)',
         cur['status'] == 'deferred' and cur['sym'] == '→' and len(tmr) == 1 and tmr[0]['text'] == '상태 순환 테스트' and tmr[0]['status'] == 'todo' and tmr[0]['dueType'] == 'today' and tmr[0]['carriedFrom'] == cur['id'], (cur, tmr))
    # 완료/이월은 아래로
    add_todo(pg, '새 오늘 할 일', 'D', 'none')
    rows = todo_rows(pg)
    R.ok('F.04 완료·이월·취소 항목은 미완료 아래로 정렬', rows[0]['text'] == '새 오늘 할 일' and rows[-1]['text'] == '상태 순환 테스트', [(r['text'], r['status']) for r in rows])
    ctx.close()

    # 밤 1분 정리
    ctx, pg, errs = fresh(br)
    add_todo(pg, 'A 오늘 몰아치기', 'A', 'today', time_hm='18:00')   # A + 오늘
    add_todo(pg, 'C 오늘 급한 것', 'C', 'today')                     # 오늘
    add_todo(pg, 'B 여유 숙제', 'B', 'none')                          # 대상 아님
    pg.click('#todoNightBtn'); pg.wait_for_timeout(380)
    nr = pg.evaluate("({title: document.querySelector('#modalRoot .sheet-title') ? document.querySelector('#modalRoot .sheet-title').textContent.trim() : '', items: document.querySelectorAll('#nightList .night-item').length, memo: !!document.querySelector('#nightMemo'), btn: document.querySelector('#nightDoBtn') ? document.querySelector('#nightDoBtn').textContent.trim() : ''})")
    R.ok('F.05 🌙 밤 1분 정리 시트: 안 끝난 A·오늘 항목 미리보기 2개 · 한 줄 회고 입력 · 버튼', '밤 1분 정리' in nr['title'] and nr['items'] == 2 and nr['memo'] and '2' in nr['btn'], nr)
    pg.screenshot(path=str(SHOTS / 'v13-06-night-review.png'))
    pg.fill('#nightMemo', '수학 2장 끝냄 · 내일 아침 시작!')
    pg.click('#nightDoBtn'); pg.wait_for_timeout(420)
    rows = todo_rows(pg)
    by = {r['text']: r for r in rows}
    tmr = pg.evaluate("JSON.parse(localStorage.getItem('hb:todos:v1:2026-12-25') || '[]')")
    rev = pg.evaluate("HB.getReview('2026-12-24')")
    R.ok('F.06 밤 정리 실행: A·오늘 2개 → 내일로 · B는 그대로 · 미완료 맨 위',
         by['A 오늘 몰아치기']['status'] == 'deferred' and by['C 오늘 급한 것']['status'] == 'deferred' and by['B 여유 숙제']['status'] == 'todo' and rows[0]['text'] == 'B 여유 숙제' and len(tmr) == 2, [(r['text'], r['status']) for r in rows])
    R.ok('F.07 한 줄 회고 저장(hb:review:v1:2026-12-24) · moved=2', rev and rev['memo'] == '수학 2장 끝냄 · 내일 아침 시작!' and rev['moved'] == 2, rev)
    pg.click('#sumAchv'); pg.wait_for_timeout(380)
    sec = pg.inner_text('#statsReviewSec')
    R.ok('F.08 공부 통계 시트에 🌙 밤 정리 회고 표시', '밤 정리 회고' in sec and '수학 2장 끝냄' in sec and '2개 내일로' in sec, sec[:120])
    close_sheet(pg)
    R.ok('F.09 F 구간 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


# ═════════════════════════ G. 편집 탭 ═════════════════════════
def sec_g(pw, br):
    ctx, pg, errs = fresh(br)
    pg.click('#tabbarInner [data-tab="edit"]'); pg.wait_for_timeout(420)
    ed = pg.evaluate("""() => ({ tab: HB.S.tab, segs: [...document.querySelectorAll('#editSeg [data-eseg]')].map(b => b.textContent.trim()),
      tiles: [...document.querySelectorAll('#editGrid [data-edit-act]')].map(b => b.dataset.editAct),
      titles: [...document.querySelectorAll('#editGrid .edit-tile b')].map(b => b.textContent.trim()),
      setChips: document.querySelectorAll('#modeRow .mode-btn').length, ruleChip: !!document.querySelector('#ruleChip'), lock: !!document.querySelector('#editLockChip'),
      sw: document.documentElement.scrollWidth, iw: innerWidth })""")
    need_tiles = ['bar', 'sets', 'goals', 'ddays', 'cats', 'stats', 'preset', 'add', 'tighten', 'undo', 'backup', 'night', 'menu']
    R.ok('G.01 편집 탭: 세그먼트(시간표 막대|세팅 메뉴) · 카드형 타일 13종 · 세트 칩 · 보호자 잠금 · 넘침 0',
         ed['tab'] == 'edit' and len(ed['segs']) == 2 and '시간표 막대' in ed['segs'][0] and '세팅 메뉴' in ed['segs'][1] and ed['tiles'] == need_tiles and ed['setChips'] >= 2 and ed['ruleChip'] and ed['lock'] and ed['sw'] == ed['iw'], ed)
    R.ok('G.02 편집 타일 제목: 시간표 막대·세트·목표·디데이·과목·통계·추천·블록 추가·빈틈·되돌리기·백업·밤 정리·정리',
         all(k in ''.join(ed['titles']) for k in ['시간표 막대', '세트 관리', '목표 계산기', '디데이', '과목', '공부 통계', '추천 일과', '블록 추가', '빈틈 없이', '되돌리기', '백업', '밤 1분 정리', '정리 메뉴']), ed['titles'])
    pg.screenshot(path=str(SHOTS / 'v13-03-edit-tab-390.png'))

    # 각 타일 → 시트 열림 확인
    expect = [('sets', '세트'), ('goals', '목표'), ('ddays', '디데이 관리'), ('cats', '과목'), ('stats', '공부 시간 통계'), ('preset', '추천 일과'), ('backup', '백업 내보내기'), ('menu', '⋯ 정리'), ('night', '밤 1분 정리')]
    res = []
    for act, kw in expect:
        pg.click('#editGrid [data-edit-act="%s"]' % act); pg.wait_for_timeout(380)
        t = pg.evaluate("document.querySelector('#modalRoot .sheet-title') ? document.querySelector('#modalRoot .sheet-title').textContent.trim() : ''")
        res.append((act, kw in t, t))
        close_sheet(pg); pg.wait_for_timeout(120)
    R.ok('G.03 세팅 메뉴 타일 → 세트/목표/디데이/과목/통계/추천/백업/정리/밤정리 시트 정상 오픈', all(x[1] for x in res), res)
    # 되돌리기 비활성(초기)
    R.ok('G.04 초기 되돌리기 타일 비활성(되돌릴 내용 없음)', pg.evaluate("document.querySelector('#editGrid [data-edit-act=\"undo\"]').disabled") is True)
    # 시간표 막대 뷰
    pg.click('#editSeg [data-eseg="bar"]'); pg.wait_for_timeout(520)
    bar = pg.evaluate("""() => ({ tl: !!document.querySelector('#tl'), blocks: document.querySelectorAll('#editBarBody .tl-block').length, sched: HB.getSched().length,
      tools: ['addBtn','undoBtn','presetBtn','tightenBtn','menuBtn','rippleToggle'].every(id => !!document.getElementById(id)),
      top: Math.round(document.querySelector('#editSeg').getBoundingClientRect().top), scrollY: Math.round(scrollY),
      handles: document.querySelectorAll('#editBarBody .tl-top-handle').length === document.querySelectorAll('#editBarBody .tl-block').length && document.querySelectorAll('#editBarBody .len-handle').length > 0 && document.querySelectorAll('#editBarBody .tl-move-handle').length > 0 })""")
    R.ok('G.05 시간표 막대 뷰: 막대 블록=일정 수 · 도구 6종 · 손잡이(시작/길이/이동) · 진입 시 도구가 보이도록 스크롤 유지', bar['tl'] and bar['blocks'] == bar['sched'] and bar['tools'] and bar['handles'] and bar['scrollY'] == 0, bar)
    pg.screenshot(path=str(SHOTS / 'v13-08-edit-bar.png'))
    # 빈틈 없이 당기기 동작(블록 2개 사이 빈틈 만들고 실행 → 되돌리기 활성)
    pg.evaluate("""() => { const s = HB.getSched(); if (s.length > 2) { s[1].start = s[0].start + s[0].dur + 20; HB.saveSched(HB.S.mode, s); HB.switchTab('edit'); } }""")
    pg.wait_for_timeout(450)
    pg.click('#editSeg [data-eseg="bar"]'); pg.wait_for_timeout(450)
    pg.click('#tightenBtn'); pg.wait_for_timeout(480)
    tight = pg.evaluate("({undoDisabled: document.querySelector('#undoBtn').disabled, toast: document.querySelector('#toastMsg').textContent})")
    R.ok('G.06 빈틈 없이 당기기 → 실행 · 되돌리기 활성 · 토스트', tight['undoDisabled'] is False and '빈틈 없이' in tight['toast'], tight)
    pg.click('#undoBtn'); pg.wait_for_timeout(450)
    R.ok('G.07 되돌리기 → 원래 빈틈 복원', '되돌렸어요' in pg.inner_text('#toastMsg') and pg.evaluate("document.querySelector('#editGrid') === null && document.querySelector('#tl') !== null"))
    # 블록 추가 시트
    pg.click('#addBtn'); pg.wait_for_timeout(400)
    R.ok('G.08 ＋ 블록 추가 → 블록 편집 시트 열림(시간 선택 버튼 포함 · input type=time 0)', pg.evaluate("!!document.querySelector('#modalRoot .sheet') && document.querySelector('#modalRoot .sheet').innerText.includes('블록') && document.querySelectorAll('#modalRoot input[type=time]').length === 0"))
    close_sheet(pg)
    # 편집 탭에서 블록 수정 저장 → 편집 탭이 그대로 갱신되는지 (추천 일과 불러오기 → 되돌리기)
    pg.click('#presetBtn'); pg.wait_for_timeout(350)
    pg.click('#modalRoot .preset-card'); pg.wait_for_timeout(520)
    R.ok('G.09 추천 일과 불러오기 → 편집 탭 유지 · 되돌리기 가능', pg.evaluate("HB.S.tab") == 'edit' and pg.evaluate("!document.querySelector('#undoBtn').disabled") and pg.evaluate("document.querySelector('#modalRoot').classList.contains('open')") is False)
    pg.click('#undoBtn'); pg.wait_for_timeout(420)
    # 보호자 잠금 칩 → 곱셈 게이트
    pg.click('#editLockChip'); pg.wait_for_timeout(350)
    R.ok('G.10 편집 탭 보호자 잠금 칩 → 곱셈 확인 게이트', pg.evaluate("!!document.querySelector('#modalRoot .gate-box') && document.querySelector('#modalRoot .sheet-title').textContent.includes('보호자 확인')"))
    pg.click('#gateCancel'); pg.wait_for_timeout(250)
    # 뒤로가기 → 오늘
    pg.go_back(); pg.wait_for_timeout(400)
    R.ok('G.11 편집 탭에서 폰 뒤로가기 → 오늘 탭', pg.evaluate("HB.S.tab") == 'schedule' and pg.evaluate("!document.querySelector('#panel-schedule').hidden"))
    R.ok('G.12 G 구간 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


# ═════════════════════════ H. 핵심 회귀 (v12/v11) ═════════════════════════
def sec_h(pw, br):
    ctx, pg, errs = fresh(br)
    # v12 시간선택기: 블록 편집 시트의 시작 시간 버튼 → hbTimePicker
    pg.click('#tabbarInner [data-tab="edit"]'); pg.wait_for_timeout(380)
    pg.click('#editGrid [data-edit-act="add"]'); pg.wait_for_timeout(420)
    R.ok('H.01 v12 회귀: 블록 편집 시트에 .time-btn · input[type=time] 0', pg.evaluate("document.querySelectorAll('#modalRoot .time-btn').length > 0 && document.querySelectorAll('#modalRoot input[type=time]').length === 0"))
    pg.click('#modalRoot .time-btn'); pg.wait_for_timeout(350)
    tp = pg.evaluate("({sheet: !!document.querySelector('#modalRoot .sheet.time-sheet'), grid: document.querySelectorAll('#tpHours .tp-h').length, mins: document.querySelectorAll('#tpMins .tp-m').length, set: !!document.querySelector('#tpSet')})")
    R.ok('H.02 v12 회귀: #hbTimePicker 열림(시 12 · 분 12 · 설정) · 기본 kicker "시작 시간"', tp['sheet'] and tp['grid'] == 12 and tp['mins'] == 12 and tp['set'] and '시작 시간' in pg.inner_text('#modalRoot .tp-kicker'), tp)
    pg.click('#tpCancel'); pg.wait_for_timeout(250)
    close_sheet(pg)

    # 슬림 그립 (v12)
    pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(420)
    grip = pg.evaluate("""() => { const g = document.querySelector('#schedBody .block-card:not(.is-spotlight) .drag-handle'); if (!g) return null; const r = g.getBoundingClientRect(); const bar = g.querySelector('.grip-bar'); return { w: Math.round(r.width), h: Math.round(r.height), barW: bar ? bar.offsetWidth : 0, barH: bar ? bar.offsetHeight : 0, text: g.textContent.trim(), aria: g.getAttribute('aria-label') }; }""")
    R.ok('H.03 v12 회귀: 슬림 드래그 핸들(글자 없음 · 40×4 막대 · aria-label 순서 이동)', grip and grip['text'] == '' and grip['barW'] == 40 and grip['barH'] == 4 and grip['aria'] == '순서 이동' and 16 <= grip['h'] <= 34 and 60 <= grip['w'] <= 95, grip)

    # v12 타이머 토글
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(420)
    t1 = pg.evaluate("({segs: [...document.querySelectorAll('.tm-seg')].map(b => b.textContent.trim()), active: document.querySelector('.tm-seg.active') ? document.querySelector('.tm-seg.active').dataset.tmode : '', start: !!document.querySelector('#timerStart'), plus: !!document.querySelector('#timerPlus'), reset: !!document.querySelector('#timerReset')})")
    pg.click('.tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(300)
    t2 = pg.evaluate("({active: document.querySelector('.tm-seg.active').dataset.tmode, badge: !document.querySelector('#timerBadge').hidden})")
    pg.click('.tm-seg[data-tmode="real"]'); pg.wait_for_timeout(300)
    t3 = pg.evaluate("document.querySelector('.tm-seg.active').dataset.tmode")
    R.ok('H.04 v12 회귀: 타이머 [원래 시간 | 내 타이머] 토글 그대로 · 시작/+5분/리셋', t1['segs'] == ['원래 시간', '내 타이머'] and t1['active'] == 'real' and t1['start'] and t1['plus'] and t1['reset'] and t2['active'] == 'manual' and t2['badge'] and t3 == 'real', (t1, t2, t3))

    # v11 52종 말투 팩
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(450)
    nag = pg.evaluate("({link: document.querySelector('#nagAlarmLink') ? document.querySelector('#nagAlarmLink').hidden : null, pack: !!document.querySelector('#nagPackOpen'), tones: document.querySelectorAll('.tone-card').length, rec: !!document.querySelector('#nagRecNow')})")
    R.ok('H.05 v11 회귀: 잔소리 탭 4말투 · 부모 녹음 · 52종 팩 버튼 · 앱 알람 링크(웹 숨김)', nag['pack'] and nag['tones'] == 4 and nag['rec'] and nag['link'] is True, nag)
    pg.click('#nagPackOpen'); pg.wait_for_timeout(480)
    packs = pg.evaluate("({title: document.querySelector('#modalRoot .sheet-title') ? document.querySelector('#modalRoot .sheet-title').textContent.trim() : '', cards: document.querySelectorAll('#vpList .vp-card').length, groups: document.querySelectorAll('#vpTabs .vp-tab').length})")
    R.ok('H.06 v11 회귀: 52종 말투 팩 시트(52개 카드 · 카테고리 탭)', '52종 말투 팩' in packs['title'] and packs['cards'] == 52 and packs['groups'] >= 5, packs)
    close_sheet(pg)

    # v12 백업
    pg.click('#tabbarInner [data-tab="edit"]'); pg.wait_for_timeout(380)
    pg.click('#editGrid [data-edit-act="backup"]'); pg.wait_for_timeout(380)
    bk = pg.evaluate("({copy: !!document.querySelector('#bkCopy'), dl: !!document.querySelector('#bkDownload'), paste: !!document.querySelector('#bkPaste'), imp: !!document.querySelector('#bkImportBtn'), obj: (function(){ try { const o = HB.buildBackup(); return { app: o.app, v: o.version, keys: Object.keys(o.data).length, parse: HB.parseBackupText(JSON.stringify(o)).ok }; } catch (e) { return { err: String(e) }; } })()})")
    R.ok('H.07 v12 회귀: 백업 시트(복사·파일 저장·붙여넣기 불러오기) · hb:* 백업 생성/파싱', bk['copy'] and bk['dl'] and bk['paste'] and bk['imp'] and bk['obj']['app'] == 'jansori-scheduler' and bk['obj']['v'] == 2 and bk['obj']['keys'] >= 2 and bk['obj']['parse'], bk)
    close_sheet(pg)
    # native-alarm 웹 숨김 (v12)
    nat = pg.evaluate("({h: document.querySelector('#hbNativeAlarmBtn').hidden, d: getComputedStyle(document.querySelector('#hbNativeAlarmBtn')).display, entries: [...document.querySelectorAll('[data-hn-entry]')].every(b => b.hidden)})")
    R.ok('H.08 v12 회귀: native-alarm 웹에서 헤더 버튼·진입 링크 모두 숨김', nat['h'] is True and nat['d'] == 'none' and nat['entries'], nat)
    R.ok('H.09 H 구간 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


# ═════════════════════════ I. 2.9-tts 네이티브 TTS 브리지 ═════════════════════════
NATIVE_MOCK = """
(function(){
  window.__CAP = { speakCalls: [], stopCalls: 0, listeners: {}, testPayload: null, syncCalls: 0 };
  function mk() {
    return {
      speak: function (opts) { window.__CAP.speakCalls.push(opts); return Promise.resolve({ ok: true, utteranceId: 'utt-' + window.__CAP.speakCalls.length, lang: opts.lang }); },
      stopSpeak: function () { window.__CAP.stopCalls++; return Promise.resolve(); },
      addListener: function (ev, cb) { (window.__CAP.listeners[ev] = window.__CAP.listeners[ev] || []).push(cb); return { remove: function () {} }; },
      syncScheduleAlarms: function (o) { window.__CAP.syncCalls++; window.__CAP.lastSync = o; return Promise.resolve({ ok: true, scheduled: (o.items || []).length }); },
      getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 34 }); },
      requestNotificationPermission: function () { return Promise.resolve({ ok: true }); },
      openExactAlarmSettings: function () { return Promise.resolve(); },
      openBatteryOptimizationSettings: function () { return Promise.resolve(); },
      testAlarmNow: function (p) { window.__CAP.testPayload = p; return Promise.resolve({ ok: true }); },
      saveVoiceClip: function () { return Promise.resolve({ ok: true }); },
      deleteVoiceClip: function () { return Promise.resolve({ ok: true }); }
    };
  }
  window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: mk() } };
})();
"""


def sec_i(pw, br):
    # 1) 일반 웹(브라우저 PWA): speechSynthesis 경로 유지
    ctx, pg, errs = fresh(br)
    pg.evaluate("""() => {
      window.__webSpoke = [];
      if (window.speechSynthesis) {
        const orig = window.speechSynthesis.speak.bind(window.speechSynthesis);
        window.speechSynthesis.speak = function (u) { window.__webSpoke.push({ text: u.text, lang: u.lang, rate: u.rate, pitch: u.pitch }); try { return orig(u); } catch (e) {} };
      }
    }""")
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(420)
    pg.click('#nagSpeakNow'); pg.wait_for_timeout(420)
    web = pg.evaluate("({last: window.__hbLastSpoken, spoke: window.__webSpoke || [], toast: document.querySelector('#toastMsg').textContent, supported: ('speechSynthesis' in window)})")
    R.ok('I.01 일반 웹: 기존 speechSynthesis 경로 그대로(웹 TTS 호출 · via=tts · 지원 안내 없음)',
         web['last']['via'] == 'tts' and len(web['spoke']) == 1 and web['spoke'][0]['text'] and web['spoke'][0]['lang'] == 'ko-KR' and '지원하지 않아요' not in web['toast'], web)
    R.ok('I.02 일반 웹: nativeTtsPlugin() null · Capacitor 없음', pg.evaluate("HB.nativeTtsPlugin() === null"))
    ctx.close()

    # 2) 모의 네이티브(Capacitor HaruAlarm.speak / stopSpeak)
    ctx, pg, errs = fresh(br, init_script=NOAUDIO + '\n' + NATIVE_MOCK, settle=900)
    pg.wait_for_timeout(700)
    boot = pg.evaluate("({cap: !!(window.Capacitor && window.Capacitor.isNativePlatform()), api: !!window.HaruNativeAlarm})")
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(450)
    boot['entry'] = pg.evaluate("(() => { const b = document.querySelector('#nagAlarmLink'); return !!b && !b.hidden && b.textContent.includes('앱 알람'); })()")
    R.ok('I.03 모의 네이티브 부팅: HaruAlarm 브리지 인식 · native-alarm 부팅 · 잔소리 탭 앱 알람 링크 노출', boot['cap'] and boot['api'] and boot['entry'], boot)
    pg.click('#nagSpeakNow'); pg.wait_for_timeout(450)
    nat = pg.evaluate("({last: window.__hbLastSpoken, calls: window.__CAP.speakCalls, stops: window.__CAP.stopCalls, listener: (window.__CAP.listeners.ttsEnd || []).length, toast: document.querySelector('#toastMsg').textContent, speaking: !!window.__hbSpeaking})")
    c0 = nat['calls'][0] if nat['calls'] else {}
    R.ok('I.04 네이티브 바로 듣기: HaruAlarm.speak({text, lang, rate, pitch, flush:true}) 호출 · 지원 안내 없음',
         len(nat['calls']) == 1 and c0.get('text') and c0.get('lang') == 'ko-KR' and isinstance(c0.get('rate'), (int, float)) and isinstance(c0.get('pitch'), (int, float)) and c0.get('flush') is True and '지원하지 않아요' not in nat['toast'], nat)
    R.ok('I.05 __hbLastSpoken.via=native-tts · lang · utteranceId · nativeLangFallback · ttsEnd 리스너 1회 등록',
         nat['last']['via'] == 'native-tts' and nat['last']['lang'] == 'ko-KR' and nat['last']['utteranceId'] == 'utt-1' and nat['last']['nativeLangFallback'] is False and nat['listener'] == 1, nat['last'])
    R.ok('I.06 speak 전 stopSpeak 호출 · 발화 중 상태(__hbSpeaking)', nat['stops'] >= 1 and nat['speaking'] is True, (nat['stops'], nat['speaking']))
    pg.evaluate("window.__CAP.listeners.ttsEnd[0]({utteranceId: 'utt-1'})"); pg.wait_for_timeout(150)
    R.ok('I.07 ttsEnd 이벤트 → 발화 중 해제', pg.evaluate('window.__hbSpeaking === false'))

    # 52종 팩 미리 듣기: 미국 영어(en-US · pitch 1.05) → speak 호출에 lang/pitch 반영
    pg.click('#nagPackOpen'); pg.wait_for_timeout(480)
    pg.evaluate("document.querySelector('.vp-card[data-pack=\"lang-us\"]').scrollIntoView({block:'center'})"); pg.wait_for_timeout(200)
    pg.click('.vp-card[data-pack="lang-us"] .vp-listen'); pg.wait_for_timeout(450)
    nat2 = pg.evaluate("({last: window.__hbLastSpoken, calls: window.__CAP.speakCalls, toast: document.querySelector('#toastMsg').textContent})")
    c1 = nat2['calls'][-1] if nat2['calls'] else {}
    R.ok('I.08 네이티브 52종 팩 미리 듣기: 미국 영어 팩 lang=en-US · pitch=1.05 · rate=1 전달 · 지원 안내 없음',
         len(nat2['calls']) == 2 and c1.get('lang') == 'en-US' and abs(float(c1.get('pitch', 0)) - 1.05) < 0.001 and abs(float(c1.get('rate', 0)) - 1.0) < 0.001 and nat2['last']['via'] == 'native-tts' and nat2['last']['lang'] == 'en-US' and '지원하지 않아요' not in nat2['toast'], c1)
    close_sheet(pg)

    # 네이티브 알람 예약에 lang/rate/pitch 실림 + 테스트 알람 payload lang
    pg.evaluate("HB.saveNagPack('lang-us')"); pg.wait_for_timeout(600)
    sched = pg.evaluate("window.HaruNativeAlarm.buildSchedule()")
    it0 = sched[0] if sched else {}
    R.ok('I.09 native-alarm buildSchedule(): 각 알람 item 에 lang·rate·pitch 포함(미국 영어 팩 en-US)',
         len(sched) > 0 and all(x.get('lang') for x in sched) and all(('rate' in x and 'pitch' in x) for x in sched) and it0.get('lang') == 'en-US' and abs(float(it0.get('pitch', 0)) - 1.05) < 0.001, it0)
    lsrc = (APP / 'native-alarm.js').read_text(encoding='utf-8')
    R.ok('I.10 native-alarm.js: scheduleSignature 에 lang 포함 · onTestAlarm payload 에 lang 포함',
         "+ ':' + (items[i].lang || '')" in lsrc and "lang: tLang" in lsrc and "rate: tRate" in lsrc and "pitch: tPitch" in lsrc)
    pg.evaluate("window.HaruNativeAlarm.openSheet()"); pg.wait_for_timeout(420)
    pg.click('#hnTestBtn'); pg.wait_for_timeout(420)
    tp = pg.evaluate("window.__CAP.testPayload")
    R.ok('I.11 테스트 알람 payload 에도 lang(en-US) · rate · pitch 실림', tp and tp.get('lang') == 'en-US' and abs(float(tp.get('pitch', 0)) - 1.05) < 0.001, tp)
    pg.evaluate("window.HaruNativeAlarm.closeSheet()")
    # stopSpeak: 녹음 재생 시작 등 stopAudio 자리에서도 호출
    before = pg.evaluate('window.__CAP.stopCalls')
    pg.evaluate('HB.stopAudio()'); pg.wait_for_timeout(120)
    after = pg.evaluate('window.__CAP.stopCalls')
    R.ok('I.12 stopAudio(녹음 재생 시작 등) → 네이티브 stopSpeak 호출', after > before, (before, after))
    R.ok('I.13 I 구간 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs))
    ctx.close()


def main():
    httpd = serve()
    try:
        with sync_playwright() as pw:
            br = launch(pw)
            try:
                sec_a(pw, br)
                sec_b(pw, br)
                sec_c(pw, br)
                sec_d(pw, br)
                sec_e(pw, br)
                sec_f(pw, br)
                sec_g(pw, br)
                sec_h(pw, br)
                sec_i(pw, br)
            finally:
                br.close()
    finally:
        httpd.shutdown()
    p, t = R.summary()
    (HERE / 'results-v13.json').write_text(json.dumps({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0 if p == t and not R.errors else 1


if __name__ == '__main__':
    sys.exit(main())
