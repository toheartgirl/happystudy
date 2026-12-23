#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v53 — R52-01 검증: 오답/정답 피드백으로 체스판 크기·좌표가 변하지 않는가.

  · 320×568 · 360×640 · 390×844 세 해상도
  · 배움 교실 P302(핀 & 스큐어) · 대표 퍼즐 P201(포크) · P101(백랭크 메이트)
  · 레슨 L01 · 명국 M02(4수 체크메이트 함정 — 핵심 수에서 오답→정정) · 공부대전 · EN P302
  · 초기 → 오답 → 정정 각 단계의 칸 너비(w)·c1 좌표(x,y) 실측, 변화 0~2px 이내
  · 문서 가로/세로 넘침 0 · 안내 카드 내용이 스크롤 없이 다 보임 · 콘솔·페이지 오류 0
"""
import sys, json, re
sys.path.insert(0, '/workspace/work/happystudy/qa/cat-v53')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10169
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r52')
HANG = re.compile(r'[\uac00-\ud7a3]')

MEAS = r"""() => {
  const bd = document.getElementById('acadBoard');
  const c1 = bd.querySelector('.sq[data-i="56"]');
  const b = bd.getBoundingClientRect(), r = c1.getBoundingClientRect();
  const msg = document.getElementById('acadMsg');
  const box = document.getElementById('acadBox').getBoundingClientRect();
  const d = document.documentElement;
  return {bw: +b.width.toFixed(2), bh: +b.height.toFixed(2),
          cw: +r.width.toFixed(2), ch: +r.height.toFixed(2),
          c1x: +r.left.toFixed(2), c1y: +r.top.toFixed(2), c1r: +r.right.toFixed(2), c1b: +r.bottom.toFixed(2),
          boxy: +box.top.toFixed(2), boxw: +box.width.toFixed(2),
          msgh: +msg.getBoundingClientRect().height.toFixed(1), msgsh: msg.scrollHeight, msgch: msg.clientHeight,
          sh: d.scrollHeight, chh: d.clientHeight, sw: d.scrollWidth, cw2: d.clientWidth,
          msg: (msg.innerText || '').replace(/\n/g, ' | ').slice(0, 90)};
}"""


def tap_sq(pg, s, wait=140):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(s)); pg.wait_for_timeout(wait)


def open_acad(pg, lang='ko'):
    last = None
    for i in range(3):
        try:
            pg.goto(BASE, wait_until='load', timeout=45000); last = None; break
        except Exception as ex:
            last = ex; pg.wait_for_timeout(1200)
    if last: raise last
    pg.wait_for_timeout(450)
    pg.evaluate("(l) => setLang(l)", lang)
    pg.click('#titlePlay'); pg.wait_for_timeout(220)
    pg.click('#homeAcademy'); pg.wait_for_timeout(320)


def open_puzzle(pg, cat, pid):
    pg.evaluate("() => { try { var s = __ccAcad.state(); if (s.view === 'play') window.__ccAcad.back(); } catch(e){} }")
    pg.wait_for_timeout(120)
    st = pg.evaluate("() => __ccAcad.state().view")
    if st != 'hub':
        pg.evaluate("() => { try { window.__ccAcad.back(); } catch(e){} }"); pg.wait_for_timeout(150)
    if pg.is_visible('#acadListView'):
        pg.evaluate("() => { try { window.__ccAcad.back(); } catch(e){} }"); pg.wait_for_timeout(150)
    cur = pg.evaluate("() => { var c = document.querySelector('.acadchat'); return __ccAcad.state().view; }")
    if cur == 'cat' or cur == 'mlist':
        pg.evaluate("() => { try { window.__ccAcad.back(); } catch(e){} }"); pg.wait_for_timeout(150)
    pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(120)
    pg.click('.acadcard.cat[data-cat="%d"]' % cat); pg.wait_for_timeout(200)
    pg.click('.acadlist .row[data-puzzle="%s"]' % pid); pg.wait_for_timeout(400)


def compare(prefix, st, min_cell=0.0):
    """initial/wrong/correct 3단계의 칸 너비·c1 좌표가 0~2px 이내로 유지되는지."""
    a, w, c = st['initial'], st['wrong'], st['correct']
    d_cell = max(abs(w['cw'] - a['cw']), abs(c['cw'] - a['cw']), abs(c['cw'] - w['cw']))
    d_x = max(abs(w['c1x'] - a['c1x']), abs(c['c1x'] - a['c1x']), abs(c['c1x'] - w['c1x']))
    d_y = max(abs(w['c1y'] - a['c1y']), abs(c['c1y'] - a['c1y']), abs(c['c1y'] - w['c1y']))
    d_bw = max(abs(w['bw'] - a['bw']), abs(c['bw'] - a['bw']))
    R.chk('%s 칸 너비 변화 0~2px (%.2f→%.2f→%.2f · 최대 %.2f)' % (prefix, a['cw'], w['cw'], c['cw'], d_cell),
          d_cell <= 2.0 and a['cw'] > 0, (d_cell, a['bw'], w['bw'], c['bw']))
    R.chk('%s c1 좌표 변화 0~2px (x %.2f→%.2f→%.2f · y %.2f→%.2f→%.2f)' % (prefix, a['c1x'], w['c1x'], c['c1x'], a['c1y'], w['c1y'], c['c1y']),
          d_x <= 2.0 and d_y <= 2.0, (d_x, d_y))
    R.chk('%s 판 크기 고정 (%.1f→%.1f→%.1f)' % (prefix, a['bw'], w['bw'], c['bw']), d_bw <= 2.0, d_bw)
    for k in ('initial', 'wrong', 'correct'):
        m = st[k]
        R.chk('%s %s: 한 화면(세로·가로 넘침 0)' % (prefix, k), m['sh'] <= m['chh'] + 1 and m['sw'] <= m['cw2'], (m['sh'], m['chh'], m['sw'], m['cw2']))
        R.chk('%s %s: 안내 카드 내용 다 보임(내부 스크롤 0)' % (prefix, k), m['msgsh'] <= m['msgch'] + 1, (m['msgsh'], m['msgch']))
    return {'d_cell': d_cell, 'd_x': d_x, 'd_y': d_y, 'cells': [a['cw'], w['cw'], c['cw']],
            'c1': [[a['c1x'], a['c1y']], [w['c1x'], w['c1y']], [c['c1x'], c['c1y']]],
            'board': [a['bw'], w['bw'], c['bw']], 'msgh': [a['msgh'], w['msgh'], c['msgh']],
            'msgsh': [[a['msgsh'], a['msgch']], [w['msgsh'], w['msgch']], [c['msgsh'], c['msgch']]],
            'msg': [a['msg'], w['msg'], c['msg']]}


def run_puzzle(pg, cat, pid, wrong, right, tag, shots=None):
    open_puzzle(pg, cat, pid)
    st = {'initial': pg.evaluate(MEAS)}
    if shots and shots[0]: pg.screenshot(path=str(SHOTS / (shots[0])))
    pg.click('#acadRetryBtn'); pg.wait_for_timeout(300)
    tap_sq(pg, wrong[0]); tap_sq(pg, wrong[1]); pg.wait_for_timeout(320)
    st['wrong'] = pg.evaluate(MEAS)
    if shots and shots[1]: pg.screenshot(path=str(SHOTS / (shots[1])))
    tap_sq(pg, right[0]); tap_sq(pg, right[1]); pg.wait_for_timeout(320)
    st['correct'] = pg.evaluate(MEAS)
    if shots and shots[2]: pg.screenshot(path=str(SHOTS / (shots[2])))
    return compare(tag, st)


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    detail = {}
    with sync_playwright() as pw:
        br, args = launch(pw)
        for (w, h) in [(320, 568), (360, 640), (390, 844)]:
            tag = '%dx%d' % (w, h)
            ctx, pg = new_ctx(br, NO_SW, w, h); pg.set_default_timeout(30000)
            errs = []
            pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            open_acad(pg)

            # ① P302 — Codex 재현 절차 그대로: 다시 → c1-d2 오답 → c1-b2 정정
            d = detail['P302 ' + tag] = run_puzzle(pg, 2, 'P302', ('c1', 'd2'), ('c1', 'b2'), 'R52 P302 ' + tag,
                                               shots=('v53-P302-%s-initial.png' % w, 'v53-P302-%s-wrong.png' % w, 'v53-P302-%s-correct.png' % w))
            R.chk('R52 P302 %s 오답 안내: 조금 달라요 + 핵심 원리' % tag, '조금 달라요' in d['msg'][1] and '핵심 원리' in d['msg'][1], d['msg'][1][:60])
            R.chk('R52 P302 %s 정정 안내: 정답이에요 + whyKo' % tag, '정답이에요' in d['msg'][2] and 'Bb2+는' in d['msg'][2], d['msg'][2][:60])

            # ② 대표 퍼즐 P201 (포크) — 오답 e4-g5 → 정정 e4-f6
            d = detail['P201 ' + tag] = run_puzzle(pg, 1, 'P201', ('e4', 'g5'), ('e4', 'f6'), 'R52 P201 ' + tag,
                                               shots=('v53-P201-%s-initial.png' % w, 'v53-P201-%s-wrong.png' % w, None))
            R.chk('R52 P201 %s 오답 핵심 원리(포크) 표시' % tag, '핵심 원리' in d['msg'][1] and '포크' in d['msg'][1], d['msg'][1][:60])
            R.chk('R52 P201 %s 정정 안내' % tag, '정답이에요' in d['msg'][2], d['msg'][2][:50])

            # ③ 대표 퍼즐 P101 (백랭크 메이트) — 오답 d1-d7 → 정정 d1-d8
            detail['P101 ' + tag] = run_puzzle(pg, 0, 'P101', ('d1', 'd7'), ('d1', 'd8'), 'R52 P101 ' + tag)

            # ④ 레슨 L01 첫 단계 — 오답 e2-e3 → 정정 e2-e4 (자동 다음 단계 전에 측정)
            pg.evaluate("() => { try { window.__ccAcad.back(); } catch(e){} }"); pg.wait_for_timeout(120)
            if pg.is_visible('#acadListView'):
                pg.evaluate("() => { try { window.__ccAcad.back(); } catch(e){} }"); pg.wait_for_timeout(150)
            pg.click('.acadtab[data-tab="0"]'); pg.wait_for_timeout(120)
            pg.click('.acadcard[data-lesson="L01"]'); pg.wait_for_timeout(380)
            st = {'initial': pg.evaluate(MEAS)}
            if w == 320: pg.screenshot(path=str(SHOTS / 'v53-L01-320-initial.png'))
            tap_sq(pg, 'e2'); tap_sq(pg, 'e3'); pg.wait_for_timeout(300)
            st['wrong'] = pg.evaluate(MEAS)
            if w == 320: pg.screenshot(path=str(SHOTS / 'v53-L01-320-wrong.png'))
            pg.click('#acadRetryBtn'); pg.wait_for_timeout(280)     # 레슨 '다시' = 이 단계 처음으로
            st['initial2'] = pg.evaluate(MEAS)
            tap_sq(pg, 'e2'); tap_sq(pg, 'e4'); pg.wait_for_timeout(280)
            st['correct'] = pg.evaluate(MEAS)
            if w == 320: pg.screenshot(path=str(SHOTS / 'v53-L01-320-correct.png'))
            detail['L01 ' + tag] = compare('R52 L01 ' + tag, st)
            R.chk('R52 L01 %s 다시 뒤에도 판 그대로' % tag,
                  abs(st['initial2']['cw'] - st['initial']['cw']) <= 2 and abs(st['initial2']['c1y'] - st['initial']['c1y']) <= 2,
                  (st['initial2']['cw'], st['initial']['cw']))

            # ⑤ 명국 M02 — 4수 핵심 수에서 오답 d2-d4 → 정정 d1-h5
            pg.evaluate("() => { try { window.__ccAcad.back(); } catch(e){} }"); pg.wait_for_timeout(150)
            pg.click('#acadMaster'); pg.wait_for_timeout(300)
            pg.click('#acadListView .row[data-master="M02"]'); pg.wait_for_timeout(400)
            for k in range(4):
                pg.click('#acadNextBtn'); pg.wait_for_timeout(120)
            s0 = pg.evaluate("() => __ccAcad.state().master")
            R.chk('R52 M02 %s 4수 핵심 수 대기 (ply 4 · pending)' % tag, s0['ply'] == 4 and s0['pending'], (s0['ply'], s0['pending']))
            st = {'initial': pg.evaluate(MEAS)}
            if w == 320: pg.screenshot(path=str(SHOTS / 'v53-M02-320-initial.png'))
            tap_sq(pg, 'd2'); tap_sq(pg, 'd4'); pg.wait_for_timeout(300)
            st['wrong'] = pg.evaluate(MEAS)
            if w == 320: pg.screenshot(path=str(SHOTS / 'v53-M02-320-wrong.png'))
            tap_sq(pg, 'd1'); tap_sq(pg, 'h5'); pg.wait_for_timeout(320)
            st['correct'] = pg.evaluate(MEAS)
            if w == 320: pg.screenshot(path=str(SHOTS / 'v53-M02-320-correct.png'))
            detail['M02 ' + tag] = compare('R52 M02 ' + tag, st)
            s1 = pg.evaluate("() => __ccAcad.state().master")
            R.chk('R52 M02 %s 정정 뒤 5수 진행' % tag, s1['ply'] == 5, s1['ply'])

            R.chk('R52 %s 콘솔·페이지 오류 0' % tag, not errs, errs[:3])
            R.chk('R52 %s 공개본 🧪 0 · 먼지 0' % tag,
                  pg.evaluate("() => document.documentElement.outerHTML.indexOf('🧪') < 0") and '먼지' not in pg.inner_text('body'))
            ctx.close()

        # ── EN P302 (320×568) ──
        ctx, pg = new_ctx(br, NO_SW, 320, 568); pg.set_default_timeout(30000)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        open_acad(pg, 'en')
        detail['P302 EN 320x568'] = run_puzzle(pg, 2, 'P302', ('c1', 'd2'), ('c1', 'b2'), 'R52 P302 EN 320x568',
                                               shots=('v53-P302-en-320-initial.png', 'v53-P302-en-320-wrong.png', 'v53-P302-en-320-correct.png'))
        R.chk('R52 P302 EN 320: 정답 문구 Correct', 'Correct' in pg.evaluate(MEAS)['msg'], pg.evaluate(MEAS)['msg'][:50])
        R.chk('R52 P302 EN 320: 영어 화면 한글 0', not HANG.search(pg.inner_text('#acadPlayView')), HANG.findall(pg.inner_text('#acadPlayView'))[:5])
        R.chk('R52 P302 EN 320 오류 0', not errs, errs[:2])
        ctx.close()

        # ── 공부대전 320×568: 수를 둔 뒤 냥코치 안내가 바뀌어도 판 그대로 ──
        ctx, pg = new_ctx(br, NO_SW, 320, 568); pg.set_default_timeout(30000)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        open_acad(pg)
        pg.click('#acadStudy'); pg.wait_for_timeout(450)
        s0 = pg.evaluate(MEAS)
        tap_sq(pg, 'e2'); tap_sq(pg, 'e4'); pg.wait_for_timeout(1500)
        s1 = pg.evaluate(MEAS)
        detail['study 320x568'] = {'board': [s0['bw'], s1['bw']], 'cell': [s0['cw'], s1['cw']], 'c1': [[s0['c1x'], s0['c1y']], [s1['c1x'], s1['c1y']]], 'msg': [s0['msg'], s1['msg']]}
        R.chk('R52 공부대전 320: 수 뒤 안내가 바뀌어도 판·c1 그대로 (%.2f→%.2f)' % (s0['cw'], s1['cw']),
              abs(s1['cw'] - s0['cw']) <= 2 and abs(s1['c1y'] - s0['c1y']) <= 2, (s0['c1y'], s1['c1y']))
        R.chk('R52 공부대전 320: 한 화면·카드 스크롤 0', s1['sh'] <= s1['chh'] + 1 and s1['sw'] <= s1['cw2'] and s1['msgsh'] <= s1['msgch'] + 1, (s1['sh'], s1['msgsh'], s1['msgch']))
        pg.screenshot(path=str(SHOTS / 'v53-study-320.png'))
        R.chk('R52 공부대전 320 오류 0', not errs, errs[:2])
        ctx.close()

        # ── 740×360 가로(회귀): 퍼즐 오답·정정에도 판 고정 ──
        ctx, pg = new_ctx(br, NO_SW, 740, 360); pg.set_default_timeout(30000)
        open_acad(pg)
        open_puzzle(pg, 2, 'P302')
        l0 = pg.evaluate(MEAS)
        tap_sq(pg, 'c1'); tap_sq(pg, 'd2'); pg.wait_for_timeout(300)
        l1 = pg.evaluate(MEAS)
        tap_sq(pg, 'c1'); tap_sq(pg, 'b2'); pg.wait_for_timeout(300)
        l2 = pg.evaluate(MEAS)
        detail['P302 740x360'] = {'board': [l0['bw'], l1['bw'], l2['bw']], 'cell': [l0['cw'], l1['cw'], l2['cw']], 'c1': [[l0['c1x'], l0['c1y']], [l1['c1x'], l1['c1y']], [l2['c1x'], l2['c1y']]]}
        R.chk('R52 가로 740×360 P302: 칸 너비·c1 고정 (%.2f→%.2f→%.2f)' % (l0['cw'], l1['cw'], l2['cw']),
              abs(l1['cw'] - l0['cw']) <= 2 and abs(l2['cw'] - l0['cw']) <= 2 and abs(l1['c1y'] - l0['c1y']) <= 2 and abs(l2['c1y'] - l0['c1y']) <= 2)
        R.chk('R52 가로 740×360 P302: 한 화면', l0['sh'] <= l0['chh'] + 1 and l2['sh'] <= l2['chh'] + 1 and l0['sw'] <= l0['cw2'], (l2['sh'], l2['chh']))
        pg.screenshot(path=str(SHOTS / 'v53-P302-740x360-correct.png'))
        ctx.close()
        br.close()

    json.dump(detail, open('/workspace/work/happystudy/qa/cat-v53/results-r52-detail.json', 'w'), ensure_ascii=False, indent=1)
    ok, total = R.dump()
    print('verify_r52 done', ok, '/', total)


if __name__ == '__main__':
    main()
