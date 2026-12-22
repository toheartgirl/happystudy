# -*- coding: utf-8 -*-
"""하루 블록 v2 — 시간표 막대 블록 이동(⠿) · 시작시간 당기기(▲) · 작은 블록/스크롤/카드 회귀 검증 (390×844)."""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v2')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
BAR_PX, BAR_MINH = 1.5, 92

# ── JS computeLayout / timeAtY 미러(기대값 계산용) ──
def compute_range(sched):
    mn = min(b['start'] for b in sched); mx = max(b['start'] for b in sched)
    if mn < 360: return (0, 1440)
    if mx > 1320: return (360, 1440)
    return (360, 1320)

def compute_layout(sched, rng):
    t = rng[0]; y = 0.0; pieces = []; blocks = {}
    for b in sched:
        be = min(b['start'] + b['dur'], rng[1])
        if be <= t: continue
        s2 = max(b['start'], t)
        if s2 > t:
            gh = (s2 - t) * BAR_PX; pieces.append((t, s2, y, y + gh)); y += gh
        dm = be - s2; h = max(dm * BAR_PX, BAR_MINH)
        pieces.append((s2, be, y, y + h)); blocks[b['id']] = (y, h, s2, be); y += h; t = be
    if t < rng[1]:
        gh = (rng[1] - t) * BAR_PX; pieces.append((t, rng[1], y, y + gh)); y += gh
    return pieces, blocks, y

def Y(pieces, total, tm):
    tm = max(pieces[0][0], min(pieces[-1][1], tm))
    for i, p in enumerate(pieces):
        if tm <= p[1] or i == len(pieces) - 1:
            span = p[1] - p[0]; f = 0 if span <= 0 else (tm - p[0]) / span
            return p[2] + (p[3] - p[2]) * max(0, min(1, f))
    return total

def time_at_y(pieces, total, y):
    last = pieces[-1]
    if y <= 0: return pieces[0][0] + y / BAR_PX
    if y >= total: return last[1] + (y - total) / BAR_PX
    for i, p in enumerate(pieces):
        if y <= p[3] or i == len(pieces) - 1:
            span = p[3] - p[2]; f = 1 if span <= 0 else max(0, min(1, (y - p[2]) / span))
            return p[0] + (p[1] - p[0]) * f
    return last[1]

def wait_ready(pg):
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(150)

def goto_clock(br, h=9, mi=10, **kw):
    ctx, pg, errs = new_page(br, width=390, height=844, mobile=True, **kw)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, h, mi, 0, tzinfo=KST))
    goto_retry(pg, URL)
    wait_ready(pg)
    pg.wait_for_timeout(1150)  # 첫 tickUI(1초) 재렌더·initBarScroll 정착 후 시작
    return ctx, pg, errs

def sched(pg, mode=None):
    return pg.evaluate('(m) => HB.getSched(m || HB.S.mode)', mode)

def block_by_id(sc, bid):
    for b in sc:
        if b['id'] == bid: return b
    return None

def find_bid(sc, title):
    for b in sc:
        if title in b['title']: return b['id']
    raise KeyError(title)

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

def geom(pg, title, cls):
    """블록을 화면 중앙으로 스크롤하고 손잡이 중심(뷰포트)과 #tl 상단(뷰포트)을 돌려준다."""
    pg.evaluate("""(t) => { const all=[...document.querySelectorAll('.tl-block')]; const b = all.find(e => e.querySelector('.tl-title').textContent.trim() === t) || all.find(e => e.querySelector('.tl-title').textContent.includes(t)); if (b) b.scrollIntoView({block:'center'}); }""", title)
    pg.wait_for_timeout(220)
    return pg.evaluate("""([t, cls]) => {
      const all=[...document.querySelectorAll('.tl-block')];
      const b=all.find(e => e.querySelector('.tl-title').textContent.trim() === t) || all.find(e => e.querySelector('.tl-title').textContent.includes(t));
      const h=b.querySelector(cls); const hr=h.getBoundingClientRect();
      const tl=document.querySelector('#tl').getBoundingClientRect();
      const br=b.getBoundingClientRect();
      return { x: hr.x + hr.width/2, y: hr.y + hr.height/2, w: hr.width, h: hr.height, tlTop: tl.top, tlScroll: window.scrollY, blockTop: br.top, blockH: br.height };
    }""", [title, cls])

def plan_drag(pg, title, cls, target_time=None, dy=None):
    """목표 시각(또는 픽셀 이동량)에 맞는 손가락 시작점/이동량을 계산. 화면 가장자리 자동 스크롤 영역은 피한다.
    드래그는 want = b.start + (timeAtY(포인터)-timeAtY(시작점)) 이므로, 시작점의 시각 t0 로부터 target-b.start 만큼 움직일 포인터 시각을 역산한다."""
    sc = sched(pg); rng = compute_range(sc); pieces, blocks, total = compute_layout(sc, rng)
    b0 = find_blk(sc, title)
    for _ in range(5):
        g = geom(pg, title, cls)
        yrel = g['y'] - g['tlTop']
        t0 = time_at_y(pieces, total, yrel)
        if dy is None:
            tptr = t0 + (target_time - b0['start'])
            y_t = Y(pieces, total, tptr) if tptr <= pieces[-1][1] else total + (tptr - pieces[-1][1]) * BAR_PX
            d = y_t - yrel
        else:
            d = dy
        fy = g['y'] + d
        if fy < 190:
            pg.evaluate('(d) => window.scrollBy(0, d)', -(190 - fy)); pg.wait_for_timeout(160); continue
        if fy > 690:
            pg.evaluate('(d) => window.scrollBy(0, d)', fy - 690); pg.wait_for_timeout(160); continue
        return g, d, yrel, t0
    return g, d, yrel, t0

def drag_bar(pg, title, cls, target_time=None, dy=None, shot=None, shot2=None, half=0.5):
    """손잡이를 끌어 target_time(또는 dy px)으로. (중간 ghost, 최종 ghost) 반환."""
    g, d, yrel, t0 = plan_drag(pg, title, cls, target_time, dy)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down()
    pg.mouse.move(x, y + d * half, steps=5); pg.wait_for_timeout(200)
    g_mid = pg.inner_text('#dragGhost') if pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')") else ''
    if shot: pg.screenshot(path=str(SHOTS / shot))
    pg.mouse.move(x, y + d, steps=5); pg.wait_for_timeout(220)
    g_end = pg.inner_text('#dragGhost') if pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')") else ''
    if shot2: pg.screenshot(path=str(SHOTS / shot2))
    pg.mouse.up(); pg.wait_for_timeout(380)
    return g_mid, g_end, {'dy': d, 'yrel': yrel, 't0': t0, 'endY': y + d}

def errs_clean(errs): return [e for e in errs if 'AudioContext' not in e]

def toast_txt(pg):
    return pg.inner_text('#toastMsg') if pg.is_visible('#toast.show') else ''

def undo(pg):
    pg.click('#toastAct'); pg.wait_for_timeout(350)

def brief(sc, titles):
    out = []
    for t in titles:
        b = find_blk(sc, t); out.append('%s %d+%d' % (b['title'][:8], b['start'], b['dur']))
    return ' | '.join(out)

MEDIA_ARGS = []
br = None
def launch_retry(pw, tries=14):
    last = None
    for i in range(tries):
        try:
            return launch(pw, MEDIA_ARGS, tries=2)
        except Exception as e:
            last = e
            print('  (launch retry %d: %s)' % (i, str(e).splitlines()[0][:70]))
            time.sleep(2.5)
    raise last

