#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v48 신규 검증 — 🎯 약점 리매치(결과·홈 복습·time60·재도전) + 구몬식 A4 PDF(단원·난이도 선택, 힌트, 1줄 처방, 체크박스, 닮은 문제 유형 분배) + 회귀 보존."""
import os, sys, time, json, re, base64, math, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PDFDIR = ROOT / 'pdf_outputs'; PDFDIR.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8951'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
RESULTS = []
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
        '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    if os.environ.get('BASE'): return None
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory='/workspace/tmp/serve'))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return s

def chk(name, cond, extra=''):
    RESULTS.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:600]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:320] if str(extra) else ''), flush=True)

def launch(pw):
    for i in range(12):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e:
            print('launch retry', i, str(e)[:80], flush=True); time.sleep(2)
    raise SystemExit('launch failed')

def enter(pg):
    pg.wait_for_timeout(300)
    if not pg.evaluate("document.body.getAttribute('data-screen')==='home'"):
        pg.evaluate("document.getElementById('tsEnter').click()")
        pg.wait_for_timeout(500)

def wait_phase(pg, ph, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("__mgr.state().phase") == ph: return True
        pg.wait_for_timeout(100)
    return False

def wait_screen(pg, sc, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("document.body.getAttribute('data-screen')") == sc: return True
        pg.wait_for_timeout(150)
    return False

def start_race(pg, kind, level, speed='mid', course='50'):
    pg.evaluate("""(a)=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} } var c=__mgr.cfg(); c.kind=a[0]; c.level=a[1]; c.speed=a[2]; c.course=a[3]; __mgr.start(); }""", [kind, level, speed, course])
    return wait_phase(pg, 'run')

def save_pdf(pg, tag):
    raw = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
    p = PDFDIR / (tag + '.pdf'); p.write_bytes(raw)
    for i in range(2):
        d = pg.evaluate("i=>__mgr.pdfPage(i)", i)
        (SHOTS / ('%s_p%d.jpg' % (tag, i + 1))).write_bytes(base64.b64decode(d.split(',')[1]))
    return raw

def validate_pdf(path):
    import fitz
    from PIL import Image
    import io as _io
    raw = Path(path).read_bytes()
    doc = fitz.open(str(path))
    out = {'bytes': len(raw), 'hdr': raw[:8].decode('latin1'), 'eof': raw.rstrip().endswith(b'%%EOF'),
           'pages': doc.page_count, 'no_http': (b'http://' not in raw and b'https://' not in raw),
           'mb': [], 'imgs': []}
    for i, page in enumerate(doc):
        r = page.rect; out['mb'].append([round(r.width, 2), round(r.height, 2)])
        pix = page.get_pixmap(dpi=144)
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        im.save(str(SHOTS / (Path(path).stem + '_page%d.png' % (i + 1))))
        chk_nw = sum(1 for p in im.getdata() if (p[0] < 248 or p[1] < 248 or p[2] < 248))
        red = sum(1 for p in im.getdata() if p[0] > 150 and p[1] < 90 and p[2] < 90)
        teal = sum(1 for p in im.getdata() if p[0] < 90 and 80 < p[1] < 160 and 70 < p[2] < 150)
        out['imgs'].append({'page': i + 1, 'nonwhite': chk_nw, 'red': red, 'teal': teal})
    out['a4'] = all(abs(m[0] - 595.28) < 0.5 and abs(m[1] - 841.89) < 0.5 for m in out['mb'])
    return out

def region_stats(path, page_idx, y0, y1):
    """페이지 렌더 PNG(144dpi → 1654x2339 기준 0.5배 스케일 아님, fitz 144dpi는 1191x1684)에서
       비율 좌표로 밴드의 비백지·색 픽셀을 센다."""
    import fitz
    from PIL import Image
    import io as _io
    doc = fitz.open(str(path)); page = doc[page_idx]
    pix = page.get_pixmap(dpi=200)
    im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    W, H = im.size
    yy0, yy1 = int(H * y0 / 2339.0), int(H * y1 / 2339.0)
    crop = im.crop((0, yy0, W, yy1))
    px = list(crop.getdata())
    nw = sum(1 for p in px if p[0] < 245 or p[1] < 245 or p[2] < 245)
    accent = sum(1 for p in px if p[2] > 140 and p[0] < 140 and p[1] < 150)   # accent 보라/파랑
    teal = sum(1 for p in px if p[0] < 90 and 80 < p[1] < 160 and 70 < p[2] < 150)
    red = sum(1 for p in px if p[0] > 150 and p[1] < 90 and p[2] < 90)
    return {'n': len(px), 'nonwhite': nw, 'accent': accent, 'teal': teal, 'red': red}

def main():
    srv = start_server()
    with sync_playwright() as pw:
        b = launch(pw)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:250]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.goto(BASE, wait_until='load', timeout=60000)
        pg.wait_for_timeout(800); enter(pg)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)

        # ================================================================
        # A. 약점 리매치 — 실제 주행(ALL)에서 서로 다른 두 유형을 틀려 결과→리매치
        # ================================================================
        okrun = start_race(pg, 'all', 'mid', 'mid', '50')
        chk('A1 ALL/mid 레이스 시작', okrun)
        pg.wait_for_timeout(250)
        wrongs = []
        # 1번 게이트 오답
        c = pg.evaluate("__mgr.cur()"); k1 = c['kind']
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(120)
        tipA = pg.evaluate("__mgr.whyTip()")
        chk('A2 첫 오답 → 오개념 1:1 진단 카드', tipA['misOn'] and '🎯' in tipA['mis'], tipA['mis'][:80])
        pg.wait_for_timeout(2200); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(100)
        wrongs.append(k1)
        # 다른 유형이 나올 때까지 정답으로 넘기며 2번째 오답
        k2 = None
        for step in range(30):
            c = pg.evaluate("__mgr.cur()")
            if not c: break
            if c['kind'] != k1:
                k2 = c['kind']
                pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
                pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(100)
                wrongs.append(k2); break
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(70)
        chk('A3 서로 다른 두 유형 오답 확보', k2 is not None and k1 != k2, wrongs)
        revw = pg.evaluate("__mgr.review()")
        chk('A4 결과 전 wrongLog 2건(서로 다른 kind)', revw['n'] == 2 and len(set(x['kind'] for x in revw['items'])) == 2,
            [(x['kind'], x['mis']['ko'] if x['mis'] else None) for x in revw['items']])
        recs0 = len(pg.evaluate("__mgr.records()"))

        # --- v48 PDF: 섞인 오답 2개로 오답 집중 복습지 생성(닮은 문제 18개가 두 유형에서만) ---
        mw = pg.evaluate("()=>__mgr.pdfBuild('wrongLog','all','mid')")
        raw_w = save_pdf(pg, 'v48_wrong_mixed')
        vw = validate_pdf(PDFDIR / 'v48_wrong_mixed.pdf')
        chk('A5 오답 복습지 PDF 2쪽·A4·외부링크 0', vw['hdr'] == '%PDF-1.4' and vw['pages'] == 2 and vw['a4'] and vw['no_http'], vw['mb'])
        m = mw['meta']
        chk('A6 mixed 닮은 문제 18개가 오답 유형(2종)에서만 출제', m['wrong'] == 2 and m['similar'] == 18 and len(set(m['similarKinds'])) == 2 and set(m['similarKinds']) <= set(wrongs),
            {'similarKinds': sorted(set(m['similarKinds'])), 'wrongs': wrongs})
        chk('A7 오답 1줄 처방 생성(2건·비어있지 않음)', len(m['rx']) >= 2 and all(len(x) > 8 and x.endswith('.') for x in m['rx']), m['rx'])
        chk('A8 처방 요약 힌트 문구', m['hint'].startswith('오답 핵심 처방:') and len(m['hint']) > 15, m['hint'][:90])
        chk('A9 학습 체크박스 3개(오답지)', m['checks'] == ['내 답을 고치며 다시 풀었어요', '스스로 채점했어요', '틀린 문제 다시 풀기'], m['checks'])
        reg_h1 = region_stats(PDFDIR / 'v48_wrong_mixed.pdf', 0, 2130, 2280)
        reg_w2 = region_stats(PDFDIR / 'v48_wrong_mixed.pdf', 1, 214, 2100)
        chk('A10 1쪽 오답 처방함·체크박스 밴드에 인쇄 픽셀', reg_h1['nonwhite'] > 1500 and reg_h1['accent'] > 100, reg_h1)
        chk('A11 2쪽 틀린 문제 칸에 붉은 체크박스·청록 처방 글자', reg_w2['red'] > 2000 and reg_w2['teal'] > 1500, reg_w2)

        # --- 완주 → 결과 화면 ---
        pg.evaluate("__mgr.finishNow()")
        chk('A12 완주 → 결과 화면', wait_screen(pg, 'result'))
        pg.wait_for_timeout(500)
        rb = pg.evaluate("__mgr.rematchBtn()")
        chk('A13 결과 화면 🎯 약점 리매치 버튼 표시', rb['hidden'] is False and rb['text'] == '약점 리매치 · 오답 2개', rb)
        rchal = pg.evaluate("getComputedStyle(document.getElementById('rChal')).display")
        chk('A14 일반 레이스 결과엔 도전 코드 그대로', rchal != 'none', rchal)
        card = pg.evaluate("()=>{var c=document.querySelector('.rcard').getBoundingClientRect(); return {top:Math.round(c.top),bottom:Math.round(c.bottom),h:Math.round(c.height),vh:innerHeight};}")
        chk('A15 결과 카드 한 화면 안(리매치 버튼 포함)', card['top'] >= 0 and card['bottom'] <= card['vh'], card)
        pg.screenshot(path=str(SHOTS / 'v48_result_rematch_btn.png'))
        recs1 = len(pg.evaluate("__mgr.records()"))
        chk('A16 일반 레이스 기록 1건 저장', recs1 == recs0 + 1, [recs0, recs1])

        # --- 리매치 클릭 ---
        pg.evaluate("document.getElementById('rRematchBtn').click()")
        chk('A17 리매치 주행 시작', wait_phase(pg, 'run'))
        pg.wait_for_timeout(350)
        rem = pg.evaluate("__mgr.rematch()")
        st = pg.evaluate("__mgr.state()")
        chk('A18 리매치 상태: 20게이트·약점 2종·같은 난이도(mid)', rem and rem['n'] == 20 and set(rem['kinds']) == set(wrongs) and rem['level'] == 'mid' and st['gatesTotal'] == 20,
            {'rem': rem, 'gates': st['gatesTotal']})
        chip = pg.evaluate("__mgr.rematchChip()")
        chk('A19 주행 중 🎯 약점 배지 표시(본문 rematch 클래스)', chip['shown'] and chip['body'] and '🎯' in chip['text'], chip)
        pg.screenshot(path=str(SHOTS / 'v48_rematch_race.png'))
        # 20문제 모두 리매치 풀에서 나오고 두 유형이 모두 등장
        seen = []; okpool = True; zero_wrong = True
        for i in range(20):
            cur = pg.evaluate("__mgr.cur()")
            if not cur: break
            kk = cur['kind']
            seen.append(kk)
            if kk not in wrongs: okpool = False
            # 첫 틀린 유형에 대해서만 일부러 오답? 여기선 전부 정답 → 완벽 리매치 확인
            pg.evaluate("__mgr.answerCorrect()")
            pg.wait_for_timeout(70)
        chk('A20 리매치 20문제가 모두 오답 유형 풀에서 출제', len(seen) == 20 and okpool and set(seen) == set(wrongs), {'seen': sorted(set(seen)), 'counts': {k: seen.count(k) for k in set(seen)}})
        chk('A21 리매치 완주 → 결과 화면', wait_screen(pg, 'result', 25))
        pg.wait_for_timeout(500)
        rtxt = pg.evaluate("document.getElementById('rRank').textContent")
        chk('A22 리매치 결과 문구(20문제 모두 정답)', rtxt == '🎯 약점 리매치 — 20문제 모두 정답!', rtxt)
        chk('A23 리매치 결과: 도전 코드 숨김·기록/순위에 안 남음', pg.evaluate("getComputedStyle(document.getElementById('rChal')).display") == 'none' and len(pg.evaluate("__mgr.records()")) == recs1,
            {'records': len(pg.evaluate("__mgr.records()"))})
        rb2 = pg.evaluate("__mgr.rematchBtn()")
        chk('A24 완벽 리매치 결과엔 리매치 버튼 숨김(오답 0)', rb2['hidden'] is True, rb2)
        pg.screenshot(path=str(SHOTS / 'v48_rematch_result_perfect.png'))
        lr = pg.evaluate("JSON.parse(localStorage.getItem('race.lastWrong'))")
        chk('A25 최근 오답 저장본에 리매치 표시(rematch kinds·level)', lr.get('rematch') and set(lr['rematch']['kinds']) == set(wrongs) and lr.get('level') == 'mid' and len(lr.get('items', [])) == 0,
            {'rematch': lr.get('rematch'), 'level': lr.get('level'), 'items': len(lr.get('items', []))})

        # --- 결과 → 홈 오답 복습 시트의 리매치 버튼/PDF 옵션(지난 오답 2개가 저장된 상태로 되돌리기) ---
        # 방금 리매치가 lastReview 를 0개로 덮었으니, 2개 오답이 저장된 시점을 다시 만든다: 일반 레이스 1판에서 2유형 오답 → 완주
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)
        okrun = start_race(pg, 'all', 'high', 'mid', '50')
        pg.wait_for_timeout(250)
        c = pg.evaluate("__mgr.cur()"); ka = c['kind']
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(90)
        kb = None
        for step in range(30):
            c = pg.evaluate("__mgr.cur()")
            if not c: break
            if c['kind'] != ka:
                kb = c['kind']; pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(90); break
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(70)
        pg.evaluate("__mgr.finishNow()")
        chk('B1 두 번째 레이스 완주 → 결과', wait_screen(pg, 'result') and kb is not None, [ka, kb])
        pg.wait_for_timeout(400)
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)
        # 홈 오답 복습 열기
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)
        hr = pg.evaluate("__mgr.homeReview()")
        chk('B2 홈 오답 복습 시트에 저장된 오답 2건 표시', hr['n'] == 2 and hr['misRows'] == 2, hr)
        rb = pg.evaluate("__mgr.rematchBtn()")
        chk('B3 홈 복습 시트 리매치 버튼 라벨·활성', rb['hDisabled'] is False and rb['hText'] == '약점 리매치 · 오답 2개', rb)
        po = pg.evaluate("__mgr.pdfOpts()")
        chk('B4 학습지 선택: 단원 14개·난이도 4개 드롭다운', po['kindCount'] == 14 and po['levelCount'] == 4, po)
        pg.screenshot(path=str(SHOTS / 'v48_home_review_ko.png'))
        # 단원/난이도 선택 변경 → 안내줄 갱신 + 선택값으로 PDF 생성(다운로드 파일명 확인)
        pg.select_option('#pdfKindSel', 'frac')
        pg.select_option('#pdfLevelSel', 'chal')
        pg.wait_for_timeout(250)
        po2 = pg.evaluate("__mgr.pdfOpts()")
        chk('B5 선택 변경 → 안내줄 갱신(분수·도전)', po2['selKind'] == 'frac' and po2['selLevel'] == 'chal' and ('분수 · 도전' in po2['note']), po2['note'])
        with pg.expect_download(timeout=30000) as dl:
            pg.click('#hPdfDrillBtn')
        d = dl.value
        mlast = pg.evaluate("__mgr.pdfMeta()")
        chk('B6 선택한 단원·난이도로 1장 드릴 다운로드(분수·도전)', ('분수' in d.suggested_filename and '도전' in d.suggested_filename) and mlast and mlast['meta']['kind'] == 'frac' and mlast['meta']['level'] == 'chal' and mlast['pages'] == 2,
            {'file': d.suggested_filename, 'meta': mlast['meta'] if mlast else None})
        meta = mlast['meta']
        hint_frac = pg.evaluate("__mgr.pdfHint('frac',true)")
        chk('B7 드릴 메타에 풀이 힌트·체크 3개', meta['hint'] == hint_frac and len(meta['checks']) == 3, meta['hint'])
        raw_d = save_pdf(pg, 'v48_drill_frac_chal')
        vd = validate_pdf(PDFDIR / 'v48_drill_frac_chal.pdf')
        chk('B8 드릴 PDF 구조(2쪽·A4·외부링크 0)', vd['hdr'] == '%PDF-1.4' and vd['pages'] == 2 and vd['a4'] and vd['no_http'], vd['mb'])
        reg_d1 = region_stats(PDFDIR / 'v48_drill_frac_chal.pdf', 0, 2130, 2280)
        reg_d2 = region_stats(PDFDIR / 'v48_drill_frac_chal.pdf', 1, 2100, 2190)
        chk('B9 드릴 1쪽 힌트 박스·학습 체크 인쇄(비백지·보라 강조)', reg_d1['nonwhite'] > 1500 and reg_d1['accent'] > 100, reg_d1)
        chk('B10 드릴 2쪽 정답지 하단 학습 체크 인쇄', reg_d2['nonwhite'] > 400 and reg_d2['accent'] > 60, reg_d2)
        # 홈 리매치 버튼 → 저장된 지난 오답(high)로 리매치 시작
        pg.click('#hRematchBtn')
        chk('B11 홈 복습 시트 🎯 리매치 → 20게이트 주행 시작', wait_phase(pg, 'run'))
        pg.wait_for_timeout(300)
        rem2 = pg.evaluate("__mgr.rematch()")
        chk('B12 홈 리매치: 저장된 오답 유형·난이도(high) 사용', rem2 and set(rem2['kinds']) == set([ka, kb]) and rem2['level'] == 'high' and rem2['n'] == 20, rem2)
        sheet_open = pg.evaluate("document.getElementById('reviewSheet').classList.contains('on')")
        chk('B13 리매치 시작 때 복습 시트가 닫힘', sheet_open is False)
        # 이번 리매치는 일부러 2문제 오답 → 결과에 다시 리매치 버튼(오답 2) & 한 번 더(재시도)도 리매치 유지
        for i in range(20):
            cur = pg.evaluate("__mgr.cur()")
            if not cur: break
            if i < 2:
                pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2150)
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(70)
        chk('B14 두 번째 리매치 완주 → 결과', wait_screen(pg, 'result', 25))
        pg.wait_for_timeout(500)
        rtxt2 = pg.evaluate("document.getElementById('rRank').textContent")
        chk('B15 리매치 오답 2개 결과 문구', rtxt2 == '🎯 약점 리매치 완료 · 오답 2개', rtxt2)
        rb3 = pg.evaluate("__mgr.rematchBtn()")
        chk('B16 오답이 있으면 결과에 리매치 버튼 다시 표시', rb3['hidden'] is False and rb3['text'] == '약점 리매치 · 오답 2개', rb3)
        pg.screenshot(path=str(SHOTS / 'v48_rematch_result_2wrong.png'))
        # 한 번 더 → 리매치 유지
        pg.evaluate("document.getElementById('retryBtn').click()")
        chk('B17 리매치 결과에서 한 번 더 → 리매치 계속(20게이트)', wait_phase(pg, 'run') and pg.evaluate("__mgr.state().gatesTotal") == 20 and pg.evaluate("!!__mgr.rematch()"))
        pg.evaluate("__mgr.finishNow()")
        chk('B18 리매치 재도전 완주 → 결과', wait_screen(pg, 'result', 25))
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)
        chk('B19 로비로 → 리매치 상태 해제', pg.evaluate("__mgr.rematch()") is None and pg.evaluate("__mgr.rematchChip().body") is False)

        # ================================================================
        # C. 경계: time60에서 리매치, 오답 없음, 시작 함수 방어
        # ================================================================
        ok60 = start_race(pg, 'all', 'low', 'mid', 'time60')
        pg.wait_for_timeout(250)
        c = pg.evaluate("__mgr.cur()")
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2150); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(100)
        pg.evaluate("__mgr.setTime(0.05)"); pg.wait_for_timeout(900)
        chk('C1 TIME 60s 종료 → 결과', wait_screen(pg, 'result', 15), pg.evaluate("document.body.getAttribute('data-screen')"))
        pg.wait_for_timeout(400)
        rbts = pg.evaluate("__mgr.rematchBtn()")
        chk('C2 TIME 60s 결과에도 리매치 버튼(오답 1)', rbts['hidden'] is False and rbts['text'] == '약점 리매치 · 오답 1개', rbts)
        pg.evaluate("document.getElementById('rRematchBtn').click()")
        chk('C3 TIME 60s에서 리매치 → 20게이트 일반 주행(t60 아님)', wait_phase(pg, 'run'))
        pg.wait_for_timeout(350)
        st = pg.evaluate("__mgr.state()")
        t60cls = pg.evaluate("document.body.classList.contains('t60')")
        rem3 = pg.evaluate("__mgr.rematch()")
        chk('C4 리매치 중 t60 클래스 해제·게이트 20·리매치 활성', t60cls is False and st['gatesTotal'] == 20 and rem3 is not None and rem3['n'] == 20, {'t60': t60cls, 'gates': st['gatesTotal']})
        chip = pg.evaluate("__mgr.rematchChip()")
        chk('C5 리매치 배지 표시(레벨 low·유형 1종)', chip['shown'], chip)
        cur = pg.evaluate("__mgr.cur()")
        chk('C6 리매치 문제 유형 일치', cur['kind'] == c['kind'], [cur['kind'], c['kind']])
        pg.evaluate("__mgr.finishNow()")
        chk('C7 리매치 완주 → 결과(타임어택 결과 아님)', wait_screen(pg, 'result', 25))
        pg.wait_for_timeout(400)
        rtxt3 = pg.evaluate("document.getElementById('rRank').textContent")
        chk('C8 결과 문구가 리매치 문구', rtxt3.startswith('🎯 약점 리매치'), rtxt3)
        # 오답 0인 리매치 호출 방어
        res_empty = pg.evaluate("__mgr.startRematch([], 'mid', 'add')")
        chk('C9 오답 0개로 리매치 시작 방어(false)', res_empty is False)

        # ================================================================
        # D. PDF 힌트·처방 매핑 + EN + 구조
        # ================================================================
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(500)
        tips_ko = pg.evaluate("()=>{var ks=__mgr.catalog().kinds.map(k=>k.id).concat(['paren']); return ks.map(function(k){ return [k,__mgr.pdfHint(k,true),__mgr.pdfHint(k,false)]; });}")
        chk('D1 15종(14+괄호) 풀이 힌트: ko 한글·en 비한글', all(re.search(r'[가-힣]', t[1]) and not re.search(r'[가-힣]', t[2]) for t in tips_ko) and len(tips_ko) == 15, [t[0] for t in tips_ko])
        rx_cases = [
            ('frac', '분모끼리 그대로 더했어요 — 분모가 다르면 먼저 통분해야 해요!', '통분'),
            ('frac', '뒤 분수를 뒤집지 않고 그냥 곱했어요', '뒤집'),
            ('frac', '분자는 곱했는데 분모는 더했어요', '분자×분자'),
            ('frac', '분자와 분모를 거꾸로 썼어요', '뒤집'),
            ('add', '받아올림한 10을 두 번 더했어요', '올림한 1'),
            ('sub', '받아내림을 빠뜨렸어요', '빌려'),
            ('dec', '소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)', '×10'),
            ('ratio', '할인액을 그대로 답으로 썼어요', '할인가'),
            ('shape', '둘레와 넓이를 바꿔 썼어요', '둘레'),
            ('eq', '반대 연산 대신 같은 연산을 했어요', '반대 연산'),
            ('paren', '괄호 안을 먼저 계산하지 않고 바깥 연산부터 했어요', '괄호'),
            ('pat', '규칙을 잘못 찾았어요', '규칙'),
        ]
        rx_out = []
        okrx = True
        for k, mis, key in rx_cases:
            r = pg.evaluate("a=>__mgr.pdfRx(a[0],a[1],true)", [k, mis])
            e = pg.evaluate("a=>__mgr.pdfRx(a[0],a[1],false)", [k, mis])
            rx_out.append([k, r])
            if key not in r or re.search(r'[가-힣]', e) or not e: okrx = False
        chk('D2 오개념별 1줄 처방 매핑(통분·뒤집기·분수곱·올림·내림·소수점·할인·도형·방정식·괄호·규칙)', okrx, rx_out[:4])
        # EN 드릴 PDF + EN 오답지
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(300)
        me = pg.evaluate("()=>__mgr.pdfBuild('drill','dec','high')")
        raw_e = save_pdf(pg, 'v48_drill_dec_high_en')
        ve = validate_pdf(PDFDIR / 'v48_drill_dec_high_en.pdf')
        chk('D3 EN 드릴 PDF: 영문 파일명·2쪽·A4·힌트 영문', me['filename'].startswith('math-drill_1day_dec_high_') and ve['pages'] == 2 and ve['a4'] and not re.search(r'[가-힣]', me['meta']['hint']) and len(me['meta']['hint']) > 10, {'file': me['filename'], 'hint': me['meta']['hint']})
        # EN 오답지(수동 아이템 1건: dec ×10 오개념) — 저장본을 직접 써서 lastReview 경로로 빌드
        mew = pg.evaluate("""()=>{
          var v={date:Date.now(), kind:'dec', level:'high', speed:'mid', course:'50', rematch:null, items:[{g:1, kind:'dec',
            raw:[{k:'n',v:'3.2'},{k:'s',v:'×'},{k:'n',v:'10'},{k:'s',v:'='},{k:'s',v:'?'}], noEq:false,
            ansText:'32', pickText:'320', pick:'320', why:'×10 moves the point one place right.', whyEn:'×10 moves the point one place right.',
            mis:{ko:'소수점을 오른쪽으로 한 자리 더 옮겼어요 (×10)', en:'Moved the point one place too far (×10)'}}]};
          localStorage.setItem('race.lastWrong', JSON.stringify(v));
          return __mgr.pdfBuild('lastReview');
        }""")
        raw_ew = save_pdf(pg, 'v48_wrong_dec_en')
        vew = validate_pdf(PDFDIR / 'v48_wrong_dec_en.pdf')
        chk('D4 EN 오답지 빌드(파일명·힌트 영문·처방 영문)', mew['filename'].startswith('math-drill_wrong-review_') and mew['meta']['hint'].startswith('Fix first:') and len(mew['meta']['rx']) == 1 and not re.search(r'[가-힣]', mew['meta']['rx'][0]) and vew['pages'] == 2 and vew['a4'],
            {'file': mew['filename'], 'hint': mew['meta']['hint'], 'rx': mew['meta']['rx']})
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)

        # ================================================================
        # E. 보존 확인: 3D 반사 활성·selfTest·리매치 없는 일반 경기 기록/해금 로직
        # ================================================================
        chk('E1 WebGL 3D 차량 활성(3D 반사 보존)', pg.evaluate("__mgr.car3d().ok") is True)
        stt = pg.evaluate("()=>{var r=__mgr.test(30); return {total:r.total,fails:r.fails,whys:r.whys,mis:r.mis};}")
        chk('E2 selfTest 14×4×30=1680 실패 0·진단 2배', stt['fails'] == 0 and stt['total'] == 1680 and stt['mis'] == stt['total'] * 2, stt)
        pp = pg.evaluate("()=>__mgr.sampleOne('paren','mid')")
        chk('E3 괄호 문제(kind=paren) 직접 출제 가능', pp['kind'] == 'paren' and len(pp['choices']) == 3 and bool(pp['why']), {'kind': pp['kind'], 'expr': pp['expr'][:60]})
        # 리매치 없이 시작한 일반 경기: 기록·해금 크레딧 로직 그대로
        pg.evaluate("document.getElementById('reviewClose').click()") if pg.evaluate("document.getElementById('reviewSheet').classList.contains('on')") else None
        pg.wait_for_timeout(150)
        errs = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('E4 콘솔 오류 0', not errs, errs[:4])

        b.close()
    if srv: srv.shutdown()
    ok = sum(1 for r in RESULTS if r['ok']); tot = len(RESULTS)
    print('\n==== V47 NEW %d/%d PASS ====' % (ok, tot))
    for r in RESULTS:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    (ROOT / (os.environ.get('OUT','verify_v49_prev_results.json'))).write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(0 if ok == tot else 1)

if __name__ == '__main__':
    main()
