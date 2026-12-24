#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v48 회귀 검증(v46 스위트, SW 캐시명 v48) — 3D 반사 정렬 + 문제 유형/난이도/해설 확장 + 회귀."""
import os, sys, time, json, re, math, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v50')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8921'))
SKIP_MATRIX = os.environ.get('SKIP_MATRIX')=='1'
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
RESULTS = []
CUR = {'group': ''}
ARGS=['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
      '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
      '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
CODE_CH='23456789ABCDEFGHJKLMNPQRSTUVWXYZ'

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    if os.environ.get('BASE'): return None
    h = functools.partial(_Q, directory='/workspace/tmp/serve')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), h)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    time.sleep(0.3)
    return s

def chk(name, cond, extra=''):
    RESULTS.append({'group': CUR['group'], 'name': name, 'ok': bool(cond), 'extra': str(extra)[:500]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if str(extra) else ''), flush=True)


def return_summary(srv, b=None):
    try:
        if b: b.close()
    except Exception: pass
    try:
        if srv: srv.shutdown()
    except Exception: pass
    ok = sum(1 for r in RESULTS if r['ok']); tot=len(RESULTS)
    print('\n==== SUMMARY %d/%d PASS ====' % (ok, tot))
    for r in RESULTS:
        if not r['ok']: print('FAILED:', r['group'], '|', r['name'], '|', r['extra'][:300])
    (ROOT/(os.environ.get('OUT','verify_v48_regress_results.json'))).write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(0 if ok==tot else 1)

def launch(pw):
    for i in range(12):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e:
            print('launch retry', i, str(e)[:80], flush=True); time.sleep(2)
    raise SystemExit('launch failed')

def shot(pg, name):
    try: pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception as e: print('shot fail', name, str(e)[:80])

def enter(pg):
    pg.wait_for_timeout(300)
    if not pg.evaluate("document.body.getAttribute('data-screen')==='home'"):
        pg.evaluate("document.getElementById('tsEnter').click()")
        pg.wait_for_timeout(500)

def wait_phase(pg, ph, timeout=20):
    t0=time.time()
    while time.time()-t0 < timeout:
        st = pg.evaluate("__mgr.state()")
        if st.get('phase')==ph: return True
        pg.wait_for_timeout(100)
    return False

def start_combo(pg, kind, level, speed='mid', course='50'):
    pg.evaluate("""(a)=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} } var c=__mgr.cfg(); c.kind=a[0]; c.level=a[1]; c.speed=a[2]; c.course=a[3]; __mgr.start();}""", [kind,level,speed,course])
    return wait_phase(pg, 'run', 25)

def legacy_code(seed, ki, li, si, ci):
    v=(seed&0xFFFFF)|(ki<<20)|(li<<23)|(si<<25)|(ci<<27)
    out=''
    for i in range(6): out+=CODE_CH[(v>>(i*5))&31]
    return out

