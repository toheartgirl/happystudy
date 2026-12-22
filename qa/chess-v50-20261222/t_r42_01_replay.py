#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v43 R42-01 — 확정 수순 재생(netRebuildFromList) 단위 검증.

종료 패킷의 확정 수순으로 보드를 되돌릴 때 캐슬링·앙파상·승격·일반 수가 모두
원래 상태와 똑같이 재생되는지, 불법 수순은 상태를 바꾸지 않고 false 인지 확인한다.
"""
import json, sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, sq

PORT = 10165
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r42-01-replay')

JS = r"""
() => {
  const out = {};
  function bstr(s){ const o=[]; for (let i=0;i<64;i++){ const p=s.b[i]; if(p) o.push(i+':'+p.c+p.t); } return o.join(','); }
  function drive(s0, coords){
    let s = s0; const moves = [];
    for (const c of coords){
      const [f,t,p] = c;
      const lm = legalMoves(s).filter(m => m.from===f && m.to===t && (m.promo||null)===(p||null));
      if (!lm.length) return { err: 'illegal ' + JSON.stringify(c), moves: moves };
      const mv = lm[0];
      moves.push([mv.from, mv.to, mv.promo || null]);
      s = applyMove(s, mv);
    }
    return { s: s, moves: moves };
  }
  function check(name, s0, coords, extra){
    const d = drive(s0, coords);
    out[name] = Object.assign({ err: d.err || '', expect: d.s ? bstr(d.s) : null, moves: d.moves });
    if (d.err) return;
    const saved = JSON.stringify(st.b);
    const ok = netRebuildFromList(d.moves);
    out[name].rebuilt = ok;
    out[name].got = bstr(st);
    out[name].same = ok && bstr(st) === bstr(d.s);
    out[name].nm = NET.moves.length;
    out[name].hist = hist.length;
    out[name].mlog = moveLog.length;
    out[name].last = lastMove ? [lastMove.from, lastMove.to] : null;
    out[name].expectLast = d.moves.length ? [d.moves[d.moves.length-1][0], d.moves[d.moves.length-1][1]] : null;
    if (extra) Object.assign(out[name], extra(d, s0));
    out[name].stateRestoredOnFail = (JSON.stringify(st.b) !== saved);
  }
  window.__replayTest = function(){
    out.reset = {};
    // 1. 오프닝 + 양쪽 캐슬링 (1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5 4.O-O Nf6 5.d3 O-O)
    check('castle', freshState(), [[52,36,null],[12,28,null],[62,45,null],[1,18,null],[61,34,null],[5,26,null],[60,62,null],[6,21,null],[51,43,null],[4,6,null]]);
    // 2. 앙파상 (1.e4 a6 2.e5 d5 3.exd6) — d6 = 19
    check('ep', freshState(), [[52,36,null],[8,16,null],[36,28,null],[11,27,null],[28,19,null]], (d, s0)=>{
      const r = {}; r.d5Empty = !st.b[27]; r.d6WhitePawn = !!(st.b[19] && st.b[19].c==='w' && st.b[19].t==='p'); r.epSquare = st.ep;
      return r;
    });
    // 3. 승격 — 1.e4 f5 2.exf5 g5 3.fxg6 a6 4.gxh7 b6 5.hxg8=Q / =N (g8 나이트 포획 승격)
    const promoLine = [[52,36,null],[13,29,null],[36,29,null],[14,30,null],[29,22,null],[8,16,null],[22,15,null],[9,17,null]];
    check('promoQ', freshState(), promoLine.concat([[15,6,'q']]));
    check('promoN', freshState(), promoLine.concat([[15,6,'n']]));
    // 4. 불법 수순 — 상태를 바꾸지 않고 false
    const before = bstr(st); const nmBefore = NET.moves.length; const hBefore = hist.length;
    const r1 = netRebuildFromList([[52,36,null],[52,36,null]]);
    out.illegal = { r: r1, unchanged: bstr(st) === before, nmSame: NET.moves.length === nmBefore, histSame: hist.length === hBefore };
    const r2 = netRebuildFromList([[0,63,null]]);
    out.illegal2 = { r: r2, unchanged: bstr(st) === before };
    // 5. 빈 수순 — 초기 상태
    const r3 = netRebuildFromList([]);
    out.empty = { r: r3, fresh: bstr(st) === bstr(freshState()), nm: NET.moves.length, ma: NET.movesApplied };
    // 6. {f,t,p} 객체 형식도 받는다
    const d = drive(freshState(), [[52,36,null],[12,28,null]]);
    const r4 = netRebuildFromList([{f:52,t:36,p:null},{f:12,t:28,p:null}]);
    out.objForm = { r: r4, same: bstr(st) === bstr(d.s), nm: NET.moves.length };
    return out;
  };
  return true;
}
"""


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='load', timeout=30000); pg.wait_for_timeout(600)
        pg.evaluate(JS)
        o = pg.evaluate("() => window.__replayTest()")
        print(json.dumps(o, ensure_ascii=False)[:1500])
        c = o['castle']
        R.chk('R1 캐슬링 포함 10수 재생: 원래 상태와 완전 동일 · NET.moves 10 · hist 10 · moveLog 10',
              c['rebuilt'] and c['same'] and c['nm'] == 10 and c['hist'] == 10 and c['mlog'] == 10 and c['last'] == c['expectLast'], (c['rebuilt'], c['same'], c['nm'], c['hist'], c['mlog'], c['last']))
        R.chk('R1b 캐슬링 뒤 흰 킹 g1(62)·룩 f1(61), 검 킹 g8(6)·룩 f8(5) 에 있다',
              '62:wk' in c['got'] and '61:wr' in c['got'] and '6:bk' in c['got'] and '5:br' in c['got'] and '60:' not in c['got'] and '63:' not in c['got'], c['got'][:160])
        e = o['ep']
        R.chk('R2 앙파상 재생: e5→d6 흰 폰 · d5 검 폰 제거 · 상태 동일', e.get('rebuilt') and e.get('same') and e.get('d5Empty') and e.get('d6WhitePawn'), (e.get('err'), e.get('rebuilt'), e.get('same'), e.get('d5Empty'), e.get('d6WhitePawn')))
        q = o['promoQ']
        R.chk('R3 승격(퀸) 재생: g8 에 흰 퀸 · 흑 나이트 제거 · moveLog p=q · 9수', q.get('rebuilt') and q.get('same') and '6:wq' in (q.get('got') or '') and q.get('mlog') == 9 and q.get('nm') == 9, (q.get('err'), q.get('rebuilt'), q.get('same'), (q.get('got') or '')[:60]))
        n = o['promoN']
        R.chk('R3b 승격(나이트) 재생: g8 에 흰 나이트 · 상태 동일', n.get('rebuilt') and n.get('same') and '6:wn' in (n.get('got') or ''), (n.get('err'), n.get('rebuilt'), n.get('same'), (n.get('got') or '')[:60]))
        i1 = o['illegal']; i2 = o['illegal2']
        R.chk('R4 불법 수순은 false 이고 보드·NET.moves·hist 를 그대로 둔다', i1['r'] is False and i1['unchanged'] and i1['nmSame'] and i1['histSame'], i1)
        R.chk('R4b 범위 밖 수(a1→h8)도 false · 상태 그대로', i2['r'] is False and i2['unchanged'], i2)
        em = o['empty']
        R.chk('R5 빈 확정 수순은 초기 상태로 되돌림 · NET.moves 0 · movesApplied 0', em['r'] is True and em['fresh'] and em['nm'] == 0 and em['ma'] == 0, em)
        ob = o['objForm']
        R.chk('R6 {f,t,p} 객체 형식 확정 수순도 재생', ob['r'] is True and ob['same'] and ob['nm'] == 2, ob)
        R.chk('R7 페이지 오류 0', not errs, errs[:1])
        br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
