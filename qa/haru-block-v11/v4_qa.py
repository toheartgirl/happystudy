# -*- coding: utf-8 -*-
"""하루 블록 v4(v2.2) 회귀 — 상시 ↩️ 되돌리기(다단계 스택) · 줄임 토스트 ‘뒤 전체 당기기’ · ⋯ 정리 ‘빈틈 없이 위로 당기기’ 검증 (390×844).
① 실수로 길게 늘려 전체 밀림 → 토스트가 사라진 뒤에도 상시 ↩️ 되돌리기 버튼 → 전체 원상복구
② 늘렸다가 원래 길이로 줄임 → 기본은 바로 뒷 블록만 흡수 → 토스트 [뒤 전체 당기기] → 전체 100% 복귀 (막대 ⇕ · 편집 시트 둘 다)
③ ⋯ 정리 → 빈틈 없이 위로 당기기 + 되돌리기 · 추천 일과 덮어쓰기 Undo
④ v3 핵심 회귀(하단 sticky 액션 바 · 복사본 추가 시트 · 삭제 시 뒤 일정 자동 당기기 · ▲/⠿/⇕ · 뒤로가기)
"""
import sys, json, time, datetime, re, pathlib, shutil, functools, http.server, socketserver, threading
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v11')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
BAR_PX, BAR_MINH = 1.5, 92
APP = pathlib.Path('/workspace/work/happystudy/haru-block')

# ── JS computeLayout / timeAtY 미러(드래그 기대값 계산용) ──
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
    pg.wait_for_timeout(1150)
    return ctx, pg, errs

def sched(pg, mode=None):
    return pg.evaluate('(m) => HB.getSched(m || HB.S.mode)', mode)

def norm(sc):
    return [(b['id'], b['start'], b['dur'], b['title'], b['tag'], b.get('link', ''), b.get('memo', '')) for b in sc]

def block_by_id(sc, bid):
    for b in sc:
        if b['id'] == bid: return b
    return None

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

def toast_txt(pg):
    return pg.inner_text('#toastMsg') if pg.is_visible('#toast.show') else ''

def undo_btn(pg):
    return pg.evaluate("""() => { const b=document.querySelector('#undoBtn'); if (!b) return null;
      const r=b.getBoundingClientRect(); const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
      return { txt: b.textContent.replace(/\\s+/g,' ').trim(), disabled: b.disabled, count: HB.undoCount(),
        hasUndo: b.classList.contains('has-undo'), aria: b.getAttribute('aria-label'),
        x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
        inView: r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth,
        hit: el ? (el === b || b.contains(el)) : false }; }""")

def btn2_state(pg):
    return pg.evaluate("""() => { const b=document.querySelector('#toastAct2'); if (!b) return null; const r=b.getBoundingClientRect();
      return { hidden: b.hidden, txt: b.textContent.trim(), visible: !b.hidden && r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= innerHeight,
        h: Math.round(r.height), w: Math.round(r.width), inX: r.left >= 0 && r.right <= innerWidth }; }""")

def toast_geom(pg):
    return pg.evaluate("""() => { const t=document.querySelector('#toast'); const r=t.getBoundingClientRect();
      const btns=[...t.querySelectorAll('button')].filter(b=>!b.hidden).map(b=>{ const q=b.getBoundingClientRect(); return { txt:b.textContent.trim(), x:Math.round(q.x), y:Math.round(q.y), w:Math.round(q.width), h:Math.round(q.height), right:Math.round(q.right), bottom:Math.round(q.bottom) }; });
      return { cls: t.className, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right), bottom: Math.round(r.bottom), inView: r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, btns }; }""")

def open_card(pg, title, exact=False):
    pg.evaluate("""([t, exact]) => {
      const cs=[...document.querySelectorAll('#schedBody .block-card')];
      const c = cs.find(e => { const x=e.querySelector('.card-title').textContent; return exact ? x.trim() === t : x.includes(t); });
      if (!c) throw new Error('card not found: ' + t);
      c.querySelector('.card-main').click();
    }""", [title, exact])
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(140)

def open_card_id(pg, bid):
    pg.evaluate("""(id) => { const c=document.querySelector('#schedBody .block-card[data-id="' + id + '"]'); if (!c) throw new Error('no card ' + id); c.querySelector('.card-main').click(); }""", bid)
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(140)

def set_start(pg, hm):
    pg.fill('#editStart', hm); pg.dispatch_event('#editStart', 'input'); pg.wait_for_timeout(80)

def sheet_actions_geom(pg):
    return pg.evaluate("""() => {
      const sheet=document.querySelector('#modalRoot .sheet');
      const bar=sheet.querySelector('.sheet-actions');
      const cs=getComputedStyle(bar);
      const btns=[...bar.querySelectorAll('.btn')].map(b=>{
        const r=b.getBoundingClientRect();
        const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
        return { txt: b.textContent.trim(), id: b.id, inView: r.top >= 0 && r.bottom <= window.innerHeight && r.left >= 0 && r.right <= window.innerWidth,
                 hit: el ? (el.closest('.btn') === b) : false };
      });
      return { vh: window.innerHeight, scrollTop: sheet.scrollTop, scrollH: sheet.scrollHeight, clientH: sheet.clientHeight,
        position: cs.position, bottom: cs.bottom, bg: cs.backgroundColor, btns };
    }""")

