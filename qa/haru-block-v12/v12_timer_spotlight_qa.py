# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v12 (v2.10 / haru-block-v12) — 타이머 실시간 동기화 + 원래/보정 토글 + 중앙 스포트라이트/원근감/첫 진입 QA.
F. 타이머: 자정 넘김 취침(21:30–07:00+1) 00:29:00 → 카드·상단 헤더·타이머 탭·팝업·대기화면 6:31:xx · 31% 일치
   · 원래 시간(기본) 실시간 감소 · 일시정지/새로 시작/+5분 → 내 타이머 자동 전환 · 토글 왕복 독립 유지 · 블록 전환 자동 추적
G. 스포트라이트: 첫 진입(fresh load) 취침 마지막 카드 세로 정중앙(±20px) · 📍 지금으로 숨김 · 우측 하단 위치 · 대시보드 스크롤 시 겹침 0
   · 팝업 강조(scale 1.035 · 2.5px 브랜드 테두리 · 깊은 그림자) · 1단계 인접 .955/.84 · 2단계+ .93/.74 · reduced-motion
"""
import sys, json, time, datetime, re, pathlib
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v12')
from common import HERE, SHOTS, launch, new_page, goto_retry, Runner, serve
from playwright.sync_api import sync_playwright

APP = pathlib.Path('/workspace/work/happystudy/haru-block')
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"
URL_APP = 'http://127.0.0.1:8990/happystudy/haru-block/'


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def fresh(br, w, h, dt, init_script=NOAUDIO, settle=650):
    ctx, pg, errs = new_page(br, width=w, height=h, init_script=init_script)
    pg.clock.install(time=dt)
    goto_retry(pg, URL_APP)
    pg.wait_for_function('window.__hbReady === true', timeout=20000)
    pg.wait_for_timeout(settle)
    return ctx, pg, errs


def now_shot(pg):
    """현재 화면 상태(카드·헤더·타이머 탭·대기화면 공통 지표)"""
    return pg.evaluate("""() => {
      const q = s => document.querySelector(s);
      const card = q('#schedBody .block-card.is-spotlight');
      const cr = card ? card.getBoundingClientRect() : null;
      const head = q('#appHeader').getBoundingClientRect(), tb = q('#tabbar').getBoundingClientRect();
      const want = head.height + (innerHeight - tb.height - head.height) / 2;
      const j = q('#nowJump'), jr = j.getBoundingClientRect();
      return {
        mode: q('.tm-seg.active') ? q('.tm-seg.active').dataset.tmode : '',
        topTime: q('#topTimerTime').textContent.trim(), topLabel: q('#topTimerLabel').textContent.trim(), topCls: q('#topTimerBtn').className, topBadge: !q('#topTimerBadge').hidden,
        cardTitle: card ? card.querySelector('.card-title').textContent.trim() : '', cardMeta: card && card.querySelector('.spot-meta') ? card.querySelector('.spot-meta').innerText.replace(/\\s+/g, ' ').trim() : '',
        cardProg: card && card.querySelector('.card-prog i') ? card.querySelector('.card-prog i').style.width : '', cardPill: card && card.querySelector('.now-pill') ? card.querySelector('.now-pill').textContent.trim() : '',
        diff: cr ? Math.round(Math.abs((cr.top + cr.height / 2) - want)) : -1, cardTop: cr ? Math.round(cr.top) : 0, cardBottom: cr ? Math.round(cr.bottom) : 0,
        jumpShow: j.classList.contains('show'), jump: { l: Math.round(jr.left), r: Math.round(jr.right), t: Math.round(jr.top), b: Math.round(jr.bottom) },
        timerTime: q('#timerTime') ? q('#timerTime').textContent.trim() : '', timerState: q('#timerState') ? q('#timerState').textContent.trim() : '',
        timerTitle: q('.timer-title') ? q('.timer-title').textContent.trim() : '', timerSub: q('.timer-sub') ? q('.timer-sub').textContent.trim() : '',
        timerStart: q('#timerStart') ? q('#timerStart').textContent.trim() : '', timerBadge: q('#timerBadge') ? !q('#timerBadge').hidden : null,
        standRemain: q('#standRemain') ? q('#standRemain').innerText.replace(/\\s+/g, ' ').trim() : '', standPct: q('.stand-pct') ? q('.stand-pct').textContent.trim() : '',
        standTt: q('#standTtTime') ? q('#standTtTime').textContent.trim() : '', standTtLbl: q('#standTtLbl') ? q('#standTtLbl').textContent.trim() : '', standTtBadge: q('#standTtBadge') ? !q('#standTtBadge').hidden : null,
        standStart: q('#stStart') ? q('#stStart').textContent.trim() : '', standNow: q('#standNow') ? q('#standNow').innerText.replace(/\\s+/g, ' ').trim() : '',
        sw: document.documentElement.scrollWidth, vw: innerWidth, vh: innerHeight, tbTop: Math.round(tb.top)
      };
    }""")


def set_sleep_2130(pg):
    """기본 일과의 취침 블록을 실제 사용자처럼 21:30–07:00⁺¹(9시간 30분 = 570분)으로 맞춘다"""
    r = pg.evaluate("""() => { const s = HB.getSched(); const b = s.find(x => x.title === '취침'); if (!b) return null; b.start = 1290; b.dur = 570; const ok = HB.saveSched(HB.S.mode, s); return { ok, start: b.start, dur: b.dur }; }""")
    return r


# ═════════════════════════════ F. 타이머 실시간 동기화 ═════════════════════════════
def sec_timer(pw):
    br = launch(pw)
    try:
        # 1) 00:29:00 · 취침 21:30–07:00⁺¹ 로 맞추고 새로 연다
        ctx, pg, errs = fresh(br, 390, 844, datetime.datetime(2026, 12, 24, 0, 28, 57, tzinfo=KST), settle=300)
        sl = set_sleep_2130(pg)
        R.ok('F.00 준비: 취침 블록 21:30–07:00⁺¹ (1290–1860분 · 570분)', sl and sl['ok'] and sl['start'] == 1290 and sl['dur'] == 570, sl)
        pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(200)
        # 00:28:59 에 멈춘 뒤 정확히 1초 진행 → 00:29:00 (틱이 화면을 다시 그림). 이후 run_for 로 초 단위 결정론적으로 진행
        pg.clock.pause_at(datetime.datetime(2026, 12, 24, 0, 28, 59, tzinfo=KST))
        pg.clock.run_for(1000); pg.wait_for_timeout(250)
        c0 = now_shot(pg)
        R.ok('F.01 [카드 목록] 00:29 기본 상태: 취침 스포트라이트 · 지금 배지 · “6시간 31분 남음 · 31% 진행” · 진행 바 31%',
             c0['cardTitle'] == '취침' and c0['cardPill'] == '지금' and '6시간 31분 남음' in c0['cardMeta'] and '31% 진행' in c0['cardMeta'] and c0['cardProg'] == '31%', c0['cardMeta'])
        R.ok('F.02 [상단 헤더] 원래 시간(기본): 6:31:00 · 진행 중 · running · 보정 배지 없음',
             c0['topTime'] == '6:31:00' and c0['topLabel'] == '진행 중' and 'running' in c0['topCls'] and c0['topBadge'] is False, (c0['topTime'], c0['topLabel'], c0['topBadge']))
        # 타이머 탭
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(500)
        c1 = now_shot(pg)
        R.ok('F.03 [타이머 탭] 6:31:00 · 집중하는 중… · 취침 · 21:30–07:00 · 버튼 ⏸ 일시정지 · 기본=원래 시간 · 보정 배지 숨김',
             c1['timerTime'] == '6:31:00' and c1['timerState'] == '집중하는 중…' and c1['timerTitle'] == '취침' and '21:30 – 07:00' in c1['timerSub'] and c1['timerStart'] == '⏸ 일시정지' and c1['mode'] == 'real' and c1['timerBadge'] is False, (c1['timerTime'], c1['timerState'], c1['timerTitle'], c1['timerSub'], c1['timerStart'], c1['mode']))
        tg = pg.evaluate("""() => ({ segs: [...document.querySelectorAll('#timerModeSeg .tm-seg')].map(b => b.textContent.trim()), h: [...document.querySelectorAll('#timerModeSeg .tm-seg')].map(b => Math.round(b.getBoundingClientRect().height)), hint: document.querySelector('#timerHint').textContent.trim(), sw: document.documentElement.scrollWidth })""")
        R.ok('F.04 토글 “원래 시간 | 내 타이머” 2단 세그먼트 46px · 안내 문구 · 넘침 0', tg['segs'] == ['🕒 원래 시간', '✋ 내 타이머'] and all(h >= 44 for h in tg['h']) and '실제 시계' in tg['hint'] and tg['sw'] == 390, tg)
        pg.screenshot(path=str(SHOTS / 'v12-06-timer-sync-390.png'))
        # 타이머 팝업
        pg.click('#topTimerBtn'); pg.wait_for_selector('#modalRoot .timer-pop'); pg.wait_for_timeout(350)
        pp = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .timer-pop'); return { time: s.querySelector('#timerTime').textContent.trim(), state: s.querySelector('#timerState').textContent.trim(), title: s.querySelector('.timer-title').textContent.trim(), seg: [...s.querySelectorAll('.tm-seg')].map(b => b.dataset.tmode + ':' + b.classList.contains('active')), badge: !s.querySelector('#timerBadge').hidden, start: s.querySelector('#timerStart').textContent.trim(), top: document.querySelector('#topTimerTime').textContent.trim() }; }""")
        R.ok('F.05 [타이머 팝업] 6:31:00 · 집중하는 중… · 취침 · 토글 포함 · 상단과 일치', pp['time'] == '6:31:00' and pp['state'] == '집중하는 중…' and pp['title'] == '취침' and pp['seg'] == ['real:true', 'manual:false'] and pp['badge'] is False and pp['start'] == '⏸ 일시정지' and pp['top'] == '6:31:00', pp)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
        # 대기화면
        pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(500)
        c2 = now_shot(pg)
        R.ok('F.06 [대기화면] 취침 · 6시간 31분 남았어요 · 31% · 미니 타이머 6:31:00 남음 · 보정 배지 숨김 · 버튼 ⏸ 일시정지',
             '취침' in c2['standNow'] and '6시간 31분' in c2['standRemain'] and c2['standPct'] == '31%' and c2['standTt'] == '6:31:00' and c2['standTtLbl'] == '남음' and c2['standTtBadge'] is False and c2['standStart'] == '⏸ 일시정지', c2['standNow'][:80])
        # 실제 시간 흐르면 자동 감소
        pg.clock.run_for(5000); pg.wait_for_timeout(300)
        c3 = now_shot(pg)
        R.ok('F.07 아무것도 안 눌러도 5초 뒤 실제 시계처럼 감소: 대기화면·상단 6:30:55', c3['standTt'] == '6:30:55' and c3['topTime'] == '6:30:55' and c3['topLabel'] == '진행 중', (c3['standTt'], c3['topTime']))
        # 타이머 탭으로 돌아와 확인
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(450)
        c4 = now_shot(pg)
        R.ok('F.08 타이머 탭도 6:30:55 로 함께 감소', c4['timerTime'] == '6:30:55', c4['timerTime'])

        # 2) 토글 왕복 · 독립 유지
        pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(350)
        m1 = now_shot(pg)
        R.ok('F.09 “내 타이머” 탭 → 조작 전엔 블록 전체 길이 9:30:00 · 준비됐어요 · 보정 배지 표시 · 상단 9:30:00 대기+보정',
             m1['mode'] == 'manual' and m1['timerTime'] == '9:30:00' and m1['timerState'] == '준비됐어요' and m1['timerBadge'] is True and m1['topTime'] == '9:30:00' and m1['topLabel'] == '대기' and m1['topBadge'] is True, (m1['timerTime'], m1['timerState'], m1['topTime'], m1['topLabel'], m1['topBadge']))
        pg.click('#timerModeSeg .tm-seg[data-tmode="real"]'); pg.wait_for_timeout(350)
        m2 = now_shot(pg)
        R.ok('F.10 “원래 시간” 탭 → 실제 시각 기준 6:30:55 · 집중하는 중… · 보정 배지 숨김', m2['mode'] == 'real' and m2['timerTime'] == '6:30:55' and m2['timerState'] == '집중하는 중…' and m2['timerBadge'] is False and m2['topBadge'] is False, (m2['mode'], m2['timerTime'], m2['topBadge']))
        pg.clock.run_for(10000); pg.wait_for_timeout(300)
        m3 = now_shot(pg)
        R.ok('F.11 원래 시간에서 10초 경과 → 6:30:45 (내 타이머는 조작 전 9:30:00 그대로)', m3['timerTime'] == '6:30:45', m3['timerTime'])

        # 3) 일시정지 → 내 타이머 전환 (실제 남은 시간에서 멈춤)
        pg.click('#timerStart'); pg.wait_for_timeout(350)
        p1 = now_shot(pg)
        gt1 = pg.evaluate('HB.getTimer()')
        R.ok('F.12 원래 시간에서 ⏸ 일시정지 → 내 타이머 자동 전환 · 6:30:45 에 멈춤 · 일시정지됨 · 상단 일시정지+보정',
             p1['mode'] == 'manual' and p1['timerTime'] == '6:30:45' and p1['timerState'] == '일시정지됨' and p1['timerStart'] == '▶ 시작' and p1['timerBadge'] is True and p1['topLabel'] == '일시정지' and 'paused' in p1['topCls'] and p1['topBadge'] is True and p1['topTime'] == '6:30:45' and gt1 and gt1['running'] is False and gt1['total'] == 34200 and gt1['extra'] == 0, (p1['mode'], p1['timerTime'], p1['timerState'], p1['topLabel'], p1['topBadge']))
        pg.clock.run_for(4000); pg.wait_for_timeout(300)
        p2 = now_shot(pg)
        R.ok('F.13 일시정지 4초 뒤에도 6:30:45 그대로 · 상단도 그대로', p2['timerTime'] == '6:30:45' and p2['topTime'] == '6:30:45' and p2['topLabel'] == '일시정지', (p2['timerTime'], p2['topTime']))
        pg.click('#timerModeSeg .tm-seg[data-tmode="real"]'); pg.wait_for_timeout(350)
        p3 = now_shot(pg)
        R.ok('F.14 “원래 시간”으로 보기 → 실제 시각 기준 6:30:41 · 진행 중 · 보정 배지 없음', p3['mode'] == 'real' and p3['timerTime'] == '6:30:41' and p3['timerState'] == '집중하는 중…' and p3['topLabel'] == '진행 중' and p3['topBadge'] is False, (p3['timerTime'], p3['topLabel']))
        pg.clock.run_for(2000); pg.wait_for_timeout(250)
        p4 = now_shot(pg)
        pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(350)
        p5 = now_shot(pg)
        R.ok('F.15 두 값 독립 유지: 원래 시간 6:30:39 ↘ · 내 타이머는 멈춘 6:30:45 그대로', p4['timerTime'] == '6:30:39' and p5['timerTime'] == '6:30:45' and p5['timerState'] == '일시정지됨' and p5['timerBadge'] is True, (p4['timerTime'], p5['timerTime']))

        # 4) 재개 → +5분 → 일시정지 → ↺ 새로 시작 → ▶ 시작
        pg.click('#timerStart'); pg.wait_for_timeout(300)
        pg.clock.run_for(3000); pg.wait_for_timeout(300)
        q1 = now_shot(pg)
        R.ok('F.16 내 타이머 ▶ 시작 → 3초 뒤 6:30:42 · 집중하는 중…', q1['timerTime'] == '6:30:42' and q1['timerState'] == '집중하는 중…' and q1['timerStart'] == '⏸ 일시정지' and q1['topTime'] == '6:30:42' and q1['topLabel'] == '진행 중', (q1['timerTime'], q1['timerState']))
        pg.click('#timerPlus'); pg.wait_for_timeout(300)
        q2 = now_shot(pg); gt2 = pg.evaluate('HB.getTimer()')
        R.ok('F.17 ＋5분(내 타이머) → 6:35:4x · total 34500 · extra 300 · 계속 진행', q2['timerTime'] == '6:35:42' and gt2['total'] == 34500 and gt2['extra'] == 300 and gt2['base'] == 34200 and gt2['running'] is True, (q2['timerTime'], gt2))
        pg.click('#timerStart'); pg.wait_for_timeout(250)
        q3a = now_shot(pg)['timerTime']
        pg.clock.run_for(2000); pg.wait_for_timeout(250)
        q3 = now_shot(pg)
        R.ok('F.18 일시정지 → 6:35:4x 에 멈춤(2초 뒤에도 그대로) · 상단 일시정지', q3['timerTime'] == q3a and q3a == '6:35:42' and q3['timerState'] == '일시정지됨' and q3['topLabel'] == '일시정지', q3['timerTime'])
        pg.click('#timerReset'); pg.wait_for_timeout(350)
        q4 = now_shot(pg); gt3 = pg.evaluate('HB.getTimer()')
        R.ok('F.19 ↺ 새로 시작(리셋) → 내 타이머 전체 길이 9:30:00 준비됐어요 · total 34200 · extra 0 · 보정 배지 유지',
             q4['timerTime'] == '9:30:00' and q4['timerState'] == '준비됐어요' and q4['mode'] == 'manual' and gt3['total'] == 34200 and gt3['extra'] == 0 and gt3['running'] is False and q4['topTime'] == '9:30:00' and q4['topLabel'] == '대기' and q4['topBadge'] is True, (q4['timerTime'], q4['timerState'], gt3))
        pg.click('#timerStart'); pg.clock.run_for(4000); pg.wait_for_timeout(300)
        q5 = now_shot(pg)
        R.ok('F.20 새로 시작한 내 타이머 ▶ 시작 → 4초 뒤 9:29:56 (전체 길이에서 카운트다운)', q5['timerTime'] == '9:29:56' and q5['timerState'] == '집중하는 중…', q5['timerTime'])

        # 5) 대기화면 · 팝업도 내 타이머 기준 + 보정 배지
        pg.click('#tabbarInner [data-tab="stand"]'); pg.wait_for_timeout(450)
        s1 = now_shot(pg)
        R.ok('F.21 대기화면(내 타이머): 9:29:56 남음 · 보정 타이머 라벨 · 미니 9:29:56 + 보정 배지 · 버튼 ⏸ 일시정지',
             s1['standTt'] == '9:29:56' and s1['standTtLbl'] == '남음' and s1['standTtBadge'] is True and '보정 타이머' in s1['standNow'] and s1['standStart'] == '⏸ 일시정지' and s1['topBadge'] is True, (s1['standTt'], s1['standTtBadge'], s1['standStart']))
        pg.click('#standTimerBtn'); pg.wait_for_selector('#modalRoot .timer-pop'); pg.wait_for_timeout(350)
        s2 = pg.evaluate("""() => { const s = document.querySelector('#modalRoot .timer-pop'); return { time: s.querySelector('#timerTime').textContent.trim(), mode: s.querySelector('.tm-seg.active').dataset.tmode, badge: !s.querySelector('#timerBadge').hidden }; }""")
        R.ok('F.22 대기화면 타이머 버튼 → 팝업도 내 타이머 9:29:56 · 보정 배지', s2['time'] == '9:29:56' and s2['mode'] == 'manual' and s2['badge'] is True, s2)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)

        # 6) 블록이 바뀌면 원래 시간은 자동으로 다음 블록 실제 남은 시간으로
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(350)
        pg.click('#timerModeSeg .tm-seg[data-tmode="real"]'); pg.wait_for_timeout(300)
        rp = now_shot(pg)
        pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(300)
        mp = now_shot(pg)
        R.ok('F.22b 토글 왕복 독립: 원래 시간 6:30:32(진행 중·보정 숨김) ↔ 내 타이머 9:29:56(진행 중·보정 표시)',
             rp['mode'] == 'real' and rp['timerTime'] == rp['topTime'] and rp['timerTime'].startswith('6:30:3') and rp['timerBadge'] is False and rp['topBadge'] is False and mp['mode'] == 'manual' and mp['timerTime'] == '9:29:56' and mp['timerState'] == '집중하는 중…' and mp['timerBadge'] is True, (rp['timerTime'], rp['topTime'], rp['timerBadge'], mp['timerTime'], mp['timerBadge']))
        pg.click('#timerModeSeg .tm-seg[data-tmode="real"]'); pg.wait_for_timeout(300)
        pg.clock.pause_at(datetime.datetime(2026, 12, 24, 7, 30, 5, tzinfo=KST))
        pg.clock.run_for(1200); pg.wait_for_timeout(450)
        b1 = now_shot(pg)
        R.ok('F.23 원래 시간: 07:30:06 블록 전환 → 타이머가 자동으로 새 블록(기상 & 씻기, 아침 식사 40분) · 39:5x 남음 · 진행 중',
             b1['timerTitle'] == '기상 & 씻기, 아침 식사' and re.match(r'^39:5[345]$', b1['timerTime']) is not None and b1['timerState'] == '집중하는 중…' and b1['topTime'] == b1['timerTime'] and b1['topLabel'] == '진행 중', (b1['timerTitle'], b1['timerTime'], b1['topTime']))
        pg.click('#tabbarInner [data-tab="schedule"]'); pg.wait_for_timeout(550)
        b2 = pg.evaluate("""() => ({ card: document.querySelector('#schedBody .block-card.is-spotlight .card-title').textContent.trim(), cardMeta: document.querySelector('#schedBody .block-card.is-spotlight .spot-meta').innerText.replace(/\\s+/g, ' ').trim(), timer: HB.computeTimer().block.title, top: document.querySelector('#topTimerTime').textContent.trim(), topLbl: document.querySelector('#topTimerLabel').textContent.trim() })""")
        pg.click('#tabbarInner [data-tab="timer"]'); pg.wait_for_timeout(400)
        b2['ttime'] = pg.inner_text('#timerTime')
        R.ok('F.24 블록 전환 뒤 원래 시간: 카드 목록·상단·타이머 탭이 모두 새 블록(기상 & 씻기, 아침 식사) · 같은 실제 남은 시간(39:5x) · 40분 남음',
             b2['timer'] == '기상 & 씻기, 아침 식사' and b2['card'] == b2['timer'] and '40분' in b2['cardMeta'] and b2['ttime'].startswith('39:5') and b2['top'] == b2['ttime'] and b2['topLbl'] == '진행 중', b2)
        R.ok('F.25 타이머 흐름 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:4])
        # 7시간 뒤(07:30)에는 저장된 내 타이머는 시간 종료 상태
        pg.click('#timerModeSeg .tm-seg[data-tmode="manual"]'); pg.wait_for_timeout(350)
        b3 = now_shot(pg)
        R.ok('F.26 07:30 점프 뒤 내 타이머 토글: 저장된 취침 보정 타이머는 7시간 흘러 2:29:1x 남음(독립 보존)', b3['mode'] == 'manual' and b3['timerTitle'] == '취침' and b3['timerBadge'] is True and re.match(r'^2:29:\d\d$', b3['timerTime']) is not None and b3['timerState'] == '집중하는 중…', (b3['timerTitle'], b3['timerTime'], b3['timerState']))
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


# ═════════════════════════════ G. 스포트라이트 · 원근감 · 첫 진입 ═════════════════════════════
def sec_spotlight(pw):
    br = launch(pw)
    try:
        # 1) 390×844 · 00:33 · 완전 새 진입 (수동 스크롤 0회)
        ctx, pg, errs = fresh(br, 390, 844, datetime.datetime(2026, 12, 24, 0, 33, 0, tzinfo=KST), settle=750)
        g0 = now_shot(pg)
        R.ok('G.01 fresh load 390: 마지막 카드 취침이 화면 세로 정중앙(오차 20px 이내) — 수동 스크롤 0회',
             g0['cardTitle'] == '취침' and g0['diff'] <= 20 and g0['cardTop'] >= 60 and g0['cardBottom'] <= g0['tbTop'] + 4, (g0['cardTitle'], g0['diff'], g0['cardTop'], g0['cardBottom'], g0['tbTop']))
        R.ok('G.02 fresh load: 📍 지금으로 버튼 숨김(겹침 0) · 가로 넘침 0', g0['jumpShow'] is False and g0['sw'] == 390, (g0['jumpShow'], g0['sw']))
        pg.screenshot(path=str(SHOTS / 'v12-08-fresh-load-390.png'))
        pg.screenshot(path=str(SHOTS / 'v12-07-spotlight-popup-390.png'))

        # 2) 팝업 강조 스타일 · 얕은 세로 원근감(1단계 / 2단계+)
        st = pg.evaluate("""() => { const cards = [...document.querySelectorAll('#schedBody .block-card')]; const spot = cards.find(c => c.classList.contains('is-spotlight')); const idx = cards.indexOf(spot);
          const gs = e => { const cs = getComputedStyle(e); const m = cs.transform; let s = 1; const mm = /matrix\\(([^)]+)\\)/.exec(m); if (mm) { const a = mm[1].split(',').map(Number); s = Math.sqrt(a[0]*a[0] + a[1]*a[1]); } return { cls: e.className, scale: Math.round(s * 1000) / 1000, op: Math.round(parseFloat(cs.opacity) * 100) / 100, z: cs.zIndex, bw: cs.borderTopWidth, bc: cs.borderTopColor, shadow: cs.boxShadow, trans: cs.transitionProperty + ' ' + cs.transitionDuration, h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width), title: e.querySelector('.card-title').textContent.trim(), titleVis: e.querySelector('.card-title').getBoundingClientRect().height > 0 }; };
          const prev = cards[idx - 1], next = cards[idx + 1], far = cards[0];
          return { n: cards.length, idx, spot: gs(spot), prev: gs(prev), next: next ? gs(next) : null, far: gs(far), countSpot: document.querySelectorAll('.block-card.is-spotlight').length, countAdj: document.querySelectorAll('.block-card.is-adj').length, countFar: document.querySelectorAll('.block-card.is-far').length,
            spotRect: (() => { const r = spot.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width) }; })(),
            prevRect: (() => { const r = prev.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width), b: Math.round(r.bottom) }; })(), spotTop: Math.round(spot.getBoundingClientRect().top),
            prevTitleIn: (() => { const r = prev.querySelector('.card-title').getBoundingClientRect(); return r.height > 0 && r.top >= 0 && r.bottom <= innerHeight; })(), pill: (() => { const p = spot.querySelector('.now-pill'); const cs = p ? getComputedStyle(p) : null; return cs ? { bg: cs.backgroundColor, color: cs.color, fw: cs.fontWeight, border: cs.borderTopWidth } : null; })(),
            meta: (() => { const b = spot.querySelector('.spot-meta b'); const p = spot.querySelector('.spot-pct'); return { bColor: b ? getComputedStyle(b).color : '', bSize: b ? getComputedStyle(b).fontSize : '', pBg: p ? getComputedStyle(p).backgroundColor : '' }; })() }; }""")
        sp = st['spot']
        R.ok('G.03 • 지금 카드 팝업: scale 1.035 · opacity 1 · z-index 4 · 2.5px 브랜드 테두리 · 깊은 입체 그림자 · 가로 잘림 0',
             abs(sp['scale'] - 1.035) <= 0.003 and sp['op'] == 1 and sp['z'] == '4' and sp['bw'] == '3px' and 'rgb(235, 101, 52)' in sp['bc'] and 'rgba(28, 22, 18, 0.18) 0px 18px 40px' in sp['shadow'] and 'rgba(242, 107, 46, 0.16) 0px 4px 14px' in sp['shadow'] and st['spotRect']['l'] >= 0 and st['spotRect']['r'] <= 390, (sp['scale'], sp['op'], sp['z'], sp['bw'], sp['bc'], sp['shadow'][:90], st['spotRect']))
        nxt = st['next'] or st['prev']
        R.ok('G.04 1단계 인접 카드: scale 0.955 · opacity 0.84 · 내용 100% 읽힘(제목 화면 안) · 겹침 없음 · 인접 1장',
             abs(st['prev']['scale'] - 0.955) <= 0.003 and abs(nxt['scale'] - 0.955) <= 0.003 and st['prev']['op'] == 0.84 and nxt['op'] == 0.84 and st['prev']['titleVis'] and nxt['titleVis'] and st['prevTitleIn'] and st['prevRect']['b'] <= st['spotTop'] + 2 and st['countAdj'] == 1, (st['prev']['scale'], st['prev']['op'], nxt['scale'], nxt['op'], st['prevRect'], st['spotTop']))
        R.ok('G.05 2단계+ 먼 카드: scale 0.93 · opacity 0.74 · 제목 표시', abs(st['far']['scale'] - 0.93) <= 0.003 and st['far']['op'] == 0.74 and st['far']['titleVis'] and st['countFar'] == st['n'] - 2, (st['far']['scale'], st['far']['op'], st['countFar'], st['n']))
        R.ok('G.06 스크롤 트랜지션: transform·opacity·box-shadow 0.22s ease',
             'transform' in sp['trans'] and 'opacity' in sp['trans'] and 'box-shadow' in sp['trans'] and '0.22s' in sp['trans'], sp['trans'])
        R.ok('G.07 • 지금 배지·남은 시간·% 진행 바 선명한 브랜드 강조(배지 브랜드 배경+짙은 글자 · 남은 시간/진행률 브랜드 컬러)',
             st['pill'] and st['pill']['bg'] == 'rgb(235, 101, 52)' and 'rgb(36, 16, 6)' in st['pill']['color'] and int(st['pill']['fw']) >= 800 and 'rgb(184, 67, 27)' in st['meta']['bColor'] and float(st['meta']['bSize'].replace('px', '')) >= 18, (st['pill'], st['meta']))

        # 3) 위로 스크롤 → 대시보드 + 📍 지금으로 우측 하단 · 되돌리기와 겹침 0 · 끌어내림 없음
        pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(450)
        j1 = pg.evaluate("""() => { const b = document.querySelector('#nowJump'); const r = b.getBoundingClientRect(); const u = document.querySelector('#undoBtn').getBoundingClientRect(); const a = document.querySelector('#addBtn').getBoundingClientRect(); const tb = document.querySelector('#tabbar').getBoundingClientRect();
          const hit = (x, y) => !(x.r <= y.l || x.l >= y.r || x.b <= y.t || x.t >= y.b);
          const R = e => ({ l: Math.round(e.left), r: Math.round(e.right), t: Math.round(e.top), b: Math.round(e.bottom) }); const jr = R(r), ur = R(u), ar = R(a), tr = R(tb);
          return { show: b.classList.contains('show'), j: jr, undo: ur, add: ar, tb: tr, overlapUndo: hit(jr, ur), overlapAdd: hit(jr, ar), overlapTab: hit(jr, tr), rightGap: innerWidth - jr.r, dashVisible: !!document.querySelector('#statsBtn'), y: Math.round(scrollY), timerGone: !document.querySelector('#schedBody .block-card.is-spotlight') ? false : !(document.querySelector('#schedBody .block-card.is-spotlight').getBoundingClientRect().top < innerHeight && document.querySelector('#schedBody .block-card.is-spotlight').getBoundingClientRect().bottom > 0) }; }""")
        R.ok('G.08 위로 스크롤(대시보드) → 📍 지금으로 표시 · 우측 하단(right 14px · 탭바 위 12px) · ↩️ 되돌리기/추가 버튼과 겹침 0',
             j1['show'] and abs(j1['rightGap'] - 14) <= 2 and j1['j'] ['b'] <= j1['tb']['t'] - 6 and (not j1['overlapUndo']) and (not j1['overlapAdd']) and (not j1['overlapTab']) and j1['dashVisible'] and j1['y'] == 0, (j1['j'], j1['undo'], j1['tb'], j1['overlapUndo'], j1['overlapAdd'], j1['rightGap']))
        pg.screenshot(path=str(SHOTS / 'v12-08b-dashboard-jump-right.png'))
        # 같은 블록에서 시간이 흘러도 다시 끌어내리지 않는다
        pg.clock.run_for(3200); pg.wait_for_timeout(400)
        R.ok('G.09 대시보드에서 머문 뒤에도 강제로 끌어내리지 않음(scrollY 0 유지) · 📍 지금으로 유지', pg.evaluate('Math.round(scrollY)') == 0 and pg.evaluate("document.querySelector('#nowJump').classList.contains('show')"))
        # 지금으로 탭 → 중앙 복귀 · 버튼 숨김
        pg.click('#nowJump'); pg.wait_for_timeout(1000)
        g1 = now_shot(pg)
        R.ok('G.10 📍 지금으로 탭 → 현재 카드 중앙 복귀(±20px) · 버튼 숨김', g1['diff'] <= 20 and g1['jumpShow'] is False, (g1['diff'], g1['jumpShow']))
        R.ok('G.11 390 스포트라이트 흐름 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()

        # 4) 320×568 fresh load
        ctx, pg, errs = fresh(br, 320, 568, datetime.datetime(2026, 12, 24, 0, 33, 0, tzinfo=KST), settle=750)
        g3 = now_shot(pg)
        R.ok('G.12 fresh load 320×568: 취침 정중앙(±20px) · 지금으로 숨김 · 가로 넘침 0 · 카드 화면 안',
             g3['cardTitle'] == '취침' and g3['diff'] <= 20 and g3['jumpShow'] is False and g3['sw'] == 320 and g3['cardTop'] >= 50 and g3['cardBottom'] <= g3['tbTop'] + 4 and len(errs_clean(errs)) == 0, (g3['cardTitle'], g3['diff'], g3['jumpShow'], g3['sw'], g3['cardTop'], g3['cardBottom'], g3['tbTop']))
        pg.screenshot(path=str(SHOTS / 'v12-08c-fresh-load-320.png'))
        ctx.close()

        # 5) prefers-reduced-motion 존중
        ctx, pg, errs = new_page(br, width=390, height=844, init_script=NOAUDIO)
        ctx.emulate_media(reduced_motion='reduce') if hasattr(ctx, 'emulate_media') else None
        pg.emulate_media(reduced_motion='reduce')
        pg.clock.install(time=datetime.datetime(2026, 12, 24, 0, 33, 0, tzinfo=KST))
        goto_retry(pg, URL_APP); pg.wait_for_function('window.__hbReady === true', timeout=20000); pg.wait_for_timeout(500)
        rm = pg.evaluate("""() => { const c = document.querySelector('.block-card.is-spotlight'); const cs = getComputedStyle(c); const a = document.querySelector('.block-card.is-adj'); const f = document.querySelector('.block-card.is-far'); return { dur: cs.transitionDuration, adj: a ? getComputedStyle(a).transitionDuration : '', far: f ? getComputedStyle(f).transitionDuration : '', scale: cs.transform }; }""")
        R.ok('G.13 prefers-reduced-motion: reduce → 카드 트랜지션 0s (전환 끔)', rm['dur'] == '0s' and rm['adj'] == '0s' and rm['far'] == '0s' and 'matrix' in rm['scale'], rm)
        ctx.close()
    finally:
        try: br.close()
        except Exception: pass


if __name__ == '__main__':
    serve(8990)
    with sync_playwright() as pw:
        sec_timer(pw)
        sec_spotlight(pw)
    print()
    p, t = R.summary()
    with open(HERE / 'results-v12-timer-spotlight.json', 'w', encoding='utf-8') as f:
        json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if p == t and not R.errors else 1)
