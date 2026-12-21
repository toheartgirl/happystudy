#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cat Hangul v10 verification — weak review flow, dictation weak, offline A4 PDF worksheets, KO, responsive, console errors."""
import http.server, socketserver, threading, functools, json, re, sys, pathlib, time, hashlib
import pymupdf

ROOT = '/workspace/work'
PORT = 8769
URL = f'http://127.0.0.1:{PORT}/happystudy/cat-hangul/'
QA = pathlib.Path('/workspace/work/happystudy/qa/cat-hangul-v10')
SHOTS = QA / 'shots'
PDFS = QA / 'pdfs'
PDFPNG = QA / 'pdfpng'
for d in (SHOTS, PDFS, PDFPNG):
    d.mkdir(parents=True, exist_ok=True)

from playwright.sync_api import sync_playwright

SRC = (pathlib.Path('/workspace/work/happystudy/cat-hangul/index.html')).read_text(encoding='utf-8')
SW = (pathlib.Path('/workspace/work/happystudy/cat-hangul/sw.js')).read_text(encoding='utf-8')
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
for mm in re.finditer(r"\{ w: '([^']+)', r: '([^']+)', m: '([^']+)', cat: '([^']+)', lvl: ([12])(?:, emoji: '([^']+)')?", SRC):
    VOCAB.append({'w': mm.group(1), 'r': mm.group(2), 'm': mm.group(3), 'cat': mm.group(4), 'lvl': int(mm.group(5)), 'emoji': mm.group(6) or ''})
assert len(VOCAB) == 175, len(VOCAB)
VOC = {v['w']: v for v in VOCAB}
PHRASES = []
for line in SRC.splitlines():
    if line.strip().startswith('{ cat:'):
        m_en = re.search(r"en: ('[^']*'|\"[^\"]*\")", line)
        m_pol = re.search(r"pol: '([^']+)'", line)
        if m_en and m_pol:
            en = m_en.group(1)[1:-1]
            PHRASES.append({'en': en, 'pol': m_pol.group(1)})
assert len(PHRASES) == 40, len(PHRASES)
SENTS = []
for mm in re.finditer(r"\{ lvl: (\d), ko: '([^']+)', rr: '([^']+)', en: ('[^']*'|\"[^\"]*\") \}", SRC):
    SENTS.append({'lvl': int(mm.group(1)), 'ko': mm.group(2), 'rr': mm.group(3), 'en': mm.group(4)[1:-1]})
assert len(SENTS) == 48, len(SENTS)

def mk_syl(c, v, f):
    return chr(0xAC00 + (CONS_IO[c] * 21 + VOW_IO[v]) * 28 + FIN_IO[f])