def copy_sheet_info(pg):
    return pg.evaluate("""() => {
      const q=s=>document.querySelector(s);
      const note=q('#copyNote'); const rect=note?note.getBoundingClientRect():null;
      return { title: q('.sheet-title') ? q('.sheet-title').textContent.trim() : '',
        note: note ? note.textContent.trim() : null,
        noteInView: rect ? (rect.top >= 0 && rect.bottom <= window.innerHeight) : false,
        ripple: q('#editRipple') ? q('#editRipple').checked : null,
        start: q('#editStart') ? q('#editStart').value : null,
        durTxt: q('#editDurTxt') ? q('#editDurTxt').textContent.trim() : null,
        titleVal: q('#editTitle') ? q('#editTitle').value : null,
        btns: [...document.querySelectorAll('#modalRoot .sheet-actions .btn')].map(e=>e.textContent.trim()) };
    }""")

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

def plan_drag(pg, title, cls, target_time=None, dy=None):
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
        return g, d
    return g, d

def drag_bar(pg, title, cls, target_time=None, dy=None, shot=None, shot2=None):
    g, d = plan_drag(pg, title, cls, target_time, dy)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down()
    pg.mouse.move(x, y + d * 0.5, steps=5); pg.wait_for_timeout(200)
    if shot: pg.screenshot(path=str(SHOTS / shot))
    pg.mouse.move(x, y + d, steps=5); pg.wait_for_timeout(220)
    g_end = pg.inner_text('#dragGhost') if pg.evaluate("document.querySelector('#dragGhost').classList.contains('show')") else ''
    if shot2: pg.screenshot(path=str(SHOTS / shot2))
    pg.mouse.up(); pg.wait_for_timeout(420)
    return g_end

