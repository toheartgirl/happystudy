# -*- coding: utf-8 -*-
"""하루 블록 v9(v2.10, haru-block-v12) — Codex 독립 QA HB-01~HB-08 수정 검증 (Playwright Chromium).
HB-01 두 탭 저장 충돌(HB-01) · HB-02 저장 공간 부족(HB-02) · HB-03 자정 이후 내일 표기(HB-03)
HB-04 시작 전 ＋5분(HB-04) · HB-05 같은 시각 블록 병렬 표시(HB-05) · HB-06 시작 앞당기기 정렬(HB-06)
HB-07 업데이트 부분 실패 시 이전 캐시 보존(HB-07) · HB-08 40자 제목 가로 넘침(HB-08)
"""
import sys, datetime, time, json, pathlib, mimetypes, threading, hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()

OLD_DIR = pathlib.Path('/workspace/work/backup/20261224-haru-block-v12/haru-block')
NEW_DIR = pathlib.Path('/workspace/work/happystudy/haru-block')
assert "haru-block-v11" in (OLD_DIR / 'sw.js').read_text(), 'old backup must be v8'
assert "haru-block-v12" in (NEW_DIR / 'sw.js').read_text(), 'new dir must be v9'

# 이 환경은 스레드 수가 빠듯해 헤드리스 오디오 스레드를 만들지 않도록 테스트에서만 AudioContext를 끈다
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"

def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]

def wait_ready(pg):
    pg.wait_for_function('window.__hbReady === true', timeout=12000)
    pg.wait_for_timeout(150)

def goto_clock(br, h=9, mi=10, s=0, d=22, **kw):
    kw.setdefault('init_script', NOAUDIO)
    ctx, pg, errs = new_page(br, **kw)
    pg.clock.install(time=datetime.datetime(2026, 12, d, h, mi, s, tzinfo=KST))
    goto_retry(pg, URL)
    wait_ready(pg)
    return ctx, pg, errs

def goto_real(br, **kw):
    kw.setdefault('init_script', NOAUDIO)
    ctx, pg, errs = new_page(br, **kw)
    goto_retry(pg, URL)
    wait_ready(pg)
    return ctx, pg, errs

def sched(pg, mode=None):
    return pg.evaluate('(m) => HB.getSched(m || HB.S.mode)', mode)

def card_titles(pg):
    return pg.eval_on_selector_all('#schedBody .block-card .card-title', 'els => els.map(e => e.textContent)')

def open_card_idx(pg, i):
    pg.evaluate("(i) => { const c = document.querySelectorAll('#schedBody .block-card')[i]; if (!c) throw new Error('no card idx'); c.querySelector('.card-main').click(); }", i)
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)

def open_card(pg, title):
    titles = pg.eval_on_selector_all('#schedBody .block-card .card-title', 'els => els.map(e => e.textContent)')
    if title not in titles:
        raise AssertionError('no card ' + title + ' in ' + str(titles[:30]))
    pg.evaluate("""(t) => { const c=[...document.querySelectorAll('#schedBody .block-card')].find(x => x.querySelector('.card-title').textContent === t); c.querySelector('.card-main').click(); }""", title)
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)

def toast_txt(pg):
    return ' '.join(pg.inner_text('#toastMsg').split())

def overlaps_of(sc):
    out = []
    for i in range(len(sc)):
        for j in range(i + 1, len(sc)):
            s = max(sc[i]['start'], sc[j]['start']); e = min(sc[i]['start'] + sc[i]['dur'], sc[j]['start'] + sc[j]['dur'])
            if e > s: out.append((sc[i]['title'], sc[j]['title'], e - s))
    return out

def norm(sc):
    return [(b['id'], b['start'], b['dur'], b['title'], b['tag'], b.get('link', ''), b.get('memo', '')) for b in sc]


ARGS = ['--disable-gpu', '--disable-features=AudioServiceOutOfProcess']

