# -*- coding: utf-8 -*-
"""하루 블록 (Haru Block) v1 — 메인 기능 검증 (일정·프리셋·편집·Ripple·Undo·드래그·시간표 막대·타이머·잔소리·대기화면)."""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()

def wait_ready(pg):
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(120)

def goto_clock(br, y=2026, mo=12, d=22, h=9, mi=10, s=0, **kw):
    ctx, pg, errs = new_page(br, **kw)
    pg.clock.install(time=datetime.datetime(y, mo, d, h, mi, s, tzinfo=KST))
    goto_retry(pg, URL)
    wait_ready(pg)
    return ctx, pg, errs

def goto_real(br, **kw):
    ctx, pg, errs = new_page(br, **kw)
    goto_retry(pg, URL)
    wait_ready(pg)
    return ctx, pg, errs

def gate_solve(pg):
    q = pg.inner_text('.gate-expr')
    nums = [int(x) for x in re.findall(r'\d+', q)]
    ans = str(nums[0] * nums[1])
    for ch in ans:
        pg.click('.gate-key[data-k="%s"]' % ch)
    pg.click('.gate-key[data-k="ok"]')
    pg.wait_for_timeout(120)

def unlock_guard(pg):
    """잔소리 탭에서 보호자 잠금 해제"""
    if pg.query_selector('#lockChip') and 'open' not in (pg.get_attribute('#lockChip', 'class') or ''):
        pg.click('#lockChip')
        pg.wait_for_selector('.gate-expr')
        gate_solve(pg)

def card_titles(pg):
    return pg.eval_on_selector_all('#schedBody .block-card .card-title', 'els => els.map(e => e.textContent)')

def card_times(pg):
    return pg.eval_on_selector_all('#schedBody .block-card .card-time', 'els => els.map(e => e.textContent.trim())')

def sched(pg, mode=None):
    return pg.evaluate('(m) => HB.getSched(m || HB.S.mode)', mode)

MEDIA_ARGS = ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required']
br = None
def reboot(pw):
    global br
    try: br.close()
    except Exception: pass
    time.sleep(1.0)
    br = launch(pw, MEDIA_ARGS)

