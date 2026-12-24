#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v48 tester.html / 피클 미니앱 index 검증 — selfTest·v47 PDF(힌트/처방)·🧪 리모컨 보존·약점 리매치 훅·콘솔 오류 0."""
import os, sys, time, json, base64, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50'); SHOTS = ROOT / 'shots'
PORT = int(os.environ.get('PORT', '8929'))
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
        '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def launch(pw):
    for i in range(40):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e: print('launch retry', i, str(e)[:60], flush=True); time.sleep(3)
    raise SystemExit('launch failed')

def run_one(b, url, tag):
    out = {'tag': tag}
    ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    pg = ctx.new_page(); logs = []
    pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
    pg.goto(url, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    out['tester_global'] = pg.evaluate("typeof window.__TESTER")
    out['mgr'] = pg.evaluate("typeof window.__mgr")
    if pg.evaluate("!document.body.getAttribute('data-screen') || document.body.getAttribute('data-screen')!=='home'"):
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
    pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)
    st = pg.evaluate("__mgr.test(40)")
    out['selfTest'] = {k: st[k] for k in ['total','fails','whys','mis']}
    out['misSample'] = st.get('misSamples', [])[:2]
    out['tester_btn'] = pg.evaluate("(document.documentElement.innerHTML.match(/🧪/g)||[]).length")
    r = pg.evaluate("()=>__mgr.pdfBuild('drill','frac','mid')")
    raw = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
    out['pdf'] = {'len': len(raw), 'hdr': raw[:8].decode('latin1'), 'pages': r['pages'], 'filename': r['filename']}
    out['v47'] = pg.evaluate("()=>({tip:__mgr.pdfHint('frac',true), rx:__mgr.pdfRx('add','받아올림을 빠뜨렸어요'), hintMeta:__mgr.pdfMeta().meta.hint, checks:__mgr.pdfMeta().meta.checks?__mgr.pdfMeta().meta.checks.length:0, rematchHook:typeof __mgr.startRematch, hBtn:!!document.getElementById('hRematchBtn'), kindSel:!!document.getElementById('pdfKindSel')})")
    # v48: 단원 보드 + 자유연습
    pg.evaluate("__mgr.resetUnitStats()")
    pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
    out['v48board'] = pg.evaluate("()=>{var b=__mgr.unitBoard(); return {ver:__mgr.version(), n:b.count, title:b.title, rows:b.rows.length, re:document.querySelectorAll('#ubList .ubRe').length, pdf:document.querySelectorAll('#ubList .ubPdf').length, courses:__mgr.courseList().map(c=>c.id)};}")
    pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)
    # wrong + diagnosis in race
    pg.evaluate("()=>{var c=__mgr.cfg(); c.kind='dec'; c.level='high'; c.speed='mid'; c.course='50'; __mgr.start();}")
    t0 = time.time(); ok = False
    while time.time() - t0 < 25:
        if pg.evaluate("__mgr.state()").get('phase') == 'run': ok = True; break
        pg.wait_for_timeout(100)
    out['run'] = ok
    pg.wait_for_timeout(250)
    cur = pg.evaluate("__mgr.cur()")
    wi = next((i for i, m in enumerate(cur['mis']) if m), -1)
    if wi >= 0:
        pg.evaluate("(i)=>__mgr.wrongAt(i)", wi); pg.wait_for_timeout(140)
        tip = pg.evaluate("__mgr.whyTip()")
        out['tip'] = {'text': tip['text'][:70], 'mis': tip['mis'][:90], 'misOn': tip['misOn']}
    pg.screenshot(path=str(SHOTS / ('v48_%s_race.png' % tag)))
    # v48: 자유연습 — 시작→오답 진단→연습 끝내기→결과
    pg.evaluate("()=>{__mgr.setCourse('free'); var c=__mgr.cfg(); c.kind='frac'; c.level='mid'; c.speed='mid'; __mgr.start();}")
    pg.wait_for_timeout(300)
    pg.evaluate("()=>{__mgr.startOfFree=1;}")
    t0=time.time(); okf=False
    while time.time()-t0<25:
        if pg.evaluate("__mgr.state().phase")=='run': okf=True; break
        pg.wait_for_timeout(100)
    out['freeRun']=okf
    if okf:
        pg.wait_for_timeout(200)
        out['freeHud']=pg.evaluate("()=>{var f=__mgr.freeInfo(); return {active:f.active, lap:f.lapChip, lapShown:f.lapShown, pauseN:f.pauseN, body:f.body};}")
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(160)
        tipf=pg.evaluate("__mgr.whyTip()"); fi=pg.evaluate("__mgr.freeInfo()")
        out['freeWrong']={'misOn':tipf['misOn'],'mis':tipf['mis'][:60],'pen':pg.evaluate("__mgr.state().pen"),'diag':fi['diagN'],'kind':fi['lastDiag']['kind'] if fi['lastDiag'] else None}
        pg.wait_for_timeout(2100); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        pg.evaluate("document.getElementById('pauseBtn').click()"); pg.wait_for_timeout(250)
        out['freePause']={'on':pg.evaluate("document.getElementById('pause').classList.contains('on')"),'title':pg.evaluate("document.querySelector('#pause h3').textContent"),'quit':pg.evaluate("document.getElementById('quitBtn').textContent")}
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(450)
        fr=pg.evaluate("__mgr.freeResult()"); rb=pg.evaluate("__mgr.rematchBtn()")
        out['freeResult']={'title':fr['title'],'net':fr['net'],'note':fr['note'][:70],'rematch':rb['text'],'hidden':rb['hidden'],'screen':fr['screen']}
    out['errors'] = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:4]
    ctx.close()
    return out

