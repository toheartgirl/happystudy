# -*- coding: utf-8 -*-
"""잔소리 스케줄러 v11 (v2.10 / haru-block-v13) — 52종 말투 팩 + TTS 연동 QA (Playwright Chromium).

검증 범위
 A. 정적·데이터 전수 — 52개 고유 id·그룹 24/10/16/2·태국어 0·러시아어 포함·외국어 lang 10개 정확·
    4단계 모두 2문장 이상·중복 0·`먼지` 0·audioUrl null·voiceTag/voiceChip·sw.js v11 프리캐시·스크립트 순서
 B. UI 흐름 — 4말투/12상황/4단계 유지 · 🎭 52종 말투 팩 더 보기 시트 · 카테고리 탭 필터 · 검색 ·
    카드 4단계 미리보기 & 미리 듣기 · 선택(보호자 확인) · hb:nagPack 저장 · 「잔소리」 상단 배지 ·
    새로고침 유지 · 기본 4말투로 되돌리기 · 외국어 10종 SpeechSynthesisUtterance.lang 매칭 ·
    {task} 치환 · audioUrl 훅
 C. 알람 연동 — 알람 배너에 팩 배지·문구 반영 · 부모 목소리 녹음 우선 유지(팩 키 / 기본 말투 키) ·
    native-alarm.js 모의 네이티브 빌드(packId·voice·lang·label·body/nagText·voiceKey·기존 필드 호환)
 D. 반응형 — 390×844 · 320×568 가로 넘침 0 · 콘솔/페이지 오류 0 · 대표 스크린샷
"""
import sys, json, re, pathlib, datetime
sys.path.insert(0, '/workspace/work/happystudy/qa/haru-block-v13-4-1')
from common import *

httpd = serve(8990)
KST = datetime.timezone(datetime.timedelta(hours=9))
R = Runner()
APP = pathlib.Path('/workspace/work/happystudy/haru-block')
SHOTS = HERE / 'shots'
SHOTS.mkdir(parents=True, exist_ok=True)
NOAUDIO = "try { Object.defineProperty(window, 'AudioContext', { value: undefined }); Object.defineProperty(window, 'webkitAudioContext', { value: undefined }); } catch (e) {}"

EXPECT_FAMILY = []
for reg in ['seoul', 'gyeongsang', 'jeolla', 'chungcheong', 'gangwon', 'jeju']:
    for role in ['mom', 'dad', 'grandma', 'grandpa']:
        EXPECT_FAMILY.append('fam-%s-%s' % (reg, role))
EXPECT_LANG = ['lang-us', 'lang-uk', 'lang-jp', 'lang-cn', 'lang-es', 'lang-fr', 'lang-de', 'lang-ru', 'lang-it', 'lang-vi']
EXPECT_LANG_CODE = ['en-US', 'en-GB', 'ja-JP', 'zh-CN', 'es-ES', 'fr-FR', 'de-DE', 'ru-RU', 'it-IT', 'vi-VN']
EXPECT_CHAR = ['char-teacher-warm-f', 'char-teacher-warm-m', 'char-tiger-f', 'char-tiger-m', 'char-coach-f', 'char-coach-m',
               'char-sibling-f', 'char-sibling-m', 'char-friend-f', 'char-friend-m', 'char-queen', 'char-king',
               'char-news-f', 'char-news-m', 'char-secretary-f', 'char-secretary-m']
EXPECT_LITTLE = ['char-little-sister', 'char-little-brother']


def errs_clean(errs):
    return [e for e in errs if 'AudioContext' not in e and 'favicon' not in e]


def goto_clock(br, y=2026, mo=12, d=23, h=16, mi=45, s=0, w=390, hh=844, init_script='', mobile=True):
    ctx, pg, errs = new_page(br, width=w, height=hh, mobile=mobile, init_script=NOAUDIO + (init_script or ''))
    pg.clock.install(time=datetime.datetime(y, mo, d, h, mi, s, tzinfo=KST))
    goto_retry(pg, URL)
    pg.wait_for_function('window.__hbReady === true', timeout=15000)
    pg.wait_for_timeout(400)
    return ctx, pg, errs


def reload_ready(pg):
    pg.reload(); pg.wait_for_function('window.__hbReady === true', timeout=15000); pg.wait_for_timeout(400)


def unlock(pg):
    pg.evaluate("sessionStorage.setItem('hb:unlockedUntil', JSON.stringify(Date.now() + 20*60*1000))")


def no_x(pg):
    return pg.evaluate("document.documentElement.scrollWidth <= innerWidth + 1 && document.body.scrollWidth <= innerWidth + 1")


def open_nag(pg):
    pg.click('#tabbarInner [data-tab="nag"]'); pg.wait_for_timeout(420)


def open_sheet(pg):
    pg.click('#nagPackOpen'); pg.wait_for_timeout(450)


def solve_gate(pg):
    q = pg.inner_text('.gate-expr')
    nums = [int(x) for x in re.findall(r'\d+', q)]
    for ch in str(nums[0] * nums[1]):
        pg.click('.gate-key[data-k="%s"]' % ch)
    pg.click('.gate-key[data-k="ok"]'); pg.wait_for_timeout(220)


