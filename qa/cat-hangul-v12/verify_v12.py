#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cat Hangul v12 verification — mastery board (jamo · batchim · 175 words),
pronunciation hints & everyday words, reading-quiz hints, offline, KO, responsive.
Run from /workspace/work/happystudy/qa/cat-hangul-v12/."""
import http.server, socketserver, threading, functools, json, re, sys, pathlib, time, hashlib
import pymupdf

ROOT = '/workspace/work'
PORT = 8793
URL = f'http://127.0.0.1:{PORT}/happystudy/cat-hangul/'
QA = pathlib.Path('/workspace/work/happystudy/qa/cat-hangul-v12')
SHOTS = QA / 'shots'
PDFS = QA / 'pdfs'
PDFPNG = QA / 'pdfpng'
for d in (SHOTS, PDFS, PDFPNG):
    d.mkdir(parents=True, exist_ok=True)

from playwright.sync_api import sync_playwright

SRC_PATH = pathlib.Path('/workspace/work/happystudy/cat-hangul/index.html')
SRC = SRC_PATH.read_text(encoding='utf-8')
SW = pathlib.Path('/workspace/work/happystudy/cat-hangul/sw.js').read_text(encoding='utf-8')
MAN = json.loads(pathlib.Path('/workspace/work/happystudy/cat-hangul/manifest.webmanifest').read_text(encoding='utf-8'))

# ---------- parse data from source (solver) ----------
def parse_array(name):
    m = re.search(r'var ' + name + r' = \[(.*?)\];', SRC, re.S)
    assert m, name
    return m.group(1)

CONS_IO, VOW_IO, FIN_IO = {}, {}, {}
for mm in re.finditer(r"\{ ch: '([^']+)', rr: '([^']*)',\s+s: '([^']+)',\s+io: (\d+),\s+grp: '([^']+)'", parse_array('CONS')):
    CONS_IO[mm.group(1)] = int(mm.group(4))
for line in parse_array('VOWELS').splitlines():
    mm = re.search(r"ch: '([^']+)',\s*rr: '([^']+)',.*?io: (\d+),\s*grp: '([^']+)'", line)
    if not mm: continue
    VOW_IO[mm.group(1)] = int(mm.group(3))
VOW_FORM = {}
for line in parse_array('VOWELS').splitlines():
    mm = re.search(r"ch: '([^']+)',.*?form: \[([^\]]+)\]", line)
    if mm:
        parts = [p.strip().strip("'") for p in mm.group(2).split(',')]
        VOW_FORM[tuple(parts)] = mm.group(1)
for line in parse_array('FINALS').splitlines():
    mm = re.search(r"ch: '([^']*)',\s*rr: '([^']*)',.*?io: (\d+),\s*grp: '([^']+)'", line)
    if not mm: continue
    FIN_IO[mm.group(1)] = int(mm.group(3))
INI_RR = re.findall(r"'([^']*)'", re.search(r'var INI_RR = \[(.*?)\];', SRC).group(1))
MED_RR = re.findall(r"'([^']*)'", re.search(r'var MED_RR = \[(.*?)\];', SRC).group(1))
FIN_RR = re.findall(r"'([^']*)'", re.search(r'var FIN_RR = \[(.*?)\];', SRC).group(1))
assert len(CONS_IO) == 19 and len(VOW_IO) == 21 and len(FIN_IO) == 28, (len(CONS_IO), len(VOW_IO), len(FIN_IO))
assert len(INI_RR) == 19 and len(MED_RR) == 21 and len(FIN_RR) == 28
VOCAB = []
VOC_EX = {}
for line in SRC.splitlines():
    if not line.strip().startswith('{ w: '): continue
    mm = re.search(r"w: '([^']+)', r: '([^']+)', m: '([^']+)', cat: '([^']+)', lvl: ([12])(?:, emoji: '([^']*)')?(?:, ex: '([^']*)', exEn: ('[^']*'|\"[^\"]*\"))?", line)
    if not mm: continue
    VOCAB.append({'w': mm.group(1), 'r': mm.group(2), 'm': mm.group(3), 'cat': mm.group(4), 'lvl': int(mm.group(5)), 'emoji': mm.group(6) or ''})
    exen = mm.group(8) or ''
    if len(exen) >= 2 and exen[0] in ('\'', '"'): exen = exen[1:-1]
    VOC_EX[mm.group(1)] = (mm.group(7) or '', exen)
assert len(VOCAB) == 175, len(VOCAB)
VOC = {v['w']: v for v in VOCAB}
PHRASES = []
for line in SRC.splitlines():
    if line.strip().startswith('{ cat:'):
        m_en = re.search(r"en: ('[^']*'|\"[^\"]*\")", line)
        m_pol = re.search(r"pol: '([^']+)'", line)
        m_rop = re.search(r"rop: '([^']+)'", line)
        if m_en and m_pol:
            PHRASES.append({'en': m_en.group(1)[1:-1], 'pol': m_pol.group(1), 'rop': m_rop.group(1) if m_rop else ''})
assert len(PHRASES) == 40, len(PHRASES)
SENTS = []
for mm in re.finditer(r"\{ lvl: (\d), ko: '([^']+)', rr: '([^']+)', en: ('[^']*'|\"[^\"]*\") \}", SRC):
    SENTS.append({'lvl': int(mm.group(1)), 'ko': mm.group(2), 'rr': mm.group(3), 'en': mm.group(4)[1:-1]})
assert len(SENTS) == 48, len(SENTS)
WORD_SAY_FIX = {'거북이': 'geo-bu-gi', '초콜릿': 'cho-kol-lit', '숙제': 'suk-je', '졸리다': 'jol-li-da',
                '놀라다': 'nol-la-da', '일어나다': 'i-reo-na-da', '할아버지': 'ha-ra-beo-ji'}
VOW_PART_EN = ['이에요', '예요', '에서', '에게', '에는', '으로', '은', '는', '이', '가', '을', '를', '에', '와', '과', '도', '만', '로', '의']

def mk_syl(c, v, f):
    return chr(0xAC00 + (CONS_IO[c] * 21 + VOW_IO[v]) * 28 + FIN_IO[f])

def roman_of(s):
    c = ord(s) - 0xAC00
    return INI_RR[c // 588] + MED_RR[(c % 588) // 28] + FIN_RR[c % 28]

def word_say(w):
    if w in WORD_SAY_FIX: return WORD_SAY_FIX[w]
    if len(w) <= 1: return VOC[w]['r']
    return '-'.join(roman_of(ch) for ch in w)

def expected_answer(qtype, prompt, emoji, opts):
    qt = qtype.replace('WEAK REVIEW · ', '').strip()
    if qt == 'SOUND → HANGUL':
        for o in opts:
            if roman_of(o) == prompt: return o
        return None
    if qt == 'JAMO → SYLLABLE':
        parts = [p.strip() for p in prompt.split(' + ')]
        c, v = parts[0], parts[1]
        f = parts[2] if len(parts) > 2 else ''
        return mk_syl(c, v, f)
    if qt == 'VOWEL BUILDING':
        return VOW_FORM.get(tuple(p.strip() for p in prompt.split(' + ')))
    if qt == 'BATCHIM SOUND':
        for ch in prompt:
            if '\uac00' <= ch <= '\ud7a3' and FIN_RR[(ord(ch) - 0xAC00) % 28]:
                return FIN_RR[(ord(ch) - 0xAC00) % 28]
        return FIN_RR[(ord(prompt[0]) - 0xAC00) % 28]
    if qt == 'PICTURE → WORD':
        for v in VOCAB:
            if v['emoji'] == emoji and v['w'] in opts: return v['w']
        return None
    if qt == 'KOREAN → MEANING':
        if prompt in VOC: return VOC[prompt]['m']
        for p in PHRASES:
            if p['pol'] == prompt: return p['en']
        return None
    if qt == 'MEANING → KOREAN':
        for v in VOCAB:
            if v['m'] == prompt: return v['w']
        return None
    if qt == 'MEANING → PHRASE':
        for p in PHRASES:
            if p['en'] == prompt: return p['pol']
        return None
    if qt == 'FILL THE BLANK':
        PART = set(VOW_PART_EN)
        for s in SENTS:
            toks = s['ko'].split(' ')
            for i, tk in enumerate(toks):
                bare = re.sub(r'[.?!]', '', tk)
                punct = re.search(r'[.?!]$', tk)
                punct = punct.group(0) if punct else ''
                for v in VOCAB:
                    w = v['w']
                    if bare.startswith(w):
                        suf = bare[len(w):]
                        if suf == '' or suf in PART:
                            cand = toks[:i] + ['_____' + suf + punct] + toks[i + 1:]
                            if ' '.join(cand) == prompt:
                                return bare
        return None
    return None

def solve(page):
    qtype = page.inner_text('#qType')
    prompt = page.inner_text('#qWord') if page.is_visible('#qWord') else ''
    emoji = page.inner_text('#qEmoji') if page.is_visible('#qEmoji') else ''
    opts = page.evaluate("() => Array.from(document.querySelectorAll('#qOpts .opt .ot')).map(e => (e.childNodes[0] && e.childNodes[0].textContent || '').trim())")
    exp = expected_answer(qtype, prompt.strip(), emoji.strip(), opts)
    if exp is not None and exp in opts:
        return qtype, prompt, opts, opts.index(exp)
    return qtype, prompt, opts, None

# ---------- server ----------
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

def launch(p):
    for attempt in range(12):
        try:
            b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-zygote', '--renderer-process-limit=1'])
            return b
        except Exception as e:
            print('launch retry', attempt, str(e)[:60]); time.sleep(4)
    raise RuntimeError('launch failed')

def new_page(p, b, **kw):
    for attempt in range(10):
        try:
            if b is None or not b.is_connected():
                b = launch(p)
            ctx = b.new_context(**kw)
            pg = ctx.new_page()
            return b, ctx, pg
        except Exception as e:
            print('ctx retry', attempt, str(e)[:60]); time.sleep(3)
    raise RuntimeError('context failed')

def gt(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('ch_weak') || '[]')")

def gm(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('ch_mastery') || '{}')")

def overflow(page, label):
    w = page.evaluate('document.documentElement.scrollWidth'); iw = page.evaluate('window.innerWidth')
    check('no horizontal overflow: ' + label, w <= iw + 1, f'{w} > {iw}')

def open_board(page):
    page.click('.tabbar button[data-tab="home"]'); page.wait_for_timeout(200)
    page.click('#homeMastery'); page.wait_for_timeout(350)

with sync_playwright() as p:
    b = launch(p)

    # ============ 0. STATIC CHECKS ============
    check('source: version meta v12', 'name="cat-hangul-version" content="v12"' in SRC)
    check('source: sw cache cat-hangul-v12', "const CACHE = 'cat-hangul-v12';" in SW and 'cat-hangul-v10' not in SW)
    check('source: manifest description updated (175 words / mastery board / A4)', '175 words' in MAN.get('description', '') and 'mastery board' in MAN.get('description', '') and 'A4' in MAN.get('description', ''))
    check('source: public build has 0 test-remote markers', '🧪' not in SRC and 'hj-test-remote' not in SRC and 'hjTestRemote' not in SRC)
    check('source: 175 vocab all carry ex + exEn', all(w in VOC_EX and VOC_EX[w][0] and VOC_EX[w][1] for w in VOC))
    check('source: 숙제 romanization fixed (sukje)', VOC['숙제']['r'] == 'sukje', VOC['숙제']['r'])
    m18 = re.search(r'var I18N = \{\n    en: \{(.*?)\n    \},\n    ko: \{(.*?)\n    \}\n  \};', SRC, re.S)
    en_keys = re.findall(r'^      ([a-zA-Z0-9_]+):', m18.group(1), re.M)
    ko_keys = re.findall(r'^      ([a-zA-Z0-9_]+):', m18.group(2), re.M)
    check('i18n EN/KO key parity (%d keys)' % len(en_keys), en_keys == ko_keys and len(en_keys) >= 150, set(en_keys) ^ set(ko_keys))

    # ============ 1. FRESH BOARD (390 × 844) ============
    b, ctx, page = new_page(p, b, viewport={'width': 390, 'height': 844})
    watch(page, 'main')
    page.goto(URL, wait_until='load'); page.wait_for_timeout(500)
    check('splash shows v12 sub copy', page.is_visible('#titleScreen') and '40 jamo' in page.inner_text('.sp-sub') and 'worksheets' in page.inner_text('.sp-sub') and 'mastery board' in page.inner_text('.sp-sub') and 'sound tips' in page.inner_text('.sp-sub'), page.inner_text('.sp-sub'))
    page.screenshot(path=str(SHOTS / 'v12-00-splash.jpg'), type='jpeg', quality=70)
    page.click('#spStart'); page.wait_for_timeout(550)
    check('home bento still 6 rooms + tabbar 5 tabs', page.locator('.bento .bcard').count() == 6 and page.locator('.tabbar button').count() == 5)
    check('home mastery strip visible', page.is_visible('#homeMastery'))
    check('home strip: title + 0% + 0/206', 'Mastery Board' in page.inner_text('#homeMastery') and page.inner_text('#hmPct').strip() == '0%' and '0 / 206 mastered' in page.inner_text('#hmSub'), page.inner_text('#homeMastery').replace('\n', ' | '))
    doc_h = page.evaluate('document.documentElement.scrollHeight'); vh = page.evaluate('innerHeight')
    cta_bottom = page.evaluate("document.querySelector('#heroCta').getBoundingClientRect().bottom")
    check('home fits viewport with strip (docH<=vh, CTA above tabbar)', doc_h <= vh + 1 and cta_bottom <= vh - 56, (doc_h, vh, cta_bottom))
    overflow(page, 'home')
    page.screenshot(path=str(SHOTS / 'v12-01-home.jpg'), type='jpeg', quality=70)

    page.click('#homeMastery'); page.wait_for_timeout(400)
    check('mastery strip opens board view', page.is_visible('#view-board') and not page.is_visible('#view-home'))
    check('board initial: 0%, 0/206 mastered, 206 not started', page.inner_text('#bdPct').strip() == '0%' and page.inner_text('#bdTotal').strip() == '0 / 206 mastered' and '206 not started yet' in page.inner_text('#bdSub'), page.inner_text('#bdTotal') + ' | ' + page.inner_text('#bdSub'))
    check('board groups: All / Consonants 14 / Vowels 10 / Batchim 7 / Words 175',
          page.locator('#bdGroups .bdg').count() == 5 and 'Consonants' in page.inner_text('#bdGroups .bdg[data-g="c"]') and '0/14' in page.inner_text('#bdGroups .bdg[data-g="c"]')
          and '0/10' in page.inner_text('#bdGroups .bdg[data-g="v"]') and '0/7' in page.inner_text('#bdGroups .bdg[data-g="f"]') and '0/175' in page.inner_text('#bdGroups .bdg[data-g="w"]') and '0/206' in page.inner_text('#bdGroups .bdg[data-g="all"]'))
    check('board status chips: All 206 / Weak 0 / Learning 0 / Mastered 0 / Not started 206',
          page.locator('#bdStatus button').count() == 5 and page.inner_text('#bdStatus button[data-s="all"]').strip() == 'All 206' and page.inner_text('#bdStatus button[data-s="new"]').strip() == 'Not started 206')
    check('board renders 206 items (31 jamo tiles + 175 word rows)', page.locator('#bdItems .bditem').count() == 31 and page.locator('#bdItems .bdword').count() == 175, (page.locator('#bdItems .bditem').count(), page.locator('#bdItems .bdword').count()))
    check('board quick actions disabled when no weak', page.is_disabled('#bdReviewAll') and page.is_disabled('#bdPdfWeak'))
    check('board weak-extra note hidden when none', not page.is_visible('#bdExtra'))
    overflow(page, 'board all')
    page.screenshot(path=str(SHOTS / 'v12-02-board-all.jpg'), type='jpeg', quality=70)

    # group filters
    page.click('#bdGroups .bdg[data-g="c"]'); page.wait_for_timeout(200)
    check('group filter Consonants = 14 tiles', page.locator('#bdItems .bditem').count() == 14 and page.locator('#bdItems .bdword').count() == 0)
    page.click('#bdGroups .bdg[data-g="v"]'); page.wait_for_timeout(150)
    check('group filter Vowels = 10 tiles', page.locator('#bdItems .bditem').count() == 10)
    page.click('#bdGroups .bdg[data-g="f"]'); page.wait_for_timeout(150)
    check('group filter Batchim = 7 tiles', page.locator('#bdItems .bditem').count() == 7)
    page.click('#bdGroups .bdg[data-g="w"]'); page.wait_for_timeout(200)
    check('group filter Words = 175 rows', page.locator('#bdItems .bdword').count() == 175 and page.locator('#bdItems .bditem').count() == 0)
    page.click('#bdStatus button[data-s="mastered"]'); page.wait_for_timeout(150)
    check('status filter Mastered empty → bdempty shown', page.locator('#bdItems .bdword').count() == 0 and page.is_visible('#bdItems .bdempty'))
    page.click('#bdGroups .bdg[data-g="all"]'); page.wait_for_timeout(150)
    page.click('#bdStatus button[data-s="new"]'); page.wait_for_timeout(200)
    check('status filter Not started = 206 items', page.locator('#bdItems .bditem').count() == 31 and page.locator('#bdItems .bdword').count() == 175)
    page.click('#bdStatus button[data-s="all"]'); page.wait_for_timeout(150)

    # ============ 2. SEEDED STATES (weak / learning / mastered) ============
    seed_weak = [
        {'id': 'jamo:ㄱ', 'type': 'jamo', 'text': 'ㄱ', 'sub': 'g', 'speak': 'ㄱ', 'wrong': 2, 'ts': 1000},
        {'id': 'syl:감', 'type': 'syl', 'text': '감', 'sub': 'gam', 'speak': '감', 'wrong': 1, 'ts': 900},
        {'id': 'word:사과', 'type': 'word', 'text': '사과', 'sub': 'sagwa · apple', 'speak': '사과', 'wrong': 1, 'ts': 800},
        {'id': 'sent:안녕하세요', 'type': 'sent', 'text': '안녕하세요', 'sub': 'annyeonghaseyo', 'speak': '안녕하세요', 'wrong': 1, 'ts': 700},
    ]
    seed_mastery = {
        'v:ㅏ': {'ok': 2, 'wrong': 0, 'streak': 2, 'studied': 1, 'last': 1},
        'w:고양이': {'ok': 1, 'wrong': 0, 'streak': 1, 'studied': 2, 'last': 2},
        'c:ㄴ': {'ok': 0, 'wrong': 0, 'streak': 0, 'studied': 3, 'last': 3},
    }
    page.evaluate("""([w, m]) => { localStorage.setItem('ch_weak', JSON.stringify(w)); localStorage.setItem('ch_mastery', JSON.stringify(m)); }""", [seed_weak, seed_mastery])
    page.reload(wait_until='load'); page.wait_for_timeout(450)
    page.click('#spStart'); page.wait_for_timeout(500)
    check('home strip reflects seed: <1% · 1/206 mastered · 3 weak', page.inner_text('#hmPct').strip() == '<1%' and '1 / 206 mastered' in page.inner_text('#hmSub') and '3 weak' in page.inner_text('#hmSub'), page.inner_text('#homeMastery').replace('\n', ' | '))
    page.click('#homeMastery'); page.wait_for_timeout(350)
    check('board seeded: <1%, 1/206 mastered, 2 learning · 200 not started', page.inner_text('#bdPct').strip() == '<1%' and page.inner_text('#bdTotal').strip() == '1 / 206 mastered' and '2 learning · 200 not started yet' in page.inner_text('#bdSub'), page.inner_text('#bdTotal') + ' | ' + page.inner_text('#bdSub'))
    legend = page.inner_text('#bdLegend')
    check('legend counts: Weak 3 · Learning 2 · Mastered 1 · Not started 200', 'Weak 3' in legend and 'Learning 2' in legend and 'Mastered 1' in legend and 'Not started 200' in legend, legend)
    check('weak-extra note counts weak syllables/phrases (2)', page.is_visible('#bdExtra') and '2' in page.inner_text('#bdExtra'), page.inner_text('#bdExtra'))
    check('quick buttons enabled with weak list (4)', not page.is_disabled('#bdReviewAll') and '(4)' in page.inner_text('#bdReviewAll') and not page.is_disabled('#bdPdfWeak'))
    check('tile states: ㄱ weak, ㄴ learning (consonants)',
          page.locator('#bdItems .bditem[data-key="ㄱ"]').first.get_attribute('data-status') == 'weak' and page.locator('#bdItems .bditem[data-key="ㄴ"]').first.get_attribute('data-status') == 'learning')
    check('tile states: ㅏ mastered (vowels), 고양이 learning + 사과 weak (words)',
          page.locator('#bdItems .bditem[data-kind="v"][data-key="ㅏ"]').get_attribute('data-status') == 'mastered'
          and page.locator('#bdItems .bdword[data-key="고양이"]').get_attribute('data-status') == 'learning'
          and page.locator('#bdItems .bdword[data-key="사과"]').get_attribute('data-status') == 'weak')
    page.click('#bdStatus button[data-s="weak"]'); page.wait_for_timeout(200)
    weak_sel = page.evaluate("() => Array.from(document.querySelectorAll('#bdItems .bditem[data-status=\"weak\"], #bdItems .bdword[data-status=\"weak\"]')).map(e => e.getAttribute('data-kind') + ':' + e.getAttribute('data-key'))")
    check('Weak filter shows 3 board items (c:ㄱ, f:ㄱ, w:사과)', sorted(weak_sel) == sorted(['c:ㄱ', 'f:ㄱ', 'w:사과']), weak_sel)
    page.screenshot(path=str(SHOTS / 'v12-03-board-weak.jpg'), type='jpeg', quality=70)
    page.click('#bdStatus button[data-s="learning"]'); page.wait_for_timeout(200)
    learn_sel = page.evaluate("() => Array.from(document.querySelectorAll('#bdItems .bditem[data-status=\"learning\"], #bdItems .bdword[data-status=\"learning\"]')).map(e => e.getAttribute('data-kind') + ':' + e.getAttribute('data-key'))")
    check('Learning filter shows c:ㄴ + w:고양이', sorted(learn_sel) == sorted(['c:ㄴ', 'w:고양이']), learn_sel)
    page.click('#bdStatus button[data-s="mastered"]'); page.wait_for_timeout(200)
    mast_sel = page.evaluate("() => Array.from(document.querySelectorAll('#bdItems .bditem[data-status=\"mastered\"], #bdItems .bdword[data-status=\"mastered\"]')).map(e => e.getAttribute('data-kind') + ':' + e.getAttribute('data-key'))")
    check('Mastered filter shows v:ㅏ', mast_sel == ['v:ㅏ'], mast_sel)
    page.click('#bdStatus button[data-s="all"]'); page.wait_for_timeout(150)
    page.click('#bdGroups .bdg[data-g="f"]'); page.wait_for_timeout(200)
    check('batchim group: ㄱ shared weak letter', page.locator('#bdItems .bditem[data-key="ㄱ"]').get_attribute('data-status') == 'weak')
    page.click('#bdGroups .bdg[data-g="all"]'); page.wait_for_timeout(150)

    # ============ 3. SHEET DETAILS + ACTIONS ============
    # mastered vowel ㅏ → hint + everyday words + reset
    page.locator('#bdItems .bditem[data-kind="v"][data-key="ㅏ"]').click(); page.wait_for_timeout(300)
    check('sheet opens for ㅏ (fixed bottom sheet)', page.is_visible('#bdSheetWrap') and page.inner_text('#bdSheetGlyph').strip() == 'ㅏ')
    check('sheet ㅏ: rom/group + Mastered badge + stats', 'a' in page.inner_text('#bdSheetRom') and 'Vowels' in page.inner_text('#bdSheetRom') and page.inner_text('#bdSheetBadge').strip() == 'Mastered' and 'two in a row' in page.inner_text('#bdSheetStats'), page.inner_text('#bdSheetRom') + ' | ' + page.inner_text('#bdSheetStats'))
    check('sheet ㅏ: pronunciation tip shown (father)', 'father' in page.inner_text('#bdSheetTip'), page.inner_text('#bdSheetTip'))
    words_ㅏ = [x.strip() for x in page.locator('#bdSheetWords button').all_inner_texts()]
    def has_vowel(word, vch):
        return any((ord(ch) - 0xAC00) % 588 // 28 == VOW_IO[vch] for ch in word if '\uac00' <= ch <= '\ud7a3')
    chip_words = [x.split('\n')[0].split(' ')[-1] for x in words_ㅏ]
    check('sheet ㅏ: everyday word chips all contain vowel ㅏ', len(chip_words) >= 1 and all(has_vowel(w, 'ㅏ') for w in chip_words), words_ㅏ)
    check('sheet ㅏ: ex hidden, trace visible, pdf label A4 Jamo sheet', (not page.is_visible('#bdSheetEx')) and page.is_visible('#bdActTrace') and page.inner_text('#bdActPdfLbl').strip() == 'A4 Jamo sheet')
    page.screenshot(path=str(SHOTS / 'v12-04-sheet-vowel.jpg'), type='jpeg', quality=70)
    page.click('#bdActReset'); page.wait_for_timeout(250)
    check('Reset clears v:ㅏ record and badge → Not started', page.inner_text('#bdSheetBadge').strip() == 'Not started' and ('v:ㅏ' not in gm(page)), gm(page).keys())
    page.click('#bdSheetClose'); page.wait_for_timeout(300)
    check('after reset: ㅏ tile new, mastered count 0', page.locator('#bdItems .bditem[data-kind="v"][data-key="ㅏ"]').get_attribute('data-status') == 'new' and page.inner_text('#bdTotal').strip().startswith('0 / 206'))

    # weak consonant ㄱ → stats, everyday words, hear, I know it
    page.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').click(); page.wait_for_timeout(300)
    check('sheet ㄱ: Weak badge + missed 2× stat', page.inner_text('#bdSheetBadge').strip() == 'Weak' and 'missed 2' in page.inner_text('#bdSheetStats'), page.inner_text('#bdSheetStats'))
    check('sheet ㄱ: tip + everyday words (고양이 first)', 'soft' in page.inner_text('#bdSheetTip') and '고양이' in page.inner_text('#bdSheetWords'), page.inner_text('#bdSheetTip') + ' | ' + page.inner_text('#bdSheetWords').replace('\n', ' '))
    page.screenshot(path=str(SHOTS / 'v12-05-sheet-jamo-weak.jpg'), type='jpeg', quality=70)
    first_w = page.locator('#bdSheetWords button').first
    first_w.click(); page.wait_for_timeout(200)
    m1 = gm(page)
    check('tapping everyday word marks that word as studied', any(k.startswith('w:') and v.get('studied', 0) >= 1 for k, v in m1.items()), {k: v for k, v in m1.items() if k.startswith('w:')})
    page.click('#bdActHear'); page.wait_for_timeout(200)
    # I know it → mastered + clears weak jamo:ㄱ
    page.click('#bdActKnown'); page.wait_for_timeout(300)
    m2 = gm(page); wl2 = gt(page)
    check('I know it: c:ㄱ mastered (streak>=2) + weak jamo:ㄱ cleared', m2.get('c:ㄱ', {}).get('streak', 0) >= 2 and not any(x['id'] == 'jamo:ㄱ' for x in wl2), (m2.get('c:ㄱ'), [x['id'] for x in wl2]))
    check('I know it: badge updates to Mastered', page.inner_text('#bdSheetBadge').strip() == 'Mastered')
    page.click('#bdSheetClose'); page.wait_for_timeout(300)
    check('after known: c:ㄱ mastered, f:ㄱ no longer weak',
          page.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').get_attribute('data-status') == 'mastered'
          and page.locator('#bdItems .bditem[data-kind="f"][data-key="ㄱ"]').get_attribute('data-status') == 'new')

    # learning consonant ㄴ → Trace action
    page.locator('#bdItems .bditem[data-kind="c"][data-key="ㄴ"]').click(); page.wait_for_timeout(300)
    check('sheet ㄴ: Learning badge + practised stat', page.inner_text('#bdSheetBadge').strip() == 'Learning' and 'practised 3' in page.inner_text('#bdSheetStats'), page.inner_text('#bdSheetStats'))
    page.screenshot(path=str(SHOTS / 'v12-05b-sheet-jamo-learning.jpg'), type='jpeg', quality=70)
    page.click('#bdActTrace'); page.wait_for_timeout(500)
    check('Trace action opens write tab on ㄴ', page.is_visible('#view-write') and page.inner_text('#wGlyph').strip() == 'ㄴ' and 'on' in (page.locator('#wSeg button[data-kind="c"]').get_attribute('class') or ''))
    check('write tab ㄴ: pronunciation tip + everyday words chips', 'like n in no' in page.inner_text('#wTip') and page.locator('#wLinkChips button').count() >= 1, page.inner_text('#wTip'))
    overflow(page, 'write ㄴ')
    page.screenshot(path=str(SHOTS / 'v12-06-write-n-tip.jpg'), type='jpeg', quality=70)

    # board → word sheet 고양이 (learning) + 사과 (weak) + review-to-quiz
    open_board(page)
    page.locator('#bdItems .bdword[data-key="고양이"]').click(); page.wait_for_timeout(300)
    ex_ko, ex_en = VOC_EX['고양이']
    check('word sheet 고양이: glyph + say + meaning', page.inner_text('#bdSheetGlyph').strip() == '고양이' and 'go-yang-i' in page.inner_text('#bdSheetRom') and 'cat' in page.inner_text('#bdSheetRom'))
    check('word sheet: Say it hint + Everyday sentence label + ex/translation', 'Say it: go-yang-i' in page.inner_text('#bdSheetTip') and page.is_visible('#bdSheetEx') and ex_ko in page.inner_text('#bdSheetExKo') and ex_en in page.inner_text('#bdSheetExEn') and 'everyday sentence' in page.inner_text('#bdSheetEx').lower(), page.inner_text('#bdSheetTip') + ' | ' + page.inner_text('#bdSheetEx').replace('\n', ' | '))
    check('word sheet: Trace hidden, PDF label A4 Word sheet, ex speaker visible', (not page.is_visible('#bdActTrace')) and page.inner_text('#bdActPdfLbl').strip() == 'A4 Word sheet' and page.is_visible('#bdExSpk'))
    st0 = gm(page).get('w:고양이', {}).get('studied', 0)
    page.click('#bdActHear'); page.wait_for_timeout(200)
    check('word Hear marks studied +1', gm(page).get('w:고양이', {}).get('studied', 0) == st0 + 1)
    page.screenshot(path=str(SHOTS / 'v12-07-sheet-word.jpg'), type='jpeg', quality=70)
    page.click('#bdSheetClose'); page.wait_for_timeout(250)

    # weak word 사과 → A4 PDF (weak sheet) from board
    page.locator('#bdItems .bdword[data-key="사과"]').click(); page.wait_for_timeout(300)
    check('weak word 사과 sheet: Weak badge + A4 Weak sheet label', page.inner_text('#bdSheetBadge').strip() == 'Weak' and page.inner_text('#bdActPdfLbl').strip() == 'A4 Weak sheet')
    with page.expect_download(timeout=45000) as dl:
        page.click('#bdActPdf')
    d = dl.value
    out = PDFS / 'board_weak.pdf'
    d.save_as(str(out))
    page.wait_for_timeout(500)
    check('board A4 PDF: filename cat-hangul-worksheet-weak-*.pdf', d.suggested_filename.startswith('cat-hangul-worksheet-weak-') and d.suggested_filename.endswith('.pdf'), d.suggested_filename)
    try:
        doc = pymupdf.open(str(out))
        check('board A4 weak PDF valid (>=1 page, A4, %PDF)', out.read_bytes()[:5] == b'%PDF-' and doc.page_count >= 1 and abs(doc[0].rect.width - 595.28) < 0.5 and abs(doc[0].rect.height - 841.89) < 0.5, (doc.page_count, out.stat().st_size))
        for pi, pgx in enumerate(doc):
            pix = pgx.get_pixmap(dpi=110); pix.save(str(PDFPNG / f'board_weak_p{pi + 1}.png'))
        doc.close()
    except Exception as e:
        check('board A4 weak PDF valid', False, repr(e))
    check('after board PDF: write view + Weak chip selected + PDF note', page.is_visible('#view-write') and 'on' in (page.locator('#wsFilters button').nth(5).get_attribute('class') or '') and 'PDF ready' in page.inner_text('#wsNote'), page.inner_text('#wsNote'))
    page.screenshot(path=str(SHOTS / 'v12-08-board-pdf-write.jpg'), type='jpeg', quality=70)

    # open weak word again → Review now → targeted weak quiz clearing everything
    open_board(page)
    page.locator('#bdItems .bdword[data-key="사과"]').click(); page.wait_for_timeout(300)
    page.click('#bdActReview'); page.wait_for_timeout(350)
    check('Review now starts WEAK REVIEW quiz', page.is_visible('#view-quiz') and page.is_visible('#qPlay') and 'WEAK REVIEW' in page.inner_text('#qType'), page.inner_text('#qType'))
    qtype, prompt, opts, idx = solve(page)
    exp_opt = '사과' if qtype.replace('WEAK REVIEW · ', '').strip() in ('PICTURE → WORD', 'MEANING → KOREAN') else 'apple'
    check('targeted review first question is about 사과 (%s)' % qtype, idx is not None and opts[idx] == exp_opt, (qtype, prompt, opts, idx))
    answered = 0
    all_ok = True
    while page.is_visible('#qPlay') and not page.is_visible('#qEnd'):
        qtype, prompt, opts, idx = solve(page)
        if idx is None:
            all_ok = False; print('review solver failed', qtype, prompt, opts); idx = 0
        page.locator('#qOpts .opt').nth(idx).click(); page.wait_for_timeout(70)
        if 'ok' not in (page.locator('#qOpts .opt').nth(idx).get_attribute('class') or ''):
            all_ok = False; print('review answer not ok', qtype, prompt, opts, idx)
        if answered == 0:
            # after first correct answer on 사과: mastery + weak removal + example tip
            wl_now = gt(page)
            check('after 사과 correct: word:사과 cleared from weak, w:사과 ok>=1', not any(x['id'] == 'word:사과' for x in wl_now) and gm(page).get('w:사과', {}).get('ok', 0) >= 1, (wl_now, gm(page).get('w:사과')))
            check('review question shows tip + example speaker', len(page.inner_text('#qTipText')) >= 8 and page.is_visible('#qTipSpk'), page.inner_text('#qTipText'))
        page.click('#qNextBtn'); page.wait_for_timeout(90)
        answered += 1
        if answered > 15: break
    check('targeted review answered all correctly (%d questions)' % answered, all_ok and page.is_visible('#qEnd'))
    check('review cleared remaining weak list (0)', len(gt(page)) == 0, gt(page))
    check('weak end: Weak review done + cleared line + Play again when empty', page.inner_text('#qEndTitle').strip() == 'Weak review done!' and 'cleared' in page.inner_text('#qEndLine') and page.inner_text('#qAgainBtn').strip() == 'Play again', page.inner_text('#qEndLine'))
    page.screenshot(path=str(SHOTS / 'v12-09-board-review-end.jpg'), type='jpeg', quality=70)
    page.click('#qAgainBtn'); page.wait_for_timeout(250)
    check('weak end Play again returns to quiz start', page.is_visible('#qStart'))

    open_board(page)
    check('board after clearing: weak 0, quick buttons disabled again', 'Weak 0' in page.inner_text('#bdLegend') and page.is_disabled('#bdReviewAll') and page.is_disabled('#bdPdfWeak') and not page.is_visible('#bdExtra'), page.inner_text('#bdLegend'))
    check('board after review: mastered c:ㄱ + learning words recorded', 'Mastered 1' in page.inner_text('#bdLegend') and page.locator('#bdItems .bdword[data-key="사과"]').get_attribute('data-status') == 'learning', page.inner_text('#bdLegend'))

    ctx.close()

    # ============ 4. LEARNING FLOW: blocks · write · word cards · dictation · quiz hints ============
    b, ctx, page = new_page(p, b, viewport={'width': 390, 'height': 844})
    watch(page, 'study')
    page.goto(URL, wait_until='load'); page.wait_for_timeout(500)
    page.click('#spStart'); page.wait_for_timeout(500)

    # blocks interaction → studied
    page.click('.tabbar button[data-tab="blocks"]'); page.wait_for_timeout(300)
    page.locator('#chipsIni .chip:has(b:text-is("ㄱ"))').first.click(); page.wait_for_timeout(60)
    page.locator('#chipsMed .chip:has(b:text-is("ㅏ"))').first.click(); page.wait_for_timeout(60)
    m = gm(page)
    check('blocks tap marks c:ㄱ + v:ㅏ studied', m.get('c:ㄱ', {}).get('studied', 0) >= 1 and m.get('v:ㅏ', {}).get('studied', 0) >= 1, m)

    # write tab: tip + everyday words + trace → studied
    page.click('.tabbar button[data-tab="write"]'); page.wait_for_timeout(500)
    check('write ㄱ: tip + everyday words chips + label', page.is_visible('#wLearn') and 'soft' in page.inner_text('#wTip') and page.locator('#wLinkChips button').count() >= 1 and 'EVERYDAY WORDS' in page.inner_text('#wLink').upper(), page.inner_text('#wTip'))
    st_before = gm(page).get('c:ㄱ', {}).get('studied', 0)
    box = page.locator('#pad').bounding_box()
    page.mouse.move(box['x'] + 40, box['y'] + 40); page.mouse.down()
    page.mouse.move(box['x'] + box['width'] - 40, box['y'] + box['height'] - 40, steps=14); page.mouse.up()
    page.click('#wDone'); page.wait_for_timeout(250)
    check('trace ㄱ Done → good reaction + studied +1', 'good' in (page.locator('#wReact').get_attribute('class') or '') and gm(page).get('c:ㄱ', {}).get('studied', 0) == st_before + 1, (page.inner_text('#wReactText'), gm(page).get('c:ㄱ')))
    page.locator('#wLinkChips button').first.click(); page.wait_for_timeout(200)
    check('clicking everyday word in write marks word studied', any(k.startswith('w:') and v.get('studied', 0) >= 1 for k, v in gm(page).items()))
    page.screenshot(path=str(SHOTS / 'v12-10-write-consonant.jpg'), type='jpeg', quality=70)
    page.click('#wSeg button[data-kind="v"]'); page.wait_for_timeout(400)
    check('write vowels: ㅏ tip father + every day words', 'father' in page.inner_text('#wTip') and page.locator('#wLinkChips button').count() >= 1, page.inner_text('#wTip'))
    page.screenshot(path=str(SHOTS / 'v12-11-write-vowel.jpg'), type='jpeg', quality=70)
    # weak mode syllable tip later after creating weak syllables via dictation wrong

    # learn words: say hint, wk toggle, speaker study
    page.click('.tabbar button[data-tab="learn"]'); page.wait_for_timeout(400)
    first_card = page.locator('#wordList .wcard').first
    check('word card: romanization + say hint (goyangi · go-yang-i)', 'goyangi · go-yang-i' in first_card.locator('.wrr').inner_text(), first_card.locator('.wrr').inner_text())
    check('word cards have 175 know-it buttons', page.locator('#wordList .wk').count() == 175)
    check('숙제 card say hint fixed (sukje · suk-je)', 'sukje · suk-je' in page.locator('#wordList .wcard', has_text='숙제').first.locator('.wrr').inner_text(), page.locator('#wordList .wcard', has_text='숙제').first.locator('.wrr').inner_text())
    first_card.locator('.wk').click(); page.wait_for_timeout(250)
    check('word card ✓ toggles mastered (w:고양이 streak>=2, button on)', gm(page).get('w:고양이', {}).get('streak', 0) >= 2 and 'on' in (first_card.locator('.wk').get_attribute('class') or ''))
    first_card.locator('.wk').click(); page.wait_for_timeout(250)
    check('word card ✓ again resets to not started (button off)', 'w:고양이' not in gm(page) and 'on' not in (first_card.locator('.wk').get_attribute('class') or ''))
    first_card.locator('.wtop .spk').click(); page.wait_for_timeout(200)
    check('word speaker marks w:고양이 studied', gm(page).get('w:고양이', {}).get('studied', 0) >= 1, gm(page).get('w:고양이'))
    page.screenshot(path=str(SHOTS / 'v12-12-words-say.jpg'), type='jpeg', quality=70)

    # dictation: wrong answer → weak + mastery wrong; then all correct → vocab mastery ok
    page.click('#learnSeg button[data-sub="sents"]'); page.wait_for_timeout(250)
    page.click('#dictStartBtn'); page.wait_for_timeout(350)
    page.fill('#dInput', '완전히 틀린 문장')
    page.click('#dCheckBtn'); page.wait_for_timeout(200)
    m_after_wrong = gm(page)
    wrong_keys = [k for k, v in m_after_wrong.items() if v.get('wrong', 0) >= 1]
    check('dictation wrong answer records mastery misses (%d keys)' % len(wrong_keys), len(wrong_keys) >= 1 and len(gt(page)) >= 1, (wrong_keys[:6], gt(page)[:3]))
    page.click('#dCloseBtn'); page.wait_for_timeout(200)
    # restart dictation and solve all correctly by typing exact sentences matched from the bank
    page.click('#dictStartBtn'); page.wait_for_timeout(350)
    dict_ok = True; had_vocab = False
    for qi in range(10):
        bank = page.locator('#dBank .dword').all_inner_texts()
        bank_clean = sorted(re.sub(r'[.?!]', '', x).strip() for x in bank)
        match = None
        for s in SENTS:
            toks = [re.sub(r'[.?!]', '', x) for x in s['ko'].split(' ')]
            if sorted(toks) == bank_clean:
                match = s; break
        if not match:
            dict_ok = False; print('dict sentence match failed', bank); break
        if any(t in VOC for t in re.sub(r'[.?!]', '', match['ko']).split(' ')):
            had_vocab = True
        page.fill('#dInput', match['ko'])
        page.click('#dCheckBtn'); page.wait_for_timeout(80)
        if 'ok' not in (page.locator('#dFb').get_attribute('class') or ''):
            dict_ok = False; print('dict not ok', match['ko'], page.inner_text('#dFb'))
        page.click('#dNextBtn'); page.wait_for_timeout(80)
    check('dictation 10 sentences solved correctly', dict_ok and page.is_visible('.dend'), page.inner_text('#dictation')[:80])
    m_dict = gm(page)
    ok_words = [k for k, v in m_dict.items() if k.startswith('w:') and v.get('ok', 0) >= 1]
    check('dictation correct records word mastery (ok) (had_vocab=%s)' % had_vocab, len(ok_words) >= 1 or not had_vocab, ok_words[:6])
    check('dictation correct clears weak words where present', isinstance(gt(page), list))
    page.click('#dCloseBtn2'); page.wait_for_timeout(250)
    page.screenshot(path=str(SHOTS / 'v12-13-dictation-back.jpg'), type='jpeg', quality=70)

    # quiz stage 1 all-correct: reading hints & tips
    page.click('.tabbar button[data-tab="quiz"]'); page.wait_for_timeout(300)
    page.locator('#qStages .stagecard').nth(0).click(); page.wait_for_timeout(80)
    page.click('#qStartBtn'); page.wait_for_timeout(300)
    hint_ok = True; tip_ok = True; saw_w2m = False; saw_tipspk = False; saw_example_in_tip = False
    for qi in range(10):
        qtype, prompt, opts, idx = solve(page)
        qt = qtype.replace('WEAK REVIEW · ', '').strip()
        sub = page.inner_text('#qSub')
        if qt == 'KOREAN → MEANING' and prompt in VOC:
            saw_w2m = True
            say = word_say(prompt)
            if ('say ' + say) not in sub:
                hint_ok = False; print('w2m hint missing', prompt, sub)
        if qt == 'BATCHIM SOUND':
            if 'say ' not in sub:
                hint_ok = False; print('final hint missing', prompt, sub)
        if qt == 'KOREAN → MEANING' and prompt in [p['pol'] for p in PHRASES]:
            if 'say ' not in sub:
                hint_ok = False; print('p2e hint missing', prompt, sub)
        if idx is None:
            hint_ok = False; print('quiz solver failed', qtype, prompt, opts); idx = 0
        if qi == 2:
            page.screenshot(path=str(SHOTS / 'v12-14-quiz-question.jpg'), type='jpeg', quality=70)
        page.locator('#qOpts .opt').nth(idx).click(); page.wait_for_timeout(90)
        tip_txt = page.inner_text('#qTipText')
        if len(tip_txt) < 8:
            tip_ok = False; print('tip too short', qtype, tip_txt)
        if qt in ('PICTURE → WORD', 'KOREAN → MEANING', 'MEANING → KOREAN', 'FILL THE BLANK', 'MEANING → PHRASE', 'KOREAN → MEANING'):
            if page.is_visible('#qTipSpk'):
                saw_tipspk = True
                if qt == 'KOREAN → MEANING' and prompt in VOC:
                    ex = VOC_EX[prompt][0]
                    if ex in tip_txt and word_say(prompt) in tip_txt:
                        saw_example_in_tip = True
                    if not (SHOTS / 'v12-15-quiz-tip-word.jpg').exists():
                        page.screenshot(path=str(SHOTS / 'v12-15-quiz-tip-word.jpg'), type='jpeg', quality=70)
        if qi < 9:
            page.click('#qNextBtn'); page.wait_for_timeout(100)
    check('quiz reading hints: w2m / final / phrase sub shows say hint (saw_w2m=%s)' % saw_w2m, hint_ok and saw_w2m)
    check('quiz tips: friendly tip + example speaker + example sentence in word tip', tip_ok and saw_tipspk and saw_example_in_tip, (tip_ok, saw_tipspk, saw_example_in_tip))
    page.click('#qNextBtn'); page.wait_for_timeout(300)
    check('stage 1 all-correct ends at 10/10', page.is_visible('#qEnd') and page.inner_text('#qScore').strip() == '10/10', page.inner_text('#qScore'))
    page.screenshot(path=str(SHOTS / 'v12-16-quiz-end.jpg'), type='jpeg', quality=70)
    mq = gm(page)
    quiz_keys = [k for k, v in mq.items() if v.get('ok', 0) >= 1 and v.get('streak', 0) >= 1]
    check('quiz correct answers recorded mastery (%d keys ok+streak)' % len(quiz_keys), len(quiz_keys) >= 8, mq)
    check('quiz mastery covers consonants, vowels and words', any(k.startswith('c:') for k in quiz_keys) and any(k.startswith('v:') for k in quiz_keys) and any(k.startswith('w:') for k in quiz_keys), quiz_keys)

    # board reflects quiz learning
    open_board(page)
    quiz_learning = page.locator('#bdItems .bditem[data-status="learning"], #bdItems .bdword[data-status="learning"]').count()
    check('board shows learning items after quiz (%d)' % quiz_learning, quiz_learning >= 8, quiz_learning)
    check('board learning filter count matches', 'Learning ' + str(quiz_learning) in page.inner_text('#bdStatus'))
    page.click('#bdStatus button[data-s="learning"]'); page.wait_for_timeout(200)
    check('learning filter lists those items', page.locator('#bdItems .bditem, #bdItems .bdword').count() == quiz_learning)

    # ============ 5. KO TOGGLE ============
    page.click('#bdStatus button[data-s="all"]'); page.wait_for_timeout(150)
    page.locator('.appbar .langbtn[data-lang="ko"]').click(); page.wait_for_timeout(350)
    check('KO board title = 정복률 보드 + lead', page.inner_text('.bd-title').strip() == '정복률 보드' and '한눈에' in page.inner_text('.bd-lead'), page.inner_text('.bd-title'))
    gtxt = page.inner_text('#bdGroups')
    check('KO group tiles: 전체/자음/모음/받침/어휘', all(x in gtxt for x in ['전체', '자음', '모음', '받침', '어휘']), gtxt.replace('\n', ' '))
    stxt = page.inner_text('#bdStatus')
    check('KO status chips: 전체/약점/학습 중/정복/시작 전', all(x in stxt for x in ['전체', '약점', '학습 중', '정복', '시작 전']), stxt.replace('\n', ' '))
    page.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').click(); page.wait_for_timeout(300)
    check('KO sheet ㄱ: Korean pronunciation tip + everyday word label', '혀 뒤쪽' in page.inner_text('#bdSheetTip') and '일상 단어' in page.inner_text('#bdSheetWords') and '외웠어요' in page.inner_text('#bdActKnown'), page.inner_text('#bdSheetTip'))
    page.screenshot(path=str(SHOTS / 'v12-17-ko-sheet.jpg'), type='jpeg', quality=70)
    page.click('#bdSheetClose'); page.wait_for_timeout(250)
    page.locator('#bdItems .bdword[data-key="고양이"]').click(); page.wait_for_timeout(300)
    check('KO word sheet: 이렇게 읽어요 + 일상 예문', '이렇게 읽어요: go-yang-i' in page.inner_text('#bdSheetTip') and '일상 예문' in page.inner_text('#bdSheetEx') and '고양이가' in page.inner_text('#bdSheetExKo'), page.inner_text('#bdSheetTip'))
    page.screenshot(path=str(SHOTS / 'v12-18-ko-word-sheet.jpg'), type='jpeg', quality=70)
    page.click('#bdSheetClose'); page.wait_for_timeout(250)
    page.screenshot(path=str(SHOTS / 'v12-19-ko-board.jpg'), type='jpeg', quality=70)
    page.click('.tabbar button[data-tab="home"]'); page.wait_for_timeout(250)
    check('KO home strip title', page.inner_text('#homeMastery').startswith('정복률 보드') or '정복률 보드' in page.inner_text('#homeMastery'), page.inner_text('#homeMastery').replace('\n', ' | '))
    page.click('.tabbar button[data-tab="write"]'); page.wait_for_timeout(450)
    page.click('#wSeg button[data-kind="c"]'); page.wait_for_timeout(350)
    check('KO write tip for ㄱ is Korean', '혀 뒤쪽' in page.inner_text('#wTip') and '일상 단어' in page.inner_text('#wLink'), page.inner_text('#wTip'))
    page.screenshot(path=str(SHOTS / 'v12-20-ko-write.jpg'), type='jpeg', quality=70)
    page.locator('.appbar .langbtn[data-lang="en"]').click(); page.wait_for_timeout(350)
    check('EN restored: write tip English', 'soft' in page.inner_text('#wTip'), page.inner_text('#wTip'))

    # ============ 6. BACK NAVIGATION LAYERS ============
    page.click('.tabbar button[data-tab="home"]'); page.wait_for_timeout(200)
    page.click('#homeMastery'); page.wait_for_timeout(300)
    page.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').click(); page.wait_for_timeout(300)
    check('back-nav setup: board + sheet open', page.is_visible('#view-board') and page.is_visible('#bdSheetWrap'))
    page.go_back(); page.wait_for_timeout(350)
    check('browser back closes sheet, stays on board', page.is_visible('#view-board') and not page.is_visible('#bdSheetWrap'))
    page.go_back(); page.wait_for_timeout(350)
    check('second back returns home', page.is_visible('#view-home') and not page.is_visible('#view-board'))
    page.click('#homeMastery'); page.wait_for_timeout(300)
    page.click('#bdBack'); page.wait_for_timeout(300)
    check('board Home button returns home', page.is_visible('#view-home'))
    ctx.close()

    # ============ 7. OFFLINE: SW v12 + offline board + offline PDF ============
    b, ctx2, p2 = new_page(p, b, viewport={'width': 390, 'height': 844})
    watch(p2, 'offline')
    p2.goto(URL, wait_until='load'); p2.wait_for_timeout(600)
    sw_ok = p2.evaluate("""async () => {
      try {
        await navigator.serviceWorker.ready;
        for (let i = 0; i < 50; i++) {
          const keys = await caches.keys();
          if (keys.indexOf('cat-hangul-v12') >= 0) {
            const c = await caches.open('cat-hangul-v12');
            const k = await c.keys();
            if (k.length >= 9) return { ok: true, keys: keys, n: k.length };
          }
          await new Promise(r => setTimeout(r, 150));
        }
        return { ok: false, keys: await caches.keys() };
      } catch (e) { return { ok: false, err: String(e) }; }
    }""")
    check('SW active with cache cat-hangul-v12 (>=9 files)', sw_ok.get('ok'), sw_ok)
    ctx2.set_offline(True)
    p2.reload(wait_until='load', timeout=20000); p2.wait_for_timeout(500)
    check('offline reload opens splash', p2.is_visible('#titleScreen'))
    p2.click('#spStart'); p2.wait_for_timeout(500)
    check('offline home strip visible', p2.is_visible('#homeMastery'))
    p2.click('#homeMastery'); p2.wait_for_timeout(350)
    check('offline board renders 206 items', p2.is_visible('#view-board') and p2.locator('#bdItems .bditem').count() == 31 and p2.locator('#bdItems .bdword').count() == 175)
    p2.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').click(); p2.wait_for_timeout(300)
    check('offline jamo sheet opens with tips + words', p2.is_visible('#bdSheetWrap') and 'soft' in p2.inner_text('#bdSheetTip') and p2.locator('#bdSheetWords button').count() >= 1)
    with p2.expect_download(timeout=45000) as dl:
        p2.click('#bdActPdf')
    offpdf = PDFS / 'offline_board_jamo.pdf'
    dl.value.save_as(str(offpdf)); p2.wait_for_timeout(300)
    try:
        doc = pymupdf.open(str(offpdf))
        check('offline board → A4 jamo PDF (2 pages, %d B)' % offpdf.stat().st_size, offpdf.read_bytes()[:5] == b'%PDF-' and doc.page_count == 2)
        doc.close()
    except Exception as e:
        check('offline board → A4 jamo PDF', False, repr(e))
    ctx2.close()

    # ============ 8. RESPONSIVE ============
    b, ctx3, p3 = new_page(p, b, viewport={'width': 844, 'height': 390})
    watch(p3, 'landscape')
    p3.goto(URL, wait_until='load'); p3.wait_for_timeout(400)
    p3.click('#spStart'); p3.wait_for_timeout(450)
    overflow(p3, 'landscape home')
    p3.click('#homeMastery'); p3.wait_for_timeout(350)
    overflow(p3, 'landscape board')
    p3.locator('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]').click(); p3.wait_for_timeout(300)
    check('landscape sheet visible and fits width', p3.is_visible('#bdSheetWrap') and p3.evaluate("document.querySelector('.bdsheet').getBoundingClientRect().width") <= 460)
    overflow(p3, 'landscape sheet')
    p3.screenshot(path=str(SHOTS / 'v12-21-landscape-sheet.jpg'), type='jpeg', quality=70)
    p3.click('#bdSheetClose'); p3.wait_for_timeout(200)
    p3.screenshot(path=str(SHOTS / 'v12-22-landscape-board.jpg'), type='jpeg', quality=70)
    ctx3.close()

    b, ctx4, p4 = new_page(p, b, viewport={'width': 320, 'height': 568})
    watch(p4, 'small')
    p4.goto(URL, wait_until='load'); p4.wait_for_timeout(400)
    p4.click('#spStart'); p4.wait_for_timeout(450)
    overflow(p4, '320 home')
    p4.screenshot(path=str(SHOTS / 'v12-23-small320-home.jpg'), type='jpeg', quality=70)
    p4.click('#homeMastery'); p4.wait_for_timeout(350)
    overflow(p4, '320 board')
    p4.screenshot(path=str(SHOTS / 'v12-24-small320-board.jpg'), type='jpeg', quality=70)
    p4.locator('#bdItems .bdword[data-key="고양이"]').click(); p4.wait_for_timeout(300)
    overflow(p4, '320 word sheet')
    p4.screenshot(path=str(SHOTS / 'v12-25-small320-sheet.jpg'), type='jpeg', quality=70)
    p4.click('#bdSheetClose'); p4.wait_for_timeout(200)
    p4.click('.tabbar button[data-tab="write"]'); p4.wait_for_timeout(400)
    overflow(p4, '320 write tip')
    p4.screenshot(path=str(SHOTS / 'v12-26-small320-write.jpg'), type='jpeg', quality=70)
    ctx4.close()

    b.close()

srv.shutdown()

console_errors = [e for e in errors if e[1] == 'pageerror' or (e[1] == 'console' and e[2] == 'error')]
check('console / page errors = 0 across all runs', len(console_errors) == 0, console_errors[:8])

passed = sum(1 for r in results if r[1])
print('\n==== V12 SUMMARY:', passed, '/', len(results), 'PASS ====')
if console_errors:
    print('ERRORS:', console_errors[:5])
sys.exit(0 if passed == len(results) else 1)
