#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v41 R39-05 — AI 상대 해금 안내가 실제 해금 조건(직전 단계 클리어)과 같은지.

1~13단계 전수: 잠금 카드 라벨·터치 안내·실제 잠금 판정이 모두 (n-1)단계 기준인지 (KR·EN)
1단계를 이기기 전/후(실제 endGame 경로로 campMarkClear) 2단계·치즈가 열리는지
"""
import sys
sys.path.insert(0, '/workspace/work/happystudy/qa/chess-v50-20261222')
from common import QA, SHOTS, NO_SW, serve, launch, new_ctx, Res, tap_sel

PORT = 10116
BASE = 'http://127.0.0.1:%d/cat-chess/index.html' % PORT
R = Res('r39-05')


def ktap(pg, breed, wait=240):
    b = pg.eval_on_selector('#kgrid .kcard[data-breed="%s"]' % breed,
                            "e => { e.scrollIntoView({block:'center'}); const r=e.getBoundingClientRect(); return {x:r.x+r.width/2, y:r.y+r.height/2}; }")
    pg.touchscreen.tap(b['x'], b['y']); pg.wait_for_timeout(wait)


def main():
    serve(PORT)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br, args = launch(pw)
        print('launch args', args)
        ctx, pg = new_ctx(br, NO_SW, 390, 844)
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until='domcontentloaded'); pg.wait_for_timeout(600)
        pg.evaluate("() => { localStorage.clear(); localStorage.setItem('catchess_lang','ko'); setLang('ko'); mode='ai'; showScreen('setup'); }"); pg.wait_for_timeout(350)

        stages = pg.evaluate("() => CAMP_STAGES.map(s => ({n:s.n, id:s.id, short:(BREEDS.find(b=>b.id===s.id)||{}).short || s.id}))")
        R.chk('13단계 표 있음', len(stages) == 13 and stages[0]['id'] == 'calico' and stages[12]['id'] == 'dust', len(stages))

        # ── 새 프로필: 1단계만 열림, 2~13단계는 '(n-1)단계 클리어' ─────────────
        info = pg.evaluate("""() => CAMP_STAGES.map(s => { const c=document.querySelector('#kgrid .kcard[data-breed="'+s.id+'"]');
            const img=c.querySelector('.pc'); return {n:s.n, id:s.id, short:(BREEDS.find(b=>b.id===s.id)||{}).short || s.id, locked:oppLocked(s.id), cls:c.className, lkn:(c.querySelector('.lkn')||{}).textContent||'', aria:c.getAttribute('aria-disabled'), hasLock: c.querySelectorAll('.lk').length>0}; })""")
        R.chk('1단계(삼색이)는 잠금 아님', info[0]['locked'] is False and 'lock' not in info[0]['cls'], info[0])
        for it in info[1:]:
            n = it['n']
            R.chk('%d단계 카드: 잠김 · 라벨 "%d단계 클리어"' % (n, n - 1), it['locked'] and it['lkn'] == ('%d단계 클리어' % (n - 1)) and 'lock' in it['cls'] and it['aria'] == 'true', it)

        # 잠긴 카드 터치 → 안내 문구 (2~13단계 전수)
        for it in info[1:]:
            n = it['n']
            ktap(pg, it['id'])
            toast = pg.evaluate("() => document.getElementById('ccToast').textContent")
            R.chk('%d단계(%s) 터치 → "%d단계 클리어 시 해금"' % (n, it['short'], n - 1), toast == ('%d단계 클리어 시 해금' % (n - 1)), toast)
        # 클래식은 AI 상대 잠김(2인·친구만)
        ktap(pg, 'classic_marble')
        t_classic = pg.evaluate("() => document.getElementById('ccToast').textContent")
        c_lbl = pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"classic_marble\"] .lkn').textContent")
        c_lk = pg.evaluate("() => oppLocked('classic_marble')")
        R.chk('클래식 기물은 AI 상대 잠김 · "2인·친구만"', c_lk is True and c_lbl == '2인·친구만' and '2인·친구' in t_classic, (t_classic, c_lbl))
        pg.screenshot(path=str(SHOTS / 'r3905-locked-ko.png'))

        # ── EN 문구 ─────────────────────────────────────────────────────────
        pg.evaluate("() => setLang('en')"); pg.wait_for_timeout(300)
        en_bad = []
        for it in info[1:]:
            n = it['n']
            ktap(pg, it['id'])
            toast = pg.evaluate("() => document.getElementById('ccToast').textContent")
            lkn = pg.evaluate("(id) => document.querySelector('#kgrid .kcard[data-breed=\"'+id+'\"] .lkn').textContent", it['id'])
            if toast != ('Clear stage %d to unlock' % (n - 1)) or lkn != ('Stage %d' % (n - 1)):
                en_bad.append((n, toast, lkn))
        R.chk('EN: 2~13단계 안내·라벨 모두 직전 단계 번호', not en_bad, en_bad[:3])
        pg.screenshot(path=str(SHOTS / 'r3905-locked-en.png'))
        ktap(pg, 'classic_marble')
        R.chk('EN 클래식: Locked as a rival 안내', 'Locked as a rival' in pg.evaluate("() => document.getElementById('ccToast').textContent"), pg.evaluate("() => document.getElementById('ccToast').textContent"))
        pg.evaluate("() => setLang('ko')"); pg.wait_for_timeout(250)

        # ── 1단계 승리(실제 endGame 경로) 전후: 2단계·치즈 열림 ────────────────
        pg.evaluate("() => { campaign = 0; startStage(1); }"); pg.wait_for_timeout(450)
        st0 = pg.evaluate("() => ({screen:screen, mode:mode, campaign:campaign, opp:opponent, cleared:campCleared(1)})")
        R.chk('1단계 도전 시작: 캠페인 1·삼색이·아직 클리어 전', st0['screen'] == 'game' and st0['campaign'] == 1 and st0['opp'] == 'calico' and st0['cleared'] is False, st0)
        pg.evaluate("() => { endGame('mate', true, 'w'); }"); pg.wait_for_timeout(500)
        after_win = pg.evaluate("() => ({cleared:campCleared(1), locked2:oppLocked('cheese'), locked3:oppLocked('mackerel'), over:over, endShown:!document.getElementById('endOvl').hidden, endCamp:document.getElementById('endCamp').textContent})")
        R.chk('1단계 승리: campCleared(1) · 치즈(2단계) 잠금 해제 · 3단계는 여전히 잠김', after_win['cleared'] and not after_win['locked2'] and after_win['locked3'], after_win)
        R.chk('1단계 승리 결과창: "1단계 클리어! 2단계가 열렸어요"', after_win['endShown'] and '1단계 클리어' in after_win['endCamp'] and '2단계가 열렸어요' in after_win['endCamp'], after_win['endCamp'])
        pg.screenshot(path=str(SHOTS / 'r3905-stage1-win.png'))
        pg.evaluate("() => { document.getElementById('endOvl').hidden = true; goHome(); }"); pg.wait_for_timeout(400)
        pg.evaluate("() => showScreen('setup')"); pg.wait_for_timeout(300)
        post = pg.evaluate("""() => ['cheese','mackerel'].map(id => { const c=document.querySelector('#kgrid .kcard[data-breed="'+id+'"]'); return {id, cls:c.className, lkn:c.querySelector('.lkn').textContent, locked:oppLocked(id)}; })""")
        R.chk('승리 뒤 setup: 치즈 해금(라벨 없음) · 고등어는 "2단계 클리어"', (not post[0]['locked']) and post[0]['lkn'] == '' and 'lock' not in post[0]['cls'] and post[1]['locked'] and post[1]['lkn'] == '2단계 클리어', post)
        ktap(pg, 'cheese')
        R.chk('승리 뒤 치즈 터치 → 상대가 치즈로 선택됨', pg.evaluate("() => opponent") == 'cheese', pg.evaluate("() => opponent"))
        ktap(pg, 'mackerel')
        R.chk('승리 뒤에도 고등어 터치는 "2단계 클리어 시 해금"', pg.evaluate("() => document.getElementById('ccToast').textContent") == '2단계 클리어 시 해금', pg.evaluate("() => document.getElementById('ccToast').textContent"))

        # ── 2~13단계 순차 클리어(상태 주입) → 승리 직후 전부 해금·안내 일치 ─────
        bad = []
        pg.evaluate("() => { localStorage.removeItem('catchess_campaign_v1'); oppFixLock(); refreshSetup(); }"); pg.wait_for_timeout(200)
        for n in range(2, 14):
            pg.evaluate("(k) => { campMarkClear(k); oppFixLock(); refreshSetup(); }", n - 1); pg.wait_for_timeout(120)
            res = pg.evaluate("""(n) => {
              const st=CAMP_STAGES[n-1];
              return {locked:oppLocked(st.id), need:oppLockNeed(st.id), lkn:document.querySelector('#kgrid .kcard[data-breed="'+st.id+'"] .lkn').textContent,
                      prevCleared:campCleared(n-1), nextLocked:n<13?oppLocked(CAMP_STAGES[n].id):null,
                      nextLkn:n<13?document.querySelector('#kgrid .kcard[data-breed="'+CAMP_STAGES[n].id+'"] .lkn').textContent:null};
            }""", n)
            if res['locked'] or res['need'] != n - 1 or res['lkn'] != '' or (n < 13 and (not res['nextLocked'] or res['nextLkn'] != ('%d단계 클리어' % n))):
                bad.append((n, res))
        R.chk('%d~13단계: 직전 단계를 이기면 열리고, 다음 단계 안내는 정확히 그 단계 번호' % 2, not bad, bad[:3])
        # 13단계 다 이긴 뒤
        pg.evaluate("() => { campMarkClear(13); refreshSetup(); }"); pg.wait_for_timeout(150)
        R.chk('13단계까지 클리어: dust 해금 · AI 상대 잠금 0', pg.evaluate("() => CAMP_STAGES.every(s => !oppLocked(s.id))"), '')

        # ── 2인·친구 대전에서는 전부 열림(회귀) ──────────────────────────────
        pg.evaluate("() => { localStorage.removeItem('catchess_campaign_v1'); mode='2p'; refreshSetup(); }"); pg.wait_for_timeout(200)
        R.chk('2인 대전: 13품종+클래식 전부 잠금 없음', pg.evaluate("() => BREEDS.every(b => !oppLocked(b.id)) && !oppLockedNow()"), '')

        R.chk('R39-05 페이지 오류 0', not errs, errs[:2])
        ctx.close(); br.close()
    ok, tot = R.dump()
    sys.exit(0 if ok == tot else 1)


if __name__ == '__main__':
    main()
