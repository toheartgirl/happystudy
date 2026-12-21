#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 R39-01 — 2수 체크메이트 퍼즐(P505~P512) 해설이 실제 판·체스 규칙과 100% 일치하는지.

1) python-chess 로 모든 합법 응수·메이트·출발 파일 중복(SAN)을 독립 계산
2) 한국어·영어 해설(hintKo/hintEn/whyKo/whyEn)이 그 계산과 일치하는지 문구 검산
3) 앱 화면에서 실제로 첫 수 → 흑 응수(화면에서 읽음) → 메이트를 터치해 채점·해설 확인
   (P506 Raxb8#/Rbxb8#, P511 Rxb8#/Qxb8# 두 정답 모두 수락되는지 포함)
"""
import json, re, sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v49-20261221')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq, tap_sel

import chess

PORT = 10112
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
HTML = '/workspace/work/happystudy/cat-chess/index.html'
R = Res('r39-01')
IDS = ['P505', 'P506', 'P507', 'P508', 'P509', 'P510', 'P511', 'P512']


def load_data():
    s = open(HTML, encoding='utf-8').read()
    m = re.search(r'<script type="application/json" id="ccAcadData">(.*?)</script>', s, re.S)
    return json.loads(m.group(1))


def mates1(b):
    out = []
    for mv in b.legal_moves:
        b.push(mv)
        if b.is_checkmate():
            out.append(mv)
        b.pop()
    return out


def analyze(pz):
    b = chess.Board(pz['fen'])
    sol = chess.Move.from_uci(pz['sol'])
    assert sol in b.legal_moves
    solsan = b.san(sol)
    b.push(sol)
    replies = {}
    for r in b.legal_moves:
        rsan = b.san(r)
        b.push(r)
        ms = []
        for m in mates1(b):
            ms.append({'uci': m.uci(), 'san': b.san(m)})
        b.pop()
        replies[r.uci()] = {'san': rsan, 'mates': ms}
    # all first moves that force mate in 2 (for a "sol is the only one" check)
    b2 = chess.Board(pz['fen'])
    sols = []
    for mv in b2.legal_moves:
        b2.push(mv)
        if b2.is_checkmate() or not list(b2.legal_moves):
            b2.pop(); continue
        ok = True
        for r in list(b2.legal_moves):
            b2.push(r)
            if not mates1(b2):
                ok = False
            b2.pop()
            if not ok:
                break
        if ok:
            sols.append(mv.uci())
        b2.pop()
    return {'sol': pz['sol'], 'san': solsan, 'replies': replies, 'sols': sols}


def verify_text(pz, an):
    pid = pz['id']
    all_reply_sq = sorted({replies_sq(v['san']) for v in an['replies'].values()})
    mate_sans = sorted({m['san'] for v in an['replies'].values() for m in v['mates']})
    mate_tokens = set(mate_sans)
    ko, en = pz['whyKo'], pz['whyEn']
    hk, he = pz['hintKo'], pz['hintEn']

    def facts_ok(txt):
        ok = True
        for rq in all_reply_sq:
            if rq not in txt:
                ok = False
        for ms in mate_sans:
            if ms not in txt:
                ok = False
        # 해설에 '#'·'+'로 표기한 모든 기보 토큰이 실제 메이트 기보 집합에 속해야 한다
        toks = re.findall(r'[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8][+#]', txt)
        for t in toks:
            if t not in mate_tokens and t != an['san']:
                ok = False
        return ok

    R.chk('%s KR whyKo: 합법 응수 %s · 메이트 %s 모두 표기' % (pid, all_reply_sq, mate_sans), facts_ok(ko), ko)
    R.chk('%s EN whyEn: 합법 응수·메이트 모두 표기' % pid, facts_ok(en), en)

    if len(an['replies']) == 1:
        for label, t in (('hintKo', hk), ('hintEn', he), ('whyKo', ko), ('whyEn', en)):
            if '유일' in t or '하나뿐' in t or re.search(r'\bonly\b', t, re.I) and pid not in ('P505',):
                pass
    else:
        # 흑 응수가 2개인데 "하나뿐/유일" 이라고 가르치지 않아야 한다
        badwords = ['유일', '하나뿐', 'only one', 'the only', 'is the only']
        for label, t in (('hintKo', hk), ('hintEn', he), ('whyKo', ko), ('whyEn', en)):
            R.chk('%s 응수 %d개 — %s 에 "하나뿐/유일" 없음' % (pid, len(an['replies']), label),
                  not any(w.lower() in t.lower() for w in badwords), t)
    # 출발 파일 중복(SAN 에 파일 글자가 붙는 경우) 표기 확인
    dis = [m for m in mate_sans if re.match(r'^[KQRBN][a-h][1-8]?x', m)]
    for d in dis:
        R.chk('%s 출발 파일 중복 기보 %s 표기(KR)' % (pid, d), d in ko, ko)
        R.chk('%s 출발 파일 중복 기보 %s 표기(EN)' % (pid, d), d in en, en)
    # 옛 오답 문구가 남아 있지 않은지
    wrong = {'P508': ['Bf8'], 'P511': ['Bf8'], 'P512': ['Nb8']}.get(pid, [])
    for w in wrong:
        R.chk('%s 불가능한 수 %s 문구 없음' % (pid, w), w not in ko and w not in en and w not in hk and w not in he, (hk, ko))
    # 메이트 2개(대안)가 있으면 둘 다 적혀 있는지
    for r_uci, rv in an['replies'].items():
        for m in rv['mates']:
            R.chk('%s 응수 %s → 메이트 %s 표기(KR·EN)' % (pid, rv['san'], m['san']), m['san'] in ko and m['san'] in en, (m['san'], ko))


def replies_sq(san):
    # 응수 기보에서 착지 칸(예: Nb8 → b8, Nxd8 → d8, Bd8 → d8)
    m = re.search(r'([a-h][1-8])$', san)
    return m.group(1) if m else san


BOARD_JS = """() => {
  return [...document.querySelectorAll('#acadBoard .sq')].map(s => {
    const pc = s.querySelector('.pc');
    if (!pc || pc.style.display === 'none') return null;
    return (pc.classList.contains('b') ? 'b' : 'w') + pc.getAttribute('data-t');
  });
}"""


def board_map(js_arr):
    # chess.Board 와 비교할 dict: index(i=0 → a8) → 'wP' 형태
    return {i: v for i, v in enumerate(js_arr) if v}


def cb_map(board):
    # BOARD_JS 와 같은 표기: 흰 기물 'w'+종류 소문자, 검은 기물 'b'+종류 소문자
    out = {}
    for i in range(64):
        r, c = divmod(i, 8)
        piece = board.piece_at((7 - r) * 8 + c)   # python-chess: a1=0
        out[i] = (('w' if piece.color == chess.WHITE else 'b') + piece.symbol().lower()) if piece else None
    return {i: v for i, v in out.items() if v}


def sqname(i):
    return 'abcdefgh'[i % 8] + str(8 - i // 8)


def tap_acad(pg, sqn, wait=180):
    i = sq(sqn)
    b = pg.eval_on_selector('#acadBoard [data-i="%d"]' % i,
                            "e => { const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    pg.touchscreen.tap(b['x'], b['y'])
    pg.wait_for_timeout(wait)


def main():
    data = load_data()
    puzzles = {p['id']: p for p in data['puzzles']}
    anns = {}
    print('== 1. 독립 계산 (python-chess) ==')
    for pid in IDS:
        pz = puzzles[pid]
        an = analyze(pz)
        anns[pid] = an
        R.chk('%s sol %s 은 유일한 2수 메이트 첫 수' % (pid, an['san']), an['sols'] == [an['sol']], an['sols'])
        reps = {v['san']: [m['san'] for m in v['mates']] for v in an['replies'].values()}
        print('  ', pid, an['san'], '→ 흑 응수', reps)
        verify_text(pz, an)

    # == 2. 앱 안에서 퍼즐 데이터가 합법·목표 충족인지 (verifyAll) ==
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        pg.evaluate("() => { setLang('ko'); localStorage.removeItem('catchess_academy_v1'); }")
        va = pg.evaluate("() => { const v = __ccAcad.verifyAll(); return {ok:v.ok, bad:v.puzzles.filter(p=>!p.ok), n:v.puzzles.length, alts:v.puzzles.filter(p=>p.id>='P505'&&p.id<='P512').map(p=>({id:p.id, replies:p.replies, allMateNext:p.allMateNext, alts:p.alts, san:p.san}))}; }")
        R.chk('앱 verifyAll: 200문제 모두 합법·목표 충족', va['ok'] and va['n'] == 200, va['bad'][:2])
        print('   verifyAll P505~512:', va['alts'])

        pg.evaluate("() => { __ccAcad.open(); }"); pg.wait_for_timeout(350)

        # == 3. 실제 터치로 P505~P512 풀이 (화면에서 흑 응수 읽기) ==
        cat4 = [p['id'] for p in data['puzzles'] if p['cat'] == 4]
        for pid in IDS:
            idx = cat4.index(pid)
            pz = puzzles[pid]; an = anns[pid]
            pg.evaluate("(i) => { __ccAcad.startPuzzle(4, i); }", idx); pg.wait_for_timeout(350)
            init = cb_map(chess.Board(pz['fen']))
            got = board_map(pg.evaluate(BOARD_JS))
            R.chk('%s 화면 초기 국면 = FEN' % pid, got == init, (len(got), len(init)))
            sol = chess.Move.from_uci(pz['sol'])
            b = chess.Board(pz['fen'])
            frm = chess.square_name(sol.from_square); to = chess.square_name(sol.to_square)
            tap_acad(pg, frm); tap_acad(pg, to)
            pg.wait_for_timeout(120)
            mid = pg.evaluate("() => ({ph:__ccAcad.state().phase, msg:document.getElementById('acadMsg').textContent})")
            R.chk('%s 첫 수 %s 뒤 phase=reply' % (pid, an['san']), mid['ph'] == 'reply', mid)
            pg.wait_for_timeout(750)
            # 화면에서 흑 응수 읽기: 첫 수 뒤 국면과 비교
            b.push(sol)
            after_sol = cb_map(b)
            mid_board = board_map(pg.evaluate(BOARD_JS))
            reply_uci = None
            for r_uci in an['replies']:
                b2 = chess.Board(pz['fen']); b2.push(sol); b2.push(chess.Move.from_uci(r_uci))
                if cb_map(b2) == mid_board: reply_uci = r_uci
            st = pg.evaluate("() => ({ph:__ccAcad.state().phase, msg:document.getElementById('acadMsg').textContent})")
            R.chk('%s 화면에서 읽은 흑 응수 %s 는 합법 응수' % (pid, reply_uci), reply_uci in an['replies'] and st['ph'] == 'mate', (reply_uci, st))
            if reply_uci is None:
                pg.screenshot(path=str(SHOTS / ('r3901-%s-fail.png' % pid)))
                continue
            b.push(chess.Move.from_uci(reply_uci))
            mate = an['replies'][reply_uci]['mates'][0]
            mm = chess.Move.from_uci(mate['uci'])
            tap_acad(pg, chess.square_name(mm.from_square)); tap_acad(pg, chess.square_name(mm.to_square))
            pg.wait_for_timeout(350)
            fin = pg.evaluate("() => ({ph:__ccAcad.state().phase, msg:document.getElementById('acadMsg').textContent, solved:__ccAcad.state().solved, next:!document.getElementById('acadNextBtn').disabled})")
            R.chk('%s 메이트 %s 터치 → 정답 처리' % (pid, mate['san']), fin['ph'] == 'done' and fin['next'] and '정답' in fin['msg'], fin)
            R.chk('%s 채점 뒤 해설 = whyKo' % pid, pz['whyKo'] in fin['msg'], fin['msg'][:120])
            if pid in ('P506', 'P512'):
                pg.screenshot(path=str(SHOTS / ('r3901-%s-solution.png' % pid)))

        # == 4. 대안 메이트 수락 (P506 Rbxb8#, P511 Qxb8#) ==
        for pid, alt_uci in (('P506', 'b2b8'), ('P511', 'b2b8')):
            idx = cat4.index(pid); pz = puzzles[pid]; an = anns[pid]
            pg.evaluate("(i) => { __ccAcad.startPuzzle(4, i); }", idx); pg.wait_for_timeout(300)
            sol = chess.Move.from_uci(pz['sol'])
            tap_acad(pg, chess.square_name(sol.from_square)); tap_acad(pg, chess.square_name(sol.to_square))
            pg.wait_for_timeout(800)
            am = chess.Move.from_uci(alt_uci)
            tap_acad(pg, chess.square_name(am.from_square)); tap_acad(pg, chess.square_name(am.to_square))
            pg.wait_for_timeout(300)
            fin = pg.evaluate("() => ({ph:__ccAcad.state().phase, msg:document.getElementById('acadMsg').textContent})")
            alt_san = [m['san'] for v in an['replies'].values() for m in v['mates'] if m['uci'] == alt_uci][0]
            R.chk('%s 대안 메이트 %s 도 정답 처리' % (pid, alt_san), fin['ph'] == 'done' and '정답' in fin['msg'], fin)

        # == 5. 힌트·영어 문구 ==
        for pid in ('P506', 'P508', 'P511', 'P512'):
            idx = cat4.index(pid); pz = puzzles[pid]
            pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(150)
            pg.evaluate("(i) => { __ccAcad.startPuzzle(4, i); }", idx); pg.wait_for_timeout(250)
            tap_sel(pg, '#acadHintBtn', wait=200)
            hint = pg.evaluate("() => (document.querySelector('#acadMsg .hintline')||{}).textContent || ''")
            R.chk('%s 힌트(KR) = hintKo' % pid, pz['hintKo'] in hint, hint)
            pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(200)
            pg.evaluate("(i) => { __ccAcad.startPuzzle(4, i); }", idx); pg.wait_for_timeout(250)
            tap_sel(pg, '#acadHintBtn', wait=200)
            hint_en = pg.evaluate("() => (document.querySelector('#acadMsg .hintline')||{}).textContent || ''")
            R.chk('%s 힌트(EN) = hintEn' % pid, pz['hintEn'] in hint_en, hint_en)
            # 영어 정답 해설
            pg.evaluate("(i) => { __ccAcad.startPuzzle(4, i); }", idx); pg.wait_for_timeout(250)
            an = anns[pid]; sol = chess.Move.from_uci(pz['sol'])
            tap_acad(pg, chess.square_name(sol.from_square)); tap_acad(pg, chess.square_name(sol.to_square)); pg.wait_for_timeout(800)
            bd = board_map(pg.evaluate(BOARD_JS))
            reply_uci = None
            for u in an['replies']:
                b2 = chess.Board(pz['fen']); b2.push(sol); b2.push(chess.Move.from_uci(u))
                if cb_map(b2) == bd: reply_uci = u
            if reply_uci is None: reply_uci = next(iter(an['replies']))
            mate = an['replies'][reply_uci]['mates'][0]; mm = chess.Move.from_uci(mate['uci'])
            tap_acad(pg, chess.square_name(mm.from_square)); tap_acad(pg, chess.square_name(mm.to_square)); pg.wait_for_timeout(300)
            msg_en = pg.evaluate("() => document.getElementById('acadMsg').textContent")
            R.chk('%s EN 해설 = whyEn' % pid, pz['whyEn'] in msg_en, msg_en[:140])
            pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(120)

        R.chk('퍼즐 검증 중 페이지 오류 0', not errs, errs[:2])
        ctx.close(); br.close()

    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
