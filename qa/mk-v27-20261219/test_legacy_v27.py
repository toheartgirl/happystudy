#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v25·v26 저장 시험 호환 — v27의 examId 발급·기존 지문 키·보기 순서 매핑 확인."""
import json, os, sys, time, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch

ROOT = Path('/workspace/work/happystudy/qa/mk-v27-20261219')
URL = 'http://127.0.0.1:8891/happystudy/middle-korean/'
MIG = json.load(open('/workspace/work/happystudy/qa/mk-v26-20261219/mk01-migration.json'))
NEWPOS = MIG['newpos']; LEGACY = MIG['legacy']
RES = []


class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8891), functools.partial(_Q, directory='/workspace/work'))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.4)


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:220] if str(extra) else ''), flush=True)


def enter(pg):
    pg.wait_for_timeout(250)
    if pg.evaluate("document.body.classList.contains('ts-on')"):
        pg.locator('#tsStart').click(); pg.wait_for_timeout(150)


def store(pg):
    return pg.evaluate("() => Object.fromEntries(Object.entries(localStorage).map(([k,v])=>{ try{return [k, JSON.parse(v)];}catch(e){ return [k, v]; } }))")


def keys_map(pg):
    return pg.evaluate("""() => {
      const m = {};
      for (const ar of AREAS) for (const g of ar.groups) for (const q of g.questions) m[q.id] = { a: q.a, len: q.choices.length };
      return m;
    }""")


