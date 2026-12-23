# -*- coding: utf-8 -*-
"""하루 블록 (Haru Block) v1 — 가족 연결 검증: 같은 폰 미리보기(엄마 폰 모드) + 6자리 코드 P2P(PeerJS 스텁 브리지) 양방향 동기화."""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v11')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()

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

def goto_fixed(br, h=9, mi=30, init_script=''):
    ctx, pg, errs = new_page(br, init_script=init_script)
    pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, h, mi, 0, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=10000)
    pg.wait_for_timeout(150)
    return ctx, pg, errs

def pump(pages, rounds=10, wait=0.12):
    for _ in range(rounds):
        for i, pg in enumerate(pages):
            try:
                msgs = pg.evaluate('window.__drain ? window.__drain() : []')
            except Exception:
                msgs = []
            for m in msgs:
                try:
                    pages[1 - i].evaluate('(m) => window.__peerDeliver ? window.__peerDeliver(m) : false', m)
                except Exception:
                    pass
        time.sleep(wait)

with sync_playwright() as pw:
    br = launch(pw)
    br = br if br else launch(pw)

    # ═══════════ A. 같은 폰 미리보기 (엄마·아빠 폰 모드) ═══════════
    ctxA, pgA, errsA = goto_fixed(br, h=9, mi=30)
    pgA.click('#tabbarInner [data-tab="family"]'); pgA.wait_for_timeout(250)
    R.ok('A.01 가족 탭: 아이 폰 / 엄마·아빠 폰 역할 선택', pgA.eval_on_selector_all('[data-fam-role]', 'els => els.length') == 2)
    R.ok('A.02 개인정보 안내 문구 (로그인·서버 저장 0 · P2P)', '로그인·회원가입 없음' in pgA.inner_text('#panel-family') and 'P2P' in pgA.inner_text('#panel-family'))
    pgA.screenshot(path=str(SHOTS / 'f01-family-kid.png'))
    pgA.click('#famPreviewBtn'); pgA.wait_for_timeout(300)
    R.ok('A.03 같은 폰 미리보기 → 엄마 화면 대시보드', '같은 폰 미리보기' in pgA.inner_text('.p-review') and pgA.eval_on_selector_all('#pList .p-row', 'els => els.length') == 21, pgA.eval_on_selector_all('#pList .p-row', 'els => els.length'))
    R.ok('A.04 엄마 화면: 지금 진행 중 블록 실시간 표시', '수학 개념·원리 탐구' in pgA.inner_text('.p-hero') and '진행 중' in pgA.inner_text('.p-hero'), pgA.inner_text('.p-hero')[:80])
    R.ok('A.05 엄마 화면: 완료·별점·스티커 요약', '0 / 21' in pgA.inner_text('.p-stats') and '오늘 완료' in pgA.inner_text('.p-stats'))
    pgA.screenshot(path=str(SHOTS / 'f02-parent-preview.png'))
    # 미리보기에서 블록 수정 → 이 폰 저장 → 아이 화면에 반영
    row = [r for r in pgA.query_selector_all('#pList .p-row') if '연산 워밍업' in r.inner_text()][0]
    row.click(); pgA.wait_for_selector('#editTitle')
    pgA.fill('#editTitle', '연산 워밍업 (엄마가 고침)')
    pgA.click('#editSave'); pgA.wait_for_timeout(300)
    R.ok('A.06 엄마 화면에서 블록 수정 → 저장', pgA.evaluate('HB.getSched()[2].title') == '연산 워밍업 (엄마가 고침)' and '엄마가 고침' in pgA.inner_text('#pList'))
    # 한마디 보내기(미리보기)
    pgA.click('#sayStartBtn'); pgA.wait_for_timeout(200)
    R.ok('A.07 한마디 보내기(미리보기) → 알림 배너 + TTS', pgA.evaluate("document.querySelector('#alarmBanner').classList.contains('show')") and '수학 집중 시간이에요' in pgA.inner_text('#alarmBanner') and '수학 집중 시간이에요' in pgA.evaluate('window.__hbLastSpoken.text'), pgA.inner_text('#alarmBanner')[:60])
    pgA.fill('#pSayInput', '수학 조금만 더 힘내자!'); pgA.click('#pSaySend'); pgA.wait_for_timeout(200)
    R.ok('A.08 직접 쓴 한마디 전달', '수학 조금만 더 힘내자!' in pgA.inner_text('#alarmBanner'))
    # 미리보기에서 추천 일과 불러오기
    pgA.click('#pPresetBtn'); pgA.wait_for_selector('.preset-card'); pgA.click('.preset-card[data-preset="standard"]'); pgA.wait_for_timeout(300)
    R.ok('A.09 엄마 화면에서 표준 집중 불러오기 → 이 폰 일과 변경 (수학 3시간 30분)', pgA.evaluate("HB.getSched().filter(b => b.tag === '수학').reduce((s,b)=>s+b.dur,0)") == 210 and pgA.eval_on_selector_all('#pList .p-row', 'els => els.length') == 21)
    pgA.click('#famBackKid'); pgA.wait_for_timeout(250)
    pgA.click('#tabbarInner [data-tab="schedule"]'); pgA.wait_for_timeout(250)
    R.ok('A.10 아이 화면으로 → 바뀐 일과 반영 (수학 3시간 30분)', pgA.inner_text('#mathTotal').strip() == '3시간 30분', pgA.inner_text('#mathTotal'))
    # 잘못된 코드 입력
    pgA.click('#tabbarInner [data-tab="family"]'); pgA.wait_for_timeout(200)
    pgA.click('[data-fam-role="parent"]'); pgA.wait_for_timeout(200)
    R.ok('A.11 엄마·아빠 폰 역할: 코드 입력 화면', bool(pgA.query_selector('#famCodeInput')) and bool(pgA.query_selector('#famJoinBtn')))
    pgA.screenshot(path=str(SHOTS / 'f03-parent-setup.png'))
    pgA.fill('#famCodeInput', '123'); pgA.click('#famJoinBtn'); pgA.wait_for_timeout(250)
    R.ok('A.12 6자리 미만 코드 → 안내', '6자리' in pgA.inner_text('#panel-family'), pgA.inner_text('#panel-family')[:120])
    R.ok('A.13 콘솔 오류 0 (미리보기)', len(errsA) == 0, errsA[:3])
    try: ctxA.close()
    except Exception: pass
    reboot_a = None
    try: br.close()
    except Exception: pass
    time.sleep(1)
    br = launch(pw)

    # ═══════════ B. 6자리 가족 초대 코드 P2P (PeerJS 스텁 브리지 · 두 기기 역할) ═══════════
    ctxK, pgK, errsK = goto_fixed(br, h=9, mi=30, init_script=STUB)
    ctxP, pgP, errsP = goto_fixed(br, h=9, mi=30, init_script=STUB)
    pgK.click('#tabbarInner [data-tab="family"]'); pgK.wait_for_timeout(200)
    pgK.click('#famHostStart'); pgK.wait_for_timeout(350)
    code = pgK.evaluate('HB.FAM.code')
    peer_id = pgK.evaluate('window.__lastPeer && window.__lastPeer.id')
    R.ok('B.01 아이 폰: 가족 코드 만들기 → 6자리 숫자 코드', bool(re.match(r'^\d{6}$', code or '')) and peer_id == 'harublock-v2-' + code, (code, peer_id))
    R.ok('B.02 코드 6칸 표시 · 연결 대기 상태', pgK.eval_on_selector_all('#codeRow .code-digit.filled', 'els => els.length') == 6 and pgK.evaluate('HB.FAM.status') == 'waiting', pgK.evaluate('HB.FAM.status'))
    pgK.screenshot(path=str(SHOTS / 'f04-kid-code.png'))
    # 엄마·아빠 폰: 코드 입력 → 연결
    pgP.click('#tabbarInner [data-tab="family"]'); pgP.wait_for_timeout(200)
    pgP.click('[data-fam-role="parent"]'); pgP.wait_for_timeout(200)
    pgP.fill('#famCodeInput', code); pgP.click('#famJoinBtn'); pgP.wait_for_timeout(400)
    connect_to = pgP.evaluate('window.__peerConnectTo')
    R.ok('B.03 엄마·아빠 폰: 코드 입력 → 아이 폰 주소로 연결 시도', connect_to == 'harublock-v2-' + code, connect_to)
    pgK.evaluate('window.__peerIncoming()')
    pump([pgK, pgP], rounds=8)
    R.ok('B.04 양쪽 연결됨 (아이 폰·엄마 폰)', pgK.evaluate('HB.FAM.connected') is True and pgP.evaluate('HB.FAM.connected') is True, (pgK.evaluate('HB.FAM.status'), pgP.evaluate('HB.FAM.status')))
    R.ok('B.05 아이 폰: 연결됨 표시 + 가족 탭 점', '연결됐어요' in pgK.inner_text('#panel-family') and 'connected' in (pgK.get_attribute('#tabbarInner [data-tab="family"]', 'class') or ''))
    pgK.screenshot(path=str(SHOTS / 'f05-kid-connected.png'))
    # 엄마 폰 대시보드: 아이 상태 실시간 수신
    pump([pgK, pgP], rounds=6)
    R.ok('B.06 엄마 폰: 실시간 연결 배지 · 아이 지금 블록 표시', '실시간 연결됨' in pgP.inner_text('.p-review') and '수학 개념·원리 탐구' in pgP.inner_text('.p-hero'), pgP.inner_text('.p-hero')[:70])
    R.ok('B.07 엄마 폰: 오늘 완료 0/21 · 블록 목록 21개', '0 / 21' in pgP.inner_text('.p-stats') and pgP.eval_on_selector_all('#pList .p-row', 'els => els.length') == 21)
    pgP.screenshot(path=str(SHOTS / 'f06-parent-live.png'))
    # 아이가 완료 체크 + 별점 3개 → 엄마 폰에 실시간 반영
    pgK.click('#tabbarInner [data-tab="schedule"]'); pgK.wait_for_timeout(250)
    pgK.query_selector_all('#schedBody .block-card')[0].query_selector('.check-btn').click()
    pgK.wait_for_selector('.rate-sheet'); pgK.click('.star-btn[data-stars="3"]'); pgK.wait_for_timeout(250)
    pump([pgK, pgP], rounds=8)
    pstats = pgP.inner_text('.p-stats')
    R.ok('B.08 아이 완료+별점3 → 엄마 폰 실시간 반영 (완료 1/21 · ⭐3.0 · 스티커 1개)', '1 / 21' in pstats and '⭐ 3.0' in pstats and '1개' in pstats, pstats.replace('\n', ' | '))
    rowD = [r for r in pgP.query_selector_all('#pList .p-row') if '기상 & 씻기' in r.inner_text()][0]
    R.ok('B.09 엄마 폰 블록 목록에 완료·별점·스티커 표시', 'done' in (rowD.get_attribute('class') or '') and '★★★' in rowD.inner_text() and '🏆' in rowD.inner_text(), rowD.inner_text().replace('\n', ' '))
    pgP.screenshot(path=str(SHOTS / 'f07-parent-kid-done.png'))
    # 엄마 폰에서 시간표 수정 → 아이 폰에 바로 반영
    row = [r for r in pgP.query_selector_all('#pList .p-row') if '연산 워밍업' in r.inner_text()][0]
    row.click(); pgP.wait_for_selector('#editTitle')
    pgP.fill('#editTitle', '연산 워밍업 (엄마 수정)')
    pgP.click('#durPlus')  # 40 → 45
    pgP.click('#editSave'); pgP.wait_for_timeout(200)
    pump([pgK, pgP], rounds=10)
    ksc = pgK.evaluate('HB.getSched()')
    R.ok('B.10 엄마 폰 수정 → 아이 폰 일과 즉시 반영 (제목·45분·뒤 일정 밀림)', ksc[2]['title'] == '연산 워밍업 (엄마 수정)' and ksc[2]['dur'] == 45 and ksc[3]['start'] == 550, (ksc[2]['title'], ksc[2]['dur'], ksc[3]['start']))
    R.ok('B.11 아이 폰: 엄마가 바꿨다는 토스트 + 되돌리기', pgK.is_visible('#toast.show') and '엄마·아빠가 시간표를 바꿨어요' in pgK.inner_text('#toastMsg'), pgK.inner_text('#toastMsg'))
    R.ok('B.12 아이 화면 카드에도 반영', '연산 워밍업 (엄마 수정)' in ''.join(pgK.eval_on_selector_all('#schedBody .card-title', 'els => els.map(e => e.textContent)')))
    # 엄마 폰에서 새 블록 추가
    pgP.click('#pAddBtn'); pgP.wait_for_selector('#editTitle')
    pgP.fill('#editTitle', '엄마 특별 퀘스트')
    pgP.fill('#editStart', '16:00'); pgP.dispatch_event('#editStart', 'input')
    pgP.click('#tagGrid [data-tagpick="수학"]')
    pgP.click('#durChips [data-dur="20"]')
    pgP.click('#editSave'); pgP.wait_for_timeout(200)
    pump([pgK, pgP], rounds=10)
    ksc = pgK.evaluate('HB.getSched()')
    nq = [b for b in ksc if b['title'] == '엄마 특별 퀘스트']
    R.ok('B.13 엄마 폰에서 새 블록 추가 → 아이 폰에 반영 (22블록)', len(ksc) == 22 and len(nq) == 1 and nq[0]['start'] == 960 and nq[0]['tag'] == '수학', (len(ksc), nq))
    # 엄마 폰에서 한마디 전송
    pgP.fill('#pSayInput', '수학 화이팅! 엄마가 응원해'); pgP.click('#pSaySend'); pgP.wait_for_timeout(150)
    pump([pgK, pgP], rounds=6)
    R.ok('B.14 엄마 폰 한마디 → 아이 폰 알림 배너 + TTS', pgK.evaluate('window.__hbLastParentSay && window.__hbLastParentSay.text') == '수학 화이팅! 엄마가 응원해' and pgK.evaluate("document.querySelector('#alarmBanner').classList.contains('show')") and '수학 화이팅' in pgK.inner_text('#alarmBanner') and pgK.evaluate('window.__hbLastSpoken.text') == '수학 화이팅! 엄마가 응원해', pgK.inner_text('#alarmBanner')[:60])
    pgK.screenshot(path=str(SHOTS / 'f08-kid-parent-say.png'))
    pgP.click('#sayDoneBtn'); pgP.wait_for_timeout(150)
    pump([pgK, pgP], rounds=6)
    says = pgK.evaluate('window.__hbLastParentSay.text')
    R.ok('B.15 엄마 폰 칭찬 멘트 버튼 → 아이 폰 TTS 칭찬 (현재 블록 수학 칭찬 멘트)', '수학 블록 완료' in says, says)
    # 엄마 폰에서 추천 일과(여유형) 보내기
    pgP.click('#pPresetBtn'); pgP.wait_for_selector('.preset-card'); pgP.click('.preset-card[data-preset="relaxed"]'); pgP.wait_for_timeout(200)
    pump([pgK, pgP], rounds=10)
    ksc = pgK.evaluate('HB.getSched()')
    R.ok('B.16 엄마 폰 추천 일과(여유형) 보내기 → 아이 폰 16블록 · 수학 2시간 55분', len(ksc) == 16 and sum(b['dur'] for b in ksc if b['tag'] == '수학') == 175 and pgK.inner_text('#mathTotal').strip() == '2시간 55분', (len(ksc), pgK.inner_text('#mathTotal')))
    R.ok('B.17 엄마 폰 대시보드도 16개 블록으로 갱신', pgP.eval_on_selector_all('#pList .p-row', 'els => els.length') == 16)
    # 연결 끊기
    pgP.click('#famParentLeave'); pgP.wait_for_timeout(150)
    # 실제 P2P에서는 상대가 연결을 닫으면 내 쪽 conn에도 close 이벤트가 온다 — 스텁에 그 신호를 보내 준다
    pgK.evaluate("window.__lastPeer && window.__lastPeer.conn && window.__lastPeer.conn.close()")
    pgK.wait_for_timeout(200)
    pump([pgK, pgP], rounds=4)
    R.ok('B.18 엄마 폰 연결 끊기 → 아이 폰 대기 상태 · 엄마 폰 코드 입력 화면', pgK.evaluate('HB.FAM.connected') is False and pgP.evaluate('HB.FAM.connected') is False and bool(pgP.query_selector('#famCodeInput')), (pgK.evaluate('HB.FAM.status'), pgP.evaluate('HB.FAM.status')))
    R.ok('B.19 스텁 처리 중 오류 없음', not (pgK.evaluate('window.__peerErr || ""') or pgP.evaluate('window.__peerErr || ""')), (pgK.evaluate('window.__peerErr || ""'), pgP.evaluate('window.__peerErr || ""')))
    R.ok('B.20 콘솔 오류 0 (아이 폰)', len(errsK) == 0, errsK[:3])
    R.ok('B.21 콘솔 오류 0 (엄마 폰)', len(errsP) == 0, errsP[:3])
    try: ctxK.close(); ctxP.close(); br.close()
    except Exception: pass

httpd.shutdown()
p, t = R.summary()
pathlib.Path(HERE / 'results-family.json').write_text(json.dumps({'pass': p, 'total': t, 'errors': R.errors, 'results': R.results}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if p == t else 1)
