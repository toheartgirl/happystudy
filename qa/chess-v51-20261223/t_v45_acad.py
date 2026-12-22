#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v45 — 배움 교실 대확장 검증
   ① 데이터: 퍼즐 200(기존 60 그대로 + 신규 140, 전수 합법·목표·유일해·해설 쌍언어)
   ② 레슨 12개 55스텝(기존 25 + 신규 30, 모든 스텝 합법 수로 목표 달성 가능)
   ③ 화면: 허브·갈래 40문제·4단계 난이도·승급/디스커버드/2수 메이트 실제 터치 풀이·EN 전환·레이아웃
"""
import sys, json, re, chess, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res, sq, tap_sel
from pzlib import analyze_puzzle, goal_ok, apply_move, find_move, ui_candidates, goal_mate2, goal_win

PORT = 10141
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
HTML = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
BAK = pathlib.Path('/workspace/work/backup/20261223-cat-chess-v51/cat-chess/index.html')   # v51 작업 전(v50) 스냅샷
R = Res('v45-acad')


def load(fn):
    s = open(fn, encoding='utf-8').read()
    m = re.search(r'<script type="application/json" id="ccAcadData">(.*?)</script>', s, re.S)
    return json.loads(m.group(1)), s


def lesson_hits(fen, g):
    b = chess.Board(fen)
    hits = []
    for m in b.legal_moves:
        t = g.get('t'); sqs = g.get('sq') or []
        to = chess.square_name(m.to_square); pc = b.piece_at(m.from_square).symbol().lower()
        ok = False
        if t == 'goto': ok = (to in sqs) and (not g.get('pc') or pc == g['pc'])
        elif t == 'capture':
            cap = b.is_en_passant(m) or b.piece_at(m.to_square) is not None
            ok = cap and (not sqs or to in sqs)
        elif t == 'castle': ok = (m.uci() == ('e1g1' if g.get('side') != 'Q' else 'e1c1'))
        elif t == 'promo': ok = (m.promotion == chess.QUEEN)
        elif t == 'mate1': ok = apply_move(b, m).is_checkmate()
        elif t == 'escape': ok = True
        if ok: hits.append(m.uci())
    return hits


def py_checks():
    data, raw = load(HTML)
    old, _ = load(BAK)
    ps = data['puzzles']; ls = data['lessons']
    R.chk('D1 퍼즐 200개 (갈래별 40)', len(ps) == 200 and all(sum(1 for p in ps if p['cat'] == c) == 40 for c in range(5)), len(ps))
    # v51: 기존 60문제 중 P120(SAN 표기)·P221(힌트 문구)·P302(중복 → 비숍 스큐어 교체) 3개만 알려진 개선, 나머지 57개는 v50과 동일
    old_by_id = {p['id']: p for p in old['puzzles']}
    legacy = [p for p in ps if p['id'][1] in '12345' and int(p['id'][2:]) <= 12]
    diff_ids = sorted(p['id'] for p in legacy if p != old_by_id.get(p['id']))
    V51_DATA_FIX = ['P120', 'P221', 'P228', 'P232', 'P302', 'P313', 'P314', 'P315', 'P316', 'P321', 'P322', 'P323', 'P324', 'P329', 'P330', 'P331', 'P335', 'P336', 'P337', 'P424', 'P440']
    R.chk('D2 v51 데이터 수정 범위 확인: 기존 60문제 중 P302 교체 · 전체 21문제 문구/SAN/교체만 v50과 다름', len(legacy) == 60 and diff_ids == ['P302'] and sorted(p['id'] for p in ps if p != old_by_id.get(p['id'])) == V51_DATA_FIX, (diff_ids, sorted(p['id'] for p in ps if p != old_by_id.get(p['id']))[:6]))
    new = ps[60:]
    R.chk('D3 신규 140문제 ID 순번 중복 없음', len({p['id'] for p in ps}) == 200 and len(new) == 140)
    R.chk('D4 4단계 난이도 모두 존재', sorted({p['lv'] for p in ps}) == [1, 2, 3, 4], sorted({p['lv'] for p in new}))
    bad = []; nonuniq = []
    for p in new:
        a = analyze_puzzle(p, allow_promo=True)
        if not (a.get('legal') and a.get('goalOk')): bad.append((p['id'], a.get('legal'), a.get('goalOk')))
        if not a.get('unique'): nonuniq.append((p['id'], a.get('alts'), a.get('mate1_count')))
        if a.get('san') != p['san']: bad.append((p['id'], 'san', p['san'], a.get('san')))
        for k in ('ko', 'en', 'hintKo', 'hintEn', 'whyKo', 'whyEn', 'san'):
            if not p.get(k): bad.append((p['id'], 'empty', k))
        for k in ('en', 'hintEn', 'whyEn'):
            if any('\uac00' <= ch <= '\ud7a3' for ch in p[k]): bad.append((p['id'], 'ko-in-en', k))
        for k in ('ko', 'hintKo', 'whyKo'):
            if not any('\uac00' <= ch <= '\ud7a3' for ch in p[k]): bad.append((p['id'], 'no-ko', k))
    R.chk('D5 신규 140문제 전수: 합법·목표 달성·SAN 일치·쌍언어 해설', not bad, bad[:4])
    R.chk('D6 신규 140문제 전수: 정답 유일(alts=1, 메이트 유일)', not nonuniq, nonuniq[:4])
    # 기존 60문제도 v44와 같이 모두 합법·목표 충족
    oldbad = [p['id'] for p in ps[:60] if not (lambda a: a.get('legal') and a.get('goalOk'))(analyze_puzzle(p, allow_promo=True))]
    R.chk('D7 기존 60문제 판정 유지', not oldbad, oldbad[:4])
    R.chk('D8 먼지 미노출(새 데이터·앱 전체)', '먼지' not in raw, raw.count('먼지'))
    # 레슨
    R.chk('L1 레슨 12개·55스텝', len(ls) == 12 and sum(len(L['steps']) for L in ls) == 55, [len(L['steps']) for L in ls])
    okold = all(ls[i]['steps'][:len(old['lessons'][i]['steps'])] == old['lessons'][i]['steps'] for i in range(12))
    R.chk('L2 기존 25스텝은 v44와 완전히 동일(순서 유지)', okold)
    zero = []
    for L in ls:
        for i, st in enumerate(L['steps']):
            h = lesson_hits(st['fen'], st['goal'])
            if not h: zero.append((L['id'], i + 1, st['goal']))
            for k in ('ko', 'en', 'hintKo', 'hintEn', 'okKo', 'okEn'):
                if not st.get(k): zero.append((L['id'], i + 1, 'empty', k))
            for k in ('en', 'hintEn', 'okEn'):
                if any('\uac00' <= ch <= '\ud7a3' for ch in st[k]): zero.append((L['id'], i + 1, 'ko-in-en', k))
    R.chk('L3 55스텝 전수: 합법 수로 목표 달성 가능·쌍언어', not zero, zero[:4])
    return data


def taps(pg, mv, wait=140):
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(mv[:2])); pg.wait_for_timeout(wait)
    pg.click('#acadBoard .sq[data-i="%d"]' % sq(mv[2:4])); pg.wait_for_timeout(wait)


def main():
    data = py_checks()
    ps = data['puzzles']; ls = data['lessons']
    idx = {p['id']: i for i, p in enumerate(ps)}
    cat = lambda c: [p['id'] for p in ps if p['cat'] == c]
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
        pg.evaluate("() => setLang('ko')")
        pg.click('#titlePlay'); pg.wait_for_timeout(300)
        tile = pg.inner_text('#homeAcademy')
        R.chk('U1 홈 타일 문구 갱신(200)', '전술 퍼즐 200' in tile, tile.replace('\n', ' '))
        pg.click('#homeAcademy'); pg.wait_for_timeout(400)
        va = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return { ok: v.ok, counts: v.counts, bad: v.puzzles.filter(p => !p.legal || !p.goalOk || p.alts < 1).map(p => p.id), notu: v.puzzles.filter(p => p.alts !== 1).map(p => p.id) }; }")
        R.chk('U2 앱 verifyAll: 퍼즐 200 + 레슨 55스텝 = 212 통과', va['ok'] and va['counts']['puzzles'] == 200 and va['counts']['steps'] == 55 and va['counts']['total'] == 212 and not va['bad'], (va['counts'], va['bad'][:3]))
        R.chk('U3 앱 verifyAll: 신규 140문제 전부 정답 유일 (기존 비유일 10개만 남음)', len(va['notu']) == 10, va['notu'])
        R.chk('U4 허브 부제 200·공부대전 버튼', '전술 퍼즐 200' in pg.inner_text('#acadSub') and pg.is_visible('#acadStudy') and '공부대전' in pg.inner_text('#acadStudy') and '냥코치 무한 훈수 모드' in pg.inner_text('#acadStudy'))
        R.chk('U5 코스1 카드 12 · 탭 2개', pg.eval_on_selector_all('.acadpane .acadcard', 'e=>e.length') == 12 and pg.eval_on_selector_all('.acadtab', 'e=>e.length') == 2)
        pg.screenshot(path=str(SHOTS / 'v45-01-hub.png'), full_page=True)
        pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(250)
        cats_txt = pg.inner_text('.acadpane')
        R.chk('U6 갈래 5개 · 각 0 / 40 · 40문제 안내', pg.eval_on_selector_all('.acadpane .acadcard', 'e=>e.length') == 5 and cats_txt.count('0 / 40') == 5 and '40문제' in cats_txt, cats_txt[:80].replace('\n', ' '))
        pg.screenshot(path=str(SHOTS / 'v45-02-cats.png'), full_page=True)
        # 갈래 0 목록: 40줄 + 도전 배지
        pg.click('.acadpane .acadcard[data-cat="0"]'); pg.wait_for_timeout(300)
        rows = pg.eval_on_selector_all('#acadListView .row', 'e=>e.length')
        lv4 = pg.eval_on_selector_all('#acadListView .row .lv.l4', 'e=>e.length')
        lv4txt = pg.inner_text('#acadListView .row .lv.l4') if lv4 else ''
        R.chk('U7 갈래 0 목록 40문제 · 도전(lv4) 배지', rows == 40 and lv4 >= 4 and lv4txt == '도전', (rows, lv4, lv4txt))
        pg.screenshot(path=str(SHOTS / 'v45-03-list.png'), full_page=True)
        pg.evaluate("() => __ccAcad.back()"); pg.wait_for_timeout(220)
        pg.click('#acadBack'); pg.wait_for_timeout(250)

        pg.click('#homeAcademy'); pg.wait_for_timeout(300)
        pg.evaluate("() => { window.__ccAcad.startPuzzle(0, %d); }" % cat(0).index('P136')); pg.wait_for_timeout(350)
        taps(pg, 'a7b8', 260)
        st = pg.evaluate("() => __ccAcad.state()")
        msg = pg.inner_text('#acadMsg')
        R.chk('U8 승급 체크메이트 퍼즐(P136): a7→b8 퀸 자동 승급 → 정답', st['phase'] == 'done' and 'axb8=Q#' in msg, (st['phase'], msg[:40].replace('\n', ' ')))
        pg.screenshot(path=str(SHOTS / 'v45-04-promo-solved.png'))
        pg.evaluate("() => { __ccAcad.startPuzzle(0, %d); }" % cat(0).index('P135')); pg.wait_for_timeout(300)
        taps(pg, 'e1c3', 240)
        R.chk('U9 디스커버드 체크메이트(P135): e1→c3 정답', pg.evaluate("() => __ccAcad.state().phase") == 'done')
        pg.evaluate("() => { __ccAcad.startPuzzle(0, %d); }" % cat(0).index('P138')); pg.wait_for_timeout(300)
        taps(pg, 'd5b6', 240)
        R.chk('U10 디스커버드 체크메이트(P138): d5→b6 정답', pg.evaluate("() => __ccAcad.state().phase") == 'done')
        pg.evaluate("() => { __ccAcad.startPuzzle(0, %d); }" % cat(0).index('P126')); pg.wait_for_timeout(300)
        taps(pg, 'e1g1', 240)
        R.chk('U11 캐슬링 체크메이트(P126): e1→g1 정답', pg.evaluate("() => __ccAcad.state().phase") == 'done')
        # 갈래 1 폰 포크 P222 (c4c5)
        pg.evaluate("() => { __ccAcad.startPuzzle(1, %d); }" % cat(1).index('P222')); pg.wait_for_timeout(300)
        taps(pg, 'c4c5', 240)
        st = pg.evaluate("() => __ccAcad.state()"); msg = pg.inner_text('#acadMsg')
        R.chk('U12 폰 포크(P222): c4→c5 정답 + 받쳐 주는 폰 해설', st['phase'] == 'done' and 'b4' in msg, msg[:50].replace('\n', ' '))
        # 갈래 2 첫 신규 skewer
        s2 = cat(2)[12]
        b2 = next(p for p in ps if p['id'] == s2)
        pg.evaluate("() => { __ccAcad.startPuzzle(2, %d); }" % cat(2).index(s2)); pg.wait_for_timeout(300)
        taps(pg, b2['sol'], 260)
        st = pg.evaluate("() => __ccAcad.state()"); msg = pg.inner_text('#acadMsg')
        R.chk('U13 스큐어/핀 신규 퍼즐(%s %s) 정답 + 해설' % (s2, b2['san']), st['phase'] == 'done' and ('체크' in msg or '핀' in msg), msg[:60].replace('\n', ' '))
        # 갈래 3 첫 신규 discovered check
        s3 = cat(3)[12]
        b3 = next(p for p in ps if p['id'] == s3)
        pg.evaluate("() => { __ccAcad.startPuzzle(3, %d); }" % cat(3).index(s3)); pg.wait_for_timeout(300)
        taps(pg, b3['sol'], 260)
        st = pg.evaluate("() => __ccAcad.state()"); msg = pg.inner_text('#acadMsg')
        R.chk('U14 디스커버드 체크 신규(%s %s) 정답 + 해설' % (s3, b3['san']), st['phase'] == 'done' and '체크' in msg and '칸을 비켜' in msg, msg[:60].replace('\n', ' '))
        # 갈래 4: 신규 승급 퍼즐 + 신규 2수 메이트
        s4p = next(p for p in ps if p['cat'] == 4 and p['goal'] == 'win' and p['lv'] == 3 and id(p) and p['id'] >= 'P513')
        pg.evaluate("() => { __ccAcad.startPuzzle(4, %d); }" % cat(4).index(s4p['id'])); pg.wait_for_timeout(300)
        taps(pg, s4p['sol'], 260)
        st = pg.evaluate("() => __ccAcad.state()")
        R.chk('U15 승급 퍼즐(%s %s) 정답' % (s4p['id'], s4p['san']), st['phase'] == 'done', (s4p['id'], st))
        pg.screenshot(path=str(SHOTS / 'v45-05-promo-win.png'))
        # 신규 2수 메이트 하나 (블록 메이트)
        def _unique_reply(p):
            if p['cat'] != 4 or p['goal'] != 'mate2' or p['id'] < 'P523': return False
            bb = chess.Board(p['fen']); mm = chess.Move.from_uci(p['sol'])
            return len(list(apply_move(bb, mm).legal_moves)) == 1
        m2 = next(p for p in ps if _unique_reply(p))
        pg.evaluate("() => { __ccAcad.startPuzzle(4, %d); }" % cat(4).index(m2['id'])); pg.wait_for_timeout(300)
        taps(pg, m2['sol'], 150)
        pg.wait_for_timeout(850)
        st1 = pg.evaluate("() => __ccAcad.state()")
        b = chess.Board(m2['fen']); sol = chess.Move.from_uci(m2['sol'] + ('q' if len(m2['sol']) == 4 and any(x.uci()[:4] == m2['sol'] and x.promotion for x in b.legal_moves) else ''))
        nb = apply_move(b, sol); reply = list(nb.legal_moves)[0]; nr = apply_move(nb, reply)
        mates = [x for x in nr.legal_moves if apply_move(nr, x).is_checkmate()]
        taps(pg, mates[0].uci()[:4], 260)
        st2 = pg.evaluate("() => __ccAcad.state()"); msg = pg.inner_text('#acadMsg')
        R.chk('U16 신규 2수 메이트(%s): 1수 → 흑 응수 → 2수째 메이트' % m2['id'], st1['phase'] == 'mate' and st2['phase'] == 'done' and '#' in msg, (m2['id'], st1['phase'], st2['phase'], msg[:40]))
        pg.screenshot(path=str(SHOTS / 'v45-06-mate2.png'))
        # 레슨 새 스텝: L11 4번째(비숍 전개), L12 3번째(퀸 qh1#)
        pg.evaluate("() => { __ccAcad.open(); __ccAcad.startLesson(10); }"); pg.wait_for_timeout(300)
        for _ in range(3):
            pg.evaluate("() => { __ccAcad.state && null; }")
        # 4번째 스텝으로 직접: step 이동은 정답 후 auto/Next — 대신 stepOk 로 판정되는지 UI 로: startLesson 은 0부터
        # L11 스텝1: e2→e4
        taps(pg, 'e2e4', 200)
        R.chk('U17 L11-1 중앙 폰 정답', pg.evaluate("() => __ccAcad.state().phase") == 'done')
        pg.click('#acadNextBtn'); pg.wait_for_timeout(250)
        taps(pg, 'g1f3', 200); pg.click('#acadNextBtn'); pg.wait_for_timeout(250)
        R.chk('U18 L11-3 캐슬링 단계 도달', pg.evaluate("() => __ccAcad.state().step") == 2)
        taps(pg, 'e1g1', 200); pg.click('#acadNextBtn'); pg.wait_for_timeout(250)
        st = pg.evaluate("() => __ccAcad.state()")
        R.chk('U19 L11 새 4단계(비숍 전개) 표시', st['step'] == 3, st)
        taps(pg, 'f1c4', 220)
        R.chk('U20 L11-4 비숍 c4 전개 정답', pg.evaluate("() => __ccAcad.state().phase") == 'done')
        pg.screenshot(path=str(SHOTS / 'v45-07-lesson11.png'))
        pg.evaluate("() => { __ccAcad.open(); __ccAcad.startLesson(11); }"); pg.wait_for_timeout(250)
        taps(pg, 'g6g7', 200); pg.click('#acadNextBtn'); pg.wait_for_timeout(250)
        taps(pg, 'a2a8', 200); pg.click('#acadNextBtn'); pg.wait_for_timeout(250)
        taps(pg, 'b1h1', 240)
        st = pg.evaluate("() => __ccAcad.state()"); msg = pg.inner_text('#acadMsg')
        R.chk('U21 L12 새 3단계 K+Q 체크메이트(Qh1#) 정답', st['step'] == 2 and st['phase'] == 'done' and 'g8' in msg, msg[:50].replace('\n', ' '))
        pg.screenshot(path=str(SHOTS / 'v45-08-lesson12.png'))
        # EN 전환: 허브에 한글 0
        pg.evaluate("() => { __ccAcad.open(); __ccAcad.refresh(); }"); pg.wait_for_timeout(200)
        pg.click('#langBtnAcad'); pg.wait_for_timeout(350)
        en = pg.inner_text('#academy')
        R.chk('U22 교실 EN 전환: 한글 0자', len([c for c in en if '\uac00' <= c <= '\ud7a3']) == 0, [c for c in en if '\uac00' <= c <= '\ud7a3'][:8])
        pg.screenshot(path=str(SHOTS / 'v45-09-hub-en.png'), full_page=True)
        pg.click('#langBtnAcad'); pg.wait_for_timeout(300)
        R.chk('U23 다시 KO', pg.evaluate("() => lang") == 'ko')
        # 레이아웃: 390×844 허브 가로 넘침 0
        ov = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        R.chk('U24 390×844 가로 넘침 없음(허브)', ov <= 0, ov)
        # 844×390 가로 화면: 교실 열림 + 넘침 없음
        ctx2, pg2 = new_ctx(br, NO_SW, 844, 390, mobile=True)
        pg2.goto(BASE, wait_until='load'); pg2.wait_for_timeout(500)
        pg2.evaluate("() => { setLang('ko'); document.getElementById('titlePlay').click(); }"); pg2.wait_for_timeout(250)
        pg2.click('#homeAcademy'); pg2.wait_for_timeout(350)
        ov2 = pg2.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        R.chk('U25 844×390 가로 화면 교실·넘침 없음', pg2.is_visible('#academy') and ov2 <= 0, ov2)
        pg2.screenshot(path=str(SHOTS / 'v45-10-landscape.png'))
        pg.click('#acadBack'); pg.wait_for_timeout(250)
        R.chk('U26 교실 닫고 홈', pg.is_visible('#home') and not pg.is_visible('#academy'))
        R.chk('U27 콘솔 오류 0', len(errs) == 0, errs[:4])
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
