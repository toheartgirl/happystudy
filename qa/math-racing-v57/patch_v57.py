#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v56 → v57 패치.
  · 홈: 🛠️ 피트 스톱 · 🏁 연습 게임 카드 버튼 2개 (레이스 시작 아래 2열)
  · 🛠️ 피트 스톱: 4단계 정비 미션(타이어 교체 → 주유/배터리 → 윙/에어로 조정 → 출발 체크)
      현재 단원·난이도(CFG.kind/level) 문제 4개 · 피트 테마 5종(CFG.pitTheme) · 타이머 · 최고 기록(mdr_pit_best)
  · 🏁 연습 게임: 연습 트랙 7종(HD 경기장 배경 고정) · 무제한(시간 ∞) · 오답 힌트→해설 토스트 · 연습 끝내기
  · 🎬 타이틀 라이브 영상(hd/videos/title-live.mp4) + 오프라인/미니앱/실패 시 title-circuit.webp 폴백
  · MG_VER v57 · sw.js CACHE math-racing-v57
"""
import io, sys

R = '/workspace/work/tmp-mr-v50/math-racing/'
idx_p = R + 'index.html'
sw_p = R + 'sw.js'

s = io.open(idx_p, encoding='utf-8').read()
done = []

def rep(old, new, cnt=1, tag=''):
    global s
    c = s.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:140])
    s = s.replace(old, new, cnt)
    done.append(tag)

# ---------------------------------------------------------------- 1) CSS
CSS = r'''
/* ================================================================
   v57: 타이틀 라이브 영상 · 홈 피트 스톱/연습 게임 카드 · 피트 스톱 모드 · 연습 게임
   ================================================================ */
.tsVid{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 0;display:block;opacity:0;transition:opacity .4s ease;pointer-events:none}
.tsVid.on{opacity:1}

/* ---------- 홈: 🛠️ 피트 스톱 · 🏁 연습 게임 카드 ---------- */
.modeRow{display:grid;grid-template-columns:1fr 1fr;gap:8px;width:100%}
.modeCard{position:relative;display:flex;align-items:center;gap:8px;min-height:52px;padding:7px 9px;border-radius:16px;border:1px solid rgba(255,255,255,.18);color:#eefcff;text-align:left;cursor:pointer;font-family:inherit;-webkit-tap-highlight-color:transparent;box-shadow:0 4px 14px rgba(0,0,0,.30),inset 0 1px 0 rgba(255,255,255,.16);transition:transform .08s}
.modeCard:active{transform:scale(.98)}
.modeCard .mcIc{font-size:21px;line-height:1;flex:none;filter:drop-shadow(0 2px 4px rgba(0,0,0,.42))}
.modeCard .mcT{display:flex;flex-direction:column;gap:1px;min-width:0;line-height:1.15}
.modeCard .mcT b{font-size:14px;font-weight:900;letter-spacing:-.3px;white-space:nowrap}
.modeCard .mcT i{font-style:normal;font-size:9.5px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.modeCard.pit{background:linear-gradient(150deg,#5a3112 0%,#7a2a1c 58%,#3d1730 100%);border-color:rgba(255,196,110,.42)}
.modeCard.pit .mcT b{color:#fff3dc}
.modeCard.pit .mcT i{color:#ffd9a0}
.modeCard.prac{background:linear-gradient(150deg,#0d4a52 0%,#0f5a3c 58%,#12305e 100%);border-color:rgba(110,255,210,.40)}
.modeCard.prac .mcT b{color:#eafff7}
.modeCard.prac .mcT i{color:#a9ffe0}

/* ---------- 🏁 연습 게임 트랙 선택 시트 ---------- */
#pracSheet{z-index:46}
.pCard .vOpen{min-height:62px}
.vPrev{color:#d9f6ff;background:rgba(38,231,255,.12);border-color:rgba(38,231,255,.42)}
.pGo{color:#04241a;background:linear-gradient(180deg,#8ff7d0,#2ad39a);border-color:transparent}

/* ---------- 연습 주행 HUD: 연습 끝내기 · 오답 힌트/해설 토스트 ---------- */
#pracEnd{display:none;align-items:center;gap:4px;min-height:44px;padding:0 10px;border-radius:11px;font-size:10.5px;font-weight:900;letter-spacing:-.2px;color:#04121a;background:linear-gradient(180deg,#8ff7d0,#22c78a);border:1px solid rgba(255,255,255,.35);white-space:nowrap;flex:none;pointer-events:auto}
body.prac #pracEnd{display:inline-flex}
body.prac #hBonus{display:none}
body.prac #lapChip{display:inline-flex}
#pracToast{display:none;flex-direction:column;gap:4px;margin:0 2px 4px;padding:7px 10px;border-radius:13px;background:rgba(12,7,26,.93);border:1px solid rgba(255,201,60,.5);box-shadow:0 6px 18px rgba(0,0,0,.4);pointer-events:none}
body.prac #pracToast.on{display:flex}
#pracToast .ptL{font-size:11.5px;line-height:1.42;font-weight:800;color:#fff1d6;word-break:keep-all;overflow-wrap:anywhere}
#pracToast #ptL1{display:block}
#pracToast #ptL2{display:none}
#pracToast #ptL1.in{animation:ptIn .22s ease-out}
#pracToast #ptL2.in{display:block;animation:ptIn .22s ease-out}
#pracToast .ptL .ptTag{display:inline-block;margin-right:5px;padding:1px 6px;border-radius:6px;font-size:9.5px;font-weight:900;letter-spacing:.2px;color:#2a1400;background:linear-gradient(180deg,#ffd257,#ffa42a);vertical-align:1px}
#pracToast #ptL2{color:#eafff7}
#pracToast #ptL2 .ptTag{color:#04241a;background:linear-gradient(180deg,#8ff7d0,#2ad39a)}
@keyframes ptIn{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}

/* ---------- 🛠️ 피트 스톱 (4단계 정비 챌린지) ---------- */
#pitGame{position:fixed;inset:var(--adH) 0 0 0;z-index:80;display:none;flex-direction:column;overflow:hidden;background:#080512;color:#fff}
#pitGame.on{display:flex}
.pgBg{position:absolute;inset:0;z-index:0;overflow:hidden;background:#0a0716}
.pgBg img,.pgBg video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.pgBg video{z-index:1}
.pgShade{position:absolute;inset:0;z-index:2;pointer-events:none;background:linear-gradient(180deg,rgba(5,3,12,.86) 0%,rgba(5,3,12,.56) 22%,rgba(5,3,12,.68) 52%,rgba(5,3,12,.92) 100%)}
.pgWrap{position:relative;z-index:3;flex:1 1 auto;min-height:0;display:flex;flex-direction:column;gap:7px;padding:calc(8px + env(safe-area-inset-top)) 12px calc(10px + env(safe-area-inset-bottom));overflow-y:auto;overscroll-behavior:contain}
.pgTop{display:flex;align-items:center;gap:8px;flex:none}
.pgBack{flex:none;width:44px;height:44px;border-radius:13px;font-size:18px;font-weight:900;color:#fff;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.24)}
.pgBack:active{transform:scale(.95)}
.pgTitle{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;line-height:1.15}
.pgTitle b{font-size:16px;font-weight:900;letter-spacing:-.3px;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-shadow:0 2px 6px rgba(0,0,0,.7)}
.pgTitle i{font-style:normal;font-size:10px;font-weight:800;color:#ffd9a0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pgStats{flex:none;display:flex;flex-direction:column;align-items:flex-end;gap:1px}
.pgTime{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:17px;font-weight:800;letter-spacing:-.5px;color:#fff;line-height:1.05;text-shadow:0 1px 5px rgba(0,0,0,.8)}
.pgBest{font-size:10px;font-weight:800;color:#ffe08a;white-space:nowrap;text-shadow:0 1px 4px rgba(0,0,0,.8)}
.pgThemes{flex:none;display:flex;gap:5px;overflow-x:auto;padding-bottom:2px;-webkit-overflow-scrolling:touch;scrollbar-width:none}
.pgThemes::-webkit-scrollbar{display:none}
.pgTh{flex:none;min-height:44px;padding:0 12px;border-radius:12px;font-size:11.5px;font-weight:900;letter-spacing:-.2px;white-space:nowrap;color:#f1ecff;background:rgba(10,6,22,.72);border:1px solid rgba(255,255,255,.24)}
.pgTh.on{color:#2a1400;background:linear-gradient(180deg,#ffd257,#ff9a1f);border-color:transparent;box-shadow:0 3px 10px rgba(255,180,40,.32)}
.pgStages{flex:none;display:grid;grid-template-columns:repeat(4,1fr);gap:5px}
.pgSt{display:flex;flex-direction:column;align-items:center;gap:2px;min-width:0;padding:5px 3px;border-radius:11px;background:rgba(10,6,22,.72);border:1px solid rgba(255,255,255,.18);text-align:center}
.pgSt .pgStIc{width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:13px;font-style:normal;background:rgba(255,255,255,.12)}
.pgSt b{font-size:9.5px;font-weight:800;letter-spacing:-.2px;line-height:1.15;color:#e4def6;word-break:keep-all}
.pgSt.on{border-color:rgba(255,201,60,.80);background:rgba(64,38,10,.82)}
.pgSt.on .pgStIc{background:linear-gradient(180deg,#ffd257,#ff9a1f);color:#2a1400}
.pgSt.on b{color:#fff3dc}
.pgSt.done{border-color:rgba(77,240,173,.75);background:rgba(8,52,40,.78)}
.pgSt.done .pgStIc{background:linear-gradient(180deg,#8ff7d0,#22c78a);color:#04241a;font-weight:900}
.pgSt.done b{color:#c9ffe9}
.pgGauge{position:relative;flex:none;height:20px;border-radius:999px;overflow:hidden;background:rgba(10,6,22,.78);border:1px solid rgba(255,255,255,.22)}
.pgGauge i{position:absolute;left:0;top:0;bottom:0;width:0;background:linear-gradient(90deg,#2ad39a,#8ff7d0);transition:width .45s cubic-bezier(.2,.9,.2,1)}
.pgGauge b{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:10.5px;font-weight:900;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.8)}
.pgCard{flex:none;display:flex;flex-direction:column;gap:8px;padding:12px;border-radius:18px;background:rgba(9,5,20,.88);border:1px solid rgba(255,255,255,.18);box-shadow:0 8px 24px rgba(0,0,0,.4)}
.pgCard.done{border-color:rgba(77,240,173,.7)}
.pgCard.shake{animation:pgShake .32s}
@keyframes pgShake{0%,100%{transform:none}25%{transform:translateX(-6px)}55%{transform:translateX(5px)}80%{transform:translateX(-3px)}}
.pgStep{font-size:11.5px;font-weight:900;letter-spacing:-.2px;color:#ffd9a0;text-align:center;line-height:1.35}
#pitExpr{font-size:34px;font-weight:900;text-align:center;color:#fff;letter-spacing:-.5px;min-height:42px;display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:4px;white-space:normal}
#pitExpr.wordq{font-size:17px;line-height:1.35}
.pgChoices{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.pgChoices .ans{min-width:0;min-height:54px;padding:4px 4px}
.pgToast{display:none;white-space:pre-line;font-size:11.5px;line-height:1.5;font-weight:800;color:#fff1d6;padding:8px 10px;border-radius:12px;background:rgba(255,201,60,.12);border:1px solid rgba(255,201,60,.46);word-break:keep-all;overflow-wrap:anywhere}
.pgToast.on{display:block}
.pgToast.ok{color:#d6ffef;background:rgba(77,240,173,.14);border-color:rgba(77,240,173,.55)}
.pgDone{position:absolute;inset:0;z-index:5;display:none;align-items:center;justify-content:center;padding:18px;background:rgba(4,2,10,.82);overflow-y:auto}
.pgDone.on{display:flex}
.pgDoneCard{width:100%;max-width:340px;text-align:center;padding:18px 16px 16px;border-radius:22px;background:linear-gradient(180deg,#1a1036,#0c0620);border:1px solid rgba(110,255,210,.5);box-shadow:0 18px 50px rgba(0,0,0,.6)}
.pgGoLamp{font-size:42px;line-height:1;animation:pgLamp 1s ease-in-out infinite alternate}
@keyframes pgLamp{from{transform:scale(.94);filter:drop-shadow(0 0 6px rgba(90,255,160,.6))}to{transform:scale(1.08);filter:drop-shadow(0 0 22px rgba(90,255,160,.95))}}
.pgDoneCard h3{margin:6px 0 2px;font-family:'Black Han Sans','Pretendard',sans-serif;font-size:24px;font-weight:400;color:#8ff7d0;letter-spacing:-.5px}
.pgDoneTime{margin:2px 0 0;color:#fff}
.pgDoneTime b{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:40px;font-weight:800;letter-spacing:-1.5px}
.pgDoneTime i{font-style:normal;font-size:16px;font-weight:900;margin-left:2px;color:#c9ffe9}
.pgDoneBest{margin:2px 0 0;font-size:12px;font-weight:900;color:#ffe08a}
.pgDoneMeta{margin:4px 0 12px;font-size:10.5px;font-weight:700;color:#c3bcda}
.pgDoneBtns{display:flex;flex-direction:column;gap:8px}
.pgDoneBtns .big,.pgDoneBtns .ghost{width:100%;min-height:48px;margin-top:0}
'''
rep('\n</style>\n</head>\n<body data-screen="title">', '\n' + CSS + '</style>\n</head>\n<body data-screen="title">', 1, 'css')

# ---------------------------------------------------------------- 2) 타이틀 라이브 영상 HTML
rep('''    <div class="tsArtIn">
      <img src="title-circuit.webp" alt="" decoding="async">
      <canvas id="tsLed"></canvas>
    </div>''',
'''    <div class="tsArtIn">
      <img src="title-circuit.webp" alt="" decoding="async">
      <video id="tsVid" class="tsVid" muted loop playsinline preload="none" poster="title-circuit.webp" aria-hidden="true" tabindex="-1"></video>
      <canvas id="tsLed"></canvas>
    </div>''', 1, 'title-html')

# ---------------------------------------------------------------- 3) 홈 모드 버튼 2개
rep('''    <button type="button" class="raceBtn" id="startBtn"><span class="flag">🏁</span><span id="startLbl">RACE START</span></button>
    <button type="button" class="setupBtn" id="garageBtn">''',
'''    <button type="button" class="raceBtn" id="startBtn"><span class="flag">🏁</span><span id="startLbl">RACE START</span></button>
    <div class="modeRow" id="modeRow" role="group" aria-label="Pit Stop & Practice">
      <button type="button" class="modeCard pit" id="pitBtn" aria-label="피트 스톱 정비 챌린지">
        <span class="mcIc" aria-hidden="true">🛠️</span>
        <span class="mcT"><b id="pitBtnLb">피트 스톱</b><i id="pitBtnSub">4단계 정비 미션</i></span>
      </button>
      <button type="button" class="modeCard prac" id="pracBtn" aria-label="연습 게임 무제한 연습 주행">
        <span class="mcIc" aria-hidden="true">🏁</span>
        <span class="mcT"><b id="pracBtnLb">연습 게임</b><i id="pracBtnSub">무제한 · 힌트 해설</i></span>
      </button>
    </div>
    <button type="button" class="setupBtn" id="garageBtn">''', 1, 'home-buttons')

# ---------------------------------------------------------------- 4) 주행 HUD: 연습 끝내기 버튼
rep('''    <button id="camBtn" aria-label="시점 전환"><span aria-hidden="true">📷</span></button>''',
'''    <button id="pracEnd" type="button" aria-label="연습 끝내기"><span aria-hidden="true">🏁</span><b id="pracEndLb">연습 끝내기</b></button>
    <button id="camBtn" aria-label="시점 전환"><span aria-hidden="true">📷</span></button>''', 1, 'prac-end-btn')

# ---------------------------------------------------------------- 5) 연습 오답 토스트 (#ansPanel 안)
rep('''  <div id="qState">Tap the answer before the gate!</div>
  <div id="choices"></div>''',
'''  <div id="pracToast" role="status" aria-live="polite" aria-hidden="true"><div class="ptL" id="ptL1"></div><div class="ptL" id="ptL2"></div></div>
  <div id="qState">Tap the answer before the gate!</div>
  <div id="choices"></div>''', 1, 'prac-toast-html')

# ---------------------------------------------------------------- 6) 연습 트랙 시트 + 피트 스톱 화면 HTML
V57HTML = r'''
<!-- v57: 🏁 연습 게임 — 연습 트랙 7종 선택 시트 -->
<div class="sheet" id="pracSheet" role="dialog" aria-modal="true" aria-label="연습 게임 트랙 선택" aria-hidden="true">
  <div class="sheetBg" data-close="pracSheet"></div>
  <div class="sheetCard thCard">
    <div class="sheetGrip"></div>
    <div class="shHead">
      <h3 id="pracSheetTitle">🏁 연습 게임 — 트랙 고르기</h3>
      <button type="button" class="shX" id="pracClose" aria-label="닫기">✕</button>
    </div>
    <div class="shBody">
      <p class="thSub" id="pracSub">시간 압박 없이 원하는 트랙에서 마음껏 달려요. 틀리면 바로 힌트와 해설이 나와요.</p>
      <div class="thNow" id="pracNow"><span aria-hidden="true">📚</span><span id="pracNowTxt"></span></div>
      <div class="thMini" id="pracMini" role="status"><span id="pracMiniTx"></span><br><a id="pracMiniLink" href="https://toheartgirl.github.io/happystudy/math-racing/?prac=1" target="_blank" rel="noopener">🌐 브라우저에서 연습하기</a></div>
      <div class="thList" id="pracList"></div>
    </div>
  </div>
</div>

<!-- v57: 🛠️ 피트 스톱 — 4단계 정비 챌린지 (타이어 교체 → 주유/배터리 → 윙/에어로 조정 → 출발 체크) -->
<div id="pitGame" role="dialog" aria-modal="true" aria-label="피트 스톱" aria-hidden="true">
  <div class="pgBg" aria-hidden="true">
    <img id="pgPoster" alt="" decoding="async">
    <video id="pgVideo" muted loop playsinline preload="none"></video>
  </div>
  <div class="pgShade" aria-hidden="true"></div>
  <div class="pgWrap">
    <div class="pgTop">
      <button type="button" class="pgBack" id="pitClose" aria-label="돌아가기">←</button>
      <div class="pgTitle"><b id="pitTitle">🛠️ 피트 스톱</b><i id="pitSub">4단계 정비 챌린지</i></div>
      <div class="pgStats"><span class="pgTime" id="pitTime">0.0s</span><span class="pgBest" id="pitBest">🏆 —</span></div>
    </div>
    <div class="pgThemes" id="pitThemes" role="group" aria-label="피트 테마"></div>
    <div class="pgStages" id="pitStages"></div>
    <div class="pgGauge" id="pitGauge"><i id="pitGaugeFill"></i><b id="pitGaugeTxt">0 / 4</b></div>
    <div class="pgCard" id="pitCard">
      <div class="pgStep" id="pitStep"></div>
      <div class="pgExpr" id="pitExpr"></div>
      <div class="pgChoices" id="pitChoices"></div>
      <div class="pgToast" id="pitToast" role="status" aria-live="polite"></div>
    </div>
  </div>
  <div class="pgDone" id="pitDone" aria-hidden="true">
    <div class="pgDoneCard">
      <div class="pgGoLamp" aria-hidden="true">🟢</div>
      <h3 id="pitDoneT">출발 신호!</h3>
      <p class="pgDoneTime"><b id="pitDoneTime">0.0</b><i>s</i></p>
      <p class="pgDoneBest" id="pitDoneBest">🏆 최고 피트 기록</p>
      <p class="pgDoneMeta" id="pitDoneMeta"></p>
      <div class="pgDoneBtns">
        <button type="button" class="big" id="pitAgain">🔁 다시 도전</button>
        <button type="button" class="ghost" id="pitHome">🏠 홈으로</button>
      </div>
    </div>
  </div>
</div>

'''
rep('''<div id="result" class="screen">
  <div class="rcard">''', V57HTML + '''<div id="result" class="screen">
  <div class="rcard">''', 1, 'prac-pit-html')

# ---------------------------------------------------------------- 7) DICT
DICT = r'''  /* ---------- v57: 홈 피트 스톱 · 연습 게임 · 피트 스톱 모드 · 타이틀 라이브 ---------- */
  btn_pit:['PIT STOP','피트 스톱'],
  btn_pit_sub:['4-stage pit mission','4단계 정비 미션'],
  btn_prac:['PRACTICE','연습 게임'],
  btn_prac_sub:['No limit · hints','무제한 · 힌트 해설'],
  hud_time_prac:['TIME ∞','시간 ∞'],
  prac_end:['End practice','연습 끝내기'],
  prac_scene:['🏁 Practice · {1}','🏁 연습 · {1}'],
  prac_sheet_title:['🏁 Practice Game — Pick a Track','🏁 연습 게임 — 트랙 고르기'],
  prac_sheet_sub:['No time pressure. Wrong answers show hints and explanations right away.','시간 압박 없이 원하는 트랙에서 마음껏 달려요. 틀리면 바로 힌트와 해설이 나와요.'],
  prac_now:['Unit: {1} · {2}','연습 단원: {1} · {2}'],
  prac_go_badge:['▶ Start','▶ 연습 시작'],
  prac_go_aria:['Start practice on the {1} track','{1} 트랙으로 연습 시작'],
  prac_preview:['🎬 Video','🎬 영상'],
  prac_preview_aria:['Preview the {1} track video','{1} 트랙 영상 미리보기'],
  prac_mini_note:['Videos can’t be packed inside a Pickle mini-app — the track still runs on its HD stadium image. Open the web app to watch the videos.','피클 미니앱에는 영상을 담을 수 없어요 — 연습은 HD 경기장 배경으로 그대로 되고, 영상은 웹 앱에서 볼 수 있어요.'],
  prac_mini_link:['🌐 Open practice in the browser','🌐 브라우저에서 연습하기'],
  prac_t_step1:['Hint','힌트'],
  prac_t_step2:['Explanation','해설'],
  prac_t_wrong:['{1} is not the answer. Take it step by step.','{1}은(는) 오답이에요. 천천히 다시 계산해 봐요.'],
  prac_t_nowhy:['Try the calculation once more, step by step.','한 단계씩 천천히 다시 계산해 보세요.'],
  flt_prac_wrong:['No penalty — take your time','벌점 없음 · 천천히 해도 돼요'],
  pit_title:['🛠️ Pit Stop','🛠️ 피트 스톱'],
  pit_sub:['4-stage pit challenge','4단계 정비 챌린지'],
  pit_best:['🏆 Best {1}s','🏆 최고 {1}s'],
  pit_best_none:['🏆 —','🏆 —'],
  pit_stage_unit:['Stage {1} · {2}','{1}단계 · {2}'],
  pit_gauge:['{1} / 4','{1} / 4'],
  pit_done:['✔ {1} done!','✔ {1} 완료!'],
  pit_go:['🟢 GO SIGNAL!','🟢 출발 신호!'],
  pit_done_new:['🎉 NEW PIT RECORD!','🎉 최고 피트 기록 갱신!'],
  pit_done_best:['🏆 Best pit: {1}s','🏆 최고 피트 기록: {1}s'],
  pit_done_meta:['{1} · {2} · wrong {3}','{1} · {2} · 오답 {3}회'],
  pit_again:['🔁 Try again','🔁 다시 도전'],
  pit_home:['🏠 Home','🏠 홈으로'],
'''
rep("  ub_paren:['Brackets','괄호 계산']\n};", "  ub_paren:['Brackets','괄호 계산'],\n" + DICT + "};", 1, 'dict')

# ---------------------------------------------------------------- 8) STATIC_TXT
rep('''  ['#theatreLbl','btn_theatre'],
  ['#theatreSub','btn_theatre_sub'],''',
'''  ['#theatreLbl','btn_theatre'],
  ['#theatreSub','btn_theatre_sub'],
  /* v57: 홈 피트 스톱·연습 게임 · 연습 시트 · 피트 스톱 화면 */
  ['#pitBtnLb','btn_pit'],
  ['#pitBtnSub','btn_pit_sub'],
  ['#pracBtnLb','btn_prac'],
  ['#pracBtnSub','btn_prac_sub'],
  ['#pracEndLb','prac_end'],
  ['#pracSheetTitle','prac_sheet_title'],
  ['#pracSub','prac_sheet_sub'],
  ['#pracMiniTx','prac_mini_note'],
  ['#pracMiniLink','prac_mini_link'],
  ['#pitTitle','pit_title'],
  ['#pitSub','pit_sub'],
  ['#pitDoneT','pit_go'],
  ['#pitAgain','pit_again'],
  ['#pitHome','pit_home'],''', 1, 'static-txt')

# ---------------------------------------------------------------- 9) isTime60 / isFree / isEndless
rep('''function isTime60(){ return !REM && CFG.course==='time60'; }
function isFree(){ return !REM && CFG.course==='free'; }        /* v48: 자유연습 — 시간 제한 없는 끝없는 게이트 */
function isEndless(){ return isTime60() || isFree(); }''',
'''function isTime60(){ return !REM && !practiceOn() && CFG.course==='time60'; }
function isFree(){ return !REM && !practiceOn() && CFG.course==='free'; }        /* v48: 자유연습 — 시간 제한 없는 끝없는 게이트 */
function isEndless(){ return isTime60() || isFree() || practiceOn(); }          /* v57: 연습 게임도 끝없는 게이트(시간 ∞) */''', 1, 'course-helpers')

# ---------------------------------------------------------------- 10) ghostOn / paceOn (연습 중엔 끔)
rep("function ghostOn(){ return CFG.ghost!=='0'; }", "function ghostOn(){ return CFG.ghost!=='0' && !practiceOn(); }", 1, 'ghoston')
rep("function paceOn(){ return CFG.pace==='1'; }", "function paceOn(){ return CFG.pace==='1' && !practiceOn(); }", 1, 'paceon')

# ---------------------------------------------------------------- 11) HD 배경: 연습 트랙 배경 고정
rep('''  var hidA=hdBgOfPreset(PRESETS[SCENES[hmx.a].pi]), hidB=hdBgOfPreset(PRESETS[SCENES[hmx.b].pi]);''',
'''  var hov=practiceBgId();                 /* v57: 연습 게임 — 고른 연습 트랙의 HD 경기장으로 고정 */
  var hidA=hov||hdBgOfPreset(PRESETS[SCENES[hmx.a].pi]), hidB=hov||hdBgOfPreset(PRESETS[SCENES[hmx.b].pi]);''', 1, 'drawsky-ov')
rep('''function hdBgIdForPi(pi){
  if(!HD.ok||!HD.on) return null;''',
'''function hdBgIdForPi(pi){
  if(!HD.ok||!HD.on) return null;
  var pov=practiceBgId(); if(pov) return HD.bg[pov]?pov:null;   /* v57: 연습 트랙 HD 배경 고정 */''', 1, 'hdbgid-ov')

# ---------------------------------------------------------------- 12) paintSceneTag (연습 트랙 이름)
rep('''function paintSceneTag(pr,k){
  var nm=$('#sceneName'), ct=$('#sceneCnt');
  if(nm) nm.textContent=pr?(pr.icon+' '+sceneName(pr)):'';''',
'''function paintSceneTag(pr,k){
  var nm=$('#sceneName'), ct=$('#sceneCnt');
  if(practiceOn()){ if(nm) nm.textContent=tf('prac_scene',pracTrackName()); if(ct) ct.textContent=''; return; }
  if(nm) nm.textContent=pr?(pr.icon+' '+sceneName(pr)):'';''', 1, 'painttag')

# ---------------------------------------------------------------- 13) paintPauseBtn (연습 게임 = 충전 없이)
rep("  var free=isFree();                       /* v48: 자유연습은 충전 없이 언제든 멈추고 끝낼 수 있다 */",
    "  var free=isFree()||practiceOn();         /* v48: 자유연습 · v57: 연습 게임은 충전 없이 언제든 멈추고 끝낼 수 있다 */", 1, 'pausefree')

# ---------------------------------------------------------------- 14) updateHud (연습 HUD)
rep('''  S.lastHud=now;
  if(isFree()){''',
'''  S.lastHud=now;
  var hlt=$('#hLabTime');
  if(hlt){ var hltw=T(practiceOn()?'hud_time_prac':'hud_time'); if(hlt.textContent!==hltw) hlt.textContent=hltw; }
  if(practiceOn()){
    /* v57: 연습 게임 HUD — 경과 시간(∞, 제한 없음) · 통과 게이트 · 고른 연습 트랙 이름 */
    var pe2=(S.phase==='done'&&S.finalElapsed)?S.finalElapsed:(S.elapsed||0);
    $('#hTime').textContent=fmtT(pe2);
    $('#hGate').innerHTML=String(S.passed||0)+'<i>'+esc(T('res_t60_unit'))+'</i>';
    $('#hFill').style.width=(((S.passed||0)%10)/10*100)+'%';
    var lct2=$('#lapChipTxt'); if(lct2) lct2.textContent=pracTrackName();
  } else if(isFree()){''', 1, 'updatehud')

# ---------------------------------------------------------------- 15) answerTap — 정답/오답 연습 분기
rep('''    addStat('solved',1);
    recordUnitAnswer(g.problem.kind, true);   /* v48: 단원별 약점 누적 통계 */''',
'''    if(practiceOn()){ pracToastHide(); }
    if(!practiceOn()){ addStat('solved',1); recordUnitAnswer(g.problem.kind, true); }   /* v48: 단원별 약점 누적 통계 · v57 연습 게임은 기록·통계에 남기지 않는다 */''', 1, 'ans-correct-stat')

rep('''    if(S.qIdx>=S.gates.length){
      if(isFree()){ finishFree(); return; }                        /* v48: 트랙 끝까지 간 자유연습도 안전하게 정리 */''',
'''    if(S.qIdx>=S.gates.length){
      if(practiceOn()){ endPractice(); return; }                   /* v57: 연습 게임은 트랙 끝에서 안전하게 연습 종료 */
      if(isFree()){ finishFree(); return; }                        /* v48: 트랙 끝까지 간 자유연습도 안전하게 정리 */''', 1, 'ans-correct-end')

rep('''    } else if(isFree()){
      flt(T('flt_free_wrong'),'mint',0);   /* v48: 자유연습은 벌점 없이 오개념 진단만 */
    } else {
      S.pen+=1;
    }
    logWrong(g,idx);
    recordUnitAnswer(g.problem.kind,false);   /* v48: 단원별 약점 누적 통계 */''',
'''    } else if(practiceOn()){
      PRAC.wrongs++; flt(T('flt_prac_wrong'),'mint',0);   /* v57: 연습 게임은 벌점 없이 힌트·해설 */
    } else if(isFree()){
      flt(T('flt_free_wrong'),'mint',0);   /* v48: 자유연습은 벌점 없이 오개념 진단만 */
    } else {
      S.pen+=1;
    }
    if(!practiceOn()){ logWrong(g,idx); recordUnitAnswer(g.problem.kind,false); }   /* v48: 단원별 약점 누적 통계 */''', 1, 'ans-wrong-pen')

rep('''    wordMiss();
    showWhyTip(whyOf(g.problem), dm, PG.ratText(ch));
    setState(T('qstate_wrong'));''',
'''    wordMiss();
    if(practiceOn()) pracToastShow(g.problem, idx); else showWhyTip(whyOf(g.problem), dm, PG.ratText(ch));
    setState(T('qstate_wrong'));''', 1, 'ans-wrong-why')

# ---------------------------------------------------------------- 16) onGateStop
rep('''  showWhyTip(whyOf(g.problem), mpStop, mpTxt);
  Snd.wrong();
  updateHud(true);
}''',
'''  if(practiceOn()) pracToastShow(g.problem, g.lastPick!=null?g.lastPick:null); else showWhyTip(whyOf(g.problem), mpStop, mpTxt);
  Snd.wrong();
  updateHud(true);
}''', 1, 'gatestop')

# ---------------------------------------------------------------- 17) startRace
rep("  S.code=isFree()?'------':makeRunCode(S.seed,CFG);   /* v48: 자유연습은 도전 코드 없음 */",
    "  S.code=(isFree()||practiceOn())?'------':makeRunCode(S.seed,CFG);   /* v48: 자유연습 · v57: 연습 게임은 도전 코드 없음 */", 1, 'startrace-code')
rep('''  S.tut=!tutSeen();
  document.body.classList.toggle('t60',isTime60());
  document.body.classList.toggle('free',isFree());''',
'''  S.tut=!practiceOn() && !tutSeen();
  document.body.classList.toggle('t60',isTime60());
  document.body.classList.toggle('free',isFree());
  document.body.classList.toggle('prac',practiceOn());''', 1, 'startrace-class')
rep('''  GHOST=loadRaceGhost()||{ data:null, car:CFG.car, color:CFG.color, hex:colorOf(CFG.color).hex };''',
'''  GHOST=loadRaceGhost()||{ data:null, car:CFG.car, color:CFG.color, hex:colorOf(CFG.color).hex };
  if(practiceOn()) GHOST={ data:null, car:CFG.car, color:CFG.color, hex:colorOf(CFG.color).hex };   /* v57: 연습 게임은 고스트 없음 */''', 1, 'startrace-ghost')

# ---------------------------------------------------------------- 18) goHome / saveRun / sheets / nav
rep('''  S.phase='idle'; S.paused=false; S.tut=false; S.resumeT=0;
  clearRun();                        /* v34: 그만두면 이어하기 저장도 지운다 */''',
'''  S.phase='idle'; S.paused=false; S.tut=false; S.resumeT=0;
  PRAC.on=false; pracToastHide();    /* v57: 연습 게임 종료 */
  clearRun();                        /* v34: 그만두면 이어하기 저장도 지운다 */''', 1, 'gohome')
rep('''  document.body.setAttribute('data-screen','home');
  document.body.classList.remove('t60','free');''',
'''  document.body.setAttribute('data-screen','home');
  document.body.classList.remove('t60','free','prac');''', 1, 'gohome2')

rep('''function saveRun(){
  if(S.phase!=='run'&&S.phase!=='count') return false;
  if(isTime60()) return false;''',
'''function saveRun(){
  if(S.phase!=='run'&&S.phase!=='count') return false;
  if(practiceOn()) return false;       /* v57: 연습 게임은 이어하기 저장 안 함 */
  if(isTime60()) return false;''', 1, 'saverun')

rep("  closeSheet('garageSheet'); closeSheet('setupSheet'); closeSheet('soundSheet'); closeSheet('boardSheet'); closeSheet('reviewSheet'); closeSheet('theatreSheet');",
    "  closeSheet('garageSheet'); closeSheet('setupSheet'); closeSheet('soundSheet'); closeSheet('boardSheet'); closeSheet('reviewSheet'); closeSheet('theatreSheet'); closeSheet('pracSheet');", 1, 'closesheets')

rep("var __MG_SHEETS = ['reviewSheet', 'boardSheet', 'garageSheet', 'setupSheet', 'hapSheet', 'soundSheet', 'friendSheet', 'theatreSheet'];",
    "var __MG_SHEETS = ['reviewSheet', 'boardSheet', 'garageSheet', 'setupSheet', 'hapSheet', 'soundSheet', 'friendSheet', 'theatreSheet', 'pracSheet'];", 1, 'mgsheets')
rep('''  if (__mgOn('pitIntro')) { n++; }   /* v54: 피트 스톱 인트로 한 겹(뒤로가기 = 건너뛰기) */
  return n;''',
'''  if (__mgOn('pitIntro')) { n++; }   /* v54: 피트 스톱 인트로 한 겹(뒤로가기 = 건너뛰기) */
  if (__mgOn('pitGame')) { n++; }    /* v57: 피트 스톱 화면 한 겹(뒤로가기 = 닫기) */
  return n;''', 1, 'navstate')
rep('''  if (__mgOn('vPlayer')) { closeVideo(); return; }
  if (__mgOn('pitIntro')) { endPitIntro(); return; }''',
'''  if (__mgOn('vPlayer')) { closeVideo(); return; }
  if (__mgOn('pitIntro')) { endPitIntro(); return; }
  if (__mgOn('pitGame')) { pitClose(); return; }   /* v57: 피트 스톱 화면 닫기 */''', 1, 'navback')

# ---------------------------------------------------------------- 19) Snd: 정비 효과음
rep('''  tick:function(hi){
    var c=this.ensure(); if(!c) return;
    this.tone(hi?1320:720,c.currentTime+0.005,0.10,'square',0.09);
  },''',
'''  tick:function(hi){
    var c=this.ensure(); if(!c) return;
    this.tone(hi?1320:720,c.currentTime+0.005,0.10,'square',0.09);
  },
  /* v57: 피트 스톱 정비 효과음 — 스패너 래칫(타이어·윙) · 드라이버/펌프(주유·배터리) · 출발 신호 */
  wrench:function(){
    var c=this.ensure(); if(!c) return;
    var t=c.currentTime+0.01, i;
    for(i=0;i<5;i++){
      this.noiseHit(t+i*0.085,0.035,3100+i*140,3.2,0.085,'bandpass');
      this.tone(820+i*36,t+i*0.085,0.045,'square',0.045);
    }
    this.tone(310,t+0.42,0.16,'triangle',0.10,this.sfx,520);
  },
  driver:function(){
    var c=this.ensure(); if(!c) return;
    var t=c.currentTime+0.01, i;
    for(i=0;i<3;i++){
      this.tone(240+i*30,t+i*0.11,0.10,'sawtooth',0.055,this.sfx,470+i*40);
      this.noiseHit(t+i*0.11+0.02,0.07,1500,1.4,0.05,'bandpass');
    }
    this.tone(520,t+0.36,0.18,'sine',0.10,this.sfx,780);
  },
  pitFix:function(stage){ if(stage===1) this.driver(); else this.wrench(); },
  pitGo:function(){
    var c=this.ensure(); if(!c) return;
    var t=c.currentTime+0.01;
    this.tone(440,t,0.12,'triangle',0.14);
    this.tone(660,t+0.12,0.12,'triangle',0.14);
    this.tone(880,t+0.24,0.12,'triangle',0.15);
    this.tone(1320,t+0.38,0.34,'triangle',0.20);
    this.tone(660,t+0.38,0.34,'sine',0.10);
    this.noiseHit(t+0.38,0.30,2600,0.7,0.07,'highpass');
  },''', 1, 'snd')

# ---------------------------------------------------------------- 20) v57 JS 블록 (init 앞)
V57JS = r'''
/* ══════════════════════════════════════════════════════════════════
   v57 🛠️ 피트 스톱(4단계 정비 챌린지) · 🏁 연습 게임(무제한 연습 주행) ·
   🎬 타이틀 라이브 영상(title-live.mp4)
   · 피트 스톱: 현재 단원(CFG.kind)·난이도(CFG.level) 문제 4개를 풀며
     타이어 교체 → 주유/배터리 → 윙/에어로 조정 → 출발 체크 4단계 정비.
     피트 테마 5종(CFG.pitTheme) · 타이머 · 최고 기록은 새 키(mdr_pit_best)에만 저장.
   · 연습 게임: 연습 트랙 7종(고른 HD 경기장 배경 고정) · 시간 제한 없음(TIME ∞) ·
     틀리면 힌트(오개념) → 해설 토스트가 차례로 · 언제든 '연습 끝내기'.
     기록·순위·해금·통계·이어하기 저장에 일절 남기지 않는다.
   ══════════════════════════════════════════════════════════════════ */
var PIT_STAGES=[
  { ic:'🛞', ko:'타이어 교체', en:'Tire change', ask_ko:'바퀴를 갈아 끼우려면 문제를 풀어라!', ask_en:'Solve it to bolt on the fresh tires!' },
  { ic:'⛽', ko:'주유 · 배터리', en:'Fuel · battery', ask_ko:'연료와 배터리를 채우는 계산!', ask_en:'Fill up the fuel and battery!' },
  { ic:'🪽', ko:'윙 · 에어로 조정', en:'Wing · aero', ask_ko:'다운포스를 맞추는 에어로 계산!', ask_en:'Dial in the aero downforce!' },
  { ic:'🏁', ko:'출발 체크', en:'Launch check', ask_ko:'마지막 출발 점검 — 계산 완료!', ask_en:'Final launch check — solve it!' }
];
var PIT_SHORT={ 'pit-white':['화이트','White'], 'pit-red':['레드 카본','Red carbon'], 'pit-holo':['홀로그램','Hologram'], 'pit-daylight':['주간 패독','Daylight paddock'], 'pit-neon-cyber':['네온 사이버','Neon cyber'] };
var PIT_BEST_KEY='mdr_pit_best';
var PIT={ on:false, theme:'', stage:0, probs:[], t0:0, ms:0, timer:null, lock:false, wrongs:0, done:false, vid:false };
var PRAC_TRACKS=[
  { id:'track-daylight', bg:'daylight-gp',     ko:'데이라이트', en:'Daylight',   sub_ko:'데이라이트 GP 스타디움',       sub_en:'Daylight GP Stadium' },
  { id:'track-desert',   bg:'desert-stadium',  ko:'사막',       en:'Desert',     sub_ko:'사막 협곡 스타디움',           sub_en:'Desert Canyon Stadium' },
  { id:'track-neon',     bg:'neon-city-gp',    ko:'네온 시티',  en:'Neon City',  sub_ko:'네온 시티 야간 그랑프리',       sub_en:'Neon City Night GP' },
  { id:'track-alpine',   bg:'alpine-snow-gp',  ko:'알프스',     en:'Alpine',     sub_ko:'알프스 설산 서킷',             sub_en:'Alpine Snow Circuit' },
  { id:'track-sakura',   bg:'sakura-spring-gp', ko:'사쿠라',    en:'Sakura',     sub_ko:'사쿠라 봄 그랑프리',           sub_en:'Sakura Spring GP' },
  { id:'track-sunset',   bg:'sunset-gp',       ko:'노을',       en:'Sunset',     sub_ko:'노을 스타디움 그랑프리',       sub_en:'Sunset Stadium GP' },
  { id:'track-rain',     bg:'rain-night-gp',   ko:'빗속 야간',  en:'Rain Night', sub_ko:'빗속 야간 스타디움 그랑프리',   sub_en:'Rain Night Stadium GP' }
];
var PRAC={ on:false, track:'', bg:'', wrongs:0, toasts:0, tt1:null, tt2:null, bound:false };
function practiceOn(){ return !!PRAC.on; }
function pracTrack(id){ for(var i=0;i<PRAC_TRACKS.length;i++) if(PRAC_TRACKS[i].id===id) return PRAC_TRACKS[i]; return null; }
function pracTrackLabel(t){ if(!t) return ''; return isKR()?t.ko:t.en; }
function pracTrackSub(t){ if(!t) return ''; return isKR()?t.sub_ko:t.sub_en; }
function pracTrackName(){ return pracTrackLabel(pracTrack(PRAC.track)); }
function practiceBgId(){ return (practiceOn()&&PRAC.bg&&HD.ok&&HD.on&&HD.bg&&HD.bg[PRAC.bg])?PRAC.bg:null; }

/* ---------- 🏁 연습 게임 — 트랙 선택 시트 ---------- */
function buildPracSheet(){
  var list=$('#pracList'); if(!list) return;
  var mini=videoMini();
  var mn=$('#pracMini'); if(mn) mn.classList.toggle('on',mini);
  var nt=$('#pracNowTxt');
  if(nt) nt.textContent=tf('prac_now', kindChip(CFG.kind), levelName(CFG.level));
  var html='', i, j, t, v, idx, px, py;
  for(i=0;i<PRAC_TRACKS.length;i++){
    t=PRAC_TRACKS[i]; v=videoById(t.id);
    idx=-1; for(j=0;j<VIDEOS.length;j++) if(VIDEOS[j].id===t.id) idx=j;
    var spr='';
    if(mini && VID_SPRITE && idx>=0){
      px=Math.round((idx%4)*100/3*100)/100; py=Math.floor(idx/4)*50;
      spr=' style="background-image:url('+VID_SPRITE+');background-position:'+px+'% '+py+'%"';
    }
    var thumb='<span class="vThumb'+(spr?' vSpr':'')+'" data-t="tr"'+spr+'><span class="vEmo" data-e="🏁" aria-hidden="true"></span>'
      +(mini?'':'<img src="'+VID_DIR+t.id+'-poster.jpg" alt="" loading="lazy" decoding="async">')
      +'<span class="vDur">'+(v?v.secs+'s':'HD')+'</span><span class="vPlay" aria-hidden="true">▶</span></span>';
    html+='<div class="vCard pCard" data-tr="'+t.id+'">'
      +'<button type="button" class="vOpen" data-pstart="'+t.id+'" aria-label="'+esc(tf('prac_go_aria',pracTrackLabel(t)))+'">'
      +thumb
      +'<span class="vMeta"><b class="vName">'+esc(pracTrackLabel(t))+'</b><span class="vSub">'+esc(pracTrackSub(t))+'</span>'
      +'<span class="vBadges"><em class="vForm pGo">'+esc(T('prac_go_badge'))+'</em><em class="vAns">HD</em></span></span>'
      +'</button>'
      +'<button type="button" class="vPick vPrev" data-pprev="'+t.id+'" aria-label="'+esc(tf('prac_preview_aria',pracTrackLabel(t)))+'">'+esc(T('prac_preview'))+'</button>'
      +'</div>';
  }
  list.innerHTML=html;
}
function bindPracSheet(){
  var list=$('#pracList'); if(!list||PRAC.bound) return;
  PRAC.bound=true;
  list.addEventListener('error',function(e){ var t=e.target; if(t&&t.tagName==='IMG') t.style.display='none'; },true);
  list.addEventListener('click',function(e){
    var b=e.target; while(b&&b!==list&&b.tagName!=='BUTTON') b=b.parentNode;
    if(!b||b.tagName!=='BUTTON') return;
    var st=b.getAttribute('data-pstart');
    if(st){ try{ Snd.ensure(); Snd.tick(true); }catch(er){} startPractice(st); return; }
    var pv=b.getAttribute('data-pprev');
    if(pv){
      try{ Snd.ensure(); Snd.tick(true); }catch(er){}
      if(videoMini()){ var mn=$('#pracMini'); if(mn){ mn.classList.add('on'); try{ mn.scrollIntoView({block:'nearest'}); }catch(er2){} } return; }
      openPlayer(pv); return;
    }
  },false);
}
function openPracSheet(){ openSheet('pracSheet'); buildPracSheet(); bindPracSheet(); var b=$('#pracSheet .shBody'); if(b) b.scrollTop=0; }
function startPractice(trackId){
  var t=pracTrack(trackId); if(!t) return false;
  var vv=videoById(trackId); if(!vv) return false;
  closeVideo(); closeSheet('pracSheet');
  if(frOn()) frLeave(true);
  PRAC.on=true; PRAC.track=t.id; PRAC.bg=t.bg; PRAC.wrongs=0; PRAC.toasts=0;
  pracToastHide();
  document.body.classList.add('prac');
  try{ Snd.ensure(); }catch(e){}
  startRace({ noPit:true });
  return true;
}
function endPractice(){
  pracToastHide();
  goHome();
}
function pracToastHide(){
  if(PRAC.tt1){ clearTimeout(PRAC.tt1); PRAC.tt1=null; }
  if(PRAC.tt2){ clearTimeout(PRAC.tt2); PRAC.tt2=null; }
  var el=$('#pracToast'); if(!el) return;
  el.classList.remove('on'); el.setAttribute('aria-hidden','true');
  var l1=$('#ptL1'), l2=$('#ptL2'); if(l1) l1.classList.remove('in'); if(l2) l2.classList.remove('in');
}
/* 연습 게임 오답 토스트 — 1) 고른 답의 오개념 힌트 → 2) 한 줄 해설 (차례로) */
function pracToastShow(p, idx){
  if(!practiceOn()||!p) return;
  var el=$('#pracToast'); if(!el) return;
  var l1=$('#ptL1'), l2=$('#ptL2'); if(!l1||!l2) return;
  if(PRAC.tt1){ clearTimeout(PRAC.tt1); PRAC.tt1=null; }
  if(PRAC.tt2){ clearTimeout(PRAC.tt2); PRAC.tt2=null; }
  PRAC.toasts++;
  var why=whyOf(p)||T('prac_t_nowhy');
  var hasPick=(idx!=null&&idx>=0);
  var dm=(hasPick&&p.mis)?p.mis[idx]:null;
  var pick=(hasPick&&p.choices[idx])?PG.ratText(p.choices[idx]):'';
  l1.innerHTML='<span class="ptTag">'+esc(T('prac_t_step1'))+'</span>'+esc(dm?misLineOf(dm,pick):tf('prac_t_wrong',pick||'?'));
  l2.innerHTML='<span class="ptTag">'+esc(T('prac_t_step2'))+'</span>'+esc(why);
  l1.classList.remove('in'); l2.classList.remove('in');
  el.classList.add('on'); el.setAttribute('aria-hidden','false');
  void l1.offsetWidth; l1.classList.add('in');
  PRAC.tt1=setTimeout(function(){ PRAC.tt1=null; l2.classList.add('in'); },360);
  PRAC.tt2=setTimeout(function(){ PRAC.tt2=null; }, 12000);
}

/* ---------- 🛠️ 피트 스톱 — 4단계 정비 챌린지 ---------- */
function pitBest(){
  try{ var raw=localStorage.getItem(PIT_BEST_KEY); if(!raw) return null; var j=JSON.parse(raw); return (j&&j.ms>0)?j:null; }catch(e){ return null; }
}
function pitSaveBest(ms, theme, wrongs){
  var j={ v:57, ms:Math.round(ms), theme:theme, wrongs:wrongs, at:new Date().toISOString() };
  try{ localStorage.setItem(PIT_BEST_KEY, JSON.stringify(j)); }catch(e){}
  return j;
}
function pitFmtSec(ms){ return (Math.round(ms/100)/10).toFixed(1); }
function pitStageName(s2){ var st=PIT_STAGES[s2]; return st?(isKR()?st.ko:st.en):''; }
function pitThemeShort(id){ var p=PIT_SHORT[id]; return p?(isKR()?p[0]:p[1]):''; }
function pitCurTheme(){ var t=String(CFG.pitTheme||'random'); if(PIT_THEMES.indexOf(t)>=0) return t; return pickPitTheme(); }
function pitPaintThemes(){
  var box=$('#pitThemes'); if(!box) return;
  var html='', i, id;
  for(i=0;i<PIT_THEMES.length;i++){
    id=PIT_THEMES[i];
    html+='<button type="button" class="pgTh'+(id===PIT.theme?' on':'')+'" data-pth="'+id+'" aria-pressed="'+(id===PIT.theme?'true':'false')+'">'+esc(pitThemeShort(id))+'</button>';
  }
  box.innerHTML=html;
}
function pitPaintBg(){
  var v=videoById(PIT.theme), im=$('#pgPoster'), vid=$('#pgVideo'); if(!v) return;
  if(im){ im.src=VID_DIR+v.poster; im.style.display=''; }
  PIT.vid=false;
  if(!vid) return;
  var ok=false;
  try{ ok=!videoMini() && CFG.hd!=='0' && !/[?&](hd|vid)=0\b/.test(location.search) && navigator.onLine!==false; }catch(e){ ok=!videoMini(); }
  if(!ok){ try{ vid.pause(); vid.removeAttribute('src'); vid.load(); }catch(e){} vid.style.display='none'; return; }
  vid.style.display='';
  vid.setAttribute('poster', VID_DIR+v.poster);
  if(vid.getAttribute('src')!==VID_DIR+v.file) vid.src=VID_DIR+v.file;
  vid.muted=true;
  try{ vid.currentTime=0; }catch(e){}
  var p=null; try{ p=vid.play(); }catch(e){}
  if(p&&p.catch) p.catch(function(){});
  PIT.vid=true;
}
function pitPaintHead(){
  var bt=$('#pitTitle'), bs=$('#pitSub'), bst=$('#pitBest');
  if(bt) bt.textContent=T('pit_title');
  if(bs) bs.textContent=T('pit_sub');
  var best=pitBest();
  if(bst) bst.textContent=best?tf('pit_best',pitFmtSec(best.ms)):T('pit_best_none');
}
function pitPaintStages(){
  var box=$('#pitStages'); if(!box) return;
  var html='', i, st, cls;
  for(i=0;i<4;i++){
    st=PIT_STAGES[i];
    cls=(PIT.done||i<PIT.stage)?'done':(i===PIT.stage?'on':'');
    html+='<div class="pgSt '+cls+'" data-st="'+i+'"><i class="pgStIc" aria-hidden="true">'+(cls==='done'?'✓':st.ic)+'</i><b>'+esc(isKR()?st.ko:st.en)+'</b></div>';
  }
  box.innerHTML=html;
  var doneN=PIT.done?4:PIT.stage;
  var fill=$('#pitGaugeFill'); if(fill) fill.style.width=(doneN*25)+'%';
  var gt=$('#pitGaugeTxt'); if(gt) gt.textContent=tf('pit_gauge',doneN);
}
function pitStopTimer(){ if(PIT.timer){ clearInterval(PIT.timer); PIT.timer=null; } }
function pitTick(){
  if(!PIT.on||PIT.done) return;
  PIT.ms=performance.now()-PIT.t0;
  var t=$('#pitTime'); if(t) t.textContent=pitFmtSec(PIT.ms)+'s';
}
function pitToast(txt, ok){
  var el=$('#pitToast'); if(!el) return;
  el.textContent=txt||'';
  el.classList.toggle('ok',!!ok);
  el.classList.toggle('on',!!txt);
}
function pitStart(){
  PIT.stage=0; PIT.done=false; PIT.wrongs=0; PIT.lock=false; PIT.ms=0;
  PIT.probs=[]; for(var i=0;i<4;i++) PIT.probs.push(PG.make(CFG.kind, CFG.level));
  var dn=$('#pitDone'); if(dn){ dn.classList.remove('on'); dn.setAttribute('aria-hidden','true'); }
  pitToast('');
  pitStopTimer();
  PIT.t0=performance.now();
  pitPaintHead(); pitPaintStages(); pitShow();
  var t=$('#pitTime'); if(t) t.textContent='0.0s';
  PIT.timer=setInterval(pitTick, 97);
}
function pitFitExpr(){
  var ex=$('#pitExpr'); if(!ex) return; ex.style.fontSize='';
  if(ex.classList.contains('wordq')) return;
  var av=ex.clientWidth; if(!av) return;
  var need=ex.scrollWidth;
  if(need>av+1){ var fs=parseFloat(window.getComputedStyle(ex).fontSize)||34; ex.style.fontSize=Math.max(14,Math.floor(fs*av/need*0.97))+'px'; }
}
function pitShow(){
  var p=PIT.probs[PIT.stage]; if(!p) return;
  var st=PIT_STAGES[PIT.stage];
  var step=$('#pitStep'); if(step) step.textContent=tf('pit_stage_unit', PIT.stage+1, pitStageName(PIT.stage))+' — '+(isKR()?st.ask_ko:st.ask_en);
  var ex=$('#pitExpr');
  if(ex){ ex.classList.toggle('wordq', PG.hasWord(p.tokens)); ex.style.fontSize=''; ex.innerHTML=PG.toHTML(p.tokens); }
  var box=$('#pitChoices');
  if(box){
    box.innerHTML='';
    var n=Math.min(3,p.choices.length);
    for(var i=0;i<n;i++){
      (function(k){
        var b=document.createElement('button');
        b.type='button'; b.className='ans'; b.setAttribute('data-i',String(k));
        b.innerHTML=PG.ratHTML(p.choices[k]);
        b.addEventListener('click',function(){ pitTap(k); },false);
        box.appendChild(b);
      })(i);
    }
  }
  var card=$('#pitCard'); if(card) card.classList.remove('done','shake');
  var ps=$('#pitStages');
  if(ps){
    var els=ps.querySelectorAll('.pgSt');
    for(var j=0;j<els.length;j++){
      var c=(j<PIT.stage)?'done':(j===PIT.stage?'on':'');
      els[j].className='pgSt '+c;
      var ic=els[j].querySelector('.pgStIc'); if(ic) ic.textContent=(c==='done')?'✓':PIT_STAGES[j].ic;
    }
  }
  pitFitExpr();
}
function pitTap(idx){
  if(!PIT.on||PIT.done||PIT.lock) return;
  var p=PIT.probs[PIT.stage]; if(!p) return;
  var ch=p.choices[idx]; if(!ch) return;
  var box=$('#pitChoices');
  if(PG.eq(ch,p.ans)){
    PIT.lock=true;
    try{ Snd.ensure(); Snd.pitFix(PIT.stage); }catch(e){}
    try{ hap('correct'); }catch(e){}
    if(box){
      var bs=box.querySelectorAll('.ans');
      for(var i=0;i<bs.length;i++) bs[i].disabled=(i!==idx);
      var hit=box.querySelector('.ans[data-i="'+idx+'"]'); if(hit){ hit.disabled=false; hit.classList.add('ok'); }
    }
    var card=$('#pitCard'); if(card) card.classList.add('done');
    pitToast(tf('pit_done', pitStageName(PIT.stage)), true);
    PIT.stage++;
    pitPaintStages();
    if(PIT.stage>=4) setTimeout(function(){ if(PIT.on&&!PIT.done) pitFinish(); }, 820);
    else setTimeout(function(){ if(!PIT.on||PIT.done) return; PIT.lock=false; pitToast(''); pitShow(); }, 860);
  } else {
    PIT.wrongs++;
    try{ Snd.wrong(); }catch(e){}
    try{ hap('wrong'); }catch(e){}
    var btn=box?box.querySelector('.ans[data-i="'+idx+'"]'):null;
    if(btn){ btn.classList.add('no'); btn.classList.add('cxlock'); btn.disabled=true; setTimeout(function(){ btn.classList.remove('no'); },420); }
    var card2=$('#pitCard'); if(card2){ card2.classList.remove('shake'); void card2.offsetWidth; card2.classList.add('shake'); }
    var dm=(p.mis&&p.mis[idx])||null, pick=PG.ratText(ch);
    pitToast('🎯 '+(dm?misLineOf(dm,pick):tf('prac_t_wrong',pick))+'\n💡 '+(whyOf(p)||T('prac_t_nowhy')), false);
  }
}
function pitFinish(){
  if(PIT.done) return;
  PIT.done=true; PIT.lock=false;
  pitStopTimer();
  PIT.ms=performance.now()-PIT.t0;
  var prev=pitBest();
  var isNew=!prev||PIT.ms<prev.ms;
  if(isNew) pitSaveBest(PIT.ms, PIT.theme, PIT.wrongs);
  var best=pitBest();
  var dt=$('#pitDoneTime'); if(dt) dt.textContent=pitFmtSec(PIT.ms);
  var dbt=$('#pitDoneBest'); if(dbt) dbt.textContent=isNew?T('pit_done_new'):tf('pit_done_best',pitFmtSec(best?best.ms:PIT.ms));
  var dmt=$('#pitDoneMeta'); if(dmt) dmt.textContent=tf('pit_done_meta', pitThemeShort(PIT.theme), kindChip(CFG.kind)+' · '+levelName(CFG.level), PIT.wrongs);
  var dn=$('#pitDone'); if(dn){ dn.classList.add('on'); dn.setAttribute('aria-hidden','false'); }
  var t=$('#pitTime'); if(t) t.textContent=pitFmtSec(PIT.ms)+'s';
  pitPaintHead();
  try{ Snd.pitGo(); }catch(e){}
  try{ hap('finish'); }catch(e){}
  try{ burstConfetti(46); }catch(e){}
}
function pitOpen(){
  closeAllSheets(); closeVideo();
  PIT.on=true; PIT.done=false; PIT.lock=false;
  PIT.theme=pitCurTheme();
  var el=$('#pitGame'); if(!el) return;
  el.classList.add('on'); el.setAttribute('aria-hidden','false');
  pitPaintThemes(); pitPaintBg(); pitStart();
  try{ Snd.ensure(); }catch(e){}
}
function pitClose(){
  PIT.on=false; PIT.done=true; pitStopTimer();
  var el=$('#pitGame'); if(el){ el.classList.remove('on'); el.setAttribute('aria-hidden','true'); }
  var v=$('#pgVideo'); if(v){ try{ v.pause(); v.removeAttribute('src'); v.load(); }catch(e){} }
  var dn=$('#pitDone'); if(dn){ dn.classList.remove('on'); dn.setAttribute('aria-hidden','true'); }
  try{ if(document.body.getAttribute('data-screen')==='home') buildHome(); }catch(e){}
}
function pitPickTheme(id){
  if(PIT_THEMES.indexOf(id)<0) return null;
  selectPitTheme(id);
  PIT.theme=id; pitPaintThemes(); pitPaintBg();
  try{ Snd.tick(true); }catch(e){}
  return PIT.theme;
}
function bindV57UI(){
  var pb=$('#pitBtn'); if(pb) pb.addEventListener('click',function(e){ e.preventDefault(); try{ Snd.ensure(); Snd.tick(true); }catch(er){} pitOpen(); },false);
  var rb=$('#pracBtn'); if(rb) rb.addEventListener('click',function(e){ e.preventDefault(); try{ Snd.ensure(); Snd.tick(true); }catch(er){} openPracSheet(); },false);
  var pc=$('#pitClose'); if(pc) pc.addEventListener('click',function(){ pitClose(); },false);
  var pa=$('#pitAgain'); if(pa) pa.addEventListener('click',function(){ try{ Snd.tick(true); }catch(er){} pitStart(); },false);
  var ph=$('#pitHome'); if(ph) ph.addEventListener('click',function(){ pitClose(); goHome(); },false);
  var th=$('#pitThemes');
  if(th) th.addEventListener('click',function(e){
    var b=e.target; while(b&&b!==th&&b.tagName!=='BUTTON') b=b.parentNode;
    if(!b||b.tagName!=='BUTTON') return;
    var id=b.getAttribute('data-pth'); if(id) pitPickTheme(id);
  },false);
  var pcl=$('#pracClose'); if(pcl) pcl.addEventListener('click',function(){ closeSheet('pracSheet'); },false);
  var pe=$('#pracEnd'); if(pe) pe.addEventListener('click',function(){ try{ Snd.tick(true); }catch(er){} endPractice(); },false);
  window.addEventListener('resize',function(){ if(PIT.on) pitFitExpr(); },false);
}
function applyPracFromUrl(){
  var q=null; try{ q=new URLSearchParams(location.search); }catch(e){ return false; }
  if(q.get('prac')!=='1') return false;
  try{ openPracSheet(); }catch(e){ return false; }
  return true;
}

/* ---------- 🎬 타이틀 라이브 영상 (오프라인·미니앱·실패 시 title-circuit.webp 폴백) ---------- */
var TS_VID={ ok:false, tmr:null };
function tsVideoWanted(){
  if(videoMini()) return false;
  try{ if(/[?&](hd|vid)=0\b/.test(location.search)) return false; }catch(e){}
  try{ if(navigator.onLine===false) return false; }catch(e){}
  if(CFG.hd==='0') return false;
  return true;
}
function tsVideoFail(){
  if(TS_VID.tmr){ clearTimeout(TS_VID.tmr); TS_VID.tmr=null; }
  var v=$('#tsVid'); if(!v) return;
  try{ v.pause(); v.removeAttribute('src'); v.load(); }catch(e){}
  v.classList.remove('on'); v.style.display='none';
  TS_VID.ok=false;
}
function initTitleVideo(){
  var v=$('#tsVid'); if(!v) return;
  if(!tsVideoWanted()){ tsVideoFail(); return; }
  v.muted=true;
  try{ v.loop=true; v.playsInline=true; }catch(e){}
  v.addEventListener('playing',function(){ TS_VID.ok=true; v.classList.add('on'); if(TS_VID.tmr){ clearTimeout(TS_VID.tmr); TS_VID.tmr=null; } },false);
  v.addEventListener('error',function(){ tsVideoFail(); },false);
  if(!v.getAttribute('src')) v.src=VID_DIR+'title-live.mp4';
  var p=null; try{ p=v.play(); }catch(e){}
  if(p&&p.catch) p.catch(function(){ /* 자동재생 차단 → poster(title-circuit.webp) 폴백 유지 */ });
  TS_VID.tmr=setTimeout(function(){ TS_VID.tmr=null; if(v.readyState<2) tsVideoFail(); }, 4000);
}

'''
rep('\nfunction init(){\n  loadCfg();', V57JS + 'function init(){\n  loadCfg();', 1, 'v57-js')

# ---------------------------------------------------------------- 21) init: 바인딩 + ?prac=1 + 타이틀 영상
rep('''  try{ bindVideoUI(); }catch(e){}
  /* v54: ?theatre=pit|track 링크로 열면 홈에서 극장 시트를 바로 연다 */
  try{
    if(applyTheatreFromUrl()) buildHome();
  }catch(e){}''',
'''  try{ bindVideoUI(); }catch(e){}
  /* v57: 🛠️ 피트 스톱 · 🏁 연습 게임 · 타이틀 라이브 영상 */
  try{ bindV57UI(); }catch(e){}
  try{ initTitleVideo(); }catch(e){}
  /* v54: ?theatre=pit|track 링크로 열면 홈에서 극장 시트를 바로 연다 */
  try{
    if(applyTheatreFromUrl()) buildHome();
  }catch(e){}
  /* v57: ?prac=1 링크로 열면 연습 트랙 선택 시트를 바로 연다 */
  try{
    if(applyPracFromUrl()) buildHome();
  }catch(e){}''', 1, 'init-bind')

# ---------------------------------------------------------------- 22) __mgr 검수 훅
MGR = r'''    skipPit:function(){ endPitIntro(); return S.phase; },
    /* ── v57 검수용: 🛠️ 피트 스톱 · 🏁 연습 게임 · 🎬 타이틀 라이브 영상 ── */
    v57:function(){ return { ver:MG_VER, pracKeys:['mdr_pit_best'], pitBest:pitBest(), pitKey:!!localStorage.getItem(PIT_BEST_KEY) }; },
    pit:function(){
      var el=$('#pitGame'), v=$('#pgVideo'), im=$('#pgPoster'), cur=PIT.probs[PIT.stage], sts=[];
      var ps=$('#pitStages');
      if(ps){ var es=ps.querySelectorAll('.pgSt'); for(var i=0;i<es.length;i++) sts.push(es[i].className.replace('pgSt','').trim()); }
      var ths=[]; var tb=$('#pitThemes'); if(tb){ var bs=tb.querySelectorAll('.pgTh'); for(var j=0;j<bs.length;j++) ths.push({ id:bs[j].getAttribute('data-pth'), txt:bs[j].textContent, on:bs[j].classList.contains('on') }); }
      var chs=[]; var cb=$('#pitChoices'); if(cb){ var ab=cb.querySelectorAll('.ans'); for(var k=0;k<ab.length;k++) chs.push({ txt:ab[k].textContent, cls:ab[k].className, dis:ab[k].disabled }); }
      return { on:!!(el&&el.classList.contains('on')), open:!!(el&&el.classList.contains('on')), stage:PIT.stage, theme:PIT.theme, done:PIT.done, lock:PIT.lock, wrongs:PIT.wrongs, ms:Math.round(PIT.ms), time:$('#pitTime')?$('#pitTime').textContent:'', best:pitBest(), bestTxt:$('#pitBest')?$('#pitBest').textContent:'',
        title:$('#pitTitle')?$('#pitTitle').textContent:'', sub:$('#pitSub')?$('#pitSub').textContent:'', step:$('#pitStep')?$('#pitStep').textContent:'', expr:$('#pitExpr')?$('#pitExpr').textContent:'',
        gauge:$('#pitGaugeFill')?($('#pitGaugeFill').style.width||'0%'):'', gaugeTxt:$('#pitGaugeTxt')?$('#pitGaugeTxt').textContent:'', stages:sts, themes:ths, choices:chs,
        toast:$('#pitToast')?$('#pitToast').textContent:'', toastOn:!!($('#pitToast')&&$('#pitToast').classList.contains('on')),
        doneOn:!!($('#pitDone')&&$('#pitDone').classList.contains('on')), doneT:$('#pitDoneT')?$('#pitDoneT').textContent:'', doneTime:$('#pitDoneTime')?$('#pitDoneTime').textContent:'', doneBest:$('#pitDoneBest')?$('#pitDoneBest').textContent:'', doneMeta:$('#pitDoneMeta')?$('#pitDoneMeta').textContent:'',
        poster:im?(im.getAttribute('src')||''):'', posterOk:!!(im&&im.complete&&im.naturalWidth>0), vidSrc:v?(v.getAttribute('src')||''):'', vidPaused:v?v.paused:null, vidReady:v?v.readyState:-1,
        cur:cur?{ expr:PG.toHTML(cur.tokens), ansText:PG.ratText(cur.ans), choicesText:(cur.choices||[]).map(function(c){ return PG.ratText(c); }), why:cur.why, whyEn:cur.whyEn, kind:cur.kind, level:cur.level, mis:(cur.mis||[]).map(function(m){ return m?{ko:m.ko,en:m.en}:null; }) }:null,
        cfgTheme:CFG.pitTheme };
    },
    pitOpen:function(){ pitOpen(); return PIT.on; },
    pitClose:function(){ pitClose(); return PIT.on; },
    pitAgain:function(){ pitStart(); return 1; },
    pitPick:function(id){ return pitPickTheme(id); },
    pitCorrect:function(){
      var p=PIT.probs[PIT.stage]; if(!p||PIT.lock||PIT.done) return false;
      for(var i=0;i<p.choices.length;i++) if(PG.eq(p.choices[i],p.ans)){ pitTap(i); return true; }
      return false;
    },
    pitWrong:function(){
      var p=PIT.probs[PIT.stage]; if(!p||PIT.lock||PIT.done) return -1;
      for(var i=0;i<p.choices.length;i++) if(!PG.eq(p.choices[i],p.ans)){ pitTap(i); return i; }
      return -1;
    },
    prac:function(){
      var el=$('#pracToast'), l1=$('#ptL1'), l2=$('#ptL2'), sheet=$('#pracSheet');
      return { on:PRAC.on, track:PRAC.track, bg:PRAC.bg, name:pracTrackName(), wrongs:PRAC.wrongs, toasts:PRAC.toasts,
        sheetOpen:!!(sheet&&sheet.classList.contains('on')),
        toastOn:!!(el&&el.classList.contains('on')), toast1:l1?l1.textContent:'', toast2:l2?l2.textContent:'', toast2In:!!(l2&&l2.classList.contains('in')),
        endShown:!!($('#pracEnd')&&getComputedStyle($('#pracEnd')).display!=='none'), endTxt:$('#pracEndLb')?$('#pracEndLb').textContent:'',
        timeLab:$('#hLabTime')?$('#hLabTime').textContent:'', timeTxt:$('#hTime')?$('#hTime').textContent:'', gateTxt:$('#hGate')?$('#hGate').textContent:'', scene:$('#sceneName')?$('#sceneName').textContent:'', lap:$('#lapChipTxt')?$('#lapChipTxt').textContent:'',
        hdView:window.__hdView?window.__hdView.id:null, hdSky:window.__hdSkyInfo||null, bgOverride:practiceBgId() };
    },
    pracOpen:function(){ openPracSheet(); return sheetOn('pracSheet'); },
    pracClose:function(){ closeSheet('pracSheet'); return 1; },
    pracTracks:function(){ return PRAC_TRACKS.map(function(t){ var v=videoById(t.id); return { id:t.id, bg:t.bg, ko:t.ko, en:t.en, sub_ko:t.sub_ko, secs:v?v.secs:0 }; }); },
    pracStart:function(id){ return startPractice(id); },
    pracEnd:function(){ endPractice(); return PRAC.on; },
    pracToast:function(){ var el=$('#pracToast'), l1=$('#ptL1'), l2=$('#ptL2'); return { on:!!(el&&el.classList.contains('on')), l1:l1?l1.textContent:'', l2:l2?l2.textContent:'', l2in:!!(l2&&l2.classList.contains('in')) }; },
    pracSheet:function(){
      var list=$('#pracList'), cards=[]; if(list){ var cs=list.querySelectorAll('.vCard'); for(var i=0;i<cs.length;i++){ var c=cs[i], im=c.querySelector('.vThumb img'), pv=c.querySelector('.vPrev'); cards.push({ id:c.getAttribute('data-tr'), name:(c.querySelector('.vName')||{}).textContent||'', sub:(c.querySelector('.vSub')||{}).textContent||'', img:im?(im.getAttribute('src')||''):'', imgOk:!!(im&&im.complete&&im.naturalWidth>0), prevTxt:pv?pv.textContent:'' }); } }
      return { open:sheetOn('pracSheet'), title:$('#pracSheetTitle')?$('#pracSheetTitle').textContent:'', sub:$('#pracSub')?$('#pracSub').textContent:'', now:$('#pracNowTxt')?$('#pracNowTxt').textContent:'', mini:videoMini(), count:cards.length, cards:cards };
    },
    tsVideo:function(){
      var v=$('#tsVid'), im=document.querySelector('.tsArtIn img');
      return v?{ exists:true, src:v.getAttribute('src')||'', display:getComputedStyle(v).display, on:v.classList.contains('on'), ok:TS_VID.ok, rs:v.readyState, ct:Math.round(v.currentTime*100)/100, paused:v.paused, muted:v.muted, loop:v.loop, poster:v.getAttribute('poster')||'', img:im?(im.getAttribute('src')||''):'', imgOk:!!(im&&im.complete&&im.naturalWidth>0), wanted:tsVideoWanted() }:{ exists:false };
    },
  };'''
rep('''    skipPit:function(){ endPitIntro(); return S.phase; },
  };''', MGR, 1, 'mgr')

# ---------------------------------------------------------------- 23) 버전
rep("var MG_VER='v56';", "var MG_VER='v57';", 1, 'ver')

io.open(idx_p, 'w', encoding='utf-8', newline='').write(s)
print('index.html patched | steps', len(done), '| bytes', len(s))

# ---------------------------------------------------------------- sw.js
w = io.open(sw_p, encoding='utf-8').read()
old = "const CACHE = 'math-racing-v56';   /* v56: HD 배경 질주감 복원(갓길 밴드·F1 가드레일·길가 소품·파노라마 패럴랙스 1.28·호라이즌 배리어) · 차고/홈 HD 화보↔360° 토글 · HD 후면 자연 색조 · 타이틀 옛 차 오버레이 제거 — 캐시 키를 v56으로 올려 새 경로가 바로 반영되게 */"
new = "const CACHE = 'math-racing-v57';   /* v57: 🛠️ 피트 스톱(4단계 정비 챌린지) · 🏁 연습 게임(트랙 7종·무제한·힌트/해설) · 🎬 타이틀 라이브 영상(title-live.mp4, 프리캐시 제외·Range 스트리밍) — 캐시 키를 v57으로 올려 새 페이지가 바로 반영되게 */"
assert w.count(old) == 1, 'sw anchor'
w = w.replace(old, new, 1)
io.open(sw_p, 'w', encoding='utf-8', newline='').write(w)
print('sw.js patched | CACHE v57 |', "math-racing-v57" in w)
