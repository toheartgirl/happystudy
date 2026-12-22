#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cat Hangul v12 live verification on GitHub Pages — hashes, board, hints, v12 explanations, PDF, hub card."""
import sys, pathlib, time, hashlib, urllib.request, json
import pymupdf
from playwright.sync_api import sync_playwright
URL = 'https://toheartgirl.github.io/happystudy/cat-hangul/'
BASE = 'https://toheartgirl.github.io/happystudy/'
QA = pathlib.Path('/workspace/work/happystudy/qa/cat-hangul-v12')
LOCAL = pathlib.Path('/workspace/work/happystudy')
errors = []; fails = []
def ck(n, c, d=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)))
    if not c: fails.append(n)

def sha(b): return hashlib.sha256(b).hexdigest()
def fetch(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

files = ['cat-hangul/index.html', 'cat-hangul/sw.js', 'cat-hangul/manifest.webmanifest']
for f in files:
    try:
        live = fetch(BASE + f)
        loc = (LOCAL / f).read_bytes()
        ck('live hash matches local: ' + f, sha(live) == sha(loc), (len(live), len(loc), sha(live)[:12], sha(loc)[:12]))
    except Exception as e:
        ck('live fetch: ' + f, False, repr(e))
for f in ['index.html', 'sw.js']:
    try:
        live = fetch(BASE + f)
        loc = (LOCAL / f).read_bytes()
        print(('INFO ' if sha(live) == sha(loc) else 'NOTE ') + 'hub ' + f + ' live/local ' + sha(live)[:12] + '/' + sha(loc)[:12])
    except Exception as e:
        print('NOTE hub fetch failed', f, repr(e))

with sync_playwright() as p:
    b = None
    for attempt in range(10):
        try:
            b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-zygote', '--renderer-process-limit=1'])
            _c = b.new_context(viewport={'width': 390, 'height': 844}); _pp = _c.new_page(); _pp.close(); _c.close()
            break
        except Exception as e:
            print('launch retry', attempt, str(e)[:50]); time.sleep(4)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(('console', m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append(('pageerror', str(e))))
    r = pg.goto(URL, wait_until='load', timeout=45000)
    pg.wait_for_timeout(900)
    ck('live HTTP 200', r.status == 200, r.status)
    ck('live v12 splash copy', '40 jamo' in pg.inner_text('.sp-sub') and 'mastery board' in pg.inner_text('.sp-sub') and 'sound tips' in pg.inner_text('.sp-sub') and 'worksheets' in pg.inner_text('.sp-sub'), pg.inner_text('.sp-sub')[:90])
    pg.click('#spStart'); pg.wait_for_timeout(650)
    ck('live home 6 cards + mastery strip', pg.locator('.bento .bcard').count() == 6 and pg.is_visible('#homeMastery'))
    ck('live home strip 0% · 0/206', pg.inner_text('#hmPct').strip() == '0%' and '0 / 206 mastered' in pg.inner_text('#hmSub'), pg.inner_text('#homeMastery').replace('\n', ' | '))
    sw = pg.evaluate("""async()=>{ try{ await navigator.serviceWorker.ready; for(let i=0;i<40;i++){const k=await caches.keys(); if(k.indexOf('cat-hangul-v12')>=0){ const c=await caches.open('cat-hangul-v12'); const ks=await c.keys(); if(ks.length>=9) return {keys:k,n:ks.length}; } await new Promise(r=>setTimeout(r,200));} return await caches.keys(); }catch(e){return String(e)} }""")
    ck('live SW cache cat-hangul-v12 (>=9 files)', isinstance(sw, dict) and 'cat-hangul-v12' in sw.get('keys', []) and sw.get('n', 0) >= 9, sw)
    pg.click('#homeMastery'); pg.wait_for_timeout(450)
    ck('live board opens with 206 items', pg.is_visible('#view-board') and pg.locator('#bdItems .bditem').count() == 31 and pg.locator('#bdItems .bdword').count() == 175)
    ck('live board group totals: 14 / 10 / 7 / 175', '0/14' in pg.inner_text('#bdGroups .bdg[data-g="c"]') and '0/10' in pg.inner_text('#bdGroups .bdg[data-g="v"]') and '0/7' in pg.inner_text('#bdGroups .bdg[data-g="f"]') and '0/175' in pg.inner_text('#bdGroups .bdg[data-g="w"]'))
    pg.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').click(); pg.wait_for_timeout(350)
    ck('live ㄱ sheet: tip + everyday words + actions', pg.is_visible('#bdSheetWrap') and 'soft' in pg.inner_text('#bdSheetTip') and '고양이' in pg.inner_text('#bdSheetWords') and pg.is_visible('#bdActKnown'))
    pg.screenshot(path=str(QA / 'shots' / 'live-sheet-jamo.jpg'), type='jpeg', quality=70)
    with pg.expect_download(timeout=45000) as dl:
        pg.click('#bdActPdf')
    d = dl.value
    out = QA / 'pdfs' / 'live_jamo.pdf'
    d.save_as(str(out)); pg.wait_for_timeout(500)
    try:
        doc = pymupdf.open(str(out))
        ck('live board → A4 jamo PDF via UI (2 pages)', d.suggested_filename.startswith('cat-hangul-worksheet-jamo-') and out.read_bytes()[:5] == b'%PDF-' and doc.page_count == 2 and out.stat().st_size > 500000, (doc.page_count, out.stat().st_size))
        doc.close()
    except Exception as e:
        ck('live board → A4 jamo PDF via UI', False, repr(e))
    ck('live after board PDF: write view + PDF note', pg.is_visible('#view-write') and 'PDF ready' in pg.inner_text('#wsNote'), pg.inner_text('#wsNote'))
    pg.screenshot(path=str(QA / 'shots' / 'live-board-pdf.jpg'), type='jpeg', quality=70)
    pg.click('.tabbar button[data-tab="learn"]'); pg.wait_for_timeout(350)
    ck('live words 175 + say hint', pg.locator('#wordList .wcard').count() == 175 and 'goyangi · go-yang-i' in pg.locator('#wordList .wcard').first.locator('.wrr').inner_text())
    pg.click('#learnSeg button[data-sub="sents"]'); pg.wait_for_timeout(200)
    ck('live sentences 48', pg.locator('#sentList .scard').count() == 48)
    pg.click('.tabbar button[data-tab="write"]'); pg.wait_for_timeout(450)
    ck('live write tip + everyday words', 'soft' in pg.inner_text('#wTip') and pg.locator('#wLinkChips button').count() >= 1)
    pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(300)
    ck('live quiz 4 stages + weak box', pg.locator('#qStages .stagecard').count() == 4 and pg.is_visible('#weakBox'))
    # v12 explanation layer: answer questions until we see tip breakdown + #qWhy sound rule + picked feedback
    pg.click('#qStartBtn'); pg.wait_for_timeout(300)
    saw_why = False; saw_pick = False; saw_break = False; saw_tipspk = False
    for _ in range(10):
        n = pg.locator('#qOpts .opt').count()
        pg.locator('#qOpts .opt').nth((0 + 1) % n).click(); pg.wait_for_timeout(130)
        tip = pg.inner_text('#qTipText') if pg.is_visible('#qTip') else ''
        fb = pg.inner_text('#qFb') if pg.is_visible('#qFb') else ''
        if pg.is_visible('#qWhy') and len(pg.inner_text('#qWhy')) >= 10: saw_why = True
        if 'you picked ' in fb: saw_pick = True
        if ' = ' in tip and '(' in tip: saw_break = True
        if pg.is_visible('#qTipSpk'): saw_tipspk = True
        if saw_why and saw_break and saw_tipspk: break
        if pg.is_visible('#qNextBtn'):
            pg.click('#qNextBtn'); pg.wait_for_timeout(110)
        else:
            break
    ck('live v12 quiz: tip breakdown + #qWhy sound rule + example speaker', saw_why and saw_break and saw_tipspk, (saw_why, saw_break, saw_tipspk))
    pg.screenshot(path=str(QA / 'shots' / 'live-quiz-explain.jpg'), type='jpeg', quality=70)
    # hub
    pg2 = ctx.new_page()
    pg2.on('console', lambda m: errors.append(('hub-console', m.type, m.text)) if m.type == 'error' else None)
    pg2.on('pageerror', lambda e: errors.append(('hub-pageerror', str(e))))
    r2 = pg2.goto(BASE, wait_until='load', timeout=45000); pg2.wait_for_timeout(800)
    ck('live hub HTTP 200', r2.status == 200)
    card_txt = pg2.locator('a.card', has_text='Cat Hangul').first.inner_text()
    ck('live hub Cat Hangul card present', 'Cat Hangul' in card_txt and 'A4 연습지 PDF' in card_txt)
    ck('live hub Cat Hangul card mentions mastery board + v12 sound explanations', '정복률 보드' in card_txt and '소리 원리 해설' in card_txt, card_txt.replace('\n', ' | '))
    ck('live zero console errors', len(errors) == 0, errors[:4])
    b.close()
print('LIVE:', 'ALL PASS' if not fails else f'{len(fails)} FAIL')
sys.exit(0 if not fails else 1)
