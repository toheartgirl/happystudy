#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cat Hangul v12 — 문제·해설·UI 품질 고도화 검증 (Playwright, 로컬)

 A. 데이터 전수 감사 — 175어휘 로마자(국립국어원)·예문·뜻 / 자모 40 + 받침 28 예시 단어가 실제 그 받침을 갖는지
    (ㄽ 예시 외곽→외곬 수정), WORD_TIPS 67개가 wordSay와 일치, KO_FIN_TIPS 27개, 조사 설명 19개
 B. 문제·해설 품질 — 4단계 퀴즈 반복 풀이(120문항)로 방해지 품질(비슷한 소리·같은 주제·같은 조사),
    해설(소리 원리·받침 규칙·조사 설명·단어 분절) 및 EN/KO, 오답 피드백(고른 답 표시)
 C. UI 폴리시 — 390×844·320×568·740×360 넘침 0, 터치 ≥44px, 대비 4.5:1+ (라이트·다크), 타이포 위계, 콘솔 오류 0

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \\
    python3 work/happystudy/qa/cat-hangul-v12/verify_quality_v12.py
"""
import functools, http.server, socketserver, threading, json, re, pathlib, time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8798
URL = f'http://127.0.0.1:{PORT}/happystudy/cat-hangul/'
SRC_PATH = pathlib.Path('/workspace/work/happystudy/cat-hangul/index.html')
SRC = SRC_PATH.read_text(encoding='utf-8')

class Quiet(http.server.SimpleHTTPRequestHandler):
    timeout = 5
    def log_message(self, *a): pass
class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 64
    def process_request(self, request, client_address):
        try: super().process_request(request, client_address)
        except RuntimeError:
            try: self.finish_request(request, client_address)
            except Exception: pass
            finally:
                try: self.shutdown_request(request)
                except Exception: pass
    def handle_error(self, *a): pass

srv = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=srv.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

results = []
errors = []
def chk(name, ok, detail=''):
    results.append((name, bool(ok), str(detail)[:400]))
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:400]), flush=True)
    return bool(ok)

# =========================================================================
# Parse source data (same parser conventions as verify_v12.py)
# =========================================================================
def parse_array(name):
    m = re.search(r'var ' + name + r' = \[(.*?)\];', SRC, re.S)
    assert m, name
    return m.group(1)

CONS = []
for mm in re.finditer(r"\{ ch: '([^']+)', rr: '([^']*)',\s+s: '([^']+)',\s+io: (\d+),\s*grp: '([^']+)',\s*tip: '([^']+)'", parse_array('CONS')):
    CONS.append({'ch': mm.group(1), 'rr': mm.group(2), 's': mm.group(3), 'io': int(mm.group(4)), 'grp': mm.group(5), 'tip': mm.group(6)})
VOWELS = []
for line in parse_array('VOWELS').splitlines():
    mm = re.search(r"ch: '([^']+)', rr: '([^']+)',\s+s: ('[^']*'|\"[^\"]*\"),.*?io: (\d+),\s*grp: '([^']+)'", line)
    if not mm: continue
    tip = re.search(r"tip: ('[^']*'|\"[^\"]*\")", line)
    VOWELS.append({'ch': mm.group(1), 'rr': mm.group(2), 'io': int(mm.group(4)), 'grp': mm.group(5),
                   'tip': tip.group(1)[1:-1] if tip else ''})
FINALS = []
for line in parse_array('FINALS').splitlines():
    mm = re.search(r"ch: '([^']*)',\s*rr: '([^']*)',.*?io: (\d+),\s*grp: '([^']+)',\s*tip: '([^']+)', ex: \{ w: '([^']+)', r: '([^']+)', m: '([^']+)' \}", line)
    if not mm: continue
    FINALS.append({'ch': mm.group(1), 'rr': mm.group(2), 'io': int(mm.group(3)), 'grp': mm.group(4), 'tip': mm.group(5),
                   'ex': {'w': mm.group(6), 'r': mm.group(7), 'm': mm.group(8)}})
VOW_FORM = {}
for line in parse_array('VOWELS').splitlines():
    mm = re.search(r"ch: '([^']+)',.*?form: \[([^\]]+)\]", line)
    if mm:
        VOW_FORM[tuple(p.strip().strip("'") for p in mm.group(2).split(','))] = mm.group(1)
assert len(VOW_FORM) == 11, len(VOW_FORM)
assert len(CONS) == 19 and len(VOWELS) == 21 and len(FINALS) == 27, (len(CONS), len(VOWELS), len(FINALS))   # 27 sounding finals + 'none'
assert "{ ch: '',   rr: '',   s: 'none'" in SRC
INI_RR = re.findall(r"'([^']*)'", re.search(r'var INI_RR = \[(.*?)\];', SRC).group(1))
MED_RR = re.findall(r"'([^']*)'", re.search(r'var MED_RR = \[(.*?)\];', SRC).group(1))
FIN_RR = re.findall(r"'([^']*)'", re.search(r'var FIN_RR = \[(.*?)\];', SRC).group(1))

def roman_of(s):
    c = ord(s) - 0xAC00
    return INI_RR[c // 588] + MED_RR[(c % 588) // 28] + FIN_RR[c % 28]
def parts_of(s):
    c = ord(s) - 0xAC00
    return (c // 588, (c % 588) // 28, c % 28)

VOCAB = []
VOC_EX = {}
for line in SRC.splitlines():
    if not line.strip().startswith('{ w: '): continue
    mm = re.search(r"w: '([^']+)', r: '([^']+)', m: '([^']+)', cat: '([^']+)', lvl: ([12])(?:, emoji: '([^']*)')?(?:, ex: '([^']*)', exEn: ('[^']*'|\"[^\"]*\"))?", line)
    if not mm: continue
    VOCAB.append({'w': mm.group(1), 'r': mm.group(2), 'm': mm.group(3), 'cat': mm.group(4), 'lvl': int(mm.group(5)), 'emoji': mm.group(6) or ''})
    exen = mm.group(8) or ''
    if len(exen) >= 2 and exen[0] in ("'", '"'): exen = exen[1:-1]
    VOC_EX[mm.group(1)] = (mm.group(7) or '', exen)
VOC = {v['w']: v for v in VOCAB}
assert len(VOCAB) == 175

PHRASES = []
for line in SRC.splitlines():
    if line.strip().startswith('{ cat:'):
        mm = re.search(r"cat: '([^']+)', en: ('[^']*'|\"[^\"]*\"), pol: '([^']+)', rop: '([^']+)'", line)
        if mm: PHRASES.append({'cat': mm.group(1), 'en': mm.group(2)[1:-1], 'pol': mm.group(3), 'rop': mm.group(4)})
assert len(PHRASES) == 40
SENTS = []
for mm in re.finditer(r"\{ lvl: (\d), ko: '([^']+)', rr: '([^']+)', en: ('[^']*'|\"[^\"]*\") \}", SRC):
    SENTS.append({'lvl': int(mm.group(1)), 'ko': mm.group(2), 'rr': mm.group(3), 'en': mm.group(4)[1:-1]})
assert len(SENTS) == 48

WORD_SAY_FIX = {}
mf = re.search(r'var WORD_SAY_FIX = \{(.*?)\};', SRC, re.S)
for mm in re.finditer(r"'([^']+)': '([^']+)'", mf.group(1)):
    WORD_SAY_FIX[mm.group(1)] = mm.group(2)

def word_say(w):
    if w in WORD_SAY_FIX: return WORD_SAY_FIX[w]
    if len(w) <= 1: return VOC[w]['r']
    return '-'.join(roman_of(ch) for ch in w)

WORD_TIPS = {}
mw = re.search(r'var WORD_TIPS = \{(.*?)\n  \};', SRC, re.S)
for mm in re.finditer(r"'([^']+)': '([^']+)'", mw.group(1)):
    WORD_TIPS[mm.group(1)] = mm.group(2)

KO_FIN_TIPS = {}
mk = re.search(r'var KO_FIN_TIPS = \{(.*?)\n  \};', SRC, re.S)
for mm in re.finditer(r"'([^']+)': '([^']+)'", mk.group(1)):
    KO_FIN_TIPS[mm.group(1)] = mm.group(2)

PART_EN, PART_KO, PART_VOWEL, PART_CONS = {}, {}, set(), set()
for name, box in (('PART_EN', PART_EN), ('PART_KO', PART_KO)):
    m = re.search(r'var ' + name + r' = \{(.*?)\n  \};', SRC, re.S)
    for mm in re.finditer(r"'([^']+)': '([^']+)'", m.group(1)):
        box[mm.group(1)] = mm.group(2)
for name, box in (('PART_VOWEL', PART_VOWEL), ('PART_CONS', PART_CONS)):
    m = re.search(r'var ' + name + r' = \{(.*?)\};', SRC, re.S)
    for mm in re.finditer(r"'([^']+)': (\d+)", m.group(1)):
        box.add(mm.group(1))

# rule tables mirrored for distractor checks
CONF_C = {'ㄱ': ['ㄲ', 'ㅋ'], 'ㄲ': ['ㄱ', 'ㅋ'], 'ㅋ': ['ㄱ', 'ㄲ'], 'ㄷ': ['ㄸ', 'ㅌ'], 'ㄸ': ['ㄷ', 'ㅌ'], 'ㅌ': ['ㄷ', 'ㄸ'],
          'ㅂ': ['ㅃ', 'ㅍ'], 'ㅃ': ['ㅂ', 'ㅍ'], 'ㅍ': ['ㅂ', 'ㅃ'], 'ㅅ': ['ㅆ'], 'ㅆ': ['ㅅ'], 'ㅈ': ['ㅉ', 'ㅊ'],
          'ㅉ': ['ㅈ', 'ㅊ'], 'ㅊ': ['ㅈ', 'ㅉ'], 'ㄴ': ['ㄹ', 'ㅁ'], 'ㄹ': ['ㄴ'], 'ㅁ': ['ㄴ', 'ㅂ'], 'ㅇ': ['ㄴ', 'ㅎ'], 'ㅎ': ['ㅇ']}
CONF_V = {'ㅏ': ['ㅗ', 'ㅓ'], 'ㅓ': ['ㅏ', 'ㅗ'], 'ㅗ': ['ㅜ', 'ㅏ'], 'ㅜ': ['ㅗ', 'ㅡ'], 'ㅡ': ['ㅜ', 'ㅣ'], 'ㅣ': ['ㅡ', 'ㅔ'],
          'ㅐ': ['ㅔ', 'ㅒ', 'ㅖ'], 'ㅔ': ['ㅐ', 'ㅖ'], 'ㅒ': ['ㅐ', 'ㅖ'], 'ㅖ': ['ㅔ', 'ㅒ'], 'ㅑ': ['ㅏ', 'ㅕ'], 'ㅕ': ['ㅓ', 'ㅑ'],
          'ㅛ': ['ㅗ', 'ㅠ'], 'ㅠ': ['ㅜ', 'ㅛ'], 'ㅘ': ['ㅙ', 'ㅚ', 'ㅝ'], 'ㅙ': ['ㅘ', 'ㅚ', 'ㅞ'], 'ㅚ': ['ㅙ', 'ㅘ', 'ㅞ'],
          'ㅝ': ['ㅘ', 'ㅞ', 'ㅙ'], 'ㅞ': ['ㅙ', 'ㅚ', 'ㅝ'], 'ㅟ': ['ㅚ', 'ㅢ'], 'ㅢ': ['ㅚ', 'ㅟ', 'ㅣ']}
CONF_F = {'k': ['t', 'p', 'l'], 't': ['k', 'p', 'l'], 'p': ['k', 't', 'm'], 'n': ['m', 'ng', 't'], 'm': ['n', 'ng', 'p'], 'ng': ['n', 'm', 'k'], 'l': ['t', 'k', 'n']}

# =========================================================================
# A. DATA AUDIT
# =========================================================================
print('\n=== A. 데이터 전수 감사 (175어휘 · 자모 40 · 받침 28) ===', flush=True)
chk('A1 175어휘: 단어·로마자·뜻 중복 0', len(VOCAB) == 175 and len({v['w'] for v in VOCAB}) == 175 and len({v['r'] for v in VOCAB}) == 175 and len({v['m'] for v in VOCAB}) == 175)
chk('A2 175어휘: ex·exEn 모두 있고 ex는 .!?로 끝남', all(VOC_EX[w][0] and VOC_EX[w][1] and re.search(r'[.!?]$', VOC_EX[w][0]) for w in VOC))
mism = [v['w'] for v in VOCAB if v['w'] not in WORD_SAY_FIX and ''.join(roman_of(ch) for ch in v['w']) != v['r']]
chk('A3 로마자 일관성: 수기 분절 7개(WORD_SAY_FIX)를 뺀 168개 모두 기본 음절 로마자 조합과 정확히 일치 · 분절 7개 모두 175어휘 안',
    not mism and len(WORD_SAY_FIX) == 7 and all(w in VOC for w in WORD_SAY_FIX), (mism[:5], sorted(WORD_SAY_FIX.keys())))
chk('A3b 수기 분절 7개 단어: 하이픈 뺀 값이 r과 일치 · 분절은 하이픈 포함', all(s.replace('-', '') == VOC[w]['r'] and '-' in s for w, s in WORD_SAY_FIX.items()),
    [(w, s, VOC[w]['r']) for w, s in WORD_SAY_FIX.items() if s.replace('-', '') != VOC[w]['r'] or '-' not in s])
chk('A4 로마자 형식: 175개 모두 [a-z-]만 사용', all(re.match(r'^[a-z-]+$', v['r']) for v in VOCAB))
# vocab i18n-like checks: english meaning is ascii-ish / no Korean leftovers
chk('A5 뜻(m)에 한글 잔여 0', not any(re.search(r'[\uac00-\ud7a3]', v['m']) for v in VOCAB))
chk('A6 예문(exEn)에 한글 잔여 0 · 공백 중복 0', not any(re.search(r'[\uac00-\ud7a3]', VOC_EX[w][1]) or '  ' in VOC_EX[w][1] for w in VOC))
# v12 audit fixes
fixes = {
    "The bird sings in the tree.": '새 exEn (on→in)',
    "In summer, cold watermelon is refreshing.": '수박 exEn 자연스럽게',
    "I was a little angry because my friend was late.": '화나다 upset→angry (속상하다와 구분)',
    "I watched a drama for two whole hours on the weekend.": '드라마 exEn 관사 a',
    "They have a very warm heart.": '마음 exEn 주어·서술어 일치',
    "The robot does the cleaning for me.": '로봇 exEn 자연스럽게',
    "My favorite side dish came with school lunch today.": '급식 exEn 자연스럽게',
    "There are pretty stones by the sea.": '돌 exEn at→by the sea',
    "A dark road at night is scary.": '무섭다 exEn 관사·어순',
    "The puppy runs around the playground.": '뛰다 exEn 운동장 뉘앙스',
}
chk('A7 v12 예문·뜻 감사 수정 10건 반영', all(v in SRC for v in fixes), [k for k in fixes if k not in SRC])
old_bad = ["sings on the tree", "cool watermelon is nice", "I was a little upset because my friend was late",
           "I watched drama for two whole hours", "They are a very warm-hearted person.", "The robot cleans instead of me.",
           "was served at school lunch", "stones at the sea", "Dark night roads are scary.", "The puppy runs in the field.",
           "m: 'to see / look'"]
chk('A8 예전 어색한 문장 잔여 0', not any(x in SRC for x in old_bad), [x for x in old_bad if x in SRC])
chk('A9 보다 뜻 = "to see / to watch"', VOC['보다']['m'] == 'to see / to watch', VOC['보다']['m'])
# jamo romanization = RR tables
chk('A10 자음 19 로마자 = INI_RR 순서와 일치 · tip 전부 10자+', all(c['rr'] == INI_RR[c['io']] and len(c['tip']) >= 10 for c in CONS))
chk('A11 모음 21 로마자 = MED_RR 순서와 일치 · tip 전부 5자+', all(v['rr'] == MED_RR[v['io']] and len(v['tip']) >= 5 for v in VOWELS))
chk('A12 받침 28 로마자 = FIN_RR 순서와 일치', all(f['rr'] == FIN_RR[f['io']] for f in FINALS))
FIN_CH = {'': 0, 'ㄱ': 1, 'ㄲ': 2, 'ㄳ': 3, 'ㄴ': 4, 'ㄵ': 5, 'ㄶ': 6, 'ㄷ': 7, 'ㄹ': 8, 'ㄺ': 9, 'ㄻ': 10, 'ㄼ': 11, 'ㄽ': 12,
          'ㄾ': 13, 'ㄿ': 14, 'ㅀ': 15, 'ㅁ': 16, 'ㅂ': 17, 'ㅄ': 18, 'ㅅ': 19, 'ㅆ': 20, 'ㅇ': 21, 'ㅈ': 22, 'ㅊ': 23, 'ㅋ': 24, 'ㅌ': 25, 'ㅍ': 26, 'ㅎ': 27}
bad_fin = []
for f in FINALS:
    if f['grp'] == 'none' or not f['ex']: continue
    w = f['ex']['w']
    if not any('\uac00' <= ch <= '\ud7a3' and parts_of(ch)[2] == FIN_CH[f['ch']] for ch in w):
        bad_fin.append((f['ch'], w))
chk('A13 받침 27 예시 단어가 모두 그 받침을 실제로 가짐 (v11 외곽 오류 교정)', not bad_fin, bad_fin)
chk('A14 ㄽ 예시 = 외곬 (oegol, a one-way path)', any(f['ch'] == 'ㄽ' and f['ex']['w'] == '외곬' and f['ex']['r'] == 'oegol' for f in FINALS))
chk('A15 받침 예시 단어 로마자·뜻 비어 있지 않음', all(f['ex']['r'] and f['ex']['m'] for f in FINALS if f['grp'] != 'none'))
# v12 dictionaries
chk('A16 WORD_TIPS %d개 모두 175어휘 안 · 모든 팁이 wordSay와 같은 발음으로 시작' % len(WORD_TIPS),
    len(WORD_TIPS) >= 60 and all(w in VOC and t.startswith(word_say(w) + ' — ') for w, t in WORD_TIPS.items()),
    [w for w, t in WORD_TIPS.items() if w not in VOC or not t.startswith(word_say(w) + ' — ')][:5])
chk('A17 WORD_TIPS 67개 모두 12자+ · 중복 문구 0', all(len(t) >= 12 for t in WORD_TIPS.values()) and len(set(WORD_TIPS.values())) == len(WORD_TIPS))
chk('A18 KO_FIN_TIPS 27개 받침 전부(빈 칸 제외) 한국어 해설', set(KO_FIN_TIPS.keys()) == {f['ch'] for f in FINALS if f['grp'] != 'none'} and all(len(t) >= 10 for t in KO_FIN_TIPS.values()))
chk('A19 조사 설명 PART_EN/PART_KO %d개 키 일치 · 빈 값 0' % len(PART_EN),
    set(PART_EN.keys()) == set(PART_KO.keys()) and len(PART_EN) >= 18 and all(PART_EN[k].strip() and PART_KO[k].strip() for k in PART_EN))
chk('A20 조사 목록에 동사 어미(고·서·야·요) 없음', not ({'고', '서', '야', '요'} & set(PART_EN.keys())))
chk('A21 PART_VOWEL/PART_CONS 가 조사 목록 안에 있고 서로 겹치지 않음',
    PART_VOWEL <= set(PART_EN) and PART_CONS <= set(PART_EN) and not (PART_VOWEL & PART_CONS))
chk('A22 숙제 로마자 수정 유지 (sukje)', VOC['숙제']['r'] == 'sukje')
chk('A23 문장 48·문구 40 개수 유지 + 문장 물음표/영문 일치', len(SENTS) == 48 and len(PHRASES) == 40 and all(s['ko'].endswith('?') == s['en'].endswith('?') for s in SENTS))

# =========================================================================
# B + C in Playwright
# =========================================================================
def launch(pw):
    for attempt in range(15):
        try:
            return pw.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-zygote', '--renderer-process-limit=1'])
        except Exception as e:
            print('launch retry', attempt, str(e)[:60], flush=True); time.sleep(4)
    raise RuntimeError('launch failed')

def new_page(browser, w=390, h=844, scheme='light', sw='block'):
    for attempt in range(8):
        try:
            ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1, color_scheme=scheme, service_workers=sw)
            pg = ctx.new_page()
            pg.set_default_timeout(15000)
            pg.on('console', lambda m: errors.append(('console', m.text)) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errors.append(('pageerror', str(e))))
            return ctx, pg
        except Exception as e:
            print('ctx retry', attempt, str(e)[:60], flush=True); time.sleep(2)
    raise RuntimeError('ctx failed')

def enter(pg):
    pg.goto(URL, wait_until='load')
    try:
        pg.wait_for_function("() => { const e = document.getElementById('spStart'); return e && !!e.offsetParent; }", timeout=6000)
    except Exception:
        pass
    pg.wait_for_timeout(120)
    for _ in range(4):
        try:
            if pg.evaluate("() => { const t = document.getElementById('titleScreen'); return t && getComputedStyle(t).display !== 'none' && !t.classList.contains('out'); }"):
                pg.evaluate("() => { const b = document.getElementById('spStart'); if (b) b.click(); }")
        except Exception:
            pass
        try:
            pg.wait_for_function("() => { const t = document.getElementById('titleScreen'); return !t || getComputedStyle(t).display === 'none'; }", timeout=1600)
            break
        except Exception:
            pg.wait_for_timeout(200)
    pg.wait_for_timeout(180)

PART_SET = set(PART_EN.keys())
def expected(qt, prompt, emoji, opts):
    qt = qt.replace('WEAK REVIEW · ', '').strip()
    if qt == 'SOUND → HANGUL':
        for o in opts:
            if roman_of(o) == prompt: return o
        return None
    if qt == 'JAMO → SYLLABLE':
        ps = [x.strip() for x in prompt.split(' + ')]
        c, v = ps[0], ps[1]
        f = ps[2] if len(ps) > 2 else ''
        ci = [x['io'] for x in CONS if x['ch'] == c][0]; vi = [x['io'] for x in VOWELS if x['ch'] == v][0]
        fi = FIN_CH[f]
        return chr(0xAC00 + (ci * 21 + vi) * 28 + fi)
    if qt == 'VOWEL BUILDING':
        ps = tuple(x.strip() for x in prompt.split(' + '))
        return VOW_FORM.get(ps)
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
        for s in SENTS:
            toks = s['ko'].split(' ')
            for i, tk in enumerate(toks):
                bare = re.sub(r'[.?!]', '', tk)
                pm = re.search(r'[.?!]$', tk); pm = pm.group(0) if pm else ''
                for v in VOCAB:
                    w = v['w']
                    if bare.startswith(w):
                        suf = bare[len(w):]
                        if suf == '' or suf in PART_SET:
                            if ' '.join(toks[:i] + ['_____' + suf + pm] + toks[i + 1:]) == prompt:
                                return bare
        return None
    return None

KO_QT = {'소리 → 한글': 'SOUND → HANGUL', '뜻 → 문장': 'MEANING → PHRASE', '한글 → 뜻': 'KOREAN → MEANING',
         '자모 → 음절': 'JAMO → SYLLABLE', '모음 만들기': 'VOWEL BUILDING', '받침 소리': 'BATCHIM SOUND',
         '그림 → 단어': 'PICTURE → WORD', '단어 → 뜻': 'KOREAN → MEANING', '뜻 → 단어': 'MEANING → KOREAN',
         '빈칸 채우기': 'FILL THE BLANK'}
def solve(pg):
    qt = pg.inner_text('#qType').replace('WEAK REVIEW · ', '').replace('약점 복습 · ', '').strip()
    qt = KO_QT.get(qt, qt)
    prompt = pg.inner_text('#qWord') if pg.is_visible('#qWord') else ''
    emoji = pg.inner_text('#qEmoji') if pg.is_visible('#qEmoji') else ''
    opts = pg.evaluate("() => Array.from(document.querySelectorAll('#qOpts .opt .ot')).map(e => (e.childNodes[0] && e.childNodes[0].textContent || '').trim())")
    exp = expected(qt, prompt.strip(), emoji.strip(), opts)
    idx = opts.index(exp) if (exp is not None and exp in opts) else None
    return qt, prompt.strip(), emoji.strip(), opts, idx

stats = {'kind': {}, 'samples': []}

def run_quiz_pass(pg, tag, wrong_first=False):
    """Play stage 1..4 once, collecting question records with explanations."""
    out = []
    pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(280)
    for stage in range(4):
        pg.locator('#qStages .stagecard').nth(stage).click(); pg.wait_for_timeout(80)
        pg.click('#qStartBtn'); pg.wait_for_timeout(280)
        for qi in range(10):
            qt, prompt, emoji, opts, idx = solve(pg)
            pick_idx = idx if idx is not None else 0
            if wrong_first and qi == 0 and len(opts) > 1:
                pick_idx = (idx + 1) % len(opts) if idx is not None else 1
            if idx is None:
                print('  !! solver failed:', tag, stage + 1, qt, repr(prompt), opts, flush=True)
            pg.locator('#qOpts .opt').nth(pick_idx).click(); pg.wait_for_timeout(110)
            tip = pg.inner_text('#qTipText') if pg.is_visible('#qTip') else ''
            why_vis = pg.is_visible('#qWhy')
            why = pg.inner_text('#qWhy') if why_vis else ''
            fb = pg.inner_text('#qFb') if pg.is_visible('#qFb') else ''
            out.append({'stage': stage + 1, 'i': qi, 'qt': qt, 'prompt': prompt, 'emoji': emoji, 'opts': opts,
                        'idx': idx, 'picked': pick_idx, 'tip': tip, 'why': why, 'why_vis': why_vis, 'fb': fb,
                        'spk': pg.is_visible('#qTipSpk'), 'lang': tag})
            pg.click('#qNextBtn'); pg.wait_for_timeout(90)
        pg.wait_for_timeout(300)
        if stage < 3:
            pg.click('#qAgainBtn'); pg.wait_for_timeout(250)
        else:
            pg.click('#qAgainBtn'); pg.wait_for_timeout(250)
    return out

with sync_playwright() as pw:
    browser = launch(pw)

    print('\n=== B. 문제·해설 품질 — 4단계 퀴즈 반복 풀이 ===', flush=True)
    ctx, pg = new_page(browser)
    enter(pg)
    allq = []
    for rep in range(3):
        enter(pg)
        allq += run_quiz_pass(pg, 'en-%d' % rep, wrong_first=(rep == 0))
    print('  collected', len(allq), 'questions', flush=True)
    kinds = {}
    for q in allq: kinds[q['qt']] = kinds.get(q['qt'], 0) + 1
    print('  kinds:', kinds, flush=True)
    need_kinds = ['SOUND → HANGUL', 'JAMO → SYLLABLE', 'VOWEL BUILDING', 'BATCHIM SOUND', 'PICTURE → WORD',
                  'KOREAN → MEANING', 'MEANING → KOREAN', 'FILL THE BLANK', 'MEANING → PHRASE']
    chk('B1 9종 문항 모두 등장 (%s)' % len(kinds), all(k in kinds for k in need_kinds), kinds)

    def is_word_q(q):
        return q['qt'] in ('PICTURE → WORD', 'MEANING → KOREAN') or (q['qt'] == 'KOREAN → MEANING' and q['prompt'] in VOC)
    n_solved = sum(1 for q in allq if q['idx'] is not None)
    chk('B2 정답 판정 가능(해설·보기 일관) %d/%d' % (n_solved, len(allq)), n_solved == len(allq), [q for q in allq if q['idx'] is None][:2])
    chk('B3 모든 문항 해설 20자+ (최소 %d자)' % min(len(q['tip']) for q in allq), all(len(q['tip']) >= 20 for q in allq),
        sorted((len(q['tip']), q['qt']) for q in allq)[:3])
    why_kinds = {'SOUND → HANGUL', 'JAMO → SYLLABLE', 'VOWEL BUILDING', 'BATCHIM SOUND', 'FILL THE BLANK'}
    bad_why = [q['qt'] for q in allq if (q['qt'] in why_kinds) != bool(q['why_vis']) or (q['qt'] in why_kinds and len(q['why']) < 10)]
    chk('B4 소리 원리 박스(#qWhy): 소리·조합·모음·받침·빈칸 문항에 뜨고 단어·문구 문항엔 숨김', not bad_why, bad_why[:5])
    # why content examples
    why_samples = {q['qt']: q['why'] for q in allq if q['why_vis']}
    bwhys = [q['why'] for q in allq if q['qt'] == 'FILL THE BLANK']
    chk('B5 소리 원리 문구가 유형별로 구체적 (Sound rule / Read the blocks / Two vowels glide / Batchim rule / Particle clue)',
        ('Sound rule' in why_samples.get('SOUND → HANGUL', '') and 'Read the blocks' in why_samples.get('JAMO → SYLLABLE', '')
         and 'Two vowels glide' in why_samples.get('VOWEL BUILDING', '') and 'Batchim rule' in why_samples.get('BATCHIM SOUND', '')
         and any('Particle clue' in w for w in bwhys) and all(w.strip() for w in bwhys)), (why_samples, bwhys[:3]))
    chk('B6 받침 소리 문항: 받침 설명 + 일곱 소리 규칙(k · n · t · l · m · p · ng) + 예시 단어',
        all(('optional' in q['why'] or 'seven stops' in q['why']) and re.search(r'— [가-힣]+ \([a-z-]+, ', q['tip']) for q in allq if q['qt'] == 'BATCHIM SOUND'),
        [q['tip'] for q in allq if q['qt'] == 'BATCHIM SOUND'][:2])
    # word question tips: breakdown + example + WORD_TIPS
    wq = [q for q in allq if is_word_q(q)]
    wq_ok = 0; wq_tipd = 0
    for q in wq:
        w = q['prompt'] if q['qt'] == 'KOREAN → MEANING' else (q['opts'][q['idx']] if q['idx'] is not None else None)
        if q['qt'] == 'PICTURE → WORD': w = q['opts'][q['idx']]
        if not w or w not in VOC: continue
        ex_ko, ex_en = VOC_EX[w]
        ok = (w + ' (' + word_say(w) + ') = ' + VOC[w]['m']) in q['tip'] and (w + ' = ') in q['tip'] and ex_ko in q['tip'] and ex_en in q['tip']
        if ok: wq_ok += 1
        if w in WORD_TIPS and WORD_TIPS[w] in q['tip']: wq_tipd += 1
    chk('B7 단어 문항 해설: 뜻 + 분절 발음 + 자모 분해(word = ...) + 예문/번역 포함 (%d/%d)' % (wq_ok, len(wq)), wq_ok == len(wq), len(wq))
    wq_in_dict = [q for q in wq if (q['prompt'] if q['qt'] == 'KOREAN → MEANING' else (q['opts'][q['idx']] if q['idx'] is not None else '')) in WORD_TIPS]
    chk('B8 WORD_TIPS 발음 팁이 해당 단어 해설에 붙음 (%d문항)' % len(wq_in_dict), len(wq_in_dict) > 0 and wq_tipd == len(wq_in_dict), (wq_tipd, len(wq_in_dict)))
    # sound question tips include breakdown & e.g. example where available
    sq = [q for q in allq if q['qt'] == 'SOUND → HANGUL']
    b9_bad = [(q['prompt'], q['tip'][:160]) for q in sq if not (re.search(r'= [a-z]+ \([ㄱ-ㅣ]( \+ [ㄱ-ㅣ])+\)', q['tip']) and q['tip'].count(':') >= 2)]
    chk('B9 SOUND 문항 해설: "가 = ga (ㄱ + ㅏ)" 분해 + 자모 팁 2개+ + (가능하면) 예시 단어',
        not b9_bad and any('e.g. ' in q['tip'] for q in sq), b9_bad[:4])
    bq = [q for q in allq if q['qt'] == 'JAMO → SYLLABLE']
    chk('B10 JAMO→SYLLABLE 해설: "찹 = ㅊ + ㅏ + ㅂ (chap)" 분해 + 첫소리·모음·받침 팁',
        all(re.match(r'^[가-힣] = ' + re.escape(q['prompt']) + r' \([a-z]+\)', q['tip']) for q in bq) and all(q['tip'].count(':') >= 2 for q in bq), [q['tip'] for q in bq[:2]])
    vq = [q for q in allq if q['qt'] == 'VOWEL BUILDING']
    chk('B11 VOWEL BUILDING 해설: ㅘ = ㅗ + ㅏ — 발음 설명', all(re.search(r'^[ㅏ-ㅣ] = [ㅏ-ㅣ] \+ [ㅏ-ㅣ] — .{6,}', q['tip']) for q in vq), [q['tip'] for q in vq[:2]])

    # blank questions: same suffix, grammatical agreement, particle note, same-category distractors
    bl = [q for q in allq if q['qt'] == 'FILL THE BLANK']
    def blank_check(q):
        ans = q['opts'][q['idx']] if q['idx'] is not None else None
        if not ans: return False, 'no ans'
        base = None
        for w in VOC:
            if ans.startswith(w) and (ans[len(w):] == '' or ans[len(w):] in PART_SET):
                if base is None or len(w) > len(base): base = w
        if not base: return False, 'no base ' + ans
        suf = ans[len(base):]
        if not all(o.endswith(suf) and len(o) > len(suf) for o in q['opts']):
            return False, 'suffix mismatch ' + str(q['opts'])
        if ('_____' + suf) not in q['prompt']:
            return False, 'blank prompt ' + q['prompt']
        # grammatical agreement
        if suf in PART_VOWEL or suf in PART_CONS:
            for o in q['opts']:
                w = o[:len(o) - len(suf)] if suf else o
                if w not in VOC: return False, 'opt not vocab ' + o
                last = parts_of(w[-1])[2]
                if suf in PART_VOWEL and last != 0: return False, 'vowel suf after batchim ' + o
                if suf in PART_CONS and last == 0: return False, 'cons suf after vowel ' + o
        # particle note in tip + why
        if suf:
            if (suf + ': ') not in q['tip'] or (PART_EN[suf][:16] not in q['tip']): return False, 'particle tip missing ' + suf
            if ('Particle clue: ' + suf) not in q['why']: return False, 'particle why missing ' + suf
        # category coherence
        cat = VOC[base]['cat']
        same_cat = sum(1 for o in q['opts'] if o != ans and (o[:len(o)-len(suf)] if suf else o) in VOC and VOC[o[:len(o)-len(suf)] if suf else o]['cat'] == cat)
        return same_cat >= 2, ('same_cat=%d' % same_cat)
    bc = [blank_check(q) for q in bl]
    print('  blank samples:', [(q['prompt'], q['opts'], bc[i][1]) for i, q in enumerate(bl[:3])], flush=True)
    chk('B12 FILL THE BLANK %d문항: 보기 모두 같은 조사 꼴 + 조사 문법 일치(받침 유무) + 조사 설명' % len(bl), len(bl) > 0 and all(ok for ok, _ in bc), [b for b in bc if not b[0]][:3])
    chk('B13 FILL THE BLANK: 방해지 ≥2개가 같은 주제(같은 카테고리) 어휘', all(ok for ok, _ in bc), [b for b in bc if not b[0]][:3])

    # distractor quality per kind
    def sound_near(q):
        ans = q['opts'][q['idx']]
        ci, vi, fi = parts_of(ans)
        tC = CONS[ci]['ch']; tV = VOWELS[vi]['ch']
        n = 0
        for o in q['opts']:
            if o == ans: continue
            oi, ov, of = parts_of(o)
            oc = CONS[oi]['ch']; ovv = VOWELS[ov]['ch']
            sameF = of == fi
            if (sameF and oc == tC and ovv in CONF_V.get(tV, [])) or (sameF and ovv == tV and oc in CONF_C.get(tC, [])) or (sameF and (ovv == tV or oc == tC)):
                n += 1
        return n
    nears = []
    unique_r = True
    for q in sq:
        if q['idx'] is None: continue
        rs = [roman_of(o) for o in q['opts']]
        if len(set(rs)) != 4: unique_r = False
        nears.append(sound_near(q))
    song_ok = unique_r and all(x >= 2 for x in nears) if nears else False
    print('  sound near counts:', sorted(set(nears)), 'avg', round(sum(nears) / max(1, len(nears)), 2), flush=True)
    chk('B14 SOUND 방해지: 로마자 4개 모두 다름 · 문항마다 비슷한 소리(같은 첫소리/같은 모음/혼동 자모) 방해지 ≥2개 (평균 %.1f)' % (sum(nears) / max(1, len(nears))), song_ok, (unique_r, sorted(nears)[:5]))
    # build: options differ by one jamo
    b1 = []
    for q in bq:
        if q['idx'] is None: continue
        ans = q['opts'][q['idx']]; a = parts_of(ans)
        c1 = 0
        for o in q['opts']:
            if o == ans: continue
            b = parts_of(o)
            if sum(1 for x, y in zip(a, b) if x != y) == 1: c1 += 1
        b1.append(c1)
    chk('B15 JAMO→SYLLABLE 방해지: 모두 정답과 자모 1개만 다른 음절 (%s)' % sorted(set(b1)), b1 and all(x == 3 for x in b1), sorted(b1))
    # vform: compound distractors
    vcomp = []
    for q in vq:
        if q['idx'] is None: continue
        comp = {v['ch'] for v in VOWELS if v['grp'] == 'compound'}
        n = sum(1 for o in q['opts'] if o != q['opts'][q['idx']] and o in comp)
        vcomp.append(n)
    chk('B16 VOWEL BUILDING 방해지: 복모음 우선 (복모음 방해지 최소 %s개)' % (min(vcomp) if vcomp else '-'), bool(vcomp) and min(vcomp) >= 1, vcomp)
    # final: confusable sounds + unique
    fq = [q for q in allq if q['qt'] == 'BATCHIM SOUND']
    f_ok = True; f_near = []
    for q in fq:
        if q['idx'] is None: continue
        ans = q['opts'][q['idx']]
        if len(set(q['opts'])) != 4 or not set(q['opts']) <= set(CONF_F) | {ans}: f_ok = False
        n = sum(1 for o in q['opts'] if o != ans and o in CONF_F[ans])
        f_near.append(n)
        # hint: prompt sub says say ...
        # (collected via prompt)
    chk('B17 BATCHIM SOUND 방해지: 일곱 소리 중 중복 0 · 헷갈리는 소리(k↔t, n↔m·ng 등) 방해지 ≥2개 (%s)' % sorted(set(f_near)), fq and f_ok and all(x >= 2 for x in f_near), (f_ok, f_near))
    # word/pic/phrase category coherence
    def cat_coherence(q, kind):
        ans_w = None
        if kind == 'pic': ans_w = q['opts'][q['idx']]
        elif kind == 'w2m': ans_w = q['prompt'] if q['prompt'] in VOC else None
        elif kind == 'm2w': ans_w = q['opts'][q['idx']]
        if not ans_w or ans_w not in VOC: return None
        cat = VOC[ans_w]['cat']
        if kind == 'w2m':
            n = sum(1 for o in q['opts'] if o != VOC[ans_w]['m'] and any(v['m'] == o and v['cat'] == cat for v in VOCAB))
        else:
            n = sum(1 for o in q['opts'] if o != ans_w and o in VOC and VOC[o]['cat'] == cat)
        return n
    for kind, label in (('pic', 'PICTURE → WORD'), ('w2m', 'KOREAN → MEANING(vocab)'), ('m2w', 'MEANING → KOREAN')):
        qs = []
        for q in allq:
            if kind == 'pic' and q['qt'] == 'PICTURE → WORD': qs.append(q)
            if kind == 'w2m' and q['qt'] == 'KOREAN → MEANING' and q['prompt'] in VOC: qs.append(q)
            if kind == 'm2w' and q['qt'] == 'MEANING → KOREAN': qs.append(q)
        vals = [cat_coherence(q, kind) for q in qs if q['idx'] is not None]
        vals = [v for v in vals if v is not None]
        chk('B18 %s 방해지: 같은 주제(distractor ≥2개) 비율 100%% (%d문항, 최소 %s)' % (label, len(vals), min(vals) if vals else '-'),
            vals and all(v >= 2 for v in vals), sorted(vals)[:5])
    # phrase: same category distractors
    pq = [q for q in allq if q['qt'] in ('MEANING → PHRASE',) or (q['qt'] == 'KOREAN → MEANING' and q['prompt'] not in VOC)]
    pvals = []
    for q in pq:
        if q['idx'] is None: continue
        if q['qt'] == 'MEANING → PHRASE':
            ans = q['opts'][q['idx']]; cat = [p['cat'] for p in PHRASES if p['pol'] == ans][0]
            n = sum(1 for o in q['opts'] if o != ans and any(p['pol'] == o and p['cat'] == cat for p in PHRASES))
        else:
            ans = q['opts'][q['idx']]; cat = [p['cat'] for p in PHRASES if p['pol'] == q['prompt']][0]
            n = sum(1 for o in q['opts'] if o != ans and any(p['en'] == o and p['cat'] == cat for p in PHRASES))
        pvals.append(n)
    chk('B19 MEANING ↔ PHRASE 방해지: 같은 상황(greet/food/shop/drama) 문구 ≥2개 (%d문항, 최소 %s)' % (len(pvals), min(pvals) if pvals else '-'),
        pvals and all(v >= 2 for v in pvals), sorted(pvals)[:5])
    # wrong feedback: you picked
    wrongs = [q for q in allq if q['idx'] is not None and q['picked'] != q['idx']]
    chk('B20 오답 피드백: 정답·로마자 + "(you picked …)" 표시 (%d문항)' % len(wrongs),
        len(wrongs) > 0 and all('you picked ' + q['opts'][q['picked']] in q['fb'] for q in wrongs), [q['fb'] for q in wrongs[:2]])
    # example speaker present for reading kinds
    chk('B21 읽기 문항(단어·받침·빈칸·문구) 해설에 🔊 예문 듣기 버튼', all(q['spk'] for q in allq if q['qt'] in ('PICTURE → WORD', 'MEANING → KOREAN', 'BATCHIM SOUND', 'FILL THE BLANK', 'MEANING → PHRASE') or (q['qt'] == 'KOREAN → MEANING')))
    chk('B22 소리·모음 문항은 예문 없음 → 🔊 숨김 (조합 문항은 완성 음절 소리 제공)', all(not q['spk'] for q in allq if q['qt'] in ('SOUND → HANGUL', 'VOWEL BUILDING')) and all(q['spk'] for q in allq if q['qt'] == 'JAMO → SYLLABLE'))

    # KO mode: explanation should switch to Korean
    enter(pg)
    pg.locator('.lh-top .langbtn[data-lang="ko"]').click(); pg.wait_for_timeout(300)
    koq = run_quiz_pass(pg, 'ko', wrong_first=True)
    ko_kinds = {}
    for q in koq: ko_kinds[q['qt']] = ko_kinds.get(q['qt'], 0) + 1
    print('  ko kinds:', ko_kinds, flush=True)
    def has_hangul(s): return bool(re.search(r'[\uac00-\ud7a3]', s))
    ko_why = [q for q in koq if q['why_vis']]
    chk('B23 KO 퀴즈: 소리 원리 박스 한국어 ("소리 원리"·"읽는 순서"·"받침 규칙"·"조사 힌트")',
        any('소리 원리' in q['why'] for q in ko_why) and any('읽는 순서' in q['why'] for q in ko_why) and any('받침 규칙' in q['why'] for q in ko_why) and any('조사 힌트' in q['why'] for q in ko_why),
        {q['qt']: q['why'][:40] for q in ko_why[:6]})
    ko_final = [q for q in koq if q['qt'] == 'BATCHIM SOUND']
    chk('B24 KO 받침 해설: 한국어 받침 규칙(KO_FIN_TIPS) 사용 (%d문항)' % len(ko_final), ko_final and all('받침' in q['tip'] for q in ko_final), [q['tip'][:40] for q in ko_final[:2]])
    ko_blank = [q for q in koq if q['qt'] == 'FILL THE BLANK']
    def ko_blank_ok(q):
        suf = q['opts'][q['idx']][-2:] if q['idx'] is not None else ''
        hit = [s for s in PART_KO if ('_____' + s) in q['prompt']]
        if hit:
            s0 = max(hit, key=len)
            return (s0 + ': ') in q['tip'] and PART_KO[s0][:8] in q['tip']
        return len(q['tip']) > 20
    chk('B25 KO 빈칸 해설: 한국어 조사 설명 포함 (%d문항)' % len(ko_blank), ko_blank and all(ko_blank_ok(q) for q in ko_blank), [q['tip'][-70:] for q in ko_blank[:2]])
    ko_wrong = [q for q in koq if q['idx'] is not None and q['picked'] != q['idx']]
    chk('B26 KO 오답 피드백: "(고른 답: …)" 표시', len(ko_wrong) > 0 and all('고른 답: ' + q['opts'][q['picked']] in q['fb'] for q in ko_wrong), [q['fb'] for q in ko_wrong[:2]])
    pg.screenshot(path=str(SHOTS / 'quality-01-ko-quiz-tip.jpg'), type='jpeg', quality=72)
    # switch back to EN for rest
    ctx.close()

    # =====================================================================
    # C. UI POLISH (light + dark + 3 viewports)
    # =====================================================================
    print('\n=== C. UI 폴리시 — 넘침 0 · 터치 44px+ · 대비 4.5:1+ · 타이포 위계 ===', flush=True)
    MEASURE = """() => {
      const de = document.documentElement;
      const vis = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 1 && r.height > 1; };
      let worst = 0, worstEl = '';
      for (const e of document.querySelectorAll('body *')) {
        if (!vis(e)) continue;
        const r = e.getBoundingClientRect();
        if (e.closest('.wchips, .filters, .chips, .bdsheet-words, .wlink-chips')) continue;   // intentional horizontal scroll / chip flow
        if (e.tagName === 'IMG' || e.tagName === 'SVG') continue;
        if (r.right > innerWidth + 1.5) { const d = r.right - innerWidth; if (d > worst) { worst = d; worstEl = (e.id ? '#' + e.id : '') + '.' + String(e.className).slice(0, 40); } }
      }
      return { docOver: de.scrollWidth - innerWidth, worst: Math.round(worst * 10) / 10, worstEl };
    }"""
    TOUCH = """(sels) => { const out = {}; for (const sel of sels) { const els = [...document.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 1 && r.height > 1; }); out[sel] = els.length ? Math.round(Math.min(...els.map(e => e.getBoundingClientRect().height)) * 10) / 10 : null; } return out; }"""
    TOKENS = """() => { const cs = getComputedStyle(document.documentElement); const p = n => cs.getPropertyValue(n).trim(); return { ink3: p('--ink-3'), ink2: p('--ink-2'), card: p('--card'), paper: p('--paper'), paper2: p('--paper-2'), persimmon: p('--persimmon'), persimmonInk: p('--persimmon-ink'), onPrimary: p('--on-primary'), good: p('--good'), goodBg: p('--good-bg'), bad: p('--bad'), badBg: p('--bad-bg') }; }"""
    TYPO = """() => { const fs = s => { const e = document.querySelector(s); return e ? parseFloat(getComputedStyle(e).fontSize) : 0; }; const h = s => { const e = document.querySelector(s); return e ? e.getBoundingClientRect().height : 0; }; return { title: fs('.bd-title'), lead: fs('.bd-lead'), total: fs('.bd-ovtx>b'), legend: fs('.bd-legend span'), bdi: fs('.bditem .bdi-ch'), bdword: fs('.bdword .bdw-tx b'), sheetTip: fs('.bdsheet-tip'), glyph: fs('.bdsheet-glyph'), optMin: Math.min(...[...document.querySelectorAll('#qOpts .opt')].map(e => e.getBoundingClientRect().height).concat([999])), optH: h('.opt') }; }"""
    def lum(hexc):
        hexc = hexc.lstrip('#'); r, g, b = [int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return .2126 * f(r) + .7152 * f(g) + .0722 * f(b)
    def cr(a, b):
        la, lb = lum(a), lum(b); hi, lo = max(la, lb), min(la, lb); return (hi + .05) / (lo + .05)

    ov_all = True
    for scheme in ('light', 'dark'):
        ctx, pg = new_page(browser, 390, 844, scheme)
        enter(pg)
        T = pg.evaluate(TOKENS)
        pairs = {'ink3/card': (T['ink3'], T['card']), 'ink3/paper': (T['ink3'], T['paper']), 'ink3/paper2': (T['ink3'], T['paper2']),
                 'ink2/card': (T['ink2'], T['card']), 'persimmonInk/card': (T['persimmonInk'], T['card']),
                 'onPrimary/persimmon': (T['onPrimary'], T['persimmon']), 'good/goodBg': (T['good'], T['goodBg']), 'bad/badBg': (T['bad'], T['badBg'])}
        ratios = {k: round(cr(a, b), 2) for k, (a, b) in pairs.items()}
        chk('C1 %s 대비 4.5:1+ (%s)' % (scheme, ratios), all(v >= 4.5 for v in ratios.values()), ratios)
        # home overflow
        m = pg.evaluate(MEASURE); chk('C2 %s 390×844 home 넘침 0' % scheme, m['docOver'] <= 0 and m['worst'] <= 1, m)
        pg.click('#homeMastery'); pg.wait_for_timeout(320)
        m = pg.evaluate(MEASURE); chk('C3 %s 390×844 board 넘침 0' % scheme, m['docOver'] <= 0 and m['worst'] <= 1, m)
        tp = pg.evaluate(TYPO)
        chk('C4 %s 보드 타이포 위계 (제목 %.0f / 리드 %.1f / 총계 %.0f / 범례 %.1f / 자모 %.0f / 단어 %.0f)' % (scheme, tp['title'], tp['lead'], tp['total'], tp['legend'], tp['bdi'], tp['bdword']),
            tp['title'] >= 24 and tp['lead'] >= 12 and tp['total'] >= 13 and tp['legend'] >= 10.5 and tp['bdi'] >= 20 and tp['bdword'] >= 14, tp)
        t = pg.evaluate(TOUCH, ['.bd-back', '#bdReviewAll', '#bdPdfWeak', '.bdg', '#bdStatus button', '.bditem', '.bdword'])
        chk('C5 %s 보드 터치 ≥44px' % scheme, all(v is not None and v >= 43.5 for v in t.values()), t)
        pg.click('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]'); pg.wait_for_timeout(280)
        t = pg.evaluate(TOUCH, ['#bdSheetClose', '.bdsheet-acts .btn', '.bdsheet-words button'])
        chk('C6 %s 자모 시트 터치 ≥44px' % scheme, all(v is not None and v >= 43.5 for v in t.values()), t)
        tp2 = pg.evaluate("() => ({ tip: parseFloat(getComputedStyle(document.querySelector('.bdsheet-tip')).fontSize), glyph: parseFloat(getComputedStyle(document.querySelector('.bdsheet-glyph')).fontSize), st: parseFloat(getComputedStyle(document.querySelector('.bdsheet-st')).fontSize) })")
        chk('C7 %s 시트 타이포 위계 (글자 %.0f / 설명 %.1f / 상태 %.1f)' % (scheme, tp2['glyph'], tp2['tip'], tp2['st']), tp2['glyph'] >= 34 and tp2['tip'] >= 12.5 and tp2['st'] >= 11.5, tp2)
        m = pg.evaluate(MEASURE); chk('C8 %s 390×844 자모 시트 넘침 0' % scheme, m['docOver'] <= 0 and m['worst'] <= 1, m)
        if scheme == 'light':
            pg.screenshot(path=str(SHOTS / 'quality-02-sheet-jamo.jpg'), type='jpeg', quality=72)
        pg.click('#bdSheetClose'); pg.wait_for_timeout(200)
        pg.click('#bdItems .bdword[data-key="고양이"]'); pg.wait_for_timeout(280)
        t = pg.evaluate(TOUCH, ['#bdExSpk'])
        chk('C9 %s 단어 시트 예문 🔊 44px+' % scheme, t['#bdExSpk'] is not None and t['#bdExSpk'] >= 43.5, t)
        m = pg.evaluate(MEASURE); chk('C10 %s 390×844 단어 시트 넘침 0' % scheme, m['docOver'] <= 0 and m['worst'] <= 1, m)
        pg.click('#bdSheetClose'); pg.wait_for_timeout(200)
        # quiz
        pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(240)
        t = pg.evaluate(TOUCH, ['#qStartBtn', '.stagecard', '#weakStartBtn', '.langtoggle button'])
        chk('C11 %s 퀴즈 시작 터치 ≥44px' % scheme, all(v is not None and v >= 43.5 for v in t.values()), t)
        pg.click('#qStartBtn'); pg.wait_for_timeout(280)
        pg.locator('#qOpts .opt').nth(0).click(); pg.wait_for_timeout(160)
        for _ in range(6):
            if pg.is_visible('#qTipSpk'): break
            if pg.is_visible('#qNextBtn'):
                pg.click('#qNextBtn'); pg.wait_for_timeout(120)
                pg.locator('#qOpts .opt').nth(0).click(); pg.wait_for_timeout(140)
        t = pg.evaluate(TOUCH, ['.opt', '#qNextBtn', '#qTipSpk'])
        chk('C12 %s 퀴즈 보기·다음·예문 🔊 터치 ≥44px' % scheme, all(v is not None and v >= 43.5 for v in t.values()), t)
        qf = pg.evaluate("() => ({ fb: parseFloat(getComputedStyle(document.querySelector('#qFb')).fontSize), tip: parseFloat(getComputedStyle(document.querySelector('#qTip')).fontSize), opt: parseFloat(getComputedStyle(document.querySelector('#qOpts .opt')).fontSize), optH: document.querySelector('#qOpts .opt').getBoundingClientRect().height, qt: parseFloat(getComputedStyle(document.querySelector('#qType')).fontSize) })")
        chk('C13 %s 퀴즈 피드백 타이포 위계 (유형 %.0f / 보기 %.0f·높이 %.0f / 피드백 %.1f / 해설 %.1f)' % (scheme, qf['qt'], qf['opt'], qf['optH'], qf['fb'], qf['tip']),
            qf['qt'] >= 10.5 and qf['opt'] >= 15 and qf['optH'] >= 48 and qf['fb'] >= 12.5 and qf['tip'] >= 12, qf)
        m = pg.evaluate(MEASURE); chk('C14 %s 390×844 퀴즈 넘침 0' % scheme, m['docOver'] <= 0 and m['worst'] <= 1, m)
        if scheme == 'light':
            pg.screenshot(path=str(SHOTS / 'quality-03-quiz-feedback.jpg'), type='jpeg', quality=72)
        # write
        pg.click('.tabbar button[data-tab="write"]'); pg.wait_for_timeout(280)
        t = pg.evaluate(TOUCH, ['.segmented button', '.wchips .chip', '.wlearn .wlink-chips button', '.padacts .btn'])
        chk('C15 %s 따라쓰기 터치 ≥44px' % scheme, all(v is not None and v >= 43.5 for v in t.values()), t)
        wt = pg.evaluate("() => ({ tip: parseFloat(getComputedStyle(document.querySelector('#wTip')).fontSize), lbl: parseFloat(getComputedStyle(document.querySelector('.wlearn .wlink-lb')).fontSize) })")
        chk('C16 %s 따라쓰기 발음 팁 타이포 (팁 %.1f / 일상 단어 라벨 %.1f)' % (scheme, wt['tip'], wt['lbl']), wt['tip'] >= 12 and wt['lbl'] >= 10, wt)
        m = pg.evaluate(MEASURE); chk('C17 %s 390×844 따라쓰기 넘침 0' % scheme, m['docOver'] <= 0 and m['worst'] <= 1, m)
        # learn/words
        pg.click('.tabbar button[data-tab="learn"]'); pg.wait_for_timeout(280)
        t = pg.evaluate(TOUCH, ['.lseg button', '.filters button', '.wcard .wk', '.wcard .spk', '.wcard .exspk', '.wtools button'])
        chk('C18 %s 단어 카드 터치 ≥44px' % scheme, all(v is not None and v >= 43.5 for v in t.values()), t)
        m = pg.evaluate(MEASURE); chk('C19 %s 390×844 단어 탭 넘침 0' % scheme, m['docOver'] <= 0 and m['worst'] <= 1, m)
        if scheme == 'light':
            pg.screenshot(path=str(SHOTS / 'quality-04-words.jpg'), type='jpeg', quality=72)
        ctx.close()

    for (w, h, tag) in ((320, 568, '320×568'), (740, 360, '740×360')):
        ctx, pg = new_page(browser, w, h)
        enter(pg)
        res = []
        res.append(('home', pg.evaluate(MEASURE)))
        pg.click('#homeMastery'); pg.wait_for_timeout(300)
        res.append(('board', pg.evaluate(MEASURE)))
        pg.click('#bdItems .bdword[data-key="고양이"]'); pg.wait_for_timeout(280)
        res.append(('sheet-word', pg.evaluate(MEASURE)))
        pg.click('#bdSheetClose'); pg.wait_for_timeout(200)
        pg.click('#bdItems .bditem[data-kind="c"][data-key="ㄱ"]'); pg.wait_for_timeout(280)
        res.append(('sheet-jamo', pg.evaluate(MEASURE)))
        pg.click('#bdSheetClose'); pg.wait_for_timeout(200)
        pg.click('.tabbar button[data-tab="quiz"]'); pg.wait_for_timeout(230)
        res.append(('quiz-start', pg.evaluate(MEASURE)))
        pg.click('#qStartBtn'); pg.wait_for_timeout(250)
        pg.locator('#qOpts .opt').nth(0).click(); pg.wait_for_timeout(140)
        res.append(('quiz-play', pg.evaluate(MEASURE)))
        pg.click('.tabbar button[data-tab="write"]'); pg.wait_for_timeout(220)
        res.append(('write', pg.evaluate(MEASURE)))
        pg.click('.tabbar button[data-tab="learn"]'); pg.wait_for_timeout(220)
        res.append(('words', pg.evaluate(MEASURE)))
        bad = [(n, r) for n, r in res if r['docOver'] > 0 or r['worst'] > 1]
        chk('C20 %s 전 화면 가로 넘침 0 (8개 화면)' % tag, not bad, bad[:3])
        if tag == '320×568':
            pg.screenshot(path=str(SHOTS / 'quality-05-320-words.jpg'), type='jpeg', quality=72)
        else:
            pg.screenshot(path=str(SHOTS / 'quality-06-740x360-words.jpg'), type='jpeg', quality=72)
        ctx.close()

    chk('C21 콘솔 오류·페이지 오류 0', len(errors) == 0, errors[:6])
    browser.close()

srv.shutdown()
passed = sum(1 for _, ok, _ in results if ok)
print('\n==== V12 QUALITY SUMMARY: %d / %d PASS ====' % (passed, len(results)), flush=True)
if passed != len(results):
    for n, ok, d in results:
        if not ok: print('FAILED:', n, '->', d[:300])
    raise SystemExit(1)
