#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""매쓰 드릴 레이싱 100 v53 → v54 패치.
   v54: 🎬 HD 영상 극장 — 피트 스톱 5종 + F1 연습 트랙 7종 (work/math-racing-hd/videos-web → hd/videos/)
     · 홈 무대 위 🎬 영상 극장 버튼 → 시트(탭 2개: 🛠️ 피트 스톱 (5) · 🏁 F1 연습 트랙 (7))
     · 카드: 포스터 썸네일 + 테마 이름 + 길이(5s/8s/10s/12s) + 수식 배지 (+ 피트 카드는 '선택' 버튼 · 🎲 랜덤)
     · 카드 탭 → 세로 9:16 전체 화면 플레이어 <video playsinline controls autoplay> · 소리 ON/OFF · 다음 영상 · 닫기 · 피트 테마로 선택(CFG.pitTheme)
     · 레이스 출발 직전 '피트 스톱 인트로'(고른 테마/랜덤, ⏭ 건너뛰기, 오프라인·로드 실패·?hd=0 시 바로 카운트다운 폴백)
     · 사운드 시트에 '🎬 피트 스톱 인트로' ON/OFF 토글(CFG.pitIntro)
"""
import io, sys

P = '/workspace/work/tmp-mr-v50/math-racing/index.html'
s = io.open(P, encoding='utf-8').read()
orig_len = len(s)
DONE = []

def rep(old, new, cnt=1, tag=''):
    global s
    c = s.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d: %r' % (tag, c, cnt, old[:160])
    s = s.replace(old, new, cnt)
    DONE.append(tag)

# ────────────────────────────────────────────────────────────────
# 0) 버전
# ────────────────────────────────────────────────────────────────
rep("var MG_VER='v53';", "var MG_VER='v54';", 1, 'ver')

# ────────────────────────────────────────────────────────────────
# 1) CSS
# ────────────────────────────────────────────────────────────────
CSS = r"""
/* ================================================================
   v54 🎬 HD 영상 극장 — 피트 스톱 5종 + F1 연습 트랙 7종 (hd/videos/)
   · 홈 무대 위 🎬 영상 극장 버튼 → 시트(탭 2개) → 카드 탭 → 전체 화면 9:16 플레이어
   · 고른 피트 테마(CFG.pitTheme)는 레이스 출발 직전 '피트 스톱 인트로'로 재생
   ================================================================ */
