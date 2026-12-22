#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""고양이 체스 v51 — 배움 교실 JS/CSS UI 고도화 패치 적용."""
import pathlib

PUB = pathlib.Path('/workspace/work/happystudy/cat-chess/index.html')
s = PUB.read_text(encoding='utf-8')


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


# ── 1) 조사 도우미: 한국어 기물 이름 (언어와 무관하게 ko 문장에 사용) ──
rep("  function pieceName(t) { var a = PIECE[t] || PIECE.p; return isEn() ? a[1] : a[0]; }",
    "  function pieceName(t) { var a = PIECE[t] || PIECE.p; return isEn() ? a[1] : a[0]; }\n"
    "  function pieceNameKo(t) { var a = PIECE[t] || PIECE.p; return a[0]; }        /* v51: ko 문장 전용 이름 */\n"
    "  function pieceNameEn(t) { var a = PIECE[t] || PIECE.p; return a[1]; }        /* v51: en 문장 전용 이름 */")

# ── 2) sMoveWhy 조사·언어 정리 ──
rep("    if (g >= 300) {\n      var ft = st.b[m.to] ? st.b[m.to].t : (m.epCap ? 'p' : null);\n      if (ft) return { ko: '공짜 ' + pieceName(ft) + '를 잡는 수예요. 기물 이득이에요.', en: 'It grabs a free ' + pieceName(ft) + ' — material gain.' };\n    }",
    "    if (g >= 300) {\n      var ft = st.b[m.to] ? st.b[m.to].t : (m.epCap ? 'p' : null);\n      if (ft) return { ko: '공짜 ' + josa(pieceNameKo(ft), '을', '를') + ' 잡는 수예요. 기물 이득이에요.', en: 'It grabs a free ' + pieceNameEn(ft).toLowerCase() + ' — material gain.' };\n    }")
rep("    if (fk) {\n      var names = sForkNames(fk);\n      return { ko: '포크! ' + names.join(', ') + jsuf(names[names.length - 1], '을', '를') + ' 동시에 노려요.', en: 'A fork on ' + names.join(' and ') + '.' };\n    }",
    "    if (fk) {\n      var namesKo = fk.hits.map(function (hh) { return pieceNameKo(hh.t); });\n      var namesEn = fk.hits.map(function (hh) { return pieceNameEn(hh.t).toLowerCase(); });\n      return { ko: '포크! ' + namesKo.join(', ') + jsuf(namesKo[namesKo.length - 1], '을', '를') + ' 동시에 노려요.', en: 'A fork on ' + namesEn.join(' and ') + '.' };\n    }")
rep("    if (lt && lt.kind === 'skewer') return { ko: '스큐어! 체크 뒤에 있는 ' + pieceName(lt.back.t) + '을 노려요.', en: 'A skewer — the ' + pieceName(lt.back.t) + ' behind the king falls.' };\n    if (lt && lt.kind === 'pin') return { ko: '핀! ' + sqName(lt.front.sq) + '의 ' + pieceName(lt.front.t) + '을 묶어 둬요.', en: 'A pin on the ' + pieceName(lt.front.t) + '.' };",
    "    if (lt && lt.kind === 'skewer') return { ko: '스큐어! 체크 뒤에 있는 ' + josa(pieceNameKo(lt.back.t), '을', '를') + ' 노려요.', en: 'A skewer — the ' + pieceNameEn(lt.back.t).toLowerCase() + ' behind the king falls.' };\n    if (lt && lt.kind === 'pin') return { ko: '핀! ' + sqName(lt.front.sq) + '의 ' + josa(pieceNameKo(lt.front.t), '을', '를') + ' 묶어 둬요.', en: 'A pin on the ' + pieceNameEn(lt.front.t).toLowerCase() + '.' };")

# ── 3) studyEval 조사·언어 정리 ──
rep("      out.tipKo = '공짜 ' + pieceName(ft) + '이 보였어요! ' + fs + '로 잡을 수 있었어요.';\n      out.tipEn = 'A free ' + pieceName(ft) + ' was there! ' + fs + ' could take it.';",
    "      out.tipKo = '공짜 ' + josa(pieceNameKo(ft), '이', '가') + ' 보였어요! ' + fs + '로 잡을 수 있었어요.';\n      out.tipEn = 'A free ' + pieceNameEn(ft).toLowerCase() + ' was there! ' + fs + ' could take it.';")
