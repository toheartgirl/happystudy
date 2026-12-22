#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — 배움 교실 UI 고도화 CSS 블록 추가."""
import pathlib

PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
s = PUB.read_text(encoding='utf-8')

anchor = "  main.acad.is-play .acbtn{padding:8px 3px; font-size:10.5px; border-radius:11px}\n}\n\n</style>"
assert s.count(anchor) == 1

CSS = r"""
/* ============================================================
   ✨ v51: 배움 교실 · 명국 해설 · 공부대전 UI 고도화
   · 타이포 위계(머리글 → 문제 머리 → 안내 → 본문 → 핵심 원리)
   · 대비 4.5:1+ — 보조 글자(--ink-3)를 교실 안에서만 진하게
   · 터치 영역 44px+ (뒤로가기·언어·난이도 칩·시나리오 칩·조작 버튼)
   ============================================================ */
main.acad{--ink-3:#5F6184; --acad-good:#0F7A49; --acad-bad:#B02A42}
@media (prefers-color-scheme: dark){
  main.acad{--ink-3:#A6A8CE; --acad-good:#7CC79E; --acad-bad:#FF9BB0}
}
/* 머리글 */
.acadhd{gap:8px; padding:0 2px}
.acadhd h1{font-size:21px; letter-spacing:-.4px}
.acadhd p{margin-top:3px; font-size:11.5px}
.acadhd .backtitle{width:44px; height:44px; min-width:44px; min-height:44px; font-size:20px}
.acadhd .iconbtn{width:44px; height:44px; font-size:17px}
.acadhd .langbtn{min-height:44px; padding:0 4px; font-size:11.5px}
.acadhd .langbtn b{padding:5px 7px}
.acadhd .langbtn i{font-size:10px}
/* 진행 막대 */
.acadprog{padding:9px 12px; font-size:12px}
.acadprog b{font-size:12.5px}
/* 허브 카드 */
.acadresume{padding:14px 14px; gap:11px}
.acadresume .tx b{font-size:18px}
.acadresume .tx i{font-size:11.5px; line-height:1.3}
.acadresume .ic{width:38px; height:38px; font-size:17px}
.acadresume .go{font-size:22px}
.acadscn{gap:6px}
.acadscnlb{font-size:11px}
.acadscnbtn{min-height:44px; padding:8px 13px; font-size:11.5px}
/* 탭 */
.acadtab{padding:9px 11px; min-height:52px; justify-content:center}
.acadtab b{font-size:12.5px}
.acadtab i{font-size:11px}
/* 갈래별 원리 카드 · 문제 목록 */
.acadsec h2{font-size:12.5px; margin:4px 0 7px}
.acadcard{padding:11px 11px; gap:8px}
.acadcard .tx b{font-size:12.5px; line-height:1.3}
.acadcard .tx i{font-size:11px; margin-top:3px}
.acadcard.cat{min-height:64px}
.acadcard.cat .tx b{font-size:13px}
.acadlist{gap:6px}
.acadlist .row{padding:12px 12px; min-height:46px; gap:9px}
.acadlist .row .no{width:26px; height:26px; font-size:11px}
.acadlist .row .tx{font-size:12.5px}
.acadlist .row .lv{font-size:10.5px; padding:3px 8px}
.acadlist .row.masterrow{padding:12px 12px; min-height:56px}
.acadlist .row.masterrow .tx b{font-size:13px}
.acadlist .row.masterrow .tx i{font-size:11px}
.masternote{font-size:11.5px}
/* 플레이 머리 · 난이도 칩 */
.acadbar{gap:8px}
.acadbar .iconbtn{width:44px; height:44px; font-size:17px}
.acadbar .ttl b{font-size:14px}
.acadbar .ttl i{font-size:11px; margin-top:2px}
.acadbar .cnt{font-size:12px}
.acadlv{min-height:44px; padding:8px 14px; font-size:11.5px}
/* 안내 메시지 카드 */
.acadmsg{padding:13px 14px; font-size:13px; line-height:1.55; gap:5px}
.acadmsg b{font-size:14.5px; line-height:1.3}
.acadmsg .whylb{font-size:11.5px; font-weight:800; letter-spacing:-.2px; color:var(--ink-3); margin-top:2px}
.acadmsg .whybody{font-weight:600; color:var(--ink)}
.acadmsg.good{border-color:rgba(15,122,73,.5)}
.acadmsg.good b{color:var(--acad-good)}
.acadmsg.bad{border-color:rgba(176,42,66,.5)}
.acadmsg.bad b{color:var(--acad-bad)}
.acadmsg .hintline{font-size:12.5px; margin-top:1px}
.acadmsg .princip{margin-top:6px; padding:8px 10px; border-radius:11px; background:rgba(124,131,188,.14); box-shadow:inset 0 0 0 1px rgba(86,88,138,.14); font-size:12.5px; font-weight:700; line-height:1.45; color:var(--ink)}
@media (prefers-color-scheme: dark){ .acadmsg .princip{background:rgba(142,149,204,.18); box-shadow:inset 0 0 0 1px rgba(190,192,240,.16)} }
.acadmsg .rvrow{font-size:11.5px; padding:6px 8px}
/* 조작 버튼 */
.acbtn{min-height:48px; padding:12px 8px; font-size:12.5px; border-radius:15px}
.acbtn.on{color:var(--acad-good); border-color:rgba(15,122,73,.6)}
/* 명국 승급 버튼 */
.acadmpbtn{min-height:62px; padding:8px 2px}
.acadmpbtn span{font-size:11px}
.pgnfallback .pgntip{font-size:11.5px}
/* 아주 작은 세로 화면(320×568) — 여백만 살짝 줄여 한 화면에 가깝게 */
@media (max-width:340px) and (orientation:portrait){
  .acadhd h1{font-size:19px}
  .acadhd p{font-size:10.5px}
  .acadmsg{padding:11px 12px; font-size:12px; line-height:1.5}
  .acadmsg b{font-size:13px}
  .acadmsg .princip{font-size:11.5px; padding:6px 8px}
  .acbtn{min-height:46px; font-size:11.5px}
  .acadresume{padding:12px 12px}
  .acadresume .tx b{font-size:17px}
  .acadresume .tx i{font-size:10.5px}
  .acadscnbtn{font-size:10.5px; padding:7px 10px}
  .acadcard .tx b{font-size:11.5px}
  .acadcard .tx i{font-size:10px}
  .acadlist .row .tx{font-size:11.5px}
  .acadtab b{font-size:11.5px}
}
/* 가로로 짧은 화면(740×360 등) — 조작 버튼 44px·글자 키우되 한 화면 유지 */
@media (orientation: landscape) and (max-height: 500px){
  main.acad.is-play .acadhd{gap:6px}
  main.acad.is-play .acadhd h1{font-size:13px}
  main.acad.is-play .acadhd .backtitle{width:40px; height:40px; min-width:40px; min-height:40px; font-size:18px}
  main.acad.is-play .acadhd .langbtn{min-height:40px; font-size:10.5px}
  main.acad.is-play .acadhd .langbtn b{padding:4px 6px}
  main.acad.is-play .acadbar .iconbtn{width:40px; height:40px; font-size:15px}
  main.acad.is-play .acadbar .ttl b{font-size:12.5px}
  main.acad.is-play .acadbar .ttl i{font-size:10px}
  main.acad.is-play .acadbar .cnt{font-size:11px}
  main.acad.is-play .acadlv{min-height:36px; padding:6px 10px; font-size:10.5px}
  main.acad.is-play .acadmsg{padding:8px 10px; font-size:11.5px; line-height:1.42; gap:3px}
  main.acad.is-play .acadmsg b{font-size:12.5px}
  main.acad.is-play .acadmsg .whylb{font-size:10px}
  main.acad.is-play .acadmsg .hintline{font-size:11px}
  main.acad.is-play .acadmsg .princip{font-size:10.5px; padding:5px 7px; margin-top:4px}
  main.acad.is-play .acadacts{gap:5px}
  main.acad.is-play .acbtn{min-height:44px; padding:8px 3px; font-size:11px; border-radius:12px}
  main.acad.is-play .acadmpbtn{min-height:48px}
  main.acad:not(.is-play) .acadhd .backtitle{width:44px; height:44px}
  main.acad:not(.is-play) .acadscnbtn{min-height:38px; padding:6px 10px; font-size:10.5px}
}

"""
s = s.replace(anchor, "  main.acad.is-play .acbtn{padding:8px 3px; font-size:10.5px; border-radius:11px}\n}\n" + CSS + "</style>")
PUB.write_text(s, encoding='utf-8')
print('CSS appended;', len(s))
