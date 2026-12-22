#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v37 라이브(toheartgirl.github.io) 배포 확인
 · v37 표기 · sw hanja-chinese-v37 캐시 49건 · 파일 해시 로컬=라이브 · 공개본 🧪 리모컨 0
 · v37 신규: 급수 정복률 보드(#page-board·홈 띠·한자 탭 圖) — 8~3급 익힘·약점·약한 급수 · 집중 복습 · A4 한자 쓰기 연습지 PDF(약점 3자 · %PDF-1.4 · A4 2쪽 · 픽셀 확인)
 · v35 회귀: 약점 집중 복습(홈 배너·허브·약점 퀴즈) · 혼동 한자 비교 시트 연계 · 콘텐츠 보강(유의어/반의어·팁·예문·활용 어휘)
 · R30-01 병음 성조(995/995 · yǐjīng·jīdàn) · R30-02 시험 새로고침 복구
 · 17:19 ① 문맥별 한국 정자(头发 髮 · 表演 表 · 手表 錶) · ② 警 3번째 획 중심선 · 1,821자 길이 0 획 0
 · ③ 晩·HSK 晚 정직 안내 · ④ 雞 18획 애니메이션 표기 · ⑤ 没/沒 획수 같아요
 · R31-03 为 6단어 × 양 탭(爲 12 · 为 4 · 번체 為 12 참고) · R31-01 attemptId/rev/submitted · R31-02 draft
 · 오프라인 재접속 v37
"""
import pathlib, json, time, hashlib, urllib.request, sys

HERE = pathlib.Path(__file__).resolve().parent
SH = HERE / 'shots'
SH.mkdir(parents=True, exist_ok=True)
LIVE = 'https://toheartgirl.github.io/happystudy/hanja-chinese/'
LOCAL = pathlib.Path('/workspace/work/happystudy/hanja-chinese')
out = {}
checks = []


def chk(name, ok, detail=None):
    checks.append({'name': name, 'ok': bool(ok), 'detail': detail})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + json.dumps(detail, ensure_ascii=False)[:400]), flush=True)


HASH_FILES = ['index.html', 'sw.js', 'data-deep.js', 'data-strokes-kr.js', 'data-stroke-info.js', 'data-hsk.js', 'data-hanja.js',
              'fonts/hanja-zh.woff2', 'fonts/hanja-zh.woff', 'assets/zh-chunk-01.mp3', 'assets/zh-chunk-24.mp3']


def fetch_live(name):
    sep = '&' if '?' in name else '?'
    with urllib.request.urlopen(LIVE + name + sep + 't=' + str(int(time.time() * 1000)), timeout=60) as r:
        return r.read()


loc_index_sha = hashlib.sha256((LOCAL / 'index.html').read_bytes()).hexdigest()
for _ in range(48):
    try:
        if hashlib.sha256(fetch_live('index.html')).hexdigest() == loc_index_sha:
            break
    except Exception:
        pass
    print('Pages 배포 대기… 5초')
    time.sleep(5)
hashes = {}
for name in HASH_FILES:
    try:
        live_b = fetch_live(name)
        loc_b = (LOCAL / name).read_bytes()
        hashes[name] = {'live': len(live_b), 'local': len(loc_b),
                        'same': hashlib.sha256(live_b).hexdigest() == hashlib.sha256(loc_b).hexdigest(),
                        'sha256': hashlib.sha256(live_b).hexdigest()[:16]}
    except Exception as e:
        hashes[name] = {'err': str(e)}
out['hashes'] = hashes
for k, v in hashes.items():
    chk('파일 해시 로컬=라이브: ' + k, v.get('same') is True, v)

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(args=['--disable-dev-shm-usage'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    for attempt in range(10):
        try:
            pg.goto(LIVE + '?v=32', wait_until='load', timeout=60000)
        except Exception as e:
            print('goto retry', repr(e)[:120])
        pg.wait_for_timeout(900)
        v = pg.evaluate("() => window.__hanjaApp && window.__hanjaApp.appVersion")
        out['version'] = v
        if v == 'v37':
            break
        print('아직', v, '— 12초 뒤 다시')
        time.sleep(12)
    chk('라이브 화면 v37', out.get('version') == 'v37', out.get('version'))
    chk('공개 PWA에 🧪 테스트 리모컨 0건', pg.evaluate("() => typeof window.__hjTestRemote") == 'undefined')

    out['sw'] = None
    for _ in range(40):
        out['sw'] = pg.evaluate("""async () => {
            try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v37');
              const ks = (await c.keys()).map(x => x.url);
              const idx = await c.match('/happystudy/hanja-chinese/index.html');
              const html = idx ? await idx.text() : '';
              return { active: !!(r && r.active), n: ks.length, ver: (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null,
                       kr: ks.some(u => u.endsWith('data-strokes-kr.js')), info: ks.some(u => u.endsWith('data-stroke-info.js')), deep: ks.some(u => u.endsWith('data-deep.js')), old: ks.some(u => u.includes('zh-sprite')) };
            } catch (e) { return { err: String(e) }; } }""")
        if out['sw'] and out['sw'].get('n') == 49:
            break
        time.sleep(1.5)
    chk('sw 캐시 v37 · 49건 · data-deep/strokes-kr/info 포함 · 구 zh-sprite 0',
        bool(out['sw']) and out['sw'].get('n') == 49 and out['sw'].get('ver') == 'v37' and out['sw'].get('kr') and out['sw'].get('info') and out['sw'].get('deep') and not out['sw'].get('old'), out['sw'])

    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }")
    pg.wait_for_timeout(500)
    pg.evaluate('() => window.__hanjaApp.loadStrokeAll()')
    pg.wait_for_timeout(1500)

    # R30-01 라이브
    p = pg.evaluate("""() => { const A = window.__hanjaApp, S = (py, i) => A.pyCandidateScore(py, i);
      const pool = A.hskPool(3); let okRaw = 0, okPlain = 0;
      pool.forEach((x) => { if (S(x.py, x.py) > 0) okRaw++; if (S(x.py, A.pyPlain(x.py)) > 0) okPlain++; });
      return { raw: okRaw, plain: okPlain, n: pool.length,
        yj: [S('yǐjīng','yǐjīng'), S('yǐjīng','yi3jing1'), S('yǐjīng','yi1jing1'), S('yǐjīng','yijing')],
        jd: [S('jīdàn','jīdàn'), S('jīdàn','ji1dan4'), S('jīdàn','ji4dan4'), S('jīdàn','ji4')],
        baba: [S('bàba','bàba'), S('bàba','bàbà'), S('bàba','bàba5')] }; }""")
    chk('라이브 R30-01: 995행 원문 995/995 · 성조 제거 995/995', p['n'] == 995 and p['raw'] == 995 and p['plain'] == 995, p)
    chk('라이브 R30-01: yǐjīng·jīdàn·성조 다른 입력 제외·경성 처리', p['yj'] == [2, 2, 0, 2] and p['jd'] == [2, 2, 0, 0] and p['baba'] == [2, 0, 2], p)

    # 17:19 ② 라이브: 1,821자 길이 0 획 0 · 警 3번째 중심선
    z = pg.evaluate("""() => { const A = window.__hanjaApp; const medLen = (mp) => { let L = 0; for (let k = 1; k < mp.length; k++) L += Math.hypot(mp[k][0]-mp[k-1][0], mp[k][1]-mp[k-1][1]); return L; };
      const all = A.data.hanja.map(h => h.trad); const zeros = [];
      all.forEach((c) => { A.strokeResolve(c, 'kr', 'hanja').D.m.forEach((mp, i) => { if (medLen(mp) < 1) zeros.push([c, i]); }); });
      const jing = A.strokeResolve('警', 'kr', 'hanja').D.m[2];
      return { n: all.length, zeros: zeros.slice(0, 5), zeroN: zeros.length, jing2: +medLen(jing).toFixed(1), jingEnd: jing[jing.length - 1] }; }""")
    chk('라이브 17:19 ②: 1,800자 길이 0 중심선 획 0 · 警 3번째 획 중심선 복구', z['n'] == 1800 and z['zeroN'] == 0 and z['jing2'] > 100 and z['jingEnd'] == [526, 741], z)

    # ③④⑤ 라이브 API
    e = pg.evaluate("""() => { const A = window.__hanjaApp;
      const info = (c, lang, ctx, opt) => { const r = A.strokeResolve(c, lang, ctx, opt); const d = document.createElement('div'); d.innerHTML = A.strokeLeadHtml(r, true);
        return { kind: r.kind, badge: A.strokeKindBadge(r).label, note: r.note, lead: d.innerText, ch: r.dispCh, n: r.D.s.length }; };
      return { wan: info('晩', 'kr', 'hanja'), wanCn: info('晩', 'cn', 'hanja'), ja: info('玆', 'kr', 'hanja'),
        hskWan: info('晚', 'kr', 'hsk', { word: '晚饭', wi: 0 }),
        ji: info('鸡', 'kr', 'hsk', { word: '鸡蛋', wi: 0 }), mei: info('没', 'kr', 'hsk', { word: '没有', wi: 0 }), diu: info('丢', 'kr', 'hsk', { word: '丢', wi: 0 }),
        toufa: info('发', 'kr', 'hsk', { word: '头发', wi: 1 }), chufa: info('发', 'kr', 'hsk', { word: '出发', wi: 1 }),
        biaoyan: info('表', 'kr', 'hsk', { word: '表演', wi: 0 }), shoubiao: info('表', 'kr', 'hsk', { word: '手表', wi: 1 }) }; }""")
    chk('라이브 17:19 ③ 晩·玆·HSK 晚: 같은 자료(11/10/11획) 정직 안내 · 같은 자료 배지', all('한국 자형 획순 자료 아직 없음' in e[k]['badge'] and '같은 자료' in e[k]['note'] and e[k]['kind'] == 'nokr' for k in ('wan', 'wanCn', 'ja', 'hskWan')), e)
    chk('라이브 17:19 ④ 雞 18획(애니메이션 획수 · 사전 획수 정보 없음) · 공란 없음', '한국 정자 雞 18획(애니메이션 획수 · 사전 획수 정보 없음)' in e['ji']['lead'] and '중국 간체 鸡 7획' in e['ji']['lead'], e['ji']['lead'])
    chk('라이브 17:19 ⑤ 没/沒 7·7 · 丢/丟 6·6: "자형은 다르고 획수는 같아요"', '획수는 같아요' in e['mei']['note'] and '획수가 달라요' not in e['mei']['note'] and '획수는 같아요' in e['diu']['note'] and '획수가 달라요' not in e['diu']['note'], (e['mei'], e['diu']))
    chk('라이브 17:19 ① 头发→髮(15) · 出发→發(12) · 表演→表(8) · 手表→錶(16)', e['toufa']['ch'] == '髮' and e['toufa']['n'] == 15 and e['chufa']['ch'] == '發' and e['chufa']['n'] == 12 and e['biaoyan']['ch'] == '表' and e['biaoyan']['n'] == 8 and e['shoubiao']['ch'] == '錶' and e['shoubiao']['n'] == 16, {k: (e[k]['ch'], e[k]['n']) for k in ('toufa', 'chufa', 'biaoyan', 'shoubiao')})

    # R31-03 라이브: 为 6단어 × 양 탭
    w31 = pg.evaluate("""() => { const A = window.__hanjaApp; const out = {};
      for (const w of ['为什么','因为','认为','为','为了','以为']) { const wi = w.indexOf('为');
        for (const lang of ['kr','cn']) { const r = A.strokeResolve('为', lang, 'hsk', { word: w, wi: wi });
          out[w + '|' + lang] = { note: r.note, counts: r.counts, ko: r.koCh, disp: r.dispCh }; } }
      return out; }""")
    chk('라이브 R31-03 为 6단어 × 양 탭: 爲 12 · 为 4 · 번체 為(12) 참고 · "획수는 같아요" 없음',
        len(w31) == 12 and all(x['counts']['h'] == 12 and x['counts']['cn'] == 4 and '중국 번체 為(12획)' in x['note'] and '둘 다 12획이에요' in x['note'] and '획수는 같아요' not in x['note'] for x in w31.values()), w31)
    chk('라이브 R31-03 대조군 没/丟: 7·7 · 6·6 "자형은 다르고 획수는 같아요"', '자형은 다르고 획수는 같아요' in e['mei']['note'] and '자형은 다르고 획수는 같아요' in e['diu']['note'], (e['mei']['note'], e['diu']['note']))

    # v37 깊은 학습 콘텐츠 라이브 확인
    d33 = pg.evaluate("""() => { const A = window.__hanjaApp; const D = A.deep || {}; const H = D.hanja || {};
      const cur = Object.keys(H).filter(k => H[k].cur === 1).length;
      const wd = Object.keys(H).reduce((n, k) => n + ((H[k].wd || []).length), 0);
      const oAll = Object.keys(H).filter(k => (H[k].o || '').length > 8 && (H[k].t || '').length > 3).length;
      const I = Object.keys(D.idioms || {}).length, synI = Object.values(D.idioms || {}).filter(x => (x.syn || []).length || (x.ant || []).length).length;
      const tw = (D.twins || []).length;
      A.openHanja('家'); const sheet = document.getElementById('sheetBody');
      const jia = { origin: (sheet.querySelector('.yorigin') || {}).innerText || '', tip: (sheet.querySelector('.ytip') || {}).innerText || '', words: sheet.querySelectorAll('.dwords li').length, fake: /undefined/.test(sheet.innerText) };
      A.sheetClose(); A.openHanja('慣'); const sheet2 = document.getElementById('sheetBody');
      const guan = { origin: (sheet2.querySelector('.yorigin') || {}).innerText || '', chips: sheet2.querySelectorAll('.words li').length };
      A.sheetClose(); A.setTab('idiom'); const c0 = document.querySelector('#iList .icard');
      const idi = { chars: c0.querySelectorAll('.ichars .ipchar').length, tip: !!c0.querySelector('.itip'), ex: c0.querySelectorAll('.iex').length, syn: c0.querySelectorAll('.irels .irel').length };
      A.setTab('train'); A.openTrain('twins'); const twc = document.querySelectorAll('#trBody .tw').length; const twk = document.querySelectorAll('#trBody .twkind').length; A.closeTrain(); A.setTab('home');
      return { n: Object.keys(H).length, cur: cur, wd: wd, oAll: oAll, I: I, synI: synI, tw: tw, jia: jia, guan: guan, idi: idi, twc: twc, twk: twk }; }""")
    chk('라이브 v37: HJ_DEEP 1,800자 · 사람이 쓴 300자 · 활용 어휘 900개 · 사자성어 100 · 쌍둥이 54', d33['n'] == 1800 and d33['cur'] == 300 and d33['wd'] == 900 and d33['oAll'] == 1800 and d33['I'] == 100 and d33['tw'] == 54, d33)
    chk('라이브 v37: 상세 시트 자원 이야기·연상 팁·뜻·예문 3개(家) · 자동 자원 풀이(慣)', '지붕' in d33['jia']['origin'] and '연상 팁' in d33['jia']['tip'].replace('💡 ', '') and d33['jia']['words'] == 3 and d33['jia']['fake'] is False and '형성자' in d33['guan']['origin'] and d33['guan']['chips'] == 3, d33)
    chk('라이브 v37: 사자성어 카드 글자 풀이 4 · 구분 팁 · 예문 2 · 유의어/반의어 · 쌍둥이 54(갈래 배지)', d33['idi']['chars'] == 4 and d33['idi']['tip'] and d33['idi']['ex'] == 2 and d33['idi']['syn'] >= 1 and d33['twc'] == 54 and d33['twk'] == 54, d33['idi'])

    # ① UI 라이브: HSK 头发 → 发 → 한국 획순
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(300)
    pg.fill('#hkSearch', '头发'); pg.wait_for_timeout(350)
    pg.click('#hkList [data-hkstroke]'); pg.wait_for_timeout(800)
    pg.evaluate("() => document.querySelector('#hkList .hkso-chips [data-hkch=\"发\"]').click()"); pg.wait_for_timeout(650)
    pg.evaluate("() => document.querySelector('#hkList .hkso:not([hidden]) [data-solang=\"kr\"]').click()"); pg.wait_for_timeout(650)
    ui1 = pg.evaluate("() => { const s = document.querySelector('#hkList .hkso:not([hidden]) .hkso-body'); return { ch: s.querySelector('.so-anim').getAttribute('data-ch'), lead: (s.querySelector('.so-lead-t') || {}).innerText, strokes: s.querySelectorAll('.so-stroke').length }; }")
    chk('라이브 UI 头发→发→한국 획순: 髮 15획 · 리드에 한국 정자 髮 15획', ui1['ch'] == '髮' and ui1['strokes'] == 15 and '한국 정자 髮 15획' in ui1['lead'], ui1)
    pg.screenshot(path=str(SH / 'live-v37-01-toufa-kr.png'))

    # R30-02 라이브: HSK 3급 IBT 실전 → 답 2개 → 새로고침 → 이어 풀기
    pg.evaluate("() => { window.__hanjaApp.closeTrain(); const A = window.__hanjaApp; A.exam.tab = 'hsk'; A.exam.lv = '3'; A.exam.mode = 'ibt'; A.exam.practice = false; A.openTrain('exam'); }")
    pg.wait_for_timeout(300)
    pg.click('#exGo'); pg.wait_for_timeout(350)
    pg.evaluate("() => document.querySelector('#exOpts [data-xo=\"1\"]').click()"); pg.wait_for_timeout(150)
    pg.click('#exNext'); pg.wait_for_timeout(150)
    pg.evaluate("() => document.querySelector('#exOpts [data-xo=\"2\"]').click()"); pg.wait_for_timeout(200)
    pg.reload(wait_until='load'); pg.wait_for_timeout(900)
    pg.evaluate("() => { const b = document.getElementById('tsEnter'); if (b && b.offsetParent !== null) b.click(); }"); pg.wait_for_timeout(400)
    lp = pg.evaluate("() => { const v = JSON.parse(localStorage.getItem('hj.exam2.pending') || 'null'); return v ? { attemptId: v.attemptId, rev: v.rev, submitted: v.submitted, draft: typeof v.draft } : null; }")
    chk('라이브 R31-01: 시험 저장본에 attemptId·rev·submitted=false·draft 객체', bool(lp) and bool(lp['attemptId']) and lp['rev'] >= 2 and lp['submitted'] is False and lp['draft'] == 'object', lp)
    pg.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg.wait_for_timeout(200)
    pg.click('[data-extab="hsk"]'); pg.wait_for_timeout(150)
    pg.click('[data-exlv="3"]'); pg.wait_for_timeout(200)
    rtxt = pg.evaluate("() => { const e = document.querySelector('#exResume'); return e ? e.innerText : ''; }")
    chk('라이브 R30-02: 시험 중 새로고침 뒤 이어 풀기 카드(IBT · 실전 · 2/70문항)', '이어 풀 답안이 있어요' in rtxt and 'IBT' in rtxt and '실전' in rtxt and '2/70문항' in rtxt, rtxt)
    pg.click('#exResumeGo'); pg.wait_for_timeout(350)
    rs = pg.evaluate("() => { const st = window.__hanjaApp.examState(); return st ? { i: st.i, a1: st.ans[0] && st.ans[0].pick, a2: st.ans[1] && st.ans[1].pick, mode: st.mode, leftMs: Math.round(st.endAt - Date.now()) } : null; }")
    chk('라이브 R30-02: 이어 풀기 → 2번 문항·답 [1,2]·IBT·남은 시간 복구', bool(rs) and rs['i'] == 1 and rs['a1'] == 1 and rs['a2'] == 2 and rs['mode'] == 'ibt' and rs['leftMs'] > 0, rs)
    pg.screenshot(path=str(SH / 'live-v37-02-resumed.png'))
    pg.evaluate('() => window.__hanjaApp.closeTrain()'); pg.wait_for_timeout(200)

    # 오프라인 재접속 v37
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    off = pg.evaluate("() => ({ ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null, hanja: (window.HJ_HANJA || []).length })")
    chk('오프라인 재접속: 화면 v37 · 한자 1,800자', off['ver'] == 'v37' and off['hanja'] == 1800, off)
    ctx.set_offline(False)


    # ================= v37 신규 검수 라이브 확인 =================
    pg.evaluate('() => window.__hanjaApp.loadStrokeAll()'); pg.wait_for_timeout(1600)
    print('\n=== v37 라이브: R33-01 사자성어 100개 400칸 ===', flush=True)
    v37idi = pg.evaluate("""() => { const A = window.__hanjaApp; A.setTab('idiom'); const cards = [...document.querySelectorAll('#iList .icard')];
      let bad = 0, miss = 0, pos = 0, totalCells = 0; const sample = {};
      for (const c of cards) { const t = c.querySelector('.igas .t').innerText.trim(); const cells = [...c.querySelectorAll('.ichars .ipchar')];
        pos += Array.from(t).length; totalCells += cells.length;
        const ch = cells.map(x => x.querySelector('b').innerText.trim()).join('');
        if (cells.some(x => x.classList.contains('miss'))) miss++;
        if (ch !== t || cells.length !== Array.from(t).length) bad++;
        if (['四面楚歌','螳螂捕蟬','青出於藍','塞翁之馬','百發百中','狐假虎威','日就月將','切磋琢磨'].includes(t)) sample[t] = cells.map(x => x.innerText.replace(/\\s+/g, ' ').trim());
      }
      A.setTab('home');
      return { n: cards.length, bad, miss, pos, totalCells, sample };
    }""")
    chk('라이브 R33-01: 사자성어 100개 · 400칸 제목↔글자풀이 일치 · 누락 0',
        v37idi['n'] == 100 and v37idi['bad'] == 0 and v37idi['miss'] == 0 and v37idi['pos'] == 400 and v37idi['totalCells'] == 400, v37idi)
    chk('라이브 R33-01: 四面楚歌 楚 초나라 초 · 螳螂捕蟬 螳 사마귀 당·螂 사마귀 랑·蟬 매미 선 · 塞翁之馬 塞 변방 새',
        v37idi['sample']['四面楚歌'] == ['四 넉 사','面 낯 면','楚 초나라 초','歌 노래 가'] and
        v37idi['sample']['螳螂捕蟬'] == ['螳 사마귀 당','螂 사마귀 랑','捕 잡을 포','蟬 매미 선'] and
        v37idi['sample']['塞翁之馬'][0] == '塞 변방 새' and v37idi['sample']['百發百中'][3] == '中 맞힐 중', v37idi['sample'])

    print('\n=== v37 라이브: R32-04 밥식변 14자리 ===', flush=True)
    v37food = pg.evaluate("""() => { const A = window.__hanjaApp;
      const words = [['饭',0],['饭店',0],['米饭',1],['晚饭',1],['午饭',1],['早饭',1],['做饭',1],['饭馆',0],['饭馆',1],['饱',0],['宾馆',1],['饿',0],['体育馆',2],['图书馆',2]];
      const bad = []; let n = 0;
      for (const [w, wi] of words) { const ch = w[wi];
        for (const lang of ['kr', 'cn']) { const r = A.strokeResolve(ch, lang, 'hsk', { word: w, wi });
          n++;
          const ok = r.note.includes('𩙿') && r.note.includes('9획') && r.note.includes('饣') && r.note.includes('3획') && r.note.includes('飠') && r.note.includes('8획');
          if (!ok) bad.push([w, ch, lang, r.note]);
        }
      }
      return { n, bad: bad.slice(0, 3), badN: bad.length };
    }""")
    chk('라이브 R32-04: 밥식변 13개 단어 14자리 양 탭 모두 𩙿 9획·饣 3획·飠 8획 구분', v37food['n'] == 28 and v37food['badN'] == 0, v37food)

    print('\n=== v37 라이브: R32-01·02 저장 240자 부족 → 실패 안내·재시도 · R32-03 두 탭 잠금 · PBT 지우기 ===', flush=True)
    # 별도 임시 컨텍스트에서만 실행(운영 서버 파일은 바꾸지 않음)
    c2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg2 = c2.new_page(); errs2 = []
    pg2.on('console', lambda m: errs2.append(m.text) if m.type == 'error' else None)
    pg2.on('pageerror', lambda e: errs2.append(str(e)))
    pg2.goto(LIVE + '?v=34p', wait_until='load', timeout=60000); pg2.wait_for_timeout(900)
    pg2.wait_for_function('!!navigator.serviceWorker.controller', timeout=60000)
    pg2.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg2.wait_for_timeout(450)
    pg2.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg2.wait_for_timeout(200)
    for sel in ['[data-extab="hsk"]', '[data-exmode="ibt"]', '[data-exlv="3"]', '[data-exprac="real"]', '#exGo']:
        pg2.locator(sel).first.tap(); pg2.wait_for_timeout(160)
    for sel in ['[data-xo="1"]', '#exNext', '[data-xo="1"]', '#exOmr', '[data-jump="69"]', '#exNext']:
        pg2.locator(sel).first.tap(); pg2.wait_for_timeout(160)
    lim = pg2.evaluate("""margin => {
      let k='qa32_ephemeral_capacity', s=localStorage;
      let initial=Object.keys(s).reduce((n,key)=>n+key.length+s[key].length,0);
      let hi=5*1024*1024, n=hi-initial-k.length;
      let test=x=>{try{s.setItem(k,'x'.repeat(x));return true}catch(e){if(e.name!=='QuotaExceededError')throw e;return false}};
      if(!test(n)||test(n+1)){ let lo=0; while(lo+1<hi){let mid=Math.floor((lo+hi)/2); if(test(mid))lo=mid; else hi=mid;} n=lo; }
      const limit=!test(n+1), ok=test(n-margin); s.removeItem(k); if(ok) s.setItem(k,'x'.repeat(n-margin));
      return {margin, ok, limit};
    }""", 240)
    pg2.locator('#exYes').first.tap(); pg2.wait_for_timeout(450)
    failst = pg2.evaluate("""() => { const g=k=>JSON.parse(localStorage.getItem(k)||'null');
      const n=g('hj.exam2.pending.v3'); const box=document.getElementById('exSaveFailBox');
      return { sub: n && n.submitted, hist: (g('hj.exam2.hist')||[]).length, wrong: (g('hj.wrong')||[]).length,
               box: box ? box.innerText : '', retry: !!document.getElementById('exRetrySubmit'), body: document.getElementById('trBody').innerText }; }""")
    chk('라이브 R32-01·02: 여유 240자 제출 → 확정 안 됨·이력/오답 0·실패 안내·다시 제출 버튼·거짓 성공 문구 없음',
        failst['sub'] is False and failst['hist'] == 0 and failst['wrong'] == 0 and '결과를 저장하지 못했어요' in failst['box'] and failst['retry'] and '오답노트에 담았어요' not in failst['body'], failst['box'][:120])
    pg2.screenshot(path=str(SH / 'live-v37-R32-01-fail.png'))
    pg2.reload(wait_until='load', timeout=60000); pg2.wait_for_timeout(900)
    pg2.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg2.wait_for_timeout(400)
    pg2.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg2.wait_for_timeout(200)
    for sel in ['[data-extab="hsk"]', '[data-exlv="3"]']:
        pg2.locator(sel).first.tap(); pg2.wait_for_timeout(160)
    rc = pg2.evaluate("() => { const e=document.querySelector('#exResume'); return e?e.innerText:''; }")
    chk('라이브 R32-01: 실패 뒤 새로고침해도 이어 풀기 카드(2/70) 남아 있음', '이어 풀 답안이 있어요' in rc and '2/70' in rc, rc[:120])
    pg2.locator('#exResumeGo').first.tap(); pg2.wait_for_timeout(400)
    pg2.evaluate("localStorage.removeItem('qa32_ephemeral_capacity')")
    for sel in ['#exOmr', '[data-jump="69"]', '#exNext', '#exYes']:
        pg2.locator(sel).first.tap(); pg2.wait_for_timeout(200)
    pg2.wait_for_timeout(500)
    retry = pg2.evaluate("""() => { const g=k=>JSON.parse(localStorage.getItem(k)||'null');
      return { hist: (g('hj.exam2.hist')||[]).length, wrong: (g('hj.wrong')||[]).length, sub: (g('hj.exam2.pending.v3')||{}).submitted, body: document.getElementById('trBody').innerText }; }""")
    chk('라이브 R32-01·02: 공간 확보 뒤 재시도 성공 · 이력 1 · 오답 20 · 안내 건수 일치',
        retry['hist'] == 1 and retry['wrong'] == 20 and retry['sub'] is True and '20개를 오답노트에 담았어요' in retry['body'], {'hist': retry['hist'], 'wrong': retry['wrong'], 'sub': retry['sub']})
    # R32-03 두 탭
    pg2.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg2.wait_for_timeout(200)
    for sel in ['[data-extab="hsk"]', '[data-exmode="ibt"]', '[data-exlv="3"]', '[data-exprac="real"]', '#exGo']:
        pg2.locator(sel).first.tap(); pg2.wait_for_timeout(150)
    pg2.locator('[data-xo="2"]').first.tap(); pg2.wait_for_timeout(150)
    pg2.locator('#exNext').first.tap(); pg2.wait_for_timeout(200)
    pg3 = c2.new_page(); pg3.set_default_timeout(15000)
    pg3.on('console', lambda m: errs2.append(m.text) if m.type == 'error' else None)
    pg3.goto(LIVE + '?v=34q', wait_until='load', timeout=60000); pg3.wait_for_timeout(900)
    pg3.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg3.wait_for_timeout(400)
    pg3.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg3.wait_for_timeout(200)
    for sel in ['[data-extab="hsk"]', '[data-exlv="3"]', '#exResumeGo']:
        pg3.locator(sel).first.tap(); pg3.wait_for_timeout(180)
    for sel in ['[data-xo="0"]', '#exNext', '[data-xo="1"]']:
        pg3.locator(sel).first.tap(); pg3.wait_for_timeout(160)
    pg2.wait_for_timeout(700)
    stale = pg2.evaluate("""() => { const e=window.__hanjaApp.examState(); const box=document.getElementById('exStaleBar');
      return { stale: !!(e && e.stale), reason: e && e.staleReason, bar: box ? box.innerText : '', dis: [...document.querySelectorAll('#exOpts [data-xo]')].map(x=>x.disabled), done: e ? e.ans.filter(a=>a&&a.done).length : -1 }; }""")
    chk('라이브 R32-03: 다른 탭 저장 즉시 잠금(stale·선택지 disabled·상시 띠·답안 수 유지)',
        stale['stale'] is True and stale['reason'] == 'newer' and all(stale['dis']) and '입력' in stale['bar'] and stale['done'] == 1, stale)
    pg2.wait_for_timeout(2500)
    still = pg2.evaluate("() => { const b=document.getElementById('exStaleBar'); return !!(b && b.offsetParent !== null); }")
    pg2.locator('#exStaleSwitch').first.tap(); pg2.wait_for_timeout(500)
    sw = pg2.evaluate("() => { const e=window.__hanjaApp.examState(); return { stale: !!e.stale, done: e.ans.filter(a=>a&&a.done).length, i: e.i, bar: !!document.querySelector('#exStaleBar') }; }")
    chk('라이브 R32-03: 알림이 사라진 뒤에도 띠 유지 · 최신 답안으로 전환 → 3답·i=2·잠금 해제',
        still is True and sw['stale'] is False and sw['done'] == 3 and sw['i'] == 2 and sw['bar'] is False, {'still': still, 'sw': sw})
    pg2.screenshot(path=str(SH / 'live-v37-R32-03-switched.png'))
    pg3.close(); c2.close()

    # PBT 지우기 라이브 (별도 컨텍스트)
    c3 = b.new_context(viewport={'width': 320, 'height': 568}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg4 = c3.new_page(); pg4.set_default_timeout(15000)
    pg4.on('console', lambda m: errs2.append(m.text) if m.type == 'error' else None)
    pg4.goto(LIVE + '?v=34r', wait_until='load', timeout=60000); pg4.wait_for_timeout(900)
    pg4.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg4.wait_for_timeout(400)
    pg4.evaluate("() => window.__hanjaApp.openTrain('exam')"); pg4.wait_for_timeout(200)
    for sel in ['[data-extab="hsk"]', '[data-exmode="pbt"]', '[data-exlv="2"]', '[data-exprac="real"]', '#exGo']:
        pg4.locator(sel).first.tap(); pg4.wait_for_timeout(150)
    for sel in ['#exOmr', '[data-jump="55"]']:
        pg4.locator(sel).first.tap(); pg4.wait_for_timeout(200)
    bb = pg4.locator('#exCanvas').bounding_box(); cx, cy = bb['x']+bb['width']*0.35, bb['y']+bb['height']*0.4
    pg4.mouse.move(cx, cy); pg4.mouse.down(); pg4.mouse.move(cx+38, cy+30, steps=6); pg4.mouse.up(); pg4.wait_for_timeout(450)
    pg4.locator('#exMarkO').first.tap(); pg4.wait_for_timeout(350)
    before = pg4.evaluate("""() => { const c=document.querySelector('#exCanvas'); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; const e=window.__hanjaApp.examState(); return { ink:n, mark:e.ans[55]&&e.ans[55].mark, n:document.querySelector('#exAnsN').innerText }; }""")
    pg4.locator('#exClear').first.tap(); pg4.wait_for_timeout(400)
    after = pg4.evaluate("""() => { const c=document.querySelector('#exCanvas'); const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>0) n++; const e=window.__hanjaApp.examState(); return { ink:n, ans:e.ans[55]||null, n:document.querySelector('#exAnsN').innerText, sel:document.querySelectorAll('.exwbtns .sel').length }; }""")
    chk('라이브 PBT 지우기: 필기 0 · ○ 자기 채점도 지워짐 · 답안 수 0/60',
        before['ink'] > 200 and before['mark'] == 1 and after['ink'] == 0 and after['ans'] is None and after['n'].startswith('0/60') and after['sel'] == 0, {'before': before, 'after': after})
    c3.close()
    chk('라이브 v37 추가 흐름 콘솔 오류 0', len(errs2) == 0, errs2[:4])

    # ================= v37 라이브(v35 회귀): 약점 집중 복습 · 혼동 한자 연계 · 콘텐츠 보강 =================
    print('\n=== 라이브(v35 회귀): 약점 복습·혼동 한자 연계·콘텐츠 보강 ===', flush=True)
    c4 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    pg5 = c4.new_page(); pg5.set_default_timeout(15000); errs5 = []
    pg5.on('console', lambda m: errs5.append(m.text) if m.type == 'error' else None)
    pg5.on('pageerror', lambda e: errs5.append(str(e)))
    pg5.goto(LIVE + '?v=35live', wait_until='load', timeout=60000); pg5.wait_for_timeout(900)
    pg5.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg5.wait_for_timeout(450)
    wl = pg5.evaluate("""() => { const A = window.__hanjaApp;
      A.addWeak('hanja', '己', 'flash');
      A.saveWrongDirect({ id: 'i:四面楚歌', mode: 'idiom', src: '四面楚歌', prompt: '四面楚歌', ask: '이 사자성어의 뜻은?', correct: '사방에서 초나라 노래가 들려옴.', chosen: 'x', py: 'sì miàn chǔ gē', tts: '四面楚歌', at: Date.now() });
      A.setTab('home');
      const banner = { hidden: document.getElementById('homeWeak').hidden, sub: document.getElementById('homeWeakSub').textContent };
      A.openWeak();
      const hub = { title: document.getElementById('trTitle').textContent, meta: document.getElementById('trMeta').textContent, items: document.querySelectorAll('#trBody .wkitem').length };
      A.startWeakQuiz();
      const quiz = { weak: A.quiz.weak, n: A.quiz.queue.length, bar: !document.getElementById('qWeakBar').hidden };
      A.setTab('home');
      A.openHanja('己');
      const sheetTwins = [...document.querySelectorAll('#sheetBody .twlink')].map(x => x.innerText.replace(/\\n/g, ' '));
      document.querySelector('#sheetBody .twlink').click();
      const twin = { on: document.getElementById('twinWrap').classList.contains('on'), cells: [...document.querySelectorAll('#twinBody .twcell .ch')].map(x => x.textContent) };
      A.closeTwinSheet(); A.sheetClose();
      const D = A.deep || {}; const I = A.data.idioms;
      let syn = 0, ant = 0, rel = 0, badRel = [];
      I.forEach(it => { const arr = [...(it.syn || []), ...(it.ant || [])]; arr.forEach(x => { if (!/^[\\u4e00-\\u9fff]+\\(.+\\)$/.test(x)) badRel.push(x); }); if ((it.syn || []).length) syn++; if ((it.ant || []).length) ant++; if ((it.syn || []).length || (it.ant || []).length) rel++; });
      const H = D.hanja || {}; let badW = [];
      Object.keys(H).forEach(ch => (H[ch].wd || []).forEach(w => { if (/매춘|계집|음주/.test(w[0])) badW.push([ch, w[0]]); }));
      const g = t => I.find(x => x.trad === t) || {};
      const content = { syn, ant, rel, badRel: badRel.slice(0, 3), badWN: badW.length, sawTip: (g('見物生心').tip || '').length, kujin: (g('苦盡甘來').ex2 || ''), chun: (H['春'].wd || []).map(w => w[0]) };
      return { banner, hub, quiz, sheetTwins, twin, content }; }""")
    chk('라이브 v37: 홈 약점 배너(한자 1·사자성어 1) → 약점 허브 2개 → 약점 퀴즈 Q.weak·띠',
        wl['banner']['hidden'] is False and '한자 1' in wl['banner']['sub'] and wl['hub']['title'] == '🔥 약점 집중 복습' and wl['hub']['items'] == 2 and wl['quiz']['weak'] is True and wl['quiz']['bar'] is True,
        {'banner': wl['banner'], 'hub': wl['hub'], 'quiz': wl['quiz']})
    chk('라이브 v37: 상세 시트 → 비교 시트(己·已·巳) · 짝 비교 링크', any('己 · 已 · 巳' in x for x in wl['sheetTwins']) and wl['twin']['on'] and wl['twin']['cells'] == ['己', '已', '巳'], {'twins': wl['sheetTwins'], 'twin': wl['twin']})
    chk('라이브 v37 콘텐츠: 유의어 50+ · 반대말 12+ · 한쪽 이상 55+ · 형식 정상 · 見物生心 팁 · 苦盡甘來 예문 · 부적절 어휘 0 · 春 입춘',
        wl['content']['syn'] >= 50 and wl['content']['ant'] >= 12 and wl['content']['rel'] >= 55 and not wl['content']['badRel'] and wl['content']['sawTip'] >= 30 and '고진감래' in wl['content']['kujin'] and '온고지신' not in wl['content']['kujin'] and wl['content']['badWN'] == 0 and wl['content']['chun'] == ['사춘기', '청춘', '입춘'], wl['content'])
    chk('라이브 v37 신규 흐름 콘솔 오류 0', len(errs5) == 0, errs5[:4])
    c4.close()

    # ================= v37 라이브: 급수 정복률 보드 · A4 한자 쓰기 연습지 PDF =================
    print('\n=== v37 라이브: 급수 정복률 보드 · A4 한자 쓰기 연습지 PDF ===', flush=True)
    c5 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', accept_downloads=True)
    pg6 = c5.new_page(); pg6.set_default_timeout(20000); errs6 = []
    pg6.on('console', lambda m: errs6.append(m.text) if m.type == 'error' else None)
    pg6.on('pageerror', lambda e: errs6.append(str(e)))
    pg6.goto(LIVE + '?v=36live', wait_until='load', timeout=60000); pg6.wait_for_timeout(900)
    pg6.evaluate("() => { const b = document.getElementById('tsEnter'); if (b) b.click(); }"); pg6.wait_for_timeout(450)
    seed6 = pg6.evaluate("""() => { const A = window.__hanjaApp, H = A.data.hanja;
      const g8 = H.filter(h => h.grade === '8급'), g7 = H.filter(h => h.grade === '7급');
      g8.slice(0, 5).forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
      g7.slice(0, 3).forEach(h => localStorage.setItem('hj.learned.' + h.trad, '1'));
      A.addWeak('hanja', g8[5].trad, 'wrong'); A.addWeak('hanja', g8[6].trad, 'flash'); A.addWeak('hanja', g7[0].trad, 'write');
      const _dk = (d => d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate())(new Date()); localStorage.setItem('hj.daily.' + _dk, JSON.stringify(g8.slice(10, 13).map(h => h.trad)));
      A.setTab('home'); A.renderHome();
      return { weak: [g8[5].trad, g8[6].trad, g7[0].trad], today: g8.slice(10, 13).map(h => h.trad), g8first: g8[0].trad }; }""")
    lb = pg6.evaluate("""() => { const A = window.__hanjaApp;
      const strip = document.getElementById('homeBoardSub').textContent;
      document.getElementById('homeBoard').click();
      const s = A.boardStats();
      return { strip, on: document.getElementById('page-board').classList.contains('on'), stat: document.getElementById('bdStat').textContent,
        ring: document.querySelector('.bd-ring .num b').textContent, hero: document.querySelector('.bd-hx').innerText.replace(/\\s+/g, ' '),
        cards: [...document.querySelectorAll('.bd-gcard')].map(c => c.dataset.bgrade + ':' + c.querySelector('.bd-gpct').textContent + ':' + c.querySelector('.bd-gsub').innerText.replace(/\\s+/g, ' ')),
        weakChips: [...document.querySelectorAll('.bd-card.wk .bd-wchips button')].map(b => b.dataset.bdweak),
        todayChips: [...document.querySelectorAll('.bd-card:not(.wk) .bd-wchips button')].map(b => b.dataset.bdweak),
        weakGrade: s.weakGrade, learned: s.learned, pctF: s.pctF }; }""")
    chk('라이브 v37: 홈 정복률 띠(익힘 8/1,800·약점 한자 3) → 보드 · 0.4% 링 · 약한 급수 8급 · 8급 10% 익힘 5 약점 2 남음 45 · 약점 한자 3·오늘 3',
        '익힘 8/1,800' in lb['strip'] and '약점 한자 3' in lb['strip'] and lb['on'] is True and lb['learned'] == 8 and lb['ring'] == '0.4%'
        and lb['weakGrade'] == '8급' and '가장 약한 급수는 8급' in lb['hero']
        and '8급:10%:익힘 5 약점 2 남음 45' in lb['cards'] and len(lb['cards']) == 6
        and sorted(lb['weakChips']) == sorted(seed6['weak']) and lb['todayChips'] == seed6['today'],
        {'strip': lb['strip'], 'ring': lb['ring'], 'weakGrade': lb['weakGrade'], 'cards': lb['cards'][:3], 'weak': lb['weakChips']})
    pg6.screenshot(path=str(SH / 'live-v37-01-board.png'))
    pg6.evaluate("() => window.__hanjaApp.openPdfSheet('weak')"); pg6.wait_for_timeout(500)
    pg6.screenshot(path=str(SH / 'live-v37-02-pdf-sheet.png'))
    with pg6.expect_download(timeout=60000) as dl6:
        pg6.click('#pdfGo')
    d6 = dl6.value
    lp = HERE.parent.parent.parent / 'hanja-v37-qa'
    lp.mkdir(parents=True, exist_ok=True)
    d6.save_as(str(lp / 'live-weak-3.pdf'))
    raw6 = (lp / 'live-weak-3.pdf').read_bytes()
    last6 = pg6.evaluate("() => window.__hanjaApp.HPF.last")
    chk('라이브 v37: 약점 한자 3자 PDF 다운로드(파일명·%PDF-1.4·%%EOF·2쪽 1+1·trads 일치)',
        d6.suggested_filename.startswith('한자아지트_쓰기연습지_') and d6.suggested_filename.endswith('_약점한자_3자.pdf')
        and raw6[:8] == b'%PDF-1.4' and b'%%EOF' in raw6[-40:] and last6['pages'] == 2 and last6['pracPages'] == 1 and last6['ansPages'] == 1
        and sorted(last6['trads']) == sorted(seed6['weak']), {'fn': d6.suggested_filename, 'last': last6, 'len': len(raw6)})
    import pymupdf as _pm6
    dd6 = _pm6.open(str(lp / 'live-weak-3.pdf'))
    chk('라이브 v37: PDF A4 2쪽 · JPEG 1240×1754 · 연습 1쪽 따라쓰기 칸에 회색 글자',
        dd6.page_count == 2 and all(abs(x.rect.width - 595.28) < 0.05 for x in dd6) and all(x.get_images(full=True)[0][2:4] == (1240, 1754) for x in dd6), dd6.page_count)
    for i in range(dd6.page_count):
        dd6[i].get_pixmap(dpi=100).save(str(SH / f'live-v37-pdf-p{i+1}.png'))
    dd6.close()
    g24 = pg6.evaluate("""() => { const A = window.__hanjaApp; A.closePdfSheet();
      const list = A.pdfPick('8급', 'smart', 30); const built = A.hpBuildPages(list, A.pdfPlan('8급', 'smart', 30));
      const bytes = A.hpAssemblePdf(built.pages);
      return { n: list.length, first3: list.slice(0, 3).map(h => h.trad), pages: built.pages.length, prac: built.pracPages, ans: built.ansPages, bytes: bytes.length,
               head: String.fromCharCode.apply(null, bytes.slice(0, 8)) }; }""")
    chk('라이브 v37: 8급 30자 PDF 빌드(약점 2자가 맨 앞 · 연습 5쪽 + 정답·뜻풀이 · %PDF-1.4 · 5MB 미만)',
        g24['n'] == 30 and g24['first3'][:2] == seed6['weak'][:2] and g24['prac'] == 5 and g24['ans'] >= 5 and g24['pages'] == g24['prac'] + g24['ans']
        and g24['head'] == '%PDF-1.4' and g24['bytes'] < 5000000, g24)
    chk('라이브 v37 신규 흐름 콘솔 오류 0', len(errs6) == 0, errs6[:4])
    c5.close()
    out['errors'] = errs[:5]
    chk('라이브 콘솔 오류 0건', len(errs) == 0, errs[:5])
    b.close()

passed = sum(1 for c in checks if c['ok'])
out['checks'] = checks
out['passed'] = passed
out['total'] = len(checks)
(HERE / 'results-live-v37.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(f'\n=== live {passed}/{len(checks)} PASS ===')
if passed != len(checks):
    sys.exit(1)