rep("        var hs = sqName(h.sq), hn = pieceName(h.t);\n        if (h.v >= 300) {\n          out.grade = 'blunder'; out.icon = '🙀'; out.tag = 'hang';\n          out.tipKo = '아차! ' + hs + '의 ' + hn + '이 공격받고 있는데 지켜 주는 말이 없어요. 상대가 그냥 잡을 수 있어요.';\n          out.tipEn = 'Oops! Your ' + hn + ' on ' + hs + ' is attacked and undefended — Black can just take it.';",
    "        var hs = sqName(h.sq), hnk = pieceNameKo(h.t), hne = pieceNameEn(h.t).toLowerCase();\n        if (h.v >= 300) {\n          out.grade = 'blunder'; out.icon = '🙀'; out.tag = 'hang';\n          out.tipKo = '아차! ' + hs + '의 ' + josa(hnk, '이', '가') + ' 공격받고 있는데 지켜 주는 말이 없어요. 상대가 그냥 잡을 수 있어요.';\n          out.tipEn = 'Oops! Your ' + hne + ' on ' + hs + ' is attacked and undefended — Black can just take it.';")
rep("        out.tipKo = hs + '의 ' + hn + '이 지켜지지 않고 있어요. 상대가 잡으면 손해예요.';\n        out.tipEn = 'Your ' + hn + ' on ' + hs + ' is undefended — Black could grab it for free.';",
    "        out.tipKo = hs + '의 ' + josa(hnk, '이', '가') + ' 지켜지지 않고 있어요. 상대가 잡으면 손해예요.';\n        out.tipEn = 'Your ' + hne + ' on ' + hs + ' is undefended — Black could grab it for free.';")
rep("      out.tipKo = josa(pieceName(pt), '을', '를') + ' 공짜로 잡았어요! 기물 이득이에요.';\n      out.tipEn = 'You won a ' + pieceName(pt) + ' for free — material gain!';",
    "      out.tipKo = josa(pieceNameKo(pt), '을', '를') + ' 공짜로 잡았어요! 기물 이득이에요.';\n      out.tipEn = 'You won a ' + pieceNameEn(pt).toLowerCase() + ' for free — material gain!';")
rep("      var dpn = pieceName(before.b[mv.from].t);\n      out.tipKo = '디스커버드 체크! ' + josa(dpn, '이', '가') + ' 비켜 준 덕분에 뒤의 말이 킹을 공격해요.';\n      out.tipEn = 'Discovered check! Moving your ' + dpn + ' lets the piece behind attack the king.';",
    "      var dpn = pieceNameKo(before.b[mv.from].t);\n      out.tipKo = '디스커버드 체크! ' + josa(dpn, '이', '가') + ' 비켜 준 덕분에 뒤의 말이 킹을 공격해요.';\n      out.tipEn = 'Discovered check! Moving your ' + pieceNameEn(before.b[mv.from].t).toLowerCase() + ' lets the piece behind attack the king.';")
rep("      var fkNames = sForkNames(fk), fpn = pieceName(after.b[mv.to].t);\n      out.grade = (fk.hits[0].t === 'k' || pvOf(fk.hits[0].t) >= 500) ? 'great' : 'good';\n      out.icon = '🍴'; out.tag = 'fork';\n      out.tipKo = '포크! ' + josa(fpn, '이', '가') + ' ' + fkNames.join(', ') + jsuf(fkNames[fkNames.length - 1], '을', '를') + ' 동시에 공격해요. 하나는 꼭 잡을 수 있어요.';\n      out.tipEn = 'Fork! Your ' + fpn + ' attacks ' + fkNames.join(' and ') + ' at once — one will fall!';",
    "      var fkNames = fk.hits.map(function (hh) { return pieceNameKo(hh.t); });\n      var fkNamesEn = fk.hits.map(function (hh) { return pieceNameEn(hh.t).toLowerCase(); });\n      var fpn = pieceNameKo(after.b[mv.to].t);\n      out.grade = (fk.hits[0].t === 'k' || pvOf(fk.hits[0].t) >= 500) ? 'great' : 'good';\n      out.icon = '🍴'; out.tag = 'fork';\n      out.tipKo = '포크! ' + josa(fpn, '이', '가') + ' ' + fkNames.join(', ') + jsuf(fkNames[fkNames.length - 1], '을', '를') + ' 동시에 공격해요. 하나는 꼭 잡을 수 있어요.';\n      out.tipEn = 'Fork! Your ' + pieceNameEn(after.b[mv.to].t).toLowerCase() + ' attacks ' + fkNamesEn.join(' and ') + ' at once — one will fall!';")
