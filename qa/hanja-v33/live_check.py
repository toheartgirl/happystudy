#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v33 라이브(toheartgirl.github.io) 배포 확인
 · v33 표기 · sw hanja-chinese-v33 캐시 48건 · 파일 해시 로컬=라이브 · 공개본 🧪 리모컨 0
 · R30-01 병음 성조(995/995 · yǐjīng·jīdàn) · R30-02 시험 새로고침 복구
 · 17:19 ① 문맥별 한국 정자(头发 髮 · 表演 表 · 手表 錶) · ② 警 3번째 획 중심선 · 1,821자 길이 0 획 0
 · ③ 晩·HSK 晚 정직 안내 · ④ 雞 18획 애니메이션 표기 · ⑤ 没/沒 획수 같아요
 · R31-03 为 6단어 × 양 탭(爲 12 · 为 4 · 번체 為 12 참고) · R31-01 attemptId/rev/submitted · R31-02 draft
 · 오프라인 재접속 v33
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
        if v == 'v33':
            break
        print('아직', v, '— 12초 뒤 다시')
        time.sleep(12)
    chk('라이브 화면 v33', out.get('version') == 'v33', out.get('version'))
    chk('공개 PWA에 🧪 테스트 리모컨 0건', pg.evaluate("() => typeof window.__hjTestRemote") == 'undefined')

    out['sw'] = None
    for _ in range(40):
        out['sw'] = pg.evaluate("""async () => {
            try { const r = await navigator.serviceWorker.ready; const c = await caches.open('hanja-chinese-v33');
              const ks = (await c.keys()).map(x => x.url);
              const idx = await c.match('/happystudy/hanja-chinese/index.html');
              const html = idx ? await idx.text() : '';
              return { active: !!(r && r.active), n: ks.length, ver: (html.match(/APP_VERSION\\s*=\\s*'([^']+)'/) || [])[1] || null,
                       kr: ks.some(u => u.endsWith('data-strokes-kr.js')), info: ks.some(u => u.endsWith('data-stroke-info.js')), deep: ks.some(u => u.endsWith('data-deep.js')), old: ks.some(u => u.includes('zh-sprite')) };
            } catch (e) { return { err: String(e) }; } }""")
        if out['sw'] and out['sw'].get('n') == 49:
            break
        time.sleep(1.5)
    chk('sw 캐시 v33 · 49건 · data-deep/strokes-kr/info 포함 · 구 zh-sprite 0',
        bool(out['sw']) and out['sw'].get('n') == 49 and out['sw'].get('ver') == 'v33' and out['sw'].get('kr') and out['sw'].get('info') and out['sw'].get('deep') and not out['sw'].get('old'), out['sw'])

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

    # v33 깊은 학습 콘텐츠 라이브 확인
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
    chk('라이브 v33: HJ_DEEP 1,800자 · 사람이 쓴 300자 · 활용 어휘 900개 · 사자성어 100 · 쌍둥이 54', d33['n'] == 1800 and d33['cur'] == 300 and d33['wd'] == 900 and d33['oAll'] == 1800 and d33['I'] == 100 and d33['tw'] == 54, d33)
    chk('라이브 v33: 상세 시트 자원 이야기·연상 팁·뜻·예문 3개(家) · 자동 자원 풀이(慣)', '지붕' in d33['jia']['origin'] and '연상 팁' in d33['jia']['tip'].replace('💡 ', '') and d33['jia']['words'] == 3 and d33['jia']['fake'] is False and '형성자' in d33['guan']['origin'] and d33['guan']['chips'] == 3, d33)
    chk('라이브 v33: 사자성어 카드 글자 풀이 4 · 구분 팁 · 예문 2 · 유의어/반의어 · 쌍둥이 54(갈래 배지)', d33['idi']['chars'] == 4 and d33['idi']['tip'] and d33['idi']['ex'] == 2 and d33['idi']['syn'] >= 1 and d33['twc'] == 54 and d33['twk'] == 54, d33['idi'])

    # ① UI 라이브: HSK 头发 → 发 → 한국 획순
    pg.evaluate("() => window.__hanjaApp.setTab('hsk')"); pg.wait_for_timeout(300)
    pg.fill('#hkSearch', '头发'); pg.wait_for_timeout(350)
    pg.click('#hkList [data-hkstroke]'); pg.wait_for_timeout(800)
    pg.evaluate("() => document.querySelector('#hkList .hkso-chips [data-hkch=\"发\"]').click()"); pg.wait_for_timeout(650)
    pg.evaluate("() => document.querySelector('#hkList .hkso:not([hidden]) [data-solang=\"kr\"]').click()"); pg.wait_for_timeout(650)
    ui1 = pg.evaluate("() => { const s = document.querySelector('#hkList .hkso:not([hidden]) .hkso-body'); return { ch: s.querySelector('.so-anim').getAttribute('data-ch'), lead: (s.querySelector('.so-lead-t') || {}).innerText, strokes: s.querySelectorAll('.so-stroke').length }; }")
    chk('라이브 UI 头发→发→한국 획순: 髮 15획 · 리드에 한국 정자 髮 15획', ui1['ch'] == '髮' and ui1['strokes'] == 15 and '한국 정자 髮 15획' in ui1['lead'], ui1)
    pg.screenshot(path=str(SH / 'live-v33-01-toufa-kr.png'))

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
    pg.screenshot(path=str(SH / 'live-v33-02-resumed.png'))
    pg.evaluate('() => window.__hanjaApp.closeTrain()'); pg.wait_for_timeout(200)

    # 오프라인 재접속 v33
    ctx.set_offline(True)
    pg.reload(wait_until='load', timeout=60000); pg.wait_for_timeout(900)
    off = pg.evaluate("() => ({ ver: (window.__hanjaApp && window.__hanjaApp.appVersion) || null, hanja: (window.HJ_HANJA || []).length })")
    chk('오프라인 재접속: 화면 v33 · 한자 1,800자', off['ver'] == 'v33' and off['hanja'] == 1800, off)
    ctx.set_offline(False)

    out['errors'] = errs[:5]
    chk('라이브 콘솔 오류 0건', len(errs) == 0, errs[:5])
    b.close()

passed = sum(1 for c in checks if c['ok'])
out['checks'] = checks
out['passed'] = passed
out['total'] = len(checks)
(HERE / 'results-live-v33.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print(f'\n=== live {passed}/{len(checks)} PASS ===')
if passed != len(checks):
    sys.exit(1)
