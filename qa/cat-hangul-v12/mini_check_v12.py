#!/usr/bin/env python3
"""Cat Hangul v12 mini-app check — test remote off on HTTP, on with Pickle flag; v11 board/hints + v12 explanation layer."""
import http.server, socketserver, threading, functools, sys, time, pathlib
from playwright.sync_api import sync_playwright
ROOT = '/workspace'; PORT = 8801
SRC = pathlib.Path('/workspace/mini-apps/cat-hangul/index.html').read_text(encoding='utf-8')

class Quiet(http.server.SimpleHTTPRequestHandler):
    timeout = 5
    def log_message(self, *a): pass
class Srv(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64
    def process_request(self, request, client_address):
        try:
            super().process_request(request, client_address)
        except RuntimeError:
            try: self.finish_request(request, client_address)
            except Exception: pass
            finally:
                try: self.shutdown_request(request)
                except Exception: pass
    def handle_error(self, *a): pass
srv = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

errors = []; fails = []
def ck(n, c, d=''):
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' — ' + str(d)))
    if not c: fails.append(n)

with sync_playwright() as p:
    b = None
    for attempt in range(12):
        try:
            b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-zygote', '--renderer-process-limit=1'])
            _c = b.new_context(viewport={'width': 390, 'height': 844}); _pp = _c.new_page(); _pp.close(); _c.close()
            break
        except Exception as e:
            print('launch retry', attempt, str(e)[:50]); time.sleep(4)

    ck('mini source: test remote core + adapter present', 'hj-test-remote-core' in SRC and 'hj-test-remote-adapter' in SRC)
    ck('mini source: PWA SW registration + @font-face dropped', 'serviceWorker' not in SRC and '@font-face' not in SRC)
    ck('mini source: v12 version + board actions + v12 explanations', 'content="v12"' in SRC and '정복률 보드 채우기' in SRC and 'ch_mastery' in SRC and 'WORD_TIPS' in SRC and 'KO_FIN_TIPS' in SRC and 'PART_EN' in SRC)

    # 1) plain HTTP: test remote stays off
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(('console', m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append(('pageerror', str(e))))
    pg.goto(f'http://127.0.0.1:{PORT}/mini-apps/cat-hangul/', wait_until='load')
    pg.wait_for_timeout(600)
    ck('mini title', 'Cat Hangul' in pg.title(), pg.title())
    ck('mini splash v12 copy (sound tips)', pg.is_visible('#titleScreen') and '40 jamo' in pg.inner_text('.sp-sub') and 'mastery board' in pg.inner_text('.sp-sub') and 'sound tips' in pg.inner_text('.sp-sub'), pg.inner_text('.sp-sub')[:90])
    ck('mini remote OFF on http (no 🧪 visible, no test btn)', pg.locator('text=🧪').count() == 0 and pg.locator('#hjTestBtn').count() == 0)
    pg.click('#spStart'); pg.wait_for_timeout(500)
    ck('mini home 6 cards + mastery strip', pg.locator('.bento .bcard').count() == 6 and pg.is_visible('#homeMastery'))
    pg.click('#homeMastery'); pg.wait_for_timeout(400)
    ck('mini board 206 items (31 jamo + 175 words)', pg.is_visible('#view-board') and pg.locator('#bdItems .bditem').count() == 31 and pg.locator('#bdItems .bdword').count() == 175)
    pg.click('#bdGroups .bdg[data-g="w"]'); pg.wait_for_timeout(200)
    ck('mini board Words group 175 rows', pg.locator('#bdItems .bdword').count() == 175)
    pg.locator('#bdItems .bdword[data-key="고양이"]').click(); pg.wait_for_timeout(300)
    ck('mini word sheet: say hint + example + speaker', pg.is_visible('#bdSheetWrap') and 'Say it: go-yang-i' in pg.inner_text('#bdSheetTip') and pg.is_visible('#bdExSpk'))
    pg.click('#bdSheetClose'); pg.wait_for_timeout(200)
    pg.click('#bdBack'); pg.wait_for_timeout(250)
    pg.click('.tabbar button[data-tab="write"]'); pg.wait_for_timeout(500)
    ck('mini write: tip + everyday words', 'soft' in pg.inner_text('#wTip') and pg.locator('#wLinkChips button').count() >= 1)
    pg.click('.tabbar button[data-tab="learn"]'); pg.wait_for_timeout(300)
    ck('mini words 175 + say hint + know-it buttons', pg.locator('#wordList .wcard').count() == 175 and 'goyangi · go-yang-i' in pg.locator('#wordList .wcard').first.locator('.wrr').inner_text() and pg.locator('#wordList .wk').count() == 175)
    pg.click('#learnSeg button[data-sub="sents"]'); pg.wait_for_timeout(150)
    ck('mini sentences 48', pg.locator('#sentList .scard').count() == 48)
    pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(200)
    ck('mini quiz 4 stages + weak box', pg.locator('#qStages .stagecard').count() == 4 and pg.is_visible('#weakBox'))
    pg.click('#qStartBtn'); pg.wait_for_timeout(200)
    ck('mini quiz question 4 opts', pg.locator('#qOpts .opt').count() == 4)
    # v12: answer a question and check the explanation layer (tip + why + you picked)
    saw_why = False; saw_pick = False; saw_break = False; saw_tip = False
    for _ in range(10):
        n = pg.locator('#qOpts .opt').count()
        pg.locator('#qOpts .opt').nth(1 % n).click(); pg.wait_for_timeout(120)
        tip = pg.inner_text('#qTipText') if pg.is_visible('#qTip') else ''
        if pg.is_visible('#qWhy') and len(pg.inner_text('#qWhy')) >= 10: saw_why = True
        if 'you picked ' in (pg.inner_text('#qFb') if pg.is_visible('#qFb') else ''): saw_pick = True
        if ' = ' in tip and '(' in tip: saw_break = True
        if len(tip) >= 20: saw_tip = True
        if saw_why and saw_pick and saw_break and saw_tip: break
        if pg.is_visible('#qNextBtn'):
            pg.click('#qNextBtn'); pg.wait_for_timeout(110)
        else:
            break
    ck('mini quiz v12: tip breakdown + #qWhy sound rule + "(you picked …)" feedback', saw_why and saw_pick and saw_break and saw_tip, (saw_why, saw_pick, saw_break, saw_tip))
    pg.screenshot(path='/workspace/work/happystudy/qa/cat-hangul-v12/shots/mini_quiz_explain.jpg', type='jpeg', quality=70)
    ctx.close()

    # 2) Pickle mini-app flag ON: test remote active + v11 actions
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844})
    ctx2.add_init_script("window.__PICKLE_MINIAPP__ = true;")
    p2 = ctx2.new_page()
    p2.on('console', lambda m: errors.append(('console', m.type, m.text)) if m.type == 'error' else None)
    p2.on('pageerror', lambda e: errors.append(('pageerror', str(e))))
    p2.goto(f'http://127.0.0.1:{PORT}/mini-apps/cat-hangul/', wait_until='load')
    p2.wait_for_timeout(650)
    ck('mini remote ON with Pickle flag (🧪 button)', p2.locator('#hjTestBtn').count() == 1 and p2.locator('#hjTestBtn').is_visible())
    p2.click('#hjTestBtn'); p2.wait_for_timeout(250)
    labels = [x.strip() for x in p2.locator('#hjTestPanel button').all_inner_texts()]
    ck('mini remote has v10 + v11 + v12 actions', any('약점 복습 채우기' in x for x in labels) and any('A4 연습지 PDF' in x for x in labels) and any('정복률 보드 열기' in x for x in labels) and any('정복률 보드 채우기' in x for x in labels) and any('따라쓰기 발음 힌트' in x for x in labels) and any('퀴즈 해설' in x for x in labels), labels)
    p2.locator('#hjTestPanel button', has_text='정복률 보드 채우기').click(); p2.wait_for_timeout(500)
    ck('mini remote board fill: board visible + 206 items', p2.is_visible('#view-board') and p2.locator('#bdItems .bditem').count() == 31 and p2.locator('#bdItems .bdword').count() == 175)
    legend = p2.inner_text('#bdLegend')
    ck('mini board seeded counts: Weak 3 · Learning 2 · Mastered 1', 'Weak 3' in legend and 'Learning 2' in legend and 'Mastered 1' in legend, legend)
    ck('mini board seeded sub: 1/206 mastered', '1 / 206 mastered' in p2.inner_text('#bdTotal') and p2.is_visible('#bdExtra'))
    p2.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').click(); p2.wait_for_timeout(300)
    ck('mini board ㄱ weak sheet + I know it clears', p2.inner_text('#bdSheetBadge').strip() == 'Weak')
    p2.click('#bdActKnown'); p2.wait_for_timeout(300)
    st = p2.evaluate("() => ({m: JSON.parse(localStorage.getItem('ch_mastery') || '{}'), w: JSON.parse(localStorage.getItem('ch_weak') || '[]')})")
    ck('mini I know it → c:ㄱ mastered + jamo:ㄱ cleared', st['m'].get('c:ㄱ', {}).get('streak', 0) >= 2 and not any(x['id'] == 'jamo:ㄱ' for x in st['w']), (st['m'].get('c:ㄱ'), [x['id'] for x in st['w']]))
    p2.click('#bdSheetClose'); p2.wait_for_timeout(200)
    # reopen remote → open board action & write hint action
    p2.click('#hjTestBtn'); p2.wait_for_timeout(200)
    p2.locator('#hjTestPanel button', has_text='따라쓰기 발음 힌트 보기').click(); p2.wait_for_timeout(450)
    ck('mini remote write hint action: write view + tip + everyday words', p2.is_visible('#view-write') and 'soft' in p2.inner_text('#wTip') and p2.locator('#wLinkChips button').count() >= 1)
    p2.click('#hjTestBtn'); p2.wait_for_timeout(200)
    p2.locator('#hjTestPanel button', has_text='정복률 보드 열기').click(); p2.wait_for_timeout(400)
    ck('mini remote board open action', p2.is_visible('#view-board'))
    p2.click('#hjTestBtn'); p2.wait_for_timeout(200)
    p2.locator('#hjTestPanel button', has_text='퀴즈 해설').click(); p2.wait_for_timeout(450)
    ck('mini remote v12 quiz explanation action: qWhy visible + tip + picked feedback', p2.is_visible('#qPlay') and p2.is_visible('#qWhy') and len(p2.inner_text('#qWhy')) >= 10 and 'you picked' in p2.inner_text('#qFb') and len(p2.inner_text('#qTipText')) >= 20, (p2.inner_text('#qWhy')[:60], p2.inner_text('#qFb')[:80]))
    p2.click('#hjTestBtn'); p2.wait_for_timeout(200)
    p2.screenshot(path='/workspace/work/happystudy/qa/cat-hangul-v12/shots/mini_board_seeded.jpg', type='jpeg', quality=70)
    p2.locator('#hjTestPanel button', has_text='약점 복습 채우기').click(); p2.wait_for_timeout(450)
    st2 = p2.evaluate("() => JSON.parse(localStorage.getItem('ch_weak') || '[]')")
    ck('mini remote v10 weak fill still works (3 entries)', len(st2) == 3, st2)
    ck('mini zero console errors', len(errors) == 0, errors[:3])
    ctx2.close()
    b.close()
srv.shutdown()
print('MINI:', 'ALL PASS' if not fails else f'{len(fails)} FAIL')
sys.exit(0 if not fails else 1)
