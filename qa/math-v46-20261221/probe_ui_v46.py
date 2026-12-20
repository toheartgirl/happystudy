#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v46 UI 스모크 — 오답 진단 카드·복습 목록·PDF 버튼·실제 다운로드 확인."""
import os, sys, time, json, base64, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v46-20261221')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8913'))
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
        '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def enter(pg):
    pg.wait_for_timeout(300)
    if not pg.evaluate("document.body.getAttribute('data-screen')==='home'"):
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)

def wait_phase(pg, ph, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase') == ph: return True
        pg.wait_for_timeout(100)
    return False

def main():
    h = functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), h); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); time.sleep(0.3)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:250]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.goto('http://127.0.0.1:%d/happystudy/math-racing/' % PORT, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
        enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(200)
        # race add/mid
        pg.evaluate("()=>{var c=__mgr.cfg(); c.kind='add'; c.level='mid'; c.speed='mid'; c.course='50'; __mgr.start();}")
        print('run?', wait_phase(pg, 'run'))
        pg.wait_for_timeout(300)
        for i in range(3):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(60)
        cur = pg.evaluate("__mgr.cur()")
        print('cur', cur['expr'][:80], '| choices', cur['choicesText'], '| mis', cur['mis'])
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(160)
        tip = pg.evaluate("__mgr.whyTip()")
        print('whyTip', json.dumps(tip, ensure_ascii=False))
        pg.screenshot(path=str(SHOTS / 'p_race_wrong_mis.png'))
        pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(200)
        pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(100)
        # another wrong on next gate (for variety)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(200)
        pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        pg.evaluate("__mgr.finishNow()")
        t0 = time.time(); scr = ''
        while time.time() - t0 < 25:
            scr = pg.evaluate("document.body.getAttribute('data-screen')")
            if scr == 'result': break
            pg.wait_for_timeout(250)
        print('result?', scr)
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS / 'p_result_collapsed.png'))
        card = pg.evaluate("()=>{var c=document.querySelector('.rcard').getBoundingClientRect(); return {h:Math.round(c.height), top:Math.round(c.top), bottom:Math.round(c.bottom), vh:innerHeight};}")
        print('card', card)
        btn = pg.evaluate("()=>{var b=document.getElementById('pdfDrillBtn').getBoundingClientRect(); var w=document.getElementById('pdfWrongBtn').getBoundingClientRect(); return {drill:[Math.round(b.width),Math.round(b.height)], wrong:[Math.round(w.width),Math.round(w.height)], dDis:document.getElementById('pdfDrillBtn').disabled, wDis:document.getElementById('pdfWrongBtn').disabled};}")
        print('pdfbtns', btn)
        pg.evaluate("document.getElementById('revToggle').click()"); pg.wait_for_timeout(300)
        rev = pg.evaluate("__mgr.review()")
        print('review', json.dumps({k: rev[k] for k in ['n','open','rows','whyRows','misRows','firstMis']}, ensure_ascii=False))
        pg.screenshot(path=str(SHOTS / 'p_result_review_open.png'))
        # real download: drill
        with pg.expect_download(timeout=20000) as dl:
            pg.evaluate("document.getElementById('pdfDrillBtn').click()")
        d = dl.value
        d.save_as(str(ROOT / 'p_download_drill.pdf'))
        print('download drill:', d.suggested_filename, os.path.getsize(ROOT / 'p_download_drill.pdf'))
        with pg.expect_download(timeout=20000) as dl2:
            pg.evaluate("document.getElementById('pdfWrongBtn').click()")
        d2 = dl2.value
        d2.save_as(str(ROOT / 'p_download_wrong.pdf'))
        print('download wrong:', d2.suggested_filename, os.path.getsize(ROOT / 'p_download_wrong.pdf'))
        pg.screenshot(path=str(SHOTS / 'p_result_after_pdf.png'))
        # home review sheet
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(500)
        hr = pg.evaluate("__mgr.homeReview()")
        note = pg.evaluate("[document.getElementById('revPdfNote').textContent, document.getElementById('hPdfDrillBtn').disabled, document.getElementById('hPdfWrongBtn').disabled]")
        print('homeReview', json.dumps({k: hr[k] for k in ['n','whyRows','misRows','firstMis']}, ensure_ascii=False))
        print('note', note)
        pg.screenshot(path=str(SHOTS / 'p_home_review.png'))
        with pg.expect_download(timeout=20000) as dl3:
            pg.evaluate("document.getElementById('hPdfWrongBtn').click()")
        d3 = dl3.value
        d3.save_as(str(ROOT / 'p_download_home_wrong.pdf'))
        print('download home wrong:', d3.suggested_filename, os.path.getsize(ROOT / 'p_download_home_wrong.pdf'))
        # EN labels
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
        en = pg.evaluate("()=>({d:document.getElementById('hPdfDrillLbl').textContent, w:document.getElementById('hPdfWrongLbl').textContent, note:document.getElementById('revPdfNote').textContent, mis:document.querySelector('#homeRevList .rvmis')?document.querySelector('#homeRevList .rvmis').textContent:''})")
        print('EN', json.dumps(en, ensure_ascii=False))
        pg.screenshot(path=str(SHOTS / 'p_home_review_en.png'))
        errs = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        print('errors:', errs[:6])
        b.close()
    srv.shutdown()

if __name__ == '__main__':
    main()
