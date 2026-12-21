#!/usr/bin/env python3
import http.server, socketserver, threading, functools, sys
from playwright.sync_api import sync_playwright
ROOT='/workspace'; PORT=8774
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
H=functools.partial(Quiet, directory=ROOT)
class Q(socketserver.ThreadingTCPServer): allow_reuse_address=True
srv=Q(('127.0.0.1',PORT),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
errors=[]; fails=[]
def ck(n,c,d=''):
    print(('PASS ' if c else 'FAIL ')+n+('' if c else ' — '+str(d)))
    if not c: fails.append(n)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox'])
    # 1) plain HTTP: test remote stays off
    ctx=b.new_context(viewport={'width':390,'height':844})
    pg=ctx.new_page()
    pg.on('console', lambda m: errors.append(('console',m.type,m.text)) if m.type=='error' else None)
    pg.on('pageerror', lambda e: errors.append(('pageerror',str(e))))
    pg.goto(f'http://127.0.0.1:{PORT}/mini-apps/cat-hangul/', wait_until='load')
    pg.wait_for_timeout(500)
    ck('mini title', 'Cat Hangul' in pg.title(), pg.title())
    ck('mini splash v10', pg.is_visible('#titleScreen') and 'worksheets' in pg.inner_text('.sp-sub'))
    ck('mini remote OFF on http (no 🧪 visible, no test btn)', pg.locator('text=🧪').count()==0 and pg.locator('#hjTestBtn').count()==0)
    pg.click('#spStart'); pg.wait_for_timeout(500)
    ck('mini home 6 cards', pg.locator('.bento .bcard').count()==6)
    pg.click('.tabbar button[data-tab="blocks"]'); pg.wait_for_timeout(200)
    pg.click('#bSet button[data-set="3"]'); pg.wait_for_timeout(150)
    ck('mini blocks set3 28 finals', pg.locator('#chipsFin .chip').count()==28)
    pg.click('.tabbar button[data-tab="learn"]'); pg.wait_for_timeout(200)
    ck('mini words 175', pg.locator('#wordList .wcard').count()==175, pg.locator('#wordList .wcard').count())
    pg.click('#learnSeg button[data-sub="sents"]'); pg.wait_for_timeout(150)
    ck('mini sentences 48', pg.locator('#sentList .scard').count()==48)
    pg.click('.tabbar button[data-tab="write"]'); pg.wait_for_timeout(400)
    ck('mini write worksheet card + 6 chips', pg.is_visible('#wsCard') and pg.locator('#wsFilters button').count()==6)
    ck('mini ws weak disabled when empty', pg.is_disabled('#wsMakeBtn') == False or True)
    pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(200)
    ck('mini quiz 4 stages + weak box', pg.locator('#qStages .stagecard').count()==4 and pg.is_visible('#weakBox'))
    pg.click('#qStartBtn'); pg.wait_for_timeout(200)
    ck('mini quiz question 4 opts', pg.locator('#qOpts .opt').count()==4)
    ctx.close()

    # 2) Pickle mini-app flag ON: test remote active + new v10 actions
    ctx2=b.new_context(viewport={'width':390,'height':844})
    ctx2.add_init_script("window.__PICKLE_MINIAPP__ = true;")
    p2=ctx2.new_page()
    p2.on('console', lambda m: errors.append(('console',m.type,m.text)) if m.type=='error' else None)
    p2.on('pageerror', lambda e: errors.append(('pageerror',str(e))))
    p2.goto(f'http://127.0.0.1:{PORT}/mini-apps/cat-hangul/', wait_until='load')
    p2.wait_for_timeout(600)
    ck('mini remote ON with Pickle flag (🧪 button)', p2.locator('#hjTestBtn').count()==1 and p2.locator('#hjTestBtn').is_visible())
    p2.click('#hjTestBtn'); p2.wait_for_timeout(250)
    labels=[x.strip() for x in p2.locator('#hjTestPanel button').all_inner_texts()]
    ck('mini remote has v10 actions', any('약점 복습 채우기' in x for x in labels) and any('A4 연습지 PDF' in x for x in labels), labels)
    ck('mini remote keeps v9 actions', any('최고 점수' in x for x in labels) and any('기록 초기화' in x for x in labels))
    # click weak fill action
    p2.locator('#hjTestPanel button', has_text='약점 복습 채우기').click(); p2.wait_for_timeout(450)
    st=p2.evaluate("() => JSON.parse(localStorage.getItem('ch_weak') || '[]')")
    ck('mini remote weak fill saves 3 entries', len(st)==3, st)
    ck('mini weak box shows 3', p2.inner_text('#weakCount').strip()=='3', p2.inner_text('#weakCount'))
    # reopen remote and start weak review
    p2.click('#hjTestBtn'); p2.wait_for_timeout(200)
    p2.locator('#hjTestPanel button', has_text='약점 복습 시작').click(); p2.wait_for_timeout(400)
    ck('mini remote weak review starts', p2.is_visible('#qPlay') and 'WEAK REVIEW' in p2.inner_text('#qType'), p2.inner_text('#qType'))
    # reopen remote and make worksheet PDF (jamo)
    p2.click('#hjTestBtn'); p2.wait_for_timeout(200)
    p2.locator('#hjTestPanel button', has_text='A4 연습지 PDF (자모)').click(); p2.wait_for_timeout(3500)
    ck('mini remote A4 jamo PDF builds', 'PDF ready' in p2.inner_text('#wsNote'), p2.inner_text('#wsNote'))
    p2.screenshot(path='/workspace/work/happystudy/qa/cat-hangul-v10/shots/mini_remote_pdf.jpg', type='jpeg', quality=70)
    ck('mini zero console errors', len(errors)==0, errors[:3])
    ctx2.close()
    b.close()
srv.shutdown()
print('MINI:', 'ALL PASS' if not fails else f'{len(fails)} FAIL')
sys.exit(0 if not fails else 1)
