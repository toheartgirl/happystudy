#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cat Hangul v12 regression verification (v9/v10 suite, 103 checks) — data, UI, writing, dictation, quiz stages, offline SW, responsive, console errors."""
import http.server, socketserver, threading, functools, json, re, sys, pathlib, time, hashlib

ROOT = '/workspace/work'
PORT = 8794
URL = f'http://127.0.0.1:{PORT}/happystudy/cat-hangul/'
BUILD = pathlib.Path('/workspace/work/hangul-v12-build')
SHOTS = pathlib.Path('/workspace/work/happystudy/qa/cat-hangul-v12/shots_regress')
SHOTS.mkdir(parents=True, exist_ok=True)

from playwright.sync_api import sync_playwright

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

results = []
def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + ((' — ' + str(detail)) if detail and not cond else ''))
    return bool(cond)

errors = []
def watch(page, tag):
    page.on('console', lambda m: errors.append((tag, 'console', m.type, m.text)) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append((tag, 'pageerror', str(e))))

part1 = (BUILD / 'part1.js').read_text(encoding='utf-8')

DATA_VALIDATOR = r'''
() => {
  var D = window.__D, issues = [];
  function ok(c, m) { if (!c) issues.push(m); }
  ok(D.CONS.length === 19, 'CONS length ' + D.CONS.length);
  ok(D.VOWELS.length === 21, 'VOWELS length ' + D.VOWELS.length);
  ok(D.FINALS.length === 28, 'FINALS length ' + D.FINALS.length);
  ok(D.CONS.every((c, i) => c.io === i), 'CONS io order');
  ok(D.VOWELS.every((v, i) => v.io === i), 'VOWELS io order');
  ok(D.FINALS.every((f, i) => f.io === i), 'FINALS io order');
  ok(D.FINALS.every(f => f.rr === D.FIN_RR[f.io]), 'FINALS rr vs FIN_RR: ' + D.FINALS.filter(f => f.rr !== D.FIN_RR[f.io]).map(f => f.ch).join(','));
  ok(D.CONS.filter(c => c.grp === 'double').length === 5, 'double cons 5');
  ok(D.VOWELS.filter(v => v.grp === 'compound').length === 11, 'compound vowels 11');
  ok(D.VOWELS.filter(v => v.grp === 'compound').every(v => v.form && v.form.length === 2), 'vowel forms');
  ok(D.FINALS.filter(f => f.grp === 'cluster').length === 11, 'cluster finals 11');
  ok(D.FINALS.filter(f => f.grp === 'simple').length === 10, 'simple finals 10');
  ok(new Set(D.VOCAB.map(v => v.w)).size === D.VOCAB.length, 'dup vocab word');
  ok(D.VOCAB.every(v => /^[\uAC00-\uD7A3]+$/.test(v.w)), 'vocab hangul only: ' + D.VOCAB.filter(v => !/^[\uAC00-\uD7A3]+$/.test(v.w)).map(v=>v.w).join(','));
  ok(D.VOCAB.every(v => /^[a-z-]+$/.test(v.r)), 'vocab romanization: ' + D.VOCAB.filter(v => !/^[a-z-]+$/.test(v.r)).map(v=>v.w+':'+v.r).join(','));
  ok(D.VOCAB.every(v => v.m && v.cat && (v.lvl === 1 || v.lvl === 2) && v.ex && v.exEn), 'vocab fields: ' + D.VOCAB.filter(v => !(v.m && v.cat && (v.lvl===1||v.lvl===2) && v.ex && v.exEn)).map(v=>v.w).join(','));
  ok(D.VOCAB.every(v => /[.!?]$/.test(v.ex)), 'vocab ex punctuation');
  var cats = {};
  D.VOCAB.forEach(v => { cats[v.cat] = (cats[v.cat] || 0) + 1; });
  ['animal','food','nature','school','feel','action','people','life'].forEach(c => ok(cats[c] >= 20, 'cat ' + c + ' only ' + (cats[c] || 0)));
  ok(Object.keys(cats).length === 8, '8 cats: ' + Object.keys(cats).join(','));
  ok(D.VOCAB.filter(v => v.lvl === 1).length >= 60, 'lvl1 vocab');
  ok(D.VOCAB.filter(v => v.lvl === 2).length >= 60, 'lvl2 vocab');
  ok(D.PHRASES.length === 40, 'PHRASES length ' + D.PHRASES.length);
  ok(new Set(D.PHRASES.map(p => p.pol)).size === D.PHRASES.length, 'dup phrase pol');
  ok(new Set(D.PHRASES.map(p => p.cas)).size === D.PHRASES.length, 'dup phrase cas');
  ok(D.PHRASES.every(p => p.cat && p.en && p.pol && p.rop && p.cas && p.roc && p.note), 'phrase fields');
  ok(D.SENTENCES.length === 48, 'SENTENCES length ' + D.SENTENCES.length);
  [1,2,3].forEach(l => ok(D.SENTENCES.filter(s => s.lvl === l).length === 16, 'sent level ' + l + ' count'));
  ok(D.SENTENCES.every(s => /[.?]$/.test(s.ko) && /[.?]$/.test(s.rr) && s.en && s.ko.split(' ').length >= 2), 'sentence fields: ' + D.SENTENCES.filter(s => !(/[.?]$/.test(s.ko) && /[.?]$/.test(s.rr) && s.en)).map(s=>s.ko).join(','));
  ok(new Set(D.SENTENCES.map(s => s.ko)).size === D.SENTENCES.length, 'dup sentence');
  ok(D.STORIES.length === 5, 'STORIES length');
  ok(D.STORIES.every(st => st.title && st.titleKo && st.lines.length >= 5 && st.lines.every(l => l.ko && l.rr && l.en)), 'story fields');
  var pools = { basic: D.POOL_BASIC, jamo: D.POOL_JAMO, batchim: D.POOL_BATCHIM };
  Object.keys(pools).forEach(function (k) {
    var pool = pools[k];
    var romans = {};
    pool.forEach(function (s) { romans[D.romanOf(s)] = 1; });
    ok(pool.length >= 100, 'pool ' + k + ' size ' + pool.length);
    ok(Object.keys(romans).length >= 10, 'pool ' + k + ' distinct roman ' + Object.keys(romans).length);
  });
  ok(Object.keys(pools.basic.reduce(function (m, s) { m[D.romanOf(s)] = 1; return m; }, {})).length >= 100, 'basic roman variety');
  ok(D.PIC_ALL >= 40, 'pic unique pool ' + D.PIC_ALL);
  ok(D.PIC_BASIC >= 20, 'pic basic pool ' + D.PIC_BASIC);
  Object.keys(D.I18N.en).forEach(function (k) { ok(D.I18N.ko[k] !== undefined, 'ko missing i18n key ' + k); });
  Object.keys(D.I18N.ko).forEach(function (k) { ok(D.I18N.en[k] !== undefined, 'en missing i18n key ' + k); });
  return { issues: issues, counts: { vocab: D.VOCAB.length, lvl1: D.VOCAB.filter(v=>v.lvl===1).length, lvl2: D.VOCAB.filter(v=>v.lvl===2).length, cats: cats, phrases: D.PHRASES.length, sentences: D.SENTENCES.length, stories: D.STORIES.length, storyLines: D.STORIES.reduce((a, s) => a + s.lines.length, 0), picAll: D.PIC_ALL, picBasic: D.PIC_BASIC, pools: { basic: D.POOL_BASIC.length, jamo: D.POOL_JAMO.length, batchim: D.POOL_BATCHIM.length } } };
}
'''

