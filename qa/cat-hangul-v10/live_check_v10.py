#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cat Hangul v10 live verification on GitHub Pages + hub card text."""
import sys, pathlib, pymupdf
from playwright.sync_api import sync_playwright
URL = 'https://toheartgirl.github.io/happystudy/cat-hangul/'
HUB = 'https://toheartgirl.github.io/happystudy/'
QA = pathlib.Path('/workspace/work/happystudy/qa/cat-hangul-v10')
errors = []; fails = []
def ck(n, c, d=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)))
    if not c: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(('console', m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append(('pageerror', str(e))))
    r = pg.goto(URL, wait_until='load', timeout=45000)
    pg.wait_for_timeout(800)
    ck('live HTTP 200', r.status == 200, r.status)
    ck('live v10 splash copy', '40 jamo' in pg.inner_text('.sp-sub') and 'worksheets' in pg.inner_text('.sp-sub'), pg.inner_text('.sp-sub')[:70])
    pg.click('#spStart'); pg.wait_for_timeout(600)
    ck('live home 6 cards', pg.locator('.bento .bcard').count() == 6)
    sw = pg.evaluate("""async()=>{ try{ await navigator.serviceWorker.ready; for(let i=0;i<40;i++){const k=await caches.keys(); if(k.indexOf('cat-hangul-v10')>=0){ const c=await caches.open('cat-hangul-v10'); const ks=await c.keys(); if(ks.length>=9) return {keys:k,n:ks.length}; } await new Promise(r=>setTimeout(r,200));} return await caches.keys(); }catch(e){return String(e)} }""")
    ck('live SW cache cat-hangul-v10 (>=9 files)', isinstance(sw, dict) and 'cat-hangul-v10' in sw.get('keys', []) and sw.get('n', 0) >= 9, sw)
    pg.click('.tabbar button[data-tab="blocks"]'); pg.wait_for_timeout(250)
    pg.click('#bSet button[data-set="3"]'); pg.wait_for_timeout(200)
    ck('live blocks set3 28 finals', pg.locator('#chipsFin .chip').count() == 28)
    pg.click('.tabbar button[data-tab="learn"]'); pg.wait_for_timeout(250)
    ck('live words 175', pg.locator('#wordList .wcard').count() == 175, pg.locator('#wordList .wcard').count())
    pg.click('#learnSeg button[data-sub="sents"]'); pg.wait_for_timeout(150)
    ck('live sentences 48', pg.locator('#sentList .scard').count() == 48)
    pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(250)
    ck('live quiz 4 stages + weak box', pg.locator('#qStages .stagecard').count() == 4 and pg.is_visible('#weakBox'))
    ck('live weak box empty state', 'none' in (pg.get_attribute('#weakBox', 'class') or '') and pg.is_disabled('#weakStartBtn'))
    pg.click('.tabbar button[data-tab="write"]'); pg.wait_for_timeout(450)
    ck('live worksheet card 6 chips', pg.is_visible('#wsCard') and pg.locator('#wsFilters button').count() == 6)
    with pg.expect_download(timeout=45000) as dl:
        pg.click('#wsMakeBtn')
    d = dl.value
    out = QA / 'pdfs' / 'live_jamo.pdf'
    d.save_as(str(out))
    pg.wait_for_timeout(500)
    try:
        doc = pymupdf.open(str(out))
        ck('live A4 jamo PDF generated via UI (2 pages)', doc.page_count == 2 and out.read_bytes()[:5] == b'%PDF-' and out.stat().st_size > 500000, (doc.page_count, out.stat().st_size))
        doc.close()
    except Exception as e:
        ck('live A4 jamo PDF generated via UI', False, repr(e))
    pg.screenshot(path=str(QA / 'shots' / 'live-write-worksheet.jpg'), type='jpeg', quality=70)
    # hub
    pg2 = ctx.new_page()
    pg2.on('console', lambda m: errors.append(('hub-console', m.type, m.text)) if m.type == 'error' else None)
    pg2.on('pageerror', lambda e: errors.append(('hub-pageerror', str(e))))
    r2 = pg2.goto(HUB, wait_until='load', timeout=45000); pg2.wait_for_timeout(800)
    ck('live hub HTTP 200', r2.status == 200)
    txt = pg2.inner_text('body')
    ck('live hub Cat Hangul card v10', 'A4 연습지 PDF' in txt and '약점 복습' in txt)
    ck('live hub chess card updated', '배움 교실(레슨 12단계 55스텝 · 전술 퍼즐 200 · 공부대전)' in txt and '배움 교실 72' not in txt)
    ck('live hub middle-korean card updated', '1,050문항 · 개념 카드 46장' in txt)
    ck('live hub math card updated', '문제 유형 14종 × 4단계' in txt)
    ck('live hub elementary card updated', '읽기 지문 86편 · 비수학 문제은행 1만 문항' in txt)
    ck('live zero console errors', len(errors) == 0, errors[:4])
    b.close()
print('LIVE:', 'ALL PASS' if not fails else f'{len(fails)} FAIL')
sys.exit(0 if not fails else 1)
