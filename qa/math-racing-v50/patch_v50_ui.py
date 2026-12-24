#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v50 2단계: 모바일 UI·접근성 CSS 패치 + 버전 올림(v50)."""
import io

PATH = '/workspace/work/tmp-mr-v50/math-racing/index.html'
n = io.open(PATH, encoding='utf-8').read()
DONE = []

def rep(old, new, cnt=1, tag=''):
    global n
    c = n.count(old)
    assert c == cnt, 'ANCHOR %s count=%d want %d :: %r' % (tag, c, cnt, old[:120])
    n = n.replace(old, new, cnt)
    DONE.append(tag)

CSS = r'''/* ================================================================
   v50: 모바일 접근성 — 홈 넘침·잘림 0 · 터치 44px · 대비 4.5+ (기존 디자인 유지)
   ================================================================ */
/* 1) 홈: 내용이 화면보다 길어도 위가 잘리지 않게 — 남는 공간만 auto 마진으로 가운데 정렬 */
.lobby{justify-content:flex-start}
.lobby>.lbTop{margin-top:auto}
.lobby>.secRow{margin-bottom:auto}
/* 2) 터치 대상 ≥44px */
.homeGear{width:44px;height:44px;border-radius:13px;font-size:21px}
#modeSegRow button{min-height:44px;padding:7px 9px}
.secBtn{min-height:44px}
.raceBtn{min-height:44px}
.setupBtn{min-height:44px}
#camBtn,#pauseBtn{width:44px;height:44px;border-radius:12px;font-size:14px}
#pauseBtn.ready{width:auto;min-width:44px;padding:0 10px;font-size:11px}
#comboRow{min-height:44px}
#comboRow .cchip{height:34px}
.chip{min-height:44px}
.chips.lv .chip{min-height:44px;padding:9px 13px}
.chips.bgm .chip{min-height:44px;padding:9px 10px}
.chip.course{padding:9px 14px}
.seg button{min-height:44px;padding:10px 13px}
.tog{min-height:44px;min-width:56px;padding:10px 12px}
.togRow{min-height:52px}
.togRow small{display:block}
.rRematch{min-height:44px}
.rStudy{min-height:44px}
.rbtns .big,.rbtns .ghost,.rRematch,.rStudy{min-height:44px}
.chalBtn{min-height:44px}
.pcStep button{min-height:44px;padding:9px 11px}
#codeGo{min-height:44px;padding:9px 13px}
#codeIn{min-height:44px}
/* 3) 대비 4.5:1 — 흰 글씨가 올라가는 핑크/틸 버튼 바탕을 살짝 깊게 */
.raceBtn,.big{background:linear-gradient(180deg,#d81b60,#a80d5c 60%,#7a0943)}
.chip.on{background:linear-gradient(180deg,#d81b60,#a30d5a)}
.tab.on{background:linear-gradient(180deg,#d81b60,#a30d5c)}
.revBtn .rvN{background:linear-gradient(180deg,#d81b60,#a30d5c)}
.rStudy{background:linear-gradient(135deg,#1f7a6e,#15594f)}
.setupChip i{color:#bdb4d8}
#choices .ans.cxlock{color:#e39aa5}
#floaters{overflow:hidden;padding:0 6px;box-sizing:border-box}
/* 4) 세로가 짧은 화면: 홈이 스크롤 없이 한 화면에 (44px 터치 유지) */
@media (max-height:640px){
  .lobby{gap:5px}
  .stage{height:clamp(118px,23vh,200px)}
  .lbTitle{font-size:clamp(24px,6.8vw,30px)}
  .setupChip{padding:9px 8px}
}
</style>'''
rep('</style>', CSS, 1, 'v50-css')

rep("var MG_VER='v49';", "var MG_VER='v50';", 1, 'MG_VER')

io.open(PATH, 'w', encoding='utf-8', newline='').write(n)
print('UI PATCHED', len(DONE), DONE)

# sw.js 버전 올림
SW = '/workspace/work/tmp-mr-v50/math-racing/sw.js'
s = io.open(SW, encoding='utf-8').read()
old = "const CACHE = 'math-racing-v49';   /* v49: 14단원 문제·보기·해설 전면 고도화(원인 라벨 오개념·단계별 계산 해설·정수 보기) + 오답 해설 패널·약점 보드 가독성·터치 44px */"
new = "const CACHE = 'math-racing-v50';   /* v50: 문제·해설 정확도(독립 수학 검산 12,000·등식 4,800) · 숫자 뒤 조사·오답 라벨 정합성 전수 수정 + 모바일 터치 44px·대비 4.5+·홈 넘침/잘림 수정 */"
assert s.count(old) == 1, 'sw cache anchor'
s = s.replace(old, new, 1)
io.open(SW, 'w', encoding='utf-8', newline='').write(s)
print('SW updated')
