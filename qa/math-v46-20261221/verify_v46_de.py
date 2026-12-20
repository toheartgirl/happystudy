#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v46 신규 검증 Part 2 — D. PDF 생성기(전 종류·영문·공유 폴백·오프라인) + E. 레이아웃(가로·EN 라벨).
   Part 1(A~C: 오개념 진단 전수·주행 진단 카드·결과/복습/저장)은 verify_v46_new.py, 결과는 verify_v46_new_results.json.
"""
import os, sys, time, json, re, io, base64
from pathlib import Path
import verify_v46_new as V
from playwright.sync_api import sync_playwright

def main():
    V.OUT = os.environ.get('OUT', 'verify_v46_de_results.json')
    srv = V.start_server()
    with sync_playwright() as pw:
        b = V.launch(pw)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.goto(V.BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        V.enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(200)
        # Part 2 준비: 홈 오답 복습(EN 진단 확인용)을 만들기 위해 짧은 레이스 1판(오답 1개)
        ok = V.start_combo(pg, 'add', 'mid'); pg.wait_for_timeout(280)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        pg.evaluate("__mgr.finishNow()")
        t0 = time.time()
        while time.time() - t0 < 25:
            if pg.evaluate("document.body.getAttribute('data-screen')") == 'result': break
            pg.wait_for_timeout(250)
        pg.wait_for_timeout(400)
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)
        del logs[:]

        # ============================================================
        V.CUR['group'] = 'D. PDF 생성기 — 전 종류·영문·공유 폴백·오프라인'
        del logs[:]
        # 여러 종류 드릴 빌드 (바이트·쪽수·파일명) + 대표 PDF 저장
        builds = [('add','low'),('add','chal'),('sub','high'),('mix','mid'),('mul','low'),('div','high'),('frac','low'),('frac','chal'),('dec','low'),('dec','chal'),('pat','mid'),('shape','low'),('shape','chal'),('ratio','high'),('eq','mid'),('app','chal'),('all','chal'),('all','low')]
        bfails = []; bmeta = []
        for kind, lv in builds:
            r = pg.evaluate("(a)=>__mgr.pdfBuild('drill', a[0], a[1])", [kind, lv])
            bmeta.append((kind, lv, r['len'], r['pages'], r['filename']))
            if not (r['len'] > 150000 and r['pages'] == 2 and r['filename'].endswith('.pdf') and r['meta'].get('count') == 20): bfails.append(r)
        V.chk('드릴 PDF 18조합(14종×난이도): 2쪽·20문제·파일명·150KB↑', not bfails, bfails[:2] or bmeta[:3])
        # 캔버스 메모리 정리 — 대량 생성 뒤 페이지를 새로 연다
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(800); V.enter(pg); pg.wait_for_timeout(200); pg.evaluate("document.fonts.ready")

        for kind, lv, fn in [('add','mid','drill_add_mid.pdf'),('frac','high','drill_frac_high.pdf'),('dec','mid','drill_dec_mid.pdf'),('shape','chal','drill_shape_chal.pdf'),('eq','mid','drill_eq_mid.pdf'),('all','chal','drill_all_chal.pdf')]:
            r = pg.evaluate("(a)=>__mgr.pdfBuild('drill', a[0], a[1])", [kind, lv])
            raw = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
            (V.PDFDIR / fn).write_bytes(raw)
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(800); V.enter(pg); pg.wait_for_timeout(200); pg.evaluate("document.fonts.ready")
        vv = [V.validate_pdf(V.PDFDIR / fn) for fn in ['drill_add_mid.pdf','drill_frac_high.pdf','drill_shape_chal.pdf','drill_eq_mid.pdf']]
        allok = all(x['pages'] == 2 and x['a4'] and x['dct'] == 2 and x['imgs'][0].get('w') == 1654 and x['imgs'][0].get('h') == 2339 and x['imgs'][0].get('nonwhitePct', 0) > 1.0 and x['imgs'][0].get('dark', 0) > 500 for x in vv)
        V.chk('대표 4종(덧셈·분수·도형·□) PDF 구조·이미지·내용량 검증', allok, [{'b': x['bytes'], 'nw': x['imgs'][0].get('nonwhitePct'), 'dark': x['imgs'][0].get('dark')} for x in vv])

        # EN 모드 드릴 + 라벨
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(300)
        r_en = pg.evaluate("()=>__mgr.pdfBuild('drill','dec','high')")
        raw_en = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
        (V.PDFDIR / 'drill_dec_high_en.pdf').write_bytes(raw_en)
        ven = V.validate_pdf(V.PDFDIR / 'drill_dec_high_en.pdf')
        V.chk('EN 드릴 PDF: 영문 파일명·2쪽 A4·이미지 정상', r_en['filename'].startswith('math-drill_1day_dec_high_') and r_en['filename'].endswith('.pdf') and ven['pages'] == 2 and ven['a4'] and ven['imgs'][0].get('w') == 1654, {'fn': r_en['filename'], 'bytes': r_en['len']})
        V.shot(pg, 'v46_home_en_check')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(800); V.enter(pg); pg.wait_for_timeout(200); pg.evaluate("document.fonts.ready")

        # navigator.share 폴백
        sh = pg.evaluate("""()=>{
          var delOk=false;
          try{ delOk=delete HTMLAnchorElement.prototype.download; }catch(e){}
          if(!delOk){
            var orig=document.createElement.bind(document);
            document.createElement=function(t){ var el=orig(t); if(String(t).toLowerCase()==='a'){ return new Proxy(el,{ has:function(tg,p){ if(p==='download') return false; return p in tg; }, get:function(tg,p){ var v=tg[p]; return (typeof v==='function')?v.bind(tg):v; }, set:function(tg,p,val){ tg[p]=val; return true; } }); } return el; };
          }
          window.__shareCall=null;
          try{ Object.defineProperty(navigator,'canShare',{value:function(o){ return !!(o&&o.files&&o.files.length); },configurable:true}); }catch(e){}
          try{ Object.defineProperty(navigator,'share',{value:function(o){ window.__shareCall={title:o.title,n:(o.files||[]).length, name:(o.files&&o.files[0]&&o.files[0].name)||'', size:(o.files&&o.files[0]&&o.files[0].size)||0, type:(o.files&&o.files[0]&&o.files[0].type)||''}; return Promise.resolve(); },configurable:true}); }catch(e){}
          return {delOk:delOk, hasShare:typeof navigator.share==='function'};
        }""")
        pg.evaluate("()=>__mgr.pdfBuild('drill','add','mid')")
        res_share = pg.evaluate("()=>{ var r=__mgr.pdfDeliver(); return {r:r, call:window.__shareCall}; }")
        pg.wait_for_timeout(200)
        call = pg.evaluate("window.__shareCall")
        V.chk('navigator.share 폴백: <a download> 불가 시 PDF 파일을 share로 전달', call and call['n'] == 1 and call['type'] == 'application/pdf' and call['name'].endswith('.pdf') and call['size'] > 100000, {'sh': sh, 'call': call, 'res': res_share})
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(800); V.enter(pg); pg.wait_for_timeout(200)

        # 고정 문구: 가족 대결 금지 / 공개본 🧪 0
        html = pg.evaluate("document.documentElement.innerHTML")
        V.chk('가족끼리 공부대결 기능 없음(문구 0)', '가족' not in html)
        V.chk('공개본 🧪 테스트 리모컨 0줄', pg.evaluate("(document.documentElement.innerHTML.match(/🧪/g)||[]).length") == 0)

        # 오프라인: SW v46 캐시 → 오프라인 새로고침 → 주행 + PDF 생성
        sw = pg.evaluate("()=>navigator.serviceWorker.ready.then(r=>({scope:r.scope, active:!!r.active}))")
        pg.wait_for_timeout(1300)
        ck = pg.evaluate("async()=>await caches.keys()")
        V.chk('SW 활성 + math-racing-v46 캐시', sw.get('active') and ck == ['math-racing-v46'], ck)
        ctx.set_offline(True)
        try:
            pg.reload(wait_until='load', timeout=30000); pg.wait_for_timeout(900)
            V.chk('오프라인 새로고침 → 타이틀 로드', pg.evaluate("typeof __mgr==='object'"))
            V.enter(pg)
            V.chk('오프라인 입장 → 홈', pg.evaluate("document.body.getAttribute('data-screen')") == 'home')
            okoff = V.start_combo(pg, 'dec', 'high')
            V.chk('오프라인 주행 시작(dec/high)', okoff and len(pg.evaluate("__mgr.cur()")['expr']) > 0)
            poff = pg.evaluate("()=>__mgr.pdfBuild('drill','frac','high')")
            rawoff = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
            V.chk('오프라인에서 학습지 PDF 생성(외부 전송 0)', poff['len'] == len(rawoff) and rawoff[:8] == b'%PDF-1.4' and poff['pages'] == 2, poff)
        except Exception as ex:
            V.chk('오프라인 시나리오 완주', False, 'EXC ' + str(ex)[:200])
        ctx.set_offline(False)
        V.chk('D 콘솔 오류 0', not [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l], [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:3])

        # ============================================================
        V.CUR['group'] = 'E. 레이아웃 — 가로(844×390) · EN 라벨'
        pg.set_viewport_size({'width': 844, 'height': 390})
        pg.goto(V.BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800); V.enter(pg); pg.wait_for_timeout(250)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)
        land = pg.evaluate("""()=>{var d=document.getElementById('hPdfDrillBtn').getBoundingClientRect(), w=document.getElementById('hPdfWrongBtn').getBoundingClientRect(), b=document.querySelector('#reviewSheet .shBody').getBoundingClientRect();
          return {sw:document.documentElement.scrollWidth, iw:innerWidth, d:[Math.round(d.left),Math.round(d.right),Math.round(d.height)], w:[Math.round(w.left),Math.round(w.right),Math.round(w.height)], bh:Math.round(b.height), vh:innerHeight};}""")
        V.chk('가로 844×390 오답 복습 시트: PDF 버튼 2개 화면 안 + 가로 넘침 0', land['sw'] <= land['iw'] and land['d'][0] >= 0 and land['d'][1] <= 844 and land['w'][1] <= 844 and land['d'][2] >= 28, land)
        V.shot(pg, 'v46_land_home_review')
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(250)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
        en = pg.evaluate("()=>({d:document.getElementById('hPdfDrillLbl').textContent, w:document.getElementById('hPdfWrongLbl').textContent, note:document.getElementById('revPdfNote').textContent, mis:document.querySelector('#homeRevList .rvmis')?document.querySelector('#homeRevList .rvmis').textContent:''})")
        V.chk('EN: 버튼 라벨 영문 · 안내/진단 한글 0', en['d'] == '1-Sheet Drill PDF' and en['w'] == 'Wrong-Answer Sheet PDF' and not re.search(r'[가-힣]', en['note'] + en['mis']) and en['mis'].startswith('🎯 You picked '), en)
        V.shot(pg, 'v46_home_review_en')
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(150)

        # 저장된 오답 0 → 오답 복습지 버튼 비활성 + 1장 드릴은 활성 (같은 페이지에서 저장만 비워 확인)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        pg.evaluate("localStorage.removeItem('race.lastWrong')")
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(800); V.enter(pg); pg.wait_for_timeout(250)
        pg.evaluate("document.fonts.ready")
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
        emp = pg.evaluate("()=>({wd:document.getElementById('hPdfWrongBtn').disabled, dd:document.getElementById('hPdfDrillBtn').disabled, note:document.getElementById('revPdfNote').textContent, hr:__mgr.homeReview()})")
        V.chk('저장된 오답 0: 오답 복습지 버튼 비활성 + 1장 드릴 버튼은 활성', emp['wd'] is True and emp['dd'] is False and '지난 오답 0개' in emp['note'], emp)
        V.chk('E 콘솔 오류 0', not [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l], [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:3])


        V.finish(srv, b)

if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as ex:
        import traceback; traceback.print_exc()
        V.RESULTS.append({'group': V.CUR['group'], 'name': 'EXCEPTION', 'ok': False, 'extra': str(ex)[:400]})
        V.dump()
        sys.exit(2)
