# -*- coding: utf-8 -*-
"""하루 블록 v1 — 최종 화면 스크린샷(고해상도) · 반응형(320·가로·다크) 넘침 검사 · 오프라인 서비스워커 검증."""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v11')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
SHOTS.mkdir(parents=True, exist_ok=True)

def goto_fixed(br, w=390, h=844, hh=9, mi=30, dsf=2, scheme='light', mobile=True):
    ctx, pg, errs = new_page(br, width=w, height=h, dsf=dsf, color_scheme=scheme, mobile=mobile)
    pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, hh, mi, 0, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(200)
    return ctx, pg, errs

def no_overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1 && document.body.scrollWidth <= window.innerWidth + 1")

with sync_playwright() as pw:
    br = launch(pw)

    # ═══════════ 하이파이 스크린샷 · 390×844 ═══════════
    ctx, pg, errs = goto_fixed(br)
    pg.screenshot(path=str(SHOTS / 'v01-schedule-top.png'))
    pg.evaluate('window.scrollTo(0, 560)'); pg.wait_for_timeout(200)
    pg.screenshot(path=str(SHOTS / 'v02-schedule-cards.png'))
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(100)
    # 추천 일과 시트
    pg.click('#presetBtn'); pg.wait_for_selector('.preset-card'); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / 'v03-preset-sheet.png'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
    # 편집 시트
    c = [x for x in pg.query_selector_all('#schedBody .block-card') if '수학 개념·원리 탐구' in x.inner_text()][0]
    c.query_selector('.card-main').click(); pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / 'v04-edit-sheet.png'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150)
    # 별점 시트
    c = [x for x in pg.query_selector_all('#schedBody .block-card') if '수학 개념·원리 탐구' in x.inner_text()][0]
    c.query_selector('.check-btn').click(); pg.wait_for_selector('.rate-sheet'); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / 'v05-rating-sheet.png'))
    pg.click('.star-btn[data-stars="3"]'); pg.wait_for_timeout(250)
    pg.screenshot(path=str(SHOTS / 'v06-schedule-done.png'))
    # 시간표 막대
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(100)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    pg.screenshot(path=str(SHOTS / 'v07-bar-view.png'))
    # 타이머 (수학 블록 선택 → 먼저 실행해서 부채꼴 보이게)
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(300)
    pg.click('#pickRow .pick-chip[data-pick]') if False else None
    # '수학 개념·원리 탐구' 선택
    for chip in pg.query_selector_all('#pickRow .pick-chip'):
        if '수학 개념·원리 탐구' in chip.inner_text(): chip.click(); break
    pg.wait_for_timeout(200)
    pg.evaluate("HB.timerCmd('toggle', HB.computeTimer().block.id)")
    pg.wait_for_timeout(200)
    # 부채꼴이 눈에 보이게 남은 시간을 30% 정도로 만들어 캡처 (조작 없이 시각만 맞추기 위해 저장값을 직접 고치지 않고 대기)
    pg.screenshot(path=str(SHOTS / 'v08-timer-math.png'))
    pg.evaluate("HB.timerCmd('pause', HB.computeTimer().block.id)")
    # 잔소리
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / 'v09-nag-top.png'))
    pg.evaluate('window.scrollTo(0, 760)'); pg.wait_for_timeout(200)
    pg.screenshot(path=str(SHOTS / 'v10-nag-stages.png'))
    # 가족(미리보기 대시보드)
    pg.evaluate('window.scrollTo(0, 0)')
    pg.click('#tabbarInner [data-tab="family"]'); pg.wait_for_timeout(250)
    pg.screenshot(path=str(SHOTS / 'v11-family-kid.png'))
    pg.click('#famPreviewBtn'); pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / 'v12-family-parent.png'))
    pg.evaluate('window.scrollTo(0, 620)'); pg.wait_for_timeout(200)
    pg.screenshot(path=str(SHOTS / 'v13-family-parent-list.png'))
    # 대기화면 (검정 · 타이머 실행)
    pg.evaluate('window.scrollTo(0, 0)')
    pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(450)
    pg.screenshot(path=str(SHOTS / 'v14-stand-black.png'))
    pg.click('#standThemeBtn'); pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / 'v15-stand-day.png'))
    pg.click('#standThemeBtn'); pg.wait_for_timeout(200)
    # 모달: 보호자 게이트 화면
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(250)
    pg.click('#lockChip'); pg.wait_for_selector('.gate-expr'); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / 'v16-gate.png'))
    pg.click('#gateCancel'); pg.wait_for_timeout(100)
    R.ok('V.01 390×844 콘솔 오류 0', len(errs) == 0, errs[:3])
    R.ok('V.02 390×844 가로 넘침 없음', no_overflow(pg))
    try: ctx.close()
    except Exception: pass
    time.sleep(0.8)

    # ═══════════ 다크 모드 ═══════════
    ctxD, pgD, errsD = goto_fixed(br, scheme='dark')
    pgD.screenshot(path=str(SHOTS / 'v17-dark-schedule.png'))
    pgD.click('#viewSeg [data-view="bar"]'); pgD.wait_for_timeout(450)
    pgD.screenshot(path=str(SHOTS / 'v18-dark-bar.png'))
    pgD.click('#tabbarInner [data-tab="timer"]'); pgD.wait_for_timeout(300)
    pgD.screenshot(path=str(SHOTS / 'v19-dark-timer.png'))
    pgD.click('#tabbarInner [data-tab="nag"]'); pgD.wait_for_timeout(300)
    pgD.screenshot(path=str(SHOTS / 'v20-dark-nag.png'))
    pgD.click('#tabbarInner [data-tab="family"]'); pgD.wait_for_timeout(250)
    pgD.click('#famPreviewBtn'); pgD.wait_for_timeout(250)
    pgD.screenshot(path=str(SHOTS / 'v21-dark-family-parent.png'))
    R.ok('V.03 다크 모드 렌더 · 콘솔 오류 0', len(errsD) == 0 and pgD.evaluate("getComputedStyle(document.body).backgroundColor") != 'rgb(247, 244, 238)', (errsD[:2], pgD.evaluate("getComputedStyle(document.body).backgroundColor")))
    try: ctxD.close()
    except Exception: pass
    time.sleep(0.8)

    # ═══════════ 320×568 소형 화면 ═══════════
    ctxS, pgS, errsS = goto_fixed(br, w=320, h=568, dsf=2)
    ov = {}
    tabs = ['schedule', 'timer', 'nag', 'family', 'stand']
    for t in tabs:
        pgS.click('#tabbarInner [data-tab="%s"]' % t); pgS.wait_for_timeout(300)
        ov[t] = no_overflow(pgS)
    pgS.click('#tabbarInner [data-tab="schedule"]'); pgS.wait_for_timeout(250)
    pgS.screenshot(path=str(SHOTS / 'v22-small-schedule.png'))
    pgS.click('#viewSeg [data-view="bar"]'); pgS.wait_for_timeout(450)
    ov['bar'] = no_overflow(pgS)
    pgS.screenshot(path=str(SHOTS / 'v23-small-bar.png'))
    pgS.click('#tabbarInner [data-tab="timer"]'); pgS.wait_for_timeout(300)
    pgS.screenshot(path=str(SHOTS / 'v24-small-timer.png'))
    pgS.click('#tabbarInner [data-tab="nag"]'); pgS.wait_for_timeout(300)
    pgS.screenshot(path=str(SHOTS / 'v25-small-nag.png'))
    R.ok('V.04 320×568 모든 탭 가로 넘침 없음', all(ov.values()), ov)
    R.ok('V.05 320×568 콘솔 오류 0', len(errsS) == 0, errsS[:3])
    try: ctxS.close()
    except Exception: pass
    time.sleep(0.8)

    # ═══════════ 844×390 가로(눕힌 폰) ═══════════
    ctxL, pgL, errsL = goto_fixed(br, w=844, h=390, dsf=1, mobile=True)
    pgL.screenshot(path=str(SHOTS / 'v26-landscape-schedule.png'))
    ovl = no_overflow(pgL)
    pgL.click('#tabbarInner [data-tab="stand"]'); pgL.wait_for_timeout(350)
    pgL.screenshot(path=str(SHOTS / 'v27-landscape-stand.png'))
    ovl = ovl and no_overflow(pgL)
    R.ok('V.06 844×390 가로: 넘침 없음 · 콘솔 오류 0', ovl and len(errsL) == 0, (ovl, errsL[:2]))
    try: ctxL.close()
    except Exception: pass
    time.sleep(0.8)

    # ═══════════ 오프라인 서비스워커 ═══════════
    ctxO, pgO, errsO = goto_fixed(br, dsf=1)
    sw = pgO.evaluate("""async () => { try { const reg = await navigator.serviceWorker.ready; return { ok: true, active: !!reg.active, scope: reg.scope }; } catch(e) { return { ok: false, err: String(e) }; } }""")
    pgO.wait_for_timeout(800)
    keys = pgO.evaluate("async () => await caches.keys()")
    cnt = pgO.evaluate("async () => { const ks = await caches.keys(); const c = await caches.open(ks.find(k => k.indexOf('haru-block') === 0)); const r = await c.keys(); return r.map(x => x.url.replace(location.origin, '')); }")
    R.ok('V.07 서비스워커 등록 · 캐시 haru-block-v11', sw.get('ok') and 'haru-block-v11' in keys, (sw, keys))
    R.ok('V.08 프리캐시 11개 파일', len(cnt) >= 11, cnt)
    # 오프라인으로 전환 후 새로고침
    pgO.context.set_offline(True)
    pgO.reload(wait_until='load')
    try:
        pgO.wait_for_function('window.__hbReady === true', timeout=10000)
        offline_ready = True
    except Exception as e:
        offline_ready = False
    R.ok('V.09 오프라인 새로고침 → 앱이 캐시에서 열림', offline_ready and pgO.title() == '잔소리 스케줄러: 자기주도시간표·타임타이머·목소리알람', offline_ready)
    if offline_ready:
        R.ok('V.10 오프라인에서도 기본 일과·수학 5시간 10분·탭 동작', pgO.inner_text('#mathTotal').strip() == '5시간 10분' and pgO.eval_on_selector_all('#schedBody .block-card', 'els => els.length') == 21)
        pgO.click('#tabbarInner [data-tab="timer"]'); pgO.wait_for_timeout(250)
        R.ok('V.11 오프라인 타이머 화면', pgO.inner_text('.timer-title') != '')
        pgO.screenshot(path=str(SHOTS / 'v28-offline.png'))
        fnt = pgO.evaluate("document.fonts.check('16px Pretendard') && document.fonts.check('16px Jua')")
        R.ok('V.12 오프라인에서 로컬 웹폰트(Pretendard·Jua) 사용 가능', bool(fnt), fnt)
    try: ctxO.close(); br.close()
    except Exception: pass

httpd.shutdown()
p, t = R.summary()
pathlib.Path(HERE / 'results-visual.json').write_text(json.dumps({'pass': p, 'total': t, 'errors': R.errors, 'results': R.results}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if p == t else 1)
