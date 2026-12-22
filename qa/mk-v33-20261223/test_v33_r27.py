#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v29 — 이슈 #6 Codex v27 재검수 R27-01~04 + MK-05/08/10 검증.
로컬 서버: 이 스크립트가 /workspace/work 를 루트로 127.0.0.1:8892 에서 직접 띄운다.
"""
import json, os, sys, time, traceback, threading, functools, http.server, socketserver, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE

ROOT = Path('/workspace/work/happystudy/qa/mk-v33-20261223')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8892/happystudy/middle-korean/')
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
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8892), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.4)
    return srv


def wait_result(pg, timeout=5000):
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
        m[q.id] = { a: q.a, len: q.choices.length, choices: q.choices, why: q.why, note: q.note, grade: q.grade, area: ar.id, q: q.q };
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
    try:
        return pg.locator(sel).first.is_visible()
    except Exception:
        return False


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


def fresh_ctx(b, width=390, height=844):
    return b.new_context(viewport={'width': width, 'height': height}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)


def start_exam(pg, gi, rnd):
    enter(pg)
    tap(pg, '#ctaStart')
    tap(pg, '[data-eg="%d"]' % gi)
    tap(pg, '[data-er="%s"]' % rnd)
    tap(pg, '#exStartBtn')
    pg.wait_for_timeout(180)


def submit_omr(pg):
    tap(pg, '#exOmr')
    tap(pg, '#omrSubmit')
    if visible(pg, '#omrSubmit'):
        tap(pg, '#omrSubmit')
    wait_result(pg)


def answer_correct(pg, km, qid):
    a = km[qid]['a']
    pg.locator('#exChoices .choice:nth-child(%d)' % (a + 1)).click()
    pg.wait_for_timeout(120)


def answer_wrong(pg, km, qid):
    a = (km[qid]['a'] + 1) % km[qid]['len']
    pg.locator('#exChoices .choice:nth-child(%d)' % (a + 1)).click()
    pg.wait_for_timeout(120)


def exam_answers_and_label(d):
    return d.get('answers'), d.get('label')


# ================================================================ R27-01
def group_r2701(b, ctx, pg):
    CUR['group'] = 'R27-01'

    # ---------- (1) 이어풀기 '새로 시작' 삭제 확인창이 열린 사이 A가 다른 시험으로 교체 ----------
    ctx1 = fresh_ctx(b)
    pa = attach(ctx1.new_page())
    pa.goto(URL); pa.wait_for_timeout(600); enter(pa); km = keys_map(pa)
    start_exam(pa, 0, '6월')
    d0 = store(pa)['mid_kor_exam']; old_id = d0['examId']; old_ids = d0['ids']
    answer_correct(pa, km, old_ids[0]); tap(pa, '#exQuit'); pa.wait_for_timeout(350)
    chk('setup: 중1 6월 1답 저장', store(pa)['mid_kor_exam']['answers'][0] == km[old_ids[0]]['a'] and store(pa)['mid_kor_exam']['examId'] == old_id)

    pb = new_page(ctx1)
    pb.goto(URL); pb.wait_for_timeout(600); enter(pb)
    tap(pb, '#ctaStart'); pb.wait_for_timeout(180)
    chk('B sees resume panel 1/45', visible(pb, '#exResumeGo') and '1/45' in pb.locator('#exResumeMeta').inner_text(), pb.locator('#exResumeMeta').inner_text() if visible(pb, '#exResumeMeta') else '')
    tap(pb, '#exResumeDrop'); pb.wait_for_timeout(180)
    chk('B drop confirm open (중1 6월 · 1문항)', visible(pb, '#examConfirm') and '1문항' in pb.locator('#examConfirmDesc').inner_text() and '중1' in pb.locator('#examConfirmDesc').inner_text(), pb.locator('#examConfirmDesc').inner_text()[:80])
    shot(pb, 'r2701-b-old-confirm')

    # A: 홈 → 고1 11월로 교체 승인 → 두 답
    tap(pa, '#ctaStart'); pa.wait_for_timeout(150)
    tap(pa, '[data-eg="3"]'); tap(pa, '[data-er="11월"]'); tap(pa, '#exStartBtn'); pa.wait_for_timeout(250)
    chk('A swap confirm appears', visible(pa, '#examConfirm'))
    tap(pa, '#examConfirmOk'); pa.wait_for_timeout(400)
    new = store(pa)['mid_kor_exam']
    new_id, new_started, new_ids = new['examId'], new['startedAt'], new['ids']
    chk('A new exam 고1 11월 with new examId', new_id != old_id and new['gi'] == 3 and new['round'] == '11월' and all(a is None for a in new['answers']), (new_id, new['gi'], new['round']))
    answer_correct(pa, km, new_ids[0]); tap(pa, '#exNext'); answer_correct(pa, km, new_ids[1]); pa.wait_for_timeout(300)
    saved = store(pa)['mid_kor_exam']
    chk('A saved new exam 2 answers', saved['answers'][0] == km[new_ids[0]]['a'] and saved['answers'][1] == km[new_ids[1]]['a'] and saved['examId'] == new_id)
    shot(pa, 'r2701-a-new-exam')

    # B: 확인창은 여전히 옛 내용. '삭제하기' 눌러도 새 시험을 지우면 안 된다.
    pb.wait_for_timeout(400)
    chk('B stale confirm still open before click', visible(pb, '#examConfirm') and '1문항' in pb.locator('#examConfirmDesc').inner_text(), pb.locator('#examConfirmDesc').inner_text()[:60])
    tap(pb, '#examConfirmOk'); pb.wait_for_timeout(500)
    st = store(pb)
    after = st.get('mid_kor_exam') or {}
    chk('R27-01(1) B approval discarded: new exam id/startedAt/ids/answers intact', after.get('examId') == new_id and after.get('startedAt') == new_started and after.get('ids') == new_ids and after.get('answers') == saved['answers'],
        (after.get('examId'), after.get('startedAt'), (after.get('answers') or [])[:3]))
    chk('R27-01(1) B sees notice that previous approval was cancelled', visible(pb, '#toast') and ('취소' in pb.locator('#toast').inner_text() or '바뀌' in pb.locator('#toast').inner_text()), pb.locator('#toast').inner_text() if visible(pb, '#toast') else '')
    chk('R27-01(1) B exam sheet now reflects new exam (고1 · 11월 2/45)', visible(pb, '#exResumeGo') and '고1 · 11월' in pb.locator('#exResumeMeta').inner_text() and '2/45' in pb.locator('#exResumeMeta').inner_text(), pb.locator('#exResumeMeta').inner_text() if visible(pb, '#exResumeMeta') else '')
    shot(pb, 'r2701-b-after-discard')
    chk('R27-01(1) no grading/ledger from discarded approval', not st.get('mid_kor_exam_graded') and not st.get('mid_kor_exam_last'), (st.get('mid_kor_exam_graded'), st.get('mid_kor_exam_last')))

    # A 재접속 → 새 시험 이어풀기
    pa.reload(); pa.wait_for_timeout(750); enter(pa); pa.wait_for_timeout(300)
    chk('A reload: CTA resumes new exam 2/45', '이어' in pa.locator('#ctaTT').inner_text() and '2/45' in pa.locator('#ctaHint').inner_text(), (pa.locator('#ctaTT').inner_text(), pa.locator('#ctaHint').inner_text()))
    tap(pa, '#ctaStart'); pa.wait_for_timeout(180)
    chk('A reload: resume meta 고1 · 11월 2/45', visible(pa, '#exResumeGo') and '고1 · 11월' in pa.locator('#exResumeMeta').inner_text() and '2/45' in pa.locator('#exResumeMeta').inner_text(), pa.locator('#exResumeMeta').inner_text() if visible(pa, '#exResumeMeta') else '')
    tap(pa, '#exResumeGo'); pa.wait_for_timeout(300)
    dres = store(pa)['mid_kor_exam']
    chk('A resume keeps examId/startedAt/ids/answers at Q3', pa.locator('#exPos').inner_text().replace(' ', '') == '3/45' and dres['examId'] == new_id and dres['startedAt'] == new_started and dres['ids'] == new_ids and dres['answers'] == saved['answers'],
        (pa.locator('#exPos').inner_text(), dres.get('examId')))
    chk('A no page errors in (1)', not pa._errs and not pa._cons, (pa._errs[:2], pa._cons[:2]))
    chk('B no page errors in (1)', not pb._errs and not pb._cons, (pb._errs[:2], pb._cons[:2]))
    ctx1.close()

    # ---------- (2) '45문항 시작하기' 확인창이 열린 사이 A가 다른 시험으로 교체 ----------
    ctx2 = fresh_ctx(b)
    pa2 = attach(ctx2.new_page()); pa2.goto(URL); pa2.wait_for_timeout(600); enter(pa2); km2 = keys_map(pa2)
    start_exam(pa2, 0, '6월')
    d0 = store(pa2)['mid_kor_exam']; old_id2 = d0['examId']; oids2 = d0['ids']
    answer_correct(pa2, km2, oids2[0]); tap(pa2, '#exQuit'); pa2.wait_for_timeout(350)
    pb2 = new_page(ctx2); pb2.goto(URL); pb2.wait_for_timeout(600); enter(pb2)
    tap(pb2, '#ctaStart'); pb2.wait_for_timeout(150)
    tap(pb2, '[data-eg="3"]'); tap(pb2, '[data-er="11월"]'); tap(pb2, '#exStartBtn'); pb2.wait_for_timeout(200)
    chk('R27-01(2) B start confirm open with 삭제하고 새로 시작', visible(pb2, '#examConfirm') and pb2.locator('#examConfirmOk').inner_text().strip() == '삭제하고 새로 시작', pb2.locator('#examConfirmDesc').inner_text()[:70])
    # A also switches to 고1 11월
    tap(pa2, '#ctaStart'); pa2.wait_for_timeout(150)
    tap(pa2, '[data-eg="3"]'); tap(pa2, '[data-er="11월"]'); tap(pa2, '#exStartBtn'); pa2.wait_for_timeout(200)
    tap(pa2, '#examConfirmOk'); pa2.wait_for_timeout(400)
    n2 = store(pa2)['mid_kor_exam']; n2_id, n2_st, n2_ids = n2['examId'], n2['startedAt'], n2['ids']
    answer_correct(pa2, km2, n2_ids[0]); tap(pa2, '#exNext'); answer_correct(pa2, km2, n2_ids[1]); pa2.wait_for_timeout(250)
    saved2 = store(pa2)['mid_kor_exam']
    chk('R27-01(2) A new exam starts with 2 answers', n2_id != old_id2 and saved2['examId'] == n2_id and saved2['answers'][1] == km2[n2_ids[1]]['a'])
    pb2.wait_for_timeout(350)
    tap(pb2, '#examConfirmOk'); pb2.wait_for_timeout(500)
    st2 = store(pb2)
    after2 = st2.get('mid_kor_exam') or {}
    chk('R27-01(2) B stale start approval discarded: new exam intact (not empty 중1)', after2.get('examId') == n2_id and after2.get('startedAt') == n2_st and after2.get('ids') == n2_ids and after2.get('answers') == saved2['answers'] and after2.get('gi') == 3,
        (after2.get('examId'), after2.get('gi'), (after2.get('answers') or [])[:3]))
    chk('R27-01(2) B informed approval cancelled', visible(pb2, '#toast') and ('취소' in pb2.locator('#toast').inner_text() or '바뀌' in pb2.locator('#toast').inner_text()), pb2.locator('#toast').inner_text() if visible(pb2, '#toast') else '')
    shot(pb2, 'r2701-start-discarded')
    # B 재접속 2회 후에도 새 시험 유지
    pb2.reload(); pb2.wait_for_timeout(700); enter(pb2); pb2.wait_for_timeout(250)
    pb2.reload(); pb2.wait_for_timeout(700); enter(pb2); pb2.wait_for_timeout(250)
    st2b = store(pb2).get('mid_kor_exam') or {}
    chk('R27-01(2) B reload x2: new exam preserved (id/startedAt/ids/answers)', st2b.get('examId') == n2_id and st2b.get('startedAt') == n2_st and st2b.get('ids') == n2_ids and st2b.get('answers') == saved2['answers'],
        (st2b.get('examId'), (st2b.get('answers') or [])[:3]))
    chk('R27-01(2) B home CTA shows 2/45 resume', '이어' in pb2.locator('#ctaTT').inner_text() and '2/45' in pb2.locator('#ctaHint').inner_text(), (pb2.locator('#ctaTT').inner_text(), pb2.locator('#ctaHint').inner_text()))
    chk('R27-01(2) no errors', not pa2._errs and not pa2._cons and not pb2._errs and not pb2._cons, (pa2._errs[:2], pb2._errs[:2]))
    ctx2.close()

    # ---------- (3) 같은 시험, A가 답을 1 → 3개로 늘림: 최신 개수로 다시 묻기 ----------
    ctx3 = fresh_ctx(b)
    pa3 = attach(ctx3.new_page()); pa3.goto(URL); pa3.wait_for_timeout(600); enter(pa3); km3 = keys_map(pa3)
    start_exam(pa3, 0, '6월')
    d3 = store(pa3)['mid_kor_exam']; ids3 = d3['ids']; exid3 = d3['examId']
    answer_correct(pa3, km3, ids3[0]); tap(pa3, '#exQuit'); pa3.wait_for_timeout(350)
    pb3 = new_page(ctx3); pb3.goto(URL); pb3.wait_for_timeout(600); enter(pb3)
    tap(pb3, '#ctaStart'); pb3.wait_for_timeout(150)
    tap(pb3, '#exResumeDrop'); pb3.wait_for_timeout(180)
    chk('R27-01(3) B drop confirm shows 1문항', visible(pb3, '#examConfirm') and '1문항' in pb3.locator('#examConfirmDesc').inner_text(), pb3.locator('#examConfirmDesc').inner_text()[:70])
    shot(pb3, 'r2701-more-before')
    # A resumes same exam and answers Q2, Q3
    tap(pa3, '#ctaStart'); pa3.wait_for_timeout(150)
    tap(pa3, '#exResumeGo'); pa3.wait_for_timeout(300)
    answer_correct(pa3, km3, ids3[1]); tap(pa3, '#exNext'); answer_correct(pa3, km3, ids3[2]); pa3.wait_for_timeout(300)
    saved3 = store(pa3)['mid_kor_exam']
    chk('setup: A same exam now 3 answers', saved3['examId'] == exid3 and sum(1 for a in saved3['answers'] if a is not None) == 3)
    pb3.wait_for_timeout(400)
    chk('B stale dialog still says 1문항 before clicking', visible(pb3, '#examConfirm') and '1문항' in pb3.locator('#examConfirmDesc').inner_text(), pb3.locator('#examConfirmDesc').inner_text()[:70])
    # B clicks 삭제하기 → should NOT delete yet; should re-ask with 3문항
    tap(pb3, '#examConfirmOk'); pb3.wait_for_timeout(500)
    st3 = store(pb3)
    chk('R27-01(3) after first OK: dialog re-asks with latest count 3문항', visible(pb3, '#examConfirm') and '3문항' in pb3.locator('#examConfirmDesc').inner_text(), pb3.locator('#examConfirmDesc').inner_text()[:80] if visible(pb3, '#examConfirmDesc') else 'dialog closed')
    chk('R27-01(3) saved 3-answer exam NOT deleted on first OK', (st3.get('mid_kor_exam') or {}).get('examId') == exid3 and sum(1 for a in st3['mid_kor_exam']['answers'] if a is not None) == 3, (st3.get('mid_kor_exam') or {}).get('examId'))
    shot(pb3, 'r2701-more-reask')
    # Second OK (no further change) → deletes
    tap(pb3, '#examConfirmOk'); pb3.wait_for_timeout(500)
    st3b = store(pb3)
    chk('R27-01(3) second OK deletes saved exam', st3b.get('mid_kor_exam') is None, st3b.get('mid_kor_exam'))
    chk('R27-01(3) no ledger/result from delete', not st3b.get('mid_kor_exam_graded') and not st3b.get('mid_kor_exam_last'), (st3b.get('mid_kor_exam_graded'), st3b.get('mid_kor_exam_last')))
    chk('R27-01(3) no errors', not pa3._errs and not pa3._cons and not pb3._errs and not pb3._cons, (pa3._errs[:2], pb3._errs[:2]))
    ctx3.close()

    # ---------- (4) 취소 대조군: 확인창 열어 둔 사이 시험 교체 후 취소 → 새 시험 보존 ----------
    ctx4 = fresh_ctx(b)
    pa4 = attach(ctx4.new_page()); pa4.goto(URL); pa4.wait_for_timeout(600); enter(pa4); km4 = keys_map(pa4)
    start_exam(pa4, 0, '6월')
    d4 = store(pa4)['mid_kor_exam']; ids4 = d4['ids']
    answer_correct(pa4, km4, ids4[0]); tap(pa4, '#exQuit'); pa4.wait_for_timeout(350)
    pb4 = new_page(ctx4); pb4.goto(URL); pb4.wait_for_timeout(600); enter(pb4)
    tap(pb4, '#ctaStart'); pb4.wait_for_timeout(150); tap(pb4, '#exResumeDrop'); pb4.wait_for_timeout(180)
    chk('control: B drop confirm open', visible(pb4, '#examConfirm'))
    tap(pa4, '#ctaStart'); pa4.wait_for_timeout(150)
    tap(pa4, '[data-eg="1"]'); tap(pa4, '[data-er="3월"]'); tap(pa4, '#exStartBtn'); pa4.wait_for_timeout(200)
    tap(pa4, '#examConfirmOk'); pa4.wait_for_timeout(400)
    n4 = store(pa4)['mid_kor_exam']; n4_id = n4['examId']; n4_ids = n4['ids']
    answer_correct(pa4, km4, n4_ids[0]); pa4.wait_for_timeout(250)
    saved4 = store(pa4)['mid_kor_exam']
    pb4.wait_for_timeout(300)
    tap(pb4, '#examConfirmCancel'); pb4.wait_for_timeout(350)
    st4 = store(pb4).get('mid_kor_exam') or {}
    chk('control: cancel keeps new exam fully intact', st4.get('examId') == n4_id and st4.get('ids') == n4_ids and st4.get('startedAt') == n4['startedAt'] and st4.get('answers') == saved4['answers'],
        (st4.get('examId'), (st4.get('answers') or [])[:2]))
    chk('control: confirm closed after cancel', not visible(pb4, '#examConfirm'))
    chk('control: no errors', not pa4._errs and not pa4._cons and not pb4._errs and not pb4._cons, (pa4._errs[:2], pb4._errs[:2]))
    ctx4.close()


# ================================================================ R27-02
def group_r2702(b, ctx, pg):
    CUR['group'] = 'R27-02'
    # (1) 삭제 확인창을 열어 둔 사이 만료 → 승인 시 자동 채점 먼저 확정
    ctx1 = fresh_ctx(b)
    pa = attach(ctx1.new_page())
    pa.clock.install()
    pa.goto(URL); pa.wait_for_timeout(500); enter(pa); km = keys_map(pa)
    start_exam(pa, 0, '6월')
    d = store(pa)['mid_kor_exam']; ids = d['ids']; exid = d['examId']
    answer_correct(pa, km, ids[0]); tap(pa, '#exQuit'); pa.wait_for_timeout(350)
    tap(pa, '#ctaStart'); pa.wait_for_timeout(150)
    el = pa.evaluate('Date.now()') - d['startedAt']
    pa.clock.fast_forward(max(0, 79 * 60 * 1000 + 58 * 1000 - el)); pa.wait_for_timeout(40)
    el2 = pa.evaluate('Date.now()') - d['startedAt']
    chk('setup: clock at 79:58 (< 80 min)', 79 * 60 * 1000 <= el2 < 80 * 60 * 1000, el2)
    tap(pa, '#exResumeDrop'); pa.wait_for_timeout(200)
    desc = pa.locator('#examConfirmDesc').inner_text() if visible(pa, '#examConfirmDesc') else ''
    chk('R27-02 confirm open with ~00:02 left', visible(pa, '#examConfirm') and '남은 시간 00:0' in desc and '1문항' in desc, desc[:90])
    shot(pa, 'r2702-late-drop-confirm')
    el3 = pa.evaluate('Date.now()') - d['startedAt']
    pa.clock.fast_forward(max(0, 80 * 60 * 1000 + 1100 - el3)); pa.wait_for_timeout(40)
    el4 = pa.evaluate('Date.now()') - d['startedAt']
    chk('clock past 80:01.1 while dialog open', el4 >= 80 * 60 * 1000 + 1000, el4)
    tap(pa, '#examConfirmOk'); pa.wait_for_timeout(700)
    st = store(pa)
    last = st.get('mid_kor_exam_last') or {}
    chk('R27-02(1) expired exam auto-graded 1/45 (auto) on drop approval', last.get('key') == exid and last.get('auto') is True and last.get('correct') == 1 and last.get('total') == 45 and len(last.get('missed') or []) == 44,
        {k: last.get(k) for k in ('key', 'auto', 'correct', 'total')})
    chk('R27-02(1) ledger has 1 entry for examId', isinstance(st.get('mid_kor_exam_graded'), dict) and list(st['mid_kor_exam_graded'].keys()) == [exid], st.get('mid_kor_exam_graded'))
    chk('R27-02(1) notice saved 1/45', isinstance(st.get('mid_kor_exam_notice'), dict) and st['mid_kor_exam_notice'].get('correct') == 1 and st['mid_kor_exam_notice'].get('key') == exid, st.get('mid_kor_exam_notice'))
    chk('R27-02(1) stats once: attempts 1 / solved 1 / correct 1', str(st.get('mid_kor_total_attempts')) == '1' and str(st.get('mid_kor_total_solved')) == '1' and str(st.get('mid_kor_total_correct')) == '1', (st.get('mid_kor_total_attempts'), st.get('mid_kor_total_solved'), st.get('mid_kor_total_correct')))
    chk('R27-02(1) stats.exam 1/1 · wrong 0', (st.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 1 and (st.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 1 and len(st.get('mid_kor_wrong_list') or []) == 0, (st.get('mid_kor_stats', {}).get('exam'), st.get('mid_kor_wrong_list')))
    chk('R27-02(1) saved exam cleared only after grading', st.get('mid_kor_exam') is None, st.get('mid_kor_exam'))
    chk('R27-02(1) sheet resume panel hidden after graded', not visible(pa, '#exResumeGo'))
    shot(pa, 'r2702-late-drop-after')
    # 홈으로 → 안내 보임
    tap(pa, '#exSheetClose'); pa.wait_for_timeout(300)
    chk('R27-02(1) home notice visible 1/45', visible(pa, '#examNotice') and '1/45' in pa.locator('#examNoticeText').inner_text(), pa.locator('#examNoticeText').inner_text() if visible(pa, '#examNoticeText') else '')
    shot(pa, 'r2702-home-notice')
    # 재접속 2회 — 누락·중복 없음
    pa.reload(); pa.wait_for_timeout(800); enter(pa); pa.wait_for_timeout(350)
    st1 = store(pa)
    chk('R27-02(1) reload1: same result, ledger 1, attempts 1, notice still', (st1.get('mid_kor_exam_last') or {}).get('key') == exid and (st1.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(st1.get('mid_kor_exam_graded') or {}) == 1 and str(st1.get('mid_kor_total_attempts')) == '1' and visible(pa, '#examNotice'),
        ((st1.get('mid_kor_exam_last') or {}).get('correct'), len(st1.get('mid_kor_exam_graded') or {}), st1.get('mid_kor_total_attempts'), visible(pa, '#examNotice')))
    pa.reload(); pa.wait_for_timeout(800); enter(pa); pa.wait_for_timeout(350)
    st2 = store(pa)
    chk('R27-02(1) reload2: still 1 result / 1 ledger / 1 attempt', (st2.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(st2.get('mid_kor_exam_graded') or {}) == 1 and str(st2.get('mid_kor_total_attempts')) == '1' and visible(pa, '#examNotice'),
        ((st2.get('mid_kor_exam_last') or {}).get('correct'), len(st2.get('mid_kor_exam_graded') or {}), st2.get('mid_kor_total_attempts')))
    chk('R27-02(1) home 1/1050 & 100% & 1일', pa.locator('#statSolved').inner_text().replace('\n', '') == '1/1050' and pa.locator('#statRate').inner_text().replace('\n', '') == '100%' and pa.locator('#statStreak').inner_text().replace('\n', '').strip() == '1일',
        (pa.locator('#statSolved').inner_text(), pa.locator('#statRate').inner_text()))
    shot(pa, 'r2702-reload-home')
    chk('R27-02(1) no errors', not pa._errs and not pa._cons, (pa._errs[:2], pa._cons[:2]))
    ctx1.close()

    # (2) 만료 정각(>= 80:00) 경계에서 승인 → 먼저 채점
    ctx2 = fresh_ctx(b)
    pa2 = attach(ctx2.new_page()); pa2.clock.install()
    pa2.goto(URL); pa2.wait_for_timeout(500); enter(pa2); km2 = keys_map(pa2)
    start_exam(pa2, 0, '3월')
    d2 = store(pa2)['mid_kor_exam']; ids2 = d2['ids']
    answer_correct(pa2, km2, ids2[0]); tap(pa2, '#exQuit'); pa2.wait_for_timeout(350)
    tap(pa2, '#ctaStart'); pa2.wait_for_timeout(150)
    el = pa2.evaluate('Date.now()') - d2['startedAt']
    pa2.clock.fast_forward(max(0, 80 * 60 * 1000 - el - 800)); pa2.wait_for_timeout(40)
    tap(pa2, '#exResumeDrop'); pa2.wait_for_timeout(150)
    chk('boundary: confirm open just before 80:00', visible(pa2, '#examConfirm') and (pa2.evaluate('Date.now()') - d2['startedAt']) < 80 * 60 * 1000, pa2.evaluate('Date.now()') - d2['startedAt'])
    elb = pa2.evaluate('Date.now()') - d2['startedAt']
    pa2.clock.fast_forward(max(0, 80 * 60 * 1000 - elb)); pa2.wait_for_timeout(40)
    ela = pa2.evaluate('Date.now()') - d2['startedAt']
    chk('boundary: clock at 80:00 (within 150ms of exact limit)', 80 * 60 * 1000 <= ela < 80 * 60 * 1000 + 150, ela)
    tap(pa2, '#examConfirmOk'); pa2.wait_for_timeout(700)
    stb = store(pa2)
    chk('boundary 80:00: graded first, ledger 1, result 1/45, saved cleared', (stb.get('mid_kor_exam_last') or {}).get('key') == d2['examId'] and (stb.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(stb.get('mid_kor_exam_graded') or {}) == 1 and stb.get('mid_kor_exam') is None,
        ((stb.get('mid_kor_exam_last') or {}).get('key'), len(stb.get('mid_kor_exam_graded') or {}), stb.get('mid_kor_exam')))
    pa2.reload(); pa2.wait_for_timeout(800); enter(pa2); pa2.wait_for_timeout(300)
    pa2.reload(); pa2.wait_for_timeout(800); enter(pa2); pa2.wait_for_timeout(300)
    stb2 = store(pa2)
    chk('boundary 80:00 reload x2: still 1 result / 1 attempt', (stb2.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(stb2.get('mid_kor_exam_graded') or {}) == 1 and str(stb2.get('mid_kor_total_attempts')) == '1',
        ((stb2.get('mid_kor_exam_last') or {}).get('correct'), len(stb2.get('mid_kor_exam_graded') or {}), stb2.get('mid_kor_total_attempts')))
    chk('boundary no errors', not pa2._errs and not pa2._cons, (pa2._errs[:2], pa2._cons[:2]))
    ctx2.close()

    # (3) 79:59 만료 전 승인 → 정상 삭제(채점 없음)
    ctx3 = fresh_ctx(b)
    pa3 = attach(ctx3.new_page()); pa3.clock.install()
    pa3.goto(URL); pa3.wait_for_timeout(500); enter(pa3); km3 = keys_map(pa3)
    start_exam(pa3, 0, '6월')
    d3 = store(pa3)['mid_kor_exam']; ids3 = d3['ids']
    answer_correct(pa3, km3, ids3[0]); tap(pa3, '#exQuit'); pa3.wait_for_timeout(350)
    tap(pa3, '#ctaStart'); pa3.wait_for_timeout(150)
    el = pa3.evaluate('Date.now()') - d3['startedAt']
    pa3.clock.fast_forward(max(0, 79 * 60 * 1000 + 59 * 1000 - el)); pa3.wait_for_timeout(40)
    tap(pa3, '#exResumeDrop'); pa3.wait_for_timeout(150)
    tap(pa3, '#examConfirmOk'); pa3.wait_for_timeout(450)
    stc = store(pa3)
    chk('79:59 approval before expiry: normal delete, no grading', stc.get('mid_kor_exam') is None and not stc.get('mid_kor_exam_graded') and not stc.get('mid_kor_exam_last'), (stc.get('mid_kor_exam'), stc.get('mid_kor_exam_graded'), stc.get('mid_kor_exam_last')))
    chk('79:59 normal delete toast', visible(pa3, '#toast') and '삭제' in pa3.locator('#toast').inner_text(), pa3.locator('#toast').inner_text() if visible(pa3, '#toast') else '')
    chk('79:59 no errors', not pa3._errs and not pa3._cons, (pa3._errs[:2], pa3._cons[:2]))
    ctx3.close()

    # (4) 만료된 채 확인창을 취소 → 그 자리에서 1회 자동 채점, 재접속에도 중복 없음
    ctx4 = fresh_ctx(b)
    pa4 = attach(ctx4.new_page()); pa4.clock.install()
    pa4.goto(URL); pa4.wait_for_timeout(500); enter(pa4); km4 = keys_map(pa4)
    start_exam(pa4, 0, '6월')
    d4 = store(pa4)['mid_kor_exam']; ids4 = d4['ids']
    answer_correct(pa4, km4, ids4[0]); tap(pa4, '#exQuit'); pa4.wait_for_timeout(350)
    tap(pa4, '#ctaStart'); pa4.wait_for_timeout(150)
    el = pa4.evaluate('Date.now()') - d4['startedAt']
    pa4.clock.fast_forward(max(0, 79 * 60 * 1000 + 58 * 1000 - el)); pa4.wait_for_timeout(40)
    tap(pa4, '#exResumeDrop'); pa4.wait_for_timeout(150)
    chk('cancel-expired setup: confirm open', visible(pa4, '#examConfirm'))
    pa4.clock.fast_forward(80 * 60 * 1000); pa4.wait_for_timeout(40)
    tap(pa4, '#examConfirmCancel'); pa4.wait_for_timeout(700)
    std = store(pa4)
    chk('cancel after expiry: auto-graded once (1/45, ledger 1, saved cleared)', (std.get('mid_kor_exam_last') or {}).get('key') == d4['examId'] and (std.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(std.get('mid_kor_exam_graded') or {}) == 1 and std.get('mid_kor_exam') is None,
        ((std.get('mid_kor_exam_last') or {}).get('correct'), len(std.get('mid_kor_exam_graded') or {}), std.get('mid_kor_exam') is None))
    pa4.reload(); pa4.wait_for_timeout(800); enter(pa4); pa4.wait_for_timeout(300)
    pa4.reload(); pa4.wait_for_timeout(800); enter(pa4); pa4.wait_for_timeout(300)
    std2 = store(pa4)
    chk('cancel after expiry reload x2: still 1 result / 1 attempt', (std2.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(std2.get('mid_kor_exam_graded') or {}) == 1 and str(std2.get('mid_kor_total_attempts')) == '1',
        ((std2.get('mid_kor_exam_last') or {}).get('correct'), len(std2.get('mid_kor_exam_graded') or {}), std2.get('mid_kor_total_attempts')))
    chk('cancel-expired no errors', not pa4._errs and not pa4._cons, (pa4._errs[:2], pa4._cons[:2]))
    ctx4.close()

    # (5) 시작 확인창을 열어 둔 채 만료 → 승인 시 먼저 채점 후 새 시험(만료 배너)
    ctx5 = fresh_ctx(b)
    pa5 = attach(ctx5.new_page()); pa5.clock.install()
    pa5.goto(URL); pa5.wait_for_timeout(500); enter(pa5); km5 = keys_map(pa5)
    start_exam(pa5, 0, '6월')
    d5 = store(pa5)['mid_kor_exam']; ids5 = d5['ids']
    answer_correct(pa5, km5, ids5[0]); tap(pa5, '#exQuit'); pa5.wait_for_timeout(350)
    tap(pa5, '#ctaStart'); pa5.wait_for_timeout(150)
    tap(pa5, '[data-eg="1"]'); tap(pa5, '[data-er="9월"]')
    el = pa5.evaluate('Date.now()') - d5['startedAt']
    pa5.clock.fast_forward(max(0, 79 * 60 * 1000 + 58 * 1000 - el)); pa5.wait_for_timeout(40)
    tap(pa5, '#exStartBtn'); pa5.wait_for_timeout(180)
    chk('start-modal setup: confirm open before expiry', visible(pa5, '#examConfirm') and '1문항' in pa5.locator('#examConfirmDesc').inner_text(), pa5.locator('#examConfirmDesc').inner_text()[:60])
    pa5.clock.fast_forward(80 * 60 * 1000); pa5.wait_for_timeout(40)
    tap(pa5, '#examConfirmOk'); pa5.wait_for_timeout(800)
    ste = store(pa5)
    newe = ste.get('mid_kor_exam') or {}
    chk('start-modal expired: old graded first (1/45 auto, ledger 1)', (ste.get('mid_kor_exam_last') or {}).get('key') == d5['examId'] and (ste.get('mid_kor_exam_last') or {}).get('correct') == 1 and len(ste.get('mid_kor_exam_graded') or {}) == 1,
        ((ste.get('mid_kor_exam_last') or {}).get('key'), len(ste.get('mid_kor_exam_graded') or {})))
    chk('start-modal expired: new exam started (m2 9월, new examId, empty)', newe.get('examId') and newe.get('examId') != d5['examId'] and newe.get('gi') == 1 and newe.get('round') == '9월' and all(a is None for a in newe.get('answers', [])),
        (newe.get('examId'), newe.get('gi'), newe.get('round')))
    chk('start-modal expired: banner shows old 1/45', visible(pa5, '#exBanner') and '1/45' in pa5.locator('#exBannerText').inner_text(), pa5.locator('#exBannerText').inner_text() if visible(pa5, '#exBanner') else 'no banner')
    shot(pa5, 'r2702-expired-start-new')
    chk('start-modal expired no errors', not pa5._errs and not pa5._cons, (pa5._errs[:2], pa5._cons[:2]))
    ctx5.close()


# ================================================================ R27-03
def _sum_stats(st):
    stats = st.get('mid_kor_stats') or {}
    area_keys = ['reading', 'literature', 'grammar', 'vocab']
    s = sum((stats.get(k) or {}).get('s', 0) for k in area_keys)
    c = sum((stats.get(k) or {}).get('c', 0) for k in area_keys)
    return s, c


def group_r2703(b, ctx, pg):
    CUR['group'] = 'R27-03'
    ctx1 = fresh_ctx(b)
    pa = attach(ctx1.new_page()); pa.goto(URL); pa.wait_for_timeout(600); enter(pa); km = keys_map(pa)
    start_exam(pa, 0, '6월')
    d = store(pa)['mid_kor_exam']; ids = d['ids']; exid = d['examId']
    answer_correct(pa, km, ids[0]); tap(pa, '#exNext')
    answer_correct(pa, km, ids[1]); tap(pa, '#exNext')
    answer_wrong(pa, km, ids[2]); tap(pa, '#exNext')
    answer_correct(pa, km, ids[3]); pa.wait_for_timeout(300)
    wrong_id = ids[2]

    pb = new_page(ctx1); pb.goto(URL); pb.wait_for_timeout(600); enter(pb)
    tap(pb, '#ctaStart'); pb.wait_for_timeout(180)
    tap(pb, '#exResumeGo'); pb.wait_for_timeout(300)
    chk('R27-03 setup: B on same exam at Q5', pb.locator('#exPos').inner_text().replace(' ', '') == '5/45' and store(pb)['mid_kor_exam']['examId'] == exid, pb.locator('#exPos').inner_text())

    submit_omr(pa)
    stA = store(pa)
    chk('R27-03 A submits: 3/45, attempts 4 / solved 4 / correct 3, wrong 1', pa.locator('#scoreNum').inner_text().strip() == '3' and str(stA.get('mid_kor_total_attempts')) == '4' and str(stA.get('mid_kor_total_solved')) == '4' and str(stA.get('mid_kor_total_correct')) == '3' and stA.get('mid_kor_wrong_list') == [wrong_id],
        (pa.locator('#scoreNum').inner_text(), stA.get('mid_kor_total_attempts'), stA.get('mid_kor_total_solved'), stA.get('mid_kor_total_correct'), stA.get('mid_kor_wrong_list')))
    chk('R27-03 A stats.exam 4/3 & ledger 1', (stA.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 4 and (stA.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 3 and len(stA.get('mid_kor_exam_graded') or {}) == 1, (stA.get('mid_kor_stats', {}).get('exam'), stA.get('mid_kor_exam_graded')))

    # B: 다른 탭 제출 → 확정 결과 화면(또는 잠금) → 홈으로
    pb.wait_for_timeout(800)
    chk('R27-03 B sees confirmed 3/45', visible(pb, '#result') and pb.locator('#scoreNum').inner_text().strip() == '3', (pb.locator('#scoreNum').inner_text() if visible(pb, '#result') else 'no result'))
    tap(pb, '#homeBtn'); pb.wait_for_timeout(500)
    chk('R27-03 B home (no reload) shows 4/1050 · 75% · 1일 · wrong 1', visible(pb, '#home') and pb.locator('#statSolved').inner_text().replace('\n', '') == '4/1050' and pb.locator('#statRate').inner_text().replace('\n', '') == '75%' and pb.locator('#statStreak').inner_text().replace('\n', '').strip() == '1일' and pb.locator('#pillWrong').inner_text().strip().startswith('1'),
        (pb.locator('#statSolved').inner_text(), pb.locator('#statRate').inner_text(), pb.locator('#statStreak').inner_text(), pb.locator('#pillWrong').inner_text()))
    shot(pb, 'r2703-b-home-4')

    # B: 새로고침 없이 고1 11월 시작 → 중복되지 않는 첫 문항만 맞혀 제출 → 홈 → 새로고침
    tap(pb, '#ctaStart'); pb.wait_for_timeout(200)
    tap(pb, '[data-eg="3"]'); tap(pb, '[data-er="11월"]'); tap(pb, '#exStartBtn'); pb.wait_for_timeout(300)
    chk('R27-03 B starts 고1 11월 without reload (no stale confirm)', visible(pb, '#exam') and not visible(pb, '#examConfirm'), pb.locator('#exLabel').inner_text() if visible(pb, '#exam') else 'not exam')
    d2 = store(pb)['mid_kor_exam']; ids2 = d2['ids']
    uniq = [j for j, qid in enumerate(ids2) if qid not in set(ids)]
    chk('R27-03 second exam has non-overlapping question', bool(uniq), len(uniq))
    j = uniq[0]
    tap(pb, '#exOmr'); pb.wait_for_timeout(160)
    tap(pb, '[data-oi="%d"]' % j); pb.wait_for_timeout(250)
    answer_correct(pb, km, ids2[j]); pb.wait_for_timeout(200)
    submit_omr(pb)
    chk('R27-03 B second exam 1/45', pb.locator('#scoreNum').inner_text().strip() == '1', pb.locator('#scoreNum').inner_text())
    tap(pb, '#homeBtn'); pb.wait_for_timeout(500)

    stB = store(pb)
    solved_expect = len(set(ids[:4]) | {ids2[j]})
    chk('R27-03 after 2nd exam: ledger 2 entries', isinstance(stB.get('mid_kor_exam_graded'), dict) and len(stB['mid_kor_exam_graded']) == 2, list((stB.get('mid_kor_exam_graded') or {}).keys()))
    chk('R27-03 merged: solved 5 / attempts 5 / correct 4 (not 1/1/1)', str(stB.get('mid_kor_total_solved')) == str(solved_expect) == '5' and str(stB.get('mid_kor_total_attempts')) == '5' and str(stB.get('mid_kor_total_correct')) == '4',
        (stB.get('mid_kor_total_solved'), stB.get('mid_kor_total_attempts'), stB.get('mid_kor_total_correct')))
    chk('R27-03 merged: wrong note keeps first exam wrong (1건, lost 0)', stB.get('mid_kor_wrong_list') == [wrong_id], stB.get('mid_kor_wrong_list'))
    chk('R27-03 merged: stats.exam 5 / 4', (stB.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 5 and (stB.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 4, stB.get('mid_kor_stats', {}).get('exam'))
    as_, ac_ = _sum_stats(stB)
    chk('R27-03 merged: area stats sum 5 / 4', as_ == 5 and ac_ == 4, (as_, ac_, stB.get('mid_kor_stats')))
    seen_ids = stB.get('mid_kor_seen_ids') or {}
    chk('R27-03 merged: seen ids include first 4 + unique new one', all(q in seen_ids for q in ids[:4]) and ids2[j] in seen_ids and len(seen_ids) == 5, len(seen_ids))
    chk('R27-03 B home after reload: 5/1050 · 80% · wrong 1', pb.locator('#statSolved').inner_text().replace('\n', '') == '5/1050' and pb.locator('#statRate').inner_text().replace('\n', '') == '80%' and pb.locator('#pillWrong').inner_text().strip().startswith('1'),
        (pb.locator('#statSolved').inner_text(), pb.locator('#statRate').inner_text(), pb.locator('#pillWrong').inner_text()))
    shot(pb, 'r2703-b-home-5')

    # A 재접속 — 같은 누적값
    pa.reload(); pa.wait_for_timeout(800); enter(pa); pa.wait_for_timeout(300)
    stA2 = store(pa)
    chk('R27-03 A reload: same merged totals 5/5/4, wrong kept, ledger 2', str(stA2.get('mid_kor_total_solved')) == '5' and str(stA2.get('mid_kor_total_attempts')) == '5' and str(stA2.get('mid_kor_total_correct')) == '4' and stA2.get('mid_kor_wrong_list') == [wrong_id] and len(stA2.get('mid_kor_exam_graded') or {}) == 2,
        (stA2.get('mid_kor_total_solved'), stA2.get('mid_kor_total_attempts'), stA2.get('mid_kor_total_correct'), stA2.get('mid_kor_wrong_list')))
    chk('R27-03 A home: 5/1050 · 80% · wrong 1', pa.locator('#statSolved').inner_text().replace('\n', '') == '5/1050' and pa.locator('#statRate').inner_text().replace('\n', '') == '80%' and pa.locator('#pillWrong').inner_text().strip().startswith('1'),
        (pa.locator('#statSolved').inner_text(), pa.locator('#statRate').inner_text(), pa.locator('#pillWrong').inner_text()))
    shot(pa, 'r2703-a-home-5')
    # 오답노트에서 첫 시험의 오답이 실제로 열린다
    tap(pa, '[data-act="wrong"]'); pa.wait_for_timeout(350)
    chk('R27-03 wrong-note opens the lost-then-kept first-exam wrong item', visible(pa, '#quiz') and pa.locator('#qpos').inner_text().replace(' ', '') == '1/1' and pa.locator('#areaLabel').inner_text().strip() == '오답 노트',
        (pa.locator('#qpos').inner_text() if visible(pa, '#quiz') else 'no quiz', pa.locator('#areaLabel').inner_text() if visible(pa, '#quiz') else ''))
    shot(pa, 'r2703-wrong-note')
    chk('R27-03 no errors A', not pa._errs and not pa._cons, (pa._errs[:2], pa._cons[:2]))
    chk('R27-03 no errors B', not pb._errs and not pb._cons, (pb._errs[:2], pb._cons[:2]))
    ctx1.close()

    # 두 번째 실험: 중간 새로고침한 대조군에서도 같은 값
    ctx2 = fresh_ctx(b)
    pa2 = attach(ctx2.new_page()); pa2.goto(URL); pa2.wait_for_timeout(600); enter(pa2); km2 = keys_map(pa2)
    start_exam(pa2, 0, '6월')
    d = store(pa2)['mid_kor_exam']; ids = d['ids']
    answer_correct(pa2, km2, ids[0]); tap(pa2, '#exNext'); answer_correct(pa2, km2, ids[1]); tap(pa2, '#exNext'); answer_wrong(pa2, km2, ids[2]); tap(pa2, '#exNext'); answer_correct(pa2, km2, ids[3]); pa2.wait_for_timeout(250)
    submit_omr(pa2)
    tap(pa2, '#homeBtn'); pa2.wait_for_timeout(300)
    pa2.reload(); pa2.wait_for_timeout(800); enter(pa2); pa2.wait_for_timeout(300)
    tap(pa2, '#ctaStart'); tap(pa2, '[data-eg="3"]'); tap(pa2, '[data-er="11월"]'); tap(pa2, '#exStartBtn'); pa2.wait_for_timeout(300)
    d2 = store(pa2)['mid_kor_exam']; ids2 = d2['ids']
    j = [k for k, qid in enumerate(ids2) if qid not in set(ids)][0]
    tap(pa2, '#exOmr'); pa2.wait_for_timeout(150); tap(pa2, '[data-oi="%d"]' % j); pa2.wait_for_timeout(250)
    answer_correct(pa2, km2, ids2[j]); pa2.wait_for_timeout(200); submit_omr(pa2)
    tap(pa2, '#homeBtn'); pa2.wait_for_timeout(350)
    stc = store(pa2)
    chk('R27-03 control with mid-reload: same merged totals 5/5/4 & wrong kept', str(stc.get('mid_kor_total_solved')) == '5' and str(stc.get('mid_kor_total_attempts')) == '5' and str(stc.get('mid_kor_total_correct')) == '4' and stc.get('mid_kor_wrong_list') == [ids[2]] and len(stc.get('mid_kor_exam_graded') or {}) == 2,
        (stc.get('mid_kor_total_solved'), stc.get('mid_kor_total_attempts'), stc.get('mid_kor_total_correct'), stc.get('mid_kor_wrong_list')))
    chk('R27-03 control no errors', not pa2._errs and not pa2._cons, (pa2._errs[:2], pa2._cons[:2]))
    ctx2.close()

    # 세 번째: 제출 순서를 바꿔 B(이어풀기 탭)가 먼저 4답 후 제출 → A(새로고침 없음)가 다음 시험 제출
    ctx3 = fresh_ctx(b)
    pa3 = attach(ctx3.new_page()); pa3.goto(URL); pa3.wait_for_timeout(600); enter(pa3); km3 = keys_map(pa3)
    start_exam(pa3, 0, '6월')
    d = store(pa3)['mid_kor_exam']; ids = d['ids']
    pb3 = new_page(ctx3); pb3.goto(URL); pb3.wait_for_timeout(600); enter(pb3)
    tap(pb3, '#ctaStart'); pb3.wait_for_timeout(180); tap(pb3, '#exResumeGo'); pb3.wait_for_timeout(300)
    answer_correct(pb3, km3, ids[0]); tap(pb3, '#exNext')
    answer_correct(pb3, km3, ids[1]); tap(pb3, '#exNext')
    answer_wrong(pb3, km3, ids[2]); tap(pb3, '#exNext')
    answer_correct(pb3, km3, ids[3]); pb3.wait_for_timeout(250)
    submit_omr(pb3)
    chk('R27-03 swap setup: B submits first 3/45', pb3.locator('#scoreNum').inner_text().strip() == '3')
    pa3.wait_for_timeout(700)
    chk('R27-03 swap: A sees confirmed 3/45 from B', visible(pa3, '#result') and pa3.locator('#scoreNum').inner_text().strip() == '3', (pa3.locator('#scoreNum').inner_text() if visible(pa3, '#result') else 'no result'))
    tap(pa3, '#homeBtn'); pa3.wait_for_timeout(450)
    chk('R27-03 swap: A home (no reload) shows 4/1050 · 75%', pa3.locator('#statSolved').inner_text().replace('\n', '') == '4/1050' and pa3.locator('#statRate').inner_text().replace('\n', '') == '75%', (pa3.locator('#statSolved').inner_text(), pa3.locator('#statRate').inner_text()))
    tap(pa3, '#ctaStart'); pa3.wait_for_timeout(200)
    tap(pa3, '[data-eg="3"]'); tap(pa3, '[data-er="11월"]'); tap(pa3, '#exStartBtn'); pa3.wait_for_timeout(300)
    d2 = store(pa3)['mid_kor_exam']; ids2 = d2['ids']
    j = [k for k, qid in enumerate(ids2) if qid not in set(ids)][0]
    tap(pa3, '#exOmr'); pa3.wait_for_timeout(150); tap(pa3, '[data-oi="%d"]' % j); pa3.wait_for_timeout(250)
    answer_correct(pa3, km3, ids2[j]); pa3.wait_for_timeout(200); submit_omr(pa3)
    tap(pa3, '#homeBtn'); pa3.wait_for_timeout(450)
    std = store(pa3)
    chk('R27-03 swap order: same merged totals 5/5/4, wrong kept, ledger 2', str(std.get('mid_kor_total_solved')) == '5' and str(std.get('mid_kor_total_attempts')) == '5' and str(std.get('mid_kor_total_correct')) == '4' and std.get('mid_kor_wrong_list') == [ids[2]] and len(std.get('mid_kor_exam_graded') or {}) == 2,
        (std.get('mid_kor_total_solved'), std.get('mid_kor_total_attempts'), std.get('mid_kor_total_correct'), std.get('mid_kor_wrong_list'), len(std.get('mid_kor_exam_graded') or {})))
    pb3.reload(); pb3.wait_for_timeout(800); enter(pb3); pb3.wait_for_timeout(300)
    chk('R27-03 swap order: B reload sees 5/1050 · 80% · wrong 1', pb3.locator('#statSolved').inner_text().replace('\n', '') == '5/1050' and pb3.locator('#statRate').inner_text().replace('\n', '') == '80%' and pb3.locator('#pillWrong').inner_text().strip().startswith('1'),
        (pb3.locator('#statSolved').inner_text(), pb3.locator('#statRate').inner_text()))
    chk('R27-03 swap no errors', not pa3._errs and not pa3._cons and not pb3._errs and not pb3._cons, (pa3._errs[:2], pb3._errs[:2]))
    ctx3.close()


# ================================================================ R27-04
def group_r2704(b, ctx, pg):
    CUR['group'] = 'R27-04'
    # (1) 일반 제출 → 늦은 탭 B가 확정 결과(점수·해설) 표시, 후입력 거부, 1회 반영
    ctx1 = fresh_ctx(b)
    pa = attach(ctx1.new_page()); pa.goto(URL); pa.wait_for_timeout(600); enter(pa); km = keys_map(pa)
    start_exam(pa, 0, '6월')
    d = store(pa)['mid_kor_exam']; ids = d['ids']; exid = d['examId']
    answer_correct(pa, km, ids[0]); tap(pa, '#exNext'); answer_correct(pa, km, ids[1]); tap(pa, '#exNext'); answer_correct(pa, km, ids[2]); tap(pa, '#exNext'); answer_correct(pa, km, ids[3]); pa.wait_for_timeout(250)
    pb = new_page(ctx1); pb.goto(URL); pb.wait_for_timeout(600); enter(pb)
    tap(pb, '#ctaStart'); pb.wait_for_timeout(180); tap(pb, '#exResumeGo'); pb.wait_for_timeout(300)
    chk('R27-04 setup: B on Q5 of same exam', pb.locator('#exPos').inner_text().replace(' ', '') == '5/45')
    submit_omr(pa)
    chk('A submitted 4/45', pa.locator('#scoreNum').inner_text().strip() == '4')
    pb.wait_for_timeout(900)
    chk('R27-04(1) B shows confirmed result 4/45 (not stuck on locked exam)', visible(pb, '#result') and pb.locator('#scoreNum').inner_text().strip() == '4' and pb.locator('#scoreTotal').inner_text().replace(' ', '') == '/45',
        (pb.locator('#scoreNum').inner_text() if visible(pb, '#result') else 'no result', pb.locator('#scoreMsg').inner_text()[:60] if visible(pb, '#result') else ''))
    chk('R27-04(1) B result note says other tab submitted first', '먼저 제출' in pb.locator('#scoreMsg').inner_text(), pb.locator('#scoreMsg').inner_text()[:80])
    shot(pb, 'r2704-b-confirmed-result')
    tap(pb, '#reviewBtn'); pb.wait_for_timeout(300)
    chk('R27-04(1) B review shows same score & explanation', visible(pb, '#exam') and pb.locator('#exVerdict').inner_text().strip() != '' and pb.locator('#exWhy').inner_text().strip() != '' and pb.locator('#exTimer').inner_text().strip() == '4/45',
        (pb.locator('#exVerdict').inner_text()[:50], pb.locator('#exTimer').inner_text()))
    dis = pb.evaluate("Array.from(document.querySelectorAll('#exChoices .choice')).filter(b=>!b.disabled).length")
    chk('R27-04(1) B review choices all disabled (late input rejected)', dis == 0, dis)
    pb.evaluate("() => { var b = document.querySelector('#exChoices .choice'); if(b) b.click(); }")
    pb.wait_for_timeout(250)
    st = store(pb)
    chk('R27-04(1) B did not re-grade/duplicate: ledger 1, attempts 4, last 4', isinstance(st.get('mid_kor_exam_graded'), dict) and len(st['mid_kor_exam_graded']) == 1 and str(st.get('mid_kor_total_attempts')) == '4' and (st.get('mid_kor_exam_last') or {}).get('correct') == 4 and st.get('mid_kor_exam') is None,
        (len(st.get('mid_kor_exam_graded') or {}), st.get('mid_kor_total_attempts'), (st.get('mid_kor_exam_last') or {}).get('correct')))
    shot(pb, 'r2704-b-review')
    chk('R27-04(1) no errors', not pa._errs and not pa._cons and not pb._errs and not pb._cons, (pa._errs[:2], pb._errs[:2], pa._cons[:2], pb._cons[:2]))
    ctx1.close()

    # (2) 결정적 경합 재현: 장부가 결과보다 먼저 기록된 순간 → 대기 후 결과 저장(같은 탭 조회 타이머) → 확정 결과 열림
    ctx2 = fresh_ctx(b)
    pa2 = attach(ctx2.new_page()); pa2.goto(URL); pa2.wait_for_timeout(600); enter(pa2); km2 = keys_map(pa2)
    start_exam(pa2, 0, '6월')
    d2 = store(pa2)['mid_kor_exam']; ids2 = d2['ids']; exid2 = d2['examId']
    answer_correct(pa2, km2, ids2[0]); tap(pa2, '#exNext'); answer_correct(pa2, km2, ids2[1]); pa2.wait_for_timeout(250)
    pb2 = new_page(ctx2); pb2.goto(URL); pb2.wait_for_timeout(600); enter(pb2)
    tap(pb2, '#ctaStart'); pb2.wait_for_timeout(180); tap(pb2, '#exResumeGo'); pb2.wait_for_timeout(300)
    chk('R27-04(2) B on Q3', pb2.locator('#exPos').inner_text().replace(' ', '') == '3/45')
    # A가 장부만 먼저 기록(제출의 첫 단계) → B는 결과가 아직 없음
    pa2.evaluate("""(k) => { const g = JSON.parse(localStorage.getItem('mid_kor_exam_graded') || '{}'); g[k] = Date.now(); localStorage.setItem('mid_kor_exam_graded', JSON.stringify(g)); }""", exid2)
    pb2.wait_for_timeout(350)
    chk('R27-04(2) race: B locks input immediately on ledger event', pb2.evaluate("document.getElementById('exChoices').classList.contains('locked')"))
    chk('R27-04(2) race: B shows loading banner, not terminal stuck banner', visible(pb2, '#exBanner') and ('불러오' in pb2.locator('#exBannerTitle').inner_text()), pb2.locator('#exBannerTitle').inner_text() if visible(pb2, '#exBanner') else 'no banner')
    shot(pb2, 'r2704-race-waiting')
    # B에서 늦은 입력 시도 → 거부되어야 함
    pb2.evaluate("() => { var b = document.querySelector('#exChoices .choice'); if(b) b.click(); }")
    pb2.wait_for_timeout(200)
    chk('R27-04(2) race: late pick rejected (saved exam still 2 answers)', sum(1 for a in store(pb2)['mid_kor_exam']['answers'] if a is not None) == 2, store(pb2)['mid_kor_exam']['answers'][:4])
    # 이제 결과 레코드가 저장됨 (B 자신의 페이지에서 써서 storage 이벤트는 B에 오지 않음 → 재조회 타이머가 찾아야 함)
    rec = {
        'key': exid2, 'ids': ids2, 'answers': store(pa2)['mid_kor_exam']['answers'], 'gi': d2['gi'], 'round': d2['round'], 'label': ['중1','중2','중3','고1'][d2['gi']] + ' · ' + d2['round'],
        'startedAt': d2['startedAt'], 'gradedAt': int(time.time() * 1000), 'auto': False, 'correct': 2, 'total': 45,
        'missed': [q for i, q in enumerate(ids2) if i >= 2 or store(pa2)['mid_kor_exam']['answers'][i] != km2[q]['a']],
        'byArea': {},
    }
    by = {}
    for i, qid in enumerate(ids2):
        a = rec['answers'][i]; ok = (a is not None and a == km2[qid]['a'])
        ar = km2[qid]['area']
        by.setdefault(ar, {'s': 0, 'c': 0}); by[ar]['s'] += 1
        if ok: by[ar]['c'] += 1
    rec['byArea'] = by
    pb2.evaluate("(r) => localStorage.setItem('mid_kor_exam_last', JSON.stringify(r))", rec)
    pb2.wait_for_timeout(900)
    chk('R27-04(2) race: re-query timer opens confirmed result 2/45', visible(pb2, '#result') and pb2.locator('#scoreNum').inner_text().strip() == '2' and '먼저 제출' in pb2.locator('#scoreMsg').inner_text(),
        (pb2.locator('#scoreNum').inner_text() if visible(pb2, '#result') else 'no result', pb2.locator('#scoreMsg').inner_text()[:70] if visible(pb2, '#result') else ''))
    shot(pb2, 'r2704-race-result')
    # 해설까지 같은 점수로 열림
    tap(pb2, '#reviewBtn'); pb2.wait_for_timeout(250)
    chk('R27-04(2) race: review shows 2/45 and explanation', pb2.locator('#exTimer').inner_text().strip() == '2/45' and pb2.locator('#exVerdict').inner_text().strip() != '' and pb2.locator('#exWhy').inner_text().strip() != '', pb2.locator('#exTimer').inner_text())
    # 결과 대기 중 새 모의고사 시작 등 방해 없음 확인: 홈 복귀 정상
    tap(pb2, '#exQuit'); pb2.wait_for_timeout(150); tap(pb2, '#homeBtn'); pb2.wait_for_timeout(350)
    chk('R27-04(2) B returns home cleanly after race', visible(pb2, '#home'))
    chk('R27-04(2) B did not write stats/ledger on display (attempts empty/0)', str(store(pb2).get('mid_kor_total_attempts') or '0') == '0', store(pb2).get('mid_kor_total_attempts'))
    chk('R27-04(2) no errors', not pa2._errs and not pa2._cons and not pb2._errs and not pb2._cons, (pa2._errs[:2], pb2._errs[:2]))
    ctx2.close()

    # (3) 장부 기록 후 결과 저장이 storage 이벤트로 도착하는 경로 (A가 결과 저장)
    ctx3 = fresh_ctx(b)
    pa3 = attach(ctx3.new_page()); pa3.goto(URL); pa3.wait_for_timeout(600); enter(pa3); km3 = keys_map(pa3)
    start_exam(pa3, 0, '6월')
    d3 = store(pa3)['mid_kor_exam']; ids3 = d3['ids']; exid3 = d3['examId']
    answer_correct(pa3, km3, ids3[0]); pa3.wait_for_timeout(200)
    pb3 = new_page(ctx3); pb3.goto(URL); pb3.wait_for_timeout(600); enter(pb3)
    tap(pb3, '#ctaStart'); pb3.wait_for_timeout(180); tap(pb3, '#exResumeGo'); pb3.wait_for_timeout(300)
    chk('R27-04(3) B on Q2', pb3.locator('#exPos').inner_text().replace(' ', '') == '2/45')
    # A: 장부만 먼저 기록
    pa3.evaluate("""(k) => { const g = JSON.parse(localStorage.getItem('mid_kor_exam_graded') || '{}'); g[k] = Date.now(); localStorage.setItem('mid_kor_exam_graded', JSON.stringify(g)); }""", exid3)
    pb3.wait_for_timeout(320)
    chk('R27-04(3) B waiting state', visible(pb3, '#exBanner') and '불러오' in pb3.locator('#exBannerTitle').inner_text(), pb3.locator('#exBannerTitle').inner_text() if visible(pb3, '#exBanner') else '')
    # A: 결과 레코드 저장 (storage 이벤트가 B로 감)
    answers = store(pa3)['mid_kor_exam']['answers']
    [mis, by] = [[], {}]
    for i, qid in enumerate(ids3):
        a = answers[i]; ok = (a is not None and a == km3[qid]['a'])
        if not ok: mis.append(qid)
        ar = km3[qid]['area']; by.setdefault(ar, {'s': 0, 'c': 0}); by[ar]['s'] += 1
        if ok: by[ar]['c'] += 1
    rec3 = {'key': exid3, 'ids': ids3, 'answers': answers, 'gi': d3['gi'], 'round': d3['round'], 'label': ['중1','중2','중3','고1'][d3['gi']] + ' · ' + d3['round'], 'startedAt': d3['startedAt'], 'gradedAt': int(time.time() * 1000), 'auto': False, 'correct': 1, 'total': 45, 'missed': mis, 'byArea': by}
    pa3.evaluate("(r) => { localStorage.setItem('mid_kor_exam_last', JSON.stringify(r)); localStorage.removeItem('mid_kor_exam'); }", rec3)
    pb3.wait_for_timeout(600)
    chk('R27-04(3) B opens confirmed result 1/45 on result storage event', visible(pb3, '#result') and pb3.locator('#scoreNum').inner_text().strip() == '1' and '먼저 제출' in pb3.locator('#scoreMsg').inner_text(),
        (pb3.locator('#scoreNum').inner_text() if visible(pb3, '#result') else 'no result', pb3.locator('#scoreMsg').inner_text()[:70] if visible(pb3, '#result') else ''))
    shot(pb3, 'r2704-event-result')
    chk('R27-04(3) no errors', not pa3._errs and not pa3._cons and not pb3._errs and not pb3._cons, (pa3._errs[:2], pb3._errs[:2]))
    ctx3.close()


# ================================================================ MK-05
def _open_grammar_unit(pg, label):
    if visible(pg, '#home'):
        tap(pg, '[data-act="area"][data-arg="grammar"]'); pg.wait_for_timeout(250)
    if visible(pg, '#unitSheet'):
        pv = pg.locator('#pickBody [data-pv="all"]')
        if pv.count() > 0:
            pv.first.click(); pg.wait_for_timeout(160)
    gi = pg.evaluate("(lb) => AREAS.find(a=>a.id==='grammar').groups.findIndex(g => g.unitLabel === lb)", label)
    return gi


def group_mk05(b, ctx, pg):
    CUR['group'] = 'MK-05'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg); km = keys_map(pg)
    # g09: 문법·어법 → 전체 단원 → 문장 성분 4번
    gi = _open_grammar_unit(pg, '문장 성분')
    chk('MK-05 setup: grammar picker all view', visible(pg, '#unitSheet') and gi >= 0, gi)
    tap(pg, '#pickBody [data-gi="%d"]' % gi); pg.wait_for_timeout(350)
    qids = pg.evaluate("(gi) => AREAS.find(a=>a.id==='grammar').groups[gi].questions.map(q=>q.id)", gi)
    chk('MK-05 setup: 문장 성분 unit includes g09 at 4th', 'g09' in qids and qids.index('g09') == 3, (len(qids), qids[:5]))
    target = qids.index('g09')
    for k in range(target):
        pg.locator('#choices .choice').nth(0).click(); pg.wait_for_timeout(90)
        tap(pg, '#nextBtn', 110)
    chk('MK-05 at g09 (4번)', pg.locator('#qpos').inner_text().replace(' ', '') == '4/%d' % len(qids) and '관형어를 찾으시오' in pg.locator('#qText').inner_text(), (pg.locator('#qpos').inner_text(), pg.locator('#qText').inner_text()[:50]))
    q09 = pg.evaluate("document.getElementById('qText').innerHTML")
    chk('MK-05 g09 question text has NO underline/answer emphasis before choosing', ('ul' not in q09) and ('빨간' in q09) and pg.evaluate("document.querySelector('#qText .ul') === null"), q09[:120])
    shot(pg, 'mk05-g09-question')
    # 채점 후 해설에서만 밑줄 표시
    pg.locator('#choices .choice').nth(1).click(); pg.wait_for_timeout(200)   # 정답 ② '빨간'
    chk('MK-05 g09 feedback verdict shown', visible(pg, '#feedback') and '정답입니다' in pg.locator('#verdict').inner_text(), pg.locator('#verdict').inner_text()[:40])
    why_html = pg.evaluate("document.getElementById('fbWhy').innerHTML")
    chk('MK-05 g09 explanation shows answer emphasis (.ul 빨간)', pg.evaluate("(() => { var u=document.querySelector('#fbWhy .ul'); return !!u && u.textContent.trim()==='빨간'; })()"), why_html[:140])
    shot(pg, 'mk05-g09-explanation')
    # 홈으로 → 문장 성분 한 걸음 더 → g30 (3번)
    if visible(pg, '#nextBtn'):
        tap(pg, '#nextBtn'); pg.wait_for_timeout(150)  # 다음 문제로
    # 뒤로가기로 홈 복귀
    pg.go_back(); pg.wait_for_timeout(450)
    if not visible(pg, '#home'):
        # 결과 화면 등이면 홈 버튼으로
        if visible(pg, '#homeBtn'):
            tap(pg, '#homeBtn'); pg.wait_for_timeout(400)
    chk('MK-05 back home', visible(pg, '#home'))
    gi2 = _open_grammar_unit(pg, '문장 성분 한 걸음 더')
    chk('MK-05 setup: 문장 성분 한 걸음 더 unit found', gi2 >= 0, gi2)
    tap(pg, '#pickBody [data-gi="%d"]' % gi2); pg.wait_for_timeout(350)
    qids2 = pg.evaluate("(gi) => AREAS.find(a=>a.id==='grammar').groups[gi].questions.map(q=>q.id)", gi2)
    chk('MK-05 setup: 한 걸음 더 unit includes g30 at 3rd', 'g30' in qids2 and qids2.index('g30') == 2, (len(qids2), qids2[:5]))
    target2 = qids2.index('g30')
    for k in range(target2):
        pg.locator('#choices .choice').nth(0).click(); pg.wait_for_timeout(90)
        tap(pg, '#nextBtn', 110)
    chk('MK-05 at g30 (3번)', pg.locator('#qpos').inner_text().replace(' ', '') == '3/%d' % len(qids2) and '주어를 찾으시오' in pg.locator('#qText').inner_text(), (pg.locator('#qpos').inner_text(), pg.locator('#qText').inner_text()[:50]))
    q30 = pg.evaluate("document.getElementById('qText').innerHTML")
    chk('MK-05 g30 question text has NO underline/answer emphasis before choosing', ('ul' not in q30) and ('날씨가' in q30) and pg.evaluate("document.querySelector('#qText .ul') === null"), q30[:120])
    shot(pg, 'mk05-g30-question')
    pg.locator('#choices .choice').nth(0).click(); pg.wait_for_timeout(200)   # 정답 ① '날씨가'
    why2 = pg.evaluate("document.getElementById('fbWhy').innerHTML")
    chk('MK-05 g30 explanation shows answer emphasis (.ul 날씨가)', pg.evaluate("(() => { var u=document.querySelector('#fbWhy .ul'); return !!u && u.textContent.trim()==='날씨가'; })()"), why2[:140])
    shot(pg, 'mk05-g30-explanation')
    # 전수: 찾기형(문제에 '찾으시오' 포함) 문항의 선택 전 문제 본문에 .ul이 남아 있지 않다
    leak = pg.evaluate("""() => { const out=[]; for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) { if (/찾으시오/.test(q.q) && /class=\\\\?"ul/.test(q.q)) out.push(q.id); } return out; }""")
    chk('MK-05 all find-type questions in bank have no .ul in question text', leak == [], leak)
    g09why = pg.evaluate("(() => { for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) if (q.id==='g09') return q.why; })()")
    g30why = pg.evaluate("(() => { for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) if (q.id==='g30') return q.why; })()")
    chk('MK-05 bank why keeps .ul emphasis for post-grading explanation', 'class="ul">빨간' in g09why and 'class="ul">날씨가' in g30why, (g09why[:40], g30why[:40]))
    chk('MK-05 no errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ================================================================ MK-08
def group_mk08(b, ctx, pg):
    CUR['group'] = 'MK-08'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg)
    grades = ['m1', 'm2', 'm3', 'h1']
    lvs = ['all', '기본', '심화']

    def read_counts():
        hint = pg.locator('#gradeHint').inner_text()
        m = re.search(r'(\d+)문항', hint)
        hint_n = int(m.group(1)) if m else -1
        subs = []
        for sid in ['#subReading', '#subLiterature', '#subGrammar', '#subVocab']:
            t = pg.locator(sid).inner_text()
            mm = re.search(r'(\d+)문항', t)
            subs.append(int(mm.group(1)) if mm else -1)
        return hint, hint_n, subs

    bad = []
    for g in grades:
        tap(pg, '#gradeChips [data-g="%s"]' % g); pg.wait_for_timeout(150)
        for lv in lvs:
            tap(pg, '#lvSeg [data-lv="%s"]' % lv); pg.wait_for_timeout(180)
            hint, hn, subs = read_counts()
            ok = (hn == sum(subs))
            chk('MK-08 %s %s: hint %d == tiles %s = %d' % (g, lv, hn, '+'.join(str(x) for x in subs), sum(subs)), ok and hn > 0, hint[:60])
            if not ok:
                bad.append((g, lv, hn, subs))
    shot(pg, 'mk08-m1-hint')
    # 순서 반대: 난이도 먼저 바꾼 뒤 학년 변경
    tap(pg, '#lvSeg [data-lv="심화"]'); pg.wait_for_timeout(150)
    for g in ['m2', 'm3', 'h1', 'm1']:
        tap(pg, '#gradeChips [data-g="%s"]' % g); pg.wait_for_timeout(180)
        hint, hn, subs = read_counts()
        chk('MK-08 level-first then grade %s: hint %d == tiles %s' % (g, hn, '+'.join(str(x) for x in subs)), hn == sum(subs) and hn > 0, hint[:60])
    # 기준값 검산: 화면 합계가 실제 matchLevel && ownGrade 개수와 같다
    for g in grades:
        tap(pg, '#gradeChips [data-g="%s"]' % g); pg.wait_for_timeout(120)
        for lv in lvs:
            tap(pg, '#lvSeg [data-lv="%s"]' % lv); pg.wait_for_timeout(120)
            exp = pg.evaluate("""([g, lv]) => { let n=0; for (const a of AREAS) for (const gr of a.groups) for (const q of gr.questions) { if ((lv==='all'||q.level===lv) && q.grade===g) n++; } return n; }""", [g, lv])
            hint, hn, subs = read_counts()
            chk('MK-08 %s %s matches data count %d' % (g, lv, exp), hn == exp and sum(subs) == exp, (hn, subs, exp))
    # 픽커(단원 시트) 안에서 난이도를 바꿔도 홈 안내가 함께 갱신된다
    tap(pg, '#gradeChips [data-g="m1"]'); pg.wait_for_timeout(120)
    tap(pg, '[data-act="area"][data-arg="grammar"]'); pg.wait_for_timeout(250)
    tap(pg, '#pickBody [data-lv="기본"]'); pg.wait_for_timeout(200)
    hint_n = int(re.search(r'(\d+)문항', pg.locator('#gradeHint').inner_text()).group(1))
    subs_sum = sum(int(re.search(r'(\d+)문항', pg.locator(s).inner_text()).group(1)) for s in ['#subReading', '#subLiterature', '#subGrammar', '#subVocab'])
    chk('MK-08 picker level change also syncs home hint', hint_n == subs_sum and hint_n > 0, (hint_n, subs_sum))
    tap(pg, '#pickClose'); pg.wait_for_timeout(200)
    chk('MK-08 no errors', not pg._errs and not pg._cons, (pg._errs[:2], pg._cons[:2]))


# ================================================================ MK-10
def _walk_unit(pg, km, label, wrong_first=False):
    gi = _open_grammar_unit(pg, label)
    tap(pg, '#pickBody [data-gi="%d"]' % gi); pg.wait_for_timeout(350)
    qids = pg.evaluate("(gi) => AREAS.find(a=>a.id==='grammar').groups[gi].questions.map(q=>q.id)", gi)
    for idx, qid in enumerate(qids):
        if wrong_first and idx == 0:
            pg.locator('#choices .choice:nth-child(%d)' % (((km[qid]['a'] + 1) % km[qid]['len']) + 1)).click()
        else:
            pg.locator('#choices .choice:nth-child(%d)' % (km[qid]['a'] + 1)).click()
        pg.wait_for_timeout(110)
        tap(pg, '#nextBtn', 140)
    wait_result(pg)
    return qids


def _full_exam(pg, km, wrong_at=None, gi=0, rnd='6월'):
    start_exam(pg, gi, rnd)
    ids = store(pg)['mid_kor_exam']['ids']
    for j in range(45):
        q = km[ids[j]]
        idx = q['a'] if (wrong_at is None or j not in wrong_at) else (q['a'] + 1) % q['len']
        pg.evaluate("document.querySelector('#exChoices .choice:nth-child(%d)').click()" % (idx + 1))
        if j < 44:
            pg.evaluate("document.getElementById('exNext').click()")
    pg.wait_for_timeout(200)
    submit_omr(pg)
    return ids


def group_mk10(b, ctx, pg):
    CUR['group'] = 'MK-10'
    attach(pg)
    pg.goto(URL); pg.wait_for_timeout(600); enter(pg); km = keys_map(pg)

    # (1) 단원 품사 5/5 만점
    qids = _walk_unit(pg, km, '품사', wrong_first=False)
    chk('MK-10 unit 품사 has 5 questions and result 5/5', len(qids) == 5 and visible(pg, '#result') and pg.locator('#scoreNum').inner_text().strip() == '5' and pg.locator('#scoreTotal').inner_text().replace(' ', '') == '/5',
        (len(qids), pg.locator('#scoreNum').inner_text() if visible(pg, '#result') else 'no result'))
    msg_full = pg.locator('#scoreMsg').inner_text()
    chk('MK-10 5/5 perfect message (no 거의 다 맞혔습니다/틀린 문항의 해설만)', '만점' in msg_full and ('거의 다 맞혔' not in msg_full) and ('틀린 문항의 해설만' not in msg_full), msg_full)
    chk('MK-10 5/5 wrong button hidden & miss list hidden', (not visible(pg, '#wrongBtn')) and (not visible(pg, '#missWrap')))
    shot(pg, 'mk10-unit-perfect')
    tap(pg, '#homeBtn'); pg.wait_for_timeout(350)

    # (2) 같은 단원 4/5 (한 문항 오답) → 안내가 만점과 다르다
    qids2 = _walk_unit(pg, km, '품사', wrong_first=True)
    chk('MK-10 unit 품사 4/5', visible(pg, '#result') and pg.locator('#scoreNum').inner_text().strip() == '4', pg.locator('#scoreNum').inner_text() if visible(pg, '#result') else 'no result')
    msg_one = pg.locator('#scoreMsg').inner_text()
    chk('MK-10 4/5 message differs from perfect and has no 만점', ('만점' not in msg_one) and msg_one != msg_full, msg_one)
    chk('MK-10 4/5 wrong button visible', visible(pg, '#wrongBtn'))
    shot(pg, 'mk10-unit-one-wrong')
    tap(pg, '#homeBtn'); pg.wait_for_timeout(350)

    # (3) 고1 11월 45/45 만점
    ctx2 = fresh_ctx(b)
    pa = attach(ctx2.new_page()); pa.goto(URL); pa.wait_for_timeout(600); enter(pa); km2 = keys_map(pa)
    _full_exam(pa, km2, wrong_at=None, gi=3, rnd='11월')
    chk('MK-10 exam 45/45 result', visible(pa, '#result') and pa.locator('#scoreNum').inner_text().strip() == '45' and pa.locator('#scoreTotal').inner_text().replace(' ', '') == '/45', pa.locator('#scoreNum').inner_text() if visible(pa, '#result') else 'no result')
    emsg_full = pa.locator('#scoreMsg').inner_text()
    chk('MK-10 45/45 perfect message (만점, no 틀린 문항의 해설만)', ('만점' in emsg_full) and ('틀린 문항의 해설만' not in emsg_full) and ('거의 다 맞혔' not in emsg_full), emsg_full)
    chk('MK-10 45/45 wrong button hidden & miss hidden', (not visible(pa, '#wrongBtn')) and (not visible(pa, '#missWrap')))
    shot(pa, 'mk10-exam-perfect')
    tap(pa, '#homeBtn'); pa.wait_for_timeout(350)

    # (4) 44/45 (한 문항 오답) → 안내가 만점과 다르다
    _full_exam(pa, km2, wrong_at={17}, gi=3, rnd='11월')
    chk('MK-10 exam 44/45', visible(pa, '#result') and pa.locator('#scoreNum').inner_text().strip() == '44', pa.locator('#scoreNum').inner_text() if visible(pa, '#result') else 'no result')
    emsg_one = pa.locator('#scoreMsg').inner_text()
    chk('MK-10 44/45 message differs from perfect (실전 감각..., no 만점)', ('만점' not in emsg_one) and emsg_one != emsg_full and ('틀린 문항의 해설만' in emsg_one), emsg_one)
    chk('MK-10 44/45 wrong button visible', visible(pa, '#wrongBtn'))
    shot(pa, 'mk10-exam-one-wrong')
    chk('MK-10 no errors', not pg._errs and not pg._cons and not pa._errs and not pa._cons, (pg._errs[:2], pa._errs[:2]))
    ctx2.close()


GROUPS = [('r2701', group_r2701), ('r2702', group_r2702), ('r2703', group_r2703), ('r2704', group_r2704),
          ('mk05', group_mk05), ('mk08', group_mk08), ('mk10', group_mk10)]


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
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v33r27.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)


if __name__ == '__main__':
    main()
