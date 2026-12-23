# -*- coding: utf-8 -*-
"""하루 블록 v2 — 안드로이드 뒤로가기(popstate) 검증: 모달만 닫힘 · 탭→일정 복귀 · 막대→카드 · 루트 두 번 누르기."""
import sys, json, time, re
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import *

httpd = serve(8990)
R = Runner()

def open_ctx(br):
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True)
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(1150)  # 첫 tickUI 재렌더 정착
    return ctx, pg, errs

def nav(pg): return pg.evaluate('HB.navState()')
def go_back(pg):
    pg.evaluate('history.back()'); pg.wait_for_timeout(420)
def toast(pg): return pg.inner_text('#toastMsg') if pg.is_visible('#toast.show') else ''
def modal_open(pg): return pg.evaluate("document.querySelector('#modalRoot').classList.contains('open')")
def sheet_cls(pg): return (pg.get_attribute('#modalRoot .sheet', 'class') or '') if modal_open(pg) else ''
def app_alive(pg): return pg.evaluate("!!document.querySelector('#schedBody') && !!window.HB && HB.S.tab === 'schedule'")
def active_tab(pg): return pg.evaluate("HB.S.tab")
def view(pg): return pg.evaluate("HB.S.view")

with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = open_ctx(br)
    n0 = nav(pg)
    R.ok('B.01 초기 루트 상태: depth 1(센티넬) · layers 0 · schedule/cards · 모달 0', n0['depth'] == 1 and n0['layers'] == 0 and n0['tab'] == 'schedule' and n0['view'] == 'cards' and n0['modals'] == 0, n0)

    # ── 루트에서 뒤로가기: 바로 종료되지 않고 “한 번 더 누르면 종료돼요” 토스트 ──
    try:
        pg.go_back(wait_until='commit', timeout=4000)
    except Exception as e:
        print('  (page.go_back 예외 → history.back() 로 대체:', str(e).splitlines()[0][:80], ')')
        pg.evaluate('history.back()')
    pg.wait_for_timeout(450)
    n1 = nav(pg)
    R.ok('B.02 루트 뒤로가기: 앱 유지 · URL 그대로 · 토스트 “한 번 더 누르면 종료돼요”', pg.url.rstrip('/') == URL.rstrip('/') and app_alive(pg) and '한 번 더 누르면 종료돼요' in toast(pg), (pg.url, toast(pg)))
    R.ok('B.03 루트 뒤로가기 후에도 루트 보호 센티넬 재장착(depth 1) · 2초 유효시간', n1['depth'] == 1 and n1['layers'] == 0 and n1['rootExitAt'] > 0 and pg.is_visible('#toast.show'), n1)
    pg.screenshot(path=str(SHOTS / 'v2-20-back-root-toast.png'))

    # ── ① 모달: 편집 시트 열고 뒤로가기 → 맨 위 모달만 닫힘 ──
    pg.wait_for_timeout(2300)  # 루트 안내 토스트(2초)가 사라진 뒤
    pg.click('#schedBody .block-card .card-main'); pg.wait_for_selector('#editTitle')
    nm = nav(pg)
    R.ok('B.04 편집 시트 열림 → layers 1 · depth 2', nm['modals'] == 1 and nm['layers'] == 1 and nm['depth'] == 2 and modal_open(pg), nm)
    go_back(pg)
    nm = nav(pg)
    R.ok('B.05 뒤로가기 → 편집 시트만 닫힘 · 앱 유지(일정·카드 목록·depth 1) · “한 번 더” 토스트 아님', (not modal_open(pg)) and app_alive(pg) and nm['depth'] == 1 and nm['layers'] == 0 and nm['modals'] == 0 and '한 번 더 누르면' not in toast(pg), (nm, toast(pg)))

    # ── 모달을 버튼으로 닫았을 때 히스토리도 함께 정리(다음 뒤로가기가 먹히지 않음) ──
    pg.click('#schedBody .block-card .card-main'); pg.wait_for_selector('#editTitle')
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(420)
    ns = nav(pg)
    R.ok('B.06 편집 시트를 배경 탭으로 닫기 → depth 1 · skip 0 (히스토리 정리됨)', (not modal_open(pg)) and ns['depth'] == 1 and ns['skip'] == 0 and ns['layers'] == 0, ns)

    # ── 중첩 모달: ⋯ 정리 시트 → 일과 초기화 → 보호자 곱셈 잠금 게이트 → 뒤로가기는 게이트만 ──
    pg.wait_for_timeout(2200)  # 루트 종료 유효시간 지나게
    pg.click('#menuBtn'); pg.wait_for_selector('#menuReset')
    pg.click('#menuReset'); pg.wait_for_selector('.gate-expr')
    ng = nav(pg)
    R.ok('B.07 메뉴 시트 위에 보호자 잠금 게이트(중첩 모달 2) → layers 2 · depth 3', modal_open(pg) and 'gate-sheet' in sheet_cls(pg) and ng['modals'] == 2 and ng['depth'] == 3 and ng['layers'] == 2, (ng, sheet_cls(pg)))
    pg.wait_for_timeout(380)
    pg.screenshot(path=str(SHOTS / 'v2-21-back-nested-gate.png'))
    go_back(pg)
    ng = nav(pg)
    R.ok('B.08 뒤로가기 1회 → 잠금 게이트만 닫히고 메뉴 시트는 유지 · 앱 유지', modal_open(pg) and 'gate-sheet' not in sheet_cls(pg) and bool(pg.query_selector('#menuReset')) and ng['modals'] == 1 and ng['depth'] == 2 and ng['layers'] == 1 and app_alive(pg), (ng, sheet_cls(pg)))
    go_back(pg)
    ng = nav(pg)
    R.ok('B.09 뒤로가기 2회 → 메뉴 시트도 닫힘 · depth 1 · 앱 유지', (not modal_open(pg)) and ng['modals'] == 0 and ng['depth'] == 1 and ng['layers'] == 0 and app_alive(pg), ng)

    # ── 프리셋 · 별점 · 링크 모달 ──
    pg.click('#presetBtn'); pg.wait_for_selector('.preset-card')
    np_ = nav(pg)
    go_back(pg)
    R.ok('B.10 추천 일과 시트 → 뒤로가기: 시트만 닫힘 · 프리셋 안 바뀜', np_['depth'] == 2 and (not modal_open(pg)) and '5시간 10분' in pg.inner_text('#mathTotal') and nav(pg)['depth'] == 1, nav(pg))
    pg.click('#schedBody .block-card .check-btn'); pg.wait_for_selector('.rate-sheet')
    R.ok('B.11 완료 별점 시트 열림(depth 2)', nav(pg)['depth'] == 2 and 'rate-sheet' in sheet_cls(pg), (nav(pg), sheet_cls(pg)))
    go_back(pg)
    R.ok('B.12 별점 시트 → 뒤로가기: 시트만 닫힘 · 앱 유지 · depth 1', (not modal_open(pg)) and app_alive(pg) and nav(pg)['depth'] == 1, nav(pg))
    link_btn = pg.query_selector('#schedBody .block-card .link-btn')
    link_btn.click(); pg.wait_for_selector('#linkOpen')
    R.ok('B.13 학습 링크 팝업 열림(depth 2)', nav(pg)['depth'] == 2 and bool(pg.query_selector('#linkOpen')))
    go_back(pg)
    R.ok('B.14 링크 팝업 → 뒤로가기: 팝업만 닫힘 · depth 1 · 앱 유지', (not modal_open(pg)) and app_alive(pg) and nav(pg)['depth'] == 1, nav(pg))

    # ── ② 탭: 타이머 · 잔소리 · 가족 · 대기화면 → 뒤로가기 = 일정 탭 복귀 ──
    for t, name in [('timer', '타이머'), ('family', '가족'), ('stand', '대기화면'), ('nag', '잔소리')]:
        pg.click('#tabbarInner [data-tab="%s"]' % t); pg.wait_for_timeout(320)
        nt = nav(pg)
        ok_open = nt['tab'] == t and nt['layers'] == 1 and nt['depth'] == 2 and (not pg.evaluate("document.querySelector('#panel-%s').hidden" % t))
        go_back(pg)
        nb = nav(pg)
        ok_back = nb['tab'] == 'schedule' and nb['layers'] == 0 and nb['depth'] == 1 and (not pg.evaluate("document.querySelector('#panel-schedule').hidden")) and app_alive(pg)
        R.ok('B.15-%s %s 탭 → 뒤로가기 = 일정 탭 복귀 (앱 유지)' % (t, name), ok_open and ok_back, (nt, nb))
        if t == 'stand':
            R.ok('B.16 대기화면 탭 뒤로가기 후 stand-black 해제 · 탭바 일정 활성', pg.evaluate("!document.body.classList.contains('stand-black') && document.querySelector('#tabbarInner .tab-btn.active').dataset.tab === 'schedule'"))

    # ── 잔소리 탭 위에 모달(녹음 시트 · 보호자 잠금): 뒤로가기는 모달만, 다시 뒤로가기 = 일정 탭 ──
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(320)
    pg.click('#nagRecNow'); pg.wait_for_selector('#recToggle')
    R.ok('B.17 잔소리 탭 + 부모 목소리 녹음 시트: layers 2(탭+모달) · depth 3', nav(pg)['layers'] == 2 and nav(pg)['depth'] == 3 and nav(pg)['tab'] == 'nag' and nav(pg)['modals'] == 1, nav(pg))
    go_back(pg)
    R.ok('B.18 뒤로가기 1회 → 녹음 시트만 닫힘 · 잔소리 탭 유지 · depth 2', (not modal_open(pg)) and active_tab(pg) == 'nag' and nav(pg)['depth'] == 2 and nav(pg)['layers'] == 1, nav(pg))
    pg.click('#lockChip'); pg.wait_for_selector('.gate-expr')
    R.ok('B.19 잔소리 탭 + 보호자 잠금 게이트: layers 2 · depth 3', nav(pg)['layers'] == 2 and nav(pg)['depth'] == 3 and 'gate-sheet' in sheet_cls(pg), nav(pg))
    go_back(pg)
    R.ok('B.20 뒤로가기 1회 → 잠금 게이트만 닫힘 · 잔소리 탭 유지', (not modal_open(pg)) and active_tab(pg) == 'nag' and nav(pg)['depth'] == 2, nav(pg))
    go_back(pg)
    R.ok('B.21 뒤로가기 2회 → 일정 탭 복귀 · depth 1', active_tab(pg) == 'schedule' and nav(pg)['depth'] == 1 and nav(pg)['layers'] == 0 and app_alive(pg), nav(pg))

    # ── ③ 시간표 막대 보기 → 뒤로가기 = 카드 목록 ──
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(520)
    nb_ = nav(pg)
    R.ok('B.22 시간표 막대 보기 전환 → view bar · layers 1 · depth 2', view(pg) == 'bar' and nb_['depth'] == 2 and nb_['layers'] == 1 and pg.eval_on_selector_all('.tl-block', 'e => e.length') == 21, nb_)
    go_back(pg)
    nb2 = nav(pg)
    R.ok('B.23 막대 보기에서 뒤로가기 → 카드 목록 복귀 · 앱 유지 · depth 1', view(pg) == 'cards' and nb2['depth'] == 1 and nb2['layers'] == 0 and '카드 목록으로 돌아왔어요' in toast(pg) and pg.eval_on_selector_all('#schedBody .block-card', 'e => e.length') == 21, (nb2, toast(pg)))
    pg.screenshot(path=str(SHOTS / 'v2-22-back-bar-to-cards.png'))
    # 막대 보기 + 편집 시트: 뒤로가기 → 시트만 닫힘(막대 유지), 다시 → 카드 목록, 다시 → 루트 토스트
    pg.wait_for_timeout(1800)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(520)
    pg.evaluate("document.querySelector('.tl-block .tl-info').click()"); pg.wait_for_selector('#editTitle')
    R.ok('B.24 막대 보기 + 편집 시트: layers 2 · depth 3', nav(pg)['layers'] == 2 and nav(pg)['depth'] == 3 and view(pg) == 'bar' and 'edit-sheet' in sheet_cls(pg), nav(pg))
    go_back(pg)
    R.ok('B.25 뒤로가기 1회 → 편집 시트만 닫힘 · 시간표 막대 보기 유지 · depth 2', (not modal_open(pg)) and view(pg) == 'bar' and nav(pg)['depth'] == 2 and nav(pg)['layers'] == 1 and pg.eval_on_selector_all('.tl-block', 'e => e.length') == 21, nav(pg))
    go_back(pg)
    R.ok('B.26 뒤로가기 2회 → 카드 목록 복귀 · depth 1', view(pg) == 'cards' and nav(pg)['depth'] == 1 and nav(pg)['layers'] == 0, nav(pg))
    pg.wait_for_timeout(2200)
    go_back(pg)
    R.ok('B.27 뒤로가기 3회(루트) → 종료되지 않고 “한 번 더 누르면 종료돼요” 토스트 · depth 1 재장착', app_alive(pg) and '한 번 더 누르면 종료돼요' in toast(pg) and nav(pg)['depth'] == 1, (nav(pg), toast(pg)))
    nf = nav(pg)
    R.ok('B.28 히스토리 depth 불변식(depth = layers + 1 · skip 0) · 콘솔 오류 0', nf['depth'] == nf['layers'] + 1 and nf['skip'] == 0 and len(errs) == 0, (nf, errs[:3]))
    ctx.close()
    try: br.close()
    except Exception: pass

    # ── 루트에서 2초 안에 두 번 뒤로가기 → 앱 밖으로(또는 안전하게 루트 유지) ──
    br = launch(pw)
    ctx, pg, errs = open_ctx(br)
    pg.evaluate('history.back()'); pg.wait_for_timeout(380)
    t1 = toast(pg); alive1 = app_alive(pg)
    pg.evaluate('history.back()'); pg.wait_for_timeout(650)
    try:
        left = (pg.url.rstrip('/') != URL.rstrip('/')) or (not pg.evaluate("!!document.querySelector('#schedBody')"))
    except Exception:
        left = True
    if not left:
        n2 = pg.evaluate('HB.navState()')
        R.ok('B.29 2초 안 두 번째 뒤로가기 → 루트 안전 유지(depth 0, 다음 뒤로가기부터 시스템 종료)', alive1 and '한 번 더 누르면 종료돼요' in t1 and n2['depth'] == 0 and n2['layers'] == 0, (t1, n2, pg.url))
    else:
        R.ok('B.29 2초 안 두 번째 뒤로가기 → 앱 밖으로 나감(이전 페이지/종료)', alive1 and '한 번 더 누르면 종료돼요' in t1 and left, (t1, pg.url))
    ctx.close()
    try: br.close()
    except Exception: pass

    # ── 2초 지난 뒤의 뒤로가기는 다시 “한 번 더” 안내 ──
    br = launch(pw)
    ctx, pg, errs = open_ctx(br)
    pg.evaluate('history.back()'); pg.wait_for_timeout(250)
    pg.wait_for_timeout(2400)
    R.ok('B.30 2초 지나면 종료 유효시간 해제(rootExitAt 0) · 여전히 앱 안', nav(pg)['rootExitAt'] == 0 and app_alive(pg) and nav(pg)['depth'] == 1, nav(pg))
    pg.evaluate('history.back()'); pg.wait_for_timeout(400)
    R.ok('B.31 2초 뒤 다시 뒤로가기 → 또 “한 번 더 누르면 종료돼요” 안내(앱 유지)', app_alive(pg) and '한 번 더 누르면 종료돼요' in toast(pg) and nav(pg)['depth'] == 1, (nav(pg), toast(pg)))
    R.ok('B.32 콘솔 오류 0 (뒤로가기 그룹)', len(errs) == 0, errs[:3])
    ctx.close()
    try: br.close()
    except Exception: pass

    p, t = R.summary()
    json.dump({'pass': p, 'total': t, 'results': R.results}, open(str(HERE / 'results-back.json'), 'w'), ensure_ascii=False, indent=1)
    sys.exit(0 if p == t else 1)
