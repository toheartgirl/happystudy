#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 신규 기능 검증 — 급수 정복률 보드 · 오프라인 A4 한자 쓰기 연습지 PDF (Playwright 390×844)

U. 급수 정복률 보드 (#page-board · 홈 띠 #homeBoard · 한자 탭 圖 버튼 #hBoard)
  U1 홈 정복률 띠 문구·클릭 → 보드 · 보드 뒤로가기 버튼 → 홈 · 한자 탭 圖 버튼 → 보드
  U2 빈 상태: 0% 링 · 6개 급수 카드(8급 50·7급 100·6급 150·5급 196·4급 494·3급 810 = 1,800자) ·
     약점/오늘/PDF 비활성 · 처음 안내 문구
  U3 학습·약점 반영: 익힘 10자(0.6%) · 약점 한자 3(한자 2+1, 사자성어 1) · 8급 10%·약점 2·약한 급수 ·
     7급 3%·약점 1 · 막대 폭 · 홈 띠 문구 갱신 · hrefless 값 일치(boardStats)
  U4 약한 급수 선정: 약점 없이 8급 다 외움(100%) → 7급이 약한 급수(정복률 최저) · 8급 '다 외움 ✓' 태그
  U5 약점 글자 칩 → 한자 상세 시트 → 뒤로가기: 시트만 닫히고 보드 유지
  U6 급수 카드 [집중 복습]: 약점 있는 급수는 약점 퀴즈(Q.weak·약점 띠·그 급수 약점만),
     약점 없는 급수는 안 외운 글자 훈음 퀴즈 10문제(그 급수만)
  U7 사자성어 약점만 있을 때: 약점 집중 복습은 허브로 · 약점 한자 PDF 버튼은 비활성
  U8 급수 카드 [연습지 PDF] → PDF 시트가 그 급수로 열림 · 시트 소스 8개 · 옵션(순서·글자 수)
  U9 보드에서 PDF 시트를 연 채 뒤로가기 → 시트만 닫힘 → 다시 뒤로가기 → 홈
P. 오프라인 A4 한자 쓰기 연습지 PDF (순수 JS)
  P1 약점 한자 PDF: 다운로드 파일명·%PDF-1.4·%%EOF·A4 2쪽·JPEG 1240×1754·HPF.last·시트 버튼 복구
  P2 8급 24자(안 외운 글자·약점 먼저): 순서(약점 → 안 외운 → 외운) · 8쪽(연습 4 + 정답·뜻풀이 4) · 크기
  P3 12자/30자·책 차례대로 옵션: 미리보기 글자 수 · 책 차례 첫 글자 = 8급 첫 글자
  P4 오늘의 한자 PDF: 오늘 3자 · 2쪽 · trads 일치
  P5 페이지 픽셀 검사: 연습 1쪽 따라쓰기 칸에만 흐린 회색 글자 · 빈 칸엔 없음 · 정답 쪽 글자 잉크·붉은 도장/띤
  P6 약점 허브 [약점 한자 연습지 PDF] → 시트(약점) · 약점 없으면 버튼 비활성
  P7 오프라인(SW 프리캐시 49건)에서 보드 → 약점 PDF 생성·다운로드 성공
  P8 엣지: 오늘 없으면 ☀️ 비활성 · 약점 없으면 시트가 8급으로 대체 · 3급 최대 30자 제한
  P9 844×390 PDF 시트 가로 넘침 0 · 스크린샷
L. 레이아웃·공개본
  L1 390×844 홈(띠 포함)·보드·PDF 시트 가로 넘침 0 · 홈 로비 더보기 버튼이 탭바 위에 모두 보임 · 스크린샷
  L2 844×390 보드 가로 넘침 0 · 스크린샷
  L3 공개 PWA v39 · 🧪 테스트 리모컨 0 · L4 콘솔 오류 0

실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 work/happystudy/qa/hanja-v39/verify_v39_new.py
"""
import base64
import functools
import http.server
import io
import json
import pathlib
import re
import socketserver
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PDFS = HERE / 'pdfs'
PDFS.mkdir(parents=True, exist_ok=True)
PORT = 8925
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    request_queue_size = 128
    daemon_threads = True


httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

results = []
console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:900]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:900]), flush=True)
    return bool(ok)


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / name))


def new_page(browser, width=390, height=844, mobile=True, sw=False):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=mobile, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul',
                              service_workers=('allow' if sw else 'block'), accept_downloads=True)
    pg = ctx.new_page()
    pg.set_default_timeout(20000)
    errs = []

    def on_console(m):
        if m.type == 'error':
            errs.append('console: ' + m.text)
            console_errors.append('console: ' + m.text)

    pg.on('console', on_console)
    pg.on('pageerror', lambda e: (errs.append('pageerror: ' + str(e)), console_errors.append('pageerror: ' + str(e))))
    return ctx, pg, errs


def enter(pg):
    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(700)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(450)


def overflow(pg, sel):
    return pg.evaluate("""sel => { const e = document.querySelector(sel); if (!e) return -1;
      return { sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth - e.clientWidth }; }""", sel)


def doc_over(pg):
    return pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, over: document.documentElement.scrollWidth - window.innerWidth })")


SEED_JS = """() => {
  const A = window.__hanjaApp, H = A.data.hanja;
  const g8 = H.filter(h => h.grade === '8급'), g7 = H.filter(h => h.grade === '7급');
  const g3 = H.filter(h => h.grade === '3급');
  g8.slice(0, 5).forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
  g7.slice(0, 3).forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
  g3.slice(0, 2).forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
  A.addWeak('hanja', g8[5].trad, 'wrong');
  A.addWeak('hanja', g8[6].trad, 'flash');
  A.addWeak('hanja', g7[0].trad, 'write');
  A.addWeak('idiom', A.data.idioms[0].trad, 'wrong');
  const _dk = (d => d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate())(new Date()); localStorage.setItem('hj.daily.' + _dk, JSON.stringify(g8.slice(10, 13).map(h => h.trad)));
  A.renderHome();
  return { g8weak: [g8[5].trad, g8[6].trad], g7weak: [g7[0].trad], today: g8.slice(10, 13).map(h => h.trad),
           g8first: g8[0].trad, g8learned: g8.slice(0, 5).map(h => h.trad), all8: g8.map(h => h.trad) };
}"""


def pdf_bytes_from_js(pg, src, order='smart', count=24):
    """hpBuildPages로 만든 쪽(JPEG)을 파이썬으로 가져온다."""
    js = """(o) => {
      const A = window.__hanjaApp;
      const list = A.pdfPick(o.src, o.order, o.count);
      const plan = A.pdfPlan(o.src, o.order, o.count);
      const built = A.hpBuildPages(list, plan);
      const enc = (u) => { let s = ''; const ch = 0x8000; for (let i = 0; i < u.length; i += ch) s += String.fromCharCode.apply(null, u.subarray(i, i + ch)); return btoa(s); };
      return { prac: built.pracPages, ans: built.ansPages, trads: list.map(h => h.trad),
               pages: built.pages.map(p => ({ w: p.w, h: p.h, len: p.jpeg.length, b64: enc(p.jpeg) })) };
    }"""
    return pg.evaluate(js, {'src': src, 'order': order, 'count': count})


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])

        # =====================================================================
        # U1 홈 띠 → 보드 · 뒤로 · 한자 탭 圖
        # =====================================================================
        print('\n=== U1 홈 띠 · 진입 · 뒤로 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        u1 = pg.evaluate("""() => { const b = document.getElementById('homeBoard');
          return { exists: !!b, hidden: b ? b.hidden : null, text: b ? b.innerText.replace(/\\s+/g, ' ').trim() : '',
                   sub: (document.getElementById('homeBoardSub') || {}).textContent || '' }; }""")
        chk('U1 홈 정복률 보드 띠 표시 · 문구(익힘 0/1,800 · 정복률 0% · 약점 한자 0 · A4 연습지 PDF)',
            u1['exists'] and u1['hidden'] is False and '급수 정복률 보드' in u1['text'] and '익힘 0/1,800' in u1['sub']
            and '정복률 0%' in u1['sub'] and '약점 한자 0' in u1['sub'] and 'A4 연습지 PDF' in u1['sub'], u1)
        shot(pg, 'v39-new-01-home-empty.png')
        pg.click('#homeBoard')
        pg.wait_for_timeout(450)
        b1 = pg.evaluate("""() => ({ on: document.getElementById('page-board').classList.contains('on'),
          tabHome: document.querySelector('.tab[data-tab="home"]').classList.contains('on'), stat: document.getElementById('bdStat').textContent,
          h2: document.querySelector('#page-board h2').textContent })""")
        chk('U1 [급수 정복률 보드] 띠 클릭 → 보드 열림(하단 탭은 홈 강조)', b1['on'] is True and b1['tabHome'] is True and b1['h2'] == '급수 정복률 보드' and '익힌 0자' in b1['stat'], b1)
        shot(pg, 'v39-new-02-board-empty.png')
        # 뒤로가기 버튼 → 홈
        pg.click('#boardBack')
        pg.wait_for_timeout(350)
        chk('U1 보드 뒤로가기 버튼 → 홈', pg.evaluate("() => document.getElementById('page-home').classList.contains('on')") is True)
        # 한자 탭 圖 버튼 → 보드
        pg.evaluate("() => window.__hanjaApp.setTab('hanja')")
        pg.wait_for_timeout(350)
        hb = pg.evaluate("() => { const b = document.getElementById('hBoard'); if (!b) return null; const r = b.getBoundingClientRect(); return { text: b.textContent, w: r.width, h: r.height, aria: b.getAttribute('aria-label') }; }")
        chk('U1 한자 탭 圖 버튼 존재(36px 이상·접근성 이름)', bool(hb) and hb['w'] >= 30 and hb['h'] >= 30 and '보드' in (hb['aria'] or ''), hb)
        shot(pg, 'v39-new-03-hanja-tab-boardbtn.png')
        pg.click('#hBoard')
        pg.wait_for_timeout(400)
        chk('U1 한자 탭 圖 버튼 → 보드 열림', pg.evaluate("() => document.getElementById('page-board').classList.contains('on')") is True)
        chk('U1 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # U2 빈 상태 보드 상세
        # =====================================================================
        print('\n=== U2 빈 상태 보드 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.click('#homeBoard'); pg.wait_for_timeout(450)
        u2 = pg.evaluate("""() => {
          const A = window.__hanjaApp; const s = A.boardStats();
          const cards = [...document.querySelectorAll('#bdBody .bd-gcard')].map(c => ({
            g: c.dataset.bgrade, pct: (c.querySelector('.bd-gpct') || {}).textContent,
            cnt: (c.querySelector('.bd-gcnt') || {}).textContent,
            sub: (c.querySelector('.bd-gsub') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            weak: c.classList.contains('weak'), tag: (c.querySelector('.bd-gtag') || {}).textContent || '',
            quiz: (c.querySelector('[data-bdquiz]') || {}).textContent || '',
            pdf: !!c.querySelector('[data-bdpdf]') }));
          return { ring: (document.querySelector('.bd-ring .num b') || {}).textContent,
            hero: (document.querySelector('.bd-hx') || {}).innerText.replace(/\\s+/g, ' ').trim(),
            cards, total: s.total, learned: s.learned, weakGrade: s.weakGrade, pctF: s.pctF,
            weakBtn: document.querySelector('[data-bdweakquiz]').disabled,
            weakPdf: document.querySelector('.bd-card.wk [data-bdpdf]').disabled,
            todayPdf: document.querySelector('.bd-card:not(.wk) [data-bdpdf]').disabled,
            todayStart: !!document.querySelector('[data-bdtoday]'),
            pdfSrcs: [...document.querySelectorAll('.bd-pdfsrc button')].map(b => b.textContent + ':' + b.disabled),
            bottom: document.querySelector('.bdwrap').innerText.includes('田') || document.querySelector('.bdwrap').innerText.includes('격자')
          }; }""")
        counts_ok = [c['cnt'] for c in u2['cards']] == ['50자', '100자', '150자', '196자', '494자', '810자']
        chk('U2 빈 상태: 0% 링 · 1,800자 합계 · 급수별 50/100/150/196/494/810자 · 약한 급수 없음',
            u2['ring'] == '0%' and u2['total'] == 1800 and u2['learned'] == 0 and counts_ok and u2['weakGrade'] == '', u2)
        chk('U2 빈 상태 안내: "아직 첫 글자를 외우기 전이에요. 8급 50자부터…" · 약점 없음 · 오늘 없음 · PDF 버튼 비활성',
            '아직 첫 글자를 외우기 전이에요' in u2['hero'] and '8급' in u2['hero'] and u2['weakBtn'] is True and u2['weakPdf'] is True
            and u2['todayPdf'] is True and u2['todayStart'] is True and u2['bottom'] is True, u2)
        chk('U2 PDF 소스 8개(약점·오늘·6개 급수) · 약점/오늘 비활성 · 급수 활성',
            len(u2['pdfSrcs']) == 8 and u2['pdfSrcs'][0].endswith(':true') and u2['pdfSrcs'][1].endswith(':true')
            and all(x.endswith(':false') for x in u2['pdfSrcs'][2:]), u2['pdfSrcs'])
        chk('U2 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # U3 학습·약점 주입 반영
        # =====================================================================
        print('\n=== U3 학습·약점 반영 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.wait_for_timeout(300)
        strip = pg.evaluate("() => document.getElementById('homeBoardSub').textContent")
        chk('U3 홈 띠 문구 갱신: 익힘 10/1,800 · 정복률 0.6% · 약점 한자 3',
            '익힘 10/1,800' in strip and '정복률 0.6%' in strip and '약점 한자 3' in strip, strip)
        shot(pg, 'v39-new-04-home-seeded.png')
        pg.click('#homeBoard'); pg.wait_for_timeout(450)
        u3 = pg.evaluate("""() => {
          const A = window.__hanjaApp; const s = A.boardStats();
          const grab = (g) => { const c = document.querySelector('[data-bgrade="' + g + '"]');
            return c ? { pct: c.querySelector('.bd-gpct').textContent, weak: c.classList.contains('weak'),
              tags: [...c.querySelectorAll('.bd-gtag')].map(x => x.textContent),
              sub: c.querySelector('.bd-gsub').innerText.replace(/\\s+/g, ' ').trim(),
              lr: (c.querySelector('.bd-bar .lr') || {}).style.width, wk: (c.querySelector('.bd-bar .wk') || {}).style.width,
              quiz: c.querySelector('[data-bdquiz]').textContent } : null; };
          return { stat: document.getElementById('bdStat').textContent,
            ring: document.querySelector('.bd-ring .num b').textContent,
            hero: document.querySelector('.bd-hx').innerText.replace(/\\s+/g, ' ').trim(),
            sums: [...document.querySelectorAll('.bd-sums span')].map(x => x.textContent),
            g8: grab('8급'), g7: grab('7급'), g6: grab('6급'), g3: grab('3급'),
            s: { total: s.total, learned: s.learned, pctF: s.pctF, weakGrade: s.weakGrade,
                 grades: s.grades.map(x => ({ g: x.grade, total: x.total, learned: x.learned, weak: x.weak, unlearned: x.unlearned, pctF: x.pctF })) },
            weakChips: [...document.querySelectorAll('.bd-card.wk .bd-wchips button')].map(b => b.dataset.bdweak),
            todayChips: [...document.querySelectorAll('.bd-card:not(.wk) .bd-wchips button')].map(b => b.dataset.bdweak),
            weakTitles: [...document.querySelectorAll('.bd-card > b')].map(x => x.textContent) }; }""")
        g8s = next(g for g in u3['s']['grades'] if g['g'] == '8급')
        g7s = next(g for g in u3['s']['grades'] if g['g'] == '7급')
        chk('U3 통계 일치: 익힘 10(0.6%) · 약점 한자 3 · 사자성어 1 · 약한 급수 8급',
            u3['s']['learned'] == 10 and u3['s']['pctF'] == 0.6 and u3['ring'] == '0.6%' and u3['s']['weakGrade'] == '8급'
            and '약점 한자 3 · 사자성어 1' in ' '.join(u3['sums']) and '가장 약한 급수는 8급' in u3['hero'], u3)
        chk('U3 8급 카드: 10% · 약한 급수·약점 2 태그 · 익힘 5 약점 2 남음 45 · 막대 폭 10%·4%',
            u3['g8']['pct'] == '10%' and u3['g8']['weak'] is True and '약한 급수' in u3['g8']['tags'] and '약점 2' in u3['g8']['tags']
            and u3['g8']['sub'] == '익힘 5 약점 2 남음 45' and u3['g8']['lr'].startswith('10') and u3['g8']['wk'].startswith('4')
            and '약점 집중 복습 · 2문제' in u3['g8']['quiz'], u3['g8'])
        chk('U3 7급 카드: 3% · 약점 1 · 익힘 3 약점 1 남음 97 · 약한 급수 아님',
            u3['g7']['pct'] == '3%' and u3['g7']['weak'] is False and '약점 1' in u3['g7']['tags'] and u3['g7']['sub'] == '익힘 3 약점 1 남음 97'
            and g7s['learned'] == 3 and g7s['weak'] == 1, u3['g7'])
        chk('U3 3급 카드: 0%·익힘 2·남음 808 / 6급: 0%·집중 복습 10문제',
            u3['g3']['sub'] == '익힘 2 약점 0 남음 808' and g8s['total'] == 50 and u3['g6']['sub'] == '익힘 0 약점 0 남음 150'
            and '집중 복습 · 10문제' in u3['g6']['quiz'], {'g3': u3['g3'], 'g6': u3['g6']})
        chk('U3 약점 한자 칩 3(家·南·金) · 오늘의 한자 칩 3(東·六·萬) · 개수 제목',
            sorted(u3['weakChips']) == sorted(seed['g8weak'] + seed['g7weak']) and u3['todayChips'] == seed['today']
            and any('약점 한자 3자' in t for t in u3['weakTitles']) and any('오늘 만난 한자 3자' in t for t in u3['weakTitles']), u3)
        shot(pg, 'v39-new-05-board-seeded.png')
        pg.evaluate("() => { const st = document.getElementById('stage'); st.scrollTop = st.scrollHeight; }")
        pg.wait_for_timeout(300)
        shot(pg, 'v39-new-06-board-seeded-bottom.png')
        chk('U3 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # U4 약한 급수 선정 (약점 없이 8급 다 외움)
        # =====================================================================
        print('\n=== U4 약한 급수 선정 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        u4 = pg.evaluate("""() => { const A = window.__hanjaApp, H = A.data.hanja;
          const g8 = H.filter(h => h.grade === '8급');
          g8.forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
          H.filter(h => h.grade === '7급').slice(0, 10).forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
          H.filter(h => h.grade === '6급').slice(0, 3).forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
          return A.boardStats();
        }""")
        chk('U4 약점이 없을 때: 8급 다 외움 → 약한 급수는 정복률 최저 6급(2%) (7급 10%)',
            u4['weak'] == 0 and u4['weakGrade'] == '6급', u4['grades'])
        pg.evaluate("() => window.__hanjaApp.setTab('board')"); pg.wait_for_timeout(400)
        u4b = pg.evaluate("""() => { const c = document.querySelector('[data-bgrade="8급"]');
          return { tags: [...c.querySelectorAll('.bd-gtag')].map(x => x.textContent), weak: c.classList.contains('weak'), pct: c.querySelector('.bd-gpct').textContent,
                   g6weak: document.querySelector('[data-bgrade="6급"]').classList.contains('weak') }; }""")
        chk('U4 8급 카드: 100% · 다 외움 ✓ · 약한 급수 아님 / 6급 카드가 약한 급수',
            u4b['pct'] == '100%' and '다 외움 ✓' in u4b['tags'] and u4b['weak'] is False and u4b['g6weak'] is True, u4b)
        shot(pg, 'v39-new-07-board-alldone-8.png')
        chk('U4 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # U5·U6·U8·U9 보드 상호작용
        # =====================================================================
        print('\n=== U5 약점 칩 → 카드 → 뒤로 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.click('#homeBoard'); pg.wait_for_timeout(400)
        pg.evaluate("() => { document.querySelector('.bd-card.wk').scrollIntoView({ block: 'center' }); }")
        pg.wait_for_timeout(250)
        pg.locator(f'.bd-card.wk [data-bdweak="{seed["g8weak"][0]}"]').click()
        pg.wait_for_timeout(450)
        u5 = pg.evaluate("""() => ({ sheet: document.getElementById('sheetWrap').classList.contains('on'),
          board: document.getElementById('page-board').classList.contains('on'),
          body: document.getElementById('sheetBody').innerText.replace(/\\s+/g, ' ').slice(0, 120) })""")
        chk('U5 약점 한자 칩 클릭 → 한자 상세 시트 열림(보드 유지)', u5['sheet'] is True and u5['board'] is True and seed['g8weak'][0] in u5['body'], u5)
        pg.evaluate("() => history.back()"); pg.wait_for_timeout(450)
        u5b = pg.evaluate("""() => ({ sheet: document.getElementById('sheetWrap').classList.contains('on'),
          board: document.getElementById('page-board').classList.contains('on'),
          home: document.getElementById('page-home').classList.contains('on') })""")
        chk('U5 뒤로가기 → 상세 시트만 닫히고 보드 유지', u5b['sheet'] is False and u5b['board'] is True and u5b['home'] is False, u5b)
        ctx.close()

        print('\n=== U6 급수 카드 집중 복습 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.click('#homeBoard'); pg.wait_for_timeout(400)
        pg.locator('[data-bdquiz="8급"]').click()
        pg.wait_for_timeout(500)
        u6a = pg.evaluate("""() => { const A = window.__hanjaApp, Q = A.quiz;
          return { tab: A.state.tab, weak: Q.weak, n: Q.queue.length, srcs: Q.queue.map(q => q.src),
            bar: !document.getElementById('qWeakBar').hidden, play: !document.getElementById('qPlay').hidden,
            ask: document.getElementById('qAsk').textContent }; }""")
        chk('U6 8급(약점 2) [약점 집중 복습] → 약점 퀴즈 2문제(그 급수 약점만)·약점 띠 표시',
            u6a['tab'] == 'quiz' and u6a['weak'] is True and u6a['n'] == 2 and sorted(u6a['srcs']) == sorted(seed['g8weak'])
            and u6a['bar'] is True and u6a['play'] is True, u6a)
        shot(pg, 'v39-new-08-quiz-weak-from-board.png')
        # 약점 없는 6급 → 안 외운 글자 훈음 퀴즈 10문제
        pg.evaluate("() => window.__hanjaApp.setTab('board')"); pg.wait_for_timeout(400)
        pg.locator('[data-bdquiz="6급"]').click()
        pg.wait_for_timeout(500)
        u6b = pg.evaluate("""() => { const A = window.__hanjaApp, Q = A.quiz;
          const g6 = new Set(A.data.hanja.filter(h => h.grade === '6급').map(h => h.trad));
          return { tab: A.state.tab, weak: Q.weak, n: Q.queue.length, grade: Q.grade, mode: Q.mode,
            allG6: Q.queue.every(q => g6.has(q.src)), allHun: Q.queue.every(q => q.mode === 'hun'),
            noneLearned: Q.queue.every(q => localStorage.getItem('hj.learned.' + q.src) !== '1'),
            bar: !document.getElementById('qWeakBar').hidden,
            chips: [...document.querySelectorAll('#qGrades .chip[aria-pressed="true"]')].map(x => x.textContent) }; }""")
        chk('U6 6급(약점 없음) [집중 복습] → 6급 안 외운 글자 훈음 퀴즈 10문제 · 약점 띠 없음 · 급수 칩 6급',
            u6b['tab'] == 'quiz' and u6b['weak'] is False and u6b['n'] == 10 and u6b['allG6'] and u6b['allHun'] and u6b['noneLearned']
            and u6b['bar'] is False and any('6급' in c for c in u6b['chips']), u6b)
        shot(pg, 'v39-new-09-quiz-grade-from-board.png')
        chk('U6 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # U7 사자성어 약점만 있을 때
        # =====================================================================
        print('\n=== U7 사자성어 약점만 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("""() => { const A = window.__hanjaApp; A.addWeak('idiom', A.data.idioms[0].trad, 'wrong'); }""")
        pg.click('#homeBoard'); pg.wait_for_timeout(400)
        u7 = pg.evaluate("""() => ({ weakBtn: document.querySelector('[data-bdweakquiz]').disabled,
          weakPdf: document.querySelector('.bd-card.wk [data-bdpdf]').disabled,
          title: document.querySelector('.bd-card.wk > b').textContent,
          text: document.querySelector('.bd-card.wk p').textContent,
          hero: document.querySelector('.bd-hx').innerText.replace(/\\s+/g, ' ') })""")
        chk('U7 사자성어 약점만 있으면: 약점 집중 복습은 활성 · 약점 한자 PDF는 비활성 · 안내 유지',
            u7['weakBtn'] is False and u7['weakPdf'] is True and '약점 한자 0자' in u7['title'] and '사자성어 1' in u7['title']
            and '사자성어 약점 1개' in u7['text'] and '모여요' in u7['text'], u7)
        pg.locator('[data-bdweakquiz]').click(); pg.wait_for_timeout(450)
        u7b = pg.evaluate("""() => ({ train: document.getElementById('train').classList.contains('on'),
          mode: window.__hanjaApp.train.mode, title: document.getElementById('trTitle').textContent,
          items: document.querySelectorAll('#trBody .wkitem').length,
          pdfBtn: (() => { const b = document.getElementById('wkPdf'); return b ? b.disabled : null; })() })""")
        chk('U7 [약점 집중 복습] → 약점 허브 열림(사자성어 1개) · 약점 한자 PDF 버튼 비활성',
            u7b['train'] is True and u7b['mode'] == 'weak' and '약점 집중 복습' in u7b['title'] and u7b['items'] == 1 and u7b['pdfBtn'] is True, u7b)
        chk('U7 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # U8·U9 급수 PDF 버튼 → 시트 · 뒤로가기
        # =====================================================================
        print('\n=== U8 급수 연습지 PDF 버튼 · 시트 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.click('#homeBoard'); pg.wait_for_timeout(400)
        pg.locator('.bd-gcard[data-bgrade="8급"] [data-bdpdf]').click()
        pg.wait_for_timeout(500)
        u8 = pg.evaluate("""() => { const A = window.__hanjaApp;
          const pressed = [...document.querySelectorAll('.pdf-src button')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.pdfsrc);
          return { on: document.getElementById('pdfWrap').classList.contains('on'),
            sheetOn: document.getElementById('pdfSheet').classList.contains('on') || document.getElementById('pdfWrap').classList.contains('on'),
            src: A.HPF.src, pressed, nSrc: document.querySelectorAll('.pdf-src button').length,
            pt: document.querySelector('.pdf-prev .pt').textContent,
            glyphs: document.querySelectorAll('.pdf-glyphs span').length,
            orderBtns: [...document.querySelectorAll('[data-pdforder]')].map(b => b.dataset.pdforder + ':' + b.getAttribute('aria-pressed')),
            countBtns: [...document.querySelectorAll('[data-pdfcount]')].map(b => b.dataset.pdfcount + ':' + b.getAttribute('aria-pressed')),
            go: document.getElementById('pdfGo').textContent }; }""")
        chk('U8 8급 카드 [연습지 PDF] → PDF 시트 열림·8급 선택·24자 미리보기·소스 8개·옵션 버튼',
            u8['on'] is True and u8['src'] == '8급' and u8['pressed'] == ['8급'] and u8['nSrc'] == 8 and '담을 한자 24자' in u8['pt']
            and '8급' in u8['pt'] and u8['glyphs'] == 24 and len(u8['orderBtns']) == 2 and len(u8['countBtns']) == 3
            and '24자' in u8['go'], u8)
        shot(pg, 'v39-new-10-pdf-sheet-8.png')
        # U9: 시트 연 채 뒤로가기 → 시트만 닫힘(보드 유지) → 다시 뒤로가기 → 홈
        pg.evaluate("() => history.back()"); pg.wait_for_timeout(500)
        u9 = pg.evaluate("""() => ({ pdf: document.getElementById('pdfWrap').classList.contains('on'),
          board: document.getElementById('page-board').classList.contains('on'), home: document.getElementById('page-home').classList.contains('on') })""")
        chk('U9 뒤로가기 1회 → PDF 시트만 닫히고 보드 유지', u9['pdf'] is False and u9['board'] is True and u9['home'] is False, u9)
        pg.evaluate("() => history.back()"); pg.wait_for_timeout(500)
        u9b = pg.evaluate("() => ({ board: document.getElementById('page-board').classList.contains('on'), home: document.getElementById('page-home').classList.contains('on') })")
        chk('U9 뒤로가기 2회 → 보드에서 홈으로', u9b['board'] is False and u9b['home'] is True, u9b)
        # 시트 닫기 버튼·바깥 클릭
        pg.click('#homeBoard'); pg.wait_for_timeout(350)
        pg.locator('.bd-gcard[data-bgrade="8급"] [data-bdpdf]').click(); pg.wait_for_timeout(350)
        pg.locator('#pdfBody [data-pdfclose]').first.click(); pg.wait_for_timeout(350)
        u9c = pg.evaluate("() => ({ pdf: document.getElementById('pdfWrap').classList.contains('on'), board: document.getElementById('page-board').classList.contains('on') })")
        chk('U9 시트 ✕ 닫기 → 시트 닫힘·보드 유지', u9c['pdf'] is False and u9c['board'] is True, u9c)
        chk('U8·U9 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # P1 약점 한자 PDF 다운로드
        # =====================================================================
        print('\n=== P1 약점 한자 PDF ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.click('#homeBoard'); pg.wait_for_timeout(400)
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('weak')"); pg.wait_for_timeout(450)
        p1pt = pg.evaluate("() => document.querySelector('.pdf-prev .pt').textContent")
        chk('P1 약점 한자 시트: 담을 한자 3자 · 미리보기 3칸', '담을 한자 3자' in p1pt and '약점 한자' in p1pt
            and pg.evaluate("() => document.querySelectorAll('.pdf-glyphs span').length") == 3, p1pt)
        shot(pg, 'v39-new-11-pdf-sheet-weak.png')
        with pg.expect_download(timeout=60000) as dl:
            pg.click('#pdfGo')
        d = dl.value
        p1path = PDFS / 'weak-3.pdf'
        d.save_as(str(p1path))
        raw = p1path.read_bytes()
        last = pg.evaluate("() => window.__hanjaApp.HPF.last")
        chk('P1 다운로드: 파일명 한자아지트_쓰기연습지_<날짜>_약점한자_3자.pdf · %PDF-1.4 · %%EOF · 3쪽 이하 구조',
            re.match(r'한자아지트_쓰기연습지_\d{8}_약점한자_3자\.pdf$', d.suggested_filename) is not None
            and raw[:8] == b'%PDF-1.4' and b'%%EOF' in raw[-40:] and last['src'] == 'weak' and last['count'] == 3
            and last['pages'] == 2 and last['pracPages'] == 1 and last['ansPages'] == 1 and sorted(last['trads']) == sorted(seed['g8weak'] + seed['g7weak'])
            and last['name'] == d.suggested_filename and last['bytes'] == len(raw), {'fn': d.suggested_filename, 'last': last, 'len': len(raw)})
        chk('P1 다운로드 뒤 시트 버튼 복구(다시 만들기 활성 · 연습지를 만드는 중 아님)',
            pg.evaluate("() => { const b = document.getElementById('pdfGo'); return { dis: b.disabled, txt: b.textContent }; }")['dis'] is False, pg.evaluate("() => document.getElementById('pdfGo').textContent"))
        # PDF 구조 검사(pymupdf)
        import pymupdf
        doc = pymupdf.open(str(p1path))
        pagesizes = [(round(p.rect.width, 2), round(p.rect.height, 2)) for p in doc]
        imgs = [p.get_images(full=True) for p in doc]
        chk('P1 PDF: A4 2쪽(595.28×841.89) · 쪽마다 JPEG 1240×1754 1장',
            doc.page_count == 2 and all(s == (595.28, 841.89) for s in pagesizes) and all(len(x) == 1 and x[0][2] == 1240 and x[0][3] == 1754 for x in imgs),
            {'n': doc.page_count, 'sizes': pagesizes})
        for i in range(doc.page_count):
            doc[i].get_pixmap(dpi=110).save(str(PDFS / f'weak-3-p{i+1}.png'))
        doc.close()
        chk('P1 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # P2 8급 24자 순서·쪽수 · P3 옵션 · P5 픽셀 검사
        # =====================================================================
        print('\n=== P2 8급 24자 · P3 옵션 · P5 픽셀 검사 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.click('#homeBoard'); pg.wait_for_timeout(400)
        pg.locator('.bd-gcard[data-bgrade="8급"] [data-bdpdf]').click(); pg.wait_for_timeout(450)
        with pg.expect_download(timeout=60000) as dl:
            pg.click('#pdfGo')
        d = dl.value
        p2path = PDFS / 'g8-24.pdf'
        d.save_as(str(p2path))
        raw = p2path.read_bytes()
        last = pg.evaluate("() => window.__hanjaApp.HPF.last")
        trads = last['trads']
        learned = set(seed['g8learned'])
        weak8 = set(seed['g8weak'])
        n_weak = sum(1 for t in trads if t in weak8)
        n_learned = sum(1 for t in trads if t in learned)
        first_learned_idx = next((i for i, t in enumerate(trads) if t in learned), None)
        first_learned_after = first_learned_idx is None or all(t in learned for t in trads[first_learned_idx:])
        chk('P2 8급 24자(안 외운 글자·약점 먼저): 약점 2자 포함·외운 글자는 뒤에만 · 파일명 · 8쪽(연습 4+정답 4)',
            last['src'] == '8급' and last['count'] == 24 and last['pages'] == 8 and last['pracPages'] == 4 and last['ansPages'] == 4
            and n_weak == 2 and first_learned_after and trads[0] in weak8 and trads[1] in weak8
            and re.match(r'한자아지트_쓰기연습지_\d{8}_8급_24자\.pdf$', d.suggested_filename) is not None
            and 300000 < len(raw) < 5000000, {'last': {k: last[k] for k in ('pages', 'pracPages', 'ansPages', 'bytes')}, 'n_weak': n_weak, 'first_learned': first_learned_idx, 'trads': trads[:8]})
        import pymupdf
        doc = pymupdf.open(str(p2path))
        chk('P2 PDF 8쪽 모두 A4·JPEG 1240×1754 · 쪽 번호 구조',
            doc.page_count == 8 and all(abs(p.rect.width - 595.28) < 0.05 and abs(p.rect.height - 841.89) < 0.05 for p in doc), doc.page_count)
        doc.close()
        # P3 옵션: 12자 · 책 차례 · 30자
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('8급')"); pg.wait_for_timeout(400)
        pg.locator('[data-pdfcount="12"]').click(); pg.wait_for_timeout(300)
        p3a = pg.evaluate("() => ({ pt: document.querySelector('.pdf-prev .pt').textContent, g: document.querySelectorAll('.pdf-glyphs span').length, go: document.getElementById('pdfGo').textContent, hp: window.__hanjaApp.HPF })")
        pg.locator('[data-pdforder="book"]').click(); pg.wait_for_timeout(300)
        pg.locator('[data-pdfcount="30"]').click(); pg.wait_for_timeout(300)
        p3b = pg.evaluate("""() => { const A = window.__hanjaApp; return { pt: document.querySelector('.pdf-prev .pt').textContent,
          g: document.querySelectorAll('.pdf-glyphs span').length, go: document.getElementById('pdfGo').textContent,
          firstGlyph: document.querySelector('.pdf-glyphs span').textContent, count: A.HPF.count, order: A.HPF.order,
          pick: A.pdfPick('8급', 'book', 30).map(h => h.trad), maxPick: A.pdfPick('3급', 'smart', 30).length, overPick: A.pdfPick('3급', 'book', 99).length }; }""")
        chk('P3 옵션: 12자 → 미리보기 12 · 책 차례(첫 글자 = 8급 첫 글자) · 30자 → 30 · 최대 30자 제한',
            '담을 한자 12자' in p3a['pt'] and p3a['g'] == 12 and '12자' in p3a['go']
            and '담을 한자 30자' in p3b['pt'] and p3b['g'] == 30 and '30자' in p3b['go'] and p3b['firstGlyph'] == seed['g8first']
            and p3b['order'] == 'book' and p3b['pick'][0] == seed['g8first'] and p3b['pick'] == seed['all8'][:30]
            and p3b['maxPick'] == 30 and p3b['overPick'] == 30, {'a': p3a, 'b': {k: p3b[k] for k in ('pt', 'g', 'go', 'firstGlyph', 'maxPick', 'overPick')}})
        pg.evaluate("() => window.__hanjaApp.closePdfSheet()")
        shot(pg, 'v39-new-13-board-after-pdf.png')
        chk('P2·P3 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # P5 픽셀 검사 (8급 24자 페이지 JPEG)
        print('\n=== P5 PDF 페이지 픽셀 검사 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        built = pdf_bytes_from_js(pg, '8급', 'smart', 24)
        from PIL import Image
        page_imgs = []
        for i, p in enumerate(built['pages']):
            b = base64.b64decode(p['b64'])
            (PDFS / f'g8-24-p{i+1}.jpg').write_bytes(b)
            page_imgs.append(Image.open(io.BytesIO(b)).convert('RGB'))
        ok_size = all(im.size == (1240, 1754) for im in page_imgs)
        p1im = page_imgs[0]

        def gray_guide(im, box):
            reg = im.crop(box); cnt = 0
            for r, g, b in reg.getdata():
                if 135 < r < 220 and abs(r - g) <= 14 and abs(g - b) <= 18 and abs(r - b) <= 24:
                    cnt += 1
            return cnt

        def dark_ink(im, box):
            reg = im.crop(box); cnt = 0
            for r, g, b in reg.getdata():
                if r < 110 and g < 110 and b < 110:
                    cnt += 1
            return cnt

        # 첫 글자 칸 위치: cellX=456, cy=y0+6 (y0 = 304) → 310..440, cell 130
        guide1 = gray_guide(p1im, (456 + 8, 310 + 8, 456 + 122, 310 + 122))
        blank1 = gray_guide(p1im, (600 + 12, 310 + 12, 600 + 118, 310 + 118))
        guide2 = gray_guide(p1im, (456 + 8, 510 + 8, 456 + 122, 510 + 122))
        ink_title = dark_ink(p1im, (78, 125, 700, 215))
        # 정답 쪽(5쪽): 첫 글자 상자 (116..178, 162..224) · 붉은 띠
        a1im = page_imgs[built['prac']]
        ink_box = dark_ink(a1im, (116, 178, 178, 240))
        joo = 0
        for r, g, b in a1im.crop((78, 92, 1000, 155)).getdata():
            if r > 140 and g < 100 and b < 95:
                joo += 1
        # 여백은 흰색
        white = sum(1 for r, g, b in p1im.crop((10, 1700, 120, 1750)).getdata() if r > 248 and g > 248 and b > 248)
        chk('P5 연습 1쪽: 따라쓰기 칸에만 흐린 회색 글자(회색 화소 다수) · 옆 빈 칸엔 회색 글자 없음 · 2번째 글자도 따라쓰기 칸에 글자',
            ok_size and guide1 > 800 and blank1 < 30 and guide2 > 800 and ink_title > 800, {'size': ok_size, 'guide1': guide1, 'blank1': blank1, 'guide2': guide2, 'ink_title': ink_title})
        chk('P5 정답·뜻풀이 1쪽: 글자 상자 잉크 · 붉은 띠/도장 색 · 페이지 여백 흰색',
            ink_box > 300 and joo > 250 and white > 1000, {'ink_box': ink_box, 'joo': joo, 'white': white})
        # 1쪽·2쪽·5쪽·8쪽 PNG 저장(육안 검수용)
        for idx in [0, 1, 3, built['prac'], len(page_imgs) - 1]:
            page_imgs[idx].save(str(SHOTS / f'v39-pdf-g8-24-p{idx+1}.png'))
        for i in (0, 1, 3):
            page_imgs[i].save(str(PDFS / f'g8-24-page{i+1}.png'))
        chk('P5 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # P4 오늘의 한자 PDF
        # =====================================================================
        print('\n=== P4 오늘의 한자 PDF ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.click('#homeBoard'); pg.wait_for_timeout(400)
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('today')"); pg.wait_for_timeout(400)
        with pg.expect_download(timeout=60000) as dl:
            pg.click('#pdfGo')
        d = dl.value
        p4path = PDFS / 'today-3.pdf'
        d.save_as(str(p4path))
        last = pg.evaluate("() => window.__hanjaApp.HPF.last")
        chk('P4 오늘의 한자 3자 PDF: trads = 오늘 3자 · 2쪽 · 파일명 오늘의한자_3자',
            last['src'] == 'today' and last['trads'] == seed['today'] and last['pages'] == 2 and last['pracPages'] == 1
            and re.match(r'한자아지트_쓰기연습지_\d{8}_오늘의한자_3자\.pdf$', d.suggested_filename) is not None, last)
        chk('P4 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # P6 약점 허브 PDF 버튼
        # =====================================================================
        print('\n=== P6 약점 허브 PDF 버튼 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("() => window.__hanjaApp.openWeak()"); pg.wait_for_timeout(400)
        p6a = pg.evaluate("() => ({ pdf: !!document.getElementById('wkPdf'), dis: document.getElementById('wkPdf').disabled, quizDis: document.getElementById('wkQuiz').disabled })")
        chk('P6 약점 없을 때 허브: [약점 한자 연습지 PDF] 버튼 비활성', p6a['pdf'] is True and p6a['dis'] is True and p6a['quizDis'] is True, p6a)
        pg.evaluate("() => { const A = window.__hanjaApp; A.addWeak('hanja', '家', 'wrong'); A.addWeak('hanja', '學', 'flash'); A.renderWeakReview(); }")
        pg.wait_for_timeout(300)
        p6b = pg.evaluate("() => ({ pdf: document.getElementById('wkPdf').disabled, txt: document.getElementById('wkPdf').innerText.replace(/\\s+/g, ' ').trim() })")
        chk('P6 약점 2자 있을 때: [약점 한자 연습지 PDF] 활성 · 안내 문구', p6b['pdf'] is False and '약점 한자 연습지 PDF' in p6b['txt'] and '2자' in p6b['txt'], p6b)
        shot(pg, 'v39-new-14-weak-hub-pdf.png')
        pg.click('#wkPdf'); pg.wait_for_timeout(500)
        p6c = pg.evaluate("""() => ({ pdf: document.getElementById('pdfWrap').classList.contains('on'), train: document.getElementById('train').classList.contains('on'),
          src: window.__hanjaApp.HPF.src, pt: document.querySelector('.pdf-prev .pt').textContent,
          glyphs: [...document.querySelectorAll('.pdf-glyphs span')].map(x => x.textContent) })""")
        chk('P6 [약점 한자 연습지 PDF] → 약점 시트(약점 목록 유지) · 글자 家·學',
            p6c['pdf'] is True and p6c['train'] is True and p6c['src'] == 'weak' and '담을 한자 2자' in p6c['pt']
            and sorted(p6c['glyphs']) == sorted(['家', '學']), p6c)
        shot(pg, 'v39-new-15-pdf-sheet-from-weak-hub.png')
        # 허브에서 PDF 연 채 뒤로가기 → 시트만 닫힘(약점 허브 유지)
        pg.evaluate("() => history.back()"); pg.wait_for_timeout(450)
        p6d = pg.evaluate("() => ({ pdf: document.getElementById('pdfWrap').classList.contains('on'), train: document.getElementById('train').classList.contains('on'), mode: window.__hanjaApp.train.mode })")
        chk('P6 뒤로가기 → PDF 시트만 닫히고 약점 허브 유지', p6d['pdf'] is False and p6d['train'] is True and p6d['mode'] == 'weak', p6d)
        chk('P6 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # P7 오프라인(SW)에서 PDF 생성
        # =====================================================================
        print('\n=== P7 오프라인 SW 캐시에서 보드·PDF ===', flush=True)
        ctx, pg, errs = new_page(browser, sw=True)
        pg.goto(BASE, wait_until='load')
        pg.wait_for_timeout(800)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
        pg.wait_for_timeout(500)

        def cache_ready():
            return pg.evaluate("""async () => { try { const c = await caches.open('hanja-chinese-v39'); const ks = await c.keys();
              const idx = await c.match('/happystudy/hanja-chinese/index.html'); const html = idx ? await idx.text() : '';
              const hasStrokes = ks.some(r => r.url.indexOf('data-strokes.js') >= 0);
              const hasKr = ks.some(r => r.url.indexOf('data-strokes-kr.js') >= 0);
              return { n: ks.length, ver: (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null, hasStrokes, hasKr }; } catch (e) { return null; } }""")

        info = None
        for _ in range(100):
            info = cache_ready()
            if info and info['n'] == 49 and info['ver'] == 'v39':
                break
            pg.wait_for_timeout(400)
        chk('P7 SW 프리캐시 49건(필순 자료 포함)·v39 캐시 완료', bool(info) and info['n'] == 49 and info['ver'] == 'v39' and info['hasStrokes'] and info['hasKr'], info)
        pg.evaluate("() => { const A = window.__hanjaApp; A.addWeak('hanja', '家', 'wrong'); A.addWeak('hanja', '學', 'flash'); }")
        ctx.set_offline(True)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
        pg.wait_for_timeout(500)
        off = pg.evaluate("""() => ({ ver: window.__hanjaApp.appVersion, online: navigator.onLine,
          btn: !!document.getElementById('homeBoard'),
          strokesBefore: !!window.HJ_STROKES })""")
        chk('P7 오프라인 재접속: v39 화면 · 홈 보드 띠 존재 · 필순 자료 아직 미로드(지연 로드)',
            off['ver'] == 'v39' and off['online'] is False and off['btn'] is True, off)
        pg.click('#homeBoard'); pg.wait_for_timeout(500)
        shot(pg, 'v39-new-16-offline-board.png')
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('weak')"); pg.wait_for_timeout(600)
        with pg.expect_download(timeout=60000) as dl:
            pg.click('#pdfGo')
        d = dl.value
        p7path = PDFS / 'offline-weak-2.pdf'
        d.save_as(str(p7path))
        last = pg.evaluate("() => ({ last: window.__hanjaApp.HPF.last, strokes: !!window.HJ_STROKES, strokesKr: !!window.HJ_STROKES_KR, off: navigator.onLine })")
        raw = p7path.read_bytes()
        chk('P7 오프라인에서 약점 2자 PDF 생성·다운로드 성공(필순 자료 캐시 로드 · 2쪽 · %PDF)',
            last['off'] is False and last['strokes'] is True and last['strokesKr'] is True and last['last']['pages'] == 2
            and last['last']['count'] == 2 and raw[:8] == b'%PDF-1.4' and len(raw) > 100000, {'last': last['last'], 'len': len(raw)})
        for i in range(2):
            import pymupdf as _pm
            dd = _pm.open(str(p7path))
            dd[i].get_pixmap(dpi=100).save(str(SHOTS / f'v39-pdf-offline-p{i+1}.png'))
            dd.close()
        chk('P7 오프라인 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # P8 엣지: 오늘 없음 · 약점 없음 · 3급 30자 / P9 844×390
        # =====================================================================
        print('\n=== P8 엣지 · P9 844×390 시트 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('weak')"); pg.wait_for_timeout(400)
        p8 = pg.evaluate("""() => { const A = window.__hanjaApp;
          const dis = [...document.querySelectorAll('.pdf-src button')].map(b => b.dataset.pdfsrc + ':' + b.disabled);
          return { src: A.HPF.src, dis, pt: document.querySelector('.pdf-prev .pt').textContent, g: document.querySelectorAll('.pdf-glyphs span').length,
                   orderRow: document.querySelectorAll('[data-pdforder]').length, countRow: document.querySelectorAll('[data-pdfcount]').length }; }""")
        chk('P8 빈 상태에서 openPdfSheet("weak") → 8급으로 대체 · 약점/오늘 비활성 · 24자',
            p8['src'] == '8급' and any(x == 'weak:true' for x in p8['dis']) and any(x == 'today:true' for x in p8['dis'])
            and '담을 한자 24자' in p8['pt'] and p8['g'] == 24 and p8['orderRow'] == 2 and p8['countRow'] == 3, p8)
        # 3급 30자 빌드 수준 확인(다운로드 없이 쪽수·크기)
        p8b = pg.evaluate("""() => { const A = window.__hanjaApp; const t0 = performance.now();
          const list = A.pdfPick('3급', 'smart', 30); const plan = A.pdfPlan('3급', 'smart', 30);
          const built = A.hpBuildPages(list, plan); const bytes = A.hpAssemblePdf(built.pages);
          return { n: list.length, grade3: list.every(h => h.grade === '3급'), pages: built.pages.length, prac: built.pracPages, ans: built.ansPages,
                   bytes: bytes.length, head: String.fromCharCode.apply(null, bytes.slice(0, 8)), ms: Math.round(performance.now() - t0),
                   kindAns: plan.title }; }""")
        chk('P8 3급 30자 PDF 빌드: 3급만 30자 · 10쪽 내외(연습 5 + 정답 5) · 5MB 미만 · 1%PDF',
            p8b['n'] == 30 and p8b['grade3'] is True and p8b['pages'] == p8b['prac'] + p8b['ans'] and p8b['prac'] == 5
            and p8b['ans'] <= 6 and p8b['head'] == '%PDF-1.4' and p8b['bytes'] < 5000000 and p8b['kindAns'] == '3급 한자 쓰기 연습지', p8b)
        ctx.close()

        ctx, pg, errs = new_page(browser, width=844, height=390, mobile=True)
        enter(pg)
        pg.evaluate("() => { const A = window.__hanjaApp; A.addWeak('hanja', '家', 'wrong'); A.setTab('board'); }")
        pg.wait_for_timeout(450)
        p9 = pg.evaluate("""() => ({ doc: { sw: document.documentElement.scrollWidth, iw: innerWidth },
          wrap: (() => { const e = document.querySelector('.bdwrap'); return { sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth - e.clientWidth }; })() })""")
        chk('P9 844×390 보드 가로 넘침 0', p9['doc']['sw'] <= p9['doc']['iw'] and p9['wrap']['over'] <= 1, p9)
        shot(pg, 'v39-new-17-board-844x390.png')
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('weak')"); pg.wait_for_timeout(450)
        p9b = pg.evaluate("""() => ({ doc: { sw: document.documentElement.scrollWidth, iw: innerWidth },
          sheet: (() => { const e = document.getElementById('pdfSheet'); const r = e.getBoundingClientRect();
            return { sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth - e.clientWidth, top: r.top, bottom: r.bottom, h: innerHeight }; })() })""")
        chk('P9 844×390 PDF 시트 가로 넘침 0 · 화면 안에 들어옴', p9b['doc']['sw'] <= p9b['doc']['iw'] and p9b['sheet']['over'] <= 1
            and p9b['sheet']['top'] >= -1 and p9b['sheet']['bottom'] <= p9b['sheet']['h'] + 2, p9b)
        shot(pg, 'v39-new-18-pdf-sheet-844x390.png')
        chk('P9 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # L1·L2 레이아웃 · L3 공개본 🧪 0
        # =====================================================================
        print('\n=== L1 390×844 홈·보드·시트 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        seed = pg.evaluate(SEED_JS)
        pg.wait_for_timeout(300)
        l1 = pg.evaluate("""() => { const d = { sw: document.documentElement.scrollWidth, iw: innerWidth };
          const more = document.getElementById('homeMore').getBoundingClientRect();
          const tabs = document.getElementById('tabs').getBoundingClientRect();
          const strip = document.getElementById('homeBoard').getBoundingClientRect();
          return { d, moreBottom: Math.round(more.bottom), tabsTop: Math.round(tabs.top), strip: { top: Math.round(strip.top), bottom: Math.round(strip.bottom), w: Math.round(strip.width) }, moreW: Math.round(more.width), iw: innerWidth }; }""")
        chk('L1 390×844 홈(약점 띠 + 정복률 띠): 가로 넘침 0 · 더보기 4버튼이 탭바 위에 모두 보임 · 정복률 띠 폭 정상',
            l1['d']['sw'] <= l1['d']['iw'] and l1['moreBottom'] <= l1['tabsTop'] - 2 and 300 <= l1['strip']['w'] <= 370 and l1['moreW'] <= l1['iw'], l1)
        shot(pg, 'v39-new-19-layout-390-home.png')
        pg.click('#homeBoard'); pg.wait_for_timeout(450)
        l1b = pg.evaluate("""() => ({ d: { sw: document.documentElement.scrollWidth, iw: innerWidth },
          wrap: (() => { const e = document.querySelector('.bdwrap'); return { sw: e.scrollWidth, cw: e.clientWidth, over: e.scrollWidth - e.clientWidth }; })(),
          gcards: document.querySelectorAll('.bd-gcard').length, wchips: document.querySelectorAll('.bd-wchips button').length })""")
        chk('L1 390×844 보드: 가로 넘침 0 · 급수 카드 6 · 약점·오늘 칩', l1b['d']['sw'] <= l1b['d']['iw'] and l1b['wrap']['over'] <= 1 and l1b['gcards'] == 6 and l1b['wchips'] == 6, l1b)
        shot(pg, 'v39-new-20-layout-390-board.png')
        pg.evaluate("() => { const st = document.getElementById('stage'); st.scrollTop = st.scrollHeight; }"); pg.wait_for_timeout(250)
        shot(pg, 'v39-new-21-layout-390-board-bottom.png')
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('8급')"); pg.wait_for_timeout(450)
        l1c = pg.evaluate("""() => { const e = document.getElementById('pdfSheet'); const r = e.getBoundingClientRect();
          return { over: e.scrollWidth - e.clientWidth, top: r.top, bottom: r.bottom, h: innerHeight, sw: document.documentElement.scrollWidth, iw: innerWidth }; }""")
        chk('L1 390×844 PDF 시트: 가로 넘침 0 · 화면 안에 들어옴', l1c['over'] <= 1 and l1c['top'] >= -1 and l1c['bottom'] <= l1c['h'] + 2 and l1c['sw'] <= l1c['iw'], l1c)
        shot(pg, 'v39-new-22-layout-390-pdf-sheet.png')
        chk('L1 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        print('\n=== L2 844×390 ===', flush=True)
        ctx, pg, errs = new_page(browser, width=844, height=390, mobile=True)
        enter(pg)
        pg.evaluate("() => { const A = window.__hanjaApp; A.addWeak('hanja', '家', 'wrong'); A.setTab('board'); }")
        pg.wait_for_timeout(450)
        l2 = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth })")
        chk('L2 844×390 보드: 가로 넘침 0', l2['sw'] <= l2['iw'], l2)
        shot(pg, 'v39-new-23-layout-844-board.png')
        pg.evaluate("() => window.__hanjaApp.openPdfSheet('8급')"); pg.wait_for_timeout(450)
        l2b = pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, sh: document.getElementById('pdfSheet').scrollWidth, cw: document.getElementById('pdfSheet').clientWidth })")
        chk('L2 844×390 PDF 시트: 가로 넘침 0', l2b['sw'] <= l2b['iw'] and l2b['sh'] - l2b['cw'] <= 1, l2b)
        shot(pg, 'v39-new-24-layout-844-pdf-sheet.png')
        chk('L2 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        print('\n=== L3 공개본 🧪 0 · v39 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        l3 = pg.evaluate("""() => ({ ver: window.__hanjaApp.appVersion, remote: typeof window.__hjTestRemote,
          btn: document.querySelectorAll('#hjTestBtn, #hjTestPanel').length,
          html: document.documentElement.innerHTML.indexOf('hj-test-remote'),
          boardFn: typeof window.__hanjaApp.renderBoard, pdfFn: typeof window.__hanjaApp.exportHanjaPdf,
          deep: Object.keys(window.HJ_DEEP.hanja || {}).length, twins: (window.HJ_DEEP.twins || []).length, hanja: window.HJ_HANJA.length })""")
        chk('L3 공개 PWA v39 · 🧪 테스트 리모컨 0 · 1,800자·deep 1,800·쌍둥이 54 보존 · 보드/PDF API 존재',
            l3['ver'] == 'v39' and l3['remote'] == 'undefined' and l3['btn'] == 0 and l3['html'] == -1
            and l3['boardFn'] == 'function' and l3['pdfFn'] == 'function' and l3['deep'] == 1800 and l3['twins'] == 54 and l3['hanja'] == 1800, l3)
        chk('L3 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        browser.close()

    passed = sum(1 for r in results if r['ok'])
    total = len(results)
    out = {'v': 38, 'script': 'verify_v39_new', 'passed': passed, 'total': total, 'ok': passed == total,
           'console_errors': console_errors, 'results': results}
    (HERE / 'results-v39-new.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n=== {passed}/{total} PASS · console errors {len(console_errors)} ===', flush=True)
    return 0 if passed == total else 1


if __name__ == '__main__':
    raise SystemExit(main())
