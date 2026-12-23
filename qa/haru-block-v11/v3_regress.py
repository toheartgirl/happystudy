# -*- coding: utf-8 -*-
"""하루 블록 v3(v2.1) — 복사 UX 개선(복사본 추가 시트) · 삭제 시 뒤 일정 자동 당기기 · 편집 시트 하단 액션 바 고정 · SW 네트워크 우선 검증 (390×844)."""
import sys, json, time, datetime, re, pathlib, shutil, functools, http.server, socketserver, threading
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v11')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
BAR_PX, BAR_MINH = 1.5, 92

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

def goto_fixed(br, h=9, mi=10, init_script=''):
    ctx, pg, errs = new_page(br, init_script=init_script)
    pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, h, mi, 0, tzinfo=KST))
    goto_retry(pg, URL)
    wait_ready(pg)
    pg.wait_for_timeout(150)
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

def undo(pg):
    pg.click('#toastAct'); pg.wait_for_timeout(350)

def open_card(pg, title, exact=False):
    pg.evaluate("""([t, exact]) => {
      const cs=[...document.querySelectorAll('#schedBody .block-card')];
      const c = cs.find(e => { const x=e.querySelector('.card-title').textContent; return exact ? x.trim() === t : x.includes(t); });
      if (!c) throw new Error('card not found: ' + t);
      c.querySelector('.card-main').click();
    }""", [title, exact])
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)

def open_card_id(pg, bid):
    pg.evaluate("""(id) => { const c=document.querySelector('#schedBody .block-card[data-id="' + id + '"]'); if (!c) throw new Error('no card ' + id); c.querySelector('.card-main').click(); }""", bid)
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)

def sheet_actions_geom(pg):
    return pg.evaluate("""() => {
      const sheet=document.querySelector('#modalRoot .sheet');
      const bar=sheet.querySelector('.sheet-actions');
      const cs=getComputedStyle(bar);
      const btns=[...bar.querySelectorAll('.btn')].map(b=>{
        const r=b.getBoundingClientRect();
        const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
        return { txt: b.textContent.trim(), id: b.id, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
                 bottom: Math.round(r.bottom), inView: r.top >= 0 && r.bottom <= window.innerHeight && r.left >= 0 && r.right <= window.innerWidth,
                 hit: el ? (el.closest('.btn') === b) : false };
      });
      const b=bar.getBoundingClientRect();
      return { vh: window.innerHeight, scrollTop: sheet.scrollTop, scrollH: sheet.scrollHeight, clientH: sheet.clientHeight,
        position: cs.position, bottom: cs.bottom, bg: cs.backgroundColor, bar: {top:Math.round(b.top), bottom:Math.round(b.bottom), h:Math.round(b.height)},
        btns };
    }""")

def copy_sheet_info(pg):
    return pg.evaluate("""() => {
      const q=s=>document.querySelector(s);
      const note=q('#copyNote'); const rect=note?note.getBoundingClientRect():null;
      return { open: !!q('#modalRoot .sheet'), title: q('.sheet-title') ? q('.sheet-title').textContent.trim() : '',
        note: note ? note.textContent.trim() : null,
        noteTop: rect ? Math.round(rect.top) : null, noteBottom: rect ? Math.round(rect.bottom) : null,
        noteInView: rect ? (rect.top >= 0 && rect.bottom <= window.innerHeight) : false,
        ripple: q('#editRipple') ? q('#editRipple').checked : null,
        start: q('#editStart') ? q('#editStart').value : null,
        durTxt: q('#editDurTxt') ? q('#editDurTxt').textContent.trim() : null,
        titleVal: q('#editTitle') ? q('#editTitle').value : null,
        tagActive: q('#tagGrid .tag-pick.active') ? q('#tagGrid .tag-pick.active').dataset.tagpick : null,
        link: q('#editLink') ? q('#editLink').value : null,
        memo: q('#editMemo') ? q('#editMemo').value : null,
        hasCopyBtn: !!q('#editCopy'), hasDeleteBtn: !!q('#editDelete'),
        btns: [...document.querySelectorAll('#modalRoot .sheet-actions .btn')].map(e=>e.textContent.trim()),
        scrollTop: q('#modalRoot .sheet').scrollTop };
    }""")

def set_start(pg, hm):
    pg.fill('#editStart', hm); pg.dispatch_event('#editStart', 'input'); pg.wait_for_timeout(80)

# ── 막대 드래그 도우미 (v2 회귀) ──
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
    pg.mouse.up(); pg.wait_for_timeout(400)
    return g_end

STUB = r"""
(function(){
  function Emit(){ this._h = {}; }
  Emit.prototype.on = function(ev, fn){ (this._h[ev] = this._h[ev] || []).push(fn); };
  Emit.prototype.emit = function(ev, a){ var l = this._h[ev] || []; for (var i = 0; i < l.length; i++) { try { l[i](a); } catch (e) { window.__peerErr = String(e && e.stack || e); } } };
  function Conn(pid){ this.peer = pid; this.open = false; this._h = {}; }
  Conn.prototype.on = Emit.prototype.on; Conn.prototype.emit = Emit.prototype.emit;
  Conn.prototype.send = function(m){ (window.__peerSent = window.__peerSent || []).push(JSON.parse(JSON.stringify(m))); };
  Conn.prototype.close = function(){ if (this.open) { this.open = false; this.emit('close'); } };
  function StubPeer(id, opts){
    this.id = id || ('guest-' + Math.random().toString(36).slice(2, 8));
    this._h = {}; this.conn = null; window.__lastPeer = this;
    var self = this;
    setTimeout(function(){ self.emit('open', self.id); }, 30);
  }
  StubPeer.prototype.on = Emit.prototype.on; StubPeer.prototype.emit = Emit.prototype.emit;
  StubPeer.prototype.connect = function(pid){
    window.__peerConnectTo = pid; var c = new Conn(pid); this.conn = c;
    setTimeout(function(){ c.open = true; c.emit('open'); }, 40); return c;
  };
  StubPeer.prototype.destroy = function(){ window.__peerDestroyed = (window.__peerDestroyed || 0) + 1; };
  StubPeer.prototype.reconnect = function(){};
  window.Peer = StubPeer;
  window.__peerIncoming = function(){
    var p = window.__lastPeer; if (!p) return false;
    var c = new Conn('kid'); p.conn = c; p.emit('connection', c);
    setTimeout(function(){ c.open = true; c.emit('open'); }, 30);
    return true;
  };
  window.__peerDeliver = function(msg){
    var p = window.__lastPeer; if (p && p.conn && p.conn.open) { p.conn.emit('data', msg); return true; }
    return false;
  };
  window.__drain = function(){ var a = (window.__peerSent || []).slice(0); window.__peerSent.length = 0; return a; };
})();
"""

