#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v46 — L45-01: 배움 교실 · 📚 공부대전 가로 화면(740×360 · 844×390) 레이아웃 검증.

Codex L45-01: 740×360 가로에서 머리글 아래 사용 높이 310px 인데 체스판이 320px 라
64칸 전체와 조작 버튼·훈수 안내를 동시에 보지 못하고 스크롤이 필요했다.
→ v46: 가로로 짧은 화면(max-height <= 500px)에서 판을 실제 높이·폭 안에서 줄이고(왼쪽 기둥),
  교실 머리글·문제 머리·난이도 칩·훈수 안내·조작 버튼을 오른쪽 기둥에 두어 스크롤 없이 한 화면.
  · 세로 390×844 레이아웃은 v45 값 그대로(판 340px · y/높이 동일).
  · 레슨 · 퍼즐 · 공부대전 모두 같은 플레이 화면이라 함께 검증.
"""
import sys, json
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res

PORT = 10162
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v46-landscape')

MEASURE = r"""() => {
  const R = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return {x:Math.round(r.x*10)/10, y:Math.round(r.y*10)/10, w:Math.round(r.width*10)/10, h:Math.round(r.height*10)/10,
            b:Math.round(r.bottom*10)/10, r:Math.round(r.right*10)/10, vis: cs.display!=='none' && cs.visibility!=='hidden' && r.width>0 && r.height>0}; };
  const de = document.documentElement;
  const sqs = [...document.querySelectorAll('#acadBoard .sq')].map(e => { const r = e.getBoundingClientRect(); return {l:r.left,t:r.top,r:r.right,b:r.bottom,w:r.width,h:r.height}; });
  const inVp = q => q.l >= -0.5 && q.t >= -0.5 && q.r <= innerWidth+0.5 && q.b <= innerHeight+0.5;
  const mq = matchMedia('(orientation: landscape) and (max-height: 500px)').matches;
  return {
    vw: innerWidth, vh: innerHeight, land: mq,
    docScrollW: de.scrollWidth, docScrollH: de.scrollHeight, scrollX: window.scrollX, scrollY: window.scrollY,
    bodyScrollH: document.body.scrollHeight,
    main: R('#academy'), hd: R('.acadhd'), bar: R('.acadbar'), dots: R('#acadDots'), boxwrap: R('.acadboxwrap'),
    box: R('#acadBox'), board: R('#acadBoard'), msg: R('#acadMsg'), acts: R('.acadacts'),
    hint: R('#acadHintBtn'), retry: R('#acadRetryBtn'), next: R('#acadNextBtn'),
    sqsTotal: sqs.length, sqVis: sqs.filter(inVp).length,
    sqW: sqs.length ? Math.round(sqs[0].w*100)/100 : 0, sqH: sqs.length ? Math.round(sqs[0].h*100)/100 : 0,
    boxwrapStyle: getComputedStyle(document.querySelector('.acadboxwrap')).display,
    playStyle: getComputedStyle(document.getElementById('acadPlayView')).display,
    msgScroll: (() => { const m = document.getElementById('acadMsg'); return {sh:m.scrollHeight, ch:m.clientHeight, over: m.scrollHeight > m.clientHeight + 1, oy: getComputedStyle(m).overflowY}; })()
  };
}"""

RIGHT = ['hd', 'bar', 'dots', 'msg', 'acts']


def tap_at(pg, sel, wait=220):
    """요소 중심을 뷰포트 좌표로 직접 터치(스크롤 유도 없음)."""
    b = pg.eval_on_selector(sel, "e => { const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    pg.touchscreen.tap(b['x'], b['y'])
    pg.wait_for_timeout(wait)
    return b


def tap_sq(pg, name, wait=150):
    i = (8 - int(name[1])) * 8 + (ord(name[0]) - 97)
    return tap_at(pg, '#acadBoard .sq[data-i="%d"]' % i, wait)


def open_acad_study(pg, lang='ko'):
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
    pg.evaluate("(l) => setLang(l)", lang)
    if pg.evaluate("() => !document.getElementById('titleScreen').hidden"):
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
    pg.click('#homeAcademy'); pg.wait_for_timeout(350)
    pg.click('#acadStudy'); pg.wait_for_timeout(450)


def layout_ok(m):
    """가로 레이아웃 기본 조건: 페이지 스크롤 0 · 64칸 전부 뷰포트 · 박스/오른쪽 기둥 모두 뷰포트 안 · 겹침 0."""
    ok = (m['docScrollH'] <= m['vh'] + 1) and (m['docScrollW'] <= m['vw'] + 1) and m['scrollY'] == 0 and m['scrollX'] == 0
    ok = ok and m['sqsTotal'] == 64 and m['sqVis'] == 64
    need = ['box', 'hd', 'bar', 'msg', 'acts', 'hint', 'retry', 'next']
    if m['dots'] and m['dots']['vis']:
        need.append('dots')
    ok = ok and all(m[k] and m[k]['vis'] and m[k]['y'] >= 50 - 0.5 and m[k]['b'] <= m['vh'] + 0.5 and m[k]['x'] >= -0.5 and m[k]['r'] <= m['vw'] + 0.5
                    for k in need)
    if m['box'] and m['bar'] and m['msg'] and m['acts']:
        right_left = min(m[k]['x'] for k in ['hd', 'bar', 'dots', 'msg', 'acts'] if m[k] and m[k]['vis'])
        ok = ok and m['box']['r'] <= right_left + 0.5      # 판(왼쪽 기둥)과 오른쪽 기둥 겹침 없음
        ok = ok and m['hint']['r'] <= m['retry']['x'] + 0.5 and m['retry']['r'] <= m['next']['x'] + 0.5
    return ok


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        for (w, h) in [(740, 360), (844, 390)]:
            tag = '%dx%d' % (w, h)
            ctx, pg = new_ctx(br, NO_SW, w, h, mobile=True, dsf=1)
            errs = []
            pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
            pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
            open_acad_study(pg, 'ko')

            raw = pg.evaluate("() => ({vw:innerWidth, vh:innerHeight, land: matchMedia('(orientation: landscape) and (max-height: 500px)').matches})")
            R.chk('%s 미디어쿼리 가로·짧은 화면 활성' % tag, raw['land'] is True, raw)
            m = pg.evaluate(MEASURE)
            exp_h = h - 50 - 8 - 22                                # 상단 50 + main 위아래 여백 8 + 판 테두리 여백 22
            exp_min = 270 if w == 740 else 300
            R.chk('%s A1 스크롤 없음(문서 높이=뷰포트·scrollY 0·가로 넘침 0)' % tag,
                  m['docScrollH'] <= h + 1 and m['docScrollW'] <= w + 1 and m['scrollY'] == 0, (m['docScrollH'], m['vh'], m['docScrollW'], m['scrollY']))
            R.chk('%s A2 판 크기 높이에 맞게 축소(%dpx ≤ 기대 %dpx · ≥ %dpx)' % (tag, m['board']['w'], exp_h, exp_min),
                  abs(m['board']['w'] - exp_h) <= 1 and m['board']['w'] >= exp_min and m['board']['h'] == m['board']['w'],
                  (m['board']['w'], exp_h, m['board']['h']))
            R.chk('%s A3 64칸 전부 뷰포트 안(칸 %.2fpx · 8×8)' % (tag, m['sqW']),
                  m['sqsTotal'] == 64 and m['sqVis'] == 64 and m['sqW'] >= 34 and abs(m['sqW'] * 8 - m['board']['w']) <= 1,
                  (m['sqsTotal'], m['sqVis'], m['sqW']))
            R.chk('%s A4 판 박스 완전히 화면 안 + 오른쪽 기둥과 겹침 0' % tag,
                  m['box']['y'] >= 50 and m['box']['b'] <= h and m['box']['x'] >= 0 and m['box']['r'] <= w and layout_ok(m),
                  (m['box'], [m[k] for k in ['hd', 'bar', 'dots', 'msg', 'acts']]))
            R.chk('%s A5 판은 왼쪽 기둥·안내/조작은 오른쪽 기둥 배치' % tag,
                  m['box']['x'] < w * 0.5 and m['msg']['x'] > m['box']['r'] - 1 and m['acts']['x'] > m['box']['r'] - 1 and m['hint']['y'] > m['msg']['y'],
                  (m['box']['x'], m['box']['r'], m['msg']['x'], m['acts']['x']))
            R.chk('%s A6 공부대전 머리말·난이도 칩 3개가 화면 안에 보임' % tag,
                  '공부대전' in pg.inner_text('#acadItemTitle') and '냥코치 무한 훈수 모드' in pg.inner_text('#acadItemSub')
                  and pg.eval_on_selector_all('#acadDots .acadlv', 'e=>e.map(x=>x.textContent)') == ['아기냥', '새싹냥', '똑똑냥']
                  and pg.eval_on_selector('#acadDots .acadlv.on', 'e=>e.textContent') == '새싹냥'
                  and all(m['dots']['y'] <= m['dots']['b'] and m['bar']['h'] > 20 for _ in [0]),
                  (pg.inner_text('#acadItemTitle'), m['dots'], m['bar']))
            R.chk('%s A7 버튼 3개(힌트·무르기·새로 두기) 라벨·화면 안·터치 대상 정상' % tag,
                  pg.inner_text('#acadHintBtn') == '💡 최선 수 힌트' and pg.inner_text('#acadRetryBtn') == '↩ 한 수 무르기' and pg.inner_text('#acadNextBtn') == '🔄 새로 두기'
                  and all(m[k]['h'] >= 28 and m[k]['b'] <= h for k in ['hint', 'retry', 'next'])
                  and pg.eval_on_selector('#acadHintBtn', "e => { const r=e.getBoundingClientRect(); const t=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2); return e===t || e.contains(t); }"),
                  (pg.inner_text('#acadHintBtn'), m['hint'], m['retry'], m['next']))
            R.chk('%s A8 시작 안내 보임(말줄임/가림 없음)' % tag,
                  '공부대전을 시작해요' in pg.inner_text('#acadMsg') and m['msg']['h'] >= 100 and m['msgScroll']['ch'] >= 100,
                  (pg.inner_text('#acadMsg').replace('\n', ' ')[:60], m['msg']['h']))
            pg.screenshot(path=str(SHOTS / ('v46-%s-01-study-start.png' % tag)))

            # ── 힌트 터치(좌표 직접 터치 → 스크롤 유도 없음) ──
            tap_at(pg, '#acadHintBtn')
            m = pg.evaluate(MEASURE)
            ht = pg.inner_text('#acadMsg')
            stars = pg.locator('#acadBoard .sq .acadsq-star:visible').count()
            R.chk('%s B1 힌트 터치: 최선의 수 문구 + 별 강조 + 스크롤 0 유지' % tag,
                  '최선의 수:' in ht and stars == 1 and layout_ok(m) and m['msg']['vis'] and m['msgScroll']['ch'] >= 100,
                  (ht.replace('\n', ' / ')[:70], stars, m['scrollY'], m['msg']['h']))
            pg.screenshot(path=str(SHOTS / ('v46-%s-02-hint.png' % tag)))

            # ── AI 응수 고정 후 실제 착수(1.e4) — 좌표 터치 ──
            pg.evaluate("""() => {
              window.__aiQ = ['e7e5'];
              window.pickAIMove = function (st, lv) {
                var q = window.__aiQ.shift(); if (!q) return null;
                var S = function (n) { return (8 - parseInt(n[1], 10)) * 8 + (n.charCodeAt(0) - 97); };
                return { from: S(q.slice(0, 2)), to: S(q.slice(2, 4)) };
              };
            }""")
            tap_sq(pg, 'e2', 150); tap_sq(pg, 'e4', 150)
            pg.wait_for_timeout(1200)
            m = pg.evaluate(MEASURE)
            st = pg.evaluate("() => __ccAcad.state().study")
            m1 = pg.inner_text('#acadMsg')
            R.chk('%s B2 1.e4 터치 착수 → AI 응수 뒤 내 차례(스크롤 0 · 64칸 유지)' % tag,
                  st['phase'] == 'ask' and st['moves'] == 2 and '중앙 폰' in m1 and layout_ok(m),
                  (st, m1.replace('\n', ' / ')[:70], m['scrollY']))
            # 2.Qh5 → AI ...Nc6, 3.Qxe5?? 실수 → 경고 문구
            pg.evaluate("() => { window.__aiQ = ['b8c6']; }")
            tap_sq(pg, 'd1', 150); tap_sq(pg, 'h5', 150); pg.wait_for_timeout(1200)
            pg.evaluate("() => { window.__aiQ = ['c6e5']; }")
            tap_sq(pg, 'h5', 150); tap_sq(pg, 'e5', 150); pg.wait_for_timeout(250)
            m = pg.evaluate(MEASURE)
            m3 = pg.inner_text('#acadMsg')
            R.chk('%s B3 실수 경고 문구도 한 화면 안(문구 상자 뷰포트 내 · 내부 스크롤만 허용 · 문서 스크롤 0)' % tag,
                  '아차' in m3 and 'e5의 퀸' in m3 and layout_ok(m) and m['msg']['vis'],
                  (m3.replace('\n', ' / ')[:90], m['msg']['h'], m['msgScroll'], m['scrollY']))
            pg.screenshot(path=str(SHOTS / ('v46-%s-03-blunder.png' % tag)))
            pg.wait_for_timeout(1100)
            m4 = pg.inner_text('#acadMsg')
            m = pg.evaluate(MEASURE)
            R.chk('%s B4 AI가 혼낸 뒤 안내 + 무르기 권유도 화면 안' % tag,
                  '잡혔어요' in m4 and '무르기' in m4 and layout_ok(m), (m4.replace('\n', ' / ')[:80], m['scrollY']))

            # ── 무르기 터치 → 복원 ──
            tap_at(pg, '#acadRetryBtn', 300)
            st = pg.evaluate("() => __ccAcad.state().study")
            m = pg.evaluate(MEASURE)
            R.chk('%s B5 무르기 터치 복원(4반수·내 차례) + 스크롤 0' % tag,
                  st['phase'] == 'ask' and st['moves'] == 4 and st['review'] == 2 and layout_ok(m), (st, m['scrollY']))

            # ── 새로 두기 → 체크메이트 종료 + 복기 3줄 ──
            tap_at(pg, '#acadNextBtn', 350)
            pg.evaluate("() => { window.__aiQ = ['f7f6', 'g7g5']; }")
            tap_sq(pg, 'e2', 150); tap_sq(pg, 'e4', 150); pg.wait_for_timeout(1200)
            tap_sq(pg, 'd2', 150); tap_sq(pg, 'd4', 150); pg.wait_for_timeout(1200)
            tap_sq(pg, 'd1', 150); tap_sq(pg, 'h5', 150); pg.wait_for_timeout(500)
            m = pg.evaluate(MEASURE)
            st = pg.evaluate("() => __ccAcad.state().study")
            mend = pg.inner_text('#acadMsg')
            rows = pg.eval_on_selector_all('#acadMsg .rvrow', 'e=>e.length')
            R.chk('%s B6 체크메이트 종료: 복기 3줄 전부 복기 상자 안(내부 스크롤도 없음) · 문서 스크롤 0' % tag,
                  st['end'] == 'mate' and '체크메이트! 이겼어요' in mend and rows == 3 and layout_ok(m) and m['msg']['vis'] and not m['msgScroll']['over'],
                  (st, rows, m['msg']['h'], m['msgScroll'], m['scrollY']))
            pg.screenshot(path=str(SHOTS / ('v46-%s-04-win-review.png' % tag)))

            # ── EN 전환 ──
            pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(350)
            m = pg.evaluate(MEASURE)
            R.chk('%s B7 EN 전환: Study Match · 버튼 EN · 스크롤 0' % tag,
                  pg.inner_text('#acadItemTitle') == '📚 Study Match' and pg.inner_text('#acadItemSub') == 'Cat Coach Unlimited Hints'
                  and pg.inner_text('#acadHintBtn') == '💡 Best move' and pg.inner_text('#acadNextBtn') == '🔄 New game'
                  and pg.eval_on_selector_all('#acadDots .acadlv', 'e=>e.map(x=>x.textContent)') == ['Kitten', 'Sprout', 'Smart']
                  and layout_ok(m), (pg.inner_text('#acadItemTitle'), pg.inner_text('#acadHintBtn'), m['scrollY']))
            pg.screenshot(path=str(SHOTS / ('v46-%s-05-study-en.png' % tag)))
            pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(250)

            # ── 레슨 플레이(가로) ──
            pg.evaluate("() => { const p=document.getElementById('acadPlayBack'); p.click(); }"); pg.wait_for_timeout(350)
            pg.click('.acadpane .acadcard'); pg.wait_for_timeout(450)
            m = pg.evaluate(MEASURE)
            R.chk('%s C1 레슨 플레이(첫 레슨) 가로: 스크롤 0 · 64칸 전부 · 조작부 화면 안' % tag,
                  pg.is_visible('#acadPlayView') and '레슨' in pg.inner_text('#acadItemSub') and layout_ok(m)
                  and pg.inner_text('#acadNextBtn') == '다음 단계 ›' and m['board']['w'] >= 270,
                  (pg.inner_text('#acadItemSub'), m['board']['w'], m['docScrollH'], m['sqVis']))
            pg.screenshot(path=str(SHOTS / ('v46-%s-06-lesson.png' % tag)))

            # ── 퍼즐 플레이(가로) ──
            pg.evaluate("() => { document.getElementById('acadPlayBack').click(); }"); pg.wait_for_timeout(300)
            pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(250)
            pg.click('.acadpane .acadcard[data-cat="0"]'); pg.wait_for_timeout(300)
            pg.click('#acadListView .row'); pg.wait_for_timeout(450)
            m = pg.evaluate(MEASURE)
            R.chk('%s C2 퍼즐 플레이(갈래0 첫 문제) 가로: 스크롤 0 · 64칸 전부 · 조작부 화면 안' % tag,
                  pg.is_visible('#acadPlayView') and pg.inner_text('#acadItemCnt') == '1/40' and layout_ok(m) and m['board']['w'] >= 270,
                  (pg.inner_text('#acadItemCnt'), m['board']['w'], m['docScrollH'], m['sqVis']))
            pg.screenshot(path=str(SHOTS / ('v46-%s-07-puzzle.png' % tag)))
            R.chk('%s Z1 페이지 오류 0' % tag, len(errs) == 0, errs[:4])
            ctx.close()

        # ── 세로 390×844: v45 레이아웃 그대로(회귀) ──
        ctx, pg = new_ctx(br, NO_SW, 390, 844, mobile=True, dsf=2)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        open_acad_study(pg, 'ko')
        m = pg.evaluate(MEASURE)
        R.chk('P1 390×844 세로: 가로 레이아웃 미적용 · 스크롤 0 · 64칸 전부 뷰포트', (m['land'] is False) and m['docScrollH'] <= 844 and m['sqVis'] == 64, (m['land'], m['docScrollH'], m['sqVis']))
        R.chk('P2 390×844 세로: 판 340px · 박스 y 218 · 머리말 y 58 · 메시지 y 587 · 버튼 바닥 832 (v51 44px 터치·타이포 반영)',
              m['board']['w'] == 340 and abs(m['box']['y'] - 218) <= 2 and abs(m['hd']['y'] - 58) <= 1 and abs(m['msg']['y'] - 587) <= 2 and abs(m['acts']['b'] - 832) <= 2,
              (m['board']['w'], m['box']['y'], m['hd']['y'], m['msg']['y'], m['acts']['b']))
        R.chk('P3 390×844 세로: 판 왼쪽·안내/버튼 아래(세로 배치 유지)', m['box']['y'] + m['box']['h'] <= m['msg']['y'] + 0.5 and m['msg']['b'] <= m['acts']['y'] + 0.5, (m['box']['b'], m['msg']['y'], m['acts']['y']))
        pg.screenshot(path=str(SHOTS / 'v46-390x844-portrait-study.png'))
        R.chk('P4 390×844 세로: 페이지 오류 0', len(errs) == 0, errs[:4])
        ctx.close()
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