with sync_playwright() as pw:
    br = launch(pw)

    # ═══════════ 1. 상시 ‘↩️ 되돌리기’ 버튼 (카드 목록·시간표 막대 상단) ═══════════
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(200)  # v8: 스포트라이트 자동 중앙 스크롤 뒤 툴바 위치에서 확인
    ub0 = undo_btn(pg)
    addg = pg.evaluate("""() => { const a=document.querySelector('#addBtn').getBoundingClientRect(); const s=document.querySelector('#viewSeg').getBoundingClientRect();
      return { add:{x:Math.round(a.x),y:Math.round(a.y),w:Math.round(a.width),h:Math.round(a.height),bottom:Math.round(a.bottom)}, segBottom:Math.round(s.bottom), docW: document.documentElement.scrollWidth, winW: innerWidth }; }""")
    R.ok('1.01 상시 ↩️ 되돌리기 버튼: 카드 목록 상단 툴바 · 라벨 “↩️ 되돌리기” · 비었으면 비활성', ub0 is not None and ub0['txt'] == '↩️ 되돌리기' and ub0['disabled'] is True and ub0['count'] == 0 and ub0['hasUndo'] is False and '되돌릴 내용 없음' in ub0['aria'], ub0)
    R.ok('1.02 버튼 뷰포트 안·높이 44px·＋ 블록 추가와 같은 줄(우측 정렬) · 가로 넘침 없음 (비활성은 pointer-events 통과)', ub0['inView'] and ub0['h'] >= 44 and ub0['y'] == addg['add']['y'] and abs((ub0['x'] + ub0['w']) + 6 - addg['add']['x']) <= 1 and addg['docW'] == addg['winW'] == 390, (ub0, addg))
    pg.screenshot(path=str(SHOTS / 'v4-01-undo-btn-disabled.png'))
    # 시간표 막대 보기에서도 상시 버튼 유지
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(600)
    ub_bar = undo_btn(pg)
    R.ok('1.03 시간표 막대 보기에서도 상시 ↩️ 되돌리기 버튼 그대로 (비활성)', ub_bar is not None and ub_bar['txt'] == '↩️ 되돌리기' and ub_bar['disabled'] is True and ub_bar['inView'], ub_bar)
    pg.screenshot(path=str(SHOTS / 'v4-02-undo-btn-bar-view.png'))

    # ═══════════ 2. ① 실수로 길게 늘림 → 토스트 사라진 뒤 상시 ↩️ 버튼 → 전체 원상복구 ═══════════
    # 연산 워밍업 40분 → 100분 (+60분) ⇕ 길이 드래그 (dy=+90px = +60분)
    g_end = drag_bar(pg, '연산 워밍업', '.len-handle', dy=90)
    sc1 = sched(pg)
    R.ok('2.01 ⇕ 길이 +60분 늘림: 연산 08:25–10:05 100분 · 뒤 일정 전부 +60분(개념 10:05·취침 22:00)', find_blk(sc1, '연산 워밍업')['dur'] == 100 and find_blk(sc1, '수학 개념')['start'] == 605 and find_exact(sc1, '취침')['start'] == 1320 and '뒤 일정 +60분' in g_end, (find_blk(sc1, '연산 워밍업'), find_blk(sc1, '수학 개념'), g_end))
    R.ok('2.02 늘림 토스트: “길이를 바꿨어요 · 연산 워밍업 1시간 40분” + [되돌리기], 두 번째 버튼 없음', toast_txt(pg) == '길이를 바꿨어요 · 연산 워밍업 1시간 40분' and pg.inner_text('#toastAct') == '되돌리기' and btn2_state(pg)['hidden'] is True, (toast_txt(pg), btn2_state(pg)))
    ub1 = undo_btn(pg)
    R.ok('2.03 상시 버튼 활성화 · 1단계 남음(개수 배지 숨김, aria 1단계)', ub1['disabled'] is False and ub1['count'] == 1 and ub1['hasUndo'] is True and '1단계 남음' in ub1['aria'] and ub1['inView'] and ub1['hit'], ub1)
    pg.screenshot(path=str(SHOTS / 'v4-03-undo-btn-enabled.png'))
    # 토스트가 7초 유지되는지: 5.6초 뒤에도 보이고, ~6.3초에도 보이고, ~7.4초 뒤 사라짐
    pg.wait_for_timeout(5600)
    still = pg.is_visible('#toast.show')
    pg.clock.fast_forward(700); pg.wait_for_timeout(150)
    still2 = pg.is_visible('#toast.show')
    pg.clock.fast_forward(1200); pg.wait_for_timeout(150)
    gone = not pg.is_visible('#toast.show')
    R.ok('2.04 토스트 유지시간 약 7초: 5.6초·6.3초 뒤 표시 · 약 7.4초 뒤 사라짐', still and still2 and gone, (still, still2, gone))
    assert not pg.is_visible('#toast.show')
    ub2 = undo_btn(pg)
    R.ok('2.05 토스트가 사라진 뒤에도 상시 ↩️ 버튼은 그대로 보이고 활성', ub2['disabled'] is False and ub2['inView'] and ub2['hit'], ub2)
    pg.click('#undoBtn'); pg.wait_for_timeout(450)
    sc2 = sched(pg)
    R.ok('2.06 토스트 사라진 뒤 상시 ↩️ 버튼 클릭 → 전체 시간표 100% 원상복구(21블록·개념 09:05·취침 21:00)', norm(sc2) == norm(sc0), [b['start'] for b in sc2[:5]])
    R.ok('2.07 되돌리기 토스트 “되돌렸어요 · 길이를 바꿨어요” · 버튼 다시 비활성(count 0)', '되돌렸어요' in toast_txt(pg) and '길이를 바꿨어요' in toast_txt(pg) and undo_btn(pg)['disabled'] is True and undo_btn(pg)['count'] == 0, (toast_txt(pg), undo_btn(pg)))
    pg.screenshot(path=str(SHOTS / 'v4-04-undo-restored.png'))
    R.ok('2.98 콘솔 오류 0 (그룹 1~2)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])

    # ═══════════ 3. ② 늘렸다가 원래 길이로 줄임 → 기본 흡수 → 토스트 [뒤 전체 당기기] → 전체 복귀 ═══════════
    # (a) 막대 ⇕ 길이 드래그
    drag_bar(pg, '연산 워밍업', '.len-handle', dy=90)   # +60 늘림 (100분)
    scL = sched(pg)
    assert find_blk(scL, '연산 워밍업')['dur'] == 100 and find_blk(scL, '수학 개념')['start'] == 605
    g_shr = drag_bar(pg, '연산 워밍업', '.len-handle', dy=-90)  # -60 원래 40분으로
    sc3 = sched(pg)
    ex = find_blk(sc3, '연산 워밍업'); con = find_blk(sc3, '수학 개념'); water = find_blk(sc3, '물·스트레칭')
    R.ok('3.01 늘렸다 원래 길이로 줄임 → 기본 규칙 유지: 연산 40분(08:25–09:05) · 바로 뒤 개념만 시작 당기고 흡수(09:05–11:15 130분, 끝 고정) · 물 이하 +60 그대로',
         ex['start'] == 505 and ex['dur'] == 40 and con['start'] == 545 and con['dur'] == 130 and water['start'] == 675 and find_exact(sc3, '취침')['start'] == 1320 and '뒤 일정 흡수 +60분' in g_shr, (ex, con, water, g_shr))
    b2 = btn2_state(pg)
    R.ok('3.02 줄임 토스트: “길이를 바꿨어요 · 연산 워밍업 40분” · [되돌리기] + [뒤 전체 당기기] 두 버튼 모두 보임', toast_txt(pg) == '길이를 바꿨어요 · 연산 워밍업 40분' and pg.inner_text('#toastAct') == '되돌리기' and b2['hidden'] is False and b2['txt'] == '뒤 전체 당기기' and b2['visible'] and b2['inX'] and b2['h'] >= 38, (toast_txt(pg), b2))
    tg = toast_geom(pg)
    R.ok('3.03 두 버튼 토스트 레이아웃: 화면 밖 넘침 0 · 버튼 2개 뷰포트 안 · 겹침 없음 · “two-act”', tg['inView'] and tg['right'] <= 390 and tg['x'] >= 0 and 'two-act' in tg['cls'] and [x['txt'] for x in tg['btns']] == ['되돌리기', '뒤 전체 당기기'] and tg['btns'][0]['right'] <= tg['btns'][1]['x'], tg)
    pg.screenshot(path=str(SHOTS / 'v4-05-shrink-toast-pull.png'))
    # 토스트 [뒤 전체 당기기] 탭 → 바로 뒷 블록 원래 길이 + 뒤 전체 60분 앞당김 = 늘리기 전과 100% 동일
    pg.click('#toastAct2'); pg.wait_for_timeout(450)
    sc4 = sched(pg)
    R.ok('3.04 [뒤 전체 당기기] → 바로 뒷 블록 개념 09:05–10:15 70분 복귀 · 물 이하 전부 60분 앞당김 · 늘리기 전 원래 시간표와 100% 일치(21블록)',
         norm(sc4) == norm(sc0) and find_blk(sc4, '수학 개념')['dur'] == 70 and find_blk(sc4, '수학 개념')['start'] == 545 and find_blk(sc4, '물·스트레칭')['start'] == 615 and len(sc4) == 21, [b['start'] for b in sc4[:5]])
    R.ok('3.05 당김 토스트 “뒤 일정을 60분 당겼어요 · 바로 뒤 블록도 원래 길이로” + [되돌리기] · 두 번째 버튼 없음', toast_txt(pg) == '뒤 일정을 60분 당겼어요 · 바로 뒤 블록도 원래 길이로' and pg.inner_text('#toastAct') == '되돌리기' and btn2_state(pg)['hidden'] is True, toast_txt(pg))
    pg.screenshot(path=str(SHOTS / 'v4-06-pull-restored.png'))
    R.ok('3.06 당김도 되돌리기 단계로 쌓임: undoCount 3 (늘림·줄임·당김)', pg.evaluate('HB.undoCount()') == 3, pg.evaluate('HB.undoCount()'))
    R.ok('3.07 상시 버튼에 단계 배지 “3” 표시', undo_btn(pg)['count'] == 3 and pg.inner_text('#undoBtn .undo-count').strip() == '3', undo_btn(pg))

    # 다단계 연속 되돌리기: 3 → 2(흡수 상태) → 1(늘린 상태) → 0(원래)
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    scU1 = sched(pg)
    R.ok('3.08 상시 ↩️ 1회 → 당김 직전(흡수) 상태: 개념 130분·취침 22:00', find_blk(scU1, '수학 개념')['dur'] == 130 and find_exact(scU1, '취침')['start'] == 1320 and pg.evaluate('HB.undoCount()') == 2, (find_blk(scU1, '수학 개념'), pg.evaluate('HB.undoCount()')))
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    scU2 = sched(pg)
    R.ok('3.09 상시 ↩️ 2회 → 줄이기 직전(늘린) 상태: 연산 100분·개념 10:05', find_blk(scU2, '연산 워밍업')['dur'] == 100 and find_blk(scU2, '수학 개념')['start'] == 605 and pg.evaluate('HB.undoCount()') == 1, (find_blk(scU2, '연산 워밍업'), find_blk(scU2, '수학 개념')))
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    scU3 = sched(pg)
    R.ok('3.10 상시 ↩️ 3회 → 처음 일정 100% 복원 · count 0 · 버튼 비활성', norm(scU3) == norm(sc0) and pg.evaluate('HB.undoCount()') == 0 and undo_btn(pg)['disabled'] is True, undo_btn(pg))

    # (b) 편집 시트에서 길이 줄임 → 똑같이 [뒤 전체 당기기]
    pg.click('#viewSeg [data-view="cards"]'); pg.wait_for_timeout(500)
    # 연산 워밍업 40 → 70 (+30) 저장 (편집 시트 칩)
    open_card(pg, '연산 워밍업', exact=True)
    pg.click('#durChips [data-dur="70"]'); pg.wait_for_timeout(100)
    pg.click('#editSave'); pg.wait_for_timeout(450)
    scE1 = sched(pg)
    R.ok('3.11 편집 시트로 연산 70분(+30) 저장 → 뒤 +30 밀림(개념 10:05·취침 21:30) · 토스트 [되돌리기]만', find_blk(scE1, '연산 워밍업')['dur'] == 70 and find_blk(scE1, '수학 개념')['start'] == 575 and find_exact(scE1, '취침')['start'] == 1290 and toast_txt(pg) == '일정을 고쳤어요' and btn2_state(pg)['hidden'] is True, (find_blk(scE1, '수학 개념'), toast_txt(pg), btn2_state(pg)))
    # 다시 편집 시트에서 40으로 줄임 → 흡수 + [뒤 전체 당기기]
    open_card(pg, '연산 워밍업', exact=True)
    pg.click('#durChips [data-dur="40"]'); pg.wait_for_timeout(100)
    pg.click('#editSave'); pg.wait_for_timeout(450)
    scE2 = sched(pg)
    b2e = btn2_state(pg)
    R.ok('3.12 편집 시트로 원래 40분으로 줄임 → 기본 흡수: 개념 09:05–11:15 100분·물 이하 +30 그대로 · 토스트 [되돌리기]+[뒤 전체 당기기]',
         find_blk(scE2, '연산 워밍업')['dur'] == 40 and find_blk(scE2, '수학 개념')['start'] == 545 and find_blk(scE2, '수학 개념')['dur'] == 100 and find_blk(scE2, '물·스트레칭')['start'] == 645 and find_exact(scE2, '취침')['start'] == 1290 and pg.inner_text('#toastAct') == '되돌리기' and b2e['hidden'] is False and b2e['txt'] == '뒤 전체 당기기', (find_blk(scE2, '수학 개념'), b2e, toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'v4-07-edit-shrink-toast-pull.png'))
    pg.click('#toastAct2'); pg.wait_for_timeout(450)
    scE3 = sched(pg)
    R.ok('3.13 편집 시트 줄임 뒤 [뒤 전체 당기기] → 개념 70분·물 이하 30분 앞당김 · 원래 시간표와 100% 일치', norm(scE3) == norm(sc0) and find_blk(scE3, '수학 개념')['dur'] == 70 and find_blk(scE3, '수학 개념')['start'] == 545, [b['start'] for b in scE3[:5]])
    R.ok('3.14 편집 시트 경로 당김 토스트 “뒤 일정을 30분 당겼어요 · 바로 뒤 블록도 원래 길이로”', toast_txt(pg) == '뒤 일정을 30분 당겼어요 · 바로 뒤 블록도 원래 길이로', toast_txt(pg))
    # 이전 단계까지 연쇄 되돌리기: 당김 undo → 흡수 → 늘림 → 원래
    pg.click('#toastAct'); pg.wait_for_timeout(350)
    scE4 = sched(pg)
    R.ok('3.15 당김 되돌리기 → 흡수 상태(개념 100분·취침 21:30)', find_blk(scE4, '수학 개념')['dur'] == 100 and find_exact(scE4, '취침')['start'] == 1290, find_blk(scE4, '수학 개념'))
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    scE5 = sched(pg)
    R.ok('3.16 상시 ↩️ → 늘린 상태(연산 70분·개념 10:05)', find_blk(scE5, '연산 워밍업')['dur'] == 70 and find_blk(scE5, '수학 개념')['start'] == 575, find_blk(scE5, '연산 워밍업'))
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    scE6 = sched(pg)
    R.ok('3.17 상시 ↩️ → 원래 시간표 100% 복원', norm(scE6) == norm(sc0), [b['start'] for b in scE6[:5]])
    R.ok('3.98 콘솔 오류 0 (그룹 3)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])

    # ═══════════ 4. ③ ⋯ 정리 → 빈틈 없이 위로 당기기 + 되돌리기 + 추천 일과 덮어쓰기 Undo ═══════════
    # 빈틈 만들기: 물·스트레칭 시작을 10:15 → 10:45 (뒤 일정 ripple +30)
    open_card(pg, '물·스트레칭')
    set_start(pg, '10:45')
    pg.click('#editSave'); pg.wait_for_timeout(450)
    scG = sched(pg)
    R.ok('4.01 빈틈 만들기: 물·스트레칭 10:45(개념 끝 10:15 뒤 빈틈 30분) · 수학 유형 11:00 · 취침 21:30', find_blk(scG, '물·스트레칭')['start'] == 645 and find_blk(scG, '수학 개념')['start'] + find_blk(scG, '수학 개념')['dur'] == 615 and find_blk(scG, '수학 유형')['start'] == 660 and find_exact(scG, '취침')['start'] == 1290, (find_blk(scG, '물·스트레칭'), find_blk(scG, '수학 유형'), find_blk(scG, '취침')))
    n_undo_g = pg.evaluate('HB.undoCount()')
    pg.click('#menuBtn'); pg.wait_for_selector('#menuTighten'); pg.wait_for_timeout(150)
    menu_txt = pg.inner_text('#modalRoot .sheet')
    R.ok('4.02 ⋯ 정리 시트에 “빈틈 없이 위로 당기기” 버튼 · 지금 빈틈 30분 표시 · 첫 시작 07:30 유지 안내', '빈틈 없이 위로 당기기' in menu_txt and '빈틈 30분' in menu_txt and '07:30' in menu_txt and pg.is_visible('#menuTighten'), menu_txt[:160])
    pg.screenshot(path=str(SHOTS / 'v4-08-menu-tighten.png'))
    pg.click('#menuTighten'); pg.wait_for_timeout(500)
    scT = sched(pg)
    R.ok('4.03 빈틈 없이 위로 당기기 → 시트 닫힘 · 첫 블록 07:30 유지 · 빈틈 0 · 원래 시간표 100% 복원(물 10:15·개념 09:05·취침 21:00)',
         (not pg.is_visible('#modalRoot .sheet')) and scT[0]['start'] == 450 and norm(scT) == norm(sc0) and all(a['start'] + a['dur'] <= b['start'] for a, b in zip(scT, scT[1:])), [b['start'] for b in scT[:6]])
    R.ok('4.04 당김 토스트 “빈틈 없이 위로 당겼어요 · 30분 메움” + [되돌리기] · 오류 없음', toast_txt(pg) == '빈틈 없이 위로 당겼어요 · 30분 메움' and pg.inner_text('#toastAct') == '되돌리기' and pg.evaluate('HB.undoCount()') == n_undo_g + 1, (toast_txt(pg), pg.evaluate('HB.undoCount()')))
    pg.screenshot(path=str(SHOTS / 'v4-09-tighten-done.png'))
    pg.click('#toastAct'); pg.wait_for_timeout(400)
    scT2 = sched(pg)
    R.ok('4.05 되돌리기 → 빈틈 상태(물 10:45·수학 유형 11:00) 복원', norm(scT2) == norm(scG), find_blk(scT2, '물·스트레칭'))
    pg.click('#undoBtn'); pg.wait_for_timeout(400)
    R.ok('4.06 상시 ↩️ 다시 → 빈틈 만들기 전 원래 시간표 복원', norm(sched(pg)) == norm(sc0))
    # 빈틈이 없을 때는 아무것도 바뀌지 않고 안내만
    n0 = pg.evaluate('HB.undoCount()')
    pg.click('#menuBtn'); pg.wait_for_selector('#menuTighten'); pg.wait_for_timeout(120)
    R.ok('4.07 ⋯ 정리: 빈틈 0분이면 “사이 빈틈 0분”으로 표시', '빈틈 0분' in pg.inner_text('#modalRoot .sheet'))
    pg.click('#menuTighten'); pg.wait_for_timeout(400)
    R.ok('4.08 빈틈 없을 때 빈틈 없이 위로 당기기 → “이미 빈틈 없이 붙어 있어요” 안내 · 일정·되돌리기 단계 변화 없음', toast_txt(pg) == '이미 빈틈 없이 붙어 있어요' and pg.evaluate('HB.undoCount()') == n0 and norm(sched(pg)) == norm(sc0), (toast_txt(pg), pg.evaluate('HB.undoCount()')))
    # 추천 일과로 덮어쓰기 전 현재 일정이 undoStack에 저장 → 토스트가 사라진 뒤에도 상시 버튼으로 복원
    pg.click('#presetBtn'); pg.wait_for_selector('.preset-card'); pg.wait_for_timeout(120)
    note = pg.inner_text('.privacy-note')
    R.ok('4.09 추천 일과 시트: 상시 ‘↩️ 되돌리기’ 버튼으로 되돌릴 수 있다고 안내', '↩️ 되돌리기' in note, note)
    pg.click('.preset-card[data-preset="standard"]'); pg.wait_for_timeout(450)
    scP = sched(pg)
    R.ok('4.10 표준 집중 불러오기 → 일과 바뀜(21블록 아님) · 토스트 [되돌리기] · undoCount +1', norm(scP) != norm(sc0) and '표준 집중 일과를 불러왔어요' in toast_txt(pg) and pg.evaluate('HB.undoCount()') >= 1, (len(scP), toast_txt(pg)))
    pg.clock.fast_forward(7600); pg.wait_for_timeout(250)
    R.ok('4.11 추천 토스트 사라짐 확인', not pg.is_visible('#toast.show'))
    pg.click('#undoBtn'); pg.wait_for_timeout(450)
    R.ok('4.12 토스트 사라진 뒤 상시 ↩️ → 추천 덮어쓰기 전 일정(올인원 21블록) 100% 복원', norm(sched(pg)) == norm(sc0), [b['title'] for b in sched(pg)[:3]])
    R.ok('4.98 콘솔 오류 0 (그룹 4)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 5. undoStack 최대 20단계 · 연속 되돌리기 ═══════════
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    pg.click('#menuBtn'); pg.wait_for_selector('[data-shift="10"]'); pg.wait_for_timeout(120)
    for i in range(22):
        sel = '[data-shift="10"]' if i % 2 == 0 else '[data-shift="-10"]'
        pg.click('#modalRoot .sheet ' + sel); pg.wait_for_timeout(90)
    cnt = pg.evaluate('HB.undoCount()')
    cb = undo_btn(pg)
    R.ok('5.01 ⋯ 정리 일괄 이동 22회 → undoStack 상한 20단계 유지 · 버튼 배지 “20”', cnt == 20 and cb['count'] == 20 and pg.inner_text('#undoBtn .undo-count').strip() == '20' and cb['disabled'] is False, (cnt, cb))
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / 'v4-10-undo-count-20.png'))
    for i in range(20):
        pg.click('#undoBtn'); pg.wait_for_timeout(120)
    scEnd = sched(pg)
    ubE = undo_btn(pg)
    R.ok('5.02 상시 ↩️ 20연타 → 20단계 모두 소진 · count 0 · 버튼 비활성 · 끝 상태 원래 시간표(07:30) 복원', ubE['count'] == 0 and ubE['disabled'] is True and norm(scEnd) == norm(sc0), (ubE, scEnd[0]['start']))
    pg.click('#undoBtn', force=True); pg.wait_for_timeout(200)
    R.ok('5.03 비활성 버튼은 눌러도 아무 변화 없음(콘솔 오류 0)', norm(sched(pg)) == norm(sc0) and len(errs_clean(errs)) == 0, errs_clean(errs)[:3])

    # [뒤 전체 당기기] 이후에도 상시 버튼으로 한 단계씩 계속 되돌릴 수 있는지: 늘림→줄임→당김→↩️→↩️→↩️
    # (이미 그룹 3에서 확인) + 모드 전환 뒤 다른 모드 일정은 그대로
    pg.click('#modeRow [data-mode="weekend"]'); pg.wait_for_timeout(350)
    wk_before = sched(pg)
    # UI로 일괄 이동: 주말 모드에서 메뉴 열어 +10분
    pg.click('#menuBtn'); pg.wait_for_selector('[data-shift="10"]'); pg.click('#modalRoot .sheet [data-shift="10"]'); pg.wait_for_timeout(150)
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(150)
    wk_shifted = sched(pg)
    R.ok('5.04a 주말 모드 +10분 일괄 이동 → 첫 블록 10분 뒤로', wk_shifted[0]['start'] == wk_before[0]['start'] + 10, (wk_before[0]['start'], wk_shifted[0]['start']))
    pg.click('#modeRow [data-mode="homeschool"]'); pg.wait_for_timeout(300)
    R.ok('5.04 모드 전환: 주말 모드 +10 이동 후 홈스쿨 모드 일정은 그대로(21블록)', len(sched(pg)) == 21 and norm(sched(pg)) == norm(sc0), len(sched(pg)))
    pg.click('#undoBtn'); pg.wait_for_timeout(300)
    pg.click('#modeRow [data-mode="weekend"]'); pg.wait_for_timeout(300)
    R.ok('5.05 다른 모드에서 쌓인 되돌리기 → 그 모드 일정(주말)이 이동 전으로 복원', norm(sched(pg)) == norm(wk_before), (sched(pg)[0]['start'], wk_before[0]['start']))
    R.ok('5.98 콘솔 오류 0 (그룹 5)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 6. v3 핵심 회귀: 하단 sticky 액션 바 · 복사본 추가 시트 · 삭제 시 뒤 일정 자동 당기기 · ▲/⠿/⇕ · 뒤로가기 ═══════════
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    # 하단 sticky 액션 바
    open_card(pg, '연산 워밍업', exact=True)
    sa = sheet_actions_geom(pg)
    R.ok('6.01 편집 시트 하단 액션 바 sticky(취소|복사|삭제|저장) · 스크롤 0에서 4버튼 뷰포트 안·히트 정상', sa['position'] == 'sticky' and sa['bottom'] == '0px' and sa['scrollTop'] == 0 and sa['scrollH'] > sa['clientH'] and [b['txt'] for b in sa['btns']] == ['취소', '복사', '삭제', '저장'] and all(b['inView'] and b['hit'] for b in sa['btns']), sa)
    pg.screenshot(path=str(SHOTS / 'v4-11-edit-sticky.png'))
    # 복사 → 복사본 추가 시트
    pg.click('#editCopy'); pg.wait_for_timeout(400)
    ci = copy_sheet_info(pg)
    R.ok('6.02 복사 → ‘복사본 추가’ 시트(안내 1줄·내용 그대로·시작 09:05·ripple 기본 꺼짐·취소|저장) · 아직 21블록', ci['title'] == '복사본 추가' and ci['note'] == '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' and ci['noteInView'] and ci['ripple'] is False and ci['start'] == '09:05' and ci['titleVal'] == '연산 워밍업' and ci['durTxt'] == '40분' and ci['btns'] == ['취소', '저장'] and len(sched(pg)) == 21, ci)
    pg.screenshot(path=str(SHOTS / 'v4-12-copy-sheet.png'))
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(250)
    R.ok('6.03 복사본 시트 취소 → 변화 없음(21블록)', len(sched(pg)) == 21 and norm(sched(pg)) == norm(sc0))
    # 다시 복사 → ripple 체크 저장 → 09:05 삽입 + 뒤 40분 밀림 + Undo
    open_card(pg, '연산 워밍업', exact=True); pg.click('#editCopy'); pg.wait_for_timeout(350)
    pg.check('#editRipple'); pg.wait_for_timeout(80); pg.click('#editSave'); pg.wait_for_timeout(450)
    sc1 = sched(pg); cp = sc1[3] if len(sc1) > 3 else {}
    R.ok('6.04 ripple 체크 복사 저장 → 09:05 복사본(새 copy id)·개념 09:45·취침 21:40 · 토스트 “블록을 복사했어요” + [되돌리기]만', len(sc1) == 22 and cp.get('start') == 545 and cp.get('dur') == 40 and cp.get('id', '').startswith('copy') and sc1[4]['start'] == 585 and sc1[-1]['start'] == 1300 and '블록을 복사했어요' in toast_txt(pg) and pg.inner_text('#toastAct') == '되돌리기' and btn2_state(pg)['hidden'] is True and pg.evaluate('HB.settings.ripple') is True, (len(sc1), cp, toast_txt(pg)))
    # 복사본 삭제 → 뒤 일정 자동 당기기(40분) → 원래 21블록
    open_card_id(pg, cp.get('id'))
    pg.click('#editDelete'); pg.wait_for_timeout(450)
    sc2 = sched(pg)
    R.ok('6.05 복사본 삭제 → 21블록 · 밀렸던 뒤 일정이 40분 당겨져 원상복구 · “블록을 지우고 뒤 일정을 40분 당겼어요” + [되돌리기]', len(sc2) == 21 and norm(sc2) == norm(sc0) and toast_txt(pg) == '블록을 지우고 뒤 일정을 40분 당겼어요' and pg.inner_text('#toastAct') == '되돌리기' and btn2_state(pg)['hidden'] is True, (len(sc2), toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'v4-13-delete-pulled.png'))
    pg.click('#toastAct'); pg.wait_for_timeout(350)
    R.ok('6.06 삭제 되돌리기 → 22블록 복원(개념 09:45)', len(sched(pg)) == 22 and sched(pg)[4]['start'] == 585)
    pg.click('#undoBtn'); pg.wait_for_timeout(300)
    R.ok('6.07 상시 ↩️ → 복사 전 21블록 원상복구', norm(sched(pg)) == norm(sc0))
    # 막대 보기 손잡이 3종 · ⠿ 이동 · ▲ 시작 당기기 · ⇕ 흡수
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(600)
    R.ok('6.08 막대 힌트 “▲ 시작 · ⠿ 이동 · ⇕ 길이” · 손잡이 3종 21개씩 · 상시 ↩️ 버튼 유지', pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이' and pg.eval_on_selector_all('.tl-top-handle', 'e => e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e => e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e => e.length') == 21 and undo_btn(pg)['inView'], pg.inner_text('.bar-hint'))
    pg.screenshot(path=str(SHOTS / 'v4-14-bar-handles.png'))
    bid = find_blk(sc0, '방 정리')['id']
    g_end = drag_bar(pg, '방 정리', '.tl-move-handle', target_time=515)
    scM = sched(pg); mv = block_by_id(scM, bid)
    R.ok('6.09 ⠿ 이동(방 정리→08:35) ripple: 연산 08:30·개념 09:30 · 배지 “뒤 일정 +25분” · “옮겼어요” 토스트', mv['start'] == 515 and mv['dur'] == 15 and find_blk(scM, '연산 워밍업')['start'] == 530 and find_blk(scM, '수학 개념')['start'] == 570 and '뒤 일정 +25분' in g_end and '옮겼어요' in toast_txt(pg), (mv, g_end, toast_txt(pg)))
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    R.ok('6.10 ⠿ 이동 상시 ↩️ 되돌리기 → 원복', norm(sched(pg)) == norm(sc0), [b['start'] for b in sched(pg)[:4]])
    g_end = drag_bar(pg, '연산 워밍업', '.tl-top-handle', target_time=490)
    scA = sched(pg)
    R.ok('6.11 ▲ 시작 당기기: 연산 08:10–09:05 55분 · 기상 07:15·방 정리 07:55 함께 위로 · 배지 “앞 일정 함께 -15분”', find_blk(scA, '연산 워밍업')['start'] == 490 and find_blk(scA, '연산 워밍업')['dur'] == 55 and find_blk(scA, '기상')['start'] == 435 and find_blk(scA, '방 정리')['start'] == 475 and '앞 일정 함께 -15분' in g_end, (find_blk(scA, '연산 워밍업'), g_end))
    pg.click('#undoBtn'); pg.wait_for_timeout(350)
    R.ok('6.12 ▲ 시작 상시 ↩️ 되돌리기 → 원복', norm(sched(pg)) == norm(sc0))
    # ⇕ 줄임 흡수(기존 규칙) + [뒤 전체 당기기] 동시 표시 + 되돌리기
    g, d = plan_drag(pg, '연산 워밍업', '.len-handle', dy=-30)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x, y - 30, steps=5); pg.wait_for_timeout(240)
    g_shr = pg.inner_text('#dragGhost'); pg.mouse.up(); pg.wait_for_timeout(420)
    scS = sched(pg)
    R.ok('6.13 ⇕ 길이 -20분 줄임 → 바로 뒷 블록만 흡수(개념 08:45–10:15 90분·끝 고정) · 물 이하 그대로 · “뒤 일정 흡수 +20분” · 토스트 [되돌리기]+[뒤 전체 당기기]', find_blk(scS, '연산 워밍업')['dur'] == 20 and find_blk(scS, '수학 개념')['start'] == 525 and find_blk(scS, '수학 개념')['dur'] == 90 and find_blk(scS, '물·스트레칭')['start'] == 615 and all(scS[k]['start'] == sc0[k]['start'] and scS[k]['dur'] == sc0[k]['dur'] for k in range(4, 21)) and '뒤 일정 흡수 +20분' in g_shr and btn2_state(pg)['hidden'] is False and btn2_state(pg)['txt'] == '뒤 전체 당기기', (find_blk(scS, '연산 워밍업'), find_blk(scS, '수학 개념'), g_shr))
    pg.click('#toastAct'); pg.wait_for_timeout(350)
    R.ok('6.14 흡수 되돌리기 → 연산 40분·개념 70분 원복', norm(sched(pg)) == norm(sc0), [b['start'] for b in sched(pg)[:4]])
    # 뒤로가기: 막대 보기 → 카드 목록
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('6.15 뒤로가기: 막대 보기 → 카드 목록 복귀 · 앱 유지(21카드)', pg.evaluate('HB.S.view') == 'cards' and pg.evaluate('HB.S.tab') == 'schedule' and pg.eval_on_selector_all('#schedBody .block-card', 'e=>e.length') == 21 and pg.evaluate('HB.navState().depth') == 1, pg.evaluate('HB.navState()'))
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('6.16 뒤로가기: 타이머 탭 → 일정 탭 복귀', pg.evaluate('HB.S.tab') == 'schedule' and pg.evaluate('HB.navState().layers') == 0, pg.evaluate('HB.navState()'))
    pg.wait_for_timeout(600)
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('6.17 루트 뒤로가기 → “한 번 더 누르면 종료돼요” 토스트 · 앱 유지', '한 번 더 누르면 종료돼요' in pg.inner_text('#toastMsg') and pg.is_visible('#toast.show') and pg.evaluate('HB.S.tab') == 'schedule', pg.inner_text('#toastMsg'))
    R.ok('6.98 콘솔 오류 0 (그룹 6)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 7. 정적 파일 확인 ═══════════
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    R.ok('7.01 sw.js: CACHE haru-block-v11 · 2초 타임아웃 · CODE_KEYS · 옛 haru-block 캐시 정리 · networkFirst no-store 유지', "const CACHE = 'haru-block-v11'" in sw and 'NET_TIMEOUT = 2000' in sw and "BASE + 'app.js'" in sw and "BASE + 'phrases.js'" in sw and "BASE + 'index.html'" in sw and "indexOf('haru-block') === 0" in sw and 'function networkFirst' in sw and "cache: 'no-store'" in sw, '')
    R.ok('7.02 sw.js: 폰트·아이콘·peerjs 캐시 우선 분기 유지', '캐시 먼저 주고, 뒤에서 갱신' in sw and 'caches.match(req).then((hit)' in sw)
    html = (APP / 'index.html').read_text(encoding='utf-8')
    R.ok('7.03 index.html: #toastAct2 버튼 · .view-tools/.undo-btn/.undo-count 스타일 · .toast.two-act 스타일 · sticky 액션 바 유지', 'id="toastAct2"' in html and '.view-tools{' in html and '.undo-btn{' in html and '.undo-count{' in html and '.toast.two-act{' in html and '.edit-sheet .sheet-actions{position:sticky;bottom:0' in html)
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    R.ok('7.04 app.js: HB.version 2.9 · undoStack(UNDO_MAX 20) · pullAllAfterAbsorb · packBlocksTight · “뒤 전체 당기기” · “빈틈 없이 위로 당기기” · undoToast 7000', "version: '2.9'" in appjs and 'UNDO_MAX = 20' in appjs and 'var undoStack = []' in appjs and 'function pullAllAfterAbsorb' in appjs and 'function packBlocksTight' in appjs and "label: '뒤 전체 당기기'" in appjs and '빈틈 없이 위로 당기기' in appjs and "toast(msg, '되돌리기', doUndo, 7000" in appjs, '')
    R.ok('7.05 app.js: v3 기능 문구 유지(simulateDeletePull · 복사본 추가 · 복사한 일정이에요)', 'function simulateDeletePull' in appjs and '블록을 지우고 뒤 일정을 ' in appjs and "'복사본 추가'" in appjs and '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' in appjs)

    p, t = R.summary()
    json.dump({'pass': p, 'total': t, 'results': R.results, 'console_errors': R.errors}, open(str(HERE / 'results-v4.json'), 'w'), ensure_ascii=False, indent=1)
    try: br.close()
    except Exception: pass
    httpd.shutdown()
    sys.exit(0 if p == t else 1)
