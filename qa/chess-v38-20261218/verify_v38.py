#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v38 전체 검증 (390×844 · 서비스워커 차단 · 실제 DOM/클릭)"""
import json, threading, http.server, socketserver, functools, pathlib, re, time

ROOT = pathlib.Path('/workspace/work/happystudy')
SHOTS = pathlib.Path('/workspace/work/cat-chess-v38/shots')
SHOTS.mkdir(exist_ok=True)
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8880), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8880/cat-chess/index.html'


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
    br = pw.chromium.launch()

    # ══════════════════ A. 부팅 · 오류 ══════════════════
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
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
    chk('E1 퍼즐·레슨 72/72 엔진 검증', va['ok'] and va['counts']['total'] == 72, va['counts'])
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

    # ══════════════════ H. 공개본 위생 ══════════════════
    src = (ROOT / 'cat-chess/index.html').read_text(encoding='utf-8')
    chk('H1 공개본 🧪 0건', '🧪' not in src, src.count('🧪'))
    sw = (ROOT / 'cat-chess/sw.js').read_text(encoding='utf-8')
    chk('H2 서비스워커 v38', "cat-chess-v38" in sw)
    hub = (ROOT / 'index.html').read_text(encoding='utf-8')
    chk('H3 허브 카드 문구 갱신', '13단계 왕국 도전' in hub and  '9품종 냥이와 두는 체스' not in hub)

    # ══════════════════ I. 레이아웃 (360/430) ══════════════════
    for w in (360, 430):
        p2 = br.new_page(viewport={'width': w, 'height': 844}, device_scale_factor=2)
        p2.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
        p2.goto(BASE, wait_until='load'); p2.wait_for_timeout(400)
        p2.click('#langBtnTitle'); p2.wait_for_timeout(200)
        p2.click('#titlePlay'); p2.wait_for_timeout(300)
        o1 = p2.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        a = p2.eval_on_selector('#homeAcademy', "e=>{const r=e.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)];}")
        p2.click('#homeCamp'); p2.wait_for_timeout(300)
        o2 = p2.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        p2.screenshot(path=str(SHOTS / ('09-campaign-%d.png' % w)), full_page=True)
        p2.close()
        chk('I%d 홈·캠페인 넘침 없음 %dpx' % (w, w), o1 <= 0 and o2 <= 0, (o1, o2))
        chk('I%d 배움 교실 타일 정상 %dpx' % (w, w), a[1] < 90 and a[0] > 280, a)

    # ══════════════════ J. 최종 오류 ══════════════════
    e404 = [b for b in bad404 if 'favicon' not in b[1] and '/api/' not in b[1]]
    chk('J0 404 없음(전체)', not e404, e404[:4])
    real_err = [e for e in errs if e[0] in ('error', 'pageerror') and 'favicon' not in e[1] and 'Failed to load resource' not in e[1]]
    chk('J1 전체 콘솔 오류 0 (친구대전 api/ping 404 는 정적 호스팅 정상 동작)', not real_err, real_err[:3])

    ctx.close()
    br.close()

ok = sum(1 for r in RES if r['ok'])
print('\n==== %d/%d PASS ====' % (ok, len(RES)))
for r in RES:
    if not r['ok']:
        print('  FAIL:', r['name'], r['extra'])
json.dump(RES, open('/workspace/work/cat-chess-v38/qa/results-v38.json', 'w'), ensure_ascii=False, indent=1)
