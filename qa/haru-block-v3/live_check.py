# -*- coding: utf-8 -*-
"""하루 블록 v3(v2.1) — 라이브 배포 검증 (해시 일치 + 실제 라이브 화면 스모크: sticky 액션 바·복사본 추가 시트·복사 ripple·삭제 뒤 일정 복귀·뒤로가기·SW haru-block-v3)."""
import sys, json, time, datetime, re, pathlib, hashlib, urllib.request, urllib.parse, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v3')
from common import HERE, SHOTS, launch, new_page, goto_retry, ENV, Runner
from playwright.sync_api import sync_playwright

LIVE = 'https://toheartgirl.github.io/happystudy/haru-block/'
HUB = 'https://toheartgirl.github.io/happystudy/'
LOCAL = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()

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

with sync_playwright() as pw:
    br = launch(pw)
    ctx, pg, errs = new_page(br, width=390, height=844, dsf=2)
    pg.clock.set_fixed_time(datetime.datetime(2026, 12, 22, 9, 30, 0, tzinfo=KST))
    goto_retry(pg, LIVE)
    pg.wait_for_function('window.__hbReady === true', timeout=15000); pg.wait_for_timeout(400)
    R.ok('L.01 라이브 페이지 로드 · 제목 · HB.version 2.1', pg.title() == '하루 블록 (Haru Block)' and pg.evaluate('HB.version') == '2.1', (pg.title(), pg.evaluate('HB.version')))
    R.ok('L.02 수학 5시간 10분 · 21블록', pg.inner_text('#mathTotal').strip() == '5시간 10분' and pg.eval_on_selector_all('#schedBody .block-card', 'els => els.length') == 21)
    R.ok('L.03 지금 할 일 히어로 (09:30 수학 개념·원리 탐구)', '수학 개념·원리 탐구' in pg.inner_text('#heroCard'))
    pg.screenshot(path=str(SHOTS / 'live-01-schedule.png'))
    # 시간표 막대 보기 · 손잡이 3종 (v2 회귀)
    pg.click('#viewSeg [data-view="bar"]'); pg.wait_for_timeout(550)
    R.ok('L.04 막대 힌트 ▲ 시작 · ⠿ 이동 · ⇕ 길이 · 손잡이 3종 21개씩', pg.inner_text('.bar-hint').strip() == '▲ 시작 · ⠿ 이동 · ⇕ 길이' and pg.eval_on_selector_all('.tl-top-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.tl-move-handle', 'e=>e.length') == 21 and pg.eval_on_selector_all('.len-handle', 'e=>e.length') == 21)
    pg.screenshot(path=str(SHOTS / 'live-02-bar.png'))
    # 편집 시트 열기(막대 연산 워밍업) → 하단 액션 바 sticky 고정 확인
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('연산 워밍업')); b.querySelector('.tl-info').click(); }""")
    pg.wait_for_selector('#editTitle'); pg.wait_for_timeout(200)
    sticky = pg.evaluate("""() => {
      const sheet=document.querySelector('#modalRoot .sheet');
      const bar=sheet.querySelector('.sheet-actions'); const cs=getComputedStyle(bar);
      const btns=[...bar.querySelectorAll('.btn')].map(b=>{ const r=b.getBoundingClientRect(); const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
        return { txt:b.textContent.trim(), inView: r.top>=0 && r.bottom<=innerHeight, hit: el ? (el.closest('.btn')===b) : false }; });
      return { pos: cs.position, bottom: cs.bottom, bg: cs.backgroundColor, scrollTop: sheet.scrollTop, scrollable: sheet.scrollHeight>sheet.clientHeight, btns };
    }""")
    R.ok('L.05 편집 시트 하단 액션 바(취소|복사|삭제|저장) sticky · 스크롤 없이(scrollTop 0) 4버튼 뷰포트 안·히트 정상', sticky['pos'] == 'sticky' and sticky['bottom'] == '0px' and sticky['scrollTop'] == 0 and sticky['scrollable'] and [b['txt'] for b in sticky['btns']] == ['취소', '복사', '삭제', '저장'] and all(b['inView'] and b['hit'] for b in sticky['btns']), sticky)
    pg.screenshot(path=str(SHOTS / 'live-03-edit-sticky.png'))
    # 복사 → 복사본 추가 시트 (바로 추가되지 않음 · ripple 기본 꺼짐)
    pg.click('#editCopy'); pg.wait_for_timeout(450)
    copyi = pg.evaluate("""() => { const q=s=>document.querySelector(s); const n=q('#copyNote'); const r=n?n.getBoundingClientRect():null;
      return { title:q('.sheet-title').textContent.trim(), note:n?n.textContent.trim():null, noteInView: r?(r.top>=0&&r.bottom<=innerHeight):false,
        ripple:q('#editRipple').checked, start:q('#editStart').value, titleVal:q('#editTitle').value, dur:q('#editDurTxt').textContent.trim(),
        btns:[...document.querySelectorAll('#modalRoot .sheet-actions .btn')].map(e=>e.textContent.trim()), n:HB.getSched().length }; }""")
    R.ok('L.06 복사 탭 → 복사본 추가 시트(안내 1줄·내용 그대로·시작 09:05·ripple 기본 꺼짐·취소|저장) · 일정은 아직 21블록', copyi['title'] == '복사본 추가' and copyi['note'] == '복사한 일정이에요 — 원하는 시간을 골라 저장하세요' and copyi['noteInView'] and copyi['ripple'] is False and copyi['start'] == '09:05' and copyi['titleVal'] == '연산 워밍업' and copyi['dur'] == '40분' and copyi['btns'] == ['취소', '저장'] and copyi['n'] == 21, copyi)
    pg.screenshot(path=str(SHOTS / 'live-04-copy-sheet.png'))
    # 취소 → 무변화
    pg.click('#modalRoot .sheet [data-mclose]'); pg.wait_for_timeout(300)
    R.ok('L.07 복사본 시트 취소 → 시트 닫힘 · 일정 21블록 변화 없음', (not pg.is_visible('#modalRoot .sheet')) and pg.evaluate('HB.getSched().length') == 21 and pg.evaluate('HB.getSched()[2].start') == 505)
    # 다시 복사 → ripple 체크 → 저장 → 09:05 삽입 + 뒤 일정 40분 밀림 + Undo 토스트
    pg.evaluate("""() => { const b=[...document.querySelectorAll('.tl-block')].find(e => e.querySelector('.tl-title').textContent.includes('연산 워밍업')); b.querySelector('.tl-info').click(); }""")
    pg.wait_for_selector('#editCopy'); pg.wait_for_timeout(150)
    pg.click('#editCopy'); pg.wait_for_timeout(350)
    pg.check('#editRipple'); pg.wait_for_timeout(80); pg.click('#editSave'); pg.wait_for_timeout(500)
    sc = pg.evaluate('HB.getSched()'); cp = sc[3] if len(sc) > 3 else {}
    R.ok('L.08 ripple 체크 복사 저장 → 09:05 복사본(새 copy id)·수학 개념 09:45·취침 21:40 · “블록을 복사했어요 [되돌리기]”', len(sc) == 22 and cp.get('start') == 545 and cp.get('dur') == 40 and cp.get('title') == '연산 워밍업' and cp.get('id', '').startswith('copy') and sc[4]['start'] == 585 and sc[-1]['start'] == 1300 and '블록을 복사했어요' in toast_txt(pg) and pg.inner_text('#toastAct') == '되돌리기', (len(sc), cp.get('start'), cp.get('id'), toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'live-05-copy-saved.png'))
    # 복사본 삭제 → 밀려 내려간 뒤 일정 40분 위로 복귀 + 토스트
    pg.evaluate("""(id) => { const b=document.querySelector('.tl-block[data-id="' + id + '"]'); if (!b) throw new Error('no copy block'); b.querySelector('.tl-info').click(); }""", cp.get('id'))
    pg.wait_for_selector('#editDelete'); pg.wait_for_timeout(150)
    pg.click('#editDelete'); pg.wait_for_timeout(500)
    sc2 = pg.evaluate('HB.getSched()')
    R.ok('L.09 복사본 삭제 → 21블록 · 수학 개념 09:05·취침 21:00 복귀 · “블록을 지우고 뒤 일정을 40분 당겼어요 [되돌리기]”', len(sc2) == 21 and sc2[3]['start'] == 545 and sc2[-1]['start'] == 1260 and pg.inner_text('#toastMsg') == '블록을 지우고 뒤 일정을 40분 당겼어요' and pg.inner_text('#toastAct') == '되돌리기', (len(sc2), sc2[3]['start'] if len(sc2) > 3 else None, toast_txt(pg)))
    pg.screenshot(path=str(SHOTS / 'live-06-delete-pulled.png'))
    pg.click('#toastAct'); pg.wait_for_timeout(450)
    sc3 = pg.evaluate('HB.getSched()')
    R.ok('L.10 되돌리기 → 22블록 복원(수학 개념 09:45)', len(sc3) == 22 and sc3[4]['start'] == 585, (len(sc3), sc3[4]['start'] if len(sc3) > 4 else None))
    # 뒤로가기: 막대 보기 → 카드 목록
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('L.11 뒤로가기: 막대 보기 → 카드 목록 복귀 · 앱 유지(22카드)', pg.evaluate('HB.S.view') == 'cards' and pg.evaluate('HB.S.tab') == 'schedule' and pg.eval_on_selector_all('#schedBody .block-card', 'e=>e.length') == 22 and pg.evaluate("HB.navState().depth") == 1, pg.evaluate('HB.navState()'))
    # 뒤로가기: 타이머 탭 → 일정 탭
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('L.12 뒤로가기: 타이머 탭 → 일정 탭 복귀', pg.evaluate('HB.S.tab') == 'schedule' and pg.evaluate("HB.navState().layers") == 0, pg.evaluate('HB.navState()'))
    # 루트 뒤로가기 → 종료 대신 안내 토스트
    pg.wait_for_timeout(600)
    pg.evaluate('history.back()'); pg.wait_for_timeout(500)
    R.ok('L.13 루트 뒤로가기 → “한 번 더 누르면 종료돼요” 토스트 · 앱 유지', '한 번 더 누르면 종료돼요' in pg.inner_text('#toastMsg') and pg.is_visible('#toast.show') and pg.evaluate('HB.S.tab') == 'schedule', pg.inner_text('#toastMsg'))
    pg.screenshot(path=str(SHOTS / 'live-07-back-toast.png'))
    # 타이머 · 잔소리 스모크
    pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(300)
    pg.click('#timerStart'); pg.wait_for_timeout(400)
    R.ok('L.14 타이머 시작 → 작동', '일시정지' in pg.inner_text('#timerStart') and bool(pg.query_selector('#ttWedge')))
    pg.click('#timerStart'); pg.wait_for_timeout(200)
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(300)
    R.ok('L.15 잔소리: 수학 멘트·4톤·4단계 표시', '수학 집중 시간이에요' in pg.inner_text('#nagBigMsg') and pg.eval_on_selector_all('.tone-card', 'els => els.length') == 4 and pg.eval_on_selector_all('.stage-card', 'els => els.length') == 4)
    # 서비스워커: haru-block-v3 등록 · 옛 haru-block-v1/v2 캐시 없음
    sw = pg.evaluate("async () => { try { const reg = await navigator.serviceWorker.ready; return { ok: true, scope: reg.scope }; } catch(e) { return { ok: false, err: String(e) }; } }")
    pg.wait_for_timeout(800)
    keys = pg.evaluate('async () => await caches.keys()')
    R.ok('L.16 라이브 서비스워커 haru-block-v3 등록 · 옛 haru-block-v1/v2 캐시 없음', sw.get('ok') and 'haru-block-v3' in keys and 'haru-block-v2' not in keys and 'haru-block-v1' not in keys, (sw, keys))
    R.ok('L.17 라이브 콘솔 오류 0', len([e for e in errs if 'AudioContext' not in e]) == 0, errs[:4])
    try: ctx.close(); br.close()
    except Exception: pass

p, t = R.summary()
pathlib.Path(HERE / 'results-live.json').write_text(json.dumps({'pass': p, 'total': t, 'hashes': hashes, 'errors': R.errors, 'results': R.results}, ensure_ascii=False, indent=1), encoding='utf-8')
sys.exit(0 if p == t else 1)