# ═════════════════════════════ A. 정적 · 데이터 전수 ═════════════════════════════
def sec_static(pw):
    sw = (APP / 'sw.js').read_text(encoding='utf-8')
    html = (APP / 'index.html').read_text(encoding='utf-8')
    appjs = (APP / 'app.js').read_text(encoding='utf-8')
    nat = (APP / 'native-alarm.js').read_text(encoding='utf-8')
    vp = (APP / 'voice-packs.js').read_text(encoding='utf-8')
    R.ok('A.01 sw.js: CACHE haru-block-v13-4 · PRECACHE·CODE_KEYS에 voice-packs.js · 네트워크 우선 2초 유지',
         "const CACHE = 'haru-block-v13-4-1'" in sw and "BASE + 'voice-packs.js'" in sw and "BASE + 'voice-packs.js', BASE + 'native-alarm.js']" in sw and 'NET_TIMEOUT = 2000' in sw)
    R.ok('A.02 index.html: voice-packs.js 를 phrases.js 뒤·app.js 앞에 로드 · meta 설명에 52종 말투 팩 · v11 CSS',
         html.index('<script src="phrases.js"></script>') < html.index('<script src="voice-packs.js"></script>') < html.index('<script src="app.js"></script>')
         and '52종 말투 팩' in html and '.vp-now-badge{' in html and '.vp-card{' in html and '.vp-tab{' in html and '.alarm-badge{' in html)
    R.ok('A.03 app.js: HB.version 2.11.5 · hb:nagPack 키 · openVoicePackSheet · pickVoiceFor · audioUrl 훅 · activeTone',
         "version: '2.11.5'" in appjs and "'hb:nagPack'" in appjs and 'function openVoicePackSheet' in appjs and 'function pickVoiceFor' in appjs
         and 'vc.audioUrl' in appjs and 'function activeTone' in appjs and "tone.indexOf('pack:') === 0" in appjs)
    R.ok('A.04 native-alarm.js: hb:nagPack · HB_VOICE_PACKS · packId/voice/lang/label 필드 · 기존 필드(id·slotKey·title·body·voiceKey·nagText) 유지',
         'hb:nagPack' in nat and 'HB_VOICE_PACKS' in nat and 'packId:' in nat and 'voice: voiceId' in nat and "label: '정각 출동'" in nat
         and 'nagText: ph.body || ph.title' in nat and 'voiceKey: recs[vk] ? vk : \'\'' in nat and 'function findNativePlugin' in nat and 'watchTries >= 20' in nat)
    R.ok('A.05 phrases.js 기존 4말투·11상황·4단계 데이터 그대로 · voice-packs.js 별도 파일',
         "window.HB_DATA" in (APP / 'phrases.js').read_text(encoding='utf-8') and (APP / 'phrases.js').stat().st_size == 33505 and 'HB_VOICE_PACKS' not in (APP / 'phrases.js').read_text(encoding='utf-8'))
    R.ok('A.06 `먼지` 금지어 0 (voice-packs.js·app.js·index.html·native-alarm.js)', all('먼지' not in t for t in [vp, appjs, html, nat]))
    R.ok('A.07 태국어 없음(문자열·태국 문자 0) · 러시아어 ru-RU 포함',
         '태국' not in vp and 'ไทย' not in vp and not re.search(r'[\u0e00-\u0e7f]', vp) and "'ru-RU'" in vp and 'lang-ru' in vp and '러시아어' in vp)


