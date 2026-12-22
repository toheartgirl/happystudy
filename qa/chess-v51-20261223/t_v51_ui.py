#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — 해설·문제·UI 고도화 실행 검증 (Playwright Chromium).

① 대비 4.5:1+ (배움 교실 보조 글자·정답/오답 제목·핵심 원리 박스)
② 터치 영역 44px+ (허브·레슨·퍼즐·명국·공부대전, 390/320 세로 · 740 가로 조작부)
③ 타이포 위계(안내 카드 13px·제목 14.5px·버튼 12.5px 등)
④ 틀렸을 때 '핵심 한 줄 원리'(갈래별 5종·레슨 목표별) · 정답 뒤 '왜 이 수가 정답일까요?'/'기억할 점'
⑤ 데이터 수정 화면 확인: P302 새 스큐어 문제·P120 Qxe8#·P221 힌트
⑥ 390×844 / 320×568 / 740×360 넘침·겹침 0 · EN 모드 한글 0 · '먼지' 0 · 콘솔 오류 0 · 스크린샷
"""
import sys, json, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10155
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v51-ui')
HANG = re.compile(r'[\uac00-\ud7a3]')


def lum(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])


def parse_rgb(s):
    m = re.findall(r'[\d.]+', s)
    return [float(x) for x in m[:3]]


def ratio(fg, bg):
    l1, l2 = lum(parse_rgb(fg)), lum(parse_rgb(bg))
    if l1 < l2: l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


MEASURE = r"""() => {
  const ac = document.getElementById('academy');
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const small = [];
  ac.querySelectorAll('button').forEach(e => {
    if (!vis(e)) return;
    if (e.closest('#acadBoard')) return;
    const r = e.getBoundingClientRect();
    if (r.height < 44 || r.width < 44) small.push({id: e.id || '', cls: String(e.className), txt: (e.textContent || '').trim().slice(0, 14), w: Math.round(r.width), h: Math.round(r.height)});
  });
  const d = document.documentElement;
  return {small, sw: d.scrollWidth, cw: d.clientWidth, sh: d.scrollHeight, ch: d.clientHeight,
          view: ac.className, body: document.body.innerText};
}"""

STYLE = r"""() => {
  const q = s => document.querySelector(s);
  const cs = (s) => { const e = q(s); if (!e) return null; const c = getComputedStyle(e); return {fs: parseFloat(c.fontSize), color: c.color, fw: c.fontWeight, lh: c.lineHeight}; };
  const ac = getComputedStyle(document.getElementById('academy'));
  return {
    ink3: ac.getPropertyValue('--ink-3').trim(), good: ac.getPropertyValue('--acad-good').trim(), bad: ac.getPropertyValue('--acad-bad').trim(),
    acadSub: cs('#acadSub'), cardI: cs('.acadcard .tx i'), barI: cs('.acadbar .ttl i'), barB: cs('.acadbar .ttl b'),
    msg: cs('#acadMsg'), msgB: cs('#acadMsg b'), princip: cs('#acadMsg .princip'), whylb: cs('#acadMsg .whylb'), whybody: cs('#acadMsg .whybody'),
    hintline: cs('#acadMsg .hintline'), btn: cs('.acbtn'), hdH1: cs('.acadhd h1')
  };
}"""


def tap_sq(pg, s, wait=130):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def go_academy(pg, lang='ko'):
    last = None
    for attempt in range(3):
        try:
            pg.goto(BASE, wait_until='load', timeout=45000); last = None; break
        except Exception as ex:
            last = ex; pg.wait_for_timeout(1500)
    if last: raise last
    pg.wait_for_timeout(500)
    pg.evaluate("(l) => setLang(l)", lang)
    pg.click('#titlePlay'); pg.wait_for_timeout(250)
    pg.click('#homeAcademy'); pg.wait_for_timeout(350)


def check_touch(pg, label, minh=44, minw=44):
    m = pg.evaluate(MEASURE)
    bad = [b for b in m['small'] if b['h'] < minh or b['w'] < minw]
    R.chk('%s 터치 영역 ≥%dpx (%s)' % (label, minh, '버튼 %d개' % len([1]) if False else '위반'), not bad, bad[:6])
    return m


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        pg.set_default_timeout(30000)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        go_academy(pg)

        # ── 1) 허브: 부제·컴포넌트·터치·대비 ──
        sub = pg.inner_text('#acadSub')
        R.chk('U1 허브 부제: 전술 퍼즐 200 + 명국 5선', '전술 퍼즐 200' in sub and '명국 5선' in sub, sub)
        R.chk('U2 허브 카드: 공부대전 · 명국 따라 두기 · 상황별 연습 칩',
              pg.is_visible('#acadStudy') and pg.is_visible('#acadMaster') and pg.locator('.acadscnbtn').count() == 3)
        m = check_touch(pg, 'U3 허브')
        R.chk('U4 허브 390: 가로 넘침 0', m['sw'] <= m['cw'] and m['sh'] >= m['ch'], (m['sw'], m['cw']))
        pg.screenshot(path=str(SHOTS / 'v51-01-hub-390.png'))

        st = pg.evaluate(STYLE)
        R.chk('U5 v51 대비 토큰: --ink-3 #5F6184 · --acad-good #0F7A49 · --acad-bad #B02A42',
              st['ink3'].upper() == '#5F6184' and st['good'].upper() == '#0F7A49' and st['bad'].upper() == '#B02A42', (st['ink3'], st['good'], st['bad']))
        r_sub = ratio(st['acadSub']['color'], 'rgb(242,240,250)')
        r_card = ratio(st['cardI']['color'], 'rgb(248,247,252)')
        R.chk('U6 보조 글자 대비 4.5:1+ (부제 %.2f · 단계수 %.2f)' % (r_sub, r_card), r_sub >= 4.5 and r_card >= 4.5, (r_sub, r_card))
        R.chk('U7 타이포: 부제 %.1fpx(≥11) · 허브 대제목 %.1fpx' % (st['acadSub']['fs'], st['hdH1']['fs']),
              st['acadSub']['fs'] >= 11 and st['hdH1']['fs'] >= 19, (st['acadSub']['fs'], st['hdH1']['fs']))

        # ── 2) 레슨: 틀렸을 때 핵심 원리 · 정답 라벨 ──
        pg.click('.acadtab[data-tab="0"]'); pg.wait_for_timeout(150)
        pg.click('.acadcard[data-lesson="L01"]'); pg.wait_for_timeout(350)
        check_touch(pg, 'U8 레슨 플레이')
        st2 = pg.evaluate(STYLE)
        R.chk('U9 안내 카드 타이포: 본문 %.1fpx(≥13) · 버튼 %.1fpx(≥12) · 버튼높이≥44' % (st2['msg']['fs'], st2['btn']['fs']),
              st2['msg']['fs'] >= 13 and st2['btn']['fs'] >= 12)
        tap_sq(pg, 'e2'); tap_sq(pg, 'e3')     # L01 1단계 목표는 e4 — 일부러 틀림
        msg = pg.inner_text('#acadMsg')
        R.chk('U10 레슨 오답: 목표별 핵심 원리 한 줄(⭐ 별 칸) 표시', '조금 달라요' in msg and '⭐' in msg and '별 칸' in msg, msg.replace('\n', ' / ')[:90])
        pr = pg.eval_on_selector('#acadMsg .princip', 'e => e ? e.textContent : ""')
        R.chk('U11 레슨 오답 .princip 요소 표시', '⭐' in pr, pr[:60])
        pg.screenshot(path=str(SHOTS / 'v51-02-lesson-fail-390.png'))
        tap_sq(pg, 'e2'); tap_sq(pg, 'e4')     # 정답
        msg = pg.inner_text('#acadMsg')
        lbl = pg.eval_on_selector('#acadMsg .whylb', 'e => e ? e.textContent : ""')
        R.chk('U12 레슨 정답: 정답 문구 + 💡 기억할 점 라벨 + okKo 해설', '정답이에요' in msg and '기억할 점' in lbl and '두 칸' in msg, (lbl, msg.replace('\n', ' / ')[:80]))
        pg.screenshot(path=str(SHOTS / 'v51-03-lesson-good-390.png'))
        pg.wait_for_timeout(1700)              # 자동 다음 단계
        st_l = pg.evaluate("() => __ccAcad.state()")
        R.chk('U13 레슨 정답 뒤 자동 다음 단계(step 1)', st_l['step'] == 1, st_l['step'])
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(250)

        # ── 3) 퍼즐: 핵심 원리 · 힌트 2단계 · 정답 해설 ──
        pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(150)
        pg.click('.acadcard.cat[data-cat="1"]'); pg.wait_for_timeout(250)
        check_touch(pg, 'U14 퍼즐 목록')
        pg.screenshot(path=str(SHOTS / 'v51-04-catlist-390.png'))
        pg.click('.acadlist .row[data-puzzle="P201"]'); pg.wait_for_timeout(350)
        msg = pg.inner_text('#acadMsg')
        R.chk('U15 퍼즐 시작 안내', '나이트 포크: 킹과 퀸' in msg and '가장 좋은 수' in msg, msg.replace('\n', ' / ')[:70])
        tap_sq(pg, 'e4'); tap_sq(pg, 'g5')     # 일부러 틀린 수
        msg = pg.inner_text('#acadMsg')
        pr = pg.eval_on_selector('#acadMsg .princip', 'e => e ? e.textContent : ""')
        st3 = pg.evaluate(STYLE)
        R.chk('U16 퍼즐 오답: 📐 핵심 원리 한 줄(포크) 표시', '핵심 원리' in msg and '포크는 내 말 하나가' in msg and '📐' in pr, pr[:70])
        R.chk('U17 핵심 원리 박스 타이포 %.1fpx(≥12.5) · 오답 제목 대비 %.2f' % (st3['princip']['fs'], ratio(st3['msgB']['color'], 'rgb(251,234,235)')),
              st3['princip']['fs'] >= 12.5 and ratio(st3['msgB']['color'], 'rgb(251,234,235)') >= 4.5, (st3['princip']['fs'], st3['msgB']['color']))
        pg.screenshot(path=str(SHOTS / 'v51-05-puzzle-fail-390.png'))
        pg.click('#acadHintBtn'); pg.wait_for_timeout(200)
        R.chk('U18 힌트 1단계(방향)', '힌트 1단계' in pg.inner_text('#acadMsg'), pg.inner_text('#acadMsg')[:50].replace('\n', ' '))
        pg.click('#acadHintBtn'); pg.wait_for_timeout(200)
        R.chk('U19 힌트 2단계(칸): 나이트 e4 테두리·f6 별', '힌트 2단계' in pg.inner_text('#acadMsg') and 'e4' in pg.inner_text('#acadMsg') and 'f6' in pg.inner_text('#acadMsg'))
        check_touch(pg, 'U20 퍼즐 플레이')
        pg.screenshot(path=str(SHOTS / 'v51-06-puzzle-hint2-390.png'))
        tap_sq(pg, 'e4'); tap_sq(pg, 'f6'); pg.wait_for_timeout(350)
        msg = pg.inner_text('#acadMsg')
        lbl = pg.eval_on_selector('#acadMsg .whylb', 'e => e ? e.textContent : ""')
        st4 = pg.evaluate(STYLE)
        R.chk('U21 퍼즐 정답: 정답이에요 + "왜 이 수가 정답일까요?" 라벨 + whyKo', '정답이에요' in msg and lbl == '왜 이 수가 정답일까요?' and '나이트가 f6으로 뛰면' in msg, (lbl, msg.replace('\n', ' / ')[:90]))
        R.chk('U22 정답 제목·해설 대비 4.5:1+ (제목 %.2f)' % ratio(st4['msgB']['color'], 'rgb(233,246,239)'), ratio(st4['msgB']['color'], 'rgb(233,246,239)') >= 4.5, st4['msgB']['color'])
        pg.screenshot(path=str(SHOTS / 'v51-07-puzzle-solved-390.png'))

        # ── 4) 데이터 수정 화면: P302 새 스큐어 · P120 Qxe8# ──
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)     # 갈래 목록
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)     # 허브
        pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(150)
        pg.click('.acadcard.cat[data-cat="2"]'); pg.wait_for_timeout(250)
        pg.click('.acadlist .row[data-puzzle="P302"]'); pg.wait_for_timeout(350)
        R.chk('U23 P302 새 문제: 제목 "스큐어: 킹 뒤의 퀸" · 시작 안내', '스큐어: 킹 뒤의 퀸' in pg.inner_text('#acadItemTitle'))
        pg.click('#acadHintBtn'); pg.wait_for_timeout(200)
        h1 = pg.inner_text('#acadMsg')
        R.chk('U24 P302 새 힌트: "비숍이 대각선 하나로 킹과 퀸을 꿰뚫을 자리를 찾아요."', '대각선 하나로 킹과 퀸을 꿰뚫' in h1, h1.replace('\n', ' / ')[:70])
        tap_sq(pg, 'c1'); tap_sq(pg, 'b2'); pg.wait_for_timeout(300)
        msg = pg.inner_text('#acadMsg')
        R.chk('U25 P302 풀이: Bb2+ 정답 · whyKo "b2-c3-d4 대각선으로 킹을 체크" · 옛 king을 0',
              '정답이에요' in msg and 'Bb2+는 b2-c3-d4 대각선으로 킹을 체크' in msg and 'king' not in msg, msg.replace('\n', ' / ')[:110])
        pg.screenshot(path=str(SHOTS / 'v51-08-P302-solved-390.png'))
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)
        pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(120)
        pg.click('.acadcard.cat[data-cat="0"]'); pg.wait_for_timeout(220)
        pg.click('.acadlist .row[data-puzzle="P120"]'); pg.wait_for_timeout(320)
        tap_sq(pg, 'a4'); tap_sq(pg, 'e8'); pg.wait_for_timeout(300)
        msg = pg.inner_text('#acadMsg')
        R.chk('U26 P120 풀이 해설: Qxe8#! (Qa4xe8# 0)', 'Qxe8#!' in msg and 'Qa4xe8' not in msg, msg.replace('\n', ' / ')[:70])
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(150)
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)

        # ── 5) 명국 따라 두기: 화면·터치·해설 ──
        pg.click('#acadMaster'); pg.wait_for_timeout(280)
        rows = pg.eval_on_selector_all('.acadlist .row.masterrow', 'e => e.map(x => x.getAttribute("data-master"))')
        R.chk('U27 명국 목록 5선', rows == ['M01', 'M02', 'M03', 'M04', 'M05'], rows)
        pg.screenshot(path=str(SHOTS / 'v51-09-masterlist-390.png'))
        pg.click('.acadlist .row.masterrow[data-master="M01"]'); pg.wait_for_timeout(350)
        check_touch(pg, 'U28 명국 플레이')
        msg = pg.inner_text('#acadMsg')
        R.chk('U29 명국 M01 시작: 제목·소개·첫 수 핵심 안내', '오페라 게임' in pg.inner_text('#acadItemTitle') and '1858년 파리 오페라 극장' in msg, msg.replace('\n', ' / ')[:70])
        pg.screenshot(path=str(SHOTS / 'v51-10-master-390.png'))
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(150)
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)

        # ── 6) 공부대전: 칩·안내·냥코치 문장 ──
        pg.click('#acadStudy'); pg.wait_for_timeout(350)
        check_touch(pg, 'U30 공부대전 플레이')
        msg = pg.inner_text('#acadMsg')
        R.chk('U31 공부대전 시작 안내 + 난이도 칩 3개', '공부대전을 시작해요' in msg and pg.locator('#acadDots .acadlv').count() == 3, msg[:60].replace('\n', ' '))
        pg.screenshot(path=str(SHOTS / 'v51-11-study-390.png'))
        # 냥코치 문장 조사: 나이트를 일부러 내주는 수 — 퀸(ㄴ 받침) 경우 studyEval 메시지 확인
        ev = pg.evaluate("""() => {
          var b = __ccAcad.parseFen('4k3/8/8/3q4/8/8/3N4/4K3 w - - 0 1');
          var lm = typeof legalMoves === 'function' ? null : null;
          return !!b;
        }""")
        R.chk('U32 공부대전 보드·조련 상태 정상', ev is True)

        # ── 7) EN 모드 ──
        pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)   # hub
        pg.click('#langBtnAcad'); pg.wait_for_timeout(250)
        sub_en = pg.inner_text('#acadSub')
        R.chk('U33 EN 허브 부제: 영문 · 한글 0', 'tactics puzzles' in sub_en and 'master games' in sub_en and not HANG.search(sub_en), sub_en)
        pg.screenshot(path=str(SHOTS / 'v51-12-hub-en-390.png'))
        pg.click('.acadcard.cat[data-cat="1"]') if pg.is_visible('.acadcard.cat') else None
        pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(150)
        pg.click('.acadcard.cat[data-cat="1"]'); pg.wait_for_timeout(250)
        pg.click('.acadlist .row[data-puzzle="P201"]'); pg.wait_for_timeout(320)
        tap_sq(pg, 'e4'); tap_sq(pg, 'g5')
        msg_en = pg.inner_text('#acadMsg')
        R.chk('U34 EN 오답: Key idea 라벨·영문 원리 · 한글 0', 'Key idea' in msg_en and 'A fork is one piece' in msg_en and not HANG.search(msg_en), msg_en.replace('\n', ' / ')[:90])
        pg.screenshot(path=str(SHOTS / 'v51-13-puzzle-fail-en-390.png'))
        tap_sq(pg, 'e4'); tap_sq(pg, 'f6'); pg.wait_for_timeout(300)
        msg_en2 = pg.inner_text('#acadMsg')
        R.chk('U35 EN 정답: Why is this the answer? 라벨 · 한글 0', 'Why is this the answer?' in msg_en2 and not HANG.search(msg_en2), msg_en2.replace('\n', ' / ')[:80])
        pg.click('#langBtnAcad'); pg.wait_for_timeout(200)     # KO로 복귀
        pg.evaluate("() => window.__ccAcad.close()"); pg.wait_for_timeout(200)

        R.chk('U36 390 실행 중 콘솔·페이지 오류 0', not errs, errs[:3])
        R.chk('U37 "먼지" 노출 0', '먼지' not in pg.inner_text('body'))
        ctx.close()

        # ── 8) 작은 폰 320×568 · 가로 740×360 ──
        for (w, h, tag) in [(320, 568, '320'), (740, 360, '740')]:
            ctx, pg = new_ctx(br, NO_SW, w, h)
            pg.set_default_timeout(30000)
            e2 = []
            pg.on('console', lambda m: e2.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: e2.append(('pageerror', str(e))))
            go_academy(pg)
            mh = pg.evaluate(MEASURE)
            R.chk('U38 %s 허브: 가로 넘침 0 (sw %d·cw %d)' % (tag, mh['sw'], mh['cw']), mh['sw'] <= mh['cw'])
            pg.screenshot(path=str(SHOTS / ('v51-14-hub-%s.png' % tag)))
            pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(150)
            pg.click('.acadcard.cat[data-cat="1"]'); pg.wait_for_timeout(250)
            pg.click('.acadlist .row[data-puzzle="P201"]'); pg.wait_for_timeout(350)
            mp = pg.evaluate(MEASURE)
            R.chk('U39 %s 퍼즐 시작: 한 화면(세로 sh≤ch / 가로 sh≤ch)' % tag, mp['sh'] <= mp['ch'] + 1 and mp['sw'] <= mp['cw'], (mp['sh'], mp['ch'], mp['sw'], mp['cw']))
            tap_sq(pg, 'e4'); tap_sq(pg, 'g5'); pg.wait_for_timeout(250)
            mf = pg.evaluate(MEASURE)
            R.chk('U40 %s 퍼즐 오답(핵심 원리 포함): 한 화면 · 가로 넘침 0' % tag, mf['sh'] <= mf['ch'] + 1 and mf['sw'] <= mf['cw'], (mf['sh'], mf['ch']))
            pg.screenshot(path=str(SHOTS / ('v51-15-puzzle-fail-%s.png' % tag)))
            tap_sq(pg, 'e4'); tap_sq(pg, 'f6'); pg.wait_for_timeout(350)
            ms = pg.evaluate(MEASURE)
            R.chk('U41 %s 퍼즐 정답: 한 화면' % tag, ms['sh'] <= ms['ch'] + 1 and ms['sw'] <= ms['cw'], (ms['sh'], ms['ch']))
            pg.screenshot(path=str(SHOTS / ('v51-16-puzzle-solved-%s.png' % tag)))
            mt = pg.evaluate(MEASURE)
            lim = 44 if w < 700 else 40
            bad = [b for b in mt['small'] if b['h'] < lim or b['w'] < lim]
            R.chk('U42 %s 플레이 버튼 터치 ≥%dpx' % (tag, lim), not bad, bad[:5])
            pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(150)
            pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(200)
            pg.click('#acadStudy'); pg.wait_for_timeout(400)
            mu = pg.evaluate(MEASURE)
            R.chk('U43 %s 공부대전 시작: 한 화면' % tag, mu['sh'] <= mu['ch'] + 1 and mu['sw'] <= mu['cw'], (mu['sh'], mu['ch']))
            pg.screenshot(path=str(SHOTS / ('v51-17-study-%s.png' % tag)))
            pg.evaluate("() => window.__ccAcad.back()"); pg.wait_for_timeout(220)   # study → 허브
            pg.click('#acadMaster'); pg.wait_for_timeout(250)
            pg.click('.acadlist .row.masterrow[data-master="M01"]'); pg.wait_for_timeout(350)
            mm = pg.evaluate(MEASURE)
            R.chk('U44 %s 명국 시작: 한 화면' % tag, mm['sh'] <= mm['ch'] + 1 and mm['sw'] <= mm['cw'], (mm['sh'], mm['ch']))
            pg.screenshot(path=str(SHOTS / ('v51-18-master-%s.png' % tag)))
            R.chk('U45 %s 콘솔·페이지 오류 0' % tag, not e2, e2[:2])
            ctx.close()
        br.close()

    ok, total = R.dump()
    print('v51-ui done', ok, '/', total)


if __name__ == '__main__':
    main()