def sec_hb01(pw):
    br = launch(pw, ARGS)
    try:
        # ═══════════════════ HB-01 · 두 탭의 서로 다른 블록 수정이 둘 다 남는다 ═══════════════════
        ctx, pgA, errsA = goto_real(br)
        pgB = ctx.new_page()
        pgB.add_init_script(NOAUDIO)
        errsB = []
        pgB.on('pageerror', lambda e: errsB.append('pageerror: ' + str(e)))
        pgB.goto(URL); pgB.wait_for_function('window.__hbReady === true', timeout=10000); pgB.wait_for_timeout(200)
        sc0 = sched(pgA)
        open_card(pgA, '기상 & 씻기, 아침 식사')
        pgA.fill('#editTitle', 'A탭 새 기록')
        open_card(pgB, '방 정리 & 책상 청소')
        pgB.fill('#editTitle', 'B탭 새 기록')
        pgA.click('#editSave'); pgA.wait_for_timeout(350)
        scA = sched(pgA)
        R.ok('HB01.01 A 저장 성공 · 시트 닫힘 · 토스트 “일정을 고쳤어요”', '일정을 고쳤어요' in toast_txt(pgA) and not pgA.is_visible('#modalRoot .sheet') and scA[0]['title'] == 'A탭 새 기록', (toast_txt(pgA), scA[0]['title']))
        # storage 이벤트로 B 탭 배경 목록도 바로 갱신
        pgB.wait_for_timeout(250)
        bgB = pgB.eval_on_selector_all('#schedBody .block-card .card-title', 'els => els.map(e => e.textContent)')
        R.ok('HB01.02 storage 이벤트: B 탭 배경 카드 목록에 A 변경이 즉시 반영', 'A탭 새 기록' in bgB, bgB[:3])
        R.ok('HB01.03 B 편집 시트는 저장 전까지 열려 있음', pgB.is_visible('#editTitle'))
        pgB.click('#editSave'); pgB.wait_for_timeout(400)
        scAB = sched(pgA)
        R.ok('HB01.04 B 저장 → 두 탭의 다른 블록 변경이 모두 남음(기상 A탭 · 방 정리 B탭)', scAB[0]['title'] == 'A탭 새 기록' and scAB[1]['title'] == 'B탭 새 기록' and len(scAB) == 21, (scAB[0]['title'], scAB[1]['title']))
        R.ok('HB01.05 B 저장 토스트 성공 · 시트 닫힘', '일정을 고쳤어요' in toast_txt(pgB) and not pgB.is_visible('#modalRoot .sheet'), toast_txt(pgB))
        pgA.reload(); pgA.wait_for_function('window.__hbReady === true'); pgA.wait_for_timeout(200)
        scR = sched(pgA)
        R.ok('HB01.06 새로고침 뒤에도 두 제목 모두 유지', scR[0]['title'] == 'A탭 새 기록' and scR[1]['title'] == 'B탭 새 기록', (scR[0]['title'], scR[1]['title']))

        # 같은 블록 충돌: B 저장 전에 선택(다른 탭 내용 불러오기 / 내 내용으로 덮어쓰기)
        open_card(pgA, '연산 워밍업')
        pgA.fill('#editTitle', 'A탭 연산')
        open_card(pgB, '연산 워밍업')
        pgB.fill('#editTitle', 'B탭 연산')
        pgA.click('#editSave'); pgA.wait_for_timeout(350)
        pgB.click('#editSave'); pgB.wait_for_timeout(350)
        scC = sched(pgA)
        R.ok('HB01.07 같은 블록 충돌: A 저장 뒤 B 저장 → 덮어쓰지 않고 충돌 안내(시트 유지)', pgB.is_visible('#editConflict') and '다른 탭에서 이 블록을 먼저 바꿨어요' in pgB.inner_text('#editConflict') and 'A탭 연산' in pgB.inner_text('#editConflict') and scC[2]['title'] == 'A탭 연산' and pgB.is_visible('#editTitle'), (pgB.inner_text('#editConflict') if pgB.query_selector('#editConflict') else 'none', scC[2]['title']))
        R.ok('HB01.08 충돌 시 B 입력 보존(“B탭 연산”)', pgB.input_value('#editTitle') == 'B탭 연산' and pgB.eval_on_selector('#editStart', 'e => e.value') == '08:25', (pgB.input_value('#editTitle'), pgB.eval_on_selector('#editStart', 'e => e.value')))
        pgB.click('#conflictReload'); pgB.wait_for_timeout(300)
        R.ok('HB01.09 [다른 탭 내용 불러오기] → 입력이 A 내용(“A탭 연산”)으로 바뀌고 충돌 안내 사라짐', pgB.input_value('#editTitle') == 'A탭 연산' and not pgB.is_visible('#editConflict'), (pgB.input_value('#editTitle'),))
        pgB.fill('#editTitle', 'B탭 연산 수정'); pgB.click('#editSave'); pgB.wait_for_timeout(350)
        R.ok('HB01.10 다시 저장 → 이번엔 저장 성공 · 최신 내용 “B탭 연산 수정”', sched(pgA)[2]['title'] == 'B탭 연산 수정' and not pgB.is_visible('#modalRoot .sheet'), sched(pgA)[2]['title'])

        # 같은 블록 충돌 → [내 내용으로 덮어쓰기]
        open_card_idx(pgA, 2); pgA.fill('#editTitle', 'A탭 덮어쓰기 전')
        open_card_idx(pgB, 2); pgB.fill('#editTitle', 'B탭 덮어쓰기')
        pgA.click('#editSave'); pgA.wait_for_timeout(300)
        pgB.click('#editSave'); pgB.wait_for_timeout(300)
        pgB.click('#conflictForce'); pgB.wait_for_timeout(350)
        R.ok('HB01.11 충돌 뒤 [내 내용으로 덮어쓰기] 선택 → B 내용으로 저장', sched(pgA)[2]['title'] == 'B탭 덮어쓰기' and not pgB.is_visible('#modalRoot .sheet'), sched(pgA)[2]['title'])
        # 되돌리기로 직전(A) 내용 복구 가능
        pgB.click('#undoBtn'); pgB.wait_for_timeout(300)
        R.ok('HB01.12 덮어쓰기 되돌리기 → 덮어쓰기 직전 저장 상태 복원', sched(pgA)[2]['title'] == 'A탭 덮어쓰기 전', sched(pgA)[2]['title'])

        # 밀기 영향 범위 충돌: B가 새 블록(07:30 60분, 밀기 켬) 시트를 열어 둔 사이 A가 방 정리 제목 수정
        pgB.click('#addBtn'); pgB.wait_for_selector('#editTitle'); pgB.wait_for_timeout(120)
        pgB.fill('#editTitle', '밀기 새 블록'); pgB.evaluate("(hm) => HB.setEditStart(hm)", '07:30'); pgB.click('#durChips [data-dur="60"]'); pgB.wait_for_timeout(100)
        R.ok('HB01.13 새 블록 시트에 밀림·겹침 예고 표시', pgB.inner_text('#editOverlap').strip() != '' , pgB.inner_text('#editOverlap')[:120])
        open_card_idx(pgA, 1); pgA.fill('#editTitle', 'A탭 방정리'); pgA.click('#editSave'); pgA.wait_for_timeout(300)
        pgB.click('#editSave'); pgB.wait_for_timeout(350)
        ci = pgB.inner_text('#editConflict') if pgB.query_selector('#editConflict') else ''
        R.ok('HB01.14 밀기에 영향받는 블록이 다른 탭에서 바뀜 → 범위 충돌 안내', pgB.is_visible('#editConflict') and '다른 탭에서 바뀐 일정이 있어요' in ci and 'A탭 방정리' in ci, ci[:160])
        pgB.click('#conflictForce'); pgB.wait_for_timeout(400)
        scF = sched(pgA)
        nb = [b for b in scF if b['title'] == 'A탭 방정리']
        added = [b for b in scF if b['title'] == '밀기 새 블록']
        R.ok('HB01.15 [최신 일정에 내 변경 저장] → A탭 제목 변경 유지 + 새 블록 반영 · 방 정리 밀림 · 겹침 0',
             len(added) == 1 and nb and nb[0]['title'] == 'A탭 방정리' and nb[0]['start'] == 510 and added[0]['start'] == 450 and len(scF) == 22 and [o for o in overlaps_of(scF) if set(o[:2]) != {'A탭 새 기록', '밀기 새 블록'}] == [],
             (added, nb, overlaps_of(scF), len(scF)))
        # 삭제 충돌: A가 지운 블록을 B가 뒤이어 지우면 “이미 다른 탭에서 지운 블록” 안내만 · 같은 블록 수정 중 삭제는 충돌 선택
        open_card(pgA, '취침'); open_card(pgB, '취침')
        pgA.click('#editDelete'); pgA.wait_for_timeout(350)
        pgB.click('#editDelete'); pgB.wait_for_timeout(350)
        scD = sched(pgA)
        R.ok('HB01.17 A가 지운 블록을 B가 뒤이어 삭제 → 덮어쓰기/오류 없이 “이미 다른 탭에서 지운 블록” 안내 · 취침 삭제 유지',
             all(b['title'] != '취침' for b in scD) and len(scD) == 21 and not pgB.is_visible('#modalRoot .sheet') and '이미 다른 탭에서 지운 블록이에요' in toast_txt(pgB), (len(scD), toast_txt(pgB)))
        open_card(pgA, '양치 & 취침 준비')
        open_card(pgB, '양치 & 취침 준비')
        pgA.fill('#editTitle', 'A탭 양치'); pgA.click('#editSave'); pgA.wait_for_timeout(300)
        pgB.click('#editDelete'); pgB.wait_for_timeout(350)
        ciD = pgB.inner_text('#editConflict') if pgB.query_selector('#editConflict') else ''
        R.ok('HB01.18 다른 탭에서 바뀐 블록 삭제 → 충돌 안내 · 아직 삭제되지 않음', pgB.is_visible('#editConflict') and '다른 탭에서 이 블록을 먼저 바꿨어요' in ciD and 'A탭 양치' in ciD and any(b['title'] == 'A탭 양치' for b in sched(pgA)), ciD[:140])
        pgB.click('#conflictForce'); pgB.wait_for_timeout(350)
        scD2 = sched(pgA)
        R.ok('HB01.19 삭제 충돌에서 [내 내용으로 덮어쓰기] → 편집이 아니라 삭제가 실행됨(양치 삭제)', not any(b['title'] in ('A탭 양치', '양치 & 취침 준비') for b in scD2) and len(scD2) == 20 and not pgB.is_visible('#modalRoot .sheet'), (len(scD2), toast_txt(pgB)))
        R.ok('HB01.16 콘솔·페이지 오류 0 (HB-01)', len(errs_clean(errsA)) == 0 and len(errs_clean(errsB)) == 0, (errs_clean(errsA)[:2], errs_clean(errsB)[:2]))
        try: ctx.close()
        except Exception: pass

    finally:
        try: br.close()
        except Exception: pass