def sec_data(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br)
        d = pg.evaluate("""() => {
          var V = window.HB_VOICE_PACKS;
          if (!V) return { missing: true };
          var ids = {}, bad = [], total = 0, uniq = {}, linesWithTask = 0, linesNoTask = 0;
          V.PACKS.forEach(function (p) {
            if (ids[p.id]) bad.push('dup ' + p.id); ids[p.id] = 1;
            ['id','group','name','short','emoji','lang','ttsHint','rate','pitch','voiceTag','voiceChip','lines','audioUrl'].forEach(function (k) { if (p[k] === undefined) bad.push(p.id + ' missing ' + k); });
            if (!Array.isArray(p.lines) || p.lines.length !== 4) bad.push(p.id + ' lines len');
            (p.lines || []).forEach(function (arr, i) {
              if (!Array.isArray(arr) || arr.length < 2) bad.push(p.id + ' stage ' + i + ' has ' + (arr && arr.length));
              (arr || []).forEach(function (s) {
                total++; uniq[s] = 1;
                if (typeof s !== 'string' || s.length < 6) bad.push(p.id + ' short line');
                if (s.indexOf('{task}') >= 0) linesWithTask++; else linesNoTask++;
                if (s.indexOf('{할일}') >= 0) bad.push(p.id + ' legacy placeholder');
              });
            });
            if (p.voiceTag !== 'natural' && p.voiceTag !== 'beta-accent') bad.push(p.id + ' voiceTag ' + p.voiceTag);
            if (p.audioUrl !== null) bad.push(p.id + ' audioUrl not null');
            if (!(p.rate > 0.5 && p.rate < 1.5 && p.pitch > 0.4 && p.pitch < 1.8)) bad.push(p.id + ' rate/pitch');
          });
          var groups = {}; V.PACKS.forEach(function (p) { groups[p.group] = (groups[p.group] || 0) + 1; });
          var chips = {}; V.PACKS.forEach(function (p) { chips[p.voiceChip] = (chips[p.voiceChip] || 0) + 1; });
          var tags = {}; V.PACKS.forEach(function (p) { tags[p.voiceTag] = (tags[p.voiceTag] || 0) + 1; });
          return { n: V.PACKS.length, ids: Object.keys(ids), bad: bad, total: total, unique: Object.keys(uniq).length,
            groups: groups, chips: chips, tags: tags, groupsDef: V.GROUPS, missing: false,
            langPacks: V.PACKS.filter(function (p) { return p.group === 'lang'; }).map(function (p) { return [p.id, p.lang]; }),
            linesWithTask: linesWithTask, linesNoTask: linesNoTask };
        }""")
        R.ok('A.10 voice-packs.js 로드 · 52종 팩 (중복 0)', (not d.get('missing')) and d['n'] == 52 and len(d['ids']) == 52, d.get('n'))
        gd = ['%s %s' % (g['name'], g['count']) for g in d['groupsDef']]
        R.ok('A.11 그룹 = 지역 가족 24 · 외국어 10 · 캐릭터 16 · 막내 동생 2 (탭 개수 문구 그대로)',
             d['groups'] == {'family': 24, 'lang': 10, 'character': 16, 'little': 2}
             and gd == ['전체 52', '지역 가족 24', '외국어 10', '캐릭터 16', '막내 동생 2'], (d['groups'], gd))
        exp = set(EXPECT_FAMILY + EXPECT_LANG + EXPECT_CHAR + EXPECT_LITTLE)
        got = set(d['ids'])
        R.ok('A.12 기획 52개 id 전부 존재(누락 0 · 추가 0)', exp == got and len(exp) == 52, list(exp - got)[:5] + list(got - exp)[:5])
        R.ok('A.13 외국어 10종 lang 코드 정확 (en-US·en-GB·ja-JP·zh-CN·es-ES·fr-FR·de-DE·ru-RU·it-IT·vi-VN)',
             [x[1] for x in d['langPacks']] == EXPECT_LANG_CODE and [x[0] for x in d['langPacks']] == EXPECT_LANG, d['langPacks'])
        R.ok('A.14 메타 전수 이상 없음: 4단계 × 각 2문장 이상 · voiceTag natural/beta-accent · audioUrl null · rate/pitch 범위',
             d['bad'] == [] and d['total'] == 416 and d['unique'] == 416, (d['bad'][:8], d['total'], d['unique']))
        R.ok('A.15 대사 416개 전부 고유(중복 0) · {task} 치환 자리 포함 문장 다수', d['unique'] == d['total'] == 416 and d['linesWithTask'] >= 250, (d['unique'], d['linesWithTask']))
        R.ok('A.16 voiceTag 솔직 구분: natural 26(표준어·외국어) · beta-accent 26(사투리 20·어르신/아이 6) · 친근한 칩 3종',
             d['tags'] == {'natural': 26, 'beta-accent': 26} and d['chips'] == {'자연 목소리': 26, '사투리 글자 팩': 20, '캐릭터 말투': 6}, (d['tags'], d['chips']))
        R.ok('A.17 콘솔 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        br.close()


# ═════════════════════════════ B. UI 흐름 ═════════════════════════════
def sec_ui(pw):
    br = launch(pw)
    try:
        ctx, pg, errs = goto_clock(br)
        open_nag(pg)
        base = pg.evaluate("""() => ({
          tones: document.querySelectorAll('.tone-card').length, cats: document.querySelectorAll('.cat-chip').length,
          stages: document.querySelectorAll('.stage-card').length, open: !!document.querySelector('#nagPackOpen'),
          openTxt: (document.querySelector('#nagPackOpen') || {}).innerText || '', badge: !!document.querySelector('#nagPackBadge'),
          activeTone: document.querySelector('.tone-card.active') ? document.querySelector('.tone-card.active').dataset.tone : '' })""")
        R.ok('B.01 잔소리 탭: 기존 기본 4말투 · 11상황(+지금 일정) · 4단계 카드 유지 · 배지 없음 · 기본 active=coach',
             base['tones'] == 4 and base['cats'] == 12 and base['stages'] == 4 and base['activeTone'] == 'coach' and base['badge'] is False, base)
        R.ok('B.02 🎭 52종 말투 팩 더 보기 버튼 (문구·안내 24/10/16/2)', base['open'] and '52종 말투 팩 더 보기' in base['openTxt'] and '지역 가족 24 · 외국어 10 · 캐릭터 16 · 막내 동생 2' in base['openTxt'], base['openTxt'])

        open_sheet(pg)
        sh = pg.evaluate("""() => ({
          title: (document.querySelector('#modalRoot .sheet-title') || {}).textContent || '',
          tabs: [...document.querySelectorAll('#vpTabs .vp-tab')].map(b => b.textContent.trim()),
          cards: document.querySelectorAll('#vpList .vp-card').length,
          count: (document.querySelector('#vpCount') || {}).textContent || '',
          search: !!document.querySelector('#vpSearch'),
          firstLines: document.querySelectorAll('#vpList .vp-card:first-child .vp-lines li').length,
          firstListen: !!(document.querySelector('#vpList .vp-card:first-child .vp-listen')),
          firstPick: !!(document.querySelector('#vpList .vp-card:first-child .vp-pick')),
          hint: (document.querySelector('#vpList') ? document.querySelector('#modalRoot .vp-hint').textContent : ''),
          chips: document.querySelectorAll('#vpList .vp-card .vp-chip').length,
          sw: document.documentElement.scrollWidth })""")
        R.ok('B.03 시트: 🎭 52종 말투 팩 · 카테고리 탭 5개(전체 52·지역 가족 24·외국어 10·캐릭터 16·막내 동생 2) · 카드 52개 · 검색칸',
             sh['title'] == '🎭 52종 말투 팩' and sh['tabs'] == ['전체 52', '지역 가족 24', '외국어 10', '캐릭터 16', '막내 동생 2']
             and sh['cards'] == 52 and sh['search'] and '52개' in sh['count'] and sh['sw'] == 390, sh)
        R.ok('B.04 각 팩 카드: 4단계 미리보기(①~④) · 🔊 미리 듣기 · 이 말투 고르기 · voiceChip · 솔직한 안내 문구',
             sh['firstLines'] == 4 and sh['firstListen'] and sh['firstPick'] and sh['chips'] >= 52
             and '사투리 글자 팩' in sh['hint'] and '캐릭터 말투' in sh['hint'] and '자연 목소리' in sh['hint'], sh['hint'][:120])
        # 탭 필터
        for gid, name, n in [('lang', '외국어', 10), ('character', '캐릭터', 16), ('family', '지역 가족', 24), ('little', '막내 동생', 2), ('all', '전체', 52)]:
            pg.click('.vp-tab[data-g="%s"]' % gid); pg.wait_for_timeout(200)
            r = pg.evaluate("({n: document.querySelectorAll('#vpList .vp-card').length, cnt: document.querySelector('#vpCount').textContent, act: document.querySelector('.vp-tab.active').dataset.g})")
            R.ok('B.05 탭 %s → %d개 (%s)' % (name, n, r['cnt']), r['n'] == n and r['act'] == gid and str(n) in r['cnt'], r)
        # 검색
        pg.fill('#vpSearch', '러시아'); pg.wait_for_timeout(250)
        s1 = pg.evaluate("({n: document.querySelectorAll('#vpList .vp-card').length, id: (document.querySelector('#vpList .vp-card') || {dataset:{}}).dataset.pack})")
        R.ok('B.06 검색 “러시아” → 러시아어 팩 1개', s1['n'] == 1 and s1['id'] == 'lang-ru', s1)
        pg.fill('#vpSearch', '경상'); pg.wait_for_timeout(250)
        s2 = pg.evaluate("[...document.querySelectorAll('#vpList .vp-card')].map(c => c.dataset.pack)")
        R.ok('B.07 검색 “경상” → 경상 가족 4팩', len(s2) == 4 and all(x.startswith('fam-gyeongsang-') for x in s2), s2)
        pg.fill('#vpSearch', '호랑이'); pg.wait_for_timeout(250)
        s3 = pg.evaluate("[...document.querySelectorAll('#vpList .vp-card')].map(c => c.dataset.pack)")
        R.ok('B.08 검색 “호랑이” → 호랑이 쌤 남/여 2팩', len(s3) == 2 and set(s3) == {'char-tiger-f', 'char-tiger-m'}, s3)
        pg.fill('#vpSearch', '담임'); pg.wait_for_timeout(200)
        s3b = pg.evaluate("[...document.querySelectorAll('#vpList .vp-card')].map(c => c.dataset.pack)")
        R.ok('B.08b 검색 “담임” → 다정한 담임 쌤 남/여 2팩', len(s3b) == 2 and set(s3b) == {'char-teacher-warm-f', 'char-teacher-warm-m'}, s3b)
        pg.fill('#vpSearch', 'zzzz없는말'); pg.wait_for_timeout(250)
        s4 = pg.evaluate("({n: document.querySelectorAll('#vpList .vp-card').length, empty: (document.querySelector('#vpList .vp-empty') || {}).textContent || ''})")
        R.ok('B.09 검색 결과 없음 → 안내 문구 · 카드 0', s4['n'] == 0 and '검색 결과가 없어요' in s4['empty'], s4)
        pg.fill('#vpSearch', ''); pg.click('.vp-tab[data-g="lang"]'); pg.wait_for_timeout(250)

        # 미리 듣기: 외국어 lang 매칭 + {task} 자리 언어 낱말
        for pid, lang, needle in [('lang-us', 'en-US', 'math'), ('lang-jp', 'ja-JP', '算数'), ('lang-ru', 'ru-RU', 'математик'), ('lang-it', 'it-IT', 'matematica')]:
            pg.click('.vp-card[data-pack="%s"] .vp-listen' % pid); pg.wait_for_timeout(220)
            sp = pg.evaluate('window.__hbLastSpoken')
            R.ok('B.10 미리 듣기 %s → SpeechSynthesisUtterance.lang=%s · pack:%s · {task}→%s' % (pid, lang, pid, needle),
                 sp and sp['tone'] == 'pack:' + pid and sp['lang'] == lang and sp['packId'] == pid and needle in sp['text'] and '{task}' not in sp['text'], sp)
        pg.click('.vp-tab[data-g="all"]'); pg.wait_for_timeout(200)
        # 미리보기 문구에 치환된 낱말이 보이는지 (lang-us 카드)
        card_us = pg.evaluate("(() => { const c = document.querySelector('.vp-card[data-pack=\"lang-us\"]'); return c ? [...c.querySelectorAll('.vp-line-txt')].map(e => e.textContent) : null; })()")
        R.ok('B.11 카드 4단계 미리보기 실제 치환 문장 (en-US 첫 줄 “Heads up! math starts…” 로 시작)',
             card_us and len(card_us) == 4 and card_us[0].startswith("Heads up! math starts"), card_us)

        # 잠긴 상태에서 선택 → 보호자 게이트
        pg.click('.vp-card[data-pack="fam-gyeongsang-mom"] .vp-pick'); pg.wait_for_selector('.gate-expr'); pg.wait_for_timeout(150)
        g1 = pg.evaluate("({stored: localStorage.getItem('hb:nagPack'), gate: !!document.querySelector('.gate-expr')})")
        R.ok('B.12 잠긴 상태에서 팩 선택 → 보호자 확인 게이트 (아직 저장 안 됨)', g1['gate'] and g1['stored'] is None, g1)
        solve_gate(pg); pg.wait_for_timeout(450)
        after = pg.evaluate("""() => ({
          stored: localStorage.getItem('hb:nagPack'), modal: !!document.querySelector('#modalRoot .sheet'),
          tone: HB.activeTone().id, badge: (document.querySelector('#nagPackBadge') || {}).innerText || '',
          toneNow: (document.querySelector('.tone-now') || {}).innerText || '',
          big: (document.querySelector('#nagBigMsg') || {}).textContent || '',
          stageTxts: [...document.querySelectorAll('.stage-text')].map(e => e.textContent),
          openTxt: (document.querySelector('#nagPackOpen') || {}).innerText || '',
          toast: (document.querySelector('#toastMsg') || {}).textContent || '',
          toneCardsActive: document.querySelectorAll('.tone-card.active').length,
          toneSetting: HB.settings.tone })""")
        R.ok('B.13 게이트 통과 → hb:nagPack 저장 · 시트 닫힘 · activeTone pack:fam-gyeongsang-mom · 기본 tone 설정(coach) 그대로',
             after['stored'] == json.dumps('fam-gyeongsang-mom') and after['modal'] is False and after['tone'] == 'pack:fam-gyeongsang-mom' and after['toneSetting'] == 'coach', (after['stored'], after['tone'], after['toneSetting']))
        R.ok('B.14 「잔소리」 상단 배지 즉시 반영: 🎭 경상 엄마 · 사투리 글자 팩 · tone-now 경상 엄마 · 4말투 카드 active 0',
             '경상 엄마' in after['badge'] and '사투리 글자 팩' in after['badge'] and '경상 엄마' in after['toneNow'] and after['toneCardsActive'] == 0, after['badge'])
        R.ok('B.15 팩 문구로 교체: 4단계 모두 경상 사투리 문장 · {task} 자리에 현재 블록 제목 치환 · 모두 비어 있지 않음',
             len(after['stageTxts']) == 4 and all(len(t) > 8 for t in after['stageTxts']) and any('뭐하노' in t or '했제' in t or '했네' in t or '놔라' in t or '한데' in t or '있다' in t for t in after['stageTxts'])
             and '{task}' not in ''.join(after['stageTxts']) and '사고력' in after['big'], after['stageTxts'])
        R.ok('B.16 더 보기 버튼에 지금 사용 중 표시 · 토스트 안내', '지금 사용 중' in after['openTxt'] and '경상 엄마' in after['openTxt'] and '말투를 바꿨어요' in after['toast'], (after['openTxt'], after['toast']))
        pg.screenshot(path=str(SHOTS / 'v11-01-nag-pack-selected.png'))

        # 듣기 → 팩 목소리(ko-KR · beta-accent)
        pg.click('.stage-card[data-stage="start"] .tts-btn'); pg.wait_for_timeout(200)
        sp2 = pg.evaluate('window.__hbLastSpoken')
        R.ok('B.17 🔊 듣기 → tone pack:fam-gyeongsang-mom · lang ko-KR · voiceTag beta-accent · 문구 일치',
             sp2['tone'] == 'pack:fam-gyeongsang-mom' and sp2['lang'] == 'ko-KR' and sp2['voiceTag'] == 'beta-accent' and sp2['text'] == after['stageTxts'][1], sp2)

        # 새로고침 유지
        reload_ready(pg); open_nag(pg)
        rl = pg.evaluate("({pack: HB.selectedPackId(), tone: HB.activeTone().id, badge: (document.querySelector('#nagPackBadge') || {}).innerText || '', big: (document.querySelector('#nagBigMsg') || {}).textContent || '', active: document.querySelectorAll('.tone-card.active').length})")
        R.ok('B.18 새로고침 유지: hb:nagPack · 배지 · 문구 그대로 · 4말투 active 0',
             rl['pack'] == 'fam-gyeongsang-mom' and rl['tone'] == 'pack:fam-gyeongsang-mom' and '경상 엄마' in rl['badge'] and rl['active'] == 0 and rl['big'] == after['big'], rl)

        # 외국어 팩 선택 → 실제 잔소리 탭 4단계 일본어 + lang ja-JP
        open_sheet(pg); pg.click('.vp-tab[data-g="lang"]'); pg.wait_for_timeout(200)
        pg.click('.vp-card[data-pack="lang-jp"] .vp-pick'); pg.wait_for_timeout(500)
        jp = pg.evaluate("""() => ({ pack: HB.selectedPackId(), badge: (document.querySelector('#nagPackBadge') || {}).innerText || '',
          texts: [...document.querySelectorAll('.stage-text')].map(e => e.textContent), chip: document.querySelector('#nagPackBadge .vp-chip') ? document.querySelector('#nagPackBadge .vp-chip').textContent : '' })""")
        R.ok('B.19 외국어 팩(일본어) 선택 → 배지 🇯🇵 일본어 · 자연 목소리 · 4단계 일본어 문장 · {task}→算数',
             jp['pack'] == 'lang-jp' and '일본어' in jp['badge'] and '자연 목소리' in jp['chip'] and all(len(t) > 5 for t in jp['texts'])
             and any('算数' in t for t in jp['texts']) and '{task}' not in ''.join(jp['texts']), jp)
        pg.click('.stage-card[data-stage="start"] .tts-btn'); pg.wait_for_timeout(200)
        sp3 = pg.evaluate('window.__hbLastSpoken')
        R.ok('B.20 일본어 팩 🔊 듣기 → SpeechSynthesisUtterance.lang=ja-JP · tone pack:lang-jp · 문장에 算数',
             sp3['tone'] == 'pack:lang-jp' and sp3['lang'] == 'ja-JP' and '算数' in sp3['text'], sp3)
        pg.screenshot(path=str(SHOTS / 'v11-04-nag-jp.png'))

        # 기본 4말투로 되돌리기
        unlock(pg)
        pg.click('.tone-card[data-tone="coach"]'); pg.wait_for_timeout(450)
        back = pg.evaluate("({pack: HB.selectedPackId(), stored: localStorage.getItem('hb:nagPack'), tone: HB.activeTone().id, active: document.querySelectorAll('.tone-card.active').length, badge: !!document.querySelector('#nagPackBadge'), big: (document.querySelector('#nagBigMsg') || {}).textContent || ''})")
        R.ok('B.21 해제 후 기본 4말투(다정 코치) 클릭 → hb:nagPack 제거 · coach 복귀 · 배지 없음 · 원래 문구 복귀',
             back['pack'] is None and back['stored'] is None and back['tone'] == 'coach' and back['active'] == 1 and back['badge'] is False and '시간이에요' in back['big'], back)

        # 시트의 “기본 4말투 쓰기” 버튼으로 되돌리기
        open_sheet(pg); pg.click('.vp-card[data-pack="char-king"] .vp-pick'); pg.wait_for_timeout(450)
        R.ok('B.22 사극 임금님 팩 선택 (해제 상태)', pg.evaluate("HB.selectedPackId()") == 'char-king')
        open_sheet(pg); pg.click('#vpUseBase'); pg.wait_for_timeout(450)
        R.ok('B.23 시트 [기본 4말투 쓰기] → 팩 해제 · coach 복귀', pg.evaluate("HB.selectedPackId()") is None and pg.evaluate("HB.activeTone().id") == 'coach')

        # audioUrl 훅: 팩에 MP3 주소를 넣으면 TTS 대신 MP3 경로를 먼저 탄다
        hook = pg.evaluate("""() => {
          const V = HB.getVoicePacks(); const p = V.get('fam-seoul-mom'); const old = p.audioUrl;
          p.audioUrl = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAESsAACJWAAACABAAZGF0YQAAAAA=';
          const ok = HB.speak('테스트', 'pack:fam-seoul-mom', null);
          const out = { ok: ok, via: window.__hbLastSpoken.via, tone: window.__hbLastSpoken.tone };
          p.audioUrl = old;
          try { window.speechSynthesis.cancel(); } catch (e) {}
          return out;
        }""")
        pg.wait_for_timeout(200)
        R.ok('B.24 audioUrl 훅: 팩에 MP3 주소가 있으면 speak() 가 TTS보다 MP3(via=mp3/tts-fallback)를 먼저 시도', hook['via'] in ('mp3', 'tts-fallback') and hook['tone'] == 'pack:fam-seoul-mom', hook)

        R.ok('B.25 UI 흐름 콘솔/페이지 오류 0', len(errs_clean(errs)) == 0, errs_clean(errs)[:3])
        ctx.close()
    finally:
        br.close()


# ═════════════════════════════ C. 알람 배너 · 부모 녹음 우선 · native-alarm ═════════════════════════════
MOCK_NATIVE = """
window.__nativeCalls = []; window.__nativeItems = null;
window.Capacitor = {
  isNativePlatform: function () { return true; },
  Plugins: { HaruAlarm: {
    syncScheduleAlarms: function (o) { window.__nativeCalls.push(['sync', o && o.items ? o.items.length : 0]); window.__nativeItems = o ? o.items : null; return Promise.resolve({ scheduled: o && o.items ? o.items.length : 0, nextAt: Date.now() + 3600000, nextTitle: '수학 개념' }); },
    getPermissionStatus: function () { return Promise.resolve({ notifications: true, exactAlarm: true, batteryExempt: false, sdkInt: 33 }); },
    requestNotificationPermission: function () { return Promise.resolve({ notifications: true }); },
    openExactAlarmSettings: function () { return Promise.resolve({ exactAlarm: true }); },
    openBatteryOptimizationSettings: function () { return Promise.resolve({ batteryExempt: true }); },
    testAlarmNow: function (p) { window.__nativeCalls.push(['test', p && p.title]); return Promise.resolve(true); },
    saveVoiceClip: function () { return Promise.resolve(true); },
    deleteVoiceClip: function () { return Promise.resolve(true); }
  } }
};
"""


def sec_alarm(pw):
    br = launch(pw)
    try:
        # 1) 알람 배너에 팩 반영
        ctx, pg, errs = goto_clock(br)
        unlock(pg); open_nag(pg)
        pg.evaluate("HB.saveNagPack('fam-gyeongsang-mom'); HB.switchTab('nag');")
        pg.wait_for_timeout(350)
        al = pg.evaluate("""() => {
          const b = HB.getSched().find(x => x.title === '사고력·도형·복습 챌린지');
          HB.fireAlarm(b, 'start');
          const el = document.querySelector('#alarmBanner');
          return { show: el.classList.contains('show'), kicker: el.querySelector('.alarm-kicker') ? el.querySelector('.alarm-kicker').innerText : '', badge: el.querySelector('.alarm-badge') ? el.querySelector('.alarm-badge').textContent : '', text: el.querySelector('.alarm-text') ? el.querySelector('.alarm-text').textContent : '', last: window.__hbLastAlarm, spoken: window.__hbLastSpoken };
        }""")
        pg.wait_for_timeout(200)
        R.ok('C.01 알람 배너 즉시 반영: 배지 “🎭 52종 팩 · 사투리 글자 팩” · kicker 경상 엄마 + 단계 + 블록 제목',
             al['show'] and al['badge'] == '🎭 52종 팩 · 사투리 글자 팩' and '경상 엄마' in al['kicker'] and '①' not in al['kicker'] and '정각' in al['kicker'] and '사고력·도형·복습 챌린지' in al['kicker'], (al['badge'], al['kicker']))
        R.ok('C.02 알람 문구 = 팩 ② 정각 문장 · {task}→블록 제목 치환 · __hbLastAlarm.packId/voice 기록',
             al['text'] and '{task}' not in al['text'] and '사고력' in al['text'] and al['last']['stage'] == 'start' and al['last']['packId'] == 'fam-gyeongsang-mom' and al['last']['voice'] == 'pack:fam-gyeongsang-mom', al['text'])
        R.ok('C.03 알람 TTS 도 팩 목소리(pack:fam-gyeongsang-mom · ko-KR)', al['spoken']['tone'] == 'pack:fam-gyeongsang-mom' and al['spoken']['lang'] == 'ko-KR', al['spoken'])
        pg.screenshot(path=str(SHOTS / 'v11-03-alarm-banner.png'))

        # 2) 부모 목소리 녹음 우선 (팩 키)
        key = 'pack:fam-gyeongsang-mom|math|start'
        pg.evaluate("""async (key) => {
          await new Promise((res, rej) => {
            const req = indexedDB.open('haru-block-media', 1);
            req.onupgradeneeded = () => { try { req.result.createObjectStore('rec'); } catch (e) {} };
            req.onsuccess = () => { const db = req.result; const tx = db.transaction('rec', 'readwrite');
              tx.objectStore('rec').put(new Blob([new Uint8Array([1,2,3,4])], { type: 'audio/webm' }), key);
              tx.oncomplete = () => { db.close(); res(true); }; tx.onerror = () => { db.close(); rej(tx.error); }; };
            req.onerror = () => rej(req.error);
          });
          localStorage.setItem('hb:recs:v1', JSON.stringify({ [key]: { sec: 2, at: Date.now() } }));
        }""", key)
        reload_ready(pg)
        pg.evaluate("HB.switchTab('nag');")
        pg.wait_for_timeout(300)
        rec = pg.evaluate("""() => {
          window.__hbLastRecPlayed = null; window.__hbLastSpoken = { at: 0 };
          const b = HB.getSched().find(x => x.title === '사고력·도형·복습 챌린지');
          HB.fireAlarm(b, 'start');
          return { recKey: window.__hbLastRecPlayed };
        }""")
        pg.wait_for_timeout(450)
        rec2 = pg.evaluate("({recKey: window.__hbLastRecPlayed, spokenAt: (window.__hbLastSpoken || {}).at || 0, recBtn: (document.querySelector('.stage-card[data-stage=\"start\"] .rec-btn') || {}).className || ''})")
        R.ok('C.04 부모 목소리 녹음(팩 키)이 있으면 알람은 녹음 재생 우선 · TTS 호출 안 함 · 단계 카드 녹음 버튼 has',
             rec2['recKey'] == key and rec2['spokenAt'] == 0 and 'has' in rec2['recBtn'], rec2)

        # 3) 기본 말투 녹음 우선 규칙도 그대로
        ctx.close()
        ctx, pg, errs2 = goto_clock(br)
        key0 = 'coach|math|start'
        pg.evaluate("""async (key) => {
          await new Promise((res, rej) => { const req = indexedDB.open('haru-block-media', 1);
            req.onupgradeneeded = () => { try { req.result.createObjectStore('rec'); } catch (e) {} };
            req.onsuccess = () => { const db = req.result; const tx = db.transaction('rec', 'readwrite');
              tx.objectStore('rec').put(new Blob([new Uint8Array([1,2,3])], { type: 'audio/webm' }), key);
              tx.oncomplete = () => { db.close(); res(true); }; tx.onerror = () => { db.close(); rej(tx.error); }; };
            req.onerror = () => rej(req.error);
          });
          localStorage.setItem('hb:recs:v1', JSON.stringify({ [key]: { sec: 1, at: Date.now() } }));
        }""", key0)
        reload_ready(pg)
        pg.evaluate("""() => { window.__hbLastRecPlayed = null; window.__hbLastSpoken = { at: 0 };
          const b = HB.getSched().find(x => x.title === '사고력·도형·복습 챌린지'); HB.fireAlarm(b, 'start'); }""")
        pg.wait_for_timeout(450)
        rec3 = pg.evaluate("({recKey: window.__hbLastRecPlayed, spokenAt: (window.__hbLastSpoken || {}).at || 0})")
        R.ok('C.05 기본 말투에서도 부모 녹음(coach|math|start) 우선 규칙 유지', rec3['recKey'] == key0 and rec3['spokenAt'] == 0, rec3)
        R.ok('C.06 알람 그룹 콘솔 오류 0', len(errs_clean(errs)) == 0 and len(errs_clean(errs2)) == 0, (errs_clean(errs) + errs_clean(errs2))[:3])
        ctx.close()

        # 4) 모의 네이티브: native-alarm.js 가 팩 문구·메타를 alarm items 에 반영
        ctx, pg, errs3 = goto_clock(br, init_script=MOCK_NATIVE)
        pg.wait_for_function("window.HaruNativeAlarm && window.HaruNativeAlarm.available === true", timeout=8000)
        pg.wait_for_timeout(800)
        init_calls = pg.evaluate("window.__nativeCalls.length")
        nat = pg.evaluate("""async () => {
          HB.saveNagPack('fam-gyeongsang-mom');
          await window.HaruNativeAlarm.syncNow(true);
          const items = window.__nativeItems || [];
          const start = items.filter(i => /\\|start\\|/.test(i.id));
          const before = items.filter(i => /\\|before\\|/.test(i.id));
          const end = items.filter(i => /\\|end\\|/.test(i.id));
          const mathStart = start.find(i => i.title.indexOf('수학') >= 0 || i.title.indexOf('연산') >= 0) || start[0];
          return { n: items.length, startN: start.length, beforeN: before.length, endN: end.length, sample: mathStart,
                   fieldsOk: start.concat(before, end).every(i => ('id' in i) && ('slotKey' in i) && ('triggerAtMs' in i) && ('title' in i) && ('body' in i) && ('voiceKey' in i) && ('nagText' in i)),
                   noPlaceholder: items.every(i => String(i.body).indexOf('{task}') < 0 && String(i.nagText).indexOf('{task}') < 0),
                   packs: [...new Set(items.map(i => i.packId))], voices: [...new Set(items.map(i => i.voice))],
                   labels: [...new Set(items.map(i => i.label))], langs: [...new Set(items.map(i => i.lang))], chips: [...new Set(items.map(i => i.voiceChip))] };
        }""")
        s = nat['sample'] or {}
        R.ok('C.07 모의 네이티브: 64개 알람 items · 기존 필드(id·slotKey·triggerAtMs·title·body·voiceKey·nagText) 그대로',
             nat['n'] == 64 and nat['startN'] > 0 and nat['beforeN'] > 0 and nat['endN'] > 0 and nat['fieldsOk'], (nat['n'], nat['startN'], nat['beforeN'], nat['endN'], nat['fieldsOk']))
        R.ok('C.08 알람 item 에 팩 반영: packId=fam-gyeongsang-mom · voice=pack:fam-gyeongsang-mom · lang ko-KR · voiceChip 사투리 글자 팩',
             nat['packs'] == ['fam-gyeongsang-mom'] and nat['voices'] == ['pack:fam-gyeongsang-mom'] and nat['langs'] == ['ko-KR'] and nat['chips'] == ['사투리 글자 팩'], (nat['packs'], nat['voices'], nat['langs'], nat['chips']))
        R.ok('C.09 item.label 단계 이름(5분 전 예고·정각 출동·완료 칭찬) · body/nagText 는 팩 단계 문장({task} 치환 완료)',
             set(nat['labels']) == {'5분 전 예고', '정각 출동', '완료 칭찬'} and nat['noPlaceholder'] and s.get('body') and '{task}' not in s.get('body', '') and s.get('nagText') == s.get('body'), (nat['labels'], s.get('body')))
        R.ok('C.10 팩 ② 정각 알람 body 에 블록 제목 치환 반영 (수학 블록 → “수학” 포함)', '수학' in s.get('body', '') or '연산' in s.get('body', ''), s.get('body'))

        # 녹음 키가 있으면 item.voiceKey = 팩 키
        rk = pg.evaluate("""async () => {
          const key = 'pack:fam-gyeongsang-mom|math|start';
          localStorage.setItem('hb:recs:v1', JSON.stringify({ [key]: { sec: 2, at: 1 } }));
          await window.HaruNativeAlarm.syncNow(true);
          const items = window.__nativeItems || [];
          const hit = items.find(i => i.voiceKey === key);
          return { any: !!hit, voiceKey: hit ? hit.voiceKey : '', allStart: items.filter(i => /\\|start\\|/.test(i.id) && i.voiceKey).length };
        }""")
        R.ok('C.11 부모 녹음이 있는 (팩·상황·단계) 알람 item.voiceKey = 녹음 키', rk['any'] and rk['allStart'] > 0, rk)

        # 다른 팩(일본어)으로 바꾸면 items lang·문구 갱신
        nat2 = pg.evaluate("""async () => {
          HB.saveNagPack('lang-jp');
          await window.HaruNativeAlarm.syncNow(true);
          const items = window.__nativeItems || [];
          const st = items.filter(i => /\\|start\\|/.test(i.id));
          return { packs: [...new Set(items.map(i => i.packId))], langs: [...new Set(items.map(i => i.lang))], voices: [...new Set(items.map(i => i.voice))],
                   jp: st.filter(i => i.body.indexOf('算数') >= 0).length, noPh: items.every(i => i.body.indexOf('{task}') < 0),
                   sample: st.length ? st[0].body : '', calls: window.__nativeCalls.length };
        }""")
        R.ok('C.12 일본어 팩으로 바꾸면 items.lang=ja-JP · voice=pack:lang-jp · 정각 문장에 算数 · {task} 0',
             nat2['packs'] == ['lang-jp'] and nat2['langs'] == ['ja-JP'] and nat2['voices'] == ['pack:lang-jp'] and nat2['jp'] > 0 and nat2['noPh'], nat2)

        # 기본 말투로 되돌리면 기존 규칙 그대로
        nat3 = pg.evaluate("""async () => {
          HB.saveNagPack(null);
          await window.HaruNativeAlarm.syncNow(true);
          const items = window.__nativeItems || [];
          return { packs: [...new Set(items.map(i => i.packId))], voices: [...new Set(items.map(i => i.voice))], langs: [...new Set(items.map(i => i.lang))], anyEmpty: items.some(i => !i.body), sample: items.filter(i => /\\|start\\|/.test(i.id))[0].body };
        }""")
        R.ok('C.13 기본 4말투로 되돌리면 items: packId "" · voice coach · ko-KR · 기존 phrases.js 문구 복귀',
             nat3['packs'] == [''] and nat3['voices'] == ['coach'] and nat3['langs'] == ['ko-KR'] and not nat3['anyEmpty'], nat3)
        sw2 = pg.evaluate("async () => { try { const rs = await navigator.serviceWorker.getRegistrations(); return rs.length; } catch (e) { return -1; } }")
        R.ok('C.14 모의 네이티브: 서비스워커 등록 건너뜀 · 콘솔 오류 0', sw2 == 0 and len(errs_clean(errs3)) == 0, (sw2, errs_clean(errs3)[:2]))
        ctx.close()
    finally:
        br.close()


# ═════════════════════════════ D. 반응형 · 스크린샷 ═════════════════════════════
def sec_responsive(pw):
    br = launch(pw)
    try:
        for (w, h) in [(390, 844), (320, 568)]:
            tag = '%dx%d' % (w, h)
            ctx, pg, errs = goto_clock(br, w=w, hh=h)
            unlock(pg); open_nag(pg)
            pg.evaluate("HB.saveNagPack('char-little-sister'); HB.switchTab('nag');"); pg.wait_for_timeout(400)
            g1 = pg.evaluate("""() => {
              const r = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { l: Math.round(b.left), r: Math.round(b.right), h: Math.round(b.height) }; };
              const over = [...document.querySelectorAll('#panel-nag button, #panel-nag .vp-now-badge, #panel-nag .card')].filter(e => !e.closest('.cat-scroll') && !e.closest('.vp-tabs')).filter(e => { const b = e.getBoundingClientRect(); return b.right > innerWidth + 1 || b.left < -1; }).map(e => e.className || e.id);
              return { sw: document.documentElement.scrollWidth, bw: document.body.scrollWidth, open: r('#nagPackOpen'), badge: r('#nagPackBadge'), over: over.slice(0, 4) };
            }""")
            R.ok('D.%s 잔소리 탭(막내 여동생 선택): 가로 넘침 0 · 배지·더 보기 버튼 화면 안 · 삐져나온 요소 0' % tag,
                 g1['sw'] == w and g1['bw'] <= w and g1['open']['r'] <= w and g1['open']['l'] >= 0 and g1['badge']['r'] <= w and g1['over'] == [], g1)
            if w == 390:
                pg.screenshot(path=str(SHOTS / 'v11-01b-nag-little.png'))
            open_sheet(pg)
            g2 = pg.evaluate("""() => {
              const sh = document.querySelector('#modalRoot .sheet'); const b = sh.getBoundingClientRect();
              const bad = [...sh.querySelectorAll('button, input, .vp-card, .vp-tab, .vp-chip, .vp-lang, .vp-actions .btn')].filter(e => !e.closest('.vp-tabs') && !e.closest('.cat-scroll')).filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1; }).map(e => e.className || e.tagName);
              const first = sh.querySelector('.vp-card'); const fb = first ? first.getBoundingClientRect() : null;
              const btns = [...sh.querySelectorAll('.vp-card:first-child .vp-actions .btn')].map(x => Math.round(x.getBoundingClientRect().height));
              return { sw: document.documentElement.scrollWidth, bw: document.body.scrollWidth, sheet: Math.round(b.width), sheetR: Math.round(b.right), bad: bad.slice(0, 5), cardW: fb ? Math.round(fb.width) : 0, cardR: fb ? Math.round(fb.right) : 0, btns: btns };
            }""")
            R.ok('D.%s 말투 팩 시트: 가로 넘침 0 · 카드/탭/버튼 화면 안 · 버튼 높이 44+' % tag,
                 g2['sw'] == w and g2['bw'] <= w and g2['sheetR'] <= w and g2['bad'] == [] and g2['cardR'] <= w and all(x >= 44 for x in g2['btns']) and len(g2['btns']) == 2, g2)
            if w == 390:
                pg.screenshot(path=str(SHOTS / 'v11-02-pack-sheet-390.png'))
                pg.click('.vp-tab[data-g="lang"]'); pg.wait_for_timeout(250)
                pg.screenshot(path=str(SHOTS / 'v11-02b-pack-sheet-lang-390.png'))
            else:
                pg.click('.vp-tab[data-g="family"]'); pg.wait_for_timeout(250)
                pg.screenshot(path=str(SHOTS / 'v11-05-pack-sheet-320.png'))
            g3 = pg.evaluate("({sw: document.documentElement.scrollWidth, err: 0})")
            R.ok('D.%s 시트 필터 후에도 가로 넘침 0 · 콘솔 오류 0' % tag, g3['sw'] == w and len(errs_clean(errs)) == 0, (g3, errs_clean(errs)[:2]))
            ctx.close()
    finally:
        br.close()


with sync_playwright() as pw:
    sec_static(pw); sec_data(pw); sec_ui(pw); sec_alarm(pw); sec_responsive(pw)

p, t = R.summary()
with open(HERE / 'results-v11-features.json', 'w', encoding='utf-8') as f:
    json.dump({'pass': p, 'total': t, 'results': R.results, 'errors': R.errors}, f, ensure_ascii=False, indent=1)
httpd.shutdown()
