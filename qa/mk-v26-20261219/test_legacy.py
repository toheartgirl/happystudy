#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v25 형식(optv 없음) 저장 시험을 v26이 새 보기 순서로 옮겨 채점하는지 확인."""
import json, sys, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch

URL = 'http://127.0.0.1:8891/happystudy/middle-korean/'
MIG = json.load(open('/workspace/work/qa-mk6/mk01-migration.json'))
NEWPOS = MIG['newpos']; LEGACY = MIG['legacy']
RES = []


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:200] if str(extra) else ''), flush=True)


with sync_playwright() as p:
    for attempt in range(6):
        try:
            b, ctx, pg = launch(p)
            pg.goto(URL); pg.wait_for_timeout(700)
            if pg.evaluate("document.body.classList.contains('ts-on')"):
                pg.locator('#tsStart').click(); pg.wait_for_timeout(150)
            ids = pg.evaluate("""() => { const out=[]; for(const ar of AREAS) for(const g of ar.groups) for(const q of g.questions){ out.push(q.id); if(out.length>=45) return out; } return out; }""")
            answers = []
            swap_q = None
            for qid in ids:
                pnew = NEWPOS[qid]
                olda = LEGACY.get(qid, pnew)
                if swap_q is None and olda != pnew:
                    swap_q = qid
                    answers.append(olda)   # old wrong option at olda -> should map to pnew? wait: olda was old correct; swap: old correct moves to pnew; old option at pnew moves to olda. answering olda (old correct) -> new pnew (correct)
                elif qid == swap_q:
                    answers.append(olda)
                else:
                    answers.append(olda)   # all old correct -> all should map to new correct
            # 두 번째 바뀐 문항은 일부러 old pnew(예전 오답)를 고른다 → 새 olda (오답)로 옮겨져야 함
            wrong_q = None
            for i, qid in enumerate(ids):
                pnew = NEWPOS[qid]; olda = LEGACY.get(qid, pnew)
                if i > 0 and olda != pnew:
                    wrong_q = qid
                    answers[i] = pnew   # old option at pnew -> new olda (wrong)
                    break
            saved = {'ids': ids, 'answers': answers, 'gi': 0, 'round': '6월', 'startedAt': int(time.time() * 1000)}
            pg.evaluate("(d)=>localStorage.setItem('mid_kor_exam', JSON.stringify(d))", saved)
            pg.reload(); pg.wait_for_timeout(700)
            if pg.evaluate("document.body.classList.contains('ts-on')"):
                pg.locator('#tsStart').click(); pg.wait_for_timeout(150)
            chk('home CTA shows 이어서 풀기 for legacy save', '이어' in pg.locator('#ctaTT').inner_text(), pg.locator('#ctaTT').inner_text())
            pg.locator('#ctaStart').click(); pg.wait_for_timeout(150)
            chk('resume panel visible for legacy save', pg.locator('#exResumeGo').is_visible(), pg.locator('#exResumeMeta').inner_text())
            pg.locator('#exResumeGo').click(); pg.wait_for_timeout(250)
            d2 = pg.evaluate("JSON.parse(localStorage.getItem('mid_kor_exam'))")
            expect = [NEWPOS[qid] for qid in ids]
            wi = ids.index(wrong_q)
            remapped = [d2['answers'][i] == (LEGACY[wrong_q] if i == wi else expect[i]) for i in range(45)]
            chk('legacy answers remapped to new option positions (44 new correct + 1 old-wrong)', d2.get('v') == 26 and all(remapped), (d2.get('v'), d2['answers'][:3], expect[:3], wi))
            chk('legacy save upgraded to v26 with timestamps', d2.get('v') == 26 and isinstance(d2.get('ts'), list) and all(isinstance(t, int) and t > 0 for t in d2['ts']), d2.get('ts', [])[:3])
            # 제출 → 44점 (첫 문항 old correct -> new correct, 두번째 문항 old pnew(오답) -> new olda(오답), 나머지 43 정답)
            pg.locator('#exOmr').click(); pg.wait_for_timeout(100)
            pg.locator('[data-oi="44"]').click(); pg.wait_for_timeout(100)
            pg.locator('#exNext').click(); pg.wait_for_timeout(120)
            for _ in range(2):
                if pg.locator('#omrSubmit').is_visible():
                    pg.locator('#omrSubmit').click(); pg.wait_for_timeout(120)
                else:
                    break
            pg.wait_for_timeout(250)
            score = pg.locator('#scoreNum').inner_text().strip()
            chk('legacy saved exam graded on same meaning (44/45)', score == '44', score)
            b.close()
            break
        except Exception as e:
            print('attempt', attempt, 'crashed', str(e)[:120], flush=True)
            try:
                b.close()
            except Exception:
                pass
            time.sleep(2)

open('/workspace/work/happystudy/qa/mk-v26-20261219/results-legacy-v26.json', 'w', encoding='utf-8').write(json.dumps(RES, ensure_ascii=False, indent=1))
print('TOTAL %d/%d' % (sum(1 for r in RES if r['ok']), len(RES)))