def sec_hb02(pw):
    br = launch(pw, ARGS)
    try:
        # ═══════════════════ HB-02 · 저장 공간 부족 = 저장 실패를 정확히 알리고 입력 보존 ═══════════════════
        def fill_quota(pg, key='haruTestQuota'):
            return pg.evaluate("""(k) => { let lo=0, hi=6*1024*1024; while (lo+1<hi) { let mid=(lo+hi)>>1; try { localStorage.setItem(k, 'Q'.repeat(mid)); lo=mid } catch(e) { if (e.name!=='QuotaExceededError' && !/quota/i.test(e.name||'')) throw e; hi=mid } } return lo }""", key)

        ctx, pg, errs = goto_clock(br, h=9, mi=10)
        scQ0 = sched(pg)
        open_card(pg, '기상 & 씻기, 아침 식사')
        pg.fill('#editTitle', '저장 공간 시험 아침 독서 1234567890')
        reserved = fill_quota(pg)
        pg.click('#editSave'); pg.wait_for_timeout(500)
        sq1 = pg.evaluate("localStorage.getItem('hb:sched:v1:homeschool')")
        R.ok('HB02.01 저장 공간 부족으로 저장 거부 → 편집창 유지 · 실패 안내 표시', pg.is_visible('#editTitle') and '저장 공간이 부족해' in pg.inner_text('#editErr')[0:120] if False else pg.is_visible('#editTitle') and '저장 공간이 부족해' in pg.inner_text('#editErr'), (reserved, pg.inner_text('#editErr') if pg.query_selector('#editErr') else ''))
        R.ok('HB02.02 입력한 제목 그대로 보존(임시 보관)', pg.input_value('#editTitle') == '저장 공간 시험 아침 독서 1234567890', pg.input_value('#editTitle'))
        R.ok('HB02.03 성공 토스트(“일정을 고쳤어요”) 없음 · 실패 토스트 표시', '일정을 고쳤어요' not in toast_txt(pg) and '저장 공간이 부족해' in toast_txt(pg), toast_txt(pg))
        R.ok('HB02.04 실제 저장값은 바뀌지 않음(이전 제목 유지)', json.loads(sq1)[0]['title'] == '기상 & 씻기, 아침 식사', json.loads(sq1)[0]['title'])
        pg.screenshot(path=str(SHOTS / 'v7-hb02-quota-fail.png'))
        pg.evaluate("localStorage.removeItem('haruTestQuota')")
        pg.click('#editSave'); pg.wait_for_timeout(450)
        scQ1 = sched(pg)
        R.ok('HB02.05 공간 확보 뒤 다시 [저장] → 입력 그대로 저장 성공 · 창 닫힘 · 성공 안내', scQ1[0]['title'] == '저장 공간 시험 아침 독서 1234567890' and not pg.is_visible('#modalRoot .sheet') and '일정을 고쳤어요' in toast_txt(pg) and pg.is_visible('#toastAct') and pg.inner_text('#toastAct') == '되돌리기', (scQ1[0]['title'], toast_txt(pg)))
        pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(200)
        R.ok('HB02.06 새로고침 뒤에도 저장된 제목 유지', sched(pg)[0]['title'] == '저장 공간 시험 아침 독서 1234567890', sched(pg)[0]['title'])
        # 기록·별점 저장도 실패 확인
        fill_quota(pg)
        pg.click('.block-card .check-btn'); pg.wait_for_timeout(350)
        logAfter = pg.evaluate("JSON.parse(localStorage.getItem('hb:log:v1:homeschool:2026-12-22')||'{}')")
        R.ok('HB02.07 공간 부족 시 완료 체크 저장 실패 → 완료로 표시하지 않고 실패 안내', len(logAfter) == 0 and '저장 공간이 부족해' in toast_txt(pg) and pg.eval_on_selector_all('.block-card.done', 'e=>e.length') == 0, (logAfter, toast_txt(pg)))
        pg.evaluate("localStorage.removeItem('haruTestQuota')")
        pg.click('.block-card .check-btn'); pg.wait_for_selector('.rate-sheet'); pg.wait_for_timeout(150)
        fill_quota(pg)
        pg.click('.star-btn[data-stars="3"]'); pg.wait_for_timeout(300)
        logAfter2 = pg.evaluate("JSON.parse(localStorage.getItem('hb:log:v1:homeschool:2026-12-22')||'{}')")
        R.ok('HB02.08 공간 부족 시 별점 저장 실패 → 별점 시트 유지 · 실패 안내 · 기록 onChange 없음', pg.is_visible('.rate-sheet') and '저장 공간이 부족해' in toast_txt(pg) and all(not v.get('stars') for v in logAfter2.values()), (toast_txt(pg), logAfter2))
        pg.evaluate("localStorage.removeItem('haruTestQuota')")
        pg.click('.star-btn[data-stars="3"]'); pg.wait_for_timeout(350)
        logAfter3 = pg.evaluate("JSON.parse(localStorage.getItem('hb:log:v1:homeschool:2026-12-22')||'{}')")
        R.ok('HB02.09 공간 확보 뒤 별점 3개 저장 성공 · 시트 닫힘', (not pg.is_visible('.rate-sheet')) and any(v.get('stars') == 3 for v in logAfter3.values()), logAfter3)
        R.ok('HB02.10 콘솔·페이지 오류 0 (HB-02)', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        try: ctx.close()
        except Exception: pass

    finally:
        try: br.close()
        except Exception: pass


def sec_hb03(pw):
    br = launch(pw, ARGS)
    try:
        # ═══════════════════ HB-03 · 자정 이후 오늘 기상을 ‘내일’이 아니라 ‘오늘’로 (v8: 스포트라이트 카드 + 대기화면 이전/다음 줄) ═══════════════════
        ctx, pg, errs = goto_clock(br, h=23, mi=55)
        def set_clock(pg, d, h, mi):
            pg.clock.set_fixed_time(datetime.datetime(2026, 12, d, h, mi, 0, tzinfo=KST))
            pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(250)
        def spot(pg):
            return ' '.join(pg.inner_text('#schedBody .block-card.is-spotlight').split()) if pg.query_selector('#schedBody .block-card.is-spotlight') else ''
        def to_stand(pg):
            pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(300)
            return ' '.join(pg.inner_text('#standNow').split()), ' '.join(pg.inner_text('#standNext').split())
        def to_sched(pg):
            pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(150)
        h2355 = spot(pg)
        s2355, n2355 = to_stand(pg)
        R.ok('HB03.01 23:55 → 활성 취침 카드 · 다음 줄 “다음 · 07:30 기상 & 씻기, 아침 식사 (내일)”', '취침' in h2355 and '다음 · 07:30 기상 & 씻기, 아침 식사 (내일)' in n2355 and '취침' in s2355, (h2355[:140], n2355[:160]))
        to_sched(pg)
        set_clock(pg, 23, 0, 15)
        h0015 = spot(pg)
        R.ok('HB03.02 00:15 → 활성 취침 스포트라이트 카드(남은 시간 표시)', '취침' in h0015 and '남음' in h0015 and '지금' in h0015, h0015[:160])
        pg.screenshot(path=str(SHOTS / 'v7-hb03-0015-spotlight.png'))
        s0015, n0015 = to_stand(pg)
        R.ok('HB03.03 00:15 대기화면 다음 줄도 “다음 · 07:30 … (오늘)” · “(내일)” 없음', '다음 · 07:30 기상 & 씻기, 아침 식사 (오늘)' in n0015 and '(내일)' not in n0015 and '취침' in s0015, n0015[:200])
        to_sched(pg)
        set_clock(pg, 23, 6, 30)
        h0630 = spot(pg)
        R.ok('HB03.04 06:30 → 취침 카드에 1시간 남음 표시(모순 없음)', '취침' in h0630 and '1시간 남음' in h0630, h0630[:160])
        s0630, n0630 = to_stand(pg)
        R.ok('HB03.05 06:30 대기화면 “다음 · 07:30 … (오늘)” · “내일” 없음 · 남은 시간 1시간', '다음 · 07:30 기상 & 씻기, 아침 식사 (오늘)' in n0630 and '내일' not in n0630 and '1시간' in s0630 and '남았어요' in s0630, (s0630[:120], n0630[:160]))
        pg.screenshot(path=str(SHOTS / 'v7-hb03-0630-stand.png'))
        to_sched(pg)
        set_clock(pg, 23, 7, 29)
        h0729 = spot(pg)
        R.ok('HB03.06 07:29 → 여전히 취침 활성', '취침' in h0729, h0729[:140])
        s0729, n0729 = to_stand(pg)
        R.ok('HB03.06b 07:29 대기화면 다음 줄 “다음 · 07:30 … (오늘)” · “(내일)” 없음', '다음 · 07:30 기상 & 씻기, 아침 식사 (오늘)' in n0729 and '(내일)' not in n0729, n0729[:160])
        to_sched(pg)
        set_clock(pg, 23, 7, 30)
        h0730 = spot(pg)
        R.ok('HB03.07 07:30 → 기상이 현재 스포트라이트 카드로 전환(기상 & 씻기 · 지금 · 남음)', '기상 & 씻기, 아침 식사' in h0730 and '남음' in h0730 and '지금' in h0730, h0730[:160])
        s0730, n0730 = to_stand(pg)
        R.ok('HB03.07b 07:30 대기화면 다음 줄 “다음 · 08:10 방 정리 & 책상 청소”', '기상 & 씻기' in s0730 and '다음 · 08:10 방 정리 & 책상 청소' in n0730, n0730[:160])
        to_sched(pg)
        set_clock(pg, 22, 23, 59)
        h2359 = spot(pg)
        R.ok('HB03.08 전날 23:59 → 취침 활성', '취침' in h2359, h2359[:120])
        s2359, n2359 = to_stand(pg)
        R.ok('HB03.09 전날 23:59 대기화면 다음 줄도 “(내일)”', '다음 · 07:30 기상 & 씻기, 아침 식사 (내일)' in n2359, n2359[:200])
        R.ok('HB03.10 콘솔·페이지 오류 0 (HB-03)', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        try: ctx.close()
        except Exception: pass
    finally:
        try: br.close()
        except Exception: pass

def sec_hb04(pw):
    br = launch(pw, ARGS)
    try:
        # ═══════════════════ HB-04 · 시작 전 ＋5분이 시작 후에도 유지된다 ═══════════════════
        ctx, pg, errs = goto_clock(br, h=9, mi=10)
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(300)
        pg.evaluate("HB.timerCmd('select', HB.getSched().find(b => b.title === '연산 워밍업').id)"); pg.wait_for_timeout(150)
        pg.evaluate("HB.switchTab('timer')"); pg.wait_for_timeout(200)
        t0 = pg.inner_text('#timerTime')
        R.ok('HB04.01 연산 워밍업 40분 준비', pg.inner_text('.timer-title') == '연산 워밍업' and t0 == '40:00', (pg.inner_text('.timer-title'), t0))
        pg.click('#timerPlus'); pg.clock.run_for(1200); pg.wait_for_timeout(120)
        t1 = pg.inner_text('#timerTime'); st1 = pg.evaluate('HB.getTimer()')
        R.ok('HB04.02 시작 전 ＋5분 → 화면 45:00 · 저장값 total 2700 · extra 300', t1 == '45:00' and st1['total'] == 2700 and st1['extra'] == 300 and st1['base'] == 2400, (t1, st1))
        pg.click('#timerPlus'); pg.clock.run_for(1200); pg.wait_for_timeout(120)
        t2 = pg.inner_text('#timerTime'); st2 = pg.evaluate('HB.getTimer()')
        R.ok('HB04.03 시작 전 연속 두 번 → 50:00 · total 3000 · extra 600', t2 == '50:00' and st2['total'] == 3000 and st2['extra'] == 600, (t2, st2))
        pg.screenshot(path=str(SHOTS / 'v7-hb04-plustwo-idle.png'))
        pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(250)
        R.ok('HB04.04 새로고침 뒤에도 50:00 유지', pg.inner_text('#timerTime') == '50:00' and pg.evaluate('HB.getTimer().total') == 3000, pg.inner_text('#timerTime'))
        pg.click('#timerStart'); pg.clock.run_for(2600); pg.wait_for_timeout(120)
        t3 = pg.inner_text('#timerTime'); st3 = pg.evaluate('HB.getTimer()')
        R.ok('HB04.05 시작 → 50분에서 줄어듦(49:5x) · total 3000 유지(2,400초로 안 돌아감)', t3.startswith('49:5') and st3['running'] is True and st3['total'] == 3000, (t3, st3))
        pg.clock.run_for(4000); pg.click('#timerStart'); pg.clock.run_for(600); pg.wait_for_timeout(120)
        t4 = pg.inner_text('#timerTime'); st4 = pg.evaluate('HB.getTimer()')
        R.ok('HB04.06 일시정지 → 남은 시간 유지(49:5x) · 일시정지됨', t4.startswith('49:5') and st4['running'] is False and '일시정지됨' in pg.inner_text('#timerState'), (t4, pg.inner_text('#timerState')))
        pg.click('#timerPlus'); pg.clock.run_for(500); pg.wait_for_timeout(120)
        t5 = pg.inner_text('#timerTime'); st5 = pg.evaluate('HB.getTimer()')
        R.ok('HB04.07 일시정지 중 ＋5분 → 54:5x · extra 900', t5.startswith('54:5') and st5['extra'] == 900 and st5['total'] == 3300, (t5, st5))
        pg.click('#timerStart'); pg.clock.run_for(2000); pg.wait_for_timeout(120)
        t6 = pg.inner_text('#timerTime')
        R.ok('HB04.08 재개 → 54:5x에서 계속 줄어듦', t6.startswith('54:5') and pg.evaluate('HB.getTimer().running') is True, t6)
        pg.click('#timerStart'); pg.wait_for_timeout(120)
        pg.click('#timerReset'); pg.clock.run_for(500); pg.wait_for_timeout(120)
        st7 = pg.evaluate('HB.getTimer()')
        R.ok('HB04.09 초기화(↺) → 40:00 · total 2400 · extra 0', pg.inner_text('#timerTime') == '40:00' and st7['total'] == 2400 and st7['extra'] == 0 and st7['base'] == 2400, (pg.inner_text('#timerTime'), st7))
        # 일정 길이 편집은 기본 길이만 반영하고 더한 시간은 유지
        pg.evaluate("HB.timerCmd('select', HB.getSched().find(b => b.title === '수학 개념·원리 탐구').id)"); pg.wait_for_timeout(120)
        pg.evaluate("HB.switchTab('timer')"); pg.wait_for_timeout(200)
        pg.click('#timerPlus'); pg.clock.run_for(600); pg.wait_for_timeout(120)
        pg.evaluate("(() => { const s=HB.getSched(); const b=s.find(x=>x.title==='수학 개념·원리 탐구'); b.dur=65; HB.saveSched(HB.S.mode, s); })()")
        pg.clock.run_for(1500); pg.wait_for_timeout(200)
        st8 = pg.evaluate('HB.getTimer()')
        R.ok('HB04.10 일정 길이 70→65분 편집 → 기본 길이만 65분으로 바뀌고 더한 5분 유지(70:00)', st8['total'] == 4200 and st8['base'] == 3900 and st8['extra'] == 300, st8)
        R.ok('HB04.11 콘솔·페이지 오류 0 (HB-04)', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        try: ctx.close()
        except Exception: pass

    finally:
        try: br.close()
        except Exception: pass


def sec_hb05(pw):
    br = launch(pw, ARGS)
    try:
        # ═══════════════════ HB-05 · 같은 시작 시각 블록이 모두 보이고 병렬로 표시 · 다음 안내 일치 ═══════════════════
        def hb05_add_same_start(ripple):
            ctx, pg, errs = goto_clock(br, h=7, mi=35)
            pg.click('#addBtn'); pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)
            pg.fill('#editTitle', '동시 시작')
            pg.evaluate("(hm) => HB.setEditStart(hm)", '07:30')
            pg.click('#durChips [data-dur="15"]')
            if ripple != pg.is_checked('#editRipple'): pg.uncheck('#editRipple') if not ripple else pg.check('#editRipple')
            pg.wait_for_timeout(150)
            hint = pg.inner_text('#editOverlap')
            pg.screenshot(path=str(SHOTS / ('v7-hb05-add-ripple-%s.png' % ('on' if ripple else 'off'))))
            pg.click('#editSave'); pg.wait_for_timeout(450)
            return ctx, pg, errs, hint

        for rip in (True, False):
            ctx, pg, errs, hint = hb05_add_same_start(rip)
            sc = sched(pg)
            same = [b for b in sc if b['start'] == 450]
            R.ok('HB05.01(밀기 %s) 저장 전 겹침 예고 “기상 & 씻기”·겹쳐요 표시' % ('켬' if rip else '끔'), '기상 & 씻기, 아침 식사' in hint and '겹쳐요' in hint, hint[:160])
            R.ok('HB05.02(밀기 %s) 07:30 블록 2개(기상·동시 시작) 저장 · 기상 바로 뒤 삽입' % ('켬' if rip else '끔'),
                 len(sc) == 22 and len(same) == 2 and sc[0]['title'] == '기상 & 씻기, 아침 식사' and sc[1]['title'] == '동시 시작' and sc[1]['dur'] == 15 and sc[2]['title'] == '방 정리 & 책상 청소' and sc[2]['start'] == 490,
                 ([(b['title'], b['start'], b['dur']) for b in sc[:4]],))
            pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(250)
            nows = pg.eval_on_selector_all('#schedBody .block-card.now .card-title', 'els => els.map(e => e.textContent)')
            R.ok('HB05.03(밀기 %s) 07:35 카드: 기상·동시 시작 두 카드 모두 “지금”' % ('켬' if rip else '끔'), nows == ['기상 & 씻기, 아침 식사', '동시 시작'], nows)
            spotTitles = pg.eval_on_selector_all('#schedBody .block-card.is-spotlight .card-title', 'els => els.map(e => e.textContent)')
            nextCard = pg.evaluate("() => { const c=[...document.querySelectorAll('#schedBody .block-card')][2]; return c ? c.querySelector('.card-title').textContent : ''; }")
            R.ok('HB05.04(밀기 %s) 스포트라이트: 활성 두 카드 모두 강조 · 세 번째 카드는 다음 08:10 방 정리(이미 시작한 07:30을 다음으로 소개하지 않음)' % ('켬' if rip else '끔'),
                 nows == ['기상 & 씻기, 아침 식사', '동시 시작'] and spotTitles == [nows[0]] and nextCard == '방 정리 & 책상 청소', (spotTitles, nows, nextCard))
            pg.screenshot(path=str(SHOTS / ('v7-hb05-spotlight-ripple-%s.png' % ('on' if rip else 'off'))))
            pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(300)
            stand = ' '.join(pg.inner_text('#standNow').split())
            standN = ' '.join(pg.inner_text('#standNext').split())
            R.ok('HB05.05(밀기 %s) 대기화면 아래 줄도 08:10 방 정리 · 함께 진행 표시' % ('켬' if rip else '끔'),
                 'Together' not in stand and '함께 · 동시 시작' in standN and '다음 · 08:10 방 정리 & 책상 청소' in standN and '다음 · 07:30' not in standN, standN[:240])
            pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(120)
            pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
            info = pg.evaluate("""() => {
              const blocks = [...document.querySelectorAll('#tl .tl-block')];
              const rows = blocks.map(el => ({ id: el.dataset.id, lane: +el.dataset.lane, lanes: +el.dataset.lanes, par: el.classList.contains('parallel'), now: el.classList.contains('now'),
                r: (() => { const b = el.getBoundingClientRect(); return { l: Math.round(b.left), t: Math.round(b.top + window.scrollY), w: Math.round(b.width), h: Math.round(b.height), r: Math.round(b.right) }; })() }));
              return { n: blocks.length, rows, cards: HB.getSched().length };
            }""")
            rows = info['rows']
            par = [x for x in rows if x['lanes'] == 2]
            R.ok('HB05.06(밀기 %s) 시간표 막대에 22블록 모두 그려짐(빠지는 블록 0) · 병렬 클래스·data-lanes=2 두 블록' % ('켬' if rip else '끔'),
                 info['n'] == 22 and len(par) == 2 and all(x['par'] for x in par) and sorted([x['lane'] for x in par]) == [0, 1] and all(x['now'] for x in par),
                 (info['n'], [(x['lane'], x['r']['l'], x['r']['r'], x['r']['t'], x['r']['h']) for x in par]))
            if len(par) == 2:
                a, b = sorted(par, key=lambda x: x['lane'])
                R.ok('HB05.07(밀기 %s) 같은 시각 두 블록이 나란히(가로 분리·세로 같은 위치·겹침 0·폭 80px+)' % ('켬' if rip else '끔'),
                     a['r']['r'] <= b['r']['l'] + 1 and abs(a['r']['t'] - b['r']['t']) <= 2 and a['r']['w'] >= 80 and b['r']['w'] >= 80,
                     (a['r'], b['r']))
            pg.screenshot(path=str(SHOTS / ('v7-hb05-bar-ripple-%s.png' % ('on' if rip else 'off'))))
            R.ok('HB05.08(밀기 %s) 콘솔·페이지 오류 0' % ('켬' if rip else '끔'), len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
            try: ctx.close()
            except Exception: pass

        # 부분 겹침(07:40 시작 60분) + 밀기 켬: 뒤 일정이 밀리고, 겹치는 기상과 병렬 표시
        ctx, pg, errs = goto_clock(br, h=7, mi=35)
        pg.click('#addBtn'); pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)
        pg.fill('#editTitle', '일부 겹침')
        pg.evaluate("(hm) => HB.setEditStart(hm)", '07:40')
        pg.click('#durChips [data-dur="60"]'); pg.wait_for_timeout(150)
        h_part = pg.inner_text('#editOverlap')
        pg.click('#editSave'); pg.wait_for_timeout(450)
        scP = sched(pg)
        pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(250)
        pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
        rowsP = pg.evaluate("""() => [...document.querySelectorAll('#tl .tl-block')].map(el => { const r = el.getBoundingClientRect(); return { id: el.dataset.id, lanes: +el.dataset.lanes, lane: +el.dataset.lane, l: Math.round(r.left), r: Math.round(r.right) }; })""")
        parP = [x for x in rowsP if x['lanes'] == 2]
        R.ok('HB05.09 일부 겹침(07:40·60분, 밀기 켬): 뒤 일정 밀림 안내·겹침 예고 · 기상과 30분 병렬 · 뒤 일정 겹침 0',
             ('밀려요' in h_part or '겹쳐요' in h_part) and '기상 & 씻기, 아침 식사' in h_part and len(overlaps_of(scP)) == 1 and overlaps_of(scP)[0][2] == 30 and len(parP) == 2 and len(rowsP) == 22 and all(x['r'] <= y['l'] for x, y in [(sorted(parP, key=lambda z: z['lane'])[0], sorted(parP, key=lambda z: z['lane'])[1])]),
             (h_part[:120], overlaps_of(scP), [(x['lane'], x['l'], x['r']) for x in parP], len(rowsP)))
        R.ok('HB05.10 콘솔·페이지 오류 0 (HB-05 부분 겹침)', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        try: ctx.close()
        except Exception: pass

    finally:
        try: br.close()
        except Exception: pass


def sec_hb06(pw):
    br = launch(pw, ARGS)
    try:
        # ═══════════════════ HB-06 · 시작 시각을 앞당기면 시간순 재정렬 · 과도 확장·겹침 없음 ═══════════════════
        ctx, pg, errs = goto_clock(br, h=9, mi=10)
        sc0 = sched(pg)
        math0 = sum(b['dur'] for b in sc0 if b['tag'] == '수학')
        open_card(pg, '방 정리 & 책상 청소')
        pg.evaluate("(hm) => HB.setEditStart(hm)", '06:30'); pg.wait_for_timeout(200)
        hint6 = pg.inner_text('#editOverlap')
        pg.click('#editSave'); pg.wait_for_timeout(450)
        sc6 = sched(pg)
        order = [(b['title'], b['start'], b['dur']) for b in sc6[:4]]
        R.ok('HB06.01 08:10→06:30 저장: 시작 시각 순서로 재삽입(방 정리 06:30 → 기상 07:30 → 연산 08:25 → 개념 09:05)',
             order[0][0] == '방 정리 & 책상 청소' and order[0][1:] == (390, 15) and order[1][0] == '기상 & 씻기, 아침 식사' and order[1][1:] == (450, 40) and order[2][0] == '연산 워밍업' and order[2][1:] == (505, 40) and order[3][0] == '수학 개념·원리 탐구' and order[3][1] == 545,
             order)
        R.ok('HB06.02 연산 워밍업 과도 확장 없음(40분 유지·기상과 겹침 0) · 전체 겹침 0 · 과목별 총 시간 그대로',
             sc6[2]['dur'] == 40 and len(overlaps_of(sc6)) == 0 and sum(b['dur'] for b in sc6 if b['tag'] == '수학') == math0,
             (sc6[2]['dur'], overlaps_of(sc6), sum(b['dur'] for b in sc6 if b['tag'] == '수학'), math0))
        R.ok('HB06.03 수학 총 시간 5시간 10분 유지 · 공부 블록 합계 유지', sum(b['dur'] for b in sc6 if b['tag'] == '수학') == math0 and pg.inner_text('#mathTotal').strip() == '5시간 10분', (sum(b['dur'] for b in sc6 if b['tag'] == '수학'), pg.inner_text('#mathTotal')))
        titles6 = card_titles(pg)
        gaps6 = pg.eval_on_selector_all('.gap-chip', 'els => els.map(e => e.textContent)')
        R.ok('HB06.04 카드 순서도 시간순 · 첫 빈 구간 “여유 45분 · 06:45–07:30” 정확', titles6[0] == '방 정리 & 책상 청소' and titles6[1] == '기상 & 씻기, 아침 식사' and any('45분' in g and '06:45' in g and '07:30' in g for g in gaps6), (titles6[:3], gaps6[:3]))
        pg.screenshot(path=str(SHOTS / 'v7-hb06-earlier-sorted.png'))
        pg.click('#undoBtn'); pg.wait_for_timeout(350)
        scU = sched(pg)
        R.ok('HB06.05 되돌리기 → 원래 순서·시각 100% 복원', norm(scU) == norm(sc0) and scU[1]['title'] == '방 정리 & 책상 청소' and scU[1]['start'] == 490, (scU[1]['title'], scU[1]['start'], scU[1]['dur']))
        # 뒤로 옮기기: 기상 07:30 → 10:00 (밀기 켬) — 기존 항목 빼서 새 시각에 재삽입 + 뒤 일정 밀림 + 겹침 0
        open_card(pg, '기상 & 씻기, 아침 식사'); pg.evaluate("(hm) => HB.setEditStart(hm)", '10:00'); pg.wait_for_timeout(200)
        hintLater = pg.inner_text('#editOverlap')
        pg.click('#editSave'); pg.wait_for_timeout(450)
        scL = sched(pg)
        sortedL = all(scL[i]['start'] <= scL[i+1]['start'] for i in range(len(scL)-1))
        R.ok('HB06.06 뒤로 옮기기(기상 07:30→10:00): 시간순 유지 · 겹침 0 · 과목 총 시간 그대로 · 밀림 예고', sortedL and len(overlaps_of(scL)) == 0 and sum(b['dur'] for b in scL if b['tag'] == '수학') == math0 and '밀려요' in hintLater, (sortedL, overlaps_of(scL)[:2], hintLater[:120]))
        R.ok('HB06.07 뒤로 옮긴 기상이 10:00 자리에(연산 뒤, 개념 앞) · 개념은 밀려남', next((i for i, b in enumerate(scL) if b['title'] == '기상 & 씻기, 아침 식사'), -1) == 2 and scL[2]['start'] == 600 and scL[3]['title'].startswith('수학 개념·원리 탐구') and scL[3]['start'] >= 640, [(b['title'], b['start']) for b in scL[:6]])
        pg.click('#undoBtn'); pg.wait_for_timeout(300)
        R.ok('HB06.08 되돌리기 → 원상복구', norm(sched(pg)) == norm(sc0), '')
        R.ok('HB06.09 콘솔·페이지 오류 0 (HB-06)', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        try: ctx.close()
        except Exception: pass

    finally:
        try: br.close()
        except Exception: pass


def sec_hb07(pw):
    # v6(이전 정상) → v7(새 버전) 로컬 전환 서버. fail_file 이 있으면 새 버전에서 그 파일만 503.
    STATE = {'src': OLD_DIR, 'fail': ''}

    class Srv(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            path = urlsplit(self.path).path
            if not path.startswith('/happystudy/haru-block/') or '..' in path:
                return self.send_error(404)
            name = path[len('/happystudy/haru-block/'):] or 'index.html'
            src = STATE['src']
            if STATE['fail'] and name == STATE['fail'] and src == NEW_DIR:
                return self.send_error(503)
            f = src / name
            if not f.is_file(): return self.send_error(404)
            out = f.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', mimetypes.guess_type(name)[0] or 'application/octet-stream')
            self.send_header('Content-Length', str(len(out)))
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers(); self.wfile.write(out)

    sw_srv = ThreadingHTTPServer(('127.0.0.1', 0), Srv)
    threading.Thread(target=sw_srv.serve_forever, daemon=True).start()
    SW_URL = 'http://127.0.0.1:%d/happystudy/haru-block/' % sw_srv.server_port

    def sw_ctx():
        c = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        c.add_init_script(NOAUDIO)
        p = c.new_page()
        errs = []
        p.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
        return c, p, errs

    def cache_keys(p):
        return p.evaluate("async () => await caches.keys()")

    def wait_caches(p, pred, timeout=15):
        t0 = time.time()
        while time.time() - t0 < timeout:
            keys = p.evaluate("async () => await caches.keys()")
            if pred(keys): return keys
            p.wait_for_timeout(250)
        return p.evaluate("async () => await caches.keys()")

    br = launch(pw, ARGS)
    try:
        # (1) 정상 업그레이드: v6 → v7, 오프라인 기동 · 데이터 보존 · 옛 캐시 정리
        STATE.update({'src': OLD_DIR, 'fail': ''})
        c, p, errs = sw_ctx()
        p.goto(SW_URL); p.wait_for_function('!!navigator.serviceWorker.controller', timeout=15000); p.wait_for_timeout(300)
        p.locator('.block-card .card-main').first.click(); p.wait_for_selector('#editTitle')
        p.fill('#editTitle', '버전 전환 시험'); p.click('#editSave'); p.wait_for_timeout(250)
        p.locator('.block-card .check-btn').first.click(); p.wait_for_selector('.rate-sheet'); p.wait_for_timeout(150)
        p.click('.star-btn[data-stars="3"]'); p.wait_for_timeout(250)
        saved = p.evaluate("JSON.stringify(Object.entries(localStorage).filter(([k]) => /^hb:(sched|log)/.test(k)).sort())")
        k0 = cache_keys(p)
        R.ok('HB07.01 이전 버전(v8) 설치·제어 · 캐시 haru-block-v11', 'haru-block-v11' in k0 and 'haru-block-v12' not in k0, k0)
        STATE['src'] = NEW_DIR
        try:
            p.evaluate("async () => { const r = await navigator.serviceWorker.ready; await r.update(); }")
        except Exception:
            p.wait_for_timeout(200)
        wait_caches(p, lambda k: 'haru-block-v12' in k, 15)
        k1 = wait_caches(p, lambda k: 'haru-block-v12' in k and 'haru-block-v11' not in k, 12)
        p.wait_for_timeout(300)
        k1 = cache_keys(p)
        R.ok('HB07.02 정상 업그레이드: haru-block-v12 생성 · 옛 v6 캐시 정리', 'haru-block-v12' in k1 and 'haru-block-v11' not in k1, k1)
        c.set_offline(True)
        resp = p.reload(timeout=20000); p.wait_for_function('window.__hbReady === true', timeout=12000); p.wait_for_timeout(300)
        n_cards = p.locator('.block-card').count()
        body = p.inner_text('body')
        saved2 = p.evaluate("JSON.stringify(Object.entries(localStorage).filter(([k]) => /^hb:(sched|log)/.test(k)).sort())")
        R.ok('HB07.03 정상 업그레이드 뒤 오프라인 재실행 → v7(2.5)로 열림 · 21카드 · 수정 제목·별점 데이터 보존',
             resp.status == 200 and n_cards == 21 and '버전 전환 시험' in body and p.locator('.rate-chip').count() >= 1 and p.evaluate('HB.version') == '2.10' and saved == saved2,
             (resp.status, n_cards, p.evaluate('HB.version'), saved == saved2))
        c.set_offline(False)
        c.close()

        # (2) 부분 실패: 새 버전 app.js 503 → 설치 실패 · v6 캐시·워커 유지 · 오프라인 기동 가능
        STATE.update({'src': OLD_DIR, 'fail': ''})
        c, p, errs = sw_ctx()
        p.goto(SW_URL); p.wait_for_function('!!navigator.serviceWorker.controller', timeout=15000); p.wait_for_timeout(300)
        p.locator('.block-card .card-main').first.click(); p.wait_for_selector('#editTitle')
        p.fill('#editTitle', '장애 시험 제목'); p.click('#editSave'); p.wait_for_timeout(250)
        p.locator('.block-card .check-btn').first.click(); p.wait_for_selector('.rate-sheet'); p.wait_for_timeout(150)
        p.click('.star-btn[data-stars="3"]'); p.wait_for_timeout(250)
        saved = p.evaluate("JSON.stringify(Object.entries(localStorage).filter(([k]) => /^hb:(sched|log)/.test(k)).sort())")
        STATE.update({'src': NEW_DIR, 'fail': 'app.js'})
        try:
            p.evaluate("async () => { const r = await navigator.serviceWorker.ready; await r.update(); }")
        except Exception:
            pass
        p.wait_for_timeout(2500)
        k2 = cache_keys(p)
        reg = p.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); return { active: !!(r && r.active), installing: !!(r && r.installing), waiting: !!(r && r.waiting), script: r && r.active ? r.active.scriptURL : '' }; }")
        R.ok('HB07.04 app.js 503 동안: 새 캐시(v9) 만들지 않음 · 이전 캐시(v8) 그대로 · 이전 워커 활성 유지',
             'haru-block-v11' in k2 and 'haru-block-v12' not in k2 and reg['active'] and not reg['waiting'] and not reg['installing'],
             (k2, reg))
        c.set_offline(True)
        resp = p.reload(timeout=20000); p.wait_for_function('window.__hbReady === true', timeout=12000); p.wait_for_timeout(300)
        n_cards = p.locator('.block-card').count()
        body = p.inner_text('body')
        R.ok('HB07.05 실패 뒤 오프라인 새로고침 → 이전 백업 버전(v11 · 2.9) 그대로 열림 · 21카드 · “하루 블록 준비 중”에서 멈추지 않음 · 제목·별점 보존',
             resp.status == 200 and n_cards == 21 and '장애 시험 제목' in body and p.locator('.rate-chip').count() >= 1 and p.evaluate('HB.version') == '2.9' and '하루 블록 준비 중' not in body,
             (resp.status, n_cards, p.evaluate('HB.version'), '장애 시험 제목' in body))
        # 복구: 통신 회복 + 새 버전 정상 → 업그레이드 후 오프라인도 v7
        c.set_offline(False); STATE['fail'] = ''
        p.reload(); p.wait_for_function('window.__hbReady === true', timeout=12000); p.wait_for_timeout(500)
        try:
            p.evaluate("async () => { const r = await navigator.serviceWorker.ready; await r.update(); }")
        except Exception:
            pass
        wait_caches(p, lambda k: 'haru-block-v12' in k, 15)
        k3 = wait_caches(p, lambda k: 'haru-block-v12' in k and 'haru-block-v11' not in k, 12)
        p.wait_for_timeout(400)
        k3 = cache_keys(p)
        saved3 = p.evaluate("JSON.stringify(Object.entries(localStorage).filter(([k]) => /^hb:(sched|log)/.test(k)).sort())")
        c.set_offline(True)
        resp2 = p.reload(timeout=20000); p.wait_for_function('window.__hbReady === true', timeout=12000); p.wait_for_timeout(300)
        R.ok('HB07.06 복구 뒤 재업그레이드 → v7 캐시·오프라인 실행 · 기록 보존',
             'haru-block-v12' in k3 and 'haru-block-v11' not in k3 and resp2.status == 200 and p.evaluate('HB.version') == '2.10' and p.locator('.block-card').count() == 21 and saved == saved3 and '장애 시험 제목' in p.inner_text('body'),
             (k3, resp2.status, p.evaluate('HB.version'), saved == saved3))
        c.close()

        # (3) 각 필수 파일이 하나씩 503일 때도 이전 캐시 보존
        for fname in ['index.html', 'phrases.js', 'app.js', 'manifest.webmanifest', 'fonts/jua.woff']:
            STATE.update({'src': OLD_DIR, 'fail': ''})
            c, p, errs = sw_ctx()
            p.goto(SW_URL); p.wait_for_function('!!navigator.serviceWorker.controller', timeout=15000); p.wait_for_timeout(250)
            STATE.update({'src': NEW_DIR, 'fail': fname})
            try:
                p.evaluate("async () => { const r = await navigator.serviceWorker.ready; await r.update(); }")
            except Exception:
                pass
            p.wait_for_timeout(2200)
            keys = cache_keys(p)
            reg = p.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); return { active: !!(r && r.active), waiting: !!(r && r.waiting) }; }")
            c.set_offline(True)
            resp = None; ok = True
            try:
                resp = p.reload(timeout=20000)
                p.wait_for_function('window.__hbReady === true', timeout=12000)
            except Exception:
                ok = False
            body = p.inner_text('body') if ok else ''
            R.ok('HB07.07 필수 파일 실패(%s 503) → v8 캐시 유지 · v9 없음 · 오프라인 기동 정상' % fname,
                 'haru-block-v11' in keys and 'haru-block-v12' not in keys and reg['active'] and not reg['waiting'] and ok and resp is not None and resp.status == 200 and p.locator('.block-card').count() == 21 and '하루 블록 준비 중' not in body,
                 (keys, reg, resp.status if resp else None, ok))
            c.close()
    finally:
        try: br.close()
        except Exception: pass
        sw_srv.shutdown()


def sec_hb08(pw):
    br = launch(pw, ARGS)
    try:
        # ═══════════════════ HB-08 · 허용된 40자 제목에서도 320px 넘침 0 ═══════════════════
        LONG_KO = '길이가긴한글일정' * 5
        LONG_EN = 'A' * 40
        LONG_MIX = '수학abc개념원리def탐구길이가긴한글일정' + 'x' * 6
        assert len(LONG_KO) == 40 and len(LONG_EN) == 40
        for (w, h, mobile) in [(320, 568, True), (390, 844, True), (568, 320, True)]:
            ctx, pg, errs = goto_clock(br, h=5, mi=16, width=w, height=h, mobile=mobile)
            open_card(pg, '기상 & 씻기, 아침 식사'); pg.fill('#editTitle', LONG_KO); pg.click('#editSave'); pg.wait_for_timeout(350)
            pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(250)
            m = pg.evaluate("""() => { const de = document.documentElement; const tb = document.querySelector('#tabbar').getBoundingClientRect();
              const card = document.querySelector('.block-card.is-spotlight') || document.querySelector('.block-card');
              const t = document.querySelector('.block-card .card-title').getBoundingClientRect();
              const sm = card.querySelector('.spot-meta') || card.querySelector('.card-foot');
              const rc = document.querySelector('#ruleChip').getBoundingClientRect();
              const cr = card.getBoundingClientRect();
              return { sw: de.scrollWidth, cw: de.clientWidth, iw: innerWidth, tbw: Math.round(tb.width), tbr: Math.round(tb.right), titleR: Math.round(t.right), titleH: Math.round(t.height), spotMetaR: Math.round(sm.getBoundingClientRect().right), spotMetaH: Math.round(sm.getBoundingClientRect().height), spotR: Math.round(cr.right), chipR: Math.round(rc.right), chipL: Math.round(rc.left) }; }""")
            R.ok('HB08.01 %dx%d 첫 카드 40자 한글 → 문서 폭=화면 폭 · 하단 탭 화면 안 · 카드·스포트라이트 안내·규칙 칩 모두 줄바꿈(넘침 0)' % (w, h),
                 m['sw'] == w and m['cw'] == w and m['tbw'] == w and m['tbr'] <= w and m['titleR'] <= w and m['titleH'] >= 32 and m['spotMetaR'] <= m['spotR'] + 1 and m['spotMetaH'] >= 18 and m['chipR'] <= w and m['chipL'] >= 0,
                 m)
            # 다섯 번째 카드도 동일 + 탭 터치 성공
            open_card_id = open_card(pg, '물·스트레칭 & 눈 휴식'); pg.fill('#editTitle', LONG_MIX); pg.click('#editSave'); pg.wait_for_timeout(350)
            pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(250)
            m2 = pg.evaluate("""() => { const de = document.documentElement; const t = [...document.querySelectorAll('.block-card .card-title')][4].getBoundingClientRect(); return { sw: de.scrollWidth, iw: innerWidth, r: Math.round(t.right), h: Math.round(t.height) }; }""")
            pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(250)
            tabOk = pg.evaluate('HB.S.tab') == 'timer'
            pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(200)
            R.ok('HB08.02 %dx%d 다섯 번째 카드 혼합 40자 → 넘침 0 · 하단 탭 5개 정상 동작' % (w, h),
                 m2['sw'] == w and m2['r'] <= w and m2['h'] >= (34 if w == 320 else 20) and tabOk and pg.eval_on_selector_all('#tabbarInner .tab-btn', 'e=>e.length') == 5,
                 (m2, tabOk))
            if w == 320: pg.screenshot(path=str(SHOTS / 'v7-hb08-320-first-long.png'), full_page=False)
            # 막대 보기·대기화면에서도 넘침 0
            if w == 320:
                pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
                mb = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, blocks: document.querySelectorAll('#tl .tl-block').length })")
                R.ok('HB08.03 320 막대 보기에서도 문서 폭 320 · 긴 제목 블록 정상 표시', mb['sw'] == 320 and mb['blocks'] == 21, mb)
                pg.screenshot(path=str(SHOTS / 'v7-hb08-320-bar.png'))
                pg.go_back(); pg.wait_for_timeout(450)
                pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(300)
                ms = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, next: document.querySelector('.stand-next') ? document.querySelector('.stand-next').getBoundingClientRect().right : 0 })")
                R.ok('HB08.04 320 대기화면 긴 제목에도 문서 폭 320', ms['sw'] == 320 and ms['next'] <= 320, ms)
            R.ok('HB08.05 %dx%d 콘솔·페이지 오류 0' % (w, h), len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
            try: ctx.close()
            except Exception: pass

        # 영문 연속 40자
        ctx, pg, errs = goto_clock(br, h=5, mi=16, width=320, height=568)
        open_card(pg, '기상 & 씻기, 아침 식사'); pg.fill('#editTitle', LONG_EN); pg.click('#editSave'); pg.wait_for_timeout(350)
        pg.reload(); pg.wait_for_function('window.__hbReady === true'); pg.wait_for_timeout(250)
        me = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, r: Math.round(document.querySelector('.block-card .card-title').getBoundingClientRect().right), chip: Math.round(document.querySelector('#ruleChip').getBoundingClientRect().right), head: Math.round(document.querySelector('.sched-head').getBoundingClientRect().right) })")
        R.ok('HB08.06 320 영문 연속 40자 → 문서 폭 320 · 카드·규칙 칩 넘침 0', me['sw'] == 320 and me['r'] <= 320 and me['chip'] <= 320 and me['head'] <= 320, me)
        pg.screenshot(path=str(SHOTS / 'v7-hb08-320-english.png'))
        try: ctx.close()
        except Exception: pass

    finally:
        try: br.close()
        except Exception: pass


with sync_playwright() as pw:
    for fn in [sec_hb01, sec_hb02, sec_hb03, sec_hb04, sec_hb05, sec_hb06, sec_hb07, sec_hb08]:
        if len(sys.argv) > 1 and fn.__name__ not in sys.argv[1:]:
            continue
        for attempt in range(5):
            mark = len(R.results)
            try:
                fn(pw)
                break
            except Exception as e:
                msg = str(e)
                print('SECTION RETRY', fn.__name__, attempt, msg[:900].replace('\n', ' '))
                del R.results[mark:]
                try: time.sleep(3)
                except Exception: pass
                if attempt == 4:
                    R.err(fn.__name__ + ' section crashed repeatedly', msg[:200])


print()
p, t = R.summary()
with open(HERE / 'results-v7-hb.json', 'w') as f:
    json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
httpd.shutdown()
