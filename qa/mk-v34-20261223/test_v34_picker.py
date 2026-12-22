#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""중학 국어 v33 — R32-01 단원 분량 안내 전수 대조 + 재현 화면 검증.

  · exhaustive: 학년 4(중1·중2·중3·고1) × 난이도 3(전체·기본·심화) × 영역 4 × 모든 단원(226)
                → 피커 단원 카드에 표시된 문항 수(em 문구·.cnt 배지) === 실제 단원 시작 후 #qpos 분모
                → 픽커 머리 합계 === 카드 합계 === '전체 풀기' 버튼 수 === 실제 전체 풀기 분모
  · stair     : 문법·문학 3단계 계단 합계 === 그 단계 카드 합계, 단계 화면 카드 = 그 단계 단원, 현대 문학 탭 카드 = step 없는 단원
  · repro     : Codex R32-01 재현 3건(중1 몸의 낱말·문맥 적용, 중3 기본)의 실제 화면과 스크린샷
  · console   : 페이지 예외·콘솔 오류 0

로컬 서버: /workspace/work 루트 127.0.0.1:8895. 라이브: MK_URL 환경변수.
"""
import json, os, sys, time, re, threading, functools, http.server, socketserver
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from browser_helper import sync_playwright, launch, ARGS_MULTI

ROOT = Path('/workspace/work/happystudy/qa/mk-v34-20261223')
SHOTS = ROOT / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
URL = os.environ.get('MK_URL', 'http://127.0.0.1:8895/happystudy/middle-korean/')
RESULTS = []
CUR = {'group': ''}
GRADES = [('m1', '예비중·중1'), ('m2', '중2'), ('m3', '중3'), ('h1', '고1 공통')]
LEVELS = ['all', '기본', '심화']
AREAS = ['reading', 'literature', 'grammar', 'vocab']
ALL_VIEW = {'reading': None, 'vocab': None, 'grammar': 'all', 'literature': 'all'}


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def start_local_server():
    if os.environ.get('MK_URL'):
        return None
    handler = functools.partial(_QuietHandler, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', 8895), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    time.sleep(0.4)
    return srv


def chk(name, cond, extra=''):
    RESULTS.append({'group': CUR['group'], 'name': name, 'ok': bool(cond), 'extra': str(extra)[:800]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if str(extra) else ''), flush=True)


def shot(pg, name):
    try:
        pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception:
        pass


def attach(pg):
    pg.set_default_timeout(20000)
    pg._errs = []
    pg._cons = []
    pg.on('pageerror', lambda e: pg._errs.append(str(e)))
    pg.on('console', lambda m: pg._cons.append(m.text) if m.type == 'error' else None)
    return pg


def enter(pg):
    pg.wait_for_timeout(300)
    if pg.evaluate("document.body.classList.contains('ts-on')"):
        pg.evaluate("document.getElementById('tsStart').click()")
        pg.wait_for_timeout(200)


# ---------------------------------------------------------------- 전수 스윕 (페이지 안에서 실행)
SWEEP_JS = r"""
async ({areaId, allView}) => {
  const q = s => document.querySelector(s);
  const raf = () => new Promise(r => requestAnimationFrame(() => r(true)));
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const isQuiz = () => !q('#quiz').hidden;
  const isHome = () => !q('#home').hidden;
  const out = { area: areaId, cards: [], header: '', allBtn: '', totalActual: null, rows: [], stairs: [], viewCards: {} };

  function openPicker(pv){
    const card = q('[data-act="area"][data-arg="' + areaId + '"]');
    if(!card) throw new Error('no home area card ' + areaId);
    card.click();
    if(pv){
      const tab = q('#pickBody [data-pv="' + pv + '"]');
      if(!tab) throw new Error('no view tab ' + pv);
      tab.click();
    }
  }
  function readCards(){
    return Array.from(document.querySelectorAll('#pickBody .pick-u')).map(b => ({
      gi: parseInt(b.getAttribute('data-gi'), 10),
      em: (b.querySelector('em') || {}).textContent || '',
      cnt: (b.querySelector('.cnt') || {}).textContent || '',
      label: (((b.querySelector('b') || {}).firstChild || {}).textContent || '').replace(/\s+/g, ' ').trim()
    }));
  }
  async function backHome(){
    await raf();
    if(!isQuiz()) return;
    const done = new Promise(res => window.addEventListener('popstate', () => res(true), {once: true}));
    q('#quitBtn').click();
    await done;
    await raf();
  }

  // 1) 전체 보기: 카드·머리·전체 풀기 버튼
  openPicker(allView);
  await raf();
  out.viewCards[allView || 'all'] = readCards();
  const sub = q('#pickBody .pick-sub');
  out.header = sub ? sub.textContent : '';
  const allBtn = q('#pickBody [data-all]');
  out.allBtn = allBtn ? allBtn.textContent : '';
  out.cards = out.viewCards[allView || 'all'];
  // 전체 풀기 실제 분모
  if(allBtn && !allBtn.disabled){
    allBtn.click();
    await raf();
    if(isQuiz()){
      out.totalActual = (q('#qpos').textContent || '').trim();
      await backHome();
    }
  } else {
    await backHome();
  }

  // 2) 단원 카드 하나씩: 카드 → 퀴즈 → #qpos 분모 → 뒤로
  for(const c of out.cards){
    openPicker(allView);
    await raf();
    const b = q('#pickBody .pick-u[data-gi="' + c.gi + '"]');
    if(!b) throw new Error('card missing gi ' + c.gi);
    b.click();
    await raf();
    const row = { gi: c.gi, label: c.label, shown: c.cnt, shownEm: c.em, actual: null, status: '' };
    if(isQuiz()){
      const pos = (q('#qpos').textContent || '').trim();
      const m = pos.match(/^1\s*\/\s*(\d+)$/);
      row.actual = m ? parseInt(m[1], 10) : ('BAD:' + pos);
      row.status = 'quiz';
      await backHome();
    } else {
      const t = q('#toast');
      row.actual = 0;
      row.status = 'toast:' + ((t && !t.hidden) ? t.textContent : 'no-session');
      await raf();
      if(isQuiz()) throw new Error('unexpected quiz after empty card');
    }
    if(!isHome()) throw new Error('not home after unit gi ' + c.gi);
    out.rows.push(row);
  }

  // 3) 단계별 보기(문법 ladder·문학 classic 1~3 / 문학 modern)
  if(areaId === 'grammar' || areaId === 'literature'){
    const stepView = areaId === 'grammar' ? 'ladder' : 'classic';
    openPicker(null);   // 기본 보기 = 계단 보기
    await raf();
    const tabs = Array.from(document.querySelectorAll('#pickBody [data-pv]')).map(b => b.getAttribute('data-pv'));
    out.tabs = tabs;
    for(const st of [1, 2, 3]){
      openPicker(null);
      await raf();
      const sb = q('#pickBody [data-step="' + st + '"]');
      if(!sb){ out.stairs.push({ step: st, missing: true }); continue; }
      const sc = (sb.querySelector('.sc') || {}).textContent || '';
      document.querySelector('#pickBody [data-pv="' + stepView + '"]').click();
      await raf();
      const sb2 = q('#pickBody [data-step="' + st + '"]');
      if(sb2 && !sb2.classList.contains('on')) sb2.click();
      await raf();
      const cards = readCards();
      out.stairs.push({ step: st, sc: sc, cards: cards.map(c => ({ gi: c.gi, cnt: c.cnt })) });
    }
    if(areaId === 'literature'){
      openPicker('modern');
      await raf();
      out.viewCards['modern'] = readCards();
    }
    await backHome();
  }
  return out;
}
"""


def parse_cnt(txt):
    t = (txt or '').strip()
    if re.fullmatch(r'\d+', t):
        return int(t)
    m = re.search(r'(\d+)\s*문항', t)
    return int(m.group(1)) if m else None


def sweep_area(pw, gid, lv, area, units):
    """한 학년×난이도×영역: 새 브라우저 세션에서 UI로 학년·난이도 고르고 전수 스윕."""
    b, ctx, pg = launch(pw, ARGS_MULTI, tries=20, wait=4)
    try:
        attach(pg)
        pg.goto(URL, wait_until='domcontentloaded')
        pg.wait_for_timeout(700)
        enter(pg)
        st = pg.evaluate("""({gid, lv}) => {
          const gc = document.querySelector('#gradeChips [data-g="' + gid + '"]'); if(gc) gc.click();
          const lb = document.querySelector('#lvSeg [data-lv="' + lv + '"]'); if(lb) lb.click();
          return {onG: document.querySelector('#gradeChips .on') ? document.querySelector('#gradeChips .on').getAttribute('data-g') : null,
                  onL: document.querySelector('#lvSeg .on') ? document.querySelector('#lvSeg .on').getAttribute('data-lv') : null};
        }""", {'gid': gid, 'lv': lv})
        if st.get('onG') != gid or st.get('onL') != lv:
            chk('setup %s/%s/%s: grade chip & level seg on' % (gid, lv, area), False, st)
            return None
        res = pg.evaluate(SWEEP_JS, {'areaId': area, 'allView': ALL_VIEW[area]})
        res['_errs'] = list(pg._errs)
        res['_cons'] = [c for c in pg._cons if 'AudioContext' not in c]
        res['_audio_noise'] = len([c for c in pg._cons if 'AudioContext' in c])
        return res
    finally:
        try: b.close()
        except Exception: pass


def check_sweep(gid, lv, area, res, units, acc):
    cards = res['cards']
    rows = res['rows']
    exp_cards = []
    for u in units[area]:
        n = len([x for x in u['qs'] if lv == 'all' or x['level'] == lv])
        exp_cards.append((u['gi'], n, u['step']))
    ok_cards = (len(cards) == len(exp_cards))
    card_bad = []
    for (gi, n, step), c in zip(exp_cards, cards):
        if c['gi'] != gi or parse_cnt(c['cnt']) != n or parse_cnt(c['em']) != n:
            card_bad.append((gi, n, c))
    chk('%s/%s/%s: 단원 카드 %d개 = 전체 단원, 표시 수 = 난이도별 실제 문항 수' % (gid, lv, area, len(cards)),
        ok_cards and not card_bad, card_bad[:5])
    mism = []
    for r in rows:
        acc['total_rows'] += 1
        shown = parse_cnt(r['shown'])
        act = r['actual']
        if shown != act:
            mism.append(r)
        elif shown and r['status'] != 'quiz':
            mism.append(r)
        elif shown == 0 and not str(r['status']).startswith('toast:'):
            mism.append(r)
        else:
            acc['ok_rows'] += 1
    if mism:
        acc['bad_rows'].extend([dict(m, grade=gid, level=lv, area=area) for m in mism])
    chk('%s/%s/%s: 단원 카드 표시 수 === 실제 출제 분모 (%d/%d)' % (gid, lv, area, len(rows) - len(mism), len(rows)),
        len(mism) == 0, mism[:4])
    ht = parse_cnt(res['header'])
    bt = parse_cnt(res['allBtn'])
    sum_cards = sum(parse_cnt(c['cnt']) or 0 for c in cards)
    ta = (res.get('totalActual') or '').strip()
    act_total = int(ta.split('/')[-1]) if '/' in ta else parse_cnt(ta)
    chk('%s/%s/%s: 머리 합계=%s · 카드 합계=%d · 전체 풀기 버튼=%s · 실제 분모=%s' % (gid, lv, area, ht, sum_cards, bt, act_total),
        ht == sum_cards == bt == act_total, (res['header'], res['allBtn'], res['totalActual']))
    if area in ('grammar', 'literature'):
        exp_step = {}
        for gi, n, step in exp_cards:
            exp_step.setdefault(step, []).append((gi, n))
        for s in res.get('stairs', []):
            stp = s.get('step')
            if s.get('missing'):
                chk('%s/%s/%s: 계단 %s 버튼 표시' % (gid, lv, area, stp), not exp_step.get(stp))
                continue
            sc_sums = parse_cnt(s.get('sc'))
            exp_list = exp_step.get(stp, [])
            exp_sum = sum(n for _, n in exp_list)
            got = [(c['gi'], parse_cnt(c['cnt'])) for c in s.get('cards', [])]
            chk('%s/%s/%s: %d단계 계단 합계=%s·카드 %d개 합=%d·기대 단원 %d개' % (gid, lv, area, stp, sc_sums, len(got), sum(g[1] or 0 for g in got), len(exp_list)),
                sc_sums == exp_sum and got == exp_list and (sc_sums is not None or not exp_list), (s.get('sc'), got[:4], exp_list[:4]))
        if area == 'literature':
            exp_modern = [(gi, n) for gi, n, step in exp_cards if step is None]
            got_m = [(c['gi'], parse_cnt(c['cnt'])) for c in res['viewCards'].get('modern', [])]
            chk('%s/%s/%s: 현대 문학 탭 카드 = step 없는 단원 %d개' % (gid, lv, area, len(exp_modern)), got_m == exp_modern, (got_m[:4], exp_modern[:4]))
    chk('%s/%s/%s: no console errors' % (gid, lv, area), not res.get('_errs') and not res.get('_cons'), (res.get('_errs', [])[:2], res.get('_cons', [])[:2]))


def group_exhaustive(pw):
    CUR['group'] = 'exhaustive'
    units = json.loads((ROOT / 'units.json').read_text(encoding='utf-8'))['areas']
    units = {a['id']: a['units'] for a in units}
    acc = {'total_rows': 0, 'ok_rows': 0, 'bad_rows': []}
    for gid, glabel in GRADES:
        for lv in LEVELS:
            for area in AREAS:
                try:
                    res = sweep_area(pw, gid, lv, area, units)
                except Exception as e:
                    chk('%s/%s/%s: sweep completed' % (gid, lv, area), False, repr(e)[:200])
                    continue
                if res is None:
                    continue
                check_sweep(gid, lv, area, res, units, acc)
    chk('전수 대조 총괄: %d/%d 개(학년 4×난이도 3×단원 226) 카드 표시 === 실제 분모, 불일치 %d' % (acc['ok_rows'], acc['total_rows'], len(acc['bad_rows'])),
        acc['total_rows'] == 2712 and acc['ok_rows'] == 2712 and not acc['bad_rows'], acc['bad_rows'][:5])
    (ROOT / 'sweep-failures.json').write_text(json.dumps(acc['bad_rows'], ensure_ascii=False, indent=1), encoding='utf-8')


def group_repro(b):
    CUR['group'] = 'repro'
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='ko-KR', timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    pg = attach(ctx.new_page())
    pg.goto(URL, wait_until='domcontentloaded')
    pg.wait_for_timeout(700)
    enter(pg)
    pg.evaluate("document.querySelector('#gradeChips [data-g=\"m1\"]').click(); document.querySelector('#lvSeg [data-lv=\"all\"]').click();")
    pg.evaluate("document.querySelector('[data-act=\"area\"][data-arg=\"vocab\"]').click()")
    pg.wait_for_timeout(300)
    cards = pg.evaluate("""() => Array.from(document.querySelectorAll('#pickBody .pick-u')).map(b => ({gi:+b.getAttribute('data-gi'), label:b.querySelector('b').textContent.replace(/\\s+/g,' ').trim(), cnt:b.querySelector('.cnt').textContent.trim(), em:b.querySelector('em').textContent.trim()}))""")
    by_gi = {c['gi']: c for c in cards}
    chk('repro 중1 전체: 몸의 낱말 카드 12문항', parse_cnt(by_gi[45]['cnt']) == 12 and parse_cnt(by_gi[45]['em']) == 12, by_gi.get(45))
    chk('repro 중1 전체: 문맥 적용 카드 13문항', parse_cnt(by_gi[48]['cnt']) == 13 and parse_cnt(by_gi[48]['em']) == 13, by_gi.get(48))
    chk('repro 중1 전체: 속담 12문항 · 사자성어 13문항', parse_cnt(by_gi[46]['cnt']) == 12 and parse_cnt(by_gi[47]['cnt']) == 13, (by_gi.get(46), by_gi.get(47)))
    pg.wait_for_timeout(200)
    shot(pg, 'v33-repro-m1-vocab-picker')
    pg.evaluate("document.querySelector('#pickBody .pick-u[data-gi=\"45\"]').scrollIntoView({block:'center'})")
    pg.wait_for_timeout(250)
    shot(pg, 'v33-repro-m1-vocab-picker-mixed')
    pg.evaluate("document.querySelector('#pickBody .pick-u[data-gi=\"45\"]').scrollIntoView({block:'center'})")
    # 몸의 낱말 시작 → 분모
    pg.evaluate("document.querySelector('#pickBody .pick-u[data-gi=\"45\"]').click()")
    pg.wait_for_timeout(400)
    pos = pg.locator('#qpos').inner_text().strip()
    chk('repro 중1: 몸의 낱말 실제 1 / 12', pos.replace(' ', '') == '1/12' and pg.evaluate("!document.getElementById('quiz').hidden"), pos)
    shot(pg, 'v33-repro-m1-momui-quiz')
    pg.evaluate("history.back()")
    pg.wait_for_timeout(500)
    # 문맥 적용
    pg.evaluate("document.querySelector('[data-act=\"area\"][data-arg=\"vocab\"]').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#pickBody .pick-u[data-gi=\"48\"]').click()")
    pg.wait_for_timeout(400)
    pos = pg.locator('#qpos').inner_text().strip()
    chk('repro 중1: 문맥 적용 실제 1 / 13', pos.replace(' ', '') == '1/13', pos)
    shot(pg, 'v33-repro-m1-munmaek-quiz')
    pg.evaluate("history.back()")
    pg.wait_for_timeout(500)
    # 중3 기본
    pg.evaluate("document.querySelector('#gradeChips [data-g=\"m3\"]').click(); document.querySelector('#lvSeg [data-lv=\"기본\"]').click();")
    pg.evaluate("document.querySelector('[data-act=\"area\"][data-arg=\"vocab\"]').click()")
    pg.wait_for_timeout(300)
    cards3 = pg.evaluate("""() => Array.from(document.querySelectorAll('#pickBody .pick-u')).map(b => ({gi:+b.getAttribute('data-gi'), cnt:b.querySelector('.cnt').textContent.trim(), label:b.querySelector('b').textContent.replace(/\\s+/g,' ').trim()}))""")
    b3 = {c['gi']: c for c in cards3}
    chk('repro 중3 기본: 문맥 적용 카드 13문항', parse_cnt(b3[48]['cnt']) == 13, b3.get(48))
    chk('repro 중3 기본: 몸의 낱말 11문항(심화 1개 제외) · 속담 12 · 사자성어 13문항', parse_cnt(b3[45]['cnt']) == 11 and parse_cnt(b3[46]['cnt']) == 12 and parse_cnt(b3[47]['cnt']) == 13, (b3.get(45), b3.get(46), b3.get(47)))
    pg.wait_for_timeout(200)
    shot(pg, 'v33-repro-m3-basic-picker')
    pg.evaluate("document.querySelector('#pickBody .pick-u[data-gi=\"45\"]').scrollIntoView({block:'center'})")
    pg.wait_for_timeout(250)
    shot(pg, 'v33-repro-m3-basic-picker-mixed')
    pg.evaluate("document.querySelector('#pickBody .pick-u[data-gi=\"48\"]').click()")
    pg.wait_for_timeout(400)
    pos = pg.locator('#qpos').inner_text().strip()
    chk('repro 중3 기본: 문맥 적용 실제 1 / 13', pos.replace(' ', '') == '1/13', pos)
    shot(pg, 'v33-repro-m3-munmaek-quiz')
    cons = [c for c in pg._cons if 'AudioContext' not in c]
    chk('repro: no console errors (AudioContext device noise excluded)', not pg._errs and not cons, (pg._errs[:2], cons[:2]))
    ctx.close()


def job_one(pw, gid, lv, area):
    CUR['group'] = 'exhaustive'
    units = json.loads((ROOT / 'units.json').read_text(encoding='utf-8'))['areas']
    units = {a['id']: a['units'] for a in units}
    acc = {'total_rows': 0, 'ok_rows': 0, 'bad_rows': []}
    res = sweep_area(pw, gid, lv, area, units)
    if res is not None:
        check_sweep(gid, lv, area, res, units, acc)
    out = ROOT / ('partial-%s-%s-%s-%s.json' % (os.environ.get('MK_TAG', 'local'), gid, lv, area))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('PARTIAL %s/%s/%s: %d/%d passed (rows %d/%d)' % (gid, lv, area, passed, len(RESULTS), acc['ok_rows'], acc['total_rows']), flush=True)
    return passed == len(RESULTS), acc


def merge():
    allr = []
    ok_rows = tot_rows = 0
    tag = os.environ.get('MK_TAG', 'local')
    for f in sorted(ROOT.glob('partial-%s-*.json' % tag)):
        allr.extend(json.loads(f.read_text(encoding='utf-8')))
    for f in sorted(ROOT.glob('results-%s-v34picker-repro.json' % tag)):
        allr.extend(json.loads(f.read_text(encoding='utf-8')))
    for r in allr:
        m = re.search(r'단원 카드 표시 수 === 실제 출제 분모 \((\d+)/(\d+)\)', r['name'])
        if m:
            ok_rows += int(m.group(1)); tot_rows += int(m.group(2))
    CUR['group'] = 'exhaustive'
    chk('전수 대조 총괄: %d/%d 개(학년 4×난이도 3×단원 226==2712) 카드 표시 === 실제 분모, 불일치 %d' % (ok_rows, tot_rows, tot_rows - ok_rows),
        tot_rows == 2712 and ok_rows == 2712, (ok_rows, tot_rows))
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v34picker.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(allr + [RESULTS[-1]], ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in allr + [RESULTS[-1]] if r['ok'])
    print('MERGED: %d/%d passed, rows %d/%d -> %s' % (passed, len(allr) + 1, ok_rows, tot_rows, out), flush=True)
    sys.exit(0 if passed == len(allr) + 1 else 1)


def main():
    if '--merge' in sys.argv:
        merge(); return
    if '--repro' in sys.argv:
        srv = start_local_server()
        with sync_playwright() as pw:
            b, ctx0, pg0 = launch(pw, ARGS_MULTI, tries=20, wait=4)
            try:
                group_repro(b)
            finally:
                try: b.close()
                except Exception: pass
        if srv:
            srv.shutdown(); srv.server_close()
        out = ROOT / os.environ.get('MK_OUT', 'results-%s-v34picker-repro.json' % os.environ.get('MK_TAG', 'local'))
        out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
        passed = sum(1 for r in RESULTS if r['ok'])
        print('\nREPRO TOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)
        sys.exit(0 if passed == len(RESULTS) else 1)
    if '--job' in sys.argv:
        i = sys.argv.index('--job')
        gid, lv, area = sys.argv[i + 1], sys.argv[i + 2], sys.argv[i + 3]
        srv = start_local_server()
        with sync_playwright() as pw:
            ok, acc = job_one(pw, gid, lv, area)
        if srv:
            srv.shutdown(); srv.server_close()
        sys.exit(0 if ok else 1)
    srv = start_local_server()
    with sync_playwright() as pw:
        group_exhaustive(pw)
        b, ctx0, pg0 = launch(pw, ARGS_MULTI, tries=20, wait=4)
        try: group_repro(b)
        finally:
            try: b.close()
            except Exception: pass
    if srv:
        srv.shutdown(); srv.server_close()
    out = ROOT / os.environ.get('MK_OUT', 'results-%s-v34picker.json' % os.environ.get('MK_TAG', 'local'))
    out.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    passed = sum(1 for r in RESULTS if r['ok'])
    print('\nTOTAL %d/%d passed' % (passed, len(RESULTS)), flush=True)
    sys.exit(0 if passed == len(RESULTS) else 1)


if __name__ == '__main__':
    main()