rep("      var sbk = pieceName(lt.back.t);\n      out.tipKo = '스큐어! 체크를 피하려고 킹이 움직이면 뒤에 있는 ' + josa(sbk, '을', '를') + ' 잡을 수 있어요.';\n      out.tipEn = 'Skewer! When the king steps out of check, the ' + sbk + ' behind it falls.';",
    "      var sbk = pieceNameKo(lt.back.t);\n      out.tipKo = '스큐어! 체크를 피하려고 킹이 움직이면 뒤에 있는 ' + josa(sbk, '을', '를') + ' 잡을 수 있어요.';\n      out.tipEn = 'Skewer! When the king steps out of check, the ' + pieceNameEn(lt.back.t).toLowerCase() + ' behind it falls.';")
rep("      var pfp = pieceName(lt.front.t);\n      out.grade = 'good'; out.icon = '📌'; out.tag = 'pin';\n      out.tipKo = '핀! ' + sqName(lt.front.sq) + '의 ' + josa(pfp, '은', '는') + ' 뒤의 킹을 가리고 있어서 움직이면 킹이 위험해져요. 묶어 두었어요.';\n      out.tipEn = 'Pin! The ' + pfp + ' on ' + sqName(lt.front.sq) + ' cannot move without exposing its king.';",
    "      var pfp = pieceNameKo(lt.front.t);\n      out.grade = 'good'; out.icon = '📌'; out.tag = 'pin';\n      out.tipKo = '핀! ' + sqName(lt.front.sq) + '의 ' + josa(pfp, '은', '는') + ' 뒤의 킹을 가리고 있어서 움직이면 킹이 위험해져요. 묶어 두었어요.';\n      out.tipEn = 'Pin! The ' + pieceNameEn(lt.front.t).toLowerCase() + ' on ' + sqName(lt.front.sq) + ' cannot move without exposing its king.';")
rep("        out.tipKo = '중앙 장악! ' + josa(pieceName(movedP.t), '이', '가') + ' 중앙 깊숙이 들어가 넓게 공격해요.';\n        out.tipEn = 'Centre control! Your ' + pieceName(movedP.t) + ' sits in the middle and controls many squares.';",
    "        out.tipKo = '중앙 장악! ' + josa(pieceNameKo(movedP.t), '이', '가') + ' 중앙 깊숙이 들어가 넓게 공격해요.';\n        out.tipEn = 'Centre control! Your ' + pieceNameEn(movedP.t).toLowerCase() + ' sits in the middle and controls many squares.';")
rep("        out.tipEn = 'Development! Bringing your ' + pieceName(movedP.t) + ' out early is an opening principle.';",
    "        out.tipEn = 'Development! Bringing your ' + pieceNameEn(movedP.t).toLowerCase() + ' out early is an opening principle.';")

# ── 4) studyAfterAI 조사·언어 정리 ──
rep("        out.ko = '아까 ' + sqName(lastHang.sq) + '의 ' + pieceName(lastHang.t) + '이 잡혔어요. “한 수 무르기”로 되돌려 다시 둬 보세요!';\n        out.en = 'Your ' + pieceName(lastHang.t) + ' on ' + sqName(lastHang.sq) + ' was taken. Tap “Undo move” and try again!';",
    "        out.ko = '아까 ' + sqName(lastHang.sq) + '의 ' + josa(pieceNameKo(lastHang.t), '이', '가') + ' 잡혔어요. “한 수 무르기”로 되돌려 다시 둬 보세요!';\n        out.en = 'Your ' + pieceNameEn(lastHang.t).toLowerCase() + ' on ' + sqName(lastHang.sq) + ' was taken. Tap “Undo move” and try again!';")
