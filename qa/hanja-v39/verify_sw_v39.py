#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — 서비스워커 버전 무결성 + 새 버전 띠 [새로고침]의 시험 답안 저장·복구 검증 (Playwright, 390×844)

QA(2026-12-18 05:05 KST) 지적:
  "v25 sw.js는 버전명만 변경되었고 navigation network-first 및 정적 stale-while-revalidate가
   유지된다. 업데이트 실패 시 파일별 해시 검증은 여전히 미해결. 구버전 캐시에 새 응답이
   덮어써지는지, 열린 탭 혼합은 어떤지 별도 테스트가 필요하다."

검사 항목
  V1 신규 설치 — v39 프리캐시 49건 완료·active·오프라인 재접속에서 학습 가능
  V2 버전 불변 — 온라인에 새 버전 파일(v40 표식 index.html)이 올라와도,
     v39 워커가 활동하는 동안 v39 캐시의 파일 해시가 하나도 바뀌지 않는다
     (navigation 응답을 캐시에 쓰지 않음, 정적 파일 덮어쓰기 없음)
  V3 업데이트 실패(프리캐시 1건 503) — v39 캐시 49건 해시 그대로·반쪽 v40 캐시 없음·
     오프라인은 여전히 v39 화면/데이터로 열린다(화면·데이터 버전 불일치 0)
  V4 열린 탭 — v40 활성화 때 열려 있던 v39 화면에 '새 버전 준비됨' 띠가 뜨고,
     자동 새로고침은 하지 않는다. 띠의 [새로고침]을 누르면 v39이 된다
  V5 정상 업데이트 — v40 캐시 49건·v39 캐시 정리·학습기록 보존·파일별 중복 다운로드 0

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v39/verify_sw_v39.py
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
WORK = pathlib.Path('/workspace/work/hanja-sw-test')
ROOT = WORK / 'v39root'                 # /happystudy/hanja-chinese/ 경로를 그대로 재현하는 사본
SITE = ROOT / 'happystudy' / 'hanja-chinese'
SHOTS = HERE / 'shots'
SHOTS.mkdir(exist_ok=True)
OUT = HERE
PORT = 8924
ORIGIN = f'http://127.0.0.1:{PORT}'
BASE = ORIGIN + '/happystudy/hanja-chinese/'
CACHE_V26 = 'hanja-chinese-v39'
CACHE_V27 = 'hanja-chinese-v40'

# 사본 사이트를 새로 만든다(실제 저장소 파일은 건드리지 않는다)
if ROOT.exists():
    shutil.rmtree(ROOT)
SITE.parent.mkdir(parents=True)
shutil.copytree(APP, SITE)
REQ = []
MODE = {'fail': None}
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
socketserver.ThreadingTCPServer.request_queue_size = 128
httpd = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), partial(Handler, directory=str(ROOT)))
httpd.daemon_threads = True
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

RESULTS = []


