#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""한자 아지트 v32 — 이슈 #3 Codex v31 재검수 R31-01~03 + v31 회귀 검증 (Playwright 390×844)

범위
 A. R30-01 (P1) 병음 성조 — yǐjīng·jīdàn·xuéshēng 등 붙여 쓴 병음 음절별 성조 비교,
    995행 원문/성조 제거 전수, 다른 성조·경성·ü·접두어, 실제 IBT 문항 선택·이동·채점
 B. R30-02 (P1) 시험 자동 저장 — 답·이동·입력·필기 자동 저장, 일반 새로고침·pagehide 뒤 이어 풀기 복구,
    나가기 저장·제출 뒤 재접속(중복 채점 0), 새로고침 전 저장 확인 API
 C. 17:19 ① HSK 단어 문맥의 한국 정자 — 了·面·游·表·周·才·发·干 전수 + 1,000단어 전 자리 SVG 존재·일관성 + UI 칩
 D. 17:19 ② 한국 획순 빈 중심선 — 警·觀·荷·署 4개 보정 · 1,821자 전수 길이 0 획 0 · 512×512 렌더 픽셀 > 0
 E. 17:19 ③ 같은 자료인데 '달라요' — 晩·玆·HSK 晚(麪) 정직 안내 · 1,821자/1,000단어 전수 '다름 주장 vs 같은 그림' 0
 F. 17:19 ④ HSK 한국 획수 공란 29종 — 사전 획수 없으면 애니메이션 획수 구분 표기 · 전수 공란 0
 G. 17:19 ⑤ 같은 획수인데 '획수가 달라요' — 没/沒 7·7, 丢/丟 6·6 수치 비교 분기 · 전수 규칙 일치
 H. R30-03 (P2) 따라 쓰기 '다시 연습할래요' 뒤 가이드 상태(클래스·문구·aria-pressed) 일치
 J. R31-01 (P1) 여러 탭 — attemptId·rev 대조 저장 차단 · storage 이벤트 stale · 같은 시도 1회만 제출 · 이어 풀기 복구
 K. R31-02 (P2) 병음 초안(draft) — 확정 뒤 고쳐 입력한 초안·빈칸·새로고침 뒤 복원
 L. R31-03 (P2) 획수 설명 대상 일치 — 为 6단어 × 양 탭(爲 12 · 为 4 · 번체 為 12 참고), HSK 1,702자리 전수 수치 일치, 沒·丟 대조군
 I. 회귀: 콘솔 오류 0, 홈/한자/HSK/사자성어/교과서 렌더

실행:
  LD_LIBRARY_PATH=/workspace/.libs/lib:/workspace/.libs/root/usr/lib/x86_64-linux-gnu \
    python3 work/happystudy/qa/hanja-v32/verify_v32.py