def main():
    h = functools.partial(_Q, directory='/workspace'); socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), h); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
    res = []
    targets = [('http://127.0.0.1:%d/work/tmp-mr-v50/math-racing/tester.html' % PORT, 'tester'),
               ('http://127.0.0.1:%d/mini-apps/math-gate-race/index.html' % PORT, 'mini')]
    for url, tag in targets:
        for attempt in range(8):
            try:
                with sync_playwright() as pw:
                    b = launch(pw)
                    res.append(run_one(b, url, tag))
                    b.close()
                (ROOT / 'tester_mini_v48_results.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
                break
            except Exception as ex:
                print('retry target', tag, attempt, str(ex)[:100], flush=True); time.sleep(3)
    srv.shutdown()
    print(json.dumps(res, ensure_ascii=False, indent=1))
    (ROOT / 'tester_mini_v48_results.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    ok = all(r['mgr'] == 'object' and r['selfTest']['fails'] == 0 and r['selfTest']['mis'] == r['selfTest']['total'] * 2 and r['pdf']['hdr'] == '%PDF-1.4' and r['pdf']['pages'] == 2 and ((r['tag'] == 'tester' and r['tester_global'] == 'object') or (r['tag'] == 'mini' and r['tester_btn'] == 4)) and r['v47']['tip'].startswith('분모') and r['v47']['rx'].startswith('일의 자리') and r['v47']['hBtn'] and r['v47']['kindSel'] and r['v47']['checks'] == 3 and r['run'] and r.get('tip', {}).get('misOn') and r['v48board']['ver'] == 'v50' and r['v48board']['n'] == 14 and r['v48board']['re'] == 14 and r['v48board']['pdf'] == 14 and r['v48board']['courses'] == ['50','100','time60','free'] and r.get('freeRun') and r.get('freeHud', {}).get('active') and r.get('freeHud', {}).get('lapShown') and r.get('freeHud', {}).get('pauseN') == '∞' and r.get('freeWrong', {}).get('misOn') and r.get('freeWrong', {}).get('pen') == 0 and r.get('freeWrong', {}).get('diag') == 1 and r.get('freePause', {}).get('on') and r.get('freePause', {}).get('quit') == '연습 끝내기' and r.get('freeResult', {}).get('title') == '🏁 연습 끝!' and r.get('freeResult', {}).get('screen') == 'result' and r.get('freeResult', {}).get('hidden') is False and r['errors'] == [] for r in res)
    print('TESTER_MINI_V48_OK' if ok else 'TESTER_MINI_V48_FAIL')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