def roman_of(s):
    c = ord(s) - 0xAC00
    return INI_RR[c // 588] + MED_RR[(c % 588) // 28] + FIN_RR[c % 28]

def expected_answer(qtype, prompt, emoji, opts):
    """Return the primary option text that is correct (or None)."""
    qt = qtype.replace('WEAK REVIEW · ', '').strip()
    if qt == 'SOUND → HANGUL':
        for o in opts:
            if roman_of(o) == prompt:
                return o
        return None
    if qt == 'JAMO → SYLLABLE':
        parts = [p.strip() for p in prompt.split(' + ')]
        c, v = parts[0], parts[1]
        f = parts[2] if len(parts) > 2 else ''
        return mk_syl(c, v, f)
    if qt == 'VOWEL BUILDING':
        parts = tuple(p.strip() for p in prompt.split(' + '))
        return VOW_FORM.get(parts)
    if qt == 'BATCHIM SOUND':
        fi = (ord(prompt[0]) - 0xAC00) % 28
        return FIN_RR[fi]
    if qt == 'PICTURE → WORD':
        for v in VOCAB:
            if v['emoji'] == emoji and v['w'] in opts:
                return v['w']
        return None
    if qt == 'KOREAN → MEANING':
        if prompt in VOC:
            return VOC[prompt]['m']
        for p in PHRASES:
            if p['pol'] == prompt:
                return p['en']
        return None
    if qt == 'MEANING → KOREAN':
        for v in VOCAB:
            if v['m'] == prompt:
                return v['w']
        return None
    if qt == 'MEANING → PHRASE':
        for p in PHRASES:
            if p['en'] == prompt:
                return p['pol']
        return None
    if qt == 'FILL THE BLANK':
        for s in SENTS:
            toks = s['ko'].split(' ')
            for i, tk in enumerate(toks):
                bare = re.sub(r'[.?!]', '', tk)
                if '_____' in prompt and ' '.join(toks[:i] + ['_____'] + toks[i + 1:]) == prompt:
                    return bare
        return None
    return None


def solve(page):
    """Read current quiz question and return correct option index (0-3) or None."""
    qtype = page.inner_text('#qType')
    prompt = page.inner_text('#qWord') if page.is_visible('#qWord') else ''
    emoji = page.inner_text('#qEmoji') if page.is_visible('#qEmoji') else ''
    opts = page.evaluate("() => Array.from(document.querySelectorAll('#qOpts .opt .ot')).map(e => (e.childNodes[0] && e.childNodes[0].textContent || '').trim())")
    exp = expected_answer(qtype, prompt.strip(), emoji.strip(), opts)
    if exp is not None and exp in opts:
        return qtype, prompt, opts, opts.index(exp)
    return qtype, prompt, opts, None


results = []
def check(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + ((' — ' + str(detail)) if detail and not cond else ''))
    return bool(cond)

errors = []
def watch(page, tag):
    page.on('console', lambda m: errors.append((tag, 'console', m.type, m.text)) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append((tag, 'pageerror', str(e))))

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
H = functools.partial(Quiet, directory=ROOT)
class Q(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
srv = Q(('127.0.0.1', PORT), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

def gt(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('ch_weak') || '[]')")

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])

    # ============ 0. STATIC CHECKS ============
    check('source: version meta v10', 'name="cat-hangul-version" content="v10"' in SRC)
    check('source: sw cache cat-hangul-v10', "const CACHE = 'cat-hangul-v10';" in SW and 'cat-hangul-v9' not in SW)
    check('source: manifest description updated (175 words / A4)', '175 words' in MAN.get('description', '') and 'A4' in MAN.get('description', ''))
    check('source: public build has 0 test-remote markers (🧪 / hj-test-remote)', '🧪' not in SRC and 'hj-test-remote' not in SRC and 'hjTestRemote' not in SRC)
    # i18n key parity
    m18 = re.search(r'var I18N = \{\n    en: \{(.*?)\n    \},\n    ko: \{(.*?)\n    \}\n  \};', SRC, re.S)
    en_keys = re.findall(r'^      ([a-zA-Z0-9_]+):', m18.group(1), re.M)
    ko_keys = re.findall(r'^      ([a-zA-Z0-9_]+):', m18.group(2), re.M)
    check('i18n EN/KO key parity (%d keys)' % len(en_keys), en_keys == ko_keys and len(en_keys) >= 120, set(en_keys) ^ set(ko_keys))

    # ============ 1. MAIN FLOW 390 × 844 ============
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    page = ctx.new_page()
    watch(page, 'main')
    page.goto(URL, wait_until='load'); page.wait_for_timeout(450)
    check('splash shows v10 sub copy', page.is_visible('#titleScreen') and '40 jamo' in page.inner_text('.sp-sub') and 'worksheets' in page.inner_text('.sp-sub'))
    page.click('#spStart'); page.wait_for_timeout(550)
    def overflow(label, pg=None):
        pg = pg or page
        w = pg.evaluate('document.documentElement.scrollWidth'); iw = pg.evaluate('window.innerWidth')
        check('no horizontal overflow: ' + label, w <= iw + 1, f'{w} > {iw}')
    page.screenshot(path=str(SHOTS / 'v10-01-home.jpg'), type='jpeg', quality=70)

    # weak box empty state
    page.click('.tabbar button[data-tab="quiz"]'); page.wait_for_timeout(300)
    overflow('quiz start (weak box empty)')
    check('weak box shows empty state', page.is_visible('#weakBox') and 'none' in (page.get_attribute('#weakBox', 'class') or ''))
    check('weak start disabled when empty', page.is_disabled('#weakStartBtn') and page.is_disabled('#weakTraceBtn'))
    check('weak count label 0', page.inner_text('#weakCount').strip() == '0')
    page.screenshot(path=str(SHOTS / 'v10-02-quiz-start-empty.jpg'), type='jpeg', quality=70)

    # stage 1: 4 correct, 6 wrong
    page.locator('#qStages .stagecard').nth(0).click(); page.wait_for_timeout(80)
    page.click('#qStartBtn'); page.wait_for_timeout(250)
    quiz_ok = True
    correct_count = 0; wrong_count = 0; forced_letter_wrong = False
    for qi in range(10):
        qtype, prompt, opts, idx = solve(page)
        if idx is None:
            quiz_ok = False; print('solver failed', qi, qtype, prompt, opts); idx = 0
        want_correct = qi >= 6
        if not forced_letter_wrong and qi < 6 and qtype.replace('WEAK REVIEW · ', '') in ('SOUND → HANGUL', 'JAMO → SYLLABLE'):
            want_correct = False; forced_letter_wrong = True
        pick_i = idx if want_correct else (idx + 1) % 4
        page.locator('#qOpts .opt').nth(pick_i).click(); page.wait_for_timeout(60)
        ok = 'ok' in (page.locator('#qOpts .opt').nth(pick_i).get_attribute('class') or '')
        if ok != want_correct:
            quiz_ok = False; print('unexpected correctness', qi, qtype, prompt, opts, idx, pick_i, ok)
        if ok: correct_count += 1
        else: wrong_count += 1
        if qi < 9:
            page.click('#qNextBtn'); page.wait_for_timeout(90)
    check('stage 1: 10 questions answered (%d correct / %d wrong, letter miss forced)' % (correct_count, wrong_count), quiz_ok and correct_count + wrong_count == 10 and wrong_count >= 6 and correct_count >= 3 and forced_letter_wrong)
    page.click('#qNextBtn'); page.wait_for_timeout(250)
    check('quiz end screen visible', page.is_visible('#qEnd'))
    check('end score matches answers (%d/10)' % correct_count, page.inner_text('#qScore').strip() == f'{correct_count}/10', page.inner_text('#qScore'))
    check('end review rows = wrong count', page.locator('#qReviewList .rrow').count() == wrong_count, page.locator('#qReviewList .rrow').count())
    check('end shows Review misses + Trace misses buttons', page.is_visible('#qWeakBtn') and page.is_visible('#qWeakTraceBtn'))
    overflow('quiz end (weak buttons)')
    page.screenshot(path=str(SHOTS / 'v10-03-quiz-end-misses.jpg'), type='jpeg', quality=70)
    weak = gt(page)
    weak_types = sorted(set(x['type'] for x in weak))
    check('ch_weak populated from quiz misses (%d entries, types %s)' % (len(weak), ','.join(weak_types)), len(weak) >= 6 and 'syl' in weak_types and 'jamo' in weak_types and 'word' in weak_types and 'sent' in weak_types)
    check('weak entries carry wrong count, sub, ts', all(x.get('wrong', 0) >= 1 and 'sub' in x and x.get('ts') for x in weak))
    bad_id = [x for x in weak if x['id'] != x['type'] + ':' + x['text']]
    check('weak ids well-formed', len(bad_id) == 0, bad_id[:3])

    # Trace misses -> write tab weak mode
    page.click('#qWeakTraceBtn'); page.wait_for_timeout(450)
    check('Trace misses opens write tab in Weak mode', page.is_visible('#view-write') and 'on' in (page.locator('#wSeg button[data-kind="w"]').get_attribute('class') or '') and page.is_visible('#wChips'))
    trace_count = page.locator('#wChips .chip').count()
    exp_trace = len([x for x in weak if x['type'] in ('jamo', 'syl')])
    check('weak trace chips = weak jamo+syl (%d)' % exp_trace, trace_count == exp_trace and exp_trace >= 1, trace_count)
    if exp_trace < 1:
        check('weak trace chips present', False, 'no jamo/syl weak entries')
    overflow('write weak mode')
    page.screenshot(path=str(SHOTS / 'v10-04-write-weak-chips.jpg'), type='jpeg', quality=70)
    # trace the first chip
    first_txt = page.locator('#wChips .chip b').first.inner_text().strip()
    page.locator('#wChips .chip').first.click(); page.wait_for_timeout(200)
    check('weak trace glyph selected', page.inner_text('#wGlyph').strip() == first_txt, first_txt)
    box = page.locator('#pad').bounding_box()
    page.mouse.move(box['x'] + 40, box['y'] + 40); page.mouse.down()
    page.mouse.move(box['x'] + box['width'] - 40, box['y'] + box['height'] - 40, steps=14); page.mouse.up()
    page.click('#wDone'); page.wait_for_timeout(200)
    check('weak trace Done → good reaction', 'good' in (page.locator('#wReact').get_attribute('class') or ''), page.inner_text('#wReactText'))
    # pick a syllable chip if present and confirm block guide hint
    syl_chip = page.locator('#wChips .chip').filter(has=page.locator('b', has_text=re.compile('^[\uAC00-\uD7A3]$'))).first
    if syl_chip.count():
        syl_chip.click(); page.wait_for_timeout(200)
        check('weak syllable shows block trace hint', 'block' in page.inner_text('#wHint'), page.inner_text('#wHint'))
        guide_blank = page.evaluate("""() => { const c=document.querySelector('#guideC'); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let h=0; for(let i=3;i<d.length;i+=4*40) if(d[i]>10) h++; return h; }""")
        check('weak syllable guide canvas drawn', guide_blank > 2, guide_blank)
        page.screenshot(path=str(SHOTS / 'v10-05-write-weak-syllable.jpg'), type='jpeg', quality=70)
        box = page.locator('#pad').bounding_box()
        page.mouse.move(box['x'] + 50, box['y'] + 50); page.mouse.down()
        page.mouse.move(box['x'] + box['width'] - 50, box['y'] + box['height'] - 50, steps=12); page.mouse.up()
        page.click('#wDone'); page.wait_for_timeout(160)
        check('weak syllable trace Done → good reaction', 'good' in (page.locator('#wReact').get_attribute('class') or ''))
    else:
        check('weak syllable chip present for block trace', False, 'no syllable weak entry')

    # ============ 2. A4 WORKSHEET PDFs (online, via UI) ============
    ws_types = [('jamo', 2), ('syl', 1), ('batchim', 1), ('words', 2), ('combine', 1), ('weak', '>=1')]
    pdf_meta = {}
    for i, (wt, exp_pages) in enumerate(ws_types):
        page.locator('#wsFilters button').nth(i).click(); page.wait_for_timeout(120)
        pv = page.inner_text('#wsPreview')
        if wt == 'weak':
            check('weak worksheet preview mentions weak items', 'Weak' in pv and 'items' in pv, pv.replace('\n', ' | '))
        check('worksheet button enabled: ' + wt, not page.is_disabled('#wsMakeBtn'))
        with page.expect_download(timeout=40000) as dl:
            page.click('#wsMakeBtn')
        d = dl.value
        fn = d.suggested_filename
        out = PDFS / (wt + '.pdf')
        d.save_as(str(out))
        page.wait_for_timeout(350)
        check('pdf filename pattern: ' + wt, fn.startswith('cat-hangul-worksheet-' + wt + '-') and fn.endswith('.pdf'), fn)
        raw = out.read_bytes()
        info = {'size': len(raw), 'header': raw[:8], 'fn': fn}
        try:
            doc = pymupdf.open(str(out))
            info['pages'] = doc.page_count
            info['rect'] = (round(doc[0].rect.width, 2), round(doc[0].rect.height, 2))
            ok_pages = (doc.page_count >= 1) if exp_pages == '>=1' else (doc.page_count == exp_pages)
            check(f'pdf valid {wt}: %PDF header, pages {info["pages"]}, A4 595.28×841.89' % ()
                  if False else f'pdf valid {wt}: %PDF + pages {info["pages"]} + A4 rect', raw[:5] == b'%PDF-' and ok_pages and abs(info['rect'][0] - 595.28) < 0.5 and abs(info['rect'][1] - 841.89) < 0.5, info)
            for pi, pgx in enumerate(doc):
                pix = pgx.get_pixmap(dpi=110)
                pix.save(str(PDFPNG / f'{wt}_p{pi + 1}.png'))
            doc.close()
        except Exception as e:
            check(f'pdf valid {wt}', False, repr(e))
        note = page.inner_text('#wsNote')
        check(f'pdf note shown ({wt})', 'PDF ready' in note and str(info.get('pages')) in note, note)
        pdf_meta[wt] = info
    overflow('write after pdf')
    page.screenshot(path=str(SHOTS / 'v10-06-write-worksheet-card.jpg'), type='jpeg', quality=70)
    page.screenshot(path=str(SHOTS / 'v10-06b-write-full.jpg'), type='jpeg', quality=70, full_page=True)

    # ============ 3. WEAK REVIEW QUIZ — clear the weak list ============
    page.click('.tabbar button[data-tab="quiz"]'); page.wait_for_timeout(300)
    if page.is_visible('#qEnd'):
        page.click('#qAgainBtn'); page.wait_for_timeout(250)
    n0 = len(gt(page))
    check('weak box shows count after misses', page.inner_text('#weakCount').strip() == str(n0) and not page.is_disabled('#weakStartBtn'), page.inner_text('#weakCount'))
    overflow('quiz start (weak items)')
    page.screenshot(path=str(SHOTS / 'v10-07-quiz-start-weakbox.jpg'), type='jpeg', quality=70)
    page.click('#weakStartBtn'); page.wait_for_timeout(280)
    check('weak quiz starts', page.is_visible('#qPlay') and 'WEAK REVIEW' in page.inner_text('#qType'))
    rounds = 0
    all_weak_ok = True
    first_weak_shot = False
    while True:
        rounds += 1
        qn = 0
        while page.is_visible('#qPlay') and not page.is_visible('#qEnd'):
            qtype, prompt, opts, idx = solve(page)
            if idx is None:
                all_weak_ok = False; print('weak solver failed', qtype, prompt, opts); idx = 0
            if not first_weak_shot:
                page.screenshot(path=str(SHOTS / 'v10-08-weak-quiz-question.jpg'), type='jpeg', quality=70)
                first_weak_shot = True
            page.locator('#qOpts .opt').nth(idx).click(); page.wait_for_timeout(55)
            ok = 'ok' in (page.locator('#qOpts .opt').nth(idx).get_attribute('class') or '')
            if not ok:
                all_weak_ok = False; print('weak answer not ok', qtype, prompt, opts, idx)
            page.click('#qNextBtn'); page.wait_for_timeout(85)
            qn += 1
            if qn > 20: break
        if not check(f'weak round {rounds}: end screen', page.is_visible('#qEnd')):
            break
        left = len(gt(page))
        if rounds == 1:
            check('weak round 1: title = Weak review done', page.inner_text('#qEndTitle').strip() == 'Weak review done!', page.inner_text('#qEndTitle'))
            check('weak round 1: cleared line shown', 'cleared' in page.inner_text('#qEndLine'), page.inner_text('#qEndLine'))
            overflow('weak end screen')
            page.screenshot(path=str(SHOTS / 'v10-09-weak-end.jpg'), type='jpeg', quality=70)
        if left == 0 or rounds >= 4:
            break
        label = page.inner_text('#qAgainBtn').strip()
        check(f'weak round {rounds}: remaining button label', label == 'Review remaining', label)
        page.click('#qAgainBtn'); page.wait_for_timeout(250)
        if not page.is_visible('#qPlay'):
            all_weak_ok = False; print('weak next round did not start'); break
    check('weak review rounds all answered correctly (solver)', all_weak_ok)
    check('weak review cleared entire list (rounds=%d)' % rounds, len(gt(page)) == 0, gt(page)[:3])
    check('weak end hides trace button when list empty', page.is_visible('#qEnd') and (not page.is_visible('#qWeakTraceBtn')))
    check('weak end Play again label when empty', page.inner_text('#qAgainBtn').strip() == 'Play again', page.inner_text('#qAgainBtn'))
    page.click('#qAgainBtn'); page.wait_for_timeout(200)
    check('weak end → Play again returns to stage picker', page.is_visible('#qStart') and 'none' in (page.get_attribute('#weakBox', 'class') or ''))

    # ============ 4. WEAK WRONG → stays, then clear ============
    page.evaluate("""() => { localStorage.setItem('ch_weak', JSON.stringify([{id:'word:사과',type:'word',text:'사과',sub:'sagwa · apple',speak:'사과',wrong:1,ts:Date.now()}])); }""")
    page.reload(wait_until='load'); page.wait_for_timeout(420); page.click('#spStart'); page.wait_for_timeout(450)
    page.click('.tabbar button[data-tab="quiz"]'); page.wait_for_timeout(250)
    check('seeded weak word shows count 1', page.inner_text('#weakCount').strip() == '1', page.inner_text('#weakCount'))
    page.click('#weakStartBtn'); page.wait_for_timeout(250)
    qtype, prompt, opts, idx = solve(page)
    wrong_i = (idx + 1) % 4 if idx is not None else 0
    page.locator('#qOpts .opt').nth(wrong_i).click(); page.wait_for_timeout(70)
    page.click('#qNextBtn'); page.wait_for_timeout(200)
    w1 = gt(page)
    check('wrong weak answer keeps item with wrong+1', len(w1) == 1 and w1[0].get('wrong') == 2, w1)
    check('weak end line says still to practise', 'still to practise' in page.inner_text('#qEndLine'), page.inner_text('#qEndLine'))
    check('weak end shows Review remaining', page.inner_text('#qAgainBtn').strip() == 'Review remaining')
    page.screenshot(path=str(SHOTS / 'v10-10-weak-end-remaining.jpg'), type='jpeg', quality=70)
    page.click('#qAgainBtn'); page.wait_for_timeout(250)
    qtype, prompt, opts, idx = solve(page)
    page.locator('#qOpts .opt').nth(idx).click(); page.wait_for_timeout(70)
    page.click('#qNextBtn'); page.wait_for_timeout(200)
    check('solving remaining clears list', len(gt(page)) == 0, gt(page))
    check('end line mentions empty list (Purr-fect)', 'Purr-fect' in page.inner_text('#qEndLine') or 'empty' in page.inner_text('#qEndLine'), page.inner_text('#qEndLine'))
    page.click('#qAgainBtn'); page.wait_for_timeout(180)

    # ============ 5. DICTATION → WEAK ============
    page.click('.tabbar button[data-tab="learn"]'); page.wait_for_timeout(250)
    page.click('#learnSeg button[data-sub="sents"]'); page.wait_for_timeout(200)
    page.click('#dictStartBtn'); page.wait_for_timeout(320)
    check('dictation opens', page.is_visible('#dictation') and not page.is_visible('#sentBrowse'))
    page.fill('#dInput', '완전히 틀린 문장')
    page.click('#dCheckBtn'); page.wait_for_timeout(120)
    wd = gt(page)
    check('dictation wrong answer adds weak items (%d)' % len(wd), len(wd) >= 1 and all(x['type'] in ('word', 'syl') for x in wd))
    page.click('#dCloseBtn'); page.wait_for_timeout(150)
    # dictation all-reveal → done screen weak buttons
    page.click('#dictStartBtn'); page.wait_for_timeout(300)
    for qi in range(10):
        page.click('#dShowBtn'); page.wait_for_timeout(50)
        page.click('#dNextBtn'); page.wait_for_timeout(70)
    check('dictation done screen with weak buttons', page.is_visible('.dend') and page.is_visible('#dWeakBtn') and page.is_visible('#dWeakTraceBtn'))
    overflow('dictation done (weak buttons)')
    page.screenshot(path=str(SHOTS / 'v10-11-dictation-done.jpg'), type='jpeg', quality=70)
    page.click('#dWeakTraceBtn'); page.wait_for_timeout(420)
    check('dictation done → Trace opens write weak mode', page.is_visible('#view-write') and 'on' in (page.locator('#wSeg button[data-kind="w"]').get_attribute('class') or ''))
    page.click('#wEmpty [data-goto="quiz"]') if page.is_visible('#wEmpty') else None
    page.wait_for_timeout(250)

    # ============ 6. LANGUAGE KO TOGGLE ============
    page.click('.tabbar button[data-tab="quiz"]'); page.wait_for_timeout(250)
    page.locator('.appbar .langbtn[data-lang="ko"]').click(); page.wait_for_timeout(320)
    check('KO weak box title', page.inner_text('#weakBox').startswith('💪') and '약점 복습' in page.inner_text('#weakBox'), page.inner_text('#weakBox')[:40])
    check('KO weak buttons', '다시 풀기' in page.inner_text('#weakStartBtn') and page.inner_text('#weakTraceBtn').strip() == '따라쓰기')
    page.click('.tabbar button[data-tab="write"]'); page.wait_for_timeout(350)
    check('KO wSeg weak = 약점', page.locator('#wSeg button[data-kind="w"]').inner_text().strip() == '약점')
    check('KO worksheet card title = A4 따라쓰기 연습지', 'A4 따라쓰기 연습지' in page.inner_text('#wsCard'))
    ko_filters = [x.strip() for x in page.locator('#wsFilters button').all_inner_texts()]
    check('KO worksheet chips', ko_filters[:5] == ['자모', '기본 글자', '받침 글자', '낱말', '조합 연습'], ko_filters)
    page.locator('#wsFilters button').nth(1).click(); page.wait_for_timeout(120)
    with page.expect_download(timeout=40000) as dl:
        page.click('#wsMakeBtn')
    dl.value.save_as(str(PDFS / 'ko_syl.pdf'))
    page.wait_for_timeout(450)
    try:
        doc = pymupdf.open(str(PDFS / 'ko_syl.pdf'))
        pix = doc[0].get_pixmap(dpi=110); pix.save(str(PDFPNG / 'ko_syl_p1.png'))
        check('KO PDF generated', doc.page_count == 1, doc.page_count)
        doc.close()
    except Exception as e:
        check('KO PDF generated', False, repr(e))
    page.screenshot(path=str(SHOTS / 'v10-12-write-ko.jpg'), type='jpeg', quality=70)
    page.locator('.appbar .langbtn[data-lang="en"]').click(); page.wait_for_timeout(280)

    ctx.close()

    # ============ 7. OFFLINE: SW v10 + offline PDF ============
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844})
    p2 = ctx2.new_page(); watch(p2, 'offline')
    p2.goto(URL, wait_until='load'); p2.wait_for_timeout(500)
    sw_ok = p2.evaluate("""async () => {
      try {
        await navigator.serviceWorker.ready;
        for (let i = 0; i < 50; i++) {
          const keys = await caches.keys();
          if (keys.indexOf('cat-hangul-v10') >= 0) {
            const c = await caches.open('cat-hangul-v10');
            const k = await c.keys();
            if (k.length >= 9) return { ok: true, keys: keys, n: k.length };
          }
          await new Promise(r => setTimeout(r, 150));
        }
        return { ok: false, keys: await caches.keys() };
      } catch (e) { return { ok: false, err: String(e) }; }
    }""")
    check('SW active with cache cat-hangul-v10 (>=9 files)', sw_ok.get('ok'), sw_ok)
    ctx2.set_offline(True)
    p2.reload(wait_until='load', timeout=20000); p2.wait_for_timeout(450)
    check('offline reload opens splash', p2.is_visible('#titleScreen'))
    p2.click('#spStart'); p2.wait_for_timeout(450)
    p2.click('.tabbar button[data-tab="write"]'); p2.wait_for_timeout(450)
    with p2.expect_download(timeout=40000) as dl:
        p2.click('#wsMakeBtn')
    offpdf = PDFS / 'offline_jamo.pdf'
    dl.value.save_as(str(offpdf))
    p2.wait_for_timeout(300)
    try:
        doc = pymupdf.open(str(offpdf))
        check('offline A4 jamo PDF generated (2 pages, %d bytes)' % offpdf.stat().st_size, doc.page_count == 2 and offpdf.read_bytes()[:5] == b'%PDF-')
        doc.close()
    except Exception as e:
        check('offline A4 jamo PDF generated', False, repr(e))
    p2.click('.tabbar button[data-tab="quiz"]'); p2.wait_for_timeout(250)
    check('offline quiz tab + weak box work', p2.is_visible('#weakBox') and p2.locator('#qStages .stagecard').count() == 4)
    ctx2.close()

    # ============ 8. RESPONSIVE ============
    # landscape 844×390
    ctx3 = b.new_context(viewport={'width': 844, 'height': 390})
    p3 = ctx3.new_page(); watch(p3, 'landscape')
    p3.goto(URL, wait_until='load'); p3.wait_for_timeout(350); p3.click('#spStart'); p3.wait_for_timeout(450)
    def of3(label):
        w = p3.evaluate('document.documentElement.scrollWidth'); iw = p3.evaluate('window.innerWidth')
        check('landscape no overflow: ' + label, w <= iw + 1, f'{w}>{iw}')
    p3.click('.tabbar button[data-tab="write"]'); p3.wait_for_timeout(350); of3('write')
    p3.click('#wSeg button[data-kind="w"]'); p3.wait_for_timeout(250); of3('write weak empty')
    p3.click('.tabbar button[data-tab="quiz"]'); p3.wait_for_timeout(250); of3('quiz start')
    p3.click('#qStartBtn'); p3.wait_for_timeout(250); of3('quiz question')
    p3.screenshot(path=str(SHOTS / 'v10-13-landscape-quiz.jpg'), type='jpeg', quality=70)
    ctx3.close()
    # small 320×568
    ctx4 = b.new_context(viewport={'width': 320, 'height': 568})
    p4 = ctx4.new_page(); watch(p4, 'small')
    p4.goto(URL, wait_until='load'); p4.wait_for_timeout(350); p4.click('#spStart'); p4.wait_for_timeout(420)
    p4.click('.tabbar button[data-tab="write"]'); p4.wait_for_timeout(300)
    w = p4.evaluate('document.documentElement.scrollWidth'); iw = p4.evaluate('window.innerWidth')
    check('320px write no overflow', w <= iw + 1, f'{w}>{iw}')
    p4.click('.tabbar button[data-tab="quiz"]'); p4.wait_for_timeout(250)
    w = p4.evaluate('document.documentElement.scrollWidth'); iw = p4.evaluate('window.innerWidth')
    check('320px quiz start no overflow', w <= iw + 1, f'{w}>{iw}')
    p4.screenshot(path=str(SHOTS / 'v10-14-small320-quiz.jpg'), type='jpeg', quality=70)
    ctx4.close()

    b.close()
srv.shutdown()

console_errors = [e for e in errors if e[1] == 'pageerror' or (e[1] == 'console' and e[2] == 'error')]
check('console / page errors = 0 across all runs', len(console_errors) == 0, console_errors[:8])

passed = sum(1 for r in results if r[1])
print('\n==== V10 SUMMARY:', passed, '/', len(results), 'PASS ====')
if console_errors:
    print('ERRORS:', console_errors[:5])
sys.exit(0 if passed == len(results) else 1)