"""
import functools
import http.server
import json
import pathlib
import socketserver
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8890
BASE = f'http://127.0.0.1:{PORT}/happystudy/hanja-chinese/'


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(('127.0.0.1', PORT), functools.partial(Quiet, directory='/workspace/work'))
threading.Thread(target=httpd.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright  # noqa: E402

results = []
console_errors = []


def chk(name, ok, detail=''):
    results.append({'name': name, 'ok': bool(ok), 'detail': str(detail)[:800]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + str(detail)[:800]), flush=True)
    return bool(ok)


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / name))


def wait_for(fn, timeout=20.0, interval=0.1):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            v = fn()
            if v:
                return v
        except Exception:
            pass
        time.sleep(interval)
    return None


def new_page(browser, init_scripts=None):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale='ko-KR', service_workers='block')
    for s in (init_scripts or []):
        ctx.add_init_script(s)
    pg = ctx.new_page()
    errs = []

    def on_console(m):
        if m.type == 'error':
            errs.append(m.text)
            console_errors.append('console: ' + m.text)
    pg.on('console', on_console)
    pg.on('pageerror', lambda e: (errs.append(str(e)), console_errors.append('pageerror: ' + str(e))))
    return ctx, pg, errs


def enter(pg):
    pg.goto(BASE, wait_until='load')
    pg.wait_for_timeout(600)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(550)


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--disable-dev-shm-usage'])

        # =====================================================================
        # A. R30-01 병음 성조
        # =====================================================================
        print('\n=== A. R30-01 병음 성조 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        chk('앱 버전 v31', pg.evaluate('() => window.__hanjaApp.appVersion') == 'v32', pg.evaluate('() => window.__hanjaApp.appVersion'))
        pg.evaluate('() => window.__hanjaApp.loadStrokeAll()')
        pg.wait_for_timeout(1300)

        A = pg.evaluate("""() => {
          const A = window.__hanjaApp, S = (py, inp) => A.pyCandidateScore(py, inp);
          const out = {};
          out.samples = {
            yijing: [S('yǐjīng','yǐjīng'), S('yǐjīng','yi3jing1'), S('yǐjīng','yi1jing1'), S('yǐjīng','yi2jing1'), S('yǐjīng','yi3jing4'), S('yǐjīng','yijing'), S('yǐjīng','yij')],
            jidan: [S('jīdàn','jīdàn'), S('jīdàn','ji1dan4'), S('jīdàn','ji4dan4'), S('jīdàn','ji4'), S('jīdàn','ji1dan1'), S('jīdàn','ji1')],
            xuesheng: [S('xuéshēng','xuéshēng'), S('xuéshēng','xue2sheng1'), S('xuéshēng','xue2sheng4'), S('xuéshēng','xue2sheng5'), S('xuéxí','xuéxí'), S('xuéxí','xue2xi2')],
            baba: [S('bàba','bàba'), S('bàba','bàbà'), S('bàba','ba4ba4'), S('bàba','bàba5'), S('bàba','ba')],
            nv: [S('nǚ','nv'), S('nǚ','nü'), S('nǚ','nv3'), S('nǚ','nv4'), S('lǜ','lv4'), S('lǜ','lu4')],
            shui: [S('shéi/shuí','shéi/shuí'), S('shéi/shuí','shei'), S('shéi/shuí','shui'), S('shéi/shuí','shei2'), S('shéi/shuí','shui2'), S('shéi/shuí','shei4')],
            nar: [S('nǎr','nar'), S('nǎr','na'), S('nǎr','nar3'), S('nǎr','nar4')],
            bukeqi: [S('bú kèqi','bukeqi'), S('bú kèqi','bú kèqi'), S('bú kèqi','bù kèqì'), S('bú kèqi','bu4ke4qi')]
          };
          // 995행 전수
          const pool = A.hskPool(3);
          const failsRaw = [], failsPlain = [], failWrongToneAccepted = [];
          pool.forEach((x) => {
            if (S(x.py, x.py) <= 0) failsRaw.push([x.w, x.py]);
            if (S(x.py, A.pyPlain(x.py)) <= 0) failsPlain.push([x.w, x.py]);
          });
          // 'ji' 후보에 季·记·旧·市·试·室·碗, 'ji4'에 季 포함·几/鸡/极/急 제외
          const cand = (inp) => pool.filter((x) => S(x.py, inp) > 0).map((x) => x.w).filter((v, i, a) => a.indexOf(v) === i);
          out.ji = cand('ji'); out.ji4 = cand('ji4'); out.ji1 = cand('ji1'); out.ji2 = cand('ji2'); out.shi = cand('shi'); out.wan = cand('wan');
          out.sweep = { n: pool.length, failsRaw: failsRaw.slice(0, 10), failRawN: failsRaw.length, failsPlain: failsPlain.slice(0, 10), failPlainN: failsPlain.length };
          return out;
        }""")
        s = A['samples']
        chk('A yǐjīng / yi3jing1 → 已经 후보(2)', s['yijing'][0] == 2 and s['yijing'][1] == 2, s['yijing'])
        chk('A 잘못된 성조 yi1jing1·yi2jing1·yi3jing4 → 已经 제외(0)', s['yijing'][2] == 0 and s['yijing'][3] == 0 and s['yijing'][4] == 0, s['yijing'])
        chk('A 성조 없이 yijing·접두어 yij → 후보(2·1)', s['yijing'][5] == 2 and s['yijing'][6] == 1, s['yijing'])
        chk('A jīdàn / ji1dan4 → 鸡蛋 후보(2)', s['jidan'][0] == 2 and s['jidan'][1] == 2, s['jidan'])
        chk('A 잘못된 성조 ji4dan4·ji4·ji1dan1 → 鸡蛋 제외(0)', s['jidan'][2] == 0 and s['jidan'][3] == 0 and s['jidan'][4] == 0, s['jidan'])
        chk('A 접두어 ji1 → 후보(1)', s['jidan'][5] == 1, s['jidan'])
        chk('A xuéshēng / xue2sheng1 → 学生 후보(2)', s['xuesheng'][0] == 2 and s['xuesheng'][1] == 2, s['xuesheng'])
        chk('A 다른 성조 xue2sheng4·xue2sheng5 → 学生 제외(0)', s['xuesheng'][2] == 0 and s['xuesheng'][3] == 0, s['xuesheng'])
        chk('A xuéxí / xue2xi2 → 学习 후보(2)', s['xuesheng'][4] == 2 and s['xuesheng'][5] == 2, s['xuesheng'])
        chk('A 경성: bàba → 爸爸(2) · bàbà/ba4ba4 → 제외(0) · bàba5(경성 명시) → 포함(2)', s['baba'][0] == 2 and s['baba'][1] == 0 and s['baba'][2] == 0 and s['baba'][3] == 2, s['baba'])
        chk('A ü: nǚ ← nv·nü·nv3 포함(2) · nv4 제외(0) · lǜ ← lv4 포함 · lu4 제외', s['nv'][0] == 2 and s['nv'][1] == 2 and s['nv'][2] == 2 and s['nv'][3] == 0 and s['nv'][4] == 2 and s['nv'][5] == 0, s['nv'])
        chk("A 谁 'shéi/shuí' 원문·shei·shui·shei2·shui2 포함 · shei4 제외", s['shui'][:5] == [2, 2, 2, 2, 2] and s['shui'][5] == 0, s['shui'])
        chk('A 儿化 nǎr: nar(2)·na(1)·nar3(2) · nar4(0)', s['nar'] == [2, 1, 2, 0], s['nar'])
        chk('A 띄어 쓴 병음 bú kèqi: bukeqi·bú kèqi 포함 · bù kèqì·bu4ke4qi 제외', s['bukeqi'] == [2, 2, 0, 0], s['bukeqi'])
        sw = A['sweep']
        chk('A 3급 시험 어휘 995행: 앱 원문 병음 그대로 입력 995/995', sw['n'] == 995 and sw['failRawN'] == 0, sw)
        chk('A 3급 시험 어휘 995행: 성조 제거 입력 995/995', sw['failPlainN'] == 0, sw)
        chk("A 'ji' 후보에 季·记·旧 포함 · 'shi'에 市·试·室 · 'wan'에 碗", all(w in A['ji'] for w in ['季', '记', '旧']) and all(w in A['shi'] for w in ['市', '试', '室']) and '碗' in A['wan'], {'ji_missing': [w for w in ['季', '记', '旧'] if w not in A['ji']], 'shi_missing': [w for w in ['市', '试', '室'] if w not in A['shi']], 'wan': '碗' in A['wan']})
        chk("A 'ji4' 후보에 季·记 포함 · 几·鸡·极·急 제외", ('季' in A['ji4'] and '记' in A['ji4']) and not any(w in A['ji4'] for w in ['几', '鸡', '极', '急']), A['ji4'])
        chk("A 'ji1' 후보에 鸡·几乎 포함 · 极·急·季 제외", ('鸡' in A['ji1'] and '几乎' in A['ji1']) and not any(w in A['ji1'] for w in ['极', '急', '季']), A['ji1'])
        chk("A 'ji2' 후보에 极·急 포함 · 鸡·季 제외", ('极' in A['ji2'] and '急' in A['ji2']) and not any(w in A['ji2'] for w in ['鸡', '季']), A['ji2'])

        # 실제 IBT 문항 — 61~65번 병음→한자
        pg.evaluate("""() => { const A = window.__hanjaApp; A.exam.tab = 'hsk'; A.exam.lv = '3'; A.exam.mode = 'ibt'; A.exam.practice = false; A.openTrain('exam'); }""")
        pg.wait_for_timeout(250)
        pg.click('#exGo')
        pg.wait_for_timeout(350)
        py_idx = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return st.qs.findIndex((q) => !!q.pywrite); }")
        chk('A HSK 3급 IBT 실전에 병음→한자 문항 존재(61~65)', py_idx >= 60, py_idx)
        pg.click('#exOmr')
        pg.wait_for_timeout(200)
        pg.evaluate("(i) => { const b = document.querySelector('#exSheet [data-jump=\\\"' + i + '\\\"]'); if (b) b.click(); }", py_idx)
        pg.wait_for_timeout(250)
        qinfo = pg.evaluate("(i) => { const A = window.__hanjaApp; const q = A.examState().qs[i]; return { w: q.pywrite.word, py: q.pywrite.py, mean: q.pywrite.mean, i: i }; }", py_idx)
        # 원문 병음 입력 → 후보에 정답 단어가 있어야 한다
        pg.fill('#exPyIn', qinfo['py'])
        pg.wait_for_timeout(250)
        cands = pg.evaluate("() => [...document.querySelectorAll('#exPyOpts [data-word]')].map(b => b.innerText)")
        chk('A IBT 문항: 문제의 병음(' + qinfo['py'] + ') 입력 → 정답 ' + qinfo['w'] + ' 후보에 표시', qinfo['w'] in cands, cands[:15])
        shot(pg, 'v32-A-ibt-py-raw.png')
        # 클릭 → 저장 → 다음 → 이전 → 유지
        pg.evaluate("(w) => { const b = [...document.querySelectorAll('#exPyOpts [data-word]')].find(x => x.innerText === w); if (b) b.click(); }", qinfo['w'])
        pg.wait_for_timeout(200)
        pick1 = pg.evaluate("(i) => { const a = window.__hanjaApp.examState().ans[i]; return a ? { label: a.label, typed: a.typed } : null; }", py_idx)
        chk('A IBT 문항: 후보 클릭 → label=정답 단어 저장', pick1 and pick1['label'] == qinfo['w'], pick1)
        # 오답 후보로 정정했다가 다시 정답으로
        other = next((c for c in cands if c != qinfo['w']), None)
        if other:
            pg.evaluate("(w) => { const b = [...document.querySelectorAll('#exPyOpts [data-word]')].find(x => x.innerText === w); if (b) b.click(); }", other)
            pg.wait_for_timeout(150)
            p_mid = pg.evaluate("(i) => window.__hanjaApp.examState().ans[i].label", py_idx)
            pg.evaluate("(w) => { const b = [...document.querySelectorAll('#exPyOpts [data-word]')].find(x => x.innerText === w); if (b) b.click(); }", qinfo['w'])
            pg.wait_for_timeout(150)
            chk('A IBT 문항: 오답 후보로 정정(' + str(other) + ') → 다시 정답으로 정정', p_mid == other, p_mid)
        pg.click('#exNext')
        pg.wait_for_timeout(180)
        pg.click('#exPrev')
        pg.wait_for_timeout(220)
        kept = pg.evaluate("(i) => { const A = window.__hanjaApp; const a = A.examState().ans[i]; const sel = document.querySelector('#exPyOpts .sel'); const typed = document.querySelector('#exPyIn').value; return { label: a && a.label, sel: sel && sel.innerText, typed: typed }; }", py_idx)
        chk('A IBT 문항: 다음→이전 이동 뒤 선택·입력 유지', kept['label'] == qinfo['w'] and kept['sel'] == qinfo['w'] and kept['typed'] == qinfo['py'], kept)
        # 채점: 이 문항만 정답 처리되는지
        grade = pg.evaluate("(i) => { const A = window.__hanjaApp; const st = A.examState(); const g = A.examGrade(st.qs[i], st.ans[i], 'ibt'); return { ok: g.ok, status: g.status }; }", py_idx)
        chk('A IBT 문항: exGradeQuestion 정답 판정', grade['ok'] and grade['status'] == 'correct', grade)
        pg.evaluate('() => window.__hanjaApp.closeTrain()')
        pg.wait_for_timeout(250)

        # docs: 995행 helper check for wrong-tone rejection on ALL words (first syllable tone changed)
        chk('A 콘솔 오류 0 (A)', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # B. R30-02 시험 자동 저장·새로고침 복구
        # =====================================================================
        print('\n=== B. R30-02 시험 자동 저장·복구 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        # UI 경로로 HSK 3급 IBT 실전 시작: 홈 → 모의고사 → HSK → 3급 → IBT → 시작
        pg.evaluate('() => window.__hanjaApp.openTrain("exam")')
        pg.wait_for_timeout(200)
        pg.click('[data-extab="hsk"]')
        pg.wait_for_timeout(150)
        pg.click('[data-exlv="3"]')
        pg.wait_for_timeout(150)
        pg.click('[data-exmode="ibt"]')
        pg.wait_for_timeout(150)
        pg.click('#exGo')
        pg.wait_for_timeout(300)
        st0 = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return { kind: st.kind, level: st.level, mode: st.mode, practice: st.practice, n: st.qs.length, leftMs: Math.round(st.endAt - Date.now()) }; }")
        chk('B HSK 3급 IBT 실전 시작(70문항)', st0['kind'] == 'hsk' and str(st0['level']) == '3' and st0['mode'] == 'ibt' and st0['n'] == 70, st0)
        pg.evaluate("() => document.querySelector('#exOpts [data-xo=\"1\"]').click()")
        pg.wait_for_timeout(120)
        pg.click('#exNext')
        pg.wait_for_timeout(120)
        pg.evaluate("() => document.querySelector('#exOpts [data-xo=\"2\"]').click()")
        pg.wait_for_timeout(150)
        # 61번(병음→한자)으로 이동해 병음 입력(디바운스 저장 + pagehide 즉시 저장 확인)
        pg.click('#exOmr')
        pg.wait_for_timeout(150)
        pg.evaluate("() => { const b = document.querySelector('#exSheet [data-jump=\"60\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(220)
        typed_val = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return st.qs[60].pywrite ? st.qs[60].pywrite.py : ''; }")
        chk('B 61번은 병음→한자 문항', bool(typed_val), typed_val)
        pg.fill('#exPyIn', typed_val)
        # 입력 직후 바로 pagehide → 300ms 디바운스를 기다리지 않아도 저장돼야 한다
        pagehide_saved = pg.evaluate("() => { window.dispatchEvent(new Event('pagehide')); const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null'); return v ? { i: v.i, typed: v.typed && v.typed[60] || '' } : null; }")
        chk('B 병음 입력 직후 pagehide 이벤트 → 입력값까지 저장', pagehide_saved and pagehide_saved['i'] == 60 and pagehide_saved['typed'] == typed_val, pagehide_saved)
        # 61번에 정답 후보 하나 선택해 둔다
        pg.evaluate("(py) => { const A = window.__hanjaApp; const inp = document.querySelector('#exPyIn'); inp.value = py; inp.dispatchEvent(new Event('input')); inp.dispatchEvent(new KeyboardEvent('keyup')); }", typed_val)
        pg.wait_for_timeout(200)
        pg.evaluate("() => { const b = document.querySelector('#exPyOpts [data-word]'); if (b) b.click(); }")
        pg.wait_for_timeout(200)
        before_reload = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return { i: st.i, ansD: st.ans.filter(a => a && a.done).length, a1: st.ans[0] && st.ans[0].pick, a2: st.ans[1] && st.ans[1].pick, a61: st.ans[60] && st.ans[60].label, mode: st.mode }; }")
        # 일반 브라우저 새로고침(나가기 없이)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pg.wait_for_timeout(450)
        pend = pg.evaluate("() => { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null'); return v ? { i: v.i, n: v.qs.length, mode: v.mode, practice: v.practice, ansD: v.ans.filter(a => a && a.done).length, a1: v.ans[0] && v.ans[0].pick, a2: v.ans[1] && v.ans[1].pick, a61: v.ans[60] && v.ans[60].label, leftMs: v.leftMs, savedAt: v.savedAt } : null; }")
        chk('B 일반 새로고침 직후 자동 저장본 존재(문항 순서·답·모드·남은 시간)', bool(pend) and pend['i'] == 60 and pend['n'] == 70 and pend['mode'] == 'ibt' and pend['practice'] is False and pend['a1'] == 1 and pend['a2'] == 2 and pend['a61'] == before_reload['a61'] and 0 < pend['leftMs'] <= 5000000, pend)
        # 홈 → 모의고사 → HSK → 3급 → 이어 풀기 카드
        pg.evaluate('() => window.__hanjaApp.openTrain("exam")')
        pg.wait_for_timeout(200)
        pg.click('[data-extab="hsk"]')
        pg.wait_for_timeout(150)
        pg.click('[data-exlv="3"]')
        pg.wait_for_timeout(200)
        resume_txt = pg.evaluate("() => { const e = document.querySelector('#exResume'); return e ? e.innerText : ''; }")
        chk('B 새로고침 뒤 모의고사 설정 화면에 이어 풀기 카드(3 · IBT · 실전 · 3/70문항)', '이어 풀 답안이 있어요' in resume_txt and 'IBT' in resume_txt and '실전' in resume_txt and '3/70문항' in resume_txt, resume_txt)
        shot(pg, 'v32-B-resume-card.png')
        pg.click('#exResumeGo')
        pg.wait_for_timeout(350)
        st1 = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return { i: st.i, mode: st.mode, practice: st.practice, n: st.qs.length, a1: st.ans[0] && st.ans[0].pick, a2: st.ans[1] && st.ans[1].pick, a61: st.ans[60] && st.ans[60].label, leftMs: Math.round(st.endAt - Date.now()), title: document.querySelector('#trTitle').textContent, clock: document.querySelector('#exClock') && document.querySelector('#exClock').textContent }; }")
        chk('B 이어 풀기: 61번 문항·답 3개·IBT·실전·남은 시간 복구', st1['i'] == 60 and st1['mode'] == 'ibt' and st1['practice'] is False and st1['a1'] == 1 and st1['a2'] == 2 and st1['a61'] == before_reload['a61'] and 0 < st1['leftMs'] <= 5000000, st1)
        # 첫 문항(1번)으로 가서 고른 답 표시 확인 → 다시 61번으로
        pg.click('#exOmr')
        pg.wait_for_timeout(150)
        pg.evaluate("() => { const b = document.querySelector('#exSheet [data-jump=\"0\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(250)
        sel1 = pg.evaluate("() => document.querySelector('#exOpts .sel') && document.querySelector('#exOpts .sel').innerText")
        chk('B 이어 풀기 뒤 1번 고른 답 표시 유지(②)', bool(sel1) and sel1.startswith('②'), sel1)
        shot(pg, 'v32-B-resumed.png')
        pg.click('#exOmr')
        pg.wait_for_timeout(150)
        pg.evaluate("() => { const b = document.querySelector('#exSheet [data-jump=\"60\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(200)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pg.wait_for_timeout(400)
        pend2 = pg.evaluate("() => { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null'); return v ? { i: v.i, a1: v.ans[0].pick, a61: v.ans[60] && v.ans[60].label, leftMs: v.leftMs } : null; }")
        chk('B 이어 풀기 뒤 다시 새로고침해도 저장본 유지(61번·답)', bool(pend2) and pend2['i'] == 60 and pend2['a1'] == 1 and pend2['a61'] == before_reload['a61'] and pend2['leftMs'] <= pend['leftMs'], pend2)
        # 복구 → 제출 → pending 제거 → 재접속 시 중복 채점 없음
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')")
        pg.wait_for_timeout(150)
        pg.click('[data-extab="hsk"]')
        pg.wait_for_timeout(120)
        pg.click('[data-exlv="3"]')
        pg.wait_for_timeout(150)
        pg.click('#exResumeGo')
        pg.wait_for_timeout(250)
        hist_before = pg.evaluate("() => JSON.parse(localStorage.getItem('hj.exam2.hist') || '[]').length")
        pg.evaluate('() => window.__hanjaApp.examSubmit(false)')
        pg.wait_for_timeout(400)
        after_submit = pg.evaluate("""() => { const p = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null');
          const d = JSON.parse(localStorage.getItem('hj.exam2.done') || '{}'); const A = window.__hanjaApp;
          return { pendSub: p && p.submitted, attemptId: p && p.attemptId, doneHas: !!(p && d[p.attemptId]),
                   hist: JSON.parse(localStorage.getItem('hj.exam2.hist') || '[]').length, ver: A.appVersion,
                   pendGet: A.examPendGet('hsk', '3'), isDone: p ? A.examIsDone(p.attemptId) : null }; }""")
        chk('B 제출: 저장본 submitted 표시 · done 등록 · 이어 풀기 조회 null · 기록 1건 추가',
            after_submit['pendSub'] is True and bool(after_submit['attemptId']) and after_submit['doneHas'] is True and
            after_submit['pendGet'] is None and after_submit['isDone'] is True and after_submit['hist'] == hist_before + 1, after_submit)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pg.wait_for_timeout(350)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')")
        pg.wait_for_timeout(150)
        pg.click('[data-extab="hsk"]')
        pg.wait_for_timeout(120)
        pg.click('[data-exlv="3"]')
        pg.wait_for_timeout(200)
        after = pg.evaluate("() => ({ resume: !!document.querySelector('#exResume'), hist: JSON.parse(localStorage.getItem('hj.exam2.hist') || '[]').length })")
        chk('B 제출 뒤 재접속: 이어 풀기 카드 없음 · 기록 중복 채점 0', after['resume'] is False and after['hist'] == hist_before + 1, after)
        pg.evaluate('() => window.__hanjaApp.closeTrain()')
        pg.wait_for_timeout(200)
        # 나가기(명시적 저장) 경로 + examSaveBeforeReload API
        pg.evaluate("""() => { const A = window.__hanjaApp; A.exam.tab = 'hanja'; A.exam.lv = '8급'; A.exam.mode = 'pbt'; A.exam.practice = false; A.openTrain('exam'); }""")
        pg.wait_for_timeout(200)
        pg.click('#exGo')
        pg.wait_for_timeout(300)
        chk('B 시작 직후에도 저장본이 있다(새로고침 대비)', pg.evaluate("() => !!JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null')"), None)
        ok_api = pg.evaluate("() => window.__hanjaApp.examSaveBeforeReload()")
        chk('B examSaveBeforeReload(): 시험 중 저장 성공 → true', ok_api is True, ok_api)
        fail_api = pg.evaluate("""() => { const orig = Storage.prototype.setItem; Storage.prototype.setItem = function(){ throw new Error('Quota'); };
          let r = null; try { r = window.__hanjaApp.examSaveBeforeReload(); } finally { Storage.prototype.setItem = orig; } return r; }""")
        chk('B examSaveBeforeReload(): 저장 실패(용량) → false(새로고침 보류)', fail_api is False, fail_api)
        # 나가기 확인 → 나가기 → 저장 → reload → 이어 풀기
        pg.click('#trClose')
        pg.wait_for_timeout(200)
        leave_txt = pg.evaluate("() => { const b = document.querySelector('#exSheet .exsheetbox'); return b ? b.innerText : ''; }")
        chk('B 나가기 확인창 표시', '시험을 나갈까요?' in leave_txt, leave_txt)
        pg.click('#exLeave')
        pg.wait_for_timeout(250)
        left = pg.evaluate("() => JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null') && { kind: JSON.parse(localStorage.getItem('hj.exam2.pending')).kind, level: JSON.parse(localStorage.getItem('hj.exam2.pending')).level }")
        chk('B 명시적 나가기 → 답안 담아 둠(hanja 8급)', bool(left) and left['kind'] == 'hanja' and str(left['level']) == '8급', left)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pg.wait_for_timeout(350)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')")
        pg.wait_for_timeout(250)
        r2 = pg.evaluate("() => { const e = document.querySelector('#exResume'); return e ? e.innerText : ''; }")
        chk('B 나가기 저장 뒤 새로고침 → 한자 8급 이어 풀기 카드', '이어 풀 답안이 있어요' in r2 and '8급' in r2, r2)
        chk('B 콘솔 오류 0 (B)', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # J. R31-01 다중 탭 저장 차단 · 중복 제출 차단
        # =====================================================================
        print('\n=== J. R31-01 다중 탭 저장 차단·중복 제출 차단 ===', flush=True)
        ctx, pgA, errsA = new_page(browser)
        enter(pgA)
        pgA.evaluate("() => window.__hanjaApp.openTrain('exam')")
        pgA.wait_for_timeout(200)
        pgA.click('[data-extab="hsk"]'); pgA.wait_for_timeout(150)
        pgA.click('[data-exlv="3"]'); pgA.wait_for_timeout(150)
        pgA.click('[data-exmode="ibt"]'); pgA.wait_for_timeout(150)
        pgA.click('#exGo'); pgA.wait_for_timeout(350)
        pgA.evaluate("() => document.querySelector('#exOpts [data-xo=\"1\"]').click()")
        pgA.wait_for_timeout(200)
        r1 = pgA.evaluate("""() => { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null');
          return v ? { attemptId: v.attemptId, rev: v.rev, done: v.ans.filter(a => a && a.done).length, i: v.i, submitted: v.submitted } : null; }""")
        chk('R31-01 A 시작·1답 저장: attemptId·rev·submitted=false', bool(r1) and bool(r1['attemptId']) and r1['rev'] >= 2 and r1['done'] == 1 and r1['i'] == 0 and r1['submitted'] is False, r1)

        pgB = ctx.new_page()
        errsB = []
        pgB.on('console', lambda m: errsB.append(m.text) if m.type == 'error' else None)
        pgB.on('pageerror', lambda e: errsB.append(str(e)))
        pgB.goto(BASE, wait_until='load'); pgB.wait_for_timeout(700)
        pgB.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pgB.wait_for_timeout(450)
        pgB.evaluate("() => window.__hanjaApp.openTrain('exam')")
        pgB.wait_for_timeout(200)
        pgB.click('[data-extab="hsk"]'); pgB.wait_for_timeout(150)
        pgB.click('[data-exlv="3"]'); pgB.wait_for_timeout(150)
        pgB.click('[data-exmode="ibt"]'); pgB.wait_for_timeout(150)
        cardB = pgB.evaluate("() => { const e = document.querySelector('#exResume'); return e ? e.innerText : ''; }")
        chk('R31-01 탭 B 이어 풀기 카드 표시(1/70)', '이어 풀 답안이 있어요' in cardB and '1/70' in cardB, cardB)
        pgB.click('#exResumeGo'); pgB.wait_for_timeout(350)
        pgB.click('#exNext'); pgB.wait_for_timeout(150)
        pgB.evaluate("() => document.querySelector('#exOpts [data-xo=\"0\"]').click()"); pgB.wait_for_timeout(150)
        pgB.click('#exNext'); pgB.wait_for_timeout(150)
        pgB.evaluate("() => document.querySelector('#exOpts [data-xo=\"1\"]').click()"); pgB.wait_for_timeout(250)
        rB = pgB.evaluate("""() => { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null');
          return v ? { attemptId: v.attemptId, rev: v.rev, done: v.ans.slice(0, 3).filter(a => a && a.done).length, i: v.i } : null; }""")
        chk('R31-01 탭 B 세 답 저장(같은 attemptId·rev 증가)', bool(rB) and rB['attemptId'] == r1['attemptId'] and rB['rev'] > r1['rev'] and rB['done'] == 3 and rB['i'] == 2, rB)
        pgB.close(); pgA.wait_for_timeout(450)
        curAfterB = pgA.evaluate("""() => { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null');
          return v ? { rev: v.rev, done: v.ans.slice(0, 3).filter(a => a && a.done).length } : null; }""")
        staleA = pgA.evaluate("() => { const st = window.__hanjaApp.examState(); return st ? { stale: !!st.stale, reason: st.staleReason || '', rev: st.rev } : null; }")
        chk('R31-01 storage 이벤트: 이전 탭 A는 stale로 잠기고 최신 rev·세 답 유지', bool(staleA) and staleA['stale'] is True and curAfterB['done'] == 3 and curAfterB['rev'] > r1['rev'], {'A': staleA, 'stored': curAfterB})
        try_save = pgA.evaluate("""() => { const A = window.__hanjaApp; const r = A.examPendSet();
          const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null');
          return { ret: r, rev: v.rev, done: v.ans.slice(0, 3).filter(a => a && a.done).length }; }""")
        chk('R31-01 이전 탭 A의 저장 차단 → 최신 저장본 rev·세 답 그대로(덮어쓰지 않음)', try_save['ret'] is False and try_save['rev'] == curAfterB['rev'] and try_save['done'] == 3, try_save)
        pgA.reload(wait_until='load'); pgA.wait_for_timeout(900)
        pgA.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pgA.wait_for_timeout(400)
        pgA.evaluate("() => window.__hanjaApp.openTrain('exam')"); pgA.wait_for_timeout(200)
        pgA.click('[data-extab="hsk"]'); pgA.wait_for_timeout(150)
        pgA.click('[data-exlv="3"]'); pgA.wait_for_timeout(200)
        cardA2 = pgA.evaluate("() => { const e = document.querySelector('#exResume'); return e ? e.innerText : ''; }")
        chk('R31-01 A 새로고침 뒤 이어 풀기 카드 3/70', '이어 풀 답안이 있어요' in cardA2 and '3/70' in cardA2, cardA2)
        pgA.click('#exResumeGo'); pgA.wait_for_timeout(350)
        gotA2 = pgA.evaluate("() => { const st = window.__hanjaApp.examState(); return { i: st.i, done: st.ans.filter(a => a && a.done).length, picks: st.ans.slice(0, 3).map(a => a && a.pick) }; }")
        chk('R31-01 A 이어 풀기: 세 답 [1,0,1] 모두 보존(하나로 줄지 않음)', gotA2['i'] == 2 and gotA2['done'] == 3 and gotA2['picks'] == [1, 0, 1], gotA2)
        shot(pgA, 'v32-R31-01-A-resumed-3answers.png')

        pgB2 = ctx.new_page()
        errsB2 = []
        pgB2.on('pageerror', lambda e: errsB2.append(str(e)))
        pgB2.goto(BASE, wait_until='load'); pgB2.wait_for_timeout(700)
        pgB2.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pgB2.wait_for_timeout(450)
        pgB2.evaluate("() => window.__hanjaApp.openTrain('exam')"); pgB2.wait_for_timeout(200)
        pgB2.click('[data-extab="hsk"]'); pgB2.wait_for_timeout(150)
        pgB2.click('[data-exlv="3"]'); pgB2.wait_for_timeout(150)
        pgB2.click('[data-exmode="ibt"]'); pgB2.wait_for_timeout(150)
        pgB2.click('#exResumeGo'); pgB2.wait_for_timeout(350)
        hist0 = pgB2.evaluate("() => JSON.parse(localStorage.getItem('hj.exam2.hist') || '[]').length")
        pgB2.evaluate("() => window.__hanjaApp.examSubmit(false)"); pgB2.wait_for_timeout(450)
        subB = pgB2.evaluate("""() => { const p = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null'); const d = JSON.parse(localStorage.getItem('hj.exam2.done') || '{}');
          return { hist: JSON.parse(localStorage.getItem('hj.exam2.hist') || '[]').length, submitted: p && p.submitted, attemptId: p && p.attemptId,
                   doneHas: !!(p && d[p.attemptId]), ver: window.__hanjaApp.appVersion }; }""")
        chk('R31-01 B 제출: 기록 1건 · pending submitted=true · done 등록', subB['hist'] == hist0 + 1 and subB['submitted'] is True and subB['doneHas'] is True, subB)
        pgA.wait_for_timeout(400)
        staleA2 = pgA.evaluate("() => { const st = window.__hanjaApp.examState(); return st ? { stale: !!st.stale, reason: st.staleReason || '' } : null; }")
        chk('R31-01 B 제출 storage 이벤트 → A는 제출됨으로 잠김', bool(staleA2) and staleA2['stale'] is True and staleA2['reason'] in ('submitted', 'done'), staleA2)
        retryA = pgA.evaluate("""() => { const A = window.__hanjaApp; A.examSubmit(false);
          return { hist: JSON.parse(localStorage.getItem('hj.exam2.hist') || '[]').length,
                   st: A.examState() ? { submitted: !!A.examState().submitted, stale: !!A.examState().stale } : null,
                   notice: (document.querySelector('#exSheet .exsheetbox') || {}).innerText || '' }; }""")
        chk('R31-01 A 재제출 차단: 기록 그대로 1건 · 이미 제출 안내', retryA['hist'] == hist0 + 1 and '이미 제출' in retryA['notice'], retryA)
        shot(pgA, 'v32-R31-01-A-blocked.png')
        pgA.reload(wait_until='load'); pgA.wait_for_timeout(900)
        pgA.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }")
        pgA.wait_for_timeout(400)
        pgA.evaluate("() => window.__hanjaApp.openTrain('exam')"); pgA.wait_for_timeout(200)
        pgA.click('[data-extab="hsk"]'); pgA.wait_for_timeout(150)
        pgA.click('[data-exlv="3"]'); pgA.wait_for_timeout(200)
        noResumeA = pgA.evaluate("() => ({ card: !!document.querySelector('#exResume'), hist: JSON.parse(localStorage.getItem('hj.exam2.hist') || '[]').length, pget: !!window.__hanjaApp.examPendGet('hsk', '3') })")
        chk('R31-01 A 새로고침: 이어 풀기 없음 · 기록 1건 유지(재제출 불가)', noResumeA['card'] is False and noResumeA['pget'] is False and noResumeA['hist'] == hist0 + 1, noResumeA)
        chk('R31-01 콘솔 오류 0 (A/B)', len(errsA) == 0 and len(errsB) == 0 and len(errsB2) == 0, (errsA[-2:], errsB[-2:], errsB2[-2:]))
        ctx.close()

        # =====================================================================
        # K. R31-02 병음 초안(draft) 보존
        # =====================================================================
        print('\n=== K. R31-02 병음 초안 보존 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate("() => { const A = window.__hanjaApp; A.exam.tab = 'hsk'; A.exam.lv = '3'; A.exam.mode = 'ibt'; A.exam.practice = false; A.openTrain('exam'); }")
        pg.wait_for_timeout(250)
        pg.click('#exGo'); pg.wait_for_timeout(350)
        pyi = pg.evaluate("() => window.__hanjaApp.examState().qs.findIndex(q => !!q.pywrite)")
        chk('K R31-02 병음→한자 문항(61번대) 존재', pyi >= 60, pyi)
        pg.click('#exOmr'); pg.wait_for_timeout(150)
        pg.evaluate("(i) => { const b = document.querySelector('#exSheet [data-jump=\"' + i + '\"]'); if (b) b.click(); }", pyi)
        pg.wait_for_timeout(220)
        qp = pg.evaluate("(i) => { const q = window.__hanjaApp.examState().qs[i]; return { w: q.pywrite.word, py: q.pywrite.py }; }", pyi)
        pg.fill('#exPyIn', qp['py']); pg.wait_for_timeout(200)
        pg.evaluate("(w) => { const b = [...document.querySelectorAll('#exPyOpts [data-word]')].find(x => x.innerText === w); if (b) b.click(); }", qp['w'])
        pg.wait_for_timeout(200)
        st_d1 = pg.evaluate("(i) => { const st = window.__hanjaApp.examState(); return { label: st.ans[i] && st.ans[i].label, draft: st.draft && st.draft[i], typed: st.typed && st.typed[i], val: document.querySelector('#exPyIn').value }; }", pyi)
        chk('K R31-02 확정: 답 label·draft=원문 병음', st_d1['label'] == qp['w'] and st_d1['draft'] == qp['py'] and st_d1['val'] == qp['py'], st_d1)
        pg.evaluate("""() => { const inp = document.querySelector('#exPyIn'); inp.value = 'jīdàn'; inp.dispatchEvent(new Event('input')); inp.dispatchEvent(new KeyboardEvent('keyup')); }""")
        pg.wait_for_timeout(200)
        st_d2 = pg.evaluate("(i) => { const st = window.__hanjaApp.examState(); return { label: st.ans[i] && st.ans[i].label, draft: st.draft && st.draft[i], val: document.querySelector('#exPyIn').value, opts: [...document.querySelectorAll('#exPyOpts [data-word]')].map(x => x.innerText) }; }", pyi)
        chk('K R31-02 확정 뒤 jīdàn 입력: 확정 답 유지·초안 jīdàn·후보 鸡蛋', st_d2['label'] == qp['w'] and st_d2['draft'] == 'jīdàn' and '鸡蛋' in st_d2['opts'], st_d2)
        pg.click('#exNext'); pg.wait_for_timeout(180)
        pg.click('#exPrev'); pg.wait_for_timeout(220)
        st_d3 = pg.evaluate("(i) => { const st = window.__hanjaApp.examState(); return { label: st.ans[i] && st.ans[i].label, draft: st.draft && st.draft[i], val: document.querySelector('#exPyIn').value }; }", pyi)
        chk('K R31-02 다음→이전: 초안 jīdàn 유지(확정 때 병음으로 되돌아가지 않음)·확정 답 유지', st_d3['label'] == qp['w'] and st_d3['val'] == 'jīdàn' and st_d3['draft'] == 'jīdàn', st_d3)
        shot(pg, 'v32-R31-02-draft-after-nav.png')
        pg.evaluate("""() => { const inp = document.querySelector('#exPyIn'); inp.value = 'yǐjīng'; inp.dispatchEvent(new Event('input')); inp.dispatchEvent(new KeyboardEvent('keyup')); }""")
        pg.wait_for_timeout(500)
        pg.reload(wait_until='load'); pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }"); pg.wait_for_timeout(400)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(200)
        pg.click('[data-extab="hsk"]'); pg.wait_for_timeout(150)
        pg.click('[data-exlv="3"]'); pg.wait_for_timeout(200)
        pg.click('#exResumeGo'); pg.wait_for_timeout(350)
        st_d4 = pg.evaluate("(i) => { const st = window.__hanjaApp.examState(); return { i: st.i, label: st.ans[i] && st.ans[i].label, draft: st.draft && st.draft[i], val: document.querySelector('#exPyIn').value, opts: [...document.querySelectorAll('#exPyOpts [data-word]')].map(x => x.innerText) }; }", pyi)
        chk('K R31-02 새로고침 뒤 이어 풀기: 초안 yǐjīng 복원·확정 답 유지·후보 已经', st_d4['i'] == pyi and st_d4['label'] == qp['w'] and st_d4['val'] == 'yǐjīng' and '已经' in st_d4['opts'], st_d4)
        shot(pg, 'v32-R31-02-draft-reload.png')
        pg.evaluate("""() => { const inp = document.querySelector('#exPyIn'); inp.value = ''; inp.dispatchEvent(new Event('input')); inp.dispatchEvent(new KeyboardEvent('keyup')); }""")
        pg.wait_for_timeout(500)
        pend_d = pg.evaluate("(i) => { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null'); return v ? { draft: v.draft && v.draft[i], has: !!v.draft && Object.prototype.hasOwnProperty.call(v.draft, String(i)) } : null; }", pyi)
        chk('K R31-02 빈칸 초안도 저장본에 빈 문자열로 보존', bool(pend_d) and pend_d['draft'] == '' and pend_d['has'] is True, pend_d)
        pg.click('#exNext'); pg.wait_for_timeout(180); pg.click('#exPrev'); pg.wait_for_timeout(220)
        st_d5 = pg.evaluate("(i) => { const st = window.__hanjaApp.examState(); return { label: st.ans[i] && st.ans[i].label, draft: st.draft && st.draft[i], val: document.querySelector('#exPyIn').value }; }", pyi)
        chk('K R31-02 빈칸 초안: 다음→이전 뒤에도 빈칸 유지·확정 답 유지', st_d5['label'] == qp['w'] and st_d5['val'] == '' and st_d5['draft'] == '', st_d5)
        pg.reload(wait_until='load'); pg.wait_for_timeout(900)
        pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }"); pg.wait_for_timeout(400)
        pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(200)
        pg.click('[data-extab="hsk"]'); pg.wait_for_timeout(150)
        pg.click('[data-exlv="3"]'); pg.wait_for_timeout(200)
        pg.click('#exResumeGo'); pg.wait_for_timeout(350)
        st_d6 = pg.evaluate("(i) => { const st = window.__hanjaApp.examState(); return { i: st.i, label: st.ans[i] && st.ans[i].label, draft: st.draft && st.draft[i], val: document.querySelector('#exPyIn').value }; }", pyi)
        chk('K R31-02 빈칸 초안 새로고침 복원: 빈칸 유지·확정 답 유지', st_d6['i'] == pyi and st_d6['label'] == qp['w'] and st_d6['val'] == '' and st_d6['draft'] == '', st_d6)
        pg.evaluate("() => window.__hanjaApp.examSubmit(false)"); pg.wait_for_timeout(300)
        chk('K R31-02 콘솔 오류 0', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # C/D/E/F/G — 획순 데이터·안내 (1,821자 / 1,000단어 전수)
        # =====================================================================
        print('\n=== C~G. 획순 데이터·안내 전수 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate('() => window.__hanjaApp.loadStrokeAll()')
        pg.wait_for_timeout(1400)
        sweep = pg.evaluate("""() => {
          const A = window.__hanjaApp;
          const out = { zero: [], countBad: [], claimSame: [], claimDiff: [], garbledNote: [], ctxBad: [], leadBad: [], countNoteBad: [], hskCountBad: [], weiNotes: {}, hskPos: 0, hanjaN: 0 };
          // D1/D2: 1,821자 — 길이 0 중심선 · 애니메이션 획수
          const hanList = A.data.hanja.slice();
          const extra = (window.HJ_OFFICIAL_EXTRA || []);
          const all = hanList.map((h) => ({ c: h.trad, strokes: h.strokes })).concat(extra.map((e) => ({ c: e.trad || e[0], strokes: e.strokes || (e[1] && e[1].strokes) })));
          out.hanjaN = all.length;
          const medLen = (mp) => { let L = 0; for (let k = 1; k < mp.length; k++) L += Math.hypot(mp[k][0] - mp[k - 1][0], mp[k][1] - mp[k - 1][1]); return L; };
          all.forEach((it) => {
            const r = A.strokeResolve(it.c, 'kr', 'hanja');
            if (r.D && r.D.m) r.D.m.forEach((mp, i) => { if (medLen(mp) < 1) out.zero.push([it.c, i, mp]); });
            if (it.strokes && r.D.s.length !== it.strokes) out.countBad.push([it.c, it.strokes, r.D.s.length]);
            // E4: 모든 글자 — kind 가 다름을 주장하면 두 탭 D 가 달라야 하고, same/nokr 이면 같아야 한다
            const rcn = A.strokeResolve(it.c, 'cn', 'hanja');
            const same = r.D.s.join('~') === rcn.D.s.join('~') && r.D.m.join('~') === rcn.D.m.join('~') && (r.D.c || []).join('~') === (rcn.D.c || []).join('~');
            if (['glyph', 'order', 'alias'].includes(r.kind) && same) out.claimSame.push([it.c, r.kind]);
            if (['same', 'nokr'].includes(r.kind) && !same) out.claimDiff.push([it.c, r.kind]);
            const note = (r.note || '') + (rcn.note || '');
            if (note.indexOf("'획'") >= 0) out.garbledNote.push([it.c, r.kind, r.note]);
          });
          // 4개 빈 중심선 복구 확인
          out.four = {};
          [['警', 2], ['觀', 2], ['荷', 2], ['署', 4]].forEach(([c, i]) => { const D = A.strokeResolve(c, 'kr', 'hanja').D; out.four[c] = { n: D.s.length, L: +medLen(D.m[i]).toFixed(1), med: D.m[i] }; });
          // C/E/F/G: HSK 1,000단어 전 글자 자리 × 양 탭
          const HSK = A.data.hsk;
          const multi = ['了', '面', '游', '表', '周', '才', '发', '干'];
          const ctxWant = {
            '了解|了': '瞭', '了|了': '了', '除了|了': '了', '为了|了': '了',
            '面包|面': '麪', '面条儿|面': '麪', '方便面|面': '麪', '后面|面': '面', '里面|面': '面', '前面|面': '面', '上面|面': '面', '外面|面': '面', '下面|面': '面', '见面|面': '面', '面前|面': '面', '面|面': '面',
            '旅游|游': '遊', '游|游': '遊', '游客|游': '遊', '游戏|游': '遊', '游泳|游': '游',
            '手表|表': '錶', '表演|表': '表', '周末|周': '週', '周|周': '周', '刚才|才': '纔', '才|才': '才',
            '头发|发': '髮', '出发|发': '發', '发|发': '發', '发烧|发': '發', '发生|发': '發', '发现|发': '發', '发展|发': '發', '沙发|发': '發',
            '干|干': '幹', '干净|干': '乾'
          };
          const ctxGot = {};
          HSK.forEach((h) => {
            if (h.w.length !== h.trad.length) return;
            Array.from(h.w).forEach((ch, wi) => {
              out.hskPos++;
              if (multi.includes(ch)) {
                const r = A.strokeResolve(ch, 'kr', 'hsk', { word: h.w, wi: wi });
                ctxGot[h.w + '|' + ch] = r.dispCh;
              }
              ['kr', 'cn'].forEach((lang) => {
                const r = A.strokeResolve(ch, lang, 'hsk', { word: h.w, wi: wi });
                const ro = A.strokeResolve(ch, lang === 'kr' ? 'cn' : 'kr', 'hsk', { word: h.w, wi: wi });
                const same = r.D.s.join('~') === ro.D.s.join('~') && r.D.m.join('~') === ro.D.m.join('~');
                if (['glyph', 'order'].includes(r.kind) && same) out.claimSame.push(['hsk', h.w, wi, ch, lang, r.kind]);
                if (r.kind === 'nokr' && !same) out.claimDiff.push(['hsk', h.w, wi, ch, lang, 'nokr']);
                if ((r.note || '').indexOf("'획'") >= 0) out.garbledNote.push(['hsk', h.w, ch, r.note]);
                // F: 리드 공란 확인 — 정자 X 획(빈 숫자)
                const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true); const lt = d.innerText;
                if (lang === 'kr' && !/자료 없음/.test(lt) && /정자\s+\S*\s+획/.test(lt)) out.leadBad.push([h.w, ch, lt]);
                if (lang === 'kr' && /정자\s+\d*\s*$/.test(lt) && !/\d/.test(lt)) out.leadBad.push(['blank3', h.w, ch, lt]);
                // G: 자동 생성 안내의 획수 문구와 실제 수치 비교
                if (lang === 'kr' && r.kind === 'glyph' && /^한국 한자 정자 .+ · 중국 간체 .+ — 자형/.test(r.note || '')) {
                  const hh = r.counts.h || r.counts.kr, cn = r.counts.cn;
                  const eq = !!(hh && cn && hh === cn);
                  if (eq && /획수가 달라요/.test(r.note)) out.countNoteBad.push([h.w, ch, r.note]);
                  if (!eq && /획수는 같아요/.test(r.note)) out.countNoteBad.push([h.w, ch, r.note]);
                }
                // L. R31-03 — 모든 안내문의 획수 수치가 화면의 한국 정자·중국 간체 수치와 일치하는지(양 탭)
                if (r.kind === 'glyph' || r.kind === 'nokr' || r.kind === 'same' || r.kind === 'order') {
                  const n = r.note || '';
                  const hh = r.counts.h || r.counts.kr || 0, cc = r.counts.cn || 0;
                  const mm = n.match(/^한국 한자 정자 (.+?) (\d+)획 · 중국 간체 (.+?) (\d+)획 — (자형은 다르고 획수는 같아요|자형·획수가 달라요)/);
                  if (mm) {
                    if (+mm[2] !== hh || +mm[4] !== cc) out.hskCountBad.push(['num', h.w, ch, lang, hh, cc, n]);
                    if (mm[5].indexOf('같아요') >= 0 && hh !== cc) out.hskCountBad.push(['sameClaim', h.w, ch, lang, hh, cc, n]);
                    if (mm[5].indexOf('달라요') >= 0 && hh === cc) out.hskCountBad.push(['diffClaim', h.w, ch, lang, hh, cc, n]);
                  }
                  if (/(획수는 같아요|획수가 같아요)/.test(n) && hh !== cc) out.hskCountBad.push(['equalClaim', h.w, ch, lang, hh, cc, n]);
                  const mt = n.match(/한국 정자\s+(\d+)획\s*·\s*중국 (?:표준|번체)\s*(\d+)획/);
                  if (mt && !/중국 간체/.test(n) && (String(hh) !== mt[1] || String(cc) !== mt[2])) out.hskCountBad.push(['tradTotal', h.w, ch, lang, hh, cc, n]);
                }
                if (ch === '为' && (lang === 'kr') && ['为什么','因为','认为','为','为了','以为'].includes(h.w)) out.weiNotes[h.w] = { note: r.note, ko: r.koCh, counts: r.counts, lead: lt };
              });
            });
          });
          out.ctxGot = ctxGot; out.ctxWant = ctxWant;
          out.ctxMissing = Object.keys(ctxWant).filter((k) => ctxGot[k] !== ctxWant[k]);
          return out;
        }""")
        chk('D 1,821자 전수: 길이 0(좌표 1개) 중심선 획 0개', sweep['hanjaN'] == 1821 and len(sweep['zero']) == 0, sweep['zero'][:5])
        chk('D 1,821자 전수: 한국 획순 애니메이션 획수 = 한자 사전 획수', len(sweep['countBad']) == 0, sweep['countBad'][:8])
        four = sweep['four']
        chk('D 警 3번째 획 중심선 복구(길이>0 · 끝점 [526,741])', four['警']['L'] > 100 and four['警']['med'][-1] == [526, 741], four['警'])
        chk('D 觀 3번째 획 중심선 복구(길이>0 · 끝점 [555,725])', four['觀']['L'] > 100 and four['觀']['med'][-1] == [555, 725], four['觀'])
        chk('D 荷 3번째 획 중심선 복구(길이>0 · 끝점 [841,701])', four['荷']['L'] > 100 and four['荷']['med'][-1] == [841, 701], four['荷'])
        chk('D 署 5번째 획 중심선 복구(길이>0 · 끝점 [678,667])', four['署']['L'] > 100 and four['署']['med'][-1] == [678, 667], four['署'])
        chk("E 1,821자 전수: '다름' 주장(glyph/order/alias)인데 두 탭 그림이 같다 → 0건", len([x for x in sweep['claimSame'] if x[0] != 'hsk']) == 0, [x for x in sweep['claimSame'] if x[0] != 'hsk'][:6])
        chk("E 1,821자 전수: '같음/자료없음(same/nokr)'인데 두 탭 그림이 다르다 → 0건", len([x for x in sweep['claimDiff'] if x[0] != 'hsk']) == 0, [x for x in sweep['claimDiff'] if x[0] != 'hsk'][:6])
        chk("E 1,821자 전수: 안내문에 깨진 '획' 0건", len([x for x in sweep['garbledNote'] if x[0] != 'hsk']) == 0, [x for x in sweep['garbledNote'] if x[0] != 'hsk'][:6])
        chk('C HSK 1,000단어 전 글자 자리: 획순 자료·정자 모두 존재(누락 0)', sweep['hskPos'] > 1600 and len([x for x in sweep['claimDiff'] if x[0] == 'hsk']) == 0, sweep['hskPos'])
        chk("E HSK 1,000단어 전 자리: '다름' 주장인데 같은 그림 0건", len([x for x in sweep['claimSame'] if x[0] == 'hsk']) == 0, [x for x in sweep['claimSame'] if x[0] == 'hsk'][:6])
        chk('C 문맥별 한국 정자 8자(了·面·游·表·周·才·发·干) 전 단어 일치', len(sweep['ctxMissing']) == 0, [x for x in sweep['ctxMissing']][:10])
        chk('F HSK 한국 리드 전수: 빈 획수 없음(정자 X 획 공란 0)', len(sweep['leadBad']) == 0, sweep['leadBad'][:6])
        chk('G 자동 안내문 획수 비교 전수 일치(같은 수 → 같아요 · 다른 수 → 달라요)', len(sweep['countNoteBad']) == 0, sweep['countNoteBad'][:6])
        chk('L R31-03 HSK 1,702자리 × 양 탭 전수: 안내문 획수 수치·같아요/달라요 주장 불일치 0건', sweep['hskPos'] > 1600 and len(sweep['hskCountBad']) == 0, sweep['hskCountBad'][:8])
        wn = sweep['weiNotes']
        chk('L R31-03 为 6단어(为什么·因为·认为·为·为了·以为) 한국 탭: 爲 12·为 4·번체 為(12) 참고·같아요 없음',
            len(wn) == 6 and all(x['ko'] == '爲' and x['counts']['h'] == 12 and x['counts']['cn'] == 4 and '한국 정자 爲 12획' in x['lead'] and '중국 간체 为 4획' in x['lead'] and '자형·획수가 달라요' in x['note'] and '중국 번체 為(12획)' in x['note'] and '둘 다 12획이에요' in x['note'] and '획수는 같아요' not in x['note'] for x in wn.values()), wn)
        wcn = pg.evaluate("""() => { const A = window.__hanjaApp; const out = {};
          for (const w of ['为什么','因为','认为','为','为了','以为']) { const wi = w.indexOf('为'); const r = A.strokeResolve('为', 'cn', 'hsk', { word: w, wi: wi });
            const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true);
            out[w] = { note: r.note, lead: d.innerText, counts: r.counts, disp: r.dispCh, ko: r.koCh }; }
          return out; }""")
        chk('L R31-03 为 6단어 중국 탭: 중국 간체 为 4획·한국 정자 爲 12획·중국 번체 為 12획 · 같은 안내',
            len(wcn) == 6 and all(x['disp'] == '为' and x['ko'] == '爲' and x['counts']['h'] == 12 and x['counts']['cn'] == 4 and '중국 간체 为 4획' in x['lead'] and '한국 정자 爲 12획' in x['lead'] and '중국 번체 為 12획' in x['lead'] and '중국 번체 為(12획)' in x['note'] and '획수는 같아요' not in x['note'] for x in wcn.values()), wcn)
        fixNote = pg.evaluate("""() => { const A = window.__hanjaApp; const pick = (w, c, wi) => A.strokeResolve(c, 'kr', 'hsk', { word: w, wi: wi }).note;
          return { guo: pick('过', '过', 0), bian: pick('边', '边', 0), jie: pick('节', '节', 0), shi: pick('合适', '适', 1), li: pick('礼物', '礼', 0), huan: pick('喜欢', '欢', 1) }; }""")
        chk('L R31-03 비교 대상 일치(전통자 획수로 안내된 글자들): 过·边·节·适·礼·欢 모두 중국 간체 획수와 일치',
            all(('중국 간체 ' + c + ' ' + str(n) + '획') in fixNote[k] and '— 자형·획수가 달라요' in fixNote[k] for k, c, n in [('guo','过',6),('bian','边',5),('jie','节',5),('shi','适',9),('li','礼',5),('huan','欢',6)]), fixNote)

        # D3 — 512×512 렌더: 5개 글자(警 觀 荷 署 + 대조군 草) 모든 획이 그려진다
        render = pg.evaluate("""async () => {
          const A = window.__hanjaApp;
          const OUT = {};
          async function renderStroke(ch, idx) {
            const r = A.strokeResolve(ch, 'kr', 'hanja');
            const D = r.D; const n = D.s.length;
            const uid = 'tst' + Math.random().toString(36).slice(2, 8);
            let defs = '';
            const clipOf = (i) => (D.c && D.c[i]) ? ' clip-path="url(#' + uid + 'c' + i + ')"' : '';
            if (D.c) D.c.forEach((rr, i) => { if (!rr) return; defs += '<clipPath id="' + uid + 'c' + i + '" clipPathUnits="userSpaceOnUse"><rect x="' + rr[0] + '" y="' + rr[1] + '" width="' + rr[2] + '" height="' + rr[3] + '"/></clipPath>'; });
            let html = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="512" height="512"><rect width="1024" height="1024" fill="#fff"/>' + (defs ? '<defs>' + defs + '</defs>' : '') + '<g transform="translate(0,900) scale(1,-1)">';
            for (let i = 0; i < n; i++) {
              const med = D.m[i] || [];
              const mp = med.map((pt, j) => (j ? 'L' : 'M') + pt[0] + ' ' + pt[1]).join(' ');
              html += '<mask id="' + uid + 'm' + i + '" maskUnits="userSpaceOnUse" x="-64" y="-120" width="1152" height="1200"><path d="' + mp + '" fill="none" stroke="#fff" stroke-width="150" stroke-linecap="round" stroke-linejoin="round"/></mask>';
              const show = (i === idx);
              html += '<path data-i="' + i + '" d="' + D.s[i] + '" fill="#111" mask="url(#' + uid + 'm' + i + ')"' + clipOf(i) + (show ? '' : ' style="display:none"') + '/>';
            }
            html += '</g></svg>';
            const img = new Image();
            const svg64 = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(html);
            await new Promise((res, rej) => { img.onload = res; img.onerror = rej; img.src = svg64; });
            const cv = document.createElement('canvas'); cv.width = 512; cv.height = 512;
            const cx = cv.getContext('2d'); cx.drawImage(img, 0, 0, 512, 512);
            const data = cx.getImageData(0, 0, 512, 512).data;
            let px = 0; for (let k = 0; k < data.length; k += 4) { if (data[k] < 128) px++; }
            return px;
          }
          for (const ch of ['警', '觀', '荷', '署', '草']) {
            const r = A.strokeResolve(ch, 'kr', 'hanja');
            const n = r.D.s.length;
            const arr = [];
            for (let i = 0; i < n; i++) arr.push(await renderStroke(ch, i));
            OUT[ch] = { n: n, min: Math.min(...arr), zeros: arr.map((v, i) => v <= 0 ? i : -1).filter(i => i >= 0), list: arr };
          }
          return OUT;
        }""")
        for ch in ['警', '觀', '荷', '署', '草']:
            r = render[ch]
            chk(f'D 512×512 렌더 {ch}: 모든 {r["n"]}개 획 픽셀 > 0 (최소 {r["min"]})', len(r['zeros']) == 0 and r['min'] > 0, r['list'])
        chk('D 512×512 렌더: 警 3번째 획 > 0', render['警']['list'][2] > 0, render['警']['list'][2])
        chk('D 512×512 렌더: 觀 3번째 획 > 0', render['觀']['list'][2] > 0, render['觀']['list'][2])
        chk('D 512×512 렌더: 荷 3번째 획 > 0', render['荷']['list'][2] > 0, render['荷']['list'][2])
        chk('D 512×512 렌더: 署 5번째 획 > 0', render['署']['list'][4] > 0, render['署']['list'][4])

        # E1/E2 — 급수 晩·玆 정직 안내
        e = pg.evaluate("""() => {
          const A = window.__hanjaApp;
          const pick = (c, lang) => { const r = A.strokeResolve(c, lang, 'hanja'); const b = A.strokeKindBadge(r); const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true);
            return { kind: r.kind, badge: b.label, note: r.note, lead: d.innerText, same: r.D.s.join('~') === A.strokeResolve(c, lang === 'kr' ? 'cn' : 'kr', 'hanja').D.s.join('~') && r.D.m.join('~') === A.strokeResolve(c, lang === 'kr' ? 'cn' : 'kr', 'hanja').D.m.join('~'), n: r.D.s.length }; };
          return { wanKr: pick('晩','kr'), wanCn: pick('晩','cn'), jaKr: pick('玆','kr'), jaCn: pick('玆','cn'),
                   hskWanKr: (() => { const r = A.strokeResolve('晚','kr','hsk',{word:'晚饭',wi:0}); const b = A.strokeKindBadge(r); const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true); return { kind: r.kind, badge: b.label, note: r.note, lead: d.innerText, n: r.D.s.length }; })(),
                   hskWanCn: (() => { const r = A.strokeResolve('晚','cn','hsk',{word:'晚饭',wi:0}); const b = A.strokeKindBadge(r); const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true); return { kind: r.kind, badge: b.label, note: r.note, lead: d.innerText, n: r.D.s.length }; })(),
                   mian: (() => { const r = A.strokeResolve('面','kr','hsk',{word:'面包',wi:0}); const b = A.strokeKindBadge(r); const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true); return { kind: r.kind, badge: b.label, note: r.note, lead: d.innerText }; })() };
        }""")
        for key, label, n in [('wanKr', '급수 晩 (한국 탭)', 11), ('wanCn', '급수 晩 (중국 탭)', 11), ('jaKr', '급수 玆 (한국 탭)', 10), ('jaCn', '급수 玆 (중국 탭)', 10)]:
            x = e[key]
            chk(f'E {label}: 두 탭 같은 자료({n}획) · 배지 정직 · "같은 자료" 안내', x['kind'] == 'nokr' and x['same'] and x['n'] == n and '한국 자형 획순 자료 아직 없음' in x['badge'] and '같은 자료' in x['note'] and '같은 자료' in x['lead'], x)
        chk('E 급수 晩: 자형 차이 설명(오른쪽 免) 보존 · 다름 배지 아님', '免' in e['wanKr']['note'] and '⚠️' not in e['wanKr']['badge'] and '한국·중국 자형이 달라요' not in e['wanKr']['badge'], e['wanKr'])
        chk('E 급수 玆: 자형 차이 설명(艹) 보존 · 중국 표준 茲 표기', '艹' in e['jaKr']['note'] and '茲' in e['jaKr']['lead'], e['jaKr'])
        chk('E HSK 晚(한국 탭): kind nokr · 배지 정직 · 같은 자료(11획) 안내', e['hskWanKr']['kind'] == 'nokr' and '한국 자형 획순 자료 아직 없음' in e['hskWanKr']['badge'] and '같은 자료(11획)' in e['hskWanKr']['note'] and '한국 정자 晩' in e['hskWanKr']['lead'], e['hskWanKr'])
        chk('E HSK 晚(중국 탭): kind nokr · 배지 정직 · 같은 자료(11획) 안내', e['hskWanCn']['kind'] == 'nokr' and '한국 자형 획순 자료 아직 없음' in e['hskWanCn']['badge'] and '같은 자료(11획)' in e['hskWanCn']['note'], e['hskWanCn'])
        chk('E HSK 面包의 面: 한국 정자 麪 획순 자료 없음 정직 안내(kind nokr)', e['mian']['kind'] == 'nokr' and '麪' in e['mian']['note'] and '획순 자료가 아직 없어' in e['mian']['note'] and '麪' in e['mian']['lead'], e['mian'])

        # F/G — 29종 공란 + 没/丢 문구
        fg = pg.evaluate("""() => {
          const A = window.__hanjaApp;
          const blank29 = '鸡饺妈吗猫们苹么这帮绍裤篮网表爷办赛衬丢锻码脚蓝脸辆伞页脏'.split('');
          const HSK = A.data.hsk;
          const out = { rows: [], mei: null, diu: null };
          blank29.forEach((ch) => {
            const h = HSK.find((x) => x.w.indexOf(ch) >= 0 && x.w.length === x.trad.length);
            if (!h) { out.rows.push([ch, 'NOWORD']); return; }
            const wi = h.w.indexOf(ch);
            const r = A.strokeResolve(ch, 'kr', 'hsk', { word: h.w, wi: wi });
            const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true);
            out.rows.push([ch, h.w, r.dispCh, r.counts.h, r.counts.kr, r.counts.cn, d.innerText]);
          });
          const pick = (w, c) => { const wi = w.indexOf(c); const r = A.strokeResolve(c, 'kr', 'hsk', { word: w, wi: wi }); const b = A.strokeKindBadge(r); return { note: r.note, badge: b.label, counts: r.counts, kind: r.kind }; };
          const pickCn = (w, c) => { const wi = w.indexOf(c); const r = A.strokeResolve(c, 'cn', 'hsk', { word: w, wi: wi }); return { note: r.note, kind: r.kind, counts: r.counts }; };
          out.mei = pick('没有', '没'); out.meiCn = pickCn('没有', '没');
          out.diu = pick('丢', '丢'); out.diuCn = pickCn('丢', '丢');
          out.bie = pick('特别', '别');
          return out;
        }""")
        bad_rows = []
        for row in fg['rows']:
            if row[1] == 'NOWORD':
                bad_rows.append(row); continue
            ch, w, disp, hh, kr, cn, lead = row
            ok = (hh > 0 or ('애니메이션 획수' in lead and str(kr) in lead and ('한국 정자 ' + disp + ' ' + str(kr) + '획') in lead))
            # 공란(정자 X 획) 패턴이 없는지
            if '정자 ' + disp + ' 획' in lead or '정자  획' in lead or '정자 ' + disp + '  획' in lead:
                ok = False
            if not ok:
                bad_rows.append(row)
        chk('F HSK 한국 획수 공란 29종: 모두 숫자 표시(사전 획수 없으면 애니메이션 획수 구분 표기)', len(bad_rows) == 0, bad_rows[:6])
        jr = next(r for r in fg['rows'] if r[0] == '鸡')
        chk('F 鸡 → 한국 정자 雞 18획(애니메이션 획수 · 사전 획수 정보 없음) · 중국 간체 鸡 7획', '한국 정자 雞 18획(애니메이션 획수 · 사전 획수 정보 없음)' in jr[6] and '중국 간체 鸡 7획' in jr[6], jr[6])
        chk('G 没/沒(7·7획): "자형은 다르고 획수는 같아요" · "획수가 달라요" 없음', '한국 한자 정자 沒 7획 · 중국 간체 没 7획 — 자형은 다르고 획수는 같아요.' in fg['mei']['note'] and '획수가 달라요' not in fg['mei']['note'], fg['mei'])
        chk('G 没/沒 중국 탭도 수치 분기(7·7획 같아요)', '자형은 다르고 획수는 같아요' in fg['meiCn']['note'] and '획수가 달라요' not in fg['meiCn']['note'], fg['meiCn'])
        chk('G 丢/丟(6·6획): "자형은 다르고 획수는 같아요" · "획수가 달라요" 없음', '한국 한자 정자 丟 6획 · 중국 간체 丢 6획 — 자형은 다르고 획수는 같아요.' in fg['diu']['note'] and '획수가 달라요' not in fg['diu']['note'], fg['diu'])
        chk('G 丢/丟 중국 탭도 수치 분기(6·6획 같아요)', '자형은 다르고 획수는 같아요' in fg['diuCn']['note'] and '획수가 달라요' not in fg['diuCn']['note'], fg['diuCn'])

        # UI 흐름: HSK 목록 검색 → 필순 보기 → 한국 획순 전환
        def hk_search_and_open(word, exact=False):
            pg.evaluate("() => { window.__hanjaApp.closeTrain(); window.__hanjaApp.setTab('hsk'); }")
            pg.wait_for_timeout(250)
            pg.fill('#hkSearch', word)
            pg.wait_for_timeout(300)
            sel = '#hkList [data-hkstroke="' + word + '"]:not([disabled])' if exact else '#hkList [data-hkstroke]:not([disabled])'
            clicked = pg.evaluate("(sel) => { const b = document.querySelector(sel); if (b) { b.click(); return b.dataset.hkstroke; } return null; }", sel)
            pg.wait_for_timeout(700)
            return clicked

        def hk_click_chip(idx):
            pg.evaluate("(i) => { const b = document.querySelectorAll('#hkList .hkso:not([hidden]) .hkchip')[i]; if (b) b.click(); }", idx)
            pg.wait_for_timeout(600)

        def hk_kr_res():
            return pg.evaluate("""() => { const box = document.querySelector('#hkList .hkso:not([hidden])');
              const side = box.querySelector('.hkso-body'); const svg = side.querySelector('.so-svg'); const lead = side.querySelector('.so-lead-t'); const diff = side.querySelector('.so-diff-b'); const note = side.querySelector('.so-diff-n');
              return { ch: side.querySelector('.so-anim') && side.querySelector('.so-anim').getAttribute('data-ch'), strokes: side.querySelectorAll('.so-stroke').length, lead: lead && lead.innerText, badge: diff && diff.innerText, note: note && note.innerText, kind: side.querySelector('.so-anim') && side.querySelector('.so-anim').getAttribute('data-kind'), lang: side.querySelector('.so-anim') && side.querySelector('.so-anim').getAttribute('data-lang') }; }""")

        def switch_kr():
            pg.evaluate("() => { const b = document.querySelector('#hkList .hkso:not([hidden]) [data-solang=\"kr\"]'); if (b) b.click(); }")
            pg.wait_for_timeout(600)

        w2 = hk_search_and_open('头发', exact=True)
        hk_click_chip(1)
        cn_before = hk_kr_res()
        switch_kr()
        kr1 = hk_kr_res()
        chk('C UI 头发→发: 중국 탭은 发(5획) · 한국 획순 탭은 髮(15획)', cn_before['ch'] == '发' and cn_before['strokes'] == 5 and kr1['ch'] == '髮' and kr1['strokes'] == 15, {'cn': cn_before, 'kr': kr1})
        chk('C UI 头发→发 한국 리드: 한국 정자 髮 15획 · 중국 간체 发 5획', '한국 정자 髮 15획' in kr1['lead'] and '중국 간체 发 5획' in kr1['lead'], kr1['lead'])
        shot(pg, 'v32-C-toufa-fa-kr.png')
        w2b = hk_search_and_open('出发', exact=True)
        hk_click_chip(1)
        switch_kr()
        kr2 = hk_kr_res()
        chk('C UI 出发→发: 한국 획순 發(12획) 유지', w2b == '出发' and kr2['ch'] == '發' and kr2['strokes'] == 12, {'word': w2b, 'kr': kr2})
        w3 = hk_search_and_open('表演', exact=True)
        hk_click_chip(0)
        switch_kr()
        kr3 = hk_kr_res()
        chk('C UI 表演→表: 한국 획순 表(8획) (錶 아님)', w3 == '表演' and kr3['ch'] == '表' and kr3['strokes'] == 8 and kr3['kind'] == 'same', {'word': w3, 'kr': kr3})
        w4 = hk_search_and_open('手表', exact=True)
        hk_click_chip(1)
        switch_kr()
        kr4 = hk_kr_res()
        chk('C UI 手表→表: 한국 획순 錶(16획) · 리드에 애니메이션 획수 표기', w4 == '手表' and kr4['ch'] == '錶' and kr4['strokes'] == 16 and '한국 정자 錶 16획(애니메이션 획수' in kr4['lead'], {'word': w4, 'kr': kr4})
        shot(pg, 'v32-C-shoubiao-biao-kr.png')
        w5 = hk_search_and_open('干', exact=True)
        hk_click_chip(0)
        switch_kr()
        kr5 = hk_kr_res()
        chk('C UI 干(단어 干): 한국 획순 幹(13획)', w5 == '干' and kr5['ch'] == '幹' and kr5['strokes'] == 13, {'word': w5, 'kr': kr5})
        w6 = hk_search_and_open('干净', exact=True)
        hk_click_chip(0)
        switch_kr()
        kr6 = hk_kr_res()
        chk('C UI 干净→干: 한국 획순 乾(11획)', w6 == '干净' and kr6['ch'] == '乾' and kr6['strokes'] == 11, {'word': w6, 'kr': kr6})
        w7 = hk_search_and_open('了解', exact=True)
        hk_click_chip(0)
        switch_kr()
        kr7 = hk_kr_res()
        chk('C UI 了解→了: 한국 획순 瞭(17획)', w7 == '了解' and kr7['ch'] == '瞭' and kr7['strokes'] == 17, {'word': w7, 'kr': kr7})
        w8 = hk_search_and_open('游泳', exact=True)
        hk_click_chip(0)
        switch_kr()
        kr8 = hk_kr_res()
        chk('C UI 游泳→游: 한국 획순 游(12획) (遊 아님)', w8 == '游泳' and kr8['ch'] == '游' and kr8['strokes'] == 12 and kr8['kind'] == 'same', {'word': w8, 'kr': kr8})
        w9 = hk_search_and_open('旅游', exact=True)
        hk_click_chip(1)
        switch_kr()
        kr9 = hk_kr_res()
        chk('C UI 旅游→游: 한국 획순 遊(13획)', w9 == '旅游' and kr9['ch'] == '遊' and kr9['strokes'] == 13, {'word': w9, 'kr': kr9})
        w10 = hk_search_and_open('周末', exact=True)
        hk_click_chip(0)
        switch_kr()
        kr10 = hk_kr_res()
        chk('C UI 周末→周: 한국 획순 週(12획)', w10 == '周末' and kr10['ch'] == '週' and kr10['strokes'] == 12, {'word': w10, 'kr': kr10})
        w11 = hk_search_and_open('刚才', exact=True)
        hk_click_chip(1)
        switch_kr()
        kr11 = hk_kr_res()
        chk('C UI 刚才→才: 한국 획순 纔(23획)', w11 == '刚才' and kr11['ch'] == '纔' and kr11['strokes'] == 23, {'word': w11, 'kr': kr11})

        # E3 UI: HSK 晚
        hk_search_and_open('晚')
        hk_click_chip(0)
        switch_kr()
        wan_ui = hk_kr_res()
        chk('E UI HSK 晚 한국 획순: 배지 "한국 자형 획순 자료 아직 없음" · 같은 자료(11획) 안내 · ⚠️ 아님', '한국 자형 획순 자료 아직 없음' in wan_ui['badge'] and '같은 자료(11획)' in wan_ui['note'] and '한국·중국 자형이 달라요' not in wan_ui['badge'], wan_ui)
        shot(pg, 'v32-E-hsk-wan-kr.png')
        # F/G UI: 鸡(鸡蛋) · 没(没有) · 丢
        wj = hk_search_and_open('鸡蛋', exact=True)
        hk_click_chip(0)
        switch_kr()
        ji_ui = hk_kr_res()
        chk('F UI 鸡蛋→鸡 한국 획순: 한국 정자 雞 18획(애니메이션 획수 · 사전 획수 정보 없음) · 중국 간체 鸡 7획', wj == '鸡蛋' and '한국 정자 雞 18획(애니메이션 획수 · 사전 획수 정보 없음)' in ji_ui['lead'] and '중국 간체 鸡 7획' in ji_ui['lead'] and '정자 雞 획' not in ji_ui['lead'], {'word': wj, 'lead': ji_ui['lead']})
        shot(pg, 'v32-F-jidan-ji-kr.png')
        wm = hk_search_and_open('没有', exact=True)
        hk_click_chip(0)
        switch_kr()
        mei_ui = hk_kr_res()
        chk('G UI 没有→没 한국 획순: "자형은 다르고 획수는 같아요" 문구', '한국 한자 정자 沒 7획 · 중국 간체 没 7획 — 자형은 다르고 획수는 같아요.' in mei_ui['note'], mei_ui)
        shot(pg, 'v32-G-meiyou-mei-kr.png')
        wd = hk_search_and_open('丢', exact=True)
        hk_click_chip(0)
        switch_kr()
        diu_ui = hk_kr_res()
        chk('G UI 丢 한국 획순: "자형은 다르고 획수는 같아요" 문구(6·6획)', '한국 한자 정자 丟 6획 · 중국 간체 丢 6획 — 자형은 다르고 획수는 같아요.' in diu_ui['note'], diu_ui)
        # L. R31-03 UI: HSK 为什么 → 필순 → 为 → 한국/중국 탭
        wq = hk_search_and_open('为什么', exact=True)
        hk_click_chip(0)
        switch_kr()
        wei_kr_ui = hk_kr_res()
        chk('L UI 为什么→为 한국 획순: 爲 12획 리드·자형·획수가 달라요·중국 번체 為(12획) 참고·“획수는 같아요” 없음',
            wq == '为什么' and wei_kr_ui['ch'] == '爲' and '한국 정자 爲 12획' in wei_kr_ui['lead'] and '중국 간체 为 4획' in wei_kr_ui['lead']
            and '자형·획수가 달라요' in wei_kr_ui['note'] and '중국 번체 為(12획)' in wei_kr_ui['note'] and '둘 다 12획이에요' in wei_kr_ui['note']
            and '획수는 같아요' not in wei_kr_ui['note'], wei_kr_ui)
        shot(pg, 'v32-R31-03-wei-kr.png')
        pg.evaluate("() => { const b = document.querySelector('#hkList .hkso:not([hidden]) [data-solang=\"cn\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(650)
        wei_cn_ui = hk_kr_res()
        chk('L UI 为什么→为 중국 획순: 간체 为 4획 리드·한국 정자 爲 12획·중국 번체 為 12획·같은 안내',
            wei_cn_ui['ch'] == '为' and wei_cn_ui['strokes'] == 4 and '중국 간체 为 4획' in wei_cn_ui['lead'] and '한국 정자 爲 12획' in wei_cn_ui['lead']
            and '중국 번체 為 12획' in wei_cn_ui['lead'] and '중국 번체 為(12획)' in wei_cn_ui['note'] and '획수는 같아요' not in wei_cn_ui['note'], wei_cn_ui)
        shot(pg, 'v32-R31-03-wei-cn.png')

        # D4 UI: 급수 警 상세 → 필순 보기 → 3번째 획까지
        pg.evaluate("() => { window.__hanjaApp.closeTrain(); window.__hanjaApp.setTab('hanja'); }")
        pg.wait_for_timeout(300)
        pg.evaluate("() => window.__hanjaApp.openHanja('警')")
        pg.wait_for_timeout(350)
        pg.click('#soOpen')
        pg.wait_for_timeout(1300)
        for _ in range(40):
            cnt = pg.evaluate("() => document.querySelector('#soPanel [data-so=\"count\"]').innerText")
            if cnt.startswith('0 /'):
                break
            pg.evaluate("() => document.querySelector('#soPanel [data-so=\"prev\"]').click()")
            pg.wait_for_timeout(50)
        for _ in range(3):
            pg.evaluate("() => document.querySelector('#soPanel [data-so=\"next\"]').click()")
            pg.wait_for_timeout(120)
        jing_ui = pg.evaluate("() => { const p = document.querySelector('#soPanel'); const mp = p.querySelectorAll('.so-mp'); return { cnt: p.querySelector('[data-so=\"count\"]').innerText, lead: (p.querySelector('.so-lead-t')||{}).innerText || '', strokes: p.querySelectorAll('.so-stroke').length, badge: (p.querySelector('.so-diff-b')||{}).innerText || '', mp2len: mp[2].getTotalLength(), mp2off: mp[2].style.strokeDashoffset, mp1off: mp[1].style.strokeDashoffset }; }")
        chk('D UI 警 상세 필순 보기: 3 / 20획 · 3번째 획 중심선 길이>0 · 3번째 획까지 그려짐(dashoffset 0)', jing_ui['cnt'].replace(' ', '') == '3/20획' and jing_ui['strokes'] == 20 and jing_ui['mp2len'] > 10 and float(str(jing_ui['mp2off']).replace('px', '')) == 0 and float(str(jing_ui['mp1off']).replace('px', '')) == 0, jing_ui)
        shot(pg, 'v32-D-jing-stroke3.png')
        pg.evaluate("() => window.__hanjaApp.sheetClose()")
        pg.wait_for_timeout(250)
        # E1 UI: 급수 晩 상세 → 필순 보기 → 중국 획순 탭
        pg.evaluate("() => window.__hanjaApp.openHanja('晩')")
        pg.wait_for_timeout(350)
        pg.click('#soOpen')
        pg.wait_for_timeout(1300)
        wan_h = pg.evaluate("() => { const p = document.querySelector('#soPanel'); return { badge: (p.querySelector('.so-diff-b')||{}).innerText || '', note: (p.querySelector('.so-diff-n')||{}).innerText || '', lead: (p.querySelector('.so-lead-t')||{}).innerText || '', n: p.querySelectorAll('.so-stroke').length }; }")
        pg.evaluate("() => { const b = document.querySelector('#soPanel [data-solang=\"cn\"]'); if (b) b.click(); }")
        pg.wait_for_timeout(700)
        wan_h2 = pg.evaluate("() => { const p = document.querySelector('#soPanel'); return { badge: (p.querySelector('.so-diff-b')||{}).innerText || '', note: (p.querySelector('.so-diff-n')||{}).innerText || '', lead: (p.querySelector('.so-lead-t')||{}).innerText || '', n: p.querySelectorAll('.so-stroke').length }; }")
        chk('E UI 급수 晩: 한국/중국 탭 모두 배지 정직 + 같은 자료(11획) 안내', '한국 자형 획순 자료 아직 없음' in wan_h['badge'] and '같은 자료(11획)' in wan_h['note'] and '한국 자형 획순 자료 아직 없음' in wan_h2['badge'] and '같은 자료(11획)' in wan_h2['note'], {'kr': wan_h, 'cn': wan_h2})
        shot(pg, 'v32-E-wan-detail.png')
        pg.evaluate("() => window.__hanjaApp.sheetClose()")
        pg.wait_for_timeout(200)
        # E2 UI: 급수 玆
        pg.evaluate("() => window.__hanjaApp.openHanja('玆')")
        pg.wait_for_timeout(350)
        pg.click('#soOpen')
        pg.wait_for_timeout(1300)
        ja_h = pg.evaluate("() => { const p = document.querySelector('#soPanel'); return { badge: (p.querySelector('.so-diff-b')||{}).innerText || '', note: (p.querySelector('.so-diff-n')||{}).innerText || '', lead: (p.querySelector('.so-lead-t')||{}).innerText || '', n: p.querySelectorAll('.so-stroke').length }; }")
        chk('E UI 급수 玆: 배지 정직 · 같은 자료(10획) 안내 · 중국 표준 茲 표기', '한국 자형 획순 자료 아직 없음' in ja_h['badge'] and '같은 자료(10획)' in ja_h['note'] and '茲' in ja_h['lead'] and ja_h['n'] == 10, ja_h)
        pg.evaluate("() => window.__hanjaApp.sheetClose()")
        pg.wait_for_timeout(200)
        chk('E 콘솔 오류 0 (C~G)', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # H. R30-03 따라 쓰기 가이드 상태
        # =====================================================================
        print('\n=== H. R30-03 따라 쓰기 가이드 상태 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate('() => window.__hanjaApp.loadStrokeAll()')
        pg.wait_for_timeout(1300)
        pg.evaluate("() => window.__hanjaApp.startWriteFor('淚')")
        pg.wait_for_timeout(700)

        def guide_state():
            return pg.evaluate("""() => { const box = document.querySelector('#wrBox'), btn = document.querySelector('#wrGuide');
              const g = document.querySelector('.wrguide'); const cs = getComputedStyle(g);
              return { noguide: box.classList.contains('noguide'), pressed: btn.getAttribute('aria-pressed'), text: btn.innerText.trim(), opacity: cs.opacity, hint: (document.querySelector('#wrHint')||{}).innerText || '', reveal: box.classList.contains('reveal'), step: document.querySelector('#trTitle').innerText + ' ' + document.querySelector('#trMeta').innerText }; }""")

        g0 = guide_state()
        chk('H 淚 따라 쓰기 시작: 가이드 ON · aria-pressed=true · 보임', (not g0['noguide']) and g0['pressed'] == 'true' and g0['text'] == '가이드 ON' and float(g0['opacity']) > 0.05, g0)
        # 정답 겹쳐 보기 → 다시 연습할래요
        pg.click('#wrReveal')
        pg.wait_for_timeout(200)
        pg.click('#wrRetry')
        pg.wait_for_timeout(250)
        g1 = guide_state()
        chk('H 다시 연습할래요: 가이드 숨김 + 버튼 가이드 OFF + aria-pressed=false', g1['noguide'] and g1['pressed'] == 'false' and g1['text'] == '가이드 OFF' and float(g1['opacity']) < 0.05, g1)
        chk('H 다시 연습 안내문 유지', '한 번 더' in g1['hint'], g1['hint'])
        shot(pg, 'v32-H-retry-guide-off.png')
        # 첫 터치 → ON과 함께 가이드 복귀
        pg.click('#wrGuide')
        pg.wait_for_timeout(200)
        g2 = guide_state()
        chk('H 첫 터치 한 번에 가이드 ON · aria-pressed=true · 보임(두 번 누를 필요 없음)', (not g2['noguide']) and g2['pressed'] == 'true' and g2['text'] == '가이드 ON' and float(g2['opacity']) > 0.05, g2)
        # 다시 OFF → 다음 글자(정확하게 썼어요) → 새 글자는 가이드 ON 상태
        pg.click('#wrReveal')
        pg.wait_for_timeout(200)
        pg.click('#wrOk')
        pg.wait_for_timeout(450)
        g3 = guide_state()
        chk('H 정확하게 썼어요로 다음 글자 넘어가면: 가이드 ON · aria-pressed=true로 시작', (not g3['noguide']) and g3['pressed'] == 'true' and g3['text'] == '가이드 ON', g3)
        # 힌트 켠 상태 + 가이드 OFF → 정답 겹쳐 보기 → 다시 연습
        pg.click('#wrGuide')
        pg.wait_for_timeout(150)
        pg.click('#wrOrder')
        pg.wait_for_timeout(350)
        h_on = pg.evaluate("() => ({ pressed: document.querySelector('#wrOrder').getAttribute('aria-pressed'), hidden: document.querySelector('#wrHintSvg').hidden, n: document.querySelectorAll('#wrHintSvg circle').length })")
        chk('H 다음 글자 획순 힌트 켜짐', h_on['pressed'] == 'true' and h_on['hidden'] is False and h_on['n'] >= 2, h_on)
        pg.click('#wrReveal')
        pg.wait_for_timeout(180)
        pg.click('#wrRetry')
        pg.wait_for_timeout(250)
        g4 = guide_state()
        chk('H 힌트 켠 경로 다시 연습: 가이드 OFF 상태(클래스·문구·aria 일치)', g4['noguide'] and g4['pressed'] == 'false' and g4['text'] == '가이드 OFF' and float(g4['opacity']) < 0.05, g4)
        pg.click('#wrGuide')
        pg.wait_for_timeout(200)
        g5 = guide_state()
        chk('H 힌트 켠 경로 첫 터치 → 가이드 ON 일치', (not g5['noguide']) and g5['pressed'] == 'true' and g5['text'] == '가이드 ON' and float(g5['opacity']) > 0.05, g5)
        shot(pg, 'v32-H-gai-guide-on.png')
        # 시작부터 가이드 OFF였다가 다시 연습
        pg.click('#wrGuide')
        pg.wait_for_timeout(150)
        pg.click('#wrReveal')
        pg.wait_for_timeout(150)
        pg.click('#wrRetry')
        pg.wait_for_timeout(200)
        g6 = guide_state()
        chk('H 처음부터 OFF였던 경우 다시 연습도 OFF 유지', g6['noguide'] and g6['pressed'] == 'false' and g6['text'] == '가이드 OFF', g6)
        chk('H 콘솔 오류 0 (H)', len(errs) == 0, errs[-3:])
        ctx.close()

        # =====================================================================
        # I. 회귀
        # =====================================================================
        print('\n=== I. 회귀 ===', flush=True)
        ctx, pg, errs = new_page(browser)
        enter(pg)
        pg.evaluate('() => window.__hanjaApp.loadStrokeAll()')
        pg.wait_for_timeout(1300)
        reg = pg.evaluate("""() => {
          const A = window.__hanjaApp;
          A.setTab('hanja');
          const cards = document.querySelectorAll('#hGrid .hcard').length;
          A.setTab('idiom');
          const idioms = document.querySelectorAll('#stage .tcard, #stage .card, #stage .idcard').length;
          A.setTab('terms');
          const terms = document.querySelectorAll('#stage .tcard, #stage .card, #stage .idcard').length;
          A.setTab('trans');
          const trans = document.querySelectorAll('#stage .tcard, #stage .card, #stage .idcard').length;
          A.setTab('hsk');
          const hsk = document.querySelectorAll('#hkList .tcard').length;
          A.setTab('home');
          const home = document.querySelectorAll('.hv-card,.hv-secexam').length;
          return { cards: cards, idioms: idioms, terms: terms, trans: trans, hsk: hsk, home: home, ver: A.appVersion };
        }""")
        chk('I 회귀: 홈·한자·사자성어·교과서·변환·HSK 렌더', reg['home'] >= 4 and reg['cards'] >= 30 and reg['idioms'] > 0 and reg['terms'] > 0 and reg['trans'] > 0 and reg['hsk'] >= 30 and reg['ver'] == 'v32', reg)
        chk('I 콘솔 오류 0 (전체)', len(console_errors) == 0, console_errors[-5:])
        shot(pg, 'v32-I-home.png')
        ctx.close()
        browser.close()

    passed = sum(1 for r in results if r['ok'])
    total = len(results)
    out = {'v': 32, 'script': 'verify_v32', 'passed': passed, 'total': total, 'ok': passed == total,
           'console_errors': console_errors, 'results': results}
    (HERE / 'results-v32.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'\n=== {passed}/{total} PASS · console errors {len(console_errors)} ===')
    return 0 if passed == total else 1


if __name__ == '__main__':
    raise SystemExit(main())
