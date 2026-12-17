/* ==============================================================
   🎓 체스 배움 교실 (cat-chess v37)
   · 코스 1: 기물·규칙 실전 레슨 12단계
   · 코스 2: 체계적 전술 퍼즐 60문제 (5갈래 × 12)
   · 판·기물·소리는 대국 화면과 같은 것을 그대로 쓴다.
   ============================================================== */
var ACAD = (function () {
  'use strict';

  var KEY = 'catchess_academy_v1';
  var DATA = { cats: [], lessons: [], puzzles: [] };
  try {
    var nd = document.getElementById('ccAcadData');
    if (nd) DATA = JSON.parse(nd.textContent);
  } catch (e) {
    try { if (window.console) console.warn('academy data', e); } catch (e2) {}
  }

  var LV = ['초급', '중급', '심화'];
  var LV_EN = ['Basic', 'Medium', 'Hard'];
  var TOTAL = 0;

  var A = {
    open: false,
    view: 'hub',        /* hub | cat | play */
    cat: -1,
    item: null,         /* 현재 레슨 객체 또는 퍼즐 객체 */
    isLesson: false,
    step: 0,
    st: null,
    start: null,        /* 지금 문제의 시작 국면 */
    sel: -1,
    selMoves: [],
    last: null,
    phase: 'ask',       /* ask | reply | done */
    hint: false,
    tries: 0,
    mate2: false,
    cells: [],
    built: false,
    marks: {},
    solvedThis: false
  };

  var prog = loadProg();
  function loadProg() {
    try {
      var raw = localStorage.getItem(KEY);
      var o = raw ? JSON.parse(raw) : null;
      return (o && typeof o === 'object') ? o : {};
    } catch (e) { return {}; }
  }
  function saveProg() { try { localStorage.setItem(KEY, JSON.stringify(prog)); } catch (e) {} }
  function isSolved(id) { return !!prog[id]; }
  function markSolved(id) { if (!prog[id]) { prog[id] = Date.now(); saveProg(); } }
  function solvedCount() {
    var n = 0, k;
    for (k in prog) { if (Object.prototype.hasOwnProperty.call(prog, k)) n++; }
    return n;
  }
  function T(ko, en) { return isEn() ? en : ko; }
  function el(id) { return document.getElementById(id); }

  /* ---------- 표기 도우미 ---------- */
  var NAME = { k: ['킹', 'King'], q: ['퀸', 'Queen'], r: ['룩', 'Rook'], b: ['비숍', 'Bishop'], n: ['나이트', 'Knight'], p: ['폰', 'Pawn'] };
  function pn(t, col) {
    var a = NAME[t] || NAME.p;
    return isEn() ? (col === 'b' ? 'Black ' : 'White ') + a[1] : (col === 'b' ? '검은 ' : '흰 ') + a[0];
  }
  var ALG = { k: 'K', q: 'Q', r: 'R', b: 'B', n: 'N', p: 'P' };
  function sqName(i) { return 'abcdefgh'.charAt(i % 8) + (8 - ((i / 8) | 0)); }
  function sqFromName(s) { return (8 - parseInt(s.charAt(1), 10)) * 8 + (s.charCodeAt(0) - 97); }
  function sanOf(st0, mv) {
    var p = st0.b[mv.from];
    if (!p) return '?';
    var s = ALG[p.t] + sqName(mv.from) + '-' + sqName(mv.to);
    if (mv.castle) s = mv.castle === 'K' ? 'O-O' : 'O-O-O';
    var nb = applyMove(st0, mv);
    if (statusOf(nb) === 'mate') s += '#';
    else if (isAttacked(nb.b, kingSq(nb.b, nb.turn), nb.turn === 'w' ? 'b' : 'w')) s += '+';
    return s;
  }

  /* ---------- 국면 ---------- */
  function parseFen(fen) {
    var parts = String(fen).split(' ');
    var rows = parts[0].split('/');
    var b = new Array(64);
    for (var i = 0; i < 64; i++) b[i] = null;
    for (var r = 0; r < 8; r++) {
      var row = rows[r] || '8', f = 0;
      for (var j = 0; j < row.length; j++) {
        var ch = row.charAt(j);
        if (ch >= '1' && ch <= '8') { f += parseInt(ch, 10); continue; }
        var low = ch.toLowerCase();
        if (low === 'k' || low === 'q' || low === 'r' || low === 'b' || low === 'n' || low === 'p') {
          b[r * 8 + f] = { t: low, c: (ch === low) ? 'b' : 'w' };
        }
        f++;
      }
    }
    var cast = parts[2] || '-';
    var ep = (parts[3] && parts[3] !== '-') ? sqFromName(parts[3]) : -1;
    return {
      b: b, turn: (parts[1] === 'b') ? 'b' : 'w',
      cast: { wK: cast.indexOf('K') >= 0, wQ: cast.indexOf('Q') >= 0, bK: cast.indexOf('k') >= 0, bQ: cast.indexOf('q') >= 0 },
      ep: ep, half: 0, full: 1, cap: { w: [], b: [] }
    };
  }

  /* ---------- 기물 그림 ---------- */
  function breedOf(col) { return (col === 'b') ? opponent : playerBreed; }
  function paintPiece(node, t, col) {
    var br = breedOf(col);
    node.className = 'pc ' + (col === 'b' ? 'b' : 'w');
    node.setAttribute('data-t', t);
    pieceBg(node, br, t, col);
  }

  /* ---------- 판 ---------- */
  function buildBoard() {
    var bd = el('acadBoard');
    if (!bd) return;
    bd.innerHTML = '';
    A.cells = [];
    for (var i = 0; i < 64; i++) {
      var r = (i / 8) | 0, c = i % 8;
      var sq = document.createElement('div');
      sq.className = 'sq ' + (((r + c) % 2 === 0) ? 'l' : 'd');
      sq.setAttribute('role', 'gridcell');
      sq.setAttribute('data-i', String(i));
      var ring = document.createElement('i'); ring.className = 'ring';
      var pc = document.createElement('div'); pc.className = 'pc w'; pc.style.display = 'none';
      var bdg = document.createElement('span'); bdg.className = 'bdg'; bdg.style.display = 'none';
      var mk = document.createElement('i'); mk.className = 'mk'; mk.style.display = 'none';
      var star = document.createElement('span'); star.className = 'acadsq-star'; star.style.display = 'none'; star.textContent = '★';
      var mark = document.createElement('span'); mark.className = 'acadsq-ring'; mark.style.display = 'none';
      var hintSq = document.createElement('span'); hintSq.className = 'acadsq-hint'; hintSq.style.display = 'none';
      sq.appendChild(ring); sq.appendChild(pc); sq.appendChild(bdg); sq.appendChild(mk);
      sq.appendChild(star); sq.appendChild(mark); sq.appendChild(hintSq);
      bd.appendChild(sq);
      A.cells.push({ el: sq, ring: ring, pc: pc, bdg: bdg, mk: mk, star: star, mark: mark, hint: hintSq, t: '', c: '', bg: '' });
    }
    bd.addEventListener('click', onBoardClick);
    var cf = el('acadCoFile'), cr = el('acadCoRank');
    if (cf) { cf.innerHTML = ''; for (var k = 0; k < 8; k++) { var s = document.createElement('span'); s.textContent = 'abcdefgh'.charAt(k); cf.appendChild(s); } }
    if (cr) { cr.innerHTML = ''; for (var k2 = 0; k2 < 8; k2++) { var s2 = document.createElement('span'); s2.textContent = String(8 - k2); cr.appendChild(s2); } }
    A.built = true;
  }

  function fitBoard() {
    var box = el('acadBox'), wrap = el('acadBoxWrap');
    var bd = el('acadBoard');
    if (!box || !bd || !A.open) return;
    var availW = Math.min(window.innerWidth, 560) - 24;
    var availH = window.innerHeight - 330;
    var s = Math.floor(Math.min(availW - 26, availH));
    if (!isFinite(s) || s < 190) s = Math.max(190, Math.min(availW - 26, 320));
    bd.style.width = s + 'px';
    bd.style.height = s + 'px';
    box.style.width = (s + 22) + 'px';
  }

  function render() {
    if (!A.st) return;
    var st = A.st;
    var kSqW = kingSq(st.b, 'w'), kSqB = kingSq(st.b, 'b');
    var dangerW = (st.turn === 'w') && kSqW >= 0 && isAttacked(st.b, kSqW, 'b');
    var dangerB = (st.turn === 'b') && kSqB >= 0 && isAttacked(st.b, kSqB, 'w');
    var selSet = {};
    for (var z = 0; z < A.selMoves.length; z++) selSet[A.selMoves[z].to] = A.selMoves[z];
    for (var i = 0; i < 64; i++) {
      var cell = A.cells[i], p = st.b[i];
      var r = (i / 8) | 0, c = i % 8;
      var cls = 'sq ' + (((r + c) % 2 === 0) ? 'l' : 'd');
      if (A.last && i === A.last.from) cls += ' last';
      if (A.last && i === A.last.to) cls += ' last lastTo';
      if (i === A.sel) cls += ' sel' + (p && p.c === 'b' ? ' c' : '');
      if (p && p.c === 'b') cls += ' b';
      if (dangerW && i === kSqW) cls += ' chk';
      if (dangerB && i === kSqB) cls += ' chk';
      cell.el.className = cls;
      if (p) {
        if (cell.t !== p.t || cell.c !== p.c) {
          paintPiece(cell.pc, p.t, p.c);
          cell.t = p.t; cell.c = p.c;
          cell.bg = breedOf(p.c);
        }
        cell.pc.style.display = '';
        cell.bdg.style.display = '';
        if (cell.bdg.textContent !== ALG[p.t]) cell.bdg.textContent = ALG[p.t];
        cell.ring.style.display = '';
        cell.ring.className = 'ring' + (p.c === 'w' ? '' : ' opp');
      } else {
        cell.pc.style.display = 'none';
        cell.bdg.style.display = 'none';
        cell.ring.style.display = 'none';
        cell.t = ''; cell.c = '';
      }
      var mv = selSet[i];
      if (hintsOn && mv && A.phase !== 'done') { cell.mk.style.display = ''; cell.mk.className = 'mk' + (p ? ' cap' : ''); }
      else cell.mk.style.display = 'none';
      var kind = A.marks[i];
      cell.star.style.display = (kind === 'star') ? '' : 'none';
      cell.mark.style.display = (kind === 'ring') ? '' : 'none';
      cell.hint.style.display = (A.hint && A.hintSq === i) ? '' : 'none';
    }
  }

  function onBoardClick(ev) {
    var t = ev.target;
    var bd = el('acadBoard');
    while (t && t !== bd && !(t.getAttribute && t.getAttribute('data-i') !== null)) t = t.parentNode;
    if (!t || t === bd) return;
    onCell(parseInt(t.getAttribute('data-i'), 10));
  }

  function onCell(i) {
    if (A.phase === 'done' || A.phase === 'reply' || !A.st) return;
    var p = A.st.b[i];
    if (A.sel >= 0) {
      for (var z = 0; z < A.selMoves.length; z++) {
        if (A.selMoves[z].to === i) { doMove(A.selMoves[z]); return; }
      }
    }
    if (p && p.c === 'w') {
      A.sel = i;
      var all = legalMoves(A.st), list = [];
      for (var k = 0; k < all.length; k++) if (all[k].from === i) list.push(all[k]);
      A.selMoves = list;
      sfx('tap');
      render();
    } else {
      A.sel = -1; A.selMoves = [];
      render();
    }
  }

  function doMove(mv0) {
    var mv = mv0;
    if (mv.promo) {
      /* 교실에서는 퀸 승급으로 둔다 */
      mv = { from: mv.from, to: mv.to, promo: 'q' };
    }
    var before = A.st;
    var captured = !!before.b[mv.to] || !!mv.epCap;
    A.prevSt = before;
    A.sel = -1; A.selMoves = [];
    A.last = { from: mv.from, to: mv.to };
    A.st = applyMove(before, mv);
    if (mv.promo) sfx('promote');
    else if (mv.castle) sfx('castle');
    else if (captured) sfx('capture');
    else sfx('move');
    judge(mv, before);
  }

  /* ---------- 판정 (앱의 합법수·체크·메이트 함수 사용) ---------- */
  function pval(t) { return PVAL[TYPE_CODE[t]] || 0; }
  function matOf(s, col) {
    var m = 0;
    for (var i = 0; i < 64; i++) { var p = s.b[i]; if (p && p.c === col) m += pval(p.t); }
    return m;
  }
  function seeGain(s0, mv, depth) {
    if ((depth || 0) > 4) return 0;
    var cap = 0;
    if (mv.epCap) cap = 100;
    else if (s0.b[mv.to]) cap = pval(s0.b[mv.to].t);
    if (mv.promo) cap += pval(mv.promo) - 100;
    var ns = applyMove(s0, mv);
    var best = 0, lm = legalMoves(ns);
    for (var i = 0; i < lm.length; i++) {
      var m = lm[i];
      if (m.to !== mv.to) continue;
      if (m.promo) continue;
      var g = seeGain(ns, m, (depth || 0) + 1);
      if (g > best) best = g;
    }
    return cap - best;
  }
  function maxSee(s) {
    var best = -99999, lm = legalMoves(s);
    for (var i = 0; i < lm.length; i++) {
      var g = seeGain(s, lm[i], 0);
      if (g > best) best = g;
    }
    return best;
  }
  function mate1Here(s) {
    var lm = legalMoves(s);
    for (var i = 0; i < lm.length; i++) {
      if (statusOf(applyMove(s, lm[i])) === 'mate') return true;
    }
    return false;
  }
  function goalMate2(before, mv) {
    var nb = applyMove(before, mv);
    var res = statusOf(nb);
    if (res !== 'play') return false;
    var lm = legalMoves(nb);
    if (!lm.length) return false;
    for (var i = 0; i < lm.length; i++) {
      if (!mate1Here(applyMove(nb, lm[i]))) return false;
    }
    return true;
  }
  function goalWin(before, mv, must) {
    var nb = applyMove(before, mv);
    if (must && sqName(mv.to) !== must && !isAttacked(nb.b, sqFromName(must), 'w')) return false;
    var base = matOf(before, 'w') - matOf(before, 'b');
    if (seeGain(before, mv, 0) >= 200) return true;
    if (statusOf(nb) === 'mate') return true;
    var lm = legalMoves(nb);
    if (!lm.length) return false;
    for (var i = 0; i < lm.length; i++) {
      var nr = applyMove(nb, lm[i]);
      if (mate1Here(nr)) continue;
      var adv = matOf(nr, 'w') - matOf(nr, 'b') - base;
      if (adv >= 200) continue;
      if (maxSee(nr) < 200) return false;
    }
    return true;
  }
  function goalOk(before, mv, goal, must) {
    if (goal === 'mate1') return statusOf(applyMove(before, mv)) === 'mate';
    if (goal === 'mate2') return goalMate2(before, mv);
    if (goal === 'win') return goalWin(before, mv, must);
    return false;
  }
  function stepOk(before, mv, goal) {
    var tos = goal.sq || [];
    if (goal.t === 'goto') {
      if (tos.indexOf(sqName(mv.to)) < 0) return false;
      if (goal.pc && before.b[mv.from] && before.b[mv.from].t !== goal.pc) return false;
      return true;
    }
    if (goal.t === 'capture') {
      var isCap = !!before.b[mv.to] || !!mv.epCap;
      if (!isCap) return false;
      if (!goal.sq || !goal.sq.length) return true;
      return tos.indexOf(sqName(mv.to)) >= 0;
    }
    if (goal.t === 'castle') {
      if (!mv.castle) return false;
      return (goal.side === 'Q') ? (mv.castle === 'Q') : (mv.castle === 'K');
    }
    if (goal.t === 'promo') return mv.promo === (goal.pc || 'q');
    if (goal.t === 'mate1') return statusOf(applyMove(before, mv)) === 'mate';
    if (goal.t === 'escape') return true;
    return false;
  }

  /* ---------- 판정 후 화면 ---------- */
  function judge(mv, before) {
    if (A.isLesson) {
      var step = A.item.steps[A.step];
      if (stepOk(before, mv, step.goal)) return succeed(mv);
      return fail(mv, T('그 칸이 목표는 아니에요. 다시 해 봐요!', 'That is not the goal square. Try again!'));
    }
    if (A.phase === 'mate') {
      if (statusOf(A.st) === 'mate') return succeed(mv);
      return fail(mv, T('아직 메이트가 아니에요. 킹의 도망 칸을 모두 막아 보세요.', "That is not mate yet. Cover every escape square."));
    }
    if (goalOk(before, mv, A.item.goal, A.item.must)) {
      if (A.item.goal === 'mate2') {
        A.phase = 'reply';
        setMsg('good', T('좋아요! 상대의 응수를 봐요.', 'Good! Now watch the reply.'),
          T('상대는 막는 수밖에 없어요. 이어서 마무리해요!', 'The only reply is forced — finish it off!'));
        A.solvedThis = false;
        render();
        setTimeout(function () {
          var lm = legalMoves(A.st);
          if (!lm.length) return;
          var r = lm[0];
          A.last = { from: r.from, to: r.to };
          A.st = applyMove(A.st, r);
          A.pendingReplySt = A.st;
          A.pendingReplyLast = { from: r.from, to: r.to };
          A.phase = 'mate';
          A.mate2 = true;
          sfx('move');
          setMsg('', T('이제 메이트로 끝내요!', 'Now finish with mate!'),
            T('킹을 체크메이트로 몰아넣어요.', 'Deliver checkmate.'));
          render();
        }, 620);
        return;
      }
      return succeed(mv);
    }
    return fail(mv, T('좋은 수지만 정답은 아니에요. 다시 해 봐요!', 'A decent move, but not the answer. Try again!'));
  }

  function succeed(mv) {
    A.phase = 'done';
    A.solvedThis = true;
    sfx(statusOf(A.st) === 'mate' ? 'win' : 'check');
    var id = A.isLesson ? A.item.id : A.item.id;
    var keep = false;
    if (A.isLesson) {
      /* 레슨은 마지막 단계까지 마쳐야 도장 */
      keep = (A.step >= A.item.steps.length - 1);
      if (keep) markSolved(id);
    } else {
      markSolved(id);
    }
    var head = T('정답이에요! 🎉', 'Correct! 🎉');
    if (A.isLesson) {
      var step = A.item.steps[A.step];
      setMsg('good', head, T(step.okKo, step.okEn));
    } else {
      setMsg('good', head, T(A.item.whyKo, A.item.whyEn));
    }
    updateNext();
    updateProg();
    render();
  }

  function fail(mv, why) {
    A.tries++;
    setMsg('bad', T('조금 달라요.', 'Not quite.'), why, A.tries >= 1 ? T('💡 힌트를 눌러도 좋아요.', '💡 Tap Hint if you want a nudge.') : '');
    A.sel = -1; A.selMoves = [];
    if (A.mate2 && A.pendingReplySt) {
      A.st = A.pendingReplySt;
      A.last = A.pendingReplyLast || null;
      A.phase = 'mate';
    } else {
      A.last = null;
      A.st = A.start;            /* 되돌리기 */
      A.phase = 'ask';
    }
    A.prevSt = null;
    render();
  }

  function setMsg(kind, head, body, extra) {
    var box = el('acadMsg');
    if (!box) return;
    box.className = 'acadmsg' + (kind ? ' ' + kind : '');
    box.innerHTML = '';
    if (head) { var b = document.createElement('b'); b.textContent = head; box.appendChild(b); }
    if (body) { var p = document.createElement('span'); p.textContent = body; box.appendChild(p); }
    if (extra) { var e2 = document.createElement('span'); e2.className = 'hintline'; e2.textContent = extra; box.appendChild(e2); }
  }

  /* ---------- 진행 ---------- */
  function updateProg() {
    var n = solvedCount();
    var bar = el('acadProgBar'), num = el('acadProgNum'), tx = el('acadProgTx'), pill = el('homeAcadPill');
    if (pill) pill.textContent = n + '/' + TOTAL;
    if (bar) bar.style.width = Math.round((n / TOTAL) * 100) + '%';
    if (num) num.textContent = n + ' / ' + TOTAL;
    if (tx) tx.textContent = T('진행', 'Progress');
  }

  function updateNext() {
    var btn = el('acadNextBtn');
    if (!btn) return;
    btn.disabled = (A.phase !== 'done');
    if (A.isLesson) {
      btn.textContent = (A.step >= A.item.steps.length - 1) ? T('완료 🎉', 'Done 🎉') : T('다음 단계 ›', 'Next step ›');
    } else {
      btn.textContent = T('다음 문제 ›', 'Next puzzle ›');
    }
  }

  /* ---------- 허브 ---------- */
  function catSolved(c) {
    var n = 0;
    for (var i = 0; i < DATA.puzzles.length; i++) {
      if (DATA.puzzles[i].cat === c && isSolved(DATA.puzzles[i].id)) n++;
    }
    return n;
  }

  function renderHub() {
    var ac = el('academy');
    if (ac) ac.className = 'acad';
    var hub = el('acadHub');
    if (!hub) return;
    hub.innerHTML = '';
    hub.hidden = false;

    /* 코스 1 */
    var sec1 = document.createElement('div');
    sec1.className = 'acadsec';
    var h1 = document.createElement('h2');
    h1.textContent = T('코스 1 · 기물과 규칙 실전 레슨', 'Course 1 · Piece & rule lessons');
    sec1.appendChild(h1);
    var g1 = document.createElement('div');
    g1.className = 'acadgrid';
    for (var i = 0; i < DATA.lessons.length; i++) {
      (function (L, idx) {
        var done = isSolved(L.id);
        var card = document.createElement('button');
        card.type = 'button';
        card.className = 'acadcard' + (done ? ' done' : '');
        card.setAttribute('data-lesson', L.id);
        var ic = document.createElement('span'); ic.className = 'ic'; ic.textContent = L.icon;
        var tx = document.createElement('span'); tx.className = 'tx';
        var b = document.createElement('b'); b.textContent = T(L.ko, L.en);
        var it = document.createElement('i');
        it.textContent = T(L.steps.length + '단계', L.steps.length === 1 ? '1 step' : L.steps.length + ' steps');
        tx.appendChild(b); tx.appendChild(it);
        card.appendChild(ic); card.appendChild(tx);
        if (done) { var ok = document.createElement('span'); ok.className = 'ok'; ok.textContent = '✓'; card.appendChild(ok); }
        card.addEventListener('click', function () { startLesson(idx); });
        g1.appendChild(card);
      })(DATA.lessons[i], i);
    }
    sec1.appendChild(g1);
    hub.appendChild(sec1);

    /* 코스 2 */
    var sec2 = document.createElement('div');
    sec2.className = 'acadsec';
    var h2 = document.createElement('h2');
    h2.textContent = T('코스 2 · 체계적 전술 퍼즐 60', 'Course 2 · 60 tactics puzzles');
    sec2.appendChild(h2);
    var g2 = document.createElement('div');
    g2.className = 'acadgrid';
    for (var c = 0; c < DATA.cats.length; c++) {
      (function (ci) {
        var cat = DATA.cats[ci];
        var n = catSolved(ci);
        var total = 0;
        for (var k = 0; k < DATA.puzzles.length; k++) if (DATA.puzzles[k].cat === ci) total++;
        var card = document.createElement('button');
        card.type = 'button';
        card.className = 'acadcard cat' + (n >= total && total > 0 ? ' done' : '');
        card.setAttribute('data-cat', String(ci));
        var tx = document.createElement('span'); tx.className = 'tx';
        var b = document.createElement('b'); b.textContent = T(cat.ko, cat.en);
        var it = document.createElement('i'); it.textContent = n + ' / ' + total;
        var bar = document.createElement('span'); bar.className = 'bar';
        for (var q = 0; q < total; q++) {
          var u = document.createElement('u');
          if (q < n) u.className = 'on';
          bar.appendChild(u);
        }
        tx.appendChild(b); tx.appendChild(it); tx.appendChild(bar);
        card.appendChild(tx);
        card.addEventListener('click', function () { openCat(ci); });
        g2.appendChild(card);
      })(c);
    }
    sec2.appendChild(g2);
    hub.appendChild(sec2);
    updateProg();
  }

  function openCat(c) {
    A.cat = c;
    A.view = 'cat';
    var acEl2 = el('academy');
    if (acEl2) acEl2.className = 'acad';
    var hub = el('acadHub'), lv = el('acadListView'), pv = el('acadPlayView');
    hub.hidden = true; pv.hidden = true; lv.hidden = false;
    lv.innerHTML = '';
    var head = document.createElement('div');
    head.className = 'acadsec';
    var h = document.createElement('h2');
    var cat = DATA.cats[c];
    h.textContent = T(cat.ko, cat.en);
    head.appendChild(h);
    var list = document.createElement('div');
    list.className = 'acadlist';
    var items = [];
    for (var i = 0; i < DATA.puzzles.length; i++) if (DATA.puzzles[i].cat === c) items.push(DATA.puzzles[i]);
    for (var j = 0; j < items.length; j++) {
      (function (pz, idx) {
        var done = isSolved(pz.id);
        var row = document.createElement('button');
        row.type = 'button';
        row.className = 'acadlistrow row' + (done ? ' done' : '');
        row.setAttribute('data-puzzle', pz.id);
        var no = document.createElement('span'); no.className = 'no'; no.textContent = done ? '✓' : String(idx + 1);
        var tx = document.createElement('span'); tx.className = 'tx'; tx.textContent = T(pz.ko, pz.en);
        var lv2 = document.createElement('span'); lv2.className = 'lv l' + pz.lv;
        lv2.textContent = T(LV[pz.lv - 1], LV_EN[pz.lv - 1]);
        row.appendChild(no); row.appendChild(tx); row.appendChild(lv2);
        row.addEventListener('click', function () { startPuzzle(c, idx); });
        list.appendChild(row);
      })(items[j], j);
    }
    head.appendChild(list);
    lv.appendChild(head);
    updateProg();
    try { window.scrollTo(0, 0); } catch (e) {}
  }

  /* ---------- 레슨 / 퍼즐 시작 ---------- */
  function puzzleList(c) {
    var out = [];
    for (var i = 0; i < DATA.puzzles.length; i++) if (DATA.puzzles[i].cat === c) out.push(DATA.puzzles[i]);
    return out;
  }

  function startLesson(idx) {
    A.isLesson = true;
    A.item = DATA.lessons[idx];
    A.step = 0;
    A.view = 'play';
    A.cat = -1;
    showPlay();
    loadStep();
  }

  function loadStep() {
    var step = A.item.steps[A.step];
    A.start = parseFen(step.fen);
    A.st = A.start;
    A.prevSt = null;
    A.sel = -1; A.selMoves = []; A.last = null;
    A.phase = 'ask'; A.tries = 0; A.hint = false; A.mate2 = false; A.pendingReplySt = null;
    A.marks = {};
    var g = step.goal || {};
    if (g.t === 'goto' && g.sq) { for (var i = 0; i < g.sq.length; i++) A.marks[sqFromName(g.sq[i])] = 'star'; }
    if (g.t === 'capture' && g.sq && g.sq.length) { for (var j = 0; j < g.sq.length; j++) A.marks[sqFromName(g.sq[j])] = 'ring'; }
    renderPlayHead();
    setMsg('', T(step.ko, step.en), '');
    updateNext();
    render();
    fitBoard();
  }

  function startPuzzle(c, idx) {
    var list = puzzleList(c);
    var pz = list[idx];
    if (!pz) return;
    A.isLesson = false;
    A.item = pz;
    A.cat = c;
    A.view = 'play';
    A.idx = idx;
    A.start = parseFen(pz.fen);
    A.st = A.start;
    A.prevSt = null;
    A.sel = -1; A.selMoves = []; A.last = null;
    A.phase = 'ask'; A.tries = 0; A.hint = false; A.mate2 = false; A.pendingReplySt = null;
    A.marks = {};
    showPlay();
    renderPlayHead();
    setMsg('', T(pz.ko, pz.en), T('흰색(내 냥이) 차례예요. 가장 좋은 수를 찾아보세요.', 'White (your cats) to move. Find the best move.'));
    updateNext();
    render();
    fitBoard();
  }

  function renderPlayHead() {
    var ttl = el('acadItemTitle'), sub = el('acadItemSub'), cnt = el('acadItemCnt'), dots = el('acadDots');
    if (!ttl) return;
    if (A.isLesson) {
      ttl.textContent = '🎓 ' + T(A.item.ko, A.item.en);
      sub.textContent = T('레슨 ' + (A.step + 1) + ' / ' + A.item.steps.length + ' 단계', 'Lesson step ' + (A.step + 1) + ' / ' + A.item.steps.length);
      cnt.textContent = A.item.icon || '';
      dots.innerHTML = '';
      for (var i = 0; i < A.item.steps.length; i++) {
        var d = document.createElement('i');
        if (i < A.step) d.className = 'on';
        else if (i === A.step) d.className = 'cur';
        dots.appendChild(d);
      }
      dots.style.display = '';
    } else {
      var list = puzzleList(A.cat);
      var idx = 0;
      for (var k = 0; k < list.length; k++) if (list[k].id === A.item.id) idx = k;
      ttl.textContent = T(A.item.ko, A.item.en);
      sub.textContent = T(DATA.cats[A.cat].ko, DATA.cats[A.cat].en) + ' · ' + T(LV[A.item.lv - 1], LV_EN[A.item.lv - 1]);
      cnt.textContent = (idx + 1) + '/' + list.length;
      dots.innerHTML = '';
      dots.style.display = 'none';
    }
  }

  function showPlay() {
    var ac = el('academy');
    if (ac) ac.className = 'acad is-play';
    el('acadHub').hidden = true;
    el('acadListView').hidden = true;
    el('acadPlayView').hidden = false;
    try { window.scrollTo(0, 0); } catch (e) {}
  }

  /* ---------- 버튼 ---------- */
  function doHint() {
    A.hint = true;
    var txt = '';
    if (A.isLesson) {
      var step = A.item.steps[A.step];
      txt = T(step.hintKo || '', step.hintEn || '');
      var g = step.goal || {};
      A.hintSq = (g.sq && g.sq.length) ? sqFromName(g.sq[0]) : -1;
    } else {
      txt = T(A.item.hintKo || '', A.item.hintEn || '');
      try { A.hintSq = sqFromName(A.item.sol.substring(0, 2)); } catch (e) { A.hintSq = -1; }
    }
    var btn = el('acadHintBtn');
    if (btn) btn.className = 'acbtn on';
    var box = el('acadMsg');
    if (box) {
      var line = document.createElement('span');
      line.className = 'hintline';
      line.textContent = '💡 ' + txt;
      box.appendChild(line);
    }
    render();
  }

  function doRetry() {
    if (A.mate2 && A.pendingReplySt) {
      A.st = A.pendingReplySt;
      A.last = A.pendingReplyLast || null;
      A.phase = 'mate';
      A.sel = -1; A.selMoves = [];
      setMsg('', T('메이트로 끝내 봐요!', 'Finish with mate!'), '');
      render();
      return;
    }
    if (A.isLesson) loadStep();
    else startPuzzle(A.cat, A.idx);
  }

  function doNext() {
    if (A.phase !== 'done') return;
    if (A.isLesson) {
      if (A.step < A.item.steps.length - 1) {
        A.step++;
        loadStep();
        return;
      }
      backToHubOrList();
      return;
    }
    var list = puzzleList(A.cat);
    var idx = 0;
    for (var k = 0; k < list.length; k++) if (list[k].id === A.item.id) idx = k;
    if (idx + 1 < list.length) { startPuzzle(A.cat, idx + 1); return; }
    backToHubOrList();
  }

  function backToHubOrList() {
    if (A.isLesson) { showHub(); return; }
    if (A.cat >= 0) { openCat(A.cat); return; }
    showHub();
  }

  function showHub() {
    A.view = 'hub';
    A.item = null;
    el('acadPlayView').hidden = true;
    el('acadListView').hidden = true;
    renderHub();
    try { window.scrollTo(0, 0); } catch (e) {}
  }

  /* ---------- 화면 열기/닫기 ---------- */
  function open() {
    A.open = true;
    var home = el('home'), ttl = el('titleScreen'), setup = el('setup'), game = el('game'), ac = el('academy');
    if (ttl) ttl.hidden = true;
    if (home) home.hidden = true;
    if (setup) setup.hidden = true;
    if (game) game.hidden = true;
    if (ac) ac.hidden = false;
    screen = 'academy';
    inGame = false;
    hideBubble();
    if (typeof __navSync === 'function') __navSync();
    if (!A.built) buildBoard();
    var lba = el('langBtnAcad');
    if (lba && !lba.__bound) { lba.__bound = 1; lba.addEventListener('click', function () { toggleLang(); }); }
    var hintBtn = el('acadHintBtn');
    if (hintBtn && !hintBtn.__bound) { hintBtn.__bound = 1; hintBtn.addEventListener('click', doHint); }
    var retryBtn = el('acadRetryBtn');
    if (retryBtn && !retryBtn.__bound) { retryBtn.__bound = 1; retryBtn.addEventListener('click', doRetry); }
    var nextBtn = el('acadNextBtn');
    if (nextBtn && !nextBtn.__bound) { nextBtn.__bound = 1; nextBtn.addEventListener('click', doNext); }
    var pb = el('acadPlayBack');
    if (pb && !pb.__bound) { pb.__bound = 1; pb.addEventListener('click', function () { backToHubOrList(); }); }
    var hb = el('acadBack');
    if (hb && !hb.__bound) { hb.__bound = 1; hb.addEventListener('click', function () { close(); }); }
    syncLangBtns();
    refreshLabels();
    showHub();
  }

  function refreshLabels() {
    var h1 = el('acadTitle'), sub = el('acadSub');
    if (h1) h1.textContent = T('🎓 체스 배움 교실', '🎓 Chess Academy');
    if (sub) sub.textContent = T('기초 레슨 12 · 전술 퍼즐 60', '12 lessons · 60 tactics puzzles');
    var b1 = el('acadHintBtn'), b2 = el('acadRetryBtn');
    if (b1) b1.textContent = T('💡 힌트', '💡 Hint');
    if (b2) b2.textContent = T('↺ 다시', '↺ Again');
    var hb = el('acadBack');
    if (hb) hb.setAttribute('aria-label', T('홈으로', 'Home'));
    var pb = el('acadPlayBack');
    if (pb) pb.setAttribute('aria-label', T('목록으로', 'Back to list'));
  }

  function close() {
    A.open = false;
    var ac = el('academy');
    if (ac) ac.hidden = true;
    showScreen('home');
  }

  /* ---------- 뒤로가기 ---------- */
  function depth() {
    if (!A.open) return 2;
    if (A.view === 'play') return 4;
    if (A.view === 'cat') return 3;
    return 2;
  }
  function back() {
    if (!A.open) return false;
    if (A.view === 'play') { backToHubOrList(); return true; }
    if (A.view === 'cat') { showHub(); return true; }
    close();
    return true;
  }

  /* ---------- 언어 변경 시 다시 그리기 ---------- */
  function refresh() {
    if (!A.open) return;
    refreshLabels();
    if (A.view === 'play') {
      renderPlayHead();
      if (A.phase === 'done') {
        if (A.isLesson) {
          var step = A.item.steps[A.step];
          setMsg('good', T('정답이에요! 🎉', 'Correct! 🎉'), T(step.okKo, step.okEn));
        } else {
          setMsg('good', T('정답이에요! 🎉', 'Correct! 🎉'), T(A.item.whyKo, A.item.whyEn));
        }
      } else if (A.isLesson) {
        setMsg('', T(A.item.steps[A.step].ko, A.item.steps[A.step].en), '');
      } else {
        setMsg('', T(A.item.ko, A.item.en), T('흰색(내 냥이) 차례예요. 가장 좋은 수를 찾아보세요.', 'White (your cats) to move. Find the best move.'));
      }
      updateNext();
    } else if (A.view === 'cat') {
      openCat(A.cat);
    } else {
      renderHub();
    }
    syncLangBtns();
  }

  /* ---------- 검증용 (테스트 스크립트가 호출) ---------- */
  function verifyAll() {
    var out = { lessons: [], puzzles: [], ok: true };
    for (var i = 0; i < DATA.lessons.length; i++) {
      var L = DATA.lessons[i];
      for (var s = 0; s < L.steps.length; s++) {
        var st = parseFen(L.steps[s].fen);
        var g = L.steps[s].goal || {};
        var hits = [];
        var lm = legalMoves(st);
        for (var k = 0; k < lm.length; k++) {
          if (stepOk(st, lm[k], g)) hits.push(sqName(lm[k].from) + sqName(lm[k].to));
        }
        var rec = { id: L.id, step: s + 1, fen: L.steps[s].fen, hits: hits.length, ok: hits.length > 0 };
        if (!rec.ok) out.ok = false;
        out.lessons.push(rec);
      }
    }
    for (var j = 0; j < DATA.puzzles.length; j++) {
      var p = DATA.puzzles[j];
      var st2 = parseFen(p.fen);
      var mv = null, lm2 = legalMoves(st2);
      for (var m = 0; m < lm2.length; m++) {
        if (sqName(lm2[m].from) + sqName(lm2[m].to) === p.sol && !lm2[m].promo) { mv = lm2[m]; break; }
      }
      var rec2 = { id: p.id, cat: p.cat, goal: p.goal, fen: p.fen, legal: !!mv, goalOk: false, alts: 0, san: null };
      if (mv) {
        rec2.san = sanOf(st2, mv);
        rec2.goalOk = goalOk(st2, mv, p.goal, p.must);
        var n = 0;
        for (var q = 0; q < lm2.length; q++) {
          if (lm2[q].promo) continue;
          if (goalOk(st2, lm2[q], p.goal, p.must)) n++;
        }
        rec2.alts = n;
        if (p.goal === 'mate2') {
          /* 강제 응수 뒤 2수째 메이트도 확인 */
          var after = applyMove(st2, mv);
          var reps = legalMoves(after);
          rec2.replies = reps.length;
          var allMate = true;
          for (var r2 = 0; r2 < reps.length; r2++) {
            if (!mate1Here(applyMove(after, reps[r2]))) allMate = false;
          }
          rec2.allMateNext = allMate;
          if (!allMate) rec2.goalOk = false;
        }
      }
      if (!rec2.legal || !rec2.goalOk || rec2.alts < 1) out.ok = false;
      out.puzzles.push(rec2);
    }
    out.counts = { lessons: DATA.lessons.length, steps: out.lessons.length, puzzles: DATA.puzzles.length, total: TOTAL };
    return out;
  }

  /* 초기화 */
  (function init() {
    TOTAL = DATA.lessons.length + DATA.puzzles.length;
    var btn = el('homeAcademy');
    if (btn) btn.addEventListener('click', function () { open(); });
    window.addEventListener('resize', function () { if (A.open && A.view === 'play') fitBoard(); });
    window.addEventListener('orientationchange', function () { setTimeout(function () { if (A.open && A.view === 'play') fitBoard(); }, 140); });
  })();

  return {
    open: open, close: close, depth: depth, back: back, refresh: refresh,
    verifyAll: verifyAll, total: function () { return TOTAL; },
    openCat: openCat, startLesson: startLesson, startPuzzle: startPuzzle,
    state: function () {
      return { open: A.open, view: A.view, cat: A.cat, item: A.item && A.item.id, step: A.step,
        phase: A.phase, turn: A.st && A.st.turn, solved: solvedCount(), tries: A.tries };
    }
  };
})();
window.__ccAcad = ACAD;