def pump(pages, rounds=10, wait=0.12):
    for _ in range(rounds):
        for i, pg in enumerate(pages):
            try: msgs = pg.evaluate('window.__drain ? window.__drain() : []')
            except Exception: msgs = []
            for m in msgs:
                try: pages[1 - i].evaluate('(m) => window.__peerDeliver ? window.__peerDeliver(m) : false', m)
                except Exception: pass
        time.sleep(wait)

MEDIA_ARGS = []
br = None
def launch_retry(pw, tries=14):
    last = None
    for i in range(tries):
        try: return launch(pw, MEDIA_ARGS, tries=2)
        except Exception as e:
            last = e; print('  (launch retry %d: %s)' % (i, str(e).splitlines()[0][:70])); time.sleep(2.5)
    raise last

with sync_playwright() as pw:
    br = launch_retry(pw)

    # ═══════════ 1. 편집 시트 하단 액션 바 고정 (sticky · 스크롤 없이 바로 누름) ═══════════
    ctx, pg, errs = goto_clock(br)
    open_card(pg, '연산 워밍업')
    g = sheet_actions_geom(pg)
    R.ok('1.01 .sheet-actions position sticky · bottom 0px · 불투명 배경 · .edit-sheet padding-bottom 0', g['position'] == 'sticky' and g['bottom'] == '0px' and re.match(r'rgb\(', g['bg']) and g['bg'] != 'rgba(0, 0, 0, 0)', g)
    R.ok('1.02 편집 시트 하단 버튼 순서: 취소 | 복사 | 삭제 | 저장', [b['txt'] for b in g['btns']] == ['취소', '복사', '삭제', '저장'] and g['btns'][1]['id'] == 'editCopy' and g['btns'][2]['id'] == 'editDelete' and g['btns'][3]['id'] == 'editSave', g['btns'])
    R.ok('1.03 스크롤 없이(맨 위 scrollTop=0) 4버튼 모두 뷰포트 안 · 손가락 중심 히트 정상(가려짐 없음)', g['scrollTop'] == 0 and g['scrollH'] > g['clientH'] and all(b['inView'] and b['hit'] and b['h'] >= 44 for b in g['btns']), g)
    pg.screenshot(path=str(SHOTS / 'v3-01-edit-sticky-top.png'))
    # 맨 아래로 스크롤해도 버튼 고정 · 마지막 입력칸(메모)이 버튼 뒤로 가리지 않음
    pg.evaluate("document.querySelector('#modalRoot .sheet').scrollTop = 99999"); pg.wait_for_timeout(260)
    gb = sheet_actions_geom(pg)
    memo_r = pg.evaluate("""() => { const m=document.querySelector('#editMemo').getBoundingClientRect(); const b=document.querySelector('#modalRoot .sheet-actions').getBoundingClientRect(); return { memoBottom: Math.round(m.bottom), barTop: Math.round(b.top), inView: m.top >= 0 && m.bottom <= innerHeight }; }""")
    R.ok('1.04 맨 아래 스크롤: 버튼 고정 유지 · 메모 입력칸이 액션 바 위에 온전히 보임(겹침 없음)', gb['scrollTop'] > 0 and all(b['inView'] and b['hit'] for b in gb['btns']) and memo_r['memoBottom'] <= memo_r['barTop'] + 1 and memo_r['inView'], (gb, memo_r))
    pg.screenshot(path=str(SHOTS / 'v3-02-edit-sticky-bottom.png'))
    R.ok('1.05 콘솔 오류 0 (그룹 1)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # 짧은 화면(360×640)에서도 스크롤 없이 버튼 4개 바로 보이는지
    ctx, pg, errs = new_page(br, width=360, height=640, mobile=True)
    pg.clock.install(time=datetime.datetime(2026, 12, 22, 9, 10, 0, tzinfo=KST))
    goto_retry(pg, URL); wait_ready(pg); pg.wait_for_timeout(400)
    open_card(pg, '연산 워밍업')
    gs = sheet_actions_geom(pg)
    R.ok('1.06 짧은 화면 360×640 에서도 scrollTop=0 상태로 4버튼 모두 뷰포트 안·히트 정상', gs['scrollTop'] == 0 and all(b['inView'] and b['hit'] for b in gs['btns']), gs)
    pg.screenshot(path=str(SHOTS / 'v3-03-edit-sticky-short-360x640.png'))
    R.ok('1.07 콘솔 오류 0 (그룹 1b)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 2. 복사 UX: 복사 → '복사본 추가' 시트(기본 꺼짐·내용 그대로) → 시간 바꿔 저장/취소 ═══════════
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg); orig = find_blk(sc0, '연산 워밍업'); oid = orig['id']
    open_card(pg, '연산 워밍업')
    pg.click('#editCopy'); pg.wait_for_timeout(450)
    sc1 = sched(pg)
    R.ok('2.01 복사 탭 직후: 일정은 그대로(21블록·변화 0) · 바로 꽂아 넣지 않음', len(sc1) == 21 and norm(sc1) == norm(sc0), (len(sc1), [b['start'] for b in sc1[:5]]))
    ci = copy_sheet_info(pg)
    R.ok('2.02 복사본 추가 시트 열림: 제목 “복사본 추가” · 안내 1줄 “복사한 일정이에요 — 원하는 시간을 골라 저장하세요” 상단 표시', ci['open'] and ci['title'] == '복사본 추가' and ci['note'] == '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' and ci['noteInView'] and ci['noteTop'] < 260, ci)
    R.ok('2.03 제목·시작(09:05)·길이(40분)·태그(수학)·링크·메모가 원본 내용 그대로 채워짐', ci['titleVal'] == orig['title'] and ci['start'] == '09:05' and ci['durTxt'] == '40분' and ci['tagActive'] == orig['tag'] and ci['link'] == orig['link'] and ci['memo'] == orig['memo'], ci)
    R.ok('2.04 뒤 일정 자동 밀기 기본 꺼짐(unchecked) — 전역 설정(True)은 유지', ci['ripple'] is False and pg.evaluate('HB.settings.ripple') is True, (ci['ripple'], pg.evaluate('HB.settings.ripple')))
    csg = sheet_actions_geom(pg)
    R.ok('2.05 복사본 시트 버튼은 [취소, 저장]뿐(복사·삭제 없음) · 스크롤 없이 바로 보임 · 안내문 상단', ci['btns'] == ['취소', '저장'] and not ci['hasCopyBtn'] and not ci['hasDeleteBtn'] and all(b['inView'] and b['hit'] for b in csg['btns']), (ci['btns'], csg['btns']))
    pg.screenshot(path=str(SHOTS / 'v3-04-copy-sheet.png'))
    # 시간을 10:00으로 바꿔 저장 (ripple 꺼진 기본 상태)
    set_start(pg, '10:00')
    pg.screenshot(path=str(SHOTS / 'v3-04b-copy-sheet-time-changed.png'))
    pg.click('#editSave'); pg.wait_for_timeout(500)
    sc2 = sched(pg)
    cps = [b for b in sc2 if b['id'].startswith('copy')]
    cp = cps[0] if len(cps) == 1 else None
    R.ok('2.06 시간 바꿔 저장 → 10:00에 복사본 추가(22블록, 새 copy id) · 원본 연산 워밍업 그대로', len(sc2) == 22 and cp is not None and cp['start'] == 600 and cp['dur'] == 40 and cp['title'] == orig['title'] and cp['tag'] == orig['tag'] and cp['link'] == orig['link'] and cp['memo'] == orig['memo'] and cp['id'] != oid and find_blk(sc2, '연산 워밍업')['start'] == 505, (len(sc2), cp))
    # 원래 있던 21개 블록은 시작·길이 모두 그대로 (뒤 일정 안 밀림)
    keep = [b for b in sc2 if b['id'] != cp['id']] if cp else []
    R.ok('2.07 뒤 일정 안 밀림: 기존 21블록 전부 id/start/dur 그대로 · 10:00 자리(개념 뒤·물 앞)에 정렬 삽입', cp is not None and norm(keep) == norm(sc0) and sc2.index(cp) == 4 and sc2[3]['start'] == 545 and sc2[5]['title'].startswith('물·스트레칭'), ([b['start'] for b in sc2[:7]], keep == sc0))
    R.ok('2.08 복사 저장 토스트 “블록을 복사했어요” + [되돌리기] · 시트 닫힘 · 전역 ripple 설정 그대로 True', (not pg.is_visible('#modalRoot .sheet')) and '블록을 복사했어요' in toast_txt(pg) and pg.is_visible('#toastAct') and pg.inner_text('#toastAct') == '되돌리기' and pg.evaluate('HB.settings.ripple') is True, (toast_txt(pg), pg.evaluate('HB.settings.ripple')))
    pg.screenshot(path=str(SHOTS / 'v3-05-copy-saved-off.png'))
    undo(pg)
    sc3 = sched(pg)
    R.ok('2.09 되돌리기 → 복사 전 21블록 원상복구', len(sc3) == 21 and norm(sc3) == norm(sc0), len(sc3))
    R.ok('2.10 되돌리기 후 토스트 “되돌렸어요 · 블록을 복사했어요”', '되돌렸어요' in toast_txt(pg) and '복사' in toast_txt(pg), toast_txt(pg))
    # 취소 → 아무것도 변하지 않음
    open_card(pg, '연산 워밍업'); pg.click('#editCopy'); pg.wait_for_timeout(320)
    R.ok('2.11 다시 복사 → 복사본 시트(내용 그대로)', copy_sheet_info(pg)['title'] == '복사본 추가' and len(sched(pg)) == 21)
    t_before = toast_txt(pg)
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(320)
    R.ok('2.12 취소 → 시트 닫힘 · 일정 21블록 변화 없음 · 새 토스트 없음(취소로 아무것도 변하지 않음)', (not pg.is_visible('#modalRoot .sheet')) and norm(sched(pg)) == norm(sc0) and toast_txt(pg) == t_before, (toast_txt(pg), t_before, len(sched(pg))))
    # 뒤로가기 → 복사본 시트만 닫히고 변화 없음 (레이어 스택 유지)
    open_card(pg, '연산 워밍업'); pg.click('#editCopy'); pg.wait_for_timeout(320)
    nav = pg.evaluate('HB.navState()')
    R.ok('2.13 복사본 시트로 바뀌어도 히스토리 겹은 그대로(layers 1 · depth 2)', nav['modals'] == 1 and nav['layers'] == 1 and nav['depth'] == 2, nav)
    pg.evaluate('history.back()'); pg.wait_for_timeout(450)
    R.ok('2.14 복사본 시트에서 뒤로가기 → 시트 닫힘 · 일정 변화 없음 · 앱 유지', (not pg.is_visible('#modalRoot .sheet')) and norm(sched(pg)) == norm(sc0) and pg.evaluate('HB.S.tab') == 'schedule' and pg.evaluate('HB.navState().depth') == 1, pg.evaluate('HB.navState()'))
    # 24:00 클램프: 취침(21:00–다음 날 07:30 630분) 복사 → 시작 13:30 (끝 24:00)
    open_card(pg, '취침', exact=True); pg.click('#editCopy'); pg.wait_for_timeout(350)
    ci2 = copy_sheet_info(pg)
    R.ok('2.15 24:00 클램프: 취침 복사본 시트 시작 13:30 · 길이 10시간 30분', ci2['start'] == '13:30' and ci2['durTxt'] == '10시간 30분' and ci2['titleVal'] == '취침', ci2)
    pg.click('#editSave'); pg.wait_for_timeout(450)
    sc4 = sched(pg); cps4 = [b for b in sc4 if b['id'].startswith('copy')]
    R.ok('2.16 취침 복사 저장 → 시작 810(13:30) · 끝 1440(24:00) · ripple 기본 꺼짐이라 다른 일정 안 밀림', len(sc4) == 22 and len(cps4) == 1 and cps4[0]['start'] == 810 and cps4[0]['dur'] == 630 and cps4[0]['start'] + cps4[0]['dur'] == 1440 and [b for b in sc4 if not b['id'].startswith('copy')] == sc0, cps4)
    undo(pg)
    R.ok('2.17 되돌리기 → 21블록 복원', len(sched(pg)) == 21)
    R.ok('2.98 콘솔 오류 0 (그룹 2)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 3. 복사(ripple 체크) → 바로 뒤 삽입·뒤 일정 밀림 → 복사본 삭제 → 뒤 일정 자동 복귀 & Undo ═══════════
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    open_card(pg, '연산 워밍업'); pg.click('#editCopy'); pg.wait_for_timeout(350)
    ci = copy_sheet_info(pg)
    R.ok('3.01 복사본 시트: 기본 시작 09:05 · ripple 꺼짐 상태 확인', ci['start'] == '09:05' and ci['ripple'] is False, ci)
    pg.check('#editRipple'); pg.wait_for_timeout(100)
    R.ok('3.02 복사본 시트에서 “뒤 일정 자동 밀기” 체크', pg.is_checked('#editRipple') and pg.evaluate('HB.settings.ripple') is True)
    pg.click('#editSave'); pg.wait_for_timeout(500)
    sc1 = sched(pg); cps = [b for b in sc1 if b['id'].startswith('copy')]
    cp = cps[0] if len(cps) == 1 else None
    R.ok('3.03 ripple 체크 저장 → 바로 뒤 09:05에 복사본 삽입 · 연산 워밍업 내용 그대로 · 새 copy id', len(sc1) == 22 and cp is not None and cp['start'] == 545 and cp['dur'] == 40 and cp['title'] == '연산 워밍업' and cp['id'] != find_blk(sc0, '연산 워밍업')['id'] and sc1.index(cp) == 3, (len(sc1), cp))
    R.ok('3.04 뒤 일정 40분 밀림: 수학 개념 09:05→09:45 · 양치 20:30→21:10 · 취침 21:00→21:40 · 겹침 0', find_blk(sc1, '수학 개념')['start'] == 585 and find_blk(sc1, '양치')['start'] == 1270 and find_exact(sc1, '취침')['start'] == 1300 and len([1 for a, b in zip(sc1, sc1[1:]) if a['start'] + a['dur'] > b['start']]) == 0, ([b['start'] for b in sc1[:6]], sc1[-1]))
    R.ok('3.05 복사 저장 토스트 “블록을 복사했어요” + [되돌리기]', '블록을 복사했어요' in toast_txt(pg) and pg.is_visible('#toastAct') and pg.inner_text('#toastAct') == '되돌리기', toast_txt(pg))
    pg.screenshot(path=str(SHOTS / 'v3-06-copy-ripple-pushed.png'))
    # 복사본 편집 시트 열기 → 삭제
    open_card_id(pg, cp['id'])
    R.ok('3.06 복사본 편집 시트: “일정 편집” · 삭제 버튼 있음 · 제목 연산 워밍업', pg.inner_text('.sheet-title').strip() == '일정 편집' and bool(pg.query_selector('#editDelete')) and pg.input_value('#editTitle') == '연산 워밍업')
    R.ok('3.07 복사본 시트 히스토리 레이어 1(depth 2) · ripple 체크 켜짐', pg.evaluate("HB.navState().layers") == 1 and pg.is_checked('#editRipple'))
    pg.click('#editDelete'); pg.wait_for_timeout(500)
    sc2 = sched(pg)
    R.ok('3.08 복사본 삭제 → 21블록 · 밀려 내려갔던 뒤 일정이 삭제된 40분만큼 위로 복귀(개념 09:05·양치 20:30·취침 21:00)', len(sc2) == 21 and norm(sc2) == norm(sc0), (len(sc2), [b['start'] for b in sc2[:6]], sc2[-1]['start']))
    R.ok('3.09 삭제 토스트 “블록을 지우고 뒤 일정을 40분 당겼어요” + [되돌리기]', toast_txt(pg) == '블록을 지우고 뒤 일정을 40분 당겼어요' and pg.is_visible('#toastAct') and pg.inner_text('#toastAct') == '되돌리기', toast_txt(pg))
    pg.screenshot(path=str(SHOTS / 'v3-07-delete-pulled.png'))
    R.ok('3.10 삭제 후 겹침 0 · 시트 닫힘', len([1 for a, b in zip(sc2, sc2[1:]) if a['start'] + a['dur'] > b['start']]) == 0 and (not pg.is_visible('#modalRoot .sheet')))
    undo(pg); sc3 = sched(pg)
    R.ok('3.11 되돌리기 → 삭제 전 22블록(복사본 09:05·개념 09:45·취침 21:40) 그대로 복원', len(sc3) == 22 and norm(sc3) == norm(sc1), (len(sc3), [b['start'] for b in sc3[:6]]))
    R.ok('3.12 토스트 “되돌렸어요 · 블록을 지우고 뒤 일정을 40분 당겼어요”', '되돌렸어요' in toast_txt(pg) and '40분 당겼어요' in toast_txt(pg), toast_txt(pg))
    R.ok('3.98 콘솔 오류 0 (그룹 3)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 4. 삭제 시 뒤 일정 당기기 규칙 변형 (ripple OFF / 빈틈 / 마지막 / 0·겹침 클램프) ═══════════
    # 4a. ripple OFF → 그 자리만 삭제, 뒤 일정 그대로
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(500)
    pg.click('#rippleToggle'); pg.wait_for_timeout(120)
    pg.click('#viewSeg [data-view="cards"]'); pg.wait_for_timeout(500)
    R.ok('4.01 뒤 일정 밀기 끄기', pg.evaluate('HB.settings.ripple') is False)
    open_card(pg, '연산 워밍업')
    R.ok('4.02 편집 시트 ripple 체크 꺼짐', pg.is_checked('#editRipple') is False)
    pg.click('#editDelete'); pg.wait_for_timeout(400)
    sc1 = sched(pg)
    R.ok('4.03 ripple OFF 삭제: 해당 블록만 삭제(20블록) · 뒤 일정 그대로(개념 09:05·취침 21:00) · 토스트 “블록을 삭제했어요”', len(sc1) == 20 and find_blk(sc1, '수학 개념')['start'] == 545 and find_exact(sc1, '취침')['start'] == 1260 and toast_txt(pg) == '블록을 삭제했어요' and pg.inner_text('#toastAct') == '되돌리기', (len(sc1), toast_txt(pg)))
    undo(pg)
    R.ok('4.04 되돌리기 → 21블록 원복', norm(sched(pg)) == norm(sc0))
    ctx.close()

    # 4b. ripple ON · 중간 연속 블록 삭제(방 정리 15분) → 뒤 전부 15분 당김
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    open_card(pg, '방 정리')
    pg.click('#editDelete'); pg.wait_for_timeout(450)
    sc1 = sched(pg)
    R.ok('4.05 ripple ON 연속 삭제(방 정리 15분) → 뒤 일정 전부 15분 위로: 연산 08:10·개념 08:50·취침 20:45 · 겹침 0', len(sc1) == 20 and find_blk(sc1, '연산 워밍업')['start'] == 490 and find_blk(sc1, '수학 개념')['start'] == 530 and find_exact(sc1, '취침')['start'] == 1245 and len([1 for a, b in zip(sc1, sc1[1:]) if a['start'] + a['dur'] > b['start']]) == 0, ([b['start'] for b in sc1[:5]], sc1[-1]['start']))
    R.ok('4.06 토스트 “블록을 지우고 뒤 일정을 15분 당겼어요” + 되돌리기', toast_txt(pg) == '블록을 지우고 뒤 일정을 15분 당겼어요' and pg.inner_text('#toastAct') == '되돌리기', toast_txt(pg))
    pg.screenshot(path=str(SHOTS / 'v3-08-delete-pull-15min.png'))
    undo(pg)
    R.ok('4.07 되돌리기 → 방 정리 08:10 15분 · 원래 21블록 복원', norm(sched(pg)) == norm(sc0), [b['start'] for b in sched(pg)[:4]])
    ctx.close()

    # 4c. 빈틈이 있던 다음 블록은 당기지 않음
    ctx, pg, errs = goto_clock(br)
    pg.evaluate("""() => { const s=HB.getSched(); const b=s.find(x=>x.title.includes('방 정리')); b.dur=10; HB.saveSched(HB.S.mode, s); HB.switchTab('schedule'); }""")
    pg.wait_for_timeout(450)
    sc0 = sched(pg)
    R.ok('4.08 세팅: 방 정리 08:10–08:20(10분) · 다음 연산 08:25(빈틈 5분)', find_blk(sc0, '방 정리')['dur'] == 10 and find_blk(sc0, '연산 워밍업')['start'] == 505, find_blk(sc0, '방 정리'))
    open_card(pg, '방 정리'); pg.click('#editDelete'); pg.wait_for_timeout(450)
    sc1 = sched(pg)
    R.ok('4.09 빈틈(5분)이 있던 다음 블록은 흡수·이동 안 함: 연산 08:25 유지 · 취침 21:00 유지 · 토스트 “블록을 삭제했어요”', len(sc1) == 20 and find_blk(sc1, '연산 워밍업')['start'] == 505 and find_exact(sc1, '취침')['start'] == 1260 and toast_txt(pg) == '블록을 삭제했어요', (len(sc1), find_blk(sc1, '연산 워밍업')['start'], toast_txt(pg)))
    undo(pg)
    ctx.close()

    # 4d. 마지막 블록(다음 없음) 삭제 → 당길 것 없음
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    open_card(pg, '취침', exact=True); pg.click('#editDelete'); pg.wait_for_timeout(450)
    sc1 = sched(pg)
    R.ok('4.10 마지막 블록(취침) 삭제 → 20블록 · 토스트 “블록을 삭제했어요” (당길 뒤 일정 없음)', len(sc1) == 20 and all(b['title'] != '취침' for b in sc1) and toast_txt(pg) == '블록을 삭제했어요' and pg.inner_text('#toastAct') == '되돌리기', (len(sc1), toast_txt(pg)))
    undo(pg)
    R.ok('4.11 되돌리기 → 21블록·취침 복원', norm(sched(pg)) == norm(sc0))
    ctx.close()

    # 4e. 첫 블록 00:00 클램프 · 겹친 일정에서 앞 블록 끝(floor)에 막혀 겹침 방지 클램프
    ctx, pg, errs = goto_clock(br)
    pg.evaluate("""() => {
      const mk=(id,st,du,ti)=>({id:id,start:st,dur:du,title:ti,tag:'수학',link:'',memo:''});
      HB.saveSched(HB.S.mode, [mk('t1',0,20,'첫 블록'), mk('t2',20,30,'둘째 블록'), mk('t3',50,30,'셋째 블록'), mk('t4',80,20,'넷째 블록')]);
      HB.switchTab('schedule');
    }""")
    pg.wait_for_timeout(400)
    open_card(pg, '첫 블록'); pg.click('#editDelete'); pg.wait_for_timeout(450)
    sc1 = sched(pg)
    R.ok('4.12 첫 블록(00:00–00:20) 삭제 → 뒤 일정 20분 당김: 둘째 00:20→00:00(0 클램프)·셋째 00:30·넷째 01:00 · 토스트 20분', len(sc1) == 3 and sc1[0]['start'] == 0 and sc1[0]['title'] == '둘째 블록' and sc1[1]['start'] == 30 and sc1[2]['start'] == 60 and toast_txt(pg) == '블록을 지우고 뒤 일정을 20분 당겼어요', (sc1, toast_txt(pg)))
    # 겹침 방지 클램프: X 0–60, Y 50–90(겹침), Z 80–100(겹침) → Y 삭제: X 끝 60 이 floor, Z 시작 80 → 20분만 당김(겹침 0)
    pg.evaluate("""() => {
      const mk=(id,st,du,ti)=>({id:id,start:st,dur:du,title:ti,tag:'수학',link:'',memo:''});
      HB.saveSched(HB.S.mode, [mk('x1',0,60,'겹침 앞'), mk('x2',50,40,'겹침 중간'), mk('x3',80,20,'겹침 뒤'), mk('x4',100,30,'겹침 끝')]);
      HB.switchTab('schedule');
    }""")
    pg.wait_for_timeout(400)
    open_card(pg, '겹침 중간'); pg.click('#editDelete'); pg.wait_for_timeout(450)
    sc2 = sched(pg)
    R.ok('4.13 겹침 방지 클램프: 겹침 중간(40분) 삭제 → 앞 블록 끝(60)에 막혀 40분이 아닌 20분만 당김 · 겹침 0 · 토스트 “20분”', len(sc2) == 3 and sc2[0]['start'] == 0 and sc2[0]['dur'] == 60 and sc2[1]['start'] == 60 and sc2[1]['title'] == '겹침 뒤' and sc2[2]['start'] == 80 and len([1 for a, b in zip(sc2, sc2[1:]) if a['start'] + a['dur'] > b['start']]) == 0 and toast_txt(pg) == '블록을 지우고 뒤 일정을 20분 당겼어요', (sc2, toast_txt(pg)))
    R.ok('4.98 콘솔 오류 0 (그룹 4)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 5. 엄마·아빠 폰 대시보드 — 같은 폰 미리보기(parentLocal) ═══════════
    ctx, pg, errs = goto_clock(br)
    sc0 = sched(pg)
    pg.click('#tabbarInner [data-tab="family"]'); pg.wait_for_timeout(300)
    pg.click('#famPreviewBtn'); pg.wait_for_timeout(350)
    row = [r for r in pg.query_selector_all('#pList .p-row') if '연산 워밍업' in r.inner_text()][0]
    row.click(); pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(120)
    pg.click('#editCopy'); pg.wait_for_timeout(400)
    ci = copy_sheet_info(pg)
    R.ok('5.01 대시보드(parentLocal) 복사 → 복사본 추가 시트(제목·안내·내용 그대로·ripple 기본 꺼짐)', ci['title'] == '복사본 추가' and ci['note'] == '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' and ci['ripple'] is False and ci['start'] == '09:05' and ci['titleVal'] == '연산 워밍업' and len(sched(pg)) == 21, ci)
    pg.check('#editRipple'); pg.wait_for_timeout(80); pg.click('#editSave'); pg.wait_for_timeout(500)
    scp = sched(pg); cpp = scp[3] if len(scp) > 3 else None
    R.ok('5.02 대시보드 복사(ripple 체크) 저장 → 22블록·09:05 복사본·개념 09:45·취침 21:40 · 대시보드 22행 · 토스트', len(scp) == 22 and cpp is not None and cpp['start'] == 545 and cpp['id'].startswith('copy') and find_blk(scp, '수학 개념')['start'] == 585 and find_exact(scp, '취침')['start'] == 1300 and pg.eval_on_selector_all('#pList .p-row', 'els => els.length') == 22 and '블록을 복사했어요' in toast_txt(pg), (len(scp), cpp, toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'v3-09-parentlocal-copied.png'))
    # 대시보드에서 복사본 삭제 → 40분 당김 복귀
    pg.evaluate("""() => { const r=document.querySelector('#pList [data-pedit^="copy"]'); if (!r) throw new Error('no copy row'); r.click(); }""")
    pg.wait_for_selector('#editDelete'); pg.wait_for_timeout(150)
    pg.click('#editDelete'); pg.wait_for_timeout(500)
    scd = sched(pg)
    R.ok('5.03 대시보드에서 복사본 삭제 → 21블록·개념 09:05·취침 21:00 복귀 · 대시보드 21행', len(scd) == 21 and norm(scd) == norm(sc0) and pg.eval_on_selector_all('#pList .p-row', 'els => els.length') == 21, (len(scd), [b['start'] for b in scd[:5]]))
    R.ok('5.04 대시보드 삭제 토스트 “블록을 지우고 뒤 일정을 40분 당겼어요” + [되돌리기]', '블록을 지우고 뒤 일정을 40분 당겼어요' in toast_txt(pg) and pg.is_visible('#toastAct') and pg.inner_text('#toastAct') == '되돌리기', toast_txt(pg))
    pg.screenshot(path=str(SHOTS / 'v3-10-parentlocal-delete-pull.png'))
    undo(pg); pg.wait_for_timeout(200)
    R.ok('5.05 대시보드 되돌리기 → 22블록 복원 · 대시보드 22행 갱신', len(sched(pg)) == 22 and pg.eval_on_selector_all('#pList .p-row', 'els => els.length') == 22, (len(sched(pg)), pg.eval_on_selector_all('#pList .p-row', 'els => els.length')))
    R.ok('5.98 콘솔 오류 0 (그룹 5 parentLocal)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 5b. 엄마·아빠 폰 대시보드 — 연결된 엄마 폰(parentRemote, PeerJS 스텁) ═══════════
    ctxK, pgK, errsK = goto_fixed(br, h=9, mi=10, init_script=STUB)
    ctxP, pgP, errsP = goto_fixed(br, h=9, mi=10, init_script=STUB)
    pgK.click('#tabbarInner [data-tab="family"]'); pgK.wait_for_timeout(200)
    pgK.click('#famHostStart'); pgK.wait_for_timeout(350)
    code = pgK.evaluate('HB.FAM.code')
    pgP.click('#tabbarInner [data-tab="family"]'); pgP.wait_for_timeout(200)
    pgP.click('[data-fam-role="parent"]'); pgP.wait_for_timeout(200)
    pgP.fill('#famCodeInput', code); pgP.click('#famJoinBtn'); pgP.wait_for_timeout(400)
    pgK.evaluate('window.__peerIncoming()')
    pump([pgK, pgP], rounds=8)
    pump([pgK, pgP], rounds=6)
    R.ok('5.06 아이·엄마 폰 연결됨 · 엄마 대시보드 21행', pgK.evaluate('HB.FAM.connected') is True and pgP.evaluate('HB.FAM.connected') is True and pgP.eval_on_selector_all('#pList .p-row', 'els => els.length') == 21, (pgK.evaluate('HB.FAM.status'), pgP.eval_on_selector_all('#pList .p-row', 'els => els.length')))
    ksc0 = pgK.evaluate('HB.getSched()')
    row = [r for r in pgP.query_selector_all('#pList .p-row') if '연산 워밍업' in r.inner_text()][0]
    row.click(); pgP.wait_for_selector('#editTitle'); pgP.wait_for_timeout(120)
    pgP.click('#editCopy'); pgP.wait_for_timeout(400)
    ci = copy_sheet_info(pgP)
    R.ok('5.07 엄마 폰(parentRemote) 복사 → 복사본 추가 시트(ripple 기본 꺼짐·내용 그대로 · 아이 일정 아직 21블록)', ci['title'] == '복사본 추가' and ci['ripple'] is False and ci['start'] == '09:05' and ci['titleVal'] == '연산 워밍업' and pgK.evaluate('HB.getSched().length') == 21, ci)
    pgP.check('#editRipple'); pgP.wait_for_timeout(80); pgP.click('#editSave'); pgP.wait_for_timeout(200)
    pump([pgK, pgP], rounds=10)
    ksc1 = pgK.evaluate('HB.getSched()')
    cpp = ksc1[3] if len(ksc1) > 3 else None
    R.ok('5.08 엄마 폰 복사 저장 → 아이 폰에 바로 반영: 22블록·09:05 복사본·개념 09:45·취침 21:40 · 엄마 대시보드 22행', len(ksc1) == 22 and cpp is not None and cpp['start'] == 545 and cpp['id'].startswith('copy') and find_blk(ksc1, '수학 개념')['start'] == 585 and find_exact(ksc1, '취침')['start'] == 1300 and pgP.eval_on_selector_all('#pList .p-row', 'els => els.length') == 22, (len(ksc1), cpp))
    R.ok('5.09 엄마 폰 토스트에 “블록을 복사했어요 · 아이 폰에 바로 보냈어요 ✓”', '블록을 복사했어요' in toast_txt(pgP) and '아이 폰에 바로 보냈어요' in toast_txt(pgP), toast_txt(pgP))
    pgP.screenshot(path=str(SHOTS / 'v3-11-parentremote-copied.png'))
    # 엄마 폰 대시보드에서 복사본 삭제 → 아이 폰 40분 복귀
    pgP.evaluate("""() => { const r=document.querySelector('#pList [data-pedit^="copy"]'); if (!r) throw new Error('no copy row'); r.click(); }""")
    pgP.wait_for_selector('#editDelete'); pgP.wait_for_timeout(150)
    pgP.click('#editDelete'); pgP.wait_for_timeout(200)
    pump([pgK, pgP], rounds=10)
    ksc2 = pgK.evaluate('HB.getSched()')
    R.ok('5.10 엄마 폰에서 복사본 삭제 → 아이 폰 21블록·개념 09:05·취침 21:00 복귀 · 엄마 대시보드 21행', len(ksc2) == 21 and norm(ksc2) == norm(ksc0) and pgP.eval_on_selector_all('#pList .p-row', 'els => els.length') == 21, (len(ksc2), [b['start'] for b in ksc2[:5]]))
    R.ok('5.11 엄마 폰 삭제 토스트 “블록을 지우고 뒤 일정을 40분 당겼어요 · 아이 폰에 바로 보냈어요 ✓”', '블록을 지우고 뒤 일정을 40분 당겼어요' in toast_txt(pgP) and '아이 폰에 바로 보냈어요' in toast_txt(pgP), toast_txt(pgP))
    R.ok('5.12 아이 폰: 엄마가 바꿨다는 토스트 + 되돌리기 버튼', '엄마·아빠가 시간표를 바꿨어요' in toast_txt(pgK) and pgK.is_visible('#toastAct') and pgK.inner_text('#toastAct') == '되돌리기', (toast_txt(pgK), pgK.inner_text('#toastAct')))
    pgK.screenshot(path=str(SHOTS / 'v3-12-parentremote-kid-deleted.png'))
    # 아이 폰에서 되돌리기 → 22블록 복원
    pgK.click('#toastAct'); pgK.wait_for_timeout(400)
    R.ok('5.13 아이 폰 되돌리기 → 22블록 복원(복사본 09:05 · 개념 09:45)', pgK.evaluate('HB.getSched().length') == 22 and pgK.evaluate("HB.getSched()[3].start") == 545 and pgK.evaluate("HB.getSched().find(b => b.title.includes('수학 개념')).start") == 585, (pgK.evaluate('HB.getSched().length'), pgK.evaluate("HB.getSched()[3].start")))
    R.ok('5.98b 콘솔 오류 0 (그룹 5b parentRemote)', len(errs_clean(errsK)) == 0 and len(errs_clean(errsP)) == 0, (errs_clean(errsK)[:2], errs_clean(errsP)[:2]))
    try: ctxK.close(); ctxP.close()
    except Exception: pass

    # ═══════════ 6. 기존 v2 핵심 회귀: ▲ 시작 · ⠿ 이동 · ⇕ 길이 + 줄임 흡수 ═══════════
    ctx, pg, errs = goto_clock(br)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(550)
    R.ok('6.01 막대 힌트 “▲ 시작 · ⠿ 이동 · ⇕ 길이” · 손잡이 3종 21개씩', pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이' and pg.eval_on_selector_all('.tl-top-handle', 'e => e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e => e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e => e.length') == 21, pg.inner_text('.bar-hint'))
    pg.screenshot(path=str(SHOTS / 'v3-13-bar-handles.png'))
    # ⠿ 이동: 방 정리 → 08:35 (연산 워밍업 안) ripple +25분
    sc0 = sched(pg); bid = find_blk(sc0, '방 정리')['id']
    g_end = drag_bar(pg, '방 정리', '.tl-move-handle', target_time=515, shot2='v3-14-move-preview.png')
    sc1 = sched(pg); mv = block_by_id(sc1, bid)
    R.ok('6.02 ⠿ 이동(방 정리→08:35) ripple: 제자리 이동·연산 08:30·개념 09:30 · 배지 “뒤 일정 +25분”', mv['start'] == 515 and mv['dur'] == 15 and find_blk(sc1, '연산 워밍업')['start'] == 530 and find_blk(sc1, '수학 개념')['start'] == 570 and '뒤 일정 +25분' in g_end and '옮겼어요' in toast_txt(pg), (mv, g_end, toast_txt(pg)))
    undo(pg)
    R.ok('6.03 ⠿ 이동 되돌리기 → 원복', norm(sched(pg)) == norm(sc0), [b['start'] for b in sched(pg)[:4]])
    # ▲ 시작시간 위로 당기기: 연산 워밍업 08:25 → 08:10 (앞 일정 함께 -15분)
    g_end = drag_bar(pg, '연산 워밍업', '.tl-top-handle', target_time=490, shot2='v3-15-top-pull.png')
    sc1 = sched(pg)
    R.ok('6.04 ▲ 시작 당기기: 연산 08:10–09:05 55분 · 기상 07:15·방 정리 07:55 함께 위로 · 배지 “앞 일정 함께 -15분”', find_blk(sc1, '연산 워밍업')['start'] == 490 and find_blk(sc1, '연산 워밍업')['dur'] == 55 and find_blk(sc1, '기상')['start'] == 435 and find_blk(sc1, '방 정리')['start'] == 475 and '앞 일정 함께 -15분' in g_end, (find_blk(sc1, '연산 워밍업'), g_end))
    undo(pg)
    R.ok('6.05 ▲ 시작 되돌리기 → 연산 08:25 40분 원복', norm(sched(pg)) == norm(sc0))
    # ⇕ 길이 줄임 → 바로 뒷 블록만 흡수(끝 고정), i+2 이후 그대로
    g, d = plan_drag(pg, '연산 워밍업', '.len-handle', dy=-30)
    x, y = g['x'], g['y']
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x, y - 30, steps=5); pg.wait_for_timeout(240)
    g_shr = pg.inner_text('#dragGhost'); pg.mouse.up(); pg.wait_for_timeout(420)
    sc1 = sched(pg)
    R.ok('6.06 ⇕ 길이 줄임(연산 -20분) → 바로 뒷 블록만 흡수: 연산 20분 · 개념 08:45–10:15 90분(끝 고정) · 물 이하 그대로 · “뒤 일정 흡수 +20분”', find_blk(sc1, '연산 워밍업')['dur'] == 20 and find_blk(sc1, '수학 개념')['start'] == 525 and find_blk(sc1, '수학 개념')['dur'] == 90 and find_blk(sc1, '물·스트레칭')['start'] == 615 and all(sc1[k]['start'] == sc0[k]['start'] and sc1[k]['dur'] == sc0[k]['dur'] for k in range(4, 21)) and '뒤 일정 흡수 +20분' in g_shr, (find_blk(sc1, '연산 워밍업'), find_blk(sc1, '수학 개념'), g_shr))
    undo(pg)
    R.ok('6.07 흡수 되돌리기 → 연산 40분·개념 70분 원복', norm(sched(pg)) == norm(sc0))
    R.ok('6.98 콘솔 오류 0 (그룹 6)', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
    ctx.close()

    # ═══════════ 7. 정적 파일 확인 ═══════════
    sw = pathlib.Path('/workspace/work/happystudy/haru-block/sw.js').read_text(encoding='utf-8')
    R.ok('7.01 sw.js 캐시 이름 haru-block-v11 · 2초 타임아웃 · CODE_KEYS(index.html·app.js·phrases.js) · 옛 haru-block 캐시 정리', "const CACHE = 'haru-block-v11'" in sw and 'NET_TIMEOUT = 2000' in sw and "BASE + 'app.js'" in sw and "BASE + 'phrases.js'" in sw and "BASE + 'index.html'" in sw and "indexOf('haru-block') === 0" in sw and 'function networkFirst' in sw and "cache: 'no-store'" in sw)
    R.ok('7.02 sw.js: 폰트·아이콘·peerjs(그 외 파일)는 캐시 우선 분기 유지', '캐시 먼저 주고, 뒤에서 갱신' in sw and "caches.match(req).then((hit)" in sw)
    html = pathlib.Path('/workspace/work/happystudy/haru-block/index.html').read_text(encoding='utf-8')
    R.ok('7.03 index.html: .edit-sheet .sheet-actions sticky·bottom:0·불투명 배경(var(--card)) · .copy-note 스타일', '.edit-sheet .sheet-actions{position:sticky;bottom:0' in html and 'background:var(--card)' in html and '.copy-note{' in html)
    appjs = pathlib.Path('/workspace/work/happystudy/haru-block/app.js').read_text(encoding='utf-8')
    R.ok('7.04 app.js: HB.version 2.9 · simulateDeletePull · “블록을 지우고 뒤 일정을 ” 메시지 · “복사본 추가”·“복사한 일정이에요” 문구', "version: '2.9'" in appjs and 'function simulateDeletePull' in appjs and '블록을 지우고 뒤 일정을 ' in appjs and "'복사본 추가'" in appjs and '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' in appjs)

    # ═══════════ 8. 서비스워커 즉시 갱신 기능 검증 (임시 사본 + 별도 서버) ═══════════
    SW_ROOT = HERE / '_swsite'
    if SW_ROOT.exists(): shutil.rmtree(SW_ROOT)
    (SW_ROOT / 'happystudy').mkdir(parents=True)
    shutil.copytree('/workspace/work/happystudy/haru-block', SW_ROOT / 'happystudy' / 'haru-block')
    SW_SITE = SW_ROOT / 'happystudy' / 'haru-block'
    SW_STATE = {'delay_app': 0.0}
    class SlowHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if SW_STATE['delay_app'] > 0 and self.path.split('?')[0].endswith('/app.js'):
                time.sleep(SW_STATE['delay_app'])
            return super().do_GET()
    class TServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
        allow_reuse_address = True; daemon_threads = True; request_queue_size = 64
    sw_httpd = TServer(('127.0.0.1', 8991), functools.partial(SlowHandler, directory=str(SW_ROOT)))
    threading.Thread(target=sw_httpd.serve_forever, daemon=True).start()
    SW_URL = 'http://127.0.0.1:8991/happystudy/haru-block/'
    try:
        # 실제 '앱을 새로 여는' 상황처럼 같은 컨텍스트의 새 탭으로 연다
        # (같은 페이지 reload 는 Chromium 메모리 캐시가 SW 를 건너뛰므로 새 탭으로 검증)
        ctxs, pg0, errss = new_page(br, width=390, height=844, mobile=True)
        goto_retry(pg0, SW_URL); pg0.wait_for_function('window.__hbReady === true', timeout=10000)
        sw_ready = pg0.evaluate("async () => { try { const reg = await navigator.serviceWorker.ready; return { ok: true, scope: reg.scope }; } catch(e) { return { ok: false, err: String(e) }; } }")
        pg0.wait_for_timeout(500)
        keys = pg0.evaluate('async () => await caches.keys()')
        R.ok('8.01 SW 등록·활성화(haru-block-v11 캐시 생성)', sw_ready.get('ok') and 'haru-block-v11' in keys, (sw_ready, keys))
        cached0 = pg0.evaluate("""async () => { const c = await caches.open('haru-block-v11'); const r = await c.match(location.origin + '/happystudy/haru-block/app.js'); return r ? await r.text() : ''; }""")
        R.ok('8.02 프리캐시에 app.js 저장됨(마커 없음)', len(cached0) > 100000 and '__SWTEST_VER' not in cached0, len(cached0))
        pg0.close()
        def open_tab():
            p = ctxs.new_page()
            p.on('console', lambda m: errss.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
            p.on('pageerror', lambda e: errss.append('pageerror: ' + str(e)))
            return p
        # ① 앱 코드 네트워크 우선: 서버 app.js에 마커 추가 → 앱을 새로 열기만 하면 바로 새 코드
        with open(SW_SITE / 'app.js', 'a', encoding='utf-8') as f:
            f.write("\nwindow.__SWTEST_VER='net-first-1';\n")
        pgs = open_tab(); goto_retry(pgs, SW_URL); pgs.wait_for_function('window.__hbReady === true', timeout=10000); pgs.wait_for_timeout(200)
        v1 = pgs.evaluate('window.__SWTEST_VER')
        R.ok('8.03 앱 코드 네트워크 우선: app.js 갱신 후 새로 열면 캐시(구버전)가 아닌 최신 코드 즉시 실행', v1 == 'net-first-1', v1)
        pgs.wait_for_timeout(250)
        cached1 = pgs.evaluate("""async () => { const c = await caches.open('haru-block-v11'); const r = await c.match(location.origin + '/happystudy/haru-block/app.js'); return r ? await r.text() : ''; }""")
        R.ok('8.04 새 app.js가 캐시에도 갱신됨', '__SWTEST_VER' in cached1 and 'net-first-1' in cached1)
        pgs.close()
        # ② 2초 타임아웃 → 캐시 폴백: 서버가 app.js를 3초 늦게 응답 → 2초 뒤 캐시(직전 버전)로 열고, 뒤에서 새 버전으로 캐시 갱신
        with open(SW_SITE / 'app.js', 'a', encoding='utf-8') as f:
            f.write("\nwindow.__SWTEST_VER='net-first-2';\n")
        SW_STATE['delay_app'] = 3.0
        pgs = open_tab(); t0 = time.time()
        goto_retry(pgs, SW_URL); pgs.wait_for_function('window.__hbReady === true', timeout=10000)
        dt = time.time() - t0
        v2 = pgs.evaluate('window.__SWTEST_VER')
        R.ok('8.05 2초 타임아웃 캐시 폴백: 서버 3초 지연 중에도 ~2초 안에 직전 캐시버전으로 앱 열림', v2 == 'net-first-1' and 1.7 <= dt < 3.2, (v2, round(dt, 2)))
        pgs.wait_for_timeout(2500); SW_STATE['delay_app'] = 0.0
        cached2 = pgs.evaluate("""async () => { const c = await caches.open('haru-block-v11'); const r = await c.match(location.origin + '/happystudy/haru-block/app.js'); return r ? await r.text() : ''; }""")
        R.ok('8.06 지연 응답이 도착하자 뒤에서 캐시가 최신(net-first-2)으로 갱신됨', 'net-first-2' in cached2)
        pgs.close()
        pgs = open_tab(); goto_retry(pgs, SW_URL); pgs.wait_for_function('window.__hbReady === true', timeout=10000); pgs.wait_for_timeout(150)
        R.ok('8.07 다음에 새로 열면 net-first-2 실행', pgs.evaluate('window.__SWTEST_VER') == 'net-first-2', pgs.evaluate('window.__SWTEST_VER'))
        # ③ 폰트·아이콘·peerjs는 캐시 우선 유지: peerjs 파일에 마커 추가 후 fetch → 첫 응답은 캐시(마커 없음)
        peer_path = SW_SITE / 'vendor' / 'peerjs.min.js'
        orig_peer = peer_path.read_text(encoding='utf-8')
        peer_path.write_text(orig_peer + "\n/*__SWCF_MARKER*/\n", encoding='utf-8')
        first_txt = pgs.evaluate("""async () => { const r = await fetch('vendor/peerjs.min.js'); return await r.text(); }""")
        R.ok('8.08 peerjs(그 외 파일)는 캐시 우선 유지: 파일이 바뀌어도 첫 fetch는 캐시본(마커 없음)', '__SWCF_MARKER' not in first_txt, len(first_txt))
        R.ok('8.98 콘솔 오류 0 (그룹 8 SW)', len(errs_clean(errss)) == 0, errs_clean(errss)[:4])
        pgs.close(); ctxs.close()
    finally:
        try: sw_httpd.shutdown(); sw_httpd.server_close()
        except Exception: pass
        try: shutil.rmtree(SW_ROOT)
        except Exception: pass

    p, t = R.summary()
    json.dump({'pass': p, 'total': t, 'results': R.results, 'console_errors': R.errors}, open(str(HERE / 'results-v3reg.json'), 'w'), ensure_ascii=False, indent=1)
    br.close()
    httpd.shutdown()
    sys.exit(0 if p == t else 1)