rep("        var names = sForkNames(fk);\n        out.icon = '⚠️'; out.kind = 'bad';\n        out.ko = '포크! 상대가 ' + names.join(', ') + jsuf(names[names.length - 1], '을', '를') + ' 동시에 공격해요. 하나만 지킬 수 있으니 더 비싼 말을 먼저 살려요.';\n        out.en = 'Fork! Black hits your ' + names.join(' and ') + ' at once — save the more valuable one.';",
    "        var names = fk.hits.map(function (hh) { return pieceNameKo(hh.t); });\n        var namesEn = fk.hits.map(function (hh) { return pieceNameEn(hh.t).toLowerCase(); });\n        out.icon = '⚠️'; out.kind = 'bad';\n        out.ko = '포크! 상대가 ' + names.join(', ') + jsuf(names[names.length - 1], '을', '를') + ' 동시에 공격해요. 하나만 지킬 수 있으니 더 비싼 말을 먼저 살려요.';\n        out.en = 'Fork! Black hits your ' + namesEn.join(' and ') + ' at once — save the more valuable one.';")
rep("        var lpn = pieceName(lt.front.t);\n        out.icon = '📌'; out.kind = 'bad';\n        out.ko = '핀! ' + sqName(lt.front.sq) + '의 내 ' + josa(lpn, '이', '가') + ' 킹을 가리고 있어서 움직이면 안 돼요. 먼저 핀을 풀거나 킹을 피해요.';\n        out.en = 'Pin! Your ' + lpn + ' on ' + sqName(lt.front.sq) + ' is pinned to your king — do not move it; unpin or step the king away.';",
    "        var lpn = pieceNameKo(lt.front.t);\n        out.icon = '📌'; out.kind = 'bad';\n        out.ko = '핀! ' + sqName(lt.front.sq) + '의 내 ' + josa(lpn, '이', '가') + ' 킹을 가리고 있어서 움직이면 안 돼요. 먼저 핀을 풀거나 킹을 피해요.';\n        out.en = 'Pin! Your ' + pieceNameEn(lt.front.t).toLowerCase() + ' on ' + sqName(lt.front.sq) + ' is pinned to your king — do not move it; unpin or step the king away.';")
rep("        out.ko = '스큐어! 체크를 피하면 뒤에 있는 내 ' + pieceName(lt.back.t) + '이 위험해요. 킹을 움직이면서 그 말도 지킬 방법을 찾아요.';\n        out.en = 'Skewer! After you answer the check, your ' + pieceName(lt.back.t) + ' behind the king is in danger.';",
    "        out.ko = '스큐어! 체크를 피하면 뒤에 있는 내 ' + josa(pieceNameKo(lt.back.t), '이', '가') + ' 위험해요. 킹을 움직이면서 그 말도 지킬 방법을 찾아요.';\n        out.en = 'Skewer! After you answer the check, your ' + pieceNameEn(lt.back.t).toLowerCase() + ' behind the king is in danger.';")
rep("      out.ko = '공짜 ' + pieceName(ft) + '이 보여요! 어느 말로 잡을 수 있을까요?';\n      out.en = 'A free ' + pieceName(ft) + ' is there — can you spot the capture?';",
    "      out.ko = '공짜 ' + josa(pieceNameKo(ft), '이', '가') + ' 보여요! 어느 말로 잡을 수 있을까요?';\n      out.en = 'A free ' + pieceNameEn(ft).toLowerCase() + ' is there — can you spot the capture?';")

# ── 5) setMsg: 라벨·핵심 원리 줄 지원 ──
rep("""  function setMsg(kind, head, body, extra) {
    var box = el('acadMsg');
    if (!box) return;
    box.className = 'acadmsg' + (kind ? ' ' + kind : '');
    box.innerHTML = '';
    if (head) { var b = document.createElement('b'); b.textContent = head; box.appendChild(b); }
    if (body) { var p = document.createElement('span'); p.textContent = body; box.appendChild(p); }
    if (extra) { var e2 = document.createElement('span'); e2.className = 'hintline'; e2.textContent = extra; box.appendChild(e2); }
  }""",
"""  function setMsg(kind, head, body, extra, princ, label) {
    var box = el('acadMsg');
    if (!box) return;
    box.className = 'acadmsg' + (kind ? ' ' + kind : '');
    box.innerHTML = '';
    if (head) { var b = document.createElement('b'); b.textContent = head; box.appendChild(b); }
    if (label) { var lb = document.createElement('span'); lb.className = 'whylb'; lb.textContent = label; box.appendChild(lb); }
    if (body) { var p = document.createElement('span'); p.className = 'whybody'; p.textContent = body; box.appendChild(p); }
    if (extra) { var e2 = document.createElement('span'); e2.className = 'hintline'; e2.textContent = extra; box.appendChild(e2); }
    if (princ) { var q = document.createElement('span'); q.className = 'princip'; q.textContent = princ; box.appendChild(q); }
  }""")

