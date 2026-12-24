#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v48 신규 검증 —
A. 📊 단원별 약점 누적 통계(race.unitStats): 답할 때마다 유형별 정답/오답·최근 10문제 기록, 14개 단원 보드(약한 순·막대·배지·최근 오답)
B. 보드 액션: 단원만 🎯 약점 리매치(20문제) / 🖨️ 1장 드릴 PDF(선택 난이도) · 전체 랜덤 행 · EN 보드
C. 자유연습(FREE): 시간 제한·벌점 없음·끝없는 게이트·LAP 칩·오답 즉시 오개념 진단 한 줄·일시정지 ∞·연습 끝내기 결과(약점 유형 → 리매치/PDF)
D. EN 자유연습 결과 · 기록/이어하기 미저장 · 회귀 보존
"""
import os, sys, time, json, re, base64, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PDFDIR = ROOT / 'pdf_outputs'; PDFDIR.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8971'))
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
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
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
        pg.wait_for_timeout(120)
    return False

def start_race(pg, kind, level, speed='mid', course='50'):
    pg.evaluate("""(a)=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} }
        __mgr.setCourse(a[3]); var c=__mgr.cfg(); c.kind=a[0]; c.level=a[1]; c.speed=a[2]; __mgr.start(); }""", [kind, level, speed, course])
    return wait_phase(pg, 'run')

def open_review(pg):
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)

def close_review(pg):
    pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(250)

def main():
    srv = start_server()
    with sync_playwright() as pw:
        b = launch(pw)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:250]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(150)

        # ============================================================
        # A. 단원별 약점 누적 통계 & 보드
        # ============================================================
        chk('A1 버전 v48', pg.evaluate("__mgr.version()") == 'v50', pg.evaluate("__mgr.version()"))
        cl = pg.evaluate("__mgr.courseList()")
        chk('A2 코스 4종(하프·풀·타임 60초·자유연습)', [c['id'] for c in cl] == ['50','100','time60','free'] and cl[3]['label'] == '자유연습 ∞', cl)

        pg.evaluate("__mgr.resetUnitStats()")
        open_review(pg)
        ub0 = pg.evaluate("__mgr.unitBoard()")
        chk('A3 빈 통계: 보드 14개 단원·제목·기본 순서', ub0['count'] == 14 and ub0['title'] == '📊 단원별 약점 보드' and ub0['rows'][0]['id'] == 'add'
            and all(r['dom'] and r['n'] == 0 and r['acc'] is None and r['pct'] == '—' and r['barW'] == '0%' and 'none' in r['barCls']
                    and r['meta'] == '아직 기록 없음' for r in ub0['rows']),
            {'count': ub0['count'], 'first': ub0['rows'][0], 'sub': ub0['sub']})
        chk('A4 단원마다 리매치·드릴 버튼 aria(14×2)', all(r['reAria'].endswith('약점 리매치 20문제') and r['pdfAria'].endswith('1장 드릴 PDF') for r in ub0['rows']),
            [ub0['rows'][6]['reAria'], ub0['rows'][6]['pdfAria']])
        chk('A5 보드 하단에 PDF 선택·복습 목록 유지', pg.evaluate("!!document.getElementById('pdfKindSel') && !!document.getElementById('homeRevList') && __mgr.pdfOpts().kindCount===14"))
        pg.screenshot(path=str(SHOTS / 'v48_board_empty_ko.png'))
        close_review(pg)

        # frac: 정답·정답·오답·정답 → c=3, w=1, h=1101
        ok = start_race(pg, 'frac', 'mid')
        pg.wait_for_timeout(250)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(80)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(80)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        chk('A6 frac 레이스 시작', ok)
        st1 = pg.evaluate("__mgr.unitStats()")
        chk('A7 답할 때마다 단원 통계 기록(frac c3 w1 · all 합계 c3 w1)',
            st1.get('frac',{}).get('c') == 3 and st1.get('frac',{}).get('w') == 1 and st1.get('frac',{}).get('h') == '1101'
            and st1.get('all',{}).get('c') == 3 and st1.get('all',{}).get('w') == 1,
            st1)
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(500)

        # dec: 오답·오답·정답 → c=1, w=2 → 33% rw2 약점
        ok = start_race(pg, 'dec', 'mid')
        pg.wait_for_timeout(250)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        open_review(pg)
        ub1 = pg.evaluate("__mgr.unitBoard()")
        rows = ub1['rows']
        dec = [r for r in rows if r['id'] == 'dec'][0]; frac = [r for r in rows if r['id'] == 'frac'][0]; allr = [r for r in rows if r['id'] == 'all'][0]
        chk('A8 보드: 약한 순 정렬(dec 33% → all 57% → frac 75% → 미시도)', [r['id'] for r in rows[:3]] == ['dec', 'all', 'frac']
            and [r['id'] for r in rows[3:]] == ['add','sub','mix','mul','div','mdiv','pat','shape','ratio','eq','app'],
            [r['id'] for r in rows])
        chk('A9 dec 행: 정답률 33%·최근 오답 2·약점 배지·빨간 막대 33%',
            dec['acc'] == 33 and dec['rw'] == 2 and dec['weak'] and dec['tag'] == '약점' and dec['pct'] == '33%' and dec['barW'] == '33%'
            and 'low' in dec['barCls'] and dec['meta'] == '최근 오답 2 · 3문제', dec)
        chk('A10 frac 행: 75%·최근 오답 1·중간 막대·약점 아님', frac['acc'] == 75 and frac['rw'] == 1 and (not frac['weak']) and frac['tag'] is None
            and frac['pct'] == '75%' and 'mid' in frac['barCls'] and frac['meta'] == '최근 오답 1 · 4문제', frac)
        chk('A11 all 합계 행: 57%·최근 오답 3·약점', allr['acc'] == 57 and allr['rw'] == 3 and allr['weak'] and allr['meta'] == '최근 오답 3 · 7문제', allr)
        chk('A12 보드 부제: 14개 단원 · 지금까지 7문제', ub1['sub'] == '14개 단원 · 지금까지 7문제', ub1['sub'])
        pg.screenshot(path=str(SHOTS / 'v48_board_stats_ko.png'))
        close_review(pg)

        # 최근 10문제 창: frac에 정답 10번 더 → rw 0, 누적 정답률은 유지
        ok = start_race(pg, 'frac', 'mid')
        pg.wait_for_timeout(200)
        for i in range(10):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(50)
        st2 = pg.evaluate("__mgr.unitStats()")
        chk('A13 최근 10문제 창: 정답 10번 → rw0·h 길이 10·누적 c13 w1 유지',
            st2['frac']['c'] == 13 and st2['frac']['w'] == 1 and len(st2['frac']['h']) == 10 and st2['frac']['h'] == '1'*10,
            {'c': st2['frac']['c'], 'w': st2['frac']['w'], 'h': st2['frac']['h']})
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(450)
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(250)
        open_review(pg)
        ube = pg.evaluate("__mgr.unitBoard()")
        txt_board = pg.evaluate("document.getElementById('unitBoard').innerText")
        decE = [r for r in ube['rows'] if r['id'] == 'dec'][0]
        chk('A14 EN 보드: 제목·단원명·WEAK·최근 오답·버튼 영문(한글 0)',
            ube['title'] == '📊 Unit Weak-Point Board' and decE['name'] == 'Decimals' and decE['tag'] == 'WEAK'
            and 'Recent wrong 2 · 3 answers' == decE['meta'] and decE['reAria'] == 'Decimals weak-point rematch · 20 questions'
            and decE['pdfAria'] == 'Decimals 1-sheet drill PDF' and not re.search(r'[가-힣]', txt_board),
            {'title': ube['title'], 'dec': decE, 'txt': txt_board[:120]})
        pg.screenshot(path=str(SHOTS / 'v48_board_stats_en.png'))
        close_review(pg)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)

        # 새로고침 후에도 누적 통계 유지
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(850)
        enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        open_review(pg)
        ub2 = pg.evaluate("__mgr.unitBoard()")
        f2 = [r for r in ub2['rows'] if r['id'] == 'frac'][0]; d2 = [r for r in ub2['rows'] if r['id'] == 'dec'][0]
        chk('A15 새로고침 후 통계 유지(frac c13 w1 93%·dec 33% 약점)', f2['c'] == 13 and f2['w'] == 1 and f2['acc'] == 93 and d2['acc'] == 33 and d2['weak'], [f2, d2])

        # ============================================================
        # B. 보드 액션 — 단원 약점 리매치 · 드릴 PDF · all 행
        # ============================================================
        pg.evaluate("__mgr.pdfOpts('add', 'mid')")
        pg.click('.ubRow[data-kind="dec"] .ubRe')
        okr = wait_phase(pg, 'run')
        pg.wait_for_timeout(350)
        rem = pg.evaluate("__mgr.rematch()"); stt = pg.evaluate("__mgr.state()"); cur = pg.evaluate("__mgr.cur()"); chip = pg.evaluate("__mgr.rematchChip()")
        chk('B1 소수 행 🎯 → 소수만 20게이트 약점 리매치 시작', okr and rem and rem['kinds'] == ['dec'] and rem['n'] == 20 and stt['gatesTotal'] == 20
            and cur['kind'] == 'dec' and rem['level'] == 'mid', {'rem': rem, 'cur': cur})
        chk('B2 리매치 배지 🎯 소수 · 복습 시트 닫힘', chip['shown'] and '소수' in chip['text']
            and not pg.evaluate("document.getElementById('reviewSheet').classList.contains('on')"), chip)
        pg.screenshot(path=str(SHOTS / 'v48_unit_rematch_dec.png'))
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(450)

        open_review(pg)
        pg.select_option('#pdfLevelSel', 'chal'); pg.wait_for_timeout(250)
        with pg.expect_download(timeout=30000) as dl:
            pg.click('.ubRow[data-kind="frac"] .ubPdf')
        d = dl.value
        mlast = pg.evaluate("()=>__mgr.pdfMeta()")
        chk('B3 분수 행 🖨️ → 선택 난이도(도전) 분수 1장 드릴 PDF 다운로드',
            '분수' in d.suggested_filename and '도전' in d.suggested_filename and mlast and mlast['meta']['kind'] == 'frac'
            and mlast['meta']['level'] == 'chal' and mlast['meta']['hint'] == pg.evaluate("__mgr.pdfHint('frac',true)"),
            {'file': d.suggested_filename, 'kind': mlast['meta']['kind'] if mlast else None,
             'level': mlast['meta']['level'] if mlast else None})
        raw = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
        pb = PDFDIR / 'v48_board_drill_frac_chal.pdf'; pb.write_bytes(raw)
        import fitz
        doc = fitz.open(str(pb))
        mb = [[round(p.rect.width, 2), round(p.rect.height, 2)] for p in doc]
        chk('B4 보드 드릴 PDF 구조: 2쪽 A4·외부링크 0·선택값 반영',
            raw[:8] == b'%PDF-1.4' and doc.page_count == 2 and all(abs(m[0]-595.28) < 0.5 and abs(m[1]-841.89) < 0.5 for m in mb)
            and (b'http://' not in raw and b'https://' not in raw), mb)
        po = pg.evaluate("__mgr.pdfOpts()")
        chk('B5 보드 드릴 클릭 후 드롭다운 선택값 동기화(frac·chal)', po['selKind'] == 'frac' and po['selLevel'] == 'chal' and '분수 · 도전' in po['note'], po)
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(250)

        open_review(pg)
        pg.click('.ubRow[data-kind="all"] .ubRe')
        okr = wait_phase(pg, 'run'); pg.wait_for_timeout(300)
        rem2 = pg.evaluate("__mgr.rematch()")
        chk('B6 전체 랜덤 행 🎯 → 시도한 약한 단원(소수·분수)만 풀에', okr and rem2 and set(rem2['kinds']) <= {'dec', 'frac'} and set(rem2['kinds']) >= {'dec', 'frac'}
            and rem2['n'] == 20, rem2)
        pg.evaluate("__mgr.home()"); pg.wait_for_timeout(450)

        # ============================================================
        # C. 자유연습(FREE)
        # ============================================================
        pg.evaluate("__mgr.setCourse('50')"); pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('setupChip').click()"); pg.wait_for_timeout(350)
        chips = pg.evaluate("Array.from(document.querySelectorAll('#courseChips .chip')).map(b=>b.innerText.replace(/\\s+/g,' ').trim())")
        chk('C0 코스 선택 시트: 4칩(하프·풀·타임·자유연습)', len(chips) == 4 and any('자유연습' in c and '∞' in c for c in chips), chips)
        pg.screenshot(path=str(SHOTS / 'v48_setup_courses.png'))
        pg.evaluate("""()=>{ var bs=document.querySelectorAll('#courseChips .chip'); for(var i=0;i<bs.length;i++) if(bs[i].innerText.indexOf('자유연습')>=0){ bs[i].click(); break; } }""")
        pg.wait_for_timeout(350)
        ruletxt = pg.evaluate("document.getElementById('setupRule').innerText")
        homecourse = pg.evaluate("document.getElementById('setupCourse').textContent")
        chk('C1 자유연습 칩 선택 → 코스 free·규칙 안내·홈 요약', pg.evaluate("__mgr.cfg().course") == 'free' and '시간 제한 없이' in ruletxt and 'LAP' in ruletxt
            and homecourse == '자유연습 ∞', {'course': pg.evaluate("__mgr.cfg().course"), 'home': homecourse})
        pg.evaluate("document.getElementById('setupClose').click()"); pg.wait_for_timeout(200)

        ok = start_race(pg, 'frac', 'mid', 'mid', 'free')
        pg.wait_for_timeout(300)
        st = pg.evaluate("__mgr.state()"); fi = pg.evaluate("__mgr.freeInfo()")
        chk('C2 자유연습 시작: 끝없는 게이트 8개·시간 제한 없음·body.free·LAP 1 칩', ok and st['course'] == 'free' and st['gatesTotal'] == 8
            and st['timeLeft'] == 0 and fi['active'] and fi['endless'] and fi['body'] and fi['lapChip'] == 'LAP 1' and fi['lapShown'],
            {'st': {k: st[k] for k in ['course','gatesTotal','timeLeft','passed']}, 'fi': fi})
        chk('C3 HUD: 시간=경과·게이트=맞힌 수·일시정지 ∞', pg.evaluate("document.getElementById('pauseN').textContent") == '∞'
            and '게이트' in pg.evaluate("document.getElementById('hGate').textContent") and pg.evaluate("getComputedStyle(document.getElementById('lapChip')).display") != 'none'
            and pg.evaluate("getComputedStyle(document.getElementById('paceChip')).display") == 'none',
            pg.evaluate("document.getElementById('hGate').textContent"))
        e1 = pg.evaluate("__mgr.state().elapsed"); pg.wait_for_timeout(700); e2 = pg.evaluate("__mgr.state().elapsed")
        chk('C4 시간이 흘러도 남은 시간이 주는 게 아님(카운트업)', e2 > e1 and pg.evaluate("__mgr.state().timeLeft") == 0 and pg.evaluate("__mgr.state().phase") == 'run', [e1, e2])
        pg.screenshot(path=str(SHOTS / 'v48_free_race_ko.png'))

        for i in range(10):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(55)
        st = pg.evaluate("__mgr.state()"); fi = pg.evaluate("__mgr.freeInfo()")
        chk('C5 정답 10개 → 게이트 10·LAP 2·게이트 계속 보충·콤보 보너스 없음·끝나지 않음',
            st['passed'] == 10 and st['phase'] == 'run' and st['gatesTotal'] >= 16 and st['bonusRaw'] == 0 and st['bonus'] == 0
            and fi['lap'] == 2 and fi['lapChip'] == 'LAP 2', {'passed': st['passed'], 'gates': st['gatesTotal'], 'bonusRaw': st['bonusRaw'], 'lap': fi['lapChip']})

        # 오답 1 → 즉시 오개념 진단 한 줄, 벌점 0
        cur = pg.evaluate("__mgr.cur()")
        wis = [i for i, m in enumerate(cur['mis']) if m]
        pg.evaluate("(i)=>__mgr.wrongAt(i)", wis[0] if wis else 0); pg.wait_for_timeout(150)
        st = pg.evaluate("__mgr.state()"); tip = pg.evaluate("__mgr.whyTip()"); fi = pg.evaluate("__mgr.freeInfo()")
        chk('C6 자유연습 오답: 벌점 +0·콤보 0·보기 잠금·오개념 진단 한 줄 즉시',
            st['pen'] == 0 and st['wrongs'] == 1 and st['combo'] == 0 and st['qIdx'] == 10
            and pg.evaluate("document.getElementById('choices').classList.contains('lock2')")
            and tip['on'] and tip['why'] and tip['misOn'] and tip['mis'].startswith('🎯 ') and '고른 이유' in tip['mis'],
            {'pen': st['pen'], 'tip': tip['text'][:60], 'mis': tip['mis'][:80]})
        chk('C7 진단 기록(lastDiag·diagN)이 현재 문제 유형·오답과 일치', fi['diagN'] == 1 and fi['lastDiag'] and fi['lastDiag']['kind'] == cur['kind']
            and fi['lastDiag']['free'] and tip['mis'].replace('🎯 ', '') == fi['lastDiag']['mis'], fi['lastDiag'])
        pg.screenshot(path=str(SHOTS / 'v48_free_wrong_ko.png'))
        pg.wait_for_timeout(900)
        chk('C8 오개념 진단은 다음 문제로 넘어가기 전까지 유지', pg.evaluate("__mgr.whyTip()")['on'])
        pg.wait_for_timeout(1300)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(150)
        chk('C9 오답 뒤 정답 → 통과(11)·진단 닫힘', pg.evaluate("__mgr.state().passed") == 11 and pg.evaluate("__mgr.whyTip()")['on'] is False,
            pg.evaluate("__mgr.state().passed"))

        # 두 번째 오답(진단 누적) 후 일시정지
        cur = pg.evaluate("__mgr.cur()")
        wis = [i for i, m in enumerate(cur['mis']) if m]
        pg.evaluate("(i)=>__mgr.wrongAt(i)", wis[0] if wis else 0); pg.wait_for_timeout(150)
        chk('C10 두 번째 오답 진단 누적(diagN 2)', pg.evaluate("__mgr.freeInfo().diagN") == 2 and pg.evaluate("__mgr.state().wrongs") == 2,
            pg.evaluate("__mgr.freeInfo().diagN"))
        pg.wait_for_timeout(2100); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(150)
        chk('C11 오답 두 번 뒤 정답 → 게이트 12·wrongs 2·pen 0', pg.evaluate("__mgr.state().passed") == 12 and pg.evaluate("__mgr.state().wrongs") == 2 and pg.evaluate("__mgr.state().pen") == 0,
            {'passed': pg.evaluate("__mgr.state().passed"), 'wrongs': pg.evaluate("__mgr.state().wrongs")})

        pg.evaluate("document.getElementById('pauseBtn').click()"); pg.wait_for_timeout(300)
        fi = pg.evaluate("__mgr.freeInfo()"); pinfo = pg.evaluate("document.getElementById('pauseInfo').textContent")
        chk('C12 일시정지: 충전 0이어도 열림·제목 "연습 잠깐 멈춤"·버튼 "연습 끝내기"·안내',
            pg.evaluate("document.getElementById('pause').classList.contains('on')") and pg.evaluate("__mgr.state().paused")
            and fi['pauseTitle'] == '⏸ 연습 잠깐 멈춤' and fi['quitTxt'] == '연습 끝내기' and '언제든' in pinfo,
            {'title': fi['pauseTitle'], 'quit': fi['quitTxt'], 'info': pinfo})
        pg.screenshot(path=str(SHOTS / 'v48_free_pause_ko.png'))
        e3 = pg.evaluate("__mgr.state().elapsed"); pg.wait_for_timeout(500); e4 = pg.evaluate("__mgr.state().elapsed")
        chk('C13 일시정지 중 경과 시간 멈춤', abs(e4 - e3) < 0.02, [e3, e4])
        pg.evaluate("document.getElementById('resumeBtn').click()")
        t0 = time.time(); resumed = False
        while time.time() - t0 < 12:
            s2 = pg.evaluate("__mgr.state()")
            if not s2['paused'] and not pg.evaluate("document.getElementById('resumeCd').classList.contains('on')"):
                resumed = True; break
            pg.wait_for_timeout(200)
        chk('C14 계속 달리기 → 재개', resumed)

        # 연습 끝내기 → 결과 화면
        pg.evaluate("document.getElementById('pauseBtn').click()"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('quitBtn').click()"); pg.wait_for_timeout(500)
        fr = pg.evaluate("__mgr.freeResult()")
        rb = pg.evaluate("__mgr.rematchBtn()")
        recs = pg.evaluate("__mgr.records()")
        card = pg.evaluate("()=>{var c=document.querySelector('.rcard').getBoundingClientRect(); return {h:Math.round(c.height), top:Math.round(c.top), bottom:Math.round(c.bottom), vh:innerHeight};}")
        chk('C15 연습 끝내기 → 자유연습 결과 화면', fr['screen'] == 'result' and fr['title'] == '🏁 연습 끝!' and fr['flag'] == '자유연습 ∞'
            and fr['net'] == '12게이트' and fr['netLab'] == '12게이트 풀이! · 자유연습' and fr['row1'] == '맞힌 문제' and fr['row2'] == '오답'
            and fr['stopsLab'] == '바퀴' and fr['stops'] == '1바퀴' and fr['hasN4'] and fr['chalDisp'] == 'none' and fr['rank'].startswith('연습 시간'), fr)
        chk('C16 결과: 방금 틀린 유형 안내 + 약점 리매치 버튼(오답 2) + PDF 활성',
            '약점 유형: 분수' in fr['note'] and '약점 리매치' in fr['note'] and rb['hidden'] is False and rb['text'] == '약점 리매치 · 오답 2개'
            and pg.evaluate("!document.getElementById('pdfDrillBtn').disabled") and pg.evaluate("!document.getElementById('pdfWrongBtn').disabled"), {'note': fr['note'], 'rb': rb})
        chk('C17 자유연습은 순위 기록·해금에 남기지 않음(기록 변화 0)·복습 2건', len(recs) == 0 and pg.evaluate("__mgr.review().n") == 2
            and pg.evaluate("__mgr.review().misRows") == 2, len(recs))
        chk('C18 자유연습 결과 카드 한 화면(스크롤 없음)', card['h'] > 0 and card['top'] >= 0 and card['bottom'] <= card['vh'], card)
        lr = pg.evaluate("()=>JSON.parse(localStorage.getItem('race.lastWrong')||'null')")
        chk('C18b 결과 순간 마지막 오답 저장본 = 자유연습(course free·오답 2건, 홈 복습으로 이어짐)',
            lr and lr.get('course') == 'free' and lr.get('rematch') is None and len(lr.get('items', [])) == 2, {'course': lr and lr.get('course'), 'n': lr and len(lr.get('items', []))})
        pg.screenshot(path=str(SHOTS / 'v48_free_result_ko.png'))

        # 결과의 약점 리매치 → 분수만 20게이트
        pg.evaluate("document.getElementById('rRematchBtn').click()")
        okr = wait_phase(pg, 'run'); pg.wait_for_timeout(350)
        rem3 = pg.evaluate("__mgr.rematch()"); cur3 = pg.evaluate("__mgr.cur()"); st3 = pg.evaluate("__mgr.state()")
        chk('C19 자유연습 결과 🎯 → 방금 틀린 분수만 20게이트 리매치(일반 주행)', okr and rem3 and rem3['kinds'] == ['frac'] and rem3['n'] == 20
            and st3['gatesTotal'] == 20 and cur3['kind'] == 'frac' and not pg.evaluate("document.body.classList.contains('free')"), rem3)
        pg.evaluate("__mgr.finishNow()")
        chk('C20 리매치 완주 → 결과', wait_screen(pg, 'result', 25))
        pg.wait_for_timeout(400)
        chk('C21 리매치 결과 문구 유지', pg.evaluate("document.getElementById('rRank').textContent").startswith('🎯 약점 리매치'))
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)

        # 홈 복습: 마지막 오답 저장본이 자유연습 것 + 단원 통계에 자유연습 답안도 누적
        hr = pg.evaluate("__mgr.homeReview()")
        open_review(pg)
        head = pg.evaluate("document.getElementById('reviewHead').textContent")
        ub3 = pg.evaluate("__mgr.unitBoard()")
        f3 = [r for r in ub3['rows'] if r['id'] == 'frac'][0]
        chk('C22 리매치 결과 뒤 홈 복습은 v47대로 리매치 저장본(완벽→오답 0건·🎯 헤더)',
            hr['n'] == 0 and '🎯 약점 리매치' in head and '분수' in head, {'head': head, 'hr': hr})
        chk('C23 자유연습 답안도 단원 통계에 누적(frac: 13+12=25정답·3오답 → 89%·최근 오답 2)',
            f3['c'] == 25 and f3['w'] == 3 and f3['acc'] == 89 and f3['rw'] == 2 and f3['meta'] == '최근 오답 2 · 28문제', f3)

        # 자유연습 결과 1장 드릴 PDF는 '방금 틀린 유형'으로
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)
        ok = start_race(pg, 'dec', 'mid', 'mid', 'free')
        pg.wait_for_timeout(250)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200); pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(150)
        chk('C24 free dec에서 종료 함수 → 결과', pg.evaluate("__mgr.finishFree()") is True and pg.evaluate("document.body.getAttribute('data-screen')") == 'result')
        pg.wait_for_timeout(300)
        fr2 = pg.evaluate("__mgr.freeResult()")
        with pg.expect_download(timeout=30000) as dl2:
            pg.click('#pdfDrillBtn')
        d2 = dl2.value; m2 = pg.evaluate("()=>__mgr.pdfMeta()")
        chk('C25 자유연습 결과 1장 드릴 PDF → 방금 틀린 소수 드릴·안내 문구',
            fr2['note'].startswith('약점 유형: 소수') and '소수' in d2.suggested_filename and m2 and m2['meta']['kind'] == 'dec' and m2['pages'] == 2,
            {'file': d2.suggested_filename, 'note': fr2['note'], 'kind': m2['meta']['kind'] if m2 else None})

        # 오답 없는 자유연습 결과
        pg.evaluate("document.getElementById('retryBtn').click()")
        okr = wait_phase(pg, 'run'); pg.wait_for_timeout(2300)
        for i in range(3):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(60)
        pg.evaluate("__mgr.finishFree()"); pg.wait_for_timeout(350)
        fr3 = pg.evaluate("__mgr.freeResult()"); rb3 = pg.evaluate("__mgr.rematchBtn()")
        chk('C26 한 번 더 → 자유연습 재시작·오답 0 결과(완벽 문구·리매치 숨김·0바퀴)',
            okr and fr3['screen'] == 'result' and fr3['net'] == '3게이트' and fr3['note'] == '이번 연습은 오답이 없어요 — 완벽해요!'
            and rb3['hidden'] is True and fr3['stops'] == '0바퀴', {'fr': fr3, 'rb': rb3})
        pg.screenshot(path=str(SHOTS / 'v48_free_result_perfect.png'))

        # ============================================================
        # D. EN 자유연습 결과 · 미저장 · 복귀
        # ============================================================
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(400)
        txt_card = pg.evaluate("document.querySelector('.rcard').innerText")
        frE = pg.evaluate("__mgr.freeResult()")
        chk('D1 EN 자유연습 결과: 영문 제목·라벨·문구(한글 0)',
            frE['title'] == '🏁 Practice complete!' and frE['flag'] == 'FREE ∞' and frE['row1'] == 'Correct' and frE['row2'] == 'Wrong'
            and frE['stopsLab'] == 'Laps' and frE['note'] == 'No wrong answers — great practice!' and frE['rank'].startswith('Practice time')
            and not re.search(r'[가-힣]', txt_card), {'title': frE['title'], 'note': frE['note'], 'txt': txt_card[:150]})
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)

        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)
        chk('D2 로비 복귀: body.free 해제·코스 유지·이어하기 저장 없음',
            not pg.evaluate("document.body.classList.contains('free')") and pg.evaluate("__mgr.cfg().course") == 'free'
            and pg.evaluate("__mgr.saved()") is None and pg.evaluate("__mgr.homeReview().n") == 0, pg.evaluate("__mgr.saved()"))
        # 다른 코스 결과 라벨 원복 확인(자유연습 LAPS 라벨이 일반 결과에 새지 않음)
        ok = start_race(pg, 'add', 'mid', 'mid', '50')
        pg.evaluate("__mgr.finishNow()")
        chk('D3 일반 레이스 결과', wait_screen(pg, 'result', 25))
        pg.wait_for_timeout(300)
        chk('D4 일반 결과: Gate Stops 라벨 원복·LAPS 미노출',
            pg.evaluate("document.getElementById('rStopsLab').textContent") == '게이트 정지'
            and not pg.evaluate("document.getElementById('rRows').classList.contains('n4')"), pg.evaluate("document.getElementById('rStopsLab').textContent"))
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(400)

        errs = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('D5 콘솔 오류 0', not errs, errs[:4])

        b.close()
    if srv: srv.shutdown()
    ok = sum(1 for r in RESULTS if r['ok']); tot = len(RESULTS)
    print('\n==== V48 NEW %d/%d PASS ====' % (ok, tot))
    for r in RESULTS:
        if not r['ok']: print('FAILED:', r['name'], '|', r['extra'][:300])
    (ROOT / (os.environ.get('OUT', 'verify_v48_new_results.json'))).write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(0 if ok == tot else 1)

if __name__ == '__main__':
    main()
