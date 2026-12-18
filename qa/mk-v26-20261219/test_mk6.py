#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v26 — 이슈 #6 MK-01~04 재현/검증 + 회귀 + 오프라인.
로컬 서버: /workspace/work 를 루트로 /happystudy/middle-korean/ 서비스 (서비스워커 범위 일치).
"""
import json, os, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_SINGLE

ROOT = Path('/workspace/work/happystudy/qa/mk-v26-20261219')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8891/happystudy/middle-korean/')
LETTERS = '①②③④⑤'
RESULTS = []
CUR = {'group': ''}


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
    pg.wait_for_timeout(250)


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
    chk('stats applied once: solved 45, correct 1', str(st.get('mid_kor_total_solved')) == '45' and str(st.get('mid_kor_total_correct')) == '1', (st.get('mid_kor_total_solved'), st.get('mid_kor_total_correct')))
    chk('stats.exam = 45 / 1', (st.get('mid_kor_stats', {}).get('exam') or {}).get('s') == 45 and (st.get('mid_kor_stats', {}).get('exam') or {}).get('c') == 1, st.get('mid_kor_stats', {}).get('exam'))
    chk('wrong list filled for unanswered (44)', len(st.get('mid_kor_wrong_list') or []) == 44, len(st.get('mid_kor_wrong_list') or []))
    chk('home notice visible with score', visible(pg, '#examNotice') and '1/45' in pg.locator('#examNoticeText').inner_text(), pg.locator('#examNoticeText').inner_text() if visible(pg, '#examNoticeText') else '')
    shot(pg, 'mk03-home-notice')
    before_second = json.dumps({k: st.get(k) for k in ('mid_kor_total_solved', 'mid_kor_total_correct', 'mid_kor_stats', 'mid_kor_wrong_list', 'mid_kor_exam_graded')}, sort_keys=True)
    pg.reload(); pg.wait_for_timeout(900); enter(pg); pg.wait_for_timeout(400)
    st2 = store(pg)
    after_second = json.dumps({k: st2.get(k) for k in ('mid_kor_total_solved', 'mid_kor_total_correct', 'mid_kor_stats', 'mid_kor_wrong_list', 'mid_kor_exam_graded')}, sort_keys=True)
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
    chk('focus/visibility return auto-grades expired exam once', st3.get('mid_kor_exam') is None and st3.get('mid_kor_exam_last', {}).get('key') != last.get('key') and st3.get('mid_kor_exam_last', {}).get('correct') == 1 and str(st3.get('mid_kor_total_solved')) == '90' and str(st3.get('mid_kor_total_correct')) == '2',
        (st3.get('mid_kor_total_solved'), st3.get('mid_kor_total_correct'), st3.get('mid_kor_exam_last', {}).get('correct')))
    shot(pg, 'mk03-focus-home-notice')
    pg.evaluate("window.dispatchEvent(new Event('focus'))"); pg.wait_for_timeout(500)
    st4 = store(pg)
    chk('repeated focus does NOT double count', str(st4.get('mid_kor_total_solved')) == '90' and str(st4.get('mid_kor_total_correct')) == '2', (st4.get('mid_kor_total_solved'), st4.get('mid_kor_total_correct')))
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
    chk('cache is middle-korean-v26 (old v25 removed)', 'middle-korean-v26' in keys and not any(k == 'middle-korean-v25' for k in keys), keys)
    cached = pg.evaluate("caches.open('middle-korean-v26').then(c=>c.keys()).then(ks=>ks.map(k=>k.url))")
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


GROUPS = [('mk01', group_mk01), ('mk02', group_mk02), ('mk03', group_mk03), ('mk04', group_mk04), ('regress', group_regress), ('offline', group_offline)]


def main():
    want = sys.argv[1:] or [g[0] for g in GROUPS]
    global RESULTS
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
    out = ROOT / ('results-%s-v26.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)


if __name__ == '__main__':
    main()
