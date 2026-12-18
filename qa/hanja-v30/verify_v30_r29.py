#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v30 — Codex v29 재검수 R29-01~R29-07 수정 검증 (Playwright 390×844 · 740×360)

R29-01 HSK 3급 IBT 병음→한자: 성조(ji4) 반영 + 전체 후보(더 보기) → 季 선택·채점
R29-02 문항 보기 4개 밖 후보(学生)도 선택·저장 · 정정·왕복 유지
R29-03 飮(한국 13획)/飲(중국 번체 12획)/饮(간체 7획) 검색·필순·설명 일치
R29-04 PBT 필기 × 기록이 선택지 0번(公交车)으로 저장되지 않음(狗 × · blank · ○ 제외)
R29-05 교과서 어휘 단건 복습(retryOne) TERMS.ko 매칭
R29-06 740×360 가로 풀스크린 플래시카드 첫 줄 잘림 0(스크롤)
R29-07 획순 설명 조사 오류(와는·는) 제거
"""
import json, pathlib, threading, http.server, socketserver, functools, time, sys

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8883
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright

results, errs_all = [], []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:700]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:700]), flush=True)


def wait_for(fn, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            v = fn()
            if v:
                return v
        except Exception:
            pass
        time.sleep(0.08)
    return None


HSK_PY_Q = """(opt) => {
  const q = { part: '쓰기', type: '쓰기', ask: '병음을 보고 한자를 쓰세요.', prompt: opt.py + '  —  ' + opt.mean,
    promptKind: 'text', pywrite: { py: opt.py, plain: opt.plain, mean: opt.mean, word: opt.word },
    write: { trad: opt.word, simp: opt.word, hun: '', eum: '', strokes: 8, strokeList: [], order: false, hs: true },
    options: opt.options.map((w) => ({ label: w, glyph: true })), correct: opt.options.indexOf(opt.word),
    expl: opt.py + ' = ' + opt.word + ' · ' + opt.mean };
  return q;
}"""


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        ctx.add_init_script("try { delete window.speechSynthesis; } catch (e) {}")
        pg = ctx.new_page()
        pg.on('console', lambda m: (errs_all.append(m.text), results.append({'name': 'console: ' + m.text[:80], 'ok': False, 'detail': ''})) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: (errs_all.append(str(e)), results.append({'name': 'pageerror: ' + str(e)[:80], 'ok': False, 'detail': ''})))
        pg.goto(BASE, wait_until='load')
        pg.wait_for_timeout(600)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
        pg.wait_for_timeout(450)

        # ============ R29-01 · R29-02 : HSK IBT 병음→한자 ============
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')")
        pg.wait_for_timeout(250)
        pg.evaluate("""() => { const A = window.__hanjaApp; A.exam.tab = 'hsk'; A.exam.lv = '3'; A.exam.mode = 'ibt'; A.exam.practice = false; A.examStart(); }""")
        pg.wait_for_timeout(250)
        pg.evaluate("""() => { const A = window.__hanjaApp; const st = A.examState();
            const mk = %s;
            st.qs = [ mk({ py: 'jì', plain: 'ji', mean: '계절', word: '季', options: ['几','鸡','极','季'] }), mk({ py: 'yǐ jīng', plain: 'yijing', mean: '이미, 벌써', word: '已经', options: ['一些','一下','以外','已经'] }) ];
            st.ans = [null, null]; st.i = 0; st.typed = {}; A.examRender(); }""" % HSK_PY_Q)
        pg.wait_for_timeout(300)

        # ji (성조 없음) → 4개를 넘는 전체 후보 + 더 보기
        pg.fill('#exPyIn', 'ji')
        pg.wait_for_timeout(350)
        c1 = pg.evaluate("""() => ({ words: [...document.querySelectorAll('#exPyOpts [data-word]')].map(b => b.dataset.word),
            more: (document.querySelector('#exPyOpts [data-pymore]') || {}).innerText || '', hidden: document.getElementById('exPyOpts').hidden })""")
        chk('R29-01 ji 입력: 후보 4개 제한 없음(더 보기 버튼) · 几·鸡·极·急 노출', (not c1['hidden']) and c1['words'] and '더 보기' in c1['more'], c1)
        # 더 보기 → 季 포함 전체 후보
        if c1['more']:
            pg.click('#exPyOpts [data-pymore]'); pg.wait_for_timeout(250)
        c2 = pg.evaluate("() => ({ words: [...document.querySelectorAll('#exPyOpts [data-word]')].map(b => b.dataset.word), more: (document.querySelector('#exPyOpts [data-pymore]') || {}).innerText || '' })")
        chk('R29-01 더 보기 뒤: 季가 후보에 나타남(전체 후보)', '季' in c2['words'] and len(c2['words']) > 4, c2)

        # ji4 (성조 4) → 성조 일치(季 jì)만, 几(jǐ)·鸡(jī)·极(jí)·急(jí) 제외
        pg.fill('#exPyIn', 'ji4')
        pg.wait_for_timeout(350)
        c3 = pg.evaluate("""() => ({ words: [...document.querySelectorAll('#exPyOpts [data-word]')].map(b => b.dataset.word),
            pool: [...new Set(window.__hanjaApp.data.hsk.filter(x => x.lv <= 3 && /^ji/i.test(x.py)).map(x => x.w + ':' + x.py))] })""")
        chk('R29-01 ji4 입력: 季(jì) 후보 포함 · 几(jǐ)·鸡(jī)·极(jí)·急(jí) 제외(성조 구분)',
            '季' in c3['words'] and not any(w in c3['words'] for w in ['几', '鸡', '极', '急']) and c3['words'], (c3['words'], c3['pool'][:12]))
        # 季 클릭 → 저장·채점 정답
        pg.click('#exPyOpts [data-word="季"]')
        pg.wait_for_timeout(350)
        s1 = pg.evaluate("""() => { const A = window.__hanjaApp; const st = A.examState(); const q = st.qs[0]; const a = st.ans[0];
            return { label: a && a.label, done: a && a.done, my: (document.getElementById('trBody').innerText || '').indexOf('季') >= 0,
                     grade: A.examGrade(q, a, 'ibt'), ansText: document.querySelector('.expy-picked') ? document.querySelector('.expy-picked').innerText : '' }; }""")
        chk('R29-01 季 선택: ans.label=季 · 화면에 고른 답 · IBT 채점 정답', s1['label'] == '季' and s1['done'] and s1['grade']['ok'] is True and '季' in s1['ansText'], s1)
        pg.screenshot(path=str(SHOTS / 'r29-01-ji4-candidates.png'))

        # R29-02: 61번 已经 문항에서 xuesheng → 学生 (보기 4개 밖) 선택
        pg.evaluate("() => { const A = window.__hanjaApp; const st = A.examState(); st.i = 1; A.examRender(); }")
        pg.wait_for_timeout(250)
        pg.fill('#exPyIn', 'xuesheng')
        pg.wait_for_timeout(350)
        xw = pg.evaluate("() => [...document.querySelectorAll('#exPyOpts [data-word]')].map(b => b.dataset.word)")
        chk('R29-02 xuesheng 입력: 문항 보기 밖 学生이 활성 후보로 표시', '学生' in xw, xw)
        pg.click('#exPyOpts [data-word="学生"]'); pg.wait_for_timeout(250)
        pg.click('#exPyOpts [data-word="学生"]'); pg.wait_for_timeout(250)
        a2 = pg.evaluate("() => { const st = window.__hanjaApp.examState(); const a = st.ans[1]; return { label: a && a.label, done: a && a.done, grade: window.__hanjaApp.examGrade(st.qs[1], a, 'ibt') }; }")
        chk('R29-02 学生 두 번 눌러도 선택 저장(첫 터치 무시 없음) · 채점은 오답', a2['label'] == '学生' and a2['done'] and a2['grade']['status'] == 'wrong', a2)
        # 정답 已经 선택 → 다시 学生 선택(정정)
        pg.fill('#exPyIn', 'yijing'); pg.wait_for_timeout(300)
        yw = pg.evaluate("() => [...document.querySelectorAll('#exPyOpts [data-word]')].map(b => b.dataset.word)")
        chk('R29-02 yijing 입력: 已经 후보', '已经' in yw, yw)
        pg.click('#exPyOpts [data-word="已经"]'); pg.wait_for_timeout(250)
        a3 = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return st.ans[1] && st.ans[1].label; }")
        chk('R29-02 정답 已经 선택 저장', a3 == '已经', a3)
        pg.fill('#exPyIn', 'xuesheng'); pg.wait_for_timeout(300)
        pg.click('#exPyOpts [data-word="学生"]'); pg.wait_for_timeout(250)
        a4 = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return st.ans[1] && st.ans[1].label; }")
        chk('R29-02 정답 已经 → 다시 学生 누르면 기존 답(已经)이 아니라 学生으로 정정', a4 == '学生', a4)
        # 이동·복귀 유지
        pg.evaluate("() => { const A = window.__hanjaApp; A.examState().i = 0; A.examRender(); }"); pg.wait_for_timeout(200)
        pg.evaluate("() => { const A = window.__hanjaApp; A.examState().i = 1; A.examRender(); }"); pg.wait_for_timeout(250)
        back = pg.evaluate("() => { const st = window.__hanjaApp.examState(); const sel = document.querySelector('#exPyOpts [data-word].sel'); return { label: st.ans[1] && st.ans[1].label, typed: document.getElementById('exPyIn').value, sel: sel ? sel.dataset.word : null }; }")
        chk('R29-02 이동·복귀 뒤에도 입력·선택(学生) 유지', back['label'] == '学生' and back['typed'] == 'xuesheng' and back['sel'] == '学生', back)
        pg.screenshot(path=str(SHOTS / 'r29-02-xuesheng.png'))
        # 제출 → 해설·오답노트가 같은 값
        pg.evaluate("() => window.__hanjaApp.examSubmit(true)")
        pg.wait_for_timeout(350)
        sub = pg.evaluate("""() => { const A = window.__hanjaApp; const w = A.wrongList(); return { n: w.length, words: w.map(x => x.src + ':' + x.chosen), my: A.examState().last ? A.examState().last.res.correct : null }; }""")
        chk('R29-01/02 제출: 季 정답 1개 · 学生 오답노트 기록(src=已经, chosen=学生)', sub['n'] == 1 and sub['words'] == ['已经:学生'] and sub['my'] == 1, sub)
        pg.evaluate("() => window.__hanjaApp.closeTrain()"); pg.wait_for_timeout(200)
        # 오답노트 비우기
        pg.evaluate("() => localStorage.removeItem('hj.wrong')"); pg.wait_for_timeout(100)

        # ============ R29-03 : 飮·飲·饮 ============
        r03 = pg.evaluate("""async () => { const A = window.__hanjaApp; await A.loadStrokeAll();
            const h = A.data.hanja.find(x => x.trad === '飮');
            const s = (q) => { const st = A.state; st.q = q; const r = A.filterHanja().map(x => x.trad); st.q = ''; return r; };
            const kr = A.strokeResolve('飮', 'kr', 'hanja'), cnH = A.strokeResolve('飮', 'cn', 'hanja');
            const cn = A.strokeResolve('饮', 'cn', 'hsk'), krh = A.strokeResolve('饮', 'kr', 'hsk');
            return { simp: h.simp, zh: h.zhWords.map(z => z.w), sYin: s('饮'), sYinTrad: s('飲'), sYinKo: s('飮'),
              kr: { n: kr.D && kr.D.s.length, h: kr.counts.h, note: kr.note },
              cnH: { n: cnH.D && cnH.D.s.length, note: cnH.note },
              cn: { n: cn.D && cn.D.s.length, disp: cn.dispCh, ko: cn.koCh, counts: cn.counts, note: cn.note },
              krh: { n: krh.D && krh.D.s.length, disp: krh.dispCh, counts: krh.counts, note: krh.note } }; }""")
        chk('R29-03 飮 simp=饮 · zhWords 饮料/饮食', r03['simp'] == '饮' and r03['zh'] == ['饮料', '饮食'], (r03['simp'], r03['zh']))
        chk('R29-03 검색: 饮·飲·飮 모두 飮을 찾는다', all('飮' in x for x in [r03['sYin'], r03['sYinTrad'], r03['sYinKo']]), (r03['sYin'], r03['sYinTrad'], r03['sYinKo']))
        n3 = r03['kr']['note'] + ' ' + r03['cnH']['note'] + ' ' + r03['cn']['note']
        chk('R29-03 횟수 구분: 한국 정자 飮 13획 · 중국 번체 飲 12획 · 중국 간체 饮 7획 (필순 데이터 13/12/7)',
            r03['kr']['n'] == 13 and r03['cnH']['n'] == 12 and r03['cn']['n'] == 7 and r03['krh']['n'] == 13
            and '飮 13획' in n3 and '飲 12획' in n3 and '饮 7획' in n3 and r03['cn']['disp'] == '饮' and r03['krh']['disp'] == '飮',
            (r03['kr']['n'], r03['cnH']['n'], r03['cn']['n'], r03['krh']['n'], n3[:200]))
        # UI: 한자 검색 饮 → 飮 카드 · 상세 간체 칸 饮 · HSK 饮料 필순 리드 텍스트
        pg.evaluate("() => window.__hanjaApp.setTab('hanja')"); pg.wait_for_timeout(250)
        pg.fill('#hSearch', '飲'); pg.wait_for_timeout(350)
        gr = pg.evaluate("() => [...document.querySelectorAll('#hGrid .hcard')].map(b => b.dataset.t)")
        chk('R29-03 한자 검색창에 飲 입력 → 飮 카드', gr == ['飮'], gr)
        pg.fill('#hSearch', '饮'); pg.wait_for_timeout(350)
        gr2 = pg.evaluate("() => [...document.querySelectorAll('#hGrid .hcard')].map(b => b.dataset.t)")
        chk('R29-03 한자 검색창에 饮 입력 → 飮 카드', gr2 == ['飮'], gr2)
        pg.fill('#hSearch', ''); pg.wait_for_timeout(200)
        pg.evaluate("() => window.__hanjaApp.openHanja('飮')"); pg.wait_for_timeout(400)
        sh = pg.evaluate("() => ({ ch: document.querySelector('.gbox.side .ch').innerText, lb: document.querySelector('.gbox.side .lb').innerText, tts: document.querySelector('.readrow .spk').dataset.tts, lead: document.querySelector('#soBlock .so-lead').innerText.replace(/\\s+/g, ' ') })")
        chk('R29-03 飮 상세: 간체 칸 饮(간체 중국어) · 발음 data-tts 饮', sh['ch'] == '饮' and sh['lb'] == '간체 중국어' and sh['tts'] == '饮', sh)
        pg.evaluate("() => window.__hanjaApp.sheetClose()"); pg.wait_for_timeout(200)
        pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(350)
        pg.fill('#hkSearch', '饮料'); pg.wait_for_timeout(350)
        pg.click('#hkList [data-hkstroke]')
        wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso .so-stroke')"), timeout=10)
        pg.click('#hkList .hkso-chips [data-hkch="饮"]')
        pg.wait_for_timeout(800)
        lead_cn = pg.evaluate("() => { const p = document.querySelector('#hkList .hkso [data-hkbody]'); return { lead: (p.querySelector('.so-lead') || {}).innerText.replace(/\\s+/g, ' '), note: (p.querySelector('.so-diff-n') || {}).innerText || '', n: p.querySelectorAll('.so-stroke').length }; }")
        pg.click('#hkList .hkso .so-tab[data-solang="kr"]'); pg.wait_for_timeout(700)
        lead_kr = pg.evaluate("() => { const p = document.querySelector('#hkList .hkso [data-hkbody]'); return { lead: (p.querySelector('.so-lead') || {}).innerText.replace(/\\s+/g, ' '), note: (p.querySelector('.so-diff-n') || {}).innerText || '', n: p.querySelectorAll('.so-stroke').length, disp: (p.querySelector('.so-anim') || {}).dataset ? p.querySelector('.so-anim').dataset.ch : '' }; }")
        chk('R29-03 HSK 饮 중국 획순: 안내 "중국 간체 饮 7획 · 한국 정자 飮 13획 · 중국 번체 飲 12획" · 설명에 13/12/7 획 구분',
            '중국 간체 饮 7획' in lead_cn['lead'] and '한국 정자 飮 13획' in lead_cn['lead'] and '중국 번체 飲 12획' in lead_cn['lead'] and '饮 7획' in lead_cn['note'] and lead_cn['n'] == 7, lead_cn)
        chk('R29-03 HSK 饮 → 한국 획순: 한국 정자 飮 13획 · 설명 유지', lead_kr['disp'] == '飮' and lead_kr['n'] == 13 and '한국 정자 飮 13획' in lead_kr['lead'] and '飲 12획' in lead_kr['note'], lead_kr)
        pg.screenshot(path=str(SHOTS / 'r29-03-drink-hsk-kr.png'))

        # ============ R29-04 : HSK PBT 필기 × 오답노트 ============
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(250)
        pg.evaluate("""() => { const A = window.__hanjaApp; A.exam.tab = 'hsk'; A.exam.lv = '2'; A.exam.mode = 'pbt'; A.exam.practice = false; A.examStart(); }""")
        pg.wait_for_timeout(250)
        pg.evaluate("""() => { const A = window.__hanjaApp; const st = A.examState();
            st.qs = [
              { part: '쓰기', type: '쓰기', ask: '병음을 보고 한자를 쓰세요.', prompt: 'gǒu  —  개', promptKind: 'text',
                pywrite: { py: 'gǒu', plain: 'gou', mean: '개', word: '狗' },
                write: { trad: '狗', simp: '狗', hun: '', eum: '', strokes: 8, strokeList: [], order: false, hs: true },
                options: [{ label: '公交车', glyph: true }, { label: '狗', glyph: true }, { label: '猫', glyph: true }, { label: '鸟', glyph: true }], correct: 1,
                expl: 'gǒu = 狗 · 개' },
              { part: '쓰기', type: '쓰기', ask: '병음을 보고 한자를 쓰세요.', prompt: 'zuò fàn  —  밥을 짓다', promptKind: 'text',
                pywrite: { py: 'zuò fàn', plain: 'zuofan', mean: '밥을 짓다', word: '做饭' },
                write: { trad: '做饭', simp: '做饭', hun: '', eum: '', strokes: 11, strokeList: [], order: false, hs: true },
                options: [{ label: '昨天', glyph: true }, { label: '做饭', glyph: true }, { label: '作业', glyph: true }, { label: '坐下', glyph: true }], correct: 1,
                expl: 'zuò fàn = 做饭 · 밥을 짓다' },
              { part: '쓰기', type: '쓰기', ask: '병음을 보고 한자를 쓰세요.', prompt: 'māo  —  고양이', promptKind: 'text',
                pywrite: { py: 'māo', plain: 'mao', mean: '고양이', word: '猫' },
                write: { trad: '猫', simp: '猫', hun: '', eum: '', strokes: 11, strokeList: [], order: false, hs: true },
                options: [{ label: '猫', glyph: true }, { label: '狗', glyph: true }, { label: '鸟', glyph: true }, { label: '鱼', glyph: true }], correct: 0,
                expl: 'māo = 猫 · 고양이' }
            ];
            st.ans = [null, null, null]; st.i = 0; A.examRender(); }""")
        pg.wait_for_timeout(250)
        pg.click('#exMarkX'); pg.wait_for_timeout(300)
        m1 = pg.evaluate("() => { const st = window.__hanjaApp.examState(); const a = st.ans[0]; return { pick: a.pick, mark: a.mark, done: a.done, grade: window.__hanjaApp.examGrade(st.qs[0], a, 'pbt') }; }")
        chk('R29-04 PBT 필기 ×: ans.pick=null · mark=0 · 채점 오답(선택지 0번 아님)', m1['pick'] is None and m1['mark'] == 0 and m1['done'] and m1['grade']['status'] == 'wrong' and m1['grade']['ok'] is False, m1)
        pg.evaluate("() => { const A = window.__hanjaApp; A.examState().i = 1; A.examRender(); }"); pg.wait_for_timeout(200)
        pg.click('#exMarkX'); pg.wait_for_timeout(200)
        pg.evaluate("() => { const A = window.__hanjaApp; A.examState().i = 2; A.examRender(); }"); pg.wait_for_timeout(200)
        pg.click('#exMarkO'); pg.wait_for_timeout(200)
        mo = pg.evaluate("() => { const st = window.__hanjaApp.examState(); const a = st.ans[2]; return { pick: a.pick, mark: a.mark, grade: window.__hanjaApp.examGrade(st.qs[2], a, 'pbt') }; }")
        chk('R29-04 PBT 필기 ○: pick=null · mark=1 · 채점 정답(오답노트 제외)', mo['pick'] is None and mo['mark'] == 1 and mo['grade']['ok'] is True, mo)
        pg.evaluate("() => window.__hanjaApp.examSubmit(true)"); pg.wait_for_timeout(350)
        wn = pg.evaluate("() => { const A = window.__hanjaApp; return A.wrongList().map(x => ({ id: x.id, src: x.src, chosen: x.chosen, correct: x.correct })); }")
        chk('R29-04 제출 뒤 오답노트: 狗(chosen ×) · 做饭(chosen ×)만 · 公交车 없음 · 猫(○) 없음',
            len(wn) == 2 and all(x['chosen'] == '×' for x in wn) and any(x['src'] == '狗' and x['correct'] == '개' for x in wn)
            and any(x['src'] == '做饭' for x in wn) and not any('公交车' in str(x) or '昨天' in str(x) for x in wn), wn)
        pg.screenshot(path=str(SHOTS / 'r29-04-pbt-pen-note.png'))
        pg.evaluate("() => window.__hanjaApp.closeTrain()"); pg.wait_for_timeout(250)

        # ============ R29-05 : 교과서 어휘 단건 복습 ============
        pg.evaluate("() => { const A = window.__hanjaApp; const t = A.terms[0]; localStorage.setItem('hj.wrong', JSON.stringify([{ id: 'tb:' + t.ko, mode: 'tb', sub: 'word', src: t.ko, prompt: t.mean, ask: '다음 뜻에 맞는 교과서 어휘는?', correct: t.ko, chosen: '오답', py: t.pinyin || '', tts: '', at: Date.now() }])); }")
        pg.evaluate("() => window.__hanjaApp.setTab('wrong')"); pg.wait_for_timeout(350)
        pg.click('#wList [data-retry]'); pg.wait_for_timeout(400)
        r05 = pg.evaluate("""() => { const A = window.__hanjaApp; const q = A.quiz.queue[0]; const toast = document.getElementById('toast').textContent || '';
            return { toast: toast, ask: q && q.ask, mode: q && q.mode, opts: q ? q.options.map(o => o.label) : [], playOn: !document.getElementById('qPlay').hidden, ko: A.terms[0].ko }; }""")
        chk('R29-05 교과서 어휘 단건 복습: 문제 열림(문항·보기) · "더 이상 없어요" 아님', r05['playOn'] and r05['ask'] == '다음 뜻에 맞는 교과서 어휘는?' and r05['ko'] in r05['opts'] and '더 이상 없어요' not in r05['toast'], r05)
        pg.screenshot(path=str(SHOTS / 'r29-05-tb-retry-one.png'))
        # 정답 선택 → 오답노트에서 삭제
        pg.click('#qOpts .opt:has-text("' + r05['ko'] + '")'); pg.wait_for_timeout(350)
        wl = pg.evaluate("() => window.__hanjaApp.wrongList().length")
        chk('R29-05 단건 복습에서 정답 → 오답노트에서 삭제', wl == 0, wl)
        pg.evaluate("() => localStorage.removeItem('hj.wrong')")

        # ============ R29-07 : 획순 설명 조사 오류 ============
        pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(350)
        pg.fill('#hkSearch', '学习'); pg.wait_for_timeout(350)
        pg.click('#hkList [data-hkstroke]')
        wait_for(lambda: pg.evaluate("() => !!document.querySelector('#hkList .hkso .so-stroke')"), timeout=10)
        pg.click('#hkList .hkso-chips [data-hkch="学"]'); pg.wait_for_timeout(700)
        t_cn = pg.evaluate("() => { const p = document.querySelector('#hkList .hkso [data-hkbody]'); return { lead: (p.querySelector('.so-lead') || {}).innerText.replace(/\\s+/g, ' '), note: (p.querySelector('.so-diff-n') || {}).innerText || '' }; }")
        pg.click('#hkList .hkso .so-tab[data-solang="kr"]'); pg.wait_for_timeout(700)
        t_kr = pg.evaluate("() => { const p = document.querySelector('#hkList .hkso [data-hkbody]'); return { lead: (p.querySelector('.so-lead') || {}).innerText.replace(/\\s+/g, ' '), note: (p.querySelector('.so-diff-n') || {}).innerText || '' }; }")
        txt = t_cn['lead'] + ' ' + t_cn['note'] + ' ' + t_kr['lead'] + ' ' + t_kr['note']
        chk('R29-07 学 필순 설명: "와는"·"学는" 조사 오류 0 · 횟수 표기(한국 정자 學 16획 · 중국 간체 学 8획)',
            ('와는' not in txt) and ('学는' not in txt) and ('한국 한자 정자 學 16획' in txt) and ('중국 간체 学 8획' in txt), (t_cn, t_kr))
        pg.screenshot(path=str(SHOTS / 'r29-07-xue-note-kr.png'))
        # 조사 오류 전수: 획순 안내 문자열에 '와는'·'과는'·'는 자형' 포함 0
        bad = pg.evaluate("""() => { const A = window.__hanjaApp; const out = [];
            ['学','习','飮','飲','饮','東','车','国','发','长','乐','书','爱','听','说','时'].forEach(ch => { ['kr','cn'].forEach(lang => { ['hsk','hanja'].forEach(ctx => { const r = A.strokeResolve(ch, lang, ctx); if (r && r.note && /와는|과는|는 자형|와 자형/.test(r.note)) out.push([ch, lang, ctx, r.note]); }); }); });
            ['学','习','飮'].forEach(ch => { ['cn','kr'].forEach(mode => { const t = A.strokeNoteText(ch, 8, 16, mode); if (/와는|과는|는 자형/.test(t)) out.push(['note', ch, mode, t]); }); });
            return out; }""")
        chk('R29-07 조사 오류("와는"·"는 자형") 잔존 0 (표본 16자 × 양 탭 × 양 문맥 + strokeNoteText)', bad == [], bad[:2])

        # ============ R29-06 : 740×360 가로 풀스크린 플래시카드 ============
        pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(300)
        pg.fill('#hkSearch', '学习'); pg.wait_for_timeout(350)
        pg.click('#hkFlash'); pg.wait_for_timeout(450)
        pg.set_viewport_size({'width': 740, 'height': 360}); pg.wait_for_timeout(450)
        # 뒤집기(Enter) 후 가로에서 첫 줄부터 읽히는지
        pg.evaluate("() => { const f = document.getElementById('hkFlip'); if (f) { f.focus(); } }")
        pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
        landscape = pg.evaluate("""() => { const card = document.getElementById('hkFlip'); const cr = card.getBoundingClientRect();
            const kids = [...card.children].filter(e => getComputedStyle(e).position !== 'absolute' && e.getBoundingClientRect().height > 0);
            card.scrollTop = 0;
            const first = kids[0].getBoundingClientRect();
            const before = card.scrollTop;
            const atTop = { st: card.scrollTop, firstTop: first.top - cr.top, firstH: first.height };
            card.scrollTop = card.scrollHeight;
            const last = kids[kids.length - 1].getBoundingClientRect();
            const atBot = { st: card.scrollTop, max: card.scrollHeight - card.clientHeight, lastBottom: last.bottom - cr.bottom };
            const out = { sh: card.scrollHeight, ch: card.clientHeight, before: before, atTop: atTop, atBot: atBot, cardH: Math.round(cr.height) };
            card.scrollTop = 0; return out; }""")
        chk('R29-06 740×360 HSK 플래시카드(뒷면): scrollTop 0에서 첫 줄이 카드 안(top ≥ 0)에서 시작 · 끝까지 스크롤해 마지막 버튼 도달',
            landscape['atTop']['firstTop'] >= -0.5 and landscape['atBot']['lastBottom'] <= 1.5 and landscape['atBot']['max'] > 0, landscape)
        pg.screenshot(path=str(SHOTS / 'r29-06-wide-back.png'))
        # 앞면도 확인
        pg.keyboard.press('Enter'); pg.wait_for_timeout(500)
        land2 = pg.evaluate("""() => { const card = document.getElementById('hkFlip'); const cr = card.getBoundingClientRect();
            const kids = [...card.children].filter(e => getComputedStyle(e).position !== 'absolute' && e.getBoundingClientRect().height > 0);
            const first = kids[0].getBoundingClientRect(), last = kids[kids.length - 1].getBoundingClientRect();
            return { firstTop: first.top - cr.top, lastBottomAt0: last.bottom - cr.bottom, sh: card.scrollHeight, ch: card.clientHeight, overflow: card.scrollHeight > card.clientHeight }; }""")
        chk('R29-06 740×360 HSK 플래시카드(앞면): 첫 글자 top ≥ 0 (위쪽 잘림 없음)', land2['firstTop'] >= -0.5, land2)
        pg.screenshot(path=str(SHOTS / 'r29-06-wide-front.png'))
        pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(300)
        pg.evaluate("() => window.__hanjaApp.closeHkPractice()")

        chk('R29 검증 콘솔 오류 0건', errs_all == [], errs_all[:3])
        b.close()

    passed = sum(1 for x in results if x['ok'])
    out = {'total': len(results), 'passed': passed, 'failed': len(results) - passed, 'consoleErrors': errs_all, 'results': results}
    (HERE / 'results-r29-v30.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n=== R29 {passed}/{len(results)} PASS · console errors {len(errs_all)} ===')
    if passed != len(results) or errs_all:
        sys.exit(1)


if __name__ == '__main__':
    main()
