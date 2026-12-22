#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v50 — 명국 따라 두기 해설 수정 python-chess 검산.

이슈 #4 Codex v49 재검수(issuecomment-7946050128) 지적 5건 + 같은 종류의 해설 오류 2건을
python-chess 1.11.2 로 실제 국면(FEN·합법 수·공격 칸)과 대조한다.
"""
import re, json, pathlib, chess

HERE = pathlib.Path('/workspace/work/happystudy/qa/chess-v50-20261222')
PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
OUT = HERE / 'results-v50-verify.json'
RES = []


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:260] if extra != '' else ''))


html = PUB.read_text(encoding='utf-8')
raw = re.search(r'<script type="application/json" id="ccAcadData">(.*?)</script>', html, re.S).group(1)
DATA = json.loads(raw)
MA = DATA['masters']
op, m02, m04, sv = MA[0], MA[1], MA[3], MA[4]


def replay(g):
    b = chess.Board(g['fen'])
    states = []                       # states[i] = 국면 after ply i+1
    bad = []
    for i, mv in enumerate(g['moves'], 1):
        m = chess.Move.from_uci(mv['u'])
        if m not in b.legal_moves:
            bad.append('%d:illegal:%s:%s' % (i, mv['u'], b.fen())); break
        san = b.san(m)
        if san != mv['san']:
            bad.append('%d:san:%s!=%s' % (i, san, mv['san']))
        b.push(m)
        states.append(b.copy())
    return states, bad


# ── 0) 다섯 명국 74반수 전부 합법수 + SAN 일치 ──
total_plies = 0
all_bad = []
states = {}
for g in MA:
    st, bad = replay(g)
    states[g['id']] = st
    total_plies += len(g['moves'])
    all_bad += ['%s:%s' % (g['id'], x) for x in bad]
chk('V0 명국 5선 74반수 전부 합법수·SAN 일치 (python-chess 1.11.2)',
    not all_bad and total_plies == 74 and all(len(states[g['id']]) == len(g['moves']) for g in MA),
    (total_plies, all_bad[:4]))
chk('V0b 부팅 검증표시 ver=v50 · 공개본 🧪 0', "ver: 'v50'" in html and html.count('🧪') == 0,
    (re.search(r"ver: 'v\d+'", html).group(0), html.count('🧪')))

# ── R49-01 오페라 4/33: 2...d6 은 f8 비숍을 막고, c8 대각선은 열려 3...Bg4 가능 ──
b4 = states['M01'][3]                                  # after 2...d6
chk('R49-01 FEN after 2...d6', b4.fen() == 'rnbqkbnr/ppp2ppp/3p4/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 3', b4.fen())


def bishop_rays(board, sq):
    s = chess.parse_square(sq)
    dirs = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    out = []
    for dx, dy in dirs:
        x, y = chess.square_file(s) + dx, chess.square_rank(s) + dy
        while 0 <= x < 8 and 0 <= y < 8:
            q = chess.square(x, y)
            if board.piece_at(q):
                if board.piece_at(q).color != board.color_at(s):
                    out.append(chess.square_name(q))
                break
            out.append(chess.square_name(q))
            x += dx; y += dy
    return sorted(out)


c8r, f8r = bishop_rays(b4, 'c8'), bishop_rays(b4, 'f8')
chk('R49-01 c8 비숍 대각선 열림(g4 포함) · f8 비숍은 d6 폰이 막음(d6 불통과)',
    'g4' in c8r and 'd7' in c8r and 'd6' not in f8r and f8r == ['e7'], (c8r, f8r))
# 3.d4(백) 뒤 흑 차례에 3...Bg4 가 실제 오페라 게임 수순(6수)으로 합법
b4_w = b4.copy(); b4_w.push(chess.Move.from_uci('d2d4'))
m_bg4 = chess.Move.from_uci('c8g4')
san_bg4 = b4_w.san(m_bg4) if m_bg4 in b4_w.legal_moves else None
b4_after = b4_w.copy()
if san_bg4:
    b4_after.push(m_bg4)
chk('R49-01 3.d4 뒤 3...Bg4 합법 (2...d6 뒤 c8 비숍, 실제 수순 6수)',
    san_bg4 == 'Bg4' and b4_after.piece_at(chess.G4).symbol() == 'b' and op['moves'][5]['u'] == 'c8g4', san_bg4)
t4 = op['moves'][3]
chk('R49-01 해설 KR: f8 비숍 막힘 + c8 길 열림·3...Bg4 서술, 옛 오류(c8 막힘) 0',
    'f8 비숍의 길을 막' in t4['ko'] and 'c8 비숍의 길은 열려' in t4['ko'] and '3...Bg4' in t4['ko']
    and 'blocks the f8 bishop' in t4['en'] and '3...Bg4' in t4['en'] and 'c8 비숍의 길을 막' not in t4['ko'], t4['ko'])

# ── R49-02 오페라 12/33: 6...Nf6 — f6 나이트가 f3 퀸의 경로를 막아 f7 간접 방어 ──
b12 = states['M01'][11]                                # after 6...Nf6
chk('R49-02 FEN after 6...Nf6', b12.fen() == 'rn1qkb1r/ppp2ppp/5n2/4p3/2B1P3/5Q2/PPP2PPP/RNB1K2R w KQkq - 2 7', b12.fen())
att_f7 = sorted(chess.square_name(x) for x in b12.attackers(chess.WHITE, chess.F7))
b12_no = b12.copy(); b12_no.remove_piece_at(chess.F6)
att_no = sorted(chess.square_name(x) for x in b12_no.attackers(chess.WHITE, chess.F7))
def_f7 = sorted(chess.square_name(x) for x in b12.attackers(chess.BLACK, chess.F7))
f_line = [b12.piece_at(chess.square(5, r)) for r in range(2, 7)]   # f3..f7
chk('R49-02 f6 나이트가 f3 퀸 경로 차단(빼면 f3 퀸이 f7 공격자에 추가) · 나이트 자체는 f7 수비 아님 · f7 수비는 킹 e8 하나',
    att_f7 == ['c4'] and att_no == ['c4', 'f3'] and def_f7 == ['e8']
    and str(f_line[0]) == 'Q' and f_line[1] is None and f_line[2] is None and str(f_line[3]) == 'n' and str(f_line[4]) == 'p',
    (att_f7, att_no, def_f7, [str(p) if p else '-' for p in f_line]))
t12 = op['moves'][11]
chk('R49-02 해설 KR/EN: f3 퀸 경로를 막아 f7 간접 방어, 옛 오류(f7 지키러 옴) 0',
    'f3 퀸' in t12['ko'] and '간접' in t12['ko'] and 'f7' in t12['ko']
    and 'f3 queen' in t12['en'] and 'indirect' in t12['en'] and 'f7을 지키러' not in t12['ko'], t12['ko'])

# ── R49-03 오페라 25/33: 13.Rxd7 — 룩 외에 퀸·나이트로도 d7 되잡기 가능 ──
b25 = states['M01'][24]                                # after 13.Rxd7
chk('R49-03 FEN after 13.Rxd7', b25.fen() == '3rkb1r/p2Rqppp/5n2/1B2p1B1/4P3/1Q6/PPP2PPP/2K4R b k - 0 13', b25.fen())
caps = sorted(b25.san(m) for m in b25.legal_moves if m.to_square == chess.D7 and b25.is_capture(m))
chk('R49-03 d7 되잡기 합법 수 = Rxd7·Qxd7·Nxd7 세 가지',
    caps == ['Nxd7', 'Qxd7', 'Rxd7'], caps)
t25 = op['moves'][24]
chk('R49-03 해설 KR/EN: 룩·퀸·나이트 되잡기 모두 명시, 실전은 룩 · 옛 오류(반드시 되잡아야) 0',
    '룩뿐 아니라 퀸이나 나이트' in t25['ko'] and '실전에서는 룩' in t25['ko']
    and 'rook, the queen or even the knight' in t25['en'] and '반드시 되잡아야' not in t25['ko'], t25['ko'])

# ── R49-04 오페라 28/33: 14...Qe6 — d줄을 막지 않고 d7 룩을 대각선으로 수비 ──
b28 = states['M01'][27]                                # after 14...Qe6
chk('R49-04 FEN after 14...Qe6', b28.fen() == '4kb1r/p2r1ppp/4qn2/1B2p1B1/4P3/1Q6/PPP2PPP/2KR4 w k - 2 15', b28.fen())
d_file = [chess.square_name(chess.square(3, r)) for r in range(0, 8) if b28.piece_at(chess.square(3, r))]
def_d7 = sorted(chess.square_name(x) for x in b28.attackers(chess.BLACK, chess.D7))
chk('R49-04 e6 퀸은 d파일 칸이 아님 · d줄에는 d1 룩·d7 룩뿐 · e6 퀸이 d7 룩을 대각선으로 수비(공격자 e6·f6·e8)',
    d_file == ['d1', 'd7'] and chess.square_file(chess.E6) == 4 and 'e6' in def_d7
    and sorted(def_d7) == ['e6', 'e8', 'f6'] and b28.piece_at(chess.E6).symbol() == 'q', (d_file, def_d7))
t28 = op['moves'][27]
chk('R49-04 해설 KR/EN: d7 룩을 대각선으로 지킴, 옛 오류(d줄을 막아요) 0',
    'd7 룩을 대각선으로 지켜요' in t28['ko'] and 'defend the d7 rook along the diagonal' in t28['en']
    and 'd줄을 막아요' not in t28['ko'], t28['ko'])

# ── R49-05 사베드라 11/13: 6.c8=R — 퀸이면 ...Rc4+ 뒤 7.Qxc4 시점 스테일메이트 ──
b11 = states['M05'][9]                                 # before 6.c8=R (after 5...Rd4)
chk('R49-05 FEN before 6.c8=R', b11.fen() == '8/2P5/8/8/3r4/8/2K5/k7 w - - 9 6', b11.fen())
bq = b11.copy(); bq.push(chess.Move.from_uci('c7c8q'))
rc4 = chess.Move.from_uci('d4c4')
san_rc4 = bq.san(rc4) if rc4 in bq.legal_moves else None
bq2 = bq.copy(); bq2.push(rc4)
qxc4 = chess.Move.from_uci('c8c4')
san_qxc4 = bq2.san(qxc4) if qxc4 in bq2.legal_moves else None
bq3 = bq2.copy(); bq3.push(qxc4)
chk('R49-05 퀸 승급 → ...Rc4+ 체크 → 7.Qxc4 시점 체크 아님+스테일메이트',
    bq.is_stalemate() is False and san_rc4 == 'Rc4+' and bq2.is_check()
    and san_qxc4 == 'Qxc4' and bq3.is_stalemate() and not bq3.is_check(), (san_rc4, san_qxc4, bq3.fen()))
m_c8r = chess.Move.from_uci('c7c8r')
san_c8r = b11.san(m_c8r) if m_c8r in b11.legal_moves else None
br = b11.copy(); br.push(m_c8r)
chk('R49-05 룩 승급 c8=R 합법 · 흑 ...Ra4 응수 뒤 7.Kb3',
    san_c8r == 'c8=R' and chess.Move.from_uci('d4a4') in br.legal_moves, san_c8r)
br2 = br.copy(); br2.push(chess.Move.from_uci('d4a4'))
san_kb3 = br2.san(chess.Move.from_uci('c2b3')) if chess.Move.from_uci('c2b3') in br2.legal_moves else None
br2.push(chess.Move.from_uci('c2b3'))
chk('R49-05 6...Ra4 7.Kb3: b3 킹이 a4 룩을 공격 · 흑 차례',
    br2.is_attacked_by(chess.WHITE, chess.A4) and br2.turn == chess.BLACK and san_kb3 == 'Kb3', (san_kb3, br2.fen()))
# 7.Kb3 뒤 흑의 모든 합법 수는 룩을 잃거나(킹으로 잡기) 다음 수 Rc1# 위협
lose_all = True
t_mates = []
for bm in br2.legal_moves:
    t = br2.copy(); t.push(bm)
    m1 = []
    for wm in t.legal_moves:
        t2 = t.copy(); t2.push(wm)
        if t2.is_checkmate():
            m1.append(t.san(wm))
    if m1:
        t_mates.append((br2.san(bm), m1))
    # 룩을 바로 잡을 수 있나?
    cap_rook = [t.san(wm) for wm in t.legal_moves if t.is_capture(wm) and (wm.to_square == chess.A4 or wm.to_square == chess.C4 or wm.to_square == chess.B4 or wm.to_square == chess.A3)]
    if not m1 and not cap_rook:
        lose_all = False
chk('R49-05 7.Kb3 뒤 흑의 모든 합법 수는 Rc1# 위협 또는 룩 즉시 상실 (스테일메이트 아님)',
    lose_all and ['Rc1#'] in [x[1] for x in t_mates], t_mates[:3])
t11 = sv['moves'][10]
chk('R49-05 해설 KR/EN: ...Rc4+! 체크 → 7.Qxc4 순간 스테일메이트(무승부) 명시 · Ra8# 위협 유지',
    '...Rc4+!' in t11['ko'] and '7.Qxc4' in t11['ko'] and '받는 순간 스테일메이트' in t11['ko'] and 'Ra8#' in t11['ko']
    and '...Rc4+!' in t11['en'] and '7.Qxc4' in t11['en'] and 'stalemate' in t11['en'] and 'on the spot' in t11['en']
    and '...Rc4+로 스테일메이트가 됐어요' not in t11['ko'], t11['ko'])
chk('R49-05 퀸 오답 풀이(promoWrong.q)도 ...Rc4+! → 7.Qxc4 스테일메이트와 일치',
    '...Rc4+!' in sv['moves'][10]['promoWrong']['q']['ko'] and '7.Qxc4' in sv['moves'][10]['promoWrong']['q']['ko']
    and '스테일메이트' in sv['moves'][10]['promoWrong']['q']['ko']
    and '7.Qxc4' in sv['moves'][10]['promoWrong']['q']['en'])

# ── 추가 점검(같은 종류의 해설 오류): M02 6수 3...Nf6 · M04 4.Nc3 ──
b_m02 = states['M02'][5]                               # after 3...Nf6
att_h5 = sorted(chess.square_name(x) for x in b_m02.attackers(chess.BLACK, chess.H5))
def_m02_f7 = sorted(chess.square_name(x) for x in b_m02.attackers(chess.BLACK, chess.F7))
f6_attacks = sorted(chess.square_name(x) for x in b_m02.attacks(chess.F6))
chk('V-M02 3...Nf6: f6 나이트는 h5 퀸을 공격하지만 f7은 수비하지 않음(수비는 킹 e8뿐)',
    att_h5 == ['f6'] and def_m02_f7 == ['e8'] and 'h5' in f6_attacks and 'f7' not in f6_attacks
    and b_m02.piece_at(chess.H5).symbol() == 'Q', (att_h5, def_m02_f7))
t_m02 = m02['moves'][5]
chk('V-M02 해설 KR/EN: h5 퀸 공격일 뿐 f7은 지켜지지 않음(킹 하나뿐) · 3...g6! 안내 유지 · 옛 오류(f7을 지키려) 0',
    'h5의 퀸을 공격' in t_m02['ko'] and 'f7은 지켜지지 않아요' in t_m02['ko'] and '킹 하나뿐' in t_m02['ko']
    and '3...g6!' in t_m02['ko'] and 'attacks the queen on h5' in t_m02['en'] and 'leaves f7 undefended' in t_m02['en']
    and 'f7을 지키려' not in t_m02['ko'], t_m02['ko'])
t_m04 = m04['moves'][6]
chk('V-M04 4.Nc3 해설: 레갈의 함정 주인공 이름 "레갈" (옛 오류 "모피" 0)',
    '레갈은 나이트를' in t_m04['ko'] and '모피' not in t_m04['ko'], t_m04['ko'])
chk('V-M01 오페라 게임 밖 "모피" 오용 0 (M04 포함 명국 데이터 전체)',
    all(('모피' not in mv.get('ko', '')) for g in MA if g['id'] != 'M01' for mv in g['moves']))

# ── 옛 오류 문구가 공개본 어디에도 남지 않음 ──
old_bad = ['c8 비숍의 길을 막아요', 'f7을 지키러 와요', '반드시 되잡아야 해요', 'e6로 와서 d줄을 막아요',
           '...Rc4+로 스테일메이트가 됐어요', 'f7을 지키려 해요', '모피는 나이트를', 'Nf6 tries to guard f7',
           "blocks the c8 bishop", 'comes out to guard f7', "Black's rook must recapture", 'to block."']
found = [s for s in old_bad if s in html]
chk('V-OLD 수정 전 오류 문구 8종 공개본에 0건', not found, found)

ok = sum(1 for r in RES if r['ok'])
json.dump(RES, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('\n==== verify-v50: %d/%d PASS ====' % (ok, len(RES)))
for r in RES:
    if not r['ok']:
        print('  FAIL:', r['name'], r['extra'])