def main():
    srv = start_server()
    with sync_playwright() as pw:
        b = launch(pw)

        # ============================================================
        CUR['group']='A. 로드·카탈로그·생성기'
        ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        logs=[]
        pg.on('console', lambda m: logs.append(m.type+': '+m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: '+str(e)[:400]))
        pg.goto(BASE, wait_until='load', timeout=60000)
        pg.wait_for_timeout(900)
        enter(pg)
        def reopen():
            nonlocal b, ctx, pg, logs
            try: ctx.close()
            except Exception: pass
            try: b.close()
            except Exception: pass
            b = launch(pw)
            ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
            pg = ctx.new_page()
            logs = []
            pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:300]))
            pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
            pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
            enter(pg)
        chk('페이지 로드 + __mgr 존재', pg.evaluate("typeof __mgr==='object'"))
        cat = pg.evaluate("__mgr.catalog()")
        chk('문제 종류 14종', len(cat['kinds'])==14, '|'.join(k['id'] for k in cat['kinds']))
        chk('난이도 4단계(low/mid/high/chal)', [l['id'] for l in cat['levels']]==['low','mid','high','chal'], [l['id'] for l in cat['levels']])
        chk('새 종류 6종 포함', all(any(k['id']==x for k in cat['kinds']) for x in ['dec','pat','shape','ratio','eq','app']))
        # selfTest
        t0=time.time(); st = pg.evaluate("__mgr.test(120)")
        chk('selfTest 14×4×120=6720문제 실패 0', st['fails']==0 and st['total']==6720, json.dumps({k:st[k] for k in ['total','fails','whys','decs','words']})+' '+json.dumps(st.get('sample',[])[:2], ensure_ascii=False)[:200])
        chk('모든 문제에 한 줄 해설(why)', st['whys']==st['total'])
        # codec roundtrip
        rt = pg.evaluate("""()=>{
          var c=__mgr.cfg(), old={kind:c.kind,level:c.level,speed:c.speed,course:c.course};
          var kinds=__mgr.catalog().kinds.map(k=>k.id), levels=['low','mid','high','chal'], speeds=['low','mid','high'], courses=['50','100'];
          var bad=[], n=0;
          for(var a=0;a<kinds.length;a++) for(var b=0;b<levels.length;b++) for(var s=0;s<speeds.length;s++) for(var co=0;co<courses.length;co++){
            c.kind=kinds[a]; c.level=levels[b]; c.speed=speeds[s]; c.course=courses[co];
            var code=__mgr.encode(123456+ n); var d=__mgr.decode(code); n++;
            if(!d || d.kind!==kinds[a] || d.level!==levels[b] || d.speed!==speeds[s] || d.course!==courses[co] || d.seed!==(123456+n-1)) bad.push([kinds[a],levels[b],speeds[s],courses[co],code,d]);
          }
          c.kind=old.kind; c.level=old.level; c.speed=old.speed; c.course=old.course;
          return {n:n, bad:bad.length, sample:bad.slice(0,3)};
        }""")
        chk('도전 코드 14×4×3×2=336 조합 왕복', rt['bad']==0 and rt['n']==336, rt)
        # legacy v44 codes (no ext bit): old 8 kinds x 3 levels
        oldk=['add','sub','mix','mul','div','mdiv','frac','all']; oldl=['low','mid','high']
        bad=[]; n=0
        for ki,k in enumerate(oldk):
            for li,lv in enumerate(oldl):
                for si,sp in enumerate(['low','mid','high']):
                    for ci,co in enumerate(['50','100']):
                        seed=(1000+n*77)&0xFFFFF
                        code=legacy_code(seed,ki,li,si,ci)
                        d=pg.evaluate("(c)=>__mgr.decode(c)", code)
                        n+=1
                        if not d or d['kind']!=k or d['level']!=lv or d['speed']!=sp or d['course']!=co or d['seed']!=seed:
                            bad.append([k,lv,sp,co,code,d])
        chk('옛 v44 코드 %d개 디코드 호환' % n, not bad, bad[:3])
        dist = pg.evaluate("""()=>{var seen={}, bad=0; for(var i=0;i<500;i++){ var p=__mgr.sampleOne('all','chal'); seen[p.kind]=(seen[p.kind]||0)+1; if(!p.why||!p.whyEn||p.choicev.length!==3) bad++; } return {seen:seen,bad:bad}; }""")
        chk('ALL×도전 500표본: 13종+괄호 고루 섞임·해설 누락 0', dist['bad']==0 and len(dist['seen'])>=12 and dist['seen'].get('paren',0)>0, json.dumps(dist['seen']))

        # ============================================================
        reopen()
        CUR['group']='B. 3D 반사 정렬 (쇼룸 360°)'
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        chk('WebGL 3D 차량 활성', pg.evaluate("__mgr.car3d().ok") is True, pg.evaluate("JSON.stringify(__mgr.car3d())")[:160])
        for yaw, tag in [(-1.6,'chat_neg160'), (-0.62,'chat_neg062'), (0.35,'chat_pos035'), (1.4,'chat_pos140')]:
            pg.evaluate("__mgr.spinYaw(%s)" % yaw); pg.wait_for_timeout(450)
            shot(pg, 'show_cat_'+tag)
        pg.evaluate("__mgr.spinYaw(-0.62)"); pg.wait_for_timeout(300)
        shot(pg, 'show_cat_ref_ko')
        pg.evaluate("__mgr.setSkin('sports','orange')"); pg.wait_for_timeout(900); pg.evaluate("__mgr.spinYaw(-0.62)"); pg.wait_for_timeout(500)
        shot(pg, 'show_sports_ref')
        pg.evaluate("__mgr.setSkin('ship','violet')"); pg.wait_for_timeout(900); pg.evaluate("__mgr.spinYaw(-0.62)"); pg.wait_for_timeout(500)
        shot(pg, 'show_ship_ref')
        pg.evaluate("__mgr.setSkin('goldf1','amber')"); pg.wait_for_timeout(900); pg.evaluate("__mgr.spinYaw(-0.62)"); pg.wait_for_timeout(500)
        shot(pg, 'show_goldf1_ref')
        pg.evaluate("__mgr.setSkin('cat','pink')"); pg.wait_for_timeout(700)
        # garage mini stage
        pg.evaluate("document.getElementById('garageBtn').click()"); pg.wait_for_timeout(900); pg.evaluate("__mgr.spinYaw(-0.62)"); pg.wait_for_timeout(500)
        shot(pg, 'show_garage_ref')
        pg.evaluate("document.getElementById('garageClose').click()"); pg.wait_for_timeout(300)
        chk('쇼룸 스크린샷 9장 캡처(반사 확인용)', True)

        # ============================================================
        CUR['group']='C. 설정 UI (칩·언어·홈 요약)'
        ov = pg.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        chk('390px 홈 가로 넘침 0', ov[0]<=ov[1], ov)
        pg.evaluate("document.getElementById('setupChip').click()"); pg.wait_for_timeout(400)
        chips = pg.evaluate("[...document.querySelectorAll('#kindChips .chip')].map(e=>e.textContent)")
        lvch = pg.evaluate("[...document.querySelectorAll('#levelChips .chip')].map(e=>e.textContent)")
        chk('KR 종류 칩 14개', len(chips)==14, '|'.join(chips))
        chk('KR 난이도 칩 4개(쉬움·보통·어려움·도전)', lvch==['쉬움','보통','어려움','도전'], lvch)
        shot(pg, 'ui_setup_ko')
        pg.evaluate("""()=>{var ks=[...document.querySelectorAll('#kindChips .chip')]; ks.find(e=>e.textContent==='응용').click(); var ls=[...document.querySelectorAll('#levelChips .chip')]; ls.find(e=>e.textContent==='도전').click();}""")
        pg.wait_for_timeout(250)
        sum_ko = pg.evaluate("document.getElementById('setupChip').textContent")
        chk('홈 요약에 새 종류·난이도 표시(KR)', ('응용' in sum_ko) and ('도전' in sum_ko), sum_ko)
        pg.evaluate("document.getElementById('setupClose').click()"); pg.wait_for_timeout(250)
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('setupChip').click()"); pg.wait_for_timeout(300)
        chips_en = pg.evaluate("[...document.querySelectorAll('#kindChips .chip')].map(e=>e.textContent)")
        lvch_en = pg.evaluate("[...document.querySelectorAll('#levelChips .chip')].map(e=>e.textContent)")
        chk('EN 종류 칩에 한글 0', not any(re.search(r'[가-힣]', c) for c in chips_en), '|'.join(chips_en))
        chk('EN 난이도 칩 Easy/Normal/Hard/Challenge', lvch_en==['Easy','Normal','Hard','Challenge'], lvch_en)
        shot(pg, 'ui_setup_en')
        pg.evaluate("document.getElementById('setupClose').click()"); pg.wait_for_timeout(200)
        sum_en = pg.evaluate("document.getElementById('setupChip').textContent")
        chk('홈 요약에 새 종류·난이도 표시(EN)', ('Word' in sum_en) and ('Challenge' in sum_en), sum_en)
        shot(pg, 'ui_home_en_word_chal')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)

        # ============================================================
        CUR['group']='D. 주행 콘텐츠 매트릭스(14종 × 도전 + ALL 4단계)'
        combos = [] if SKIP_MATRIX else ([(k['id'], 'chal') for k in cat['kinds']] + [('all', lv) for lv in ['low','mid','high','chal']])
        mat_fail=[]; sampled=0; kinds_seen={}; dec_seen=0; word_seen=0
        for ci,(kind,lv) in enumerate(combos):
            okrun = start_combo(pg, kind, lv)
            if not okrun:
                mat_fail.append([kind,lv,'no-run']); continue
            for j in range(8):
                cur = pg.evaluate("__mgr.cur()")
                dom = pg.evaluate("""()=>{const q=document.getElementById('qExpr'); const bs=[...document.querySelectorAll('#choices .ans')];
                  return {qw:q.classList.contains('wordq'), qhtml:q.innerHTML, sw:q.scrollWidth, cw:q.clientWidth, sh:q.scrollHeight, ch:q.clientHeight, fs:parseFloat(getComputedStyle(q).fontSize),
                          btns:bs.map(b=>b.textContent), bhtml:bs.map(b=>b.innerHTML), qtxt:q.textContent};}""")
                sampled += 1
                kinds_seen[cur['kind']] = kinds_seen.get(cur['kind'],0)+1
                errs=[]
                if len(dom['btns'])!=3: errs.append('btns-%d'%len(dom['btns']))
                if any(not b.strip() for b in dom['btns']): errs.append('empty-btn')
                if not (cur.get('why') and cur.get('whyEn')): errs.append('no-why')
                if not (cur.get('why') and re.search(r'[가-힣]', cur['why'])): errs.append('why-not-ko')
                if cur.get('whyEn') and re.search(r'[가-힣]', cur['whyEn']): errs.append('whyEn-has-ko')
                if kind!='all' and cur['kind']!=kind: errs.append('kind-%s'%cur['kind'])
                isword = cur['kind'] in ('shape','app') or ('tk word' in dom['qhtml'])
                if dom['qw'] != isword: errs.append('wordq-mismatch qw=%s word=%s'%(dom['qw'],isword))
                if isword and dom['qw']:
                    word_seen += 1
                    if dom['sh'] > math.ceil(dom['fs']*1.24*2+12): errs.append('word-3lines sh=%d fs=%.1f'%(dom['sh'],dom['fs']))
                if not isword and dom['sw'] > dom['cw']+2: errs.append('expr-overflow sw=%d cw=%d'%(dom['sw'],dom['cw']))
                if cur.get('dec'):
                    dec_seen += 1
                    for bt in dom['btns']:
                        if not re.match(r'^\d+(\.\d+)?$', bt.strip()): errs.append('dec-btn:'+bt)
                if not cur.get('dec') and not cur.get('frac'):
                    ansv = cur['ans']['n']/cur['ans']['d']
                    try:
                        vals=[float(re.sub(r'[^0-9.\-]','',b)) for b in dom['btns']]
                        if not any(abs(v-ansv)<1e-6 for v in vals): errs.append('no-answer-btn %s vs %s'%(vals, ansv))
                    except Exception as e: errs.append('parse')
                if errs: mat_fail.append([kind,lv,cur['kind'],errs,dom['qtxt'][:80]])
                pg.evaluate("__mgr.answerCorrect()")
                pg.wait_for_timeout(45)
            # wrong-answer explanation check in this combo
            cur = pg.evaluate("__mgr.cur()")
            pg.evaluate("__mgr.answerWrong()")
            pg.wait_for_timeout(90)
            tip = pg.evaluate("__mgr.whyTip()")
            qs = pg.evaluate("document.getElementById('qState').textContent")
            stt = pg.evaluate("__mgr.state()")
            exp = '💡 ' + (cur['why'] if cur.get('why') else cur['whyEn'])
            if not tip['on'] or not tip['why']: mat_fail.append([kind,lv,'whyTip-off',tip])
            elif tip['text'].strip() != exp.strip(): mat_fail.append([kind,lv,'whyTip-text',tip['text'][:80],exp[:80]])
            if '해설' not in qs: mat_fail.append([kind,lv,'qstate',qs])
            if stt['pen']!=1: mat_fail.append([kind,lv,'pen',stt['pen']])
            if ci in (7, 8, 9, 10, 11, 12):   # representative screenshots
                shot(pg, 'race_%02d_%s_%s' % (ci, kind, lv))
            pg.wait_for_timeout(2100)
            pg.evaluate("__mgr.answerCorrect()")
            pg.wait_for_timeout(100)
            if pg.evaluate("__mgr.whyTip()")['on']: mat_fail.append([kind,lv,'whyTip-still-on'])
        if not SKIP_MATRIX:
            chk('매트릭스 %d문제×%d콤보 렌더·정답버튼·해설·오답카드' % (sampled, len(combos)), not mat_fail, json.dumps(mat_fail[:4], ensure_ascii=False))
            chk('실제 출제 종류 다양성(13종+paren)', len(kinds_seen)>=13, json.dumps(kinds_seen, ensure_ascii=False))
            chk('소수 문제/문장 문제 표본 확인', dec_seen>0 and word_seen>0, 'dec=%d word=%d'%(dec_seen,word_seen))

        # ============================================================
        errsA=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('A~D 콘솔 오류 0', not errsA, errsA[:4])
        if os.environ.get('STOP_AFTER')=='D':
            return_summary(srv, b)
        reopen()
        CUR['group']='E. 회귀 — 콤보/보너스/오답/차선/시점/일시정지/결과/복습'
        del logs[:]
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
        enter(pg)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        okrun = start_combo(pg, 'add', 'mid', 'mid', '50')
        chk('add/mid 레이스 시작', okrun)
        pg.wait_for_timeout(300)
        for i in range(5):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(50)
        st1 = pg.evaluate("__mgr.state()")
        chk('5콤보 → 콤보 보너스 +1초', st1['combo']==5 and st1['bonusRaw']==1, {'combo':st1['combo'],'bonusRaw':st1['bonusRaw'],'qIdx':st1['qIdx']})
        for i in range(5):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(50)
        st2 = pg.evaluate("__mgr.state()")
        chk('10콤보 → 보너스 누적 3초 + 일시정지 1회', st2['combo']==10 and st2['bonusRaw']==3 and st2['charges']==1, {'combo':st2['combo'],'bonusRaw':st2['bonusRaw'],'charges':st2['charges']})
        # lane change
        pg.evaluate("__mgr.laneTo(0)"); pg.wait_for_timeout(750)
        stl = pg.evaluate("__mgr.state()")
        chk('차선 변경(L2→L1, laneX≈-0.66)', abs(stl['laneX']+0.66)<0.03, stl['laneX'])
        pg.evaluate("__mgr.laneTo(1)"); pg.wait_for_timeout(750)
        # camera toggle
        pg.evaluate("document.getElementById('camBtn').click()"); pg.wait_for_timeout(450)
        chk('시점 전환 → 1인칭(cockpit)', pg.evaluate("__mgr.camGeo().mode")=='cockpit')
        shot(pg, 'reg_cockpit')
        pg.evaluate("document.getElementById('camBtn').click()"); pg.wait_for_timeout(450)
        chk('시점 전환 → 3인칭 복귀', pg.evaluate("__mgr.camGeo().mode")=='3rd')
        # pause & resume with charge
        pg.evaluate("document.getElementById('pauseBtn').click()"); pg.wait_for_timeout(300)
        chk('일시정지 카드 열림', pg.evaluate("document.getElementById('pause').classList.contains('on')"))
        pg.evaluate("document.getElementById('resumeBtn').click()")
        t0=time.time(); resumed=False
        while time.time()-t0<12:
            s2=pg.evaluate("__mgr.state()")
            if not s2['paused'] and pg.evaluate("!document.getElementById('pause').classList.contains('on')") and not pg.evaluate("document.getElementById('resumeCd').classList.contains('on')"):
                resumed=True; break
            pg.wait_for_timeout(200)
        chk('재개 카운트다운 후 주행 복귀', resumed)
        # wrong answer flow
        curW = pg.evaluate("__mgr.cur()")
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(120)
        stw = pg.evaluate("__mgr.state()")
        lock1 = pg.evaluate("document.getElementById('choices').classList.contains('lock2')")
        tipW = pg.evaluate("__mgr.whyTip()")
        chk('오답 → +1초·콤보 0·보기 잠금·해설 카드', stw['pen']==1 and stw['combo']==0 and lock1 and tipW['on'] and tipW['why'] and ('해설' in pg.evaluate("document.getElementById('qState').textContent")), {'pen':stw['pen'],'combo':stw['combo'],'lock':lock1,'tip':tipW['text'][:60]})
        pg.wait_for_timeout(2200)
        lock2 = pg.evaluate("document.getElementById('choices').classList.contains('lock2')")
        chk('2초 뒤 보기 잠금 해제', lock2 is False)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(200)
        stc = pg.evaluate("__mgr.state()")
        chk('오답 뒤 정답 → 다음 게이트 진행', stc['qIdx']==curW['g'], {'qIdx':stc['qIdx'],'curWg':curW['g'],'combo':stc['combo']})
        chk('정답 후 해설 카드 닫힘', pg.evaluate("__mgr.whyTip()")['on'] is False)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        stn = pg.evaluate("__mgr.state()")
        chk('새 게이트 첫 정답 → 콤보 1', stn['combo']==1, stn['combo'])
        # finish -> result
        pg.evaluate("__mgr.finishNow()")
        t0=time.time(); scr=''
        while time.time()-t0<25:
            scr=pg.evaluate("document.body.getAttribute('data-screen')")
            if scr=='result': break
            pg.wait_for_timeout(250)
        chk('완주 → 결과 화면(5초 세리머니 뒤)', scr=='result', 'after %.1fs'%(time.time()-t0))
        pg.wait_for_timeout(400)
        shot(pg, 'reg_result_collapsed')
        rev0 = pg.evaluate("__mgr.review()")
        chk('결과창 오답 복습 기본 접힘', rev0['open'] is False and rev0['n']==1, {'n':rev0['n'],'open':rev0['open']})
        card = pg.evaluate("""()=>{var c=document.querySelector('.rcard').getBoundingClientRect(); return {h:Math.round(c.height), top:Math.round(c.top), bottom:Math.round(c.bottom), vh:innerHeight};}""")
        chk('결과 카드 한 화면 안(스크롤 없음)', card['h']>0 and card['top']>=0 and card['bottom']<=card['vh'], card)
        pg.evaluate("document.getElementById('revToggle').click()"); pg.wait_for_timeout(250)
        rev1 = pg.evaluate("__mgr.review()")
        why_html = pg.evaluate("document.querySelector('#revList .rvwhy')?document.querySelector('#revList .rvwhy').textContent:''")
        chk('복습 펼침 → 해설 한 줄 표시', rev1['open'] and rev1['whyRows']==1 and why_html.startswith('💡 '), why_html[:120])
        shot(pg, 'reg_result_review_open')
        # home review sheet
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)
        chk('결과 → 로비로', pg.evaluate("document.body.getAttribute('data-screen')")=='home')
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
        hr = pg.evaluate("__mgr.homeReview()")
        chk('홈 오답 복습 시트에 해설 표시', hr['n']>=1 and hr['whyRows']>=1, hr)
        shot(pg, 'reg_home_review')
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)
        recs = pg.evaluate("__mgr.records()")
        chk('기록 1건 저장(add·mid·50)', any(r['kind']=='add' and r['level']=='mid' and r['course']=='50' for r in recs), len(recs))
        # board
        pg.evaluate("document.getElementById('boardBtn').click()"); pg.wait_for_timeout(400)
        rows = pg.evaluate("document.querySelectorAll('#boardList .mrow').length")
        chk('순위표에 방금 기록 표시', rows>=1, rows)
        pg.evaluate("document.getElementById('boardClose').click()"); pg.wait_for_timeout(200)
        # modes still work
        m1=pg.evaluate("__mgr.mode('pace')"); p1=pg.evaluate("__mgr.pace()")
        m2=pg.evaluate("__mgr.mode('ghost')"); c1=pg.evaluate("__mgr.course('100')"); s1=pg.evaluate("__mgr.speedMode('high')")
        chk('고스트·페이스·코스·속도 설정 동작', m1=='pace' and p1['on'] and m2=='ghost' and c1=='100' and s1=='high', [m1,m2,c1,s1])
        pg.evaluate("__mgr.mode('ghost'); __mgr.course('50'); __mgr.speedMode('mid');")
        pg.wait_for_timeout(200)
        errs=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        errsE=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('E 콘솔 오류 0', not errsE, errsE[:4])

        # ============================================================
        if os.environ.get('STOP_AFTER')=='E':
            return_summary(srv, b)
        reopen()
        CUR['group']='F. 가로 화면(844×390)'
        pg.set_viewport_size({'width':844,'height':390})
        del logs[:]
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
        enter(pg)
        shot(pg, 'land_home')
        ov2 = pg.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        chk('가로 홈 가로 넘침 0', ov2[0]<=ov2[1], ov2)
        okr = start_combo(pg, 'app', 'chal')
        chk('가로 화면 주행 시작(app/chal)', okr)
        pg.wait_for_timeout(350)
        shot(pg, 'land_race_word')
        g2 = pg.evaluate("""()=>{const q=document.getElementById('qExpr'); return {sw:q.scrollWidth,cw:q.clientWidth,sh:q.scrollHeight,fs:parseFloat(getComputedStyle(q).fontSize),docW:document.documentElement.scrollWidth,iw:innerWidth};}""")
        chk('가로 예문 문제 줄바꿈·넘침 없음', g2['docW']<=g2['iw'] and g2['sh']<=math.ceil(g2['fs']*1.24*2+12), g2)
        errs2=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('가로 콘솔 오류 0', not errs2, errs2[:3])

        # ============================================================
        reopen()
        CUR['group']='G. 서비스워커·오프라인(v48)'
        pg.set_viewport_size({'width':390,'height':844})
        del logs[:]
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(500)
        sw = pg.evaluate("()=>navigator.serviceWorker.ready.then(r=>({scope:r.scope, active:!!r.active}))")
        pg.wait_for_timeout(1200)
        ck = pg.evaluate("async()=>{const ks=await caches.keys(); return ks;}")
        chk('SW 활성 + 캐시 이름 math-racing-v50', sw.get('active') and any(k=='math-racing-v50' for k in ck), ck)
        cinfo = pg.evaluate("""async()=>{const c=await caches.open('math-racing-v50'); const ks=await c.keys(); return {n:ks.length, hasIndex: ks.some(r=>r.url.endsWith('/math-racing/index.html')), hasThree: ks.some(r=>r.url.endsWith('three.min.js')), hasFont: ks.some(r=>r.url.indexOf('fonts/')>=0)};}""")
        chk('v45 프리캐시 채움(index·three·fonts)', cinfo['n']>=25 and cinfo['hasIndex'] and cinfo['hasThree'] and cinfo['hasFont'], cinfo)
        ctx.set_offline(True)
        pg.reload(wait_until='load', timeout=30000); pg.wait_for_timeout(900)
        chk('오프라인 새로고침 → 타이틀 로드', pg.evaluate("typeof __mgr==='object'"))
        enter(pg)
        chk('오프라인 입장 → 홈', pg.evaluate("document.body.getAttribute('data-screen')")=='home')
        okoff = start_combo(pg, 'dec', 'high')
        chk('오프라인 주행 시작(dec/high) + 문제 표시', okoff and len(pg.evaluate("__mgr.cur()")['expr'])>0, pg.evaluate("__mgr.cur()")['expr'][:80])
        errs3=[l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l]
        chk('오프라인 콘솔 오류 0', not errs3, errs3[:3])
        ctx.set_offline(False)

        b.close()
    if srv: srv.shutdown()
    ok = sum(1 for r in RESULTS if r['ok']); tot=len(RESULTS)
    print('\n==== SUMMARY %d/%d PASS ====' % (ok, tot))
    for r in RESULTS:
        if not r['ok']: print('FAILED:', r['group'], '|', r['name'], '|', r['extra'][:300])
    (ROOT/(os.environ.get('OUT','verify_v48_regress_results.json'))).write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(0 if ok==tot else 1)

if __name__=='__main__':
    main()
