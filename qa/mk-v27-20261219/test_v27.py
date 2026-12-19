#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v27 — 이슈 #6 Codex P1 3건(R26-01~03) + MK-06/07/09 + MK-01~04 회귀 + 오프라인.
로컬 서버: 이 스크립트가 /workspace/work 를 루트로 127.0.0.1:8891 에서 직접 띄운다.
"""
import json, os, sys, time, traceback, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE

ROOT = Path('/workspace/work/happystudy/qa/mk-v27-20261219')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8891/happystudy/middle-korean/')
LETTERS = '①②③④⑤'
RESULTS = []
CUR = {'group': ''}


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_local_server():
    if os.environ.get('MK_URL'):
        return None
    handler = functools.partial(_QuietHandler, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8891), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.4)
    return srv


def wait_result(pg, timeout=4000):
    pg.wait_for_function("() => { var r = document.getElementById('result'); return r && !r.hidden; }", timeout=timeout)
    pg.wait_for_timeout(120)


def chk(name, cond, extra=''):
    RESULTS.append({'group': CUR['group'], 'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:240] if str(extra) else ''), flush=True)


def shot(pg, name):
    try:
        pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception:
        pass


def keys_map(pg):
    return pg.evaluate("""() => {
      const m = {};
      for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) {
        m[q.id] = { a: q.a, len: q.choices.length, choices: q.choices, why: q.why, note: q.note, grade: q.grade, area: ar.id };
      }
      return m;
    }""")


def store(pg):
    return pg.evaluate("""() => Object.fromEntries(Object.entries(localStorage).map(([k,v])=>{ try{return [k, JSON.parse(v)];}catch(e){ return [k, v]; } }))""")


def enter(pg):
    pg.wait_for_timeout(350)
    if pg.evaluate("document.body.classList.contains('ts-on')"):
        pg.locator('#tsStart').click()
        pg.wait_for_timeout(150)


def tap(pg, sel, wait=120):
    pg.locator(sel).first.click()
    if wait:
        pg.wait_for_timeout(wait)


def visible(pg, sel):
    return pg.locator(sel).first.is_visible()


def eclick(pg, sel):
    pg.evaluate("(s)=>{const e=document.querySelector(s); if(e) e.click();}", sel)


def new_page(ctx):
    pg = ctx.new_page()
    return attach(pg)


def attach(pg):
    errs, cons = [], []
    pg.set_default_timeout(6000)
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: cons.append(m.text[:200]) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
    pg._errs = errs
    pg._cons = cons
    return pg


def new_context(b):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    return ctx


def start_exam(pg, gi, rnd):
    enter(pg)
    tap(pg, '#ctaStart')
    tap(pg, '[data-eg="%d"]' % gi)
    tap(pg, '[data-er="%s"]' % rnd)
    tap(pg, '#exStartBtn')
    pg.wait_for_timeout(150)


def submit_omr(pg):
    tap(pg, '#exOmr')
    tap(pg, '#omrSubmit')
    if visible(pg, '#omrSubmit'):
        tap(pg, '#omrSubmit')
    wait_result(pg)


# ---------------------------------------------------------------- MK-01
def group_mk01(b, ctx, pg):
    CUR['group'] = 'MK-01'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
    km = keys_map(pg)
    chk('bank 1000 questions', len(km) == 1000, len(km))
    from collections import Counter
    dist = Counter(v['a'] for v in km.values())
    chk('bank answer positions spread (① no longer dominant)', dist[0] < 260 and all(dist[i] > 180 for i in range(4)) and dist[4] > 60,
        dict(sorted(dist.items())))
    byg = {}
    for v in km.values():
        byg.setdefault(v['grade'], Counter())[v['a']] += 1
    chk('per-grade spread', all(max(c.values()) / sum(c.values()) < 0.36 for c in byg.values()),
        {g: dict(sorted(c.items())) for g, c in sorted(byg.items())})
    chk('4-choice answers no longer all ①', sum(1 for v in km.values() if v['len'] == 4 and v['a'] == 0) < 150,
        sum(1 for v in km.values() if v['len'] == 4 and v['a'] == 0))

    # 시험 출제 분포 (학년 × 회차 표본)
    ex_stats = []
    for gi, gname in enumerate(['m1', 'm2', 'm3', 'h1']):
        for rnd in (['6월', '11월'] if gname != 'h1' else ['3월', '11월']):
            for it in range(4):
                eclick(pg, '#ctaStart'); pg.wait_for_timeout(20)
                eclick(pg, '[data-eg="%d"]' % gi)
                eclick(pg, '[data-er="%s"]' % rnd)
                eclick(pg, '#exStartBtn'); pg.wait_for_timeout(30)
                d = store(pg)['mid_kor_exam']
                c = Counter(km[q]['a'] for q in d['ids'])
                ex_stats.append({'g': gname, 'r': rnd, 'c': [c[i] for i in range(5)]})
                eclick(pg, '#exQuit'); pg.wait_for_timeout(60)
                pg.evaluate("localStorage.removeItem('mid_kor_exam')")
    mx0 = max(x['c'][0] for x in ex_stats)
    avg = [round(sum(x['c'][i] for x in ex_stats) / len(ex_stats), 1) for i in range(5)]
    chk('exam draws: ① share never dominant (max <= 40%)', mx0 / 45 <= 0.40, 'max ① %d/45 (%.0f%%) avg=%s n=%d' % (mx0, mx0 / 45 * 100, avg, len(ex_stats)))
    chk('exam draws: all positions appear on average', all(a > 3 for a in avg), avg)

    # 고1 11월: 45문항 모두 ① 선택 → 점수가 정답 키와 일치하고 쏠림 없음
    eclick(pg, '#ctaStart'); pg.wait_for_timeout(20)
    eclick(pg, '[data-eg="3"]')
    eclick(pg, '[data-er="11월"]')
    eclick(pg, '#exStartBtn'); pg.wait_for_timeout(60)
    d0 = store(pg)['mid_kor_exam']
    ids = d0['ids']
    expect = sum(1 for q in ids if km[q]['a'] == 0)
    for j in range(45):
        pg.evaluate("document.querySelector('#exChoices .choice:nth-child(1)').click()")
        pg.evaluate("document.getElementById('exNext').click()")
    pg.wait_for_timeout(160)
    shot(pg, 'mk01-all-one-omr')
    d1 = store(pg)['mid_kor_exam']
    chk('all-① answers stored 45', d1['answers'] == [0] * 45, d1['answers'][:5])
    tap(pg, '#omrSubmit'); pg.wait_for_timeout(100)
    if visible(pg, '#omrSubmit'):
        tap(pg, '#omrSubmit')
    pg.wait_for_timeout(300)
    score = int(pg.locator('#scoreNum').inner_text())
    chk('all-① score == static answer key count (not 37/45)', score == expect, 'score=%d expect=%d' % (score, expect))
    chk('all-① share < 40% (v25 was 82%)', score / 45 < 0.40, '%.0f%%' % (score / 45 * 100))
    shot(pg, 'mk01-all-one-result')
    chk('result score message shows auto?', '자동' not in pg.locator('#scoreMsg').inner_text(), pg.locator('#scoreMsg').inner_text()[:60])

    # 해설·정답 번호·보기 순서 대응 45문항 전수 확인
    tap(pg, '#reviewBtn'); pg.wait_for_timeout(200)
    bad = []
    for j in range(45):
        q = km[ids[j]]
        import re as _re
        dom = pg.evaluate("""() => ({
          texts: Array.from(document.querySelectorAll('#exChoices .choice .txt')).map(e => e.textContent),
          correctIdx: Array.from(document.querySelectorAll('#exChoices .choice')).findIndex(e => e.classList.contains('correct')),
          verdict: document.getElementById('exVerdict').textContent,
          note: document.getElementById('exNote').textContent,
          why: document.getElementById('exWhy').textContent
        })""")
        strip = lambda s: _re.sub('<[^>]*>', '', s)
        if dom['texts'] != [strip(x) for x in q['choices']]:
            bad.append((j, 'choice text/order'))
        if dom['correctIdx'] != q['a']:
            bad.append((j, 'correct idx %s != %s' % (dom['correctIdx'], q['a'])))
        if ('정답 ' + LETTERS[q['a']]) not in dom['verdict']:
            bad.append((j, 'verdict letter'))
        if dom['note'] != strip(q['note']) or dom['why'] != strip(q['why']):
            bad.append((j, 'explanation text mismatch'))
        if j < 44:
            pg.evaluate("document.getElementById('exNext').click()")
    chk('review: 45/45 choice order·correct index·정답 번호·해설 일치', not bad, bad[:5])
    tap(pg, '#exNext'); pg.wait_for_timeout(150)  # 결과로
    chk('review returns to result', visible(pg, '#result'))
    chk('no page/console errors in MK-01 flow', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))

    # 이어풀기: 저장된 보기 순서·정답 매핑 유지 (같은 페이지에서 저장소만 비우고 새로 시작)
    pg.evaluate("localStorage.clear()")
    pg.reload(); pg.wait_for_timeout(650); enter(pg); km = keys_map(pg)
    start_exam(pg, 1, '6월')
    d = store(pg)['mid_kor_exam']; ids = d['ids']; q0 = km[ids[0]]
    before = pg.evaluate("Array.from(document.querySelectorAll('#exChoices .choice .txt')).map(e=>e.textContent)")
    pick = (q0['a'] + 1) % q0['len']
    pg.locator('#exChoices .choice:nth-child(%d)' % (pick + 1)).click(); pg.wait_for_timeout(120)
    tap(pg, '#exQuit'); pg.wait_for_timeout(350)
    chk('quit mid-exam → home CTA shows 이어서 풀기', '이어' in pg.locator('#ctaTT').inner_text(), pg.locator('#ctaTT').inner_text())
    pg.reload(); pg.wait_for_timeout(650); enter(pg)
    tap(pg, '#ctaStart')
    chk('resume panel visible after reload', visible(pg, '#exResumeGo'), pg.locator('#exResumeMeta').inner_text() if visible(pg, '#exResumeMeta') else '')
    tap(pg, '#exResumeGo'); pg.wait_for_timeout(200)
    chk('after resume, first unanswered (Q2) is shown', pg.locator('#exPos').inner_text().replace(' ', '') == '2/45', pg.locator('#exPos').inner_text())
    pg.evaluate("document.getElementById('exPrev').click()"); pg.wait_for_timeout(120)
    after = pg.evaluate("Array.from(document.querySelectorAll('#exChoices .choice .txt')).map(e=>e.textContent)")
    pickedIdx = pg.evaluate("Array.from(document.querySelectorAll('#exChoices .choice')).findIndex(e=>e.classList.contains('picked'))")
    chk('resume keeps choice order', before == after, before[:2])
    chk('resume keeps stored answer at same choice meaning', pickedIdx == pick and after[pickedIdx] == before[pick], (pick, pickedIdx))
    d2 = store(pg)['mid_kor_exam']
    chk('resume keeps ids/startedAt/answers/ts', d2['ids'] == d['ids'] and d2['startedAt'] == d['startedAt'] and d2['answers'][0] == pick and d2.get('v') == 26, (d2.get('v'), d2['answers'][0]))
    # 이어서 정답으로 바꾼 뒤 제출 → 1점
    pg.locator('#exChoices .choice:nth-child(%d)' % (q0['a'] + 1)).click(); pg.wait_for_timeout(120)
    tap(pg, '#exOmr'); tap(pg, '[data-oi="44"]'); tap(pg, '#exNext')
    tap(pg, '#omrSubmit'); pg.wait_for_timeout(120)
    if visible(pg, '#omrSubmit'):
        tap(pg, '#omrSubmit')
    pg.wait_for_timeout(250)
    chk('resumed exam grades by same meaning (score 1)', pg.locator('#scoreNum').inner_text().strip() == '1', pg.locator('#scoreNum').inner_text())
    chk('no errors in resume flow', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ---------------------------------------------------------------- MK-02
def group_mk02(b, ctx, pg):
    CUR['group'] = 'MK-02'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg)
    start_exam(pg, 0, '6월')
    pg.locator('#exChoices .choice:nth-child(1)').click(); tap(pg, '#exNext')
    pg.locator('#exChoices .choice:nth-child(3)').click(); pg.wait_for_timeout(120)
    d = store(pg)['mid_kor_exam']
    chk('setup: 2 answers saved', d['answers'][:2] == [0, 2], d['answers'][:3])
    tap(pg, '#exQuit'); pg.wait_for_timeout(350)
    tap(pg, '#ctaStart'); pg.wait_for_timeout(150)
    chk('sheet shows saved exam', visible(pg, '#exResumeGo'), pg.locator('#exResumeMeta').inner_text())
    shot(pg, 'mk02-existing-sheet')
    pg.locator('#exStartBtn').scroll_into_view_if_needed()
    shot(pg, 'mk02-existing-bottom')
    tap(pg, '#exStartBtn')
    chk('MK-02 start button opens delete confirm (not silent overwrite)', visible(pg, '#examConfirm'), pg.locator('#examConfirmDesc').inner_text()[:100])
    chk('confirm text shows answer count & remaining time', ('2문항' in pg.locator('#examConfirmDesc').inner_text()) and ('남은 시간' in pg.locator('#examConfirmDesc').inner_text()), pg.locator('#examConfirmDesc').inner_text())
    shot(pg, 'mk02-confirm')
    d_now = store(pg)['mid_kor_exam']
    chk('before confirm stored exam unchanged', d_now['ids'] == d['ids'] and d_now['answers'] == d['answers'] and d_now['startedAt'] == d['startedAt'], d_now['answers'][:3])
    tap(pg, '#examConfirmCancel'); pg.wait_for_timeout(200)
    chk('cancel closes confirm', not visible(pg, '#examConfirm'))
    chk('cancel keeps exam sheet open', visible(pg, '#exResumeGo'))
    d_after = store(pg)['mid_kor_exam']
    chk('cancel keeps answers·ids·startedAt·ts', d_after['ids'] == d['ids'] and d_after['answers'] == d['answers'] and d_after['startedAt'] == d['startedAt'] and d_after.get('ts') == d.get('ts'), d_after['answers'][:3])
    shot(pg, 'mk02-after-cancel')
    # 취소 후 이어서 풀기 → 같은 문항·같은 남은 시간
    tap(pg, '#exResumeGo'); pg.wait_for_timeout(200)
    chk('after cancel, resume continues at 3rd question', pg.locator('#exPos').inner_text().replace(' ', '') == '3/45', pg.locator('#exPos').inner_text())
    chk('after cancel, saved exam still the same', store(pg)['mid_kor_exam']['startedAt'] == d['startedAt'])
    tap(pg, '#exQuit'); pg.wait_for_timeout(300)

    # 새로 시작 버튼(이어풀기 패널) 경로 — 확인/취소
    tap(pg, '#ctaStart'); pg.wait_for_timeout(120)
    tap(pg, '#exResumeDrop')
    chk('resume-drop opens confirm', visible(pg, '#examConfirm') and pg.locator('#examConfirmOk').inner_text().strip() == '삭제하기', pg.locator('#examConfirmDesc').inner_text()[:80])
    tap(pg, '#examConfirmCancel'); pg.wait_for_timeout(180)
    chk('resume-drop cancel keeps saved exam', store(pg)['mid_kor_exam']['startedAt'] == d['startedAt'] and store(pg)['mid_kor_exam']['answers'] == d['answers'])
    tap(pg, '#exResumeDrop'); pg.wait_for_timeout(120)
    tap(pg, '#examConfirmOk'); pg.wait_for_timeout(220)
    chk('resume-drop confirm removes saved exam', store(pg).get('mid_kor_exam') is None, store(pg).get('mid_kor_exam'))
    chk('resume panel hidden after drop', not visible(pg, '#exResumeGo'))
    tap(pg, '#exSheetClose'); pg.wait_for_timeout(200)

    # 다른 시험을 시작하려 할 때도 확인
    start_exam(pg, 0, '6월')
    d2 = store(pg)['mid_kor_exam']
    pg.locator('#exChoices .choice:nth-child(1)').click(); pg.wait_for_timeout(100)
    tap(pg, '#exQuit'); pg.wait_for_timeout(300)
    tap(pg, '#ctaStart'); tap(pg, '[data-eg="1"]'); tap(pg, '[data-er="3월"]'); tap(pg, '#exStartBtn')
    chk('different exam start also confirms', visible(pg, '#examConfirm'), pg.locator('#examConfirmDesc').inner_text()[:90])
    tap(pg, '#examConfirmCancel'); pg.wait_for_timeout(150)
    chk('cancel keeps previous saved exam', store(pg)['mid_kor_exam']['startedAt'] == d2['startedAt'])
    tap(pg, '#exStartBtn'); pg.wait_for_timeout(120)
    tap(pg, '#examConfirmOk'); pg.wait_for_timeout(220)
    d3 = store(pg)['mid_kor_exam']
    chk('confirm OK starts new exam (m2 3월, fresh answers)', d3['gi'] == 1 and d3['round'] == '3월' and all(a is None for a in d3['answers']) and d3['startedAt'] >= d2['startedAt'], (d3['gi'], d3['round'], d3['answers'][:2]))
    chk('confirm dialog closed', not visible(pg, '#examConfirm'))
    # 취소 후 새로고침해도 기존 답안 유지되는지(저장 시각 변동 없음) — 위에서 d 그대로 확인
    chk('no errors in MK-02 flow', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ---------------------------------------------------------------- MK-03
def group_mk03(b, ctx, pg):
    CUR['group'] = 'MK-03'
    attach(pg)
    pg.clock.install()
    pg.goto(URL); pg.wait_for_timeout(500); enter(pg); km = keys_map(pg)
    start_exam(pg, 2, '9월')
    d = store(pg)['mid_kor_exam']; ids = d['ids']; q0 = km[ids[0]]
    pg.locator('#exChoices .choice:nth-child(%d)' % (q0['a'] + 1)).click(); pg.wait_for_timeout(100)
    tap(pg, '#exQuit'); pg.wait_for_timeout(250)
    tap(pg, '#ctaStart'); pg.wait_for_timeout(120)
    shot(pg, 'mk03-before-expiry-sheet')
    tap(pg, '#exSheetClose'); pg.wait_for_timeout(150)
    pg.clock.fast_forward(4_802_000)
    elapsed = pg.evaluate('Date.now()') - d['startedAt']
    chk('MK-03 clock passed 80 minutes', elapsed >= 80 * 60 * 1000, elapsed)
    shot(pg, 'mk03-expired-before-reload')
    pg.reload(); pg.wait_for_timeout(900); enter(pg)
    pg.wait_for_timeout(500)
    st = store(pg)
    chk('expired exam auto-graded: saved exam cleared', st.get('mid_kor_exam') is None, st.get('mid_kor_exam'))
    last = st.get('mid_kor_exam_last')
    chk('auto-graded result preserved (1/45, auto)', bool(last) and last.get('auto') is True and last.get('correct') == 1 and last.get('total') == 45, {k: last.get(k) for k in ('auto', 'correct', 'total', 'label')} if last else None)
    chk('graded ledger records fingerprint (1회 집계 장부)', isinstance(st.get('mid_kor_exam_graded'), dict) and len(st.get('mid_kor_exam_graded')) == 1, st.get('mid_kor_exam_graded'))
    chk('stats applied once: 1 answered (attempts 1, solved 1, correct 1)', str(st.get('mid_kor_total_attempts')) == '1' and str(st.get('mid_kor_total_solved')) == '1' and str(st.get('mid_kor_total_correct')) == '1', (st.get('mid_kor_total_attempts'), st.get('mid_kor_total_solved'), st.get('mid_kor_total_correct')))
    chk('stats.exam = 1 / 1 (unanswered not counted, MK-06)', (st.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 1 and (st.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 1, st.get('mid_kor_stats', {}).get('exam'))
    chk('wrong list NOT filled for unanswered (MK-06: 0)', len(st.get('mid_kor_wrong_list') or []) == 0, len(st.get('mid_kor_wrong_list') or []))
    chk('result record keeps 45 total / 1 correct / 44 missed', last.get('total') == 45 and last.get('correct') == 1 and len(last.get('missed') or []) == 44, (last.get('total'), last.get('correct'), len(last.get('missed') or [])))
    chk('home notice visible with score', visible(pg, '#examNotice') and '1/45' in pg.locator('#examNoticeText').inner_text(), pg.locator('#examNoticeText').inner_text() if visible(pg, '#examNoticeText') else '')
    shot(pg, 'mk03-home-notice')
    before_second = json.dumps({k: st.get(k) for k in ('mid_kor_total_attempts', 'mid_kor_total_solved', 'mid_kor_total_correct', 'mid_kor_stats', 'mid_kor_wrong_list', 'mid_kor_exam_graded')}, sort_keys=True)
    pg.reload(); pg.wait_for_timeout(900); enter(pg); pg.wait_for_timeout(400)
    st2 = store(pg)
    after_second = json.dumps({k: st2.get(k) for k in ('mid_kor_total_attempts', 'mid_kor_total_solved', 'mid_kor_total_correct', 'mid_kor_stats', 'mid_kor_wrong_list', 'mid_kor_exam_graded')}, sort_keys=True)
    chk('reload after auto-grade does NOT double count', before_second == after_second, (st2.get('mid_kor_total_solved'), st2.get('mid_kor_total_correct')))
    chk('notice still shown after reload', visible(pg, '#examNotice'), pg.locator('#examNoticeText').inner_text() if visible(pg, '#examNoticeText') else '')
    shot(pg, 'mk03-home-notice-reload')
    tap(pg, '#examNoticeView'); pg.wait_for_timeout(250)
    chk('결과 보기 opens preserved result (1/45)', visible(pg, '#result') and pg.locator('#scoreNum').inner_text().strip() == '1' and '자동으로 채점했습니다' in pg.locator('#scoreMsg').inner_text(), pg.locator('#scoreMsg').inner_text()[:90])
    shot(pg, 'mk03-result')
    tap(pg, '#reviewBtn'); pg.wait_for_timeout(200)
    chk('review of auto-graded exam shows first answer 정답', '정답입니다' in pg.locator('#exVerdict').inner_text(), pg.locator('#exVerdict').inner_text()[:60])
    shot(pg, 'mk03-review')
    tap(pg, '#exQuit'); pg.wait_for_timeout(150); tap(pg, '#homeBtn'); pg.wait_for_timeout(250)
    chk('home notice cleared after viewing result', not visible(pg, '#examNotice'))

    # 재접속 없이(탭으로 돌아올 때) 만료 감지
    start_exam(pg, 0, '3월')
    d2 = store(pg)['mid_kor_exam']; ids2 = d2['ids']; qq = km[ids2[0]]
    pg.locator('#exChoices .choice:nth-child(%d)' % (qq['a'] + 1)).click(); pg.wait_for_timeout(100)
    tap(pg, '#exQuit'); pg.wait_for_timeout(250)
    pg.clock.fast_forward(4_802_000)
    pg.evaluate("window.dispatchEvent(new Event('focus'))")
    pg.wait_for_timeout(700)
    st3 = store(pg)
    chk('focus/visibility return auto-grades expired exam once', st3.get('mid_kor_exam') is None and st3.get('mid_kor_exam_last', {}).get('key') != last.get('key') and st3.get('mid_kor_exam_last', {}).get('correct') == 1 and str(st3.get('mid_kor_total_attempts')) == '2' and str(st3.get('mid_kor_total_solved')) == '2' and str(st3.get('mid_kor_total_correct')) == '2',
        (st3.get('mid_kor_total_attempts'), st3.get('mid_kor_total_solved'), st3.get('mid_kor_total_correct'), st3.get('mid_kor_exam_last', {}).get('correct')))
    shot(pg, 'mk03-focus-home-notice')
    pg.evaluate("window.dispatchEvent(new Event('focus'))"); pg.wait_for_timeout(500)
    st4 = store(pg)
    chk('repeated focus does NOT double count', str(st4.get('mid_kor_total_attempts')) == '2' and str(st4.get('mid_kor_total_solved')) == '2' and str(st4.get('mid_kor_total_correct')) == '2', (st4.get('mid_kor_total_attempts'), st4.get('mid_kor_total_solved'), st4.get('mid_kor_total_correct')))
    chk('no errors in MK-03 flow', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ---------------------------------------------------------------- MK-04
def group_mk04(b, ctx, pg):
    CUR['group'] = 'MK-04'
    attach(pg)
    pa = pg
    pa.goto(URL); pa.wait_for_timeout(600); enter(pa); km = keys_map(pa)
    start_exam(pa, 1, '9월')
    d = store(pa)['mid_kor_exam']; ids = d['ids']
    pa.locator('#exChoices .choice:nth-child(1)').click(); pa.wait_for_timeout(150)
    # B 탭: 같은 시험을 이어서 연다
    pb = new_page(ctx)
    pb.goto(URL); pb.wait_for_timeout(600); enter(pb)
    tap(pb, '#ctaStart')
    chk('tab B sees resume panel', visible(pb, '#exResumeGo'), pb.locator('#exResumeMeta').inner_text())
    tap(pb, '#exResumeGo'); pb.wait_for_timeout(250)
    chk('tab B resumes same test at Q2', pb.evaluate("JSON.parse(localStorage.getItem('mid_kor_exam')).startedAt") == d['startedAt'] and pb.locator('#exPos').inner_text().replace(' ', '') == '2/45', pb.locator('#exPos').inner_text())
    pb.locator('#exChoices .choice:nth-child(2)').click(); pb.wait_for_timeout(250)
    shot(pb, 'mk04-tab-b')
    chk('tab B saved Q2', store(pb)['mid_kor_exam']['answers'][:3] == [0, 1, None], store(pb)['mid_kor_exam']['answers'][:3])
    # A 탭: 3번 문항으로 가서 답한다
    tap(pa, '#exNext'); tap(pa, '#exNext'); pa.wait_for_timeout(200)
    chk('tab A at Q3', pa.locator('#exPos').inner_text().replace(' ', '') == '3/45', pa.locator('#exPos').inner_text())
    pa.locator('#exChoices .choice:nth-child(3)').click(); pa.wait_for_timeout(350)
    shot(pa, 'mk04-tab-a')
    da = store(pa)['mid_kor_exam']
    chk('MK-04 A save merges B\'s Q2: [1,2,3] all kept', da['answers'][:3] == [0, 1, 2], da['answers'][:3])
    # A의 답안지에도 3문항 모두 반영
    tap(pa, '#exOmr'); pa.wait_for_timeout(150)
    done_a = pa.evaluate("document.querySelectorAll('#omrGrid .omr-b.done').length")
    chk('tab A OMR shows 3 answered', done_a == 3, done_a)
    shot(pa, 'mk04-tab-a-omr')
    pa.locator('#omrClose').click(); pa.wait_for_timeout(250)
    # B도 storage 이벤트로 A의 Q3을 합쳤는지
    pb.wait_for_timeout(400)
    tap(pb, '#exOmr'); pb.wait_for_timeout(150)
    done_b = pb.evaluate("document.querySelectorAll('#omrGrid .omr-b.done').length")
    chk('tab B syncs A\'s Q3 (storage event) → 3 answered', done_b == 3, done_b)
    shot(pb, 'mk04-tab-b-omr')
    pb.locator('#omrClose').click(); pb.wait_for_timeout(150)
    # B 새로고침 후에도 3답 유지
    pb.reload(); pb.wait_for_timeout(650); enter(pb)
    tap(pb, '#ctaStart'); tap(pb, '#exResumeGo'); pb.wait_for_timeout(200)
    db = store(pb)['mid_kor_exam']
    chk('reload B keeps all 3 answers', db['answers'][:3] == [0, 1, 2], db['answers'][:3])
    chk('reload B resumes at Q4', pb.locator('#exPos').inner_text().replace(' ', '') == '4/45', pb.locator('#exPos').inner_text())
    resync = pb.evaluate("Array.from(document.querySelectorAll('#exChoices .choice')).findIndex(e=>e.classList.contains('picked'))")
    chk('reloaded B has no picked choice on new Q4', resync == -1, resync)
    shot(pb, 'mk04-tab-reopen')
    pb.close()

    # 반대 순서 + 같은 문항 충돌 (저장소만 비우고 같은 페이지 재사용)
    pa.evaluate("localStorage.clear()")
    pa.reload(); pa.wait_for_timeout(650); attach(pa); enter(pa); km = keys_map(pa)
    start_exam(pa, 2, '3월')
    d = store(pa)['mid_kor_exam']
    pb = new_page(ctx)
    pb.goto(URL); pb.wait_for_timeout(600); enter(pb)
    tap(pb, '#ctaStart'); tap(pb, '#exResumeGo'); pb.wait_for_timeout(200)
    # B가 1번 답(②), A는 3번으로 가서 답(③) — 반대 순서
    pb.locator('#exChoices .choice:nth-child(2)').click(); pb.wait_for_timeout(250)
    tap(pa, '#exNext'); tap(pa, '#exNext'); pa.locator('#exChoices .choice:nth-child(3)').click(); pa.wait_for_timeout(350)
    chk('reverse order merge keeps Q1(B) & Q3(A)', store(pa)['mid_kor_exam']['answers'][:3] == [1, None, 2], store(pa)['mid_kor_exam']['answers'][:3])
    # 같은 문항(Q1) 충돌: B가 ①로 바꾸고, A(스토리지 이벤트 수신 후) 2번 답 → 최신 B의 ①이 유지
    pb.wait_for_timeout(300)
    pb.locator('#exChoices .choice:nth-child(1)').click(); pb.wait_for_timeout(300)
    chk('same-question conflict: latest edit (B ①) wins', store(pb)['mid_kor_exam']['answers'][0] == 0, store(pb)['mid_kor_exam']['answers'][:3])
    pa.locator('#exChoices .choice:nth-child(1)').click() if False else None
    # A가 다른 문항(2번)을 새로 답해도, 오래된 A의 Q1 값으로 덮어쓰지 않는다
    pa.wait_for_timeout(300)
    tap(pa, '#exPrev'); pa.wait_for_timeout(100)
    pa.locator('#exChoices .choice:nth-child(4)').click(); pa.wait_for_timeout(350)
    ans = store(pa)['mid_kor_exam']['answers']
    chk('stale tab A does not overwrite newer Q1 (① kept)', ans[0] == 0 and ans[2] == 2 and ans[1] == 3, ans[:3])
    chk('no errors in MK-04 flow', not pa._errs and not pa._cons and not pb._errs and not pb._cons, (pa._errs[:2], pb._errs[:2]))
    pb.close()


# ---------------------------------------------------------------- 회귀
def group_regress(b, ctx, pg):
    CUR['group'] = 'REGRESS'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(700)
    chk('title screen shown first', pg.evaluate("document.body.classList.contains('ts-on')"))
    shot(pg, 'reg-title')
    enter(pg)
    chk('home visible after start', visible(pg, '#home'))
    shot(pg, 'reg-home')
    # 오늘의 10문제
    tap(pg, '[data-act="quick"]'); pg.wait_for_timeout(200)
    for i in range(10):
        pg.locator('#choices .choice:nth-child(1)').click(); pg.wait_for_timeout(80)
        if i == 0:
            chk('quiz feedback appears after choice', visible(pg, '#feedback') and pg.locator('#fbWhy').inner_text().strip() != '')
        tap(pg, '#nextBtn', 60)
    pg.wait_for_timeout(200)
    chk('quick 10 result shown', visible(pg, '#result'))
    tap(pg, '#homeBtn', 200)
    shot(pg, 'reg-home-after-quiz')
    # 뒤로가기: 시험 중 back → 홈, 이어풀기 가능
    start_exam(pg, 1, '6월')
    pg.locator('#exChoices .choice:nth-child(2)').click(); pg.wait_for_timeout(120)
    pg.go_back(); pg.wait_for_timeout(300)
    chk('browser back from exam returns home with saved exam', visible(pg, '#home') and store(pg).get('mid_kor_exam') is not None, pg.locator('#toast').inner_text() if visible(pg, '#toast') else '')
    tap(pg, '#ctaStart'); pg.wait_for_timeout(150)
    chk('resume available after back', visible(pg, '#exResumeGo'), pg.locator('#exResumeMeta').inner_text())
    tap(pg, '#exResumeGo'); pg.wait_for_timeout(150)
    chk('resume goes to Q2', pg.locator('#exPos').inner_text().replace(' ', '') == '2/45', pg.locator('#exPos').inner_text())
    # 수동 제출: Q1 ② 정답 저장됨, Q2 정답 고르고 제출 → 2점
    km = keys_map(pg); ids = store(pg)['mid_kor_exam']['ids']
    tap(pg, '#exOmr'); tap(pg, '[data-oi="0"]'); pg.wait_for_timeout(100)
    pg.locator('#exChoices .choice:nth-child(%d)' % (km[ids[0]]['a'] + 1)).click() if False else None
    # 1번은 이전 ② 그대로 두고, 2번만 정답으로
    tap(pg, '#exOmr'); tap(pg, '[data-oi="1"]'); pg.wait_for_timeout(100)
    pg.locator('#exChoices .choice:nth-child(%d)' % (km[ids[1]]['a'] + 1)).click(); pg.wait_for_timeout(100)
    tap(pg, '#exOmr'); tap(pg, '[data-oi="44"]'); tap(pg, '#exNext')
    chk('OMR from last question warns before grading', visible(pg, '#omrWarn') and '비어 있습니다' in pg.locator('#omrWarn').inner_text(), pg.locator('#omrWarn').inner_text()[:50] if visible(pg, '#omrWarn') else '')
    tap(pg, '#omrSubmit'); pg.wait_for_timeout(120)
    if visible(pg, '#omrSubmit'):
        tap(pg, '#omrSubmit')
    pg.wait_for_timeout(250)
    chk('manual submit result shown & saved exam cleared', visible(pg, '#result') and store(pg).get('mid_kor_exam') is None, pg.locator('#scoreNum').inner_text())
    sc = int(pg.locator('#scoreNum').inner_text())
    exp = sum(1 for i, q in enumerate(ids) if (1 if i == 0 else (km[q]['a'] if i == 1 else None)) == km[q]['a'])
    chk('manual score matches answers', sc == exp, (sc, exp))
    chk('manual result record stored', store(pg).get('mid_kor_exam_last', {}).get('correct') == sc)
    tap(pg, '#reviewBtn'); pg.wait_for_timeout(150)
    chk('review mode renders', visible(pg, '#exam') and pg.locator('#exVerdict').inner_text().strip() != '')
    tap(pg, '#exQuit'); pg.wait_for_timeout(120); tap(pg, '#homeBtn', 200)
    chk('no errors in regression flow', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ---------------------------------------------------------------- SW / 오프라인
def group_offline(b, ctx, pg):
    CUR['group'] = 'OFFLINE'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg)
    try:
        pg.evaluate("navigator.serviceWorker.ready.then(()=>true)")
    except Exception:
        pass
    pg.wait_for_timeout(1200)
    ctl = pg.evaluate("!!navigator.serviceWorker.controller")
    if not ctl:
        pg.reload(); pg.wait_for_timeout(900); enter(pg)
    ctl2 = pg.evaluate("!!navigator.serviceWorker.controller")
    keys = pg.evaluate("caches.keys()")
    chk('service worker registered & controlling', ctl2, (ctl, ctl2))
    chk('cache is middle-korean-v27 (old v26 removed)', 'middle-korean-v27' in keys and not any(k == 'middle-korean-v26' for k in keys), keys)
    cached = pg.evaluate("caches.open('middle-korean-v27').then(c=>c.keys()).then(ks=>ks.map(k=>k.url))")
    chk('precache has index/sw files', any('index.html' in u for u in cached) and any('manifest' in u for u in cached), cached[:3])
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_timeout(900)
    offline_ok = pg.evaluate("document.title.indexOf('중학 국어') > -1 && !!document.getElementById('tsStart')")
    chk('offline reload opens app from cache', offline_ok, pg.title())
    enter(pg)
    chk('offline home visible & question count', visible(pg, '#home') and '1000' in pg.locator('#areaCount').inner_text(), pg.locator('#areaCount').inner_text())
    shot(pg, 'offline-home')
    chk('no errors in offline flow', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.set_offline(False)


# ================================================================ v27 신규 (R26-01~03 · MK-06 · MK-07 · MK-09)
GRADE_NAMES = ['중1', '중2', '중3', '고1']


def exam_label_py(gi, rnd):
    if rnd == '예비중1': return '예비중1 · 입학 대비 진단'
    if rnd == '예비고1': return '예비고1 · 고1 3월 첫 학평 대비'
    return GRADE_NAMES[gi] + ' · ' + rnd


def fresh_ctx(b, width=390, height=844):
    ctx = b.new_context(viewport={'width': width, 'height': height}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    return ctx


def answer_correct(pg, km, qid):
    a = km[qid]['a']
    pg.locator('#exChoices .choice:nth-child(%d)' % (a + 1)).click()
    pg.wait_for_timeout(100)


def _r2601_scenario(b, gi_old, rnd_old, gi_new, rnd_new, tag):
    ctx = fresh_ctx(b)
    pg = attach(ctx.new_page())
    pg.clock.install()
    pg.goto(URL); pg.wait_for_timeout(500); enter(pg); km = keys_map(pg)
    start_exam(pg, gi_old, rnd_old)
    d0 = store(pg)['mid_kor_exam']
    chk(tag + ' setup: examId issued at start', isinstance(d0.get('examId'), str) and len(d0['examId']) >= 6, d0.get('examId'))
    q0 = km[d0['ids'][0]]
    pg.locator('#exChoices .choice:nth-child(%d)' % (q0['a'] + 1)).click(); pg.wait_for_timeout(120)
    tap(pg, '#exQuit'); pg.wait_for_timeout(350)
    d = store(pg)['mid_kor_exam']
    chk(tag + ' setup: 1 answer saved', d['answers'][0] == q0['a'] and d['startedAt'] == d0['startedAt'] and d['examId'] == d0['examId'])
    # 시험 선택창을 다시 연다 (만료 전)
    tap(pg, '#ctaStart'); pg.wait_for_timeout(150)
    chk(tag + ' sheet shows resume before expiry', visible(pg, '#exResumeGo'), pg.locator('#exResumeMeta').inner_text() if visible(pg, '#exResumeMeta') else '')
    tap(pg, '[data-eg="%d"]' % gi_new); tap(pg, '[data-er="%s"]' % rnd_new)
    chk(tag + ' sheet still open before expiry', visible(pg, '#exResumeGo'))
    # 선택창을 둔 채 만료
    pg.clock.fast_forward(4_801_000)
    elapsed = pg.evaluate('Date.now()') - d['startedAt']
    chk(tag + ' clock past 80 min while sheet open', elapsed > 80 * 60 * 1000, elapsed)
    shot(pg, tag + '-sheet-expired')
    tap(pg, '#exStartBtn'); pg.wait_for_timeout(800)
    st = store(pg)
    new = st.get('mid_kor_exam'); last = st.get('mid_kor_exam_last'); led = st.get('mid_kor_exam_graded')
    chk(tag + ' old exam auto-graded first (ledger 1)', isinstance(led, dict) and len(led) == 1 and d['examId'] in led, led)
    chk(tag + ' old result saved 1/45 auto (missed 44)', bool(last) and last.get('key') == d['examId'] and last.get('auto') is True and last.get('correct') == 1 and last.get('total') == 45 and len(last.get('missed') or []) == 44,
        {k: last.get(k) for k in ('key', 'auto', 'correct', 'total', 'label')} if last else None)
    chk(tag + ' new exam started with new examId, empty answers', bool(new) and new.get('examId') != d['examId'] and all(a is None for a in new['answers']) and new.get('gi') == gi_new and new.get('round') == rnd_new and new.get('startedAt') > d['startedAt'],
        (new.get('examId'), new.get('gi'), new.get('round')) if new else None)
    chk(tag + ' stats: 1 answered counted once (attempts/solved/correct = 1)', str(st.get('mid_kor_total_attempts')) == '1' and str(st.get('mid_kor_total_solved')) == '1' and str(st.get('mid_kor_total_correct')) == '1',
        (st.get('mid_kor_total_attempts'), st.get('mid_kor_total_solved'), st.get('mid_kor_total_correct')))
    chk(tag + ' stats.exam 1/1 · wrong list 0', (st.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 1 and (st.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 1 and len(st.get('mid_kor_wrong_list') or []) == 0,
        (st.get('mid_kor_stats', {}).get('exam'), st.get('mid_kor_wrong_list')))
    chk(tag + ' notice saved (1/45)', isinstance(st.get('mid_kor_exam_notice'), dict) and st['mid_kor_exam_notice'].get('correct') == 1 and st['mid_kor_exam_notice'].get('total') == 45, st.get('mid_kor_exam_notice'))
    chk(tag + ' exam view banner explains expiry & 1/45', visible(pg, '#exBanner') and '자동으로 채점' in pg.locator('#exBannerTitle').inner_text() and '1/45' in pg.locator('#exBannerText').inner_text(),
        (pg.locator('#exBannerTitle').inner_text()[:40], pg.locator('#exBannerText').inner_text()[:60]) if visible(pg, '#exBanner') else 'no banner')
    shot(pg, tag + '-new-exam-banner')
    # 새로고침 1회
    pg.reload(); pg.wait_for_timeout(800); enter(pg); pg.wait_for_timeout(450)
    st1 = store(pg)
    chk(tag + ' reload1: home notice visible (1/45)', visible(pg, '#examNotice') and '1/45' in pg.locator('#examNoticeText').inner_text(), pg.locator('#examNoticeText').inner_text() if visible(pg, '#examNoticeText') else '')
    chk(tag + ' reload1: last result not overwritten', (st1.get('mid_kor_exam_last') or {}).get('key') == d['examId'] and (st1.get('mid_kor_exam_last') or {}).get('correct') == 1, (st1.get('mid_kor_exam_last') or {}).get('key'))
    chk(tag + ' reload1: CTA resumes new exam 0/45', '이어' in pg.locator('#ctaTT').inner_text() and '0/45' in pg.locator('#ctaHint').inner_text(), (pg.locator('#ctaTT').inner_text(), pg.locator('#ctaHint').inner_text()))
    chk(tag + ' reload1: stats & ledger unchanged', str(st1.get('mid_kor_total_attempts')) == '1' and len(st1.get('mid_kor_exam_graded') or {}) == 1, (st1.get('mid_kor_total_attempts'), len(st1.get('mid_kor_exam_graded') or {})))
    shot(pg, tag + '-reload1-home')
    # 새로고침 2회
    pg.reload(); pg.wait_for_timeout(800); enter(pg); pg.wait_for_timeout(400)
    st2 = store(pg)
    chk(tag + ' reload2: still 1 result / 1 ledger / 1 attempt', str(st2.get('mid_kor_total_attempts')) == '1' and len(st2.get('mid_kor_exam_graded') or {}) == 1 and (st2.get('mid_kor_exam_last') or {}).get('correct') == 1,
        (st2.get('mid_kor_total_attempts'), len(st2.get('mid_kor_exam_graded') or {})))
    chk(tag + ' reload2: notice visible & new exam kept', visible(pg, '#examNotice') and (st2.get('mid_kor_exam') or {}).get('examId') == new.get('examId'), (st2.get('mid_kor_exam') or {}).get('examId'))
    # 다시 선택창을 연다
    tap(pg, '#ctaStart'); pg.wait_for_timeout(200)
    meta = pg.locator('#exResumeMeta').inner_text() if visible(pg, '#exResumeMeta') else ''
    chk(tag + ' sheet reopens with new exam resume meta', visible(pg, '#exResumeGo') and '0/45' in meta and exam_label_py(gi_new, rnd_new) in meta, meta)
    shot(pg, tag + '-reopen-sheet')
    tap(pg, '#exSheetClose'); pg.wait_for_timeout(150)
    tap(pg, '#examNoticeView'); pg.wait_for_timeout(250)
    chk(tag + ' home notice 결과 보기 opens 1/45 auto result', visible(pg, '#result') and pg.locator('#scoreNum').inner_text().strip() == '1' and '자동' in pg.locator('#scoreMsg').inner_text(), pg.locator('#scoreMsg').inner_text()[:80])
    chk(tag + ' no page/console errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))
    ctx.close()


def group_r2601(b, ctx, pg):
    CUR['group'] = 'R26-01'
    _r2601_scenario(b, 0, '6월', 0, '6월', 'r2601-same')
    _r2601_scenario(b, 0, '6월', 3, '11월', 'r2601-cross')
    # 경계: 만료 직전에는 기존 확인창, 정각에는 먼저 채점 후 새 시험
    ctx2 = fresh_ctx(b); pg2 = attach(ctx2.new_page()); pg2.clock.install()
    pg2.goto(URL); pg2.wait_for_timeout(500); enter(pg2); km = keys_map(pg2)
    start_exam(pg2, 0, '6월')
    d = store(pg2)['mid_kor_exam']; q0 = km[d['ids'][0]]
    pg2.locator('#exChoices .choice:nth-child(%d)' % (q0['a'] + 1)).click(); pg2.wait_for_timeout(100)
    tap(pg2, '#exQuit'); pg2.wait_for_timeout(350)
    tap(pg2, '#ctaStart'); pg2.wait_for_timeout(120)
    el = pg2.evaluate('Date.now()') - d['startedAt']
    pg2.clock.fast_forward(max(0, 79 * 60 * 1000 + 59 * 1000 - el)); pg2.wait_for_timeout(30)
    el2 = pg2.evaluate('Date.now()') - d['startedAt']
    chk('boundary 79:59 not expired yet', el2 < 80 * 60 * 1000, el2)
    tap(pg2, '#exStartBtn'); pg2.wait_for_timeout(300)
    chk('just-before limit: normal confirm modal, not graded yet', visible(pg2, '#examConfirm') and not store(pg2).get('mid_kor_exam_graded'), pg2.locator('#examConfirmDesc').inner_text()[:70] if visible(pg2, '#examConfirmDesc') else '')
    tap(pg2, '#examConfirmCancel'); pg2.wait_for_timeout(180)
    chk('cancel keeps saved exam & no ledger', (store(pg2).get('mid_kor_exam') or {}).get('examId') == d['examId'] and not store(pg2).get('mid_kor_exam_graded'))
    el3 = pg2.evaluate('Date.now()') - d['startedAt']
    pg2.clock.fast_forward(max(0, 80 * 60 * 1000 - el3)); pg2.wait_for_timeout(30)
    el4 = pg2.evaluate('Date.now()') - d['startedAt']
    chk('boundary exactly at 80:00 (>= EXAM_MS)', el4 >= 80 * 60 * 1000, el4)
    tap(pg2, '#exStartBtn'); pg2.wait_for_timeout(800)
    st = store(pg2)
    chk('exactly-at-limit: old graded first, new started', (st.get('mid_kor_exam_last') or {}).get('key') == d['examId'] and (st.get('mid_kor_exam_last') or {}).get('correct') == 1 and (st.get('mid_kor_exam') or {}).get('examId') != d['examId'] and len(st.get('mid_kor_exam_graded') or {}) == 1,
        ((st.get('mid_kor_exam_last') or {}).get('key'), (st.get('mid_kor_exam') or {}).get('examId')))
    pg2.reload(); pg2.wait_for_timeout(800); enter(pg2); pg2.wait_for_timeout(350)
    pg2.reload(); pg2.wait_for_timeout(800); enter(pg2); pg2.wait_for_timeout(350)
    st2 = store(pg2)
    chk('exactly-at-limit reload x2: still 1 result, 1 attempt', (st2.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(st2.get('mid_kor_exam_graded') or {}) == 1 and str(st2.get('mid_kor_total_attempts')) == '1',
        ((st2.get('mid_kor_exam_last') or {}).get('correct'), len(st2.get('mid_kor_exam_graded') or {}), st2.get('mid_kor_total_attempts')))
    chk('boundary no errors', not pg2._errs and not pg2._cons, (pg2._errs[:2], pg2._cons[:2]))
    ctx2.close()


def group_r2602(b, ctx, pg):
    CUR['group'] = 'R26-02'
    attach(pg); pa = pg
    pa.goto(URL); pa.wait_for_timeout(600); enter(pa); km = keys_map(pa)
    start_exam(pa, 0, '6월')
    d = store(pa)['mid_kor_exam']; ids = d['ids']; exid = d['examId']
    answer_correct(pa, km, ids[0]); tap(pa, '#exNext'); answer_correct(pa, km, ids[1]); pa.wait_for_timeout(150)
    pb = new_page(ctx)
    pb.goto(URL); pb.wait_for_timeout(600); enter(pb)
    tap(pb, '#ctaStart')
    chk('tab B sees resume panel', visible(pb, '#exResumeGo'), pb.locator('#exResumeMeta').inner_text() if visible(pb, '#exResumeMeta') else '')
    tap(pb, '#exResumeGo'); pb.wait_for_timeout(250)
    chk('B resumed same examId at Q3', pb.evaluate("JSON.parse(localStorage.getItem('mid_kor_exam')).examId") == exid and pb.locator('#exPos').inner_text().replace(' ', '') == '3/45', pb.locator('#exPos').inner_text())
    answer_correct(pb, km, ids[2]); tap(pb, '#exNext'); answer_correct(pb, km, ids[3]); pb.wait_for_timeout(400)
    chk('MK-04 merge: 4 answers saved', store(pa)['mid_kor_exam']['answers'][:4] == [km[ids[j]]['a'] for j in range(4)], store(pa)['mid_kor_exam']['answers'][:4])
    # A 제출
    submit_omr(pa)
    st = store(pa)
    chk('A first submit result 4/45', visible(pa, '#result') and pa.locator('#scoreNum').inner_text().strip() == '4', pa.locator('#scoreNum').inner_text())
    chk('ledger 1 entry keyed by examId', isinstance(st.get('mid_kor_exam_graded'), dict) and list(st['mid_kor_exam_graded'].keys()) == [exid], st.get('mid_kor_exam_graded'))
    chk('stats: attempts 4 / solved 4 / correct 4 (not 45, not 90)', str(st.get('mid_kor_total_attempts')) == '4' and str(st.get('mid_kor_total_solved')) == '4' and str(st.get('mid_kor_total_correct')) == '4',
        (st.get('mid_kor_total_attempts'), st.get('mid_kor_total_solved'), st.get('mid_kor_total_correct')))
    chk('stats.exam 4 / 4 · wrong list 0', (st.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 4 and (st.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 4 and len(st.get('mid_kor_wrong_list') or []) == 0, (st.get('mid_kor_stats', {}).get('exam'), st.get('mid_kor_wrong_list')))
    chk('saved exam cleared after submit', st.get('mid_kor_exam') is None)
    # B는 읽기 전용 확정 결과로 전환된다 (storage event)
    pb.wait_for_timeout(600)
    chk('B locked to read-only confirmed result 4/45', visible(pb, '#result') and pb.locator('#scoreNum').inner_text().strip() == '4' and '먼저 제출' in pb.locator('#scoreMsg').inner_text(),
        pb.locator('#scoreMsg').inner_text()[:70] if visible(pb, '#result') else 'no result view')
    shot(pb, 'r2602-b-locked-result')
    # B에서 늦은 답 변경·재제출 시도는 아무것도 바꾸지 못한다
    pb.evaluate("() => { var b = document.querySelector('#exChoices .choice'); if(b) b.click(); }")
    pb.wait_for_timeout(200)
    pb.evaluate("() => { var s = document.getElementById('omrSubmit'); if(s && !s.hidden) s.click(); }")
    pb.wait_for_timeout(300)
    st_b = store(pb)
    chk('B late change/submit ignored: still 4/45, ledger 1, attempts 4', (st_b.get('mid_kor_exam_last') or {}).get('correct') == 4 and len(st_b.get('mid_kor_exam_graded') or {}) == 1 and str(st_b.get('mid_kor_total_attempts')) == '4' and st_b.get('mid_kor_exam') is None,
        ((st_b.get('mid_kor_exam_last') or {}).get('correct'), len(st_b.get('mid_kor_exam_graded') or {}), st_b.get('mid_kor_total_attempts')))
    pb_err = (pb._errs[:2], pb._cons[:2])
    pb.reload(); pb.wait_for_timeout(700); enter(pb); pb.wait_for_timeout(250)
    st_b2 = store(pb)
    chk('B reload: no resume, 4/45 kept, no double count', st_b2.get('mid_kor_exam') is None and (st_b2.get('mid_kor_exam_last') or {}).get('correct') == 4 and str(st_b2.get('mid_kor_total_attempts')) == '4' and str(st_b2.get('mid_kor_total_solved')) == '4',
        (st_b2.get('mid_kor_total_attempts'), st_b2.get('mid_kor_total_solved'), (st_b2.get('mid_kor_exam_last') or {}).get('correct')))
    shot(pb, 'r2602-b-after-reload')
    pb.close()
    tap(pa, '#homeBtn'); pa.wait_for_timeout(250)
    pa.reload(); pa.wait_for_timeout(700); enter(pa); pa.wait_for_timeout(250)
    st_a = store(pa)
    chk('A reload: result 4/45, 45 not 90', (st_a.get('mid_kor_exam_last') or {}).get('correct') == 4 and str(st_a.get('mid_kor_total_attempts')) == '4', (st_a.get('mid_kor_total_attempts'), (st_a.get('mid_kor_exam_last') or {}).get('correct')))
    chk('no errors in R26-02 A/B', not pa._errs and not pa._cons and not pb_err[0] and not pb_err[1], (pa._errs[:2], pb_err))

    # 별도 실험: A가 2문항 제출 후 홈 → 이전 탭 B가 3번 답·재제출 시도 (90문항 누적 재현 경로)
    ctx2 = fresh_ctx(b); pa2 = attach(ctx2.new_page())
    pa2.goto(URL); pa2.wait_for_timeout(600); enter(pa2); km = keys_map(pa2)
    start_exam(pa2, 0, '6월'); d2 = store(pa2)['mid_kor_exam']; ids2 = d2['ids']
    answer_correct(pa2, km, ids2[0]); tap(pa2, '#exNext'); answer_correct(pa2, km, ids2[1]); pa2.wait_for_timeout(200)
    pb2 = new_page(ctx2); pb2.goto(URL); pb2.wait_for_timeout(600); enter(pb2)
    tap(pb2, '#ctaStart'); tap(pb2, '#exResumeGo'); pb2.wait_for_timeout(250)
    chk('scenario2: B on Q3 of same exam', pb2.locator('#exPos').inner_text().replace(' ', '') == '3/45')
    submit_omr(pa2)
    chk('scenario2: A submitted 2/45', pa2.locator('#scoreNum').inner_text().strip() == '2', pa2.locator('#scoreNum').inner_text())
    pb2.wait_for_timeout(500)
    chk('scenario2: B sees locked 2/45 result', visible(pb2, '#result') and pb2.locator('#scoreNum').inner_text().strip() == '2', pb2.locator('#scoreNum').inner_text() if visible(pb2, '#result') else 'no result')
    pb2.evaluate("() => { var b = document.querySelector('#exChoices .choice'); if(b) b.click(); }")
    pb2.wait_for_timeout(250)
    st2 = store(pb2)
    chk('scenario2: B late pick ignored; no second result (not 3/45)', (st2.get('mid_kor_exam_last') or {}).get('correct') == 2 and str(st2.get('mid_kor_total_attempts')) == '2' and st2.get('mid_kor_exam') is None,
        ((st2.get('mid_kor_exam_last') or {}).get('correct'), st2.get('mid_kor_total_attempts'), st2.get('mid_kor_exam')))
    pa2.evaluate("() => { var h = document.getElementById('homeBtn'); if(h) h.click(); }"); pa2.wait_for_timeout(300)
    pa2.reload(); pa2.wait_for_timeout(700); enter(pa2); pa2.wait_for_timeout(250)
    tap(pa2, '#ctaStart'); pa2.wait_for_timeout(150)
    chk('scenario2: A reload has no resume (already submitted)', not visible(pa2, '#exResumeGo') and store(pa2).get('mid_kor_exam') is None)
    tap(pa2, '#exSheetClose'); pa2.wait_for_timeout(120)
    chk('scenario2: attempts 2, stats.exam 2 (not 90)', str(store(pa2).get('mid_kor_total_attempts')) == '2' and (store(pa2).get('mid_kor_stats', {}).get('exam') or {}).get('s') == 2, (store(pa2).get('mid_kor_total_attempts'), store(pa2).get('mid_kor_stats', {}).get('exam')))
    pa2_err = (pa2._errs[:2], pa2._cons[:2])
    chk('scenario2: no errors', not pa2_err[0] and not pa2_err[1], pa2_err)
    ctx2.close()

    # 동시 제출 경합 — 한 번만 집계
    ctx3 = fresh_ctx(b); pa3 = attach(ctx3.new_page())
    pa3.goto(URL); pa3.wait_for_timeout(600); enter(pa3); km = keys_map(pa3)
    start_exam(pa3, 0, '6월'); d3 = store(pa3)['mid_kor_exam']; ids3 = d3['ids']
    answer_correct(pa3, km, ids3[0]); pa3.wait_for_timeout(150)
    pb3 = new_page(ctx3); pb3.goto(URL); pb3.wait_for_timeout(600); enter(pb3)
    tap(pb3, '#ctaStart'); tap(pb3, '#exResumeGo'); pb3.wait_for_timeout(250)
    answer_correct(pb3, km, ids3[1]); pb3.wait_for_timeout(350)
    # 양쪽 모두 OMR 확인 단계까지 열어 두고 거의 동시에 제출
    for p in (pa3, pb3):
        p.evaluate("() => { document.getElementById('exOmr').click(); document.getElementById('omrSubmit').click(); }")
    pa3.wait_for_timeout(120)
    for p in (pa3, pb3):
        p.evaluate("() => { var s = document.getElementById('omrSubmit'); if(s) s.click(); }")
    pa3.wait_for_timeout(1500)
    st3 = store(pa3)
    last3 = st3.get('mid_kor_exam_last') or {}
    chk('simultaneous submit: single ledger entry', isinstance(st3.get('mid_kor_exam_graded'), dict) and len(st3['mid_kor_exam_graded']) == 1, st3.get('mid_kor_exam_graded'))
    chk('simultaneous submit: one score 2/45, attempts 2 (no double count)', last3.get('correct') == 2 and last3.get('total') == 45 and str(st3.get('mid_kor_total_attempts')) == '2' and (st3.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 2,
        (last3.get('correct'), last3.get('total'), st3.get('mid_kor_total_attempts'), st3.get('mid_kor_stats', {}).get('exam')))
    chk('simultaneous submit: saved exam cleared', st3.get('mid_kor_exam') is None)
    pb3.wait_for_timeout(400)
    chk('simultaneous submit: both tabs show confirmed 2/45 (or read-only lock)', (not visible(pa3, '#result') or pa3.locator('#scoreNum').inner_text().strip() == '2') and (not visible(pb3, '#result') or pb3.locator('#scoreNum').inner_text().strip() == '2'),
        (pa3.locator('#scoreNum').inner_text() if visible(pa3, '#result') else 'A noresult', pb3.locator('#scoreNum').inner_text() if visible(pb3, '#result') else 'B noresult'))
    sim_err = (pa3._errs[:2], pa3._cons[:2], pb3._errs[:2], pb3._cons[:2])
    chk('simultaneous submit: no errors', not any(sim_err), sim_err)
    ctx3.close()


def group_r2603(b, ctx, pg):
    CUR['group'] = 'R26-03'
    attach(pg); pa = pg
    pa.goto(URL); pa.wait_for_timeout(600); enter(pa); km = keys_map(pa)
    start_exam(pa, 0, '6월')
    d = store(pa)['mid_kor_exam']; old_id = d['examId']; ids = d['ids']
    answer_correct(pa, km, ids[0]); tap(pa, '#exNext'); answer_correct(pa, km, ids[1]); pa.wait_for_timeout(150)
    pb = new_page(ctx); pb.goto(URL); pb.wait_for_timeout(600); enter(pb)
    tap(pb, '#ctaStart'); tap(pb, '#exResumeGo'); pb.wait_for_timeout(250)
    chk('B on old exam Q3', pb.locator('#exPos').inner_text().replace(' ', '') == '3/45' and store(pb)['mid_kor_exam']['examId'] == old_id)
    # A: 홈으로 → 고1 11월로 교체 승인
    tap(pa, '#exQuit'); pa.wait_for_timeout(350)
    tap(pa, '#ctaStart'); pa.wait_for_timeout(150)
    tap(pa, '[data-eg="3"]'); tap(pa, '[data-er="11월"]'); tap(pa, '#exStartBtn'); pa.wait_for_timeout(250)
    chk('swap confirm shows old exam', visible(pa, '#examConfirm') and '중1' in pa.locator('#examConfirmDesc').inner_text(), pa.locator('#examConfirmDesc').inner_text()[:70] if visible(pa, '#examConfirmDesc') else '')
    tap(pa, '#examConfirmOk'); pa.wait_for_timeout(500)
    new = store(pa)['mid_kor_exam']
    chk('A new exam: different examId, 고1 11월, empty', bool(new) and new.get('examId') != old_id and new.get('gi') == 3 and new.get('round') == '11월' and all(a is None for a in new['answers']), (new.get('examId'), new.get('gi'), new.get('round')) if new else None)
    new_id = new['examId']; new_started = new['startedAt']; new_ids = new['ids']
    answer_correct(pa, km, new_ids[0]); pa.wait_for_timeout(300)
    saved_after_a = store(pa)['mid_kor_exam']
    chk('A new exam Q1 answer saved', saved_after_a['answers'][0] == km[new_ids[0]]['a'] and saved_after_a['examId'] == new_id, saved_after_a['answers'][:2])
    # B: storage event → stale lock
    pb.wait_for_timeout(600)
    chk('B detects replace → stale banner', visible(pb, '#exBanner') and '다른 탭' in pb.locator('#exBannerTitle').inner_text(), pb.locator('#exBannerTitle').inner_text()[:40] if visible(pb, '#exBanner') else 'no banner')
    chk('B choices locked (read-only)', pb.evaluate("document.getElementById('exChoices').classList.contains('locked')"))
    shot(pb, 'r2603-b-stale-banner')
    # B에서 이전 중1 시험 3번에 답하려 해도 새 시험을 덮어쓰지 못한다
    pb.evaluate("() => { var b = document.querySelector('#exChoices .choice'); if(b) b.click(); }")
    pb.wait_for_timeout(300)
    post = store(pb)
    npost = post.get('mid_kor_exam') or {}
    chk('B late pick rejected: new exam id/startedAt/ids/answers intact', npost.get('examId') == new_id and npost.get('ids') == new_ids and npost.get('startedAt') == new_started and npost.get('answers') == saved_after_a['answers'],
        (npost.get('examId'), npost.get('startedAt'), (npost.get('answers') or [])[:4]))
    chk('B late pick: no grading/stats from old exam', not post.get('mid_kor_exam_graded') and not post.get('mid_kor_exam_last') and str(post.get('mid_kor_total_attempts') or '0') in ('', '0'),
        (post.get('mid_kor_exam_graded'), post.get('mid_kor_exam_last'), post.get('mid_kor_total_attempts')))
    chk('B stale tab hides grade submit button', pb.evaluate("() => { document.getElementById('exOmr').click(); var s = document.getElementById('omrSubmit'); return s.hidden; }") is True)
    pb.evaluate("() => { var c = document.getElementById('omrClose'); if(c) c.click(); }"); pb.wait_for_timeout(250)
    pb_err = (pb._errs[:2], pb._cons[:2])
    # B 새로고침 — 최신 고1 시험 유지, 이어 풀기 가능
    pb.reload(); pb.wait_for_timeout(800); enter(pb); pb.wait_for_timeout(300)
    chk('B reload: home CTA resumes new exam 1/45', '이어' in pb.locator('#ctaTT').inner_text() and '1/45' in pb.locator('#ctaHint').inner_text(), (pb.locator('#ctaTT').inner_text(), pb.locator('#ctaHint').inner_text()))
    tap(pb, '#ctaStart'); pb.wait_for_timeout(200)
    meta = pb.locator('#exResumeMeta').inner_text() if visible(pb, '#exResumeMeta') else ''
    chk('B reload: resume panel shows 고1 · 11월 1/45', visible(pb, '#exResumeGo') and '고1 · 11월' in meta and '1/45' in meta, meta)
    shot(pb, 'r2603-b-reload-resume')
    tap(pb, '#exResumeGo'); pb.wait_for_timeout(300)
    dbr = store(pb)['mid_kor_exam']
    chk('B resumes new exam at Q2; ids/startedAt/order/answers intact', pb.locator('#exPos').inner_text().replace(' ', '') == '2/45' and dbr['examId'] == new_id and dbr['ids'] == new_ids and dbr['startedAt'] == new_started and dbr['answers'][0] == saved_after_a['answers'][0],
        (pb.locator('#exPos').inner_text(), dbr.get('examId'), dbr['answers'][:2]))
    pb.close()
    # A 새로고침 — 새 시험 유지
    pa.reload(); pa.wait_for_timeout(700); enter(pa); pa.wait_for_timeout(250)
    st = store(pa)
    chk('A reload: new exam preserved (examId/startedAt/answers)', (st.get('mid_kor_exam') or {}).get('examId') == new_id and (st.get('mid_kor_exam') or {}).get('startedAt') == new_started and (st.get('mid_kor_exam') or {}).get('answers', [None])[0] == saved_after_a['answers'][0])
    chk('no errors in R26-03', not pa._errs and not pa._cons and not pb_err[0] and not pb_err[1], (pa._errs[:2], pb_err))


def group_mk06(b, ctx, pg):
    CUR['group'] = 'MK-06'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg); km = keys_map(pg)
    start_exam(pg, 0, '6월')
    tap(pg, '#exOmr'); tap(pg, '#omrSubmit')
    chk('empty exam warns before grading', visible(pg, '#omrWarn') and '비어 있습니다' in pg.locator('#omrWarn').inner_text(), pg.locator('#omrWarn').inner_text()[:60] if visible(pg, '#omrWarn') else '')
    tap(pg, '#omrSubmit'); wait_result(pg)
    chk('empty exam result 0/45 shown', pg.locator('#scoreNum').inner_text().strip() == '0')
    st = store(pg)
    chk('empty exam: attempts 0 / solved 0 / correct 0', str(st.get('mid_kor_total_attempts') or '0') == '0' and str(st.get('mid_kor_total_solved') or '0') == '0' and str(st.get('mid_kor_total_correct') or '0') == '0', (st.get('mid_kor_total_attempts'), st.get('mid_kor_total_solved'), st.get('mid_kor_total_correct')))
    chk('empty exam: stats.exam absent or 0', (st.get('mid_kor_stats', {}).get('exam') or {}).get('s', 0) == 0, st.get('mid_kor_stats', {}).get('exam'))
    chk('empty exam: wrong list 0', len(st.get('mid_kor_wrong_list') or []) == 0, st.get('mid_kor_wrong_list'))
    chk('empty exam: no streak / no learning day', str(st.get('mid_kor_streak') or '0') == '0' and not st.get('mid_kor_last_date'), (st.get('mid_kor_streak'), st.get('mid_kor_last_date')))
    chk('empty exam: result record still 0/45', (st.get('mid_kor_exam_last') or {}).get('correct') == 0 and (st.get('mid_kor_exam_last') or {}).get('total') == 45, (st.get('mid_kor_exam_last') or {}).get('correct'))
    tap(pg, '#homeBtn'); pg.wait_for_timeout(250)
    chk('home after empty exam: 푼 문항 0/1000', pg.locator('#statSolved').inner_text().replace('\n', '') == '0/1000', pg.locator('#statSolved').inner_text())
    chk('home after empty exam: wrong 0 · streak 0', pg.locator('#pillWrong').inner_text().strip().startswith('0') and pg.locator('#statStreak').inner_text().replace('\n', '').strip() == '0일', (pg.locator('#pillWrong').inner_text(), pg.locator('#statStreak').inner_text()))
    shot(pg, 'mk06-empty-home')
    pg.reload(); pg.wait_for_timeout(700); attach(pg); enter(pg); pg.wait_for_timeout(200)
    chk('reload after empty exam: still 0/1000', pg.locator('#statSolved').inner_text().replace('\n', '') == '0/1000', pg.locator('#statSolved').inner_text())
    # 부분 응답: 1 정답 + 1 오답
    pg.evaluate('localStorage.clear()'); pg.reload(); pg.wait_for_timeout(700); attach(pg); enter(pg); km = keys_map(pg)
    start_exam(pg, 0, '6월')
    d = store(pg)['mid_kor_exam']; ids = d['ids']
    answer_correct(pg, km, ids[0]); tap(pg, '#exNext')
    wrong_idx = (km[ids[1]]['a'] + 1) % km[ids[1]]['len']
    pg.locator('#exChoices .choice:nth-child(%d)' % (wrong_idx + 1)).click(); pg.wait_for_timeout(120)
    submit_omr(pg)
    st = store(pg)
    chk('partial exam: attempts 2 / solved 2 / correct 1', str(st.get('mid_kor_total_attempts')) == '2' and str(st.get('mid_kor_total_solved')) == '2' and str(st.get('mid_kor_total_correct')) == '1', (st.get('mid_kor_total_attempts'), st.get('mid_kor_total_solved'), st.get('mid_kor_total_correct')))
    chk('partial exam: stats.exam 2/1', (st.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 2 and (st.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 1, st.get('mid_kor_stats', {}).get('exam'))
    chk('partial exam: wrong list has only answered wrong (1)', st.get('mid_kor_wrong_list') == [ids[1]], st.get('mid_kor_wrong_list'))
    chk('partial exam: streak 1 day', str(st.get('mid_kor_streak')) == '1' and bool(st.get('mid_kor_last_date')), (st.get('mid_kor_streak'), st.get('mid_kor_last_date')))
    # 빈 시험 자동 만료(시간 초과): 학습량이 늘지 않는다
    pg.evaluate('localStorage.clear()'); pg.reload(); pg.wait_for_timeout(600); attach(pg)
    pg.clock.install(); pg.wait_for_timeout(50)
    enter(pg); km = keys_map(pg)
    start_exam(pg, 0, '6월')
    tap(pg, '#exQuit'); pg.wait_for_timeout(300)
    pg.clock.fast_forward(4_801_000)
    pg.reload(); pg.wait_for_timeout(800); enter(pg); pg.wait_for_timeout(450)
    st3 = store(pg)
    chk('expired empty exam auto-graded 0/45, no learning amount', (st3.get('mid_kor_exam_last') or {}).get('correct') == 0 and str(st3.get('mid_kor_total_attempts') or '0') == '0' and str(st3.get('mid_kor_total_solved') or '0') == '0' and len(st3.get('mid_kor_wrong_list') or []) == 0 and str(st3.get('mid_kor_streak') or '0') == '0',
        ((st3.get('mid_kor_exam_last') or {}).get('correct'), st3.get('mid_kor_total_attempts'), st3.get('mid_kor_total_solved'), st3.get('mid_kor_wrong_list'), st3.get('mid_kor_streak')))
    chk('no errors in MK-06', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


def group_mk07(b, ctx, pg):
    CUR['group'] = 'MK-07'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg); km = keys_map(pg)
    start_exam(pg, 0, '6월')
    d = store(pg)['mid_kor_exam']; ids = d['ids']
    wrong_at = {17, 44}
    for j in range(45):
        q = km[ids[j]]
        idx = q['a'] if j not in wrong_at else (q['a'] + 1) % q['len']
        pg.evaluate("document.querySelector('#exChoices .choice:nth-child(%d)').click()" % (idx + 1))
        if j < 44:
            pg.evaluate("document.getElementById('exNext').click()")
    pg.wait_for_timeout(200)
    submit_omr(pg)
    st = store(pg)
    chk('45-answered exam scored 43/45', pg.locator('#scoreNum').inner_text().strip() == '43', pg.locator('#scoreNum').inner_text())
    chk('progress 45 distinct / attempts 45 / correct 43', str(st.get('mid_kor_total_solved')) == '45' and str(st.get('mid_kor_total_attempts')) == '45' and str(st.get('mid_kor_total_correct')) == '43', (st.get('mid_kor_total_solved'), st.get('mid_kor_total_attempts'), st.get('mid_kor_total_correct')))
    chk('wrong list = 2 answered wrong', sorted(st.get('mid_kor_wrong_list') or []) == sorted([ids[17], ids[44]]), st.get('mid_kor_wrong_list'))
    tap(pg, '#homeBtn'); pg.wait_for_timeout(250)
    chk('home progress 45/1000', pg.locator('#statSolved').inner_text().replace('\n', '') == '45/1000', pg.locator('#statSolved').inner_text())
    shot(pg, 'mk07-home-45')
    # 오답 노트로 같은 두 문항을 다시 풀어 맞힌다
    tap(pg, '[data-act="wrong"]'); pg.wait_for_timeout(300)
    for wid in [ids[17], ids[44]]:
        q = km[wid]
        pg.locator('#choices .choice:nth-child(%d)' % (q['a'] + 1)).click(); pg.wait_for_timeout(120)
        tap(pg, '#nextBtn'); pg.wait_for_timeout(150)
    chk('wrong-note retry reaches result', visible(pg, '#result'))
    tap(pg, '#homeBtn'); pg.wait_for_timeout(300)
    st2 = store(pg)
    chk('repeat same 2 questions: progress stays 45 (not 47)', str(st2.get('mid_kor_total_solved')) == '45', st2.get('mid_kor_total_solved'))
    chk('repeat: attempts increased to 47', str(st2.get('mid_kor_total_attempts')) == '47', st2.get('mid_kor_total_attempts'))
    chk('repeat: wrong list cleared', len(st2.get('mid_kor_wrong_list') or []) == 0, st2.get('mid_kor_wrong_list'))
    chk('home progress still 45/1000', pg.locator('#statSolved').inner_text().replace('\n', '') == '45/1000', pg.locator('#statSolved').inner_text())
    shot(pg, 'mk07-home-after-retry')
    # 고유 ID 1,000개를 모두 채워도 진도는 1,000을 넘지 않는다
    seen = {i: 1 for i in km.keys()}
    pg.evaluate("(m) => { localStorage.setItem('mid_kor_seen_ids', JSON.stringify(m)); localStorage.setItem('mid_kor_seen_base', '0'); }", seen)
    pg.reload(); pg.wait_for_timeout(700); attach(pg); enter(pg); pg.wait_for_timeout(250)
    chk('all 1000 unique solved → 1000/1000', pg.locator('#statSolved').inner_text().replace('\n', '') == '1000/1000', pg.locator('#statSolved').inner_text())
    tap(pg, '[data-act="quick"]'); pg.wait_for_timeout(250)
    pg.locator('#choices .choice').nth(0).click(); pg.wait_for_timeout(150)
    pg.reload(); pg.wait_for_timeout(700); attach(pg); enter(pg); pg.wait_for_timeout(250)
    chk('answering again at cap stays 1000/1000 (no 1001)', pg.locator('#statSolved').inner_text().replace('\n', '') == '1000/1000', pg.locator('#statSolved').inner_text())
    # v26 이전 기록(1,035/1,000)도 상한으로 보정되고 정답률은 시도 수 기준
    pg.evaluate("() => { localStorage.removeItem('mid_kor_seen_ids'); localStorage.removeItem('mid_kor_seen_base'); localStorage.removeItem('mid_kor_total_attempts'); localStorage.setItem('mid_kor_total_solved', '1035'); localStorage.setItem('mid_kor_total_correct', '800'); }")
    pg.reload(); pg.wait_for_timeout(700); attach(pg); enter(pg); pg.wait_for_timeout(250)
    chk('legacy 1,035 capped to 1000/1000', pg.locator('#statSolved').inner_text().replace('\n', '') == '1000/1000', pg.locator('#statSolved').inner_text())
    chk('legacy accuracy uses attempts (800/1035 = 77%)', pg.locator('#statRate').inner_text().replace('\n', '').startswith('77'), pg.locator('#statRate').inner_text())
    chk('no errors in MK-07', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


def group_mk09(b, ctx, pg):
    CUR['group'] = 'MK-09'
    attach(pg)
    pg.set_viewport_size({'width': 360, 'height': 740})
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg); km = keys_map(pg)
    start_exam(pg, 0, '6월')
    d = store(pg)['mid_kor_exam']; ids = d['ids']; q0 = km[ids[0]]
    answer_correct(pg, km, ids[0]); pg.wait_for_timeout(100)
    tap(pg, '#exOmr'); pg.wait_for_timeout(150)
    tap(pg, '[data-oi="23"]'); pg.wait_for_timeout(300)
    chk('OMR closes after picking 24', not visible(pg, '#omrSheet'))
    chk('now at Q24 with Q1 answer kept', pg.locator('#exPos').inner_text().replace(' ', '') == '24/45' and store(pg)['mid_kor_exam']['answers'][0] == q0['a'], pg.locator('#exPos').inner_text())
    shot(pg, 'mk09-at24')
    tap(pg, '#exQuit'); pg.wait_for_timeout(450)
    chk('one exit tap after OMR jump returns home', visible(pg, '#home'), 'home' if visible(pg, '#home') else 'still ' + pg.locator('#exPos').inner_text())
    chk('answer preserved after exit', store(pg)['mid_kor_exam']['answers'][0] == q0['a'] and store(pg)['mid_kor_exam']['ids'] == ids)
    tap(pg, '#ctaStart'); pg.wait_for_timeout(200)
    chk('resume meta shows 1/45', visible(pg, '#exResumeGo') and '1/45' in pg.locator('#exResumeMeta').inner_text(), pg.locator('#exResumeMeta').inner_text() if visible(pg, '#exResumeMeta') else '')
    tap(pg, '#exResumeGo'); pg.wait_for_timeout(300)
    chk('resume starts at Q2', pg.locator('#exPos').inner_text().replace(' ', '') == '2/45', pg.locator('#exPos').inner_text())
    # 브라우저 뒤로가기 경로
    tap(pg, '#exOmr'); pg.wait_for_timeout(150); tap(pg, '[data-oi="23"]'); pg.wait_for_timeout(300)
    chk('at Q24 again', pg.locator('#exPos').inner_text().replace(' ', '') == '24/45')
    pg.go_back(); pg.wait_for_timeout(450)
    chk('one browser back after OMR jump returns home', visible(pg, '#home'), 'home' if visible(pg, '#home') else 'still ' + pg.locator('#exPos').inner_text())
    chk('answer preserved after back', store(pg)['mid_kor_exam']['answers'][0] == q0['a'])
    tap(pg, '#ctaStart'); tap(pg, '#exResumeGo'); pg.wait_for_timeout(300)
    chk('resume still at Q2 after back', pg.locator('#exPos').inner_text().replace(' ', '') == '2/45', pg.locator('#exPos').inner_text())
    chk('no errors in MK-09', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


GROUPS = [('mk01', group_mk01), ('mk02', group_mk02), ('mk03', group_mk03), ('mk04', group_mk04),
          ('r2601', group_r2601), ('r2602', group_r2602), ('r2603', group_r2603),
          ('mk06', group_mk06), ('mk07', group_mk07), ('mk09', group_mk09),
          ('regress', group_regress), ('offline', group_offline)]


def main():
    want = sys.argv[1:] or [g[0] for g in GROUPS]
    global RESULTS
    start_local_server()
    with sync_playwright() as pw:
        for gname, fn in GROUPS:
            if gname not in want:
                continue
            ok_done = False
            for attempt in range(1, 7):
                before = len(RESULTS)
                CUR['group'] = gname
                try:
                    b, ctx0, pg0 = launch(pw)
                    fn(b, ctx0, pg0)
                    b.close()
                    ok_done = True
                    break
                except Exception as e:
                    print('GROUP %s attempt %d crashed: %s' % (gname, attempt, str(e)[:220]), flush=True)
                    traceback.print_exc()
                    del RESULTS[before:]
                    try:
                        b.close()
                    except Exception:
                        pass
                    time.sleep(2)
            if not ok_done:
                chk(gname + ' completed', False, 'browser crashed repeatedly')
    out = ROOT / ('results-%s-v27.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)


if __name__ == '__main__':
    main()
