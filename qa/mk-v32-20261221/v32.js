
  /* ============================================================
     v32 — 갈래별 약점 복습 · 개념 카드/용어 연결 · 오프라인 A4 복습지 PDF
     ============================================================ */
  var MK32 = (function(){
    'use strict';

    /* ---------- 갈래(약점 묶음) ---------- */
    var WEAK_CATS = [
      {id:'literature', name:'문학',     area:'literature', color:'#8C4BE0'},
      {id:'reading',    name:'독해',     area:'reading',    color:'#5348DA'},
      {id:'grammar',    name:'문법',     area:'grammar',    color:'#0FA47A'},
      {id:'vocab',      name:'어휘',     area:'vocab',      color:'#EF9717'},
      {id:'idiom',      name:'관용표현', area:'vocab',      color:'#E8506F'}
    ];
    var CAT_BY_ID = {};
    WEAK_CATS.forEach(function(c){ CAT_BY_ID[c.id] = c; });
    var HUB_CAT = {grammar:'문법 기초', literature:'문학 개념', reading:'독해·어휘 팁', vocab:'어휘 표현'};
    var IDIOM_TAG = /관용|속담|사자성어|한자성어|고사성어|성어/;

    function weakCatOf(q){
      if(!q) return 'vocab';
      if(q.area === 'literature') return 'literature';
      if(q.area === 'reading') return 'reading';
      if(q.area === 'grammar') return 'grammar';
      if(q.area === 'vocab') return IDIOM_TAG.test(q.tag || '') ? 'idiom' : 'vocab';
      return 'vocab';
    }
    function groupByCat(list){
      var out = {};
      (list || []).forEach(function(q){
        if(!q) return;
        var c = weakCatOf(q);
        if(!out[c]) out[c] = [];
        out[c].push(q);
      });
      return out;
    }

    /* ---------- 개념 카드 매칭 (46장 중) ---------- */
    var CARD_RULES = /*__CARD_RULES__*/[];
    var FALLBACK_CARD = {reading:'s12', literature:'s7', grammar:'s1', vocab:'s42'};
    var CARD_BY_ID = {};
    STUDY.forEach(function(s, i){ CARD_BY_ID[s.id] = {s:s, idx:i}; });
    var MATCH_CACHE = {};

    function matchCardIds(q){
      if(!q || !q.id) return [];
      if(MATCH_CACHE[q.id]) return MATCH_CACHE[q.id];
      var tag = q.tag || '', unit = q.unitLabel || '', qq = q.q || '', why = q.why || '', note = q.note || '';
      var ptype = (q.passage && q.passage.type) || '';
      var pbody = (q.passage && q.passage.body) || '';
      var area = q.area, scored = [], i;
      for(i = 0; i < CARD_RULES.length; i++){
        var r = CARD_RULES[i];
        if(r.area !== area) continue;
        var s = 0;
        if(r.tags && r.tags.indexOf(tag) > -1) s += 8;
        if(r.like && r.like.indexOf(tag) > -1) s += 4;
        if(r.unit && unit && new RegExp(r.unit).test(unit)) s += 5;
        if(r.kw){
          var re1 = new RegExp(r.kw), reG = new RegExp(r.kw, 'g');
          if(tag && re1.test(tag)) s += 3;
          if(unit && re1.test(unit)) s += 2;
          if(ptype && re1.test(ptype)) s += 2;
          if(r.body && pbody){
            var mb = pbody.match(reG);
            s += Math.min(mb ? mb.length : 0, 2) * 2;
            reG.lastIndex = 0;
          }
          var m1 = qq.match(reG); s += Math.min(m1 ? m1.length : 0, 2) * 1.5; reG.lastIndex = 0;
          var m2 = why.match(reG); s += Math.min(m2 ? m2.length : 0, 3) * 0.75; reG.lastIndex = 0;
          var m3 = note.match(reG); s += Math.min(m3 ? m3.length : 0, 3) * 0.75;
        }
        if(s > 0) scored.push({id:r.id, s:s, i:i});
      }
      scored.sort(function(a, b){ return (b.s - a.s) || (a.i - b.i); });
      var top = [];
      for(i = 0; i < scored.length && top.length < 2; i++){
        if(scored[i].s >= 2.5) top.push(scored[i].id);
      }
      if(!top.length){
        top = [FALLBACK_CARD[area] || 's1'];
      } else if(top.length === 1 && scored[0].s < 6){
        var fb = FALLBACK_CARD[area];
        if(fb && top[0] !== fb) top.push(fb);
      }
      MATCH_CACHE[q.id] = top;
      return top;
    }

    /* ---------- 용어 사전(112개) 연결 ---------- */
    var TAG_ALIAS = {
      '문맥 의미':['문맥적 의미'], '설명 방법':['설명 방식'], '전개 방식':['설명 방식'], '주장':['논증 방법'],
      '맞춤법':['한글 맞춤법'], '외래어 표기':['외래어 표기법'], '문법 요소':['시제', '상'],
      '높임 표현':['주체 높임', '객체 높임', '상대 높임'], '문장 짜임':['문장 성분'],
      '어휘 구분':['유의어', '반의어', '다의어', '동음이의어'], '한자성어':['한자성어', '사자성어'],
      '사자성어':['사자성어', '한자성어'], '관용구':['관용구'], '관용 표현':['관용 표현'], '관용':['관용 표현'],
      '속담':['속담'], '고유어와 한자어':['고유어', '한자어']
    };
    var TERM_CACHE = {};

    function termHit(text, name){
      if(!text || !name) return false;
      var idx = text.indexOf(name);
      while(idx >= 0){
        var prev = idx > 0 ? text.charAt(idx - 1) : '';
        if(!prev || !/[가-힣]/.test(prev)) return true;
        idx = text.indexOf(name, idx + 1);
      }
      return false;
    }
    function termCount(text, name){
      if(!text || !name) return 0;
      var n = 0, idx = text.indexOf(name);
      while(idx >= 0){
        var prev = idx > 0 ? text.charAt(idx - 1) : '';
        if(!prev || !/[가-힣]/.test(prev)) n++;
        idx = text.indexOf(name, idx + 1);
      }
      return n;
    }
    function relatedTerms(q){
      if(!q || !q.id) return [];
      var key = 't:' + q.id;
      if(TERM_CACHE[key]) return TERM_CACHE[key];
      var tag = q.tag || '', unit = q.unitLabel || '', why = q.why || '', note = q.note || '', qq = q.q || '';
      var ptype = (q.passage && q.passage.type) || '';
      var alias = TAG_ALIAS[tag] || [];
      var scored = [], i, j;
      for(i = 0; i < GLOSSARY.length; i++){
        var g = GLOSSARY[i], names = [g.t].concat(g.alt || []);
        var s = 0;
        for(j = 0; j < alias.length; j++){ if(names.indexOf(alias[j]) > -1) s = Math.max(s, 18); }
        for(j = 0; j < names.length; j++){
          var n = names[j];
          if(tag && termHit(tag, n)) s = Math.max(s, 16);
          if(unit && termHit(unit, n)) s = Math.max(s, 10);
          if(ptype && termHit(ptype, n)) s = Math.max(s, 8);
          var cw = termCount(why, n); if(cw) s = Math.max(s, 4 + Math.min(cw, 3));
          var cn = termCount(note, n); if(cn) s = Math.max(s, 3 + Math.min(cn, 3));
          var cq = termCount(qq, n); if(cq) s = Math.max(s, 2);
        }
        if(s > 0) scored.push({t:g.t, s:s, i:i});
      }
      scored.sort(function(a, b){ return (b.s - a.s) || (a.i - b.i); });
      var out = [];
      for(i = 0; i < scored.length && out.length < 4; i++) out.push(scored[i].t);
      TERM_CACHE[key] = out;
      return out;
    }

    /* ---------- 개념 연결 칩 (해설 · 오답 노트) ---------- */
    var fbConcepts = $('fbConcepts'), exConcepts = $('exConcepts');
    var wbBody = $('wbBody'), wbMeta = $('wbMeta');
    var weakWrap = $('weakWrap'), weakList = $('weakList'), weakCount = $('weakCount');
    var weakPdfAll = $('weakPdfAll'), weakBoardBtn = $('weakBoardBtn');
    var cardSheetEl = $('cardSheet'), cardSheetBody = $('cardSheetBody'), cardSheetCat = $('cardSheetCat');
    var weakCtx = {label:'', items:[]};
    var mkToastEl = $('v32Toast'), mkToastTimer = null;
    function mkToast(msg){
      if(!mkToastEl){ toast(msg); return; }
      mkToastEl.textContent = msg;
      mkToastEl.hidden = false;
      if(mkToastTimer) clearTimeout(mkToastTimer);
      mkToastTimer = setTimeout(function(){ mkToastEl.hidden = true; }, 4200);
    }

    function cardChip(id){
      var e = CARD_BY_ID[id];
      if(!e) return '';
      return '<button type="button" class="fbc-chip card" data-card="' + id + '">' + escHTML(e.s.title) + '</button>';
    }
    function termChip(t){
      return '<button type="button" class="fbc-chip" data-term="' + escAttr(t) + '">' + escHTML(t) + '</button>';
    }
    function linksHTML(q){
      var ids = matchCardIds(q), terms = relatedTerms(q);
      var cardsHtml = ids.map(cardChip).join('');
      var termsHtml = terms.map(termChip).join('');
      return '<div class="fbc-head"><span aria-hidden="true">📖</span>이 문제의 개념 연결</div>' +
        '<div class="fbc-row"><span class="fbc-lab">핵심 개념 카드</span>' + cardsHtml + '</div>' +
        (termsHtml ? '<div class="fbc-row"><span class="fbc-lab">용어 사전</span>' + termsHtml + '</div>' : '');
    }
    function showFeedbackLinks(q){
      if(!fbConcepts) return;
      fbConcepts.innerHTML = linksHTML(q);
      fbConcepts.hidden = false;
    }
    function clearFeedbackLinks(){
      if(!fbConcepts) return;
      fbConcepts.hidden = true;
      fbConcepts.innerHTML = '';
    }
    function showExamLinks(q){
      if(!exConcepts) return;
      exConcepts.innerHTML = linksHTML(q);
      exConcepts.hidden = false;
    }
    function clearExamLinks(){
      if(!exConcepts) return;
      exConcepts.hidden = true;
      exConcepts.innerHTML = '';
    }
    function onLinkChipClick(e){
      var card = e.target.closest ? e.target.closest('[data-card]') : null;
      if(card){ e.preventDefault(); openCard(card.getAttribute('data-card')); return; }
      var term = e.target.closest ? e.target.closest('[data-term]') : null;
      if(term){ e.preventDefault(); openTerm(term.getAttribute('data-term')); return; }
    }
    if(fbConcepts) fbConcepts.addEventListener('click', onLinkChipClick);
    if(exConcepts) exConcepts.addEventListener('click', onLinkChipClick);

    /* ---------- 개념 카드 시트 ---------- */
    function openCard(id){
      var e = CARD_BY_ID[id];
      if(!e || !cardSheetBody) return;
      var s = e.s;
      cardSheetCat.textContent = HUB_CAT[s.cat] || '개념 카드';
      cardSheetBody.innerHTML = scard(s, e.idx);
      var sheet = cardSheetEl.querySelector('.sheet');
      if(sheet) sheet.setAttribute('aria-label', '개념 카드 — ' + s.title);
      cardSheetEl.hidden = false;
      try{ if(sheet) sheet.scrollTop = 0; }catch(err){}
      NAV.sheet();
    }
    function closeCard(){ if(cardSheetEl) cardSheetEl.hidden = true; }
    if(cardSheetBody) cardSheetBody.addEventListener('click', function(e){
      var opt = e.target.closest ? e.target.closest('[data-opt]') : null;
      if(opt){
        var box = opt.closest('.chk');
        if(!box || box.classList.contains('locked')) return;
        var s = null, i;
        for(i = 0; i < STUDY.length; i++){ if(STUDY[i].id === box.getAttribute('data-chk')){ s = STUDY[i]; break; } }
        if(!s || !s.check) return;
        var idx = parseInt(opt.getAttribute('data-opt'), 10);
        var ok = idx === s.check.a;
        box.classList.add('locked');
        Array.prototype.forEach.call(box.querySelectorAll('.chk-opt'), function(b, bi){
          if(bi === s.check.a) b.classList.add('ok');
          else if(bi === idx) b.classList.add('no');
        });
        var fb = box.querySelector('.chk-fb');
        if(fb){
          fb.hidden = false;
          fb.innerHTML = '<b>' + (ok ? '맞았습니다.' : '다시 볼까요?') + '</b> ' + linkTerms(s.check.why);
        }
        return;
      }
      var term = e.target.closest ? e.target.closest('[data-term]') : null;
      if(term) openTerm(term.getAttribute('data-term'));
    });
    var cardSheetCloseBtn = $('cardSheetClose'), cardSheetBackBtn = $('cardSheetBack');
    if(cardSheetCloseBtn) cardSheetCloseBtn.addEventListener('click', function(){ NAV.dismiss(closeCard); });
    if(cardSheetBackBtn) cardSheetBackBtn.addEventListener('click', function(){ NAV.dismiss(closeCard); });

    /* ---------- 결과 화면 — 갈래별 약점 복습 ---------- */
    function startWeak(list){
      var items = (list || []).filter(Boolean);
      if(!items.length){ mkToast('다시 풀 문항이 없습니다.'); return; }
      unlockAudio();
      var cat = weakCatOf(items[0]);
      var c = CAT_BY_ID[cat];
      startSession({
        kind:'weak',
        label:'약점 복습 · ' + (c ? c.name : '오답'),
        list:items,
        replay:{kind:'weak', ids:items.map(function(q){ return q.id; })}
      });
    }
    function startWeakByIds(ids){
      var list = (ids || []).map(function(id){ return Q_BY_ID[id]; }).filter(Boolean);
      startWeak(list);
    }
    function renderWeakResult(missed, label){
      var items = (missed || []).filter(Boolean);
      weakCtx = {label: label || '오답 노트', items: items.slice()};
      if(!weakWrap) return;
      if(!items.length){ weakWrap.hidden = true; weakList.innerHTML = ''; return; }
      var groups = groupByCat(items);
      var cats = WEAK_CATS.filter(function(c){ return groups[c.id] && groups[c.id].length; });
      weakCount.textContent = items.length + '문항 · ' + cats.length + '개 갈래';
      var html = '';
      cats.forEach(function(c){
        var list = groups[c.id];
        var cardIds = [];
        list.forEach(function(q){ matchCardIds(q).forEach(function(id){ if(cardIds.indexOf(id) < 0) cardIds.push(id); }); });
        html += '<div class="weak-cat" data-wcat="' + c.id + '">' +
          '<div class="weak-cat-top"><span class="weak-cat-name"><span class="weak-dot" style="background:' + c.color + '"></span>' + c.name + '</span>' +
          '<span class="weak-cat-count">' + list.length + '문항</span></div>' +
          '<ul class="weak-cat-list">' + list.map(function(q, i){
            return '<li><b>' + String(i + 1).padStart(2, '0') + '</b><span>' + escHTML(stripTags(q.q)) + '</span></li>';
          }).join('') + '</ul>' +
          '<div class="fbc-row"><span class="fbc-lab">이 갈래 개념 카드</span>' + cardIds.slice(0, 4).map(cardChip).join('') + '</div>' +
          '<div class="weak-acts">' +
            '<button type="button" class="weak-btn pri" data-weak-go="' + c.id + '">' + c.name + ' 바로 다시 풀기</button>' +
            '<button type="button" class="weak-btn pdf" data-weak-pdf="' + c.id + '">' + c.name + ' 복습지 PDF</button>' +
          '</div></div>';
      });
      weakList.innerHTML = html;
      weakWrap.hidden = false;
    }
    function onFinish(missed, s){
      var label = (s && s.label) || '오답 노트';
      if(s && s.kind === 'exam') label = '실전 모의고사 · ' + label;
      else if(s && s.kind === 'mock') label = '오늘의 10문제';
      else if(s && s.kind === 'wrong') label = '오답 노트';
      renderWeakResult(missed, label);
    }
    if(weakList) weakList.addEventListener('click', function(e){
      var go = e.target.closest ? e.target.closest('[data-weak-go]') : null;
      if(go){
        var cid = go.getAttribute('data-weak-go');
        startWeak(groupByCat(weakCtx.items)[cid] || []);
        return;
      }
      var pdf = e.target.closest ? e.target.closest('[data-weak-pdf]') : null;
      if(pdf){
        var pcid = pdf.getAttribute('data-weak-pdf');
        var pitems = groupByCat(weakCtx.items)[pcid] || [];
        if(pitems.length) exportReviewPdf({label: weakCtx.label, cat: pcid, items: pitems});
        return;
      }
      onLinkChipClick(e);
    });
    if(weakPdfAll) weakPdfAll.addEventListener('click', function(){
      if(weakCtx.items.length) exportReviewPdf({label: weakCtx.label, cat: null, items: weakCtx.items});
    });
    if(weakBoardBtn) weakBoardBtn.addEventListener('click', function(){ openWrongBoard(); });

    /* ---------- 오답 노트 (갈래별 보드) ---------- */
    function openWrongBoard(){
      unlockAudio();
      showView('wrongboard');
      renderWrongBoard();
      NAV.enter('wrongboard');
    }
    function wbItemHTML(q, c){
      var ids = matchCardIds(q), terms = relatedTerms(q);
      var chips = ids.map(function(id){
        var e = CARD_BY_ID[id];
        return e ? '<button type="button" class="fbc-chip card" data-card="' + id + '">개념 · ' + escHTML(e.s.title) + '</button>' : '';
      }).join('');
      chips += terms.slice(0, 2).map(function(t){
        return '<button type="button" class="fbc-chip" data-term="' + escAttr(t) + '">' + escHTML(t) + '</button>';
      }).join('');
      return '<div class="wb-item" data-wqid="' + escAttr(q.id) + '">' +
        '<div class="wb-item-top"><span class="wb-tag" style="background:' + c.color + '">' + c.name + '</span>' +
        '<span class="wb-item-tag">' + escHTML(q.tag || '') + ' · ' + escHTML(q.unitLabel || '') + '</span></div>' +
        '<span class="wb-q">' + escHTML(stripTags(q.q)) + '</span>' +
        (chips ? '<div class="fbc-row">' + chips + '</div>' : '') +
      '</div>';
    }
    function renderWrongBoard(){
      if(!wbBody) return;
      reloadStateFromStorage();
      var items = wrongItems();
      var groups = groupByCat(items);
      var cats = WEAK_CATS.filter(function(c){ return groups[c.id] && groups[c.id].length; });
      if(wbMeta) wbMeta.textContent = items.length ? (items.length + '문항 · ' + cats.length + '개 갈래') : '틀린 문항 없음';
      if(!items.length){
        wbBody.innerHTML = '<div class="wb-empty">아직 오답이 없습니다.<br>영역 학습이나 모의고사에서 틀린 문항이 생기면 갈래별로 모아 보여 드려요.</div>';
        return;
      }
      var html = '<div class="wb-topacts">' +
        '<button type="button" class="weak-btn pri" data-wb-go="all">전체 오답 다시 풀기 · ' + items.length + '문항</button>' +
        '<button type="button" class="weak-btn pdf" data-wb-pdf="all">전체 오답 복습지 PDF</button></div>';
      cats.forEach(function(c){
        var list = groups[c.id];
        html += '<div class="wb-row" data-wbcat="' + c.id + '">' +
          '<div class="wb-row-top"><span class="weak-cat-name"><span class="weak-dot" style="background:' + c.color + '"></span>' + c.name + '</span>' +
          '<span class="wcount">' + list.length + '문항</span></div>' +
          '<div class="weak-acts">' +
            '<button type="button" class="weak-btn pri" data-wb-go="' + c.id + '">' + c.name + ' 바로 다시 풀기</button>' +
            '<button type="button" class="weak-btn pdf" data-wb-pdf="' + c.id + '">' + c.name + ' 복습지 PDF</button>' +
          '</div></div>';
        html += '<div class="wb-list" data-wblist="' + c.id + '">' + list.map(function(q){ return wbItemHTML(q, c); }).join('') + '</div>';
      });
      wbBody.innerHTML = html;
    }
    if(wbBody) wbBody.addEventListener('click', function(e){
      var go = e.target.closest ? e.target.closest('[data-wb-go]') : null;
      if(go){
        var k = go.getAttribute('data-wb-go');
        if(k === 'all'){
          var all = wrongItems();
          if(all.length) startWrong(all); else mkToast('오답이 없습니다.');
        } else {
          startWeak(groupByCat(wrongItems())[k] || []);
        }
        return;
      }
      var pdf = e.target.closest ? e.target.closest('[data-wb-pdf]') : null;
      if(pdf){
        var pk = pdf.getAttribute('data-wb-pdf');
        var its = pk === 'all' ? wrongItems() : (groupByCat(wrongItems())[pk] || []);
        if(its.length) exportReviewPdf({label:'오답 노트', cat: pk === 'all' ? null : pk, items: its});
        return;
      }
      onLinkChipClick(e);
    });
    var wbBackBtn = $('wbBack');
    if(wbBackBtn) wbBackBtn.addEventListener('click', function(){
      if(NAV.rawTop() !== 'home'){ if(NAV.back()) return; }
      showView('home');
      renderHome();
    });

    /* ============================================================
       오프라인 A4 복습지 PDF (순수 JS — 캔버스 렌더 + 자체 PDF 조립)
       ============================================================ */
    var PDF_W = 1240, PDF_H = 1754, PDF_ML = 78, PDF_MR = 78, PDF_MT = 88, PDF_BOTTOM = PDF_H - 104;
    var PDF_MAX_Q = 40;
    var PDF_FONT = 'Pretendard, "Noto Sans KR", "Noto Sans CJK KR", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif';
    var PDF_SERIF = 'Hahmlet, "Noto Serif KR", "Noto Serif CJK KR", "Nanum Myeongjo", serif';
    var PDF_LETTERS = '①②③④⑤';

    function pdfState(){ return {pages:[], cv:null, ctx:null, y:0, pageNo:0}; }
    function pdfNewPage(st){
      if(st.cv) pdfFinishPage(st);
      st.cv = document.createElement('canvas');
      st.cv.width = PDF_W; st.cv.height = PDF_H;
      st.ctx = st.cv.getContext('2d');
      st.pageNo++;
      var c = st.ctx;
      c.fillStyle = '#FFFFFF'; c.fillRect(0, 0, PDF_W, PDF_H);
      c.textBaseline = 'alphabetic'; c.textAlign = 'left';
      st.y = PDF_MT;
      if(st.pageNo > 1){
        c.fillStyle = '#8A93A8'; c.font = '600 19px ' + PDF_FONT;
        c.fillText('중학 국어 · 언어영역 — 오답·핵심 개념 복습지', PDF_ML, 44);
        c.textAlign = 'right'; c.fillText('계속', PDF_W - PDF_MR, 44); c.textAlign = 'left';
        c.strokeStyle = '#E2E7F0'; c.lineWidth = 1.5;
        c.beginPath(); c.moveTo(PDF_ML, 58); c.lineTo(PDF_W - PDF_MR, 58); c.stroke();
        st.y = 94;
      }
    }
    function pdfFinishPage(st){
      var c = st.ctx;
      c.save();
      c.strokeStyle = '#E2E7F0'; c.lineWidth = 1.5;
      c.beginPath(); c.moveTo(PDF_ML, PDF_H - 82); c.lineTo(PDF_W - PDF_MR, PDF_H - 82); c.stroke();
      c.fillStyle = '#7A849B'; c.font = '500 19px ' + PDF_FONT; c.textAlign = 'left';
      c.fillText('중학 국어 · 언어영역 — 오답·핵심 개념 복습지', PDF_ML, PDF_H - 46);
      c.textAlign = 'right'; c.fillText('p. ' + st.pageNo, PDF_W - PDF_MR, PDF_H - 46);
      c.restore();
      var dataUrl = st.cv.toDataURL('image/jpeg', 0.84);
      var b64 = dataUrl.slice(dataUrl.indexOf(',') + 1);
      var bin = atob(b64), u = new Uint8Array(bin.length), i;
      for(i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
      st.pages.push({w:PDF_W, h:PDF_H, jpeg:u});
      st.cv.width = 0; st.cv.height = 0; st.cv = null; st.ctx = null;
    }
    function pdfNeed(st, h){
      if(st.y + h > PDF_BOTTOM){ pdfNewPage(st); return true; }
      return false;
    }
    function mkRuns(html){
      var s = String(html == null ? '' : html);
      s = s.replace(/<보기>/g, '〈보기〉').replace(/<br\s*\/?>/gi, '\n');
      var parts = s.split(/(<span class="ul">|<\/span>)/);
      var runs = [], ul = false, i, p, txt;
      for(i = 0; i < parts.length; i++){
        p = parts[i];
        if(!p) continue;
        if(p === '<span class="ul">'){ ul = true; continue; }
        if(p === '</span>'){ ul = false; continue; }
        txt = p.replace(/<[^>]*>/g, '');
        if(txt) runs.push({t:txt, ul:ul});
      }
      return runs;
    }
    function wrapRich(ctx, runs, maxW){
      var toks = [], i, j, k, s, ch;
      for(i = 0; i < runs.length; i++){
        s = runs[i].t; j = 0;
        while(j < s.length){
          ch = s.charAt(j);
          if(ch === '\n'){ toks.push({nl:true}); j++; continue; }
          if(/\s/.test(ch)){
            k = j; while(k < s.length && /\s/.test(s.charAt(k)) && s.charAt(k) !== '\n') k++;
            toks.push({sp:true, t:s.slice(j, k), ul:runs[i].ul}); j = k; continue;
          }
          k = j; while(k < s.length && !/\s/.test(s.charAt(k))) k++;
          toks.push({sp:false, t:s.slice(j, k), ul:runs[i].ul}); j = k;
        }
      }
      var lines = [[]], lineW = 0, w, tk;
      for(i = 0; i < toks.length; i++){
        tk = toks[i];
        if(tk.nl){ lines.push([]); lineW = 0; continue; }
        w = ctx.measureText(tk.t).width;
        if(tk.sp){ if(lineW === 0) continue; if(lineW + w > maxW){ lines.push([]); lineW = 0; continue; } }
        else if(lineW > 0 && lineW + w > maxW){ lines.push([]); lineW = 0; }
        if(!tk.sp && w > maxW && tk.t.length > 1){
          var buf = '';
          for(k = 0; k < tk.t.length; k++){
            var c2 = tk.t.charAt(k);
            if(buf && ctx.measureText(buf + c2).width > maxW){
              var bw0 = ctx.measureText(buf).width;
              lines[lines.length - 1].push({t:buf, ul:tk.ul, sp:false, w:bw0});
              lines.push([]); lineW = 0; buf = c2;
            } else buf += c2;
          }
          if(buf){ var bw = ctx.measureText(buf).width; lines[lines.length - 1].push({t:buf, ul:tk.ul, sp:false, w:bw}); lineW = bw; }
          continue;
        }
        lines[lines.length - 1].push({t:tk.t, ul:tk.ul, sp:tk.sp, w:w});
        lineW += w;
      }
      return lines;
    }
    function drawRichLine(ctx, line, x, y, color){
      var cx = x, i, tk;
      ctx.fillStyle = color;
      for(i = 0; i < line.length; i++){
        tk = line[i];
        ctx.fillText(tk.t, cx, y);
        if(tk.ul && !tk.sp && tk.t.trim()){
          ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = 2.5;
          ctx.beginPath(); ctx.moveTo(cx, y + 5); ctx.lineTo(cx + tk.w, y + 5); ctx.stroke(); ctx.restore();
        }
        cx += tk.w;
      }
    }
    function drawRichFlow(st, html, o){
      var size = o.size || 26, weight = o.weight || 500, color = o.color || '#1E2430';
      var lh = o.lineH || Math.round(size * 1.55);
      var serif = !!o.serif;
      var x = o.x != null ? o.x : PDF_ML;
      var maxW = o.maxW || (PDF_W - PDF_ML - PDF_MR - (x - PDF_ML));
      var c = st.ctx;
      c.font = weight + ' ' + size + 'px ' + (serif ? PDF_SERIF : PDF_FONT);
      var runs = (typeof html === 'string') ? mkRuns(html) : html;
      var lines = wrapRich(c, runs, maxW);
      for(var i = 0; i < lines.length; i++){
        pdfNeed(st, lh);
        c = st.ctx;
        c.font = weight + ' ' + size + 'px ' + (serif ? PDF_SERIF : PDF_FONT);
        c.textAlign = 'left';
        drawRichLine(c, lines[i], x, st.y + size, color);
        st.y += lh;
      }
      if(o.gap) st.y += o.gap;
      return lines.length;
    }
    function drawPlainFlow(st, text, o){ return drawRichFlow(st, [{t:String(text == null ? '' : text), ul:false}], o); }
    function drawBand(st, text, sub){
      pdfNeed(st, 96);
      var c = st.ctx;
      c.fillStyle = '#2D3E66'; c.fillRect(PDF_ML, st.y, 8, 44);
      c.font = '700 31px ' + PDF_SERIF; c.fillStyle = '#1E2430'; c.textAlign = 'left';
      c.fillText(text, PDF_ML + 22, st.y + 34);
      if(sub){
        c.font = '500 20px ' + PDF_FONT; c.fillStyle = '#7A849B'; c.textAlign = 'right';
        c.fillText(sub, PDF_W - PDF_MR, st.y + 32); c.textAlign = 'left';
      }
      st.y += 62;
      c.strokeStyle = '#D6DDEA'; c.lineWidth = 2;
      c.beginPath(); c.moveTo(PDF_ML, st.y - 8); c.lineTo(PDF_W - PDF_MR, st.y - 8); c.stroke();
      st.y += 12;
    }
    function drawPassagePdf(st, p, seenPassage){
      var key = p.key || ((p.title || '') + '|' + (p.type || ''));
      if(seenPassage[key]) return;
      seenPassage[key] = true;
      pdfNeed(st, 160);
      var c = st.ctx;
      c.fillStyle = '#EEF2FA'; c.fillRect(PDF_ML, st.y, PDF_W - PDF_ML - PDF_MR, 52);
      c.fillStyle = '#2D3E66'; c.fillRect(PDF_ML, st.y, 6, 52);
      c.font = '700 21px ' + PDF_FONT; c.fillStyle = '#42598C'; c.textAlign = 'left';
      c.fillText('지문', PDF_ML + 18, st.y + 34);
      var lw = c.measureText('지문').width;
      c.font = '700 27px ' + PDF_SERIF; c.fillStyle = '#1E2430';
      c.fillText((p.type ? p.type + ' · ' : '') + (p.title || ''), PDF_ML + 18 + lw + 18, st.y + 34);
      st.y += 68;
      c = st.ctx;
      if(p.source){
        c.font = '500 19px ' + PDF_FONT; c.fillStyle = '#7A849B';
        c.fillText(String(p.source), PDF_ML + 14, st.y + 20);
        st.y += 34;
      }
      var body = String(p.body || '').replace(/<[^>]*>/g, '');
      var i;
      if(p.verse){
        var vlines = body.split('\n');
        for(i = 0; i < vlines.length; i++){
          if(!vlines[i].trim()){ st.y += 14; continue; }
          drawPlainFlow(st, vlines[i], {size:25, lineH:42, weight:500, color:'#2A3140', x:PDF_ML + 24, maxW:PDF_W - PDF_ML - PDF_MR - 48});
        }
      } else {
        var paras = body.split(/\n\s*\n/);
        for(i = 0; i < paras.length; i++){
          var par = paras[i].replace(/\n/g, ' ').trim();
          if(!par) continue;
          drawPlainFlow(st, par, {size:25, lineH:40, weight:500, color:'#2A3140', x:PDF_ML + 16, maxW:PDF_W - PDF_ML - PDF_MR - 32});
          st.y += 12;
        }
      }
      st.y += 18;
      c = st.ctx;
      c.strokeStyle = '#D6DDEA'; c.lineWidth = 1.5;
      c.beginPath(); c.moveTo(PDF_ML, st.y - 6); c.lineTo(PDF_W - PDF_MR, st.y - 6); c.stroke();
      st.y += 16;
    }
    function drawQuestionPdf(st, q, num){
      pdfNeed(st, 140);
      var c = st.ctx;
      var cx = PDF_ML + 62, cw = PDF_W - PDF_MR - cx;
      c.font = '700 33px ' + PDF_SERIF; c.fillStyle = '#2D3E66'; c.textAlign = 'left';
      c.fillText(String(num).padStart(2, '0'), PDF_ML, st.y + 30);
      c.font = '500 19px ' + PDF_FONT; c.fillStyle = '#7A849B';
      var meta = [q.unitLabel || '', q.tag || '', q.level || ''].filter(Boolean).join(' · ');
      c.fillText(meta, cx, st.y + 24);
      st.y += 40;
      drawRichFlow(st, q.q, {x:cx, maxW:cw, size:27, lineH:42, weight:600, color:'#1E2430'});
      st.y += 8;
      for(var i = 0; i < q.choices.length; i++){
        var letter = LETTERS[i] || (i + 1);
        var runs = [{t:letter + ' ', ul:false}].concat(mkRuns(q.choices[i]));
        drawRichFlow(st, runs, {x:cx, maxW:cw, size:25, lineH:39, weight:500, color:'#2A3140'});
        st.y += 2;
      }
      st.y += 24;
    }
    function drawTagLine(st, text, x){
      pdfNeed(st, 34);
      var c = st.ctx;
      c.font = '700 19px ' + PDF_FONT; c.fillStyle = '#42598C'; c.textAlign = 'left';
      c.fillText(text, x, st.y + 20);
      st.y += 30;
    }
    function splitNoteByChoice(note){
      var s = String(note || '');
      var marks = [], re = /([①②③④⑤])/g, m;
      while((m = re.exec(s))) marks.push({idx:m.index, letter:m[1], end:re.lastIndex});
      var by = {}, leftover = '';
      if(!marks.length) return {by:by, leftover:s.trim()};
      if(marks[0].idx > 0) leftover = s.slice(0, marks[0].idx).trim();
      for(var i = 0; i < marks.length; i++){
        var cur = marks[i], nxt = marks[i + 1];
        var seg = s.slice(cur.end, nxt ? nxt.idx : s.length).trim();
        var li = PDF_LETTERS.indexOf(cur.letter);
        if(seg) by[li] = by[li] ? (by[li] + ' ' + seg) : seg;
      }
      return {by:by, leftover:leftover};
    }
    function drawSolutionPdf(st, q, num){
      pdfNeed(st, 170);
      var c = st.ctx;
      var cx = PDF_ML + 62, cw = PDF_W - PDF_MR - cx;
      c.font = '700 30px ' + PDF_SERIF; c.fillStyle = '#2D3E66'; c.textAlign = 'left';
      c.fillText(String(num).padStart(2, '0'), PDF_ML, st.y + 28);
      c.font = '700 25px ' + PDF_FONT; c.fillStyle = '#1F6B4C';
      c.fillText('정답 ' + (LETTERS[q.a] || (q.a + 1)), cx, st.y + 27);
      c.font = '500 19px ' + PDF_FONT; c.fillStyle = '#7A849B';
      c.textAlign = 'right';
      c.fillText([q.unitLabel || '', q.tag || ''].filter(Boolean).join(' · '), PDF_W - PDF_MR, st.y + 25);
      c.textAlign = 'left';
      st.y += 42;
      drawRichFlow(st, q.q, {x:cx, maxW:cw, size:24, lineH:37, weight:600, color:'#1E2430'});
      st.y += 8;
      drawTagLine(st, '정답 근거', cx);
      drawRichFlow(st, q.why, {x:cx, maxW:cw, size:23, lineH:37, weight:500, color:'#2A3140'});
      st.y += 8;
      drawTagLine(st, '선지별 해설', cx);
      var sp = splitNoteByChoice(q.note || '');
      for(var i = 0; i < q.choices.length; i++){
        var letter = LETTERS[i] || (i + 1);
        var isOk = (i === q.a);
        pdfNeed(st, 48);
        c = st.ctx;
        var label = letter + ' ' + stripTags(q.choices[i]) + (isOk ? '   ✓ 정답' : '');
        drawRichFlow(st, [{t:label, ul:false}], {x:cx + 6, maxW:cw - 6, size:23, lineH:36, weight:isOk ? 700 : 600, color:isOk ? '#1F6B4C' : '#1E2430'});
        if(!isOk && sp.by[i]){
          drawRichFlow(st, [{t:sp.by[i], ul:false}], {x:cx + 26, maxW:cw - 26, size:22, lineH:35, weight:500, color:'#414B5E'});
        }
        st.y += 4;
      }
      if(sp.leftover){
        st.y += 4;
        drawTagLine(st, '오답 정리', cx);
        drawPlainFlow(st, sp.leftover, {x:cx, maxW:cw, size:22, lineH:35, weight:500, color:'#414B5E'});
      }
      var ids = matchCardIds(q), terms = relatedTerms(q);
      if(ids.length || terms.length){
        st.y += 6;
        var parts = [];
        ids.forEach(function(id){ var e = CARD_BY_ID[id]; if(e) parts.push('개념 카드 · ' + e.s.title); });
        if(terms.length) parts.push('용어 · ' + terms.join(', '));
        drawTagLine(st, '이어 볼 개념', cx);
        drawPlainFlow(st, parts.join('   |   '), {x:cx, maxW:cw, size:21, lineH:34, weight:500, color:'#42598C'});
      }
      st.y += 10;
      pdfNeed(st, 30);
      c = st.ctx;
      c.strokeStyle = '#E2E7F0'; c.lineWidth = 1.5;
      c.beginPath(); c.moveTo(PDF_ML, st.y); c.lineTo(PDF_W - PDF_MR, st.y); c.stroke();
      st.y += 24;
    }
    function buildReviewPages(opts){
      var st = pdfState();
      var items = opts.items || [];
      var catName = opts.cat && CAT_BY_ID[opts.cat] ? CAT_BY_ID[opts.cat].name : '';
      var label = opts.label || '오답 노트';
      var now = new Date();
      var dateStr = now.getFullYear() + '-' + String(now.getMonth() + 1).padStart(2, '0') + '-' + String(now.getDate()).padStart(2, '0');
      pdfNewPage(st);
      var c = st.ctx;
      c.font = '700 20px ' + PDF_FONT; c.fillStyle = '#42598C'; c.textAlign = 'left';
      c.fillText('중학 국어 · 언어영역', PDF_ML, st.y + 28);
      c.textAlign = 'right'; c.fillStyle = '#8A93A8';
      c.fillText('A4 오답·핵심 개념 복습지 · 오프라인 PDF', PDF_W - PDF_MR, st.y + 28);
      c.textAlign = 'left';
      st.y += 58;
      c.font = '700 52px ' + PDF_SERIF; c.fillStyle = '#1E2430';
      c.fillText('오답 · 핵심 개념 복습지', PDF_ML, st.y + 48);
      st.y += 70;
      var sub = label + (catName ? ' · ' + catName + ' 갈래' : '') + ' · 틀린 문항 ' + items.length + '개';
      c.font = '600 25px ' + PDF_FONT; c.fillStyle = '#42598C';
      c.fillText(sub, PDF_ML, st.y + 26);
      st.y += 44;
      var cardIds = [], termSet = [];
      items.forEach(function(q){
        matchCardIds(q).forEach(function(id){ if(cardIds.indexOf(id) < 0) cardIds.push(id); });
        relatedTerms(q).forEach(function(t){ if(termSet.indexOf(t) < 0) termSet.push(t); });
      });
      c.font = '500 20px ' + PDF_FONT; c.fillStyle = '#7A849B';
      c.fillText('만든 날 ' + dateStr + ' · 핵심 개념 카드 ' + cardIds.length + '장 · 관련 용어 ' + termSet.length + '개 연결', PDF_ML, st.y + 20);
      c.textAlign = 'right';
      c.fillText('이름 ________________   날짜 ______월 ____일', PDF_W - PDF_MR, st.y + 20);
      c.textAlign = 'left';
      st.y += 40;
      c.strokeStyle = '#2D3E66'; c.lineWidth = 3;
      c.beginPath(); c.moveTo(PDF_ML, st.y); c.lineTo(PDF_W - PDF_MR, st.y); c.stroke();
      st.y += 28;
      drawBand(st, 'PART 1 · 문제지', items.length + '문항');
      var seenPassage = {};
      items.forEach(function(q, idx){
        if(q.passage) drawPassagePdf(st, q.passage, seenPassage);
        drawQuestionPdf(st, q, idx + 1);
      });
      pdfNewPage(st);
      drawBand(st, 'PART 2 · 정답과 선지별 해설', items.length + '문항');
      items.forEach(function(q, idx){ drawSolutionPdf(st, q, idx + 1); });
      pdfNeed(st, 60);
      c = st.ctx;
      c.font = '600 21px ' + PDF_FONT; c.fillStyle = '#7A849B'; c.textAlign = 'center';
      c.fillText('— 복습지를 마칩니다. 틀린 문항을 다시 풀어 오답 노트를 비워 보세요. —', PDF_W / 2, st.y + 20);
      c.textAlign = 'left';
      st.y += 40;
      pdfFinishPage(st);
      return st.pages;
    }
    function assemblePdf(pages){
      function strBytes(s){ var u = new Uint8Array(s.length); for(var i = 0; i < s.length; i++) u[i] = s.charCodeAt(i) & 0xff; return u; }
      function pad10(n){ var s = String(n); while(s.length < 10) s = '0' + s; return s; }
      var chunks = [], size = 0, offsets = [];
      function add(x){
        var u = (typeof x === 'string') ? strBytes(x) : x;
        chunks.push(u); size += u.length;
      }
      function objStart(n){ offsets[n] = size; }
      add('%PDF-1.4\n');
      add('%\xE2\xE3\xCF\xD3\n');
      var n = pages.length, totalObjs = 2 + n * 3, i, pn = 3, ids = [];
      for(i = 0; i < n; i++){ ids.push({page:pn, img:pn + 1, cont:pn + 2}); pn += 3; }
      objStart(1);
      add('1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n');
      objStart(2);
      add('2 0 obj\n<< /Type /Pages /Kids [' + ids.map(function(x){ return x.page + ' 0 R'; }).join(' ') + '] /Count ' + n + ' >>\nendobj\n');
      for(i = 0; i < n; i++){
        var pg = pages[i], id = ids[i];
        objStart(id.page);
        add(id.page + ' 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.28 841.89] /Resources << /XObject << /Im0 ' + id.img + ' 0 R >> >> /Contents ' + id.cont + ' 0 R >>\nendobj\n');
        objStart(id.img);
        add(id.img + ' 0 obj\n<< /Type /XObject /Subtype /Image /Width ' + pg.w + ' /Height ' + pg.h + ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' + pg.jpeg.length + ' >>\nstream\n');
        add(pg.jpeg);
        add('\nendstream\nendobj\n');
        var cs = 'q 595.28 0 0 841.89 0 0 cm /Im0 Do Q\n';
        objStart(id.cont);
        add(id.cont + ' 0 obj\n<< /Length ' + cs.length + ' >>\nstream\n' + cs + 'endstream\nendobj\n');
      }
      var xref = size;
      var x = 'xref\n0 ' + (totalObjs + 1) + '\n0000000000 65535 f \n';
      for(i = 1; i <= totalObjs; i++) x += pad10(offsets[i]) + ' 00000 n \n';
      x += 'trailer\n<< /Size ' + (totalObjs + 1) + ' /Root 1 0 R >>\nstartxref\n' + xref + '\n%%EOF\n';
      add(x);
      var out = new Uint8Array(size), off = 0;
      for(i = 0; i < chunks.length; i++){ out.set(chunks[i], off); off += chunks[i].length; }
      return out;
    }
    function pdfFileName(opts, n){
      var now = new Date();
      var d = now.getFullYear() + String(now.getMonth() + 1).padStart(2, '0') + String(now.getDate()).padStart(2, '0');
      var parts = ['중학국어', '오답복습지', d];
      if(opts.label) parts.push(String(opts.label).replace(/[^가-힣A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, ''));
      if(opts.cat && CAT_BY_ID[opts.cat]) parts.push(CAT_BY_ID[opts.cat].name);
      parts.push(n + '문항');
      return parts.filter(Boolean).join('_') + '.pdf';
    }
    function triggerDownload(blob, filename){
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = filename; a.rel = 'noopener'; a.style.display = 'none';
      a.textContent = filename;
      document.body.appendChild(a);
      try{ a.click(); }catch(e){}
      setTimeout(function(){
        try{ a.remove(); }catch(e){}
        try{ URL.revokeObjectURL(url); }catch(e){}
      }, 6000);
    }
    function exportReviewPdf(opts){
      var items = (opts.items || []).filter(Boolean);
      if(!items.length){ mkToast('복습지로 만들 문항이 없습니다.'); return false; }
      var truncated = false;
      if(items.length > PDF_MAX_Q){ items = items.slice(0, PDF_MAX_Q); truncated = true; }
      try{
        var pages = buildReviewPages({label:opts.label || '오답 노트', cat:opts.cat || null, items:items});
        var bytes = assemblePdf(pages);
        var blob = new Blob([bytes], {type:'application/pdf'});
        var fname = pdfFileName(opts, items.length);
        triggerDownload(blob, fname);
        if(truncated) mkToast('한 번에 최대 ' + PDF_MAX_Q + '문항까지 PDF로 만들 수 있어요. 갈래별 PDF를 이용해 주세요.');
        else mkToast('복습지 PDF를 만들었어요. (' + items.length + '문항 · ' + pages.length + '쪽)');
        return true;
      }catch(err){
        mkToast('PDF를 만들지 못했습니다. 다시 시도해 주세요.');
        try{ if(window.console && console.warn) console.warn('mk32 pdf error', err); }catch(e){}
        return false;
      }
    }

    return {
      weakCatOf: weakCatOf,
      matchCardIds: matchCardIds,
      relatedTerms: relatedTerms,
      onFinish: onFinish,
      renderWeakResult: renderWeakResult,
      showFeedbackLinks: showFeedbackLinks,
      clearFeedbackLinks: clearFeedbackLinks,
      showExamLinks: showExamLinks,
      clearExamLinks: clearExamLinks,
      startWeak: startWeak,
      startWeakByIds: startWeakByIds,
      openWrongBoard: openWrongBoard,
      openCard: openCard,
      closeCard: closeCard,
      exportPdf: exportReviewPdf,
      buildReviewPages: buildReviewPages,
      assemblePdf: assemblePdf
    };
  })();
  try{ window.MK32 = MK32; }catch(eMK32){}