.stage .theatreBtn{
  position:absolute;left:8px;top:8px;z-index:4;display:flex;align-items:center;gap:7px;
  min-height:44px;padding:5px 12px 5px 9px;border-radius:13px;text-align:left;
  background:rgba(10,5,22,.76);border:1px solid rgba(120,240,255,.46);
  box-shadow:0 4px 14px rgba(0,0,0,.42),inset 0 1px 0 rgba(255,255,255,.12);
  -webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);
  transition:transform .08s,background .15s;
}
.stage .theatreBtn:active{transform:scale(.95);background:rgba(26,14,52,.92)}
.stage .theatreBtn .tbIc{font-size:19px;line-height:1;flex:none;filter:drop-shadow(0 2px 4px rgba(0,0,0,.45))}
.stage .theatreBtn .tbTx{display:flex;flex-direction:column;gap:1px;min-width:0;line-height:1.08}
.stage .theatreBtn .tbTx b{font-size:12.5px;font-weight:900;letter-spacing:-.3px;color:#eafcff;white-space:nowrap}
.stage .theatreBtn .tbTx i{font-style:normal;font-size:8.5px;font-weight:800;letter-spacing:-.1px;color:#8ee9ff;white-space:nowrap}
#theatreSheet{z-index:46}
.thCard .shBody{padding-top:0}
.thTabs{display:flex;gap:6px;padding:0 14px 8px;flex:none}
.thTab{
  flex:1 1 0;min-width:0;min-height:44px;padding:6px 4px;border-radius:12px;
  font-size:12px;font-weight:900;letter-spacing:-.3px;color:#c9c1e2;white-space:nowrap;
  background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);
  transition:background .15s,color .15s;
}
.thTab.on{color:#fff;background:linear-gradient(180deg,#d81b60,#a30d5c);border-color:transparent;box-shadow:0 4px 12px rgba(255,46,126,.32)}
.thSub{margin:0 2px 7px;font-size:10.5px;line-height:1.5;font-weight:700;color:#c3bcda}
.thNow{display:flex;align-items:center;gap:6px;margin:0 0 8px;padding:7px 10px;border-radius:11px;font-size:11px;font-weight:800;color:#ffe9c2;background:rgba(255,201,60,.10);border:1px solid rgba(255,201,60,.32)}
.thNow b{color:#fff}
.thMini{display:none;margin:0 0 8px;padding:8px 10px;border-radius:11px;background:rgba(38,231,255,.09);border:1px solid rgba(38,231,255,.34);font-size:11px;line-height:1.5;font-weight:700;color:#d7f7ff}
.thMini.on{display:block}
.thMini a{display:inline-flex;align-items:center;min-height:44px;margin-top:4px;padding:0 12px;border-radius:11px;font-weight:900;color:#04121a;background:linear-gradient(180deg,#a9f6ff,#41d9ff);text-decoration:none}
.thList{display:flex;flex-direction:column;gap:7px;padding-bottom:4px}
.vCard{display:flex;align-items:stretch;gap:6px;padding:6px;border-radius:14px;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.10)}
.vCard.on{border-color:rgba(255,201,60,.62);background:linear-gradient(120deg,rgba(255,201,60,.16),rgba(255,46,126,.07))}
.vOpen{flex:1 1 auto;min-width:0;display:flex;align-items:center;gap:9px;padding:0;border:0;background:transparent;text-align:left;border-radius:11px}
.vOpen:active{background:rgba(255,255,255,.07)}
.vThumb{position:relative;flex:none;width:62px;aspect-ratio:9/16;border-radius:9px;overflow:hidden;background-size:cover;background-position:50% 50%;border:1px solid rgba(255,255,255,.14);display:flex;align-items:center;justify-content:center}
.vThumb img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.vThumb.vSpr .vEmo{display:none}
.vThumb.vSpr{background-size:400% 300% !important;background-repeat:no-repeat}
.vThumb .vEmo{position:relative;font-size:22px;line-height:1;opacity:.92}
.vThumb .vEmo::before{content:attr(data-e)}
.vThumb .vDur{position:absolute;left:4px;bottom:4px;z-index:2;padding:1px 5px;border-radius:6px;font-family:'JetBrains Mono',ui-monospace,monospace;font-size:9px;font-weight:800;letter-spacing:-.2px;color:#fff;background:rgba(4,2,10,.80);border:1px solid rgba(255,255,255,.24)}
.vThumb .vPlay{position:absolute;right:4px;bottom:4px;z-index:2;width:18px;height:18px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:8px;color:#0a0514;background:rgba(255,255,255,.92)}
.vMeta{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:5px}
.vName{font-size:12.5px;font-weight:900;letter-spacing:-.3px;line-height:1.25;color:#fff;word-break:keep-all;overflow-wrap:anywhere}
.vSub{font-size:10.5px;font-weight:700;line-height:1.35;color:#c3bcda}
.vBadges{display:flex;flex-wrap:wrap;gap:4px}
.vBadges em{font-style:normal;padding:2px 7px;border-radius:7px;font-size:10.5px;font-weight:900;letter-spacing:-.2px;white-space:nowrap}
.vForm{color:#c9f7ff;background:rgba(38,231,255,.13);border:1px solid rgba(38,231,255,.34)}
.vAns{color:#ffe08a;background:rgba(255,201,60,.13);border:1px solid rgba(255,201,60,.34)}
.vPick{flex:none;align-self:center;min-width:56px;min-height:44px;padding:0 8px;border-radius:12px;font-size:11px;font-weight:900;letter-spacing:-.3px;white-space:nowrap;color:#ffe9c2;background:rgba(255,201,60,.12);border:1px solid rgba(255,201,60,.42);transition:background .15s,transform .08s}
.vPick:active{transform:scale(.95)}
.vPick.on{color:#2a1400;background:linear-gradient(180deg,#ffd257,#ff9a1f);border-color:transparent;box-shadow:0 3px 10px rgba(255,180,40,.32)}
/* 포스터가 없을 때(미니앱·오프라인) 테마별 바탕색 */
.vThumb[data-t="wp"]{background-image:radial-gradient(circle at 50% 34%,#e9eef5 0%,#8b93a3 34%,#2a2f3a 78%)}
.vThumb[data-t="rd"]{background-image:radial-gradient(circle at 50% 34%,#ff5a5a 0%,#8e1620 40%,#1c0608 82%)}
.vThumb[data-t="hl"]{background-image:radial-gradient(circle at 50% 34%,#7df3ff 0%,#2b4a9a 42%,#090d22 84%)}
.vThumb[data-t="dl"]{background-image:radial-gradient(circle at 50% 34%,#ffe08a 0%,#d9772a 42%,#241004 84%)}
.vThumb[data-t="nc"]{background-image:radial-gradient(circle at 50% 34%,#ff7ad9 0%,#6a1b8a 42%,#10041c 84%)}
.vThumb[data-t="tr"]{background-image:radial-gradient(circle at 50% 34%,#9fdcff 0%,#1d5f9a 42%,#05121f 84%)}
/* ── 전체 화면 플레이어 ── */
.vPlayer{position:fixed;inset:var(--adH) 0 0 0;z-index:84;display:none;flex-direction:column;background:radial-gradient(90% 60% at 50% 0%,#1c0d36 0%,#07040f 70%) #05030a;padding:calc(6px + env(safe-area-inset-top)) 10px calc(8px + env(safe-area-inset-bottom))}
.vPlayer.on{display:flex}
.vpTop{display:flex;align-items:center;gap:8px;flex:none;padding:2px 2px 6px}
.vpTitleWrap{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:1px}
.vpTitle{font-size:15px;font-weight:900;letter-spacing:-.3px;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vpMeta{font-size:10.5px;font-weight:800;color:#ffe08a;letter-spacing:-.1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vpX{flex:none;width:44px;height:44px;border-radius:12px;font-size:16px;color:#fff;background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.20)}
.vpStage{position:relative;flex:1 1 auto;min-height:0;display:flex;align-items:center;justify-content:center;border-radius:16px;overflow:hidden;background:#000}
.vpVideo{display:block;max-width:100%;max-height:100%;width:auto;height:auto;border-radius:12px;background:#000}
.vpMsg{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;padding:18px;background:rgba(5,3,10,.80);font-size:12.5px;font-weight:800;line-height:1.5;color:#ffe9c2}
.vpMsg[hidden]{display:none}
.vpBar{flex:none;display:flex;gap:6px;padding-top:8px}
.vpBtn{flex:1 1 0;min-width:0;min-height:46px;padding:6px 6px;border-radius:13px;font-size:12px;font-weight:900;letter-spacing:-.2px;color:#eafcff;white-space:nowrap;background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.20)}
.vpBtn:active{transform:scale(.97)}
.vpBtn[aria-pressed="true"]{background:linear-gradient(180deg,#12657b,#0a3c4f);border-color:transparent;color:#fff}
.vpBtn[hidden]{display:none}
#vpNext{background:linear-gradient(180deg,#d81b60,#a30d5c);border-color:transparent;color:#fff}
#vpPick{background:linear-gradient(180deg,#ffd257,#ff9a1f);border-color:transparent;color:#2a1400}
#vpPick.on{background:linear-gradient(180deg,#43e6b0,#0b9166);color:#02241a}
/* ── 레이스 출발 직전 피트 스톱 인트로 ── */
body.pitIntroOn #hudTop,body.pitIntroOn #ansPanel,body.pitIntroOn #floaters{visibility:hidden}
.pitIntro{position:fixed;inset:var(--adH) 0 0 0;z-index:86;display:none;background:#000;overflow:hidden}
.pitIntro.on{display:block}
.pitIntro video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;background:#000}
@media (min-aspect-ratio:1/1){ .pitIntro video{object-fit:contain} }
.pitIntro .piTop{position:absolute;left:0;right:0;top:0;z-index:2;display:flex;align-items:center;gap:7px;padding:calc(10px + env(safe-area-inset-top)) 12px 16px;background:linear-gradient(180deg,rgba(4,2,10,.80),rgba(4,2,10,0));pointer-events:none}
.piBadge{flex:none;padding:4px 9px;border-radius:999px;font-size:10px;font-weight:900;letter-spacing:.2px;color:#04121a;background:linear-gradient(180deg,#a9f6ff,#41d9ff);white-space:nowrap}
.piName{min-width:0;font-size:13.5px;font-weight:900;letter-spacing:-.3px;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-shadow:0 2px 6px rgba(0,0,0,.7)}
.piSkip{position:absolute;right:12px;bottom:calc(18px + env(safe-area-inset-bottom));z-index:3;min-height:46px;padding:0 18px;border-radius:999px;font-size:13px;font-weight:900;letter-spacing:-.2px;color:#fff;background:rgba(6,3,14,.78);border:1px solid rgba(255,255,255,.40);box-shadow:0 6px 18px rgba(0,0,0,.5)}
.piSkip:active{transform:scale(.96);background:rgba(30,18,58,.92)}
.piFoot{position:absolute;left:0;right:0;bottom:calc(76px + env(safe-area-inset-bottom));z-index:2;text-align:center;font-size:10.5px;font-weight:800;color:#f1ecfb;text-shadow:0 1px 5px rgba(0,0,0,.85);pointer-events:none}
</style>"""
rep("#carChips.hdCards .chip.car.prev{outline:2px dashed #ffd166;outline-offset:1px}\n</style>",
    "#carChips.hdCards .chip.car.prev{outline:2px dashed #ffd166;outline-offset:1px}" + CSS, 1, 'css')

# ────────────────────────────────────────────────────────────────
# 2) HTML — 홈 무대 위 영상 극장 버튼
# ────────────────────────────────────────────────────────────────
rep("""    <div class="stage" id="stage">
      <canvas id="gcv" aria-label="내 차 360도 회전 쇼케이스"></canvas>
      <div class="spinBadge">360°</div>""",
"""    <div class="stage" id="stage">
      <canvas id="gcv" aria-label="내 차 360도 회전 쇼케이스"></canvas>
      <button type="button" class="theatreBtn" id="theatreBtn" aria-label="HD 영상 극장">
        <span class="tbIc" aria-hidden="true">🎬</span>
        <span class="tbTx"><b id="theatreLbl">영상 극장</b><i id="theatreSub">피트 5 · 트랙 7</i></span>
      </button>
      <div class="spinBadge">360°</div>""", 1, 'home-btn')

# ────────────────────────────────────────────────────────────────
# 3) HTML — 설정 시트: 피트 스톱 인트로 토글
# ────────────────────────────────────────────────────────────────
rep("""        <div class="togRow"><span id="gfxLab">🚗 Car Graphics</span><span class="seg" id="gfxSeg" role="group" aria-label="Car graphics"><button type="button" data-h="on" aria-pressed="true">HD 3D</button><button type="button" data-h="off" aria-pressed="false">Classic 3D</button></span></div>""",
"""        <div class="togRow"><span id="gfxLab">🚗 Car Graphics</span><span class="seg" id="gfxSeg" role="group" aria-label="Car graphics"><button type="button" data-h="on" aria-pressed="true">HD 3D</button><button type="button" data-h="off" aria-pressed="false">Classic 3D</button></span></div>
        <div class="togRow"><span id="pitIntroLab">🎬 Pit Stop Intro <small>Plays before each race</small></span><button class="tog on" id="pitIntroTog" aria-pressed="true">ON</button></div>""", 1, 'sound-row')

# ────────────────────────────────────────────────────────────────
# 4) HTML — 극장 시트 · 플레이어 · 피트 스톱 인트로
# ────────────────────────────────────────────────────────────────
THEATRE_HTML = r"""<!-- v54: 🎬 HD 영상 극장 — 피트 스톱 5종 · F1 연습 트랙 7종 (hd/videos/, 누를 때만 스트리밍) -->
<div class="sheet" id="theatreSheet" role="dialog" aria-modal="true" aria-label="HD 영상 극장" aria-hidden="true">
  <div class="sheetBg" data-close="theatreSheet"></div>
  <div class="sheetCard thCard">
    <div class="sheetGrip"></div>
    <div class="shHead">
      <h3 id="thTitle">🎬 HD 연습 트랙 &amp; 피트 스톱</h3>
      <button type="button" class="shX" id="theatreClose" aria-label="닫기">✕</button>
    </div>
    <div class="thTabs" role="tablist" aria-label="영상 종류">
      <button type="button" class="thTab on" id="thTabPit" role="tab" aria-selected="true" data-tab="pit">🛠️ 피트 스톱 (5)</button>
      <button type="button" class="thTab" id="thTabTrack" role="tab" aria-selected="false" data-tab="track">🏁 F1 연습 트랙 (7)</button>
    </div>
    <div class="shBody">
      <p class="thSub" id="thSub">카드를 누르면 바로 재생돼요. 고른 피트 테마는 레이스 출발 직전에 나와요.</p>
      <div class="thNow" id="thNow"><span aria-hidden="true">🛠️</span><span id="thNowTxt">지금 피트 테마: 랜덤</span></div>
      <div class="thMini" id="thMini" role="status"><span id="thMiniTx"></span><br><a id="thMiniLink" href="https://toheartgirl.github.io/happystudy/math-racing/?theatre=pit" target="_blank" rel="noopener">🌐 브라우저에서 영상 보기</a></div>
      <div class="thList" id="thList"></div>
    </div>
  </div>
</div>

<!-- v54: 영상 플레이어 — 세로 9:16 전체 화면 · 소리 ON/OFF · 다음 영상 · 닫기 · 피트 테마로 선택 -->
<div class="vPlayer" id="vPlayer" role="dialog" aria-modal="true" aria-label="영상 재생" aria-hidden="true">
  <div class="vpTop">
    <div class="vpTitleWrap"><b class="vpTitle" id="vpTitle">—</b><span class="vpMeta" id="vpMeta">—</span></div>
    <button type="button" class="vpX" id="vpClose" aria-label="닫기">✕</button>
  </div>
  <div class="vpStage">
    <video id="vpVideo" class="vpVideo" playsinline controls autoplay preload="metadata"></video>
    <div class="vpMsg" id="vpMsg" hidden><b id="vpMsgT">—</b></div>
  </div>
  <div class="vpBar">
    <button type="button" class="vpBtn" id="vpSound" aria-pressed="true">🔊 소리 켜짐</button>
    <button type="button" class="vpBtn" id="vpNext">⏭ 다음 영상</button>
    <button type="button" class="vpBtn" id="vpPick" hidden>⭐ 피트 테마로 선택</button>
  </div>
</div>

<!-- v54: 레이스 출발 직전 피트 스톱 인트로 (⏭ 건너뛰기 · 실패 시 바로 카운트다운 폴백) -->
<div class="pitIntro" id="pitIntro" aria-hidden="true">
  <video id="piVideo" playsinline preload="auto"></video>
  <div class="piTop"><span class="piBadge" id="piBadge">피트 스톱 · 레이스 출발 준비</span><b class="piName" id="piName"></b></div>
  <div class="piFoot" id="piFoot">탭하면 건너뛰기</div>
  <button type="button" class="piSkip" id="piSkip">⏭ 건너뛰기</button>
</div>

<div id="result" class="screen">"""
rep('\n<div id="result" class="screen">', '\n' + THEATRE_HTML, 1, 'theatre-html')

# ────────────────────────────────────────────────────────────────
# 5) DICT (EN/KR)
# ────────────────────────────────────────────────────────────────
rep("""  hd_note_shop:['✨ HD 3D showroom cut','✨ HD 3D 쇼룸 컷'],""",
"""  hd_note_shop:['✨ HD 3D showroom cut','✨ HD 3D 쇼룸 컷'],
  /* ---------- v54: 🎬 HD 영상 극장 (피트 스톱 5 · F1 연습 트랙 7) ---------- */
  btn_theatre:['THEATER','영상 극장'],
  btn_theatre_sub:['Pit 5 · Tracks 7','피트 5 · 트랙 7'],
  th_title:['🎬 HD Practice Tracks & Pit Stops','🎬 HD 연습 트랙 & 피트 스톱'],
  th_sub:['Tap a card to play. Your pit theme plays right before the race starts.','카드를 누르면 바로 재생돼요. 고른 피트 테마는 레이스 출발 직전에 나와요.'],
  th_tab_pit:['🛠️ PIT STOP (5)','🛠️ 피트 스톱 (5)'],
  th_tab_track:['🏁 F1 PRACTICE TRACK (7)','🏁 F1 연습 트랙 (7)'],
  th_nowpit:['Now chosen pit theme: {1}','지금 피트 테마: {1}'],
  th_random:['🎲 Random pit','🎲 랜덤 피트'],
  th_random_sub:['A different pit theme every race','매판 다른 피트 테마로'],
  th_pick:['Pick','선택'],
  th_picked:['✓ Picked','✓ 선택됨'],
  th_pick_aria:['Use as my pit theme','내 피트 테마로 선택'],
  th_pick_aria_n:['Use {1} as my pit theme','{1} 피트 테마로 선택'],
  vp_pick:['⭐ Use as pit theme','⭐ 피트 테마로 선택'],
  vp_picked:['✓ My pit theme','✓ 내 피트 테마'],
  vp_sound_on:['🔊 Sound ON','🔊 소리 켜짐'],
  vp_sound_off:['🔇 Sound OFF','🔇 소리 꺼짐'],
  vp_next:['⏭ Next video','⏭ 다음 영상'],
  vp_close:['✕ Close','✕ 닫기'],
  vp_err:['Couldn’t load the video — check your connection and try again.','영상을 불러오지 못했어요 — 인터넷 연결을 확인해 주세요.'],
  vp_err_offline:['You’re offline — videos play when you’re connected.','오프라인이에요 — 영상은 인터넷에 연결되면 재생돼요.'],
  set_pitintro:['🎬 Pit Stop Intro <small>Plays before each race</small>','🎬 피트 스톱 인트로 <small>레이스 출발 전에 재생</small>'],
  pi_pre:['PIT STOP · Race start','피트 스톱 · 레이스 출발 준비'],
  pi_skip:['⏭ Skip','⏭ 건너뛰기'],
  pi_tap:['Tap to skip','탭하면 건너뛰기'],
  th_mini_note:['Videos can’t be packed inside a Pickle mini-app (16.1MB of MP4). Open the web app to watch them.','피클 미니앱에는 영상 파일(16.1MB MP4)을 담을 수 없어요. 웹 앱에서 재생됩니다.'],
  th_mini_link:['🌐 Watch the videos in the browser','🌐 브라우저에서 영상 보기'],""", 1, 'dict')

# STATIC_TXT / ARIA
rep("""  ['#gfxLab','set_gfx'],""",
"""  ['#gfxLab','set_gfx'],
  ['#pitIntroLab','set_pitintro!'],
  ['#theatreLbl','btn_theatre'],
  ['#theatreSub','btn_theatre_sub'],
  ['#thTitle','th_title'],
  ['#thMiniTx','th_mini_note'],
  ['#thMiniLink','th_mini_link'],
  ['#vpNext','vp_next'],""", 1, 'static-txt')
rep("""  ['#gfxSeg','set_gfx'],""",
"""  ['#gfxSeg','set_gfx'],
  ['#theatreBtn','th_title'],
  ['#theatreSheet','th_title'],
  ['#theatreClose','close'],
  ['#vpClose','vp_close'],
  ['#vPlayer','th_title'],""", 1, 'static-aria')

# ────────────────────────────────────────────────────────────────
# 6) CFG: pitTheme · pitIntro
# ────────────────────────────────────────────────────────────────
rep("seed:'cfg.seed', code:'cfg.code', hd:'cfg.hd' };",
    "seed:'cfg.seed', code:'cfg.code', hd:'cfg.hd', pitTheme:'cfg.pitTheme', pitIntro:'cfg.pitIntro' };", 1, 'keys')
rep("var CFG={ car:'cat', color:'pink', kind:'add', level:'mid', speed:'mid', course:'50', sfx:'1', bgm:'1', style:'exciting', haptic:'1', hapPower:'normal', cam:'3rd', ghost:'1', pace:'0', paceSec:'300', paceTouched:'0', seed:'', code:'', hd:'1' };",
    "var CFG={ car:'cat', color:'pink', kind:'add', level:'mid', speed:'mid', course:'50', sfx:'1', bgm:'1', style:'exciting', haptic:'1', hapPower:'normal', cam:'3rd', ghost:'1', pace:'0', paceSec:'300', paceTouched:'0', seed:'', code:'', hd:'1', pitTheme:'random', pitIntro:'1' };", 1, 'cfg')

# ────────────────────────────────────────────────────────────────
# 7) startRace — 카운트다운 앞에 피트 스톱 인트로
# ────────────────────────────────────────────────────────────────
rep("  S.phase='count'; S.countT=CD_TOTAL; S.cdN=3; S.cdStep=1; S.paused=false;",
    "  S.phase=(pitIntroWanted(opts)?'pit':'count'); S.countT=CD_TOTAL; S.cdN=3; S.cdStep=1; S.paused=false;", 1, 'startrace-phase')
rep("""  document.body.setAttribute('data-screen','race');
  sizeCanvas(); measurePanel();
  cdShow('3'); Snd.cdBeep(3);
  showProblem();
  updateHud(true);
  paintSceneTag(PRESETS[SCENES[0].pi],0);
  Snd.ensure(); Snd.startEngine(); Snd.preloadCheer(); Snd.preloadWow();
  if(CFG.bgm==='1'){ Snd.style=CFG.style; bgmStart(true); }
  else bgmStop();
}""",
"""  document.body.setAttribute('data-screen','race');
  sizeCanvas(); measurePanel();
  showProblem();
  updateHud(true);
  paintSceneTag(PRESETS[SCENES[0].pi],0);
  if(pitIntroWanted(opts)){ startPitIntro(); return; }
  beginCountdown();
}""", 1, 'startrace-tail')
rep("""  if(S.paused) return;
  if(S.surge>0) S.surge=Math.max(0,S.surge-dt);""",
"""  if(S.paused) return;
  if(S.phase==='pit') return;              /* v54: 피트 스톱 인트로가 끝나야 카운트다운이 흐른다 */
  if(S.surge>0) S.surge=Math.max(0,S.surge-dt);""", 1, 'update-pit')
rep("  startRace();                      /* 카운트다운·연출·화면 준비(새 게이트로 초기화) */",
    "  startRace({ noPit:true });        /* v34/v54: 이어하기는 피트 스톱 인트로 없이 카운트다운부터 */", 1, 'resume-nopit')

# ────────────────────────────────────────────────────────────────
# 8) 빌드 홈: 피트 스톱 인트로 토글 상태
# ────────────────────────────────────────────────────────────────
rep("""  bc.style.display=(CFG.bgm==='1')?'flex':'none';
  paintHapSegs();""",
"""  bc.style.display=(CFG.bgm==='1')?'flex':'none';
  var pitT=$('#pitIntroTog');
  if(pitT){ var pio=(CFG.pitIntro!=='0'); pitT.textContent=pio?T('tog_on'):T('tog_off'); pitT.classList.toggle('on',pio); pitT.setAttribute('aria-pressed',pio?'true':'false'); }
  paintHapSegs();""", 1, 'buildhome-tog')

# ────────────────────────────────────────────────────────────────
# 9) 시트 목록 정리
# ────────────────────────────────────────────────────────────────
rep("  closeSheet('garageSheet'); closeSheet('setupSheet'); closeSheet('soundSheet'); closeSheet('boardSheet'); closeSheet('reviewSheet');",
    "  closeSheet('garageSheet'); closeSheet('setupSheet'); closeSheet('soundSheet'); closeSheet('boardSheet'); closeSheet('reviewSheet'); closeSheet('theatreSheet');", 1, 'closeallsheets')

# ────────────────────────────────────────────────────────────────
# 10) setLang — 열린 극장·플레이어·인트로 글자 갱신
# ────────────────────────────────────────────────────────────────
rep("""  if(sheetOn('boardSheet')) renderBoard();
  if(sheetOn('reviewSheet')) openReview();
}""",
"""  if(sheetOn('boardSheet')) renderBoard();
  if(sheetOn('reviewSheet')) openReview();
  /* v54: 🎬 영상 극장 */
  if(sheetOn('theatreSheet')) buildTheatre();
  if(VP.on) paintPlayerLabels();
  if(PIT_I.on) paintPitIntroLabels();
}""", 1, 'setlang')

# ────────────────────────────────────────────────────────────────
# 11) JS 블록 (영상 데이터 · 극장 · 플레이어 · 피트 스톱 인트로)
# ────────────────────────────────────────────────────────────────
JS = r"""/* ══════════════════════════════════════════════════════════════════
   v54 🎬 HD 영상 극장 — 피트 스톱 5종 + F1 연습 트랙 7종
   · work/math-racing-hd/videos-web (manifest 2026-12-26 · 12편 16.1MB) → math-racing/hd/videos/
   · SW 프리캐시에 넣지 않는다 — 카드를 누른 영상만 그때 스트리밍(Range) · 포스터는 목록을 열 때만
   · CFG.pitTheme = 'random' | pit-white | pit-red | pit-holo | pit-daylight | pit-neon-cyber  (cfg.pitTheme)
   · CFG.pitIntro = '1' | '0' — 레이스 출발 직전 고른 피트 테마 영상(건너뛰기 · 실패 시 카운트다운 폴백)
   ══════════════════════════════════════════════════════════════════ */
var VID_DIR='hd/videos/';
var VIDEOS=[
  { id:'pit-white',      cat:'pit',   t:'wp', secs:8,  theme:'화이트 하이테크 피트', themeEn:'White Hi-Tech Pit',           file:'pit-white.mp4',      poster:'pit-white-poster.jpg',      formula:'8 × 7 = ?',  answer:'56' },
  { id:'pit-red',        cat:'pit',   t:'rd', secs:10, theme:'빨간 카본 나이트 피트', themeEn:'Red Carbon Night Pit',        file:'pit-red.mp4',        poster:'pit-red-poster.jpg',        formula:'63 - 28 = ?', answer:'35' },
  { id:'pit-holo',       cat:'pit',   t:'hl', secs:5,  theme:'홀로그램 튜닝 베이',    themeEn:'Hologram Tuning Bay',         file:'pit-holo.mp4',       poster:'pit-holo-poster.jpg',       formula:'72 ÷ 8 = ?',  answer:'9' },
  { id:'pit-daylight',   cat:'pit',   t:'dl', secs:10, theme:'주간 F1 패독',          themeEn:'Daylight F1 Paddock',         file:'pit-daylight.mp4',   poster:'pit-daylight-poster.jpg',   formula:'74 - 29 = ?', answer:'45' },
  { id:'pit-neon-cyber', cat:'pit',   t:'nc', secs:5,  theme:'네온 사이버 개러지',    themeEn:'Neon Cyber Garage',           file:'pit-neon-cyber.mp4', poster:'pit-neon-cyber-poster.jpg', formula:'42 + 19 = ?', answer:'61' },
  { id:'track-daylight', cat:'track', t:'tr', secs:12, theme:'데이라이트 GP 스타디움', themeEn:'Daylight GP Stadium',       file:'track-daylight.mp4', poster:'track-daylight-poster.jpg', formula:'9 × 7 = ?',  answer:'63' },
  { id:'track-desert',   cat:'track', t:'tr', secs:10, theme:'사막 협곡 스타디움',    themeEn:'Desert Canyon Stadium',       file:'track-desert.mp4',   poster:'track-desert-poster.jpg',   formula:'9 × 7 = ?',  answer:'63' },
  { id:'track-neon',     cat:'track', t:'nc', secs:10, theme:'네온 시티 야간 그랑프리', themeEn:'Neon City Night GP',        file:'track-neon.mp4',     poster:'track-neon-poster.jpg',     formula:'7 × 8 = ?',  answer:'56' },
  { id:'track-alpine',   cat:'track', t:'tr', secs:10, theme:'알프스 설산 서킷',      themeEn:'Alpine Snow Circuit',         file:'track-alpine.mp4',   poster:'track-alpine-poster.jpg',   formula:'12 × 4 = ?', answer:'48' },
  { id:'track-sakura',   cat:'track', t:'wp', secs:10, theme:'사쿠라 봄 그랑프리',    themeEn:'Sakura Spring GP',            file:'track-sakura.mp4',   poster:'track-sakura-poster.jpg',   formula:'8 × 7 = ?',  answer:'56' },
  { id:'track-sunset',   cat:'track', t:'dl', secs:5,  theme:'노을 스타디움 그랑프리', themeEn:'Sunset Stadium GP',          file:'track-sunset.mp4',   poster:'track-sunset-poster.jpg',   formula:'9 × 8 = ?',  answer:'72' },
  { id:'track-rain',     cat:'track', t:'hl', secs:5,  theme:'빗속 야간 스타디움 그랑프리', themeEn:'Rain Night Stadium GP', file:'track-rain.mp4',     poster:'track-rain-poster.jpg',     formula:'6 × 9 = ?',  answer:'54' }
];
var PIT_THEMES=['pit-white','pit-red','pit-holo','pit-daylight','pit-neon-cyber'];
var THEATRE={ tab:'pit', bound:false };
var VP={ on:false, id:'', idx:0, list:[], sound:true, errT:null };
var PIT_I={ on:false, id:'', t0:0, done:0, poll:null, maxT:null };
/* 피클 미니앱 빌드(sync_mini_v54.py)에서만 'mini' 로 바뀐다 — 미니앱은 mp4 를 실을 수 없다(형식·용량 제한) */
var VID_UNAVAIL='';
/* 미니앱 빌드에서만: 포스터 12장을 4×3 으로 합친 1장(hd/videos/thumbs-mini.jpg) */
var VID_SPRITE='';
function videoMini(){ return VID_UNAVAIL==='mini'; }

function videoById(id){ for(var i=0;i<VIDEOS.length;i++) if(VIDEOS[i].id===id) return VIDEOS[i]; return null; }
function videoThemeName(v){ return v?(isKR()?v.theme:v.themeEn):''; }
function vpListOf(cat){ var o=[],i; for(i=0;i<VIDEOS.length;i++) if(VIDEOS[i].cat===cat) o.push(VIDEOS[i]); return o; }
function pitThemeId(){ var t=String(CFG.pitTheme||'random'); return PIT_THEMES.indexOf(t)>=0?t:'random'; }
function pitThemeLabel(){ var t=pitThemeId(); return t==='random'?T('th_random'):videoThemeName(videoById(t)); }
function pickPitTheme(){ var t=pitThemeId(); if(t!=='random') return t; return PIT_THEMES[Math.floor(Math.random()*PIT_THEMES.length)]; }
function selectPitTheme(id){
  if(id!=='random' && PIT_THEMES.indexOf(id)<0) return false;
  CFG.pitTheme=id; saveCfg('pitTheme');
  buildTheatre();
  return true;
}

/* ---------- 🎬 극장 시트 ---------- */
function openTheatre(tab){
  if(tab==='pit'||tab==='track') THEATRE.tab=tab;
  openSheet('theatreSheet');
  buildTheatre();
  var body=$('#theatreSheet .shBody'); if(body) body.scrollTop=0;
}
function setTheatreTab(tab){
  if(tab!=='pit'&&tab!=='track') return;
  THEATRE.tab=tab; buildTheatre();
  var body=$('#theatreSheet .shBody'); if(body) body.scrollTop=0;
}
function buildTheatre(){
  var list=$('#thList'); if(!list) return;
  var tab=THEATRE.tab, i, v;
  var tp=$('#thTabPit'), tt=$('#thTabTrack');
  if(tp){ tp.textContent=T('th_tab_pit'); tp.classList.toggle('on',tab==='pit'); tp.setAttribute('aria-selected',tab==='pit'?'true':'false'); }
  if(tt){ tt.textContent=T('th_tab_track'); tt.classList.toggle('on',tab==='track'); tt.setAttribute('aria-selected',tab==='track'?'true':'false'); }
  var sub=$('#thSub'); if(sub) sub.textContent=T('th_sub');
  var now=$('#thNow'), ntx=$('#thNowTxt');
  if(now&&ntx){ now.style.display=(tab==='pit')?'flex':'none'; ntx.textContent=tf('th_nowpit', pitThemeLabel()); }
  var mini=videoMini(), mn=$('#thMini');
  if(mn) mn.classList.toggle('on',mini);
  var html='';
  if(tab==='pit'){
    var ron=(pitThemeId()==='random');
    html+='<div class="vCard vRand'+(ron?' on':'')+'" data-id="random">'
      +'<button type="button" class="vOpen" data-play="random" aria-label="'+esc(T('th_random')+' — '+T('th_random_sub'))+'">'
      +'<span class="vThumb" data-t="hl"><span class="vEmo" data-e="🎲" aria-hidden="true"></span></span>'
      +'<span class="vMeta"><b class="vName">'+esc(T('th_random'))+'</b><span class="vSub">'+esc(T('th_random_sub'))+'</span></span>'
      +'</button>'
      +'<button type="button" class="vPick'+(ron?' on':'')+'" data-pick="random" aria-pressed="'+(ron?'true':'false')+'" aria-label="'+esc(T('th_pick_aria'))+'">'+esc(ron?T('th_picked'):T('th_pick'))+'</button>'
      +'</div>';
  }
  for(i=0;i<VIDEOS.length;i++){
    v=VIDEOS[i]; if(v.cat!==tab) continue;
    var sel=(v.cat==='pit' && CFG.pitTheme===v.id);
    var nm=videoThemeName(v);
    var spr='';
    if(mini && VID_SPRITE){ spr=' style="background-image:url('+VID_SPRITE+');background-position:'+(Math.round((i%4)*100/3*100)/100)+'% '+(Math.floor(i/4)*50)+'%"'; }
    var thumb='<span class="vThumb'+(spr?' vSpr':'')+'" data-t="'+v.t+'"'+spr+'><span class="vEmo" data-e="🎬" aria-hidden="true"></span>'
      +(mini?'':'<img src="'+VID_DIR+v.poster+'" alt="" loading="lazy" decoding="async">')
      +'<span class="vDur">'+v.secs+'s</span><span class="vPlay" aria-hidden="true">▶</span></span>';
    html+='<div class="vCard'+(sel?' on':'')+'" data-id="'+v.id+'">'
      +'<button type="button" class="vOpen" data-play="'+v.id+'" aria-label="'+esc(nm+' · '+v.secs+'s · '+v.formula+' '+v.answer)+'">'
      +thumb
      +'<span class="vMeta"><b class="vName">'+esc(nm)+'</b><span class="vBadges"><em class="vForm">'+esc(v.formula)+'</em><em class="vAns">= '+esc(v.answer)+'</em></span></span>'
      +'</button>'
      +(v.cat==='pit'?'<button type="button" class="vPick'+(sel?' on':'')+'" data-pick="'+v.id+'" aria-pressed="'+(sel?'true':'false')+'" aria-label="'+esc(tf('th_pick_aria_n',nm))+'">'+esc(sel?T('th_picked'):T('th_pick'))+'</button>':'')
      +'</div>';
  }
  list.innerHTML=html;
  if(!THEATRE.bound){
    THEATRE.bound=true;
    list.addEventListener('error',function(e){ var t=e.target; if(t&&t.tagName==='IMG'){ t.style.display='none'; } },true);
    list.addEventListener('click',function(e){
      var b=e.target;
      while(b&&b!==list&&b.tagName!=='BUTTON') b=b.parentNode;
      if(!b||b.tagName!=='BUTTON') return;
      var pk=b.getAttribute('data-pick');
      if(pk){ try{ Snd.ensure(); Snd.tick(true); }catch(er){} selectPitTheme(pk); return; }
      var pl=b.getAttribute('data-play');
      if(pl){
        try{ Snd.ensure(); Snd.tick(true); }catch(er){}
        if(videoMini()){ var mn2=$('#thMini'); if(mn2){ mn2.classList.add('on'); try{ mn2.scrollIntoView({block:'nearest'}); }catch(er2){} } return; }
        if(pl==='random') pl=PIT_THEMES[Math.floor(Math.random()*PIT_THEMES.length)];
        openPlayer(pl);
      }
    },false);
  }
}

/* ---------- 전체 화면 영상 플레이어 ---------- */
function openPlayer(id){
  var v=videoById(id); if(!v) return false;
  if(videoMini()) return false;
  var list=vpListOf(v.cat), idx=0, i;
  for(i=0;i<list.length;i++) if(list[i].id===id) idx=i;
  VP.on=true; VP.id=id; VP.list=list; VP.idx=idx; VP.sound=true;
  var el=$('#vPlayer'); if(!el) return false;
  el.classList.add('on'); el.setAttribute('aria-hidden','false');
  loadPlayerVideo();
  return true;
}
function paintPlayerLabels(){
  var v=VP.list[VP.idx]; if(!v) return;
  var el=$('#vPlayer');
  var tt=$('#vpTitle'); if(tt) tt.textContent=videoThemeName(v);
  var mt=$('#vpMeta'); if(mt) mt.textContent=v.secs+'s · '+v.formula+' '+v.answer;
  if(el) el.setAttribute('aria-label',videoThemeName(v));
  var pb=$('#vpPick');
  if(pb){ var isPit=(v.cat==='pit'); pb.hidden=!isPit; var sel=(pitThemeId()===v.id); pb.textContent=sel?T('vp_picked'):T('vp_pick'); pb.classList.toggle('on',isPit&&sel); }
  var sb=$('#vpSound'); if(sb){ sb.textContent=VP.sound?T('vp_sound_on'):T('vp_sound_off'); sb.setAttribute('aria-pressed',VP.sound?'true':'false'); }
}
function showPlayerMsg(txt){ var m=$('#vpMsg'), t=$('#vpMsgT'); if(t) t.textContent=txt; if(m) m.hidden=false; }
function hidePlayerMsg(){ var m=$('#vpMsg'); if(m) m.hidden=true; }
function loadPlayerVideo(){
  var v=VP.list[VP.idx]; if(!v) return;
  var vid=$('#vpVideo'); if(!vid) return;
  if(VP.errT){ clearTimeout(VP.errT); VP.errT=null; }
  paintPlayerLabels();
  hidePlayerMsg();
  vid.setAttribute('poster', VID_DIR+v.poster);
  vid.src=VID_DIR+v.file;
  vid.muted=!VP.sound;
  try{ vid.currentTime=0; }catch(e){}
  var off=false; try{ off=(navigator.onLine===false); }catch(e){}
  if(off){ showPlayerMsg(T('vp_err_offline')); return; }
  var p=null; try{ p=vid.play(); }catch(e){}
  if(p&&p.catch) p.catch(function(){
    /* 소리 있는 자동재생이 막힌 브라우저 → 음소거로 한 번 더 */
    if(VP.on && vid.getAttribute('src')){ vid.muted=true; try{ var p2=vid.play(); if(p2&&p2.catch) p2.catch(function(){}); }catch(e){} }
  });
  /* 4초가 지나도 영상이 뜨지 않으면(오프라인·막힘) 안내로 바꾼다 */
  VP.errT=setTimeout(function(){
    VP.errT=null;
    if(!VP.on||VP.list[VP.idx]!==v) return;
    if(vid.readyState<1 && !vid.error){ var o2=false; try{ o2=(navigator.onLine===false); }catch(e){} showPlayerMsg(T(o2?'vp_err_offline':'vp_err')); }
  },4000);
}
function closeVideo(){
  var el=$('#vPlayer'), vid=$('#vpVideo');
  if(!el||!el.classList.contains('on')) return;
  if(VP.errT){ clearTimeout(VP.errT); VP.errT=null; }
  try{ vid.pause(); }catch(e){}
  try{ vid.removeAttribute('src'); vid.load(); }catch(e){}
  el.classList.remove('on'); el.setAttribute('aria-hidden','true');
  VP.on=false; VP.id=''; VP.list=[]; VP.idx=0;
}
function nextVideo(){
  if(!VP.list.length) return;
  VP.idx=(VP.idx+1)%VP.list.length; VP.id=VP.list[VP.idx].id;
  loadPlayerVideo();
  try{ Snd.ensure(); Snd.tick(true); }catch(e){}
}
function toggleVideoSound(){
  VP.sound=!VP.sound;
  var vid=$('#vpVideo');
  if(vid){
    vid.muted=!VP.sound;
    if(!vid.muted){ try{ vid.volume=1; var p=vid.play(); if(p&&p.catch) p.catch(function(){}); }catch(e){} }
  }
  paintPlayerLabels();
  try{ Snd.tick(true); }catch(e){}
}
function pickPlayingPit(){
  var v=VP.list[VP.idx]; if(!v||v.cat!=='pit') return false;
  CFG.pitTheme=v.id; saveCfg('pitTheme');
  buildTheatre(); paintPlayerLabels();
  try{ Snd.tick(true); }catch(e){}
  return true;
}

/* ---------- 레이스 출발 직전 피트 스톱 인트로 ---------- */
function pitIntroWanted(opts){
  if(opts && opts.noPit) return false;
  if(videoMini()) return false;
  if(friendRace()) return false;
  if(CFG.pitIntro==='0') return false;
  if(CFG.hd==='0') return false;
  try{ if(/[?&]hd=0\b/.test(location.search)) return false; }catch(e){}
  try{ if(/[?&]vid=0\b/.test(location.search)) return false; }catch(e){}
  try{ if(navigator.onLine===false) return false; }catch(e){}
  return true;
}
function paintPitIntroLabels(){
  var bd=$('#piBadge'); if(bd) bd.textContent=T('pi_pre');
  var nm=$('#piName'); if(nm){ var pv=videoById(PIT_I.id); nm.textContent=pv?videoThemeName(pv):''; }
  var sk=$('#piSkip'); if(sk) sk.textContent=T('pi_skip');
  var ft=$('#piFoot'); if(ft) ft.textContent=T('pi_tap');
}
function startPitIntro(){
  var el=$('#pitIntro'), v=$('#piVideo');
  var id=pickPitTheme(), vv=videoById(id);
  if(!el||!v||!vv){ PIT_I.done=1; beginCountdown(); return; }
  PIT_I.on=true; PIT_I.id=id; PIT_I.t0=Date.now(); PIT_I.done=0;
  S.phase='pit';
  if(PIT_I.poll){ clearInterval(PIT_I.poll); PIT_I.poll=null; }
  if(PIT_I.maxT){ clearTimeout(PIT_I.maxT); PIT_I.maxT=null; }
  paintPitIntroLabels();
  try{ bgmStop(); Snd.engine(0,false); }catch(e){}
  el.classList.add('on'); el.setAttribute('aria-hidden','false');
  document.body.classList.add('pitIntroOn');
  v.setAttribute('poster', VID_DIR+vv.poster);
  v.src=VID_DIR+vv.file;
  v.muted=false;
  try{ v.currentTime=0; }catch(e){}
  var p=null; try{ p=v.play(); }catch(e){}
  if(p&&p.catch) p.catch(function(){
    if(PIT_I.on&&PIT_I.id===id){ v.muted=true; try{ var p2=v.play(); if(p2&&p2.catch) p2.catch(function(){}); }catch(e){} }
  });
  /* 안전장치: 2.4초가 지나도 영상이 시작하지 못하면(느린 회선·차단) 인트로를 닫고 카운트다운으로 */
  PIT_I.poll=setInterval(function(){
    if(!PIT_I.on||PIT_I.id!==id) return;
    if(Date.now()-PIT_I.t0>2400 && v.readyState<2 && v.currentTime<0.05){ endPitIntro(); }
  },120);
  PIT_I.maxT=setTimeout(function(){ if(PIT_I.on&&PIT_I.id===id) endPitIntro(); },15000);
}
function endPitIntro(){
  var was=PIT_I.on;
  PIT_I.on=false;
  if(PIT_I.poll){ clearInterval(PIT_I.poll); PIT_I.poll=null; }
  if(PIT_I.maxT){ clearTimeout(PIT_I.maxT); PIT_I.maxT=null; }
  var el=$('#pitIntro'), v=$('#piVideo');
  if(el){ el.classList.remove('on'); el.setAttribute('aria-hidden','true'); }
  document.body.classList.remove('pitIntroOn');
  if(v){ try{ v.pause(); }catch(e){} try{ v.removeAttribute('src'); v.load(); }catch(e){} }
  if(PIT_I.done) return;
  PIT_I.done=1;
  if(was && S.phase==='pit' && document.body.getAttribute('data-screen')==='race') beginCountdown();
}
/* v54: 3·2·1 카운트다운 시작 — 피트 스톱 인트로가 끝나거나 건너뛴 뒤 여기로 온다 */
function beginCountdown(){
  S.phase='count'; S.countT=CD_TOTAL; S.cdN=3; S.cdStep=1; S.paused=false;
  cdShow('3'); Snd.cdBeep(3);
  showProblem();
  updateHud(true);
  paintSceneTag(PRESETS[SCENES[0].pi],0);
  Snd.ensure(); Snd.startEngine(); Snd.preloadCheer(); Snd.preloadWow();
  if(CFG.bgm==='1'){ Snd.style=CFG.style; bgmStart(true); }
  else bgmStop();
}
function bindVideoUI(){
  var thBtn=$('#theatreBtn');
  if(thBtn) thBtn.addEventListener('click',function(e){ e.preventDefault(); e.stopPropagation(); try{ Snd.ensure(); Snd.tick(true); }catch(er){} openTheatre('pit'); },false);
  var thClose=$('#theatreClose'); if(thClose) thClose.addEventListener('click',function(){ closeSheet('theatreSheet'); },false);
  var tabs=document.querySelectorAll('.thTab');
  for(var i=0;i<tabs.length;i++) (function(b){ b.addEventListener('click',function(){ try{ Snd.ensure(); Snd.tick(true); }catch(er){} setTheatreTab(b.getAttribute('data-tab')); },false); })(tabs[i]);
  var vx=$('#vpClose'); if(vx) vx.addEventListener('click',function(){ closeVideo(); },false);
  var vn=$('#vpNext'); if(vn) vn.addEventListener('click',function(){ nextVideo(); },false);
  var vs=$('#vpSound'); if(vs) vs.addEventListener('click',function(){ toggleVideoSound(); },false);
  var vp=$('#vpPick'); if(vp) vp.addEventListener('click',function(){ pickPlayingPit(); },false);
  var vid=$('#vpVideo');
  if(vid){
    vid.addEventListener('error',function(){
      if(!VP.on) return;
      var o=false; try{ o=(navigator.onLine===false); }catch(e){}
      showPlayerMsg(T(o?'vp_err_offline':'vp_err'));
    },false);
  }
  var pitTog=$('#pitIntroTog');
  if(pitTog) pitTog.addEventListener('click',function(){
    CFG.pitIntro=(CFG.pitIntro==='0')?'1':'0'; saveCfg('pitIntro');
    try{ Snd.ensure(); Snd.tick(true); }catch(e){}
    buildHome();
  },false);
  var pi=$('#pitIntro'); if(pi) pi.addEventListener('click',function(){ endPitIntro(); },false);
  var psk=$('#piSkip'); if(psk) psk.addEventListener('click',function(e){ e.stopPropagation(); endPitIntro(); },false);
  var piv=$('#piVideo'); if(piv){
    piv.addEventListener('ended',function(){ if(PIT_I.on) endPitIntro(); },false);
    piv.addEventListener('error',function(){ if(PIT_I.on) endPitIntro(); },false);
  }
}
"""
rep("\nfunction init(){\n  loadCfg();", "\n" + JS + "\nfunction init(){\n  loadCfg();", 1, 'js-block')

# __mgr 검수 API + start(opts)
rep("    start:function(){ startRace(); },",
    "    start:function(o){ startRace(o||{}); },", 1, 'mgr-start')
MGR_EXTRA = r"""    /* ── v54 검수용: 🎬 HD 영상 극장 · 피트 테마 · 피트 스톱 인트로 ── */
    videoCount:function(){ return VIDEOS.length; },
    videos:function(){ return VIDEOS.map(function(v){ return { id:v.id, cat:v.cat, secs:v.secs, theme:v.theme, themeEn:v.themeEn, file:v.file, poster:v.poster, formula:v.formula, answer:v.answer }; }); },
    theatre:function(){
      var list=$('#thList'), tp=$('#thTabPit'), tt=$('#thTabTrack');
      var cards=[];
      if(list){ var cs=list.querySelectorAll('.vCard'); for(var i=0;i<cs.length;i++){ var c=cs[i], im=c.querySelector('.vThumb img'), pk=c.querySelector('.vPick'); cards.push({ id:c.getAttribute('data-id'), on:c.classList.contains('on'), name:(c.querySelector('.vName')||{}).textContent||'', dur:(c.querySelector('.vDur')||{}).textContent||'', form:(c.querySelector('.vForm')||{}).textContent||'', ans:(c.querySelector('.vAns')||{}).textContent||'', img:im?(im.getAttribute('src')||''):'', imgOk:!!(im&&im.complete&&im.naturalWidth>0), imgNw:im?im.naturalWidth:0, imgDisp:im?getComputedStyle(im).display:'', pick:pk?pk.textContent:'', pickOn:!!(pk&&pk.classList.contains('on')) }); } }
      return { open:sheetOn('theatreSheet'), tab:THEATRE.tab,
        pit:{ on:!!(tp&&tp.classList.contains('on')), text:tp?tp.textContent:'' },
        track:{ on:!!(tt&&tt.classList.contains('on')), text:tt?tt.textContent:'' },
        now:$('#thNowTxt')?$('#thNowTxt').textContent:'', nowShown:!!($('#thNow')&&getComputedStyle($('#thNow')).display!=='none'),
        sub:$('#thSub')?$('#thSub').textContent:'', mini:videoMini(), miniShown:!!($('#thMini')&&$('#thMini').classList.contains('on')),
        count:cards.length, cards:cards };
    },
    openTheatre:function(t){ openTheatre(t||'pit'); return THEATRE.tab; },
    theatreTab:function(t){ setTheatreTab(t); return THEATRE.tab; },
    pickPit:function(id){ var r=selectPitTheme(id); return r?pitThemeId():null; },
    pitTheme:function(){ var id=pitThemeId(); var v=videoById(id); return { id:id, label:id==='random'?T('th_random'):videoThemeName(v), picked:pickPitTheme(), introOn:pitIntroWanted({}), cfg:CFG.pitTheme, cfgIntro:CFG.pitIntro }; },
    player:function(){
      var v=$('#vpVideo'), el=$('#vPlayer'), m=$('#vpMsg');
      return { open:!!(el&&el.classList.contains('on')), id:VP.id, idx:VP.idx, n:VP.list.length, title:$('#vpTitle')?$('#vpTitle').textContent:'', meta:$('#vpMeta')?$('#vpMeta').textContent:'',
        src:v?(v.currentSrc||v.getAttribute('src')||''):'', poster:v?(v.getAttribute('poster')||''):'', paused:v?v.paused:null, muted:v?v.muted:null,
        readyState:v?v.readyState:-1, cur:v?Math.round(v.currentTime*100)/100:0, dur:v?Math.round((v.duration||0)*100)/100:0, err:v&&v.error?v.error.code:0,
        msgShown:!!(m&&!m.hidden), msg:$('#vpMsgT')?$('#vpMsgT').textContent:'', sound:$('#vpSound')?$('#vpSound').textContent:'',
        pick:$('#vpPick')?{ hidden:$('#vpPick').hidden, text:$('#vpPick').textContent, on:$('#vpPick').classList.contains('on') } : null };
    },
    playVideo:function(id){ return openPlayer(id); },
    nextVideo:function(){ nextVideo(); return VP.id; },
    closeVideo:function(){ closeVideo(); return true; },
    toggleVideoSound:function(){ toggleVideoSound(); return VP.sound; },
    pickPlaying:function(){ return pickPlayingPit(); },
    pitIntro:function(){
      var el=$('#pitIntro'), v=$('#piVideo'), pv=videoById(PIT_I.id);
      return { on:!!(el&&el.classList.contains('on')), phase:S.phase, id:PIT_I.id, name:pv?videoThemeName(pv):'', src:v?(v.currentSrc||v.getAttribute('src')||''):'',
        muted:v?v.muted:null, readyState:v?v.readyState:-1, paused:v?v.paused:null, cur:v?Math.round(v.currentTime*100)/100:0, dur:v?Math.round((v.duration||0)*100)/100:0,
        skip:$('#piSkip')?$('#piSkip').textContent:'', badge:$('#piBadge')?$('#piBadge').textContent:'', foot:$('#piFoot')?$('#piFoot').textContent:'' };
    },
    skipPit:function(){ endPitIntro(); return S.phase; },
  };"""
rep("""      return cv.toDataURL('image/png');
    },
  };""",
"""      return cv.toDataURL('image/png');
    },
""" + MGR_EXTRA, 1, 'mgr-extra')

# ────────────────────────────────────────────────────────────────
# 12) init(): 영상 UI 배선
# ────────────────────────────────────────────────────────────────
rep("""  try{ applyEntryFromStudy(); }catch(e){}
  requestAnimationFrame(loop);""",
"""  try{ applyEntryFromStudy(); }catch(e){}
  try{ bindVideoUI(); }catch(e){}
  /* v54: ?theatre=pit|track 링크로 열면 홈에서 극장 시트를 바로 연다 */
  try{
    if(applyTheatreFromUrl()) buildHome();
  }catch(e){}
  requestAnimationFrame(loop);""", 1, 'init-bind')

# applyTheatreFromUrl 함수 — applyEntryFromStudy 정의 바로 앞에 붙인다
rep("""/* 공부방에서 들어오기 (?from=study&k=mul&lv=low&g=2&course=50) — 그 종류·난이도로 맞추고 바로 홈으로 */
function applyEntryFromStudy(){""",
"""/* v54: 🎬 영상 극장 바로 열기 (?theatre=pit|track) */
function applyTheatreFromUrl(){
  var q=null; try{ q=new URLSearchParams(location.search); }catch(e){ return false; }
  var t=q.get('theatre'); if(t!=='pit'&&t!=='track') return false;
  try{ openTheatre(t); }catch(e){ return false; }
  return true;
}
/* 공부방에서 들어오기 (?from=study&k=mul&lv=low&g=2&course=50) — 그 종류·난이도로 맞추고 바로 홈으로 */
function applyEntryFromStudy(){""", 1, 'theatre-url')

# ────────────────────────────────────────────────────────────────
# 13) 뒤로가기(안드로이드 back) — 극장 시트 · 플레이어 · 피트 스톱 인트로
# ────────────────────────────────────────────────────────────────
rep("var __MG_SHEETS = ['reviewSheet', 'boardSheet', 'garageSheet', 'setupSheet', 'hapSheet', 'soundSheet', 'friendSheet'];",
    "var __MG_SHEETS = ['reviewSheet', 'boardSheet', 'garageSheet', 'setupSheet', 'hapSheet', 'soundSheet', 'friendSheet', 'theatreSheet'];", 1, 'nav-sheets')
rep("""  if (__mgOn('pause')) { n++; }
  if (__mgOn('saveCard')) { n++; }   /* v34: 이어하기 카드도 한 겹 */""",
"""  if (__mgOn('pause')) { n++; }
  if (__mgOn('saveCard')) { n++; }   /* v34: 이어하기 카드도 한 겹 */
  if (__mgOn('vPlayer')) { n++; }    /* v54: 영상 플레이어 한 겹 */
  if (__mgOn('pitIntro')) { n++; }   /* v54: 피트 스톱 인트로 한 겹(뒤로가기 = 건너뛰기) */""", 1, 'nav-state')
rep("""function __navBack() {
  var i, el;
  /* 0) 이어하기 카드 → 닫기(처음부터) */""",
"""function __navBack() {
  var i, el;
  /* 0a) v54: 영상 플레이어 → 닫기 · 피트 스톱 인트로 → 건너뛰기(카운트다운) */
  if (__mgOn('vPlayer')) { closeVideo(); return; }
  if (__mgOn('pitIntro')) { endPitIntro(); return; }
  /* 0) 이어하기 카드 → 닫기(처음부터) */""", 1, 'nav-back')
rep("['reviewSheet', 'boardSheet', 'garageSheet', 'setupSheet', 'soundSheet', 'hapSheet', 'friendSheet', 'pause', 'saveCard'].forEach(function (id) {",
    "['reviewSheet', 'boardSheet', 'garageSheet', 'setupSheet', 'soundSheet', 'hapSheet', 'friendSheet', 'theatreSheet', 'vPlayer', 'pitIntro', 'pause', 'saveCard'].forEach(function (id) {", 1, 'nav-watch')

io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('patched v54 | steps', len(DONE), '| bytes', orig_len, '->', len(s.encode('utf-8')))
print('done:', ', '.join(DONE))