# ── 6) succeed: '왜 이 수가 정답일까요?' / '기억할 점' 라벨 ──
rep("""    if (A.isLesson) {
      var step = A.item.steps[A.step];
      setMsg('good', head, T(step.okKo, step.okEn));
    } else {
      setMsg('good', head, T(A.item.whyKo, A.item.whyEn));
    }""",
"""    if (A.isLesson) {
      var step = A.item.steps[A.step];
      setMsg('good', head, T(step.okKo, step.okEn), '', '', T('💡 기억할 점', '💡 Remember'));
    } else {
      setMsg('good', head, T(A.item.whyKo, A.item.whyEn), '', '', T('왜 이 수가 정답일까요?', 'Why is this the answer?'));
    }""")

# ── 7) fail: 초등 눈높이 핵심 한 줄 원리 ──
rep("""  function fail(mv, why) {
    A.tries++;
    setMsg('bad', T('조금 달라요.', 'Not quite.'), why, A.tries >= 1 ? T('💡 힌트를 눌러도 좋아요.', '💡 Tap Hint if you want a nudge.') : '');""",
"""  function fail(mv, why) {
    A.tries++;
    var pr = '';
    if (A.isLesson) {
      var g0 = (A.item.steps[A.step] || {}).goal || {};
      if (g0.t === 'goto') pr = T('⭐ 반짝이는 별 칸이 목표예요. 그 칸을 눌러 보세요.', '⭐ The glowing star square is the goal — tap it.');
      else if (g0.t === 'capture') pr = T('⭕ 빨간 테두리 친 적을 잡으면 돼요.', '⭕ Capture the enemy piece inside the dashed ring.');
      else if (g0.t === 'castle') pr = T('🏰 킹을 두 칸 옆으로 옮기면 캐슬링이에요.', '🏰 Move the king two squares sideways to castle.');
      else if (g0.t === 'promo') pr = T('👑 폰을 끝줄까지 보내면 승급해요.', '👑 Send the pawn to the last rank to promote.');
      else if (g0.t === 'mate1') pr = T('🎯 킹의 도망 칸을 모두 막고 체크하면 체크메이트예요.', '🎯 Check the king and cover every escape square for mate.');
    } else if (A.cat >= 0 && DATA.prins && DATA.prins[A.cat]) {
      pr = T('📐 핵심 원리 — ' + DATA.prins[A.cat].ko, '📐 Key idea — ' + DATA.prins[A.cat].en);
    }
    setMsg('bad', T('조금 달라요.', 'Not quite.'), why, A.tries >= 1 ? T('💡 힌트를 눌러도 좋아요.', '💡 Tap Hint if you want a nudge.') : '', pr);""")

# ── 8) 허브 부제에 명국 5선 포함 ──
rep("    if (sub) sub.textContent = T('기초 레슨 ' + DATA.lessons.length + ' · 전술 퍼즐 ' + DATA.puzzles.length, DATA.lessons.length + ' lessons · ' + DATA.puzzles.length + ' tactics puzzles');",
    "    if (sub) sub.textContent = T('기초 레슨 ' + DATA.lessons.length + ' · 전술 퍼즐 ' + DATA.puzzles.length + ' · 명국 ' + masterGames().length + '선', DATA.lessons.length + ' lessons · ' + DATA.puzzles.length + ' tactics puzzles · ' + masterGames().length + ' master games');")
rep('<p id="acadSub">기초 레슨 12 · 전술 퍼즐 200</p>',
    '<p id="acadSub">기초 레슨 12 · 전술 퍼즐 200 · 명국 5선</p>')

# ── 9) 버전 v51 ──
rep("    ver: 'v51',", "    ver: 'v51',")

PUB.write_text(s, encoding='utf-8')
print('JS patch applied;', len(s), 'chars')