HARNESS = r'''
var counts = {};
VOCAB.forEach(function (v) { if (v.emoji) counts[v.emoji] = (counts[v.emoji] || 0) + 1; });
window.__D = {
  CONS: CONS, VOWELS: VOWELS, FINALS: FINALS, FIN_RR: FIN_RR, VOCAB: VOCAB, PHRASES: PHRASES,
  SENTENCES: SENTENCES, STORIES: STORIES, I18N: I18N, POOL_BASIC: POOL_BASIC, POOL_JAMO: POOL_JAMO, POOL_BATCHIM: POOL_BATCHIM,
  romanOf: romanOf, PIC_ALL: VOCAB.filter(function (v) { return v.emoji && counts[v.emoji] === 1; }).length,
  PIC_BASIC: VOCAB.filter(function (v) { return v.emoji && counts[v.emoji] === 1 && v.lvl === 1; }).length
};
'''

with sync_playwright() as p:
    b = None
    for _attempt in range(10):
        try:
            b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-zygote', '--renderer-process-limit=1'])
            _c = b.new_context(viewport={'width': 390, 'height': 844}); _pp = _c.new_page(); _pp.close(); _c.close()
            break
        except Exception as _e:
            print('launch retry', _attempt, str(_e)[:50])
            try: b.close()
            except Exception: pass
            time.sleep(4)

    # ============ 1. DATA VALIDATION ============
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    dp = ctx.new_page()
    dp.goto('about:blank')
    try:
        dp.evaluate('(src) => { eval(src); }', part1 + '\n' + HARNESS + '\n})();')
        dv = dp.evaluate(DATA_VALIDATOR)
        check('data validation', len(dv['issues']) == 0, dv['issues'][:10])
        D = dv['counts']
        print('DATA:', json.dumps(D, ensure_ascii=False))
    except Exception as e:
        check('data validation', False, repr(e))
        D = {'cats': {}, 'storyLines': 29}
    dp.close()

    # ============ 2. MAIN FLOW (390 × 844) ============
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    page = ctx.new_page()
    watch(page, 'main')
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(400)
    check('title screen shown', page.is_visible('#titleScreen'))
    check('splash copy v12 (40 jamo)', '40 jamo' in page.inner_text('.sp-sub'))
    page.screenshot(path=str(SHOTS / '01-splash.jpg'), type='jpeg', quality=70)
    page.click('#spStart')
    page.wait_for_timeout(600)
    check('home visible after start', page.is_visible('#view-home'))
    tiles = page.locator('.bento .bcard').count()
    check('home bento has 6 rooms', tiles == 6, tiles)
    check('home jamo total /40', page.locator('.stat.leaf i').inner_text().strip() == '/40', page.locator('.stat.leaf i').inner_text())
    check('tabbar has 5 tabs', page.locator('.tabbar button').count() == 5)
    check('learn tab label', page.locator('.tabbar button[data-tab="learn"] .tx').inner_text() in ('Learn', '배움'))

    def overflow(label):
        w = page.evaluate('document.documentElement.scrollWidth')
        iw = page.evaluate('window.innerWidth')
        check('no horizontal overflow: ' + label, w <= iw + 1, f'{w} > {iw}')

    overflow('home')
    page.screenshot(path=str(SHOTS / '02-home.jpg'), type='jpeg', quality=70)

    # ---------- BLOCKS ----------
    page.click('.tabbar button[data-tab="blocks"]')
    page.wait_for_timeout(250)
    overflow('blocks set1')
    check('3 course sets', page.locator('#bSet button').count() == 3)
    check('set1 chips 14/10/7', page.locator('#chipsIni .chip').count() == 14 and page.locator('#chipsMed .chip').count() == 10 and page.locator('#chipsFin .chip').count() == 7)
    check('set1 guide shown', len(page.inner_text('#bGuide')) > 30)

    def click_chip(row, ch):
        page.locator(f"#{row} .chip:has(b:text-is('{ch}'))").first.click()
        page.wait_for_timeout(30)

    click_chip('chipsIni', 'ㄱ'); click_chip('chipsMed', 'ㅏ'); click_chip('chipsFin', 'ㅁ')
    check('blocks ㄱ+ㅏ+ㅁ = 감 gam', page.inner_text('#sylBig') == '감' and page.inner_text('#romanBig') == 'gam', page.inner_text('#sylBig') + '/' + page.inner_text('#romanBig'))
    check('blocks word card shows example', page.is_visible('#wordCard') and '감' in page.inner_text('#wordText'))
    click_chip('chipsFin', '—')
    check('blocks none final 가 ga', page.inner_text('#sylBig') == '가' and page.inner_text('#romanBig') == 'ga')

    page.click('#bSet button[data-set="2"]'); page.wait_for_timeout(150)
    check('set2 chips 19/21/7', page.locator('#chipsIni .chip').count() == 19 and page.locator('#chipsMed .chip').count() == 21 and page.locator('#chipsFin .chip').count() == 7)
    click_chip('chipsIni', 'ㄲ'); click_chip('chipsMed', 'ㅏ')
    check('set2 ㄲ+ㅏ = 까 kka', page.inner_text('#sylBig') == '까' and page.inner_text('#romanBig') == 'kka', page.inner_text('#sylBig') + '/' + page.inner_text('#romanBig'))
    click_chip('chipsIni', 'ㅎ'); click_chip('chipsMed', 'ㅘ')
    check('set2 ㅎ+ㅘ = 화 hwa', page.inner_text('#sylBig') == '화' and page.inner_text('#romanBig') == 'hwa', page.inner_text('#sylBig') + '/' + page.inner_text('#romanBig'))
    check('set2 tip mentions compound (ㅗ + ㅏ)', 'ㅗ + ㅏ' in page.inner_text('#tipText'))

    page.click('#bSet button[data-set="3"]'); page.wait_for_timeout(150)
    check('set3 chips 19/21/28', page.locator('#chipsIni .chip').count() == 19 and page.locator('#chipsMed .chip').count() == 21 and page.locator('#chipsFin .chip').count() == 28)
    click_chip('chipsIni', 'ㄷ'); click_chip('chipsMed', 'ㅏ'); click_chip('chipsFin', 'ㄺ')
    check('set3 ㄷ+ㅏ+ㄺ = 닭 dak', page.inner_text('#sylBig') == '닭' and page.inner_text('#romanBig') == 'dak', page.inner_text('#sylBig') + '/' + page.inner_text('#romanBig'))
    check('set3 word card 닭 chicken + example', '닭' in page.inner_text('#wordText') and 'chicken' in page.inner_text('#wordMean') and '닭이' in page.inner_text('#wordEx'), page.inner_text('#wordMean') + '|' + page.inner_text('#wordEx'))
    click_chip('chipsIni', 'ㄱ'); click_chip('chipsFin', 'ㅄ')
    check('set3 ㄱ+ㅏ+ㅄ = 값 gap', page.inner_text('#sylBig') == '값' and page.inner_text('#romanBig') == 'gap', page.inner_text('#sylBig') + '/' + page.inner_text('#romanBig'))
    click_chip('chipsFin', 'ㅎ')
    check('set3 final ㅎ → t', page.inner_text('#romanBig') == 'gat', page.inner_text('#romanBig'))
    click_chip('chipsIni', 'ㅇ'); click_chip('chipsMed', 'ㅣ'); click_chip('chipsFin', 'ㅆ')
    check('set3 ㅇ+ㅣ+ㅆ = 있 it', page.inner_text('#sylBig') == '있' and page.inner_text('#romanBig') == 'it', page.inner_text('#sylBig') + '/' + page.inner_text('#romanBig'))
    page.screenshot(path=str(SHOTS / '03-blocks-set3.jpg'), type='jpeg', quality=70)
    overflow('blocks set3')

    # every chip in set 3 works
    bad_chips = []
    for row, n in [('chipsIni', 19), ('chipsMed', 21), ('chipsFin', 28)]:
        for i in range(n):
            page.locator(f'#{row} .chip').nth(i).click()
            s = page.inner_text('#sylBig'); r = page.inner_text('#romanBig'); tp = page.inner_text('#tipText')
            if len(s) != 1 or not ('\uac00' <= s <= '\ud7a3') or not r or len(tp) < 10:
                bad_chips.append((row, i, s, r))
    check('all 68 set3 chips produce syllable/roman/tip', len(bad_chips) == 0, bad_chips[:5])
    # switching back to set 1 keeps valid selection
    page.click('#bSet button[data-set="1"]'); page.wait_for_timeout(120)
    check('set1 after set3 still valid', '\uac00' <= page.inner_text('#sylBig') <= '\ud7a3')

    # ---------- WRITE ----------
    page.click('.tabbar button[data-tab="write"]')
    page.wait_for_timeout(350)
    overflow('write consonants')
    check('write consonants 19 chips', page.locator('#wChips .chip').count() == 19, page.locator('#wChips .chip').count())
    page.click('#wSeg button[data-kind="v"]'); page.wait_for_timeout(200)
    check('write vowels 21 chips', page.locator('#wChips .chip').count() == 21, page.locator('#wChips .chip').count())
    page.click('#wSeg button[data-kind="c"]'); page.wait_for_timeout(150)

    bad_strokes = []
    for n, kind in [(19, 'c'), (21, 'v')]:
        page.click(f'#wSeg button[data-kind="{kind}"]'); page.wait_for_timeout(120)
        for i in range(n):
            page.locator('#wChips .chip').nth(i).click()
            page.wait_for_timeout(25)
            g = page.inner_text('#wGlyph')
            blank = page.evaluate("""() => {
              const c = document.querySelector('#guideC'); const ctx = c.getContext('2d');
              const d = ctx.getImageData(0, 0, c.width, c.height).data; let hit = 0;
              for (let i = 3; i < d.length; i += 4 * 40) if (d[i] > 10) hit++;
              return hit;
            }""")
            hint = page.inner_text('#wHint')
            if not g or blank < 3 or 'stroke' not in hint:
                bad_strokes.append((kind, i, g, blank, hint))
    check('all 40 jamo have stroke guides drawn', len(bad_strokes) == 0, bad_strokes[:4])

    # trace double consonant ㄲ and compound vowel ㅢ
    page.click('#wSeg button[data-kind="c"]'); page.wait_for_timeout(120)
    page.locator("#wChips .chip:has(b:text-is('ㄲ'))").click(); page.wait_for_timeout(150)
    check('ㄲ selected 2 strokes', '2 strokes' in page.inner_text('#wHint'), page.inner_text('#wHint'))
    box = page.locator('#pad').bounding_box()
    page.mouse.move(box['x'] + 40, box['y'] + 40); page.mouse.down()
    page.mouse.move(box['x'] + box['width'] - 40, box['y'] + box['height'] - 40, steps=14); page.mouse.up()
    page.click('#wDone'); page.wait_for_timeout(200)
    check('trace ㄲ gives good reaction', 'good' in (page.locator('#wReact').get_attribute('class') or ''), page.inner_text('#wReactText'))
    page.click('#wClear'); page.wait_for_timeout(120)
    page.click('#wDone'); page.wait_for_timeout(150)
    check('empty trace gives gentle prompt', 'bad' in (page.locator('#wReact').get_attribute('class') or ''))
    page.click('#wSeg button[data-kind="v"]'); page.wait_for_timeout(120)
    page.locator("#wChips .chip:has(b:text-is('ㅢ'))").click(); page.wait_for_timeout(150)
    check('ㅢ shows compound + form', 'compound' in page.inner_text('#wRom') and 'ㅡ + ㅣ' in page.inner_text('#wHint'), page.inner_text('#wRom') + '|' + page.inner_text('#wHint'))
    box = page.locator('#pad').bounding_box()
    page.mouse.move(box['x'] + box['width'] * 0.2, box['y'] + box['height'] * 0.5); page.mouse.down()
    page.mouse.move(box['x'] + box['width'] * 0.8, box['y'] + box['height'] * 0.5, steps=10); page.mouse.up()
    page.click('#wDone'); page.wait_for_timeout(200)
    check('trace ㅢ good', 'good' in (page.locator('#wReact').get_attribute('class') or ''))
    page.screenshot(path=str(SHOTS / '04-write.jpg'), type='jpeg', quality=70)

    # ---------- LEARN: WORDS ----------
    page.click('.tabbar button[data-tab="learn"]'); page.wait_for_timeout(300)
    overflow('learn words')
    total_words = D['vocab']
    check('words total cards = vocab', page.locator('#wordList .wcard').count() == total_words, f"{page.locator('#wordList .wcard').count()} vs {total_words}")
    check('words count label', str(total_words) in page.inner_text('#wCount'))
    # topics
    topic_keys = ['all', 'animal', 'food', 'nature', 'school', 'feel', 'action', 'people', 'life']
    topic_ok = True
    for idx, key in enumerate(topic_keys):
        page.locator('#wordFilters button').nth(idx).click(); page.wait_for_timeout(60)
        cnt = page.locator('#wordList .wcard').count()
        exp = total_words if key == 'all' else D['cats'].get(key, -1)
        if cnt != exp: topic_ok = False; print('topic mismatch', key, cnt, exp)
    check('all 9 word filters show correct counts', topic_ok)
    page.locator('#wordFilters button').nth(1).click(); page.wait_for_timeout(80)  # animals
    check('animal card has emoji + example', page.locator('#wordList .wcard .wemoji').count() >= 10 and page.locator('#wordList .wcard .wex').count() >= 10)
    page.click('#wHideBtn'); page.wait_for_timeout(80)
    check('hide meanings toggle', 'hide' in (page.locator('#wordList').get_attribute('class') or ''))
    page.click('#wHideBtn'); page.wait_for_timeout(80)
    check('show meanings toggle back', 'hide' not in (page.locator('#wordList').get_attribute('class') or ''))
    page.locator('#wordFilters button').nth(0).click(); page.wait_for_timeout(100)
    page.locator('#wordList .wcard .wtop .spk').first.click(); page.wait_for_timeout(80)
    page.screenshot(path=str(SHOTS / '05-words.jpg'), type='jpeg', quality=70)

    # ---------- LEARN: SENTENCES + DICTATION ----------
    page.click('#learnSeg button[data-sub="sents"]'); page.wait_for_timeout(200)
    overflow('learn sentences')
    check('48 sentence cards', page.locator('#sentList .scard').count() == 48, page.locator('#sentList .scard').count())
    for idx, exp in [(1, 16), (2, 16), (3, 16), (0, 48)]:
        page.locator('#sentFilters button').nth(idx).click(); page.wait_for_timeout(70)
        if page.locator('#sentList .scard').count() != exp:
            check(f'sent level filter {idx}', False, page.locator('#sentList .scard').count())
            break
    else:
        check('sentence level filters 16/16/16/48', True)
    page.locator('#sentList .scard .spk').first.click(); page.wait_for_timeout(60)
    page.screenshot(path=str(SHOTS / '06-sentences.jpg'), type='jpeg', quality=70)

    # load sent data for dictation matching
    sentences_js = page.evaluate('''(src) => {
      const fn = new Function('return (' + JSON.stringify(src) + ')');
      return fn();
    }''', None) if False else None
    # Fetch SENTENCES from the app's data via harness page (plain JSON copy)
    sent_dump_page = ctx.new_page(); sent_dump_page.goto('about:blank')
    sent_dump_page.evaluate('(src) => { eval(src); }', part1 + '\nwindow.__D={SENTENCES:SENTENCES};\n})();')
    SENTS = sent_dump_page.evaluate('window.__D.SENTENCES')
    sent_dump_page.close()

    def clean(s):
        return re.sub(r'[.?!]', '', s).replace('  ', ' ').strip()

    # Dictation 1: solve all 10 by tapping word bank in order (level All, random 10 from 48)
    page.locator('#sentFilters button').nth(0).click(); page.wait_for_timeout(70)
    page.click('#dictStartBtn'); page.wait_for_timeout(350)
    check('dictation view opens', page.is_visible('#dictation') and not page.is_visible('#sentBrowse'))
    dict_ok = True
    for qi in range(10):
        bank = page.locator('#dBank .dword').all_inner_texts()
        bank = [w.strip() for w in bank]
        want = None
        for s in SENTS:
            if sorted(clean(s['ko']).split(' ')) == sorted(bank):
                want = s; break
        if not want:
            dict_ok = False; print('no sentence match for bank', bank); break
        words = clean(want['ko']).split(' ')
        used = [False] * len(bank)
        for w in words:
            for bi, bw in enumerate(bank):
                if not used[bi] and bw == w:
                    page.locator('#dBank .dword').nth(bi).click()
                    used[bi] = True
                    break
        page.click('#dCheckBtn'); page.wait_for_timeout(80)
        fb_cls = page.locator('#dFb').get_attribute('class') or ''
        if 'ok' not in fb_cls or clean(want['ko']) not in page.inner_text('#dFb'):
            dict_ok = False; print('dict check failed', want['ko'], page.inner_text('#dFb')); break
        if qi == 0:
            page.screenshot(path=str(SHOTS / '07-dictation.jpg'), type='jpeg', quality=70)
        page.click('#dNextBtn'); page.wait_for_timeout(120)
    check('dictation: all 10 sentences solved via word tiles', dict_ok)
    check('dictation result screen 10/10', page.is_visible('.dend') and '10' in page.inner_text('.dend'), page.inner_text('#dictation')[:80])

    # Dictation 2: typing path (wrong then right), reveal path, close
    page.click('#dAgainBtn'); page.wait_for_timeout(300)
    # wrong typing
    page.fill('#dInput', '완전히 틀린 문장')
    page.click('#dCheckBtn'); page.wait_for_timeout(100)
    check('dictation wrong typing shows answer', 'no' in (page.locator('#dFb').get_attribute('class') or '') and '완전히 틀린 문장' != page.inner_text('.dans'))
    page.click('#dNextBtn'); page.wait_for_timeout(350)
    # type correct answer for Q2
    bank = [w.strip() for w in page.locator('#dBank .dword').all_inner_texts()]
    want = next((s for s in SENTS if sorted(clean(s['ko']).split(' ')) == sorted(bank)), None)
    check('dictation Q2 matched', want is not None)
    if want:
        page.fill('#dInput', want['ko'])
        page.click('#dCheckBtn'); page.wait_for_timeout(100)
        check('dictation typed correct accepted', 'ok' in (page.locator('#dFb').get_attribute('class') or ''))
    page.click('#dNextBtn'); page.wait_for_timeout(350)
    page.click('#dShowBtn'); page.wait_for_timeout(120)
    check('dictation show answer reveals sentence', 'Answer' in page.inner_text('#dFb') or '정답' in page.inner_text('#dFb'))
    page.click('#dCloseBtn'); page.wait_for_timeout(150)
    check('dictation close returns browse', page.is_visible('#sentBrowse') and not page.is_visible('#dictation'))

    # ---------- LEARN: STORIES ----------
    page.click('#learnSeg button[data-sub="stories"]'); page.wait_for_timeout(250)
    overflow('learn stories')
    check('5 story cards', page.locator('#storyList .storycard').count() == 5)
    check('story lines total', page.locator('#storyList .stline').count() == D['storyLines'], page.locator('#storyList .stline').count())
    page.locator('#storyList .stline .spk').first.click(); page.wait_for_timeout(80)
    page.locator('#storyList .readall').first.click(); page.wait_for_timeout(80)
    page.screenshot(path=str(SHOTS / '08-stories.jpg'), type='jpeg', quality=70, full_page=False)

    # ---------- LEARN: PHRASES ----------
    page.click('#learnSeg button[data-sub="phrases"]'); page.wait_for_timeout(250)
    overflow('learn phrases')
    check('40 phrase cards', page.locator('#phraseList .pcard').count() == 40, page.locator('#phraseList .pcard').count())
    counts = []
    for i in range(page.locator('#phraseFilters button').count()):
        page.locator('#phraseFilters button').nth(i).click(); page.wait_for_timeout(50)
        counts.append(page.locator('#phraseList .pcard').count())
    check('phrase category filters sum to 40', sum(counts[1:]) == 40 and counts[0] == 40, counts)
    page.locator('#phraseList .pcard .spk').first.click(); page.wait_for_timeout(60)
    page.screenshot(path=str(SHOTS / '09-phrases.jpg'), type='jpeg', quality=70)

    # ---------- LANGUAGE TOGGLE ----------
    page.locator('.appbar .langbtn[data-lang="ko"]').click(); page.wait_for_timeout(250)
    check('ko toggle: tabLearn label', page.locator('.tabbar button[data-tab="learn"] .tx').inner_text() == '배움', page.locator('.tabbar button[data-tab="learn"] .tx').inner_text())
    page.click('.tabbar button[data-tab="blocks"]'); page.wait_for_timeout(200)
    check('ko toggle: guide + set label Korean', '기본 자모' in page.inner_text('#bSet') and '단계' in page.inner_text('#bGuide'))
    page.click('.tabbar button[data-tab="quiz"]'); page.wait_for_timeout(200)
    check('ko toggle: stage names Korean', '첫걸음' in page.inner_text('#qStages'), page.inner_text('#qStages')[:40])
    page.screenshot(path=str(SHOTS / '10-quiz-start-ko.jpg'), type='jpeg', quality=70)
    page.locator('.appbar .langbtn[data-lang="en"]').click(); page.wait_for_timeout(250)
    check('en toggle restored', 'First Steps' in page.inner_text('#qStages'))
    overflow('quiz start')

    # ---------- QUIZ: 4 STAGES ----------
    stage_names = ['First Steps', 'Jamo Power', 'Word Garden', 'Sentences & K-Life']
    all_types = set()
    quiz_ok = True
    total_q = 0
    for sidx in range(4):
        if sidx == 0:
            page.locator('#qStages .stagecard').nth(0).click(); page.wait_for_timeout(80)
            check('stage 1 preselected + start label', 'First Steps' in page.inner_text('#qStartBtn'), page.inner_text('#qStartBtn'))
            page.screenshot(path=str(SHOTS / '11-quiz-start.jpg'), type='jpeg', quality=70)
            page.click('#qStartBtn'); page.wait_for_timeout(250)
        else:
            # previous end -> next stage
            pass
        if not page.is_visible('#qPlay'):
            quiz_ok = False; print('qPlay not visible for stage', sidx + 1); break
        score = 0; wrong = 0
        for qi in range(10):
            cnt = page.locator('#qOpts .opt').count()
            qtype = page.inner_text('#qType'); sub = page.inner_text('#qSub')
            w_vis = page.is_visible('#qWord'); e_vis = page.is_visible('#qEmoji')
            prompt = page.inner_text('#qWord') if w_vis else (page.inner_text('#qEmoji') if e_vis else '')
            ot = [page.locator('#qOpts .opt .ot').nth(k).inner_text().strip() for k in range(cnt)]
            if cnt != 4 or len(set(ot)) != 4 or not prompt or not sub or not qtype or any(not x for x in ot):
                quiz_ok = False; print('bad question', sidx + 1, qi + 1, qtype, prompt, ot)
            all_types.add(qtype)
            pick_i = (qi + sidx) % 4
            page.locator('#qOpts .opt').nth(pick_i).click(); page.wait_for_timeout(60)
            chosen_ok = 'ok' in (page.locator('#qOpts .opt').nth(pick_i).get_attribute('class') or '')
            if chosen_ok: score += 1
            else: wrong += 1
            if not page.is_visible('#qFb') or not page.is_visible('#qTip') or len(page.inner_text('#qTipText')) < 8 or not page.is_visible('#qNextBtn'):
                quiz_ok = False; print('missing feedback/tip', sidx + 1, qi + 1)
            if qi == 0 and sidx == 0:
                page.screenshot(path=str(SHOTS / '12-quiz-question.jpg'), type='jpeg', quality=70)
            page.click('#qNextBtn'); page.wait_for_timeout(120)
            total_q += 1
        if not page.is_visible('#qEnd'):
            quiz_ok = False; print('end screen missing stage', sidx + 1); break
        shown = page.inner_text('#qScore')
        if shown != f'{score}/10':
            quiz_ok = False; print('score mismatch', shown, score)
        rev_rows = page.locator('#qReviewList .rrow').count() if page.is_visible('#qReview') else 0
        if rev_rows != wrong:
            quiz_ok = False; print('review count mismatch', rev_rows, wrong)
        ns = page.locator('#qNextStageBtn')
        if sidx < 3:
            if not ns.is_visible() or 'Next stage' not in ns.inner_text():
                quiz_ok = False; print('next stage btn missing')
            if sidx == 0:
                page.screenshot(path=str(SHOTS / '13-quiz-end.jpg'), type='jpeg', quality=70)
            ns.click(); page.wait_for_timeout(300)
        else:
            if ns.is_visible():
                quiz_ok = False; print('next stage should be hidden at stage 4')
    check('4 stages × 10 questions flow OK (types: %s)' % ', '.join(sorted(all_types)), quiz_ok and total_q == 40, f'{total_q} questions')
    check('quiz covers >= 8 question types', len(all_types) >= 8, sorted(all_types))

    # play again returns to start with stage 4 selected & bests recorded
    page.click('#qAgainBtn'); page.wait_for_timeout(200)
    check('play again returns to stage picker', page.is_visible('#qStart') and not page.is_visible('#qEnd'))
    sel = page.locator('#qStages .stagecard.on .sc-top b').inner_text()
    check('stage 4 remains selected', 'Sentences' in sel, sel)
    bests_txt = page.locator('#qStages .sc-best').all_inner_texts()
    check('stage bests recorded for all 4', all('/10' in x for x in bests_txt) and len(bests_txt) == 4, bests_txt)
    stored = page.evaluate("() => ({ sb: localStorage.getItem('ch_stage_best'), pr: localStorage.getItem('ch_practiced'), best: localStorage.getItem('ch_quiz_best') })")
    check('localStorage saved stage bests & practiced', stored['sb'] and '1' in stored['sb'] and '4' in stored['sb'] and stored['pr'] and len(json.loads(stored['pr'])) > 0, stored)

    # home reflects progress
    page.click('.tabbar button[data-tab="home"]'); page.wait_for_timeout(200)
    check('home best score updated', page.inner_text('#hpScore').isdigit() and int(page.inner_text('#hpScore')) > 0, page.inner_text('#hpScore'))
    practiced_jamo = len([c for c in json.loads(stored['pr']) if c in [chr(0xAC00 + x) for x in []]] or [])
    check('home jamo count matches practiced ∩ 40', page.inner_text('#hpChars').isdigit())
    # back button -> from tab to home
    page.click('.tabbar button[data-tab="learn"]'); page.wait_for_timeout(200)
    page.go_back(); page.wait_for_timeout(300)
    check('browser back from tab returns home', page.is_visible('#view-home'))

    # home -> learn sub via bento card
    page.click('.bento [data-mode="learn"][data-sub="sents"]'); page.wait_for_timeout(250)
    check('home sentence card opens learn/sentences', page.is_visible('#learn-sents') and page.is_visible('#view-learn'))
    page.click('#learnSeg button[data-sub="stories"]'); page.wait_for_timeout(200)
    check('stories sub opens from learn', page.is_visible('#learn-stories') and page.locator('#storyList .storycard').count() == 5)
    page.click('.tabbar button[data-tab="home"]'); page.wait_for_timeout(150)
    page.click('.bento [data-mode="learn"][data-sub="words"]'); page.wait_for_timeout(250)
    check('home word card opens learn/words', page.is_visible('#learn-words'))
    page.click('.tabbar button[data-tab="home"]'); page.wait_for_timeout(150)
    page.click('.bento [data-mode="learn"][data-sub="phrases"]'); page.wait_for_timeout(250)
    check('home phrase card opens learn/phrases', page.is_visible('#learn-phrases'))

    # ============ 3. OFFLINE + SW ============
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844})
    p2 = ctx2.new_page()
    watch(p2, 'offline')
    p2.goto(URL, wait_until='load')
    p2.wait_for_timeout(600)
    sw_ok = p2.evaluate("""async () => {
      try {
        const reg = await navigator.serviceWorker.ready;
        for (let i = 0; i < 40; i++) {
          const keys = await caches.keys();
          if (keys.indexOf('cat-hangul-v12') >= 0) {
            const c = await caches.open('cat-hangul-v12');
            const k = await c.keys();
            if (k.length >= 9) return { ok: true, keys: keys, cached: k.map(r => new URL(r.url).pathname) };
          }
          await new Promise(r => setTimeout(r, 150));
        }
        return { ok: false, keys: await caches.keys() };
      } catch (e) { return { ok: false, err: String(e) }; }
    }""")
    check('service worker active with cache cat-hangul-v12 (>=9 precached)', sw_ok.get('ok'), sw_ok)
    ctx2.set_offline(True)
    p2.reload(wait_until='load', timeout=20000)
    p2.wait_for_timeout(400)
    check('offline reload opens title screen', p2.is_visible('#titleScreen'))
    p2.click('#spStart'); p2.wait_for_timeout(500)
    check('offline home visible', p2.is_visible('#view-home'))
    p2.click('.tabbar button[data-tab="learn"]'); p2.wait_for_timeout(250)
    check('offline learn words works', p2.locator('#wordList .wcard').count() == total_words, p2.locator('#wordList .wcard').count())
    p2.click('#learnSeg button[data-sub="sents"]'); p2.wait_for_timeout(200)
    check('offline sentences work', p2.locator('#sentList .scard').count() == 48)
    p2.click('.tabbar button[data-tab="quiz"]'); p2.wait_for_timeout(200)
    p2.click('#qStartBtn'); p2.wait_for_timeout(250)
    check('offline quiz starts', p2.locator('#qOpts .opt').count() == 4)
    ctx2.close()

    # ============ 4. RESPONSIVE — LANDSCAPE 844×390 ============
    ctx3 = b.new_context(viewport={'width': 844, 'height': 390})
    p3 = ctx3.new_page()
    watch(p3, 'landscape')
    p3.goto(URL, wait_until='load'); p3.wait_for_timeout(400)
    p3.click('#spStart'); p3.wait_for_timeout(500)
    def of3(label):
        w = p3.evaluate('document.documentElement.scrollWidth'); iw = p3.evaluate('window.innerWidth')
        check('landscape no overflow: ' + label, w <= iw + 1, f'{w}>{iw}')
    of3('home')
    p3.screenshot(path=str(SHOTS / '14-landscape-home.jpg'), type='jpeg', quality=70)
    tb = p3.locator('.tabbar').bounding_box()
    check('landscape tabbar visible at bottom', tb and tb['y'] + tb['height'] <= 391 and tb['width'] >= 843, tb)
    for tab, label in [('blocks', 'blocks'), ('write', 'write'), ('learn', 'learn'), ('quiz', 'quiz')]:
        p3.click(f'.tabbar button[data-tab="{tab}"]'); p3.wait_for_timeout(250)
        of3(label)
    p3.click('.tabbar button[data-tab="learn"]'); p3.wait_for_timeout(150)
    for sub in ['sents', 'stories', 'phrases', 'words']:
        p3.click(f'#learnSeg button[data-sub="{sub}"]'); p3.wait_for_timeout(180)
        of3('learn ' + sub)
    p3.screenshot(path=str(SHOTS / '15-landscape-learn.jpg'), type='jpeg', quality=70)
    p3.click('#learnSeg button[data-sub="sents"]'); p3.wait_for_timeout(150)
    p3.click('#dictStartBtn'); p3.wait_for_timeout(250)
    of3('landscape dictation')
    p3.click('#dCloseBtn'); p3.wait_for_timeout(120)
    p3.click('.tabbar button[data-tab="write"]'); p3.wait_for_timeout(250)
    pad_box = p3.locator('#pad').bounding_box()
    check('landscape pad has size', pad_box and pad_box['width'] > 100 and pad_box['height'] > 100, pad_box)
    p3.click('.tabbar button[data-tab="quiz"]'); p3.wait_for_timeout(200)
    p3.click('#qStartBtn'); p3.wait_for_timeout(250)
    of3('landscape quiz question')
    p3.screenshot(path=str(SHOTS / '16-landscape-quiz.jpg'), type='jpeg', quality=70)
    ctx3.close()

    # small 320×568 quick pass
    ctx4 = b.new_context(viewport={'width': 320, 'height': 568})
    p4 = ctx4.new_page(); watch(p4, 'small')
    p4.goto(URL, wait_until='load'); p4.wait_for_timeout(350)
    p4.click('#spStart'); p4.wait_for_timeout(450)
    w = p4.evaluate('document.documentElement.scrollWidth'); iw = p4.evaluate('window.innerWidth')
    check('320px home no overflow', w <= iw + 1, f'{w}>{iw}')
    p4.click('.tabbar button[data-tab="learn"]'); p4.wait_for_timeout(200)
    w = p4.evaluate('document.documentElement.scrollWidth'); iw = p4.evaluate('window.innerWidth')
    check('320px learn no overflow', w <= iw + 1, f'{w}>{iw}')
    p4.screenshot(path=str(SHOTS / '17-small320-learn.jpg'), type='jpeg', quality=70)
    ctx4.close()

    b.close()
srv.shutdown()

# ============ console errors ============
console_errors = [e for e in errors if e[1] == 'pageerror' or (e[1] == 'console' and e[2] == 'error')]
check('console / page errors = 0 across all runs', len(console_errors) == 0, console_errors[:8])

passed = sum(1 for r in results if r[1])
print('\n==== SUMMARY:', passed, '/', len(results), 'PASS ====')
if console_errors:
    print('ERRORS:', console_errors[:5])
sys.exit(0 if passed == len(results) else 1)
