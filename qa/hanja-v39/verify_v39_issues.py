#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v39 — 이슈 #3 Codex v32·v33 재검수(R32-01~05·R33-01·R32-04) + PBT 지우기 정책 로컬 검증
   R33-01: 사자성어 100개 400칸 제목↔글자풀이 순서 일치·훈음 누락 0 (25개 성어 31자리 채움)
   R32-04: 밥식변 글자 14자리 양 탭 안내 (한국 정자 飠 9획 · 중국 번체 飠 8획 · 중국 간체 饣 3획)
   R32-01·02: 저장 공간 부족(여유 240·180·0자) 제출 실패 → 답안 보존·재시도 안내, 공간 확보 뒤 재시도 성공,
              '오답노트에 담았어요' 안내 건수 = 실제 저장 건수
   R32-03: 다른 탭 저장/제출 시 즉시 입력 잠금·계속 보이는 잠금 띠·최신 답안 전환·새로고침 안내
   PBT: 지우기는 필기와 자기 채점(○/×)을 함께 지움
실행: LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu python3 qa/hanja-v39/verify_v39_issues.py
"""
import functools, http.server, json, pathlib, socketserver, threading, time, re
HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'; SHOTS.mkdir(exist_ok=True)
PORT = 8943
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    request_queue_size = 128; daemon_threads = True
httpd = Srv(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
results = []; console_errors = []
def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:800]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)
    return bool(ok)
def shot(pg, name): pg.screenshot(path=str(SHOTS / name))
def new_page(browser, mobile=True, width=390, height=844, sw='block'):
    ctx = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2,
                              is_mobile=mobile, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul',
                              service_workers=sw)
    pg = ctx.new_page(); pg.set_default_timeout(15000)
    errs = []
    pg.on('console', lambda m: (errs.append(m.text), console_errors.append(m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append(str(e))))
    return ctx, pg, errs
def enter(pg):
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(450)
def tap(pg, *sels):
    for s in sels:
        pg.locator(s).first.tap(); pg.wait_for_timeout(160)
def start_exam(pg, lv='3'):
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(180)
    tap(pg, '[data-extab="hsk"]', '[data-exmode="ibt"]', f'[data-exlv="{lv}"]', '[data-exprac="real"]', '#exGo'); pg.wait_for_timeout(300)
def fill_space(pg, margin=0):
    r = pg.evaluate("""margin => {
      let k='qa32_ephemeral_capacity', s=localStorage;
      if (s.getItem(k)!==null) throw Error('key already present');
      let initial=Object.keys(s).reduce((n,key)=>n+key.length+s[key].length,0);
      let hi=5*1024*1024, n=hi-initial-k.length;
      let test=x=>{try{s.setItem(k,'x'.repeat(x));return true}catch(e){if(e.name!=='QuotaExceededError')throw e;return false}};
      if(!test(n)||test(n+1)){ let lo=0; while(lo+1<hi){let mid=Math.floor((lo+hi)/2); if(test(mid))lo=mid; else hi=mid;} n=lo; }
      const limit=!test(n+1), ok=test(n-margin); s.removeItem(k); if(ok) s.setItem(k,'x'.repeat(n-margin));
      return {initial,n,limit,margin,ok};
    }""", margin)
    assert r['ok'] and r['limit'], r
    return r
def release_space(pg):
    pg.evaluate("localStorage.removeItem('qa32_ephemeral_capacity')")
def pend_state(pg):
    return pg.evaluate("""() => {
      const g=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}};
      const n=g('hj.exam2.pending.v3'), o=g('hj.exam2.pending'), d=g('hj.exam2.done')||{}, h=g('hj.exam2.hist')||[], w=g('hj.wrong')||[];
      const e=window.__hanjaApp.examState();
      return {n: n&&{v:n.v,rev:n.rev,sub:n.submitted,i:n.i,done:n.ans?n.ans.filter(a=>a&&a.done).length:0}, old: o&&{v:o.v,rev:o.rev,sub:o.submitted,cleared:o.cleared},
        doneN:Object.keys(d).length, hist:h.length, wrong:w.length, wrongIds:w.map(x=>x.id), wrongList: window.__hanjaApp.wrongList().length,
        st: e?{stale:!!e.stale,reason:e.staleReason||'',rev:e.rev,sub:!!e.submitted,i:e.i,done:e.ans.filter(a=>a&&a.done).length}:null};
    }""")

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])
    # ================= R33-01 사자성어 100개 400칸 =================
    print('\n=== R33-01 사자성어 100개 글자별 훈음 ===', flush=True)
    ctx, pg, errs = new_page(browser); enter(pg)
    pg.evaluate("() => window.__hanjaApp.setTab('idiom')"); pg.wait_for_timeout(500)
    R = pg.evaluate("""() => {
      const cards=[...document.querySelectorAll('#iList .icard')];
      const bad=[], miss=[], all=[];
      for(const c of cards){
        const title=c.querySelector('.igas .t').innerText.trim();
        const cells=[...c.querySelectorAll('.ichars .ipchar')];
        const chars=cells.map(x=>x.querySelector('b').innerText.trim()).join('');
        const texts=cells.map(x=>x.innerText.replace(/\\s+/g,' ').trim());
        all.push([title, texts]);
        if(cells.some(x=>x.classList.contains('miss'))) miss.push(title);
        if(chars!==title || texts.length!==Array.from(title).length || cells.some(x=>!x.innerText.trim().endsWith(' ' + (x.innerText.trim().split(' ').pop())))) bad.push([title,chars,texts]);
      }
      const g=t=>{const x=all.find(a=>a[0]===t); return x?x[1]:null;};
      return {n:cards.length, badN:bad.length, bad:bad.slice(0,5), miss, pos: all.reduce((n,x)=>n+Array.from(x[0]).length,0),
        samples:{'四面楚歌':g('四面楚歌'),'螳螂捕蟬':g('螳螂捕蟬'),'青出於藍':g('青出於藍'),'一石二鳥':g('一石二鳥'),
          '塞翁之馬':g('塞翁之馬'),'狐假虎威':g('狐假虎威'),'日就月將':g('日就月將'),'百發百中':g('百發百中'),'天方地軸':g('天方地軸'),'半信半疑':g('半信半疑'),
          '管鮑之交':g('管鮑之交'),'伯牙絶絃':g('伯牙絶絃'),'刮目相對':g('刮目相對'),'自繩自縛':g('自繩自縛'),'臥薪嘗膽':g('臥薪嘗膽'),
          '切磋琢磨':g('切磋琢磨'),'大器晚成':g('大器晚成'),'水滴石穿':g('水滴石穿'),'一舉兩得':g('一舉兩得'),'亡羊補牢':g('亡羊補牢'),
          '暗中摸索':g('暗中摸索'),'畫龍點睛':g('畫龍點睛'),'磨斧作針':g('磨斧作針'),'一瀉千里':g('一瀉千里'),'一目瞭然':g('一目瞭然'),
          '讀書三昧':g('讀書三昧'),'井底之蛙':g('井底之蛙'),'自強不息':g('自強不息')} };
    }""")
    chk('R33-01 사자성어 100개 카드 · 400칸 제목 글자와 순서 일치 · 빈칸/미등록 0', R['n']==100 and R['badN']==0 and not R['miss'] and R['pos']==400, R)
    exp = {
      '四面楚歌': ['四 넉 사','面 낯 면','楚 초나라 초','歌 노래 가'],
      '螳螂捕蟬': ['螳 사마귀 당','螂 사마귀 랑','捕 잡을 포','蟬 매미 선'],
      '青出於藍': ['青 푸를 청','出 날 출','於 어조사 어','藍 쪽 람'],
      '塞翁之馬': ['塞 변방 새','翁 늙은이 옹','之 갈 지','馬 말 마'],
      '狐假虎威': ['狐 여우 호','假 빌릴 가','虎 범 호','威 위엄 위'],
      '日就月將': ['日 날 일','就 나아갈 취','月 달 월','將 나아갈 장'],
      '百發百中': ['百 일백 백','發 필 발','百 일백 백','中 맞힐 중'],
      '切磋琢磨': ['切 끊을 절','磋 갈 차','琢 다듬을 탁','磨 갈 마'],
      '管鮑之交': ['管 대롱 관','鮑 절인 물고기 포','之 갈 지','交 사귈 교'],
      '一瀉千里': ['一 한 일','瀉 쏟을 사','千 일천 천','里 마을 리'],
      '一目瞭然': ['一 한 일','目 눈 목','瞭 밝을 료','然 그럴 연'],
    }
    chk('R33-01 25개 성어 31자리 훈음 정확(표본 11개 성어 44칸)', all(R['samples'].get(k)==v for k,v in exp.items()),
        {k:(R['samples'].get(k),v) for k,v in exp.items() if R['samples'].get(k)!=v})
    chk('R33-01 콘솔 오류 0', len(errs)==0, errs[-3:]); ctx.close()

    # ================= R32-04 밥식변 14자리 =================
    print('\n=== R32-04 밥식변 4자 비교 대상 명확화 ===', flush=True)
    ctx, pg, errs = new_page(browser); enter(pg)
    pg.evaluate('() => window.__hanjaApp.loadStrokeAll()'); pg.wait_for_timeout(1800)
    F = pg.evaluate("""() => {
      const A=window.__hanjaApp;
      const words=[['饭',0],['饭店',0],['米饭',1],['晚饭',1],['午饭',1],['早饭',1],['做饭',1],['饭馆',0],['饭馆',1],['饱',0],['宾馆',1],['饿',0],['体育馆',2],['图书馆',2]];
      const rows=[];
      for(const [w,wi] of words){
        const ch=w[wi];
        for(const lang of ['kr','cn']){
          const r=A.strokeResolve(ch,lang,'hsk',{word:w,wi});
          const lead=A.strokeLeadHtml(r,true).replace(/<[^>]+>/g,' ').replace(/\\s+/g,' ').trim();
          const c=A.strokeCountsOf(r.koCh||r.dispCh);
          rows.push({w,wi,ch,lang,ko:r.koCh,disp:r.dispCh,n:r.D?r.D.s.length:0,lead,note:r.note,
            krN:(r.counts||{}).kr,cnN:(r.counts||{}).cn,hN:(r.counts||{}).h});
        }
      }
      const infos={};
      for(const t of '飯館飢餓飽餘'.split('')){
        const i=A.strokeInfoOf(t);
        infos[t]={note:i&&i.note, notes:i&&i.notes};
      }
      return {rows, infos};
    }""")
    bad=[]
    for r in F['rows']:
        ok = ('飠' in r['note'] and '9획' in r['note'] and '饣' in r['note'] and '3획' in r['note'] and '飠' in r['note'] and '8획' in r['note']
              and f"한국 정자 {r['ko']} {r['hN']}획" in r['note'] and f"중국 간체 {r['ch']} {r['cnN']}획" in r['note'] and f"중국 번체 {r['ko']}" in r['note']
              and f"중국 간체 {r['ch']} {r['cnN']}획" in r['lead'] or (r['lang']=='kr' and f"한국 정자 {r['ko']} {r['hN']}획" in r['lead']))
        # 제목(리드)에 실제 획수와 고른 자형이 있는지 별도 확인
        if r['lang']=='kr': ok = ok and f"한국 정자 {r['ko']} {r['hN']}획" in r['lead'] and f"중국 간체 {r['ch']} {r['cnN']}획" in r['lead']
        else: ok = ok and f"중국 간체 {r['ch']} {r['cnN']}획" in r['lead']
        if not ok: bad.append(r)
    chk('R32-04 13개 단어 14자리 양 탭(kr·cn) 모두 飠 9획 · 饣 3획 · 飠 8획과 제목 획수 일치', len(F['rows'])==28 and not bad, bad[:3])
    old = [r for r in F['rows'] if '중국 표준 飠는 8획이에요' in r['note'] and '饣' not in r['note']]
    chk('R32-04 옛 모호 문구("중국 표준 飠는 8획이에요"만 있고 饣 없음) 0건', not old, old[:2])
    for t in '飯館飢餓飽':
        ok = ('飠' in F['infos'][t]['note'] and '饣' in F['infos'][t]['note'] and '飠' in F['infos'][t]['note'])
        chk(f'R32-04 데이터 안내({t})에 간체 饣·번체 飠·한국 飠 구분', ok, F['infos'][t])
    chk('R32-04 콘솔 오류 0', len(errs)==0, errs[-3:]); ctx.close()

    # ================= R32-01·02 저장 공간 부족 제출·재시도 =================
    print('\n=== R32-01·02 저장 공간 부족(240자) 제출 실패 → 재시도 ===', flush=True)
    ctx, pg, errs = new_page(browser); enter(pg)
    start_exam(pg)
    tap(pg, '[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext')
    lim = fill_space(pg, 240); print('  LIMIT', lim, flush=True)
    tap(pg, '#exYes'); pg.wait_for_timeout(420)
    st1 = pend_state(pg)
    box_txt = pg.locator('#exSaveFailBox').inner_text() if pg.locator('#exSaveFailBox').count() else ''
    shot(pg, 'v39-R32-01-fail-240.png')
    chk('R32-01 여유 240자: 제출 확정 안 됨 · 이력/오답/done 0 · 저장 실패 안내·다시 제출 버튼 표시',
        st1['n']['sub'] is False and st1['doneN']==0 and st1['hist']==0 and st1['wrong']==0 and
        '결과를 저장하지 못했어요' in box_txt and '공간' in box_txt and pg.locator('#exRetrySubmit').count()==1,
        {'st':st1,'box':box_txt[:200]})
    chk('R32-02 실패 때 "오답노트에 담았어요" 거짓 성공 문구 없음·오답 0건',
        '오답노트에 담았어요' not in pg.locator('#trBody').inner_text() and st1['wrongList']==0, st1)
    # 새로고침해도 이어 풀기 남아 있음
    pg.reload(wait_until='load'); pg.wait_for_timeout(800)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(400)
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(200)
    tap(pg, '[data-extab="hsk"]', '[data-exlv="3"]')
    card = pg.locator('#exResume').inner_text() if pg.locator('#exResume').count() else ''
    chk('R32-01 실패 뒤 새로고침: 이어 풀기 남아 있음(2/70)', '이어 풀 답안이 있어요' in card and '2/70' in card, card)
    tap(pg, '#exResumeGo'); pg.wait_for_timeout(400)
    # 공간 확보(임시 키는 새로고침에도 남아 있음) → 다시 제출
    tap(pg, '#exOmr', '[data-jump="69"]', '#exNext')
    release_space(pg)
    tap(pg, '#exYes'); pg.wait_for_timeout(500)
    st2 = pend_state(pg)
    body = pg.locator('#trBody').inner_text()
    m = re.search(r'틀린 글자 (\d+)개 가운데 (\d+)개를 오답노트에 담았어요', body)
    shot(pg, 'v39-R32-01-retry-success.png')
    chk('R32-01 공간 확보 뒤 다시 제출 성공: 이력 1 · done 1 · submitted · 오답 20',
        st2['hist']==1 and st2['doneN']==1 and st2['n']['sub'] is True and st2['wrong']==20, st2)
    chk('R32-02 안내 건수 = 실제 저장 건수(20) · 오답노트 목록 20개',
        bool(m) and int(m.group(2))==20 and st2['wrongList']==20, {'m':m.group(0) if m else None, 'wrongList':st2['wrongList']})
    pg.reload(wait_until='load'); pg.wait_for_timeout(800)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(400)
    pg.evaluate("() => window.__hanjaApp.setTab('wrong')"); pg.wait_for_timeout(400)
    wUI = pg.evaluate("() => ({n: document.querySelectorAll('#wList .witem').length, stat: document.querySelector('#wStat').innerText})")
    chk('R32-02 새로고침 뒤 오답노트 UI 20개 · 결과 안내와 일치', wUI['n']==20 and '20문제' in wUI['stat'], wUI)
    shot(pg, 'v39-R32-02-wrong-20.png')
    chk('R32-01·02 콘솔 오류 0', len(errs)==0, errs[-3:]); ctx.close()

    # ================= R32-01 여유 180·0자 실패 / 0자(여유 있음) 성공 =================
    print('\n=== R32-01 여유 180자·0자 실패 보존 ===', flush=True)
    for margin in (180, 0):
        ctx, pg, errs = new_page(browser); enter(pg); start_exam(pg)
        tap(pg, '[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext')
        fill_space(pg, margin)
        tap(pg, '#exYes'); pg.wait_for_timeout(420)
        s = pend_state(pg)
        box = pg.locator('#exSaveFailBox').count()
        release_space(pg)
        pg.reload(wait_until='load'); pg.wait_for_timeout(800)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg.wait_for_timeout(400)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(200)
        tap(pg, '[data-extab="hsk"]', '[data-exlv="3"]')
        card = pg.locator('#exResume').inner_text() if pg.locator('#exResume').count() else ''
        chk(f'R32-01 여유 {margin}자: 제출 미확정 · 실패 안내 · 새로고침 뒤 이어 풀기 유지',
            s['n']['sub'] is False and s['hist']==0 and s['wrong']==0 and box==1 and '이어 풀 답안이 있어요' in card and '2/70' in card,
            {'st':s, 'box':box, 'card':card[:100]})
        chk(f'R32-01 여유 {margin}자 콘솔 오류 0', len(errs)==0, errs[-3:]); ctx.close()

    # ================= R32-03 저장 차단(구 탭) 잠금·띠·전환 =================
    print('\n=== R32-03 이전 탭 입력 잠금·상시 띠·최신 답안 전환 ===', flush=True)
    ctx, pgA, errsA = new_page(browser); enter(pgA); start_exam(pgA)
    tap(pgA, '[data-xo="2"]', '#exNext')   # A: 1번 답 + 2번으로
    pgB = ctx.new_page(); errsB=[]; pgB.set_default_timeout(15000)
    pgB.on('console', lambda m: errsB.append(m.text) if m.type=='error' else None)
    pgB.on('pageerror', lambda e: errsB.append(str(e)))
    pgB.goto(BASE, wait_until='load'); pgB.wait_for_timeout(750)
    pgB.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pgB.wait_for_timeout(400)
    pgB.evaluate("() => window.__hanjaApp.openTrain('exam')"); pgB.wait_for_timeout(200)
    tap(pgB, '[data-extab="hsk"]', '[data-exlv="3"]', '#exResumeGo'); pgB.wait_for_timeout(350)
    tap(pgB, '[data-xo="0"]', '#exNext', '[data-xo="1"]'); pgB.wait_for_timeout(500)  # B: 2번 ①, 3번 ② → 3답
    pgA.wait_for_timeout(700)
    stA = pend_state(pgA)
    barA = pgA.locator('#exStaleBar').inner_text() if pgA.locator('#exStaleBar').count() else ''
    disA = pgA.evaluate("() => ({opts:[...document.querySelectorAll('#exOpts [data-xo]')].map(b=>b.disabled), n:window.__hanjaApp.examState().ans.filter(a=>a&&a.done).length})")
    shot(pgA, 'v39-R32-03-stale-locked.png')
    chk('R32-03 B가 저장하자 A 즉시 stale·입력 잠금(선택지 disabled)·상시 잠금 띠·답안 수 유지(1)',
        stA['st']['stale'] is True and stA['st']['reason']=='newer' and all(disA['opts']) and disA['n']==1 and
        '다른 탭에서 이 시험의 최신 답안을 저장했어요' in barA and '입력' in barA and '잠갔' in barA,
        {'stA':stA['st'],'dis':disA,'bar':barA[:160]})
    # 잠깐 뜨던 toast가 사라진 뒤에도 띠가 남아 있는지 (2.5초 뒤)
    pgA.wait_for_timeout(2800)
    barA2 = pgA.locator('#exStaleBar').is_visible() if pgA.locator('#exStaleBar').count() else False
    chk('R32-03 알림이 사라진 뒤에도 잠금 띠 유지·입력 전에 알 수 있음', barA2, barA2)
    # 강제 클릭(disabled 우회)도 답안이 바뀌지 않음
    ans_before = pgA.evaluate("() => window.__hanjaApp.examState().ans.filter(a=>a&&a.done).length")
    pgA.evaluate("() => { document.querySelectorAll('#exOpts [data-xo]').forEach(b=>b.click()); }")
    pgA.wait_for_timeout(200)
    ans_after = pgA.evaluate("() => window.__hanjaApp.examState().ans.filter(a=>a&&a.done).length")
    stA2 = pend_state(pgA)
    chk('R32-03 잠긴 A에서 강제 클릭해도 답안·저장본 변화 없음(저장본 3답 유지)',
        ans_before==1 and ans_after==1 and stA2['n']['done']==3, {'before':ans_before,'after':ans_after,'n':stA2['n']})
    shot(pgA, 'v39-R32-03-before-switch.png')
    # 최신 답안으로 전환
    tap(pgA, '#exStaleSwitch'); pgA.wait_for_timeout(500)
    stA3 = pend_state(pgA); barGone = pgA.locator('#exStaleBar').count()
    disA3 = pgA.evaluate("() => [...document.querySelectorAll('#exOpts [data-xo]')].map(b=>b.disabled)")
    shot(pgA, 'v39-R32-03-switched.png')
    chk('R32-03 "최신 답안으로 전환" → A가 최신 3답·i=2로 바뀌고 잠금 해제(띠 사라짐)',
        stA3['st']['stale'] is False and stA3['st']['done']==3 and stA3['st']['i']==2 and barGone==0 and not any(disA3),
        {'st':stA3['st'],'barGone':barGone,'dis':disA3})
    # B가 제출 → A 제출됨 잠금 띠
    tap(pgB, '#exOmr', '[data-jump="69"]', '#exNext', '#exYes'); pgB.wait_for_timeout(600)
    pgA.wait_for_timeout(600)
    stA4 = pend_state(pgA)
    barA4 = pgA.locator('#exStaleBar').inner_text() if pgA.locator('#exStaleBar').count() else ''
    shot(pgA, 'v39-R32-03-submitted-lock.png')
    chk('R32-03 B 제출 뒤 A는 제출됨으로 잠기고 안내 띠 · 기록 1건',
        stA4['st']['stale'] is True and stA4['st']['reason'] in ('submitted','done') and '다른 탭에서 이 시험을 제출했어요' in barA4 and stA4['hist']==1,
        {'st':stA4['st'],'bar':barA4[:160],'hist':stA4['hist']})
    chk('R32-03 콘솔 오류 0 (A/B)', len(errsA)==0 and len(errsB)==0, (errsA[-2:], errsB[-2:])); ctx.close()

    # ================= PBT 지우기 정책 =================
    print('\n=== PBT 지우기 — 필기와 자기 채점 함께 지움 ===', flush=True)
    ctx, pg, errs = new_page(browser, mobile=True, width=320, height=568); enter(pg)
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(180)
    tap(pg, '[data-extab="hsk"]', '[data-exmode="pbt"]', '[data-exlv="2"]', '[data-exprac="real"]', '#exGo'); pg.wait_for_timeout(300)
    tap(pg, '#exOmr', '[data-jump="55"]'); pg.wait_for_timeout(250)
    box = pg.locator('#exCanvas').bounding_box()
    cx, cy = box['x']+box['width']*0.35, box['y']+box['height']*0.4
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx+40, cy+30, steps=6); pg.mouse.move(cx+20, cy+70, steps=5); pg.mouse.up()
    pg.wait_for_timeout(500)
    ink = pg.evaluate("() => { const c=document.querySelector('#exCanvas'); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; return n; }")
    tap(pg, '#exMarkO'); pg.wait_for_timeout(350)
    m1 = pg.evaluate("() => { const s=window.__hanjaApp.examState(); return {mark:s.ans[55]&&s.ans[55].mark, done:s.ans[55]&&s.ans[55].done, n:document.querySelector('#exAnsN').innerText, hint:document.querySelector('.exwhint').innerText}; }")
    shot(pg, 'v39-PBT-marked.png')
    chk('PBT 필기(잉크>0) 뒤 ○ 표시: 답 done·mark=1·답안 수 1/60 · 지우기 안내 문구',
        ink>200 and m1['mark']==1 and m1['done'] is True and m1['n'].startswith('1/60') and '지우기' in m1['hint'] and '함께 지워요' in m1['hint'], {'ink':ink,'m':m1})
    tap(pg, '#exClear'); pg.wait_for_timeout(400)
    ink2 = pg.evaluate("() => { const c=document.querySelector('#exCanvas'); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; return n; }")
    m2 = pg.evaluate("() => { const s=window.__hanjaApp.examState(); const p=JSON.parse(localStorage.getItem('hj.exam2.pending.v3')); return {ans: s.ans[55], saved: p.ans[55], n:document.querySelector('#exAnsN').innerText, sel: document.querySelectorAll('.exwbtns .sel').length}; }")
    shot(pg, 'v39-PBT-cleared.png')
    chk('PBT 지우기: 필기 0 · 자기 채점(○)도 지워짐 · 답안 수 0/60 · 저장본에서도 제거',
        ink2==0 and m2['ans'] is None and m2['saved'] is None and m2['n'].startswith('0/60') and m2['sel']==0, {'ink2':ink2,'m':m2})
    # 빈 답안으로 다시 ○ 눌러도 채점되지 않음(위 정책 확인) — 다시 쓰고 × 표시는 정상
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx+35, cy+25, steps=5); pg.mouse.up(); pg.wait_for_timeout(350)
    tap(pg, '#exMarkX'); pg.wait_for_timeout(300)
    m3 = pg.evaluate("() => { const s=window.__hanjaApp.examState(); return {mark:s.ans[55]&&s.ans[55].mark, n:document.querySelector('#exAnsN').innerText}; }")
    chk('PBT 지운 뒤 다시 쓰고 ×: 정상 채점(mark=0) · 답안 수 1/60', m3['mark']==0 and m3['n'].startswith('1/60'), m3)
    chk('PBT 콘솔 오류 0', len(errs)==0, errs[-3:]); ctx.close()

    # ================= 레이아웃 390×844 / 844×390 (시험 잠금 띠 포함) =================
    print('\n=== 레이아웃 390×844 · 844×390 ===', flush=True)
    for w,h,tag in ((390,844,'390x844'),(844,390,'844x390')):
        ctx, pg, errs = new_page(browser, mobile=(w==390), width=w, height=h); enter(pg)
        start_exam(pg)
        ov = pg.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})")
        shot(pg, f'v39-layout-{tag}-exam.png')
        chk(f'레이아웃 {tag} 시험 화면 가로 넘침 0 · 콘솔 오류 0', ov['sw']<=ov['iw'] and len(errs)==0, {'ov':ov,'errs':errs[-2:]})
        ctx.close()

    passed = sum(1 for r in results if r['ok']); total = len(results)
    print(f'\n=== {passed}/{total} PASS · console errors {len(console_errors)} ===')
    out = {'v': 38, 'script': 'verify_v39_issues', 'passed': passed, 'total': total, 'ok': passed==total, 'console_errors': console_errors, 'results': results}
    (HERE / 'results-v39-issues.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    browser.close(); httpd.shutdown(); httpd.server_close()
