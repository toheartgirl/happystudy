# -*- coding: utf-8 -*-
"""실제 PeerJS(공개 신호 서버 + WebRTC DataChannel)로 두 기기 역할 연결을 시도해 본다."""
import sys, json, time, datetime, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v1')
from common import *
httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
out = {'steps': []}
def step(name, ok, detail=''):
    out['steps'].append({'name': name, 'pass': bool(ok), 'detail': str(detail)[:300]})
    print(('PASS ' if ok else 'FAIL ') + name + (' — ' + str(detail)[:200] if detail else ''))
with sync_playwright() as pw:
    br = launch(pw)
    try:
        ck = br.new_context(viewport={'width': 390, 'height': 844})
        pk = ck.new_page(); pk.clock.set_fixed_time(datetime.datetime(2026, 12, 22, 9, 30, tzinfo=KST))
        pk.on('console', lambda m: print('  [kid console]', m.type, m.text[:160]) if m.type in ('error', 'warning') else None)
        goto_retry(pk, URL); pk.wait_for_function('window.__hbReady === true', timeout=10000)
        pk.click('#tabbarInner [data-tab="family"]'); pk.wait_for_timeout(200)
        t0 = time.time(); pk.click('#famHostStart')
        ok = False
        for _ in range(160):
            st = pk.evaluate('HB.FAM.status')
            if st == 'waiting': ok = True; break
            if st == 'error': break
            time.sleep(0.1)
        code = pk.evaluate('HB.FAM.code')
        step('R1. 아이 폰이 실제 PeerJS 신호 서버에 방을 열었다 (6자리 코드)', ok and pk.evaluate('HB.FAM.status') == 'waiting', (code, pk.evaluate('HB.FAM.status'), pk.evaluate('HB.FAM.err'), round(time.time() - t0, 1)))
        pk.screenshot(path=str(SHOTS / 'r01-real-code.png'))
        if not ok:
            raise SystemExit
        cp = br.new_context(viewport={'width': 390, 'height': 844})
        pp = cp.new_page(); pp.clock.set_fixed_time(datetime.datetime(2026, 12, 22, 9, 30, tzinfo=KST))
        pp.on('console', lambda m: print('  [parent console]', m.type, m.text[:160]) if m.type in ('error', 'warning') else None)
        goto_retry(pp, URL); pp.wait_for_function('window.__hbReady === true', timeout=10000)
        pp.click('#tabbarInner [data-tab="family"]'); pp.wait_for_timeout(200)
        pp.click('[data-fam-role="parent"]'); pp.wait_for_timeout(200)
        pp.fill('#famCodeInput', code); t1 = time.time(); pp.click('#famJoinBtn')
        both = False
        for _ in range(220):
            if pk.evaluate('HB.FAM.connected') and pp.evaluate('HB.FAM.connected'): both = True; break
            if pp.evaluate('HB.FAM.status') == 'error': break
            time.sleep(0.1)
        step('R2. 실제 WebRTC P2P로 엄마·아빠 폰이 아이 폰에 연결됐다', both, (pk.evaluate('HB.FAM.status'), pp.evaluate('HB.FAM.status'), pp.evaluate('HB.FAM.err'), round(time.time() - t1, 1)))
        if both:
            time.sleep(1.0)
            step('R3. 엄마 폰이 아이의 지금 블록을 받았다', '수학 개념·원리 탐구' in pp.inner_text('.p-hero'), pp.inner_text('.p-hero')[:80].replace('\n', ' '))
            pp.screenshot(path=str(SHOTS / 'r02-real-parent.png'))
            row = [r for r in pp.query_selector_all('#pList .p-row') if '연산 워밍업' in r.inner_text()][0]
            row.click(); pp.wait_for_selector('#editTitle'); pp.fill('#editTitle', '연산 워밍업 (실제 P2P 수정)'); pp.click('#editSave')
            for _ in range(60):
                if pk.evaluate("HB.getSched()[2].title") == '연산 워밍업 (실제 P2P 수정)': break
                time.sleep(0.1)
            step('R4. 실제 P2P로 엄마 폰 수정이 아이 폰에 반영됐다', pk.evaluate("HB.getSched()[2].title") == '연산 워밍업 (실제 P2P 수정)', pk.evaluate("HB.getSched()[2].title"))
            pp.fill('#pSayInput', '실제 연결 테스트 화이팅!'); pp.click('#pSaySend')
            for _ in range(50):
                if pk.evaluate("window.__hbLastParentSay && window.__hbLastParentSay.text") == '실제 연결 테스트 화이팅!': break
                time.sleep(0.1)
            step('R5. 실제 P2P로 한마디가 아이 폰에 도착했다', pk.evaluate("window.__hbLastParentSay && window.__hbLastParentSay.text") == '실제 연결 테스트 화이팅!', pk.evaluate('window.__hbLastParentSay'))
            pp.screenshot(path=str(SHOTS / 'r03-real-parent-edited.png'))
        ck.close(); cp.close()
    except SystemExit:
        pass
    except Exception as e:
        step('R-ERR', False, str(e)[:300])
    finally:
        try: br.close()
        except Exception: pass
httpd.shutdown()
out['pass'] = sum(1 for s in out['steps'] if s['pass']); out['total'] = len(out['steps'])
pathlib.Path(HERE / 'results-peer-real.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('\n== real peer: %d/%d ==' % (out['pass'], out['total']))
