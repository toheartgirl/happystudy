#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v46 신규 검증 — ① 오개념 저격 1:1 진단 ② 구몬식 A4 PDF 학습지."""
import os, sys, time, json, re, io, base64, threading, functools, http.server, socketserver
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path('/workspace/work/happystudy/qa/math-v46-20261221')
SHOTS = ROOT / 'shots'; SHOTS.mkdir(parents=True, exist_ok=True)
PDFDIR = ROOT / 'pdf_outputs'; PDFDIR.mkdir(parents=True, exist_ok=True)
PORT = int(os.environ.get('PORT', '8925'))
BASE = os.environ.get('BASE', 'http://127.0.0.1:%d/happystudy/math-racing/' % PORT)
ARGS = ['--single-process','--no-zygote','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--js-flags=--single-threaded',
        '--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-extensions',
        '--mute-audio','--disable-breakpad','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']
RESULTS = []
CUR = {'group': ''}
OUT = os.environ.get('OUT', 'verify_v46_new_results.json')

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def start_server():
    if os.environ.get('BASE'): return None
    h = functools.partial(_Q, directory='/workspace/work')
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(('127.0.0.1', PORT), h); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start(); time.sleep(0.3)
    return s

def chk(name, cond, extra=''):
    RESULTS.append({'group': CUR['group'], 'name': name, 'ok': bool(cond), 'extra': str(extra)[:600]})
    print(('PASS ' if cond else 'FAIL ') + name + (' | ' + str(extra)[:300] if str(extra) else ''), flush=True)
    try: dump()
    except Exception: pass

def dump():
    (ROOT / OUT).write_text(json.dumps(RESULTS, ensure_ascii=False, indent=1), encoding='utf-8')

def finish(srv, b=None, code=None):
    try:
        if b: b.close()
    except Exception: pass
    try:
        if srv: srv.shutdown()
    except Exception: pass
    ok = sum(1 for r in RESULTS if r['ok']); tot = len(RESULTS)
    dump()
    print('\n==== V46 NEW SUMMARY %d/%d PASS ====' % (ok, tot))
    for r in RESULTS:
        if not r['ok']: print('FAILED:', r['group'], '|', r['name'], '|', r['extra'][:300])
    sys.exit((0 if ok == tot else 1) if code is None else code)

def launch(pw):
    for i in range(40):
        try: return pw.chromium.launch(args=ARGS)
        except Exception as e:
            print('launch retry', i, str(e)[:70], flush=True); time.sleep(3)
    raise SystemExit('launch failed')

def shot(pg, name):
    try: pg.screenshot(path=str(SHOTS / (name + '.png')))
    except Exception as e: print('shot fail', name, str(e)[:80])

def enter(pg):
    pg.wait_for_timeout(300)
    if not pg.evaluate("document.body.getAttribute('data-screen')==='home'"):
        pg.evaluate("document.getElementById('tsEnter').click()"); pg.wait_for_timeout(500)

def wait_phase(pg, ph, timeout=25):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("__mgr.state()").get('phase') == ph: return True
        pg.wait_for_timeout(100)
    return False

def start_combo(pg, kind, level, speed='mid', course='50'):
    pg.evaluate("""(a)=>{ if(document.body.getAttribute('data-screen')!=='home'){ try{__mgr.home();}catch(e){} } var c=__mgr.cfg(); c.kind=a[0]; c.level=a[1]; c.speed=a[2]; c.course=a[3]; __mgr.start(); }""", [kind, level, speed, course])
    return wait_phase(pg, 'run', 25)

def josa(txt):
    last = txt.strip()[-1]
    if '0' <= last <= '9': return '을' if last in '013678' else '를'
    return '을'

