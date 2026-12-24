#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v50.1 — 할인 문제 집중 감사.

응용(app) 고/도전 + 비율(ratio) 고/도전에서 '할인' 문제를 1,000건 이상 모아
 · 정답: 정가×(100−할인%)/100 과 생성기 정답 일치 (독립 계산)
 · 보기 3개·중복 0·정답 유일·양의 정수
 · 오답 라벨: 문제 생성기의 원인 라벨이 값과 일치 (할인액/할인 전 가격/할인 대신 더함/±1/±10)
 · 조사: 숫자 바로 뒤 을/를·이/가·은/는·으로/로·과/와 받침 검산
 · 해설: 한/영 해설에 같은 식·정답이 들어 있고 계산이 참
 · 2단계 연속 할인('…할인 후 10% 한 번 더 할인' 등) 잔존 0건 — 전 단원·ALL 랜덤 표본까지 문자열 스캔
"""
import os, sys, time, json, functools, http.server, socketserver, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50-1')
PORT = int(os.environ.get('PORT', '9013'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
TAG = os.environ.get('TAG', 'v501')
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server(directory):
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), functools.partial(_Q, directory=directory))
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

JS = r"""
async (N) => {
  const txt = await (await fetch('./index.html', {cache:'no-store'})).text();
  const i0 = txt.indexOf('var PG=(function(){');
  const i1 = txt.indexOf('\n})();\n\n/* ================================================================\n   사운드', i0);
  const PG = (new Function('esc', 'isKR', 'return ' + txt.slice(i0 + 4, i1 + 5)))(
    (s) => String(s).replace(/[&<>]/g, c => c === '&' ? '&amp;' : (c === '<' ? '&lt;' : '&gt;')), () => true);
  const ver = (txt.match(/var MG_VER='([^']+)'/) || [])[1] || null;

  /* 조사 검산 (숫자 바로 뒤) */
  function josaClass(s) { const m = String(s).match(/(\d)(?:\.\d+)?$/); if (!m) return null; const d = +m[1];
    if (d===2||d===4||d===5||d===9) return 'none'; if (d===1||d===7||d===8) return 'rieul'; return 'cons'; }
  function josaExpected(cls, j) { switch (j) {
    case '을': case '를': return cls==='none'?'를':'을';
    case '이': case '가': return cls==='none'?'가':'이';
    case '은': case '는': return cls==='none'?'는':'은';
    case '으로': case '로': return (cls==='none'||cls==='rieul')?'로':'으로';
    case '과': case '와': return cls==='none'?'와':'과'; } return null; }
  function josaScan(s, where, out, kind, lv) {
    s = String(s||'');
    const re = /(\d+(?:\.\d+)?)(을|를|이|가|은|는|으로|로|과|와)(?=[\s.,!?)\]'"%~]|$)/g; let m;
    while ((m = re.exec(s))) { const cls = josaClass(m[1]); if (!cls) continue; const want = josaExpected(cls, m[2]);
      if (want !== m[2]) out.push({where, kind, lv, got:m[0], should:m[1]+want, text:s.slice(Math.max(0,m.index-16), m.index+m[0].length+10)}); }
  }

  const words = (p) => p.tokens.filter(t => t.k === 'w').map(t => t.ko).join(' ');
  const wordsEn = (p) => p.tokens.filter(t => t.k === 'w').map(t => t.en).join(' ');

  const BAD2 = /한 번 더 할인|10%\s*한 번 더|2차\s*할인|추가\s*할인|연속\s*할인|another 10%|then\s+another\s+\d+%|2nd discount|second discount/i;
  const T = { probed:0, discountApp:0, discountRatio:0, discountOther:0, twoStep:0, twoStepAfter:[],
    ansBad:0, notInt:0, choiceLen:0, dupChoice:0, ansUnique:0, negChoice:0, zeroChoice:0, nonIntChoice:0,
    misMissing:0, labelBad:0, misGeneric:0, josaBad:0, whyBad:0, whyEnBad:0, rangeBad:0, rateBad:0,
    allScanProbed:0 };
  const samples=[]; const josaSamples=[]; const labelSamples=[]; const afterSamples=[];
  const priceDist={}, rateDist={}, lvCount={};

  function checkDiscount(p, src, lv) {
    T.probed++;
    if (src==='app') T.discountApp++; else if (src==='ratio') T.discountRatio++; else T.discountOther++;
    lvCount[src+'/'+lv]=(lvCount[src+'/'+lv]||0)+1;
    const q = words(p), qe = wordsEn(p), why = p.why||'', whyEn = p.whyEn||'';
    const has2 = BAD2.test(q + ' ' + why + ' ' + whyEn + ' ' + qe);
    if (has2) { T.twoStep++; if (afterSamples.length<12) afterSamples.push({src, lv, q, why}); }
    // 할인 문제: '정가 P원 ... D% 할인' (비율 고: '할인한 가격', 응용 고: '할인하면 얼마', 응용 도전: '할인하면 얼마')
    const m = q.match(/정가\s*(\d+)원[^0-9]*?(\d+)%\s*할인/);
    if (!m) return;
    const P = +m[1], D = +m[2];
    priceDist[P]=(priceDist[P]||0)+1; rateDist[D]=(rateDist[D]||0)+1;
    const exp = P * (100 - D) / 100;
    const ans = p.ans.n / p.ans.d;
    if (!Number.isInteger(exp)) T.notInt++;
    if (ans !== exp) { T.ansBad++; if (samples.length<20) samples.push({src,lv,tag:'ans',q,ans,exp}); }
    const ch = p.choices.map(c => c.n / c.d);
    if (!p.choices || p.choices.length !== 3) T.choiceLen++;
    for (let i=0;i<ch.length;i++) for (let j=i+1;j<ch.length;j++) if (Math.abs(ch[i]-ch[j])<1e-9) T.dupChoice++;
    let hits=0; ch.forEach(v => { if (Math.abs(v-ans)<1e-9) hits++; });
    if (hits!==1) T.ansUnique++;
    ch.forEach(v => { const c = p.choices[ch.indexOf(v)];
      if (v < 0) T.negChoice++; if (Math.abs(v)<1e-9) T.zeroChoice++; if (Math.abs(v-Math.round(v))>1e-9) T.nonIntChoice++; });
    // 범위: 응용 도전(app/chal)은 정가 4000~12000·할인율 10~50
    if (src==='app' && lv==='chal') { if (P<4000 || P>12000 || P%1000!==0) T.rangeBad++; if (![10,20,25,30,40,50].includes(D)) T.rateBad++; }
    if (src==='app' && lv==='high') { if (P<2000 || P>9000 || P%1000!==0) T.rangeBad++; if (![10,20,25,30,40,50].includes(D)) T.rateBad++; }
    // 해설: 한글 해설에 같은 식과 정답
    const koNeed = '할인가 = 정가×(100−' + D + ')% = ' + P + '×' + (100-D) + '% = ' + ans + '원.';
    if (why.indexOf(koNeed) < 0) { T.whyBad++; if (samples.length<20) samples.push({src,lv,tag:'why',q,why,ans}); }
    const enNeed = (src==='ratio') ? ('Sale price = ' + P + '×' + (100-D) + '% = ' + ans + ' won.') : (P + '×(100−' + D + ')% = ' + ans + ' won.');
    if (whyEn.indexOf(enNeed) < 0 || /[가-힣]/.test(whyEn)) { T.whyEnBad++; if (samples.length<20) samples.push({src,lv,tag:'whyEn',q,whyEn,ans}); }
    // 오답 라벨 — 값 정합성
    const A = ans, discAmt = P*D/100, before = P, plus = P*(100+D)/100;
    const wrongVals = [];
    for (let i=0;i<ch.length;i++) {
      const v = ch[i]; if (Math.abs(v-A)<1e-9) continue;
      wrongVals.push(v);
      const mi = p.mis ? p.mis[i] : null;
      if (!mi || !mi.ko || !mi.en) { T.misMissing++; continue; }
      josaScan(mi.ko, 'mis', josaSamples, src, lv);
      const k = mi.ko; let ok = true, kindL = '';
      if (/할인액/.test(k)) { kindL='할인액'; ok = Math.abs(v - discAmt) < 1e-9; }
      else if (/할인 전|할인하기 전|원래 가격/.test(k)) { kindL='할인전가격'; ok = Math.abs(v - before) < 1e-9; }
      else if (/할인 대신/.test(k)) { kindL='할인대신더함'; ok = Math.abs(v - plus) < 1e-9; }
      else if (/1만큼 실수|정답과 1 차이/.test(k)) { kindL='±1'; ok = Math.abs(Math.abs(v-A)-1) < 1e-9; }
      else if (/자리값을 잘못/.test(k)) { kindL='±10/100'; ok = (Math.abs(Math.abs(v-A)-10)<1e-9 || Math.abs(Math.abs(v-A)-100)<1e-9); }
      else if (/문제의 조건에서/.test(k)) { kindL='app-fallback'; ok = false; T.misGeneric++; }
      else if (/정답과 헷갈리는|계산을 하나 잘못/.test(k)) { kindL='generic-fallback'; ok = false; T.misGeneric++; }
      else { kindL='other'; ok = false; }
      if (!ok) { T.labelBad++; if (labelSamples.length<20) labelSamples.push({src,lv,q,ans,choice:v,k,kindL}); }
    }
    // 보기 값 중복으로 같은 라벨이 서로 다른 값을 가리키는지(값이 다르면 라벨도 달라야 함) — ±1 동일 라벨은 허용
    // 조사: 문제·해설
    josaScan(q, 'q', josaSamples, src, lv);
    josaScan(why, 'why', josaSamples, src, lv);
  }

  /* 1) 응용(app): 난이도별 표본 */
  const plan = [['low',500],['mid',600],['high',2500],['chal',4500]];
  for (const [lv,n] of plan) for (let i=0;i<n;i++) {
    const p = PG.make('app', lv);
    if (/할인/.test(words(p))) checkDiscount(p, 'app', lv);
    T.allScanProbed++;
    if (BAD2.test(words(p) + ' ' + (p.why||'') + ' ' + (p.whyEn||''))) { T.twoStep++; if (afterSamples.length<12) afterSamples.push({src:'app-any', lv, q:words(p), why:p.why||''}); }
  }
  /* 2) 비율(ratio): 고/도전 표본 (할인·원가+이익 1단계 퍼센트 확인) */
  for (const [lv,n] of [['high',1200],['chal',800]]) for (let i=0;i<n;i++) {
    const p = PG.make('ratio', lv);
    if (/할인/.test(words(p))) checkDiscount(p, 'ratio', lv);
    T.allScanProbed++;
    if (BAD2.test(words(p) + ' ' + (p.why||'') + ' ' + (p.whyEn||''))) { T.twoStep++; if (afterSamples.length<12) afterSamples.push({src:'ratio-any', lv, q:words(p), why:p.why||''}); }
  }
  /* 3) ALL 랜덤 + 전 단원 소표본: 2단계 연속 할인 문자열 잔존 스캔 */
  const kinds = PG.KINDS.map(k => k.id);
  for (const lv of ['low','mid','high','chal']) for (const k of kinds) for (let i=0;i<40;i++) {
    const p = PG.make(k, lv);
    T.allScanProbed++;
    const txt2 = words(p) + ' ' + (p.why||'') + ' ' + (p.whyEn||'') + ' ' + wordsEn(p);
    if (BAD2.test(txt2)) { T.twoStep++; if (afterSamples.length<12) afterSamples.push({src:k, lv, q:words(p), why:p.why||''}); }
  }

  T.josaBad = josaSamples.length;
  const appDisc = T.discountApp;
  const checks = {
    'discount-app-samples>=1000': appDisc >= 1000,
    'discount-total-samples>=1000': (T.discountApp + T.discountRatio) >= 1000,
    'two-step-discount-residual==0': T.twoStep === 0,
    'discount-answer-exact': T.ansBad === 0 && T.notInt === 0,
    'choices:3-no-duplicate-single-answer': T.choiceLen === 0 && T.dupChoice === 0 && T.ansUnique === 0,
    'choices-positive-integers': T.negChoice === 0 && T.zeroChoice === 0 && T.nonIntChoice === 0,
    'wrong-labels-present': T.misMissing === 0,
    'wrong-labels-value-consistent': T.labelBad === 0,
    'no-generic-fallback-label': T.misGeneric === 0,
    'why-ko-exact': T.whyBad === 0,
    'why-en-exact': T.whyEnBad === 0,
    'chal-price-range-4000..12000': T.rangeBad === 0,
    'chal-rate-10..50': T.rateBad === 0,
    'korean-josa-after-number': T.josaBad === 0
  };
  return { version: ver, totals: T, checks, samples, josaSamples: josaSamples.slice(0,30), labelSamples, afterSamples,
           priceDist, rateDist, lvCount };
}
"""

def main():
    directory = os.environ.get('SERVE_DIR', '/workspace/tmp/serve')
    srv = start_server(directory)
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=ARGS)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ko-KR')
        pg = ctx.new_page(); logs = []
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        t0 = time.time()
        res = pg.evaluate(JS, 0)
        res['elapsed_s'] = round(time.time() - t0, 1)
        res['pageerrors'] = logs[:5]
        (ROOT / ('audit_discount_%s.json' % TAG)).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
        print('version', res.get('version'), 'elapsed', res['elapsed_s'], 's')
        print('TOTALS', json.dumps(res['totals'], ensure_ascii=False))
        cks = res['checks']
        print('DISCOUNT AUDIT CHECKS: %d/%d PASS' % (sum(1 for v in cks.values() if v), len(cks)))
        for k, v in cks.items(): print(('  PASS ' if v else '  FAIL ') + k)
        print('priceDist', dict(sorted(res['priceDist'].items(), key=lambda x: int(x[0]))))
        print('rateDist', dict(sorted(res['rateDist'].items(), key=lambda x: int(x[0]))))
        print('lvCount', res['lvCount'])
        for s in res['samples'][:10]: print('  sample', s)
        for s in res['labelSamples'][:10]: print('  labelBad', s)
        for s in res['josaSamples'][:10]: print('  josaBad', s)
        for s in res['afterSamples'][:10]: print('  twoStep', s)
        if logs: print('pageerrors', logs[:3])
        b.close()
    if srv: srv.shutdown()

if __name__ == '__main__':
    main()
