#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 tester.html · 피클 미니앱 index 검증 — 버전 v51·selfTest 0실패·🧪 리모컨 보존·2단계 할인 문자열 0·
응용 할인 문제 1단계 확인·HD 에셋 35키 로드·콘솔 오류 0."""
import os, json, time, functools, http.server, socketserver, threading, re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path('/workspace/work/tmp-mr-v50/qa/math-racing-v57')
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--mute-audio','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve(port, directory):
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', port), functools.partial(_Q, directory=directory))
    s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.25); return s

def run(b, url, tag):
    out = {'tag': tag, 'url': url}
    ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page(); logs = []; bad = []
    pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:200]))
    pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:300]))
    pg.on('response', lambda r: bad.append((r.status, r.url[-60:])) if r.status >= 400 else None)
    pg.goto(url, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    out['tester_global'] = pg.evaluate("typeof window.__TESTER")
    out['mgr'] = pg.evaluate("typeof window.__mgr")
    if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)
    pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
    out['version'] = pg.evaluate("__mgr.version()")
    out['emoji_count'] = pg.evaluate("(document.documentElement.innerHTML.match(/🧪/g)||[]).length")
    out['html_has_2step'] = pg.evaluate("/한 번 더 할인|2차 할인|another 10%/.test(document.documentElement.innerHTML)")
    out['html_munji'] = pg.evaluate("/먼지|munji/i.test(document.documentElement.innerHTML)")
    # HD 로더 (상대경로 hd/... 가 tester·미니앱 폴더에서 그대로 열리는지)
    for _ in range(25):
        hd = pg.evaluate("__mgr.hd()")
        if len(hd['rdy']) >= 35 and all(hd['rdy'].values()): break
        pg.wait_for_timeout(200)
    out['hd'] = {'on': hd['on'], 'ok': hd['ok'], 'L': hd['L'], 'loaded': sum(1 for v in hd['rdy'].values() if v is True), 'keys': len(hd['rdy']), 'allTrue': len(hd["rdy"])==35 and all(hd['rdy'].values())}
    st = pg.evaluate("__mgr.test(50)")
    out['selfTest'] = {k: st[k] for k in ['total','fails','mis'] if k in st}
    # 응용·도전 무한연습을 시작해 첫 게이트 문제가 1단계 할인인 판을 찾는다(최대 40판)
    pg.evaluate("__mgr.setCourse('free')"); pg.wait_for_timeout(150)
    found = None
    for tries in range(1, 41):
        if pg.evaluate("document.body.getAttribute('data-screen')") != 'home':
            pg.evaluate("__mgr.home()"); pg.wait_for_timeout(300)
        pg.evaluate("()=>{ var c=__mgr.cfg(); c.kind='app'; c.level='chal'; c.speed='mid'; c.course='free'; __mgr.start(); }")
        t0 = time.time()
        while time.time() - t0 < 15 and pg.evaluate("__mgr.state().phase") != 'run': pg.wait_for_timeout(100)
        pg.wait_for_timeout(350)
        cur = pg.evaluate("__mgr.cur()")
        if cur:
            txt = re.sub(r'<[^>]+>', '', cur['expr'])
            if '할인' in txt:
                found = {'tries': tries, 'q': txt, 'ans': cur['ansText'], 'choices': cur['choicesText'],
                         'mis': [m['ko'] if m else None for m in cur['mis']], 'why': cur['why'], 'whyEn': cur['whyEn']}
                break
        pg.evaluate("try{__mgr.home();}catch(e){}"); pg.wait_for_timeout(200)
    out['discountQuestion'] = found
    if tag == 'mini':
        # v56 미니앱: 영상 파일은 못 실으므로(형식·용량 제한) 카드 포스터 스프라이트 + 재생 안내 + 피트 테마 선택 저장
        pg.evaluate("try{__mgr.home();}catch(e){}"); pg.wait_for_timeout(300)
        reqs = []
        pg.on('request', lambda r: reqs.append(r.url) if '.mp4' in r.url else None)
        pg.evaluate("document.getElementById('theatreBtn').click()"); pg.wait_for_timeout(800)
        th = pg.evaluate("__mgr.theatre()")
        spr = pg.evaluate("(()=>{const c=document.querySelector('#thList .vCard[data-id=\"pit-white\"] .vThumb'); const cs=getComputedStyle(c); return {cls:c.className, bg:cs.backgroundImage, img:!!c.querySelector('img'), size:cs.backgroundSize};})()")
        pg.evaluate("document.querySelector('#thList .vCard[data-id=\"pit-holo\"] .vOpen').click()"); pg.wait_for_timeout(500)
        thc = pg.evaluate("({pl:__mgr.player().open, note:document.getElementById('thMini').classList.contains('on'), noteTx:document.getElementById('thMiniTx').textContent, link:document.getElementById('thMiniLink').getAttribute('href')})")
        pg.evaluate("document.querySelector('#thList .vCard[data-id=\"pit-red\"] .vPick').click()"); pg.wait_for_timeout(300)
        pk = pg.evaluate("({id:__mgr.pitTheme().id, ls:localStorage.getItem('cfg.pitTheme'), intro:__mgr.pitTheme().introOn})")
        pg.evaluate("document.getElementById('theatreClose').click()"); pg.wait_for_timeout(200)
        out['miniTheatre'] = {'open': th['open'], 'cards': th['count'], 'miniFlag': th['mini'], 'sprite': spr, 'tap': thc, 'pick': pk, 'mp4Requests': len(reqs)}
        # v57 미니앱: 연습 게임(스프라이트 7트랙·mp4 0) · 피트 스톱(스프라이트 배경·영상 없음) · 타이틀 라이브 영상 없음(포스터 폴백)
        reqs2 = []
        pg.on('request', lambda r: reqs2.append(r.url) if '.mp4' in r.url else None)
        pg.evaluate("document.getElementById('pracBtn').click()"); pg.wait_for_timeout(800)
        psh = pg.evaluate("__mgr.pracSheet()")
        pspr = pg.evaluate("(()=>{const c=document.querySelector('#pracList .vThumb'); const cs=getComputedStyle(c); return {cls:c.className, bg:cs.backgroundImage.slice(0,80), img:!!c.querySelector('img')};})()")
        pg.evaluate("document.querySelector('#pracList .vPrev').click()"); pg.wait_for_timeout(400)
        pnote = pg.evaluate("({pl:__mgr.player().open, note:document.getElementById('pracMini').classList.contains('on'), sign:document.querySelector('#pracList .vPrev').textContent})")
        pg.screenshot(path=str(ROOT/'shots'/'v57_mini_prac_sheet.png'))
        pg.evaluate("document.getElementById('pracClose').click()"); pg.wait_for_timeout(250)
        pg.evaluate("document.getElementById('pitBtn').click()"); pg.wait_for_timeout(1100)
        pitm = pg.evaluate("(()=>{const p=__mgr.pit(); const bg=getComputedStyle(document.querySelector('#pitGame .pgBg')); const im=document.getElementById('pgPoster'); return {on:p.on, poster:p.poster, posterDisp:getComputedStyle(im).display, vidSrc:p.vidSrc, bgImg:bg.backgroundImage.slice(0,80), bgSize:bg.backgroundSize, bgPos:bg.backgroundPosition, stages:p.stages.length, themes:p.themes.length, expr:p.expr};})()")
        pg.screenshot(path=str(ROOT/'shots'/'v57_mini_pit.png'))
        okp = pg.evaluate("__mgr.pitCorrect()"); pg.wait_for_timeout(1100)
        pitm2 = pg.evaluate("({stage:__mgr.pit().stage, gauge:__mgr.pit().gauge, vid:__mgr.pit().vidSrc})")
        pg.evaluate("document.getElementById('pitClose').click()"); pg.wait_for_timeout(300)
        tvm = pg.evaluate("__mgr.tsVideo()")
        out['miniV57'] = {'prac': {'open':psh['open'],'count':psh['count'],'mini':psh['mini'],'sprite':pspr,'note':pnote}, 'pit': pitm, 'pitAfter': pitm2, 'tsVideo': tvm, 'mp4Requests': len(reqs2)}
    out['errors'] = [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:4]
    out['bad'] = bad[:4]
    ctx.close(); return out

res = []
s1 = serve(9095, '/workspace/tmp/serve')
with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    res.append(run(b, 'http://127.0.0.1:9095/happystudy/math-racing/tester.html', 'tester'))
    b.close()
s1.shutdown()
s2 = serve(9096, '/workspace')
with sync_playwright() as pw:
    b = pw.chromium.launch(args=ARGS)
    res.append(run(b, 'http://127.0.0.1:9096/mini-apps/math-gate-race/index.html', 'mini'))
    b.close()
s2.shutdown()
(ROOT / 'smoke_tester_mini_v57.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(res, ensure_ascii=False, indent=1)[:3000])
def _mini_ok(r):
    if r['tag'] != 'mini': return True
    m = r.get('miniV57') or {}
    pr = m.get('prac') or {}; sp = pr.get('sprite') or {}; nt = pr.get('note') or {}; pit = m.get('pit') or {}; pa = m.get('pitAfter') or {}; tv = m.get('tsVideo') or {}
    return bool(pr.get('open') and pr.get('count')==7 and pr.get('mini') and sp.get('img') is False and 'thumbs-mini' in (sp.get('bg') or '')
        and nt.get('pl') is False and nt.get('note') is True and pit.get('on') and pit.get('stages')==4 and pit.get('themes')==5
        and pit.get('posterDisp')=='none' and pit.get('vidSrc')=='' and 'thumbs-mini' in (pit.get('bgImg') or '')
        and pa.get('stage')==1 and pa.get('gauge')=='25%' and tv.get('on') is False and tv.get('display')=='none' and m.get('mp4Requests')==0)
ok_v57_mini = all(_mini_ok(r) for r in res)
ok_meta = all(r['mgr']=='object' and r['version']=='v57' and r['selfTest'].get('fails')==0 and (not r['html_has_2step']) and (not r['html_munji']) and r['discountQuestion'] and r['errors']==[] and r['bad']==[]
         and r['hd']['on'] and r['hd']['allTrue'] and
         ((r['tag']=='tester' and r['tester_global']=='object' and r['emoji_count']==0) or (r['tag']=='mini' and r['emoji_count']==4 and r['miniTheatre']['open'] and r['miniTheatre']['cards']==6 and r['miniTheatre']['miniFlag'] and 'thumbs-mini.jpg' in r['miniTheatre']['sprite']['bg'] and r['miniTheatre']['sprite']['img'] is False and r['miniTheatre']['tap']['pl'] is False and r['miniTheatre']['tap']['note'] and r['miniTheatre']['tap']['link'].startswith('https://toheartgirl.github.io/happystudy/math-racing/') and r['miniTheatre']['pick']['ls']=='pit-red' and r['miniTheatre']['pick']['intro'] is False and r['miniTheatre']['mp4Requests']==0)) for r in res)
ok = ok_v57_mini and ok_meta
print('SMOKE_TESTER_MINI_V57_OK' if ok else 'SMOKE_TESTER_MINI_V57_FAIL')