def reboot(pw):
    global br
    try: br.close()
    except Exception: pass
    time.sleep(1.2)
    br = launch_retry(pw)

def fresh_ctx(pw, h=9, mi=10):
    last = None
    for attempt in range(4):
        try:
            return goto_clock(br, h, mi)
        except Exception as e:
            last = e
            print('  (retry goto_clock after crash: %s)' % str(e).splitlines()[0][:80])
            try: reboot(pw)
            except Exception: pass
            time.sleep(1.5)
    raise last

with sync_playwright() as pw:
    br = launch_retry(pw)

    # ═══════════ 1. 정적 레이아웃 · 손잡이 4종 히트 영역 (모든 블록) ═══════════
    ctx, pg, errs = fresh_ctx(pw)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    R.ok('1.01 막대 힌트 ▲ 시작 · ⠿ 이동 · ⇕ 길이', pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이', pg.inner_text('.bar-hint'))
    R.ok('1.02 손잡이 3종이 블록마다 21개씩', pg.eval_on_selector_all('.tl-top-handle', 'e => e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e => e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e => e.length') == 21)
    R.ok('1.03 touch-action: top/move/len=none · info=pan-y', pg.evaluate("""() => {
      const b = document.querySelector('.tl-block');
      const cs = s => getComputedStyle(b.querySelector(s)).touchAction;
      return cs('.tl-top-handle') === 'none' && cs('.tl-move-handle') === 'none' && cs('.len-handle') === 'none' && cs('.tl-info') === 'pan-y';
    }"""))
    # 모든 블록을 하나씩 가운데로 올려 4영역 겹침 0 · 히트 · 글자 잘림 검사
    titles = [b['title'] for b in sched(pg)]
    bad = []
    for t in titles:
        r = pg.evaluate("""(t) => {
          const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes(t));
          b.scrollIntoView({block:'center'});
          const parts = { top: b.querySelector('.tl-top-handle'), info: b.querySelector('.tl-info'), move: b.querySelector('.tl-move-handle'), len: b.querySelector('.len-handle') };
          const rects = {}; for (const k in parts) { const r = parts[k].getBoundingClientRect(); rects[k] = r; }
          const keys = Object.keys(rects); const overlaps = [];
          for (let i=0;i<keys.length;i++) for (let j=i+1;j<keys.length;j++) {
            const a=rects[keys[i]], c=rects[keys[j]];
            const ox = Math.min(a.right,c.right)-Math.max(a.left,c.left), oy = Math.min(a.bottom,c.bottom)-Math.max(a.top,c.top);
            if (ox > 0.5 && oy > 0.5) overlaps.push(keys[i]+'x'+keys[j]);
          }
          const hits = {};
          for (const k in parts) {
            const rr = rects[k], el = document.elementFromPoint(rr.left + rr.width/2, rr.top + rr.height/2);
            hits[k] = el ? (parts[k].contains(el) ? 'ok' : (el.className || el.tagName)) : 'null';
          }
          const info = parts.info, l2 = b.querySelector('.tl-line2');
          return { overlaps, hits, infoClip: info.scrollHeight - info.clientHeight, l2Clip: l2.scrollWidth - l2.clientWidth, h: Math.round(b.getBoundingClientRect().height),
                   topH: Math.round(rects.top.height), moveW: Math.round(rects.move.width), moveH: Math.round(rects.move.height), lenH: Math.round(rects.len.height) };
        }""", t)
        if r['overlaps'] or any(v != 'ok' for v in r['hits'].values()) or r['infoClip'] > 1 or r['l2Clip'] > 1:
            bad.append((t, r))
    R.ok('1.04 21블록 전부: 4영역(top/info/move/len) 겹침 0 · 각 중심 히트 정상 · 글자 잘림 0', len(bad) == 0, bad[:3])
    small = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('방 정리'));
      const g = s => { const r=b.querySelector(s).getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; };
      return { block: Math.round(b.getBoundingClientRect().height), top: g('.tl-top-handle'), info: g('.tl-info'), move: g('.tl-move-handle'), len: g('.len-handle') }; }""")
    R.ok('1.05 15분(92px) 블록 손잡이 크기: top 22px높이·move 38px폭·len 32px높이', small['block'] == 92 and small['top'][1] >= 20 and small['move'][0] >= 36 and small['len'][1] >= 30, small)
    pg.screenshot(path=str(SHOTS / 'v2-01-small-block-handles.png'))

    # ═══════════ 2. ⠿ 블록 이동 (아래로 → ripple 밀기 + Undo, 위로 → ripple 밀기 + Undo) ═══════════
    sc0 = sched(pg)
    bid = find_bid(sc0, '방 정리')
    g_mid, g_end, meta = drag_bar(pg, '방 정리', '.tl-move-handle', target_time=515, shot='v2-02-move-down-drag.png', shot2='v2-02b-move-down-preview.png')
    R.ok('2.01 이동 드래그 중 미리보기 배지 “08:35 – 08:50 · 15분” + “뒤 일정 +25분”', '08:35 – 08:50' in g_end and '15분' in g_end and '뒤 일정 +25분' in g_end, (g_mid, g_end))
    sc1 = sched(pg)
    mv = block_by_id(sc1, bid)
    R.ok('2.02 놓은 자리(08:35)로 이동 · 길이 15분 유지 · 시작 순 재정렬(1번째)', mv['start'] == 515 and mv['dur'] == 15 and sc1[1]['id'] == bid, (mv, [b['start'] for b in sc1[:4]]))
    R.ok('2.03 ripple: 연산 워밍업 08:25→08:30(+25분), 개념 09:05→09:30, 뒤 블록 모두 +25분', find_blk(sc1, '연산 워밍업')['start'] == 530 and find_blk(sc1, '수학 개념')['start'] == 570 and find_exact(sc1, '취침')['start'] == 1285 and find_blk(sc1, '양치')['start'] == 1255, brief(sc1, ['연산 워밍업', '수학 개념', '양치', '취침']))
    R.ok('2.04 이동 Undo 토스트', pg.is_visible('#toast.show') and '옮겼어요' in toast_txt(pg) and '08:35' in toast_txt(pg), toast_txt(pg))
    undo(pg)
    sc2 = sched(pg)
    R.ok('2.05 되돌리기 → 원래 시각·순서 복원', block_by_id(sc2, bid)['start'] == 490 and find_blk(sc2, '연산 워밍업')['start'] == 505 and find_exact(sc2, '취침')['start'] == 1260, brief(sc2, ['방 정리', '연산 워밍업', '취침']))
    # 위로 이동: 방 정리(08:10) → 07:35 (기상 07:30–08:10 안) → 내가 놓은 자리 우선, 기상은 뒤로 밀림
    g_mid, g_end, meta = drag_bar(pg, '방 정리', '.tl-move-handle', target_time=455)
    R.ok('2.06 위로 이동 미리보기 “07:35 – 07:50 · 15분” + “뒤 일정 +20분”', '07:35 – 07:50' in g_end and '뒤 일정 +20분' in g_end, g_end)
    sc3 = sched(pg)
    R.ok('2.07 위로 이동 결과: 방 정리 07:35(0번째), 기상 07:50, 연산 08:45', sc3[0]['title'].startswith('방 정리') and sc3[0]['start'] == 455 and sc3[0]['dur'] == 15 and find_blk(sc3, '기상')['start'] == 470 and find_blk(sc3, '연산 워밍업')['start'] == 525, brief(sc3, ['방 정리', '기상', '연산 워밍업']))
    undo(pg)
    R.ok('2.08 위로 이동 되돌리기 → 원복', sched(pg)[0]['title'].startswith('기상') and sched(pg)[0]['start'] == 450 and find_blk(sched(pg), '방 정리')['start'] == 490)
    pg.screenshot(path=str(SHOTS / 'v2-03-after-undo.png'))

    # ═══════════ 3. ▲ 시작시간 위로 당기기 (ripple ON: 앞 일정 함께 당기기 / OFF: 막힘 멈춤) ═══════════
    sc0 = sched(pg)
    g_mid, g_end, meta = drag_bar(pg, '연산 워밍업', '.tl-top-handle', target_time=490, shot='v2-04-top-pull-drag.png', shot2='v2-04b-top-pull-preview.png')
    R.ok('3.01 상단 당기기 미리보기 “08:10 – 09:05 · 55분” + “앞 일정 함께 -15분”', '08:10 – 09:05' in g_end and '55분' in g_end and '앞 일정 함께 -15분' in g_end, g_end)
    sc1 = sched(pg)
    R.ok('3.02 시작 08:25→08:10(15분 앞당김) · 종료 09:05 고정 · 길이 40→55분', find_blk(sc1, '연산 워밍업')['start'] == 490 and find_blk(sc1, '연산 워밍업')['dur'] == 55, find_blk(sc1, '연산 워밍업'))
    R.ok('3.03 ripple: 기상 07:30→07:15, 방 정리 08:10→07:55(겹침 0), 연산 08:10 시작', find_blk(sc1, '기상')['start'] == 435 and find_blk(sc1, '방 정리')['start'] == 475 and find_blk(sc1, '방 정리')['start'] + find_blk(sc1, '방 정리')['dur'] == 490, brief(sc1, ['기상', '방 정리', '연산 워밍업']))
    # 겹침 없는지 전수 확인
    ovs = [(a['title'], b['title']) for a, b in zip(sc1, sc1[1:]) if a['start'] + a['dur'] > b['start']]
    R.ok('3.04 전체 일정 겹침 0', len(ovs) == 0, ovs)
    R.ok('3.05 시작시간 변경 Undo 토스트', pg.is_visible('#toast.show') and '시작 시간' in toast_txt(pg), toast_txt(pg))
    undo(pg)
    R.ok('3.06 되돌리기 → 원복(기상 07:30·연산 08:25 40분)', find_blk(sched(pg), '기상')['start'] == 450 and find_blk(sched(pg), '연산 워밍업')['start'] == 505 and find_blk(sched(pg), '연산 워밍업')['dur'] == 40)

    # ripple OFF → 위로 당겨도 앞 블록 끝(08:25)에서 멈춤 + 안내 배지
    pg.click('#rippleToggle'); pg.wait_for_timeout(120)
    R.ok('3.07 뒤 일정 밀기 끄기', pg.evaluate('HB.settings.ripple') is False)
    g_mid, g_end, meta = drag_bar(pg, '연산 워밍업', '.tl-top-handle', target_time=490, shot2='v2-05-top-blocked.png')
    sc1 = sched(pg)
    R.ok('3.08 ripple 꺼짐: 앞 블록에 막혀 08:25에서 멈춤 · “⛔ 앞 일정에 막혀 멈춤”', '⛔ 앞 일정에 막혀 멈춤' in g_end and '08:25 – 09:05 · 40분' in g_end and find_blk(sc1, '연산 워밍업')['start'] == 505 and find_blk(sc1, '연산 워밍업')['dur'] == 40 and find_blk(sc1, '기상')['start'] == 450, (g_end, find_blk(sc1, '연산 워밍업')))
    R.ok('3.09 변화 없으면 새 Undo 토스트 없음', not toast_txt(pg).startswith('시작 시간을 바꿨어요'), toast_txt(pg))
    pg.click('#rippleToggle'); pg.wait_for_timeout(120)
    R.ok('3.10 뒤 일정 밀기 다시 켜기', pg.evaluate('HB.settings.ripple') is True)

    # ═══════════ 4. ▲ 시작시간 아래로 줄이기 · 최소 5분 한계 ═══════════
    sc0 = sched(pg)
    g_mid, g_end, meta = drag_bar(pg, '수학 개념', '.tl-top-handle', target_time=560, shot='v2-06-top-shrink-drag.png', shot2='v2-06b-top-shrink-preview.png')
    R.ok('4.01 아래로 당기기 미리보기 “09:20 – 10:15 · 55분”', '09:20 – 10:15' in g_end and '55분' in g_end, g_end)
    sc1 = sched(pg)
    b = find_blk(sc1, '수학 개념')
    R.ok('4.02 시작 09:05→09:20 · 종료 10:15 고정 · 길이 70→55분 · 뒤 일정 그대로', b['start'] == 560 and b['dur'] == 55 and find_blk(sc1, '물·스트레칭')['start'] == 615 and find_blk(sc1, '한문')['start'] == 700, brief(sc1, ['수학 개념', '물·스트레칭', '한문']))
    R.ok('4.03 줄이기 Undo 토스트', pg.is_visible('#toast.show') and '시작 시간' in toast_txt(pg), toast_txt(pg))
    undo(pg)
    R.ok('4.04 되돌리기 → 09:05 70분 원복', find_blk(sched(pg), '수학 개념')['start'] == 545 and find_blk(sched(pg), '수학 개념')['dur'] == 70)
    # 종료 시각 너머로 계속 당기면 최소 5분에서 멈춤
    g_mid, g_end, meta = drag_bar(pg, '물·스트레칭', '.tl-top-handle', target_time=636)
    sc1 = sched(pg)
    b = find_blk(sc1, '물·스트레칭')
    R.ok('4.05 최소 5분 한계: 10:25–10:30 · “최소 5분” 배지', b['start'] == 625 and b['dur'] == 5 and '최소 5분' in g_end and '10:25 – 10:30 · 5분' in g_end, (g_end, b))
    undo(pg)
    R.ok('4.06 되돌리기 → 10:15 15분 원복', find_blk(sched(pg), '물·스트레칭')['start'] == 615 and find_blk(sched(pg), '물·스트레칭')['dur'] == 15)

    # ═══════════ 5. 기존 ⇕ 길이 (아래로 늘리기 → 아랫일정 밀기) 회귀 ═══════════
    g, d, yrel, t0 = plan_drag(pg, '연산 워밍업', '.len-handle', dy=30)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x, y + 18, steps=4); pg.wait_for_timeout(160)
    g_mid = pg.inner_text('#dragGhost'); pg.screenshot(path=str(SHOTS / 'v2-07-len-drag.png'))
    pg.mouse.move(x, y + 32, steps=4); pg.wait_for_timeout(180); g_end = pg.inner_text('#dragGhost'); pg.mouse.up(); pg.wait_for_timeout(380)
    sc1 = sched(pg)
    R.ok('5.01 ⇕ 길이 아래로 +20분 → 08:25–09:25 60분 · 뒤 일정 +20분 밀기', find_blk(sc1, '연산 워밍업')['dur'] == 60 and find_blk(sc1, '수학 개념')['start'] == 565 and '뒤 일정 +20분' in g_end, (g_end, find_blk(sc1, '연산 워밍업'), find_blk(sc1, '수학 개념')['start']))
    R.ok('5.02 길이 변경 Undo 토스트', pg.is_visible('#toast.show') and '길이' in toast_txt(pg), toast_txt(pg))
    undo(pg)
    R.ok('5.03 되돌리기 → 40분·개념 09:05 원복', find_blk(sched(pg), '연산 워밍업')['dur'] == 40 and find_blk(sched(pg), '수학 개념')['start'] == 545)
    R.ok('5.99 콘솔 오류 0 (그룹 1)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 6. 작은 15분 블록 편집 탭 + 세로 스크롤 회귀 ═══════════
    ctx, pg, errs = fresh_ctx(pw)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    g = geom(pg, '방 정리', '.tl-info')
    # ① 편집 탭: info 중앙 클릭 → 빠른 편집 시트
    pg.mouse.click(g['x'], g['y']); pg.wait_for_selector('#editTitle', timeout=3000)
    R.ok('6.01 15분 블록 편집 영역 탭 → 편집 시트(제목·시작 08:10)', pg.input_value('#editTitle') == '방 정리 & 책상 청소' and pg.input_value('#editStart') == '08:10', (pg.input_value('#editTitle'), pg.input_value('#editStart')))
    pg.screenshot(path=str(SHOTS / 'v2-08-small-edit-sheet.png'))
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(220)
    # ② info 위에서 휠 스크롤 → 페이지 세로 스크롤(블록은 안 움직임)
    sc_before = sched(pg); sy0 = pg.evaluate('window.scrollY')
    g = geom(pg, '방 정리', '.tl-info')
    pg.mouse.move(g['x'], g['y']); pg.mouse.wheel(0, 420); pg.wait_for_timeout(350)
    sy1 = pg.evaluate('window.scrollY')
    R.ok('6.02 15분 블록 info 위 휠 → 세로 스크롤 동작 · 일정 변화 없음', sy1 > sy0 + 100 and sched(pg) == sc_before, (sy0, sy1))
    # ③ 15분 블록 ⠿ 이동 → 08:20으로 (연산 워밍업 안) ripple +25? 515→520: 연산 505–545 겹침 → 연산은 535로 밀림
    g_mid, g_end, meta = drag_bar(pg, '방 정리', '.tl-move-handle', target_time=520, shot2='v2-09-small-move.png')
    sc1 = sched(pg)
    R.ok('6.03 15분 블록 ⠿ 이동 → 08:40으로 · 연산 08:55로 밀림', find_blk(sc1, '방 정리')['start'] == 520 and find_blk(sc1, '방 정리')['dur'] == 15 and find_blk(sc1, '연산 워밍업')['start'] == 535 and ('08:40 – 08:55' in g_end), (g_end, brief(sc1, ['방 정리', '연산 워밍업'])))
    undo(pg)
    # ④ 15분 블록 ▲ 위로 당기기 → 08:05 (앞 기상 07:30–08:10 과 겹침 → ripple 로 기상 함께 위로: 기상 07:25, 방 정리 08:05, 연산 그대로 08:25)
    g_mid, g_end, meta = drag_bar(pg, '방 정리', '.tl-top-handle', target_time=485, shot2='v2-10-small-top.png')
    sc1 = sched(pg)
    R.ok('6.04 15분 블록 ▲ 당기기 → 08:05–08:25 20분 · 기상 07:25 함께 위로', find_blk(sc1, '방 정리')['start'] == 485 and find_blk(sc1, '방 정리')['dur'] == 20 and find_blk(sc1, '기상')['start'] == 445 and find_blk(sc1, '연산 워밍업')['start'] == 505, brief(sc1, ['기상', '방 정리', '연산 워밍업']))
    undo(pg)
    # ⑤ 15분 블록 ⇕ 아래로 +10분 → 08:10–08:35 25분, 연산 08:25→08:35 (+10) ripple
    g, d, yrel, t0 = plan_drag(pg, '방 정리', '.len-handle', dy=15)
    pg.mouse.move(g['x'], g['y']); pg.mouse.down(); pg.mouse.move(g['x'], g['y'] + 15, steps=4); pg.wait_for_timeout(200); pg.mouse.up(); pg.wait_for_timeout(380)
    sc1 = sched(pg)
    R.ok('6.05 15분 블록 ⇕ +10분 → 25분(08:10–08:35) · 연산 08:35로 밀림', find_blk(sc1, '방 정리')['start'] == 490 and find_blk(sc1, '방 정리')['dur'] == 25 and find_blk(sc1, '연산 워밍업')['start'] == 515, brief(sc1, ['방 정리', '연산 워밍업']))
    undo(pg)
    R.ok('6.99 콘솔 오류 0 (그룹 2)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 7. ripple ON 00:00 한계 (첫 블록 00:00 클램프 · 앞 일정 함께 당기다 00:00에서 멈춤) ═══════════
    ctx, pg, errs = fresh_ctx(pw)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    # 7.01 첫 블록(기상) ▲를 화면 맨 위로 끝까지 → 00:00 에서 멈추고 “⛔ 00:00 한계”, 00:00–24:00 범위 전환
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(280)
    g = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('기상')); const r=b.querySelector('.tl-top-handle').getBoundingClientRect(); return { x: r.x+r.width/2, y: r.y+r.height/2 }; }""")
    pg.mouse.move(g['x'], g['y']); pg.mouse.down()
    pg.mouse.move(g['x'], 40, steps=6); pg.wait_for_timeout(250)
    pg.mouse.move(g['x'], 2, steps=4); pg.wait_for_timeout(250)
    g_early = pg.inner_text('#dragGhost'); pg.screenshot(path=str(SHOTS / 'v2-11-early-range-preview.png'))
    pg.mouse.up(); pg.wait_for_timeout(400)
    sc1 = sched(pg); w = find_blk(sc1, '기상')
    R.ok('7.01 첫 블록 ▲를 화면 맨 위로 끝까지 → 00:00 클램프 · “⛔ 00:00 한계” 배지 · 범위 00:00 – 24:00 전환', w['start'] == 0 and w['dur'] == 490 and '⛔ 00:00 한계' in g_early and pg.inner_text('.range-chip').strip() == '00:00 – 24:00', (g_early, w, pg.inner_text('.range-chip')))
    pg.screenshot(path=str(SHOTS / 'v2-11b-early-range.png'))
    undo(pg); pg.wait_for_timeout(250)
    R.ok('7.02 되돌리기 → 기상 07:30 · 범위 06:00 – 22:00 복귀', find_blk(sched(pg), '기상')['start'] == 450 and pg.inner_text('.range-chip').strip() == '06:00 – 22:00', (find_blk(sched(pg), '기상')['start'], pg.inner_text('.range-chip')))
    # 7.03 기상 01:00–08:10(430분) 세팅 (바로 뒤 방 정리와 맞닿은 상태 유지) → 범위 00:00 – 24:00
    pg.evaluate("""() => { const s = HB.getSched(); const b = s.find(x => x.title.includes('기상')); b.start = 60; b.dur = 430; HB.saveSched(HB.S.mode, s); HB.switchTab('schedule'); }""")
    pg.wait_for_timeout(500)
    w = find_blk(sched(pg), '기상')
    R.ok('7.03 기상 01:00–08:10(430분) 세팅 · 범위 00:00 – 24:00', w['start'] == 60 and w['dur'] == 430 and pg.inner_text('.range-chip').strip() == '00:00 – 24:00', (w, pg.inner_text('.range-chip')))
    # 7.04 방 정리 ▲를 화면 위쪽 끝까지 → 앞 기상(01:00–08:10)을 함께 당기다 기상이 00:00에 닿으면 멈춤
    hy = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('방 정리')); const r=b.querySelector('.tl-top-handle').getBoundingClientRect(); return r.top + r.height/2 + window.scrollY; }""")
    pg.evaluate('(y) => window.scrollTo(0, y)', hy - 360); pg.wait_for_timeout(300)
    g = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('방 정리')); const r=b.querySelector('.tl-top-handle').getBoundingClientRect(); return { x: r.x+r.width/2, y: r.y+r.height/2 }; }""")
    pg.mouse.move(g['x'], g['y']); pg.mouse.down()
    pg.mouse.move(g['x'], 220, steps=5); pg.wait_for_timeout(200)
    pg.mouse.move(g['x'], 70, steps=5); pg.wait_for_timeout(300)
    g_lim = pg.inner_text('#dragGhost'); pg.screenshot(path=str(SHOTS / 'v2-12-top-0000-limit.png'))
    pg.mouse.up(); pg.wait_for_timeout(400)
    sc2 = sched(pg); f = find_blk(sc2, '기상'); s = find_blk(sc2, '방 정리')
    R.ok('7.04 함께 당기다 00:00 한계: 기상 00:00–08:10 · 방 정리 07:10–08:25(75분) · “⛔ 00:00 한계” + “앞 일정 함께 -60분”', '⛔ 00:00 한계' in g_lim and '앞 일정 함께 -60분' in g_lim and '07:10 – 08:25' in g_lim and f['start'] == 0 and f['dur'] == 430 and s['start'] == 430 and s['dur'] == 75 and s['start'] + s['dur'] == 505, (g_lim, brief(sc2, ['기상', '방 정리'])))
    R.ok('7.05 한계 상태에서도 겹침 0 · Undo 가능', len([1 for a, b in zip(sc2, sc2[1:]) if a['start'] + a['dur'] > b['start']]) == 0 and pg.is_visible('#toast.show'))
    undo(pg)
    sc3 = sched(pg)
    R.ok('7.06 되돌리기 → 방 정리 08:10 15분 · 기상 01:00 430분 원복', find_blk(sc3, '방 정리')['start'] == 490 and find_blk(sc3, '방 정리')['dur'] == 15 and find_blk(sc3, '기상')['start'] == 60 and find_blk(sc3, '기상')['dur'] == 430, brief(sc3, ['기상', '방 정리']))
    R.ok('7.99 콘솔 오류 0 (그룹 3)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 8. 화면 가장자리 자동 스크롤 ═══════════
    ctx, pg, errs = fresh_ctx(pw)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('수학 개념')); b.scrollIntoView({block:'center'}); }""")
    pg.wait_for_timeout(260)
    sy0 = pg.evaluate('window.scrollY')
    g = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('수학 개념')); const h=b.querySelector('.tl-move-handle').getBoundingClientRect(); return { x: h.x+h.width/2, y: h.y+h.height/2 }; }""")
    pg.mouse.move(g['x'], g['y']); pg.mouse.down()
    pg.mouse.move(g['x'], g['y'] - 40, steps=3); pg.wait_for_timeout(120)
    pg.mouse.move(g['x'], 110, steps=6)  # 위쪽 가장자리(150px 안)
    pg.wait_for_timeout(650)
    sy_up = pg.evaluate('window.scrollY')
    R.ok('8.01 위쪽 가장자리로 끌면 자동 스크롤(위로) · 드래그 유지', sy0 > 0 and sy_up < sy0 - 40 and pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')") and pg.evaluate("!!document.querySelector('.tl-block.moving')"), (sy0, sy_up))
    pg.screenshot(path=str(SHOTS / 'v2-13-autoscroll.png'))
    pg.mouse.move(g['x'], 780, steps=6); pg.wait_for_timeout(650)
    sy_dn = pg.evaluate('window.scrollY')
    R.ok('8.02 아래쪽 가장자리로 끌면 자동 스크롤(아래로)', sy_dn > sy_up + 40, (sy_up, sy_dn))
    pg.mouse.up(); pg.wait_for_timeout(400)
    R.ok('8.03 드래그 종료 후 preview 클래스 정리', (not pg.query_selector('.tl-block.moving')) and pg.eval_on_selector_all('.tl-block', 'e => e.length') == 21)
    R.ok('8.99 콘솔 오류 0 (그룹 4)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 9. 카드 목록 뷰 회귀: 아래로 끌기 + 위로 끌기(시간 변경·이동) ═══════════
    ctx, pg, errs = fresh_ctx(pw)
    sc0 = sched(pg)
    pg.evaluate('window.scrollTo(0, 380)'); pg.wait_for_timeout(220)
    cards = pg.query_selector_all('#schedBody .block-card')
    h = cards[1].query_selector('.drag-handle'); hb = h.bounding_box(); cb1 = cards[1].bounding_box(); cb2 = cards[2].bounding_box()
    sx, sy = hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2
    dn = (cb2['y'] + cb2['height'] / 2) - (cb1['y'] + cb1['height'] / 2) + 30
    pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move(sx, sy + 20, steps=4); pg.wait_for_timeout(150)
    g1 = pg.inner_text('#dragGhost')
    pg.mouse.move(sx, sy + dn, steps=8); pg.wait_for_timeout(220)
    g2 = pg.inner_text('#dragGhost'); pg.screenshot(path=str(SHOTS / 'v2-14-card-drag-down.png'))
    pg.mouse.up(); pg.wait_for_timeout(380)
    sc1 = sched(pg); titles1 = [c.inner_text().split('\n')[0] for c in pg.query_selector_all('#schedBody .block-card .card-title')]
    R.ok('9.01 카드 목록 아래로 끌기 → 방 정리가 연산 워밍업 아래로 이동 (미리보기 08:50 – 09:05)', titles1[1].startswith('연산 워밍업') and titles1[2].startswith('방 정리') and '08:50 – 09:05' in g2, (g2, titles1[:3]))
    R.ok('9.02 아래로 이동 후 시간 재계산 (기상 07:30 40분 → 연산 08:10 40분 → 방 정리 08:50 15분 → 개념 09:05)', sc1[0]['start'] == 450 and sc1[0]['dur'] == 40 and sc1[1]['title'].startswith('연산 워밍업') and sc1[1]['start'] == 490 and sc1[2]['title'].startswith('방 정리') and sc1[2]['start'] == 530 and sc1[3]['start'] == 545, brief(sc1, ['기상', '연산 워밍업', '방 정리', '수학 개념']))
    R.ok('9.03 카드 순서 변경 Undo 토스트', pg.is_visible('#toast.show') and '순서' in toast_txt(pg), toast_txt(pg))
    undo(pg)
    R.ok('9.04 되돌리기 → 카드 순서·시간 원복', [b['start'] for b in sched(pg)[:4]] == [450, 490, 505, 545])
    # 카드 목록 위로 끌기(기존 동작 재확인): 3번째(연산) → 2번째
    pg.evaluate('window.scrollTo(0, 380)'); pg.wait_for_timeout(220)
    cards = pg.query_selector_all('#schedBody .block-card')
    h = cards[2].query_selector('.drag-handle'); hb = h.bounding_box(); cb1 = cards[1].bounding_box(); cb2 = cards[2].bounding_box()
    sx, sy = hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2
    up = (cb2['y'] + cb2['height'] / 2) - (cb1['y'] + cb1['height'] / 2) + 34
    pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move(sx, sy - 24, steps=4); pg.wait_for_timeout(140)
    pg.mouse.move(sx, sy - up, steps=8); pg.wait_for_timeout(220); pg.mouse.up(); pg.wait_for_timeout(380)
    sc2 = sched(pg)
    R.ok('9.05 카드 목록 위로 끌기: 연산 워밍업 2번째(08:10–08:50) · 방 정리 08:50–09:05', sc2[1]['title'].startswith('연산 워밍업') and sc2[1]['start'] == 490 and sc2[1]['dur'] == 40 and sc2[2]['title'].startswith('방 정리') and sc2[2]['start'] == 530 and sc2[2]['dur'] == 15, brief(sc2, ['기상', '연산 워밍업', '방 정리']))
    undo(pg)
    R.ok('9.99 콘솔 오류 0 (그룹 5)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 11. 블록 복사(복제) — 편집 시트 하단 [복사] ═══════════
    ctx, pg, errs = fresh_ctx(pw)
    sc0 = sched(pg)
    orig = find_blk(sc0, '연산 워밍업')
    oid = orig['id']
    # 편집 시트 열기 (카드 목록)
    pg.evaluate("""() => { const c=[...document.querySelectorAll('#schedBody .block-card')].find(e => e.querySelector('.card-title').textContent.includes('연산 워밍업')); c.querySelector('.card-main').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)
    btns = pg.eval_on_selector_all('#modalRoot .sheet-actions .btn', 'els => els.map(e => ({id: e.id, txt: e.textContent.trim(), cls: e.className}))')
    R.ok('11.01 편집 시트 하단: 취소 · 복사(btn-soft) · 삭제(btn-danger-soft) · 저장 순', [b['txt'] for b in btns] == ['취소', '복사', '삭제', '저장'] and 'btn-soft' in btns[1]['cls'] and 'btn-danger-soft' in btns[2]['cls'] and btns[1]['id'] == 'editCopy', btns)
    pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop = 99999"); pg.wait_for_timeout(220)
    pg.screenshot(path=str(SHOTS / 'v2-15-edit-copy-button.png'))
    pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop = 0"); pg.wait_for_timeout(120)
    # 복사 클릭 (ripple ON 기본) → 바로 뒤 09:05에 같은 내용 삽입 + 뒤 일정 40분 밀기
    pg.click('#editCopy'); pg.wait_for_timeout(500)
    sc1 = sched(pg)
    cp = sc1[3] if len(sc1) > 3 else None
    R.ok('11.02 복사 클릭 → 시트 닫힘 · 블록 22개 · 토스트 “블록을 복사했어요” + 되돌리기 버튼', (not pg.is_visible('#modalRoot .sheet')) and len(sc1) == 22 and '블록을 복사했어요' in toast_txt(pg) and pg.is_visible('#toastAct') and pg.inner_text('#toastAct') == '되돌리기', (len(sc1), toast_txt(pg), pg.inner_text('#toastAct')))
    R.ok('11.03 바로 뒤 시각(blockEnd 09:05)에 삽입 · 제목/길이/태그/링크/메모 동일 · 새 고유 id', cp is not None and cp['start'] == 545 and cp['dur'] == 40 and cp['title'] == orig['title'] and cp['tag'] == orig['tag'] and cp['link'] == orig['link'] and cp['memo'] == orig['memo'] and cp['id'] != oid and len(set(b['id'] for b in sc1)) == 22, (cp, orig))
    R.ok('11.04 ripple 켜짐 → 다음 블록(수학 개념) 09:05→09:45(+40분) · 취침 21:00→21:40 · 겹침 0', find_blk(sc1, '수학 개념')['start'] == 585 and find_exact(sc1, '취침')['start'] == 1300 and len([1 for a, b in zip(sc1, sc1[1:]) if a['start'] + a['dur'] > b['start']]) == 0, brief(sc1, ['연산 워밍업', '수학 개념', '양치', '취침']))
    pg.evaluate("() => { const cs=[...document.querySelectorAll('#schedBody .block-card')]; if (cs[3]) cs[3].scrollIntoView({block:'center'}); }")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / 'v2-16-copied-card.png'))
    undo(pg)
    sc2 = sched(pg)
    R.ok('11.05 되돌리기 → 복사 전 21블록·개념 09:05 복원', len(sc2) == 21 and find_blk(sc2, '수학 개념')['start'] == 545 and all(b['id'] != cp['id'] for b in sc2), (len(sc2), find_blk(sc2, '수학 개념')['start']))
    # ripple OFF 복사: 겹쳐도 그대로 삽입 (밀지 않음) — 물·스트레칭(10:15–10:30 15분, 메모 있음)
    pg.evaluate("""() => { const c=[...document.querySelectorAll('#schedBody .block-card')].find(e => e.querySelector('.card-title').textContent.includes('물·스트레칭')); c.querySelector('.card-main').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(100)
    pg.uncheck('#editRipple'); pg.wait_for_timeout(80)
    R.ok('11.06 편집 시트에서 뒤 일정 자동 밀기 끄기', pg.evaluate('HB.settings.ripple') is False)
    pg.click('#editCopy'); pg.wait_for_timeout(500)
    sc3 = sched(pg)
    i_w = next(i for i, b in enumerate(sc3) if '물·스트레칭' in b['title'])
    cp3 = sc3[i_w + 1] if i_w + 1 < len(sc3) else None
    R.ok('11.07 ripple 꺼짐 복사 → 물·스트레칭 바로 뒤 10:30에 복제(15분·같은 태그/메모) · 다음 블록(수학 유형 10:30) 밀지 않음', cp3 is not None and cp3['start'] == 630 and cp3['dur'] == 15 and cp3['title'] == sc3[i_w]['title'] and cp3['tag'] == sc3[i_w]['tag'] and cp3['memo'] == sc3[i_w]['memo'] and cp3['id'] != sc3[i_w]['id'] and find_blk(sc3, '수학 유형')['start'] == 630, (sc3[i_w], cp3, find_blk(sc3, '수학 유형')['start']))
    undo(pg)
    sc4 = sched(pg)
    R.ok('11.08 되돌리기 → 21블록·유형 10:30 복원', len(sc4) == 21 and find_blk(sc4, '수학 유형')['start'] == 630)
    # ripple 다시 켜기 (편집 시트 체크박스)
    pg.evaluate("""() => { const c=document.querySelector('#schedBody .block-card'); c.querySelector('.card-main').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(100)
    pg.check('#editRipple'); pg.wait_for_timeout(100)
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(250)
    R.ok('11.09 ripple 다시 켜기', pg.evaluate('HB.settings.ripple') is True)
    R.ok('11.99 콘솔 오류 0 (그룹 6 · 복사)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # 11b. 24:00 클램프: 취침(21:00–다음 날 07:30, 630분) 복사 → 끝이 24:00을 넘지 않게 시작을 당김(ripple OFF 로 밀림 없이 확인)
    ctx, pg, errs = fresh_ctx(pw)
    pg.evaluate("""() => { const c=[...document.querySelectorAll('#schedBody .block-card')].find(e => e.querySelector('.card-title').textContent.trim() === '취침'); c.querySelector('.card-main').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(100)
    pg.uncheck('#editRipple'); pg.wait_for_timeout(80)
    pg.click('#editCopy'); pg.wait_for_timeout(500)
    sc5 = sched(pg)
    cps = [b for b in sc5 if b['id'].startswith('copy')]
    R.ok('11.10 24:00 클램프: 취침 복사본 start=810(1440−630) · start+dur=1440 (24:00 넘지 않음) · 내용 동일', len(sc5) == 22 and len(cps) == 1 and cps[0]['start'] == 810 and cps[0]['dur'] == 630 and cps[0]['start'] + cps[0]['dur'] == 1440 and cps[0]['title'] == '취침', cps)
    undo(pg)
    R.ok('11.11 되돌리기 → 21블록 복원', len(sched(pg)) == 21)
    R.ok('11.98 콘솔 오류 0 (그룹 6b)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # 11c. 엄마·아빠 폰 대시보드(같은 폰 미리보기 = ctx parentLocal)에서도 복사 → 아이 화면에 반영
    ctx, pg, errs = fresh_ctx(pw)
    pg.click('#tabbarInner [data-tab="family"]'); pg.wait_for_timeout(300)
    pg.click('#famPreviewBtn'); pg.wait_for_timeout(350)
    pg.evaluate("""() => { const r=[...document.querySelectorAll('#pList [data-pedit]')].find(e => e.textContent.includes('연산 워밍업')); r.click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(100)
    R.ok('11.12 대시보드 편집 시트에도 복사 버튼', bool(pg.query_selector('#editCopy')) and bool(pg.query_selector('#editDelete')))
    pg.click('#editCopy'); pg.wait_for_timeout(500)
    scp = sched(pg)
    cpp = scp[3] if len(scp) > 3 else None
    R.ok('11.13 대시보드에서 복사 → 아이 폰 일정에 바로 반영(22블록 · 09:05 복사본 · 개념 09:45) · 토스트', len(scp) == 22 and cpp is not None and cpp['start'] == 545 and cpp['id'].startswith('copy') and find_blk(scp, '수학 개념')['start'] == 585 and ('복사' in toast_txt(pg)), (len(scp), cpp, toast_txt(pg)))
    R.ok('11.97 콘솔 오류 0 (그룹 6c)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 12. 앞 일정이 줄면 바로 뒷일정만 시작 당김·길이 흡수(끝 고정), 그 뒤 일정은 그대로 ═══════════
    ctx, pg, errs = fresh_ctx(pw)
    sc0 = sched(pg)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(520)
    # 12.01 연산 워밍업(08:25–09:05 40분)을 ⇕ 손잡이로 위로 20분 줄여 08:25–08:45 20분
    g, d, yrel, t0 = plan_drag(pg, '연산 워밍업', '.len-handle', dy=-30)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down()
    pg.mouse.move(x, y - 15, steps=4); pg.wait_for_timeout(200)
    g_mid = pg.inner_text('#dragGhost')
    pg.mouse.move(x, y - 30, steps=4); pg.wait_for_timeout(250)
    g_end = pg.inner_text('#dragGhost'); pg.screenshot(path=str(SHOTS / 'v2-17-shrink-absorb-preview.png'))
    prev_txt = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('수학 개념')); return b.querySelector('.tl-line2').textContent; }""")
    R.ok('12.01 줄이는 드래그 미리보기: 연산 08:25–08:45 · 20분 · “뒤 일정 흡수 +20분” · 수학 개념 실시간 08:45–10:15 1시간 30분', '08:25 – 08:45' in g_end and '20분' in g_end and '뒤 일정 흡수 +20분' in g_end and '08:45–10:15' in prev_txt and '1시간 30분' in prev_txt, (g_end, prev_txt))
    pg.mouse.up(); pg.wait_for_timeout(420)
    sc1 = sched(pg)
    b_y = find_blk(sc1, '연산 워밍업'); b_c = find_blk(sc1, '수학 개념'); b_w = find_blk(sc1, '물·스트레칭')
    R.ok('12.02 놓은 뒤: 연산 08:25–08:45 20분 · 수학 개념 08:45–10:15 90분(시작만 08:45로 빨라지고 끝 10:15 고정)', b_y['start'] == 505 and b_y['dur'] == 20 and b_c['start'] == 525 and b_c['dur'] == 90 and b_c['start'] + b_c['dur'] == 615, (b_y, b_c))
    same_rest = all(sc1[k]['start'] == sc0[k]['start'] and sc1[k]['dur'] == sc0[k]['dur'] for k in range(4, 21)) and len(sc1) == 21
    R.ok('12.03 물·스트레칭(10:15–10:30) 이하 모든 일정은 그대로(전체 당기지 않음) · 겹침 0', b_w['start'] == 615 and b_w['dur'] == 15 and same_rest and len([1 for a, b in zip(sc1, sc1[1:]) if a['start'] + a['dur'] > b['start']]) == 0, brief(sc1, ['연산 워밍업', '수학 개념', '물·스트레칭', '한문', '취침']))
    R.ok('12.04 길이 변경 Undo 토스트', pg.is_visible('#toast.show') and '길이' in toast_txt(pg), toast_txt(pg))
    undo(pg); sc2 = sched(pg)
    R.ok('12.05 Undo → 원상복구: 연산 40분 · 수학 개념 09:05–10:15 70분', find_blk(sc2, '연산 워밍업')['start'] == 505 and find_blk(sc2, '연산 워밍업')['dur'] == 40 and find_blk(sc2, '수학 개념')['start'] == 545 and find_blk(sc2, '수학 개념')['dur'] == 70, brief(sc2, ['연산 워밍업', '수학 개념']))
    # 12.06 드래그 중 줄였다가 다시 원래대로 늘리면 미리보기 복원(기준 sched0 유지)
    g, d, yrel, t0 = plan_drag(pg, '한문', '.len-handle', dy=-30)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down()
    pg.mouse.move(x, y - 30, steps=5); pg.wait_for_timeout(220)
    g_shr = pg.inner_text('#dragGhost')
    lunch_shr = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('점심')); return b.querySelector('.tl-line2').textContent; }""")
    pg.screenshot(path=str(SHOTS / 'v2-18-shrink-drag-restore-step1.png'))
    pg.mouse.move(x, y, steps=5); pg.wait_for_timeout(220)
    g_back = pg.inner_text('#dragGhost')
    lunch_back = pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('점심')); return b.querySelector('.tl-line2').textContent; }""")
    pg.mouse.up(); pg.wait_for_timeout(400)
    sc3 = sched(pg)
    R.ok('12.06 줄였다 되돌리면 미리보기도 복원: 한문 10분·점심 11:50–13:00 70분 → 제자리로 끌면 한문 30분·점심 12:10–13:00 50분 · 놓아도 변화 없음', ('11:50–13:00' in lunch_shr and '1시간 10분' in lunch_shr and '뒤 일정 흡수' in g_shr) and ('12:10–13:00' in lunch_back and '50분' in lunch_back and '흡수' not in g_back) and sc3 == sc0 and ('길이를 바꿨어요 ·' not in toast_txt(pg)), (g_shr, lunch_shr, g_back, lunch_back, sc3 == sc0, toast_txt(pg)))
    # 12.07 원래 빈틈이 있던 일정(gap>0)은 흡수하지 않음
    pg.evaluate("""() => { const s = HB.getSched(); const b = s.find(x => x.title.includes('수학 개념')); b.dur = 60; HB.saveSched(HB.S.mode, s); HB.switchTab('schedule'); }""")
    pg.wait_for_timeout(500)
    g, d, yrel, t0 = plan_drag(pg, '수학 개념', '.len-handle', dy=-15)  # 60 → 50분, 끝 09:55? (545+50=595)
    pg.mouse.move(g['x'], g['y']); pg.mouse.down(); pg.mouse.move(g['x'], g['y'] - 15, steps=4); pg.wait_for_timeout(220)
    g_gap = pg.inner_text('#dragGhost'); pg.mouse.up(); pg.wait_for_timeout(400)
    sc4 = sched(pg)
    R.ok('12.07 빈틈 10분이 있던 다음 블록(물·스트레칭 10:15)은 흡수·이동 안 함 · 배지도 흡수 아님', find_blk(sc4, '수학 개념')['dur'] == 50 and find_blk(sc4, '물·스트레칭')['start'] == 615 and find_blk(sc4, '물·스트레칭')['dur'] == 15 and '흡수' not in g_gap, (g_gap, brief(sc4, ['수학 개념', '물·스트레칭'])))
    # 원래 일정(sc0)으로 되돌린 뒤 다음 검사 진행
    pg.evaluate('(s) => { HB.saveSched(HB.S.mode, s); HB.switchTab("schedule"); }', sc0)
    pg.wait_for_timeout(500)
    # 12.08 편집 시트에서 길이를 줄여 저장해도 같은 규칙 (ripple 기본 켜짐)
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('연산 워밍업')); b.querySelector('.tl-info').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)
    R.ok('12.08 편집 시트: 뒤 일정 자동 밀기 켜짐 상태', pg.is_checked('#editRipple'))
    for _ in range(4): pg.click('#durMinus')
    pg.wait_for_timeout(100); pg.screenshot(path=str(SHOTS / 'v2-19-edit-shrink-sheet.png'))
    pg.click('#editSave'); pg.wait_for_timeout(450)
    sc5 = sched(pg)
    b_y5 = find_blk(sc5, '연산 워밍업'); b_c5 = find_blk(sc5, '수학 개념'); b_w5 = find_blk(sc5, '물·스트레칭')
    R.ok('12.09 편집 시트에서 40→20분 저장 → 수학 개념 08:45–10:15 90분으로 흡수(끝 고정) · 물 이하 그대로', b_y5['dur'] == 20 and b_c5['start'] == 525 and b_c5['dur'] == 90 and b_w5['start'] == 615 and all(sc5[k]['start'] == sc0[k]['start'] and sc5[k]['dur'] == sc0[k]['dur'] for k in range(4, 21)), (b_y5, b_c5, brief(sc5, ['물·스트레칭', '한문'])))
    undo(pg); sc6 = sched(pg)
    R.ok('12.10 편집 시트 저장 Undo → 연산 40분 · 개념 70분 원복', find_blk(sc6, '연산 워밍업')['dur'] == 40 and find_blk(sc6, '수학 개념')['start'] == 545 and find_blk(sc6, '수학 개념')['dur'] == 70, brief(sc6, ['연산 워밍업', '수학 개념']))
    # 12.11 편집 시트에서 ripple 끄고 줄이면 흡수 없음
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('연산 워밍업')); b.querySelector('.tl-info').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)
    pg.uncheck('#editRipple'); pg.wait_for_timeout(80)
    for _ in range(4): pg.click('#durMinus')
    pg.wait_for_timeout(100); pg.click('#editSave'); pg.wait_for_timeout(450)
    sc7 = sched(pg)
    R.ok('12.12 ripple 끄고 줄이면 흡수 없음: 연산 20분(08:25–08:45) · 수학 개념 09:05–10:15 70분 그대로(빈틈 20분)', find_blk(sc7, '연산 워밍업')['dur'] == 20 and find_blk(sc7, '수학 개념')['start'] == 545 and find_blk(sc7, '수학 개념')['dur'] == 70, brief(sc7, ['연산 워밍업', '수학 개념']))
    undo(pg)
    R.ok('12.99 콘솔 오류 0 (그룹 7 · 줄면 뒤 일정 흡수)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # 12b. 자정 넘는 '취침' 블록 흡수 안전(clamp) + 마지막 블록(다음 없음) 줄이기 — 새 컨텍스트(ripple 기본 켜짐)
    ctx, pg, errs = fresh_ctx(pw)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(520)
    g, d, yrel, t0 = plan_drag(pg, '양치', '.len-handle', dy=-23)   # 30 → 15분: 20:30–20:45, 끝 20:45
    pg.mouse.move(g['x'], g['y']); pg.mouse.down(); pg.mouse.move(g['x'], g['y'] - 23, steps=4); pg.wait_for_timeout(220)
    g_sleep = pg.inner_text('#dragGhost'); pg.mouse.up(); pg.wait_for_timeout(400)
    sc8 = sched(pg)
    bz = find_blk(sc8, '양치'); sl = find_exact(sc8, '취침')
    R.ok('12.13 자정 넘는 취침도 끝(다음 날 07:30=1890) 고정으로 흡수: 양치 20:30–20:45 15분 → 취침 20:45–다음 날 07:30 (645분, 1440 이하)', '뒤 일정 흡수 +15분' in g_sleep and bz['dur'] == 15 and sl['start'] == 1245 and sl['dur'] == 645 and sl['start'] + sl['dur'] == 1890 and sl['dur'] <= 1440, (g_sleep, bz, sl))
    undo(pg)
    # 마지막 블록(다음 없음): 취침 40분으로 세팅 후 ⇕ 로 10분 줄임 → 그냥 30분만
    pg.evaluate("""() => { const s = HB.getSched(); const b = s.find(x => x.title === '취침'); b.dur = 40; HB.saveSched(HB.S.mode, s); HB.switchTab('schedule'); }""")
    pg.wait_for_timeout(500)
    g, d, yrel, t0 = plan_drag(pg, '취침', '.len-handle', dy=-15)
    pg.mouse.move(g['x'], g['y']); pg.mouse.down(); pg.mouse.move(g['x'], g['y'] - 15, steps=4); pg.wait_for_timeout(220)
    g_last = pg.inner_text('#dragGhost'); pg.mouse.up(); pg.wait_for_timeout(400)
    sc9 = sched(pg)
    sl9 = find_exact(sc9, '취침')
    R.ok('12.14 마지막 블록(뒤 블록 없음) ⇕ 줄이기 → 40→30분만 줄고 오류 없음', sl9['start'] == 1260 and sl9['dur'] == 30 and len(sc9) == 21, (g_last, sl9))
    R.ok('12.98 콘솔 오류 0 (그룹 7b)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 10. 정적 파일 버전 확인 ═══════════
    sw = (pathlib.Path('/workspace/work/happystudy/haru-block/sw.js')).read_text(encoding='utf-8')
    R.ok('10.01 sw.js 캐시 이름 haru-block-v2 · 옛 haru-block 캐시 정리 코드 유지', "const CACHE = 'haru-block-v2'" in sw and "indexOf('haru-block') === 0" in sw)
    html = (pathlib.Path('/workspace/work/happystudy/haru-block/index.html')).read_text(encoding='utf-8')
    R.ok('10.02 index.html 에 .tl-top-handle · .tl-move-handle · .gnote 스타일 · drag-ghost.below', all(k in html for k in ['.tl-top-handle{', '.tl-move-handle{', '.drag-ghost .gnote{', '.drag-ghost.below{']))

    p, t = R.summary()
    json.dump({'pass': p, 'total': t, 'results': R.results, 'console_errors': R.errors}, open(str(HERE / 'results-v2.json'), 'w'), ensure_ascii=False, indent=1)
    br.close()
    sys.exit(0 if p == t else 1)
