#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v11 — 전 문항 UI 렌더/풀이 검증.
  · 퀴즈 304문항: 오답노트 다시 풀기 경로로 한 문항씩 실제 DOM에 띄워 보기·정답 클릭·해설 확인
  · 받아쓰기 140문장: 4단계 × 35문장 전부 문장 고르기 클릭 → 힌트 2단계 정답 문장 일치 확인
  · 공식집 64장: 64장 전부 제목·한 줄 해설·예문 렌더 확인
"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading

from playwright.sync_api import sync_playwright

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v15')
RES = []
ERRORS = []


class Q(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    srv = Srv(('127.0.0.1', 8973), functools.partial(Q, directory='/workspace/work'))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR')
        pg = ctx.new_page()
        pg.set_default_timeout(30000)
        pg.on('console', lambda m: ERRORS.append(('console', m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: ERRORS.append(('pageerror', str(e))))
        pg.goto('http://127.0.0.1:8973/happystudy/korean-spelling/', wait_until='load')
        pg.wait_for_timeout(500)
        pg.click('#tsStart')
        pg.wait_for_timeout(250)

        # ── 1) 퀴즈 304문항 전수 ──
        quiz = pg.evaluate(r"""() => {
          const out = [];
          document.querySelector('.tab[data-tab="wrong"]').click();
          for (const it of QUIZ.items) {
            for (const k of Object.keys(localStorage)) if (k.indexOf('ks:wrong:quiz:') === 0) localStorage.removeItem(k);
            const wrongIdx = (it.a + 1) % it.options.length;
            localStorage.setItem('ks:wrong:quiz:' + it.id, JSON.stringify({
              type: 'quiz', id: it.id, cat: it.cat, prompt: it.prompt, options: it.options, a: it.a,
              rule: it.rule, chosenTxt: it.options[wrongIdx], rightTxt: it.options[it.a], at: Date.now()
            }));
            document.querySelector('.tab[data-tab="wrong"]').click();
            const card = document.querySelector('#wrongList .wcard');
            const wq = card ? card.querySelector('.wq').innerText : '';
            const wmine = card ? (card.querySelector('.wans .mine') || {}).innerText || '' : '';
            const wright = card ? (card.querySelector('.wans .right') || {}).innerText || '' : '';
            const wrule = card ? card.querySelector('.wrule').innerText : '';
            const retry = card ? card.querySelector('[data-retry]') : null;
            const rec = {id: it.id, cat: it.cat,
              card: !!card,
              wqOk: !!wq && wq.indexOf('＿＿') < 0 && wq.indexOf('___') < 0 && wq.indexOf(it.options[it.a]) >= 0
                    && wmine.indexOf(it.options[wrongIdx]) >= 0 && wright.indexOf(it.options[it.a]) >= 0,
              wruleOk: wrule.indexOf(it.rule) >= 0};
            if (retry) retry.click();
            rec.screen = document.querySelector('.screen:not([hidden])').dataset.screen;
            rec.idx = (document.querySelector('#quizBody .qidx') || {}).innerText || '';
            rec.catTxt = (document.querySelector('#quizBody .qcat') || {}).innerText || '';
            const optEls = [...document.querySelectorAll('#quizBody .opt')];
            rec.optsOk = JSON.stringify(optEls.map(o => o.innerText.trim())) === JSON.stringify(it.options);
            const qtext0 = (document.querySelector('#quizBody .qtext') || {}).innerText || '';
            rec.qtextOk = it.prompt.indexOf('___') >= 0
              ? (qtext0.indexOf('＿＿') >= 0 && qtext0.indexOf('___') < 0)
              : (qtext0.replace(/\s+/g, ' ').trim() === it.prompt.replace(/\s+/g, ' ').trim());
            const btn = document.querySelector('#quizBody .opt[data-opt="' + it.a + '"]');
            if (btn) btn.click();
            const feed = (document.querySelector('#quizBody .feed') || {}).innerText || '';
            rec.feedOk = feed.indexOf('정답!') >= 0 && feed.indexOf(it.rule) >= 0;
            rec.correctOpt = !!document.querySelector('#quizBody .opt.correct');
            rec.wrongOptShown = document.querySelectorAll('#quizBody .opt.wrong').length === 0;
            const filled = (document.querySelector('#quizBody .qtext') || {}).innerText || '';
            rec.filledOk = filled.indexOf('___') < 0 && filled.indexOf('＿＿') < 0
              && (it.prompt.indexOf('___') >= 0 ? filled.indexOf(it.options[it.a]) >= 0
                  : filled.replace(/\s+/g, ' ').trim() === it.prompt.replace(/\s+/g, ' ').trim());
            out.push(rec);
          }
          for (const k of Object.keys(localStorage)) if (k.indexOf('ks:wrong:') === 0) localStorage.removeItem(k);
          document.querySelector('.tab[data-tab="home"]').click();
          return out;
        }""")
        bad = []
        cat_name = {c['key']: c['name'] for c in pg.evaluate("QUIZ.cats")}
        for r in quiz:
            ok = (r['card'] and r['wqOk'] and r['wruleOk'] and r['screen'] == 'quiz' and r['idx'] == '1 / 1'
                  and r['catTxt'] == cat_name[r['cat']] and r['optsOk'] and r['qtextOk'] and r['feedOk']
                  and r['correctOpt'] and r['wrongOptShown'] and r['filledOk'])
            if not ok:
                bad.append(r)
        RES.append({'name': 'Q1 퀴즈 304문항 전수 렌더·정답·해설', 'ok': len(quiz) == 304 and not bad, 'extra': str(bad[:3])[:400]})
        print(('PASS ' if RES[-1]['ok'] else 'FAIL ') + 'Q1 퀴즈 304문항 전수 렌더·정답·해설   count=%d bad=%d' % (len(quiz), len(bad)))
        if bad:
            print(bad[:5])

        # ── 2) 받아쓰기 140문장 전수 (문장 고르기 → 힌트 정답) ──
        dic = pg.evaluate(r"""() => {
          const out = [];
          document.querySelector('.tab[data-tab="dictation"]').click();
          DICT.levels.forEach((lv, li) => {
            document.querySelector('#levelChips .chip[data-level="' + li + '"]').click();
            lv.sentences.forEach((s, i) => {
              document.querySelector('#sentGrid button[data-si="' + i + '"]').click();
              document.getElementById('btnHint').click();
              const h1 = document.querySelector('#dictHint').innerText;
              document.getElementById('btnHint').click();
              const h2 = document.querySelector('#dictHint').innerText;
              document.getElementById('btnHint').click();
              const h3 = document.querySelector('#dictHint').innerText;
              out.push({lv: lv.key, i: i, t: s.t,
                no: document.getElementById('dictNo').innerText,
                cnt: document.getElementById('dictCount').innerText,
                maskOk: h1.indexOf('○') >= 0,
                ansOk: h2.indexOf(s.t) >= 0,
                closed: h3.trim() === '',
                gridCur: document.querySelector('#sentGrid button.cur') ? document.querySelector('#sentGrid button.cur').getAttribute('data-si') : null,
                sayOk: document.getElementById('dictSay').innerText.indexOf(lv.name) >= 0});
            });
          });
          return out;
        }""")
        dbad = []
        for r in dic:
            if not (r['no'] == str(r['i'] + 1) and r['cnt'] == '%d / 35' % (r['i'] + 1) and r['maskOk'] and r['ansOk'] and r['closed'] and r['gridCur'] == str(r['i']) and r['sayOk']):
                dbad.append(r)
        RES.append({'name': 'Q2 받아쓰기 140문장 전수 힌트·렌더', 'ok': len(dic) == 140 and not dbad, 'extra': str(dbad[:3])[:400]})
        print(('PASS ' if RES[-1]['ok'] else 'FAIL ') + 'Q2 받아쓰기 140문장 전수 힌트·렌더   count=%d bad=%d' % (len(dic), len(dbad)))
        if dbad:
            print(dbad[:3])

        # ── 3) 공식집 64장 전수 ──
        rules = pg.evaluate(r"""() => {
          document.querySelector('.tab[data-tab="rules"]').click();
          const cards = [...document.querySelectorAll('#ruleList .rule')];
          return cards.map((c, i) => {
            const r = RULES[i];
            return {id: r.id, title: c.querySelector('.rtitle b').innerText, line: c.querySelector('.rline').innerText,
                    tag: c.querySelector('.rtag').innerText, g: c.querySelectorAll('.ex .g').length, b: c.querySelectorAll('.ex .b').length,
                    titleOk: c.querySelector('.rtitle b').innerText === r.title,
                    lineOk: c.querySelector('.rline').innerText === r.line,
                    gOk: c.querySelectorAll('.ex .g').length === r.good.length,
                    bOk: c.querySelectorAll('.ex .b').length === r.bad.length};
          });
        }""")
        rbad = [r for r in rules if not (r['titleOk'] and r['lineOk'] and r['gOk'] and r['bOk'])]
        RES.append({'name': 'Q3 공식집 64장 전수 제목·해설·예문', 'ok': len(rules) == 64 and not rbad, 'extra': str(rbad[:3])[:400]})
        print(('PASS ' if RES[-1]['ok'] else 'FAIL ') + 'Q3 공식집 64장 전수 제목·해설·예문   count=%d bad=%d' % (len(rules), len(rbad)))

        print('ERRORS:', len(ERRORS), ERRORS[:5])
        json.dump({'results': RES, 'errors': ERRORS}, open(HERE / 'results-allitems.json', 'w'), ensure_ascii=False, indent=1)
        br.close()

    ok = all(r['ok'] for r in RES) and not ERRORS
    return 0 if ok else 1


if __name__ == '__main__':
    raise SystemExit(main())
