# -*- coding: utf-8 -*-
"""하루 블록 v6(v2.4) — 라이브 배포 검증 (11파일 해시 일치 + 실제 라이브 화면 스모크:
상시 ↩️ 되돌리기(토스트 사라진 뒤 복구) · 줄임 토스트 [뒤 전체 당기기] · ⋯ 정리 [빈틈 없이 위로 당기기] · v3 회귀 · SW haru-block-v6)."""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, urllib.parse, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v6')
from common import HERE, SHOTS, launch, new_page, goto_retry, ENV, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
BAR_PX, BAR_MINH = 1.5, 92

def sha(b): return hashlib.sha256(b).hexdigest()
def fetch(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url + ('?t=%d' % int(time.time() * 1000) if '?' not in url else ''), headers={'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, r.read()
        except Exception as e:
            last = e; time.sleep(2)
    return 0, b''

files = ['index.html', 'phrases.js', 'app.js', 'sw.js', 'manifest.webmanifest', 'vendor/peerjs.min.js',
         'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-180.png', 'fonts/pretendard-var.woff', 'fonts/jua.woff']
hashes = {}
for f in files:
    st, body = fetch(LIVE + f)
    lh = sha((LOCAL / f).read_bytes()); rh = sha(body)
    hashes[f] = {'status': st, 'local': lh[:16], 'live': rh[:16], 'match': (st == 200 and lh == rh)}
    R.ok('L.해시 ' + f, st == 200 and lh == rh, (st, lh[:12], rh[:12]))
st, body = fetch(HUB + 'index.html'); hub_ok = st == 200 and b'haru-block/' in body and b'Haru Block' in body
R.ok('L.허브 index.html 에 하루 블록 카드', hub_ok, st)

def toast_txt(pg):
    return pg.inner_text('#toastMsg') if pg.is_visible('#toast.show') else ''

def sched(pg): return pg.evaluate('HB.getSched()')
def norm(sc): return [(b['id'], b['start'], b['dur'], b['title'], b['tag']) for b in sc]
def find_blk(sc, title):
    for b in sc:
        if b['title'] == title: return b
    for b in sc:
        if title in b['title']: return b
    raise KeyError(title)
def find_exact(sc, title):
    for b in sc:
        if b['title'] == title: return b
    raise KeyError(title)
def errs_clean(errs): return [e for e in errs if 'AudioContext' not in e]

def compute_range(sc):
    mn = min(b['start'] for b in sc); mx = max(b['start'] for b in sc)
    if mn < 360: return (0, 1440)
    if mx > 1320: return (360, 1440)
    return (360, 1320)

def compute_layout(sc, rng):
    t = rng[0]; y = 0.0; pieces = []
    for b in sc:
        be = min(b['start'] + b['dur'], rng[1])
        if be <= t: continue
        s2 = max(b['start'], t)
        if s2 > t:
            gh = (s2 - t) * BAR_PX; pieces.append((t, s2, y, y + gh)); y += gh
        dm = be - s2; h = max(dm * BAR_PX, BAR_MINH)
        pieces.append((s2, be, y, y + h)); y += h; t = be
    if t < rng[1]:
        gh = (rng[1] - t) * BAR_PX; pieces.append((t, rng[1], y, y + gh)); y += gh
    return pieces, y

def time_at_y(pieces, total, y):
    last = pieces[-1]
    if y <= 0: return pieces[0][0] + y / BAR_PX
    if y >= total: return last[1] + (y - total) / BAR_PX
    for i, p in enumerate(pieces):
        if y <= p[3] or i == len(pieces) - 1:
            span = p[3] - p[2]; f = 1 if span <= 0 else max(0, min(1, (y - p[2]) / span))
            return p[0] + (p[1] - p[0]) * f
    return last[1]

def geom(pg, title, cls):
    pg.evaluate("""(t) => { const all=[...document.querySelectorAll('.tl-block')]; const b = all.find(e => e.querySelector('.tl-title').textContent.trim() === t) || all.find(e => e.querySelector('.tl-title').textContent.includes(t)); if (b) b.scrollIntoView({block:'center'}); }""", title)
    pg.wait_for_timeout(220)
    return pg.evaluate("""([t, cls]) => {
      const all=[...document.querySelectorAll('.tl-block')];
      const b=all.find(e => e.querySelector('.tl-title').textContent.trim() === t) || all.find(e => e.querySelector('.tl-title').textContent.includes(t));
      const h=b.querySelector(cls); const hr=h.getBoundingClientRect();
      const tl=document.querySelector('#tl').getBoundingClientRect();
      return { x: hr.x + hr.width/2, y: hr.y + hr.height/2, tlTop: tl.top };
    }""", [title, cls])

def plan_drag(pg, title, cls, dy):
    sc = sched(pg); rng = compute_range(sc); pieces, total = compute_layout(sc, rng)
    for _ in range(5):
        g = geom(pg, title, cls)
        yrel = g['y'] - g['tlTop']
        t0 = time_at_y(pieces, total, yrel)
        d = dy
        fy = g['y'] + d
        if fy < 190:
            pg.evaluate('(d) => window.scrollBy(0, d)', -(190 - fy)); pg.wait_for_timeout(160); continue
        if fy > 690:
            pg.evaluate('(d) => window.scrollBy(0, d)', fy - 690); pg.wait_for_timeout(160); continue
        return g, d
    return g, d

def drag_len(pg, title, dy, shot2=None):
    g, d = plan_drag(pg, title, '.len-handle', dy)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down()
    pg.mouse.move(x, y + d * 0.5, steps=5); pg.wait_for_timeout(200)
    pg.mouse.move(x, y + d, steps=5); pg.wait_for_timeout(220)
    g_end = pg.inner_text('#dragGhost') if pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')") else ''
    if shot2: pg.screenshot(path=str(SHOTS / shot2))
    pg.mouse.up(); pg.wait_for_timeout(450)
    return g_end

def undo_btn(pg):
    return pg.evaluate("""() => { const b=document.querySelector('#undoBtn'); if (!b) return null; const r=b.getBoundingClientRect();
      const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
      return { disabled: b.disabled, count: HB.undoCount(), inView: r.top>=0 && r.bottom<=innerHeight, hit: el ? (el===b||b.contains(el)) : false, h: Math.round(r.height), txt: b.textContent.replace(/\\s+/g,' ').trim() }; }""")

def btn2(pg):
    return pg.evaluate("""() => { const b=document.querySelector('#toastAct2'); if (!b) return null; const r=b.getBoundingClientRect();
      return { hidden: b.hidden, txt: b.textContent.trim(), visible: !b.hidden && r.width>0 && r.height>0 && r.right<=innerWidth && r.left>=0 }; }""")

def cdp_swipe(ctx, pg, x, y0, y1, steps=10):
    cdp = ctx.new_cdp_session(pg)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': float(x), 'y': float(y0), 'id': 1}]})
    for i in range(1, steps + 1):
        y = y0 + (y1 - y0) * i / steps
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': float(x), 'y': float(y), 'id': 1}]})
        pg.wait_for_timeout(16)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    pg.wait_for_timeout(420)
    try: cdp.detach()
    except Exception: pass

with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, dsf=2)
    pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, 9, 30, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=15000); pg.wait_for_timeout(500)
    base = sched(pg)
    R.ok('L.01 라이브 페이지 로드 · 제목 · HB.version 2.4 · 21블록', pg.title() == '하루 블록 (Haru Block)' and pg.evaluate('HB.version') == '2.4' and len(base) == 21 and pg.eval_on_selector_all('#schedBody .block-card', 'els => els.length') == 21, (pg.title(), pg.evaluate('HB.version'), len(base)))
    R.ok('L.02 수학 5시간 10분 · 지금 할 일 히어로 (09:30 수학 개념·원리 탐구)', pg.inner_text('#mathTotal').strip() == '5시간 10분' and '수학 개념·원리 탐구' in pg.inner_text('#heroCard'), pg.inner_text('#mathTotal'))
    dm = pg.inner_text('#dayMix') if pg.query_selector('#dayMix') else ''
    R.ok('L.02b v6 요약: 완료 배지 0 / 5 · 오늘 일과 비율 13시간 30분 · 공부 62% / 휴식·생활 38% · 미니 바', pg.inner_text('#mathCountPill').strip() == '0 / 5 블록 완료' and '깨어 있는 시간 13시간 30분' in dm and '62%' in dm and '38%' in dm and pg.eval_on_selector_all('#dayMixBar i', 'e=>e.length') == 2 and pg.eval_on_selector_all('#mathBar .math-seg', 'e=>e.length') == 5, dm.replace('\n',' | '))
    ub0 = undo_btn(pg)
    R.ok('L.03 상시 ↩️ 되돌리기 버튼(카드 목록 상단) · 처음엔 비활성 · 뷰포트 안 · 높이 44px', ub0 is not None and ub0['disabled'] is True and ub0['count'] == 0 and ub0['inView'] and ub0['h'] >= 44, ub0)
    pg.screenshot(path=str(SHOTS / 'live-01-schedule.png'))
    # 시간표 막대 보기 · 손잡이 3종 (v2 회귀) + 상시 버튼 유지
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(650)
    R.ok('L.04 막대 힌트 ▲ 시작 · ⠿ 이동 · ⇕ 길이 · 손잡이 3종 21개씩 · 상시 ↩️ 버튼 유지', pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이' and pg.eval_on_selector_all('.tl-top-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e=>e.length') == 21 and undo_btn(pg)['inView'], pg.inner_text('.bar-hint'))
    pg.screenshot(path=str(SHOTS / 'live-02-bar.png'))
    nb = pg.evaluate("""() => { const b=document.querySelector('.tl-block.now'); if(!b) return null; const tag=b.querySelector('.tl-now-tag'); const nl=document.querySelector('#nowLine'); const sp=nl?nl.querySelector('span'):null; const sr=sp?sp.getBoundingClientRect():null, br=b.getBoundingClientRect(); return {n:document.querySelectorAll('.tl-block.now').length, title:b.querySelector('.tl-title').textContent.trim(), prog:b.style.getPropertyValue('--prog').trim(), tag:tag?tag.textContent.trim():'', short:document.querySelectorAll('.tl-block.short').length, nowTxt:sp?sp.textContent.trim():'', labelRight:sr?Math.round(sr.right):0, blockLeft:Math.round(br.left), lineY: nl?Math.round(nl.getBoundingClientRect().top):0, blockTop:Math.round(br.top), blockBottom:Math.round(br.bottom), bg:getComputedStyle(b).backgroundImage}; }""")
    R.ok('L.04b v6 막대: 진행 중 블록 .now 1개(수학 개념·원리 탐구) · 지금 36% 배지 · NOW 기준선 09:30 왼쪽 축 · 짧은 블록 compact 18개', nb and nb['n'] == 1 and nb['title'] == '수학 개념·원리 탐구' and nb['prog'] == '36%' and nb['tag'] == '지금 36%' and nb['short'] == 18 and 'linear-gradient' in nb['bg'] and nb['nowTxt'] == '09:30' and nb['labelRight'] <= nb['blockLeft'] + 1 and nb['blockTop'] <= nb['lineY'] <= nb['blockBottom'], nb)
    # v6: 오른쪽 스크롤 전용 여백(48px) · ⠿ 그립이 footer 안쪽 50px 버튼
    lg = pg.evaluate("""() => { const vw=innerWidth; const tl=document.querySelector('#tl').getBoundingClientRect(); const bs=[...document.querySelectorAll('.tl-block')];
      const gs=bs.map(b=>{ const r=b.getBoundingClientRect(); const m=b.querySelector('.tl-move-handle').getBoundingClientRect(); const i=b.querySelector('.tl-info').getBoundingClientRect(); return {gutter: Math.round(vw-r.right), inset: Math.round(r.right-m.right), gw: Math.round(m.width), gh: Math.round(m.height), below: m.top >= i.bottom-1, inBlock: m.right <= r.right && m.left >= r.left}; });
      return {tlRight: Math.round(tl.right), vw: vw, n: bs.length, minG: Math.min(...gs.map(x=>x.gutter)), maxG: Math.max(...gs.map(x=>x.gutter)), bad: gs.filter(x=>x.gutter < 44 || x.inset < 3 || x.gw !== 50 || !x.below || !x.inBlock).length}; }""")
    R.ok('L.04c v6 오른쪽 스크롤 여백: 화면 오른쪽 48px 빈 여백(21블록 모두) · ⠿ 그립 50px·오른쪽 4px 인셋·info 아래 footer 안', lg['n'] == 21 and lg['vw'] - lg['tlRight'] == 48 and lg['minG'] == 48 and lg['maxG'] == 48 and lg['bad'] == 0, lg)
    pg.evaluate("""() => { window.__hits=[]; document.addEventListener('pointerdown', function(e){ var h=e.target.closest && e.target.closest('.tl-top-handle,.tl-move-handle,.len-handle'); var b=e.target.closest && e.target.closest('.tl-block'); window.__hits.push({handle: h?h.className:null, inBlock: !!b}); }, true); }""")
    gy = pg.evaluate("""() => { const b=document.querySelector('.tl-block.now'); const r=b.getBoundingClientRect(); return Math.max(160, Math.min(innerHeight-160, r.top + r.height/2)); }""")
    sy0 = pg.evaluate('window.scrollY'); sc0j = pg.evaluate('JSON.stringify(HB.getSched())')
    cdp_swipe(ctx, pg, 390 - 16, gy, gy - 150)
    gs1 = pg.evaluate("""() => ({y: window.scrollY, sched: JSON.stringify(HB.getSched()), undo: HB.undoCount(), moving: document.querySelectorAll('.tl-block.moving,.tl-block.resizing').length, hits: window.__hits}) """)
    R.ok('L.04d 라이브 [터치] 오른쪽 여백(x=374) 세로 스크롤: scrollY +%d(≥80) · 시간 변경 0 · 블록 이동 0 · 손잡이 판정 0' % (gs1['y'] - sy0), gs1['y'] - sy0 >= 80 and gs1['sched'] == sc0j and gs1['undo'] == 0 and gs1['moving'] == 0 and len(gs1['hits']) >= 1 and all((not h['handle']) and (not h['inBlock']) for h in gs1['hits']), (gs1['y'] - sy0, gs1['sched'] == sc0j, gs1['hits'][:3]))
    pg.screenshot(path=str(SHOTS / 'live-02b-bar-gutter.png'))

    # ① 실수로 늘림 → 토스트 사라진 뒤 상시 ↩️ 버튼 → 전체 원상복구
    g_end = drag_len(pg, '연산 워밍업', 90)
    sc1 = sched(pg)
    R.ok('L.05 ⇕ +60분 늘림 → 연산 100분 · 뒤 전체 +60분(개념 10:05·취침 22:00) · “뒤 일정 +60분” · 토스트 [되돌리기]만', find_blk(sc1, '연산 워밍업')['dur'] == 100 and find_blk(sc1, '수학 개념')['start'] == 605 and find_exact(sc1, '취침')['start'] == 1320 and '뒤 일정 +60분' in g_end and toast_txt(pg) == '길이를 바꿨어요 · 연산 워밍업 1시간 40분' and btn2(pg)['hidden'] is True and undo_btn(pg)['disabled'] is False and undo_btn(pg)['count'] == 1, (find_blk(sc1, '연산 워밍업')['dur'], find_blk(sc1, '수학 개념')['start'], g_end, toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'live-03-undo-btn-enabled.png'))
    pg.wait_for_timeout(7400)
    R.ok('L.06 7초 넘게 기다려 토스트 사라짐 · 상시 ↩️ 버튼은 그대로 보이고 활성', (not pg.is_visible('#toast.show')) and undo_btn(pg)['disabled'] is False and undo_btn(pg)['inView'], (pg.is_visible('#toast.show'), undo_btn(pg)))
    pg.click('#undoBtn'); pg.wait_for_timeout(500)
    R.ok('L.07 토스트 사라진 뒤 상시 ↩️ 클릭 → 전체 시간표 100% 원상복구(개념 09:05 70분·취침 21:00) · 버튼 비활성', norm(sched(pg)) == norm(base) and undo_btn(pg)['disabled'] is True, [b['start'] for b in sched(pg)[:5]])
    pg.screenshot(path=str(SHOTS / 'live-04-undo-restored.png'))

    # ② 늘렸다 원래 길이로 줄임 → 기본 흡수 → [뒤 전체 당기기] → 원상복구
    drag_len(pg, '연산 워밍업', 90)   # +60 늘림
    g_shr = drag_len(pg, '연산 워밍업', -90)  # -60 원래대로
    sc2 = sched(pg)
    R.ok('L.08 원래 길이로 줄임 → 기본 흡수: 연산 40분 · 개념 09:05–11:15 130분(끝 고정) · 물 이하 +60 그대로 · “뒤 일정 흡수 +60분”', find_blk(sc2, '연산 워밍업')['dur'] == 40 and find_blk(sc2, '수학 개념')['start'] == 545 and find_blk(sc2, '수학 개념')['dur'] == 130 and find_blk(sc2, '물·스트레칭')['start'] == 675 and '뒤 일정 흡수 +60분' in g_shr, (find_blk(sc2, '연산 워밍업')['dur'], find_blk(sc2, '수학 개념'), g_shr))
    b2 = btn2(pg)
    R.ok('L.09 줄임 토스트 “길이를 바꿨어요 · 연산 워밍업 40분” + [되돌리기] + [뒤 전체 당기기] 두 버튼', toast_txt(pg) == '길이를 바꿨어요 · 연산 워밍업 40분' and pg.inner_text('#toastAct') == '되돌리기' and b2['hidden'] is False and b2['txt'] == '뒤 전체 당기기' and b2['visible'], (toast_txt(pg), b2))
    pg.screenshot(path=str(SHOTS / 'live-05-shrink-toast-pull.png'))
    pg.click('#toastAct2'); pg.wait_for_timeout(500)
    R.ok('L.10 [뒤 전체 당기기] → 개념 70분 복귀 · 물 이하 60분 앞당김 · 늘리기 전 원래 시간표와 100% 일치 · “뒤 일정을 60분 당겼어요”', norm(sched(pg)) == norm(base) and find_blk(sched(pg), '수학 개념')['dur'] == 70 and toast_txt(pg) == '뒤 일정을 60분 당겼어요 · 바로 뒤 블록도 원래 길이로', (find_blk(sched(pg), '수학 개념'), toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'live-06-pull-restored.png'))
    # 상시 ↩️ 다단계: 당김 → 흡수 → 늘림 → 원래
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    R.ok('L.11 상시 ↩️ 1회 → 흡수 상태(개념 130분·취침 22:00)', find_blk(sched(pg), '수학 개념')['dur'] == 130 and find_exact(sched(pg), '취침')['start'] == 1320, pg.evaluate('HB.undoCount()'))
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    R.ok('L.12 상시 ↩️ 3회 연속 → 늘림·줄임·당김 모두 되돌려 원래 시간표 100% 복원 · count 0', norm(sched(pg)) == norm(base) and pg.evaluate('HB.undoCount()') == 0, pg.evaluate('HB.undoCount()'))

    # ③ ⋯ 정리 → 빈틈 없이 위로 당기기 + 되돌리기 (빈틈은 편집 시트로 만들기)
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('물·스트레칭')); b.querySelector('.tl-info').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(200)
    pg.fill('#editStart', '10:45'); pg.dispatch_event('#editStart', 'input'); pg.wait_for_timeout(80)
    pg.click('#editSave'); pg.wait_for_timeout(500)
    scG = sched(pg)
    R.ok('L.13 편집 시트로 물·스트레칭 10:45 → 개념 끝 10:15 뒤 빈틈 30분 · 수학 유형 11:00', find_blk(scG, '물·스트레칭')['start'] == 645 and find_blk(scG, '수학 유형')['start'] == 660, (find_blk(scG, '물·스트레칭')['start'], find_blk(scG, '수학 유형')['start']))
    pg.click('#menuBtn'); pg.wait_for_selector('#menuTighten'); pg.wait_for_timeout(200)
    mtxt = pg.inner_text('#modalRoot .sheet')
    R.ok('L.14 ⋯ 정리 시트에 “빈틈 없이 위로 당기기” 버튼 · 빈틈 30분·첫 블록 07:30 표시', '빈틈 없이 위로 당기기' in mtxt and '빈틈 30분' in mtxt and '07:30' in mtxt and pg.is_visible('#menuTighten'), mtxt[:140])
    pg.screenshot(path=str(SHOTS / 'live-07-menu-tighten.png'))
    pg.click('#menuTighten'); pg.wait_for_timeout(550)
    R.ok('L.15 빈틈 없이 위로 당기기 → 빈틈 0 · 원래 시간표 100% 복원(물 10:15·취침 21:00) · “빈틈 없이 위로 당겼어요 · 30분 메움” [되돌리기]', norm(sched(pg)) == norm(base) and toast_txt(pg) == '빈틈 없이 위로 당겼어요 · 30분 메움' and pg.inner_text('#toastAct') == '되돌리기' and (not pg.is_visible('#modalRoot .sheet')), (toast_txt(pg), [b['start'] for b in sched(pg)[:6]]))
    pg.screenshot(path=str(SHOTS / 'live-08-tighten-done.png'))
    pg.click('#toastAct'); pg.wait_for_timeout(400)
    R.ok('L.16 되돌리기 → 빈틈 상태(물 10:45) 복원', norm(sched(pg)) == norm(scG), find_blk(sched(pg), '물·스트레칭')['start'])
    pg.click('#undoBtn'); pg.wait_for_timeout(400)
    R.ok('L.17 상시 ↩️ → 빈틈 만들기 전 원래 시간표 복원', norm(sched(pg)) == norm(base), [b['start'] for b in sched(pg)[:6]])

    # 추천 일과 덮어쓰기 Undo (상시 버튼, 토스트 사라진 뒤)
    pg.click('#presetBtn'); pg.wait_for_selector('.preset-card'); pg.wait_for_timeout(150)
    R.ok('L.18 추천 일과 시트 안내 “일정 화면 위의 ‘↩️ 되돌리기’ 버튼으로 언제든 되돌릴 수 있어요”', '↩️ 되돌리기' in pg.inner_text('.privacy-note'), pg.inner_text('.privacy-note'))
    pg.click('.preset-card[data-preset="standard"]'); pg.wait_for_timeout(500)
    R.ok('L.19 표준 집중 불러오기 → 일과 변경 · 토스트 “표준 집중 일과를 불러왔어요” + [되돌리기]', norm(sched(pg)) != norm(base) and '표준 집중 일과를 불러왔어요' in toast_txt(pg) and undo_btn(pg)['disabled'] is False, (len(sched(pg)), toast_txt(pg)))
    pg.wait_for_timeout(7300)
    pg.click('#undoBtn'); pg.wait_for_timeout(500)
    R.ok('L.20 토스트 사라진 뒤 상시 ↩️ → 추천 덮어쓰기 전 21블록 100% 복원', norm(sched(pg)) == norm(base) and undo_btn(pg)['disabled'] is True, len(sched(pg)))

    # v3 회귀: 편집 시트 sticky 액션 바 · 복사본 추가 시트 · 복사 ripple → 삭제 뒤 일정 40분 복귀
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('연산 워밍업')); b.querySelector('.tl-info').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(200)
    sticky = pg.evaluate("""() => {
      const sheet=document.querySelector('#modalRoot .sheet');
      const bar=sheet.querySelector('.sheet-actions'); const cs=getComputedStyle(bar);
      const btns=[...bar.querySelectorAll('.btn')].map(b=>{ const r=b.getBoundingClientRect(); const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
        return { txt:b.textContent.trim(), inView: r.top>=0 && r.bottom<=innerHeight, hit: el ? (el.closest('.btn')===b) : false }; });
      return { pos: cs.position, bottom: cs.bottom, scrollTop: sheet.scrollTop, scrollable: sheet.scrollHeight>sheet.clientHeight, btns };
    }""")
    R.ok('L.21 편집 시트 하단 액션 바(취소|복사|삭제|저장) sticky · 스크롤 0에서 4버튼 뷰포트 안·히트 정상', sticky['pos'] == 'sticky' and sticky['bottom'] == '0px' and sticky['scrollTop'] == 0 and sticky['scrollable'] and [b['txt'] for b in sticky['btns']] == ['취소', '복사', '삭제', '저장'] and all(b['inView'] and b['hit'] for b in sticky['btns']), sticky)
    pg.screenshot(path=str(SHOTS / 'live-09-edit-sticky.png'))
    et = pg.evaluate("""() => { const q=s=>document.querySelector(s); const ts=[...document.querySelectorAll('#modalRoot .dur-stepper button, #modalRoot .dur-chips button, #modalRoot .tag-pick, #modalRoot .link-pick, #modalRoot .sheet-actions .btn')].map(e=>Math.round(e.getBoundingClientRect().height)); const en=q('#editEnd'); return {minH:Math.min.apply(null,ts), n:ts.length, end:en?en.textContent.replace(/\\s+/g,' ').trim():''}; }""")
    R.ok('L.21b v6 편집 시트: 모든 터치 영역 44px 이상 · 요약 스트립 “08:25 – 09:05 · 40분 블록”', et['n'] >= 30 and et['minH'] >= 44 and et['end'].startswith('08:25 – 09:05') and '40분 블록' in et['end'], et)
    pg.click('#editCopy'); pg.wait_for_timeout(450)
    copyi = pg.evaluate("""() => { const q=s=>document.querySelector(s); const n=q('#copyNote'); const r=n?n.getBoundingClientRect():null;
      return { title:q('.sheet-title').textContent.trim(), note:n?n.textContent.trim():null, noteInView: r?(r.top>=0&&r.bottom<=innerHeight):false,
        ripple:q('#editRipple').checked, start:q('#editStart').value, titleVal:q('#editTitle').value, dur:q('#editDurTxt').textContent.trim(),
        btns:[...document.querySelectorAll('#modalRoot .sheet-actions .btn')].map(e=>e.textContent.trim()), n:HB.getSched().length }; }""")
    R.ok('L.22 복사 → 복사본 추가 시트(안내 1줄·내용 그대로·시작 09:05·ripple 꺼짐·취소|저장) · 일정은 아직 21블록', copyi['title'] == '복사본 추가' and copyi['note'] == '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' and copyi['noteInView'] and copyi['ripple'] is False and copyi['start'] == '09:05' and copyi['titleVal'] == '연산 워밍업' and copyi['dur'] == '40분' and copyi['btns'] == ['취소', '저장'] and copyi['n'] == 21, copyi)
    pg.screenshot(path=str(SHOTS / 'live-10-copy-sheet.png'))
    pg.check('#editRipple'); pg.wait_for_timeout(80); pg.click('#editSave'); pg.wait_for_timeout(550)
    scC = sched(pg); cp = scC[3] if len(scC) > 3 else {}
    R.ok('L.23 ripple 체크 복사 저장 → 09:05 복사본 · 개념 09:45 · 취침 21:40 · “블록을 복사했어요” [되돌리기]만', len(scC) == 22 and cp.get('start') == 545 and cp.get('dur') == 40 and cp.get('title') == '연산 워밍업' and scC[4]['start'] == 585 and scC[-1]['start'] == 1300 and '블록을 복사했어요' in toast_txt(pg) and btn2(pg)['hidden'] is True, (len(scC), cp, toast_txt(pg)))
    pg.evaluate("""(id) => { const b=document.querySelector('.tl-block[data-id="' + id + '"]'); b.querySelector('.tl-info').click(); }""", cp.get('id'))
    pg.wait_for_selector('#editDelete'); pg.wait_for_timeout(200)
    pg.click('#editDelete'); pg.wait_for_timeout(550)
    scD = sched(pg)
    R.ok('L.24 복사본 삭제 → 21블록 · 밀렸던 뒤 일정 40분 위로 복귀(원상복구) · “블록을 지우고 뒤 일정을 40분 당겼어요” [되돌리기]', len(scD) == 21 and norm(scD) == norm(base) and toast_txt(pg) == '블록을 지우고 뒤 일정을 40분 당겼어요' and pg.inner_text('#toastAct') == '되돌리기', (len(scD), toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'live-11-delete-pulled.png'))
    pg.click('#toastAct'); pg.wait_for_timeout(450)
    R.ok('L.25 삭제 되돌리기 → 22블록 복원(개념 09:45)', len(sched(pg)) == 22 and sched(pg)[4]['start'] == 585, len(sched(pg)))
    pg.click('#undoBtn'); pg.wait_for_timeout(400)
    R.ok('L.26 상시 ↩️ → 복사 전 21블록 원상복구', norm(sched(pg)) == norm(base), len(sched(pg)))

    # 뒤로가기: 막대 보기 → 카드 목록 / 타이머 → 일정 / 루트 안내
    pg.evaluate('history.back()'); pg.wait_for_timeout(550)
    R.ok('L.27 뒤로가기: 막대 보기 → 카드 목록 복귀 · 앱 유지(21카드)', pg.evaluate('HB.S.view') == 'cards' and pg.evaluate('HB.S.tab') == 'schedule' and pg.eval_on_selector_all('#schedBody .block-card', 'e=>e.length') == 21 and pg.evaluate('HB.navState().depth') == 1, pg.evaluate('HB.navState()'))
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
    pg.evaluate('history.back()'); pg.wait_for_timeout(550)
    R.ok('L.28 뒤로가기: 타이머 탭 → 일정 탭 복귀', pg.evaluate('HB.S.tab') == 'schedule' and pg.evaluate('HB.navState().layers') == 0, pg.evaluate('HB.navState()'))
    pg.wait_for_timeout(600)
    pg.evaluate('history.back()'); pg.wait_for_timeout(550)
    R.ok('L.29 루트 뒤로가기 → “한 번 더 누르면 종료돼요” 토스트 · 앱 유지', '한 번 더 누르면 종료돼요' in pg.inner_text('#toastMsg') and pg.is_visible('#toast.show') and pg.evaluate('HB.S.tab') == 'schedule', pg.inner_text('#toastMsg'))
    # 타이머 · 잔소리 스모크
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
    pg.click('#timerStart'); pg.wait_for_timeout(450)
    R.ok('L.30 타이머 시작 → 작동', '일시정지' in pg.inner_text('#timerStart') and bool(pg.query_selector('#ttWedge')))
    R.ok('L.30b v6 타이머: 안쪽 링 · 중심 숫자 잘림 없음 · 시작/완료 버튼 54px', pg.evaluate("""() => { const c=document.querySelector('.tt-center').getBoundingClientRect(), t=document.querySelector('#timerTime').getBoundingClientRect(); const st=document.querySelector('#timerStart').getBoundingClientRect(), dn=document.querySelector('#timerDone').getBoundingClientRect(); return !!document.querySelector('.tt-inner') && t.width <= c.width-8 && st.height >= 52 && dn.height >= 52; }"""))
    pg.click('#timerStart'); pg.wait_for_timeout(200)
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(350)
    R.ok('L.31 잔소리: 수학 멘트·4톤·4단계 표시', '수학 집중 시간이에요' in pg.inner_text('#nagBigMsg') and pg.eval_on_selector_all('.tone-card', 'els => els.length') == 4 and pg.eval_on_selector_all('.stage-card', 'els => els.length') == 4)
    # 서비스워커: haru-block-v6 등록 · 옛 haru-block-v1/v2/v3 캐시 없음
    sw = pg.evaluate("async () => { try { const reg = await navigator.serviceWorker.ready; return { ok: true, scope: reg.scope }; } catch(e) { return { ok: false, err: String(e) }; } }")
    pg.wait_for_timeout(900)
    keys = pg.evaluate('async () => await caches.keys()')
    R.ok('L.32 라이브 서비스워커 haru-block-v6 등록 · 옛 haru-block-v5/v4/v3/v2/v1 캐시 없음', sw.get('ok') and 'haru-block-v6' in keys and 'haru-block-v5' not in keys and 'haru-block-v4' not in keys and 'haru-block-v3' not in keys and 'haru-block-v2' not in keys and 'haru-block-v1' not in keys, (sw, keys))
    R.ok('L.33 라이브 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    try: ctx.close(); br.close()
    except Exception: pass

p, t = R.summary()
pathlib.Path(HERE / 'results-live.json').write_text(json.dumps({'pass': p, 'total': t, 'hashes': hashes, 'errors': R.errors, 'results': R.results}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if p == t else 1)