with sync_playwright() as pw:
    br = launch(pw, MEDIA_ARGS)

    # ═══════════ 1. 기본 화면 · 기본 일과(수학 5시간 10분) · 모드 4개 · 프리셋 3개 ═══════════
    ctx, pg, errs = goto_real(br)
    R.ok('1.01 페이지 로드 · __hbReady', pg.evaluate('window.__hbReady === true'))
    R.ok('1.02 제목', pg.title() == '잔소리 스케줄러: 자기주도시간표·타임타이머·목소리알람', pg.title())
    modes = pg.eval_on_selector_all('#modeRow .mode-btn', 'els => els.map(e => e.textContent.trim())')
    R.ok('1.03 상단 모드 4개 (홈스쿨링·방학·학기 중·주말)', len(modes) == 4 and all(k in ''.join(modes) for k in ['홈스쿨링', '방학', '학기 중', '주말']), modes)
    R.ok('1.04 첫 화면 기본 = 홈스쿨링', pg.get_attribute('#modeRow .mode-btn.active', 'data-mode') == 'homeschool')
    tabs = pg.eval_on_selector_all('#tabbarInner .tab-btn', 'els => els.map(e => e.getAttribute("data-tab"))')
    R.ok('1.05 하단 탭 (일정·타이머·잔소리·가족·대기화면)', tabs == ['schedule', 'timer', 'nag', 'family', 'stand'], tabs)
    R.ok('1.06 오늘 수학 집중 = 5시간 10분', pg.inner_text('#mathTotal').strip() == '5시간 10분', pg.inner_text('#mathTotal'))
    R.ok('1.07 수학 막대 5조각', pg.eval_on_selector_all('#mathBar .math-seg', 'els => els.length') == 5)
    foot = pg.inner_text('#mathFoot')
    R.ok('1.08 수학 5블록 · 공부 합계 8시간 20분', '수학 5블록' in foot and '공부 블록 합계 8시간 20분' in pg.inner_text('.math-foot'), foot + ' | ' + pg.inner_text('.math-foot'))
    titles = card_titles(pg)
    R.ok('1.09 기본 추천 일과 21블록', len(titles) == 21, len(titles))
    sc = sched(pg)
    math_sum = sum(b['dur'] for b in sc if b['tag'] == '수학')
    study_sum = sum(b['dur'] for b in sc if b['tag'] in ('수학', '국어', '영어', '한문', '다개국어', '음악', '독서'))
    R.ok('1.10 수학 합계 310분 (5시간 10분)', math_sum == 310, math_sum)
    R.ok('1.11 총 공부 500분 (8시간 20분)', study_sum == 500, study_sum)
    R.ok('1.12 필수 과목 모두 포함 (한문·영어·다개국어·음악·운동·일기·독서·청소)',
         all(any(k in b['title'] for b in sc) for k in ['한문', '영어', '다개국어', '음악', '운동', '일기', '독서', '청소']))
    R.ok('1.13 추천 일과 버튼 · 정리 버튼 존재', bool(pg.query_selector('#presetBtn')) and bool(pg.query_selector('#menuBtn')))
    pg.screenshot(path=str(SHOTS / 'm01-schedule-top.png'))

    # 프리셋 3개
    pg.click('#presetBtn'); pg.wait_for_selector('.preset-card')
    pres_names = pg.eval_on_selector_all('.preset-card .preset-name b', 'els => els.map(e => e.textContent)')
    pres_stats = pg.eval_on_selector_all('.preset-card .preset-stats', 'els => els.map(e => e.textContent.trim())')
    R.ok('1.14 추천 일과 3가지 프리셋', len(pres_names) == 3 and '수학 5시간+ 올인원' in pres_names[0] and '표준 집중' in pres_names[1] and '여유형' in pres_names[2], pres_names)
    R.ok('1.15 프리셋 통계: 올인원 수학 5시간 10분', '수학 5시간 10분' in pres_stats[0], pres_stats[0])
    R.ok('1.16 프리셋 통계: 표준 수학 3시간 30분 · 공부 5시간', '수학 3시간 30분' in pres_stats[1] and '공부 5시간' in pres_stats[1], pres_stats[1])
    R.ok('1.17 프리셋 통계: 여유형 수학 2시간 55분 · 16블록', '수학 2시간 55분' in pres_stats[2] and '16블록' in pres_stats[2], pres_stats[2])
    pg.screenshot(path=str(SHOTS / 'm02-preset-sheet.png'))
    # 표준 집중 불러오기
    pg.click('.preset-card[data-preset="standard"]'); pg.wait_for_timeout(250)
    R.ok('1.18 표준 집중 불러오기 → 수학 3시간 30분', pg.inner_text('#mathTotal').strip() == '3시간 30분', pg.inner_text('#mathTotal'))
    R.ok('1.19 토스트 되돌리기 표시', pg.is_visible('#toast.show') and pg.inner_text('#toastAct') == '되돌리기', pg.inner_text('#toast'))
    pg.screenshot(path=str(SHOTS / 'm03-undo-toast.png'))
    pg.click('#toastAct'); pg.wait_for_timeout(250)
    R.ok('1.20 되돌리기 → 올인원 5시간 10분 복원', pg.inner_text('#mathTotal').strip() == '5시간 10분' and len(card_titles(pg)) == 21, pg.inner_text('#mathTotal'))
    # 여유형
    pg.click('#presetBtn'); pg.wait_for_selector('.preset-card'); pg.click('.preset-card[data-preset="relaxed"]'); pg.wait_for_timeout(250)
    R.ok('1.21 여유형 불러오기 → 16블록 · 2시간 55분', len(card_titles(pg)) == 16 and pg.inner_text('#mathTotal').strip() == '2시간 55분', (len(card_titles(pg)), pg.inner_text('#mathTotal')))
    pg.click('#toastAct'); pg.wait_for_timeout(250)
    R.ok('1.22 다시 되돌리기 → 21블록', len(card_titles(pg)) == 21)

    # 모드별 독립 일과
    pg.click('#modeRow [data-mode="semester"]'); pg.wait_for_timeout(250)
    R.ok('1.23 학기 중 모드 → 수학 1시간 30분', pg.inner_text('#mathTotal').strip() == '1시간 30분', pg.inner_text('#mathTotal'))
    pg.click('#modeRow [data-mode="weekend"]'); pg.wait_for_timeout(250)
    R.ok('1.24 주말 모드 → 수학 2시간 30분', pg.inner_text('#mathTotal').strip() == '2시간 30분', pg.inner_text('#mathTotal'))
    pg.click('#modeRow [data-mode="vacation"]'); pg.wait_for_timeout(250)
    vs = sched(pg)
    R.ok('1.25 방학 모드 → 07:30 기본 시작 · 수학 5시간 10분', vs[0]['start'] == 450 and pg.inner_text('#mathTotal').strip() == '5시간 10분', vs[0]['start'])
    pg.click('#modeRow [data-mode="homeschool"]'); pg.wait_for_timeout(200)

    # ═══════════ 2. 카드 편집 · Ripple Shift · Undo · 링크 팝업 · 추가/삭제 ═══════════
    # 연산 워밍업(3번째 카드) 편집
    card = pg.query_selector_all('#schedBody .block-card')[2]
    card.query_selector('.card-main').click(); pg.wait_for_selector('#editTitle')
    R.ok('2.01 카드 탭 → 빠른 편집 시트', pg.input_value('#editTitle') == '연산 워밍업', pg.input_value('#editTitle'))
    pg.screenshot(path=str(SHOTS / 'm04-edit-sheet.png'))
    pg.fill('#editTitle', '연산 워밍업 (집중)')
    pg.evaluate("(hm) => HB.setEditStart(hm)", '08:25')
    for _ in range(4): pg.click('#durPlus')
    pg.wait_for_timeout(100)
    R.ok('2.02 길이 +20분 → 60분 표시', pg.inner_text('#editDurTxt') == '1시간', pg.inner_text('#editDurTxt'))
    pg.click('#tagGrid [data-tagpick="수학"]')
    pg.click('#linkPicks [data-linkpick*="math-racing"]')
    pg.fill('#editMemo', '기초 속도 완벽하게!')
    R.ok('2.03 Ripple Shift 체크박스 기본 켜짐', pg.is_checked('#editRipple'))
    pg.click('#editSave'); pg.wait_for_timeout(300)
    sc = sched(pg)
    R.ok('2.04 저장: 제목·길이·메모 반영', sc[2]['title'] == '연산 워밍업 (집중)' and sc[2]['dur'] == 60 and sc[2]['memo'] == '기초 속도 완벽하게!', sc[2])
    R.ok('2.05 Ripple: 다음 블록 09:05→09:25, 취침 21:00→21:20', sc[3]['start'] == 565 and sc[-1]['start'] == 1280, (sc[3]['start'], sc[-1]['start']))
    R.ok('2.06 수학 합계 5시간 30분으로 자동 합산', pg.inner_text('#mathTotal').strip() == '5시간 30분', pg.inner_text('#mathTotal'))
    R.ok('2.07 편집 후 Undo 토스트', pg.is_visible('#toast.show') and '고쳤어요' in pg.inner_text('#toastMsg'), pg.inner_text('#toast'))
    pg.click('#toastAct'); pg.wait_for_timeout(250)
    sc = sched(pg)
    R.ok('2.08 되돌리기 → 원래 일과 복원', sc[2]['title'] == '연산 워밍업' and sc[2]['dur'] == 40 and sc[3]['start'] == 545 and sc[-1]['start'] == 1260, (sc[2]['title'], sc[2]['dur'], sc[3]['start'], sc[-1]['start']))

    # Ripple OFF: 겹쳐도 뒤 블록 안 밀림
    c2 = pg.query_selector_all('#schedBody .block-card')[2]
    c2.query_selector('.card-main').click(); pg.wait_for_selector('#editTitle')
    pg.uncheck('#editRipple')
    for _ in range(4): pg.click('#durPlus')
    pg.click('#editSave'); pg.wait_for_timeout(250)
    sc = sched(pg)
    R.ok('2.09 Ripple 끔 → 뒤 일정 그대로 (09:05 유지)', sc[2]['dur'] == 60 and sc[3]['start'] == 545, (sc[2]['dur'], sc[3]['start']))
    pg.click('#toastAct'); pg.wait_for_timeout(250)
    # 다시 Ripple 켜 두기
    c2 = pg.query_selector_all('#schedBody .block-card')[0]
    c2.query_selector('.card-main').click(); pg.wait_for_selector('#editTitle')
    pg.check('#editRipple'); pg.click('#editSave'); pg.wait_for_timeout(200)
    # title unchanged → save with same data; check settings ripple true
    R.ok('2.10 Ripple 설정 다시 켜짐', pg.evaluate('HB.settings.ripple') is True)

    # 학습 링크 팝업
    lb = pg.query_selector_all('#schedBody .block-card')[2].query_selector('.link-btn')
    lb.click(); pg.wait_for_selector('#linkOpen')
    R.ok('2.11 학습 링크 팝업: 매쓰 드릴 레이싱 100', '매쓰 드릴 레이싱 100' in pg.inner_text('.link-modal') and 'math-racing' in pg.get_attribute('#linkOpen', 'href'), pg.get_attribute('#linkOpen', 'href'))
    pg.screenshot(path=str(SHOTS / 'm05-link-popup.png'))
    pg.click('.sheet [data-mclose]'); pg.wait_for_timeout(150)
    # 한문 링크 확인
    hanja_card = [c for c in pg.query_selector_all('#schedBody .block-card') if '한문' in c.inner_text()][0]
    R.ok('2.12 한문 블록 링크 = 한자 아지트', 'hanja-chinese' in (hanja_card.query_selector('.link-btn') and hanja_card.query_selector('.link-btn').get_attribute('data-act') is not None and pg.evaluate("(() => { const b=HB.getSched().find(x=>x.title.includes('한문')); return b.link; })()") or ''), pg.evaluate("HB.getSched().find(x => x.title.includes('한문')).link"))

    # 블록 추가
    pg.click('#addBtn'); pg.wait_for_selector('#editTitle')
    pg.fill('#editTitle', '수학 퍼즐 보너스')
    pg.evaluate("(hm) => HB.setEditStart(hm)", '20:30')
    pg.click('#tagGrid [data-tagpick="수학"]')
    pg.click('#durChips [data-dur="25"]')
    pg.click('#editSave'); pg.wait_for_timeout(250)
    sc = sched(pg)
    nb = [b for b in sc if b['title'] == '수학 퍼즐 보너스']
    R.ok('2.13 블록 추가 (22블록 · 수학 5시간 35분)', len(sc) == 22 and len(nb) == 1 and nb[0]['start'] == 1230 and pg.inner_text('#mathTotal').strip() == '5시간 35분', (len(sc), nb[:1], pg.inner_text('#mathTotal')))
    pg.click('#toastAct'); pg.wait_for_timeout(200)
    R.ok('2.14 추가 되돌리기 → 21블록', len(sched(pg)) == 21 and len(card_titles(pg)) == 21)
    # 블록 삭제
    pg.query_selector_all('#schedBody .block-card')[1].query_selector('.card-main').click(); pg.wait_for_selector('#editDelete')
    pg.click('#editDelete'); pg.wait_for_timeout(250)
    R.ok('2.15 블록 삭제 → 20블록', len(sched(pg)) == 20 and '방 정리 & 책상 청소' not in card_titles(pg))
    pg.click('#toastAct'); pg.wait_for_timeout(200)
    R.ok('2.16 삭제 되돌리기 → 21블록', len(sched(pg)) == 21 and '방 정리 & 책상 청소' in card_titles(pg))

    # ═══════════ 3. 정리 ⋯ 메뉴: 시작 시간 일괄 이동 · 초기화(보호자 잠금) ═══════════
    pg.click('#menuBtn'); pg.wait_for_selector('.menu-block')
    pg.screenshot(path=str(SHOTS / 'm06-menu-sheet.png'))
    pg.click('[data-shift="-30"]'); pg.wait_for_timeout(250)
    sc = sched(pg)
    R.ok('3.01 시작 30분 앞당기기 → 첫 블록 07:00, 전체 -30분', sc[0]['start'] == 420 and sc[-1]['start'] == 1230, (sc[0]['start'], sc[-1]['start']))
    pg.click('[data-shift="30"]'); pg.wait_for_timeout(200)
    sc = sched(pg)
    R.ok('3.02 +30분 → 첫 블록 07:30 복귀', sc[0]['start'] == 450, sc[0]['start'])
    pg.click('[data-shift="-10"]'); pg.wait_for_timeout(200)
    R.ok('3.03 -10분 → 첫 블록 07:20 (더 이른 시간 자유)', sched(pg)[0]['start'] == 440)
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(150)
    pg.click('#toastAct'); pg.wait_for_timeout(200)
    R.ok('3.04 되돌리기 → 07:30', sched(pg)[0]['start'] == 450)
    # 05:30으로 당겨 00~24 범위 전환은 bar 테스트에서

    # 일과 초기화 (게이트)
    pg.click('#menuBtn'); pg.wait_for_selector('#menuReset')
    pg.click('#menuReset'); pg.wait_for_selector('.gate-expr')
    R.ok('3.05 일과 초기화 → 보호자 곱셈 잠금 게이트', pg.is_visible('.gate-sheet'))
    q = pg.inner_text('.gate-expr'); nums = [int(x) for x in re.findall(r'\d+', q)]
    for ch in str(nums[0] * nums[1] + 1): pg.click('.gate-key[data-k="%s"]' % ch)
    pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(150)
    R.ok('3.06 틀린 답 → 잠금 유지 · 안내 문구', pg.is_visible('.gate-sheet') and '다시' in pg.inner_text('.gate-err'), pg.inner_text('.gate-err'))
    gate_solve(pg)
    pg.wait_for_timeout(300)
    R.ok('3.07 맞는 답 → 잠금 해제 · 초기화 실행', not pg.is_visible('.gate-sheet') and len(sched(pg)) == 21 and pg.evaluate("sessionStorage.getItem('hb:unlockedUntil') !== '0'"))
    R.ok('3.08 초기화 후 토스트 되돌리기', pg.is_visible('#toast.show'))

    # ═══════════ 4. 완료 체크 · 3단계 별점 · 스티커 · 칭찬 ═══════════
    c0 = pg.query_selector_all('#schedBody .block-card')[0]
    c0.query_selector('.check-btn').click(); pg.wait_for_selector('.rate-sheet')
    R.ok('4.01 완료 체크 → 별점 시트', '기상 & 씻기, 아침 식사 완료!' in pg.inner_text('.rate-title'), pg.inner_text('.rate-title'))
    R.ok('4.02 3단계 별점 버튼 · 스티커 이름', pg.eval_on_selector_all('.star-btn', 'els => els.length') == 3 and '🌱' in pg.inner_text('.stars-row') and '😊' in pg.inner_text('.stars-row') and '🏆' in pg.inner_text('.stars-row'))
    pg.screenshot(path=str(SHOTS / 'm07-rating-sheet.png'))
    pg.click('.star-btn[data-stars="3"]'); pg.wait_for_timeout(250)
    log = pg.evaluate("HB.getLog()")
    first_id = sched(pg)[0]['id']
    R.ok('4.03 별점 3개 · 트로피 스티커 저장', log.get(first_id, {}).get('stars') == 3 and log[first_id].get('sticker') == '🏆', log.get(first_id))
    c0 = pg.query_selector_all('#schedBody .block-card')[0]
    R.ok('4.04 카드 완료 표시 · 별점 칩(★★★ 🏆)', 'done' in c0.get_attribute('class') and '★★★' in c0.query_selector('.rate-chip').inner_text() and '🏆' in c0.query_selector('.rate-chip').inner_text(), c0.query_selector('.rate-chip').inner_text())
    R.ok('4.05 칭찬 멘트 TTS 호출', '기상 완료' in (pg.evaluate('window.__hbLastSpoken && window.__hbLastSpoken.text') or ''), pg.evaluate('window.__hbLastSpoken'))
    R.ok('4.06 축하 컨페티 표시', pg.eval_on_selector_all('#confettiLayer .confetti-piece', 'els => els.length') > 0)
    # 수학 블록 완료 → 수학 진행 반영
    math_card = [c for c in pg.query_selector_all('#schedBody .block-card') if '연산 워밍업' in c.inner_text()][0]
    math_card.query_selector('.check-btn').click(); pg.wait_for_selector('.rate-sheet'); pg.click('#rateSkip'); pg.wait_for_timeout(200)
    R.ok('4.07 수학 블록 완료 → 막대 1조각 완료 · 수학 1블록 완료', pg.eval_on_selector_all('#mathBar .math-seg.done', 'els => els.length') == 1 and '1블록 완료' in pg.inner_text('#mathFoot'), pg.inner_text('#mathFoot'))
    # 완료 취소
    math_card = [c for c in pg.query_selector_all('#schedBody .block-card') if '연산 워밍업' in c.inner_text()][0]
    math_card.query_selector('.check-btn').click(); pg.wait_for_timeout(200)
    R.ok('4.08 완료 다시 누르면 취소', pg.eval_on_selector_all('#mathBar .math-seg.done', 'els => els.length') == 0 and '취소' in pg.inner_text('#toastMsg'), pg.inner_text('#toastMsg'))

    # ═══════════ 5. 카드 순서 드래그 (⠿ 손잡이 · 시간 미리보기) ═══════════
    before = sched(pg)
    cards = pg.query_selector_all('#schedBody .block-card')
    # 3번째(연산 워밍업)를 2번째(방 정리) 위로
    h = cards[2].query_selector('.drag-handle')
    # v9: 맨 위에 디데이·도구·할 일 카드가 생겨 고정 scrollTo(0,380) 대신 손잡이를 화면 가운데로 데려온다
    pg.evaluate('(el) => el.scrollIntoView({block: "center"})', h); pg.wait_for_timeout(300)
    hb = h.bounding_box(); cb1 = cards[1].bounding_box(); cb2 = cards[2].bounding_box()
    sx, sy = hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2
    c1mid = cb1['y'] + cb1['height'] / 2; c2mid = cb2['y'] + cb2['height'] / 2
    up = (c2mid - c1mid) + 34
    pg.mouse.move(sx, sy); pg.mouse.down()
    pg.mouse.move(sx, sy - 24, steps=4); pg.wait_for_timeout(140)
    ghost_show = pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')")
    ghost_text = pg.inner_text('#dragGhost')
    pg.mouse.move(sx, sy - up, steps=8); pg.wait_for_timeout(200)
    ghost_text2 = pg.inner_text('#dragGhost')
    pg.screenshot(path=str(SHOTS / 'm08-drag-preview.png'))
    pg.mouse.up(); pg.wait_for_timeout(350)
    after = sched(pg)
    titles2 = card_titles(pg)
    R.ok('5.01 드래그 중 손가락 위 시간 미리보기 표시', ghost_show and re.search(r'\d\d:\d\d – \d\d:\d\d · ', ghost_text) is not None, ghost_text)
    R.ok('5.02 미리보기 시간이 08:10 – 08:50 으로 계산됨', '08:10 – 08:50' in ghost_text2, ghost_text2)
    R.ok('5.03 드롭 → 순서 변경 (연산 워밍업이 2번째)', titles2[1] == '연산 워밍업' and titles2[2] == '방 정리 & 책상 청소', titles2[:4])
    R.ok('5.04 재배치 후 시간 재계산 (연산 08:10–08:50, 방정리 08:50–09:05)', after[1]['start'] == 490 and after[1]['dur'] == 40 and after[2]['start'] == 530 and after[2]['dur'] == 15, (after[1], after[2]))
    R.ok('5.05 순서 변경 Undo 토스트', pg.is_visible('#toast.show') and '순서' in pg.inner_text('#toastMsg'), pg.inner_text('#toastMsg'))
    pg.click('#toastAct'); pg.wait_for_timeout(250)
    back = sched(pg)
    R.ok('5.06 되돌리기 → 원래 순서·시간', back[1]['title'] == '방 정리 & 책상 청소' and back[2]['title'] == '연산 워밍업' and back[2]['start'] == 505 and back[3]['start'] == 545)

    # ═══════════ 6. 시간표 막대 보기 · 길이 조절 · 범위 전환 ═══════════
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(100)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(450)
    R.ok('6.01 범위 기본 06:00 – 22:00', pg.inner_text('.range-chip').strip() == '06:00 – 22:00', pg.inner_text('.range-chip'))
    R.ok('6.02 막대 블록 21개 + 길이 손잡이 21개', pg.eval_on_selector_all('.tl-block', 'els => els.length') == 21 and pg.eval_on_selector_all('.len-handle', 'els => els.length') == 21)
    R.ok('6.03 지금 표시선 · 시간 눈금', pg.eval_on_selector_all('.tl-hour', 'els => els.length') >= 8, pg.eval_on_selector_all('.tl-hour', 'els => els.length'))
    # 연산 워밍업 길이 늘리기 (ripple ON)
    blocks = pg.query_selector_all('.tl-block')
    idx_y = [i for i, b in enumerate(blocks) if '연산 워밍업' in b.inner_text()][0]
    blk = blocks[idx_y]
    pg.evaluate('(el) => el.scrollIntoView({block: "center"})', blk); pg.wait_for_timeout(250)
    lh = blk.query_selector('.len-handle'); lb = lh.bounding_box()
    sx, sy = lb['x'] + lb['width'] / 2, lb['y'] + lb['height'] / 2
    pg.mouse.move(sx, sy); pg.mouse.down()
    pg.mouse.move(sx, sy + 22, steps=4); pg.wait_for_timeout(160)
    gl = pg.inner_text('#dragGhost'); glshow = pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')")
    pg.screenshot(path=str(SHOTS / 'm09-bar-resize.png'))
    pg.mouse.move(sx, sy + 32, steps=4); pg.wait_for_timeout(160)
    gl2 = pg.inner_text('#dragGhost')
    pg.mouse.up(); pg.wait_for_timeout(350)
    sc = sched(pg)
    R.ok('6.04 길이 드래그 미리보기 표시', glshow and re.search(r'\d\d:\d\d – \d\d:\d\d', gl) is not None, gl)
    R.ok('6.05 +20분 → 연산 워밍업 08:25–09:25 (60분)', sc[2]['dur'] == 60 and sc[2]['start'] == 505, (sc[2]['dur'], sc[3]['start']))
    R.ok('6.06 Ripple 켜짐 → 다음 블록 +20분 (09:05→09:25)', sc[3]['start'] == 565, sc[3]['start'])
    R.ok('6.07 길이 변경 토스트 · 되돌리기', pg.is_visible('#toast.show') and '길이' in pg.inner_text('#toastMsg'), pg.inner_text('#toastMsg'))
    pg.click('#toastAct'); pg.wait_for_timeout(300)
    R.ok('6.08 되돌리기 → 40분 원복', sched(pg)[2]['dur'] == 40 and sched(pg)[3]['start'] == 545)
    # ripple 끄고 드래그 → 다음 블록 앞에서 멈춤
    pg.click('#rippleToggle'); pg.wait_for_timeout(100)
    R.ok('6.09 뒤 일정 밀기 끄기', '꺼짐' in pg.inner_text('#rippleToggle') and pg.evaluate('HB.settings.ripple') is False)
    blocks = pg.query_selector_all('.tl-block')
    blk = [b for b in blocks if '연산 워밍업' in b.inner_text()][0]
    pg.evaluate('(el) => el.scrollIntoView({block: "center"})', blk); pg.wait_for_timeout(200)
    lh = blk.query_selector('.len-handle'); lb = lh.bounding_box()
    sx, sy = lb['x'] + lb['width'] / 2, lb['y'] + lb['height'] / 2
    pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move(sx, sy + 40, steps=5); pg.wait_for_timeout(140); pg.mouse.up(); pg.wait_for_timeout(350)
    sc = sched(pg)
    R.ok('6.10 밀기 끔 → 다음 블록 시작(09:05)에서 길이 제한 (40분 유지)', sc[2]['dur'] == 40 and sc[3]['start'] == 545, (sc[2]['dur'], sc[3]['start']))
    pg.click('#rippleToggle'); pg.wait_for_timeout(100)
    R.ok('6.11 뒤 일정 밀기 다시 켜기', pg.evaluate('HB.settings.ripple') is True)

    # 막대 블록 탭 → 편집 시트 → 05:30 시작 → 00:00~24:00 자동 전환
    blocks = pg.query_selector_all('.tl-block')
    blk = [b for b in blocks if '기상 & 씻기' in b.inner_text()][0]
    blk.query_selector('.tl-info').click(); pg.wait_for_selector('#editTitle')
    pg.evaluate("(hm) => HB.setEditStart(hm)", '05:30')
    pg.click('#editSave'); pg.wait_for_timeout(350)
    R.ok('6.12 06:00 이전 일정 → 범위 00:00 – 24:00 자동 전환', pg.inner_text('.range-chip').strip() == '00:00 – 24:00', pg.inner_text('.range-chip'))
    R.ok('6.13 첫 블록 05:30 저장', sched(pg)[0]['start'] == 330)
    pg.click('#toastAct'); pg.wait_for_timeout(300)
    R.ok('6.14 되돌리기 → 07:30 · 범위 06:00 – 22:00 복귀', sched(pg)[0]['start'] == 450 and pg.inner_text('.range-chip').strip() == '06:00 – 22:00', pg.inner_text('.range-chip'))
    pg.screenshot(path=str(SHOTS / 'm10-bar-view.png'))

    R.ok('1.99 콘솔 오류 0 (메인 일정 페이지)', len(errs) == 0, errs[:4])
    try: ctx.close()
    except Exception: pass
    reboot(pw)
    # ═══════════ 7. 타이머 (09:10 고정 시계) ═══════════
    ctx2, pg2, errs2 = goto_clock(br, h=9, mi=10)
    pg2.click('#tabbarInner [data-tab="timer"]'); pg2.wait_for_timeout(300)
    R.ok('7.01 현재 블록 기준 기본 선택 = 수학 개념·원리 탐구', pg2.inner_text('.timer-title') == '수학 개념·원리 탐구', pg2.inner_text('.timer-title'))
    R.ok('7.02 v12 원래 시간(기본): 실제 남은 1:05:00(09:10 · 수학 개념 09:05–10:15) · 원형 부채꼴 타이머 SVG', bool(pg2.query_selector('#ttWedge')) and re.match(r'^1:0[45]:[0-5]\d$', pg2.inner_text('#timerTime')) is not None, pg2.inner_text('#timerTime'))
    d_full = pg2.get_attribute('#ttWedge', 'd')
    R.ok('7.03 실제 남은 비율만큼 부채꼴 표시(가득 아님 · 0<비율<1)', ('119.99 16' not in d_full) and d_full.count('M') == 1, d_full[:60])
    pg2.screenshot(path=str(SHOTS / 'm11-timer-idle.png'))
    pg2.clock.run_for(5000); pg2.wait_for_timeout(120)
    R.ok('7.04 아무것도 안 눌러도 5초 뒤 1:04:5x · 집중하는 중 (실제 시계 동기화)', re.match(r'^1:04:5[0-9]$', pg2.inner_text('#timerTime')) is not None and '집중하는 중' in pg2.inner_text('#timerState'), pg2.inner_text('#timerTime'))
    R.ok('7.05 원래 시간 진행 중 버튼 라벨 = ⏸ 일시정지', '일시정지' in pg2.inner_text('#timerStart'), pg2.inner_text('#timerStart'))
    d_run = pg2.get_attribute('#ttWedge', 'd')
    R.ok('7.06 부채꼴이 줄어듦 (경로 변화)', d_run != d_full, d_run[:60])
    pg2.screenshot(path=str(SHOTS / 'm12-timer-running.png'))
    pg2.click('#timerPlus'); pg2.clock.run_for(1000); pg2.wait_for_timeout(100)
    R.ok('7.07 +5분 → 내 타이머 자동 전환 · 1:09:5x · 보정 배지', pg2.inner_text('#timerTime').startswith('1:09:5') and pg2.evaluate('HB.computeTimer().t.extra') == 300 and not pg2.evaluate("document.querySelector('#timerBadge').hidden"), pg2.inner_text('#timerTime'))
    pg2.click('#timerStart'); pg2.clock.run_for(4000); pg2.wait_for_timeout(100)
    t_paused = pg2.inner_text('#timerTime')
    pg2.clock.run_for(4000); pg2.wait_for_timeout(100)
    R.ok('7.08 일시정지 → 시간 멈춤', pg2.inner_text('#timerTime') == t_paused and '일시정지됨' in pg2.inner_text('#timerState'), (t_paused, pg2.inner_text('#timerTime')))
    pg2.click('#timerReset'); pg2.wait_for_timeout(120)
    R.ok('7.09 ↺ 처음부터 → 전체 길이 1:10:00 · 준비됐어요', pg2.inner_text('#timerTime') == '1:10:00' and '준비됐어요' in pg2.inner_text('#timerState'), pg2.inner_text('#timerTime'))
    # 다른 블록 선택
    pg2.click('#pickRow [data-pick]'); pg2.wait_for_timeout(150)
    first_pick = pg2.get_attribute('#pickRow .pick-chip', 'data-pick')
    pg2.click('#pickRow .pick-chip[data-pick="%s"]' % first_pick); pg2.wait_for_timeout(150)
    R.ok('7.10 블록 선택 → 그 블록 길이로 타이머 초기화', pg2.inner_text('.timer-title') == '기상 & 씻기, 아침 식사' and pg2.inner_text('#timerTime') == '40:00', (pg2.inner_text('.timer-title'), pg2.inner_text('#timerTime')))
    R.ok('7.11 다음 블록 안내 카드', '다음 블록' in pg2.inner_text('#nextGuide') and '방 정리 & 책상 청소' in pg2.inner_text('#nextGuide'), pg2.inner_text('#nextGuide'))
    # 타이머 종료 → 알림 → 완료 체크 → 별점 → 다음 블록으로
    pg2.click('#pickRow .pick-chip[data-pick="%s"]' % first_pick) if False else None
    # 활성 블록(수학 개념·원리 탐구)으로 다시 선택하고 길이를 5분으로 편집해 종료 시험
    cur_id = pg2.evaluate("HB.computeTimer().block.id")
    pg2.evaluate("HB.timerCmd('select', HB.getSched().find(b => b.title === '수학 개념·원리 탐구').id)")
    pg2.click('#tabbarInner [data-tab="schedule"]'); pg2.wait_for_timeout(250)
    cards2 = pg2.query_selector_all('#schedBody .block-card')
    c_idx = [i for i, c in enumerate(cards2) if '수학 개념·원리 탐구' in c.inner_text()][0]
    cards2[c_idx].query_selector('.card-main').click(); pg2.wait_for_selector('#editTitle')
    pg2.uncheck('#editRipple')
    for _ in range(13): pg2.click('#durMinus')
    pg2.wait_for_timeout(80)
    R.ok('7.12 길이 5분으로 편집', pg2.inner_text('#editDurTxt') == '5분', pg2.inner_text('#editDurTxt'))
    pg2.click('#editSave'); pg2.wait_for_timeout(250)
    pg2.click('#tabbarInner [data-tab="timer"]'); pg2.wait_for_timeout(250)
    R.ok('7.13 타이머가 새 5분에 맞춰짐', pg2.inner_text('#timerTime') == '05:00', pg2.inner_text('#timerTime'))
    pg2.click('#timerStart'); pg2.clock.run_for(5000); pg2.wait_for_timeout(100)
    R.ok('7.14 5분 타이머 시작 → 04:5x', re.match(r'^04:5[456]$', pg2.inner_text('#timerTime')) is not None, pg2.inner_text('#timerTime'))
    pg2.click('#timerDone'); pg2.wait_for_selector('.rate-sheet')
    R.ok('7.15 타이머 완료 체크 → 별점 시트', '수학 개념·원리 탐구 완료!' in pg2.inner_text('.rate-title'))
    pg2.click('.star-btn[data-stars="2"]'); pg2.wait_for_timeout(250)
    log2 = pg2.evaluate('HB.getLog()')
    done_id = pg2.evaluate("HB.getSched().find(b => b.title === '수학 개념·원리 탐구').id")
    R.ok('7.16 별점 2개 저장 · 다음 블록으로 타이머 이동', log2[done_id]['stars'] == 2 and pg2.inner_text('.timer-title') == '물·스트레칭 & 눈 휴식', (log2[done_id], pg2.inner_text('.timer-title')))
    # 종료 시나리오: 물·스트레칭은 15분 → 길이 그대로 두고 시작 후 15분 fast-forward
    pg2.click('#timerStart'); pg2.clock.run_for(15 * 60 * 1000 + 1500); pg2.wait_for_timeout(200)
    R.ok('7.17 타이머 0초 도달 → 시간 종료! · 종료 알림 배너', pg2.inner_text('#timerState') == '시간 종료!' and pg2.evaluate("document.querySelector('#alarmBanner').classList.contains('show')"), pg2.inner_text('#timerState'))
    R.ok('7.18 종료 멘트 TTS 호출', '시간이 다 됐어요' in (pg2.evaluate('window.__hbLastSpoken && window.__hbLastSpoken.text') or ''), pg2.evaluate('window.__hbLastSpoken'))
    pg2.screenshot(path=str(SHOTS / 'm13-timer-finished.png'))
    R.ok('7.19 콘솔 오류 0 (타이머 페이지)', len(errs2) == 0, errs2[:3])
    ctx2.close(); reboot(pw)

    # ═══════════ 8. 잔소리 탭 · TTS · 잠금 · 문구 수정 · 자동 알림 3단계 ═══════════
    ctx3, pg3, errs3 = goto_clock(br, h=9, mi=10)
    pg3.click('#tabbarInner [data-tab="nag"]'); pg3.wait_for_timeout(300)
    big = pg3.inner_text('#nagBigMsg')
    R.ok('8.01 잔소리 탭: 현재 블록(수학) 기준 기본 멘트', '수학 집중 시간이에요' in big, big)
    R.ok('8.02 말투 4종 카드', pg3.eval_on_selector_all('.tone-card', 'els => els.length') == 4 and all(k in pg3.inner_text('.tone-grid') for k in ['다정 코치', '유쾌 엄마', '게임 NPC', '사극 임금']))
    R.ok('8.03 상황 카테고리 11종 + 지금 일정', pg3.eval_on_selector_all('.cat-chip', 'els => els.length') == 12)
    cats = pg3.eval_on_selector_all('.cat-chip', 'els => els.map(e => e.textContent)')
    R.ok('8.04 일상 멘트 팩: 기상·등교·물·숙제·독서·게임/유튜브 종료·방 정리·양치·취침·수학·운동', all(k in ''.join(cats) for k in ['기상', '등교', '물 마시기', '숙제', '독서', '게임·유튜브 종료', '방 정리', '양치', '취침', '수학 집중', '운동']), cats)
    R.ok('8.05 4단계 알림 시나리오 카드', pg3.eval_on_selector_all('.stage-card', 'els => els.length') == 4 and all(k in pg3.inner_text('.stage-list') for k in ['시작 5분 전', '정각', '미완료·지연', '완료 체크']))
    stages_txt = pg3.eval_on_selector_all('.stage-text', 'els => els.map(e => e.textContent)')
    R.ok('8.06 4단계 문구 모두 채워짐', all(len(t) > 8 for t in stages_txt), stages_txt)
    pg3.screenshot(path=str(SHOTS / 'm14-nag-top.png'))
    # TTS 듣기
    pg3.click('.stage-card[data-stage="start"] .tts-btn'); pg3.wait_for_timeout(150)
    sp = pg3.evaluate('window.__hbLastSpoken')
    R.ok('8.07 🔊 듣기 → TTS 호출 (문구·톤 일치)', sp and sp['text'] == stages_txt[1] and sp['tone'] == 'coach', sp)
    R.ok('8.08 듣기 버튼 → 시작 단계 문구로 호출', sp and sp.get('btn') == 'start', sp)
    # 4톤 × 4단계 테스트 듣기 (잠금 해제 후 각 톤)
    unlock_guard(pg3)
    R.ok('8.09 보호자 잠금 해제 칩', 'open' in (pg3.get_attribute('#lockChip', 'class') or ''), pg3.inner_text('#lockChip'))
    tone_seen = {}
    for t in ['coach', 'mom', 'npc', 'king']:
        pg3.click('.tone-card[data-tone="%s"]' % t); pg3.wait_for_timeout(150)
        tone_seen[t] = []
        for st in ['before', 'start', 'late', 'done']:
            pg3.click('.stage-card[data-stage="%s"] .tts-btn' % st); pg3.wait_for_timeout(60)
            sp = pg3.evaluate('window.__hbLastSpoken')
            tone_seen[t].append(sp['tone'] == t and len(sp['text']) > 8)
        if t == 'king':
            pg3.screenshot(path=str(SHOTS / 'm15-nag-king-tone.png'))
    R.ok('8.10 4톤 × 4단계 = 16회 모두 해당 톤으로 TTS 호출', all(all(v) for v in tone_seen.values()), tone_seen)
    R.ok('8.11 톤별 문구가 실제로 다름', len(set(pg3.eval_on_selector_all('.stage-text', 'els => els.map(e => e.textContent)'))) == 4)
    # 톤 바꾸기 잠금 확인: 다시 잠그고 유쾌 엄마 누르면 게이트
    pg3.click('#lockChip'); pg3.wait_for_timeout(150)
    R.ok('8.12 잠금 다시 걸기', 'open' not in (pg3.get_attribute('#lockChip', 'class') or ''))
    pg3.click('.tone-card[data-tone="mom"]'); pg3.wait_for_selector('.gate-expr')
    R.ok('8.13 잠긴 상태에서 말투 변경 → 보호자 게이트', pg3.evaluate('HB.settings.tone') == 'king')
    gate_solve(pg3); pg3.wait_for_timeout(200)
    R.ok('8.14 게이트 통과 후 말투 변경', pg3.evaluate('HB.settings.tone') == 'mom' and '유쾌 엄마' in pg3.inner_text('.tone-now'))
    # 카테고리 변경: 기상
    pg3.click('.cat-chip[data-cat="wake"]'); pg3.wait_for_timeout(150)
    R.ok('8.15 기상 카테고리 → 유쾌 엄마 기상 멘트', '일어날 시간 5분 전' in pg3.inner_text('.stage-list'), pg3.inner_text('.stage-list')[:60])
    # 문구 수정
    pg3.click('.stage-card[data-stage="start"] .edit-phrase-btn'); pg3.wait_for_selector('#phraseInput')
    orig_phrase = pg3.input_value('#phraseInput')
    pg3.fill('#phraseInput', '우리 대장님, 기상 시간이다! 세수하러 출동~')
    pg3.click('#phraseSave'); pg3.wait_for_timeout(200)
    R.ok('8.16 잔소리 문구 수정 저장', '우리 대장님' in pg3.inner_text('.stage-card[data-stage="start"] .stage-text') and pg3.evaluate("JSON.parse(localStorage.getItem('hb:customphrases:v1'))['mom|wake|start']").startswith('우리 대장님'))
    pg3.click('.stage-card[data-stage="start"] .edit-phrase-btn'); pg3.wait_for_selector('#phraseReset'); pg3.click('#phraseReset'); pg3.wait_for_timeout(200)
    R.ok('8.17 기본 문구로 되돌리기', orig_phrase in pg3.inner_text('.stage-card[data-stage="start"] .stage-text'))
    # 자동 알림 토글
    pg3.click('#autoAlarmToggle'); pg3.wait_for_timeout(100)
    R.ok('8.18 자동 잔소리 끄기', pg3.evaluate('HB.settings.autoAlarm') is False)
    pg3.click('#autoAlarmToggle'); pg3.wait_for_timeout(100)
    R.ok('8.19 자동 잔소리 다시 켜기', pg3.evaluate('HB.settings.autoAlarm') is True)

    try: ctx3.close()
    except Exception: pass
    reboot(pw)
    # 8-2. 자동 알림 단계 검증 (별도 페이지: 09:01·09:05·09:28)
    # ① 5분 전 예고: 09:01 → 다음 블록 수학 개념·원리 탐구(09:05)의 5분 전
    c4, p4, e4 = goto_clock(br, h=9, mi=1)
    p4.evaluate("(() => { const sc = HB.getSched(); const log = {}; sc.forEach(b => { if (b.title.indexOf('연산 워밍업') === 0) log[b.id] = {stars:1, at:Date.now()}; }); localStorage.setItem('hb:log:v1:homeschool:2026-12-22', JSON.stringify(log)); })()")
    p4.clock.run_for(1500); p4.wait_for_timeout(150)
    la = p4.evaluate('window.__hbLastAlarm')
    R.ok('8.20 ① 5분 전 예고 자동 알림 (09:01 → 09:05 블록)', la and la['stage'] == 'before' and '수학' in la['text'] and p4.evaluate("document.querySelector('#alarmBanner').classList.contains('show')"), la)
    p4.clock.run_for(1500); p4.wait_for_timeout(100)
    la2 = p4.evaluate('window.__hbLastAlarm')
    R.ok('8.21 같은 블록 같은 단계는 한 번만 알림', la2['at'] == la['at'], la2)
    p4.screenshot(path=str(SHOTS / 'm16-alarm-before.png'))
    c4.close()
    # ② 정각 출동: 09:05:00
    c5, p5, e5 = goto_clock(br, h=9, mi=5)
    p5.clock.run_for(1500); p5.wait_for_timeout(150)
    la = p5.evaluate('window.__hbLastAlarm')
    R.ok('8.22 ② 정각 출동 자동 알림 (09:05)', la and la['stage'] == 'start' and '수학 집중 시간이에요' in la['text'], la)
    c5.close()
    # ③ 미완료·지연 재알림: 09:28 (09:05 + 70/3≈23분)
    c6, p6, e6 = goto_clock(br, h=9, mi=28)
    p6.clock.run_for(1500); p6.wait_for_timeout(150)
    la = p6.evaluate('window.__hbLastAlarm')
    R.ok('8.23 ③ 미완료·지연 재알림 (09:28)', la and la['stage'] == 'late' and '밀렸어요' in la['text'], la)
    c6.close()

    # 8-3. 부모 목소리 녹음 (가짜 마이크 플래그) — 실제 시계 페이지
    reboot(pw)
    ctx7, pg7, errs7 = goto_real(br)
    pg7.click('#tabbarInner [data-tab="nag"]'); pg7.wait_for_timeout(250)
    pg7.click('.stage-card[data-stage="start"] .rec-btn'); pg7.wait_for_selector('#recToggle')
    pg7.screenshot(path=str(SHOTS / 'm17-rec-sheet.png'))
    pg7.click('#recToggle'); pg7.wait_for_timeout(1600)
    rec_txt = pg7.inner_text('#recToggle')
    pg7.click('#recToggle'); pg7.wait_for_timeout(900)
    recs = pg7.evaluate("JSON.parse(localStorage.getItem('hb:recs:v1') || '{}')")
    R.ok('8.24 녹음 시작 → 초 표시', '녹음 중지' in rec_txt, rec_txt)
    R.ok('8.25 녹음 중지 → IndexedDB 저장 + 메타 기록', len(recs) >= 1 and any(k.endswith('|start') for k in recs), recs)
    st_after = pg7.inner_text('#recStatus')
    R.ok('8.26 저장 완료 안내', '저장 완료' in st_after, st_after)
    n_idb = pg7.evaluate("""async () => { const db = await new Promise((res, rej) => { const r = indexedDB.open('haru-block-media',1); r.onsuccess=()=>res(r.result); r.onerror=()=>rej(r.error); }); const tx = db.transaction('rec','readonly'); const rq = tx.objectStore('rec').getAllKeys(); return await new Promise((res)=> { rq.onsuccess=()=>res(rq.result.length); }); }""")
    R.ok('8.27 IndexedDB에 녹음 blob 1개 이상', n_idb >= 1, n_idb)
    pg7.click('#recPlay'); pg7.wait_for_timeout(300)
    R.ok('8.28 미리듣기 재생 호출', pg7.evaluate('window.__hbLastRecPlayed') is not None, pg7.evaluate('window.__hbLastRecPlayed'))
    pg7.click('#recClose'); pg7.wait_for_timeout(200)
    R.ok('8.29 녹음 후 버튼이 "부모 목소리 ▶"로 변경', '부모 목소리 ▶' in pg7.inner_text('.stage-card[data-stage="start"] .rec-btn'), pg7.inner_text('.stage-card[data-stage="start"] .rec-btn'))
    pg7.click('.stage-card[data-stage="start"] .rec-btn'); pg7.wait_for_timeout(250)
    R.ok('8.30 저장된 부모 목소리 재생', pg7.evaluate('window.__hbLastRecPlayed') is not None)
    # 다시 녹음 시트 → 삭제 → 보호자 잠금
    pg7.click('.stage-card[data-stage="start"] .rec-edit-btn'); pg7.wait_for_selector('#recToggle')
    pg7.click('#recDelete'); pg7.wait_for_selector('.gate-expr')
    gate_solve(pg7); pg7.wait_for_timeout(500)
    recs2 = pg7.evaluate("JSON.parse(localStorage.getItem('hb:recs:v1') || '{}')")
    R.ok('8.31 보호자 확인 후 녹음 삭제', len(recs2) == 0, recs2)
    pg7.click('#recClose'); pg7.wait_for_timeout(150)
    R.ok('8.32 삭제 후 버튼이 "부모 목소리 녹음"으로 복귀', '녹음' in pg7.inner_text('.stage-card[data-stage="start"] .rec-btn') and '▶' not in pg7.inner_text('.stage-card[data-stage="start"] .rec-btn'))
    R.ok('8.33 콘솔 오류 0 (녹음 페이지)', len(errs7) == 0, errs7[:4])
    ctx7.close(); reboot(pw)

    # 8-4. 마이크 없는 기본 환경: 친절 안내
    deny_script = "navigator.mediaDevices.getUserMedia = function(){ return Promise.reject(Object.assign(new Error('denied'), {name:'NotAllowedError'})); };"
    ctx8, pg8, errs8 = goto_real(br, init_script=deny_script)
    pg8.click('#tabbarInner [data-tab="nag"]'); pg8.wait_for_timeout(250)
    pg8.click('.stage-card[data-stage="start"] .rec-btn'); pg8.wait_for_selector('#recToggle')
    pg8.click('#recToggle'); pg8.wait_for_timeout(700)
    msg8 = pg8.inner_text('#recStatus')
    R.ok('8.34 마이크 권한 거부 → 친절한 안내 문구', ('마이크 권한' in msg8 and '허용' in msg8), msg8)
    pg8.click('#recClose'); pg8.wait_for_timeout(150)
    ctx8.close(); reboot(pw)

    # ═══════════ 9. 대기화면 (저전력 검정 · Wake Lock · 픽셀 시프트 · 자동 전환 · 타이머 조작) ═══════════
    ctx9, pg9, errs9 = goto_clock(br, h=9, mi=30)
    pg9.click('#tabbarInner [data-tab="stand"]'); pg9.wait_for_timeout(450)
    th = pg9.get_attribute('#standRoot', 'data-theme')
    bg = pg9.evaluate("getComputedStyle(document.querySelector('#standRoot')).backgroundColor")
    R.ok('9.01 대기화면 기본 테마 = 저전력 검정', th == 'black' and 'stand-black' in (pg9.get_attribute('body', 'class') or ''), (th, bg))
    R.ok('9.02 큰 현재 시각 (09:30:xx)', pg9.eval_on_selector('#standClock', 'e => e.textContent').startswith('09:30:'), pg9.eval_on_selector('#standClock', 'e => e.textContent'))
    R.ok('9.03 진행 중 블록 · 남은 시간 · 진행률', '수학 개념·원리 탐구' in pg9.inner_text('#standNow') and '45분' in pg9.inner_text('#standRemain') and pg9.inner_text('.stand-pct') == '36%', (pg9.inner_text('#standNow')[:80], pg9.inner_text('.stand-pct')))
    R.ok('9.04 다음 일정 예고', '다음 ·' in pg9.inner_text('.stand-next') and '물·스트레칭' in pg9.inner_text('.stand-next'), pg9.inner_text('.stand-next'))
    R.ok('9.05 대기화면(v12 원래 시간 진행 중): ⏸ 일시정지 · +5분 · 완료! · 미니 타이머 실제 남은 시간', pg9.inner_text('#stStart').strip() == '⏸ 일시정지' and '5분' in pg9.inner_text('#stPlus') and '완료' in pg9.inner_text('#stDone') and re.match(r'^4[45]:\d\d$', pg9.inner_text('#standTtTime')) is not None, (pg9.inner_text('#stStart'), pg9.inner_text('#standTtTime')))
    pg9.screenshot(path=str(SHOTS / 'm18-stand-black.png'))
    # 일시정지 탭 → 내 타이머 전환·일시정지
    pg9.click('#stStart'); pg9.wait_for_timeout(180)
    R.ok('9.06 원래 시간에서 ⏸ 일시정지 → 내 타이머 전환·일시정지 · 버튼 ▶ 시작 · 보정 배지',
         pg9.evaluate('HB.computeTimer().t.running') is False and pg9.inner_text('#stStart').strip() == '▶ 시작' and '보정' in pg9.inner_text('.stand-nowtag') and pg9.evaluate("!document.querySelector('#standTtBadge').hidden"), (pg9.inner_text('#stStart'), pg9.inner_text('.stand-nowtag')))
    pg9.click('#stStart'); pg9.wait_for_timeout(180)
    R.ok('9.06b ▶ 시작 → 내 타이머 재개 · 버튼 ⏸ 일시정지', pg9.evaluate('HB.computeTimer().t.running') is True and '일시정지' in pg9.inner_text('#stStart'), pg9.inner_text('#stStart'))
    r_before = pg9.inner_text('#standRemain')
    pg9.clock.run_for(5000); pg9.wait_for_timeout(120)
    R.ok('9.07 진행률·남은 시간 갱신(5초 뒤 내 타이머 남은 시간 감소)', '타이머' in pg9.inner_text('.stand-nowtag') and pg9.inner_text('#standRemain') != r_before, (pg9.inner_text('.stand-nowtag'), r_before, pg9.inner_text('#standRemain')))
    pg9.click('#stPlus'); pg9.wait_for_timeout(120)
    R.ok('9.08 ＋5분 → 타이머 총 시간 +300초', pg9.evaluate("HB.getTimer().total") == 4200 + 300, pg9.evaluate('HB.getTimer().total'))
    pg9.screenshot(path=str(SHOTS / 'm19-stand-timer.png'))
    pg9.click('#stStart'); pg9.clock.run_for(3000); pg9.wait_for_timeout(100)
    t1 = pg9.inner_text('#standRemain')
    pg9.clock.run_for(3000); pg9.wait_for_timeout(100)
    R.ok('9.09 ⏸ 일시정지 → 시간 멈춤', pg9.inner_text('#standRemain') == t1 and pg9.inner_text('#stStart').strip() == '▶ 시작', t1)
    # 완료! → 별점 → 완료 반영
    pg9.click('#stDone'); pg9.wait_for_selector('.rate-sheet')
    pg9.screenshot(path=str(SHOTS / 'm20-stand-rating.png'))
    pg9.click('.star-btn[data-stars="3"]'); pg9.wait_for_timeout(300)
    done_id9 = pg9.evaluate("HB.getSched().find(b => b.title === '수학 개념·원리 탐구').id")
    R.ok('9.10 대기화면 큰 완료! → 별점 저장', pg9.evaluate('HB.getLog()')[done_id9]['stars'] == 3, pg9.evaluate('HB.getLog()'))
    # 시간 경과 → 자동 다음 블록 전환 + 5분 전 예고 알림 (10:10:00 → 10:15 블록 예고)
    pg9.clock.run_for(45 * 60 * 1000 + 20000)   # 09:30:11 → 10:15:31
    pg9.wait_for_timeout(250)
    R.ok('9.11 시간 경과 → 현재 블록 자동으로 다음 블록 전환 (10:15 물·스트레칭 & 눈 휴식)', pg9.inner_text('.stand-title') == '물·스트레칭 & 눈 휴식' and '10:15' in pg9.inner_text('.stand-time'), (pg9.inner_text('.stand-title'), pg9.inner_text('.stand-time')))
    p4alarms = pg9.evaluate("Object.values(JSON.parse(localStorage.getItem('hb:fired:v1:homeschool:2026-12-22') || '{}')).map(x => Object.keys(x))")
    R.ok('9.12 대기화면에서도 5분 전 예고·정각 알림 발화', any('before' in a for a in p4alarms) and any('start' in a for a in p4alarms), p4alarms)
    R.ok('9.12b 완료한 블록은 재알림(late) 없음', not any('late' in a and i == 3 for i, a in enumerate(p4alarms)), p4alarms)
    pg9.screenshot(path=str(SHOTS / 'm21-stand-advanced.png'))
    # 픽셀 시프트
    pg9.evaluate('HB.standShiftNow()'); pg9.wait_for_timeout(100)
    s1 = pg9.evaluate('window.__hbStandShift')
    pg9.evaluate('HB.standShiftNow()'); pg9.wait_for_timeout(100)
    s2 = pg9.evaluate('window.__hbStandShift')
    tf = pg9.get_attribute('#standShift', 'style')
    R.ok('9.13 번인 방지 미세 이동 (transform 1~3px)', 'translate(' in tf and s2['at'] >= s1['at'] and abs(s2['x']) <= 3 and abs(s2['y']) <= 3, tf)
    pg9.clock.run_for(61000); pg9.wait_for_timeout(100)
    s3 = pg9.evaluate('window.__hbStandShift')
    R.ok('9.14 1분마다 자동 미세 이동', s3['at'] > s2['at'], (s2, s3))
    # Wake Lock 버튼
    pg9.click('#standWakeBtn'); pg9.wait_for_timeout(500)
    wake = pg9.evaluate('!!HB.wake')
    wtxt = pg9.inner_text('#standWakeBtn')
    werr = pg9.evaluate('window.__hbWakeError || ""')
    R.ok('9.15 화면 켜짐 유지 버튼 응답 (유지 중 또는 권한/미지원 안내)', wake or ('유지' in wtxt and ('거부' in wtxt or '미지원' in wtxt)) or len(werr) > 0, (wake, wtxt, werr))
    print('   [wake]', wake, wtxt, werr)
    pg9.screenshot(path=str(SHOTS / 'm22-stand-wake.png'))
    # 낮 보기 전환
    pg9.click('#standThemeBtn'); pg9.wait_for_timeout(250)
    R.ok('9.16 밤/낮 보기 전환 (밝은 낮)', pg9.get_attribute('#standRoot', 'data-theme') == 'day' and 'stand-black' not in (pg9.get_attribute('body', 'class') or ''))
    pg9.screenshot(path=str(SHOTS / 'm23-stand-day.png'))
    pg9.click('#standThemeBtn'); pg9.wait_for_timeout(200)
    R.ok('9.17 다시 저전력 검정', pg9.get_attribute('#standRoot', 'data-theme') == 'black')
    R.ok('9.18 콘솔 오류 0 (대기화면 페이지)', len(errs9) == 0, errs9[:4])
    ctx9.close()

    try: br.close()
    except Exception: pass

httpd.shutdown()
p, t = R.summary()
pathlib.Path(HERE / 'results-main.json').write_text(json.dumps({'pass': p, 'total': t, 'errors': R.errors, 'results': R.results}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if p == t else 1)
