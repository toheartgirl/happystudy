#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v24 — P1-OFFLINE 서비스워커 재검수 (2026-12-17)

검사 항목 (QA 19:05 요청: 신규/업데이트 설치 각각 quota 부족·네트워크 중단·복구·오프라인 재접속, 기존 학습기록 보존)
  S1 신규 설치 정상 → 오프라인 재접속 학습
  S2 신규 설치 · 원본 쿼터 1.5MB (QA 재현 조건) → install 실패·반쪽 캐시 없음·안내 표시 → 쿼터 복구 후 재설치 성공
  S3 업데이트 설치 · 저장공간 부족 (구버전 v23 정상 캐시 보유) → install 실패·v23 캐시·학습기록 보존·오프라인 정상
  S4 신규 설치 · 네트워크 중단(data-strokes.js 응답 끊김) → install 실패·안내 → 복구 후 재설치 성공
  S5 정상 업데이트 v23 → v24 → v24 활성·v23 캐시 정리·학습기록 보존·중복 다운로드 0

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-offline-20261217/verify_sw_v24.py
"""
import json
import pathlib
import shutil
import socketserver
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler

HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
SERVE = pathlib.Path('/workspace/work/hanja-sw-test/root')   # /happystudy/hanja-chinese/ 경로를 그대로 재현
SERVE.mkdir(parents=True, exist_ok=True)
_link = SERVE / 'happystudy'
if not _link.exists():
    _link.symlink_to('/workspace/work/happystudy')
BACKUP_OLD = pathlib.Path('/workspace/work/backup/hanja-sw-v23-20261217/sw.js')
OUT = HERE
SHOTS = OUT / 'shots'
SHOTS.mkdir(exist_ok=True)
PORT = 8891
ORIGIN = f'http://127.0.0.1:{PORT}'
BASE = ORIGIN + '/happystudy/hanja-chinese/'
OLD_CACHE = 'hanja-chinese-v23'
NEW_CACHE = 'hanja-chinese-v24'
TMP = pathlib.Path('/workspace/work/hanja-sw-test')          # 임시 파일은 저장소 밖에
TMP.mkdir(parents=True, exist_ok=True)
NEW_SW = TMP / '_new-sw.js'          # 실행 중 v24 sw.js 스냅숏(공개본을 그대로 쓴다)
NEW_SW.write_bytes((APP / 'sw.js').read_bytes())

REQ = []          # (path, bytes)
MODE = {'drop': None, 'fail': None}
LOCK = threading.Lock()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split('?')[0]
        if MODE['fail'] and MODE['fail'] in path:
            self.send_response(503)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'fail-mode')
            return
        if MODE['drop'] and MODE['drop'] in path:
            try:
                self.connection.close()
            except Exception:
                pass
            return
        try:
            super().do_GET()
        except Exception:
            pass

    def end_headers(self):
        try:
            self.send_header('Cache-Control', 'no-store')
        except Exception:
            pass
        super().end_headers()

    def copyfile(self, source, outputfile):
        n = 0
        while True:
            try:
                buf = source.read(65536)
            except Exception:
                break
            if not buf:
                break
            try:
                outputfile.write(buf)
            except Exception:
                break
            n += len(buf)
        with LOCK:
            REQ.append((self.path.split('?')[0], n))


socketserver.ThreadingTCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), partial(Handler, directory=str(SERVE)))
httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

RESULTS = []


def chk(name, ok, detail=None):
    RESULTS.append({'check': name, 'pass': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else '  ' + json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    return ok


# ---------- 브라우저 안에서 쓰는 조각 ----------
JS_CACHE = """async (name) => {
  try {
    const c = await caches.open(name);
    const ks = await c.keys();
    let bytes = 0;
    for (const r of ks) { const h = await c.match(r); if (h) { const b = await h.clone().blob(); bytes += b.size; } }
    return { n: ks.length, bytes: bytes, urls: ks.map(k => k.url.split('hanja-chinese/')[1]).sort() };
  } catch (e) { return { n: -1, bytes: 0, urls: [], err: String(e) }; }
}"""

JS_KEYS = """async () => await caches.keys()"""

JS_REG = """async () => {
  const out = { active: null, waiting: null, installing: null, controller: !!navigator.serviceWorker.controller };
  try {
    const reg = await navigator.serviceWorker.getRegistration();
    if (!reg) return out;
    out.active = reg.active ? reg.active.state : null;
    out.waiting = reg.waiting ? reg.waiting.state : null;
    out.installing = reg.installing ? reg.installing.state : null;
    out.scope = reg.scope;
  } catch (e) { out.err = String(e); }
  return out;
}"""

JS_STORE = """() => ({
  learned: Object.keys(localStorage).filter(k => k.indexOf('hj.learned.') === 0).length,
  stars: Object.keys(localStorage).filter(k => k.indexOf('hj.star.') === 0).length,
  wrong: (() => { try { const v = JSON.parse(localStorage.getItem('hj.wrong') || '[]'); return Array.isArray(v) ? v.length : -1; } catch (e) { return -1; } })(),
  daily: localStorage.getItem('hj.daily.2026-12-17'),
  total: localStorage.length
})"""

JS_USABLE = """() => {
  const cards = document.querySelectorAll('.hcard').length;
  const cells = document.querySelectorAll('.hcell').length;
  return {
    ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null,
    title: !!document.querySelector('#titleScreen'),
    cards: cards, cells: cells,
    hanjaData: (window.HJ_HANJA || []).length,
    strokesLoaded: !!window.HJ_STROKES,
    notice: (document.querySelector('#swOfflineNotice') || {}).textContent || ''
  };
}"""


def store_seed(pg):
    pg.evaluate("""() => {
      const l = (window.HJ_HANJA || []);
      for (let i = 0; i < 7 && i < l.length; i++) localStorage.setItem('hj.learned.' + l[i].trad, '1');
      for (let i = 0; i < 3 && i < l.length; i++) localStorage.setItem('hj.star.' + l[i].trad, '1');
      localStorage.setItem('hj.wrong', JSON.stringify([
        { id: 'w:test:1', mode: 'hun', src: 'test1', prompt: 'test1', ask: '훈음', correct: 'a b', chosen: 'c', at: 111 },
        { id: 'w:test:2', mode: 'hun', src: 'test2', prompt: 'test2', ask: '훈음', correct: 'd e', chosen: 'f', at: 111 }
      ]));
      localStorage.setItem('hj.daily.2026-12-17', JSON.stringify({ sh: 2, key: '2026-12-17' }));
    }""")


def enter_and_learn(pg):
    """아이가 하는 그대로: 시작하기 → 한자 탭 → 첫 카드 열기. (오프라인 학습 가능 여부)"""
    try:
        pg.evaluate("() => { const b = document.querySelector('#tsEnter'); if (b) b.click(); }")
        pg.wait_for_timeout(300)
        pg.evaluate("() => { const t = document.querySelector('[data-tab=\"hanja\"]'); if (t) t.click(); }")
        pg.wait_for_timeout(500)
        cards = pg.evaluate("() => document.querySelectorAll('.hcard').length")
        sheet = False
        if cards:
            pg.evaluate("() => document.querySelectorAll('.hcard')[0].click()")
            pg.wait_for_timeout(600)
            sheet = pg.evaluate("() => !!(document.querySelector('#sheetWrap') && document.querySelector('#sheetWrap').classList.contains('on'))")
        return cards, sheet
    except Exception as e:
        return -1, 'err:' + str(e)[:120]


def wait_cache(pg, name, n, timeout=90):
    t = time.time()
    last = None
    while time.time() - t < timeout:
        last = pg.evaluate(JS_CACHE, name)
        if last.get('n') == n:
            return last, True
        time.sleep(0.4)
    return last, False


def wait_active(pg, timeout=60):
    t = time.time()
    last = None
    while time.time() - t < timeout:
        last = pg.evaluate(JS_REG)
        if last.get('active') == 'activated' and last.get('installing') is None and last.get('waiting') is None:
            return last, True
        time.sleep(0.3)
    return last, False


def new_ctx(browser, quota=None):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    cdp = None
    if quota:
        cdp = ctx.new_cdp_session(pg)
        cdp.send('Storage.overrideQuotaForOrigin', {'origin': ORIGIN, 'quotaSize': quota})
    return ctx, pg, errs, cdp


def set_quota(cdp, quota):
    cdp.send('Storage.overrideQuotaForOrigin', {'origin': ORIGIN, 'quotaSize': quota})


def swap_sw(kind):
    src = BACKUP_OLD if kind == 'old' else NEW_SW
    (APP / 'sw.js').write_bytes(pathlib.Path(src).read_bytes())


def clear_req():
    with LOCK:
        REQ.clear()


def snapshot_req():
    with LOCK:
        return list(REQ)


def concat_errors(errs):
    return [e for e in errs if 'concat' in e.lower() or 'undefined' in e.lower() and 'reading' in e.lower()]


# ---------------- S1 ----------------
def s1(browser):
    print('\n=== S1 신규 설치 정상 · 오프라인 재접속 ===', flush=True)
    swap_sw('new')
    MODE['drop'] = MODE['fail'] = None
    ctx, pg, errs, _ = new_ctx(browser)
    clear_req()
    pg.goto(BASE, wait_until='load', timeout=90000)
    info, ok = wait_cache(pg, NEW_CACHE, 20)
    chk('S1 신규 설치: v24 프리캐시 20건 완료', ok, info)
    reg, okr = wait_active(pg)
    chk('S1 서비스워커 active', okr, reg)
    print('  precache', info, flush=True)
    # 오프라인 재접속
    pg.reload(wait_until='load')
    ctx.set_offline(True)
    t0 = time.time()
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(1200)
    st = pg.evaluate(JS_USABLE)
    cards, sheet = enter_and_learn(pg)
    st['cards_after'] = cards
    st['sheet_open'] = sheet
    st['load_ms'] = round((time.time() - t0) * 1000)
    pg.screenshot(path=str(SHOTS / 'S1-offline-hanja.png'))
    chk('S1 오프라인 재접속: 앱이 열리고 한자 카드 표시', cards and cards > 0, st)
    chk('S1 오프라인: 콘솔 오류 0', len(errs) == 0, errs[-5:])
    chk('S1 오프라인: concat/undefined 오류 0', not concat_errors(errs), concat_errors(errs)[:3])
    ctx.close()
    return st


# ---------------- S2 ----------------
def s2(browser):
    print('\n=== S2 신규 설치 · 쿼터 1.5MB (QA 재현) ===', flush=True)
    swap_sw('new')
    MODE['drop'] = MODE['fail'] = None
    ctx, pg, errs, cdp = new_ctx(browser, quota=1500000)
    clear_req()
    pg.goto(BASE, wait_until='load', timeout=90000)
    pg.wait_for_timeout(6000)
    keys = pg.evaluate(JS_KEYS)
    reg = pg.evaluate(JS_REG)
    v24 = pg.evaluate(JS_CACHE, NEW_CACHE)
    st = pg.evaluate(JS_USABLE)
    pg.screenshot(path=str(SHOTS / 'S2-quota-1.5MB-notice.png'))
    chk('S2 쿼터 1.5MB: 반쪽 v24 캐시를 남기지 않음', NEW_CACHE not in keys, {'keys': keys, 'v24': v24})
    chk('S2 쿼터 1.5MB: 서비스워커가 active가 아님(오프라인 준비 완료로 보지 않음)', reg.get('active') != 'activated', reg)
    chk('S2 쿼터 1.5MB: 화면에 오프라인 저장 실패 안내 표시', bool(st.get('notice')), {'notice': st.get('notice')})
    # 온라인 학습은 그대로
    cards, sheet = enter_and_learn(pg)
    chk('S2 쿼터 1.5MB: 온라인 학습 정상(카드 표시)', cards and cards > 0, {'cards': cards, 'sheet': sheet, 'ver': st.get('ver')})
    chk('S2 쿼터 1.5MB: 콘솔 오류 0', len(errs) == 0, errs[-5:])
    # 복구: 쿼터를 되돌리고 다시 열면 설치 재시도 → 성공
    set_quota(cdp, 64 * 1024 * 1024)
    pg.reload(wait_until='load')
    pg.wait_for_timeout(1500)
    info, ok = wait_cache(pg, NEW_CACHE, 20)
    reg2, okr = wait_active(pg)
    chk('S2 복구: 쿼터 회복 후 재설치 성공(20건)', ok, info.get('n') if isinstance(info, dict) else info)
    chk('S2 복구: 서비스워커 active', okr, reg2)
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(1000)
    cards2, _ = enter_and_learn(pg)
    pg.screenshot(path=str(SHOTS / 'S2-after-recovery-offline.png'))
    chk('S2 복구: 오프라인 재접속에서 학습 가능', cards2 and cards2 > 0, {'cards': cards2})
    ctx.close()


# ---------------- S3 ----------------
def s3(browser):
    print('\n=== S3 업데이트 설치 · 저장공간 부족(구버전 v23 정상 캐시) ===', flush=True)
    swap_sw('old')
    MODE['drop'] = MODE['fail'] = None
    ctx, pg, errs, cdp = new_ctx(browser, quota=64 * 1024 * 1024)
    clear_req()
    pg.goto(BASE, wait_until='load', timeout=90000)
    info, ok = wait_cache(pg, OLD_CACHE, 21)
    reg, okr = wait_active(pg)
    chk('S3 준비: 구버전 v23 프리캐시 21건', ok, info.get('n'))
    chk('S3 준비: 구버전 서비스워커 active', okr, reg)
    store_seed(pg)
    before = pg.evaluate(JS_STORE)
    chk('S3 준비: 학습기록 심기', before['learned'] == 7 and before['stars'] == 3 and before['wrong'] == 2 and before['daily'], before)
    # 저장공간 압박: 지금 사용량 + 1MB 만 남긴다
    est = pg.evaluate("async () => await navigator.storage.estimate()")
    usage = est.get('usage') or 0
    tight = usage + 1000000
    set_quota(cdp, tight)
    # 새 워커(v24) 배포
    swap_sw('new')
    clear_req()
    pg.reload(wait_until='load')
    pg.wait_for_timeout(9000)
    keys = pg.evaluate(JS_KEYS)
    reg2 = pg.evaluate(JS_REG)
    v23 = pg.evaluate(JS_CACHE, OLD_CACHE)
    v24 = pg.evaluate(JS_CACHE, NEW_CACHE)
    after = pg.evaluate(JS_STORE)
    st = pg.evaluate(JS_USABLE)
    pg.screenshot(path=str(SHOTS / 'S3-quota-update-preserved.png'))
    chk('S3 저장공간 부족: 구버전 v23 캐시 그대로(21건)', v23.get('n') == 21, {'v23': v23.get('n'), 'v24': v24.get('n'), 'keys': keys})
    chk('S3 저장공간 부족: 반쪽 v24 캐시 없음', NEW_CACHE not in keys, keys)
    chk('S3 저장공간 부족: 학습기록 보존', after == before, {'before': before, 'after': after})
    # 오프라인 재접속 — 구버전 캐시로 계속 열려야 한다
    ctx.set_offline(True)
    t0 = time.time()
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(1200)
    st_off = pg.evaluate(JS_USABLE)
    cards, sheet = enter_and_learn(pg)
    st_off['cards_after'] = cards
    st_off['sheet_open'] = sheet
    st_off['load_ms'] = round((time.time() - t0) * 1000)
    pg.screenshot(path=str(SHOTS / 'S3-offline-still-works.png'))
    chk('S3 저장공간 부족: 오프라인 재접속에서 학습 가능(카드 0장 아님)', cards and cards > 0, st_off)
    chk('S3 저장공간 부족: concat/undefined 오류 0', not concat_errors(errs), concat_errors(errs)[:3])
    chk('S3 저장공간 부족: 콘솔 오류 0', len(errs) == 0, errs[-5:])
    after2 = pg.evaluate(JS_STORE)
    chk('S3 저장공간 부족: 오프라인 재접속 후에도 학습기록 보존', after2 == before, {'before': before, 'after2': after2})
    ctx.close()
    return {'usage': usage, 'quota': tight, 'v23': v23, 'v24': v24}


# ---------------- S4 ----------------
def s4(browser):
    print('\n=== S4 신규 설치 · 네트워크 중단 ===', flush=True)
    swap_sw('new')
    MODE['drop'] = 'data-strokes.js'
    MODE['fail'] = None
    ctx, pg, errs, _ = new_ctx(browser, quota=64 * 1024 * 1024)
    clear_req()
    pg.goto(BASE, wait_until='load', timeout=90000)
    pg.wait_for_timeout(7000)
    keys = pg.evaluate(JS_KEYS)
    reg = pg.evaluate(JS_REG)
    st = pg.evaluate(JS_USABLE)
    pg.screenshot(path=str(SHOTS / 'S4-network-drop-notice.png'))
    chk('S4 네트워크 중단: 반쪽 v24 캐시 없음', NEW_CACHE not in keys, keys)
    chk('S4 네트워크 중단: 서비스워커 active 아님', reg.get('active') != 'activated', reg)
    chk('S4 네트워크 중단: 안내 표시', bool(st.get('notice')), {'notice': st.get('notice')})
    cards, _ = enter_and_learn(pg)
    chk('S4 네트워크 중단: 온라인 학습 정상', cards and cards > 0, {'cards': cards})
    chk('S4 네트워크 중단: 콘솔 오류 0', len(errs) == 0, errs[-5:])
    # 복구
    MODE['drop'] = None
    pg.reload(wait_until='load')
    pg.wait_for_timeout(1500)
    info, ok = wait_cache(pg, NEW_CACHE, 20)
    reg2, okr = wait_active(pg)
    chk('S4 복구: 연결 회복 후 재설치 성공(20건)', ok, info.get('n'))
    chk('S4 복구: 서비스워커 active', okr, reg2)
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(1000)
    cards2, _ = enter_and_learn(pg)
    pg.screenshot(path=str(SHOTS / 'S4-after-recovery-offline.png'))
    chk('S4 복구: 오프라인 학습 가능', cards2 and cards2 > 0, {'cards': cards2})
    ctx.close()


# ---------------- S5 ----------------
def s5(browser):
    print('\n=== S5 정상 업데이트 v23 → v24 ===', flush=True)
    swap_sw('old')
    MODE['drop'] = MODE['fail'] = None
    ctx, pg, errs, cdp = new_ctx(browser, quota=64 * 1024 * 1024)
    pg.goto(BASE, wait_until='load', timeout=90000)
    info, ok = wait_cache(pg, OLD_CACHE, 21)
    reg, okr = wait_active(pg)
    chk('S5 준비: v23 프리캐시 21건 · active', ok and okr, {'n': info.get('n'), 'reg': reg})
    store_seed(pg)
    before = pg.evaluate(JS_STORE)
    swap_sw('new')
    clear_req()
    # 페이지를 다시 열지 않고 업데이트만 건다 — 프리캐시 다운로드만 따로 세기 위해서
    pg.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); if (r) await r.update(); }")
    t0 = time.time()
    info24, ok24 = wait_cache(pg, NEW_CACHE, 20)
    reg2, okr2 = wait_active(pg)
    dur = round(time.time() - t0, 2)
    reqs = snapshot_req()
    keys = pg.evaluate(JS_KEYS)
    after = pg.evaluate(JS_STORE)
    appver = pg.evaluate("() => (window.__hanjaApp && window.__hanjaApp.appVersion) || null")
    chk('S5 업데이트: v24 프리캐시 20건', ok24, {'n': info24.get('n'), 'sec': dur})
    chk('S5 업데이트: 구버전 v23 캐시 정리', OLD_CACHE not in keys, keys)
    chk('S5 업데이트: 학습기록 보존', after == before, {'before': before, 'after': after})
    # 중복 다운로드: 파일별 요청 횟수 (index.html은 페이지 이동 1회 + 프리캐시 1회까지 허용)
    counts = {}
    for p, b in reqs:
        if '/happystudy/hanja-chinese/' not in p:
            continue
        name = p.split('/hanja-chinese/')[1]
        counts[name] = counts.get(name, 0) + 1
    dup = {k: v for k, v in counts.items() if v > 1}
    chk('S5 업데이트: 파일별 중복 다운로드 0', not dup, {'counts': counts, 'dup': dup})
    chk('S5 업데이트: 콘솔 오류 0', len(errs) == 0, errs[-5:])
    # 오프라인 재접속
    pg.reload(wait_until='load')
    pg.wait_for_timeout(800)
    appver2 = pg.evaluate("() => (window.__hanjaApp && window.__hanjaApp.appVersion) || null")
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(1200)
    st = pg.evaluate(JS_USABLE)
    cards, sheet = enter_and_learn(pg)
    pg.screenshot(path=str(SHOTS / 'S5-v24-offline.png'))
    chk('S5 업데이트: 오프라인 재접속 v24 학습', (st.get('ver') == 'v24' or appver2 == 'v24') and (cards or 0) > 0,
        {'ver': st.get('ver'), 'appver': appver2, 'cards': cards, 'sheet': sheet})
    ctx.close()
    return {'requests': len(reqs), 'counts': counts, 'dur': dur, 'cache': info24}


# ---------------- S6 ----------------
def s6(browser):
    print('\n=== S6 업데이트 중 네트워크 중단(기존 정상 캐시) ===', flush=True)
    swap_sw('old')
    MODE['drop'] = MODE['fail'] = None
    ctx, pg, errs, _ = new_ctx(browser, quota=64 * 1024 * 1024)
    pg.goto(BASE, wait_until='load', timeout=90000)
    info, ok = wait_cache(pg, OLD_CACHE, 21)
    reg, okr = wait_active(pg)
    chk('S6 준비: v23 프리캐시 21건 · active', ok and okr, {'n': info.get('n')})
    store_seed(pg)
    before = pg.evaluate(JS_STORE)
    swap_sw('new')
    MODE['drop'] = 'data-strokes.js'
    pg.reload(wait_until='load')
    pg.wait_for_timeout(8000)
    keys = pg.evaluate(JS_KEYS)
    v23 = pg.evaluate(JS_CACHE, OLD_CACHE)
    after = pg.evaluate(JS_STORE)
    chk('S6 업데이트 중 연결 끊김: 구버전 v23 캐시 그대로(21건)', v23.get('n') == 21 and NEW_CACHE not in keys, {'v23': v23.get('n'), 'keys': keys})
    chk('S6 업데이트 중 연결 끊김: 학습기록 보존', after == before, {'before': before, 'after': after})
    MODE['drop'] = None
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000)
    pg.wait_for_timeout(1200)
    cards, sheet = enter_and_learn(pg)
    pg.screenshot(path=str(SHOTS / 'S6-update-drop-offline.png'))
    chk('S6 업데이트 중 연결 끊김: 오프라인 재접속 학습 가능', cards and cards > 0, {'cards': cards, 'sheet': sheet})
    chk('S6 업데이트 중 연결 끊김: concat/undefined 오류 0', not concat_errors(errs), concat_errors(errs)[:3])
    ctx.close()


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--no-sandbox'])
        summary = {}
        try:
            summary['S1'] = s1(browser)
            s2(browser)
            summary['S3'] = s3(browser)
            s4(browser)
            summary['S5'] = s5(browser)
            s6(browser)
        finally:
            try:
                swap_sw('new')
            except Exception:
                pass
            browser.close()
    passed = sum(1 for r in RESULTS if r['pass'])
    out = {'when': time.strftime('%Y-%m-%d %H:%M:%S'), 'total': len(RESULTS), 'pass': passed,
           'fail': len(RESULTS) - passed, 'checks': RESULTS, 'summary': summary}
    (OUT / 'results-v24.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n==== %d/%d PASS ====' % (passed, len(RESULTS)), flush=True)
    for r in RESULTS:
        if not r['pass']:
            print('FAILED:', r['check'], json.dumps(r['detail'], ensure_ascii=False)[:400], flush=True)
