#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v32 피클 미니앱 동기화 검증: 풀백 HTML(해시 일치) 로드 —
   · window.__PICKLE_MINIAPP__ 표식 있을 때: 🧪 리모컨 1개·동작 5개, v32 문항 데이터(iv10·iv38·iv39) 로드 + v32 기능(MK32·약점 복습/오답 보드/카드 시트) 존재
   · 표식 없을 때(공개형 환경): 🧪 0개 · __hjTestRemote off
"""
import sys, json, os, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_MULTI

ROOT = Path('/workspace/work/happystudy/qa/mk-v32-20261221')
PULLED = ROOT / 'mini-pulled-v32.html'
BACK = Path('/workspace/work/backup/20261221-mk-v32-miniapp')
RESULTS = []


def chk(name, cond, extra=''):
    RESULTS.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:240] if str(extra) else ''), flush=True)


def main():
    src = PULLED.read_text(encoding='utf-8')
    chk('pulled: has test remote core+adapter (1 each)', src.count('<!--hj-test-remote-core-->') == 1 and src.count('/*hj-test-remote-adapter*/') == 1)
    sw_src = BACK / 'sw.js'
    chk('pulled: v31 data present (iv10 손이 거칠어 · iv38 귀를 기울었다 · iv39 목이 메였다 · 보기 귀 기울였다 없음)',
        '손이 거칠어<\\/span>' in src and '그의 말에 귀를 기울었다' in src and '그 소식에 목이 메였다' in src
        and '손이 매워' not in src and '그의 말에 귀 기울였다' not in src)
    chk('pulled: v32 feature markers present (MK32 · weakWrap · wrongBoard · cardSheet · v32Toast)',
        'var MK32 = (function()' in src and 'id="weakWrap"' in src and 'id="wrongBoard"' in src and 'id="cardSheet"' in src and 'id="v32Toast"' in src)
    chk('mini folder sw.js: cache middle-korean-v32', 'middle-korean-v32' in sw_src.read_text(encoding='utf-8'))
    chk('pulled: sha256 == built', hashlib.sha256(PULLED.read_bytes()).hexdigest() == hashlib.sha256((BACK / 'miniapp-index.html').read_bytes()).hexdigest(),
        hashlib.sha256(PULLED.read_bytes()).hexdigest())
    with sync_playwright() as pw:
        b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
        # 1) 피클 미니앱 표식 주입
        ctx.add_init_script("window.__PICKLE_MINIAPP__ = true;")
        pg.on('pageerror', lambda e: chk('pickle: pageerror', False, e))
        pg.goto(PULLED.as_uri()); pg.wait_for_timeout(900)
        r = pg.evaluate("""() => ({ api: !!(window.__hjTestRemote && window.__hjTestRemote.on), acts: window.__hjTestRemote ? window.__hjTestRemote.actions.length : -1,
            btn: document.querySelectorAll('#hjTestBtn').length, nodes: document.querySelectorAll('[id^=hjTest]').length,
            api2: typeof window.__hjTestRemote, mk32: !!window.MK32 })""")
        chk('pickle flag: 🧪 remote on · 1 button · 5 actions · MK32 loaded', r['api'] and r['btn'] == 1 and r['acts'] == 5 and r['mk32'], r)
        km = pg.evaluate("""() => { const m={}; for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) m[q.id]={a:q.a,choices:q.choices,q:q.q,why:q.why}; return m; }""")
        chk('pickle flag: v31 questions loaded (iv10/iv38/iv39)',
            '<span class="ul">손이 거칠어</span>' in km['iv10']['q'] and km['iv38']['choices'][2] == '그의 말에 귀를 기울었다'
            and km['iv39']['choices'][0] == '그 소식에 목이 메였다 말을 잇지 못했다' and km['iv38']['a'] == 0 and km['iv39']['a'] == 1 and km['iv10']['a'] == 1,
            (km['iv10']['q'][-40:], km['iv38']['choices'], km['iv39']['choices']))
        m = pg.evaluate("""() => { const out={ok:true, n:0}; for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) { out.n++; const ids=MK32.matchCardIds(q); if(!ids.length) out.ok=false; } return out; }""")
        chk('pickle flag: MK32 matches concept cards for all 1050 questions', m['ok'] and m['n'] == 1050, m)
        pg.evaluate("document.getElementById('tsStart').click()"); pg.wait_for_timeout(250)
        chk('pickle flag: home 1050 / counts shown', '1050' in pg.locator('#areaCount').inner_text() and pg.locator('[data-act="wrongboard"]').count() == 1, pg.locator('#areaCount').inner_text())
        pg.screenshot(path=str(ROOT / 'shots' / 'v32-miniapp-pickle-390.png'))
        ctx.close()
        # 2) 표식 없음(일반 환경)
        ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul')
        pg2 = ctx2.new_page()
        errs = []
        pg2.on('pageerror', lambda e: errs.append(str(e)))
        pg2.goto(PULLED.as_uri()); pg2.wait_for_timeout(900)
        r2 = pg2.evaluate("""() => ({ on: window.__hjTestRemote ? window.__hjTestRemote.on : null, reason: window.__hjTestRemote ? window.__hjTestRemote.reason : null,
            btn: document.querySelectorAll('#hjTestBtn').length, nodes: document.querySelectorAll('[id^=hjTest]').length })""")
        chk('no flag (file://): remote off · 0 buttons · 0 nodes · no errors', r2['on'] is False and r2['btn'] == 0 and r2['nodes'] == 0 and not errs, (r2, errs[:2]))
        ctx2.close()
        b.close()
    out = ROOT / 'results-local-v32miniapp.json'
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\nTOTAL %d/%d passed' % (sum(1 for x in RESULTS if x['ok']), len(RESULTS)))


if __name__ == '__main__':
    main()
