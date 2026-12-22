#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v51 — 작은 세로 화면에서 안내 카드가 길어져도 한 화면 유지: fitBoard 적응 축소 + render 연결."""
import pathlib
PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
s = PUB.read_text(encoding='utf-8')


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


rep("""    var availW = Math.min(window.innerWidth, 560) - 24;
    var availH = window.innerHeight - 330;
    s = Math.floor(Math.min(availW - 26, availH));
    if (!isFinite(s) || s < 190) s = Math.max(190, Math.min(availW - 26, 320));
    bd.style.width = s + 'px';
    bd.style.height = s + 'px';
    box.style.width = (s + 22) + 'px';
  }""",
"""    var availW = Math.min(window.innerWidth, 560) - 24;
    var availH = window.innerHeight - 330;
    s = Math.floor(Math.min(availW - 26, availH));
    if (!isFinite(s) || s < 190) s = Math.max(190, Math.min(availW - 26, 320));
    bd.style.width = s + 'px';
    bd.style.height = s + 'px';
    box.style.width = (s + 22) + 'px';
    /* v51: 작은 세로 화면(320×568 등)에서 안내 카드가 길어져도 한 화면에 들어오게 판을 조금 줄인다 */
    try {
      for (var fitIt = 0; fitIt < 4; fitIt++) {
        var overH = document.documentElement.scrollHeight - window.innerHeight;
        if (overH <= 0) break;
        var ns = Math.max(170, s - overH - 2);
        if (ns >= s) break;
        s = ns;
        bd.style.width = s + 'px';
        bd.style.height = s + 'px';
        box.style.width = (s + 22) + 'px';
      }
    } catch (e) {}
  }""")

rep("""    acadKbSync();
  }

  /* v48 (CC-08): 키보드로 연습 체스판 두기 */""",
"""    if (A.view === 'play') { try { fitBoard(); } catch (e) {} }   /* v51: 안내 카드 길이에 맞춰 판 크기 보정 */
    acadKbSync();
  }

  /* v48 (CC-08): 키보드로 연습 체스판 두기 */""")

PUB.write_text(s, encoding='utf-8')
print('fit patch ok')
