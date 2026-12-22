#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 — 320×568 한 화면 맞춤: 좁은 화면 간격·부제 축약."""
import pathlib
PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
s = PUB.read_text(encoding='utf-8')


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)

rep("""@media (max-width:340px) and (orientation:portrait){
  .acadhd h1{font-size:19px}
  .acadhd p{font-size:10.5px}
  .acadmsg{padding:11px 12px; font-size:12px; line-height:1.5}
  .acadmsg b{font-size:13px}
  .acadmsg .princip{font-size:11.5px; padding:6px 8px}""",
"""@media (max-width:340px) and (orientation:portrait){
  main.acad{gap:6px}
  .acadhd h1{font-size:19px}
  .acadhd p{font-size:10.5px}
  .acadplay{gap:5px}
  .acadmsg{padding:10px 12px; font-size:12px; line-height:1.45; gap:4px}
  .acadmsg b{font-size:13px}
  .acadmsg .princip{font-size:11.5px; padding:6px 8px; margin-top:4px; line-height:1.4}""")

rep("""    if (sub) sub.textContent = T('기초 레슨 ' + DATA.lessons.length + ' · 전술 퍼즐 ' + DATA.puzzles.length + ' · 명국 ' + masterGames().length + '선', DATA.lessons.length + ' lessons · ' + DATA.puzzles.length + ' tactics puzzles · ' + masterGames().length + ' master games');""",
"""    var narrow = false; try { narrow = window.innerWidth <= 350; } catch (e) {}
    var subKo = narrow ? ('레슨 ' + DATA.lessons.length + ' · 퍼즐 ' + DATA.puzzles.length + ' · 명국 ' + masterGames().length + '선')
                       : ('기초 레슨 ' + DATA.lessons.length + ' · 전술 퍼즐 ' + DATA.puzzles.length + ' · 명국 ' + masterGames().length + '선');
    var subEn = narrow ? (DATA.lessons.length + ' lessons · ' + DATA.puzzles.length + ' puzzles · ' + masterGames().length + ' master games')
                       : (DATA.lessons.length + ' lessons · ' + DATA.puzzles.length + ' tactics puzzles · ' + masterGames().length + ' master games');
    if (sub) sub.textContent = T(subKo, subEn);""")

PUB.write_text(s, encoding='utf-8')
print('tweak ok')
