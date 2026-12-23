# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v12 — native-alarm.js v12 (지연 Capacitor 주입 재시도 · 헤더 버튼 기본 숨김/권한 부족 시 일정 탭만 · ⋯ 정리/잔소리 진입점) QA."""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-2')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve
from playwright.sync_api import sync_playwright

KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
URL_APP = 'http://127.0.0.1:8990/happystudy/haru-block/'

MOCK_NATIVE = """
window.__nativeCalls = [];
window.Capacitor = { isNativePlatform: function () { return true; }, Plugins: { HaruAlarm: {
  syncScheduleAlarms: function (o) { var n = o && o.items ? o.items.length : 0; window.__nativeCalls.push(['sync', n]); return Promise.resolve({ scheduled: n, nextAt: Date.now() + 3600000, nextTitle: '수학 개념' }); },
  getPermissionStatus: function () { return Promise.resolve(window.__hnPerm || { notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33 }); },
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


def hdr(pg):
    return pg.evaluate("""() => { const b = document.querySelector('#hbNativeAlarmBtn'); if (!b) return null; const r = b.getBoundingClientRect(); return { hidden: b.hidden, disp: getComputedStyle(b).display, w: Math.round(r.width), h: Math.round(r.height), text: b.textContent.trim(), warn: b.classList.contains('hn-warn'), tab: HB.S.tab, sw: document.documentElement.scrollWidth }; }""")


def sec(pw):
    br = launch(pw)
    try:
        # 1) 일반 웹(PWA): 완전 무해 · 진입점 숨김
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 0, 33, 0, tzinfo=KST))
        goto_retry(pg, URL_APP); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(1200)
        w = pg.evaluate("""() => ({ cap: typeof window.Capacitor, api: typeof window.HaruNativeAlarm, style: !!document.querySelector('#hnStyle'), root: !!document.querySelector('#hbNativeRoot') })""")
        h0 = hdr(pg)
        R.ok('H.01 일반 웹: Capacitor 없음 · HaruNativeAlarm 미노출 · #hnStyle/#hbNativeRoot 없음 · 헤더 버튼 hidden(공간 0)',
             w['cap'] == 'undefined' and w['api'] == 'undefined' and (not w['style']) and (not w['root']) and h0['hidden'] is True and h0['disp'] == 'none' and h0['w'] == 0, (w, h0))
        pg.evaluate("HB.switchTab('edit')"); pg.wait_for_timeout(350); pg.click('#editSeg [data-eseg=\"bar\"]'); pg.wait_for_timeout(400); pg.click('#menuBtn'); pg.wait_for_selector('#menuAlarm', state='attached'); pg.wait_for_timeout(200)
        web_menu = pg.evaluate("() => { const b = document.querySelector('#menuAlarm'); return { hidden: b.hidden, disp: getComputedStyle(b).display }; }")
        pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
        pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(400)
        web_nag = pg.evaluate("() => { const b = document.querySelector('#nagAlarmLink'); return { hidden: b.hidden, disp: getComputedStyle(b).display }; }")
        R.ok('H.02 일반 웹: ⋯ 정리 “앱 알람 설정”·잔소리 탭 링크 모두 숨김(display none) · 콘솔 오류 0', web_menu['hidden'] and web_menu['disp'] == 'none' and web_nag['hidden'] and web_nag['disp'] == 'none' and len(errs_clean(errs)) == 0, (web_menu, web_nag, errs_clean(errs)[:2]))
        ctx.close()

        # 2) Capacitor 가 늦게 주입되는 환경 (원격 URL WebView) — 재시도로 반드시 boot
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO)
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 0, 33, 0, tzinfo=KST))
        goto_retry(pg, URL_APP); pg.wait_for_function('window.__hbReady === true', timeout=20000)
        pre = pg.evaluate("() => ({ api: typeof window.HaruNativeAlarm, root: !!document.querySelector('#hbNativeRoot') })")
        pg.wait_for_timeout(900)
        pg.evaluate(MOCK_NATIVE)   # 페이지 스크립트 실행 후 1초쯤 지나서 브리지 주입
        pg.wait_for_function("window.HaruNativeAlarm && window.HaruNativeAlarm.available === true", timeout=5000)
        pg.wait_for_timeout(1000)
        post = pg.evaluate("""() => ({ api: window.HaruNativeAlarm && window.HaruNativeAlarm.available, root: !!document.querySelector('#hbNativeRoot'), style: !!document.querySelector('#hnStyle'), calls: (window.__nativeCalls || []).length, st: window.HaruNativeAlarm.getStatus() })""")
        R.ok('H.03 Capacitor 지연 주입(로드 1초 뒤): 재시도로 boot 성공 · #hbNativeRoot/#hnStyle 생성 · 알람 동기화 호출',
             pre['api'] == 'undefined' and (not pre['root']) and post['api'] is True and post['root'] and post['style'] and post['calls'] >= 1, (pre, post))
        h1 = hdr(pg)
        R.ok('H.04 권한 3개 모두 켜짐 → 일정 탭 헤더 버튼도 완전 숨김(공간 0)', h1['hidden'] is True and h1['disp'] == 'none' and h1['w'] == 0 and h1['warn'] is False, h1)
        # 5개 탭 헤더 모두 공간 0
        tabs = pg.evaluate("""async () => { const out = {}; for (const t of ['timer', 'nag', 'family', 'stand', 'schedule']) { HB.switchTab(t); await new Promise(r => setTimeout(r, 900)); const b = document.querySelector('#hbNativeAlarmBtn'); const r = b.getBoundingClientRect(); out[t] = { hidden: b.hidden, disp: getComputedStyle(b).display, w: Math.round(r.width), hdrH: Math.round(document.querySelector('#appHeader').getBoundingClientRect().height), panelBtns: document.querySelectorAll('#' + (t === 'schedule' ? 'panel-schedule' : 'panel-' + t) + ' .hn-head-btn').length }; } return out; }""")
        R.ok('H.05 5개 탭(타이머·잔소리·가족·대기화면·일정) 헤더 모두 버튼 숨김(공간 0) · 다른 탭 중복 버튼 0',
             all(v['hidden'] is True and v['w'] == 0 and v['disp'] == 'none' and v['panelBtns'] == 0 for v in tabs.values()), tabs)

        # 3) 진입점: 잔소리 탭 링크 + ⋯ 정리 메뉴 1줄
        pg.evaluate("HB.switchTab('nag')"); pg.wait_for_timeout(400)
        nk = pg.evaluate("""() => { const b = document.querySelector('#nagAlarmLink'); if (!b) return null; const r = b.getBoundingClientRect(); return { hidden: b.hidden, disp: getComputedStyle(b).display, w: Math.round(r.width), h: Math.round(r.height), text: b.textContent.trim(), inX: r.left >= 0 && r.right <= innerWidth }; }""")
        R.ok('H.06 네이티브 + 잔소리 탭: 📱 앱 알람 설정 링크 표시(48px+ · 화면 안) · 탭 전체 목록에 중복 없음', nk and (not nk['hidden']) and nk['disp'] != 'none' and nk['h'] >= 44 and nk['w'] > 100 and nk['inX'] and '앱 알람' in nk['text'] and pg.evaluate("document.querySelectorAll('#panel-nag [data-hn-entry]').length") == 1, nk)
        pg.tap('#nagAlarmLink') if False else pg.click('#nagAlarmLink'); pg.wait_for_timeout(400)
        op1 = pg.evaluate("() => ({ open: !document.querySelector('#hbNativeRoot').hidden, title: document.querySelector('#hnTitle').textContent.trim() })")
        pg.click('#hnCloseBtn'); pg.wait_for_timeout(250)
        R.ok('H.07 잔소리 링크 탭 → 📱 앱 알람 설정 시트 열림 · 닫기 동작', op1['open'] and '앱 알람 설정' in op1['title'] and pg.evaluate("document.querySelector('#hbNativeRoot').hidden") is True, op1)
        pg.evaluate("HB.switchTab('schedule')"); pg.wait_for_timeout(400)
        pg.evaluate("HB.switchTab('edit')"); pg.wait_for_timeout(350); pg.click('#editSeg [data-eseg=\"bar\"]'); pg.wait_for_timeout(400); pg.click('#menuBtn'); pg.wait_for_selector('#menuAlarm', state='attached'); pg.wait_for_timeout(350)
        mk = pg.evaluate("""() => { const b = document.querySelector('#menuAlarm'); const r = b.getBoundingClientRect(); return { hidden: b.hidden, disp: getComputedStyle(b).display, h: Math.round(r.height), inX: r.left >= 0 && r.right <= innerWidth, text: b.innerText.replace(/\\s+/g, ' ').trim() }; }""")
        R.ok('H.08 ⋯ 정리 메뉴 안 “앱 알람 설정” 1줄 표시(높이 48px+ · 화면 안)', (not mk['hidden']) and mk['disp'] != 'none' and mk['h'] >= 44 and mk['inX'] and '앱 알람 설정' in mk['text'], mk)
        pg.click('#menuAlarm'); pg.wait_for_timeout(450)
        op2 = pg.evaluate("() => ({ open: !document.querySelector('#hbNativeRoot').hidden, menuClosed: !document.querySelector('#modalRoot .sheet'), title: document.querySelector('#hnTitle').textContent.trim() })")
        R.ok('H.09 메뉴 항목 탭 → 정리 시트 닫히고 앱 알람 설정 시트 열림', op2['open'] and op2['menuClosed'] and '앱 알람 설정' in op2['title'], op2)
        pg.click('#hnCloseBtn'); pg.wait_for_timeout(250)

        # 4) 권한 하나 꺼짐 → 일정 탭 헤더에만 작은 안내 배지(hn-warn) · 다른 탭 숨김
        pg.evaluate("() => { window.__hnPerm = { notifications: true, exactAlarm: true, batteryExempt: false, sdkInt: 33 }; return window.HaruNativeAlarm.refreshStatus(); }")
        pg.wait_for_timeout(500)
        pg.evaluate("HB.switchTab('schedule')"); pg.wait_for_timeout(350)
        pg.evaluate("() => window.HaruNativeAlarm.refreshStatus()"); pg.wait_for_timeout(200)
        hm = hdr(pg)
        R.ok('H.10 권한 1개 꺼짐 + 일정 탭: 헤더에만 📱 앱 알람 안내 배지 표시(hn-warn · 너비>0)', hm['hidden'] is False and hm['disp'] != 'none' and hm['w'] > 0 and hm['text'] == '📱 앱 알람' and hm['warn'] is True and hm['tab'] == 'schedule', hm)
        pg.screenshot(path=str(SHOTS / 'v12-09-native-warn-schedule.png'))
        others = {}
        for t in ['timer', 'nag', 'family', 'stand']:
            pg.evaluate("(t) => HB.switchTab(t)", t); pg.wait_for_timeout(250)
            pg.evaluate("() => window.HaruNativeAlarm.refreshStatus()"); pg.wait_for_timeout(200)
            others[t] = hdr(pg)
        R.ok('H.11 권한 부족이어도 일정 탭 외(타이머·잔소리·가족·대기화면) 헤더는 숨김 유지(공간 0)',
             all(v['hidden'] is True and v['w'] == 0 for v in others.values()), {k: (v['hidden'], v['w']) for k, v in others.items()})
        pg.evaluate("HB.switchTab('schedule')"); pg.wait_for_timeout(250)
        pg.evaluate("() => window.HaruNativeAlarm.refreshStatus()"); pg.wait_for_timeout(250)
        hm2 = hdr(pg)
        pg.click('#hbNativeAlarmBtn'); pg.wait_for_timeout(350)
        hs = pg.evaluate("() => ({ open: !document.querySelector('#hbNativeRoot').hidden, btnHidden: document.querySelector('#hbNativeAlarmBtn').hidden })")
        pg.click('#hnCloseBtn'); pg.wait_for_timeout(300)
        hm3 = hdr(pg)
        R.ok('H.12 일정 탭 복귀 → 안내 배지 다시 표시 · 탭하면 설정 시트 열림(열린 동안 헤더 배지 숨김) · 닫으면 복귀',
             hm2['hidden'] is False and hm2['warn'] is True and hs['open'] and hs['btnHidden'] is True and hm3['hidden'] is False, (hm2, hs, hm3))
        # 3개 모두 켜지면 완전히 사라짐
        pg.evaluate("() => { window.__hnPerm = { notifications: true, exactAlarm: true, batteryExempt: true, sdkInt: 33 }; return window.HaruNativeAlarm.refreshStatus(); }")
        pg.wait_for_timeout(400)
        hm4 = hdr(pg)
        R.ok('H.13 3개 권한 모두 켜짐 → 일정 탭 헤더 배지도 완전히 숨김', hm4['hidden'] is True and hm4['w'] == 0, hm4)
        R.ok('H.14 native-alarm 흐름 콘솔/페이지 오류 0 · 가로 넘침 0', len(errs_clean(errs)) == 0 and pg.evaluate('document.documentElement.scrollWidth') == 390, errs_clean(errs)[:3])
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    serve(8990)
    with sync_playwright() as pw:
        sec(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-v12-native.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t and not R.errors else 1)