def validate_pdf(path, expect_ko=True, tag=''):
    """구조(pypdf+fitz)와 이미지(PIL) 검사 — 2쪽 A4, JPEG 1654×2339 비백지."""
    import fitz
    from pypdf import PdfReader
    from PIL import Image
    raw = Path(path).read_bytes()
    out = {'bytes': len(raw)}
    out['hdr'] = raw[:8].decode('latin1')
    out['eof'] = raw.rstrip().endswith(b'%%EOF')
    out['count2'] = b'/Count 2' in raw
    out['a4'] = b'/MediaBox [0 0 595.28 841.89]' in raw
    out['no_http'] = (b'http://' not in raw and b'https://' not in raw)
    out['dct'] = raw.count(b'/DCTDecode')
    out['other_filter'] = bool(re.search(rb'/Filter\s*/(?!DCTDecode)', raw))
    r = PdfReader(str(path))
    out['pages'] = len(r.pages)
    mb = r.pages[0].mediabox
    out['mb'] = [round(float(mb.width), 2), round(float(mb.height), 2)]
    d = fitz.open(str(path))
    imgs = []
    for i, page in enumerate(d):
        il = page.get_images(full=True)
        info = {'page': i + 1, 'nimg': len(il)}
        if il:
            xref = il[0][0]
            pix = fitz.Pixmap(d, xref)
            info['w'] = pix.width; info['h'] = pix.height
            ext = d.extract_image(xref)
            info['ext'] = ext.get('ext')
            im = Image.open(io.BytesIO(ext['image'])); info['pil'] = im.size; info['fmt'] = im.format
            g = im.convert('RGB')
            w, h = g.size
            small = g.resize((w // 4, h // 4))
            px = small.load()
            nonwhite = dark = accent = red = 0
            for y in range(small.size[1]):
                for x in range(small.size[0]):
                    R, G, B = px[x, y]
                    if R < 235 or G < 235 or B < 235: nonwhite += 1
                    if R < 90 and G < 90 and B < 110: dark += 1
                    if B > 140 and R < 130 and G < 130: accent += 1
                    if R > 150 and G < 90 and B < 90: red += 1
            tot = small.size[0] * small.size[1]
            info['nonwhitePct'] = round(nonwhite * 100.0 / tot, 2)
            info['dark'] = dark; info['accent'] = accent; info['red'] = red
        imgs.append(info)
    out['imgs'] = imgs
    d.close()
    return out

def main():
    srv = start_server()
    with sync_playwright() as pw:
        b = launch(pw)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            locale='ko-KR', timezone_id='Asia/Seoul', accept_downloads=True)
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(m.type + ': ' + m.text[:300]))
        pg.on('pageerror', lambda e: logs.append('PAGEERROR: ' + str(e)[:400]))
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(900)
        enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(300)
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(200)

        # ============================================================
        CUR['group'] = 'A. 오개념 저격 — 생성기 전수 진단'
        chk('로드 + __mgr + Pretendard 로드', pg.evaluate("typeof __mgr==='object'") and pg.evaluate("document.fonts.check('700 44px Pretendard')"))
        st = pg.evaluate("__mgr.test(120)")
        chk('selfTest 14×4×120=6720 실패 0 (진단 누락·한글 규칙 포함)', st['fails'] == 0 and st['total'] == 6720, json.dumps({k: st[k] for k in ['total','fails','whys','decs','words','mis']}))
        chk('오답 보기마다 1:1 진단(6720×2=13440건)', st['mis'] == 13440, st['mis'])

        ms = pg.evaluate("""()=>{
          var kinds=__mgr.catalog().kinds.map(function(k){return k.id;}), levels=['low','mid','high','chal'];
          var out={ total:0, bad:0, badEx:[], byKind:{}, paren:0, parenEx:[] };
          kinds.forEach(function(k){
            var bag={}, rows=0, okC=0;
            levels.forEach(function(lv){
              var arr=__mgr.misSample(k, lv, 4);
              for(var i=0;i<arr.length;i++){
                var r=arr[i]; out.total++;
                var okn=0, bad=0, m=r.mis;
                if(r.choices.length!==3) bad=1;
                for(var j=0;j<m.length;j++){
                  if(m[j].ok){ okn++; continue; }
                  if(!m[j].ko || !m[j].en) bad=1;
                  else if(!/[가-힣]/.test(m[j].ko) || /[가-힣]/.test(m[j].en)) bad=1;
                  else bag[m[j].ko]=(bag[m[j].ko]||0)+1;
                  if(r.kind==='paren'){ out.paren++; if(out.parenEx.length<4) out.parenEx.push(m[j].ko); }
                }
                if(okn!==1 || bad){ out.bad++; if(out.badEx.length<5) out.badEx.push([k,lv,r.choices,m]); }
                rows++;
              }
            });
            out.byKind[k]={ rows:rows, unique:Object.keys(bag).length, texts:Object.keys(bag).slice(0,40) };
          });
          /* 괄호 문제는 'all'에만 섞여 나오므로 넉넉히 표본 */
          var pn=0, pbag={};
          var allArr=__mgr.misSample('all','chal',120);
          for(var ai=0; ai<allArr.length; ai++){
            var ar=allArr[ai];
            if(ar.kind==='paren'){ pn++; for(var aj=0; aj<ar.mis.length; aj++){ var mm=ar.mis[aj]; if(!mm.ok) pbag[mm.ko]=1; } }
          }
          out.paren=pn; out.parenEx=Object.keys(pbag);
          /* 할인액 혼동 진단은 할인 문제가 나와야 보인다 → 넉넉히 표본 */
          out.ext={};
          ['ratio','app'].forEach(function(k){
            var b2={};
            for(var q=0;q<40;q++){
              var one=__mgr.misSample(k,'high',1)[0];
              for(var mj=0;mj<one.mis.length;mj++){ var m2=one.mis[mj]; if(!m2.ok) b2[m2.ko]=1; }
            }
            out.ext[k]=Object.keys(b2);
          });
          return out;
        }""")
        chk('전 종류×난이도 오답 진단 구조(3보기·정답1·오답2 한/영)', ms['bad'] == 0 and ms['total'] == 14 * 4 * 4, {'total': ms['total'], 'bad': ms['bad'], 'ex': ms['badEx'][:2]})
        expect = {
            'add': ['받아올림', '십의 자리', '일의 자리', '숫자 순서'],
            'sub': ['받아내림', '십의 자리', '일의 자리', '숫자 순서'],
            'mix': ['부호 착각', '마지막', '받아'],
            'mul': ['곱했어요', '곱셈구구', '받아올림', '숫자 순서'],
            'div': ['곱셈구구', '나누지 않고', '몫', '나누는 수'],
            'frac': ['분모끼리', '통분', '분자', '분모'],
            'dec': ['소수점'],
            'pat': ['규칙'],
            'shape': ['공식', '둘레', '넓이', '÷2', '겉넓이', '부피', '각'],
            'ratio': ['할인', '100%', '비의', '백분율', '이익'],
            'eq': ['□', '반대', '되돌리기', '괄호'],
            'app': ['할인', '주어진 수', '단위', '×2', '÷2', '마지막 계산'],
            'all': ['받아', '분모', '소수점', '규칙', '공식', '곱', '□'],
        }
        kfails = []
        for k, kws in expect.items():
            texts = ms['byKind'][k]['texts']
            if not any(any(kw in t for kw in kws) for t in texts): kfails.append((k, texts[:6]))
            if ms['byKind'][k]['unique'] < 2: kfails.append((k + '-unique', ms['byKind'][k]['unique']))
        chk('종류별 흔한 실수 진단 문구 존재(14종)', not kfails, kfails[:4])
        # 핵심 오개념 실측 키워드
        def alltexts(k): return ' | '.join(ms['byKind'][k]['texts'])
        keys = [
            ('분모끼리 더하기', '분모끼리 그대로 더했어요' in alltexts('frac')),
            ('분자만/통분 누락', ('통분' in alltexts('frac'))),
            ('받아올림 누락', '받아올림' in alltexts('add')),
            ('받아내림 누락', '받아내림' in alltexts('sub')),
            ('소수점 ×10/÷10 이동', ('×10' in alltexts('dec') and '÷10' in alltexts('dec'))),
            ('부호 착각', '부호' in alltexts('mix')),
            ('연산 순서 무시(괄호)', ms['paren'] > 0 and any('괄호' in x for x in ms['parenEx'])),
            ('단위/공식 혼동(도형)', any(x in alltexts('shape') for x in ['둘레', '÷2', '공식', '겉넓이'])),
            ('할인액 혼동(비율/응용)', ('할인액' in ' | '.join(ms['ext']['ratio'])) and ('할인액' in ' | '.join(ms['ext']['app']))),
        ]
        for nm, ok in keys: chk('오개념 키워드 실측: ' + nm, ok)
        chk('A 콘솔 오류 0', not [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l], [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:3])

        # ============================================================
        CUR['group'] = 'B. 주행 오답 → 게이트 진단 카드(한/영)'
        del logs[:]
        tips = []
        for kind, lv in [('add', 'mid'), ('sub', 'high'), ('frac', 'high'), ('dec', 'high'), ('pat', 'mid'), ('shape', 'chal'), ('ratio', 'high'), ('eq', 'mid'), ('app', 'chal')]:
            okrun = start_combo(pg, kind, lv)
            if not okrun: tips.append([kind, lv, 'no-run']); continue
            pg.wait_for_timeout(260)
            cur = pg.evaluate("__mgr.cur()")
            wi = next((i for i, m in enumerate(cur['mis']) if m), -1)
            if wi < 0: tips.append([kind, lv, 'no-mis']); continue
            pg.evaluate("(i)=>__mgr.wrongAt(i)", wi)
            pg.wait_for_timeout(140)
            tip = pg.evaluate("__mgr.whyTip()")
            exp = '💡 ' + cur['why']
            expMis = '🎯 ' + cur['choicesText'][wi] + josa(cur['choicesText'][wi]) + ' 고른 이유: ' + cur['mis'][wi]['ko']
            ok = (tip['on'] and tip['why'] and tip['misOn'] and tip['text'].strip() == exp.strip() and tip['mis'].strip() == expMis.strip())
            if not ok: tips.append([kind, lv, 'tip', {'got': tip, 'exp': expMis, 'wi': wi}])
            if kind in ('frac', 'dec', 'shape', 'eq'):
                shot(pg, 'v46_race_wrong_' + kind)
            pg.wait_for_timeout(2150)
            # 정답으로 넘어가면 진단 줄이 사라져야 한다
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(150)
            tip2 = pg.evaluate("__mgr.whyTip()")
            if tip2['on'] and tip2['misOn']: tips.append([kind, lv, 'mis-stuck'])
        chk('9종 주행 오답: 1:1 진단 카드(🎯 [오답]을 고른 이유) + 정답 후 닫힘', not tips, json.dumps(tips[:2], ensure_ascii=False))

        # EN 모드
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(300)
        okrun = start_combo(pg, 'frac', 'high')
        pg.wait_for_timeout(280)
        cur = pg.evaluate("__mgr.cur()")
        wi = next((i for i, m in enumerate(cur['mis']) if m), -1)
        pg.evaluate("(i)=>__mgr.wrongAt(i)", wi); pg.wait_for_timeout(140)
        tip = pg.evaluate("__mgr.whyTip()")
        exp = '💡 ' + cur['whyEn']
        expMis = '🎯 You picked ' + cur['choicesText'][wi] + ' — ' + cur['mis'][wi]['en']
        chk('EN 오답 진단: whyEn + You picked … (한글 0)',
            tip['on'] and tip['misOn'] and tip['text'].strip() == exp.strip() and tip['mis'].strip() == expMis.strip()
            and not re.search(r'[가-힣]', tip['text']) and not re.search(r'[가-힣]', tip['mis']),
            {'text': tip['text'][:80], 'mis': tip['mis'][:100]})
        shot(pg, 'v46_race_wrong_en_frac')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)

        # ============================================================
        CUR['group'] = 'C. 결과·복습·저장 — 진단 줄 + PDF 버튼'
        del logs[:]
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800)
        enter(pg); pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)
        pg.evaluate("document.fonts.ready")
        okrun = start_combo(pg, 'add', 'mid')
        pg.wait_for_timeout(300)
        for _ in range(3):
            pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(60)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        pg.evaluate("__mgr.answerWrong()"); pg.wait_for_timeout(2200)
        pg.evaluate("__mgr.answerCorrect()"); pg.wait_for_timeout(120)
        pg.evaluate("__mgr.finishNow()")
        t0 = time.time(); scr = ''
        while time.time() - t0 < 25:
            scr = pg.evaluate("document.body.getAttribute('data-screen')")
            if scr == 'result': break
            pg.wait_for_timeout(250)
        chk('완주 → 결과 화면', scr == 'result')
        pg.wait_for_timeout(450)
        shot(pg, 'v46_result_collapsed')
        card = pg.evaluate("()=>{var c=document.querySelector('.rcard').getBoundingClientRect(); return {h:Math.round(c.height), top:Math.round(c.top), bottom:Math.round(c.bottom), vh:innerHeight, sw:document.documentElement.scrollWidth, iw:innerWidth};}")
        chk('결과 카드 한 화면 안 + 가로 넘침 0 (PDF 버튼 포함)', card['top'] >= 0 and card['bottom'] <= card['vh'] and card['sw'] <= card['iw'], card)
        btns = pg.evaluate("()=>{var d=document.getElementById('pdfDrillBtn').getBoundingClientRect(), w=document.getElementById('pdfWrongBtn').getBoundingClientRect(); return {dl:document.getElementById('pdfDrillLbl').textContent, wl:document.getElementById('pdfWrongLbl').textContent, dd:document.getElementById('pdfDrillBtn').disabled, wd:document.getElementById('pdfWrongBtn').disabled, dw:Math.round(d.width), dh:Math.round(d.height), ww:Math.round(w.width), wh:Math.round(w.height)};}")
        chk('결과 화면 🖨️ 1장 드릴 PDF · 오답 복습지 PDF 버튼(활성)', btns['dl'] == '1장 드릴 PDF' and btns['wl'] == '오답 복습지 PDF' and not btns['dd'] and not btns['wd'] and btns['dw'] >= 120 and btns['dh'] >= 30, btns)
        rev = pg.evaluate("__mgr.review()")
        chk('결과 복습: 틀린 문제 2개 + 오개념 진단 2줄', rev['n'] == 2 and rev['misRows'] == 2 and rev['firstMis'].startswith('🎯 '), {'n': rev['n'], 'misRows': rev['misRows'], 'firstMis': rev['firstMis'][:90]})
        chk('복습 항목 mis 구조(한/영) 포함', all(i.get('mis') and i['mis'].get('ko') and i['mis'].get('en') for i in rev['items']), [list(i.get('mis') or {}) for i in rev['items']])
        pg.evaluate("document.getElementById('revToggle').click()"); pg.wait_for_timeout(300)
        shot(pg, 'v46_result_review_open')
        pg.evaluate("document.getElementById('revToggle').click()"); pg.wait_for_timeout(200)

        # 실제 다운로드 (결과 화면 버튼 → expect_download)
        dl_ok = []
        with pg.expect_download(timeout=25000) as dl:
            pg.evaluate("document.getElementById('pdfDrillBtn').click()")
        d = dl.value; p_drill = PDFDIR / 'download_result_drill.pdf'; d.save_as(str(p_drill))
        mlast = pg.evaluate("__mgr.pdfMeta()")
        dl_ok.append((d.suggested_filename, p_drill.stat().st_size, mlast['len'], mlast['filename']))
        chk('결과 🖨️ 1장 드릴 PDF 클릭 → 실제 다운로드(파일명·바이트 일치)', p_drill.exists() and p_drill.stat().st_size == mlast['len'] and d.suggested_filename == mlast['filename'] and d.suggested_filename.endswith('.pdf'), dl_ok[-1])

        with pg.expect_download(timeout=25000) as dl2:
            pg.evaluate("document.getElementById('pdfWrongBtn').click()")
        d2 = dl2.value; p_wrong = PDFDIR / 'download_result_wrong.pdf'; d2.save_as(str(p_wrong))
        mlast2 = pg.evaluate("__mgr.pdfMeta()")
        chk('결과 🖨️ 오답 복습지 PDF 클릭 → 실제 다운로드(파일명·바이트 일치)', p_wrong.exists() and p_wrong.stat().st_size == mlast2['len'] and d2.suggested_filename == mlast2['filename'] and d2.suggested_filename.endswith('.pdf') and mlast2['meta'].get('wrong') == 2 and mlast2['meta'].get('similar') == 18, {'fn': d2.suggested_filename, 'len': p_wrong.stat().st_size, 'meta': mlast2['meta']})

        # PDF 구조·이미지 검증
        v = validate_pdf(p_drill)
        chk('다운로드 드릴 PDF: %PDF-1.4 · 2쪽 · A4 595.28×841.89 · DCTDecode×2 · 외부링크 0', v['hdr'].startswith('%PDF-1.4') and v['eof'] and v['count2'] and v['a4'] and v['no_http'] and v['dct'] == 2 and not v['other_filter'] and v['pages'] == 2 and v['mb'] == [595.28, 841.89], {k: v[k] for k in ['bytes','hdr','pages','mb','dct','no_http']})
        im1, im2 = v['imgs'][0], v['imgs'][1]
        chk('드릴 PDF 1쪽 이미지 1654×2339 JPEG · 비백지(글자·번호·칸 뚜렷)', im1.get('nimg') == 1 and im1.get('w') == 1654 and im1.get('h') == 2339 and im1.get('fmt') == 'JPEG' and im1.get('nonwhitePct', 0) > 1.5 and im1.get('dark', 0) > 800 and im1.get('accent', 0) > 100, im1)
        chk('드릴 PDF 2쪽 정답·해설 이미지(1쪽과 다른 쪽)', im2.get('nimg') == 1 and im2.get('w') == 1654 and im2.get('h') == 2339 and im2.get('nonwhitePct', 0) > 1.0 and im2.get('dark', 0) > 300 and im2.get('accent', 0) > 500, im2)
        vw = validate_pdf(p_wrong)
        chk('다운로드 오답 복습지 PDF: 2쪽 A4 · 2쪽에 오답 전용 붉은 표시(내 답·뱃지)', vw['pages'] == 2 and vw['a4'] and vw['dct'] == 2 and vw['imgs'][1].get('red', 0) > 5, vw['imgs'][1])

        # 홈 오답 복습 시트
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(500)
        hr = pg.evaluate("__mgr.homeReview()")
        note = pg.evaluate("[document.getElementById('revPdfNote').textContent, document.getElementById('hPdfDrillBtn').disabled, document.getElementById('hPdfWrongBtn').disabled]")
        chk('홈 오답 복습: 진단 줄 2개 + PDF 버튼 2개 활성 + 안내 문구', hr['n'] == 2 and hr['misRows'] == 2 and hr['firstMis'].startswith('🎯 ') and (not note[1]) and (not note[2]) and ('1장 드릴' in note[0]) and ('지난 오답 2개' in note[0]), {'hr': {k: hr[k] for k in ['n','misRows','firstMis']}, 'note': note})
        shot(pg, 'v46_home_review')
        dl3_ok = []
        for bid, fname in [('hPdfDrillBtn', 'download_home_drill.pdf'), ('hPdfWrongBtn', 'download_home_wrong.pdf')]:
            with pg.expect_download(timeout=25000) as dlx:
                pg.evaluate("(id)=>document.getElementById(id).click()", bid)
            dx = dlx.value; pf = PDFDIR / fname; dx.save_as(str(pf))
            ml = pg.evaluate("__mgr.pdfMeta()")
            dl3_ok.append((bid, dx.suggested_filename, pf.stat().st_size == ml['len'], dx.suggested_filename.endswith('.pdf')))
        chk('홈 오답 복습 🖨️ 1장 드릴 · 오답 복습지 클릭 → 다운로드 2건', all(x[2] and x[3] for x in dl3_ok) and dl3_ok[1][1] == mlast2['filename'], dl3_ok)

        # 저장 유지: 새로고침 후에도 진단 줄 + 오답 복습지 생성
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(900); enter(pg); pg.wait_for_timeout(300)
        lastrev = pg.evaluate("()=>JSON.parse(localStorage.getItem('race.lastWrong')||'null')")
        items = (lastrev or {}).get('items') or []
        chk('localStorage race.lastWrong: 원문 토큰(raw)·진단(mis)·pickText·ansText 저장', len(items) == 2 and all(isinstance(i.get('raw'), list) and len(i['raw']) >= 3 and i.get('mis') and i['mis'].get('ko') and i.get('pickText') and i.get('ansText') for i in items), [(i.get('pickText'), i.get('ansText'), bool(i.get('raw'))) for i in items])
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)
        hr2 = pg.evaluate("__mgr.homeReview()")
        chk('새로고침 후 홈 오답 복습에 진단 줄 유지', hr2['n'] == 2 and hr2['misRows'] == 2 and hr2['firstMis'].startswith('🎯 '), hr2['firstMis'][:80])
        pb = pg.evaluate("()=>__mgr.pdfBuild('wrong')")
        chk('새로고침 뒤 저장된 오답으로 오답 복습지 PDF 재생성(raw 포함)', pb['len'] > 150000 and pb['meta'].get('wrong') == 2 and pb['meta'].get('similar') == 18, pb)
        raw_w = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
        (PDFDIR / 'regen_wrong_after_reload.pdf').write_bytes(raw_w)
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)

        # 만점이면 오답 복습지 버튼 비활성
        okrun = start_combo(pg, 'add', 'low')
        pg.wait_for_timeout(280)
        pg.evaluate("__mgr.finishNow()")
        t0 = time.time()
        while time.time() - t0 < 25:
            if pg.evaluate("document.body.getAttribute('data-screen')") == 'result': break
            pg.wait_for_timeout(250)
        pg.wait_for_timeout(400)
        wd = pg.evaluate("document.getElementById('pdfWrongBtn').disabled")
        chk('틀린 문제 0개 완주 → 오답 복습지 버튼 비활성(드릴 버튼은 활성)', wd is True and pg.evaluate("document.getElementById('pdfDrillBtn').disabled") is False, wd)
        pg.evaluate("document.getElementById('rHomeBtn').click()"); pg.wait_for_timeout(500)

        # 빈 오답 복습 시트(저장 없음) → 버튼 비활성 + 안내 (맨 끝 그룹 E에서 별도 확인)
        chk('C 콘솔 오류 0', not [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l], [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:3])
        if os.environ.get('STOP_AFTER_C') == '1':
            finish(srv, b)

        # ============================================================
        CUR['group'] = 'D. PDF 생성기 — 전 종류·영문·공유 폴백·오프라인'
        del logs[:]
        # 여러 종류 드릴 빌드 (바이트·쪽수·파일명) + 대표 PDF 저장
        builds = [('add','low'),('add','chal'),('sub','high'),('mix','mid'),('mul','low'),('div','high'),('frac','low'),('frac','chal'),('dec','low'),('dec','chal'),('pat','mid'),('shape','low'),('shape','chal'),('ratio','high'),('eq','mid'),('app','chal'),('all','chal'),('all','low')]
        bfails = []; bmeta = []
        for kind, lv in builds:
            r = pg.evaluate("(a)=>__mgr.pdfBuild('drill', a[0], a[1])", [kind, lv])
            bmeta.append((kind, lv, r['len'], r['pages'], r['filename']))
            if not (r['len'] > 150000 and r['pages'] == 2 and r['filename'].endswith('.pdf') and r['meta'].get('count') == 20): bfails.append(r)
        chk('드릴 PDF 18조합(14종×난이도): 2쪽·20문제·파일명·150KB↑', not bfails, bfails[:2] or bmeta[:3])

        for kind, lv, fn in [('add','mid','drill_add_mid.pdf'),('frac','high','drill_frac_high.pdf'),('dec','mid','drill_dec_mid.pdf'),('shape','chal','drill_shape_chal.pdf'),('eq','mid','drill_eq_mid.pdf'),('all','chal','drill_all_chal.pdf')]:
            r = pg.evaluate("(a)=>__mgr.pdfBuild('drill', a[0], a[1])", [kind, lv])
            raw = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
            (PDFDIR / fn).write_bytes(raw)
        vv = [validate_pdf(PDFDIR / fn) for fn in ['drill_add_mid.pdf','drill_frac_high.pdf','drill_shape_chal.pdf','drill_eq_mid.pdf']]
        allok = all(x['pages'] == 2 and x['a4'] and x['dct'] == 2 and x['imgs'][0].get('w') == 1654 and x['imgs'][0].get('h') == 2339 and x['imgs'][0].get('nonwhitePct', 0) > 1.0 and x['imgs'][0].get('dark', 0) > 500 for x in vv)
        chk('대표 4종(덧셈·분수·도형·□) PDF 구조·이미지·내용량 검증', allok, [{'b': x['bytes'], 'nw': x['imgs'][0].get('nonwhitePct'), 'dark': x['imgs'][0].get('dark')} for x in vv])

        # EN 모드 드릴 + 라벨
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(300)
        r_en = pg.evaluate("()=>__mgr.pdfBuild('drill','dec','high')")
        raw_en = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
        (PDFDIR / 'drill_dec_high_en.pdf').write_bytes(raw_en)
        ven = validate_pdf(PDFDIR / 'drill_dec_high_en.pdf')
        chk('EN 드릴 PDF: 영문 파일명·2쪽 A4·이미지 정상', r_en['filename'].startswith('math-drill_1day_dec_high_') and r_en['filename'].endswith('.pdf') and ven['pages'] == 2 and ven['a4'] and ven['imgs'][0].get('w') == 1654, {'fn': r_en['filename'], 'bytes': r_en['len']})
        shot(pg, 'v46_home_en_check')
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(250)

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
        res_share = pg.evaluate("()=>{ var r=__mgr.deliverLast(); return {r:r, call:window.__shareCall}; }")
        pg.wait_for_timeout(200)
        call = pg.evaluate("window.__shareCall")
        chk('navigator.share 폴백: <a download> 불가 시 PDF 파일을 share로 전달', call and call['n'] == 1 and call['type'] == 'application/pdf' and call['name'].endswith('.pdf') and call['size'] > 100000, {'sh': sh, 'call': call, 'res': res_share})
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(800); enter(pg); pg.wait_for_timeout(200)

        # 고정 문구: 가족 대결 금지 / 공개본 🧪 0
        html = pg.evaluate("document.documentElement.innerHTML")
        chk('가족끼리 공부대결 기능 없음(문구 0)', '가족' not in html)
        chk('공개본 🧪 테스트 리모컨 0줄', pg.evaluate("(document.documentElement.innerHTML.match(/🧪/g)||[]).length") == 0)

        # 오프라인: SW v46 캐시 → 오프라인 새로고침 → 주행 + PDF 생성
        sw = pg.evaluate("()=>navigator.serviceWorker.ready.then(r=>({scope:r.scope, active:!!r.active}))")
        pg.wait_for_timeout(1300)
        ck = pg.evaluate("async()=>await caches.keys()")
        chk('SW 활성 + math-racing-v46 캐시', sw.get('active') and ck == ['math-racing-v46'], ck)
        ctx.set_offline(True)
        try:
            pg.reload(wait_until='load', timeout=30000); pg.wait_for_timeout(900)
            chk('오프라인 새로고침 → 타이틀 로드', pg.evaluate("typeof __mgr==='object'"))
            enter(pg)
            chk('오프라인 입장 → 홈', pg.evaluate("document.body.getAttribute('data-screen')") == 'home')
            okoff = start_combo(pg, 'dec', 'high')
            chk('오프라인 주행 시작(dec/high)', okoff and len(pg.evaluate("__mgr.cur()")['expr']) > 0)
            poff = pg.evaluate("()=>__mgr.pdfBuild('drill','frac','high')")
            rawoff = base64.b64decode(pg.evaluate("__mgr.pdfB64()"))
            chk('오프라인에서 학습지 PDF 생성(외부 전송 0)', poff['len'] == len(rawoff) and rawoff[:8] == b'%PDF-1.4' and poff['pages'] == 2, poff)
        except Exception as ex:
            chk('오프라인 시나리오 완주', False, 'EXC ' + str(ex)[:200])
        ctx.set_offline(False)
        chk('D 콘솔 오류 0', not [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l], [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:3])

        # ============================================================
        CUR['group'] = 'E. 레이아웃 — 가로(844×390) · EN 라벨'
        pg.set_viewport_size({'width': 844, 'height': 390})
        pg.goto(BASE, wait_until='load', timeout=60000); pg.wait_for_timeout(800); enter(pg); pg.wait_for_timeout(250)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(450)
        land = pg.evaluate("""()=>{var d=document.getElementById('hPdfDrillBtn').getBoundingClientRect(), w=document.getElementById('hPdfWrongBtn').getBoundingClientRect(), b=document.querySelector('#reviewSheet .shBody').getBoundingClientRect();
          return {sw:document.documentElement.scrollWidth, iw:innerWidth, d:[Math.round(d.left),Math.round(d.right),Math.round(d.height)], w:[Math.round(w.left),Math.round(w.right),Math.round(w.height)], bh:Math.round(b.height), vh:innerHeight};}""")
        chk('가로 844×390 오답 복습 시트: PDF 버튼 2개 화면 안 + 가로 넘침 0', land['sw'] <= land['iw'] and land['d'][0] >= 0 and land['d'][1] <= 844 and land['w'][1] <= 844 and land['d'][2] >= 28, land)
        shot(pg, 'v46_land_home_review')
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(200)
        pg.evaluate("__mgr.lang('en')"); pg.wait_for_timeout(250)
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
        en = pg.evaluate("()=>({d:document.getElementById('hPdfDrillLbl').textContent, w:document.getElementById('hPdfWrongLbl').textContent, note:document.getElementById('revPdfNote').textContent, mis:document.querySelector('#homeRevList .rvmis')?document.querySelector('#homeRevList .rvmis').textContent:''})")
        chk('EN: 버튼 라벨 영문 · 안내/진단 한글 0', en['d'] == '1-Sheet Drill PDF' and en['w'] == 'Wrong-Answer Sheet PDF' and not re.search(r'[가-힣]', en['note'] + en['mis']) and en['mis'].startswith('🎯 You picked '), en)
        shot(pg, 'v46_home_review_en')
        pg.evaluate("document.getElementById('reviewClose').click()"); pg.wait_for_timeout(150)

        # 저장된 오답 0 → 오답 복습지 버튼 비활성 + 1장 드릴은 활성 (같은 페이지에서 저장만 비워 확인)
        pg.evaluate("__mgr.lang('ko')"); pg.wait_for_timeout(200)
        pg.evaluate("localStorage.removeItem('race.lastWrong')")
        pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(800); enter(pg); pg.wait_for_timeout(250)
        pg.evaluate("document.fonts.ready")
        pg.evaluate("document.getElementById('reviewBtn').click()"); pg.wait_for_timeout(400)
        emp = pg.evaluate("()=>({wd:document.getElementById('hPdfWrongBtn').disabled, dd:document.getElementById('hPdfDrillBtn').disabled, note:document.getElementById('revPdfNote').textContent, hr:__mgr.homeReview()})")
        chk('저장된 오답 0: 오답 복습지 버튼 비활성 + 1장 드릴 버튼은 활성', emp['wd'] is True and emp['dd'] is False and '지난 오답 0개' in emp['note'], emp)
        chk('E 콘솔 오류 0', not [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l], [l for l in logs if 'error' in l.lower() or 'PAGEERROR' in l][:3])

        finish(srv, b)

if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as ex:
        import traceback; traceback.print_exc()
        RESULTS.append({'group': CUR['group'], 'name': 'EXCEPTION', 'ok': False, 'extra': str(ex)[:400]})
        dump()
        sys.exit(2)
