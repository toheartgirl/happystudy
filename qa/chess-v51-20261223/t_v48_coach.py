#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v48 — 냥코치 전술·엔드게임 코칭 심화 검증 (단위)
  ① studyEval: 포크 · 핀 · 스큐어 · 디스커버드 체크 · 더블 체크 · 전개 · 중앙 장악 · 킹 앞 폰 · 퀸 조기
  ② studyAfterAI: 상대의 포크 경고(체크 겸 포크 포함) · 오프닝 체크리스트(상황별) · 엔드게임 안내
  ③ studyHint: 오프닝 원칙 순서 · 킹+룩 메이트 · 폰 승급 힌트
  ④ 영어 모드: 모든 문구에 한글 0자
"""
import sys, re
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v51-20261223')
from common import SHOTS, NO_SW, serve, launch, new_ctx, Res

PORT = 10181
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('v48-coach')

JS = r"""
() => {
  var PARSE = __ccAcad.parseFen, SQN = __ccAcad.sqFromName, SN = __ccAcad.sqName;
  function st0(fen){ return PARSE(fen); }
  function pick(fen, uci){
    var st = __ccAcad.parseFen(fen), f = __ccAcad.sqFromName(uci.slice(0,2)), t = __ccAcad.sqFromName(uci.slice(2,4));
    var lm = legalMoves(st);
    for (var i=0;i<lm.length;i++) if (lm[i].from===f && lm[i].to===t) return { st: st, mv: lm[i], after: applyMove(st, lm[i]) };
    return null;
  }
  function ev(fen, uci, scen){
    var x = pick(fen, uci); if (!x) return { missing: true };
    var o = __ccCoach.studyEval(x.st, x.mv, x.after, scen || 'free');
    return { grade: o.grade, icon: o.icon, tag: o.tag, ko: o.tipKo, en: o.tipEn, better: o.better ? o.better.san : null };
  }
  var out = {};
  /* 1. 포크 칭찬: Nb5-c7+ 킹(e8)·룩(a8) 동시 공격 */
  out.fork = ev('r3k3/8/8/1N6/8/8/8/6K1 w - - 0 1', 'b5c7');
  /* 2. 핀 칭찬: Bd3-b5 가 c6 나이트를 e8 킹에 묶음 */
  out.pin = ev('4k3/8/2n5/8/8/3B4/8/4K3 w - - 0 1', 'd3b5');
  /* 3. 스큐어 칭찬: Ra1-e1+ 체크, 뒤에 e7 퀸 */
  out.skewer = ev('8/4q3/8/4k3/8/8/8/R6K w - - 0 1', 'a1e1');
  /* 4. 디스커버드 체크: Nc6-d4 가 b5 비숍의 e8 대각선을 엶 */
  out.disc = ev('4k3/8/2N5/1B6/8/8/8/6K1 w - - 0 1', 'c6d4');
  /* 5. 더블 체크: Rd7-d8+ (룩 직접 체크 + b5 비숍 대각선 체크) */
  out.dbl = ev('4k3/3R4/8/1B4B1/8/8/8/6K1 w - - 0 1', 'd7d8');
  /* 6. 전개: 1.Nf3 */
  out.dev = ev('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', 'g1f3');
  /* 7. 중앙 폰: 1.e4 */
  out.center = ev('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', 'e2e4');
  /* 8. 킹 앞 폰: 1.g4 */
  out.kingpawn = ev('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', 'g2g4');
  /* 9. 퀸 조기: 1.e4 e5 2.Qh5 */
  out.earlyq = ev('rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2', 'd1h5');
  /* 10. 포크 경고(체크 겸 포크): 흑 Nb4-c2+ 가 백 킹 e1·퀸 a1 동시 공격 */
  (function(){
    var x = pick('1k6/8/8/8/1n6/8/8/Q3K3 b - - 0 1', 'b4c2');
    var o = __ccCoach.studyAfterAI(x.after, null, x.mv, x.st, 'free');
    out.forkWarn = { icon: o.icon, kind: o.kind, ko: o.ko, en: o.en };
  })();
  /* 11. 핀 경고: 흑 Bc5-b4 가 백 나이트 c3 를 킹 e1 에 묶음 */
  (function(){
    var x = pick('4k3/8/8/2b5/8/2N5/8/4K1R1 b - - 0 1', 'c5b4');
    var o = __ccCoach.studyAfterAI(x.after, null, x.mv, x.st, 'free');
    out.pinWarn = { icon: o.icon, kind: o.kind, ko: o.ko, en: o.en };
  })();
  /* 12. 오프닝 체크리스트(상황별): 1.e4 e5 */
  (function(){
    var x = pick('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', 'e2e4');
    var y = pick('rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1', 'e7e5');
    var o = __ccCoach.studyAfterAI(y.after, null, y.mv, x.after, 'opening');
    out.openList = { icon: o.icon, ko: o.ko, en: o.en };
  })();
  /* 13. 상황별 힌트 */
  var h1 = __ccCoach.studyHint(st0('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'), 150, 'opening');
  out.hOpening = h1 ? { from: SN(h1.from), to: SN(h1.to), san: h1.san, ko: h1.whyKo, en: h1.whyEn } : null;
  var h2 = __ccCoach.studyHint(st0('8/8/8/4k3/8/8/8/R3K3 w - - 0 1'), 150, 'rook');
  out.hRook = h2 ? { from: SN(h2.from), to: SN(h2.to), san: h2.san, ko: h2.whyKo, en: h2.whyEn } : null;
  var h3 = __ccCoach.studyHint(st0('8/3k4/8/8/3PK3/8/8/8 w - - 0 1'), 150, 'promo');
  out.hPromo = h3 ? { from: SN(h3.from), to: SN(h3.to), san: h3.san, ko: h3.whyKo, en: h3.whyEn } : null;
  /* 14. 기본 힌트(자유 대국) — 전술 이름 포함(시작 국면 전개 수) */
  var h4 = __ccCoach.studyHint(st0('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'), 150, 'free');
  out.hFree = h4 ? { from: SN(h4.from), to: SN(h4.to), san: h4.san, ko: h4.whyKo, en: h4.whyEn } : null;
  return out;
}
"""

JS_EN = r"""
() => {
  function pick(fen, uci){
    var st = __ccAcad.parseFen(fen), f = __ccAcad.sqFromName(uci.slice(0,2)), t = __ccAcad.sqFromName(uci.slice(2,4));
    var lm = legalMoves(st);
    for (var i=0;i<lm.length;i++) if (lm[i].from===f && lm[i].to===t) return { st: st, mv: lm[i], after: applyMove(st, lm[i]) };
    return null;
  }
  var out = [];
  var cases = [
    ['r3k3/8/8/1N6/8/8/8/6K1 w - - 0 1','b5c7','free'],
    ['4k3/8/2n5/8/8/3B4/8/4K3 w - - 0 1','d3b5','free'],
    ['8/4q3/8/4k3/8/8/8/R6K w - - 0 1','a1e1','free'],
    ['4k3/8/2N5/1B6/8/8/8/6K1 w - - 0 1','c6d4','free'],
    ['4k3/3R4/8/1B4B1/8/8/8/6K1 w - - 0 1','d7d8','free'],
    ['rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1','g1f3','free'],
    ['rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1','g2g4','free'],
    ['rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2','d1h5','free'],
    ['rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1','e2e4','free']
  ];
  for (var i=0;i<cases.length;i++){
    var x = pick(cases[i][0], cases[i][1]);
    var o = __ccCoach.studyEval(x.st, x.mv, x.after, cases[i][2]);
    out.push({ ko: o.tipKo, en: o.tipEn });
  }
  var x2 = pick('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', 'e2e4');
  var y2 = pick('rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1', 'e7e5');
  var a = __ccCoach.studyAfterAI(y2.after, null, y2.mv, x2.after, 'opening');
  var b = __ccCoach.studyAfterAI(y2.after, null, y2.mv, x2.after, 'rook');
  var c = __ccCoach.studyAfterAI(y2.after, null, y2.mv, x2.after, 'promo');
  out.push({ ko: a.ko, en: a.en }, { ko: b.ko, en: b.en }, { ko: c.ko, en: c.en });
  var xf = pick('1k6/8/8/8/1n6/8/8/Q3K3 b - - 0 1', 'b4c2');
  var f = __ccCoach.studyAfterAI(xf.after, null, xf.mv, xf.st, 'free');
  out.push({ ko: f.ko, en: f.en });
  var h = __ccCoach.studyHint(__ccAcad.parseFen('8/8/8/4k3/8/8/8/R3K3 w - - 0 1'), 150, 'rook');
  var h2 = __ccCoach.studyHint(__ccAcad.parseFen('8/3k4/8/8/3PK3/8/8/8 w - - 0 1'), 150, 'promo');
  var h3 = __ccCoach.studyHint(__ccAcad.parseFen('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1'), 150, 'opening');
  out.push({ ko: h.whyKo, en: h.whyEn }, { ko: h2.whyKo, en: h2.whyEn }, { ko: h3.whyKo, en: h3.whyEn });
  return out;
}
"""

HANGUL = re.compile('[\uac00-\ud7a3]')


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, _ = launch(pw)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('console', lambda m: errs.append((m.type, m.text)) if (m.type == 'error' and 'AudioContext' not in m.text) else None)
        pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
        pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(150)
        d = pg.evaluate(JS)

        f = d['fork']
        R.chk('C1 포크 칭찬: Nb5-c7+ → 포크·킹·룩 언급 · grade great · tag fork', (not f.get('missing')) and f['tag'] == 'fork' and f['grade'] == 'great' and '포크' in f['ko'] and '킹' in f['ko'] and '룩' in f['ko'], f)
        p = d['pin']
        R.chk('C2 핀 칭찬: Bd3-b5 → 핀! · tag pin · grade good · c6 언급', p['tag'] == 'pin' and p['grade'] == 'good' and '핀' in p['ko'] and 'c6' in p['ko'], p)
        s = d['skewer']
        R.chk('C3 스큐어 칭찬: Ra1-e1+ → 스큐어! · 뒤의 퀸 언급 · grade great', s['tag'] == 'skewer' and s['grade'] == 'great' and '스큐어' in s['ko'] and '퀸' in s['ko'], s)
        dc = d['disc']
        R.chk('C4 디스커버드 체크 칭찬: Nc6-d4 → 디스커버드 체크 · grade great', dc['tag'] == 'discovered_check' and dc['grade'] == 'great' and '디스커버드 체크' in dc['ko'], dc)
        db = d['dbl']
        R.chk('C5 더블 체크 칭찬: Rd7-d8+ → 더블 체크 · grade great', db['tag'] == 'double_check' and db['grade'] == 'great' and '더블 체크' in db['ko'], db)
        dv = d['dev']
        R.chk('C6 전개 칭찬: 1.Nf3 → 전개 · grade good', dv['tag'] == 'develop' and dv['grade'] == 'good' and '전개' in dv['ko'], dv)
        ct = d['center']
        R.chk('C7 중앙 폰 칭찬: 1.e4 → 중앙 폰 (기존 유지)', ct['tag'] == 'center' and '중앙 폰' in ct['ko'], ct)
        kp = d['kingpawn']
        R.chk('C8 킹 앞 폰 경고: 1.g4 → 킹 안전 · grade inaccuracy · 캐슬링 언급', kp['tag'] == 'king_pawn' and kp['grade'] == 'inaccuracy' and '킹 안전' in kp['ko'] and '캐슬링' in kp['ko'], kp)
        eq = d['earlyq']
        R.chk('C9 퀸 조기 경고: 2.Qh5 → 퀸을 일찍 · 전개 언급', eq['tag'] == 'early_queen' and '퀸을 일찍' in eq['ko'], eq)
        fw = d['forkWarn']
        R.chk('C10 상대 포크 경고(체크 겸 포크): 흑 Nc2+ → ⚠️ 포크! 킹·퀸 동시 공격 · kind bad', '포크' in fw['ko'] and '킹' in fw['ko'] and '퀸' in fw['ko'] and fw['kind'] == 'bad' and fw['icon'] == '⚠️', fw)
        pw_ = d['pinWarn']
        R.chk('C11 상대 핀 경고: 흑 Bb4 → 📌 핀! 내 나이트 c3 가 킹을 가림 · kind bad', '핀' in pw_['ko'] and 'c3' in pw_['ko'] and '킹' in pw_['ko'] and pw_['kind'] == 'bad', pw_)
        ol = d['openList']
        R.chk('C12 오프닝 체크리스트(상황별): 1.e4 뒤 → ✓ 중앙 폰 · ☐ 나이트 전개 · ☐ 비숍 전개 · ☐ 캐슬링', '오프닝 체크리스트' in ol['ko'] and '✓ 중앙 폰' in ol['ko'] and '☐ 캐슬링' in ol['ko'] and '☐ 나이트 전개' in ol['ko'], ol)
        ho = d['hOpening']
        R.chk('C13 오프닝 힌트: 첫 수 e4/d4 + 첫 번째 원칙', ho and ho['to'] in ('e4', 'd4') and '첫 번째 원칙' in ho['ko'], ho)
        hr = d['hRook']
        R.chk('C14 킹+룩 힌트: 룩/킹 수 + 룩으로 공간을 좁히기/킹 끌어오기 설명', hr and hr['from'] in ('a1', 'e1') and ('룩' in hr['ko'] and '킹' in hr['ko']), hr)
        hp = d['hPromo']
        R.chk('C15 폰 승급 힌트: 폰/킹 수 + 승급 설명', hp and hp['from'] in ('d4', 'e4') and ('폰' in hp['ko'] and ('승급' in hp['ko'] or '퀸' in hp['ko'])), hp)
        hf = d['hFree']
        R.chk('C16 자유 대국 힌트: 시작 국면 → 전개/중앙 수와 이유', hf and hf['from'] in ('e2', 'd2', 'g1', 'b1') and len(hf['ko']) > 3, hf)

        # 영어 모드: 모든 문구에 한글 0자
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(200)
        en = pg.evaluate(JS_EN)
        bad = []
        for i, o in enumerate(en):
            if HANGUL.search(o['en']) or not o['en'] or not o['ko']:
                bad.append((i, o['ko'], o['en']))
        R.chk('C17 EN: 모든 코칭 문구 쌍언어(EN에 한글 0자 · 빈 문구 0)', not bad, bad[:3])
        R.chk('C18 EN 전술 이름: Fork/Pin/Skewer/Discovered/Double 포함', 'Fork' in en[0]['en'] and 'Pin' in en[1]['en'] and 'Skewer' in en[2]['en'] and 'Discovered check' in en[3]['en'] and 'Double check' in en[4]['en'],
              [en[0]['en'], en[1]['en'], en[2]['en'], en[3]['en'], en[4]['en']])
        R.chk('C19 EN 오프닝 체크리스트·상황별 안내', 'Opening checklist' in en[9]['en'] and 'king' in en[10]['en'].lower() and 'mate' in en[10]['en'].lower() and 'pawn' in en[11]['en'].lower(), [en[9]['en'], en[10]['en'], en[11]['en']])
        pg.evaluate("() => setLang('ko')")

        R.chk('C20 콘솔 오류 0', len(errs) == 0, errs[:4])
        br.close()
    R.dump()


if __name__ == '__main__':
    main()
