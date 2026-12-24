#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v50 신규 검증 — 문제·해설 정확도(/audit_v50_final.json) · 모바일 UI/접근성
(/ui_audit_final.json, /probe_sheets_final.json) · tester/미니앱(/tester_mini_v48_results.json) ·
버전·캐시·'먼지' 0건 정적 확인."""
import json, re, sys
from pathlib import Path

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50')
APP = Path('/workspace/work/tmp-mr-v50/math-racing')
MINI = Path('/workspace/mini-apps/math-gate-race/index.html')
RES = []

def chk(name, ok, extra=''):
    RES.append({'name': name, 'ok': bool(ok), 'extra': str(extra)[:400]})
    print(('PASS ' if ok else 'FAIL ') + name + (' | ' + str(extra)[:300] if str(extra) else ''))

index = (APP / 'index.html').read_text(encoding='utf-8')
tester = (APP / 'tester.html').read_text(encoding='utf-8')
sw = (APP / 'sw.js').read_text(encoding='utf-8')
mini = MINI.read_text(encoding='utf-8')
manifest = (APP / 'manifest.webmanifest').read_text(encoding='utf-8')

# ── A. 버전 · 캐시 · 배포 산출물 ────────────────────────────────
chk('A1 index/tester/미니앱 버전 v50', "var MG_VER='v50';" in index and "var MG_VER='v50';" in tester and "var MG_VER='v50';" in mini,
    [index.count("MG_VER='v50'"), tester.count("MG_VER='v50'"), mini.count("MG_VER='v50'")])
chk('A2 sw.js 캐시 이름 math-racing-v50', "const CACHE = 'math-racing-v50';" in sw and 'math-racing-v49' not in sw, re.findall(r"CACHE = '[^']+'", sw))
chk('A3 공개본 index에는 테스터 코드 없음 · tester에 __TESTER/tpFab 패널 있음 · 미니앱 🧪 4개', ('🧪' not in index) and ('tpFab' not in index) and ('테스터 패널' not in index) and ('tpFab' in tester) and ('window.__TESTER=' in tester) and (mini.count('🧪') == 4),
    [index.count('🧪'), tester.count('tpFab'), mini.count('🧪')])
chk('A4 미니앱에 서비스워커 없음 · ELEM_URL_BASE 절대 URL', 'serviceWorker' not in mini and "https://toheartgirl.github.io/happystudy/elementary/" in mini)
chk('A5 공개본에 서비스워커 등록 유지', "navigator.serviceWorker.register('./sw.js')" in index)
chk('A6 v50 주석 블록 존재(공개본)', 'v50: 문제·해설 정확도' in index and 'v50: 모바일 접근성' in index)

# ── B. '먼지' 0건 ────────────────────────────────────────────────
badname = []
for f in sorted(APP.rglob('*')):
    if not f.is_file(): continue
    if f.suffix.lower() in ('.png', '.webp', '.jpg', '.mp3', '.woff2', '.ttf'): continue
    try: t = f.read_text(encoding='utf-8', errors='ignore')
    except Exception: continue
    m = re.findall(r'먼지|munji|dust', t, flags=re.I)
    if m: badname.append((str(f.relative_to(APP)), len(m), m[:3]))
chk("B1 math-racing 전체에 '먼지'·munji·dust 0건", not badname, badname)

# ── C. 문제·해설 전수 감사 결과 (28,000 표본) ─────────────────────
aud = json.loads((ROOT / 'audit_v50_final.json').read_text(encoding='utf-8'))
tot = aud['totals']; ch = aud['checks']
fails = [c['name'] if isinstance(c, dict) else c for c in ch if isinstance(c, dict) and not c.get('ok')]
chk('C1 audit_v50 19/19 PASS', len(ch) == 19 and not fails, fails)
zero_keys = ['dupC', 'missAns', 'negWrong', 'zeroWrong', 'badChoice', 'choiceNotInt', 'misMissing', 'misGeneric',
             'whyEmpty', 'whyNumBad', 'ansNeg', 'ansNonInt', 'decDigitsBad', 'mathMismatch', 'patMismatch',
             'shapeEqBad', 'josaBad', 'labelBad', 'strayVar', 'whyHangulInEn', 'enPlaceS']
nz = {k: tot.get(k) for k in zero_keys if tot.get(k, 0) != 0}
chk('C2 감사 오류 합계 전부 0 (표본 28,000 · 검산 20,000 · 등식 8,000)', tot['tot'] >= 28000 and tot['mathChecked'] >= 20000 and tot['shapeEqChecked'] >= 8000 and not nz,
    {'tot': tot['tot'], 'mathChecked': tot['mathChecked'], 'shapeEqChecked': tot['shapeEqChecked'], 'misTotal': tot['misTotal'], 'nonzero': nz})

# ── D. 모바일 UI/접근성 감사 결과 ────────────────────────────────
ui = json.loads((ROOT / 'ui_audit_final.json').read_text(encoding='utf-8'))
screens = ['home', 'setup', 'sound', 'play_q', 'play_tip', 'result', 'result_open', 'review', 'review_scroll']
ui_bad = []; ui_cnt = 0
for vp in ['p320', 'p390', 'p412', 'land']:
    V = ui[ 'land' if vp == 'land' else vp ]
    for scr in screens:
        if scr not in V: continue
        m = V[scr]; ui_cnt += 1
        probs = []
        if m['overflowX']: probs.append('overflowX')
        if m['overflowEls']: probs.append('overflowEls=%d' % len(m['overflowEls']))
        if m['clipped']: probs.append('clipped=%d' % len(m['clipped']))
        if m.get('smallTouchCount', 0): probs.append('smallTouch=%d' % m['smallTouchCount'])
        if m['contrast']: probs.append('contrast=%d' % len(m['contrast']))
        if probs: ui_bad.append([vp, scr, probs])
    if V.get('console_errors'): ui_bad.append([vp, 'console', V['console_errors'][:2]])
    tip = V.get('tipOverlap', {})
    if not tip.get('shown') or tip.get('ovQ') or tip.get('ovA'): ui_bad.append([vp, 'tipOverlap', tip])
chk('D1 4뷰포트×9화면 가로넘침·잘림·겹침·대비<4.5·터치<44px 0건 (%d화면)' % ui_cnt, not ui_bad, ui_bad[:4])
home_fit = {vp: (ui[vp]['home'].get('homeScroll') == ui[vp]['home'].get('homeClient')) for vp in ['p320', 'p390', 'p412']}
chk('D2 세로 3뷰포트 홈 한 화면에 스크롤 없이 들어감', all(home_fit.values()), home_fit)
rc_bad = []
for vp in ['p320', 'p390', 'p412']:
    rc = ui[vp]['result']['rCard']
    if rc and rc['b'] > ui[vp]['result']['vh'] + 0: rc_bad.append([vp, rc])
chk('D3 세로 3뷰포트 결과 카드가 한 화면 안', not rc_bad, ui['p320']['result']['rCard'])
sheet_fit = {}
for vp in ['p320', 'p390', 'p412', 'land']:
    for scr in ['setup', 'sound', 'review']:
        c = ui[vp][scr].get('sheetCard')
        sheet_fit['%s/%s' % (vp, scr)] = bool(c and c['b'] <= ui[vp][scr]['vh'])
chk('D4 설정(코스/소리)·오답 복습 시트 4뷰포트 모두 화면 안', all(sheet_fit.values()), [k for k, v in sheet_fit.items() if not v])
sh = json.loads((ROOT / 'probe_sheets_final.json').read_text(encoding='utf-8'))
sh_bad = []
for vp, V in sh.items():
    for nm in ['garage', 'board', 'friend']:
        m = V[nm]
        if m['overflowX'] or m['overflowEls'] or m['clipped'] or m.get('smallTouchCount', 0) or m['contrast']:
            sh_bad.append([vp, nm, len(m['overflowEls']), len(m['clipped']), m.get('smallTouchCount', 0), len(m['contrast'])])
chk('D5 차고·순위·친구대전 시트 3뷰포트 문제 0건', not sh_bad, sh_bad)

# ── E. tester·미니앱 검증 결과 ───────────────────────────────────
tm = json.loads((ROOT / 'tester_mini_v48_results.json').read_text(encoding='utf-8'))
by = {r['tag']: r for r in tm}
chk('E1 tester·미니앱 v50 · selfTest 실패 0 · 콘솔 오류 0',
    by['tester']['v48board']['ver'] == 'v50' and by['mini']['v48board']['ver'] == 'v50'
    and by['tester']['selfTest']['fails'] == 0 and by['mini']['selfTest']['fails'] == 0
    and by['tester']['errors'] == [] and by['mini']['errors'] == [],
    {'tester': by['tester']['selfTest'], 'mini': by['mini']['selfTest']})
chk('E2 tester 전역 __TESTER object · 미니앱 🧪 버튼 4 · PDF 2쪽',
    by['tester']['tester_global'] == 'object' and by['mini']['tester_btn'] == 4
    and by['tester']['pdf']['pages'] == 2 and by['mini']['pdf']['pages'] == 2)

# ── F. v50 코드 흔적 ──────────────────────────────────────────────
chk('F1 조사 헬퍼 J/JB · smallAddWhy · 받아올림/받아내림 조건 라벨 코드 존재',
    ('function J(v,kind)' in index or 'function J(' in index) and 'function JB(' in index and 'function smallAddWhy(' in index
    and '받아올림한 10을' in index and '받아내림' in index)
chk('F2 소수 ÷10 라벨 오류(자릿수 표기) 수정 확인', 'place(s)' not in index or 'places' in index)
chk('F3 gMix res+c/res-c 부호 착오 보기 제거 패치 적용', 'res+c' not in index and 'res-c' not in index)
chk('F4 v50 CSS 블록 존재 (홈 auto 마진·터치 44px·대비·스와치 44px)', '.lobby>.lbTop{margin-top:auto}' in index and '.homeGear{width:44px;height:44px' in index and '.sw button{width:44px;height:44px}' in index)

ok = sum(1 for r in RES if r['ok']); total = len(RES)
print('\n==== V50 NEW %d/%d PASS ====' % (ok, total))
(ROOT / 'verify_v50_new_results.json').write_text(json.dumps(RES, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if ok == total else 1)
