#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v39 전체 검증 (v38 회귀 + 스승님 분석) (390×844 · 서비스워커 차단 · 실제 DOM/클릭)"""
import json, threading, http.server, socketserver, functools, pathlib, re, time

ROOT = pathlib.Path('/workspace/work/happystudy')
SHOTS = pathlib.Path('/workspace/work/cat-chess-v40/shots-regress-v39b')
SHOTS.mkdir(exist_ok=True)
RES = []


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', 8896), functools.partial(Q, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8896/cat-chess/index.html'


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

    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1', '--disable-dev-shm-usage'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.add_init_script("try{navigator.serviceWorker.register=function(){return Promise.reject(new Error('off'))}}catch(e){}")
    pg.set_default_timeout(9000)
    errs = []
    pg.on('console', lambda m: errs.append((m.type, m.text)) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(('pageerror', str(e))))
    bad404 = []
    pg.on('response', lambda r: bad404.append((r.status, r.url)) if r.status >= 400 else None)
    pg.goto(BASE, wait_until='load'); pg.wait_for_timeout(700)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
    pg.click('#titlePlay'); pg.wait_for_timeout(400)

    # ══════════════════ L. AI 상대 해금 잠금 (v39 지시) ══════════════════
    # L1 — AI 대전: 상대는 1단계(삼색이)만 열려 있고 나머지 14종(13품종+클래식2 중 12+2)은 잠김
    pg.evaluate("() => { localStorage.removeItem('catchess_campaign_v1'); showScreen('home'); }")
    pg.wait_for_timeout(250)
    pg.evaluate("() => openSetupFor('ai')"); pg.wait_for_timeout(400)
    lk = pg.evaluate("""() => ({
      mode: mode,
      meLock: document.querySelectorAll('#megrid .kcard.lock').length,
      oppLock: document.querySelectorAll('#kgrid .kcard.lock').length,
      oppTotal: document.querySelectorAll('#kgrid .kcard').length,
      meTotal: document.querySelectorAll('#megrid .kcard').length,
      opp: opponent,
      calicoOn: !!document.querySelector('#kgrid .kcard[data-breed="calico"]').classList.contains('on'),
      disabledAttr: document.querySelector('#kgrid .kcard[data-breed="tuxedo"]').getAttribute('aria-disabled'),
      lockTxt: document.querySelector('#kgrid .kcard[data-breed="tuxedo"] .lkn').textContent
    })""")
    chk('L1a AI 모드 · 상대 잠금 14종', lk['mode'] == 'ai' and lk['oppLock'] == 14 and lk['oppTotal'] == 15, lk)
    chk('L1b 내 편은 전부 열림', lk['meLock'] == 0 and lk['meTotal'] == 15, lk)
    chk('L1c 기본 상대 삼색이', lk['opp'] == 'calico' and lk['calicoOn'], lk)
    chk('L1d 잠긴 카드 aria-disabled', lk['disabledAttr'] == 'true', lk['disabledAttr'])
    chk('L1e 잠금 안내 문구', '클리어' in lk['lockTxt'], lk['lockTxt'])
    pg.screenshot(path=str(SHOTS / '20-ai-opp-lock.png'), full_page=True)

    # L2 — 잠긴 상대는 눌러도 선택되지 않는다
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"tuxedo\"]').click()")
    pg.wait_for_timeout(350)
    lk2 = pg.evaluate("""() => ({opp: opponent, toast: document.getElementById('ccToast').textContent,
      on: !!document.querySelector('#kgrid .kcard[data-breed="calico"]').classList.contains('on')})""")
    chk('L2a 미해금 상대 선택 차단', lk2['opp'] == 'calico' and lk2['on'], lk2)
    chk('L2b 잠금 안내 토스트', '6단계 클리어' in lk2['toast'] or '해금' in lk2['toast'], lk2['toast'])
    # 잠긴 클래식도 막힌다
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"classic_wood\"]').click()")
    pg.wait_for_timeout(300)
    chk('L2c 클래식 상대도 AI 에선 잠김', pg.evaluate("() => opponent") == 'calico', pg.evaluate("() => opponent"))
    # 열린 삼색이는 그대로 선택 가능
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"calico\"]').click()")
    pg.wait_for_timeout(250)

    # L3 — 저장된 상대가 미해금(tuxedo)이면 켤 때 삼색이로 보정
    pg.evaluate("() => { localStorage.setItem('catchess_opponent','tuxedo'); localStorage.setItem('catchess_mode','ai'); }")
    pg.reload(wait_until='load'); pg.wait_for_timeout(600)
    lk3 = pg.evaluate("() => ({opp: opponent, ls: localStorage.getItem('catchess_opponent'), mode: mode})")
    chk('L3a 미해금 저장 상대 자동 보정', lk3['opp'] == 'calico' and lk3['ls'] == 'calico', lk3)
    pg.click('#titlePlay'); pg.wait_for_timeout(300)
    chk('L3b 홈 VS 카드도 삼색이', '삼색이' in pg.inner_text('#heroOppNm'), pg.inner_text('#heroOppNm'))

    # L4 — 1단계를 이기면 2단계(치즈)가 AI 상대로 열린다
    pg.evaluate("""() => localStorage.setItem('catchess_campaign_v1', JSON.stringify({clear: {'1': 1}}))""")
    pg.reload(wait_until='load'); pg.wait_for_timeout(600)
    pg.click('#titlePlay'); pg.wait_for_timeout(300)
    pg.evaluate("() => openSetupFor('ai')"); pg.wait_for_timeout(400)
    lk4 = pg.evaluate("""() => ({lock: document.querySelectorAll('#kgrid .kcard.lock').length,
      cheese: !document.querySelector('#kgrid .kcard[data-breed="cheese"]').classList.contains('lock'),
      angora: document.querySelector('#kgrid .kcard[data-breed="angora"]').classList.contains('lock')})""")
    chk('L4a 1단계 클리어 후 2종 열림', lk4['lock'] == 13 and lk4['cheese'] and lk4['angora'], lk4)
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"cheese\"]').click()")
    pg.wait_for_timeout(300)
    chk('L4b 열린 상대(치즈) 선택 가능', pg.evaluate("() => opponent") == 'cheese', pg.evaluate("() => opponent"))

    # L5 — 2인 대전은 상대도 13품종+클래식 전부 열림
    pg.evaluate("() => { var b=document.querySelector('.segbtn[data-mode=\"2p\"]'); if(b) b.click(); }")
    pg.wait_for_timeout(400)
    lk5 = pg.evaluate("""() => ({mode: mode, lock: document.querySelectorAll('#kgrid .kcard.lock').length,
      meLock: document.querySelectorAll('#megrid .kcard.lock').length})""")
    chk('L5a 2인 대전 상대 잠금 0', lk5['lock'] == 0 and lk5['meLock'] == 0, lk5)
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"tuxedo\"]').click()")
    pg.wait_for_timeout(300)
    chk('L5b 2인 대전에서 턱시도 선택', pg.evaluate("() => opponent") == 'tuxedo', pg.evaluate("() => opponent"))
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"classic_marble\"]').click()")
    pg.wait_for_timeout(300)
    chk('L5c 2인 대전에서 클래식 선택', pg.evaluate("() => opponent") == 'classic_marble', pg.evaluate("() => opponent"))
    pg.click('#megrid .kcard[data-breed="dust"]'); pg.wait_for_timeout(250)
    chk('L5d 내 편은 2인에서도 자유', pg.evaluate("() => playerBreed") == 'dust', pg.evaluate("() => playerBreed"))
    pg.screenshot(path=str(SHOTS / '21-2p-opp-free.png'), full_page=True)

    # L6 — 친구 대전도 전부 열림
    pg.evaluate("() => { var b=document.querySelector('.segbtn[data-mode=\"friend\"]'); if(b) b.click(); }")
    pg.wait_for_timeout(500)
    lk6 = pg.evaluate("() => ({mode: mode, lock: document.querySelectorAll('#kgrid .kcard.lock').length})")
    chk('L6a 친구 대전 상대 잠금 0', lk6['lock'] == 0, lk6)
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"persian\"]').click()")
    pg.wait_for_timeout(300)
    chk('L6b 친구 대전에서 페르시안 선택', pg.evaluate("() => opponent") == 'persian', pg.evaluate("() => opponent"))

    # L7 — 13단계 도장깨기도 같은 규칙(도전 화면에서 고른 상대는 잠기지 않는다)
    pg.evaluate("() => showScreen('home')"); pg.wait_for_timeout(250)
    pg.evaluate("() => { var b=document.querySelector('.segbtn[data-mode=\"ai\"]'); if(b) b.click(); }")
    pg.wait_for_timeout(250)
    pg.evaluate("() => campOpen()"); pg.wait_for_timeout(350)
    pg.click('.ccard[data-stage="2"]'); pg.wait_for_timeout(800)
    lk7 = pg.evaluate("() => ({s:screen, cp:campaign, op:opponent, diff:diff})")
    chk('L7a 2단계 도전 정상 시작(치즈)', lk7['s'] == 'game' and lk7['cp'] == 2 and lk7['op'] == 'cheese', lk7)
    pg.evaluate("() => goHome()"); pg.wait_for_timeout(400)
    pg.evaluate("() => localStorage.removeItem('catchess_campaign_v1')")

    # ══════════════════ H. 공개본 위생 ══════════════════
    src = (ROOT / 'cat-chess/index.html').read_text(encoding='utf-8')
    chk('H1 공개본 🧪 0건', '🧪' not in src, src.count('🧪'))
    sw = (ROOT / 'cat-chess/sw.js').read_text(encoding='utf-8')
    chk('H2 서비스워커 v40(버전 상승 반영)', "cat-chess-v40" in sw)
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
json.dump(RES, open('/workspace/work/happystudy/qa/chess-v40-20261219/results-regress-v39b.json', 'w'), ensure_ascii=False, indent=1)
