#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v48 라이브(GitHub Pages) 스모크: 로드·selfTest·단원별 약점 보드(누적·약점 순·단원 리매치/드릴 PDF)·자유연습(FREE: 오개념 진단·LAP·연습 끝내기 결과·리매치)·SW v48."""
import os, sys, time, json, base64
from pathlib import Path
from playwright.sync_api import sync_playwright
import verify_v48_new as V
BASE = 'https://toheartgirl.github.io/happystudy/math-racing/'

def main():
    with sync_playwright() as pw:
        b = V.launch(pw)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:250]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        V.enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(200)
        res = {}
        res['version'] = pg.evaluate("__mgr.version()")
        st = pg.evaluate("__mgr.test(20)")
        res['selfTest'] = {k: st[k] for k in ['total', 'fails', 'whys', 'mis']}

        # A. 단원 보드 (라이브)
        pg.evaluate("__mgr.resetUnitStats()")
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)
        ub0 = pg.evaluate("__mgr.unitBoard()")
        res['boardEmpty'] = {'count': ub0['count'], 'title': ub0['title'], 'sub': ub0['sub']}
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)

        ok = V.start_race(pg, 'frac', 'mid'); pg.wait_for_timeout(250)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(70)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(450)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)
        ub1 = pg.evaluate("__mgr.unitBoard()")
        f = [r for r in ub1['rows'] if r['id'] == 'frac'][0]
        res['boardStats'] = {'sub': ub1['sub'], 'first': ub1['rows'][0]['id'], 'frac': {k: f[k] for k in ['c','w','acc','rw','pct','barW','weak','meta']}}
        res['boardShot'] = str(V.SHOTS / 'v48_live_board.png'); pg.screenshot(path=res['boardShot'])

        # 보드: 분수 행 🖨️ → 드릴 PDF (다운로드)
        pg.select_option('#pdfLevelSel', 'mid'); pg.wait_for_timeout(200)
        with pg.expect_download(timeout=30000) as dl:
            pg.click('.ubRow[data-kind="frac"] .ubPdf')
        d = dl.value
        meta = pg.evaluate("()=>__mgr.pdfMeta()")
        raw = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
        pf = V.PDFDIR / 'live_v48_board_drill_frac_mid.pdf'; pf.write_bytes(raw)
        res['boardPdf'] = {'file': d.suggested_filename, 'kind': meta['meta']['kind'] if meta else None, 'level': meta['meta']['level'] if meta else None,
                           'pages': meta['pages'] if meta else None, 'len': len(raw), 'hdr': raw[:8].decode('latin1')}
        import fitz
        _doc = fitz.open(str(pf))
        _mb = [[round(p.rect.width, 2), round(p.rect.height, 2)] for p in _doc]
        res['boardPdfValid'] = {'pages': _doc.page_count, 'a4': all(abs(m[0]-595.28) < 0.5 and abs(m[1]-841.89) < 0.5 for m in _mb), 'mb': _mb}
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)

        # 보드: 분수 행 🎯 → 분수만 20게이트 리매치
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
        pg.click('.ubRow[data-kind="frac"] .ubRe')
        res['unitRematchRun'] = V.wait_phase(pg, 'run', 25); pg.wait_for_timeout(350)
        rem = pg.evaluate("__mgr.rematch()"); cur = pg.evaluate("__mgr.cur()"); stt = pg.evaluate("__mgr.state()")
        res['unitRematch'] = {'kinds': rem['kinds'] if rem else None, 'n': rem['n'] if rem else None, 'level': rem['level'] if rem else None,
                              'gates': stt['gatesTotal'], 'curKind': cur['kind'] if cur else None}
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(450)

        # B. 자유연습 (라이브)
        okf = V.start_race(pg, 'frac', 'mid', 'mid', 'free'); pg.wait_for_timeout(300)
        res['freeRun'] = okf
        res['freeHud'] = pg.evaluate("()=>{var f=__mgr.freeInfo(); return {active:f.active, lap:f.lapChip, lapShown:f.lapShown, pauseN:f.pauseN, body:f.body, gates:__mgr.state().gatesTotal, timeLeft:__mgr.state().timeLeft};}")
        for i in range(10):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(50)
        res['freeAfter10'] = pg.evaluate("()=>{var s=__mgr.state(), f=__mgr.freeInfo(); return {passed:s.passed, gates:s.gatesTotal, phase:s.phase, bonusRaw:s.bonusRaw, lap:f.lapChip};}")
        cur = pg.evaluate("__mgr.cur()")
        wi = next((i for i, m in enumerate(cur['mis']) if m), -1)
        pg.evaluate("(i)=>__mgr.wrongAt(i)", wi if wi >= 0 else 0); pg.wait_for_timeout(160)
        tip = pg.evaluate("__mgr.whyTip()"); fw = pg.evaluate("__mgr.freeInfo()"); sw_ = pg.evaluate("__mgr.state()")
        res['freeWrong'] = {'misOn': tip['misOn'], 'mis': tip['mis'][:80], 'pen': sw_['pen'], 'wrongs': sw_['wrongs'], 'diag': fw['diagN'],
                            'lastKind': (fw['lastDiag'] or {}).get('kind')}
        pg.screenshot(path=str(V.SHOTS / 'v48_live_free_wrong.png'))
        pg.wait_for_timeout(2100); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(130)
        pg.evaluate("document.getElementById('pauseBtn').click()"); pg.wait_for_timeout(280)
        res['freePause'] = {'on': pg.evaluate("document.getElementById('pause').classList.contains('on')"),
                            'title': pg.evaluate("document.querySelector('#pause h3').textContent"),
                            'quit': pg.evaluate("document.getElementById('quitBtn').textContent")}
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(500)
        fr = pg.evaluate("__mgr.freeResult()"); rb = pg.evaluate("__mgr.rematchBtn()")
        res['freeResult'] = {'screen': fr['screen'], 'title': fr['title'], 'flag': fr['flag'], 'net': fr['net'], 'note': fr['note'][:80],
                             'rematch': rb['text'], 'rematchHidden': rb['hidden']}
        pg.screenshot(path=str(V.SHOTS / 'v48_live_free_result.png'))
        pg.evaluate("document.getElementById('rRematchBtn').click()")
        res['freeRematchRun'] = V.wait_phase(pg, 'run', 25); pg.wait_for_timeout(300)
        rem2 = pg.evaluate("__mgr.rematch()"); cur2 = pg.evaluate("__mgr.cur()")
        res['freeRematch'] = {'kinds': rem2['kinds'] if rem2 else None, 'n': rem2['n'] if rem2 else None, 'curKind': cur2['kind'] if cur2 else None}
        pg.evaluate("__mgr.finishNow()")
        res['freeRematchResult'] = V.wait_screen(pg, 'result', 25); pg.wait_for_timeout(400)
        res['freeRematchRank'] = pg.evaluate("document.getElementById('rRank').textContent")

        # C. SW
        sw = pg.evaluate("()=>navigator.serviceWorker.ready.then(r=>({active:!!r.active, scope:r.scope}))")
        pg.wait_for_timeout(1500)
        ck = pg.evaluate("async()=>await caches.keys()")
        res['sw'] = sw; res['caches'] = ck
        res['errors'] = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:5]

        okall = (res['version'] == 'v50' and res['selfTest']['fails'] == 0 and res['selfTest']['mis'] == res['selfTest']['total'] * 2
                 and res['boardEmpty']['count'] == 14 and res['boardStats']['first'] == 'frac' and res['boardStats']['frac']['c'] == 2
                 and res['boardStats']['frac']['w'] == 1 and res['boardStats']['frac']['acc'] == 67 and res['boardStats']['frac']['rw'] == 1
                 and res['boardStats']['frac']['meta'] == '최근 오답 1 · 3문제'
                 and res['boardPdf']['kind'] == 'frac' and res['boardPdf']['pages'] == 2 and res['boardPdf']['hdr'] == '%PDF-1.4'
                 and res['boardPdfValid']['pages'] == 2 and res['boardPdfValid']['a4']
                 and res['unitRematchRun'] and res['unitRematch']['kinds'] == ['frac'] and res['unitRematch']['n'] == 20
                 and res['unitRematch']['gates'] == 20 and res['unitRematch']['curKind'] == 'frac'
                 and res['freeRun'] and res['freeHud']['active'] and res['freeHud']['lap'] == 'LAP 1' and res['freeHud']['lapShown']
                 and res['freeHud']['pauseN'] == '∞' and res['freeHud']['gates'] == 8 and res['freeHud']['timeLeft'] == 0
                 and res['freeAfter10']['passed'] == 10 and res['freeAfter10']['phase'] == 'run' and res['freeAfter10']['bonusRaw'] == 0
                 and res['freeAfter10']['lap'] == 'LAP 2' and res['freeAfter10']['gates'] >= 16
                 and res['freeWrong']['misOn'] and res['freeWrong']['pen'] == 0 and res['freeWrong']['wrongs'] == 1 and res['freeWrong']['diag'] == 1
                 and res['freeWrong']['lastKind'] == 'frac' and res['freePause']['on'] and res['freePause']['quit'] == '연습 끝내기'
                 and res['freeResult']['screen'] == 'result' and res['freeResult']['title'] == '🏁 연습 끝!' and res['freeResult']['flag'] == '자유연습 ∞'
                 and res['freeResult']['net'] == '11게이트' and '약점 유형: 분수' in res['freeResult']['note']
                 and res['freeResult']['rematchHidden'] is False and '오답 1개' in res['freeResult']['rematch']
                 and res['freeRematchRun'] and res['freeRematch']['kinds'] == ['frac'] and res['freeRematch']['n'] == 20
                 and res['freeRematchResult'] and str(res['freeRematchRank']).startswith('🎯 약점 리매치')
                 and res['caches'] == ['math-racing-v50'] and res['errors'] == [])
        print(json.dumps({k: res[k] for k in ['version','selfTest','boardEmpty','boardStats','boardPdf','unitRematch','freeHud','freeAfter10','freeWrong','freePause','freeResult','freeRematch','freeRematchRank','caches','errors']}, ensure_ascii=False)[:1900])
        (V.ROOT / 'verify_live_v48_results.json').write_text(json.dumps({'ok': okall, 'res': res}, ensure_ascii=False, indent=1), encoding='utf-8')
        print('LIVE_V48_OK' if okall else 'LIVE_V48_FAIL')
        b.close()
    sys.exit(0 if okall else 1)

if __name__ == '__main__':
    main()
