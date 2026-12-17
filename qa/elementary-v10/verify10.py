#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""초등 공부방 v10 — 수학 71단원 엄마·선생님 스타일 심층 설명 검증 (Playwright 390×844)

  A. 데이터: 71단원 · 단원마다 4~5단계 · 316단계 전부 설명(s)+예시(ex)+팁(tip)
  B. 대표 단원(1·2·3·5·6학년) 렌더링: 설명·예시 풀이·선생님 한마디가 화면에 실제로 보임
  C. 71단원 × 전 단계 넘침·잘림 0 (가로 스크롤·상자 밖·글자 잘림), 단계 이동 정상
  D. 콘솔 오류 0건
  E. 공개 PWA 테스트 리모컨 0건
  F. 서비스워커 캐시 elementary-v10 · 오프라인에서 앱 열림
"""
import json, pathlib, threading, http.server, socketserver, urllib.parse, sys

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[1]
HS = WS / 'work' / 'happystudy'
PORT = 8910
SHOTS = HERE / 'shots'
SHOTS.mkdir(exist_ok=True)


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, path):
        q = urllib.parse.urlsplit(path).path
        if q.startswith('/happystudy/'):
            return str(HS / q[len('/happystudy/'):])
        if q == '/happystudy':
            return str(HS)
        return str(HS / q.lstrip('/'))


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


httpd = Srv(('127.0.0.1', PORT), Handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BASE = f'http://127.0.0.1:{PORT}/happystudy/'
results, console_errors = [], []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:600]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:300]))


JS_HELPERS = r"""
window.__t = {
  screen(){ return [...document.querySelectorAll('.screen')].filter(s=>!s.hidden).map(s=>s.id); },
  units(){ const T=window.__EL_TEST__; return T ? Object.keys(T.MATH_CONCEPTS).map(k => ({id:k, name:T.MATH_CONCEPTS[k].name, n:T.MATH_CONCEPTS[k].steps.length})) : []; },
  meta(){ const T=window.__EL_TEST__; return T ? T.__v10 || null : null; },
  step(){ const q=id=>document.getElementById(id);
    const g=id=>{const e=q(id); return e?e.textContent:''};
    const ex=q('conceptEx'), tip=q('conceptTip');
    const card=document.querySelector('.concept-card').getBoundingClientRect();
    const st=q('conceptStage');
    const box=(e)=>{ if(!e || e.hidden) return null; const r=e.getBoundingClientRect(); return {l:Math.round(r.left), r:Math.round(r.right), t:Math.round(r.top), b:Math.round(r.bottom), ch:e.clientHeight, sh:e.scrollHeight, cw:e.clientWidth, sw:e.scrollWidth, clipped:e.scrollHeight>e.clientHeight+1 || e.scrollWidth>e.clientWidth+1}; };
    return {
      chip:g('conceptStepChip'), title:g('conceptStepTitle'), say:g('conceptSay'),
      ex: g('conceptExBody'), tip: g('conceptTipBody'),
      exHidden: ex.hidden, tipHidden: tip.hidden,
      boxSay: box(q('conceptSay')), boxEx: box(ex), boxTip: box(tip), boxStage: box(st),
      stageLen: st.innerHTML.length, anim: st.getAnimations ? st.getAnimations({subtree:true}).length : -1,
      dots: document.querySelectorAll('#conceptDots span').length,
      docW: document.documentElement.scrollWidth, innerW: window.innerWidth,
      scrW: document.getElementById('screen-concept').scrollWidth,
      scrC: document.getElementById('screen-concept').clientWidth,
      cardW: Math.round(card.width), nextDis: document.getElementById('conceptNext').disabled,
      prevDis: document.getElementById('conceptPrev').disabled,
      quizText: document.getElementById('conceptQuiz').textContent
    }; },
  scrollBottom(){ const s=document.getElementById('screen-concept'); s.scrollTop = s.scrollHeight; },
  bottomView(){ const s=document.getElementById('screen-concept'); const q=document.getElementById('conceptQuiz').getBoundingClientRect();
    const vh=window.innerHeight; return {top:Math.round(q.top), bottom:Math.round(q.bottom), vh, inView: q.top>=0 && q.bottom<=vh+1, scrollTop:Math.round(s.scrollTop)}; },
  clearRemote(){ return {btn: !!document.getElementById('hjTestBtn') || !!document.getElementById('hjTestPanel'),
                        hook: typeof window.__EL_TEST__ !== 'undefined', panel: document.querySelectorAll('[id^="hjTest"]').length}; }
};
"""


def new_page(ctx, errors=True):
    pg = ctx.new_page()
    if errors:
        pg.on('console', lambda m: console_errors.append('console: ' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: console_errors.append('pageerror: ' + str(e)))
    return pg


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg = new_page(ctx)
        pg.goto(BASE + 'elementary/?eldebug=1', wait_until='domcontentloaded', timeout=40000)
        pg.wait_for_timeout(700)
        pg.evaluate(JS_HELPERS)
        if pg.is_visible('#tsStart'):
            pg.click('#tsStart'); pg.wait_for_timeout(350)
        if pg.evaluate("window.__t.screen()") == ['screen-grade']:
            pg.click('[data-grade="3"]'); pg.wait_for_timeout(350)

        # ============ A. 데이터 ============
        units = pg.evaluate("window.__t.units()")
        total = sum(u['n'] for u in units)
        chk('A1 수학 개념 애니메이션 71단원', len(units) == 71, len(units))
        chk('A2 단원마다 4~5단계 · 모두 316단계', all(4 <= u['n'] <= 5 for u in units) and total == 316, [u['n'] for u in units if not 4 <= u['n'] <= 5][:5] + [total])

        # 모든 단계 원문 길이 (브라우저에서 데이터 직접 확인)
        lens = pg.evaluate("""(() => {
          const T = window.__EL_TEST__, out = {bad: [], n: 0};
          Object.keys(T.MATH_CONCEPTS).forEach(k => {
            T.MATH_CONCEPTS[k].steps.forEach((s, i) => {
              out.n++;
              const miss = [];
              if (!s.s || s.s.length < 60) miss.push('s' + (s.s ? s.s.length : 0));
              if (!s.ex || s.ex.length < 15) miss.push('ex' + (s.ex ? s.ex.length : 0));
              if (!s.tip || s.tip.length < 20) miss.push('tip' + (s.tip ? s.tip.length : 0));
              if (miss.length) out.bad.push(k + '[' + i + ']:' + miss.join(','));
            });
          });
          return out;
        })()""")
        chk('A3 316단계 전부 설명(60자+)·예시(15자+)·팁(20자+)', lens['n'] == 316 and not lens['bad'], lens['bad'][:6])

        # ============ B. 대표 단원 렌더링 ============
        REPR = [
            (1, 'm1g-3', 0, 'v10-g1-add', '덧셈과 뺄셈'),
            (2, 'm2-2', 2, 'v10-g2-gugu', '곱셈구구'),
            (3, 'm3-1', 0, 'v10-g3-add-sub', '덧셈과 뺄셈'),
            (5, 'm5-5', 1, 'v10-g5-frac', '분수의 덧셈과 뺄셈'),
            (6, 'm6-4', 0, 'v10-g6-ratio', '비와 비율'),
        ]
        rep_fail = []
        for g, uid, idx, shot, nm in REPR:
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(%d)" % g)
            pg.wait_for_timeout(120)
            pg.evaluate("window.__EL_TEST__.openConcept(%s, {grade:%d, subject:'math'})" % (json.dumps(uid), g))
            pg.wait_for_timeout(260)
            for _ in range(idx):
                pg.evaluate("document.getElementById('conceptNext').click()")
                pg.wait_for_timeout(110)
            pg.wait_for_timeout(500)
            st = pg.evaluate("window.__t.step()")
            ok = (pg.evaluate("window.__t.screen()") == ['screen-concept'] and nm in pg.evaluate("document.getElementById('conceptMode').textContent")
                  and len(st['say']) >= 60 and not st['exHidden'] and len(st['ex']) >= 15
                  and not st['tipHidden'] and len(st['tip']) >= 20 and st['anim'] > 0
                  and st['docW'] <= st['innerW'])
            if not ok:
                rep_fail.append((uid, st['chip'], len(st['say']), st['exHidden'], len(st['ex']), st['tipHidden'], len(st['tip']), st['anim'], st['docW']))
            # 예시·팁 박스가 화면 안에 있고 잘리지 않는지
            if st['boxEx'] and (st['boxEx']['clipped'] or st['boxEx']['r'] > st['innerW'] + 0.5 or st['boxEx']['l'] < -0.5):
                rep_fail.append((uid, 'exbox', st['boxEx']))
            if st['boxTip'] and (st['boxTip']['clipped'] or st['boxTip']['r'] > st['innerW'] + 0.5):
                rep_fail.append((uid, 'tipbox', st['boxTip']))
            if st['boxSay'] and (st['boxSay']['clipped'] or st['boxSay']['sw'] > st['boxSay']['cw'] + 1):
                rep_fail.append((uid, 'saybox', st['boxSay']))
            pg.screenshot(path=str(SHOTS / (shot + '.png')))
            # 하단 '문제 풀러 가기'까지 스크롤해 실제로 보이는지
            pg.evaluate("window.__t.scrollBottom()")
            pg.wait_for_timeout(200)
            bv = pg.evaluate("window.__t.bottomView()")
            if not bv['inView']:
                rep_fail.append((uid, 'bottom', bv))
            pg.screenshot(path=str(SHOTS / (shot + '-bottom.png')))
            pg.evaluate("document.getElementById('conceptBack').click()")
            pg.wait_for_timeout(120)
        chk('B1 1·2·3·5·6학년 대표 단원: 설명·예시·팁 렌더 + 가로 넘침 0 + 하단 버튼 도달', not rep_fail, rep_fail[:4])

        # ============ C. 71단원 × 전 단계 넘침·잘림 0 ============
        pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(3)")
        bad = []
        checked = 0
        for u in units:
            uid, n = u['id'], u['n']
            g = 1 if uid.startswith('m1g') else int(uid[1])
            pg.evaluate("window.__EL_TEST__.state.hasGrade = true; window.__EL_TEST__.chooseGrade(%d)" % g)
            pg.wait_for_timeout(60)
            pg.evaluate("window.__EL_TEST__.openConcept(%s, {grade:%d, subject:'math'})" % (json.dumps(uid), g))
            pg.wait_for_timeout(130)
            if pg.evaluate("window.__t.screen()") != ['screen-concept']:
                bad.append((uid, 'no-open'))
                continue
            for i in range(n):
                st = pg.evaluate("window.__t.step()")
                checked += 1
                if ('%d / %d' % (i + 1, n)) not in st['chip']:
                    bad.append((uid, i, 'chip', st['chip']))
                if st['dots'] != n:
                    bad.append((uid, i, 'dots', st['dots'], n))
                if st['exHidden'] or st['tipHidden'] or len(st['say']) < 60:
                    bad.append((uid, i, 'text', len(st['say']), st['exHidden'], st['tipHidden']))
                if st['docW'] > st['innerW'] + 0.5 or st['scrW'] > st['scrC'] + 1:
                    bad.append((uid, i, 'width', st['docW'], st['innerW'], st['scrW'], st['scrC']))
                for key in ('boxSay', 'boxEx', 'boxTip', 'boxStage'):
                    b = st[key]
                    if b and (b['clipped'] or b['r'] > st['innerW'] + 0.5 or b['l'] < -0.5):
                        bad.append((uid, i, key, b))
                if st['stageLen'] < 80 or st['anim'] <= 0:
                    bad.append((uid, i, 'stage', st['stageLen'], st['anim']))
                if i == 0 and not st['prevDis']:
                    bad.append((uid, 'prev-not-disabled'))
                if i == n - 1:
                    if not st['nextDis'] or '문제 풀러 가기' not in st['quizText']:
                        bad.append((uid, 'last', st['nextDis'], st['quizText']))
                if i < n - 1:
                    pg.evaluate("document.getElementById('conceptNext').click()")
                    pg.wait_for_timeout(70)
            pg.evaluate("document.getElementById('conceptBack').click()")
            pg.wait_for_timeout(60)
        chk('C1 71단원 전 단계 렌더 · 넘침·잘림 0 · 단계 이동 정상 (%d단계 확인)' % checked, not bad, bad[:6])

        # ============ D. 콘솔 오류 ============
        chk('D1 콘솔 오류 0건', len([e for e in console_errors if 'favicon' not in e]) == 0, console_errors[:4])

        # ============ E. 공개 PWA 리모컨 ============
        pg2 = new_page(ctx)
        pg2.goto(BASE + 'elementary/', wait_until='domcontentloaded')
        pg2.wait_for_timeout(700)
        remote = pg2.evaluate(JS_HELPERS + "\nwindow.__t.clearRemote();")
        chk('E1 공개 PWA 🧪 리모컨 0건', (not remote['btn']) and (not remote['hook']) and remote['panel'] == 0, remote)

        # ============ F. 서비스워커 · 오프라인 ============
        pg2.evaluate("navigator.serviceWorker.register('./sw.js').then(()=>navigator.serviceWorker.ready)")
        pg2.wait_for_timeout(2200)
        pg2.reload(wait_until='domcontentloaded')
        pg2.wait_for_timeout(800)
        ctrl = pg2.evaluate("!!navigator.serviceWorker.controller")
        keys = pg2.evaluate("async () => (await caches.keys()).join(',')")
        chk('F1 서비스워커 제어 · 캐시 elementary-v10', ctrl and 'elementary-v10' in str(keys), [ctrl, keys])
        cached = pg2.evaluate("caches.open('elementary-v10').then(c=>c.keys()).then(a=>a.map(r=>new URL(r.url).pathname))")
        chk('F2 캐시에 index·표지·글꼴', any(x.endswith('/elementary/index.html') for x in cached) and
            any(x.endswith('study-cover.webp') for x in cached) and any(x.endswith('pretendard-var.woff2') for x in cached), cached)
        ctx.set_offline(True)
        try:
            pg2.reload(wait_until='domcontentloaded', timeout=30000)
            pg2.wait_for_timeout(900)
            ok = pg2.is_visible('#titleScreen') and '초등 공부방' in pg2.inner_text('#titleScreen')
            chk('F3 오프라인에서 앱 열림', ok, '')
        except Exception as e:
            chk('F3 오프라인에서 앱 열림', False, str(e)[:200])
        ctx.set_offline(False)
        browser.close()

    total_n = len(results)
    passed = len([r for r in results if r['ok']])
    print(f'TOTAL {total_n} PASS {passed} FAIL {total_n - passed}')
    print('console_errors', len(console_errors), console_errors[:3])
    (HERE / 'verify10-results.json').write_text(json.dumps({
        'total': total_n, 'passed': passed, 'results': results, 'console_errors': console_errors
    }, ensure_ascii=False, indent=2), encoding='utf-8')
    print('RESULT', 'PASS' if passed == total_n else 'FAIL')
    return 0 if passed == total_n else 1


if __name__ == '__main__':
    sys.exit(run())
