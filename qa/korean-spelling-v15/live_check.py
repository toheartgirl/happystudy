#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v15 — 라이브(github.io) 해시 일치 + 실제 화면 검증."""
import hashlib
import json
import pathlib
import subprocess
import time
import urllib.request

from playwright.sync_api import sync_playwright

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v15')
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
        'korean-spelling/fonts/dahaeng.woff2': pathlib.Path('/workspace/work/happystudy/korean-spelling/fonts/dahaeng.woff2').read_bytes(),
        'korean-spelling/fonts/somi.woff2': pathlib.Path('/workspace/work/happystudy/korean-spelling/fonts/somi.woff2').read_bytes(),
        'korean-spelling/fonts/monggeul.woff2': pathlib.Path('/workspace/work/happystudy/korean-spelling/fonts/monggeul.woff2').read_bytes(),
        'korean-spelling/fonts/dongdong.woff2': pathlib.Path('/workspace/work/happystudy/korean-spelling/fonts/dongdong.woff2').read_bytes(),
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
    chk('L 허브 카드 140/304/64·정복률 보드·23종 글씨체 반영', '받아쓰기 140문장 · 맞춤법 퀴즈 304문제' in hub and '공식집 64장' in hub and '정복률 보드' in hub and '오답 낱말' in hub and '예쁜 글씨' in hub and '23종' in hub)

    with sync_playwright() as pw:
        br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR',
                             has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.add_init_script('window.__KSRACE_DEBUG__ = true;')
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
          boardBtn: !!document.querySelector('#homeBoardBtn'), qloan: QUIZ.items.filter(x=>x.cat==='loan').length,
          penBtn: !!document.querySelector('#homePenBtn')
        })""")
        chk('L 라이브 앱 열림·데이터 140/304/64·공개본 리모컨 0·v14 도구', info['title'] == '한글 맞춤법 · 받아쓰기'
            and info['lv'] == ['e12:35', 'e34:35', 'e56:35', 'gen:35'] and info['q'] == 304 and info['r'] == 64 and info['qloan'] == 40
            and info['slot'] == '140문장 · 304문제' and not info['remote'] and info['weakTool'] and info['pdfBtn'] and info['boardBtn'] and info['penBtn'], info)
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
        # v15: 라이브 예쁜 글씨·캘리 교실 — 선택 23종 글씨체 로드·목록→전용 화면 즉시 전환·12칸 캔버스·A4 교정 PDF
        if pg.evaluate("document.querySelector('.screen:not([hidden])').dataset.screen") != 'home':
            pg.click('.tab[data-tab="home"]')
            pg.wait_for_timeout(120)
        pg.click('#homePenBtn')
        pg.wait_for_timeout(600)
        lp = pg.evaluate("""async () => {
          const names = [...document.querySelectorAll('#penStyleArea .pen-style b')].map(b => b.innerText.trim());
          const grp = [...document.querySelectorAll('#penStyleArea .pen-grp-t')].map(b => b.innerText.replace(/\\s+/g, ' ').trim());
          const view0 = KSDEBUG.penView();
          let ok = 0;
          for (const s of KSDEBUG.penStyles) { await document.fonts.load('400 44px ' + s.cssFam, '가나다라'); if (document.fonts.check('400 44px ' + s.cssFam, '가나다라')) ok++; }
          document.querySelector('#penStyleArea [data-pstyle="somi"]').click();
          await new Promise(r => setTimeout(r, 300));
          const view1 = KSDEBUG.penView();
          const detailShown = !document.getElementById('penDetailView').hidden && document.getElementById('penListView').hidden;
          const kick = document.getElementById('penDetailKick').innerText;
          const guideCollapsed = KSDEBUG.penState().guideOpen === false;
          document.getElementById('penGuideToggle').click();
          await new Promise(r => setTimeout(r, 120));
          const expanded = KSDEBUG.penState().guideOpen === true && !!document.querySelector('#penGuide .pg-cmp');
          document.getElementById('penGuideToggle').click();
          await new Promise(r => setTimeout(r, 100));
          document.querySelector('#penModes [data-pmode="syl"]').click();
          await new Promise(r => setTimeout(r, 250));
          const bg = document.getElementById('penBg'), g = bg.getContext('2d'), d = g.getImageData(0, 0, bg.width, bg.height).data;
          let dark = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 235) dark++;
          const dims = KSDEBUG.penState().dims;
          const meta = KSDEBUG.penBuildPdf('somi');
          const st1 = document.getElementById('stage').scrollTop;
          // 동동 라이트 합성 ‘룬’(U+B8EC): KSDongdong 으로 그려지고 Jua 대체 글자와 픽셀 서명이 다름
          await document.fonts.load('400 44px KSDongdong', '룬루둔군');
          function runSig(fam) { const cv = document.createElement('canvas'); cv.width = 200; cv.height = 200; const g2 = cv.getContext('2d');
            g2.fillStyle = '#fff'; g2.fillRect(0, 0, 200, 200); g2.fillStyle = '#000'; g2.font = '400 130px ' + fam; g2.textBaseline = 'alphabetic';
            g2.fillText('룬', 18, 158); const dd2 = g2.getImageData(0, 0, 200, 200).data; let n = 0, h = 0;
            for (let i = 0; i < dd2.length; i += 4) if (dd2[i] < 128) { n++; h = (h * 31 + dd2[i] + i) >>> 0; } return { n, h }; }
          const runDd = runSig("'KSDongdong'"), runJua = runSig("'Jua'");
          const runOk = document.fonts.check('400 44px KSDongdong', '룬') && runDd.n > 300 && runDd.h !== runJua.h;
          return { names, grp, view0, view1, detailShown, kick, guideCollapsed, expanded, dark, dims, meta, fontsOk: ok, runOk, runDd, runJua, b64: KSDEBUG.pdfB64().length,
            screen: document.querySelector('.screen:not([hidden])').dataset.screen, scrollTop: st1,
            sw: document.documentElement.scrollWidth, iw: window.innerWidth };
        }""")
        want23 = ['나눔손글씨 다행체', '나눔손글씨 고딕 아니고 고딩', '나눔손글씨 중학생', '나눔손글씨 철필글씨', '나눔손글씨 바른정신',
                  '나눔손글씨 다시 시작해', '나눔손글씨 비상체', '나눔손글씨 안쌍체', '나눔손글씨 또박또박', 'Gaegu (개구)',
                  '나눔손글씨 아빠의 연애편지', '나눔손글씨 할아버지의나눔', '나눔손글씨 소미체', '나눔손글씨 장미체', '카페24 고운밤', '나눔손글씨 펜',
                  '나눔손글씨 미니 손글씨', '나눔손글씨 시우 귀여워', 'Hi Melody (하이멜로디)', '나눔손글씨 범솜체', '카페24 동동 라이트', '학교안심 몽글몽글', '나눔손글씨 기쁨밝음']
        chk('L 라이브 예쁜 글씨·캘리 교실 — 선택 23종(10·6·7) 로드·카드 탭 즉시 전용 화면·12칸 캔버스·A4 교정 PDF 3쪽·동동 ‘룬’ 합성 글리프 렌더',
            lp['screen'] == 'pen' and lp['names'] == want23 and len(lp['grp']) == 3 and '10종' in lp['grp'][0] and '6종' in lp['grp'][1] and '7종' in lp['grp'][2]
            and lp['view0'] == 'list' and lp['view1'] == 'detail' and lp['detailShown'] and '소미체' in lp['kick']
            and lp['guideCollapsed'] and lp['expanded'] and lp['fontsOk'] == 23 and lp['dark'] > 500
            and 72 <= lp['dims']['cell'] <= 84 and lp['dims']['cols'] == 4
            and lp['meta'] and lp['meta'].get('kind') == 'pen' and lp['meta'].get('filename', '').startswith('예쁜글씨_교정_나눔손글씨소미체_')
            and lp['meta'].get('pages') == 3 and lp['b64'] > 100000 and lp['sw'] <= lp['iw'] + 1
            and lp['runOk'],
            {k: lp[k] for k in ('names', 'grp', 'fontsOk', 'runOk', 'runDd', 'runJua', 'view0', 'view1', 'detailShown', 'kick', 'guideCollapsed', 'expanded', 'dark', 'dims', 'meta', 'b64', 'screen', 'sw', 'iw')})
        pg.screenshot(path=str(HERE / 'shots' / '19-live-pen.png'))
        # 라이브 서비스워커 캐시 버전
        sw = pg.evaluate("""async () => {
          if (!('serviceWorker' in navigator)) return 'no-sw';
          const r = await navigator.serviceWorker.ready; return r.active ? r.active.state : 'none';
        }""")
        keys = pg.evaluate("async () => await caches.keys()")
        chk('L 라이브 SW 활성화·v15 캐시', sw == 'activated' and keys == ['korean-spelling-v15b'], (sw, keys))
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
