#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한글 맞춤법·받아쓰기 v15 — 오프라인(SW 버전 갱신) 검증.
로컬 HTTPS(self-signed, ignore_https_errors) + /happystudy/korean-spelling/ 경로로 서빙해
서비스워커 등록 조건(https + /happystudy/ 경로)을 실제와 같게 맞춘다.
"""
import functools
import http.server
import json
import pathlib
import socketserver
import ssl
import threading

from playwright.sync_api import sync_playwright

HERE = pathlib.Path('/workspace/work/happystudy/qa/korean-spelling-v15')
SHOTS = HERE / 'shots'
RES = []
ERRS = []


class Q(http.server.SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:250] if extra != '' else ''))


def main():
    httpd = Srv(('127.0.0.1', 8974), functools.partial(Q, directory='/workspace/work'))
    s = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    s.load_cert_chain(str(HERE / 'cert.pem'), str(HERE / 'key.pem'))
    httpd.socket = s.wrap_socket(httpd.socket, server_side=True)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    URL = 'https://127.0.0.1:8974/happystudy/korean-spelling/'
    args = ['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage', '--ignore-certificate-errors']
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=args)
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                             locale='ko-KR', ignore_https_errors=True)
        pg = ctx.new_page()
        pg.set_default_timeout(15000)
        pg.add_init_script('window.__KSRACE_DEBUG__ = true;')
        pg.on('console', lambda m: ERRS.append(('console', m.text)) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: ERRS.append(('pageerror', str(e))))
        pg.goto(URL, wait_until='load')
        pg.wait_for_timeout(500)

        reg = pg.evaluate("""async () => {
          if (!('serviceWorker' in navigator)) return 'no-sw';
          const r = await navigator.serviceWorker.ready;
          return r.active ? r.active.state : 'no-active';
        }""")
        chk('O1 서비스워커 활성화(https+/happystudy/)', reg == 'activated', reg)
        keys = pg.evaluate("async () => await caches.keys()")
        chk('O2 korean-spelling-v15 캐시만 생성', keys == ['korean-spelling-v15b'], keys)
        cached = pg.evaluate("""async () => {
          const c = await caches.open('korean-spelling-v15b');
          const urls = (await c.keys()).map(r => new URL(r.url).pathname);
          return urls;
        }""")
        need = ['/happystudy/korean-spelling/', '/happystudy/korean-spelling/index.html', '/happystudy/korean-spelling/data.js',
                '/happystudy/korean-spelling/munji-study.webp', '/happystudy/korean-spelling/manifest.webmanifest',
                '/happystudy/korean-spelling/icons/icon-192.png', '/happystudy/korean-spelling/icons/icon-512.png',
                '/happystudy/korean-spelling/fonts/pretendard-var.woff2', '/happystudy/korean-spelling/fonts/jua-400.woff2',
                '/happystudy/korean-spelling/fonts/dahaeng.woff2',
                '/happystudy/korean-spelling/fonts/godik.woff2',
                '/happystudy/korean-spelling/fonts/junghak.woff2',
                '/happystudy/korean-spelling/fonts/cheolpil.woff2',
                '/happystudy/korean-spelling/fonts/bareun.woff2',
                '/happystudy/korean-spelling/fonts/dasi.woff2',
                '/happystudy/korean-spelling/fonts/bisang.woff2',
                '/happystudy/korean-spelling/fonts/anssang.woff2',
                '/happystudy/korean-spelling/fonts/ttobak.woff2',
                '/happystudy/korean-spelling/fonts/gaegu.woff2',
                '/happystudy/korean-spelling/fonts/yeonae.woff2',
                '/happystudy/korean-spelling/fonts/harabeoji.woff2',
                '/happystudy/korean-spelling/fonts/somi.woff2',
                '/happystudy/korean-spelling/fonts/jangmi.woff2',
                '/happystudy/korean-spelling/fonts/gounbam.woff2',
                '/happystudy/korean-spelling/fonts/pen.woff2',
                '/happystudy/korean-spelling/fonts/mini.woff2',
                '/happystudy/korean-spelling/fonts/siu.woff2',
                '/happystudy/korean-spelling/fonts/himelody.woff2',
                '/happystudy/korean-spelling/fonts/beomsom.woff2',
                '/happystudy/korean-spelling/fonts/dongdong.woff2',
                '/happystudy/korean-spelling/fonts/monggeul.woff2',
                '/happystudy/korean-spelling/fonts/gippeum.woff2'
                ]
        chk('O3 프리캐시 32종(index·data·webp·manifest·아이콘2·폰트25) — v15 선택 글씨체 23종 포함', all(u in cached for u in need) and len(cached) >= 32, cached)

        swsrc = pg.evaluate("async () => await (await fetch('/happystudy/korean-spelling/sw.js')).text()")
        chk('O4 SW 버전 v15·구 캐시 정리 필터', "korean-spelling-v15b" in swsrc and "indexOf('korean-spelling') === 0" in swsrc)

        # 구 캐시(v13) 정리 확인: 가짜 v13 캐시를 심고 SW 재등록(activate) 유도
        pg.evaluate("""async () => {
          const c = await caches.open('korean-spelling-v13');
          await c.put('/dummy', new Response('old'));
        }""")
        before = pg.evaluate("async () => await caches.keys()")
        pg.evaluate("""async () => {
          const rs = await navigator.serviceWorker.getRegistrations();
          for (const r of rs) await r.unregister();
        }""")
        pg.reload(wait_until='load')
        pg.wait_for_timeout(900)
        pg.evaluate("""async () => { const r = await navigator.serviceWorker.ready; return r.active ? r.active.state : 'none'; }""")
        pg.wait_for_timeout(500)
        after = pg.evaluate("async () => await caches.keys()")
        chk('O5 구 캐시 v13 정리 후 v15만 남음(재설치 activate)', 'korean-spelling-v13' in before and after == ['korean-spelling-v15b'], (before, after))

        # 오프라인 전환 → 새로고침
        ctx.set_offline(True)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(900)
        off = pg.evaluate("""() => ({
          title: document.title,
          online: navigator.onLine,
          ctrl: !!navigator.serviceWorker.controller,
          lv: DICT.levels.map(l => l.key + ':' + l.sentences.length),
          q: QUIZ.items.length, r: RULES.length,
          titleOn: !document.getElementById('titleScreen').classList.contains('gone')
        })""")
        chk('O6 오프라인 새로고침 — 앱 열림·데이터 140/304/64', off['online'] is False and off['ctrl'] and off['titleOn']
            and off['lv'] == ['e12:35', 'e34:35', 'e56:35', 'gen:35'] and off['q'] == 304 and off['r'] == 64, off)
        pg.click('#tsStart')
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / '16-offline-home.png'))
        pg.click('.tab[data-tab="quiz"]')
        pg.wait_for_timeout(150)
        pg.click('#quizChips .chip[data-qcat="idiom"]')
        pg.wait_for_timeout(120)
        qstate = pg.evaluate("""() => {
          const opts = [...document.querySelectorAll('#quizBody .opt')].map(o => o.innerText.trim());
          const qt = (document.querySelector('#quizBody .qtext') || {}).innerText || '';
          const qn = qt.replace(/\\s+/g, ' ').trim();
          const cands = QUIZ.items.filter(it => it.prompt.replace(/___/g, '＿＿').replace(/\\s+/g, ' ').trim() === qn && JSON.stringify(it.options) === JSON.stringify(opts));
          if (cands.length !== 1) return {ok: false, n: cands.length};
          const it = cands[0];
          document.querySelector('#quizBody .opt[data-opt="' + it.a + '"]').click();
          const feed = (document.querySelector('#quizBody .feed') || {}).innerText || '';
          return {ok: it.cat === 'idiom' && feed.indexOf('정답!') >= 0 && feed.indexOf(it.rule) >= 0, id: it.id, feed: feed.slice(0, 80)};
        }""")
        chk('O7 오프라인 퀴즈 풀이(관용구) 동작', qstate.get('ok'), qstate)
        pg.click('.tab[data-tab="rules"]')
        pg.wait_for_timeout(120)
        rcount = pg.evaluate("({n: document.querySelectorAll('#ruleList .rule').length, t: document.getElementById('ruleCount').innerText})")
        chk('O8 오프라인 공식집 64장 렌더', rcount['n'] == 64 and rcount['t'] == '64개 규칙', rcount)
        pg.click('.tab[data-tab="dictation"]')
        pg.wait_for_timeout(120)
        pg.click('#levelChips .chip[data-level="3"]')
        pg.wait_for_timeout(100)
        dcnt = pg.evaluate("({cnt: document.getElementById('dictCount').innerText, grid: document.querySelectorAll('#sentGrid button').length})")
        chk('O9 오프라인 받아쓰기 실전 단계 35문장', dcnt['cnt'] == '1 / 35' and dcnt['grid'] == 35, dcnt)
        pdf = pg.evaluate("""() => {
          try{
            const m = KSDEBUG.pdfBuild('e34');
            if(!m) return null;
            return {meta: m, b64len: KSDEBUG.pdfB64().length, p0: KSDEBUG.pdfPage(0).length, p1: KSDEBUG.pdfPage(1).length};
          }catch(e){ return {err: String(e)}; }
        }""")
        chk('O9b 오프라인 A4 받아쓰기 PDF 생성(2쪽·5문장)', pdf and pdf.get('meta', {}).get('pages') == 2 and pdf.get('meta', {}).get('items') == 5
            and pdf.get('b64len', 0) > 100000 and pdf.get('p0', 0) > 1000 and pdf.get('p1', 0) > 1000, pdf and {k: pdf[k] for k in ('b64len', 'p0', 'p1')})

        # v13: 오프라인 오답 낱말 반복 쓰기 PDF + 정복률 보드
        rep_pdf = pg.evaluate("""() => {
          try{
            const it = QUIZ.items.find(q => q.cat === 'loan');
            KSDEBUG.addWrongDbg({ type: 'quiz', id: it.id, cat: it.cat, prompt: it.prompt, options: it.options, a: it.a, rule: it.rule,
              chosenTxt: it.options[(it.a + 1) % it.options.length], rightTxt: it.options[it.a] });
            KSDEBUG.statBump('cat', 'loan', false);
            const m = KSDEBUG.pdfBuildRepeat('all');
            return m ? {meta: m, b64len: KSDEBUG.pdfB64().length, p0: KSDEBUG.pdfPage(0).length, p1: KSDEBUG.pdfPage(1).length} : null;
          }catch(e){ return {err: String(e)}; }
        }""")
        chk('O9c 오프라인 오답 낱말 반복 쓰기 PDF(2쪽·1낱말)', rep_pdf and rep_pdf.get('meta', {}).get('pages') == 2 and rep_pdf.get('meta', {}).get('items') == 1
            and rep_pdf.get('meta', {}).get('kind') == 'repeat' and rep_pdf.get('meta', {}).get('filename', '').startswith('오답낱말_반복쓰기_전체오답_')
            and rep_pdf.get('b64len', 0) > 100000 and rep_pdf.get('p0', 0) > 1000 and rep_pdf.get('p1', 0) > 1000, rep_pdf and {k: rep_pdf.get(k) for k in ('meta', 'b64len', 'p0', 'p1')})
        pg.click('.tab[data-tab="home"]')
        pg.wait_for_timeout(100)
        pg.click('#homeBoardBtn')
        pg.wait_for_timeout(200)
        offb = pg.evaluate("""() => ({screen: document.querySelector('.screen:not([hidden])').dataset.screen,
          cards: document.querySelectorAll('#boardList .bcard').length, loan: (document.querySelector('#boardList .bcard[data-area="loan"]') || {}).innerText || ''})""")
        chk('O9d 오프라인 유형별 정복률 보드 — 4영역·외래어 누적 반영', offb['screen'] == 'board' and offb['cards'] == 4 and '누적 0/1문제' in offb['loan'] and '외래어 표기' in offb['loan'], offb)

        # v15: 오프라인 예쁜 글씨·캘리 교실 — 선택 23종 글꼴 로드·12칸 캔버스·A4 교정 PDF(서브셋 글꼴 오프라인 내장 확인)
        pg.click('#boardBack')
        pg.wait_for_timeout(150)
        pg.click('#homePenBtn')
        pg.wait_for_timeout(500)
        offp = pg.evaluate("""async () => {
          const st = KSDEBUG.penStyles.map(s => s.key);
          let ok = 0;
          for (const s of KSDEBUG.penStyles) {
            await document.fonts.load('400 44px ' + s.cssFam, '가나다라');
            if (document.fonts.check('400 44px ' + s.cssFam, '가나다라')) ok++;
          }
          const viewList = KSDEBUG.penView();
          const cards = document.querySelectorAll('.pen-style').length;
          KSDEBUG.penOpenStyle('somi');
          await new Promise(r => setTimeout(r, 350));
          const m = KSDEBUG.penBuildPdf('somi');
          const bg = document.getElementById('penBg');
          const dims = KSDEBUG.penState().dims;
          return { n: st.length, fontsOk: ok, viewList, cards, view: KSDEBUG.penView(), meta: m, b64: KSDEBUG.pdfB64().length,
            bgW: bg.width, bgH: bg.height, cell: dims && dims.cell, cols: dims && dims.cols,
            screen: document.querySelector('.screen:not([hidden])').dataset.screen };
        }""")
        chk('O9e 오프라인 예쁜 글씨 교실 — 선택 23종 로드·12칸 깍뚜기노트 캔버스·A4 교정 PDF 3쪽 생성',
            offp['screen'] == 'pen' and offp['n'] == 23 and offp['fontsOk'] == 23 and offp['viewList'] == 'list' and offp['cards'] == 23
            and offp['view'] == 'detail' and offp['bgW'] > 100 and offp['bgH'] > 100 and 72 <= offp['cell'] <= 84 and offp['cols'] == 4
            and offp['meta'] and offp['meta'].get('kind') == 'pen' and offp['meta'].get('filename', '').startswith('예쁜글씨_교정_나눔손글씨소미체_')
            and offp['meta'].get('pages') == 3 and offp['b64'] > 100000, {k: offp[k] for k in ('n', 'fontsOk', 'viewList', 'cards', 'view', 'meta', 'b64', 'bgW', 'bgH', 'cell', 'cols', 'screen')})

        real = [e for e in ERRS if 'net::ERR_INTERNET_DISCONNECTED' not in str(e) and 'Failed to load resource' not in str(e)]
        chk('O10 오프라인 콘솔 오류 0', not [e for e in ERRS if 'net::ERR_INTERNET_DISCONNECTED' not in str(e[1]) and 'Failed to load resource' not in str(e[1])], ERRS[:5])
        _ = real
        ctx.set_offline(False)
        ctx.close()
        br.close()

    ok = sum(1 for r in RES if r['ok'])
    print('\n==== offline_qa: %d/%d PASS ====' % (ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print('  FAIL:', r['name'], r['extra'])
    print('ERRS:', len(ERRS), ERRS[:8])
    json.dump({'results': RES, 'errors': ERRS}, open(HERE / 'results-offline.json', 'w'), ensure_ascii=False, indent=1)
    return 0 if ok == len(RES) and not ERRS else 1


if __name__ == '__main__':
    raise SystemExit(main())
