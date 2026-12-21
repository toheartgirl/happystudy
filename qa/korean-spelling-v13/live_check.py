#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v13 — 라이브(github.io) 해시 일치 + 실제 화면 검증."""
import hashlib
import json
import pathlib
import subprocess
import time
import urllib.request

from playwright.sync_api import sync_playwright

HERE = pathlib.Path('/workspace/work/korean-spelling-expand/qa')
BASE = 'https://toheartgirl.github.io/happystudy/'
RES = []
ERRS = []


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:400]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:220] if extra != '' else ''))


def getb(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'Pragma': 'no-cache',
                                               'Accept-Encoding': 'identity', 'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=30).read()


def main():
    files = {
        'korean-spelling/index.html': pathlib.Path('/workspace/work/happystudy/korean-spelling/index.html').read_bytes(),
        'korean-spelling/data.js': pathlib.Path('/workspace/work/happystudy/korean-spelling/data.js').read_bytes(),
        'korean-spelling/sw.js': pathlib.Path('/workspace/work/happystudy/korean-spelling/sw.js').read_bytes(),
        'korean-spelling/manifest.webmanifest': pathlib.Path('/workspace/work/happystudy/korean-spelling/manifest.webmanifest').read_bytes(),
        'sw.js': subprocess.check_output(['git', '-C', '/workspace/work/happystudy', 'show', 'origin/main:sw.js']),
        'index.html': subprocess.check_output(['git', '-C', '/workspace/work/happystudy', 'show', 'origin/main:index.html']),
    }
    hashes = {}
    for rel, loc in files.items():
        lh = hashlib.sha256(loc).hexdigest()
        live = None
        for _ in range(10):
            try:
                b = getb(BASE + rel + '?cb=%d' % int(time.time() * 1000))
                live = b
                break
            except Exception as e:
                print('retry', rel, e)
                time.sleep(3)
        hi = hashlib.sha256(live).hexdigest() if live is not None else ''
        hashes[rel] = {'local_sha256': lh, 'live_sha256': hi, 'local_bytes': len(loc),
                       'live_bytes': len(live) if live is not None else 0, 'ok': hi == lh}
        chk('L 해시 일치 ' + rel, hi == lh, '%s | local %s (%d) live %s (%d)' % ('', lh[:16], len(loc), hi[:16], len(live) if live is not None else 0))
    # 허브 카드 문구 라이브 확인
    hub = files['index.html'].decode('utf-8', 'replace')
    chk('L 허브 카드 140/304/64·정복률 보드 반영', '받아쓰기 140문장 · 맞춤법 퀴즈 304문제' in hub and '공식집 64장' in hub and '정복률 보드' in hub and '오답 낱말 쓰기 PDF' in hub)

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                             has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.set_default_timeout(20000)
        pg.on('console', lambda m: ERRS.append(('console', m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: ERRS.append(('pageerror', str(e))))
        pg.goto(BASE + 'korean-spelling/', wait_until='load')
        pg.wait_for_timeout(900)
        info = pg.evaluate("""() => ({
          title: document.title,
          lv: DICT.levels.map(l => l.key + ':' + l.sentences.length),
          q: QUIZ.items.length, cats: QUIZ.cats.length, r: RULES.length,
          meta: document.querySelector('.ts-meta').innerText,
          slot: document.querySelector('.slot-r').innerText,
          remote: !!document.querySelector('#hjTestBtn'),
          weakTool: !!document.querySelector('#homeWeakBtn'), pdfBtn: !!document.querySelector('#homePdfBtn'),
          boardBtn: !!document.querySelector('#homeBoardBtn'), qloan: QUIZ.items.filter(x=>x.cat==='loan').length
        })""")
        chk('L 라이브 앱 열림·데이터 140/304/64·공개본 리모컨 0·v13 도구', info['title'] == '한글 맞춤법 · 받아쓰기'
            and info['lv'] == ['e12:35', 'e34:35', 'e56:35', 'gen:35'] and info['q'] == 304 and info['r'] == 64 and info['qloan'] == 40
            and info['slot'] == '140문장 · 304문제' and not info['remote'] and info['weakTool'] and info['pdfBtn'] and info['boardBtn'], info)
        pg.click('#tsStart')
        pg.wait_for_timeout(300)
        pg.click('.tab[data-tab="quiz"]')
        pg.wait_for_timeout(150)
        pg.click('#quizChips .chip[data-qcat="idiom"]')
        pg.wait_for_timeout(150)
        q = pg.evaluate("""() => {
          const opts = [...document.querySelectorAll('#quizBody .opt')].map(o => o.innerText.trim());
          const qt = (document.querySelector('#quizBody .qtext') || {}).innerText || '';
          const qn = qt.replace(/\\s+/g, ' ').trim();
          const cands = QUIZ.items.filter(it => it.prompt.replace(/___/g, '＿＿').replace(/\\s+/g, ' ').trim() === qn && JSON.stringify(it.options) === JSON.stringify(opts));
          if (cands.length !== 1) return {ok: false, n: cands.length};
          const it = cands[0];
          document.querySelector('#quizBody .opt[data-opt="' + it.a + '"]').click();
          const feed = (document.querySelector('#quizBody .feed') || {}).innerText || '';
          return {ok: it.cat === 'idiom' && feed.indexOf('정답!') >= 0 && feed.indexOf(it.rule) >= 0, id: it.id, feed: feed.slice(0, 70)};
        }""")
        chk('L 라이브 관용구 퀴즈 풀이', q.get('ok'), q)
        # v12: 퀴즈 오답 하나 더 → 처방 한 줄 확인
        pg.click('#qNext')
        pg.wait_for_timeout(120)
        qw = pg.evaluate("""() => {
          const qt = (document.querySelector('#quizBody .qtext') || {}).innerText || '';
          const qn = qt.replace(/\\s+/g, ' ').trim();
          const opts = [...document.querySelectorAll('#quizBody .opt')].map(o => o.innerText.trim());
          const cands = QUIZ.items.filter(it => it.prompt.replace(/___/g, '＿＿').replace(/\\s+/g, ' ').trim() === qn && JSON.stringify(it.options) === JSON.stringify(opts));
          if (cands.length !== 1) return {ok: false, n: cands.length};
          const it = cands[0], wrong = (it.a + 1) % it.options.length;
          document.querySelector('#quizBody .opt[data-opt="' + wrong + '"]').click();
          const rx = (document.querySelector('#quizBody .rxline') || {}).innerText || '';
          return {ok: rx.indexOf('처방') >= 0 && rx.length > 12, id: it.id, rx: rx.slice(0, 80)};
        }""")
        chk('L 라이브 퀴즈 오답 → 처방 한 줄', qw.get('ok'), qw)
        # v12: 받아쓰기 오답 처방 · 약점 패널 · 약점 PDF 완성 창
        pg.click('.tab[data-tab="dictation"]')
        pg.wait_for_timeout(150)
        pg.click('#levelChips .chip[data-level="0"]')
        pg.wait_for_timeout(100)
        pg.fill('#dictInput', '아기가 바긋 우섯어요')
        pg.click('#btnCheck')
        pg.wait_for_timeout(150)
        dr = pg.evaluate("({rx: (document.querySelector('#dictResult .rxline') || {}).innerText || '', btn: (document.querySelector('#dictWeakStart') || {}).innerText || ''})")
        chk('L 라이브 받아쓰기 오답 → 처방 한 줄·약점 복습 버튼', '처방' in dr['rx'] and '약점 집중 복습' in dr['btn'], (dr['rx'][:60], dr['btn']))
        pg.click('.tab[data-tab="wrong"]')
        pg.wait_for_timeout(150)
        wp = pg.evaluate("""() => ({
          text: document.getElementById('weakPanel').innerText.replace(/\\s+/g, ' ').trim(),
          hidden: document.getElementById('weakPanel').hidden,
          q: !!document.querySelector('#weakQuizBtn'), d: !!document.querySelector('#weakDictBtn'), p: !!document.querySelector('#weakPdfBtn'),
          wrx: document.querySelectorAll('#wrongList .wrx').length
        })""")
        chk('L 라이브 약점 패널 — 퀴즈·받아쓰기 약점 버튼·처방', (not wp['hidden']) and '퀴즈 1' in wp['text'] and '받아쓰기 1' in wp['text']
            and wp['q'] and wp['d'] and wp['p'] and wp['wrx'] == 2, wp)
        pg.click('#weakPdfBtn')
        pg.wait_for_timeout(150)
        pg.click('#pdfGo')
        pg.wait_for_timeout(900)
        pd = pg.evaluate("({hidden: document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').innerText, meta: document.getElementById('pdfDoneMeta').innerText})")
        chk('L 라이브 약점 받아쓰기 PDF 완성 창(2쪽·1문장)', (not pd['hidden']) and pd['name'].startswith('받아쓰기_연습지_약점문장_')
            and '2쪽' in pd['meta'] and '1문장' in pd['meta'], pd)
        pg.click('#pdfDoneClose')
        pg.wait_for_timeout(100)
        # v13: 유형별 정복률 보드 + 오답 낱말 반복 쓰기 PDF (라이브 UI)
        pg.click('.tab[data-tab="home"]')
        pg.wait_for_timeout(120)
        pg.click('#homeBoardBtn')
        pg.wait_for_timeout(250)
        lb = pg.evaluate("""() => ({
          screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          cards: [...document.querySelectorAll('#boardList .bcard')].map(c => c.getAttribute('data-area')),
          sum: document.getElementById('boardSum').innerText.replace(/\\s+/g, ' '),
          gr: (document.querySelector('#boardList .bcard[data-area="grammar"]') || {}).innerText || '',
          dict: (document.querySelector('#boardList .bcard[data-area="dict"]') || {}).innerText || '',
          sw: document.documentElement.scrollWidth, iw: window.innerWidth
        })""")
        chk('L 라이브 정복률 보드 — 4영역(맞춤법·띄어쓰기·외래어·받아쓰기)·누적 반영',
            lb['screen'] == 'board' and lb['cards'] == ['grammar', 'space', 'loan', 'dict'] and '누적 푼 문제' in lb['sum']
            and '누적 1/2문제' in lb['gr'] and '누적 0/1문제' in lb['dict'] and lb['sw'] <= lb['iw'] + 1, lb['sum'])
        pg.screenshot(path=str(HERE / 'shots' / '18-live-board.png'))
        pg.click('#boardList .bcard[data-area="grammar"] [data-area-pdf]')
        pg.wait_for_timeout(200)
        rp0 = pg.evaluate("""() => ({
          hidden: document.getElementById('pdfModal').hidden,
          type: [...document.querySelectorAll('#pdfTypeOpts .chip')].map(c => [c.dataset.pdfType, c.getAttribute('aria-pressed')]),
          opts: [...document.querySelectorAll('#pdfLevelOpts .chip')].map(c => [c.dataset.pdfLevel, c.innerText.trim(), c.getAttribute('aria-pressed')]),
          title: document.getElementById('pdfTitle').innerText,
          note: document.getElementById('pdfNote').innerText
        })""")
        chk('L 라이브 보드 → 맞춤법 오답 쓰기 PDF 선택 창(반복 쓰기 종류·영역 선택)',
            (not rp0['hidden']) and rp0['title'] == '오답 낱말 반복 쓰기 PDF'
            and any(t[0] == 'repeat' and t[1] == 'true' for t in rp0['type'])
            and any(o[0] == 'grammar' and o[2] == 'true' and '1' in o[1] for o in rp0['opts']) and '10칸 원고지' in rp0['note'], rp0)
        pg.click('#pdfGo')
        pg.wait_for_timeout(900)
        rpd = pg.evaluate("({hidden: document.getElementById('pdfDoneModal').hidden, name: document.getElementById('pdfDoneName').innerText, meta: document.getElementById('pdfDoneMeta').innerText})")
        chk('L 라이브 오답 낱말 반복 쓰기 PDF 완성 창(2쪽·1낱말)', (not rpd['hidden']) and rpd['name'].startswith('오답낱말_반복쓰기_맞춤법_')
            and '2쪽' in rpd['meta'] and '1낱말' in rpd['meta'], rpd)
        pg.click('#pdfDoneClose')
        pg.wait_for_timeout(100)
        pg.click('#boardBack')
        pg.wait_for_timeout(150)
        chk('L 라이브 보드 ← 홈 닫기', pg.evaluate("document.querySelector('.screen:not([hidden])').dataset.screen") == 'home')
        pg.click('.tab[data-tab="rules"]')
        pg.wait_for_timeout(150)
        rc = pg.evaluate("({n: document.querySelectorAll('#ruleList .rule').length, t: document.getElementById('ruleCount').innerText})")
        chk('L 라이브 공식집 64장', rc['n'] == 64 and rc['t'] == '64개 규칙', rc)
        pg.screenshot(path=str(HERE / 'shots' / '17-live-quiz.png'))
        # 라이브 서비스워커 캐시 버전
        sw = pg.evaluate("""async () => {
          if (!('serviceWorker' in navigator)) return 'no-sw';
          const r = await navigator.serviceWorker.ready; return r.active ? r.active.state : 'none';
        }""")
        keys = pg.evaluate("async () => await caches.keys()")
        chk('L 라이브 SW 활성화·v13 캐시', sw == 'activated' and keys == ['korean-spelling-v13'], (sw, keys))
        br.close()

    print('ERRS:', len(ERRS), ERRS[:5])
    ok = sum(1 for r in RES if r['ok'])
    print('\n==== live_qa: %d/%d PASS ====' % (ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print('  FAIL:', r['name'], r['extra'])
    json.dump({'results': RES, 'hashes': hashes, 'errors': ERRS}, open(HERE / 'results-live.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if ok == len(RES) and not ERRS else 1


if __name__ == '__main__':
    raise SystemExit(main())
