import json, time, urllib.request, pathlib
from playwright.sync_api import sync_playwright
BASE = 'https://toheartgirl.github.io/happystudy/cat-chess/'
SHOTS = pathlib.Path('/workspace/work/cat-chess-v39/shots')
RES = []


def chk(n, c, e=''):
    RES.append((n, bool(c), str(e)))
    print(('PASS ' if c else 'FAIL ') + n + ('  ' + str(e)[:160] if e != '' else ''))


def get(url):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')


# 배포 반영 대기 (최대 5분)
html = ''
for i in range(30):
    try:
        html = get(BASE + 'index.html?cb=%d' % int(time.time()))
        if '킹냥이 스승님' in html:
            break
    except Exception as e:
        print('wait', e)
    time.sleep(10)
chk('L1 라이브 index.html v39(스승님)', '킹냥이 스승님' in html and 'catchess_coach_v1' in html)
chk('L2 라이브 공개본 🧪 0', '🧪' not in html, html.count('🧪'))
chk('L3 라이브 v38 폰 CSS 보존', 'v38:PAWN-CSS' in html)
chk('L4 라이브 AI 상대 잠금 코드', 'oppLocked' in html and '단계 클리어' in html)
sw = get(BASE + 'sw.js?cb=%d' % int(time.time()))
chk('L5 라이브 서비스워커 v39', 'cat-chess-v39' in sw, sw.split('\n')[3])

with sync_playwright() as pw:
    br = pw.chromium.launch(args=['--no-zygote', '--disable-gpu', '--renderer-process-limit=1'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.set_default_timeout(15000)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='load'); pg.wait_for_timeout(1500)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(400)
    pg.click('#titlePlay'); pg.wait_for_timeout(500)
    h = pg.eval_on_selector('#homeCoach', "e=>{const r=e.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),getComputedStyle(e).flexDirection];}")
    chk('L6 라이브 홈 스승님 타일', h[0] > 300 and h[1] < 90 and h[2] == 'row', h)
    chk('L7 라이브 0판 안내', '한 판' in pg.inner_text('#homeCoachSub'), pg.inner_text('#homeCoachSub'))
    pg.screenshot(path=str(SHOTS / 'live-01-home.png'), full_page=True)
    pg.click('#homeCoach'); pg.wait_for_timeout(500)
    chk('L8 라이브 리포트 열림', pg.is_visible('#coachOvl'))
    pg.screenshot(path=str(SHOTS / 'live-02-coach-report.png'), full_page=True)
    pg.click('#coachClose'); pg.wait_for_timeout(300)

    # AI 상대 잠금 (라이브)
    pg.evaluate("() => { localStorage.removeItem('catchess_campaign_v1'); }")
    pg.evaluate("() => openSetupFor('ai')"); pg.wait_for_timeout(500)
    lk = pg.evaluate("""() => ({mode: mode, lock: document.querySelectorAll('#kgrid .kcard.lock').length,
      meLock: document.querySelectorAll('#megrid .kcard.lock').length, opp: opponent})""")
    chk('L9 라이브 AI 상대 잠금 14종·기본 삼색이', lk['lock'] == 14 and lk['meLock'] == 0 and lk['opp'] == 'calico', lk)
    pg.screenshot(path=str(SHOTS / 'live-03-ai-opp-lock.png'), full_page=True)
    pg.evaluate("() => document.querySelector('#kgrid .kcard[data-breed=\"tuxedo\"]').click()"); pg.wait_for_timeout(350)
    chk('L10 라이브 미해금 상대 차단', pg.evaluate("() => opponent") == 'calico', pg.evaluate("() => opponent"))
    pg.evaluate("() => { var b=document.querySelector('.segbtn[data-mode=\"2p\"]'); if(b) b.click(); }"); pg.wait_for_timeout(450)
    chk('L11 라이브 2인 대전은 전부 열림', pg.evaluate("() => document.querySelectorAll('#kgrid .kcard.lock').length") == 0)

    # 실제 대국 → 스승님 카드
    pg.evaluate("() => showScreen('home')"); pg.wait_for_timeout(300)
    pg.evaluate("() => { window.scheduleAI=function(){}; quickStart('ai'); }"); pg.wait_for_timeout(500)
    pg.evaluate("""() => {
      const S=(n)=>(8-parseInt(n[1],10))*8+(n.charCodeAt(0)-97);
      for (const m of ['e2e4','e7e5','d1h5','b8c6','h5f3','d7d6','f3f7','e8f7']) {
        const lm = legalMoves(st).filter(x=>x.from===S(m.slice(0,2))&&x.to===S(m.slice(2,4)));
        if (lm.length) commitMove(lm[0]);
      }
      endGame('resign', true);
    }""")
    pg.wait_for_timeout(1300)
    txt = pg.inner_text('#endCoach')
    chk('L12 라이브 결과창 스승님 분석', pg.is_visible('#endCoach') and '4수째' in txt and '퀸' in txt, txt.replace('\n', ' / ')[:140])
    pg.screenshot(path=str(SHOTS / 'live-04-coach-result.png'), full_page=True)
    chk('L13 라이브 오류 0', not errs, errs[:2])
    ctx.close()
    br.close()
print('\n==== %d/%d ====' % (sum(1 for r in RES if r[1]), len(RES)))
json.dump(RES, open('/workspace/work/cat-chess-v39/qa/results-live.json', 'w'), ensure_ascii=False, indent=1)