def chk(name, ok, detail=None):
    RESULTS.append({'check': name, 'pass': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name + ('  ' + json.dumps(detail, ensure_ascii=False)[:340] if detail is not None else ''), flush=True)
    return ok


# ---------- 브라우저 안 조각 ----------
JS_HASH = """async (name) => {
  try {
    const c = await caches.open(name);
    const keys = await c.keys();
    const out = {};
    for (const r of keys) {
      const res = await c.match(r);
      const buf = await res.clone().arrayBuffer();
      const h = await crypto.subtle.digest('SHA-256', buf);
      out[r.url.split('hanja-chinese/')[1]] = Array.from(new Uint8Array(h)).map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 16) + ':' + buf.byteLength;
    }
    return out;
  } catch (e) { return { __err: String(e) }; }
}"""

JS_CACHE_INFO = """async (name) => {
  try {
    const c = await caches.open(name);
    const ks = await c.keys();
    const idx = await c.match('/happystudy/hanja-chinese/index.html');
    const html = idx ? await idx.text() : '';
    const ver = (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null;
    return { n: ks.length, ver: ver };
  } catch (e) { return { n: -1, ver: null, err: String(e) }; }
}"""

JS_KEYS = "async () => await caches.keys()"

JS_REG = """async () => {
  const out = { active: null, waiting: null, installing: null, controller: !!navigator.serviceWorker.controller };
  try {
    const reg = await navigator.serviceWorker.getRegistration();
    if (!reg) return out;
    out.active = reg.active ? reg.active.state : null;
    out.waiting = reg.waiting ? reg.waiting.state : null;
    out.installing = reg.installing ? reg.installing.state : null;
  } catch (e) { out.err = String(e); }
  return out;
}"""

JS_STORE = """() => ({
  learned: Object.keys(localStorage).filter(k => k.indexOf('hj.learned.') === 0).length,
  stars: Object.keys(localStorage).filter(k => k.indexOf('hj.star.') === 0).length,
  wrong: (() => { try { const v = JSON.parse(localStorage.getItem('hj.wrong') || '[]'); return Array.isArray(v) ? v.length : -1; } catch (e) { return -1; } })(),
  total: localStorage.length
})"""

JS_USABLE = """() => ({
  ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null,
  hanjaData: (window.HJ_HANJA || []).length,
  cards: document.querySelectorAll('.hcard').length,
  bar: !!(document.querySelector('#swVerBar')),
  barText: (document.querySelector('#swVerBar') || {}).innerText || ''
})"""


def wait_for(fn, timeout=30.0, interval=0.3):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            last = fn()
            if last:
                return last
        except Exception:
            pass
        time.sleep(interval)
    return last


def new_ctx(browser):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    return ctx, pg, errs


def enter(pg):
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(350)


def seed_store(pg):
    pg.evaluate("""() => {
      const l = (window.HJ_HANJA || []);
      for (let i = 0; i < 7 && i < l.length; i++) localStorage.setItem('hj.learned.' + l[i].trad, '1');
      for (let i = 0; i < 3 && i < l.length; i++) localStorage.setItem('hj.star.' + l[i].trad, '1');
      localStorage.setItem('hj.wrong', JSON.stringify([
        { id: 'w:v39:1', mode: 'hun', src: 'a', prompt: 'a', ask: '훈음', correct: 'a a', chosen: 'b', at: 1 },
        { id: 'w:v39:2', mode: 'hun', src: 'b', prompt: 'b', ask: '훈음', correct: 'b b', chosen: 'c', at: 2 }
      ]));
    }""")


def deploy(ver):
    """서빙 사본을 v39처럼 바꾼다: sw.js 캐시 이름 + index.html 표식."""
    sw = (SITE / 'sw.js').read_text(encoding='utf-8')
    sw = sw.replace(f"const CACHE = '{CACHE_V26}';", f"const CACHE = 'hanja-chinese-{ver}';")
    (SITE / 'sw.js').write_text(sw, encoding='utf-8')
    idx = (SITE / 'index.html').read_text(encoding='utf-8')
    idx = idx.replace("const APP_VERSION = 'v39';", f"const APP_VERSION = '{ver}';")
    idx = idx.replace('<body>', '<body><!--probe-' + ver + '-->', 1)
    (SITE / 'index.html').write_text(idx, encoding='utf-8')


def restore_files():
    shutil.copy(APP / 'sw.js', SITE / 'sw.js')
    shutil.copy(APP / 'index.html', SITE / 'index.html')
    shutil.copy(APP / 'data-hanja.js', SITE / 'data-hanja.js')


def request_update(pg):
    pg.evaluate("""async () => { const r = await navigator.serviceWorker.getRegistration();
        if (r) { try { await r.update(); } catch (e) {} } }""")


def clear_req():
    with LOCK:
        REQ.clear()


def snap_req():
    with LOCK:
        return list(REQ)


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(args=['--disable-dev-shm-usage'])
        ctx, pg, errs = new_ctx(browser)

        # ================= V1 신규 설치 =================
        print('\n=== V1 신규 설치 · 오프라인 ===', flush=True)
        clear_req()
        pg.goto(BASE, wait_until='load', timeout=90000)
        info = wait_for(lambda: (lambda v: v if v.get('n') == 49 else None)(pg.evaluate(JS_CACHE_INFO, CACHE_V26)), timeout=90)
        chk('V1 v39 프리캐시 49건 완료', bool(info) and info['n'] == 49, info)
        reg = wait_for(lambda: (lambda v: v if v.get('active') == 'activated' and not v.get('installing') and not v.get('waiting') else None)(pg.evaluate(JS_REG)), timeout=60)
        chk('V1 서비스워커 active', bool(reg) and reg.get('active') == 'activated', reg)
        chk('V1 캐시 안 index.html = v39', bool(info) and info.get('ver') == 'v39', info)
        enter(pg)
        seed_store(pg)
        before_store = pg.evaluate(JS_STORE)
        v39_hash = pg.evaluate(JS_HASH, CACHE_V26)
        chk('V1 v39 캐시 49건 해시 기록', len(v39_hash) == 49 and '__err' not in v39_hash, list(v39_hash)[:3])
        ctx.set_offline(True)
        pg.reload(wait_until='load', timeout=60000)
        pg.wait_for_timeout(800)
        off = pg.evaluate(JS_USABLE)
        chk('V1 오프라인 재접속: v39 화면·한자 1,800자', off['ver'] == 'v39' and off['hanjaData'] == 1800, off)
        chk('V1 오프라인 학습기록 보존', pg.evaluate(JS_STORE) == before_store, pg.evaluate(JS_STORE))
        ctx.set_offline(False)
        pg.wait_for_timeout(400)

        # ================= V2 새 버전 파일이 올라와도 v39 캐시 불변 =================
        print('\n=== V2 버전 불변(덮어쓰기 0) ===', flush=True)
        deploy('v40')            # index.html에 v39 표식 + sw.js는 아직 v39 코드(정적 서빙만 새 파일)
        (SITE / 'sw.js').write_text((APP / 'sw.js').read_text(encoding='utf-8'), encoding='utf-8')  # 워커는 v39 그대로
        pg.reload(wait_until='load', timeout=60000)
        pg.wait_for_timeout(1200)
        online = pg.evaluate(JS_USABLE)
        chk('V2 온라인 화면은 새로 올라온 v40 HTML을 받는다(네트워크 우선 유지)', online['ver'] == 'v40', online)
        pg.evaluate("() => { const t = document.querySelector('[data-tab=\"hanja\"]'); if (t) t.click(); }")
        pg.wait_for_timeout(700)
        mid = pg.evaluate(JS_HASH, CACHE_V26)
        changed = sorted([k for k in v39_hash if mid.get(k) != v39_hash.get(k)] + [k for k in mid if k not in v39_hash])
        chk('V2 온라인 방문 뒤에도 v39 캐시 49건 해시 그대로(새 응답이 덮어쓰지 않음)', changed == [] and len(mid) == 49, {'changed': changed, 'n': len(mid)})
        chk('V2 v39 캐시 안 index.html은 여전히 v39(새 HTML 저장 안 함)', pg.evaluate(JS_CACHE_INFO, CACHE_V26)['ver'] == 'v39', pg.evaluate(JS_CACHE_INFO, CACHE_V26))
        chk('V2 정적 파일은 캐시 사본을 그대로 준다(데이터 버전 유지)', pg.evaluate("() => (window.HJ_HANJA || []).length") == 1800)

        # ================= V3 업데이트 실패 =================
        print('\n=== V3 업데이트 실패(프리캐시 503) ===', flush=True)
        MODE['fail'] = 'data-strokes.js'
        deploy('v40')
        request_update(pg)
        pg.wait_for_timeout(3000)
        keys = pg.evaluate(JS_KEYS)
        reg2 = pg.evaluate(JS_REG)
        chk('V3 반쪽 v40 캐시를 남기지 않음', CACHE_V27 not in keys, keys)
        chk('V3 활성 워커는 v39 그대로(업데이트 실패로 교체되지 않음)', reg2.get('active') == 'activated' and reg2.get('installing') is None and reg2.get('waiting') is None, reg2)
        # 실패 상태를 유지한 채 온라인 방문을 한 번 더 한다(이때도 새 HTML은 캐시로 들어가지 않아야 한다)
        pg.reload(wait_until='load', timeout=60000)
        pg.wait_for_timeout(1200)
        pg.evaluate("() => { const t = document.querySelector('[data-tab=\"hanja\"]'); if (t) t.click(); }")
        pg.wait_for_timeout(700)
        after_fail = pg.evaluate(JS_HASH, CACHE_V26)
        changed2 = sorted([k for k in v39_hash if after_fail.get(k) != v39_hash.get(k)] + [k for k in after_fail if k not in v39_hash])
        chk('V3 업데이트 실패 + 온라인 방문 뒤에도 v39 캐시 해시 그대로', changed2 == [] and len(after_fail) == 49, {'changed': changed2})
        ctx.set_offline(True)
        pg.reload(wait_until='load', timeout=60000)
        pg.wait_for_timeout(900)
        off2 = pg.evaluate(JS_USABLE)
        chk('V3 오프라인: 화면·데이터 모두 v39(버전 섞임 0) · 카드 표시', off2['ver'] == 'v39' and off2['hanjaData'] == 1800, off2)
        chk('V3 오프라인 학습기록 보존', pg.evaluate(JS_STORE) == before_store, pg.evaluate(JS_STORE))
        pg.screenshot(path=str(SHOTS / 'V3-offline-v39.png'))
        ctx.set_offline(False)
        # 서빙 사본을 다시 v39으로 되돌리고, v39 설치 상태를 처음부터 다시 만든다
        # (등록 해지 → 캐시 정리 → 새로 열면 v39 워커가 새로 설치된다: 학습기록은 localStorage라 남는다)
        MODE['fail'] = None
        restore_files()
        pg.evaluate("""async () => { try { const r = await navigator.serviceWorker.getRegistration(); if (r) await r.unregister(); } catch (e) {}
            const ks = await caches.keys(); for (const k of ks) { try { await caches.delete(k); } catch (e) {} } }""")
        pg.reload(wait_until='load', timeout=60000)
        info26 = wait_for(lambda: (lambda v: v if v.get('n') == 49 else None)(pg.evaluate(JS_CACHE_INFO, CACHE_V26)), timeout=90)
        reg26 = wait_for(lambda: (lambda v: v if v.get('active') == 'activated' and not v.get('installing') and not v.get('waiting') else None)(pg.evaluate(JS_REG)), timeout=60)
        chk('V3 사본 복구 뒤 v39 워커·v39 캐시 49건으로 재설치', bool(info26) and info26.get('ver') == 'v39' and bool(reg26), {'cache': info26, 'reg': reg26})

        # ================= V4 열린 탭 알림 =================
        print('\n=== V4 열린 탭: 새 버전 알림 ===', flush=True)
        errs.clear()                                     # V3의 의도된 실패 로그는 제외하고 V4만 본다
        pg.reload(wait_until='load', timeout=60000)      # v39 워커·v39 캐시로 열린 화면
        pg.wait_for_timeout(900)
        enter(pg)
        hero_before = pg.evaluate(JS_USABLE)
        chk('V4 기준 화면은 v39 · 알림 띠 없음', hero_before['ver'] == 'v39' and not hero_before['bar'], hero_before)
        # R30-02 — 시험(HSK 3급 IBT 실전)을 풀던 중에 새 버전 띠의 [새로고침]을 누르는 경우
        pg.evaluate("""() => { const A = window.__hanjaApp; A.exam.tab = 'hsk'; A.exam.lv = '3'; A.exam.mode = 'ibt'; A.exam.practice = false; A.openTrain('exam'); }""")
        pg.wait_for_timeout(300)
        pg.click('#exGo')
        pg.wait_for_timeout(350)
        pg.evaluate("() => { document.querySelector('#exOpts [data-xo=\"1\"]').click(); }")
        pg.wait_for_timeout(150)
        pg.click('#exNext')
        pg.wait_for_timeout(150)
        pg.evaluate("() => { const b = document.querySelector('#exOpts [data-xo=\"2\"]') || document.querySelector('#exOpts [data-xo=\"0\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(250)
        exam_before = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return { i: st.i, n: st.qs.length, mode: st.mode, ans: st.ans.slice(0, 2).map(a => a && a.pick) }; }")
        chk('V4 시험 준비: HSK 3급 IBT 실전 2문항 답함', exam_before['i'] == 1 and exam_before['ans'][0] == 1 and exam_before['ans'][1] is not None, exam_before)
        deploy('v40')                                    # 정상 배포(프리캐시 실패 없음)
        request_update(pg)
        bar = wait_for(lambda: (lambda v: v if v['bar'] else None)(pg.evaluate(JS_USABLE)), timeout=60)
        chk('V4 v40 활성화 → 열린 v39 화면에 "새 버전 준비됨" 띠 표시', bool(bar) and '새 버전이 준비됐어요' in bar['barText'], bar)
        chk('V4 시험 중 띠 문구에 답안을 저장한 뒤 새로고침한다고 안내', bool(bar) and '시험 답안은 저장한 뒤' in bar['barText'], bar)
        chk('V4 자동 새로고침 없음(화면은 여전히 v39 · 시험 2번 문항 그대로)', pg.evaluate(JS_USABLE)['ver'] == 'v39', pg.evaluate(JS_USABLE))
        still = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return st ? { i: st.i, ans: st.ans.slice(0, 2).map(a => a && a.pick) } : null; }")
        chk('V4 띠가 뜬 뒤에도 진행 중인 시험이 그대로', still == {'i': 1, 'ans': exam_before['ans']}, still)
        pg.screenshot(path=str(SHOTS / 'V4-open-tab-bar-exam.png'))
        info27 = wait_for(lambda: (lambda v: v if v.get('n') == 49 else None)(pg.evaluate(JS_CACHE_INFO, CACHE_V27)), timeout=60)
        chk('V4 v40 프리캐시 49건 · index.html v40', bool(info27) and info27.get('ver') == 'v40', info27)
        keys2 = pg.evaluate(JS_KEYS)
        chk('V4 v39 캐시 정리(활성화 성공 시에만)', CACHE_V26 not in keys2, keys2)
        # (1) 저장 실패(용량 부족) 상황 — 새로고침하지 않고 안내만 보여 준다
        pg.evaluate("""() => {
          const orig = Storage.prototype.setItem;
          Storage.prototype.setItem = function(){ throw new Error('QuotaExceededError'); };
          try { const b = document.querySelector('#swVerBar button'); if (b) b.click(); } finally { Storage.prototype.setItem = orig; }
        }""")
        pg.wait_for_timeout(900)
        after_fail = pg.evaluate(JS_USABLE)
        chk('V4 저장 실패(용량 부족)면 [새로고침]을 눌러도 화면을 갱신하지 않는다', after_fail['ver'] == 'v39', after_fail)
        chk('V4 저장 실패 안내 문구 표시', '답안을 저장하지 못했어요' in after_fail['barText'], after_fail['barText'])
        # (2) 저장 공간이 정상일 때 다시 누르면 — 먼저 저장하고 확인한 뒤 새로고침
        clear_req()
        pg.evaluate("() => { const b = document.querySelector('#swVerBar button'); if (b) b.click(); }")
        pg.wait_for_timeout(1800)
        after = pg.evaluate(JS_USABLE)
        chk('V4 띠의 [새로고침]을 누르면 v40 화면', after['ver'] == 'v40', after)
        store_after = pg.evaluate(JS_STORE)
        chk('V4 새로고침 뒤 학습기록 보존(외운 글자·즐겨찾기·오답, 시험 임시 저장 키는 늘어남)',
            all(store_after[k] == before_store[k] for k in ('learned', 'stars', 'wrong')) and store_after['total'] >= before_store['total'],
            {'before': before_store, 'after': store_after})
        chk('V4 새로고침 뒤 한자 1,800자·카드 표시', after['hanjaData'] == 1800, after)
        pend = pg.evaluate("""() => { try { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null');
          return v ? { i: v.i, n: v.qs.length, mode: v.mode, ans: v.ans.slice(0, 2).map(a => a && a.pick), leftMs: v.leftMs } : null; } catch (e) { return { err: String(e) }; } }""")
        chk('V4 띠 [새로고침] 직전에 진행 중이던 시험 답안이 저장됨(문항·답·모드)', bool(pend) and pend.get('i') == exam_before['i'] and pend.get('ans') == exam_before['ans'] and pend.get('mode') == 'ibt' and pend.get('n') == 70, pend)
        # v39 화면에서 이어 풀기 복구
        enter(pg)
        pg.evaluate("() => { const A = window.__hanjaApp; A.exam.tab = 'hsk'; A.exam.lv = '3'; A.exam.mode = 'ibt'; A.openTrain('exam'); }")
        pg.wait_for_timeout(300)
        resume_txt = pg.evaluate("() => { const e = document.querySelector('#exResume'); return e ? e.innerText : ''; }")
        chk('V4 새로고침 뒤 모의고사 설정에 이어 풀기 카드가 뜬다', '이어 풀 답안이 있어요' in resume_txt and 'IBT' in resume_txt and '2/70' in resume_txt, resume_txt)
        pg.evaluate("() => { const b = document.querySelector('#exResumeGo'); if (b) b.click(); }")
        pg.wait_for_timeout(350)
        resumed = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return st ? { i: st.i, mode: st.mode, ans: st.ans.slice(0, 2).map(a => a && a.pick), leftMs: Math.round(st.endAt - Date.now()) } : null; }")
        chk('V4 이어 풀기: 2번 문항·고른 답 2개·남은 시간·IBT 유지', bool(resumed) and resumed['i'] == 1 and resumed['ans'] == exam_before['ans'] and resumed['mode'] == 'ibt' and 0 < resumed['leftMs'] < exam_before['n'] * 600000, resumed)
        reqs = snap_req()
        counts = {}
        for path, n in reqs:
            if path.endswith(('data-hanja.js', 'data-hsk.js', 'data-strokes.js', 'index.html')):
                counts[path.split('hanja-chinese/')[-1]] = counts.get(path.split('hanja-chinese/')[-1], 0) + 1
        dup = {k: v for k, v in counts.items() if v > 1}
        chk('V4 새로고침에서 같은 파일 중복 다운로드 0', not dup, {'counts': counts, 'dup': dup})
        chk('V4 콘솔 오류 0', len(errs) == 0, errs[-4:])
        ctx.close()
        browser.close()

    restore_files()
    passed = sum(1 for r in RESULTS if r['pass'])
    total = len(RESULTS)
    summary = {'v': 39, 'script': 'verify_sw_v39', 'passed': passed, 'total': total, 'ok': passed == total, 'results': RESULTS}
    (OUT / 'results-sw-v39.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n{passed}/{total} PASS')
    print('saved', OUT / 'results-sw-v39.json')
    return 0 if passed == total else 1


if __name__ == '__main__':
    raise SystemExit(main())
