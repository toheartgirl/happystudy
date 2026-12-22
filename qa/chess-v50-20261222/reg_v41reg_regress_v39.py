#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v39 전체 검증 (v38 회귀 + 스승님 분석) (390×844 · 서비스워커 차단 · 실제 DOM/클릭)"""
import json, threading, http.server, socketserver, functools, pathlib, re, time

ROOT = pathlib.Path('/workspace/work/happystudy')
SHOTS = pathlib.Path('/workspace/work/cat-chess-v50/shots-regress-v39')
SHOTS.mkdir(exist_ok=True)
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 10123), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:10123/cat-chess/index.html'


def chk(name, cond, extra=''):
    RES.append({'name': name, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + ('   ' + str(extra)[:220] if extra != '' else ''))


def hrow(pg, id_):
    return pg.eval_on_selector('#' + id_, "e => { const r=e.getBoundingClientRect(); const c=getComputedStyle(e); return [Math.round(r.width), Math.round(r.height), c.flexDirection]; }")


def sq(name):
    return (8 - int(name[1])) * 8 + (ord(name[0]) - 97)


def tap_board(pg, name, board='#board'):
    b = pg.eval_on_selector('%s [data-i="%d"]' % (board, sq(name)),
                            "e => { const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    pg.mouse.click(b['x'], b['y'])
    pg.wait_for_timeout(180)


def visible_hangul(pg):
    return pg.evaluate("""() => {
      const out=[]; const w=document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
      while((n=w.nextNode())){
        const t=n.nodeValue.trim(); if(!/[가-힣]/.test(t)) continue;
        const el=n.parentElement; if(!el) continue;
        const cs=getComputedStyle(el); if(cs.display==='none'||cs.visibility==='hidden'||cs.opacity==='0') continue;
        if(!el.offsetParent && cs.position!=='fixed') continue;
        out.push(t.slice(0,50));
      }
      return out;
    }""")


with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])

    # ══════════════════ A. 부팅 · 오류 ══════════════════
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
    pg.set_default_timeout(9000)
    errs = []
    pg.on('console', lambda m: errs.append((m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    bad404 = []
    pg.on('response', lambda r: bad404.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(600)
    chk('A1 첫 화면 로드 · 오류 0', not errs, errs[:2])
    chk('A2 404 없음', not bad404, bad404[:2])
    # 첫 화면 → KR 로 켜 둔다(스크린샷용)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
    chk('A3 언어 KR 전환', pg.evaluate("() => lang") == 'ko')

    # ══════════════════ B. 홈 ══════════════════
    pg.click('#titlePlay'); pg.wait_for_timeout(400)
    acad = hrow(pg, 'homeAcademy'); camp = hrow(pg, 'homeCamp'); ai = hrow(pg, 'homeAi')
    chk('B1 배움 교실 타일 가로 배너', acad[0] > 300 and acad[1] < 90 and acad[2] == 'row', acad)
    chk('B2 13단계 타일 가로 배너', camp[0] > 300 and camp[1] < 90 and camp[2] == 'row', camp)
    chk('B3 AI 대전과 같은 폭', acad[0] == ai[0] == camp[0], (acad, ai, camp))
    pg.screenshot(path=str(SHOTS / '01-home.png'), full_page=True)
    ov = pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    chk('B4 가로 넘침 없음', ov <= 0, ov)
    chk('B5 홈 도전 pill', pg.inner_text('#homeCampPill') == '0/13', pg.inner_text('#homeCampPill'))

    # ══════════════════ C. 13단계 도장깨기 ══════════════════
    pg.click('#homeCamp'); pg.wait_for_timeout(400)
    chk('C1 13장 카드', pg.eval_on_selector_all('.ccard', 'e=>e.length') == 13)
    chk('C2 1단계만 열림', pg.eval_on_selector_all('.ccard.lock', 'e=>e.length') == 12)
    chk('C3 첫 카드 삼색이', '삼색이' in pg.inner_text('.ccard[data-stage="1"]'))
    order = pg.evaluate("""() => [...document.querySelectorAll('.ccard')].map(c => c.querySelector('.cnm').textContent)""")
    chk('C4 13품종 순서', order == ['삼색이', '치즈', '고등어', '스코티시 폴드', '아메숏', '턱시도', '터키시 앙고라',
                                    '랙돌', '페르시안', '아비시니안', '벵갈', '깜냥이', '브숏'], order)
    # 잠긴 단계는 눌러도 안 열린다
    pg.evaluate("() => document.querySelector('.ccard[data-stage=\\\"5\\\"]').click()")
    pg.wait_for_timeout(300)
    chk('C5 잠긴 단계 진입 차단', pg.evaluate("() => screen") == 'campaign')
    pg.screenshot(path=str(SHOTS / '02-campaign.png'), full_page=True)
    pg.click('.ccard[data-stage="1"]'); pg.wait_for_timeout(800)
    st = pg.evaluate("() => ({s:screen, d:diff, cp:campaign, op:opponent, me:myColor})")
    chk('C6 1단계 시작', st['s'] == 'game' and st['d'] == 's1' and st['cp'] == 1 and st['op'] == 'calico' and st['me'] == 'w', st)
    chk('C7 내가 선공(흰색)', pg.evaluate("() => st.turn === 'w'"))
    chk('C8 대국 정보에 단계 표시', '1단계' in pg.inner_text('#infoMode'), pg.inner_text('#infoMode'))
    pg.screenshot(path=str(SHOTS / '03-stage1-game.png'))
    pg.evaluate("() => endGame('mate', true, meColor())"); pg.wait_for_timeout(500)
    chk('C9 클리어 저장', pg.evaluate("() => !!JSON.parse(localStorage.getItem('catchess_campaign_v1')).clear['1']"))
    chk('C10 결과창 클리어 문구', '2단계' in pg.inner_text('#endCamp'), pg.inner_text('#endCamp'))
    pg.screenshot(path=str(SHOTS / '04-stage1-cleared.png'))
    pg.click('#endSetup'); pg.wait_for_timeout(500)
    chk('C11 홈 진행 1/13', pg.inner_text('#homeCampPill') == '1/13', pg.inner_text('#homeCampPill'))
    chk('C12 홈 다음 단계 안내', '2단계' in pg.inner_text('#homeCampSub'), pg.inner_text('#homeCampSub'))
    chk('C13 도전 뒤 자유 대전 난이도 복귀', pg.evaluate("() => /^s\\d+$/.test(diff) === false"), pg.evaluate("() => diff"))
    pg.click('#homeCamp'); pg.wait_for_timeout(300)
    chk('C14 2단계 열림 · 11 잠김', pg.eval_on_selector_all('.ccard.lock', 'e=>e.length') == 11)
    # 언어 바꿔도 캠페인 화면 유지
    pg.click('#langBtnCamp'); pg.wait_for_timeout(300)
    chk('C15 EN 캠페인 한글 0', len(visible_hangul(pg)) == 0, visible_hangul(pg)[:3])
    chk('C16 EN 카드 라벨', 'Play' in pg.inner_text('.ccard[data-stage="2"]'), pg.inner_text('.ccard[data-stage="2"]').replace('\n', '/'))
    pg.click('#langBtnCamp'); pg.wait_for_timeout(250)
    # 새로고침 뒤에도 유지
    pg.reload(wait_until='load'); pg.wait_for_timeout(500)
    pg.click('#titlePlay'); pg.wait_for_timeout(250)
    chk('C17 새로고침 뒤 진행 유지', pg.inner_text('#homeCampPill') == '1/13', pg.inner_text('#homeCampPill'))
    # 기록 지우기
    pg.click('#homeCamp'); pg.wait_for_timeout(300)
    pg.click('#campReset'); pg.wait_for_timeout(300)
    chk('C18a 기록 지우기 1차 확인 요청', pg.inner_text('#campCount') == '1/13' and '한 번 더' in pg.evaluate("() => document.getElementById('ccToast').textContent"), pg.evaluate("() => document.getElementById('ccToast').textContent"))
    pg.click('#campReset'); pg.wait_for_timeout(400)
    chk('C18b 두 번 눌러 기록 지우기', pg.inner_text('#campCount') == '0/13' and pg.eval_on_selector_all('.ccard.lock', 'e=>e.length') == 12)
    pg.click('#campBack'); pg.wait_for_timeout(300)

    # ══════════════════ D. 뒤로가기 ══════════════════
    def navst():
        return pg.evaluate("() => ({s:screen, d:__navD, toast:document.getElementById('ccToast').textContent})")
    pg.click('#homeCamp'); pg.wait_for_timeout(250)
    chk('D0 홈→캠페인 겹', navst()['d'] == 2, navst())
    pg.go_back(); pg.wait_for_timeout(350)
    chk('D1 캠페인 뒤로 → 홈 유지', navst()['s'] == 'home', navst())
    pg.click('#homeSet'); pg.wait_for_timeout(250)
    pg.go_back(); pg.wait_for_timeout(350)
    chk('D2 설정창 뒤로 → 닫힘', pg.evaluate("() => document.getElementById('setOvl').hidden") and navst()['s'] == 'home', navst())
    pg.click('#homeAi'); pg.wait_for_timeout(900)
    pg.click('#settingsBtn'); pg.wait_for_timeout(250)
    pg.go_back(); pg.wait_for_timeout(350)
    chk('D3 대국 중 설정 뒤로 → 대국 유지', navst()['s'] == 'game' and pg.evaluate("() => document.getElementById('setOvl').hidden"), navst())
    pg.go_back(); pg.wait_for_timeout(400)
    chk('D4 대국 뒤로 → 홈', navst()['s'] == 'home', navst())
    pg.go_back(); pg.wait_for_timeout(400)
    chk('D5 홈 뒤로 → 타이틀', navst()['s'] == 'title', navst())
    pg.go_back(); pg.wait_for_timeout(400)
    n = navst()
    chk('D6 타이틀 뒤로 → 앱 안 꺼짐 + 안내', n['s'] == 'title' and '한 번 더' in n['toast'], n)
    chk('D7 안전 겹 유지', n['d'] == 1, n)

    # ══════════════════ E. 배움 교실 ══════════════════
    pg.click('#titlePlay'); pg.wait_for_timeout(300)
    pg.click('#homeAcademy'); pg.wait_for_timeout(500)
    va = pg.evaluate("() => window.__ccAcad.verifyAll()")
    chk('E1 퍼즐·레슨 212/212 엔진 검증(v45: 레슨55스텝+퍼즐200)', va['ok'] and va['counts']['total'] == 212, va['counts'])
    chk('E2 허브 탭 2개', pg.eval_on_selector_all('.acadtab', 'e=>e.length') == 2)
    chk('E3 이어서 하기 버튼', pg.is_visible('#acadResume') and '이어서' in pg.inner_text('#acadResume'))
    chk('E4 코스1 카드 12', pg.eval_on_selector_all('.acadpane .acadcard', 'e=>e.length') == 12)
    pg.screenshot(path=str(SHOTS / '05-academy-hub.png'), full_page=True)
    pg.click('.acadtab[data-tab="1"]'); pg.wait_for_timeout(250)
    chk('E5 코스2 갈래 5', pg.eval_on_selector_all('.acadpane .acadcard', 'e=>e.length') == 5)
    pg.screenshot(path=str(SHOTS / '06-academy-tactics.png'), full_page=True)
    pg.click('.acadtab[data-tab="0"]'); pg.wait_for_timeout(200)
    pg.click('.acadcard[data-lesson="L04"]'); pg.wait_for_timeout(400)
    tap_board(pg, 'b1', '#acadBoard'); tap_board(pg, 'c3', '#acadBoard')
    chk('E6 레슨 정답 판정', pg.evaluate("() => __ccAcad.state().phase") == 'done')
    chk('E7 자동 전환 전 0.9초에는 그대로', pg.wait_for_timeout(900) or pg.evaluate("() => __ccAcad.state().step") == 0)
    chk('E8 다음 버튼 활성', pg.evaluate("() => document.getElementById('acadNextBtn').disabled") is False)
    pg.wait_for_timeout(900)
    chk('E9 1.5초 뒤 자동 다음 단계', pg.evaluate("() => __ccAcad.state().step") == 1, pg.evaluate("() => __ccAcad.state().step"))
    pg.screenshot(path=str(SHOTS / '07-academy-autostep.png'))
    tap_board(pg, 'b1', '#acadBoard'); tap_board(pg, 'a3', '#acadBoard')
    pg.wait_for_timeout(300)
    pg.click('#acadNextBtn'); pg.wait_for_timeout(300)
    chk('E10 다음 버튼으로 즉시 이동', pg.evaluate("() => __ccAcad.state().step") == 2, pg.evaluate("() => __ccAcad.state()"))
    pg.go_back(); pg.wait_for_timeout(350)
    e1 = pg.evaluate("() => ({s:screen, v:(window.__ccAcad?__ccAcad.state().view:'-')})")
    pg.go_back(); pg.wait_for_timeout(350)
    e2 = pg.evaluate("() => screen")
    chk('E11 레슨 뒤로 → 허브', e1['s'] == 'academy' and e1['v'] == 'hub', e1)
    chk('E12 허브 뒤로 → 홈', e2 == 'home', e2)

    # ══════════════════ F. AI 난이도 계단 ══════════════════
    timing = pg.evaluate("""() => {
      const out = {};
      const levels = ['easy','sprout','normal','tactics','hard','king','s1','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','s12','s13'];
      for (const lv of levels){
        const t0 = performance.now();
        let ok = 0;
        for (let i=0;i<2;i++){ const s = freshState(); const mv = pickAIMove(s, lv); if (mv) ok++; }
        out[lv] = {ms: Math.round((performance.now()-t0)/2), ok: ok};
      }
      return out;
    }""")
    chk('F1 19단계 모두 합법 수 반환', all(v['ok'] == 2 for v in timing.values()), {k: v['ok'] for k, v in timing.items()})
    budgets = {'easy':40,'sprout':70,'normal':150,'tactics':240,'hard':1050,'king':1400,
               's1':60,'s2':60,'s3':60,'s4':80,'s5':160,'s6':180,'s7':260,'s8':320,'s9':380,
               's10':420,'s11':250,'s12':500,'s13':900}
    budget_ok = all(timing[lv]['ms'] <= max(150, budgets.get(lv, 400) * 2.2) for lv in timing)
    chk('F2 단계별 생각 시간 상한', budget_ok, {k: v['ms'] for k, v in timing.items()})
    depth = pg.evaluate("""() => {
      const res = {};
      for (const lv of ['s1','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','s12','s13','easy','normal','hard']){
        let d = 0, ms = 0;
        for (let i=0;i<3;i++){ const mv = pickAIMove(st, lv); d = Math.max(d, AI_LAST.depth); ms += AI_LAST.ms; }
        res[lv] = {depth: d, ms: Math.round(ms/3)};
      }
      return res;
    }""")
    chk('F3 얕은 단계는 1수만 본다', depth['s1']['depth'] == 1 and depth['s3']['depth'] == 1, depth['s1'])
    chk('F4 최종 보스가 가장 깊이 본다', depth['s13']['depth'] >= 3 and depth['s13']['depth'] >= depth['s7']['depth'], depth)
    chk('F5 중급·상급 깊이 계단', depth['s7']['depth'] >= 2 and depth['s11']['depth'] >= depth['s7']['depth'], {k: v['depth'] for k, v in depth.items()})

    # ══════════════════ G. 회귀 (대국 · 2인 · 도감 · 언어) ══════════════════
    pg.click('#homeAi'); pg.wait_for_timeout(800)
    tap_board(pg, 'e2'); tap_board(pg, 'e4')
    pg.wait_for_timeout(1500)
    chk('G1 AI 대국 착수·응수', pg.evaluate("() => hist.length") >= 2, pg.evaluate("() => hist.length"))
    pg.evaluate("() => goHome()"); pg.wait_for_timeout(400)
    pg.click('#home2p'); pg.wait_for_timeout(700)
    tap_board(pg, 'd2'); tap_board(pg, 'd4')
    chk('G2 2인 대전 착수', pg.evaluate("() => hist.length") == 1)
    pg.evaluate("() => goHome()"); pg.wait_for_timeout(300)
    pg.click('#homeDex'); pg.wait_for_timeout(400)
    chk('G3 도감 열림', pg.is_visible('#legendOvl'))
    pg.go_back(); pg.wait_for_timeout(300)
    chk('G4 도감 뒤로 닫힘', pg.evaluate("() => document.getElementById('legendOvl').hidden"))
    pg.click('#homeNet'); pg.wait_for_timeout(600)
    chk('G5 친구 대전 화면', pg.is_visible('#friendSec') or pg.is_visible('#netMsg') or 'friend' in pg.evaluate("() => mode"), pg.evaluate("() => mode"))
    pg.go_back(); pg.wait_for_timeout(300)
    # EN 모드 한글 0
    pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(400)
    h = visible_hangul(pg)
    chk('G6 홈 EN 한글 0', not h, h[:3])
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(300)

    # ══════════════════ K. 🐱 킹냥이 스승님 (v39) ══════════════════
    # K0 — 대국 0판: 홈 타일 안내 + 리포트 빈 상태
    pg.evaluate("() => { localStorage.removeItem('catchess_coach_v1'); if (window.__ccCoach) __ccCoach.refresh(); }")
    pg.evaluate("() => showScreen('home')"); pg.wait_for_timeout(400)
    chk('K0a 홈 타일 대국 0판 안내', '한 판' in pg.inner_text('#homeCoachSub'), pg.inner_text('#homeCoachSub'))
    cw = hrow(pg, 'homeCoach')
    chk('K0b 스승님 타일 가로 배너', cw[0] > 300 and cw[1] < 90 and cw[2] == 'row', cw)
    chk('K0c 다른 타일과 같은 폭', cw[0] == hrow(pg, 'homeAcademy')[0], (cw, hrow(pg, 'homeAcademy')))
    pg.click('#homeCoach'); pg.wait_for_timeout(350)
    chk('K0d 리포트 열림', pg.is_visible('#coachOvl'))
    chk('K0e 0판 안내 문구', '한 판' in pg.inner_text('#coachBody'), pg.inner_text('#coachBody')[:80])
    pg.screenshot(path=str(SHOTS / '15-coach-empty.png'), full_page=True)
    pg.click('#coachClose'); pg.wait_for_timeout(300)
    chk('K0f 리포트 닫힘', pg.evaluate("() => document.getElementById('coachOvl').hidden"))

    # K1 — 분석 엔진 유닛: 실수가 있는 패배 수순(나이트를 공짜로 내줌)
    LOSS = ['e2e4', 'e7e5', 'd1h5', 'b8c6', 'h5f3', 'd7d6', 'f3f7', 'e8f7']
    log = pg.evaluate("""(seq) => {
      const S = (n) => (8 - parseInt(n[1],10))*8 + (n.charCodeAt(0)-97);
      return seq.map((m,i) => ({f:S(m.slice(0,2)), t:S(m.slice(2,4)), p:'', e:0, c:'', col: i%2===0?'w':'b', ms: 2600}));
    }""", LOSS)
    unit = pg.evaluate("""(log) => {
      const t0 = performance.now();
      const r = __ccCoach.analyze(log, {me:'w', result:'loss', reason:'resign', mode:'ai'});
      return {ms: Math.round(performance.now()-t0), ...r};
    }""", log)
    chk('K1a 분석 성공·4수 인식', unit['ok'] and unit['moves'] == 4, (unit.get('ok'), unit.get('moves')))
    bl0 = unit['blunders'][0] if unit['blunders'] else {}
    chk('K1b 공짜로 잃은 수 지목(4수째 퀸)', bl0.get('num') == 4 and bl0.get('t') == 'q', bl0)
    chk('K1c 대안 수 제시', bool(bl0.get('alt')) and bl0.get('alt') != bl0.get('san'), bl0)
    chk('K1d hanging_piece 태그', unit['tags'].get('hanging_piece') == 1, unit['tags'])
    chk('K1e 대안 수가 말을 지켜 줌', bl0.get('saves') is True, bl0)
    chk('K1f 분석 300ms 이내', unit['ms'] <= 300, unit['ms'])

    # K2 — 실제 대국(commitMove 경로) → 결과창 분석 카드
    pg.evaluate("() => { try { localStorage.removeItem('catchess_coach_v1'); } catch(e){} }")
    pg.evaluate("() => { window.__sched = window.scheduleAI; window.scheduleAI = function(){}; quickStart('ai'); }")
    pg.wait_for_timeout(500)
    bad = pg.evaluate("""(seq) => {
      const S = (n) => (8 - parseInt(n[1],10))*8 + (n.charCodeAt(0)-97);
      for (const m of seq) {
        const from = S(m.slice(0,2)), to = S(m.slice(2,4));
        const lm = legalMoves(st).filter(x => x.from === from && x.to === to);
        if (!lm.length) return 'illegal ' + m;
        commitMove(lm[0]);
      }
      return 'ok';
    }""", LOSS)
    chk('K2a 수순 재생', bad == 'ok', bad)
    pg.evaluate("() => endGame('resign', true)"); pg.wait_for_timeout(900)
    chk('K2b 결과창에 스승님 카드', pg.is_visible('#endCoach'))
    txt = pg.inner_text('#endCoach')
    chk('K2c 수 번호·지적 포함', ('4수째' in txt) and ('퀸' in txt), txt.replace('\n', ' / ')[:200])
    chk('K2c2 대안 수까지 안내', ('대신' in txt) and ('지킬 수 있었어요' in txt), txt.replace('\n', ' / ')[:200])
    chk('K2d 잘한 점 칭찬 포함', '잘한 점' in txt, txt[-120:])
    chk('K2e 코스 바로가기 버튼', pg.eval_on_selector_all('#endCoachActs .cbtn', 'e=>e.length') >= 2)
    chk('K2f 1판 기록 저장', pg.evaluate("() => __ccCoach.state().games") == 1, pg.evaluate("() => __ccCoach.state()"))
    pg.screenshot(path=str(SHOTS / '10-coach-result-loss.png'), full_page=True)

    # K3 — 누적 리포트 + 추천 코스
    pg.evaluate("() => { document.getElementById('endCoachActs').querySelectorAll('.cbtn')[1].click(); }")
    pg.wait_for_timeout(400)
    chk('K3a 리포트 열림', pg.is_visible('#coachOvl'))
    rb = pg.inner_text('#coachBody')
    chk('K3b TOP1 습관 표시', '공짜 말' in rb, rb.replace('\n', ' / ')[:200])
    chk('K3c 맞춤 팁 문구', '이 말이 잡히면' in rb, rb[:200])
    chk('K3d 추천 코스 버튼', '포크' in rb, rb[-160:])
    pg.screenshot(path=str(SHOTS / '11-coach-report.png'), full_page=True)
    # 뒤로가기로 리포트만 닫힌다
    pg.go_back(); pg.wait_for_timeout(400)
    nv = pg.evaluate("() => ({o:document.getElementById('coachOvl').hidden, e:document.getElementById('endOvl').hidden, s:screen})")
    chk('K3e 뒤로가기 → 리포트만 닫힘(결과창 유지)', nv['o'] and (not nv['e']) and nv['s'] == 'game', nv)
    pg.click('#endSetup'); pg.wait_for_timeout(500)
    chk('K3e2 결과창에서 홈으로', pg.evaluate("() => screen") == 'home', pg.evaluate("() => screen"))
    # 홈 타일에 습관 요약
    chk('K3f 홈 타일 습관 요약', '공짜 말' in pg.inner_text('#homeCoachSub'), pg.inner_text('#homeCoachSub'))
    chk('K3g 홈 타일 1판', '1' in pg.inner_text('#homeCoachPill'), pg.inner_text('#homeCoachPill'))

    # K4 — 추천 코스 바로가기 → 배움 교실 퍼즐
    pg.click('#homeCoach'); pg.wait_for_timeout(350)
    pg.evaluate("() => document.querySelector('#coachBody .cbtn').click()")
    pg.wait_for_timeout(500)
    stc = pg.evaluate("() => ({s:screen, a:__ccAcad.state()})")
    chk('K4a 추천 코스가 배움 교실 퍼즐로 연결', stc['s'] == 'academy' and stc['a']['view'] == 'play' and stc['a']['cat'] == 1, stc)
    chk('K4b 엉뚱한 곳 아님(포크 갈래)', pg.evaluate("() => __ccAcad.state().item") is not None and str(pg.evaluate("() => __ccAcad.state().item")).startswith('P2'),
        pg.evaluate("() => __ccAcad.state().item"))
    pg.screenshot(path=str(SHOTS / '12-coach-course.png'), full_page=True)

    # K5 — 승리(메이트) 판: 마지막 수 칭찬
    pg.evaluate("() => { showScreen('home'); }"); pg.wait_for_timeout(300)
    pg.evaluate("() => { window.scheduleAI = function(){}; quickStart('ai'); }")
    pg.wait_for_timeout(400)
    WIN = ['e2e4', 'e7e5', 'f1c4', 'b8c6', 'd1h5', 'g8f6', 'h5f7']
    okw = pg.evaluate("""(seq) => {
      const S = (n) => (8 - parseInt(n[1],10))*8 + (n.charCodeAt(0)-97);
      for (const m of seq) {
        const from = S(m.slice(0,2)), to = S(m.slice(2,4));
        const lm = legalMoves(st).filter(x => x.from === from && x.to === to);
        if (!lm.length) return 'illegal ' + m;
        commitMove(lm[0]);
      }
      return 'ok';
    }""", WIN)
    pg.wait_for_timeout(1100)
    chk('K5a 메이트로 판 종료', pg.evaluate("() => !!over"), pg.evaluate("() => ({over:over, log:moveLog.length})"))
    chk('K5b 결과창 카드', pg.is_visible('#endCoach'))
    ps = pg.evaluate("() => __ccCoach.state().last && __ccCoach.state().last.praise")
    chk('K5c 메이트 칭찬', ps and ps.get('kind') == 'mate', ps)
    chk('K5d 2판 누적', pg.evaluate("() => __ccCoach.state().games") == 2, pg.evaluate("() => __ccCoach.state().games"))
    pg.screenshot(path=str(SHOTS / '13-coach-result-win.png'), full_page=True)

    # K6 — 한/영 전환
    pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(400)
    en = pg.inner_text('#endCoach')
    chk('K6a EN 결과 카드 한글 0', len([c for c in en if '\uac00' <= c <= '\ud7a3']) == 0, en[:160])
    chk('K6b EN 카드 제목', 'King Coach' in en, en[:80])
    pg.evaluate("() => __ccCoach.open()"); pg.wait_for_timeout(300)
    enr = pg.inner_text('#coachOvl')
    chk('K6c EN 리포트 한글 0', len([c for c in enr if '\uac00' <= c <= '\ud7a3']) == 0, enr[:200])
    pg.screenshot(path=str(SHOTS / '14-coach-report-en.png'), full_page=True)
    pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(300)
    chk('K6d KR 복귀', '스승님' in pg.inner_text('#coachOvl'), pg.inner_text('#coachTitle'))
    pg.evaluate("() => __ccCoach.close()"); pg.wait_for_timeout(200)

    # K7 — 긴 대국 분석 시간(60수) 300ms 이내
    perf = pg.evaluate("""() => {
      window.scheduleAI = function(){};
      quickStart('ai');
      let seed = 7777;
      const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
      let n = 0;
      while (!over && n < 60) {
        const lm = legalMoves(st);
        if (!lm.length) break;
        commitMove(lm[(rnd() * lm.length) | 0]);
        n++;
      }
      const log = moveLog.slice(0);
      const me = meColor();
      const t0 = performance.now();
      const r = __ccCoach.analyze(log, {me: me, result: 'draw', reason: '', mode: 'ai'});
      return {ms: Math.round(performance.now() - t0), logLen: log.length, ok: r.ok, tags: r.tags, moves: r.moves};
    }""")
    chk('K7a 긴 대국 분석 300ms 이내', perf['ms'] <= 300, perf)
    chk('K7b 긴 대국도 분석 성공', perf['ok'] and perf['moves'] >= 20, perf)
    pg.evaluate("() => { if (!over) endGame('resign', false); }"); pg.wait_for_timeout(600)
    pg.evaluate("() => { window.scheduleAI = window.__sched || window.scheduleAI; }")

    ctx.close()
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
for r in RES:
    if not r['ok']:
        print('  FAIL:', r['name'], r['extra'])
json.dump(RES, open('/workspace/work/happystudy/qa/chess-v50-20261222/results-regress-v39.json', 'w'), ensure_ascii=False, indent=1)