def main():
    serve()
    with sync_playwright() as p:
        for attempt in range(6):
            b = None
            try:
                b, ctx, pg = launch(p)
                errs, cons = [], []
                pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
                pg.on('console', lambda m: cons.append(m.text[:200]) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
                pg.goto(URL); pg.wait_for_timeout(700); enter(pg)
                km = keys_map(pg)
                # ---------------- A. v25 형식(optv 없음 · examId 없음) 이어풀기 → 보기 매핑 + examId 승격
                ids = [qid for qid in km if qid in LEGACY and LEGACY[qid] != km[qid]['a']][:45]
                answers = []
                wrong_i = 1
                for i, qid in enumerate(ids):
                    olda = LEGACY[qid]        # 예전 정답 위치 (새 보기로 옮기면 new a)
                    if i == wrong_i:
                        answers.append(km[qid]['a'])   # 새 정답 자리 = 예전 오답 → 새 olda(오답)로 옮겨져야 함
                    else:
                        answers.append(olda)           # 예전 정답 → 새 정답 (a)
                started = int(time.time() * 1000) - 5000
                saved = {'ids': ids, 'answers': answers, 'gi': 0, 'round': '6월', 'startedAt': started}
                pg.evaluate("(d)=>localStorage.setItem('mid_kor_exam', JSON.stringify(d))", saved)
                pg.reload(); pg.wait_for_timeout(700); enter(pg)
                chk('A legacy v25 save: home CTA shows 이어서 풀기', '이어' in pg.locator('#ctaTT').inner_text(), pg.locator('#ctaTT').inner_text())
                pg.locator('#ctaStart').click(); pg.wait_for_timeout(150)
                chk('A legacy v25 save: resume panel visible', pg.locator('#exResumeGo').is_visible(), pg.locator('#exResumeMeta').inner_text())
                pg.locator('#exResumeGo').click(); pg.wait_for_timeout(300)
                d2 = store(pg)['mid_kor_exam']
                expect = [km[qid]['a'] if i != wrong_i else LEGACY[qid] for i, qid in enumerate(ids)]
                chk('A legacy answers remapped to new option positions (44 correct + 1 wrong)', [d2['answers'][i] == expect[i] for i in range(45)] == [True] * 45, (d2['answers'][:4], expect[:4]))
                chk('A upgraded to v26 format with ts list', d2.get('v') == 26 and isinstance(d2.get('ts'), list) and all(isinstance(t, int) and t > 0 for t in d2['ts']), d2.get('ts', [])[:3])
                derived = '%d:%s:%s' % (started, ids[0], ids[44])
                chk('A legacy save gets deterministic examId (old fingerprint format)', d2.get('examId') == derived, d2.get('examId'))
                # 제출 → 44점
                pg.locator('#exOmr').click(); pg.wait_for_timeout(120)
                pg.locator('[data-oi="44"]').click(); pg.wait_for_timeout(150)
                pg.locator('#exNext').click(); pg.wait_for_timeout(150)
                for _ in range(2):
                    if pg.locator('#omrSubmit').is_visible():
                        pg.locator('#omrSubmit').click(); pg.wait_for_timeout(150)
                    else:
                        break
                pg.wait_for_function("() => !document.getElementById('result').hidden", timeout=4000)
                pg.wait_for_timeout(150)
                score = pg.locator('#scoreNum').inner_text().strip()
                chk('A legacy saved exam graded on same meaning (44/45)', score == '44', score)
                chk('A ledger keyed by derived examId', list((store(pg).get('mid_kor_exam_graded') or {}).keys()) == [derived], store(pg).get('mid_kor_exam_graded'))
                chk('A no errors', not errs and not cons, (errs[:2], cons[:2]))

                # ---------------- B. v26 형식(examId 없음) 만료 저장본 → 부팅 시 자동 채점 1회 + 기존 지문 키
                pg.evaluate("localStorage.clear()")
                pg.reload(); pg.wait_for_timeout(700); enter(pg); km = keys_map(pg)
                ids2 = list(km.keys())[100:145]
                started2 = int(time.time() * 1000) - 81 * 60 * 1000
                answers2 = [None] * 45
                answers2[0] = km[ids2[0]]['a']
                saved2 = {'v': 26, 'ids': ids2, 'answers': answers2, 'gi': 0, 'round': '6월', 'startedAt': started2}
                pg.evaluate("(d)=>localStorage.setItem('mid_kor_exam', JSON.stringify(d))", saved2)
                pg.reload(); pg.wait_for_timeout(900); enter(pg); pg.wait_for_timeout(500)
                st = store(pg)
                key2 = '%d:%s:%s' % (started2, ids2[0], ids2[44])
                chk('B expired v26 save auto-graded once with old-fingerprint key', (st.get('mid_kor_exam_last') or {}).get('key') == key2 and (st.get('mid_kor_exam_last') or {}).get('correct') == 1 and list((st.get('mid_kor_exam_graded') or {}).keys()) == [key2],
                    ((st.get('mid_kor_exam_last') or {}).get('key'), st.get('mid_kor_exam_graded')))
                chk('B saved exam cleared, stats counted answered only (1)', st.get('mid_kor_exam') is None and str(st.get('mid_kor_total_attempts')) == '1' and str(st.get('mid_kor_total_solved')) == '1' and len(st.get('mid_kor_wrong_list') or []) == 0,
                    (st.get('mid_kor_exam'), st.get('mid_kor_total_attempts'), st.get('mid_kor_total_solved')))
                chk('B home notice 1/45 visible', pg.locator('#examNotice').is_visible() and '1/45' in pg.locator('#examNoticeText').inner_text(), pg.locator('#examNoticeText').inner_text() if pg.locator('#examNotice').is_visible() else '')
                pg.reload(); pg.wait_for_timeout(800); enter(pg); pg.wait_for_timeout(400)
                st2 = store(pg)
                chk('B reload x2 no double count', str(st2.get('mid_kor_total_attempts')) == '1' and len(st2.get('mid_kor_exam_graded') or {}) == 1, (st2.get('mid_kor_total_attempts'), len(st2.get('mid_kor_exam_graded') or {})))
                chk('B no errors', not errs and not cons, (errs[:2], cons[:2]))
                b.close()
                break
            except Exception as e:
                import traceback; traceback.print_exc()
                try:
                    if b: b.close()
                except Exception:
                    pass
                time.sleep(2)
    out = ROOT / 'results-legacy-v27.json'
    out.write_text(json.dumps(RES, ensure_ascii=False, indent=1), encoding='utf-8')
    print('TOTAL %d/%d' % (sum(1 for r in RES if r['ok']), len(RES)), flush=True)


if __name__ == '__main__':
    main()
