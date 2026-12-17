import json, time, urllib.request, pathlib
from playwright.sync_api import sync_playwright
BASE = 'https://toheartgirl.github.io/happystudy/cat-chess/'
SHOTS = pathlib.Path('/workspace/work/cat-chess-v38/shots')
RES=[]
def chk(n,c,e=''):
    RES.append((n,bool(c),str(e))); print(('PASS ' if c else 'FAIL ')+n+('  '+str(e)[:160] if e!='' else ''))

def get(url):
    req = urllib.request.Request(url, headers={'Cache-Control':'no-cache'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8','replace')

# 배포 반영 대기 (최대 4분)
html=''
for i in range(24):
    try:
        html = get(BASE + 'index.html?cb=%d' % int(time.time()))
        if '13단계 왕국 도장깨기' in html: break
    except Exception as e:
        print('wait', e)
    time.sleep(10)
chk('L1 라이브 index.html v38', '13단계 왕국 도장깨기' in html)
chk('L2 라이브 공개본 🧪 0', '🧪' not in html, html.count('🧪'))
chk('L3 라이브 폰 CSS', 'v38:PAWN-CSS' in html)
sw = get(BASE + 'sw.js?cb=%d' % int(time.time()))
chk('L4 라이브 서비스워커 v38', 'cat-chess-v38' in sw)

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={'width':390,'height':844}, device_scale_factor=2)
    errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '?cb=%d' % int(time.time()), wait_until='load'); pg.wait_for_timeout(1200)
    pg.click('#langBtnTitle'); pg.wait_for_timeout(300)
    pg.click('#titlePlay'); pg.wait_for_timeout(400)
    h = pg.eval_on_selector('#homeAcademy', "e=>{const r=e.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),getComputedStyle(e).flexDirection];}")
    chk('L5 라이브 홈 교실 타일', h[0] > 300 and h[1] < 90 and h[2]=='row', h)
    chk('L6 라이브 13단계 타일', pg.is_visible('#homeCamp'))
    pg.screenshot(path=str(SHOTS/'live-01-home.png'))
    pg.click('#homeCamp'); pg.wait_for_timeout(400)
    chk('L7 라이브 캠페인 13장', pg.eval_on_selector_all('.ccard','e=>e.length')==13)
    chk('L8 라이브 1단계만 열림', pg.eval_on_selector_all('.ccard.lock','e=>e.length')==12)
    pg.screenshot(path=str(SHOTS/'live-02-campaign.png'))
    pg.click('.ccard[data-stage="1"]'); pg.wait_for_timeout(900)
    chk('L9 라이브 1단계 시작', pg.evaluate("()=>diff")=='s1' and pg.evaluate("()=>campaign")==1)
    pg.go_back(); pg.wait_for_timeout(400)
    chk('L10 라이브 뒤로가기 → 홈', pg.evaluate("()=>screen")=='home', pg.evaluate("()=>screen"))
    pg.click('#homeAcademy'); pg.wait_for_timeout(600)
    va = pg.evaluate("() => window.__ccAcad.verifyAll()")
    chk('L11 라이브 배움 교실 72/72', va['ok'] and va['counts']['total']==72)
    chk('L12 라이브 허브 탭', pg.eval_on_selector_all('.acadtab','e=>e.length')==2)
    # 폰 실제 렌더 확인
    pg.go_back(); pg.wait_for_timeout(300)
    pg.evaluate("""() => { playerBreed='persian'; opponent='calico'; mode='ai'; diff='easy'; timerPick='none';
                           myColor='w'; flip=false; startGame(); }"""); pg.wait_for_timeout(700)
    box = pg.evaluate("""() => { const cells=[...document.querySelectorAll('#board .sq')];
        const sq=cells[6*8+3]; const pc=sq.querySelector('.pc');
        const a=sq.getBoundingClientRect(), b=pc.getBoundingClientRect();
        return [Math.round(b.left-a.left), Math.round(a.right-b.right), Math.round(b.top-a.top), Math.round(a.bottom-b.bottom)]; }""")
    chk('L13 라이브 폰 정중앙', len(set(box)) <= 2, box)
    pg.screenshot(path=str(SHOTS/'live-03-persian-board.png'))
    chk('L14 라이브 오류 0', not errs, errs[:2])
    br.close()
print('\n==== %d/%d ====' % (sum(1 for r in RES if r[1]), len(RES)))
json.dump(RES, open('/workspace/work/cat-chess-v38/qa/results-live.json','w'), ensure_ascii=False, indent=1)
